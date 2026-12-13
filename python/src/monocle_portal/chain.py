import abc
import collections
import enum
import functools
import re
import typing
from dataclasses import dataclass, field

import numpy as np

from . import _monocle_portal_cpp

type float_array_like = collections.abc.Sequence[float] | np.typing.ArrayLike
type float_like = float | np.float32

FLOAT_PATTERN = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
FLOAT_PATTERN3 = fr"^.*?({FLOAT_PATTERN})[^\d.eE+-]+?({FLOAT_PATTERN})[^\d.eE+-]+?({FLOAT_PATTERN}).*$"
FLOAT_RE3 = re.compile(FLOAT_PATTERN3)

NEW_LOCATION_ONE_PORTAL = fr'\s*ent_fire\s+"?(\S+)"?\s+newlocation\s+"\s*({FLOAT_PATTERN})\s+({FLOAT_PATTERN})\s+({FLOAT_PATTERN})\s+({FLOAT_PATTERN})\s+({FLOAT_PATTERN})\s+({FLOAT_PATTERN})\s*"\s*'
NEW_LOCATION_RE = re.compile(fr'^{NEW_LOCATION_ONE_PORTAL};{NEW_LOCATION_ONE_PORTAL}$')

PLAYER_STAND_HEIGHT = 72
"""The full player stand height in Portal 1."""

PLAYER_CROUCH_HEIGHT = 36
"""The full crouch height in Portal 1."""


# we use this as a base class but for docs & type hinting it's nicer to write out PlayerEntity | BallEntity
class Entity(abc.ABC):
    @abc.abstractmethod
    def get_center(self) -> np.typing.NDArray[np.float32]:
        pass

    @abc.abstractmethod
    def __eq__(self, o):
        pass


@dataclass
class PlayerEntity(Entity):
    """A crouched or standing player.

    Attributes:
        origin (ArrayLike): The bottom center of the player's bounding box.
        crouched (bool): True if the player is crouched.
    """
    origin: float_array_like
    crouched: bool

    @classmethod
    def from_str(cls, s: str, /, *, crouched: bool) -> typing.Self:
        """Create a new [PlayerEntity][monocle_portal.PlayerEntity] from e.g. a setpos command.

        Only the first 3 floats in the string are extracted, everything else is
        ignored.

        Args:
            s (str): The string to parse the player's origin from.
            crouched (bool): True if the player is crouched.

        Returns:
            A new [PlayerEntity][monocle_portal.PlayerEntity].

        Raises:
            ValueError: If 3 floats cannot be extracted.
        """
        m = FLOAT_RE3.match(s)
        if m is None:
            raise ValueError(f"Failed to extract floats from \"{s}\"")
        arr = np.float32((m.group(1), m.group(2), m.group(3)))
        return cls(arr, crouched)

    @classmethod
    def from_center(cls, center: float_array_like, /, *, crouched: bool) -> typing.Self:
        """Create a player from their center position by subtracting the player height."""
        height = PLAYER_CROUCH_HEIGHT if crouched else PLAYER_STAND_HEIGHT
        arr = np.float32((center[0], center[1], center[2] - height * 0.5))
        return cls(arr, crouched)

    def get_setpos_cmd(self) -> str:
        """Returns a setpos command that can be used to teleport to this player origin."""
        return f"setpos {self.origin[0]:.9g} {self.origin[1]:.9g} {self.origin[2]:.9g}"

    def get_center(self) -> np.typing.NDArray[np.float32]:
        """Returns the center of the player's bounding box."""
        height = PLAYER_CROUCH_HEIGHT if self.crouched else PLAYER_STAND_HEIGHT
        return np.float32((self.origin[0], self.origin[1], self.origin[2] + height * 0.5))

    def __eq__(self, o):
        if not isinstance(o, PlayerEntity):
            return False
        return self.crouched == o.crouched and np.array_equal(np.float32(self.origin), np.float32(o.origin))


@dataclass
class BallEntity(Entity):
    """A non-player ball entity.

    Some angle glitches will behave differently for players vs all other
    entities. For example, large and acute angle glitches only work on players,
    and exotic teleport chains may depend on where the entity touches the
    portal's holes. In general, the exact behavior may depend on the exact
    entity shape (i.e. its mesh). We simplify this behavior and approximate all
    non-player entities as balls, just like cows in physics.

    Attributes:
        center (ArrayLike): The center of the ball.
        radius (float): The ball size, must be at least 1.
    """
    center: float_array_like
    radius: float_like

    def get_center(self) -> np.typing.NDArray[np.float32]:
        """Returns the ball center."""
        return np.float32(self.center)

    def __eq__(self, o):
        if not isinstance(o, BallEntity):
            return False
        return np.float32(self.radius) == np.float32(o.radius) and np.array_equal(np.float32(self.origin), np.float32(o.origin))


@dataclass
class PointToPortalUlpDist:
    """A distance from a point to a portal plane in float ulps.

    The number of ulps is always positive and can represent a point in front of
    *or* behind the portal plane. The distance is measured in a single
    dimension along the portal's greatest normal component.

    ```
    v behind v         v in front v
    1        0 |->     1          2
               ^ portal plane (facing to the right)
    ```

    Attributes:
        n_ulps (int): Distance in ulps.
        axis (int): Which axis the distance is measured on (x=0,y=1,z=2) along the portal normal.
        point_was_behind_portal (bool): If `CProp_Portal::ShouldTeleport` was initially true.
    """
    n_ulps: int
    axis: int
    point_was_behind_portal: bool


class RecordFlags(enum.IntFlag):
    """Enables recording of various detailed information about a teleport chain.

    For each of these flags, additional fields will be set in
    [ChainResult][monocle_portal.ChainResult].
    """

    # These should match the C++ flags exactly!

    ENTITY = 1 << 0
    """Record the entity's position at the start and after each teleport."""

    PORTAL_PLANE_DIFFS = 1 << 1
    """Record the distance from the entity (center) to the nearby portal plane.

    This can be used to determine if the entity was behind each portal, and how
    close the entity really needs to be to trigger an angle glitch.
    """

    TELEPORT_COLORS = 1 << 2
    """Record which portal did each teleport."""

    # The flags below don't exist in the monocle library or need special
    # handling, so I'll make them outside the range of any C++ flag and pass
    # them as a separate parameter to generate_chain.

    __MIN_CUSTOM_FLAG_SHIFT = 100

    MINI_DUMP = 1 << 100
    """Generate a short visual representation of each teleport for printing to stdout."""

    FLOWCHART_DUMP = 1 << 101
    """Generate a graphviz flowchart of the teleport sequence."""

    PRECISION_DUMP = 1 << 102
    """Generate a csv file with floating point errors for each teleport."""

    @classmethod
    def ALL(cls):
        """Return all possible enabled flags."""
        return functools.reduce(lambda a, b: a | b, cls)

    # everything before CUSTOM_SHIFT
    def _get_mon_lib_flags(self):
        return self & ((1 << self.__MIN_CUSTOM_FLAG_SHIFT) - 1)

    # everything after CUSTOM_SHIFT
    def _get_custom_flags(self):
        return int(self) >> self.__MIN_CUSTOM_FLAG_SHIFT


class Color(enum.IntEnum):
    """Represents a portal color."""

    # Note: these must be 1 and 2 exactly to match the binding code.

    BLUE = 1
    """A blue portal."""

    ORANGE = 2
    """An orange portal."""


class GameVersion(enum.IntEnum):
    """The portal game version.

    The main difference in behavior across game versions comes down to floating
    point operations being done with the x87 floating point stack vs the XMM
    registers. The assembly code was pulled from the values listed below, but
    versions like 3420 and 4104 *should* have the same behavior as 5135.
    """

    PRE_STEAMPIPE = 5135
    """An unpack-like version (i.e. version 5135 or earlier)."""

    STEAMPIPE = 9862575
    """A steampipe-like version."""


@dataclass
class ChainOptions:
    """Settings that control aspects of the teleport chain generation.

    Attributes:
        game_version (GameVersion): The game version to simulate the chain for.

        project_to_first_portal (bool): If set, the entity will first be
            projected as close as possible behind the entry portal's plane
            before any teleports are done. If record_flags has the
            [Entity][monocle_portal.RecordFlags.ENTITY] flag, the first entity
            in ChainResult.entities will be this projected entity. This is
            useful to remove the need of manually placing the entity as close
            to behind the portal as possible.

        entry_portal (Color | None): The first portal to touch the entity. If
            this is None, the portal closest to the entity will be used.

        entity_owned_by_entry_portal (bool): True if the entity was already in
            the entry_portal's portal bubble. False if e.g. you used a setpos
            command to teleport the player into the portal from far away.

        map_origin_empty (bool): True if the player would be in a passable
            space if they were at the map origin. For example, this would
            be True in 02/04 (assuming there isn't something placed at the
            origin), but always False in 09/10. This mostly matters for
            teleport chains where the cumulative teleport count is 0.

        record_flags (RecordFlag): Determine what is recorded about the
            teleport chain. See [ChainResult][monocle_portal.ChainResult] for
            more details.

        max_teleports (int): The maximum total number of teleports that are
            simulated by both portals.
    """
    game_version: GameVersion | int = GameVersion.PRE_STEAMPIPE
    project_to_first_portal: bool = False
    entry_portal: Color | None = None
    entity_owned_by_entry_portal: bool = True
    map_origin_empty: bool = False
    record_flags: RecordFlags = RecordFlags.ENTITY | RecordFlags.TELEPORT_COLORS | RecordFlags.PORTAL_PLANE_DIFFS
    max_teleports: int = 10


@dataclass
class Portal:
    """A single portal.

    Attributes:
        pos (ArrayLike): The 3D position of the center of the portal.
        ang (ArrayLike): The angles (pitch, yaw, roll) in degrees.
    """
    pos: float_array_like
    ang: float_array_like


@dataclass
class PortalPair:
    """A pair of linked portals.

    Portals teleport entities with a so-called "teleport matrix". The way this
    is computed is that one portal computes it "from scratch" and the other
    takes the inverse matrix. This means that the last placed portal color *can
    make a huge difference for vertical angle glitches.

    Attributes:
        blue (Portal): The blue portal.

        orange (Portal): The orange portal.

        last_placed (Color): The last portal that was updated. This could mean:

            - Last shot with the portal gun (even if the position was not changed).
            - The portal was inactive, then was shot somewhere else.
            - The portal was last moved by a scripted game event.
            - A save was loaded and the portal had a higher entity index than the linked one.
    """
    blue: Portal
    orange: Portal
    last_placed: Color

    def new_location_cmd(self) -> str:
        """Returns a string that can be used to set the positions of the portals.

        To use this, you must first name your portals:

        - Enable the `picker` command in-game.
        - Look at the blue portal bubble.
        - Run the command `ent_setname blue`.
        - Do the same for the orange portal.

        This command also takes the order of the portals into account.

        Returns:
            A string command that can be used to set the portal position.
        """
        def _single_cmd(p: Portal, name: str) -> str:
            return 'ent_fire {0} newlocation "{1:.9g} {2:.9g} {3:.9g} {4:.9g} {5:.9g} {6:.9g}"'.format(
                name, p.pos[0], p.pos[1], p.pos[2], p.ang[0], p.ang[1], p.ang[2]
            )
        bs = _single_cmd(self.blue, "blue")
        os = _single_cmd(self.orange, "orange")
        p1s, p2s = (os, bs) if self.last_placed == Color.BLUE else (bs, os)
        return f"{p1s}; {p2s}"

    @classmethod
    def from_new_location_cmd(cls, cmd: str, blue_portal_name: str = "blue") -> typing.Self:
        """Creates a [PortalPair][monocle_portal.PortalPair] from a newlocation command.

        Args:
            cmd (str): The newlocation command.

            blue_portal_name (str): The name of the blue portal in the command.
                The other portal is assumed to be orange.

        Returns:
            A new [PortalPair][monocle_portal.PortalPair] object.

        Raises:
            ValueError: If the command could not be parsed.
        """
        m = NEW_LOCATION_RE.match(cmd)
        if m is None:
            raise ValueError("Failed to parse newlocation command")
        g = m.groups()
        p1_is_blue = g[0] == blue_portal_name
        p2_is_blue = g[7] == blue_portal_name
        if not p1_is_blue and not p2_is_blue:
            raise ValueError(
                f"Neither portal is called '{blue_portal_name}' (found portals '{g[0]}' and '{g[7]}')")
        p1 = Portal(np.float32(g[1:4]), np.float32(g[4:7]))
        p2 = Portal(np.float32(g[8:11]), np.float32(g[11:14]))
        return cls(
            blue=p1 if p1_is_blue else p2,
            orange=p2 if p1_is_blue else p1,
            last_placed=Color.BLUE if p2_is_blue else Color.ORANGE,
        )


@dataclass
class ChainResult:
    """The result of a chain of teleports.

    Attributes:
        max_teleports_exceeded (bool): If True, the chain would have more than
            [max_teleports][monocle_portal.ChainOptions], then
            the results are only accurate up to that many teleports.

        total_teleports (int): The total number of teleports done by either portal.

        cumulative_teleports (int): If we treat the entry portal as doing +1,
            the exit portal as -1, and sum up the total, we end up with a
            single number that represents the final position of the entity.
            Common values include:

            - +1 is a normal teleport.
            - -1 is a normal angle glitch.
            - 0 would be e.g. getting stuck in a wall portal in 05 unable to move
            - anything else is a more exotic angle glitch

        final_entity (PlayerEntity | BallEntity): The final position of the
            entity after all teleports.

        entities (tuple[PlayerEntity | BallEntity, ...] | None): If
            [record_flags][monocle_portal.ChainOptions] has the
            [ENTITY][monocle_portal.RecordFlags.ENTITY] flag,
            this has the initial entity and each intermediate entity after each
            teleport. Has `total_teleports + 1` elements.

        portal_plane_diffs (tuple[PointToPortalUlpDist | None, ...] | None): If
            [record_flags][monocle_portal.ChainOptions] has the
            [PORTAL_PLANE_DIFFS][monocle_portal.RecordFlags.PORTAL_PLANE_DIFFS] flag,
            this has the distance to nearby portals. This is only applicable when the
            cumulative teleport is 0 or 1 (at entry or exit, respectively),
            otherwise the plane diff is None. Has `total_teleports + 1` elements.

        teleport_colors (tuple[Color, ...] | None): If
            [record_flags][monocle_portal.ChainOptions] has the
            [TELEPORT_COLORS][monocle_portal.RecordFlags.TELEPORT_COLORS] flag,
            this has a list of portals that did each teleport. Has
            `total_teleports` elements.

        mini_dump (str | None): If
            [record_flags][monocle_portal.ChainOptions] has the
            [MINI_DUMP][monocle_portal.RecordFlags.MINI_DUMP] flag,
            this has a string that can be printed to stdout that visually
            shows the teleports that happened in the chain.

        flowchart_dump (str | None): If
            [record_flags][monocle_portal.ChainOptions] has the
            [FLOWCHART_DUMP][monocle_portal.RecordFlags.FLOWCHART_DUMP] flag,
            this has a string dump that can be exported to a graphviz (.gv)
            file. This flowchart is a compact representation of every portal
            Touch() call as well as the teleport queue.

        precision_dump (str | None): If
            [record_flags][monocle_portal.ChainOptions] has the
            [PRECISION_DUMP][monocle_portal.RecordFlags.PRECISION_DUMP] flag,
            this has a string dump that can be exported to a csv file. This
            file contains the exact floating point values of all relevant
            fields that were involved in the chain. The same process is
            repeated using doubles (treating this as the ground truth), and an
            error is shown for the float vs double values.

        precision_dump_as_graphviz (str | None): If a `precision_dump` was made,
            this returns that dump as a graphviz format which shows the float,
            double, and error values for all relevant fields that were involved
            in the chain. It also shows a dependency of the fields (portal
            angles used to calculate teleport matrix, teleport matrix is used
            to calculate new entity position, etc).
    """
    max_teleports_exceeded: bool
    total_teleports: int
    cumulative_teleports: int
    final_entity: PlayerEntity | BallEntity
    entities: tuple[PlayerEntity | BallEntity, ...] | None = field(repr=False)
    portal_plane_diffs: tuple[PointToPortalUlpDist | None, ...] | None = field(repr=False)
    teleport_colors: tuple[Color, ...] | None = field(repr=False)
    mini_dump: str | None = field(repr=False)
    flowchart_dump: str | None = field(repr=False)
    precision_dump: str | None = field(repr=False)

    @property
    def precision_dump_as_graphviz(self) -> str | None:
        if self.precision_dump is None:
            return None
        try:
            from .csv_dump_to_gv import _convert_csv_to_gv
        except ModuleNotFoundError as e:
            if e.name != 'pandas':
                raise
            raise ImportError("'precision_dump_as_graphviz' requires pandas") from e
        return _convert_csv_to_gv(self.precision_dump)


def generate_chain(
    portal_pair: PortalPair,
    entity: PlayerEntity | BallEntity,
    options: ChainOptions | None = None,
) -> ChainResult:
    """Computes the sequence of teleports that would happen to an entity.

    When an entity is teleported, it may get teleported multiple times in one
    tick. This function iterates through that process (up to a maximum number
    of teleports), provides the final entity position, and possibly other more
    detailed information about the "teleport chain". The logic starts with the
    assumption that the [entry_portal's][monocle_portal.ChainOptions] Touch()
    function was called with the given entity, even if it is really far away.

    This function is meant to simulate portal teleports code *exactly* down to
    floating-point precision. All float-like arrays fields accept any float sequence
    but are eventually converted to float32 to copy game code. All returned
    positions are also returned as numpy float32 arrays. For this reason, it is
    recommended to pass in all positions & angles as float32 arrays.

    Args:
        portal_pair: The two linked portals doing the teleports.
        entity: The entity being teleported.
        options: Additional options for chain generation. If none are given,
            the default options are used and the entity is assumed to be
            teleporting from the closest portal.

    Returns:
        Detailed information about the final entity and chain state, as well as
            intermediate steps depending on the options.
    """
    if options is None:
        options = ChainOptions()
    # Figure out entry portal if one wasn't given. Since we shouldn't modify
    # the given options, we make the entry_portal a separate parameter.
    entry_portal = options.entry_portal
    if entry_portal is None:
        ent_pos = entity.get_center()
        blue_pos = np.asarray(portal_pair.blue.pos)[:3]
        orange_pos = np.asarray(portal_pair.orange.pos)[:3]
        if np.linalg.norm(ent_pos - blue_pos) < np.linalg.norm(ent_pos - orange_pos):
            entry_portal = Color.BLUE
        else:
            entry_portal = Color.ORANGE

    orig_record_flags = options.record_flags
    options.record_flags = options.record_flags._get_mon_lib_flags()
    ret = _monocle_portal_cpp._generate_chain_impl(
        portal_pair,
        entity,
        options,
        entry_portal,
        orig_record_flags._get_custom_flags(),
    )
    options.record_flags = orig_record_flags
    return ret


def angle_matrix(angles: float_array_like) -> np.typing.NDArray[np.float32]:
    """Return the 3 local vectors from the angles.

    This is provided only as a convenience method, and is not meant to
    reproduce the game's values exactly.

    Args:
        angles (ArrayLike): The angles (pitch, yaw, roll) in degrees.

    Returns:
        The local forward, right, and up vectors as 3 rows in a numpy matrix.
    """
    r = np.radians(angles)
    cp, cy, cr = np.cos(r)
    sp, sy, sr = np.sin(r)
    return np.float32((
        (cp*cy, cp*sy, -sp),
        (-sr*sp*cy + cr*sy, -sr*sp*sy - cr*cy, -sr*cp),
        (cr*sp*cy + sr*sy, cr*sp*sy - sr*cy, cr*cp),
    ))

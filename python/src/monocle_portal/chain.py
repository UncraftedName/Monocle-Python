from dataclasses import dataclass
import collections
import typing
import numpy
import enum
import re
import abc
from . import _monocle_portal_cpp

type float_array_like = collections.abc.Sequence[float] | numpy.typing.ArrayLike
type float_like = float | numpy.float32

FLOAT_PATTERN = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
FLOAT_PATTERN3 = fr"^.*?({FLOAT_PATTERN})[^\d.eE+-]+?({FLOAT_PATTERN})[^\d.eE+-]+?({FLOAT_PATTERN}).*$"
FLOAT_RE3 = re.compile(FLOAT_PATTERN3)

PLAYER_STAND_HEIGHT = 72
PLAYER_CROUCH_HEIGHT = 36


class Entity(abc.ABC):
    @abc.abstractmethod
    def get_center(self) -> numpy.ndarray[numpy.float32]:
        pass

    @abc.abstractmethod
    def __eq__(self, o):
        pass


@dataclass
class PlayerEntity(Entity):
    origin: float_array_like
    crouched: bool

    @classmethod
    def from_str(cls, s: str, *, crouched: bool) -> typing.Self:
        m = FLOAT_RE3.match(s)
        if m is None:
            raise ValueError(f"Failed to extract floats from \"{s}\"")
        arr = numpy.float32((m.group(1), m.group(2), m.group(3)))
        return cls(arr, crouched)

    @classmethod
    def from_center(cls, center: float_array_like, *, crouched: bool) -> typing.Self:
        height = PLAYER_CROUCH_HEIGHT if crouched else PLAYER_STAND_HEIGHT
        arr = numpy.float32((center[0], center[1], center[2] - height * 0.5))
        return cls(arr, crouched)

    def get_setpos_cmd(self) -> str:
        return f"setpos {self.origin[0]:.9g} {self.origin[1]:.9g} {self.origin[2]:.9g}"

    def get_center(self):
        height = PLAYER_CROUCH_HEIGHT if self.crouched else PLAYER_STAND_HEIGHT
        return numpy.float32((self.origin[0], self.origin[1], self.origin[2] + height * 0.5))

    def __eq__(self, o):
        if not isinstance(o, PlayerEntity):
            return False
        return self.crouched == o.crouched and numpy.array_equal(numpy.float32(self.origin), numpy.float32(o.origin))


@dataclass
class BallEntity(Entity):
    center: float_array_like
    radius: float_like

    def get_center(self):
        return numpy.float32(self.center)

    def __eq__(self, o):
        if not isinstance(o, BallEntity):
            return False
        return numpy.float32(self.radius) == numpy.float32(o.radius) and numpy.array_equal(numpy.float32(self.origin), numpy.float32(o.origin))


class RecordFlag(enum.IntFlag):
    ENTITY = 1 << 0
    # PlaneDiffs = enum.auto() TODO
    TELEPORT_DIRECTIONS = 1 << 2
    # TODO: graphviz


class Color(enum.IntEnum):
    BLUE = 1
    ORANGE = 2


class GameVersion(enum.IntEnum):
    V_5135 = 5135
    V_9862575 = 9862575


@dataclass
class ChainOptions:
    game_version: GameVersion = GameVersion.V_5135
    project_to_first_portal: bool = False
    entry_portal: Color | None = None
    entity_owned_by_entry_portal: bool = True
    map_origin_empty: bool = False
    record_flags: RecordFlag = RecordFlag.ENTITY | RecordFlag.TELEPORT_DIRECTIONS
    max_teleports: int = 10


@dataclass
class Portal:
    pos: float_array_like
    ang: float_array_like


@dataclass
class PortalPair:
    blue: Portal
    orange: Portal
    last_placed: Color

    def new_location_cmd(self) -> str:
        def _single_cmd(p: Portal, name: str) -> str:
            return 'ent_fire {0} newlocation "{1:.9g} {2:.9g} {3:.9g} {4:.9g} {5:.9g} {6:.9g}"'.format(
                name, p.pos[0], p.pos[1], p.pos[2], p.ang[0], p.ang[1], p.ang[2]
            )
        bs = _single_cmd(self.blue, "blue")
        os = _single_cmd(self.orange, "orange")
        p1s, p2s = (os, bs) if self.last_placed == Color.BLUE else (bs, os)
        return f"{p1s}; {p2s}"


@dataclass(frozen=True)
class ChainResult:
    max_teleports_exceeded: bool
    total_teleports: int
    cumulative_teleports: int
    final_entity: Entity
    entities: tuple[Entity, ...] | None
    # TODO plane diffs
    teleport_directions: tuple[Color, ...] | None


def generate_chain(
        portal_pair: PortalPair,
        entity: Entity,
        options: ChainOptions | None = None,
) -> ChainResult:
    """Computes the series of teleports that would happen to an entity.

    When an entity is teleported, it may get teleported multiple times in one
    tick. This function iterates through that process (up to a maximum number
    of teleports), provides the final entity position, and possibly other more
    detailed information about the "teleport chain".

    Args:
        - portal_pair: The two linked portals doing the teleports.
        - entity: The entity being teleported.
        - options: Additional options for chain generation. If none are given,
            the default options are used and the entity is assumed to be
            teleporting from the closest portal.

    Returns:
        Detailed information about the final entity and chain state, as well as
        intermediate steps depending on the options.
    """
    if options is None:
        options = ChainOptions()
    # figure out entry portal if one wasn't given - as weird as it is this is why the entry_portal is a separate param
    entry_portal = options.entry_portal
    if entry_portal is None:
        ent_pos = entity.get_center()
        blue_pos = numpy.asarray(portal_pair.blue.pos)[:3]
        orange_pos = numpy.asarray(portal_pair.orange.pos)[:3]
        if numpy.linalg.norm(ent_pos - blue_pos) < numpy.linalg.norm(ent_pos - orange_pos):
            entry_portal = Color.BLUE
        else:
            entry_portal = Color.ORANGE
    return _monocle_portal_cpp._generate_chain_impl(portal_pair, entity, entry_portal, options)

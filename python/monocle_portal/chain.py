from dataclasses import dataclass
import collections
import typing
import numpy
import enum
from . import _monocle_portal

type float_array_like = collections.abc.Sequence[float] | numpy.typing.ArrayLike
type float_like = float | numpy.float32


@dataclass
class Entity:
    origin: float_array_like
    center: float_array_like
    is_player: bool
    is_player_crouched: bool | None
    radius: float_like | None

    @classmethod
    def from_player_origin(cls, origin: float_array_like, player_crouched: bool) -> typing.Self:
        return Entity(
            origin=origin,
            center=None,
            is_player=True,
            is_player_crouched=player_crouched,
            radius=None,
        )

    @classmethod
    def from_player_center(cls, center: float_array_like, player_crouched: bool) -> typing.Self:
        return Entity(
            origin=None,
            center=center,
            is_player=True,
            is_player_crouched=player_crouched,
            radius=None,
        )

    @classmethod
    def ball(cls, center: float_array_like, radius: float_like) -> typing.Self:
        return Entity(
            origin=None,
            center=center,
            is_player=False,
            is_player_crouched=None,
            radius=radius,
        )


class RecordFlag(enum.IntFlag):
    ENTITY = enum.auto()
    # PlaneDiffs = enum.auto() TODO
    TELEPORT_DIRECTIONS = enum.auto()
    # TODO: graphviz


class Color(enum.IntEnum):
    BLUE = enum.auto()
    ORANGE = enum.auto()


class GameVersion(enum.IntEnum):
    V_5135 = enum.auto()
    V_9862575 = enum.auto()


@dataclass
class ChainOptions:
    game_version: GameVersion = GameVersion.V_5135
    project_on_first_portal: bool = True
    entry_portal: Color = Color.BLUE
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
    last_placed_portal: Color


@dataclass(frozen=True)
class ChainResult:
    max_teleports_exceeded: bool
    total_teleports: int
    cumulative_teleports: int
    final_entity: Entity
    entities: tuple[Entity, ...] | None
    # TODO plane diffs
    teleport_directions = tuple[Color, ...] | None


def generate_chain(
        portal_pair: PortalPair,
        entity: Entity,
        options: ChainOptions | None = None,
) -> ChainResult:
    if options is None:
        options = ChainOptions()
    return _monocle_portal._generate_chain_impl(portal_pair, entity, options)

"""A python wrapper of the Monocle library for Portal 1.

A wrapper of https://github.com/UncraftedName/Monocle that simulates angle
glitch logic in a standalone environment.

Example usage:

  >>> import monocle_portal as mon
  >>> blue = mon.Portal(pos=(255.96875, -161.01294, 54.031242), ang=(-0., 180., 0.))
  >>> orange = mon.Portal(pos=(-127.96875, -191.24300, 182.03125), ang=(0., 0., 0.))
  >>> portal_pair = mon.PortalPair(blue, orange, last_placed=mon.Color.BLUE)
  >>> player = mon.PlayerEntity.from_center((-127.96876, -191.24300, 182.03125), crouched=True)
  >>> result = mon.generate_chain(portal_pair, entity)
  >>> print(result.cumulative_teleports)  # should print -1 corresponding to a VAG
"""

from .chain import (
    Entity,
    PlayerEntity,
    BallEntity,
    Portal,
    PortalPair,
    RecordFlags,
    Color,
    GameVersion,
    ChainOptions,
    ChainResult,
    PointToPortalUlpDist,
    PLAYER_STAND_HEIGHT,
    PLAYER_CROUCH_HEIGHT,
    generate_chain,
    angle_matrix,
)

__all__ = [
    "generate_chain",
    "angle_matrix",
    "Entity",
    "PlayerEntity",
    "BallEntity",
    "Portal",
    "PortalPair",
    "RecordFlags",
    "Color",
    "GameVersion",
    "ChainOptions",
    "ChainResult",
    "PLAYER_STAND_HEIGHT",
    "PLAYER_CROUCH_HEIGHT",
    "PointToPortalUlpDist",
]

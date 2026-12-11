# Example Usage

```py
import monocle_portal as mon

blue = mon.Portal(
    pos=(255.96875, -161.01294, 54.031242),
    ang=(-0., 180., 0.),
)

orange = mon.Portal(
    pos=(-127.96875, -191.24300, 182.03125),
    ang=(0., 0., 0.),
)

portal_pair = mon.PortalPair(blue, orange, last_placed=mon.Color.BLUE)

player = mon.PlayerEntity.from_center(
    (-127.96876, -191.24300, 182.03125),
    crouched=True,
)

# the real juice of the library
result = mon.generate_chain(portal_pair, entity)

# should print -1 corresponding to a VAG
print(result.cumulative_teleports)

# where the player ended up, should print:
# PlayerEntity(origin=array([-511.90628, -221.473  ,  292.03125], dtype=float32), crouched=True)
print(result.final_entity)

```

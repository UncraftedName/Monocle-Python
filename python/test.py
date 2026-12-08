import monocle_portal as mon
import dataclasses

blue = mon.Portal(
    pos=(255.96875, -161.01294, 54.031242),
    ang=(-0., 180., 0.),
)

orange = mon.Portal(
    pos=(-127.96875, -191.24300, 182.03125),
    ang=(0., 0., 0.),
)

pp = mon.PortalPair(blue, orange, last_placed=mon.Color.BLUE)

# ent = mon.PlayerEntity.from_center((-127.96876, -191.24300, 182.03125), crouched=True)

ent = mon.PlayerEntity.from_str("setpos -127.96876, -191.24300, 182.03125", crouched=True)

res = mon.generate_chain(pp, ent)

print(res.cumulative_teleports)

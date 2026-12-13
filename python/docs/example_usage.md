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
result = mon.generate_chain(portal_pair, player)

# should print -1 corresponding to a VAG
print(result.cumulative_teleports)

# where the player ended up, should print:
# PlayerEntity(origin=array([-511.90628, -221.473  ,  292.03125], dtype=float32), crouched=True)
print(result.final_entity)

```

More advanced usage with `ChainOptions`:

```py
import monocle_portal as mon

blue = mon.Portal((1544.0061, 1962.7953, 72.13289), (88.727905, 159.34454, 0.))
orange = mon.Portal((1521.7782, 1960.628, 342.9223), (87.48909, 173.58371, 0.))
portal_pair = mon.PortalPair(blue, orange, last_placed=mon.Color.BLUE)

# line up portal center with player center,
# by default this would not trigger a VAG (player wouldn't be behind the portal)
player = mon.PlayerEntity.from_center(blue.pos, crouched=False)

opts = mon.ChainOptions(
    # steampipe-specific crash (default is 5135)
    game_version = mon.GameVersion.STEAMPIPE,
    # put the entity as close to 'behind the portal' as possible before teleporting it
    project_to_first_portal=True,
    # more than MAX_EDICTS teleports is guaranteed to crash the game,
    # though in practice you can crash with much lower numbers
    max_teleports = 2048,
)
# record a minidump string
opts.record_flags |= mon.RecordFlags.MINI_DUMP

result = mon.generate_chain(portal_pair, player, opts)

# should print True (more than 2048 teleports -> crash)
print(result.max_teleports_exceeded)

# where the player was nudged to before attempting the teleport, should print:
# PlayerEntity(origin=array([1544.0061, 1962.7953,   36.1329], dtype=float32), crouched=False)
print(result.entities[0])

# you can test this in game (see the docs for how to use these)
print(portal_pair.new_location_cmd())
print(result.entities[0].get_setpos_cmd())

# see below
print(result.mini_dump)
```

The dump should look something like this:
```
 0) ......0|><|....
 1) .......|><|1...
 2) .......|0<|....
 3) ...-1..|><|....
 4) .......|0<|....
 5) .......|><|1...
 6) .......|0<|....
 7) ...-1..|><|....
 8) -2.....|><|....
 9) ...-1..|><|....
10) .......|0<|....
11) ...-1..|><|....
12) .......|0<|....
13) .......|><|1...
14) .......|><|..2.
15) .......|><|1...
16) .......|0<|....
17) .......|><|1...
18) .......|0<|....
19) ...-1..|><|....
20) -2.....|><|....
21) ...-1..|><|....
22) .......|0<|....
23) ...-1..|><|....
24) .......|0<|....
25) .......|><|1...

And so on...
```
Each line corresponds to the state of the system after a teleport, starting with 0 teleports.
For simplicity, the portals are shown as facing each other (`|>` and `<|`) with the entry portal on the left.
The number at each step is the cumulative number of teleports and the position of the number is where the entity is at each step.
If the cumulative teleports is 0 or 1, then the position of the number also shows if the entity was behind or in front of the portal.

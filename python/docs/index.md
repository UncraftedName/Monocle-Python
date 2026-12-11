This library is based off of [Monocle](https://github.com/UncraftedName/Monocle).
Its purpose is to simulate entity teleportation logic exactly down to floating point precision
in a way that can be used to determine if and when angle glitches will occur.

The goal is to create a standalone environment that can simulate the game logic exactly
and embed it in a variety of [tools](https://github.com/OutOfBoundsOffice/SourcePauseTool/pull/450)
that allow speedrunners to search for places where angles can occur. What would take hours or
days of trial and error can now be done in minutes or seconds!

You can install this library it with pip:
```ps
python -m pip install monocle_portal
```

Check out the [Example Usage](./example_usage.md) and [API Reference](./api.md) next.

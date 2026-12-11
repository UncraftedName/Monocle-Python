# Monocle-Python
A python module that wraps the [Monocle angle glitch library](https://github.com/UncraftedName/Monocle).

Documentation can be found [here](https://uncraftedname.github.io/Monocle-Python/).

## Development

To compile the module yourself:

1. Set up a virtual python environment using python 3.12 or later.
```ps
python -m venv .venv
```
2. Upgrade pip.
```ps
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```
3. Build and install the package to the virtual environment.
```ps
.\.venv\Scripts\python.exe -m pip install -v ".[test,pandas]"
```
You should now be able to import the module `monocle_portal` in the virtual environment and run the pytest scripts in `python/tests`.

### Debugging
If you want to debug the C++ code with a debugger,
you can build a Debug version of the library:
```ps
.\.venv\Scripts\python.exe -m pip install -v ".[test,pandas]" -C"cmake.build-type=Debug"
```
Then one approach is to launch idle and attach the visual studio debugger:
```
.\.venv\Scripts\python.exe -m idlelib
```
Import the library `import monocle_portal as mon` and attach the visual studio debugger.
Idle seems to have ~4 associated instances of python, if you switch the 'attach process' window to tree view, the process you want should be the *most* nested one.
Make sure that code type is set to `native code`.

There are supposedly ways to set up mixed mode debugging properly in visual studio, but it seems to be rather involved.

# Manual pypi upload

Some instructions for me :)

First, make a unique folder for the output. cibuildwheel uses `wheelhouse` by default, so I'll do this: 
```ps
$MON_BUILD_DIR = "wheelhouse/$(python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['project']['version'])")"
```

Then install the packages and build:
```ps
python -m pip install cibuildwheel build twine
python -m cibuildwheel --output-dir $MON_BUILD_DIR
python -m build --sdist --outdir $MON_BUILD_DIR
```

`cibuildwheel` will build the wheel for each version in `pyproject.toml`, and `build` will simply compress the source code into a tarball.

Then upload to pypi:
```ps
python -m twine upload --repository testpypi $MON_BUILD_DIR/*
```

After uploading, it may take a while before the package is visible to pip. You can use this to check if pip can see it:
```ps
python -m pip index versions --pre --index-url https://test.pypi.org/simple/ monocle-portal
```

Then just go to pypi and copy the install command. Find your relevant python version and run the test scripts:
```ps
YOUR_PYTHON -m pytest -v python/tests
```

If you get funny numpy or pandas errors (that are just missing modules), try updating them.

## Docs

Install `mkdocs` & `mkdocstrings[python]` with pip. Run `mkdocs serve` in the root directory. To upload the new docs to github pages, run `mkdocs gh-deploy`.

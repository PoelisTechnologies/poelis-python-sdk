# Poelis MATLAB Toolbox

## Install or Update the Toolbox

Download the latest `.mltbx` release artifact, then install it in MATLAB:

- Double-click the `.mltbx` file in the Current Folder browser, or
- Run:

```matlab
matlab.addons.toolbox.installToolbox('PoelisToolbox-<version>.mltbx');
```

If you are updating from an older toolbox version, install the new `.mltbx` first and then restart MATLAB if the Add-On manager prompts you to do so.

## Install or Update the Python SDK

The MATLAB toolbox is a wrapper around the Python SDK. Users must also install the latest published `poelis-sdk` in the Python environment that MATLAB uses.

In a terminal:

```bash
python3 -m venv .venv
source .venv/bin/activate   # on Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -U poelis-sdk
```

To upgrade an existing environment:

```bash
pip install -U poelis-sdk
```

## Point MATLAB to the Python Environment

In MATLAB:

```matlab
pyenv('Version', '/full/path/to/.venv/bin/python');
pyenv
```

If MATLAB has already loaded another Python interpreter, restart MATLAB and then run `pyenv('Version', ...)` as above.

If `pyenv` shows `ExecutionMode: OutOfProcess`, you can switch without restarting MATLAB:

```matlab
terminate(pyenv)
pyenv('Version', '/full/path/to/.venv/bin/python');
```

## Verify the Installation

In MATLAB:

```matlab
poelis_sdk.checkInstallation();
mod = py.importlib.import_module('poelis_sdk');
char(py.builtins.getattr(mod, '__version__'))
char(py.builtins.getattr(mod, '__file__'))
```

The version should match the latest PyPI release you expect, and the file path should point to the Python environment you configured with `pyenv(...)`.

## Run the Example Script

Open `try_poelis_matlab.m`, set your SDK key (from Settings → SDK Keys in Poelis), replace the demo paths with real Poelis paths, and run the script.

The toolbox supports:

- Listing workspaces, products, and child nodes
- Reading values and property metadata
- Updating draft properties
- MATLAB-native type conversion for common Python return values

## Important Usage Notes

- Property paths must include an explicit item before the final property name.
- Read examples:
  - `workspace.product.item.property`
  - `workspace.product.baseline.item.property`
- Write examples:
  - `workspace.product.draft.item.property`
  - `workspace.product.item.property` also works and is routed through draft
- Versioned properties (`.v1`, `.v2`, `.baseline`) are read-only.
- Write operations require `EDITOR` role access.

## Maintainer Release Workflow

Keep the toolbox version aligned with the Python SDK version in `pyproject.toml`.

1. Merge the MATLAB wrapper changes.
2. Bump `project.version` in `pyproject.toml`.
3. Set the toolbox version in `toolbox.prj` to the same version number.
4. Merge to `main`.

Publish CI then:
- uploads `poelis-sdk` to PyPI
- creates git tag `vX.Y.Z` and a GitHub Release
- packages `dist/PoelisToolbox-<version>.mltbx` with MATLAB on the runner and attaches it to that release

Tell users to:
- download/install the new `.mltbx` from the GitHub Release
- run `pip install -U poelis-sdk`
- restart MATLAB, or run `terminate(pyenv)` if Python runs out of process
- verify with `poelis_sdk.checkInstallation()`

Local packaging (optional):

```matlab
addpath("scripts");
outputFile = package_matlab_toolbox()
```

`package_matlab_toolbox` reads the metadata from `src/poelis_matlab/toolbox.prj`, checks that the toolbox version matches `pyproject.toml`, and writes `dist/PoelisToolbox-<version>.mltbx`.

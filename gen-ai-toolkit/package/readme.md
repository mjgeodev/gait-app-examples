## Packaging GAIT

There are two approaches to distributing GAIT with compiled binaries:

### 1. Platform-specific wheels (recommended)

Binary wheels integrate Nuitka compilation into the standard Python build system.
The compiled `.so`/`.pyd` is packaged inside a platform-tagged wheel that can be
installed with `pip install` like any other package.

```bash
# From the repo root — requires nuitka, ordered-set, hatchling, build
uv pip install nuitka ordered-set hatchling build
GAIT_BUILD_BINARY=1 python -m build --wheel --no-isolation

# Or use the convenience script
./build_wheels.sh
```

See the main [README](/README.md#build-platform-specific-binary-wheel-nuitka) for
full details on building for each platform.

### 2. Zip archive (legacy)

The zip archive can be created via **`package.sh`** (bash) or **`gait-package`** (Python CLI).

#### package.sh

The package.sh script is used to package the GAIT binary along with other files and sample notebooks that a customer
will use to get going with GAIT. There are a few things to know about running the package script.

### OS

The package script will compile the python binary for whichever OS you are running it on. So, if running the script manually,
run it on a machine with the same Operating System as the customer the binary will be delivered to.

**Windows**

Windows cannot natively run bash scripts, however git comes with bash built in. In order to run the package script on a
Windows machine, first install git and open a git bash window.

### Python Version

The python binary will be compiled with whichever version of python your current environment is using. ArcGIS Pro 3.5 uses Python 3.11, while ArcGIS Pro 3.6 uses python 3.13. 
See [This Readme](/README.md) for instructions to configure a virtual environment with the desired python version.

### Nuitka

Make sure to install Nuitka

```
pip install -U nuitka
```

### Usage

The package script can be run either from the /package directory, or the root directory of this repo.

Usage is as follows:

```
bash package.sh -O [Operating System] -P [Pro Version] -E [Extra Extras]
```

Valid values for the input parameters are:

- Operating System (required): `windows`, `macOS`, or `linux`

- Pro Version (optional): `3.5` or `3.6`. Defaults to 3.6.

- Extra Extras (optional): Comma-separated list of additional `pyproject.toml` extras to include in the
  shipped `requirements.txt`. For example, `-E "duckdb,postgres"` appends those extras to the base set.
  See `[project.optional-dependencies]` in `pyproject.toml` for available names.



### Output

The package script will produce a gait_{version}_{date}.zip which contains:

- The GAIT python binary (for whichever OS this is being run in)
- A .pyi file created along with the binary
- requirements.txt
  - Generated from `pyproject.toml` extras at build time (base deps + `fastapi` + ArcGIS pins from `-P`, plus any `-E` extras)
- readme.md - a setup guide
- The following folders copied from the repo:
  - Examples
  - Notebooks
  - Fastapi

The package.zip will be placed into the dist folder

#### gait-package (Python CLI)

A cross-platform Python alternative to `package.sh` with the same behavior —
copies source files, generates `requirements.txt` from `pyproject.toml` extras,
cleans sensitive files, builds a binary wheel via Nuitka, and produces a `.zip`
in `dist/{OS}/`.

```bash
# Requires nuitka + build toolchain
pip install nuitka ordered-set hatchling build

# Run from the repo root
gait-package -O macOS -P 3.6
gait-package -O windows -P 3.5 -E "duckdb,postgres"
gait-package                    # auto-detects OS, no ArcGIS pins
```

Valid values for the input parameters are:

- `-O` / `--os` (optional): `windows`, `macOS`, or `linux`. Auto-detected if omitted.
- `-P` / `--pro-version` (optional): `3.5` or `3.6`. Omit for non-ArcGIS builds.
- `-E` / `--extras` (optional): Comma-separated additional `pyproject.toml` extras.
# -*- coding: utf-8 -*-
"""Custom hatch build hook that compiles gait with Nuitka for platform wheels.

Activated by setting ``GAIT_BUILD_BINARY=1`` in the environment. When the
variable is absent or falsy, the hook is a no-op and a normal pure-Python
wheel is produced (``py3-none-any``).

When enabled the hook:
1. Runs ``python -m nuitka --mode=package src/gait`` to compile every
   module into platform-native shared objects (``.so`` on Linux/macOS,
   ``.pyd`` on Windows).
2. Uses ``force_include`` to replace the source ``src/gait`` package with
   the Nuitka output, and clears the default ``packages`` config so the
   original ``.py`` files are excluded from the wheel.
3. Sets a platform tag so the resulting wheel is
   ``cp3XY-cp3XY-linux_x86_64`` (or the equivalent for macOS / Windows /
   aarch64, where ``XY`` matches the build interpreter).  A ``manylinux``
   tag is used only when ``GAIT_MANYLINUX`` is set (e.g.
   ``GAIT_MANYLINUX=manylinux_2_28``) or after running ``auditwheel
   repair`` on the resulting wheel.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


def _platform_tag() -> str:
    """Return a PEP 425 platform tag for the current system.

    On Linux the tag defaults to the value of ``GAIT_MANYLINUX`` (e.g.
    ``manylinux_2_28``) when set.  When unset or empty, the tag is derived
    from ``sysconfig.get_platform()`` so the wheel honestly reflects the
    build environment instead of unconditionally claiming manylinux_2_28
    compatibility.  Set ``GAIT_MANYLINUX=manylinux_2_28`` explicitly (or
    run ``auditwheel repair``) when building inside a known manylinux
    container.
    """
    machine = platform.machine().lower()
    system = platform.system().lower()

    if system == "linux":
        arch = {"x86_64": "x86_64", "aarch64": "aarch64"}.get(machine, machine)
        manylinux = os.environ.get("GAIT_MANYLINUX", "").strip()
        if manylinux:
            # Caller guarantees compatibility (e.g. inside a manylinux container).
            return f"{manylinux}_{arch}"
        # Derive from sysconfig — produces e.g. "linux-x86_64" or
        # "linux-aarch64".  Replace hyphens/dots for PEP 425.
        plat = sysconfig.get_platform().replace("-", "_").replace(".", "_")
        return plat
    elif system == "darwin":
        # Prefer MACOSX_DEPLOYMENT_TARGET env var so CI can pin a stable tag.
        # If unset, read from sysconfig but clamp to a minimum of 11.0
        env_target = os.environ.get("MACOSX_DEPLOYMENT_TARGET", "").strip()
        sysconfig_target = str(sysconfig.get_config_var("MACOSX_DEPLOYMENT_TARGET") or "")
        if env_target:
            ver = env_target
        elif sysconfig_target:
            try:
                major = int(sysconfig_target.split(".")[0])
                ver = sysconfig_target if major >= 11 else "11.0"
            except (ValueError, IndexError):
                ver = "11.0"
        else:
            ver = "11.0"
        ver = ver.replace(".", "_")
        arch = {"arm64": "arm64", "x86_64": "x86_64"}.get(machine, "universal2")
        return f"macosx_{ver}_{arch}"
    elif system == "windows":
        # PEP 425 tags: win32, win_amd64, win_arm64
        tag = {"amd64": "win_amd64", "x86": "win32", "arm64": "win_arm64"}.get(machine)
        if not tag:
            raise RuntimeError(f"Unsupported Windows architecture: {machine}")
        return tag
    else:
        raise RuntimeError(f"Unsupported platform: {system} {machine}")


def _python_tag() -> tuple[str, str]:
    """Return (interpreter_tag, abi_tag) for the running interpreter.

    Derives tags from ``sysconfig.get_config_var("SOABI")`` so that ABI
    variants (e.g. free-threaded ``cp313t``) are correctly represented.
    Falls back to a simple ``cpXY`` tag when SOABI is unavailable.
    """
    v = sys.version_info
    fallback = f"cp{v.major}{v.minor}"

    soabi = sysconfig.get_config_var("SOABI") or ""
    # SOABI looks like "cpython-313-darwin" or "cpython-313t-x86_64-linux-gnu"
    parts = soabi.split("-")
    if len(parts) >= 2 and parts[0] == "cpython":
        abi = "cp" + parts[1]          # e.g. "cp313" or "cp313t"
        interpreter = "cp" + parts[1].rstrip("t")  # e.g. "cp313"
        # Free-threaded builds: interpreter == cp313, abi == cp313t
        # Normal builds: both are the same, e.g. cp313
        return interpreter, abi

    return fallback, fallback


class NuitkaBuildHook(BuildHookInterface):
    """Hatch build hook that optionally compiles gait with Nuitka."""

    PLUGIN_NAME = "custom"

    def initialize(self, version: str, build_data: dict) -> None:  # noqa: D401
        if os.environ.get("GAIT_BUILD_BINARY", "").lower() not in ("1", "true", "yes"):
            return

        # Preflight: Nuitka must be importable in the current environment.
        # Because Nuitka is a compiler it cannot be installed into the
        # ephemeral isolated build env that `python -m build` creates, so
        # callers MUST use `--no-isolation` and have the full toolchain
        # pre-installed: nuitka, ordered-set, hatchling, and build.
        try:
            import nuitka  # noqa: F401
        except ModuleNotFoundError:
            raise RuntimeError(
                "[nuitka-binary] Nuitka is not installed.  Binary wheel builds require "
                "the full toolchain in the current environment:\n"
                "    pip install nuitka ordered-set hatchling build\n"
                "Then build with --no-isolation:\n"
                "    GAIT_BUILD_BINARY=1 python -m build --wheel --no-isolation"
            ) from None

        root = Path(self.root)
        src_dir = root / "src" / "gait"
        build_dir = root / "build" / "nuitka"

        # Clean previous build
        if build_dir.exists():
            shutil.rmtree(build_dir)
        build_dir.mkdir(parents=True)

        # Run Nuitka
        print(f"[nuitka-binary] Compiling {src_dir} ...")
        subprocess.run(
            [
                sys.executable, "-m", "nuitka",
                "--remove-output",
                "--mode=package",
                f"--output-dir={build_dir}",
                str(src_dir),
            ],
            check=True,
        )

        # Nuitka --mode=package produces either:
        #   a) A single .so/.pyd (e.g. gait.cpython-311-darwin.so) + .pyi stub
        #   b) A gait/ directory tree (older Nuitka versions)
        # We normalise both into a gait/ package directory for the wheel.
        compiled = build_dir / "gait"
        # Derive the expected extension suffix from sysconfig so we don't
        # hard-code platform-specific patterns.  EXT_SUFFIX is e.g.
        # ".cpython-311-darwin.so", ".cpython-313t-x86_64-linux-gnu.so",
        # or ".pyd" on Windows.
        ext_suffix = sysconfig.get_config_var("EXT_SUFFIX") or ""
        so_files = list(build_dir.glob(f"gait{ext_suffix}")) if ext_suffix else []
        # Fallback: match any gait.* file with a known extension suffix in case
        # Nuitka uses a slightly different naming convention.
        if not so_files:
            so_files = [
                f for f in build_dir.iterdir()
                if f.name.startswith("gait.") and f.suffix in (".so", ".pyd")
            ]

        if so_files and not compiled.is_dir():
            # Case (a): single compiled .so/.pyd — wrap it in a package dir
            # so pip installs it as an importable `gait` package.
            compiled.mkdir()
            for f in so_files:
                shutil.move(str(f), compiled / f.name)
            # Create a thin __init__.py that loads the compiled extension
            # by filename via importlib, since the .so stem (e.g.
            # "gait.cpython-311-darwin") contains dots/hyphens and is not
            # a valid Python import target.
            so_filename = so_files[0].name  # e.g. "gait.cpython-311-darwin.so"
            init = compiled / "__init__.py"
            init.write_text(
                "# Auto-generated: load Nuitka-compiled binary extension\n"
                "import importlib.util as _iu, os as _os, sys as _sys\n"
                "_here = _os.path.dirname(_os.path.abspath(__file__))\n"
                f"_so = _os.path.join(_here, {so_filename!r})\n"
                "# Pass submodule_search_locations so the loaded module behaves\n"
                "# as a package — without this, 'import gait.dialog' etc. and\n"
                "# the co-located __version__.py would be unreachable.\n"
                "_spec = _iu.spec_from_file_location(\n"
                "    'gait', _so, submodule_search_locations=[_here])\n"
                "if _spec is None or _spec.loader is None:\n"
                "    raise RuntimeError(\n"
                "        f'Failed to load compiled gait extension from {_so}. '\n"
                "        'The file may be missing, corrupt, or built for a different platform.'\n"
                "    )\n"
                "_mod = _iu.module_from_spec(_spec)\n"
                "_mod.__path__ = [_here]\n"
                "_sys.modules[__name__] = _mod\n"
                "_spec.loader.exec_module(_mod)\n"
            )
            # Move the .pyi stub too if it exists
            pyi = build_dir / "gait.pyi"
            if pyi.exists():
                shutil.move(str(pyi), compiled / "__init__.pyi")
        elif compiled.is_dir():
            # Case (b): Nuitka produced a directory (older behaviour)
            pass
        else:
            raise RuntimeError(
                f"[nuitka-binary] Could not find compiled gait output under {build_dir}. "
                f"Contents: {list(build_dir.rglob('*'))}"
            )

        # Preserve __version__.py as plain text (needed for import-time version)
        version_src = src_dir / "__version__.py"
        if version_src.exists():
            shutil.copy(version_src, compiled / "__version__.py")

        # Tell hatchling to use the compiled directory as the package source.
        # We point force_include at the compiled tree → gait/ in the wheel,
        # and exclude the original source so there are no duplicate entries.
        build_data["force_include"] = {
            str(compiled): "gait",
        }

        # Prevent hatchling from also including the original src/gait/ source
        # tree.  Clearing ``packages`` to an empty list means hatchling won't
        # auto-discover any source packages; only the ``force_include`` entries
        # above end up in the wheel.  If the project adds additional packages
        # beyond src/gait, they would need to be added to force_include as well.
        self.build_config.target_config["packages"] = []

        # Set platform-specific wheel tags (no longer pure Python).
        interp, abi = _python_tag()
        build_data["tag"] = f"{interp}-{abi}-{_platform_tag()}"

        print(f"[nuitka-binary] Wheel tag: {build_data['tag']}")
        print(f"[nuitka-binary] Using compiled output from: {compiled}")

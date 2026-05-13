# -*- coding: utf-8 -*-
"""Tests for hatch_build.py wheel-tagging helpers and hook enabled/disabled logic."""

from __future__ import annotations

import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from hatch_build import NuitkaBuildHook, _platform_tag, _python_tag


# ---------------------------------------------------------------------------
# _python_tag
# ---------------------------------------------------------------------------


class TestPythonTag:
    def test_normal_cpython(self):
        with patch("hatch_build.sysconfig.get_config_var", return_value="cpython-313-darwin"):
            interp, abi = _python_tag()
        assert interp == "cp313"
        assert abi == "cp313"

    def test_free_threaded_cpython(self):
        with patch("hatch_build.sysconfig.get_config_var", return_value="cpython-313t-x86_64-linux-gnu"):
            interp, abi = _python_tag()
        assert interp == "cp313"
        assert abi == "cp313t"

    def test_fallback_when_soabi_empty(self):
        with (
            patch("hatch_build.sysconfig.get_config_var", return_value=""),
            patch("hatch_build.sys") as mock_sys,
        ):
            mock_sys.version_info = MagicMock(major=3, minor=11)
            interp, abi = _python_tag()
        assert interp == "cp311"
        assert abi == "cp311"

    def test_fallback_when_soabi_none(self):
        with (
            patch("hatch_build.sysconfig.get_config_var", return_value=None),
            patch("hatch_build.sys") as mock_sys,
        ):
            mock_sys.version_info = MagicMock(major=3, minor=12)
            interp, abi = _python_tag()
        assert interp == "cp312"
        assert abi == "cp312"

    def test_non_cpython_soabi_falls_back(self):
        with (
            patch("hatch_build.sysconfig.get_config_var", return_value="pypy39-pp73-linux-gnu"),
            patch("hatch_build.sys") as mock_sys,
        ):
            mock_sys.version_info = MagicMock(major=3, minor=9)
            interp, abi = _python_tag()
        assert interp == "cp39"
        assert abi == "cp39"


# ---------------------------------------------------------------------------
# _platform_tag
# ---------------------------------------------------------------------------


class TestPlatformTag:
    def test_linux_default_from_sysconfig(self):
        with (
            patch("hatch_build.platform.machine", return_value="x86_64"),
            patch("hatch_build.platform.system", return_value="Linux"),
            patch("hatch_build.sysconfig.get_platform", return_value="linux-x86_64"),
            patch.dict("os.environ", {}, clear=False),
        ):
            # Ensure GAIT_MANYLINUX is not set
            import os

            os.environ.pop("GAIT_MANYLINUX", None)
            tag = _platform_tag()
        assert tag == "linux_x86_64"

    def test_linux_manylinux_env_var(self):
        with (
            patch("hatch_build.platform.machine", return_value="x86_64"),
            patch("hatch_build.platform.system", return_value="Linux"),
            patch.dict("os.environ", {"GAIT_MANYLINUX": "manylinux_2_28"}),
        ):
            tag = _platform_tag()
        assert tag == "manylinux_2_28_x86_64"

    def test_linux_aarch64(self):
        with (
            patch("hatch_build.platform.machine", return_value="aarch64"),
            patch("hatch_build.platform.system", return_value="Linux"),
            patch.dict("os.environ", {"GAIT_MANYLINUX": "manylinux_2_28"}),
        ):
            tag = _platform_tag()
        assert tag == "manylinux_2_28_aarch64"

    def test_linux_manylinux_env_var_stripped(self):
        with (
            patch("hatch_build.platform.machine", return_value="x86_64"),
            patch("hatch_build.platform.system", return_value="Linux"),
            patch.dict("os.environ", {"GAIT_MANYLINUX": "  "}),
            patch("hatch_build.sysconfig.get_platform", return_value="linux-x86_64"),
        ):
            tag = _platform_tag()
        assert tag == "linux_x86_64"

    def test_macos_arm64(self):
        with (
            patch("hatch_build.platform.machine", return_value="arm64"),
            patch("hatch_build.platform.system", return_value="Darwin"),
            patch("hatch_build.sysconfig.get_config_var", return_value="14.0"),
        ):
            tag = _platform_tag()
        assert tag == "macosx_14_0_arm64"

    def test_macos_x86_64(self):
        with (
            patch("hatch_build.platform.machine", return_value="x86_64"),
            patch("hatch_build.platform.system", return_value="Darwin"),
            patch("hatch_build.sysconfig.get_config_var", return_value="11.0"),
        ):
            tag = _platform_tag()
        assert tag == "macosx_11_0_x86_64"

    def test_macos_fallback_version(self):
        with (
            patch("hatch_build.platform.machine", return_value="arm64"),
            patch("hatch_build.platform.system", return_value="Darwin"),
            patch("hatch_build.sysconfig.get_config_var", return_value=None),
        ):
            tag = _platform_tag()
        assert tag == "macosx_11_0_arm64"

    def test_windows_amd64(self):
        with (
            patch("hatch_build.platform.machine", return_value="AMD64"),
            patch("hatch_build.platform.system", return_value="Windows"),
        ):
            tag = _platform_tag()
        assert tag == "win_amd64"

    def test_windows_arm64(self):
        with (
            patch("hatch_build.platform.machine", return_value="ARM64"),
            patch("hatch_build.platform.system", return_value="Windows"),
        ):
            tag = _platform_tag()
        assert tag == "win_arm64"

    def test_windows_unsupported_arch(self):
        with (
            patch("hatch_build.platform.machine", return_value="ia64"),
            patch("hatch_build.platform.system", return_value="Windows"),
        ):
            with pytest.raises(RuntimeError, match="Unsupported Windows architecture"):
                _platform_tag()

    def test_unsupported_platform(self):
        with (
            patch("hatch_build.platform.machine", return_value="sparc"),
            patch("hatch_build.platform.system", return_value="SunOS"),
        ):
            with pytest.raises(RuntimeError, match="Unsupported platform"):
                _platform_tag()


# ---------------------------------------------------------------------------
# NuitkaBuildHook enabled/disabled
# ---------------------------------------------------------------------------


class TestHookEnabledDisabled:
    def _make_hook(self):
        hook = NuitkaBuildHook.__new__(NuitkaBuildHook)
        # root is a read-only property backed by a name-mangled attribute
        hook._BuildHookInterface__root = "/tmp/fake"
        hook._BuildHookInterface__config = {}
        hook._BuildHookInterface__build_config = MagicMock()
        return hook

    @pytest.mark.parametrize("val", ["", "0", "false", "no", "nope"])
    def test_disabled_when_env_falsy(self, val):
        hook = self._make_hook()
        build_data = {}
        with patch.dict("os.environ", {"GAIT_BUILD_BINARY": val}):
            hook.initialize("standard", build_data)
        # Should be a no-op: no tag set, no force_include
        assert "tag" not in build_data
        assert "force_include" not in build_data

    def test_disabled_when_env_absent(self):
        hook = self._make_hook()
        build_data = {}
        with patch.dict("os.environ", {}, clear=False):
            import os

            os.environ.pop("GAIT_BUILD_BINARY", None)
            hook.initialize("standard", build_data)
        assert "tag" not in build_data

    @pytest.mark.parametrize("val", ["1", "true", "yes", "TRUE", "Yes"])
    def test_enabled_requires_nuitka(self, val):
        hook = self._make_hook()
        build_data = {}
        import builtins
        real_import = builtins.__import__

        def _no_nuitka(name, *args, **kwargs):
            if name == "nuitka":
                raise ModuleNotFoundError(f"No module named '{name}'")
            return real_import(name, *args, **kwargs)

        with (
            patch.dict("os.environ", {"GAIT_BUILD_BINARY": val}),
            patch("builtins.__import__", side_effect=_no_nuitka),
        ):
            with pytest.raises(RuntimeError, match="Nuitka is not installed"):
                hook.initialize("standard", build_data)


# ---------------------------------------------------------------------------
# NuitkaBuildHook — Nuitka output normalization
# ---------------------------------------------------------------------------


class TestNuitkaOutputNormalization:
    """Test the compiled-output detection and reshaping logic.

    We mock subprocess.run (so Nuitka never actually runs) and instead
    create fake Nuitka output trees under a real tmp directory, then
    verify the hook correctly normalises them.
    """

    SO_NAME = "gait.cpython-313-darwin.so"

    def _make_hook(self, root: Path):
        hook = NuitkaBuildHook.__new__(NuitkaBuildHook)
        hook._BuildHookInterface__root = str(root)
        hook._BuildHookInterface__config = {}
        mock_build_config = MagicMock()
        mock_build_config.target_config = {}
        hook._BuildHookInterface__build_config = mock_build_config
        return hook

    def _run_hook(self, hook, build_data, *, nuitka_side_effect=None, sysconfig_side_effect=None):
        """Run hook.initialize with Nuitka mocked out."""
        fake_nuitka = types.ModuleType("nuitka")

        def noop_run(*args, **kwargs):
            if nuitka_side_effect:
                nuitka_side_effect()

        cfg_effect = sysconfig_side_effect or self._sysconfig_side_effect

        with (
            patch.dict("os.environ", {"GAIT_BUILD_BINARY": "1"}),
            patch.dict("sys.modules", {"nuitka": fake_nuitka}),
            patch("hatch_build.subprocess.run", side_effect=noop_run),
            patch("hatch_build.sysconfig.get_config_var", side_effect=cfg_effect),
            patch("hatch_build._python_tag", return_value=("cp313", "cp313")),
            patch("hatch_build._platform_tag", return_value="macosx_14_0_arm64"),
        ):
            hook.initialize("standard", build_data)

    @staticmethod
    def _sysconfig_side_effect(key):
        if key == "EXT_SUFFIX":
            return ".cpython-313-darwin.so"
        if key == "SOABI":
            return "cpython-313-darwin"
        if key == "MACOSX_DEPLOYMENT_TARGET":
            return "14.0"
        return None

    def test_single_so_wrapped_in_package(self, tmp_path):
        """Case (a): single .so file → wrapped in gait/ with __init__.py."""
        # Set up fake project structure
        src_gait = tmp_path / "src" / "gait"
        src_gait.mkdir(parents=True)
        (src_gait / "__version__.py").write_text('__version__ = "1.2.3"\n')
        (src_gait / "__init__.py").write_text("# source init\n")

        build_dir = tmp_path / "build" / "nuitka"
        build_dir.mkdir(parents=True)

        hook = self._make_hook(tmp_path)
        build_data = {}

        # Simulate Nuitka producing a single .so after subprocess.run
        def create_so():
            (build_dir / self.SO_NAME).write_bytes(b"\x00fake-so")

        self._run_hook(hook, build_data, nuitka_side_effect=create_so)

        compiled = build_dir / "gait"
        # .so moved into gait/ directory
        assert (compiled / self.SO_NAME).exists()
        assert not (build_dir / self.SO_NAME).exists()

        # __init__.py generated with correct so_filename
        init = compiled / "__init__.py"
        assert init.exists()
        init_text = init.read_text()
        assert self.SO_NAME in init_text
        assert "spec_from_file_location" in init_text

        # __version__.py preserved
        assert (compiled / "__version__.py").exists()
        assert "1.2.3" in (compiled / "__version__.py").read_text()

        # build_data configured correctly
        assert build_data["force_include"] == {str(compiled): "gait"}
        assert build_data["tag"] == "cp313-cp313-macosx_14_0_arm64"
        assert hook.build_config.target_config["packages"] == []

    def test_single_so_with_pyi_stub(self, tmp_path):
        """Case (a) with .pyi stub: stub renamed to __init__.pyi."""
        src_gait = tmp_path / "src" / "gait"
        src_gait.mkdir(parents=True)
        (src_gait / "__version__.py").write_text('__version__ = "1.0.0"\n')
        (src_gait / "__init__.py").write_text("")

        build_dir = tmp_path / "build" / "nuitka"
        build_dir.mkdir(parents=True)

        hook = self._make_hook(tmp_path)
        build_data = {}

        def create_so_and_pyi():
            (build_dir / self.SO_NAME).write_bytes(b"\x00fake-so")
            (build_dir / "gait.pyi").write_text("# type stub\n")

        self._run_hook(hook, build_data, nuitka_side_effect=create_so_and_pyi)

        compiled = build_dir / "gait"
        assert (compiled / "__init__.pyi").exists()
        assert "type stub" in (compiled / "__init__.pyi").read_text()
        # Original stub should be moved, not copied
        assert not (build_dir / "gait.pyi").exists()

    def test_directory_output_passthrough(self, tmp_path):
        """Case (b): Nuitka produces a gait/ directory tree directly."""
        src_gait = tmp_path / "src" / "gait"
        src_gait.mkdir(parents=True)
        (src_gait / "__version__.py").write_text('__version__ = "2.0.0"\n')
        (src_gait / "__init__.py").write_text("")

        build_dir = tmp_path / "build" / "nuitka"
        build_dir.mkdir(parents=True)

        hook = self._make_hook(tmp_path)
        build_data = {}

        def create_dir_output():
            gait_dir = build_dir / "gait"
            gait_dir.mkdir()
            (gait_dir / "__init__.so").write_bytes(b"\x00compiled")
            (gait_dir / "dialog.so").write_bytes(b"\x00compiled")

        self._run_hook(hook, build_data, nuitka_side_effect=create_dir_output)

        compiled = build_dir / "gait"
        assert compiled.is_dir()
        # Should not generate __init__.py (directory case is a passthrough)
        # but __version__.py should still be copied
        assert (compiled / "__version__.py").exists()
        assert "2.0.0" in (compiled / "__version__.py").read_text()
        assert build_data["force_include"] == {str(compiled): "gait"}

    def test_no_output_raises_error(self, tmp_path):
        """Neither .so nor directory found → RuntimeError."""
        src_gait = tmp_path / "src" / "gait"
        src_gait.mkdir(parents=True)
        (src_gait / "__init__.py").write_text("")

        build_dir = tmp_path / "build" / "nuitka"
        build_dir.mkdir(parents=True)

        hook = self._make_hook(tmp_path)
        build_data = {}

        # Nuitka "runs" but produces nothing
        with pytest.raises(RuntimeError, match="Could not find compiled gait output"):
            self._run_hook(hook, build_data)

    def test_fallback_so_detection(self, tmp_path):
        """Fallback detection: .so with unexpected naming still found."""
        src_gait = tmp_path / "src" / "gait"
        src_gait.mkdir(parents=True)
        (src_gait / "__version__.py").write_text('__version__ = "3.0.0"\n')
        (src_gait / "__init__.py").write_text("")

        build_dir = tmp_path / "build" / "nuitka"
        build_dir.mkdir(parents=True)

        hook = self._make_hook(tmp_path)
        build_data = {}

        # Simulate a .so with a different naming convention than EXT_SUFFIX
        def create_unusual_so():
            (build_dir / "gait.cpython-313-unknown.so").write_bytes(b"\x00fake")

        # EXT_SUFFIX won't match the unusual filename, forcing fallback detection
        def mismatched_cfg(key):
            if key == "EXT_SUFFIX":
                return ".cpython-313-darwin.so"  # won't match the unusual name
            return self._sysconfig_side_effect(key)

        self._run_hook(
            hook, build_data,
            nuitka_side_effect=create_unusual_so,
            sysconfig_side_effect=mismatched_cfg,
        )

        compiled = build_dir / "gait"
        assert compiled.is_dir()
        assert (compiled / "gait.cpython-313-unknown.so").exists()
        assert (compiled / "__init__.py").exists()

    def test_previous_build_dir_cleaned(self, tmp_path):
        """Existing build/nuitka/ is removed before Nuitka runs."""
        src_gait = tmp_path / "src" / "gait"
        src_gait.mkdir(parents=True)
        (src_gait / "__version__.py").write_text('__version__ = "1.0.0"\n')
        (src_gait / "__init__.py").write_text("")

        build_dir = tmp_path / "build" / "nuitka"
        build_dir.mkdir(parents=True)
        stale_file = build_dir / "stale_artifact.so"
        stale_file.write_bytes(b"\x00stale")

        hook = self._make_hook(tmp_path)
        build_data = {}

        def create_so():
            (build_dir / self.SO_NAME).write_bytes(b"\x00fresh")

        self._run_hook(hook, build_data, nuitka_side_effect=create_so)

        # Stale file should have been wiped
        assert not stale_file.exists()
        # Fresh output should be there
        assert (build_dir / "gait" / self.SO_NAME).exists()

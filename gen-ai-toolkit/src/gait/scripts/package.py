#!/usr/bin/env python3
"""
Package distribution script for G.AI.T

This script:
1. Collects source files (examples, notebooks, fastapi, toolboxes, graphs, skills)
2. Generates requirements.txt from pyproject.toml extras (single source of truth)
3. Cleans sensitive/unnecessary files (mirrors .gitignore rules)
4. Builds a platform-specific binary wheel via Nuitka + hatch_build.py
5. Creates a distributable archive (.zip or .tar.gz via --format/-F) placed in dist/{OS}/

Extra resolution logic:
- Base extras always include ``fastapi``.
- ArcGIS Pro 3.5 adds ``arcgis35``; any other Pro version adds ``arcgis36``.
- macOS and Linux builds automatically add the ``mac-linux`` extra.
- Additional extras may be appended at call time via ``--extras``/``-E``.
"""

import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import typer

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # type: ignore[import-not-found]

import gait

app = typer.Typer()


# ---------------------------------------------------------------------------
# Ignore patterns used during copytree (coarse first pass).
# ---------------------------------------------------------------------------
_ignore_patterns = shutil.ignore_patterns(
    "*.env",
    ".DS_Store",
    ".claude",
    ".ipynb_checkpoints",
    "__pycache__",
    "*.pyc",
    ".git",
    "node_modules",
    "scratch",
    ".chainlit",
)


def _copy_source(src_path: Path, dest: Path) -> None:
    """Copy a single source (directory or file)."""
    if src_path.is_dir():
        shutil.copytree(src_path, dest, dirs_exist_ok=True, ignore=_ignore_patterns)
    else:
        shutil.copy(src_path, dest)


def _generate_requirements(pyproject_path: Path, extras: list[str], dest: Path) -> None:
    """Generate requirements.txt from pyproject.toml extras (single source of truth).

    :param pyproject_path: Path to pyproject.toml.
    :param extras: List of extra names to include (e.g. ["fastapi", "arcgis36"]).
    :param dest: Path to write the generated requirements.txt.
    """
    data = tomllib.loads(pyproject_path.read_text())
    core = data["project"]["dependencies"]
    optional = data["project"]["optional-dependencies"]

    all_deps = core[:]
    for name in extras:
        if name not in optional:
            available = ", ".join(sorted(optional))
            print(f'ERROR: extra "{name}" not found in [project.optional-dependencies]', file=sys.stderr)
            print(f"Available extras: {available}", file=sys.stderr)
            sys.exit(1)
        all_deps.extend(optional[name])

    # Deduplicate by (package, marker) — later extras override earlier core deps.
    seen: dict[tuple[str, str], str] = {}
    for d in all_deps:
        parts = d.split(";", 1)
        spec = parts[0].strip()
        marker = parts[1].strip() if len(parts) > 1 else ""
        pkg = re.split(r"[>=<!;\[\s]", spec)[0].strip().lower().replace("-", "_")
        key = (pkg, marker)
        seen[key] = d.strip()

    dest.write_text("\n".join(seen.values()) + "\n")


def _cleanup(tmp_path: Path) -> None:
    """Remove files/dirs matching .gitignore patterns (mirrors package.sh cleanup)."""
    # Remove directory trees
    for pattern in ("node_modules", "__pycache__", ".ipynb_checkpoints"):
        for d in list(tmp_path.rglob(pattern)):
            if d.is_dir():
                shutil.rmtree(d, ignore_errors=True)

    for rel in (
        "notebooks/scratch",
        "fastapi/webapp-react/src",
        "fastapi/admin/src",
        "fastapi/chainlit/.files",
        "fastapi/.chainlit/translations",
    ):
        p = tmp_path / rel
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)

    # Remove specific files
    for rel in ("fastapi/.env", "fastapi/chainlit/.env"):
        p = tmp_path / rel
        p.unlink(missing_ok=True)

    # config*.json under fastapi/ except config_sample.json
    for p in (tmp_path / "fastapi").rglob("config*.json"):
        if p.name != "config_sample.json":
            p.unlink(missing_ok=True)

    # settings/kbase json except samples
    for p in (tmp_path / "fastapi").glob("settings*.json"):
        if p.name != "settings_sample.json":
            p.unlink(missing_ok=True)
    for p in (tmp_path / "fastapi").glob("kbase*.json"):
        if p.name != "kbase_sample.json":
            p.unlink(missing_ok=True)

    # Remove by extension
    delete_names = {".DS_Store", "reqs.txt", "feedback.db"}
    delete_exts = {".env", ".settings", ".pyd", ".pyi", ".so", ".lic", ".zip"}
    for p in list(tmp_path.rglob("*")):
        if not p.is_file():
            continue
        if p.name in delete_names or p.suffix in delete_exts:
            p.unlink(missing_ok=True)

    # SVGs except genaitoolkitlogo.svg
    for p in list(tmp_path.rglob("*.svg")):
        if p.name != "genaitoolkitlogo.svg":
            p.unlink(missing_ok=True)

    # XML files under toolboxes/
    toolboxes = tmp_path / "toolboxes"
    if toolboxes.exists():
        for p in toolboxes.rglob("*.xml"):
            p.unlink(missing_ok=True)

    # Clean up empty directories
    for dirpath, dirnames, filenames in os.walk(str(tmp_path), topdown=False):
        d = Path(dirpath)
        if d != tmp_path and not any(d.iterdir()):
            d.rmdir()


def _build_wheel() -> Path:
    """Build a platform-specific binary wheel via Nuitka + hatch_build.py.

    :return: Path to the built wheel file.
    """
    # Preflight: verify the full build toolchain is available.
    missing = []
    for mod in ("nuitka", "ordered_set", "hatchling", "build"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        print(f"ERROR: Missing required packages: {' '.join(missing)}", file=sys.stderr)
        print("       Run: pip install nuitka ordered-set hatchling build", file=sys.stderr)
        sys.exit(1)

    build_nuitka = Path("build/nuitka")
    if build_nuitka.exists():
        shutil.rmtree(build_nuitka)

    # Remove any previous wheels so we only pick up the freshly-built one.
    for whl in Path("dist").glob("gen_ai_toolkit-*.whl"):
        whl.unlink()

    print("\nBuilding platform-specific binary wheel with Nuitka...")
    env = {**os.environ, "GAIT_BUILD_BINARY": "1"}
    subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--no-isolation"],
        env=env,
        check=True,
    )

    wheels = sorted(Path("dist").glob("gen_ai_toolkit-*.whl"))
    if not wheels:
        print("ERROR: No wheel found in dist/ after build", file=sys.stderr)
        sys.exit(1)
    return wheels[0]


@app.callback(invoke_without_command=True)
def main(
    os_name: str = typer.Option("", "--os", "-O", help="Operating system: windows, macOS, or linux"),
    pro_version: str = typer.Option("", "--pro-version", "-P", help="ArcGIS Pro version: 3.5 or 3.6"),
    extra_extras: str = typer.Option("", "--extras", "-E", help="Comma-separated additional pyproject.toml extras"),
    archive_format: str = typer.Option("zip", "--format", "-F", help="Archive format: zip or tar.gz"),
) -> None:
    """Package G.AI.T for distribution."""
    # Validate archive format
    archive_format = archive_format.lower()
    if archive_format not in ("zip", "tar.gz"):
        print(f"ERROR: Unsupported format \"{archive_format}\". Use 'zip' or 'tar.gz'.", file=sys.stderr)
        sys.exit(1)

    # Resolve OS name
    if not os_name:
        os_name = {"Darwin": "macOS", "Windows": "windows", "Linux": "linux"}.get(platform.system(), platform.system())

    version = gait.__version__
    today = datetime.now().strftime("%m%d%Y")
    pro_sanitized = pro_version.replace(".", "")

    print(f"OS: {os_name}")
    print(f"PRO_VERSION: {pro_version}")
    print(f"EXTRA_EXTRAS: {extra_extras}")

    # Determine which pyproject.toml extras to include.
    # - fastapi is always included.
    # - arcgis35/arcgis36 are added based on the ArcGIS Pro version.
    # - mac-linux is added for macOS and Linux builds (sentence-transformers, torch, etc.).
    # - Any extras passed via --extras/-E are appended last.
    if pro_version == "3.5":
        extras = ["fastapi", "arcgis35"]
    elif pro_version:
        extras = ["fastapi", "arcgis36"]
    else:
        extras = ["fastapi"]
    if os_name in ("macOS", "linux"):
        extras.append("mac-linux")
    if extra_extras:
        extras.extend(e.strip() for e in extra_extras.split(",") if e.strip())
    print(f"PACKAGE_EXTRAS: {','.join(extras)}")

    # Set up temp directory
    tmp_path = Path("temp")
    if tmp_path.exists():
        shutil.rmtree(tmp_path)
    tmp_path.mkdir(parents=True)

    # Copy source files
    sources = ["examples", "notebooks", "fastapi", "toolboxes", "graphs", "skills"]
    print("\nCopying source files...")
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = []
        for src in sources:
            src_path = Path(src)
            if src_path.exists():
                futures.append(executor.submit(_copy_source, src_path, tmp_path / src_path.name))
        readme_src = Path("package/resources/readme.md")
        if readme_src.exists():
            futures.append(executor.submit(shutil.copy, readme_src, tmp_path / readme_src.name))
        for f in futures:
            f.result()

    # Generate requirements.txt from pyproject.toml extras
    print("Generating requirements.txt from pyproject.toml...")
    _generate_requirements(Path("pyproject.toml"), extras, tmp_path / "requirements.txt")

    # Clean sensitive/unnecessary files
    print("Cleaning up packaged files...")
    _cleanup(tmp_path)

    # Build wheel and copy into package
    whl_path = _build_wheel()
    wheel_dir = tmp_path / "wheel"
    wheel_dir.mkdir()
    shutil.copy(whl_path, wheel_dir / whl_path.name)
    print(f"Packaged wheel: {whl_path.name}")

    # Extract version from wheel filename
    m = re.search(r"gen_ai_toolkit-([^-]+)-", whl_path.name)
    if m:
        version = m.group(1)

    # Artifact naming (matches package.sh)
    if os_name == "windows" and pro_sanitized:
        artifact_name = f"gait_{os_name}_pro{pro_sanitized}_{version}_{today}"
    else:
        artifact_name = f"gait_{os_name}_{version}_{today}"
    print(f"Artifact Name: {artifact_name}")

    # Create archive
    ext = "tar.gz" if archive_format == "tar.gz" else "zip"
    archive_file = tmp_path / f"{artifact_name}.{ext}"
    print(f"Creating archive dist/{os_name}/{artifact_name}.{ext}...")

    if archive_format == "tar.gz":
        with tarfile.open(archive_file, "w:gz") as tf:
            for p in sorted(tmp_path.rglob("*")):
                if p == archive_file or not p.is_file():
                    continue
                tf.add(p, arcname=p.relative_to(tmp_path).as_posix())
    else:
        with zipfile.ZipFile(archive_file, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(tmp_path.rglob("*")):
                if p == archive_file or not p.is_file():
                    continue
                zf.write(p, p.relative_to(tmp_path).as_posix())

    # Place in dist directory
    dist_dir = Path("dist") / os_name
    dist_dir.mkdir(parents=True, exist_ok=True)
    for old in dist_dir.glob(f"*.{ext}"):
        old.unlink()
    dest_archive = dist_dir / f"{artifact_name}.{ext}"
    shutil.move(str(archive_file), str(dest_archive))

    # GitHub Actions output
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        gh_out_path = Path(github_output).resolve()
        if gh_out_path.is_dir() or not gh_out_path.parent.is_dir():
            raise typer.BadParameter(f"GITHUB_OUTPUT does not look like a valid file path: {gh_out_path}")
        print("Passing artifact details to GitHub Actions...")
        with open(gh_out_path, "a") as f:
            f.write(f"artifact_name={artifact_name}\n")
            f.write(f"artifact_path={dest_archive}\n")

    # Clean up temp
    print("Cleaning up temporary files...")
    shutil.rmtree(tmp_path)

    print(f"Process completed successfully. Produced {artifact_name}.{ext}")


if __name__ == "__main__":
    app()

#!/usr/bin/env bash
# build_wheels.sh — Build platform-specific binary wheels using Nuitka.
#
# Usage:
#   ./build_wheels.sh              # Build binary wheel for the current platform
#   ./build_wheels.sh --pure       # Build pure-Python wheel (no Nuitka)
#
# The script uses GAIT_BUILD_BINARY=1 to activate the Nuitka build hook
# in hatch_build.py.  Without it, a standard py3-none-any wheel is produced.
#
# Output goes to dist/:
#   Binary:  gen_ai_toolkit-{ver}-cp3XY-cp3XY-{platform}.whl
#   Pure:    gen_ai_toolkit-{ver}-py3-none-any.whl
#
# To build for all 3 platforms (Linux, macOS, Windows) you typically run this
# script once on each platform (or in CI matrix jobs).  For Linux you can use
# a manylinux container:
#
#   docker run --rm -v "$PWD":/io -w /io \
#     quay.io/pypa/manylinux_2_28_x86_64 \
#     bash -c "pip install nuitka ordered-set hatchling build && \
#       GAIT_MANYLINUX=manylinux_2_28 ./build_wheels.sh"
#
# GAIT_MANYLINUX  — Set to the manylinux compatibility level (e.g.
#   manylinux_2_28) when building inside a known manylinux container.
#   When unset, the wheel tag is derived from sysconfig.get_platform()
#   and the wheel will carry a plain linux_* tag.

set -euo pipefail
cd "$(dirname "$0")"

PURE=0
for arg in "$@"; do
    case "$arg" in
        --pure) PURE=1 ;;
        *) echo "Unknown argument: $arg"; exit 1 ;;
    esac
done

if [[ "$PURE" -eq 1 ]]; then
    echo "==> Building pure-Python wheel (no Nuitka)"
    python -m build --wheel
else
    echo "==> Building binary wheel with Nuitka"
    echo "    Platform: $(python -c 'import platform; print(platform.system(), platform.machine())')"
    # --no-isolation: reuse the current venv which has nuitka + hatchling installed
    python -c "import nuitka" 2>/dev/null || { echo "ERROR: nuitka not installed. Run: pip install nuitka ordered-set hatchling build"; exit 1; }
    GAIT_BUILD_BINARY=1 python -m build --wheel --no-isolation
fi

echo ""
echo "==> Wheels in dist/:"
ls -lh dist/*.whl

#!/bin/bash
set -euo pipefail

# User-Defined Variables
OS=""
PRO_VERSION=""
EXTRA_EXTRAS=""
FORMAT="zip"
while getopts "O:P:E:F:" flag
do
         case "${flag}" in
                O) OS=${OPTARG};;
                P) PRO_VERSION=${OPTARG};;
                E) EXTRA_EXTRAS=${OPTARG};;
                F) FORMAT=${OPTARG};;
         esac
done
echo "OS: $OS";
echo "PRO_VERSION: $PRO_VERSION";
echo "EXTRA_EXTRAS: $EXTRA_EXTRAS";
echo "FORMAT: $FORMAT";
echo "NOTE: OS should be one of: macOS, windows, linux"

# Validate format
if [[ "$FORMAT" != "zip" && "$FORMAT" != "tar.gz" ]]; then
    echo "ERROR: Unsupported format '$FORMAT'. Use 'zip' or 'tar.gz'."
    exit 1
fi
PRO_VERSION_SANITIZED="${PRO_VERSION//./}"

# Determine which pyproject.toml extras to merge into the shipped requirements.txt.
if [ "$PRO_VERSION" = "3.5" ]; then
    PACKAGE_EXTRAS="fastapi,arcgis35"
elif [ -n "$PRO_VERSION" ]; then
    PACKAGE_EXTRAS="fastapi,arcgis36"
else
    PACKAGE_EXTRAS="fastapi"
fi
if [[ "$OS" == "macOS" || "$OS" == "linux" ]]; then
    PACKAGE_EXTRAS="${PACKAGE_EXTRAS},mac-linux"
fi
if [ -n "$EXTRA_EXTRAS" ]; then
    PACKAGE_EXTRAS="${PACKAGE_EXTRAS},${EXTRA_EXTRAS}"
fi
echo "PACKAGE_EXTRAS: $PACKAGE_EXTRAS";

# Static Variables
TEMP_DIR="temp/"
DIST_DIR="dist"
MATCH_STRING="gen-ai-toolkit"
# Get the current directory name
CURRENT_DIR=$(basename "$PWD")
# Get today's date in mmddyyyy format
TODAY=$(date +%m%d%Y)

# back out to the Root directory
if [ "$CURRENT_DIR" != "$MATCH_STRING" ]; then
    echo "Current directory '$CURRENT_DIR' is not the repository root folder '$MATCH_STRING'. Going up one level."
    cd ..
    CURRENT_DIR=$(basename "$PWD")
else
    echo "Current directory '$CURRENT_DIR' is the repository root folder. Proceeding."
fi

# Verify we are now in the correct directory, exit if not
if [ "$CURRENT_DIR" != "$MATCH_STRING" ]; then
    echo "Error: Current directory '$CURRENT_DIR' still does not match repository root folder '$MATCH_STRING'."
    exit 1  # Exit with a non-zero status to indicate an error
fi

# Copy directories into temp, then remove files that should not ship.
# Clean any leftover temp directory first so stale files from a prior run
# (which may include untracked secrets/configs) cannot leak into the package.
rm -rf "$TEMP_DIR"
mkdir -p "$TEMP_DIR"
cp -r examples notebooks fastapi toolboxes graphs skills package/resources/readme.md "$TEMP_DIR"

# Generate requirements.txt from pyproject.toml extras (single source of truth).
python -c "
import re, pathlib, sys
if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib
data = tomllib.loads(pathlib.Path('pyproject.toml').read_text())
core = data['project']['dependencies']
extras = data['project']['optional-dependencies']
all_deps = core[:]
for name in '${PACKAGE_EXTRAS}'.split(','):
    name = name.strip()
    if name not in extras:
        print('ERROR: extra \"' + name + '\" not found in [project.optional-dependencies]', file=sys.stderr)
        print('Available extras: ' + ', '.join(sorted(extras)), file=sys.stderr)
        sys.exit(1)
    all_deps.extend(extras[name])
# Deduplicate by (package, marker) — later extras override earlier core deps.
seen = {}
for d in all_deps:
    parts = d.split(';', 1)
    spec = parts[0].strip()
    marker = parts[1].strip() if len(parts) > 1 else ''
    pkg = re.split(r'[>=<!\\[\\s]', spec)[0].strip().lower().replace('-', '_')
    key = (pkg, marker)
    seen[key] = d.strip()
print('\n'.join(seen.values()))
" > "${TEMP_DIR}requirements.txt"

# Remove files/dirs matching .gitignore patterns (mirrors .gitignore).
cd "$TEMP_DIR"
find . -type d \( -name node_modules -o -name __pycache__ -o -name .ipynb_checkpoints \) -exec rm -rf {} + 2>/dev/null || true
rm -rf notebooks/scratch
rm -rf fastapi/webapp-react/src fastapi/admin/src
rm -f  fastapi/.env fastapi/chainlit/.env
find ./fastapi -name 'config*.json' ! -name 'config_sample.json' -delete 2>/dev/null || true
rm -rf fastapi/chainlit/.files fastapi/.chainlit/translations
# Remove settings/kbase json files but keep the samples
find . -path './fastapi/settings*.json' ! -name 'settings_sample.json' -delete 2>/dev/null || true
find . -path './fastapi/kbase*.json' ! -name 'kbase_sample.json' -delete 2>/dev/null || true
# Remove by extension
find . -type f \( -name '*.env' -o -name '*.settings' -o -name '*.pyd' \
  -o -name '*.pyi' -o -name '*.so' -o -name '*.lic' -o -name '*.zip' \
  -o -name '.DS_Store' -o -name 'reqs.txt' -o -name 'feedback.db' \) -delete
# Remove SVGs except genaitoolkitlogo.svg
find . -type f -name '*.svg' ! -name 'genaitoolkitlogo.svg' -delete
find . -name '*.xml' -path '*/toolboxes/*' -delete 2>/dev/null || true
# Clean up empty directories
find . -type d -empty -delete 2>/dev/null || true
cd ..

# Build a platform-specific binary wheel using Nuitka via hatch_build.py.
# The wheel lands in dist/ and is then copied into the package.
echo "Building platform-specific binary wheel with Nuitka..."
# Preflight: verify the full build toolchain is available.
MISSING=""
for mod in nuitka ordered_set hatchling build; do
    python -c "import $mod" 2>/dev/null || MISSING="$MISSING $mod"
done
if [ -n "$MISSING" ]; then
    echo "ERROR: Missing required packages:$MISSING"
    echo "       Run: pip install nuitka ordered-set hatchling build"
    exit 1
fi
rm -rf build/nuitka
# Remove any previous wheels so we only pick up the freshly-built one.
rm -f dist/gen_ai_toolkit-*.whl
GAIT_BUILD_BINARY=1 python -m build --wheel --no-isolation

# Copy the freshly-built wheel into the package.
mkdir -p "${TEMP_DIR}wheel/"
BUILT_WHL=$(ls dist/gen_ai_toolkit-*.whl 2>/dev/null | head -1 || true)
if [ -z "$BUILT_WHL" ]; then
    echo "ERROR: No wheel found in dist/ after build"; exit 1
fi
cp "$BUILT_WHL" "${TEMP_DIR}wheel/"
echo "Packaged wheel: $(basename "$BUILT_WHL")"

# Extract version from the wheel filename (gen_ai_toolkit-X.Y.Z-...)
VERSION=$(basename "$BUILT_WHL" | sed 's/gen_ai_toolkit-\([^-]*\)-.*/\1/')
cd "$TEMP_DIR"

# Define the artifact name based on OS and PRO version
if [[ "$OS" == "windows" ]]; then
  if [[ -n "${PRO_VERSION_SANITIZED}" ]]; then
    ARTIFACT_NAME="gait_${OS}_pro${PRO_VERSION_SANITIZED}_${VERSION}_${TODAY}"
  else
    ARTIFACT_NAME="gait_${OS}_${VERSION}_${TODAY}"
  fi
else
  ARTIFACT_NAME="gait_${OS}_${VERSION}_${TODAY}"
fi
echo "Artifact Name: $ARTIFACT_NAME"

# Build the archive.
echo "Creating archive dist/${OS}/${ARTIFACT_NAME}.${FORMAT}..."
if [ "$FORMAT" = "tar.gz" ]; then
    tar -czf "${ARTIFACT_NAME}.tar.gz" .
else
    if [ "$OS" = "windows" ]; then
        python -c "
import zipfile, pathlib, os
archive = '${ARTIFACT_NAME}.zip'
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zf:
    for p in pathlib.Path('.').rglob('*'):
        if p.is_file() and str(p) != archive:
            zf.write(p)
print('Created', archive)
"
    else
        zip -r "${ARTIFACT_NAME}.zip" .
    fi
fi

# Place the archive in the dist directory.
cd ..
mkdir -p "$DIST_DIR"/"$OS"
rm -f "$DIST_DIR"/"$OS"/*.zip "$DIST_DIR"/"$OS"/*.tar.gz  # Remove existing archives
mv "$TEMP_DIR/${ARTIFACT_NAME}.${FORMAT}" "$DIST_DIR"/"$OS"/"${ARTIFACT_NAME}.${FORMAT}"

# If running inside GitHub Actions, also expose artifact details as outputs.
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  echo "Passing artifact details to GitHub Actions..."
  echo "artifact_name=$ARTIFACT_NAME" >> "$GITHUB_OUTPUT"
  echo "artifact_path=$DIST_DIR/$OS/${ARTIFACT_NAME}.${FORMAT}" >> "$GITHUB_OUTPUT"
fi

# Clean up
echo "Cleaning up temporary files..."
rm -rf "$TEMP_DIR"

echo "Process completed successfully. Produced ${ARTIFACT_NAME}.${FORMAT}"

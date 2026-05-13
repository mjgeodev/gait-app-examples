@echo off
setlocal enabledelayedexpansion

REM Find the latest wheel file in the dist directory
for /f "tokens=*" %%a in ('dir /b /o-d "dist\*.whl" 2^>nul') do (
    set "latest_wheel=%%a"
    goto :found
)

:found
if not defined latest_wheel (
    echo No wheel files found in the dist directory.
    exit /b 1
)

echo Location of the site-packages directory:
echo --------------------------
python site-packages.py
echo --------------------------

REM Install the wheel with arcgis36 and fastapi dependencies
echo Installing %latest_wheel% with arcgis36 dependencies...
pip install "hatchling<1.25"
pip install -U "dist\%latest_wheel%[arcgis36,fastapi]"

echo Installation complete.

@echo off
setlocal enabledelayedexpansion

rem === Check if GAIT_HOME is set ===
if "%GAIT_HOME%"=="" (
    echo ERROR: GAIT_HOME environment variable is not set.
    exit /b 1
)

rem === Directory where wheels are stored ===
set "WHEEL_DIR=%GAIT_HOME%\dist"

if not exist "%WHEEL_DIR%" (
    echo ERROR: Wheel directory %WHEEL_DIR% does not exist.
    exit /b 1
)

rem === Find the latest wheel file ===
set "LATEST_WHEEL="
for /f "delims=" %%a in ('dir /b /o-d "%WHEEL_DIR%\*.whl" 2^>nul') do (
    set "LATEST_WHEEL=%WHEEL_DIR%\%%a"
    goto found_wheel
)

echo ERROR: No wheel files found in %WHEEL_DIR%.
exit /b 1

:found_wheel
echo Found latest wheel: %LATEST_WHEEL%

rem === Install Hatchling if needed ===
echo Installing hatchling^<1.25...
uv pip install "hatchling<1.25"

rem === Install the latest wheel ===
echo Installing latest gait wheel...
uv pip install -U "%LATEST_WHEEL%"

echo Installation complete.
endlocal
exit /b 0
@echo off
REM ── Copilot Enterprise Setup for GAIT ──────────────────────────────
REM Double-click this file or run from any terminal.
REM
REM   1. Activates the Python venv
REM   2. Runs the OAuth device-code flow (one-time browser auth)
REM   3. Sets the required environment variables
REM   4. Verifies the GAIT installation
REM ────────────────────────────────────────────────────────────────────

REM Always work from the repo root (parent of copilot/)
cd /d "%~dp0\.."

echo.
echo ============================================================
echo   GAIT + Copilot Enterprise — Setup
echo ============================================================
echo.

REM ── Activate venv if it exists ─────────────────────────────────────
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
    echo   Python venv activated.
    echo.
) else (
    echo   WARNING: No .venv found. Using system Python.
    echo   If this fails, run: uv venv --python=3.11.9 --seed
    echo.
)

REM ── Step 1: Run OAuth auth if no token exists ──────────────────────
if exist "copilot\.env" (
    findstr /C:"COPILOT_OAUTH_TOKEN" "copilot\.env" >nul 2>&1
    if %errorlevel%==0 (
        echo   OAuth token already exists in copilot\.env
        echo   To re-authenticate, delete copilot\.env and run again.
        echo.
    ) else (
        goto :do_auth
    )
) else (
    goto :do_auth
)
goto :set_env

:do_auth
echo   Starting GitHub OAuth Device Code Flow...
echo   A browser page will open. Follow the instructions below.
echo.
python copilot\auth_setup.py
if %errorlevel% neq 0 (
    echo.
    echo   ERROR: Authentication failed.
    echo.
    pause
    exit /b 1
)
echo.

:set_env
REM ── Step 2: Set environment variables ──────────────────────────────
echo   Setting environment variables...
setx LLM_MODEL_NAME "openai/claude-sonnet-4"
setx GAIT_PARAMS_FACTORY "copilot.copilot_params.CopilotParamsFactory"
setx EMB_MODEL_NAME "multi-qa-mpnet-base-cos-v1"
setx KMP_DUPLICATE_LIB_OK "TRUE"
setx GAIT_HOME "%CD%"

REM Also set for current session
set LLM_MODEL_NAME=openai/claude-sonnet-4
set GAIT_PARAMS_FACTORY=copilot.copilot_params.CopilotParamsFactory
set EMB_MODEL_NAME=multi-qa-mpnet-base-cos-v1
set KMP_DUPLICATE_LIB_OK=TRUE
set GAIT_HOME=%CD%

REM ── Find and set license file ──────────────────────────────────────
set "LIC_FILE="
for %%f in (*.lic) do (
    set "LIC_FILE=%%f"
    goto :lic_found
)
:lic_found
if defined LIC_FILE (
    setx GAIT_LICENSE_PATH "%CD%\%LIC_FILE%"
    set GAIT_LICENSE_PATH=%CD%\%LIC_FILE%
    echo   License file found: %LIC_FILE%
) else (
    echo   WARNING: No .lic file found in %CD%
    echo   Place your GAIT license file (.lic) in the toolkit root directory
    echo   and run this script again, or set GAIT_LICENSE_PATH manually.
)

echo.
echo   Environment variables set:
echo     LLM_MODEL_NAME = openai/claude-sonnet-4
echo     GAIT_PARAMS_FACTORY = copilot.copilot_params.CopilotParamsFactory
echo     EMB_MODEL_NAME = multi-qa-mpnet-base-cos-v1
echo     GAIT_HOME = %CD%
if defined LIC_FILE echo     GAIT_LICENSE_PATH = %CD%\%LIC_FILE%
echo.

REM ── Step 3: Verify GAIT ────────────────────────────────────────────
echo   Verifying GAIT installation...
python -c "import gait; print(f'  GAIT version: {gait.__version__}')"
if %errorlevel% neq 0 (
    echo   WARNING: GAIT import failed. Make sure you're in the venv.
)

echo.
echo ============================================================
echo   Setup complete!
echo   You can now use GAIT with Copilot Enterprise.
echo   Note: Restart any open terminals to pick up new env vars.
echo ============================================================
echo.
pause

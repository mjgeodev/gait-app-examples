"""
copilot/auth_setup.py — One-time OAuth Device Code Flow for GitHub Copilot

Usage:
    python copilot/auth_setup.py

Performs the GitHub OAuth Device Code flow to obtain an OAuth access token
for the Copilot Business API. The token is saved to copilot/.env and used
by CopilotParamsFactory to authenticate GAIT agents against Copilot.

The OAuth token does not expire unless you revoke the GitHub OAuth app.
Short-lived Copilot API tokens are exchanged automatically at runtime.
"""

import json
import os
import re
import sys
import time
import urllib.request
import urllib.error
import urllib.parse
import webbrowser

# ── Constants ──────────────────────────────────────────────────────────────
COPILOT_CLIENT_ID = "Iv1.b507a08c87ecfe98"

DEVICE_CODE_URL = "https://github.com/login/device/code"
TOKEN_URL = "https://github.com/login/oauth/access_token"
COPILOT_TOKEN_EXCHANGE_URL = "https://api.github.com/copilot_internal/v2/token"

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


# ── HTTP helpers ───────────────────────────────────────────────────────────
def _post_json(url: str, data: dict, headers: dict | None = None) -> dict:
    body = urllib.parse.urlencode(data).encode()
    hdrs = {"Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())


def _get_json(url: str, headers: dict) -> tuple[int, dict]:
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:300]}


# ── Step 1: Request device code ───────────────────────────────────────────
def step1_request_device_code() -> dict:
    print()
    print("=" * 56)
    print("  GitHub Copilot — OAuth Device Code Flow Setup")
    print("  (for GAIT — Generative AI Toolkit)")
    print("=" * 56)
    print()

    resp = _post_json(DEVICE_CODE_URL, {
        "client_id": COPILOT_CLIENT_ID,
        "scope": "copilot",
    })

    if "user_code" not in resp:
        print(f"ERROR: Device code request failed: {json.dumps(resp, indent=2)}")
        sys.exit(1)

    return resp


# ── Step 2: Poll for authorization ────────────────────────────────────────
def step2_wait_for_authorization(device_data: dict) -> str:
    user_code = device_data["user_code"]
    device_code = device_data["device_code"]
    interval = device_data.get("interval", 5)
    expires_in = device_data.get("expires_in", 900)

    print(f"  1. A browser window will open to:\n")
    print(f"     https://github.com/login/device\n")
    print(f"  2. Enter this code when prompted:\n")
    print(f"     ┌──────────────┐")
    print(f"     │  {user_code}  │")
    print(f"     └──────────────┘\n")
    print(f"  3. Authorize the application when prompted.\n")

    # Auto-open the browser for the user
    try:
        webbrowser.open("https://github.com/login/device")
        print(f"  (Browser opened automatically. If not, open the URL above manually.)\n")
    except Exception:
        print(f"  (Could not open browser. Please open the URL above manually.)\n")

    print(f"  Waiting for authorization (expires in {expires_in}s)...", end="", flush=True)

    deadline = time.time() + expires_in
    while time.time() < deadline:
        time.sleep(interval)
        print(".", end="", flush=True)

        try:
            resp = _post_json(TOKEN_URL, {
                "client_id": COPILOT_CLIENT_ID,
                "device_code": device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            })
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            try:
                resp = json.loads(body)
            except json.JSONDecodeError:
                print(f"\n  Unexpected error: {e.code} {body[:200]}")
                continue

        error = resp.get("error")
        if error == "authorization_pending":
            continue
        elif error == "slow_down":
            interval += 5
            continue
        elif error == "expired_token":
            print("\n\n  Authorization timed out. Run the script again.")
            sys.exit(1)
        elif error == "access_denied":
            print("\n\n  Authorization was denied.")
            sys.exit(1)
        elif error:
            print(f"\n\n  Unexpected error: {error} — {resp.get('error_description', '')}")
            sys.exit(1)

        access_token = resp.get("access_token")
        if access_token:
            print(f"\n\n  Authorization successful!")
            print(f"     Token type: {resp.get('token_type', '?')}")
            print(f"     Scope: {resp.get('scope', '?')}")
            return access_token

        print(f"\n\n  Got response but no access_token: {json.dumps(resp)}")
        sys.exit(1)

    print("\n\n  Timed out waiting for authorization.")
    sys.exit(1)


# ── Step 3: Verify Copilot token exchange ─────────────────────────────────
def step3_verify_copilot_token(oauth_token: str) -> dict:
    print("\n  Verifying Copilot API access...")

    headers = {
        "Authorization": f"token {oauth_token}",
        "Accept": "application/json",
        "Editor-Version": "vscode/1.96.0",
        "Editor-Plugin-Version": "copilot-chat/0.24.2025",
        "User-Agent": "GitHubCopilotChat/1.250.0",
    }

    status, data = _get_json(COPILOT_TOKEN_EXCHANGE_URL, headers)

    if status == 200 and "token" in data:
        print(f"  Copilot token exchange succeeded!")
        print(f"     API endpoint: {data.get('endpoints', {}).get('api', 'default')}")
        exp = data.get("expires_at")
        if exp:
            print(f"     Token expires: {exp}")
        return data
    else:
        print(f"  Token exchange returned {status}:")
        print(f"     {json.dumps(data, indent=2)[:300]}")
        print(f"\n  The OAuth token was obtained but the Copilot exchange")
        print(f"  didn't work as expected. Saved anyway — may need attention.")
        return {}


# ── Step 4: Save to .env ──────────────────────────────────────────────────
def step4_save_to_env(oauth_token: str):
    print(f"\n  Saving to copilot/.env...")

    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r") as f:
            content = f.read()

        if "COPILOT_OAUTH_TOKEN=" in content:
            content = re.sub(
                r"^COPILOT_OAUTH_TOKEN=.*$",
                f"COPILOT_OAUTH_TOKEN={oauth_token}",
                content,
                flags=re.MULTILINE,
            )
        else:
            content = content.rstrip() + f"\nCOPILOT_OAUTH_TOKEN={oauth_token}\n"

        with open(ENV_FILE, "w") as f:
            f.write(content)
    else:
        with open(ENV_FILE, "w") as f:
            f.write(f"COPILOT_OAUTH_TOKEN={oauth_token}\n")

    print(f"  Saved COPILOT_OAUTH_TOKEN to copilot/.env")
    print()
    print(f"  Next steps:")
    print(f"    1. Set environment variables:")
    print(f"       setx LLM_MODEL_NAME \"openai/claude-sonnet-4\"")
    print(f"       setx GAIT_PARAMS_FACTORY \"copilot.copilot_params.CopilotParamsFactory\"")
    print(f"    2. Or run: copilot\\setup.bat")
    print(f"    3. Use GAIT as normal — Copilot Enterprise is now the LLM backend.")
    print()


def main():
    device_data = step1_request_device_code()
    oauth_token = step2_wait_for_authorization(device_data)
    step3_verify_copilot_token(oauth_token)
    step4_save_to_env(oauth_token)


if __name__ == "__main__":
    main()

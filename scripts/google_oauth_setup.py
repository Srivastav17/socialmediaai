"""One-time Google OAuth setup for Drive image uploads.

Service accounts have no Drive storage quota, so the daily image is uploaded as
YOU (your own 200 GB Drive). This script does the one-time browser consent and
saves a refresh token to token.json. After this, the daily pipeline runs
unattended and refreshes the token automatically.

Prerequisites (see SETUP.md, "Drive uploads (OAuth)"):
  1. A Google OAuth client of type "Desktop app", downloaded as client_secret.json
     in the project root.
  2. The OAuth consent screen published to "Production" (so the refresh token
     does not expire after 7 days), with yourself added as a user.

Run:
    .venv\\Scripts\\python.exe scripts\\google_oauth_setup.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from google_auth_oauthlib.flow import InstalledAppFlow  # noqa: E402

from config import config  # noqa: E402
from modules.sheets import DRIVE_OAUTH_SCOPES  # noqa: E402


def main() -> int:
    client_file = config.GOOGLE_OAUTH_CLIENT_FILE
    if not Path(client_file).exists():
        print(f"[FAIL] OAuth client file not found at {client_file}")
        print("       Create an OAuth client (Desktop app) in Google Cloud, then")
        print("       download it and save it there. See SETUP.md.")
        return 1

    flow = InstalledAppFlow.from_client_secrets_file(client_file, DRIVE_OAUTH_SCOPES)
    print("Opening a browser for Google sign-in/consent...")
    print("(If you see an 'unverified app' warning, choose Advanced -> Go to ... "
          "since this is your own app.)")
    creds = flow.run_local_server(port=0)

    token_file = config.GOOGLE_OAUTH_TOKEN_FILE
    with open(token_file, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    print(f"\n[ OK ] Saved Drive OAuth token to {token_file}")
    if not creds.refresh_token:
        print("[WARN] No refresh token was returned. Revoke access at "
              "myaccount.google.com/permissions and re-run so unattended "
              "refresh works.")
    else:
        print("[ OK ] Refresh token captured — the daily run can now upload "
              "without a browser.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

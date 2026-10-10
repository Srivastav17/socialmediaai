"""Config doctor - validates setup WITHOUT posting anything.

Run this after filling in .env to confirm credentials work end to end:

    python scripts/doctor.py

It checks that env vars are present and that each external service is reachable
(read-only). It never generates an image or publishes a post.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow running as `python scripts/doctor.py` from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import config  # noqa: E402

OK = "[ OK ]"
FAIL = "[FAIL]"
WARN = "[WARN]"


def check_env() -> list[str]:
    required = {
        "OPENAI_API_KEY": config.OPENAI_API_KEY,
        "META_PAGE_ACCESS_TOKEN": config.META_PAGE_ACCESS_TOKEN,
        "FACEBOOK_PAGE_ID": config.FACEBOOK_PAGE_ID,
        "INSTAGRAM_ACCOUNT_ID": config.INSTAGRAM_ACCOUNT_ID,
        "GOOGLE_SHEET_ID": config.GOOGLE_SHEET_ID,
        "GOOGLE_DRIVE_FOLDER_ID": config.GOOGLE_DRIVE_FOLDER_ID,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        print(f"{FAIL} Missing env vars: {', '.join(missing)}")
    else:
        print(f"{OK} All required env vars are set")
    return missing


def check_brand() -> None:
    try:
        brand = config.load_brand()
        print(f"{OK} brand.json loaded (brand: {brand.get('brand_name')!r}, "
              f"{len(brand.get('products', []))} products)")
    except Exception as e:  # noqa: BLE001
        print(f"{FAIL} brand.json: {e}")


def check_service_account() -> None:
    path = Path(config.GOOGLE_SERVICE_ACCOUNT_FILE)
    if not path.exists():
        print(f"{FAIL} Service account key not found at {path}")
        return
    try:
        from modules import sheets
        ws = sheets._worksheet()  # opens the sheet (read) to confirm access
        print(f"{OK} Google Sheets reachable (worksheet: {ws.title!r})")
    except Exception as e:  # noqa: BLE001
        print(f"{FAIL} Google Sheets/Drive access: {e}")


def check_drive() -> None:
    """Verify the user OAuth Drive upload works (upload a tiny file, then delete)."""
    import base64
    import io

    if not Path(config.GOOGLE_OAUTH_TOKEN_FILE).exists():
        print(f"{WARN} Drive OAuth not set up yet — run scripts/google_oauth_setup.py "
              f"(Instagram needs this to host images)")
        return
    try:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaIoBaseUpload
        from modules import sheets

        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
            "+M8AAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        svc = build("drive", "v3", credentials=sheets._user_credentials())
        meta = {"name": "_doctor_drive_test.png"}
        if config.GOOGLE_DRIVE_FOLDER_ID:
            meta["parents"] = [config.GOOGLE_DRIVE_FOLDER_ID]
        media = MediaIoBaseUpload(io.BytesIO(png), mimetype="image/png")
        created = svc.files().create(body=meta, media_body=media, fields="id").execute()
        svc.files().delete(fileId=created["id"]).execute()
        print(f"{OK} Drive upload works (OAuth) — image hosting ready")
    except Exception as e:  # noqa: BLE001
        print(f"{FAIL} Drive upload (OAuth): {e}")


def check_meta() -> None:
    if not config.META_PAGE_ACCESS_TOKEN:
        print(f"{WARN} Skipping Meta check (no token)")
        return
    try:
        import requests
        graph = f"https://graph.facebook.com/{config.GRAPH_API_VERSION}"
        r = requests.get(
            f"{graph}/{config.FACEBOOK_PAGE_ID}",
            params={"fields": "name", "access_token": config.META_PAGE_ACCESS_TOKEN},
            timeout=30,
        )
        if r.ok:
            print(f"{OK} Facebook Page reachable: {r.json().get('name')!r}")
        else:
            print(f"{FAIL} Facebook Page check: {r.status_code} {r.text[:200]}")
    except Exception as e:  # noqa: BLE001
        print(f"{FAIL} Meta check: {e}")


def main() -> int:
    print("Running config doctor (no posts will be made)...\n")
    missing = check_env()
    check_brand()
    check_service_account()
    check_drive()
    check_meta()
    print("\nDone. Resolve any [FAIL] lines above before running main.py.")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())

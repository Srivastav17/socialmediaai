"""Module 3 - Google Sheets (+ Drive image hosting).

Appends one row per post and updates its status. Also uploads the image to
Google Drive and returns a public URL, which Instagram's API requires.

Two kinds of Google auth are used:
  * The **Sheet** uses a service account (share the Sheet with its client_email).
  * The **Drive upload** uses YOUR OAuth credentials, because service accounts
    have no Drive storage quota and cannot own uploaded files. Run
    `python scripts/google_oauth_setup.py` once to create token.json.
"""
from __future__ import annotations

import logging
import os
from datetime import date
from pathlib import Path

import gspread
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as UserCredentials
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from config import config

log = logging.getLogger("smai.sheets")

# Service-account scopes (Sheets read/write).
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
# OAuth scope for Drive uploads — drive.file grants access only to files this
# app creates, which is all we need (and the least-privilege choice).
DRIVE_OAUTH_SCOPES = ["https://www.googleapis.com/auth/drive.file"]
HEADERS = ["Date", "Topic", "Caption", "Image", "Status"]


def _credentials() -> Credentials:
    return Credentials.from_service_account_file(
        config.GOOGLE_SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )


def _user_credentials() -> UserCredentials:
    """Load (and refresh) the user OAuth credentials used for Drive uploads."""
    token_file = config.GOOGLE_OAUTH_TOKEN_FILE
    if not os.path.exists(token_file):
        raise RuntimeError(
            f"Drive OAuth token not found at {token_file}. Run this once to "
            f"create it:\n    python scripts/google_oauth_setup.py"
        )
    creds = UserCredentials.from_authorized_user_file(token_file, DRIVE_OAUTH_SCOPES)
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(token_file, "w", encoding="utf-8") as f:
                f.write(creds.to_json())
        else:
            raise RuntimeError(
                "Drive OAuth token is invalid and cannot be refreshed. "
                "Re-run: python scripts/google_oauth_setup.py"
            )
    return creds


def _worksheet():
    gc = gspread.authorize(_credentials())
    worksheet = gc.open_by_key(config.GOOGLE_SHEET_ID).sheet1
    # Ensure the header row exists.
    if worksheet.row_values(1) != HEADERS:
        if not worksheet.get_all_values():
            worksheet.append_row(HEADERS)
    return worksheet


def append_row(d: date, topic: str, caption: str, image_ref: str, status: str = "Draft") -> int:
    """Append a post row and return its 1-based row index (for later status updates)."""
    worksheet = _worksheet()
    worksheet.append_row([d.isoformat(), topic, caption, image_ref, status])
    row_index = len(worksheet.get_all_values())
    log.info("Appended sheet row %d (status=%s)", row_index, status)
    return row_index


def update_status(row_index: int, status: str) -> None:
    """Update the Status cell (column 5) for a given row."""
    _worksheet().update_cell(row_index, 5, status)
    log.info("Updated row %d status -> %s", row_index, status)


def upload_image_to_drive(path: Path, name: str, mimetype: str = "image/png") -> str:
    """Upload a file (image or video) to Drive, make it readable by anyone with the
    link, and return a direct media URL suitable for the Instagram Graph API."""
    service = build("drive", "v3", credentials=_user_credentials())
    metadata: dict = {"name": name}
    if config.GOOGLE_DRIVE_FOLDER_ID:
        metadata["parents"] = [config.GOOGLE_DRIVE_FOLDER_ID]

    media = MediaFileUpload(str(path), mimetype=mimetype)
    created = service.files().create(body=metadata, media_body=media, fields="id").execute()
    file_id = created["id"]

    service.permissions().create(
        fileId=file_id, body={"type": "anyone", "role": "reader"}
    ).execute()

    public_url = f"https://drive.google.com/uc?export=download&id={file_id}"
    log.info("Uploaded image to Drive: %s", public_url)
    return public_url

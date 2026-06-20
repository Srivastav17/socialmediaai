"""Module 3 - Google Sheets (+ Drive image hosting).

Appends one row per post and updates its status. Also uploads the image to
Google Drive and returns a public URL, which Instagram's API requires.

Auth uses a Google service account. Share both the Sheet and the Drive folder
with the service account's client_email.
"""
from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from config import config

log = logging.getLogger("smai.sheets")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
HEADERS = ["Date", "Topic", "Caption", "Image", "Status"]


def _credentials() -> Credentials:
    return Credentials.from_service_account_file(
        config.GOOGLE_SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )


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


def upload_image_to_drive(path: Path, name: str) -> str:
    """Upload the image to Drive, make it readable by anyone with the link, and
    return a direct media URL suitable for the Instagram Graph API."""
    service = build("drive", "v3", credentials=_credentials())
    metadata: dict = {"name": name}
    if config.GOOGLE_DRIVE_FOLDER_ID:
        metadata["parents"] = [config.GOOGLE_DRIVE_FOLDER_ID]

    media = MediaFileUpload(str(path), mimetype="image/png")
    created = service.files().create(body=metadata, media_body=media, fields="id").execute()
    file_id = created["id"]

    service.permissions().create(
        fileId=file_id, body={"type": "anyone", "role": "reader"}
    ).execute()

    public_url = f"https://drive.google.com/uc?export=download&id={file_id}"
    log.info("Uploaded image to Drive: %s", public_url)
    return public_url

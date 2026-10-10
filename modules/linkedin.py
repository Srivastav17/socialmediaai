"""LinkedIn cross-posting to a Company Page (optional).

LinkedIn is the highest-value channel for InZOB's B2B audience (doctors + clinic
founders). Posting an image to an organization page is a 3-step flow:
  1. initialize an image upload (get an upload URL + image URN)
  2. PUT the image bytes to that URL
  3. create a Post that references the image URN

Requires an access token with the w_organization_social scope for a page you
administer (see SETUP.md → LinkedIn). Disabled automatically if not configured.
"""
from __future__ import annotations

import logging
from pathlib import Path

import requests

from config import config

log = logging.getLogger("smai.linkedin")

REST = "https://api.linkedin.com/rest"


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {config.LINKEDIN_ACCESS_TOKEN}",
        "LinkedIn-Version": config.LINKEDIN_API_VERSION,
        "X-Restli-Protocol-Version": "2.0.0",
    }


def _org_urn() -> str:
    return f"urn:li:organization:{config.LINKEDIN_ORG_ID}"


def _upload_image(image_path: Path) -> str:
    """Register + upload an image, return its image URN."""
    init = requests.post(
        f"{REST}/images?action=initializeUpload",
        headers={**_headers(), "Content-Type": "application/json"},
        json={"initializeUploadRequest": {"owner": _org_urn()}},
        timeout=60,
    )
    init.raise_for_status()
    value = init.json()["value"]
    upload_url = value["uploadUrl"]
    image_urn = value["image"]

    with open(image_path, "rb") as fh:
        put = requests.put(upload_url, headers=_headers(), data=fh.read(), timeout=120)
    put.raise_for_status()
    return image_urn


def publish_linkedin(caption: str, image_path: Path | str | None = None) -> str:
    """Post to the Company Page. Returns the post URN. Raises on failure."""
    body: dict = {
        "author": _org_urn(),
        "commentary": caption,
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    if image_path and Path(image_path).exists():
        image_urn = _upload_image(Path(image_path))
        body["content"] = {"media": {"id": image_urn}}

    resp = requests.post(
        f"{REST}/posts",
        headers={**_headers(), "Content-Type": "application/json"},
        json=body,
        timeout=60,
    )
    resp.raise_for_status()
    post_urn = resp.headers.get("x-restli-id", resp.headers.get("x-linkedin-id", ""))
    log.info("Published to LinkedIn: %s", post_urn)
    return post_urn

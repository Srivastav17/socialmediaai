"""Module 4 - Publisher (Meta Graph API).

Publishes to a Facebook Page and an Instagram Business account.

- Facebook: uploads the image binary directly to the Page's /photos edge.
- Instagram: requires a publicly reachable image URL (no binary upload), so it
  uses the Drive URL produced by modules.sheets.upload_image_to_drive.
"""
from __future__ import annotations

import logging

import requests

from config import config

log = logging.getLogger("smai.publisher")

GRAPH = f"https://graph.facebook.com/{config.GRAPH_API_VERSION}"


def publish_facebook(caption: str, image_path=None, image_url: str | None = None) -> str:
    """Publish a photo post to the Facebook Page. Returns the post id."""
    url = f"{GRAPH}/{config.FACEBOOK_PAGE_ID}/photos"
    data = {"caption": caption, "access_token": config.META_PAGE_ACCESS_TOKEN}

    if image_url:
        data["url"] = image_url
        resp = requests.post(url, data=data, timeout=60)
    else:
        with open(image_path, "rb") as fh:
            resp = requests.post(url, data=data, files={"source": fh}, timeout=120)

    resp.raise_for_status()
    body = resp.json()
    post_id = body.get("post_id") or body.get("id", "")
    log.info("Published to Facebook: %s", post_id)
    return post_id


def publish_instagram(caption: str, image_url: str) -> str:
    """Publish a photo to Instagram via the two-step container flow. Returns the media id."""
    # Step 1: create a media container.
    create = requests.post(
        f"{GRAPH}/{config.INSTAGRAM_ACCOUNT_ID}/media",
        data={
            "image_url": image_url,
            "caption": caption,
            "access_token": config.META_PAGE_ACCESS_TOKEN,
        },
        timeout=60,
    )
    create.raise_for_status()
    creation_id = create.json()["id"]

    # Step 2: publish the container.
    publish = requests.post(
        f"{GRAPH}/{config.INSTAGRAM_ACCOUNT_ID}/media_publish",
        data={"creation_id": creation_id, "access_token": config.META_PAGE_ACCESS_TOKEN},
        timeout=60,
    )
    publish.raise_for_status()
    media_id = publish.json()["id"]
    log.info("Published to Instagram: %s", media_id)
    return media_id

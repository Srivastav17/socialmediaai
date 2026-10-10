"""Module 4 - Publisher (Meta Graph API).

Publishes to a Facebook Page and an Instagram Business account.

- Facebook: uploads the image binary directly to the Page's /photos edge.
- Instagram: requires a publicly reachable image URL (no binary upload), so it
  uses the Drive URL produced by modules.sheets.upload_image_to_drive.
"""
from __future__ import annotations

import logging
import time
from pathlib import Path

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


def publish_instagram_reel(caption: str, video_url: str, timeout_s: int = 180) -> str:
    """Publish a Reel to Instagram. Video needs processing, so we poll the
    container's status until FINISHED before publishing. Returns the media id."""
    create = requests.post(
        f"{GRAPH}/{config.INSTAGRAM_ACCOUNT_ID}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": config.META_PAGE_ACCESS_TOKEN,
        },
        timeout=60,
    )
    create.raise_for_status()
    creation_id = create.json()["id"]

    # Poll until the uploaded video finishes processing.
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        st = requests.get(
            f"{GRAPH}/{creation_id}",
            params={"fields": "status_code", "access_token": config.META_PAGE_ACCESS_TOKEN},
            timeout=30,
        ).json()
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Instagram reel processing failed: {st}")
        time.sleep(5)
    else:
        raise RuntimeError("Instagram reel processing timed out.")

    publish = requests.post(
        f"{GRAPH}/{config.INSTAGRAM_ACCOUNT_ID}/media_publish",
        data={"creation_id": creation_id, "access_token": config.META_PAGE_ACCESS_TOKEN},
        timeout=60,
    )
    publish.raise_for_status()
    media_id = publish.json()["id"]
    log.info("Published Reel to Instagram: %s", media_id)
    return media_id


def publish_facebook_reel(caption: str, video_path: str | Path) -> str:
    """Publish a Reel to the Facebook Page via the 3-phase video_reels flow."""
    video_path = Path(video_path)
    # Phase 1: start — get a video id + upload url.
    start = requests.post(
        f"{GRAPH}/{config.FACEBOOK_PAGE_ID}/video_reels",
        data={"upload_phase": "start", "access_token": config.META_PAGE_ACCESS_TOKEN},
        timeout=60,
    )
    start.raise_for_status()
    sj = start.json()
    video_id = sj["video_id"]
    upload_url = sj.get("upload_url") or f"https://rupload.facebook.com/video-upload/{config.GRAPH_API_VERSION}/{video_id}"

    # Phase 2: upload the binary.
    size = video_path.stat().st_size
    with open(video_path, "rb") as fh:
        up = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {config.META_PAGE_ACCESS_TOKEN}",
                "offset": "0",
                "file_size": str(size),
            },
            data=fh.read(),
            timeout=300,
        )
    up.raise_for_status()

    # Phase 3: finish + publish.
    finish = requests.post(
        f"{GRAPH}/{config.FACEBOOK_PAGE_ID}/video_reels",
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": caption,
            "access_token": config.META_PAGE_ACCESS_TOKEN,
        },
        timeout=60,
    )
    finish.raise_for_status()
    log.info("Published Reel to Facebook: %s", video_id)
    return video_id

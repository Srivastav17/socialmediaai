"""Publish all drafts marked 'approved' (CLI alternative to the dashboard button).

Use this if you approve in the Sheet/files and want a scheduler to push them live,
instead of clicking Approve & Post in the dashboard.

    .venv\\Scripts\\python.exe scripts\\publish_approved.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import config  # noqa: E402
from modules import drafts, pipeline  # noqa: E402


def run() -> int:
    log = config.configure_logging()
    approved = drafts.list_drafts(status="approved")
    if not approved:
        print("No approved drafts to publish.")
        return 0
    for d in approved:
        log.info("Publishing %s ...", d["id"])
        result = pipeline.publish_draft(d)
        print(f"[ {result['status']} ] {d['id']} -> {result['platforms']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())

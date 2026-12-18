"""Publish queued BoardSetuHub SEO posts to Google Blogger via Blogger API v3."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import requests

ROOT = Path(__file__).resolve().parent.parent
QUEUE_PATH = ROOT / "data" / "publish-queue.json"
ENV_PATH = ROOT / ".env"
DEFAULT_BLOG_ID = "5973367647348195873"


def load_local_env() -> None:
    if not ENV_PATH.exists():
        return
    for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def get_access_token() -> str:
    client_id = os.getenv("BLOGGER_CLIENT_ID", "").strip()
    client_secret = os.getenv("BLOGGER_CLIENT_SECRET", "").strip()
    refresh_token = os.getenv("BLOGGER_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "Missing BLOGGER_CLIENT_ID, BLOGGER_CLIENT_SECRET, or BLOGGER_REFRESH_TOKEN."
        )
    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    if not resp.ok:
        raise RuntimeError(f"OAuth token refresh failed ({resp.status_code}): {resp.text}")
    token = resp.json().get("access_token", "")
    if not token:
        raise RuntimeError("OAuth response did not include access_token.")
    return token


def validate_queue(queue_data: dict) -> list[str]:
    errors: list[str] = []
    posts = queue_data.get("posts", [])
    if not isinstance(posts, list) or not posts:
        return ["Queue has no posts array."]
    for idx, item in enumerate(posts):
        rel = item.get("html_file", "")
        p = ROOT / rel
        if not rel or not p.exists():
            errors.append(f"Item {idx}: missing html_file '{rel}'")
            continue
        content = p.read_text(encoding="utf-8")
        if len(content.strip()) < 300:
            errors.append(f"Item {idx} ({rel}): content too short ({len(content)} chars)")
        if "PASTE_GOOGLE_DRIVE_LINK_HERE" in content:
            errors.append(f"Item {idx} ({rel}): unresolved Drive placeholder")
        if not item.get("title"):
            errors.append(f"Item {idx}: missing title")
        if not item.get("labels"):
            errors.append(f"Item {idx}: missing labels")
    return errors


def publish_post(blog_id: str, access_token: str, item: dict) -> dict:
    html_body = (ROOT / item["html_file"]).read_text(encoding="utf-8")
    payload = {
        "kind": "blogger#post",
        "blog": {"id": blog_id},
        "title": item["title"],
        "content": html_body,
        "labels": item["labels"],
    }
    resp = requests.post(
        f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        params={"isDraft": "false"},
        json=payload,
        timeout=30,
    )
    if not resp.ok:
        raise RuntimeError(f"Blogger publish failed ({resp.status_code}): {resp.text}")
    return resp.json()


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish next queued SEO post(s) to Blogger.")
    parser.add_argument("--count", type=int, default=1, help="Number of pending posts to publish")
    parser.add_argument("--dry-run", action="store_true", help="Validate without publishing")
    parser.add_argument("--validate-all", action="store_true", help="Validate entire queue and exit")
    args = parser.parse_args()

    load_local_env()
    queue_data = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
    errors = validate_queue(queue_data)
    if errors:
        for err in errors:
            print("VALIDATION_ERROR:", err, file=sys.stderr)
        return 1

    if args.validate_all:
        pending = sum(1 for p in queue_data["posts"] if p.get("status") == "pending")
        print(f"QUEUE_VALID total={len(queue_data['posts'])} pending={pending}")
        return 0

    pending_items = [p for p in queue_data["posts"] if p.get("status") == "pending"]
    if not pending_items:
        print("NO_PENDING_POSTS: Queue is complete! Add more posts to data/publish-queue.json.")
        return 0

    batch = pending_items[: max(1, args.count)]
    if args.dry_run:
        for item in batch:
            print(f"DRY_RUN_READY: Day {item['day']} Slot {item['slot']} -> {item['title']} ({item['labels']})")
        return 0

    blog_id = os.getenv("BLOGGER_BLOG_ID", queue_data.get("blog_id", DEFAULT_BLOG_ID)).strip()
    token = get_access_token()

    for item in batch:
        res = publish_post(blog_id, token, item)
        item["status"] = "published"
        item["blogger_post_id"] = res.get("id", "")
        item["published_url"] = res.get("url", "")
        item["published_at"] = datetime.now(timezone.utc).isoformat()
        QUEUE_PATH.write_text(json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"PUBLISHED: {item['title']} -> {item['published_url']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

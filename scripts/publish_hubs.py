"""Publish or update the 4 core BoardSetuHub pillar hub posts (Scholarships, Careers, Teachers, Schools)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

import requests

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from publish_next_post import DEFAULT_BLOG_ID, get_access_token, load_local_env

ROOT = SCRIPT_DIR.parent
STATE_PATH = ROOT / "data" / "hub-posts-state.json"

HUBS = [
    {
        "key": "scholarships_2026",
        "file": "content/hubs/scholarships-schemes-last-dates-guide.html",
        "title": "Scholarships & Schemes Guide 2026–27 (Maharashtra & CBSE): Last Dates, Eligibility & Apply Procedure",
        "labels": ["Scholarships", "Students", "Maharashtra Board", "CBSE", "Official Updates", "Schemes"],
    },
    {
        "key": "careers_10_12",
        "file": "content/hubs/career-options-after-10th-12th.html",
        "title": "Career Options After 10th & 12th (2026–27 Complete Guide): Streams, Diploma, ITI, MHT-CET, JEE, NEET, CUET, CA & NDA",
        "labels": ["Careers", "Students", "Maharashtra-10", "Maharashtra-12", "CBSE-10", "CBSE-12"],
    },
    {
        "key": "teachers_hub",
        "file": "content/hubs/teachers-rules-acts-gr-schemes-hub.html",
        "title": "Teachers & Staff Hub (Maharashtra & CBSE): MEPS Act 1977, RTE 2009, Pavitra Portal, Shalarth, TET/TAIT & GRs",
        "labels": ["Teachers", "Maharashtra Board", "CBSE", "Official Updates", "GR & Rules"],
    },
    {
        "key": "schools_hub",
        "file": "content/hubs/schools-rules-acts-gr-schemes-hub.html",
        "title": "Schools & Principals Hub (Maharashtra & CBSE): RTE 2009, UDISE+, SARAL, Samagra Shiksha, PM POSHAN & Compliance",
        "labels": ["Schools", "Maharashtra Board", "CBSE", "Official Updates", "GR & Rules"],
    },
]


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {"posts": {}}
    return json.loads(STATE_PATH.read_text(encoding="utf-8-sig"))


def save_state(state: dict) -> None:
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    load_local_env()
    blog_id = os.getenv("BLOGGER_BLOG_ID", DEFAULT_BLOG_ID).strip()
    token = get_access_token()
    state = load_state()
    posts_state = state.setdefault("posts", {})

    for hub in HUBS:
        html_path = ROOT / hub["file"]
        content = html_path.read_text(encoding="utf-8")
        existing = posts_state.get(hub["key"], {})
        post_id = existing.get("id")
        payload = {
            "kind": "blogger#post",
            "blog": {"id": blog_id},
            "title": hub["title"],
            "content": content,
            "labels": hub["labels"],
        }
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        if post_id:
            url = f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/{post_id}"
            resp = requests.patch(url, headers=headers, json=payload, timeout=30)
            action = "UPDATED"
        else:
            url = f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/"
            resp = requests.post(url, headers=headers, params={"isDraft": "false"}, json=payload, timeout=30)
            action = "PUBLISHED"

        if not resp.ok:
            print(f"ERROR {hub['key']}: {resp.status_code} {resp.text[:300]}", file=sys.stderr)
            return 1

        data = resp.json()
        posts_state[hub["key"]] = {
            "id": data.get("id", ""),
            "title": data.get("title", hub["title"]),
            "url": data.get("url", ""),
            "labels": hub["labels"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        save_state(state)
        print(f"{action} {hub['key']} -> {data.get('url', '')} (ID: {data.get('id', '')})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

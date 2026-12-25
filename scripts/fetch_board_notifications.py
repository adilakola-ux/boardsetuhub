"""Fetch official CBSE & Maharashtra Board notifications/circulars/timetables
and auto-publish high-CTR SEO posts to BoardSetuHub (Blogger API v3).
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import quote, urljoin
import warnings

from bs4 import BeautifulSoup
import requests

# Reuse existing Blogger OAuth helper from publish_next_post.py
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from publish_next_post import DEFAULT_BLOG_ID, get_access_token, load_local_env

ROOT = SCRIPT_DIR.parent
SEEN_PATH = ROOT / "data" / "seen-notifications.json"
MANUAL_PATH = ROOT / "data" / "manual-notifications.json"
BLOG_HOME = "https://boardsetuhub.blogspot.com/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8,mr;q=0.7",
}

SKIP_KEYWORDS = [
    "tender",
    "quotation",
    "empanelment",
    "vacancy",
    "deputation",
    "rti ",
    "कलम 4.1",
    "जन माहिती अधिकारी",
    "e-auction",
    "corrigendum for tender",
]

PRIORITY_KEYWORDS = [
    "timetable",
    "time table",
    "date sheet",
    "datesheet",
    "board exam",
    "class x",
    "class xii",
    "class 10",
    "class 12",
    "ssc",
    "hsc",
    "practical",
    "attendance",
    "registration",
    "admit card",
    "hall ticket",
    "result",
    "syllabus",
    "sample question",
    "cwsn",
    "teacher",
    "school",
    "principal",
    "cctv",
    "ctet",
    "circular",
    "guideline",
    "sop",
    "exam",
    "परिपत्रक",
    "वेळापत्रक",
    "शिक्षक",
    "परीक्षा",
    "विद्यार्थी",
    "सेतू",
    "scholarship",
    "शिष्यवृत्ती",
    "scheme",
    "योजना",
    "mahadbt",
    "nsp",
    "nmms",
    "ebc",
    "last date",
    "deadline",
    "extended",
    "rule",
    "act",
    "gr ",
    "शासन निर्णय",
    "admission",
    "mht-cet",
    "cet",
    "cap round",
    "pavitra",
    "shalarth",
    "udise",
    "saral",
    "samagra",
    "pm poshan",
    "diksha",
    "nishtha",
    "rte",
    "meps",
]


def norm_text(value: str) -> str:
    """Clean whitespace and common mojibake artifacts from government portals."""
    text = " ".join((value or "").split())
    replacements = {
        "â€“": "–",
        "â€”": "—",
        "â€˜": "‘",
        "â€™": "’",
        "â€œ": "“",
        "â€": "”",
        "â€¢": "•",
        "\u00a0": " ",
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    # Strip trailing file size tags like "(256 KB)" or "(4.20 MB)"
    text = re.sub(r"\s*\(\s*\d+(?:\.\d+)?\s*(?:KB|MB|GB)\s*\)\s*$", "", text, flags=re.I)
    return text.strip(" -–—")


def notice_id(url: str) -> str:
    return hashlib.sha1(url.strip().lower().encode("utf-8")).hexdigest()[:16]


def safe_url(base: str, href: str) -> str:
    return quote(urljoin(base, href.strip()), safe=":/?&=#%+~@")


def extract_date_from_url(url: str) -> str:
    """Extract DDMMYYYY from CBSE filenames like *_10122026.pdf when present."""
    m = re.search(r"_(\d{2})(\d{2})(20\d{2})\.pdf$", url, flags=re.I)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= day <= 31 and 1 <= month <= 12:
            try:
                return datetime(year, month, day).strftime("%d %b %Y")
            except ValueError:
                pass
    m2 = re.search(r"/Circulars/(20\d{2})/", url, flags=re.I)
    if m2:
        return m2.group(1)
    return datetime.now(timezone.utc).strftime("%d %b %Y")


def classify_notice(title: str, board: str) -> tuple[str, list[str], int]:
    """Return (category, audience_list, priority_score)."""
    low = title.lower()
    if any(k in low for k in ["scholarship", "शिष्यवृत्ती", "mahadbt", "nsp", "nmms", "pm-usp", "pm yasasvi", "ebc", "single girl child"]):
        category = "Scholarship / Scheme"
    elif any(k in low for k in ["शासन निर्णय", "gr ", "government resolution", "act ", "rules", "amendment", "rte ", "meps"]):
        category = "GR / Rules / Acts"
    elif any(k in low for k in ["mht-cet", "cet", "cap round", "admission", "counselling", "polytechnic", "iti", "jee", "neet", "cuet"]):
        category = "Career / Admission Alert"
    elif any(k in low for k in ["date sheet", "datesheet", "timetable", "time table", "वेळापत्रक"]):
        category = "Timetable / Datesheet"
    elif any(k in low for k in ["practical", "attendance", "sop", "examination", "exam", "admit card", "hall ticket", "cwsn", "परीक्षा"]):
        category = "Exam Guidelines"
    elif any(k in low for k in ["registration", "portal", "online", "apply", "enrolment"]):
        category = "Registration / Portal"
    elif any(k in low for k in ["press release", "result", "successfully conducts"]):
        category = "Press Release"
    elif any(k in low for k in ["quiz", "olympiad", "challenge", "competition", "festival", "workshop", "campaign", "स्पर्धा"]):
        category = "Student Activity / Notice"
    elif any(k in low for k in ["teacher", "staff", "ctet", "tet", "tait", "pavitra", "shalarth", "mentor", "mitra", "शिक्षक", "कर्मचारी"]):
        category = "Teacher / Staff Notice"
    elif any(k in low for k in ["udise", "saral", "samagra", "pm poshan", "mid-day", "school", "principal"]):
        category = "School / Compliance"
    else:
        category = "Circular / Official Letter"

    audiences: list[str] = []
    if any(k in low for k in ["student", "class x", "class xii", "class ix", "class xi", "class 10", "class 12", "board exam", "cwsn", "quiz", "sports", "olympiad", "attendance", "practical", "विद्यार्थी", "ssc", "hsc"]):
        audiences.append("Students & Parents")
    if any(k in low for k in ["teacher", "staff", "mentor", "ctet", "training", "prashast", "educator", "शिक्षक", "कर्मचारी"]):
        audiences.append("Teachers & Staff")
    if any(k in low for k in ["school", "principal", "affiliation", "centre", "center", "cctv", "campus", "poster", "oham", "head", "शाळा"]):
        audiences.append("Schools & Principals")
    if not audiences:
        audiences = ["Students & Parents", "Teachers & Staff", "Schools & Principals"]

    score = 0
    for kw in PRIORITY_KEYWORDS:
        if kw in low:
            score += 2
    if category in {"Timetable / Datesheet", "Exam Guidelines", "Registration / Portal"}:
        score += 5
    if board == "Maharashtra Board":
        score += 2
    return category, audiences, score


def fetch_html(url: str) -> str:
    warnings.filterwarnings("ignore")
    resp = requests.get(url, headers=HEADERS, timeout=25, verify=False)
    resp.raise_for_status()
    resp.encoding = "utf-8"
    return resp.text


def scrape_cbse_main(limit: int = 15) -> list[dict]:
    base = "https://www.cbse.gov.in/cbsenew/cbse.html"
    page = fetch_html(base)
    soup = BeautifulSoup(page, "html.parser")
    items: list[dict] = []
    seen_urls: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if "documents/" not in href.lower() or not href.lower().endswith(".pdf"):
            continue
        title = norm_text(a.get_text())
        if len(title) < 20 or any(sk in title.lower() for sk in SKIP_KEYWORDS):
            continue
        full_url = safe_url(base, href)
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        items.append(
            {
                "board": "CBSE",
                "authority": "Central Board of Secondary Education",
                "portal_url": "https://www.cbse.gov.in/cbsenew/cbse.html",
                "raw_title": title,
                "official_url": full_url,
                "issue_date": extract_date_from_url(full_url),
                "source_key": "cbse_main",
            }
        )
        if len(items) >= limit:
            break
    return items


def scrape_cbse_academic(limit: int = 10) -> list[dict]:
    base = "https://cbseacademic.nic.in/circulars.html"
    page = fetch_html(base)
    soup = BeautifulSoup(page, "html.parser")
    items: list[dict] = []
    seen_urls: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if "circulars/" not in href.lower() or not href.lower().endswith(".pdf"):
            continue
        title = norm_text(a.get_text())
        if len(title) < 20 or any(sk in title.lower() for sk in SKIP_KEYWORDS):
            continue
        full_url = safe_url(base, href)
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        items.append(
            {
                "board": "CBSE",
                "authority": "CBSE Academic Unit",
                "portal_url": "https://cbseacademic.nic.in/circulars.html",
                "raw_title": title,
                "official_url": full_url,
                "issue_date": extract_date_from_url(full_url),
                "source_key": "cbse_academic",
            }
        )
        if len(items) >= limit:
            break
    return items


def scrape_scert_maharashtra(limit: int = 10) -> list[dict]:
    base = "https://www.maa.ac.in/"
    page = fetch_html(base)
    soup = BeautifulSoup(page, "html.parser")
    items: list[dict] = []
    seen_urls: set[str] = set()
    notice_words = ["परिपत्रक", "वेळापत्रक", "सूचना", "शिक्षक", "कर्मचारी", "प्रसिद्धी", "सेतू", "circular", "timetable", "2026", "2027"]
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        title = norm_text(a.get_text())
        if len(title) < 16 or any(sk in title.lower() for sk in SKIP_KEYWORDS):
            continue
        if not any(w in (title + " " + href).lower() for w in notice_words):
            continue
        if not (href.lower().endswith(".pdf") or "drive.google.com" in href.lower()):
            continue
        full_url = safe_url(base, href)
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        items.append(
            {
                "board": "Maharashtra Board",
                "authority": "SCERT Maharashtra (maa.ac.in)",
                "portal_url": "https://www.maa.ac.in/",
                "raw_title": title,
                "official_url": full_url,
                "issue_date": datetime.now(timezone.utc).strftime("%d %b %Y"),
                "source_key": "scert_maha",
            }
        )
        if len(items) >= limit:
            break
    return items


def load_manual_notices() -> list[dict]:
    if not MANUAL_PATH.exists():
        return []
    data = json.loads(MANUAL_PATH.read_text(encoding="utf-8-sig"))
    out: list[dict] = []
    for row in data.get("notices", []):
        if row.get("status", "pending") != "pending":
            continue
        out.append(
            {
                "board": row.get("board", "Maharashtra Board"),
                "authority": row.get("authority", "MSBSHSE Pune (mahahsscboard.in)"),
                "portal_url": row.get("portal_url", "https://mahahsscboard.in/"),
                "raw_title": norm_text(row.get("title", "")),
                "official_url": row.get("official_url", "https://mahahsscboard.in/"),
                "issue_date": row.get("issue_date", datetime.now(timezone.utc).strftime("%d %b %Y")),
                "custom_summary": row.get("summary", ""),
                "source_key": "manual_maha",
            }
        )
    return out


def build_seo_title(item: dict, category: str) -> str:
    board_short = "CBSE" if item["board"] == "CBSE" else "Maharashtra Board"
    raw = item["raw_title"]
    # Trim very long official titles cleanly while preserving key terms
    clean = raw if len(raw) <= 82 else raw[:79].rsplit(" ", 1)[0] + "…"
    date_part = item.get("issue_date", "")
    tag = "Update"
    if category == "Timetable / Datesheet":
        tag = "Timetable Alert"
    elif category == "Exam Guidelines":
        tag = "Exam Alert"
    elif category == "Teacher / Staff Notice":
        tag = "Teacher/Staff Notice"
    elif category == "Registration / Portal":
        tag = "Official Notice"
    prefix = f"{board_short} {tag} ({date_part}): " if date_part else f"{board_short} {tag}: "
    return f"{prefix}{clean} – Direct PDF"


def build_post_html(item: dict, seo_title: str, category: str, audiences: list[str]) -> str:
    board = html.escape(item["board"])
    authority = html.escape(item["authority"])
    raw_title = html.escape(item["raw_title"])
    official_url = html.escape(item["official_url"])
    portal_url = html.escape(item["portal_url"])
    issue_date = html.escape(item.get("issue_date", datetime.now(timezone.utc).strftime("%d %b %Y")))
    audience_str = html.escape(", ".join(audiences))
    cat_esc = html.escape(category)

    hook_line = (
        f"Important Official {board} {cat_esc}! Read the full summary, who must take action, "
        f"and get the direct official PDF link in one click below."
    )
    intro_summary = html.escape(
        item.get("custom_summary")
        or (
            f"{item['authority']} has released an official notice titled \"{item['raw_title']}\" "
            f"(dated/checked {item.get('issue_date', 'today')}). If you are connected with "
            f"{item['board']} as {', '.join(audiences)}, make sure you check the key highlights "
            f"and download the original PDF before acting on any deadline."
        )
    )

    breakdown_items = []
    if "Students & Parents" in audiences:
        breakdown_items.append(
            "<li><strong>For Students &amp; Parents:</strong> Check whether this notice affects your "
            "exam eligibility, attendance, practical dates, timetable, registration, or special facilities. "
            "Confirm school-specific submission dates with your class teacher.</li>"
        )
    if "Teachers & Staff" in audiences:
        breakdown_items.append(
            "<li><strong>For Teachers &amp; Staff:</strong> Review the compliance duties, training/workshop "
            "schedules, evaluation SOPs, or portal actions mentioned in the circular and update department records.</li>"
        )
    if "Schools & Principals" in audiences:
        breakdown_items.append(
            "<li><strong>For Schools &amp; Principals:</strong> Verify institutional requirements (exam centre "
            "readiness, portal uploads, posters, or affiliation/administrative guidelines) directly from the "
            "signed official PDF.</li>"
        )
    audience_breakdown_html = "<ul style=\"margin:0;padding-left:20px;line-height:1.75;\">" + "".join(breakdown_items) + "</ul>"

    faq_1_q = f"Where can I download the official PDF for {item['board']} notice: {item['raw_title'][:70]}?"
    faq_1_a = (
        f"You can open or download the original official PDF directly using the blue button above, "
        f"which points to {item['authority']}'s public portal ({item['portal_url']})."
    )
    faq_2_q = f"Who needs to follow this {item['board']} {category}?"
    faq_2_a = f"This official update is primarily relevant for {', '.join(audiences)}."

    faq_html = (
        f"<div style=\"border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;margin-bottom:10px;background:#ffffff;\">"
        f"<p style=\"margin:0 0 6px 0;font-weight:700;color:#0f172a;\">Q1. {html.escape(faq_1_q)}</p>"
        f"<p style=\"margin:0;color:#334155;\">{html.escape(faq_1_a)}</p></div>"
        f"<div style=\"border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;margin-bottom:10px;background:#ffffff;\">"
        f"<p style=\"margin:0 0 6px 0;font-weight:700;color:#0f172a;\">Q2. {html.escape(faq_2_q)}</p>"
        f"<p style=\"margin:0;color:#334155;\">{html.escape(faq_2_a)}</p></div>"
    )

    label_url = (
        "https://boardsetuhub.blogspot.com/search/label/CBSE"
        if item["board"] == "CBSE"
        else "https://boardsetuhub.blogspot.com/search/label/Maharashtra%20Board"
    )

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "NewsArticle",
                "headline": seo_title[:110],
                "datePublished": now_iso,
                "dateModified": now_iso,
                "author": {"@type": "Organization", "name": "BoardSetuHub"},
                "publisher": {"@type": "Organization", "name": "BoardSetuHub", "url": BLOG_HOME},
                "mainEntityOfPage": BLOG_HOME,
                "isBasedOn": item["official_url"],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": faq_1_q,
                        "acceptedAnswer": {"@type": "Answer", "text": faq_1_a},
                    },
                    {
                        "@type": "Question",
                        "name": faq_2_q,
                        "acceptedAnswer": {"@type": "Answer", "text": faq_2_a},
                    },
                ],
            },
        ],
    }

    return f"""
<div style="background:linear-gradient(135deg,#0f172a 0%,#1d4ed8 100%);color:#fff;padding:18px 20px;border-radius:14px;margin:0 0 18px 0;">
  <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
    <span style="background:#f59e0b;color:#111827;font-weight:700;font-size:12px;padding:3px 10px;border-radius:999px;">OFFICIAL UPDATE</span>
    <span style="background:rgba(255,255,255,.18);color:#fff;font-weight:600;font-size:12px;padding:3px 10px;border-radius:999px;">{board}</span>
    <span style="background:rgba(255,255,255,.18);color:#fff;font-weight:600;font-size:12px;padding:3px 10px;border-radius:999px;">{cat_esc}</span>
  </div>
  <p style="margin:0;font-size:16px;line-height:1.6;"><strong>{hook_line}</strong></p>
</div>

<p>{intro_summary}</p>

<h2 style="color:#0f172a;border-left:4px solid #2563eb;padding-left:10px;">Quick Summary: Official Notice Details</h2>
<div style="overflow-x:auto;margin:12px 0 18px 0;">
  <table style="width:100%;border-collapse:collapse;font-size:14px;border:1px solid #cbd5e1;">
    <tbody>
      <tr style="background:#f8fafc;">
        <th style="text-align:left;padding:10px 12px;border:1px solid #cbd5e1;width:32%;">Notice Subject</th>
        <td style="padding:10px 12px;border:1px solid #cbd5e1;"><strong>{raw_title}</strong></td>
      </tr>
      <tr>
        <th style="text-align:left;padding:10px 12px;border:1px solid #cbd5e1;">Board / Authority</th>
        <td style="padding:10px 12px;border:1px solid #cbd5e1;">{board} ({authority})</td>
      </tr>
      <tr style="background:#f8fafc;">
        <th style="text-align:left;padding:10px 12px;border:1px solid #cbd5e1;">Category</th>
        <td style="padding:10px 12px;border:1px solid #cbd5e1;">{cat_esc}</td>
      </tr>
      <tr>
        <th style="text-align:left;padding:10px 12px;border:1px solid #cbd5e1;">Who Should Read?</th>
        <td style="padding:10px 12px;border:1px solid #cbd5e1;">{audience_str}</td>
      </tr>
      <tr style="background:#f8fafc;">
        <th style="text-align:left;padding:10px 12px;border:1px solid #cbd5e1;">Date</th>
        <td style="padding:10px 12px;border:1px solid #cbd5e1;">{issue_date}</td>
      </tr>
      <tr>
        <th style="text-align:left;padding:10px 12px;border:1px solid #cbd5e1;">Official PDF / Link</th>
        <td style="padding:10px 12px;border:1px solid #cbd5e1;"><a href="{official_url}" target="_blank" rel="noopener noreferrer nofollow" style="color:#1d4ed8;font-weight:700;">Open Official Notice →</a></td>
      </tr>
    </tbody>
  </table>
</div>

<h2 style="color:#0f172a;border-left:4px solid #16a34a;padding-left:10px;">What Does This Mean for Students, Teachers &amp; Schools?</h2>
<div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;padding:14px 16px;margin:12px 0 18px 0;">
  {audience_breakdown_html}
</div>

<div style="background:#eff6ff;border:2px dashed #3b82f6;border-radius:14px;padding:16px 18px;margin:18px 0;text-align:center;">
  <p style="margin:0 0 10px 0;font-weight:700;color:#1e3a8a;font-size:16px;">Direct Official Circular / PDF Download</p>
  <a href="{official_url}" target="_blank" rel="noopener noreferrer nofollow" style="display:inline-block;background:#1d4ed8;color:#ffffff;text-decoration:none;font-weight:700;padding:11px 20px;border-radius:10px;margin:4px;">Download Official Notice (PDF)</a>
  <a href="{portal_url}" target="_blank" rel="noopener noreferrer nofollow" style="display:inline-block;background:#0f172a;color:#ffffff;text-decoration:none;font-weight:700;padding:11px 20px;border-radius:10px;margin:4px;">Visit Official Portal</a>
</div>

<h2 style="color:#0f172a;border-left:4px solid #f59e0b;padding-left:10px;">Action Checklist</h2>
<ol style="line-height:1.8;padding-left:20px;">
  <li>Open and save the official PDF above to verify exact instructions, annexures, and dates.</li>
  <li>Share this update with your classmates, parents, or school staff group so nobody misses a deadline.</li>
  <li>Explore more free <a href="{label_url}" style="color:#1d4ed8;font-weight:600;">{board} Books, PYQs &amp; Updates</a> on <a href="{BLOG_HOME}" style="color:#1d4ed8;font-weight:600;">BoardSetuHub</a>.</li>
</ol>

<h2 style="color:#0f172a;border-left:4px solid #6366f1;padding-left:10px;">Frequently Asked Questions</h2>
{faq_html}

<div style="background:#fffbeb;border:1px solid #fde68a;border-radius:10px;padding:12px 14px;margin:18px 0;font-size:13px;color:#78350f;">
  <strong>Disclaimer:</strong> BoardSetuHub is an independent educational portal summarizing publicly released notices from {authority} ({portal_url}) to help students, teachers, parents, and schools stay informed faster. Always verify final dates and rules from the linked official PDF.
</div>

<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>
""".strip()


def load_seen() -> dict:
    if not SEEN_PATH.exists():
        return {"updated_at": "", "items": {}}
    return json.loads(SEEN_PATH.read_text(encoding="utf-8-sig"))


def save_seen(data: dict) -> None:
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    SEEN_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def publish_to_blogger(blog_id: str, token: str, title: str, content_html: str, labels: list[str]) -> dict:
    payload = {
        "kind": "blogger#post",
        "blog": {"id": blog_id},
        "title": title,
        "content": content_html,
        "labels": labels,
    }
    resp = requests.post(
        f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        params={"isDraft": "false"},
        json=payload,
        timeout=30,
    )
    if not resp.ok:
        raise RuntimeError(f"Blogger publish failed ({resp.status_code}): {resp.text}")
    return resp.json()


def scrape_generic_portal(
    base_url: str,
    board: str,
    authority: str,
    source_key: str,
    keywords: list[str],
    limit: int = 8,
) -> list[dict]:
    """Best-effort scraper for government education, GR, scholarship, and CET portals."""
    page = fetch_html(base_url)
    soup = BeautifulSoup(page, "html.parser")
    items: list[dict] = []
    seen_urls: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:")):
            continue
        title = norm_text(a.get_text())
        if len(title) < 22 or any(sk in title.lower() for sk in SKIP_KEYWORDS):
            continue
        hay = (title + " " + href).lower()
        if not any(kw in hay for kw in keywords):
            continue
        if not (href.lower().endswith(".pdf") or any(t in hay for t in ["notice", "circular", "guideline", "scholarship", "scheme", "schedule", "cet", "gr", "notification"])):
            continue
        full_url = safe_url(base_url, href)
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        items.append(
            {
                "board": board,
                "authority": authority,
                "portal_url": base_url,
                "raw_title": title,
                "official_url": full_url,
                "issue_date": extract_date_from_url(full_url),
                "source_key": source_key,
            }
        )
        if len(items) >= limit:
            break
    return items


def scrape_maha_education(limit: int = 8) -> list[dict]:
    return scrape_generic_portal(
        "https://education.maharashtra.gov.in/",
        "Maharashtra Board",
        "School Education & Sports Dept., Maharashtra",
        "maha_education",
        ["gr", "rule", "act", "scheme", "scholarship", "teacher", "school", "rte", "meps", "pavitra", "shalarth", "शासन निर्णय", "परिपत्रक", "शिक्षक", "शाळा", "शिष्यवृत्ती"],
        limit=limit,
    )


def scrape_nsp_portal(limit: int = 8) -> list[dict]:
    return scrape_generic_portal(
        "https://scholarships.gov.in/",
        "Central / All Boards",
        "National Scholarship Portal (NSP)",
        "nsp_portal",
        ["scholarship", "pm-usp", "nmms", "yasasvi", "guideline", "last date", "date", "otr", "extension", "notice", "2026", "2027"],
        limit=limit,
    )


def scrape_mahadbt_portal(limit: int = 6) -> list[dict]:
    return scrape_generic_portal(
        "https://mahadbt2.maharashtra.gov.in/",
        "Maharashtra Board",
        "MahaDBT 2.0 Scholarship Portal",
        "mahadbt_portal",
        ["scholarship", "scheme", "post matric", "ebc", "last date", "notice", "guideline", "2026", "2027", "शिष्यवृत्ती"],
        limit=limit,
    )


def scrape_cet_cell(limit: int = 8) -> list[dict]:
    return scrape_generic_portal(
        "https://cetcell.mahacet.org/",
        "Maharashtra Board",
        "State CET Cell Maharashtra",
        "cet_cell_maha",
        ["mht-cet", "cet", "schedule", "notice", "registration", "cap", "admission", "extension", "2026", "2027", "syllabus"],
        limit=limit,
    )


def collect_candidates() -> list[dict]:
    candidates: list[dict] = []
    for name, fn in [
        ("manual_maha", load_manual_notices),
        ("cbse_main", scrape_cbse_main),
        ("cbse_academic", scrape_cbse_academic),
        ("scert_maha", scrape_scert_maharashtra),
        ("maha_education", scrape_maha_education),
        ("nsp_portal", scrape_nsp_portal),
        ("mahadbt_portal", scrape_mahadbt_portal),
        ("cet_cell_maha", scrape_cet_cell),
    ]:
        try:
            fetched = fn()
            print(f"SOURCE_OK {name}: {len(fetched)} items")
            candidates.extend(fetched)
        except Exception as exc:
            print(f"SOURCE_WARN {name}: {type(exc).__name__}: {exc}", file=sys.stderr)
    return candidates


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch and auto-publish official board notifications.")
    parser.add_argument("--max-publish", type=int, default=2, help="Maximum new notices to publish per run")
    parser.add_argument("--dry-run", action="store_true", help="List and preview without publishing or modifying state")
    parser.add_argument("--seed-seen", action="store_true", help="Mark current fetched notices as seen without publishing")
    args = parser.parse_args()

    load_local_env()
    seen = load_seen()
    seen_items: dict = seen.setdefault("items", {})

    raw_candidates = collect_candidates()
    fresh: list[dict] = []
    for item in raw_candidates:
        nid = notice_id(item["official_url"])
        if nid in seen_items:
            continue
        category, audiences, score = classify_notice(item["raw_title"], item["board"])
        item["nid"] = nid
        item["category"] = category
        item["audiences"] = audiences
        item["score"] = score
        fresh.append(item)

    fresh.sort(key=lambda x: (x["score"], x["source_key"] == "manual_maha"), reverse=True)
    print(f"FRESH_NOTICES: {len(fresh)}")

    if not fresh:
        print("NO_NEW_NOTIFICATIONS")
        return 0

    if args.dry_run:
        for item in fresh[: max(5, args.max_publish)]:
            title = build_seo_title(item, item["category"])
            print(
                f"DRY_RUN [{item['score']}] {item['board']} | {item['category']} | "
                f"{title} => {item['official_url']}"
            )
        return 0

    if args.seed_seen:
        for item in fresh:
            seen_items[item["nid"]] = {
                "title": item["raw_title"],
                "official_url": item["official_url"],
                "status": "seeded",
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
        save_seen(seen)
        print(f"SEEDED_SEEN: {len(fresh)}")
        return 0

    blog_id = os.getenv("BLOGGER_BLOG_ID", DEFAULT_BLOG_ID).strip()
    token = get_access_token()
    batch = fresh[: max(1, args.max_publish)]
    published = 0

    for item in batch:
        seo_title = build_seo_title(item, item["category"])
        html_body = build_post_html(item, seo_title, item["category"], item["audiences"])
        labels = [
            item["board"],
            "Notifications",
            item["category"],
            "Official Updates",
        ]
        if item["category"] == "Scholarship / Scheme":
            labels.extend(["Scholarships", "Students"])
        elif item["category"] == "Career / Admission Alert":
            labels.extend(["Careers", "Students"])
        elif item["category"] == "Teacher / Staff Notice":
            labels.append("Teachers")
        elif item["category"] == "School / Compliance":
            labels.append("Schools")
        elif item["category"] == "GR / Rules / Acts":
            labels.extend(["Teachers", "Schools", "Students"])
        labels = list(dict.fromkeys(labels))
        res = publish_to_blogger(blog_id, token, seo_title, html_body, labels)
        seen_items[item["nid"]] = {
            "board": item["board"],
            "category": item["category"],
            "raw_title": item["raw_title"],
            "seo_title": seo_title,
            "official_url": item["official_url"],
            "blogger_post_id": res.get("id", ""),
            "published_url": res.get("url", ""),
            "status": "published",
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
        save_seen(seen)
        published += 1
        print(f"PUBLISHED_NOTIFICATION: {seo_title} -> {res.get('url', '')}")

    print(f"DONE_PUBLISHED={published}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

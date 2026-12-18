"""Generate SEO-optimized BoardSetuHub Blogger HTML posts using the Gemini API plugin SDK."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from google import genai

ROOT = Path(r"C:\Users\ADILA\.gemini\antigravity\scratch\boardsetuhub")
CALENDAR_PATH = ROOT / "data" / "seo-content-calendar.json"
MANIFEST_PATH = ROOT / "data" / "drive-pdf-manifest.json"
ENV_FALLBACK = Path(r"C:\Users\ADILA\.gemini\antigravity\scratch\budget-parivar\.env")


def load_gemini_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        return key
    for env_path in (ROOT / ".env", ENV_FALLBACK):
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("GEMINI_API_KEY="):
                    val = line.split("=", 1)[1].strip()
                    if val:
                        return val
    raise RuntimeError("GEMINI_API_KEY not found in environment or .env")


def build_prompt(entry: dict, drive_cards_html: str) -> str:
    return f"""Write a complete, accurate, student-friendly HTML study article (750-950 words) for BoardSetuHub (boardsetuhub.blogspot.com).

Target Topic: {entry['title']}
Board & Class: {entry['board']}
Subject: {entry['subject']}
Primary SEO Keyword: {entry['target_keyword']}

STRICT HTML & FORMATTING RULES:
1. Output ONLY clean body HTML (NO <html>, <head>, <body>, or markdown code fences).
2. Start with:
   <div class="bs-note-box"><p><strong>Board:</strong> <span class="notranslate">{entry['board']}</span> &bull; <strong>Subject:</strong> {entry['subject']}</p><p><strong>Medium Tip:</strong> Use <em>Select Language</em> at the top bar to read these notes in <strong>Marathi, Hindi, Gujarati, or Urdu</strong>.</p></div>
3. Write in crisp, clear, simple English (12-18 word sentences) so Google Translate converts it naturally into regional Indian languages.
4. Wrap ALL formulas, chemical symbols (like H2SO4, NaCl, MgO), variables, atomic numbers, and SI units in <span class="notranslate">...</span>.
5. Include these exact sections using BoardSetuHub CSS classes:
   - Short SEO intro paragraph mentioning the board exam weightage & why this chapter matters.
   - Core Concepts & Definitions (clear <h3> headings, bullet lists, and at least one comparison <div class="bs-table-wrap"><table class="bs-table">...</table></div>).
   - <div class="bs-formula-box"> with key rules/formulas/trends.
   - 3 Solved Previous Year Questions (PYQs) inside <div class="bs-qa-box"> blocks (each with marks and step-by-step marking-scheme solution).
   - <div class="bs-tip-box"> with Board Exam Mistake Alert.
   - 2-3 Frequently Asked Questions (FAQ) at the end.
6. Include these Google Drive PDF download cards near the bottom (verbatim):
{drive_cards_html}
"""


def find_matching_drive_cards(board: str, subject: str) -> str:
    if not MANIFEST_PATH.exists():
        return ""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8-sig"))
    subj_low = subject.lower()
    cards = []
    for item in manifest.get("files", []):
        cat = item.get("category", "")
        fname = item.get("filename", "").lower()
        match_board = (
            ("maharashtra-10" in board.lower() and cat.startswith("mh10"))
            or ("maharashtra-12" in board.lower() and cat.startswith("mh12"))
            or ("cbse-10" in board.lower() and cat.startswith("cbse10"))
            or ("cbse-12" in board.lower() and cat.startswith("cbse12"))
        )
        match_subj = any(k in fname for k in subj_low.replace("(", " ").replace(")", " ").split() if len(k) > 3)
        if match_board and (match_subj or "part" in subj_low):
            badge = "PYQ PDF" if "pyq" in cat else "BOOK PDF"
            url = f"https://drive.google.com/file/d/{item['drive_id']}/view"
            cards.append(
                f'<div class="bs-drive-card" data-badge="{badge}" '
                f'data-title="{item["title"]}" '
                f'data-meta="Official PDF ({item["size_mb"]} MB) • Free Google Drive Download" '
                f'data-drive-url="{url}"></div>'
            )
    if "cbse-10" in board.lower() and "math" in subj_low:
        cards.append(
            '<div class="bs-drive-card" data-badge="BOOK PDF" '
            'data-title="NCERT Class 10 Maths Chapter 1: Real Numbers (Book PDF)" '
            'data-meta="Official NCERT PDF • Read Online or Download via Google Drive" '
            'data-drive-url="https://drive.google.com/file/d/1h1w3yacJQXdfz0D9zWNXFNms4ZjBe7rT/view"></div>'
        )
    return "\n".join(cards[:4])


def generate_day(day_num: int, model: str = "gemini-4-hydrogen") -> list[Path]:
    cal = json.loads(CALENDAR_PATH.read_text(encoding="utf-8"))
    entries = [e for e in cal["calendar"] if e["day"] == day_num]
    if not entries:
        raise SystemExit(f"No calendar entries found for day {day_num}")

    client = genai.Client(api_key=load_gemini_key())
    out_dir = ROOT / "content" / f"day-{day_num:02d}"
    out_dir.mkdir(parents=True, exist_ok=True)
    generated = []

    for entry in entries:
        cards = find_matching_drive_cards(entry["board"], entry["subject"])
        prompt = build_prompt(entry, cards)
        interaction = client.interactions.create(model=model, input=prompt)
        html_out = (interaction.output_text or "").strip()
        if html_out.startswith("```"):
            html_out = html_out.strip("`").lstrip("html").strip()
        slug = f"day{day_num:02d}_slot{entry['slot']}_{entry['board'].lower()}.html"
        out_path = out_dir / slug
        out_path.write_text(html_out, encoding="utf-8")
        generated.append(out_path)
        print(f"GENERATED ({len(html_out)} chars): {out_path}")
    return generated


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", type=int, required=True, help="Calendar day number (e.g. 2)")
    parser.add_argument("--model", default="gemini-4-hydrogen", help="Gemini model ID")
    args = parser.parse_args()
    generate_day(args.day, model=args.model)

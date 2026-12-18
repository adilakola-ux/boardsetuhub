"""Convert copied NotebookLM Markdown/text study notes into BoardSetuHub Blogger HTML."""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

from scripts.make_blogger_post import render_notes_post


def parse_notebooklm_markdown(raw: str, board: str, cls: str, subject: str, drive_url: str = "") -> dict:
    """Parse NotebookLM headings/bullets into BoardSetuHub post JSON."""
    concepts: list[str] = []
    formulas: list[str] = []
    exam_tip = ""
    section = "concepts"

    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        if s.startswith("#"):
            if "formula" in low or "equation" in low:
                section = "formulas"
            elif "tip" in low or "exam" in low:
                section = "tip"
            else:
                section = "concepts"
            continue

        cleaned = re.sub(r"^[-*•]\s+|\d+\.\s+", "", s).strip()
        cleaned = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(cleaned))
        if section == "formulas":
            formulas.append(cleaned)
        elif section == "tip" and not exam_tip:
            exam_tip = re.sub(r"</?strong>", "", cleaned)
        else:
            concepts.append(cleaned)

    resources = []
    if drive_url.strip():
        resources.append(
            {
                "badge": "PDF",
                "title": f"{subject} Chapter Notes & PYQs",
                "meta": f"{board} • Class {cls}",
                "drive_url": drive_url.strip(),
            }
        )

    return {
        "board": board,
        "class": cls,
        "subject": subject,
        "concepts": concepts[:25],
        "formulas": formulas[:15],
        "exam_tip": exam_tip,
        "resources": resources,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert NotebookLM notes (.md/.txt) to Blogger HTML.")
    parser.add_argument("input_file", type=Path, help="Path to NotebookLM exported/pasted .md or .txt file")
    parser.add_argument("--out", type=Path, required=True, help="Output Blogger HTML file")
    parser.add_argument("--board", default="Maharashtra State Board (SSC)")
    parser.add_argument("--cls", default="10th")
    parser.add_argument("--subject", default="Science")
    parser.add_argument("--drive-url", default="")
    args = parser.parse_args()

    raw = args.input_file.read_text(encoding="utf-8")
    data = parse_notebooklm_markdown(raw, args.board, args.cls, args.subject, args.drive_url)
    rendered = render_notes_post(data)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(rendered, encoding="utf-8")
    print(f"Converted NotebookLM notes -> {args.out}")


if __name__ == "__main__":
    main()

"""Generate ready-to-paste Blogger HTML posts for BoardSetuHub from JSON input."""

import argparse
import html
import json
from pathlib import Path


def build_drive_card(badge: str, title: str, meta: str, drive_url: str) -> str:
    return (
        '<div class="bs-drive-card"\n'
        f'     data-badge="{html.escape(badge)}"\n'
        f'     data-title="{html.escape(title)}"\n'
        f'     data-meta="{html.escape(meta)}"\n'
        f'     data-drive-url="{html.escape(drive_url)}">\n'
        "</div>\n"
    )


def render_notes_post(data: dict) -> str:
    board = html.escape(data.get("board", "Maharashtra State Board (SSC)"))
    cls = html.escape(str(data.get("class", "10th")))
    subject = html.escape(data.get("subject", "Science"))
    points = data.get("concepts", [])
    formulas = data.get("formulas", [])
    exam_tip = html.escape(data.get("exam_tip", ""))
    video_id = data.get("youtube_id", "").strip()

    parts = [
        '<div class="bs-note-box">',
        f'  <p><strong>Board:</strong> <span class="notranslate">{board}</span> &bull; '
        f'<strong>Class:</strong> <span class="notranslate">{cls}</span> &bull; '
        f'<strong>Subject:</strong> {subject}</p>',
        "  <p><strong>Medium Tip:</strong> Use <em>Select Language</em> at the top to translate these notes into Marathi, Hindi, or any Indian language.</p>",
        "</div>",
    ]

    if video_id:
        parts.append(
            f'<div class="bs-video-wrap"><iframe src="https://www.youtube.com/embed/{html.escape(video_id)}" allowfullscreen="allowfullscreen" title="PYQ Explainer"></iframe></div>'
        )

    if points:
        parts.append("<h3>Key Concepts in Simple Words</h3><ul>")
        for p in points:
            parts.append(f"  <li>{p}</li>")
        parts.append("</ul>")

    if formulas:
        parts.append('<div class="bs-formula-box"><strong>Important Formulas:</strong><ul>')
        for f in formulas:
            parts.append(f'  <li><span class="notranslate">{f}</span></li>')
        parts.append("</ul></div>")

    if exam_tip:
        parts.append(f'<div class="bs-tip-box"><strong>Board Exam Tip:</strong> {exam_tip}</div>')

    for res in data.get("resources", []):
        parts.append(
            build_drive_card(
                res.get("badge", "PDF"),
                res.get("title", "Download Resource"),
                res.get("meta", f"{board} • Class {cls}"),
                res.get("drive_url", ""),
            )
        )

    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Blogger HTML snippet from JSON.")
    parser.add_argument("input_json", type=Path, help="Path to post data JSON")
    parser.add_argument("--out", type=Path, default=None, help="Output HTML file path")
    args = parser.parse_args()

    data = json.loads(args.input_json.read_text(encoding="utf-8"))
    rendered = render_notes_post(data)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(rendered)


if __name__ == "__main__":
    main()

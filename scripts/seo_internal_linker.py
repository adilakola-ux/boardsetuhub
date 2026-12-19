"""Build SEO internal-link blocks from live BoardSetuHub sitemap and inject into local HTML posts."""

from __future__ import annotations

import argparse
import html
import re
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SITEMAP_URL = "https://boardsetuhub.blogspot.com/sitemap.xml"


def fetch_sitemap_urls(sitemap_url: str = SITEMAP_URL) -> list[dict[str, str]]:
    req = urllib.request.Request(sitemap_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_text = resp.read().decode("utf-8", errors="ignore")
    locs = re.findall(r"<loc>(.*?)</loc>", xml_text)
    items: list[dict[str, str]] = []
    for u in locs:
        slug = u.rstrip("/").split("/")[-1].replace(".html", "")
        title = " ".join(w.capitalize() for w in slug.split("-") if w)
        items.append({"url": u, "title": title})
    return items


def build_related_block(items: list[dict[str, str]], limit: int = 5) -> str:
    links_html = "\n".join(
        f'  <li><a href="{html.escape(it["url"])}">{html.escape(it["title"])}</a></li>'
        for it in items[:limit]
    )
    return (
        '\n<!-- bs-related-links -->\n'
        '<div class="bs-note-box" style="margin-top:20px;">\n'
        '  <p><strong>More Free Board Notes &amp; PYQs:</strong></p>\n'
        f'  <ul>\n{links_html}\n  </ul>\n'
        '</div>\n'
        '<!-- /bs-related-links -->\n'
    )


def inject_into_local_posts(items: list[dict[str, str]]) -> int:
    content_dir = BASE_DIR / "content"
    updated = 0
    for f in sorted(content_dir.rglob("*.html")):
        txt = f.read_text(encoding="utf-8", errors="ignore")
        if "<!-- bs-related-links -->" in txt:
            continue
        low = f.name.lower()
        if "cbse" in low:
            matched = [i for i in items if "cbse" in i["url"].lower()]
        elif "12" in low or "hsc" in low or "physics" in low:
            matched = [i for i in items if "hsc" in i["url"].lower() or "12" in i["url"].lower()]
        else:
            matched = [i for i in items if "ssc" in i["url"].lower() or "10" in i["url"].lower()]
        chosen = matched[:5] if matched else items[:5]
        block = build_related_block(chosen, limit=5)
        f.write_text(txt.rstrip() + "\n" + block, encoding="utf-8")
        updated += 1
    return updated


def write_directory_widget(items: list[dict[str, str]], out_path: Path) -> None:
    rows = "\n".join(
        f'  <li><a href="{html.escape(it["url"])}">{html.escape(it["title"])}</a></li>'
        for it in items
    )
    widget = (
        '<div class="bs-note-box">\n'
        '  <h3>All Study Notes, PYQs &amp; Books (BoardSetuHub)</h3>\n'
        f'  <ul>\n{rows}\n  </ul>\n'
        '</div>\n'
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(widget, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Add internal SEO links to BoardSetuHub posts.")
    parser.add_argument("--skip-inject", action="store_true")
    args = parser.parse_args()

    items = fetch_sitemap_urls()
    print(f"Fetched {len(items)} live URLs from sitemap.xml")

    widget_path = BASE_DIR / "blogger" / "all-posts-directory.html"
    write_directory_widget(items, widget_path)
    print(f"Wrote directory widget -> {widget_path}")

    if not args.skip_inject:
        count = inject_into_local_posts(items)
        print(f"Injected related internal links into {count} local HTML posts")


if __name__ == "__main__":
    main()

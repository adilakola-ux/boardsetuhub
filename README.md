# BoardSetuHub — Class 10 & 12 (Maharashtra Board & CBSE)

Free study portal hosted on **Google Blogger** (`boardsetuhub.blogspot.com`) with source templates, automation scripts, and branding managed on **GitHub** (`adilakola-ux/boardsetuhub`), plus PDF storage on **Google Drive**.

## Folder Structure
- `assets/branding/` — Official BoardSetuHub logos, square icon, banner, and social poster.
- `assets/js/` — Standalone Google Drive card hydrator & Google Translate initializer.
- `blogger/theme.xml` — Complete mobile-first Blogger XML theme (with dark mode, search, labels, Google Translate, and Google Drive preview/download modal).
- `blogger/post-template-*.html` — Copy-paste HTML templates for Easy Notes, PYQs, and Textbooks.
- `content/maharashtra/` — Starter Maharashtra Board (SSC 10th & HSC 12th) notes & PYQ HTML posts.
- `scripts/` — Helper scripts for Blogger post generation and Phase 2 AI female voice samples (`edge-tts`).

## How to Upload Theme to Blogger (1-Time Setup)
1. Open [Blogger](https://www.blogger.com) -> **Theme**.
2. Click the dropdown arrow next to **Customize** -> **Restore** -> **Upload**.
3. Select `blogger/theme.xml` from this repository.

## How to Publish a New Post in 2 Minutes
1. In Blogger, click **New Post** -> switch top-left editor icon from **Compose view** to **HTML view**.
2. Copy HTML from `blogger/post-template-notes.html` (or `post-template-pyq.html` / `post-template-book.html`), or a file from `content/`.
3. Paste your Google Drive share link into `data-drive-url="..."`.
4. Add Blogger Labels on the right sidebar (for example: `Maharashtra-10, Notes, Science` or `CBSE-12, PYQ, Physics`).
5. Click **Publish**!

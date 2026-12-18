"""PDF toolkit for BoardSetuHub using pypdf, PyMuPDF (fitz), and pikepdf."""

from __future__ import annotations

import argparse
from pathlib import Path

import pymupdf
from pypdf import PdfWriter


def extract_text(pdf_path: Path, out_txt: Path, max_pages: int | None = None) -> None:
    doc = pymupdf.open(str(pdf_path))
    chunks: list[str] = []
    for idx, page in enumerate(doc):
        if max_pages is not None and idx >= max_pages:
            break
        chunks.append(f"--- Page {idx + 1} ---\n{page.get_text('text').strip()}")
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    out_txt.write_text("\n\n".join(chunks), encoding="utf-8")
    print(f"Extracted {len(chunks)} pages -> {out_txt}")


def merge_pdfs(inputs: list[Path], out_pdf: Path) -> None:
    writer = PdfWriter()
    for p in inputs:
        writer.append(str(p))
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with out_pdf.open("wb") as fh:
        writer.write(fh)
    print(f"Merged {len(inputs)} PDFs -> {out_pdf}")


def compress_pdf(pdf_path: Path, out_pdf: Path) -> None:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    doc.save(str(out_pdf), garbage=4, deflate=True, clean=True)
    doc.close()
    orig_kb = pdf_path.stat().st_size / 1024
    new_kb = out_pdf.stat().st_size / 1024
    print(f"Compressed {orig_kb:.1f} KB -> {new_kb:.1f} KB ({out_pdf})")


def main() -> None:
    parser = argparse.ArgumentParser(description="BoardSetuHub PDF Toolkit")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract", help="Extract clean text from PDF")
    p_ext.add_argument("pdf", type=Path)
    p_ext.add_argument("--out", type=Path, required=True)
    p_ext.add_argument("--max-pages", type=int, default=None)

    p_mrg = sub.add_parser("merge", help="Merge multiple PDFs into one")
    p_mrg.add_argument("pdfs", type=Path, nargs="+")
    p_mrg.add_argument("--out", type=Path, required=True)

    p_cmp = sub.add_parser("compress", help="Compress and web-optimize a PDF")
    p_cmp.add_argument("pdf", type=Path)
    p_cmp.add_argument("--out", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "extract":
        extract_text(args.pdf, args.out, args.max_pages)
    elif args.cmd == "merge":
        merge_pdfs(args.pdfs, args.out)
    elif args.cmd == "compress":
        compress_pdf(args.pdf, args.out)


if __name__ == "__main__":
    main()

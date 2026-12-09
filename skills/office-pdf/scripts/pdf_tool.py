#!/usr/bin/env python3
"""
pdf_tool.py - Fast, token-efficient PDF CLI for AI agents.

Commands:
  read       Extract structured Markdown with tables and headings (pymupdf4llm).
  info       Inspect PDF page count, metadata, page sizes, and encryption.
  merge      Combine multiple PDF files into one.
  split      Extract a page range or single pages to a new PDF.
  rotate     Rotate pages (90, 180, 270, 360 degrees).
  watermark  Add text watermark across pages.
  render     Render PDF pages to PNG images for visual inspection.
  create     Compile Typst markup or file into a finished PDF.
"""

import argparse
import json
import os
import sys
import tempfile
from typing import List, Optional

try:
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

try:
    import pymupdf4llm
    HAS_PYMUPDF4LLM = True
except ImportError:
    HAS_PYMUPDF4LLM = False

try:
    import typst
    HAS_TYPST = True
except ImportError:
    HAS_TYPST = False


def check_pymupdf():
    """Verify PyMuPDF installation."""
    if not HAS_PYMUPDF:
        print("Error: PyMuPDF is not installed. Run: pip install pymupdf", file=sys.stderr)
        sys.exit(1)


def parse_page_spec(spec: str, total_pages: int) -> List[int]:
    """Parse page specification like '1-3,5,7' to 0-based page indices."""
    pages = set()
    parts = spec.split(",")
    for p in parts:
        p = p.strip()
        if "-" in p:
            start_s, end_s = p.split("-", 1)
            start_s, end_s = start_s.strip(), end_s.strip()
            if (not start_s or start_s.isdigit()) and (not end_s or end_s.isdigit()):
                start = int(start_s) if start_s else 1
                end = int(end_s) if end_s else total_pages
                if start <= end:
                    for i in range(max(1, start), min(total_pages, end) + 1):
                        pages.add(i - 1)
        elif p.isdigit():
            val = int(p)
            if 1 <= val <= total_pages:
                pages.add(val - 1)
    return sorted(list(pages))


def open_document(file_path: str, password: Optional[str] = None):
    """Open and authenticate PDF document with clean error reporting."""
    check_pymupdf()
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    try:
        doc = pymupdf.open(file_path)
    except pymupdf.EmptyFileError:
        print(f"Error: Empty PDF file: {file_path}", file=sys.stderr)
        sys.exit(1)
    except pymupdf.FileDataError:
        print(f"Error: Corrupted or invalid PDF file: {file_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error opening {file_path}: {e}", file=sys.stderr)
        sys.exit(1)

    if password:
        if doc.authenticate(password) == 0:
            print(f"Error: Incorrect password for file: {file_path}", file=sys.stderr)
            doc.close()
            sys.exit(1)

    return doc


def require_page_access(doc, file_path: str):
    """Make sure document is accessible before page-level operations."""
    if doc.is_encrypted:
        print(f"Error: File is password-protected: {file_path}", file=sys.stderr)
        doc.close()
        sys.exit(1)


def save_document(doc, output_path: str, source_path: Optional[str] = None):
    """Save document, handling in-place overwrite safely via temporary file."""
    out_abs = os.path.abspath(output_path)
    out_dir = os.path.dirname(out_abs)
    os.makedirs(out_dir, exist_ok=True)

    is_inplace = source_path is not None and os.path.abspath(source_path) == out_abs

    if is_inplace:
        fd, temp_path = tempfile.mkstemp(dir=out_dir, prefix="tmp_pdf_", suffix=".pdf")
        os.close(fd)
        try:
            doc.save(temp_path)
            doc.close()
            os.replace(temp_path, out_abs)
        except Exception:
            if not doc.is_closed:
                doc.close()
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise
    else:
        try:
            doc.save(out_abs)
        finally:
            doc.close()


def cmd_read(args: argparse.Namespace):
    """Convert PDF to structured Markdown using pymupdf4llm."""
    file_path = args.file
    doc = open_document(file_path, args.password)
    require_page_access(doc, file_path)

    try:
        pages = parse_page_spec(args.pages, doc.page_count) if args.pages else None
        if args.pages and not pages:
            print(f"Error: No valid pages selected with specification: '{args.pages}'", file=sys.stderr)
            sys.exit(1)

        if HAS_PYMUPDF4LLM:
            md_text = pymupdf4llm.to_markdown(doc, pages=pages)
        else:
            selected_pages = pages if pages is not None else range(doc.page_count)
            texts = []
            for p_idx in selected_pages:
                page = doc[p_idx]
                texts.append(f"<!-- Page {p_idx + 1} -->\n" + page.get_text())
            md_text = "\n\n".join(texts)

        if args.head and args.head > 0:
            lines = md_text.splitlines()[:args.head]
            md_text = "\n".join(lines)
        print(md_text)
    except Exception as e:
        print(f"Error reading PDF: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        doc.close()


def cmd_info(args: argparse.Namespace):
    """Inspect PDF metadata and structure."""
    file_path = args.file
    doc = open_document(file_path, args.password)

    try:
        file_size_kb = os.path.getsize(file_path) / 1024.0
        meta = doc.metadata or {}

        info_dict = {
            "file": file_path,
            "size_kb": round(file_size_kb, 2),
            "page_count": doc.page_count,
            "is_encrypted": bool(doc.is_encrypted or doc.needs_pass),
            "title": meta.get("title", ""),
            "author": meta.get("author", ""),
            "subject": meta.get("subject", ""),
            "producer": meta.get("producer", ""),
            "page1_has_text": None,
            "pages_summary": []
        }

        if not doc.is_encrypted:
            info_dict["page1_has_text"] = bool(doc[0].get_text().strip()) if doc.page_count > 0 else False
            for i in range(min(5, doc.page_count)):
                page = doc[i]
                rect = page.rect
                info_dict["pages_summary"].append({
                    "page": i + 1,
                    "width": round(rect.width, 1),
                    "height": round(rect.height, 1)
                })
    except Exception as e:
        print(f"Error reading PDF info: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        doc.close()

    if args.json:
        print(json.dumps(info_dict, indent=2, ensure_ascii=False))
    else:
        print(f"File: {file_path}")
        print(f"Size: {info_dict['size_kb']:.2f} KB | Total Pages: {info_dict['page_count']}")
        print(f"Encrypted: {info_dict['is_encrypted']}")
        if info_dict["title"]:
            print(f"Title: {info_dict['title']}")
        if info_dict["author"]:
            print(f"Author: {info_dict['author']}")
        if info_dict["pages_summary"]:
            print(f"Page 1 Dimensions: {info_dict['pages_summary'][0]['width']} x {info_dict['pages_summary'][0]['height']} pt")
        if info_dict["page1_has_text"] is not None:
            print(f"Page 1 Has Text: {info_dict['page1_has_text']}")


def cmd_merge(args: argparse.Namespace):
    """Merge multiple PDF files into one output file."""
    check_pymupdf()
    output_path = args.output
    inputs = args.inputs

    if len(inputs) < 2:
        print("Error: Specify at least two input PDF files to merge.", file=sys.stderr)
        sys.exit(1)

    merged = pymupdf.open()
    total_merged = 0

    try:
        for in_file in inputs:
            doc = open_document(in_file)
            if doc.is_encrypted:
                print(f"Error: Input file is password-protected: {in_file}", file=sys.stderr)
                doc.close()
                merged.close()
                sys.exit(1)
            try:
                merged.insert_pdf(doc)
                total_merged += doc.page_count
            finally:
                doc.close()

        save_document(merged, output_path)
    except Exception as e:
        print(f"Error merging files: {e}", file=sys.stderr)
        if not merged.is_closed:
            merged.close()
        sys.exit(1)

    print(f"Success: Merged {len(inputs)} files ({total_merged} pages) into {output_path}")


def cmd_split(args: argparse.Namespace):
    """Extract a range of pages into a new PDF."""
    file_path = args.file
    output_path = args.output or file_path
    page_spec = args.pages

    doc = open_document(file_path, args.password)
    require_page_access(doc, file_path)

    try:
        page_indices = parse_page_spec(page_spec, doc.page_count)
        if not page_indices:
            print(f"Error: No valid pages selected with specification: '{page_spec}'", file=sys.stderr)
            doc.close()
            sys.exit(1)

        out_doc = pymupdf.open()
        try:
            for idx in page_indices:
                out_doc.insert_pdf(doc, from_page=idx, to_page=idx)
            if os.path.abspath(file_path) == os.path.abspath(output_path):
                doc.close()
            save_document(out_doc, output_path, source_path=file_path)
        except Exception:
            if not out_doc.is_closed:
                out_doc.close()
            raise
    except Exception as e:
        print(f"Error splitting PDF: {e}", file=sys.stderr)
        if not doc.is_closed:
            doc.close()
        sys.exit(1)
    finally:
        if not doc.is_closed:
            doc.close()

    print(f"Success: Extracted {len(page_indices)} page(s) ({page_spec}) into {output_path}")


def cmd_rotate(args: argparse.Namespace):
    """Rotate pages in a PDF file."""
    file_path = args.file
    output_path = args.output or file_path
    angle = args.angle

    if angle not in [90, 180, 270, 360]:
        print("Error: Angle must be 90, 180, 270, or 360.", file=sys.stderr)
        sys.exit(1)

    doc = open_document(file_path, args.password)
    require_page_access(doc, file_path)

    try:
        page_indices = parse_page_spec(args.pages, doc.page_count) if args.pages else list(range(doc.page_count))
        if not page_indices:
            print(f"Error: No valid pages selected with specification: '{args.pages}'", file=sys.stderr)
            doc.close()
            sys.exit(1)

        for idx in page_indices:
            doc[idx].set_rotation((doc[idx].rotation + angle) % 360)

        save_document(doc, output_path, source_path=file_path)
    except Exception as e:
        print(f"Error rotating pages: {e}", file=sys.stderr)
        if not doc.is_closed:
            doc.close()
        sys.exit(1)

    print(f"Success: Rotated {len(page_indices)} page(s) by {angle} degrees. Saved to {output_path}")


def cmd_watermark(args: argparse.Namespace):
    """Add a diagonal text watermark to pages."""
    file_path = args.file
    text = args.text
    output_path = args.output or file_path

    doc = open_document(file_path, args.password)
    require_page_access(doc, file_path)

    try:
        page_indices = parse_page_spec(args.pages, doc.page_count) if args.pages else list(range(doc.page_count))
        if not page_indices:
            print(f"Error: No valid pages selected with specification: '{args.pages}'", file=sys.stderr)
            doc.close()
            sys.exit(1)

        fontsize = args.fontsize or 48
        text_width = pymupdf.get_text_length(text, fontname="helv", fontsize=fontsize)
        for idx in page_indices:
            page = doc[idx]
            rect = page.rect
            center = pymupdf.Point(rect.width / 2, rect.height / 2)
            start_pt = pymupdf.Point(center.x - text_width / 2, center.y + fontsize / 3)
            page.insert_text(
                start_pt,
                text,
                fontsize=fontsize,
                fontname="helv",
                color=(0.75, 0.75, 0.75),
                morph=(center, pymupdf.Matrix(45))
            )

        save_document(doc, output_path, source_path=file_path)
    except Exception as e:
        print(f"Error adding watermark: {e}", file=sys.stderr)
        if not doc.is_closed:
            doc.close()
        sys.exit(1)

    print(f"Success: Watermark '{text}' added to {len(page_indices)} page(s). Saved to {output_path}")


def cmd_render(args: argparse.Namespace):
    """Render PDF pages to PNG images for visual inspection."""
    check_pymupdf()
    file_path = args.file
    output_dir = args.output
    dpi = args.dpi or 150

    doc = open_document(file_path, args.password)
    require_page_access(doc, file_path)

    try:
        page_indices = parse_page_spec(args.pages, doc.page_count) if args.pages else list(range(doc.page_count))
        if not page_indices:
            print(f"Error: No valid pages selected with specification: '{args.pages}'", file=sys.stderr)
            doc.close()
            sys.exit(1)

        os.makedirs(output_dir, exist_ok=True)
        saved_files = []
        for idx in page_indices:
            page = doc[idx]
            pix = page.get_pixmap(dpi=dpi)
            out_file = os.path.join(output_dir, f"page_{idx + 1:03d}.png")
            pix.save(out_file)
            saved_files.append(out_file)
        doc.close()
    except Exception as e:
        print(f"Error rendering PDF pages: {e}", file=sys.stderr)
        if not doc.is_closed:
            doc.close()
        sys.exit(1)

    print(f"Success: Rendered {len(saved_files)} page(s) at {dpi} DPI to {output_dir}")


def cmd_create(args: argparse.Namespace):
    """Compile Typst markup or file into a PDF."""
    if not HAS_TYPST:
        print("Error: 'typst' python library is not installed. Run: pip install typst", file=sys.stderr)
        sys.exit(1)

    output_path = args.output
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    try:
        if args.input:
            if not os.path.exists(args.input):
                print(f"Error: Input file not found: {args.input}", file=sys.stderr)
                sys.exit(1)
            typst.compile(args.input, output=output_path)
        elif args.code:
            with tempfile.NamedTemporaryFile("w", suffix=".typ", delete=False, encoding="utf-8") as f:
                f.write(args.code)
                temp_name = f.name
            try:
                typst.compile(temp_name, output=output_path)
            finally:
                if os.path.exists(temp_name):
                    os.remove(temp_name)
        else:
            print("Error: Specify either --input <file.typ> or --code '<typst code>'", file=sys.stderr)
            sys.exit(1)
    except typst.TypstError as e:
        print(f"Error: Typst compilation failed: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error creating PDF: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Success: PDF generated with Typst at {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="pdf_tool: Fast, token-efficient PDF CLI for AI agents."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Read
    p_read = subparsers.add_parser("read", help="Extract Markdown with tables.")
    p_read.add_argument("file", help="Path to .pdf file")
    p_read.add_argument("--pages", help="Pages spec, e.g. 1-3,5")
    p_read.add_argument("--head", type=int, help="Limit output to first N lines")
    p_read.add_argument("--password", help="Password for encrypted PDF")

    # Info
    p_info = subparsers.add_parser("info", help="Inspect PDF structure and metadata.")
    p_info.add_argument("file", help="Path to .pdf file")
    p_info.add_argument("--json", action="store_true", help="Output as JSON")
    p_info.add_argument("--password", help="Password for encrypted PDF")

    # Merge
    p_merge = subparsers.add_parser("merge", help="Merge multiple PDFs.")
    p_merge.add_argument("--output", required=True, help="Destination PDF path")
    p_merge.add_argument("inputs", nargs="+", help="Input PDF paths in order")

    # Split
    p_split = subparsers.add_parser("split", help="Extract pages to new PDF.")
    p_split.add_argument("file", help="Source PDF path")
    p_split.add_argument("--pages", required=True, help="Pages to extract, e.g. 1-5")
    p_split.add_argument("--output", help="Destination PDF path (defaults to overwrite)")
    p_split.add_argument("--password", help="Password for encrypted PDF")

    # Rotate
    p_rot = subparsers.add_parser("rotate", help="Rotate pages.")
    p_rot.add_argument("file", help="Path to .pdf file")
    p_rot.add_argument("--angle", type=int, required=True, choices=[90, 180, 270, 360], help="Degrees clockwise")
    p_rot.add_argument("--pages", help="Pages to rotate (defaults to all)")
    p_rot.add_argument("--output", help="Destination path (defaults to overwrite)")
    p_rot.add_argument("--password", help="Password for encrypted PDF")

    # Watermark
    p_wm = subparsers.add_parser("watermark", help="Add text watermark.")
    p_wm.add_argument("file", help="Path to .pdf file")
    p_wm.add_argument("--text", required=True, help="Watermark text")
    p_wm.add_argument("--pages", help="Pages to watermark (defaults to all)")
    p_wm.add_argument("--fontsize", type=float, default=48, help="Font size")
    p_wm.add_argument("--output", help="Destination path (defaults to overwrite)")
    p_wm.add_argument("--password", help="Password for encrypted PDF")

    # Render
    p_render = subparsers.add_parser("render", help="Render pages to PNG images.")
    p_render.add_argument("file", help="Path to .pdf file")
    p_render.add_argument("--output-dir", "--output", dest="output", required=True, help="Destination directory for PNG files")
    p_render.add_argument("--pages", help="Pages to render (defaults to all)")
    p_render.add_argument("--dpi", type=int, default=150, help="Resolution in DPI (default 150)")
    p_render.add_argument("--password", help="Password for encrypted PDF")

    # Create
    p_create = subparsers.add_parser("create", help="Compile Typst into PDF.")
    p_create.add_argument("--output", required=True, help="Destination PDF path")
    p_create.add_argument("--input", help="Source .typ file")
    p_create.add_argument("--code", help="Typst source string")

    args = parser.parse_args()

    if args.command == "read":
        cmd_read(args)
    elif args.command == "info":
        cmd_info(args)
    elif args.command == "merge":
        cmd_merge(args)
    elif args.command == "split":
        cmd_split(args)
    elif args.command == "rotate":
        cmd_rotate(args)
    elif args.command == "watermark":
        cmd_watermark(args)
    elif args.command == "render":
        cmd_render(args)
    elif args.command == "create":
        cmd_create(args)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
word_tool.py - Fast, token-efficient Word (.docx) CLI for AI agents.

Commands:
  read     Extract clean Markdown or text from .docx (protects LLM context tokens).
  create   Compile Markdown or text into styled .docx documents.
  info     Inspect document structure: paragraphs, tables, sections, footnotes, properties.
  replace  Safely replace text occurrences inside runs or paragraphs.
  render   Render .docx pages to PNG images for visual (vision) verification.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from typing import List, Optional, Set, Tuple

try:
    import docx
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.oxml.text.run import _RunContentAppender
    from docx.shared import Cm, RGBColor
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    from docx.text.run import Run
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

DEFAULT_REFERENCE_DOC = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
    "default-reference.docx",
)


def check_docx():
    """Ensure python-docx is installed."""
    if not HAS_DOCX:
        print("Error: 'python-docx' is not installed. Run: pip install python-docx", file=sys.stderr)
        sys.exit(1)


def set_run_text(run_elem, text: str):
    """Set text of a run element while preserving formatting and non-text children."""
    for child in list(run_elem):
        tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag in ("t", "tab", "br", "cr"):
            run_elem.remove(child)
    if text:
        _RunContentAppender.append_to_run_from_text(run_elem, text)


def splice_runs(run_texts: List[str], target: str, replacement: str) -> Tuple[List[str], int]:
    """Splice replacement text across run boundaries while preserving offsets."""
    concat_text = "".join(run_texts)
    if not target or target not in concat_text:
        return run_texts, 0

    matches = []
    start = 0
    t_len = len(target)
    while True:
        idx = concat_text.find(target, start)
        if idx == -1:
            break
        matches.append((idx, idx + t_len))
        start = idx + t_len

    new_run_texts = []
    run_start = 0
    for text in run_texts:
        run_end = run_start + len(text)
        new_chars = []
        pos = run_start
        while pos < run_end:
            match_start = None
            for m_s, m_e in matches:
                if m_s <= pos < m_e:
                    match_start = (m_s, m_e)
                    break

            if match_start:
                m_s, m_e = match_start
                if pos == m_s:
                    new_chars.append(replacement)
                pos = min(m_e, run_end)
            else:
                next_event = run_end
                for m_s, m_e in matches:
                    if m_s > pos:
                        next_event = min(next_event, m_s)
                new_chars.append(concat_text[pos:next_event])
                pos = next_event

        new_run_texts.append("".join(new_chars))
        run_start = run_end

    return new_run_texts, len(matches)


def replace_in_paragraph(p, target: str, replacement: str) -> int:
    """Replace target text in paragraph across runs without reassigning p.text."""
    run_elems = p._p.xpath(".//w:r")
    if not run_elems:
        return 0

    runs = [Run(r, p) for r in run_elems]
    run_texts = [r.text for r in runs]
    new_run_texts, count = splice_runs(run_texts, target, replacement)
    if count == 0:
        return 0

    for r_elem, old_t, new_t in zip(run_elems, run_texts, new_run_texts):
        if old_t != new_t:
            set_run_text(r_elem, new_t)

    return count


def get_header_footer_containers(doc) -> List:
    """Collect all unique header and footer containers across document sections."""
    containers = []
    seen: Set = set()
    for s in doc.sections:
        hf_list = [
            s.header,
            s.footer,
            getattr(s, "first_page_header", None),
            getattr(s, "first_page_footer", None),
            getattr(s, "even_page_header", None),
            getattr(s, "even_page_footer", None),
        ]
        for hf in hf_list:
            if hf is not None and hasattr(hf, "_element") and hf._element not in seen:
                seen.add(hf._element)
                containers.append(hf)
    return containers


def iter_container_paragraphs(container, seen_cells: Optional[Set] = None, seen_tables: Optional[Set] = None):
    """Recursively yield paragraphs from container, table cells, and nested tables."""
    if seen_cells is None:
        seen_cells = set()
    if seen_tables is None:
        seen_tables = set()

    for p in container.paragraphs:
        yield p

    for table in container.tables:
        if table._tbl not in seen_tables:
            seen_tables.add(table._tbl)
            for row in table.rows:
                for cell in row.cells:
                    if cell._tc not in seen_cells:
                        seen_cells.add(cell._tc)
                        yield from iter_container_paragraphs(cell, seen_cells, seen_tables)


def iter_all_paragraphs(doc):
    """Recursively yield every paragraph in body, tables, headers, and footers."""
    seen_cells: Set = set()
    seen_tables: Set = set()

    yield from iter_container_paragraphs(doc, seen_cells, seen_tables)

    for hf in get_header_footer_containers(doc):
        yield from iter_container_paragraphs(hf, seen_cells, seen_tables)


def collect_all_tables(doc) -> int:
    """Count all tables across body, cells, nested tables, headers, and footers."""
    seen_tables: Set = set()
    seen_cells: Set = set()

    def _walk(container):
        for table in container.tables:
            if table._tbl not in seen_tables:
                seen_tables.add(table._tbl)
                for row in table.rows:
                    for cell in row.cells:
                        if cell._tc not in seen_cells:
                            seen_cells.add(cell._tc)
                            _walk(cell)

    _walk(doc)
    for hf in get_header_footer_containers(doc):
        _walk(hf)

    return len(seen_tables)


def format_table_md(table, table_num: str = "1") -> List[str]:
    """Format table and its nested tables into Markdown pipe tables."""
    lines = [f"\n*Table {table_num}*:\n"]
    nested_tables = []
    t_rows = []
    for r_idx, row in enumerate(table.rows, start=1):
        row_cells = []
        seen_cells_row: Set = set()
        for c_idx, cell in enumerate(row.cells, start=1):
            if cell._tc in seen_cells_row:
                continue
            seen_cells_row.add(cell._tc)
            cell_text = " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())
            row_cells.append(cell_text.replace("\n", " ").replace("|", "\\|"))
            for n_idx, nested_tbl in enumerate(cell.tables, start=1):
                nested_tables.append((f"{table_num}.{r_idx}.{c_idx}", nested_tbl))
        if row_cells:
            t_rows.append(row_cells)

    if t_rows:
        max_cols = max(len(r) for r in t_rows)
        for r in t_rows:
            if len(r) < max_cols:
                r.extend([""] * (max_cols - len(r)))
        header = t_rows[0]
        sep = ["---"] * len(header)
        lines.append("| " + " | ".join(header) + " |")
        lines.append("| " + " | ".join(sep) + " |")
        for r in t_rows[1:]:
            lines.append("| " + " | ".join(r) + " |")
        lines.append("")

    for nested_label, n_tbl in nested_tables:
        lines.extend(format_table_md(n_tbl, table_num=nested_label))

    return lines


def format_container_content(container, format_type: str = "markdown") -> List[str]:
    """Format container elements in document order."""
    lines = []
    t_idx = 1
    root = container._element.body if hasattr(container._element, "body") else container._element
    for child in root:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            p = Paragraph(child, container)
            text = p.text.strip()
            if not text:
                continue
            if format_type == "markdown":
                style_name = p.style.name.lower() if p.style else ""
                if "heading 1" in style_name:
                    lines.append(f"# {text}\n")
                elif "heading 2" in style_name:
                    lines.append(f"## {text}\n")
                elif "heading 3" in style_name:
                    lines.append(f"### {text}\n")
                elif "list" in style_name:
                    lines.append(f"- {text}")
                else:
                    lines.append(text)
            else:
                lines.append(text)
        elif tag == "tbl":
            table = Table(child, container)
            if format_type == "markdown":
                lines.extend(format_table_md(table, table_num=str(t_idx)))
            else:
                for row in table.rows:
                    seen = set()
                    row_cells = []
                    for c in row.cells:
                        if c._tc not in seen:
                            seen.add(c._tc)
                            row_cells.append(c.text.strip().replace("\n", " "))
                    if row_cells:
                        lines.append("\t".join(row_cells))
            t_idx += 1
    return lines


def cmd_read(args: argparse.Namespace):
    """Convert .docx to clean Markdown or plain text with token protection."""
    file_path = args.file
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    check_docx()
    doc = docx.Document(file_path)

    # Extract headers and footers via python-docx
    header_lines = []
    footer_lines = []
    seen_elements: Set = set()

    for s_idx, s in enumerate(doc.sections, start=1):
        hf_pairs = [("Header", s.header), ("Footer", s.footer)]
        if getattr(s, "different_first_page_header_footer", False):
            hf_pairs.extend([
                ("First Page Header", getattr(s, "first_page_header", None)),
                ("First Page Footer", getattr(s, "first_page_footer", None)),
            ])
        for hf_name, hf in hf_pairs:
            if hf is not None and hasattr(hf, "_element") and hf._element not in seen_elements:
                seen_elements.add(hf._element)
                content = format_container_content(hf, format_type=args.format)
                if content:
                    label = f"**{hf_name} (Section {s_idx})**:" if len(doc.sections) > 1 else f"**{hf_name}**:"
                    block = [label] + content
                    if "Header" in hf_name:
                        header_lines.extend(block)
                    else:
                        footer_lines.extend(block)

    body_text = ""
    pandoc_bin = shutil.which("pandoc")
    if pandoc_bin and args.format == "markdown":
        try:
            cmd = [pandoc_bin, "-f", "docx", "-t", "gfm", "--wrap=none", file_path]
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=True)
            body_text = res.stdout.strip()
        except subprocess.SubprocessError:
            body_text = ""

    if not body_text:
        body_lines = format_container_content(doc, format_type=args.format)
        body_text = "\n".join(body_lines)

    parts = []
    if header_lines:
        parts.append("\n".join(header_lines))
    if body_text:
        parts.append(body_text)
    if footer_lines:
        parts.append("\n".join(footer_lines))

    full_output = "\n\n".join(parts)

    # Safe default limit of 200 lines to guard context window
    limit = args.head if args.head is not None else (None if args.all else 200)
    lines = full_output.splitlines()

    if limit is not None and len(lines) > limit:
        truncated = lines[:limit]
        notice = f"\n\n[Output truncated at {limit} lines. Use --all for full document or --head N to adjust.]"
        full_output = "\n".join(truncated) + notice

    print(full_output)


def count_footnotes(file_path: str) -> int:
    """Count real user footnotes in word/footnotes.xml (excluding Word separators)."""
    W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            if "word/footnotes.xml" not in zf.namelist():
                return 0
            root = ET.fromstring(zf.read("word/footnotes.xml"))
            count = 0
            for fn in root.findall(f"{{{W_NS}}}footnote"):
                fn_type = fn.get(f"{{{W_NS}}}type", "")
                fn_id = fn.get(f"{{{W_NS}}}id", "")
                if fn_type in ("separator", "continuationSeparator"):
                    continue
                try:
                    if int(fn_id) <= 0:
                        continue
                except ValueError:
                    pass
                count += 1
            return count
    except (zipfile.BadZipFile, ET.ParseError, OSError):
        return 0


def apply_clean_polish(file_path: str):
    """Apply clean neutral borders, soft gray table headers, pagination guards, and margins."""
    if not HAS_DOCX:
        return
    doc = docx.Document(file_path)

    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(2.5)
        sec.right_margin = Cm(2.5)

    for tbl in doc.tables:
        tbl_pr = tbl._tbl.tblPr
        if tbl_pr is None:
            tbl_pr = OxmlElement("w:tblPr")
            tbl._tbl.insert(0, tbl_pr)
        for old in list(tbl_pr.findall(qn("w:tblBorders"))):
            tbl_pr.remove(old)
        for old_w in list(tbl_pr.findall(qn("w:tblW"))):
            tbl_pr.remove(old_w)
        tbl_pr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="5000" w:type="pct"/>'))
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '  <w:top w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
            '  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="8C8C8C"/>'
            '  <w:left w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
            '  <w:right w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
            '  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="D9D9D9"/>'
            '  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="D9D9D9"/>'
            '</w:tblBorders>'
        )
        tbl_pr.append(borders)

        for old_mar in list(tbl_pr.findall(qn("w:tblCellMar"))):
            tbl_pr.remove(old_mar)
        cell_mar = parse_xml(
            f'<w:tblCellMar {nsdecls("w")}>'
            '  <w:top w:w="80" w:type="dxa"/>'
            '  <w:bottom w:w="80" w:type="dxa"/>'
            '  <w:left w:w="120" w:type="dxa"/>'
            '  <w:right w:w="120" w:type="dxa"/>'
            '</w:tblCellMar>'
        )
        tbl_pr.append(cell_mar)

        for r_idx, row in enumerate(tbl.rows):
            tr_pr = row._tr.get_or_add_trPr()
            if tr_pr.find(qn("w:cantSplit")) is None:
                tr_pr.append(OxmlElement("w:cantSplit"))
            if r_idx == 0:
                if tr_pr.find(qn("w:tblHeader")) is None:
                    tr_pr.append(OxmlElement("w:tblHeader"))
                seen_tc = set()
                for cell in row.cells:
                    if cell._tc in seen_tc:
                        continue
                    seen_tc.add(cell._tc)
                    tc_pr = cell._tc.get_or_add_tcPr()
                    for old_shd in list(tc_pr.findall(qn("w:shd"))):
                        tc_pr.remove(old_shd)
                    tc_pr.append(
                        parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F2F2F2"/>')
                    )
                    for p in cell.paragraphs:
                        for run in p.runs:
                            run.bold = True
                            run.font.color.rgb = RGBColor(0x11, 0x11, 0x11)

    doc.save(file_path)


def cmd_create(args: argparse.Namespace):
    """Compile Markdown or text into a .docx document."""
    file_path = args.file
    pandoc_bin = shutil.which("pandoc")

    if args.reference_doc and not os.path.exists(args.reference_doc):
        print(f"Error: File not found: {args.reference_doc}", file=sys.stderr)
        sys.exit(1)

    effective_ref = args.reference_doc
    using_default_ref = False
    if not effective_ref and os.path.exists(DEFAULT_REFERENCE_DOC):
        effective_ref = DEFAULT_REFERENCE_DOC
        using_default_ref = True

    md_content = ""
    if args.markdown:
        if os.path.exists(args.markdown):
            with open(args.markdown, "r", encoding="utf-8") as f:
                md_content = f.read()
        else:
            md_content = args.markdown

    if pandoc_bin and md_content:
        # Use markdown+raw_html to preserve raw HTML tables with merged cells
        cmd = [pandoc_bin, "-f", "markdown+raw_html", "-t", "docx", "-o", file_path]
        if args.title:
            cmd.extend(["--metadata", f"title={args.title}"])
        if effective_ref:
            cmd.extend(["--reference-doc", effective_ref])

        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        res = subprocess.run(cmd, input=md_content, capture_output=True, text=True, encoding="utf-8")
        if res.returncode == 0:
            if using_default_ref and not getattr(args, "no_polish", False):
                apply_clean_polish(file_path)
            print(f"Success: Document created with Pandoc at {file_path}")
            return
        else:
            print(f"Notice: Pandoc failed, falling back to python-docx: {res.stderr}", file=sys.stderr)

    check_docx()
    doc = docx.Document(effective_ref) if effective_ref and os.path.exists(effective_ref) else docx.Document()
    if effective_ref:
        # Clear any placeholder paragraphs from reference doc
        for p in list(doc.paragraphs):
            p._element.getparent().remove(p._element)

    if args.title:
        doc.add_heading(args.title, level=0)

    if md_content:
        for line in md_content.splitlines():
            s_line = line.strip()
            if s_line.startswith("# "):
                doc.add_heading(s_line[2:], level=1)
            elif s_line.startswith("## "):
                doc.add_heading(s_line[3:], level=2)
            elif s_line.startswith("### "):
                doc.add_heading(s_line[4:], level=3)
            elif s_line.startswith("- ") or s_line.startswith("* "):
                doc.add_paragraph(s_line[2:], style="List Bullet")
            elif s_line.startswith("1. "):
                doc.add_paragraph(s_line[3:], style="List Number")
            elif s_line:
                doc.add_paragraph(s_line)

    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    doc.save(file_path)
    if using_default_ref and not getattr(args, "no_polish", False):
        apply_clean_polish(file_path)
    print(f"Success: Document created with python-docx at {file_path}")


def cmd_info(args: argparse.Namespace):
    """Inspect document structure, count paragraphs, tables, sections, headers, and footers."""
    file_path = args.file
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    check_docx()
    file_size_kb = os.path.getsize(file_path) / 1024.0
    doc = docx.Document(file_path)

    all_paragraphs = list(iter_all_paragraphs(doc))
    p_count = len(all_paragraphs)
    t_count = collect_all_tables(doc)
    s_count = len(doc.sections)
    h_count = sum(1 for s in doc.sections if s.header and any(p.text.strip() for p in s.header.paragraphs))
    f_count = sum(1 for s in doc.sections if s.footer and any(p.text.strip() for p in s.footer.paragraphs))
    words = sum(len(p.text.split()) for p in all_paragraphs)

    fn_count = count_footnotes(file_path)
    props = doc.core_properties
    meta = {
        "title": props.title or "",
        "author": props.author or "",
        "created": str(props.created) if props.created else "",
        "modified": str(props.modified) if props.modified else "",
        "paragraphs": p_count,
        "tables": t_count,
        "sections": s_count,
        "headers": h_count,
        "footers": f_count,
        "footnotes": fn_count,
        "estimated_words": words,
        "size_kb": round(file_size_kb, 2)
    }

    if args.json:
        print(json.dumps(meta, indent=2, ensure_ascii=False))
    else:
        print(f"File: {file_path}")
        print(f"Size: {file_size_kb:.2f} KB | Sections: {s_count} | Headers: {h_count} | Footers: {f_count} | Footnotes: {fn_count}")
        print(f"Paragraphs: {p_count} | Tables: {t_count} | Estimated Words: {words}")
        if meta["title"]:
            print(f"Title: {meta['title']}")
        if meta["author"]:
            print(f"Author: {meta['author']}")


def cmd_replace(args: argparse.Namespace):
    """Safely replace text across paragraphs and runs while preserving styles."""
    file_path = args.file
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    check_docx()
    target = args.target
    replacement = args.replacement
    output_path = args.output or file_path

    doc = docx.Document(file_path)
    total_count = 0

    for p in iter_all_paragraphs(doc):
        total_count += replace_in_paragraph(p, target, replacement)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    doc.save(output_path)
    print(f"Replaced {total_count} occurrence(s) of '{target}' with '{replacement}'.")
    print(f"Saved to: {output_path}")


def _docx_to_pdf(docx_path: str, pdf_path: str) -> str:
    """Convert .docx to .pdf via native Word COM on Windows or LibreOffice soffice."""
    abs_docx = os.path.abspath(docx_path)
    abs_pdf = os.path.abspath(pdf_path)

    # Prefer Microsoft Word COM on Windows for exact Word rendering
    try:
        import win32com.client  # type: ignore

        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc_com = None
        try:
            doc_com = word.Documents.Open(abs_docx, ReadOnly=True)
            doc_com.SaveAs2(abs_pdf, FileFormat=17)  # 17 = wdFormatPDF
            return "word_com"
        finally:
            if doc_com is not None:
                doc_com.Close(False)
            word.Quit()
    except Exception:
        pass

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        out_dir = os.path.dirname(abs_pdf)
        res = subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", out_dir, abs_docx],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            expected = os.path.join(out_dir, os.path.splitext(os.path.basename(abs_docx))[0] + ".pdf")
            if os.path.exists(expected) and os.path.abspath(expected) != abs_pdf:
                shutil.move(expected, abs_pdf)
            if os.path.exists(abs_pdf):
                return "libreoffice"

    raise RuntimeError("No .docx->.pdf renderer available (requires Microsoft Word COM or LibreOffice soffice).")


def cmd_render(args: argparse.Namespace):
    """Render .docx pages to PNG images for visual (vision) verification."""
    file_path = args.file
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    out_dir = args.out_dir or os.path.join(tempfile.gettempdir(), "word_tool_preview")
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(file_path))[0]
    pdf_path = os.path.join(out_dir, f"{stem}.pdf")

    try:
        backend = _docx_to_pdf(file_path, pdf_path)
    except Exception as exc:
        print(f"Error rendering PDF: {exc}", file=sys.stderr)
        sys.exit(1)

    png_paths: List[str] = []
    total_pages = 0
    try:
        import pymupdf  # type: ignore

        pdf_doc = pymupdf.open(pdf_path)
        total_pages = len(pdf_doc)
        limit = min(total_pages, args.max_pages) if args.max_pages else total_pages
        zoom = args.dpi / 72.0
        mat = pymupdf.Matrix(zoom, zoom)
        for i in range(limit):
            pix = pdf_doc[i].get_pixmap(matrix=mat, alpha=False)
            out_png = os.path.join(out_dir, f"{stem}_page_{i + 1:02d}.png")
            pix.save(out_png)
            png_paths.append(out_png)
        pdf_doc.close()
    except ImportError:
        pdftoppm = shutil.which("pdftoppm")
        if not pdftoppm:
            print("Error: Neither pymupdf nor pdftoppm is available to rasterize PDF pages.", file=sys.stderr)
            sys.exit(1)
        prefix = os.path.join(out_dir, f"{stem}_page")
        cmd = [pdftoppm, "-png", "-r", str(args.dpi)]
        if args.max_pages:
            cmd.extend(["-l", str(args.max_pages)])
        cmd.extend([pdf_path, prefix])
        subprocess.run(cmd, check=True)
        png_paths = sorted(
            os.path.join(out_dir, fn)
            for fn in os.listdir(out_dir)
            if fn.startswith(f"{stem}_page") and fn.endswith(".png")
        )
        total_pages = len(png_paths)

    if not args.keep_pdf and os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass

    payload = {
        "file": os.path.abspath(file_path),
        "backend": backend,
        "total_pages": total_pages,
        "rendered_pages": len(png_paths),
        "png_paths": png_paths,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"Rendered {len(png_paths)}/{total_pages} page(s) via {backend}:")
        for p in png_paths:
            print(f"  {p}")


def main():
    parser = argparse.ArgumentParser(
        description="word_tool: Token-efficient Word (.docx) CLI for AI agents."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Read
    p_read = subparsers.add_parser("read", help="Read .docx as clean Markdown.")
    p_read.add_argument("file", help="Path to .docx file")
    p_read.add_argument("--format", choices=["markdown", "text"], default="markdown", help="Output format")
    p_read.add_argument("--head", type=int, help="Limit output to first N lines")
    p_read.add_argument("--all", action="store_true", help="Output full document without line limit (disables safe default limit)")

    # Create
    p_create = subparsers.add_parser("create", help="Create a .docx document.")
    p_create.add_argument("file", help="Destination path for .docx")
    p_create.add_argument("--markdown", help="Markdown string or path to .md file")
    p_create.add_argument("--title", help="Optional title banner")
    p_create.add_argument("--reference-doc", help="Path to reference docx for styles (defaults to neutral black/gray template)")
    p_create.add_argument("--no-polish", action="store_true", help="Skip default table/margin post-processing")

    # Info
    p_info = subparsers.add_parser("info", help="Inspect document structure.")
    p_info.add_argument("file", help="Path to .docx file")
    p_info.add_argument("--json", action="store_true", help="Output as JSON")

    # Replace
    p_rep = subparsers.add_parser("replace", help="Replace text in document.")
    p_rep.add_argument("file", help="Path to .docx file")
    p_rep.add_argument("--target", required=True, help="Text to find")
    p_rep.add_argument("--replacement", required=True, help="Text to replace with")
    p_rep.add_argument("--output", help="Output path (defaults to in-place overwrite)")

    # Render (for vision check)
    p_ren = subparsers.add_parser("render", help="Render .docx pages to PNG images for vision verification.")
    p_ren.add_argument("file", help="Path to .docx file")
    p_ren.add_argument("--out-dir", help="Directory for rendered PNGs (defaults to temp dir)")
    p_ren.add_argument("--dpi", type=int, default=150, help="Rasterization DPI (default: 150)")
    p_ren.add_argument("--max-pages", type=int, default=6, help="Max pages to render (default: 6; 0 for all)")
    p_ren.add_argument("--keep-pdf", action="store_true", help="Keep intermediate PDF file")
    p_ren.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    if args.command == "read":
        cmd_read(args)
    elif args.command == "create":
        cmd_create(args)
    elif args.command == "info":
        cmd_info(args)
    elif args.command == "replace":
        cmd_replace(args)
    elif args.command == "render":
        cmd_render(args)


if __name__ == "__main__":
    main()

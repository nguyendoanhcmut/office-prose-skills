---
name: office-pdf
description: "Inspect, read, render, split, merge, watermark, compile PDFs via pdf_tool.py/Typst (đọc/tách/ghép PDF)."
---

# Office PDF

Inspect, extract, manipulate, visually verify, and generate PDF files locally with [`scripts/pdf_tool.py`](scripts/pdf_tool.py) (`pymupdf`, `pymupdf4llm`, and `typst`). For scanned PDFs with no text layer, use [`ocr-vision-v2`](../ocr-vision-v2/SKILL.md).

## 1. Guiding Principles: Token Guard & Render-Look-Fix

1. **Guard context tokens when reading**: Run `info` first to inspect page count, metadata, and whether page 1 has extractable text, then run `read` with `--pages` or `--head`.
2. **Prefer `--input <source.typ>` over `--code`**: Write Typst markup to a UTF-8 `.typ` file first so PowerShell 5 never strips double quotes.
3. **Verify generated PDFs visually (`render` -> `read_file`)**: Whenever you create or modify a PDF, run `pdf_tool.py render` on key pages and inspect the PNGs with `read_file` to verify margins, table borders, and page breaks.
4. **Human-readable output filenames**: Name user-facing `.pdf` files and output folders in natural Vietnamese or English with spaces and standard capitalization (e.g., `Báo cáo Tổng kết.pdf`, `Quarterly Invoice.pdf`); never use underscores (`_`) in deliverable filenames or folders, reserving ASCII `snake_case` strictly for internal scripts and build directories.

## 2. CLI Cheat Sheet (`pdf_tool.py`)

Let `<tool>` be `"~/.gemini/config/skills/office-pdf\scripts\pdf_tool.py"`.

```text
# Inspect page count, encryption, metadata, dimensions, and page-1 text presence
python <tool> info <file.pdf> [--json] [--password <pw>]

# Extract GitHub-Flavored Markdown (tables + headings) via pymupdf4llm (1-based page specs: "1-3,7")
python <tool> read <file.pdf> [--pages <1-3,5>] [--head <n>] [--password <pw>]

# Compile Typst .typ file or inline markup into a print-ready PDF
python <tool> create --output <out.pdf> [--input <source.typ>] [--code <typst_markup>]

# Render PDF pages to page_001.png, page_002.png, ... for visual verification (--output also accepted)
python <tool> render <file.pdf> --output-dir <dir> [--pages <1-3>] [--dpi <int>=150] [--password <pw>]

# Concatenate multiple PDFs in order
python <tool> merge --output <combined.pdf> <part1.pdf> <part2.pdf>…

# Extract selected 1-based pages into a new PDF (or overwrite in place if --output omitted)
python <tool> split <source.pdf> --pages <1-5,8> [--output <extracted.pdf>] [--password <pw>]

# Rotate selected pages (or all pages) clockwise
python <tool> rotate <file.pdf> --angle 90|180|270|360 [--pages <1,3>] [--output <out.pdf>] [--password <pw>]

# Stamp centered 45-degree diagonal text watermark across selected or all pages
python <tool> watermark <file.pdf> --text <CONFIDENTIAL> [--pages <1-5>] [--fontsize <int>=48] [--output <out.pdf>] [--password <pw>]
```

## Look up the rest

- High-polish Typst executive report & invoice template → [references/typst-template.md](references/typst-template.md)

---
name: office-word
description: "Inspect, read, edit, and create Microsoft Word (.docx) documents locally via word_tool.py (văn bản Word)."
---

# Office Word

Inspect, read, edit, and generate Microsoft Word (`.docx`) documents locally with [`scripts/word_tool.py`](scripts/word_tool.py) (`python-docx` + `pandoc`).

## 1. Tool Selection & Visual Polish Rules

- **Context guard when reading**: Run `info` first to check `estimated_words` and table counts, then run `read` (truncates at 200 lines by default; pass `--all` only when the full document fits in context).
- **Generate editable `.docx` from Markdown**: Write the draft to a UTF-8 `.md` file and run `word_tool.py create`.
  - Pass `--reference-doc <styles.docx>` when a custom template exists; otherwise `word_tool.py create` automatically applies [`assets/default-reference.docx`](assets/default-reference.docx) (neutral black/charcoal Times New Roman 12pt, A4 margins, zero default Word blue) and styles tables with thin `#BFBFBF` grid borders, soft `#F2F2F2` light-gray headers, bold `#111111` header text, `tblHeader`, and `cantSplit`.
  - **No footnotes by default**: Keep citations and notes inline (`(Author, Year)` or `[1]`) with a clean `References` / `Tài liệu tham khảo` section at the end. Only emit Word footnotes (`[^1]`) when the user explicitly requests them.
  - Use raw HTML `<table>` with `colspan` and `rowspan` inside Markdown whenever merged cells are needed (`word_tool.py create` compiles with `pandoc -f markdown+raw_html`).
- **Fill placeholders in existing `.docx`**: Use `word_tool.py replace` (splices text across split `<w:r>` XML runs while preserving character formatting and inline images).
- **Print-ready non-editable reports or invoices**: Use [`office-pdf`](../office-pdf/SKILL.md) (`typst`).
- **Complex OOXML (charts, tracked changes, native Office math)**: Use `officecli` or a custom `python-docx` script.
- **Charts & Diagrams (Native Tools Only)**: Never use Python (`matplotlib`, `seaborn`, `Pillow`) to draw charts or diagrams for `.docx` reports. Build quantitative charts as native Microsoft Excel `ChartObject`s and embed them into `.docx` via Excel/Word COM (or OOXML); build flowsheets and block diagrams with native PowerPoint/Word `Shapes`, Draw.io (`.drawio`), or Excalidraw and insert them directly.
- **Human-readable output filenames**: Name user-facing `.docx` files and output folders in natural Vietnamese or English with spaces and standard capitalization (e.g., `Báo cáo TN xử lý nước thải.docx`, `Executive Summary.docx`); never use underscores (`_`) in deliverable filenames or folders, reserving ASCII `snake_case` strictly for internal scripts and build directories.

## 2. CLI Cheat Sheet (`word_tool.py`)

Let `<tool>` be `"~/.gemini/config/skills/office-word\scripts\word_tool.py"`.

```text
# Inspect metadata and recursive element counts (paragraphs, tables, sections, headers, footers, footnotes, estimated_words)
python <tool> info <file.docx> [--json]

# Extract headers, body, nested tables (*Table 1.1.1*), and footers (default 200-line guard)
python <tool> read <file.docx> [--format markdown|text] [--head <n>] [--all]

# Compile Markdown file or inline string to .docx (auto-applies neutral default-reference.docx + table polish unless --reference-doc or --no-polish is passed)
python <tool> create <output.docx> [--markdown <path_or_string>] [--title <banner_title>] [--reference-doc <styles.docx>] [--no-polish]

# Replace substring across split XML runs in body, nested tables, headers, and footers (overwrites in place if --output omitted)
python <tool> replace <file.docx> --target <find_text> --replacement <replace_text> [--output <out.docx>]

# Render .docx pages to PNG images (Word COM / LibreOffice -> PDF -> PNG) for mandatory vision check
python <tool> render <file.docx> [--out-dir <dir>] [--dpi 150] [--max-pages 6] [--json]
```

## 3. Verification (Structure + Vision Check)

After creating or modifying a `.docx` file, complete **both** checks before delivering:
1. **Structure check:** Run `info` (verify non-zero size, expected table/paragraph counts, and `Footnotes: 0` unless footnotes were requested) and `read --head 50`.
2. **Vision check:** Run `word_tool.py render <file.docx> --out-dir <preview_dir>` and inspect the rendered PNG pages (at minimum page 1, pages with tables/headings, and the last page) with `read_file`. Confirm zero unwanted Word-default blue colors, clean table borders/wrapping, intact Vietnamese diacritics, and no broken footnotes or layout overflow; fix and re-render if any visual defect appears.

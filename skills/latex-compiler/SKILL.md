---
name: latex-compiler
description: "Compile, convert, lint, diff, and author LaTeX papers, theses, Beamer slides, and resumes (pdflatex/xelatex)."
---

# LaTeX Compiler & Domain Router

Run scripts from `~/.gemini/config/skills/latex-compiler/scripts` (`<scripts>`).

## 1. Domain Routers & Specialist Guides

| Domain | Router & Specialist Guides (`references/`) |
|---|---|
| **Academic, IEEE 2-Col, Theses & Books** | [domain-academic-publishing.md](references/domain-academic-publishing.md) · [ieee-journal-twocolumn-guide.md](references/ieee-journal-twocolumn-guide.md) · [bibliography-guide.md](references/bibliography-guide.md) · [long-form-best-practices.md](references/long-form-best-practices.md) |
| **Beamer Slides & Conference Posters** | [domain-beamer-poster.md](references/domain-beamer-poster.md) · [beamer-guide.md](references/beamer-guide.md) ([part 2](references/beamer-guide-part2.md)) · [poster-design-guide.md](references/poster-design-guide.md) |
| **ATS Resumes, Academic CVs & Letters** | [domain-resume.md](references/domain-resume.md) · [resume-ats-guide.md](references/resume-ats-guide.md) |
| **STEM Cheatsheets, Exams & Labs** | [domain-stem-education.md](references/domain-stem-education.md) · [cheatsheet-guide.md](references/cheatsheet-guide.md) ([part 2](references/cheatsheet-guide-part2.md)) · [qa-test-report.md](references/qa-test-report.md) |
| **HCMUT Vietnamese Report (Bách Khoa Font & Cover)** | [hcmut-report.tex](assets/templates/hcmut/hcmut-report.tex) (`\usepackage[utf8]{inputenc}` + `\usepackage[vietnamese]{babel}` with `pdflatex`, `notebox`/`tipbox`/`warnbox`, and assets in `assets/templates/hcmut/image/logobk.png` & `bg.png`) |
| **Venue Guidelines Packs (Stage 3/7 Checks)** | [iclr-neurips-cvpr.md](assets/templates/venue-guidelines/iclr-neurips-cvpr.md) · [ieee-twocol.md](assets/templates/venue-guidelines/ieee-twocol.md) · [elsevier-journal.md](assets/templates/venue-guidelines/elsevier-journal.md) |

## 2. CLI Cheat Sheet (`<scripts>`)

```text
# Compile .tex to PDF (auto-selects xelatex for fontspec/xeCJK, lualatex for luacode, else pdflatex)
bash <scripts>/compile_latex.sh <doc.tex> [--engine pdflatex|xelatex|lualatex] [--use-latexmk] [--preview] [--preview-dir <dir>] [--auto-fix] [--pdfa] [--clean] [--verbose|--quiet]

# Cross-platform Python TeX compiler + 79-column wrapped-log analyzer (Windows PowerShell & POSIX safe)
python <scripts>/compile_latex.py <doc.tex> [--engine auto|pdflatex|xelatex|lualatex] [--passes <N>] [--clean] [--preview] [--preview-dir <dir>] [--dpi 150] [--json] [--self-test]

# Convert between Markdown, LaTeX, DOCX, HTML via Pandoc
bash <scripts>/convert_document.sh <input> <output> [--template <tpl.tex>] [--standalone] [--toc] [--bibliography <refs.bib>] [--csl <style.csl>]

# Diff two .tex files or a Git revision (max 2 positional .tex paths; use --output for target)
bash <scripts>/latex_diff.sh <old.tex> [<new.tex>] [--git <rev1>] [--git2 <rev2>] [--output <diff.tex>] [--compile] [--type UNDERLINE|CTRADITIONAL|CFONT|FONTSTRIKE|INVISIBLE|BOLD] [--flatten] [--engine <eng>]

# Lint .tex source with chktex + structural checks
bash <scripts>/latex_lint.sh <doc.tex> [--strict] [--json] [--fix-suggestions]

# Fetch verified BibTeX from DOIs or arXiv IDs (all positional args are IDs; --output is required)
bash <scripts>/fetch_bibtex.sh <doi_or_arxiv>… --output <references.bib>

# Extract and verify citations against .bib (replaces legacy latex_check_citations.sh)
bash <scripts>/latex_citation_extract.sh <doc.tex> [--bib <references.bib>] [--check] [--format text|json]

# Validate .tex manuscripts/fragments, .fls containment, PDF fill, anonymity/Type 3/author leaks, .aux drift, redlines, arXiv .fls bundling, and 2x2 PDF visual grids
python <scripts>/validate_latex.py <doc.tex> [--fragment-only] [--preamble <preamble.tex>] [--check-fls <doc.fls> --workspace <dir>] [--check-pdf-fill <doc.pdf> --min-fill 0.70] [--check-submission-review --pdf <doc.pdf>] [--check-redlines] [--check-aux <doc.aux> --baseline-aux <base.aux>] [--check-arxiv-fls <doc.fls> [--bundle-arxiv <out.zip>]] [--render-grid <doc.pdf> [--grid-out-dir <dir>] [--grid-dpi 150]] [--json] [--self-test]
```

### Secondary Scripts Index (`<scripts>/`)
- **Quality & setup**: `latex_analyze.sh`, `latex_wordcount.sh`, `latex_package_check.sh`, `latex_citation_extract.sh`, `validate_latex.py`, `latex_submission_guard.py`, `latex_arxiv_bundler.py`, `install_deps.sh`
- **Tables, charts & diagrams**: `csv_to_latex.py`, `generate_chart.py`, `graphviz_to_pdf.sh`, `mermaid_to_image.sh`, `plantuml_to_pdf.sh`
- **PDF & forms** (`--output` required, `pdf_optimize.sh` uses `qpdf` without `--quality`): `pdf_to_images.sh`, `pdf_merge.sh`, `pdf_extract_pages.sh`, `pdf_optimize.sh`, `pdf_encrypt.sh`, `pdf_check_form.py`, `pdf_extract_fields.py`, `pdf_fill_form.py`, `pdf_fill_annotations.py`, `pdf_validate_boxes.py`, `mail_merge.py`

## 3. Look up the rest

- When debugging compile errors or looking up script CLI flags -> [references/debugging-guide.md](references/debugging-guide.md) ([part 2](references/debugging-guide-part2.md)), [references/script-tools.md](references/script-tools.md)
- When running Pandoc conversion, PDF operations/conversion, or interactive PDF forms -> [references/format-conversion.md](references/format-conversion.md), [references/pdf-operations.md](references/pdf-operations.md), [references/pdf-conversion.md](references/pdf-conversion.md), [references/interactive-features.md](references/interactive-features.md)
- When configuring fonts, PDF/UA accessibility, or Git collaboration workflows -> [references/font-guide.md](references/font-guide.md), [references/accessibility-guide.md](references/accessibility-guide.md) ([part 2](references/accessibility-guide-part2.md)), [references/collaboration-guide.md](references/collaboration-guide.md)
- When running Stage 6/7 academic paper polish, visual preview checks, or pre-submission audits -> inspect `./preview/*.png` with `view_file`, run [`prose`](~/.gemini/config/skills/prose/SKILL.md) (`prose_verify.py lint --academic`), and run [`paper-storyboard`](~/.gemini/config/skills/paper-storyboard/SKILL.md) (`prose_outline_audit.py --check-pre-submission`)

# LaTeX Academic Publishing Skill

Author publication-grade academic papers, IEEE journal manuscripts, theses, dissertations, books, and technical reports in LaTeX.

> **Important Directory Note**: Templates (`assets/templates/*.tex`), examples (`examples/ieee-twocolumn-sample.tex`), and reference guides (`references/*.md`) reside in `~/.gemini/config/skills/latex-compiler/`. Executable compilation and bibliography scripts reside in [`~/.gemini/config/skills/latex-compiler/scripts/`](~/.gemini/config/skills/latex-compiler/SKILL.md).

## Workflows

### 1. IEEE Journal & Transactions Workflow
1. Read [references/ieee-journal-twocolumn-guide.md](~/.gemini/config/skills/latex-compiler/references/ieee-journal-twocolumn-guide.md) before drafting.
2. Copy [`examples/ieee-twocolumn-sample.tex`](~/.gemini/config/skills/latex-compiler/examples/ieee-twocolumn-sample.tex) as the baseline (`\documentclass[journal,10pt]{IEEEtran}`).
3. Follow IEEE standards:
   - Abstract and `IEEEkeywords` block.
   - Single-column figures (`figure`) vs double-column figures (`figure*`).
   - Single-column tables vs span-column tables (`table*`).
   - Numeric citation format with BibTeX (`\bibliographystyle{IEEEtran}`).
   - Visual checks against [`examples/ieee-twocolumn.png`](~/.gemini/config/skills/latex-compiler/examples/ieee-twocolumn.png).

### 2. Long-Form Document Workflow (Theses, Dissertations, Books)
1. Read [references/long-form-best-practices.md](~/.gemini/config/skills/latex-compiler/references/long-form-best-practices.md) for chapter structure, front matter/main matter pagination, and typography.
2. Select template from `~/.gemini/config/skills/latex-compiler/assets/templates/`:
   - `thesis.tex` (Thesis/dissertation, `book` class: title page, declaration, abstract, TOC, list of figures/tables, chapters, appendices).
   - `book.tex` (Full book, `book` class: half-title, copyright, preface, parts, chapters, bibliography, index).
   - `report.tex` (Technical report with TOC, executive summary, tables, TikZ process charts).
3. Long-form & academic prose rules:
   - Open every paragraph with a standalone topic sentence (max 6 sentences, preferring prose over bullet lists), unpack 3+ stacked nouns ([`ste-writing`](~/.gemini/config/skills/ste-writing/SKILL.md)), and enforce 1:1 symbol-to-prose parity and explicit statistical aggregation axes ([`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md)).
   - Preserve 4-tier scientific modal hedging (`T1` strong `show/establish`, `T2` medium `suggest/indicate`, `T3` tentative `may reflect`, `T4` no-evidence gap, per [`prose/references/academic-stage6.md`](../../prose/references/academic-stage6.md)) in Results and Discussion without forcing STE `may -> can` onto hedged claims, and use scoped prior-work gap statements ([`prose`](~/.gemini/config/skills/prose/SKILL.md) Stage 6).
   - Use global list compaction (`enumitem`).
   - Escape `<` and `>` in text mode (`$<$`, `$>$`, `\textless`, `\textgreater`).
   - Size images between `0.75\textwidth` and `0.85\textwidth`, embedding cropped vector PDFs (`export_drawio.py --also-pdf` via [`drawio-reconstruction`](~/.gemini/config/skills/drawio-reconstruction/SKILL.md)) with TrueType fonts (`pdf.fonttype = 42` via [`scientific-figure-making`](~/.gemini/config/skills/scientific-figure-making/SKILL.md)).
   - Limit arbitrary `\newpage` calls to avoid awkward whitespace.

### 3. Bibliography & Citations Workflow
1. Read [references/bibliography-guide.md](~/.gemini/config/skills/latex-compiler/references/bibliography-guide.md) for BibTeX and biblatex setups.
2. Fetch verified BibTeX entries by DOI or arXiv ID (note: `--output` flag is required):
   ```bash
   bash "~/.gemini/config/skills/latex-compiler/scripts/fetch_bibtex.sh" "10.1109/5.771073" "2303.08774" --output references.bib
   ```
3. Audit citation consistency against `.bib`:
   ```bash
   bash "~/.gemini/config/skills/latex-compiler/scripts/latex_citation_extract.sh" manuscript.tex --bib references.bib --check
   ```

## Compilation & Verification Commands (`latex-compiler/scripts/`)

```bash
# Multi-pass compile with bibliography + PNG page previews
bash "~/.gemini/config/skills/latex-compiler/scripts/compile_latex.sh" manuscript.tex --use-latexmk --preview --preview-dir ./preview

# Lint, count words, and inspect ./preview/*.png with view_file for zero box/column overflow
bash "~/.gemini/config/skills/latex-compiler/scripts/latex_lint.sh" manuscript.tex
bash "~/.gemini/config/skills/latex-compiler/scripts/latex_wordcount.sh" manuscript.tex --by-section

# Stage 6 academic slop lint & Stage 7 pre-submission gate (paper-storyboard / prose)
python "~/.gemini/config/skills/prose/scripts/prose_verify.py" lint --academic manuscript.tex
python "~/.gemini/config/skills/paper-storyboard/scripts/prose_outline_audit.py" --check-pre-submission manuscript.tex --storyboard storyboard.json --out pre_submission_report.json
```

## Templates Reference

| Template | Class | Best For | Key Features |
|---|---|---|---|
| **`academic-paper.tex`** | `article` | Conference/journal research papers | Standard 1-col or 2-col, abstract, bib |
| **`examples/ieee-twocolumn-sample.tex`** | `IEEEtran` | IEEE Transactions & journals | Exact IEEE 2-column layout & typography |
| **`thesis.tex`** | `book` | Master's / PhD dissertations | Formal front matter, roman/arabic paging |
| **`book.tex`** | `book` | Monograph, technical book | Chapter epigraphs, parts, index |
| **`report.tex`** | `article` | Research & technical reports | Corporate/academic layout, data tables |
| **`conditional-document.tex`** | `article` | CI/CD configurable documents | etoolbox toggles for draft/confidential |
| **`letter.tex`** | `article` | Formal business letters | Branded letterhead, address block |
| **`invoice.tex`** | `article` | Invoices & statements | Line items table, calculation blocks |

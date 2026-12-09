# LaTeX STEM & Education Skill

Create cheatsheets, reference cards, formula sheets, university exams, homework assignments, lab reports, and lecture notes in LaTeX.

> **Important Directory Note**: Templates (`assets/templates/*.tex`) and reference guides (`references/*.md`) reside in `~/.gemini/config/skills/latex-compiler/`. Executable compilation and preview scripts reside in [`~/.gemini/config/skills/latex-compiler/scripts/`](~/.gemini/config/skills/latex-compiler/SKILL.md).

## Workflows

### 1. Cheat Sheet & Formula Card Workflow
1. Read [references/cheatsheet-guide.md](~/.gemini/config/skills/latex-compiler/references/cheatsheet-guide.md) for template selection, typography rules, content budgets, and dense multi-column layout techniques.
2. Select template from `~/.gemini/config/skills/latex-compiler/assets/templates/`:
   - `cheatsheet.tex` (General reference card, landscape A4, 3-column `multicols`, `tcolorbox` section boxes, supports front/back printing).
   - `cheatsheet-exam.tex` (Exam formula sheet, portrait A4, 6pt base font, 2-column, maximum density, black-and-white printer-safe).
   - `cheatsheet-code.tex` (Programming syntax card, landscape A4, 4-column, `minted` code highlighting).
3. Populate equations, theorems, and shorthand definitions into compact boxes, keeping 1:1 symbol-to-prose parity, explicit aggregation axes $(m, H, W)$ vs independent sample count $m$, 100% of items in closed enumerated lists ([`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md)), and one operational axis per bullet with articles and scope qualifiers intact ([`ste-writing`](~/.gemini/config/skills/ste-writing/SKILL.md)).
4. Compile and inspect `./preview/*.png` with `view_file` to verify zero column or box overflow (`--output` flag is required on `pdf_to_images.sh`):
   ```bash
   bash "~/.gemini/config/skills/latex-compiler/scripts/compile_latex.sh" cheatsheet.tex --preview --preview-dir ./preview
   ```

### 2. Homework & Exam Workflow
1. For homework assignments:
   - Copy `~/.gemini/config/skills/latex-compiler/assets/templates/homework.tex`.
   - Configure course name, student ID, and assignment number.
   - Use `\showsolutionstrue` or `\showsolutionsfalse` to toggle answer keys.
   - Insert code snippets using the built-in `listings` environments (Python, Java, C++, Matlab).
2. For exams and quizzes:
   - Copy `~/.gemini/config/skills/latex-compiler/assets/templates/exam.tex`.
   - Set up point tables and question blocks (multiple choice, fill-in-the-blank, essay).
   - Toggle answer keys using `\printanswers`.

### 3. Lab Reports & Lecture Notes Workflow
1. For lab reports:
   - Copy `~/.gemini/config/skills/latex-compiler/assets/templates/lab-report.tex`.
   - Use `siunitx` for measurements with uncertainties (`\SI{9.81}{\meter\per\second\squared}`).
   - Include data tables via `booktabs` and plot graphs with `pgfplots`.
2. For lecture notes:
   - Copy `~/.gemini/config/skills/latex-compiler/assets/templates/lecture-notes.tex`.
   - Uses Palatino typography with color-coded `tcolorbox` theorem environments (blue theorems, green definitions, orange examples).

## Templates Reference

| Template | Class | Best For | Key Features |
|---|---|---|---|
| **`cheatsheet.tex`** | `extarticle` | Reference cards, summaries | Landscape A4, 3-column, tcolorbox boxes |
| **`cheatsheet-exam.tex`** | `extarticle` | Exam formula sheets | Portrait A4, 6pt font, 2-column, ultra-dense |
| **`cheatsheet-code.tex`** | `extarticle` | Code syntax sheets | Landscape A4, 4-column, minted highlighting |
| **`homework.tex`** | `article` | Problem sets & submissions | Toggleable solutions, listings code syntax |
| **`exam.tex`** | `exam` | Tests, quizzes, midterm exams | Grading tables, point values, answer key toggle |
| **`lab-report.tex`** | `article` | Experimental lab reports | siunitx uncertainties, pgfplots, error analysis |
| **`lecture-notes.tex`** | `scrartcl` | High-quality course notes | Palatino font, colored theorem boxes, TikZ |

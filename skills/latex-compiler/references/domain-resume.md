# LaTeX Resume & CV Skill

Create professional, ATS-compatible resumes, academic CVs, and cover letters using LaTeX.

> **Important Directory Note**: Templates (`assets/templates/*.tex`) and ATS guidelines (`references/resume-ats-guide.md`) reside in `~/.gemini/config/skills/latex-compiler/`. Executable compilation and preview scripts reside in [`~/.gemini/config/skills/latex-compiler/scripts/`](~/.gemini/config/skills/latex-compiler/SKILL.md).

## Workflow

1. **Select template** from `~/.gemini/config/skills/latex-compiler/assets/templates/` based on experience level, industry, and ATS requirements:
   - `resume-classic-ats.tex` (ATS Score 10/10): Finance, law, government, maximum parse safety. Zero graphics, plain text only.
   - `resume-modern-professional.tex` (ATS Score 9/10): Tech, corporate, general professional. Subtle color accents, clean design.
   - `resume-executive.tex` (ATS Score 9/10): VP, Director, C-suite (5-15+ years). Two-page, executive summary, board roles.
   - `resume-technical.tex` (ATS Score 9/10): Software, data, engineering roles. Skills-first hybrid, tech stack emphasis.
   - `resume-entry-level.tex` (ATS Score 9/10): New graduates, career starters. Education-first, one page, coursework.
   - `academic-cv.tex`: Multi-page academic CV with publications, grants, teaching, advising, awards, ORCID.
   - `cover-letter.tex`: Professional cover letter with sender/recipient blocks.
2. **Review ATS rules** before customizing:
   - Read [references/resume-ats-guide.md](~/.gemini/config/skills/latex-compiler/references/resume-ats-guide.md) for full ATS parsing rules and validation checklists.
   - Use a single-column layout without tables or graphics for layout.
   - Use standard section headings (`Education`, `Experience`, `Skills`, `Projects`).
   - Place contact info in body text, not inside headers/footers.
3. **Copy template and customize**:
   - Fill in user experience, skills, education, and quantified achievements.
   - Escape `%`, `$`, `&`, `#`, `_`, and use `$<$`, `$>$` for angle brackets in text mode.
4. **Compile and visually verify page count & margins**:
   ```bash
   bash "~/.gemini/config/skills/latex-compiler/scripts/compile_latex.sh" resume.tex --preview --preview-dir ./preview
   # Or convert an existing PDF to PNGs (--output flag is required):
   bash "~/.gemini/config/skills/latex-compiler/scripts/pdf_to_images.sh" resume.pdf --output ./preview --dpi 150
   ```
   Inspect the generated PNG in `./preview/` with `view_file` to confirm there is no unwanted page overflow.

## Templates Reference

| Template | Best For | Key Feature | ATS Score |
|---|---|---|---|
| **`resume-classic-ats.tex`** | Finance, law, government, any ATS portal | Zero graphics, plain text only, maximum parse safety | 10/10 |
| **`resume-modern-professional.tex`** | Tech, corporate, general professional | Subtle color accents, clean design, good ATS + human appeal | 9/10 |
| **`resume-executive.tex`** | VP, Director, C-suite (5-15+ years) | Two-page, executive summary, board roles, P&L focus | 9/10 |
| **`resume-technical.tex`** | Software, data, engineering roles | Skills-first hybrid, projects section, tech stack emphasis | 9/10 |
| **`resume-entry-level.tex`** | New graduates, career starters | Education-first, one page, coursework, activities | 9/10 |
| **`academic-cv.tex`** | Researchers, professors, PhD candidates | Multi-page, publications, grants, advising, ORCID | Academic |
| **`cover-letter.tex`** | Job applications, formal cover letters | Standard letterhead, recipient block, matching styling | - |

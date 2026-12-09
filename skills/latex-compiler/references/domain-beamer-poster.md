# LaTeX Beamer & Conference Poster Skill

Create academic slide presentations and conference posters using LaTeX Beamer and `tikzposter`.

> **Important Directory Note**: Templates (`assets/templates/*.tex`) and reference guides (`references/*.md`) reside in `~/.gemini/config/skills/latex-compiler/`. Executable compilation and preview scripts reside in [`~/.gemini/config/skills/latex-compiler/scripts/`](~/.gemini/config/skills/latex-compiler/SKILL.md).

## Workflows

### 1. Beamer Presentation Workflow
1. Read [references/beamer-guide.md](~/.gemini/config/skills/latex-compiler/references/beamer-guide.md) for theme selection, slide structure, typography, and animation overlays (`\pause`, `\only`, `\uncover`).
2. Copy template from `~/.gemini/config/skills/latex-compiler/assets/templates/presentation.tex`.
3. Structure presentation:
   - Title frame with author, affiliation, date, conference.
   - Outline / agenda frame.
   - Content frames with clear visual hierarchy, multi-column comparisons (`columns` environment), and highlight blocks (`block`, `alertblock`, `exampleblock`). Under slide or poster word caps, put each causal link or operational axis in its own bullet and keep articles (`a/an/the`), explicit relativizers (`that`/`mà`, `do`, `của`), and scope qualifiers (`only`, `periodic`, `permanently`) instead of cover words ([`ste-writing`](~/.gemini/config/skills/ste-writing/SKILL.md)). For Stage 8B 5-file oral defense packages and Q&A handbooks, pair with [`academic-slide-package`](~/.gemini/config/skills/academic-slide-package/SKILL.md) and [`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md) (`Mode 3`).
   - TikZ diagrams or math formulas where appropriate.
   - Summary / conclusion frame with key takeaways.
4. Compile, render PNG slide previews, and inspect `./preview/*.png` with `view_file` for zero text clipping, box overflow, or connector collisions:
   ```bash
   bash "~/.gemini/config/skills/latex-compiler/scripts/compile_latex.sh" presentation.tex --preview --preview-dir ./preview
   ```

### 2. Scientific Poster Sub-Workflow
1. Read [references/poster-design-guide.md](~/.gemini/config/skills/latex-compiler/references/poster-design-guide.md) for conference size presets (NeurIPS, ICML, CVPR, ICLR dimensions), layout archetypes (Traditional, BetterPoster, Visual-Heavy), color schemes, and typography standards.
2. Select template from `~/.gemini/config/skills/latex-compiler/assets/templates/`:
   - `poster.tex` (A0 portrait, standard for most scientific conferences, includes BetterPoster central billboard variant).
   - `poster-landscape.tex` (A0 landscape, 3-column 30/40/30 layout for CS/ML conferences).
3. Configure layout and color palette:
   - Set conference dimensions via `\geometry{}`.
   - Use high-contrast color palette and clear title block with QR code.
   - Organize blocks: Abstract / Key Result, Method, Results & Figures, Conclusions.
4. Compile and generate PNG preview (`pdf_to_images.sh` requires `--output`):
   ```bash
   bash "~/.gemini/config/skills/latex-compiler/scripts/compile_latex.sh" poster.tex --preview --preview-dir ./preview
   # Or render standalone PDF to PNGs:
   bash "~/.gemini/config/skills/latex-compiler/scripts/pdf_to_images.sh" poster.pdf --output ./preview --dpi 150
   ```

## Templates Reference

| Template | Type | Class | Best For |
|---|---|---|---|
| **`presentation.tex`** | Slides | `beamer` | Conference talks, lecture presentations, defense decks |
| **`poster.tex`** | Poster (Portrait) | `tikzposter` | Standard A0 portrait conference posters |
| **`poster-landscape.tex`** | Poster (Landscape) | `tikzposter` | CS/ML conference posters (NeurIPS, ICML, CVPR) |

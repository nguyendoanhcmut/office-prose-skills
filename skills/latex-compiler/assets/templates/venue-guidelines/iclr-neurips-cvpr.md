# AI/ML Conference Formatting Guidelines (ICLR / NeurIPS / CVPR)

- **Column Layout:**
  - **ICLR / NeurIPS:** Single-column (`1.0\linewidth` equals text width). Default `\begin{figure}` and `\begin{table}`.
  - **CVPR / ICCV / AAAI:** Two-column. Prefer single-column `\begin{figure}` / `\begin{table}`; use `figure*` / `table*` only for wide multi-panel figures or multi-model main result tables, and match `\end{figure*}` / `\end{table*}`.
- **Page Limits (Main Body Before References):**
  - **CVPR:** Strictly 8 main pages (excluding references and optional checklist).
  - **NeurIPS / ICLR:** Strictly 9 main pages (ICLR allows 10 for camera-ready; confirm current call-for-papers). References, checklists, and appendices follow on unlimited pages (start appendices on a clean page after references if venue template requires).
- **Double-Blind Anonymization:**
  - Use review option (e.g., `\usepackage[review]{cvpr}`, default NeurIPS submission mode without `[final]`, omit `\iclrfinalcopy`).
  - Strip author names, affiliations, emails, grant numbers, personal GitHub URLs, and identifying PDF metadata.
- **Float, Table & Typography Rules:**
  - Use `booktabs` (`\toprule`, `\midrule`, `\bottomrule`); avoid vertical rules. Wrap wide tables cleanly (`\small` / `\footnotesize` / `tabularx`) rather than letting cells spill into margins or gutters.
  - Place every figure and table before the Conclusion section (unless explicitly inside Appendix) and reference every float in body prose.
  - Embed lossless vector PDFs or 300 DPI PNGs (`pdf.fonttype=42`, zero Type 3 fonts). Avoid shrinking body text below template font size or abusing negative `\vspace` hacks.
- **Required Checklists & Citations:**
  - Include Limitations section or dedicated limitations discussion where mandated (NeurIPS/EMNLP) and official Paper Checklist when required.
  - Verify every `\cite{...}` key exists in `.bib` and contains no undefined `??` references.

# IEEE Two-Column Journal & Conference Guidelines (IEEEtran)

- **Document Class & Column Mode:**
  - Use `IEEEtran` (`\documentclass[journal]{IEEEtran}` or `[conference]{IEEEtran}`). Two-column layout throughout main body.
  - Prefer single-column `figure` and `table` (`width=0.98\linewidth`); reserve `figure*` and `table*` for full-page-width schematics or main comparative tables.
- **Page & Word Budgets:**
  - **IEEE Conference:** Usually 4–6 pages (or 6 + 1–2 paid overlength pages); verify conference CFP.
  - **IEEE Transactions / Journals:** Typically 8–12 double-column pages initial submission (up to 12–16 depending on transactions). Abstract strictly 150–250 words without equations or citations.
- **Tables & Figures:**
  - Place table captions **above** the table (`\caption{...}` before `tabular`), and figure captions **below** the figure.
  - Use `booktabs` or IEEE horizontal rules only; zero vertical grid lines. Size table fonts at `\footnotesize` or `\scriptsize` if needed; never clip into the center column gutter.
  - Use vector EPS/PDF figures or `>= 300 DPI` PNG (`>= 600 DPI` for line art), with readable sans-serif labels (`>= 7–8 pt` rendered).
- **Equations & Citations:**
  - Number displayed equations sequentially; cite as `Eq. (1)` or `(1)` per IEEE style (never `Equation (1)` at mid-sentence unless starting a sentence).
  - Use `\usepackage{cite}` or `IEEEtran` BibTeX style (`\bibliographystyle{IEEEtran}`). Never leave `[?]` or uncompiled `\cite` keys.
- **Required Front/Back Matter:**
  - Include `IEEEkeywords` (Index Terms), clear Contributions list in Section I, and Conflict of Interest / Funding / Data Availability statements if journal-mandated.

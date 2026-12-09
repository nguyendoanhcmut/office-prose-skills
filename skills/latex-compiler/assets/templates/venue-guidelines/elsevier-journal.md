# Elsevier Journal Guidelines (`elsarticle`)

- **Document Class & Submission Modes:**
  - Use `\documentclass[preprint,12pt]{elsarticle}` (or `[final,5p,times,twocolumn]` only for final print-layout estimation).
  - Check whether the target journal requires **Double-Anonymous** review (omit author names, affiliations, acknowledgments, and self-identifying repo links in initial PDF) vs. Single-Anonymous.
- **Mandatory Front-Matter Elements:**
  - Graphical Abstract (optional or mandatory by journal — ensure vector/300 DPI clarity).
  - **Highlights:** 3 to 5 bullet points, each strictly `<= 85` characters (including spaces), summarizing core findings and significance without jargon.
  - Structured or concise Abstract (`<= 250–300` words) + up to 6 `keywords` (`\sep` separated).
- **Tables, Figures & Units:**
  - Place table captions above tables; figure captions below figures. Every float must be self-contained and cited in numerical order (`Fig. 1`, `Table 1`).
  - Enforce SI units throughout, consistent significant figures, and exact `mean ± std` alignment with source logs.
  - Submit high-resolution vector PDF/EPS or 300+ DPI TIFF/PNG; verify zero label overlaps and colorblind-safe palettes.
- **Back Matter & Compliance:**
  - Include **CRediT authorship contribution statement** (for non-blind or final upload), **Declaration of competing interest**, **Data availability statement**, and complete **Limitations & Environmental/Practical Implications** in Discussion.
  - Match the journal's bibliography style (`elsarticle-num`, `elsarticle-harv`, or `elsarticle-num-names`) and verify 100% DOI accuracy.

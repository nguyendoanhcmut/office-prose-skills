# LaTeX Cheatsheet Design Reference Guide (Part 2: PDF-to-Cheatsheet Pipeline, Print & Maximum Density)

Continued from [cheatsheet-guide.md](cheatsheet-guide.md) (Workflow, Content Budget, Template Architecture, and Sections 1–7).

## 8. PDF-to-Cheatsheet Workflow

### Overview
Convert lecture notes, papers, or textbooks into condensed cheat sheets.

**PDF-to-Cheatsheet Pipeline** (when source PDFs provided):

**Phase 1: PDF Ingestion & Structure Analysis**
1. Convert PDF to processable format:
   - For text-based PDFs: Use `python3 -c "import fitz; doc=fitz.open('input.pdf'); [open(f'tmp/page_{i}.txt','w').write(page.get_text()) for i,page in enumerate(doc)]"` for fast text extraction
   - For scanned/handwritten PDFs: `bash <skill_path>/scripts/pdf_to_images.sh input.pdf ./tmp/pages` then use LLM vision
   - Auto-detect: if extracted text is <50 chars/page, treat as scanned and fall back to vision
2. Build document structure map (Pass 1 - send first 10-20 pages to LLM):
   ```
   Analyze this document and create a structured outline:
   - Chapter/section titles with page numbers
   - Content type per section (theoretical, applied, examples, exercises)
   - Importance rating (high/medium/low) based on: theorem density, boxed content, "Important" markers
   Output as structured list.
   ```
3. For 100+ page documents, use hierarchical chunking:
   - Chunk at section/subsection boundaries (not arbitrary page counts)
   - Keep chunks to 3000-6000 tokens each (leaves room for prompt + output)
   - Maintain chapter/section metadata with each chunk
   - Process high-importance sections first (from structure map)

**Phase 2: Targeted Content Extraction (Pass 2)**
4. Extract key content from each high-importance section using subject-specific prompts:
   - **Mathematics**: "Extract ALL formulas, theorems (with conditions), definitions, and proof techniques. Preserve LaTeX notation exactly."
   - **Computer Science**: "Extract algorithms with complexity, data structure operations, key theorems. Format algorithms as step-lists."
   - **Physics**: "Extract equations with units, laws with applicability conditions, constants. Note coordinate system dependencies."
   - **Chemistry**: "Extract reactions, mechanisms, equilibrium expressions, nomenclature rules, periodic trends."
   - **Biology**: "Extract processes/cycles as stage-lists, pathways, classification hierarchies, comparative tables."
   - **General**: "Extract formulas > theorems > definitions > procedures > reference tables. Skip motivational text and history."
5. For each extracted item, capture:
   - Type: FORMULA | THEOREM | DEFINITION | PROCEDURE | TABLE
   - Content (preserving all math notation)
   - Context (when to use it)
   - Prerequisites (what must be known first)

**Phase 3: Content Prioritization & Compression (Pass 3)**
6. Score and rank all extracted items:
   - Priority 1 (60-70% of lookups): Formulas with variable meanings
   - Priority 2 (15-20%): Procedure steps and algorithms
   - Priority 3 (10-15%): Constants, units, conversion factors
   - Priority 4 (5-10%): Technical definitions
   - Boost score for: items appearing in multiple sections, boxed/highlighted content, named theorems
7. Compress content using density techniques:
   - Convert verbose definitions to terse one-liners
   - Use symbols: → instead of "implies", ∀ instead of "for all", ⇔ instead of "if and only if"
   - Telegram-style writing: "The gradient is defined as..." → "Gradient:"
   - Merge overlapping content from different chapters
   - Use \tfrac instead of \frac, \textstyle in align environments
   - Stack short equations horizontally: `$E=mc^2$ \hfill $F=ma$`
8. If past papers provided: cross-reference to weight high-frequency topics (boost items that appear in 2+ exams)

**Phase 4: Layout & Assembly**
9. Space budget management:
   - Estimate: ~45-50 lines per page at 6pt, ~40-45 at 7pt (landscape with 3 columns = 3× that)
   - 2-page cheat sheet ≈ 60-80 distinct items (formulas, theorems, definitions)
   - If extracted items > budget: cut lowest-priority items, merge related items, reduce font for less-critical sections
10. Organize into logical sections matching template structure
11. Apply LaTeX density optimizations:
    - No blank lines between consecutive tcolorbox environments (causes `//` artifacts)
    - Use `@{}` in tabular to suppress inter-column padding
    - Use \smallmatrix instead of pmatrix for 2×2 matrices (saves 40% height)
    - Use \hfill to stack two formulas per line
    - Negative \vspace between sections if nearly fitting
12. Compile, verify fits within page constraints, iterate if needed
    - If overflow: use \scalebox{0.95}, \enlargethispage{1cm}, or cut lowest-priority items
    - If underflow: add worked examples or expand compressed definitions

### Step 1: Content Extraction
1. **Identify key concepts** (not everything needs to be included)
2. **Extract formulas** (highest priority for STEM subjects)
3. **Note syntax patterns** (for programming/technical topics)
4. **Capture examples** (brief, illustrative)
5. **List gotchas** (common mistakes, edge cases)

### Step 2: Categorization
```
Raw Content → Topic Groups → Sections → Items

Example:
Lecture 1-5 PDF →
  - Linear Algebra
    - Matrix Operations
      - Addition: A + B
      - Multiplication: AB
    - Determinants
      - 2×2: ad - bc
```

### Step 3: Condensation Techniques

#### Technique 1: Formula-First
- Replace explanations with pure formulas
- Add minimal context only when ambiguous

**Before:** "The derivative of x squared is found by bringing down the exponent..."
**After:** `d/dx(x^n) = nx^(n-1)`

#### Technique 2: Example-Driven
- Replace theory with concrete examples
- Use actual values, not abstract variables (when clearer)

**Before:** "A list comprehension iterates over an iterable..."
**After:** `[x*2 for x in range(5)] → [0,2,4,6,8]`

#### Technique 3: Table Compression
Convert prose to tabular format:

| Input Type | Output | Example |
|------------|--------|---------|
| Integer | Integer | `5 / 2 = 2` |
| Float | Float | `5.0 / 2 = 2.5` |

#### Technique 4: Symbolic Notation
Create shorthand for your domain:

```
→  : becomes, transforms to
≡  : equivalent to, same as
!  : important, note well
✗  : incorrect, avoid
✓  : correct, recommended
```

### Step 4: Layout Planning

#### Space Estimation
| Content Type | Space per Item | Items per Column |
|--------------|----------------|------------------|
| One-line formula | 0.5cm | ~40-50 (7pt font) |
| Code snippet (3-5 lines) | 1.5-2cm | ~12-15 |
| Small table (3×3) | 2-3cm | ~8-10 |
| Paragraph (3-4 lines) | 1-1.5cm | ~15-20 |

**Formula:** Total items ÷ columns = items per column
**Check:** Does it fit on the target page count?

### Step 5: Iterative Refinement
1. **First pass:** Include everything important (likely too much)
2. **Second pass:** Remove redundancy, consolidate similar items
3. **Third pass:** Aggressive pruning to fit space constraints
4. **Final pass:** Typography polish, alignment, visual hierarchy

### Example Workflow: 50-Page Textbook → 2-Page Cheatsheet

```
1. Extract: 200 key concepts identified
2. Categorize: Group into 8 major topics
3. Condense: Reduce to 100 critical items (formulas + examples)
4. Layout:
   - 2 pages × 3 columns = 6 columns total
   - 100 items ÷ 6 = ~17 items per column
   - Doable with 7pt font, tight spacing
5. Refine:
   - Pass 1: 120 items (doesn't fit)
   - Pass 2: 100 items (tight but fits)
   - Pass 3: Polish formatting
```

### Tools for PDF Analysis
- **PDF text extraction:** `pdftotext`, `pdfminer`
- **Annotation extraction:** `pdftk`, PDF readers
- **Formula recognition:** Mathpix, Snip (for OCR)
- **Mind mapping:** FreeMind, XMind (for categorization)

---

## 9. Print Considerations

### Printer Compatibility

#### Margin Safety Zones
| Printer Type | Safe Margin | Maximum Risk |
|--------------|-------------|--------------|
| Consumer Inkjet | 10mm (0.4in) | Cropping edges |
| Laser | 5mm (0.2in) | Minimal risk |
| Professional/Copy Shop | 3mm (0.12in) | Safe for most |
| Digital Press | 0mm (bleed) | Designed for edge printing |

**Recommendation:** Use 5mm minimum unless you know your printer's capabilities.

#### Testing Your Printer
1. Print test page with 0mm, 3mm, 5mm margin versions
2. Measure actual printed margins with ruler
3. Note any text cutoff or uneven edges
4. Use the safe margin for production sheets

### Font Size Reality Check

#### Print Visibility Test
| Font Size | Arm's Length (60cm) | Close Reading (30cm) |
|-----------|---------------------|----------------------|
| 10pt | Excellent | Excellent |
| 8pt | Very Good | Excellent |
| 7pt | Good | Very Good |
| 6pt | Fair (squinting) | Good |
| 5pt | Poor (magnifier?) | Fair |

**Recommendation:** Print test page before committing to 6pt or smaller.

### Black & White Optimization

#### Contrast Ratios
```latex
% High-contrast B&W scheme
\definecolor{textcolor}{gray}{0.0}      % Pure black
\definecolor{headercolor}{gray}{0.0}    % Pure black, bold font
\definecolor{boxframe}{gray}{0.3}       % Dark gray
\definecolor{boxbg}{gray}{0.9}          % Light gray background
\definecolor{rulecolor}{gray}{0.5}      % Medium gray rules
```

#### Pattern-Based Distinction (when color not available)
```latex
\usepackage{tcolorbox}

% Different box styles without color
\newtcolorbox{solidbox}{colback=white, colframe=black, boxrule=1pt}
\newtcolorbox{dashedbox}{colback=white, colframe=black, boxrule=0.5pt,
  frame style={dash pattern=on 2pt off 2pt}}
\newtcolorbox{doublebox}{colback=white, colframe=black, boxrule=0.5pt,
  frame style={double}}
```

#### Texture/Pattern Fill (advanced)
```latex
\usepackage{patterns}
% Use diagonal lines, dots, or grids for section backgrounds
```

### Paper Quality

| Paper Weight | Best For | Notes |
|--------------|----------|-------|
| 20lb / 75gsm | Standard cheat sheets | May show through if double-sided |
| 24lb / 90gsm | Premium cheat sheets | Less show-through |
| 28-32lb / 105-120gsm | Professional cards | Card stock; excellent feel |
| Glossy | Photos/diagrams | Not ideal for dense text |

**Recommendation:** 24lb for double-sided, 20lb acceptable for single-sided

### Lamination Options
- **Do-it-yourself:** Clear packing tape (cheap, wrinkle-prone)
- **Laminating pouches:** Home laminator (good quality)
- **Professional:** Copy shop thermal lamination (best durability)
- **Consideration:** Lamination adds bulk; not ideal for folding

### Duplex Printing Tips
```latex
% Ensure odd pages end sections for proper duplex flow
\usepackage{afterpage}
\newcommand{\clearemptydoublepage}{%
  \newpage{\pagestyle{empty}\cleardoublepage}%
}

% Page numbering for duplex
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhead[L]{\textbf{Topic Name}}
\fancyhead[R]{\textbf{Page \thepage\ of 2}}
```

---

## 10. Common Mistakes

### Anti-Pattern 1: Over-Explaining
**Mistake:** Treating cheat sheet like a tutorial

❌ **Wrong:**
```
Lists in Python are ordered, mutable collections that can contain
elements of different types. To create a list, use square brackets.
Lists support indexing, slicing, and many built-in methods like
append, extend, and sort.
```

✅ **Right:**
```
list = [1, 2, 3]
list[0] → 1
list.append(4) → [1,2,3,4]
list[1:3] → [2,3]
```

### Anti-Pattern 2: Inconsistent Formatting
**Mistake:** Random bold, italics, colors without system

❌ **Wrong:**
- **Function** does *thing*
- command does **action**
- `another` does THING

✅ **Right:**
- `function()` - does thing
- `command` - does action
- `another()` - does thing

### Anti-Pattern 3: Excessive White Space
**Mistake:** Using default LaTeX spacing

❌ **Wrong:**
```latex
\section{Topic}  % Default large spacing
\subsection{Subtopic}  % Default spacing
Content...  % Default paragraph spacing
```

✅ **Right:**
```latex
\titlespacing*{\section}{0pt}{3pt}{1pt}
\titlespacing*{\subsection}{0pt}{2pt}{0.5pt}
\setlength{\parskip}{0pt}
```

### Anti-Pattern 4: Rounded Boxes Everywhere
**Mistake:** Using default tcolorbox rounded corners

❌ **Wrong (wastes space):**
```latex
\newtcolorbox{mybox}{arc=4mm}  % Rounded corners
```

✅ **Right (space-efficient):**
```latex
\newtcolorbox{mybox}{arc=0mm}  % Sharp corners
```

### Anti-Pattern 5: Tiny Math Symbols
**Mistake:** Forgetting that math scales differently

❌ **Wrong:**
```latex
\fontsize{6}{7.5}\selectfont
$\sum_{i=1}^{n} x_i$  % Subscripts become illegible
```

✅ **Right:**
```latex
\fontsize{7}{8.75}\selectfont  % One size larger for math
$\sum_{i=1}^{n} x_i$
% or use \displaystyle selectively
```

### Anti-Pattern 6: Ignoring Column Breaks
**Mistake:** Letting sections split across columns awkwardly

❌ **Wrong:**
```latex
\section{Important Topic}
content...
% Section title on column 1, content on column 2
```

✅ **Right:**
```latex
\section{Important Topic}
\nopagebreak  % Keep title with content
content...
```

### Anti-Pattern 7: Color-Only Distinction
**Mistake:** Using color without additional cues

❌ **Wrong:**
```latex
\textcolor{red}{Error case}
\textcolor{green}{Success case}
% Useless for color-blind users or B&W printing
```

✅ **Right:**
```latex
\textbf{✗ Error case}
\textbf{✓ Success case}
% or use icons, bold, shapes
```

### Anti-Pattern 8: No Visual Hierarchy
**Mistake:** All text looks the same weight

❌ **Wrong:**
```
Topic
Subtopic
Item
```

✅ **Right:**
```latex
\section*{\Large\textbf{TOPIC}}
\subsection*{\large\textbf{Subtopic}}
\textbf{Item:} description
```

### Anti-Pattern 9: Forgetting Print Test
**Mistake:** Only viewing PDF on screen

**Problem:**
- Screen rendering ≠ print rendering
- Colors look different on paper
- Small text may be illegible printed
- Margins may crop content

**Solution:** Always print one test copy before mass printing.

### Anti-Pattern 10: Over-Designing
**Mistake:** Adding unnecessary graphical elements

❌ **Wrong:**
- Decorative borders
- Gradient backgrounds
- Fancy fonts for body text
- Drop shadows, glows, reflections
- Clipart or stock images (unless essential diagrams)

✅ **Right:**
- Clean, functional design
- High information density
- Scannable layout
- Print-optimized

---

## Appendix: Essential Packages Reference

| Package | Purpose | Key Features |
|---------|---------|--------------|
| `extarticle` | Non-standard font sizes | Supports 8pt, 9pt, 10pt, 11pt, 12pt, 14pt, 17pt, 20pt base sizes |
| `extsizes` | Extended size classes | Alternative to extarticle |
| `geometry` | Page layout | `\usepackage[margin=5mm,nohead,nofoot]{geometry}` |
| `multicol` | Multi-column layout | Supports 2-10 columns |
| `lmodern` | Latin Modern fonts | Best for small sizes |
| `microtype` | Typography refinement | Protrusion + expansion |
| `tcolorbox` | Colored boxes | Highly customizable, `arc=0mm` for sharp corners |
| `enumitem` | List customization | `\setlist{noitemsep}` for compact lists |
| `titlesec` | Section formatting | `\titlespacing` for custom spacing |
| `booktabs` | Professional tables | `\toprule`, `\midrule`, `\bottomrule` |
| `listings` | Code formatting | Syntax highlighting |
| `xcolor` | Color support | `\definecolor`, color-blind safe palettes |
| `amsmath` | Math typesetting | `align`, `equation`, math symbols |
| `fontawesome5` | Icons | Visual markers without images |
| `paracol` | Parallel columns | Non-balanced multi-column |
| `flowfram` | Frame-based layout | Magazine-style layouts |
| `leaflet` | Tri-fold brochures | Automated tri-fold formatting |

---

## Appendix: Quick Reference - Complete Minimal Template

```latex
\documentclass[7pt,landscape]{extarticle}

% Essential packages
\usepackage[landscape,margin=10mm,nohead,nofoot]{geometry}
\usepackage{multicol}
\usepackage{lmodern}
\usepackage{microtype}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{enumitem}
\usepackage{titlesec}
\usepackage{booktabs}

% Layout setup
\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{1pt plus 0.5pt}
\setlength{\columnseprule}{0.4pt}
\setlength{\columnsep}{15pt}

% Compact lists
\setlist{noitemsep, topsep=2pt, parsep=0pt, partopsep=0pt}

% Section spacing
\titlespacing*{\section}{0pt}{3pt plus 1pt}{1pt plus 0.5pt}
\titlespacing*{\subsection}{0pt}{2pt plus 0.5pt}{0.5pt}

% Colors (color-blind safe)
\definecolor{primary}{HTML}{0072B2}
\definecolor{secondary}{HTML}{D55E00}

% Custom box
\newtcolorbox{infobox}[1]{
  title=#1,
  colback=white,
  colframe=primary,
  boxrule=0.5pt,
  arc=0mm,
  left=2pt,
  right=2pt,
  top=2pt,
  bottom=2pt
}

\begin{document}
\begin{multicols}{3}

\section{Section Title}
Content here...

\begin{infobox}{Box Title}
Boxed content...
\end{infobox}

\subsection{Subsection}
\begin{itemize}
  \item Item 1
  \item Item 2
\end{itemize}

\end{multicols}
\end{document}
```

---

## Competitive Landscape Summary

| Platform | Strengths | Weaknesses | LaTeX Opportunity |
|----------|-----------|------------|-------------------|
| **Cheatography.com** | 6000+ user-generated sheets | No LaTeX export, limited formatting | Could offer "Export to LaTeX" |
| **DevHints.io** | Beautiful HTML design | HTML only, not printer-optimized | LaTeX version would be print-ready |
| **Overleaf Templates** | Good starting point | Generic, not cheat-sheet optimized | Specialized cheat sheet class needed |
| **GitHub Templates** | Popular (latexsheet 171 stars) | Fragmented, no unified tool | Market gap for generator tool |

**Key Insight:** No tool currently bridges AI-powered generation with LaTeX output quality. This is a significant market opportunity.

---

## The "AI-to-LaTeX Cheatsheet" Vision

### Ideal Workflow (Future)
1. **Input:** User provides PDF, topic, or text notes
2. **AI Analysis:** Extract key concepts, formulas, examples
3. **Template Selection:** AI recommends layout based on content type
4. **Content Generation:** AI structures content in optimal hierarchy
5. **LaTeX Output:** Generates complete `.tex` file
6. **User Refinement:** Edit, compile, print

### Technical Requirements
- PDF text extraction (pdftotext, pdfminer)
- Content analysis (NLP: entity recognition, formula extraction)
- LaTeX template engine (Jinja2 or similar)
- One-click compilation (latexmk)
- Preview generation (PDF output)

This guide provides the foundational knowledge to build such a system.

---

## 11. Maximum Density Techniques — Advanced Space Optimization

This section catalogs every proven technique for maximizing information density while maintaining readability.

### 11.1 Geometry & Margins (Measured Impact)

| Setting | Usable Area (Letter) | vs 10mm margins |
|---------|---------------------|-----------------|
| `margin=3mm` | 573.7 cm² | +12.9% ⚠️ May clip on printers |
| `margin=5mm` | 554.7 cm² | +9.1% (recommended minimum for print) |
| `margin=8mm` | 526.6 cm² | +3.6% |
| `margin=10mm` | 508.2 cm² | baseline |

### 11.2 Font Size Content Capacity

| Font Size | Lines/Page (approx) | Capacity vs 6pt | Best Use |
|-----------|--------------------|-----------------|----|
| 6pt | 45-50 | 100% (baseline) | Maximum density exam sheets |
| 6.5pt | 42-47 | ~93% | Sweet spot compromise |
| 7pt | 40-45 | ~87% | Standard cheat sheets |
| 8pt | 35-40 | ~77% | Readable reference cards |
| 10pt | 30-35 | ~67% | Standard documents |

**Custom font sizes**: `\fontsize{6.5}{7.5}\selectfont` — first number is font size, second is baseline skip (use 1.15× font size).

### 11.3 Spacing Commands — Cumulative Savings

**Combined preamble for maximum density (saves 40-50% vs defaults):**
```latex
\documentclass[6pt]{extarticle}
\usepackage[margin=5mm]{geometry}
\usepackage{enumitem}
\setlist{nosep, leftmargin=*, labelindent=0pt}
\setlength{\parskip}{0pt}
\setlength{\parindent}{0pt}
\setlength{\abovedisplayskip}{0pt}
\setlength{\belowdisplayskip}{0pt}
\setlength{\abovedisplayshortskip}{0pt}
\setlength{\belowdisplayshortskip}{0pt}
\renewcommand{\arraystretch}{0.85}
\linespread{0.90}
```

**Individual savings:**
- `\abovedisplayskip=0pt` + `\belowdisplayskip=0pt`: saves ~7-8mm per display equation (default is 10-12pt each)
- For 20 equations: saves **14-16cm** vertical space
- `\renewcommand{\arraystretch}{0.85}`: 15% reduction in table row height. 30-row table saves ~12mm
- `\linespread{0.90}`: saves ~5% vertical space. At 50 lines/page = ~10mm per page
- `\setlist{nosep}`: A 10-item list saves ~10-17mm total (itemsep + topsep)

### 11.4 Math Compaction Techniques

| Technique | Space Saved | When to Use |
|-----------|------------|-------------|
| `\tfrac` vs `\frac` | ~30-40% height | Always in inline math, often in display |
| `\textstyle` in align | ~20-25% per equation | When equations don't have nested fractions |
| `\smallmatrix` vs `pmatrix` | ~40-45% height | For 2×2 and 3×3 matrices |
| Inline `$...$` vs display `\[...\]` | ~80% for simple eqs | When equation fits on one line |
| Horizontal stacking with `\hfill` | ~50% (two per line) | When both formulas are short |
| `\bigl(\bigr)` vs `\left(\right)` | ~10% width | When auto-sizing adds too much space |

**Horizontal stacking pattern:**
```latex
$E = mc^2$ \hfill $F = ma$ \hfill $p = mv$
% Fits 3 equations on one line instead of 3 lines
```

**Compact matrix:**
```latex
$\left(\begin{smallmatrix} a & b \\ c & d \end{smallmatrix}\right)$
% vs \begin{pmatrix} which is 40% taller
```

### 11.5 Box & Table Optimization

**Minimum-overhead tcolorbox:**
```latex
\newtcolorbox{minbox}[1]{%
    colback=white, colframe=gray,
    boxrule=0.25pt, arc=0mm,        % Sharp corners save ~0.5mm/corner
    top=0.2mm, bottom=0.2mm,
    left=0.5mm, right=0.5mm,
    toptitle=0.1mm, bottomtitle=0.1mm,
    before skip=0.3mm, after skip=0.3mm,
    fonttitle=\bfseries\fontsize{6pt}{7pt}\selectfont,
    title=#1
}
```

**Table density: `@{}` column suppression:**
```latex
\begin{tabular}{@{}ll@{}}  % removes ~2mm padding per side
% For 5-column table: saves ~8mm width
```

**Alternative to tcolorbox (less overhead):**
```latex
\noindent\colorbox{gray!10}{\parbox{\dimexpr\linewidth-2\fboxsep}{%
  \textbf{Title:} Content here
}}
% Saves ~1-2mm vs full tcolorbox with title bar
```

### 11.6 Content Formatting for Maximum Density

**Best-to-worst density by format:**
1. Inline equations with `\hfill` separation (highest density)
2. Two-column tables inside boxes for definition pairs
3. Compact `align*` with `\textstyle`
4. Bulleted lists with `nosep`
5. Separate display equations (lowest density)

**Telegram-style writing (eliminate filler words):**
- "The gradient is defined as..." → "Gradient:"
- "It can be shown that..." → (just state the result)
- "If and only if" → "iff" or "⟺"
- "such that" → "s.t." or ":"
- "for all" → "∀"
- "there exists" → "∃"
- "implies" → "⇒"

**Abbreviation macros:**
```latex
\newcommand{\ie}{i.e.\@}
\newcommand{\eg}{e.g.\@}
\newcommand{\wrt}{w.r.t.\ }
\newcommand{\st}{s.t.\ }
```

### 11.7 Emergency Space-Saving Measures

When content overflows by a small margin:
1. `\scalebox{0.95}{\begin{minipage}{\textwidth}...\end{minipage}}` — scale down 5%
2. `\enlargethispage{1cm}` — steal 1cm from bottom margin
3. `\vspace{-1mm}` between specific sections
4. Convert display equations to inline
5. Reduce `\arraystretch` from 0.85 to 0.80
6. Remove box titles, use bold inline text: `\textbf{Thm:}` instead of titled tcolorbox
7. Switch from 3 to 4 columns (use `\begin{multicols}{4}`)
8. Use `\fontsize{5.5pt}{6.5pt}\selectfont` for less-critical content

### 11.8 Critical Anti-Patterns (Avoid These)

- **No blank lines between tcolorbox environments inside multicols** — causes `//` artifacts
- **Don't use `\fbox` as a tcolorbox name** — conflicts with LaTeX built-in
- **Don't use `\linespread{<0.85}`** — descenders touch ascenders (g/y touching h/t on next line)
- **Don't use `margin=<3mm` for printed documents** — printers clip content
- **Don't put `parbox=false` in tcolorbox** — causes compilation errors in some versions
- **Don't forget `\selectfont` after `\fontsize`** — font size change won't apply

---

## 12. PDF-to-Cheatsheet Pipeline — Complete Guide

### 12.1 Tool Selection for PDF Extraction

| Tool | Best For | Math Accuracy | Speed (200pg) | Cost |
|------|----------|---------------|---------------|------|
| **Marker** (surya) | Mixed academic content | High (with LLM mode) | ~15s (GPU) | Free (+ optional LLM cost) |
| **Docling** (IBM) | Production pipelines | Good | Fast | Free (MIT) |
| **PyMuPDF/fitz** | Machine-generated PDFs | Text only | Very fast (<5s) | Free |
| **pdfplumber** | Table-heavy documents | Text only | Fast | Free |
| **Nougat** (Meta) | Math-heavy papers | Excellent | Moderate | Free |
| **LLM Vision** | Scanned/handwritten | Excellent | Slow ($) | API cost |
| **pdf2image + Tesseract** | Fallback OCR | Poor on math | Slow | Free |

**Recommended approach:**
1. Try PyMuPDF first (fastest) — if text quality is good (>50 chars/page avg), use it
2. If text extraction is poor → use Marker with LLM mode for best quality
3. For scanned/handwritten → use LLM Vision (send pages as images)

### 12.2 Handling 100-200+ Page Documents

**The Problem:** A 200-page textbook has ~100,000 words. A 2-page cheat sheet fits ~1,000 words. That's a **100:1 compression ratio**.

**Hierarchical Summarization (Map-Reduce Pattern):**

```
Level 1: Full document → Structure map (TOC, section importance)
Level 2: Each chapter → Key formulas, theorems, definitions
Level 3: All extractions → Merged, deduplicated, ranked
Level 4: Ranked content → Compressed to fit page budget
```

**Context Window Strategy:**
- Claude 200K context ≈ 150-200 pages of extracted text
- For documents ≤150 pages: can often fit entire extracted text in one pass
- For 150-300 pages: two-pass (first half → extract, second half → extract, then merge)
- For 300+ pages: hierarchical chunking by chapter

**Chunking Rules:**
- Chunk at section/subsection boundaries (never mid-paragraph)
- Keep chunks to 3000-6000 tokens (leaves room for prompt + response)
- Include chapter/section title as metadata with each chunk
- For math-heavy content: ensure complete equations stay within one chunk

### 12.3 Content Prioritization Algorithm

**Importance scoring formula:**
```
score = base_type_weight × frequency_boost × structural_boost × cross_ref_boost

Where:
- base_type_weight: Formula=10, Theorem=8, Definition=6, Procedure=5, Table=4, Example=2
- frequency_boost: 1.5× if term appears in 3+ sections, 2.0× if appears in 5+ sections
- structural_boost: 2.0× if boxed/highlighted, 1.5× if named theorem, 1.3× if in summary
- cross_ref_boost: 1.5× if referenced by other theorems, 2.0× if appears in past exams
```

**What to cut (lowest priority):**
1. Historical context and motivation
2. Lengthy proofs (keep only key insight/trick)
3. Examples that demonstrate standard application
4. Derivations (unless exam tests derivation ability)
5. Content from "enrichment" or "optional" sections

### 12.4 Subject-Specific Extraction Templates

**Mathematics extraction prompt:**
```
Extract from this [calculus/linear algebra/analysis/etc.] content:

1. ALL formulas and equations — preserve LaTeX notation exactly
2. ALL theorems — name, formal statement, conditions for use
3. ALL definitions — term + precise definition
4. Key proof techniques (name + core idea only, not full proof)
5. Common mistakes to avoid

For each item, rate exam-likelihood: HIGH / MEDIUM / LOW
Format: Use LaTeX math notation. Be exhaustive but terse.
```

**CS extraction prompt:**
```
Extract from this [algorithms/data structures/OS/networks/etc.] content:

1. ALL algorithms — name, pseudocode (compact), time complexity, space complexity
2. ALL data structure operations — operation, complexity, when to use
3. Key theorems — especially NP-completeness, undecidability results
4. Design patterns and technique names
5. Comparison tables (X vs Y)

Format as structured reference. Use Big-O notation. Be concise.
```

**Physics extraction prompt:**
```
Extract from this [mechanics/E&M/quantum/thermo/etc.] content:

1. ALL equations — with SI units for every variable
2. ALL laws and principles — name, equation form, applicability conditions
3. Physical constants with precise values and units
4. Approximation conditions: "valid for small angles", "non-relativistic", etc.
5. Key sign conventions and coordinate system choices

Note which form of each equation to use in which scenario.
```

### 12.5 Content Compression Techniques

**Mathematical compression:**
```
Before: "The derivative of f(x) with respect to x is defined as the limit of the difference quotient"
After:  "$f'(x) = \lim_{h\to 0} \frac{f(x+h)-f(x)}{h}$"
Savings: ~90% (the formula IS the definition)
```

**Definition compression:**
```
Before: "A function f is said to be continuous at a point c if the limit of f(x) as x approaches c exists and is equal to f(c)"
After:  "Continuous at $c$: $\lim_{x\to c} f(x) = f(c)$"
Savings: ~70%
```

**Procedure compression:**
```
Before: "To find eigenvalues: First, form the matrix A minus lambda times the identity matrix. Then compute the determinant of this matrix. Set the determinant equal to zero. Solve the resulting polynomial equation for lambda."
After:  "Eigenvalues: Solve $\det(\mathbf{A}-\lambda\mathbf{I})=0$"
Savings: ~85%
```

### 12.6 Quality Checks

Before finalizing the cheat sheet:
1. **Formula verification**: Do the LaTeX math expressions compile without errors?
2. **Completeness**: Are all major topics from the source represented?
3. **5-second lookup test**: Can any formula be found within 5 seconds of scanning?
4. **Print test**: Does it render clearly at 300dpi? (Check with PNG preview)
5. **Page budget**: Does content fit within the specified page count?
6. **No duplicates**: Has cross-chapter deduplication been performed?

---

**Document Version:** 1.0
**Last Updated:** 2026-02-16
**Based On:** Research from typography experts, design analysts, layout engineers, package researchers, UX researchers, competitive analysis

**License:** This guide is intended as internal reference for the latex-document skill.

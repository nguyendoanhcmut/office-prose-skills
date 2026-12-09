# LaTeX Cheatsheet Design Reference Guide

This is the definitive reference for creating state-of-the-art cheat sheets and reference cards in LaTeX, synthesizing research from typography experts, design analysts, and the competitive landscape.

---

## Workflow: User Interaction and Template Selection

When a user requests a cheat sheet or reference card, follow these steps before proceeding to template customization:

**Step A: Ask for cheat sheet type** (use AskUserQuestion):
- "What type of cheat sheet do you need?"
  - **General Reference Card (Recommended)** -- Multi-topic, landscape 3-column, colored sections. For command references, concept summaries, quick-reference guides.
  - **Exam Formula Sheet** -- Maximum density, portrait 2-column, B&W-safe. For university exam "allowed cheat sheets" with formulas, theorems, definitions.
  - **Programming Reference Card** -- Landscape 4-column, syntax highlighting. For language syntax, API reference, CLI commands, keyboard shortcuts.

Based on the answer, select the template and configure layout:

| Answer | Template | Layout |
|---|---|---|
| General Reference Card | `cheatsheet.tex` | Landscape, 3 columns, 7pt, colored boxes |
| Exam Formula Sheet | `cheatsheet-exam.tex` | Portrait, 2 columns, 6pt, B&W grayscale |
| Programming Reference Card | `cheatsheet-code.tex` | Landscape, 4 columns, 7pt, syntax highlighting |

**Step B: Ask about source material** (use AskUserQuestion):
- "Do you have source PDFs to condense into the cheat sheet?"
  - **Yes, I'll upload PDFs** -- I'll extract and condense key content from your lecture notes, textbooks, or past papers
  - **No, I'll describe what I need** -- I'll create content based on your topic description
  - **Both** -- I'll use your PDFs as primary source and fill gaps based on your description

**Step C: If PDFs provided, ask about content priority** (only if user selected Yes/Both):
- "How should I prioritize content?"
  - **Exam-focused (Recommended)** -- Prioritize formulas, theorems, and definitions likely to appear on exams
  - **Comprehensive coverage** -- Cover all major topics equally
  - **Past paper analysis** -- Cross-reference with past exam papers to identify high-yield topics (requires past papers)

**Step D: Ask for customization** (use AskUserQuestion with multiSelect):
- "Customize your cheat sheet (select all that apply):"
  - **Custom color scheme** -- Choose your own colors instead of the default
  - **Different column count** -- 2, 3, 4, or 5 columns
  - **Different paper size** -- A3 (wall poster), A5 (pocket), or custom
  - **Front-only (1 page)** -- Single page instead of front+back
  - **Keep defaults** -- Use the template defaults

Then proceed to customize the template and fill in content.

---

## Content Budget Guidelines (CRITICAL)

**CRITICAL: LLMs consistently generate 150-250% too much content for cheatsheets.**
Always use these character budgets (LaTeX source, not rendered text):

| Template | Layout | Budget per page | Total (2 pages) |
|---|---|---|---|
| Exam | Portrait 2-col 6pt | ~4,500 chars | ~9,000 chars |
| General | Landscape 3-col 7pt | ~8,000 chars | ~16,000 chars |
| Code | Landscape 4-col 7pt | ~9,000 chars | ~18,000 chars |

**Mandatory compile-and-verify workflow:**
1. Write page 1 content only (within budget)
2. Compile with `pdflatex -interaction=nonstopmode`
3. Verify page count with `pdfinfo <file>.pdf | grep Pages`
4. If page 1 fits, write page 2 content
5. Recompile and verify exactly 2 pages
6. If >2 pages: cut lowest-priority content, recompile

**Content distribution rules:**
- **Use ONE single `\begin{multicols*}{N}` ... `\end{multicols*}` for the ENTIRE document** (no `\newpage`, no separate multicols blocks per page). Content flows naturally: p1c1 → p1c2 → p1c3 → p2c1 → p2c2 → p2c3. This prevents empty columns on any page.
- **NEVER use** `\end{multicols*}` then `\newpage` then `\begin{multicols*}` -- this creates two independent blocks that can leave columns empty if content isn't perfectly pre-balanced.
- Title bar goes BEFORE the single `multicols*` block (only appears on page 1, which is fine)
- For 4-column layouts, add `\sloppy` after `\begin{multicols*}{4}` to reduce underfull warnings
- Write ALL content sequentially -- LaTeX handles page breaks automatically within `multicols*`

**Compression ratio guidelines:**
- 5-20 page source → 2 pages: include most key content (2.5-10:1)
- 20-50 page source → 2 pages: definitions + key theorems + formulas only (10-25:1)
- 50-100+ page source → 2 pages: ruthless prioritization needed (25-50:1)
  - Only core definitions, critical formulas, essential algorithms
  - Use telegram-style text, symbol abbreviations, horizontal stacking
  - Test with `pdfinfo` after every 3-4 sections added

---

## Template Architecture (CRITICAL)

**CRITICAL: Do NOT wrap every section in tcolorbox.**

The #1 mistake that wastes 40-50% of page space is using tcolorbox for every section.
Each tcolorbox adds ~10mm vertical overhead (title + padding + borders + spacing).
With 20 sections, that's 200mm wasted -- nearly half a page.

**Correct approach (used by RStudio, Stanford CS229, and top GitHub cheatsheets):**

1. **Use plain `\section*{}` with `\titlerule`** for 90% of sections
   - Overhead: only ~3mm per section (vs 10mm for tcolorbox)
   - Use `titlesec` package: `\titleformat{\section}{\bfseries\scshape}{}{0pt}{}[\titlerule]`
   - `\titlespacing{\section}{0pt}{1.5pt}{0.5pt}`

2. **Use ONE single `multicols*` (STARRED) for the ENTIRE document**
   - Starred version fills columns left-to-right sequentially without balancing
   - Content flows: page1-col1 → page1-col2 → page1-col3 → page2-col1 → page2-col2 → page2-col3
   - `multicols*` automatically handles page breaks -- no `\newpage` needed
   - **NEVER** close multicols*, insert `\newpage`, and open a new multicols* -- this creates independent blocks that can leave columns empty
   - Title bar goes BEFORE the `multicols*` block (only appears on page 1)

3. **Inline formulas with `\quad` separation**, NOT one formula per box:
   - GOOD: `$(x^n)'=nx^{n-1}$ \quad $(e^x)'=e^x$ \quad $(\ln x)'=\tfrac{1}{x}$`
   - BAD: Separate tcolorbox for each formula

4. **Use tabular for structured data**, NOT itemize lists:
   - GOOD: `\begin{tabular}{@{}l@{\ }l@{}} $\int x^n$ & $\tfrac{x^{n+1}}{n+1}+C$ \\ \end{tabular}`
   - BAD: `\begin{itemize} \item $\int x^n dx = ...$ \end{itemize}`

5. **Reserve tcolorbox for 2-3 CRITICAL callouts only** (key theorems, important warnings)
   - Use minimal box: `colback=gray!8, colframe=gray!40, boxrule=0.2pt, arc=0mm`
   - Minimal padding: `top=0.2mm, bottom=0.2mm`

6. **Ultra-aggressive spacing throughout:**
   ```latex
   \setlength{\parskip}{0pt plus 0.1pt}
   \setlength{\topsep}{0pt}
   \linespread{0.92}  % 0.92 is safe for math-heavy content; 0.85 causes overlap with fractions/superscripts
   \setlist{nosep, itemsep=0pt}
   \setlength{\abovedisplayskip}{0.5pt}
   ```

---

## 1. Quick Start: Which Template to Use

| Use Case | Recommended Configuration | Rationale |
|----------|---------------------------|-----------|
| **Academic Exam Sheet** | Landscape, 3 columns, 7pt font, front+back | Matches university policies; optimal readability under exam pressure |
| **Programming Reference** | Landscape, 2-3 columns, 8pt font, color | More space for code blocks; color aids category recognition |
| **Professional Quick Reference** | Portrait, 2 columns, 8-9pt font, B&W | Professional appearance; printer-friendly; fits binder sheets |
| **Dense Crib Sheet** | Landscape, 5-6 columns, 6pt font, B&W | Maximum information density; pushes printer limits |
| **Multi-page Guide** | Portrait, 2 columns, 9pt font, color | Readability over density; can span multiple pages |

**Default Starting Point:** Landscape A4/Letter, 3 columns, 7-8pt font, 10mm margins, `lmodern` font, `microtype` enabled.

---

## 2. Template Gallery

### Template 1: Winston Chang Style (Most Popular)
**Source:** `latexsheet` (171 GitHub stars)

**Characteristics:**
- Landscape orientation
- 3 columns
- Dense but readable
- Code-friendly formatting
- Minimal visual embellishments

**Best For:** Programming languages, command-line tools, software APIs

**Key Features:**
```latex
\documentclass[10pt,landscape]{article}
\usepackage{multicol}
\usepackage{lmodern}
\usepackage[landscape,margin=0.5in]{geometry}
\pagestyle{empty}
\setlength{\columnseprule}{0.4pt}
```

### Template 2: Ken Fehling Compact Style
**Source:** Compact template (0mm margins)

**Characteristics:**
- Zero margins (bleeds to edge)
- Maximum content density
- 4-5 columns typical
- Minimal spacing between elements

**Best For:** Exam crib sheets, formula sheets, maximum-density references

**Key Features:**
```latex
\documentclass[6pt,landscape]{extarticle}
\usepackage[margin=0mm,nohead,nofoot]{geometry}
\usepackage{multicol}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt}
\setlength{\itemsep}{0pt}
```

### Template 3: rudymatela Refcard Style
**Source:** `refcard.cls`

**Characteristics:**
- Enforces 2-page maximum
- Tri-fold brochure format
- Professional appearance
- "Remind, not teach" philosophy

**Best For:** Professional reference cards, conference handouts

**Key Features:**
```latex
\documentclass{refcard}
% Automatically formats for front+back printing
% Built-in section styling
% Optimized for tri-fold layouts
```

---

## 3. Configuration Matrix

### Paper Size Options
| Paper Size | Width × Height | Columns (Landscape) | Best Use |
|------------|---------------|---------------------|----------|
| Letter | 8.5" × 11" | 3-4 | US academic standard |
| A4 | 210mm × 297mm | 3-4 | International standard |
| Legal | 8.5" × 14" | 4-5 | Extended US format |
| A3 | 297mm × 420mm | 5-6 | Large-format reference |

### Orientation Statistics
- **Landscape:** 85% of real-world cheat sheets
- **Portrait:** 15% (typically professional documents)

### Column Distribution (from research)
| Columns | Percentage | Typical Use |
|---------|-----------|-------------|
| 2 | 25% | Code-heavy, tutorial style |
| 3 | 50% | Sweet spot for most content |
| 4 | 15% | Dense reference material |
| 5+ | 10% | Exam crib sheets, formula lists |

**Technical Limit:** `multicol` supports up to 10 columns (practical maximum: 5-6)

### Font Size Guide
| Font Size | Readability | Print Quality | Recommended Use |
|-----------|-------------|---------------|-----------------|
| 9-10pt | Excellent | Excellent | Multi-page guides, tutorials |
| 8pt | Very Good | Very Good | Standard cheat sheets |
| 7pt | Good | Good | **Optimal for dense cheat sheets** |
| 6pt | Readable | Fair | **Minimum recommended; pushes printer limits** |
| 5pt | Marginal | Poor | Not recommended; printer-dependent |

### Margin Recommendations
| Margin Size | Use Case | Trade-off |
|-------------|----------|-----------|
| 0mm | Maximum density | Risk of printer cropping |
| 5mm | Dense, safe | Good balance |
| 10mm (0.4in) | Standard | Better handling |
| 15-20mm (0.75in) | Professional | Easier to read, hole-punch friendly |

---

## 4. Typography Guide

### Font Selection

#### Best Default: `lmodern` (Latin Modern)
```latex
\usepackage{lmodern}
```
- Optimized for small sizes
- Excellent hinting at 6-8pt
- Professional appearance
- Good screen rendering

#### Sans-Serif for Dense Layouts
```latex
\usepackage{lmodern}
\renewcommand{\familydefault}{\sfdefault}
```
- Cleaner in dense multi-column layouts
- Better visual separation between sections
- Recommended for programming/technical content

#### Alternative Fonts
| Font | Package | Characteristics |
|------|---------|-----------------|
| Computer Modern | (default) | Classic LaTeX; acceptable but not optimal at small sizes |
| Helvetica | `helvet` | Clean sans-serif; good for headings |
| Inconsolata | `inconsolata` | Excellent monospace for code |
| DejaVu Sans | `dejavu` | Good Unicode coverage |

### Line Spacing Formula
**Rule:** Line spacing = 125% of font size

| Font Size | Leading (Baseline Skip) | LaTeX Command |
|-----------|------------------------|---------------|
| 6pt | 7.5pt | `\fontsize{6}{7.5}\selectfont` |
| 7pt | 8.75pt | `\fontsize{7}{8.75}\selectfont` |
| 8pt | 10pt | `\fontsize{8}{10}\selectfont` |
| 9pt | 11.25pt | `\fontsize{9}{11.25}\selectfont` |

### Essential Typography Package
```latex
\usepackage{microtype}
```
**Critical for cheat sheets:**
- Character protrusion (optical margin alignment)
- Font expansion (micro-adjustments for better spacing)
- Improves readability at small sizes
- Reduces hyphenation artifacts

### Spacing Optimization
```latex
% Remove paragraph indentation
\setlength{\parindent}{0pt}

% Minimal paragraph spacing
\setlength{\parskip}{1pt plus 0.5pt}

% Compact lists
\usepackage{enumitem}
\setlist{noitemsep, topsep=2pt, parsep=0pt, partopsep=0pt}

% Reduce section spacing
\usepackage{titlesec}
\titlespacing*{\section}{0pt}{4pt plus 2pt}{2pt plus 1pt}
\titlespacing*{\subsection}{0pt}{3pt plus 1pt}{1pt plus 0.5pt}
```

---

## 5. Color Schemes

### Scheme 1: Classic Academic (Color-Blind Safe)
**Best For:** General-purpose cheat sheets

| Element | Color Name | Hex | RGB |
|---------|-----------|-----|-----|
| Primary Headers | Dark Blue | `#0072B2` | (0, 114, 178) |
| Secondary Headers | Orange | `#D55E00` | (213, 94, 0) |
| Emphasis | Vermillion | `#CC3311` | (204, 51, 17) |
| Code/Math | Purple | `#882255` | (136, 34, 85) |
| Background (optional) | Light Gray | `#F0F0F0` | (240, 240, 240) |

```latex
\usepackage{xcolor}
\definecolor{primary}{HTML}{0072B2}
\definecolor{secondary}{HTML}{D55E00}
\definecolor{emphasis}{HTML}{CC3311}
\definecolor{code}{HTML}{882255}
```

### Scheme 2: Programming Dark Mode
**Best For:** Developer reference cards

| Element | Color Name | Hex | RGB |
|---------|-----------|-----|-----|
| Keywords | Sky Blue | `#87CEEB` | (135, 206, 235) |
| Functions | Light Green | `#90EE90` | (144, 238, 144) |
| Strings | Light Coral | `#F08080` | (240, 128, 128) |
| Comments | Light Gray | `#D3D3D3` | (211, 211, 211) |
| Background | Dark Gray | `#2E3440` | (46, 52, 64) |

### Scheme 3: Professional Monochrome
**Best For:** B&W printing, professional contexts

| Element | Shade | Percentage |
|---------|-------|------------|
| Headers | Black | 100% K |
| Subheaders | Dark Gray | 70% K |
| Body Text | Black | 100% K |
| Boxes | Light Gray | 15% K |
| Rules | Medium Gray | 50% K |

```latex
\definecolor{header}{gray}{0.0}
\definecolor{subheader}{gray}{0.3}
\definecolor{boxbg}{gray}{0.85}
\definecolor{rule}{gray}{0.5}
```

### Scheme 4: High-Contrast Education
**Best For:** Teaching materials, accessibility

| Element | Color Name | Hex | WCAG Contrast |
|---------|-----------|-----|---------------|
| Headers | Pure Black | `#000000` | AAA (21:1) |
| Important | Red | `#CC0000` | AA (7.2:1) |
| Examples | Dark Green | `#008000` | AA (4.7:1) |
| Notes | Dark Blue | `#0000CC` | AA (8.6:1) |

### Scheme 5: Vibrant Tech
**Best For:** Modern tech reference, web development

| Element | Color Name | Hex | RGB |
|---------|-----------|-----|-----|
| Primary | Electric Blue | `#007ACC` | (0, 122, 204) |
| Secondary | Bright Green | `#00FF00` | (0, 255, 0) |
| Accent | Hot Pink | `#FF1493` | (255, 20, 147) |
| Warning | Gold | `#FFD700` | (255, 215, 0) |

### Color-Blind Safety Guidelines
1. **Never rely solely on color** for meaning
2. **Use additional indicators:** icons, bold, underline
3. **Test with simulation tools:** Coblis, Color Oracle
4. **Recommended palette:** Okabe-Ito or Tol palettes
5. **Avoid:** Red-green combinations, low-contrast pastels

---

## 6. Layout Techniques

### Multi-Column Layouts

#### Basic 3-Column Setup
```latex
\documentclass[8pt,landscape]{extarticle}
\usepackage{multicol}
\usepackage[landscape,margin=10mm]{geometry}

\begin{document}
\begin{multicols}{3}
% Content here
\end{multicols}
\end{document}
```

#### Column Customization
```latex
% Column separator line
\setlength{\columnseprule}{0.4pt}
\setlength{\columnsep}{20pt}  % Space between columns

% Prevent column breaks in specific environments
\begin{multicols}{3}
\section{Important Section}
\nopagebreak
Content that must stay together...
\end{multicols}
```

#### Advanced: Variable Column Width
```latex
\usepackage{paracol}
\begin{paracol}{2}
\switchcolumn[0]*  % Left column (wider)
Main content...
\switchcolumn[1]*  % Right column (narrower)
Side notes...
\end{paracol}
```

### Section Boxes with tcolorbox

#### Minimal Space-Efficient Box
```latex
\usepackage{tcolorbox}

\newtcolorbox{compactbox}[1]{
  title=#1,
  colback=white,
  colframe=black,
  boxrule=0.5pt,
  arc=0mm,              % Sharp corners (space-efficient)
  left=2pt,
  right=2pt,
  top=2pt,
  bottom=2pt,
  toptitle=1pt,
  bottomtitle=1pt
}

\begin{compactbox}{Section Title}
Content with minimal padding
\end{compactbox}
```

#### Color-Coded Sections
```latex
\newtcolorbox{infobox}{
  colback=blue!5,
  colframe=blue!75!black,
  arc=0mm,
  boxrule=0.5pt
}

\newtcolorbox{warnbox}{
  colback=orange!5,
  colframe=orange!75!black,
  arc=0mm,
  boxrule=0.5pt
}
```

### Tables for Reference Data

#### Compact Table Style
```latex
\usepackage{booktabs}
\usepackage{array}

\renewcommand{\arraystretch}{1.1}  % Slightly more space

\begin{tabular}{@{}ll@{}}  % @{} removes left/right padding
\toprule
Command & Description \\
\midrule
\texttt{cmd1} & Does thing 1 \\
\texttt{cmd2} & Does thing 2 \\
\bottomrule
\end{tabular}
```

#### Two-Column Definition List
```latex
\begin{tabular}{@{}>{\ttfamily}l@{\hspace{10pt}}l@{}}
function() & Execute function \\
variable & Store value \\
loop & Iterate over items \\
\end{tabular}
```

### Math Formulas

#### Inline Math Space Management
```latex
% Tight inline math
$f(x) = ax^2 + bx + c$

% Display math with reduced spacing
\begin{equation*}
\int_{-\infty}^{\infty} e^{-x^2} dx = \sqrt{\pi}
\end{equation*}

% Multiple equations in compact space
\usepackage{amsmath}
\begin{align*}
E &= mc^2 \\
F &= ma \\
v &= \frac{d}{t}
\end{align*}
```

#### Formula Box Layout
```latex
\usepackage{empheq}

\begin{empheq}[box=\fbox]{align*}
\text{Pythagorean} &: a^2 + b^2 = c^2 \\
\text{Quadratic} &: x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}
\end{empheq}
```

### Code Listings

#### Compact Code Blocks
```latex
\usepackage{listings}
\usepackage{xcolor}

\lstset{
  basicstyle=\ttfamily\fontsize{6}{7}\selectfont,
  breaklines=true,
  frame=single,
  frameround=ffff,
  framesep=2pt,
  xleftmargin=2pt,
  xrightmargin=2pt,
  aboveskip=3pt,
  belowskip=3pt,
  columns=flexible,
  keepspaces=true
}

\begin{lstlisting}[language=Python]
def hello():
    print("Hello, World!")
\end{lstlisting}
```

#### Inline Code
```latex
\lstinline|variable = value|
% or
\texttt{variable = value}
```

### Space-Saving Techniques

#### Eliminate All Excess Space
```latex
\documentclass[6pt,landscape]{extarticle}
\usepackage[margin=0mm,nohead,nofoot]{geometry}

\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt}
\setlength{\itemsep}{0pt}
\setlength{\topsep}{0pt}
\setlength{\partopsep}{0pt}

% Compact sections
\usepackage{titlesec}
\titlespacing*{\section}{0pt}{2pt}{1pt}
\titlespacing*{\subsection}{0pt}{1pt}{0.5pt}
```

---

## 7. Content Organization

### The "Remind, Not Teach" Philosophy
**Source:** rudymatela's refcard design principle

**Key Principle:** Cheat sheets should jog memory, not teach from scratch.

**Guidelines:**
- Assume the user has prior knowledge
- Focus on syntax, not explanations
- Use examples over prose
- Prioritize frequently forgotten items

### Information Hierarchy

#### 3-Level Structure (Recommended)
1. **Sections** (Major topics): Large, bold, possibly colored
2. **Subsections** (Categories): Medium weight, clear spacing
3. **Items** (Individual facts): Compact, scannable

Example:
```
FILE OPERATIONS  ← Section
  Reading Files  ← Subsection
    - open(file)  ← Item
    - read()      ← Item
```

### Content Density Spectrum

| Density Level | Items per Page | Use Case |
|---------------|----------------|----------|
| Sparse | 30-50 | Tutorial-style guides |
| Moderate | 50-100 | Standard reference |
| Dense | 100-200 | Comprehensive cheat sheet |
| Extreme | 200+ | Exam crib sheet |

### Scannability Techniques

#### 1. Visual Anchors
```latex
% Use icons or symbols
\newcommand{\cmd}[1]{\textcolor{blue}{\$} \texttt{#1}}
\newcommand{\file}[1]{\textcolor{green}{\faFile} \texttt{#1}}
\newcommand{\warn}{\textcolor{red}{\faWarning}}
```

#### 2. Consistent Formatting
- **Bold** for commands/functions
- `Monospace` for code/syntax
- *Italic* for parameters/variables
- CAPS for categories

#### 3. White Space Management
```latex
% Strategic spacing (not uniform)
\section{Important}      % More space before sections
\vspace{2pt}
\subsection{Details}     % Less space for subsections
\vspace{1pt}
Content...
\vspace{0pt}             % Minimal between items
```

#### 4. Grid Alignment
```latex
% Use tabular for aligned columns
\begin{tabular}{@{}llp{4cm}@{}}
\textbf{Name} & \textbf{Syntax} & \textbf{Notes} \\
map & \texttt{map(f, list)} & Applies function \\
filter & \texttt{filter(p, list)} & Filters by predicate \\
\end{tabular}
```

### Content Selection Strategy

#### Priority Tiers
1. **Tier 1 (Must-Have):** 20% of content users need 80% of the time
2. **Tier 2 (Should-Have):** Advanced but commonly used
3. **Tier 3 (Nice-to-Have):** Edge cases, rare syntax

**Recommendation:** Include only Tier 1 and Tier 2 for exam sheets; all tiers for comprehensive references.

### Topic Ordering Strategies

| Strategy | Best For | Example |
|----------|----------|---------|
| Frequency-Based | Practical use | Most common commands first |
| Alphabetical | Quick lookup | Dictionary-style reference |
| Conceptual | Learning | Follow logical progression |
| Category-Based | Mixed content | Group by functionality |
| Workflow-Based | Task-oriented | Order by typical process |

---

---

## 8–12. PDF-to-Cheatsheet Workflow, Print, Common Mistakes & Maximum Density Pipeline

Continued in [cheatsheet-guide-part2.md](cheatsheet-guide-part2.md) (Sections 8–12 and Appendices).

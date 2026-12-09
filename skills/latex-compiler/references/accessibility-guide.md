# LaTeX Accessibility and PDF Compliance Guide

A comprehensive reference for creating accessible, PDF/A-compliant documents from LaTeX, with a focus on thesis submissions and academic publications.

---

## Table of Contents

1. [PDF/A Compliance (Priority for Thesis Submissions)](#1-pdfa-compliance-priority-for-thesis-submissions)
2. [PDF/UA (Universal Accessibility)](#2-pdfua-universal-accessibility)
3. [Accessible Document Design](#3-accessible-document-design)
4. [Font Embedding](accessibility-guide-part2.md#4-font-embedding)
5. [Metadata](accessibility-guide-part2.md#5-metadata)
6. [Validation Tools](accessibility-guide-part2.md#6-validation-tools)

---

## 1. PDF/A Compliance (Priority for Thesis Submissions)

### What is PDF/A and Why Universities Require It

**PDF/A** (PDF for Archiving, ISO 19005) is an ISO-standardized subset of PDF specifically designed for long-term document preservation. Universities, government agencies, and archives require PDF/A because:

**Key characteristics:**
- **Self-contained**: All content (fonts, images, color profiles) is embedded in the file
- **Device-independent**: No external dependencies or references to external resources
- **Reproducible**: Documents render identically across all systems and time periods
- **No encryption**: Ensures permanent accessibility without password barriers
- **Mandatory metadata**: Proper documentation of authorship, title, and keywords

**Why universities require it:**
- Graduate schools archive theses for decades or centuries
- Ensures future researchers can access documents unchanged
- Prevents font substitution issues across different systems
- Meets library and archive preservation standards
- Required by ProQuest/UMI and institutional repositories

**Common PDF/A conformance levels:**

| Variant | Description | When to Use |
|---------|-------------|-------------|
| **PDF/A-1b** | Based on PDF 1.4; basic visual preservation | Most common for thesis submissions; maximum compatibility |
| **PDF/A-1a** | PDF/A-1b + full accessibility tagging | When full screen reader support required |
| **PDF/A-2b** | Based on PDF 1.7; supports JPEG2000, transparency, better compression | Recommended for modern submissions; smaller file sizes |
| **PDF/A-2a** | PDF/A-2b + accessibility tagging | Modern submissions requiring accessibility |
| **PDF/A-3b** | PDF/A-2b + allows embedding non-PDF/A files | When attaching datasets, source code, or supplementary materials |

**Note:** The "b" suffix indicates "basic conformance" (visual appearance only), while "a" requires full structural/semantic tagging for accessibility.

### Using the `pdfx` Package for PDF/A-1b, PDF/A-2b, PDF/A-3b

The `pdfx` package is the most reliable tool for generating PDF/A-compliant documents from LaTeX. It automatically handles color profile embedding, font requirements, and XMP metadata.

#### Basic Setup for PDF/A-1b (Maximum Compatibility)

```latex
\documentclass{article}

% Load pdfx early in preamble for PDF/A-1b compliance
\usepackage[a-1b]{pdfx}

% Font encoding for proper embedding
\usepackage[T1]{fontenc}
\usepackage{lmodern}

% Your regular packages
\usepackage{graphicx}
\usepackage{amsmath}

% hyperref is loaded automatically by pdfx
% Additional hyperref configuration:
\hypersetup{
    colorlinks=true,
    linkcolor=blue,
    citecolor=blue,
    urlcolor=blue,
}

\title{My Thesis Title}
\author{Your Name}

\begin{document}
\maketitle

\section{Introduction}
Your content here.

\end{document}
```

#### PDF/A-2b Setup (Recommended for Modern Submissions)

```latex
% For PDF/A-2b (better compression, smaller files)
\usepackage[a-2b]{pdfx}

% All other settings same as PDF/A-1b
```

**Advantages of PDF/A-2b over PDF/A-1b:**
- JPEG2000 compression support (smaller image file sizes)
- Transparency support (TikZ graphics with transparency work)
- Better compression algorithms (overall smaller PDFs)
- Based on newer PDF 1.7 specification
- OpenType font support

#### PDF/A-3b Setup (With Embedded Files)

```latex
% For PDF/A-3b (can embed supplementary files)
\usepackage[a-3b]{pdfx}

% Embed source files (optional)
\begin{filecontents*}{README.txt}
This thesis includes the source LaTeX files.
\end{filecontents*}

\usepackage{embedfile}
\embedfile{thesis.tex}
\embedfile{references.bib}
```

**Use cases for PDF/A-3:**
- Including raw data files alongside thesis
- Embedding source LaTeX code for reproducibility
- Attaching supplementary materials (CSV, XML, JSON)
- Research data archiving requirements

#### Package Loading Order

**Critical:** Load `pdfx` early in your preamble to avoid conflicts.

```latex
\documentclass{article}

% 1. Load pdfx FIRST (or very early)
\usepackage[a-2b]{pdfx}

% 2. Font encoding and fonts
\usepackage[T1]{fontenc}
\usepackage{lmodern}

% 3. Input encoding and language
\usepackage[utf8]{inputenc}
\usepackage[english]{babel}

% 4. Graphics and color
\usepackage{graphicx}
\usepackage{xcolor}

% 5. Math packages
\usepackage{amsmath,amssymb,amsthm}

% 6. Bibliography
\usepackage[style=numeric]{biblatex}

% 7. Additional hyperref configuration
% (hyperref is already loaded by pdfx)
\hypersetup{
    colorlinks=true,
    linkcolor=black,
    citecolor=black,
    urlcolor=blue,
}

% 8. Other packages
\usepackage{booktabs}
\usepackage{bookmark}
```

### Using `hyperxmp` for XMP Metadata

For advanced XMP (Extensible Metadata Platform) metadata without using `pdfx`, or for additional metadata fields:

```latex
\usepackage{hyperref}
\usepackage{hyperxmp}

\hypersetup{
    pdftitle={Machine Learning Approaches to Climate Prediction},
    pdfauthor={Dr. Jane Smith},
    pdfsubject={Doctoral Dissertation in Computer Science},
    pdfkeywords={machine learning, climate modeling, neural networks, deep learning},
    pdfcopyright={Copyright (C) 2024 by Jane Smith. All rights reserved.},
    pdflicenseurl={https://creativecommons.org/licenses/by/4.0/},
    pdfcaptionwriter={Jane Smith},
    pdfcontactaddress={123 University Avenue},
    pdfcontactcity={Cambridge},
    pdfcontactpostcode={02138},
    pdfcontactcountry={United States},
    pdfcontactemail={jane.smith@example.edu},
    pdfcontacturl={https://example.edu/~jsmith},
    pdflang={en-US},
    pdfmetalang={en-US},
}
```

**When to use hyperxmp:**
- Need more metadata fields than pdfx provides
- Want explicit control over XMP metadata
- Adding copyright and licensing information
- Including contact information
- Not requiring full PDF/A compliance (just metadata)

### Font Embedding Requirements (All Fonts Must Be Embedded)

**PDF/A requires 100% font embedding** - no exceptions. This ensures visual consistency across all systems forever.

#### Ensuring Font Embedding with pdfLaTeX

```latex
% Recommended approach for pdfLaTeX
\usepackage[T1]{fontenc}    % Use Type 1 encoding
\usepackage{lmodern}        % Latin Modern fonts (always embed)
```

**Why this works:**
- Default Computer Modern fonts can be bitmap (Type 3) in older setups
- `lmodern` provides vector versions of Computer Modern
- `[T1]{fontenc}` ensures proper glyph encoding and embedding

#### Safe Font Choices (Always Embed Correctly)

```latex
% Latin Modern (Computer Modern clone, excellent embedding)
\usepackage{lmodern}

% Times-like fonts
\usepackage{mathptmx}        % Times + math
\usepackage{newtxtext,newtxmath}  % Better Times alternative

% Palatino
\usepackage{mathpazo}
\usepackage{newpxtext,newpxmath}  % Better Palatino alternative

% Source fonts
\usepackage{sourceserifpro}
\usepackage{sourcesanspro}
\usepackage{sourcecodepro}

% TeX Gyre fonts (modern, high-quality)
\usepackage{tgtermes}        % Times clone
\usepackage{tgpagella}       % Palatino clone
\usepackage{tgschola}        % Century Schoolbook clone
```

#### XeLaTeX/LuaLaTeX Font Embedding

```latex
% Compile with: xelatex thesis.tex or lualatex thesis.tex
\documentclass{article}
\usepackage{fontspec}

% Use any system font - automatically embedded
\setmainfont{Times New Roman}
\setsansfont{Arial}
\setmonofont{Courier New}

\begin{document}
All fonts are automatically embedded with XeLaTeX/LuaLaTeX.
\end{document}
```

**Advantages of XeLaTeX/LuaLaTeX:**
- Native Unicode support
- Access to any system-installed font (TrueType, OpenType)
- Automatic font embedding
- Better handling of international characters
- Modern font features (ligatures, small caps)

**Requirements:**
- Fonts must be installed on your system
- Fonts must have embeddable license permissions
- Use with `fontspec` package

### Color Space Requirements (No Device-Dependent Colors)

PDF/A prohibits device-dependent color spaces (RGB, CMYK without ICC profiles). The `pdfx` package handles this automatically by embedding ICC color profiles.

#### Automatic Color Conversion

```latex
\usepackage[a-2b]{pdfx}  % Automatically handles color profiles
\usepackage{xcolor}

% Define colors normally - pdfx converts them automatically
\definecolor{customblue}{RGB}{0,83,155}
\definecolor{accentred}{HTML}{C41E3A}
\definecolor{lightgray}{gray}{0.85}

\begin{document}
\textcolor{customblue}{This text uses device-independent color.}
\end{document}
```

**What pdfx does automatically:**
- Embeds sRGB IEC61966-2.1 color profile
- Converts all colors to device-independent color space
- Handles RGB, CMYK, and grayscale correctly
- Ensures consistent color reproduction

#### Manual Color Profile Specification

If you need a specific color profile:

```latex
% In your .xmpdata file:
\OutputIntent{sRGB IEC61966-2.1}

% Or for print (CMYK):
% \OutputIntent{Coated FOGRA39}
```

**Common output intents:**
- `sRGB IEC61966-2.1` - Standard RGB for screen/web
- `Adobe RGB (1998)` - Wider RGB gamut
- `Coated FOGRA39` - Standard European printing
- `U.S. Web Coated (SWOP) v2` - Standard US printing

### Example Preamble for PDF/A Thesis

Complete working example for a thesis submission:

#### thesis.tex

```latex
\documentclass[12pt,oneside]{book}

% ============================================
% PDF/A COMPLIANCE SETUP
% ============================================

% PDF/A-2b compliance (load early!)
\usepackage[a-2b]{pdfx}

% Font encoding and embedding
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[utf8]{inputenc}

% Language
\usepackage[english]{babel}

% ============================================
% GRAPHICS AND COLORS
% ============================================

\usepackage{graphicx}
\usepackage{xcolor}

% Accessible color definitions (WCAG AA compliant)
\definecolor{linkblue}{RGB}{0,51,160}    % 8.6:1 contrast ratio

% ============================================
% MATHEMATICS
% ============================================

\usepackage{amsmath,amssymb,amsthm}

% Define theorem environments
\newtheorem{theorem}{Theorem}[chapter]
\newtheorem{lemma}[theorem]{Lemma}
\newtheorem{proposition}[theorem]{Proposition}

% ============================================
% TABLES
% ============================================

\usepackage{booktabs}
\usepackage{array}

% ============================================
% BIBLIOGRAPHY
% ============================================

\usepackage[style=numeric,backend=biber,sorting=nyt]{biblatex}
\addbibresource{references.bib}

% ============================================
% HYPERLINKS AND BOOKMARKS
% ============================================

% hyperref is loaded automatically by pdfx
% Configure hyperref options:
\hypersetup{
    colorlinks=true,
    linkcolor=linkblue,
    citecolor=linkblue,
    urlcolor=linkblue,
    bookmarks=true,
    bookmarksopen=true,
    bookmarksnumbered=true,
    pdfstartview={FitH},
    pdfpagemode=UseOutlines,
}

% Better bookmarks
\usepackage{bookmark}

% ============================================
% DOCUMENT STRUCTURE
% ============================================

\setcounter{tocdepth}{3}        % TOC depth
\setcounter{secnumdepth}{3}     % Section numbering depth

\begin{document}

% ============================================
% FRONT MATTER
% ============================================

\frontmatter

\title{Advances in Machine Learning for Climate Prediction}
\author{Jane Elizabeth Smith}
\date{May 2024}

\maketitle

% Abstract
\begin{abstract}
This dissertation presents novel approaches to climate prediction
using deep learning techniques. We demonstrate significant improvements
in accuracy and computational efficiency.
\end{abstract}

% Table of contents
\tableofcontents
\listoffigures
\listoftables

% ============================================
% MAIN MATTER
% ============================================

\mainmatter

\chapter{Introduction}

This chapter introduces the research problem and motivation.

\section{Background}

Background information here.

\subsection{Climate Modeling}

Details about climate modeling.

\chapter{Related Work}

Literature review here.

\chapter{Methodology}

Our proposed approach.

\chapter{Experiments}

Experimental results and analysis.

\chapter{Conclusion}

Summary and future work.

% ============================================
% BACK MATTER
% ============================================

\backmatter

% Bibliography
\printbibliography[heading=bibintoc]

% Appendices (if needed)
\appendix
\chapter{Additional Results}

Supplementary material here.

\end{document}
```

#### thesis.xmpdata

Create this file in the same directory as `thesis.tex`:

```latex
% thesis.xmpdata - Metadata for PDF/A compliance

\Title{Advances in Machine Learning for Climate Prediction}
\Author{Jane Elizabeth Smith}
\Language{en-US}
\Subject{A dissertation submitted in partial fulfillment of the requirements for the degree of Doctor of Philosophy in Computer Science}
\Keywords{machine learning\sep climate prediction\sep deep learning\sep neural networks\sep time series forecasting}
\Publisher{Massachusetts Institute of Technology}
\PublicationType{Doctoral Thesis}
\Date{2024-05-15}
\Copyrighted{True}
\CopyrightOwner{Jane Elizabeth Smith}
\CopyrightYear{2024}
\Org{Department of Electrical Engineering and Computer Science}
\Producer{LaTeX with pdfx package}
\Contact{jane.smith@mit.edu}
```

**Critical metadata fields:**
- `\Title{}` - Full thesis title (appears in PDF properties)
- `\Author{}` - Your full name as it appears on title page
- `\Language{}` - ISO language code (en-US, en-GB, de-DE, etc.)
- `\Subject{}` - Brief description of the document
- `\Keywords{}` - Use `\sep` to separate keywords (not commas!)
- `\Date{}` - ISO format: YYYY-MM-DD
- `\Publisher{}` - Your university name
- `\Copyrighted{}` - True or False
- `\CopyrightOwner{}` - Copyright holder (usually you)

#### Compilation Commands

```bash
# Standard compilation
pdflatex thesis.tex
biber thesis           # or bibtex thesis
pdflatex thesis.tex    # Second pass for references
pdflatex thesis.tex    # Third pass for TOC/cross-refs

# Or use latexmk (recommended)
latexmk -pdf thesis.tex

# For XeLaTeX
latexmk -xelatex thesis.tex
```

---

## 2. PDF/UA (Universal Accessibility)

### Current State of `tagpdf` (Experimental, Expected Stable ~2027)

**PDF/UA** (PDF for Universal Accessibility, ISO 14289) is the international standard for accessible PDFs, requiring proper document structure and tagging for assistive technologies.

#### Current LaTeX Accessibility Landscape (2024-2025)

**The tagpdf package:**
- **Status**: Experimental, actively developed by the LaTeX Project
- **Expected stable release**: Approximately 2027
- **Current capabilities**: Basic tagging for standard document structures
- **Limitations**: Not production-ready for complex documents

**Important reality check:**
- Most thesis submissions currently **do not require** full PDF/UA compliance
- Universities typically require only PDF/A (archival format)
- Full PDF/UA compliance from LaTeX is still emerging technology
- Check your specific requirements before investing time in PDF/UA

#### Experimental tagpdf Usage

For those wanting to experiment with tagging:

```latex
\DocumentMetadata{
    lang=en-US,
    pdfversion=2.0,
    pdfstandard=ua-2,
    testphase={phase-III,math,table,title}
}
\documentclass{article}

\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{graphicx}

% tagpdf is loaded automatically with DocumentMetadata

\begin{document}

\title{Accessible Document Example}
\author{Author Name}
\maketitle

\section{Introduction}

This document has basic tagging support.

\begin{figure}[ht]
\centering
\includegraphics[width=0.6\textwidth]{chart.pdf}
\caption{Revenue by quarter}
\label{fig:revenue}
\end{figure}

\end{document}
```

**What works (as of 2024-2025):**
- Basic heading hierarchy (section, subsection, etc.)
- Paragraphs and text structure
- Simple lists (itemize, enumerate)
- Basic tables with clear structure
- Figures with captions
- Footnotes and citations

**What doesn't work well yet:**
- Complex tables with merged cells
- Advanced math tagging
- Multi-column layouts
- TikZ/PGF graphics tagging
- Some package combinations
- Complex float positioning

### What Tagged PDFs Mean

A **tagged PDF** contains a logical structure tree separate from the visual content. This structure defines:

**Document structure:**
- Semantic hierarchy (headings, paragraphs, lists)
- Reading order independent of visual layout
- Relationships between content elements
- Alternative descriptions for non-text content

**Benefits for users:**
- **Screen readers** can navigate by headings, skip to content
- **Text-to-speech** reads in logical order, not visual order
- **Reflow** for mobile devices and zooming
- **Content extraction** more reliable and semantic
- **Search** understands document structure

**Structure elements in PDF/UA:**

| PDF Tag | Purpose | LaTeX Equivalent |
|---------|---------|------------------|
| H1-H6 | Headings | `\section`, `\subsection`, etc. |
| P | Paragraph | Normal text blocks |
| L | List | `itemize`, `enumerate` |
| LI | List item | `\item` |
| Table | Table | `tabular` environment |
| TR | Table row | Table rows |
| TH | Table header | Bold header cells |
| TD | Table data | Regular cells |
| Figure | Figure/image | `\includegraphics` |
| Caption | Caption | `\caption{}` |
| Formula | Math | `$...$`, `\[...\]` |

### Basic Tagging with accessibility Package

The `accessibility` package provides minimal accessibility improvements without full tagging:

```latex
\usepackage{accessibility}

\begin{document}

% Provides some accessibility metadata hints
% but does NOT produce fully tagged PDFs

\section{Introduction}

The accessibility package adds basic metadata
but is NOT a substitute for full PDF/UA compliance.

\end{document}
```

**What it does:**
- Sets document language
- Adds basic metadata hints
- Improves hyperref compatibility
- Minor structural improvements

**What it doesn't do:**
- Full PDF/UA tagging
- Alternative text for images
- Complete structure tree
- Reading order definition

**Bottom line:** The `accessibility` package is better than nothing but far from full PDF/UA compliance.

### Alt Text for Figures: `\pdftooltip` and `\Description`

#### Method 1: Using pdfcomment for Tooltips

```latex
\usepackage{pdfcomment}
\usepackage{graphicx}

\begin{figure}[ht]
\centering
\pdftooltip{%
    \includegraphics[width=0.8\textwidth]{sales_chart.pdf}%
}{Bar chart showing monthly sales from January to December 2023.
Peak sales of $450K occurred in December, while the lowest sales
of $180K occurred in February. Overall trend shows 15% year-over-year
growth with seasonal peaks in Q4.}
\caption{Monthly sales figures for 2023}
\label{fig:sales}
\end{figure}
```

**Limitations:**
- Creates tooltip, not true PDF/UA alt text
- May not be read by all screen readers
- Better than nothing for PDF/A submissions

#### Method 2: Descriptive Captions (Practical Approach)

```latex
\begin{figure}[ht]
\centering
\includegraphics[width=0.9\textwidth]{system_architecture.pdf}
\caption{System architecture diagram showing three-tier design:
         client tier (web browsers and mobile apps) connects via
         HTTPS to application tier (load balancer distributing
         requests to three application servers running Node.js),
         which connects to data tier (PostgreSQL cluster with
         primary and two read replicas). Redis cache sits between
         application and database layers for performance.}
\label{fig:architecture}
\end{figure}
```

**Advantage:** Screen readers always read captions, so comprehensive captions provide context even without true alt text.

#### Method 3: Using tagpdf (Full Compliance)

```latex
\DocumentMetadata{
    lang=en-US,
    pdfstandard=ua-2,
    testphase={phase-III}
}
\documentclass{article}

\begin{document}

\begin{figure}[ht]
\centering
\tagstructbegin{tag=Figure}
\tagmcbegin{tag=Figure,alttext={Scatter plot showing positive
    correlation between training epochs (x-axis, 0-200) and
    model accuracy (y-axis, 60-95%). Accuracy increases rapidly
    until 100 epochs reaching 92%, then plateaus. Data points
    shown as blue circles with trend line in red.}}
\includegraphics[width=0.8\textwidth]{accuracy_plot.pdf}
\tagmcend
\tagstructend
\caption{Model accuracy versus training epochs}
\label{fig:accuracy}
\end{figure}

\end{document}
```

**Best practice:** This is the correct approach for true PDF/UA compliance, but requires tagpdf (experimental).

#### Guidelines for Writing Good Alt Text

**Principles:**
1. **Be concise but complete** - Typically 1-3 sentences
2. **Describe the content and purpose**, not appearance
3. **Include key data points** for charts and graphs
4. **Describe relationships** in diagrams
5. **Skip obvious information** already in caption or surrounding text
6. **Don't start with "Image of..."** - it's implied
7. **For decorative images**, mark as artifact (screen readers skip)

**Examples:**

❌ **Bad:** "A graph"
✅ **Good:** "Line graph showing exponential growth in user adoption from 100 users in January to 10,000 users in December"

❌ **Bad:** "Image of the system architecture diagram"
✅ **Good:** "Three-tier architecture with client layer, application layer containing load balancer and three servers, and database layer with primary database and two replicas"

❌ **Bad:** "This is a picture showing various colored bars"
✅ **Good:** "Bar chart comparing performance of five algorithms: Algorithm A scored 85%, B scored 91% (highest), C scored 78%, D scored 82%, and E scored 88%"

---

## 3. Accessible Document Design

### Color Contrast (WCAG 2.1 AA Minimum 4.5:1)

**WCAG 2.1 (Web Content Accessibility Guidelines)** defines minimum contrast ratios for accessible text:

#### WCAG AA Standards (Target This Level)

| Content Type | Minimum Contrast | Ratio |
|--------------|------------------|-------|
| Normal text (< 18pt) | 4.5:1 | AA |
| Large text (≥ 18pt or ≥ 14pt bold) | 3:1 | AA |
| UI components and graphics | 3:1 | AA |

#### WCAG AAA Standards (Enhanced)

| Content Type | Minimum Contrast | Ratio |
|--------------|------------------|-------|
| Normal text | 7:1 | AAA |
| Large text | 4.5:1 | AAA |

**Most organizations target WCAG AA (4.5:1 for normal text).**

#### Common Color Combinations and Contrast Ratios

```latex
\usepackage{xcolor}

% Excellent contrast (AAA level)
\definecolor{black}{RGB}{0,0,0}           % Black on white: 21:1
\definecolor{darkgray}{RGB}{51,51,51}     % on white: 12.6:1
\definecolor{darkblue}{RGB}{0,51,160}     % on white: 8.6:1

% Good contrast (AA level)
\definecolor{medgray}{RGB}{117,117,117}   % on white: 4.54:1 (just passes AA)

% Poor contrast (FAILS AA) - avoid
\definecolor{lightgray}{RGB}{180,180,180} % on white: 2.3:1 (FAILS)
\definecolor{lightblue}{RGB}{100,149,237} % on white: 3.4:1 (FAILS for normal text)
```

#### Accessible Color Palette for LaTeX Documents

```latex
\usepackage{xcolor}

% Text colors (all pass WCAG AA on white background)
\definecolor{textblack}{RGB}{0,0,0}           % 21:1
\definecolor{textdarkgray}{RGB}{51,51,51}     % 12.6:1
\definecolor{textblue}{RGB}{0,51,160}         % 8.6:1
\definecolor{textred}{RGB}{153,0,0}           % 6.1:1
\definecolor{textgreen}{RGB}{0,100,0}         % 5.3:1

% Paul Tol's colorblind-safe palette
\definecolor{tolblue}{RGB}{68,119,170}
\definecolor{tolcyan}{RGB}{102,204,238}
\definecolor{tolgreen}{RGB}{34,136,51}
\definecolor{tolyellow}{RGB}{204,187,68}
\definecolor{tolred}{RGB}{238,102,119}
\definecolor{tolpurple}{RGB}{170,51,119}
\definecolor{tolgrey}{RGB}{187,187,187}
```

#### Testing Color Contrast

**Online tools:**
- WebAIM Contrast Checker: https://webaim.org/resources/contrastchecker/
- Coolors Contrast Checker: https://coolors.co/contrast-checker
- Colour Contrast Analyzer: https://www.tpgi.com/color-contrast-checker/

**Testing your PDF:**
```bash
# Print in grayscale to test
lp -o ColorModel=Gray thesis.pdf

# Or convert to grayscale PDF
gs -sOutputFile=thesis_gray.pdf -sDEVICE=pdfwrite \
   -sColorConversionStrategy=Gray -dProcessColorModel=/DeviceGray \
   -dCompatibilityLevel=1.4 thesis.pdf
```

### Don't Use Color Alone to Convey Meaning

**The principle:** Information should be perceivable without color (for colorblind users and printed grayscale).

#### Bad Examples (Color-Only Information)

```latex
% DON'T DO THIS
In Figure~\ref{fig:results}, \textcolor{red}{red points}
represent errors and \textcolor{green}{green points}
represent successes.

% Also problematic:
See the \textcolor{blue}{blue line} for Method A and
\textcolor{red}{red line} for Method B.
```

**Problem:** Colorblind users (8% of men, 0.5% of women) cannot distinguish red/green.

#### Good Examples (Multiple Visual Cues)

```latex
% DO THIS INSTEAD
In Figure~\ref{fig:results}, errors are shown as red triangles (▲)
and successes are shown as green circles (●).

% Or:
Method A is shown as a solid blue line, while Method B is shown
as a dashed red line.
```

#### Implementing Redundant Encoding in Plots

```latex
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}

\begin{tikzpicture}
\begin{axis}[
    xlabel=Time (s),
    ylabel=Temperature (°C),
    legend pos=north west,
    width=0.8\textwidth,
]
% Method A: Blue + solid + circles
\addplot[color=blue, mark=*, thick] coordinates {
    (0,20) (1,25) (2,32) (3,41) (4,52)
};

% Method B: Red + dashed + squares
\addplot[color=red, mark=square*, dashed, thick] coordinates {
    (0,20) (1,23) (2,27) (3,33) (4,40)
};

\legend{Method A (solid, circles), Method B (dashed, squares)}
\end{axis}
\end{tikzpicture}
```

**Multiple distinguishing features:**
- **Color** (blue vs red)
- **Line style** (solid vs dashed)
- **Markers** (circles vs squares)
- **Text labels** in legend

### Meaningful Alt Text for Images

See [Section 2: Alt Text for Figures](#alt-text-for-figures-pdftooltip-and-description) for detailed implementation.

**Quick guidelines:**
- Describe what the image conveys, not what it looks like
- Include specific data values for charts
- Describe relationships in diagrams
- Keep it concise (1-3 sentences usually sufficient)
- More complex images can have longer descriptions in surrounding text

### Logical Reading Order

**Reading order** determines how screen readers traverse your document. LaTeX typically produces correct reading order for standard document structures.

#### Good Practices for Reading Order

```latex
% CORRECT: Logical hierarchy
\section{Methods}
\subsection{Data Collection}
Text about data collection appears here.

\subsection{Analysis}
Text about analysis appears here.

% Figure near its reference maintains reading order
\begin{figure}[ht]  % 'ht' = here or top
\centering
\includegraphics{diagram.pdf}
\caption{Data collection workflow}
\end{figure}
```

#### Avoid Reading Order Problems

```latex
% PROBLEMATIC: Manual positioning breaks reading order
\begin{textblock*}{5cm}(10cm,5cm)
This text will be out of reading order!
\end{textblock*}

% PROBLEMATIC: Figures far from references
The workflow is shown in Figure~\ref{fig:workflow}.

% ... 5 pages of text ...

\begin{figure}[p]  % 'p' = separate page
\includegraphics{workflow.pdf}
\caption{Workflow}
\label{fig:workflow}
\end{figure}
```

**Best practices:**
- Use semantic commands (`\section`, `\subsection`)
- Keep figures near their textual references
- Avoid manual positioning with `textpos` or TikZ overlays
- Don't use tables for layout (only for tabular data)
- Use `[ht]` or `[htbp]` float placement, avoid `[p]` when possible

### Table Headers with `\thead` or Accessibility Markup

#### Basic Accessible Table

```latex
\usepackage{booktabs}

\begin{table}[ht]
\centering
\caption{Experimental results comparing three methods}
\label{tab:results}
\begin{tabular}{lrrr}
\toprule
\textbf{Method} & \textbf{Accuracy (\%)} & \textbf{Precision} & \textbf{Recall} \\
\midrule
Method A        & 85.3 & 0.82 & 0.88 \\
Method B        & 91.2 & 0.89 & 0.93 \\
Method C        & 78.1 & 0.76 & 0.81 \\
\bottomrule
\end{tabular}
\end{table}
```

**Key elements:**
- `\caption{}` provides table context
- First row is clearly headers (bold text)
- `\toprule`, `\midrule`, `\bottomrule` for visual structure
- Avoid vertical lines (visual clutter)

#### Using makecell for Complex Headers

```latex
\usepackage{booktabs}
\usepackage{makecell}

\begin{table}[ht]
\centering
\caption{Performance metrics across datasets}
\label{tab:performance}
\begin{tabular}{lccc}
\toprule
\textbf{Dataset} & \thead{Accuracy\\(\%)} & \thead{F1\\Score} & \thead{Training\\Time (min)} \\
\midrule
ImageNet  & 92.5 & 0.91 & 120 \\
CIFAR-10  & 95.3 & 0.94 & 45 \\
MNIST     & 99.1 & 0.99 & 15 \\
\bottomrule
\end{tabular}
\end{table}
```

**The `\thead` command:**
- Creates multi-line headers
- Automatically centers text
- Maintains header semantics

#### Avoid Complex Merged Cells

```latex
% PROBLEMATIC: Complex merged cells confuse screen readers
\begin{tabular}{|l|c|c|c|c|}
\hline
\multirow{2}{*}{Method} & \multicolumn{2}{c|}{Dataset A} & \multicolumn{2}{c|}{Dataset B} \\
\cline{2-5}
& Acc & Prec & Acc & Prec \\
\hline
Method A & 0.85 & 0.82 & 0.87 & 0.84 \\
\hline
\end{tabular}

% BETTER: Simpler structure
\begin{tabular}{lcccc}
\toprule
\textbf{Method} & \textbf{A-Acc} & \textbf{A-Prec} & \textbf{B-Acc} & \textbf{B-Prec} \\
\midrule
Method A & 0.85 & 0.82 & 0.87 & 0.84 \\
\bottomrule
\end{tabular}
```

### List Structure Preservation

Use semantic list environments to maintain structure:

#### Unordered Lists

```latex
\begin{itemize}
    \item Machine learning algorithms show promise for climate prediction
    \item Deep learning models require significant computational resources
    \item Transfer learning can reduce training time substantially
\end{itemize}
```

#### Ordered Lists

```latex
\begin{enumerate}
    \item Collect and preprocess historical climate data
    \item Train neural network model on 80\% of data
    \item Validate model performance on remaining 20\%
    \item Deploy model for real-time prediction
\end{enumerate}
```

#### Description Lists

```latex
\begin{description}
    \item[PDF/A] ISO standard for long-term document archival,
                 requiring font embedding and color profiles
    \item[PDF/UA] ISO standard for universal accessibility,
                  requiring tagged content and alt text
    \item[PDF/X] ISO standard for print production,
                 ensuring consistent color reproduction
\end{description}
```

**Never do this:**

```latex
% BAD: Manual list formatting loses semantic structure
1. First item\\
2. Second item\\
3. Third item\\

% BAD: Using tables to fake lists
\begin{tabular}{ll}
$\bullet$ & First item \\
$\bullet$ & Second item \\
\end{tabular}
```

---

---

## 4–6. Font Embedding, Metadata & Validation Tools

Continued in [accessibility-guide-part2.md](accessibility-guide-part2.md) (Sections 4–6, Summary Checklist, and Additional Resources).

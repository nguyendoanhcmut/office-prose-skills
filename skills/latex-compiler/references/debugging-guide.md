# LaTeX Debugging & Error Resolution Guide

A comprehensive guide to understanding, diagnosing, and fixing LaTeX compilation errors.

## Table of Contents

1. [Reading LaTeX Error Messages](#1-reading-latex-error-messages)
2. [The 20 Most Common Errors](#2-the-20-most-common-errors-with-fixes)
3. [Reading the .log File](#3-reading-the-log-file)
4. [Debugging Strategies](#4-debugging-strategies)
5. [Common Silent Failures](debugging-guide-part2.md#5-common-silent-failures-no-error-wrong-output)
6. [Package Conflicts & Resolution](debugging-guide-part2.md#6-package-conflicts--resolution)
7. [Quick Reference: Error → Solution Table](debugging-guide-part2.md#7-quick-reference-error--solution-table)
8. [Tool-Assisted Debugging](debugging-guide-part2.md#8-tool-assisted-debugging)

---

## 1. Reading LaTeX Error Messages

### Error Message Anatomy

LaTeX error messages follow a consistent structure. Understanding this structure is critical for quick debugging.

```
! LaTeX Error: Environment theorem undefined.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...

l.42 \begin{theorem}

?
```

**The 3 Most Important Lines:**

1. **Line 1** (starts with `!`): The error type and brief description
   - `! LaTeX Error:` = LaTeX-level error
   - `! Undefined control sequence` = TeX-level error
   - `! Package foo Error:` = Package-specific error

2. **Line starting with `l.`**: The line number where LaTeX detected the error
   - `l.42` means line 42 in your source file
   - The actual mistake may be on a previous line (missing `}`, etc.)

3. **The context lines**: Show what LaTeX was processing when it failed
   - Text before the line break is what LaTeX successfully processed
   - Text after shows what's left to process

### Error vs Warning vs Emergency Stop

**Error (`! Error`)**: Compilation stopped, must be fixed
- LaTeX cannot continue
- You get the `?` prompt (can type `x` to exit)
- Produces no PDF, or PDF stops at error location

**Warning (no `!`)**: Compilation continues, should investigate
```
LaTeX Warning: Reference `fig:missing' on page 1 undefined.
```
- PDF is produced but may have issues
- Often indicates undefined references, bad citations, or overfull boxes

**Emergency Stop**:
```
!  ==> Fatal error occurred, no output PDF file produced!
```
- Unrecoverable error (often syntax or file system)
- Usually preceded by other errors showing the root cause

**Compilation Tip**: Always fix errors from **top to bottom**. One early error can cascade into dozens of false errors below it.

---

## 2. The 20 Most Common Errors (with fixes)

### 1. `! Undefined control sequence`

**Error text:**
```
! Undefined control sequence.
l.15 \theorem
            {Pythagorean Theorem}
```

**Cause**: Using a command that doesn't exist. Common reasons:
- Typo in command name
- Missing `\usepackage{...}` to define the command
- Using underscore `_` in text mode (should be `\_`)

**Fix:**
```latex
% Wrong:
\theorem{Pythagorean Theorem}
The file is named data_file.txt

% Right:
\begin{theorem}  % Or load a package that defines \theorem
Pythagorean Theorem
\end{theorem}

The file is named data\_file.txt  % Escape underscores
```

### 2. `! Missing $ inserted`

**Error text:**
```
! Missing $ inserted.
<inserted text>
                $
l.23 The complexity is O(n^2
                            ) for this algorithm.
```

**Cause**: Using math-mode commands (`^`, `_`, `\alpha`, etc.) in text mode without `$...$`.

**Fix:**
```latex
% Wrong:
The complexity is O(n^2) for this algorithm.

% Right:
The complexity is $O(n^2)$ for this algorithm.

% Also wrong:
\alpha is the learning rate

% Right:
$\alpha$ is the learning rate
```

### 3. `! Missing \begin{document}`

**Error text:**
```
! LaTeX Error: Missing \begin{document}.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...
l.6 S
     ome text before document begins
```

**Cause**: Text or commands that produce output before `\begin{document}`.

**Fix:**
```latex
% Wrong:
\documentclass{article}
\usepackage{graphicx}
Some text here  % This causes the error

\begin{document}
...

% Right:
\documentclass{article}
\usepackage{graphicx}
% Only preamble commands allowed here

\begin{document}
Some text here  % Text goes after \begin{document}
```

### 4. `! LaTeX Error: Environment X undefined`

**Error text:**
```
! LaTeX Error: Environment algorithm undefined.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...

l.45 \begin{algorithm}
```

**Cause**: Using an environment without loading the package that defines it.

**Fix:**
```latex
% Wrong:
\documentclass{article}
\begin{document}
\begin{algorithm}  % Error: algorithm undefined
...
\end{algorithm}

% Right:
\documentclass{article}
\usepackage{algorithm}  % Load the package
\usepackage{algpseudocode}
\begin{document}
\begin{algorithm}
...
\end{algorithm}
```

**Common environment → package mappings:**
- `algorithm` → `\usepackage{algorithm}`
- `lstlisting` → `\usepackage{listings}`
- `tikzpicture` → `\usepackage{tikz}`
- `align` → `\usepackage{amsmath}`
- `theorem` → `\usepackage{amsthm}` (or define manually)

### 5. `! Extra alignment tab character &`

**Error text:**
```
! Extra alignment tab character &.
l.12 a & b & c & d & e
                      &
```

**Cause**: Using more `&` than columns defined in table/matrix preamble.

**Fix:**
```latex
% Wrong:
\begin{tabular}{ccc}  % Only 3 columns defined
a & b & c & d & e     % But 5 columns used
\end{tabular}

% Right:
\begin{tabular}{ccccc}  % 5 columns defined
a & b & c & d & e       % 5 columns used
\end{tabular}

% Or for matrices:
% Wrong:
\begin{bmatrix}
1 & 2 & 3 & 4  % 4 columns
\end{bmatrix}

% Right:
\begin{bmatrix}
1 & 2 & 3 & 4  % Matrices infer column count from first row
\end{bmatrix}
```

### 6. `! Misplaced alignment tab character &`

**Error text:**
```
! Misplaced alignment tab character &.
l.8 In this equation, x &
                         = 5
```

**Cause**: Using `&` outside a table, matrix, or alignment environment.

**Fix:**
```latex
% Wrong:
In this equation, x & = 5

% Right:
In this equation, $x = 5$

% If you need alignment, use an alignment environment:
\begin{align}
x &= 5 \\
y &= 10
\end{align}
```

### 7. `! Missing number, treated as zero`

**Error text:**
```
! Missing number, treated as zero.
<to be read again>
                   \vspace
l.25 \includegraphics[width=\textwidth
                                       ]{image.pdf}
```

**Cause**: Incomplete or malformed dimension/number specification, often a typo or missing `=`.

**Fix:**
```latex
% Wrong:
\includegraphics[width\textwidth]{image.pdf}  % Missing =
\vspace{3}  % Missing unit

% Right:
\includegraphics[width=\textwidth]{image.pdf}
\vspace{3cm}  % or 3pt, 3em, etc.

% Wrong:
\parbox{5}{text}

% Right:
\parbox{5cm}{text}
```

### 8. `! Illegal unit of measure`

**Error text:**
```
! Illegal unit of measure (pt inserted).
<to be read again>
                   }
l.30 \rule{3}{
            0.4pt}
```

**Cause**: Length command missing a unit (pt, cm, mm, em, ex, etc.).

**Fix:**
```latex
% Wrong:
\rule{3}{0.4pt}  % First dimension missing unit
\hspace{10}

% Right:
\rule{3cm}{0.4pt}
\hspace{10pt}

% Valid units:
% pt (point), cm, mm, in (inch), em (width of 'M'), ex (height of 'x')
% Also: \textwidth, \linewidth, \textheight, etc.
```

### 9. `! Too many }'s` or `! Too many {'s`

**Error text:**
```
! Too many }'s.
l.67 \textbf{This is bold}}

```

**Cause**: Unbalanced braces – more closing `}` than opening `{`, or vice versa.

**Fix:**
```latex
% Wrong:
\textbf{This is bold}}  % Extra }

% Right:
\textbf{This is bold}

% Wrong:
\frac{x{y+1}  % Missing }

% Right:
\frac{x}{y+1}

% Debugging tip: Use an editor with brace matching
% Count { and } on the problem line and surrounding lines
```

**Finding unbalanced braces:**
- Use editor's "Go to matching bracket" feature
- Comment out sections to isolate the problem
- Count: for every `{` there must be a matching `}`

### 10. `! File X not found`

**Error text:**
```
! LaTeX Error: File `image.png' not found.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...

l.45 \includegraphics{image.png}
```

**Cause**: Referenced file doesn't exist or path is incorrect.

**Fix:**
```latex
% Check:
% 1. File exists and name is spelled correctly (case-sensitive on Linux)
% 2. File is in correct directory relative to .tex file
% 3. File extension is correct

% Wrong (if file is in images/ subdirectory):
\includegraphics{logo.pdf}

% Right:
\includegraphics{images/logo.pdf}

% Or use relative paths:
\graphicspath{{./images/}{./figures/}}
\includegraphics{logo.pdf}  % Now searches in images/ and figures/

% For \input or \include:
% Wrong:
\input{chapter1}  % If file is chapter1.tex

% Right:
\input{chapter1.tex}  % Specify extension for clarity
```

### 11. `! LaTeX Error: \begin{X} on input line Y ended by \end{Z}`

**Error text:**
```
! LaTeX Error: \begin{itemize} on input line 12 ended by \end{enumerate}.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...

l.15 \end{enumerate}
```

**Cause**: Mismatched environment names or improper nesting.

**Fix:**
```latex
% Wrong:
\begin{itemize}
\item First
\item Second
\end{enumerate}  % Should be \end{itemize}

% Right:
\begin{itemize}
\item First
\item Second
\end{itemize}

% Wrong (improper nesting):
\begin{equation}
\begin{itemize}  % Can't put itemize inside equation
\item x = 5
\end{itemize}
\end{equation}

% Right:
\begin{itemize}
\item $x = 5$
\end{itemize}
```

### 12. `! Package hyperref Error: Wrong DVI mode driver option`

**Error text:**
```
! Package hyperref Error: Wrong DVI mode driver option `dvips',
(hyperref)                because pdfTeX is running in PDF mode.
```

**Cause**: Loading hyperref with driver options that conflict with compilation mode.

**Fix:**
```latex
% Wrong (when using pdflatex):
\usepackage[dvips]{hyperref}

% Right (let hyperref auto-detect):
\usepackage{hyperref}

% If you must specify:
\usepackage[pdftex]{hyperref}  % For pdflatex
\usepackage[xetex]{hyperref}   % For xelatex
\usepackage[luatex]{hyperref}  % For lualatex

% Best practice: Never specify driver unless absolutely necessary
\usepackage{hyperref}  % Auto-detects correctly
```

### 13. `! Overfull \hbox`

**Error text:**
```
Overfull \hbox (15.23pt too wide) in paragraph at lines 34--36
```

**Cause**: Content exceeds the line width (margin). Not technically an error, but indicates formatting issues. Common with:
- URLs or long unbreakable strings
- Wide tables or figures
- Code listings

**Fix:**
```latex
% Wrong:
This is a very long URL: https://www.example.com/very/long/path/to/resource/file.pdf

% Right:
\usepackage{hyperref}
\usepackage{url}
This is a very long URL: \url{https://www.example.com/very/long/path/to/resource/file.pdf}

% For tables:
% Wrong:
\begin{tabular}{llllll}
Very Long Column Header & Another Long Header & ...
\end{tabular}

% Right:
\begin{tabular}{p{2cm}p{2cm}p{2cm}}  % Fixed-width columns
\small  % Smaller font
Very Long Column Header & Another Long Header & ...
\end{tabular}

% Or use tabularx:
\usepackage{tabularx}
\begin{tabularx}{\textwidth}{XXX}  % Auto-width columns
...
\end{tabularx}

% For code:
\usepackage{listings}
\lstset{breaklines=true}  % Auto-wrap long lines
```

### 14. `! LaTeX Error: Option clash for package X`

**Error text:**
```
! LaTeX Error: Option clash for package graphicx.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...

l.5 \usepackage[draft]{graphicx}
```

**Cause**: Package loaded twice with different options.

**Fix:**
```latex
% Wrong:
\usepackage{graphicx}
\usepackage[draft]{graphicx}  % Loaded again with different options

% Right - Method 1: Use same options everywhere
\usepackage[draft]{graphicx}

% Right - Method 2: Use \PassOptionsToPackage before \documentclass
\PassOptionsToPackage{draft}{graphicx}
\documentclass{article}
\usepackage{graphicx}

% Right - Method 3: Load once with all options
\usepackage[draft,final]{graphicx}  % Last option wins

% Common with document classes that auto-load packages:
% Wrong:
\documentclass{article}  % Loads graphicx internally
\usepackage[draft]{graphicx}  % Option clash

% Right:
\PassOptionsToPackage{draft}{graphicx}
\documentclass{article}
```

### 15. `! Capacity exceeded, sorry`

**Error text:**
```
! TeX capacity exceeded, sorry [input stack size=5000].
```

**Cause**: Infinite loop, recursive macro, or massive data structure (huge table, deeply nested lists).

**Fix:**
```latex
% Common cause: recursive definition
% Wrong:
\newcommand{\foo}{\foo bar}  % Calls itself infinitely

% Right:
\newcommand{\foo}{bar}

% For huge tables, split into multiple smaller tables or use longtable:
\usepackage{longtable}
\begin{longtable}{lll}
% Very long table that spans multiple pages
...
\end{longtable}

% If the problem is legitimate (very complex document):
% Increase capacity (in latexmk, pdflatex, etc.):
% pdflatex -extra-mem-top=10000000 document.tex

% Or add to document:
% !TEX parameter = -extra-mem-top=10000000
```

### 16. `! Dimension too large`

**Error text:**
```
! Dimension too large.
<recently read> \pgf@x

l.123 \end{tikzpicture}
```

**Cause**: Coordinate or dimension exceeds TeX's maximum (~575cm or ~16383pt). Common in:
- TikZ with huge coordinates
- pgfplots with extreme data values
- Image scaling with huge factors

**Fix:**
```latex
% Wrong:
\begin{tikzpicture}
\draw (0,0) -- (100000,100000);  % Coordinates too large
\end{tikzpicture}

% Right - scale down:
\begin{tikzpicture}[scale=0.001]
\draw (0,0) -- (100000,100000);
\end{tikzpicture}

% For pgfplots:
\begin{tikzpicture}
\begin{axis}[
  xmin=0, xmax=1e6,
  ymin=0, ymax=1e6,
  scaled ticks=true,  % Use scientific notation
  tick label style={/pgf/number format/sci}
]
\addplot coordinates {(0,0) (1e6,1e6)};
\end{axis}
\end{tikzpicture}

% For images:
% Wrong:
\includegraphics[width=100\textwidth]{image.pdf}  % 100x too large

% Right:
\includegraphics[width=\textwidth]{image.pdf}
```

### 17. `Runaway argument?`

**Error text:**
```
Runaway argument?
{This is the start of a caption but there's no closing brace
! Paragraph ended before \caption was complete.
<to be read again>
                   \par
l.89
```

**Cause**: Missing closing brace `}` in command argument. LaTeX keeps reading, looking for the `}`, until it hits something incompatible (like `\par` or end of file).

**Fix:**
```latex
% Wrong:
\caption{This is a very long caption that explains the figure
and continues for several lines but forgot the closing brace

% Right:
\caption{This is a very long caption that explains the figure
and continues for several lines with proper closing}

% Wrong:
\section{Introduction  % Missing }

% Right:
\section{Introduction}

% Debugging: Look at the line mentioned in the error and search UPWARD
% for the command with the unclosed brace
```

### 18. `! LaTeX Error: Not in outer par mode`

**Error text:**
```
! LaTeX Error: Not in outer par mode.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...

l.56 \begin{figure}
```

**Cause**: Trying to use a float (`figure`, `table`) inside another float or in a restricted environment (minipage, parbox, etc.).

**Fix:**
```latex
% Wrong:
\begin{figure}
  \begin{figure}  % Can't nest figures
    \includegraphics{inner.pdf}
  \end{figure}
  \caption{Outer figure}
\end{figure}

% Right - use subfigures:
\usepackage{subcaption}
\begin{figure}
  \begin{subfigure}{0.45\textwidth}
    \includegraphics[width=\textwidth]{img1.pdf}
    \caption{First image}
  \end{subfigure}
  \hfill
  \begin{subfigure}{0.45\textwidth}
    \includegraphics[width=\textwidth]{img2.pdf}
    \caption{Second image}
  \end{subfigure}
  \caption{Combined figure}
\end{figure}

% Wrong:
\parbox{5cm}{
  \begin{table}  % Can't use float in parbox
  ...
  \end{table}
}

% Right - don't use float environment:
\parbox{5cm}{
  \captionof{table}{My table}  % Requires caption package
  \begin{tabular}{ll}
  ...
  \end{tabular}
}
```

### 19. `! LaTeX Error: Unknown float option 'H'`

**Error text:**
```
! LaTeX Error: Unknown float option `H'.

See the LaTeX manual or LaTeX Companion for explanation.
Type  H <return>  for immediate help.
 ...

l.23 \begin{figure}[H]
```

**Cause**: Using `[H]` placement specifier without loading the `float` package.

**Fix:**
```latex
% Wrong:
\documentclass{article}
\begin{document}
\begin{figure}[H]  % H undefined
\includegraphics{img.pdf}
\end{figure}

% Right:
\documentclass{article}
\usepackage{float}  % Provides [H] option
\begin{document}
\begin{figure}[H]  % "Place HERE, not floating"
\includegraphics{img.pdf}
\end{figure}

% Note: Standard options (no package needed):
% [h] = here if possible
% [t] = top of page
% [b] = bottom of page
% [p] = separate page of floats
% [!] = ignore internal float parameters
% [H] = HERE (requires float package, NOT a float anymore)
```

### 20. `! Package inputenc Error: Unicode character X`

**Error text:**
```
! Package inputenc Error: Unicode char \u8:− not set up for use with LaTeX.

See the inputenc package documentation for explanation.
Type  H <return>  for immediate help.
 ...

l.45 The result is x − y
```

**Cause**: Non-ASCII Unicode character in source that isn't handled by current encoding setup. Common with:
- Copy-pasted text from PDFs/websites (em-dash, smart quotes, etc.)
- Math symbols typed directly (−, ×, ≠, etc.)

**Fix:**
```latex
% Method 1: Use XeLaTeX or LuaLaTeX (recommended for Unicode)
% Compile with: xelatex document.tex
\documentclass{article}
\usepackage{fontspec}  % For XeLaTeX/LuaLaTeX
\begin{document}
The result is x − y  % Unicode minus works
\end{document}

% Method 2: Replace Unicode with LaTeX commands (for pdflatex)
% Wrong:
The result is x − y  % Unicode minus

% Right:
The result is x -- y  % En-dash
The result is $x - y$  % Math minus

% Common replacements:
% "smart quotes" → ``smart quotes''
% — (em-dash) → ---
% – (en-dash) → --
% … (ellipsis) → \ldots
% × → $\times$
% ÷ → $\div$
% ≠ → $\neq$

% Method 3: Configure inputenc for specific characters
\documentclass{article}
\usepackage[utf8]{inputenc}
\usepackage{newunicodechar}
\newunicodechar{−}{\text{-}}  % Map Unicode minus to hyphen
\begin{document}
The result is x − y
\end{document}
```

---

## 3. Reading the .log File

### Where to Find It

The `.log` file is created in the same directory as your `.tex` file:
- For `document.tex`, look for `document.log`
- Contains complete compilation output
- Not deleted on successful compilation (unlike `.aux`, `.out`, etc., in some setups)

### Key Patterns to Search For

**Search for errors:**
```bash
grep "^!" document.log
```

**Lines starting with `!` indicate errors:**
```
! Undefined control sequence.
! LaTeX Error: Environment 'theorem' undefined.
! Package hyperref Error: Wrong DVI mode driver option
```

**Search for warnings:**
```bash
grep -i "warning" document.log
```

**Common warnings:**
```
LaTeX Warning: Reference `eq:missing' on page 2 undefined.
LaTeX Warning: There were undefined references.
LaTeX Warning: Label `fig:duplicate' multiply defined.
Package hyperref Warning: Token not allowed in a PDF string
```

**Search for overfull/underfull boxes:**
```bash
grep -E "Overfull|Underfull" document.log
```

```
Overfull \hbox (15.23pt too wide) in paragraph at lines 34--36
Underfull \hbox (badness 10000) in paragraph at lines 67--68
```

### Understanding Pass-by-Pass Output

LaTeX often compiles in multiple passes. The log shows each pass:

```
**First pass:**
...
LaTeX Warning: Reference `sec:intro' on page 1 undefined on input line 23.
...

**Second pass:**
...
LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right.
```

**Why multiple passes?**
- Pass 1: LaTeX doesn't know page numbers yet, so all `\ref` are `??`
- Pass 2: Uses `.aux` file from Pass 1 to resolve references
- Pass 3 (if needed): Resolves any changes from Pass 2

**Automation**: Use `latexmk` to automatically run enough passes:
```bash
latexmk -pdf document.tex
```

### Using grep for Quick Debugging

```bash
# Find all errors:
grep -n "^!" document.log

# Find specific error type:
grep -n "Undefined control sequence" document.log

# Find all warnings and errors:
grep -n -E "^!|Warning" document.log

# Find overfull boxes with context:
grep -n -A 2 "Overfull" document.log

# Find which packages were loaded:
grep "Package:" document.log | head -20

# Find file list (helpful for debugging missing packages):
grep -A 100 "\\*File List\\*" document.log
```

### Log File Structure

Typical sections in order:

1. **Header**: LaTeX version, format
2. **File loading**: Document class, packages
3. **Compilation**: Main document processing
   - Page numbers shown as `[1] [2] [3]`
   - Warnings/errors interspersed
4. **File list**: `\listfiles` output (if enabled)
5. **Summary**: Page count, warnings count

**Example useful section (file list):**
```
 *File List*
 article.cls    2021/10/04 v1.4n Standard LaTeX document class
  size10.clo    2021/10/04 v1.4n Standard LaTeX file (size option)
graphicx.sty    2021/09/16 v1.2d Enhanced LaTeX Graphics (DPC,SPQR)
  amsmath.sty    2021/10/15 v2.17l AMS math features
 ***********
```

Use `\listfiles` in preamble to ensure this section is generated.

---

## 4. Debugging Strategies

### Binary Search: Comment Out Half

When you have a large document with an error but can't locate it:

```latex
% 1. Start with the full document:
\begin{document}
Section 1 content...
Section 2 content...
Section 3 content...
Section 4 content...
Section 5 content...
Section 6 content...
\end{document}

% 2. Comment out the second half:
\begin{document}
Section 1 content...
Section 2 content...
Section 3 content...
% Section 4 content...
% Section 5 content...
% Section 6 content...
\end{document}

% 3. Compile:
%    - If error persists: error is in first half (Sections 1-3)
%    - If error gone: error is in second half (Sections 4-6)

% 4. Repeat: comment out half of the problematic half
%    Continue until you isolate the exact problematic line
```

**Pro tip**: Use `\include{chapter1}` for chapters, then comment out entire chapters quickly:
```latex
% \include{chapter1}  % Error not here
% \include{chapter2}  % Error not here
\include{chapter3}    % Error is here!
% \include{chapter4}
```

### Using `\listfiles`

Add to preamble to log all loaded files and versions:

```latex
\listfiles
\documentclass{article}
\usepackage{amsmath}
...
```

**Output in .log file:**
```
 *File List*
 article.cls    2021/10/04 v1.4n Standard LaTeX document class
  amsmath.sty    2021/10/15 v2.17l AMS math features
```

**Use this to:**
- Verify correct package versions
- Check if a package is actually loaded
- Debug "works on my machine" issues (version differences)

### Minimal Working Example (MWE) Technique

Reduce your document to the smallest possible example that reproduces the error:

```latex
% Start with this template:
\documentclass{article}
\usepackage{amsmath}  % Only packages needed for error
\begin{document}

% Minimal content that shows the error
$$
x = \frac{1}{0}  % If this causes error
$$

\end{document}
```

**Why create an MWE?**
- Eliminates irrelevant code that might be confusing
- Makes it clear which package causes the issue
- Easier to get help on Stack Exchange (MWEs are required)
- Forces you to understand the problem

**How to create MWE:**
1. Copy your document to `mwe.tex`
2. Delete everything not related to error
3. Remove unnecessary packages one by one
4. Compile after each change
5. Stop when it's as small as possible but still shows error

### Using Tracing Commands

LaTeX provides debugging output commands:

```latex
% Show every macro expansion (VERY verbose):
\tracingmacros=1
\badcommand{test}
\tracingmacros=0  % Turn off after problematic section

% Show command execution:
\tracingcommands=1
...
\tracingcommands=0

% Show online activity (paragraph building, page breaking):
\tracingonline=1
```

**Output appears in .log file**. Warning: Creates massive output. Only use on small sections:

```latex
\documentclass{article}
\begin{document}

Normal content here...

% Isolate problematic section:
\tracingmacros=1
This section has an error somewhere...
\tracingmacros=0

More normal content...
\end{document}
```

### Using `draft` Mode for Faster Compilation

Speed up compilation while debugging:

```latex
\documentclass[draft]{article}  % Draft mode
```

**Draft mode effects:**
- Images shown as boxes (not loaded)
- Overfull boxes marked with black rectangle
- Some packages disable features (faster compilation)

**When to use:**
- Debugging text/structure (don't need images)
- Working on large documents with many figures
- Checking overfull/underfull boxes (easier to see)

**Switch to final for submission:**
```latex
\documentclass[final]{article}  % Or just omit [draft]
```

### Interactive Debugging at the `?` Prompt

When compilation stops with `?`, you can type commands:

```
! Undefined control sequence.
l.42 \badcommand

?
```

**Useful responses:**
- `h` - Help (explains error)
- `x` - Exit (quit compilation immediately)
- `q` - Quiet mode (continue but suppress errors)
- `r` - Run without stopping (continue despite errors)
- `i` - Insert (type replacement text)
- `e` - Edit (some systems open editor at error line)

**Example:**
```
? i
insert> \newcommand  % Type correction
? x  % Then exit to fix in source file
```

**In practice**: Most users type `x` immediately and fix the source file.

### Using Editor Integration

Modern editors show errors inline:

**VS Code** (with LaTeX Workshop):
- Errors appear as red squiggles
- Hover for error message
- Click to jump to line in .log

**Vim** (with vimtex):
- `:VimtexErrors` to open quickfix window
- Jump between errors with `:cn` / `:cp`

**Emacs** (with AUCTeX):
- `C-c `` to jump to next error
- Error descriptions shown in minibuffer

**Configure your editor** for LaTeX to save significant debugging time.

---

---

## 5–9. Silent Failures, Package Conflicts, Quick Reference & Tool-Assisted Debugging

Continued in [debugging-guide-part2.md](debugging-guide-part2.md) (Sections 5–9, Final Tips, and Resources).

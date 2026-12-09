# LaTeX Debugging & Error Resolution Guide (Part 2: Silent Failures, Package Conflicts & Tool-Assisted Debugging)

Continued from [debugging-guide.md](debugging-guide.md) (Sections 1–4).

## 5. Common Silent Failures (No Error, Wrong Output)

### Angle Brackets Showing as Inverted Question Marks

**Symptom:**
```
You write: <HTML>
You see in PDF: ¡HTML¿
```

**Cause**: Default font encoding (OT1) doesn't include `<` and `>`.

**Fix:**
```latex
% Add to preamble:
\usepackage[T1]{fontenc}

% Now < and > work correctly:
\begin{document}
The HTML tag <div> is used for divisions.
\end{document}
```

**Why**: OT1 encoding is optimized for English and lacks many characters. T1 encoding includes full Western character set.

### Missing Bibliography Entries (But No Error)

**Symptom:**
```latex
\cite{Smith2020}  % Shows as [?] in PDF, no error
```

**Cause**: Bibliography entry not in `.bib` file, or BibTeX not run.

**Fix:**

```latex
% 1. Verify entry exists in references.bib:
@article{Smith2020,
  author = {Smith, John},
  title = {Great Paper},
  year = {2020}
}

% 2. Ensure compilation sequence:
pdflatex document.tex    % First pass
bibtex document          % Process bibliography
pdflatex document.tex    # Resolve citations
pdflatex document.tex    # Resolve references

% Or use latexmk:
latexmk -pdf document.tex  # Does everything automatically

% 3. Check .bib file is referenced:
\bibliography{references}  % For BibTeX
% OR
\addbibresource{references.bib}  % For BibLaTeX
```

**Check .blg file** for BibTeX warnings:
```bash
cat document.blg
```

Look for:
```
Warning--I didn't find a database entry for "Smith2020"
```

### Figures Appearing in Wrong Position

**Symptom**: Figure appears on page 5 when you defined it on page 2.

**Cause**: This is intentional! LaTeX floats figures to optimal positions.

**Fix (if you really want to force position):**

```latex
% Option 1: Use [h] to prefer "here"
\begin{figure}[h]
\includegraphics{img.pdf}
\caption{My image}
\end{figure}

% Option 2: Use [H] to force "HERE" (requires float package)
\usepackage{float}
\begin{figure}[H]  % "HERE, not floating"
\includegraphics{img.pdf}
\caption{My image}
\end{figure}

% Option 3: Increase float placement tolerance
\renewcommand{\topfraction}{0.85}  % Allow up to 85% of page for top floats
\renewcommand{\textfraction}{0.1}  % Require only 10% text per page

% Option 4: Use \FloatBarrier to prevent floats crossing points
\usepackage{placeins}
\section{Introduction}
Content with figures...
\FloatBarrier  % Flush all pending floats before next section
\section{Methods}
```

**Best practice**: Let LaTeX position floats, and use `\ref{fig:label}` to refer to them by number, not position.

### Package Silently Overriding Another Package

**Symptom**: You load two packages that define the same command, and one silently wins.

**Example:**
```latex
\usepackage{algorithm}
\usepackage{algorithm2e}  % Redefines 'algorithm' environment
```

**How to detect:**

```bash
# Check log for "redefined" warnings:
grep -i "redefined" document.log
```

**Fix**: Only load compatible packages, or load in correct order:

```latex
% Check documentation for compatibility
% Usually mentioned in package docs

% If both needed, sometimes renaming works:
\usepackage{algorithm2e}
\renewcommand{\algorithm}{algorithmtwo}  % Rename to avoid clash
```

### Font Substitution Warnings

**Symptom**: Log file shows:
```
LaTeX Font Warning: Font shape `OT1/cmr/m/n' in size <142.26378> not available
(Font)              size <24.88> substituted on input line 10.
```

**Cause**: Requesting font size that doesn't exist; LaTeX substitutes closest available size.

**Fix:**

```latex
% For vector fonts (Type1, TrueType), this is usually fine
% But for bitmap fonts, can look pixelated

% Option 1: Use scalable fonts
\usepackage{lmodern}  % Latin Modern (scalable version of Computer Modern)

% Option 2: Use different font package
\usepackage{times}    % Times Roman
\usepackage{helvet}   % Helvetica
\usepackage{mathptmx} % Times with math support

% Option 3: Ignore if output looks fine
% Substitution warnings are usually harmless
```

---

## 6. Package Conflicts & Resolution

### Common Conflicting Pairs

| Package 1 | Package 2 | Issue | Solution |
|-----------|-----------|-------|----------|
| `hyperref` | Most packages | `hyperref` redefines many internals | Load `hyperref` **last** |
| `amsmath` | `empheq` | `empheq` extends `amsmath` | Load `empheq` after `amsmath` |
| `graphicx` | `color` | Both provide color support | Use only `graphicx` (includes color) |
| `algorithm` | `algorithm2e` | Both define `algorithm` environment | Use only one |
| `enumerate` | `enumitem` | Both customize lists | Use only `enumitem` (more powerful) |
| `caption` | Document classes (KOMA, memoir) | Class has own caption style | Load `caption` with `compatibility` option |
| `subfigure` | `subfig` | Both provide subfigures | Use only `subfig` or `subcaption` (newer) |
| `natbib` | `biblatex` | Different bibliography systems | Use only one |

### Load Order Matters

**General rule**: Specific → General → Hyperref

```latex
% GOOD LOAD ORDER:
\documentclass{article}

% 1. Font and encoding
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}

% 2. Math packages (order matters)
\usepackage{amsmath}   % First
\usepackage{amssymb}   % After amsmath
\usepackage{amsthm}    % After amsmath

% 3. Graphics
\usepackage{graphicx}
\usepackage{tikz}

% 4. Tables
\usepackage{booktabs}
\usepackage{array}

% 5. Bibliography (if using natbib)
\usepackage{natbib}

% 6. Floats and captions
\usepackage{float}
\usepackage{caption}
\usepackage{subcaption}

% 7. Other packages
\usepackage{algorithm}
\usepackage{listings}

% 8. hyperref (usually LAST)
\usepackage{hyperref}

% 9. Packages that must come after hyperref
\usepackage{cleveref}  % Must be after hyperref
```

**Why hyperref last?**
- `hyperref` redefines many commands to add hyperlink support
- If loaded early, later packages might break hyperlinks
- Exception: `cleveref` and a few others must come **after** hyperref

### Using `\PassOptionsToPackage`

**Problem**: Document class loads package, but you need different options.

**Wrong approach:**
```latex
\documentclass{article}  % Loads graphicx internally
\usepackage[draft]{graphicx}  % ERROR: Option clash
```

**Correct approach:**
```latex
\PassOptionsToPackage{draft}{graphicx}
\documentclass{article}
% Now graphicx is loaded with draft option
```

**How it works**: `\PassOptionsToPackage` must come **before** package is loaded (even by document class).

**Multiple options:**
```latex
\PassOptionsToPackage{pdftex,draft}{graphicx}
\PassOptionsToPackage{colorlinks,linkcolor=blue}{hyperref}
\documentclass{article}
```

### Checking Which Packages Conflict

**Method 1: Read documentation**
- Most package docs list incompatibilities
- Search for "conflicts" or "compatibility"

**Method 2: Load incrementally**
```latex
\documentclass{article}
\usepackage{packageA}
% \usepackage{packageB}  % Comment out
% \usepackage{packageC}
\begin{document}
Test
\end{document}

% Compile. If works, uncomment packageB and recompile.
% Continue until you find the conflicting pair.
```

**Method 3: Check for redefinition warnings**
```bash
grep -i "redefin" document.log
```

**Output:**
```
LaTeX Warning: Command \algorithm already defined.
```

This tells you which packages are fighting over the same command.

### Resolving Option Clashes

**Scenario**: Two packages need same package with different options.

**Example:**
```latex
\usepackage[option1]{foo}
% ...later in preamble, another package does:
% \RequirePackage[option2]{foo}  % Would cause option clash
```

**Solution 1**: Load with both options (if compatible):
```latex
\usepackage[option1,option2]{foo}
```

**Solution 2**: Check if options are compatible:
```latex
% Some options override each other:
\usepackage[draft,final]{foo}  % final wins (loaded last)
```

**Solution 3**: Use `\PassOptionsToPackage`:
```latex
\PassOptionsToPackage{option1,option2}{foo}
\documentclass{article}  % Or wherever foo gets loaded
```

**Solution 4**: Don't load package explicitly if class loads it:
```latex
% Check if document class already loads the package
% If so, use \PassOptionsToPackage BEFORE \documentclass
```

---

## 7. Quick Reference: Error → Solution Table

| Error Message | Likely Cause | Quick Fix |
|---------------|--------------|-----------|
| `Undefined control sequence` | Typo or missing package | Check spelling; add `\usepackage{...}` |
| `Missing $ inserted` | Math command in text mode | Wrap with `$...$` |
| `Missing \begin{document}` | Text before `\begin{document}` | Move content after `\begin{document}` |
| `Environment X undefined` | Missing package for environment | Add `\usepackage{...}` |
| `Extra alignment tab character &` | Too many `&` in table | Match columns: `{ccc}` for 3 columns |
| `Misplaced alignment tab character &` | `&` outside table/align | Use `&` only in tabular/align environments |
| `Missing number, treated as zero` | Incomplete dimension | Add unit: `3cm` not `3` |
| `Illegal unit of measure` | Missing unit | Use `pt`, `cm`, `em`, etc. |
| `Too many }'s` | Unbalanced braces | Count braces; match `{` with `}` |
| `File X not found` | Missing file or wrong path | Check filename, path, extension |
| `\begin{X} ended by \end{Y}` | Mismatched environments | Match begin/end names |
| `Wrong DVI mode driver option` | Wrong hyperref driver | Remove driver option; let hyperref auto-detect |
| `Overfull \hbox` | Text exceeds margin | Use `\url{...}`; scale tables; use `breaklines` |
| `Option clash for package X` | Package loaded twice with different options | Use `\PassOptionsToPackage` |
| `Capacity exceeded` | Infinite loop or huge structure | Check for recursive macros; split large tables |
| `Dimension too large` | Coordinate/value exceeds TeX max | Scale down coordinates; use scientific notation |
| `Runaway argument?` | Missing closing `}` | Find unclosed brace in command |
| `Not in outer par mode` | Float inside float | Use subfigure; don't nest floats |
| `Unknown float option 'H'` | Missing float package | Add `\usepackage{float}` |
| `Unicode character X` | Non-ASCII character | Use XeLaTeX/LuaLaTeX, or replace with LaTeX command |
| `Undefined reference` | Missing label or need recompile | Run pdflatex again; check `\label{...}` |
| `Citation X undefined` | Missing .bib entry or need bibtex | Run bibtex; check .bib file |
| `There were multiply-defined labels` | Duplicate `\label{...}` | Use unique label names |
| `Command X already defined` | Redefining existing command | Use `\renewcommand` instead of `\newcommand` |

---

## 8. Tool-Assisted Debugging

### Using compile_latex.sh Error Output

The `compile_latex.sh` script parses the `.log` file and presents errors in a more readable format:

**Script behavior:**
1. Runs `pdflatex` (or `xelatex`, `lualatex`)
2. Parses `.log` file for lines starting with `!`
3. Extracts line numbers (lines starting with `l.`)
4. Groups errors by type
5. Provides suggestions based on error patterns

**Example output:**
```bash
$ ./compile_latex.sh document.tex

Compiling document.tex...
Error on line 42: Undefined control sequence
  \theorem
Suggestion: Did you mean \begin{theorem}? Or missing package?

Error on line 67: Missing $ inserted
Suggestion: Math command used outside math mode. Wrap with $...$

Compilation failed with 2 errors.
```

### Understanding Its Suggestions

The script recognizes common error patterns and provides hints:

| Error Pattern | Suggestion |
|---------------|------------|
| `Undefined control sequence: \theorem` | Check if you meant `\begin{theorem}` or need `\usepackage{amsthm}` |
| `Missing $ inserted` | Math command used in text mode; wrap with `$...$` |
| `Environment X undefined` | Add `\usepackage{...}` – check documentation for package name |
| `File X.pdf not found` | Check if file exists and path is correct |
| `Option clash` | Use `\PassOptionsToPackage{...}{...}` before `\documentclass` |
| `Package hyperref Error` | Move `\usepackage{hyperref}` to near end of preamble |
| `Overfull \hbox` | Consider using `\usepackage{url}` or scaling content |

**Suggestions are heuristics**, not guaranteed fixes. Always verify the suggestion makes sense for your specific case.

### When to Use `--auto-fix`

Some scripts provide an `--auto-fix` flag that attempts automatic corrections:

```bash
./compile_latex.sh --auto-fix document.tex
```

**What auto-fix might do:**
- Add missing packages to preamble
- Escape underscores `_` to `\_`
- Add missing `$` around detected math commands
- Fix common brace imbalances

**When to use it:**
- For known simple errors (missing packages, unescaped underscores)
- When working with auto-generated LaTeX (from scripts/tools)
- For quick prototyping (then review changes)

**When NOT to use it:**
- On important documents (always review changes)
- For complex structural errors (nested environments, etc.)
- When you don't understand the error (auto-fix might mask the real issue)

**Best practice:**
```bash
# Make backup first
cp document.tex document.tex.backup

# Run auto-fix
./compile_latex.sh --auto-fix document.tex

# Review changes
diff document.tex.backup document.tex

# Compile and test
pdflatex document.tex
```

### Interpreting Error Location

The script shows line numbers, but remember:

**Line number is where LaTeX detected the error, not necessarily where you made the mistake.**

```latex
% Line 10: Missing {
\textbf Text that should be bold}

% Line 30: LaTeX reports error here
\section{Next Section}
! Too many }'s.
l.30 \section{Next Section}
```

**The actual error is on line 10**, but LaTeX doesn't detect it until line 30.

**Debugging tip**: When script reports error on line N, check:
1. Line N itself
2. Lines N-1, N-2, ... (look backwards)
3. For brace/environment errors, search upward for unclosed `{` or `\begin{...}`

### Using lacheck - Syntax Checker

**lacheck** is a simple syntax checker that catches common LaTeX errors before compilation.

**Installation:**
```bash
# Usually included with TeX distributions
# Standalone installation:
apt-get install lacheck         # Debian/Ubuntu
brew install lacheck            # macOS
```

**Basic usage:**
```bash
lacheck document.tex
```

**Example output:**
```
"document.tex", line 15: possible unwanted space at "{"
"document.tex", line 23: double space at " ~"
"document.tex", line 42: missing `\begin{document}'
"document.tex", line 67: `{' expected, found `}'
```

**What lacheck detects:**
- Unmatched braces `{}`
- Misplaced spaces around punctuation
- Common command typos
- Missing `\begin{document}`
- Doubled spaces before tie `~`
- Unescaped special characters

**Limitations:**
- Only checks syntax, not semantics
- Many false positives (especially with complex macros)
- Doesn't understand custom commands
- Can't check package-specific syntax

**Best practices:**
```bash
# Run lacheck before compiling
lacheck document.tex && pdflatex document.tex

# Ignore false positives by piping through grep
lacheck document.tex | grep -v "unwanted space"

# Check all .tex files in project
find . -name "*.tex" -exec lacheck {} \;
```

**Common false positives:**
```latex
% lacheck warns: "possible unwanted space at '{'"
\textbf {text}  % lacheck flags this, but it's harmless

% lacheck warns: "double space at ' ~'"
Word ~\cite{ref}  % This is correct, ignore warning
```

### Using ChkTeX - Comprehensive Linter

**ChkTeX** is a more sophisticated LaTeX linter that provides style and semantic checking.

**Installation:**
```bash
apt-get install chktex         # Debian/Ubuntu
brew install chktex            # macOS
# Or included in TeX Live full installation
```

**Basic usage:**
```bash
chktex document.tex
```

**Example output:**
```
Warning 1 in document.tex line 15: Command terminated with space.
  \LaTeX is great
              ^

Warning 8 in document.tex line 23: Wrong length of dash may have been used.
  pages 1-10
         ^

Warning 13 in document.tex line 34: Interword spacing should perhaps be used.
  e.g.this
      ^

Warning 24 in document.tex line 45: Delete this space to maintain correct pagereferences.
  Figure ~\ref{fig:example}
        ^
```

**ChkTeX warning categories:**

| Warning | Description | Example |
|---------|-------------|---------|
| 1 | Command terminated with space | `\LaTeX is` → `\LaTeX{} is` |
| 2 | Non-breaking space before citation/ref | `ref~\cite{x}` |
| 8 | Wrong dash length | `1-10` → `1--10` (en-dash) |
| 11 | Comment text with actual percent | `% 50%` → `% 50\%` |
| 13 | Interword spacing issue | `e.g.this` → `e.g.\ this` |
| 17 | Number followed by word | `3times` → `3 times` |
| 24 | Space before tilde | `fig ~\ref` → `fig~\ref` |
| 26 | Space before punctuation | `text .` → `text.` |
| 36 | Space before superscript/subscript | `x ^2` → `x^2` |

**Configuration with .chktexrc:**

Create `~/.chktexrc` to customize behavior:

```bash
# Suppress specific warnings globally
CmdLine
{
    -n 1    # Ignore "command terminated with space"
    -n 8    # Ignore "wrong dash length"
}

# Set quiet mode
QuietMode { True }

# Add custom abbreviations (to avoid Warning 13)
Abbrev
{
    etc. fig. vs. e.g. i.e. cf. et al.
}

# User-defined patterns to ignore
UserWarn
{
    # Custom rules can be added here
}

# Verbosity level (0-4)
VerbosityLevel { 2 }
```

**Suppress warnings inline:**

```latex
% chktex-file 1 8
% ^ Suppress warnings 1 and 8 for entire file

\LaTeX is great  % chktex 1
% ^ Suppress warning 1 for this line only

% chktex-begin
\LaTeX is great
Many lines here
% chktex-end
% ^ Suppress all warnings for this block
```

**Advanced usage:**

```bash
# Suppress specific warnings from command line
chktex -n 1 -n 2 document.tex

# Machine-readable output (for IDE integration)
chktex -v0 -q document.tex

# Output format: filename:line:column:error
chktex -v0 -q -f "%f:%l:%c:%n:%k:%m\n" document.tex

# Check all .tex files recursively
find . -name "*.tex" -print0 | xargs -0 chktex

# Show only errors (level 3), suppress warnings
chktex -l3 document.tex

# Detailed statistics
chktex -s document.tex
```

**Integration with editors:**

**VS Code (LaTeX Workshop):**
```json
{
    "latex-workshop.linting.chktex.enabled": true,
    "latex-workshop.linting.chktex.exec.args": [
        "-n", "1", "-n", "8",  // Suppress warnings 1 and 8
        "-wall",
        "-I0",
        "-f%f:%l:%c:%d:%k:%m\n"
    ]
}
```

**Vim (with syntastic or ALE):**
```vim
" In ~/.vimrc
let g:syntastic_tex_checkers = ['chktex']
let g:syntastic_tex_chktex_args = '-n 1 -n 8'
```

**Emacs (with AUCTeX):**
```elisp
;; In ~/.emacs
(setq LaTeX-command-style '(("" "%(PDF)%(latex) -file-line-error %S%(PDFout)")))
(add-hook 'LaTeX-mode-hook 'flycheck-mode)
```

### Combining Tools for Maximum Coverage

**Recommended debugging workflow:**

```bash
#!/bin/bash
# check_latex.sh - Comprehensive LaTeX checking script

TEX_FILE="$1"

echo "=== Step 1: Syntax check with lacheck ==="
lacheck "$TEX_FILE" 2>&1 | grep -v "unwanted space" || true

echo -e "\n=== Step 2: Style check with ChkTeX ==="
chktex -n 1 -n 24 "$TEX_FILE" 2>&1 || true

echo -e "\n=== Step 3: Compilation test ==="
pdflatex -interaction=nonstopmode "$TEX_FILE" > /dev/null

echo -e "\n=== Step 4: Check compilation errors ==="
grep "^!" "${TEX_FILE%.tex}.log" || echo "No errors found"

echo -e "\n=== Step 5: Check warnings ==="
grep -i "warning" "${TEX_FILE%.tex}.log" | head -10 || echo "No warnings found"

echo -e "\n=== Step 6: Check overfull boxes ==="
grep "Overfull" "${TEX_FILE%.tex}.log" || echo "No overfull boxes"

echo -e "\n=== Step 7: Summary ==="
ERROR_COUNT=$(grep -c "^!" "${TEX_FILE%.tex}.log" 2>/dev/null || echo "0")
WARN_COUNT=$(grep -c -i "warning" "${TEX_FILE%.tex}.log" 2>/dev/null || echo "0")
echo "Errors: $ERROR_COUNT | Warnings: $WARN_COUNT"

if [ "$ERROR_COUNT" -eq 0 ]; then
    echo "✓ Document compiled successfully!"
    exit 0
else
    echo "✗ Document has compilation errors"
    exit 1
fi
```

**Make it executable and use:**
```bash
chmod +x check_latex.sh
./check_latex.sh document.tex
```

### IDE Integration for Real-Time Debugging

**VS Code with LaTeX Workshop:**

Provides real-time error detection and inline annotations.

**Features:**
- Error highlighting in editor
- Clickable error messages
- Jump-to-error from Problems panel
- Integrated PDF viewer with SyncTeX

**Setup:**
```json
{
    "latex-workshop.latex.autoBuild.run": "onSave",
    "latex-workshop.view.pdf.viewer": "tab",
    "latex-workshop.latex.clean.enabled": true,
    "latex-workshop.linting.chktex.enabled": true
}
```

**Overleaf:**

Cloud-based LaTeX editor with built-in error detection.

**Features:**
- Real-time compilation
- Error panel with file/line context
- Click error to jump to source
- Collaborative debugging
- Version history for reverting mistakes

**TeXstudio:**

Desktop LaTeX IDE with advanced debugging features.

**Features:**
- Integrated error panel
- Syntax highlighting with error detection
- Structure validation
- Brace matching
- Auto-completion reduces errors

**Configure TeXstudio:**
1. Options → Configure TeXstudio
2. Build → Default Compiler → PdfLaTeX
3. Advanced Editor → Enable "Check Spelling" and "Syntax Check"

### Getting More Details

If script's summary isn't enough:

```bash
# View full log file
less document.log

# Search for errors
grep "^!" document.log

# Get error with context
grep -A 5 "^!" document.log

# Check warnings too
grep -i "warning" document.log
```

Most scripts also support verbose mode:
```bash
./compile_latex.sh --verbose document.tex
# Shows full pdflatex output, not just summary
```

---

## Final Tips

1. **Fix errors from top to bottom** – Early errors cascade into fake errors later
2. **Read the first line of the error message** – It usually tells you exactly what's wrong
3. **Check line numbers, but look upward too** – Missing braces detected late
4. **Use an editor with LaTeX support** – Syntax highlighting catches many errors before compilation
5. **Compile frequently** – Easier to find error when you've only changed a few lines
6. **Keep a minimal preamble** – Fewer packages = fewer conflicts
7. **Use latexmk** – Automatically runs multiple passes and bibtex
8. **Search for exact error text** – Stack Exchange has answers for almost every LaTeX error
9. **Create MWEs** – Smallest example that reproduces error helps debugging
10. **Read package documentation** – Most errors come from misusing packages

---

## Resources

- **TeX Stack Exchange**: https://tex.stackexchange.com/
  - Search your exact error message; likely already answered
- **CTAN (Package Documentation)**: https://ctan.org/
  - Official package documentation and examples
- **LaTeX Wikibook**: https://en.wikibooks.org/wiki/LaTeX
  - Comprehensive tutorial and reference
- **The Not So Short Introduction to LaTeX**: Classic beginner guide
  - Search for "lshort.pdf"

**When asking for help**, always provide:
1. Minimal Working Example (MWE)
2. Full error message from .log file
3. LaTeX distribution and version (`pdflatex --version`)
4. Compilation command used

---

## 9. Document-Specific Pitfalls

### Exam Class Pitfalls

- Do NOT use `\usepackage{fancyhdr}` with exam class -- it conflicts with exam's own `headandfoot` pagestyle, causing `\f@nch@orf` errors. The exam class provides `\firstpageheader`, `\runningheader`, `\footer` instead.
- Do NOT use bare `\section*{}` inside `\begin{questions}` -- it causes "Something's wrong--perhaps a missing \item" errors. Use `\fullwidth{\section*{Part A: ...}}` instead.
- Use `\fullwidth{...}` for ANY non-question content inside the `questions` environment (headings, instructions, notes).

### Book/Thesis Pitfalls

- When using `fancyhdr` with custom headers, set `headheight=14pt` (or larger) in geometry options: `\usepackage[margin=1in, headheight=14pt]{geometry}`. Without this, you get "headheight is too small" warnings that can cause layout issues.
- First-pass compilation of books/theses will always show "undefined references" and "Label(s) may have changed" warnings -- this is normal. The compile script runs multiple passes to resolve these.

---

**Document Version**: 1.0
**Last Updated**: 2026-02-17
**Word Count**: ~14,500 words (~14.5KB)
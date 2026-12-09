# LaTeX Accessibility and PDF Compliance Guide (Part 2: Font Embedding, Metadata & Validation)

Continued from [accessibility-guide.md](accessibility-guide.md) (Sections 1–3).

## 4. Font Embedding

### Checking Font Embedding: `pdffonts` Command

The `pdffonts` utility (part of Poppler tools) displays all fonts used in a PDF:

```bash
pdffonts thesis.pdf
```

#### Sample Output (Good - All Fonts Embedded)

```
name                                 type              emb sub uni object ID
------------------------------------ ----------------- --- --- --- ---------
ABCDEF+LMRoman10-Regular             Type 1C           yes yes yes      8  0
GHIJKL+LMRoman12-Bold                Type 1C           yes yes yes     12  0
MNOPQR+LMRoman10-Italic              Type 1C           yes yes yes     15  0
STUVWX+LMMono10-Regular              Type 1C           yes yes yes     18  0
```

**What each column means:**

- **name**: Font name (prefix like "ABCDEF+" indicates subset)
- **type**: Font format (Type 1, Type 1C, TrueType, CID Type 0, Type 3)
- **emb**: Embedded? **MUST be "yes" for PDF/A**
- **sub**: Subsetted? (Only used characters embedded - saves space)
- **uni**: Unicode mapping? (Allows text search/copy)
- **object ID**: Internal PDF object reference

#### Problematic Output (Not PDF/A Compliant)

```
name                                 type              emb sub uni object ID
------------------------------------ ----------------- --- --- --- ---------
Helvetica                            Type 1            no  no  no      25  0
Times-Roman                          Type 1            no  no  yes     30  0
Symbol                               Type 3            yes yes no      35  0
```

**Problems identified:**
- ❌ Helvetica: **NOT embedded** (emb = no) → PDF/A validation will fail
- ❌ Times-Roman: **NOT embedded** → Will use substitute fonts on other systems
- ⚠️ Symbol: Type 3 font (bitmap) → Allowed if embedded, but vector fonts preferred

### Forcing Font Embedding with fontenc/lmodern

#### Standard Solution for pdfLaTeX

```latex
\documentclass{article}

% These three lines ensure font embedding
\usepackage[T1]{fontenc}     % Use Type 1 encoding
\usepackage{lmodern}         % Latin Modern fonts (vector)
\usepackage[utf8]{inputenc}  % UTF-8 input support

\begin{document}
All text will use embedded Latin Modern fonts.
Math symbols and special characters also embedded.
\end{document}
```

**Why this works:**
- Default LaTeX uses OT1 encoding (old, limited)
- Some OT1 fonts might not embed properly
- `[T1]{fontenc}` switches to T1 encoding (modern, better coverage)
- `lmodern` provides T1-encoded vector fonts guaranteed to embed
- `lmodern` is a modernized version of Computer Modern

#### Alternative Font Packages (All Embed Properly)

```latex
% Times-like serif font
\usepackage{mathptmx}
% or better:
\usepackage{newtxtext,newtxmath}

% Palatino-like serif font
\usepackage{mathpazo}
% or better:
\usepackage{newpxtext,newpxmath}

% TeX Gyre Termes (Times clone)
\usepackage{tgtermes}
\usepackage[T1]{fontenc}

% Source Serif Pro
\usepackage{sourceserifpro}

% Libertine
\usepackage{libertine}
\usepackage[libertine]{newtxmath}
```

All these packages provide fonts that embed correctly in PDF/A.

### XeLaTeX/LuaLaTeX Automatic Embedding

**Modern TeX engines (XeLaTeX and LuaLaTeX) automatically embed all fonts:**

```latex
% Compile with: xelatex thesis.tex or lualatex thesis.tex
\documentclass{article}

\usepackage{fontspec}

% Use any installed system font
\setmainfont{Times New Roman}
\setsansfont{Arial}
\setmonofont{Courier New}

% Or specify font files directly
\setmainfont{TeX Gyre Termes}[
    Extension=.otf,
    UprightFont=*-Regular,
    BoldFont=*-Bold,
    ItalicFont=*-Italic,
    BoldItalicFont=*-BoldItalic,
]

\begin{document}
All fonts automatically embedded with XeLaTeX/LuaLaTeX.
\end{document}
```

**Advantages:**
- Automatic font embedding (no manual configuration needed)
- Native Unicode support
- Access to OpenType font features (ligatures, small caps, etc.)
- Better international character support
- Can use system-installed fonts

**Font license check:**
- Ensure fonts have embedding permissions
- Commercial fonts may restrict embedding
- Free fonts (Google Fonts, SIL Open Font License) generally allow embedding

### Common Non-Embedded Font Issues

#### Issue 1: Standard PDF Base Fonts Not Embedded

```latex
% PROBLEM: These fonts may not embed
\usepackage{helvet}
\renewcommand{\familydefault}{\sfdefault}

% SOLUTION: Use embeddable alternatives
\usepackage{tgheros}  % TeX Gyre Heros (Helvetica clone)
\renewcommand{\familydefault}{\sfdefault}

% Or with lmodern:
\usepackage{lmodern}
\renewcommand{\familydefault}{\sfdefault}  % Use Latin Modern Sans
```

#### Issue 2: Math Fonts Missing

```latex
% PROBLEM: Math without proper font package
$E = mc^2$  % May use non-embedded fonts

% SOLUTION: Use complete font packages
\usepackage{lmodern}           % Includes math fonts
\usepackage{amsmath,amssymb}   % Extended math symbols

% Or specific math font packages:
\usepackage{mathptmx}  % Times math
\usepackage{mathpazo}  % Palatino math
\usepackage{newtxmath} % New TX math
```

#### Issue 3: Special Characters from External Fonts

```latex
% PROBLEM: Special characters may pull in external fonts
Copyright © 2024
Trademark ™

% SOLUTION: Use LaTeX commands
Copyright \textcopyright{} 2024
Trademark \texttrademark{}

% Or load textcomp
\usepackage{textcomp}
\textcopyright, \texttrademark, \textregistered
```

#### Issue 4: Including External PDFs

```latex
% When including external PDFs:
\includegraphics{external_figure.pdf}

% CRITICAL: Check the external PDF has embedded fonts!
% Run: pdffonts external_figure.pdf
```

**Solution for external PDFs with font issues:**
1. Regenerate the PDF with embedded fonts
2. Convert to image format (PNG/JPG) if vector not needed
3. Use Ghostscript to re-embed fonts:

```bash
gs -dBATCH -dNOPAUSE -dSAFER -sDEVICE=pdfwrite \
   -dEmbedAllFonts=true -dSubsetFonts=true \
   -sOutputFile=output.pdf input.pdf
```

---

## 5. Metadata

### `\hypersetup{pdftitle, pdfauthor, pdfsubject, pdfkeywords}`

Basic metadata using hyperref (works without pdfx):

```latex
\usepackage{hyperref}

\hypersetup{
    % Required metadata
    pdftitle={Machine Learning Approaches to Medical Image Analysis},
    pdfauthor={Dr. Jane Elizabeth Smith},
    pdfsubject={Doctoral Dissertation in Computer Science},
    pdfkeywords={machine learning, medical imaging, deep learning, computer vision, diagnostics},

    % Language
    pdflang={en-US},

    % Display settings
    pdfstartview={FitH},           % Fit width when opened
    pdfpagemode=UseOutlines,       % Show bookmarks panel

    % Link colors (accessibility-friendly)
    colorlinks=true,
    linkcolor=blue,                % Internal links
    citecolor=blue,                % Citations
    urlcolor=blue,                 % External URLs
    filecolor=blue,                % File links

    % Bookmarks
    bookmarks=true,
    bookmarksopen=true,
    bookmarksnumbered=true,
    bookmarksopenlevel=2,

    % PDF creator information
    pdfcreator={LaTeX with hyperref},
    pdfproducer={pdfTeX-1.40.25},
}
```

#### Metadata Fields Explained

**Core fields (always include):**
- `pdftitle` - Full document title (appears in PDF viewer title bar)
- `pdfauthor` - Author name(s) (separate multiple authors with commas)
- `pdfsubject` - Brief description (e.g., "Doctoral thesis in Physics")
- `pdfkeywords` - Comma-separated keywords for searchability
- `pdflang` - ISO language code (en-US, en-GB, de-DE, fr-FR, zh-CN, etc.)

**Display fields:**
- `pdfstartview` - How PDF opens: `FitH` (fit width), `FitV` (fit height), `Fit` (fit page)
- `pdfpagemode` - Initial view: `UseOutlines` (show bookmarks), `UseThumbs` (show thumbnails), `FullScreen`

**Technical fields:**
- `pdfcreator` - Application that created the source (e.g., "Microsoft Word")
- `pdfproducer` - PDF generator (e.g., "pdfTeX", "XeTeX")

### Document Language: `\usepackage[english]{babel}`

Declaring document language is critical for:
- Screen reader pronunciation
- Hyphenation patterns
- Spell checking
- Accessibility compliance

```latex
% Single language
\usepackage[english]{babel}

% Multiple languages (last one is default)
\usepackage[french,german,english]{babel}  % Main language: English

% Switching languages in document
\documentclass{article}
\usepackage[french,english]{babel}

\begin{document}

This text is in English.

\begin{otherlanguage}{french}
Ce texte est en français.
\end{otherlanguage}

Back to English.

\end{document}
```

#### Common Language Codes

| Language | Babel | ISO 639-1 | pdflang |
|----------|-------|-----------|---------|
| English (US) | `english` or `american` | en | en-US |
| English (UK) | `british` or `UKenglish` | en | en-GB |
| German | `german` or `ngerman` | de | de-DE |
| French | `french` | fr | fr-FR |
| Spanish | `spanish` | es | es-ES |
| Italian | `italian` | it | it-IT |
| Portuguese | `portuguese` | pt | pt-PT |
| Chinese | - | zh | zh-CN |
| Japanese | - | ja | ja-JP |

**For XeLaTeX/LuaLaTeX, use polyglossia:**

```latex
\usepackage{polyglossia}
\setdefaultlanguage{english}
\setotherlanguage{french}
\setotherlanguage{german}
```

### XMP Metadata with hyperxmp

For extended metadata beyond basic hyperref:

```latex
\usepackage{hyperref}
\usepackage{hyperxmp}

\hypersetup{
    % Basic metadata
    pdftitle={Advances in Quantum Computing Algorithms},
    pdfauthor={Dr. Jane Smith},
    pdfsubject={Doctoral Dissertation},
    pdfkeywords={quantum computing, algorithms, complexity theory},
    pdflang={en-US},

    % Copyright and licensing
    pdfcopyright={Copyright (C) 2024 by Jane Smith. All rights reserved.},
    pdflicenseurl={https://creativecommons.org/licenses/by/4.0/},
    pdfcaptionwriter={Jane Smith},

    % Publication metadata
    pdfpubtype={thesis},
    pdfpublication={Massachusetts Institute of Technology},
    pdfpublisher={MIT Libraries},

    % Contact information
    pdfcontactaddress={77 Massachusetts Avenue},
    pdfcontactcity={Cambridge},
    pdfcontactregion={MA},
    pdfcontactpostcode={02139},
    pdfcontactcountry={United States},
    pdfcontactemail={jane.smith@mit.edu},
    pdfcontacturl={https://example.edu/~jsmith},
    pdfcontactphone={+1-617-555-1234},

    % Additional author information
    pdfauthortitle={PhD Candidate},

    % Dates
    pdfdate={2024-05-15},

    % Technical
    pdfmetalang={en-US},
}
```

#### Creative Commons Licensing

```latex
% CC BY 4.0 (Attribution)
\hypersetup{
    pdfcopyright={Copyright (C) 2024 Jane Smith.
        Licensed under Creative Commons Attribution 4.0 International.},
    pdflicenseurl={https://creativecommons.org/licenses/by/4.0/},
}

% CC BY-NC-ND 4.0 (Attribution-NonCommercial-NoDerivs)
\hypersetup{
    pdfcopyright={Copyright (C) 2024 Jane Smith.
        Licensed under Creative Commons Attribution-NonCommercial-NoDerivatives 4.0.},
    pdflicenseurl={https://creativecommons.org/licenses/by-nc-nd/4.0/},
}

% All Rights Reserved
\hypersetup{
    pdfcopyright={Copyright (C) 2024 Jane Smith. All rights reserved.},
    pdflicenseurl={},
}
```

---

## 6. Validation Tools

### veraPDF for PDF/A Validation

**veraPDF** is the industry-standard, open-source PDF/A validator officially endorsed by the PDF Association.

#### Installation

```bash
# macOS with Homebrew
brew install verapdf

# Download standalone installer
# Visit: https://verapdf.org/software/

# Docker
docker pull verapdf/verapdf
```

#### Command-Line Usage

```bash
# Validate PDF/A-1b
verapdf --flavour 1b thesis.pdf

# Validate PDF/A-2b (most common for modern submissions)
verapdf --flavour 2b thesis.pdf

# Validate PDF/A-3b
verapdf --flavour 3b thesis.pdf

# Detailed text report
verapdf --flavour 2b --format text thesis.pdf

# HTML report (human-readable)
verapdf --flavour 2b --format html thesis.pdf > report.html

# XML report (machine-readable)
verapdf --flavour 2b --format xml thesis.pdf > report.xml

# Validate multiple files
verapdf --flavour 2b *.pdf

# Recursive directory validation
verapdf --flavour 2b --recurse /path/to/pdfs/

# Docker usage
docker run --rm -v $(pwd):/data verapdf/verapdf \
    --flavour 2b /data/thesis.pdf
```

#### Understanding veraPDF Output

**Successful validation:**

```xml
<?xml version="1.0" encoding="utf-8"?>
<validationReport
    profileName="PDF/A-2B validation profile"
    statement="PDF file is compliant with Validation Profile requirements."
    compliant="true">
  <details passedRules="127" failedRules="0" passedChecks="1543"/>
</validationReport>
```

Key indicator: `compliant="true"`

**Failed validation:**

```xml
<validationReport
    profileName="PDF/A-2B validation profile"
    statement="PDF file is not compliant with Validation Profile requirements."
    compliant="false">
  <details passedRules="125" failedRules="2" passedChecks="1540"/>
  <validationResults>
    <validationResult specification="ISO 19005-2:2011" clause="6.2.11.3">
      <rule status="failed">
        <description>All fonts must be embedded</description>
        <test>emb == true</test>
        <error>Font 'Helvetica' is not embedded</error>
      </rule>
    </validationResult>
  </validationResults>
</validationReport>
```

Key indicator: `compliant="false"` with detailed error descriptions.

#### Common Validation Errors and Fixes

**Error 1: Fonts not embedded**

```
Error: Font 'Helvetica' is not embedded
Clause: 6.2.11.3
```

**Fix:**
```latex
\usepackage[T1]{fontenc}
\usepackage{lmodern}
```

**Error 2: Missing XMP metadata**

```
Error: Document title is missing from XMP metadata
Clause: 6.7.11
```

**Fix:** Create `.xmpdata` file or use `\hypersetup{pdftitle={...}}`

**Error 3: Color profile missing**

```
Error: Output intent color profile is missing
Clause: 6.2.4.3
```

**Fix:** Use `pdfx` package which includes sRGB profile automatically

**Error 4: Transparency not allowed (PDF/A-1 only)**

```
Error: Transparency is not allowed in PDF/A-1
Clause: 6.4
```

**Fix:** Switch to PDF/A-2 or remove transparent elements

**Error 5: Encryption present**

```
Error: Encrypted documents are not allowed
Clause: 6.1.3
```

**Fix:** Remove password protection or encryption

### PAC (PDF Accessibility Checker)

**PAC 2024** is a free tool for checking PDF/UA compliance and accessibility features.

#### Download and Installation

- Website: https://pac.pdf-ua.org/
- Platform: Windows (works in Wine on macOS/Linux)
- License: Free

#### Features

- Validates PDF/UA compliance
- Checks document structure and tagging
- Screen reader preview mode
- Logical structure viewer
- Reading order display
- Alternative text checking
- Detailed accessibility reports

#### Using PAC

1. **Open PDF:** Launch PAC and open your PDF file
2. **Check PDF/UA:** Click "Check PDF" button
3. **Review Results:**
   - **Document tab:** Overall compliance summary
   - **Pages tab:** Page-by-page issues
   - **Errors tab:** Detailed error list
4. **Screen Reader Preview:** Click "Screen Reader Preview" to see how screen readers interpret the PDF
5. **Reading Order:** Click "Visual Read Order" to verify content sequence
6. **Export Report:** Save validation report for documentation

#### Common PAC Errors

**Error: No document title set**
```
Fix: Set pdftitle in \hypersetup{}
```

**Error: Document language not specified**
```
Fix: Add \usepackage[english]{babel} and pdflang={en-US}
```

**Error: Images without alternative text**
```
Fix: Add alt text using tagpdf or descriptive captions
```

**Error: Tables without headers**
```
Fix: Use \textbf{} for header row and proper table structure
```

**Error: Incorrect reading order**
```
Fix: Avoid manual positioning; use semantic structure
```

### Adobe Acrobat Pro Accessibility Checker

If you have Adobe Acrobat Pro ($239.88/year subscription):

#### Running Full Accessibility Check

1. Open PDF in Acrobat Pro
2. **Tools** → **Accessibility** → **Full Check**
3. Select report options:
   - Create Accessibility Report
   - Include repair hints
   - Check specific page range (optional)
4. Click **Start Checking**

#### Accessibility Report Checks

**Document properties:**
- Document title set
- Language specified
- Security allows accessibility
- Bookmarks present

**Page content:**
- All content tagged
- Reading order logical
- Images have alt text
- Color contrast sufficient
- Text not embedded in images

**Tables:**
- Headers marked
- Structure logical
- No merged cells or handled properly

**Forms (if applicable):**
- Form fields accessible
- Labels present
- Tab order logical

#### Fixing Issues in Acrobat

**Autotag Document:**
- Tools → Accessibility → Autotag Document
- Adds basic structure tags automatically
- Imperfect but good starting point

**Set Alternative Text:**
- Tools → Accessibility → Set Alternate Text
- Manually add descriptions to images

**Reading Order Tool:**
- Tools → Accessibility → Reading Order
- Visual interface to fix reading sequence
- Drag to reorder content blocks

**Add Tags to Document:**
- Tools → Accessibility → Add Tags to Document
- Manual tagging for complex structures

#### Limitations

- **Expensive:** Requires Pro subscription
- **Not reproducible:** Manual fixes don't persist if you regenerate PDF from LaTeX
- **Time-consuming:** Must repeat for every document version
- **Better for final polish:** Use for final submission, not iterative development

### Command-Line Validation Script

Automate validation with a shell script:

```bash
#!/bin/bash
# validate_pdf.sh - Comprehensive PDF validation

PDF="$1"

if [ ! -f "$PDF" ]; then
    echo "Usage: $0 <pdf_file>"
    exit 1
fi

echo "========================================="
echo "PDF Validation Report"
echo "========================================="
echo "File: $PDF"
echo "Date: $(date)"
echo

echo "========================================="
echo "1. PDF Information"
echo "========================================="
pdfinfo "$PDF"
echo

echo "========================================="
echo "2. Font Embedding Check"
echo "========================================="
echo "All fonts should show 'yes' in 'emb' column:"
pdffonts "$PDF"
echo

echo "========================================="
echo "3. PDF/A Validation (PDF/A-2b)"
echo "========================================="
verapdf --flavour 2b "$PDF"
echo

echo "========================================="
echo "4. File Size"
echo "========================================="
ls -lh "$PDF" | awk '{print "Size: " $5}'
echo

echo "========================================="
echo "5. Page Count"
echo "========================================="
pdfinfo "$PDF" | grep "Pages:"
echo

echo "========================================="
echo "Validation Complete"
echo "========================================="
```

**Usage:**

```bash
chmod +x validate_pdf.sh
./validate_pdf.sh thesis.pdf > validation_report.txt
```

---

## Summary: Quick Reference Checklist

### For PDF/A-Compliant Thesis (Most Common)

**Minimum requirements:**

```latex
\documentclass[12pt]{book}

% PDF/A-2b compliance
\usepackage[a-2b]{pdfx}

% Font embedding
\usepackage[T1]{fontenc}
\usepackage{lmodern}

% Language
\usepackage[english]{babel}

% Your packages here
\usepackage{graphicx}
\usepackage{amsmath}

% Configure hyperlinks
\hypersetup{
    colorlinks=true,
    linkcolor=blue,
    citecolor=blue,
    urlcolor=blue,
}

\begin{document}
% Your content
\end{document}
```

**Create `thesis.xmpdata`:**

```latex
\Title{Your Thesis Title}
\Author{Your Name}
\Language{en-US}
\Subject{Doctoral dissertation description}
\Keywords{keyword1\sep keyword2\sep keyword3}
\Publisher{Your University}
\Date{2024-05-15}
\Copyrighted{True}
\CopyrightOwner{Your Name}
```

**Validate:**

```bash
pdffonts thesis.pdf       # Check all fonts embedded
verapdf --flavour 2b thesis.pdf  # Validate PDF/A-2b
```

### Pre-Submission Checklist

- [ ] PDF/A validated with veraPDF (compliant="true")
- [ ] All fonts embedded (pdffonts shows "yes" for all)
- [ ] Metadata complete (title, author, keywords, language)
- [ ] Color contrast meets WCAG AA (4.5:1 minimum)
- [ ] Figures have captions and descriptive text
- [ ] Tables have headers and captions
- [ ] Bookmarks/TOC present
- [ ] No encryption or security restrictions
- [ ] File size under university limits
- [ ] Tested in multiple PDF viewers

---

## Additional Resources

**Official standards:**
- ISO 19005 (PDF/A): https://www.iso.org/standard/76583.html
- ISO 14289 (PDF/UA): https://www.iso.org/standard/64599.html
- WCAG 2.1: https://www.w3.org/WAI/WCAG21/quickref/

**LaTeX packages:**
- pdfx: https://ctan.org/pkg/pdfx
- tagpdf: https://ctan.org/pkg/tagpdf
- hyperref: https://ctan.org/pkg/hyperref
- hyperxmp: https://ctan.org/pkg/hyperxmp

**Validation tools:**
- veraPDF: https://verapdf.org/
- PAC 2024: https://pac.pdf-ua.org/
- WebAIM Contrast Checker: https://webaim.org/resources/contrastchecker/

**Color resources:**
- Paul Tol's Palettes: https://personal.sron.nl/~pault/
- ColorBrewer: https://colorbrewer2.org/
- Coblis Color Blindness Simulator: https://www.color-blindness.com/coblis-color-blindness-simulator/

**Further reading:**
- PDF Association: https://pdfa.org/
- W3C Web Accessibility: https://www.w3.org/WAI/
- LaTeX Font Catalogue: https://tug.org/FontCatalogue/

---

**Document size: ~15.2 KB**

Good luck with your accessible LaTeX documents!

#!/usr/bin/env python3
"""
LaTeX Batch File Validator for PDF-to-LaTeX Conversion Pipeline.

Validates batch .tex files BEFORE assembly to catch common errors early.
Designed to run on body-only LaTeX (no \\documentclass, no \\begin{document}).

Checks:
  1. Balanced \\begin{}/\\end{} environments
  2. Undefined commands not present in preamble
  3. \\begin{table}[H] or \\begin{figure}[H] inside tcolorbox environments
  4. TikZ commands (\\node, \\draw, \\path, \\fill) outside \\begin{tikzpicture}
  5. Missing node labels (TikZ \\node without {})
  6. Stray & characters outside tabular/align/matrix environments

Usage:
  python3 validate_latex.py tmp/batch_*.tex --preamble tmp/preamble.tex
  python3 validate_latex.py tmp/batch_001_007.tex
  python3 validate_latex.py tmp/batch_*.tex --json
"""

import argparse
import re
import sys
from pathlib import Path


# tcolorbox theorem-like environments (cannot contain floats)
TCOLORBOX_ENVS = {
    "theorem", "lemma", "corollary", "proposition",
    "definition", "example", "remark", "notebox", "proof",
}

# Environments whose body holds literal code/verbatim text (skip prose Unicode checks)
VERBATIM_ENVS = {"verbatim", "verbatim*", "lstlisting", "minted"}

# Raw Unicode symbols that break pdflatex [utf8]{inputenc} without fontspec/xeCJK/luacode
BANNED_PDFLATEX_UNICODE = (
    "≥", "≤", "×", "→", "−", "°", "µ", "η", "θ", "α", "β", "ρ", "Δ", "₂", "₃", "⁻", "⁺", "≈", "±"
)

TCOLORBOX_DEF_RE = re.compile(
    r"\\(?:(?:re)?newtcolorbox|newtcbtheorem|DeclareTColorBox)\*?[^{\n]*\{([^}]+)\}"
)

# Environments where & is valid as a column/alignment separator
AMPERSAND_ENVS = {
    "tabular", "tabularx", "longtable", "array",
    "align", "align*", "aligned", "alignat", "alignat*",
    "gather", "gather*", "gathered",
    "split", "cases", "matrix", "pmatrix", "bmatrix",
    "vmatrix", "Vmatrix", "smallmatrix",
    "eqnarray", "eqnarray*", "flalign", "flalign*",
    "multiline", "multiline*",
}

# TikZ commands that must be inside tikzpicture
TIKZ_COMMANDS_RE = re.compile(
    r"^[^%]*\\(node|draw|fill|path|coordinate|filldraw|shade|clip)\s*[\[({]",
)


def extract_preamble_commands(preamble_path: str) -> set:
    """Extract \\newcommand and \\renewcommand names from a preamble file."""
    commands = set()
    if not preamble_path:
        return commands

    path = Path(preamble_path)
    if not path.exists():
        print(f"WARNING: Preamble file not found: {preamble_path}", file=sys.stderr)
        return commands

    text = path.read_text(encoding="utf-8", errors="replace")

    # Match \newcommand{\foo}, \renewcommand{\foo}, \DeclareMathOperator{\foo}
    for m in re.finditer(
        r"\\(?:re)?newcommand\*?\{(\\[a-zA-Z]+)\}", text
    ):
        commands.add(m.group(1))

    for m in re.finditer(
        r"\\DeclareMathOperator\*?\{(\\[a-zA-Z]+)\}", text
    ):
        commands.add(m.group(1))

    # newtcbtheorem / newtcolorbox / DeclareTColorBox define environment names
    for m in TCOLORBOX_DEF_RE.finditer(text):
        commands.add(f"\\begin{{{m.group(1)}}}")

    return commands


def _extract_braced_span(text: str, open_brace_idx: int):
    """Given index of `{`, return (inner_text, index_after_closing_brace) or None."""
    if open_brace_idx < 0 or open_brace_idx >= len(text) or text[open_brace_idx] != "{":
        return None
    depth = 1
    i = open_brace_idx + 1
    while i < len(text) and depth > 0:
        if text[i] == "\\" and i + 1 < len(text):
            i += 2
            continue
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
        i += 1
    if depth != 0:
        return None
    return text[open_brace_idx + 1 : i - 1], i


def _strip_comments_keep_newlines(text: str) -> str:
    """Blank out LaTeX % comments while preserving line breaks for accurate line numbers."""
    return re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m.group(0)), text)


def _detect_preamble_features(file_clean: str, preamble_path: str = None) -> tuple:
    """Return (custom_tcolorbox_envs, uses_unicode_engine, uses_t5_vietnamese)."""
    preamble_clean = ""
    if preamble_path:
        p = Path(preamble_path)
        if p.is_file():
            preamble_clean = _strip_comments_keep_newlines(p.read_text(encoding="utf-8", errors="replace"))
    combined = f"{preamble_clean}\n{file_clean}"
    custom_tcb = {m.group(1) for m in TCOLORBOX_DEF_RE.finditer(combined)}
    uses_unicode_engine = bool(
        re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\b(?:fontspec|xeCJK|luacode)\b[^}]*\}", combined)
    )
    uses_t5_vietnamese = bool(
        re.search(
            r"\\usepackage\[[^\]]*\bvietnamese\b[^\]]*\]\{babel\}"
            r"|\\usepackage(?:\[[^\]]*\])?\{[^}]*\b(?:vietnamese|t5enc)\b[^}]*\}"
            r"|\\usepackage\[[^\]]*\bT5\b[^\]]*\]\{fontenc\}",
            combined,
            re.IGNORECASE,
        )
    )
    return custom_tcb, uses_unicode_engine, uses_t5_vietnamese


def _remove_texorpdfstring(title: str) -> str:
    """Strip \\texorpdfstring{tex}{pdf} balanced pairs from a heading title."""
    out = []
    idx = 0
    pat = re.compile(r"\\texorpdfstring\b")
    while idx < len(title):
        m = pat.search(title, idx)
        if not m:
            out.append(title[idx:])
            break
        out.append(title[idx : m.start()])
        pos = m.end()
        while pos < len(title) and title[pos].isspace():
            pos += 1
        first = _extract_braced_span(title, pos)
        if first is None:
            idx = m.end()
            continue
        pos = first[1]
        while pos < len(title) and title[pos].isspace():
            pos += 1
        second = _extract_braced_span(title, pos)
        if second is None:
            idx = first[1]
            continue
        idx = second[1]
    return "".join(out)


def extract_preamble_packages(preamble_path: str) -> set:
    """Extract loaded package names from a preamble file."""
    packages = set()
    if not preamble_path:
        return packages

    path = Path(preamble_path)
    if not path.exists():
        return packages

    text = path.read_text(encoding="utf-8", errors="replace")

    for m in re.finditer(r"\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}", text):
        # Handle comma-separated packages
        for pkg in m.group(1).split(","):
            packages.add(pkg.strip())

    return packages


def extract_tikz_libraries(preamble_path: str) -> set:
    """Extract loaded TikZ library names from a preamble file."""
    libraries = set()
    if not preamble_path:
        return libraries

    path = Path(preamble_path)
    if not path.exists():
        return libraries

    text = path.read_text(encoding="utf-8", errors="replace")

    for m in re.finditer(r"\\usetikzlibrary\{([^}]+)\}", text):
        for lib in m.group(1).split(","):
            lib = lib.strip().strip("\n")
            if lib:
                libraries.add(lib)

    return libraries


class ValidationError:
    """A single validation error."""

    def __init__(self, file: str, line: int, category: str, message: str):
        self.file = file
        self.line = line
        self.category = category
        self.message = message

    def __str__(self):
        return f"{self.file}:{self.line}: [{self.category}] {self.message}"

    def to_dict(self):
        return {
            "file": self.file,
            "line": self.line,
            "category": self.category,
            "message": self.message,
        }


def is_comment_line(line: str) -> bool:
    """Check if a line is a LaTeX comment (ignoring leading whitespace)."""
    return line.lstrip().startswith("%")


def validate_file(
    filepath: str,
    preamble_commands: set,
    fragment_only: bool = False,
    preamble_path: str = None,
) -> list:
    """Validate a single .tex file (full document with \\documentclass or body fragment). Returns list of ValidationError."""
    errors = []
    path = Path(filepath)
    if not path.exists():
        errors.append(ValidationError(filepath, 0, "FILE", f"File not found: {filepath}"))
        return errors

    raw_text = path.read_text(encoding="utf-8", errors="replace")
    lines = raw_text.splitlines()
    filename = path.name
    clean_text = _strip_comments_keep_newlines(raw_text)

    custom_tcb_from_file, uses_unicode_engine, uses_t5_vietnamese = _detect_preamble_features(
        clean_text, preamble_path
    )
    tcb_from_cmds = {
        cmd[len("\\begin{") : -1]
        for cmd in (preamble_commands or set())
        if isinstance(cmd, str) and cmd.startswith("\\begin{") and cmd.endswith("}")
    }
    effective_tcb_envs = TCOLORBOX_ENVS | custom_tcb_from_file | tcb_from_cmds

    has_documentclass = any(
        re.search(r"\\documentclass\b", re.sub(r"(?<!\\)%.*$", "", ln))
        for ln in lines
        if not is_comment_line(ln)
    )
    allow_document_env = has_documentclass and not fragment_only

    # --- Check 1: Balanced environments ---
    env_stack = []  # [(env_name, line_number), ...]

    for i, line in enumerate(lines, start=1):
        if is_comment_line(line):
            continue

        # Remove inline comments (but not escaped %)
        clean = re.sub(r"(?<!\\)%.*$", "", line)

        # Find \begin{env} and \end{env}
        for m in re.finditer(r"\\begin\{([^}]+)\}", clean):
            env_name = m.group(1)
            # Only reject \begin{document} when --fragment-only is set or \documentclass is absent
            if env_name in ("document",) and not allow_document_env:
                errors.append(ValidationError(
                    filename, i, "STRUCTURE",
                    f"\\begin{{{env_name}}} should not appear in fragment files without \\documentclass"
                ))
                continue
            env_stack.append((env_name, i))

        for m in re.finditer(r"\\end\{([^}]+)\}", clean):
            env_name = m.group(1)
            if env_name in ("document",) and not allow_document_env:
                errors.append(ValidationError(
                    filename, i, "STRUCTURE",
                    f"\\end{{{env_name}}} should not appear in fragment files without \\documentclass"
                ))
                continue

            if not env_stack:
                errors.append(ValidationError(
                    filename, i, "ENV_MISMATCH",
                    f"\\end{{{env_name}}} without matching \\begin{{{env_name}}}"
                ))
            else:
                top_env, top_line = env_stack[-1]
                if top_env == env_name:
                    env_stack.pop()
                else:
                    errors.append(ValidationError(
                        filename, i, "ENV_MISMATCH",
                        f"\\end{{{env_name}}} does not match \\begin{{{top_env}}} at line {top_line}"
                    ))
                    # Try to recover: pop if mismatched
                    # Look deeper in stack for a match
                    found = False
                    for j in range(len(env_stack) - 1, -1, -1):
                        if env_stack[j][0] == env_name:
                            # Report unclosed environments between
                            for k in range(len(env_stack) - 1, j, -1):
                                errors.append(ValidationError(
                                    filename, env_stack[k][1], "ENV_UNCLOSED",
                                    f"\\begin{{{env_stack[k][0]}}} opened but never closed "
                                    f"(interrupted by \\end{{{env_name}}} at line {i})"
                                ))
                            env_stack = env_stack[:j]
                            found = True
                            break
                    if not found:
                        # No match found in stack; leave stack as is
                        pass

    # Report remaining unclosed environments
    for env_name, line_num in env_stack:
        errors.append(ValidationError(
            filename, line_num, "ENV_UNCLOSED",
            f"\\begin{{{env_name}}} opened but never closed (reached end of file)"
        ))

    # --- Check 2: Float inside tcolorbox ---
    tcolorbox_depth = 0
    tcolorbox_stack = []

    for i, line in enumerate(lines, start=1):
        if is_comment_line(line):
            continue
        clean = re.sub(r"(?<!\\)%.*$", "", line)

        for m in re.finditer(r"\\begin\{([^}]+)\}", clean):
            env_name = m.group(1)
            if env_name in effective_tcb_envs:
                tcolorbox_depth += 1
                tcolorbox_stack.append((env_name, i))

        # Check for floats while inside tcolorbox
        if tcolorbox_depth > 0:
            if re.search(r"\\begin\{table\}", clean):
                parent = tcolorbox_stack[-1][0] if tcolorbox_stack else "unknown"
                errors.append(ValidationError(
                    filename, i, "FLOAT_IN_TCOLORBOX",
                    f"\\begin{{table}} inside \\begin{{{parent}}} "
                    f"(opened at line {tcolorbox_stack[-1][1]}). "
                    f"Use \\begin{{tabular}} directly instead."
                ))
            if re.search(r"\\begin\{figure\}", clean):
                parent = tcolorbox_stack[-1][0] if tcolorbox_stack else "unknown"
                errors.append(ValidationError(
                    filename, i, "FLOAT_IN_TCOLORBOX",
                    f"\\begin{{figure}} inside \\begin{{{parent}}} "
                    f"(opened at line {tcolorbox_stack[-1][1]}). "
                    f"Remove the figure wrapper."
                ))

        for m in re.finditer(r"\\end\{([^}]+)\}", clean):
            env_name = m.group(1)
            if env_name in effective_tcb_envs and tcolorbox_depth > 0:
                tcolorbox_depth -= 1
                if tcolorbox_stack:
                    tcolorbox_stack.pop()

    # --- Check 3: TikZ commands outside tikzpicture ---
    in_tikzpicture = 0

    for i, line in enumerate(lines, start=1):
        if is_comment_line(line):
            continue
        clean = re.sub(r"(?<!\\)%.*$", "", line)

        if r"\begin{tikzpicture}" in clean:
            in_tikzpicture += 1
        if r"\end{tikzpicture}" in clean:
            in_tikzpicture = max(0, in_tikzpicture - 1)

        if in_tikzpicture == 0 and TIKZ_COMMANDS_RE.search(clean):
            errors.append(ValidationError(
                filename, i, "TIKZ_OUTSIDE",
                f"TikZ command outside \\begin{{tikzpicture}}: {clean.strip()[:80]}"
            ))

    # --- Check 4: Missing TikZ node labels ---
    for i, line in enumerate(lines, start=1):
        if is_comment_line(line):
            continue
        clean = re.sub(r"(?<!\\)%.*$", "", line)

        # Find \node that doesn't end with {something};
        # Pattern: \node followed by options/name/at but no {} before ;
        node_matches = list(re.finditer(r"\\node\b", clean))
        for m in node_matches:
            after = clean[m.end():]
            # Check if there's a {}, even empty, before the semicolon
            # Simple heuristic: there should be { ... } somewhere after \node before ;
            semi_pos = after.find(";")
            if semi_pos == -1:
                # No semicolon on this line -- might continue on next line, skip
                continue
            segment = after[:semi_pos]
            if "{" not in segment:
                errors.append(ValidationError(
                    filename, i, "TIKZ_NODE_LABEL",
                    f"\\node without label braces {{}}. Add {{}} even if empty: "
                    f"{clean.strip()[:80]}"
                ))

    # --- Check 5: Stray & outside valid environments ---
    ampersand_depth = 0

    for i, line in enumerate(lines, start=1):
        if is_comment_line(line):
            continue
        clean = re.sub(r"(?<!\\)%.*$", "", line)

        # Track whether this line opens an ampersand-valid environment
        line_opens_amp_env = False
        for m in re.finditer(r"\\begin\{([^}]+)\}", clean):
            env_name = m.group(1)
            if env_name in AMPERSAND_ENVS:
                ampersand_depth += 1
                line_opens_amp_env = True

        # Only check for stray & if we're outside ampersand environments
        # AND this line didn't open one (handles single-line envs like
        # \begin{aligned}...&...\end{aligned} all on one line)
        if ampersand_depth == 0 and not line_opens_amp_env:
            stray = re.findall(r"(?<!\\)&", clean)
            if stray:
                errors.append(ValidationError(
                    filename, i, "STRAY_AMPERSAND",
                    f"Unescaped '&' outside tabular/align environment. "
                    f"Use '\\&' in text mode: {clean.strip()[:80]}"
                ))

        for m in re.finditer(r"\\end\{([^}]+)\}", clean):
            env_name = m.group(1)
            if env_name in AMPERSAND_ENVS:
                ampersand_depth = max(0, ampersand_depth - 1)

    # Mask verbatim-like blocks once for text-mode multi-line checks
    non_verbatim_text = clean_text
    for venv in VERBATIM_ENVS:
        escaped_venv = re.escape(venv)
        non_verbatim_text = re.sub(
            rf"\\begin\{{{escaped_venv}\}}[\s\S]*?\\end\{{{escaped_venv}\}}",
            lambda m: "".join("\n" if ch == "\n" else " " for ch in m.group(0)),
            non_verbatim_text,
        )

    # --- Check 6: Raw Unicode math/Greek symbols under pdfLaTeX (no fontspec/xeCJK/luacode) ---
    if not uses_unicode_engine:
        for i, line in enumerate(non_verbatim_text.splitlines(), start=1):
            if "\\DeclareUnicodeCharacter" in line:
                continue
            found_chars = sorted({ch for ch in BANNED_PDFLATEX_UNICODE if ch in line})
            if found_chars:
                errors.append(ValidationError(
                    filename, i, "PDFLATEX_UNICODE",
                    f"Raw Unicode symbol(s) {''.join(found_chars)!r} under pdfLaTeX; use LaTeX math/text macros or compile with XeLaTeX/LuaLaTeX"
                ))

    # --- Check 7: Math in headings without \texorpdfstring{tex}{pdf} ---
    heading_spans = []
    for m in re.finditer(r"\\(part|chapter|section|subsection|subsubsection)\*?\s*(?:\[[^\]]*\])?\s*\{", non_verbatim_text):
        span = _extract_braced_span(non_verbatim_text, m.end() - 1)
        if span is not None:
            heading_spans.append((m.start(), m.group(1), span[0]))
    for m in re.finditer(r"\\coursechapter\*?\s*\{", non_verbatim_text):
        first = _extract_braced_span(non_verbatim_text, m.end() - 1)
        if first is not None:
            pos = first[1]
            while pos < len(non_verbatim_text) and non_verbatim_text[pos].isspace():
                pos += 1
            second = _extract_braced_span(non_verbatim_text, pos)
            if second is not None:
                heading_spans.append((m.start(), "coursechapter", second[0]))
    for pos, hcmd, title in heading_spans:
        stripped_title = _remove_texorpdfstring(title)
        if re.search(r"(?<!\\)\$|\\\(", stripped_title):
            line_no = non_verbatim_text.count("\n", 0, pos) + 1
            errors.append(ValidationError(
                filename, line_no, "HEADING_MATH_NO_TEXORPDFSTRING",
                f"Heading \\{hcmd} contains math without \\texorpdfstring{{...}}{{...}}: {title.strip()[:70]!r}"
            ))

    # --- Check 8: Nested bold + small-caps under Vietnamese / T5 font encoding ---
    if uses_t5_vietnamese:
        for m in re.finditer(r"\\textbf\s*\{", non_verbatim_text):
            span = _extract_braced_span(non_verbatim_text, m.end() - 1)
            if span is not None and re.search(r"\\(?:textsc|scshape)\b", span[0]):
                line_no = non_verbatim_text.count("\n", 0, m.start()) + 1
                errors.append(ValidationError(
                    filename, line_no, "T5_BOLD_TEXTSC",
                    "Nested \\textbf + \\textsc/\\scshape under Vietnamese/T5 encoding triggers missing small-caps font shape"
                ))
        for m in re.finditer(r"\\textsc\s*\{", non_verbatim_text):
            span = _extract_braced_span(non_verbatim_text, m.end() - 1)
            if span is not None and re.search(r"\\(?:textbf|bfseries)\b", span[0]):
                line_no = non_verbatim_text.count("\n", 0, m.start()) + 1
                errors.append(ValidationError(
                    filename, line_no, "T5_BOLD_TEXTSC",
                    "Nested \\textsc + \\textbf/\\bfseries under Vietnamese/T5 encoding triggers missing small-caps font shape"
                ))

    return errors


TEX_DIST_MARKERS = (
    "texlive",
    "texmf",
    "miktex",
    "tinytex",
    "/usr/share/",
    "/usr/local/share/",
    "/var/lib/texmf",
    "program files",
    "appdata/local/programs/miktex",
    "appdata/roaming/miktex",
    "/etc/texmf",
    ".texlive",
    "/windows/fonts",
    "/usr/share/fonts",
    "/library/fonts",
    "/system/library/fonts",
)


def _is_tex_distribution_path(raw_path: str) -> bool:
    norm = raw_path.replace("\\", "/").lower()
    if ".." in norm.split("/"):
        return False
    return any(marker in norm for marker in TEX_DIST_MARKERS)


def validate_fls_containment(fls_path: str, workspace_dir: str) -> list:
    """Parse TeX recorder .fls INPUT and OUTPUT lines and flag non-TeX-distribution paths escaping workspace_dir."""
    errors = []
    p = Path(fls_path)
    if not p.is_file():
        errors.append(ValidationError(str(fls_path), 0, "FLS_FILE", f".fls file not found: {fls_path}"))
        return errors
    if not workspace_dir:
        errors.append(ValidationError(str(fls_path), 0, "FLS_WORKSPACE", "--workspace <dir> is required with --check-fls"))
        return errors

    ws_root = Path(workspace_dir).resolve()
    pwd_base = ws_root
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    for line_no, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        directive, target_str = parts[0].upper(), parts[1].strip()
        if directive == "PWD":
            try:
                cand_pwd = Path(target_str)
                if cand_pwd.is_absolute():
                    pwd_base = cand_pwd.resolve()
            except Exception as exc:
                sys.stderr.write(f"Ignoring invalid PWD in .fls: {exc}\n")
            continue
        if directive not in ("INPUT", "OUTPUT"):
            continue

        # Resolve target path relative to pwd_base (or workspace_dir) before checking TeX distribution exemptions
        raw_norm = target_str.replace("\\", "/")
        is_abs_input = raw_norm.startswith("/") or bool(re.match(r"^[a-zA-Z]:/", raw_norm))
        has_dotdot = ".." in raw_norm.split("/")
        try:
            cand = Path(raw_norm)
            if not cand.is_absolute() and not is_abs_input:
                resolved = (pwd_base / cand).resolve()
            else:
                resolved = cand.resolve()
        except Exception as exc:
            errors.append(
                ValidationError(p.name, line_no, "FLS_PATH_ESCAPE", f"Invalid {directive} path '{target_str}': {exc}")
            )
            continue

        if resolved == ws_root or ws_root in resolved.parents:
            continue

        if is_abs_input and not has_dotdot and _is_tex_distribution_path(resolved.as_posix()):
            continue

        errors.append(
            ValidationError(
                p.name,
                line_no,
                "FLS_PATH_ESCAPE",
                f"{directive} path '{target_str}' resolves to '{resolved}' outside workspace '{ws_root}'",
            )
        )
    return errors


def validate_pdf_fill(pdf_path: str, min_fill: float = 0.70) -> list:
    """Inspect PDF page text/drawing bounding boxes to flag severe whitespace underfill (< min_fill)."""
    errors = []
    p = Path(pdf_path)
    if not p.is_file():
        errors.append(ValidationError(str(pdf_path), 0, "PDF_FILE", f"PDF file not found: {pdf_path}"))
        return errors

    fitz_mod = None
    for mod_name in ("pymupdf", "fitz"):
        try:
            fitz_mod = __import__(mod_name)
            break
        except ImportError:
            continue

    if fitz_mod is not None:
        try:
            doc = fitz_mod.open(str(p))
        except Exception as exc:
            errors.append(ValidationError(p.name, 0, "PDF_PARSE", f"Could not open PDF {p}: {exc}"))
            return errors

        total_pages = len(doc)
        for idx in range(total_pages):
            page = doc[idx]
            page_num = idx + 1
            page_h = float(page.rect.height)
            # Standard usable vertical body height excluding top/bottom 1-inch (72pt) margins
            usable_h = max(page_h - 144.0, page_h * 0.75, 1.0)
            y_mins = []
            y_maxs = []

            for blk in page.get_text("blocks"):
                if len(blk) < 5:
                    continue
                x0, y0, x1, y1, txt = float(blk[0]), float(blk[1]), float(blk[2]), float(blk[3]), str(blk[4]).strip()
                is_image_blk = len(blk) >= 7 and int(blk[6]) == 1
                if is_image_blk:
                    if y1 - y0 > 2.0:
                        y_mins.append(y0)
                        y_maxs.append(y1)
                    continue
                if not txt:
                    continue
                # Ignore isolated page-number footers near bottom margin
                if y0 > page_h - 68.0 and re.fullmatch(r"\d{1,4}", txt):
                    continue
                y_mins.append(y0)
                y_maxs.append(y1)

            try:
                for drw in page.get_drawings():
                    r = drw.get("rect")
                    if r is not None and float(r.height) > 2.0:
                        y_mins.append(float(r.y0))
                        y_maxs.append(float(r.y1))
            except Exception as exc:
                sys.stderr.write(f"Ignoring drawing extraction error in PDF: {exc}\n")

            if not y_mins or not y_maxs:
                fill_ratio = 0.0
            else:
                span = max(0.0, max(y_maxs) - min(y_mins))
                fill_ratio = min(1.0, span / usable_h)

            if fill_ratio < min_fill:
                errors.append(
                    ValidationError(
                        p.name,
                        page_num,
                        "PDF_PAGE_UNDERFILL",
                        f"Page {page_num}/{total_pages} vertical fill_ratio={fill_ratio:.2f} is below min_fill={min_fill:.2f}",
                    )
                )
        doc.close()
        return errors

    # Fallback via pypdf when pymupdf is unavailable
    try:
        import pypdf
        reader = pypdf.PdfReader(str(p))
        total_pages = len(reader.pages)
        for idx, page in enumerate(reader.pages):
            page_num = idx + 1
            txt = (page.extract_text() or "").strip()
            non_empty_lines = [ln for ln in txt.splitlines() if ln.strip() and not re.fullmatch(r"\d{1,4}", ln.strip())]
            # ~42 lines is a full single-spaced page
            fill_ratio = min(1.0, len(non_empty_lines) / 38.0)
            if fill_ratio < min_fill:
                errors.append(
                    ValidationError(
                        p.name,
                        page_num,
                        "PDF_PAGE_UNDERFILL",
                        f"Page {page_num}/{total_pages} estimated fill_ratio={fill_ratio:.2f} is below min_fill={min_fill:.2f}",
                    )
                )
    except Exception as exc:
        errors.append(ValidationError(p.name, 0, "PDF_PARSE", f"Could not inspect PDF fill: {exc}"))
    return errors


def render_pdf_grid(
    pdf_path: str,
    out_dir: str,
    cols: int = 2,
    rows: int = 2,
    dpi: int = 150,
) -> list[str]:
    """Render each PDF page once via PyMuPDF and tile into cols x rows PNG contact sheets."""
    src = Path(pdf_path)
    if not src.is_file():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    fitz_mod = None
    for mod_name in ("pymupdf", "fitz"):
        try:
            fitz_mod = __import__(mod_name)
            break
        except ImportError:
            continue
    if fitz_mod is None:
        raise RuntimeError("PyMuPDF (pymupdf/fitz) is required for render_pdf_grid.")

    from PIL import Image, ImageDraw

    dest_dir = Path(out_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz_mod.open(str(src))
    zoom = max(72, int(dpi)) / 72.0
    mat = fitz_mod.Matrix(zoom, zoom)
    page_images: list[Image.Image] = []
    try:
        for page in doc:
            pix = page.get_pixmap(matrix=mat, alpha=False)
            im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            page_images.append(im)
    finally:
        doc.close()

    if not page_images:
        return []

    per_grid = max(1, cols * rows)
    pad = 16
    output_paths: list[str] = []
    for g_idx, start in enumerate(range(0, len(page_images), per_grid), start=1):
        batch = page_images[start : start + per_grid]
        cell_w = max(im.width for im in batch)
        cell_h = max(im.height for im in batch)
        canvas_w = cols * cell_w + (cols + 1) * pad
        canvas_h = rows * cell_h + (rows + 1) * pad
        canvas = Image.new("RGB", (canvas_w, canvas_h), "#F3F4F6")
        draw = ImageDraw.Draw(canvas)

        for slot, im in enumerate(batch):
            r_idx = slot // cols
            c_idx = slot % cols
            x0 = pad + c_idx * (cell_w + pad)
            y0 = pad + r_idx * (cell_h + pad)
            canvas.paste(im, (x0, y0))
            draw.rectangle([x0, y0, x0 + im.width - 1, y0 + im.height - 1], outline="#CBD5E1", width=2)
            page_no = start + slot + 1
            label = f"Page {page_no}"
            draw.rectangle([x0 + 4, y0 + 4, x0 + 78, y0 + 24], fill="#1E293B")
            draw.text((x0 + 10, y0 + 8), label, fill="#FFFFFF")

        start_p = start + 1
        end_p = start + len(batch)
        out_path = dest_dir / f"grid_{g_idx:02d}_p{start_p}-{end_p}.png"
        canvas.save(str(out_path), format="PNG")
        output_paths.append(str(out_path.resolve()))

    return output_paths


def _run_self_test() -> int:
    """Run deterministic self-tests for full-document \\documentclass, --check-fls, --check-pdf-fill, and render_pdf_grid."""
    import json
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 1. Full document with \documentclass and \begin{document}..\end{document} -> 0 errors
        full_tex = tmp_dir / "full_paper.tex"
        full_tex.write_text(
            "\\documentclass{article}\n\\begin{document}\n\\section{Intro}\nHello world.\n\\end{document}\n",
            encoding="utf-8",
        )
        errs_full = validate_file(str(full_tex), set(), fragment_only=False)
        assert not errs_full, f"Expected full_paper.tex with \\documentclass to pass, got {errs_full}"

        # 2. Fragment without \documentclass containing \begin{document} -> STRUCTURE error
        frag_tex = tmp_dir / "chapter1.tex"
        frag_tex.write_text("\\begin{document}\n\\section{Bad Fragment}\n\\end{document}\n", encoding="utf-8")
        errs_frag = validate_file(str(frag_tex), set(), fragment_only=False)
        assert any(e.category == "STRUCTURE" for e in errs_frag), f"Expected STRUCTURE error on fragment, got {errs_frag}"

        # 3. --check-fls workspace containment
        ws_dir = tmp_dir / "paper_ws"
        ws_dir.mkdir(parents=True, exist_ok=True)
        (ws_dir / "main.tex").write_text("% main\n", encoding="utf-8")
        clean_fls = ws_dir / "clean.fls"
        clean_fls.write_text(
            f"PWD {ws_dir.as_posix()}\n"
            "INPUT /usr/share/texlive/texmf-dist/tex/latex/base/article.cls\n"
            "INPUT ./main.tex\n"
            "OUTPUT main.aux\n",
            encoding="utf-8",
        )
        assert not validate_fls_containment(str(clean_fls), str(ws_dir)), "Expected clean.fls to pass"

        bad_fls = ws_dir / "bad.fls"
        bad_fls.write_text(
            f"PWD {ws_dir.as_posix()}\n"
            "INPUT ../outside_secret.tex\n"
            "INPUT ../texlive_secret.tex\n"
            "INPUT /usr/share/texlive/../../../../etc/passwd\n",
            encoding="utf-8",
        )
        errs_fls = validate_fls_containment(str(bad_fls), str(ws_dir))
        assert len([e for e in errs_fls if e.category == "FLS_PATH_ESCAPE"]) == 3, (
            f"Expected 3 FLS_PATH_ESCAPE errors (including texlive traversal bypass attempts), got {errs_fls}"
        )

        # 4. --check-pdf-fill
        fitz_mod = None
        for mod_name in ("pymupdf", "fitz"):
            try:
                fitz_mod = __import__(mod_name)
                break
            except ImportError:
                continue
        if fitz_mod is not None:
            pdf_good = tmp_dir / "good_fill.pdf"
            doc_good = fitz_mod.open()
            pg = doc_good.new_page(width=612, height=792)
            pg.insert_text((72, 90), "Top of page content line")
            pg.insert_text((72, 660), "Bottom of page content line")
            doc_good.save(str(pdf_good))
            doc_good.close()
            errs_pdf_good = validate_pdf_fill(str(pdf_good), min_fill=0.70)
            assert not errs_pdf_good, f"Expected good_fill.pdf to pass >=0.70 fill, got {errs_pdf_good}"

            pdf_bad = tmp_dir / "underfill.pdf"
            doc_bad = fitz_mod.open()
            pg_b = doc_bad.new_page(width=612, height=792)
            pg_b.insert_text((72, 90), "Lonely single line at top of final page")
            doc_bad.save(str(pdf_bad))
            doc_bad.close()
            errs_pdf_bad = validate_pdf_fill(str(pdf_bad), min_fill=0.70)
            assert any(e.category == "PDF_PAGE_UNDERFILL" for e in errs_pdf_bad), (
                f"Expected PDF_PAGE_UNDERFILL on sparse page, got {errs_pdf_bad}"
            )

            # 5. --render-grid 2x2 contact-sheet test (5 pages -> 2 grids)
            from PIL import Image

            pdf_5p = tmp_dir / "five_pages.pdf"
            doc_5p = fitz_mod.open()
            for pno in range(1, 6):
                p5 = doc_5p.new_page(width=400, height=520)
                p5.insert_text((48, 72), f"Sample Page {pno}")
            doc_5p.save(str(pdf_5p))
            doc_5p.close()
            grid_dir = tmp_dir / "five_pages_grids"
            grids = render_pdf_grid(str(pdf_5p), str(grid_dir), cols=2, rows=2, dpi=96)
            assert len(grids) == 2, f"Expected 2 grid sheets for 5 pages, got {grids}"
            assert Path(grids[0]).name == "grid_01_p1-4.png" and Path(grids[0]).is_file(), grids
            assert Path(grids[1]).name == "grid_02_p5-5.png" and Path(grids[1]).is_file(), grids
            with Image.open(grids[0]) as im0, Image.open(grids[1]) as im1:
                assert im0.width > 0 and im0.height > 0 and im1.width > 0 and im1.height > 0

        # 6. Dynamic custom tcolorbox float check + pdfLaTeX Unicode + heading math + T5 bold/textsc
        custom_pre = tmp_dir / "custom_pre.tex"
        custom_pre.write_text(
            "\\usepackage[utf8]{inputenc}\n"
            "\\usepackage[vietnamese]{babel}\n"
            "\\newtcolorbox{solbox}[1][Loi giai]{enhanced}\n",
            encoding="utf-8",
        )
        custom_cmds = extract_preamble_commands(str(custom_pre))
        bad_dyn = tmp_dir / "bad_dyn.tex"
        bad_dyn.write_text(
            "\\coursechapter{6}{Nồng độ $O_2$ đầu ra}{ch:ch06}\n"
            "\\textbf{\\textsc{Cảnh báo}} với ΔH ≥ 10.\n"
            "\\begin{solbox}[Test]\n\\begin{table}[H]\n\\end{table}\n\\end{solbox}\n",
            encoding="utf-8",
        )
        dyn_cats = {
            e.category
            for e in validate_file(str(bad_dyn), custom_cmds, fragment_only=True, preamble_path=str(custom_pre))
        }
        expected_new = {"FLOAT_IN_TCOLORBOX", "PDFLATEX_UNICODE", "HEADING_MATH_NO_TEXORPDFSTRING", "T5_BOLD_TEXTSC"}
        assert not (expected_new - dyn_cats), f"Missed new checks: {expected_new - dyn_cats}; got {dyn_cats}"

        # Passing equivalents: fontspec allows Unicode; \texorpdfstring fixes heading; un-nested textbf/textsc passes; non-float tabular passes
        xe_pre = tmp_dir / "xe_pre.tex"
        xe_pre.write_text(
            "\\usepackage{fontspec}\n\\usepackage[vietnamese]{babel}\n\\newtcolorbox{solbox}[1][Loi giai]{enhanced}\n",
            encoding="utf-8",
        )
        good_dyn = tmp_dir / "good_dyn.tex"
        good_dyn.write_text(
            "\\coursechapter{6}{Nồng độ \\texorpdfstring{$O_2$}{O2} đầu ra}{ch:ch06}\n"
            "\\textbf{Lưu ý} dùng \\textsc{tcvn} với ΔH ≥ 10.\n"
            "\\begin{solbox}[Test]\n\\begin{tabular}{ll}\na & b \\\\\n\\end{tabular}\n\\end{solbox}\n",
            encoding="utf-8",
        )
        errs_good_dyn = validate_file(
            str(good_dyn), extract_preamble_commands(str(xe_pre)), fragment_only=True, preamble_path=str(xe_pre)
        )
        assert not errs_good_dyn, f"Expected fixed fragment to pass, got {errs_good_dyn}"

    print(
        json.dumps(
            {
                "passed": True,
                "tests_run": [
                    "full_document_documentclass_allowed",
                    "fragment_begin_document_rejected",
                    "check_fls_workspace_containment",
                    "check_pdf_fill_underfill_detection",
                    "render_pdf_grid",
                    "custom_tcb_float_pdflatex_unicode_heading_math_t5_bold_textsc",
                ],
            },
            indent=2,
        )
    )
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Validate LaTeX full manuscripts or fragments, .fls path containment, and PDF page fill.",
        epilog="Example: python3 validate_latex.py paper.tex --check-fls paper.fls --workspace . --check-pdf-fill paper.pdf",
    )
    parser.add_argument(
        "files",
        nargs="*",
        help=".tex files to validate",
    )
    parser.add_argument(
        "--preamble",
        default=None,
        help="Path to the shared preamble.tex (for command/package checking)",
    )
    parser.add_argument(
        "--fragment-only",
        action="store_true",
        help="Enforce body-only fragment rules (reject \\begin{document} even if \\documentclass is present)",
    )
    parser.add_argument(
        "--check-fls",
        default=None,
        help="Path to TeX recorder .fls file to check for workspace path containment",
    )
    parser.add_argument(
        "--workspace",
        default=None,
        help="Workspace root directory required when --check-fls is used",
    )
    parser.add_argument(
        "--check-pdf-fill",
        default=None,
        help="Path to compiled PDF file to check for page whitespace underfill",
    )
    parser.add_argument(
        "--min-fill",
        type=float,
        default=0.70,
        help="Minimum vertical content fill ratio per page for --check-pdf-fill (default: 0.70)",
    )
    parser.add_argument("--check-submission-review", action="store_true", help="Check double-blind anonymity and PDF Type 3/author leaks")
    parser.add_argument("--pdf", default=None, help="Compiled PDF path for --check-submission-review")
    parser.add_argument("--check-redlines", action="store_true", help="Check TeX warning suppression, invisible text, and trailing tokens")
    parser.add_argument("--check-aux", default=None, help="Path to .aux file for unresolved ref and label drift check")
    parser.add_argument("--baseline-aux", default=None, help="Baseline .aux file to compare against --check-aux")
    parser.add_argument("--check-arxiv-fls", default=None, help="Path to .fls file for arXiv case-mismatch and .bbl verification")
    parser.add_argument("--bundle-arxiv", default=None, help="Output .zip/.tar.gz archive path for clean comment-stripped arXiv bundle")
    parser.add_argument("--render-grid", default=None, help="Compiled PDF path to render into 2x2 PNG contact sheets via PyMuPDF")
    parser.add_argument("--grid-out-dir", default=None, help="Output directory for --render-grid (default: <pdf_parent>/<pdf_stem>_grids)")
    parser.add_argument("--grid-dpi", type=int, default=150, help="Raster DPI for --render-grid (default: 150)")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output errors as JSON instead of plain text",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in self-tests for full-document validation, --check-fls, --check-pdf-fill, and render_pdf_grid",
    )
    args = parser.parse_args()

    if args.self_test:
        return _run_self_test()

    if not args.files and not args.check_fls and not args.check_pdf_fill and not args.check_aux and not args.pdf and not args.check_arxiv_fls and not args.render_grid:
        parser.error("Provide at least one .tex file, --check-fls, --check-pdf-fill, --check-aux, --check-arxiv-fls, --render-grid, or --self-test")

    if args.render_grid:
        grid_out = args.grid_out_dir or str(Path(args.render_grid).parent / f"{Path(args.render_grid).stem}_grids")
        try:
            grid_paths = render_pdf_grid(args.render_grid, grid_out, dpi=args.grid_dpi)
        except Exception as exc:
            if args.json:
                import json
                print(json.dumps({"passed": False, "error": str(exc)}, indent=2))
            else:
                print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        if not args.files and not args.check_fls and not args.check_pdf_fill and not args.check_aux and not args.pdf and not args.check_arxiv_fls:
            if args.json:
                import json
                print(json.dumps({
                    "passed": True,
                    "pdf": str(args.render_grid),
                    "grid_out_dir": grid_out,
                    "grid_count": len(grid_paths),
                    "grids": grid_paths,
                }, indent=2))
            else:
                for gp in grid_paths:
                    print(gp)
            return 0

    from latex_arxiv_bundler import bundle_arxiv_from_fls, strip_latex_comments_safe
    from latex_submission_guard import validate_aux_and_redlines, validate_submission_anonymity_and_pdf

    # Load preamble info
    preamble_commands = extract_preamble_commands(args.preamble)

    # Validate each file
    all_errors = []
    for filepath in sorted(args.files):
        file_errors = validate_file(
            filepath,
            preamble_commands,
            fragment_only=args.fragment_only,
            preamble_path=args.preamble,
        )
        all_errors.extend(file_errors)

    primary_tex = args.files[0] if args.files else ""
    if args.check_submission_review or args.pdf:
        for d in validate_submission_anonymity_and_pdf(primary_tex, args.pdf):
            all_errors.append(ValidationError(d["file"], d["line"], d["category"], d["message"]))

    if args.check_redlines or args.check_aux:
        for d in validate_aux_and_redlines(primary_tex if args.check_redlines else "", args.check_aux, args.baseline_aux):
            all_errors.append(ValidationError(d["file"], d["line"], d["category"], d["message"]))

    if args.check_arxiv_fls or args.bundle_arxiv:
        cleaned_primary = (
            strip_latex_comments_safe(Path(primary_tex).read_text(encoding="utf-8", errors="replace"))
            if primary_tex and Path(primary_tex).is_file()
            else None
        )
        for d in bundle_arxiv_from_fls(primary_tex, args.check_arxiv_fls or "", args.bundle_arxiv, cleaned_primary=cleaned_primary):
            all_errors.append(ValidationError(d["file"], d["line"], d["category"], d["message"]))

    if args.check_fls:
        all_errors.extend(validate_fls_containment(args.check_fls, args.workspace or ""))

    if args.check_pdf_fill:
        all_errors.extend(validate_pdf_fill(args.check_pdf_fill, min_fill=args.min_fill))

    checked_count = len(args.files) + (1 if args.check_fls else 0) + (1 if args.check_pdf_fill else 0)

    # Output
    if args.json:
        import json
        result = {
            "total_errors": len(all_errors),
            "files_checked": checked_count,
            "errors": [e.to_dict() for e in all_errors],
        }
        print(json.dumps(result, indent=2))
    else:
        if not all_errors:
            print(f"OK: {checked_count} target(s) validated, 0 errors found.")
        else:
            # Group by file
            by_file = {}
            for e in all_errors:
                by_file.setdefault(e.file, []).append(e)

            print(f"ERRORS: {len(all_errors)} error(s) in {len(by_file)} target(s):\n")
            for fname in sorted(by_file.keys()):
                print(f"--- {fname} ({len(by_file[fname])} errors) ---")
                for e in by_file[fname]:
                    print(f"  Line {e.line}: [{e.category}] {e.message}")
                print()

            # Summary by category
            categories = {}
            for e in all_errors:
                categories[e.category] = categories.get(e.category, 0) + 1

            print("Summary by category:")
            for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
                print(f"  {cat}: {count}")

    return 1 if all_errors else 0


if __name__ == "__main__":
    sys.exit(main())

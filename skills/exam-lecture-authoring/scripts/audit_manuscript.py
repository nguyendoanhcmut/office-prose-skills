#!/usr/bin/env python3
"""Deterministic LaTeX manuscript auditor for exam-lecture-authoring workflows."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

BANNED_UNICODE = ["≥", "≤", "×", "→", "−", "°", "µ", "η", "θ", "α", "β", "ρ", "Δ", "₂", "₃", "⁻", "⁺", "≈", "±"]
PROMPT_BOX_NAMES = ("exbox", "examguidebox", "problembox")
HEADING_CMDS = ("part", "chapter", "section", "subsection", "subsubsection")

ANTI_PATTERN_REGEXES = [
    ("BANNED_ANTI_PATTERN_LABEL", re.compile(r"cảnh\s+báo", re.IGNORECASE | re.UNICODE), "Banned emotional label 'Cảnh báo'"),
    ("BANNED_ANTI_PATTERN_LABEL", re.compile(r"mạch\s+bấm\s+máy", re.IGNORECASE | re.UNICODE), "Banned repetitive label 'Mạch bấm máy'"),
    ("BANNED_ANTI_PATTERN_LABEL", re.compile(r"tại\s+sao\s+đi\s+thứ\s+tự\s+này", re.IGNORECASE | re.UNICODE), "Banned repetitive label 'Tại sao đi thứ tự này'"),
    ("BANNED_ANTI_PATTERN_LABEL", re.compile(r"tự\s+giải\s+chuẩn\s+slide", re.IGNORECASE | re.UNICODE), "Banned repetitive provenance label 'Tự giải chuẩn slide'"),
    ("BANNED_ANTI_PATTERN_LABEL", re.compile(r"\\solflow\b"), "Deprecated \\solflow macro"),
]

NON_PROSE_ENV_RE = re.compile(
    r"\\begin\{(?:verbatim|lstlisting|minted|equation\*?|align\*?|gather\*?|multline\*?|tikzpicture)\}"
    r"[\s\S]*?"
    r"\\end\{(?:verbatim|lstlisting|minted|equation\*?|align\*?|gather\*?|multline\*?|tikzpicture)\}"
    r"|\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]",
    re.MULTILINE,
)
INLINE_MATH_RE = re.compile(r"(?<!\\)(?<!\w)\$(?!\s)(?:[^$\n]*?[^\s$\\]|[^\s$\\])\$(?!\d)")
CMD_STAR_RE = re.compile(r"\\[a-zA-Z@]+\*?(?:\[[^\]]*\])?")
BOLD_MD_RE = re.compile(r"\*\*[^*\n]{2,80}\*\*")
ITAL_MD_RE = re.compile(r"(?<![\\*a-zA-Z0-9])\*[^*\n=<>]{2,60}\*(?![\\*])")
BACKTICK_RE = re.compile(r"(?<!`)`[^`\n]{1,60}`(?!`)")
HARDCODED_CH_RE = re.compile(r"\b(?:Chương|Chapter)\s+\d+(?:\.\d+)?\b", re.UNICODE)


def _blank_preserve_newlines(m: re.Match[str]) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in m.group(0))


def _strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%[^\n]*", _blank_preserve_newlines, text)


def _mask_non_prose_for_md(text: str) -> str:
    masked = NON_PROSE_ENV_RE.sub(_blank_preserve_newlines, text)
    masked = INLINE_MATH_RE.sub(_blank_preserve_newlines, masked)
    masked = re.sub(r"\\url\{[^}]*\}", _blank_preserve_newlines, masked)
    return CMD_STAR_RE.sub(_blank_preserve_newlines, masked)


def _extract_braced(text: str, content_start: int) -> str | None:
    """Extract balanced `{...}` content starting immediately after the opening `{`."""
    depth, i = 1, content_start
    while i < len(text) and depth > 0:
        if text[i] == "\\" and i + 1 < len(text):
            i += 2
            continue
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
        i += 1
    return text[content_start : i - 1] if depth == 0 else None


def _extract_headings(text: str) -> list[tuple[int, str, str]]:
    """Return [(line_no, cmd_name, heading_arg)] using brace balancing."""
    results: list[tuple[int, str, str]] = []
    pat = re.compile(r"\\(" + "|".join(HEADING_CMDS) + r")\*?\s*(?:\[[^\]]*\])?\s*\{")
    for m in pat.finditer(text):
        arg = _extract_braced(text, m.end())
        if arg is not None:
            line_no = text.count("\n", 0, m.start()) + 1
            results.append((line_no, m.group(1), arg))
    return results


def audit_preamble(preamble_path: Path) -> list[dict]:
    findings: list[dict] = []
    text = _strip_comments(preamble_path.read_text(encoding="utf-8", errors="replace"))
    for box in PROMPT_BOX_NAMES:
        pat = re.compile(rf"\\(?:re)?newtcolorbox\*?\{{{box}\}}(?:\s*\[[^\]]*\])*\s*\{{")
        for m in pat.finditer(text):
            opts = _extract_braced(text, m.end())
            if opts is not None and re.search(r"\bbreakable\b", opts):
                findings.append({
                    "file": preamble_path.name,
                    "line": text.count("\n", 0, m.start()) + 1,
                    "code": "BREAKABLE_PROMPT_BOX",
                    "message": f"Prompt/guide box '{box}' must not use 'breakable'",
                })
    return findings


def audit_tex_file(tex_path: Path) -> list[dict]:
    findings: list[dict] = []
    raw = tex_path.read_text(encoding="utf-8", errors="replace")
    clean = _strip_comments(raw)
    masked_md = _mask_non_prose_for_md(clean)
    name = tex_path.name

    for m in BOLD_MD_RE.finditer(masked_md):
        findings.append({
            "file": name,
            "line": masked_md.count("\n", 0, m.start()) + 1,
            "code": "RAW_MARKDOWN_EMPHASIS",
            "message": f"Literal Markdown bold {m.group(0)!r} inside .tex",
        })
    for m in ITAL_MD_RE.finditer(masked_md):
        findings.append({
            "file": name,
            "line": masked_md.count("\n", 0, m.start()) + 1,
            "code": "RAW_MARKDOWN_EMPHASIS",
            "message": f"Literal Markdown italic {m.group(0)!r} inside .tex (use \\textit{{...}})",
        })

    no_verb = re.sub(r"\\begin\{(?:verbatim|lstlisting|minted)\}[\s\S]*?\\end\{(?:verbatim|lstlisting|minted)\}", _blank_preserve_newlines, clean)
    for m in BACKTICK_RE.finditer(no_verb):
        findings.append({
            "file": name,
            "line": no_verb.count("\n", 0, m.start()) + 1,
            "code": "RAW_BACKTICK",
            "message": f"Literal backtick span {m.group(0)!r} (use \\texttt{{...}})",
        })

    for ln_no, line in enumerate(clean.splitlines(), start=1):
        if "\u2014" in line:
            findings.append({"file": name, "line": ln_no, "code": "LITERAL_EM_DASH", "message": "Literal U+2014 em-dash in .tex prose"})
        bad_uni = [ch for ch in BANNED_UNICODE if ch in line]
        if bad_uni:
            findings.append({
                "file": name,
                "line": ln_no,
                "code": "BANNED_UNICODE",
                "message": f"Raw pdflatex-unsafe Unicode {''.join(dict.fromkeys(bad_uni))!r}",
            })
        for code, pat, msg in ANTI_PATTERN_REGEXES:
            if pat.search(line):
                findings.append({"file": name, "line": ln_no, "code": code, "message": msg})

    for ln_no, cmd, heading in _extract_headings(clean):
        if "$" in heading and "\\texorpdfstring" not in heading:
            findings.append({
                "file": name,
                "line": ln_no,
                "code": "HEADING_MATH_NO_TEXORPDFSTRING",
                "message": f"\\{cmd} heading contains raw '$' without \\texorpdfstring",
            })

    # Flag hardcoded upstream/downstream prose chapter numbers outside structural titles/roadmap/chapter declaration.
    lines = clean.splitlines()
    in_roadmap = False
    for ln_no, line in enumerate(lines, start=1):
        if "\\begin{roadmapbox}" in line:
            in_roadmap = True
        if "\\end{roadmapbox}" in line:
            in_roadmap = False
            continue
        if in_roadmap or re.search(r"\\(?:coursechapter|chapter|section|subsection|subsubsection)\b", line):
            continue
        if HARDCODED_CH_RE.search(line):
            findings.append({
                "file": name,
                "line": ln_no,
                "code": "HARDCODED_CHAPTER_REF",
                "message": f"Hardcoded chapter reference in prose: {HARDCODED_CH_RE.search(line).group(0)!r} (use \\ref{{ch:...}})",
            })

    return findings


def _run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bad_pre = root / "bad_preamble.tex"
        bad_pre.write_text("\\newtcolorbox{exbox}[1][Bài tập]{\n  breakable, enhanced\n}\n", encoding="utf-8")
        assert any(f["code"] == "BREAKABLE_PROMPT_BOX" for f in audit_preamble(bad_pre))

        bad_tex = root / "bad.tex"
        bad_tex.write_text(
            "\\subsection{Hàm lượng $O_2$ trong bể}\n"
            "Xem lại Chương 5 và dùng *nhấn mạnh* hay `code` — với ≥ 10 mg/L.\n"
            "\\textbf{Mạch bấm máy:}\n",
            encoding="utf-8",
        )
        codes = {f["code"] for f in audit_tex_file(bad_tex)}
        expected = {
            "HEADING_MATH_NO_TEXORPDFSTRING",
            "HARDCODED_CHAPTER_REF",
            "RAW_MARKDOWN_EMPHASIS",
            "RAW_BACKTICK",
            "LITERAL_EM_DASH",
            "BANNED_UNICODE",
            "BANNED_ANTI_PATTERN_LABEL",
        }
        missing = expected - codes
        assert not missing, f"Missed checks: {missing}; got {codes}"

        bad_prov = root / "bad_prov.tex"
        bad_prov.write_text("\\begin{solbox}[Lời giải chi tiết ex01 (Tự giải chuẩn slide)]\n\\end{solbox}\n", encoding="utf-8")
        assert any("Tự giải chuẩn slide" in f["message"] for f in audit_tex_file(bad_prov))

        good_pre = root / "good_preamble.tex"
        good_pre.write_text("\\newtcolorbox{exbox}[1][Bài tập]{\n  enhanced\n}\n", encoding="utf-8")
        assert not audit_preamble(good_pre)

        good_tex = root / "good.tex"
        good_tex.write_text(
            "\\coursechapter{6}{Sinh học Hiếu khí}{ch:ch06}\n"
            "\\subsection{Hàm lượng \\texorpdfstring{$O_2$}{O2} trong bể}\n"
            "Kế thừa từ Chương~\\ref{ch:ch05_1}, ta dùng \\textit{nhấn mạnh} và \\texttt{ex01}.\n"
            "\\begin{align*}\n  C_{\\infty}^* &= 9.09\\text{ g/m}^3.\n\\end{align*}\n",
            encoding="utf-8",
        )
        good_findings = audit_tex_file(good_tex)
        assert not good_findings, f"False positives on clean .tex: {good_findings}"

    print(json.dumps({"passed": True, "checks_verified": 7}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit .tex chapters and preamble for formatting/structural regressions.")
    parser.add_argument("files", nargs="*", type=Path, help=".tex manuscript files to audit")
    parser.add_argument("--preamble", type=Path, default=None, help="Shared preamble.tex to check box definitions")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return _run_self_test()
    if not args.files and not args.preamble:
        parser.error("Provide .tex files, --preamble, or --self-test")

    findings: list[dict] = []
    if args.preamble:
        findings.extend(audit_preamble(args.preamble))
    for path in args.files:
        findings.extend(audit_tex_file(path))

    if args.json:
        print(json.dumps({"passed": len(findings) == 0, "count": len(findings), "findings": findings}, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"{f['file']}:{f['line']} [{f['code']}] {f['message']}")
        print(f"AUDIT {'PASS' if not findings else 'FAIL'} ({len(findings)} finding(s))")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())

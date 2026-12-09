"""Double-blind anonymity, PDF Type 3/author leak, .aux drift, and TeX redline gates."""

import re
import zlib
from pathlib import Path

_COMMENT_RE = re.compile(r"(?<!\\)%[^\n]*")
_INACTIVE_IF_RE = re.compile(
    r"\\(?:iffalse|ificlrfinal|ifcameraready|ifaclfinal)\b.*?\\fi\b|\\begin\{ack\}.*?\\end\{ack\}",
    re.DOTALL,
)
_INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")
_ANON_RULES = (
    (
        "ANON_CAMERA_READY_FLAG",
        re.compile(
            r"\\usepackage\[[^\]]*\b(?:final|preprint|accepted|nonanonymous)\b[^\]]*\]"
            r"\{[^}]*(?:neurips|icml|iclr|acl|emnlp|naacl|cvpr|iccv|eccv)[^}]*\}|\\(?:iclrfinalcopy|aclfinalcopy)\b",
            re.IGNORECASE,
        ),
        "Camera-ready or preprint package option breaks double-blind review",
    ),
    (
        "ANON_REPO_URL",
        re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com/(?!anonymous\b)|gitlab\.com/|huggingface\.co/|bitbucket\.org/)\S+", re.IGNORECASE),
        "Non-anonymized repository URL in review manuscript",
    ),
    ("ANON_ACK_SECTION", re.compile(r"\\(?:section|subsection|paragraph)\*?\{Acknowledge?ments?\}|\\thanks\s*\{", re.IGNORECASE), "Acknowledgements or \\thanks leak author identity"),
    ("ANON_SELF_CITE", re.compile(r"\bour\s+(?:previous|prior|earlier)\s+(?:work|paper|study)\b", re.IGNORECASE), "First-person self-citation phrasing breaks double-blind anonymity"),
)
_REDLINE_RULES = (
    (
        "REDLINE_WARNING_SUPPRESSION",
        re.compile(r"\\(?:hfuzz|vfuzz|hbadness|vbadness|overfullrule|emergencystretch)\b|\\usepackage(?:\[[^\]]*\])?\{[^}]*\bsilence\b[^}]*\}", re.IGNORECASE),
        "TeX warning/overfull suppression primitive or silence package is forbidden",
    ),
    ("REDLINE_INVISIBLE_TEXT", re.compile(r"\\(?:h?v?phantom)\s*\{|\\textcolor\s*\{\s*white\s*\}|\bopacity\s*=\s*0(?:\.0+)?\b", re.IGNORECASE), "Invisible text or zero-opacity construct is forbidden"),
)
_NEWLABEL_RE = re.compile(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}\{([^}]*)\}")
_BIBCITE_RE = re.compile(r"\\bibcite\{([^}]+)\}\{([^}]*)\}")


def _strip_inactive(text: str, strip_ack: bool = True) -> str:
    no_comments = _COMMENT_RE.sub("", text)
    pattern = _INACTIVE_IF_RE if strip_ack else re.compile(r"\\iffalse\b.*?\\fi\b", re.DOTALL)
    return pattern.sub(lambda m: "\n" * m.group(0).count("\n"), no_comments)


def _collect_tex_sources(root_tex: Path) -> list[Path]:
    visited, queue, ordered = set(), [root_tex], []
    while queue:
        curr = queue.pop(0)
        if not curr.is_file() or curr.resolve() in visited:
            continue
        visited.add(curr.resolve())
        ordered.append(curr)
        active = _strip_inactive(curr.read_text(encoding="utf-8", errors="replace"))
        for match in _INPUT_RE.finditer(active):
            rel = match.group(1).strip()
            cand = curr.parent / (rel if rel.endswith(".tex") else f"{rel}.tex")
            if cand.is_file():
                queue.append(cand)
    return ordered


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def validate_submission_anonymity_and_pdf(tex_path: str, pdf_path: str | None = None) -> list[dict]:
    issues: list[dict] = []
    if tex_path and Path(tex_path).is_file():
        for src in _collect_tex_sources(Path(tex_path)):
            active = _strip_inactive(src.read_text(encoding="utf-8", errors="replace"), strip_ack=True)
            for cat, regex, msg in _ANON_RULES:
                for m in regex.finditer(active):
                    issues.append({"file": src.name, "line": _line_of(active, m.start()), "category": cat, "message": f"{msg}: {m.group(0)[:60]}"})
    if pdf_path:
        p = Path(pdf_path)
        if not p.is_file():
            issues.append({"file": str(pdf_path), "line": 0, "category": "PDF_FILE", "message": f"PDF not found: {pdf_path}"})
        else:
            raw = p.read_bytes()
            chunks = [raw]
            for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.DOTALL):
                for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
                    try:
                        chunks.append(zlib.decompress(m.group(1), wbits))
                        break
                    except zlib.error:
                        continue
            blob = b"\n".join(chunks)
            if re.search(rb"/Subtype\s*/Type3\b", blob):
                issues.append({"file": p.name, "line": 0, "category": "PDF_TYPE3_FONT", "message": "Bitmapped Type 3 font detected in PDF"})
            for auth in re.finditer(rb"/Author\s*\(\s*([^)\s][^)]*)\)|<dc:creator>.*?<rdf:li>\s*([^<\s][^<]*)</rdf:li>", blob, re.DOTALL):
                val = (auth.group(1) or auth.group(2) or b"").decode("utf-8", errors="replace").strip()
                if val.lower() not in ("", "anonymous", "anonymous author(s)"):
                    issues.append({"file": p.name, "line": 0, "category": "PDF_AUTHOR_METADATA_LEAK", "message": f"PDF author metadata leak: {val}"})
                    break
    return issues


def _parse_aux(aux_file: Path) -> tuple[dict[str, str], list[dict]]:
    labels, unresolved = {}, []
    text = aux_file.read_text(encoding="utf-8", errors="replace")
    for idx, line in enumerate(text.splitlines(), start=1):
        for m in _NEWLABEL_RE.finditer(line):
            key, num, page = m.group(1), m.group(2), m.group(3)
            labels[key] = num
            if "??" in num or "??" in page:
                unresolved.append({"file": aux_file.name, "line": idx, "category": "AUX_UNRESOLVED_REF", "message": f"Unresolved label {key}"})
        for m in _BIBCITE_RE.finditer(line):
            key, cite = m.group(1), m.group(2)
            labels[f"bib:{key}"] = cite
            if "??" in cite:
                unresolved.append({"file": aux_file.name, "line": idx, "category": "AUX_UNRESOLVED_REF", "message": f"Unresolved citation {key}"})
    return labels, unresolved


def validate_aux_and_redlines(tex_path: str, aux_path: str | None = None, baseline_aux_path: str | None = None) -> list[dict]:
    issues: list[dict] = []
    if tex_path and Path(tex_path).is_file():
        for src in _collect_tex_sources(Path(tex_path)):
            active = _strip_inactive(src.read_text(encoding="utf-8", errors="replace"), strip_ack=False)
            for cat, regex, msg in _REDLINE_RULES:
                for m in regex.finditer(active):
                    issues.append({"file": src.name, "line": _line_of(active, m.start()), "category": cat, "message": f"{msg}: {m.group(0)}"})
            end_m = re.search(r"\\end\{document\}", active)
            if end_m and active[end_m.end():].strip():
                issues.append({"file": src.name, "line": _line_of(active, end_m.end()), "category": "REDLINE_EARLY_END_DOCUMENT", "message": "Live tokens after \\end{document}"})
    if aux_path and Path(aux_path).is_file():
        curr_labels, unresolved = _parse_aux(Path(aux_path))
        issues.extend(unresolved)
        if baseline_aux_path and Path(baseline_aux_path).is_file():
            base_labels, _ = _parse_aux(Path(baseline_aux_path))
            for key, base_val in base_labels.items():
                if curr_labels.get(key) != base_val:
                    issues.append({"file": Path(aux_path).name, "line": 0, "category": "AUX_LABEL_DRIFT", "message": f"Label {key} drifted from {base_val} to {curr_labels.get(key)}"})
    return issues

from __future__ import annotations

import io
import os
import re
import tarfile
import zipfile
from pathlib import Path

_VERB_RE = re.compile(
    r"(\\begin\{(?:verbatim|lstlisting)\}[\s\S]*?\\end\{(?:verbatim|lstlisting)\}|\\verb\*?(?P<v>[^\w\s]).*?(?P=v))"
)
_UNESCAPED_PCT_RE = re.compile(r"(?<!\\)(?:\\\\)*(%)")
_BIB_TRIGGER_RE = re.compile(r"\\(?:bibliography|addbibresource)\s*\{|\\bcf\b")
_EXCLUDED_EXTS = {".bib", ".aux", ".log", ".out", ".fls"}
_SYSTEM_MARKERS = ("texlive", "miktex", "/usr/", "appdata", "program files")


def strip_latex_comments_safe(tex_source: str) -> str:
    spans: list[str] = []

    def _mask(match: re.Match[str]) -> str:
        spans.append(match.group(0))
        return f"__LATEX_VERB_{len(spans) - 1}__"

    masked = _VERB_RE.sub(_mask, tex_source)
    out_lines: list[str] = []
    for raw_line in masked.splitlines(keepends=True):
        eol = "\r\n" if raw_line.endswith("\r\n") else ("\n" if raw_line.endswith("\n") else "")
        body = raw_line[: len(raw_line) - len(eol)] if eol else raw_line
        if re.match(r"^\s*%", body):
            continue
        m = _UNESCAPED_PCT_RE.search(body)
        if m:
            prefix = body[: m.start(1)]
            body = prefix.rstrip() if (prefix and prefix[-1].isspace()) else prefix + "%"
        out_lines.append(body + eol)

    result = "".join(out_lines)
    for idx, original in enumerate(spans):
        result = result.replace(f"__LATEX_VERB_{idx}__", original)
    return result


def _check_case_and_resolve(workspace_dir: Path, norm_rel: str) -> tuple[Path | None, str | None]:
    parts = [p for p in norm_rel.split("/") if p and p != "."]
    if not parts or ".." in parts:
        return None, None
    cur = workspace_dir
    for part in parts:
        if not cur.is_dir():
            return None, None
        entries = os.listdir(cur)
        if part in entries:
            cur = cur / part
        else:
            ci = [e for e in entries if e.lower() == part.lower()]
            if ci:
                return cur / ci[0], f"Case-mismatch in path '{norm_rel}': '{part}' vs on-disk '{ci[0]}'"
            return None, None
    return cur, None


def bundle_arxiv_from_fls(
    tex_path: str,
    fls_path: str,
    bundle_out: str | None = None,
    cleaned_primary: str | None = None,
) -> list[dict]:
    fls_file = Path(fls_path)
    if not fls_file.is_file():
        return [{"file": str(fls_path), "line": 1, "category": "ARXIV_FLS_FILE", "message": f"Missing .fls: {fls_path}"}]

    primary_resolved = Path(tex_path).resolve() if tex_path and Path(tex_path).is_file() else None
    workspace_dir = primary_resolved.parent if primary_resolved else fls_file.resolve().parent
    ws_posix = workspace_dir.as_posix().rstrip("/")
    issues: list[dict] = []
    bundle_files: dict[str, Path] = {}
    tex_files_to_scan: list[Path] = [primary_resolved] if primary_resolved else []

    for line_no, raw in enumerate(fls_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        if not raw.startswith("INPUT "):
            continue
        inp = raw[6:].strip().replace("\\", "/")
        while inp.startswith("./"):
            inp = inp[2:]
        if Path(inp).is_absolute() or inp.startswith("/"):
            if inp.lower().startswith(ws_posix.lower() + "/"):
                inp = inp[len(ws_posix) + 1 :]
            else:
                continue
        elif any(m in inp.lower() for m in _SYSTEM_MARKERS):
            continue

        resolved, mismatch_msg = _check_case_and_resolve(workspace_dir, inp)
        if mismatch_msg:
            issues.append({"file": str(fls_path), "line": line_no, "category": "ARXIV_MISCASED_PATH", "message": mismatch_msg})
        if resolved and resolved.is_file():
            rel_posix = "/".join(p for p in inp.split("/") if p and p != ".")
            if resolved.suffix.lower() == ".tex" and resolved not in tex_files_to_scan:
                tex_files_to_scan.append(resolved)
            if resolved.suffix.lower() not in _EXCLUDED_EXTS and not rel_posix.endswith(".synctex.gz"):
                bundle_files.setdefault(rel_posix, resolved)

    def _cleaned_tex(fpath: Path) -> str:
        if primary_resolved and fpath == primary_resolved and cleaned_primary is not None:
            return cleaned_primary
        return strip_latex_comments_safe(fpath.read_text(encoding="utf-8", errors="replace"))

    needs_bbl = any(_BIB_TRIGGER_RE.search(_cleaned_tex(tf)) for tf in tex_files_to_scan if tf.is_file())
    bbl_candidates = list(workspace_dir.glob("*.bbl"))
    if needs_bbl and not bbl_candidates:
        issues.append({
            "file": str(tex_path or fls_path),
            "line": 1,
            "category": "ARXIV_MISSING_BBL",
            "message": "Bibliography command found in .tex source but no compiled .bbl file exists in workspace.",
        })
    for bbl in bbl_candidates:
        bundle_files.setdefault(bbl.name, bbl)

    if bundle_out and not issues:
        out_path = Path(bundle_out)
        if str(out_path).endswith((".tar.gz", ".tgz")):
            with tarfile.open(out_path, "w:gz") as tf:
                for arcname, fpath in bundle_files.items():
                    data = _cleaned_tex(fpath).encode("utf-8") if fpath.suffix.lower() == ".tex" else fpath.read_bytes()
                    info = tarfile.TarInfo(name=arcname)
                    info.size = len(data)
                    tf.addfile(info, io.BytesIO(data))
        else:
            with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for arcname, fpath in bundle_files.items():
                    if fpath.suffix.lower() == ".tex":
                        zf.writestr(arcname, _cleaned_tex(fpath).encode("utf-8"))
                    else:
                        zf.write(fpath, arcname)

    return issues

#!/usr/bin/env python3
"""Cross-platform Python LaTeX compiler and 79-column wrapped-log analyzer."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AUX_SUFFIXES = (
    ".aux", ".log", ".out", ".toc", ".lof", ".lot",
    ".fls", ".fdb_latexmk", ".synctex.gz", ".bbl", ".blg",
    ".nav", ".snm", ".vrb",
)


def _strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%[^\n]*", "", text)


def _collect_local_tex(doc_path: Path, seen: set[Path] | None = None) -> str:
    if seen is None:
        seen = set()
    resolved = doc_path.resolve()
    if resolved in seen or not resolved.is_file():
        return ""
    seen.add(resolved)
    text = _strip_comments(resolved.read_text(encoding="utf-8", errors="replace"))
    chunks = [text]
    for m in re.finditer(r"\\(?:input|include)\s*\{([^}]+)\}", text):
        rel = m.group(1).strip()
        cand = resolved.parent / rel
        if not cand.suffix:
            cand = cand.with_suffix(".tex")
        chunks.append(_collect_local_tex(cand, seen))
    return "\n".join(chunks)


def detect_engine(doc_path: Path) -> str:
    """Auto-select xelatex (fontspec/xeCJK), lualatex (luacode), or pdflatex."""
    combined = _collect_local_tex(doc_path)
    if re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\b(?:fontspec|xeCJK)\b[^}]*\}", combined):
        return "xelatex"
    if re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\bluacode\b[^}]*\}", combined):
        return "lualatex"
    return "pdflatex"


def unwrap_tex_log(raw_log: str) -> str:
    """Rejoin TeX's 79-column hard-wrapped log lines without dropping line structure."""
    raw_lines = raw_log.splitlines()
    unwrapped: list[str] = []
    i = 0
    while i < len(raw_lines):
        buf = raw_lines[i]
        while len(raw_lines[i]) == 79 and i + 1 < len(raw_lines):
            i += 1
            buf += raw_lines[i]
        unwrapped.append(buf)
        i += 1
    # Join indented TeX/package warning continuation lines cleanly with spaces
    text = "\n".join(unwrapped)
    text = re.sub(r"\n\((?:hyperref|babel|fontspec|latex)[^\n]*\)\s+", " ", text, flags=re.IGNORECASE)
    return text


def parse_tex_log(raw_log: str, overfull_threshold: float = 3.0) -> dict:
    """Parse unwrapped TeX log for errors, refs, duplicate dests, pdfstring warnings, Overfull hbox, and pages."""
    unwrapped = unwrap_tex_log(raw_log)
    flat = re.sub(r"\s+", " ", unwrapped)

    errors: list[str] = []
    for ln in unwrapped.splitlines():
        s = ln.strip()
        if s.startswith("! ") or re.match(r"^[^()\s].*?\.tex:\d+:\s+\S+", s):
            errors.append(s)

    ref_matches = re.findall(
        r"LaTeX Warning:\s*(?:Reference|Citation)\s+[`']([^']+)'\s+on page\s+\S+\s+undefined",
        flat,
    )
    if not ref_matches and re.search(r"LaTeX Warning:\s*There were undefined references", flat):
        ref_matches = ["<undefined references>"]

    dup_dests = re.findall(
        r"pdfTeX warning\s*\(ext4\):\s*destination with the same identifier\s*\(([^)]+)\)\s*has been already used,\s*duplicate ignored",
        flat,
    )

    pdfstring_warns = re.findall(
        r"Package hyperref Warning:\s*Token not allowed in a PDF string[^.\n]*(?:\([^\)]*\))?",
        flat,
    )

    overfull_pts = [float(x) for x in re.findall(r"Overfull \\hbox \(([0-9]+(?:\.[0-9]+)?)pt too wide\)", flat)]
    overfull_gt = [pt for pt in overfull_pts if pt > overfull_threshold]

    pages = None
    m_out = re.search(r"Output written on .+?\((\d+)\s+pages?(?:,\s*(\d+)\s+bytes)?\)", flat)
    if m_out:
        pages = int(m_out.group(1))

    needs_rerun = bool(
        re.search(r"Label\(s\) may have changed\. Rerun to get cross-references right|Rerun to get", flat)
    )

    return {
        "errors": errors,
        "error_count": len(errors),
        "undefined_refs": ref_matches,
        "undefined_ref_count": len(ref_matches),
        "duplicate_destinations": dup_dests,
        "duplicate_destination_count": len(dup_dests),
        "hyperref_pdfstring_warnings": len(pdfstring_warns),
        "overfull_hbox_total": len(overfull_pts),
        "overfull_hbox_gt_3pt": len(overfull_gt),
        "overfull_hbox_max_pt": max(overfull_pts) if overfull_pts else 0.0,
        "pages": pages,
        "needs_rerun": needs_rerun,
    }


def render_preview(pdf_path: Path, out_dir: Path, dpi: int = 150) -> list[str]:
    """Render PDF pages to PNG files via PyMuPDF if available."""
    fitz_mod = None
    for name in ("pymupdf", "fitz"):
        try:
            fitz_mod = __import__(name)
            break
        except ImportError:
            continue
    if fitz_mod is None or not pdf_path.is_file():
        return []
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[str] = []
    doc = fitz_mod.open(str(pdf_path))
    try:
        zoom = dpi / 72.0
        mat = fitz_mod.Matrix(zoom, zoom)
        for idx, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=mat, alpha=False)
            out_file = out_dir / f"{pdf_path.stem}_p{idx:03d}.png"
            pix.save(str(out_file))
            rendered.append(str(out_file))
    finally:
        doc.close()
    return rendered


def compile_document(
    doc_path: Path,
    engine: str = "auto",
    passes: int | None = None,
    clean: bool = False,
    preview: bool = False,
    preview_dir: Path | None = None,
    dpi: int = 150,
) -> dict:
    doc = doc_path.resolve()
    if not doc.is_file():
        return {"passed": False, "error": f"TeX file not found: {doc}"}

    chosen_engine = detect_engine(doc) if engine == "auto" else engine
    exe = shutil.which(chosen_engine)
    if not exe:
        return {"passed": False, "engine": chosen_engine, "error": f"Executable not found on PATH: {chosen_engine}"}

    target_passes = passes if passes is not None else 2
    max_auto_passes = 3 if passes is None else target_passes
    last_rc = 0
    passes_run = 0
    log_path = doc.with_suffix(".log")
    parsed = {}

    for pno in range(1, max(1, max_auto_passes) + 1):
        passes_run = pno
        proc = subprocess.run(
            [exe, "-interaction=nonstopmode", "-file-line-error", doc.name],
            cwd=str(doc.parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        last_rc = proc.returncode
        raw_log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else (proc.stdout + "\n" + proc.stderr)
        parsed = parse_tex_log(raw_log)
        if pno >= target_passes and not (passes is None and parsed.get("needs_rerun") and pno < max_auto_passes):
            break

    pdf_path = doc.with_suffix(".pdf")
    pdf_exists = pdf_path.is_file()
    pdf_bytes = pdf_path.stat().st_size if pdf_exists else 0
    pages = parsed.get("pages")
    if pages is None and pdf_exists:
        for mod_name in ("pymupdf", "fitz"):
            try:
                fitz_mod = __import__(mod_name)
                d = fitz_mod.open(str(pdf_path))
                pages = len(d)
                d.close()
                break
            except Exception:
                continue

    previews: list[str] = []
    if preview and pdf_exists:
        pdir = preview_dir.resolve() if preview_dir else (doc.parent / "preview")
        previews = render_preview(pdf_path, pdir, dpi=dpi)

    if clean:
        for suf in AUX_SUFFIXES:
            cand = doc.with_name(doc.stem + suf)
            if cand.is_file():
                cand.unlink()

    passed = pdf_exists and pdf_bytes > 0 and last_rc == 0 and parsed.get("error_count", 0) == 0
    result = {
        "passed": passed,
        "doc": str(doc),
        "pdf": str(pdf_path) if pdf_exists else None,
        "pdf_exists": pdf_exists,
        "pdf_bytes": pdf_bytes,
        "pages": pages,
        "engine": chosen_engine,
        "passes_run": passes_run,
        "returncode": last_rc,
        **parsed,
    }
    if preview:
        result["previews"] = previews
    return result


def _wrap_at_79(line: str) -> str:
    return "\n".join(line[i : i + 79] for i in range(0, len(line), 79))


def _run_self_test() -> int:
    # 1. Force real 79-column line wraps across every critical log diagnostic
    wrapped_overfull = _wrap_at_79(
        "Overfull \\hbox (12.34pt too wide) in paragraph at lines 101--105 across an extra long wrapped line!"
    )
    wrapped_dup = _wrap_at_79(
        "pdfTeX warning (ext4): destination with the same identifier (name{page.1}) has been already used, duplicate ignored"
    )
    wrapped_pdfstr = _wrap_at_79(
        "Package hyperref Warning: Token not allowed in a PDF string (UTF-8): removing `math shift' on input line 42."
    )
    wrapped_ref = _wrap_at_79(
        "LaTeX Warning: Reference `sec:missing_ref' on page 19 undefined on input line 88."
    )
    dirty_log = "\n".join([
        wrapped_overfull,
        wrapped_dup,
        wrapped_pdfstr,
        wrapped_ref,
        "! Undefined control sequence.",
        "Output written on main.pdf (12 pages, 123456 bytes).",
    ])
    dirty = parse_tex_log(dirty_log)
    assert dirty["overfull_hbox_total"] == 1 and dirty["overfull_hbox_gt_3pt"] == 1, dirty
    assert dirty["duplicate_destination_count"] == 1, dirty
    assert dirty["hyperref_pdfstring_warnings"] == 1, dirty
    assert dirty["undefined_ref_count"] == 1, dirty
    assert dirty["error_count"] == 1, dirty
    assert dirty["pages"] == 12, dirty

    # 2. Clean log check + <= 3pt overfull tolerance
    clean_log = (
        "Overfull \\hbox (2.10pt too wide) in paragraph at lines 10--12\n"
        "Output written on clean.pdf (269 pages, 9694705 bytes).\n"
    )
    clean = parse_tex_log(clean_log)
    assert clean["error_count"] == 0
    assert clean["undefined_ref_count"] == 0
    assert clean["duplicate_destination_count"] == 0
    assert clean["hyperref_pdfstring_warnings"] == 0
    assert clean["overfull_hbox_total"] == 1 and clean["overfull_hbox_gt_3pt"] == 0
    assert clean["pages"] == 269

    # 3. Engine detection across pdflatex, xelatex, lualatex
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        pre = root / "pre.tex"
        pre.write_text("\\usepackage{fontspec}\n", encoding="utf-8")
        doc = root / "paper.tex"
        doc.write_text("\\documentclass{article}\n\\input{pre.tex}\n", encoding="utf-8")
        assert detect_engine(doc) == "xelatex"
        pre.write_text("\\usepackage{luacode}\n", encoding="utf-8")
        assert detect_engine(doc) == "lualatex"
        pre.write_text("\\usepackage[utf8]{inputenc}\n", encoding="utf-8")
        assert detect_engine(doc) == "pdflatex"

    print(json.dumps({"passed": True, "tests": ["wrapped_log_79col", "clean_log", "engine_detection"]}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-platform LaTeX compiler and wrapped-log analyzer.")
    parser.add_argument("doc", nargs="?", type=Path, help="Target .tex document")
    parser.add_argument("--engine", choices=("auto", "pdflatex", "xelatex", "lualatex"), default="auto")
    parser.add_argument("--passes", type=int, default=None, help="Compilation passes (default: 2, or 3 if rerun requested)")
    parser.add_argument("--clean", action="store_true", help="Remove auxiliary files after compile")
    parser.add_argument("--preview", action="store_true", help="Render PDF pages to PNG via PyMuPDF")
    parser.add_argument("--preview-dir", type=Path, default=None, help="Directory for preview PNGs")
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return _run_self_test()
    if args.doc is None:
        parser.error("Provide <doc.tex> or --self-test")

    res = compile_document(
        args.doc,
        engine=args.engine,
        passes=args.passes,
        clean=args.clean,
        preview=args.preview,
        preview_dir=args.preview_dir,
        dpi=args.dpi,
    )
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        status = "PASS" if res.get("passed") else "FAIL"
        print(
            f"COMPILE {status} [{res.get('engine', '?')}, {res.get('passes_run', 0)} pass(es)]: "
            f"pages={res.get('pages')} bytes={res.get('pdf_bytes')} "
            f"errors={res.get('error_count')} undef_refs={res.get('undefined_ref_count')} "
            f"dup_dests={res.get('duplicate_destination_count')} "
            f"pdfstring={res.get('hyperref_pdfstring_warnings')} "
            f"overfull>3pt={res.get('overfull_hbox_gt_3pt')}"
        )
        for err in res.get("errors", [])[:10]:
            print("  ERROR:", err)
    return 0 if res.get("passed") else 1


if __name__ == "__main__":
    sys.exit(main())

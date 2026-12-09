from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_latex.py"


def test_miscased_path_and_missing_bbl_rejected(tmp_path: Path) -> None:
    figs = tmp_path / "figs"
    figs.mkdir()
    (figs / "plot.pdf").write_bytes(b"%PDF-1.4\n")
    tex = tmp_path / "main.tex"
    tex.write_text(
        "\\documentclass{article}\n\\begin{document}\n\\includegraphics{figs/Plot.pdf}\n\\bibliography{refs}\n\\end{document}\n",
        encoding="utf-8",
    )
    fls = tmp_path / "main.fls"
    fls.write_text("PWD .\nINPUT main.tex\nINPUT figs/Plot.pdf\n", encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tex), "--check-arxiv-fls", str(fls), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    payload = json.loads(proc.stdout)
    categories = {err["category"] for err in payload.get("errors", [])}
    assert "ARXIV_MISCASED_PATH" in categories
    assert "ARXIV_MISSING_BBL" in categories


def test_clean_arxiv_bundle_and_safe_comment_strip(tmp_path: Path) -> None:
    figs = tmp_path / "figs"
    figs.mkdir()
    (figs / "plot.pdf").write_bytes(b"%PDF-1.4\n")
    (tmp_path / "main.bbl").write_text("\\begin{thebibliography}{1}\\end{thebibliography}\n", encoding="utf-8")
    (tmp_path / "refs.bib").write_text("@article{a, title={A}}\n", encoding="utf-8")
    (tmp_path / "draft_notes.tex").write_text("unreferenced notes\n", encoding="utf-8")
    tex = tmp_path / "main.tex"
    tex.write_text(
        "\\documentclass{article}\n"
        "% secret draft comment\n"
        "\\newcommand{\\foo}{bar% comment after percent\n"
        "}\n"
        "\\begin{document}\n"
        "x = 100\\% % inline comment\n"
        "\\begin{verbatim}% keep verbatim percent\n\\end{verbatim}\n"
        "\\bibliography{refs}\n"
        "\\end{document}\n",
        encoding="utf-8",
    )
    fls = tmp_path / "main.fls"
    fls.write_text("PWD .\nINPUT main.tex\nINPUT main.bbl\nINPUT figs/plot.pdf\nINPUT refs.bib\n", encoding="utf-8")
    bundle = tmp_path / "bundle.zip"

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tex), "--check-arxiv-fls", str(fls), "--bundle-arxiv", str(bundle), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    with zipfile.ZipFile(bundle, "r") as zf:
        names = set(zf.namelist())
        assert {"main.tex", "main.bbl", "figs/plot.pdf"} <= names
        assert "draft_notes.tex" not in names and "refs.bib" not in names
        bundled_tex = zf.read("main.tex").decode("utf-8")

    assert "secret draft comment" not in bundled_tex
    assert "inline comment" not in bundled_tex
    assert "\\documentclass{article}\n\\newcommand{\\foo}{bar%\n}" in bundled_tex
    assert "100\\%" in bundled_tex
    assert "\\begin{verbatim}% keep verbatim percent\n\\end{verbatim}" in bundled_tex

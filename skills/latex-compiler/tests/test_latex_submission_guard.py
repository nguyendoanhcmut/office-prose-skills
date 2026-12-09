import json
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parents[1] / "scripts" / "validate_latex.py")


def _run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, SCRIPT, *args, "--json"], capture_output=True, text=True)


def test_submission_anonymity_and_pdf(tmp_path: Path) -> None:
    tex = tmp_path / "paper.tex"
    tex.write_text(
        "\\documentclass{article}\n\\usepackage[preprint]{neurips_2025}\n"
        "\\begin{document}\n\\thanks{Funded by X}\n"
        "Code: https://github.com/realuser/repo\n"
        "\\iffalse\nhttps://github.com/secret/ignored\n\\fi\n"
        "\\section*{Acknowledgements}\nThanks.\n\\end{document}\n",
        encoding="utf-8",
    )
    pdf = tmp_path / "paper.pdf"
    stream = zlib.compress(b"<< /Subtype /Type3 /Author (Jane Doe) >>")
    pdf.write_bytes(b"%PDF-1.4\n1 0 obj\n<< /Filter /FlateDecode >>\nstream\n" + stream + b"\nendstream\n%%EOF\n")
    res = _run_cli(str(tex), "--check-submission-review", "--pdf", str(pdf))
    assert res.returncode != 0
    errors_blob = json.dumps(json.loads(res.stdout).get("errors", []))
    for cat in ("ANON_CAMERA_READY_FLAG", "ANON_REPO_URL", "ANON_ACK_SECTION", "PDF_TYPE3_FONT", "PDF_AUTHOR_METADATA_LEAK"):
        assert cat in errors_blob
    assert "secret/ignored" not in errors_blob


def test_aux_and_redlines(tmp_path: Path) -> None:
    tex = tmp_path / "redline.tex"
    tex.write_text(
        "\\documentclass{article}\n\\hfuzz=\\maxdimen\n\\begin{document}\n"
        "\\textcolor{white}{hidden}\n\\end{document}\nLive trailing token\n",
        encoding="utf-8",
    )
    aux = tmp_path / "redline.aux"
    aux.write_text("\\newlabel{eq:main}{{2}{1}}\n\\newlabel{fig:missing}{{??}{3}}\n", encoding="utf-8")
    base_aux = tmp_path / "base.aux"
    base_aux.write_text("\\newlabel{eq:main}{{1}{1}}\n", encoding="utf-8")
    res = _run_cli(str(tex), "--check-redlines", "--check-aux", str(aux), "--baseline-aux", str(base_aux))
    assert res.returncode != 0
    errors_blob = json.dumps(json.loads(res.stdout).get("errors", []))
    for cat in ("REDLINE_WARNING_SUPPRESSION", "REDLINE_INVISIBLE_TEXT", "REDLINE_EARLY_END_DOCUMENT", "AUX_UNRESOLVED_REF", "AUX_LABEL_DRIFT"):
        assert cat in errors_blob


def test_clean_pass(tmp_path: Path) -> None:
    tex = tmp_path / "clean.tex"
    tex.write_text("\\documentclass{article}\n\\begin{document}\nClean anonymous text.\n\\end{document}\n", encoding="utf-8")
    pdf = tmp_path / "clean.pdf"
    pdf.write_bytes(b"%PDF-1.4\n<< /Subtype /Type1 /Author () >>\n%%EOF\n")
    aux = tmp_path / "clean.aux"
    aux.write_text("\\newlabel{eq:main}{{1}{1}}\n", encoding="utf-8")
    res = _run_cli(str(tex), "--check-submission-review", "--pdf", str(pdf), "--check-redlines", "--check-aux", str(aux), "--baseline-aux", str(aux))
    assert res.returncode == 0

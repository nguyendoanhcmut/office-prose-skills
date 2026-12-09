from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parent / "prose_outline_audit.py"


def _run_verify_polish_diff(tmp_path: Path, before_text: str, after_text: str) -> tuple[int, dict]:
    before_file = tmp_path / "before.md"
    after_file = tmp_path / "after.md"
    before_file.write_text(before_text, encoding="utf-8")
    after_file.write_text(after_text, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-B", str(SCRIPT_PATH), "--verify-polish-diff", str(before_file), str(after_file)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    payload = json.loads(proc.stdout)
    return proc.returncode, payload


def test_repro_2_math_subscript_swap(tmp_path: Path) -> None:
    rc, payload = _run_verify_polish_diff(
        tmp_path,
        r"Minimizing $\alpha_1 + x_2$ over 10 epochs.",
        r"Minimizing $\alpha_2 + x_1$ over 10 epochs.",
    )
    assert rc != 0
    assert payload["passed"] is False
    assert "inline_math" in payload.get("protected_span_violations", {})


@pytest.mark.parametrize(
    ("before_text", "after_text", "expected_cat"),
    [
        (r"See Equation \ref{eq:loss} for details.", r"See Equation \ref{eq:wrong} for details.", "latex_references"),
        ("Run `exact_code` on the node.", "Run `mutated_code` on the node.", "inline_code"),
        ("Fetch https://example.com/api daily.", "Fetch https://evil.org/api daily.", "urls"),
        (r"Status is \textcolor{red}{text} now.", r"Status is \textcolor{blue}{text} now.", "macro_non_prose_args"),
    ],
)
def test_repro_2_refs_code_urls_macro_args(
    tmp_path: Path, before_text: str, after_text: str, expected_cat: str
) -> None:
    rc, payload = _run_verify_polish_diff(tmp_path, before_text, after_text)
    assert rc != 0
    assert payload["passed"] is False
    assert expected_cat in payload.get("protected_span_violations", {})


def test_clean_polish_pass(tmp_path: Path) -> None:
    before_text = (
        "---\ntitle: Demo\n---\n"
        "# Section 1\n"
        "> Quoted block line\n"
        "| col1 | col2 |\n"
        "```python\nx = 1\n```\n"
        r"We furthermore utilize `fast_op` at `./data/run_1.json` and https://example.com/v1 "
        r"with \cite{smith2024}, \ref{eq:1}, [1, 2], $\alpha_1 = 5$, $$\beta_2 = 10$$, "
        r'"exact quote here", and \textcolor{red}{old prose} across 42 trials.'
    )
    after_text = (
        "---\ntitle: Demo\n---\n"
        "# Section 1\n"
        "> Quoted block line\n"
        "| col1 | col2 |\n"
        "```python\nx = 1\n```\n"
        r"We use `fast_op` at `./data/run_1.json` and https://example.com/v1 "
        r"with \cite{smith2024}, \ref{eq:1}, [1, 2], $\alpha_1 = 5$, $$\beta_2 = 10$$, "
        r'"exact quote here", and \textcolor{red}{clear prose} across 42 trials.'
    )
    rc, payload = _run_verify_polish_diff(tmp_path, before_text, after_text)
    assert rc == 0
    assert payload["passed"] is True
    assert payload.get("protected_span_violations", {}) == {}


@pytest.mark.parametrize(
    ("before_text", "after_text", "expected_cat"),
    [
        ("# 1. Introduction\nPrior work [1, 2] runs fast.", "# Mutated Heading\nPrior work [1, 2] runs fast.", "headings"),
        ("> Exact blockquote line.\nPrior work runs fast.", "> Mutated blockquote line.\nPrior work runs fast.", "blockquotes"),
        ("Prior work [1, 2] runs fast.", "Prior work [1, 2] and [99] runs fast.", "numeric_citations"),
        ("Prior work runs fast.", "Prior work [@hallucinated2099] runs fast.", "latex_references"),
    ],
)
def test_all_13_protected_spans_enforced_without_gaps(
    tmp_path: Path, before_text: str, after_text: str, expected_cat: str
) -> None:
    rc, payload = _run_verify_polish_diff(tmp_path, before_text, after_text)
    assert rc != 0
    assert payload["passed"] is False
    assert expected_cat in payload.get("protected_span_violations", {})


def test_ungrounded_numeric_additions_fail_polish_diff(tmp_path: Path) -> None:
    rc, payload = _run_verify_polish_diff(
        tmp_path,
        "Prior methods evaluate 5 regimes across 1.12 mg/L.",
        "Prior methods evaluate 5 regimes across 1.12 mg/L, achieving 99.9% accuracy on 128 GPUs.",
    )
    assert rc != 0
    assert payload["passed"] is False
    assert payload["anchor_diff"]["ungrounded_additions"].get("numbers")

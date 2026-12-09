from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt

PPTX_TOOL = Path(__file__).resolve().parent / "pptx_tool.py"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(PPTX_TOOL), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def test_opc_aliasing_and_broken_rels_fail_validate() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "aliased_chart.pptx"
        prs = Presentation()
        s1 = prs.slides.add_slide(prs.slide_layouts[6])
        s2 = prs.slides.add_slide(prs.slide_layouts[6])
        chart_data = CategoryChartData()
        chart_data.categories = ["Q1", "Q2"]
        chart_data.add_series("Series 1", (10.0, 20.0))
        s1.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(1), Inches(5), Inches(3.5), chart_data)
        for rel in list(s1.part.rels.values()):
            if "chart" in rel.reltype:
                s2.part.rels.get_or_add(rel.reltype, rel._target)
        prs.save(str(deck))
        res = _run_cli("validate", str(deck))
        combined = f"{res.stdout}\n{res.stderr}"
        assert res.returncode != 0 and "[ERROR][OPC]" in combined, combined


def test_slot_overflow_fails_validate_and_reports_in_info_json() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "slot_overflow.pptx"
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        box = slide.shapes.add_textbox(Inches(1.0), Inches(1.0), Inches(2.0), Inches(0.4))
        p = box.text_frame.paragraphs[0]
        p.text = "This is a long sentence that wraps across five lines inside a tiny box. " * 2
        p.font.size = Pt(18)
        prs.save(str(deck))

        val_res = _run_cli("validate", str(deck))
        val_out = f"{val_res.stdout}\n{val_res.stderr}"
        assert val_res.returncode != 0 and "[ERROR][Slot-Overflow]" in val_out, val_out

        info_res = _run_cli("info", str(deck), "--json")
        assert info_res.returncode == 0, info_res.stderr
        payload = json.loads(info_res.stdout)
        assert payload.get("overflow_count", 0) >= 1 and len(payload.get("slot_capacities", [])) >= 1, payload


def test_clean_deck_passes_validate() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "clean_deck.pptx"
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        body_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.0), Inches(8.0), Inches(2.0))
        bp = body_box.text_frame.paragraphs[0]
        bp.text = "A single concise line of 18pt body text inside a generous container."
        bp.font.size = Pt(18)
        prs.save(str(deck))
        res = _run_cli("validate", str(deck))
        assert res.returncode == 0, f"{res.stdout}\n{res.stderr}"

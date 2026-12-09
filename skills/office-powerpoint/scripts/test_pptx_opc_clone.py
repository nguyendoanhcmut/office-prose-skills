from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches

from pptx_helpers import duplicate_slide

PPTX_TOOL = Path(__file__).resolve().parent / "pptx_tool.py"


def _make_chart_template(path: Path) -> Path:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(4.0), Inches(0.8)).text_frame.text = "{{TITLE}}"
    cd = CategoryChartData()
    cd.categories = ["Q1", "Q2"]
    cd.add_series("Rev", (10.0, 20.0))
    slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(1.5), Inches(6.0), Inches(3.5), cd)
    prs.save(str(path))
    return path


def _slide_chart(slide):
    return next(sh.chart for sh in slide.shapes if getattr(sh, "has_chart", False))


def test_build_from_template_clones_and_patches_chart_cli(tmp_path: Path) -> None:
    tpl = _make_chart_template(tmp_path / "tpl.pptx")
    out = tmp_path / "out.pptx"
    spec = {
        "slides": [
            {"source_slide": 1, "replacements": {"{{TITLE}}": "Slide A"}, "chart": {"categories": ["Q1", "Q2"], "series": [{"name": "Rev", "values": [100.0, 200.0]}]}},
            {"source_slide": 1, "replacements": {"{{TITLE}}": "Slide B"}, "chart": {"categories": ["Q1", "Q2"], "series": [{"name": "Rev", "values": [300.0, 400.0]}]}},
        ]
    }
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(PPTX_TOOL), "build-from-template", str(out), "--template", str(tpl), "--from-json", str(spec_path)],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    prs = Presentation(str(out))
    c1, c2 = _slide_chart(prs.slides[0]), _slide_chart(prs.slides[1])
    assert str(c1.part.partname) != str(c2.part.partname)
    assert str(c1.part.chart_workbook.xlsx_part.partname) != str(c2.part.chart_workbook.xlsx_part.partname)
    assert tuple(c1.series[0].values) == (100.0, 200.0)
    assert tuple(c2.series[0].values) == (300.0, 400.0)


def test_duplicate_slide_isolates_chart_and_workbook_parts(tmp_path: Path) -> None:
    tpl = _make_chart_template(tmp_path / "single.pptx")
    prs = Presentation(str(tpl))
    dup = duplicate_slide(prs, 0)
    cd = CategoryChartData()
    cd.categories = ["Q1", "Q2"]
    cd.add_series("Rev", (50.0, 60.0))
    _slide_chart(dup).replace_data(cd)
    saved = tmp_path / "dup.pptx"
    prs.save(str(saved))
    reloaded = Presentation(str(saved))
    c0, c1 = _slide_chart(reloaded.slides[0]), _slide_chart(reloaded.slides[1])
    assert str(c0.part.partname) != str(c1.part.partname)
    assert str(c0.part.chart_workbook.xlsx_part.partname) != str(c1.part.chart_workbook.xlsx_part.partname)
    assert tuple(c0.series[0].values) == (10.0, 20.0)
    assert tuple(c1.series[0].values) == (50.0, 60.0)

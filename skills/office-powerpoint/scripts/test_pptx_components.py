from __future__ import annotations

from pathlib import Path
from pptx import Presentation

from pptx_components import (
    build_components_index,
    classify_archetype,
    generate_components_gallery,
    generate_templates_gallery,
    graft_component_slide,
    strip_alternate_content,
)
from pptx_slot_audit import validate_pptx_opc_package


def test_classify_archetype_categories() -> None:
    assert classify_archetype("process_3_step") == "process_flow"
    assert classify_archetype("grid_2x2") == "comparison_grid"
    assert classify_archetype("table_multi_section") == "table"
    assert classify_archetype("chart_column") == "chart_data"
    assert classify_archetype("split_photo") == "figure_split"
    assert classify_archetype("section_light") == "agenda_section"


def test_build_components_index_and_galleries() -> None:
    idx = build_components_index(save=True)
    assert idx["total_components"] >= 50
    assert "process_flow" in idx["categories"]
    assert "comparison_grid" in idx["categories"]

    tgal = generate_templates_gallery()
    assert Path(tgal["gallery_png"]).is_file()
    assert len(tgal["montages"]) >= 8

    cgal = generate_components_gallery(category="process_flow")
    assert Path(cgal["galleries"]["process_flow"]).is_file()


def test_graft_component_slide_preserves_valid_opc(tmp_path: Path) -> None:
    # Create a clean 1-slide target presentation
    tgt = tmp_path / "target.pptx"
    out = tmp_path / "grafted.pptx"
    prs = Presentation()
    prs.slide_width = Presentation(
        r"~/.gemini/config/skills/office-powerpoint\templates\kit-research-slide-library.pptx"
    ).slide_width
    prs.slide_height = Presentation(
        r"~/.gemini/config/skills/office-powerpoint\templates\kit-research-slide-library.pptx"
    ).slide_height
    prs.slides.add_slide(prs.slide_layouts[6])
    prs.save(str(tgt))

    res = graft_component_slide(
        target_pptx=str(tgt),
        component_id="kit-research-slide-library:process_3_step",
        output_pptx=str(out),
        font_family="Arial",
    )
    assert out.is_file()
    assert res["grafted_slide_index"] == 2
    assert res["copied_shapes"] > 0
    assert validate_pptx_opc_package(out) == []

    # Verify Arial applied on grafted slide
    check = Presentation(str(out))
    assert len(check.slides) == 2
    assert strip_alternate_content(check.slides[1]) == 0


def test_inspect_deck_deep_and_fetch_image_safe(tmp_path: Path) -> None:
    from pptx_components import inspect_deck_deep
    from pptx_helpers import fetch_image_safe

    deck = r"~/.gemini/config/skills/office-powerpoint\templates\hcmut-minimal-canva.pptx"
    sheet = tmp_path / "media_sheet.png"
    rep = inspect_deck_deep(deck, media_sheet_out=str(sheet))
    assert rep["total_slides"] == 14
    assert sheet.is_file()

    # Non-image payload or unreachable local port fails safely with structured dict
    bad = fetch_image_safe("http://127.0.0.1:9/nonexistent.png", tmp_path / "out.png", timeout=2)
    assert bad["ok"] is False
    assert "error" in bad

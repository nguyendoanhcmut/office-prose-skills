#!/usr/bin/env python3
"""Comprehensive unittest suite for layout_fit, cycu_primitives, and eval_cycu_slide."""

from __future__ import annotations

import inspect
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.oxml.ns import qn

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cycu_primitives import (
    BODY_MIN_PT,
    CORAL,
    FLOW_NAVY,
    INK,
    NAVY,
    TEAL,
    add_block_flow_arrow,
    add_booktabs_table,
    add_bottom_arrow_banner,
    add_cycu_chrome,
    add_dashed_callout_box,
    add_dot,
    add_fat_fork,
    add_glued_connector,
    add_highlighted_sentence,
    add_icon_fit,
    add_pure_white_slide,
    add_rich_lines,
    add_soft_tint_zone,
    add_textbox,
    add_zone_heading,
    new_cycu_presentation,
)
from eval_cycu_slide import score_deck_v3
from layout_fit import (
    fit_text_group,
    measure_text_box_height,
    measure_visible_bbox,
    tidy_labels,
)

HILLCLIMB_DIR = Path(
    r"~/.gemini\antigravity\brain\2010d489-df51-4aa2-bd02-87a2c66d4267\scratch\hillclimb_v3"
)
ASSETS_DIR = HILLCLIMB_DIR / "assets"


def _ensure_fallback_asset(tmp_dir: Path, stem: str, w_px: int = 240, h_px: int = 160) -> Path:
    png_dir = tmp_dir / "png"
    svg_dir = tmp_dir / "svg"
    png_dir.mkdir(parents=True, exist_ok=True)
    svg_dir.mkdir(parents=True, exist_ok=True)
    png_path = png_dir / f"{stem}.png"
    svg_path = svg_dir / f"{stem}.svg"
    im = Image.new("RGBA", (w_px, h_px), (255, 255, 255, 0))
    for x in range(w_px // 5, 4 * w_px // 5):
        for y in range(h_px // 5, 4 * h_px // 5):
            im.putpixel((x, y), (14, 116, 120, 255))
    im.save(png_path)
    svg_path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_px}" height="{h_px}" '
        f'viewBox="0 0 {w_px} {h_px}"><rect x="20" y="20" width="{w_px-40}" height="{h_px-40}" '
        f'fill="#D4EFEA" stroke="#1B365D" stroke-width="2"/></svg>',
        encoding="utf-8",
    )
    return png_path


class TestV3Primitives(unittest.TestCase):
    """Unit and integration tests for hoisted V3 layout, primitive, and evaluation modules."""

    def test_layout_fit_helpers_and_slack_defaults(self) -> None:
        sig_m = inspect.signature(measure_text_box_height)
        self.assertEqual(sig_m.parameters["slack"].default, 1.06)
        self.assertEqual(sig_m.parameters["pad_y_in"].default, 0.04)
        sig_f = inspect.signature(fit_text_group)
        self.assertEqual(sig_f.parameters["slack"].default, 1.18)

        items = [
            {"id": "lbl_int4", "text": "Salience INT4-W (~3.6 GB)", "w_in": 2.40, "h_in": 0.42, "bold": True},
            {"id": "lbl_kv", "text": "Sink + Heavy-Hitter KV-Cache (0.5 GB)", "w_in": 2.55, "h_in": 0.44, "bold": True},
            {"id": "lbl_npu", "text": "Fused NPU Kernel", "w_in": 1.60, "h_in": 0.40, "bold": True},
            {"id": "lbl_note", "text": "Fits <4.5 GB cap at 24.8 tok/s under 5 W envelope.", "w_in": 3.10, "h_in": 0.55, "bold": False},
        ]
        res = fit_text_group(items, font_name="Calibri", min_pt=12.0, max_pt=15.0, slack=1.18)
        self.assertTrue(res["fits"], msg=f"Expected fit_text_group to fit, got {res}")
        self.assertGreaterEqual(res["font_pt"], 12.0)
        self.assertLessEqual(res["font_pt"], 15.0)

        tight_items = [
            {"id": "tiny_box", "text": "ExtremelyLongSingleTokenThatCannotFitInsideHalfInch", "w_in": 0.50, "h_in": 0.22, "bold": True},
        ]
        res_fail = fit_text_group(tight_items, font_name="Calibri", min_pt=12.0, max_pt=15.0, slack=1.18)
        self.assertFalse(res_fail["fits"])
        self.assertEqual(len(res_fail["overflows"]), 1)

        sample = "Longer diagnostic explanation that wraps cleanly across two lines inside a two-inch frame."
        h1 = measure_text_box_height("Short label", w_in=2.0, font_pt=12.5)
        h2 = measure_text_box_height(sample, w_in=2.0, font_pt=12.5)
        h2_118 = measure_text_box_height(sample, w_in=2.0, font_pt=12.5, slack=1.18)
        self.assertGreater(h2, h1)
        self.assertLessEqual(h2, h2_118)

    def test_visible_bbox_and_tidy_labels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            if ASSETS_DIR.is_dir():
                png_targets = [
                    ASSETS_DIR / "mbr" / "ao_mbr_photo_cycu1.png",
                    ASSETS_DIR / "mbr" / "png" / "ao_mbr_3tank_v3.png",
                    ASSETS_DIR / "edge_llm" / "png" / "edge_phone_v3.png",
                    ASSETS_DIR / "edge_llm" / "png" / "edge_ram_cap_v3.png",
                    ASSETS_DIR / "edge_llm" / "png" / "edge_joint_engine_v3.png",
                    ASSETS_DIR / "edge_llm" / "png" / "ram_fit_v3.png",
                    ASSETS_DIR / "edge_llm" / "png" / "decode_speed_v3.png",
                    ASSETS_DIR / "edge_llm" / "png" / "thermal_ok_v3.png",
                ]
            else:
                png_targets = [_ensure_fallback_asset(tmp_p, f"asset_{i}") for i in range(4)]

            for p in png_targets:
                self.assertTrue(p.is_file(), f"Missing asset: {p}")
                bb = measure_visible_bbox(p)
                x0, y0, x1, y1 = bb["norm"]
                self.assertTrue(0.0 <= x0 < x1 <= 1.0)
                self.assertTrue(0.0 <= y0 < y1 <= 1.0)
                self.assertGreater(bb["ink_fraction"], 0.05)

            tmp_rgb = tmp_p / "v3_rgb_bbox_probe.png"
            im_rgb = Image.new("RGB", (200, 100), (255, 255, 255))
            for x in range(40, 160):
                for y in range(20, 80):
                    im_rgb.putpixel((x, y), (27, 54, 93))
            im_rgb.save(tmp_rgb)
            bb_rgb = measure_visible_bbox(tmp_rgb)
            self.assertEqual(bb_rgb["norm"], (0.2, 0.2, 0.8, 0.8))

        fixed = [
            {"id": "cutaway", "x_in": 3.50, "y_in": 2.00, "w_in": 4.20, "h_in": 2.00},
            {"id": "fork", "x_in": 8.00, "y_in": 2.20, "w_in": 0.80, "h_in": 1.60},
        ]
        labels = [
            {"id": "lbl_a", "x_in": 4.20, "y_in": 1.90, "w_in": 1.60, "h_in": 0.34},
            {"id": "lbl_b", "x_in": 4.40, "y_in": 1.95, "w_in": 1.60, "h_in": 0.34},
            {"id": "lbl_c", "x_in": 7.90, "y_in": 2.50, "w_in": 1.30, "h_in": 0.32},
        ]
        canvas = (0.35, 1.00, 12.98, 6.90)
        resolved = tidy_labels(fixed, labels, canvas_bounds=canvas, margin_in=0.06, max_iter=80)
        for r in resolved:
            self.assertGreaterEqual(r["x_in"], canvas[0] - 1e-4)
            self.assertLessEqual(r["x_in"] + r["w_in"], canvas[2] + 1e-4)
            self.assertGreaterEqual(r["y_in"], canvas[1] - 1e-4)
            self.assertLessEqual(r["y_in"] + r["h_in"], canvas[3] + 1e-4)
            for fb in fixed:
                ox = min(r["x_in"] + r["w_in"], fb["x_in"] + fb["w_in"]) + 0.06 - max(r["x_in"], fb["x_in"])
                oy = min(r["y_in"] + r["h_in"], fb["y_in"] + fb["h_in"]) + 0.06 - max(r["y_in"], fb["y_in"])
                self.assertFalse(ox > 1e-3 and oy > 1e-3, f"Label {r['id']} collides with {fb['id']}")
        for i in range(len(resolved)):
            for j in range(i + 1, len(resolved)):
                a, b = resolved[i], resolved[j]
                ox = min(a["x_in"] + a["w_in"], b["x_in"] + b["w_in"]) + 0.06 - max(a["x_in"], b["x_in"])
                oy = min(a["y_in"] + a["h_in"], b["y_in"] + b["h_in"]) + 0.06 - max(a["y_in"], b["y_in"])
                self.assertFalse(ox > 1e-3 and oy > 1e-3, f"Labels {a['id']} and {b['id']} collide")

    def test_build_and_verify_smoke_deck(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            use_real = ASSETS_DIR.is_dir()
            photo_p = ASSETS_DIR / "mbr" / "ao_mbr_photo_cycu1.png" if use_real else _ensure_fallback_asset(tmp_p, "photo")
            cut_p = ASSETS_DIR / "mbr" / "png" / "ao_mbr_3tank_v3.png" if use_real else _ensure_fallback_asset(tmp_p, "cut")
            phone_p = ASSETS_DIR / "edge_llm" / "png" / "edge_phone_v3.png" if use_real else _ensure_fallback_asset(tmp_p, "phone")
            ram_cap_p = ASSETS_DIR / "edge_llm" / "png" / "edge_ram_cap_v3.png" if use_real else _ensure_fallback_asset(tmp_p, "ramcap")
            eng_p = ASSETS_DIR / "edge_llm" / "png" / "edge_joint_engine_v3.png" if use_real else _ensure_fallback_asset(tmp_p, "eng")
            ram_fit_p = ASSETS_DIR / "edge_llm" / "png" / "ram_fit_v3.png" if use_real else _ensure_fallback_asset(tmp_p, "ramfit")
            spd_p = ASSETS_DIR / "edge_llm" / "png" / "decode_speed_v3.png" if use_real else _ensure_fallback_asset(tmp_p, "spd")
            thm_p = ASSETS_DIR / "edge_llm" / "png" / "thermal_ok_v3.png" if use_real else _ensure_fallback_asset(tmp_p, "thm")

            prs = new_cycu_presentation()
            throw_prs = new_cycu_presentation()
            throw_sld = add_pure_white_slide(throw_prs)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                add_soft_tint_zone(throw_sld, 1.0, 1.0, 2.0, 1.0, fill_hex="1B365D")
                self.assertTrue(any("SoftTintZone" in str(w.message) for w in caught))

            s1 = add_pure_white_slide(prs)
            add_cycu_chrome(
                s1,
                kicker="01 · V3 PRIMITIVES SMOKE | 3-TANK A/O-MBR & FLOW SHAPES",
                assertion_title="Three-chamber A/O-MBR pairs anoxic mixing, aerobic oxidation, and MBR filtration",
                page_str="1 / 2",
                source_note="Smoke test: cycu_primitives + layout_fit.",
            )
            add_soft_tint_zone(s1, 0.40, 1.12, 3.30, 1.85, fill_hex="F4F8FC", border_hex=None, rounded=True)
            add_zone_heading(s1, 0.56, 1.24, 2.90, "Influent Baseline (L >= 0.86)", color=NAVY, underline_w_in=2.7)
            add_rich_lines(
                s1, 0.56, 1.60, 2.95, 1.25,
                [("Raw C/N: ", CORAL, "1.6 (donor-limited)"), ("tCOD / TKN: ", NAVY, "227 / 65 mg/L"), ("2Q Recycle: ", TEAL, "Nitrate return")],
                pt=BODY_MIN_PT,
            )
            add_soft_tint_zone(s1, 3.92, 1.12, 4.90, 1.85, fill_hex="E6F4F1", border_hex=TEAL, width_pt=0.9, dashed=True, rounded=False)
            add_zone_heading(s1, 4.08, 1.24, 4.50, "Reference Raster Comparison", color=TEAL, underline_w_in=4.2)
            add_icon_fit(s1, photo_p, 4.25, 1.56, 3.90, 1.32)
            add_block_flow_arrow(s1, 9.10, 1.25, 1.35, 0.44, direction="right", fill_hex=TEAL, label="Feed")
            add_block_flow_arrow(s1, 10.60, 1.25, 1.25, 0.44, direction="chevron", fill_hex=NAVY, label="Stage")
            add_block_flow_arrow(s1, 12.00, 1.25, 0.90, 0.44, direction="left", fill_hex=CORAL, label="2Q")
            add_block_flow_arrow(s1, 9.45, 1.92, 0.56, 0.95, direction="down", fill_hex=FLOW_NAVY)
            add_block_flow_arrow(s1, 10.35, 1.92, 0.56, 0.95, direction="up", fill_hex=TEAL, border_hex=NAVY)
            add_icon_fit(s1, cut_p, 0.50, 3.30, 6.20, 2.58)
            add_fat_fork(s1, x_left=6.82, y_in=4.55, x_split=7.38, x_right=8.05, y_branches=[3.82, 5.28], color=TEAL)
            add_dot(s1, 6.82, 4.55, d_in=0.16, color=NAVY)
            add_dot(s1, 7.38, 4.55, d_in=0.14, color=CORAL)
            add_highlighted_sentence(s1, 0.40, 5.96, 12.53, 0.34, [("Vector ", INK, False), ("asvg:svgBlip", NAVY, True)], pt=12.5)
            add_bottom_arrow_banner(s1, 0.40, 6.36, 12.53, 0.52, text="Synthesis banner", fill_hex="E6F4F1", pt=12.5)

            s2 = add_pure_white_slide(prs)
            add_cycu_chrome(s2, kicker="02 · EDGE LLM ASSETS", assertion_title="Joint INT4-W and adaptive KV-Cache fit under 4.5 GB", page_str="2 / 2")
            add_icon_fit(s2, phone_p, 0.55, 1.25, 1.10, 1.10)
            add_icon_fit(s2, ram_cap_p, 2.05, 1.25, 1.10, 1.10)
            spec_box = add_dashed_callout_box(s2, 0.45, 2.85, 2.85, 2.15, border_color="94A3B8")
            eng_pic = add_icon_fit(s2, eng_p, 4.20, 2.75, 4.65, 2.24)
            out_zone = add_soft_tint_zone(s2, 9.75, 2.55, 3.15, 2.90, fill_hex="F4F8FC", border_hex=TEAL, width_pt=0.9)
            add_icon_fit(s2, ram_fit_p, 9.95, 2.75, 0.72, 0.72)
            add_icon_fit(s2, spd_p, 9.95, 3.65, 0.72, 0.72)
            add_icon_fit(s2, thm_p, 9.95, 4.55, 0.72, 0.72)
            add_glued_connector(s2, spec_box, eng_pic, src_site=3, dst_site=1, color=FLOW_NAVY, width_pt=2.2, label="7B/8K In")
            add_glued_connector(s2, eng_pic, out_zone, src_site=3, dst_site=1, color=TEAL, width_pt=2.4, label="Decode")
            top_src = add_soft_tint_zone(s2, 4.20, 1.25, 4.65, 0.85, fill_hex="FEF2F2", border_hex=CORAL)
            top_dst = add_soft_tint_zone(s2, 9.75, 1.25, 3.15, 0.85, fill_hex="E6F4F1", border_hex=TEAL)
            add_glued_connector(s2, top_src, top_dst, color=CORAL, width_pt=2.0, label="Solved")
            add_bottom_arrow_banner(s2, 0.40, 6.25, 12.53, 0.55, text="Joint engine clears cap cleanly.", fill_hex="E6F4F1")

            out_pptx = tmp_p / "v3_prim_smoke.pptx"
            prs.save(str(out_pptx))

            check_prs = Presentation(str(out_pptx))
            cxn_count = 0
            svg_blip_count = 0
            dot_count = 0
            custgeom_count = 0
            for sld in check_prs.slides:
                for shp in sld.shapes:
                    el = shp._element
                    custgeom_count += len(el.xpath(".//*[local-name()='custGeom']"))
                    if el.tag == qn("p:cxnSp"):
                        cxn_count += 1
                        self.assertEqual(len(el.xpath(".//*[local-name()='stCxn']")), 1)
                        self.assertEqual(len(el.xpath(".//*[local-name()='endCxn']")), 1)
                        ln = el.xpath(".//*[local-name()='ln']")[0]
                        self.assertEqual(ln.get("cap"), "rnd")
                        child_tags = [etree.QName(ch).localname for ch in ln]
                        self.assertLess(child_tags.index("round"), child_tags.index("tailEnd"))
                    if el.tag == qn("p:pic"):
                        svg_blip_count += len(el.xpath(".//*[local-name()='svgBlip']"))
                    if getattr(shp, "shape_type", None) == 1 and getattr(shp, "auto_shape_type", None) == 9:
                        dot_count += 1
                    if getattr(shp, "has_text_frame", False) and shp.name.startswith("TextBox"):
                        self.assertEqual(shp.text_frame.auto_size, MSO_AUTO_SIZE.NONE)

            self.assertEqual(cxn_count, 3)
            self.assertEqual(svg_blip_count, 7 if use_real else 8)
            self.assertEqual(dot_count, 2)
            self.assertEqual(custgeom_count, 0)

    def test_template_mode_parameterization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prs = new_cycu_presentation()
            sld = add_pure_white_slide(prs)
            tb = add_textbox(sld, 0.5, 1.1, 4.0, 0.4, "Custom Font Text", font_name="Georgia", color="8C1515")
            rl = add_rich_lines(sld, 0.5, 1.6, 4.0, 0.5, [("Lead: ", "2F5D50", "Detail")], font_name="Georgia")
            hs = add_highlighted_sentence(sld, 0.5, 2.2, 6.0, 0.4, [("Highlight ", "8C1515", True), ("body", "1F2937", False)], font_name="Georgia")
            arr = add_block_flow_arrow(sld, 0.5, 2.8, 1.5, 0.45, fill_hex="8C1515", label="Step", font_name="Georgia")
            dst = add_soft_tint_zone(sld, 3.0, 2.7, 2.0, 0.7, fill_hex="F5F3EE", border_hex="8C1515")
            add_glued_connector(sld, arr, dst, color="2F5D50", label="Flow", font_name="Georgia")
            ban = add_bottom_arrow_banner(sld, 0.5, 6.2, 12.0, 0.5, text="Georgia Synthesis", fill_hex="F5F3EE", text_hex="8C1515", font_name="Georgia")
            tbl_shp = add_booktabs_table(
                sld,
                0.5,
                3.6,
                8.0,
                2.0,
                headers=["Method", "Score", "Notes"],
                rows=[["Baseline", "72%", "Prior"], ["Proposed", "91%", "Best"]],
                col_widths_in=[2.5, 1.5, 4.0],
                font_name="Georgia",
                header_color="8C1515",
                accent_color="2F5D50",
                highlight_color="B24C24",
                border_color="8C1515",
            )
            out_p = Path(tmp) / "template_mode_param.pptx"
            prs.save(str(out_p))

            reopened = Presentation(str(out_p))
            rs = reopened.slides[0]
            checked_georgia = 0
            for sh in rs.shapes:
                if sh.has_text_frame and (sh.text_frame.text or "").strip():
                    for p in sh.text_frame.paragraphs:
                        for r in p.runs:
                            self.assertEqual(r.font.name, "Georgia", f"Expected Georgia on {sh.name}, got {r.font.name}")
                            checked_georgia += 1
                if sh.has_table:
                    t = sh.table
                    for r_idx, row in enumerate(t.rows):
                        for c_idx, cell in enumerate(row.cells):
                            for p in cell.text_frame.paragraphs:
                                self.assertEqual(p.font.name, "Georgia")
                                checked_georgia += 1
                    self.assertEqual(str(t.cell(0, 0).text_frame.paragraphs[0].font.color.rgb), "8C1515")
                    self.assertEqual(str(t.cell(2, 1).text_frame.paragraphs[0].font.color.rgb), "B24C24")
                    self.assertEqual(str(t.cell(2, 2).text_frame.paragraphs[0].font.color.rgb), "2F5D50")
            self.assertGreaterEqual(checked_georgia, 10)
            self.assertIsNotNone(tb)
            self.assertIsNotNone(rl)
            self.assertIsNotNone(hs)
            self.assertIsNotNone(ban)
            self.assertIsNotNone(tbl_shp)

    def test_eval_cycu_slide_collision_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            empty_pngs = tmp_p / "empty_pngs"
            empty_pngs.mkdir()

            # (a) Synthetic TextBox-vs-Fat Fork Spine collision
            prs_fork = new_cycu_presentation()
            s_fork = add_pure_white_slide(prs_fork)
            add_cycu_chrome(s_fork, "01 · SYNTHETIC FORK COLLISION TEST", "Synthetic fork collision deck", "1 / 1")
            add_fat_fork(s_fork, x_left=6.50, y_in=3.80, x_split=7.38, x_right=8.10, y_branches=[3.00, 4.60])
            add_textbox(s_fork, 6.90, 3.60, 1.40, 0.35, "Crosses Spine", pt=12.0, bold=True)
            p_fork = tmp_p / "fork_collision.pptx"
            prs_fork.save(str(p_fork))
            res_fork = score_deck_v3(p_fork, empty_pngs)
            cross_fork = res_fork["slide_diagnostics"][0]["crossings"]
            self.assertTrue(any("Fat Fork Spine" in c for c in cross_fork), f"Expected Fat Fork Spine crossing, got {cross_fork}")

            # (b) Synthetic TextBox-vs-TextBox ink overlap
            prs_tb = new_cycu_presentation()
            s_tb = add_pure_white_slide(prs_tb)
            add_cycu_chrome(s_tb, "01 · SYNTHETIC TEXTBOX COLLISION TEST", "Synthetic textbox overlap deck", "1 / 1")
            add_textbox(s_tb, 4.00, 3.00, 3.00, 0.40, "First overlapping body label", pt=12.0)
            add_textbox(s_tb, 6.75, 3.15, 2.50, 0.40, "Second overlapping label", pt=12.0)
            p_tb = tmp_p / "tb_collision.pptx"
            prs_tb.save(str(p_tb))
            res_tb = score_deck_v3(p_tb, empty_pngs)
            cross_tb = res_tb["slide_diagnostics"][0]["crossings"]
            self.assertTrue(any("ov=" in c for c in cross_tb), f"Expected TextBox-vs-TextBox overlap, got {cross_tb}")

        # (c) Verify zero false-alarm crossings on iter_05_team & iter_03 Edge LLM
        iter05_pptx = HILLCLIMB_DIR / "iter_05_team" / "Intro Prototype V3 - MBR 2 Slides (Team Brief Final).pptx"
        iter05_pngs = HILLCLIMB_DIR / "iter_05_team" / "png_mbr"
        if iter05_pptx.is_file():
            res05 = score_deck_v3(iter05_pptx, iter05_pngs)
            for sd in res05["slide_diagnostics"]:
                self.assertEqual(sd["crossings"], [], f"False alarm on iter_05_team slide {sd['slide']}: {sd['crossings']}")

        iter03_llm_pptx = HILLCLIMB_DIR / "iter_03" / "Intro Prototype V3 - Edge LLM 2 Slides.pptx"
        iter03_llm_pngs = HILLCLIMB_DIR / "iter_03" / "png_llm"
        if iter03_llm_pptx.is_file():
            res03 = score_deck_v3(iter03_llm_pptx, iter03_llm_pngs)
            for sd in res03["slide_diagnostics"]:
                self.assertEqual(sd["crossings"], [], f"False alarm on iter_03 LLM slide {sd['slide']}: {sd['crossings']}")


if __name__ == "__main__":
    unittest.main()

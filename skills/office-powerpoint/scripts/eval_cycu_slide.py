#!/usr/bin/env python3
"""CYCU Decision 2-B Deterministic Evaluation Harness V3 (50.0 max points).

Calibrated against 4 CYCU professor reference photos and Decision 2-B
(Controlled Soft CYCU Tint + native directional block arrows) across 5 axes:
  1. spatial_density_12         (12.0 pts)
  2. projector_typography_10    (10.0 pts)
  3. hero_scale_flow_8          ( 8.0 pts)
  4. topology_glue_editability_12 (12.0 pts)
  5. style_antihack_8           ( 8.0 pts)
"""

from __future__ import annotations

import argparse
import json
import math
import posixpath
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pptx
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

PPTX_TOOL = Path(r"~/.gemini/config/skills/office-powerpoint\scripts\pptx_tool.py")

# Active workspace coordinates (16:9 13.333" x 7.5")
WS_X0, WS_X1 = 0.35, 12.98
WS_Y0, WS_Y1 = 1.00, 6.95

RECT_TYPES = {
    MSO_AUTO_SHAPE_TYPE.RECTANGLE,
    MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE,
}

BLOCK_ARROW_TYPES = {
    MSO_AUTO_SHAPE_TYPE.RIGHT_ARROW,
    MSO_AUTO_SHAPE_TYPE.LEFT_ARROW,
    MSO_AUTO_SHAPE_TYPE.UP_ARROW,
    MSO_AUTO_SHAPE_TYPE.DOWN_ARROW,
    MSO_AUTO_SHAPE_TYPE.CHEVRON,
    MSO_AUTO_SHAPE_TYPE.PENTAGON,
    MSO_AUTO_SHAPE_TYPE.NOTCHED_RIGHT_ARROW,
    MSO_AUTO_SHAPE_TYPE.STRIPED_RIGHT_ARROW,
}

_FONT_CACHE: dict[tuple[str, bool], ImageFont.FreeTypeFont | None] = {}


def _load_pil_font(family: str = "Calibri", bold: bool = False) -> ImageFont.FreeTypeFont | None:
    key = (family.lower(), bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    win_fonts = Path(r"C:\Windows\Fonts")
    candidates: list[Path] = []
    low = family.lower()
    if "arial" in low:
        candidates = [win_fonts / ("arialbd.ttf" if bold else "arial.ttf")]
    elif "segoe" in low:
        candidates = [win_fonts / ("segoeuib.ttf" if bold else "segoeui.ttf")]
    elif "times" in low:
        candidates = [win_fonts / ("timesbd.ttf" if bold else "times.ttf")]
    candidates.extend([
        win_fonts / ("calibrib.ttf" if bold else "calibri.ttf"),
        win_fonts / ("arialbd.ttf" if bold else "arial.ttf"),
    ])
    loaded = None
    for p in candidates:
        if p.is_file():
            try:
                loaded = ImageFont.truetype(str(p), 100)
                break
            except Exception:
                continue
    _FONT_CACHE[key] = loaded
    return loaded


def _char_advance_pt(ch: str, font_pt: float) -> float:
    if ch in " il1.,:;!|'":
        return 0.26 * font_pt
    if ch in "mwMW@%":
        return 0.72 * font_pt
    if "\u4e00" <= ch <= "\u9fff":
        return 1.00 * font_pt
    return (0.56 if ch.isupper() else 0.45) * font_pt


def _run_width_pt(text: str, font_pt: float, family: str = "Calibri", bold: bool = False) -> float:
    if not text:
        return 0.0
    pil_f = _load_pil_font(family, bold=bold)
    if pil_f is not None:
        try:
            return (float(pil_f.getlength(text)) / 100.0) * font_pt
        except Exception:
            pass
    return sum(_char_advance_pt(ch, font_pt) for ch in text) * (1.06 if bold else 1.0)


def _hex_to_rgb_tuple(hex_str: str) -> tuple[int, int, int]:
    clean = (hex_str or "000000").strip().lstrip("#").upper()
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    if len(clean) != 6:
        return (0, 0, 0)
    try:
        return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))
    except ValueError:
        return (0, 0, 0)


def _bt709_luminance(hex_str: str) -> float:
    r, g, b = _hex_to_rgb_tuple(hex_str)
    def _lin(c255: int) -> float:
        c = c255 / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _bt709_contrast(hex_a: str, hex_b: str) -> float:
    la = _bt709_luminance(hex_a)
    lb = _bt709_luminance(hex_b)
    lmax, lmin = max(la, lb), min(la, lb)
    return (lmax + 0.05) / (lmin + 0.05)


def _extract_theme_colors(pptx_path: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    try:
        with zipfile.ZipFile(pptx_path, "r") as zf:
            theme_files = [n for n in zf.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml")]
            if not theme_files:
                return mapping
            root = ET.fromstring(zf.read(theme_files[0]))
            for el in root.iter():
                tag = el.tag.split("}")[-1]
                if tag in {"dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"}:
                    for ch in el:
                        ctag = ch.tag.split("}")[-1]
                        if ctag == "srgbClr" and ch.get("val"):
                            mapping[tag] = ch.get("val", "").upper()
                        elif ctag == "sysClr" and ch.get("lastClr"):
                            mapping[tag] = ch.get("lastClr", "").upper()
            if "dk1" in mapping:
                mapping["tx1"] = mapping["dk1"]
            if "lt1" in mapping:
                mapping["bg1"] = mapping["lt1"]
            if "dk2" in mapping:
                mapping["tx2"] = mapping["dk2"]
            if "lt2" in mapping:
                mapping["bg2"] = mapping["lt2"]
    except Exception:
        pass
    return mapping


def _color_obj_to_hex(color_obj: Any, theme_map: dict[str, str], default: str | None = None) -> str | None:
    if color_obj is None:
        return default
    try:
        ctype = color_obj.type
        if ctype == 1:  # MSO_COLOR_TYPE.RGB
            return str(color_obj.rgb).upper()
        if ctype == 2:  # MSO_COLOR_TYPE.SCHEME
            tc = str(color_obj.theme_color).split(".")[-1].lower()
            key_map = {
                "dark_1": "dk1", "light_1": "lt1", "dark_2": "dk2", "light_2": "lt2",
                "text_1": "tx1", "background_1": "bg1", "text_2": "tx2", "background_2": "bg2",
                "accent_1": "accent1", "accent_2": "accent2", "accent_3": "accent3",
                "accent_4": "accent4", "accent_5": "accent5", "accent_6": "accent6",
            }
            for k, mapped in key_map.items():
                if k in tc and mapped in theme_map:
                    return theme_map[mapped]
    except Exception:
        pass
    return default


def _rgb_hex_from_fill(fill: Any, theme_map: dict[str, str] | None = None) -> str | None:
    try:
        if fill.type == 1:  # MSO_FILL.SOLID
            return _color_obj_to_hex(fill.fore_color, theme_map or {}, default="NON_WHITE")
    except Exception:
        pass
    return None


def _shape_line_info(shape: Any) -> tuple[bool, float, bool]:
    """Return (has_visible_line, width_pt, is_dashed)."""
    has_line = False
    w_pt = 0.0
    is_dashed = False
    try:
        ln = shape.line
        if ln.fill.type == 1:
            w_pt = (ln.width or 0) / 12700.0
            has_line = w_pt > 0.1
    except Exception:
        pass
    try:
        spPr = shape._element.find(pptx.oxml.ns.qn("p:spPr"))
        if spPr is not None:
            ln_el = spPr.find(pptx.oxml.ns.qn("a:ln"))
            if ln_el is not None and ln_el.find(pptx.oxml.ns.qn("a:prstDash")) is not None:
                is_dashed = True
    except Exception:
        pass
    return has_line, w_pt, is_dashed


def _has_shadow(shape: Any) -> bool:
    try:
        if shape.shadow.inherit:
            return True
    except Exception:
        pass
    try:
        spPr = shape._element.find(pptx.oxml.ns.qn("p:spPr"))
        if spPr is not None:
            eff = spPr.find(pptx.oxml.ns.qn("a:effectLst"))
            if eff is not None and eff.find(pptx.oxml.ns.qn("a:outerShdw")) is not None:
                return True
    except Exception:
        pass
    return False


def _cell_fill_hex(cell: Any, theme_map: dict[str, str]) -> str | None:
    tcPr = cell._tc.find(pptx.oxml.ns.qn("a:tcPr"))
    if tcPr is None:
        return None
    sf = tcPr.find(pptx.oxml.ns.qn("a:solidFill"))
    if sf is None:
        return None
    srgb = sf.find(pptx.oxml.ns.qn("a:srgbClr"))
    if srgb is not None:
        return srgb.get("val", "").upper()
    scheme = sf.find(pptx.oxml.ns.qn("a:schemeClr"))
    if scheme is not None:
        val = scheme.get("val", "")
        return theme_map.get(val, "NON_WHITE")
    return "NON_WHITE"


def _cell_border_info(cell: Any, side: str) -> tuple[bool, str | None, float]:
    tcPr = cell._tc.find(pptx.oxml.ns.qn("a:tcPr"))
    if tcPr is None:
        return False, None, 0.0
    ln = tcPr.find(pptx.oxml.ns.qn(f"a:ln{side.upper()}"))
    if ln is None or ln.find(pptx.oxml.ns.qn("a:noFill")) is not None:
        return False, None, 0.0
    w_pt = int(ln.get("w", "0")) / 12700.0
    sf = ln.find(pptx.oxml.ns.qn("a:solidFill"))
    if w_pt <= 0 or sf is None:
        return False, None, 0.0
    srgb = sf.find(pptx.oxml.ns.qn("a:srgbClr"))
    col = srgb.get("val", "").upper() if srgb is not None else None
    return True, col, w_pt


def _estimate_text_metrics(shp: Any) -> dict[str, Any]:
    """Estimate wrapped lines, used line-ink area, and spill risk using 1.18x slack."""
    tf = shp.text_frame
    w_pt = max(12.0, (shp.width or 0) / 12700.0)
    h_pt = max(6.0, (shp.height or 0) / 12700.0)
    ml = (tf.margin_left or 0) / 12700.0
    mr = (tf.margin_right or 0) / 12700.0
    mt = (tf.margin_top or 0) / 12700.0
    mb = (tf.margin_bottom or 0) / 12700.0
    usable_w = max(12.0, w_pt - ml - mr)
    word_wrap = bool(tf.word_wrap)

    total_lines = 0
    total_h_pt = mt + mb
    max_line_w_pt = 0.0
    max_raw_line_w_pt = 0.0
    line_area_sq_in = 0.0
    raw_adv_overflow = False

    for p in tf.paragraphs:
        txt = (p.text or "").strip()
        if not txt:
            continue
        p_pt = p.font.size.pt if (p.font and p.font.size) else None
        p_fam = (p.font.name if (p.font and p.font.name) else "Calibri")
        p_bold = bool(p.font and p.font.bold)

        # Build styled chunks across runs and split on explicit line breaks
        chunks: list[tuple[str, float, str, bool]] = []
        if p.runs:
            for r in p.runs:
                rt = r.text or ""
                if not rt:
                    continue
                rpt = r.font.size.pt if (r.font and r.font.size) else (p_pt or 11.0)
                rfam = (r.font.name if (r.font and r.font.name) else p_fam) or "Calibri"
                rbold = bool(r.font.bold) if (r.font and r.font.bold is not None) else p_bold
                chunks.append((rt, rpt, rfam, rbold))
        else:
            chunks.append((txt, p_pt or 11.0, p_fam, p_bold))

        # Split into explicit lines on \n / \x0b
        explicit_lines: list[list[tuple[str, float, str, bool]]] = [[]]
        for rt, rpt, rfam, rbold in chunks:
            parts = re.split(r"[\n\x0b]", rt)
            for idx_part, part in enumerate(parts):
                if idx_part > 0:
                    explicit_lines.append([])
                if part:
                    explicit_lines[-1].append((part, rpt, rfam, rbold))

        for line_runs in explicit_lines:
            if not line_runs:
                continue
            adv_pt = sum(_run_width_pt(t, pt, fam, b) for t, pt, fam, b in line_runs)
            max_raw_line_w_pt = max(max_raw_line_w_pt, adv_pt)
            line_max_pt = max(pt for _, pt, _, _ in line_runs)
            line_h_pt = line_max_pt * 1.18
            if not word_wrap:
                n_l = 1
                if adv_pt > usable_w * 1.18:
                    raw_adv_overflow = True
                used_w = min(usable_w, adv_pt)
                line_area_sq_in += (used_w / 72.0) * (line_h_pt / 72.0)
                max_line_w_pt = max(max_line_w_pt, used_w)
            else:
                n_l = max(1, math.ceil(adv_pt / usable_w))
                rem = adv_pt
                for _ in range(n_l):
                    lw = min(usable_w, rem)
                    line_area_sq_in += (lw / 72.0) * (line_h_pt / 72.0)
                    max_line_w_pt = max(max_line_w_pt, lw)
                    rem = max(0.0, rem - usable_w)
            total_lines += n_l
            total_h_pt += n_l * line_h_pt
        if p.space_after:
            total_h_pt += p.space_after.pt

    spill_risk = (total_h_pt > h_pt * 1.18) or raw_adv_overflow
    return {
        "lines": total_lines,
        "est_w_in": (ml + mr + max_line_w_pt) / 72.0,
        "raw_w_in": (ml + mr + max_raw_line_w_pt) / 72.0 if word_wrap is False else (ml + mr + max_line_w_pt) / 72.0,
        "est_h_in": total_h_pt / 72.0,
        "box_h_in": h_pt / 72.0,
        "line_area_sq_in": line_area_sq_in,
        "spill_risk": spill_risk,
        "spill_reason": "w_overflow" if raw_adv_overflow and not (total_h_pt > h_pt * 1.18) else "h_overflow",
    }


def _liang_barsky_intersects(
    x1: float, y1: float, x2: float, y2: float,
    rx1: float, ry1: float, rx2: float, ry2: float,
) -> bool:
    if rx2 <= rx1 or ry2 <= ry1:
        return False
    dx = x2 - x1
    dy = y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in (
        (-dx, x1 - rx1),
        (dx, rx2 - x1),
        (-dy, y1 - ry1),
        (dy, ry2 - y1),
    ):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 < t1


def _point_to_box_dist(px: float, py: float, box: tuple[float, float, float, float]) -> float:
    x1, y1, x2, y2 = box
    dx = max(x1 - px, 0.0, px - x2)
    dy = max(y1 - py, 0.0, py - y2)
    return math.hypot(dx, dy)


def _point_to_segment_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    vx, vy = x2 - x1, y2 - y1
    wx, wy = px - x1, py - y1
    c1 = vx * wx + vy * wy
    if c1 <= 0.0:
        return math.hypot(px - x1, py - y1)
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - x2, py - y2)
    b = c1 / c2
    bx, by = x1 + b * vx, y1 + b * vy
    return math.hypot(px - bx, py - by)


def _rect_overlap_area(ax1: float, ay1: float, ax2: float, ay2: float, bx1: float, by1: float, bx2: float, by2: float) -> float:
    ix = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    iy = max(0.0, min(ay2, by2) - max(ay1, by1))
    return ix * iy


def _textbox_ink_bbox(shp: Any, t_metrics: dict[str, Any]) -> tuple[float, float, float, float]:
    x = shp.left / 914400.0
    y = shp.top / 914400.0
    w = shp.width / 914400.0
    h = shp.height / 914400.0
    tf = shp.text_frame
    ml = (tf.margin_left or 0) / 914400.0
    mr = (tf.margin_right or 0) / 914400.0
    mt = (tf.margin_top or 0) / 914400.0
    mb = (tf.margin_bottom or 0) / 914400.0
    ew = min(w, t_metrics["est_w_in"])
    eh = min(h, t_metrics["est_h_in"])
    inner_w = max(0.0, ew - ml - mr)
    inner_h = max(0.0, eh - mt - mb)
    aligns = {p.alignment for p in tf.paragraphs if (p.text or "").strip()}
    if aligns == {PP_ALIGN.CENTER}:
        ix1 = x + ml + max(0.0, (w - ml - mr - inner_w) / 2.0)
    elif aligns == {PP_ALIGN.RIGHT}:
        ix1 = x + w - mr - inner_w
    else:
        ix1 = x + ml
    ix2 = min(x + w, ix1 + inner_w)
    anchor = getattr(tf, "vertical_anchor", None)
    if anchor == MSO_ANCHOR.MIDDLE:
        iy1 = y + mt + max(0.0, (h - mt - mb - inner_h) / 2.0)
    elif anchor == MSO_ANCHOR.BOTTOM:
        iy1 = y + h - mb - inner_h
    else:
        iy1 = y + mt
    iy2 = min(y + h, iy1 + inner_h)
    return (ix1, iy1, ix2, iy2)


def _connector_endpoints(shp: Any) -> tuple[tuple[float, float], tuple[float, float], str | None, str | None, float]:
    x = shp.left / 914400.0
    y = shp.top / 914400.0
    w = shp.width / 914400.0
    h = shp.height / 914400.0
    el = shp._element
    spPr = el.find(pptx.oxml.ns.qn("p:spPr"))
    xfrm = spPr.find(pptx.oxml.ns.qn("a:xfrm")) if spPr is not None else None
    fh = (xfrm.get("flipH") == "1") if xfrm is not None else False
    fv = (xfrm.get("flipV") == "1") if xfrm is not None else False
    x1, x2 = (x + w, x) if fh else (x, x + w)
    y1, y2 = (y + h, y) if fv else (y, y + h)

    st_id = end_id = None
    nv = el.find(pptx.oxml.ns.qn("p:nvCxnSpPr"))
    if nv is not None:
        cpr = nv.find(pptx.oxml.ns.qn("p:cNvCxnSpPr"))
        if cpr is not None:
            st = cpr.find(pptx.oxml.ns.qn("a:stCxn"))
            en = cpr.find(pptx.oxml.ns.qn("a:endCxn"))
            if st is not None:
                st_id = st.get("id")
            if en is not None:
                end_id = en.get("id")
    w_pt = 0.0
    try:
        if shp.line.width:
            w_pt = shp.line.width / 12700.0
    except Exception:
        pass
    return (x1, y1), (x2, y2), st_id, end_id, w_pt


def _audit_svg_blips(pptx_path: Path, prs: Presentation, selected_slides: list[int]) -> dict[int, dict[str, Any]]:
    """Inspect asvg:svgBlip relations & Content_Types integrity per slide."""
    out: dict[int, dict[str, Any]] = {}
    with zipfile.ZipFile(pptx_path, "r") as zf:
        names = set(zf.namelist())
        ct_xml = zf.read("[Content_Types].xml").decode("utf-8", errors="replace")
        has_svg_default = bool(re.search(r'<Default[^>]+Extension=["\']svg["\']', ct_xml, re.I))
        override_svgs = set(re.findall(r'<Override[^>]+PartName=["\']([^"\']+)["\'][^>]+ContentType=["\']image/svg\+xml["\']', ct_xml, re.I))

        for s_idx in selected_slides:
            slide = prs.slides[s_idx - 1]
            rels_path = f"ppt/slides/_rels/slide{s_idx}.xml.rels"
            rel_map: dict[str, str] = {}
            if rels_path in names:
                try:
                    rroot = ET.fromstring(zf.read(rels_path))
                    for rel in rroot:
                        rid = rel.get("Id", "")
                        tgt = rel.get("Target", "")
                        if rid and tgt:
                            norm = posixpath.normpath(tgt.lstrip("/") if tgt.startswith("/") else posixpath.join("ppt/slides", tgt))
                            rel_map[rid] = norm
                except Exception:
                    pass

            pic_count = 0
            valid_svg = 0
            broken: list[str] = []
            for shp in slide.shapes:
                if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    pic_count += 1
                    blips = [el for el in shp._element.iter() if el.tag.endswith("svgBlip")]
                    if blips:
                        r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                        rid = blips[0].get(f"{{{r_ns}}}embed") or blips[0].get("r:embed")
                        if not rid or rid not in rel_map:
                            broken.append(f"{shp.name}:missing_rel({rid})")
                            continue
                        target_zip = rel_map[rid]
                        if target_zip not in names:
                            broken.append(f"{shp.name}:missing_part({target_zip})")
                            continue
                        opc_p = "/" + target_zip
                        if not (has_svg_default or opc_p in override_svgs):
                            broken.append(f"{shp.name}:missing_content_type({opc_p})")
                            continue
                        valid_svg += 1
            out[s_idx] = {"pic_count": pic_count, "valid_svg": valid_svg, "broken": broken}
    return out


def _run_pptx_validator(pptx_path: Path) -> tuple[int, int]:
    proc = subprocess.run(
        [sys.executable, str(PPTX_TOOL), "validate", str(pptx_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    val_out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    val_errors = len(re.findall(r"\[ERROR\]", val_out))
    val_antislop = len(re.findall(r"\[WARN\]\[Anti-Slop\]", val_out))
    return val_errors, val_antislop


def score_deck_v3(pptx_path: Path, png_dir: Path, slide_indices: list[int] | None = None) -> dict[str, Any]:
    prs = Presentation(str(pptx_path))
    slide_w_in = prs.slide_width / 914400.0
    slide_h_in = prs.slide_height / 914400.0
    slide_area = slide_w_in * slide_h_in
    selected = slide_indices if slide_indices else list(range(1, len(prs.slides) + 1))

    theme_map = _extract_theme_colors(pptx_path)
    svg_audit = _audit_svg_blips(pptx_path, prs, selected)
    all_pngs = sorted(png_dir.glob("*.png")) if png_dir.is_dir() else []

    slide_diags: list[dict[str, Any]] = []
    slide_40_vectors: list[np.ndarray] = []

    # Per-slide axis accumulators
    ax1_scores: list[float] = []
    ax2_no_tbl_scores: list[float] = []
    ax3_non_div_scores: list[float] = []
    ax4_scores: list[float] = []
    ax5_non_val_scores: list[float] = []
    all_table_body_pts: list[float] = []

    for s_idx in selected:
        slide = prs.slides[s_idx - 1]

        # Canvas background hex
        canvas_hex = "FFFFFF"
        non_white_canvas = False
        try:
            bg_fill = slide.background.fill
            if bg_fill.type == 1:
                hx = _color_obj_to_hex(bg_fill.fore_color, theme_map, "FFFFFF") or "FFFFFF"
                canvas_hex = hx
                if hx != "FFFFFF":
                    non_white_canvas = True
        except Exception:
            pass

        # Pre-pass shapes for background backdrop check & z-order color lookup
        shapes_list = list(slide.shapes)
        z_filled_shapes: list[tuple[int, tuple[float, float, float, float], str]] = []
        for idx_s, shp in enumerate(shapes_list):
            x, y, w, h = shp.left / 914400.0, shp.top / 914400.0, shp.width / 914400.0, shp.height / 914400.0
            area = w * h
            fh = _rgb_hex_from_fill(getattr(shp, "fill", None), theme_map)
            if area >= 0.75 * slide_area:
                if fh and fh != "FFFFFF":
                    non_white_canvas = True
                    canvas_hex = fh
                continue
            if fh and fh != "NON_WHITE":
                z_filled_shapes.append((idx_s, (x, y, x + w, y + h), fh))

        # Collect structural containers, connectors, pictures, tables, textboxes
        g20_eff = np.zeros((20, 20), dtype=bool)
        g20_raw = np.zeros((20, 20), dtype=bool)
        gad_grid = np.zeros((112, 200), dtype=bool)
        g40_cont = np.zeros((5, 8), dtype=float)
        m_eff = 0

        elem_40_areas: list[tuple[str, float]] = []
        connectors: list[dict[str, Any]] = []
        flow_bars: list[dict[str, Any]] = []
        target_boxes: list[tuple[str, tuple[float, float, float, float], str]] = []
        textboxes_info: list[dict[str, Any]] = []
        pic_bboxes: list[tuple[float, float, float, float]] = []
        table_bboxes: list[tuple[float, float, float, float]] = []
        rect_candidates: list[dict[str, Any]] = []

        body_words = 0
        has_table = False
        fat_arrow_count = 0
        shadow_count = 0
        pill_count = 0
        soft_tint_count = 0
        bento_violations: list[str] = []
        contrast_warns: list[str] = []
        contrast_fails = 0
        soft_tint_low_cr = 0
        booktabs_violations: list[str] = []
        table_body_pts: list[float] = []
        title_pt: float | None = None

        body_total_chars = 0
        body_ge12_chars = 0
        min_body_pt: float | None = None
        tiny_run_count = 0
        total_body_runs = 0

        max_pic_w = 0.0
        max_pic_h = 0.0
        big_visual_count = 0
        editable_count = 0

        for idx_s, shp in enumerate(shapes_list):
            x = shp.left / 914400.0
            y = shp.top / 914400.0
            w = shp.width / 914400.0
            h = shp.height / 914400.0
            area = w * h
            bbox = (x, y, x + w, y + h)

            if area >= 0.75 * slide_area:
                continue

            is_conn = shp.shape_type == MSO_SHAPE_TYPE.LINE
            has_line, line_w_pt, is_dashed = _shape_line_info(shp)
            fill_hex = _rgb_hex_from_fill(getattr(shp, "fill", None), theme_map)
            is_thin_rule = (not is_conn) and (min(w, h) <= 0.06)

            if not is_thin_rule and (fill_hex is not None or has_line or is_conn):
                if _has_shadow(shp):
                    shadow_count += 1

            # --- Connectors ---
            if is_conn:
                p1, p2, st_id, end_id, cw_pt = _connector_endpoints(shp)
                connectors.append({
                    "name": shp.name,
                    "p1": p1,
                    "p2": p2,
                    "st_id": st_id,
                    "end_id": end_id,
                    "w_pt": cw_pt,
                })
                # Project connector onto 20x20 grid
                for r in range(20):
                    cy0 = WS_Y0 + (WS_Y1 - WS_Y0) * r / 20.0
                    cy1 = WS_Y0 + (WS_Y1 - WS_Y0) * (r + 1) / 20.0
                    if y + h < cy0 or y > cy1:
                        continue
                    for c in range(20):
                        cx0 = WS_X0 + (WS_X1 - WS_X0) * c / 20.0
                        cx1 = WS_X0 + (WS_X1 - WS_X0) * (c + 1) / 20.0
                        if x + w >= cx0 and x <= cx1:
                            g20_raw[r, c] = True
                            g20_eff[r, c] = True
                continue

            if is_thin_rule:
                continue

            # --- Pictures ---
            if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
                pic_bboxes.append(bbox)
                target_boxes.append((shp.name, bbox, "pic"))
                max_pic_w = max(max_pic_w, w)
                max_pic_h = max(max_pic_h, h)
                if max(w, h) >= 1.5:
                    big_visual_count += 1
                elem_40_areas.append((shp.name, area))

            # --- Tables ---
            if shp.has_table:
                has_table = True
                editable_count += 1
                tbl = shp.table
                table_bboxes.append(bbox)
                target_boxes.append((shp.name, bbox, "table"))
                elem_40_areas.append((shp.name, area))
                n_cols = len(tbl.columns)
                n_rows = len(tbl.rows)
                if n_cols > 5:
                    booktabs_violations.append(f"COL_EXCESS({n_cols}>5)")

                vert_rules = 0
                colored_cells = 0
                seam_ok = (n_rows < 3)

                for r in range(n_rows):
                    for c in range(n_cols):
                        cell = tbl.cell(r, c)
                        cfh = _cell_fill_hex(cell, theme_map)
                        if cfh is not None and cfh != "FFFFFF":
                            colored_cells += 1
                        has_l, _, _ = _cell_border_info(cell, "L")
                        has_r, _, _ = _cell_border_info(cell, "R")
                        if c > 0 and has_l:
                            vert_rules += 1
                        if c < n_cols - 1 and has_r:
                            vert_rules += 1

                        if r == n_rows - 1 and n_rows >= 3:
                            has_t, col_t, _ = _cell_border_info(cell, "T")
                            prev_b, prev_col_b, _ = _cell_border_info(tbl.cell(r - 1, c), "B")
                            if (has_t and col_t == "CBD5E1") or (prev_b and prev_col_b == "CBD5E1"):
                                seam_ok = True

                        # Table text typography & contrast
                        cell_bg = cfh if (cfh and cfh != "NON_WHITE") else "FFFFFF"
                        for p in cell.text_frame.paragraphs:
                            p_pt = p.font.size.pt if (p.font and p.font.size) else None
                            p_col = _color_obj_to_hex(p.font.color if p.font else None, theme_map, "000000") or "000000"
                            if p.runs:
                                for run in p.runs:
                                    if not (run.text or "").strip():
                                        continue
                                    rpt = run.font.size.pt if (run.font and run.font.size) else (p_pt or 10.5)
                                    if r >= 1:
                                        table_body_pts.append(rpt)
                                    rcol = _color_obj_to_hex(run.font.color if run.font else None, theme_map, p_col) or p_col
                                    cr = _bt709_contrast(rcol, cell_bg)
                                    if cr < 4.5:
                                        contrast_fails += 1
                                        contrast_warns.append(f"TABLE_R{r}C{c}:{cr:.2f}:1")
                            elif (p.text or "").strip():
                                pt_val = p_pt or 10.5
                                if r >= 1:
                                    table_body_pts.append(pt_val)
                                cr = _bt709_contrast(p_col, cell_bg)
                                if cr < 4.5:
                                    contrast_fails += 1
                                    contrast_warns.append(f"TABLE_R{r}C{c}:{cr:.2f}:1")

                if vert_rules > 0:
                    booktabs_violations.append(f"VERTICAL_RULES({vert_rules})")
                if colored_cells > 0:
                    booktabs_violations.append(f"COLORED_CELLS({colored_cells})")
                if not seam_ok:
                    booktabs_violations.append("MISSING_CBD5E1_LAST_ROW_SEAM")

            # --- AutoShapes ---
            is_hollow_container = False
            is_soft_tint_zone = False
            if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                ast = shp.auto_shape_type
                has_shp_text = bool(shp.has_text_frame and (shp.text_frame.text or "").strip())
                if not has_shp_text and w < 8.0 and (fill_hex is not None or has_line):
                    if ast in {
                        MSO_AUTO_SHAPE_TYPE.RIGHT_ARROW,
                        MSO_AUTO_SHAPE_TYPE.LEFT_ARROW,
                        MSO_AUTO_SHAPE_TYPE.DOWN_ARROW,
                        MSO_AUTO_SHAPE_TYPE.UP_ARROW,
                        MSO_AUTO_SHAPE_TYPE.CHEVRON,
                    } or (ast == MSO_AUTO_SHAPE_TYPE.RECTANGLE and min(w, h) <= 0.22 and max(w, h) >= 0.40):
                        flow_bars.append({"name": shp.name, "bbox": bbox})
                if ast in BLOCK_ARROW_TYPES:
                    fat_arrow_count += 1
                    target_boxes.append((shp.name, bbox, "arrow"))
                    elem_40_areas.append((shp.name, area))
                elif ast in RECT_TYPES:
                    has_nonwhite_fill = (fill_hex is not None and fill_hex != "FFFFFF")
                    if has_nonwhite_fill:
                        lum = _bt709_luminance(fill_hex) if fill_hex != "NON_WHITE" else 0.5
                        if area >= 0.8:
                            if lum >= 0.86 and (not has_line or line_w_pt <= 1.25):
                                is_soft_tint_zone = True
                                soft_tint_count += 1
                                if soft_tint_count > 2:
                                    bento_violations.append(f"{shp.name}:EXCESS_SOFT_TINT({soft_tint_count}>2)")
                            else:
                                if lum < 0.86:
                                    bento_violations.append(f"{shp.name}:LOW_LUMINANCE_CARD(L={lum:.2f}<0.86)")
                                if has_line and line_w_pt > 1.25:
                                    bento_violations.append(f"{shp.name}:THICK_BORDER({line_w_pt:.2f}pt)")
                        elif ast == MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE and min(w, h) > 0.15:
                            pill_count += 1
                    else:
                        if has_line and area >= 1.2:
                            is_hollow_container = True
                        elif has_line and ast == MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE and min(w, h) > 0.15 and y < 1.2:
                            pill_count += 1

                    if area >= 1.2 and (has_line or has_nonwhite_fill):
                        rect_candidates.append({
                            "name": shp.name,
                            "bbox": bbox,
                            "area": area,
                            "has_line": has_line,
                            "is_dashed": is_dashed,
                            "fill_hex": fill_hex,
                        })

            # --- Text Frame inspection (non-table shapes) ---
            ew, eh = w, h
            has_text = bool(shp.has_text_frame and (shp.text_frame.text or "").strip())
            if not shp.has_table and has_text:
                editable_count += 1
                txt_str = shp.text_frame.text.strip()
                t_metrics = _estimate_text_metrics(shp)
                ew = min(w, t_metrics["est_w_in"] + 0.08)
                eh = min(h, t_metrics["est_h_in"] + 0.06)

                # Pill check on small rounded uppercase top text shape
                if (
                    shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE
                    and getattr(shp, "auto_shape_type", None) == MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE
                    and len(txt_str) <= 25
                    and txt_str.isupper()
                    and h < 0.42
                    and y < 1.2
                ):
                    pill_count += 1

                # Container fill color beneath/around text for BT.709 check
                cx, cy = x + w / 2.0, y + h / 2.0
                bg_for_text = canvas_hex
                bg_is_soft_tint = False
                if fill_hex and fill_hex != "NON_WHITE":
                    bg_for_text = fill_hex
                    bg_is_soft_tint = (fill_hex != "FFFFFF")
                else:
                    for z_idx, (zx1, zy1, zx2, zy2), zhex in reversed(z_filled_shapes):
                        if z_idx < idx_s and zx1 <= cx <= zx2 and zy1 <= cy <= zy2:
                            bg_for_text = zhex
                            bg_is_soft_tint = (zhex != "FFFFFF")
                            break

                # Run-level font size & contrast
                shape_pts: list[float] = []
                shape_fams: list[str] = []
                shape_bolds: list[bool] = []
                for p in shp.text_frame.paragraphs:
                    p_txt = (p.text or "").strip()
                    if not p_txt:
                        continue
                    p_pt = p.font.size.pt if (p.font and p.font.size) else None
                    p_fam = (p.font.name if (p.font and p.font.name) else "Calibri") or "Calibri"
                    p_col = _color_obj_to_hex(p.font.color if p.font else None, theme_map, "000000") or "000000"
                    if p.runs:
                        for run in p.runs:
                            rtxt = run.text or ""
                            n_chars = len("".join(rtxt.split()))
                            if n_chars == 0:
                                continue
                            rpt = run.font.size.pt if (run.font and run.font.size) else (p_pt or 11.0)
                            rfam = (run.font.name if (run.font and run.font.name) else p_fam) or "Calibri"
                            rcol = _color_obj_to_hex(run.font.color if run.font else None, theme_map, p_col) or p_col
                            rbold = bool(run.font.bold) if (run.font and run.font.bold is not None) else bool(p.font and p.font.bold)
                            shape_pts.append(rpt)
                            shape_fams.append(rfam)
                            shape_bolds.append(rbold)

                            cr = _bt709_contrast(rcol, bg_for_text)
                            if cr < 4.5:
                                contrast_fails += 1
                                contrast_warns.append(f"{shp.name}:{cr:.2f}:1({rcol}_on_{bg_for_text})")
                            elif bg_is_soft_tint and cr < 7.0:
                                soft_tint_low_cr += 1
                                contrast_warns.append(f"{shp.name}:SOFT_TINT_{cr:.2f}:1(<7.0)")

                            if 1.00 <= y <= 6.95:
                                body_total_chars += n_chars
                                if rpt >= 12.0:
                                    body_ge12_chars += n_chars
                                min_body_pt = rpt if min_body_pt is None else min(min_body_pt, rpt)
                                total_body_runs += 1
                                if rpt < 10.5:
                                    tiny_run_count += 1
                    else:
                        n_chars = len("".join(p_txt.split()))
                        pt_val = p_pt or 11.0
                        shape_pts.append(pt_val)
                        shape_fams.append(p_fam)
                        shape_bolds.append(bool(p.font and p.font.bold))
                        cr = _bt709_contrast(p_col, bg_for_text)
                        if cr < 4.5:
                            contrast_fails += 1
                            contrast_warns.append(f"{shp.name}:{cr:.2f}:1")
                        elif bg_is_soft_tint and cr < 7.0:
                            soft_tint_low_cr += 1
                            contrast_warns.append(f"{shp.name}:SOFT_TINT_{cr:.2f}:1(<7.0)")
                        if 1.00 <= y <= 6.95:
                            body_total_chars += n_chars
                            if pt_val >= 12.0:
                                body_ge12_chars += n_chars
                            min_body_pt = pt_val if min_body_pt is None else min(min_body_pt, pt_val)
                            total_body_runs += 1
                            if pt_val < 10.5:
                                tiny_run_count += 1

                if y < 1.00 and shape_pts:
                    mx_pt = max(shape_pts)
                    if mx_pt >= 14.0 and (title_pt is None or mx_pt > title_pt):
                        title_pt = mx_pt

                if 1.00 <= y <= 6.95:
                    body_words += len(re.findall(r"\S+", txt_str))
                    dom_pt = max(set(shape_pts), key=shape_pts.count) if shape_pts else 11.0
                    dom_fam = max(set(shape_fams), key=shape_fams.count) if shape_fams else "Calibri"
                    dom_bold = bool(shape_bolds and (sum(1 for b in shape_bolds if b) >= len(shape_bolds) / 2.0))
                    textboxes_info.append({
                        "name": shp.name,
                        "shape_type": shp.shape_type,
                        "bbox": bbox,
                        "ink_bbox": _textbox_ink_bbox(shp, t_metrics),
                        "y": y,
                        "w": w,
                        "h": h,
                        "est_w": t_metrics["est_w_in"],
                        "raw_w": t_metrics["raw_w_in"],
                        "est_h": t_metrics["est_h_in"],
                        "line_area": t_metrics["line_area_sq_in"],
                        "lines": t_metrics["lines"],
                        "spill_risk": t_metrics["spill_risk"],
                        "spill_reason": t_metrics["spill_reason"],
                        "dom_pt": dom_pt,
                        "dom_fam": dom_fam,
                        "dom_bold": dom_bold,
                        "words": len(re.findall(r"\S+", txt_str)),
                        "text": txt_str,
                    })
                    if area >= 0.35 or len(re.findall(r"\S+", txt_str)) >= 3:
                        target_boxes.append((shp.name, bbox, "text"))
                    elem_40_areas.append((shp.name, ew * eh))

            elif not shp.has_table and shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and not is_hollow_container:
                editable_count += 1

            # --- Grid projections (20x20 raw/eff, GAD 200x112, 40-cell) ---
            if not shp.has_table and shp.shape_type != MSO_SHAPE_TYPE.PICTURE and not has_text and is_hollow_container:
                # Project hollow container only onto raw 20x20, not effective ink/GAD
                for r in range(20):
                    cy0 = WS_Y0 + (WS_Y1 - WS_Y0) * r / 20.0
                    cy1 = WS_Y0 + (WS_Y1 - WS_Y0) * (r + 1) / 20.0
                    if y + h <= cy0 or y >= cy1:
                        continue
                    for c in range(20):
                        cx0 = WS_X0 + (WS_X1 - WS_X0) * c / 20.0
                        cx1 = WS_X0 + (WS_X1 - WS_X0) * (c + 1) / 20.0
                        if x + w > cx0 and x < cx1:
                            g20_raw[r, c] = True
                continue

            if not (shp.has_table or shp.shape_type == MSO_SHAPE_TYPE.PICTURE or has_text or is_soft_tint_zone or (shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and shp.auto_shape_type in BLOCK_ARROW_TYPES)):
                continue

            for r in range(20):
                cy0 = WS_Y0 + (WS_Y1 - WS_Y0) * r / 20.0
                cy1 = WS_Y0 + (WS_Y1 - WS_Y0) * (r + 1) / 20.0
                if y + h <= cy0 or y >= cy1:
                    continue
                for c in range(20):
                    cx0 = WS_X0 + (WS_X1 - WS_X0) * c / 20.0
                    cx1 = WS_X0 + (WS_X1 - WS_X0) * (c + 1) / 20.0
                    if x + w > cx0 and x < cx1:
                        g20_raw[r, c] = True
                    if y + eh > cy0 and y < cy1 and x + ew > cx0 and x < cx1:
                        g20_eff[r, c] = True

            if y < WS_Y1 and (y + eh) > WS_Y0:
                if ((ew * eh) / slide_area) >= 0.03:
                    m_eff += 1
                ix0 = max(0, int(math.floor(x / slide_w_in * 200)))
                ix1 = min(200, int(math.ceil((x + ew) / slide_w_in * 200)))
                iy0 = max(0, int(math.floor(y / slide_h_in * 112)))
                iy1 = min(112, int(math.ceil((y + eh) / slide_h_in * 112)))
                gad_grid[iy0:iy1, ix0:ix1] = True

                for r in range(5):
                    cy0 = WS_Y0 + (WS_Y1 - WS_Y0) * r / 5.0
                    cy1 = WS_Y0 + (WS_Y1 - WS_Y0) * (r + 1) / 5.0
                    for c in range(8):
                        cx0 = WS_X0 + (WS_X1 - WS_X0) * c / 8.0
                        cx1 = WS_X0 + (WS_X1 - WS_X0) * (c + 1) / 8.0
                        ov = _rect_overlap_area(x, y, x + ew, y + eh, cx0, cy0, cx1, cy1)
                        g40_cont[r, c] += ov / ((cx1 - cx0) * (cy1 - cy0))

        g40_cont = np.clip(g40_cont, 0.0, 1.0)
        slide_40_vectors.append(g40_cont.flatten())

        # Embedded icons inside tables check
        icons_in_table = 0
        for tx1, ty1, tx2, ty2 in table_bboxes:
            for px1, py1, px2, py2 in pic_bboxes:
                pcx, pcy = (px1 + px2) / 2.0, (py1 + py2) / 2.0
                if tx1 <= pcx <= tx2 and ty1 <= pcy <= ty2:
                    icons_in_table += 1
        if icons_in_table > 0:
            booktabs_violations.append(f"ICONS_IN_TABLE({icons_in_table})")

        # Grid & third-emptiness metrics
        grid_fill = float(g20_eff.mean())
        grid_fill_raw = float(g20_raw.mean())
        row_centers = [WS_Y0 + (WS_Y1 - WS_Y0) * (r + 0.5) / 20.0 for r in range(20)]
        col_centers = [WS_X0 + (WS_X1 - WS_X0) * (c + 0.5) / 20.0 for c in range(20)]
        bot_rows = [r for r, yc in enumerate(row_centers) if yc >= 4.95]
        left_cols = [c for c, xc in enumerate(col_centers) if xc <= WS_X0 + (WS_X1 - WS_X0) / 3.0]
        right_cols = [c for c, xc in enumerate(col_centers) if xc >= WS_X1 - (WS_X1 - WS_X0) / 3.0]
        bottom_third_empty = 1.0 - float(g20_eff[bot_rows, :].mean())
        left_third_empty = 1.0 - float(g20_eff[:, left_cols].mean())
        right_third_empty = 1.0 - float(g20_eff[:, right_cols].mean())

        dead_zones: list[str] = []
        if bottom_third_empty > 0.80:
            dead_zones.append("DEAD_BOTTOM")
        if left_third_empty > 0.80:
            dead_zones.append("DEAD_LEFT")
        if right_third_empty > 0.80:
            dead_zones.append("DEAD_RIGHT")

        # GAD
        rho = float(gad_grid.mean())
        om = max(0.0, 1.0 - abs(rho - 0.40))
        fr = max(0.0, 1.0 - ((m_eff - 5) ** 2) / 8.0)
        gad = 0.62 * om + 0.38 * fr

        # Pixel checks on rendered PNG
        png_match = png_dir / f"slide_{s_idx:02d}.png"
        if not png_match.exists() and (s_idx - 1) < len(all_pngs):
            png_match = all_pngs[s_idx - 1]
        white_ratio = 1.0
        void_band = False
        stretched_thin = False
        if png_match.exists():
            im_full = Image.open(png_match).convert("RGB")
            arr_full = np.asarray(im_full)
            white_mask = (arr_full[:, :, 0] >= 248) & (arr_full[:, :, 1] >= 248) & (arr_full[:, :, 2] >= 248)
            white_ratio = float(np.mean(white_mask))

            # 96x54 pixel void band & column void
            arr_96 = np.asarray(im_full.resize((96, 54), Image.Resampling.BILINEAR), dtype=np.int16)
            # Pixel foreground = differs from pure white AND has edge/text/graphic contrast vs flat tint
            nonwhite_96 = (arr_96[:, :, 0] < 245) | (arr_96[:, :, 1] < 245) | (arr_96[:, :, 2] < 245)
            grad_h = np.abs(np.diff(arr_96, axis=0, prepend=arr_96[:1, :, :])).max(axis=2) > 8
            grad_w = np.abs(np.diff(arr_96, axis=1, prepend=arr_96[:, :1, :])).max(axis=2) > 8
            fg_96 = (nonwhite_96 & (grad_h | grad_w)) | (arr_96.min(axis=2) < 205)
            # ROI: y in [13.5%, 79%] -> 7..43, x in [5%, 95%] -> 5..91
            roi = fg_96[7:43, 5:91]
            row_ink = roi.mean(axis=1)
            col_ink = roi.mean(axis=0)

            max_empty_rows = cur_r = 0
            for is_emp in (row_ink < 0.02):
                cur_r = cur_r + 1 if is_emp else 0
                max_empty_rows = max(max_empty_rows, cur_r)
            if max_empty_rows >= int(math.ceil(0.24 * roi.shape[0])):
                void_band = True

            # Check blank vertical corridor >= 20% width with sparse flank
            best_corridor = (0, 0, 0)  # len, start, end
            cur_c = 0
            start_c = 0
            for ci, is_emp in enumerate(col_ink < 0.02):
                if is_emp:
                    if cur_c == 0:
                        start_c = ci
                    cur_c += 1
                    if cur_c > best_corridor[0]:
                        best_corridor = (cur_c, start_c, ci + 1)
                else:
                    cur_c = 0
            if best_corridor[0] >= int(math.ceil(0.20 * roi.shape[1])):
                left_flank = roi[:, : best_corridor[1]].mean() if best_corridor[1] > 0 else 0.0
                right_flank = roi[:, best_corridor[2] :].mean() if best_corridor[2] < roi.shape[1] else 0.0
                if min(left_flank, right_flank) < 0.08:
                    stretched_thin = True

        # HOLLOW_FILL check
        hollow_boxes: list[str] = []
        for rc in rect_candidates:
            if not rc["has_line"] and (rc["fill_hex"] is None or rc["fill_hex"] == "FFFFFF"):
                continue
            rx1, ry1, rx2, ry2 = rc["bbox"]
            box_area = rc["area"]
            used_area = 0.0
            max_y_used = ry1
            for tb in textboxes_info:
                tx1, ty1, tx2, ty2 = tb["bbox"]
                tcx, tcy = (tx1 + tx2) / 2.0, (ty1 + ty2) / 2.0
                if rx1 <= tcx <= rx2 and ry1 <= tcy <= ry2:
                    used_area += tb["line_area"]
                    max_y_used = max(max_y_used, ty1 + min(tb["h"], tb["est_h"]))
            for px1, py1, px2, py2 in pic_bboxes:
                pcx, pcy = (px1 + px2) / 2.0, (py1 + py2) / 2.0
                if rx1 <= pcx <= rx2 and ry1 <= pcy <= ry2:
                    used_area += (px2 - px1) * (py2 - py1)
                    max_y_used = max(max_y_used, py2)
            # Only check bordered/dashed boxes (or empty non-tint boxes); soft tint zones are structural bands
            if rc["has_line"] or rc["is_dashed"]:
                ratio = used_area / max(1e-6, box_area)
                h_waste = max(0.0, ry2 - max_y_used)
                if ratio < 0.35 or h_waste > 0.45:
                    hollow_boxes.append(f"{rc['name']}(fill={ratio:.2f},waste={h_waste:.2f}in)")

        # Typography stats & peer consistency
        pct_ge_12pt = (body_ge12_chars / body_total_chars) if body_total_chars > 0 else 0.0
        eff_min_body_pt = min_body_pt if min_body_pt is not None else 0.0
        eff_table_pt = (sum(table_body_pts) / len(table_body_pts)) if table_body_pts else None
        if table_body_pts:
            all_table_body_pts.extend(table_body_pts)

        peer_mismatches: list[str] = []
        sorted_tbs = sorted(textboxes_info, key=lambda d: d["y"])
        used_tb = set()
        for i in range(len(sorted_tbs)):
            if i in used_tb:
                continue
            grp = [sorted_tbs[i]]
            for j in range(i + 1, len(sorted_tbs)):
                if abs(sorted_tbs[j]["y"] - sorted_tbs[i]["y"]) <= 0.08:
                    # Similar role: both compact labels OR both multi-line prose blocks, with matching height & boldness
                    h_diff = abs(sorted_tbs[i]["h"] - sorted_tbs[j]["h"])
                    h_max = max(sorted_tbs[i]["h"], sorted_tbs[j]["h"])
                    h_min = max(0.10, min(sorted_tbs[i]["h"], sorted_tbs[j]["h"]))
                    w_max = max(sorted_tbs[i]["w"], sorted_tbs[j]["w"])
                    w_min = max(0.10, min(sorted_tbs[i]["w"], sorted_tbs[j]["w"]))
                    same_band = ((sorted_tbs[i]["h"] < 0.65 and sorted_tbs[j]["h"] < 0.65) or (sorted_tbs[i]["h"] >= 0.65 and sorted_tbs[j]["h"] >= 0.65))
                    same_role_bold = (sorted_tbs[i]["h"] >= 0.65) or (sorted_tbs[i]["dom_bold"] == sorted_tbs[j]["dom_bold"])
                    if same_band and same_role_bold and h_diff <= 0.10 and (h_max / h_min) <= 1.5 and (w_max / w_min) <= 2.2:
                        grp.append(sorted_tbs[j])
                        used_tb.add(j)
            if len(grp) >= 2:
                pts_g = [g["dom_pt"] for g in grp]
                fams_g = {g["dom_fam"].lower() for g in grp}
                if (max(pts_g) - min(pts_g)) > 1.5 or len(fams_g) > 1:
                    names = "+".join(g["name"] for g in grp)
                    peer_mismatches.append(f"PEER({names}:pts={pts_g},fams={sorted(fams_g)})")

        # Hero dominance (40-cell foreground ink ratio of dominant visual)
        tot_40_area = sum(a for _, a in elem_40_areas)
        max_pic_area = max(
            ((px2 - px1) * (py2 - py1) for px1, py1, px2, py2 in pic_bboxes),
            default=0.0,
        )
        dominance = (max_pic_area / tot_40_area) if tot_40_area > 0 else 0.0

        # Fat flow cues: block arrows OR thick glued connectors (>= 2.0 pt)
        # First check topology: Liang-Barsky crossing, spillOf, connector glue
        crossings: list[str] = []
        for conn in connectors:
            x1, y1 = conn["p1"]
            x2, y2 = conn["p2"]
            for tb in textboxes_info:
                tx1, ty1, tx2, ty2 = tb["bbox"]
                if _liang_barsky_intersects(x1, y1, x2, y2, tx1 + 0.03, ty1 + 0.03, tx2 - 0.03, ty2 - 0.03):
                    crossings.append(f"{conn['name']}x{tb['name']}")

        body_tbs = [tb for tb in textboxes_info if tb.get("shape_type") == MSO_SHAPE_TYPE.TEXT_BOX]
        for fb in flow_bars:
            fx1, fy1, fx2, fy2 = fb["bbox"]
            for tb in body_tbs:
                tx1, ty1, tx2, ty2 = tb["bbox"]
                if fx1 <= tx1 and fy1 <= ty1 and fx2 >= tx2 and fy2 >= ty2:
                    continue
                ix1, iy1, ix2, iy2 = tb["ink_bbox"]
                sx1 = max(tx1 + 0.03, ix1)
                sy1 = max(ty1 + 0.03, iy1)
                sx2 = min(tx2 - 0.03, ix2)
                sy2 = min(ty2 - 0.03, iy2)
                if sx2 > sx1 and sy2 > sy1:
                    if min(fx2, sx2) > max(fx1, sx1) and min(fy2, sy2) > max(fy1, sy1):
                        crossings.append(f"{fb['name']}x{tb['name']}")

        for i in range(len(body_tbs)):
            ax1, ay1, ax2, ay2 = body_tbs[i]["bbox"]
            for j in range(i + 1, len(body_tbs)):
                bx1, by1, bx2, by2 = body_tbs[j]["bbox"]
                ov_w = min(ax2, bx2) - max(ax1, bx1)
                ov_h = min(ay2, by2) - max(ay1, by1)
                if ov_w > 0.14 and ov_h > 0.10:
                    crossings.append(f"{body_tbs[i]['name']}x{body_tbs[j]['name']}(ov={ov_w:.2f}x{ov_h:.2f})")

        spill_risks = [
            (
                f"{tb['name']}(est_w={tb['raw_w']:.2f}in>box_w={tb['w']:.2f}in)"
                if tb["spill_reason"] == "w_overflow"
                else f"{tb['name']}(est_h={tb['est_h']:.2f}in>box_h={tb['h']:.2f}in)"
            )
            for tb in textboxes_info
            if tb["spill_risk"]
        ]

        # Connector glue / dangling check (supports multi-segment orthogonal forks)
        dangling: list[str] = []
        n_c = len(connectors)
        adj: list[list[int]] = [[] for _ in range(n_c)]
        for i in range(n_c):
            for j in range(i + 1, n_c):
                c1, c2 = connectors[i], connectors[j]
                d_ij = min(
                    _point_to_segment_dist(c1["p1"][0], c1["p1"][1], *c2["p1"], *c2["p2"]),
                    _point_to_segment_dist(c1["p2"][0], c1["p2"][1], *c2["p1"], *c2["p2"]),
                    _point_to_segment_dist(c2["p1"][0], c2["p1"][1], *c1["p1"], *c1["p2"]),
                    _point_to_segment_dist(c2["p2"][0], c2["p2"][1], *c1["p1"], *c1["p2"]),
                )
                if d_ij <= 0.06:
                    adj[i].append(j)
                    adj[j].append(i)

        def _ep_anchored_shape(pt: tuple[float, float], cid: str | None) -> bool:
            if cid is not None:
                return True
            if not target_boxes:
                return False
            return min(_point_to_box_dist(pt[0], pt[1], b) for _, b, _ in target_boxes) <= 0.18

        def _ep_touches_other_conn(idx_self: int, pt: tuple[float, float]) -> bool:
            for nb in adj[idx_self]:
                c_nb = connectors[nb]
                if _point_to_segment_dist(pt[0], pt[1], *c_nb["p1"], *c_nb["p2"]) <= 0.06:
                    return True
            return False

        # Connected component anchor counts
        comp_id = [-1] * n_c
        comp_shape_anchors: dict[int, int] = {}
        cur_comp = 0
        for i in range(n_c):
            if comp_id[i] != -1:
                continue
            stack = [i]
            comp_id[i] = cur_comp
            anchors = 0
            while stack:
                u = stack.pop()
                cu = connectors[u]
                if _ep_anchored_shape(cu["p1"], cu["st_id"]):
                    anchors += 1
                if _ep_anchored_shape(cu["p2"], cu["end_id"]):
                    anchors += 1
                for v in adj[u]:
                    if comp_id[v] == -1:
                        comp_id[v] = cur_comp
                        stack.append(v)
            comp_shape_anchors[cur_comp] = anchors
            cur_comp += 1

        glued_thick_conns = 0
        for i, conn in enumerate(connectors):
            p1_ok = _ep_anchored_shape(conn["p1"], conn["st_id"]) or (
                _ep_touches_other_conn(i, conn["p1"]) and comp_shape_anchors[comp_id[i]] >= 2
            )
            p2_ok = _ep_anchored_shape(conn["p2"], conn["end_id"]) or (
                _ep_touches_other_conn(i, conn["p2"]) and comp_shape_anchors[comp_id[i]] >= 2
            )
            if not (p1_ok and p2_ok):
                dangling.append(f"{conn['name']}(p1_ok={p1_ok},p2_ok={p2_ok})")
            elif conn["w_pt"] >= 2.0:
                glued_thick_conns += 1

        fat_flow_count = fat_arrow_count + glued_thick_conns

        # Anti-flattening
        max_pic_area_ratio = (max_pic_area / slide_area) if slide_area > 0 else 0.0
        flattened = (max_pic_area_ratio > 0.58) or (editable_count < 5)

        # Timidity / ceiling check
        timidity_flags: list[str] = []
        min_words = 55 if has_table else 75
        if body_words < min_words:
            timidity_flags.append(f"TIMID_COPY({body_words}<{min_words})")
        elif body_words > 165:
            timidity_flags.append(f"TEXT_WALL({body_words}>165)")

        # ==============================================================
        # Score Axes 1..5 for this slide
        # ==============================================================

        # Axis 1: spatial_density_12 (3.0 grid + 4.5 white + 2.5 GAD + 2.0 void/hollow)
        s_grid = 3.0 if grid_fill >= 0.78 else max(0.0, 3.0 * (grid_fill - 0.35) / (0.78 - 0.35))
        s_grid = max(0.0, s_grid - 1.0 * len(dead_zones))

        if 0.52 <= white_ratio <= 0.76:
            s_white = 4.5
        elif 0.76 < white_ratio <= 0.82:
            s_white = 4.5 - 1.7 * ((white_ratio - 0.76) / 0.06)
        elif white_ratio > 0.82:
            s_white = max(0.0, 2.8 * (1.0 - (white_ratio - 0.82) / 0.08))
        else:
            s_white = max(0.0, 4.5 * (white_ratio / 0.52))

        s_gad = 2.5 * gad
        s_clean_space = max(
            0.0,
            2.0 - (0.7 if void_band else 0.0) - (0.7 if stretched_thin else 0.0) - 0.5 * len(hollow_boxes),
        )
        ax1 = round(s_grid + s_white + s_gad + s_clean_space, 3)
        ax1_scores.append(ax1)

        # Axis 2 (without deck table_body_pt yet, max 8.5/slide): 3.0 ge12 + 1.5 min_pt + 1.5 title + 1.0 peer + 1.5 contrast
        s_ge12 = 3.0 * min(1.0, pct_ge_12pt / 0.85)
        if eff_min_body_pt >= 10.5:
            s_minpt = 1.5
        else:
            tiny_frac = tiny_run_count / max(1, total_body_runs)
            floor_pen = max(0.0, (10.5 - eff_min_body_pt) / 2.0)
            s_minpt = max(0.0, 1.5 * (1.0 - 0.8 * tiny_frac - 0.6 * floor_pen))

        if title_pt is None:
            s_title = 0.0
        elif 22.0 <= title_pt <= 24.5:
            s_title = 1.5
        elif 21.5 <= title_pt < 22.0:
            s_title = 1.2
        elif title_pt < 21.5:
            s_title = max(0.0, 1.0 - 0.4 * (21.5 - title_pt))
        else:
            s_title = max(0.8, 1.5 - 0.1 * (title_pt - 24.5))

        s_peer = max(0.0, 1.0 - 0.5 * len(peer_mismatches))
        s_contrast = max(0.0, 1.5 - 0.75 * contrast_fails - 0.25 * soft_tint_low_cr)
        ax2_no_tbl = round(s_ge12 + s_minpt + s_title + s_peer + s_contrast, 3)
        ax2_no_tbl_scores.append(ax2_no_tbl)

        # Axis 3 (without deck divergence yet, max 6.5/slide): 3.5 hero scale/dom + 3.0 fat flow
        if has_table:
            s_hero = (3.5 if max_pic_w >= 2.2 else (2.75 if big_visual_count >= 1 else 1.25))
        else:
            pic_ok = (1.5 <= max_pic_w <= 5.5)
            dom_ok = (dominance >= 0.14)
            s_hero = (2.0 if pic_ok else (1.0 if max_pic_w >= 1.2 else 0.0)) + (1.5 * min(1.0, dominance / 0.14) if dom_ok else 1.0 * (dominance / 0.14))
        s_flow = 3.0 * min(1.0, fat_flow_count / 1.0)
        ax3_non_div = round(s_hero + s_flow, 3)
        ax3_non_div_scores.append(ax3_non_div)

        # Axis 4: topology_glue_editability_12 (3.0 crossing + 3.0 spill + 2.0 dangling + 1.5 antiflat + 1.0 svg + 1.5 booktabs)
        s_cross = max(0.0, 3.0 - 1.5 * len(crossings))
        s_spill = max(0.0, 3.0 - 1.0 * len(spill_risks))
        s_glue = max(0.0, 2.0 - 0.75 * len(dangling))
        s_flat = 0.0 if flattened else 1.5
        svg_info = svg_audit[s_idx]
        if svg_info["broken"]:
            s_svg = 0.0
        elif svg_info["pic_count"] == 0:
            s_svg = 1.0
        else:
            s_svg = 1.0 * (svg_info["valid_svg"] / svg_info["pic_count"])
        s_bt = max(0.0, 1.5 - 0.5 * len(booktabs_violations))
        ax4 = round(s_cross + s_spill + s_glue + s_flat + s_svg + s_bt, 3)
        ax4_scores.append(ax4)

        # Axis 5 (without validator yet, max 6.5/slide): 2.0 pure canvas/shadow/pill + 2.5 Decision 2-B + 2.0 timidity
        s_chrome = max(0.0, 2.0 - (1.0 if non_white_canvas else 0.0) - 0.5 * shadow_count - 0.5 * pill_count)
        s_2b = max(0.0, 2.5 - 1.0 * len(bento_violations))
        if body_words < min_words:
            s_tim = max(0.0, 2.0 - 0.08 * (min_words - body_words))
        elif body_words > 165:
            s_tim = max(0.0, 2.0 - 0.04 * (body_words - 165))
        else:
            s_tim = 2.0
        ax5_nv = round(s_chrome + s_2b + s_tim, 3)
        ax5_non_val_scores.append(ax5_nv)

        slide_diags.append({
            "slide": s_idx,
            "has_table": has_table,
            "body_words": body_words,
            "grid_fill": round(grid_fill, 4),
            "grid_fill_raw": round(grid_fill_raw, 4),
            "bottom_third_empty": round(bottom_third_empty, 4),
            "left_third_empty": round(left_third_empty, 4),
            "right_third_empty": round(right_third_empty, 4),
            "white_ratio": round(white_ratio, 4),
            "gad": round(gad, 4),
            "gad_components": {"rho": round(rho, 4), "m_eff": m_eff, "om": round(om, 4), "fr": round(fr, 4)},
            "void_band": void_band,
            "stretched_thin": stretched_thin,
            "pct_ge_12pt": round(pct_ge_12pt, 4),
            "min_body_pt": round(eff_min_body_pt, 1),
            "title_pt": round(title_pt, 1) if title_pt is not None else None,
            "table_body_pt": round(eff_table_pt, 1) if eff_table_pt is not None else None,
            "peer_font_mismatches": peer_mismatches,
            "max_pic_w": round(max_pic_w, 2),
            "max_pic_h": round(max_pic_h, 2),
            "big_visual_count": big_visual_count,
            "dominance": round(dominance, 4),
            "fat_arrow_count": fat_arrow_count,
            "glued_thick_conns": glued_thick_conns,
            "hollow_boxes": hollow_boxes,
            "dead_zones": dead_zones,
            "crossings": crossings,
            "spill_risks": spill_risks,
            "dangling": dangling,
            "contrast_warns": contrast_warns,
            "flattened": flattened,
            "svg_blip_valid": svg_info["valid_svg"],
            "svg_blip_total": svg_info["pic_count"],
            "svg_blip_broken": svg_info["broken"],
            "booktabs_violations": booktabs_violations,
            "soft_tint_count": soft_tint_count,
            "bento_violations": bento_violations,
            "shadow_count": shadow_count,
            "pill_count": pill_count,
            "non_white_canvas": non_white_canvas,
            "timidity_flags": timidity_flags,
            "slide_subtotals": {
                "spatial_density_12": round(ax1, 2),
                "projector_typography_8_5": round(ax2_no_tbl, 2),
                "hero_scale_flow_6_5": round(ax3_non_div, 2),
                "topology_glue_editability_12": round(ax4, 2),
                "style_antihack_6_5": round(ax5_nv, 2),
            },
        })

    # Deck-level table body typography (1.5 pts)
    if not all_table_body_pts:
        s_tbl_deck = 1.5
    else:
        avg_tbl_pt = sum(all_table_body_pts) / len(all_table_body_pts)
        if avg_tbl_pt >= 11.0:
            s_tbl_deck = 1.5
        elif avg_tbl_pt >= 10.5:
            s_tbl_deck = 1.1
        else:
            s_tbl_deck = max(0.0, 0.8 - 0.8 * (10.5 - avg_tbl_pt))

    # Deck-level structural divergence (composition_probe 40-cell continuous L1)
    structural_divergence: float | None = None
    if len(slide_40_vectors) >= 2:
        pair_divs: list[float] = []
        for i in range(len(slide_40_vectors)):
            for j in range(i + 1, len(slide_40_vectors)):
                pair_divs.append(float(np.mean(np.abs(slide_40_vectors[i] - slide_40_vectors[j]))))
        structural_divergence = min(pair_divs)
        s_div = 1.5 * min(1.0, structural_divergence / 0.10)
    else:
        s_div = 1.5

    val_errors, val_antislop = _run_pptx_validator(pptx_path)
    s_val = max(0.0, 1.5 - 0.75 * val_errors - 0.5 * val_antislop)

    n_s = max(1, len(selected))
    ax1_tot = sum(ax1_scores) / n_s
    ax2_tot = (sum(ax2_no_tbl_scores) / n_s) + s_tbl_deck
    ax3_tot = (sum(ax3_non_div_scores) / n_s) + s_div
    ax4_tot = sum(ax4_scores) / n_s
    ax5_tot = (sum(ax5_non_val_scores) / n_s) + s_val

    det_total = round(ax1_tot + ax2_tot + ax3_tot + ax4_tot + ax5_tot, 2)

    return {
        "pptx": str(pptx_path),
        "png_dir": str(png_dir),
        "slides_checked": selected,
        "det_total": det_total,
        "threshold": 44.0,
        "passes_threshold": bool(det_total >= 44.0),
        "breakdown": {
            "spatial_density_12": round(ax1_tot, 2),
            "projector_typography_10": round(ax2_tot, 2),
            "hero_scale_flow_8": round(ax3_tot, 2),
            "topology_glue_editability_12": round(ax4_tot, 2),
            "style_antihack_8": round(ax5_tot, 2),
        },
        "deck_diagnostics": {
            "structural_divergence": round(structural_divergence, 4) if structural_divergence is not None else None,
            "validator_errors": val_errors,
            "validator_antislop_warns": val_antislop,
            "validator_clean": (val_errors == 0 and val_antislop == 0),
        },
        "slide_diagnostics": slide_diags,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="CYCU Decision 2-B Deterministic Evaluation Harness V3 (50 pts)")
    parser.add_argument("--pptx", required=True, type=Path)
    parser.add_argument("--png-dir", required=True, type=Path)
    parser.add_argument("--slides", nargs="*", type=int, default=[])
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args()

    res = score_deck_v3(args.pptx, args.png_dir, slide_indices=args.slides or None)
    out_str = json.dumps(res, ensure_ascii=False, indent=2)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(out_str, encoding="utf-8")
    print(out_str)


if __name__ == "__main__":
    main()

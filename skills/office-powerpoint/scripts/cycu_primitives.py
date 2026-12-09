#!/usr/bin/env python3
"""Reusable shadow-free, pure-white CYCU & Template-Mode slide primitives for python-pptx."""

from __future__ import annotations

import math
import sys
import warnings
from pathlib import Path
from typing import Sequence

_SKILLS_PPTX_DIR = r"~/.gemini/config/skills/office-powerpoint\scripts"
if _SKILLS_PPTX_DIR not in sys.path:
    sys.path.insert(0, _SKILLS_PPTX_DIR)

import pptx
from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

from pptx_helpers import add_pic_fit, add_svg_pic_fit, hex_to_rgb, set_cell_border

FONT = "Calibri"
NAVY = "1B365D"
TEAL = "0E7478"
CORAL = "B83B2A"
SLATE = "64748B"
INK = "1F2937"
SUB_INK = "4B5563"
HAIRLINE = "CBD5E1"
FLOW_NAVY = "6482A3"

TITLE_PT = 22.5
BODY_MIN_PT = 12.0


def _relative_luminance(hex_code: str) -> float:
    """Compute BT.709 linearized relative luminance in [0.0, 1.0]."""
    clean = (hex_code or "FFFFFF").strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    if len(clean) != 6:
        return 1.0
    rgb = [int(clean[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def disable_shadow(shape) -> None:
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    try:
        style_el = shape._element.find(qn("p:style"))
        if style_el is not None:
            eff_ref = style_el.find(qn("a:effectRef"))
            if eff_ref is not None:
                eff_ref.set("idx", "0")
    except Exception:
        pass


def new_cycu_presentation() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def add_pure_white_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = hex_to_rgb("FFFFFF")
    return slide


def add_textbox(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    text: str,
    pt: float = BODY_MIN_PT,
    color: str = INK,
    bold: bool = False,
    italic: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
    font_name: str = FONT,
):
    tb = slide.shapes.add_textbox(Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(1)
    tf.margin_bottom = Pt(1)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(pt)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = hex_to_rgb(color)
    return tb


def add_rich_lines(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    lines: Sequence[tuple[str, str, str]],
    pt: float = BODY_MIN_PT,
    space_after_pt: float = 3.0,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    font_name: str = FONT,
):
    """Each item is (bold_prefix, bold_color_hex, normal_rest)."""
    tb = slide.shapes.add_textbox(Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(1)
    tf.margin_bottom = Pt(1)
    for idx, (prefix, p_col, rest) in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after_pt)
        if prefix:
            r1 = p.add_run()
            r1.text = prefix
            r1.font.name = font_name
            r1.font.size = Pt(pt)
            r1.font.bold = True
            r1.font.color.rgb = hex_to_rgb(p_col)
        if rest:
            r2 = p.add_run()
            r2.text = rest
            r2.font.name = font_name
            r2.font.size = Pt(pt)
            r2.font.bold = False
            r2.font.color.rgb = hex_to_rgb(INK)
    return tb


def add_cycu_chrome(
    slide,
    kicker: str,
    assertion_title: str,
    page_str: str,
    source_note: str = "",
    x_margin_in: float = 0.40,
    title_pt: float = TITLE_PT,
    kicker_pt: float = 10.5,
    footer_pt: float = 9.5,
    footer_y_in: float = 7.12,
) -> None:
    content_w = 13.333 - 2.0 * float(x_margin_in)
    add_textbox(slide, x_margin_in, 0.24, content_w, 0.24, kicker.upper(), pt=kicker_pt, color=TEAL, bold=True)
    add_textbox(slide, x_margin_in, 0.48, content_w, 0.48, assertion_title, pt=title_pt, color=NAVY, bold=True)
    if source_note:
        add_textbox(slide, x_margin_in, footer_y_in, max(2.0, content_w - 1.50), 0.24, source_note, pt=footer_pt, color=SLATE)
    add_textbox(
        slide,
        13.333 - float(x_margin_in) - 1.35,
        footer_y_in,
        1.35,
        0.24,
        page_str,
        pt=footer_pt,
        color=SLATE,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )


def add_thin_rule(slide, x_in: float, y_in: float, w_in: float, h_pt: float = 1.0, color: str = HAIRLINE) -> None:
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x_in), Inches(y_in), Inches(w_in), Pt(h_pt))
    shp.fill.solid()
    shp.fill.fore_color.rgb = hex_to_rgb(color)
    shp.line.fill.background()
    disable_shadow(shp)


def add_zone_heading(slide, x_in: float, y_in: float, w_in: float, text: str, color: str = NAVY, underline_w_in: float | None = None) -> None:
    add_textbox(slide, x_in, y_in, w_in, 0.28, text, pt=BODY_MIN_PT, color=color, bold=True)
    if underline_w_in and underline_w_in > 0:
        add_thin_rule(slide, x_in, y_in + 0.29, underline_w_in, h_pt=1.5, color=color)


def add_dashed_callout_box(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    border_color: str = "94A3B8",
    width_pt: float = 1.0,
    rounded: bool = True,
):
    """Pure #FFFFFF dashed callout frame (max 2/slide) for baseline specs or mechanistic explanations."""
    ast = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(ast, Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    shp.name = "Dashed Callout Box"
    if rounded:
        try:
            shp.adjustments[0] = 0.04
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = hex_to_rgb("FFFFFF")
    shp.line.color.rgb = hex_to_rgb(border_color)
    shp.line.width = Pt(width_pt)
    disable_shadow(shp)
    ln = shp.line._get_or_add_ln()
    prstDash = OxmlElement("a:prstDash")
    prstDash.set("val", "dash")
    ln.append(prstDash)
    return shp


def add_soft_tint_zone(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    fill_hex: str = "F4F8FC",
    border_hex: str | None = None,
    width_pt: float = 0.9,
    dashed: bool = False,
    rounded: bool = True,
):
    """Soft pastel CYCU tint backdrop enforcing high relative luminance (L >= 0.86)."""
    lum = _relative_luminance(fill_hex)
    if lum < 0.86:
        msg = (
            f"[WARN][SoftTintZone] fill_hex={fill_hex!r} has BT.709 relative luminance "
            f"L={lum:.3f} < 0.86; violating Soft CYCU Tint discipline."
        )
        warnings.warn(msg, UserWarning, stacklevel=2)
        sys.stderr.write(msg + "\n")

    ast = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(ast, Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    shp.name = "Soft Tint Zone"
    if rounded:
        try:
            shp.adjustments[0] = 0.03
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = hex_to_rgb(fill_hex)
    if border_hex is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = hex_to_rgb(border_hex)
        shp.line.width = Pt(width_pt)
        if dashed:
            ln = shp.line._get_or_add_ln()
            prstDash = OxmlElement("a:prstDash")
            prstDash.set("val", "dash")
            ln.append(prstDash)
    disable_shadow(shp)
    return shp


def add_highlighted_sentence(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    segments: Sequence[tuple[str, str, bool]],
    pt: float = BODY_MIN_PT,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    font_name: str = FONT,
):
    """Natural 1-2 line academic synthesis weaving inline colored bold terms inside prose."""
    tb = slide.shapes.add_textbox(Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(1)
    tf.margin_bottom = Pt(1)
    p = tf.paragraphs[0]
    p.alignment = align
    for text, color_hex, is_bold in segments:
        r = p.add_run()
        r.text = text
        r.font.name = font_name
        r.font.size = Pt(pt)
        r.font.bold = is_bold
        r.font.color.rgb = hex_to_rgb(color_hex or INK)
    return tb


def add_block_flow_arrow(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    direction: str = "right",
    fill_hex: str = TEAL,
    border_hex: str | None = None,
    label: str = "",
    label_pt: float = 12.0,
    label_hex: str = "FFFFFF",
    head_ratio: float = 0.36,
    shaft_ratio: float = 0.54,
    font_name: str = FONT,
):
    """Native shadow-free block flow arrow (right/left/down/up/chevron) with crisp non-wrapped label."""
    dir_map = {
        "right": MSO_SHAPE.RIGHT_ARROW,
        "left": MSO_SHAPE.LEFT_ARROW,
        "down": MSO_SHAPE.DOWN_ARROW,
        "up": MSO_SHAPE.UP_ARROW,
        "chevron": MSO_SHAPE.CHEVRON,
    }
    key = direction.strip().lower()
    if key not in dir_map:
        raise ValueError(f"Unsupported direction {direction!r}; expected one of {list(dir_map)}")

    shp = slide.shapes.add_shape(dir_map[key], Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    shp.name = f"Block Flow Arrow ({key})"
    shp.fill.solid()
    shp.fill.fore_color.rgb = hex_to_rgb(fill_hex)
    if border_hex is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = hex_to_rgb(border_hex)
        shp.line.width = Pt(1.0)
    disable_shadow(shp)

    try:
        if key == "chevron":
            shp.adjustments[0] = max(0.05, min(1.0, float(head_ratio)))
        else:
            shp.adjustments[0] = max(0.05, min(1.0, float(shaft_ratio)))
            if len(shp.adjustments) > 1:
                shp.adjustments[1] = max(0.05, min(2.0, float(head_ratio)))
    except Exception:
        pass

    if label:
        tf = shp.text_frame
        tf.word_wrap = False
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Pt(2)
        tf.margin_right = Pt(2)
        tf.margin_top = Pt(0)
        tf.margin_bottom = Pt(0)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = label
        r.font.name = font_name
        r.font.size = Pt(label_pt)
        r.font.bold = True
        r.font.color.rgb = hex_to_rgb(label_hex)
    return shp


def add_fat_fork(
    slide,
    x_left: float,
    y_in: float,
    x_split: float,
    x_right: float,
    y_branches: Sequence[float],
    color: str = TEAL,
    shaft_h_in: float = 0.14,
    head_w_in: float = 0.24,
    head_h_in: float = 0.28,
) -> list:
    """Native shadow-free thick fork matching CYCU T08_s06 visual weight (trunk + spine + branch arrows)."""
    created: list = []
    half_s = float(shaft_h_in) / 2.0

    # Trunk from x_left overlapping cleanly into vertical spine centered at x_split
    trunk_w = max(0.05, float(x_split) - float(x_left) + half_s)
    trunk = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(x_left),
        Inches(y_in - half_s),
        Inches(trunk_w),
        Inches(shaft_h_in),
    )
    trunk.name = "Fat Fork Trunk"
    trunk.fill.solid()
    trunk.fill.fore_color.rgb = hex_to_rgb(color)
    trunk.line.fill.background()
    disable_shadow(trunk)
    created.append(trunk)

    # Vertical spine spanning trunk and all branch rows
    ys = list(y_branches) + [float(y_in)]
    y_top = min(ys) - half_s
    y_bot = max(ys) + half_s
    spine_h = max(shaft_h_in, y_bot - y_top)
    spine = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(x_split - half_s),
        Inches(y_top),
        Inches(shaft_h_in),
        Inches(spine_h),
    )
    spine.name = "Fat Fork Spine"
    spine.fill.solid()
    spine.fill.fore_color.rgb = hex_to_rgb(color)
    spine.line.fill.background()
    disable_shadow(spine)
    created.append(spine)

    # Branch RIGHT_ARROW tips calibrated to exact shaft_h_in and head_w_in/head_h_in
    branch_x = float(x_split)
    branch_w = max(float(head_w_in) + 0.05, float(x_right) - branch_x)
    bh = max(float(shaft_h_in) + 0.04, float(head_h_in))
    adj_shaft = max(0.1, min(0.95, float(shaft_h_in) / bh))
    adj_head = max(0.1, min(2.0, float(head_w_in) / min(branch_w, bh)))

    for yb in y_branches:
        arr = slide.shapes.add_shape(
            MSO_SHAPE.RIGHT_ARROW,
            Inches(branch_x),
            Inches(yb - bh / 2.0),
            Inches(branch_w),
            Inches(bh),
        )
        arr.name = "Fat Fork Branch"
        arr.fill.solid()
        arr.fill.fore_color.rgb = hex_to_rgb(color)
        arr.line.fill.background()
        disable_shadow(arr)
        try:
            arr.adjustments[0] = adj_shaft
            if len(arr.adjustments) > 1:
                arr.adjustments[1] = adj_head
        except Exception:
            pass
        created.append(arr)

    return created


def add_bottom_arrow_banner(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    text: str = "",
    segments: Sequence[tuple[str, str, bool]] | None = None,
    fill_hex: str = "E6F4F1",
    text_hex: str = NAVY,
    pt: float = 12.5,
    bold: bool = True,
    font_name: str = FONT,
):
    """Native shadow-free MSO_SHAPE.PENTAGON bottom takeaway banner supporting plain or rich text."""
    shp = slide.shapes.add_shape(MSO_SHAPE.PENTAGON, Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    shp.name = "Bottom Arrow Banner"
    try:
        shp.adjustments[0] = 0.50
    except Exception:
        pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = hex_to_rgb(fill_hex)
    shp.line.fill.background()
    disable_shadow(shp)

    tf = shp.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Pt(10)
    tf.margin_right = Pt(20)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT

    if segments:
        for seg_text, seg_color, seg_bold in segments:
            r = p.add_run()
            r.text = seg_text
            r.font.name = font_name
            r.font.size = Pt(pt)
            r.font.bold = seg_bold
            r.font.color.rgb = hex_to_rgb(seg_color or text_hex)
    elif text:
        r = p.add_run()
        r.text = text
        r.font.name = font_name
        r.font.size = Pt(pt)
        r.font.bold = bold
        r.font.color.rgb = hex_to_rgb(text_hex)

    return shp


def _shape_cardinal_sites_in(shape) -> dict[int, tuple[float, float]]:
    emu_per_in = 914400.0
    x = float(shape.left) / emu_per_in
    y = float(shape.top) / emu_per_in
    w = float(shape.width) / emu_per_in
    h = float(shape.height) / emu_per_in
    return {
        0: (x + w * 0.5, y),
        1: (x, y + h * 0.5),
        2: (x + w * 0.5, y + h),
        3: (x + w, y + h * 0.5),
    }


def _ensure_cxn_attachment(conn, tag: str, target_shape, site_idx: int) -> None:
    nv = conn._element.find(qn("p:nvCxnSpPr"))
    if nv is None:
        return
    cnv = nv.find(qn("p:cNvCxnSpPr"))
    if cnv is None:
        cnv = OxmlElement("p:cNvCxnSpPr")
        nv.insert(1, cnv)
    el = cnv.find(qn(tag))
    if el is None:
        el = OxmlElement(tag)
        cnv.append(el)
    el.set("id", str(target_shape.shape_id))
    el.set("idx", str(site_idx))


def add_glued_connector(
    slide,
    src_shape,
    dst_shape,
    src_site: int | None = None,
    dst_site: int | None = None,
    color: str = FLOW_NAVY,
    width_pt: float = 2.2,
    arrow_end: bool = True,
    label: str = "",
    label_pt: float = 12.0,
    label_offset_y_in: float = -0.26,
    label_w_in: float = 1.5,
    font_name: str = FONT,
):
    """Create a straight <p:cxnSp> connector glued to src_shape and dst_shape via <a:stCxn>/<a:endCxn>."""
    src_sites = _shape_cardinal_sites_in(src_shape)
    dst_sites = _shape_cardinal_sites_in(dst_shape)

    if src_site is None and dst_site is None:
        best_pair = (3, 1)
        best_dist = float("inf")
        for si, (sx, sy) in src_sites.items():
            for di, (dx, dy) in dst_sites.items():
                d = math.hypot(dx - sx, dy - sy)
                if d < best_dist:
                    best_dist = d
                    best_pair = (si, di)
        s_idx, d_idx = best_pair
    elif src_site is None:
        d_idx = int(dst_site)
        dx, dy = dst_sites[d_idx]
        s_idx = min(src_sites, key=lambda si: math.hypot(dx - src_sites[si][0], dy - src_sites[si][1]))
    elif dst_site is None:
        s_idx = int(src_site)
        sx, sy = src_sites[s_idx]
        d_idx = min(dst_sites, key=lambda di: math.hypot(dst_sites[di][0] - sx, dst_sites[di][1] - sy))
    else:
        s_idx = int(src_site)
        d_idx = int(dst_site)

    sx, sy = src_sites[s_idx]
    dx, dy = dst_sites[d_idx]

    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(sx),
        Inches(sy),
        Inches(dx),
        Inches(dy),
    )
    conn.line.color.rgb = hex_to_rgb(color)
    conn.line.width = Pt(width_pt)
    disable_shadow(conn)

    try:
        conn.begin_connect(src_shape, s_idx)
    except Exception as exc:
        sys.stderr.write(f"[WARN][GluedConnector] begin_connect fallback for shape id={getattr(src_shape, 'shape_id', '?')}: {exc}\n")
        _ensure_cxn_attachment(conn, "a:stCxn", src_shape, s_idx)

    try:
        conn.end_connect(dst_shape, d_idx)
    except Exception as exc:
        sys.stderr.write(f"[WARN][GluedConnector] end_connect fallback for shape id={getattr(dst_shape, 'shape_id', '?')}: {exc}\n")
        _ensure_cxn_attachment(conn, "a:endCxn", dst_shape, d_idx)

    ln = conn.line._get_or_add_ln()
    ln.set("cap", "rnd")
    for tag in ("a:round", "a:bevel", "a:miter", "a:tailEnd"):
        existing = ln.find(qn(tag))
        if existing is not None:
            ln.remove(existing)
    ln.append(OxmlElement("a:round"))
    if arrow_end:
        tail = OxmlElement("a:tailEnd")
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
        ln.append(tail)

    if label:
        mx = (sx + dx) / 2.0
        my = (sy + dy) / 2.0 + float(label_offset_y_in)
        add_textbox(
            slide,
            mx - float(label_w_in) / 2.0,
            my,
            float(label_w_in),
            0.26,
            label,
            pt=label_pt,
            color=INK,
            bold=True,
            align=PP_ALIGN.CENTER,
            font_name=font_name,
        )
    return conn


def add_labeled_arrow(
    slide,
    x1_in: float,
    y1_in: float,
    x2_in: float,
    y2_in: float,
    label: str = "",
    color: str = FLOW_NAVY,
    label_color: str = INK,
    width_pt: float = 1.8,
    label_pt: float = 10.5,
    label_offset_y_in: float = -0.24,
    label_w_in: float = 1.35,
):
    """Draw a directional stream connector with an inline process/stream label."""
    conn = _add_line(slide, x1_in, y1_in, x2_in, y2_in, color=color, width_pt=width_pt, arrow_end=True)
    if label:
        mx = (x1_in + x2_in) / 2.0
        my = (y1_in + y2_in) / 2.0 + label_offset_y_in
        add_textbox(
            slide,
            mx - label_w_in / 2.0,
            my,
            label_w_in,
            0.24,
            label,
            pt=label_pt,
            color=label_color,
            bold=True,
            align=PP_ALIGN.CENTER,
        )
    return conn


def add_flat_arrow(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    direction: str = "right",
    color: str = FLOW_NAVY,
    width_pt: float = 1.8,
) -> None:
    """Unified sleek connector arrow matching add_converging_connector and add_split_fork weight."""
    if direction == "down":
        cx = x_in + w_in / 2.0
        _add_line(slide, cx, y_in, cx, y_in + h_in, color=color, width_pt=width_pt, arrow_end=True)
    else:
        cy = y_in + h_in / 2.0
        _add_line(slide, x_in, cy, x_in + w_in, cy, color=color, width_pt=width_pt, arrow_end=True)


def _add_line(slide, x1_in: float, y1_in: float, x2_in: float, y2_in: float, color: str, width_pt: float = 1.5, dashed: bool = False, arrow_end: bool = False):
    conn = slide.shapes.add_connector(
        pptx.enum.shapes.MSO_CONNECTOR.STRAIGHT,
        Inches(x1_in),
        Inches(y1_in),
        Inches(x2_in),
        Inches(y2_in),
    )
    conn.line.color.rgb = hex_to_rgb(color)
    conn.line.width = Pt(width_pt)
    disable_shadow(conn)
    ln = conn.line._get_or_add_ln()
    if dashed:
        prstDash = OxmlElement("a:prstDash")
        prstDash.set("val", "dash")
        ln.append(prstDash)
    if arrow_end:
        tail = OxmlElement("a:tailEnd")
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
        ln.append(tail)
    return conn


def add_converging_connector(
    slide,
    x_stems_in: float,
    y_points_in: Sequence[float],
    x_spine_in: float,
    x_target_in: float,
    y_target_in: float,
    color: str = FLOW_NAVY,
    width_pt: float = 1.8,
) -> None:
    """Connect multiple vertically stacked icons cleanly into one target anchor."""
    for yp in y_points_in:
        _add_line(slide, x_stems_in, yp, x_spine_in, yp, color=color, width_pt=width_pt)
    y_min = min(list(y_points_in) + [y_target_in])
    y_max = max(list(y_points_in) + [y_target_in])
    _add_line(slide, x_spine_in, y_min, x_spine_in, y_max, color=color, width_pt=width_pt)
    _add_line(slide, x_spine_in, y_target_in, x_target_in, y_target_in, color=color, width_pt=width_pt, arrow_end=True)


def add_split_fork(
    slide,
    x_hub_right_in: float,
    y_hub_in: float,
    x_spine_in: float,
    x_branch_tip_in: float,
    y_branches_in: Sequence[float],
    color: str = TEAL,
    width_pt: float = 1.8,
) -> None:
    """Split one shared feedstock/process hub cleanly into multiple pathway rows."""
    _add_line(slide, x_hub_right_in, y_hub_in, x_spine_in, y_hub_in, color=color, width_pt=width_pt)
    y_min = min(list(y_branches_in) + [y_hub_in])
    y_max = max(list(y_branches_in) + [y_hub_in])
    _add_line(slide, x_spine_in, y_min, x_spine_in, y_max, color=color, width_pt=width_pt)
    for yb in y_branches_in:
        _add_line(slide, x_spine_in, yb, x_branch_tip_in, yb, color=color, width_pt=width_pt, arrow_end=True)


def add_fan_out_down(
    slide,
    x_hub_in: float,
    y_hub_bottom_in: float,
    y_bar_in: float,
    x_targets_in: Sequence[float],
    y_target_top_in: float,
    color: str = TEAL,
    width_pt: float = 1.8,
) -> None:
    """Fan one upper hub symmetrically downward into N evenly spaced target icons."""
    _add_line(slide, x_hub_in, y_hub_bottom_in, x_hub_in, y_bar_in, color=color, width_pt=width_pt)
    xs = list(x_targets_in)
    x_min = min(xs + [x_hub_in])
    x_max = max(xs + [x_hub_in])
    if x_max > x_min:
        _add_line(slide, x_min, y_bar_in, x_max, y_bar_in, color=color, width_pt=width_pt)
    for xt in xs:
        _add_line(slide, xt, y_bar_in, xt, y_target_top_in, color=color, width_pt=width_pt, arrow_end=True)


def add_horizontal_timeline(
    slide,
    x_start_in: float,
    x_end_in: float,
    y_axis_in: float,
    milestone_xs_in: Sequence[float],
    color: str = NAVY,
    accent_last: str = TEAL,
    dot_d_in: float = 0.16,
    width_pt: float = 1.8,
) -> None:
    """Draw a clean unboxed horizontal milestone axis for workplans and roadmaps."""
    _add_line(slide, x_start_in, y_axis_in, x_end_in, y_axis_in, color=color, width_pt=width_pt, arrow_end=True)
    m_count = len(milestone_xs_in)
    for idx, mx in enumerate(milestone_xs_in):
        dot_col = accent_last if (idx == m_count - 1 and accent_last) else color
        add_dot(slide, mx, y_axis_in, d_in=dot_d_in, color=dot_col)


def add_dashed_line(slide, x1_in: float, y_in: float, x2_in: float, color: str = CORAL, width_pt: float = 1.25) -> None:
    _add_line(slide, x1_in, y_in, x2_in, y_in, color=color, width_pt=width_pt, dashed=True)


def add_dot(slide, cx_in: float, cy_in: float, d_in: float = 0.14, color: str = NAVY):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx_in - d_in / 2.0), Inches(cy_in - d_in / 2.0), Inches(d_in), Inches(d_in))
    shp.fill.solid()
    shp.fill.fore_color.rgb = hex_to_rgb(color)
    shp.line.fill.background()
    disable_shadow(shp)
    return shp


def _resolve_companion_svg(png_path: Path, svg_path: Path | None = None) -> Path | None:
    if svg_path is not None and Path(svg_path).is_file():
        return Path(svg_path)
    p = Path(png_path)
    same_dir = p.with_suffix(".svg")
    if same_dir.is_file():
        return same_dir
    if p.parent.name.lower() == "png":
        sib = p.parent.parent / "svg" / f"{p.stem}.svg"
        if sib.is_file():
            return sib
    return None


def add_icon_fit(
    slide,
    png_path: Path,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    svg_path: Path | None = None,
    align: str = "center",
):
    """Place a CYCU icon/schematic, embedding dual `asvg:svgBlip` SVG+PNG when an SVG sibling exists."""
    comp_svg = _resolve_companion_svg(Path(png_path), svg_path)
    if comp_svg is not None:
        return add_svg_pic_fit(slide, comp_svg, png_path, x_in * 72.0, y_in * 72.0, w_in * 72.0, h_in * 72.0, align=align)
    return add_pic_fit(slide, png_path, x_in * 72.0, y_in * 72.0, w_in * 72.0, h_in * 72.0, align=align)


def add_icon_unit_vertical(
    slide,
    png_path: Path,
    cx_in: float,
    y_in: float,
    icon_w_in: float,
    icon_h_in: float,
    title: str,
    subtitle: str = "",
    title_color: str = INK,
    title_pt: float = 12.0,
    sub_pt: float = 10.5,
    caption_w_in: float = 2.0,
    svg_path: Path | None = None,
) -> None:
    add_icon_fit(slide, png_path, cx_in - icon_w_in / 2.0, y_in, icon_w_in, icon_h_in, svg_path=svg_path)
    ty = y_in + icon_h_in + 0.08
    add_textbox(slide, cx_in - caption_w_in / 2.0, ty, caption_w_in, 0.25, title, pt=title_pt, color=title_color, bold=True, align=PP_ALIGN.CENTER)
    if subtitle:
        add_textbox(slide, cx_in - caption_w_in / 2.0, ty + 0.24, caption_w_in, 0.38, subtitle, pt=sub_pt, color=SUB_INK, align=PP_ALIGN.CENTER)


def add_icon_unit_horizontal(
    slide,
    png_path: Path,
    x_in: float,
    y_in: float,
    icon_sz_in: float,
    title: str,
    subtitle: str = "",
    text_w_in: float = 2.6,
    title_color: str = INK,
    title_pt: float = 12.0,
    sub_pt: float = 10.5,
    svg_path: Path | None = None,
) -> None:
    add_icon_fit(slide, png_path, x_in, y_in, icon_sz_in, icon_sz_in, svg_path=svg_path)
    tx = x_in + icon_sz_in + 0.14
    add_textbox(slide, tx, y_in + 0.02, text_w_in, 0.25, title, pt=title_pt, color=title_color, bold=True)
    if subtitle:
        add_textbox(slide, tx, y_in + 0.27, text_w_in, 0.40, subtitle, pt=sub_pt, color=SUB_INK)


def _clear_all_cell_borders(cell) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for pos, side in enumerate(("L", "R", "T", "B")):
        tag = f"a:ln{side}"
        existing = tcPr.find(pptx.oxml.ns.qn(tag))
        if existing is not None:
            tcPr.remove(existing)
        ln = OxmlElement(tag)
        ln.set("w", "0")
        ln.append(OxmlElement("a:noFill"))
        tcPr.insert(pos, ln)


def _set_pure_white_cell_fill(cell) -> None:
    cell.fill.solid()
    cell.fill.fore_color.rgb = hex_to_rgb("FFFFFF")


def add_booktabs_table(
    slide,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths_in: Sequence[float],
    header_pt: float = 11.5,
    body_pt: float = 11.0,
    highlight_last_row: bool = True,
    font_name: str = FONT,
    header_color: str = NAVY,
    accent_color: str = TEAL,
    highlight_color: str = CORAL,
    border_color: str = NAVY,
):
    num_rows = len(rows) + 1
    num_cols = len(headers)
    t_shape = slide.shapes.add_table(num_rows, num_cols, Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    t_shape.name = "Booktabs Academic Table"
    table = t_shape.table

    # Strip PowerPoint default blue table style so no theme fill/border bleeds through
    tblPr = table._tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    style_id = tblPr.find(pptx.oxml.ns.qn("a:tableStyleId"))
    if style_id is not None:
        tblPr.remove(style_id)

    for c_idx, cw in enumerate(col_widths_in):
        table.columns[c_idx].width = Inches(cw)

    header_h = 0.42
    data_h = (h_in - header_h) / max(1, len(rows))
    table.rows[0].height = Inches(header_h)
    for r_idx in range(len(rows)):
        table.rows[r_idx + 1].height = Inches(data_h)

    for c_idx, h_txt in enumerate(headers):
        cell = table.cell(0, c_idx)
        _clear_all_cell_borders(cell)
        _set_pure_white_cell_fill(cell)
        set_cell_border(cell, color_hex=border_color, width_pt=1.5, sides=("T",))
        set_cell_border(cell, color_hex=border_color, width_pt=1.0, sides=("B",))
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        tf.margin_left = Pt(6)
        tf.margin_right = Pt(6)
        tf.margin_top = Pt(3)
        tf.margin_bottom = Pt(3)
        p = tf.paragraphs[0]
        p.text = h_txt
        p.alignment = PP_ALIGN.CENTER if c_idx == 1 else PP_ALIGN.LEFT
        p.font.name = font_name
        p.font.size = Pt(header_pt)
        p.font.bold = True
        p.font.color.rgb = hex_to_rgb(header_color)

    for r_idx, r_vals in enumerate(rows):
        is_last = r_idx == len(rows) - 1
        is_penultimate = r_idx == len(rows) - 2
        for c_idx in range(num_cols):
            cell = table.cell(r_idx + 1, c_idx)
            _clear_all_cell_borders(cell)
            _set_pure_white_cell_fill(cell)
            if is_penultimate and highlight_last_row:
                set_cell_border(cell, color_hex=HAIRLINE, width_pt=0.75, sides=("B",))
            if is_last and highlight_last_row:
                set_cell_border(cell, color_hex=HAIRLINE, width_pt=0.75, sides=("T",))
                set_cell_border(cell, color_hex=border_color, width_pt=1.5, sides=("B",))
            elif is_last:
                set_cell_border(cell, color_hex=border_color, width_pt=1.5, sides=("B",))

            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            tf.margin_left = Pt(6)
            tf.margin_right = Pt(6)
            tf.margin_top = Pt(3)
            tf.margin_bottom = Pt(3)
            p = tf.paragraphs[0]
            p.text = str(r_vals[c_idx])
            p.alignment = PP_ALIGN.CENTER if c_idx == 1 else PP_ALIGN.LEFT
            p.font.name = font_name
            p.font.size = Pt(body_pt)
            if is_last and highlight_last_row:
                p.font.bold = True
                if c_idx == 1:
                    p.font.color.rgb = hex_to_rgb(highlight_color)
                elif c_idx == num_cols - 1:
                    p.font.color.rgb = hex_to_rgb(accent_color)
                else:
                    p.font.color.rgb = hex_to_rgb(header_color)
            else:
                p.font.bold = c_idx == 1
                p.font.color.rgb = hex_to_rgb(header_color if c_idx == 1 else INK)

    return t_shape

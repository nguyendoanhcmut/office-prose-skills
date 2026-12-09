from __future__ import annotations

import io
import math
import os
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from PIL import ImageFont
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

_PRIVATE_PREFIXES = ("/ppt/charts/", "/ppt/notesSlides/", "/ppt/diagrams/", "/ppt/embeddings/")
_R_EMBED_ATTR = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"

_PIL_FONT_CACHE: dict[tuple[str, bool], ImageFont.FreeTypeFont | None] = {}
_KNOWN_TTF_MAP: dict[tuple[str, bool], tuple[str, ...]] = {
    ("calibri", False): ("calibri.ttf", "arial.ttf", "segoeui.ttf"),
    ("calibri", True): ("calibrib.ttf", "calibri.ttf", "arialbd.ttf"),
    ("arial", False): ("arial.ttf", "calibri.ttf"),
    ("arial", True): ("arialbd.ttf", "arial.ttf"),
    ("cabin", False): ("Cabin-Regular.ttf", "arial.ttf", "calibri.ttf"),
    ("cabin", True): ("Cabin-Bold.ttf", "Cabin-Regular.ttf", "arialbd.ttf"),
    ("georgia", False): ("georgia.ttf", "times.ttf"),
    ("georgia", True): ("georgiab.ttf", "georgia.ttf"),
    ("segoe ui", False): ("segoeui.ttf", "calibri.ttf"),
    ("segoe ui", True): ("segoeuib.ttf", "segoeui.ttf"),
}


def _load_pil_font(family: str = "Calibri", bold: bool = False) -> ImageFont.FreeTypeFont | None:
    key = ((family or "Calibri").strip().lower(), bool(bold))
    if key in _PIL_FONT_CACHE:
        return _PIL_FONT_CACHE[key]
    dirs = [
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
        Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        / "Microsoft"
        / "Windows"
        / "Fonts",
    ]
    cands = list(_KNOWN_TTF_MAP.get(key, ()))
    slug = re.sub(r"[^a-z0-9]", "", key[0])
    if slug:
        cands.extend([f"{slug}b.ttf", f"{slug}bd.ttf", f"{slug}.ttf"] if bold else [f"{slug}.ttf"])
    cands.extend(["calibri.ttf", "arial.ttf"])
    loaded = None
    for d in dirs:
        if not d.is_dir():
            continue
        for fname in cands:
            p = d / fname
            if p.is_file():
                try:
                    loaded = ImageFont.truetype(str(p), 100)
                    break
                except Exception:
                    continue
        if loaded is not None:
            break
    _PIL_FONT_CACHE[key] = loaded
    return loaded


def _char_advance_pt(ch: str, font_pt: float) -> float:
    if ch in " il1.,:;!|'":
        return 0.28 * font_pt
    if ch in "mwMW@%":
        return 0.78 * font_pt
    if "\u4e00" <= ch <= "\u9fff":
        return 1.0 * font_pt
    return (0.64 if ch.isupper() else 0.53) * font_pt


def _measure_line_advance_pt(text: str, font_pt: float, family: str = "Calibri", bold: bool = False) -> float:
    if not text:
        return 0.0
    pil_f = _load_pil_font(family, bold=bold)
    if pil_f is not None:
        try:
            adv = (float(pil_f.getlength(text)) / 100.0) * font_pt
            # Variable/regular fallback when dedicated bold TTF is absent needs a mild faux-bold widen factor
            if bold and "bold" not in Path(getattr(pil_f, "path", "")).stem.lower() and not Path(getattr(pil_f, "path", "")).stem.lower().endswith(("b", "bd")):
                adv *= 1.06
            return adv
        except Exception:
            pass
    return sum(_char_advance_pt(ch, font_pt) for ch in text) * (1.18 * (1.05 if bold else 1.0))


def validate_pptx_opc_package(pptx_path: Path) -> list[str]:
    errors: list[str] = []
    with zipfile.ZipFile(io.BytesIO(Path(pptx_path).read_bytes()), "r") as zf:
        names = zf.namelist()
        seen: set[str] = set()
        for name in names:
            if name in seen:
                errors.append(f"[ERROR][OPC] Duplicate ZIP entry in package: {name}")
            seen.add(name)

        svg_default = False
        svg_overrides: set[str] = set()
        if "[Content_Types].xml" in seen:
            try:
                ct_root = ET.fromstring(zf.read("[Content_Types].xml"))
                for elem in ct_root:
                    tag = elem.tag.rsplit("}", 1)[-1]
                    ctype = elem.attrib.get("ContentType", "").strip().lower()
                    if tag == "Default" and elem.attrib.get("Extension", "").strip().lower() == "svg" and ctype == "image/svg+xml":
                        svg_default = True
                    elif tag == "Override" and ctype == "image/svg+xml":
                        pname = elem.attrib.get("PartName", "").strip()
                        if pname:
                            svg_overrides.add(pname)
            except ET.ParseError as exc:
                errors.append(f"[ERROR][OPC] Malformed XML in [Content_Types].xml: {exc}")

        for svg_name in sorted(n for n in seen if n.lower().endswith(".svg")):
            if not (svg_default or f"/{svg_name}" in svg_overrides):
                errors.append(
                    f"[ERROR][OPC] Missing image/svg+xml content type in [Content_Types].xml for /{svg_name}"
                )

        private_refs: dict[str, list[str]] = {}
        slide_rels_map: dict[str, dict[str, str]] = {}
        for rels_name in [n for n in names if n.endswith(".rels")]:
            base_dir = posixpath.dirname(posixpath.dirname(rels_name))
            try:
                root = ET.fromstring(zf.read(rels_name))
            except ET.ParseError as exc:
                errors.append(f"[ERROR][OPC] Malformed XML in {rels_name}: {exc}")
                continue
            is_slide_rels = rels_name.startswith("ppt/slides/_rels/slide") and rels_name.endswith(".xml.rels")
            rel_lookup: dict[str, str] = {}
            for rel in root:
                if rel.attrib.get("TargetMode", "") == "External":
                    continue
                target = rel.attrib.get("Target", "").strip()
                if not target:
                    continue
                norm = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join(base_dir, target))
                rid = rel.attrib.get("Id", "").strip()
                if rid:
                    rel_lookup[rid] = norm
                if norm not in seen:
                    errors.append(f"[ERROR][OPC] Broken internal relationship in {rels_name}: target '{target}' ({norm}) missing")
                opc_path = "/" + norm
                if is_slide_rels and opc_path.startswith(_PRIVATE_PREFIXES):
                    private_refs.setdefault(opc_path, []).append(rels_name)
            if is_slide_rels:
                slide_rels_map[rels_name] = rel_lookup

        for slide_xml in sorted(n for n in seen if n.startswith("ppt/slides/slide") and n.endswith(".xml")):
            rels_name = f"ppt/slides/_rels/{posixpath.basename(slide_xml)}.rels"
            rel_lookup = slide_rels_map.get(rels_name, {})
            try:
                s_root = ET.fromstring(zf.read(slide_xml))
            except ET.ParseError as exc:
                errors.append(f"[ERROR][OPC] Malformed XML in {slide_xml}: {exc}")
                continue
            for elem in s_root.iter():
                if elem.tag.endswith("}svgBlip") or elem.tag == "svgBlip":
                    rid = (elem.attrib.get(_R_EMBED_ATTR) or elem.attrib.get("r:embed") or "").strip()
                    if not rid or rid not in rel_lookup:
                        errors.append(
                            f"[ERROR][OPC] Broken asvg:svgBlip in {slide_xml}: missing relationship rId '{rid}'"
                        )
                        continue
                    target_part = rel_lookup[rid]
                    if target_part not in seen:
                        errors.append(
                            f"[ERROR][OPC] Broken asvg:svgBlip in {slide_xml}: target '{target_part}' missing from package"
                        )
                    elif not (svg_default or f"/{target_part}" in svg_overrides):
                        errors.append(
                            f"[ERROR][OPC] Missing image/svg+xml content type in [Content_Types].xml for /{target_part}"
                        )

        for opc_path, owners in sorted(private_refs.items()):
            if len(owners) >= 2:
                errors.append(f"[ERROR][OPC] Slide-private part aliased across slides: {opc_path} referenced by {', '.join(owners)}")
    return errors


def _para_font_pt(para: Any, fallback_pt: float = 18.0) -> float:
    if getattr(para, "font", None) and getattr(para.font, "size", None):
        return float(para.font.size.pt)
    for run in para.runs:
        if getattr(run, "font", None) and getattr(run.font, "size", None):
            return float(run.font.size.pt)
    return fallback_pt


def _para_font_style(para: Any) -> tuple[str, bool]:
    fam = (getattr(getattr(para, "font", None), "name", None) or "").strip()
    bold = bool(getattr(getattr(para, "font", None), "bold", False))
    for run in getattr(para, "runs", ()):
        rf = getattr(run, "font", None)
        if rf is not None:
            if not fam and getattr(rf, "name", None):
                fam = str(rf.name).strip()
            if getattr(rf, "bold", None) is not None:
                bold = bool(rf.bold)
            if fam:
                break
    return (fam or "Calibri"), bold


def audit_slide_slot_capacities(prs: Any) -> dict[str, Any]:
    overflows: list[dict[str, Any]] = []
    capacities: list[dict[str, Any]] = []
    for slide_idx, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            tf = shape.text_frame
            if not (tf.text or "").strip():
                continue
            w_emu, h_emu = getattr(shape, "width", 0) or 0, getattr(shape, "height", 0) or 0
            if w_emu <= 0 or h_emu <= 0:
                continue
            width_pt, height_pt = float(w_emu) / 12700.0, float(h_emu) / 12700.0
            valid_pts = [_para_font_pt(p, 0.0) for p in tf.paragraphs if (p.text or "").strip()]
            valid_pts = [s for s in valid_pts if s > 0.0]
            font_pt = sum(valid_pts) / len(valid_pts) if valid_pts else 18.0
            ml_pt = float(tf.margin_left) / 12700.0 if tf.margin_left is not None else 7.2
            mr_pt = float(tf.margin_right) / 12700.0 if tf.margin_right is not None else 7.2
            mt_pt = float(tf.margin_top) / 12700.0 if tf.margin_top is not None else 3.6
            mb_pt = float(tf.margin_bottom) / 12700.0 if tf.margin_bottom is not None else 3.6
            usable_w_pt = max(18.0, width_pt - ml_pt - mr_pt)
            usable_h_pt = max(12.0, height_pt - mt_pt - mb_pt)
            max_lines = max(1, int(usable_h_pt // (1.22 * font_pt)))
            estimated_lines = 0
            for para in tf.paragraphs:
                p_text = (para.text or "").strip()
                if not p_text:
                    continue
                p_font_pt = _para_font_pt(para, font_pt)
                p_fam, p_bold = _para_font_style(para)
                for raw_line in p_text.splitlines() or [p_text]:
                    adv_pt = _measure_line_advance_pt(raw_line, p_font_pt, p_fam, p_bold)
                    estimated_lines += max(1, int(math.ceil((adv_pt / usable_w_pt) - 0.15)))
            entry = {
                "slide": slide_idx,
                "shape_name": getattr(shape, "name", "Shape"),
                "font_pt": round(font_pt, 1),
                "max_lines": max_lines,
                "estimated_lines": estimated_lines,
                "overflow": bool(estimated_lines > max_lines and height_pt < 450.0 and font_pt < 60.0),
            }
            capacities.append(entry)
            if entry["overflow"]:
                overflows.append(entry)
    return {"overflow_count": len(overflows), "overflows": overflows, "slot_capacities": capacities}


def _bt709_luminance(hex_str: str) -> float:
    clean = (hex_str or "000000").strip().lstrip("#").upper()
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    if len(clean) != 6:
        return 0.0
    rgb = [int(clean[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _bt709_contrast(hex_a: str, hex_b: str) -> float:
    la, lb = _bt709_luminance(hex_a), _bt709_luminance(hex_b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _explicit_rgb_hex(color_obj: Any) -> str | None:
    try:
        if color_obj is not None and color_obj.type == 1 and color_obj.rgb is not None:
            return str(color_obj.rgb).upper()
    except Exception:
        pass
    return None


def _explicit_solid_fill_hex(fill_obj: Any) -> tuple[str, str | None]:
    """Return (kind, hex_or_None) where kind in {'solid_rgb', 'none', 'opaque_other'}."""
    try:
        if fill_obj is None or fill_obj.type in (None, 5):  # None or MSO_FILL.BACKGROUND
            return ("none", None)
        if fill_obj.type == 1:  # MSO_FILL.SOLID
            hx = _explicit_rgb_hex(fill_obj.fore_color)
            return ("solid_rgb", hx) if hx else ("opaque_other", None)
        return ("opaque_other", None)
    except Exception:
        return ("opaque_other", None)


def _liang_barsky(x1: float, y1: float, x2: float, y2: float, rx1: float, ry1: float, rx2: float, ry2: float) -> bool:
    if rx2 <= rx1 or ry2 <= ry1:
        return False
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - rx1), (dx, rx2 - x1), (-dy, y1 - ry1), (dy, ry2 - y1)):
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


def _connector_endpoints_in(shp: Any) -> tuple[tuple[float, float], tuple[float, float]]:
    x = float(shp.left or 0) / 914400.0
    y = float(shp.top or 0) / 914400.0
    w = float(shp.width or 0) / 914400.0
    h = float(shp.height or 0) / 914400.0
    el = shp._element
    sp_pr = el.find("{http://schemas.openxmlformats.org/presentationml/2006/main}spPr")
    xfrm = sp_pr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}xfrm") if sp_pr is not None else None
    fh = (xfrm.get("flipH") == "1") if xfrm is not None else False
    fv = (xfrm.get("flipV") == "1") if xfrm is not None else False
    x1, x2 = (x + w, x) if fh else (x, x + w)
    y1, y2 = (y + h, y) if fv else (y, y + h)
    return (x1, y1), (x2, y2)


def _textbox_ink_bounds_in(shp: Any) -> tuple[float, float, float, float]:
    x = float(shp.left or 0) / 914400.0
    y = float(shp.top or 0) / 914400.0
    w = float(shp.width or 0) / 914400.0
    h = float(shp.height or 0) / 914400.0
    tf = shp.text_frame
    ml = float(tf.margin_left or 0) / 914400.0
    mr = float(tf.margin_right or 0) / 914400.0
    mt = float(tf.margin_top or 0) / 914400.0
    mb = float(tf.margin_bottom or 0) / 914400.0
    usable_w_pt = max(12.0, (w - ml - mr) * 72.0)
    max_line_w_pt = 0.0
    total_h_pt = 0.0
    for para in tf.paragraphs:
        ptxt = (para.text or "").strip()
        if not ptxt:
            continue
        p_pt = _para_font_pt(para, 12.0)
        p_fam, p_bold = _para_font_style(para)
        for ln in ptxt.splitlines() or [ptxt]:
            adv = _measure_line_advance_pt(ln, p_pt, p_fam, p_bold)
            n_l = max(1, math.ceil((adv * 1.18) / usable_w_pt)) if tf.word_wrap else 1
            max_line_w_pt = max(max_line_w_pt, min(usable_w_pt, adv * 1.18))
            total_h_pt += n_l * p_pt * 1.18
    inner_w = min(max(0.0, w - ml - mr), max_line_w_pt / 72.0)
    inner_h = min(max(0.0, h - mt - mb), total_h_pt / 72.0)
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


def validate_layout_warnings(prs: Any) -> list[str]:
    """Return non-fatal template-safe [WARN][Layout] warnings for low contrast and crossings."""
    warns: list[str] = []
    arrow_types = {
        MSO_AUTO_SHAPE_TYPE.RIGHT_ARROW,
        MSO_AUTO_SHAPE_TYPE.LEFT_ARROW,
        MSO_AUTO_SHAPE_TYPE.UP_ARROW,
        MSO_AUTO_SHAPE_TYPE.DOWN_ARROW,
        MSO_AUTO_SHAPE_TYPE.CHEVRON,
    }
    for s_idx, sld in enumerate(prs.slides, start=1):
        bg_kind, slide_bg_hex = _explicit_solid_fill_hex(getattr(getattr(sld, "background", None), "fill", None))
        shapes = list(sld.shapes)
        z_layers: list[tuple[int, tuple[float, float, float, float], str, str | None]] = []
        connectors: list[tuple[str, tuple[float, float], tuple[float, float]]] = []
        narrow_arrows: list[tuple[str, tuple[float, float, float, float]]] = []
        textboxes: list[tuple[str, tuple[float, float, float, float], tuple[float, float, float, float]]] = []

        for idx_s, shp in enumerate(shapes):
            x = float(getattr(shp, "left", 0) or 0) / 914400.0
            y = float(getattr(shp, "top", 0) or 0) / 914400.0
            w = float(getattr(shp, "width", 0) or 0) / 914400.0
            h = float(getattr(shp, "height", 0) or 0) / 914400.0
            bbox = (x, y, x + w, y + h)
            stype = getattr(shp, "shape_type", None)

            if stype == MSO_SHAPE_TYPE.PICTURE:
                z_layers.append((idx_s, bbox, "photo", None))
                continue

            if stype == MSO_SHAPE_TYPE.LINE:
                p1, p2 = _connector_endpoints_in(shp)
                connectors.append((getattr(shp, "name", "Connector"), p1, p2))
                continue

            fill_kind, fill_hex = _explicit_solid_fill_hex(getattr(shp, "fill", None))
            if fill_kind in ("solid_rgb", "opaque_other"):
                z_layers.append((idx_s, bbox, fill_kind, fill_hex))

            has_text = bool(getattr(shp, "has_text_frame", False) and (shp.text_frame.text or "").strip())
            if stype == MSO_SHAPE_TYPE.AUTO_SHAPE and not has_text and w < 8.0:
                try:
                    ast = shp.auto_shape_type
                except Exception:
                    ast = None
                if ast in arrow_types or (ast == MSO_AUTO_SHAPE_TYPE.RECTANGLE and 0.06 < min(w, h) <= 0.22 and max(w, h) >= 0.40):
                    if fill_kind != "none":
                        narrow_arrows.append((getattr(shp, "name", "FlowArrow"), bbox))

            # Check BT.709 low contrast (< 4.5:1) when both fg and bg are explicit RGB colors
            if getattr(shp, "has_text_frame", False) and has_text:
                if stype == MSO_SHAPE_TYPE.TEXT_BOX:
                    textboxes.append((getattr(shp, "name", "TextBox"), bbox, _textbox_ink_bounds_in(shp)))
                bg_hex: str | None = None
                if fill_kind == "solid_rgb":
                    bg_hex = fill_hex
                elif fill_kind == "none":
                    cx, cy = x + w / 2.0, y + h / 2.0
                    found_layer = False
                    for z_idx, (zx1, zy1, zx2, zy2), z_kind, z_hex in reversed(z_layers):
                        if z_idx < idx_s and zx1 <= cx <= zx2 and zy1 <= cy <= zy2:
                            found_layer = True
                            if z_kind == "solid_rgb":
                                bg_hex = z_hex
                            break  # skip safely if photo or opaque non-RGB fill
                    if not found_layer and bg_kind == "solid_rgb":
                        bg_hex = slide_bg_hex
                if bg_hex is not None:
                    shape_warned = False
                    for para in shp.text_frame.paragraphs:
                        if shape_warned or not (para.text or "").strip():
                            continue
                        p_fg = _explicit_rgb_hex(getattr(getattr(para, "font", None), "color", None))
                        runs = list(getattr(para, "runs", ()))
                        if runs:
                            for run in runs:
                                if not (run.text or "").strip():
                                    continue
                                r_fg = _explicit_rgb_hex(getattr(getattr(run, "font", None), "color", None)) or p_fg
                                if r_fg:
                                    cr = _bt709_contrast(r_fg, bg_hex)
                                    if cr < 4.5:
                                        warns.append(
                                            f"[WARN][Layout] Slide {s_idx}: Low contrast ({cr:.2f}:1 < 4.5:1) in shape {shp.name!r} (#{r_fg} on #{bg_hex})."
                                        )
                                        shape_warned = True
                                        break
                        elif p_fg:
                            cr = _bt709_contrast(p_fg, bg_hex)
                            if cr < 4.5:
                                warns.append(
                                    f"[WARN][Layout] Slide {s_idx}: Low contrast ({cr:.2f}:1 < 4.5:1) in shape {shp.name!r} (#{p_fg} on #{bg_hex})."
                                )
                                shape_warned = True

            if getattr(shp, "has_table", False):
                for r_idx, row in enumerate(shp.table.rows):
                    for c_idx, cell in enumerate(row.cells):
                        ckind, chex = _explicit_solid_fill_hex(getattr(cell, "fill", None))
                        c_bg = chex if ckind == "solid_rgb" else (slide_bg_hex if (ckind == "none" and bg_kind == "solid_rgb") else None)
                        if not c_bg:
                            continue
                        cell_warned = False
                        for para in cell.text_frame.paragraphs:
                            if cell_warned or not (para.text or "").strip():
                                continue
                            p_fg = _explicit_rgb_hex(getattr(getattr(para, "font", None), "color", None))
                            for run in getattr(para, "runs", ()) or ():
                                if not (run.text or "").strip():
                                    continue
                                r_fg = _explicit_rgb_hex(getattr(getattr(run, "font", None), "color", None)) or p_fg
                                if r_fg:
                                    cr = _bt709_contrast(r_fg, c_bg)
                                    if cr < 4.5:
                                        warns.append(
                                            f"[WARN][Layout] Slide {s_idx}: Low table contrast ({cr:.2f}:1 < 4.5:1) in {shp.name!r} R{r_idx+1}C{c_idx+1} (#{r_fg} on #{c_bg})."
                                        )
                                        cell_warned = True
                                        break

        # Connector & narrow-arrow crossing checks against TextBox interiors
        for cname, (x1, y1), (x2, y2) in connectors:
            for tname, (tx1, ty1, tx2, ty2), _ in textboxes:
                if _liang_barsky(x1, y1, x2, y2, tx1 + 0.03, ty1 + 0.03, tx2 - 0.03, ty2 - 0.03):
                    warns.append(f"[WARN][Layout] Slide {s_idx}: Connector {cname!r} crosses interior of {tname!r}.")
        for aname, (ax1, ay1, ax2, ay2) in narrow_arrows:
            for tname, (tx1, ty1, tx2, ty2), (ix1, iy1, ix2, iy2) in textboxes:
                if ax1 <= tx1 and ay1 <= ty1 and ax2 >= tx2 and ay2 >= ty2:
                    continue
                sx1, sy1 = max(tx1 + 0.03, ix1), max(ty1 + 0.03, iy1)
                sx2, sy2 = min(tx2 - 0.03, ix2), min(ty2 - 0.03, iy2)
                if sx2 > sx1 and sy2 > sy1 and min(ax2, sx2) > max(ax1, sx1) and min(ay2, sy2) > max(ay1, sy1):
                    warns.append(f"[WARN][Layout] Slide {s_idx}: Flow shape {aname!r} crosses interior of {tname!r}.")
    return warns

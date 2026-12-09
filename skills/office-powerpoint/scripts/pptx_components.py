from __future__ import annotations

import copy
import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.opc.packuri import PackURI

R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SKILL_DIR / "templates"
PREVIEWS_DIR = TEMPLATES_DIR / "previews"
REGISTRY_PATH = TEMPLATES_DIR / "registry.json"
COMPONENTS_DIR = TEMPLATES_DIR / "components"
COMPONENTS_REGISTRY_PATH = TEMPLATES_DIR / "components_registry.json"
COMPONENTS_PREVIEW_DIR = PREVIEWS_DIR / "components"

CATEGORY_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("process_flow", ("process", "step", "roadmap", "gantt", "method", "workflow", "timeline")),
    ("comparison_grid", ("two_col", "three_col", "four_col", "grid", "comparison", "pros_cons", "cards")),
    ("table", ("table",)),
    ("chart_data", ("chart", "dashboard", "stats", "kpi", "key_stat", "gauge", "map")),
    ("figure_split", ("split", "figure", "schematic", "diagram", "photo", "hierarchy", "tree")),
    ("agenda_section", ("agenda", "outline", "section", "gallery_hub", "spotlight")),
    ("cover", ("cover",)),
    ("narrative_closing", ("content", "narrative", "quote", "conclusion", "motivation", "background", "results", "team", "lab_intro", "thank_you", "closing", "detail")),
]


def classify_archetype(archetype_name: str) -> str:
    low = archetype_name.lower()
    for cat, tokens in CATEGORY_RULES:
        if any(tok in low for tok in tokens):
            return cat
    return "narrative_closing"


def strip_alternate_content(slide: Any) -> int:
    """Remove <mc:AlternateContent> nodes directly from slide _spTree (skipped by python-pptx slide.shapes)."""
    sp_tree = slide.shapes._spTree
    removed = 0
    for child in list(sp_tree):
        if child.tag.endswith("AlternateContent"):
            sp_tree.remove(child)
            removed += 1
    return removed


def _load_templates_registry() -> Dict[str, Any]:
    if not REGISTRY_PATH.is_file():
        return {"templates": []}
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def _load_custom_components() -> List[Dict[str, Any]]:
    if not COMPONENTS_REGISTRY_PATH.is_file():
        return []
    data = json.loads(COMPONENTS_REGISTRY_PATH.read_text(encoding="utf-8"))
    return [c for c in data.get("components", []) if c.get("custom")]


def build_components_index(save: bool = True) -> Dict[str, Any]:
    """Index all archetype slides across curated templates + custom components."""
    reg = _load_templates_registry()
    custom_items = _load_custom_components()
    components: List[Dict[str, Any]] = []
    seen_ids: set[str] = set()

    for tpl in reg.get("templates", []):
        tid = tpl["id"]
        tpath = Path(tpl.get("path", TEMPLATES_DIR / tpl.get("file", "")))
        if not tpath.is_file():
            tpath = TEMPLATES_DIR / tpl.get("file", "")
        dims = tpl.get("dimensions", {})
        w_in = dims.get("width_inches", 13.333)
        h_in = dims.get("height_inches", 7.5)
        fonts = tpl.get("fonts", [])
        archetypes = tpl.get("archetypes", {})
        for arch_name, slide_num in archetypes.items():
            cid = f"{tid}:{arch_name}"
            if cid in seen_ids:
                continue
            seen_ids.add(cid)
            preview_png = PREVIEWS_DIR / tid / f"slide_{int(slide_num):02d}.png"
            components.append({
                "id": cid,
                "template_id": tid,
                "archetype": arch_name,
                "category": classify_archetype(arch_name),
                "slide_num": int(slide_num),
                "pptx_path": str(tpath),
                "preview_png": str(preview_png) if preview_png.is_file() else "",
                "width_inches": w_in,
                "height_inches": h_in,
                "fonts": fonts,
                "custom": False,
            })

    for item in custom_items:
        if item["id"] not in seen_ids:
            seen_ids.add(item["id"])
            components.append(item)

    cats: Dict[str, int] = {}
    for c in components:
        cats[c["category"]] = cats.get(c["category"], 0) + 1

    payload = {
        "total_components": len(components),
        "categories": dict(sorted(cats.items())),
        "components": components,
    }
    if save:
        COMPONENTS_REGISTRY_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def _load_font(size: int) -> ImageFont.ImageFont:
    for cand in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"):
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _render_contact_sheet(
    items: List[Tuple[str, str, Path]],
    out_path: Path,
    title: str,
    cols: int = 3,
    thumb_w: int = 440,
    thumb_h: int = 248,
) -> Path:
    """Render a crisp labeled PNG contact sheet for Vision selection."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    valid = [(cid, sub, p) for cid, sub, p in items if p and p.is_file()]
    if not valid:
        raise FileNotFoundError(f"No preview PNG images found to render contact sheet: {title}")

    pad = 18
    label_h = 52
    header_h = 56
    rows = math.ceil(len(valid) / cols)
    canvas_w = pad + cols * (thumb_w + pad)
    canvas_h = header_h + pad + rows * (thumb_h + label_h + pad)

    canvas = Image.new("RGB", (canvas_w, canvas_h), (248, 250, 252))
    draw = ImageDraw.Draw(canvas)
    f_hdr = _load_font(22)
    f_id = _load_font(14)
    f_sub = _load_font(12)

    draw.rectangle([0, 0, canvas_w, header_h], fill=(11, 61, 107))
    draw.text((pad, 15), title, fill=(255, 255, 255), font=f_hdr)

    for idx, (cid, sub, png_path) in enumerate(valid):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (thumb_w + pad)
        y0 = header_h + pad + r * (thumb_h + label_h + pad)

        # Card backdrop
        draw.rectangle([x0 - 2, y0 - 2, x0 + thumb_w + 2, y0 + thumb_h + label_h],
                       fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        with Image.open(png_path) as im:
            im_rgb = im.convert("RGB")
            im_rgb.thumbnail((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            ox = x0 + (thumb_w - im_rgb.width) // 2
            oy = y0 + (thumb_h - im_rgb.height) // 2
            canvas.paste(im_rgb, (ox, oy))

        draw.line([x0, y0 + thumb_h, x0 + thumb_w, y0 + thumb_h], fill=(226, 232, 240), width=1)
        draw.text((x0 + 8, y0 + thumb_h + 6), cid[:48], fill=(11, 61, 107), font=f_id)
        draw.text((x0 + 8, y0 + thumb_h + 27), sub[:56], fill=(71, 85, 105), font=f_sub)

    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def generate_templates_gallery() -> Dict[str, Any]:
    """Generate a master visual contact sheet of all whole-deck templates in registry.json."""
    reg = _load_templates_registry()
    items: List[Tuple[str, str, Path]] = []
    montages: Dict[str, str] = {}
    for tpl in reg.get("templates", []):
        tid = tpl["id"]
        m_path = Path(tpl.get("preview_montage", PREVIEWS_DIR / tid / "montage.png"))
        if not m_path.is_file():
            m_path = PREVIEWS_DIR / tid / "montage.png"
        if m_path.is_file():
            montages[tid] = str(m_path)
        # Prefer cover slide PNG for crisp gallery thumbnail, fall back to slide_01.png or montage.png
        cover_num = tpl.get("archetypes", {}).get("cover", 1)
        thumb = PREVIEWS_DIR / tid / f"slide_{int(cover_num):02d}.png"
        if not thumb.is_file():
            thumb = PREVIEWS_DIR / tid / "slide_01.png"
        if not thumb.is_file():
            thumb = m_path
        sub = f"{tpl.get('total_slides', 0)} slides | {', '.join(tpl.get('fonts', [])[:2])}"
        items.append((tid, sub, thumb))

    out_png = PREVIEWS_DIR / "ALL_TEMPLATES_GALLERY.png"
    _render_contact_sheet(
        items,
        out_png,
        title="Office PowerPoint — Whole-Deck Template Gallery (Inspect with Vision)",
        cols=3,
    )
    return {
        "gallery_png": str(out_png),
        "total_templates": len(reg.get("templates", [])),
        "montages": montages,
    }


def generate_components_gallery(category: Optional[str] = None, max_items: int = 24) -> Dict[str, Any]:
    """Generate visual contact sheets of native slide components grouped by category."""
    idx = build_components_index(save=True)
    comps = idx["components"]
    if category:
        comps = [c for c in comps if c["category"] == category]
        if not comps:
            raise ValueError(f"No components found for category '{category}'. Available: {list(idx['categories'].keys())}")

    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for c in comps:
        if c.get("preview_png") and Path(c["preview_png"]).is_file():
            grouped.setdefault(c["category"], []).append(c)

    galleries: Dict[str, str] = {}
    for cat, clist in sorted(grouped.items()):
        # Deduplicate same (template_id, slide_num) so gallery isn't cluttered by aliases
        dedup: List[Dict[str, Any]] = []
        seen_slide: set[Tuple[str, int]] = set()
        for c in clist:
            key = (c["template_id"], c["slide_num"])
            if key not in seen_slide:
                seen_slide.add(key)
                dedup.append(c)
        dedup = dedup[:max_items]
        items = [
            (c["id"], f"Slide {c['slide_num']} | {', '.join(c.get('fonts', [])[:2])}", Path(c["preview_png"]))
            for c in dedup
        ]
        out_png = COMPONENTS_PREVIEW_DIR / f"gallery_{cat}.png"
        _render_contact_sheet(
            items,
            out_png,
            title=f"Component Gallery: {cat} ({len(dedup)} native layouts — Pick ID for graft)",
            cols=3,
        )
        galleries[cat] = str(out_png)

    return {
        "categories": idx["categories"],
        "galleries": galleries,
    }


def register_custom_components(
    source_pptx: str,
    category: str,
    slides: Optional[List[int]] = None,
    prefix: Optional[str] = None,
    render_fn: Any = None,
) -> Dict[str, Any]:
    """Copy a user .pptx component pack into templates/components/, render PNGs, and register."""
    src = Path(source_pptx).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Source PPTX not found: {source_pptx}")

    COMPONENTS_DIR.mkdir(parents=True, exist_ok=True)
    slug = (prefix or src.stem).lower().replace(" ", "-")
    dest_pptx = COMPONENTS_DIR / f"{slug}.pptx"
    shutil.copy2(src, dest_pptx)

    prs = Presentation(str(dest_pptx))
    total = len(prs.slides)
    selected = slides if slides else list(range(1, total + 1))
    w_in = round(prs.slide_width.inches, 3)
    h_in = round(prs.slide_height.inches, 3)

    prev_dir = COMPONENTS_PREVIEW_DIR / slug
    prev_dir.mkdir(parents=True, exist_ok=True)
    if render_fn is not None:
        render_fn(pptx_path=dest_pptx, png_dir=str(prev_dir), dpi=120, slides=selected)

    existing_custom = [c for c in _load_custom_components() if c.get("template_id") != slug]
    added: List[Dict[str, Any]] = []
    for snum in selected:
        if 1 <= snum <= total:
            png = prev_dir / f"slide_{snum:02d}.png"
            entry = {
                "id": f"{slug}:slide_{snum:02d}",
                "template_id": slug,
                "archetype": f"slide_{snum:02d}",
                "category": category,
                "slide_num": snum,
                "pptx_path": str(dest_pptx),
                "preview_png": str(png) if png.is_file() else "",
                "width_inches": w_in,
                "height_inches": h_in,
                "fonts": [],
                "custom": True,
            }
            existing_custom.append(entry)
            added.append(entry)

    # Save custom entries into components_registry.json, then rebuild full index
    COMPONENTS_REGISTRY_PATH.write_text(
        json.dumps({"components": existing_custom}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    full_idx = build_components_index(save=True)
    gal = generate_components_gallery(category=category)
    return {
        "registered_count": len(added),
        "components": added,
        "gallery_png": gal["galleries"].get(category, ""),
        "total_components": full_idx["total_components"],
    }


def _copy_part_to_package(dst_pkg: Any, src_part: Any, used_names: set[str]) -> Any:
    """Safely clone an OPC part (media/chart/etc.) from a source package into dst_pkg."""
    raw = str(src_part.partname)
    stem, dot, ext = raw.rpartition(".")
    base = stem if dot else raw
    suffix = f".{ext}" if dot else ""
    idx = 1
    cand = raw
    while cand in used_names:
        cand = f"{base}_g{idx}{suffix}"
        idx += 1
    used_names.add(cand)
    new_part = type(src_part).load(PackURI(cand), src_part.content_type, dst_pkg, src_part.blob)
    return new_part


def _scale_xml_coords(el: Any, sx: float, sy: float) -> None:
    """Proportionally scale shape x/y/cx/cy attributes when grafting across different canvas sizes."""
    if abs(sx - 1.0) < 1e-4 and abs(sy - 1.0) < 1e-4:
        return
    for node in el.iter():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in ("off", "chOff"):
            if "x" in node.attrib and node.attrib["x"].lstrip("-").isdigit():
                node.attrib["x"] = str(int(round(int(node.attrib["x"]) * sx)))
            if "y" in node.attrib and node.attrib["y"].lstrip("-").isdigit():
                node.attrib["y"] = str(int(round(int(node.attrib["y"]) * sy)))
        elif tag in ("ext", "chExt"):
            if "cx" in node.attrib and node.attrib["cx"].lstrip("-").isdigit():
                node.attrib["cx"] = str(int(round(int(node.attrib["cx"]) * sx)))
            if "cy" in node.attrib and node.attrib["cy"].lstrip("-").isdigit():
                node.attrib["cy"] = str(int(round(int(node.attrib["cy"]) * sy)))


def graft_component_slide(
    target_pptx: str,
    component_id: str,
    output_pptx: Optional[str] = None,
    font_family: Optional[str] = None,
) -> Dict[str, Any]:
    """Graft a native component slide from the Component Library into target_pptx with full rId remapping."""
    idx = build_components_index(save=False)
    comp = next((c for c in idx["components"] if c["id"] == component_id), None)
    if comp is None:
        raise ValueError(f"Component ID '{component_id}' not found. Run `components list` to see available IDs.")

    src_path = Path(comp["pptx_path"])
    if not src_path.is_file():
        raise FileNotFoundError(f"Component source PPTX missing: {src_path}")

    tgt_path = Path(target_pptx).resolve()
    out_path = Path(output_pptx).resolve() if output_pptx else tgt_path
    if out_path != tgt_path:
        shutil.copy2(tgt_path, out_path)

    dst_prs = Presentation(str(out_path))
    src_prs = Presentation(str(src_path))
    src_slide = src_prs.slides[comp["slide_num"] - 1]

    # Pick a clean Blank layout in destination deck
    blank_layout = next((l for l in dst_prs.slide_layouts if "blank" in l.name.lower()), dst_prs.slide_layouts[-1])
    new_slide = dst_prs.slides.add_slide(blank_layout)

    # Copy all non-layout/non-notes relationships from src_slide into dst_prs package and build rId map
    dst_pkg = dst_prs.part.package
    used_names = {str(p.partname) for p in dst_pkg.iter_parts()}
    rel_map: Dict[str, str] = {}
    for old_rid, rel in src_slide.part.rels.items():
        if "notesSlide" in rel.reltype or "slideLayout" in rel.reltype or "comments" in rel.reltype:
            continue
        if rel.is_external:
            new_rid = new_slide.part.rels.get_or_add_ext_rel(rel.reltype, rel._target)
        else:
            cloned_part = _copy_part_to_package(dst_pkg, rel._target, used_names)
            new_rid = new_slide.part.rels.get_or_add(rel.reltype, cloned_part)
        rel_map[old_rid] = new_rid

    sx = dst_prs.slide_width / src_prs.slide_width
    sy = dst_prs.slide_height / src_prs.slide_height

    # Deep-copy every shape from src_slide._spTree into new_slide._spTree and remap rIds
    copied_shapes = 0
    for child in list(src_slide.shapes._spTree):
        tag = child.tag.rsplit("}", 1)[-1]
        if tag in ("nvGrpSpPr", "grpSpPr"):
            continue
        cloned = copy.deepcopy(child)
        # Strip placeholder tags so PowerPoint doesn't misbind to destination slide master
        for nv in list(cloned.iter()):
            if nv.tag.endswith("}ph"):
                nv.getparent().remove(nv)
        # Remap rIds across all attributes
        for elem in cloned.iter():
            for ak, av in list(elem.attrib.items()):
                if ak.startswith(R_NS) and av in rel_map:
                    elem.attrib[ak] = rel_map[av]
        _scale_xml_coords(cloned, sx, sy)
        new_slide.shapes._spTree.append(cloned)
        copied_shapes += 1

    # Optionally harmonize font family across all runs on the grafted slide
    if font_family:
        for sh in new_slide.shapes:
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        r.font.name = font_family
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                r.font.name = font_family

    dst_prs.save(str(out_path))
    return {
        "output_pptx": str(out_path),
        "grafted_slide_index": len(dst_prs.slides),
        "component_id": component_id,
        "copied_shapes": copied_shapes,
        "remapped_rels": len(rel_map),
        "scale": [round(sx, 4), round(sy, 4)],
    }


def inspect_deck_deep(
    pptx_path: str,
    media_sheet_out: Optional[str] = None,
) -> Dict[str, Any]:
    """Deep-inspect a .pptx for legacy/modern comments, grouped shapes, <mc:AlternateContent>, and ppt/media/* map."""
    import io
    import re
    import xml.etree.ElementTree as ET
    import zipfile

    src = Path(pptx_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"PPTX not found: {pptx_path}")

    prs = Presentation(str(src))
    with zipfile.ZipFile(str(src), "r") as z:
        names = set(z.namelist())
        # Authors (legacy + modern)
        authors: Dict[str, str] = {}
        if "ppt/commentAuthors.xml" in names:
            for elem in ET.fromstring(z.read("ppt/commentAuthors.xml")).iter():
                if elem.tag.endswith("cmAuthor"):
                    authors[elem.attrib.get("id", "")] = elem.attrib.get("name", "")
        for n in names:
            if "person" in n.lower() and n.endswith(".xml"):
                for elem in ET.fromstring(z.read(n)).iter():
                    if elem.tag.endswith("person"):
                        pid = elem.attrib.get("id", "") or elem.attrib.get("userId", "")
                        authors[pid] = elem.attrib.get("displayName", pid)

        # Slide order from presentation.xml
        pres_root = ET.fromstring(z.read("ppt/presentation.xml"))
        prels = {r.attrib["Id"]: r.attrib["Target"] for r in ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))}
        order = [
            "ppt/" + prels[v].lstrip("/")
            for e in pres_root.iter()
            if e.tag.endswith("}sldId")
            for k, v in e.attrib.items()
            if k.endswith("}id") and v in prels
        ]

        slides_out: List[Dict[str, Any]] = []
        media_thumbs: List[Tuple[str, str, Image.Image]] = []

        for idx, s_xml in enumerate(order, start=1):
            m = re.search(r"slide(\d+)\.xml$", s_xml)
            xml_num = int(m.group(1)) if m else idx
            rels_p = f"ppt/slides/_rels/slide{xml_num}.xml.rels"
            s_comments: List[Dict[str, Any]] = []
            s_media: List[str] = []
            if rels_p in names:
                for rel in ET.fromstring(z.read(rels_p)):
                    tgt = rel.attrib.get("Target", "")
                    rtype = rel.attrib.get("Type", "")
                    if "comment" in rtype.lower() or "comment" in tgt.lower():
                        cp = str(Path("ppt/slides", tgt)).replace("\\", "/")
                        cp = re.sub(r"ppt/slides/\.\./", "ppt/", cp)
                        if cp in names:
                            for cm in ET.fromstring(z.read(cp)).iter():
                                if cm.tag.endswith("}cm") or cm.tag == "cm":
                                    aid = cm.attrib.get("authorId", "")
                                    txts = [t.text for t in cm.iter() if (t.tag.endswith("}text") or t.tag.endswith("}t")) and t.text]
                                    s_comments.append({
                                        "author": authors.get(aid, aid),
                                        "status": cm.attrib.get("status", ""),
                                        "text": " ".join(txts).strip(),
                                    })
                    if "media/" in tgt:
                        mp = re.sub(r"ppt/slides/\.\./", "ppt/", f"ppt/slides/{tgt}")
                        if mp in names:
                            bname = Path(mp).name
                            s_media.append(bname)
                            if media_sheet_out and Path(mp).suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"):
                                try:
                                    im = Image.open(io.BytesIO(z.read(mp))).convert("RGB")
                                    media_thumbs.append((f"S{idx:02d} | {bname}", f"{im.width}x{im.height}px", im))
                                except Exception:
                                    pass

            sroot = ET.fromstring(z.read(s_xml))
            alt_cnt = sum(1 for el in sroot.iter() if el.tag.endswith("AlternateContent"))
            grp_cnt = sum(1 for el in sroot.iter() if el.tag.endswith("}grpSp"))
            shapes_geo: List[Dict[str, Any]] = []
            notes_txt = ""
            if idx <= len(prs.slides):
                sld_obj = prs.slides[idx - 1]
                for sh in sld_obj.shapes:
                    shapes_geo.append({
                        "name": sh.name,
                        "type": str(sh.shape_type),
                        "box_in": [
                            round(sh.left.inches, 2) if sh.left is not None else 0.0,
                            round(sh.top.inches, 2) if sh.top is not None else 0.0,
                            round(sh.width.inches, 2) if sh.width is not None else 0.0,
                            round(sh.height.inches, 2) if sh.height is not None else 0.0,
                        ],
                    })
                try:
                    if getattr(sld_obj, "has_notes_slide", False) and sld_obj.notes_slide and sld_obj.notes_slide.notes_text_frame:
                        notes_txt = (sld_obj.notes_slide.notes_text_frame.text or "").strip()
                except Exception:
                    notes_txt = ""

            slides_out.append({
                "slide": idx,
                "comments": s_comments,
                "notes": notes_txt,
                "alternate_content_count": alt_cnt,
                "group_shape_count": grp_cnt,
                "media": s_media,
                "shape_count": len(shapes_geo),
                "shapes": shapes_geo,
            })

    sheet_saved = ""
    if media_sheet_out and media_thumbs:
        out_p = Path(media_sheet_out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        cols, tw, th, pad, lh, hh = 4, 260, 170, 14, 42, 48
        rows = math.ceil(len(media_thumbs) / cols)
        cw = pad + cols * (tw + pad)
        ch = hh + pad + rows * (th + lh + pad)
        canvas = Image.new("RGB", (cw, ch), (248, 250, 252))
        draw = ImageDraw.Draw(canvas)
        f_hdr, f_id, f_sub = _load_font(18), _load_font(12), _load_font(11)
        draw.rectangle([0, 0, cw, hh], fill=(19, 41, 75))
        draw.text((pad, 13), f"Extracted Media Sheet: {src.name} ({len(media_thumbs)} raster assets)", fill=(255, 255, 255), font=f_hdr)
        for i, (lbl, sub, im) in enumerate(media_thumbs):
            r, c = i // cols, i % cols
            x0, y0 = pad + c * (tw + pad), hh + pad + r * (th + lh + pad)
            draw.rectangle([x0 - 1, y0 - 1, x0 + tw + 1, y0 + th + lh], fill=(255, 255, 255), outline=(203, 213, 225), width=1)
            im_c = im.copy()
            im_c.thumbnail((tw - 8, th - 8), Image.Resampling.LANCZOS)
            canvas.paste(im_c, (x0 + (tw - im_c.width) // 2, y0 + (th - im_c.height) // 2))
            draw.text((x0 + 6, y0 + th + 4), lbl[:34], fill=(19, 41, 75), font=f_id)
            draw.text((x0 + 6, y0 + th + 21), sub, fill=(100, 116, 139), font=f_sub)
        canvas.save(out_p, format="PNG", optimize=True)
        sheet_saved = str(out_p)

    return {
        "pptx": str(src),
        "total_slides": len(slides_out),
        "total_comments": sum(len(s["comments"]) for s in slides_out),
        "total_alternate_content": sum(s["alternate_content_count"] for s in slides_out),
        "total_group_shapes": sum(s["group_shape_count"] for s in slides_out),
        "media_sheet_png": sheet_saved,
        "slides": slides_out,
    }

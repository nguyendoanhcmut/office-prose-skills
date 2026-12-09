from __future__ import annotations

import re
from typing import Any, Dict

from pptx.chart.data import CategoryChartData
from pptx.opc.packuri import PackURI

R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PRIVATE_REL_TOKENS = (
    "chart", "chartEx", "diagramData", "diagramLayout", "diagramQuickStyle",
    "diagramColors", "diagramDrawing", "oleObject", "package", "tags",
)
PRIVATE_PART_DIRS = ("/ppt/charts/", "/ppt/diagrams/", "/ppt/embeddings/", "/ppt/tags/")


def _is_private_rel(rel: Any) -> bool:
    if rel.is_external:
        return False
    rel_tail = rel.reltype.rsplit("/", 1)[-1]
    partname = str(getattr(rel._target, "partname", ""))
    return rel_tail in PRIVATE_REL_TOKENS or any(partname.startswith(d) for d in PRIVATE_PART_DIRS)


def _next_pack_uri(partname: str, used_names: set[str]) -> PackURI:
    raw = str(partname)
    m = re.match(r"^(.*?)(\d+)(\.[^./]+)$", raw)
    stem, dot, ext = raw.rpartition(".")
    prefix, suffix = (m.group(1), m.group(3)) if m else ((stem, f".{ext}") if dot else (raw, ""))
    idx = 1
    while f"{prefix}{idx}{suffix}" in used_names:
        idx += 1
    uri = f"{prefix}{idx}{suffix}"
    used_names.add(uri)
    return PackURI(uri)


def _remap_xml_rids(root_el: Any, rel_map: Dict[str, str]) -> None:
    for elem in root_el.iter():
        for attr_k, attr_v in list(elem.attrib.items()):
            if attr_k.startswith(R_NS) and attr_v in rel_map:
                elem.attrib[attr_k] = rel_map[attr_v]


def _clone_part_recursive(package: Any, target_part: Any, used_names: set[str]) -> Any:
    new_partname = _next_pack_uri(str(target_part.partname), used_names)
    new_part = type(target_part).load(new_partname, target_part.content_type, package, target_part.blob)
    child_map: Dict[str, str] = {}
    for c_rid, c_rel in target_part.rels.items():
        if c_rel.is_external:
            new_c_rid = new_part.rels.get_or_add_ext_rel(c_rel.reltype, c_rel._target)
        elif _is_private_rel(c_rel):
            cloned_child = _clone_part_recursive(package, c_rel._target, used_names)
            new_c_rid = new_part.rels.get_or_add(c_rel.reltype, cloned_child)
        else:
            new_c_rid = new_part.rels.get_or_add(c_rel.reltype, c_rel._target)
        child_map[c_rid] = new_c_rid
    if getattr(new_part, "_element", None) is not None and child_map:
        _remap_xml_rids(new_part._element, child_map)
    return new_part


def clone_slide_private_parts(prs: Any, source_slide: Any, new_slide: Any) -> Dict[str, str]:
    """Deep-clone slide-private OPC parts (charts, SmartArt, embedded workbooks) and link shared media."""
    package = prs.part.package
    used_names = {str(p.partname) for p in package.iter_parts()}
    rel_map: Dict[str, str] = {}
    for rel_id, rel in source_slide.part.rels.items():
        if "notesSlide" in rel.reltype or "slideLayout" in rel.reltype:
            continue
        if rel.is_external:
            new_rId = new_slide.part.rels.get_or_add_ext_rel(rel.reltype, rel._target)
        elif _is_private_rel(rel):
            cloned_part = _clone_part_recursive(package, rel._target, used_names)
            new_rId = new_slide.part.rels.get_or_add(rel.reltype, cloned_part)
        else:
            new_rId = new_slide.part.rels.get_or_add(rel.reltype, rel._target)
        rel_map[rel_id] = new_rId
    return rel_map


def patch_slide_chart_data(slide: Any, chart_spec: Dict[str, Any]) -> bool:
    """Replace CategoryChartData in-place on a slide's chart shape from a dict spec."""
    if not isinstance(chart_spec, dict) or not chart_spec.get("series"):
        return False
    want_name = chart_spec.get("shape_name")
    chart_shapes = [sh for sh in slide.shapes if getattr(sh, "has_chart", False)]
    if not chart_shapes:
        return False
    target = next((sh for sh in chart_shapes if want_name and sh.name == want_name), chart_shapes[0])
    chart_data = CategoryChartData()
    chart_data.categories = [str(c) for c in chart_spec.get("categories", [])]
    for s in chart_spec["series"]:
        chart_data.add_series(str(s.get("name", "")), [float(v) for v in s.get("values", [])])
    target.chart.replace_data(chart_data)
    return True

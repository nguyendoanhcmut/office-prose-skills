#!/usr/bin/env python3
"""Domain-agnostic CYCU duotone icon fetcher, composer, and SVG rasterizer."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw

PALETTE = {
    "navy": ("#1B365D", "#DCE9F7"),
    "coral": ("#B83B2A", "#FADBD8"),
    "teal": ("#0E7478", "#D4EFEA"),
    "slate": ("#64748B", "#E2E8F0"),
}

# Structural, domain-neutral glyphs shared across fields
CORE_PRESET = [
    ("target_coral", "target", "coral"),
    ("warning_coral", "warning-triangle", "coral"),
    ("warning_slate", "warning-triangle", "slate"),
    ("check_teal", "clipboard-check", "teal"),
    ("clock_navy", "circle-clock", "navy"),
    ("filter_navy", "filter-2", "navy"),
    ("flask_navy", "erlenmeyer-flask", "navy"),
    ("layers_teal", "layers-1", "teal"),
]


def fetch_url(url: str, timeout: int = 12) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_svg(slug: str, timeout: int = 12) -> str:
    url = f"https://api.iconify.design/streamline-color/{slug}.svg"
    raw = fetch_url(url, timeout=timeout).decode("utf-8")
    if "<svg" not in raw:
        raise ValueError(f"Invalid SVG returned for {slug}")
    return raw


_CATALOG_CACHE: list[str] | None = None

GENERAL_SYNONYMS = {
    "smartphone": ["phone", "mobile"],
    "mobile": ["phone"],
    "microchip": ["chip", "ai-chip", "computer"],
    "gpu": ["chip", "computer"],
    "cpu": ["chip", "computer"],
    "memory": ["database", "harddisk", "layers"],
    "ram": ["chip", "database"],
    "cache": ["database", "layers"],
    "thermal": ["thermometer", "fire"],
    "heat": ["thermometer", "fire"],
    "lightning": ["flash", "bolt", "electricity"],
    "speed": ["flash", "lightning", "rocket"],
    "fast": ["flash", "lightning", "rocket"],
    "energy": ["battery", "flash", "lightning"],
}


def load_streamline_catalog() -> list[str]:
    global _CATALOG_CACHE
    if _CATALOG_CACHE is not None:
        return _CATALOG_CACHE
    cache_file = Path.home() / ".cache" / "cycu_streamline_catalog.json"
    try:
        if cache_file.exists() and cache_file.stat().st_size > 1000:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if isinstance(cached, list) and len(cached) > 500:
                _CATALOG_CACHE = cached
                return cached
    except Exception:
        pass
    data = json.loads(
        fetch_url("https://api.iconify.design/collection?prefix=streamline-color", timeout=15).decode("utf-8")
    )
    icons = list(data.get("uncategorized", []))
    for grp in data.get("categories", {}).values():
        icons.extend(grp)
    # Deduplicate while keeping non-flat duotone stroke+fill icons first
    seen = set()
    ordered = []
    for ic in icons:
        if ic not in seen and not ic.endswith("-flat"):
            seen.add(ic)
            ordered.append(ic)
    _CATALOG_CACHE = ordered
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(ordered), encoding="utf-8")
    except Exception:
        pass
    return ordered


def search_streamline_slug(query: str, limit: int = 8) -> list[str]:
    tokens = [t.lower() for t in re.split(r"[^a-zA-Z0-9]+", query) if len(t) >= 2]
    expanded = list(tokens)
    for t in tokens:
        expanded.extend(GENERAL_SYNONYMS.get(t, []))

    try:
        catalog = load_streamline_catalog()
        scored: list[tuple[int, int, str]] = []
        for slug in catalog:
            sl = slug.lower()
            exact_hits = sum(1 for t in tokens if t in sl)
            syn_hits = sum(1 for t in expanded if t in sl)
            if exact_hits > 0 or syn_hits > 0:
                scored.append((exact_hits * 3 + syn_hits, -len(slug), slug))
        scored.sort(reverse=True)
        if scored:
            return [s[2] for s in scored[:limit]]
    except Exception:
        pass

    url = (
        "https://api.iconify.design/search?"
        f"query={urllib.parse.quote(query)}&prefix=streamline-color&limit={limit}"
    )
    data = json.loads(fetch_url(url, timeout=10).decode("utf-8"))
    return [ic.split(":", 1)[1] for ic in data.get("icons", []) if ":" in ic and not ic.endswith("-flat")][:limit]


def recolor_and_thin_svg(svg_text: str, role: str, stroke_width: float = 0.65) -> str:
    stroke_hex, fill_hex = PALETTE[role]
    out = re.sub(r"#4147d5", stroke_hex, svg_text, flags=re.IGNORECASE)
    out = re.sub(r"#d7e0ff", fill_hex, out, flags=re.IGNORECASE)
    if re.search(r"stroke-width\s*=", out):
        out = re.sub(r'stroke-width="[^"]+"', f'stroke-width="{stroke_width}"', out)
    for tag in ("path", "circle", "rect", "line", "polyline", "polygon", "ellipse"):
        out = re.sub(
            rf"<{tag}(?![^>]*stroke-width=)([^>]*stroke=)",
            rf'<{tag} stroke-width="{stroke_width}"\1',
            out,
        )
    return out


def _parse_viewbox(svg_text: str) -> tuple[float, float, float, float]:
    m = re.search(r'viewBox="([^"]+)"', svg_text, flags=re.IGNORECASE)
    if m:
        parts = [float(p) for p in re.split(r"[\s,]+", m.group(1).strip()) if p]
        if len(parts) == 4:
            return parts[0], parts[1], parts[2], parts[3]
    return 0.0, 0.0, 14.0, 14.0


def extract_inner_svg(svg_text: str) -> str:
    m = re.search(r"<svg[^>]*>(.*)</svg>", svg_text, flags=re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else svg_text


def compose_vignette_svg(primary_svg: str, badge_svg: str) -> str:
    """Overlay a secondary modifier glyph cleanly without heavy ring chrome."""
    vx1, vy1, vw1, vh1 = _parse_viewbox(primary_svg)
    vx2, vy2, vw2, vh2 = _parse_viewbox(badge_svg)
    p_scale = min(13.6 / max(vw1, 1.0), 13.6 / max(vh1, 1.0))
    b_scale = min(7.2 / max(vw2, 1.0), 7.2 / max(vh2, 1.0))
    p_inner = extract_inner_svg(primary_svg)
    b_inner = extract_inner_svg(badge_svg)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" viewBox="0 0 20 16">'
        f'<g transform="translate(0.6, 1.0) scale({p_scale:.4f}) translate({-vx1:.2f}, {-vy1:.2f})">{p_inner}</g>'
        '<circle cx="15.0" cy="11.2" r="4.3" fill="#FFFFFF" stroke="none"/>'
        f'<g transform="translate(11.4, 7.6) scale({b_scale:.4f}) translate({-vx2:.2f}, {-vy2:.2f})">{b_inner}</g>'
        "</svg>"
    )


def _normalize_svg_dimensions(svg_text: str) -> str:
    _, _, vw, vh = _parse_viewbox(svg_text)
    out = re.sub(r'\bwidth="[^"]*em"', f'width="{vw:g}"', svg_text, count=1, flags=re.IGNORECASE)
    out = re.sub(r'\bheight="[^"]*em"', f'height="{vh:g}"', out, count=1, flags=re.IGNORECASE)
    return out


def svg_to_png(svg_text: str, out_png: Path, target_px: int = 512) -> tuple[int, int]:
    norm_svg = _normalize_svg_dimensions(svg_text)
    doc = pymupdf.open(stream=norm_svg.encode("utf-8"), filetype="svg")
    page = doc[0]
    rect = page.rect
    scale = max(1.0, float(target_px) / max(rect.width, rect.height, 1.0))
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True)
    pix.save(str(out_png))
    w, h = pix.width, pix.height
    doc.close()
    return w, h


def clean_raster_white_bg(
    in_path: Path,
    out_png: Path,
    threshold: int = 238,
    target_px: int = 768,
) -> tuple[int, int]:
    """Flood-fill only border-connected white background to transparent PNG while keeping interior whites opaque."""
    img = Image.open(in_path).convert("RGBA")
    w, h = img.size
    max_work = 1024
    if max(w, h) > max_work:
        s = max_work / float(max(w, h))
        img = img.resize((max(1, int(round(w * s))), max(1, int(round(h * s)))), Image.Resampling.LANCZOS)
        w, h = img.size

    thresh_dist = max(12, 255 - threshold)
    # Seed ImageDraw.floodfill in C from border pixels whose RGB is near white
    arr = np.asarray(img)
    border_pts: list[tuple[int, int]] = []
    for x in range(w):
        border_pts.append((x, 0))
        border_pts.append((x, h - 1))
    for y in range(1, h - 1):
        border_pts.append((0, y))
        border_pts.append((w - 1, y))

    for bx, by in border_pts:
        r, g, b, a = img.getpixel((bx, by))
        if a > 0 and r >= threshold and g >= threshold and b >= threshold:
            ImageDraw.floodfill(img, (bx, by), (0, 0, 0, 0), thresh=thresh_dist)

    # Gentle 1-px anti-alias softening on bright pixels directly bordering transparent bg
    rgba = np.array(img, dtype=np.uint8)
    alpha = rgba[:, :, 3]
    bg_mask = alpha == 0
    adj_bg = (
        np.roll(bg_mask, 1, axis=0)
        | np.roll(bg_mask, -1, axis=0)
        | np.roll(bg_mask, 1, axis=1)
        | np.roll(bg_mask, -1, axis=1)
    )
    lum = (rgba[:, :, 0].astype(np.float32) + rgba[:, :, 1] + rgba[:, :, 2]) / 3.0
    halo = (~bg_mask) & adj_bg & (lum >= 210.0)
    if np.any(halo):
        fade = np.clip((255.0 - lum[halo]) / 45.0, 0.0, 1.0)
        rgba[halo, 3] = (rgba[halo, 3].astype(np.float32) * fade).astype(np.uint8)

    # Tight alpha bbox crop with 4% clean transparent padding
    non_empty = np.argwhere(rgba[:, :, 3] > 10)
    if len(non_empty) > 0:
        y0, x0 = non_empty.min(axis=0)
        y1, x1 = non_empty.max(axis=0) + 1
        cropped = Image.fromarray(rgba[y0:y1, x0:x1], mode="RGBA")
    else:
        cropped = Image.fromarray(rgba, mode="RGBA")

    cw, ch = cropped.size
    pad = max(8, int(round(0.04 * max(cw, ch))))
    canvas = Image.new("RGBA", (cw + 2 * pad, ch + 2 * pad), (0, 0, 0, 0))
    canvas.paste(cropped, (pad, pad))

    fw, fh = canvas.size
    if max(fw, fh) > target_px:
        s = target_px / float(max(fw, fh))
        canvas = canvas.resize((max(1, int(round(fw * s))), max(1, int(round(fh * s)))), Image.Resampling.LANCZOS)
        fw, fh = canvas.size

    canvas.save(out_png)
    return fw, fh


def full_clean_raster_cycu(in_path: Path, out_png: Path, threshold: int = 238, target_px: int = 768) -> tuple[int, int]:
    """Run border white floodfill plus Track-B enclosed cavity knockout, ink snap, and post-resize 1-px de-matting."""
    import sys

    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        from postprocess_cycu import (
            dematte_1px_bright_halo,
            flatten_pastel_gradients,
            punch_enclosed_bg_cavities,
            unify_navy_ink,
        )
    except Exception as exc:
        print(f"WARN: postprocess_cycu fallback ({exc}); running basic border floodfill")
        return clean_raster_white_bg(in_path, out_png, threshold=threshold, target_px=target_px)

    clean_raster_white_bg(in_path, out_png, threshold=threshold, target_px=max(target_px, 1024))
    rgba = np.array(Image.open(out_png).convert("RGBA"), dtype=np.uint8)
    rgba = punch_enclosed_bg_cavities(rgba, min_area=700)
    rgba = flatten_pastel_gradients(rgba)
    rgba = unify_navy_ink(rgba)

    non_empty = np.argwhere(rgba[:, :, 3] > 10)
    cropped = Image.fromarray(rgba[non_empty.min(axis=0)[0]:non_empty.max(axis=0)[0] + 1,
                                   non_empty.min(axis=0)[1]:non_empty.max(axis=0)[1] + 1]) if len(non_empty) else Image.fromarray(rgba)
    cw, ch = cropped.size
    pad = max(8, int(round(0.04 * max(cw, ch))))
    canvas = Image.new("RGBA", (cw + 2 * pad, ch + 2 * pad), (0, 0, 0, 0))
    canvas.paste(cropped, (pad, pad))
    fw, fh = canvas.size
    if max(fw, fh) > target_px:
        s = target_px / float(max(fw, fh))
        canvas = canvas.resize((max(1, int(round(fw * s))), max(1, int(round(fh * s)))), Image.Resampling.LANCZOS)
        fw, fh = canvas.size

    final_rgba = dematte_1px_bright_halo(unify_navy_ink(np.array(canvas, dtype=np.uint8)))
    Image.fromarray(final_rgba).save(out_png)
    return fw, fh


def fetch_bioicons(out_dir: Path, keywords: list[str]) -> list[dict]:
    if not keywords:
        return []
    bio_dir = out_dir / "bioicons"
    bio_svg_dir = bio_dir / "svg"
    bio_png_dir = bio_dir / "png"
    bio_svg_dir.mkdir(parents=True, exist_ok=True)
    bio_png_dir.mkdir(parents=True, exist_ok=True)

    idx_url = "https://raw.githubusercontent.com/duerrsimon/bioicons/main/static/icons/icons.json"
    items = json.loads(fetch_url(idx_url, timeout=15).decode("utf-8"))
    picked = []
    seen = set()
    for kw in keywords:
        kl = kw.lower()
        for it in items:
            name = str(it.get("name", ""))
            cat = str(it.get("category", ""))
            lic = str(it.get("license", ""))
            author = str(it.get("author", ""))
            if kl in name.lower() and name not in seen and "cc" in lic.lower():
                url = (
                    f"https://raw.githubusercontent.com/duerrsimon/bioicons/main/static/icons/{lic}/{cat}/{author}/{name}.svg"
                ).replace(" ", "%20")
                try:
                    raw = fetch_url(url, timeout=10).decode("utf-8")
                    if "<svg" in raw:
                        safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
                        sp = bio_svg_dir / f"{safe}.svg"
                        pp = bio_png_dir / f"{safe}.png"
                        sp.write_text(raw, encoding="utf-8")
                        w, h = svg_to_png(raw, pp, target_px=512)
                        picked.append(
                            {
                                "name": name,
                                "keyword": kw,
                                "license": lic,
                                "author": author,
                                "svg": str(sp),
                                "png": str(pp),
                                "size": f"{w}x{h}",
                            }
                        )
                        seen.add(name)
                        break
                except Exception:
                    continue
    return picked


def fetch_multicolor_svg(prefix: str, slug: str) -> str:
    """Fetch a raw multi-color vector icon without collapsing to 2-tone monochrome."""
    cache_file = Path.home() / ".cache" / "iconify_raw" / f"{prefix}.json"
    data = None
    if cache_file.is_file():
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            data = None
    if data is None:
        try:
            gh_url = f"https://raw.githubusercontent.com/iconify/icon-sets/master/json/{prefix}.json"
            raw_json = fetch_url(gh_url, timeout=15).decode("utf-8")
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(raw_json, encoding="utf-8")
            data = json.loads(raw_json)
        except Exception:
            data = None
    if data is not None and slug in data.get("icons", {}):
        ic = data["icons"][slug]
        w = ic.get("width", data.get("width", 24))
        h = ic.get("height", data.get("height", 24))
        left = ic.get("left", data.get("left", 0))
        top = ic.get("top", data.get("top", 0))
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {top} {w} {h}" width="{w}" height="{h}">{ic["body"]}</svg>'
    url = f"https://api.iconify.design/{prefix}/{slug}.svg"
    raw = fetch_url(url, timeout=12).decode("utf-8")
    if "<svg" not in raw:
        raise ValueError(f"Invalid multicolor SVG returned for {prefix}:{slug}")
    return raw


def fetch_svgl_logo(query: str) -> tuple[str, str]:
    """Query api.svgl.app for a clean tech/brand SVG logo (prefers light theme route)."""
    api_url = f"https://api.svgl.app/?search={urllib.parse.quote(query)}"
    items = json.loads(fetch_url(api_url, timeout=12).decode("utf-8"))
    if not items:
        raise ValueError(f"No svgl.app match for '{query}'")
    chosen = items[0]
    route = chosen.get("route")
    if isinstance(route, dict):
        svg_url = route.get("light") or next(iter(route.values()))
    else:
        svg_url = str(route)
    raw = fetch_url(svg_url, timeout=12).decode("utf-8")
    if "<svg" not in raw:
        raise ValueError(f"Invalid SVG from svgl.app for '{query}': {svg_url}")
    return str(chosen.get("title", query)), raw


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Search, fetch (2-tone CYCU, multi-color vector, or svgl logo), compose, and rasterize SVGs."
    )
    parser.add_argument("--out-dir", type=Path, help="Output icon directory (svg/, png/, manifest.json)")
    parser.add_argument("--search", nargs="+", default=[], help="Search streamline-color slugs by keyword(s)")
    parser.add_argument("--preset", choices=["core", "none"], default="none", help="Optional domain-neutral structural preset")
    parser.add_argument("--spec", nargs="*", default=[], help="Fetch 2-tone CYCU glyphs in key:slug:role format (role in navy|coral|teal|slate)")
    parser.add_argument("--multicolor", nargs="*", default=[], help="Fetch full multi-color icons in prefix:slug or out_key:prefix:slug format (preserves original vivid colors)")
    parser.add_argument("--svgl", nargs="*", default=[], help="Fetch brand/tech SVG logos via api.svgl.app in query or out_key:query format")
    parser.add_argument("--compose", nargs="*", default=[], help="Build 2-glyph vignettes in out_key:primary_key:badge_key format")
    parser.add_argument("--render-svg", nargs="*", default=[], help="Custom agent-authored .svg files or folders to rasterize")
    parser.add_argument("--clean-raster", nargs="*", default=[], help="Clean Nano Banana / generated raster PNGs (border white -> alpha)")
    parser.add_argument("--bioicons", nargs="*", default=[], help="Search Bioicons library by exact keywords")
    parser.add_argument("--stroke-width", type=float, default=0.65)
    parser.add_argument("--px", type=int, default=512)
    args = parser.parse_args()

    if args.search and not args.out_dir and not (args.spec or args.multicolor or args.svgl or args.compose or args.render_svg or args.clean_raster or args.bioicons or args.preset == "core"):
        found = {q: search_streamline_slug(q) for q in args.search}
        print(json.dumps(found, ensure_ascii=False, indent=2))
        return

    if not args.out_dir:
        parser.error("--out-dir is required when fetching, composing, or rasterizing icons")

    svg_dir = args.out_dir / "svg"
    png_dir = args.out_dir / "png"
    svg_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = args.out_dir / "manifest.json"
    existing = {}
    if manifest_path.exists():
        try:
            existing_json = json.loads(manifest_path.read_text(encoding="utf-8"))
            existing = {it["key"]: it for it in existing_json.get("icons", []) if "key" in it}
        except Exception:
            existing = {}

    if args.search:
        found = {q: search_streamline_slug(q) for q in args.search}
        print(json.dumps({"search_results": found}, ensure_ascii=False, indent=2))

    specs: list[tuple[str, str, str]] = []
    if args.preset == "core":
        specs.extend(CORE_PRESET)
    for item in args.spec:
        parts = item.split(":")
        if len(parts) != 3 or parts[2] not in PALETTE:
            raise ValueError(f"Invalid --spec '{item}'. Expected key:slug:role where role in {list(PALETTE)}")
        specs.append((parts[0], parts[1], parts[2]))

    svg_cache: dict[str, str] = {}
    for p in svg_dir.glob("*.svg"):
        svg_cache[p.stem] = p.read_text(encoding="utf-8")

    for key, slug, role in specs:
        used_slug = slug
        try:
            raw = fetch_svg(slug)
        except Exception:
            candidates = search_streamline_slug(slug.replace("-", " "))
            raw = None
            for cand in candidates:
                try:
                    raw = fetch_svg(cand)
                    used_slug = cand
                    break
                except Exception:
                    continue
            if raw is None:
                raise RuntimeError(f"Could not fetch slug or fallback for '{slug}'")

        clean_svg = recolor_and_thin_svg(raw, role, stroke_width=args.stroke_width)
        svg_cache[key] = clean_svg
        sp = svg_dir / f"{key}.svg"
        pp = png_dir / f"{key}.png"
        sp.write_text(clean_svg, encoding="utf-8")
        w, h = svg_to_png(clean_svg, pp, target_px=args.px)
        existing[key] = {
            "key": key,
            "kind": "streamline",
            "slug": used_slug,
            "role": role,
            "svg": str(sp),
            "png": str(pp),
            "size": f"{w}x{h}",
        }

    # Fetch multi-color icons preserving full palette (streamline-kameleon-color, noto, fluent-emoji-flat, etc.)
    for item in args.multicolor:
        parts = item.split(":")
        if len(parts) == 2:
            prefix, slug = parts
            key = re.sub(r"[^A-Za-z0-9._-]", "_", slug)
        elif len(parts) == 3:
            key, prefix, slug = parts
        else:
            raise ValueError(f"Invalid --multicolor '{item}'. Expected prefix:slug or out_key:prefix:slug")
        raw_mc = fetch_multicolor_svg(prefix, slug)
        svg_cache[key] = raw_mc
        sp = svg_dir / f"{key}.svg"
        pp = png_dir / f"{key}.png"
        sp.write_text(raw_mc, encoding="utf-8")
        w, h = svg_to_png(raw_mc, pp, target_px=args.px)
        existing[key] = {
            "key": key,
            "kind": "multicolor",
            "prefix": prefix,
            "slug": slug,
            "svg": str(sp),
            "png": str(pp),
            "size": f"{w}x{h}",
        }

    # Fetch tech/brand SVG logos via api.svgl.app
    for item in args.svgl:
        if ":" in item:
            key, query = item.split(":", 1)
        else:
            query = item
            key = re.sub(r"[^A-Za-z0-9._-]+", "_", query.lower()).strip("_") or "brand_logo"
        title_hit, raw_svgl = fetch_svgl_logo(query)
        svg_cache[key] = raw_svgl
        sp = svg_dir / f"{key}.svg"
        pp = png_dir / f"{key}.png"
        sp.write_text(raw_svgl, encoding="utf-8")
        w, h = svg_to_png(raw_svgl, pp, target_px=args.px)
        existing[key] = {
            "key": key,
            "kind": "svgl",
            "title": title_hit,
            "svg": str(sp),
            "png": str(pp),
            "size": f"{w}x{h}",
        }

    # Rasterize custom agent-authored thin-stroke SVGs for any domain
    custom_paths: list[Path] = []
    for raw_p in args.render_svg:
        p = Path(raw_p)
        if p.is_dir():
            custom_paths.extend(sorted(p.glob("*.svg")))
        elif p.is_file() and p.suffix.lower() == ".svg":
            custom_paths.append(p)
        else:
            raise FileNotFoundError(f"--render-svg path not found or not .svg: {raw_p}")

    for sp_in in custom_paths:
        key = sp_in.stem
        svg_txt = sp_in.read_text(encoding="utf-8")
        svg_cache[key] = svg_txt
        sp_out = svg_dir / f"{key}.svg"
        if sp_in.resolve() != sp_out.resolve():
            shutil.copy2(sp_in, sp_out)
        pp = png_dir / f"{key}.png"
        w, h = svg_to_png(svg_txt, pp, target_px=args.px)
        existing[key] = {
            "key": key,
            "kind": "custom_svg",
            "svg": str(sp_out),
            "png": str(pp),
            "size": f"{w}x{h}",
        }

    # Compose 2-glyph CYCU vignettes dynamically
    for item in args.compose:
        parts = item.split(":")
        if len(parts) != 3:
            raise ValueError(f"Invalid --compose '{item}'. Expected out_key:primary_key:badge_key")
        out_key, p_key, b_key = parts
        if p_key not in svg_cache or b_key not in svg_cache:
            raise KeyError(f"Cannot compose '{out_key}': missing '{p_key}' or '{b_key}' in {svg_dir}")
        c_svg = compose_vignette_svg(svg_cache[p_key], svg_cache[b_key])
        svg_cache[out_key] = c_svg
        sp = svg_dir / f"{out_key}.svg"
        pp = png_dir / f"{out_key}.png"
        sp.write_text(c_svg, encoding="utf-8")
        w, h = svg_to_png(c_svg, pp, target_px=args.px)
        existing[out_key] = {
            "key": out_key,
            "kind": "composite",
            "parts": [p_key, b_key],
            "svg": str(sp),
            "png": str(pp),
            "size": f"{w}x{h}",
        }

    # Knock out outer white background on generated Level-D rasters while keeping interior white opaque
    raster_paths: list[Path] = []
    for raw_r in args.clean_raster:
        rp = Path(raw_r)
        if rp.is_dir():
            raster_paths.extend(sorted([f for f in rp.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]))
        elif rp.is_file():
            raster_paths.append(rp)
        else:
            raise FileNotFoundError(f"--clean-raster path not found: {raw_r}")

    for rp_in in raster_paths:
        key = rp_in.stem
        pp_out = png_dir / f"{key}.png"
        rw, rh = full_clean_raster_cycu(rp_in, pp_out, target_px=max(args.px, 768))
        existing[key] = {
            "key": key,
            "kind": "clean_raster",
            "source": str(rp_in),
            "png": str(pp_out),
            "size": f"{rw}x{rh}",
        }

    bio_items = fetch_bioicons(args.out_dir, args.bioicons) if args.bioicons else []
    manifest_payload = {"icons": list(existing.values()), "bioicons": bio_items}
    manifest_path.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ready: {len(existing)} CYCU icons total, {len(bio_items)} Bioicons fetched.")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Deterministic layout, 4x supersampled text fitting, visible bbox, and overlap resolution."""

from __future__ import annotations

import math
import os
import re
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageFont

_FONT_CACHE: dict[tuple[str, bool, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}

_KNOWN_WINDOWS_FONTS: dict[tuple[str, bool], tuple[str, ...]] = {
    ("calibri", False): ("calibri.ttf", "arial.ttf", "segoeui.ttf"),
    ("calibri", True): ("calibrib.ttf", "calibri.ttf", "arialbd.ttf", "segoeuib.ttf"),
    ("arial", False): ("arial.ttf", "calibri.ttf"),
    ("arial", True): ("arialbd.ttf", "arial.ttf", "calibrib.ttf"),
    ("segoe ui", False): ("segoeui.ttf", "calibri.ttf"),
    ("segoe ui", True): ("segoeuib.ttf", "segoeui.ttf", "calibrib.ttf"),
    ("times new roman", False): ("times.ttf", "georgia.ttf"),
    ("times new roman", True): ("timesbd.ttf", "times.ttf", "georgiab.ttf"),
    ("georgia", False): ("georgia.ttf", "times.ttf"),
    ("georgia", True): ("georgiab.ttf", "georgia.ttf", "timesbd.ttf"),
    ("consolas", False): ("consola.ttf", "cour.ttf"),
    ("consolas", True): ("consolab.ttf", "consola.ttf", "courbd.ttf"),
}


def _find_font_file(font_name: str, bold: bool = False) -> Path | None:
    key = (font_name.strip().lower(), bool(bold))
    search_dirs = [
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
        Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        / "Microsoft"
        / "Windows"
        / "Fonts",
    ]
    candidates = list(_KNOWN_WINDOWS_FONTS.get(key, ()))
    slug = re.sub(r"[^a-z0-9]", "", key[0])
    if slug:
        if bold:
            candidates.extend([f"{slug}b.ttf", f"{slug}bd.ttf", f"{slug}-bold.ttf", f"{slug}.ttf"])
        else:
            candidates.extend([f"{slug}.ttf", f"{slug}-regular.ttf"])
    candidates.extend(["calibri.ttf", "arial.ttf", "DejaVuSans.ttf"])

    for d in search_dirs:
        if not d.is_dir():
            continue
        for fname in candidates:
            p = d / fname
            if p.is_file():
                return p
        if slug:
            for p in d.iterdir():
                if p.suffix.lower() in {".ttf", ".otf"} and slug in re.sub(r"[^a-z0-9]", "", p.stem.lower()):
                    if bold and ("b" in p.stem.lower() or "bold" in p.stem.lower()):
                        return p
                    if not bold:
                        return p
    return None


def _load_font(
    font_name: str = "Calibri",
    font_pt: float = 12.0,
    bold: bool = False,
    supersample: int = 4,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    px_size = max(4, int(round(font_pt * supersample)))
    cache_key = (font_name.strip().lower(), bool(bold), px_size)
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]

    fpath = _find_font_file(font_name, bold=bold)
    if fpath is not None:
        try:
            font = ImageFont.truetype(str(fpath), size=px_size)
            _FONT_CACHE[cache_key] = font
            return font
        except Exception:
            pass

    font = ImageFont.load_default()
    _FONT_CACHE[cache_key] = font
    return font


def _text_width_pt(
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    supersample: int,
    slack: float,
    font_pt: float,
) -> float:
    if not text:
        return 0.0
    if hasattr(font, "getlength"):
        try:
            return (float(font.getlength(text)) / float(supersample)) * slack
        except Exception:
            pass
    try:
        bbox = font.getbbox(text)
        return (float(bbox[2] - bbox[0]) / float(supersample)) * slack
    except Exception:
        return len(text) * 0.55 * font_pt * slack


def _wrap_token_parts(
    token: str,
    usable_w_pt: float,
    measure_fn,
) -> tuple[list[str], bool]:
    """Split an oversized token at delimiters if possible; return (pieces, overflowed_midword)."""
    if measure_fn(token) <= usable_w_pt:
        return [token], False

    pieces = re.findall(r"[^-/]+[-/]?", token)
    if len(pieces) > 1:
        wrapped: list[str] = []
        cur = ""
        for piece in pieces:
            cand = cur + piece
            if cur and measure_fn(cand) > usable_w_pt:
                wrapped.append(cur)
                if measure_fn(piece) > usable_w_pt:
                    return [token], True
                cur = piece
            elif not cur and measure_fn(piece) > usable_w_pt:
                return [token], True
            else:
                cur = cand
        if cur:
            wrapped.append(cur)
        return wrapped, False

    return [token], True


def _measure_text_block(
    text: str,
    w_in: float,
    font_pt: float,
    font_name: str = "Calibri",
    bold: bool = False,
    line_height: float = 1.18,
    slack: float = 1.18,
    pad_x_pt: float = 4.0,
    pad_y_pt: float = 2.0,
    space_after_pt: float = 0.0,
    supersample: int = 4,
) -> dict[str, Any]:
    font = _load_font(font_name=font_name, font_pt=font_pt, bold=bold, supersample=supersample)
    usable_w_pt = max(6.0, float(w_in) * 72.0 - pad_x_pt)

    def _mw(s: str) -> float:
        return _text_width_pt(s, font, supersample=supersample, slack=slack, font_pt=font_pt)

    raw_text = str(text or "")
    paragraphs = raw_text.split("\n") if raw_text else [""]
    lines: list[str] = []
    word_overflow = False

    for para in paragraphs:
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = ""
        for word in words:
            if not cur:
                w_word = _mw(word)
                if w_word <= usable_w_pt:
                    cur = word
                else:
                    parts, mid_ov = _wrap_token_parts(word, usable_w_pt, _mw)
                    if mid_ov:
                        word_overflow = True
                        n_chunks = max(2, int(math.ceil(w_word / usable_w_pt)))
                        lines.extend([word] + [""] * (n_chunks - 1))
                        cur = ""
                    else:
                        lines.extend(parts[:-1])
                        cur = parts[-1]
            else:
                cand = f"{cur} {word}"
                if _mw(cand) <= usable_w_pt:
                    cur = cand
                else:
                    lines.append(cur)
                    w_word = _mw(word)
                    if w_word <= usable_w_pt:
                        cur = word
                    else:
                        parts, mid_ov = _wrap_token_parts(word, usable_w_pt, _mw)
                        if mid_ov:
                            word_overflow = True
                            n_chunks = max(2, int(math.ceil(w_word / usable_w_pt)))
                            lines.extend([word] + [""] * (n_chunks - 1))
                            cur = ""
                        else:
                            lines.extend(parts[:-1])
                            cur = parts[-1]
        if cur:
            lines.append(cur)

    n_lines = max(1, len(lines))
    max_line_w_pt = max((_mw(ln) for ln in lines if ln), default=0.0)
    text_h_pt = n_lines * float(font_pt) * float(line_height) + max(0, len(paragraphs) - 1) * float(space_after_pt)
    needed_h_pt = text_h_pt + float(pad_y_pt)
    return {
        "lines": n_lines,
        "line_texts": lines,
        "max_line_w_in": round(max_line_w_pt / 72.0, 4),
        "usable_w_in": round(usable_w_pt / 72.0, 4),
        "text_h_pt": text_h_pt,
        "needed_h_pt": needed_h_pt,
        "needed_h_in": round(needed_h_pt / 72.0, 4),
        "word_overflow": word_overflow,
    }


def measure_text_box_height(
    text: str,
    w_in: float,
    font_pt: float,
    font_name: str = "Calibri",
    bold: bool = False,
    line_height: float = 1.18,
    slack: float = 1.06,
    pad_y_in: float = 0.04,
) -> float:
    """Measure exact wrapped textbox height (in inches) for tight container hugging."""
    m = _measure_text_block(
        text=text,
        w_in=w_in,
        font_pt=font_pt,
        font_name=font_name,
        bold=bold,
        line_height=line_height,
        slack=slack,
        pad_x_pt=4.0,
        pad_y_pt=0.0,
    )
    return round(m["text_h_pt"] / 72.0 + float(pad_y_in), 4)


def fit_text_group(
    items: Sequence[dict[str, Any]],
    font_name: str = "Calibri",
    min_pt: float = 12.0,
    max_pt: float = 15.0,
    slack: float = 1.18,
    step_pt: float = 0.25,
) -> dict[str, Any]:
    """Find the largest shared font size in [min_pt, max_pt] where every item fits (w_in, h_in)."""
    if not items:
        return {"font_pt": float(max_pt), "fits": True, "per_item": {}, "overflows": []}

    lo = float(min_pt)
    hi = float(max_pt)
    step = max(0.05, float(step_pt))
    n_steps = max(0, int(round((hi - lo) / step)))
    candidates = [round(hi - i * step, 4) for i in range(n_steps + 1)]
    if not candidates or candidates[-1] > lo + 1e-6:
        candidates.append(round(lo, 4))

    def _eval_at(pt: float) -> tuple[bool, dict[str, dict[str, Any]], list[dict[str, Any]]]:
        per_item: dict[str, dict[str, Any]] = {}
        overflows: list[dict[str, Any]] = []
        all_ok = True
        for idx, item in enumerate(items):
            item_id = str(item.get("id", f"item_{idx}"))
            text = str(item.get("text", ""))
            w_in = float(item["w_in"])
            h_in = float(item["h_in"])
            bold = bool(item.get("bold", False))
            line_height = float(item.get("line_height", 1.18))
            pad_x_pt = float(item.get("pad_x_in", 4.0 / 72.0)) * 72.0
            pad_y_pt = float(item.get("pad_y_in", 2.0 / 72.0)) * 72.0
            space_after_pt = float(item.get("space_after_pt", 0.0))

            m = _measure_text_block(
                text=text,
                w_in=w_in,
                font_pt=pt,
                font_name=font_name,
                bold=bold,
                line_height=line_height,
                slack=slack,
                pad_x_pt=pad_x_pt,
                pad_y_pt=pad_y_pt,
                space_after_pt=space_after_pt,
            )
            avail_h_pt = h_in * 72.0
            fits_item = (not m["word_overflow"]) and (m["needed_h_pt"] <= avail_h_pt + 1e-4)
            entry = {
                "fits": fits_item,
                "lines": m["lines"],
                "line_texts": m["line_texts"],
                "max_line_w_in": m["max_line_w_in"],
                "avail_w_in": round(w_in, 4),
                "needed_h_in": m["needed_h_in"],
                "avail_h_in": round(h_in, 4),
                "word_overflow": m["word_overflow"],
            }
            per_item[item_id] = entry
            if not fits_item:
                all_ok = False
                overflows.append({"id": item_id, **entry})
        return all_ok, per_item, overflows

    best_eval: tuple[bool, dict[str, dict[str, Any]], list[dict[str, Any]]] | None = None
    best_pt = lo
    for pt in candidates:
        ok, per_item, overflows = _eval_at(pt)
        best_pt = pt
        best_eval = (ok, per_item, overflows)
        if ok:
            return {
                "font_pt": float(pt),
                "fits": True,
                "per_item": per_item,
                "overflows": [],
            }

    assert best_eval is not None
    return {
        "font_pt": float(best_pt),
        "fits": False,
        "per_item": best_eval[1],
        "overflows": best_eval[2],
    }


def measure_visible_bbox(png_path: str | Path) -> dict[str, Any]:
    """Measure normalized visible foreground bbox of a PNG (alpha > 16 for RGBA, RGB < 248 for RGB)."""
    p = Path(png_path)
    with Image.open(p) as raw:
        has_alpha = raw.mode in ("RGBA", "LA") or ("transparency" in raw.info)
        if has_alpha:
            arr = np.asarray(raw.convert("RGBA"), dtype=np.uint8)
            h, w = arr.shape[:2]
            mask = arr[:, :, 3] > 16
        else:
            arr = np.asarray(raw.convert("RGB"), dtype=np.uint8)
            h, w = arr.shape[:2]
            mask = np.any(arr < 248, axis=2)

    pts = np.argwhere(mask)
    if len(pts) == 0:
        return {
            "norm": (0.0, 0.0, 1.0, 1.0),
            "px_size": (int(w), int(h)),
            "px_bbox": (0, 0, int(w), int(h)),
            "ink_fraction": 0.0,
        }

    y0, x0 = pts.min(axis=0)
    y1, x1 = pts.max(axis=0) + 1
    return {
        "norm": (
            round(float(x0) / float(w), 6),
            round(float(y0) / float(h), 6),
            round(float(x1) / float(w), 6),
            round(float(y1) / float(h), 6),
        ),
        "px_size": (int(w), int(h)),
        "px_bbox": (int(x0), int(y0), int(x1), int(y1)),
        "ink_fraction": round(float(mask.mean()), 6),
    }


def _clamp_box_to_bounds(box: dict[str, Any], bounds: tuple[float, float, float, float]) -> None:
    bx0, by0, bx1, by1 = bounds
    w = float(box["w_in"])
    h = float(box["h_in"])
    max_x = max(bx0, bx1 - w)
    max_y = max(by0, by1 - h)
    box["x_in"] = min(max(float(box["x_in"]), bx0), max_x)
    box["y_in"] = min(max(float(box["y_in"]), by0), max_y)


def _overlap_amounts(
    a: dict[str, Any],
    b: dict[str, Any],
    margin_in: float,
) -> tuple[float, float]:
    ax0, ay0 = float(a["x_in"]), float(a["y_in"])
    ax1, ay1 = ax0 + float(a["w_in"]), ay0 + float(a["h_in"])
    bx0, by0 = float(b["x_in"]), float(b["y_in"])
    bx1, by1 = bx0 + float(b["w_in"]), by0 + float(b["h_in"])
    ox = min(ax1, bx1) + margin_in - max(ax0, bx0)
    oy = min(ay1, by1) + margin_in - max(ay0, by0)
    return ox, oy


def tidy_labels(
    fixed_boxes: Sequence[dict[str, Any]],
    label_boxes: Sequence[dict[str, Any]],
    canvas_bounds: tuple[float, float, float, float] = (0.35, 1.00, 12.98, 6.90),
    margin_in: float = 0.06,
    max_iter: int = 80,
) -> list[dict[str, Any]]:
    """Iterative minimum-displacement overlap solver keeping fixed_boxes stationary."""
    fixed = [{**fb, "x_in": float(fb["x_in"]), "y_in": float(fb["y_in"]), "w_in": float(fb["w_in"]), "h_in": float(fb["h_in"])} for fb in fixed_boxes]
    labels = [{**lb, "x_in": float(lb["x_in"]), "y_in": float(lb["y_in"]), "w_in": float(lb["w_in"]), "h_in": float(lb["h_in"])} for lb in label_boxes]

    for lb in labels:
        _clamp_box_to_bounds(lb, canvas_bounds)

    cx0, cy0, cx1, cy1 = canvas_bounds

    for _ in range(max_iter):
        max_move = 0.0

        # 1. Resolve label vs stationary fixed_boxes (label absorbs 100% of nudge)
        for i, lb in enumerate(labels):
            for fb in fixed:
                ox, oy = _overlap_amounts(lb, fb, margin_in)
                if ox <= 1e-5 or oy <= 1e-5:
                    continue

                lcx = lb["x_in"] + lb["w_in"] * 0.5
                lcy = lb["y_in"] + lb["h_in"] * 0.5
                fcx = fb["x_in"] + fb["w_in"] * 0.5
                fcy = fb["y_in"] + fb["h_in"] * 0.5

                # Candidate moves ordered by axis of minimum overlap
                x_dir = 1.0 if (lcx > fcx or (abs(lcx - fcx) < 1e-6 and i % 2 == 0)) else -1.0
                y_dir = 1.0 if (lcy > fcy or (abs(lcy - fcy) < 1e-6 and i % 2 == 0)) else -1.0
                x_cand = ("x", x_dir * ox)
                y_cand = ("y", y_dir * oy)
                candidates = [x_cand, y_cand] if ox <= oy else [y_cand, x_cand]
                # Also allow opposite direction on primary axis if wall-blocked
                candidates.append((candidates[0][0], -candidates[0][1]))
                candidates.append((candidates[1][0], -candidates[1][1]))

                applied = False
                for axis, delta in candidates:
                    if axis == "x":
                        new_x = lb["x_in"] + delta
                        if cx0 - 1e-6 <= new_x <= cx1 - lb["w_in"] + 1e-6:
                            lb["x_in"] = min(max(new_x, cx0), cx1 - lb["w_in"])
                            max_move = max(max_move, abs(delta))
                            applied = True
                            break
                    else:
                        new_y = lb["y_in"] + delta
                        if cy0 - 1e-6 <= new_y <= cy1 - lb["h_in"] + 1e-6:
                            lb["y_in"] = min(max(new_y, cy0), cy1 - lb["h_in"])
                            max_move = max(max_move, abs(delta))
                            applied = True
                            break

                if not applied:
                    axis, delta = candidates[0]
                    if axis == "x":
                        old = lb["x_in"]
                        lb["x_in"] += delta
                        _clamp_box_to_bounds(lb, canvas_bounds)
                        max_move = max(max_move, abs(lb["x_in"] - old))
                    else:
                        old = lb["y_in"]
                        lb["y_in"] += delta
                        _clamp_box_to_bounds(lb, canvas_bounds)
                        max_move = max(max_move, abs(lb["y_in"] - old))

        # 2. Resolve label vs label (50/50 split along minimum overlap axis)
        n = len(labels)
        for i in range(n):
            for j in range(i + 1, n):
                a = labels[i]
                b = labels[j]
                ox, oy = _overlap_amounts(a, b, margin_in)
                if ox <= 1e-5 or oy <= 1e-5:
                    continue

                if ox <= oy:
                    acx = a["x_in"] + a["w_in"] * 0.5
                    bcx = b["x_in"] + b["w_in"] * 0.5
                    sign = 1.0 if acx <= bcx else -1.0
                    half = 0.5 * ox
                    a["x_in"] -= sign * half
                    b["x_in"] += sign * half
                    max_move = max(max_move, half)
                else:
                    acy = a["y_in"] + a["h_in"] * 0.5
                    bcy = b["y_in"] + b["h_in"] * 0.5
                    sign = 1.0 if acy <= bcy else -1.0
                    half = 0.5 * oy
                    a["y_in"] -= sign * half
                    b["y_in"] += sign * half
                    max_move = max(max_move, half)

                _clamp_box_to_bounds(a, canvas_bounds)
                _clamp_box_to_bounds(b, canvas_bounds)

        if max_move < 1e-4:
            break

    for lb in labels:
        lb["x_in"] = round(lb["x_in"], 4)
        lb["y_in"] = round(lb["y_in"], 4)
        lb["w_in"] = round(lb["w_in"], 4)
        lb["h_in"] = round(lb["h_in"], 4)
    return labels

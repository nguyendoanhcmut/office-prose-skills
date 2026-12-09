#!/usr/bin/env python3
"""Domain-agnostic CYCU post-processor wrapping fetch_cycu_icons.clean_raster_white_bg.

Solves 4 deterministic failure modes of AI-generated editorial illustrations without fattening thin lines:
1. Border-only floodfill leaving trapped pure-white background inside closed pipe/frame loops.
2. Bright white-matte AA fringe directly bordering alpha=0 -> 1-px clean color un-premultiplication.
3. Subtle outline hue drift (#15263A / #485058 / #415462) -> unified CYCU #1B365D navy.
4. Residual gentle airbrush shading in smooth fills -> flat canonical CYCU pastels (leaving fine dot textures intact).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
CYCU_NAVY = (27, 54, 93)
CANONICAL_PASTELS = {
    "mint_teal": np.array([212.0, 239.0, 234.0]),  # #D4EFEA
    "ice_blue": np.array([220.0, 233.0, 247.0]),   # #DCE9F7
    "glass_ice": np.array([235.0, 243.0, 251.0]),  # #EBF3FB
    "soft_coral": np.array([250.0, 219.0, 216.0]), # #FADBD8
    "cool_slate": np.array([226.0, 232.0, 240.0]), # #E2E8F0
}


def punch_enclosed_bg_cavities(rgba: np.ndarray, min_area: int = 700) -> np.ndarray:
    """Knock out enclosed pure-white (#FFFFFF) background loops without touching tinted glass or small bubbles."""
    out = rgba.copy()
    rgb = out[:, :, :3].astype(np.int16)
    alpha = out[:, :, 3]
    min_c = rgb.min(axis=2)
    max_c = rgb.max(axis=2)
    chroma = max_c - min_c

    pure_white = (alpha > 200) & (min_c >= 244) & (chroma <= 8)
    lbl, n = ndimage.label(pure_white)
    if n == 0:
        return out

    border_ids = set(lbl[0, :]) | set(lbl[-1, :]) | set(lbl[:, 0]) | set(lbl[:, -1])
    border_ids.discard(0)

    punched = np.zeros(alpha.shape, dtype=bool)
    sizes = ndimage.sum(pure_white, lbl, range(1, n + 1))
    for cid in range(1, n + 1):
        if cid in border_ids or sizes[cid - 1] < min_area:
            continue
        mask = lbl == cid
        if float(np.median(min_c[mask])) >= 248.0:
            punched |= mask

    if np.any(punched):
        out[punched, 3] = 0
    return out


def unify_navy_ink(rgba: np.ndarray, target_rgb: tuple[int, int, int] = CYCU_NAVY) -> np.ndarray:
    """Shift dark neutral/navy ink strokes smoothly to exact CYCU #1B365D while preserving AA."""
    out = rgba.copy()
    rgb = out[:, :, :3].astype(np.float32)
    alpha = out[:, :, 3]
    lum = rgb.mean(axis=2)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

    ink_mask = (alpha > 20) & (lum < 115.0) & (r <= g + 14.0) & (b >= r - 10.0)
    if not np.any(ink_mask):
        return out

    w = np.clip((115.0 - lum[ink_mask]) / 45.0, 0.0, 1.0)
    target = np.array(target_rgb, dtype=np.float32)
    scale = np.clip(lum[ink_mask] / 58.0, 0.94, 1.40)[:, None]
    desired = np.clip(target[None, :] * scale, 0.0, 255.0)

    core = lum[ink_mask] <= 75.0
    desired[core] = target[None, :]

    blended = rgb[ink_mask] * (1.0 - w[:, None]) + desired * w[:, None]
    out[ink_mask, :3] = np.clip(np.round(blended), 0, 255).astype(np.uint8)
    return out


def _harmonize_pastel_color(med_rgb: np.ndarray) -> np.ndarray:
    """Gently harmonize near-CYCU pastel medians toward canonical CYCU palette without altering earth grays."""
    r, g, b = float(med_rgb[0]), float(med_rgb[1]), float(med_rgb[2])
    # Warm earth/compost gray: preserve muted warm stone gray
    if abs(r - g) < 12.0 and r > b + 3.0 and (max(r, g, b) - min(r, g, b)) < 25.0:
        return med_rgb

    # Coral accents: soften dusty/dark coral slightly toward #FADBD8
    if r - g >= 14.0 and r >= 175.0:
        return 0.45 * med_rgb + 0.55 * CANONICAL_PASTELS["soft_coral"]

    # Mint / teal fills: harmonize toward #D4EFEA
    if g - r >= 12.0 and g >= b - 6.0 and g >= 175.0:
        t = CANONICAL_PASTELS["mint_teal"]
        if np.linalg.norm(med_rgb - t) <= 65.0:
            return 0.35 * med_rgb + 0.65 * t

    # Lighten overly heavy slate plate/skirt slightly (#BCC8D8 -> airy #D2DFEE)
    if b > r + 8.0 and 160.0 <= r <= 200.0 and 175.0 <= g <= 212.0:
        return 0.50 * med_rgb + 0.50 * CANONICAL_PASTELS["ice_blue"]

    best_name, best_dist, best_target = None, 999.0, med_rgb
    for name in ("ice_blue", "glass_ice", "cool_slate"):
        t = CANONICAL_PASTELS[name]
        d = float(np.linalg.norm(med_rgb - t))
        if d < best_dist:
            best_name, best_dist, best_target = name, d, t
    if best_name is not None and best_dist <= 32.0:
        return 0.45 * med_rgb + 0.55 * best_target
    return med_rgb


def flatten_pastel_gradients(rgba: np.ndarray) -> np.ndarray:
    """Flatten gentle airbrush gradients inside smooth bounded regions without corrupting thin strokes."""
    out = rgba.copy()
    rgb = out[:, :, :3]
    alpha = out[:, :, 3]
    lum = rgb.mean(axis=2)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    grad_mag = np.hypot(gx, gy) / 4.0

    fill_cand = (alpha >= 245) & (lum >= 140.0) & (grad_mag < 12.0)
    lbl, n = ndimage.label(fill_cand)
    if n == 0:
        return out

    sizes = ndimage.sum(fill_cand, lbl, range(1, n + 1))
    for cid in range(1, n + 1):
        if sizes[cid - 1] < 35:
            continue
        mask = lbl == cid
        pix = rgb[mask]
        std_max = float(pix.std(axis=0).max())
        if std_max <= 20.0:
            med = np.median(pix, axis=0).astype(np.float32)
            harm = _harmonize_pastel_color(med)
            out[mask, :3] = np.clip(np.round(harm), 0, 255).astype(np.uint8)
    return out


def dematte_1px_bright_halo(rgba: np.ndarray, target_rgb: tuple[int, int, int] = CYCU_NAVY) -> np.ndarray:
    """Clean bright white-matte fringe pixels & trace alpha<=16 dust at final resolution."""
    out = rgba.copy()
    # Zero out invisible trace dust columns (e.g. alpha=3..15) so bbox crop & dark checks stay 100% pure
    out[out[:, :, 3] < 16, 3] = 0
    alpha = out[:, :, 3]
    rgb = out[:, :, :3].astype(np.float32)
    lum = rgb.mean(axis=2)

    bg = alpha == 0
    adj1 = ndimage.binary_dilation(bg, iterations=1) & (~bg)
    ink_core = (alpha > 180) & (lum < 105.0)
    near_ink = ndimage.binary_dilation(ink_core, iterations=1)

    # Strictly touch semi-transparent or 1-px border-adjacent pixels with bright white-matte lum >= 180
    bright_fringe = ((alpha > 0) & (alpha < 245) & (lum >= 180.0)) | (adj1 & (lum >= 190.0))
    if np.any(bright_fringe):
        fringe_ink = bright_fringe & near_ink
        if np.any(fringe_ink):
            t = np.clip((248.0 - lum[fringe_ink]) / (248.0 - 58.0), 0.0, 1.0)
            new_a = np.minimum(alpha[fringe_ink].astype(np.float32), np.round(255.0 * t))
            new_a[new_a < 18.0] = 0.0
            out[fringe_ink, 0] = target_rgb[0]
            out[fringe_ink, 1] = target_rgb[1]
            out[fringe_ink, 2] = target_rgb[2]
            out[fringe_ink, 3] = new_a.astype(np.uint8)

        fringe_pastel = bright_fringe & (~near_ink)
        if np.any(fringe_pastel):
            # Pure white rim gets trimmed; pale pastel rim keeps clean un-whitened alpha
            fade = np.clip((242.0 - lum[fringe_pastel]) / 32.0, 0.0, 1.0)
            new_ap = np.minimum(alpha[fringe_pastel].astype(np.float32), np.round(255.0 * fade))
            new_ap[lum[fringe_pastel] >= 238.0] = 0.0
            new_ap[new_ap < 18.0] = 0.0
            out[fringe_pastel, 3] = new_ap.astype(np.uint8)

    return out


def postprocess_one(in_path: Path, out_png: Path, target_px: int = 768) -> tuple[int, int]:
    from fetch_cycu_icons import clean_raster_white_bg

    out_png.parent.mkdir(parents=True, exist_ok=True)
    clean_raster_white_bg(in_path, out_png, threshold=238, target_px=max(target_px, 1024))
    rgba = np.array(Image.open(out_png).convert("RGBA"), dtype=np.uint8)

    rgba = punch_enclosed_bg_cavities(rgba, min_area=700)
    rgba = flatten_pastel_gradients(rgba)
    rgba = unify_navy_ink(rgba, target_rgb=CYCU_NAVY)

    non_empty = np.argwhere(rgba[:, :, 3] > 10)
    if len(non_empty) > 0:
        y0, x0 = non_empty.min(axis=0)
        y1, x1 = non_empty.max(axis=0) + 1
        cropped = Image.fromarray(rgba[y0:y1, x0:x1])
    else:
        cropped = Image.fromarray(rgba)

    cw, ch = cropped.size
    pad = max(8, int(round(0.04 * max(cw, ch))))
    canvas = Image.new("RGBA", (cw + 2 * pad, ch + 2 * pad), (0, 0, 0, 0))
    canvas.paste(cropped, (pad, pad))

    fw, fh = canvas.size
    if max(fw, fh) > target_px:
        s = target_px / float(max(fw, fh))
        canvas = canvas.resize(
            (max(1, int(round(fw * s))), max(1, int(round(fh * s)))),
            Image.Resampling.LANCZOS,
        )
        fw, fh = canvas.size

    # Run ink snap + 1-px bright-halo de-matting AFTER final LANCZOS resize so edges stay 100% fringe-free!
    final_rgba = np.array(canvas, dtype=np.uint8)
    final_rgba = unify_navy_ink(final_rgba, target_rgb=CYCU_NAVY)
    final_rgba = dematte_1px_bright_halo(final_rgba, target_rgb=CYCU_NAVY)
    Image.fromarray(final_rgba).save(out_png)
    return fw, fh


def main() -> None:
    parser = argparse.ArgumentParser(description="CYCU Photo-to-NanoBanana deterministic post-processor.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory (writes into <out-dir>/png/)")
    parser.add_argument("--px", type=int, default=768, help="Max dimension in px (default 768)")
    parser.add_argument("inputs", nargs="+", type=Path, help="Input raster files or folder")
    args = parser.parse_args()

    files: list[Path] = []
    for p in args.inputs:
        if p.is_dir():
            files.extend(sorted([f for f in p.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]))
        elif p.is_file():
            files.append(p)

    png_dir = args.out_dir / "png"
    png_dir.mkdir(parents=True, exist_ok=True)
    for fp in files:
        out_p = png_dir / f"{fp.stem}.png"
        w, h = postprocess_one(fp, out_p, target_px=args.px)
        print(f"Post-processed: {fp.name} -> {out_p} ({w}x{h})")


if __name__ == "__main__":
    main()


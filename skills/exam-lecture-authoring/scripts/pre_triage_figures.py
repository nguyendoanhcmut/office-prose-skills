#!/usr/bin/env python3
"""Pre-filter chapter figures, generate 4x4 contact sheets, and stitch split crops."""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def make_contact_sheets(slug: str, candidates: list[dict], contact_dir: Path) -> list[str]:
    """Tile candidate images into 4x4 labeled contact sheets."""
    contact_dir.mkdir(parents=True, exist_ok=True)
    cols, rows = 4, 4
    per_sheet = cols * rows
    cell_w, cell_h, label_h, pad = 360, 260, 34, 12
    sheet_paths: list[str] = []
    n_sheets = math.ceil(len(candidates) / per_sheet)

    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()

    for s_idx in range(n_sheets):
        chunk = candidates[s_idx * per_sheet : (s_idx + 1) * per_sheet]
        canvas_w = cols * cell_w + (cols + 1) * pad
        canvas_h = rows * (cell_h + label_h) + (rows + 1) * pad
        canvas = Image.new("RGB", (canvas_w, canvas_h), (248, 250, 252))
        draw = ImageDraw.Draw(canvas)

        for idx, fig in enumerate(chunk):
            r, c = divmod(idx, cols)
            x0 = pad + c * (cell_w + pad)
            y0 = pad + r * (cell_h + label_h + pad)
            draw.rectangle(
                [x0 - 2, y0 - 2, x0 + cell_w + 2, y0 + cell_h + label_h],
                outline=(148, 163, 184),
                width=1,
                fill=(255, 255, 255),
            )
            try:
                with Image.open(fig["abs_path"]) as im:
                    im = im.convert("RGB")
                    im.thumbnail((cell_w - 8, cell_h - 8))
                    ix = x0 + (cell_w - im.width) // 2
                    iy = y0 + (cell_h - im.height) // 2
                    canvas.paste(im, (ix, iy))
            except Exception as exc:
                draw.text((x0 + 8, y0 + 8), f"ERR: {exc}", fill=(180, 0, 0), font=font)

            tag = " [WIDE]" if fig.get("wide_strip") else ""
            lbl = f"{fig['file_name']} (p.{fig.get('page', '?')}, {fig['width']}x{fig['height']}){tag}"
            draw.text((x0 + 6, y0 + cell_h + 6), lbl, fill=(15, 23, 42), font=font)

        out_path = contact_dir / f"{slug}_sheet_{s_idx + 1}.png"
        canvas.save(out_path)
        sheet_paths.append(str(out_path))

    return sheet_paths


def _iter_input_items(input_path: Path) -> list[dict]:
    if input_path.is_dir():
        items = []
        for idx, p in enumerate(sorted(input_path.iterdir()), start=1):
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                items.append({
                    "id": p.stem,
                    "file_name": p.name,
                    "rel_path": p.name,
                    "abs_path": p,
                    "page": idx,
                })
        return items

    with input_path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    base = input_path.parent
    items = []
    for idx, fig in enumerate(data.get("figures", []), start=1):
        rel = fig.get("rel_path") or fig["file_name"]
        items.append({
            "id": fig.get("id") or Path(fig["file_name"]).stem,
            "file_name": fig["file_name"],
            "rel_path": rel,
            "abs_path": base / rel,
            "page": fig.get("page", idx),
        })
    return items


def pre_triage(
    input_path: Path,
    out_dir: Path,
    slug: str | None = None,
    min_area: int = 45000,
    min_side: int = 80,
    contact_threshold: int = 16,
) -> dict:
    """Filter tiny icons by pixel area only, keep wide strips, and batch or tile candidates."""
    resolved_slug = slug or (input_path.parent.name if input_path.is_file() else input_path.name)
    items = _iter_input_items(input_path)
    auto_dropped: list[dict] = []
    candidates: list[dict] = []

    for item in items:
        abs_p: Path = item["abs_path"]
        if not abs_p.exists():
            auto_dropped.append({"file_name": item["file_name"], "reason": "missing file"})
            continue
        with Image.open(abs_p) as im:
            w, h = im.size
        area = w * h
        ratio = w / max(h, 1)
        info = {
            "id": item["id"],
            "file_name": item["file_name"],
            "rel_path": item["rel_path"],
            "abs_path": str(abs_p),
            "page": item["page"],
            "width": w,
            "height": h,
            "wide_strip": ratio > 5.0 or ratio < 0.2,
        }
        # Auto-drop ONLY tiny icons/logos by pixel area or minimum edge; preserve wide equation/table strips.
        if (area < min_area and max(w, h) < 400) or w < min_side or h < min_side:
            info["reason"] = f"AUTO-DROP (tiny icon/crop: {w}x{h}, area={area})"
            auto_dropped.append(info)
        else:
            candidates.append(info)

    needs_contact = len(candidates) > contact_threshold
    sheet_paths = make_contact_sheets(resolved_slug, candidates, out_dir / "contact_sheets") if needs_contact else []

    batches: list[list[str]] = []
    if not needs_contact and candidates:
        for i in range(0, len(candidates), 4):
            batches.append([c["file_name"] for c in candidates[i : i + 4]])
        if len(batches) >= 2 and len(batches[-1]) == 1:
            batches[-1].insert(0, batches[-2].pop())

    plan = {
        "slug": resolved_slug,
        "total_manifest": len(items),
        "auto_dropped_count": len(auto_dropped),
        "candidate_count": len(candidates),
        "needs_contact_triage": needs_contact,
        "contact_sheets": sheet_paths,
        "batches": batches,
        "candidates": candidates,
        "auto_dropped": auto_dropped,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{resolved_slug}_fig_plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return plan


def stitch_images(image_paths: list[Path], out_path: Path, direction: str = "vertical", gap: int = 12) -> tuple[int, int]:
    """Combine split slide crops onto a clean white canvas without losing edge width."""
    imgs = [Image.open(p).convert("RGB") for p in image_paths]
    try:
        if direction == "vertical":
            w = max(im.width for im in imgs)
            h = sum(im.height for im in imgs) + gap * max(0, len(imgs) - 1)
            canvas = Image.new("RGB", (w, h), (255, 255, 255))
            y = 0
            for im in imgs:
                canvas.paste(im, ((w - im.width) // 2, y))
                y += im.height + gap
        else:
            w = sum(im.width for im in imgs) + gap * max(0, len(imgs) - 1)
            h = max(im.height for im in imgs)
            canvas = Image.new("RGB", (w, h), (255, 255, 255))
            x = 0
            for im in imgs:
                canvas.paste(im, (x, (h - im.height) // 2))
                x += im.width + gap
        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path)
        return canvas.size
    finally:
        for im in imgs:
            im.close()


def _run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        img_dir = root / "assets"
        img_dir.mkdir()
        # 1. Tiny icon (should auto-drop), wide equation strip (must survive!), plus 16 normal figures (= 17 candidates)
        Image.new("RGB", (120, 100), (200, 200, 200)).save(img_dir / "fig_00_icon.png")
        Image.new("RGB", (1800, 260), (255, 255, 255)).save(img_dir / "fig_01_wide_eq.png")
        for i in range(2, 18):
            Image.new("RGB", (640, 360), (240, 240, 255)).save(img_dir / f"fig_{i:02d}_diag.png")

        out_dir = root / "out"
        plan = pre_triage(img_dir, out_dir, slug="demo_ch")
        assert plan["auto_dropped_count"] == 1, plan["auto_dropped"]
        assert plan["candidate_count"] == 17, plan
        assert any(c["file_name"] == "fig_01_wide_eq.png" and c["wide_strip"] for c in plan["candidates"])
        assert plan["needs_contact_triage"] and len(plan["contact_sheets"]) == 2

        # 2. 5-image 4+1 tail rebalancing -> 3+2
        sub5 = root / "sub5"
        sub5.mkdir()
        for i in range(5):
            Image.new("RGB", (500, 300), (240, 240, 240)).save(sub5 / f"f{i}.png")
        p5 = pre_triage(sub5, out_dir, slug="tail5")
        assert [len(b) for b in p5["batches"]] == [3, 2], p5["batches"]

        # 3. Stitching
        merged = root / "merged.png"
        mw, mh = stitch_images([sub5 / "f0.png", sub5 / "f1.png"], merged, direction="vertical", gap=10)
        assert merged.is_file() and mw == 500 and mh == 610, (mw, mh)

    print(json.dumps({"passed": True, "tests": ["tiny_drop_wide_preserve", "contact_sheets_17", "rebalance_3_2", "stitch_vertical"]}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-triage chapter images without dropping wide equation/table strips.")
    parser.add_argument("--input", type=Path, help="Asset directory or figures_manifest.json")
    parser.add_argument("--out-dir", type=Path, help="Output directory for plan JSON and contact_sheets/")
    parser.add_argument("--slug", default=None, help="Chapter identifier for output filenames")
    parser.add_argument("--min-area", type=int, default=45000, help="Tiny-icon pixel area threshold (default: 45000)")
    parser.add_argument("--min-side", type=int, default=80, help="Minimum edge in px (default: 80)")
    parser.add_argument("--contact-threshold", type=int, default=16, help="Contact-sheet threshold (default: 16)")
    parser.add_argument("--stitch", nargs="+", type=Path, help="Two or more image paths to stitch")
    parser.add_argument("--out", type=Path, help="Output image path for --stitch")
    parser.add_argument("--direction", choices=["vertical", "horizontal"], default="vertical")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return _run_self_test()

    if args.stitch:
        if not args.out or len(args.stitch) < 2:
            parser.error("--stitch requires >= 2 image paths and --out <merged.png>")
        w, h = stitch_images(args.stitch, args.out, direction=args.direction)
        if args.json:
            print(json.dumps({"stitched": str(args.out), "width": w, "height": h}))
        else:
            print(f"Stitched {len(args.stitch)} images -> {args.out} ({w}x{h})")
        return 0

    if not args.input or not args.out_dir:
        parser.error("Provide --input and --out-dir, or --stitch, or --self-test")

    plan = pre_triage(
        args.input,
        args.out_dir,
        slug=args.slug,
        min_area=args.min_area,
        min_side=args.min_side,
        contact_threshold=args.contact_threshold,
    )
    if args.json:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
    else:
        print(
            f"{plan['slug']} | total={plan['total_manifest']} | drop={plan['auto_dropped_count']} "
            f"| keep_candidates={plan['candidate_count']} | sheets={len(plan['contact_sheets'])} | batches={len(plan['batches'])}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

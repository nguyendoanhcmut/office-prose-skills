#!/usr/bin/env python3
"""Crop image assets from page results.

This script extracts diagram and illustration bounding boxes from page PNGs.
It reads page JSON results and scales normalized coordinates to pixels.
It saves cropped images in the assets folder.
"""

import argparse
import json
import os
import re
import sys
from typing import Any

from PIL import Image


class SteArgumentParser(argparse.ArgumentParser):
    """Argument parser that exits with code 1 on error."""

    def error(self, message: str) -> None:
        """Write an error message to stderr and exit with code 1."""
        sys.stderr.write(f"Argument error: {message}\n")
        sys.exit(1)


def natural_sort_key(filename: str) -> list[Any]:
    """Return key for natural numerical sorting of file names."""
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r"(\d+)", filename)
    ]


def find_page_image(
    pages_dir: str,
    json_path: str,
    data: dict[str, Any],
    image_entry: dict[str, Any],
) -> str | None:
    """Find the source page image path in the pages directory."""
    candidates: list[str] = []

    # Check filename from the image entry
    img_filename = image_entry.get("filename", "")
    match_img = re.match(r"^(page_\d+)", img_filename, re.IGNORECASE)
    if match_img:
        candidates.append(f"{match_img.group(1)}.png")
        candidates.append(f"{match_img.group(1)}.PNG")

    # Check page field in json data
    page_num = data.get("page")
    if isinstance(page_num, int):
        candidates.append(f"page_{page_num:04d}.png")
        candidates.append(f"page_{page_num:04d}.PNG")
        candidates.append(f"page_{page_num}.png")
        candidates.append(f"page_{page_num}.PNG")
    elif isinstance(page_num, str) and page_num.isdigit():
        p_int = int(page_num)
        candidates.append(f"page_{p_int:04d}.png")
        candidates.append(f"page_{p_int:04d}.PNG")
        candidates.append(f"page_{p_int}.png")
        candidates.append(f"page_{p_int}.PNG")

    # Check json file name stem
    base_name = os.path.basename(json_path)
    stem = os.path.splitext(base_name)[0]
    candidates.append(f"{stem}.png")
    candidates.append(f"{stem}.PNG")

    match_stem = re.search(r"page_(\d+)", stem, re.IGNORECASE)
    if match_stem:
        p_int = int(match_stem.group(1))
        candidates.append(f"page_{p_int:04d}.png")
        candidates.append(f"page_{p_int:04d}.PNG")
        candidates.append(f"page_{p_int}.png")
        candidates.append(f"page_{p_int}.PNG")

    # De-duplicate candidate list
    checked = set()
    for cand in candidates:
        lowered = cand.lower()
        if lowered in checked:
            continue
        checked.add(lowered)
        full_path = os.path.join(pages_dir, cand)
        if os.path.isfile(full_path):
            return full_path

    # Try case-insensitive match in pages directory
    try:
        existing_files = os.listdir(pages_dir)
        for cand in checked:
            for ef in existing_files:
                if ef.lower() == cand:
                    return os.path.join(pages_dir, ef)
    except OSError:
        pass

    return None


def crop_assets(results_dir: str, pages_dir: str, output_dir: str) -> int:
    """Crop image assets from page results into output directory.

    Returns 0 on success, or 1 on error.
    """
    if not os.path.isdir(results_dir):
        sys.stderr.write(f"Error: Results directory not found: '{results_dir}'.\n")
        return 1

    if not os.path.isdir(pages_dir):
        sys.stderr.write(f"Error: Pages directory not found: '{pages_dir}'.\n")
        return 1

    assets_dir = os.path.join(output_dir, "assets")
    try:
        os.makedirs(assets_dir, exist_ok=True)
    except OSError as exc:
        sys.stderr.write(f"Error: Cannot create assets directory '{assets_dir}': {exc}\n")
        return 1

    # Scan results_dir for all page_*.json files
    try:
        entries = os.listdir(results_dir)
    except OSError as exc:
        sys.stderr.write(f"Error: Cannot list results directory '{results_dir}': {exc}\n")
        return 1

    json_files = [
        f for f in entries
        if f.lower().startswith("page_") and f.lower().endswith(".json")
    ]
    json_files.sort(key=natural_sort_key)

    for json_name in json_files:
        json_path = os.path.join(results_dir, json_name)
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            sys.stderr.write(f"Error: Failed to read JSON file '{json_path}': {exc}\n")
            return 1

        if not isinstance(data, dict):
            sys.stderr.write(f"Error: JSON content in '{json_path}' must be an object.\n")
            return 1

        images = data.get("images")
        if not images:
            continue

        if not isinstance(images, list):
            sys.stderr.write(f"Warning: 'images' field in '{json_path}' is not a list.\n")
            continue

        for image_entry in images:
            if not isinstance(image_entry, dict):
                sys.stderr.write(f"Warning: Non-dictionary image entry in '{json_path}'.\n")
                continue

            filename = image_entry.get("filename")
            box_2d = image_entry.get("box_2d")

            if not filename or not box_2d:
                sys.stderr.write(f"Warning: Missing filename or box_2d in '{json_path}'.\n")
                continue

            if not isinstance(box_2d, (list, tuple)) or len(box_2d) != 4:
                sys.stderr.write(f"Warning: Invalid box_2d length in '{json_path}': {box_2d}.\n")
                continue

            source_img_path = find_page_image(pages_dir, json_path, data, image_entry)
            if not source_img_path:
                sys.stderr.write(
                    f"Error: Source page image for '{filename}' in '{json_path}' "
                    f"not found in '{pages_dir}'.\n"
                )
                return 1

            try:
                with Image.open(source_img_path) as img:
                    width_px, height_px = img.size
                    ymin_raw, xmin_raw, ymax_raw, xmax_raw = box_2d

                    # Clamp box_2d values to [0, 1000]
                    ymin = max(0.0, min(float(ymin_raw), 1000.0))
                    xmin = max(0.0, min(float(xmin_raw), 1000.0))
                    ymax = max(0.0, min(float(ymax_raw), 1000.0))
                    xmax = max(0.0, min(float(xmax_raw), 1000.0))

                    # Scale coordinates to integer pixel boundaries
                    pixel_left = max(0, min(int(round(xmin * width_px / 1000.0)), width_px))  # noqa: RUF046
                    pixel_top = max(0, min(int(round(ymin * height_px / 1000.0)), height_px))  # noqa: RUF046
                    pixel_right = max(pixel_left, min(int(round(xmax * width_px / 1000.0)), width_px))  # noqa: RUF046
                    pixel_bottom = max(pixel_top, min(int(round(ymax * height_px / 1000.0)), height_px))  # noqa: RUF046

                    # Check if crop region has positive area
                    if not (pixel_right > pixel_left and pixel_bottom > pixel_top):
                        sys.stderr.write(
                            f"Warning: Non-positive crop area for '{filename}' in '{json_path}' "
                            f"(left={pixel_left}, top={pixel_top}, right={pixel_right}, bottom={pixel_bottom}). Skipping.\n"
                        )
                        continue

                    # Crop region
                    cropped = img.crop((pixel_left, pixel_top, pixel_right, pixel_bottom))

                    # Save cropped image to {output_dir}/assets/{filename}
                    out_name = os.path.basename(filename)
                    out_path = os.path.join(assets_dir, out_name)
                    cropped.save(out_path)
            except (OSError, ValueError) as exc:
                sys.stderr.write(
                    f"Error: Failed processing asset '{filename}' from '{source_img_path}': {exc}\n"
                )
                return 1

    return 0


def main() -> None:
    """Parse command line arguments and execute asset cropping."""
    parser = SteArgumentParser(
        description="Crop non-text image assets from rendered page PNGs."
    )
    parser.add_argument(
        "--results-dir",
        dest="results_dir",
        default=None,
        help="Directory containing page_*.json result files.",
    )
    parser.add_argument(
        "--pages-dir",
        dest="pages_dir",
        default=None,
        help="Directory containing source page_*.png files.",
    )
    parser.add_argument(
        "--output-dir",
        dest="output_dir",
        default=None,
        help="Output directory where assets/ will be created.",
    )
    parser.add_argument(
        "positional_args",
        nargs="*",
        help="Positional arguments: results_dir pages_dir output_dir.",
    )

    args = parser.parse_args()

    results_dir = args.results_dir
    pages_dir = args.pages_dir
    output_dir = args.output_dir

    pos = args.positional_args
    pos_idx = 0

    if not results_dir and pos_idx < len(pos):
        results_dir = pos[pos_idx]
        pos_idx += 1
    if not pages_dir and pos_idx < len(pos):
        pages_dir = pos[pos_idx]
        pos_idx += 1
    if not output_dir and pos_idx < len(pos):
        output_dir = pos[pos_idx]
        pos_idx += 1

    if not results_dir or not pages_dir or not output_dir:
        sys.stderr.write(
            "Error: results-dir, pages-dir, and output-dir are all required.\n"
        )
        sys.exit(1)

    exit_code = crop_assets(
        results_dir=results_dir,
        pages_dir=pages_dir,
        output_dir=output_dir,
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

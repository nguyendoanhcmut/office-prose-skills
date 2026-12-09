#!/usr/bin/env python3
"""Rasterize PDF pages into PNG images with memory management.

This script converts PDF pages into 300 DPI PNG images.
It checks for document encryption.
It clamps large dimensions to a maximum pixel size.
It cleans memory after each rendered page.
"""

import argparse
import gc
import os
import sys
from typing import List, Optional

import pymupdf


class SteArgumentParser(argparse.ArgumentParser):
    """Argument parser that exits with code 1 on error."""

    def error(self, message: str) -> None:
        """Write error to stderr and exit with code 1."""
        sys.stderr.write(f"Argument error: {message}\n")
        sys.exit(1)


def parse_pages_arg(pages_str: Optional[str], total_pages: int) -> List[int]:
    """Parse a page range string into a list of 1-based page numbers.

    Supported formats include '1-5', '1,3,5', or '1-3,5'.
    """
    if not pages_str:
        return list(range(1, total_pages + 1))

    selected = set()
    parts = [p.strip() for p in pages_str.split(",") if p.strip()]
    if not parts:
        raise ValueError("Empty page list specified.")

    for part in parts:
        if "-" in part:
            bounds = part.split("-")
            if len(bounds) != 2:
                raise ValueError(f"Invalid page range format: '{part}'.")
            start = int(bounds[0].strip())
            end = int(bounds[1].strip())
            if start > end or start < 1 or end > total_pages:
                raise ValueError(
                    f"Page range out of bounds: '{part}' (total pages: {total_pages})."
                )
            for page_idx in range(start, end + 1):
                selected.add(page_idx)
        else:
            page_idx = int(part)
            if page_idx < 1 or page_idx > total_pages:
                raise ValueError(
                    f"Page number out of bounds: {page_idx} (total pages: {total_pages})."
                )
            selected.add(page_idx)

    return sorted(selected)


def rasterize_pages(
    input_pdf: str,
    output_dir: str,
    dpi: float = 300.0,
    max_dim: int = 4096,
    pages_arg: Optional[str] = None,
) -> int:
    """Rasterize PDF pages into PNG images.

    Returns 0 on success, or 1 on error.
    """
    if not os.path.isfile(input_pdf):
        sys.stderr.write(f"Error: Input PDF file not found: '{input_pdf}'.\n")
        return 1

    try:
        doc = pymupdf.open(input_pdf)
    except Exception as exc:
        sys.stderr.write(f"Error: Failed to open PDF '{input_pdf}': {exc}\n")
        return 1

    if doc.is_encrypted:
        sys.stderr.write(f"Error: PDF document is encrypted: '{input_pdf}'.\n")
        doc.close()
        return 1

    total_pages = doc.page_count
    if total_pages == 0:
        sys.stderr.write(f"Error: PDF contains no pages: '{input_pdf}'.\n")
        doc.close()
        return 1

    try:
        pages_to_render = parse_pages_arg(pages_arg, total_pages)
    except Exception as exc:
        sys.stderr.write(f"Error: Invalid page range: {exc}\n")
        doc.close()
        return 1

    pages_dir = os.path.join(output_dir, "pages")
    try:
        os.makedirs(pages_dir, exist_ok=True)
    except Exception as exc:
        sys.stderr.write(f"Error: Cannot create output directory '{pages_dir}': {exc}\n")
        doc.close()
        return 1

    initial_zoom = dpi / 72.0

    for page_num in pages_to_render:
        try:
            page = doc.load_page(page_num - 1)
            rect = page.rect
            width_scaled = rect.width * initial_zoom
            height_scaled = rect.height * initial_zoom
            max_current = max(width_scaled, height_scaled)

            # Clamp zoom factor if image dimensions exceed max_dim
            if max_current > max_dim and max_current > 0:
                scale_ratio = max_dim / max_current
                zoom = initial_zoom * scale_ratio
            else:
                zoom = initial_zoom

            matrix = pymupdf.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=matrix)

            output_file = os.path.join(pages_dir, f"page_{page_num:04d}.png")
            pix.save(output_file)

            # Clean memory immediately
            pix = None
            pymupdf.TOOLS.store_shrink(100)
            gc.collect()

        except Exception as exc:
            sys.stderr.write(f"Error: Failed to rasterize page {page_num}: {exc}\n")
            doc.close()
            return 1

    doc.close()
    return 0


def main() -> None:
    """Parse command line arguments and execute page rasterization."""
    parser = SteArgumentParser(
        description="Rasterize PDF pages to 300 DPI PNG images with memory protection."
    )
    parser.add_argument("pos_input_pdf", nargs="?", default=None, help="Input PDF file path.")
    parser.add_argument("pos_output_dir", nargs="?", default=None, help="Output directory path.")
    parser.add_argument("--input-pdf", dest="flag_input_pdf", default=None, help="Input PDF file path.")
    parser.add_argument("--output-dir", dest="flag_output_dir", default=None, help="Output directory path.")
    parser.add_argument("--dpi", type=float, default=300.0, help="Rendering resolution in DPI (default: 300).")
    parser.add_argument("--max-dim", type=int, default=4096, help="Maximum image dimension in pixels (default: 4096).")
    parser.add_argument("--pages", type=str, default=None, help="Page range to rasterize (e.g. '1-5', '1,3,5').")

    args = parser.parse_args()

    input_pdf = args.flag_input_pdf or args.pos_input_pdf
    output_dir = args.flag_output_dir or args.pos_output_dir

    if not input_pdf or not output_dir:
        sys.stderr.write("Error: Both input_pdf and output_dir are required.\n")
        sys.exit(1)

    exit_code = rasterize_pages(
        input_pdf=input_pdf,
        output_dir=output_dir,
        dpi=args.dpi,
        max_dim=args.max_dim,
        pages_arg=args.pages,
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

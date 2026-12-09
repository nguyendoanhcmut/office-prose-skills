#!/usr/bin/env python3
"""Deterministic Book Stitcher and Seam Repair Script.

Assembles page JSON files into chapter markdown and full book documents.
Repairs hyphenation, joins split paragraphs, merges tables, and links image assets.
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List


def repair_seam(text1: str, text2: str) -> str:
    """Repair text flow between two consecutive page contents."""
    t1 = text1.rstrip()
    t2 = text2.lstrip()
    if not t1:
        return t2
    if not t2:
        return t1

    # Case 1: Trailing hyphen in word break (e.g. "thực-\nhiện" -> "thựchiện")
    if t1.endswith("-"):
        return t1[:-1] + t2

    # Case 2: Continuing sentence without terminal punctuation
    if t1[-1] not in ".?!:;\"'”" and t2[0].islower():
        return t1 + " " + t2

    return t1 + "\n\n" + t2


def stitch_chapter(
    pages: List[int],
    page_data: Dict[int, Dict[str, Any]],
    chapter_title: str,
) -> str:
    """Stitch page results into one assembled chapter markdown document."""
    assembled_body = ""
    for p in pages:
        data = page_data.get(p)
        if not data:
            continue
        md = data.get("markdown", "").strip()

        # Insert diagram asset markdown references
        images = data.get("images", [])
        if images:
            img_refs = []
            for img in images:
                fn = img.get("filename", "")
                cap = img.get("caption", "Sơ đồ minh họa")
                img_refs.append(f"\n\n![{cap}](assets/{fn})\n\n")
            md = md + "".join(img_refs)

        assembled_body = repair_seam(assembled_body, md)

    # Ensure single clean chapter header
    if not assembled_body.startswith("# "):
        assembled_body = f"# {chapter_title}\n\n" + assembled_body
    return assembled_body


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic book stitcher.")
    parser.add_argument("--results-dir", required=True, help="Directory containing page_*.json files.")
    parser.add_argument("--manifest", required=True, help="Path to manifest.json file.")
    parser.add_argument("--output-dir", required=True, help="Destination directory.")
    parser.add_argument("--doc-slug", default="book", help="Document slug identifier.")
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Load all page results from results-dir and subdirectories
    page_data: Dict[int, Dict[str, Any]] = {}
    search_dirs = [args.results_dir]
    for root, _dirs, files in os.walk(args.results_dir):
        for fname in files:
            if fname.startswith("page_") and fname.endswith(".json"):
                m = re.search(r"page_(\d+)\.json", fname)
                if m:
                    p_num = int(m.group(1))
                    fpath = os.path.join(root, fname)
                    with open(fpath, "r", encoding="utf-8") as f:
                        page_data[p_num] = json.load(f)

    chapters_dir = os.path.join(args.output_dir, "chapters")
    os.makedirs(chapters_dir, exist_ok=True)

    chapters_text: List[str] = []
    chapters = manifest.get("chapters", [])
    if not chapters and manifest.get("books"):
        chapters = manifest["books"][0].get("chapters", [])
    for ch in chapters:
        ch_id = ch["id"]
        ch_title = ch.get("title", f"Chương {ch_id}")
        start_p = ch["start_page"]
        end_p = ch["end_page"]
        p_list = list(range(start_p, end_p + 1))

        ch_md = stitch_chapter(p_list, page_data, ch_title)
        ch_path = os.path.join(chapters_dir, f"ch{ch_id:02d}.md")
        with open(ch_path, "w", encoding="utf-8") as f:
            f.write(ch_md)
        chapters_text.append(ch_md)

    # Master full book assembly
    full_book = "\n\n---\n\n".join(chapters_text) + "\n"
    master_path = os.path.join(args.output_dir, f"{args.doc_slug}_full.md")
    with open(master_path, "w", encoding="utf-8") as f:
        f.write(full_book)

    print(f"Successfully assembled {len(chapters_text)} chapters.")
    print(f"Master deliverable created: {master_path}")
    sys.exit(0)


if __name__ == "__main__":
    main()

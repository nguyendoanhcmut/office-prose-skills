#!/usr/bin/env python3
"""Plan OCR worker batching and execution waves for PDF documents.

This script calculates two-page worker pairs, detects chapter boundaries
with a three-tier fallback strategy, groups chapters into batches of
up to 80 workers, and estimates execution time.
"""

import argparse
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

import pymupdf

# Configure stdout for UTF-8 on Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def check_native_text(doc: pymupdf.Document, sample_pages: int = 10) -> bool:
    """Check if the document contains extractable native text."""
    pages_to_check = min(sample_pages, len(doc))
    total_chars = sum(len(doc[i].get_text().strip()) for i in range(pages_to_check))
    return total_chars > 100


def clean_title(raw_title: str) -> str:
    """Sanitize title text by removing control characters and extra spaces."""
    first_line = raw_title.splitlines()[0] if raw_title.splitlines() else "Untitled"
    clean = re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", first_line)
    return re.sub(r"\s+", " ", clean).strip()


def detect_chapters(
    doc: pymupdf.Document, has_text: bool
) -> Tuple[List[Dict[str, Any]], str]:
    """Detect chapter boundaries with a three-tier fallback strategy."""
    total_pages = len(doc)
    if total_pages == 0:
        return [], "Empty Document"

    # Tier 1: Embedded bookmarks (TOC)
    try:
        toc = doc.get_toc()
    except Exception:
        toc = []

    if toc:
        min_lvl = min(x[0] for x in toc)
        valid_toc = [
            x
            for x in toc
            if x[0] == min_lvl
            and x[2] > 0
            and not re.match(r"^\d+-\d+$", str(x[1]).strip())
        ]
        if len(valid_toc) >= 2 or (len(valid_toc) >= 1 and total_pages <= 30):
            valid_toc.sort(key=lambda x: x[2])
            chapters: List[Dict[str, Any]] = []
            for _, raw_title, page in valid_toc:
                title = clean_title(raw_title)
                if chapters and chapters[-1]["start_page"] == page:
                    chapters[-1]["title"] += " / " + title
                else:
                    chapters.append({"title": title, "start_page": page})

            if chapters and chapters[0]["start_page"] > 1:
                chapters[0]["start_page"] = 1

            for i in range(len(chapters) - 1):
                chapters[i]["end_page"] = chapters[i + 1]["start_page"] - 1
            chapters[-1]["end_page"] = total_pages

            for i, ch in enumerate(chapters, 1):
                ch["id"] = i
            return chapters, "Tier 1 (TOC Bookmarks)"

    # Tier 2: Text heading pattern scan
    if has_text:
        headings: List[Tuple[int, str]] = []
        for p_idx in range(total_pages):
            page_num = p_idx + 1
            txt = doc[p_idx].get_text()
            if page_num <= 10 and "MỤC LỤC" in txt.upper():
                continue
            for line in txt.splitlines():
                s = line.strip()
                if "...." in s:
                    continue
                m = re.match(
                    r"^(CHƯƠNG|CHUONG|PHẦN|PHAN|BÀI|BAI|CHAPTER)\s+([A-ZĐ0-9]+)(.*)",
                    s,
                    re.IGNORECASE,
                )
                if m:
                    headings.append((page_num, clean_title(s)))
                    break

        if len(headings) >= 2:
            chapters = []
            for page, title in headings:
                if chapters and chapters[-1]["start_page"] == page:
                    chapters[-1]["title"] += " / " + title
                else:
                    chapters.append({"title": title, "start_page": page})

            if chapters and chapters[0]["start_page"] > 1:
                chapters[0]["start_page"] = 1

            for i in range(len(chapters) - 1):
                chapters[i]["end_page"] = chapters[i + 1]["start_page"] - 1
            chapters[-1]["end_page"] = total_pages

            for i, ch in enumerate(chapters, 1):
                ch["id"] = i
            return chapters, "Tier 2 (Text Heading Scan)"

    # Tier 3: Fixed 20-page chunk segmentation
    chapters = []
    chunk_size = 20
    for start in range(1, total_pages + 1, chunk_size):
        end = min(start + chunk_size - 1, total_pages)
        ch_id = len(chapters) + 1
        chapters.append(
            {
                "id": ch_id,
                "title": f"Part {ch_id} (Pages {start}-{end})",
                "start_page": start,
                "end_page": end,
            }
        )
    return chapters, "Tier 3 (Fixed 20-page chunks)"


def calculate_batches(
    chapters: List[Dict[str, Any]], max_workers: int = 80
) -> Tuple[List[Dict[str, Any]], int, int, int]:
    """Group chapters into batches and compute worker waves and execution time."""
    for ch in chapters:
        ch_pages = ch["end_page"] - ch["start_page"] + 1
        ch["pages"] = ch_pages
        ch["pairs"] = math.ceil(ch_pages / 2)

    batches: List[Dict[str, Any]] = []
    curr_chapters: List[Dict[str, Any]] = []
    curr_workers = 0

    for ch in chapters:
        pairs = ch["pairs"]
        if pairs > max_workers:
            if curr_chapters:
                batches.append(
                    {
                        "batch_id": len(batches) + 1,
                        "chapter_ids": [c["id"] for c in curr_chapters],
                        "total_pairs": curr_workers,
                        "waves": 1,
                    }
                )
                curr_chapters = []
                curr_workers = 0
            single_waves = math.ceil(pairs / max_workers)
            batches.append(
                {
                    "batch_id": len(batches) + 1,
                    "chapter_ids": [ch["id"]],
                    "total_pairs": pairs,
                    "waves": single_waves,
                }
            )
        elif curr_workers + pairs <= max_workers:
            curr_chapters.append(ch)
            curr_workers += pairs
        else:
            batches.append(
                {
                    "batch_id": len(batches) + 1,
                    "chapter_ids": [c["id"] for c in curr_chapters],
                    "total_pairs": curr_workers,
                    "waves": 1,
                }
            )
            curr_chapters = [ch]
            curr_workers = pairs

    if curr_chapters:
        batches.append(
            {
                "batch_id": len(batches) + 1,
                "chapter_ids": [c["id"] for c in curr_chapters],
                "total_pairs": curr_workers,
                "waves": 1,
            }
        )

    total_waves = sum(b["waves"] for b in batches)
    time_min = total_waves * 12
    time_max = total_waves * 15
    return batches, total_waves, time_min, time_max


def plan_book(pdf_path: str) -> Dict[str, Any]:
    """Analyze a single PDF file and generate its batch plan."""
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    doc = pymupdf.open(pdf_path)
    if doc.is_encrypted:
        doc.close()
        raise PermissionError(f"PDF document is encrypted: {pdf_path}")

    total_pages = len(doc)
    book_pairs = math.ceil(total_pages / 2)
    has_text = check_native_text(doc)
    chapters, detection_tier = detect_chapters(doc, has_text)
    doc.close()

    batches, total_waves, time_min, time_max = calculate_batches(chapters)

    return {
        "file": os.path.basename(pdf_path),
        "path": os.path.abspath(pdf_path),
        "total_pages": total_pages,
        "worker_pairs": book_pairs,
        "has_native_text": has_text,
        "detection_tier": detection_tier,
        "chapters_count": len(chapters),
        "batches_count": len(batches),
        "total_waves": total_waves,
        "est_time_sec_min": time_min,
        "est_time_sec_max": time_max,
        "est_time_str": f"{time_min}-{time_max}s",
        "chapters": chapters,
        "batches": batches,
    }


def plan_manifest(manifest_path: str) -> Dict[str, Any]:
    """Calculate batch execution schedule from an existing manifest.json file."""
    if not os.path.exists(manifest_path):
        raise FileNotFoundError(f"Manifest file not found: {manifest_path}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    chapters = manifest.get("chapters", [])
    total_pages = manifest.get(
        "total_pages",
        sum(c.get("pages", c.get("end_page", 0) - c.get("start_page", 0) + 1) for c in chapters),
    )
    book_pairs = math.ceil(total_pages / 2)
    batches, total_waves, time_min, time_max = calculate_batches(chapters)

    return {
        "file": os.path.basename(manifest_path),
        "path": os.path.abspath(manifest_path),
        "total_pages": total_pages,
        "worker_pairs": book_pairs,
        "has_native_text": manifest.get("has_native_text", True),
        "detection_tier": "Manifest JSON",
        "chapters_count": len(chapters),
        "batches_count": len(batches),
        "total_waves": total_waves,
        "est_time_sec_min": time_min,
        "est_time_sec_max": time_max,
        "est_time_str": f"{time_min}-{time_max}s",
        "chapters": chapters,
        "batches": batches,
    }


def plan_chapter_pairs(
    start_page: int, end_page: int, max_workers: int = 80
) -> Dict[str, Any]:
    """Generate 2-page worker pairs and wave schedule for a single chapter."""
    if start_page > end_page or start_page < 1:
        raise ValueError(f"Invalid page range: [{start_page}, {end_page}]")

    pairs: List[Dict[str, Any]] = []
    curr = start_page
    pair_id = 1
    while curr <= end_page:
        if curr == end_page:
            pairs.append({"pair_id": pair_id, "pages": [curr]})
            curr += 1
        else:
            pairs.append({"pair_id": pair_id, "pages": [curr, curr + 1]})
            curr += 2
        pair_id += 1

    total_pairs = len(pairs)
    waves = math.ceil(total_pairs / max_workers) if max_workers > 0 else 1

    return {
        "start_page": start_page,
        "end_page": end_page,
        "total_pages": end_page - start_page + 1,
        "total_pairs": total_pairs,
        "waves": waves,
        "max_workers": max_workers,
        "pairs": pairs,
    }


def format_table(plans: List[Dict[str, Any]]) -> str:
    """Format batch plans into an aligned ASCII table."""
    headers = [
        "No.",
        "Book Title",
        "Pages",
        "Pairs",
        "Text",
        "Tier",
        "Chs",
        "Batches",
        "Waves",
        "Est. Time",
    ]

    rows = []
    for idx, plan in enumerate(plans, 1):
        title = plan["file"]
        if len(title) > 36:
            title = title[:33] + "..."
        tier_short = plan["detection_tier"].split(" ")[0] + " " + plan["detection_tier"].split(" ")[1]
        rows.append(
            [
                str(idx),
                title,
                str(plan["total_pages"]),
                str(plan["worker_pairs"]),
                "Yes" if plan["has_native_text"] else "No",
                tier_short,
                str(plan["chapters_count"]),
                str(plan["batches_count"]),
                str(plan["total_waves"]),
                plan["est_time_str"],
            ]
        )

    # Calculate column widths
    col_widths = [len(h) for h in headers]
    for row in rows:
        for c_idx, val in enumerate(row):
            col_widths[c_idx] = max(col_widths[c_idx], len(val))

    def make_line(vals: List[str]) -> str:
        parts = []
        for i, v in enumerate(vals):
            # Left align title and tier, right align numbers
            if i in (1, 4, 5):
                parts.append(v.ljust(col_widths[i]))
            else:
                parts.append(v.rjust(col_widths[i]))
        return "| " + " | ".join(parts) + " |"

    sep = "+-" + "-+-".join("-" * w for w in col_widths) + "-+"
    header_line = make_line(headers)

    lines = [sep, header_line, sep]
    for row in rows:
        lines.append(make_line(row))
    lines.append(sep)

    return "\n".join(lines)


def run_batch_planning(
    input_path: str, json_path: Optional[str] = None, quiet: bool = False
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Execute batch planning for a PDF file or directory of PDFs."""
    if not os.path.exists(input_path):
        sys.stderr.write(f"Error: Path does not exist: {input_path}\n")
        sys.exit(1)

    plans: List[Dict[str, Any]] = []
    if os.path.isfile(input_path):
        if input_path.lower().endswith(".json"):
            try:
                plans.append(plan_manifest(input_path))
            except Exception as err:
                sys.stderr.write(f"Error processing manifest {input_path}: {err}\n")
                sys.exit(1)
        elif input_path.lower().endswith(".pdf"):
            try:
                plans.append(plan_book(input_path))
            except Exception as err:
                sys.stderr.write(f"Error processing PDF {input_path}: {err}\n")
                sys.exit(1)
        else:
            sys.stderr.write(
                f"Error: Specified file must be a PDF or JSON manifest: {input_path}\n"
            )
            sys.exit(1)
    else:
        pdf_files: List[str] = [
            os.path.join(input_path, entry)
            for entry in sorted(os.listdir(input_path))
            if entry.lower().endswith(".pdf")
        ]
        if not pdf_files:
            sys.stderr.write(f"Error: No PDF files found in: {input_path}\n")
            sys.exit(1)
        for pdf_file in pdf_files:
            try:
                plans.append(plan_book(pdf_file))
            except Exception as err:
                sys.stderr.write(f"Warning: Failed to process {pdf_file}: {err}\n")

    # Global summary calculation
    total_pages = sum(p["total_pages"] for p in plans)
    total_pairs = sum(p["worker_pairs"] for p in plans)
    total_chapters = sum(p["chapters_count"] for p in plans)
    total_batches = sum(p["batches_count"] for p in plans)
    total_waves = sum(p["total_waves"] for p in plans)
    total_time_min = total_waves * 12
    total_time_max = total_waves * 15

    summary = {
        "total_books": len(plans),
        "total_pages": total_pages,
        "total_worker_pairs": total_pairs,
        "total_chapters": total_chapters,
        "total_batches": total_batches,
        "total_waves": total_waves,
        "est_time_sec_min": total_time_min,
        "est_time_sec_max": total_time_max,
        "est_time_str": f"{total_time_min}-{total_time_max}s ({total_time_min/60:.1f}-{total_time_max/60:.1f} min)",
    }

    if not quiet:
        print("\n" + format_table(plans))
        print("\nGLOBAL SUMMARY:")
        print(f"  Total Books Analyzed:   {summary['total_books']}")
        print(f"  Total Document Pages:   {summary['total_pages']}")
        print(f"  Total 2-Page Pairs:     {summary['total_worker_pairs']}")
        print(f"  Total Chapters:         {summary['total_chapters']}")
        print(f"  Total Chapter Batches:  {summary['total_batches']}")
        print(f"  Total Execution Waves:  {summary['total_waves']}")
        print(f"  Estimated Wall Time:    {summary['est_time_str']}\n")

    # Save JSON report if requested
    if json_path:
        out_data = {
            "summary": summary,
            "books": plans,
        }
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(out_data, f, indent=2, ensure_ascii=False)
        if not quiet:
            print(f"JSON report saved to: {json_path}")

    return plans, summary


def main() -> None:
    """CLI entry point for batch planning."""
    parser = argparse.ArgumentParser(
        description="Plan OCR worker batching and execution waves for PDF documents."
    )
    parser.add_argument(
        "input_path",
        nargs="?",
        default=None,
        help="Path to a PDF file, directory containing PDFs, or manifest.json.",
    )
    parser.add_argument(
        "--chapter-range",
        nargs=2,
        type=int,
        metavar=("START", "END"),
        help="Generate worker pairs and wave schedule for a single chapter range.",
    )
    parser.add_argument(
        "--json",
        dest="json_path",
        nargs="?",
        const="batch_plan.json",
        default=None,
        help="Save planning results to a JSON file (default: batch_plan.json).",
    )

    args = parser.parse_args()

    if args.chapter_range:
        res = plan_chapter_pairs(args.chapter_range[0], args.chapter_range[1])
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    if not args.input_path:
        parser.error("Must specify input_path or --chapter-range START END.")

    run_batch_planning(args.input_path, args.json_path)


if __name__ == "__main__":
    main()

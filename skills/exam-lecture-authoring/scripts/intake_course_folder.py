#!/usr/bin/env python3
"""Scan a course folder (local or downloaded from Drive) and classify materials
into 4 exam-prep buckets: syllabus, lectures, exercises, past_exams_notes.

Usage:
    python intake_course_folder.py <course_dir> [--json] [--self-test]
"""

import argparse
import json
import pathlib
import re
import sys
import unicodedata


IGNORE_DIRS = {"_index", "_normalized", "on_thi", "image", "__pycache__", ".git"}
DOC_EXTS = {".pdf", ".pptx", ".ppt", ".docx", ".doc", ".md", ".txt", ".xlsx", ".xls"}
IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def fold_ascii(text: str) -> str:
    s = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()


def classify_file(rel_path: str) -> str:
    """Classify relative path into one of 4 buckets."""
    folded = fold_ascii(rel_path)

    # 1. Syllabus / Course outline (DCMH)
    if re.search(r"(^|[\s/\\._-])(dcmh|de\s*cuong|syllabus|outline|course\s*info)", folded):
        return "syllabus"

    # 2. Past exams, answer keys, exam notes
    if re.search(
        r"(de\s*thi|dap\s*an|cuoi\s*ky|cuoi\s*nam|giua\s*ky|midterm|final\s*exam|"
        r"past\s*exam|on\s*tap|note\s*thi|ghi\s*chu\s*thi|cau\s*\d+\s*ly\s*thuyet)",
        folded,
    ):
        return "past_exams_notes"

    # 3. Exercises, homework, case studies, labs
    if re.search(
        r"(bai\s*tap|bt\b|homework|assignment|exercise|lab\s*\d|tinh\s*huong|case\s*study)",
        folded,
    ):
        return "exercises"

    # 4. Lectures / slides / textbooks (default for remaining docs)
    return "lectures"


def scan_course_dir(root: pathlib.Path) -> dict:
    buckets: dict[str, list[dict]] = {
        "syllabus": [],
        "lectures": [],
        "exercises": [],
        "past_exams_notes": [],
    }
    vision_flags: list[str] = []
    other_files: list[str] = []

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in IGNORE_DIRS for part in rel_parts):
            continue

        rel_str = "/".join(rel_parts)
        ext = path.suffix.lower()
        size = path.stat().st_size

        if ext not in DOC_EXTS and ext not in IMG_EXTS:
            other_files.append(rel_str)
            continue

        bucket = classify_file(rel_str)
        needs_vision = ext in IMG_EXTS
        entry = {
            "path": rel_str,
            "ext": ext,
            "size_bytes": size,
            "needs_vision": needs_vision,
        }
        buckets[bucket].append(entry)
        if needs_vision:
            vision_flags.append(f"[{bucket}] {rel_str}")

    return {
        "course_dir": str(root),
        "counts": {k: len(v) for k, v in buckets.items()},
        "total_classified": sum(len(v) for v in buckets.values()),
        "vision_files_count": len(vision_flags),
        "buckets": buckets,
        "vision_flags": vision_flags,
        "other_files": other_files,
        "has_normalized": (root / "_normalized").is_dir(),
        "has_fts5_index": (root / "_index" / "book_index.sqlite").is_file(),
    }


def format_markdown(report: dict) -> str:
    lines = [
        f"# Course Intake Inventory: {report['course_dir']}",
        f"- **Totals:** {report['total_classified']} files "
        f"(Syllabus: {report['counts']['syllabus']} | "
        f"Lectures: {report['counts']['lectures']} | "
        f"Exercises: {report['counts']['exercises']} | "
        f"Past Exams & Notes: {report['counts']['past_exams_notes']})",
        f"- **Existing cache:** `_normalized/`={'YES' if report['has_normalized'] else 'NO'} | "
        f"FTS5 `_index/`={'YES' if report['has_fts5_index'] else 'NO'} | "
        f"Vision/Image files={report['vision_files_count']}",
        "",
    ]
    titles = {
        "syllabus": "1. Syllabus / DCMH (Extract Khoa, Course ID, Exam Format)",
        "lectures": "2. Lectures & Slides",
        "exercises": "3. Exercises, Homework & Case Studies",
        "past_exams_notes": "4. Past Exams, Answer Keys & Exam Notes",
    }
    for key, title in titles.items():
        lines.append(f"## {title}")
        items = report["buckets"][key]
        if not items:
            lines.append("- *(none found)*")
        else:
            for item in items:
                tag = " `[VISION]`" if item["needs_vision"] else ""
                kb = item["size_bytes"] / 1024.0
                lines.append(f"- `{item['path']}` ({kb:.1f} KB){tag}")
        lines.append("")
    return "\n".join(lines)


def run_self_test() -> int:
    cases = [
        ("DCMH.ME4533_Order Management.pdf", "syllabus"),
        ("Bai01_TongQuanVeQLDH.pdf", "lectures"),
        ("bài tập cá nhân/Bài 1.docx", "exercises"),
        ("DapAn-DeThi2024CuoiNam-QLDH.pdf", "past_exams_notes"),
        ("note thi cuối kỳ, câu lý thuyết ôn tập.txt", "past_exams_notes"),
        ("ảnh câu 1 lý thuyết, note thiếu.jpg", "past_exams_notes"),
    ]
    for path, expected in cases:
        got = classify_file(path)
        assert got == expected, f"Expected {expected} for {path}, got {got}"
    print("SELF-TEST PASS: 6/6 classification cases verified.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Classify course folder materials for exam authoring.")
    parser.add_argument("course_dir", nargs="?", help="Path to local course directory")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--self-test", action="store_true", help="Run built-in classification self-test")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.course_dir:
        parser.error("course_dir is required unless --self-test is passed.")

    root = pathlib.Path(args.course_dir)
    if not root.is_dir():
        print(f"ERROR: Directory not found: {root}", file=sys.stderr)
        return 1

    report = scan_course_dir(root)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

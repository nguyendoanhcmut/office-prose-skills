#!/usr/bin/env python3
"""Unit tests for scripts/plan_batching.py."""

import json
import os
import sys
import tempfile
import unittest

import pymupdf

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.plan_batching import (
    calculate_batches,
    check_native_text,
    detect_chapters,
    plan_book,
    plan_manifest,
    run_batch_planning,
)


class TestPlanBatching(unittest.TestCase):
    """Test suite for batch planning and execution wave estimation."""

    def setUp(self) -> None:
        """Create temporary workspace for testing."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = self.temp_dir.name

    def tearDown(self) -> None:
        """Clean up temporary workspace safely."""
        try:
            self.temp_dir.cleanup()
        except Exception:
            pass

    def _create_blank_pdf(self, filename: str, num_pages: int = 5) -> str:
        """Create a synthetic PDF without text."""
        pdf_path = os.path.join(self.workspace, filename)
        doc = pymupdf.open()
        for _ in range(num_pages):
            doc.new_page(width=400, height=600)
        doc.save(pdf_path)
        doc.close()
        return pdf_path

    def _create_text_pdf(self, filename: str, pages_text: list) -> str:
        """Create a synthetic PDF with text on specified pages."""
        pdf_path = os.path.join(self.workspace, filename)
        doc = pymupdf.open()
        for text in pages_text:
            page = doc.new_page(width=400, height=600)
            page.insert_textbox(pymupdf.Rect(50, 50, 350, 550), text, fontsize=12)
        doc.save(pdf_path)
        doc.close()
        return pdf_path

    def test_check_native_text(self) -> None:
        """Verify native text detection on text vs blank documents."""
        blank_path = self._create_blank_pdf("blank.pdf", num_pages=3)
        doc_blank = pymupdf.open(blank_path)
        try:
            self.assertFalse(check_native_text(doc_blank))
        finally:
            doc_blank.close()

        sample_text = [
            "This is page one text with more than one hundred characters of sample "
            "content created specifically for testing text presence detection accurately."
        ]
        text_path = self._create_text_pdf("text.pdf", sample_text)
        doc_text = pymupdf.open(text_path)
        try:
            self.assertTrue(check_native_text(doc_text))
        finally:
            doc_text.close()

    def test_detect_chapters_tier1_toc(self) -> None:
        """Verify Tier 1 bookmark detection."""
        pdf_path = os.path.join(self.workspace, "toc.pdf")
        doc = pymupdf.open()
        for _ in range(10):
            doc.new_page(width=400, height=600)
        doc.set_toc([
            [1, "Chương 1", 1],
            [1, "Chương 2", 5],
            [1, "Chương 3", 8],
        ])
        doc.save(pdf_path)
        doc.close()

        doc_read = pymupdf.open(pdf_path)
        try:
            chapters, tier = detect_chapters(doc_read, has_text=False)
        finally:
            doc_read.close()

        self.assertIn("Tier 1", tier)
        self.assertEqual(len(chapters), 3)
        self.assertEqual(chapters[0]["start_page"], 1)
        self.assertEqual(chapters[0]["end_page"], 4)
        self.assertEqual(chapters[1]["start_page"], 5)
        self.assertEqual(chapters[1]["end_page"], 7)
        self.assertEqual(chapters[2]["start_page"], 8)
        self.assertEqual(chapters[2]["end_page"], 10)

    def test_detect_chapters_tier2_heading_scan(self) -> None:
        """Verify Tier 2 heading pattern scan when no bookmarks exist."""
        pages = [
            "MỤC LỤC\nLoi tua",
            "CHUONG 1: DUNG THAN\nNoi dung chuong mot chi tiet...",
            "Trang noi dung chuong mot tiep theo giua cac doan van...",
            "CHUONG 2: NGUYEN THAN\nNoi dung chuong hai chi tiet...",
            "Trang ket thuc sach tai day...",
        ]
        pdf_path = self._create_text_pdf("headings.pdf", pages)
        doc = pymupdf.open(pdf_path)
        try:
            chapters, tier = detect_chapters(doc, has_text=True)
        finally:
            doc.close()

        self.assertIn("Tier 2", tier)
        self.assertEqual(len(chapters), 2)
        self.assertEqual(chapters[0]["start_page"], 1)
        self.assertEqual(chapters[0]["end_page"], 3)
        self.assertEqual(chapters[1]["start_page"], 4)
        self.assertEqual(chapters[1]["end_page"], 5)

    def test_detect_chapters_tier3_chunk_fallback(self) -> None:
        """Verify Tier 3 20-page chunk fallback when no TOC or headings exist."""
        blank_path = self._create_blank_pdf("scanned.pdf", num_pages=45)
        doc = pymupdf.open(blank_path)
        try:
            chapters, tier = detect_chapters(doc, has_text=False)
        finally:
            doc.close()

        self.assertIn("Tier 3", tier)
        self.assertEqual(len(chapters), 3)
        self.assertEqual(chapters[0]["start_page"], 1)
        self.assertEqual(chapters[0]["end_page"], 20)
        self.assertEqual(chapters[1]["start_page"], 21)
        self.assertEqual(chapters[1]["end_page"], 40)
        self.assertEqual(chapters[2]["start_page"], 41)
        self.assertEqual(chapters[2]["end_page"], 45)

    def test_calculate_batches_concurrency_and_waves(self) -> None:
        """Verify batch grouping up to 80 workers and wave calculations."""
        # 3 chapters of 20 pages each (10 pairs each) -> 30 pairs <= 80 -> 1 batch, 1 wave
        chapters = [
            {"id": 1, "title": "Ch 1", "start_page": 1, "end_page": 20},
            {"id": 2, "title": "Ch 2", "start_page": 21, "end_page": 40},
            {"id": 3, "title": "Ch 3", "start_page": 41, "end_page": 60},
        ]
        batches, total_waves, time_min, time_max = calculate_batches(chapters, max_workers=80)
        self.assertEqual(len(batches), 1)
        self.assertEqual(batches[0]["total_pairs"], 30)
        self.assertEqual(total_waves, 1)
        self.assertEqual(time_min, 12)
        self.assertEqual(time_max, 15)

        # Single chapter with 180 pages (90 pairs > 80) -> isolated batch, ceil(90/80) = 2 waves
        large_chapter = [
            {"id": 1, "title": "Big Chapter", "start_page": 1, "end_page": 180}
        ]
        batches_lg, total_waves_lg, _, _ = calculate_batches(large_chapter, max_workers=80)
        self.assertEqual(len(batches_lg), 1)
        self.assertEqual(batches_lg[0]["waves"], 2)
        self.assertEqual(total_waves_lg, 2)

    def test_run_batch_planning_json_export(self) -> None:
        """Verify end-to-end plan generation and JSON report output."""
        pdf_path = self._create_blank_pdf("sample.pdf", num_pages=25)
        json_out = os.path.join(self.workspace, "report.json")

        plans, summary = run_batch_planning(pdf_path, json_path=json_out, quiet=True)
        self.assertEqual(len(plans), 1)
        self.assertEqual(summary["total_pages"], 25)
        self.assertEqual(summary["total_worker_pairs"], 13)
        self.assertTrue(os.path.exists(json_out))

        with open(json_out, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertIn("summary", data)
        self.assertIn("books", data)
        self.assertEqual(len(data["books"]), 1)

    def test_plan_manifest_and_json_input(self) -> None:
        """Verify batch planning directly from a manifest.json file."""
        manifest_data = {
            "total_pages": 60,
            "page_offset": 2,
            "chapters": [
                {"id": 1, "title": "Chương 1", "start_page": 1, "end_page": 20},
                {"id": 2, "title": "Chương 2", "start_page": 21, "end_page": 40},
                {"id": 3, "title": "Chương 3", "start_page": 41, "end_page": 60},
            ],
            "page_image_dir": "pages/",
        }
        manifest_path = os.path.join(self.workspace, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest_data, f)

        # Direct function test
        plan = plan_manifest(manifest_path)
        self.assertEqual(plan["total_pages"], 60)
        self.assertEqual(plan["worker_pairs"], 30)
        self.assertEqual(plan["chapters_count"], 3)
        self.assertEqual(plan["batches_count"], 1)

        # CLI pipeline test with JSON input
        plans, summary = run_batch_planning(manifest_path, quiet=True)
        self.assertEqual(len(plans), 1)
        self.assertEqual(summary["total_batches"], 1)
        self.assertEqual(summary["total_chapters"], 3)


if __name__ == "__main__":
    unittest.main()

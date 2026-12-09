#!/usr/bin/env python3
"""Adversarial stress test suite for ocr-vision-v2 scripts.

This module empirically challenges scripts/rasterize_pages.py and scripts/crop_assets.py
under hostile conditions, edge cases, invalid inputs, and real-world assets.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

import pymupdf
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL_PDF_PATH = r"~/Downloads\drive-download-20260908T061604Z-1-001\VƯƠNG HỔ ỨNG - LỤC HÀO CHIÊM NGHIỆM BÍ PHÁP (VER 1).pdf"


class TestRasterizePagesAdversarial(unittest.TestCase):
    """Adversarial stress testing for rasterize_pages.py."""

    def setUp(self) -> None:
        """Create temporary workspace."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = self.temp_dir.name
        self.script_path = os.path.join(REPO_ROOT, "scripts", "rasterize_pages.py")

    def tearDown(self) -> None:
        """Clean up temporary workspace."""
        self.temp_dir.cleanup()

    def _create_sample_pdf(self, filename: str, num_pages: int = 2, width: float = 595.0, height: float = 842.0) -> str:
        """Create a synthetic PDF document."""
        pdf_path = os.path.join(self.workspace, filename)
        doc = pymupdf.open()
        for idx in range(num_pages):
            page = doc.new_page(width=width, height=height)
            page.insert_text((50, 50), f"Test page {idx + 1}", fontsize=12)
        doc.save(pdf_path)
        doc.close()
        return pdf_path

    def _create_encrypted_pdf(self, filename: str, password: str = "adversarial_secret") -> str:
        """Create a password-encrypted PDF document."""
        pdf_path = os.path.join(self.workspace, filename)
        doc = pymupdf.open()
        page = doc.new_page(width=595.0, height=842.0)
        page.insert_text((50, 50), "Classified content", fontsize=14)
        doc.save(
            pdf_path,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw=password,
        )
        doc.close()
        return pdf_path

    def test_encrypted_pdf_rejection(self) -> None:
        """Test rasterizer rejects password-encrypted PDF with exit code 1."""
        encrypted_pdf = self._create_encrypted_pdf("locked.pdf")
        out_dir = os.path.join(self.workspace, "out_encrypted")

        result = subprocess.run(
            [sys.executable, self.script_path, encrypted_pdf, out_dir],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1, f"Expected returncode 1, got {result.returncode}. Stderr: {result.stderr}")
        self.assertIn("encrypted", result.stderr.lower())
        self.assertFalse(os.path.exists(os.path.join(out_dir, "pages")))

    def test_missing_pdf_rejection(self) -> None:
        """Test rasterizer rejects missing PDF file with exit code 1."""
        missing_pdf = os.path.join(self.workspace, "non_existent_file.pdf")
        out_dir = os.path.join(self.workspace, "out_missing")

        result = subprocess.run(
            [sys.executable, self.script_path, missing_pdf, out_dir],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1, f"Expected returncode 1, got {result.returncode}. Stderr: {result.stderr}")
        self.assertIn("not found", result.stderr.lower())

    def test_low_dpi_72(self) -> None:
        """Test rasterizer with low DPI = 72 produces exact 1.0 point-to-pixel ratio."""
        # 595.0 x 842.0 points -> at 72 DPI (72/72 = 1.0x), dimensions must be 595 x 842 px
        pdf_path = self._create_sample_pdf("low_dpi.pdf", num_pages=1, width=595.0, height=842.0)
        out_dir = os.path.join(self.workspace, "out_dpi_72")

        result = subprocess.run(
            [sys.executable, self.script_path, pdf_path, out_dir, "--dpi", "72"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, f"Failed with: {result.stderr}")

        img_path = os.path.join(out_dir, "pages", "page_0001.png")
        self.assertTrue(os.path.isfile(img_path))
        with Image.open(img_path) as img:
            self.assertEqual(img.size, (595, 842))

    def test_high_dpi_600_and_max_dim_clamping(self) -> None:
        """Test rasterizer at 600 DPI clamps dimension exceeding default max-dim 4096."""
        # 595.0 x 842.0 points at 600 DPI:
        # width = 595 * 600 / 72 = 4958.33 px
        # height = 842 * 600 / 72 = 7016.67 px
        # max dimension is 7016.67 > 4096.
        # Clamped scale ratio: 4096 / 7016.67.
        # Clamped height must be 4096 px.
        # Clamped width must be round(595 * (4096 / 842)) = 2895 px.
        pdf_path = self._create_sample_pdf("high_dpi.pdf", num_pages=1, width=595.0, height=842.0)
        out_dir = os.path.join(self.workspace, "out_dpi_600")

        result = subprocess.run(
            [sys.executable, self.script_path, pdf_path, out_dir, "--dpi", "600"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, f"Failed with: {result.stderr}")

        img_path = os.path.join(out_dir, "pages", "page_0001.png")
        self.assertTrue(os.path.isfile(img_path))
        with Image.open(img_path) as img:
            w, h = img.size
            self.assertLessEqual(max(w, h), 4096)
            self.assertEqual(h, 4096)
            self.assertAlmostEqual(w, 2895, delta=2)

    def test_custom_max_dim_clamping(self) -> None:
        """Test rasterizer clamps to a tight custom max-dim (1200 px) at 300 DPI."""
        # 595 x 842 at 300 DPI is 2479 x 3508 px > 1200 px.
        pdf_path = self._create_sample_pdf("custom_clamp.pdf", num_pages=1, width=595.0, height=842.0)
        out_dir = os.path.join(self.workspace, "out_custom_clamp")

        result = subprocess.run(
            [sys.executable, self.script_path, pdf_path, out_dir, "--dpi", "300", "--max-dim", "1200"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, f"Failed with: {result.stderr}")

        img_path = os.path.join(out_dir, "pages", "page_0001.png")
        with Image.open(img_path) as img:
            w, h = img.size
            self.assertLessEqual(max(w, h), 1200)
            self.assertEqual(h, 1200)

    def test_invalid_page_ranges(self) -> None:
        """Test rasterizer handles invalid page ranges properly."""
        pdf_path = self._create_sample_pdf("pages_range.pdf", num_pages=3)
        out_dir = os.path.join(self.workspace, "out_range")

        bad_ranges = ["0-2", "3-1", "1-10", "abc", "-1", "   ", ","]
        for bad_range in bad_ranges:
            result = subprocess.run(
                [sys.executable, self.script_path, pdf_path, out_dir, "--pages", bad_range],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1, f"Expected returncode 1 for range '{bad_range}', got {result.returncode}")

    def test_empty_string_page_range_behavior(self) -> None:
        """Observe that an explicit empty string '--pages \"\"' falls back to all pages."""
        pdf_path = self._create_sample_pdf("pages_empty_str.pdf", num_pages=3)
        out_dir = os.path.join(self.workspace, "out_empty_str")

        result = subprocess.run(
            [sys.executable, self.script_path, pdf_path, out_dir, "--pages", ""],
            capture_output=True,
            text=True,
        )
        # Because of 'if not pages_str:', empty string is treated as omitted/None, rendering all 3 pages.
        self.assertEqual(result.returncode, 0)
        pages_dir = os.path.join(out_dir, "pages")
        self.assertEqual(len(os.listdir(pages_dir)), 3)

    def test_real_book_pages_1_to_3(self) -> None:
        """Test rasterizer on real Vietnamese test book pages 1-3."""
        if not os.path.isfile(REAL_PDF_PATH):
            self.skipTest(f"Real test book PDF not found at {REAL_PDF_PATH}")

        out_dir = os.path.join(self.workspace, "out_real_book")
        t0 = time.perf_counter()
        result = subprocess.run(
            [sys.executable, self.script_path, REAL_PDF_PATH, out_dir, "--pages", "1-3", "--dpi", "300"],
            capture_output=True,
            text=True,
        )
        duration = time.perf_counter() - t0

        self.assertEqual(result.returncode, 0, f"Rasterizing real PDF failed: {result.stderr}")

        pages_dir = os.path.join(out_dir, "pages")
        self.assertTrue(os.path.isdir(pages_dir))

        expected_pages = ["page_0001.png", "page_0002.png", "page_0003.png"]
        for p in expected_pages:
            full_p = os.path.join(pages_dir, p)
            self.assertTrue(os.path.isfile(full_p), f"Missing expected page image: {p}")
            with Image.open(full_p) as img:
                w, h = img.size
                self.assertGreater(w, 500)
                self.assertGreater(h, 500)
                self.assertLessEqual(max(w, h), 4096)
                # Verify file size > 50KB (real scanned image content)
                file_size = os.path.getsize(full_p)
                self.assertGreater(file_size, 50000, f"File {p} suspiciously small: {file_size} bytes")

        print(f"\n[BENCHMARK] Real book pages 1-3 rasterized in {duration:.2f}s")


class TestCropAssetsAdversarial(unittest.TestCase):
    """Adversarial stress testing for crop_assets.py."""

    def setUp(self) -> None:
        """Create temporary workspace."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = self.temp_dir.name
        self.script_path = os.path.join(REPO_ROOT, "scripts", "crop_assets.py")
        self.results_dir = os.path.join(self.workspace, "page_results")
        self.pages_dir = os.path.join(self.workspace, "pages")
        self.output_dir = os.path.join(self.workspace, "output")
        os.makedirs(self.results_dir)
        os.makedirs(self.pages_dir)

    def tearDown(self) -> None:
        """Clean up temporary workspace."""
        self.temp_dir.cleanup()

    def _create_synthetic_page_png(self, filename: str = "page_0001.png", size: tuple[int, int] = (1000, 1000)) -> str:
        """Create a synthetic PNG image."""
        img_path = os.path.join(self.pages_dir, filename)
        img = Image.new("RGB", size, color=(240, 240, 240))
        img.save(img_path)
        return img_path

    def _write_page_json(self, filename: str, data: dict) -> str:
        """Write a page result JSON file."""
        json_path = os.path.join(self.results_dir, filename)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        return json_path

    def test_out_of_bounds_bounding_box_clamping(self) -> None:
        """Test bounding boxes outside [0, 1000] are clamped to image bounds without crashing."""
        self._create_synthetic_page_png("page_0001.png", size=(800, 1200))
        # Negative coords and coords > 1000
        json_data = {
            "page": 1,
            "markdown": "# Page 1 content",
            "images": [
                {
                    "filename": "page_0001_img_01.png",
                    "box_2d": [-50, -100, 1500, 2000],
                    "caption": "Wild out of bounds box",
                }
            ],
        }
        self._write_page_json("page_0001.json", json_data)

        result = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir", self.results_dir,
                "--pages-dir", self.pages_dir,
                "--output-dir", self.output_dir,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, f"Failed with: {result.stderr}")

        # Cropped asset must exist and its size must equal the clamped full canvas (800, 1200)
        cropped_path = os.path.join(self.output_dir, "assets", "page_0001_img_01.png")
        self.assertTrue(os.path.isfile(cropped_path))
        with Image.open(cropped_path) as img:
            self.assertEqual(img.size, (800, 1200))

    def test_degenerate_boxes_skipped_without_crash(self) -> None:
        """Test degenerate boxes (zero area or inverted) are skipped without crashing."""
        self._create_synthetic_page_png("page_0002.png", size=(1000, 1000))
        json_data = {
            "page": 2,
            "markdown": "# Page 2 content",
            "images": [
                {
                    "filename": "page_0002_img_zero.png",
                    "box_2d": [500, 500, 500, 500],
                    "caption": "Zero area box",
                },
                {
                    "filename": "page_0002_img_inverted.png",
                    "box_2d": [600, 600, 400, 400],
                    "caption": "Inverted coordinates box",
                },
                {
                    "filename": "page_0002_img_valid.png",
                    "box_2d": [100, 100, 300, 300],
                    "caption": "Valid box alongside degenerates",
                },
            ],
        }
        self._write_page_json("page_0002.json", json_data)

        result = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir", self.results_dir,
                "--pages-dir", self.pages_dir,
                "--output-dir", self.output_dir,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, f"Failed with: {result.stderr}")
        self.assertIn("Warning: Non-positive crop area", result.stderr)

        assets_dir = os.path.join(self.output_dir, "assets")
        self.assertFalse(os.path.exists(os.path.join(assets_dir, "page_0002_img_zero.png")))
        self.assertFalse(os.path.exists(os.path.join(assets_dir, "page_0002_img_inverted.png")))
        # Valid asset must still be produced
        self.assertTrue(os.path.isfile(os.path.join(assets_dir, "page_0002_img_valid.png")))

    def test_missing_directories_error_exit(self) -> None:
        """Test missing results-dir or pages-dir exits with code 1."""
        nonexistent_dir = os.path.join(self.workspace, "does_not_exist")

        # Missing results-dir
        result1 = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir", nonexistent_dir,
                "--pages-dir", self.pages_dir,
                "--output-dir", self.output_dir,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result1.returncode, 1)
        self.assertIn("not found", result1.stderr.lower())

        # Missing pages-dir
        result2 = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir", self.results_dir,
                "--pages-dir", nonexistent_dir,
                "--output-dir", self.output_dir,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result2.returncode, 1)
        self.assertIn("not found", result2.stderr.lower())

    def test_missing_source_png_error_exit(self) -> None:
        """Test missing source PNG for an image entry causes error exit code 1."""
        # JSON references page 3, but page_0003.png is not in pages_dir
        json_data = {
            "page": 3,
            "markdown": "# Page 3",
            "images": [
                {
                    "filename": "page_0003_img_01.png",
                    "box_2d": [100, 100, 300, 300],
                    "caption": "Orphan asset",
                }
            ],
        }
        self._write_page_json("page_0003.json", json_data)

        result = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir", self.results_dir,
                "--pages-dir", self.pages_dir,
                "--output-dir", self.output_dir,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("not found in", result.stderr.lower())

    def test_path_traversal_sanitization(self) -> None:
        """Test malicious filename in JSON entry is constrained to assets folder."""
        self._create_synthetic_page_png("page_0004.png", size=(1000, 1000))
        json_data = {
            "page": 4,
            "markdown": "# Page 4",
            "images": [
                {
                    "filename": "../../traversal_attack.png",
                    "box_2d": [100, 100, 200, 200],
                    "caption": "Malicious path attempt",
                }
            ],
        }
        self._write_page_json("page_0004.json", json_data)

        result = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir", self.results_dir,
                "--pages-dir", self.pages_dir,
                "--output-dir", self.output_dir,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        # Verify file was NOT written outside assets
        self.assertFalse(os.path.exists(os.path.join(self.workspace, "traversal_attack.png")))
        self.assertTrue(os.path.isfile(os.path.join(self.output_dir, "assets", "traversal_attack.png")))

    def test_malformed_json_syntax_error_exit(self) -> None:
        """Test corrupt JSON syntax causes exit code 1."""
        corrupt_json = os.path.join(self.results_dir, "page_0005.json")
        with open(corrupt_json, "w", encoding="utf-8") as f:
            f.write("{\"incomplete_json\": [")

        result = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir", self.results_dir,
                "--pages-dir", self.pages_dir,
                "--output-dir", self.output_dir,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("failed to read json", result.stderr.lower())


if __name__ == "__main__":
    unittest.main()

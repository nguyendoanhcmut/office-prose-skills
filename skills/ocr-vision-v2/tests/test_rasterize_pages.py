#!/usr/bin/env python3
"""Unit and boundary tests for scripts/rasterize_pages.py."""

import gc
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import pymupdf
from PIL import Image

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.rasterize_pages import parse_pages_arg, rasterize_pages


class TestRasterizePages(unittest.TestCase):
    """Test suite for PDF rasterization and memory protection."""

    def setUp(self) -> None:
        """Create temporary workspace for test execution."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = self.temp_dir.name
        self.script_path = os.path.join(REPO_ROOT, "scripts", "rasterize_pages.py")

    def tearDown(self) -> None:
        """Clean up temporary workspace."""
        self.temp_dir.cleanup()

    def _create_sample_pdf(
        self,
        filename: str,
        num_pages: int = 3,
        width: float = 595.0,
        height: float = 842.0,
    ) -> str:
        """Create a synthetic unencrypted PDF file."""
        pdf_path = os.path.join(self.workspace, filename)
        doc = pymupdf.open()
        for idx in range(num_pages):
            page = doc.new_page(width=width, height=height)
            rect = pymupdf.Rect(50, 50, 200, 200)
            page.draw_rect(rect, color=(0, 0, 1), fill=(1, 1, 0))
            page.insert_text((72, 72), f"Trang {idx + 1}: Chữ tiếng Việt có dấu", fontsize=12)
        doc.save(pdf_path)
        doc.close()
        return pdf_path

    def _create_encrypted_pdf(self, filename: str, password: str = "secret") -> str:
        """Create a synthetic password-encrypted PDF file."""
        pdf_path = os.path.join(self.workspace, filename)
        doc = pymupdf.open()
        page = doc.new_page(width=595.0, height=842.0)
        page.insert_text((72, 72), "Tài liệu bảo mật", fontsize=12)
        doc.save(
            pdf_path,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw=password,
        )
        doc.close()
        return pdf_path

    def test_standard_rasterization(self) -> None:
        """Test standard rasterization produces 300 DPI PNG images for all pages."""
        pdf_path = self._create_sample_pdf("standard.pdf", num_pages=3)
        output_dir = os.path.join(self.workspace, "standard_output")

        exit_code = rasterize_pages(input_pdf=pdf_path, output_dir=output_dir, dpi=300.0)
        self.assertEqual(exit_code, 0)

        pages_dir = os.path.join(output_dir, "pages")
        self.assertTrue(os.path.isdir(pages_dir))

        expected_files = ["page_0001.png", "page_0002.png", "page_0003.png"]
        for expected in expected_files:
            target = os.path.join(pages_dir, expected)
            self.assertTrue(os.path.isfile(target), f"Missing expected output: {expected}")

    def test_300_dpi_dimensions(self) -> None:
        """Test rasterized image dimensions match 300 DPI calculation (scale factor 300/72)."""
        # A4: 595 x 842 points. At 300 DPI, width ~ 2479 px, height ~ 3508 px.
        pdf_path = self._create_sample_pdf("dpi_test.pdf", num_pages=1, width=595.0, height=842.0)
        output_dir = os.path.join(self.workspace, "dpi_output")

        exit_code = rasterize_pages(input_pdf=pdf_path, output_dir=output_dir, dpi=300.0)
        self.assertEqual(exit_code, 0)

        img_path = os.path.join(output_dir, "pages", "page_0001.png")
        with Image.open(img_path) as img:
            w, h = img.size
            # 595 * 300 / 72 = 2479.16; 842 * 300 / 72 = 3508.33
            self.assertAlmostEqual(w, 2479, delta=2)
            self.assertAlmostEqual(h, 3508, delta=2)

    def test_dimension_clamping(self) -> None:
        """Test dimension clamping when rendered dimensions exceed max_dim."""
        # Page size: 2000 x 2000 points. At 300 DPI, 2000 * 300 / 72 = 8333 px > 4096 px.
        pdf_path = self._create_sample_pdf("huge_page.pdf", num_pages=1, width=2000.0, height=2000.0)
        output_dir = os.path.join(self.workspace, "huge_output")

        exit_code = rasterize_pages(
            input_pdf=pdf_path,
            output_dir=output_dir,
            dpi=300.0,
            max_dim=4096,
        )
        self.assertEqual(exit_code, 0)

        img_path = os.path.join(output_dir, "pages", "page_0001.png")
        with Image.open(img_path) as img:
            w, h = img.size
            self.assertLessEqual(max(w, h), 4096)
            self.assertEqual(max(w, h), 4096)

    def test_memory_management_calls(self) -> None:
        """Test store_shrink and gc.collect are invoked per rendered page."""
        pdf_path = self._create_sample_pdf("memory_test.pdf", num_pages=3)
        output_dir = os.path.join(self.workspace, "mem_output")

        with patch("pymupdf.TOOLS.store_shrink") as mock_shrink, patch("gc.collect") as mock_gc:
            exit_code = rasterize_pages(input_pdf=pdf_path, output_dir=output_dir, dpi=100.0)
            self.assertEqual(exit_code, 0)
            self.assertEqual(mock_shrink.call_count, 3)
            self.assertGreaterEqual(mock_gc.call_count, 3)

    def test_encryption_check(self) -> None:
        """Test encrypted PDF causes script to exit with error code 1."""
        pdf_path = self._create_encrypted_pdf("protected.pdf", password="secret_pass")
        output_dir = os.path.join(self.workspace, "enc_output")

        exit_code = rasterize_pages(input_pdf=pdf_path, output_dir=output_dir)
        self.assertEqual(exit_code, 1)

        # Confirm via CLI subprocess execution
        proc = subprocess.run(
            [sys.executable, self.script_path, pdf_path, output_dir],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("encrypted", proc.stderr.lower())

    def test_missing_input_file(self) -> None:
        """Test nonexistent input file causes script to exit with error code 1."""
        nonexistent = os.path.join(self.workspace, "does_not_exist.pdf")
        output_dir = os.path.join(self.workspace, "missing_output")

        exit_code = rasterize_pages(input_pdf=nonexistent, output_dir=output_dir)
        self.assertEqual(exit_code, 1)

        proc = subprocess.run(
            [sys.executable, self.script_path, nonexistent, output_dir],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not found", proc.stderr.lower())

    def test_page_range_filtering(self) -> None:
        """Test page filtering with --pages parameter."""
        pdf_path = self._create_sample_pdf("multipage.pdf", num_pages=5)
        output_dir = os.path.join(self.workspace, "range_output")

        # Test selecting pages 2 and 4
        exit_code = rasterize_pages(
            input_pdf=pdf_path,
            output_dir=output_dir,
            pages_arg="2,4",
        )
        self.assertEqual(exit_code, 0)

        pages_dir = os.path.join(output_dir, "pages")
        self.assertTrue(os.path.isfile(os.path.join(pages_dir, "page_0002.png")))
        self.assertTrue(os.path.isfile(os.path.join(pages_dir, "page_0004.png")))
        self.assertFalse(os.path.isfile(os.path.join(pages_dir, "page_0001.png")))
        self.assertFalse(os.path.isfile(os.path.join(pages_dir, "page_0003.png")))

    def test_parse_pages_arg_edge_cases(self) -> None:
        """Test parse_pages_arg with valid and invalid range expressions."""
        self.assertEqual(parse_pages_arg("1-3", total_pages=5), [1, 2, 3])
        self.assertEqual(parse_pages_arg("2,4-5", total_pages=5), [2, 4, 5])
        self.assertEqual(parse_pages_arg(None, total_pages=3), [1, 2, 3])

        # Invalid bounds: start > end
        with self.assertRaises(ValueError):
            parse_pages_arg("4-2", total_pages=5)

        # Out of bounds page number
        with self.assertRaises(ValueError):
            parse_pages_arg("10", total_pages=5)

        # Malformed format
        with self.assertRaises(ValueError):
            parse_pages_arg("1-2-3", total_pages=5)

    def test_cli_positional_and_flag_invocation(self) -> None:
        """Test CLI execution using both positional arguments and named flags."""
        pdf_path = self._create_sample_pdf("cli_test.pdf", num_pages=2)

        # Positional arguments
        out_pos = os.path.join(self.workspace, "out_pos")
        proc_pos = subprocess.run(
            [sys.executable, self.script_path, pdf_path, out_pos],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_pos.returncode, 0)
        self.assertTrue(os.path.isfile(os.path.join(out_pos, "pages", "page_0001.png")))

        # Named flags
        out_flags = os.path.join(self.workspace, "out_flags")
        proc_flags = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--input-pdf",
                pdf_path,
                "--output-dir",
                out_flags,
                "--dpi",
                "150",
                "--max-dim",
                "2048",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_flags.returncode, 0)
        self.assertTrue(os.path.isfile(os.path.join(out_flags, "pages", "page_0001.png")))


if __name__ == "__main__":
    unittest.main()

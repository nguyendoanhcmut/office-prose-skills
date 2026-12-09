"""Automated test suite for office-pdf pdf_tool.py."""

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

import pymupdf

# Paths
TOOL_SCRIPT = Path(__file__).resolve().parent / "pdf_tool.py"
TMP_DIR = Path(__file__).resolve().parent / "_test_tmp"


class TestPdfTool(unittest.TestCase):
    """Test cases for PDF CLI tool."""

    @classmethod
    def setUpClass(cls):
        TMP_DIR.mkdir(parents=True, exist_ok=True)

        cls.sample_pdf = TMP_DIR / "sample.pdf"
        cls.encrypted_pdf = TMP_DIR / "encrypted.pdf"
        cls.part1_pdf = TMP_DIR / "part1.pdf"
        cls.part2_pdf = TMP_DIR / "part2.pdf"

        # Build sample 3-page PDF
        doc = pymupdf.open()
        p1 = doc.new_page()
        p1.insert_text((50, 72), "Title: Sample Document\nPage 1 Header\nIntroduction to PDF tools.")
        p2 = doc.new_page()
        p2.insert_text((50, 72), "Page 2 Content\nData tables and performance metrics.")
        p3 = doc.new_page()
        p3.insert_text((50, 72), "Page 3 Conclusion\nFinal remarks and summary.")
        doc.save(str(cls.sample_pdf))
        doc.close()

        # Build encrypted PDF with password 'secret'
        enc_doc = pymupdf.open()
        ep1 = enc_doc.new_page()
        ep1.insert_text((50, 72), "Confidential internal report.\nClassified contents.")
        enc_doc.save(
            str(cls.encrypted_pdf),
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw="secret",
            owner_pw="adminpass",
        )
        enc_doc.close()

        # Build part1 (2 pages)
        d1 = pymupdf.open()
        d1.new_page().insert_text((50, 72), "Part 1 Page 1")
        d1.new_page().insert_text((50, 72), "Part 1 Page 2")
        d1.save(str(cls.part1_pdf))
        d1.close()

        # Build part2 (2 pages)
        d2 = pymupdf.open()
        d2.new_page().insert_text((50, 72), "Part 2 Page 1")
        d2.new_page().insert_text((50, 72), "Part 2 Page 2")
        d2.save(str(cls.part2_pdf))
        d2.close()

    @classmethod
    def tearDownClass(cls):
        if TMP_DIR.exists():
            shutil.rmtree(TMP_DIR, ignore_errors=True)

    def run_tool(self, *args) -> subprocess.CompletedProcess:
        """Helper to invoke pdf_tool.py CLI."""
        cmd = [sys.executable, str(TOOL_SCRIPT)] + list(args)
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")

    def test_help(self):
        """Test help output lists supported commands."""
        res = self.run_tool("--help")
        self.assertEqual(res.returncode, 0)
        self.assertIn("read", res.stdout)
        self.assertIn("info", res.stdout)
        self.assertIn("merge", res.stdout)
        self.assertIn("split", res.stdout)
        self.assertIn("rotate", res.stdout)
        self.assertIn("watermark", res.stdout)
        self.assertIn("render", res.stdout)
        self.assertIn("create", res.stdout)

    def test_info_page1_has_text(self):
        """Verify info reports page-1 extractable text presence in text and JSON modes."""
        res_txt = self.run_tool("info", str(self.sample_pdf))
        self.assertEqual(res_txt.returncode, 0, msg=f"Error: {res_txt.stderr}")
        self.assertIn("Page 1 Has Text: True", res_txt.stdout)

        res_json = self.run_tool("info", str(self.sample_pdf), "--json")
        self.assertEqual(res_json.returncode, 0, msg=f"Error: {res_json.stderr}")
        self.assertIs(json.loads(res_json.stdout)["page1_has_text"], True)

        blank_pdf = TMP_DIR / "blank.pdf"
        blank_doc = pymupdf.open()
        blank_doc.new_page()
        blank_doc.save(str(blank_pdf))
        blank_doc.close()

        res_blank = self.run_tool("info", str(blank_pdf), "--json")
        self.assertEqual(res_blank.returncode, 0, msg=f"Error: {res_blank.stderr}")
        self.assertIs(json.loads(res_blank.stdout)["page1_has_text"], False)

    def test_info_text(self):
        """Verify info command outputs text summary."""
        res = self.run_tool("info", str(self.sample_pdf))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Total Pages: 3", res.stdout)
        self.assertIn("Encrypted: False", res.stdout)
        self.assertIn("Page 1 Dimensions:", res.stdout)

    def test_info_json(self):
        """Verify info command outputs valid JSON structure."""
        res = self.run_tool("info", str(self.sample_pdf), "--json")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        data = json.loads(res.stdout)
        self.assertEqual(data["page_count"], 3)
        self.assertFalse(data["is_encrypted"])
        self.assertEqual(len(data["pages_summary"]), 3)
        self.assertGreater(data["pages_summary"][0]["width"], 0)

    def test_info_encrypted_without_password(self):
        """Verify info on encrypted file flags encryption without throwing error."""
        res = self.run_tool("info", str(self.encrypted_pdf), "--json")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        data = json.loads(res.stdout)
        self.assertTrue(data["is_encrypted"])
        self.assertEqual(data["page_count"], 1)
        self.assertEqual(len(data["pages_summary"]), 0)

    def test_info_encrypted_with_password(self):
        """Verify info on encrypted file extracts dimensions when password provided."""
        res = self.run_tool("info", str(self.encrypted_pdf), "--password", "secret", "--json")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        data = json.loads(res.stdout)
        self.assertTrue(data["is_encrypted"])
        self.assertEqual(len(data["pages_summary"]), 1)

    def test_read_basic(self):
        """Verify read command extracts Markdown text."""
        res = self.run_tool("read", str(self.sample_pdf))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Sample Document", res.stdout)

    def test_read_pages(self):
        """Verify read command with --pages extracts only requested pages."""
        res = self.run_tool("read", str(self.sample_pdf), "--pages", "1-2")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Sample Document", res.stdout)
        self.assertIn("Page 2 Content", res.stdout)
        self.assertNotIn("Page 3 Conclusion", res.stdout)

    def test_read_head(self):
        """Verify read command with --head restricts line count."""
        res = self.run_tool("read", str(self.sample_pdf), "--head", "2")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        lines = [line for line in res.stdout.splitlines() if line.strip()]
        self.assertLessEqual(len(lines), 5)

    def test_read_password(self):
        """Verify read command with --password unlocks encrypted file."""
        res = self.run_tool("read", str(self.encrypted_pdf), "--password", "secret")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Confidential internal report", res.stdout)

    def test_merge(self):
        """Verify merge combines input PDF files."""
        out_pdf = TMP_DIR / "merged_output.pdf"
        res = self.run_tool("merge", "--output", str(out_pdf), str(self.part1_pdf), str(self.part2_pdf))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pdf.is_file())
        doc = pymupdf.open(str(out_pdf))
        self.assertEqual(doc.page_count, 4)
        doc.close()

    def test_split(self):
        """Verify split extracts specific pages to a new PDF."""
        out_pdf = TMP_DIR / "split_output.pdf"
        res = self.run_tool("split", str(self.sample_pdf), "--pages", "1-2", "--output", str(out_pdf))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pdf.is_file())
        doc = pymupdf.open(str(out_pdf))
        self.assertEqual(doc.page_count, 2)
        doc.close()

    def test_split_inplace(self):
        """Verify split overwrites source PDF safely without Windows file locks."""
        inplace_pdf = TMP_DIR / "inplace_split.pdf"
        doc = pymupdf.open()
        for i in range(3):
            doc.new_page().insert_text((50, 72), f"Inplace page {i + 1}")
        doc.save(str(inplace_pdf))
        doc.close()

        res = self.run_tool("split", str(inplace_pdf), "--pages", "1", "--output", str(inplace_pdf))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        doc = pymupdf.open(str(inplace_pdf))
        self.assertEqual(doc.page_count, 1)
        doc.close()

    def test_split_omit_output_inplace(self):
        """Verify split overwrites source PDF in place when --output is omitted."""
        inplace_pdf = TMP_DIR / "inplace_split_no_flag.pdf"
        doc = pymupdf.open()
        for i in range(3):
            doc.new_page().insert_text((50, 72), f"Inplace page {i + 1}")
        doc.save(str(inplace_pdf))
        doc.close()

        res = self.run_tool("split", str(inplace_pdf), "--pages", "1-2")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        doc = pymupdf.open(str(inplace_pdf))
        self.assertEqual(doc.page_count, 2)
        doc.close()

    def test_render_output_dir(self):
        """Verify render accepts --output-dir and writes page_001.png files."""
        out_dir = TMP_DIR / "rendered_dir"
        res = self.run_tool(
            "render", str(self.sample_pdf), "--output-dir", str(out_dir), "--pages", "1,3", "--dpi", "120"
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        p1 = out_dir / "page_001.png"
        p3 = out_dir / "page_003.png"
        self.assertTrue(p1.is_file() and p1.stat().st_size > 0)
        self.assertTrue(p3.is_file() and p3.stat().st_size > 0)
        self.assertFalse((out_dir / "page_002.png").exists())

    def test_render_output_alias(self):
        """Verify render also accepts --output as an alias for --output-dir."""
        out_dir = TMP_DIR / "rendered_alias"
        res = self.run_tool("render", str(self.sample_pdf), "--output", str(out_dir), "--pages", "2")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        p2 = out_dir / "page_002.png"
        self.assertTrue(p2.is_file() and p2.stat().st_size > 0)

    def test_rotate(self):
        """Verify rotate alters page rotation angle."""
        out_pdf = TMP_DIR / "rotated_output.pdf"
        res = self.run_tool("rotate", str(self.sample_pdf), "--angle", "90", "--pages", "1", "--output", str(out_pdf))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pdf.is_file())
        doc = pymupdf.open(str(out_pdf))
        self.assertEqual(doc[0].rotation, 90)
        self.assertEqual(doc[1].rotation, 0)
        doc.close()

    def test_rotate_inplace(self):
        """Verify rotate modifies PDF in-place when output is omitted."""
        inplace_pdf = TMP_DIR / "inplace_rotate.pdf"
        doc = pymupdf.open()
        doc.new_page().insert_text((50, 72), "Rotate in place")
        doc.save(str(inplace_pdf))
        doc.close()

        res = self.run_tool("rotate", str(inplace_pdf), "--angle", "180")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        doc = pymupdf.open(str(inplace_pdf))
        self.assertEqual(doc[0].rotation, 180)
        doc.close()

    def test_watermark(self):
        """Verify watermark applies text overlay to document pages."""
        out_pdf = TMP_DIR / "watermark_output.pdf"
        res = self.run_tool("watermark", str(self.sample_pdf), "--text", "CONFIDENTIAL", "--output", str(out_pdf))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pdf.is_file())
        doc = pymupdf.open(str(out_pdf))
        self.assertIn("CONFIDENTIAL", doc[0].get_text())
        doc.close()

    def test_create_typst_code(self):
        """Verify create compiles Typst source markup into PDF."""
        out_pdf = TMP_DIR / "typst_output.pdf"
        code = "= Test Report\nThis document is generated by Typst."
        res = self.run_tool("create", "--output", str(out_pdf), "--code", code)
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pdf.is_file())
        doc = pymupdf.open(str(out_pdf))
        self.assertGreater(doc.page_count, 0)
        doc.close()

    def test_create_typst_input_file(self):
        """Verify create compiles Typst file into PDF."""
        typ_file = TMP_DIR / "source.typ"
        typ_file.write_text("= From Source File\nCompiled from file.", encoding="utf-8")
        out_pdf = TMP_DIR / "from_file.pdf"
        res = self.run_tool("create", "--output", str(out_pdf), "--input", str(typ_file))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pdf.is_file())

    def test_missing_file_error(self):
        """Verify error handling on nonexistent file."""
        res = self.run_tool("info", "nonexistent_file_9999.pdf")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error: File not found", res.stderr)

    def test_read_missing_file(self):
        """Verify error handling on missing file during read."""
        res = self.run_tool("read", "nonexistent_file_9999.pdf")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error: File not found", res.stderr)

    def test_bad_page_spec_split(self):
        """Verify error handling on out-of-range or invalid page specification in split."""
        out_pdf = TMP_DIR / "bad_split.pdf"
        res = self.run_tool("split", str(self.sample_pdf), "--pages", "99-100", "--output", str(out_pdf))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error: No valid pages selected", res.stderr)

    def test_bad_page_spec_read(self):
        """Verify error handling on invalid page spec in read."""
        res = self.run_tool("read", str(self.sample_pdf), "--pages", "invalid-range")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error: No valid pages selected", res.stderr)

    def test_wrong_password(self):
        """Verify error handling when incorrect password is provided."""
        res = self.run_tool("read", str(self.encrypted_pdf), "--password", "wrongpass")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error: Incorrect password", res.stderr)

    def test_unauthenticated_encrypted_read(self):
        """Verify error handling when accessing encrypted file without password."""
        res = self.run_tool("read", str(self.encrypted_pdf))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error: File is password-protected", res.stderr)

    def test_merge_insufficient_inputs(self):
        """Verify error handling when fewer than two files are provided for merge."""
        out_pdf = TMP_DIR / "bad_merge.pdf"
        res = self.run_tool("merge", "--output", str(out_pdf), str(self.part1_pdf))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error: Specify at least two input PDF files", res.stderr)


if __name__ == "__main__":
    unittest.main()

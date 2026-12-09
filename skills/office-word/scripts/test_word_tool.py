"""Automated test suite for office-word word_tool.py."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import docx
from docx.shared import Pt, RGBColor

TOOL_SCRIPT = Path(__file__).resolve().parent / "word_tool.py"
TMP_DIR = Path(__file__).resolve().parent / "_test_tmp"


class TestWordTool(unittest.TestCase):
    """Test cases for Word CLI tool."""

    @classmethod
    def setUpClass(cls):
        TMP_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        if TMP_DIR.exists():
            for item in TMP_DIR.glob("**/*"):
                if item.is_file():
                    try:
                        item.unlink()
                    except Exception:
                        pass
            for item in sorted(TMP_DIR.glob("**/*"), reverse=True):
                if item.is_dir():
                    try:
                        item.rmdir()
                    except Exception:
                        pass
            try:
                TMP_DIR.rmdir()
            except Exception:
                pass

    def run_tool(self, *args) -> subprocess.CompletedProcess:
        """Helper to invoke word_tool.py CLI."""
        cmd = [sys.executable, str(TOOL_SCRIPT)] + list(args)
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")

    def test_help(self):
        """Test help output."""
        res = self.run_tool("--help")
        self.assertEqual(res.returncode, 0)
        self.assertIn("word_tool", res.stdout)
        self.assertIn("read", res.stdout)
        self.assertIn("create", res.stdout)
        self.assertIn("info", res.stdout)
        self.assertIn("replace", res.stdout)

    def test_read_default_token_guard(self):
        """Test default 200-line truncation guard."""
        doc_path = TMP_DIR / "guard_test.docx"
        doc = docx.Document()
        for i in range(250):
            doc.add_paragraph(f"Line {i + 1}: Sample paragraph content to fill lines.")
        doc.save(doc_path)

        res = self.run_tool("read", str(doc_path))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("[Output truncated at 200 lines. Use --all for full document or --head N to adjust.]", res.stdout)
        self.assertIn("Line 1:", res.stdout)

    def test_read_head(self):
        """Test --head N flag limits output lines."""
        doc_path = TMP_DIR / "guard_test.docx"
        if not doc_path.exists():
            self.test_read_default_token_guard()

        res = self.run_tool("read", str(doc_path), "--head", "40")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("[Output truncated at 40 lines. Use --all for full document or --head N to adjust.]", res.stdout)

    def test_read_all(self):
        """Test --all flag disables line truncation."""
        doc_path = TMP_DIR / "guard_test.docx"
        if not doc_path.exists():
            self.test_read_default_token_guard()

        res = self.run_tool("read", str(doc_path), "--all")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertNotIn("[Output truncated", res.stdout)
        self.assertIn("Line 250:", res.stdout)

    def test_read_headers_and_footers(self):
        """Test header and footer extraction."""
        doc_path = TMP_DIR / "hf_test.docx"
        doc = docx.Document()
        section = doc.sections[0]
        section.header.paragraphs[0].text = "Document Header Confidential"
        section.footer.paragraphs[0].text = "Page Footer Note"
        doc.add_paragraph("Main document body text.")
        doc.save(doc_path)

        res = self.run_tool("read", str(doc_path))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Document Header Confidential", res.stdout)
        self.assertIn("**Header**:", res.stdout)
        self.assertIn("Page Footer Note", res.stdout)
        self.assertIn("**Footer**:", res.stdout)
        self.assertIn("Main document body text.", res.stdout)

    def test_read_nested_tables(self):
        """Test extraction of nested tables."""
        doc_path = TMP_DIR / "nested_tbl_test.docx"
        doc = docx.Document()
        tbl = doc.add_table(1, 1)
        cell = tbl.cell(0, 0)
        cell.paragraphs[0].text = "Outer Cell Text"
        nested = cell.add_table(1, 1)
        nested.cell(0, 0).paragraphs[0].text = "Inner Nested Cell Text"
        doc.save(doc_path)

        res = self.run_tool("read", str(doc_path))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Outer Cell Text", res.stdout)
        self.assertIn("Inner Nested Cell Text", res.stdout)

    def test_read_format_text(self):
        """Test reading document as plain text."""
        doc_path = TMP_DIR / "text_format_test.docx"
        doc = docx.Document()
        doc.add_paragraph("Plain body text line.")
        tbl = doc.add_table(1, 2)
        tbl.cell(0, 0).text = "Col A"
        tbl.cell(0, 1).text = "Col B"
        doc.save(doc_path)

        res = self.run_tool("read", str(doc_path), "--format", "text")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Plain body text line.", res.stdout)
        self.assertIn("Col A\tCol B", res.stdout)

    def test_info_command_text(self):
        """Test info command text summary."""
        doc_path = TMP_DIR / "info_test.docx"
        doc = docx.Document()
        doc.core_properties.title = "Quarterly Report"
        doc.core_properties.author = "Finance Team"
        doc.add_paragraph("Summary paragraph one.")
        doc.add_paragraph("Summary paragraph two.")
        tbl = doc.add_table(1, 1)
        tbl.cell(0, 0).text = "Table data"
        doc.sections[0].header.paragraphs[0].text = "Header text"
        doc.save(doc_path)

        res = self.run_tool("info", str(doc_path))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("File:", res.stdout)
        self.assertIn("Sections: 1", res.stdout)
        self.assertIn("Headers: 1", res.stdout)
        self.assertIn("Tables: 1", res.stdout)
        self.assertIn("Title: Quarterly Report", res.stdout)
        self.assertIn("Author: Finance Team", res.stdout)

    def test_info_command_json(self):
        """Test info command JSON output."""
        doc_path = TMP_DIR / "info_test.docx"
        if not doc_path.exists():
            self.test_info_command_text()

        res = self.run_tool("info", str(doc_path), "--json")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        data = json.loads(res.stdout)
        self.assertEqual(data["title"], "Quarterly Report")
        self.assertEqual(data["author"], "Finance Team")
        self.assertEqual(data["sections"], 1)
        self.assertEqual(data["tables"], 1)
        self.assertEqual(data["headers"], 1)
        self.assertIn("paragraphs", data)
        self.assertIn("size_kb", data)
        self.assertGreater(data["estimated_words"], 0)

    def test_create_from_inline_markdown(self):
        """Test creating document from inline markdown."""
        out_docx = TMP_DIR / "inline_create.docx"
        md_text = "# Project Alpha\n\n- Milestone 1\n- Milestone 2"

        res = self.run_tool("create", str(out_docx), "--markdown", md_text)
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_docx.is_file())

        created_doc = docx.Document(out_docx)
        paras = {p.text: p.style.name for p in created_doc.paragraphs if p.text.strip()}
        self.assertIn("Project Alpha", paras)
        self.assertTrue(paras["Project Alpha"].startswith("Heading"), msg=paras)
        self.assertIn("Milestone 1", paras)
        self.assertIn("Milestone 2", paras)

    def test_create_from_file(self):
        """Test creating document from markdown file."""
        md_file = TMP_DIR / "draft_input.md"
        md_file.write_text("# From File Title\n\nBody paragraph from file.\n- Bullet point", encoding="utf-8")
        out_docx = TMP_DIR / "from_file_create.docx"

        res = self.run_tool("create", str(out_docx), "--markdown", str(md_file))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_docx.is_file())

        created_doc = docx.Document(out_docx)
        full_text = " ".join(p.text for p in created_doc.paragraphs)
        self.assertIn("From File Title", full_text)
        self.assertIn("Body paragraph from file.", full_text)

    def test_create_with_reference_doc(self):
        """Test creating document with reference docx styling."""
        ref_docx = TMP_DIR / "styles_ref.docx"
        ref_doc = docx.Document()
        ref_doc.save(ref_docx)

        out_docx = TMP_DIR / "ref_styled_out.docx"
        res = self.run_tool(
            "create",
            str(out_docx),
            "--markdown",
            "# Styled Heading\n\nStyled content paragraph.",
            "--reference-doc",
            str(ref_docx),
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_docx.is_file())
        self.assertGreater(out_docx.stat().st_size, 1000)

    def test_create_with_title(self):
        """Test creating document with title flag."""
        out_docx = TMP_DIR / "title_created.docx"
        res = self.run_tool(
            "create",
            str(out_docx),
            "--markdown",
            "Introductory text.",
            "--title",
            "Executive Overview",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_docx.is_file())

        created_doc = docx.Document(out_docx)
        full_text = " ".join(p.text for p in created_doc.paragraphs)
        self.assertIn("Executive Overview", full_text)

    def test_replace_target_split_across_runs(self):
        """Test replacing text when target is split across multiple runs."""
        doc_path = TMP_DIR / "split_run_test.docx"
        doc = docx.Document()
        p = doc.add_paragraph()
        p.add_run("Hello ")
        p.add_run("World!")
        doc.save(doc_path)

        res = self.run_tool(
            "replace",
            str(doc_path),
            "--target",
            "lo Wo",
            "--replacement",
            "XX",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Replaced 1 occurrence(s)", res.stdout)

        updated_doc = docx.Document(doc_path)
        self.assertEqual(updated_doc.paragraphs[0].text, "HelXXrld!")

    def test_replace_preserves_run_formatting(self):
        """Test replace preserves run formatting (bold, italic, font)."""
        doc_path = TMP_DIR / "format_preserve_test.docx"
        doc = docx.Document()
        p = doc.add_paragraph()
        r1 = p.add_run("Start ")
        r1.bold = True
        r2 = p.add_run("TARGET")
        r2.italic = True
        r3 = p.add_run(" End")
        r3.underline = True
        doc.save(doc_path)

        res = self.run_tool(
            "replace",
            str(doc_path),
            "--target",
            "TARGET",
            "--replacement",
            "REPLACED",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")

        updated_doc = docx.Document(doc_path)
        p_updated = updated_doc.paragraphs[0]
        self.assertEqual(p_updated.text, "Start REPLACED End")
        self.assertTrue(p_updated.runs[0].bold)
        self.assertTrue(p_updated.runs[1].italic)
        self.assertTrue(p_updated.runs[2].underline)

    def test_replace_headers_footers_table_cells(self):
        """Test replace applies recursively across headers, footers, and table cells."""
        doc_path = TMP_DIR / "recursive_replace_test.docx"
        doc = docx.Document()
        doc.sections[0].header.paragraphs[0].text = "Header TAG_PLACEHOLDER"
        doc.sections[0].footer.paragraphs[0].text = "Footer TAG_PLACEHOLDER"
        doc.add_paragraph("Body TAG_PLACEHOLDER")
        tbl = doc.add_table(1, 1)
        tbl.cell(0, 0).paragraphs[0].text = "Cell TAG_PLACEHOLDER"
        doc.save(doc_path)

        res = self.run_tool(
            "replace",
            str(doc_path),
            "--target",
            "TAG_PLACEHOLDER",
            "--replacement",
            "UPDATED_VALUE",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("Replaced 4 occurrence(s)", res.stdout)

        updated_doc = docx.Document(doc_path)
        self.assertIn("UPDATED_VALUE", updated_doc.sections[0].header.paragraphs[0].text)
        self.assertIn("UPDATED_VALUE", updated_doc.sections[0].footer.paragraphs[0].text)
        self.assertIn("UPDATED_VALUE", updated_doc.paragraphs[0].text)
        self.assertIn("UPDATED_VALUE", updated_doc.tables[0].cell(0, 0).paragraphs[0].text)

    def test_replace_with_output_flag(self):
        """Test replace with --output flag preserves original file."""
        src_path = TMP_DIR / "original_file.docx"
        out_path = TMP_DIR / "nested_dir" / "modified_file.docx"

        doc = docx.Document()
        doc.add_paragraph("Original Unmodified Text")
        doc.save(src_path)

        res = self.run_tool(
            "replace",
            str(src_path),
            "--target",
            "Unmodified",
            "--replacement",
            "Modified",
            "--output",
            str(out_path),
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_path.is_file())

        orig_doc = docx.Document(src_path)
        self.assertEqual(orig_doc.paragraphs[0].text, "Original Unmodified Text")

        mod_doc = docx.Document(out_path)
        self.assertEqual(mod_doc.paragraphs[0].text, "Original Modified Text")

    def test_cli_missing_file_error(self):
        """Test CLI error handling on missing input files."""
        missing = "nonexistent_file_99999.docx"

        res_read = self.run_tool("read", missing)
        self.assertNotEqual(res_read.returncode, 0)
        self.assertIn("Error: File not found", res_read.stderr)

        res_info = self.run_tool("info", missing)
        self.assertNotEqual(res_info.returncode, 0)
        self.assertIn("Error: File not found", res_info.stderr)

        res_replace = self.run_tool("replace", missing, "--target", "A", "--replacement", "B")
        self.assertNotEqual(res_replace.returncode, 0)
        self.assertIn("Error: File not found", res_replace.stderr)

        res_create_ref = self.run_tool("create", "out.docx", "--markdown", "text", "--reference-doc", missing)
        self.assertNotEqual(res_create_ref.returncode, 0)
        self.assertIn("Error: File not found", res_create_ref.stderr)

    def test_default_neutral_theme_table_polish_and_footnote_count(self):
        """Default create uses neutral black/gray styling (no Word blue) and info reports footnotes."""
        import zipfile
        out_path = TMP_DIR / "clean_report.docx"
        md = (
            "# Báo cáo kỹ thuật\n\n"
            "Đoạn văn bản mẫu có dấu tiếng Việt đầy đủ (Nguyễn, 2026).\n\n"
            "## Bảng thông số\n\n"
            "| Chỉ tiêu | Giá trị | Đơn vị |\n"
            "|---|---|---|\n"
            "| Lưu lượng | 120 | m3/h |\n"
            "| Hiệu suất | 94.5 | % |\n"
        )
        res = self.run_tool("create", str(out_path), "--markdown", md, "--title", "Báo cáo thử nghiệm")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertTrue(out_path.is_file())

        # Verify neutral header shading (#F2F2F2) and zero default Word blue in styles.xml
        with zipfile.ZipFile(out_path, "r") as zf:
            styles_xml = zf.read("word/styles.xml").decode("utf-8", errors="ignore").upper()
            doc_xml = zf.read("word/document.xml").decode("utf-8", errors="ignore").upper()
        for bad_blue in ("365F91", "4F81BD", "1F497D", "0563C1"):
            self.assertNotIn(bad_blue, styles_xml, msg=f"Found legacy Word blue {bad_blue} in styles.xml")
        self.assertIn("F2F2F2", doc_xml, msg="Expected neutral #F2F2F2 header shading on table")
        self.assertIn("TBLHEADER", doc_xml, msg="Expected w:tblHeader on table header row")
        self.assertIn("CANTSPLIT", doc_xml, msg="Expected w:cantSplit on table rows")

        # Verify info reports footnotes == 0
        res_info = self.run_tool("info", str(out_path), "--json")
        self.assertEqual(res_info.returncode, 0, msg=res_info.stderr)
        meta = json.loads(res_info.stdout)
        self.assertEqual(meta["footnotes"], 0)

        # Verify footnote count detects a real footnote when present
        fn_path = TMP_DIR / "with_fn.docx"
        res_fn = self.run_tool("create", str(fn_path), "--markdown", "Body text[^1].\n\n[^1]: Note text.")
        self.assertEqual(res_fn.returncode, 0, msg=res_fn.stderr)
        meta_fn = json.loads(self.run_tool("info", str(fn_path), "--json").stdout)
        self.assertGreaterEqual(meta_fn["footnotes"], 1)


if __name__ == "__main__":
    unittest.main()

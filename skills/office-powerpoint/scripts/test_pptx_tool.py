"""Automated test suite for office-powerpoint pptx_tool.py."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

# Paths
TOOL_SCRIPT = Path(__file__).resolve().parent / "pptx_tool.py"
EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
TMP_DIR = Path(__file__).resolve().parent / "_test_tmp"


class TestPptxTool(unittest.TestCase):
    """Test cases for PowerPoint CLI tool."""

    @classmethod
    def setUpClass(cls):
        TMP_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        # Clean up temporary test files
        if TMP_DIR.exists():
            for item in TMP_DIR.glob("*"):
                try:
                    item.unlink()
                except Exception:
                    pass
            try:
                TMP_DIR.rmdir()
            except Exception:
                pass

    def run_tool(self, *args) -> subprocess.CompletedProcess:
        """Helper to invoke pptx_tool.py CLI."""
        cmd = [sys.executable, str(TOOL_SCRIPT)] + list(args)
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")

    def test_help(self):
        """Test help output."""
        res = self.run_tool("--help")
        self.assertEqual(res.returncode, 0)
        self.assertIn("pptx_tool", res.stdout)
        self.assertIn("create", res.stdout)
        self.assertIn("read", res.stdout)
        self.assertIn("info", res.stdout)

    def test_create_from_json(self):
        """Test generating presentation from JSON file."""
        json_file = EXAMPLES_DIR / "quarterly_review.json"
        out_pptx = TMP_DIR / "from_json.pptx"

        res = self.run_tool("create", str(out_pptx), "--from-json", str(json_file))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pptx.is_file())
        self.assertGreater(out_pptx.stat().st_size, 1000)

    def test_create_from_markdown(self):
        """Test generating presentation from Markdown file."""
        md_file = EXAMPLES_DIR / "cloud_migration.md"
        out_pptx = TMP_DIR / "from_md.pptx"

        res = self.run_tool("create", str(out_pptx), "--from-md", str(md_file))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_pptx.is_file())
        self.assertGreater(out_pptx.stat().st_size, 1000)

    def test_all_themes(self):
        """Verify each color theme builds cleanly."""
        themes = ["modern-slate", "dark-navy", "tech-blue", "emerald", "light-clean"]
        for theme in themes:
            out_pptx = TMP_DIR / f"theme_{theme}.pptx"
            res = self.run_tool(
                "create",
                str(out_pptx),
                "--title",
                f"Theme Test {theme}",
                "--subtitle",
                "Theme verification slide",
                "--theme",
                theme,
            )
            self.assertEqual(res.returncode, 0, msg=f"Theme {theme} failed: {res.stderr}")
            self.assertTrue(out_pptx.is_file())

    def test_info_command_text(self):
        """Verify info command outputs slide count, dimensions, and aspect ratio."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        res = self.run_tool("info", str(pptx_file))
        self.assertEqual(res.returncode, 0)
        self.assertIn("16:9 Widescreen", res.stdout)
        self.assertIn("13.33 x 7.5", res.stdout)
        self.assertIn("Total Slides: 7", res.stdout)
        self.assertIn("Platform Scaling Review", res.stdout)

    def test_info_command_json(self):
        """Verify info command outputs valid JSON summary."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        res = self.run_tool("info", str(pptx_file), "--json")
        self.assertEqual(res.returncode, 0)
        data = json.loads(res.stdout)
        self.assertEqual(data["total_slides"], 7)
        self.assertEqual(data["aspect_ratio"], "16:9 Widescreen")
        self.assertEqual(len(data["slides"]), 7)

    def test_read_command_markdown(self):
        """Verify reading slide contents to Markdown format."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        res = self.run_tool("read", str(pptx_file), "--slides", "1,2")
        self.assertEqual(res.returncode, 0)
        self.assertIn("## Slide 1:", res.stdout)
        self.assertIn("## Slide 2:", res.stdout)
        self.assertIn("### Speaker Notes:", res.stdout)
        self.assertIn("UPTIME SLA", res.stdout)

    def test_read_command_table(self):
        """Verify table reading converts to Markdown table syntax."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        res = self.run_tool("read", str(pptx_file), "--slides", "6")
        self.assertEqual(res.returncode, 0)
        self.assertIn("| Functional Group | Headcount | Q3 Budget | Status |", res.stdout)
        self.assertIn("| --- | --- | --- | --- |", res.stdout)
        self.assertIn("Core Infrastructure", res.stdout)

    def test_read_command_token_guard(self):
        """Verify token guard limits returned slides."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        res = self.run_tool("read", str(pptx_file), "--max-slides", "2")
        self.assertEqual(res.returncode, 0)
        self.assertIn("## Slide 1:", res.stdout)
        self.assertIn("## Slide 2:", res.stdout)
        self.assertNotIn("## Slide 3:", res.stdout)

    def test_read_command_no_notes(self):
        """Verify --no-notes omits speaker notes."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        res = self.run_tool("read", str(pptx_file), "--slides", "1", "--no-notes")
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("### Speaker Notes:", res.stdout)

    def test_read_to_file(self):
        """Verify saving extracted content directly to an output file."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        out_md = TMP_DIR / "extracted_output.md"
        res = self.run_tool("read", str(pptx_file), "--slides", "1..3", "--out", str(out_md))
        self.assertEqual(res.returncode, 0)
        self.assertTrue(out_md.is_file())
        content = out_md.read_text(encoding="utf-8")
        self.assertIn("## Slide 1:", content)
        self.assertIn("## Slide 2:", content)
        self.assertIn("## Slide 3:", content)

    def test_missing_file_error(self):
        """Verify error handling on nonexistent file."""
        res = self.run_tool("info", "nonexistent_file_12345.pptx")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error:", res.stderr)

    def test_section_layout(self):
        """Verify section divider slide layout in JSON and Markdown."""
        section_json = TMP_DIR / "section_test.json"
        section_data = {
            "slides": [
                {
                    "layout": "section",
                    "title": "Platform Architecture",
                    "subtitle": "Core engine and infrastructure",
                    "badge": "Part 1",
                    "notes": "Transitioning to architecture section.",
                }
            ]
        }
        section_json.write_text(json.dumps(section_data), encoding="utf-8")
        out_pptx = TMP_DIR / "section_out.pptx"

        res_create = self.run_tool("create", str(out_pptx), "--from-json", str(section_json))
        self.assertEqual(res_create.returncode, 0, msg=res_create.stderr)

        res_info = self.run_tool("info", str(out_pptx), "--json")
        self.assertEqual(res_info.returncode, 0)
        info_data = json.loads(res_info.stdout)
        self.assertIn("Platform Architecture", info_data["slides"][0]["title"])
        self.assertIn("PART 1", info_data["slides"][0]["title"])

        res_read = self.run_tool("read", str(out_pptx))
        self.assertEqual(res_read.returncode, 0)
        self.assertIn("Platform Architecture [PART 1]", res_read.stdout)
        self.assertIn("Core engine and infrastructure", res_read.stdout)
        self.assertIn("Transitioning to architecture section.", res_read.stdout)

    def test_content_layout(self):
        """Verify single card content layout in JSON and Markdown."""
        content_json = TMP_DIR / "content_test.json"
        content_data = {
            "slides": [
                {
                    "layout": "content",
                    "title": "Key Recommendations",
                    "subtitle": "Strategic next steps",
                    "badge": "Takeaways",
                    "items": [
                        "Complete multi-region database migration",
                        "Automate continuous performance benchmarking",
                        "Decommission legacy bare-metal instances",
                    ],
                }
            ]
        }
        content_json.write_text(json.dumps(content_data), encoding="utf-8")
        out_pptx = TMP_DIR / "content_out.pptx"

        res_create = self.run_tool("create", str(out_pptx), "--from-json", str(content_json))
        self.assertEqual(res_create.returncode, 0, msg=res_create.stderr)

        res_read = self.run_tool("read", str(out_pptx))
        self.assertEqual(res_read.returncode, 0)
        self.assertIn("Key Recommendations", res_read.stdout)
        self.assertIn("Complete multi-region database migration", res_read.stdout)
        self.assertNotIn("- - ", res_read.stdout)

    def test_read_command_json_format(self):
        """Verify read command output in JSON format."""
        pptx_file = TMP_DIR / "from_json.pptx"
        if not pptx_file.exists():
            self.test_create_from_json()

        res = self.run_tool("read", str(pptx_file), "--format", "json", "--slides", "1")
        self.assertEqual(res.returncode, 0)
        data = json.loads(res.stdout)
        self.assertIn("slides", data)
        self.assertEqual(len(data["slides"]), 1)
        self.assertEqual(data["slides"][0]["slide_index"], 1)
        self.assertIn("Platform Scaling Review", data["slides"][0]["title"])

    def test_create_from_json_theme_override(self):
        """Verify creating presentation from JSON with explicit theme override."""
        json_file = EXAMPLES_DIR / "quarterly_review.json"
        out_pptx = TMP_DIR / "override_theme.pptx"

        res = self.run_tool("create", str(out_pptx), "--from-json", str(json_file), "--theme", "tech-blue")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertTrue(out_pptx.is_file())

    def test_multi_line_quote_markdown(self):
        """Verify multi-line quote in Markdown concatenates properly."""
        md_file = TMP_DIR / "quote_multiline.md"
        md_text = (
            "# Quote Test\n"
            "theme: modern-slate\n"
            "\n---\n"
            "layout: quote\n"
            "> First sentence of wisdom.\n"
            "> Second sentence of insight.\n"
            "Author: Chief Architect\n"
        )
        md_file.write_text(md_text, encoding="utf-8")
        out_pptx = TMP_DIR / "quote_multiline.pptx"

        res_create = self.run_tool("create", str(out_pptx), "--from-md", str(md_file))
        self.assertEqual(res_create.returncode, 0, msg=res_create.stderr)

        res_read = self.run_tool("read", str(out_pptx), "--slides", "2")
        self.assertEqual(res_read.returncode, 0)
        self.assertIn("First sentence of wisdom.", res_read.stdout)
        self.assertIn("Second sentence of insight.", res_read.stdout)
        self.assertIn("Chief Architect", res_read.stdout)

    def test_edge_cases_empty_elements(self):
        """Verify empty list layouts fail with a clear error and write no file."""
        empty_slides = [
            ({"layout": "metrics", "title": "Empty Metrics", "metrics": []}, "needs at least one metric"),
            ({"layout": "cards", "title": "Empty Cards", "cards": []}, "needs at least one card"),
            ({"layout": "timeline", "title": "Empty Timeline", "steps": []}, "needs at least one step"),
            ({"layout": "table", "title": "Empty Table", "headers": [], "rows": []}, "needs at least one header"),
        ]
        for slide, expected in empty_slides:
            with self.subTest(layout=slide["layout"]):
                edge_json = TMP_DIR / f"edge_{slide['layout']}.json"
                edge_json.write_text(json.dumps({"slides": [slide]}), encoding="utf-8")
                out_pptx = TMP_DIR / f"edge_{slide['layout']}.pptx"
                if out_pptx.exists():
                    out_pptx.unlink()
                res = self.run_tool("create", str(out_pptx), "--from-json", str(edge_json))
                self.assertEqual(res.returncode, 1)
                self.assertIn(expected, res.stderr)
                self.assertNotIn("Traceback", res.stderr)
                self.assertFalse(out_pptx.exists())

    def test_minimal_valid_elements(self):
        """Verify single-item timeline and untitled quote build cleanly."""
        edge_json = TMP_DIR / "minimal.json"
        edge_data = {
            "slides": [
                {
                    "layout": "timeline",
                    "title": "Single Step Timeline",
                    "steps": [{"number": "01", "title": "Single Phase", "description": "Only one step"}],
                },
                {"layout": "quote", "quote": "Pure quotation with no header title.", "author": "Anonymous"},
            ]
        }
        edge_json.write_text(json.dumps(edge_data), encoding="utf-8")
        out_pptx = TMP_DIR / "minimal.pptx"
        res = self.run_tool("create", str(out_pptx), "--from-json", str(edge_json))
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        res_info = self.run_tool("info", str(out_pptx))
        self.assertIn("Total Slides: 2", res_info.stdout)

    def test_quote_does_not_inherit_deck_author(self):
        """Verify a Markdown quote without Author: does not show the deck author."""
        md = TMP_DIR / "quote_author.md"
        md.write_text(
            "# Deck\nauthor: Deck Owner\n\n---\nlayout: quote\n## Q\n> Words without attribution.\n",
            encoding="utf-8",
        )
        out_pptx = TMP_DIR / "quote_author.pptx"
        res = self.run_tool("create", str(out_pptx), "--from-md", str(md))
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        res_read = self.run_tool("read", str(out_pptx), "--slides", "2")
        self.assertIn("Words without attribution", res_read.stdout)
        self.assertNotIn("Deck Owner", res_read.stdout)

    def test_templates_list_and_info(self):
        """Verify curated template registry listing and single-template inspection."""
        res_list = self.run_tool("templates", "list")
        self.assertEqual(res_list.returncode, 0, msg=res_list.stderr)
        expected_ids = [
            "hcmut-minimal-canva",
            "rpi-asclab-research",
            "kit-research-slide-library",
            "uf-phhp-momentum-research",
            "stanford-medicine-research",
            "uiowa-academic-widescreen",
            "txstate-university-light",
            "txstate-university-dark",
        ]
        for tid in expected_ids:
            self.assertIn(tid, res_list.stdout)

        res_info = self.run_tool("templates", "info", "kit-research-slide-library", "--json")
        self.assertEqual(res_info.returncode, 0, msg=res_info.stderr)
        meta = json.loads(res_info.stdout)
        self.assertEqual(meta["id"], "kit-research-slide-library")
        self.assertEqual(meta["total_slides"], 41)
        self.assertIn("cover", meta["archetypes"])

        # Verify every registered template file exists and has >= 8 slides
        reg_path = Path(__file__).resolve().parent.parent / "templates" / "registry.json"
        reg_data = json.loads(reg_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(reg_data["templates"]), 8)
        self.assertEqual(len(reg_data["templates"]), reg_data["total_templates"])
        for tpl in reg_data["templates"]:
            tpl_file = Path(tpl["path"])
            self.assertTrue(tpl_file.is_file(), f"Missing template file: {tpl_file}")
            self.assertGreaterEqual(tpl["total_slides"], 8, f"Template {tpl['id']} has fewer than 8 slides")

    def test_build_from_template(self):
        """Verify cloning and populating archetype slides from hcmut-minimal-canva."""
        spec_json = TMP_DIR / "clone_spec.json"
        spec_data = {
            "slides": [
                {
                    "archetype": "cover",
                    "title": "XỬ LÝ NƯỚC THẢI RO QUY MÔ HỘ GIA ĐÌNH",
                    "subtitle": "GVHD: PGS.TS Nguyễn Văn A | Nhóm 04",
                },
                {
                    "archetype": "outline",
                    "title": "NỘI DUNG TRÌNH BÀY",
                    "items": [
                        "1. Tổng quan công nghệ thẩm thấu ngược RO",
                        "2. Tính toán thiết kế màng lọc và bơm cao áp",
                        "3. Đánh giá hiệu quả xử lý và chi phí vận hành",
                    ],
                },
                {
                    "archetype": "table",
                    "title": "THÔNG SỐ VẬN HÀNH HỆ THỐNG",
                    "headers": ["Thông số", "Đơn vị", "Giá trị"],
                    "rows": [
                        ["Áp suất làm việc", "bar", "6.5"],
                        ["Tỷ lệ thu hồi", "%", "65%"],
                    ],
                },
                {
                    "archetype": "closing",
                    "title": "CẢM ƠN THẦY CÔ VÀ CÁC BẠN ĐÃ LẮNG NGHE!",
                },
            ]
        }
        spec_json.write_text(json.dumps(spec_data, ensure_ascii=False), encoding="utf-8")
        out_pptx = TMP_DIR / "cloned_hcmut.pptx"

        res = self.run_tool(
            "build-from-template",
            str(out_pptx),
            "--template",
            "hcmut-minimal-canva",
            "--from-json",
            str(spec_json),
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertTrue(out_pptx.is_file())

        res_info = self.run_tool("info", str(out_pptx), "--json")
        self.assertEqual(res_info.returncode, 0)
        info_data = json.loads(res_info.stdout)
        self.assertEqual(info_data["total_slides"], 4)

        res_val = self.run_tool("validate", str(out_pptx))
        self.assertEqual(res_val.returncode, 0, msg=f"Schema validation failed: {res_val.stdout} {res_val.stderr}")

    def test_pandoc_with_reference_template(self):
        """Verify pandoc CLI integration with curated template --reference-doc."""
        md_file = EXAMPLES_DIR / "cloud_migration.md"
        out_pptx = TMP_DIR / "pandoc_kit.pptx"
        res = self.run_tool(
            "pandoc",
            str(md_file),
            str(out_pptx),
            "--template",
            "kit-research-slide-library",
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertTrue(out_pptx.is_file())
        self.assertGreater(out_pptx.stat().st_size, 10000)

    def test_font_sync_and_template_audit(self):
        """Verify font-sync and template-audit subcommands."""
        res_font = self.run_tool("font-sync", "--fonts", "Cabin,Calistoga", "--json")
        self.assertEqual(res_font.returncode, 0, msg=res_font.stderr)
        font_data = json.loads(res_font.stdout)
        self.assertIn("ttf_paths", font_data)

        tpl_path = Path(__file__).resolve().parent.parent / "templates" / "hcmut-minimal-canva.pptx"
        res_audit = self.run_tool("template-audit", str(tpl_path), "--format", "json")
        self.assertEqual(res_audit.returncode, 0, msg=res_audit.stderr)
        dna = json.loads(res_audit.stdout)
        self.assertEqual(dna["total_slides"], 14)
        self.assertTrue(any(f["family"] in ("Cabin", "Calistoga") for f in dna["fonts"]))

    def test_pptx_helpers_primitives(self):
        """Verify anti-slop primitives in pptx_helpers.py directly."""
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import pptx
        from pptx_helpers import (
            add_academic_header,
            add_bleed_backdrop,
            add_minimal_table,
            add_natural_paragraphs,
            save_pptx_safe,
        )

        prs = pptx.Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        add_academic_header(slide, "THỬ NGHIỆM PRIMITIVES", subtitle="Kiểm tra bảng và khung nền vàng")
        add_bleed_backdrop(slide, x_pt=50, y_pt=120, w_pt=860, h_pt=440)
        add_minimal_table(
            slide,
            x_pt=80,
            y_pt=150,
            w_pt=400,
            h_pt=180,
            headers=["Cột A", "Cột B"],
            rows=[["Giá trị 1", "100%"], ["Giá trị 2", "95%"]],
        )
        add_natural_paragraphs(
            slide,
            x_pt=500,
            y_pt=150,
            w_pt=380,
            h_pt=180,
            paragraphs=["Đoạn văn học thuật tự nhiên thứ nhất.", "Đoạn văn thứ hai."],
            prefix_style="number",
        )
        out_p = save_pptx_safe(prs, TMP_DIR / "helpers_direct.pptx")
        self.assertTrue(out_p.is_file())
        res_val = self.run_tool("validate", str(out_p))
        self.assertEqual(res_val.returncode, 0, msg=res_val.stdout)

    def test_inspect_deep_surfaces_speaker_notes_all_slides(self):
        """Verify inspect-deep exposes speaker notes across >20 slides without truncation."""
        import pptx
        prs = pptx.Presentation()
        for i in range(1, 23):
            sld = prs.slides.add_slide(prs.slide_layouts[6])
            sld.shapes.add_textbox(pptx.util.Inches(1), pptx.util.Inches(1), pptx.util.Inches(5), pptx.util.Inches(1)).text_frame.text = f"Slide {i}"
            if i in (1, 22):
                sld.notes_slide.notes_text_frame.text = f"Reviewer constraint on slide {i}: keep units explicit."
        out_p = TMP_DIR / "notes_22_slides.pptx"
        prs.save(str(out_p))

        res = self.run_tool("inspect-deep", str(out_p), "--json")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["total_slides"], 22)
        self.assertIn("Reviewer constraint on slide 1", data["slides"][0]["notes"])
        self.assertIn("Reviewer constraint on slide 22", data["slides"][21]["notes"])

    def test_validate_catches_four_rounded_rectangle_bento_cards(self):
        """Verify validate emits [WARN][Anti-Slop] when 4 rounded-rectangle bento cards are present."""
        import pptx
        from pptx.enum.shapes import MSO_SHAPE
        prs = pptx.Presentation()
        sld = prs.slides.add_slide(prs.slide_layouts[6])
        for i in range(4):
            shp = sld.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                pptx.util.Inches(0.6 + i * 3.0),
                pptx.util.Inches(2.0),
                pptx.util.Inches(2.6),
                pptx.util.Inches(2.0),
            )
            shp.text_frame.text = f"Card {i + 1}"
        out_p = TMP_DIR / "bento_4_cards.pptx"
        prs.save(str(out_p))

        res = self.run_tool("validate", str(out_p))
        combined = f"{res.stdout}\n{res.stderr}"
        self.assertIn("[WARN][Anti-Slop]", combined)
        self.assertIn("Bento-grid micro-cards (4 card shapes)", combined)


if __name__ == "__main__":
    unittest.main()

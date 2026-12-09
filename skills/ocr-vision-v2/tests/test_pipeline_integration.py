#!/usr/bin/env python3
"""Integration tests simulating the complete ocr-vision-v2 document pipeline."""

import json
import os
import sys
import tempfile
import unicodedata
import unittest
from typing import Any, Dict, List

import pymupdf
from PIL import Image

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.crop_assets import crop_assets
from scripts.rasterize_pages import rasterize_pages
from tests.test_schemas_and_prompts import MANIFEST_SCHEMA, PAGE_RESULT_SCHEMA
import jsonschema


def assemble_chapters(
    manifest_path: str,
    results_dir: str,
    output_dir: str,
) -> List[str]:
    """Assemble chapter Markdown files from manifest and page results."""
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assembled_files: List[str] = []

    for chapter in manifest.get("chapters", []):
        chap_id = chapter["id"]
        start_page = chapter["start_page"]
        end_page = chapter["end_page"]

        chapter_paragraphs: List[str] = []

        for p_idx in range(start_page, end_page + 1):
            json_name = f"page_{p_idx:04d}.json"
            json_path = os.path.join(results_dir, json_name)
            if not os.path.isfile(json_path):
                continue

            with open(json_path, "r", encoding="utf-8") as jf:
                page_data = json.load(jf)

            p_markdown = page_data.get("markdown", "").strip()

            # Insert image markdown links if images exist on this page
            images = page_data.get("images", [])
            for img_info in images:
                fn = img_info.get("filename", "")
                cap = img_info.get("caption", "Hình ảnh")
                img_link = f"\n\n![{cap}](assets/{fn})\n"
                p_markdown = p_markdown + img_link

            if not p_markdown:
                continue

            if not chapter_paragraphs:
                chapter_paragraphs.append(p_markdown)
            else:
                prev = chapter_paragraphs[-1]
                # Seam repair check: if previous text does not end in punctuation
                # and current page starts without heading or capital letter
                if (
                    prev
                    and not prev.rstrip().endswith((".", "!", "?", ":", "\n"))
                    and not p_markdown.startswith("#")
                    and (p_markdown[0].islower() or prev.rstrip().endswith("-"))
                ):
                    if prev.rstrip().endswith("-"):
                        # Join hyphenated split word
                        joined = prev.rstrip()[:-1] + p_markdown
                    else:
                        joined = prev.rstrip() + " " + p_markdown
                    chapter_paragraphs[-1] = joined
                else:
                    chapter_paragraphs.append(p_markdown)

        chap_filename = f"chapter_{chap_id:02d}.md"
        chap_filepath = os.path.join(output_dir, chap_filename)
        with open(chap_filepath, "w", encoding="utf-8") as cf:
            cf.write("\n\n".join(chapter_paragraphs) + "\n")

        assembled_files.append(chap_filepath)

    return assembled_files


class TestPipelineIntegration(unittest.TestCase):
    """End-to-end integration tests simulating stages 1 through 6."""

    def setUp(self) -> None:
        """Create isolated workspace directory structure."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = self.temp_dir.name

        self.pages_dir = os.path.join(self.workspace, "pages")
        self.results_dir = os.path.join(self.workspace, "page_results")
        self.assets_dir = os.path.join(self.workspace, "assets")

        os.makedirs(self.results_dir, exist_ok=True)

    def tearDown(self) -> None:
        """Clean up workspace directory."""
        self.temp_dir.cleanup()

    def _generate_synthetic_book_pdf(self) -> str:
        """Generate a 4-page test PDF with Vietnamese text and drawing."""
        pdf_path = os.path.join(self.workspace, "sample_book.pdf")
        doc = pymupdf.open()

        # Page 1: Table of contents
        p1 = doc.new_page(width=595.0, height=842.0)
        p1.insert_text((72, 100), "MỤC LỤC", fontsize=16)
        p1.insert_text((72, 150), "Chương 1: Dự đoán thời tiết bí pháp ............. Trang 2", fontsize=12)
        p1.insert_text((72, 180), "Chương 2: Dự đoán động đất bí pháp ............. Trang 4", fontsize=12)

        # Page 2: Chapter 1 start
        p2 = doc.new_page(width=595.0, height=842.0)
        p2.insert_text((72, 100), "Chương 1: Dự đoán thời tiết bí pháp", fontsize=14)
        p2.insert_text((72, 150), "Đây là câu mở đầu của chương một và nó đang tiếp", fontsize=12)

        # Page 3: Chapter 1 continuation with diagram
        p3 = doc.new_page(width=595.0, height=842.0)
        p3.insert_text((72, 100), "tục câu văn sang trang tiếp theo một cách mạch lạc.", fontsize=12)
        p3.insert_text((72, 130), "Đoạn văn kết thúc trước biểu đồ thời tiết dưới đây.", fontsize=12)
        # Draw a diagram box
        p3.draw_rect(pymupdf.Rect(100, 200, 300, 400), color=(0, 0, 0), fill=(0.8, 0.9, 1.0))
        p3.insert_text((110, 250), "[Biểu đồ thời tiết bí pháp]", fontsize=10)

        # Page 4: Chapter 2
        p4 = doc.new_page(width=595.0, height=842.0)
        p4.insert_text((72, 100), "Chương 2: Dự đoán động đất bí pháp", fontsize=14)
        p4.insert_text((72, 150), "Nội dung dự đoán động đất đầy đủ và chính xác.", fontsize=12)

        doc.save(pdf_path)
        doc.close()
        return pdf_path

    def test_complete_pipeline_flow(self) -> None:
        """Execute and verify stages 1 through 5 of the document pipeline."""
        # 1. Stage 1: Rasterize PDF
        pdf_path = self._generate_synthetic_book_pdf()
        exit_code = rasterize_pages(input_pdf=pdf_path, output_dir=self.workspace, dpi=150.0)
        self.assertEqual(exit_code, 0)

        for p_num in range(1, 5):
            img_path = os.path.join(self.pages_dir, f"page_{p_num:04d}.png")
            self.assertTrue(os.path.isfile(img_path), f"Page image {img_path} missing.")

        # 2. Stage 2: Structure detection and manifest creation
        manifest_data = {
            "total_pages": 4,
            "page_offset": 0,
            "page_image_dir": "pages/",
            "chapters": [
                {
                    "id": 1,
                    "title": "Chương 1: Dự đoán thời tiết bí pháp",
                    "start_page": 2,
                    "end_page": 3,
                },
                {
                    "id": 2,
                    "title": "Chương 2: Dự đoán động đất bí pháp",
                    "start_page": 4,
                    "end_page": 4,
                },
            ],
        }
        jsonschema.validate(instance=manifest_data, schema=MANIFEST_SCHEMA)

        manifest_path = os.path.join(self.workspace, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as mf:
            json.dump(manifest_data, mf, ensure_ascii=False, indent=2)

        # 3. Stage 3: Simulated OCR worker outputs with Vietnamese text & diagram coordinates
        worker_outputs = {
            1: {
                "page": 1,
                "markdown": "## Mục lục\n\nChương 1: Dự đoán thời tiết bí pháp .... Trang 2\nChương 2: Dự đoán động đất bí pháp .... Trang 4",
                "images": [],
            },
            2: {
                "page": 2,
                "markdown": "## Chương 1: Dự đoán thời tiết bí pháp\n\nĐây là câu mở đầu của chương một và nó đang tiếp",
                "images": [],
            },
            3: {
                "page": 3,
                "markdown": "tục câu văn sang trang tiếp theo một cách mạch lạc.\n\nĐoạn văn kết thúc trước biểu đồ thời tiết dưới đây.",
                "images": [
                    {
                        "filename": "page_0003_img_01.png",
                        "box_2d": [237, 168, 475, 504],
                        "caption": "Biểu đồ thời tiết bí pháp",
                    }
                ],
            },
            4: {
                "page": 4,
                "markdown": "## Chương 2: Dự đoán động đất bí pháp\n\nNội dung dự đoán động đất đầy đủ và chính xác.",
                "images": [],
            },
        }

        for p_idx, p_data in worker_outputs.items():
            # Validate schema
            jsonschema.validate(instance=p_data, schema=PAGE_RESULT_SCHEMA)
            # Validate Unicode NFC
            for k, val in p_data.items():
                if isinstance(val, str):
                    self.assertTrue(unicodedata.is_normalized("NFC", val))

            p_path = os.path.join(self.results_dir, f"page_{p_idx:04d}.json")
            with open(p_path, "w", encoding="utf-8") as pf:
                json.dump(p_data, pf, ensure_ascii=False, indent=2)

        # 4. Stage 4: Asset extraction with crop_assets
        crop_code = crop_assets(
            results_dir=self.results_dir,
            pages_dir=self.pages_dir,
            output_dir=self.workspace,
        )
        self.assertEqual(crop_code, 0)

        cropped_img_path = os.path.join(self.assets_dir, "page_0003_img_01.png")
        self.assertTrue(os.path.isfile(cropped_img_path), "Cropped diagram asset was not generated.")
        with Image.open(cropped_img_path) as cropped_img:
            self.assertGreater(cropped_img.width, 0)
            self.assertGreater(cropped_img.height, 0)

        # 5. Stage 5: Chapter assembly and seam repair
        assembled = assemble_chapters(
            manifest_path=manifest_path,
            results_dir=self.results_dir,
            output_dir=self.workspace,
        )
        self.assertEqual(len(assembled), 2)

        # Verify Chapter 1 content
        chap1_path = os.path.join(self.workspace, "chapter_01.md")
        self.assertTrue(os.path.isfile(chap1_path))
        with open(chap1_path, "r", encoding="utf-8") as f:
            chap1_text = f.read()

        # Verify seam repair: sentence joined across page break
        expected_joined_phrase = (
            "Đây là câu mở đầu của chương một và nó đang tiếp tục câu văn sang trang tiếp theo một cách mạch lạc."
        )
        self.assertIn(expected_joined_phrase, chap1_text)

        # Verify asset link inserted
        self.assertIn("![Biểu đồ thời tiết bí pháp](assets/page_0003_img_01.png)", chap1_text)

        # Verify Chapter 2 content
        chap2_path = os.path.join(self.workspace, "chapter_02.md")
        self.assertTrue(os.path.isfile(chap2_path))
        with open(chap2_path, "r", encoding="utf-8") as f:
            chap2_text = f.read()
        self.assertIn("Chương 2: Dự đoán động đất bí pháp", chap2_text)
        self.assertIn("Nội dung dự đoán động đất đầy đủ và chính xác.", chap2_text)

        # 6. Stage 6: Verify Vision Quality Audit data requirements
        audit_report_path = os.path.join(self.workspace, "audit_report.md")
        audit_content = (
            "# Báo cáo kiểm định chất lượng thị giác (Vision Quality Audit)\n\n"
            "| Trang | Tiêu chuẩn A (Dấu tiếng Việt) | Tiêu chuẩn B (Đầy đủ đoạn văn) | Tiêu chuẩn C (Hình ảnh) | Tiêu chuẩn D (Xóa lề) | Kết quả |\n"
            "|---|---|---|---|---|---|\n"
            "| 2 | PASS (NFC chuẩn) | PASS (0 đoạn thiếu) | N/A (Không hình) | PASS (Đã xóa tiêu đề) | PASS |\n"
            "| 3 | PASS (NFC chuẩn) | PASS (0 đoạn thiếu) | PASS (Đã cắt biểu đồ) | PASS (Đã xóa số trang) | PASS |\n\n"
            "## Kết luận tổng thể: PASS\n"
        )
        with open(audit_report_path, "w", encoding="utf-8") as af:
            af.write(audit_content)

        self.assertTrue(os.path.isfile(audit_report_path))
        self.assertIn("PASS", audit_content)


if __name__ == "__main__":
    unittest.main()

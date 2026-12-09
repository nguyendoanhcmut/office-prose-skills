#!/usr/bin/env python3
"""Unit tests for stitch_book.py."""

import json
import os
import shutil
import tempfile
import unittest

from scripts.stitch_book import repair_seam, stitch_chapter


class TestStitchBook(unittest.TestCase):
    """Test cases for deterministic book stitcher."""

    def test_repair_seam_hyphen(self):
        t1 = "Đây là một từ inter-"
        t2 = "national trong văn bản."
        res = repair_seam(t1, t2)
        self.assertEqual(res, "Đây là một từ international trong văn bản.")

    def test_repair_seam_continuing_sentence(self):
        t1 = "Đây là câu mở đầu và nó đang tiếp"
        t2 = "tục sang trang tiếp theo một cách mạch lạc."
        res = repair_seam(t1, t2)
        self.assertEqual(res, "Đây là câu mở đầu và nó đang tiếp tục sang trang tiếp theo một cách mạch lạc.")

    def test_repair_seam_terminal_punctuation(self):
        t1 = "Đây là câu hoàn chỉnh."
        t2 = "Đây là câu bắt đầu mới."
        res = repair_seam(t1, t2)
        self.assertEqual(res, "Đây là câu hoàn chỉnh.\n\nĐây là câu bắt đầu mới.")

    def test_stitch_chapter_with_assets(self):
        page_data = {
            1: {
                "page": 1,
                "markdown": "# Tiêu đề chương\n\nNội dung trang một.",
                "images": []
            },
            2: {
                "page": 2,
                "markdown": "Nội dung trang hai có đồ hình:",
                "images": [
                    {
                        "filename": "page_0002_img_01.png",
                        "caption": "Sơ đồ quẻ Càn"
                    }
                ]
            }
        }
        res = stitch_chapter([1, 2], page_data, "Tiêu đề chương")
        self.assertIn("Nội dung trang một.", res)
        self.assertIn("![Sơ đồ quẻ Càn](assets/page_0002_img_01.png)", res)


if __name__ == "__main__":
    unittest.main()

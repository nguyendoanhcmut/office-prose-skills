#!/usr/bin/env python3
"""Unit and boundary tests for scripts/crop_assets.py."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from typing import Any, Dict, List

from PIL import Image, ImageDraw

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.crop_assets import crop_assets, natural_sort_key


class TestCropAssets(unittest.TestCase):
    """Test suite for asset cropping from page PNGs and bounding box scaling."""

    def setUp(self) -> None:
        """Create temporary workspace for test execution."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = self.temp_dir.name
        self.script_path = os.path.join(REPO_ROOT, "scripts", "crop_assets.py")

        self.pages_dir = os.path.join(self.workspace, "pages")
        self.results_dir = os.path.join(self.workspace, "page_results")
        self.output_dir = os.path.join(self.workspace, "output")

        os.makedirs(self.pages_dir, exist_ok=True)
        os.makedirs(self.results_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

    def tearDown(self) -> None:
        """Clean up temporary workspace."""
        self.temp_dir.cleanup()

    def _create_synthetic_page_image(
        self,
        page_num: int,
        width: int = 1000,
        height: int = 1000,
        bg_color: str = "white",
    ) -> str:
        """Create a synthetic page PNG image."""
        filename = f"page_{page_num:04d}.png"
        filepath = os.path.join(self.pages_dir, filename)
        img = Image.new("RGB", (width, height), color=bg_color)
        draw = ImageDraw.Draw(img)
        # Draw distinctive shapes to simulate diagrams
        draw.rectangle([100, 100, 300, 300], fill="red", outline="black")
        draw.ellipse([400, 400, 700, 700], fill="green", outline="black")
        img.save(filepath)
        return filepath

    def _write_page_json(
        self,
        page_num: int,
        images: List[Dict[str, Any]],
        markdown: str = "## Tiêu đề trang\n\nNội dung văn bản.",
    ) -> str:
        """Write a simulated worker output JSON file."""
        filename = f"page_{page_num:04d}.json"
        filepath = os.path.join(self.results_dir, filename)
        payload = {
            "page": page_num,
            "markdown": markdown,
            "images": images,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return filepath

    def test_coordinate_scaling_and_crop_accuracy(self) -> None:
        """Test coordinate scaling from 0-1000 scale to pixel dimensions."""
        # Image size 800 x 600
        self._create_synthetic_page_image(page_num=42, width=800, height=600)

        # Bounding box [ymin, xmin, ymax, xmax] in 0-1000 scale
        # xmin=250 -> 250*800/1000 = 200 px
        # ymin=100 -> 100*600/1000 = 60 px
        # xmax=750 -> 750*800/1000 = 600 px
        # ymax=500 -> 500*600/1000 = 300 px
        # Expected crop size: width = 600 - 200 = 400 px, height = 300 - 60 = 240 px
        images = [
            {
                "filename": "page_0042_img_01.png",
                "box_2d": [100, 250, 500, 750],
                "caption": "Sơ đồ Lục Hào",
            }
        ]
        self._write_page_json(page_num=42, images=images)

        exit_code = crop_assets(
            results_dir=self.results_dir,
            pages_dir=self.pages_dir,
            output_dir=self.output_dir,
        )
        self.assertEqual(exit_code, 0)

        asset_path = os.path.join(self.output_dir, "assets", "page_0042_img_01.png")
        self.assertTrue(os.path.isfile(asset_path))

        with Image.open(asset_path) as cropped:
            self.assertEqual(cropped.size, (400, 240))

    def test_bounding_box_clamping(self) -> None:
        """Test bounding box coordinates outside [0, 1000] clamp cleanly."""
        self._create_synthetic_page_image(page_num=10, width=500, height=500)

        # Out-of-bounds coordinates should clamp to [0, 0, 1000, 1000] -> full image 500x500
        images = [
            {
                "filename": "page_0010_img_01.png",
                "box_2d": [-100, -200, 1200, 1500],
                "caption": "Biểu đồ mở rộng",
            }
        ]
        self._write_page_json(page_num=10, images=images)

        exit_code = crop_assets(
            results_dir=self.results_dir,
            pages_dir=self.pages_dir,
            output_dir=self.output_dir,
        )
        self.assertEqual(exit_code, 0)

        asset_path = os.path.join(self.output_dir, "assets", "page_0010_img_01.png")
        self.assertTrue(os.path.isfile(asset_path))

        with Image.open(asset_path) as cropped:
            self.assertEqual(cropped.size, (500, 500))

    def test_non_empty_crop_check(self) -> None:
        """Test zero-width or zero-height bounding boxes are skipped without failure."""
        self._create_synthetic_page_image(page_num=15, width=1000, height=1000)

        images = [
            {
                "filename": "page_0015_img_01.png",
                "box_2d": [200, 300, 200, 300],  # Zero area: ymin == ymax, xmin == xmax
                "caption": "Hộp không có diện tích",
            },
            {
                "filename": "page_0015_img_02.png",
                "box_2d": [100, 100, 300, 300],  # Valid box
                "caption": "Hình vuông hợp lệ",
            },
        ]
        self._write_page_json(page_num=15, images=images)

        exit_code = crop_assets(
            results_dir=self.results_dir,
            pages_dir=self.pages_dir,
            output_dir=self.output_dir,
        )
        self.assertEqual(exit_code, 0)

        # Zero-area image should not exist
        zero_asset = os.path.join(self.output_dir, "assets", "page_0015_img_01.png")
        self.assertFalse(os.path.isfile(zero_asset))

        # Valid image must exist
        valid_asset = os.path.join(self.output_dir, "assets", "page_0015_img_02.png")
        self.assertTrue(os.path.isfile(valid_asset))

    def test_asset_naming_and_directory_creation(self) -> None:
        """Test assets directory creation and multiple image crops per page."""
        self._create_synthetic_page_image(page_num=25, width=1000, height=1000)

        # Target directory does not exist initially
        fresh_out = os.path.join(self.workspace, "fresh_output_dir")
        self.assertFalse(os.path.exists(os.path.join(fresh_out, "assets")))

        images = [
            {
                "filename": "page_0025_img_01.png",
                "box_2d": [50, 50, 250, 250],
                "caption": "Hình 1",
            },
            {
                "filename": "page_0025_img_02.png",
                "box_2d": [300, 300, 600, 600],
                "caption": "Hình 2",
            },
        ]
        self._write_page_json(page_num=25, images=images)

        exit_code = crop_assets(
            results_dir=self.results_dir,
            pages_dir=self.pages_dir,
            output_dir=fresh_out,
        )
        self.assertEqual(exit_code, 0)

        assets_dir = os.path.join(fresh_out, "assets")
        self.assertTrue(os.path.isdir(assets_dir))
        self.assertTrue(os.path.isfile(os.path.join(assets_dir, "page_0025_img_01.png")))
        self.assertTrue(os.path.isfile(os.path.join(assets_dir, "page_0025_img_02.png")))

    def test_missing_input_directories(self) -> None:
        """Test missing results or pages directory causes exit code 1."""
        nonexistent = os.path.join(self.workspace, "nonexistent")

        # Missing results dir
        res1 = crop_assets(results_dir=nonexistent, pages_dir=self.pages_dir, output_dir=self.output_dir)
        self.assertEqual(res1, 1)

        # Missing pages dir
        res2 = crop_assets(results_dir=self.results_dir, pages_dir=nonexistent, output_dir=self.output_dir)
        self.assertEqual(res2, 1)

    def test_missing_source_image_for_entry(self) -> None:
        """Test missing source page image triggers error code 1."""
        # Write JSON referencing page 99, but do not create page_0099.png
        images = [
            {
                "filename": "page_0099_img_01.png",
                "box_2d": [100, 100, 300, 300],
                "caption": "Hình không có trang nguồn",
            }
        ]
        self._write_page_json(page_num=99, images=images)

        exit_code = crop_assets(
            results_dir=self.results_dir,
            pages_dir=self.pages_dir,
            output_dir=self.output_dir,
        )
        self.assertEqual(exit_code, 1)

    def test_cli_positional_and_flags(self) -> None:
        """Test CLI execution using both flags and positional arguments."""
        self._create_synthetic_page_image(page_num=30, width=500, height=500)
        images = [
            {
                "filename": "page_0030_img_01.png",
                "box_2d": [50, 50, 200, 200],
                "caption": "CLI thử nghiệm",
            }
        ]
        self._write_page_json(page_num=30, images=images)

        # Test flags
        out_flags = os.path.join(self.workspace, "cli_flags_out")
        proc_flags = subprocess.run(
            [
                sys.executable,
                self.script_path,
                "--results-dir",
                self.results_dir,
                "--pages-dir",
                self.pages_dir,
                "--output-dir",
                out_flags,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_flags.returncode, 0)
        self.assertTrue(os.path.isfile(os.path.join(out_flags, "assets", "page_0030_img_01.png")))

        # Test positional args
        out_pos = os.path.join(self.workspace, "cli_pos_out")
        proc_pos = subprocess.run(
            [
                sys.executable,
                self.script_path,
                self.results_dir,
                self.pages_dir,
                out_pos,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_pos.returncode, 0)
        self.assertTrue(os.path.isfile(os.path.join(out_pos, "assets", "page_0030_img_01.png")))

    def test_natural_sort_key(self) -> None:
        """Test natural sorting order of page filenames."""
        filenames = ["page_10.json", "page_2.json", "page_1.json", "page_20.json"]
        sorted_files = sorted(filenames, key=natural_sort_key)
        self.assertEqual(sorted_files, ["page_1.json", "page_2.json", "page_10.json", "page_20.json"])


if __name__ == "__main__":
    unittest.main()

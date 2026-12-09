#!/usr/bin/env python3
"""Schema and prompt validation tests for ocr-vision-v2."""

import json
import os
import re
import sys
import unittest
from typing import Any, Dict

import jsonschema
import yaml

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

MANIFEST_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "ManifestSchema",
    "type": "object",
    "required": ["total_pages", "page_offset", "chapters", "page_image_dir"],
    "properties": {
        "total_pages": {"type": "integer", "minimum": 1},
        "page_offset": {"type": "integer"},
        "page_image_dir": {"type": "string"},
        "chapters": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "title", "start_page", "end_page"],
                "properties": {
                    "id": {"type": "integer", "minimum": 1},
                    "title": {"type": "string", "minLength": 1},
                    "start_page": {"type": "integer", "minimum": 1},
                    "end_page": {"type": "integer", "minimum": 1},
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}

PAGE_RESULT_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "PageResultSchema",
    "type": "object",
    "required": ["page", "markdown", "images"],
    "properties": {
        "page": {"type": "integer", "minimum": 1},
        "markdown": {"type": "string"},
        "images": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["filename", "box_2d", "caption"],
                "properties": {
                    "filename": {
                        "type": "string",
                        "pattern": r"^page_\d{4}_img_\d{2}\.png$",
                    },
                    "box_2d": {
                        "type": "array",
                        "items": {"type": "number", "minimum": 0, "maximum": 1000},
                        "minItems": 4,
                        "maxItems": 4,
                    },
                    "caption": {"type": "string"},
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}


class TestSchemasAndPrompts(unittest.TestCase):
    """Test suite validating data contracts, schemas, frontmatter, and prompts."""

    def test_manifest_schema_valid_sample(self) -> None:
        """Test valid manifest.json passes JSON Schema validation."""
        valid_manifest = {
            "total_pages": 238,
            "page_offset": 2,
            "page_image_dir": "pages/",
            "chapters": [
                {
                    "id": 1,
                    "title": "Chương 1: Dự đoán thời tiết bí pháp",
                    "start_page": 5,
                    "end_page": 23,
                },
                {
                    "id": 2,
                    "title": "Chương 2: Dự đoán động đất bí pháp",
                    "start_page": 24,
                    "end_page": 43,
                },
            ],
        }
        # Validate with jsonschema
        jsonschema.validate(instance=valid_manifest, schema=MANIFEST_SCHEMA)

    def test_manifest_schema_missing_fields(self) -> None:
        """Test manifest with missing required fields fails validation."""
        invalid_manifest = {
            "page_offset": 2,
            "chapters": [],
        }
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_manifest, schema=MANIFEST_SCHEMA)

    def test_manifest_schema_invalid_chapter(self) -> None:
        """Test manifest with invalid chapter field fails validation."""
        invalid_manifest = {
            "total_pages": 100,
            "page_offset": 0,
            "page_image_dir": "pages/",
            "chapters": [
                {
                    "id": 0,  # id must be >= 1
                    "title": "Chương mở đầu",
                    "start_page": 1,
                    "end_page": 10,
                }
            ],
        }
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_manifest, schema=MANIFEST_SCHEMA)

    def test_page_result_schema_valid_sample(self) -> None:
        """Test valid page_NNNN.json passes JSON Schema validation."""
        valid_result = {
            "page": 42,
            "markdown": "## Quẻ Càn\n\nCàn vi thiên...",
            "images": [
                {
                    "filename": "page_0042_img_01.png",
                    "box_2d": [120, 200, 450, 800],
                    "caption": "Sơ đồ quẻ Càn",
                }
            ],
        }
        jsonschema.validate(instance=valid_result, schema=PAGE_RESULT_SCHEMA)

    def test_page_result_schema_empty_images(self) -> None:
        """Test page without images passes JSON Schema validation with empty list."""
        valid_result = {
            "page": 1,
            "markdown": "Lời nói đầu sách...",
            "images": [],
        }
        jsonschema.validate(instance=valid_result, schema=PAGE_RESULT_SCHEMA)

    def test_page_result_schema_invalid_filename_pattern(self) -> None:
        """Test page result with non-matching image filename fails validation."""
        invalid_result = {
            "page": 5,
            "markdown": "Nội dung...",
            "images": [
                {
                    "filename": "image_5.jpg",  # Must match ^page_\d{4}_img_\d{2}\.png$
                    "box_2d": [100, 100, 200, 200],
                    "caption": "Hình ảnh",
                }
            ],
        }
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_result, schema=PAGE_RESULT_SCHEMA)

    def test_page_result_schema_invalid_box_coordinates(self) -> None:
        """Test box_2d with coordinate outside [0, 1000] fails validation."""
        invalid_result = {
            "page": 5,
            "markdown": "Nội dung...",
            "images": [
                {
                    "filename": "page_0005_img_01.png",
                    "box_2d": [100, 100, 200, 1500],  # 1500 > 1000
                    "caption": "Hình ảnh",
                }
            ],
        }
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_result, schema=PAGE_RESULT_SCHEMA)

    def test_skill_markdown_yaml_frontmatter(self) -> None:
        """Test SKILL.md contains valid YAML frontmatter with required keys."""
        skill_path = os.path.join(REPO_ROOT, "SKILL.md")
        self.assertTrue(os.path.isfile(skill_path), "SKILL.md not found in repository root.")

        with open(skill_path, "r", encoding="utf-8") as f:
            content = f.read()

        match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)", content, re.DOTALL)
        self.assertIsNotNone(match, "SKILL.md must begin with YAML frontmatter bounded by ---")

        frontmatter_raw = match.group(1)
        body = match.group(2)

        data = yaml.safe_load(frontmatter_raw)
        self.assertIsInstance(data, dict)
        self.assertEqual(data.get("name"), "ocr-vision-v2")
        self.assertIn("description", data)
        self.assertTrue(len(data["description"]) > 10)

        # Check that body covers all 6 pipeline stages
        for stage_num in range(1, 7):
            self.assertIn(f"Stage {stage_num}", body)

        # Check fallback strategies are mentioned
        self.assertIn("Fallback", body)

    def test_page_ocr_worker_prompt_content(self) -> None:
        """Test references/page_ocr_worker_prompt.md specifies all required rules."""
        prompt_path = os.path.join(REPO_ROOT, "references", "page_ocr_worker_prompt.md")
        self.assertTrue(os.path.isfile(prompt_path), "Worker prompt file not found.")

        with open(prompt_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Check critical operational rules
        self.assertIn("view_file", content)
        self.assertIn("NFC", content)
        self.assertIn("box_2d", content)
        self.assertIn("1000", content)
        self.assertIn("ymin", content)
        self.assertIn("xmin", content)
        self.assertIn("ymax", content)
        self.assertIn("xmax", content)
        self.assertIn("page_NNNN_img_NN.png", content)

        # Check margin and formatting rules
        self.assertTrue("header" in content.lower())
        self.assertTrue("footer" in content.lower())

    def test_new_branching_prompts_exist_and_valid(self) -> None:
        """Test that all newly added branching role prompts exist and contain valid rules."""
        required_prompts = [
            ("ocr_scout_prompt.md", ["TOC", "manifest", "Fallback"]),
            ("chapter_orchestrator_prompt.md", ["wave queue", "two_page_worker", "crop_assets.py", "Tier-1"]),
            ("two_page_worker_prompt.md", ["NFC", "box_2d", "1000", "Lục Hào"]),
            ("chapter_merger_prompt.md", ["seam", "hyphen", "assets/"]),
            ("audit_verifier_prompt.md", ["Criterion A", "Criterion B", "Criterion C", "Criterion D", "audit_report.md"]),
        ]
        for filename, expected_tokens in required_prompts:
            prompt_file = os.path.join(REPO_ROOT, "references", filename)
            self.assertTrue(os.path.isfile(prompt_file), f"Expected prompt file '{filename}' missing.")
            with open(prompt_file, "r", encoding="utf-8") as f:
                content = f.read()
            for token in expected_tokens:
                self.assertIn(token.lower(), content.lower(), f"Token '{token}' missing from '{filename}'.")


if __name__ == "__main__":
    unittest.main()


"""Verification and Linter Module for OCR Vision Pipeline.

Runs structural grammar checks on Markdown artifacts:
- KaTeX inline ($...$) and block ($$...$$) balance
- GitHub-Flavored Markdown table column count parity and <!-- TABLE_ROWS: N --> verification
- Unicode Normalization Form C (NFC) compliance
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class MarkdownGrammarValidator:
    """Performs deterministic grammar checks on generated Markdown strings."""

    @staticmethod
    def check_katex_balance(text: str) -> Tuple[bool, List[str]]:
        """Verify that all inline and block KaTeX math blocks are closed."""
        errors: List[str] = []

        # Verify block math delimiters ($$)
        double_dollars = text.count("$$")
        if double_dollars % 2 != 0:
            errors.append(f"Unbalanced double dollar ($$) block delimiters: count={double_dollars}")

        # Verify inline math delimiters ($) excluding escaped \$ and block $$
        cleaned = re.sub(r"\$\$", "", text)
        cleaned = re.sub(r"\\\$", "", cleaned)
        single_dollars = cleaned.count("$")
        if single_dollars % 2 != 0:
            errors.append(f"Unbalanced single dollar ($) inline delimiters: count={single_dollars}")

        # Verify environment tags \begin{env} ... \end{env}
        begins = re.findall(r"\\begin\{([a-zA-Z*]+)\}", text)
        ends = re.findall(r"\\end\{([a-zA-Z*]+)\}", text)
        if len(begins) != len(ends):
            errors.append(f"Mismatch in LaTeX environment counts: begin={len(begins)}, end={len(ends)}")

        return len(errors) == 0, errors

    @staticmethod
    def check_table_integrity(text: str) -> Tuple[bool, List[str]]:
        """Verify that all GFM tables have consistent column counts per row and match <!-- TABLE_ROWS: N -->."""
        errors: List[str] = []
        lines = text.splitlines()
        in_table = False
        expected_cols = 0
        table_start_line = 0
        expected_rows: Optional[int] = None
        actual_rows = 0

        for line_idx, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("|") and stripped.endswith("|"):
                cols = [c.strip() for c in stripped[1:-1].split("|")]
                if not in_table:
                    in_table = True
                    expected_cols = len(cols)
                    table_start_line = line_idx + 1
                    actual_rows = 1
                else:
                    actual_rows += 1
                    if len(cols) != expected_cols:
                        errors.append(
                            f"Line {line_idx + 1}: Table column count mismatch. "
                            f"Expected {expected_cols}, found {len(cols)}. Table started at line {table_start_line}."
                        )
            else:
                if in_table:
                    if expected_rows is not None and actual_rows != expected_rows:
                        errors.append(
                            f"Table starting at line {table_start_line}: TABLE_ROWS mismatch. "
                            f"Expected {expected_rows} rows, found {actual_rows}."
                        )
                    in_table = False
                    expected_cols = 0
                    expected_rows = None
                    actual_rows = 0

                row_comment = re.match(r"^<!--\s*TABLE_ROWS:\s*(\d+)\s*-->$", stripped)
                if row_comment:
                    expected_rows = int(row_comment.group(1))
                elif stripped:
                    expected_rows = None

        if in_table and expected_rows is not None and actual_rows != expected_rows:
            errors.append(
                f"Table starting at line {table_start_line}: TABLE_ROWS mismatch. "
                f"Expected {expected_rows} rows, found {actual_rows}."
            )

        return len(errors) == 0, errors

    @staticmethod
    def check_unicode_normalization(text: str) -> bool:
        """Verify that text is strictly normalized to Unicode NFC."""
        return text == unicodedata.normalize("NFC", text)


def validate_file(file_path: str) -> bool:
    """Validate a markdown or json page artifact."""
    p = Path(file_path).resolve()
    if not p.is_file():
        sys.stderr.write(f"ERROR: File not found: {p}\n")
        return False

    if p.suffix.lower() == ".json":
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        text = data.get("markdown_content") if "markdown_content" in data else data.get("markdown", "")
    else:
        with open(p, "r", encoding="utf-8") as f:
            text = f.read()

    if not isinstance(text, str) or not text.strip():
        sys.stderr.write(f"INVALID: {p.name} failed verification:\n  - Content Error: Empty or missing markdown text.\n")
        return False

    is_katex_valid, katex_errors = MarkdownGrammarValidator.check_katex_balance(text)
    is_table_valid, table_errors = MarkdownGrammarValidator.check_table_integrity(text)
    is_nfc = MarkdownGrammarValidator.check_unicode_normalization(text)

    all_passed = is_katex_valid and is_table_valid and is_nfc

    if all_passed:
        sys.stdout.write(f"VALID: {p.name} passed all structural checks.\n")
    else:
        sys.stderr.write(f"INVALID: {p.name} failed verification:\n")
        for err in katex_errors:
            sys.stderr.write(f"  - KaTeX Error: {err}\n")
        for err in table_errors:
            sys.stderr.write(f"  - Table Error: {err}\n")
        if not is_nfc:
            sys.stderr.write("  - Unicode Error: Text is not in NFC form.\n")

    return all_passed


def main() -> None:
    """CLI handler for transcription verification."""
    parser = argparse.ArgumentParser(
        description="Validate KaTeX math, GFM tables, and Unicode in OCR output."
    )
    parser.add_argument(
        "--file",
        type=str,
        required=True,
        help="Path to markdown or json page artifact to validate.",
    )
    args = parser.parse_args()
    success = validate_file(args.file)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

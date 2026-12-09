"""Deterministic Seam Repair and Document Merger.

Reconciles page boundary discontinuities across five specific defect classes:
1. Split-word hyphenation.
2. Broken sentence continuity.
3. Split tables.
4. Broken LaTeX math environments.
5. Repeated running headers and footers.

Adheres to ASD-STE100 technical language and specifications.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def normalize_text(text: str) -> str:
    """Normalize text to Unicode NFC form."""
    return unicodedata.normalize("NFC", text)


def load_page_artifact(artifact_path: Path) -> Dict[str, Any]:
    """Load and validate a single page artifact JSON file."""
    with open(artifact_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["markdown_content"] = normalize_text(data.get("markdown_content", ""))
    return data


def strip_headers_and_footers(
    content: str,
    header_pattern: Optional[str] = None,
    footer_pattern: Optional[str] = None,
) -> str:
    """Remove known running headers and footers from page content."""
    lines = content.splitlines()
    if not lines:
        return ""

    # Remove running header if matching candidate at top
    if header_pattern and lines:
        for idx in range(min(3, len(lines))):
            if lines[idx].strip() and lines[idx].strip() == header_pattern.strip():
                lines.pop(idx)
                break

    # Remove running footer or page number at bottom
    if footer_pattern and lines:
        for idx in range(len(lines) - 1, max(-1, len(lines) - 4), -1):
            if lines[idx].strip() and lines[idx].strip() == footer_pattern.strip():
                lines.pop(idx)
                break

    # General page number regex cleanup: e.g. "Page 12", "- 12 -", "12"
    page_num_regex = re.compile(
        r"^\s*([-\u2013\u2014]?\s*\d+\s*[-\u2013\u2014]?|Page\s+\d+(\s+of\s+\d+)?)\s*$",
        re.IGNORECASE,
    )
    if lines and page_num_regex.match(lines[-1]):
        lines.pop(-1)

    return "\n".join(lines).strip()


def repair_hyphenation(prev_text: str, next_text: str) -> Tuple[str, str, bool]:
    """Repair hyphenated word broken across page boundaries (Defect 1)."""
    hyphen_pattern = re.compile(r"([A-Za-z\u00C0-\u024F]+)[-\u2010\u00ad]\s*$", re.UNICODE)
    next_word_pattern = re.compile(r"^\s*([A-Za-z\u00C0-\u024F]+)(\b|\s|[.,;:!?])", re.UNICODE)

    match_prev = hyphen_pattern.search(prev_text)
    match_next = next_word_pattern.search(next_text)

    if match_prev and match_next:
        prefix = match_prev.group(1)
        suffix = match_next.group(1)
        full_word = prefix + suffix

        repaired_prev = prev_text[:match_prev.start()] + full_word
        repaired_next = next_text[match_next.end(1):].lstrip()
        return repaired_prev, repaired_next, True

    return prev_text, next_text, False


def is_table_row(line: str) -> bool:
    """Check if a line matches standard Markdown table row syntax."""
    stripped = line.strip()
    return stripped.startswith("|") and stripped.endswith("|")


def is_table_separator(line: str) -> bool:
    """Check if a line matches standard Markdown table separator syntax."""
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return False
    parts = [p.strip() for p in stripped[1:-1].split("|")]
    return all(re.match(r"^:?-+:?$", p) for p in parts if p)


def repair_table_split(prev_text: str, next_text: str) -> Tuple[str, str, bool]:
    """Merge a table split across consecutive pages (Defect 3)."""
    prev_lines = prev_text.splitlines()
    next_lines = next_text.splitlines()

    if not prev_lines or not next_lines:
        return prev_text, next_text, False

    last_prev_line = prev_lines[-1].strip()
    first_next_line = next_lines[0].strip()

    if not is_table_row(last_prev_line):
        return prev_text, next_text, False

    # Check if page_{i+1} starts with a repeated header row + separator row
    if is_table_row(first_next_line) and len(next_lines) > 1 and is_table_separator(next_lines[1].strip()):
        # Duplicate header detected across boundary: drop header and separator rows
        repaired_next = "\n".join(next_lines[2:]).lstrip()
        repaired_prev = "\n".join(prev_lines)
        return repaired_prev, repaired_next, True

    # Page_{i+1} continues directly with table rows
    if is_table_row(first_next_line):
        repaired_prev = "\n".join(prev_lines)
        repaired_next = "\n".join(next_lines)
        return repaired_prev, repaired_next, True

    return prev_text, next_text, False


def repair_latex_environment(prev_text: str, next_text: str) -> Tuple[str, str, bool]:
    """Repair KaTeX math environments split across page boundaries (Defect 4)."""
    # Count block dollar signs
    double_dollars_prev = prev_text.count("$$")
    if double_dollars_prev % 2 != 0:
        # Prev text has an unclosed block math $$
        double_dollars_next = next_text.count("$$")
        if double_dollars_next % 2 != 0:
            # Next text closes the open block math
            return prev_text + "\n", next_text, True

    # Check unclosed \begin{env} ... \end{env}
    begin_matches = re.findall(r"\\begin\{([a-zA-Z*]+)\}", prev_text)
    end_matches = re.findall(r"\\end\{([a-zA-Z*]+)\}", prev_text)

    if len(begin_matches) > len(end_matches):
        unclosed_env = begin_matches[-1]
        expected_close = f"\\end{{{unclosed_env}}}"
        if expected_close in next_text:
            return prev_text + "\n", next_text, True

    return prev_text, next_text, False


def repair_sentence_continuity(prev_text: str, next_text: str) -> Tuple[str, str, bool]:
    """Merge paragraphs split without terminal punctuation (Defect 2)."""
    if not prev_text or not next_text:
        return prev_text, next_text, False

    prev_stripped = prev_text.rstrip()
    next_stripped = next_text.lstrip()

    # If previous line ends with standard terminal punctuation or block markdown, no merge
    if prev_stripped.endswith((".", "!", "?", "```", "#", ">", "|", "---")):
        return prev_text, next_text, False

    # Check if next text begins with lowercase letter or continuous punctuation
    first_char = next_stripped[0] if next_stripped else ""
    if first_char.islower() or first_char in (",", ";", ")", "]", "}"):
        repaired_prev = prev_stripped + " "
        return repaired_prev, next_stripped, True

    return prev_text, next_text, False


def reconcile_seam(page_a: Dict[str, Any], page_b: Dict[str, Any]) -> Tuple[str, str]:
    """Execute all seam repairs between two adjacent pages."""
    text_a = page_a["markdown_content"]
    text_b = page_b["markdown_content"]

    # 1. Defect 5: Strip duplicate running headers and footers
    text_a = strip_headers_and_footers(
        text_a,
        header_pattern=page_a.get("header_candidate"),
        footer_pattern=page_a.get("footer_candidate"),
    )
    text_b = strip_headers_and_footers(
        text_b,
        header_pattern=page_b.get("header_candidate"),
        footer_pattern=page_b.get("footer_candidate"),
    )

    # 2. Defect 1: Repair hyphenation
    text_a, text_b, _ = repair_hyphenation(text_a, text_b)

    # 3. Defect 3: Repair split table
    text_a, text_b, _ = repair_table_split(text_a, text_b)

    # 4. Defect 4: Repair LaTeX environments
    text_a, text_b, _ = repair_latex_environment(text_a, text_b)

    # 5. Defect 2: Repair broken sentence continuity
    text_a, text_b, _ = repair_sentence_continuity(text_a, text_b)

    return text_a, text_b


def merge_document(
    input_artifacts_dir: str,
    output_markdown_path: str,
) -> str:
    """Merge all page artifacts in order and write the final document.

    Args:
        input_artifacts_dir: Path to directory containing page_XXXX.json files.
        output_markdown_path: Filepath for the merged Markdown result.

    Returns:
        The final merged Markdown string.
    """
    artifacts_dir = Path(input_artifacts_dir).resolve()
    json_files = sorted(artifacts_dir.glob("page_*.json"))

    if not json_files:
        sys.stderr.write(f"ERROR: No page artifacts found in {artifacts_dir}\n")
        sys.exit(1)

    pages = [load_page_artifact(p) for p in json_files]
    pages.sort(key=lambda x: x.get("page_number", 0))

    repaired_contents: List[str] = []

    for idx in range(len(pages)):
        if idx == 0 and len(pages) == 1:
            repaired_contents.append(pages[0]["markdown_content"])
            break

        if idx < len(pages) - 1:
            curr_p = pages[idx]
            next_p = pages[idx + 1]
            fixed_curr, fixed_next = reconcile_seam(curr_p, next_p)
            pages[idx]["markdown_content"] = fixed_curr
            pages[idx + 1]["markdown_content"] = fixed_next
            repaired_contents.append(fixed_curr)
        else:
            repaired_contents.append(pages[idx]["markdown_content"])

    # Final document assembly with consistent double newline separation
    merged_document = "\n\n".join(chunk.strip() for chunk in repaired_contents if chunk.strip())
    merged_document = normalize_text(merged_document) + "\n"

    out_file = Path(output_markdown_path).resolve()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(merged_document)

    sys.stdout.write(
        f"SUCCESS: Merged {len(pages)} pages into {out_file} ({len(merged_document)} chars)\n"
    )
    return merged_document


def main() -> None:
    """Parse CLI arguments and run document merge."""
    parser = argparse.ArgumentParser(
        description="Merge page OCR artifacts and repair boundary seams."
    )
    parser.add_argument(
        "--artifacts-dir",
        type=str,
        required=True,
        help="Directory containing page_XXXX.json files.",
    )
    parser.add_argument(
        "--output-md",
        type=str,
        required=True,
        help="Target output Markdown file path.",
    )
    args = parser.parse_args()
    merge_document(args.artifacts_dir, args.output_md)


if __name__ == "__main__":
    main()

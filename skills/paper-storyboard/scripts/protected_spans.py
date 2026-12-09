"""13-Category Priority-Ordered Protected-Span Masker & LaTeX Macro-Argument Revision Auditor."""

from __future__ import annotations

from collections import Counter
import re
from typing import Any

PROTECTED_SPAN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("yaml_frontmatter", re.compile(r"\A---\r?\n.*?\r?\n---(?:\r?\n|\Z)", re.DOTALL)),
    ("fenced_code", re.compile(r"```[\s\S]*?```")),
    ("markdown_tables", re.compile(r"(?m)^[ \t]*\|.+\|[ \t]*$")),
    ("inline_code", re.compile(r"`[^`\r\n]+`")),
    ("urls", re.compile(r'https?://[^\s)\]>"]+')),
    ("paths", re.compile(r"(?:[A-Za-z]:[\\/]|(?<![A-Za-z0-9])[.~]?/[A-Za-z0-9_.-]+/)[A-Za-z0-9_./\\-]+")),
    (
        "latex_references",
        re.compile(
            r"\\(?:cite[a-zA-Z*]*|parencite|textcite|autocite|footcite|ref|eqref|autoref|cref|Cref|label)\s*(?:\[[^\]]*\])?\s*\{[^}]+\}"
            r"|\[@[a-zA-Z0-9_:-]+(?:\s*;\s*@[a-zA-Z0-9_:-]+)*\]"
        ),
    ),
    ("numeric_citations", re.compile(r"\[(?:\d+(?:\s*[-\u2013,]\s*\d+)*)\]")),
    ("display_math", re.compile(r"\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\begin\{(?:equation|align|gather|multline)\*?\}[\s\S]+?\\end\{(?:equation|align|gather|multline)\*?\}")),
    ("inline_math", re.compile(r"(?<!\$)\$(?!\$)(?:\\.|[^$\\\r\n])+\$(?!\$)|\\\([\s\S]+?\\\)")),
    ("quoted_text", re.compile(r'"[^"\r\n]{4,}"|\u201c[^\u201d\r\n]{4,}\u201d')),
    ("blockquotes", re.compile(r"(?m)^[ \t]*>[ \t]?.+$")),
    ("headings", re.compile(r"(?m)^[ \t]*#{1,6}[ \t]+.+$")),
)

MACRO_NON_PROSE_ARGS_RE = re.compile(
    r"\\(textcolor|colorbox|(?:vspace|hspace)\*?)\s*\{([^}]+)\}"
)
SPAN_PLACEHOLDER_RE = re.compile(r"\x00SPAN_\d+\x00")

STRICT_IMMUTABLE_CATEGORIES: tuple[str, ...] = (
    "yaml_frontmatter",
    "fenced_code",
    "markdown_tables",
    "inline_code",
    "urls",
    "paths",
    "latex_references",
    "numeric_citations",
    "display_math",
    "inline_math",
    "quoted_text",
    "blockquotes",
    "headings",
    "macro_non_prose_args",
)


def extract_protected_spans(text: str) -> tuple[dict[str, Counter[str]], str]:
    """Extract 13 priority-ordered protected span categories plus non-prose macro args and return (spans_by_category, masked_text)."""
    spans_by_category: dict[str, Counter[str]] = {
        "macro_non_prose_args": Counter(
            f"{m.group(1)}:{m.group(2).strip()}" for m in MACRO_NON_PROSE_ARGS_RE.finditer(text)
        )
    }
    masked_text = text
    span_idx = 0
    token_to_raw: dict[str, str] = {}

    for category, pattern in PROTECTED_SPAN_PATTERNS:
        cat_counter: Counter[str] = Counter()

        def _mask_match(match: re.Match[str]) -> str:
            nonlocal span_idx
            raw = SPAN_PLACEHOLDER_RE.sub(lambda m: token_to_raw.get(m.group(0), m.group(0)), match.group(0))
            cat_counter[raw] += 1
            tok = f"\x00SPAN_{span_idx}\x00"
            span_idx += 1
            token_to_raw[tok] = raw
            return tok

        masked_text = pattern.sub(_mask_match, masked_text)
        spans_by_category[category] = cat_counter

    return spans_by_category, masked_text


def diff_protected_spans(
    before_text: str,
    after_text: str,
    before_spans: dict[str, Counter[str]] | None = None,
    after_spans: dict[str, Counter[str]] | None = None,
    allowed_added_cite_keys: set[str] | None = None,
) -> dict[str, Any]:
    """Diff strict immutable protected span categories between before_text and after_text."""
    if before_spans is None:
        before_spans, _ = extract_protected_spans(before_text)
    if after_spans is None:
        after_spans, _ = extract_protected_spans(after_text)
    violations: dict[str, dict[str, list[str]]] = {}
    error_messages: list[str] = []

    for cat in STRICT_IMMUTABLE_CATEGORIES:
        b_cnt = before_spans.get(cat, Counter())
        a_cnt = after_spans.get(cat, Counter())
        dropped = list((b_cnt - a_cnt).elements())
        added = list((a_cnt - b_cnt).elements())
        if cat == "latex_references" and allowed_added_cite_keys and added:
            filtered_added: list[str] = []
            for span in added:
                s_strip = span.strip()
                m_cite = re.match(
                    r"^\\(?:cite[a-zA-Z*]*|parencite|textcite|autocite|footcite)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}$",
                    s_strip,
                )
                m_pandoc = re.match(r"^\[(@[a-zA-Z0-9_:-]+(?:\s*;\s*@[a-zA-Z0-9_:-]+)*)\]$", s_strip)
                if m_cite:
                    ckeys = [c.strip() for c in m_cite.group(1).split(",") if c.strip()]
                    if ckeys and all(ck in allowed_added_cite_keys for ck in ckeys):
                        continue
                if m_pandoc:
                    pkeys = [c.strip().lstrip("@") for c in m_pandoc.group(1).split(";") if c.strip().lstrip("@")]
                    if pkeys and all(pk in allowed_added_cite_keys for pk in pkeys):
                        continue
                filtered_added.append(span)
            added = filtered_added
        if dropped or added:
            violations[cat] = {"dropped": dropped, "added": added}
            error_messages.append(
                f"Protected span category '{cat}' mutated during polish pass (dropped={dropped}, added={added})."
            )

    return {
        "violations": violations,
        "error_messages": error_messages,
    }

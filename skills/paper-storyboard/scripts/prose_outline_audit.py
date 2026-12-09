"""Top-Down Topic-Sentence Outline, Evidence Hygiene, Polish Diff, Pre-Submission & Rebuttal Auditor (prose_outline_audit.py).

Encodes Sophie L. Wang's Top-Down -> Bottom-Up Paper Editing habits and HKUSTDial/Supervisor-Skills
Stage 5, 6, 7, and 8A deterministic manuscript gates into a single CLI tool:
1. Top-Down Topic-Sentence Skeleton (`--extract-outline`)
2. Bottom-Up Prepositional Clutter Filter (`--check-prepositions`)
3. Visual-Written & Logic-Skeleton Sync (`--check-figure-sync <draft> --storyboard <storyboard.json>`)
4. Write-Time Evidence Hygiene Gate (`--check-evidence-hygiene <draft> [--mode draft|final]`)
5. Academic Polish Citation/Number Survival & Modality Shift Gate (`--verify-polish-diff <before> <after>`)
6. 72-Hour Pre-Submission Audit Gate (`--check-pre-submission <draft> [--storyboard <sb.json>] [--paradigm ...] [--out <report.json>]`)
7. Written Peer-Review Rebuttal Gate (`--check-rebuttal <rebuttal.md> --manuscript <draft> [--storyboard <sb.json>]`)
8. Post-Hoc Ranking & Self-Rubric Discounting Gate (`--check-posthoc-ranking <ranking.json>`)
9. Quantitative Evidence Map, `@evidence[[...]]` & Outcome Framing Gate (`--verify-evidence-map <draft.md|.tex> --paper-data <paper_data.json>`)
10. Post-Draft Citation Gap Detector & BibTeX Provenance Bijection Gate (`--detect-reference-gaps <draft.md|.tex> [--bib <refs.bib>] [--out <gaps.json>]`)
"""

from __future__ import annotations

import argparse
from collections import Counter
import copy
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

from protected_spans import diff_protected_spans, extract_protected_spans


_PROSE_VERIFY_CACHE: Any = None


def _load_prose_verify() -> Any:
    global _PROSE_VERIFY_CACHE
    if _PROSE_VERIFY_CACHE is not None:
        return _PROSE_VERIFY_CACHE
    pv_path = Path(__file__).resolve().parents[2] / "prose" / "scripts" / "prose_verify.py"
    spec = importlib.util.spec_from_file_location("prose_verify", pv_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load prose_verify.py at {pv_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _PROSE_VERIFY_CACHE = mod
    return mod

PREPOSITION_PATTERN = re.compile(
    r"\b(of|in|to|for|with|on|at|from|by|about|as|into|across|through|between|under|over)\b",
    re.IGNORECASE,
)

MD_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
LATEX_HEADING_RE = re.compile(
    r"^\\(section|subsection|subsubsection)(\*?)(?:\[[^\]]*\])?\{([^}]+)\}(?:\s*\\label\{([^}]+)\})*\s*(?:%.*)?$"
)

BRACKET_PLACEHOLDER_RE = re.compile(
    r"\[(?:\s*(?:citation\s+needed|to\s+be\s+verified|to\s+be\s+confirmed|to\s+be\s+specified[^]]*|todo|tbd|\?|insert\s+[^]]+|cite(?:\s+[^]]*)?)\s*)\]",
    re.IGNORECASE,
)

SCAFFOLDING_LEAK_RE = re.compile(
    r"(?:^\s*(?:\*\*|__)?Paragraph\s+\d+\s*:|^\s*(?:\*\*|__)?(?:Claim|Evidence|Reasoning|Role)\s*:|\bFollowing\s+the\s+CER\b|\bLet\s+me\s+first\s+analyze\b)",
    re.IGNORECASE | re.MULTILINE,
)

MD_DASH_TABLE_CELL_RE = re.compile(r"\|\s*--\s*\|")
LATEX_DASH_TABLE_CELL_RE = re.compile(r"(?:&\s*--\s*(?:&|\\\\))")

UNRESOLVED_POLISH_NOTE_RE = re.compile(
    r"\(\s*add\s+(?:supporting\s+data|exact\s+parameter/test)[^)]*\)|\[\s*(?:todo|to\s+be\s+verified|citation\s+needed)\s*\]",
    re.IGNORECASE,
)

CITE_TOKEN_RE = re.compile(
    r"\\(?:cite|parencite|textcite|autocite|footcite)[a-zA-Z*]*(?:\[[^\]]*\])*\{[^}]+\}|\[@[a-zA-Z0-9_:-]+(?:\s*;\s*@[a-zA-Z0-9_:-]+)*\]|\[(?:\d+(?:\s*[,–-]\s*\d+)*)\]"
)

NUMERIC_TOKEN_RE = re.compile(
    r"(?<![a-zA-Z0-9_\\])\d+(?:\.\d+)?(?:\\?%)?(?![a-zA-Z0-9_])"
)


def _norm_num_token(tok: str) -> str:
    return tok.replace("\\%", "%")

STRONG_EPISTEMIC_RE = re.compile(
    r"\b(prove|proves|proved|demonstrate|demonstrates|demonstrated|establish|establishes|established|confirm|confirms|confirmed|verify|verifies|verified|determine|determines|determined|show|shows|showed|reveal|reveals|revealed|guarantee|guarantees|guaranteed|undeniably|conclusively)\b",
    re.IGNORECASE,
)
MEDIUM_EPISTEMIC_RE = re.compile(
    r"\b(indicate|indicates|indicated|support|supports|supported|suggest|suggests|suggested|correlate|correlates|correlated|align|aligns|aligned|consistent\s+with|exhibit|exhibits|exhibited|yield|yields|yielded|observe|observes|observed|achieve|achieves|achieved)\b",
    re.IGNORECASE,
)
WEAK_EPISTEMIC_RE = re.compile(
    r"\b(may|might|could|appear|appears|appeared|seem|seems|seemed|hypothesize|hypothesizes|hypothesized|postulate|postulates|postulated|speculate|speculates|speculated|posit|posits|preliminary|plausible|plausibly|tentatively)\b",
    re.IGNORECASE,
)

OVERCLAIM_SOLVE_RE = re.compile(
    r"\b(?:we\s+solve|completely\s+solves|fully\s+solves|proves\s+conclusively|undeniable\s+proof)\b",
    re.IGNORECASE,
)
SOTA_RE = re.compile(r"\bstate-of-the-art\b|\bSOTA\b", re.IGNORECASE)
QUALIFIED_SOTA_CONTEXT_RE = re.compile(
    r"\b(?:on|in|across|over|for|benchmark|dataset|table|fig|figure)\b|\\cite|\[\d+\]",
    re.IGNORECASE,
)
VAGUE_CONTRIB_DRAFT_RE = re.compile(
    r"\b(?:extensive\s+experiments\s+demonstrate\s+the\s+effectiveness|we\s+provide\s+a\s+comprehensive\s+analysis|(?:effectively|seamlessly)\s+(?:handles?|manages?|deals?\s+with))\b",
    re.IGNORECASE,
)

UNANCHORED_GAIN_RE = re.compile(
    r"(?:\b(?:improves?|reduces?|increases?|decreases?|outperforms?|speedup\s+of)\b[^.?!]*?\b\d+(?:\.\d+)?(?:\s*%|\s*x\b)|(?:[+-]\s*\d+(?:\.\d+)?\s*%|\b\d+(?:\.\d+)?x\s+speedup\b))",
    re.IGNORECASE,
)
COMPARATOR_CONTEXT_RE = re.compile(
    r"\b(?:over|vs\.?|versus|compared\s+(?:to|with)|relative\s+to|against|from\s+\d|baseline|prior)\b",
    re.IGNORECASE,
)

REBUTTAL_HEADER_RE = re.compile(
    r"^(?:#{1,6}\s*|\*\*|__)?.*?\b(R\d+\.(?:W|Q)\d+)\b",
    re.IGNORECASE | re.MULTILINE,
)

DEFENSIVE_REBUTTAL_RE = re.compile(
    r"\b(?:you\s+misunderstood|the\s+reviewer\s+misunderstood|you\s+missed|obviously|as\s+we\s+already\s+stated|clearly\s+you)\b",
    re.IGNORECASE,
)

BARE_FUTURE_WORK_RE = re.compile(
    r"\b(?:we\s+will\s+leave\s+[^.?!]*?\bto\s+future\s+work|left\s+for\s+future\s+work|address\s+this\s+in\s+future\s+work)\b",
    re.IGNORECASE,
)

BARE_REVISION_PROMISE_RE = re.compile(
    r"\b(?:we\s+will|we\s+plan\s+to)\s+(?:revise|update|clarify|add|include|expand|modify)\b",
    re.IGNORECASE,
)
INLINE_REVISION_MARKER_RE = re.compile(
    r"(?:^\s*>|\\textcolor\{blue\}|\bInline\s+revision\b|\bEvidence\s+and\s+inline\s+revision\b|^\s*\|.+\|\s*$)",
    re.IGNORECASE | re.MULTILINE,
)

ABBREVIATIONS = {
    "fig.",
    "figs.",
    "eq.",
    "eqs.",
    "tab.",
    "al.",
    "e.g.",
    "i.e.",
    "vs.",
    "cf.",
    "dr.",
    "prof.",
    "inc.",
    "ltd.",
    "no.",
    "vol.",
    "pp.",
    "approx.",
    "ca.",
}


def split_sentences(paragraph: str) -> list[str]:
    """Split a paragraph into clean sentences while respecting academic abbreviations."""
    cleaned = re.sub(r"\s+", " ", paragraph.strip())
    if not cleaned:
        return []

    tokens = cleaned.split(" ")
    sentences: list[str] = []
    current: list[str] = []

    for idx, tok in enumerate(tokens):
        current.append(tok)
        stripped = tok.rstrip("\"'”’)]}")
        lower_tok = stripped.lower()
        if lower_tok in ABBREVIATIONS:
            continue
        if re.search(r"[.!?]$", stripped):
            if idx + 1 < len(tokens):
                next_tok = tokens[idx + 1].lstrip("\"'“‘([{")
                if next_tok and (next_tok[0].isupper() or next_tok[0].isdigit() or next_tok.startswith("\\")):
                    sentences.append(" ".join(current).strip())
                    current = []
            else:
                sentences.append(" ".join(current).strip())
                current = []

    if current:
        sentences.append(" ".join(current).strip())
    return [s for s in sentences if s]


def is_non_prose_block(block: str) -> bool:
    """Return True if a text block is a table, code fence, figure caption, list, or math block."""
    lines = [ln.strip() for ln in block.strip().splitlines() if ln.strip()]
    if not lines:
        return True
    first = lines[0]
    if first.startswith(("```", "$$", "\\begin{", "|", "---", "<!--")):
        return True
    if all(ln.startswith(("-", "*", "|", ">")) or re.match(r"^\d+\.\s", ln) for ln in lines):
        return True
    if re.match(r"^(\*\*|__)?(Figure|Fig\.?|Table)\s+\d+", first, re.IGNORECASE):
        return True
    if first.startswith("\\caption{"):
        return True
    return False


def parse_sections_and_paragraphs(text: str) -> list[dict[str, Any]]:
    """Parse Markdown or LaTeX manuscript text into sections and prose paragraphs."""
    lines = text.splitlines()
    sections: list[dict[str, Any]] = []
    current_section: dict[str, Any] = {
        "level": 1,
        "heading": "Preamble / Abstract",
        "paragraphs": [],
    }
    buffer: list[str] = []
    in_code_fence = False

    def flush_paragraph() -> None:
        nonlocal buffer
        if not buffer:
            return
        raw_block = "\n".join(buffer).strip()
        buffer = []
        if not raw_block or is_non_prose_block(raw_block):
            return
        sents = split_sentences(raw_block)
        if not sents:
            return
        current_section["paragraphs"].append(
            {
                "paragraph_index": len(current_section["paragraphs"]) + 1,
                "sentence_count": len(sents),
                "topic_sentence": sents[0],
                "transition_sentence": sents[-1],
                "Single_sentence_paragraph": len(sents) == 1,
                "sentences": sents,
                "raw_text": re.sub(r"\s+", " ", raw_block),
            }
        )

    sec_counters = [0, 0, 0]

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            buffer.append(line)
            continue
        if in_code_fence:
            buffer.append(line)
            continue

        md_match = MD_HEADING_RE.match(stripped)
        latex_match = LATEX_HEADING_RE.match(stripped)
        if md_match or latex_match:
            flush_paragraph()
            if current_section["paragraphs"] or current_section["heading"] != "Preamble / Abstract":
                sections.append(current_section)
            sec_num_str: str | None = None
            sec_label: str | None = None
            if md_match:
                level = len(md_match.group(1))
                heading = md_match.group(2).strip()
                m_explicit = re.match(r"^(\d+(?:\.\d+)*)\b", heading)
                if m_explicit:
                    sec_num_str = m_explicit.group(1)
            else:
                sec_type = latex_match.group(1)  # type: ignore[union-attr]
                is_starred = bool(latex_match.group(2))  # type: ignore[union-attr]
                level = 1 if sec_type == "section" else (2 if sec_type == "subsection" else 3)
                heading = latex_match.group(3).strip()  # type: ignore[union-attr]
                sec_label = (latex_match.group(4) or "").strip() or None  # type: ignore[union-attr]
                if not is_starred:
                    if level == 1:
                        sec_counters[0] += 1
                        sec_counters[1] = 0
                        sec_counters[2] = 0
                        sec_num_str = str(sec_counters[0])
                    elif level == 2:
                        if sec_counters[0] == 0:
                            sec_counters[0] = 1
                        sec_counters[1] += 1
                        sec_counters[2] = 0
                        sec_num_str = f"{sec_counters[0]}.{sec_counters[1]}"
                    else:
                        if sec_counters[0] == 0:
                            sec_counters[0] = 1
                        if sec_counters[1] == 0:
                            sec_counters[1] = 1
                        sec_counters[2] += 1
                        sec_num_str = f"{sec_counters[0]}.{sec_counters[1]}.{sec_counters[2]}"
            current_section = {
                "level": level,
                "heading": heading,
                "section_number": sec_num_str,
                "label": sec_label,
                "paragraphs": [],
            }
            continue

        if not stripped:
            flush_paragraph()
        else:
            buffer.append(line)

    flush_paragraph()
    if current_section["paragraphs"] or current_section["heading"] != "Preamble / Abstract" or not sections:
        sections.append(current_section)

    return sections


def extract_topic_sentence_outline(text: str) -> dict[str, Any]:
    """Build Sophie L. Wang's Top-Down Topic-Sentence & Transition Skeleton."""
    sections = parse_sections_and_paragraphs(text)
    outline_sections: list[dict[str, Any]] = []
    total_paragraphs = 0

    for sec in sections:
        para_summaries = []
        for p in sec["paragraphs"]:
            total_paragraphs += 1
            para_summaries.append(
                {
                    "paragraph_index": p["paragraph_index"],
                    "sentence_count": p["sentence_count"],
                    "topic_sentence": p["topic_sentence"],
                    "transition_sentence": p["transition_sentence"],
                }
            )
        outline_sections.append(
            {
                "level": sec["level"],
                "heading": sec["heading"],
                "paragraph_count": len(para_summaries),
                "paragraphs": para_summaries,
            }
        )

    return {
        "mode": "topic_sentence_outline",
        "section_count": len(outline_sections),
        "total_paragraphs": total_paragraphs,
        "topic_sentence_outline": outline_sections,
    }


def render_outline_markdown(outline_data: dict[str, Any]) -> str:
    """Render the extracted topic-sentence outline into human-readable Markdown."""
    lines: list[str] = []
    lines.append("# Top-Down Topic-Sentence & Transition Skeleton")
    lines.append("")
    lines.append(
        f"- **Sections Parsed:** {outline_data['section_count']} | **Prose Paragraphs:** {outline_data['total_paragraphs']}"
    )
    lines.append("")
    for sec in outline_data["topic_sentence_outline"]:
        hashes = "#" * min(max(sec["level"] + 1, 2), 6)
        lines.append(f"{hashes} {sec['heading']} ({sec['paragraph_count']} paragraphs)")
        lines.append("")
        if not sec["paragraphs"]:
            lines.append("_No prose paragraphs in this section._")
            lines.append("")
            continue
        for p in sec["paragraphs"]:
            lines.append(f"- **Paragraph {p['paragraph_index']} ({p['sentence_count']} sentences):**")
            lines.append(f"  - *Topic (First):* {p['topic_sentence']}")
            if p["sentence_count"] > 1:
                lines.append(f"  - *Transition/Synthesis (Last):* {p['transition_sentence']}")
        lines.append("")
    return "\n".join(lines)


def check_prepositions(text: str, max_chain: int = 4) -> dict[str, Any]:
    """Scan all prose sentences for excessive prepositional chains (>= max_chain)."""
    sections = parse_sections_and_paragraphs(text)
    flagged: list[dict[str, Any]] = []
    total_sentences = 0

    for sec in sections:
        for p in sec["paragraphs"]:
            for s_idx, sent in enumerate(p["sentences"], start=1):
                total_sentences += 1
                matches = [m.group(0) for m in PREPOSITION_PATTERN.finditer(sent)]
                if len(matches) >= max_chain:
                    flagged.append(
                        {
                            "section": sec["heading"],
                            "paragraph_index": p["paragraph_index"],
                            "sentence_index": s_idx,
                            "preposition_count": len(matches),
                            "prepositions": matches,
                            "sentence": sent,
                        }
                    )

    return {
        "mode": "check_prepositions",
        "passed": len(flagged) == 0,
        "max_chain_threshold": max_chain,
        "total_sentences": total_sentences,
        "flagged_count": len(flagged),
        "flagged_sentences": flagged,
    }


def _build_figure_regex(
    fig_id: str,
    index_one_based: int,
    fig_meta: dict[str, Any] | None = None,
    positional_tex_label: str | None = None,
) -> re.Pattern[str]:
    """Build a regex matching Markdown and LaTeX references to a figure ID, ordinal, or role label."""
    num_match = re.search(r"(\d+)", fig_id)
    num_str = num_match.group(1) if num_match else str(index_one_based)
    escaped_id = re.escape(fig_id)
    label_alts: list[str] = [rf"fig:(?:fig)?{re.escape(num_str)}", rf"fig:{escaped_id}"]
    if positional_tex_label:
        label_alts.append(re.escape(positional_tex_label))
    if isinstance(fig_meta, dict):
        for explicit_k in ("label", "latex_label"):
            if fig_meta.get(explicit_k):
                label_alts.append(re.escape(str(fig_meta[explicit_k]).strip()))
        if fig_meta.get("is_teaser") or fig_meta.get("teaser_paradigm") or index_one_based == 1:
            label_alts.append(r"fig:teaser[-_a-zA-Z0-9]*")
        title_low = str(fig_meta.get("title", "")).lower()
        if fig_meta.get("overview_paradigm") or any(
            kw in title_low for kw in ("overview", "architecture", "pipeline", "framework")
        ):
            label_alts.append(r"fig:(?:overview|arch|architecture|pipeline|method|framework)[-_a-zA-Z0-9]*")
    joined_labels = "|".join(dict.fromkeys(label_alts))
    pattern = (
        rf"(?:\b{escaped_id}\b"
        rf"|\bFig(?:ure)?s?\.?(?:~|\s+)(?:\d+\s*(?:and|&|,|-|–)\s*)*{re.escape(num_str)}\b"
        rf"|(?:(?:Figure|Fig\.?)\s*~?\s*)?\\(?:auto|c|C)?ref\{{(?:{joined_labels})\}})"
    )
    return re.compile(pattern, re.IGNORECASE)


def _classify_section_bucket(heading: str) -> str | None:
    h_low = heading.lower()
    if any(k in h_low for k in ("intro", "background", "preamble", "abstract")):
        return "introduction"
    if any(k in h_low for k in ("method", "framework", "approach", "architecture", "benchmark", "pipeline", "model")):
        return "methodology"
    if any(k in h_low for k in ("experiment", "result", "evaluation", "empirical", "case stud", "analysis")):
        return "experiments"
    return None


def check_figure_sync(draft_text: str, storyboard_data: dict[str, Any]) -> dict[str, Any]:
    """Check causal figure citation order, forbid verbatim visual_takeaway copy-paste, and verify logic_skeleton/box/anchor parity."""
    sections = parse_sections_and_paragraphs(draft_text)
    body_paragraphs: list[dict[str, Any]] = []
    headings: list[str] = [sec["heading"] for sec in sections]
    lower_headings: list[str] = [h.lower() for h in headings]

    bucket_texts: dict[str, list[str]] = {
        "introduction": [],
        "methodology": [],
        "experiments": [],
    }

    current_top_bucket: str | None = None
    for sec in sections:
        direct_bucket = _classify_section_bucket(sec["heading"])
        if sec.get("level", 1) <= 2 and direct_bucket is not None:
            current_top_bucket = direct_bucket
        bucket = direct_bucket or current_top_bucket
        sec_text = " ".join(p["raw_text"] for p in sec["paragraphs"])
        if bucket and sec_text:
            bucket_texts[bucket].append(sec_text)
        for p in sec["paragraphs"]:
            body_paragraphs.append(
                {
                    "section": sec["heading"],
                    "paragraph_index": p["paragraph_index"],
                    "text": p["raw_text"],
                }
            )

    combined_body = "\n\n".join(bp["text"] for bp in body_paragraphs)
    full_lower = draft_text.lower()
    figures = storyboard_data.get("figures", [])

    errors: list[str] = []
    warnings: list[str] = []
    citation_order_report: list[dict[str, Any]] = []

    last_first_pos = -1
    last_fig_id = None

    anchors_to_check: list[tuple[str, str]] = []
    top_anchor = str(storyboard_data.get("running_example_anchor", "")).strip()
    if top_anchor:
        anchors_to_check.append(("top_level", top_anchor))

    tex_fig_labels: list[str] = []
    for fm in re.finditer(r"\\begin\{figure\*?\}([\s\S]*?)\\end\{figure\*?\}", draft_text):
        lm = re.search(r"\\label\{([^}]+)\}", fm.group(1))
        tex_fig_labels.append(lm.group(1).strip() if lm else "")

    for idx, fig in enumerate(figures, start=1):
        fid = str(fig.get("id", f"Fig{idx}"))
        pos_lbl = tex_fig_labels[idx - 1] if idx - 1 < len(tex_fig_labels) and tex_fig_labels[idx - 1] else None
        regex = _build_figure_regex(fid, idx, fig_meta=fig if isinstance(fig, dict) else None, positional_tex_label=pos_lbl)
        matches = list(regex.finditer(combined_body))

        if not matches:
            errors.append(f"[{fid}] Figure is not referenced anywhere in the manuscript body paragraphs.")
            citation_order_report.append(
                {
                    "figure_id": fid,
                    "mention_count": 0,
                    "first_char_offset": None,
                }
            )
        else:
            first_pos = matches[0].start()
            citation_order_report.append(
                {
                    "figure_id": fid,
                    "mention_count": len(matches),
                    "first_char_offset": first_pos,
                    "first_match_text": matches[0].group(0),
                }
            )

            if first_pos < last_first_pos and last_fig_id is not None:
                errors.append(
                    f"[{fid}] Out-of-order figure citation: '{fid}' is referenced at offset {first_pos} before '{last_fig_id}' (offset {last_first_pos}). Cite figures in causal order 1 -> 2 -> ... -> N."
                )
            else:
                last_first_pos = first_pos
                last_fig_id = fid

        visual_takeaway = re.sub(r"\s+", " ", str(fig.get("visual_takeaway", "")).strip())
        if len(visual_takeaway) >= 25:
            norm_takeaway = visual_takeaway.lower().rstrip(".")
            for bp in body_paragraphs:
                norm_para = bp["text"].lower()
                if norm_takeaway in norm_para:
                    errors.append(
                        f"[{fid}] Verbatim copy-paste detected in section '{bp['section']}' (paragraph {bp['paragraph_index']}): 'visual_takeaway' must stay in the self-contained visual/caption channel while body text develops the 3-pillar 'written_narrative_role'."
                    )

        comp_boxes = fig.get("component_boxes")
        if isinstance(comp_boxes, list):
            for box in comp_boxes:
                box_str = str(box).strip()
                if box_str and not any(box_str.lower() in h for h in lower_headings):
                    errors.append(
                        f"[{fid}] Overview component_box '{box_str}' does not match any Methodology section/subsection heading in the manuscript."
                    )

        fig_anchor = str(fig.get("running_example_anchor", "")).strip()
        if fig_anchor:
            anchors_to_check.append((fid, fig_anchor))

    for src_id, anchor_val in anchors_to_check:
        anchor_low = anchor_val.lower()
        present_buckets = [b for b, txts in bucket_texts.items() if txts]
        if len(present_buckets) == 3:
            missing_buckets = [
                b for b in ("introduction", "methodology", "experiments")
                if anchor_low not in " ".join(bucket_texts[b]).lower()
            ]
            if missing_buckets:
                errors.append(
                    f"[{src_id}] running_example_anchor '{anchor_val}' is missing from manuscript section group(s): {missing_buckets} (must recur across Introduction, Methodology, and Experiments)."
                )
        elif anchor_low not in full_lower:
            errors.append(
                f"[{src_id}] running_example_anchor '{anchor_val}' does not appear anywhere in the manuscript."
            )

    skeleton = storyboard_data.get("logic_skeleton")
    if isinstance(skeleton, dict):
        for mod in skeleton.get("methodology_modules", []):
            if isinstance(mod, dict):
                mname = str(mod.get("name", "")).strip()
                if mname and not any(mname.lower() in h for h in lower_headings):
                    errors.append(
                        f"[logic_skeleton] Methodology module '{mname}' does not appear in any manuscript section/subsection heading."
                    )

        computed_sec_nums = {
            str(s["section_number"]) for s in sections if s.get("section_number")
        }
        for idx, contrib in enumerate(skeleton.get("contributions", []), start=1):
            if isinstance(contrib, dict):
                sec_ref = str(contrib.get("section_ref") or contrib.get("target_section") or "").strip()
                if sec_ref:
                    sec_num_m = re.search(r"(\d+(?:\.\d+)?)", sec_ref)
                    ref_found = sec_ref.lower() in full_lower or any(
                        sec_ref.lower() in h for h in lower_headings
                    )
                    if not ref_found and sec_num_m:
                        num_tok = sec_num_m.group(1)
                        ref_found = (
                            num_tok in computed_sec_nums
                            or any(num_tok in h for h in lower_headings)
                            or (f"section {num_tok}" in full_lower)
                            or (f"section~{num_tok}" in full_lower)
                        )
                    if not ref_found:
                        errors.append(
                            f"[logic_skeleton] Contribution {idx} section_ref '{sec_ref}' is not referenced or matched by any heading in the manuscript."
                        )

    return {
        "mode": "check_figure_sync",
        "passed": len(errors) == 0,
        "figure_count": len(figures),
        "citations": citation_order_report,
        "errors": errors,
        "warnings": warnings,
    }


def check_evidence_hygiene(draft_text: str, mode: str = "draft") -> dict[str, Any]:
    """Deterministically audit write-time evidence hygiene (--check-evidence-hygiene)."""
    errors: list[str] = []
    warnings: list[str] = []

    placeholder_hits: list[dict[str, Any]] = []
    scaffolding_hits: list[dict[str, Any]] = []
    dash_table_hits: list[dict[str, Any]] = []

    for line_no, line in enumerate(draft_text.splitlines(), start=1):
        for m in BRACKET_PLACEHOLDER_RE.finditer(line):
            hit = {"line": line_no, "match": m.group(0), "context": line.strip()}
            placeholder_hits.append(hit)
            errors.append(
                f"[Line {line_no}] Forbidden bracketed placeholder '{m.group(0)}' detected: {line.strip()}"
            )

        for m in SCAFFOLDING_LEAK_RE.finditer(line):
            hit = {"line": line_no, "match": m.group(0), "context": line.strip()}
            scaffolding_hits.append(hit)
            errors.append(
                f"[Line {line_no}] Leaked internal scaffolding label '{m.group(0)}' detected: {line.strip()}"
            )

        is_md_separator = bool(re.match(r"^\s*\|[\s:|-]+\|\s*$", line))
        if not is_md_separator and (
            MD_DASH_TABLE_CELL_RE.search(line) or LATEX_DASH_TABLE_CELL_RE.search(line)
        ):
            hit = {"line": line_no, "context": line.strip()}
            dash_table_hits.append(hit)
            if mode == "final":
                errors.append(
                    f"[Line {line_no}] Unresolved '--' placeholder table cell in final mode: {line.strip()}"
                )
            else:
                warnings.append(
                    f"[Line {line_no}] Draft placeholder '--' table cell present (allowed in draft mode, blocks final mode)."
                )

    # Check bidirectional numeric [N] citations when a Markdown References section exists
    ref_split = re.split(
        r"^(?:#{1,3}\s+References|\\begin\{thebibliography\})",
        draft_text,
        maxsplit=1,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    missing_in_refs: list[int] = []
    uncited_refs: list[int] = []

    if len(ref_split) == 2:
        body_part, ref_part = ref_split[0], ref_split[1]
        body_no_code = re.sub(r"```.*?```", "", body_part, flags=re.DOTALL)
        cited_nums: set[int] = set()
        for m in re.finditer(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]", body_no_code):
            raw_inner = m.group(1)
            for part in re.split(r"\s*,\s*", raw_inner):
                rng = re.split(r"\s*[–-]\s*", part)
                if len(rng) == 2 and rng[0].isdigit() and rng[1].isdigit():
                    cited_nums.update(range(int(rng[0]), int(rng[1]) + 1))
                elif part.isdigit():
                    cited_nums.add(int(part))

        defined_nums: set[int] = set()
        for line in ref_part.splitlines():
            m_br = re.match(r"^\s*(?:[-*]\s*)?\[(\d+)\]\s+\S+", line)
            m_dot = re.match(r"^\s*(\d+)\.\s+\S+", line)
            if m_br:
                defined_nums.add(int(m_br.group(1)))
            elif m_dot:
                defined_nums.add(int(m_dot.group(1)))

        if cited_nums or defined_nums:
            missing_in_refs = sorted(cited_nums - defined_nums)
            uncited_refs = sorted(defined_nums - cited_nums)
            if missing_in_refs:
                errors.append(
                    f"In-text numeric citations missing from References list: {missing_in_refs}"
                )
            if uncited_refs:
                errors.append(
                    f"Reference list entries never cited in manuscript body: {uncited_refs}"
                )

    return {
        "mode": "check_evidence_hygiene",
        "draft_mode": mode,
        "passed": len(errors) == 0,
        "placeholder_count": len(placeholder_hits),
        "scaffolding_leak_count": len(scaffolding_hits),
        "dash_table_cell_count": len(dash_table_hits),
        "missing_in_references": missing_in_refs,
        "uncited_references": uncited_refs,
        "errors": errors,
        "warnings": warnings,
    }


def _sentence_epistemic_tier(sentence: str) -> tuple[str | None, str | None]:
    """Return ('Strong'|'Medium'|'Weak'|None, matched_verb)."""
    m_weak = WEAK_EPISTEMIC_RE.search(sentence)
    m_strong = STRONG_EPISTEMIC_RE.search(sentence)
    m_med = MEDIUM_EPISTEMIC_RE.search(sentence)
    # Prioritize Weak if hedged ("may demonstrate"), otherwise Strong, then Medium
    if m_weak:
        return "Weak", m_weak.group(0)
    if m_strong:
        return "Strong", m_strong.group(0)
    if m_med:
        return "Medium", m_med.group(0)
    return None, None


def _extract_cite_keys_from_text(text: str) -> set[str]:
    """Extract normalized individual citation keys from LaTeX \\cite{...}, Markdown [@...], and numeric [N] tokens."""
    keys: set[str] = set()
    for m in re.finditer(
        r"\\(?:cite|parencite|textcite|autocite|footcite)[a-zA-Z*]*(?:\[[^\]]*\])*\{([^}]+)\}",
        text,
    ):
        for part in m.group(1).split(","):
            if part.strip():
                keys.add(part.strip())
    for m in re.finditer(r"\[(@[a-zA-Z0-9_:-]+(?:\s*;\s*@[a-zA-Z0-9_:-]+)*)\]", text):
        for part in m.group(1).split(";"):
            tok = part.strip().lstrip("@")
            if tok:
                keys.add(tok)
    for m in re.finditer(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]", text):
        for part in m.group(1).split(","):
            p_clean = part.strip()
            if p_clean:
                keys.add(f"[{p_clean}]")
    return keys


def verify_polish_diff(
    before_text: str,
    after_text: str,
    gaps_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify 100% survival of citations and numbers between before and after drafts, enforce --gaps resolved_cite_key on added citations, and report epistemic modality shifts."""
    errors: list[str] = []
    warnings: list[str] = []

    before_cite_counts = Counter(m.group(0) for m in CITE_TOKEN_RE.finditer(before_text))
    after_cite_counts = Counter(m.group(0) for m in CITE_TOKEN_RE.finditer(after_text))
    before_cites = sorted(before_cite_counts)
    after_cites = sorted(after_cite_counts)
    missing_cites = sorted(set(before_cites) - set(after_cites))
    if missing_cites:
        errors.append(
            f"Citations dropped during polish pass ({len(missing_cites)}): {missing_cites}"
        )
    dropped_cite_instances = {
        k: before_cite_counts[k] - after_cite_counts.get(k, 0)
        for k in before_cites
        if after_cite_counts.get(k, 0) < before_cite_counts[k] and k not in missing_cites
    }
    if dropped_cite_instances:
        warnings.append(
            f"Citation occurrence counts decreased during polish pass: {dropped_cite_instances}"
        )

    before_keys = _extract_cite_keys_from_text(before_text)
    after_keys = _extract_cite_keys_from_text(after_text)
    added_cite_keys = sorted(after_keys - before_keys)
    unauthorized_added_cites: list[str] = []

    allowed_resolved_keys: set[str] = set()
    if gaps_data is not None:
        for list_k in ("gaps", "rewrite_targets"):
            for item in gaps_data.get(list_k) or []:
                if isinstance(item, dict):
                    rk = item.get("resolved_cite_key")
                    if isinstance(rk, str) and rk.strip():
                        allowed_resolved_keys.add(rk.strip())
        if isinstance(gaps_data.get("resolved_cite_keys"), list):
            for rk in gaps_data["resolved_cite_keys"]:
                if isinstance(rk, str) and rk.strip():
                    allowed_resolved_keys.add(rk.strip())

    if added_cite_keys:
        unauthorized_added_cites = [k for k in added_cite_keys if k not in allowed_resolved_keys]
        if unauthorized_added_cites:
            errors.append(
                f"Unauthorized citation key(s) added during polish pass not in verified gaps.json 'resolved_cite_key': {unauthorized_added_cites} (allowed: {sorted(allowed_resolved_keys)})."
            )

    pv = _load_prose_verify()
    b_anchors = pv.extract_anchors(before_text)
    a_anchors = pv.extract_anchors(after_text)
    pv_diff = pv.verify_diff(
        before_text,
        after_text,
        allow_modality_shift=False,
        allow_grounded_evidence=False,
        gaps_data=gaps_data,
    )
    if pv_diff.get("ungrounded_additions"):
        errors.append(
            f"Ungrounded additions injected during polish pass: {pv_diff['ungrounded_additions']}"
        )

    before_num_counts = b_anchors["numbers"]
    after_num_counts = a_anchors["numbers"]
    before_nums = sorted(before_num_counts)
    after_nums = sorted(after_num_counts)
    dropped_nums_map = pv_diff["dropped_anchors"].get("numbers", {})
    missing_nums = sorted(k for k in dropped_nums_map if after_num_counts.get(k, 0) == 0)
    if missing_nums:
        errors.append(
            f"Numeric tokens dropped during polish pass ({len(missing_nums)}): {missing_nums}"
        )
    dropped_num_instances = {
        k: cnt
        for k, cnt in dropped_nums_map.items()
        if k not in missing_nums
    }
    if dropped_num_instances:
        warnings.append(
            f"Numeric token occurrence counts decreased during polish pass: {dropped_num_instances}"
        )

    for bucket in (
        "superlatives_ranks",
        "scope_cadence",
        "negations",
        "comparatives",
        "paired_rationales",
        "closed_lists",
        "hedges",
    ):
        missing_b = pv_diff["dropped_anchors"].get(bucket, {})
        if missing_b:
            errors.append(
                f"Anchor class '{bucket}' dropped during polish pass: {missing_b}"
            )
    if pv_diff["modality_escalations"]:
        errors.append(
            f"Silent epistemic modality escalation (T3 -> T1) detected during polish pass: {pv_diff['modality_escalations']}"
        )

    for m in UNRESOLVED_POLISH_NOTE_RE.finditer(after_text):
        errors.append(f"Unresolved placeholder left in polished draft: '{m.group(0)}'")

    before_spans, before_masked = extract_protected_spans(before_text)
    after_spans, after_masked = extract_protected_spans(after_text)
    span_diff = diff_protected_spans(
        before_text,
        after_text,
        before_spans,
        after_spans,
        allowed_added_cite_keys=allowed_resolved_keys if gaps_data is not None else None,
    )
    errors.extend(span_diff["error_messages"])

    before_sents = split_sentences(re.sub(r"\s+", " ", before_text))
    after_sents = split_sentences(re.sub(r"\s+", " ", after_text))

    modality_shifts: list[dict[str, str]] = []
    pair_count = min(len(before_sents), len(after_sents))
    for i in range(pair_count):
        b_sent = before_sents[i]
        a_sent = after_sents[i]
        b_tier, b_verb = _sentence_epistemic_tier(b_sent)
        a_tier, a_verb = _sentence_epistemic_tier(a_sent)
        if b_tier and a_tier and b_tier != a_tier:
            shift_str = f"{b_tier} ('{b_verb}') -> {a_tier} ('{a_verb}')"
            modality_shifts.append(
                {
                    "before": b_sent,
                    "after": a_sent,
                    "modality_shift": shift_str,
                }
            )
            warnings.append(f"Epistemic modality shift detected: {shift_str}")

    table_lines = [
        "| Before | After | Modality Shift |",
        "|---|---|---|",
    ]
    for row in modality_shifts:
        b_clean = row["before"].replace("|", "\\|")
        a_clean = row["after"].replace("|", "\\|")
        table_lines.append(f"| {b_clean} | {a_clean} | {row['modality_shift']} |")

    return {
        "mode": "verify_polish_diff",
        "passed": len(errors) == 0,
        "before_citation_count": len(before_cites),
        "after_citation_count": len(after_cites),
        "missing_citations": missing_cites,
        "added_cite_keys": added_cite_keys,
        "unauthorized_added_citations": unauthorized_added_cites,
        "dropped_cite_instances": dropped_cite_instances,
        "before_numeric_count": len(before_nums),
        "after_numeric_count": len(after_nums),
        "missing_numbers": missing_nums,
        "dropped_num_instances": dropped_num_instances,
        "modality_shift_count": len(modality_shifts),
        "modality_shifts": modality_shifts,
        "modality_shift_table": "\n".join(table_lines),
        "anchor_diff": pv_diff,
        "protected_span_violations": span_diff["violations"],
        "protected_span_counts": {
            "before": sum(sum(c.values()) for c in before_spans.values()),
            "after": sum(sum(c.values()) for c in after_spans.values()),
            "masked_len_delta": len(after_masked) - len(before_masked),
        },
        "errors": errors,
        "warnings": warnings,
    }


def export_section_contract(
    outline_data: dict[str, Any],
    storyboard_data: dict[str, Any] | None = None,
    paper_data: dict[str, Any] | None = None,
    handoff_data: dict[str, Any] | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Deterministically bridge Stage 3/5 paper artifacts into prose Mode 2B SECTION_CONTRACT.json."""
    pv = _load_prose_verify()
    sb_merged: dict[str, Any] | None = dict(storyboard_data) if isinstance(storyboard_data, dict) else None
    if isinstance(paper_data, dict):
        if sb_merged is None:
            sb_merged = {}
        hm = dict(sb_merged.get("headline_metrics") or {}) if isinstance(sb_merged.get("headline_metrics"), dict) else {}
        for k in ("winner", "control_best"):
            if k not in hm and isinstance(paper_data.get(k), dict):
                hm[k] = paper_data[k]
        if hm:
            sb_merged["headline_metrics"] = hm
    contract = pv.adapt_outline_to_contract(
        outline_data=outline_data,
        storyboard_data=sb_merged,
        handoff_data=handoff_data,
        language=language,
    )
    val = pv.validate_contract(contract)
    if not val["passed"]:
        raise ValueError(f"Exported SECTION_CONTRACT.json failed validation: {val['errors']}")
    return contract


_COLD_READER_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "over", "under",
    "across", "using", "through", "between", "their", "which", "where", "when",
    "while", "these", "those", "have", "been", "does", "paper", "method", "model",
    "models", "approach", "system", "proposed", "show", "shows", "trang", "trong",
    "nhưng", "bằng", "việc", "những", "được", "giúp",
}


def _cold_reader_content_tokens(text: str) -> set[str]:
    toks = re.findall(r"[a-zA-Z0-9_\u00C0-\u1EF9]{3,}", (text or "").lower())
    return {t for t in toks if t not in _COLD_READER_STOPWORDS}


def check_cold_reader_report(
    report_data: dict[str, Any],
    storyboard_data: dict[str, Any],
    min_recall: float = 0.25,
) -> dict[str, Any]:
    """Validate stateless Blind Pass C1 Cold-Reader report before Stage 6 academic polish."""
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(report_data, dict):
        return {
            "mode": "check_cold_reader",
            "passed": False,
            "errors": ["Cold-Reader report must be a JSON object."],
            "warnings": [],
        }

    if report_data.get("isolated_input_confirmed") is not True:
        errors.append(
            "Cold-Reader isolation gate failed: 'isolated_input_confirmed' must be strictly true (verifier must withhold storyboard.json, prose_outline.json, and paper_data.json)."
        )

    reconstructed = str(
        report_data.get("reconstructed_key_idea")
        or report_data.get("reconstructed_thesis")
        or ""
    ).strip()
    if not reconstructed:
        errors.append("Missing non-empty 'reconstructed_key_idea' (or 'reconstructed_thesis') in Cold-Reader report.")

    ls = storyboard_data.get("logic_skeleton") if isinstance(storyboard_data, dict) and isinstance(storyboard_data.get("logic_skeleton"), dict) else {}
    target_idea = str(
        ls.get("key_idea_or_goal")
        or ls.get("key_idea")
        or ls.get("approach")
        or (storyboard_data.get("core_thesis") if isinstance(storyboard_data, dict) else "")
        or ""
    ).strip()

    target_tokens = _cold_reader_content_tokens(target_idea)
    rec_tokens = _cold_reader_content_tokens(reconstructed)
    recall = (len(target_tokens & rec_tokens) / len(target_tokens)) if target_tokens else (1.0 if rec_tokens else 0.0)
    if target_tokens and recall < min_recall:
        errors.append(
            f"Cold-Reader key-idea recall {recall:.3f} below {min_recall:.2f} threshold against storyboard key idea (matched={sorted(target_tokens & rec_tokens)}, expected={sorted(target_tokens)})."
        )

    defect_lists: dict[str, list[Any]] = {}
    for field in (
        "ghost_symbols_or_acronyms",
        "cross_section_contradictions",
        "strawman_or_overclaim_quotes",
    ):
        val = report_data.get(field, [])
        if not isinstance(val, list):
            errors.append(f"Field '{field}' must be a JSON list.")
            defect_lists[field] = [val]
        else:
            defect_lists[field] = val
            if len(val) > 0:
                errors.append(f"Cold-Reader flagged {len(val)} '{field}' item(s) requiring surgical repair before Stage 6: {val}")

    return {
        "mode": "check_cold_reader",
        "passed": len(errors) == 0,
        "isolated_input_confirmed": report_data.get("isolated_input_confirmed") is True,
        "key_idea_token_recall": round(recall, 4),
        "matched_tokens": sorted(target_tokens & rec_tokens),
        "defect_counts": {k: len(v) for k, v in defect_lists.items()},
        "errors": errors,
        "warnings": warnings,
    }


PRESUB_PARADIGM_MAP = {
    "stem": "stem",
    "theory": "theory",
    "social_science": "social_science",
    "econ_finance": "econ_finance",
    "finance_economics": "econ_finance",
    "humanities": "law",
    "law": "law",
}


def _normalize_presub_paradigm(raw: str) -> str:
    norm = re.sub(r"[\s&-]+", "_", str(raw or "stem").strip().lower()).strip("_")
    norm = re.sub(r"_+", "_", norm)
    if norm not in PRESUB_PARADIGM_MAP:
        raise ValueError(
            f"Unsupported --paradigm '{raw}'. Allowed: STEM, Theory, Social_Science, Finance_Economics, Humanities, Law (or lowercase)."
        )
    return PRESUB_PARADIGM_MAP[norm]


def check_pre_submission(
    draft_text: str,
    storyboard_data: dict[str, Any] | None = None,
    paradigm: str = "stem",
) -> dict[str, Any]:
    """Run Stage 7 72h Pre-Submission audit checks and produce quote-backed CRITICAL/MAJOR/MINOR findings."""
    paradigm = _normalize_presub_paradigm(paradigm)
    findings: list[dict[str, str]] = []

    def add_finding(severity: str, category: str, quote: str, fix: str) -> None:
        findings.append(
            {
                "severity": severity,
                "category": category,
                "quote": quote,
                "suggested_fix": fix,
            }
        )

    # 1. Evidence hygiene check (final mode)
    hygiene = check_evidence_hygiene(draft_text, mode="final")
    for err in hygiene["errors"]:
        add_finding(
            "CRITICAL",
            "evidence_hygiene",
            err,
            "Remove all bracketed placeholders, scaffolding labels, and unresolved '--' table cells before submission.",
        )

    # 2. Storyboard figure & logic_skeleton sync check
    if storyboard_data is not None:
        sync_rep = check_figure_sync(draft_text, storyboard_data)
        for err in sync_rep["errors"]:
            sev = "CRITICAL" if "section_ref" in err or "not referenced" in err else "MAJOR"
            add_finding(
                sev,
                "storyboard_sync",
                err,
                "Synchronize manuscript headings, section pointers, figure citations, and running_example_anchor with storyboard.json.",
            )

    # 3. Overclaim phrases
    for line_no, line in enumerate(draft_text.splitlines(), start=1):
        if OVERCLAIM_SOLVE_RE.search(line):
            add_finding(
                "MAJOR",
                "overclaim_verb",
                line.strip(),
                f"[Line {line_no}] Replace absolute claim ('we solve' / 'proves conclusively') with bounded empirical verb ('improves', 'reduces error by X% on Y').",
            )
        if SOTA_RE.search(line):
            for sent in split_sentences(line):
                if SOTA_RE.search(sent) and not QUALIFIED_SOTA_CONTEXT_RE.search(sent):
                    add_finding(
                        "MAJOR",
                        "unqualified_sota",
                        sent.strip(),
                        f"[Line {line_no}] Qualify 'state-of-the-art' with the specific benchmark, metric, and citation.",
                    )
        if VAGUE_CONTRIB_DRAFT_RE.search(line):
            add_finding(
                "MAJOR",
                "vague_contribution",
                line.strip(),
                f"[Line {line_no}] Replace vague contribution or bare cover-verb phrasing with concrete mechanism, dataset count, baseline count, and headline metric delta.",
            )
        if UNANCHORED_GAIN_RE.search(line):
            for sent in split_sentences(line):
                if UNANCHORED_GAIN_RE.search(sent) and not COMPARATOR_CONTEXT_RE.search(sent):
                    add_finding(
                        "MINOR",
                        "unanchored_comparative_number",
                        sent.strip(),
                        f"[Line {line_no}] Anchor relative percentage or speedup claim to an explicit same-state reference baseline/denominator ('over', 'vs.', 'compared to', or 'from X to Y').",
                    )

    # 4. Unreferenced numbered equations (\begin{equation} ... \end{equation})
    eq_blocks = list(
        re.finditer(r"\\begin\{equation\}(.*?)\\end\{equation\}", draft_text, flags=re.DOTALL)
    )
    for idx, eq_m in enumerate(eq_blocks, start=1):
        eq_body = eq_m.group(1)
        lbl_m = re.search(r"\\label\{([^}]+)\}", eq_body)
        snippet = re.sub(r"\s+", " ", eq_m.group(0).strip())[:120]
        if not lbl_m:
            add_finding(
                "MAJOR",
                "unreferenced_equation",
                snippet,
                f"Equation #{idx} uses numbered \\begin{{equation}} without a \\label{{...}}. Either add \\label and cite it via \\eqref{{...}} in prose or switch to \\begin{{equation*}}.",
            )
        else:
            lbl = lbl_m.group(1)
            ref_re = re.compile(rf"\\(?:eq|auto|c|C)?ref\{{[^}}]*\b{re.escape(lbl)}\b[^}}]*\}}")
            if not ref_re.search(draft_text):
                add_finding(
                    "MAJOR",
                    "unreferenced_equation",
                    snippet,
                    f"Equation label '{lbl}' is never referenced via \\ref{{{lbl}}}, \\eqref{{{lbl}}}, or \\cref{{{lbl}}} in the manuscript.",
                )

    # 5. Paradigm-aware ablation / robustness attribution check
    exempt_ablation_paradigms = {"theory", "law", "social_science"}
    pure_benchmark_without_method = False
    if isinstance(storyboard_data, dict):
        pillars = storyboard_data.get("five_pillars")
        if isinstance(pillars, dict) and pillars.get("companion_method") in (False, None, "none", ""):
            pure_benchmark_without_method = True
    if paradigm not in exempt_ablation_paradigms and not pure_benchmark_without_method:
        if paradigm == "econ_finance":
            has_ablation = bool(
                re.search(
                    r"\b(?:ablation|ablate|robustness|placebo|sensitivity|identification|instrumental\s+variable|difference-in-differences|alternative\s+specification|specification)\b",
                    draft_text,
                    re.IGNORECASE,
                )
            )
        else:
            has_ablation = bool(
                re.search(
                    r"\b(?:ablation|ablate|w/o\s+\w+|without\s+module|component\s+removal|-A\b)\b",
                    draft_text,
                    re.IGNORECASE,
                )
            )
        if not has_ablation:
            add_finding(
                "MAJOR",
                "attribution_unverified",
                "No ablation study or component-isolation experiment detected in manuscript.",
                f"For paradigm='{paradigm}', include an ablation study (All / -A / -B / -C) isolating the core mechanism from peripheral confounders.",
            )

    # 6. Preposition clutter check (MINOR)
    prep_rep = check_prepositions(draft_text, max_chain=4)
    for item in prep_rep["flagged_sentences"][:5]:
        add_finding(
            "MINOR",
            "preposition_clutter",
            item["sentence"],
            f"Trim prepositional chain ({item['preposition_count']} prepositions in section '{item['section']}').",
        )

    critical_count = sum(1 for f in findings if f["severity"] == "CRITICAL")
    major_count = sum(1 for f in findings if f["severity"] == "MAJOR")
    minor_count = sum(1 for f in findings if f["severity"] == "MINOR")
    ready_to_submit = critical_count == 0 and major_count <= 2

    return {
        "mode": "check_pre_submission",
        "paradigm": paradigm,
        "ready_to_submit": ready_to_submit,
        "critical_count": critical_count,
        "major_count": major_count,
        "minor_count": minor_count,
        "finding_count": len(findings),
        "findings": findings,
    }


def check_rebuttal(
    rebuttal_text: str,
    manuscript_text: str,
    storyboard_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit Stage 8A written peer-review rebuttal against manuscript and storyboard invariants."""
    errors: list[str] = []
    warnings: list[str] = []

    matches = list(REBUTTAL_HEADER_RE.finditer(rebuttal_text))
    if not matches:
        errors.append(
            "No 'R?.W?' or 'R?.Q?' concern headers found in rebuttal document (expected headers like '### R1.W1' or '**R2.Q1**')."
        )

    blocks: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        concern_id = m.group(1).upper()
        line_end = rebuttal_text.find("\n", m.end())
        start_pos = line_end + 1 if line_end != -1 else m.end()
        end_pos = matches[idx + 1].start() if idx + 1 < len(matches) else len(rebuttal_text)
        body = rebuttal_text[start_pos:end_pos].strip()
        blocks.append({"concern_id": concern_id, "body": body})
        if len(body) < 15:
            errors.append(f"[{concern_id}] Concern header has an empty or stub response block.")
        elif BARE_REVISION_PROMISE_RE.search(body) and not INLINE_REVISION_MARKER_RE.search(body):
            errors.append(
                f"[{concern_id}] Bare revision promise ('we will revise/update/clarify/expand') without an inline revision block (quote '>', \\textcolor{{blue}}, table '|', or 'Inline revision' marker) triggers the OpenReview Bare-Promise Penalty (-14.6% to -16.7%)."
            )

    ms_lower = manuscript_text.lower()
    ms_numbers = {_norm_num_token(m.group(0)) for m in NUMERIC_TOKEN_RE.finditer(manuscript_text)}
    if storyboard_data is not None:
        sb_str = json.dumps(storyboard_data)
        ms_numbers.update(_norm_num_token(m.group(0)) for m in NUMERIC_TOKEN_RE.finditer(sb_str))

    parsed_ms_secs = parse_sections_and_paragraphs(manuscript_text)
    computed_sec_nums = {
        str(s["section_number"]) for s in parsed_ms_secs if s.get("section_number")
    }
    sec_headings = [s["heading"] for s in parsed_ms_secs if s["heading"] != "Preamble / Abstract"]

    # Validate cited Section / Table / Figure / Appendix pointers against manuscript (case-sensitive identifier)
    pointer_re = re.compile(
        r"\b([Ss]ection|[Ss]ec\.|[Tt]able|[Tt]ab\.|[Ff]igure|[Ff]ig\.|[Aa]ppendix)\s+(\d+(?:\.\d+)*|[A-Z](?:\.\d+)*)\b"
    )
    for m in pointer_re.finditer(rebuttal_text):
        kind_raw = m.group(1).lower()
        ident = m.group(2)
        if kind_raw.startswith("sec"):
            exists = (
                ident in computed_sec_nums
                or f"section {ident.lower()}" in ms_lower
                or f"section~{ident.lower()}" in ms_lower
                or f"sec. {ident.lower()}" in ms_lower
                or f"sec.~{ident.lower()}" in ms_lower
                or bool(
                    re.search(
                        rf"^(?:#+\s*.*?\b{re.escape(ident)}\b|\\(?:sub)*section\*?(?:\[[^\]]*\])?\{{.*?\b{re.escape(ident)}\b)",
                        manuscript_text,
                        re.IGNORECASE | re.MULTILINE,
                    )
                )
            )
            if not exists and ident.isdigit():
                exists = int(ident) <= len(sec_headings)
        elif kind_raw.startswith("tab"):
            exists = (
                f"table {ident.lower()}" in ms_lower
                or f"table~{ident.lower()}" in ms_lower
                or f"tab. {ident.lower()}" in ms_lower
                or f"tab:{ident.lower()}" in ms_lower
            )
        elif kind_raw.startswith("fig"):
            exists = (
                f"figure {ident.lower()}" in ms_lower
                or f"figure~{ident.lower()}" in ms_lower
                or f"fig. {ident.lower()}" in ms_lower
                or f"fig:{ident.lower()}" in ms_lower
                or f"fig{ident.lower()}" in ms_lower
                or (ident == "1" and "fig:teaser" in ms_lower)
                or (ident == "2" and "fig:overview" in ms_lower)
            )
        else:
            exists = f"appendix {ident.lower()}" in ms_lower or f"app:{ident.lower()}" in ms_lower

        if not exists:
            errors.append(
                f"Rebuttal cites '{m.group(0)}', which could not be resolved in the manuscript."
            )

    meta_heading_re = re.compile(
        r"(?:reviewer\s+mindset|mindset\s+summary|global\s+strategy|strategy\s+priorities|audit\s+highlights)",
        re.IGNORECASE,
    )
    cluster_prior_line_re = re.compile(
        r"\bCluster\s+[0-5]\b.*?(?:up-rate|Cohen's\s+d|rule-stat|Authoritative|Gentle|Concise|Precise|Mild|Harsh)",
        re.IGNORECASE,
    )

    # Scan for untagged new numbers missing [TO VERIFY], defensive phrases, and bare future-work promises
    untagged_numbers: list[dict[str, Any]] = []
    in_meta_section = False
    for line_no, line in enumerate(rebuttal_text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        if REBUTTAL_HEADER_RE.match(stripped):
            in_meta_section = False
            continue
        m_md_h = MD_HEADING_RE.match(stripped)
        if m_md_h:
            in_meta_section = bool(meta_heading_re.search(m_md_h.group(2)))
            continue
        if in_meta_section:
            continue

        for dm in DEFENSIVE_REBUTTAL_RE.finditer(line):
            errors.append(
                f"[Line {line_no}] Defensive phrase '{dm.group(0)}' detected: {stripped}"
            )

        for fm in BARE_FUTURE_WORK_RE.finditer(line):
            errors.append(
                f"[Line {line_no}] Bare future-work punt '{fm.group(0)}' triggers the OpenReview Bare-Promise Penalty (-14.6% to -16.7%): {stripped}"
            )

        if cluster_prior_line_re.search(stripped):
            continue

        has_verify_tag = "[to verify]" in stripped.lower()
        # Strip structural identifiers before scanning numbers
        cleaned_line = re.sub(
            r"\b(?:R\d+|W\d+|Q\d+|Section\s+\d+(?:\.\d+)*|Sec\.\s*\d+(?:\.\d+)*|Equation\s*\(?\d+(?:\.\d+)*\)?|Eq\.?\s*\(?\d+(?:\.\d+)*\)?|Table\s+\d+|Tab\.\s*\d+|Figure\s+\d+|Fig\.\s*\d+|Appendix\s+[A-Z0-9]+|Cluster\s+\d+|Level\s+\d+|Stage\s+\d+)\b|\[\d+\]",
            " ",
            stripped,
            flags=re.IGNORECASE,
        )
        for nm in NUMERIC_TOKEN_RE.finditer(cleaned_line):
            tok = _norm_num_token(nm.group(0))
            # Ignore common years or single-digit list ordinals unless percentage/decimal
            if tok.isdigit() and (int(tok) <= 10 or 1990 <= int(tok) <= 2030):
                continue
            if tok not in ms_numbers and not has_verify_tag:
                untagged_numbers.append({"line": line_no, "number": tok, "context": stripped})
                errors.append(
                    f"[Line {line_no}] New metric number '{tok}' is not in the manuscript and lacks '[TO VERIFY]' tag: {stripped}"
                )

    return {
        "mode": "check_rebuttal",
        "passed": len(errors) == 0,
        "concern_block_count": len(blocks),
        "concerns": [b["concern_id"] for b in blocks],
        "untagged_number_count": len(untagged_numbers),
        "untagged_numbers": untagged_numbers,
        "errors": errors,
        "warnings": warnings,
    }


VALID_POSTHOC_ROUTES = {"main_results", "supporting", "appendix", "skip"}

VALID_EVIDENCE_NAMESPACES = ("result.", "ablation.", "posthoc.", "final.", "study.")

VALID_EVIDENCE_ROOTS = {"result", "ablation", "posthoc", "final", "study"}

VALID_OUTCOME_FRAMINGS = {
    "winner",
    "qualified",
    "frontier_tradeoff",
    "null_result",
    "negative",
    "refuted",
    "completed_no_winner",
    "degraded",
    "unqualified",
    "no_winner_fallback",
}

DEGRADED_OUTCOME_FRAMINGS = {
    "null_result",
    "negative",
    "refuted",
    "completed_no_winner",
    "degraded",
    "unqualified",
    "no_winner_fallback",
}

VALID_CITATION_INTENTS = (
    "background",
    "methodological_anchor",
    "comparison_baseline",
    "limitation_counterexample",
)

REQUIRED_REVIEWER_PERSONAS = (
    "R1_Domain_Process_Engineer",
    "R2_ML_Methodology_Leakage",
    "R3_Ablation_Statistical_Rigor",
    "R4_Clarity_Visual_Density",
    "R5_Novelty_Scope_Calibration",
)

INTERNAL_SEARCH_JARGON_RE = re.compile(
    r"\b(?:program_\d+|worker_\d+|bfts|combined_score|RSI_STATE|attempt_\d+|no_winner_fallback|completed_no_winner|tree_search_node)\b",
    re.IGNORECASE,
)

NO_WINNER_OVERCLAIM_RE = re.compile(
    r"\b(?:state-of-the-art|SOTA|outperforms?\s+(?:all\s+)?baselines?|beats?\s+(?:all\s+)?baselines?|achieves?\s+superior|significant(?:ly)?\s+improves?\s+over\s+baseline|establishes?\s+a\s+new\s+benchmark\s+record|winning\s+algorithm|breakthrough\s+performance|surpasses\s+(?:all\s+)?baselines?)\b",
    re.IGNORECASE,
)

NEGATED_CLAIM_PREFIX_RE = re.compile(
    r"\b(?:not|never|no|neither|without|fails?\s+to|failed\s+to|did\s+not|does\s+not|do\s+not|cannot|unable\s+to)\b",
    re.IGNORECASE,
)

EVIDENCE_TOKEN_RE = re.compile(r"@evidence\[\[([^\]]+)\]\]")

VALID_QUERY_CATEGORIES = (
    "core_method",
    "baseline_comparator",
    "benchmark_context",
    "architectural_shift",
    "result_driven_theme",
)

CATEGORY_TO_INTENT_MAP = {
    "baseline_comparator": "comparison_baseline",
    "core_method": "methodological_anchor",
    "benchmark_context": "background",
    "architectural_shift": "background",
    "result_driven_theme": "limitation_counterexample",
}

REFERENCE_GAP_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "baseline_comparator",
        re.compile(
            r"\b(?:prior\s+(?:work|works|methods?|approaches|studies|models?|literature|systems?)|existing\s+(?:methods?|approaches|baselines?|systems?|frameworks?|models?|solutions?)|baseline\s+(?:models?|methods?|approaches|systems?)|compared\s+(?:to|with)\s+(?:prior|existing|traditional|standard|conventional|previous|recent)|outperforms?\s+(?:prior|existing|standard|traditional|previous|competing)|previous\s+(?:studies|approaches|methods?|works?)|traditional\s+(?:methods?|approaches|pipelines?|models?)|conventional\s+(?:approaches|methods?|models?)|recent\s+(?:methods?|approaches|studies|works?)|competing\s+(?:methods?|approaches|baselines?)|unlike\s+(?:prior|existing|previous|traditional))\b",
            re.IGNORECASE,
        ),
        "Cite the specific baseline or prior comparative method referenced in this statement.",
    ),
    (
        "benchmark_context",
        re.compile(
            r"\b(?:standard\s+benchmarks?|public\s+(?:datasets?|benchmarks?)|benchmark\s+(?:datasets?|suites?|protocols?|tasks?)|widely\s+used\s+(?:datasets?|benchmarks?)|evaluated\s+on\s+standard|canonical\s+(?:benchmarks?|datasets?)|established\s+benchmarks?)\b",
            re.IGNORECASE,
        ),
        "Cite the primary benchmark or dataset paper establishing the evaluation protocol.",
    ),
    (
        "architectural_shift",
        re.compile(
            r"\b(?:architectural\s+shift|paradigm\s+shift|transition(?:ed|ing)?\s+from\s+\w+|shift(?:ed|ing)?\s+from\s+(?:hand-crafted|recurrent|convolutional|static|symbolic)|moving\s+from\s+\w+\s+to|replaced\s+(?:recurrent|convolutional|traditional)|attention\s+mechanisms?\s+have|modern\s+backbone\s+architectures?|evolution\s+of\s+architectures?)\b",
            re.IGNORECASE,
        ),
        "Cite foundational works documenting this architectural transition.",
    ),
    (
        "core_method",
        re.compile(
            r"\b(?:following\s+the\s+(?:standard\s+)?formulation|originally\s+introduced\s+by|standard\s+cross-entropy|contrastive\s+learning\s+framework|proximal\s+policy\s+optimization|sinkhorn\s+divergence|wasserstein\s+distance|kalman\s+filter(?:ing)?|shapley\s+additive|conformal\s+prediction\s+framework|spectral\s+clustering\s+formulation|canonical\s+algorithm|variational\s+autoencoder\s+formulation|score-based\s+diffusion|lora\s+adaptation)\b",
            re.IGNORECASE,
        ),
        "Cite the foundational algorithmic or mathematical paper defining the core method.",
    ),
    (
        "result_driven_theme",
        re.compile(
            r"\b(?:it\s+is\s+well\s+known\s+that|literature\s+(?:shows|demonstrates|suggests)|studies\s+have\s+(?:shown|demonstrated|observed)|empirically\s+known\s+to|known\s+to\s+(?:suffer|exhibit|degrade|collapse)|scaling\s+laws?\s+(?:suggest|show|demonstrate)|phenomenon\s+of\s+(?:representation\s+collapse|over-smoothing|catastrophic\s+forgetting)|over-smoothing\s+in\s+deep)\b",
            re.IGNORECASE,
        ),
        "Cite empirical studies establishing this result-driven phenomenon or failure mode.",
    ),
]


def check_posthoc_ranking(ranking_data: Any) -> dict[str, Any]:
    """Validate contiguous 1..N ranks, section routing enum, and self-rubric discounting."""
    errors: list[str] = []
    warnings: list[str] = []

    if isinstance(ranking_data, list):
        items = ranking_data
    elif isinstance(ranking_data, dict):
        items = (
            ranking_data.get("rankings")
            if isinstance(ranking_data.get("rankings"), list)
            else (
                ranking_data.get("analyses")
                if isinstance(ranking_data.get("analyses"), list)
                else (
                    ranking_data.get("items")
                    if isinstance(ranking_data.get("items"), list)
                    else ranking_data.get("posthoc_ranking")
                )
            )
        )
    else:
        items = None

    if not isinstance(items, list) or not items:
        errors.append(
            "Post-hoc ranking JSON must contain a non-empty list of ranked items ('rankings', 'analyses', or 'items')."
        )
        items = []

    seen_ids: set[str] = set()
    ranks: list[int] = []
    route_counts: Counter[str] = Counter()

    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            errors.append(f"[item_{idx}] Ranking entry must be a JSON object.")
            continue

        item_id = str(item.get("id") or item.get("analysis_id") or f"item_{idx}").strip()
        if item_id in seen_ids:
            errors.append(f"[{item_id}] Duplicate analysis ID '{item_id}' in post-hoc ranking.")
        seen_ids.add(item_id)

        raw_rank = item.get("rank")
        if not isinstance(raw_rank, int) or isinstance(raw_rank, bool):
            errors.append(f"[{item_id}] Missing or non-integer 'rank': {raw_rank!r}.")
        else:
            ranks.append(raw_rank)

        route = str(
            item.get("recommended_usage")
            or item.get("section_route")
            or item.get("route")
            or ""
        ).strip()
        if route not in VALID_POSTHOC_ROUTES:
            errors.append(
                f"[{item_id}] Invalid or missing section route '{route}'. Must be one of {sorted(VALID_POSTHOC_ROUTES)}."
            )
        else:
            route_counts[route] += 1

        manifest = (
            item.get("manifest")
            if isinstance(item.get("manifest"), dict)
            else (
                item.get("analysis_manifest")
                if isinstance(item.get("analysis_manifest"), dict)
                else item
            )
        )
        grounded = manifest.get("grounded", item.get("grounded"))
        reran_evaluator = manifest.get("reran_evaluator", item.get("reran_evaluator"))
        self_score = item.get(
            "self_interestingness_score",
            manifest.get(
                "self_interestingness_score",
                item.get("interestingness_score"),
            ),
        )

        if reran_evaluator is True:
            errors.append(
                f"[{item_id}] Manifest has 'reran_evaluator: true'; post-hoc analyses must never rerun evaluate.py."
            )

        if route == "main_results":
            if grounded is not True or reran_evaluator is not False:
                errors.append(
                    f"[{item_id}] Routed to 'main_results' (self_interestingness_score={self_score!r}) without empirical manifest verification ('grounded: true' and 'reran_evaluator: false' required; self-rubric discounting gate)."
                )
            just_text = str(item.get("justification") or item.get("rationale") or "").strip()
            rel_thesis = str(item.get("relevance_to_thesis", "")).strip().lower()
            if (
                item.get("routed_solely_on_self_score") is True
                or (rel_thesis == "low" and self_score is not None)
                or bool(
                    re.search(
                        r"\b(?:only|solely|purely)\s+(?:on|because\s+of|due\s+to)\s+(?:high\s+)?self[\s_-]?interestingness",
                        just_text,
                        re.IGNORECASE,
                    )
                )
            ):
                errors.append(
                    f"[{item_id}] Self-rubric discounting violation: item routed to 'main_results' solely on self_interestingness_score ({self_score!r}) without thesis alignment."
                )
        elif route in {"supporting", "appendix"} and grounded is False:
            errors.append(
                f"[{item_id}] Routed to '{route}' with 'grounded: false' in manifest."
            )

    if items and len(ranks) == len(items):
        expected_ranks = list(range(1, len(items) + 1))
        if sorted(ranks) != expected_ranks:
            errors.append(
                f"Non-contiguous or duplicate ranks {ranks}; expected contiguous integers 1..{len(items)} ({expected_ranks})."
            )

    return {
        "mode": "check_posthoc_ranking",
        "passed": len(errors) == 0,
        "item_count": len(items),
        "ranks": ranks,
        "route_counts": dict(route_counts),
        "errors": errors,
        "warnings": warnings,
    }


def _flatten_grounding_sources(
    paper_data: dict[str, Any],
    errors: list[str],
) -> dict[str, Any]:
    """Flatten grounding_sources and namespaces across the 5 typed namespaces."""
    flat: dict[str, Any] = {}

    def _recurse(prefix: str, val: Any) -> None:
        flat[prefix] = val
        if isinstance(val, dict):
            for sub_k, sub_v in val.items():
                if sub_k in {"sha256", "source_sha256", "path", "source_path", "file"}:
                    continue
                _recurse(f"{prefix}.{sub_k}", sub_v)

    raw_gs = paper_data.get("grounding_sources")
    if isinstance(raw_gs, dict):
        for k, v in raw_gs.items():
            k_str = str(k).strip()
            if not (
                k_str.startswith(VALID_EVIDENCE_NAMESPACES) or k_str in VALID_EVIDENCE_ROOTS
            ):
                errors.append(
                    f"[paper_data] Grounding source key '{k_str}' violates the 5 typed namespaces {VALID_EVIDENCE_NAMESPACES}."
                )
            _recurse(k_str, v)

    ns_obj = paper_data.get("namespaces")
    if isinstance(ns_obj, dict):
        for ns_k, ns_v in ns_obj.items():
            ns_str = str(ns_k).strip()
            if ns_str in VALID_EVIDENCE_ROOTS and isinstance(ns_v, dict):
                _recurse(ns_str, ns_v)

    if isinstance(paper_data.get("control_best"), dict):
        _recurse("result.control_best", paper_data["control_best"])
    if isinstance(paper_data.get("winner"), dict):
        _recurse("result.winner", paper_data["winner"])

    for top_k, top_v in paper_data.items():
        if top_k in VALID_EVIDENCE_ROOTS and isinstance(top_v, dict):
            _recurse(top_k, top_v)
        elif str(top_k).startswith(VALID_EVIDENCE_NAMESPACES):
            _recurse(str(top_k), top_v)

    return flat


def _extract_gt_numbers(
    entry: Any,
    sub_field: str | None = None,
    include_counts: bool = True,
) -> list[float]:
    """Extract numeric ground-truth values from a grounding_sources entry."""
    if isinstance(entry, (int, float)) and not isinstance(entry, bool):
        return [float(entry)]
    if isinstance(entry, dict):
        if sub_field and sub_field in entry:
            sub_val = entry[sub_field]
            if isinstance(sub_val, (int, float)) and not isinstance(sub_val, bool):
                return [float(sub_val)]
        primary_keys = (
            "value",
            "mean",
            "std",
            "mean_delta",
            "mean_delta_vs_control",
            "score",
            "metric",
            "best_score",
            "delta",
        )
        meta_count_keys = {"count", "n", "seeds", "cycle", "step", "tier", "year", "rank"}
        nums: list[float] = []
        for pref_k in primary_keys:
            if pref_k in entry and isinstance(entry[pref_k], (int, float)) and not isinstance(entry[pref_k], bool):
                nums.append(float(entry[pref_k]))
        if include_counts or not nums:
            for ck in ("count", "n"):
                if ck in entry and isinstance(entry[ck], (int, float)) and not isinstance(entry[ck], bool):
                    nums.append(float(entry[ck]))
        for k, v in entry.items():
            if not include_counts and nums and str(k) in meta_count_keys:
                continue
            if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) not in nums:
                nums.append(float(v))
        return nums
    if isinstance(entry, str):
        return [
            float(_norm_num_token(m.group(0)).rstrip("%"))
            for m in NUMERIC_TOKEN_RE.finditer(entry)
        ]
    return []


def _number_matches_gt(prose_num_str: str, gt_val: float) -> bool:
    """Return True if prose_num_str matches gt_val within rounding tolerance (supporting % scaling)."""
    norm_str = _norm_num_token(prose_num_str)
    is_pct = norm_str.endswith("%")
    clean = norm_str.rstrip("%").strip()
    try:
        prose_val = float(clean)
    except ValueError:
        return False

    decimals = len(clean.split(".")[1]) if "." in clean else 0
    tol = 0.5 * (10 ** (-decimals)) + 1e-6

    candidates = [gt_val]
    if is_pct and 0.0 <= abs(gt_val) <= 1.0:
        candidates.append(gt_val * 100.0)
    elif 0.0 < abs(gt_val) <= 1.0 and 1.0 < abs(prose_val) <= 100.0:
        candidates.append(gt_val * 100.0)

    for cand in candidates:
        if abs(prose_val - cand) <= tol or round(cand, decimals) == round(prose_val, decimals):
            return True
    return False


def _verify_source_sha256(
    paper_data: dict[str, Any],
    paper_data_path: Path,
    draft_path: Path,
    errors: list[str],
) -> bool:
    """Verify SHA-256 integrity of paper_data.json when source_sha256 is recorded."""
    if "source_sha256" not in paper_data:
        return True

    src_sha = paper_data["source_sha256"]
    base_dirs = [paper_data_path.parent.resolve(), draft_path.parent.resolve(), Path.cwd().resolve()]

    def _find_file(rel_str: str) -> Path | None:
        p = Path(rel_str)
        if p.is_absolute() and p.is_file():
            return p
        for bdir in base_dirs:
            cand = bdir / p
            if cand.is_file():
                return cand
        return None

    if isinstance(src_sha, dict):
        if not src_sha:
            errors.append("[source_sha256] Empty source_sha256 dictionary in paper_data.json.")
            return False
        ok_all = True
        for rel_file, expected_hex in src_sha.items():
            exp_str = str(expected_hex).strip().lower()
            if not re.fullmatch(r"[0-9a-f]{64}", exp_str):
                errors.append(
                    f"[source_sha256] Invalid SHA-256 hex digest for '{rel_file}': '{expected_hex}'."
                )
                ok_all = False
                continue
            f_path = _find_file(str(rel_file))
            if f_path is None:
                errors.append(
                    f"[source_sha256] Source file '{rel_file}' recorded in source_sha256 does not exist on disk."
                )
                ok_all = False
                continue
            actual_hex = hashlib.sha256(f_path.read_bytes()).hexdigest().lower()
            if actual_hex != exp_str:
                errors.append(
                    f"[source_sha256] SHA-256 mismatch for '{rel_file}': expected {exp_str}, got {actual_hex}."
                )
                ok_all = False
        return ok_all

    if isinstance(src_sha, str):
        exp_str = src_sha.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", exp_str) or exp_str in {
            "0" * 64,
            "f" * 64,
            "deadbeef" * 8,
        }:
            errors.append(
                f"[source_sha256] Invalid or corrupted SHA-256 digest '{src_sha}' in paper_data.json."
            )
            return False

        src_file_ref = paper_data.get("source_path") or paper_data.get("source_file")
        if src_file_ref:
            f_path = _find_file(str(src_file_ref))
            if f_path is None:
                errors.append(
                    f"[source_sha256] Referenced source_path '{src_file_ref}' does not exist on disk."
                )
                return False
            actual_hex = hashlib.sha256(f_path.read_bytes()).hexdigest().lower()
            if actual_hex != exp_str:
                errors.append(
                    f"[source_sha256] SHA-256 mismatch for '{src_file_ref}': expected {exp_str}, got {actual_hex}."
                )
                return False
            return True

        if "expected_sha256" in paper_data:
            if str(paper_data["expected_sha256"]).strip().lower() != exp_str:
                errors.append(
                    f"[source_sha256] SHA-256 digest '{exp_str}' does not match expected_sha256 '{paper_data['expected_sha256']}'."
                )
                return False
            return True

        gs_obj = paper_data.get("grounding_sources", {})
        pd_without_sha = {k: v for k, v in paper_data.items() if k != "source_sha256"}
        valid_payload_hashes = {
            hashlib.sha256(json.dumps(gs_obj, sort_keys=True).encode("utf-8")).hexdigest().lower(),
            hashlib.sha256(
                json.dumps(gs_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
            )
            .hexdigest()
            .lower(),
            hashlib.sha256(json.dumps(pd_without_sha, sort_keys=True).encode("utf-8"))
            .hexdigest()
            .lower(),
            hashlib.sha256(
                json.dumps(pd_without_sha, sort_keys=True, separators=(",", ":")).encode("utf-8")
            )
            .hexdigest()
            .lower(),
        }
        for bdir in base_dirs:
            if bdir.is_dir():
                for child in bdir.iterdir():
                    if child.is_file() and child.resolve() != paper_data_path.resolve():
                        try:
                            if child.stat().st_size <= 10 * 1024 * 1024:
                                valid_payload_hashes.add(
                                    hashlib.sha256(child.read_bytes()).hexdigest().lower()
                                )
                        except OSError as exc:
                            sys.stderr.write(f"[source_sha256] skipped unreadable file {child}: {exc}\n")

        if exp_str not in valid_payload_hashes:
            errors.append(
                f"[source_sha256] SHA-256 integrity check failed for paper_data.json: recorded source_sha256 '{exp_str}' does not match grounding_sources canonical SHA-256 ({sorted(valid_payload_hashes)[0]}) or any source artifact."
            )
            return False
        return True

    errors.append("[source_sha256] 'source_sha256' must be a 64-char hex string or a file-to-sha256 dict.")
    return False


MEAN_STD_CELL_RE = re.compile(
    r"([+-]?\d+(?:\.\d+)?)\s*(?:±|\\pm|\+-|\+/-)\s*([+-]?\d+(?:\.\d+)?)"
)


def _rel_matches(val: float, gt: float, rel_tol: float = 0.015) -> bool:
    """Return True if val is within rel_tol (1.5%) of gt or 100*gt (percentage scaling)."""
    for cand in (gt, gt * 100.0 if 0.0 < abs(gt) <= 1.0 else gt):
        denom = max(abs(cand), 1e-9)
        if abs(val - cand) / denom <= rel_tol or abs(val - cand) <= 1e-6:
            return True
    return False


def _audit_strict_tables(
    draft_text: str,
    paper_data: dict[str, Any],
    flat_sources: dict[str, Any],
    errors: list[str],
    rel_tol: float = 0.015,
) -> list[dict[str, Any]]:
    """Parse Markdown pipe tables and LaTeX tabular blocks and verify mean / mean ± std cells against paper_data.json within rel_tol=0.015."""
    all_gt_nums: list[float] = []
    mean_std_pairs: list[tuple[float, float]] = []
    skip_meta_keys = {
        "seeds",
        "n",
        "cycle",
        "registered_hypotheses",
        "year",
        "step",
        "tier",
        "line",
        "schema_version",
        "model_count",
        "prior_benchmarks_count",
        "paragraph_index",
        "section_count",
        "total_paragraphs",
        "rank",
    }

    def _collect_from_obj(obj: Any) -> None:
        if isinstance(obj, (int, float)) and not isinstance(obj, bool):
            all_gt_nums.append(float(obj))
        elif isinstance(obj, dict):
            m_val = obj.get("mean")
            s_val = obj.get("std")
            if (
                isinstance(m_val, (int, float))
                and not isinstance(m_val, bool)
                and isinstance(s_val, (int, float))
                and not isinstance(s_val, bool)
            ):
                mean_std_pairs.append((float(m_val), float(s_val)))
            for k, v in obj.items():
                if str(k) in skip_meta_keys:
                    continue
                _collect_from_obj(v)
        elif isinstance(obj, list):
            for item in obj:
                _collect_from_obj(item)

    _collect_from_obj(paper_data)
    for fv in flat_sources.values():
        _collect_from_obj(fv)

    verified_cells: list[dict[str, Any]] = []

    UNIT_OR_INT_CELL_RE = re.compile(
        r"^[<>~≈+-]?\s*(\d+(?:\.\d+)?)\s*(?:%|[x×]|[a-zA-Zµμ°]+(?:/[a-zA-Z0-9^+-]+)?)?$"
    )
    INDEX_COL_HEADERS = {"#", "rank", "no", "no.", "id", "index"}

    def _clean_cell_text(raw_cell: str) -> str:
        c = EVIDENCE_TOKEN_RE.sub("", raw_cell)
        c = re.sub(r"\\(?:textbf|textit|underline|mathbf|mathrm)\{([^}]*)\}", r"\1", c)
        c = c.replace("\\%", "%").replace("$", "").replace("*", "").strip()
        return c

    def _verify_cell(
        cell_raw: str,
        location_label: str,
        col_idx: int = 1,
        col_header: str = "",
    ) -> None:
        cleaned = _clean_cell_text(cell_raw)
        if not cleaned or cleaned in {"--", "-", "N/A", "n/a"}:
            return
        # Check mean ± std cells against paired ground-truth (mean, std) entries
        ms_matches = list(MEAN_STD_CELL_RE.finditer(cleaned))
        if ms_matches:
            for m in ms_matches:
                c_mean = float(m.group(1))
                c_std = float(m.group(2))
                pair_ok = any(
                    _rel_matches(c_mean, gm, rel_tol) and _rel_matches(c_std, gs, rel_tol)
                    for gm, gs in mean_std_pairs
                )
                if not pair_ok and not mean_std_pairs:
                    pair_ok = any(_rel_matches(c_mean, g, rel_tol) for g in all_gt_nums) and any(
                        _rel_matches(c_std, g, rel_tol) for g in all_gt_nums
                    )
                if not pair_ok:
                    errors.append(
                        f"[strict_tables] {location_label} cell '{cleaned}' (mean={c_mean}, std={c_std}) deviates >{rel_tol * 100:.1f}% from all paper_data.json entries."
                    )
                else:
                    verified_cells.append(
                        {
                            "location": location_label,
                            "cell": cleaned,
                            "mean": c_mean,
                            "std": c_std,
                        }
                    )
            return

        m_unit = UNIT_OR_INT_CELL_RE.match(cleaned)
        if not m_unit:
            return
        num_str = m_unit.group(1)
        if (
            col_idx == 1
            and col_header.strip().lower() in INDEX_COL_HEADERS
            and num_str.isdigit()
        ):
            return
        val = float(num_str)
        if not any(_rel_matches(val, g, rel_tol) for g in all_gt_nums):
            errors.append(
                f"[strict_tables] {location_label} cell '{cleaned}' (value={val}) deviates >{rel_tol * 100:.1f}% from all paper_data.json entries."
            )
        else:
            verified_cells.append(
                {
                    "location": location_label,
                    "cell": cleaned,
                    "mean": val,
                }
            )

    # 1. Parse Markdown pipe tables (skipping separator rows and the header row immediately above each separator)
    lines = draft_text.splitlines()
    sep_line_re = re.compile(r"^\|\s*[:|-]+(?:\s*\|\s*[:|-]+)*\s*\|$")
    md_header_lines: set[int] = set()
    md_headers_by_sep: dict[int, list[str]] = {}
    for idx, raw_l in enumerate(lines):
        if sep_line_re.match(raw_l.strip()) and idx > 0:
            md_header_lines.add(idx)  # 1-based line number of the line immediately before idx+1
            hdr_raw = lines[idx - 1].strip()
            if hdr_raw.startswith("|") and hdr_raw.endswith("|"):
                md_headers_by_sep[idx + 1] = [c.strip() for c in hdr_raw.strip("|").split("|")]
    active_md_headers: list[str] = []
    for line_no, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not (stripped.startswith("|") and stripped.endswith("|")):
            active_md_headers = []
            continue
        if sep_line_re.match(stripped):
            active_md_headers = md_headers_by_sep.get(line_no, [])
            continue
        if line_no in md_header_lines:
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        for col_idx, cell in enumerate(cells, start=1):
            hdr_lbl = active_md_headers[col_idx - 1] if col_idx - 1 < len(active_md_headers) else ""
            _verify_cell(cell, f"Markdown Table Line {line_no} Col {col_idx}", col_idx=col_idx, col_header=hdr_lbl)

    # 2. Parse LaTeX \begin{tabular}...\end{tabular} blocks
    tabular_re = re.compile(
        r"\\begin\{tabular[*x]?\}(?:\[[^\]]*\])?(?:\{[^}]*\})+([\s\S]*?)\\end\{tabular[*x]?\}",
        re.IGNORECASE,
    )
    for tab_idx, tab_m in enumerate(tabular_re.finditer(draft_text), start=1):
        tab_body = tab_m.group(1)
        tab_body = re.sub(
            r"\\(?:hline|toprule|midrule|bottomrule|cline\{[^}]*\}|cmidrule(?:\([^)]*\))?\{[^}]*\})",
            " ",
            tab_body,
        )
        rows = re.split(r"\\\\", tab_body)
        non_empty_row_count = 0
        tex_headers: list[str] = []
        for row_idx, row in enumerate(rows, start=1):
            row_str = row.strip()
            if not row_str or "&" not in row_str:
                continue
            non_empty_row_count += 1
            cells = [c.strip() for c in row_str.split("&")]
            # Skip first header row if it contains no mean ± std expression
            if non_empty_row_count == 1 and not MEAN_STD_CELL_RE.search(row_str):
                tex_headers = cells
                continue
            for col_idx, cell in enumerate(cells, start=1):
                hdr_lbl = tex_headers[col_idx - 1] if col_idx - 1 < len(tex_headers) else ""
                _verify_cell(
                    cell,
                    f"LaTeX Tabular #{tab_idx} Row {row_idx} Col {col_idx}",
                    col_idx=col_idx,
                    col_header=hdr_lbl,
                )

    return verified_cells


def verify_evidence_map(
    draft_text: str,
    paper_data: dict[str, Any],
    draft_path: Path,
    paper_data_path: Path,
    claims_path: Path | None = None,
    prov_path: Path | None = None,
    strict_tables: bool = False,
) -> dict[str, Any]:
    """Verify SHA-256 integrity, 5-namespace @evidence[[target#locator]] / .prov.json grounding, numeric rounding tolerance, strict table cells, and outcome_framing."""
    errors: list[str] = []
    warnings: list[str] = []

    sha_ok = _verify_source_sha256(paper_data, paper_data_path, draft_path, errors)
    flat_sources = _flatten_grounding_sources(paper_data, errors)

    def _resolve_evidence_ref(raw_ref: str) -> tuple[str, str | None]:
        ref_clean = raw_ref.strip()
        if "#" in ref_clean:
            left, right = [p.strip() for p in ref_clean.split("#", 1)]
            if left.startswith(VALID_EVIDENCE_NAMESPACES):
                if right and f"{left}.{right}" in flat_sources:
                    return f"{left}.{right}", right
                return left, right
            return right, None
        return ref_clean, None

    verified_tokens: list[dict[str, Any]] = []

    for line_no, line in enumerate(draft_text.splitlines(), start=1):
        matches = list(EVIDENCE_TOKEN_RE.finditer(line))
        if not matches:
            continue
        prev_end = 0
        for m in matches:
            raw_ref = m.group(1).strip()
            ns_key, sub_field = _resolve_evidence_ref(raw_ref)
            span_text = line[prev_end : m.start()]
            prev_end = m.end()

            if not ns_key.startswith(VALID_EVIDENCE_NAMESPACES):
                errors.append(
                    f"[Line {line_no}] Evidence token '@evidence[[{raw_ref}]]' resolves to '{ns_key}', which is outside the 5 typed namespaces {VALID_EVIDENCE_NAMESPACES}."
                )
                continue

            if ns_key not in flat_sources:
                errors.append(
                    f"[Line {line_no}] Evidence token '@evidence[[{raw_ref}]]' ('{ns_key}') is missing from paper_data.json grounding_sources."
                )
                continue

            src_entry = flat_sources[ns_key]
            gt_nums = _extract_gt_numbers(src_entry, sub_field, include_counts=False)
            sents_before = split_sentences(span_text)
            active_clause = sents_before[-1] if sents_before else span_text
            cleaned_span = re.sub(
                r"\\(?:cite[a-zA-Z*]*|ref|eqref|autoref|cref|Cref)\{[^}]+\}"
                r"|\b(?:Figure|Fig\.?|Table|Tab\.?|Section|Sec\.?|Equation|Eq\.?|Stage|Level|Step)\s*~?\s*\(?\d+(?:\.\d+)*\)?"
                r"|\[\d+(?:\s*[,–-]\s*\d+)*\]"
                r"|\b\d+\s+(?:[a-zA-Z_-]+\s+)?(?:folds?|runs?|seeds?|epochs?|trials?|layers?|steps?)\b",
                " ",
                active_clause,
                flags=re.IGNORECASE,
            )
            prose_nums = [_norm_num_token(nm.group(0)) for nm in NUMERIC_TOKEN_RE.finditer(cleaned_span)]
            ms_inline = list(MEAN_STD_CELL_RE.finditer(cleaned_span.replace("$", "")))
            if ms_inline and gt_nums:
                last_ms = ms_inline[-1]
                m_str, s_str = last_ms.group(1), last_ms.group(2)
                if isinstance(src_entry, dict) and sub_field is None and "mean" in src_entry and "std" in src_entry:
                    mean_ok = _number_matches_gt(m_str, float(src_entry["mean"]))
                    std_ok = _number_matches_gt(s_str, float(src_entry["std"]))
                    matched_primary = mean_ok and std_ok
                else:
                    matched_primary = any(_number_matches_gt(m_str, g) for g in gt_nums) and any(
                        _number_matches_gt(s_str, g) for g in gt_nums
                    )
                if not matched_primary:
                    errors.append(
                        f"[Line {line_no}] Evidence number mismatch for '@evidence[[{raw_ref}]]': adjacent mean ± std '{m_str} ± {s_str}' does not match paper_data.json ground truth {gt_nums} within rounding tolerance."
                    )
            elif prose_nums and gt_nums:
                adj_num = prose_nums[-1]
                matched_adj = any(_number_matches_gt(adj_num, g_val) for g_val in gt_nums)
                if not matched_adj:
                    errors.append(
                        f"[Line {line_no}] Evidence number mismatch for '@evidence[[{raw_ref}]]': adjacent claim number '{adj_num}' (in {prose_nums}) does not match paper_data.json ground truth {gt_nums} within rounding tolerance."
                    )

            verified_tokens.append(
                {
                    "line": line_no,
                    "token": raw_ref,
                    "resolved_key": ns_key,
                    "prose_numbers": prose_nums,
                    "ground_truth_numbers": gt_nums,
                }
            )

    companion_files: list[Path] = []
    if claims_path and claims_path.exists():
        companion_files.append(claims_path)
    if prov_path and prov_path.exists():
        companion_files.append(prov_path)
    if not companion_files:
        for cand_p in (
            Path(f"{draft_path}.prov.json"),
            draft_path.with_suffix(".prov.json"),
            draft_path.parent / "claims_grounding.json",
        ):
            if cand_p.exists() and cand_p not in companion_files:
                companion_files.append(cand_p)

    paper_data_file_sha = hashlib.sha256(paper_data_path.read_bytes()).hexdigest().lower()

    for comp_file in companion_files:
        try:
            comp_data = json.loads(comp_file.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"[{comp_file.name}] Failed to parse JSON: {exc}")
            continue

        if isinstance(comp_data, dict):
            comp_sha = comp_data.get("paper_data_sha256") or comp_data.get("source_sha256")
            if isinstance(comp_sha, str) and comp_sha.strip():
                if comp_sha.strip().lower() != paper_data_file_sha:
                    errors.append(
                        f"[{comp_file.name}] Recorded paper_data SHA-256 '{comp_sha}' does not match actual {paper_data_path.name} SHA-256 '{paper_data_file_sha}'."
                    )
            records = (
                comp_data.get("claims")
                if isinstance(comp_data.get("claims"), list)
                else (
                    comp_data.get("provenance")
                    if isinstance(comp_data.get("provenance"), list)
                    else (
                        comp_data.get("items")
                        if isinstance(comp_data.get("items"), list)
                        else []
                    )
                )
            )
        elif isinstance(comp_data, list):
            records = comp_data
        else:
            records = []

        for r_idx, rec in enumerate(records, start=1):
            if not isinstance(rec, dict):
                continue
            src_ids = rec.get("source_ids") or rec.get("sources") or []
            if isinstance(rec.get("source_id"), str):
                src_ids = [rec["source_id"]]
            if isinstance(rec.get("target"), str):
                loc = rec.get("locator")
                src_ids = [f"{rec['target']}#{loc}" if loc else rec["target"]]

            if not src_ids:
                errors.append(f"[{comp_file.name} #{r_idx}] Claim record is missing 'source_ids'.")
                continue

            claim_text = str(rec.get("claim") or rec.get("text") or rec.get("value") or "")
            claim_nums = [nm.group(0) for nm in NUMERIC_TOKEN_RE.finditer(claim_text)]
            combined_gt: list[float] = []

            for raw_sid in src_ids:
                ns_key, sub_f = _resolve_evidence_ref(str(raw_sid))
                if not ns_key.startswith(VALID_EVIDENCE_NAMESPACES):
                    errors.append(
                        f"[{comp_file.name} #{r_idx}] Source ID '{raw_sid}' violates the 5 typed namespaces {VALID_EVIDENCE_NAMESPACES}."
                    )
                    continue
                if ns_key not in flat_sources:
                    errors.append(
                        f"[{comp_file.name} #{r_idx}] Source ID '{ns_key}' not found in paper_data.json grounding_sources."
                    )
                    continue
                combined_gt.extend(_extract_gt_numbers(flat_sources[ns_key], sub_f, include_counts=False))
                verified_tokens.append(
                    {
                        "source_file": comp_file.name,
                        "record_index": r_idx,
                        "token": str(raw_sid),
                        "resolved_key": ns_key,
                    }
                )

            if claim_nums and combined_gt:
                adj_c_num = _norm_num_token(claim_nums[-1])
                if not any(_number_matches_gt(adj_c_num, g_val) for g_val in combined_gt):
                    errors.append(
                        f"[{comp_file.name} #{r_idx}] Claim number(s) {claim_nums} in '{claim_text}' do not match paper_data.json value(s) {combined_gt} within rounding tolerance."
                    )

    verified_table_cells: list[dict[str, Any]] = []
    if strict_tables:
        verified_table_cells = _audit_strict_tables(
            draft_text,
            paper_data,
            flat_sources,
            errors,
            rel_tol=0.015,
        )

    if not verified_tokens and not verified_table_cells and not errors:
        errors.append(
            "No inline '@evidence[[target#locator]]' tokens, table cells, or companion .prov.json / claims_grounding.json records found."
        )

    raw_outcome = (
        paper_data.get("outcome_framing")
        or paper_data.get("investigation_outcome")
        or (paper_data.get("campaign_outcome") or {}).get("investigation_outcome")
        or (paper_data.get("downstream_study") or {}).get("investigation_outcome")
        or flat_sources.get("study.outcome_framing")
        or flat_sources.get("study.investigation_outcome")
        or flat_sources.get("final.qualification.outcome")
        or "winner"
    )
    outcome_str = str(raw_outcome).strip().lower()
    if outcome_str not in VALID_OUTCOME_FRAMINGS:
        errors.append(
            f"[outcome_framing] Invalid outcome_framing='{raw_outcome}'. Valid values: {sorted(VALID_OUTCOME_FRAMINGS)}."
        )

    is_tex_draft = draft_path.suffix.lower() in {".tex", ".ltx", ".sty"}
    for line_no, raw_line in enumerate(draft_text.splitlines(), start=1):
        visible_line = re.sub(r"(?<!\\)%.*$", "", raw_line) if is_tex_draft else raw_line
        visible_line = EVIDENCE_TOKEN_RE.sub("", visible_line)
        if not visible_line.strip():
            continue

        for jm in INTERNAL_SEARCH_JARGON_RE.finditer(visible_line):
            errors.append(
                f"[Line {line_no}] Leaked internal search jargon '{jm.group(0)}' in visible manuscript prose (outcome_framing='{outcome_str}')."
            )

        if outcome_str in DEGRADED_OUTCOME_FRAMINGS:
            for sent in split_sentences(visible_line):
                for om in NO_WINNER_OVERCLAIM_RE.finditer(sent):
                    prefix = sent[: om.start()]
                    if not NEGATED_CLAIM_PREFIX_RE.search(prefix):
                        errors.append(
                            f"[Line {line_no}] Overclaim '{om.group(0)}' forbidden when outcome_framing='{outcome_str}': '{sent.strip()}'"
                        )

    return {
        "mode": "verify_evidence_map",
        "passed": len(errors) == 0,
        "sha256_verified": sha_ok,
        "strict_tables": strict_tables,
        "outcome_framing": outcome_str,
        "verified_token_count": len(verified_tokens),
        "verified_tokens": verified_tokens,
        "verified_table_cell_count": len(verified_table_cells),
        "verified_table_cells": verified_table_cells,
        "errors": errors,
        "warnings": warnings,
    }


def _extract_search_topics(sentence: str, category: str) -> list[str]:
    """Extract 2..3 concise search query phrases from an uncited sentence."""
    cleaned = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", sentence)
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", " ", cleaned)
    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "into", "over", "under",
        "while", "where", "which", "when", "have", "been", "were", "their", "our",
        "than", "such", "these", "those", "however", "moreover", "furthermore", "also",
    }
    words = [
        w for w in cleaned.split()
        if len(w) >= 4 and w.lower() not in stop_words
    ]
    phrase_1 = " ".join(words[:5]) if words else category.replace("_", " ")
    phrase_2 = " ".join(words[2:7]) if len(words) > 4 else f"{category.replace('_', ' ')} benchmark"
    topics = [phrase_1.strip()]
    if phrase_2.strip() and phrase_2.strip() not in topics:
        topics.append(phrase_2.strip())
    return topics[:3]


def _extract_bib_keys(bib_text: str) -> list[str]:
    """Extract sorted unique BibTeX entry keys from a .bib file."""
    raw_keys = re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib_text)
    return sorted({k.strip() for k in raw_keys if k.strip() and k.strip().lower() not in {"comment", "preamble", "string"}})


def _extract_provenance_entries(prov_data: Any) -> list[dict[str, Any]]:
    """Extract normalized provenance entry dicts from references_provenance.json."""
    entries: list[dict[str, Any]] = []
    if isinstance(prov_data, list):
        for item in prov_data:
            if isinstance(item, dict):
                entries.append(item)
    elif isinstance(prov_data, dict):
        for list_field in ("entries", "references", "provenance", "items"):
            if list_field in prov_data:
                sub = prov_data[list_field]
                if isinstance(sub, list):
                    return _extract_provenance_entries(sub)
                if isinstance(sub, dict):
                    for k, v in sub.items():
                        if isinstance(v, dict):
                            item = dict(v)
                            item.setdefault("cite_key", str(k).strip())
                            entries.append(item)
                    return entries
        meta_reserved = {"version", "schema", "schema_version", "generated_at", "source_sha256", "query_plan", "status", "summary"}
        for k, v in prov_data.items():
            if k not in meta_reserved and isinstance(v, dict):
                item = dict(v)
                item.setdefault("cite_key", str(k).strip())
                entries.append(item)
    return entries


def _extract_provenance_keys(prov_data: Any) -> list[str]:
    """Extract sorted unique citation keys from a references_provenance.json payload."""
    keys: set[str] = set()
    if isinstance(prov_data, dict) and isinstance(prov_data.get("provenance_keys"), list):
        for item in prov_data["provenance_keys"]:
            if isinstance(item, str) and item.strip():
                keys.add(item.strip())
    for entry in _extract_provenance_entries(prov_data):
        k = (
            entry.get("cite_key")
            or entry.get("key")
            or entry.get("citation_key")
            or entry.get("bib_key")
            or entry.get("id")
        )
        if k:
            keys.add(str(k).strip())
    return sorted(keys)


def _section_heading_to_id(heading: str, idx: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", heading.strip().lower()).strip("_")
    return f"sec_{slug}" if slug else f"sec_{idx}"


def detect_reference_gaps(
    draft_text: str,
    bib_path: Path | None = None,
    prov_path: Path | None = None,
    draft_path: Path | None = None,
) -> dict[str, Any]:
    """Scan paragraphs for uncited claims, emit BRIEF.md Section 4.7 gaps.json schema, and verify bib_keys == provenance_keys."""
    errors: list[str] = []
    warnings: list[str] = []

    raw_lines = draft_text.splitlines()

    def _find_line_number(snippet: str) -> int:
        probe = snippet.strip()[:50]
        if probe:
            for lno, ln in enumerate(raw_lines, start=1):
                if probe in ln:
                    return lno
        return 1

    sections = parse_sections_and_paragraphs(draft_text)
    skip_headings = {"abstract", "references", "bibliography", "acknowledgments", "acknowledgements"}

    candidate_targets: list[dict[str, Any]] = []
    for sec_idx, sec in enumerate(sections, start=1):
        h_low = sec["heading"].strip().lower()
        if h_low in skip_headings:
            continue
        if len(sections) > 1 and h_low == "preamble / abstract":
            continue
        sec_id = _section_heading_to_id(sec["heading"], sec_idx)

        for p in sec["paragraphs"]:
            para_matched = False
            for sent in p["sentences"]:
                if para_matched:
                    break
                if CITE_TOKEN_RE.search(sent):
                    continue
                for cat, pat, reason_desc in REFERENCE_GAP_PATTERNS:
                    if pat.search(sent):
                        topics = _extract_search_topics(sent, cat)
                        c_intent = CATEGORY_TO_INTENT_MAP.get(cat, "background")
                        prio = (
                            "high"
                            if cat in {"baseline_comparator", "core_method", "benchmark_context"}
                            else "medium"
                        )
                        cit_prio = (
                            "P0"
                            if cat in {"baseline_comparator", "core_method", "benchmark_context"}
                            else "P1"
                        )
                        line_no = _find_line_number(sent)
                        why_str = f"Uncited '{cat}' attribution in section '{sec['heading']}' (line {line_no}) lacks a \\cite{{...}} or [@...] marker. {reason_desc}"
                        candidate_targets.append(
                            {
                                "section_id": sec_id,
                                "section": sec["heading"],
                                "paragraph_index": p["paragraph_index"],
                                "line": line_no,
                                "claim_text": sent,
                                "reason": why_str,
                                "citation_intent": c_intent,
                                "suggested_query": topics[0] if topics else cat.replace("_", " "),
                                "priority": prio,
                                "citation_priority": cit_prio,
                                "resolved_cite_key": None,
                                # Backward-compatible aliases
                                "query_category": cat,
                                "anchor_text": sent,
                                "why_needed": why_str,
                                "search_topics": topics,
                            }
                        )
                        para_matched = True
                        break

    # Prioritize diverse query categories across up to 3 primary rewrite_targets while keeping full gaps list
    selected_targets: list[dict[str, Any]] = []
    seen_cats: set[str] = set()
    for cand in candidate_targets:
        if cand["query_category"] not in seen_cats:
            seen_cats.add(cand["query_category"])
            selected_targets.append(cand)
    for cand in candidate_targets:
        if cand not in selected_targets:
            selected_targets.append(cand)

    by_intent: dict[str, int] = {k: 0 for k in VALID_CITATION_INTENTS}
    for idx, tgt in enumerate(selected_targets, start=1):
        tgt["gap_id"] = f"gap_{idx:03d}"
        tgt["target_id"] = f"gap_{idx}"
        intent_key = tgt["citation_intent"]
        by_intent[intent_key] = by_intent.get(intent_key, 0) + 1
        warnings.append(
            f"[{tgt['gap_id']}] {tgt['reason']} Claim: \"{tgt['claim_text']}\""
        )

    bib_keys: list[str] = []
    prov_keys: list[str] = []
    bib_prov_match: bool | None = None

    if bib_path is not None:
        if not bib_path.exists():
            errors.append(f"[bib] BibTeX file not found: {bib_path}")
        else:
            bib_keys = _extract_bib_keys(bib_path.read_text(encoding="utf-8"))
            cited_keys = _extract_cite_keys_from_text(draft_text)

            missing_in_bib = sorted(cited_keys - set(bib_keys))
            if missing_in_bib:
                errors.append(
                    f"[bib] In-text citation keys missing from '{bib_path.name}': {missing_in_bib}"
                )

            resolved_prov = prov_path
            if resolved_prov is None:
                search_candidates = [
                    bib_path.parent / "references_provenance.json",
                    bib_path.with_name(f"{bib_path.stem}_provenance.json"),
                ]
                if draft_path is not None:
                    search_candidates.append(draft_path.parent / "references_provenance.json")
                for sc in search_candidates:
                    if sc.exists():
                        resolved_prov = sc
                        break

            if resolved_prov is not None:
                if not resolved_prov.exists():
                    errors.append(f"[provenance] Provenance JSON file not found: {resolved_prov}")
                else:
                    prov_data = json.loads(resolved_prov.read_text(encoding="utf-8"))
                    prov_keys = _extract_provenance_keys(prov_data)
                    bib_prov_match = set(bib_keys) == set(prov_keys)
                    if not bib_prov_match:
                        only_bib = sorted(set(bib_keys) - set(prov_keys))
                        only_prov = sorted(set(prov_keys) - set(bib_keys))
                        errors.append(
                            f"[bib_provenance_mismatch] bib_keys != provenance_keys: only_in_bib={only_bib}, only_in_provenance={only_prov}."
                        )

    high_prio_count = sum(1 for g in selected_targets if g.get("priority") == "high")
    p0_count = sum(1 for g in selected_targets if g.get("citation_priority") == "P0")
    p1_count = sum(1 for g in selected_targets if g.get("citation_priority") == "P1")
    passed = len(errors) == 0
    return {
        "schema_version": "1.0",
        "mode": "detect_reference_gaps",
        "status": "ready" if passed else "error",
        "passed": passed,
        "summary": {
            "total_gaps": len(selected_targets),
            "by_intent": by_intent,
            "high_priority": high_prio_count,
            "p0_gaps": p0_count,
            "p1_gaps": p1_count,
        },
        "gaps": selected_targets,
        "rewrite_target_count": len(selected_targets),
        "rewrite_targets": selected_targets[:3],
        "query_categories": [t["query_category"] for t in selected_targets],
        "valid_query_categories": list(VALID_QUERY_CATEGORIES),
        "bib_keys": bib_keys,
        "provenance_keys": prov_keys,
        "bib_provenance_match": bib_prov_match,
        "errors": errors,
        "warnings": warnings,
    }


def _tokenize_for_overlap(text: str) -> set[str]:
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "into", "over", "under",
        "while", "where", "which", "when", "have", "been", "were", "their", "our",
        "than", "such", "these", "those", "however", "moreover", "furthermore", "also",
        "prior", "work", "works", "method", "methods", "approach", "approaches", "study",
        "studies", "model", "models", "paper", "using", "based", "show", "shows",
    }
    words = re.findall(r"[a-zA-Z0-9]{3,}", text.lower())
    return {w for w in words if w not in stop}


def enrich_references(
    gaps_path: Path,
    bib_path: Path,
    prov_path: Path,
    out_bib_path: Path | None = None,
    out_gaps_path: Path | None = None,
) -> dict[str, Any]:
    """Match open reference gaps against verified entries in references_provenance.json, block unverified IDs, verify claim/abstract overlap, and record resolved_cite_key."""
    errors: list[str] = []
    warnings: list[str] = []

    if not gaps_path.exists():
        return {
            "mode": "enrich_references",
            "passed": False,
            "errors": [f"Gaps file not found: {gaps_path}"],
        }
    if not prov_path.exists():
        return {
            "mode": "enrich_references",
            "passed": False,
            "errors": [f"Provenance file not found: {prov_path}"],
        }

    gaps_data = json.loads(gaps_path.read_text(encoding="utf-8"))
    prov_data = json.loads(prov_path.read_text(encoding="utf-8"))
    bib_text = bib_path.read_text(encoding="utf-8") if bib_path.exists() else ""
    existing_bib_keys = set(_extract_bib_keys(bib_text))

    raw_entries = _extract_provenance_entries(prov_data)
    verified_entries: list[dict[str, Any]] = []
    blocked_unverified: list[str] = []

    for idx, entry in enumerate(raw_entries, start=1):
        ckey = str(
            entry.get("cite_key")
            or entry.get("key")
            or entry.get("citation_key")
            or entry.get("bib_key")
            or entry.get("id")
            or f"entry_{idx}"
        ).strip()
        doi = str(entry.get("doi") or "").strip()
        arxiv_id = str(entry.get("arxiv_id") or "").strip()
        paper_id = str(entry.get("paper_id") or "").strip()
        has_ver_flag = entry.get("has_verified_id")
        has_any_id = bool(doi or arxiv_id or paper_id)

        if has_ver_flag is False or not has_any_id:
            blocked_unverified.append(ckey)
            warnings.append(
                f"[provenance] Reference '{ckey}' blocked: lacks a verified doi, arxiv_id, or paper_id (has_verified_id={has_ver_flag!r})."
            )
            continue

        norm_entry = dict(entry)
        norm_entry["cite_key"] = ckey
        norm_entry["has_verified_id"] = True
        verified_entries.append(norm_entry)

    gaps_list = gaps_data.get("gaps")
    if not isinstance(gaps_list, list):
        gaps_list = gaps_data.get("rewrite_targets", [])

    resolved_keys: list[str] = []
    appended_bib_blocks: list[str] = []

    for gap in gaps_list:
        if not isinstance(gap, dict):
            continue
        gid = str(gap.get("gap_id") or gap.get("target_id") or "gap").strip()
        claim_txt = str(gap.get("claim_text") or gap.get("anchor_text") or "")
        query_txt = str(gap.get("suggested_query") or " ".join(gap.get("search_topics", [])))
        gap_tokens = _tokenize_for_overlap(f"{claim_txt} {query_txt}")

        best_entry: dict[str, Any] | None = None
        best_overlap: set[str] = set()

        for vent in verified_entries:
            ref_txt = " ".join(
                str(vent.get(f) or "")
                for f in (
                    "title",
                    "abstract",
                    "abstract_or_claim_snippet",
                    "claim_context",
                    "snippet",
                    "limitation",
                    "claim",
                    "venue",
                    "keywords",
                )
            )
            ref_tokens = _tokenize_for_overlap(ref_txt)
            overlap = gap_tokens & ref_tokens
            if vent.get("gap_id") == gid and overlap:
                best_entry = vent
                best_overlap = overlap
                break
            if len(overlap) > len(best_overlap):
                best_overlap = overlap
                best_entry = vent

        if best_entry is None or len(best_overlap) == 0:
            errors.append(
                f"[{gid}] Could not resolve reference gap: no verified provenance entry had claim/abstract token overlap with '{claim_txt[:80]}'."
            )
            continue

        ckey = best_entry["cite_key"]
        gap["resolved_cite_key"] = ckey
        gap["verification_source"] = (
            best_entry.get("verified_source")
            or best_entry.get("verification_source")
            or "provenance"
        )
        gap["overlap_tokens"] = sorted(best_overlap)
        resolved_keys.append(ckey)

        if ckey not in existing_bib_keys:
            authors = best_entry.get("authors", ["Unknown Author"])
            author_str = " and ".join(str(a) for a in authors) if isinstance(authors, list) else str(authors)
            title_str = str(best_entry.get("title") or "Untitled").strip()
            year_val = best_entry.get("year") or 2025
            venue_str = str(best_entry.get("venue") or "arXiv preprint").strip()
            doi_str = str(best_entry.get("doi") or "").strip()
            bib_lines = [
                f"@article{{{ckey},",
                f"  author = {{{author_str}}},",
                f"  title = {{{title_str}}},",
                f"  journal = {{{venue_str}}},",
                f"  year = {{{year_val}}},",
            ]
            if doi_str:
                bib_lines.append(f"  doi = {{{doi_str}}},")
            bib_lines.append("}")
            appended_bib_blocks.append("\n".join(bib_lines))
            existing_bib_keys.add(ckey)

    if blocked_unverified and (len(verified_entries) == 0 or len(errors) > 0):
        for bkey in blocked_unverified:
            errors.append(
                f"[provenance] Reference '{bkey}' blocked: lacks a verified doi, arxiv_id, or paper_id."
            )

    gaps_data["resolved_cite_keys"] = sorted(set(resolved_keys))
    gaps_data["status"] = "enriched" if len(errors) == 0 else "error"

    target_gaps_out = out_gaps_path or gaps_path
    target_gaps_out.parent.mkdir(parents=True, exist_ok=True)
    target_gaps_out.write_text(json.dumps(gaps_data, indent=2, ensure_ascii=False), encoding="utf-8")

    target_bib_out = out_bib_path or bib_path
    if appended_bib_blocks or not target_bib_out.exists():
        target_bib_out.parent.mkdir(parents=True, exist_ok=True)
        updated_bib = (bib_text.rstrip() + "\n\n" + "\n\n".join(appended_bib_blocks) + "\n").lstrip()
        target_bib_out.write_text(updated_bib, encoding="utf-8")
    elif out_bib_path and out_bib_path.resolve() != bib_path.resolve():
        out_bib_path.parent.mkdir(parents=True, exist_ok=True)
        out_bib_path.write_text(bib_text, encoding="utf-8")

    return {
        "mode": "enrich_references",
        "passed": len(errors) == 0,
        "resolved_count": len(resolved_keys),
        "resolved_cite_keys": sorted(set(resolved_keys)),
        "blocked_unverified_entries": blocked_unverified,
        "gaps_path": str(target_gaps_out),
        "bib_path": str(target_bib_out),
        "errors": errors,
        "warnings": warnings,
    }


def seed_outline_from_storyboard(storyboard_data: dict[str, Any]) -> dict[str, Any]:
    """Seed a structured prose_outline.json from storyboard.json's logic_skeleton, figures, headline_metrics, and outcome_framing."""
    sk = storyboard_data.get("logic_skeleton") if isinstance(storyboard_data.get("logic_skeleton"), dict) else {}
    figures = storyboard_data.get("figures") if isinstance(storyboard_data.get("figures"), list) else []
    hm = storyboard_data.get("headline_metrics") if isinstance(storyboard_data.get("headline_metrics"), dict) else {}
    framing = str(storyboard_data.get("outcome_framing", "winner")).strip()

    gap_txt = str(sk.get("gap") or (sk.get("limitations") or ["Prior methods exhibit key limitations."])[0]).strip()
    prob_txt = str(sk.get("problem") or sk.get("key_idea_or_goal") or storyboard_data.get("core_thesis") or "").strip()
    app_txt = str(sk.get("approach") or sk.get("key_idea_or_goal") or "").strip()
    res_txt = str(sk.get("key_results") or "Empirical evaluations confirm consistent performance improvements.").strip()
    imp_txt = str(sk.get("implications") or "These findings provide actionable design principles for deployment.").strip()

    intro_paras: list[dict[str, Any]] = [
        {
            "paragraph_index": 1,
            "sentence_count": 3,
            "topic_sentence": gap_txt,
            "transition_sentence": prob_txt,
            "role": "gap_and_problem",
        },
        {
            "paragraph_index": 2,
            "sentence_count": 3,
            "topic_sentence": app_txt,
            "transition_sentence": res_txt,
            "role": "approach_and_contributions",
        },
    ]

    method_paras: list[dict[str, Any]] = []
    for idx, mod in enumerate(sk.get("methodology_modules") or [], start=1):
        if isinstance(mod, dict):
            mname = str(mod.get("name", f"Module {idx}")).strip()
            sref = str(mod.get("section_ref", f"Section 3.{idx}")).strip()
            cid = str(mod.get("addresses_challenge_id", f"Ch{idx}")).strip()
            method_paras.append(
                {
                    "paragraph_index": idx,
                    "sentence_count": 4,
                    "topic_sentence": f"{mname} ({sref}) addresses technical challenge {cid}.",
                    "transition_sentence": f"This module feeds directly into the downstream evaluation protocol.",
                    "module_name": mname,
                    "section_ref": sref,
                }
            )
    if not method_paras:
        method_paras.append(
            {
                "paragraph_index": 1,
                "sentence_count": 3,
                "topic_sentence": app_txt or "Our methodology isolates the core mechanism.",
                "transition_sentence": "We next evaluate this formulation across empirical regimes.",
            }
        )

    exp_paras: list[dict[str, Any]] = []
    for idx, fig in enumerate(figures, start=1):
        if not isinstance(fig, dict):
            continue
        fid = str(fig.get("id", f"Fig{idx}")).strip()
        wnr = fig.get("written_narrative_role")
        if isinstance(wnr, dict):
            top_s = str(wnr.get("why_interesting") or fig.get("title") or fid).strip()
            trans_s = str(
                wnr.get("transition_to_next_figure")
                or wnr.get("what_we_conclude")
                or fig.get("visual_takeaway")
                or ""
            ).strip()
        else:
            top_s = str(wnr or fig.get("title") or fid).strip()
            trans_s = str(fig.get("visual_takeaway") or "").strip()
        exp_paras.append(
            {
                "paragraph_index": idx,
                "sentence_count": 4,
                "figure_id": fid,
                "source_ids": fig.get("source_ids", []),
                "topic_sentence": top_s,
                "transition_sentence": trans_s,
            }
        )

    disc_paras: list[dict[str, Any]] = [
        {
            "paragraph_index": 1,
            "sentence_count": 3,
            "topic_sentence": res_txt,
            "transition_sentence": imp_txt,
            "outcome_framing": framing,
        }
    ]

    sections = [
        {
            "level": 1,
            "heading": "1. Introduction",
            "paragraph_count": len(intro_paras),
            "paragraphs": intro_paras,
        },
        {
            "level": 1,
            "heading": "3. Methodology",
            "paragraph_count": len(method_paras),
            "paragraphs": method_paras,
        },
        {
            "level": 1,
            "heading": "4. Experiments and Results",
            "paragraph_count": len(exp_paras),
            "paragraphs": exp_paras,
        },
        {
            "level": 1,
            "heading": "5. Discussion and Conclusion",
            "paragraph_count": len(disc_paras),
            "paragraphs": disc_paras,
        },
    ]

    raw_dve = storyboard_data.get("decisive_validation_experiment", "")
    if isinstance(raw_dve, dict):
        dve_str = "; ".join(
            f"{k}: {v}"
            for k, v in raw_dve.items()
            if v is not None and (not isinstance(v, (list, dict)) or bool(v)) and str(v).strip()
        )
    else:
        dve_str = str(raw_dve or "").strip()
    run_anchor = str(
        storyboard_data.get("running_example_anchor")
        or next(
            (
                f.get("running_example_anchor")
                for f in figures
                if isinstance(f, dict) and str(f.get("running_example_anchor") or "").strip()
            ),
            "",
        )
    ).strip()

    return {
        "schema_version": "1.0",
        "mode": "topic_sentence_outline",
        "paper_title": storyboard_data.get("paper_title", "Untitled"),
        "core_thesis": storyboard_data.get("core_thesis", ""),
        "domain": storyboard_data.get("domain", "mbr_ml"),
        "outcome_framing": framing,
        "dominant_dimensions": storyboard_data.get("dominant_dimensions", []),
        "decisive_validation_experiment": dve_str,
        "running_example_anchor": run_anchor,
        "headline_metrics": hm,
        "logic_skeleton": sk,
        "figure_ids": [str(f.get("id")) for f in figures if isinstance(f, dict) and f.get("id")],
        "section_count": len(sections),
        "total_paragraphs": sum(len(s["paragraphs"]) for s in sections),
        "sections": sections,
        "topic_sentence_outline": sections,
    }


def audit_prose_outline(
    outline_data: dict[str, Any],
    storyboard_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit a prose_outline.json file for topic/transition sentence completeness, logic_skeleton spine, and optional storyboard alignment."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(outline_data, dict):
        return {
            "mode": "audit_prose_outline",
            "passed": False,
            "errors": ["Root of prose_outline.json must be a JSON object."],
            "warnings": [],
        }

    framing = outline_data.get("outcome_framing")
    valid_framings = {
        "winner",
        "qualified",
        "frontier_tradeoff",
        "null_result",
        "negative",
        "negative_result",
        "refuted",
        "completed_no_winner",
        "degraded",
        "unqualified",
        "no_winner_fallback",
        "mixed",
        "diagnostic",
    }
    if framing is not None and str(framing).strip() not in valid_framings:
        errors.append(
            f"[outcome_framing] Invalid outcome_framing={framing!r} (expected one of {sorted(valid_framings)})."
        )

    sk = outline_data.get("logic_skeleton")
    if isinstance(sk, dict) and sk:
        for req_k in ("gap", "problem", "approach", "key_results", "implications"):
            if req_k in sk and (not isinstance(sk.get(req_k), str) or not str(sk.get(req_k)).strip()):
                errors.append(f"[logic_skeleton] '{req_k}' must be a non-empty string.")

    sections = outline_data.get("sections", outline_data.get("topic_sentence_outline"))
    if not isinstance(sections, list) or not sections:
        errors.append("[sections] prose_outline.json must contain a non-empty 'sections' list.")
        sections = []

    total_paras = 0
    seen_fig_ids: set[str] = set()
    for fg in outline_data.get("figure_ids") or []:
        if isinstance(fg, str) and fg.strip():
            seen_fig_ids.add(fg.strip())

    for s_idx, sec in enumerate(sections, start=1):
        if not isinstance(sec, dict):
            errors.append(f"[sections[{s_idx}]] Section entry must be a JSON object.")
            continue
        heading = str(sec.get("heading") or "").strip()
        if not heading:
            errors.append(f"[sections[{s_idx}]] Missing or empty 'heading'.")
        paras = sec.get("paragraphs")
        if not isinstance(paras, list) or not paras:
            errors.append(f"[{heading or f'Section {s_idx}'}] Must contain at least one paragraph entry.")
            continue
        for p_idx, para in enumerate(paras, start=1):
            total_paras += 1
            if not isinstance(para, dict):
                errors.append(f"[{heading} P{p_idx}] Paragraph entry must be a JSON object.")
                continue
            top_s = str(para.get("topic_sentence") or "").strip()
            trans_s = str(para.get("transition_sentence") or "").strip()
            if not top_s:
                errors.append(f"[{heading} P{p_idx}] Missing or empty 'topic_sentence'.")
            if not trans_s:
                errors.append(f"[{heading} P{p_idx}] Missing or empty 'transition_sentence'.")
            fid = para.get("figure_id")
            if isinstance(fid, str) and fid.strip():
                seen_fig_ids.add(fid.strip())

    if isinstance(storyboard_data, dict):
        sb_framing = storyboard_data.get("outcome_framing")
        if framing and sb_framing and str(framing).strip() != str(sb_framing).strip():
            errors.append(
                f"[storyboard_sync] prose_outline outcome_framing={framing!r} does not match storyboard outcome_framing={sb_framing!r}."
            )
        for fig in storyboard_data.get("figures") or []:
            if isinstance(fig, dict) and fig.get("id"):
                fid = str(fig["id"]).strip()
                if fid not in seen_fig_ids:
                    errors.append(
                        f"[storyboard_sync] Storyboard figure '{fid}' is missing from prose_outline figure_ids / experiment paragraphs."
                    )

    return {
        "mode": "audit_prose_outline",
        "passed": len(errors) == 0,
        "section_count": len(sections),
        "total_paragraphs": total_paras,
        "figure_ids": sorted(seen_fig_ids),
        "errors": errors,
        "warnings": warnings,
    }


def _collect_upstream_snapshot_hashes(paper_dir: Path) -> dict[str, str]:
    """Compute SHA-256 digests of .rsi/final_invocation.json, paper_data.json, storyboard.json, and aggregated/*.csv."""
    hashes: dict[str, str] = {}
    fixed_rel_paths = (
        ".rsi/final_invocation.json",
        "paper_data.json",
        "storyboard.json",
    )
    for rel in fixed_rel_paths:
        fp = paper_dir / rel
        if fp.is_file():
            hashes[rel] = hashlib.sha256(fp.read_bytes()).hexdigest().lower()

    agg_dir = paper_dir / "aggregated"
    if agg_dir.is_dir():
        for csv_file in sorted(agg_dir.glob("*.csv")):
            if csv_file.is_file():
                rel_key = f"aggregated/{csv_file.name}"
                hashes[rel_key] = hashlib.sha256(csv_file.read_bytes()).hexdigest().lower()

    return hashes


def snapshot_audit(
    paper_dir: Path,
    verify: bool = False,
    snapshot_path: Path | None = None,
) -> dict[str, Any]:
    """Compute or verify SHA-256 digests of .rsi/final_invocation.json, paper_data.json, storyboard.json, and aggregated/*.csv."""
    errors: list[str] = []
    warnings: list[str] = []

    if not paper_dir.exists() or not paper_dir.is_dir():
        return {
            "mode": "snapshot_audit",
            "passed": False,
            "errors": [f"Paper directory not found: {paper_dir}"],
        }

    current_hashes = _collect_upstream_snapshot_hashes(paper_dir)
    target_snap = snapshot_path or (paper_dir / "paper_snapshot.json")

    if not verify:
        if not current_hashes:
            errors.append(
                f"No upstream artifacts (.rsi/final_invocation.json, paper_data.json, storyboard.json, aggregated/*.csv) found in {paper_dir}."
            )
        payload = {
            "schema_version": "1.0",
            "mode": "snapshot_audit",
            "paper_dir": str(paper_dir),
            "file_count": len(current_hashes),
            "files": current_hashes,
        }
        if not errors:
            target_snap.parent.mkdir(parents=True, exist_ok=True)
            target_snap.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return {
            "mode": "snapshot_audit",
            "action": "record",
            "passed": len(errors) == 0,
            "snapshot_path": str(target_snap),
            "file_count": len(current_hashes),
            "files": current_hashes,
            "errors": errors,
            "warnings": warnings,
        }

    if not target_snap.exists():
        return {
            "mode": "snapshot_audit",
            "action": "verify",
            "passed": False,
            "errors": [f"Snapshot file not found for verification: {target_snap}"],
        }

    saved = json.loads(target_snap.read_text(encoding="utf-8"))
    expected_hashes = saved.get("files") if isinstance(saved, dict) and isinstance(saved.get("files"), dict) else {}
    if not expected_hashes:
        errors.append(f"Snapshot file {target_snap} contains no recorded file hashes.")

    for rel_key, exp_sha in expected_hashes.items():
        if rel_key not in current_hashes:
            errors.append(f"[snapshot_audit] Upstream artifact '{rel_key}' was deleted after snapshot.")
        elif current_hashes[rel_key] != str(exp_sha).lower():
            errors.append(
                f"[snapshot_audit] Upstream artifact '{rel_key}' was mutated: expected SHA-256 {exp_sha}, got {current_hashes[rel_key]}."
            )

    for rel_key in current_hashes:
        if rel_key not in expected_hashes:
            warnings.append(f"[snapshot_audit] New upstream artifact '{rel_key}' appeared after snapshot.")

    return {
        "mode": "snapshot_audit",
        "action": "verify",
        "passed": len(errors) == 0,
        "snapshot_path": str(target_snap),
        "files": current_hashes,
        "errors": errors,
        "warnings": warnings,
    }


def check_review_scorecard(scorecard_data: Any) -> dict[str, Any]:
    """Validate 5 orthogonal reviewer personas and area_chair synthesis in review_scorecard.json."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(scorecard_data, dict):
        return {
            "mode": "check_review_scorecard",
            "passed": False,
            "errors": ["review_scorecard.json root must be a JSON object."],
        }

    persona_map: dict[str, dict[str, Any]] = {}
    for container_key in ("reviewers", "personas", "reviews"):
        sub = scorecard_data.get(container_key)
        if isinstance(sub, dict):
            for k, v in sub.items():
                if isinstance(v, dict):
                    persona_map[str(k).strip()] = v
        elif isinstance(sub, list):
            for item in sub:
                if isinstance(item, dict):
                    pid = str(
                        item.get("persona") or item.get("id") or item.get("reviewer_id") or ""
                    ).strip()
                    if pid:
                        persona_map[pid] = item

    for req_p in REQUIRED_REVIEWER_PERSONAS:
        if req_p not in persona_map and isinstance(scorecard_data.get(req_p), dict):
            persona_map[req_p] = scorecard_data[req_p]
        if req_p not in persona_map:
            errors.append(f"[review_scorecard] Missing required orthogonal reviewer persona '{req_p}'.")
        elif not persona_map[req_p]:
            errors.append(f"[review_scorecard] Reviewer persona '{req_p}' entry must not be empty.")

    ac = scorecard_data.get("area_chair")
    if not isinstance(ac, dict):
        errors.append("[review_scorecard] Missing required 'area_chair' synthesis object.")
        ac = {}
    else:
        for num_field in ("overall_score", "soundness", "contribution", "clarity"):
            val = ac.get(num_field)
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                errors.append(
                    f"[review_scorecard] area_chair.{num_field} must be a number (got {val!r})."
                )
        for list_field in ("fatal_flaws", "action_items"):
            val = ac.get(list_field)
            if not isinstance(val, list):
                errors.append(
                    f"[review_scorecard] area_chair.{list_field} must be a list (got {type(val).__name__})."
                )

    lit_audit = scorecard_data.get("lit_review_audit")
    if lit_audit is None and isinstance(persona_map.get("R5_Novelty_Scope_Calibration"), dict):
        lit_audit = persona_map["R5_Novelty_Scope_Calibration"].get("lit_review_audit")
    if lit_audit is not None:
        if not isinstance(lit_audit, dict):
            errors.append("[anti_inflation_cap] lit_review_audit must be a JSON object.")
        else:
            lr_score = lit_audit.get("lit_review_score")
            if not isinstance(lr_score, (int, float)) or isinstance(lr_score, bool):
                errors.append(
                    f"[anti_inflation_cap] lit_review_audit.lit_review_score must be a number (got {lr_score!r})."
                )
            else:
                if lit_audit.get("descriptive_listing_only") is True and float(lr_score) > 60.0:
                    errors.append(
                        f"[anti_inflation_cap] descriptive_listing_only=True caps lit_review_score <= 60 (got {lr_score})."
                    )
                if lit_audit.get("missing_direct_comparison") is True and float(lr_score) > 60.0:
                    errors.append(
                        f"[anti_inflation_cap] missing_direct_comparison=True caps lit_review_score <= 60 (got {lr_score})."
                    )
                v_avg = lit_audit.get("venue_avg_citations")
                c_cnt = lit_audit.get("citation_count")
                if (
                    isinstance(v_avg, (int, float))
                    and not isinstance(v_avg, bool)
                    and float(v_avg) > 0.0
                    and isinstance(c_cnt, (int, float))
                    and not isinstance(c_cnt, bool)
                    and float(c_cnt) < 0.5 * float(v_avg)
                    and float(lr_score) > 55.0
                ):
                    errors.append(
                        f"[anti_inflation_cap] citation_count ({c_cnt}) < 50% of venue_avg_citations ({v_avg}) caps lit_review_score <= 55 (got {lr_score})."
                    )

    return {
        "mode": "check_review_scorecard",
        "passed": len(errors) == 0,
        "personas_found": sorted(persona_map.keys()),
        "overall_score": ac.get("overall_score"),
        "soundness": ac.get("soundness"),
        "fatal_flaw_count": len(ac.get("fatal_flaws", [])) if isinstance(ac.get("fatal_flaws"), list) else None,
        "errors": errors,
        "warnings": warnings,
    }


def check_layout_audit(layout_data: Any) -> dict[str, Any]:
    """Validate per-figure/table PDF visual layout audit schema and reject unresolved layout issues."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(layout_data, dict):
        return {
            "mode": "check_layout_audit",
            "passed": False,
            "errors": ["layout_audit.json root must be a JSON object."],
            "warnings": [],
        }

    fig_tabs = layout_data.get("figure_and_tables")
    if not isinstance(fig_tabs, dict):
        errors.append("[layout_audit] Missing or non-dict 'figure_and_tables' object.")
    else:
        for item_name, details in fig_tabs.items():
            if not isinstance(details, dict):
                errors.append(f"[layout_audit] figure_and_tables['{item_name}'] must be an object.")
                continue
            if "detected_issue" not in details or not isinstance(details.get("detected_issue"), str):
                errors.append(f"[layout_audit] figure_and_tables['{item_name}'] missing string 'detected_issue'.")
                continue
            if "suggested_fix" not in details or not isinstance(details.get("suggested_fix"), str):
                errors.append(f"[layout_audit] figure_and_tables['{item_name}'] missing string 'suggested_fix'.")
            issue_str = details.get("detected_issue", "").strip()
            if issue_str and issue_str.lower() != "none":
                errors.append(
                    f"[layout_audit] Unresolved layout issue on '{item_name}': {issue_str} (fix: {details.get('suggested_fix', '').strip()})"
                )

    other_issues = layout_data.get("other_issues")
    if not isinstance(other_issues, list):
        errors.append("[layout_audit] Missing or non-list 'other_issues' array.")
    else:
        for idx, item in enumerate(other_issues):
            if not isinstance(item, dict):
                errors.append(f"[layout_audit] other_issues[{idx}] must be an object.")
                continue
            for req_k in ("page", "element", "detected_issue", "suggested_fix"):
                if req_k not in item:
                    errors.append(f"[layout_audit] other_issues[{idx}] missing '{req_k}'.")
            issue_str = str(item.get("detected_issue") or "").strip()
            if issue_str and issue_str.lower() != "none":
                errors.append(
                    f"[layout_audit] Unresolved issue at page {item.get('page')} ({item.get('element')}): {issue_str} (fix: {str(item.get('suggested_fix') or '').strip()})"
                )

    return {
        "mode": "check_layout_audit",
        "passed": len(errors) == 0,
        "items_checked": len(fig_tabs) if isinstance(fig_tabs, dict) else 0,
        "other_issue_entries": len(other_issues) if isinstance(other_issues, list) else 0,
        "errors": errors,
        "warnings": warnings,
    }


def _find_manuscript_in_dir(d: Path) -> Path | None:
    for name in ("manuscript.md", "draft.md", "paper.md", "main.tex", "manuscript.tex", "draft.tex"):
        cand = d / name
        if cand.is_file():
            return cand
    for ext in ("*.md", "*.tex"):
        matches = [p for p in sorted(d.glob(ext)) if not p.name.lower().startswith("rebuttal")]
        if matches:
            return matches[0]
    return None


def verify_revision_gate(
    before_dir: Path,
    after_dir: Path,
    sxs_report_path: Path | None = None,
) -> dict[str, Any]:
    """Compare before vs after review scorecards, sub-axis tie-breakers, SxS verdict, evidence-map status, and snapshot hashes."""
    errors: list[str] = []
    warnings: list[str] = []

    if not before_dir.is_dir():
        errors.append(f"--before-dir not found: {before_dir}")
    if not after_dir.is_dir():
        errors.append(f"--after-dir not found: {after_dir}")
    if errors:
        return {"mode": "verify_revision_gate", "passed": False, "errors": errors}

    # 1. Compare review_scorecard.json
    b_sc_path = before_dir / "review_scorecard.json"
    a_sc_path = after_dir / "review_scorecard.json"
    b_overall = a_overall = b_sound = a_sound = None
    sub_axis_deltas: dict[str, float] = {}
    total_gain = 0.0
    total_drop = 0.0
    sxs_score: int | None = None
    sxs_verdict: str | None = None

    if not b_sc_path.is_file():
        errors.append(f"Missing review_scorecard.json in before_dir: {b_sc_path}")
    if not a_sc_path.is_file():
        errors.append(f"Missing review_scorecard.json in after_dir: {a_sc_path}")

    if b_sc_path.is_file() and a_sc_path.is_file():
        b_sc = json.loads(b_sc_path.read_text(encoding="utf-8"))
        a_sc = json.loads(a_sc_path.read_text(encoding="utf-8"))
        b_rep = check_review_scorecard(b_sc)
        a_rep = check_review_scorecard(a_sc)
        for e in b_rep["errors"]:
            errors.append(f"[before scorecard] {e}")
        for e in a_rep["errors"]:
            errors.append(f"[after scorecard] {e}")

        b_ac = b_sc.get("area_chair", {}) if isinstance(b_sc.get("area_chair"), dict) else {}
        a_ac = a_sc.get("area_chair", {}) if isinstance(a_sc.get("area_chair"), dict) else {}
        b_overall = b_ac.get("overall_score")
        a_overall = a_ac.get("overall_score")
        b_sound = b_ac.get("soundness")
        a_sound = a_ac.get("soundness")

        shared_axes = sorted(
            ({"soundness", "contribution", "clarity"} | (set(b_ac.keys()) & set(a_ac.keys())))
            - {"overall_score", "confidence"}
        )
        for ax in shared_axes:
            bv = b_ac.get(ax)
            av = a_ac.get(ax)
            if (
                isinstance(bv, (int, float))
                and not isinstance(bv, bool)
                and isinstance(av, (int, float))
                and not isinstance(av, bool)
            ):
                delta = round(float(av) - float(bv), 4)
                sub_axis_deltas[ax] = delta
                if delta > 0.0:
                    total_gain += delta
                elif delta < 0.0:
                    total_drop += abs(delta)

        if isinstance(b_overall, (int, float)) and isinstance(a_overall, (int, float)):
            if float(a_overall) < float(b_overall):
                errors.append(
                    f"[revision_gate] overall_score degraded from {b_overall} to {a_overall}."
                )
            elif float(a_overall) == float(b_overall) and total_drop > total_gain + 1e-9:
                errors.append(
                    f"[revision_gate] overall_score tied at {a_overall} with net sub-axis regression (total_drop={round(total_drop, 4)} > total_gain={round(total_gain, 4)}): {sub_axis_deltas}."
                )
        if isinstance(b_sound, (int, float)) and isinstance(a_sound, (int, float)):
            if float(a_sound) < float(b_sound):
                errors.append(
                    f"[revision_gate] soundness degraded from {b_sound} to {a_sound}."
                )

        b_flaws = [str(x).strip() for x in (b_ac.get("fatal_flaws") or []) if str(x).strip()]
        a_flaws = [str(x).strip() for x in (a_ac.get("fatal_flaws") or []) if str(x).strip()]
        new_flaws = [f for f in a_flaws if f not in set(b_flaws)]
        if new_flaws or len(a_flaws) > len(b_flaws):
            errors.append(
                f"[revision_gate] After revision introduced new or more fatal_flaws: before={b_flaws}, after={a_flaws}."
            )

    # 1b. Optional Order-Swapped Blind SxS Revision Adjudication
    eff_sxs = sxs_report_path
    if eff_sxs is None:
        auto_sxs = after_dir / "sxs_revision_report.json"
        if auto_sxs.is_file():
            eff_sxs = auto_sxs
    elif not eff_sxs.is_file():
        errors.append(f"[revision_gate] Missing --sxs-report file: {eff_sxs}")
        eff_sxs = None

    if eff_sxs is not None:
        try:
            sxs_data = json.loads(eff_sxs.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"[revision_gate] Failed to parse SxS report '{eff_sxs}': {exc}")
            sxs_data = {}
        if isinstance(sxs_data, dict):
            sxs_score_map = {"after": 1, "tie": 0, "before": -1}
            sxs_verdict_map = {2: "win", 1: "leaning_win", 0: "tie", -1: "leaning_loss", -2: "loss"}
            fw = str(sxs_data.get("forward_winner", "")).strip().lower()
            rw = str(sxs_data.get("reverse_winner", "")).strip().lower()
            if fw not in sxs_score_map or rw not in sxs_score_map:
                errors.append(
                    f"[revision_gate] Invalid SxS winners (forward_winner={fw!r}, reverse_winner={rw!r}); expected 'before', 'after', or 'tie'."
                )
            else:
                sxs_score = sxs_score_map[fw] + sxs_score_map[rw]
                sxs_verdict = sxs_verdict_map[sxs_score]
                if sxs_score < 0:
                    errors.append(
                        f"[revision_gate] Order-swapped SxS adjudicated regression: verdict='{sxs_verdict}' (sxs_score={sxs_score}, forward={fw}, reverse={rw})."
                    )
        else:
            errors.append(f"[revision_gate] SxS report '{eff_sxs}' must be a JSON object.")

    # 2. Check evidence-map pass status in after_dir (and compare error count against before_dir)
    a_ms = _find_manuscript_in_dir(after_dir)
    b_ms = _find_manuscript_in_dir(before_dir)
    a_pd = after_dir / "paper_data.json"
    b_pd = before_dir / "paper_data.json"
    eff_a_pd = a_pd if a_pd.is_file() else (b_pd if b_pd.is_file() else None)
    eff_b_pd = b_pd if b_pd.is_file() else eff_a_pd

    if a_ms is not None and eff_a_pd is not None:
        a_pd_data = json.loads(eff_a_pd.read_text(encoding="utf-8"))
        a_ev = verify_evidence_map(
            a_ms.read_text(encoding="utf-8"),
            a_pd_data,
            draft_path=a_ms,
            paper_data_path=eff_a_pd,
            strict_tables=True,
        )
        b_err_count = 0
        if b_ms is not None and eff_b_pd is not None:
            b_pd_data = json.loads(eff_b_pd.read_text(encoding="utf-8"))
            b_ev = verify_evidence_map(
                b_ms.read_text(encoding="utf-8"),
                b_pd_data,
                draft_path=b_ms,
                paper_data_path=eff_b_pd,
                strict_tables=True,
            )
            b_err_count = len(b_ev["errors"])
        if not a_ev["passed"] or len(a_ev["errors"]) > b_err_count:
            errors.append(
                f"[revision_gate] Evidence map failed in after_dir ({len(a_ev['errors'])} error(s)): {a_ev['errors']}"
            )

    # 3. Verify upstream snapshot hashes were not mutated
    b_hashes = _collect_upstream_snapshot_hashes(before_dir)
    a_hashes = _collect_upstream_snapshot_hashes(after_dir)
    if (before_dir / "paper_snapshot.json").is_file() and not b_hashes:
        snap_loaded = json.loads((before_dir / "paper_snapshot.json").read_text(encoding="utf-8"))
        if isinstance(snap_loaded.get("files"), dict):
            b_hashes = {str(k): str(v).lower() for k, v in snap_loaded["files"].items()}

    for rel_key, b_sha in b_hashes.items():
        if rel_key not in a_hashes:
            errors.append(
                f"[revision_gate] Upstream experimental artifact '{rel_key}' missing in after_dir."
            )
        elif a_hashes[rel_key] != b_sha:
            errors.append(
                f"[revision_gate] Upstream experimental artifact '{rel_key}' was mutated during revision (before={b_sha}, after={a_hashes[rel_key]})."
            )

    if (after_dir / "paper_snapshot.json").is_file():
        snap_rep = snapshot_audit(after_dir, verify=True, snapshot_path=after_dir / "paper_snapshot.json")
        if not snap_rep["passed"]:
            errors.extend(snap_rep["errors"])

    return {
        "mode": "verify_revision_gate",
        "passed": len(errors) == 0,
        "before_overall_score": b_overall,
        "after_overall_score": a_overall,
        "before_soundness": b_sound,
        "after_soundness": a_sound,
        "sub_axis_deltas": sub_axis_deltas,
        "total_gain": round(total_gain, 4),
        "total_drop": round(total_drop, 4),
        "sxs_score": sxs_score,
        "sxs_verdict": sxs_verdict,
        "errors": errors,
        "warnings": warnings,
    }


def run_self_test() -> dict[str, Any]:
    """Run built-in verification suite for prose_outline_audit.py."""
    import tempfile

    checks: list[dict[str, Any]] = []
    all_passed = True

    def _record(name: str, ok: bool, detail: str = "") -> None:
        nonlocal all_passed
        if not ok:
            all_passed = False
        checks.append({"check": name, "passed": ok, "detail": detail})

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # 1. --from-storyboard seeding
        sb_sample = {
            "paper_title": "MBR ML Test",
            "core_thesis": "Regime-sequestered RF improves permeate prediction.",
            "domain": "mbr_ml",
            "outcome_framing": "winner",
            "dominant_dimensions": ["Higher", "Cheaper"],
            "decisive_validation_experiment": "5-fold SRT regime evaluation.",
            "headline_metrics": {
                "control_best": {"mean": 1.84, "std": 0.21},
                "winner": {"mean": 1.12, "std": 0.09, "mean_delta": -0.72},
            },
            "logic_skeleton": {
                "paper_type": "cross_domain",
                "gap": "Static models miss fouling drift.",
                "problem": "Predicting permeate TN/TP across SRT shifts.",
                "approach": "Regime-sequestered RF + SHAP/PDP.",
                "key_results": "RF achieves 1.12 ± 0.09 mg/L RMSE.",
                "implications": "Enables low-energy DO control windows.",
                "methodology_modules": [
                    {
                        "name": "Regime-Validated Ensemble",
                        "addresses_challenge_id": "Ch1",
                        "section_ref": "Section 3.1",
                    }
                ],
            },
            "figures": [
                {
                    "id": "Fig1",
                    "title": "SRT Regime Trajectory",
                    "source_ids": ["result.winner"],
                    "visual_takeaway": "RF reduces error across all regimes.",
                    "written_narrative_role": {
                        "why_interesting": "SRT transitions shift biomass inventory.",
                        "why_this_experiment": "Track 351 days across 5 SRT phases.",
                        "what_we_conclude": "RF maintains calibrated predictions.",
                    },
                }
            ],
        }
        seeded = seed_outline_from_storyboard(sb_sample)
        _record(
            "seed_outline_from_storyboard",
            seeded["section_count"] == 4 and seeded["outcome_framing"] == "winner" and "Fig1" in seeded["figure_ids"],
            f"sections={seeded['section_count']}",
        )

        # 2. --detect-reference-gaps + --enrich-references + --verify-polish-diff --gaps
        draft_before = (
            "# 1. Introduction\n\n"
            "Prior work on membrane fouling relies on static stoichiometric assumptions that fail under SRT shifts.\n"
            "Our Random Forest model achieves 1.12 ± 0.09 mg/L RMSE @evidence[[result.winner]].\n"
        )
        gaps_rep = detect_reference_gaps(draft_before)
        gaps_path = tmp / "gaps.json"
        gaps_path.write_text(json.dumps(gaps_rep, indent=2), encoding="utf-8")
        _record(
            "detect_reference_gaps_schema",
            gaps_rep["status"] == "ready"
            and gaps_rep["summary"]["total_gaps"] >= 1
            and all(
                k in gaps_rep["gaps"][0]
                for k in ("gap_id", "section_id", "line", "claim_text", "reason", "citation_intent", "suggested_query", "priority")
            ),
            f"summary={gaps_rep['summary']}",
        )

        bib_path = tmp / "refs.bib"
        bib_path.write_text("", encoding="utf-8")
        prov_good_path = tmp / "references_provenance.json"
        prov_good_path.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "entries": [
                        {
                            "cite_key": "wang2024membrane",
                            "doi": "10.1016/j.watres.2024.121001",
                            "arxiv_id": None,
                            "paper_id": "W12345",
                            "title": "Membrane fouling and stoichiometric assumptions under SRT shifts",
                            "authors": ["Wang, L."],
                            "year": 2024,
                            "venue": "Water Research",
                            "has_verified_id": True,
                            "verification_source": "openalex",
                            "claim_context": "Prior work on membrane fouling relies on static stoichiometric assumptions",
                        }
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        enrich_rep = enrich_references(gaps_path, bib_path, prov_good_path)
        _record(
            "enrich_references_verified",
            enrich_rep["passed"] and "wang2024membrane" in enrich_rep["resolved_cite_keys"],
            f"errors={enrich_rep['errors']}",
        )

        # Unverified reference must be blocked
        prov_bad_path = tmp / "references_provenance_bad.json"
        prov_bad_path.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "entries": [
                        {
                            "cite_key": "hallucinated2025",
                            "doi": None,
                            "arxiv_id": None,
                            "paper_id": None,
                            "title": "Membrane fouling and stoichiometric assumptions",
                            "has_verified_id": False,
                        }
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        gaps_path_bad = tmp / "gaps_bad.json"
        gaps_path_bad.write_text(json.dumps(gaps_rep, indent=2), encoding="utf-8")
        enrich_bad_rep = enrich_references(gaps_path_bad, bib_path, prov_bad_path)
        _record(
            "enrich_references_blocks_unverified",
            not enrich_bad_rep["passed"] and "hallucinated2025" in enrich_bad_rep["blocked_unverified_entries"],
            f"blocked={enrich_bad_rep['blocked_unverified_entries']}",
        )

        # Polish diff with --gaps allows resolved_cite_key and blocks unauthorized citation
        enriched_gaps_data = json.loads(gaps_path.read_text(encoding="utf-8"))
        draft_after_good = (
            "# 1. Introduction\n\n"
            "Prior work on membrane fouling relies on static stoichiometric assumptions that fail under SRT shifts \\cite{wang2024membrane}.\n"
            "Our Random Forest model achieves 1.12 ± 0.09 mg/L RMSE @evidence[[result.winner]].\n"
        )
        pdiff_good = verify_polish_diff(draft_before, draft_after_good, gaps_data=enriched_gaps_data)
        _record("polish_diff_gaps_allows_verified", pdiff_good["passed"], f"errors={pdiff_good['errors']}")

        draft_after_bad = (
            "# 1. Introduction\n\n"
            "Prior work on membrane fouling relies on static stoichiometric assumptions \\cite{fake2099}.\n"
            "Our Random Forest model achieves 1.12 ± 0.09 mg/L RMSE @evidence[[result.winner]].\n"
        )
        pdiff_bad = verify_polish_diff(draft_before, draft_after_bad, gaps_data=enriched_gaps_data)
        _record(
            "polish_diff_gaps_blocks_unauthorized",
            not pdiff_bad["passed"] and "fake2099" in pdiff_bad["unauthorized_added_citations"],
            f"errors={pdiff_bad['errors']}",
        )

        # 3. --strict-tables in --verify-evidence-map (Markdown + LaTeX tables)
        pd_path = tmp / "paper_data.json"
        pd_payload = {
            "schema_version": "1.0",
            "outcome_framing": "winner",
            "control_best": {"node_id": "DNN", "mean": 1.84, "std": 0.21},
            "winner": {"node_id": "RF", "mean": 1.12, "std": 0.09, "mean_delta": -0.72},
            "namespaces": {
                "result": {
                    "winner": {"mean": 1.12, "std": 0.09},
                    "control_best": {"mean": 1.84, "std": 0.21},
                }
            },
        }
        pd_path.write_text(json.dumps(pd_payload, indent=2), encoding="utf-8")

        ms_tables_good = tmp / "ms_good.md"
        ms_tables_good.write_text(
            "RF achieves 1.12 ± 0.09 @evidence[[result.winner]].\n\n"
            "| Model | Test RMSE (mg/L) |\n"
            "|---|---|\n"
            "| DNN | 1.84 ± 0.21 |\n"
            "| RF | 1.12 ± 0.09 |\n\n"
            "\\begin{tabular}{lc}\n"
            "Model & RMSE \\\\\n"
            "DNN & 1.84 \\pm 0.21 \\\\\n"
            "RF & 1.12 \\pm 0.09 \\\\\n"
            "\\end{tabular}\n",
            encoding="utf-8",
        )
        ev_good = verify_evidence_map(
            ms_tables_good.read_text(encoding="utf-8"),
            pd_payload,
            draft_path=ms_tables_good,
            paper_data_path=pd_path,
            strict_tables=True,
        )
        _record(
            "verify_evidence_map_strict_tables_good",
            ev_good["passed"] and ev_good["verified_table_cell_count"] >= 4,
            f"cells={ev_good['verified_table_cell_count']} errors={ev_good['errors']}",
        )

        ms_tables_bad = tmp / "ms_bad.md"
        ms_tables_bad.write_text(
            "RF achieves 1.12 ± 0.09 @evidence[[result.winner]].\n\n"
            "| Model | Test RMSE (mg/L) |\n"
            "|---|---|\n"
            "| RF | 0.65 ± 0.02 |\n",
            encoding="utf-8",
        )
        ev_bad = verify_evidence_map(
            ms_tables_bad.read_text(encoding="utf-8"),
            pd_payload,
            draft_path=ms_tables_bad,
            paper_data_path=pd_path,
            strict_tables=True,
        )
        _record(
            "verify_evidence_map_strict_tables_bad_blocked",
            not ev_bad["passed"] and any("strict_tables" in e for e in ev_bad["errors"]),
            f"errors={ev_bad['errors']}",
        )

        # 4. --snapshot-audit, --check-review-scorecard, and --verify-revision-gate
        before_dir = tmp / "before_rev"
        after_dir = tmp / "after_rev"
        for d in (before_dir, after_dir):
            (d / ".rsi").mkdir(parents=True, exist_ok=True)
            (d / "aggregated").mkdir(parents=True, exist_ok=True)
            (d / ".rsi" / "final_invocation.json").write_text('{"winner": "RF"}', encoding="utf-8")
            (d / "paper_data.json").write_text(json.dumps(pd_payload, indent=2), encoding="utf-8")
            (d / "storyboard.json").write_text(json.dumps(sb_sample, indent=2), encoding="utf-8")
            (d / "aggregated" / "metrics.csv").write_text("model,rmse\nRF,1.12\n", encoding="utf-8")
            (d / "manuscript.md").write_text(ms_tables_good.read_text(encoding="utf-8"), encoding="utf-8")

        snap_rec = snapshot_audit(before_dir, verify=False)
        snap_ver = snapshot_audit(before_dir, verify=True)
        _record(
            "snapshot_audit_record_and_verify",
            snap_rec["passed"] and snap_ver["passed"] and snap_rec["file_count"] == 4,
            f"files={list(snap_rec['files'].keys())}",
        )

        base_scorecard = {
            "schema_version": "1.0",
            "reviewers": {
                p: {"score": 7, "comments": "Solid empirical evaluation."}
                for p in REQUIRED_REVIEWER_PERSONAS
            },
            "area_chair": {
                "overall_score": 7.0,
                "soundness": 3.5,
                "contribution": 3.5,
                "clarity": 4.0,
                "fatal_flaws": [],
                "action_items": ["Clarify SRT transition window."],
            },
        }
        after_scorecard = json.loads(json.dumps(base_scorecard))
        after_scorecard["area_chair"]["overall_score"] = 7.8
        after_scorecard["area_chair"]["soundness"] = 4.0

        (before_dir / "review_scorecard.json").write_text(json.dumps(base_scorecard, indent=2), encoding="utf-8")
        (after_dir / "review_scorecard.json").write_text(json.dumps(after_scorecard, indent=2), encoding="utf-8")

        sc_rep = check_review_scorecard(base_scorecard)
        _record("check_review_scorecard_valid", sc_rep["passed"], f"errors={sc_rep['errors']}")

        rev_good = verify_revision_gate(before_dir, after_dir)
        _record("verify_revision_gate_good", rev_good["passed"], f"errors={rev_good['errors']}")

        # Mutate upstream file and degrade score in after_dir -> must fail revision gate
        degraded_sc = json.loads(json.dumps(base_scorecard))
        degraded_sc["area_chair"]["overall_score"] = 6.0
        degraded_sc["area_chair"]["fatal_flaws"] = ["F3_Data_Leakage"]
        (after_dir / "review_scorecard.json").write_text(json.dumps(degraded_sc, indent=2), encoding="utf-8")
        (after_dir / "aggregated" / "metrics.csv").write_text("model,rmse\nRF,0.50\n", encoding="utf-8")
        rev_bad = verify_revision_gate(before_dir, after_dir)
        _record(
            "verify_revision_gate_blocks_degradation_and_mutation",
            not rev_bad["passed"] and len(rev_bad["errors"]) >= 3,
            f"errors={rev_bad['errors']}",
        )

        # 5. audit_prose_outline (valid + broken)
        aud_good = audit_prose_outline(seeded, storyboard_data=sb_sample)
        _record("audit_prose_outline_valid", aud_good["passed"], f"errors={aud_good['errors']}")

        broken_outline = json.loads(json.dumps(seeded))
        broken_outline["sections"][0]["paragraphs"][0]["topic_sentence"] = ""
        aud_bad = audit_prose_outline(broken_outline, storyboard_data=sb_sample)
        _record(
            "audit_prose_outline_blocks_empty_topic",
            not aud_bad["passed"] and len(aud_bad["errors"]) >= 1,
            f"errors={aud_bad['errors']}",
        )

        # 6. enrich_references with mixed provenance (unverified + verified using abstract_or_claim_snippet)
        prov_mixed_path = tmp / "references_provenance_mixed.json"
        prov_mixed_path.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "entries": [
                        {
                            "cite_key": "unverified2025",
                            "doi": None,
                            "arxiv_id": None,
                            "paper_id": None,
                            "title": "Membrane fouling and stoichiometric assumptions under SRT shifts",
                            "has_verified_id": False,
                            "abstract_or_claim_snippet": "Prior work on membrane fouling relies on static stoichiometric assumptions",
                        },
                        {
                            "cite_key": "chen2024verified",
                            "doi": "10.1016/j.watres.2024.999999",
                            "arxiv_id": None,
                            "paper_id": "W99999",
                            "title": "Stoichiometric assumptions in membrane fouling models",
                            "has_verified_id": True,
                            "verified_source": "openalex",
                            "abstract_or_claim_snippet": "Prior work on membrane fouling relies on static stoichiometric assumptions that fail under SRT shifts.",
                        },
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        gaps_mixed_path = tmp / "gaps_mixed.json"
        gaps_mixed_path.write_text(json.dumps(gaps_rep, indent=2), encoding="utf-8")
        enrich_mixed_rep = enrich_references(gaps_mixed_path, bib_path, prov_mixed_path)
        _record(
            "enrich_references_mixed_provenance_snippet",
            enrich_mixed_rep["passed"]
            and "chen2024verified" in enrich_mixed_rep["resolved_cite_keys"]
            and "unverified2025" in enrich_mixed_rep["blocked_unverified_entries"]
            and "unverified2025" not in enrich_mixed_rep["resolved_cite_keys"],
            f"resolved={enrich_mixed_rep['resolved_cite_keys']} blocked={enrich_mixed_rep['blocked_unverified_entries']}",
        )

        # 7. --strict-tables blocks fabricated std matching metadata seed=1
        pd_with_seeds = json.loads(json.dumps(pd_payload))
        pd_with_seeds["winner"]["seeds"] = [1, 2, 3, 4, 5]
        pd_with_seeds["winner"]["n"] = 5
        ms_seed_spoof = tmp / "ms_seed_spoof.md"
        ms_seed_spoof.write_text(
            "RF achieves 1.12 ± 0.09 @evidence[[result.winner]].\n\n"
            "| Model | RMSE (24h) |\n"
            "|---|---|\n"
            "| RF | 1.12 ± 1.00 |\n",
            encoding="utf-8",
        )
        ev_seed_spoof = verify_evidence_map(
            ms_seed_spoof.read_text(encoding="utf-8"),
            pd_with_seeds,
            draft_path=ms_seed_spoof,
            paper_data_path=pd_path,
            strict_tables=True,
        )
        _record(
            "strict_tables_blocks_paired_std_seed_spoof",
            not ev_seed_spoof["passed"] and any("strict_tables" in e for e in ev_seed_spoof["errors"]),
            f"errors={ev_seed_spoof['errors']}",
        )

        # 8. --export-section-contract + --check-cold-reader + 9-class verify_polish_diff
        exported_contract = export_section_contract(
            seeded,
            storyboard_data=sb_sample,
            paper_data=pd_payload,
            language="en",
        )
        _record(
            "export_section_contract_valid",
            len(exported_contract.get("sections", [])) >= 3
            and any("1.12" in str(q) for q in exported_contract.get("shared_quantities", [])),
            f"sections={len(exported_contract.get('sections', []))} shared_quantities={exported_contract.get('shared_quantities', [])}",
        )

        cr_good = check_cold_reader_report(
            {
                "isolated_input_confirmed": True,
                "reconstructed_key_idea": "Regime-sequestered RF and SHAP/PDP calibrate permeate predictions across SRT shifts.",
                "ghost_symbols_or_acronyms": [],
                "cross_section_contradictions": [],
                "strawman_or_overclaim_quotes": [],
            },
            sb_sample,
        )
        cr_bad = check_cold_reader_report(
            {
                "isolated_input_confirmed": False,
                "reconstructed_key_idea": "Unrelated topic.",
                "ghost_symbols_or_acronyms": ["\\eta_x"],
                "cross_section_contradictions": [],
                "strawman_or_overclaim_quotes": [],
            },
            sb_sample,
        )
        _record(
            "check_cold_reader_gate",
            cr_good["passed"] and not cr_bad["passed"] and len(cr_bad["errors"]) >= 2,
            f"good={cr_good['passed']} bad_errs={len(cr_bad['errors'])}",
        )

        pdiff_word_num = verify_polish_diff(
            "Our method evaluates four SRT baselines and only updates weights periodically.",
            "Our method evaluates 4 SRT baselines and only updates weights periodically.",
        )
        pdiff_scope_drop = verify_polish_diff(
            "Our method evaluates 4 SRT baselines and only updates weights periodically.",
            "Our method evaluates 4 SRT baselines and updates weights.",
        )
        _record(
            "polish_diff_9class_word_num_and_scope",
            pdiff_word_num["passed"] and not pdiff_scope_drop["passed"],
            f"word_num={pdiff_word_num['errors']} scope_drop={pdiff_scope_drop['errors']}",
        )

        # 9. LaTeX figure/equation sync, canonical --paradigm tokens, and Mode 4 rebuttal check
        tex_draft = tmp / "sample_ms.tex"
        tex_draft.write_text(
            "\\section{Introduction}\\label{sec:intro}\n"
            "Fouling across the 10-day SRT transition appears in Figure~\\ref{fig:teaser}.\n\n"
            "\\section{Related Work}\\label{sec:rel}\n"
            "Prior models degrade under regime drift.\n\n"
            "\\section{Methodology}\\label{sec:method}\n"
            "\\subsection{Regime-Validated Ensemble}\\label{sec:rf}\n"
            "Across the 10-day SRT transition, we optimize Equation~\\cref{eq:obj}.\n"
            "\\begin{equation}\\label{eq:obj}\n"
            "L = \\|y - \\hat{y}\\|_2^2\n"
            "\\end{equation}\n\n"
            "\\section{Experiments}\\label{sec:exp}\n"
            "On the 10-day SRT transition, our ablation (-A) improves accuracy from 71.2\\% to 84.6\\%.\n",
            encoding="utf-8",
        )
        sb_tex = json.loads(json.dumps(sb_sample))
        sb_tex["figures"][0]["is_teaser"] = True
        sb_tex["figures"][0]["running_example_anchor"] = "10-day SRT transition"
        fsync_tex = check_figure_sync(tex_draft.read_text(encoding="utf-8"), sb_tex)
        presub_stem = check_pre_submission(tex_draft.read_text(encoding="utf-8"), sb_tex, paradigm="STEM")
        presub_econ = check_pre_submission(tex_draft.read_text(encoding="utf-8"), None, paradigm="Finance_Economics")
        presub_hum = check_pre_submission(tex_draft.read_text(encoding="utf-8"), None, paradigm="Humanities")
        mode4_reb = (
            "## (a) Reviewer Mindset Summary\n"
            "Reviewer 1 matches Cluster 0 (up-rate 14.7%, share 20.4%, Cohen's d = 1.20).\n\n"
            "## (b) Global Strategy Priorities\n"
            "Avoid bare revision promises (-14.6% delta).\n\n"
            "## (c) Per-Concern Plan and Draft Prose\n"
            "### R1.W1 [Section and Accuracy Clarification]\n"
            "In Sec. 3.1 and Eq. 11, accuracy improves from 71.2% to 84.6% (`\\textcolor{blue}{Clarified in Sec. 3.1.}`).\n"
        )
        reb_rep = check_rebuttal(mode4_reb, tex_draft.read_text(encoding="utf-8"), sb_tex)
        _record(
            "latex_sync_paradigms_and_mode4_rebuttal",
            fsync_tex["passed"]
            and presub_stem["ready_to_submit"]
            and presub_econ["ready_to_submit"]
            and presub_hum["ready_to_submit"]
            and reb_rep["passed"],
            f"fsync={fsync_tex['errors']} reb={reb_rep['errors']}",
        )

        # 10. PaperOrchestra grafts: P0/P1 gap triage, layout_audit, anti-inflation lit caps, sub-axis tie-breaker & swapped SxS
        p0_gap_check = (
            gaps_rep["summary"].get("p0_gaps", 0) >= 1
            and "p1_gaps" in gaps_rep["summary"]
            and all(g.get("citation_priority") in {"P0", "P1"} for g in gaps_rep["gaps"])
        )
        _record("detect_reference_gaps_p0_p1_triage", p0_gap_check, f"summary={gaps_rep['summary']}")

        layout_ok = check_layout_audit(
            {
                "figure_and_tables": {
                    "Figure 1": {"detected_issue": "None", "suggested_fix": "None"},
                    "Table 1": {"detected_issue": "None", "suggested_fix": "None"},
                },
                "other_issues": [],
            }
        )
        layout_bad = check_layout_audit(
            {
                "figure_and_tables": {
                    "Table 2": {"detected_issue": "Overflows right margin", "suggested_fix": "Use tabularx"}
                },
                "other_issues": [
                    {"page": 4, "element": "Section 3", "detected_issue": "Orphan header", "suggested_fix": "Tighten spacing"}
                ],
            }
        )
        _record(
            "check_layout_audit_gate",
            layout_ok["passed"] and (not layout_bad["passed"]) and len(layout_bad["errors"]) == 2,
            f"bad_errors={layout_bad['errors']}",
        )

        base_sc = {
            "reviewers": {
                "R1_Domain_Process_Engineer": {"score": 7},
                "R2_ML_Methodology_Leakage": {"score": 7},
                "R3_Ablation_Statistical_Rigor": {"score": 7},
                "R4_Clarity_Visual_Density": {"score": 7},
                "R5_Novelty_Scope_Calibration": {"score": 7},
            },
            "area_chair": {
                "overall_score": 7.0,
                "soundness": 7.0,
                "contribution": 7.0,
                "clarity": 7.0,
                "fatal_flaws": [],
                "action_items": [],
            },
        }
        sc_inflated = copy.deepcopy(base_sc)
        sc_inflated["lit_review_audit"] = {
            "descriptive_listing_only": True,
            "missing_direct_comparison": True,
            "citation_count": 8,
            "venue_avg_citations": 30,
            "lit_review_score": 78,
        }
        sc_inflated_rep = check_review_scorecard(sc_inflated)
        _record(
            "anti_inflation_lit_review_caps",
            (not sc_inflated_rep["passed"]) and len(sc_inflated_rep["errors"]) == 3,
            f"errors={sc_inflated_rep['errors']}",
        )

        rev_b_dir = tmp / "rev_before"
        rev_a_dir = tmp / "rev_after"
        rev_b_dir.mkdir(exist_ok=True)
        rev_a_dir.mkdir(exist_ok=True)
        (rev_b_dir / "review_scorecard.json").write_text(json.dumps(base_sc), encoding="utf-8")

        sc_tie_bad = copy.deepcopy(base_sc)
        sc_tie_bad["area_chair"]["contribution"] = 7.2
        sc_tie_bad["area_chair"]["clarity"] = 6.5
        (rev_a_dir / "review_scorecard.json").write_text(json.dumps(sc_tie_bad), encoding="utf-8")
        tie_bad_rep = verify_revision_gate(rev_b_dir, rev_a_dir)

        sc_tie_ok = copy.deepcopy(base_sc)
        sc_tie_ok["area_chair"]["clarity"] = 7.3
        (rev_a_dir / "review_scorecard.json").write_text(json.dumps(sc_tie_ok), encoding="utf-8")
        sxs_win_path = tmp / "sxs_win.json"
        sxs_win_path.write_text(json.dumps({"forward_winner": "after", "reverse_winner": "tie"}), encoding="utf-8")
        sxs_loss_path = tmp / "sxs_loss.json"
        sxs_loss_path.write_text(json.dumps({"forward_winner": "before", "reverse_winner": "before"}), encoding="utf-8")
        rev_sxs_ok = verify_revision_gate(rev_b_dir, rev_a_dir, sxs_report_path=sxs_win_path)
        rev_sxs_bad = verify_revision_gate(rev_b_dir, rev_a_dir, sxs_report_path=sxs_loss_path)
        _record(
            "revision_gate_subaxis_tiebreaker_and_swapped_sxs",
            (not tie_bad_rep["passed"])
            and rev_sxs_ok["passed"]
            and rev_sxs_ok["sxs_verdict"] == "leaning_win"
            and (not rev_sxs_bad["passed"])
            and rev_sxs_bad["sxs_verdict"] == "loss",
            f"tie_bad={tie_bad_rep['errors']} sxs_ok={rev_sxs_ok['sxs_score']} sxs_bad={rev_sxs_bad['sxs_score']}",
        )

    return {
        "mode": "self_test",
        "passed": all_passed,
        "total_checks": len(checks),
        "checks": checks,
    }


def main() -> None:
    argv = [a for a in sys.argv[1:] if a != "self-test"]
    run_st = "self-test" in sys.argv[1:]

    parser = argparse.ArgumentParser(
        description="Sophie L. Wang & Supervisor-Skills Top-Down Outline, Evidence, Diff, Pre-Submission & Rebuttal Auditor"
    )
    parser.add_argument(
        "--init",
        nargs="?",
        const="prose_outline.json",
        default=None,
        type=str,
        help="Initialize prose_outline.json (optionally seeded via --from-storyboard <storyboard.json>)",
    )
    parser.add_argument(
        "--from-storyboard",
        type=str,
        default=None,
        help="Seed prose_outline.json from storyboard.json's logic_skeleton, figures, headline_metrics, and outcome_framing",
    )
    parser.add_argument(
        "--audit",
        type=str,
        default=None,
        help="Audit a prose_outline.json file for topic/transition sentence completeness, logic_skeleton spine, and optional storyboard alignment",
    )
    parser.add_argument(
        "--export-section-contract",
        type=str,
        default=None,
        help="Deterministically export prose_outline.json (+ optional --storyboard, --paper-data, --handoff) to a Mode 2B SECTION_CONTRACT.json",
    )
    parser.add_argument(
        "--handoff",
        type=str,
        default=None,
        help="Optional survey_handoff.json path for --export-section-contract",
    )
    parser.add_argument(
        "--language",
        type=str,
        default="en",
        choices=["en", "vi"],
        help="Contract language for --export-section-contract (default: en)",
    )
    parser.add_argument(
        "--check-cold-reader",
        type=str,
        default=None,
        help="Validate stateless Pass C1 cold_reader_report.json against --storyboard before Stage 6 polish",
    )
    parser.add_argument(
        "--extract-outline",
        type=str,
        help="Path to manuscript draft (.md or .tex) to extract topic & transition sentence skeleton",
    )
    parser.add_argument(
        "--format",
        type=str,
        default="json",
        choices=["json", "md"],
        help="Output format for --extract-outline (default: json)",
    )
    parser.add_argument(
        "--out",
        type=str,
        help="Optional output file path",
    )
    parser.add_argument(
        "--check-prepositions",
        type=str,
        help="Path to manuscript draft (.md or .tex) to scan for excessive prepositional chains",
    )
    parser.add_argument(
        "--max-chain",
        type=int,
        default=4,
        help="Preposition count threshold per sentence (default: 4)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return non-zero exit code on warnings/gaps in --check-prepositions or --detect-reference-gaps",
    )
    parser.add_argument(
        "--check-figure-sync",
        type=str,
        help="Path to manuscript draft (.md or .tex) to verify figure citation order, logic_skeleton, component_boxes, and running_example_anchor",
    )
    parser.add_argument(
        "--storyboard",
        type=str,
        help="Path to storyboard.json (used with --check-figure-sync, --check-pre-submission, or --check-rebuttal)",
    )
    parser.add_argument(
        "--check-evidence-hygiene",
        type=str,
        help="Path to manuscript draft (.md or .tex) to audit bracketed placeholders, leaked scaffolding, '--' cells, and [N] references",
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="draft",
        choices=["draft", "final"],
        help="Draft vs. final mode for --check-evidence-hygiene (default: draft)",
    )
    parser.add_argument(
        "--verify-polish-diff",
        nargs=2,
        metavar=("BEFORE_DRAFT", "AFTER_DRAFT"),
        help="Verify 100%% survival of citations and numbers between before and after drafts and print epistemic Modality Shift table",
    )
    parser.add_argument(
        "--gaps",
        type=str,
        default=None,
        help="Optional gaps.json path for --verify-polish-diff to verify newly added citations against resolved_cite_key",
    )
    parser.add_argument(
        "--check-pre-submission",
        type=str,
        help="Run Stage 7 72h pre-submission check on manuscript draft (.md or .tex)",
    )
    parser.add_argument(
        "--paradigm",
        type=str,
        default="stem",
        help="Research paradigm for --check-pre-submission (STEM, Theory, Social_Science, Finance_Economics, Humanities, Law, or lowercase)",
    )
    parser.add_argument(
        "--check-rebuttal",
        type=str,
        help="Path to rebuttal.md to verify R?.W?/R?.Q? blocks, manuscript pointers, [TO VERIFY] tags, and non-defensive phrasing",
    )
    parser.add_argument(
        "--manuscript",
        type=str,
        help="Path to manuscript draft (.tex or .md) required with --check-rebuttal",
    )
    parser.add_argument(
        "--check-posthoc-ranking",
        type=str,
        help="Path to posthoc_ranking.json to validate contiguous 1..N ranks, section routes (main_results|supporting|appendix|skip), and self-rubric discounting",
    )
    parser.add_argument(
        "--verify-evidence-map",
        type=str,
        help="Path to manuscript draft (.md or .tex) to verify @evidence[[target#locator]] tokens / .prov.json against paper_data.json",
    )
    parser.add_argument(
        "--paper-data",
        "--evidence-source",
        dest="paper_data",
        type=str,
        help="Path to paper_data.json required with --verify-evidence-map",
    )
    parser.add_argument(
        "--strict-tables",
        action="store_true",
        help="Parse Markdown pipe tables and LaTeX tabular blocks and verify mean / mean ± std cells against paper_data.json within rel_tol=0.015",
    )
    parser.add_argument(
        "--claims",
        type=str,
        default=None,
        help="Optional claims_grounding.json path for --verify-evidence-map",
    )
    parser.add_argument(
        "--prov",
        type=str,
        default=None,
        help="Optional companion .prov.json path for --verify-evidence-map",
    )
    parser.add_argument(
        "--detect-reference-gaps",
        type=str,
        help="Path to manuscript draft (.md or .tex) to detect uncited comparative/baseline/methodological statements and check bib_keys == provenance_keys",
    )
    parser.add_argument(
        "--enrich-references",
        type=str,
        default=None,
        help="Path to gaps.json to match against verified references_provenance.json entries and update .bib",
    )
    parser.add_argument(
        "--bib",
        type=str,
        default=None,
        help="Path to references.bib for --detect-reference-gaps or --enrich-references",
    )
    parser.add_argument(
        "--out-bib",
        type=str,
        default=None,
        help="Optional output .bib path for --enrich-references",
    )
    parser.add_argument(
        "--provenance",
        type=str,
        default=None,
        help="Path to references_provenance.json for --detect-reference-gaps or --enrich-references",
    )
    parser.add_argument(
        "--snapshot-audit",
        type=str,
        default=None,
        help="Paper directory to compute or verify (--verify) SHA-256 digests of .rsi/final_invocation.json, paper_data.json, storyboard.json, and aggregated/*.csv",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify existing paper_snapshot.json when used with --snapshot-audit",
    )
    parser.add_argument(
        "--check-review-scorecard",
        type=str,
        default=None,
        help="Validate 5 orthogonal reviewer personas and area_chair synthesis in review_scorecard.json",
    )
    parser.add_argument(
        "--verify-revision-gate",
        action="store_true",
        help="Compare --before-dir and --after-dir review scorecards, evidence-map pass status, and upstream snapshot hashes",
    )
    parser.add_argument(
        "--before-dir",
        type=str,
        default=None,
        help="Before-revision paper directory for --verify-revision-gate",
    )
    parser.add_argument(
        "--after-dir",
        type=str,
        default=None,
        help="After-revision paper directory for --verify-revision-gate",
    )
    parser.add_argument(
        "--sxs-report",
        type=str,
        default=None,
        help="Optional order-swapped blind SxS JSON report for --verify-revision-gate",
    )
    parser.add_argument(
        "--check-layout-audit",
        type=str,
        default=None,
        help="Validate per-figure/table PDF layout_audit.json schema and fail on unresolved layout defects",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in self-test suite",
    )
    args = parser.parse_args(argv)

    if run_st or args.self_test:
        report = run_self_test()
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    try:
        args.paradigm = _normalize_presub_paradigm(args.paradigm)
    except ValueError as exc:
        print(json.dumps({"passed": False, "errors": [str(exc)]}, indent=2, ensure_ascii=False))
        sys.exit(1)

    file_checks: list[tuple[str, str | None]] = [
        ("--from-storyboard", args.from_storyboard),
        ("--storyboard", args.storyboard),
        ("--audit", args.audit),
        ("--export-section-contract", args.export_section_contract),
        ("--handoff", args.handoff),
        ("--check-cold-reader", args.check_cold_reader),
        ("--extract-outline", args.extract_outline),
        ("--check-prepositions", args.check_prepositions),
        ("--check-figure-sync", args.check_figure_sync),
        ("--check-evidence-hygiene", args.check_evidence_hygiene),
        ("--gaps", args.gaps),
        ("--check-pre-submission", args.check_pre_submission),
        ("--check-rebuttal", args.check_rebuttal),
        ("--manuscript", args.manuscript),
        ("--check-posthoc-ranking", args.check_posthoc_ranking),
        ("--verify-evidence-map", args.verify_evidence_map),
        ("--paper-data", args.paper_data),
        ("--claims", args.claims),
        ("--prov", args.prov),
        ("--detect-reference-gaps", args.detect_reference_gaps),
        ("--enrich-references", args.enrich_references),
        ("--bib", args.bib),
        ("--provenance", args.provenance),
        ("--check-review-scorecard", args.check_review_scorecard),
    ]
    if args.verify_polish_diff:
        file_checks.append(("--verify-polish-diff[0]", args.verify_polish_diff[0]))
        file_checks.append(("--verify-polish-diff[1]", args.verify_polish_diff[1]))
    for flag_label, f_raw in file_checks:
        if f_raw and not Path(f_raw).is_file():
            print(
                json.dumps(
                    {"passed": False, "errors": [f"{flag_label} file not found: {f_raw}"]},
                    indent=2,
                    ensure_ascii=False,
                )
            )
            sys.exit(1)
    for dir_label, d_raw in (
        ("--snapshot-audit", args.snapshot_audit),
        ("--before-dir", args.before_dir),
        ("--after-dir", args.after_dir),
    ):
        if d_raw and not Path(d_raw).is_dir():
            print(
                json.dumps(
                    {"passed": False, "errors": [f"{dir_label} directory not found: {d_raw}"]},
                    indent=2,
                    ensure_ascii=False,
                )
            )
            sys.exit(1)

    if args.init or args.from_storyboard:
        sb_path_str = args.from_storyboard or args.storyboard
        if sb_path_str:
            sb_data = json.loads(Path(sb_path_str).read_text(encoding="utf-8"))
        else:
            sb_data = {}
        seeded = seed_outline_from_storyboard(sb_data)
        target_str = args.out or (args.init if args.init and args.init != "prose_outline.json" else None) or args.init
        if target_str:
            out_p = Path(target_str)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(seeded, indent=2, ensure_ascii=False), encoding="utf-8")
            seeded["initialized"] = str(out_p)
        if args.audit:
            report = audit_prose_outline(seeded, storyboard_data=sb_data if sb_data else None)
            report["initialized"] = seeded.get("initialized")
            print(json.dumps(report, indent=2, ensure_ascii=False))
            if not report["passed"]:
                sys.exit(1)
            return
        print(json.dumps(seeded, indent=2, ensure_ascii=False))
        return

    if args.audit:
        aud_p = Path(args.audit)
        if not aud_p.exists():
            print(
                json.dumps(
                    {
                        "mode": "audit_prose_outline",
                        "passed": False,
                        "errors": [f"Outline file not found: {args.audit}"],
                    },
                    indent=2,
                )
            )
            sys.exit(1)
        outline_data = json.loads(aud_p.read_text(encoding="utf-8"))
        sb_data = None
        if args.storyboard and Path(args.storyboard).exists():
            sb_data = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
        report = audit_prose_outline(outline_data, storyboard_data=sb_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.export_section_contract:
        outl_p = Path(args.export_section_contract)
        if not outl_p.exists():
            print(
                json.dumps(
                    {
                        "mode": "export_section_contract",
                        "passed": False,
                        "errors": [f"Outline file not found: {args.export_section_contract}"],
                    },
                    indent=2,
                )
            )
            sys.exit(1)
        outline_data = json.loads(outl_p.read_text(encoding="utf-8"))
        sb_data = json.loads(Path(args.storyboard).read_text(encoding="utf-8")) if args.storyboard and Path(args.storyboard).exists() else None
        pd_data = json.loads(Path(args.paper_data).read_text(encoding="utf-8")) if args.paper_data and Path(args.paper_data).exists() else None
        ho_data = json.loads(Path(args.handoff).read_text(encoding="utf-8")) if args.handoff and Path(args.handoff).exists() else None
        try:
            contract = export_section_contract(
                outline_data,
                storyboard_data=sb_data,
                paper_data=pd_data,
                handoff_data=ho_data,
                language=args.language,
            )
        except Exception as exc:
            print(json.dumps({"mode": "export_section_contract", "passed": False, "errors": [str(exc)]}, indent=2, ensure_ascii=False))
            sys.exit(1)
        out_json = json.dumps(contract, indent=2, ensure_ascii=False)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(out_json + "\n", encoding="utf-8")
        print(out_json)
        return

    if args.check_cold_reader:
        if not args.storyboard:
            parser.error("--check-cold-reader requires --storyboard <storyboard.json>")
        cr_p = Path(args.check_cold_reader)
        sb_p = Path(args.storyboard)
        cr_data = json.loads(cr_p.read_text(encoding="utf-8"))
        sb_data = json.loads(sb_p.read_text(encoding="utf-8"))
        report = check_cold_reader_report(cr_data, sb_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.snapshot_audit:
        snap_out = Path(args.out) if args.out else None
        report = snapshot_audit(Path(args.snapshot_audit), verify=args.verify, snapshot_path=snap_out)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.check_review_scorecard:
        sc_p = Path(args.check_review_scorecard)
        if not sc_p.exists():
            print(
                json.dumps(
                    {
                        "mode": "check_review_scorecard",
                        "passed": False,
                        "errors": [f"Scorecard file not found: {args.check_review_scorecard}"],
                    },
                    indent=2,
                )
            )
            sys.exit(1)
        sc_data = json.loads(sc_p.read_text(encoding="utf-8"))
        report = check_review_scorecard(sc_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.check_layout_audit:
        la_p = Path(args.check_layout_audit)
        if not la_p.exists():
            print(
                json.dumps(
                    {
                        "mode": "check_layout_audit",
                        "passed": False,
                        "errors": [f"Layout audit file not found: {args.check_layout_audit}"],
                    },
                    indent=2,
                )
            )
            sys.exit(1)
        la_data = json.loads(la_p.read_text(encoding="utf-8"))
        report = check_layout_audit(la_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.verify_revision_gate:
        if not args.before_dir or not args.after_dir:
            parser.error("--verify-revision-gate requires --before-dir <dir> and --after-dir <dir>")
        sxs_p = Path(args.sxs_report) if args.sxs_report else None
        report = verify_revision_gate(Path(args.before_dir), Path(args.after_dir), sxs_report_path=sxs_p)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.enrich_references:
        if not args.bib or not args.provenance:
            parser.error("--enrich-references requires --bib <refs.bib> and --provenance <references_provenance.json>")
        report = enrich_references(
            Path(args.enrich_references),
            Path(args.bib),
            Path(args.provenance),
            out_bib_path=Path(args.out_bib) if args.out_bib else None,
            out_gaps_path=Path(args.out) if args.out else None,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.check_posthoc_ranking:
        rank_path = Path(args.check_posthoc_ranking)
        rank_data = json.loads(rank_path.read_text(encoding="utf-8"))
        report = check_posthoc_ranking(rank_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.verify_evidence_map:
        if not args.paper_data:
            parser.error("--verify-evidence-map requires --paper-data / --evidence-source <paper_data.json>")
        draft_path = Path(args.verify_evidence_map)
        pd_path = Path(args.paper_data)
        draft_text = draft_path.read_text(encoding="utf-8")
        pd_data = json.loads(pd_path.read_text(encoding="utf-8"))
        c_path = Path(args.claims) if args.claims else None
        p_path = Path(args.prov) if args.prov else None
        report = verify_evidence_map(
            draft_text,
            pd_data,
            draft_path=draft_path,
            paper_data_path=pd_path,
            claims_path=c_path,
            prov_path=p_path,
            strict_tables=args.strict_tables,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.detect_reference_gaps:
        draft_path = Path(args.detect_reference_gaps)
        draft_text = draft_path.read_text(encoding="utf-8")
        b_path = Path(args.bib) if args.bib else None
        pr_path = Path(args.provenance) if args.provenance else None
        report = detect_reference_gaps(
            draft_text,
            bib_path=b_path,
            prov_path=pr_path,
            draft_path=draft_path,
        )
        out_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(out_json, encoding="utf-8")
        print(out_json)
        if not report["passed"] or (args.strict and report["summary"]["total_gaps"] > 0):
            sys.exit(1)
        return

    if args.extract_outline:
        draft_path = Path(args.extract_outline)
        text = draft_path.read_text(encoding="utf-8")
        outline = extract_topic_sentence_outline(text)
        fmt = args.format
        if args.out and args.out.lower().endswith(".md"):
            fmt = "md"
        output_str = (
            render_outline_markdown(outline)
            if fmt == "md"
            else json.dumps(outline, indent=2, ensure_ascii=False)
        )
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(output_str, encoding="utf-8")
            print(
                json.dumps(
                    {
                        "extracted_outline": str(out_path),
                        "section_count": outline["section_count"],
                        "total_paragraphs": outline["total_paragraphs"],
                    },
                    indent=2,
                )
            )
        else:
            print(output_str)
        return

    if args.check_prepositions:
        draft_path = Path(args.check_prepositions)
        text = draft_path.read_text(encoding="utf-8")
        report = check_prepositions(text, max_chain=args.max_chain)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if args.strict and not report["passed"]:
            sys.exit(1)
        return

    if args.check_figure_sync:
        if not args.storyboard:
            parser.error("--check-figure-sync requires --storyboard <storyboard.json>")
        draft_path = Path(args.check_figure_sync)
        sb_path = Path(args.storyboard)
        draft_text = draft_path.read_text(encoding="utf-8")
        sb_data = json.loads(sb_path.read_text(encoding="utf-8"))
        report = check_figure_sync(draft_text, sb_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.check_evidence_hygiene:
        draft_path = Path(args.check_evidence_hygiene)
        draft_text = draft_path.read_text(encoding="utf-8")
        report = check_evidence_hygiene(draft_text, mode=args.mode)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.verify_polish_diff:
        before_path = Path(args.verify_polish_diff[0])
        after_path = Path(args.verify_polish_diff[1])
        before_text = before_path.read_text(encoding="utf-8")
        after_text = after_path.read_text(encoding="utf-8")
        gaps_data = None
        if args.gaps:
            gaps_data = json.loads(Path(args.gaps).read_text(encoding="utf-8"))
        report = verify_polish_diff(before_text, after_text, gaps_data=gaps_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.check_pre_submission:
        draft_path = Path(args.check_pre_submission)
        draft_text = draft_path.read_text(encoding="utf-8")
        sb_data = None
        if args.storyboard:
            sb_data = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
        report = check_pre_submission(draft_text, storyboard_data=sb_data, paradigm=args.paradigm)
        out_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(out_json, encoding="utf-8")
        print(out_json)
        if not report["ready_to_submit"]:
            sys.exit(1)
        return

    if args.check_rebuttal:
        if not args.manuscript:
            parser.error("--check-rebuttal requires --manuscript <draft.tex|.md>")
        reb_text = Path(args.check_rebuttal).read_text(encoding="utf-8")
        ms_text = Path(args.manuscript).read_text(encoding="utf-8")
        sb_data = None
        if args.storyboard:
            sb_data = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
        report = check_rebuttal(reb_text, ms_text, storyboard_data=sb_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    parser.print_help()


if __name__ == "__main__":
    main()

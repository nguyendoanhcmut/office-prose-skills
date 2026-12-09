#!/usr/bin/env python3
"""Deterministic bilingual (VN + EN) prose verification lever for E0 gating.

Subcommands:
  lint               Scan prose for Tier-A slop, Tier-B RLVR compression tells,
                     Tier-C flat-certainty unearned claims (Entries 43-47),
                     Tier-D structural tic reuse, and (--academic) Stage 6 rules.
  diff               Verify 100% bilingual claim/anchor preservation between
                     <before> and <after> across all 9 anchor classes plus silent
                     T3->T1 modality-escalation guards.
  telemetry          Emit psycholinguistic and sentence-rhythm metrics (CV_len,
                     lag-1 burstiness, distant-verb rate, 3+ noun stacks,
                     VN nominal chains, reduced ORCs, clause head-noun repeats).
  slots              Extract structural cold-reader slots (headings, opening/closing
                     claims, paragraph topic/landing sentences, one-liner islands).
  validate-contract  Validate SECTION_CONTRACT.json schema and seam invariants
                     before dispatching parallel Mode 2B section writers.
  sync               Verify SECTION_CONTRACT.json invariants across K drafted
                     section files (single-owner glossary lock, pronoun lock,
                     required anchors, must_not_restate, bridges, 4-gram Jaccard,
                     and shared-quantity consistency).
"""
from __future__ import annotations

import argparse
import collections
import difflib
import html
import json
import math
import pathlib
import re
import statistics
import sys
from typing import Any

# ---------------------------------------------------------------------------
# 1. Quoted / Code / Math / LaTeX / Table Span Masking (--skip-quoted)
# ---------------------------------------------------------------------------

FENCED_CODE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`+[^`\n]+`+")
LATEX_BLOCK_RE = re.compile(
    r"\\begin\{(?:verbatim|lstlisting|minted|equation\*?|align\*?|gather\*?|multline\*?|tikzpicture)\}"
    r"[\s\S]*?"
    r"\\end\{(?:verbatim|lstlisting|minted|equation\*?|align\*?|gather\*?|multline\*?|tikzpicture)\}"
    r"|\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]",
    re.MULTILINE,
)
LATEX_INLINE_MATH_RE = re.compile(r"(?<!\\)(?<!\w)\$(?!\s)(?:[^$\n]*?[^\s$\\]|[^\s$\\])\$(?!\d)")
LATEX_COMMENT_RE = re.compile(r"(?<!\\)%[^\n]*")
LATEX_CITE_RE = re.compile(r"\\[a-zA-Z]*cite[a-zA-Z]*\s*(?:\[[^\]]*\])*\s*\{[^}]*\}")
LATEX_DISCARD_CMD_RE = re.compile(
    r"\\(?:label|ref|eqref|autoref|pageref|usepackage|documentclass|bibliographystyle|"
    r"bibliography|input|include|includegraphics|vspace|hspace)\*?\s*(?:\[[^\]]*\])*\s*\{[^}]*\}"
)
LATEX_SECTION_CMD_RE = re.compile(
    r"\\(?:part|chapter|section|subsection|subsubsection|paragraph)\*?\s*(?:\[[^\]]*\])*\s*\{([^}]*)\}"
)
LATEX_ENV_TAG_RE = re.compile(r"\\(?:begin|end)\s*\{[^}]*\}(?:\[[^\]]*\])*")
LATEX_PAR_CMD_RE = re.compile(r"\\(?:par|item)\b")
LATEX_GENERIC_CMD_RE = re.compile(r"\\[a-zA-Z@]+\*?(?:\[[^\]]*\])?")

URL_RE = re.compile(r"(?:https?|file)://\S+")
BLOCKQUOTE_RE = re.compile(r"^[ \t]*>[^\n]*", re.MULTILINE)
DOUBLE_QUOTE_RE = re.compile(r'(?:"[^"\n]{8,}"|“[^”\n]{4,}”)')
ITALIC_SPECIMEN_RE = re.compile(r'(?:\*"[^*\n]+"\*|_"[^_\n]+"_|\*\'[^*\n]+\'\*)')
MD_TABLE_ROW_RE = re.compile(r"^[ \t]*\|[^\n]*\|[ \t]*$", re.MULTILINE)
YAML_FRONTMATTER_RE = re.compile(r"\A---\r?\n[\s\S]*?\r?\n---\r?\n")
VN_DIACRITIC_RE = re.compile(
    r"[àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]",
    re.IGNORECASE,
)
VN_NON_PRONOUN_COMPOUND_RE = re.compile(
    r"\b(?:ẩn|thu|vươn|chuyển|giấu|gồng|căng|tự|một|riêng)\s+mình\b"
    r"|\bngười\s+viết\s+(?:ra|mã|code|công\s+cụ|kịch\s+bản|phần\s+mềm|bài\s+kiểm\s+thử)\b"
    r"|\b(?:tình|nhóm|đồng|kết)\s+bạn\b"
    r"|\b(?:vôi|nung|thép)\s+tôi\b"
    r"|\btôi\s+luyện\b"
    r"|\bI\s*/\s*O\b"
    r"|\bI\s*[-–]\s*V\b"
    r"|\b(?:Phase|Stage|Part|Tier|Section|Type|Class|Mode|Case|Pass|Giai\s+đoạn|Phần|Loại)\s+I\b",
    re.IGNORECASE | re.UNICODE,
)
VN_DEFAULT_PLURAL_PRONOUNS = ("chúng tôi", "chúng mình", "chúng ta", "các bạn")


def mask_vn_non_pronoun_compounds(text: str) -> str:
    """Blank reflexive/compound Vietnamese idioms ('ẩn mình', 'người viết ra nó') before banned-pronoun scans."""
    return VN_NON_PRONOUN_COMPOUND_RE.sub(_mask_preserve_newlines, text)


def mask_allowed_pronoun_compounds(
    text: str,
    banned_pronouns: list[str] | None = None,
    locked_pronouns: list[str] | None = None,
) -> str:
    """Blank non-banned multi-word Vietnamese pronouns (e.g. 'chúng tôi' when only singular 'tôi' is banned)."""
    out = mask_vn_non_pronoun_compounds(text)
    banned_norm = {" ".join(str(bp).lower().split()) for bp in (banned_pronouns or []) if str(bp).strip()}
    allowed: set[str] = set()
    for lp in (locked_pronouns or []):
        if lp and str(lp).strip():
            norm = " ".join(str(lp).lower().split())
            if " " in norm and norm not in banned_norm:
                allowed.add(norm)
    for compound in VN_DEFAULT_PLURAL_PRONOUNS:
        if compound not in banned_norm:
            allowed.add(compound)
    for phrase in sorted(allowed, key=len, reverse=True):
        out = _compile_word_phrase(phrase).sub(_mask_preserve_newlines, out)
    return out


def _mask_preserve_newlines(match: re.Match[str]) -> str:
    raw = match.group(0)
    return "".join("\n" if ch == "\n" else " " for ch in raw)


LATEX_SOURCE_RE = re.compile(
    r"\\(?:documentclass\b|coursechapter\b|slidefig\b|section\*?\s*(?:\[|\{)|subsection\*?\s*(?:\[|\{)|begin\s*\{)"
)
LATEX_LINT_ENV_BLOCK_RE = re.compile(
    r"\\begin\{(?:tabular|tabularx|longtable|array|tikzpicture|equation\*?|align\*?|gather\*?|multline\*?|verbatim|lstlisting|minted)\}"
    r"[\s\S]*?"
    r"\\end\{(?:tabular|tabularx|longtable|array|tikzpicture|equation\*?|align\*?|gather\*?|multline\*?|verbatim|lstlisting|minted)\}",
    re.MULTILINE,
)
LATEX_STANDALONE_MACRO_RE = re.compile(
    r"\\(?:newpage|clearpage|cleardoublepage|noindent|centering|smallskip|medskip|bigskip|hfill|vfill|hline|toprule|midrule|bottomrule)\b"
)


def _is_latex_source(raw_text: str) -> bool:
    return bool(LATEX_SOURCE_RE.search(raw_text))


def _blank_span(buf: list[str], start: int, end: int) -> None:
    """Replace [start, end) with spaces while keeping newlines so offsets/line numbers never shift."""
    for i in range(start, end):
        if buf[i] != "\n":
            buf[i] = " "


def _blank_braced_cmd(text: str, prefix_pattern: str, num_braced_args: int = 1) -> str:
    """Blank brace-balanced TeX commands matching prefix_pattern + N `{...}` args, preserving offsets."""
    buf = list(text)
    for m in re.finditer(prefix_pattern, text):
        pos = m.end()
        ok = True
        for _ in range(num_braced_args):
            while pos < len(text) and text[pos].isspace():
                pos += 1
            if pos >= len(text) or text[pos] != "{":
                ok = False
                break
            depth = 1
            pos += 1
            while pos < len(text) and depth > 0:
                if text[pos] == "\\" and pos + 1 < len(text):
                    pos += 2
                    continue
                if text[pos] == "{":
                    depth += 1
                elif text[pos] == "}":
                    depth -= 1
                pos += 1
            if depth != 0:
                ok = False
                break
        if ok:
            _blank_span(buf, m.start(), pos)
    return "".join(buf)


def mask_latex_non_prose(text: str) -> str:
    """Mask LaTeX comments, tables/math/figures, headers, and cross-refs while keeping box/body prose & exact offsets."""
    out = LATEX_COMMENT_RE.sub(_mask_preserve_newlines, text)
    out = LATEX_LINT_ENV_BLOCK_RE.sub(_mask_preserve_newlines, out)
    out = LATEX_CITE_RE.sub(_mask_preserve_newlines, out)
    out = _blank_braced_cmd(out, r"\\slidefig\*?\s*(?:\[[^\]]*\])?", 3)
    out = _blank_braced_cmd(out, r"\\coursechapter\*?\s*", 3)
    out = _blank_braced_cmd(out, r"\\caption\*?\s*(?:\[[^\]]*\])?", 1)
    out = _blank_braced_cmd(out, r"\\(?:part|chapter|section|subsection|subsubsection|paragraph)\*?\s*(?:\[[^\]]*\])?", 1)
    out = _blank_braced_cmd(
        out,
        r"\\(?:label|ref|eqref|autoref|pageref|cref|Cref|texttt|usepackage|documentclass|bibliographystyle|bibliography|input|include|includegraphics|vspace|hspace|Needspace|needspace)\*?\s*(?:\[[^\]]*\])?",
        1,
    )
    out = LATEX_ENV_TAG_RE.sub(_mask_preserve_newlines, out)
    out = LATEX_STANDALONE_MACRO_RE.sub(_mask_preserve_newlines, out)
    return out


def strip_latex_for_academic(text: str) -> str:
    """Normalize LaTeX structure while preserving citations and paragraph breaks."""
    cleaned = LATEX_COMMENT_RE.sub(_mask_preserve_newlines, text)
    cleaned = LATEX_BLOCK_RE.sub(_mask_preserve_newlines, cleaned)
    cleaned = LATEX_CITE_RE.sub(" [1] ", cleaned)
    cleaned = LATEX_DISCARD_CMD_RE.sub(" ", cleaned)
    cleaned = LATEX_SECTION_CMD_RE.sub(r"\n\n# \1\n\n", cleaned)
    cleaned = LATEX_ENV_TAG_RE.sub("\n\n", cleaned)
    cleaned = LATEX_PAR_CMD_RE.sub("\n\n", cleaned)
    cleaned = LATEX_GENERIC_CMD_RE.sub("", cleaned)
    return cleaned.replace("{", "").replace("}", "")


def mask_non_prose(text: str, skip_quoted: bool = True, skip_tables: bool = True) -> str:
    """Blank code, math, URLs, and (if skip_quoted) blockquotes/specimens while keeping line offsets."""
    text = text.lstrip("\ufeff")
    masked = YAML_FRONTMATTER_RE.sub(_mask_preserve_newlines, text)
    masked = FENCED_CODE_RE.sub(_mask_preserve_newlines, masked)
    masked = LATEX_BLOCK_RE.sub(_mask_preserve_newlines, masked)
    masked = INLINE_CODE_RE.sub(_mask_preserve_newlines, masked)
    masked = LATEX_INLINE_MATH_RE.sub(_mask_preserve_newlines, masked)
    masked = URL_RE.sub(_mask_preserve_newlines, masked)
    if skip_tables:
        masked = MD_TABLE_ROW_RE.sub(_mask_preserve_newlines, masked)
    if skip_quoted:
        masked = BLOCKQUOTE_RE.sub(_mask_preserve_newlines, masked)
        masked = ITALIC_SPECIMEN_RE.sub(_mask_preserve_newlines, masked)
        masked = DOUBLE_QUOTE_RE.sub(_mask_preserve_newlines, masked)
    return masked


def line_of_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def effective_word_count(text: str, lang_hint: str | None = None) -> int:
    raw_words = len(re.findall(r"\w+", text, flags=re.UNICODE))
    is_vn = (lang_hint == "vi") or (lang_hint is None and len(VN_DIACRITIC_RE.findall(text)) >= 5)
    return int(round(raw_words * 0.72)) if is_vn else raw_words


# ---------------------------------------------------------------------------
# 2. Tier-A Slop, Tier-B RLVR, Tier-C Flat-Certainty, Tier-D Reuse, Tier-E Academic
# ---------------------------------------------------------------------------

EN_TIER_A_BANNED = [
    "delve", "delves", "delving", "tapestry", "testament to", "pivotal moment",
    "crucial role", "vital role", "key role", "underscores", "underscoring",
    "showcasing", "breathtaking", "groundbreaking", "relentless commitment",
    "let's dive in", "here's what you need to know", "let that sink in",
    "that is the real win", "at its core", "in today's fast-paced",
    "it is important to note", "it is worth noting", "i hope this helps",
    "great question", "you're absolutely right", "as of my last update",
]

VN_TIER_A_BANNED = [
    "bức tranh toàn cảnh", "đóng vai trò là", "không chỉ đơn thuần",
    "bài học đắt giá", "kim chỉ nam", "bàn đạp", "nhằm mục đích",
    "được thực hiện bằng cách", "trong bối cảnh hiện nay", "tối ưu hóa tối đa",
    "tự hào có", "về bản chất", "xét cho cùng", "hãy cùng tìm hiểu",
    "trước khi đi sâu vào", "hy vọng bài viết này giúp ích", "nhiều người lầm tưởng",
    "cơ chế này giúp bạn dự đoán", "điều thú vị là",
]

VN_INTENSIFIERS_NEAR_NUM = [
    "rõ rệt", "rõ nét", "đáng kể", "vượt trội", "mạnh mẽ", "triệt để",
    "ấn tượng", "cực kỳ", "vô cùng", "hết sức", "đột phá", "tăng vọt", "vọt lên",
]

EN_INTENSIFIERS_NEAR_NUM = [
    "significantly", "markedly", "substantially", "drastically", "dramatically", "skyrocketed",
]

STAT_WITNESS_RE = re.compile(
    r"\b(?:statistically|p\s*[<>=]\s*0?\.\d+|p-value|confidence\s+interval|CI|ANOVA|"
    r"Wilcoxon|Mann-Whitney|Kruskal|t-test|chi-square|Bonferroni|FDR|q\s*[<>=])\b",
    re.IGNORECASE,
)

COHESION_OPENERS_RE = re.compile(
    r"^\s*(?:However|Moreover|Furthermore|Additionally|Meanwhile|Consequently|Therefore|Thus|Hence|"
    r"Nonetheless|Nevertheless|In contrast|On the other hand|Next|Finally|In addition|"
    r"Tuy nhiên|Hơn nữa|Ngoài ra|Bên cạnh đó|Do đó|Vì vậy|Ngược lại|Mặt khác|Đồng thời|Tiếp theo|Cuối cùng)\b[:,]?",
    re.IGNORECASE | re.UNICODE,
)

NOT_X_BUT_Y_RE = re.compile(
    r"\b(?:not\s+(?:just|merely|only)\s+[^.!?\n]{2,60}?,\s*but\s+(?:also\s+)?"
    r"|không\s+chỉ\s+[^.!?\n]{2,60}?,\s*mà\s+còn)\b",
    re.IGNORECASE | re.UNICODE,
)

ECHOED_BOLD_LABEL_RE = re.compile(
    r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+\*\*([^*\n:]{3,50}?):?\*\*:?[ \t]+\1\b",
    re.IGNORECASE | re.MULTILINE | re.UNICODE,
)

MID_SENTENCE_COLON_CRUTCH_RE = re.compile(
    r"\b(?:if\s+you(?:'re|\s+are)\s+[^:\n]{3,40}|the\s+(?:fix|answer|trick|problem|catch)\s+is\s+simple):\s+[a-z]",
    re.IGNORECASE,
)

RLVR_PERSONIFICATION_DENOMINAL = [
    "swallows that", "swallowed the error", "swallows the error", "swallows voltage",
    "asymmetry bites", "bites us", "bleeds into", "bleed into", "chokes on",
    "starves the", "suffocates",
    "calendar it", "calendared", "footnote it", "footnoted", "redline it",
    "sunset it", "whiteboard it", "timebox it", "band-aid it",
    "nuốt lỗi", "nuốt mất ngoại lệ", "cắn vào hiệu năng", "cắn vào", "chảy máu sang",
    "lịch trình hóa", "chú thích hóa",
]

ACADEMIC_OVERCLAIM_PHRASES = [
    "unprecedented", "revolutionary paradigm", "transformative framework",
    "proves that", "conclusively demonstrates", "pave the way for",
    "paves the way for", "profound challenges",
]

ACADEMIC_IRREPRODUCIBLE_METHODS_PHRASES = [
    "under standard conditions", "using routine methods",
    "data were analysed statistically", "data were analyzed statistically",
    "appropriate controls were used", "experiments were repeated several times",
    "repeated across multiple trials",
]

ACADEMIC_STRAWMAN_PHRASES = [
    "no one has ever studied", "completely unknown",
    "ignored by all previous work", "previous methods all fail",
    "previous methods fail", "existing approaches cannot handle",
    "prior work ignored",
]

SOTA_CLAIM_RE = re.compile(
    r"(?<!\w)(?:achieves?\s+sota|achieving\s+sota|achieved\s+sota|state-of-the-art|state\s+of\s+the\s+art)(?!\w)",
    re.IGNORECASE,
)

NEARBY_CITATION_RE = re.compile(
    r"(?:\\[a-zA-Z]*cite[a-zA-Z]*\s*(?:\[[^\]]*\])*\s*\{[^}]+\}"
    r"|\[(?:\d+(?:\s*[,–-]\s*\d+)*|@[^\]]+|[A-Za-z]+\d{2,4}[a-z]?)\]"
    r"|\([A-Za-z][^()\n]{0,80}?(?:19|20)\d{2}[a-z]?\)"
    r"|\barXiv:\d{4}\.\d{4,5}"
    r"|\bet\s+al\.)",
    re.IGNORECASE,
)

CONSECUTIVE_ACADEMIC_OPENING_RE = re.compile(r"^\s*(this\s+(?:suggests|indicates))\b", re.IGNORECASE)

# Tier-C: Flat-certainty Entries 43-47 with Earned-Exception Context Predicates
FLAT_CERTAINTY_RULES: list[dict[str, Any]] = [
    {
        "entry": 43,
        "name": "flat_certainty_adverb",
        "tokens": [
            "plainly", "quietly", "provably", "structurally", "silently",
            "hiển nhiên", "mặc nhiên", "một cách âm thầm", "về mặt cấu trúc",
        ],
        "earned_re": re.compile(
            r"(?:`[^`]+`|\b\d+(?:\.\d+)?%?\b|\bwhereas\b|\binstead\s+of\b|\bthay\s+vì\b|\bline\s+\d+|\bexit\s+\d+)",
            re.IGNORECASE | re.UNICODE,
        ),
        "hint": "Remove flat-certainty adverb or show the concrete mechanism/contrast in the same sentence.",
    },
    {
        "entry": 44,
        "name": "juridical_metaphor",
        "tokens": [
            "refusal", "ruling", "verdict", "carve-out",
            "has standing", "lacks standing", "lack standing", "no standing",
            "phán quyết", "khước từ", "đặc cách",
        ],
        "earned_re": re.compile(
            r"\b(?:court|judge|statute|law|legal|appeal|constitutional|plaintiff|defendant|tòa\s+án|pháp\s+lý|luật|safety[\s-]+refusal|review\s+committee|hội\s+đồng)\b",
            re.IGNORECASE | re.UNICODE,
        ),
        "hint": "Replace juridical metaphor with ordinary runtime behavior (rejects, returns error, exception case).",
    },
    {
        "entry": 45,
        "name": "unbacked_verification_compound",
        "tokens": [
            "byte-identical", "mutation-checked", "live-verified", "re-derived",
            "khớp từng byte", "đã kiểm chứng thực nghiệm",
        ],
        "earned_re": re.compile(
            r"(?:`[^`]+`|\bsha-?256\b|\bdiff\b|\bcmp\b|\bpytest\b|\bexit\s+0\b|\b\d+/\d+\b|\b0\s+errors?\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        "hint": "Cite the exact command, SHA-256 digest, or test count next to verification compounds.",
    },
    {
        "entry": 46,
        "name": "privative_coinage",
        "tokens": [
            "ungated", "unguarded", "unwired", "vacuous", "inert",
            "vô hiệu rỗng", "bỏ ngỏ không rào",
        ],
        "earned_re": re.compile(
            r"(?:`[^`]+`|\b[a-zA-Z0-9_]+\.(?:py|ts|js|rs|go|md)\b|\bempty\s+set\b|\bline\s+\d+"
            r"|\b(?:argon|helium|nitrogen|gas|atmosphere|chemical|solvent|electrode"
            r"|mass\s+transfer|packing|media|solid|sludge|biomass|nbVSS|iTSS|grit|sand)\b"
            r"|vật\s+liệu\s+trơ|cặn\s+trơ|\\emptyset|∅)",
            re.IGNORECASE | re.UNICODE,
        ),
        "hint": "Name the concrete missing check and symbol/file location instead of a privative adjective.",
    },
    {
        "entry": 47,
        "name": "unbounded_exhaustive_negation",
        "tokens": [
            "nowhere in", "nothing in the codebase", "nobody calls",
            "không nơi nào", "không ở đâu trong hệ thống",
        ],
        "earned_re": re.compile(
            r"(?:`[^`]+`|\bacross\s+the\s+\d+|\bin\s+(?:[a-zA-Z0-9_.-]+/[a-zA-Z0-9_/.-]*|[a-zA-Z0-9_-]+\.[a-zA-Z0-9]{1,5})\b|\bgrep\b|\brg\b|\btrong\s+\d+\s+tệp\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        "hint": "Name the bounded file set or search command checked instead of asserting an unbounded negation.",
    },
]


def _compile_word_phrase(phrase: str) -> re.Pattern[str]:
    parts = [re.escape(tok) for tok in phrase.split()]
    return re.compile(r"(?<!\w)" + r"\s+".join(parts) + r"(?!\w)", re.IGNORECASE | re.UNICODE)


def _sentence_window(raw_text: str, start: int, end: int, pad: int = 160) -> str:
    lo = max(0, start - pad)
    hi = min(len(raw_text), end + pad)
    return raw_text[lo:hi]


def split_sentences(masked_text: str) -> list[str]:
    sents: list[str] = []
    for block in re.split(r"\n\s*\n+", masked_text):
        lines = []
        for ln in block.splitlines():
            s = ln.strip()
            if not s or s.startswith("#") or s.startswith("|"):
                continue
            s = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", s)
            if s:
                lines.append(s)
        if not lines:
            continue
        joined = " ".join(lines)
        for part in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ỹ0-9\"'(])", joined):
            p = part.strip()
            if len(p.split()) >= 2:
                sents.append(p)
    return sents


def compute_reuse_counts(raw_text: str, masked_text: str, is_latex: bool = False) -> dict[str, Any]:
    words = max(1, len(re.findall(r"\w+", masked_text, flags=re.UNICODE)))
    scale = max(1.0, words / 500.0)
    cap = max(2, math.ceil(1.5 * scale))

    paras = [
        p.strip()
        for p in re.split(r"\n\s*\n+", masked_text)
        if p.strip() and not p.strip().startswith("#") and not p.strip().startswith("|")
    ]
    one_sent_paras = 0
    concessive_openers = 0
    this_openers = 0
    iso_q_triads = 0
    for p in paras:
        non_list = [ln for ln in p.splitlines() if not re.match(r"^\s*(?:[-*+]|\d+[.)]|\\item\b)\s*", ln)]
        if not non_list:
            continue
        body = " ".join(x.strip() for x in non_list)
        if body.endswith(":") or re.match(r"^(?:where|with|\*\*[^*\n]+:\*\*|\\textbf\{[^}]*\})\b", body, re.I):
            continue
        if is_latex and re.fullmatch(r"(?:\\[a-zA-Z@]+(?:\[[^\]]*\])?(?:\{[^}]*\})?|[\s.,;:()~])+", body):
            continue
        psents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]
        if len(psents) == 1 and 3 <= len(body.split()) <= 18 and not body.startswith("---"):
            one_sent_paras += 1
        if re.match(r"^(?:although|while|even though|mặc dù|dù cho)\b", body, re.I | re.U):
            concessive_openers += 1
        if re.match(r"^(?:this\s+(?:means|shows|suggests|indicates|highlights)|điều\s+này\s+cho\s+thấy)\b", body, re.I | re.U):
            this_openers += 1
        q_run = 0
        for s_item in psents:
            if s_item.endswith("?"):
                q_run += 1
            else:
                if q_run >= 3:
                    iso_q_triads += 1
                q_run = 0
        if q_run >= 3:
            iso_q_triads += 1

    aside_source = masked_text if is_latex else raw_text
    raw_prose_lines = "\n".join(
        ln
        for ln in INLINE_CODE_RE.sub("__CODE__", FENCED_CODE_RE.sub("", YAML_FRONTMATTER_RE.sub("", aside_source))).splitlines()
        if not ln.lstrip().startswith(("|", ">", "#"))
    )
    prose_asides = [
        m.group(1)
        for m in re.finditer(r"(?<!\])\(([^()\n]{12,140})\)", raw_prose_lines)
        if "__CODE__" not in m.group(1)
        and "http://" not in m.group(1)
        and "https://" not in m.group(1)
        and "file:///" not in m.group(1)
        and not re.search(r"\b(?:19|20)\d{2}[a-z]?\b|\b(?:eq|fig|sec|table|line|p\s*[<>=]|sha256|exit)\b", m.group(1), re.I)
        and not (
            is_latex
            and re.search(r"\\textit\{|\b(?:Slide|Hình|Bảng|Chương|Mục|Phương\s+trình|Phụ\s+lục)\b", m.group(1), re.I | re.U)
        )
        and len(re.findall(r"[a-zà-ỹ]{3,}", m.group(1), re.I | re.U)) >= 4
    ]
    shapes = {
        "one_sentence_para": one_sent_paras,
        "parenthetical_aside": len(prose_asides),
        "concessive_para_opener": concessive_openers,
        "demonstrative_para_opener": this_openers,
        "isomorphic_question_triad": iso_q_triads,
    }
    caps = {
        "one_sentence_para": cap,
        "parenthetical_aside": cap,
        "concessive_para_opener": cap,
        "demonstrative_para_opener": max(3, math.ceil(2.0 * scale)),
        "isomorphic_question_triad": 0,
    }
    flagged = {k: {"count": v, "cap": caps[k]} for k, v in shapes.items() if v > caps[k]}
    return {"words": words, "cap_per_shape": cap, "shape_caps": caps, "shapes": shapes, "reuse_violations": flagged}


def _run_academic_checks(raw_text: str, skip_quoted: bool) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    source = raw_text
    if "\\section" in source or "\\begin{" in source or "\\cite" in source:
        source = strip_latex_for_academic(source)
    masked = mask_non_prose(source, skip_quoted=skip_quoted)

    for phrase in ACADEMIC_OVERCLAIM_PHRASES:
        for m in _compile_word_phrase(phrase).finditer(masked):
            issues.append({
                "tier": "E",
                "rule": "academic_overclaim_puffery",
                "line": line_of_offset(masked, m.start()),
                "match": m.group(0),
            })
    for phrase in ACADEMIC_IRREPRODUCIBLE_METHODS_PHRASES:
        for m in _compile_word_phrase(phrase).finditer(masked):
            issues.append({
                "tier": "E",
                "rule": "academic_irreproducible_methods",
                "line": line_of_offset(masked, m.start()),
                "match": m.group(0),
            })
    for phrase in ACADEMIC_STRAWMAN_PHRASES:
        for m in _compile_word_phrase(phrase).finditer(masked):
            issues.append({
                "tier": "E",
                "rule": "academic_strawman_dismissal",
                "line": line_of_offset(masked, m.start()),
                "match": m.group(0),
            })

    # Unqualified SOTA without nearby citation (checked on citation-preserving source)
    cite_preserving = FENCED_CODE_RE.sub(_mask_preserve_newlines, source)
    cite_preserving = MD_TABLE_ROW_RE.sub(_mask_preserve_newlines, cite_preserving)
    if skip_quoted:
        cite_preserving = BLOCKQUOTE_RE.sub(_mask_preserve_newlines, cite_preserving)
        cite_preserving = DOUBLE_QUOTE_RE.sub(_mask_preserve_newlines, cite_preserving)
        cite_preserving = ITALIC_SPECIMEN_RE.sub(_mask_preserve_newlines, cite_preserving)
    for m in SOTA_CLAIM_RE.finditer(cite_preserving):
        win = _sentence_window(cite_preserving, m.start(), m.end(), pad=160)
        if not NEARBY_CITATION_RE.search(win):
            issues.append({
                "tier": "E",
                "rule": "academic_unqualified_sota",
                "line": line_of_offset(cite_preserving, m.start()),
                "match": m.group(0),
            })

    # Consecutive paragraph openings with "This suggests / This indicates"
    prev_opening: str | None = None
    for block in re.split(r"\n\s*\n+", masked):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip() and not ln.strip().startswith(("#", "|"))]
        if not lines:
            continue
        para = " ".join(lines)
        m_open = CONSECUTIVE_ACADEMIC_OPENING_RE.match(para)
        if m_open:
            curr = " ".join(m_open.group(1).split())
            if prev_opening is not None:
                issues.append({
                    "tier": "E",
                    "rule": "academic_consecutive_demonstrative_opening",
                    "line": 1,
                    "match": f"'{prev_opening}' -> '{curr}'",
                })
            prev_opening = curr
        else:
            prev_opening = None
    return issues


def run_lint(
    raw_text: str,
    allow_em_dash: bool = False,
    max_em_dash: int = 0,
    skip_quoted: bool = True,
    check_reuse: bool = True,
    academic: bool = False,
    banned_pronouns: list[str] | None = None,
) -> dict[str, Any]:
    is_latex = _is_latex_source(raw_text)
    lint_source = mask_latex_non_prose(raw_text) if is_latex else raw_text
    masked = mask_non_prose(lint_source, skip_quoted=skip_quoted)
    issues: list[dict[str, Any]] = []

    if banned_pronouns:
        pron_scan = mask_allowed_pronoun_compounds(masked, banned_pronouns=banned_pronouns)
        for bp in banned_pronouns:
            if not bp.strip():
                continue
            for m in _compile_word_phrase(bp.strip()).finditer(pron_scan):
                issues.append({
                    "tier": "A",
                    "rule": "banned_pronoun_drift",
                    "line": line_of_offset(pron_scan, m.start()),
                    "match": m.group(0),
                })

    if not allow_em_dash:
        dash_pattern = r"—|(?<!-)---(?!-)" if is_latex else r"—|(?<=\s)--(?=\s)"
        dash_matches = list(re.finditer(dash_pattern, masked))
        if len(dash_matches) > max(0, max_em_dash):
            for m in dash_matches:
                issues.append({
                    "tier": "A",
                    "rule": "em_dash_connector",
                    "line": line_of_offset(masked, m.start()),
                    "match": m.group(0),
                })

    for phrase in EN_TIER_A_BANNED + VN_TIER_A_BANNED:
        for m in _compile_word_phrase(phrase).finditer(masked):
            issues.append({
                "tier": "A",
                "rule": "banned_slop_phrase",
                "line": line_of_offset(masked, m.start()),
                "match": m.group(0),
            })

    for m in NOT_X_BUT_Y_RE.finditer(masked):
        issues.append({
            "tier": "A",
            "rule": "not_x_but_y_staging",
            "line": line_of_offset(masked, m.start()),
            "match": m.group(0).strip(),
        })

    for m in ECHOED_BOLD_LABEL_RE.finditer(masked):
        issues.append({
            "tier": "A",
            "rule": "echoed_bold_label",
            "line": line_of_offset(masked, m.start()),
            "match": m.group(1),
        })

    for m in MID_SENTENCE_COLON_CRUTCH_RE.finditer(masked):
        issues.append({
            "tier": "A",
            "rule": "mid_sentence_colon_crutch",
            "line": line_of_offset(masked, m.start()),
            "match": m.group(0),
        })

    clean_raw_bom = raw_text.lstrip("\ufeff")
    for phrase in VN_INTENSIFIERS_NEAR_NUM + EN_INTENSIFIERS_NEAR_NUM:
        for m in _compile_word_phrase(phrase).finditer(masked):
            s_lo = max(masked.rfind(".", 0, m.start()), masked.rfind("\n", 0, m.start()), 0)
            s_hi_candidates = [pos for pos in (masked.find(".", m.end()), masked.find("\n", m.end())) if pos != -1]
            s_hi = min(s_hi_candidates) if s_hi_candidates else len(masked)
            win = masked[max(s_lo, m.start() - 45): min(s_hi, m.end() + 45)]
            if re.search(r"\b\d+(?:[.,]\d+)?%?\b", win):
                if phrase.lower() == "significantly":
                    stat_win = _sentence_window(clean_raw_bom, m.start(), m.end(), pad=100)
                    if STAT_WITNESS_RE.search(stat_win):
                        continue
                if phrase.lower() == "đột phá":
                    dp_win = clean_raw_bom[max(0, m.start() - 20): min(len(clean_raw_bom), m.end() + 30)]
                    if re.search(r"đột\s+phá\s+độ\s+đục|vùng\s+đột\s+phá", dp_win, re.IGNORECASE | re.UNICODE):
                        continue
                issues.append({
                    "tier": "A",
                    "rule": "intensifier_beside_number",
                    "line": line_of_offset(masked, m.start()),
                    "match": m.group(0),
                })

    for phrase in RLVR_PERSONIFICATION_DENOMINAL:
        for m in _compile_word_phrase(phrase).finditer(masked):
            issues.append({
                "tier": "B",
                "rule": "rlvr_personification_or_denominal",
                "line": line_of_offset(masked, m.start()),
                "match": m.group(0),
            })

    # Tier-C: Evaluate earned_re on raw window so `code` backticks count as concrete proof
    for spec in FLAT_CERTAINTY_RULES:
        for tok in spec["tokens"]:
            for m in _compile_word_phrase(tok).finditer(masked):
                win = _sentence_window(raw_text, m.start(), m.end(), pad=160)
                if not spec["earned_re"].search(win):
                    issues.append({
                        "tier": "C",
                        "rule": f"entry_{spec['entry']}_{spec['name']}",
                        "line": line_of_offset(masked, m.start()),
                        "match": m.group(0),
                        "hint": spec["hint"],
                    })

    reuse_info = compute_reuse_counts(lint_source, masked, is_latex=is_latex) if check_reuse else {"reuse_violations": {}}
    for shape, meta in reuse_info.get("reuse_violations", {}).items():
        issues.append({
            "tier": "D",
            "rule": f"structural_tic_reuse:{shape}",
            "line": 1,
            "match": f"{meta['count']} > cap {meta['cap']}",
        })

    if academic:
        issues.extend(_run_academic_checks(raw_text, skip_quoted=skip_quoted))

    return {
        "passed": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "reuse": reuse_info,
    }


# ---------------------------------------------------------------------------
# 3. Psycholinguistic & Rhythm Telemetry + Structural Slots (arXiv:2610.29162)
# ---------------------------------------------------------------------------

EN_STOP_OR_NON_NOUN = set("""
a an the this that these those my your our their his her its some any no every each all both either neither
of in to for with on at from by about as into like through after over between out against during without
before under around among across behind beyond within along following
is are was were be been being am have has had do does did will would shall should may might must can could
and or but nor so yet if because although though while whereas unless until when where why how whether
not never only just very quite rather more most less least too also even still already always often
run runs read reads write writes make makes use uses keep keeps check checks build builds pass passes fail fails
ignore ignores drop drops raise raises lower lowers return returns send sends load loads parse parses
block blocks drain drains save saves update updates scan scans test tests emit emits print prints
fast slow high low new old good bad clean clear plain direct active simple full empty real true false
one two three four five six seven eight nine ten
""".split())

EN_FINITE_VERBS_RE = re.compile(
    r"\b(?:is|are|was|were|has|have|had|can|could|will|would|may|might|must|shall|should|do|does|did|"
    r"runs?|reads?|writes?|makes?|uses?|keeps?|checks?|builds?|passes?|fails?|returns?|sends?|loads?|parses?|"
    r"drops?|blocks?|drains?|saves?|updates?|ignores?|raises?|lowers?|scans?|emits?|prints?|"
    r"causes?|reduces?|increases?|prevents?|allows?|requires?|stores?|computes?|derives?|shows?|states?|"
    r"creates?|deletes?|removes?|adds?|sets?|gets?|takes?|gives?|holds?|matches?|exceeds?|reaches?)\b",
    re.IGNORECASE,
)

VN_REL_FUNC_WORDS = {
    "của", "cho", "trong", "tại", "về", "để", "bằng", "với", "từ", "đến", "tới",
    "mà", "do", "khi", "nếu", "vì", "nên", "nhưng", "hoặc", "và", "là", "có",
    "được", "bị", "đã", "đang", "sẽ", "các", "những", "một", "mỗi", "mọi",
}

REDUCED_ORC_EN_RE = re.compile(
    r"\b(?:the|a|an)\s+([a-z]{3,})\s+(?:the|this|that|our|your|my|a|an)\s+([a-z]{3,})\s+"
    r"(returns?|returned|sends?|sent|reads?|wrote|writes?|uses?|used|builds?|built|produces?|produced|expects?|expected)\b",
    re.IGNORECASE,
)


def compute_telemetry(raw_text: str, skip_quoted: bool = True) -> dict[str, Any]:
    masked = mask_non_prose(raw_text, skip_quoted=skip_quoted)
    sents = split_sentences(masked)
    lengths = [len(re.findall(r"\w+", s, flags=re.UNICODE)) for s in sents]
    lengths = [n for n in lengths if n > 0]

    if not lengths:
        return {
            "sentence_count": 0,
            "word_count": 0,
            "effective_words": 0,
            "cv_len": 0.0,
            "monotony_flag": False,
            "monotony_tier": "C_advisory",
            "monotony_note": "Report-only in Mode 3 polish; do not chop fluent sentences to chase CV.",
        }

    mean_len = statistics.fmean(lengths)
    std_len = statistics.pstdev(lengths) if len(lengths) > 1 else 0.0
    cv_len = (std_len / mean_len) if mean_len > 0 else 0.0

    lag1 = 0.0
    if len(lengths) >= 4 and std_len > 1e-6:
        diffs = [(lengths[i] - mean_len) * (lengths[i + 1] - mean_len) for i in range(len(lengths) - 1)]
        lag1 = sum(diffs) / ((len(lengths) - 1) * (std_len ** 2))

    distant_verbs: list[str] = []
    for s in sents:
        core = re.sub(r"^(?:If|When|Although|While|Because|In\s+\w+|At\s+\w+)[^,]{0,35},\s*", "", s)
        m = EN_FINITE_VERBS_RE.search(core)
        if m:
            prefix_words = re.findall(r"\w+", core[: m.start()], flags=re.UNICODE)
            if len(prefix_words) >= 14:
                distant_verbs.append(s[:90])

    en_noun_stacks: list[str] = []
    for s in sents:
        if VN_DIACRITIC_RE.search(s):
            continue
        tokens = re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", s, flags=re.UNICODE)
        run: list[str] = []
        for tok in tokens:
            if VN_DIACRITIC_RE.search(tok):
                run = []
                continue
            low = tok.lower()
            is_adj_or_participle = (
                low.endswith(("al", "ive", "ous", "ic", "able", "ible", "ful", "less", "ed", "ing"))
                or "-" in low
            )
            is_verb_or_quant = (
                EN_FINITE_VERBS_RE.fullmatch(tok) is not None
                or low in {
                    "than", "fewer", "more", "less", "most", "least", "each", "both",
                    "all", "any", "no", "some", "such", "other", "same", "only",
                    "understands", "degrades", "bounds", "cuts", "keeps", "runs", "reads", "writes",
                }
            )
            if low not in EN_STOP_OR_NON_NOUN and not is_adj_or_participle and not is_verb_or_quant and not tok[0].isupper():
                run.append(tok)
            else:
                if len(run) >= 3:
                    en_noun_stacks.append(" ".join(run))
                run = []
        if len(run) >= 3:
            en_noun_stacks.append(" ".join(run))

    vn_chains: list[str] = []
    for m in re.finditer(
        r"\b(?:cơ\s+chế|hệ\s+thống|quy\s+trình|bộ\s+điều\s+phối|chính\s+sách|kiến\s+trúc)\s+(?:[a-zà-ỹ]+\s+){6,}[a-zà-ỹ]+\b",
        masked,
        flags=re.IGNORECASE | re.UNICODE,
    ):
        words_vn = m.group(0).lower().split()
        if not any(w in VN_REL_FUNC_WORDS for w in words_vn[2:]):
            vn_chains.append(" ".join(words_vn[:8]))

    reduced_orcs = [m.group(0) for m in REDUCED_ORC_EN_RE.finditer(masked)]

    clause_repeats: list[str] = []
    for m in re.finditer(
        r"\b([a-zA-Zà-ỹÀ-Ỹ]{4,}(?:\s+[a-zA-Zà-ỹÀ-Ỹ]{3,})?)\s+(?:that|which|mà|do|đối\s+với)\s+(?:the\s+|các\s+)?\1\b",
        masked,
        flags=re.IGNORECASE | re.UNICODE,
    ):
        clause_repeats.append(m.group(0))

    monotony_flag = len(lengths) >= 6 and cv_len < 0.25
    return {
        "sentence_count": len(lengths),
        "word_count": sum(lengths),
        "effective_words": effective_word_count(masked),
        "mean_sentence_words": round(mean_len, 2),
        "std_sentence_words": round(std_len, 2),
        "cv_len": round(cv_len, 3),
        "lag1_autocorr": round(lag1, 3),
        "monotony_flag": monotony_flag,
        "monotony_tier": "C_advisory",
        "monotony_note": "Report-only in Mode 3 polish; do not chop fluent sentences to chase CV.",
        "distant_verb_count": len(distant_verbs),
        "distant_verb_rate": round(len(distant_verbs) / len(lengths), 3),
        "distant_verb_samples": distant_verbs[:3],
        "en_noun_stack_3plus_count": len(en_noun_stacks),
        "en_noun_stack_samples": en_noun_stacks[:5],
        "vn_nominal_chain_count": len(vn_chains),
        "vn_nominal_chain_samples": vn_chains[:3],
        "reduced_orc_count": len(reduced_orcs),
        "reduced_orc_samples": reduced_orcs[:5],
        "clause_head_repeat_count": len(clause_repeats),
        "clause_head_repeat_samples": clause_repeats[:3],
    }


def extract_slots(raw_text: str) -> dict[str, Any]:
    """Extract structural cold-reader slots (headings, opening/closing claims, paragraph topics)."""
    clean_raw = raw_text.lstrip("\ufeff")
    no_code = FENCED_CODE_RE.sub("", YAML_FRONTMATTER_RE.sub("", clean_raw))
    no_code = LATEX_BLOCK_RE.sub("", no_code)
    no_code = LATEX_SECTION_CMD_RE.sub(r"\n\n# \1\n\n", no_code)
    headings = [
        ln.strip()
        for ln in no_code.splitlines()
        if ln.lstrip().startswith("#")
    ]
    paragraph_slots: list[dict[str, Any]] = []
    isolated_one_liners: list[str] = []

    p_idx = 0
    for block in re.split(r"\n\s*\n+", no_code):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip() and not ln.strip().startswith(("#", "|"))]
        if not lines:
            continue
        psents = [" ".join(s.split()) for s in split_sentences("\n".join(lines)) if s.strip()]
        if not psents:
            continue
        p_idx += 1
        wcount = len(re.findall(r"\w+", " ".join(psents), flags=re.UNICODE))
        paragraph_slots.append({
            "paragraph_index": p_idx,
            "sentence_count": len(psents),
            "word_count": wcount,
            "first_sentence": psents[0],
            "last_sentence": psents[-1],
        })
        if len(psents) == 1 and wcount <= 20:
            isolated_one_liners.append(psents[0])

    return {
        "heading_count": len(headings),
        "headings": headings,
        "paragraph_count": len(paragraph_slots),
        "opening_sentence": paragraph_slots[0]["first_sentence"] if paragraph_slots else "",
        "closing_sentence": paragraph_slots[-1]["last_sentence"] if paragraph_slots else "",
        "isolated_one_liners": isolated_one_liners,
        "paragraph_slots": paragraph_slots,
    }


def extract_semantic_candidates(raw_text: str) -> dict[str, Any]:
    """Extract bounded, context-isolated candidate slices for closed-label Mode 3 semantic triage."""
    masked = mask_non_prose(raw_text, skip_quoted=True, skip_tables=True)
    synonym_renaming_paras: list[dict[str, Any]] = []
    colon_sentences: list[dict[str, Any]] = []
    isomorphic_triads: list[dict[str, Any]] = []
    cohesion_seams: list[dict[str, Any]] = []
    para_records: list[dict[str, Any]] = []

    sent_idx = 0
    para_idx = 0
    pos = 0
    for chunk in re.split(r"(\n\s*\n+)", masked):
        chunk_len = len(chunk)
        if not chunk.strip():
            pos += chunk_len
            continue
        lines = [
            ln.strip()
            for ln in chunk.splitlines()
            if ln.strip() and not ln.strip().startswith(("#", "|", ">"))
        ]
        non_list = [ln for ln in lines if not re.match(r"^(?:[-*+]|\d+[.)])\s+", ln)]
        if not non_list:
            pos += chunk_len
            continue
        body = " ".join(non_list)
        wcount = len(re.findall(r"\w+", body, flags=re.UNICODE))
        block_line = line_of_offset(masked, pos)
        pos += chunk_len
        if wcount < 3:
            continue

        para_idx += 1
        psents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if len(s.split()) >= 2]
        para_records.append({
            "paragraph_index": para_idx,
            "line": block_line,
            "word_count": wcount,
            "text": body,
            "sentences": psents,
        })

        if wcount >= 45:
            synonym_renaming_paras.append({
                "paragraph_index": para_idx,
                "line": block_line,
                "word_count": wcount,
                "text": body,
                "candidate_type": "synonym_renaming",
                "allowed_labels": ["consistent_naming", "entity_renaming", "uncertain"],
            })

        for s_item in psents:
            sent_idx += 1
            if ":" in s_item:
                before_c, after_c = s_item.split(":", 1)
                if (
                    before_c.strip()
                    and len(after_c.strip().split()) >= 2
                    and not re.match(r"^\d", after_c.strip())
                ):
                    colon_sentences.append({
                        "sentence_index": sent_idx,
                        "paragraph_index": para_idx,
                        "line": block_line,
                        "before_colon": before_c.strip(),
                        "after_colon": after_c.strip(),
                        "sentence": s_item,
                        "candidate_type": "colon_cue",
                        "allowed_labels": ["conclusion_cue_crutch", "valid_definition_or_list", "uncertain"],
                    })

        i = 0
        while i <= len(psents) - 3:
            trio = psents[i : i + 3]
            t_lens = [len(re.findall(r"\w+", x, flags=re.UNICODE)) for x in trio]
            if min(t_lens) >= 3 and (max(t_lens) / min(t_lens)) <= 1.6:
                end_puncts = [x[-1] if x and x[-1] in ".!?" else "" for x in trio]
                comma_counts = [x.count(",") for x in trio]
                openers = [x.split()[0].lower() for x in trio if x.split()]
                same_punct = (
                    len(set(end_puncts)) == 1
                    and end_puncts[0] != ""
                    and (max(comma_counts) - min(comma_counts) <= 1)
                )
                same_opener = len(openers) == 3 and len(set(openers)) == 1
                if same_punct or same_opener:
                    isomorphic_triads.append({
                        "triad_index": len(isomorphic_triads) + 1,
                        "paragraph_index": para_idx,
                        "line": block_line,
                        "sentences": trio,
                        "word_lengths": t_lens,
                        "ending_puncts": end_puncts,
                        "candidate_type": "isomorphic_triad",
                        "allowed_labels": ["mechanical_triad", "intentional_rhetoric_or_list", "uncertain"],
                    })
                    i += 3
                    continue
            i += 1

    curr_chain = 0
    max_chain = 0
    for idx in range(len(para_records) - 1):
        prev_p = para_records[idx]
        next_p = para_records[idx + 1]
        m_conn = COHESION_OPENERS_RE.match(next_p["text"])
        if m_conn:
            curr_chain += 1
            max_chain = max(max_chain, curr_chain)
            cohesion_seams.append({
                "seam_index": len(cohesion_seams) + 1,
                "from_para": prev_p["paragraph_index"],
                "to_para": next_p["paragraph_index"],
                "line": next_p["line"],
                "connector": m_conn.group(0).strip(" ,:"),
                "prev_tail": prev_p["sentences"][-1] if prev_p["sentences"] else prev_p["text"][-140:],
                "next_head": next_p["sentences"][0] if next_p["sentences"] else next_p["text"][:140],
                "candidate_type": "cohesion_seam",
                "allowed_labels": ["over_smooth_filler_link", "earned_logical_transition", "uncertain"],
            })
        else:
            curr_chain = 0

    return {
        "paragraph_count": len(para_records),
        "synonym_renaming_paras": synonym_renaming_paras,
        "colon_sentences": colon_sentences,
        "isomorphic_triads": isomorphic_triads,
        "cohesion_seams": cohesion_seams,
        "max_consecutive_chain": max_chain,
        "chain_flagged": max_chain >= 6,
        "summary": {
            "synonym_renaming_candidates": len(synonym_renaming_paras),
            "colon_candidates": len(colon_sentences),
            "isomorphic_triad_candidates": len(isomorphic_triads),
            "cohesion_seam_candidates": len(cohesion_seams),
            "max_consecutive_chain": max_chain,
            "chain_flagged": max_chain >= 6,
        },
    }


def render_visual_diff(before_text: str, after_text: str, fmt: str = "md") -> dict[str, Any]:
    """Render an inline word-level <del>/<ins> diff alongside lint and telemetry deltas."""
    b_toks = re.findall(r"\S+|\s+", before_text)
    a_toks = re.findall(r"\S+|\s+", after_text)
    sm = difflib.SequenceMatcher(None, b_toks, a_toks, autojunk=False)
    is_html = fmt.lower() == "html"

    parts: list[str] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        seg_b = "".join(b_toks[i1:i2])
        seg_a = "".join(a_toks[j1:j2])
        if is_html:
            seg_b = html.escape(seg_b)
            seg_a = html.escape(seg_a)
        if tag == "equal":
            parts.append(seg_a)
        elif tag == "delete":
            if seg_b.strip():
                parts.append(f"<del>{seg_b}</del>")
            else:
                parts.append(seg_b)
        elif tag == "insert":
            if seg_a.strip():
                parts.append(f"<ins>{seg_a}</ins>")
            else:
                parts.append(seg_a)
        elif tag == "replace":
            if seg_b.strip():
                parts.append(f"<del>{seg_b}</del>")
            if seg_a.strip():
                parts.append(f"<ins>{seg_a}</ins>")
    inline_diff = "".join(parts)

    b_lint = run_lint(before_text)
    a_lint = run_lint(after_text)
    b_tel = compute_telemetry(before_text)
    a_tel = compute_telemetry(after_text)

    deltas = {
        "lint_issues_before": b_lint["issue_count"],
        "lint_issues_after": a_lint["issue_count"],
        "word_count_before": b_tel.get("word_count", 0),
        "word_count_after": a_tel.get("word_count", 0),
        "word_count_delta": a_tel.get("word_count", 0) - b_tel.get("word_count", 0),
        "cv_len_before": b_tel.get("cv_len", 0.0),
        "cv_len_after": a_tel.get("cv_len", 0.0),
        "monotony_before": b_tel.get("monotony_flag", False),
        "monotony_after": a_tel.get("monotony_flag", False),
    }

    if is_html:
        rendered = (
            "<!DOCTYPE html><html><head><meta charset=\"utf-8\">"
            "<title>Prose Diff Report</title>"
            "<style>body{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;line-height:1.6;padding:0 1rem}"
            "table{border-collapse:collapse;margin-bottom:1.5rem}th,td{border:1px solid #cbd5e1;padding:6px 10px;text-align:left}"
            "del{background:#fee2e2;color:#991b1b;text-decoration:line-through}"
            "ins{background:#dcfce7;color:#166534;text-decoration:none}</style></head><body>"
            "<h1>Prose Polish Report</h1>"
            "<table><tr><th>Metric</th><th>Before</th><th>After</th></tr>"
            f"<tr><td>Lint issues</td><td>{deltas['lint_issues_before']}</td><td>{deltas['lint_issues_after']}</td></tr>"
            f"<tr><td>Word count</td><td>{deltas['word_count_before']}</td><td>{deltas['word_count_after']}</td></tr>"
            f"<tr><td>CV_len</td><td>{deltas['cv_len_before']}</td><td>{deltas['cv_len_after']}</td></tr>"
            f"<tr><td>Monotony flag (C-advisory)</td><td>{deltas['monotony_before']}</td><td>{deltas['monotony_after']}</td></tr>"
            "</table>"
            f"<div class=\"diff\">{inline_diff.replace(chr(10), '<br>')}</div></body></html>\n"
        )
    else:
        rendered = (
            "# Prose Polish Report\n\n"
            "| Metric | Before | After |\n"
            "|---|---:|---:|\n"
            f"| Lint issues | {deltas['lint_issues_before']} | {deltas['lint_issues_after']} |\n"
            f"| Word count | {deltas['word_count_before']} | {deltas['word_count_after']} |\n"
            f"| CV_len | {deltas['cv_len_before']} | {deltas['cv_len_after']} |\n"
            f"| Monotony flag (C-advisory) | {deltas['monotony_before']} | {deltas['monotony_after']} |\n\n"
            "## Inline Diff\n\n"
            f"{inline_diff}\n"
        )

    return {
        "format": "html" if is_html else "md",
        "deltas": deltas,
        "rendered": rendered,
    }


# ---------------------------------------------------------------------------
# 4. Bilingual Claim-Preservation Diff (--diff <before> <after>, 9 Anchor Classes)
# ---------------------------------------------------------------------------

WORD_TO_NUM = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "first": "ord_1", "second": "ord_2", "third": "ord_3", "fourth": "ord_4", "fifth": "ord_5",
    "đúng một": "1", "chỉ một": "1", "duy nhất một": "1",
    "hai": "2", "ba": "3", "bốn": "4", "năm": "5", "sáu": "6",
    "bảy": "7", "tám": "8", "chín": "9", "mười": "10",
    "thứ nhất": "ord_1", "thứ hai": "ord_2", "thứ ba": "ord_3", "thứ tư": "ord_4", "thứ 4": "ord_4",
    "rank 4": "ord_4", "ranked 4th": "ord_4", "ranked fourth": "ord_4", "4th": "ord_4",
    "1st": "ord_1", "2nd": "ord_2", "3rd": "ord_3", "5th": "ord_5",
}

NON_SUPERLATIVE_EST = {
    "test", "rest", "west", "best-effort", "forest", "interest", "manifest", "request",
    "suggest", "harvest", "honest", "modest", "digest", "protest", "contest", "invest", "arrest", "guest", "chest",
}

SUPERLATIVE_PHRASES = [
    "most", "least", "highest", "lowest", "fastest", "slowest", "largest", "smallest", "best", "worst",
    "cao nhất", "thấp nhất", "nhanh nhất", "chậm nhất", "lớn nhất", "nhỏ nhất", "tốt nhất",
    "đầu tiên", "cuối cùng", "duy nhất", "xếp thứ", "đứng thứ",
]

COMPARATIVE_PHRASES = [
    "more than", "less than", "fewer than", "higher than", "lower than", "faster than", "slower than",
    "cao hơn", "thấp hơn", "nhanh hơn", "chậm hơn", "nhiều hơn", "ít hơn", "lớn hơn", "nhỏ hơn",
]

SCOPE_CADENCE_PHRASES = [
    "only", "solely", "exclusively", "all", "every", "never", "always",
    "simultaneously", "concurrently", "periodic", "periodically", "permanently", "irreversibly",
    "at least", "at most",
    "chỉ", "mọi", "tất cả", "không bao giờ", "luôn", "đồng thời", "cùng lúc",
    "định kỳ", "vĩnh viễn", "không thể đảo ngược", "ít nhất", "tối đa",
]

# Strip additive staging prefixes ("not just X, but Y" / "không chỉ X, mà còn Y") before counting genuine negations
NOT_X_BUT_Y_PREFIX_RE = re.compile(
    r"\b(?:not\s+(?:just|merely|only)|không\s+chỉ(?:\s+đơn\s+thuần)?)\b",
    re.IGNORECASE | re.UNICODE,
)

NEGATION_EXCEPT_PHRASES = [
    "not", "never", "without", "unless", "except",
    "không", "chưa", "chẳng", "trừ khi", "ngoại trừ", "mà không",
]

HEDGE_MODALITY_PHRASES = [
    "may", "might", "could", "suggests", "indicates", "likely", "approximately", "roughly",
    "có thể", "dường như", "cho thấy", "gợi ý", "khoảng", "xấp xỉ", "thường",
]

T1_CERTAINTY_ESCALATORS = [
    "proves", "proved", "conclusively", "guarantees", "undeniably",
    "chứng minh", "chắc chắn", "đảm bảo tuyệt đối",
]

PAIRED_RATIONALE_RIDER_RE = re.compile(
    r"(?:—|,)\s*(?:highlighting|underscoring|ensuring|enabling|showcasing|qua\s+đó|góp\s+phần)"
    r"[^.!?\n]{0,65}?\b([a-zA-Zà-ỹÀ-Ỹ-]{4,})\s+(?:and|và)\s+(?:[a-zA-Zà-ỹÀ-Ỹ-]+\s+)?([a-zA-Zà-ỹÀ-Ỹ-]{4,})\b",
    re.IGNORECASE | re.UNICODE,
)

CLOSED_LIST_CARD_RE = re.compile(
    r"\b(\d+|two|three|four|five|six|hai|ba|bốn|năm|sáu)\s+"
    r"(conditions?|steps?|stages?|modes?|factors?|pillars?|layers?|rules?|phases?|"
    r"điều\s+kiện|giai\s+đoạn|bước|yếu\s+tố|nguyên\s+tắc|chế\s+độ)\b",
    re.IGNORECASE | re.UNICODE,
)

CANONICAL_ANCHOR_ALIASES = {
    "solely": "only",
    "exclusively": "only",
    "concurrently": "simultaneously",
    "cùng lúc": "đồng thời",
    "periodically": "periodic",
    "irreversibly": "permanently",
    "không thể đảo ngược": "vĩnh viễn",
    "might": "may",
    "approximately": "roughly",
    "xấp xỉ": "khoảng",
    "indicates": "suggests",
    "gợi ý": "cho thấy",
    "đứng thứ": "xếp thứ",
}


def _canon(tok: str) -> str:
    low = " ".join(tok.lower().split())
    return CANONICAL_ANCHOR_ALIASES.get(low, WORD_TO_NUM.get(low, low))


def extract_anchors(raw_text: str) -> dict[str, collections.Counter[str]]:
    inv: dict[str, collections.Counter[str]] = {
        "numbers": collections.Counter(),
        "superlatives_ranks": collections.Counter(),
        "comparatives": collections.Counter(),
        "scope_cadence": collections.Counter(),
        "negations": collections.Counter(),
        "hedges": collections.Counter(),
        "t1_escalators": collections.Counter(),
        "code_and_cites": collections.Counter(),
        "proper_identifiers": collections.Counter(),
        "quotes": collections.Counter(),
        "paired_rationales": collections.Counter(),
        "closed_lists": collections.Counter(),
    }

    for m in INLINE_CODE_RE.finditer(raw_text):
        inv["code_and_cites"][m.group(0).strip("`")] += 1
    for m in re.finditer(r"\\(?:[a-zA-Z]*cite[a-zA-Z]*|ref|eqref|autoref|cref|Cref)\{([^}]+)\}", raw_text):
        inv["code_and_cites"][m.group(0)] += 1
    for m in re.finditer(r"\[(@[a-zA-Z0-9_:-]+(?:\s*;\s*@[a-zA-Z0-9_:-]+)*)\]", raw_text):
        inv["code_and_cites"][m.group(0)] += 1
    for m in LATEX_INLINE_MATH_RE.finditer(raw_text):
        inv["code_and_cites"][m.group(0)] += 1

    for m in re.finditer(r'"([^"\n]{5,})"', raw_text):
        inv["quotes"][" ".join(m.group(1).split())] += 1

    prose = mask_non_prose(raw_text, skip_quoted=False, skip_tables=False)
    prose_no_code = FENCED_CODE_RE.sub(" ", INLINE_CODE_RE.sub(" ", raw_text))

    # Closed-list cardinality announcements (Class 9: "4 điều kiện", "three conditions")
    for m in CLOSED_LIST_CARD_RE.finditer(prose_no_code):
        num_norm = _canon(m.group(1))
        noun_norm = " ".join(m.group(2).lower().rstrip("s").split())
        inv["closed_lists"][f"{num_norm}:{noun_norm}"] += 1

    # Paired rationale rider nouns (Class 8: "— highlighting thermal stability and cell longevity")
    for m in PAIRED_RATIONALE_RIDER_RE.finditer(prose_no_code):
        h1, h2 = m.group(1).lower(), m.group(2).lower()
        inv["paired_rationales"][h1] += 1
        inv["paired_rationales"][h2] += 1

    # Multi-word ordinals / ranks first so "ranked 4th" / "thứ 4" never split into bare "4"
    # Strip non-cardinal "một cách / một số / no one / one another" idioms before WORD_TO_NUM
    num_scan_text = re.sub(
        r"\bmột\s+(?:cách|số|vài|khi|mình|mặt|chút|ít|đôi)\b"
        r"|\b(?:no|any|some|every|each)\s+one\b"
        r"|\bone\s+(?:another|or\s+more)\b",
        " ",
        prose_no_code,
        flags=re.IGNORECASE | re.UNICODE,
    )
    for phrase in sorted(WORD_TO_NUM.keys(), key=len, reverse=True):
        if " " in phrase:
            pat = _compile_word_phrase(phrase)
            for _ in pat.finditer(num_scan_text):
                val = WORD_TO_NUM[phrase]
                bucket = "superlatives_ranks" if val.startswith("ord_") else "numbers"
                inv[bucket][val] += 1
            num_scan_text = pat.sub(" ", num_scan_text)
    for phrase, val in WORD_TO_NUM.items():
        if " " not in phrase:
            pat = _compile_word_phrase(phrase)
            for _ in pat.finditer(num_scan_text):
                bucket = "superlatives_ranks" if val.startswith("ord_") else "numbers"
                inv[bucket][val] += 1
            if val.startswith("ord_"):
                num_scan_text = pat.sub(" ", num_scan_text)

    for m in re.finditer(r"\b\d+(?:[.,:/-]\d+)*(?:%|st|nd|rd|th)?\b", num_scan_text, flags=re.I):
        tok = _canon(m.group(0).lower().replace(",", ""))
        bucket = "superlatives_ranks" if tok.startswith("ord_") else "numbers"
        inv[bucket][tok] += 1

    for phrase in SUPERLATIVE_PHRASES:
        for _ in _compile_word_phrase(phrase).finditer(prose_no_code):
            inv["superlatives_ranks"][_canon(phrase)] += 1
    for m in re.finditer(r"\b([a-z]{4,}est)\b", prose_no_code, flags=re.I):
        w = m.group(1).lower()
        if w not in NON_SUPERLATIVE_EST and w not in SUPERLATIVE_PHRASES:
            inv["superlatives_ranks"][w] += 1

    for phrase in COMPARATIVE_PHRASES:
        for _ in _compile_word_phrase(phrase).finditer(prose_no_code):
            inv["comparatives"][_canon(phrase)] += 1
    for m in re.finditer(r"\b([a-z]{3,}er)\s+than\b", prose_no_code, flags=re.I):
        phrase_full = f"{m.group(1).lower()} than"
        if phrase_full not in COMPARATIVE_PHRASES:
            inv["comparatives"][phrase_full] += 1

    neg_scan_text = NOT_X_BUT_Y_PREFIX_RE.sub(" ", prose_no_code)
    for phrase in SCOPE_CADENCE_PHRASES:
        # Exclude "only" inside "not only" staging from counting as a restrictive "only" anchor
        target_text = neg_scan_text if phrase in {"only", "chỉ"} else prose_no_code
        for _ in _compile_word_phrase(phrase).finditer(target_text):
            inv["scope_cadence"][_canon(phrase)] += 1
    for phrase in NEGATION_EXCEPT_PHRASES:
        for _ in _compile_word_phrase(phrase).finditer(neg_scan_text):
            inv["negations"][_canon(phrase)] += 1
    for phrase in HEDGE_MODALITY_PHRASES:
        for _ in _compile_word_phrase(phrase).finditer(prose_no_code):
            inv["hedges"][_canon(phrase)] += 1
    for phrase in T1_CERTAINTY_ESCALATORS:
        for _ in _compile_word_phrase(phrase).finditer(prose_no_code):
            inv["t1_escalators"][_canon(phrase)] += 1

    for m in re.finditer(r"\barXiv:\d{4}\.\d{4,5}(?:v\d+)?\b", raw_text):
        inv["proper_identifiers"][m.group(0)] += 1
    for m in re.finditer(r"\b[A-Z]{2,}[0-9]*\b", prose_no_code):
        if m.group(0) not in {"NOTE", "WARNING", "CAUTION", "TODO", "II", "III", "IV"}:
            inv["proper_identifiers"][m.group(0)] += 1
    for s in split_sentences(prose):
        words = s.split()
        for tok in words[1:]:
            clean = tok.strip(".,;:!?()[]\"'“”")
            if len(clean) >= 3 and clean[0].isupper() and any(ch.isalpha() for ch in clean):
                inv["proper_identifiers"][clean] += 1

    return inv


def _extract_allowed_gap_cite_keys(gaps_data: Any) -> set[str]:
    allowed: set[str] = set()
    if gaps_data is None:
        return allowed
    items: list[Any] = []
    if isinstance(gaps_data, list):
        items = gaps_data
    elif isinstance(gaps_data, dict):
        for k in ("gaps", "reference_gaps", "items"):
            if isinstance(gaps_data.get(k), list):
                items.extend(gaps_data[k])
        for rk in gaps_data.get("resolved_cite_keys", []) if isinstance(gaps_data.get("resolved_cite_keys"), list) else []:
            if rk:
                allowed.add(str(rk).strip())
    for it in items:
        if isinstance(it, dict):
            for field in ("resolved_cite_key", "cite_key"):
                val = it.get(field)
                if isinstance(val, str) and val.strip():
                    for part in val.split(","):
                        if part.strip():
                            allowed.add(part.strip())
                elif isinstance(val, list):
                    for part in val:
                        if str(part).strip():
                            allowed.add(str(part).strip())
        elif isinstance(it, str) and it.strip():
            allowed.add(it.strip())
    return allowed


def verify_diff(
    before_text: str,
    after_text: str,
    allow_modality_shift: bool = False,
    allow_grounded_evidence: bool = False,
    gaps_data: Any = None,
) -> dict[str, Any]:
    b_inv = extract_anchors(before_text)
    a_inv = extract_anchors(after_text)
    allowed_cite_keys = _extract_allowed_gap_cite_keys(gaps_data)

    dropped: dict[str, dict[str, int]] = {}
    injected_risk: dict[str, dict[str, int]] = {}
    modality_escalations: dict[str, int] = {}

    after_prose_lower = FENCED_CODE_RE.sub(" ", INLINE_CODE_RE.sub(" ", after_text)).lower()

    count_strict_buckets = {"numbers", "superlatives_ranks", "code_and_cites", "quotes", "proper_identifiers", "closed_lists"}
    presence_strict_buckets = {"comparatives", "scope_cadence", "negations"}
    if not allow_modality_shift:
        presence_strict_buckets.add("hedges")

    for bucket in count_strict_buckets:
        missing: dict[str, int] = {}
        for k, cnt in b_inv[bucket].items():
            if a_inv[bucket][k] < cnt:
                missing[k] = cnt - a_inv[bucket][k]
        if missing:
            dropped[bucket] = missing

    universal_modality_tokens = {"never", "always", "all", "every", "luôn", "mọi", "tất cả"}
    for bucket in presence_strict_buckets:
        missing_p: dict[str, int] = {}
        for k, cnt in b_inv[bucket].items():
            if cnt > 0 and a_inv[bucket][k] == 0:
                if allow_modality_shift and bucket == "scope_cadence" and k in universal_modality_tokens:
                    continue
                if allow_modality_shift and bucket == "negations" and k == "never" and sum(a_inv["negations"].values()) > 0:
                    continue
                missing_p[k] = cnt
        if missing_p:
            dropped[bucket] = missing_p

    # Paired rationale survival: both head nouns from a participial rider in <before> must appear in <after>
    missing_rationales: dict[str, int] = {}
    for head_noun, cnt in b_inv["paired_rationales"].items():
        if _compile_word_phrase(head_noun).search(after_prose_lower) is None:
            missing_rationales[head_noun] = cnt
    if missing_rationales:
        dropped["paired_rationales"] = missing_rationales

    # Silent T3 -> T1 modality escalation guard
    if not allow_modality_shift and sum(b_inv["hedges"].values()) > 0:
        for k, cnt in a_inv["t1_escalators"].items():
            if b_inv["t1_escalators"][k] == 0 and cnt > 0:
                modality_escalations[k] = cnt

    if not allow_grounded_evidence:
        whitelisted_cite_digits: collections.Counter[str] = collections.Counter()
        added_cites: dict[str, int] = {}
        for k, cnt in a_inv["code_and_cites"].items():
            if b_inv["code_and_cites"][k] == 0:
                m_cite = re.match(r"^\\[a-zA-Z]*cite[a-zA-Z]*\{([^}]+)\}$", k)
                m_pandoc = re.match(r"^\[(@[a-zA-Z0-9_:-]+(?:\s*;\s*@[a-zA-Z0-9_:-]+)*)\]$", k)
                if m_cite and allowed_cite_keys:
                    ckeys = [c.strip() for c in m_cite.group(1).split(",") if c.strip()]
                    if ckeys and all(ck in allowed_cite_keys for ck in ckeys):
                        for d_m in re.finditer(r"\d+", m_cite.group(1)):
                            whitelisted_cite_digits[d_m.group(0)] += cnt
                        continue
                if m_pandoc and allowed_cite_keys:
                    pkeys = [c.strip().lstrip("@") for c in m_pandoc.group(1).split(";") if c.strip().lstrip("@")]
                    if pkeys and all(pk in allowed_cite_keys for pk in pkeys):
                        for d_m in re.finditer(r"\d+", m_pandoc.group(1)):
                            whitelisted_cite_digits[d_m.group(0)] += cnt
                        continue
                added_cites[k] = cnt
        if added_cites:
            injected_risk["code_and_cites"] = added_cites

        added_nums: dict[str, int] = {}
        for k, cnt in a_inv["numbers"].items():
            if b_inv["numbers"][k] == 0:
                rem = cnt - whitelisted_cite_digits.get(k, 0)
                if rem > 0:
                    added_nums[k] = rem
        if added_nums:
            injected_risk["numbers"] = added_nums

    passed = len(dropped) == 0 and len(injected_risk) == 0 and len(modality_escalations) == 0
    return {
        "passed": passed,
        "dropped_anchors": dropped,
        "ungrounded_additions": injected_risk,
        "modality_escalations": modality_escalations,
    }


# ---------------------------------------------------------------------------
# 5. Multi-Agent Spine Contract Validation & Synchronization Gate
# ---------------------------------------------------------------------------

META_TRANSITION_CLICHES = [
    "in the next section", "as discussed in the previous section", "as mentioned earlier",
    "we will now explore", "having established",
    "trong phần tiếp theo", "như đã trình bày ở phần trên", "ở phần trước chúng ta đã",
]

META_THESIS_PREFIX_RE = re.compile(
    r"^\s*(?:this\s+(?:guide|essay|article|report|document)\s+(?:covers|explores|discusses|examines)|"
    r"bài\s+viết\s+này\s+(?:trình\s+bày|khám\s+phá|bàn\s+về|tổng\s+hợp))\b",
    re.IGNORECASE | re.UNICODE,
)

VALID_OPENING_MOVES = {
    "concrete_anomaly",
    "direct_claim",
    "numerical_contrast",
    "historical_constraint",
    "counterfactual_case",
    "mechanism_step",
}


def validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    required_top = (
        "contract_version",
        "global_thesis",
        "reader_profile",
        "register_profile",
        "glossary_lock",
        "shared_quantities",
        "sections",
    )
    for k in required_top:
        if k not in contract:
            errors.append(f"[contract] Missing required top-level field '{k}'.")
    if errors:
        return {"passed": False, "error_count": len(errors), "errors": errors}

    if contract.get("contract_version") != "1.0":
        errors.append("[contract] contract_version must equal '1.0'.")

    thesis = str(contract.get("global_thesis", "")).strip()
    reg_raw = contract.get("register_profile", {})
    if not isinstance(reg_raw, dict):
        errors.append("[register_profile] Must be a JSON object.")
        reg: dict[str, Any] = {}
    else:
        reg = reg_raw
    lang = reg.get("language")
    if lang not in {"en", "vi"}:
        errors.append("[register_profile] language must be 'en' or 'vi'.")

    eff_thesis_words = effective_word_count(thesis, lang_hint=lang)
    if eff_thesis_words < 6 or eff_thesis_words > 45:
        errors.append(f"[global_thesis] Must be 6..45 effective words (got {eff_thesis_words}).")
    if META_THESIS_PREFIX_RE.search(thesis):
        errors.append("[global_thesis] Meta-descriptive topic summary detected; state the governing claim directly.")

    exemplars = reg.get("voice_exemplar_sentences", [])
    if not isinstance(exemplars, list) or not (2 <= len(exemplars) <= 3):
        errors.append("[register_profile] voice_exemplar_sentences must contain 2..3 concrete sentences.")

    plock = reg.get("pronoun_lock", {})
    banned_p_raw = reg.get("banned_pronouns", [])
    banned_p = {str(x).lower() for x in banned_p_raw} if isinstance(banned_p_raw, list) else set()
    if not isinstance(plock, dict):
        errors.append("[register_profile] pronoun_lock must be a JSON object {'author': ..., 'reader': ...}.")
    else:
        for role in ("author", "reader"):
            val = plock.get(role)
            if val and str(val).lower() in banned_p:
                errors.append(f"[register_profile] pronoun_lock.{role} ('{val}') collides with banned_pronouns.")

    sec_specs = contract.get("sections", [])
    if not isinstance(sec_specs, list) or not (2 <= len(sec_specs) <= 8):
        errors.append("[sections] Must contain between 2 and 8 sections.")
        return {"passed": False, "error_count": len(errors), "errors": errors}

    sec_ids: set[str] = set()
    anchor_owners: dict[str, str] = {}
    prev_move: str | None = None
    raw_sq_top = contract.get("shared_quantities", [])
    raw_motifs = contract.get("recurring_motifs", [])
    if not isinstance(raw_motifs, list):
        errors.append("[recurring_motifs] Must be a list of strings when present.")
        raw_motifs = []
    shared_metric_vals = {
        str(sq.get("canonical_value", "")).lower()
        for sq in (raw_sq_top if isinstance(raw_sq_top, list) else [])
        if isinstance(sq, dict)
    } | {str(m).strip().lower() for m in raw_motifs if str(m).strip()}

    for idx, spec in enumerate(sec_specs, start=1):
        if not isinstance(spec, dict):
            errors.append(f"[sections] Entry {idx} must be a JSON object.")
            continue
        expected_id = f"sec_0{idx}"
        sid = spec.get("id")
        if sid != expected_id:
            errors.append(f"[sections] Expected sequential id '{expected_id}', got '{sid}'.")
        sec_ids.add(str(sid))

        wb = spec.get("word_budget")
        if not (
            isinstance(wb, list)
            and len(wb) == 2
            and isinstance(wb[0], (int, float))
            and isinstance(wb[1], (int, float))
            and 250 <= wb[0] <= wb[1] <= 1200
        ):
            errors.append(f"[{sid}] word_budget must be [min, max] within 250..1200.")

        move = spec.get("opening_move")
        if move not in VALID_OPENING_MOVES:
            errors.append(f"[{sid}] Invalid opening_move '{move}'.")
        elif prev_move is not None and move == prev_move:
            errors.append(f"[{sid}] Adjacent sections share identical opening_move '{move}'.")
        prev_move = move

        bridge = spec.get("bridge_from_prev_token")
        if idx == 1 and bridge is not None:
            errors.append("[sec_01] bridge_from_prev_token must be null on the first section.")
        if idx > 1 and (not isinstance(bridge, str) or not bridge.strip()):
            errors.append(f"[{sid}] Missing non-empty bridge_from_prev_token from sec_0{idx - 1}.")

        req_ancs = spec.get("required_anchors", [])
        for anc in (req_ancs if isinstance(req_ancs, list) else []):
            anc_low = str(anc).lower()
            if anc_low in shared_metric_vals:
                continue
            if anc_low in anchor_owners and anchor_owners[anc_low] != sid:
                errors.append(
                    f"[{sid}] Duplicate required_anchor '{anc}' already owned by {anchor_owners[anc_low]}."
                )
            anchor_owners[anc_low] = str(sid)

    glossary = contract.get("glossary_lock", [])
    if not isinstance(glossary, list):
        errors.append("[glossary_lock] Schema v1.0 requires a list of glossary lock objects.")
    else:
        for g in glossary:
            if not isinstance(g, dict) or "canonical" not in g:
                errors.append("[glossary_lock] Each glossary item must be an object with 'canonical'.")
                continue
            intro = g.get("introduced_in_section")
            if intro not in sec_ids:
                errors.append(
                    f"[glossary_lock] Term '{g.get('canonical')}' references unknown introduced_in_section '{intro}'."
                )

    shared_q = contract.get("shared_quantities", [])
    if not isinstance(shared_q, list):
        errors.append("[shared_quantities] Schema v1.0 requires a list of shared quantity objects.")
    else:
        for sq in shared_q:
            if not isinstance(sq, dict) or "metric_key" not in sq:
                errors.append("[shared_quantities] Each shared quantity must be an object with 'metric_key'.")
                continue
            if not str(sq.get("same_state_denominator", "")).strip():
                errors.append(
                    f"[shared_quantities] Metric '{sq.get('metric_key')}' is missing same_state_denominator."
                )

    return {"passed": len(errors) == 0, "error_count": len(errors), "errors": errors}


def _normalize_glossary(raw_glossary: Any) -> list[dict[str, Any]]:
    if isinstance(raw_glossary, list):
        return [g for g in raw_glossary if isinstance(g, dict) and "canonical" in g]
    if isinstance(raw_glossary, dict):
        return [
            {
                "canonical": str(canon),
                "subsequent_form": str(canon),
                "introduced_in_section": None,
                "forbidden_variants": syns if isinstance(syns, list) else [],
            }
            for canon, syns in raw_glossary.items()
        ]
    return []


def _normalize_shared_quantities(raw_sq: Any) -> list[dict[str, str]]:
    if isinstance(raw_sq, list):
        return [
            {
                "metric_key": str(sq["metric_key"]),
                "canonical_value": str(sq.get("canonical_value", "")),
                "same_state_denominator": str(sq.get("same_state_denominator", "")),
            }
            for sq in raw_sq
            if isinstance(sq, dict) and "metric_key" in sq
        ]
    if isinstance(raw_sq, dict):
        return [
            {"metric_key": str(k), "canonical_value": str(v), "same_state_denominator": ""}
            for k, v in raw_sq.items()
        ]
    return []


def verify_sync(
    contract: dict[str, Any],
    section_texts: dict[str, str],
    strict_budget: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if "contract_version" in contract:
        c_res = validate_contract(contract)
        errors.extend(c_res["errors"])
    elif not contract.get("global_thesis") or len(str(contract["global_thesis"]).split()) < 5:
        errors.append("[contract] Missing or degenerate global_thesis (Step 1a one-sentence point required).")

    sec_specs_raw = contract.get("sections", [])
    sec_specs: list[dict[str, Any]] = [s for s in sec_specs_raw if isinstance(s, dict) and "id" in s] if isinstance(sec_specs_raw, list) else []
    glossary_items = _normalize_glossary(contract.get("glossary_lock", []))
    shared_items = _normalize_shared_quantities(contract.get("shared_quantities", []))

    reg_cand = contract.get("register_profile") or contract.get("voice_profile") or {}
    reg_or_voice = reg_cand if isinstance(reg_cand, dict) else {}
    lang = reg_or_voice.get("language")
    bp_raw = reg_or_voice.get("banned_pronouns", [])
    banned_pronouns: list[str] = [str(x) for x in bp_raw] if isinstance(bp_raw, list) else []

    prev_opening_prefix: str | None = None
    prev_tail_tokens: set[str] | None = None
    prev_sec_id: str | None = None
    section_4grams: dict[str, set[tuple[str, ...]]] = {}

    for spec in sec_specs:
        sid = spec["id"]
        if sid not in section_texts:
            errors.append(f"[{sid}] Missing section file.")
            continue
        raw = section_texts[sid]
        masked = mask_non_prose(raw, skip_quoted=True)

        # 1. Glossary lock (forbidden variants + single-owner acronym expansion discipline)
        for item in glossary_items:
            canon = item["canonical"]
            sub_form = item.get("subsequent_form", canon)
            intro_sec = item.get("introduced_in_section")
            for syn in item.get("forbidden_variants", []):
                if _compile_word_phrase(syn).search(masked):
                    errors.append(f"[{sid}] Glossary lock violation: found '{syn}', use '{sub_form}'.")
            if intro_sec and canon.lower() != sub_form.lower() and sid != intro_sec:
                if canon.lower() in raw.lower():
                    errors.append(
                        f"[{sid}] Single-definition glossary violation: '{canon}' may only be expanded in "
                        f"{intro_sec}; use subsequent_form '{sub_form}' here."
                    )

        # 2. Pronoun / POV lock
        plock = reg_or_voice.get("pronoun_lock") if isinstance(reg_or_voice.get("pronoun_lock"), dict) else {}
        locked_list = [str(v) for v in (plock.get("author"), plock.get("reader")) if v]
        pron_scan = mask_allowed_pronoun_compounds(
            masked,
            banned_pronouns=banned_pronouns,
            locked_pronouns=locked_list,
        )
        for bp in banned_pronouns:
            if _compile_word_phrase(bp).search(pron_scan):
                errors.append(f"[{sid}] Voice/POV drift: found banned pronoun '{bp}'.")

        # 3. Required section anchors
        for anchor in spec.get("required_anchors", []):
            if not _anchor_satisfied_in_section(str(anchor), raw):
                errors.append(f"[{sid}] Missing required anchor: '{anchor}'.")

        # 4. Forbidden sibling topics (must_not_restate)
        for forbidden in spec.get("must_not_restate", []):
            if _compile_word_phrase(forbidden).search(masked):
                errors.append(f"[{sid}] Cross-section scope leak (must_not_restate): '{forbidden}'.")

        # 5. Meta-transition boilerplate ban
        for cliche in META_TRANSITION_CLICHES:
            if _compile_word_phrase(cliche).search(masked):
                errors.append(f"[{sid}] Contains meta-transition seam boilerplate: '{cliche}'.")

        # 6. Word budget check
        wb = spec.get("word_budget")
        if isinstance(wb, list) and len(wb) == 2:
            eff_w = effective_word_count(masked, lang_hint=lang)
            if not (wb[0] <= eff_w <= wb[1]):
                msg = f"[{sid}] Effective word count {eff_w} outside word_budget {wb}."
                if strict_budget:
                    errors.append(msg)
                else:
                    warnings.append(msg)

        # 7. Opening diversity & bridge seam continuity
        sents = split_sentences(masked)
        if sents:
            first_toks = [w.lower() for w in re.findall(r"\w+", sents[0], flags=re.U)[:2]]
            prefix = " ".join(first_toks)
            if prev_opening_prefix is not None and prefix == prev_opening_prefix:
                errors.append(f"[{sid}] Consecutive sections open with identical 2-word prefix '{prefix}' ({prev_sec_id} -> {sid}).")
            prev_opening_prefix = prefix

            head_toks = {
                w.lower()
                for w in re.findall(r"\w{4,}", " ".join(sents[:2]), flags=re.U)
                if w.lower() not in EN_STOP_OR_NON_NOUN and w.lower() not in VN_REL_FUNC_WORDS
            }
            if prev_tail_tokens is not None and head_toks and prev_tail_tokens:
                bridge_token = spec.get("bridge_from_prev_token")
                if bridge_token and bridge_token.lower() not in " ".join(sents[:2]).lower():
                    errors.append(f"[{sid}] Missing bridge_from_prev_token '{bridge_token}' in opening 2 sentences.")
                elif not bridge_token and len(head_toks & prev_tail_tokens) == 0:
                    errors.append(f"[{sid}] Cold transition seam: zero shared content concepts between tail of {prev_sec_id} and head of {sid}.")
            prev_tail_tokens = {
                w.lower()
                for w in re.findall(r"\w{4,}", " ".join(sents[-2:]), flags=re.U)
                if w.lower() not in EN_STOP_OR_NON_NOUN and w.lower() not in VN_REL_FUNC_WORDS
            }
            prev_sec_id = sid

        # 8. Collect 4-grams for cross-section repetition audit
        toks = [w.lower() for w in re.findall(r"\w+", masked, flags=re.U)]
        grams = {tuple(toks[i: i + 4]) for i in range(max(0, len(toks) - 3))}
        for other_id, other_grams in section_4grams.items():
            if grams and other_grams:
                jacc = len(grams & other_grams) / len(grams | other_grams)
                if jacc > 0.12:
                    errors.append(f"[{other_id}<->{sid}] Excessive cross-section 4-gram overlap (Jaccard={jacc:.3f} > 0.12).")
        section_4grams[sid] = grams

    # 9. Shared quantities consistency check across all sections mentioning metric_key
    motif_and_glossary_phrases: list[str] = []
    for rm in (contract.get("recurring_motifs") or []):
        if isinstance(rm, str) and rm.strip():
            motif_and_glossary_phrases.append(_normalize_quantity_text(rm))
    for gi in glossary_items:
        for gk in ("canonical", "subsequent_form"):
            gv = gi.get(gk)
            if isinstance(gv, str) and gv.strip():
                motif_and_glossary_phrases.append(_normalize_quantity_text(gv))
    rp = contract.get("reader_profile")
    if isinstance(rp, dict):
        for at in (rp.get("assumed_terms") or []):
            if isinstance(at, str) and at.strip():
                motif_and_glossary_phrases.append(_normalize_quantity_text(at))

    for sq in shared_items:
        metric_key = sq["metric_key"]
        expected_val = sq["canonical_value"]
        expected_norm = _normalize_quantity_text(expected_val)
        mk_norm = _normalize_quantity_text(metric_key)
        exempt_phrases = [
            ph
            for ph in motif_and_glossary_phrases
            if ph and ph != expected_norm and ph != mk_norm
        ]
        for sid, raw in section_texts.items():
            for m in _compile_word_phrase(metric_key).finditer(raw):
                sent_ctx = _same_sentence_context(raw, m.start(), m.end())
                sent_norm = _normalize_quantity_text(sent_ctx)
                if expected_norm and expected_norm in sent_norm:
                    continue
                stripped_sent = _strip_non_metric_numbers(sent_norm, exempt_phrases=exempt_phrases)
                if re.search(r"(?<![a-zA-Z0-9_])\d+", stripped_sent):
                    errors.append(
                        f"[{sid}] Shared quantity mismatch on '{metric_key}': expected '{expected_val}' in window."
                    )

    return {
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "warnings": warnings,
    }


PAPER_DATA_EVIDENCE_PREFIXES = ("result.", "ablation.", "posthoc.", "final.", "study.")

_STRUCTURAL_NUM_CONTEXT_RE = re.compile(
    r"\\(?:[a-zA-Z]*ref|cite[a-zA-Z]*)\{[^}]*\}"
    r"|\[@[^\]]+\]"
    r"|\[\d+(?:\s*[,–-]\s*\d+)*\]"
    r"|\(\s*[a-zA-Zà-ỹÀ-Ỹ][^()\n]{0,60}?\b(?:19|20)\d{2}[a-z]?\s*\)"
    r"|\b(?:section|sec\.?|figure|fig\.?|figs\.?|table|tab\.?|equation|eq\.?|appendix|stage|step|level|part|chapter)\s*~?\s*\(?\d+(?:\.\d+)*\)?"
    r"|\bfig[_-]?\d+\b",
    re.IGNORECASE | re.UNICODE,
)

_COUNT_NOUN_CONTEXT_RE = re.compile(
    r"\b\d+(?:[-–]\d+)?(?:\s+|[-–])(?:[a-zA-Zà-ỹÀ-Ỹ_]+\s+)?(?:"
    r"features?|trees?|folds?|runs?|seeds?|epochs?|layers?|regimes?|days?|hours?|weeks?|months?|years?|"
    r"zones?|stages?|steps?|trials?|samples?|parameters?|params?|tokens?|batch(?:es)?|gpus?|cpus?|nodes?|"
    r"heads?|channels?|class(?:es)?|clusters?|dimensions?|dims?|pillars?|axis|axes|modules?|components?|"
    r"baselines?|models?|datasets?|splits?|experiments?|bits?|way|shot|pass(?:es)?|rounds?|blocks?|"
    r"windows?|phases?|cycles?|cohorts?|waves?|firms?|banks?|countr(?:y|ies)|states?|cit(?:y|ies)|panels?|"
    r"personas?|thí\s+nghiệm|lần\s+chạy"
    r")\b",
    re.IGNORECASE | re.UNICODE,
)


def _normalize_quantity_text(text: str) -> str:
    s = str(text or "")
    s = s.replace("\\pm", "±").replace("+-", "±").replace("+/-", "±")
    s = s.replace("\\times", "×").replace("\\%", "%").replace("~", " ")
    s = s.replace("$", " ")
    s = re.sub(r"\s*±\s*", " ± ", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _same_sentence_context(raw: str, start: int, end: int) -> str:
    line_lo = raw.rfind("\n", 0, start)
    line_lo = 0 if line_lo == -1 else line_lo + 1
    line_hi = raw.find("\n", end)
    line_hi = len(raw) if line_hi == -1 else line_hi
    line_slice = raw[line_lo:line_hi]
    rel_start = start - line_lo
    rel_end = end - line_lo

    left_part = line_slice[:rel_start]
    sent_lo = 0
    for sm in re.finditer(r"[.!?]\s+(?=[A-Z0-9\\#\"\u00C0-\u1EF9])", left_part):
        sent_lo = sm.end()

    right_part = line_slice[rel_end:]
    m_end = re.search(r"[.!?](?:\s|$)", right_part)
    sent_hi = (rel_end + m_end.end()) if m_end else len(line_slice)
    return line_slice[sent_lo:sent_hi]


def _strip_non_metric_numbers(norm_sent: str, exempt_phrases: list[str] | None = None) -> str:
    cleaned = norm_sent
    for ph in sorted(set(exempt_phrases or []), key=len, reverse=True):
        if ph:
            cleaned = cleaned.replace(ph, " ")
    cleaned = _STRUCTURAL_NUM_CONTEXT_RE.sub(" ", cleaned)
    cleaned = _COUNT_NOUN_CONTEXT_RE.sub(" ", cleaned)
    return cleaned


def _anchor_satisfied_in_section(anchor: str, raw: str) -> bool:
    anc = anchor.strip()
    if not anc:
        return True
    if _compile_word_phrase(anc).search(raw) is not None or anc.lower() in raw.lower():
        return True
    m_fig = re.match(r"^fig(?:ure)?[_-]?(\d+)$", anc, re.IGNORECASE)
    if m_fig:
        fnum = m_fig.group(1)
        fig_prose_re = re.compile(
            rf"\bFig(?:ure)?s?\.?(?:~|\s+)(?:\d+\s*(?:and|&|,|-|–)\s*)*{re.escape(fnum)}\b"
            rf"|(?:Figure|Fig\.?)?\s*~?\s*\\(?:auto|c|C)?ref\{{fig:[^}}]+\}}",
            re.IGNORECASE,
        )
        if fig_prose_re.search(raw) is not None:
            return True
    if anc.lower().startswith(PAPER_DATA_EVIDENCE_PREFIXES):
        return True
    return False


def _format_dve_contract_text(val: Any) -> str:
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, dict):
        parts = [
            f"{k}: {v}"
            for k, v in val.items()
            if v is not None and (not isinstance(v, (list, dict)) or bool(v)) and str(v).strip()
        ]
        return "; ".join(parts)
    return ""


OPENING_MOVE_ROTATION = (
    "concrete_anomaly",
    "mechanism_step",
    "numerical_contrast",
    "direct_claim",
    "historical_constraint",
    "counterfactual_case",
)


def adapt_outline_to_contract(
    outline_data: dict[str, Any],
    storyboard_data: dict[str, Any] | None = None,
    handoff_data: dict[str, Any] | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Deterministically project Stage 5 prose_outline.json (+ optional storyboard.json/handoff) into SECTION_CONTRACT.json."""
    sb = storyboard_data if isinstance(storyboard_data, dict) else {}
    sk = sb.get("logic_skeleton") or outline_data.get("logic_skeleton") or {}
    if not isinstance(sk, dict):
        sk = {}

    raw_thesis = str(
        sb.get("core_thesis")
        or outline_data.get("core_thesis")
        or sk.get("key_idea_or_goal")
        or "Coupled online gating bounds estimation error across shifted evaluation regimes."
    ).strip()
    if META_THESIS_PREFIX_RE.search(raw_thesis):
        raw_thesis = re.sub(META_THESIS_PREFIX_RE, "Our formulation establishes how", raw_thesis).strip()
    words = raw_thesis.split()
    while words and effective_word_count(" ".join(words), lang_hint=language) > 42:
        words.pop()
    raw_thesis = (" ".join(words).rstrip(".,;:") + ".").strip() if words else ""
    if effective_word_count(raw_thesis, lang_hint=language) < 6:
        raw_thesis = (raw_thesis.rstrip(".") + " across all tested evaluation regimes using bounded estimation.").strip()

    glossary_lock: list[dict[str, Any]] = []
    seen_canon: set[str] = set()
    for mod in (sk.get("methodology_modules") or []):
        if isinstance(mod, dict) and mod.get("name"):
            mname = str(mod["name"]).strip()
            if mname and mname.lower() not in seen_canon:
                seen_canon.add(mname.lower())
                glossary_lock.append({
                    "canonical": mname,
                    "subsequent_form": mname,
                    "introduced_in_section": "sec_01",
                    "forbidden_variants": [],
                })

    shared_quantities: list[dict[str, str]] = []
    hm = sb.get("headline_metrics") or outline_data.get("headline_metrics") or {}
    denom_default = (
        _format_dve_contract_text(sb.get("decisive_validation_experiment"))
        or _format_dve_contract_text(outline_data.get("decisive_validation_experiment"))
        or "held-out evaluation split"
    )
    skip_meta_keys = {"primary_metric", "direction", "unit", "split", "paradigm", "metric"}
    if isinstance(hm, dict):
        for k, v in hm.items():
            if str(k).lower() in skip_meta_keys:
                continue
            if isinstance(v, dict):
                cand_val = v.get("formatted") if v.get("formatted") is not None else (v.get("mean") if v.get("mean") is not None else v.get("value"))
                cand_key = str(v.get("node_id") or f"headline_{k}").strip()
                if cand_val is not None and re.search(r"\d", str(cand_val)):
                    shared_quantities.append({
                        "metric_key": cand_key,
                        "canonical_value": str(cand_val),
                        "same_state_denominator": denom_default,
                    })
            elif v is not None and re.search(r"\d", str(v)):
                shared_quantities.append({
                    "metric_key": str(k),
                    "canonical_value": str(v),
                    "same_state_denominator": denom_default,
                })
    if isinstance(handoff_data, dict):
        for b in (handoff_data.get("baselines") or [])[:8]:
            if isinstance(b, dict) and b.get("cite_key") and b.get("baseline_score") is not None and re.search(r"\d", str(b["baseline_score"])):
                shared_quantities.append({
                    "metric_key": str(b["cite_key"]),
                    "canonical_value": str(b["baseline_score"]),
                    "same_state_denominator": f"{b.get('metric', 'primary metric')} ({b.get('direction', 'reported')})",
                })

    raw_secs = outline_data.get("sections") or outline_data.get("topic_sentence_outline") or []
    if not isinstance(raw_secs, list) or len(raw_secs) < 2:
        raise ValueError("Outline JSON must contain at least 2 sections under 'sections' or 'topic_sentence_outline'.")
    secs_slice = raw_secs[:8]

    anchor_counts: collections.Counter[str] = collections.Counter()
    per_sec_raw_anchors: list[list[str]] = []
    for sec in secs_slice:
        paras = (sec.get("paragraphs") if isinstance(sec, dict) else None) or [{}]
        ancs: list[str] = []
        for p in paras:
            if not isinstance(p, dict):
                continue
            if p.get("figure_id"):
                ancs.append(str(p["figure_id"]).strip())
            for sid_ref in (p.get("source_ids") or []):
                s_clean = str(sid_ref).strip()
                if s_clean and not s_clean.lower().startswith(PAPER_DATA_EVIDENCE_PREFIXES):
                    ancs.append(s_clean)
        dedup = list(dict.fromkeys(a for a in ancs if a))
        per_sec_raw_anchors.append(dedup)
        for a in dedup:
            anchor_counts[a.lower()] += 1

    recurring_motifs: list[str] = []
    run_anc = str(
        sb.get("running_example_anchor")
        or next(
            (
                f.get("running_example_anchor")
                for f in (sb.get("figures") or [])
                if isinstance(f, dict) and str(f.get("running_example_anchor") or "").strip()
            ),
            "",
        )
        or outline_data.get("running_example_anchor")
        or ""
    ).strip()
    if run_anc:
        recurring_motifs.append(run_anc)
    for sec_ancs in per_sec_raw_anchors:
        for a in sec_ancs:
            if anchor_counts[a.lower()] > 1 and a.lower() not in {m.lower() for m in recurring_motifs}:
                recurring_motifs.append(a)

    contract_secs: list[dict[str, Any]] = []
    prev_hook_text: str = ""
    for idx, sec in enumerate(secs_slice, start=1):
        sec_d = sec if isinstance(sec, dict) else {}
        sid = f"sec_0{idx}"
        paras = [p for p in (sec_d.get("paragraphs") or [{}]) if isinstance(p, dict)] or [{}]
        heading = str(sec_d.get("heading") or f"Section {idx}").strip()
        first_topic = str(paras[0].get("topic_sentence") or heading).strip()
        last_trans = str(paras[-1].get("transition_sentence") or "").strip()
        bridge_tok: str | None = None
        if idx > 1:
            cand_words = [w.strip(".,;:()[]\"'") for w in prev_hook_text.split() if len(w.strip(".,;:()[]\"'")) >= 4]
            bridge_tok = cand_words[-1] if cand_words else f"section_{idx - 1}"
        lo_w = min(900, max(250, len(paras) * 110))
        hi_w = min(1200, max(lo_w + 150, len(paras) * 190))
        contract_secs.append({
            "id": sid,
            "heading": heading,
            "governing_claim": first_topic,
            "word_budget": [lo_w, hi_w],
            "opening_move": OPENING_MOVE_ROTATION[(idx - 1) % len(OPENING_MOVE_ROTATION)],
            "bridge_from_prev_token": bridge_tok,
            "required_anchors": per_sec_raw_anchors[idx - 1],
            "must_not_restate": [],
            "transition_out_hook": (last_trans or first_topic) if idx < len(secs_slice) else None,
        })
        prev_hook_text = last_trans or first_topic

    exemplars = (
        [
            "Prior estimators degrade under rapid load transients because static thresholds ignore covariance drift.",
            "We bound tail error across all three regimes by coupling online residual gating with exact projection.",
        ]
        if language == "en"
        else [
            "Các bộ ước lượng tĩnh suy giảm nhanh khi tải biến thiên vì ngưỡng cố định bỏ qua độ trôi hiệp phương sai.",
            "Chúng tôi chặn sai số đuôi trên cả ba chế độ vận hành nhờ ghép cổng thặng dư trực tuyến với phép chiếu chính xác.",
        ]
    )
    assumed_terms: list[str] = []
    seen_terms: set[str] = set()

    def _add_term(raw_t: Any) -> None:
        t_str = str(raw_t or "").strip()
        if t_str and t_str.lower() not in seen_terms:
            seen_terms.add(t_str.lower())
            assumed_terms.append(t_str)

    for ent in (sb.get("entities") or []):
        _add_term(ent)
    if isinstance(sb.get("semantic_hue_map"), dict):
        for hue_ent in sb["semantic_hue_map"].keys():
            _add_term(hue_ent)
    for fig in (sb.get("figures") or []):
        if isinstance(fig, dict):
            for pan in (fig.get("panels") or []):
                if isinstance(pan, dict):
                    for p_ent in (pan.get("entities") or []):
                        _add_term(p_ent)

    return {
        "contract_version": "1.0",
        "global_thesis": raw_thesis,
        "governing_relation": str(sk.get("key_idea_or_goal") or "") or None,
        "recurring_motifs": recurring_motifs,
        "reader_profile": {
            "target_domain_floor": "academic_peer",
            "assumed_terms": assumed_terms[:16],
        },
        "register_profile": {
            "language": language,
            "pronoun_lock": {"author": "we" if language == "en" else "chúng tôi", "reader": None},
            "banned_pronouns": ["I", "me", "my", "you", "your"] if language == "en" else ["tôi", "mình", "bạn", "ta"],
            "allow_em_dash": False,
            "target_cv_band": [0.30, 0.68],
            "voice_exemplar_sentences": exemplars,
        },
        "glossary_lock": glossary_lock,
        "shared_quantities": shared_quantities,
        "sections": contract_secs,
    }


# ---------------------------------------------------------------------------
# 6. CLI Entrypoint
# ---------------------------------------------------------------------------

def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(
        description="Deterministic prose verification lever (lint, diff, telemetry, slots, candidates, report, validate-contract, adapt-outline, sync)."
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_lint = sub.add_parser("lint", help="Run E0 slop, RLVR, flat-certainty, reuse, and optional Stage 6 academic linter.")
    p_lint.add_argument("file", nargs="?", type=pathlib.Path)
    p_lint.add_argument("--text", type=str, default=None, help="Scan an inline text string directly.")
    p_lint.add_argument("--academic", action="store_true", help="Enable Stage 6 academic paper checks.")
    p_lint.add_argument("--allow-em-dash", action="store_true")
    p_lint.add_argument("--max-em-dash", type=int, default=0, help="Tolerate up to N em dashes before flagging (default: 0).")
    p_lint.add_argument("--no-skip-quoted", action="store_true")
    p_lint.add_argument("--no-reuse", action="store_true")
    p_lint.add_argument("--banned-pronouns", type=str, default=None, help="Comma-separated banned pronouns for POV lock.")

    p_diff = sub.add_parser("diff", help="Verify 100%% bilingual claim/anchor preservation between before and after.")
    p_diff.add_argument("before", type=pathlib.Path)
    p_diff.add_argument("after", type=pathlib.Path)
    p_diff.add_argument("--allow-modality-shift", action="store_true", help="Allow deliberate academic modality calibration.")
    p_diff.add_argument("--allow-grounded-evidence", action="store_true", help="Allow new repo-verified numbers/symbols.")
    p_diff.add_argument("--gaps", type=pathlib.Path, default=None, help="Optional Stage 6 gaps.json whitelisting resolved_cite_key additions.")

    p_tel = sub.add_parser("telemetry", help="Emit psycholinguistic & sentence-rhythm telemetry.")
    p_tel.add_argument("file", type=pathlib.Path)

    p_slots = sub.add_parser("slots", help="Extract structural cold-reader slots from a draft.")
    p_slots.add_argument("file", type=pathlib.Path)

    p_cand = sub.add_parser("candidates", help="Extract bounded semantic-triage candidates (renaming, colons, triads, cohesion seams).")
    p_cand.add_argument("file", nargs="?", type=pathlib.Path)
    p_cand.add_argument("--text", type=str, default=None, help="Extract candidates from an inline text string.")

    p_rep = sub.add_parser("report", help="Render inline <del>/<ins> Markdown or HTML diff report with lint & telemetry deltas.")
    p_rep.add_argument("before", type=pathlib.Path)
    p_rep.add_argument("after", type=pathlib.Path)
    p_rep.add_argument("--format", choices=["md", "html"], default="md")
    p_rep.add_argument("--out", type=pathlib.Path, default=None)

    p_vc = sub.add_parser("validate-contract", help="Validate SECTION_CONTRACT.json schema and invariants.")
    p_vc.add_argument("contract", type=pathlib.Path)

    p_ao = sub.add_parser("adapt-outline", help="Deterministically convert Stage 5 prose_outline.json (+ storyboard.json) into SECTION_CONTRACT.json.")
    p_ao.add_argument("outline", type=pathlib.Path)
    p_ao.add_argument("--storyboard", type=pathlib.Path, default=None)
    p_ao.add_argument("--handoff", type=pathlib.Path, default=None)
    p_ao.add_argument("--language", choices=["en", "vi"], default="en")
    p_ao.add_argument("-o", "--out", type=pathlib.Path, required=True)

    p_sync = sub.add_parser("sync", help="Verify SECTION_CONTRACT.json invariants across section files.")
    p_sync.add_argument("contract", type=pathlib.Path)
    p_sync.add_argument("sections", nargs="+", type=pathlib.Path)
    p_sync.add_argument("--strict-budget", action="store_true", help="Treat word_budget deviations as hard errors.")

    args = ap.parse_args()
    if args.cmd == "lint":
        if args.file is None and args.text is None:
            p_lint.error("Provide either a file path or --text.")
        target_text = args.text if args.text is not None else args.file.read_text(encoding="utf-8")
        bp_list = [p.strip() for p in args.banned_pronouns.split(",") if p.strip()] if args.banned_pronouns else None
        res = run_lint(
            target_text,
            allow_em_dash=args.allow_em_dash,
            max_em_dash=args.max_em_dash,
            skip_quoted=not args.no_skip_quoted,
            check_reuse=not args.no_reuse,
            academic=args.academic,
            banned_pronouns=bp_list,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "diff":
        gaps_obj = json.loads(args.gaps.read_text(encoding="utf-8")) if args.gaps is not None else None
        res = verify_diff(
            args.before.read_text(encoding="utf-8"),
            args.after.read_text(encoding="utf-8"),
            allow_modality_shift=args.allow_modality_shift,
            allow_grounded_evidence=args.allow_grounded_evidence,
            gaps_data=gaps_obj,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "telemetry":
        res = compute_telemetry(args.file.read_text(encoding="utf-8"))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "slots":
        res = extract_slots(args.file.read_text(encoding="utf-8"))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "candidates":
        if args.file is None and args.text is None:
            p_cand.error("Provide either a file path or --text.")
        target_text = args.text if args.text is not None else args.file.read_text(encoding="utf-8")
        res = extract_semantic_candidates(target_text)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "report":
        res = render_visual_diff(
            args.before.read_text(encoding="utf-8"),
            args.after.read_text(encoding="utf-8"),
            fmt=args.format,
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(res["rendered"], encoding="utf-8")
            print(json.dumps({"format": res["format"], "out": str(args.out), "deltas": res["deltas"]}, ensure_ascii=False, indent=2))
        else:
            print(res["rendered"])
        return 0
    if args.cmd == "validate-contract":
        contract_obj = json.loads(args.contract.read_text(encoding="utf-8"))
        res = validate_contract(contract_obj)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "adapt-outline":
        outline_obj = json.loads(args.outline.read_text(encoding="utf-8"))
        sb_obj = json.loads(args.storyboard.read_text(encoding="utf-8")) if args.storyboard is not None else None
        ho_obj = json.loads(args.handoff.read_text(encoding="utf-8")) if args.handoff is not None else None
        contract_obj = adapt_outline_to_contract(
            outline_obj,
            storyboard_data=sb_obj,
            handoff_data=ho_obj,
            language=args.language,
        )
        val_res = validate_contract(contract_obj)
        if not val_res["passed"]:
            print(json.dumps(val_res, ensure_ascii=False, indent=2))
            return 1
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(contract_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"passed": True, "sections": len(contract_obj["sections"]), "out": str(args.out)}, indent=2))
        return 0
    if args.cmd == "sync":
        contract_obj = json.loads(args.contract.read_text(encoding="utf-8"))
        sec_map = {p.stem: p.read_text(encoding="utf-8") for p in args.sections}
        res = verify_sync(contract_obj, sec_map, strict_budget=args.strict_budget)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["passed"] else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())

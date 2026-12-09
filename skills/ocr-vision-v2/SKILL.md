---
name: ocr-vision-v2
description: "Transcribe scanned PDFs, STEM papers, and Vietnamese books to Markdown with KaTeX math, figures, and checksums."
---

# OCR Vision v2

Transcribe scanned PDFs, research papers, and Vietnamese books into Unicode NFC Markdown with cropped diagram assets.

## 1. Execution Modes & Pipeline

- **Stage 0 — Pre-OCR PDF Triage & Agent Preflight (Mandatory before OCR):**
  1. *Deterministic Probe:* Probe 5 evenly spaced pages (`10%, 30%, 50%, 70%, 90%`) for NFC character density, encryption, page size/rotation, and TCVN3/VNI mojibake (reuse `book-corpus-ingestor/scripts/triage_and_normalize_book.py` or `pypdf`/`fitz`). Classify as `BORN_DIGITAL_PDF` (`>= 80%` sampled pages `>= 250` NFC chars, `0` mojibake → extract text directly, skip OCR), `SCANNED_PDF` (`< 20%` text → full OCR), or `HYBRID_MIXED_PDF` (OCR only scanned/mojibake page ranges).
  2. *Multi-Agent Visual Preflight:* Rasterize `3–5` representative pages (TOC, dense prose, tables/diagrams, noisy/skewed pages) and dispatch `1–2` lightweight preflight agents to check orientation/skew, double-page spreads needing split, watermarks/dark backgrounds, and route selection (`Datalab Chandra` API vs `two_page_worker` vision pool). Proceed to Stage 1–3 only after preflight reports `PASS`.
- **Optional Backend — Datalab Chandra OCR API:**
  - Local API keys are stored outside tracked docs at `~/.gemini/config/skills/ocr-vision-v2/.secrets/datalab_keys.json` (gitignored; never hardcode raw keys in `SKILL.md` or prompts). Rotate to the next key on HTTP `429` or quota exhaustion, and keep the same Stage 0 preflight + Stage 6 audit gates.
1. **Mode A: Direct Two-Page Pool (Default for Single Books)**
   - **Stage 1 (Rasterize)**: Run `rasterize_pages.py` (`<output_dir>/pages/page_0001.png` ... `page_NNNN.png`).
   - **Stage 2 (Plan)**: Run `plan_batching.py` to compute two-page worker pairs `[[1, 2], [3, 4], ...]`.
   - **Stage 3 (Transcribe)**: Dispatch `two_page_worker` waves (≤ 80 concurrent workers) writing `<output_dir>/page_results/page_NNNN.json`. Confirm all page JSONs exist before Stage 4.
   - **Stage 4 (Crop Assets)**: Run `crop_assets.py` to crop diagram PNGs into `<output_dir>/assets/`.
   - **Stage 5 (Stitch)**: Run `stitch_book.py` to repair cross-page seams, embed cropped images, write `chapters/chXX.md` and `<doc_slug>_full.md`, and verify `Missing pages: []`.
   - **Stage 6 (Audit)**: Run deterministic domain reconstruction checksums on structured boards or tables first (when a domain parser or checksum validator exists) and escalate only checksum mismatches to higher-tier vision models. Then dispatch a fresh `audit_verifier` subagent to sample 5 to 10 pages against rendered PNGs (verifying NFC diacritics, 100% closed-list & 1:1 math symbol parity per [`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md), and zero cropped-diagram label clipping) and write `<output_dir>/audit_report.md`.
2. **Mode B: Hierarchical Chapter-Orchestrated Pipeline (Multi-Hundred-Page Books)**
   - Same as Mode A except Stage 2 dispatches `ocr_scout` (`manifest.json`, with 20-page chunk Fallback if no TOC exists), Stage 3 dispatches `chapter_orchestrator` waves writing to `chapters/chXX/page_results/page_NNNN.json`, and Stage 5 runs `chapter_merger` per chapter before concatenating `<doc_slug>_full.md`.
3. **Mode C: Multi-Book Portfolio Queue** → Follow [`references/portfolio-supervisor.md`](references/portfolio-supervisor.md) (portfolio scouts, 80-worker ceiling, 5-minute watchdogs).
4. **Mode D: Short STEM Paper (1–50 pages)** → Follow [`references/single-page-stem-ocr.md`](references/single-page-stem-ocr.md) and [`references/page_ocr_worker_prompt.md`](references/page_ocr_worker_prompt.md) (`verify_transcription.py` + `merge_pages.py`).

## 2. Subagent Roles & Prompt Paths

Pass the exact `file:///` prompt path to each subagent:

| Subagent Role | Purpose | Model | Prompt Reference |
|---|---|---|---|
| `ocr_scout` | Scan TOC, map page offset, write `manifest.json` | `flash` | [`references/ocr_scout_prompt.md`](references/ocr_scout_prompt.md) |
| `chapter_orchestrator` | Manage chapter worker waves, crop assets, Tier-1 check | `inherit` | [`references/chapter_orchestrator_prompt.md`](references/chapter_orchestrator_prompt.md) |
| `two_page_worker` | Transcribe two consecutive pages verbatim (NFC), detect diagram boxes | `flash` | [`references/two_page_worker_prompt.md`](references/two_page_worker_prompt.md) |
| `chapter_merger` | Assemble chapter JSONs, repair seams, insert image links (Mode B) | `flash` | [`references/chapter_merger_prompt.md`](references/chapter_merger_prompt.md) |
| `audit_verifier` | Tier-2 quality auditor, sample 5–10 pages via `view_file` | `inherit` | [`references/audit_verifier_prompt.md`](references/audit_verifier_prompt.md) |

## 3. CLI Cheat Sheet (`scripts/`)

Let `<scripts>` be `"~/.gemini/config/skills/ocr-vision-v2/scripts"`.

```text
# 1. Render PDF pages to <output_dir>/pages/page_0001.png .. page_NNNN.png (1-indexed, exits 1 if encrypted)
python <scripts>/rasterize_pages.py <input_pdf> <output_dir> [--dpi <int>=300] [--max-dim <int>=4096]

# 2. Compute 2-page worker pairs and wave batches under worker ceiling
python <scripts>/plan_batching.py <input_pdf_or_folder> [--max-workers <int>=80] [--json <output_plan.json>]

# 3. Crop diagram bounding boxes into <output_dir>/assets/<filename>
python <scripts>/crop_assets.py --results-dir <output_dir>/page_results --pages-dir <output_dir>/pages --output-dir <output_dir>

# 4. Stitch page_NNNN.json files in order, repair seams, and write chapters/chXX.md + <doc_slug>_full.md
python <scripts>/stitch_book.py --results-dir <output_dir>/page_results --manifest <output_dir>/manifest.json --output-dir <output_dir> [--doc-slug <str>=book]
```

### Required `two_page_worker` Output Schema (`page_NNNN.json`)
Normalized `0-1000` coordinates `[ymin, xmin, ymax, xmax]` in `box_2d`:
```json
{
  "page": 42,
  "markdown": "Full Unicode NFC Vietnamese Markdown transcription...",
  "images": [{"filename": "page_0042_img_01.png", "box_2d": [180, 120, 640, 880], "caption": "Hình 12: Sơ đồ"}]
}
```

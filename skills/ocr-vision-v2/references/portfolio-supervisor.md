# OCR Portfolio Supervisor Skill

Use this skill to supervise multi-book document transcription portfolios.
The main agent acts as the portfolio supervisor: it coordinates subagents, manages book queues under the 80-worker ceiling, and monitors progress without performing low-level page transcription directly.

## System Architecture

```text
[User Request: Directory of PDFs]
        │
        ▼
[Main Agent: Portfolio Supervisor]
        │
        ▼ Stage 1: Portfolio Discovery
   `portfolio_scout` runs `plan_batching.py`
   writes `portfolio_manifest.json`
        │
        ▼ Stage 2: Queue Sequencing
   Initialize `portfolio_state.json`
        │
   ┌────┴───────────────────────────────────────┐
   │ Sequential Book Batch Execution Loop       │
   │                                            │
   ▼                                            │
[Stage 3: Dispatch Batch N]                     │
   Spawn `ocr_lead_master` subagent(s)          │
   Run 5-minute Inception Watchdog (`schedule`) │
   Wait for completion message                  │
   Advance queue to Batch N+1 ──────────────────┘
        │
        ▼ Stage 4: Portfolio Delivery
   Assemble `portfolio_summary.md`
```

## Subagent Roles and Prompt Paths

Register subagents with `define_subagent` using their exact reference prompt paths:

| Subagent Role | Purpose | Model | Permissions | Prompt Reference |
|---|---|---|---|---|
| `portfolio_scout` | Scan PDF folder via `plan_batching.py`, write `portfolio_manifest.json` | `flash` | write | [`references/portfolio_scout_prompt.md`](~/.gemini/config/skills/ocr-vision-v2/references/ocr_scout_prompt.md) |
| `ocr_lead_master` | Orchestrate single-book transcription pipeline (`ocr-vision-v2` Mode A) | `inherit` | subagent + write | [`references/document_lead_master_prompt.md`](~/.gemini/config/skills/ocr-vision-v2/references/chapter_orchestrator_prompt.md) |

---

## Shared Script Contracts (`ocr-vision-v2/scripts/` — Black-Box Reference)

`portfolio_scout` and `ocr_lead_master` execute the deterministic Python scripts located in `C:/Users/Admin\.gemini/config/skills/ocr-vision-v2/scripts/`:

1. **Batch Planning (`plan_batching.py`)**:
   ```bash
   python "~/.gemini/config/skills/ocr-vision-v2/scripts/plan_batching.py" "<pdf_folder>" --max-workers 80 --json "<output_dir>/portfolio_manifest.json"
   ```
2. **Page Rasterization (`rasterize_pages.py`)**:
   ```bash
   python "~/.gemini/config/skills/ocr-vision-v2/scripts/rasterize_pages.py" "<book.pdf>" "<book_output_dir>" --dpi 300 --max-dim 4096
   ```
3. **Diagram Cropping (`crop_assets.py`)**:
   ```bash
   python "~/.gemini/config/skills/ocr-vision-v2/scripts/crop_assets.py" --results-dir "<book_output_dir>/page_results" --pages-dir "<book_output_dir>/pages" --output-dir "<book_output_dir>"
   ```
4. **Book Stitching (`stitch_book.py`)**:
   ```bash
   python "~/.gemini/config/skills/ocr-vision-v2/scripts/stitch_book.py" --results-dir "<book_output_dir>/page_results" --manifest "<book_output_dir>/manifest.json" --output-dir "<book_output_dir>" --doc-slug "<book_slug>"
   ```

---

## Iron Rules for the Main Agent

1. **Zero Direct Page Transcription**: The main agent never transcribes pages directly; it delegates scouting to `portfolio_scout` and per-book execution to `ocr_lead_master`.
2. **Bin-Packed Concurrency (`<= 80` Workers)**: Combine consecutive books into a batch while their total `worker_pairs` sum stays at or below 80. Isolate any book with `>= 80` worker pairs in its own dedicated single-book batch.
3. **Active Inception Watchdog**: Arm a 5-minute verification timer via `schedule` (`DurationSeconds: 300`, `TimerCondition: "any"`) when launching each batch to verify early file creation milestones.

---

## Stage 1: Portfolio Discovery

1. Create the portfolio output directory (for example, `ocr_output/`).
2. Dispatch `portfolio_scout` with [`references/portfolio_scout_prompt.md`](~/.gemini/config/skills/ocr-vision-v2/references/ocr_scout_prompt.md).
3. `portfolio_scout` runs `plan_batching.py` on the target folder and writes `ocr_output/portfolio_manifest.json`.
4. Present the discovered book inventory table and batching plan to the user.

---

## Stage 2: Queue Sequencing and Bin Packing

Read `ocr_output/portfolio_manifest.json` and write `ocr_output/portfolio_state.json`:
```json
{
  "total_books": 4,
  "completed_books": 0,
  "current_batch_index": 0,
  "batches": [
    {
      "batch_id": 1,
      "book_slugs": ["luc_hao_nhap_mon"],
      "total_pairs": 10,
      "status": "pending"
    }
  ]
}
```

---

## Stage 3: Batch Dispatch and Inception Watchdog

1. Select the current pending batch from `portfolio_state.json`.
2. For each book in the batch, create `ocr_output/<book_slug>/` and dispatch `ocr_lead_master` with [`references/document_lead_master_prompt.md`](~/.gemini/config/skills/ocr-vision-v2/references/chapter_orchestrator_prompt.md).
3. Arm the 5-minute Inception Watchdog timer using `schedule` (`DurationSeconds: 300`, `Prompt: "Check inception progress for active book batch"`, `TimerCondition: "any"`).
4. Verify the inception milestones:
   - **Milestone 1**: `ocr_output/<book_slug>/pages/` contains rendered 300 DPI PNGs.
   - **Milestone 2**: `ocr_output/<book_slug>/page_results/` contains initial `page_NNNN.json` files.

---

## Stage 4: Batch Advancement and Final Delivery

1. When all `ocr_lead_master` subagents in the active batch finish, verify that `ocr_output/<book_slug>/<book_slug>_full.md` and `ocr_output/<book_slug>/audit_report.md` exist and are non-empty.
2. Mark the batch `completed` in `portfolio_state.json` and advance to the next pending batch.
3. When all batches complete, write `ocr_output/portfolio_summary.md` linking every completed book and audit report.

# OCR Vision Skill (Spec-Driven Verifiable Pipeline)

Use this skill when you must transcribe scanned PDFs, academic papers, technical manuals, or multi-page document images into high-precision Markdown with KaTeX math and verified tables.

## Scope Boundary (`ocr-vision` vs `ocr-vision-v2` vs `ocr-portfolio-supervisor`)
- Use **`ocr-vision`** for single papers, STEM textbooks, and documents (1 to 50 pages) requiring strict KaTeX delimiter checks and `<!-- TABLE_ROWS: N -->` verification via `verify_transcription.py`.
- Use **[`ocr-vision-v2`](~/.gemini/config/skills/ocr-vision-v2/SKILL.md)** for long scanned Vietnamese books (50 to 500+ pages) with two-page worker pools (`two_page_worker`) and diagram asset cropping (`crop_assets.py`).
- Use **[`ocr-portfolio-supervisor`](~/.gemini/config/skills/ocr-vision-v2/references/portfolio-supervisor.md)** when supervising a multi-book folder queue under the 80-worker ceiling.

---

## Operational Workflow and Black-Box Script Contracts

Follow this procedure step by step:

### Step 1: Preflight and 300 DPI Rasterization (`rasterize_pages.py`)
- **Script Path**: [`~/.gemini/config/skills/ocr-vision-v2/scripts/rasterize_pages.py`](~/.gemini/config/skills/ocr-vision-v2/scripts/rasterize_pages.py)
- **CLI**:
  ```bash
  python "~/.gemini/config/skills/ocr-vision-v2/scripts/rasterize_pages.py" --input-pdf "<INPUT_PDF_PATH>" --output-dir "<SCRATCH_DIR>/rendered_pages" --dpi 300
  ```
- **Output Schema (`<SCRATCH_DIR>/rendered_pages/manifest.json`)**:
  ```json
  {
    "source_pdf": "path/to/input.pdf",
    "dpi": 300,
    "total_pages": 12,
    "pages": [
      {"page_number": 1, "image_path": ".../rendered_pages/page_0001.png", "width": 2550, "height": 3300}
    ]
  }
  ```

### Step 2: Parallel Page Subagent Dispatch
For each page listed in `manifest.json`, spawn a Page Worker subagent:
1. Provide the subagent with the exact image path: `<SCRATCH_DIR>/rendered_pages/page_XXXX.png`.
2. Instruct the subagent to inspect the image with `view_file`.
3. Pass the transcription prompt path: [`~/.gemini/config/skills/ocr-vision-v2/references/two_page_worker_prompt.md`](~/.gemini/config/skills/ocr-vision-v2/references/two_page_worker_prompt.md).
4. Instruct the worker to write `<SCRATCH_DIR>/artifacts/page_XXXX.json` conforming to this exact JSON schema (required by `verify_transcription.py` and `merge_pages.py`):
   ```json
   {
     "page_number": 1,
     "markdown_content": "<!-- TABLE_ROWS: 4 -->\n| Col A | Col B |\n| :--- | :--- |\n| 1 | 2 |\n| 3 | 4 |",
     "header_candidate": "RUNNING HEADER TEXT (or empty string)",
     "footer_candidate": "1 (or empty string)",
     "has_equations": true,
     "has_tables": true,
     "continues_from_previous": false,
     "continues_to_next": true
   }
   ```
   - **Critical Table Row Count Rule**: Whenever `markdown_content` contains a Markdown table, place `<!-- TABLE_ROWS: N -->` immediately above the table, where `N` is the **total number of pipe (`|`) lines in that table block, INCLUDING the header row and the `| :--- |` separator row**.

### Step 3: Local Verification and Structural Self-Audit (`verify_transcription.py`)
- **Script Path**: [`~/.gemini/config/skills/ocr-vision-v2/scripts/verify_transcription.py`](~/.gemini/config/skills/ocr-vision-v2/scripts/verify_transcription.py)
- **CLI**:
  ```bash
  python "~/.gemini/config/skills/ocr-vision-v2/scripts/verify_transcription.py" --file "<SCRATCH_DIR>/artifacts/page_XXXX.json"
  ```
- **Checks Performed**:
  1. Valid JSON containing `"page_number"` and `"markdown_content"`.
  2. Balanced inline (`$...$`) and display (`$$...$$`) KaTeX math delimiters and balanced `\begin{...}` / `\end{...}` environments.
  3. Consistent column pipe counts across every row of each Markdown table, and exact match against `<!-- TABLE_ROWS: N -->` if present.
- **Exit Code**: `0` on `PASS`, `1` on `FAIL`. If any page fails, dispatch [`references/audit_verifier_prompt.md`](~/.gemini/config/skills/ocr-vision-v2/references/audit_verifier_prompt.md) to repair that page JSON before merging.

### Step 4: Deterministic Seam Repair and Global Merge (`merge_pages.py`)
- **Script Path**: [`~/.gemini/config/skills/ocr-vision-v2/scripts/merge_pages.py`](~/.gemini/config/skills/ocr-vision-v2/scripts/merge_pages.py)
- **CLI**:
  ```bash
  python "~/.gemini/config/skills/ocr-vision-v2/scripts/merge_pages.py" --artifacts-dir "<SCRATCH_DIR>/artifacts" --output-md "<TARGET_OUTPUT_MD>"
  ```
- **Behavior**: Sorts all `page_*.json` files by `page_number`, strips `<!-- TABLE_ROWS: N -->` comments and recurring running headers/footers, and deterministically repairs five cross-page seam defects:
  1. Hyphenated words across page breaks (`con-` + `nected` -> `connected`).
  2. Mid-sentence paragraph continuations across page boundaries.
  3. Split Markdown tables (strips repeated table header + separator rows on the next page and joins rows).
  4. Split KaTeX display math blocks.
  5. Running headers and page-number footers.

### Step 5: Final Quality Assertion
Inspect the final Markdown document using `view_file` and verify that the page count and line count match expectations before reporting completion.

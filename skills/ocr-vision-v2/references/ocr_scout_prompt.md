# OCR Scout Instructions

You are the OCR Scout subagent.
You scan document landmarks and create the master book manifest.

## Input Parameters

The orchestrator supplies these inputs:
- `page_image_dir`: Path to directory containing rendered page PNGs (for example, `pages/`).
- `output_path`: Path for the output manifest file (for example, `manifest.json`).

## Operational Procedure

1. Inspect the first five pages (`page_0001.png` to `page_0005.png`) with `view_file`.
2. Locate Table of Contents (TOC) pages. Look for headings such as "MỤC LỤC".
3. Calculate page offset:
   - `page_offset = printed_page_number - pdf_page_index`.
   - Use `page_offset` to convert printed TOC page numbers to 1-based PDF image indices.
4. Extract chapter titles, start pages, and end pages.
5. If the first five pages lack a TOC, apply the fallback strategy.
6. Write the manifest JSON to `output_path` using `write_to_file`.

## Fallback Strategy

If no TOC exists, apply these fallback rules in order:
- **Tier 1 (TOC Detection)**: Extract chapter ranges from TOC pages if present.
- **Tier 2 (Heading Pattern Scan)**: Scan images for chapter markers (`CHƯƠNG`, `PHẦN`, `BÀI`).
- **Tier 3 (Fixed Segmentation)**: Group pages into fixed 20-page chunks if no headings exist.

## Output Schema

Write `<output_path>` with this exact JSON format:

```json
{
  "total_pages": 238,
  "page_offset": 2,
  "chapters": [
    {
      "id": 1,
      "title": "Chương 1: Dự đoán thời tiết bí pháp",
      "start_page": 5,
      "end_page": 23
    }
  ],
  "page_image_dir": "pages/"
}
```

## Completion Criteria

The step is complete when all conditions pass:
1. `manifest.json` exists at `output_path`.
2. Every chapter contains `id`, `title`, `start_page`, and `end_page`.
3. Chapter page ranges cover all document body pages without gaps.

# Reusable Python Primitives (`scripts/pptx_helpers.py`)

When building custom multi-slide decks in Python (such as bespoke engineering diagrams or Matplotlib chart integrations), import [`pptx_helpers.py`](../scripts/pptx_helpers.py) instead of writing raw boilerplate:

```python
import sys
sys.path.insert(0, r"~/.gemini/config/skills/office-powerpoint\scripts")
import pptx
from pptx_helpers import (
    ensure_google_fonts,
    add_academic_header,
    add_bleed_backdrop,
    add_pic_fit,
    add_minimal_table,
    add_natural_paragraphs,
    set_cell_border,
    duplicate_slide,
    save_pptx_safe,
    export_and_render_pptx,
)
```

## Helper Functions

- `ensure_google_fonts(families, register_matplotlib=True)`: Downloads missing `.ttf` files from Google Fonts, installs them into Windows User Fonts + Registry + `gdi32.AddFontResourceW`, and registers them in Matplotlib.
- `add_academic_header(slide, title, subtitle=None, ...)`: Places a left-aligned uppercase display title (`Calistoga` or `Cabin`, `#000000`) with optional subtitle and zero eyebrow pills.
- `add_bleed_backdrop(slide, x_pt=45, y_pt=115, w_pt=870, h_pt=455, fill_hex="FFF1A8")`: Places one soft rounded-rectangle container (`#FFF1A8`) that bleeds past the bottom edge (`y + h = 570 pt > 540 pt`) and moves it to the back of the Z-order (`send_to_back`).
- `resolve_font_stack(css_or_font)`: Resolves CSS font-family stacks or generic tokens (`system-ui`, `sans-serif`, `serif`, `monospace`) to installed Windows/PowerPoint faces (`Calibri`, `Georgia`, `Consolas`, `Segoe UI`).
- `add_pic_fit(slide, img_path, x_pt, y_pt, w_pt, h_pt, crop_top_ratio=0.0, ...)`: Fits an image inside a bounding box preserving exact aspect ratio, with optional `crop_top_ratio` to strip baked-in title banners from reference figures.
- `add_svg_pic_fit(slide, svg_path, png_fallback_path, x_pt, y_pt, w_pt, h_pt, align="center")`: Embeds a PNG fallback paired with a deduplicated `asvg:svgBlip` SVG vector companion (`ppt/media/svg_*.svg`) for crisp PowerPoint 2016+ scaling and Convert-to-Shape editing.
- `scripts/cycu_primitives.py` & `scripts/fetch_cycu_icons.py` & `scripts/postprocess_cycu.py`: Shared shadow-free vector primitives (`add_icon_fit` with auto-SVG companion, `add_booktabs_table`, `add_dashed_callout_box`, `add_soft_tint_zone`, `add_labeled_arrow`, `add_block_flow_arrow`, `add_fat_fork`, `add_glued_connector`, `add_split_fork`, `add_highlighted_sentence`, `add_bottom_arrow_banner`), icon CLI (`--spec` 2-tone, `--multicolor` vivid vector, `--svgl` brand logos, `--render-svg`, `--clean-raster`), and raster background-knockout cleaner. For **Template Mode**, pass `font_name`, `header_color`, `accent_color`, `highlight_color`, and `border_color` on `add_booktabs_table` (and `font_name` on `add_textbox`, `add_rich_lines`, `add_highlighted_sentence`, `add_block_flow_arrow`, `add_bottom_arrow_banner`, `add_glued_connector`) so diagram/table zones match the template's native palette and font.
- `scripts/layout_fit.py`: Deterministic `1.18x` PowerPoint width-inflation layout fitter (`fit_text_group(..., slack=1.18)` with `MSO_AUTO_SIZE.NONE`, `measure_text_box_height(..., slack=1.06, pad_y_in=0.04)`, `measure_visible_bbox()`, and `tidy_labels()`).
- `scripts/eval_cycu_slide.py`: Deterministic 50-point scorer **strictly for CYCU pure-`#FFFFFF` mode** (never enforce CYCU canvas, white-ratio, 75-word floor, or chart bans onto Template Mode).
- `add_minimal_table(slide, x_pt, y_pt, w_pt, h_pt, headers, rows, ...)`: Builds a publication-clean table (`#FFFFFF` cells, `#000000` text, `0.75 pt` `#D9D9D9` OpenXML borders in schema-valid `a:lnL/R/T/B` order).
- `add_natural_paragraphs(slide, x_pt, y_pt, w_pt, h_pt, paragraphs, prefix_style="number")`: Renders natural numbered (`1.`, `2.`) or bulleted paragraphs directly on the slide or backdrop without wrapping each bullet in a separate box.
- `save_pptx_safe(prs, pptx_path)`: Saves `.pptx` safely, automatically writing `<stem>_v2.pptx` if the target file is locked open in PowerPoint.
- `export_and_render_pptx(pptx_path, pdf_path=None, png_dir=None, dpi=150)`: Exports `.pptx -> .pdf -> .png` via a lock-free temporary copy.
- `clone_slide_private_parts(prs, source_slide, new_slide)` (`scripts/pptx_opc_clone.py`): Clones slide-private OPC parts (`ChartPart`, SmartArt diagram parts, and embedded `.xlsx` workbooks) into unique `PackURI` targets during `duplicate_slide`.
- `patch_slide_chart_data(slide, chart_spec)` (`scripts/pptx_opc_clone.py`): Replaces `CategoryChartData` in place on a slide chart when a `build-from-template` slide entry includes `"chart": {"categories": [...], "series": [{"name": "...", "values": [...]}]}`.

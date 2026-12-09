# Scholarly Design, Restyling Safety & Two-Track QA

Detailed palettes, table styling, Vietnamese expansion rules, OpenXML restyling mechanics, and verification checks for `.pptx` decks.

## 1. Scholarly Palettes & Layout Restraint

- **Canvas & Typography**: Place deep institutional primary typography (Oxford/PKU Navy `#13294B`, Stanford Cardinal `#8C1515`, Pine `#1C3D32`) on a white or warm-paper canvas (`#FFFFFF` / `#FAF9F5`).
- **Surface & Accent Cap**: Use at most one warm neutral grouping surface (`#F2EDE4` / `#EFECE6`) and one colorblind-safe earthy accent (`#B24C24` / `#2F5D50`). Avoid cold SaaS pastels and full-width dark header banners.
- **No Decorative Chrome**: Never draw eyebrow capsules, bordered multi-card bento bullet grids, or horizontal/vertical decorative accent lines on text shapes or section dividers. Put one causal axis per bullet (`explain-before-shorten`, [`ste-writing`](../../ste-writing/SKILL.md)).
- **Text-to-Box Fill Balance**: Fit container height to text (or vertically center) so no box leaves `>25–30%` empty bottom void.
- **Minimalist Tables**: Use `#FFFFFF` cells, dark charcoal text, bold header row, and thin `#D9D9D9` borders.

## 2. Fidelity, Localization & Safe Restyling Mechanics

- **No Unrequested Chrome**: Preserve user labels verbatim (e.g., `arXiv:2608.30241`); never invent running footers, affiliations, or template-driven text unless asked (keep only source-backed citations and page numbers).
- **Vietnamese Text Expansion**: Budget 20–30% extra width/height for Vietnamese text expansion and normalize strings to Unicode NFC.
- **Banner & Backdrop Deletion Guard**: Before deleting any banner or backdrop shape, check its text frame — if it holds text, clear its fill and border instead of deleting the shape.
- **Unlabeled Media Verification**: Visually inspect extracted or unlabeled `ppt/media/*` assets (`read_file` or `pptx_tool.py inspect-deep --media-sheet <out.png>`) before re-inserting them.
- **Equation & Image XML Safety**: Strip `<mc:AlternateContent>` when replacing equation-backed text boxes; use `pptx_tool.py components graft` or `add_picture` to remap image `rId` relationships safely.
- **Cross-Turn Batch Patch Safety**: Copy the original `.pptx` to a distinct versioned filename (prevents Windows `WinError 32` locks when PowerPoint is open), close any resident `officecli` handle before external reads, and re-verify live slide count, titles, and shape structure before cross-turn patches — anchor by semantic text/role, never hardcoded `slides[i]` or `TextBox N`.

## 3. Mandatory Two-Track QA Checklist

Run on **every** final delivered variant:

1. **Schema Validation**: Run `pptx_tool.py validate <deck.pptx>`.
2. **Raster Render**: Run `pptx_tool.py render` and wait for completion notifications before reading PNGs.
3. **Full-Deck Vision Inspection (Stage 1 Blind Read-Back + Two-Track QA)**: Inspect **all slides (including unannotated ones)** via `read_file` **before** checking the storyboard/spec first (Stage 1 Blind Read-Back: verify perceived thesis, legible `>= 12 pt` numbers, flow topology, and `0` Blocker/Major defects), then verify across two axes:
   - **(a) Technical defects**: clipping, overlap, captions placed below figures, font consistency, and global rule propagation.
   - **(b) Aesthetic restraint**: text-to-box fill balance (`<=25–30%` bottom void), word density, and palette contrast.

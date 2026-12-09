---
name: office-powerpoint
description: "Inspect, validate, render, and create 16:9 PowerPoint (.pptx) decks via templates, Pandoc, or pptx_tool.py."
---

# Office PowerPoint

Read, validate, render, and build `.pptx` decks with curated templates ([`templates/CATALOG.md`](templates/CATALOG.md)), [`scripts/pptx_tool.py`](scripts/pptx_tool.py), `officecli`, and `pandoc`. Run [`slide-flow`](../slide-flow/SKILL.md) first for pre-build narrative planning and word budgets.

## 0. Hard Guards & Safe Editing

- **Pre-Build Storyboard & Full-Deck Constraint Scan**: Run [`slide-flow`](../slide-flow/SKILL.md) upfront and scan ALL source-deck `notes` and `comments` via `pptx_tool.py inspect-deep --json` before planning or editing so reviewer bans are never missed.
- **No Dark Defaults**: Never default to dark dashboard cards (`modern-slate`, `dark-navy`) for academic or engineering decks.
- **Vision-First Previews**: Run `templates gallery` / `components gallery` and inspect rendered PNGs or `montage.png` with `read_file` before picking layouts or palettes — never align aesthetics from hand-drawn schematic mockups.
- **Safe Native Editing**: Write edits to a **distinct versioned filename** (avoids Windows `WinError 32` locks) and `save && close` any resident `officecli` handle before external reads. Re-verify live slide count, titles, and shapes before cross-turn patches (anchor by semantic text/role, never `slides[i]` or `TextBox N`).
  - Whole-slide insertion: `components graft`.
  - Atomic edits: `officecli` or `pptx_helpers.py` — never hand-code synthetic bento cards, fake frames, or arbitrary shapes via `add_shape()`/`add_textbox()`, and never self-code Matplotlib/Python replacement charts for native charts (preserve original EMFs/charts or use `fetch_image_safe()` + Vision). In **Template Mode** diagram/table zones, you may use shared `fetch_cycu_icons.py` (`--multicolor`/`--svgl`/`--render-svg`), `add_svg_pic_fit` (`asvg:svgBlip`), `layout_fit.py`, parameterized `add_booktabs_table`, and [`cycu_primitives.py`](scripts/cycu_primitives.py) native flow/glued-connector helpers while **preserving the template's native palette and font** (do not force pure `#FFFFFF` canvas, `52–76%` white ratio, `>= 75` word floor, `add_bottom_arrow_banner`, or chart bans onto Template Mode — keep those strictly in [`professor-slide-craft`](../professor-slide-craft/SKILL.md)).
- **Context Guard**: Run `info` (or `inspect-deep` for speaker notes, comments, groups, `<mc:AlternateContent>`, `ppt/media/*` sheets) before `read --slides`.
- **Human-readable output filenames**: Name user-facing `.pptx` decks and output folders in natural Vietnamese or English with spaces and standard capitalization (e.g., `Bài thuyết trình Bảo vệ Đồ án.pptx`, `Architecture Review.pptx`); never use underscores (`_`) in deliverable filenames or folders, reserving ASCII `snake_case` strictly for internal scripts and build directories.

## 1. CLI Quick Index

`<tool>` = `"~/.gemini/config/skills/office-powerpoint\scripts\pptx_tool.py"` (`<tool> <cmd> --help` or `officecli help pptx` for flags).

- **Templates & Components**: `templates list|info|gallery`, `components list|gallery|add|graft`
- **Inspect & Read**: `info`, `inspect-deep`, `read`
- **Build, Audit & Render**: `build-from-template` (`clone-template`), `pandoc`, `create`, `template-audit`, `font-sync`, `validate`, `render`
- **Atomic XML/Shape Edits**: `officecli` (`open|get|query|add|set|move|swap|remove|add-part|raw-set|batch|save|close`)

## 2. Core Design, Fidelity & Mandatory QA

- **Scholarly Restraint & Voice Routing**: Use deep institutional primary typography on `#FFFFFF`/`#FAF9F5` with <=1 warm neutral surface and <=1 earthy accent; ban cold SaaS pastels, full-width dark header banners, eyebrow capsules, bento card grids, and decorative accent lines. Put one causal axis per bullet ([`ste-writing`](../ste-writing/SKILL.md) for English diagram tags/tables; [`prose`](../prose/SKILL.md) + [`vietnamese-rules.md`](../prose/references/vietnamese-rules.md) for titles, causal prose, and Vietnamese copy; use `U+2011` non-breaking hyphens so compound tokens never split mid-token) and fit boxes to leave `<=25–30%` empty bottom void.
- **Fidelity & Restyling**: Preserve user labels verbatim; never invent unrequested footers, affiliations, or chrome. Before deleting any banner/backdrop shape, check its text frame and clear fill/border instead if it holds text.
- **Two-Track QA (Every Final Variant)**: Run `validate`, wait for `render` completion notifications before reading PNGs, run **Stage 1 Blind Read-Back** (inspect rendered PNGs before checking storyboard/spec, enforcing `0` Blocker/Major defects), and Vision-inspect **all slides (including unannotated)** on both technical defects and aesthetic restraint.

## Look up the rest

- When choosing a curated academic template → [templates/CATALOG.md](templates/CATALOG.md)
- When picking scholarly hex palettes, styling tables, budgeting Vietnamese NFC expansion, stripping `<mc:AlternateContent>`, remapping image `rId`s, or checking the full QA rubric → [references/design-and-restyling.md](references/design-and-restyling.md)
- When you need full `pptx_tool.py` flags, component categories, or `officecli` batch JSON examples → [references/cli-reference.md](references/cli-reference.md)
- When scripting custom slides or charts in Python (`pptx_helpers.py` / `pptx_opc_clone.py`) → [references/python-helpers.md](references/python-helpers.md)
- When authoring Morph accordion transitions → [references/morph-accordion-choreography.md](references/morph-accordion-choreography.md)
- When checking cross-platform Scholarly Restraint palettes, Vietnamese engineering slide prose/unit rules, or Two-Track QA shared with Canva and defense packages → [scholarly-slide-standards.md](../slide-flow/references/scholarly-slide-standards.md)

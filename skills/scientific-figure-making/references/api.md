# API Reference (`scripts/q1_style.py` & `figures4papers` Conventions)

This document specifies the real Python helper functions in `scripts/q1_style.py` as well as the `figures4papers` demo conventions in [demos.md](demos.md).

---

## 1. Palettes & Dataclasses (`scripts/q1_style.py`)

- `SOPHIE_TW4_PALETTE`: 11-hue Tailwind v4 OKLCH dict (`blue`, `emerald`, `rose`, `amber`, `violet`, `cyan`, `slate`, `neutral`, `red`, `teal`, `indigo`), each mapping to `{"fill": 400-hex, "stroke": 600-hex, "dark": 700/800-hex, "bg": 50-hex}`.
- `NPG_PALETTE`: 10-hue Nature Publishing Group hex dict (`red`, `cyan`, `green`, `blue`, `orange`, `slate`, `mint`, `crimson`, `brown`, `ochre`).
- `ELSEVIER_PALETTE`: 7-hue Elsevier Q1 hex dict (`navy`, `teal`, `crimson`, `amber`, `purple`, `charcoal`, `grey`).
- `FIGURES4PAPERS_PALETTE`: Semantic color map (`blue_main`, `blue_secondary`, `green_1..3`, `red_1..2`, `red_strong`, `neutral`, `highlight`, `teal`, `violet`).
- `PALETTE`: Module-level alias of `FIGURES4PAPERS_PALETTE` matching [design-theory.md](design-theory.md) and [common-patterns.md](common-patterns.md).
- `DEFAULT_COLORS`: Ordered list of 9 `SOPHIE_TW4_PALETTE` `600`-stroke hex colors (`blue`, `emerald`, `rose`, `amber`, `violet`, `cyan`, `teal`, `indigo`, `slate`) for positional indexing.
- `PhaseBand(start: float, end: float, label: str)`: Frozen dataclass representing an operational regime or experimental phase along the x-axis.

---

## 2. Style, Layout & Export Functions (`scripts/q1_style.py`)

### `apply_q1_style(preset="sophie_tw4", font_size=10)`
Configures Matplotlib `rcParams` for `"sophie_tw4"`, `"nature_npg"`, `"elsevier_jece"`, or `"figures4papers"` (enforcing `xtick.labelsize >= 8.0` and `ytick.labelsize >= 8.0` across `nature_npg`, `elsevier_jece`, and `sophie_tw4`). Always enforces TrueType vector embedding (`pdf.fonttype = 42`, `ps.fonttype = 42`, `svg.fonttype = "none"`) and monospace fallbacks (`B612 Mono`, `JetBrains Mono`, `Consolas`, `DejaVu Sans Mono`).

### `set_perceptual_grouping(fig, group_axis="row", tight_gap=0.14, wide_gap=0.34)`
Adjusts `hspace` and `wspace` so multi-panel grids group perceptually along `"row"`, `"col"`, or `"balanced"`.

### `audit_layout(fig, tol_px=2.0, storyboard_path=None) -> dict[str, Any]`
Draws the canvas and detects screen-space bounding-box overlaps (`get_window_extent`) among visible titles, axis labels (`xlabel`, `ylabel`, `zlabel`), badges, annotations, legends, and cross-axis tick labels, plus optional `storyboard.json` `semantic_hue_map` checks. Returns `{"collision_count": int, "collisions": [...], "unit_warnings": [...], "badge_order_warnings": [...], "storyboard_warnings": [...]}`.

### `extract_figure_manifest(fig, pdf_path=None, png_path=None, figure_id=None, max_panels=4, max_panels_per_row=3, max_categories_per_panel=8, max_series_per_panel=4, max_label_chars_limit=28, min_font_pt=8.0, min_rendered_font_pt=6.5, target_latex_width_in=6.75, storyboard_path=None, source_ids=None, dpi=None) -> dict[str, Any]`
Extracts live renderer panel counts (excluding colorbars and `set_axis_off()` legend-only helper axes), data series counts (counting `imshow` `ax.images` and `pcolormesh` `QuadMesh` while ignoring decorative `label="_nolegend_"` lines/patches/collections), category counts (unwrapping `$` / `\mathdefault{...}` numeric ticks), font sizes, PNG IHDR dimensions, `Collision_Audit_Passed` (`collisions_detected == 0`), `Density_Budget_Passed` (`bool(passed)`), and `source_ids` provenance tags.

### `finalize_figure(fig, out_path, formats=("png", "pdf"), dpi=300, close=True, verify=True, transparent=False, storyboard_path=None, strict=False, figure_id=None, max_panels=4, max_panels_per_row=3, max_categories_per_panel=8, max_series_per_panel=4, max_label_chars_limit=28, min_font_pt=8.0, min_rendered_font_pt=6.5, target_latex_width_in=6.75, source_ids=None) -> list[Path]`
Runs `audit_layout(fig, storyboard_path=storyboard_path)` when `verify=True` or `strict=True`, exports high-DPI PNG + lossless TrueType vector PDF/SVG, writes `<stem>.manifest.json` and `figure_manifest.json`, and raises `ValueError` on collision or density-budget violations when `strict=True`.

### `save_q1(fig, out_path, *, strict=True, **kwargs) -> list[Path]` & `audit_and_save(fig, out_path, *, strict=True, **kwargs) -> list[Path]`
Strict wrappers around `finalize_figure(..., strict=strict, **kwargs)` enforcing collision and Q1 density-budget gates by default (`strict=True`). Pass `source_ids=["result.metric_key"]` or `storyboard_path="storyboard.json"` to bind Stage 4 figure manifests to Stage 3 provenance.

### `audit_manifest_file(manifest_path) -> dict[str, Any]`
Validates a `<stem>.manifest.json` or `figure_manifest.json` file on disk for required keys, `collisions_detected == 0`, empty `budget_violations`, `passed == True`, and positive `png_dimensions_px`.

---

## 3. High-Signal Plotting Primitives (`scripts/q1_style.py`)

### `plot_paired_series(ax, x, y, hue="blue", label=None, marker="o", linestyle="-", primary=True, markersize=None, alpha=0.95, zorder=3)`
Plots a line + marker series using `SOPHIE_TW4_PALETTE[hue]` (`400` marker fill paired with `600` line/edge stroke).

### `plot_scatter_with_fit(ax, x, y, hue="blue", emphasize="fit", fit_degree=1, label_samples="Samples", label_fit="Linear Fit")`
Plots scatter points with a polynomial fit using visual hierarchy toggling:
- `emphasize="fit"`: Mutes scatter points (`s=16, alpha=0.38, zorder=2`) and foregrounds the fit line (`lw=2.2, alpha=0.98, zorder=4`).
- `emphasize="samples"`: Foregrounds scatter points (`s=32, alpha=0.92, zorder=4`) and mutes the fit line (`lw=1.1, linestyle="--", alpha=0.55, zorder=2`).

### `pick_extremes(df, xcol, ycol, namecol)` & `label_extremes(ax, rows, xcol, ycol, text_fn, fontsize=8.5, ...)`
Selects the 4 axis-extreme rows (`min_x`, `max_x`, `min_y`, `max_y`) and labels them with leader lines, ringed markers, white text halos, and automatic vertical inward flip within 12% of the top/bottom y-axis span.

### `plot_paired_bars(ax, categories, series, labels, hues=("blue", "emerald", "rose", "violet", "amber"), ylabel=None, annotate=True, fmt="{:.2f}")`
Renders grouped bar charts with `400`-level interior fills, `600`-level borders, and optional bold value annotations.

### `add_phase_bands(ax, phases, show_labels=True, label_y=1.03)` & `add_panel_badge(ax, badge="(a)", loc="inside_tl")`
Draws alternating background regime bands with dashed vertical boundaries, and adds collision-free panel identifier badges (`(a)`, `(b)`, ...).

---

## 4. Conventions & Related Files

- Save script outputs under `figures/` (or the user-specified path); `finalize_figure` creates parent directories automatically.
- In batch or headless runs, set `matplotlib.use("Agg")` before importing `matplotlib.pyplot`.
- Related references: [SKILL.md](../SKILL.md), [q1-presets-and-sophie-tw4.md](q1-presets-and-sophie-tw4.md), [demos.md](demos.md), [common-patterns.md](common-patterns.md), [design-theory.md](design-theory.md), [tutorials.md](tutorials.md).

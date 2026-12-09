# Common Patterns for Publication Figures

These patterns are used across the repository for consistent, publication-ready figures. Apply them when building bar charts, multi-panel layouts, and print-safe graphics. Step-by-step flows that use many of these ideas are in [tutorials.md](tutorials.md); for chart types not covered there, use the closing section of that file and [demos.md](demos.md).

---

## Ultra-wide aspect for multi-metric panels

For 3-4 metrics or many categories in a single row, use a wide canvas so bars/labels don't crowd vertically.

- **Example:** `figsize=(8.2, 3.4)` to `(9.0, 3.6)` at `font_size=10` for Q1 double-column figures (`target_latex_width_in=6.75`, preserving `estimated_min_rendered_font_pt >= 6.5pt` under `save_q1(..., strict=True)`); legacy `figures4papers` banner canvases such as `figsize=(28, 6)` or `(45, 12)` require proportionally scaled `font_size >= 28-44pt`.
- **Rule:** Width often 2.4-3× height for multi-panel comparison rows; pass `label="_nolegend_"` on decorative reference lines, confidence ellipses, and background spans so `_count_panel_series` counts only true data series (`<= 4` per panel).
- **Why:** Lets the reader scan left-to-right without squinting; keeps y-axis and legend readable.

---

## Dedicated legend panel

When multiple curves or groups make the legend large, put it in its own subplot so it doesn't cover data.

- **Steps:**
  1. Create one extra subplot (e.g. last in the grid).
  2. Call `ax.set_axis_off()` on that axis.
  3. Build the legend on that axis (e.g. gather handles/labels from other axes and call `ax.legend(handles, labels)` there), or use a single legend that you place in the extra axis.
- **Result:** Data panels stay clean; legend is fully visible.

---

## Categorical bars without x-tick labels

When the x-axis is "method" or "condition" and the legend already identifies them, hide x ticks and rely on the legend/title.

- **Code:** `ax.set_xticks([])` or set tick labels to empty.
- **Use when:** Many methods across multiple metrics; names are in the legend or panel title.

---

## Dynamic y-axis scaling

Tighten y-limits to the relevant range so differences are visible instead of squashed.

- **Idea:** Use something like `data.min() - margin` to `data.max() + margin` (e.g. margin = small fraction of range or one std).
- **Avoid:** Fixed 0-100 when all values are in 85-95; use e.g. 80-100 instead.

---

## Bar edge and hatch for print-safe separation

Bars that differ only by fill can blur in grayscale. Use edges and optional hatching.

- **Edges:** `edgecolor='black'`, `linewidth=1.5`-`3` for clear separation.
- **Hatch:** Same color with different hatch (e.g. `'/'`, `'\\'`, `'.'`) for ablation or subgroups so they remain distinct in print.

---

## Semantic color mapping

Stick to the skill palette so "proposed vs baseline" is consistent across figures.

- **Blues:** Proposed method / key result.
- **Greens:** Improvements / positive variants.
- **Reds:** Baselines / contrasts / alternatives.
- **Neutral:** Reference or background categories.
- **Highlight:** Single callout only.

See [design-theory.md](design-theory.md) for the full palette and [api.md](api.md) for `PALETTE` and `DEFAULT_COLORS`.

## Related files

- [SKILL.md](../SKILL.md) — When to load this skill
- [api.md](api.md) — `PALETTE`, helpers, validation
- [demos.md](demos.md) — Real scripts mirroring these patterns
- [design-theory.md](design-theory.md) — Visual and color theory
- [tutorials.md](tutorials.md) — Walkthroughs that apply these patterns

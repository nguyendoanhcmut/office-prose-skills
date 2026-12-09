# Tutorials: End-to-End Publication Figures

Import the helpers from `scripts/q1_style.py` as specified in [api.md](api.md) (`apply_q1_style`, `plot_paired_bars`, `plot_paired_series`, `plot_scatter_with_fit`, `set_perceptual_grouping`, `add_panel_badge`, `finalize_figure`, and palettes `SOPHIE_TW4_PALETTE`, `NPG_PALETTE`, `ELSEVIER_PALETTE`, `FIGURES4PAPERS_PALETTE`). For additional real-world scripts that follow the `figures4papers` house style, see [demos.md](demos.md) (links to the [figures4papers](https://github.com/ChenLiu-1996/figures4papers) `figure_*` folders).

If venue, approximate dimensions, or export formats are missing and they would change layout or DPI, ask before locking choices. For unattended scripts, set a non-interactive matplotlib backend (for example `matplotlib.use("Agg")`) before importing `pyplot`. Finish with `finalize_figure` as in [api.md](api.md).

---

## Tutorial 1: Grouped bar chart

**Goal:** One grouped bar chart: several series compared on the same categorical x-axis (metrics, conditions, tasks, or similar), optional value annotations, and export via `finalize_figure`.

**Checklist:**

- [ ] Load or define data: shared category list for the x-axis; one numeric array per series (each aligned with those categories); legend label per series.
- [ ] Call `apply_q1_style(preset="sophie_tw4", font_size=10)` (or `preset="figures4papers", font_size=24` for a large bold panel).
- [ ] Create figure and one axis; widen `figsize` when there are many categories so ticks and labels stay readable.
- [ ] Call `plot_paired_bars(ax, categories, series, labels, hues=("blue", "emerald", "rose"), ylabel="...", annotate=True)` per [api.md](api.md).
- [ ] Set y-limits to a range that fits the data (tighten when values sit in a narrow band).
- [ ] Call `finalize_figure(fig, "output/comparison", formats=("png", "pdf"), dpi=300)`.

**Example flow** (`scripts/q1_style.py` per [api.md](api.md)):

```python
import matplotlib.pyplot as plt
from q1_style import apply_q1_style, plot_paired_bars, save_q1

apply_q1_style(preset="sophie_tw4", font_size=10)
fig, ax = plt.subplots(figsize=(7.2, 3.6))

categories = ["Metric A", "Metric B", "Metric C", "Metric D"]  # length K
series = [  # one list per series, each length K
    [0.92, 0.88, 0.85, 0.90],
    [0.85, 0.82, 0.88, 0.84],
    [0.78, 0.80, 0.82, 0.79],
]
labels = ["Ours", "Baseline X", "Baseline Y"]  # same length as series
plot_paired_bars(
    ax, categories, series, labels,
    hues=("blue", "emerald", "rose"),
    ylabel="Score (ratio)",
    annotate=True,
)
ax.set_ylim(0.7, 1.02)
save_q1(
    fig, "output/method_comparison",
    formats=("png", "pdf"), dpi=300, strict=True,
    source_ids=["result.method_comparison"],
)
```

---

## Tutorial 2: Multi-panel trend with shared legend

**Goal:** Two trend panels (e.g. train and validation curves) and a third panel used only for the legend.

**Checklist:**

- [ ] Apply style with `apply_q1_style`; create 1×3 subplots and configure spacing via `set_perceptual_grouping`.
- [ ] Plot trends on the first axes using `plot_paired_series`; collect legend handles/labels from one of them.
- [ ] On the last axis, call `ax.set_axis_off()` and add a legend using the collected handles/labels.
- [ ] Set y-limits, axis labels, and titles on data panels.
- [ ] Call `finalize_figure`.

**Example flow** (`scripts/q1_style.py` per [api.md](api.md)):

```python
import numpy as np
import matplotlib.pyplot as plt
from q1_style import apply_q1_style, set_perceptual_grouping, plot_paired_series, save_q1

apply_q1_style(preset="sophie_tw4", font_size=10)
fig, axes = plt.subplots(1, 3, figsize=(8.2, 3.4))
set_perceptual_grouping(fig, group_axis="row", tight_gap=0.28, wide_gap=0.32)

x = np.linspace(0, 10, 25)
y1 = 0.5 + 0.4 * (1 - np.exp(-x / 3))
y2 = 0.45 + 0.35 * (1 - np.exp(-x / 4))

plot_paired_series(axes[0], x, y1, hue="blue", label="Model A", marker="o", primary=True)
plot_paired_series(axes[0], x, y2, hue="rose", label="Model B", marker="s", primary=False)
axes[0].set_xlabel("Step (k)")
axes[0].set_ylabel("Loss (CE)")
axes[0].set_title("Training")

plot_paired_series(axes[1], x, y1 * 1.1, hue="blue", label="Model A", marker="o", primary=True)
plot_paired_series(axes[1], x, y2 * 1.05, hue="rose", label="Model B", marker="s", primary=False)
axes[1].set_xlabel("Step (k)")
axes[1].set_ylabel("Loss (CE)")
axes[1].set_title("Validation")

# Legend-only panel (automatically excluded from n_panels by set_axis_off())
handles, labels = axes[0].get_legend_handles_labels()
axes[2].set_axis_off()
axes[2].legend(handles, labels, loc="center")

save_q1(
    fig, "output/trends",
    formats=("png", "pdf"), dpi=300, strict=True,
    source_ids=["result.training_trends"],
)
```

---

## Tutorial 3: Heatmap with labels and colorbar

**Goal:** A correlation or score matrix with row/column labels and a colorbar.

**Checklist:**

- [ ] Apply style with `apply_q1_style`; create one axis.
- [ ] Prepare 2D matrix and optional x_labels, y_labels.
- [ ] Render heatmap with `ax.imshow` and `fig.colorbar` (or `plot_mantel_network_heatmap` from `scripts/q1_mbr_env_plots.py`).
- [ ] Call `finalize_figure`.

**Example flow** (`scripts/q1_style.py` per [api.md](api.md)):

```python
import numpy as np
import matplotlib.pyplot as plt
from q1_style import apply_q1_style, save_q1

apply_q1_style(preset="sophie_tw4", font_size=10)
fig, ax = plt.subplots(figsize=(6.2, 4.8))
np.random.seed(42)
matrix = np.random.rand(5, 5)
matrix = (matrix + matrix.T) / 2  # symmetric
labels = [f"F{i+1}" for i in range(5)]

im = ax.imshow(matrix, cmap="magma", vmin=0.0, vmax=1.0)
ax.set_xticks(range(len(labels)), labels=labels)
ax.set_yticks(range(len(labels)), labels=labels)
fig.colorbar(im, ax=ax, label="Correlation (r)")

save_q1(
    fig, "output/heatmap",
    formats=("png", "pdf"), dpi=300, strict=True,
    source_ids=["result.feature_correlation"],
)
```

---

## Chart types beyond these walkthroughs

These tutorials cover grouped bars, multi-panel trends with a legend column, and heatmaps. For other house-style figures, open the closest match in [demos.md](demos.md), then align constants and `finalize_figure` with [api.md](api.md) and typography or export rules in [design-theory.md](design-theory.md).

- **Radar or polar comparisons:** `figure_VIGIL` (for example `plot_comparison_radar.py`).
- **Comparison or post-training line panels:** `figure_VIGIL`, `figure_ophthal_review`, or `figure_Cflows`, depending on layout.
- **Scatter-heavy or schematic panels:** `figure_Dispersion` and `figure_VIGIL` concept plots are good starting points.
- **Bar-style quantitative comparisons:** `figure_CellSpliceNet`, `figure_ImmunoStruct`, and `figure_Brainteaser`.
- **Heatmap-focused examples:** `figure_RNAGenScape`.

For more layout ideas (ultra-wide panels, legend-only axes, print-safe bars), see [common-patterns.md](common-patterns.md).

## Related files

- [SKILL.md](../SKILL.md) — When to load this skill
- [api.md](api.md) — API this tutorial assumes
- [demos.md](demos.md) — Production scripts in figures4papers
- [common-patterns.md](common-patterns.md) — Layout and print-safe details
- [design-theory.md](design-theory.md) — Why the style choices exist

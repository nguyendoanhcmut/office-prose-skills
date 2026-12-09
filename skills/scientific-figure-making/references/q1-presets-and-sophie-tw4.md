# Q1 Presets, Sophie L. Wang Tailwind v4 OKLCH System & ML Diagnostics

This guide explains how to choose the right Q1 visual preset and how to use `scripts/q1_style.py`, `scripts/q1_ml_diagnostics.py`, and `scripts/paperbanana_critic.py` for experimental and machine learning manuscripts.

---

## 1. Decision Matrix: Which Style Should You Use?

| Target Venue / Figure Type | Recommended Preset | Why It Works Best |
|---|---|---|
| **Multi-panel time-series, ablations, grouped bars, ML curves** (*Nature Portfolio*, *Water Research*, *ES&T*, *ICLR/NeurIPS*) | `sophie_tw4` (**Recommended Default**) | Uses Tailwind v4 OKLCH `400`-level marker/bar fills paired with `600`-level line/border strokes across 11 semantic hues. Points remain distinct from trend lines in both digital and print views. |
| **Compact single-column or double-column physical/chemical figures** (*Nature Water*, *Nature Communications*) | `nature_npg` | Uses `SciencePlots` (`["science", "nature", "no-latex"]`) with inward ticks and the classic Nature Publishing Group (NPG) palette. |
| **Traditional environmental & chemical engineering journals** (*Water Research*, *JECE*, *Bioresource Technology*) | `elsevier_jece` | Uses 4-sided boxed frames, outward ticks, high-contrast dark strokes, and open/filled marker pairs that survive black-and-white photocopy reproduction. |
| **Dense ML diagnostic grids (Polar Rose + Error-Cone Parity + Violin + Taylor + Conformal PI + SHAP + 2D PDP)** (*JWPE 2026* & *Water* M047 style) | `sophie_tw4` + `q1_ml_diagnostics.py` | Combines clean `400/600` scatter/bar panels with continuous colormaps (`coolwarm` for residuals and SHAP; `viridis` for 2D PDP) and monospace statistics cards (`B612 Mono` / `JetBrains Mono` / `Consolas`). |

---

## 2. Sophie L. Wang's Visual Rules Encoded in `q1_style.py`

1. **11-Hue Tailwind v4 OKLCH `400`-Fill / `600`-Stroke Pairing (`SOPHIE_TW4_PALETTE`):**
   - Pair `fill` (`400` shade) with `stroke` (`600` shade), `dark` (`700/800` shade for text annotations), and `bg` (`50` shade for callout boxes):
     - `blue`: `{"fill": "#60A5FA", "stroke": "#2563EB", "dark": "#1D4ED8", "bg": "#EFF6FF"}` (Primary / proposed method)
     - `emerald`: `{"fill": "#34D399", "stroke": "#059669", "dark": "#047857", "bg": "#ECFDF5"}` (Positive efficiency / nutrient removal)
     - `rose`: `{"fill": "#FB7185", "stroke": "#E11D48", "dark": "#BE123C", "bg": "#FFF1F2"}` (Fouling stress / shock / highlight contrast)
     - `amber`: `{"fill": "#FBBF24", "stroke": "#D97706", "dark": "#B45309", "bg": "#FFFBEB"}` (Auxiliary operating regime)
     - `violet`: `{"fill": "#A78BFA", "stroke": "#7C3AED", "dark": "#6D28D9", "bg": "#F5F3FF"}` (Secondary ML architecture)
     - `cyan`: `{"fill": "#22D3EE", "stroke": "#0891B2", "dark": "#0E7490", "bg": "#ECFEFF"}` (Hydraulic / permeate flux metric)
     - `slate`: `{"fill": "#94A3B8", "stroke": "#475569", "dark": "#1E293B", "bg": "#F8FAFC"}` (Influent baseline / reference)
     - `neutral`: `{"fill": "#A3A3A3", "stroke": "#525252", "dark": "#262626", "bg": "#FAFAFA"}` (Unbiased control / ablation baseline)
     - `red`: `{"fill": "#F87171", "stroke": "#DC2626", "dark": "#991B1B", "bg": "#FEF2F2"}` (Critical threshold / failure bound)
     - `teal`: `{"fill": "#2DD4BF", "stroke": "#0D9488", "dark": "#115E59", "bg": "#F0FDFA"}` (Phosphorus / secondary biological target)
     - `indigo`: `{"fill": "#818CF8", "stroke": "#4F46E5", "dark": "#3730A3", "bg": "#EEF2FF"}` (Deep ensemble / hybrid model family)

2. **Visual Hierarchy Toggle (`plot_scatter_with_fit`):**
   - `emphasize="fit"`: Mutes noisy individual scatter observations (`s=16, alpha=0.38, zorder=2`) and foregrounds the polynomial fit curve (`lw=2.2, alpha=0.98, zorder=4`).
   - `emphasize="samples"`: Foregrounds individual measured samples (`s=32, alpha=0.92, zorder=4` with 400-fill/600-stroke) and mutes the fit curve (`lw=1.1, linestyle="--", alpha=0.55, zorder=2`).

3. **Perceptual Grouping via Whitespace (`set_perceptual_grouping`):**
   - Readers group panels along whichever gap (`hspace` vs. `wspace`) is smaller.
   - Use `group_axis="col"` (`hspace=0.14, wspace=0.34`) when stacking shared-time-axis panels vertically.
   - Use `group_axis="row"` (`wspace=0.14, hspace=0.34`) when comparing across columns inside each row.

4. **Automated Screen-Space Collision Auditing (`audit_layout` & `finalize_figure`):**
   - `audit_layout(fig, tol_px=2.0)` draws the canvas, inspects `artist.get_window_extent(renderer)` across visible titles, axis labels, panel badges, callout boxes, legends, and cross-axis tick labels, and reports any pairwise bounding-box overlap.
   - `finalize_figure(..., verify=True)` runs `audit_layout(fig)` automatically before exporting 300 DPI PNG and lossless vector PDF (`pdf.fonttype = 42`, `svg.fonttype = "none"`).

---

## 3. Q1 ML Diagnostics & Archetypes (`scripts/q1_ml_diagnostics.py`)

| Function | Purpose |
|---|---|
| `filter_true_measurements(df, col, diff_tol=1e-9, clip_quantiles=(0.0, 0.99))` | Drops forward-filled (`ffill`) flat-line duplicates (`s.diff().abs() <= diff_tol`) and extreme data-entry spikes so ML diagnostics evaluate only authentic lab measurement days. |
| `detect_linear_interpolation_ramps(df, col, group_col=None, time_col=None, second_diff_tol=1e-6, min_run_length=3)` | Audits whether a target/feature contains synthetic linear interpolation ramps ($\Delta^2 y_t \approx 0$, low distinct $\Delta y_t$ count, or $>75\%$ between-group variance share). |
| `build_calendar_aligned_lags(df, time_col, value_cols, group_col=None, step=1)` | Builds exact calendar-aligned $(t, t+\text{step})$ pairs via self-merge instead of row-wise `.shift(1)` across gappy time series. |
| `audit_spurious_mean_reversion(df, time_col, target_col, covariate_cols=(), group_col=None, step=1)` | Runs Monte Carlo observation-noise sensitivity on $\Delta y_t = y_{t+1} - y_t$ regressed on $y_t$ to quantify negative-slope bias from shared measurement noise. |
| `draw_polar_rose(ax, model_names, values_matrix, center_title, colors=None)` | Renders Jeon et al. (JWPE 2026) Panel (A) multi-target polar grouped bar chart with a central white donut badge. |
| `plot_parity_error_cones(ax, y_actual, y_pred, title, unit="mg/L", cones=(0.10, 0.20), show_banner=True)` | Renders Panel (B) parity scatter with $\pm 10\%$ and $\pm 20\%$ error cones and a bottom metrics banner. |
| `plot_hybrid_error_violin(ax, residuals, title, unit="mg/L", cmap="coolwarm", show_stats_card=True)` | Renders Panel (D) violin + boxplot + color-mapped beeswarm + monospace statistics card (`Mean`, `Std`, `Median`, `IQR`, `Skewness`). |
| `plot_3d_error_v_funnel(ax3d, ax_res, y_actual, y_pred, title, unit="mg/L")` | Renders Panel (C) 3D $|e|$ V-funnel scatter paired with a 2D $\pm 1\sigma / \pm 2\sigma$ residual trend plot. |
| `plot_taylor_diagram(ax_polar, model_stats, ref_label="Observed Reference")` | First-quadrant polar Taylor diagram displaying correlation $R$, normalized standard deviation, and centered RMSE isolines. |
| `plot_conformal_pi_timeseries(ax, t, y_actual, y_mean, y_lo, y_hi, shock_mask=None, unit="mg/L", title="")` | 90% conformal/ensemble prediction interval band with regime shock diamonds. |
| `plot_local_waterfall(ax, base_val, contributions, unit="mg/L", title="")` | Horizontal local attribution waterfall from baseline $E[f(X)]$ to final prediction $f(x)$. |
| `plot_pareto_frontier_2d(ax, x_vals, y_vals, xlabel="", ylabel="", knee_label=None, title="")` | 2D multi-objective Pareto frontier highlighting the optimal knee setpoint. |
| `plot_pca_biplot_ellipses(ax, scores_2d, group_labels, loadings_2d=None, feature_names=None)` | 2D PCA score biplot with 95% confidence ellipses and feature loading vectors. |
| `plot_ecdf_exceedance(ax, series_dict, threshold_val=None, threshold_label="Discharge Limit")` | Empirical CDF step curves with P50/P90 reliability markers and discharge threshold line. |
| `plot_parallel_regime_coordinates(ax, regime_names, axis_names, norm_matrix)` | Normalized `[0, 1]` multi-axis parallel coordinates comparing operational regimes. |
| `plot_mass_balance_alluvial(ax, influent_total=100.0, fractions=...)` | Cubic-Bezier alluvial mass-balance flow ribbons from influent source to fate sinks. |

### 3b. MBR & Environmental Engineering Primitives (`scripts/q1_mbr_env_plots.py`)

| Function | Purpose |
|---|---|
| `compute_mantel_links(df, guild_cols, env_cols, n_perms=499)` | Computes real Mantel correlation $r$ and permutation $p$-values from multi-zone Euclidean distance matrices. |
| `plot_mantel_network_heatmap(ax, df_env, env_cols, env_labels, guild_specs)` | Python implementation of R's `linkET`: upper-right Pearson correlation matrix coupled with left-side curved Bezier Mantel hubs. |
| `plot_eem_5region_contour(ax, ex=None, em=None, Z=None, pn_ps_ratio=2.85, humic_reduction_pct=41.0)` | 3D Excitation-Emission Matrix (EEM) contour map with Chen's 5-region (`I-V`) foulant integration boxes. |
| `plot_tmp_fouling_ris(ax, df_real=None, resistances=None)` | 3-stage TMP fouling jump kinetics ($d\text{TMP}/dt$) with measured TMP points and inset Darcy Resistance-in-Series ($R_m, R_p, R_c$). |
| `plot_ternary_foulant_simplex(ax, smp_abc=None, eps_abc=None)` | Barycentric ternary simplex (`PN : PS : HA = 100%`) comparing Bulk Sludge SMP vs. Cake Layer EPS. |

---

## 4. PaperBanana-Interact Multi-Turn Protocol (`scripts/paperbanana_critic.py`)

Encodes the mechanisms from Wu et al. (`arXiv:2608.30241`):
- **Figure Mode (`--figure-mode`):** `code_data_plot` (default) or `generative_conceptual` (automatically adds `R0_ai_disclosure` as a `Critical` requirement per Appendix A).
- **Structured Summarizer Memory (`compact_memory_Mt`):** Records `context_diagram` (`depiction`, `delta_from_previous`, `accepted_elements_to_preserve`) and `context_user_turn` (`target_location`, `visual_defect`, `required_fix`).
- **Intra-Turn Iteration Awareness (`--tau`):**
  - `--tau 1` (Listing 5): `critique_mode = "tau_1_prioritize_latest_turn"` prioritizes latest turn $t$ while assuming unmentioned prior turns remain satisfied.
  - `--tau 2+` (Listing 6): `critique_mode = "tau_gt_1_equal_weight_all_turns"` audits all turns and source context with equal priority because the user has not yet seen revision `[Diagram t.{tau-1}]`.
- **Positive-Specific Refiner Verification (`--verify-critique`):** Treats negative phrases (`do not`, `don't`, `avoid`, `without`, `never`, `no <word>`, `remove`) in `revised_description` as hard errors unless `--allow-negations` is passed, and requires at least one concrete quantitative/visual anchor (number, coordinate, hex color `#...`, or unit `pt`/`px`/`mm`/`inch`).
- **Anti-Forgetting Metrics (`--update-status` & `--metrics`):** Tracks `status_by_turn` on every requirement and computes `req_satisfaction_rate` (`Req`), `per_turn_satisfaction_rate` (`Req_pt`), and `forgetting_rate` (`Forget`).

---

## 5. Quick Start Code Pattern

```python
import sys
sys.path.insert(0, r"~/.gemini/config/skills/scientific-figure-making\scripts")
from q1_style import (
    PhaseBand,
    add_panel_badge,
    add_phase_bands,
    apply_q1_style,
    plot_paired_series,
    plot_scatter_with_fit,
    save_q1,
    set_perceptual_grouping,
)
import matplotlib.pyplot as plt

apply_q1_style("sophie_tw4", font_size=10)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.6))
set_perceptual_grouping(fig, group_axis="row", tight_gap=0.26, wide_gap=0.28)

phases = [
    PhaseBand(0, 29, "20 d SRT"),
    PhaseBand(29, 98, "10 d SRT"),
]
add_phase_bands(ax1, phases, show_labels=True)
plot_paired_series(ax1, days, cod_removal, hue="emerald", label="COD Removal (%)", primary=True)
ax1.set_xlabel("Operating time (day)", fontweight="bold")
ax1.set_ylabel("COD removal (%)", fontweight="bold")
add_panel_badge(ax1, "(a)")

plot_scatter_with_fit(ax2, olr, tn_eff, hue="indigo", emphasize="fit")
ax2.set_xlabel("OLR (kg COD/m³·d)", fontweight="bold")
ax2.set_ylabel("Effluent TN (mg/L)", fontweight="bold")
add_panel_badge(ax2, "(b)")

# Runs audit_layout(fig), writes <stem>.manifest.json, and enforces strict=True
save_q1(
    fig,
    "figures/fig1_performance",
    formats=("png", "pdf"),
    dpi=300,
    verify=True,
    strict=True,
    source_ids=["result.frmbr_performance"],
)
```

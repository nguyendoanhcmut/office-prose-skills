---
name: scientific-figure-making
description: "Q1 scientific figure hub: Python matplotlib, R ggplot2, editable Origin/OriginPro .opju, XPS/XRD/spectroscopy via editaplot."
---

# Scientific Figure Making

Create publication-ready figures via Python (`scripts/q1_style.py`, `scripts/q1_ml_diagnostics.py`, `scripts/q1_mbr_env_plots.py`, `scripts/paperbanana_critic.py`), R (`scripts/q1_style.R` with `ggplot2` + `patchwork` + `ragg` + `svglite`), or editable Origin/OriginPro (`.opju` via `editaplot`). Open `references/` files on demand.

## Engine Routing (R vs. Python vs. Origin)

- **Prefer R (`scripts/q1_style.R`)** for statistical comparisons (boxplot/violin/raincloud with `ggdist`/`ggpubr`/`ggprism` p-values), mixed-effects/regression/forest plots, multi-panel `patchwork` composites, `ComplexHeatmap`/`circlize`, ordination/Mantel (`vegan`), and rich inline-styled labels (`ggtext` + `ggrepel`). Run via `Rscript` and inspect the exported 300-DPI PNG directly.
- **Prefer Python (`scripts/q1_style.py` + diagnostic modules)** for ML/MBR specialized primitives already implemented (`SHAP`, `Taylor`, `Pareto`, `EEM` contours, `TMP` fouling RIS, `ternary`, `audit_layout()` bounding-box collision checks).
- **Prefer Origin / OriginPro (`.opju`)** — route to [editaplot](../editaplot/SKILL.md) for editable `.opju` project figures, beginner "drop in a local CSV/TXT/XLS/XLSX and draw it" requests, spectroscopy/materials charts (XPS, XRD, XAS, PL/TRPL, DSC, NMR, FTIR/IR, UV-Vis, electrochemistry), Chinese scientific palettes, or OPJU/PNG/PDF/TIF readback verification. `editaplot` is a hidden specialist leaf and must be read in full before running `editaplot.cmd` on physical Windows 10/11 x64 with local Origin/OriginPro 2021+ (unsupported on macOS/Linux/WSL/VMs).

## Scope, Stage 4 Handoff & Hybrid Vector Rule

- **Use for**: Q1 publication figures (`sophie_tw4` Tailwind v4 OKLCH 400-fill/600-stroke, `nature_npg`, `elsevier_jece`, `figures4papers`), ML/process diagnostic composites, hybrid vector sub-panels, and PaperBanana-Interact multi-turn refinement.
- **Skip for**: Editable Microsoft Office deliverables (`.docx`, `.xlsx`, `.pptx`), course lab reports, and standard engineering charts or process diagrams (build quantitative charts natively in Excel `ChartObject`s and flowsheets/diagrams in Word/PowerPoint `Shapes`, Draw.io `.drawio`, or Excalidraw, then embed them into Office; never draw those with Python `matplotlib`/`seaborn`/`Pillow`). Also skip interactive web plots (Plotly/Altair/Bokeh), quick EDA, non-quantitative diagrams, or pre-experiment storyboarding (run [`paper-storyboard`](~/.gemini/config/skills/paper-storyboard/SKILL.md) first). Reserve this skill for publication-grade Q1 statistical/diagnostic figures (`SHAP`, `Taylor`, `Pareto`, `EEM` contours, LaTeX PDF/SVG) that native Office/diagram tools cannot build.
- **Stage 4 Contract & Quantitative Rigor**: With `storyboard.json`, lock series colors to `semantic_hue_map` and order panels causally (`(a) -> (b) -> (c)`). Put explicit units on every axis/callout, separate sample count $m$ from aggregation axes $(m, H, W)$, cross-check implied secondary quantities, anchor `%` deltas to the same-state baseline denominator ([`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md)), and preserve user labels unless asked to shorten (keep concrete mechanisms/units per [`ste-writing`](~/.gemini/config/skills/ste-writing/SKILL.md)).
- **Hybrid Vector Sub-Panels & 300-DPI Audit**: Render with `apply_q1_style()` (`svg.fonttype = "none"`, `pdf.fonttype = 42` for live text), export via `save_q1(..., strict=True)` / `finalize_figure(..., formats=("svg", "pdf", "png"), transparent=True, verify=True, strict=True)` (which runs `extract_figure_manifest()` to emit `<stem>.manifest.json` and `figure_manifest.json`), and inspect the 300-DPI PNG (when delegating visual checks, pass only the rendered image without generator code per [`paper-indexer`](~/.gemini/config/skills/paper-indexer/SKILL.md)).

## Tool Cheat Sheet & Function Index

```text
# 1. Core Style, Layout & Collision Audit (scripts/q1_style.py)
python "~/.gemini/config/skills/scientific-figure-making\scripts\q1_style.py" --list-presets | --palette sophie_tw4|npg|elsevier|figures4papers | --self-test
python "~/.gemini/config/skills/scientific-figure-making\scripts\q1_style.py" --demo <dir> [--preset sophie_tw4] | --audit-demo <dir> | --audit-manifest <manifest.json>

# 2. Q1 ML Diagnostics & Data Integrity (scripts/q1_ml_diagnostics.py)
python "~/.gemini/config/skills/scientific-figure-making\scripts\q1_ml_diagnostics.py" --check-ffill <csv> --col <col>
python "~/.gemini/config/skills/scientific-figure-making\scripts\q1_ml_diagnostics.py" --demo-jwpe <dir> | --demo-archetypes <dir> | --demo-multivariate <dir>

# 3. MBR & Environmental Engineering (scripts/q1_mbr_env_plots.py)
python "~/.gemini/config/skills/scientific-figure-making\scripts\q1_mbr_env_plots.py" --demo-mbr --out-dir <dir>

# 4. Multi-Turn Anti-Forgetting Critic & Snapshot Rollback (scripts/paperbanana_critic.py)
python "~/.gemini/config/skills/scientific-figure-making\scripts\paperbanana_critic.py" --init <ledger.json> --figure-id <id> [--figure-mode code_data_plot|generative_conceptual]
python "~/.gemini/config/skills/scientific-figure-making\scripts\paperbanana_critic.py" --add-turn <ledger.json> --turn <n> --request "<req>" --category <cat> --severity <sev> --depiction "<dep>" --delta "<d>" --preserve "<p>" --target-location "<loc>" --visual-defect "<def>" --required-fix "<fix>"
python "~/.gemini/config/skills/scientific-figure-making\scripts\paperbanana_critic.py" snapshot-turn --turn <n> --files <script.py> <fig.pdf> <fig.png> <fig.manifest.json> --state-dir <dir> [--ledger <ledger.json>]
python "~/.gemini/config/skills/scientific-figure-making\scripts\paperbanana_critic.py" rollback-turn [--to-turn <n>] --state-dir <dir> | self-test
python "~/.gemini/config/skills/scientific-figure-making\scripts\paperbanana_critic.py" --critique-template <ledger.json> [--tau 1] | --verify-critique <ledger.json> --critique-json <critique.json> [--tau 1] [--allow-negations] [--allow-label-compression] [--auto-rollback-on-regression --state-dir <dir> --manifest <manifest.json>]
python "~/.gemini/config/skills/scientific-figure-making\scripts\paperbanana_critic.py" --update-status <ledger.json> --turn <n> --satisfied "<ids>" [--auto-rollback-on-regression --state-dir <dir>] | --metrics <ledger.json> [--auto-rollback-on-regression --state-dir <dir>]

# 5. R Engine (scripts/q1_style.R — ggplot2 + patchwork + cairo_pdf + svglite + ragg)
Rscript "~/.gemini/config/skills/scientific-figure-making\scripts\q1_style.R" --list-presets | --demo <dir> [--preset sophie_tw4|nature_npg|elsevier_jece|figures4papers]
# In custom R scripts: source("~/.gemini/config/skills/scientific-figure-making/scripts/q1_style.R")
# Exports: theme_q1(), q1_palette(), scale_color_q1(), scale_fill_q1(), q1_patchwork_annotation(), save_q1_r(plot, stem, width_mm=170, height_mm=105)
```

- **`q1_style.py`**: `apply_q1_style`, `set_perceptual_grouping`, `plot_paired_series`, `plot_scatter_with_fit` (`emphasize="fit"|"samples"`), `pick_extremes`, `label_extremes`, `plot_paired_bars`, `add_phase_bands` (`PhaseBand`), `add_panel_badge`, `audit_layout`, `extract_figure_manifest`, `finalize_figure`, `save_q1`, `audit_and_save`, `audit_manifest_file`.
- **`q1_ml_diagnostics.py`**: `filter_true_measurements`, `detect_linear_interpolation_ramps`, `build_calendar_aligned_lags`, `audit_spurious_mean_reversion`, `draw_polar_rose`, `plot_parity_error_cones`, `plot_hybrid_error_violin`, `plot_3d_error_v_funnel`, `plot_taylor_diagram`, `plot_conformal_pi_timeseries`, `plot_local_waterfall`, `plot_pareto_frontier_2d`, `plot_pca_biplot_ellipses`, `plot_ecdf_exceedance`, `plot_parallel_regime_coordinates`, `plot_mass_balance_alluvial`.
- **`q1_mbr_env_plots.py`** (prefer installed `scienceplots`, `cnsplots`, `PyComplexHeatmap`, `upsetplot`; or venv `mpltern`, `eempy`, `wqchartpy`, `SALib`, `pycirclize`, `joypy`, `mantel`): `compute_mantel_links`, `plot_mantel_network_heatmap`, `plot_eem_5region_contour`, `plot_tmp_fouling_ris`, `plot_ternary_foulant_simplex`.

## Reference Routing (`case → where to look`)

- Preset selection (`sophie_tw4`, `nature_npg`, `elsevier_jece`), 11 Tailwind v4 hues, ML/MBR plot details, and `paperbanana_critic.py` protocol → [references/q1-presets-and-sophie-tw4.md](references/q1-presets-and-sophie-tw4.md)
- `q1_style.py` function signatures, `SOPHIE_TW4_PALETTE`, and validation rules → [references/api.md](references/api.md)
- End-to-end walkthroughs (grouped bar, trends, heatmap) → [references/tutorials.md](references/tutorials.md)
- Multi-panel layout patterns, legend panels, and print-safe bars → [references/common-patterns.md](references/common-patterns.md)
- Typography hierarchy, vector export policy, and palette rationale → [references/design-theory.md](references/design-theory.md)
- Canonical `figure_*` reference demos → [references/demos.md](references/demos.md)

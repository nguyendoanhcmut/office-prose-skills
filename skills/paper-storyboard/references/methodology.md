# Figure-First Storyboarding & Prose Auditing Reference

## 47 Validated Chart Archetypes across 9 Axes of Variation

Match each subplot's `chart_type` to its primary `axis_of_variation` (47 unique archetypes across 48 axis bindings; run `python scripts/storyboard_audit.py --list-chart-types`).

- `temporal_regime` -> `time_series_phase_bands`, `training_curve`, `cumulative_trend`, `conformal_pi_band`, `tmp_fouling_ris`
- `distribution_spread` -> `violin_median`, `boxplot_jitter`, `kde_histogram`, `hybrid_violin_beeswarm_stats`, `ecdf_exceedance`, `ridgeline_joyplot`, `raincloud_plot`
- `pairwise_correlation` -> `pearson_heatmap`, `clustered_heatmap`, `pca_biplot_ellipses`, `mantel_network_heatmap`, `circos_chord`, `upset_intersection`
- `prediction_accuracy` -> `parity_scatter_1to1`, `residual_scatter`, `error_kde`, `parity_error_cones`, `hybrid_violin_beeswarm_stats`, `error_v_funnel_3d`
- `model_comparison` -> `grouped_bar`, `cv_fold_bar`, `ablation_bar`, `polar_rose_grouped`, `taylor_diagram`
- `hyperparameter_sensitivity` -> `complexity_curve`, `sensitivity_line`, `sobol_morris_sensitivity`
- `feature_attribution` -> `shap_beeswarm`, `pdp_contour_2d`, `feature_importance_bar`, `local_attribution_waterfall`
- `conceptual_mechanism` -> `chalkboard_schematic`, `process_flow_diagram`, `token_branching_tree`, `representation_flow_sankey`, `mass_balance_alluvial`, `eem_5region_contour`, `ternary_foulant_simplex`, `wq_piper_durov`
- `multi_objective_tradeoff` -> `pareto_frontier_2d`, `isoline_operating_window`, `parallel_regime_coordinates`, `rsm_contour_surface`

## Domain Causal Ordering Examples

- **FR-MBR Wastewater & Fouling.** Organic load and biomass retention `(a)` -> Phosphorus removal `(b)` -> Total nitrogen removal `(c)`.
- **ML Interpretability.** Global SHAP feature importance `(a-c)` -> Top-2 governing feature 2D Partial Dependence surfaces `(d-f)`.

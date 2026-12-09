"""Figure-First Paper Storyboard Generator & Structural Auditor (storyboard_audit.py).

Encodes Sophie L. Wang's Figure-First Paper Writing rules and HKUSTDial/Supervisor-Skills
pre-drafting logic-skeleton and benchmark-track gates into a deterministic CLI tool that
generates, audits, and renders paper figure storyboards before running experiments or drafting prose.

CLI Usage:
    python storyboard_audit.py --init [path.json] [--domain|--type mbr_ml|general_ml|benchmark_ml] [--from-idea-eval <idea_eval.json>] [--from-survey <survey_handoff.json>] [--from-paper-data <paper_data.json>]
    python storyboard_audit.py --audit <path.json> [--domain|--type mbr_ml|general_ml|benchmark_ml] [--strict] [--from-idea-eval|--idea-eval <idea_eval.json>] [--from-survey <survey_handoff.json>] [--from-paper-data <paper_data.json>]
    python storyboard_audit.py --from-paper-data <paper_data.json> [--storyboard <path.json>] [--out <path.json>]
    python storyboard_audit.py --check-figure-manifests <dir_or_manifest.json> [--storyboard <path.json>]
    python storyboard_audit.py --audit-posthoc-bundle <bundle.json> [--base-dir <dir>] [--check-checkpoint <ckpt_path>]
    python storyboard_audit.py --check-checkpoint <ckpt_path>
    python storyboard_audit.py --render-md <path.json> [--out <path.md>]
    python storyboard_audit.py --scaffold-plots <path.json> [--out <render_figures.py>]
    python storyboard_audit.py --list-chart-types
    python storyboard_audit.py --self-test
"""

from __future__ import annotations

import argparse
import copy
import io
import json
import pickletools
import re
import struct
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

VALID_HUES = {
    "blue",
    "emerald",
    "rose",
    "amber",
    "violet",
    "cyan",
    "slate",
    "neutral",
    "red",
    "teal",
    "indigo",
}

VALID_SKETCH_STATUSES = {
    "pre_experiment",
    "confirmed",
    "partially_refuted_redesigned",
    "failed_simplified",
}

VALID_PAPER_TYPES = {
    "technique",
    "new_problem",
    "cross_domain",
    "benchmark",
}

STEM_DOMINANT_DIMENSIONS = {
    "Higher",
    "Faster",
    "Stronger",
    "Cheaper",
    "Broader",
}

NON_STEM_DOMINANT_DIMENSIONS = {
    "Theoretical contribution",
    "Methodological innovation",
    "Empirical discovery",
    "Explanatory power",
    "Social significance",
    "Identification quality",
    "Economic magnitude",
    "Mechanism novelty",
    "Data contribution",
    "Policy relevance",
}

VALID_DOMINANT_DIMENSIONS = STEM_DOMINANT_DIMENSIONS | NON_STEM_DOMINANT_DIMENSIONS
_DOMINANT_DIMENSION_BY_LOWER = {d.lower(): d for d in VALID_DOMINANT_DIMENSIONS}

CANONICAL_PARADIGM_MAP = {
    "stem": "STEM",
    "theory": "Theory",
    "humanities": "Humanities",
    "social_science": "Social_Science",
    "finance_economics": "Finance_Economics",
    "econ_finance": "Finance_Economics",
    "law": "Law",
}


def _normalize_paradigm(raw: Any) -> str | None:
    key = re.sub(r"[\s&-]+", "_", str(raw or "").strip().lower()).strip("_")
    key = re.sub(r"_+", "_", key)
    return CANONICAL_PARADIGM_MAP.get(key)


def _normalize_idea_paper_type(raw: Any) -> str | None:
    norm = re.sub(r"[\s-]+", "_", str(raw or "").strip()).strip("_").lower()
    norm = re.sub(r"_+", "_", norm)
    ptype_map = {
        "novel_method": "technique",
        "technique": "technique",
        "novel_problem": "new_problem",
        "new_setting": "new_problem",
        "new_problem": "new_problem",
        "cross_domain": "cross_domain",
        "benchmark": "benchmark",
    }
    return ptype_map.get(norm)


def _canonicalize_idea_paper_type_token(raw: Any) -> str:
    norm = re.sub(r"[\s-]+", "_", str(raw or "").strip()).strip("_")
    norm = re.sub(r"_+", "_", norm)
    token_map = {
        "novel_method": "Novel_Method",
        "novel_problem": "Novel_Problem",
        "new_setting": "New_Setting",
        "cross_domain": "Cross_Domain",
        "benchmark": "Benchmark",
    }
    return token_map.get(norm.lower(), norm)


def _format_dve_text(val: Any) -> str:
    """Deterministically format str or dict decisive_validation_experiment without Python repr."""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, dict):
        parts: list[str] = []
        for k, v in val.items():
            if v is None:
                continue
            if isinstance(v, (list, dict)) and not v:
                continue
            v_str = (
                ", ".join(str(x).strip() for x in v if str(x).strip())
                if isinstance(v, list)
                else str(v).strip()
            )
            if v_str:
                parts.append(f"{k}: {v_str}")
        return "; ".join(parts)
    return ""

VALID_OUTCOME_FRAMINGS = {
    "winner",
    "qualified",
    "frontier_tradeoff",
    "null_result",
    "negative",
    "refuted",
    "completed_no_winner",
    "degraded",
    "unqualified",
    "no_winner_fallback",
}

DEGRADED_OUTCOME_FRAMINGS = {
    "null_result",
    "negative",
    "refuted",
    "completed_no_winner",
    "degraded",
    "unqualified",
    "no_winner_fallback",
}

LOGIC_SKELETON_SPINE_KEYS = (
    "gap",
    "problem",
    "approach",
    "key_results",
    "implications",
)

MAX_PANELS_BUDGET = 4
MAX_PANELS_PER_ROW_BUDGET = 3
MAX_CATEGORIES_PER_PANEL_BUDGET = 8
MAX_SERIES_PER_PANEL_BUDGET = 4

VALID_TEASER_PARADIGMS = {
    "chalkboard_teaser",
    "running_example_failure_case",
    "existing_vs_ours_contrast",
    "performance_teaser",
}

VALID_OVERVIEW_PARADIGMS = {
    "pipeline",
    "system_architecture",
    "multi_layer",
}

VALID_RENDERERS = {
    "scientific-figure-making",
    "diagram-design",
    "drawio-reconstruction",
    "anatomy",
}

VALID_BENCHMARK_GAP_PATTERNS = {
    "dimension_blindness",
    "assumption_violation",
    "granularity_mismatch",
}

VALID_BENCHMARK_WORKFLOWS = {
    "reverse_synthesis",
    "controlled_injection",
    "adaptive_expert_validation",
}

VALID_BENCHMARK_TAXONOMIES = {
    "capability_x_difficulty",
    "phenomenon_x_severity",
    "multidimensional_quality",
}

PLACEHOLDER_ENTITY_TOKENS = {
    "proposed_method",
    "baseline_a",
    "ablation_variant",
    "module a",
    "module_a",
    "entity1",
    "entity_1",
}

PLACEHOLDER_METRIC_RE = re.compile(r"\b[XY]%\b")

VAGUE_CONTRIBUTION_RE = re.compile(
    r"^\s*(?:we\s+(?:conduct|perform|provide|present|run)\s+)?(?:extensive\s+experiments|comprehensive\s+analysis|extensive\s+evaluations|comprehensive\s+experiments)\s*[.!]?\s*$"
    r"|\b(?:extensive\s+experiments\s+demonstrate\s+the\s+effectiveness|comprehensive\s+analysis\s+of\s+our\s+method)\b",
    re.IGNORECASE,
)

VALID_CHART_TYPES_BY_AXIS: dict[str, set[str]] = {
    "temporal_regime": {
        "time_series_phase_bands",
        "training_curve",
        "cumulative_trend",
        "conformal_pi_band",
        "tmp_fouling_ris",
    },
    "distribution_spread": {
        "violin_median",
        "boxplot_jitter",
        "kde_histogram",
        "hybrid_violin_beeswarm_stats",
        "ecdf_exceedance",
        "ridgeline_joyplot",
        "raincloud_plot",
    },
    "pairwise_correlation": {
        "pearson_heatmap",
        "clustered_heatmap",
        "pca_biplot_ellipses",
        "mantel_network_heatmap",
        "circos_chord",
        "upset_intersection",
    },
    "prediction_accuracy": {
        "parity_scatter_1to1",
        "residual_scatter",
        "error_kde",
        "parity_error_cones",
        "hybrid_violin_beeswarm_stats",
        "error_v_funnel_3d",
    },
    "model_comparison": {
        "grouped_bar",
        "cv_fold_bar",
        "ablation_bar",
        "polar_rose_grouped",
        "taylor_diagram",
    },
    "hyperparameter_sensitivity": {
        "complexity_curve",
        "sensitivity_line",
        "sobol_morris_sensitivity",
    },
    "feature_attribution": {
        "shap_beeswarm",
        "pdp_contour_2d",
        "feature_importance_bar",
        "local_attribution_waterfall",
    },
    "conceptual_mechanism": {
        "chalkboard_schematic",
        "process_flow_diagram",
        "token_branching_tree",
        "representation_flow_sankey",
        "mass_balance_alluvial",
        "eem_5region_contour",
        "ternary_foulant_simplex",
        "wq_piper_durov",
    },
    "multi_objective_tradeoff": {
        "pareto_frontier_2d",
        "isoline_operating_window",
        "parallel_regime_coordinates",
        "rsm_contour_surface",
    },
}


DEFAULT_TEMPLATES: dict[str, dict[str, Any]] = {
    "mbr_ml": {
        "paper_title": "Machine Learning-Assisted Prediction and Optimization of Nutrient Removal, Fouling, and Energy in a Full-Scale FR-MBR System",
        "core_thesis": "Coupling long-term multi-SRT operational monitoring (351 days) with regime-sequestered tree-based and deep learning models accurately predicts permeate quality (TN, TP, COD) and TMP fouling while revealing low-energy DO/C:N and CIP operating windows.",
        "domain": "mbr_ml",
        "style_preset": "sophie_tw4",
        "outcome_framing": "winner",
        "dominant_dimensions": ["Higher", "Cheaper"],
        "decisive_validation_experiment": "Evaluate regime-sequestered Random Forest vs. Deep Neural Network across 351-day multi-SRT operational folds (10-40 day SRT) and CIP cycles on permeate TN, TP, and COD RMSE without target-derived permeability leakage.",
        "headline_metrics": {
            "primary_metric": "test_rmse_mg_l",
            "direction": "minimize",
            "control_best": {
                "node_id": "DNN_baseline",
                "mean": 1.84,
                "std": 0.21,
                "n": 5,
                "formatted": "1.84 ± 0.21",
            },
            "winner": {
                "node_id": "Random_Forest_Regime_Sequestered",
                "outcome": "winner",
                "mean": 1.12,
                "std": 0.09,
                "n": 5,
                "mean_delta_vs_control": -0.72,
                "mean_delta": -0.72,
                "formatted": "1.12 ± 0.09",
            },
        },
        "logic_skeleton": {
            "paper_type": "cross_domain",
            "gap": "Full-scale membrane bioreactors (MBRs) experience non-stationary transmembrane pressure (TMP) fouling, permeate flux decline, and high aeration and clean-in-place (CIP) energy costs across multi-SRT regimes that violate static stoichiometric assumptions.",
            "problem": "Accurately predicting multi-horizon effluent nutrient removal (TN, TP, COD) and membrane fouling trajectories across SRT regime transitions and CIP cycles without target-derived hydraulic resistance or permeability leakage.",
            "approach": "Couple 351-day multi-SRT operational monitoring with regime-sequestered Random Forest and deep neural ensembles alongside SHAP beeswarm and 2D partial dependence contour surfaces to isolate low-energy DO, C:N, and flux/CIP operating windows.",
            "key_results": "Random Forest achieves tight 1:1 test parity (RMSE 1.12 ± 0.09 mg/L vs. 1.84 ± 0.21 mg/L for DNN) and lower 5-fold cross-validation variance across TN, TP, and COD while identifying optimal aerobic/anoxic DO setpoints that suppress fouling and CIP frequency.",
            "implications": "Delivers interpretable, closed-loop dissolved oxygen and C:N control windows that maintain >90% COD removal and compliant permeate nutrient levels while reducing MBR aeration and CIP energy demand.",
            "limitations": [
                "Static stoichiometric and activated-sludge models fail to capture non-stationary TMP fouling, flux decline, and nutrient removal shifts across multi-SRT transitions and CIP cycles.",
                "Prior black-box wastewater ML studies suffer from collinear sensor skew, temporal regime leakage across filtration/CIP cycles, and lack actionable dissolved-oxygen and energy operating windows.",
            ],
            "key_idea_or_goal": "Couple 351-day multi-SRT FR-MBR operational monitoring with regime-validated Random Forest ensembles and SHAP/2D-PDP response surfaces to predict permeate TN, TP, and COD and optimize low-energy aeration/CIP setpoints.",
            "challenges": [
                {
                    "id": "Ch1",
                    "description": "Eliminating cross-zone sensor collinearity and non-stationary SRT/CIP regime drift across 18 bioreactor and membrane features without target leakage.",
                },
                {
                    "id": "Ch2",
                    "description": "Translating nonlinear ensemble predictions into explicit dissolved oxygen (DO), C:N, and flux operating windows that minimize both effluent nutrients and fouling/CIP energy.",
                },
            ],
            "methodology_modules": [
                {
                    "name": "Multi-Zone Regime-Validated Ensemble Framework",
                    "addresses_challenge_id": "Ch1",
                    "section_ref": "Section 3.1",
                },
                {
                    "name": "Joint SHAP-PDP Operating Window Extractor",
                    "addresses_challenge_id": "Ch2",
                    "section_ref": "Section 3.2",
                },
            ],
            "contributions": [
                {
                    "claim": "Characterize 351-day full-scale FR-MBR nutrient, organic, and TMP/flux fouling dynamics across five SRT regimes (10-40 days) and 18 multi-zone operational features.",
                    "section_ref": "Section 3.1",
                },
                {
                    "claim": "Establish via 5-fold regime-sequestered cross-validation and capacity ablations that Random Forest outperforms Deep Neural Networks in fold stability and 1:1 test parity across TN, TP, and COD.",
                    "section_ref": "Section 3.2",
                },
                {
                    "claim": "Derive actionable aerobic/anoxic DO and C:N operating contour windows via coupled SHAP beeswarm and 2D PDP surfaces to optimize permeate quality and reduce aeration/CIP energy.",
                    "section_ref": "Section 4",
                },
            ],
        },
        "semantic_hue_map": {
            "COD_efficiency": "emerald",
            "MLSS_biomass": "blue",
            "TP_removal": "violet",
            "TN_removal": "rose",
            "Random_Forest": "blue",
            "DNN": "emerald",
            "Test_Split": "rose",
        },
        "figures": [
            {
                "id": "Fig1",
                "title": "351-Day FR-MBR Operational Performance Across Five SRT Regimes",
                "is_teaser": True,
                "teaser_paradigm": "chalkboard_teaser",
                "running_example_anchor": "10-day SRT transition",
                "sketch_status": "confirmed",
                "placement": "full_width",
                "intended_latex_width_fraction": 0.98,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "result.cod_removal",
                    "result.tp_removal",
                    "result.tn_removal",
                ],
                "chalkboard_structure": "Top-level SRT regime timeline bar paired with 3 stacked mechanistic performance trajectories: (a) organic loading & biomass retention, (b) phosphorus removal, and (c) nitrification/denitrification.",
                "causal_chain": "SRT regime changes alter MLSS biomass and COD removal (a), which govern polyphosphate-accumulating organism activity for TP removal (b) and simultaneous nitrification-denitrification for TN removal (c).",
                "visual_takeaway": "COD removal stays above 90% across all five SRT phases, whereas TP and TN removal exhibit sharp regime sensitivity during the 10-day SRT transition.",
                "written_narrative_role": {
                    "why_interesting": "Full-scale biological nutrient removal reactors experience non-stationary sludge retention shifts that break steady-state stoichiometric assumptions.",
                    "why_this_experiment": "Tracking 351 days across five controlled SRT regimes (10 to 40 days) isolates how biomass inventory couples to carbon, phosphorus, and nitrogen removal.",
                    "what_we_conclude": "While membrane retention stabilizes COD removal above 90%, nutrient removal exhibits nonlinear regime transitions that require data-driven modeling.",
                    "transition_to_next_figure": "Because nutrient removal shifts nonlinearly across SRT regimes, we next inspect the univariate distributions and cross-compartment correlations of all 18 operational features (Fig2).",
                },
                "panels": [
                    {
                        "badge": "(a)",
                        "hypothesis": "High MLSS retention buffers COD removal efficiency above 90% despite influent COD fluctuations between 150 and 500 mg/L.",
                        "primary_metric": "COD Removal (%) and MLSS (mg/L)",
                        "dual_axis_justified": True,
                        "axis_of_variation": "temporal_regime",
                        "chart_type": "time_series_phase_bands",
                        "renderer": "scientific-figure-making",
                        "entities": ["COD_efficiency", "MLSS_biomass"],
                        "sketch_status": "confirmed",
                    },
                    {
                        "badge": "(b)",
                        "hypothesis": "Shortening SRT to 10 days transiently disrupts biological phosphorus uptake before recovering at 20-40 day SRT.",
                        "primary_metric": "TP Influent/Permeate (mg/L) and TP Removal (%)",
                        "dual_axis_justified": True,
                        "axis_of_variation": "temporal_regime",
                        "chart_type": "time_series_phase_bands",
                        "renderer": "scientific-figure-making",
                        "entities": ["TP_removal"],
                        "sketch_status": "confirmed",
                    },
                    {
                        "badge": "(c)",
                        "hypothesis": "Total nitrogen removal depends on stable anoxic-aerobic biomass balance across SRT regimes.",
                        "primary_metric": "TN Influent/Permeate (mg/L) and TN Removal (%)",
                        "dual_axis_justified": True,
                        "axis_of_variation": "temporal_regime",
                        "chart_type": "time_series_phase_bands",
                        "renderer": "scientific-figure-making",
                        "entities": ["TN_removal"],
                        "sketch_status": "confirmed",
                    },
                ],
            },
            {
                "id": "Fig2",
                "title": "Input Feature Distributions and Multi-Zone Pearson Correlation Matrix",
                "is_teaser": False,
                "sketch_status": "confirmed",
                "placement": "column",
                "intended_latex_width_fraction": 0.48,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "study.feature_distributions",
                    "study.pearson_correlation_matrix",
                ],
                "causal_chain": "Panel (a) characterizes the univariate spread and skewness of all 18 zone-specific sensors/lab features, while Panel (b) reveals collinearity clusters across Anaerobic, Anoxic, Aerobic, and MBR compartments.",
                "visual_takeaway": "Organic loading (tCOD, OLR, F/M) and zone biomass (MLSS-Ae, MLSS-Mb) form two distinct correlation blocks with moderate cross-coupling to effluent TN and TP.",
                "written_narrative_role": {
                    "why_interesting": "High-dimensional sensor streams in multi-zone bioreactors suffer from severe skewness and collinearity that can destabilize naive regression models.",
                    "why_this_experiment": "Pairing hybrid violin-median distributions with a 21x21 cross-zone Pearson matrix diagnoses feature skew and linear redundancy before model training.",
                    "what_we_conclude": "No single operational variable exhibits a dominant linear correlation with permeate TN or TP, confirming the need for nonlinear multi-feature models.",
                    "transition_to_next_figure": "Given the absence of simple linear predictors, we next evaluate whether nonlinear Random Forest ensembles can accurately predict permeate TN, TP, and COD on held-out test splits (Fig3).",
                },
                "panels": [
                    {
                        "badge": "(a)",
                        "hypothesis": "Operational parameters span wide dynamic ranges with skewed loading tails across the 351-day campaign.",
                        "primary_metric": "18 Input Feature Distributions (Violin + Median)",
                        "axis_of_variation": "distribution_spread",
                        "chart_type": "violin_median",
                        "renderer": "scientific-figure-making",
                        "entities": ["MLSS_biomass"],
                        "sketch_status": "confirmed",
                    },
                    {
                        "badge": "(b)",
                        "hypothesis": "Compartment-level DO, pH, and nutrient loads exhibit structured multi-collinearity.",
                        "primary_metric": "21x21 Pearson Correlation Coefficient r",
                        "axis_of_variation": "pairwise_correlation",
                        "chart_type": "pearson_heatmap",
                        "renderer": "scientific-figure-making",
                        "entities": ["COD_efficiency", "TN_removal", "TP_removal"],
                        "sketch_status": "confirmed",
                    },
                ],
            },
            {
                "id": "Fig3",
                "title": "Random Forest Predictive Diagnostics Across TN, TP, and COD Permeate",
                "is_teaser": False,
                "sketch_status": "confirmed",
                "placement": "column",
                "intended_latex_width_fraction": 0.48,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "result.rf_parity_test",
                    "result.rf_residuals_kde",
                ],
                "causal_chain": "Left column shows Train/Test parity around the 1:1 line, middle column tests homoscedasticity via residuals vs. predicted values, and right column confirms zero-centered residual distributions.",
                "visual_takeaway": "Random Forest achieves tight 1:1 parity and symmetric zero-centered residuals across all three effluent targets without systematic bias.",
                "written_narrative_role": {
                    "why_interesting": "High R2 scores alone can mask heteroscedastic failure modes or regime-specific bias in water quality prediction.",
                    "why_this_experiment": "Inspecting 1:1 parity alongside residual-vs-predicted scatter and error KDE across TN, TP, and COD verifies statistical calibration across the full concentration range.",
                    "what_we_conclude": "Random Forest generalizes accurately to unseen test data with zero-centered, homoscedastic residuals across all three permeate targets.",
                    "transition_to_next_figure": "To verify that this generalization is not an artifact of a single split or over-parameterization, we compare 5-fold cross-validation stability and capacity curves against Deep Neural Networks (Fig4).",
                },
                "panels": [
                    {
                        "badge": "(a-c)",
                        "is_small_multiple_grid": True,
                        "hypothesis": "Random Forest predictions track measured permeate TN, TP, and COD along the 1:1 identity line on both train and test splits.",
                        "primary_metric": "Actual vs. Predicted Concentration (mg/L)",
                        "axis_of_variation": "prediction_accuracy",
                        "chart_type": "parity_scatter_1to1",
                        "renderer": "scientific-figure-making",
                        "entities": ["Random_Forest", "Test_Split"],
                        "sketch_status": "confirmed",
                    },
                    {
                        "badge": "(d-f)",
                        "is_small_multiple_grid": True,
                        "dual_axis_justified": True,
                        "hypothesis": "Prediction residuals remain homoscedastic and centered around zero across the full effluent concentration range.",
                        "primary_metric": "Residual Error (mg/L) and KDE Density",
                        "axis_of_variation": "prediction_accuracy",
                        "chart_type": "residual_scatter",
                        "renderer": "scientific-figure-making",
                        "entities": ["Random_Forest", "Test_Split"],
                        "sketch_status": "confirmed",
                    },
                ],
            },
            {
                "id": "Fig4",
                "title": "5-Fold Cross-Validation Stability, Architecture Ablation, and Hyperparameter Complexity Curves",
                "is_teaser": False,
                "sketch_status": "confirmed",
                "placement": "column",
                "intended_latex_width_fraction": 0.48,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "ablation.cv_fold_stability",
                    "ablation.capacity_complexity_curve",
                ],
                "causal_chain": "Top rows compare fold-by-fold RMSE stability for RF and DNN, while bottom rows trace error convergence as tree count and hidden layer width increase.",
                "visual_takeaway": "Ensemble variance stabilizes beyond 100 trees for RF, and RF consistently yields lower cross-validation variance than DNN on small-to-medium process datasets.",
                "written_narrative_role": {
                    "why_interesting": "Selecting between tree ensembles and deep neural networks on tabular bioprocess data requires quantifying fold-to-fold variance and capacity sensitivity.",
                    "why_this_experiment": "Comparing 5-fold cross-validation RMSE bars with hyperparameter complexity sweeps (tree count vs. hidden units) isolates bias-variance tradeoffs.",
                    "what_we_conclude": "Capacity-controlled Random Forest ensembles converge stably above 100 trees and outperform DNNs in fold stability.",
                    "transition_to_next_figure": "Having established Random Forest as the most stable predictor, we finally interrogate its internal feature attributions and 2D partial dependence surfaces to derive actionable reactor setpoints (Fig5).",
                },
                "panels": [
                    {
                        "badge": "(a-f)",
                        "is_small_multiple_grid": True,
                        "hypothesis": "5-fold cross-validation RMSE ablation remains uniform across folds for both RF and DNN.",
                        "primary_metric": "Fold RMSE (mg/L)",
                        "axis_of_variation": "model_comparison",
                        "chart_type": "cv_fold_bar",
                        "renderer": "scientific-figure-making",
                        "entities": ["Random_Forest", "DNN"],
                        "sketch_status": "confirmed",
                    },
                    {
                        "badge": "(g-l)",
                        "is_small_multiple_grid": True,
                        "hypothesis": "Test RMSE plateaus after 100-150 trees in RF and 50-70 hidden units in DNN.",
                        "primary_metric": "RMSE vs. Model Capacity",
                        "axis_of_variation": "hyperparameter_sensitivity",
                        "chart_type": "complexity_curve",
                        "renderer": "scientific-figure-making",
                        "entities": ["Random_Forest", "DNN"],
                        "sketch_status": "confirmed",
                    },
                ],
            },
            {
                "id": "Fig5",
                "title": "SHAP Feature Attribution and 2D Partial Dependence Operating Windows",
                "is_teaser": False,
                "sketch_status": "confirmed",
                "placement": "column",
                "intended_latex_width_fraction": 0.48,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "posthoc.shap_importance",
                    "posthoc.pdp_2d_operating_windows",
                ],
                "causal_chain": "Top row (a-c) ranks global feature importance and sign via SHAP beeswarms, directly selecting the top two governing variables plotted in the bottom-row 2D PDP response surfaces (d-f).",
                "visual_takeaway": "Influent nutrient load and aerobic/anoxic DO govern effluent TN and TP non-linearly, defining clear low-effluent contour valleys for process optimization.",
                "written_narrative_role": {
                    "why_interesting": "Black-box accuracy is insufficient for plant operators who need explicit dissolved oxygen and loading setpoints.",
                    "why_this_experiment": "Combining global SHAP beeswarm rankings with 2D Partial Dependence contour surfaces maps the joint nonlinear response of the top two governing parameters.",
                    "what_we_conclude": "Maintaining specific aerobic/anoxic DO balances relative to influent C:N load keeps permeate TN and TP within strict discharge limits.",
                },
                "panels": [
                    {
                        "badge": "(a-c)",
                        "is_small_multiple_grid": True,
                        "hypothesis": "A small subset of influent loading and dissolved oxygen variables dominates SHAP marginal contributions for TN, TP, and COD permeate.",
                        "primary_metric": "SHAP Value (Impact on Model Output)",
                        "axis_of_variation": "feature_attribution",
                        "chart_type": "shap_beeswarm",
                        "renderer": "scientific-figure-making",
                        "entities": ["TN_removal", "TP_removal", "COD_efficiency"],
                        "sketch_status": "confirmed",
                    },
                    {
                        "badge": "(d-f)",
                        "is_small_multiple_grid": True,
                        "hypothesis": "Joint 2D partial dependence contours reveal optimal operational regimes that minimize permeate TN, TP, and COD.",
                        "primary_metric": "Predicted Permeate Concentration Isolines (mg/L)",
                        "axis_of_variation": "feature_attribution",
                        "chart_type": "pdp_contour_2d",
                        "renderer": "scientific-figure-making",
                        "entities": ["TN_removal", "TP_removal", "COD_efficiency"],
                        "sketch_status": "confirmed",
                    },
                ],
            },
        ],
    },
    "benchmark_ml": {
        "paper_title": "SchemaDrift-Bench: Evaluating Multi-Turn SQL Agents Under Production Schema Evolution",
        "core_thesis": "Existing Text-to-SQL benchmarks assume static database schemas, masking catastrophic failure modes when tables, columns, and foreign keys evolve across multi-turn analytical sessions.",
        "domain": "benchmark_ml",
        "paper_track": "benchmark",
        "style_preset": "sophie_tw4",
        "outcome_framing": "winner",
        "dominant_dimensions": ["Stronger", "Broader"],
        "decisive_validation_experiment": "Evaluate 14 frontier and open-weight SQL models across 4,800 verified multi-turn schema-drift dialogues spanning 5 severity tiers and 4 drift operators.",
        "logic_skeleton": {
            "paper_type": "benchmark",
            "gap": "Existing Text-to-SQL benchmarks evaluate single-turn queries against static schemas and ignore temporal schema migrations.",
            "problem": "Coarse execution-accuracy scores mask whether agent errors stem from stale column references or broken join-path reasoning under production schema evolution.",
            "approach": "Establish a 5-stage controlled schema-drift injection pipeline with automated AST equivalence checking across 4,800 multi-turn dialogues and 60 databases.",
            "key_results": "Benchmarking 14 models across 4 scaling axes reveals a 41.2% accuracy drop under Level-4 foreign-key refactoring and 6.4% SOTA accuracy on the hardest subset.",
            "implications": "Provides a fine-grained 4x5 Phenomenon x Severity diagnostic suite and Schema-Aware DPO repair baseline for robust multi-turn database agents.",
            "limitations": [
                "Existing Text-to-SQL benchmarks evaluate single-turn queries against static schemas and ignore temporal schema migrations.",
                "Coarse execution-accuracy scores mask whether agent errors stem from stale column references or broken join-path reasoning.",
            ],
            "key_idea_or_goal": "Establish a controlled, multi-turn benchmark that injects verified schema evolution operators across five severity tiers to diagnose and improve SQL agent robustness.",
            "challenges": [
                {
                    "id": "Ch1",
                    "description": "Synthesizing realistic multi-turn schema migrations with guaranteed SQL ground-truth equivalence across five difficulty tiers.",
                },
                {
                    "id": "Ch2",
                    "description": "Decoupling syntax memorization from dynamic schema discovery across 14 proprietary and open-weight LLMs.",
                },
            ],
            "methodology_modules": [
                {
                    "name": "Reverse Schema-Migration Synthesis Pipeline",
                    "addresses_challenge_id": "Ch1",
                    "section_ref": "Section 2.2",
                },
                {
                    "name": "Fine-Grained Drift Diagnostic Protocol",
                    "addresses_challenge_id": "Ch2",
                    "section_ref": "Section 2.3",
                },
            ],
            "contributions": [
                {
                    "claim": "Formulate the dynamic schema-drift evaluation gap and release SchemaDrift-Bench spanning 4,800 verified multi-turn dialogues across 60 databases.",
                    "section_ref": "Section 2",
                },
                {
                    "claim": "Design a 5-stage controlled injection pipeline with automated SQL equivalence verification and Cohen's kappa of 0.89.",
                    "section_ref": "Section 2.2",
                },
                {
                    "claim": "Benchmark 14 frontier and open-weight models across 4 scaling axes, revealing a 41.2% accuracy drop under Level-4 foreign-key refactoring.",
                    "section_ref": "Section 4",
                },
            ],
        },
        "five_pillars": {
            "gap_pattern": "assumption_violation",
            "construction_workflow": "controlled_injection",
            "taxonomy_pattern": "phenomenon_x_severity",
            "companion_method": "Schema-Aware DPO Repair Baseline (Section 3)",
            "hardest_subset_sota_pct": 6.4,
        },
        "design_goals": {
            "G1": "Coverage across 4 schema-drift operators (rename, split, type-cast, foreign-key refactor) and 12 enterprise domains.",
            "G2": "Fine-grained 4x5 Phenomenon x Severity diagnostic matrix (20 evaluation cells).",
            "G3": "Automated AST migration generator requiring human review only on ambiguous semantic splits.",
            "G4": "Three-stage quality gate with execution sandbox parity and expert Cohen's kappa = 0.89.",
        },
        "research_questions": {
            "RQ1": "To what extent do current SQL agents degrade as schema evolution severity increases from Level 1 to Level 5? (Section 4.2)",
            "RQ2": "Which specific drift operators (column split vs. foreign-key refactor) differentiate frontier reasoning models from open-weight coders? (Section 4.3)",
            "RQ3": "How do schema-introspection tool calls and human database administrators compare against zero-shot prompting? (Section 4.4)",
        },
        "tables": {
            "Table1": {
                "title": "Comparison of SchemaDrift-Bench with 7 Prior Text-to-SQL Benchmarks",
                "section_ref": "Section 1",
                "prior_benchmarks_count": 7,
                "quote_verified": True,
            },
            "Table2": {
                "title": "Dataset Split Statistics, Drift Taxonomy Counts, and Annotator Agreement (kappa = 0.89)",
                "section_ref": "Section 2.3",
                "iaa_metric": "Cohen's kappa = 0.89",
            },
            "Table3": {
                "title": "Overall and Per-Severity Execution Accuracy Across 14 Models and Human Experts",
                "section_ref": "Section 4.2",
                "model_count": 14,
                "axes_covered": ["open_vs_closed", "model_scale", "architecture", "specialization"],
            },
        },
        "semantic_hue_map": {
            "Frontier_Closed": "blue",
            "Open_Weight_Coder": "emerald",
            "Static_Schema_Baseline": "rose",
            "Human_Expert": "amber",
        },
        "figures": [
            {
                "id": "Fig1",
                "title": "Running Example: Static-Schema Evaluation vs. SchemaDrift-Bench Multi-Turn Failure",
                "is_teaser": True,
                "teaser_paradigm": "running_example_failure_case",
                "running_example_anchor": "orders_v2 foreign-key split",
                "sketch_status": "pre_experiment",
                "placement": "full_width",
                "intended_latex_width_fraction": 0.98,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "study.running_example_drift",
                    "result.severity_tier_accuracy",
                ],
                "chalkboard_structure": "Left panel shows static benchmark pass on orders table; right panel shows silent join duplication after orders_v2 foreign-key split and corresponding accuracy collapse across severity tiers.",
                "causal_chain": "Panel (a) illustrates the concrete orders_v2 foreign-key split that breaks cached schema assumptions, and Panel (b) quantifies the resulting execution accuracy drop from Level 1 to Level 5.",
                "visual_takeaway": "Even top-performing static-SQL models drop from 82% to 6.4% execution accuracy when foreign-key splits occur mid-session.",
                "written_narrative_role": {
                    "why_interesting": "Production databases undergo continuous schema migrations that invalidate static prompt caches.",
                    "why_this_experiment": "Contrasting static query evaluation against mid-session foreign-key refactoring exposes silent join corruption.",
                    "what_we_conclude": "Static Text-to-SQL leaderboards overestimate production reliability by more than 40 percentage points.",
                    "transition_to_next_figure": "To evaluate this blind spot systematically, we next detail our 5-stage controlled schema-drift injection pipeline and quality gates (Fig2).",
                },
                "panels": [
                    {
                        "badge": "(a)",
                        "hypothesis": "Cached schema prompts generate invalid join paths when orders_v2 splits customer billing into a separate table.",
                        "primary_metric": "Multi-Turn SQL Execution Equivalence",
                        "axis_of_variation": "conceptual_mechanism",
                        "chart_type": "chalkboard_schematic",
                        "renderer": "diagram-design",
                        "entities": ["Static_Schema_Baseline", "Frontier_Closed"],
                        "sketch_status": "pre_experiment",
                    },
                    {
                        "badge": "(b)",
                        "hypothesis": "Execution accuracy degrades monotonically across drift severity Levels 1 to 5, reaching 6.4% on the hardest subset.",
                        "primary_metric": "Execution Accuracy (%)",
                        "axis_of_variation": "model_comparison",
                        "chart_type": "grouped_bar",
                        "renderer": "scientific-figure-making",
                        "entities": ["Frontier_Closed", "Open_Weight_Coder", "Human_Expert"],
                        "sketch_status": "pre_experiment",
                    },
                ],
            },
            {
                "id": "Fig2",
                "title": "Five-Stage Controlled Schema-Drift Construction Pipeline and Sample Counts",
                "is_teaser": False,
                "overview_paradigm": "pipeline",
                "component_boxes": [
                    "Reverse Schema-Migration Synthesis Pipeline",
                    "Fine-Grained Drift Diagnostic Protocol",
                ],
                "sketch_status": "pre_experiment",
                "placement": "column",
                "intended_latex_width_fraction": 0.48,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "study.pipeline_survival_counts",
                    "study.taxonomy_cell_distribution",
                ],
                "causal_chain": "Panel (a) traces sample filtering from 8,200 raw seeds to 4,800 verified dialogues across five QC gates, while Panel (b) shows the balanced 4x5 Phenomenon x Severity cell distribution.",
                "visual_takeaway": "Multi-stage execution filtering and expert arbitration retain 58.5% of candidate dialogues with uniform coverage across all 20 taxonomy cells.",
                "written_narrative_role": {
                    "why_interesting": "Synthetic benchmark generation risks introducing unsolvable queries or unbalanced difficulty tiers without deterministic verification.",
                    "why_this_experiment": "Tracking sample survival across all five pipeline gates alongside the 20-cell taxonomy distribution verifies dataset hygiene.",
                    "what_we_conclude": "The controlled injection pipeline guarantees executable ground-truth SQL and balanced severity stratification.",
                },
                "panels": [
                    {
                        "badge": "(a)",
                        "hypothesis": "Automated AST equivalence checking and human arbitration filter ambiguous schema migrations while preserving 4,800 verified dialogues.",
                        "primary_metric": "Pipeline Sample Survival Count (8,200 -> 4,800)",
                        "axis_of_variation": "conceptual_mechanism",
                        "chart_type": "process_flow_diagram",
                        "renderer": "diagram-design",
                        "entities": ["Frontier_Closed"],
                        "sketch_status": "pre_experiment",
                    },
                    {
                        "badge": "(b)",
                        "hypothesis": "Stratified sampling yields uniform sample counts across all 4 drift operators and 5 severity levels.",
                        "primary_metric": "Sample Count per Taxonomy Cell",
                        "axis_of_variation": "pairwise_correlation",
                        "chart_type": "clustered_heatmap",
                        "renderer": "scientific-figure-making",
                        "entities": ["Frontier_Closed", "Open_Weight_Coder"],
                        "sketch_status": "pre_experiment",
                    },
                ],
            },
        ],
    },
    "general_ml": {
        "paper_title": "Title of the Manuscript",
        "core_thesis": "One-sentence falsifiable core thesis of the paper.",
        "domain": "general_ml",
        "style_preset": "sophie_tw4",
        "outcome_framing": "winner",
        "dominant_dimensions": ["Higher", "Faster"],
        "decisive_validation_experiment": "Compare Spectral Manifold Projector against 8 test-time adaptation baselines across 4 non-stationary distribution shift benchmarks under a strict sub-millisecond latency budget.",
        "logic_skeleton": {
            "paper_type": "technique",
            "gap": "Prior test-time adaptation methods suffer from representation collapse under severe distribution shift and require expensive backward passes.",
            "problem": "Maintaining calibrated representations under non-stationary regime shifts without violating sub-millisecond online inference latency budgets.",
            "approach": "Decouple invariant spectral structure from transient shift noise via a single-pass Spectral Manifold Projector and Zero-Backward Online Calibration Gate.",
            "key_results": "Consistent accuracy improvements across 4 shift benchmarks against 8 baselines while dominating the latency-accuracy Pareto frontier.",
            "implications": "Enables zero-backward online adaptation for real-time streaming deployments with closed-form O(d log d) stability guarantees.",
            "limitations": [
                "Prior baseline methods suffer from representation collapse when distribution shift exceeds threshold tau.",
                "Existing test-time adaptation heuristics require expensive backward passes that violate real-time latency budgets.",
            ],
            "key_idea_or_goal": "Decouple invariant spectral structure from transient shift noise via a single-pass manifold projection module.",
            "challenges": [
                {
                    "id": "Ch1",
                    "description": "Separating task-relevant spectral modes from high-amplitude regime shift perturbations without target labels.",
                },
                {
                    "id": "Ch2",
                    "description": "Maintaining sub-millisecond inference latency across variable batch sizes during online deployment.",
                },
            ],
            "methodology_modules": [
                {
                    "name": "Spectral Manifold Projector",
                    "addresses_challenge_id": "Ch1",
                    "section_ref": "Section 3.1",
                },
                {
                    "name": "Zero-Backward Online Calibration Gate",
                    "addresses_challenge_id": "Ch2",
                    "section_ref": "Section 3.2",
                },
            ],
            "contributions": [
                {
                    "claim": "Propose the Spectral Manifold Projector framework that eliminates representation collapse under non-stationary regime shifts.",
                    "section_ref": "Section 3.1",
                },
                {
                    "claim": "Derive the Zero-Backward Online Calibration Gate with O(d log d) complexity and closed-form stability bounds.",
                    "section_ref": "Section 3.2",
                },
                {
                    "claim": "Evaluate across 4 shift benchmarks against 8 baselines, demonstrating consistent accuracy gains and Pareto-optimal latency.",
                    "section_ref": "Section 4",
                },
            ],
        },
        "semantic_hue_map": {
            "Proposed_Method": "blue",
            "Baseline_A": "rose",
            "Ablation_Variant": "emerald",
        },
        "figures": [
            {
                "id": "Fig1",
                "title": "Chalkboard Teaser: Conceptual Mechanism and Primary Empirical Gain",
                "is_teaser": True,
                "teaser_paradigm": "chalkboard_teaser",
                "running_example_anchor": "corrupted sensor stream tau > 0.5",
                "sketch_status": "pre_experiment",
                "placement": "full_width",
                "intended_latex_width_fraction": 0.98,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "study.mechanism_schematic",
                    "result.primary_benchmark_accuracy",
                ],
                "chalkboard_structure": "Top half shows the mechanistic diagram; bottom half shows the primary quantitative comparison.",
                "causal_chain": "Panel (a) introduces the failure mode of prior work, and Panel (b) demonstrates how the proposed mechanism resolves it.",
                "visual_takeaway": "Proposed method improves primary metric by X% over baseline across all regimes.",
                "written_narrative_role": {
                    "why_interesting": "Existing approaches fail under regime shifts due to uncalibrated representation collapse.",
                    "why_this_experiment": "Pairing the mechanistic architecture diagram with benchmark accuracy isolates the exact structural fix and its empirical payoff.",
                    "what_we_conclude": "The proposed mechanism eliminates representation collapse and yields consistent gains across all evaluated regimes.",
                    "transition_to_next_figure": "To verify which component drives this gain, we next decompose the mechanism through systematic ablations and Pareto tradeoff curves (Fig2).",
                },
                "panels": [
                    {
                        "badge": "(a)",
                        "hypothesis": "Prior baseline representations collapse when distribution shift exceeds threshold tau.",
                        "primary_metric": "Representation Flow Architecture",
                        "axis_of_variation": "conceptual_mechanism",
                        "chart_type": "chalkboard_schematic",
                        "renderer": "diagram-design",
                        "entities": ["Proposed_Method", "Baseline_A"],
                        "sketch_status": "pre_experiment",
                    },
                    {
                        "badge": "(b)",
                        "hypothesis": "Proposed method outperforms baseline on the primary benchmark.",
                        "primary_metric": "Benchmark Accuracy (%)",
                        "axis_of_variation": "model_comparison",
                        "chart_type": "grouped_bar",
                        "renderer": "scientific-figure-making",
                        "entities": ["Proposed_Method", "Baseline_A", "Ablation_Variant"],
                        "sketch_status": "pre_experiment",
                    },
                ],
            },
            {
                "id": "Fig2",
                "title": "Component Ablation and Multi-Objective Compute-Accuracy Tradeoff",
                "is_teaser": False,
                "overview_paradigm": "pipeline",
                "component_boxes": [
                    "Spectral Manifold Projector",
                    "Zero-Backward Online Calibration Gate",
                ],
                "sketch_status": "pre_experiment",
                "placement": "column",
                "intended_latex_width_fraction": 0.48,
                "max_panels": 4,
                "max_panels_per_row": 3,
                "max_categories_per_panel": 8,
                "max_series_per_panel": 4,
                "source_ids": [
                    "ablation.module_removal_delta",
                    "posthoc.compute_accuracy_pareto",
                ],
                "causal_chain": "Panel (a) ablates individual sub-modules to isolate marginal contributions, while Panel (b) maps the full Pareto frontier against compute latency.",
                "visual_takeaway": "Removing the core regularization term drops accuracy by Y%, whereas the full method dominates the compute-accuracy Pareto frontier.",
                "written_narrative_role": {
                    "why_interesting": "Practitioners must know whether accuracy gains come from structural inductive bias or brute-force compute scaling.",
                    "why_this_experiment": "Evaluating module ablations alongside latency-accuracy Pareto curves separates architectural contribution from computational cost.",
                    "what_we_conclude": "The core module accounts for the majority of the gain while adding negligible latency overhead.",
                },
                "panels": [
                    {
                        "badge": "(a)",
                        "hypothesis": "Removing the core module degrades performance toward the baseline.",
                        "primary_metric": "Ablation Delta Accuracy (%)",
                        "axis_of_variation": "model_comparison",
                        "chart_type": "ablation_bar",
                        "renderer": "scientific-figure-making",
                        "entities": ["Proposed_Method", "Ablation_Variant", "Baseline_A"],
                        "sketch_status": "pre_experiment",
                    },
                    {
                        "badge": "(b)",
                        "hypothesis": "Proposed method shifts the accuracy-latency Pareto frontier upward across model sizes.",
                        "primary_metric": "Validation Accuracy (%) vs. Latency (ms)",
                        "axis_of_variation": "multi_objective_tradeoff",
                        "chart_type": "pareto_frontier_2d",
                        "renderer": "scientific-figure-making",
                        "entities": ["Proposed_Method", "Baseline_A"],
                        "sketch_status": "pre_experiment",
                    },
                ],
            },
        ],
    },
}


def get_starter_template(domain: str = "mbr_ml") -> dict[str, Any]:
    """Return a complete, valid starter storyboard for mbr_ml, general_ml, or benchmark_ml."""
    key = domain if domain in DEFAULT_TEMPLATES else "general_ml"
    return copy.deepcopy(DEFAULT_TEMPLATES[key])


def _extract_paper_data_info(paper_data: dict[str, Any]) -> dict[str, Any]:
    """Extract normalized source_ids, metric entries, headline_metrics, and outcome_framing from paper_data.json."""
    source_entries: dict[str, dict[str, Any]] = {}
    valid_namespaces = ("result", "ablation", "posthoc", "final", "study")

    def _register_entry(sid: str, payload: Any) -> None:
        if not sid:
            return
        if isinstance(payload, dict):
            source_entries[sid] = payload
        elif isinstance(payload, (int, float)):
            source_entries[sid] = {"mean": float(payload), "value": float(payload)}
        else:
            source_entries[sid] = {"raw": payload}

    namespaces_obj = paper_data.get("namespaces")
    if isinstance(namespaces_obj, dict):
        for ns, ns_dict in namespaces_obj.items():
            if isinstance(ns_dict, dict):
                for key, val in ns_dict.items():
                    full_id = key if str(key).startswith(f"{ns}.") else f"{ns}.{key}"
                    _register_entry(full_id, val)

    for ns in valid_namespaces:
        ns_val = paper_data.get(ns) or paper_data.get(f"{ns}s")
        if isinstance(ns_val, dict):
            for key, val in ns_val.items():
                full_id = key if str(key).startswith(f"{ns}.") else f"{ns}.{key}"
                _register_entry(full_id, val)
        elif isinstance(ns_val, list):
            for item in ns_val:
                if isinstance(item, dict):
                    raw_id = str(item.get("source_id") or item.get("id") or item.get("name") or "").strip()
                    if raw_id:
                        full_id = raw_id if "." in raw_id else f"{ns}.{raw_id}"
                        _register_entry(full_id, item)

    for container_key in ("grounding_sources", "sources", "metrics", "entries"):
        container = paper_data.get(container_key)
        if isinstance(container, dict):
            for key, val in container.items():
                _register_entry(str(key).strip(), val)
        elif isinstance(container, list):
            for item in container:
                if isinstance(item, dict):
                    raw_id = str(item.get("source_id") or item.get("id") or "").strip()
                    if raw_id:
                        _register_entry(raw_id, item)
                elif isinstance(item, str) and item.strip():
                    _register_entry(item.strip(), {})

    fig_sources_raw = paper_data.get("figure_sources")
    fig_sources: dict[str, list[str]] = {}
    if isinstance(fig_sources_raw, dict):
        for fid_key, fval in fig_sources_raw.items():
            s_list: list[str] = []
            if isinstance(fval, list):
                s_list = [str(s).strip() for s in fval if str(s).strip()]
            elif isinstance(fval, dict) and isinstance(fval.get("source_ids"), list):
                s_list = [str(s).strip() for s in fval["source_ids"] if str(s).strip()]
            if s_list:
                fig_sources[str(fid_key).strip()] = s_list
                m_idx = re.match(r"^fig(\d+)\b", str(fid_key).strip(), flags=re.IGNORECASE)
                if m_idx:
                    fig_sources.setdefault(f"Fig{m_idx.group(1)}", s_list)
                for s_str in s_list:
                    if s_str not in source_entries:
                        _register_entry(s_str, {})

    outcome_framing = str(paper_data.get("outcome_framing", "")).strip()
    winner_obj = paper_data.get("winner") if isinstance(paper_data.get("winner"), dict) else {}
    control_obj = paper_data.get("control_best") if isinstance(paper_data.get("control_best"), dict) else {}

    if not outcome_framing:
        w_outcome = str(winner_obj.get("outcome", "")).strip()
        if w_outcome in VALID_OUTCOME_FRAMINGS:
            outcome_framing = w_outcome
        elif paper_data.get("winner") is None and "winner" in paper_data:
            outcome_framing = "null_result"
        else:
            outcome_framing = "winner"

    headline_metrics: dict[str, Any] = {}
    if control_obj:
        c_mean = control_obj.get("mean")
        c_std = control_obj.get("std", 0.0)
        c_entry = dict(control_obj)
        if isinstance(c_mean, (int, float)) and isinstance(c_std, (int, float)):
            c_entry.setdefault("formatted", f"{float(c_mean):.2f} ± {float(c_std):.2f}")
        headline_metrics["control_best"] = c_entry
        _register_entry("result.control_best", c_entry)

    if winner_obj:
        w_mean = winner_obj.get("mean")
        w_std = winner_obj.get("std", 0.0)
        w_entry = dict(winner_obj)
        if isinstance(w_mean, (int, float)) and isinstance(w_std, (int, float)):
            w_entry.setdefault("formatted", f"{float(w_mean):.2f} ± {float(w_std):.2f}")
        if "mean_delta" not in w_entry and "mean_delta_vs_control" in w_entry:
            w_entry["mean_delta"] = w_entry["mean_delta_vs_control"]
        elif (
            "mean_delta" not in w_entry
            and isinstance(w_mean, (int, float))
            and isinstance(control_obj.get("mean"), (int, float))
        ):
            w_entry["mean_delta"] = round(float(w_mean) - float(control_obj["mean"]), 6)
        headline_metrics["winner"] = w_entry
        _register_entry("result.winner", w_entry)

    if isinstance(paper_data.get("headline_metrics"), dict):
        for hk, hv in paper_data["headline_metrics"].items():
            headline_metrics.setdefault(hk, hv)

    return {
        "source_entries": source_entries,
        "outcome_framing": outcome_framing,
        "headline_metrics": headline_metrics,
        "figure_sources": fig_sources if isinstance(fig_sources, dict) else {},
    }


def apply_upstream_handoffs(
    template: dict[str, Any],
    idea_eval_path: str | None,
    survey_path: str | None,
    paper_data_path: str | None = None,
) -> None:
    """Populate starter storyboard fields from optional Stage 1 (survey), Stage 2A (idea_eval), and Stage 3 (paper_data) JSON artifacts."""
    if idea_eval_path:
        p = Path(idea_eval_path)
        if not p.is_file():
            raise FileNotFoundError(f"--from-idea-eval file not found: {idea_eval_path}")
        idea_data = json.loads(p.read_text(encoding="utf-8"))
        template["idea_eval_source"] = str(p)
        if idea_data.get("paper_title"):
            template["paper_title"] = idea_data["paper_title"]
        if idea_data.get("core_thesis"):
            template["core_thesis"] = idea_data["core_thesis"]
        norm_par = _normalize_paradigm(idea_data.get("paradigm"))
        if norm_par:
            template["paradigm"] = norm_par
        if isinstance(idea_data.get("dominant_dimensions"), list) and idea_data["dominant_dimensions"]:
            canon_dims = [
                _DOMINANT_DIMENSION_BY_LOWER.get(str(d).strip().lower(), str(d).strip())
                for d in idea_data["dominant_dimensions"][:2]
            ]
            template["dominant_dimensions"] = canon_dims
        dve_fmt = _format_dve_text(idea_data.get("decisive_validation_experiment"))
        if dve_fmt:
            template["decisive_validation_experiment"] = dve_fmt
        if isinstance(template.get("logic_skeleton"), dict):
            if isinstance(idea_data.get("key_idea_or_goal"), str):
                template["logic_skeleton"]["key_idea_or_goal"] = idea_data["key_idea_or_goal"]
            mapped_ptype = _normalize_idea_paper_type(idea_data.get("paper_type"))
            if mapped_ptype:
                template["logic_skeleton"]["paper_type"] = mapped_ptype
        idea_constraints: dict[str, Any] = {}
        for k in (
            "paradigm",
            "paper_type",
            "verdict",
            "grounds_status",
            "dominant_dimensions",
            "decisive_validation_experiment",
            "peripheral_confounders_to_ablate",
            "preregistered_failure_modes",
        ):
            if k in idea_data:
                if k == "paper_type":
                    idea_constraints[k] = _canonicalize_idea_paper_type_token(idea_data[k])
                elif k == "paradigm" and norm_par:
                    idea_constraints[k] = norm_par
                elif k == "decisive_validation_experiment" and isinstance(idea_data[k], dict):
                    idea_constraints[k] = dve_fmt or idea_data[k]
                else:
                    idea_constraints[k] = idea_data[k]
        if idea_constraints:
            template["idea_eval_constraints"] = idea_constraints

    if survey_path:
        p = Path(survey_path)
        if not p.is_file():
            raise FileNotFoundError(f"--from-survey file not found: {survey_path}")
        survey_data = json.loads(p.read_text(encoding="utf-8"))
        template["survey_source"] = str(p)
        if isinstance(template.get("logic_skeleton"), dict):
            lims: list[str] = []
            if isinstance(survey_data.get("limitations"), list):
                lims = [str(x).strip() for x in survey_data["limitations"][:3] if str(x).strip()]
            if not lims:
                for b_item in survey_data.get("baselines") or []:
                    if isinstance(b_item, dict):
                        val = str(b_item.get("limitation") or "").strip()
                        if val and val not in lims:
                            lims.append(val)
                        if len(lims) >= 3:
                            break
            if not lims:
                for cell in survey_data.get("empty_taxonomy_cells") or []:
                    val = str(cell.get("implication") or cell.get("cell") if isinstance(cell, dict) else cell).strip()
                    if val and val not in lims:
                        lims.append(val)
                    if len(lims) >= 3:
                        break
            if len(lims) < 3:
                for cclaim in survey_data.get("contested_claims") or []:
                    val = str(cclaim.get("claim") if isinstance(cclaim, dict) else cclaim).strip()
                    if val and val not in lims:
                        lims.append(val)
                    if len(lims) >= 3:
                        break
            if lims:
                template["logic_skeleton"]["limitations"] = lims[:3]

    if paper_data_path:
        p = Path(paper_data_path)
        if not p.is_file():
            raise FileNotFoundError(f"--from-paper-data file not found: {paper_data_path}")
        pd_raw = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(pd_raw, dict):
            pd_info = _extract_paper_data_info(pd_raw)
            template["paper_data_source"] = str(p)
            if pd_info["outcome_framing"]:
                template["outcome_framing"] = pd_info["outcome_framing"]
            if pd_info["headline_metrics"]:
                template["headline_metrics"] = pd_info["headline_metrics"]
            all_sids = list(pd_info["source_entries"].keys())
            fig_src_map = pd_info["figure_sources"]
            for idx, fig in enumerate(template.get("figures", [])):
                fid = fig.get("id", f"Fig{idx + 1}")
                if fid in fig_src_map and isinstance(fig_src_map[fid], list) and fig_src_map[fid]:
                    fig["source_ids"] = [str(x).strip() for x in fig_src_map[fid] if str(x).strip()]
                elif all_sids:
                    existing = [s for s in fig.get("source_ids", []) if s in pd_info["source_entries"]]
                    if existing:
                        fig["source_ids"] = existing
                    else:
                        start = idx % len(all_sids)
                        fig["source_ids"] = [all_sids[start]]


def _audit_logic_skeleton(
    skeleton: Any,
    errors: list[str],
    warnings: list[str],
    strict: bool = False,
) -> None:
    """Validate the logic_skeleton object (5-element spine + 4-edge bipartite invariants)."""
    if isinstance(skeleton, list):
        if len(skeleton) < 5:
            errors.append(
                f"[logic_skeleton] List-form logic_skeleton has {len(skeleton)} elements; requires 5 spine elements {list(LOGIC_SKELETON_SPINE_KEYS)}."
            )
        for idx, item in enumerate(skeleton):
            if isinstance(item, dict):
                txt = str(item.get("claim") or item.get("text") or item.get("description") or "").strip()
            else:
                txt = str(item).strip()
            if not txt:
                errors.append(f"[logic_skeleton] Spine element {idx + 1} must not be empty.")
        return

    if not isinstance(skeleton, dict):
        errors.append("'logic_skeleton' must be a JSON object.")
        return

    has_any_spine_key = any(k in skeleton for k in LOGIC_SKELETON_SPINE_KEYS)
    if strict or has_any_spine_key:
        for sk_key in LOGIC_SKELETON_SPINE_KEYS:
            val = str(skeleton.get(sk_key, "")).strip()
            if not val:
                errors.append(
                    f"[logic_skeleton] Missing or empty 5-element spine field '{sk_key}' (required: {list(LOGIC_SKELETON_SPINE_KEYS)})."
                )

    paper_type_raw = str(skeleton.get("paper_type", "")).strip()
    paper_type = _normalize_idea_paper_type(paper_type_raw) or paper_type_raw
    if paper_type not in VALID_PAPER_TYPES:
        errors.append(
            f"[logic_skeleton] Invalid 'paper_type'='{paper_type_raw}'. Valid: {sorted(VALID_PAPER_TYPES)}"
        )

    limitations = skeleton.get("limitations")
    if not isinstance(limitations, list) or not (1 <= len(limitations) <= 3):
        errors.append(
            "[logic_skeleton] 'limitations' must be a list of 1 to 3 specific prior-work limitations."
        )
    else:
        for idx, lim in enumerate(limitations, start=1):
            lim_str = str(lim.get("description", lim) if isinstance(lim, dict) else lim).strip()
            if not lim_str:
                errors.append(f"[logic_skeleton] Limitation {idx} must not be empty.")

    key_idea = str(skeleton.get("key_idea_or_goal", "")).strip()
    if not key_idea:
        errors.append("[logic_skeleton] Missing non-empty 'key_idea_or_goal'.")

    challenges = skeleton.get("challenges")
    challenge_ids: list[str] = []
    if not isinstance(challenges, list) or not (1 <= len(challenges) <= 3):
        errors.append(
            "[logic_skeleton] 'challenges' must be a list of 1 to 3 specific technical obstacles."
        )
    else:
        for idx, ch in enumerate(challenges, start=1):
            if isinstance(ch, dict):
                cid = str(ch.get("id", f"Ch{idx}")).strip()
                desc = str(ch.get("description") or ch.get("title") or ch.get("challenge") or "").strip()
            else:
                cid = f"Ch{idx}"
                desc = str(ch).strip()
            if not desc:
                errors.append(f"[logic_skeleton] Challenge {idx} ('{cid}') description must not be empty.")
            challenge_ids.append(cid)

    modules = skeleton.get("methodology_modules")
    if not isinstance(modules, list) or not (1 <= len(modules) <= 3):
        errors.append(
            "[logic_skeleton] 'methodology_modules' must be a list of 1 to 3 named methodology modules."
        )
    else:
        addressed_ids: list[str] = []
        for idx, mod in enumerate(modules, start=1):
            if not isinstance(mod, dict):
                errors.append(
                    f"[logic_skeleton] methodology_modules[{idx - 1}] must be a dict with 'name' and 'addresses_challenge_id'."
                )
                continue
            mname = str(mod.get("name", "")).strip()
            addr_id = str(mod.get("addresses_challenge_id", "")).strip()
            if not mname:
                errors.append(f"[logic_skeleton] methodology_modules[{idx - 1}] is missing a non-empty 'name'.")
            if not addr_id:
                errors.append(
                    f"[logic_skeleton] Module '{mname or idx}' is missing 'addresses_challenge_id' (Edge 3 bijection)."
                )
            else:
                addressed_ids.append(addr_id)

        if challenge_ids:
            if len(modules) != len(challenge_ids) or set(addressed_ids) != set(challenge_ids):
                errors.append(
                    f"[logic_skeleton] 1-to-1 Challenge <-> Module bijection failed: challenge IDs {challenge_ids} do not match module addresses_challenge_id {addressed_ids}."
                )

    contributions = skeleton.get("contributions")
    if not isinstance(contributions, list) or not (3 <= len(contributions) <= 4):
        errors.append(
            "[logic_skeleton] 'contributions' must be a list of 3 or 4 section-mapped contributions."
        )
    else:
        for idx, contrib in enumerate(contributions, start=1):
            if not isinstance(contrib, dict):
                errors.append(
                    f"[logic_skeleton] contributions[{idx - 1}] must be a dict with 'claim' and 'section_ref'."
                )
                continue
            claim = str(
                contrib.get("claim") or contrib.get("description") or contrib.get("text") or ""
            ).strip()
            sec_ref = str(contrib.get("section_ref") or contrib.get("target_section") or "").strip()
            if not claim:
                errors.append(f"[logic_skeleton] Contribution {idx} is missing a non-empty 'claim'.")
            elif VAGUE_CONTRIBUTION_RE.search(claim):
                errors.append(
                    f"[logic_skeleton] Contribution {idx} uses vague filler ('{claim}'). Name specific mechanisms, datasets, or metric gains."
                )
            if not sec_ref:
                errors.append(
                    f"[logic_skeleton] Contribution {idx} is missing 'section_ref' (e.g. 'Section 3.2')."
                )


def _audit_benchmark_track(
    data: dict[str, Any],
    errors: list[str],
    warnings: list[str],
) -> None:
    """Validate 5-pillar Benchmark architecture, G1..G4, RQ1..RQ3, and Table1..Table3."""
    pillars = data.get("five_pillars")
    if not isinstance(pillars, dict):
        errors.append(
            "[benchmark_ml] Missing 'five_pillars' dict (requires gap_pattern, construction_workflow, taxonomy_pattern, companion_method, hardest_subset_sota_pct)."
        )
    else:
        gap_pat = str(pillars.get("gap_pattern", "")).strip()
        if gap_pat not in VALID_BENCHMARK_GAP_PATTERNS:
            errors.append(
                f"[benchmark_ml] Invalid five_pillars.gap_pattern='{gap_pat}'. Valid: {sorted(VALID_BENCHMARK_GAP_PATTERNS)}"
            )
        wf = str(pillars.get("construction_workflow", "")).strip()
        if wf not in VALID_BENCHMARK_WORKFLOWS:
            errors.append(
                f"[benchmark_ml] Invalid five_pillars.construction_workflow='{wf}'. Valid: {sorted(VALID_BENCHMARK_WORKFLOWS)}"
            )
        tax = str(pillars.get("taxonomy_pattern", "")).strip()
            
        if tax not in VALID_BENCHMARK_TAXONOMIES:
            errors.append(
                f"[benchmark_ml] Invalid five_pillars.taxonomy_pattern='{tax}'. Valid: {sorted(VALID_BENCHMARK_TAXONOMIES)}"
            )
        if "companion_method" not in pillars:
            warnings.append(
                "[benchmark_ml] five_pillars.companion_method is omitted. Specify a companion baseline/method or false."
            )
        sota_pct = pillars.get("hardest_subset_sota_pct")
        if not isinstance(sota_pct, (int, float)):
            errors.append(
                "[benchmark_ml] five_pillars.hardest_subset_sota_pct must be a number (Ofir Press 0.1-9% hardest-subset target)."
            )
        elif sota_pct > 50.0:
            errors.append(
                f"[benchmark_ml] five_pillars.hardest_subset_sota_pct={sota_pct}% exceeds 50%; benchmark is too easy at launch."
            )
        elif sota_pct > 10.0:
            warnings.append(
                f"[benchmark_ml] five_pillars.hardest_subset_sota_pct={sota_pct}% exceeds Ofir Press <=10% hardest-subset calibration guideline."
            )

    goals = data.get("design_goals")
    if not isinstance(goals, dict):
        errors.append("[benchmark_ml] Missing 'design_goals' dict with keys G1, G2, G3, G4.")
    else:
        for g_key in ("G1", "G2", "G3", "G4"):
            if not str(goals.get(g_key, "")).strip():
                errors.append(f"[benchmark_ml] design_goals is missing non-empty '{g_key}'.")

    rqs = data.get("research_questions")
    if not isinstance(rqs, dict):
        errors.append("[benchmark_ml] Missing 'research_questions' dict with keys RQ1, RQ2, RQ3.")
    else:
        for rq_key in ("RQ1", "RQ2", "RQ3"):
            if not str(rqs.get(rq_key, "")).strip():
                errors.append(f"[benchmark_ml] research_questions is missing non-empty '{rq_key}'.")

    tables = data.get("tables")
    if not isinstance(tables, dict):
        errors.append("[benchmark_ml] Missing 'tables' dict with keys Table1, Table2, Table3.")
    else:
        for t_key in ("Table1", "Table2", "Table3"):
            if t_key not in tables or not tables[t_key]:
                errors.append(f"[benchmark_ml] tables is missing required '{t_key}' specification.")
        t3 = tables.get("Table3")
        if isinstance(t3, dict):
            m_count = t3.get("model_count")
            if isinstance(m_count, int) and m_count < 10:
                errors.append(
                    f"[benchmark_ml] tables.Table3.model_count={m_count} is below the >=10 model requirement across 4 evaluation axes."
                )


def _contains_placeholder_entity(name: str) -> bool:
    norm = name.strip().lower()
    return norm in PLACEHOLDER_ENTITY_TOKENS


def audit_storyboard(
    data: dict[str, Any],
    domain_override: str | None = None,
    idea_eval_path: str | None = None,
    survey_path: str | None = None,
    paper_data_path: str | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    """Run Sophie L. Wang's structural checks plus logic_skeleton, density budgets, and upstream handoff gates."""
    errors: list[str] = []
    warnings: list[str] = []

    ie_constraints: dict[str, Any] = {}
    if isinstance(data.get("idea_eval_constraints"), dict):
        ie_constraints.update(data["idea_eval_constraints"])

    if idea_eval_path:
        ie_file = Path(idea_eval_path)
        if not ie_file.exists():
            errors.append(f"--from-idea-eval file not found: {idea_eval_path}")
        else:
            try:
                ie_data = json.loads(ie_file.read_text(encoding="utf-8"))
                if isinstance(ie_data, dict):
                    ie_constraints.update(ie_data)
                verdict = str(ie_data.get("verdict", "")).strip().lower()
                grounds_status = str(ie_data.get("grounds_status", "")).strip().lower()
                if verdict in {"drop", "reject", "fatal_flaw", "reject_and_pivot"} or grounds_status == "data_refuted":
                    errors.append(
                        f"[idea_eval] Upstream idea_eval.json has blocking verdict='{verdict}' or grounds_status='{grounds_status}'. Resolve fatal flaws before storyboarding."
                    )
            except Exception as exc:
                errors.append(f"Failed to parse --from-idea-eval JSON: {exc}")

    raw_paradigm = data.get("paradigm") or ie_constraints.get("paradigm")
    if raw_paradigm is not None and str(raw_paradigm).strip():
        if _normalize_paradigm(raw_paradigm) is None:
            errors.append(
                f"[paradigm] Invalid paradigm '{raw_paradigm}'. Allowed: {sorted(set(CANONICAL_PARADIGM_MAP.values()))}."
            )

    # Validate dominant_dimensions and decisive_validation_experiment when present or in strict/idea_eval mode
    dom_dims = data.get("dominant_dimensions")
    if dom_dims is None and "dominant_dimensions" in ie_constraints:
        dom_dims = ie_constraints.get("dominant_dimensions")
    if dom_dims is not None or strict or idea_eval_path:
        if not isinstance(dom_dims, list) or not (1 <= len(dom_dims) <= 2):
            errors.append(
                f"[dominant_dimensions] Must be a list of 1 to 2 dimensions from {sorted(VALID_DOMINANT_DIMENSIONS)} (got {dom_dims!r})."
            )
        else:
            invalid_dims = [
                str(d)
                for d in dom_dims
                if str(d).strip().lower() not in _DOMINANT_DIMENSION_BY_LOWER
            ]
            if invalid_dims:
                errors.append(
                    f"[dominant_dimensions] Invalid dimension(s) {invalid_dims}. Allowed: {sorted(VALID_DOMINANT_DIMENSIONS)}."
                )
            if len({str(d).strip().lower() for d in dom_dims}) != len(dom_dims):
                errors.append("[dominant_dimensions] Dimensions must be distinct.")

    decisive_exp = data.get("decisive_validation_experiment")
    if decisive_exp is None and "decisive_validation_experiment" in ie_constraints:
        decisive_exp = ie_constraints.get("decisive_validation_experiment")
    if decisive_exp is not None or strict or idea_eval_path:
        exp_text = _format_dve_text(decisive_exp)
        if not exp_text:
            errors.append(
                "[decisive_validation_experiment] Missing or empty 'decisive_validation_experiment'."
            )

    if ie_constraints:
        confounders = ie_constraints.get("peripheral_confounders_to_ablate")
        if isinstance(confounders, list) and any(str(c).strip() for c in confounders):
            has_ablation_panel = any(
                p.get("chart_type") == "ablation_bar"
                or "ablat" in str(p.get("hypothesis", "")).lower()
                or "ablat" in str(p.get("primary_metric", "")).lower()
                or "ablat" in str(f.get("title", "")).lower()
                for f in data.get("figures", [])
                for p in f.get("panels", [])
            )
            if not has_ablation_panel:
                errors.append(
                    "[idea_eval] 'peripheral_confounders_to_ablate' is non-empty in idea_eval.json, but storyboard contains no ablation panel (chart_type='ablation_bar' or ablation hypothesis)."
                )
        fmodes = ie_constraints.get("preregistered_failure_modes")
        if isinstance(fmodes, list) and any(str(fm).strip() for fm in fmodes):
            has_boundary_coverage = (
                bool(isinstance(data.get("logic_skeleton"), dict) and data["logic_skeleton"].get("limitations"))
                or any(
                    p.get("axis_of_variation") in {"hyperparameter_sensitivity", "multi_objective_tradeoff"}
                    or any(
                        kw in str(p.get("hypothesis", "")).lower()
                        for kw in ("fail", "regime", "boundary", "degrad", "collapse", "shift", "ablat")
                    )
                    for f in data.get("figures", [])
                    for p in f.get("panels", [])
                )
            )
            if not has_boundary_coverage:
                warnings.append(
                    "[idea_eval] 'preregistered_failure_modes' is non-empty in idea_eval.json; include a boundary/sensitivity panel or logic_skeleton limitation."
                )

    if survey_path:
        sv_file = Path(survey_path)
        if not sv_file.exists():
            errors.append(f"--from-survey file not found: {survey_path}")
        else:
            try:
                sv_data = json.loads(sv_file.read_text(encoding="utf-8"))
                if not isinstance(sv_data, dict):
                    errors.append("[survey_handoff] --from-survey root must be a JSON object.")
                else:
                    sec41_keys = ("baselines", "topic", "bib_path", "provenance_path")
                    legacy_sv_keys = (
                        "research_questions",
                        "mece_axes",
                        "empty_taxonomy_cells",
                        "contested_claims",
                        "verified_frontier_methods",
                    )
                    has_sec41 = all(k in sv_data for k in sec41_keys)
                    has_legacy = all(k in sv_data for k in legacy_sv_keys)
                    if not (has_sec41 or has_legacy):
                        missing_sv = [k for k in sec41_keys if k not in sv_data]
                        errors.append(
                            f"[survey_handoff] --from-survey is missing required handoff keys: {missing_sv}"
                        )
            except Exception as exc:
                errors.append(f"Failed to parse --from-survey JSON: {exc}")

    pd_info: dict[str, Any] | None = None
    if paper_data_path:
        pd_file = Path(paper_data_path)
        if not pd_file.exists():
            errors.append(f"--from-paper-data file not found: {paper_data_path}")
        else:
            try:
                pd_raw = json.loads(pd_file.read_text(encoding="utf-8"))
                if not isinstance(pd_raw, dict):
                    errors.append("[paper_data] --from-paper-data root must be a JSON object.")
                else:
                    pd_info = _extract_paper_data_info(pd_raw)
            except Exception as exc:
                errors.append(f"Failed to parse --from-paper-data JSON: {exc}")

    if "logic_skeleton" in data:
        _audit_logic_skeleton(data["logic_skeleton"], errors, warnings, strict=strict)
    elif strict:
        errors.append("Missing required 'logic_skeleton' in strict audit mode.")

    if pd_info is not None:
        pd_framing = pd_info["outcome_framing"]
        sb_framing = str(data.get("outcome_framing", "winner")).strip()
        if pd_framing in DEGRADED_OUTCOME_FRAMINGS and sb_framing == "winner":
            errors.append(
                f"[paper_data] Storyboard outcome_framing='{sb_framing}' contradicts paper_data outcome_framing='{pd_framing}'. Reframe around negative/diagnostic/tradeoff findings."
            )
        sb_hm = data.get("headline_metrics")
        pd_hm = pd_info["headline_metrics"]
        if isinstance(sb_hm, dict) and pd_hm:
            for role_key in ("control_best", "winner"):
                if role_key in sb_hm and role_key in pd_hm:
                    sb_role = sb_hm[role_key]
                    pd_role = pd_hm[role_key]
                    if isinstance(sb_role, dict) and isinstance(pd_role, dict):
                        for num_key in ("mean", "std", "mean_delta", "mean_delta_vs_control"):
                            if num_key in sb_role and num_key in pd_role:
                                s_val = sb_role[num_key]
                                p_val = pd_role[num_key]
                                if isinstance(s_val, (int, float)) and isinstance(p_val, (int, float)):
                                    denom = max(abs(float(p_val)), 1e-9)
                                    if abs(float(s_val) - float(p_val)) / denom > 0.015:
                                        errors.append(
                                            f"[paper_data] headline_metrics.{role_key}.{num_key}={s_val} deviates >1.5% from paper_data value {p_val}."
                                        )

    effective_domain = domain_override or data.get("domain") or "mbr_ml"
    is_benchmark = (
        effective_domain == "benchmark_ml"
        or data.get("paper_track") == "benchmark"
        or (
            isinstance(data.get("logic_skeleton"), dict)
            and data["logic_skeleton"].get("paper_type") == "benchmark"
        )
    )
    if is_benchmark:
        _audit_benchmark_track(data, errors, warnings)

    hue_map = data.get("semantic_hue_map", {})
    if not hue_map:
        errors.append("Missing 'semantic_hue_map'. Map every recurring entity/method to a consistent hue.")
    for entity, hue in hue_map.items():
        if hue not in VALID_HUES:
            errors.append(
                f"Entity '{entity}' uses invalid hue '{hue}'. Valid Tailwind v4 hues: {sorted(VALID_HUES)}"
            )

    figures = data.get("figures", [])
    if not figures:
        errors.append("Storyboard contains no figures.")

    any_non_pre_experiment = False
    has_teaser = False
    num_figures = len(figures)

    for fig_idx, fig in enumerate(figures):
        fid = fig.get("id", f"Fig{fig_idx + 1}")
        is_last_figure = fig_idx == num_figures - 1
        panels = fig.get("panels", [])

        # Pre-plot figure density budget checks
        max_panels = fig.get("max_panels", MAX_PANELS_BUDGET)
        if not isinstance(max_panels, int) or isinstance(max_panels, bool) or not (1 <= max_panels <= MAX_PANELS_BUDGET):
            errors.append(
                f"[{fid}] Pre-plot density budget violation: 'max_panels'={max_panels!r} must be an integer between 1 and {MAX_PANELS_BUDGET}."
            )
        if len(panels) > MAX_PANELS_BUDGET or (isinstance(max_panels, int) and len(panels) > max_panels):
            errors.append(
                f"[{fid}] Pre-plot density budget violation: figure has {len(panels)} panels, exceeding max_panels={max_panels} (hard ceiling {MAX_PANELS_BUDGET})."
            )

        max_ppr = fig.get("max_panels_per_row", MAX_PANELS_PER_ROW_BUDGET)
        if not isinstance(max_ppr, int) or isinstance(max_ppr, bool) or not (1 <= max_ppr <= MAX_PANELS_PER_ROW_BUDGET):
            errors.append(
                f"[{fid}] Pre-plot density budget violation: 'max_panels_per_row'={max_ppr!r} must be an integer between 1 and {MAX_PANELS_PER_ROW_BUDGET}."
            )

        max_cat = fig.get("max_categories_per_panel", MAX_CATEGORIES_PER_PANEL_BUDGET)
        if not isinstance(max_cat, int) or isinstance(max_cat, bool) or not (1 <= max_cat <= MAX_CATEGORIES_PER_PANEL_BUDGET):
            errors.append(
                f"[{fid}] Pre-plot density budget violation: 'max_categories_per_panel'={max_cat!r} must be an integer between 1 and {MAX_CATEGORIES_PER_PANEL_BUDGET}."
            )

        max_ser = fig.get("max_series_per_panel", MAX_SERIES_PER_PANEL_BUDGET)
        if not isinstance(max_ser, int) or isinstance(max_ser, bool) or not (1 <= max_ser <= MAX_SERIES_PER_PANEL_BUDGET):
            errors.append(
                f"[{fid}] Pre-plot density budget violation: 'max_series_per_panel'={max_ser!r} must be an integer between 1 and {MAX_SERIES_PER_PANEL_BUDGET}."
            )

        source_ids = fig.get("source_ids")
        if (
            not isinstance(source_ids, list)
            or not source_ids
            or not all(isinstance(s, str) and s.strip() for s in source_ids)
        ):
            errors.append(
                f"[{fid}] Pre-plot density/grounding violation: 'source_ids' must be a non-empty list of non-empty source ID strings."
            )
        elif pd_info is not None and pd_info["source_entries"]:
            missing_sids = [s for s in source_ids if s not in pd_info["source_entries"]]
            if missing_sids:
                errors.append(
                    f"[{fid}] Figure 'source_ids' {missing_sids} not found in --from-paper-data grounding sources {sorted(pd_info['source_entries'].keys())}."
                )

        fig_status = fig.get("sketch_status")
        if fig_status is not None and fig_status not in VALID_SKETCH_STATUSES:
            errors.append(
                f"[{fid}] Invalid 'sketch_status'='{fig_status}'. Valid: {sorted(VALID_SKETCH_STATUSES)}"
            )
        fig_non_pre = fig_status is not None and fig_status != "pre_experiment"
        if fig_non_pre:
            any_non_pre_experiment = True

        if fig.get("is_teaser"):
            has_teaser = True
            if not str(fig.get("chalkboard_structure", "")).strip():
                errors.append(
                    f"[{fid}] Teaser figure must specify 'chalkboard_structure' (how mechanism + empirical proof are paired)."
                )

        teaser_paradigm = fig.get("teaser_paradigm")
        if teaser_paradigm is not None and teaser_paradigm not in VALID_TEASER_PARADIGMS:
            errors.append(
                f"[{fid}] Invalid 'teaser_paradigm'='{teaser_paradigm}'. Valid: {sorted(VALID_TEASER_PARADIGMS)}"
            )

        overview_paradigm = fig.get("overview_paradigm")
        if overview_paradigm is not None and overview_paradigm not in VALID_OVERVIEW_PARADIGMS:
            errors.append(
                f"[{fid}] Invalid 'overview_paradigm'='{overview_paradigm}'. Valid: {sorted(VALID_OVERVIEW_PARADIGMS)}"
            )

        fig_renderer = fig.get("renderer")
        if fig_renderer is not None and fig_renderer not in VALID_RENDERERS:
            errors.append(
                f"[{fid}] Invalid figure 'renderer'='{fig_renderer}'. Valid: {sorted(VALID_RENDERERS)}"
            )

        comp_boxes = fig.get("component_boxes")
        if comp_boxes is not None:
            if not isinstance(comp_boxes, list) or not comp_boxes:
                errors.append(f"[{fid}] 'component_boxes' must be a non-empty list of box names when provided.")
            else:
                for box in comp_boxes:
                    box_str = str(box).strip()
                    if not box_str:
                        errors.append(f"[{fid}] 'component_boxes' contains an empty box label.")
                    elif _contains_placeholder_entity(box_str):
                        if fig_non_pre:
                            errors.append(
                                f"[{fid}] Unreplaced placeholder box '{box_str}' in 'component_boxes' when sketch_status='{fig_status}'."
                            )
                        else:
                            warnings.append(
                                f"[{fid}] Placeholder box '{box_str}' in 'component_boxes'; replace before advancing sketch_status."
                            )

        anchor = fig.get("running_example_anchor")
        if anchor is not None:
            anchor_str = str(anchor).strip()
            if not anchor_str:
                errors.append(f"[{fid}] 'running_example_anchor' must not be an empty string.")
            elif _contains_placeholder_entity(anchor_str):
                if fig_non_pre:
                    errors.append(
                        f"[{fid}] Unreplaced placeholder '{anchor_str}' in 'running_example_anchor' when sketch_status='{fig_status}'."
                    )

        causal_chain = str(fig.get("causal_chain", "")).strip()
        if not causal_chain:
            errors.append(f"[{fid}] Missing 'causal_chain' explaining causal panel ordering (a) -> (b) -> (c).")
        elif "chronological" in causal_chain.lower() or "thời gian khám phá" in causal_chain.lower():
            errors.append(f"[{fid}] 'causal_chain' must follow causal mechanism, not chronological order of discovery.")

        visual_takeaway = str(fig.get("visual_takeaway", "")).strip()
        if not visual_takeaway:
            errors.append(f"[{fid}] Missing 'visual_takeaway' (Self-Contained Visual Narrative rule).")
        elif PLACEHOLDER_METRIC_RE.search(visual_takeaway):
            if fig_non_pre:
                errors.append(
                    f"[{fid}] Unreplaced placeholder metric ('X%' or 'Y%') in 'visual_takeaway' when sketch_status='{fig_status}'."
                )
            else:
                warnings.append(
                    f"[{fid}] 'visual_takeaway' contains placeholder metric ('X%' or 'Y%'); replace once experiment completes."
                )

        raw_written_role = fig.get("written_narrative_role")
        if isinstance(raw_written_role, dict):
            required_pillars = ["why_interesting", "why_this_experiment", "what_we_conclude"]
            for pillar in required_pillars:
                val = str(raw_written_role.get(pillar, "")).strip()
                if not val:
                    errors.append(
                        f"[{fid}] 'written_narrative_role.{pillar}' must be a non-empty string (3-Pillar Written Narrative rule)."
                    )
                elif visual_takeaway and val == visual_takeaway:
                    warnings.append(
                        f"[{fid}] 'written_narrative_role.{pillar}' is identical to 'visual_takeaway'. Keep visual takeaway focused on what the plot shows, and written role on why the experiment was chosen."
                    )

            transition_val = str(
                raw_written_role.get("transition_to_next_figure")
                or fig.get("transition_to_next_figure")
                or ""
            ).strip()
            if not is_last_figure and not transition_val:
                errors.append(
                    f"[{fid}] Non-final figure must provide a non-empty 'transition_to_next_figure' in 'written_narrative_role' to link the narrative arc."
                )
        elif isinstance(raw_written_role, str):
            written_role = raw_written_role.strip()
            if not written_role:
                errors.append(f"[{fid}] Missing 'written_narrative_role' (Parallel Written Narrative rule).")
            elif visual_takeaway and visual_takeaway == written_role:
                warnings.append(
                    f"[{fid}] 'visual_takeaway' and 'written_narrative_role' are identical. Keep visual takeaway focused on what the plot shows, and written role on why the experiment was chosen."
                )
        else:
            errors.append(
                f"[{fid}] Missing or invalid 'written_narrative_role'. Provide a 3-pillar dict {{'why_interesting', 'why_this_experiment', 'what_we_conclude', 'transition_to_next_figure'}} or a non-empty string."
            )

        if not panels:
            errors.append(f"[{fid}] Figure has no panels defined.")
        for panel in panels:
            badge = str(panel.get("badge", "(?)")).strip()
            hyp = str(panel.get("hypothesis", "")).strip()
            metric = str(panel.get("primary_metric", "")).strip()
            axis_var = str(panel.get("axis_of_variation", "")).strip()
            chart_type = str(panel.get("chart_type", "")).strip()

            p_cats = panel.get("categories")
            if isinstance(p_cats, list) and len(p_cats) > (max_cat if isinstance(max_cat, int) else MAX_CATEGORIES_PER_PANEL_BUDGET):
                errors.append(
                    f"[{fid} {badge}] Panel has {len(p_cats)} categories, exceeding max_categories_per_panel={max_cat}."
                )
            p_entities = panel.get("entities", [])
            if isinstance(p_entities, list) and len(p_entities) > (max_ser if isinstance(max_ser, int) else MAX_SERIES_PER_PANEL_BUDGET):
                errors.append(
                    f"[{fid} {badge}] Panel has {len(p_entities)} entities/series, exceeding max_series_per_panel={max_ser} (hard ceiling {MAX_SERIES_PER_PANEL_BUDGET})."
                )

            p_status = panel.get("sketch_status")
            if p_status is not None and p_status not in VALID_SKETCH_STATUSES:
                errors.append(
                    f"[{fid} {badge}] Invalid panel 'sketch_status'='{p_status}'. Valid: {sorted(VALID_SKETCH_STATUSES)}"
                )
            panel_effective_status = p_status or fig_status or "pre_experiment"
            panel_non_pre = panel_effective_status != "pre_experiment"
            if panel_non_pre:
                any_non_pre_experiment = True

            p_renderer = panel.get("renderer")
            if p_renderer is not None and p_renderer not in VALID_RENDERERS:
                errors.append(
                    f"[{fid} {badge}] Invalid panel 'renderer'='{p_renderer}'. Valid: {sorted(VALID_RENDERERS)}"
                )

            if "-" in badge and panel.get("is_small_multiple_grid") is not True:
                errors.append(
                    f"[{fid} {badge}] Panel badge '{badge}' spans a range ('-'), which violates atomic panel validation unless 'is_small_multiple_grid': true is set (all sub-panels in the range must share the exact same chart_type and axis_of_variation across targets)."
                )

            if " and " in metric and panel.get("dual_axis_justified") is not True:
                errors.append(
                    f"[{fid} {badge}] primary_metric '{metric}' combines two metrics (' and '), violating Sophie Wang's Single-Idea Rule unless 'dual_axis_justified': true is explicitly set."
                )

            if not hyp:
                errors.append(f"[{fid} {badge}] Missing falsifiable 'hypothesis' (Single-Idea Rule).")
            if not metric:
                errors.append(f"[{fid} {badge}] Missing 'primary_metric'.")
            if axis_var not in VALID_CHART_TYPES_BY_AXIS:
                errors.append(
                    f"[{fid} {badge}] Unknown 'axis_of_variation'='{axis_var}'. Valid: {sorted(VALID_CHART_TYPES_BY_AXIS)}"
                )
            else:
                allowed = VALID_CHART_TYPES_BY_AXIS[axis_var]
                if chart_type not in allowed:
                    warnings.append(
                        f"[{fid} {badge}] chart_type '{chart_type}' is unusual for axis_of_variation '{axis_var}'. Recommended: {sorted(allowed)}"
                    )

            for ent in p_entities:
                if ent not in hue_map:
                    errors.append(
                        f"[{fid} {badge}] Entity '{ent}' is not registered in top-level 'semantic_hue_map'."
                    )
                if _contains_placeholder_entity(ent):
                    if panel_non_pre:
                        errors.append(
                            f"[{fid} {badge}] Unreplaced placeholder entity '{ent}' when sketch_status='{panel_effective_status}'."
                        )
                    else:
                        warnings.append(
                            f"[{fid} {badge}] Panel uses placeholder entity '{ent}' in pre_experiment mode; replace with real method/entity name before plotting."
                        )

    for entity in hue_map:
        if _contains_placeholder_entity(entity) and any_non_pre_experiment:
            errors.append(
                f"Top-level 'semantic_hue_map' contains unreplaced placeholder entity '{entity}' while one or more figures/panels have advanced past 'pre_experiment'."
            )

    if "research_cutoff" in data:
        cutoff_val = data.get("research_cutoff")
        if not isinstance(cutoff_val, str) or not re.fullmatch(r"\d{4}-\d{2}(?:-\d{2})?", cutoff_val.strip()):
            errors.append(
                f"[research_cutoff] Invalid date format '{cutoff_val}'. Expected YYYY-MM or YYYY-MM-DD."
            )

    if "literature_plan" in data:
        lit_plan = data.get("literature_plan")
        if not isinstance(lit_plan, dict):
            errors.append("[literature_plan] Must be a JSON object.")
        else:
            if "intro_macro_queries" in lit_plan:
                imq = lit_plan.get("intro_macro_queries")
                if not isinstance(imq, list) or not all(isinstance(q, str) and q.strip() for q in imq):
                    errors.append("[literature_plan.intro_macro_queries] Must be a list of non-empty query strings.")
            if "related_work_clusters" in lit_plan:
                rwc = lit_plan.get("related_work_clusters")
                if not isinstance(rwc, list):
                    errors.append("[literature_plan.related_work_clusters] Must be a list of cluster objects.")
                else:
                    for c_idx, cl in enumerate(rwc):
                        if not isinstance(cl, dict):
                            errors.append(f"[literature_plan.related_work_clusters[{c_idx}]] Must be an object.")
                            continue
                        for req_k in ("cluster_name", "limitation_hypothesis", "bridge_to_ours"):
                            if not isinstance(cl.get(req_k), str) or not cl.get(req_k, "").strip():
                                errors.append(
                                    f"[literature_plan.related_work_clusters[{c_idx}]] Missing non-empty '{req_k}'."
                                )

    if "citation_hints" in data:
        c_hints = data.get("citation_hints")
        valid_hint_cats = {"baseline", "dataset", "metric", "optimizer", "backbone", "core_method", "background"}
        if not isinstance(c_hints, list):
            errors.append("[citation_hints] Must be a list of hint objects.")
        else:
            p0_count = 0
            for h_idx, h_obj in enumerate(c_hints):
                if not isinstance(h_obj, dict):
                    errors.append(f"[citation_hints[{h_idx}]] Must be a JSON object.")
                    continue
                if not isinstance(h_obj.get("entity"), str) or not h_obj.get("entity", "").strip():
                    errors.append(f"[citation_hints[{h_idx}]] Missing non-empty 'entity'.")
                h_cat = h_obj.get("category")
                if h_cat not in valid_hint_cats:
                    errors.append(
                        f"[citation_hints[{h_idx}]] Invalid 'category'='{h_cat}'. Allowed: {sorted(valid_hint_cats)}."
                    )
                h_prio = h_obj.get("priority")
                if h_prio not in {"P0", "P1"}:
                    errors.append(
                        f"[citation_hints[{h_idx}]] Invalid 'priority'='{h_prio}'. Allowed: ['P0', 'P1']."
                    )
                elif h_prio == "P0":
                    p0_count += 1
                if not isinstance(h_obj.get("hint_query"), str) or not h_obj.get("hint_query", "").strip():
                    errors.append(f"[citation_hints[{h_idx}]] Missing non-empty 'hint_query'.")
            if p0_count == 0:
                warnings.append(
                    "[citation_hints] 'citation_hints' is present but contains 0 'P0' (Must-Have) items."
                )

    if not has_teaser:
        warnings.append("No figure has 'is_teaser': true. Designate Figure 1 as the Chalkboard Teaser.")

    return {
        "passed": len(errors) == 0,
        "domain": effective_domain,
        "is_benchmark_track": is_benchmark,
        "has_logic_skeleton": "logic_skeleton" in data,
        "figure_count": len(figures),
        "panel_count": sum(len(f.get("panels", [])) for f in figures),
        "errors": errors,
        "warnings": warnings,
    }


def check_figure_manifests(
    target_path: str | Path,
    storyboard_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify post-plot <stem>.manifest.json or figure_manifest.json files against storyboard density budgets."""
    p = Path(target_path)
    errors: list[str] = []
    warnings: list[str] = []
    manifest_records: list[tuple[str, dict[str, Any]]] = []

    if not p.exists():
        return {
            "mode": "check_figure_manifests",
            "passed": False,
            "checked_count": 0,
            "errors": [f"Manifest path not found: {target_path}"],
            "warnings": [],
        }

    def _extract_manifest_items(mf_path: Path, loaded: Any) -> list[tuple[str, dict[str, Any]]]:
        items: list[tuple[str, dict[str, Any]]] = []
        seen_local: set[str] = set()

        def _push(lbl: str, rec: dict[str, Any]) -> None:
            fid_key = str(rec.get("figure_id") or lbl).strip().lower()
            if fid_key in seen_local:
                return
            seen_local.add(fid_key)
            items.append((lbl, rec))

        if isinstance(loaded, dict) and isinstance(loaded.get("manifests"), list) and loaded["manifests"]:
            for idx, item in enumerate(loaded["manifests"]):
                if isinstance(item, dict):
                    _push(f"{mf_path.name}[{idx}]", item)
        elif isinstance(loaded, dict) and isinstance(loaded.get("entries"), list) and loaded["entries"]:
            for idx, item in enumerate(loaded["entries"]):
                if isinstance(item, dict):
                    _push(f"{mf_path.name}[{idx}]", item)
        elif isinstance(loaded, dict) and isinstance(loaded.get("figures"), dict) and loaded["figures"]:
            for fk, item in loaded["figures"].items():
                if isinstance(item, dict):
                    _push(f"{mf_path.name}[{fk}]", item)
        elif isinstance(loaded, list):
            for idx, item in enumerate(loaded):
                if isinstance(item, dict):
                    _push(f"{mf_path.name}[{idx}]", item)
        elif isinstance(loaded, dict):
            _push(mf_path.name, loaded)
        else:
            errors.append(f"[{mf_path.name}] Manifest root must be a JSON object or list.")
        return items

    if p.is_dir():
        sidecar_files = sorted(
            f for f in p.rglob("*.manifest.json") if f.name != "figure_manifest.json"
        )
        agg_files = sorted(p.rglob("figure_manifest.json"))
        if not sidecar_files and not agg_files:
            errors.append(f"No *.manifest.json or figure_manifest.json files found in directory: {p}")

        sidecar_ids_by_dir: dict[Path, set[str]] = {}
        for mf in sidecar_files:
            dir_key = mf.parent.resolve()
            sidecar_ids_by_dir.setdefault(dir_key, set())
            stem_prefix = mf.name[: -len(".manifest.json")].strip().lower()
            if stem_prefix:
                sidecar_ids_by_dir[dir_key].add(stem_prefix)
            try:
                loaded = json.loads(mf.read_text(encoding="utf-8"))
                for lbl, rec in _extract_manifest_items(mf, loaded):
                    fid_low = str(rec.get("figure_id") or stem_prefix or lbl).strip().lower()
                    sidecar_ids_by_dir[dir_key].add(fid_low)
                    manifest_records.append((lbl, rec))
            except Exception as exc:
                errors.append(f"[{mf.name}] Failed to parse JSON: {exc}")

        for agg_mf in agg_files:
            dir_key = agg_mf.parent.resolve()
            covered_ids = sidecar_ids_by_dir.get(dir_key, set())
            try:
                loaded = json.loads(agg_mf.read_text(encoding="utf-8"))
                for lbl, rec in _extract_manifest_items(agg_mf, loaded):
                    fid_low = str(rec.get("figure_id") or lbl).strip().lower()
                    if fid_low in covered_ids:
                        continue
                    manifest_records.append((lbl, rec))
            except Exception as exc:
                errors.append(f"[{agg_mf.name}] Failed to parse JSON: {exc}")
    else:
        try:
            loaded = json.loads(p.read_text(encoding="utf-8"))
            manifest_records.extend(_extract_manifest_items(p, loaded))
        except Exception as exc:
            errors.append(f"[{p.name}] Failed to parse JSON: {exc}")

    sb_fig_map: dict[str, dict[str, Any]] = {}
    sb_fig_map_lower: dict[str, dict[str, Any]] = {}
    if isinstance(storyboard_data, dict):
        for fig in storyboard_data.get("figures", []):
            if isinstance(fig, dict) and fig.get("id"):
                fid_s = str(fig["id"]).strip()
                sb_fig_map[fid_s] = fig
                sb_fig_map_lower[fid_s.lower()] = fig

    matched_sb_ids: set[str] = set()

    for label, mf in manifest_records:
        fid = str(mf.get("figure_id") or label).strip()
        sb_fig = sb_fig_map.get(fid) or sb_fig_map_lower.get(fid.lower()) or {}
        if sb_fig_map:
            if not sb_fig:
                errors.append(
                    f"[{fid}] Manifest figure_id '{fid}' is not declared in storyboard.json ({sorted(sb_fig_map.keys())})."
                )
            else:
                matched_sb_ids.add(str(sb_fig["id"]).strip())

        panels_val = mf.get("n_panels", mf.get("panels", mf.get("panel_count", mf.get("max_panels"))))
        budget_panels = int(sb_fig.get("max_panels", MAX_PANELS_BUDGET))
        if not isinstance(panels_val, int) or isinstance(panels_val, bool) or panels_val < 1:
            errors.append(f"[{fid}] Manifest missing valid integer 'n_panels' / 'panels' count.")
        elif panels_val > min(MAX_PANELS_BUDGET, budget_panels):
            errors.append(
                f"[{fid}] Manifest n_panels={panels_val} exceeds density budget {min(MAX_PANELS_BUDGET, budget_panels)}."
            )

        ppr_val = mf.get("panels_per_row", mf.get("max_panels_per_row"))
        budget_ppr = int(sb_fig.get("max_panels_per_row", MAX_PANELS_PER_ROW_BUDGET))
        if ppr_val is not None:
            if not isinstance(ppr_val, int) or isinstance(ppr_val, bool) or ppr_val < 1:
                errors.append(f"[{fid}] Manifest 'panels_per_row' must be a positive integer.")
            elif ppr_val > min(MAX_PANELS_PER_ROW_BUDGET, budget_ppr):
                errors.append(
                    f"[{fid}] Manifest panels_per_row={ppr_val} exceeds density budget {min(MAX_PANELS_PER_ROW_BUDGET, budget_ppr)}."
                )
        elif "n_panels" not in mf:
            errors.append(f"[{fid}] Manifest missing valid integer 'panels_per_row'.")

        cat_val = mf.get("max_categories_per_panel", mf.get("max_categories"))
        cat_list = mf.get("categories_per_panel")
        if cat_val is None and isinstance(cat_list, list):
            int_cats = [x for x in cat_list if isinstance(x, int) and not isinstance(x, bool)]
            cat_val = max(int_cats) if int_cats else 0
        budget_cat = int(sb_fig.get("max_categories_per_panel", MAX_CATEGORIES_PER_PANEL_BUDGET))
        eff_cat_budget = min(MAX_CATEGORIES_PER_PANEL_BUDGET, budget_cat)
        if not isinstance(cat_val, int) or isinstance(cat_val, bool) or cat_val < 0:
            errors.append(f"[{fid}] Manifest missing valid integer 'max_categories_per_panel' / 'max_categories'.")
        elif cat_val > eff_cat_budget:
            errors.append(
                f"[{fid}] Manifest max_categories_per_panel={cat_val} exceeds density budget {eff_cat_budget}."
            )
        if isinstance(cat_list, list):
            for p_idx, c_item in enumerate(cat_list):
                if isinstance(c_item, int) and not isinstance(c_item, bool) and c_item > eff_cat_budget:
                    errors.append(
                        f"[{fid}] Manifest categories_per_panel[{p_idx}]={c_item} exceeds density budget {eff_cat_budget}."
                    )

        ser_val = mf.get("max_series_per_panel", mf.get("max_series"))
        ser_list = mf.get("series_per_panel")
        if ser_val is None and isinstance(ser_list, list):
            int_sers = [x for x in ser_list if isinstance(x, int) and not isinstance(x, bool)]
            ser_val = max(int_sers) if int_sers else None
        budget_ser = int(sb_fig.get("max_series_per_panel", MAX_SERIES_PER_PANEL_BUDGET))
        eff_ser_budget = min(MAX_SERIES_PER_PANEL_BUDGET, budget_ser)
        if not isinstance(ser_val, int) or isinstance(ser_val, bool) or ser_val < 1:
            errors.append(f"[{fid}] Manifest missing valid integer 'max_series_per_panel' / 'max_series'.")
        elif ser_val > eff_ser_budget:
            errors.append(
                f"[{fid}] Manifest max_series_per_panel={ser_val} exceeds density budget {eff_ser_budget}."
            )
        if isinstance(ser_list, list):
            for p_idx, s_item in enumerate(ser_list):
                if isinstance(s_item, int) and not isinstance(s_item, bool) and s_item > eff_ser_budget:
                    errors.append(
                        f"[{fid}] Manifest series_per_panel[{p_idx}]={s_item} exceeds density budget {eff_ser_budget}."
                    )

        has_status_field = False
        if "passed" in mf:
            has_status_field = True
            if mf.get("passed") is not True:
                errors.append(f"[{fid}] Manifest 'passed' must be True (got {mf.get('passed')!r}).")
        if "collisions_detected" in mf:
            has_status_field = True
            cd_val = mf.get("collisions_detected")
            if not isinstance(cd_val, int) or isinstance(cd_val, bool) or cd_val > 0 or cd_val < 0:
                errors.append(f"[{fid}] Manifest 'collisions_detected' must be 0 (got {cd_val!r}).")
        if "Collision_Audit_Passed" in mf:
            has_status_field = True
            if mf.get("Collision_Audit_Passed") is not True:
                errors.append(
                    f"[{fid}] Manifest 'Collision_Audit_Passed' must be True (got {mf.get('Collision_Audit_Passed')!r})."
                )
        if not has_status_field:
            errors.append(
                f"[{fid}] Manifest missing required collision/pass status ('passed', 'collisions_detected', or 'Collision_Audit_Passed')."
            )

        b_viols = mf.get("budget_violations")
        if isinstance(b_viols, list) and b_viols:
            errors.append(f"[{fid}] Manifest reports budget_violations: {b_viols}.")

        min_font = mf.get("min_font_size_pt")
        if isinstance(min_font, (int, float)) and not isinstance(min_font, bool) and float(min_font) < 8.0:
            errors.append(f"[{fid}] Manifest min_font_size_pt={min_font} is below the 8.0pt minimum.")
        est_font = mf.get("estimated_min_rendered_font_pt")
        if isinstance(est_font, (int, float)) and not isinstance(est_font, bool) and float(est_font) < 6.5:
            errors.append(
                f"[{fid}] Manifest estimated_min_rendered_font_pt={est_font} is below the 6.5pt rendered minimum."
            )
        max_lbl = mf.get("max_label_chars")
        if isinstance(max_lbl, int) and not isinstance(max_lbl, bool) and max_lbl > 28:
            errors.append(f"[{fid}] Manifest max_label_chars={max_lbl} exceeds the 28-character limit.")

        if "source_ids" in mf:
            sids = mf.get("source_ids")
            if not isinstance(sids, list) or not sids or not all(isinstance(s, str) and s.strip() for s in sids):
                errors.append(f"[{fid}] Manifest 'source_ids' must be a non-empty list of strings.")
            elif sb_fig.get("source_ids"):
                sb_sids = {str(x).strip() for x in sb_fig["source_ids"] if str(x).strip()}
                sb_real_sids = {s for s in sb_sids if not s.startswith("figure:")}
                mf_sids = {str(x).strip() for x in sids if str(x).strip()}
                is_default_fig_tag = all(s.startswith("figure:") for s in mf_sids)
                if sb_real_sids and is_default_fig_tag:
                    errors.append(
                        f"[{fid}] Manifest retains unbound placeholder source_ids {sorted(mf_sids)} while storyboard declares real source_ids {sorted(sb_real_sids)}."
                    )
                elif not is_default_fig_tag and not (mf_sids & sb_sids):
                    errors.append(
                        f"[{fid}] Manifest source_ids {sorted(mf_sids)} have no overlap with storyboard source_ids {sorted(sb_sids)}."
                    )

        dpi_val = mf.get("dpi")
        if dpi_val is not None and (not isinstance(dpi_val, (int, float)) or dpi_val < 300):
            errors.append(f"[{fid}] Manifest dpi={dpi_val!r} is below the 300 DPI publication minimum.")

    if p.is_dir() and isinstance(storyboard_data, dict):
        for fig in storyboard_data.get("figures", []):
            if not isinstance(fig, dict) or not fig.get("id"):
                continue
            req_id = str(fig["id"]).strip()
            fig_renderer = str(fig.get("renderer", "scientific-figure-making")).strip()
            panels = [pn for pn in (fig.get("panels") or []) if isinstance(pn, dict)]
            uses_sfm = fig_renderer == "scientific-figure-making" and (
                not panels
                or any(str(pn.get("renderer", fig_renderer)).strip() == "scientific-figure-making" for pn in panels)
            )
            if uses_sfm and req_id not in matched_sb_ids:
                errors.append(
                    f"[{req_id}] Storyboard scientific-figure-making figure '{req_id}' lacks a manifest in {p}."
                )

    return {
        "mode": "check_figure_manifests",
        "passed": len(errors) == 0,
        "checked_count": len(manifest_records),
        "errors": errors,
        "warnings": warnings,
    }


def render_markdown(data: dict[str, Any], audit: dict[str, Any]) -> str:
    """Render a human- and agent-readable Markdown Figure Storyboard."""
    lines: list[str] = []
    lines.append(f"# Figure-First Storyboard: {data.get('paper_title', 'Untitled')}")
    lines.append("")
    lines.append(f"- **Core Thesis:** {data.get('core_thesis', '')}")
    lines.append(f"- **Visual Style Preset:** `{data.get('style_preset', 'sophie_tw4')}`")
    status = "PASSED" if audit["passed"] else "FAILED"
    lines.append(
        f"- **Structural Audit Status:** **{status}** ({audit['figure_count']} figures, {audit['panel_count']} panel groups, {len(audit['errors'])} errors, {len(audit['warnings'])} warnings)"
    )
    lines.append("")

    if isinstance(data.get("logic_skeleton"), dict):
        sk = data["logic_skeleton"]
        lines.append("## 0. Paper Logic Skeleton (4-Edge Bipartite Gate)")
        lines.append("")
        lines.append(f"- **Paper Type:** `{sk.get('paper_type', 'technique')}`")
        lines.append(f"- **Key Idea / Goal:** {sk.get('key_idea_or_goal', '')}")
        lines.append("- **Limitations (`1..3`):**")
        for lim in sk.get("limitations", []):
            lines.append(f"  - {lim}")
        lines.append("- **Challenges <-> Methodology Modules (`1-to-1`):**")
        for mod in sk.get("methodology_modules", []):
            if isinstance(mod, dict):
                lines.append(
                    f"  - `{mod.get('addresses_challenge_id', '')}` -> **{mod.get('name', '')}** ({mod.get('section_ref', '')})"
                )
        lines.append("- **Section-Mapped Contributions (`3..4`):**")
        for c in sk.get("contributions", []):
            if isinstance(c, dict):
                lines.append(f"  - **{c.get('section_ref', '')}:** {c.get('claim', '')}")
        lines.append("")

    lines.append("## 1. Semantic Hue Lock Table (Tailwind v4 OKLCH 400/600)")
    lines.append("")
    lines.append("| Domain Entity / Method | Assigned Hue | Role Across All Figures |")
    lines.append("|---|---|---|")
    for ent, hue in data.get("semantic_hue_map", {}).items():
        lines.append(f"| `{ent}` | `{hue}` | Consistent `400`-fill / `600`-stroke across every panel |")
    lines.append("")

    lines.append("## 2. Parallel Narrative & Causal Panel Blueprint")
    lines.append("")
    for fig in data.get("figures", []):
        fid = fig.get("id", "Fig")
        title = fig.get("title", "")
        teaser_tag = " *(Chalkboard Teaser)*" if fig.get("is_teaser") else ""
        sketch_status = fig.get("sketch_status", "pre_experiment")
        lines.append(f"### {fid}: {title}{teaser_tag}")
        lines.append("")
        lines.append(f"- **Sketch Refutation Status:** `{sketch_status}`")
        if fig.get("teaser_paradigm"):
            lines.append(f"- **Teaser Paradigm:** `{fig['teaser_paradigm']}`")
        if fig.get("overview_paradigm"):
            lines.append(f"- **Overview Paradigm:** `{fig['overview_paradigm']}`")
        if fig.get("running_example_anchor"):
            lines.append(f"- **Running Example Anchor:** `{fig['running_example_anchor']}`")
        if fig.get("is_teaser") and fig.get("chalkboard_structure"):
            lines.append(f"- **Chalkboard Structure:** {fig['chalkboard_structure']}")
        lines.append(f"- **Causal Panel Order (`(a) -> (b) -> (c)`):** {fig.get('causal_chain', '')}")
        lines.append(f"- **Self-Contained Visual Takeaway (Figure + Caption Only):** {fig.get('visual_takeaway', '')}")

        raw_written = fig.get("written_narrative_role", "")
        if isinstance(raw_written, dict):
            lines.append("- **Complementary Written Narrative Role (3-Pillar Main Text):**")
            lines.append(f"  - *Why Interesting:* {raw_written.get('why_interesting', '')}")
            lines.append(f"  - *Why This Experiment:* {raw_written.get('why_this_experiment', '')}")
            lines.append(f"  - *What We Conclude:* {raw_written.get('what_we_conclude', '')}")
            transition = raw_written.get("transition_to_next_figure") or fig.get("transition_to_next_figure")
            if transition:
                lines.append(f"  - *Transition to Next Figure:* {transition}")
        else:
            lines.append(f"- **Complementary Written Narrative Role (Main Text):** {raw_written}")
            if fig.get("transition_to_next_figure"):
                lines.append(f"- **Transition to Next Figure:** {fig['transition_to_next_figure']}")

        lines.append("")
        lines.append(
            "| Panel | Falsifiable Hypothesis (Single-Idea Rule) | Primary Metric | Axis of Variation | Chart Archetype | Renderer | Atomic Flags | Sketch Status | Locked Entities |"
        )
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for p in fig.get("panels", []):
            ents = ", ".join(f"`{e}`" for e in p.get("entities", []))
            flags: list[str] = []
            if p.get("is_small_multiple_grid"):
                flags.append("`small_multiple_grid`")
            if p.get("dual_axis_justified"):
                flags.append("`dual_axis_justified`")
            flag_str = ", ".join(flags) if flags else "`atomic_1_idea`"
            p_status = p.get("sketch_status", sketch_status)
            p_renderer = p.get("renderer", fig.get("renderer", "scientific-figure-making"))
            lines.append(
                f"| **{p.get('badge', '')}** | {p.get('hypothesis', '')} | {p.get('primary_metric', '')} | `{p.get('axis_of_variation', '')}` | `{p.get('chart_type', '')}` | `{p_renderer}` | {flag_str} | `{p_status}` | {ents} |"
            )
        lines.append("")

    return "\n".join(lines)


def scaffold_plot_script(data: dict[str, Any]) -> str:
    """Generate a ready-to-run Python plotting scaffold matching the storyboard's figures, panels, and locked hues."""
    preset = data.get("style_preset", "sophie_tw4")
    hue_map = data.get("semantic_hue_map", {})
    lines = [
        "#!/usr/bin/env python3",
        f'"""Auto-generated Q1 plotting scaffold for: {data.get("paper_title", "Manuscript")}"""',
        "from pathlib import Path",
        "import sys",
        'sys.path.insert(0, r"~/.gemini/config/skills/scientific-figure-making\\scripts")',
        "import matplotlib.pyplot as plt",
        "from q1_style import SOPHIE_TW4_PALETTE, apply_q1_style, add_panel_badge, finalize_figure",
        "import q1_ml_diagnostics as q1_ml",
        "import q1_mbr_env_plots as q1_mbr",
        "",
        f"SEMANTIC_HUE_MAP = {json.dumps(hue_map, indent=4)}",
        "",
        "def render_all(out_dir: Path) -> None:",
        f'    apply_q1_style("{preset}")',
        "    out_dir.mkdir(parents=True, exist_ok=True)",
    ]
    for fig in data.get("figures", []):
        fid = fig.get("id", "FigX")
        panels = fig.get("panels", [])
        n_panels = max(len(panels), 1)
        fig_w = min(7.2, max(3.5, 2.4 * n_panels))
        sids = [str(s).strip() for s in (fig.get("source_ids") or []) if str(s).strip()]
        sids_kw = f", source_ids={json.dumps(sids)}" if sids else ""
        lines.append(f"    # --- {fid}: {fig.get('title', '')} ---")
        lines.append(f"    fig, axes = plt.subplots(1, {n_panels}, figsize=({fig_w:.1f}, 3.6), squeeze=False)")
        for idx, p in enumerate(panels):
            badge = p.get("badge", f"({chr(97 + idx)})")
            ctype = p.get("chart_type", "unknown")
            renderer = p.get("renderer", fig.get("renderer", "scientific-figure-making"))
            lines.append(f"    ax = axes[0, {idx}]  # {badge} chart_type={ctype} renderer={renderer}")
            lines.append("    ax.plot([0, 1], [0.2, 0.8], marker='o', label='Series 1')")
            lines.append("    ax.set_xticks([0, 1])")
            lines.append(f'    add_panel_badge(ax, "{badge}", loc="outside_tl")')
        lines.append(
            f'    finalize_figure(fig, out_dir / "{fid.lower()}", figure_id="{fid}"{sids_kw}, formats=("png", "pdf"), verify=True)'
        )
        lines.append("")
    lines.extend([
        'if __name__ == "__main__":',
        '    render_all(Path("."))',
    ])
    return "\n".join(lines)


UNSAFE_PICKLE_MODULES = {
    "os",
    "subprocess",
    "sys",
    "builtins",
    "__builtin__",
    "posix",
    "nt",
    "shutil",
    "socket",
    "pty",
    "commands",
    "importlib",
    "runpy",
}

UNSAFE_PICKLE_CALLABLES = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "system",
    "popen",
    "spawn",
    "fork",
    "kill",
}

FORBIDDEN_POSTHOC_PLAN_TOKENS = (
    "retrain",
    "evaluate.py",
    "train from scratch",
    "fine-tun",
    "finetun",
    "rerun evaluation",
    "run evaluation",
)

CHECKPOINT_SUFFIXES = {
    ".pt",
    ".pth",
    ".ckpt",
    ".bin",
    ".pkl",
    ".pickle",
    ".joblib",
    ".npy",
    ".npz",
    ".safetensors",
}


def _is_unsafe_pickle_target(mod_name: str, attr_name: str) -> bool:
    root_mod = mod_name.split(".")[0].strip()
    leaf_attr = attr_name.split(".")[-1].strip()
    return (
        root_mod in UNSAFE_PICKLE_MODULES
        or mod_name.strip() in UNSAFE_PICKLE_MODULES
        or leaf_attr in UNSAFE_PICKLE_CALLABLES
    )


def _scan_pickle_stream(stream: io.BufferedReader | io.BytesIO) -> tuple[bool, str | None]:
    """Inspect pickle opcodes, stack items, and memo registers via pickletools.genops without deserializing objects."""
    stack: list[Any] = []
    memo: dict[int | str, Any] = {}
    recent_strings: list[str] = []
    mark_sentinel = object()
    op_count = 0

    def _pop_to_mark() -> list[Any]:
        popped: list[Any] = []
        while stack:
            item = stack.pop()
            if item is mark_sentinel:
                break
            popped.append(item)
        popped.reverse()
        return popped

    for opcode, arg, pos in pickletools.genops(stream):
        op_count += 1
        op_name = opcode.name
        if op_name in {
            "SHORT_BINUNICODE",
            "BINUNICODE",
            "UNICODE",
            "STRING",
            "BINSTRING",
            "SHORT_BINSTRING",
            "BINUNICODE8",
        }:
            s_arg = str(arg or "")
            recent_strings.append(s_arg)
            stack.append(s_arg)
        elif op_name == "MARK":
            stack.append(mark_sentinel)
        elif op_name in {
            "NONE",
            "NEWTRUE",
            "NEWFALSE",
            "INT",
            "BININT",
            "BININT1",
            "BININT2",
            "LONG",
            "LONG1",
            "LONG4",
            "FLOAT",
            "BINFLOAT",
            "SHORT_BINBYTES",
            "BINBYTES",
            "BINBYTES8",
            "BYTEARRAY8",
            "EMPTY_LIST",
            "EMPTY_TUPLE",
            "EMPTY_DICT",
            "EMPTY_SET",
        }:
            stack.append(("SCALAR_OR_CONTAINER", op_name))
        elif op_name == "POP":
            if stack:
                stack.pop()
        elif op_name == "POP_MARK":
            _pop_to_mark()
        elif op_name == "DUP":
            if stack:
                stack.append(stack[-1])
        elif op_name == "TUPLE":
            stack.append(tuple(_pop_to_mark()))
        elif op_name in {"TUPLE1", "TUPLE2", "TUPLE3"}:
            arity = int(op_name[-1])
            elems = [stack.pop() if stack else None for _ in range(arity)]
            elems.reverse()
            stack.append(tuple(elems))
        elif op_name in {"LIST", "DICT", "FROZENSET"}:
            _pop_to_mark()
            stack.append(("CONTAINER", op_name))
        elif op_name in {"APPENDS", "SETITEMS", "ADDITEMS"}:
            _pop_to_mark()
        elif op_name in {"APPEND", "ADD"}:
            if stack:
                stack.pop()
        elif op_name == "SETITEM":
            for _ in range(2):
                if stack:
                    stack.pop()
        elif op_name in {"PUT", "BINPUT", "LONG_BINPUT"}:
            key: int | str = int(arg) if str(arg).lstrip("-").isdigit() else str(arg)
            if stack:
                memo[key] = stack[-1]
        elif op_name == "MEMOIZE":
            int_keys = [k for k in memo if isinstance(k, int)]
            next_idx = (max(int_keys) + 1) if int_keys else 0
            if stack:
                memo[next_idx] = stack[-1]
        elif op_name in {"GET", "BINGET", "LONG_BINGET"}:
            key = int(arg) if str(arg).lstrip("-").isdigit() else str(arg)
            val = memo.get(key)
            if isinstance(val, str):
                recent_strings.append(val)
            stack.append(val)
        elif op_name in {"GLOBAL", "INST"}:
            arg_str = str(arg or "")
            parts = [p.strip() for p in arg_str.split() if p.strip()]
            mod_part = parts[0] if len(parts) >= 1 else ""
            attr_part = parts[1] if len(parts) >= 2 else ""
            if any(_is_unsafe_pickle_target(p, p) for p in parts) or _is_unsafe_pickle_target(mod_part, attr_part):
                return (
                    False,
                    f"Unsafe pickle {op_name} call to restricted target ({arg_str!r}) at byte offset {pos}.",
                )
            if op_name == "INST":
                _pop_to_mark()
            stack.append(("GLOBAL_REF", mod_part, attr_part))
        elif op_name == "STACK_GLOBAL":
            attr_obj = stack.pop() if stack else (recent_strings[-1] if len(recent_strings) >= 1 else "")
            mod_obj = stack.pop() if stack else (recent_strings[-2] if len(recent_strings) >= 2 else "")
            mod_name = mod_obj if isinstance(mod_obj, str) else ""
            attr_name = attr_obj if isinstance(attr_obj, str) else ""
            if _is_unsafe_pickle_target(mod_name, attr_name):
                return (
                    False,
                    f"Unsafe pickle STACK_GLOBAL call to ({mod_name!r}, {attr_name!r}) at byte offset {pos}.",
                )
            stack.append(("GLOBAL_REF", mod_name, attr_name))
        elif op_name in {"REDUCE", "NEWOBJ", "NEWOBJ_EX", "BUILD"}:
            pop_count = 3 if op_name == "NEWOBJ_EX" else 2
            popped_call = [stack.pop() if stack else None for _ in range(pop_count)]
            for item in popped_call:
                if isinstance(item, tuple) and len(item) == 3 and item[0] == "GLOBAL_REF":
                    if _is_unsafe_pickle_target(str(item[1]), str(item[2])):
                        return (
                            False,
                            f"Unsafe pickle {op_name} invocation of ({item[1]!r}, {item[2]!r}) at byte offset {pos}.",
                        )
                elif isinstance(item, str) and _is_unsafe_pickle_target(item, item):
                    return (
                        False,
                        f"Unsafe pickle {op_name} invocation following restricted target ({item!r}) at byte offset {pos}.",
                    )
            for s_val in recent_strings[-2:]:
                if _is_unsafe_pickle_target(s_val, s_val):
                    return (
                        False,
                        f"Unsafe pickle {op_name} invocation following restricted target ({s_val!r}) at byte offset {pos}.",
                    )
            stack.append(("CALL_RESULT", op_name))
    if op_count == 0:
        return False, "Pickle stream contains zero opcodes."
    return True, None


def validate_checkpoint_loadable(path: Path | str) -> tuple[bool, str | None]:
    """Validate checkpoint structure and safety without executing untrusted code."""
    ckpt_path = Path(path)
    if not ckpt_path.exists() or not ckpt_path.is_file() or ckpt_path.is_symlink():
        return False, f"Checkpoint file is missing or is a symlink: {ckpt_path}"
    file_size = ckpt_path.stat().st_size
    if file_size <= 0:
        return False, f"Checkpoint file is empty (0 bytes): {ckpt_path}"

    suffix = ckpt_path.suffix.lower()
    try:
        if suffix == ".safetensors":
            with ckpt_path.open("rb") as handle:
                header_len_bytes = handle.read(8)
                if len(header_len_bytes) != 8:
                    return False, "Invalid .safetensors checkpoint: header is shorter than 8 bytes."
                header_len = struct.unpack("<Q", header_len_bytes)[0]
                if header_len <= 1 or header_len > file_size - 8:
                    return (
                        False,
                        f"Invalid .safetensors checkpoint: header length {header_len} out of bounds for file size {file_size}.",
                    )
                meta_raw = handle.read(header_len).decode("utf-8")
                meta = json.loads(meta_raw)
                if not isinstance(meta, dict) or not meta:
                    return False, "Invalid .safetensors checkpoint: JSON metadata header must be a non-empty object."
                for k, v in meta.items():
                    if k == "__metadata__":
                        if not isinstance(v, dict):
                            return False, "Invalid .safetensors '__metadata__': must be a JSON object."
                        continue
                    if not isinstance(v, dict) or not all(
                        req in v for req in ("dtype", "shape", "data_offsets")
                    ):
                        return (
                            False,
                            f"Invalid .safetensors tensor entry '{k}': missing dtype, shape, or data_offsets.",
                        )
            return True, None

        if suffix == ".npy":
            import numpy as np

            arr = np.load(ckpt_path, allow_pickle=False, mmap_mode="r")
            _ = arr.shape, arr.dtype
            return True, None

        if suffix == ".npz":
            import numpy as np

            if not zipfile.is_zipfile(ckpt_path):
                return False, "Invalid .npz checkpoint: file is not a valid ZIP archive."
            with np.load(ckpt_path, allow_pickle=False) as npz_archive:
                if not npz_archive.files:
                    return False, "Invalid .npz checkpoint: archive contains no arrays."
                for arr_key in npz_archive.files:
                    _ = npz_archive[arr_key].shape
            return True, None

        if suffix in {".pkl", ".pickle", ".joblib", ".pt", ".pth", ".ckpt", ".bin"}:
            if zipfile.is_zipfile(ckpt_path):
                with zipfile.ZipFile(ckpt_path, "r") as zf:
                    names = zf.namelist()
                    if not names:
                        return False, "Checkpoint ZIP archive is empty."
                    pkl_members = [n for n in names if n.endswith((".pkl", ".pickle"))]
                    if not pkl_members:
                        return False, "Checkpoint ZIP archive contains no .pkl metadata stream."
                    for member in pkl_members:
                        ok, err = _scan_pickle_stream(io.BytesIO(zf.read(member)))
                        if not ok:
                            return False, f"In archive member '{member}': {err}"
                return True, None
            with ckpt_path.open("rb") as handle:
                return _scan_pickle_stream(handle)

        if suffix == ".json":
            json.loads(ckpt_path.read_text(encoding="utf-8"))
            return True, None

        with ckpt_path.open("rb") as handle:
            return _scan_pickle_stream(handle)
    except Exception as exc:
        return False, f"Checkpoint not loadable ({ckpt_path.name}): {exc}"


def _resolve_posthoc_artifact(base_dir: Path, bundle_parent: Path, artifact: str) -> Path | None:
    """Resolve a required_artifacts path safely without symlink or parent-directory traversal."""
    norm = artifact.strip()
    if norm.startswith("task_bundle/"):
        norm = norm[len("task_bundle/") :]
    if not norm:
        return None
    rel = Path(norm)
    if rel.is_absolute() or ".." in rel.parts:
        return None

    search_roots = [base_dir.resolve()]
    if bundle_parent.resolve() not in search_roots:
        search_roots.append(bundle_parent.resolve())

    for root in search_roots:
        for prefix in ("", "program_0/", "reference_program/"):
            sub_rel = Path(f"{prefix}{norm}") if prefix else rel
            curr = root
            symlink_hit = False
            for part in sub_rel.parts:
                curr = curr / part
                if curr.is_symlink():
                    symlink_hit = True
                    break
            if symlink_hit:
                continue
            try:
                curr.resolve(strict=False).relative_to(root)
            except ValueError:
                continue
            if curr.exists():
                return curr
    return None


def audit_posthoc_bundle(
    bundle_data: Any,
    bundle_path: Path,
    base_dir: Path | None = None,
    check_checkpoint: str | None = None,
) -> dict[str, Any]:
    """Audit a Stage 4/5 post-hoc analysis bundle for analysis-only execution, family diversity, artifact existence, and safe checkpoints."""
    errors: list[str] = []
    warnings: list[str] = []

    if isinstance(bundle_data, list):
        candidates = bundle_data
    elif isinstance(bundle_data, dict):
        candidates = (
            bundle_data.get("candidates")
            if isinstance(bundle_data.get("candidates"), list)
            else (
                bundle_data.get("analyses")
                if isinstance(bundle_data.get("analyses"), list)
                else bundle_data.get("posthoc_analyses")
            )
        )
        if candidates is None and (
            "family" in bundle_data or "requires_retrain" in bundle_data or "implementation_plan" in bundle_data
        ):
            candidates = [bundle_data]
    else:
        candidates = None

    if not isinstance(candidates, list) or not candidates:
        errors.append(
            "Post-hoc bundle must contain a non-empty list of candidate analyses under 'candidates' or 'analyses'."
        )
        candidates = []

    if base_dir is not None:
        effective_base_dir = base_dir.resolve()
    elif isinstance(bundle_data, dict) and bundle_data.get("base_dir"):
        raw_bd = Path(str(bundle_data["base_dir"]))
        effective_base_dir = (
            raw_bd if raw_bd.is_absolute() else (bundle_path.parent / raw_bd)
        ).resolve()
    else:
        effective_base_dir = bundle_path.parent.resolve()

    checkpoint_results: list[dict[str, Any]] = []
    if check_checkpoint:
        ok, err = validate_checkpoint_loadable(Path(check_checkpoint))
        checkpoint_results.append({"path": check_checkpoint, "loadable": ok, "error": err})
        if not ok:
            errors.append(f"[check_checkpoint] {err}")

    if isinstance(bundle_data, dict) and bundle_data.get("checkpoint_path"):
        raw_cp = str(bundle_data["checkpoint_path"]).strip()
        resolved_cp = _resolve_posthoc_artifact(effective_base_dir, bundle_path.parent, raw_cp)
        target_cp = resolved_cp if resolved_cp is not None else (effective_base_dir / raw_cp)
        ok, err = validate_checkpoint_loadable(target_cp)
        checkpoint_results.append({"path": str(target_cp), "loadable": ok, "error": err})
        if not ok:
            errors.append(f"[bundle.checkpoint_path] {err}")

    seen_ids: set[str] = set()
    seen_families: set[str] = set()
    accepted_ids: list[str] = []

    for idx, cand in enumerate(candidates, start=1):
        if not isinstance(cand, dict):
            errors.append(f"[candidate_{idx}] Candidate entry must be a JSON object.")
            continue

        cid = str(cand.get("id") or cand.get("analysis_id") or f"candidate_{idx}").strip()
        if cid in seen_ids:
            errors.append(f"[{cid}] Duplicate candidate analysis ID '{cid}'.")
        seen_ids.add(cid)

        cand_errors_before = len(errors)

        req_retrain = cand.get("requires_retrain")
        if req_retrain is not False:
            errors.append(
                f"[{cid}] 'requires_retrain' must be False on every post-hoc analysis candidate (got {req_retrain!r})."
            )

        family = str(cand.get("family", "")).strip()
        if not family:
            errors.append(f"[{cid}] Missing non-empty 'family'.")
        else:
            fam_low = family.lower()
            if fam_low == "ablation" or "ablation" in fam_low:
                errors.append(
                    f"[{cid}] Blocked analysis family '{family}': post-hoc bundle excludes 'ablation' families (family.lower() != 'ablation')."
                )
            elif cand.get("selected", True) is not False:
                if fam_low in seen_families:
                    errors.append(
                        f"[{cid}] Duplicate analysis family '{family}' violates seen_families diversity gate (at most one selected analysis per family)."
                    )
                else:
                    seen_families.add(fam_low)

        plan_parts: list[str] = []
        for field_key in ("implementation_plan", "plan", "script", "command", "description", "hypothesis"):
            val = cand.get(field_key)
            if isinstance(val, list):
                plan_parts.extend(str(x) for x in val)
            elif isinstance(val, str):
                plan_parts.append(val)
        combined_plan_low = " ".join(plan_parts).lower()
        matched_forbidden = [
            tok for tok in FORBIDDEN_POSTHOC_PLAN_TOKENS if tok in combined_plan_low
        ]
        if matched_forbidden:
            errors.append(
                f"[{cid}] Plan text contains forbidden retraining/evaluator execution token(s): {matched_forbidden}."
            )

        req_artifacts = cand.get("required_artifacts")
        if req_artifacts is not None:
            if not isinstance(req_artifacts, list):
                errors.append(f"[{cid}] 'required_artifacts' must be a list of file paths.")
            else:
                for art in req_artifacts:
                    art_str = str(art).strip()
                    resolved_art = _resolve_posthoc_artifact(
                        effective_base_dir, bundle_path.parent, art_str
                    )
                    if resolved_art is None or not resolved_art.exists():
                        errors.append(
                            f"[{cid}] Declared required_artifact '{art_str}' does not exist on disk (base_dir='{effective_base_dir}')."
                        )
                    elif resolved_art.suffix.lower() in CHECKPOINT_SUFFIXES:
                        ok, err = validate_checkpoint_loadable(resolved_art)
                        checkpoint_results.append(
                            {"path": str(resolved_art), "loadable": ok, "error": err}
                        )
                        if not ok:
                            errors.append(
                                f"[{cid}] Required checkpoint artifact '{art_str}' failed loadability validation: {err}"
                            )

        if len(errors) == cand_errors_before and cand.get("selected", True) is not False:
            accepted_ids.append(cid)

    return {
        "mode": "audit_posthoc_bundle",
        "passed": len(errors) == 0,
        "bundle_path": str(bundle_path),
        "base_dir": str(effective_base_dir),
        "candidate_count": len(candidates),
        "accepted_ids": accepted_ids,
        "seen_families": sorted(seen_families),
        "checkpoint_validations": checkpoint_results,
        "errors": errors,
        "warnings": warnings,
    }


def run_self_test() -> dict[str, Any]:
    """Run built-in verification checks for storyboard_audit.py."""
    import tempfile

    checks: list[dict[str, Any]] = []
    all_passed = True

    def _record(name: str, ok: bool, detail: str = "") -> None:
        nonlocal all_passed
        if not ok:
            all_passed = False
        checks.append({"check": name, "passed": ok, "detail": detail})

    # 1. All starter templates (including mbr_ml) pass strict audit with 0 errors
    for dom in ("mbr_ml", "general_ml", "benchmark_ml"):
        tpl = get_starter_template(dom)
        rep = audit_storyboard(tpl, domain_override=dom, strict=True)
        _record(
            f"starter_template_{dom}_strict",
            rep["passed"] and len(rep["errors"]) == 0,
            f"errors={rep['errors']}",
        )

    # 2. Dominant dimensions and decisive_validation_experiment validation
    bad_dims = get_starter_template("mbr_ml")
    bad_dims["dominant_dimensions"] = ["Higher", "Faster", "Cheaper"]
    bad_dims["decisive_validation_experiment"] = ""
    rep_dims = audit_storyboard(bad_dims, strict=True)
    _record(
        "dominant_dimensions_and_decisive_exp_gate",
        not rep_dims["passed"]
        and any("dominant_dimensions" in e for e in rep_dims["errors"])
        and any("decisive_validation_experiment" in e for e in rep_dims["errors"]),
        f"errors={rep_dims['errors']}",
    )

    # 3. Pre-plot figure density budget enforcement
    bad_density = get_starter_template("mbr_ml")
    bad_density["figures"][0]["max_panels"] = 6
    bad_density["figures"][0]["max_panels_per_row"] = 4
    bad_density["figures"][0]["max_categories_per_panel"] = 12
    bad_density["figures"][0]["max_series_per_panel"] = 6
    bad_density["figures"][0]["source_ids"] = []
    rep_density = audit_storyboard(bad_density, strict=True)
    _record(
        "pre_plot_density_budget_gate",
        not rep_density["passed"] and len(rep_density["errors"]) >= 5,
        f"error_count={len(rep_density['errors'])}",
    )

    # 4. --from-paper-data handoff and validation + --check-figure-manifests
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        pd_path = tmp / "paper_data.json"
        pd_payload = {
            "schema_version": "1.0",
            "outcome_framing": "winner",
            "control_best": {"node_id": "DNN", "mean": 1.84, "std": 0.21, "n": 5},
            "winner": {
                "node_id": "RF",
                "outcome": "winner",
                "mean": 1.12,
                "std": 0.09,
                "n": 5,
                "mean_delta_vs_control": -0.72,
            },
            "namespaces": {
                "result": {
                    "cod_removal": {"mean": 93.4, "std": 1.8},
                    "tp_removal": {"mean": 81.2, "std": 3.4},
                    "tn_removal": {"mean": 78.6, "std": 2.9},
                    "rf_parity_test": {"mean": 0.94, "std": 0.02},
                    "rf_residuals_kde": {"mean": 0.01, "std": 0.08},
                },
                "study": {
                    "feature_distributions": {"mean": 18.0, "std": 0.0},
                    "pearson_correlation_matrix": {"mean": 0.42, "std": 0.15},
                },
                "ablation": {
                    "cv_fold_stability": {"mean": 1.12, "std": 0.09},
                    "capacity_complexity_curve": {"mean": 1.15, "std": 0.10},
                },
                "posthoc": {
                    "shap_importance": {"mean": 0.38, "std": 0.05},
                    "pdp_2d_operating_windows": {"mean": 1.05, "std": 0.07},
                },
            },
        }
        pd_path.write_text(json.dumps(pd_payload, indent=2), encoding="utf-8")

        sb = get_starter_template("mbr_ml")
        apply_upstream_handoffs(sb, None, None, str(pd_path))
        rep_pd = audit_storyboard(sb, paper_data_path=str(pd_path), strict=True)
        _record(
            "from_paper_data_valid",
            rep_pd["passed"],
            f"errors={rep_pd['errors']}",
        )

        # Degraded framing mismatch test
        pd_deg_path = tmp / "paper_data_degraded.json"
        pd_deg_payload = dict(pd_payload, outcome_framing="null_result")
        pd_deg_path.write_text(json.dumps(pd_deg_payload, indent=2), encoding="utf-8")
        rep_pd_deg = audit_storyboard(sb, paper_data_path=str(pd_deg_path), strict=True)
        _record(
            "from_paper_data_framing_mismatch_blocked",
            not rep_pd_deg["passed"] and any("outcome_framing" in e for e in rep_pd_deg["errors"]),
            f"errors={rep_pd_deg['errors']}",
        )

        # Figure manifest check (valid + invalid)
        mf_good = tmp / "Fig1.manifest.json"
        mf_good.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "figure_id": "Fig1",
                    "panels": 3,
                    "panels_per_row": 3,
                    "max_categories": 5,
                    "max_series": 2,
                    "Direct_Labeling_Applied": True,
                    "Stats_Annotated": True,
                    "Collision_Audit_Passed": True,
                    "source_ids": ["result.cod_removal"],
                    "files": ["Fig1.pdf", "Fig1.png"],
                    "dpi": 600,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        rep_mf_good = check_figure_manifests(mf_good, storyboard_data=sb)
        _record("check_figure_manifests_good", rep_mf_good["passed"], f"errors={rep_mf_good['errors']}")

        mf_bad = tmp / "Fig2.manifest.json"
        mf_bad.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "figure_id": "Fig2",
                    "panels": 6,
                    "panels_per_row": 4,
                    "max_categories": 10,
                    "max_series": 5,
                    "Collision_Audit_Passed": False,
                    "source_ids": [],
                    "dpi": 150,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        rep_mf_bad = check_figure_manifests(mf_bad, storyboard_data=sb)
        _record(
            "check_figure_manifests_bad_blocked",
            not rep_mf_bad["passed"] and len(rep_mf_bad["errors"]) >= 5,
            f"errors={rep_mf_bad['errors']}",
        )

        # Stage 5 BRIEF Section 4.8 manifest check (valid + invalid)
        mf_s48_good = tmp / "Fig1_s48.manifest.json"
        mf_s48_good.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "figure_id": "Fig1",
                    "pdf_path": "Fig1.pdf",
                    "png_path": "Fig1.png",
                    "n_panels": 3,
                    "series_per_panel": [2, 2, 1],
                    "max_series_per_panel": 2,
                    "categories_per_panel": [4, 5, 3],
                    "max_categories_per_panel": 5,
                    "min_font_size_pt": 9.0,
                    "estimated_min_rendered_font_pt": 7.5,
                    "max_label_chars": 22,
                    "collisions_detected": 0,
                    "collision_pairs": [],
                    "budget_violations": [],
                    "passed": True,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        rep_s48_good = check_figure_manifests(mf_s48_good, storyboard_data=sb)
        _record("check_figure_manifests_section48_good", rep_s48_good["passed"], f"errors={rep_s48_good['errors']}")

        mf_s48_bad = tmp / "Fig2_s48.manifest.json"
        mf_s48_bad.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "figure_id": "Fig2",
                    "n_panels": 5,
                    "series_per_panel": [6, 2],
                    "max_series_per_panel": 6,
                    "categories_per_panel": [9, 3],
                    "max_categories_per_panel": 9,
                    "min_font_size_pt": 7.0,
                    "estimated_min_rendered_font_pt": 6.0,
                    "max_label_chars": 34,
                    "collisions_detected": 2,
                    "budget_violations": ["n_panels (5) > 4"],
                    "passed": False,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        rep_s48_bad = check_figure_manifests(mf_s48_bad, storyboard_data=sb)
        _record(
            "check_figure_manifests_section48_bad_blocked",
            not rep_s48_bad["passed"] and len(rep_s48_bad["errors"]) >= 6,
            f"errors={rep_s48_bad['errors']}",
        )

        # Seam A: dict decisive_validation_experiment, Novel Method normalization, Non-STEM dims & paradigm
        ie_non_stem = tmp / "idea_eval_econ.json"
        ie_non_stem.write_text(
            json.dumps(
                {
                    "paper_title": "Monetary Shock Transmission via High-Frequency IV",
                    "core_thesis": "Futures-window surprises isolate regional bank credit contraction.",
                    "paradigm": "Finance_Economics",
                    "paper_type": "Novel Method",
                    "verdict": "strong_accept",
                    "grounds_status": "empirical_grounded",
                    "dominant_dimensions": ["Identification quality", "Economic magnitude"],
                    "decisive_validation_experiment": {
                        "baseline_cite_key": "romer2004",
                        "hypothesis": "FOMC window IV reduces attenuation bias",
                        "threshold": "F > 25",
                    },
                    "peripheral_confounders_to_ablate": [],
                    "preregistered_failure_modes": ["ZLB compression", "Thin futures liquidity"],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        sb_econ = get_starter_template("mbr_ml")
        apply_upstream_handoffs(sb_econ, str(ie_non_stem), None, None)
        rep_econ = audit_storyboard(sb_econ, idea_eval_path=str(ie_non_stem), strict=True)
        _record(
            "seam_a_non_stem_dict_dve_and_paper_type",
            rep_econ["passed"]
            and sb_econ["logic_skeleton"]["paper_type"] == "technique"
            and isinstance(sb_econ["decisive_validation_experiment"], str)
            and "romer2004" in sb_econ["decisive_validation_experiment"],
            f"errors={rep_econ['errors']}",
        )

        # Seam C: memoized pickle ('os', 'system') + STACK_GLOBAL blocked
        evil_memo_pkl = (
            b"\x80\x04\x8c\x02osq\x000\x8c\x06systemq\x010"
            b"\x8c\x04math0\x8c\x04sqrt0h\x00h\x01\x93\x8c\x04echo\x85R."
        )
        evil_ckpt = tmp / "evil_memo.pt"
        evil_ckpt.write_bytes(evil_memo_pkl)
        ok_evil, err_evil = validate_checkpoint_loadable(evil_ckpt)
        _record(
            "pickle_memo_stack_global_blocked",
            (not ok_evil) and err_evil is not None and "STACK_GLOBAL" in err_evil,
            f"err={err_evil}",
        )

        # Optional research_cutoff, literature_plan, and citation_hints validation (valid & malformed)
        sb_lit_ok = get_starter_template("mbr_ml")
        sb_lit_ok["research_cutoff"] = "2026-10"
        sb_lit_ok["literature_plan"] = {
            "intro_macro_queries": ["MBR fouling control review"],
            "related_work_clusters": [
                {
                    "cluster_name": "Mechanistic Models",
                    "limitation_hypothesis": "Static stoichiometry fails under SRT shifts",
                    "bridge_to_ours": "Regime-sequestered RF adapts across SRT shifts",
                }
            ],
        }
        sb_lit_ok["citation_hints"] = [
            {
                "entity": "AdamW",
                "category": "optimizer",
                "priority": "P0",
                "hint_query": "research paper introducing 'AdamW'",
            }
        ]
        rep_lit_ok = audit_storyboard(sb_lit_ok, strict=True)
        _record(
            "optional_research_cutoff_and_citation_hints_valid",
            rep_lit_ok["passed"],
            f"errors={rep_lit_ok['errors']}",
        )

        sb_lit_bad = copy.deepcopy(sb_lit_ok)
        sb_lit_bad["research_cutoff"] = "Oct-2026"
        sb_lit_bad["citation_hints"] = [
            {"entity": "", "category": "unknown", "priority": "P9", "hint_query": ""}
        ]
        rep_lit_bad = audit_storyboard(sb_lit_bad, strict=True)
        _record(
            "optional_research_cutoff_and_citation_hints_malformed",
            (not rep_lit_bad["passed"]) and len(rep_lit_bad["errors"]) >= 4,
            f"errors={rep_lit_bad['errors']}",
        )

    return {
        "mode": "self_test",
        "passed": all_passed,
        "total_checks": len(checks),
        "checks": checks,
    }


def main() -> None:
    argv = [a for a in sys.argv[1:] if a != "self-test"]
    run_st = "self-test" in sys.argv[1:]

    parser = argparse.ArgumentParser(description="Figure-First Paper Storyboard Auditor")
    parser.add_argument(
        "--init",
        nargs="?",
        const="storyboard.json",
        default=None,
        type=str,
        help="Write a starter storyboard JSON file to this path (default: storyboard.json)",
    )
    parser.add_argument(
        "--domain",
        "--type",
        dest="domain",
        type=str,
        default=None,
        choices=["mbr_ml", "general_ml", "benchmark_ml"],
        help="Starter template or audit domain (mbr_ml, general_ml, benchmark_ml)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Enforce strict 5-element logic_skeleton spine, dominant_dimensions, decisive_validation_experiment, and density budgets",
    )
    parser.add_argument(
        "--from-idea-eval",
        "--idea-eval",
        dest="from_idea_eval",
        type=str,
        default=None,
        help="Optional Stage 2A idea_eval.json path to seed --init or validate on --audit",
    )
    parser.add_argument(
        "--from-survey",
        type=str,
        default=None,
        help="Optional Stage 1 survey_handoff.json path to seed --init or validate on --audit",
    )
    parser.add_argument(
        "--from-paper-data",
        "--paper-data",
        dest="from_paper_data",
        type=str,
        default=None,
        help="Optional Stage 3 paper_data.json path to populate/validate figure source_ids, headline_metrics, and outcome_framing",
    )
    parser.add_argument(
        "--check-figure-manifests",
        type=str,
        default=None,
        help="Verify post-plot <stem>.manifest.json or figure_manifest.json files against storyboard density budgets",
    )
    parser.add_argument(
        "--storyboard",
        type=str,
        default=None,
        help="Optional storyboard.json path when running --check-figure-manifests or --from-paper-data",
    )
    parser.add_argument("--audit", type=str, help="Audit an existing storyboard JSON file")
    parser.add_argument(
        "--audit-posthoc-bundle",
        type=str,
        help="Audit a post-hoc analysis bundle JSON file (requires_retrain=False, family!='ablation', seen_families diversity, required_artifacts existence)",
    )
    parser.add_argument(
        "--base-dir",
        type=str,
        default=None,
        help="Optional base directory for resolving required_artifacts in --audit-posthoc-bundle",
    )
    parser.add_argument(
        "--check-checkpoint",
        type=str,
        default=None,
        help="Validate checkpoint loadability and safety (.pt/.pth/.ckpt/.pkl via pickletools.genops, .npy/.npz via allow_pickle=False, .safetensors 8-byte header)",
    )
    parser.add_argument("--render-md", type=str, help="Render a storyboard JSON file to Markdown")
    parser.add_argument(
        "--scaffold-plots",
        type=str,
        help="Generate a Python plotting script scaffold from a storyboard JSON file",
    )
    parser.add_argument(
        "--list-chart-types",
        action="store_true",
        help="Print all 47 unique validated chart archetypes across 9 axes of variation",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in self-test suite",
    )
    parser.add_argument("--out", type=str, help="Output path for --init, --from-paper-data, --render-md, or --scaffold-plots")
    args = parser.parse_args(argv)

    if run_st or args.self_test:
        report = run_self_test()
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    for flag_label, raw_p in (
        ("--from-idea-eval", args.from_idea_eval),
        ("--from-survey", args.from_survey),
        ("--from-paper-data", args.from_paper_data),
        ("--storyboard", args.storyboard),
        ("--audit", args.audit),
        ("--scaffold-plots", args.scaffold_plots),
        ("--render-md", args.render_md),
    ):
        if raw_p and not Path(raw_p).is_file():
            print(
                json.dumps(
                    {
                        "passed": False,
                        "errors": [f"{flag_label} file not found: {raw_p}"],
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            sys.exit(1)

    if args.check_figure_manifests:
        sb_data: dict[str, Any] | None = None
        sb_path = args.storyboard or args.audit
        if sb_path:
            sb_data = json.loads(Path(sb_path).read_text(encoding="utf-8"))
        report = check_figure_manifests(args.check_figure_manifests, storyboard_data=sb_data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.audit_posthoc_bundle:
        bundle_p = Path(args.audit_posthoc_bundle)
        if not bundle_p.exists():
            print(
                json.dumps(
                    {
                        "mode": "audit_posthoc_bundle",
                        "passed": False,
                        "errors": [f"Bundle file not found: {args.audit_posthoc_bundle}"],
                    },
                    indent=2,
                )
            )
            sys.exit(1)
        b_data = json.loads(bundle_p.read_text(encoding="utf-8"))
        b_dir = Path(args.base_dir) if args.base_dir else None
        report = audit_posthoc_bundle(
            b_data,
            bundle_path=bundle_p,
            base_dir=b_dir,
            check_checkpoint=args.check_checkpoint,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.check_checkpoint:
        ok, err = validate_checkpoint_loadable(Path(args.check_checkpoint))
        report = {
            "mode": "check_checkpoint",
            "path": args.check_checkpoint,
            "passed": ok,
            "error": err,
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not ok:
            sys.exit(1)
        return

    if args.list_chart_types:
        out_dict = {k: sorted(v) for k, v in VALID_CHART_TYPES_BY_AXIS.items()}
        total = sum(len(v) for v in out_dict.values())
        unique_total = len({ct for v in out_dict.values() for ct in v})
        print(
            json.dumps(
                {
                    "total_chart_types": total,
                    "unique_chart_types": unique_total,
                    "axes": out_dict,
                },
                indent=2,
            )
        )
        return

    if args.scaffold_plots:
        src = Path(args.scaffold_plots)
        data = json.loads(src.read_text(encoding="utf-8"))
        code = scaffold_plot_script(data)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(code, encoding="utf-8")
            print(json.dumps({"scaffolded": str(out_path)}, indent=2))
        else:
            print(code)
        return

    if args.init:
        target_str = args.out if (args.init == "storyboard.json" and args.out) else args.init
        target = Path(target_str)
        target.parent.mkdir(parents=True, exist_ok=True)
        init_domain = args.domain or "mbr_ml"
        template = get_starter_template(init_domain)
        apply_upstream_handoffs(
            template,
            args.from_idea_eval,
            args.from_survey,
            args.from_paper_data,
        )
        target.write_text(json.dumps(template, indent=2, ensure_ascii=False), encoding="utf-8")
        if args.audit or args.strict:
            report = audit_storyboard(
                template,
                domain_override=init_domain,
                idea_eval_path=args.from_idea_eval,
                survey_path=args.from_survey,
                paper_data_path=args.from_paper_data,
                strict=args.strict,
            )
            report["initialized"] = str(target)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            if not report["passed"]:
                sys.exit(1)
        else:
            print(json.dumps({"initialized": str(target), "domain": init_domain}, indent=2))
        return

    if args.audit or args.from_paper_data:
        src_path = args.audit or args.storyboard
        if src_path:
            data = json.loads(Path(src_path).read_text(encoding="utf-8"))
        else:
            data = get_starter_template(args.domain or "mbr_ml")
        if args.from_paper_data and (not src_path or args.out or (args.storyboard and not args.audit)):
            apply_upstream_handoffs(data, args.from_idea_eval, args.from_survey, args.from_paper_data)
            out_p = Path(args.out or args.storyboard or "storyboard.json")
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        report = audit_storyboard(
            data,
            domain_override=args.domain,
            idea_eval_path=args.from_idea_eval,
            survey_path=args.from_survey,
            paper_data_path=args.from_paper_data,
            strict=args.strict,
        )
        if not src_path:
            report["initialized"] = str(Path(args.out or "storyboard.json"))
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.render_md:
        src = Path(args.render_md)
        data = json.loads(src.read_text(encoding="utf-8"))
        report = audit_storyboard(
            data,
            domain_override=args.domain,
            idea_eval_path=args.from_idea_eval,
            survey_path=args.from_survey,
            paper_data_path=args.from_paper_data,
            strict=args.strict,
        )
        md = render_markdown(data, report)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(md, encoding="utf-8")
            print(json.dumps({"rendered": str(out_path), "passed": report["passed"]}, indent=2))
        else:
            print(md)
        return

    parser.print_help()


if __name__ == "__main__":
    main()

"""Q1 Machine Learning Diagnostics & Advanced Archetype Primitives (q1_ml_diagnostics.py).

Promotes working primitives from JWPE 2026 (Jeon et al., 110865) and Water M047 into a reusable
library module and CLI tool:
1. filter_true_measurements      - Drops forward-filled (ffill) flat-line duplicates and extreme spikes.
2. draw_polar_rose               - Multi-target polar grouped bar chart with central donut badge.
3. plot_parity_error_cones       - Parity scatter with ±10%/±20% error cones and metric callout banner.
4. plot_hybrid_error_violin      - Violin + boxplot + color-mapped beeswarm + monospace stats card.
5. plot_3d_error_v_funnel        - Dual 3D error V-funnel + 2D residual ±1σ/±2σ sigma trend plot.
6. plot_taylor_diagram           - First-quadrant polar Taylor diagram with centered RMSE contours.
7. plot_conformal_pi_timeseries  - Uncertainty quantification 90% PI band + regime shock markers.
8. plot_local_waterfall          - Local feature attribution waterfall breakdown.
9. plot_pareto_frontier_2d       - 2D multi-objective Pareto optimal frontier with knee annotation.

CLI usage:
    python q1_ml_diagnostics.py --check-ffill <csv_path> --col <col_name>
    python q1_ml_diagnostics.py --demo-jwpe <out_dir>
    python q1_ml_diagnostics.py --demo-archetypes <out_dir>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
import numpy as np
import pandas as pd
from scipy.stats import iqr, skew

from q1_style import SOPHIE_TW4_PALETTE, add_panel_badge, apply_q1_style, finalize_figure, save_q1


# ---------------------------------------------------------------------------
# 1. Data Integrity & Anti-Interpolated Measurement Filter
# ---------------------------------------------------------------------------

def filter_true_measurements(
    df: pd.DataFrame,
    col: str,
    diff_tol: float = 1e-9,
    clip_quantiles: tuple[float, float] = (0.0, 0.99),
) -> tuple[pd.Index, dict[str, int]]:
    """Detect and remove forward-filled (ffill) flat-line duplicates and extreme data-entry spikes."""
    if col not in df.columns:
        raise KeyError(f"Column '{col}' not found in DataFrame.")

    s = pd.to_numeric(df[col], errors="coerce")
    total_rows = int(len(s))
    non_na_mask = s.notna()
    non_na_rows = int(non_na_mask.sum())

    s_valid = s[non_na_mask]
    diffs = s_valid.diff().abs()
    # First non-null observation is always a true measurement; subsequent rows with |diff| <= diff_tol are ffill duplicates
    not_ffill = diffs.isna() | (diffs > diff_tol)
    s_measured = s_valid[not_ffill]
    ffill_dropped = int(non_na_rows - len(s_measured))

    if len(s_measured) > 0 and (clip_quantiles[0] > 0.0 or clip_quantiles[1] < 1.0):
        q_lo = float(s_measured.quantile(clip_quantiles[0]))
        q_hi = float(s_measured.quantile(clip_quantiles[1]))
        in_bounds = (s_measured >= q_lo) & (s_measured <= q_hi)
        s_clean = s_measured[in_bounds]
    else:
        s_clean = s_measured

    outliers_clipped = int(len(s_measured) - len(s_clean))
    clean_index = s_clean.index

    stats_dict = {
        "total_rows": total_rows,
        "non_na_rows": non_na_rows,
        "ffill_duplicates_dropped": ffill_dropped,
        "outliers_clipped": outliers_clipped,
        "true_measurements_kept": int(len(clean_index)),
    }
    return clean_index, stats_dict


def detect_linear_interpolation_ramps(
    df: pd.DataFrame,
    col: str,
    group_col: str | None = None,
    time_col: str | None = None,
    second_diff_tol: float = 1e-6,
    min_run_length: int = 3,
) -> dict[str, Any]:
    """Detect synthetic linear interpolation ramps (where first differences Δy are constant and Δ²y ≈ 0).

    Also computes the ratio of distinct rounded Δy values and between-group variance share
    to expose modelled/interpolated series masquerading as empirical time-series measurements.
    """
    if col not in df.columns:
        raise KeyError(f"Column '{col}' not found in DataFrame.")

    work = df.copy()
    if time_col and time_col in work.columns:
        sort_cols = [group_col, time_col] if (group_col and group_col in work.columns) else [time_col]
        work = work.sort_values(sort_cols)

    if group_col and group_col in work.columns:
        s = pd.to_numeric(work[col], errors="coerce")
        dy = s.groupby(work[group_col]).diff()
        d2y = dy.groupby(work[group_col]).diff()
    else:
        s = pd.to_numeric(work[col], errors="coerce")
        dy = s.diff()
        d2y = dy.diff()

    valid_dy = dy.dropna()
    n_valid_dy = int(len(valid_dy))
    n_distinct_dy = int(valid_dy.round(6).nunique()) if n_valid_dy > 0 else 0

    # Identify constant non-zero slope steps (|Δy| > 1e-9 and |Δ²y| <= second_diff_tol)
    is_const_slope = (dy.abs() > 1e-9) & (d2y.abs() <= second_diff_tol)
    run_id = (~is_const_slope).cumsum()
    run_sizes = is_const_slope.groupby(run_id).transform("sum")
    in_ramp = is_const_slope & (run_sizes >= max(1, min_run_length - 1))
    ramp_rows = int(in_ramp.sum())

    between_var_share: float | None = None
    if group_col and group_col in work.columns and n_valid_dy > 1:
        tmp = pd.DataFrame({"g": work.loc[valid_dy.index, group_col], "dy": valid_dy})
        total_var = float(np.var(tmp["dy"]))
        if total_var > 1e-12:
            group_means = tmp.groupby("g")["dy"].transform("mean")
            between_var_share = round(float(np.var(group_means) / total_var), 4)

    return {
        "column": col,
        "valid_first_diffs": n_valid_dy,
        "distinct_first_diffs_6dp": n_distinct_dy,
        "distinct_ratio": round(n_distinct_dy / max(n_valid_dy, 1), 4),
        "linear_ramp_steps_flagged": ramp_rows,
        "between_group_variance_share_of_dy": between_var_share,
        "is_likely_interpolated": bool(
            (n_valid_dy >= 10 and (n_distinct_dy / max(n_valid_dy, 1)) < 0.15)
            or ramp_rows >= min_run_length
            or (between_var_share is not None and between_var_share > 0.75)
        ),
    }


def build_calendar_aligned_lags(
    df: pd.DataFrame,
    time_col: str,
    value_cols: Sequence[str],
    group_col: str | None = None,
    step: int | float | pd.Timedelta = 1,
) -> pd.DataFrame:
    """Build exact calendar-aligned (t, t + step) pairs via self-merge instead of row-wise .shift(1).

    Prevents silent multi-step lag distortion when time-series panels have missing dates or sensor gaps.
    """
    keep_cols = ([group_col] if group_col else []) + [time_col] + list(value_cols)
    clean = df[df[list(value_cols)].notna().all(axis=1)][keep_cols].copy()
    nxt = clean.copy()
    nxt[time_col] = nxt[time_col] - step
    join_keys = ([group_col] if group_col else []) + [time_col]
    pairs = clean.merge(nxt, on=join_keys, suffixes=("_t", "_t1"))
    for c in value_cols:
        pairs[f"d_{c}"] = pairs[f"{c}_t1"] - pairs[f"{c}_t"]
    return pairs


def audit_spurious_mean_reversion(
    df: pd.DataFrame,
    time_col: str,
    target_col: str,
    covariate_cols: Sequence[str] = (),
    group_col: str | None = None,
    step: int | float = 1,
    noise_levels: Sequence[float] = (0.0, 0.05, 0.10, 0.15),
    n_draws: int = 40,
    seed: int = 20260907,
) -> list[dict[str, float]]:
    """Run Monte Carlo measurement-error sensitivity on Δy = y_{t+1} - y_t regressed on y_t.

    Because y_t enters Δy negatively and the design matrix positively, observation noise in y_t
    mechanically biases the slope on y_t downward (spurious mean reversion). Injecting noise
    once per panel row before pairing quantifies how much of the negative slope is an artifact.
    """
    rng = np.random.default_rng(seed)
    all_cols = [target_col] + [c for c in covariate_cols if c != target_col]
    results: list[dict[str, float]] = []

    for se in noise_levels:
        draws = 1 if se == 0.0 else n_draws
        coef_list: list[np.ndarray] = []
        for _ in range(draws):
            noisy = df.copy()
            if se > 0.0:
                noisy[target_col] = pd.to_numeric(noisy[target_col], errors="coerce") + rng.normal(
                    0.0, se, len(noisy)
                )
            pairs = build_calendar_aligned_lags(
                noisy, time_col=time_col, value_cols=all_cols, group_col=group_col, step=step
            )
            if len(pairs) < len(all_cols) + 2:
                continue
            y_vec = pairs[f"d_{target_col}"].to_numpy(dtype=float)
            x_cols = [pairs[f"{target_col}_t"].to_numpy(dtype=float)] + [
                pairs[f"{c}_t"].to_numpy(dtype=float) for c in covariate_cols if c != target_col
            ]
            X_mat = np.column_stack([np.ones(len(pairs))] + x_cols)
            beta, *_ = np.linalg.lstsq(X_mat, y_vec, rcond=None)
            coef_list.append(beta)

        if coef_list:
            mean_beta = np.mean(coef_list, axis=0)
            row: dict[str, float] = {
                "assumed_noise_se": float(se),
                "intercept": round(float(mean_beta[0]), 5),
                f"slope_{target_col}_t": round(float(mean_beta[1]), 5),
            }
            extra_names = [c for c in covariate_cols if c != target_col]
            for idx, cname in enumerate(extra_names):
                row[f"slope_{cname}_t"] = round(float(mean_beta[idx + 2]), 5)
            results.append(row)

    return results


# ---------------------------------------------------------------------------
# 2. JWPE 2026 Composite Primitives (Panels A, B, C, D)
# ---------------------------------------------------------------------------

def draw_polar_rose(
    ax: matplotlib.axes.Axes,
    model_names: Sequence[str],
    values_matrix: np.ndarray,
    center_title: str,
    colors: Sequence[str] | None = None,
) -> None:
    """Draw a multi-target polar grouped bar chart with a central donut badge."""
    vals_mat = np.asarray(values_matrix, dtype=float)
    if vals_mat.ndim == 1:
        vals_mat = vals_mat[:, None]

    n_models = len(model_names)
    n_targets = vals_mat.shape[1]
    if colors is None:
        colors = ["#38BDF8", "#2DD4BF", "#3B82F6", "#A78BFA", "#FBBF24"]

    sector_angle = 2.0 * np.pi / max(n_models, 1)
    bar_width = (sector_angle * 0.72) / max(n_targets, 1)

    ax.set_theta_zero_location("N")  # type: ignore[attr-defined]
    ax.set_theta_direction(-1)  # type: ignore[attr-defined]

    max_v = max(float(np.max(vals_mat)), 1e-6)
    inner_r = max_v * 0.36

    for t_idx in range(n_targets):
        angles = [
            i * sector_angle + (t_idx - (n_targets - 1) / 2.0) * bar_width
            for i in range(n_models)
        ]
        vals = vals_mat[:, t_idx]
        ax.bar(
            angles,
            vals,
            width=bar_width * 0.90,
            bottom=inner_r,
            color=colors[t_idx % len(colors)],
            edgecolor="white",
            linewidth=0.55,
            alpha=0.92,
            zorder=3,
        )

    ring_levels = np.linspace(inner_r, inner_r + max_v, 4)[1:]
    ax.set_yticks(ring_levels)
    ax.set_yticklabels([f"{v - inner_r:.2f}" for v in ring_levels], fontsize=8.5, color="#64748B")
    ax.set_ylim(0, inner_r + max_v * 1.18)

    ax.set_xticks([i * sector_angle for i in range(n_models)])
    ax.set_xticklabels(model_names, fontsize=8.5, fontweight="bold", color="#0F172A")
    ax.tick_params(axis="x", pad=5)
    ax.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")
    if "polar" in ax.spines:
        ax.spines["polar"].set_color("#CBD5E1")

    donut = ax.bar(
        0,
        inner_r * 0.96,
        width=2.0 * np.pi,
        bottom=0,
        color="white",
        edgecolor="#CBD5E1",
        linewidth=1.0,
        zorder=5,
        label="_nolegend_",
    )
    donut.set_label("_nolegend_")
    ax.text(
        0,
        0,
        center_title,
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#0F172A",
        zorder=6,
    )


def plot_parity_error_cones(
    ax: matplotlib.axes.Axes,
    y_actual: Sequence[float] | np.ndarray,
    y_pred: Sequence[float] | np.ndarray,
    title: str,
    unit: str = "mg/L",
    cones: tuple[float, float] = (0.10, 0.20),
    show_banner: bool = True,
) -> dict[str, float]:
    """Plot actual vs predicted scatter with relative error cones and metrics banner."""
    y_act = np.asarray(y_actual, dtype=float)
    y_prd = np.asarray(y_pred, dtype=float)

    c_inner, c_outer = sorted(cones)[:2]
    vmin = max(0.0, float(min(y_act.min(), y_prd.min())) * 0.90)
    vmax = float(max(y_act.max(), y_prd.max())) * 1.08
    grid_x = np.linspace(vmin, vmax, 200)

    ax.fill_between(
        grid_x,
        grid_x * (1.0 - c_outer),
        grid_x * (1.0 + c_outer),
        color="#FECDD3",
        alpha=0.45,
        label=f"±{int(round(c_outer * 100))}% Cone",
        zorder=1,
    )
    ax.fill_between(
        grid_x,
        grid_x * (1.0 - c_inner),
        grid_x * (1.0 + c_inner),
        color="#FDA4AF",
        alpha=0.55,
        label=f"±{int(round(c_inner * 100))}% Cone",
        zorder=2,
    )
    ax.plot(grid_x, grid_x, color="#1E3A8A", linewidth=1.3, label="1:1 Parity", zorder=3)
    ax.scatter(
        y_act,
        y_prd,
        s=22,
        facecolors="#60A5FA",
        edgecolors="#2563EB",
        linewidths=0.65,
        alpha=0.88,
        label="_nolegend_",
        zorder=4,
    )

    ax.set_xlim(vmin, vmax)
    ax.set_ylim(vmin, vmax)
    ax.set_title(title, fontsize=9.6, fontweight="bold", pad=6)
    ax.set_xlabel(f"Actual ({unit})", fontsize=8.8, fontweight="bold")
    ax.set_ylabel(f"Predicted ({unit})", fontsize=8.8, fontweight="bold")
    ax.tick_params(labelsize=8.6)
    ax.grid(True, linestyle=":", alpha=0.35)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.92)

    ss_res = float(np.sum((y_act - y_prd) ** 2))
    ss_tot = max(float(np.sum((y_act - np.mean(y_act)) ** 2)), 1e-12)
    r2_val = 1.0 - ss_res / ss_tot
    mae_val = float(np.mean(np.abs(y_act - y_prd)))
    rmse_val = float(np.sqrt(np.mean((y_act - y_prd) ** 2)))

    rel_err = np.abs(y_prd - y_act) / np.maximum(np.abs(y_act), 1e-3)
    w_in = float(np.mean(rel_err <= c_inner) * 100.0)
    w_out = float(np.mean(rel_err <= c_outer) * 100.0)

    if show_banner:
        banner_txt = f"R²={r2_val:.3f} | MAE={mae_val:.2f}\n±{int(round(c_inner * 100))}%: {w_in:.0f}% | ±{int(round(c_outer * 100))}%: {w_out:.0f}%"
        ax.text(
            0.97,
            0.04,
            banner_txt,
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(
                boxstyle="round,pad=0.22",
                facecolor="#EFF6FF",
                edgecolor="#3B82F6",
                linewidth=0.85,
                alpha=0.93,
            ),
            zorder=6,
        )

    return {
        "r2": r2_val,
        "mae": mae_val,
        "rmse": rmse_val,
        "within_inner_pct": w_in,
        "within_outer_pct": w_out,
    }


def plot_hybrid_error_violin(
    ax: matplotlib.axes.Axes,
    residuals: Sequence[float] | np.ndarray,
    title: str,
    unit: str = "mg/L",
    cmap: str = "coolwarm",
    show_stats_card: bool = True,
) -> dict[str, float]:
    """Plot hybrid violin + boxplot + color-mapped beeswarm + monospace statistics card."""
    err = np.asarray(residuals, dtype=float)
    abs_e = np.abs(err)

    m_err = float(np.mean(err))
    s_err = float(np.std(err))
    med = float(np.median(err))
    iqr_val = float(iqr(err))
    skew_val = float(skew(err)) if len(err) > 2 else 0.0

    y_span = max(float(np.max(err) - np.min(err)), 1e-3)
    ax.set_ylim(float(np.min(err)) - 0.14 * y_span, float(np.max(err)) + 0.62 * y_span)

    ax.axhspan(m_err - 1.96 * s_err, m_err + 1.96 * s_err, color="#DBEAFE", alpha=0.55, label="_nolegend_", zorder=0)
    ax.axhline(0.0, color="#1D4ED8", linestyle=":", linewidth=1.1, label="_nolegend_", zorder=2)
    ax.axhline(m_err, color="#06B6D4", linestyle="-", linewidth=1.1, label="_nolegend_", zorder=2)

    parts = ax.violinplot(err, positions=[0], widths=0.52, showmeans=False, showextrema=False, showmedians=False)
    for pc in parts["bodies"]:
        pc.set_facecolor("#60A5FA")
        pc.set_edgecolor("#1D4ED8")
        pc.set_alpha(0.35)
        pc.set_zorder(2)
        pc.set_label("_nolegend_")

    ax.vlines(0, float(np.min(err)), float(np.max(err)), color="#1E3A8A", linewidth=0.9, zorder=3, label="_nolegend_")
    ax.hlines([float(np.min(err)), float(np.max(err))], -0.11, 0.11, color="#1E3A8A", linewidth=0.9, zorder=3, label="_nolegend_")
    ax.hlines(med, -0.15, 0.15, color="#0F172A", linewidth=1.6, zorder=5, label="_nolegend_")

    rng = np.random.default_rng(42)
    jitter = rng.normal(0.0, 0.062, size=len(err))
    sc = ax.scatter(
        jitter,
        err,
        c=abs_e,
        cmap=cmap,
        s=14,
        alpha=0.88,
        edgecolors="none",
        zorder=4,
    )
    cbar = plt.colorbar(sc, ax=ax, fraction=0.055, pad=0.04)
    cbar.ax.tick_params(labelsize=8.5)
    cbar.set_label(f"|Error| ({unit})", fontsize=8.6, fontweight="bold")

    if show_stats_card:
        stat_txt = (
            f"Mean: {m_err:.2f} | Std: {s_err:.2f}\n"
            f"Med: {med:.2f} | IQR: {iqr_val:.2f}"
        )
        ax.text(
            0.04,
            0.96,
            stat_txt,
            transform=ax.transAxes,
            va="top",
            ha="left",
            fontsize=8.5,
            family="monospace",
            color="#0F172A",
            bbox=dict(
                boxstyle="round,pad=0.22",
                facecolor="#EFF6FF",
                edgecolor="#2563EB",
                linewidth=0.85,
                alpha=0.94,
            ),
            zorder=6,
        )

    ax.set_xlim(-0.36, 0.36)
    ax.set_xticks([])
    ax.set_title(title, fontsize=9.6, fontweight="bold")
    ax.set_ylabel(f"Residual ({unit})", fontsize=8.8, fontweight="bold")
    ax.tick_params(labelsize=8.6)
    ax.grid(True, axis="y", linestyle=":", alpha=0.35)

    return {
        "mean": m_err,
        "std": s_err,
        "median": med,
        "iqr": iqr_val,
        "skewness": skew_val,
    }


def plot_3d_error_v_funnel(
    ax3d: Any,
    ax_res: matplotlib.axes.Axes | None,
    y_actual: Sequence[float] | np.ndarray,
    y_pred: Sequence[float] | np.ndarray,
    title: str,
    unit: str = "mg/L",
) -> None:
    """Plot a 3D error V-funnel on ax3d and an optional companion 2D residual sigma plot on ax_res."""
    y_act = np.asarray(y_actual, dtype=float)
    y_prd = np.asarray(y_pred, dtype=float)
    err = y_act - y_prd
    abs_e = np.abs(err)

    if ax3d is not None:
        ax3d.scatter(y_prd, y_act, np.zeros_like(abs_e), c="#93C5FD", s=6, alpha=0.25, label="_nolegend_")
        sc3d = ax3d.scatter(y_prd, y_act, abs_e, c=abs_e, cmap="coolwarm", s=14, alpha=0.9, depthshade=True)
        ax3d.view_init(elev=23, azim=-46)
        ax3d.set_title(title, fontsize=9.6, fontweight="bold", pad=8)
        ax3d.set_xlabel(f"Pred ({unit})", fontsize=8.5, labelpad=2)
        ax3d.set_ylabel(f"Actual ({unit})", fontsize=8.5, labelpad=2)
        ax3d.set_zlabel(f"|Err| ({unit})", fontsize=8.5, labelpad=1)
        ax3d.tick_params(labelsize=8.5, pad=1)

        cbar3 = plt.colorbar(sc3d, ax=ax3d, fraction=0.042, pad=0.10, shrink=0.76)
        cbar3.ax.tick_params(labelsize=8.5)

    if ax_res is not None:
        s_err = max(float(np.std(err)), 1e-6)
        ax_res.axhspan(-2.0 * s_err, 2.0 * s_err, color="#EFF6FF", alpha=0.72, label="_nolegend_", zorder=0)
        ax_res.axhspan(-1.0 * s_err, 1.0 * s_err, color="#BFDBFE", alpha=0.55, label="_nolegend_", zorder=1)
        ax_res.axhline(0.0, color="#1E3A8A", linestyle="--", linewidth=0.9, label="_nolegend_", zorder=2)

        slope, intercept = np.polyfit(y_prd, err, 1)
        xs = np.linspace(float(y_prd.min()), float(y_prd.max()), 100)
        ax_res.plot(xs, slope * xs + intercept, color="#EF4444", linewidth=1.25, label=f"Slope={slope:.3f}", zorder=4)

        sc_r = ax_res.scatter(y_prd, err, c=abs_e, cmap="coolwarm", s=14, alpha=0.88, zorder=3)
        cbar_r = plt.colorbar(sc_r, ax=ax_res, fraction=0.05, pad=0.04)
        cbar_r.ax.tick_params(labelsize=8.5)

        res_title = title if len(title) <= 26 else "Residual Sigma Funnel"
        ax_res.set_title(res_title, fontsize=9.6, fontweight="bold")
        ax_res.set_xlabel(f"Predicted ({unit})", fontsize=8.8, fontweight="bold")
        ax_res.set_ylabel(f"Residual ({unit})", fontsize=8.8, fontweight="bold")
        ax_res.tick_params(labelsize=8.6)
        ax_res.legend(loc="upper right", fontsize=8.5, framealpha=0.88)
        ax_res.grid(True, linestyle=":", alpha=0.35)


# ---------------------------------------------------------------------------
# 3. Advanced Q1 Archetypes (Taylor, Conformal PI, Waterfall, Pareto)
# ---------------------------------------------------------------------------

def plot_taylor_diagram(
    ax_polar: Any,
    model_stats: dict[str, tuple[float, float]],
    ref_label: str = "Observed Ref",
) -> None:
    """Plot a first-quadrant polar Taylor diagram given model_stats={name: (corr_r, std_norm)}."""
    ax_polar.set_thetamin(0)
    ax_polar.set_thetamax(90)
    ax_polar.set_theta_zero_location("E")
    ax_polar.set_theta_direction(1)

    corr_ticks = [0.0, 0.3, 0.6, 0.8, 0.9, 0.95, 1.0]
    angle_ticks = [np.degrees(np.arccos(c)) for c in corr_ticks]
    ax_polar.set_thetagrids(
        angle_ticks,
        labels=[f"{c:.2f}" if c not in (0, 1) else f"{int(c)}" for c in corr_ticks],
        fontsize=8.5,
    )
    ax_polar.tick_params(axis="y", labelsize=8.5)

    ax_polar.plot(0, 1.0, marker="*", markersize=11, color="#E11D48", label="_nolegend_", zorder=6)

    th_grid = np.linspace(0, np.pi / 2.0, 150)
    r_grid = np.linspace(0, 1.25, 150)
    TH, RR = np.meshgrid(th_grid, r_grid)
    crmse = np.sqrt(1.0 + RR**2 - 2.0 * RR * np.cos(TH))
    cs = ax_polar.contour(TH, RR, crmse, levels=[0.3, 0.6, 0.9], colors="#94A3B8", linestyles="--", linewidths=0.8)
    cs.set_label("_nolegend_")
    for coll in getattr(cs, "collections", []):
        coll.set_label("_nolegend_")

    palette_9 = ["#2563EB", "#059669", "#D97706", "#7C3AED", "#0891B2", "#E11D48", "#4F46E5", "#0D9488", "#64748B"]
    markers_9 = ["o", "s", "^", "D", "v", "P", "X", "<", ">"]
    leg_handles = [
        matplotlib.lines.Line2D([0], [0], marker="*", linestyle="none", markersize=9, color="#E11D48", label=ref_label)
    ]
    for idx, (m_name, (corr_val, std_norm)) in enumerate(model_stats.items()):
        clean_name = m_name.replace("\n", " ")
        r_clip = float(np.clip(corr_val, 0.01, 0.999))
        sd_clip = float(np.clip(std_norm, 0.10, 1.24))
        theta_pt = np.arccos(r_clip)
        (ln,) = ax_polar.plot(
            theta_pt,
            sd_clip,
            marker=markers_9[idx % len(markers_9)],
            markersize=7.8,
            markerfacecolor=palette_9[idx % len(palette_9)],
            markeredgecolor="white",
            markeredgewidth=0.8,
            linestyle="none",
            label=f"{clean_name} ({r_clip:.2f})",
            zorder=5,
        )
        leg_handles.append(ln)

    ax_polar.set_ylim(0, 1.25)
    ax_polar.set_xlabel("Norm. Std Dev (ratio)", fontsize=8.8, fontweight="bold", labelpad=10)
    ax_polar.set_title("(a) Taylor Model Diagram", fontsize=9.6, fontweight="bold", pad=14)
    ax_polar.legend(handles=leg_handles, loc="upper right", fontsize=8.5, framealpha=0.92)


def plot_conformal_pi_timeseries(
    ax: matplotlib.axes.Axes,
    t: Sequence[float] | np.ndarray,
    y_actual: Sequence[float] | np.ndarray,
    y_mean: Sequence[float] | np.ndarray,
    y_lo: Sequence[float] | np.ndarray,
    y_hi: Sequence[float] | np.ndarray,
    shock_mask: Sequence[bool] | np.ndarray | None = None,
    unit: str = "mg/L",
    title: str = "",
) -> None:
    """Plot conformal/ensemble prediction interval band with measured points and regime shock diamonds."""
    t_arr = np.asarray(t, dtype=float)
    y_act = np.asarray(y_actual, dtype=float)
    y_m = np.asarray(y_mean, dtype=float)
    y_l = np.asarray(y_lo, dtype=float)
    y_h = np.asarray(y_hi, dtype=float)

    if shock_mask is None:
        s_mask = (y_act > y_h) | (y_act > np.percentile(y_act, 91))
    else:
        s_mask = np.asarray(shock_mask, dtype=bool)

    ax.fill_between(t_arr, y_l, y_h, color="#BFDBFE", alpha=0.58, label="90% PI Band")
    ax.plot(t_arr, y_m, color="#2563EB", linewidth=1.45, label="Predicted")
    ax.scatter(t_arr, y_act, s=18, facecolors="#60A5FA", edgecolors="#1D4ED8", linewidths=0.7, label="Measured", zorder=4)

    if np.any(s_mask):
        ax.scatter(
            t_arr[s_mask],
            y_act[s_mask],
            s=42,
            facecolors="#FB7185",
            edgecolors="#BE123C",
            linewidths=1.0,
            marker="D",
            label="Peak Shock",
            zorder=5,
        )

    ax.set_ylim(float(min(y_act.min(), y_l.min())) * 0.85, float(max(y_act.max(), y_h.max())) * 1.24)
    if title:
        ax.set_title(title, fontsize=9.6, fontweight="bold")
    ax.set_xlabel("Operating Time (day)", fontsize=8.8, fontweight="bold")
    ax.set_ylabel(f"Response ({unit})", fontsize=8.8, fontweight="bold")
    ax.tick_params(labelsize=8.6)
    ax.legend(loc="upper right", ncol=2, fontsize=8.5, framealpha=0.92)
    ax.grid(True, linestyle=":", alpha=0.4)


def plot_local_waterfall(
    ax: matplotlib.axes.Axes,
    base_val: float,
    contributions: list[tuple[str, float]],
    unit: str = "mg/L",
    title: str = "",
) -> float:
    """Plot a horizontal local feature attribution waterfall from E[f(X)] to f(x)."""
    labels_wf = ["Baseline E[f(X)]"] + [c[0] for c in contributions] + ["Final Pred. f(x)"]
    y_pos = np.arange(len(labels_wf))[::-1]

    running = float(base_val)
    starts: list[float] = [0.0]
    widths: list[float] = [running]
    fills: list[str] = ["#94A3B8"]
    edges: list[str] = ["#475569"]
    annot_specs: list[tuple[float, float, str, str]] = [(running + 0.18, float(y_pos[0]), f"{running:.2f}", "#334155")]

    max_extent = running
    for i, (_, delta) in enumerate(contributions):
        yp = float(y_pos[i + 1])
        start = running if delta >= 0 else running + delta
        width = abs(delta)
        fill_c = "#FB7185" if delta >= 0 else "#34D399"
        edge_c = "#E11D48" if delta >= 0 else "#059669"
        starts.append(start)
        widths.append(width)
        fills.append(fill_c)
        edges.append(edge_c)
        sign_str = f"+{delta:.2f}" if delta >= 0 else f"{delta:.2f}"
        annot_specs.append((start + width + 0.16, yp, sign_str, edge_c))
        running += delta
        max_extent = max(max_extent, start + width, running)

    starts.append(0.0)
    widths.append(running)
    fills.append("#60A5FA")
    edges.append("#2563EB")
    annot_specs.append((running + 0.18, float(y_pos[-1]), f"{running:.2f}", "#1D4ED8"))

    ax.barh(y_pos, widths, left=starts, height=0.55, color=fills, edgecolor=edges, linewidth=1.0)
    for tx, ty, tstr, tc in annot_specs:
        ax.text(tx, ty, tstr, va="center", fontsize=8.5, fontweight="bold", color=tc)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels_wf, fontsize=8.5, fontweight="bold")
    ax.set_xlim(0, max_extent * 1.28)
    ax.set_xlabel(f"Contribution ({unit})", fontsize=8.8, fontweight="bold")
    ax.tick_params(axis="x", labelsize=8.6)
    if title:
        ax.set_title(title, fontsize=9.6, fontweight="bold")
    ax.grid(True, axis="x", linestyle=":", alpha=0.4)
    return running


def plot_pareto_frontier_2d(
    ax: matplotlib.axes.Axes,
    x_vals: Sequence[float] | np.ndarray,
    y_vals: Sequence[float] | np.ndarray,
    xlabel: str = "",
    ylabel: str = "",
    knee_label: str | None = None,
    title: str = "",
) -> tuple[np.ndarray, np.ndarray]:
    """Plot a 2D Pareto frontier minimizing both x_vals and y_vals, highlighting the knee point."""
    x_arr = np.asarray(x_vals, dtype=float)
    y_arr = np.asarray(y_vals, dtype=float)

    order = np.argsort(x_arr)
    xs_sorted = x_arr[order]
    ys_sorted = y_arr[order]

    pareto_x: list[float] = []
    pareto_y: list[float] = []
    best_y = float("inf")
    for xv, yv in zip(xs_sorted, ys_sorted):
        if yv < best_y:
            pareto_x.append(float(xv))
            pareto_y.append(float(yv))
            best_y = float(yv)

    px = np.asarray(pareto_x)
    py = np.asarray(pareto_y)

    ax.scatter(
        x_arr,
        y_arr,
        s=22,
        facecolors="#CBD5E1",
        edgecolors="#64748B",
        alpha=0.65,
        label="Sub-optimal",
    )
    ax.plot(px, py, color="#E11D48", linewidth=1.8, linestyle="-", zorder=4, label="Pareto Frontier")
    ax.scatter(px, py, s=38, facecolors="#FB7185", edgecolors="#BE123C", linewidths=1.0, zorder=5, label="_nolegend_")

    if len(px) > 0:
        knee_idx = len(px) // 2
        kx, ky = float(px[knee_idx]), float(py[knee_idx])
        lbl = knee_label or "Optimal Setpoint"
        ax.scatter(
            [kx],
            [ky],
            s=110,
            marker="*",
            facecolors="#34D399",
            edgecolors="#047857",
            linewidths=1.2,
            zorder=6,
            label="_nolegend_",
        )
        x_span = float(x_arr.max() - x_arr.min())
        y_span = float(y_arr.max() - y_arr.min())
        ax.annotate(
            lbl,
            xy=(kx, ky),
            xytext=(kx + 0.14 * x_span, ky + 0.22 * y_span),
            arrowprops=dict(arrowstyle="->", color="#047857", lw=1.2),
            fontsize=8.5,
            fontweight="bold",
            color="#047857",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#ECFDF5", edgecolor="#10B981"),
        )

    if title:
        ax.set_title(title, fontsize=9.6, fontweight="bold")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8.8, fontweight="bold")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.8, fontweight="bold")
    ax.tick_params(labelsize=8.6)
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.92)
    ax.grid(True, linestyle=":", alpha=0.4)
    return px, py


def plot_pca_biplot_ellipses(
    ax: matplotlib.axes.Axes,
    scores_2d: np.ndarray,
    group_labels: Sequence[str],
    loadings_2d: np.ndarray | None = None,
    feature_names: Sequence[str] | None = None,
    var_explained: tuple[float, float] = (42.5, 24.8),
    title: str = "(a) PCA Regime Biplot",
) -> None:
    """Plot a 2D PCA score biplot grouped by operational regimes with 95% confidence ellipses and loading vectors."""
    from matplotlib.patches import Ellipse

    hues = ["blue", "rose", "emerald", "violet", "amber"]
    unique_groups = list(dict.fromkeys(group_labels))
    labels_arr = np.asarray(group_labels)

    for idx, grp in enumerate(unique_groups):
        mask = labels_arr == grp
        pts = scores_2d[mask]
        shades = SOPHIE_TW4_PALETTE[hues[idx % len(hues)]]
        ax.scatter(
            pts[:, 0],
            pts[:, 1],
            s=24,
            facecolors=shades["fill"],
            edgecolors=shades["stroke"],
            linewidths=0.75,
            alpha=0.88,
            label=grp,
            zorder=3,
        )
        if len(pts) >= 4:
            cov = np.cov(pts, rowvar=False)
            vals, vecs = np.linalg.eigh(cov)
            order = vals.argsort()[::-1]
            vals, vecs = vals[order], vecs[:, order]
            theta = float(np.degrees(np.arctan2(*vecs[:, 0][::-1])))
            width, height = 2.0 * 2.447 * np.sqrt(np.maximum(vals, 1e-6))
            ell = Ellipse(
                xy=(float(np.mean(pts[:, 0])), float(np.mean(pts[:, 1]))),
                width=float(width),
                height=float(height),
                angle=theta,
                facecolor=shades["fill"],
                edgecolor=shades["stroke"],
                linestyle="--",
                linewidth=1.1,
                alpha=0.18,
                label="_nolegend_",
                zorder=2,
            )
            ax.add_patch(ell)

    if loadings_2d is not None and feature_names is not None:
        scale = float(np.max(np.abs(scores_2d))) * 0.76
        for f_idx, fname in enumerate(feature_names):
            lx, ly = float(loadings_2d[f_idx, 0]) * scale, float(loadings_2d[f_idx, 1]) * scale
            ax.annotate(
                "",
                xy=(lx, ly),
                xytext=(0, 0),
                arrowprops=dict(arrowstyle="->", color="#1E293B", lw=1.15),
                zorder=4,
            )
            ax.text(
                lx * 1.14,
                ly * 1.14,
                fname,
                fontsize=8.5,
                fontweight="bold",
                color="#0F172A",
                ha="center",
                va="center",
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.82),
                zorder=5,
            )

    ax.axhline(0, color="#94A3B8", linestyle=":", linewidth=0.8, label="_nolegend_")
    ax.axvline(0, color="#94A3B8", linestyle=":", linewidth=0.8, label="_nolegend_")
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    ax.set_xlim(x0 * 1.08, x1 * 1.12)
    ax.set_ylim(y0 * 1.08, y1 * 1.24)
    ax.set_xlabel(f"PC1 ({var_explained[0]:.1f}% var.)", fontsize=8.8, fontweight="bold")
    ax.set_ylabel(f"PC2 ({var_explained[1]:.1f}% var.)", fontsize=8.8, fontweight="bold")
    ax.tick_params(labelsize=8.6)
    if title:
        ax.set_title(title, fontsize=9.6, fontweight="bold")
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.92)
    ax.grid(True, linestyle=":", alpha=0.35)


def plot_ecdf_exceedance(
    ax: matplotlib.axes.Axes,
    series_dict: dict[str, Sequence[float] | np.ndarray],
    threshold_val: float | None = None,
    threshold_label: str = "Discharge Limit",
    xlabel: str = "Effluent TN (mg/L)",
    title: str = "(b) ECDF Compliance",
) -> None:
    """Plot Empirical Cumulative Distribution Functions (ECDF) with regulatory threshold compliance."""
    hues = ["blue", "emerald", "rose", "violet", "amber"]
    for idx, (name, values) in enumerate(series_dict.items()):
        arr = np.sort(np.asarray(values, dtype=float))
        arr = arr[~np.isnan(arr)]
        if len(arr) == 0:
            continue
        ecdf_y = np.arange(1, len(arr) + 1) / float(len(arr)) * 100.0
        shades = SOPHIE_TW4_PALETTE[hues[idx % len(hues)]]
        ax.step(
            arr,
            ecdf_y,
            where="post",
            color=shades["stroke"],
            linewidth=1.8,
            label=name,
            zorder=3,
        )
        p50 = float(np.percentile(arr, 50))
        p90 = float(np.percentile(arr, 90))
        ax.scatter(
            [p50, p90],
            [50.0, 90.0],
            s=26,
            facecolors=shades["fill"],
            edgecolors=shades["stroke"],
            label="_nolegend_",
            zorder=4,
        )

    if threshold_val is not None:
        ax.axvline(threshold_val, color="#E11D48", linestyle="--", linewidth=1.3, label=threshold_label, zorder=4)

    ax.axhline(90.0, color="#64748B", linestyle=":", linewidth=0.9, label="_nolegend_")
    ax.set_ylim(0, 108)
    ax.set_xlabel(xlabel, fontsize=8.8, fontweight="bold")
    ax.set_ylabel("Cumulative Prob. (%)", fontsize=8.8, fontweight="bold")
    ax.tick_params(labelsize=8.6)
    if title:
        ax.set_title(title, fontsize=9.6, fontweight="bold")
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.92)
    ax.grid(True, linestyle=":", alpha=0.35)


def plot_parallel_regime_coordinates(
    ax: matplotlib.axes.Axes,
    regime_names: Sequence[str],
    axis_names: Sequence[str],
    norm_matrix: np.ndarray,
    title: str = "(c) Parallel Regimes",
) -> None:
    """Plot normalized [0, 1] parallel coordinates comparing multi-dimensional performance across regimes."""
    hues = ["blue", "rose", "emerald", "violet", "amber"]
    x_pos = np.arange(len(axis_names))

    for x in x_pos:
        ax.axvline(x, color="#94A3B8", linestyle="-", linewidth=1.0, zorder=1, label="_nolegend_")

    for idx, r_name in enumerate(regime_names):
        shades = SOPHIE_TW4_PALETTE[hues[idx % len(hues)]]
        y_vals = norm_matrix[idx]
        ax.plot(
            x_pos,
            y_vals,
            color=shades["stroke"],
            linewidth=1.9,
            marker="o",
            markersize=5.2,
            markerfacecolor=shades["fill"],
            markeredgecolor=shades["stroke"],
            alpha=0.9,
            label=r_name,
            zorder=3,
        )

    ax.set_xticks(x_pos)
    ax.set_xticklabels(axis_names, fontsize=8.5, fontweight="bold")
    ax.set_ylim(-0.05, 1.32)
    ax.set_ylabel("Norm. Score [0-1]", fontsize=8.8, fontweight="bold")
    ax.tick_params(axis="y", labelsize=8.6)
    if title:
        ax.set_title(title, fontsize=9.6, fontweight="bold")
    ax.legend(loc="upper center", ncol=2, fontsize=8.5, framealpha=0.92)
    ax.grid(True, axis="y", linestyle=":", alpha=0.35)


def plot_mass_balance_alluvial(
    ax: matplotlib.axes.Axes,
    influent_total: float = 100.0,
    fractions: Sequence[tuple[str, float, str]] = (
        ("N2 Denitrified", 62.4, "emerald"),
        ("Permeate TN", 21.8, "blue"),
        ("Waste Sludge", 15.8, "amber"),
    ),
    unit: str = "% Influent TN",
    title: str = "(d) Nitrogen Mass Balance",
) -> None:
    """Plot a smooth cubic-Bezier alluvial mass-balance flow diagram from Influent to fate sinks."""
    from matplotlib.path import Path as MplPath
    from matplotlib.patches import PathPatch, Rectangle

    ax.set_xlim(0, 11.2)
    ax.set_ylim(-4, influent_total * 1.16)

    src_x0, src_w = 0.6, 1.1
    ax.add_patch(
        Rectangle(
            (src_x0, 0),
            src_w,
            influent_total,
            facecolor="#60A5FA",
            edgecolor="#1D4ED8",
            linewidth=1.2,
            label="_nolegend_",
            zorder=3,
        )
    )
    ax.text(
        src_x0 + src_w / 2.0,
        influent_total / 2.0,
        "Influent\n100%",
        ha="center",
        va="center",
        fontsize=8.5,
        fontweight="bold",
        color="#0F172A",
        zorder=4,
    )

    dst_x0, dst_w = 6.2, 1.0
    gap = influent_total * 0.06
    cur_src_y = influent_total
    cur_dst_y = influent_total + gap * (len(fractions) - 1)

    for label, val, hue_name in fractions:
        shades = SOPHIE_TW4_PALETTE.get(hue_name, SOPHIE_TW4_PALETTE["blue"])
        src_top = cur_src_y
        src_bot = cur_src_y - val
        dst_top = cur_dst_y
        dst_bot = cur_dst_y - val

        x_s = src_x0 + src_w
        x_d = dst_x0
        xm = (x_s + x_d) / 2.0
        verts = [
            (x_s, src_top),
            (xm, src_top),
            (xm, dst_top),
            (x_d, dst_top),
            (x_d, dst_bot),
            (xm, dst_bot),
            (xm, src_bot),
            (x_s, src_bot),
            (x_s, src_top),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.LINETO,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CLOSEPOLY,
        ]
        patch = PathPatch(
            MplPath(verts, codes),
            facecolor=shades["fill"],
            edgecolor=shades["stroke"],
            alpha=0.45,
            lw=0.9,
            label="_nolegend_",
            zorder=2,
        )
        ax.add_patch(patch)

        ax.add_patch(
            Rectangle((dst_x0, dst_bot), dst_w, val, facecolor=shades["fill"], edgecolor=shades["stroke"], linewidth=1.2, zorder=3)
        )
        ax.text(
            dst_x0 + dst_w + 0.18,
            (dst_top + dst_bot) / 2.0,
            f"{label} ({val:.1f}%)",
            ha="left",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=shades["dark"],
            zorder=4,
        )

        cur_src_y = src_bot
        cur_dst_y = dst_bot - gap

    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_ylabel(unit, fontsize=8.8, fontweight="bold")
    if title:
        ax.set_title(title, fontsize=9.6, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)


# ---------------------------------------------------------------------------
# 4. Synthetic CLI Demos
# ---------------------------------------------------------------------------

def _demo_jwpe(out_dir: Path) -> list[Path]:
    apply_q1_style("sophie_tw4", font_size=9)
    rng = np.random.default_rng(42)

    fig = plt.figure(figsize=(8.8, 7.2), dpi=300)
    outer = GridSpec(2, 2, figure=fig, wspace=0.34, hspace=0.38)

    model_names = ["ET", "RF", "LGBM", "XGB", "KNN", "MLP"]
    r2_mat = rng.uniform(0.76, 0.96, size=(len(model_names), 3))

    ax_a = fig.add_subplot(outer[0, 0], projection="polar")
    draw_polar_rose(ax_a, model_names, r2_mat, "$R^2$")
    ax_a.set_title("(a) Polar Model $R^2$", fontsize=9.6, fontweight="bold", pad=22)

    y_actual = rng.uniform(6.0, 24.0, size=90)
    y_pred = y_actual + rng.normal(0.0, 1.15, size=90)
    residuals = y_actual - y_pred

    ax_b = fig.add_subplot(outer[0, 1])
    plot_parity_error_cones(ax_b, y_actual, y_pred, "(b) Parity: Extra Trees", unit="mg/L")

    ax_c = fig.add_subplot(outer[1, 0])
    plot_hybrid_error_violin(ax_c, residuals, "(c) Residual Violin", unit="mg/L")

    ax_d = fig.add_subplot(outer[1, 1])
    plot_3d_error_v_funnel(None, ax_d, y_actual, y_pred, "(d) Residual Sigma Funnel", unit="mg/L")

    return save_q1(fig, out_dir / "demo_jwpe2026_composite", strict=True)


def _demo_archetypes(out_dir: Path) -> list[Path]:
    apply_q1_style("sophie_tw4", font_size=9)
    rng = np.random.default_rng(108)

    fig = plt.figure(figsize=(8.8, 7.4), dpi=300)
    gs = GridSpec(2, 2, figure=fig, wspace=0.34, hspace=0.38)

    ax_t = fig.add_subplot(gs[0, 0], projection="polar")
    model_stats = {
        "Extra Trees": (0.95, 0.96),
        "Random Forest": (0.92, 0.91),
        "Light GBM": (0.90, 1.04),
        "MLP Net": (0.84, 0.86),
    }
    plot_taylor_diagram(ax_t, model_stats)

    ax_pi = fig.add_subplot(gs[0, 1])
    days = np.linspace(1, 350, 95)
    y_mean = 11.5 + 3.2 * np.sin(days / 38.0)
    y_actual = y_mean + rng.normal(0.0, 1.1, size=len(days))
    y_actual[18] += 4.8
    y_actual[62] += 5.2
    y_lo = y_mean - 1.95
    y_hi = y_mean + 1.95
    plot_conformal_pi_timeseries(
        ax_pi,
        days,
        y_actual,
        y_mean,
        y_lo,
        y_hi,
        unit="mg/L",
        title="(b) 90% Conformal PI",
    )

    ax_wf = fig.add_subplot(gs[1, 0])
    contribs = [
        ("TN-Inf (+38 mg/L)", +2.15),
        ("SRT=10 d Shock", +1.42),
        ("An-DO Intrusion", +0.88),
        ("OLR Buffering", -0.64),
        ("MLSS Retention", -0.51),
    ]
    plot_local_waterfall(
        ax_wf,
        base_val=11.40,
        contributions=contribs,
        unit="mg/L",
        title="(c) Attribution Waterfall",
    )

    ax_pf = fig.add_subplot(gs[1, 1])
    energy = rng.uniform(0.35, 1.45, 120)
    penalty = 3.8 / (energy + 0.22) + 0.9 * (energy - 0.78) ** 2 + rng.normal(0, 0.22, 120)
    plot_pareto_frontier_2d(
        ax_pf,
        energy,
        penalty,
        xlabel="Aeration Energy (kWh/m³)",
        ylabel="Nutrient Penalty (mg/L)",
        knee_label="Optimal Setpoint",
        title="(d) 2D Pareto Frontier",
    )

    return save_q1(fig, out_dir / "demo_q1_archetypes", strict=True)


def _demo_multivariate(out_dir: Path) -> list[Path]:
    apply_q1_style("sophie_tw4", font_size=9)
    rng = np.random.default_rng(2026)

    fig = plt.figure(figsize=(8.8, 7.4), dpi=300)
    gs = GridSpec(2, 2, figure=fig, wspace=0.34, hspace=0.38)

    ax_pca = fig.add_subplot(gs[0, 0])
    c1 = rng.normal(loc=[-1.6, 0.8], scale=[0.65, 0.55], size=(28, 2))
    c2 = rng.normal(loc=[1.9, -1.1], scale=[0.75, 0.60], size=(24, 2))
    c3 = rng.normal(loc=[0.2, 1.3], scale=[0.55, 0.50], size=(30, 2))
    scores = np.vstack([c1, c2, c3])
    groups = (["20-d SRT"] * 28) + (["10-d Shock"] * 24) + (["30/40-d SRT"] * 30)
    loadings = np.array([
        [0.82, -0.35],
        [-0.75, 0.55],
        [0.64, 0.62],
        [-0.58, -0.68],
    ])
    plot_pca_biplot_ellipses(
        ax_pca,
        scores,
        groups,
        loadings_2d=loadings,
        feature_names=["TN-Per", "MLSS", "OLR", "DO-Ae"],
    )

    ax_ecdf = fig.add_subplot(gs[0, 1])
    series_ecdf = {
        "20-40 d SRT": rng.normal(14.8, 2.4, 55),
        "10 d Shock": rng.normal(20.4, 3.1, 25),
        "RF Predicted": rng.normal(15.2, 2.2, 55),
    }
    plot_ecdf_exceedance(
        ax_ecdf,
        series_ecdf,
        threshold_val=20.0,
        threshold_label="Limit (20 mg/L)",
        xlabel="TN Permeate (mg/L)",
    )

    ax_par = fig.add_subplot(gs[1, 0])
    regimes = ["10-d SRT", "20-d SRT", "30-d SRT", "40-d SRT"]
    axes_lbls = ["COD", "TP", "TN", "MLSS", "1/TMP", "Energy"]
    norm_mat = np.array([
        [0.88, 0.42, 0.48, 0.45, 0.52, 0.88],
        [0.92, 0.78, 0.81, 0.84, 0.86, 0.80],
        [0.94, 0.89, 0.86, 0.90, 0.79, 0.74],
        [0.95, 0.91, 0.88, 0.94, 0.68, 0.62],
    ])
    plot_parallel_regime_coordinates(ax_par, regimes, axes_lbls, norm_mat)

    ax_alluv = fig.add_subplot(gs[1, 1])
    plot_mass_balance_alluvial(
        ax_alluv,
        influent_total=100.0,
        fractions=[
            ("N2 Gas", 62.4, "emerald"),
            ("Permeate", 21.8, "blue"),
            ("Sludge", 15.8, "amber"),
        ],
    )

    return save_q1(fig, out_dir / "q1_multivariate_massbalance_fr_mbr", strict=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Q1 ML Diagnostics & Archetypes CLI")
    parser.add_argument("--check-ffill", type=str, help="CSV file path to audit for forward-filled duplicates and linear interpolation ramps")
    parser.add_argument("--col", type=str, help="Column name to inspect with --check-ffill")
    parser.add_argument("--group-col", type=str, default=None, help="Optional entity/group column for panel interpolation ramp audit")
    parser.add_argument("--time-col", type=str, default=None, help="Optional time column for ordering and calendar-aligned lag audit")
    parser.add_argument("--demo-jwpe", type=str, help="Output directory for synthetic JWPE 2026 4-part composite demo")
    parser.add_argument("--demo-archetypes", type=str, help="Output directory for synthetic 4 advanced Q1 archetypes demo")
    parser.add_argument("--demo-multivariate", type=str, help="Output directory for PCA Biplot, ECDF, Parallel Coordinates, and Alluvial Mass Balance")
    args = parser.parse_args()

    if args.check_ffill:
        if not args.col:
            raise SystemExit("--col <col_name> is required when using --check-ffill")
        df = pd.read_csv(args.check_ffill)
        _, stats = filter_true_measurements(df, args.col)
        ramp_stats = detect_linear_interpolation_ramps(
            df, args.col, group_col=args.group_col, time_col=args.time_col
        )
        print(json.dumps({"csv": args.check_ffill, "column": args.col, **stats, "interpolation_audit": ramp_stats}, indent=2))
        return

    if args.demo_jwpe:
        saved = _demo_jwpe(Path(args.demo_jwpe))
        print(json.dumps({"saved": [str(p) for p in saved]}, indent=2))
        return

    if args.demo_archetypes:
        saved = _demo_archetypes(Path(args.demo_archetypes))
        print(json.dumps({"saved": [str(p) for p in saved]}, indent=2))
        return

    if args.demo_multivariate:
        saved = _demo_multivariate(Path(args.demo_multivariate))
        print(json.dumps({"saved": [str(p) for p in saved]}, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()

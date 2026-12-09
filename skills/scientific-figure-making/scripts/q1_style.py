"""Q1 Scientific Figure Style & Helper Library (q1_style.py).

Implements four publication presets for Matplotlib:
1. 'sophie_tw4'    - Sophie L. Wang's Tailwind v4 OKLCH 400-fill / 600-stroke system.
2. 'nature_npg'    - Nature Publishing Group (NPG) via SciencePlots + NPG colors.
3. 'elsevier_jece' - Classic Elsevier Q1 (Water Research / JECE) outward-tick style.
4. 'figures4papers'- Bold high-contrast bar/trend style from figures4papers.

CLI usage:
    python q1_style.py --list-presets
    python q1_style.py --palette sophie_tw4
    python q1_style.py --demo <output_dir> --preset sophie_tw4
    python q1_style.py --audit-demo <output_dir>
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
from pathlib import Path
from typing import Any, Iterable, NamedTuple, Sequence

import matplotlib
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np

# ---------------------------------------------------------------------------
# 1. Palettes
# ---------------------------------------------------------------------------

SOPHIE_TW4_PALETTE: dict[str, dict[str, str]] = {
    "blue": {"fill": "#60A5FA", "stroke": "#2563EB", "dark": "#1D4ED8", "bg": "#EFF6FF"},
    "emerald": {"fill": "#34D399", "stroke": "#059669", "dark": "#047857", "bg": "#ECFDF5"},
    "rose": {"fill": "#FB7185", "stroke": "#E11D48", "dark": "#BE123C", "bg": "#FFF1F2"},
    "amber": {"fill": "#FBBF24", "stroke": "#D97706", "dark": "#B45309", "bg": "#FFFBEB"},
    "violet": {"fill": "#A78BFA", "stroke": "#7C3AED", "dark": "#6D28D9", "bg": "#F5F3FF"},
    "cyan": {"fill": "#22D3EE", "stroke": "#0891B2", "dark": "#0E7490", "bg": "#ECFEFF"},
    "slate": {"fill": "#94A3B8", "stroke": "#475569", "dark": "#1E293B", "bg": "#F8FAFC"},
    "neutral": {"fill": "#A3A3A3", "stroke": "#525252", "dark": "#262626", "bg": "#FAFAFA"},
    "red": {"fill": "#F87171", "stroke": "#DC2626", "dark": "#991B1B", "bg": "#FEF2F2"},
    "teal": {"fill": "#2DD4BF", "stroke": "#0D9488", "dark": "#115E59", "bg": "#F0FDFA"},
    "indigo": {"fill": "#818CF8", "stroke": "#4F46E5", "dark": "#3730A3", "bg": "#EEF2FF"},
}

NPG_PALETTE: dict[str, str] = {
    "red": "#E64B35",
    "cyan": "#4DBBD5",
    "green": "#00A087",
    "blue": "#3C5488",
    "orange": "#F39B7F",
    "slate": "#8491B4",
    "mint": "#91D1C2",
    "crimson": "#DC0000",
    "brown": "#7E6148",
    "ochre": "#B09C85",
}

ELSEVIER_PALETTE: dict[str, str] = {
    "navy": "#1B365D",
    "teal": "#008080",
    "crimson": "#C0392B",
    "amber": "#D68910",
    "purple": "#6C3483",
    "charcoal": "#2C3E50",
    "grey": "#7F8C8D",
}

FIGURES4PAPERS_PALETTE: dict[str, str] = {
    "blue_main": "#0F4D92",
    "blue_secondary": "#3775BA",
    "green_1": "#DDF3DE",
    "green_2": "#AADCA9",
    "green_3": "#8BCF8B",
    "red_1": "#F6CFCB",
    "red_2": "#E9A6A1",
    "red_strong": "#B64342",
    "neutral": "#CFCECE",
    "highlight": "#FFD700",
    "teal": "#42949E",
    "violet": "#9A4D8E",
}

PALETTE: dict[str, str] = dict(FIGURES4PAPERS_PALETTE)

DEFAULT_COLORS: list[str] = [
    SOPHIE_TW4_PALETTE[hue]["stroke"]
    for hue in ("blue", "emerald", "rose", "amber", "violet", "cyan", "teal", "indigo", "slate")
]


class PhaseBand(NamedTuple):
    """Represents an operational regime or experimental phase along the x-axis."""

    start: float
    end: float
    label: str


# ---------------------------------------------------------------------------
# 2. Style Presets & Layout Grouping
# ---------------------------------------------------------------------------

def apply_q1_style(preset: str = "sophie_tw4", font_size: int = 10) -> None:
    """Configure Matplotlib rcParams for a specific Q1 publication preset."""
    plt.rcdefaults()

    if preset == "nature_npg":
        if importlib.util.find_spec("scienceplots") is not None:
            import scienceplots  # noqa: F401
            plt.style.use(["science", "nature", "no-latex"])
        plt.rcParams.update({
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": font_size,
            "axes.labelsize": font_size,
            "axes.titlesize": font_size + 1,
            "legend.fontsize": max(8.0, font_size - 1),
            "xtick.labelsize": max(8.0, font_size - 1),
            "ytick.labelsize": max(8.0, font_size - 1),
            "xtick.direction": "in",
            "ytick.direction": "in",
            "axes.linewidth": 0.9,
        })
    elif preset == "elsevier_jece":
        plt.rcParams.update({
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": font_size,
            "axes.labelsize": font_size + 0.5,
            "axes.titlesize": font_size + 1,
            "legend.fontsize": max(8.0, font_size - 0.5),
            "xtick.labelsize": max(8.0, font_size - 0.5),
            "ytick.labelsize": max(8.0, font_size - 0.5),
            "xtick.direction": "out",
            "ytick.direction": "out",
            "axes.linewidth": 1.1,
            "axes.spines.top": True,
            "axes.spines.right": True,
        })
    elif preset == "figures4papers":
        plt.rcParams.update({
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
            "font.size": max(font_size, 14),
            "axes.linewidth": 2.2,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
        })
    elif preset == "sophie_tw4":
        plt.rcParams.update({
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": font_size,
            "axes.labelsize": font_size + 0.5,
            "axes.titlesize": font_size + 1,
            "legend.fontsize": max(8.0, font_size - 0.5),
            "xtick.labelsize": max(8.0, font_size - 0.5),
            "ytick.labelsize": max(8.0, font_size - 0.5),
            "axes.linewidth": 1.0,
            "axes.edgecolor": "#334155",
            "axes.labelcolor": "#0F172A",
            "xtick.color": "#334155",
            "ytick.color": "#334155",
            "xtick.direction": "out",
            "ytick.direction": "out",
            "legend.frameon": True,
            "legend.facecolor": "#FFFFFF",
            "legend.edgecolor": "#CBD5E1",
            "legend.framealpha": 0.92,
        })
    else:
        raise ValueError(
            f"Unknown preset '{preset}'. Choose from: sophie_tw4, nature_npg, elsevier_jece, figures4papers."
        )

    # Always enforce lossless TrueType vector font embedding and monospace fallback
    plt.rcParams.update({
        "font.monospace": ["B612 Mono", "JetBrains Mono", "Consolas", "DejaVu Sans Mono"],
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "figure.dpi": 150,
        "savefig.dpi": 300,
    })


def set_perceptual_grouping(
    fig: matplotlib.figure.Figure,
    group_axis: str = "row",
    tight_gap: float = 0.14,
    wide_gap: float = 0.34,
) -> None:
    """Adjust hspace/wspace so multi-panel grids group visually by row or column.

    - group_axis='row': tighter horizontal spacing (wspace), wider vertical spacing (hspace)
      so each row reads as a cohesive unit.
    - group_axis='col': tighter vertical spacing (hspace), wider horizontal spacing (wspace)
      so each column stack reads as a single timeline or mechanism chain.
    - group_axis='balanced': equal moderate spacing.
    """
    if group_axis == "row":
        fig.subplots_adjust(wspace=tight_gap, hspace=wide_gap)
    elif group_axis == "col":
        fig.subplots_adjust(hspace=tight_gap, wspace=wide_gap)
    elif group_axis == "balanced":
        mid = (tight_gap + wide_gap) / 2.0
        fig.subplots_adjust(hspace=mid, wspace=mid)
    else:
        raise ValueError("group_axis must be 'row', 'col', or 'balanced'.")


# ---------------------------------------------------------------------------
# 3. High-Signal Plotting Primitives
# ---------------------------------------------------------------------------

def plot_paired_series(
    ax: matplotlib.axes.Axes,
    x: Sequence[float] | np.ndarray,
    y: Sequence[float] | np.ndarray,
    hue: str = "blue",
    label: str | None = None,
    marker: str = "o",
    linestyle: str = "-",
    primary: bool = True,
    markersize: float | None = None,
    alpha: float = 0.95,
    zorder: int = 3,
):
    """Plot a line + marker series using Tailwind v4 400-fill and 600-stroke pairing."""
    shades = SOPHIE_TW4_PALETTE.get(hue, SOPHIE_TW4_PALETTE["blue"])
    lw = 1.5 if primary else 1.15
    ms = markersize if markersize is not None else (4.6 if primary else 4.0)
    mew = 0.95 if primary else 0.85

    return ax.plot(
        x,
        y,
        linestyle=linestyle,
        linewidth=lw,
        color=shades["stroke"],
        marker=marker,
        markersize=ms,
        markerfacecolor=shades["fill"],
        markeredgecolor=shades["stroke"],
        markeredgewidth=mew,
        alpha=alpha,
        label=label,
        zorder=zorder,
    )


def plot_scatter_with_fit(
    ax: matplotlib.axes.Axes,
    x: Sequence[float] | np.ndarray,
    y: Sequence[float] | np.ndarray,
    hue: str = "blue",
    emphasize: str = "fit",
    fit_degree: int = 1,
    label_samples: str = "Samples",
    label_fit: str = "Linear Fit",
):
    """Plot scatter points with a polynomial trend fit using Sophie L. Wang's hierarchy toggle.

    - emphasize='fit': scatter points are muted (s=16, alpha=0.38, zorder=2) and the polynomial
      fit line is foregrounded (lw=2.2, alpha=0.98, zorder=4).
    - emphasize='samples': scatter points are foregrounded (s=32, alpha=0.92, zorder=4 with
      400-fill/600-stroke) and the fit line is muted (lw=1.1, linestyle='--', alpha=0.55, zorder=2).
    """
    if emphasize not in ("fit", "samples"):
        raise ValueError("emphasize must be 'fit' or 'samples'.")

    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    shades = SOPHIE_TW4_PALETTE.get(hue, SOPHIE_TW4_PALETTE["blue"])

    coeffs = np.polyfit(x_arr, y_arr, fit_degree)
    xs = np.linspace(float(np.min(x_arr)), float(np.max(x_arr)), 200)
    ys = np.polyval(coeffs, xs)

    if emphasize == "fit":
        sc = ax.scatter(
            x_arr,
            y_arr,
            s=16,
            facecolors=shades["fill"],
            edgecolors=shades["stroke"],
            linewidths=0.6,
            alpha=0.38,
            zorder=2,
            label=label_samples,
        )
        (ln,) = ax.plot(
            xs,
            ys,
            color=shades["stroke"],
            linewidth=2.2,
            linestyle="-",
            alpha=0.98,
            zorder=4,
            label=label_fit,
        )
    else:
        sc = ax.scatter(
            x_arr,
            y_arr,
            s=32,
            facecolors=shades["fill"],
            edgecolors=shades["stroke"],
            linewidths=0.95,
            alpha=0.92,
            zorder=4,
            label=label_samples,
        )
        (ln,) = ax.plot(
            xs,
            ys,
            color=shades["dark"],
            linewidth=1.1,
            linestyle="--",
            alpha=0.55,
            zorder=2,
            label=label_fit,
        )

    return sc, ln


def pick_extremes(
    df: Any,
    xcol: str,
    ycol: str,
    namecol: str,
) -> list[tuple[str, Any]]:
    """Select the four axis-extreme rows ('min_x', 'max_x', 'min_y', 'max_y'), deduplicating entities."""
    roles = [
        ("min_x", df.nsmallest(1, xcol)),
        ("max_x", df.nlargest(1, xcol)),
        ("min_y", df.nsmallest(1, ycol)),
        ("max_y", df.nlargest(1, ycol)),
    ]
    seen: set[Any] = set()
    out: list[tuple[str, Any]] = []
    for role, sub in roles:
        if len(sub) == 0:
            continue
        row = sub.iloc[0]
        name = row[namecol]
        if name not in seen:
            seen.add(name)
            out.append((role, row))
    return out


def label_extremes(
    ax: matplotlib.axes.Axes,
    rows: Iterable[tuple[str, Any]],
    xcol: str,
    ycol: str,
    text_fn: Any,
    fontsize: float = 8.5,
    text_color: str = "#334155",
    ring_color: str = "#0F172A",
    halo_color: str = "white",
) -> None:
    """Label axis-extreme points with leader lines, ringed markers, and boundary-flip collision guards.

    Throws each extreme label into its nearest interior corner and flips the vertical offset
    inward when a point sits within the bottom 12% or top 12% of the y-axis span.
    """
    place = {
        "min_x": (24, -18, "left"),
        "max_x": (-24, -18, "right"),
        "min_y": (24, -18, "left"),
        "max_y": (-24, 18, "right"),
    }
    halo = [pe.withStroke(linewidth=2.4, foreground=halo_color)]
    y0, y1 = ax.get_ylim()
    span = (y1 - y0) or 1.0
    xs: list[float] = []
    ys: list[float] = []
    for role, r in rows:
        dx, dy, ha = place.get(role, (20, 16, "left"))
        xv = float(r[xcol])
        yv = float(r[ycol])
        frac = (yv - y0) / span
        if dy < 0 and frac < 0.12:
            dy = -dy
        elif dy > 0 and frac > 0.88:
            dy = -dy
        ax.annotate(
            str(text_fn(r)),
            (xv, yv),
            textcoords="offset points",
            xytext=(dx, dy),
            fontsize=fontsize,
            color=text_color,
            path_effects=halo,
            zorder=5,
            ha=ha,
            va="center",
            arrowprops=dict(
                arrowstyle="-",
                lw=0.75,
                color="#64748B",
                shrinkA=1,
                shrinkB=4,
            ),
        )
        xs.append(xv)
        ys.append(yv)
    if xs:
        ax.scatter(
            xs,
            ys,
            s=42,
            facecolors="none",
            edgecolors=ring_color,
            linewidths=1.1,
            zorder=4,
            label="_nolegend_",
        )


def plot_paired_bars(
    ax: matplotlib.axes.Axes,
    categories: Sequence[str],
    series: Sequence[Sequence[float]],
    labels: Sequence[str],
    hues: Sequence[str] = ("blue", "emerald", "rose", "violet", "amber"),
    ylabel: str | None = None,
    annotate: bool = True,
    fmt: str = "{:.2f}",
):
    """Plot grouped bars with 400-level interior fills and 600-level borders."""
    x = np.arange(len(categories))
    n_groups = len(series)
    width = min(0.76 / max(n_groups, 1), 0.32)

    containers = []
    for idx, (values, label) in enumerate(zip(series, labels)):
        hue_key = hues[idx % len(hues)]
        shades = SOPHIE_TW4_PALETTE.get(hue_key, SOPHIE_TW4_PALETTE["blue"])
        offset = (idx - (n_groups - 1) / 2.0) * width
        bars = ax.bar(
            x + offset,
            values,
            width=width * 0.92,
            label=label,
            color=shades["fill"],
            edgecolor=shades["stroke"],
            linewidth=1.2,
            zorder=3,
        )
        containers.append(bars)
        if annotate:
            for rect in bars:
                h = rect.get_height()
                ax.annotate(
                    fmt.format(h),
                    xy=(rect.get_x() + rect.get_width() / 2.0, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    color=shades["dark"],
                    fontweight="bold",
                )

    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    if ylabel:
        ax.set_ylabel(ylabel, fontweight="bold")
    ax.grid(axis="y", linestyle=":", alpha=0.45, zorder=0)
    return containers


def add_phase_bands(
    ax: matplotlib.axes.Axes,
    phases: Iterable[PhaseBand],
    show_labels: bool = True,
    label_y: float = 1.03,
) -> None:
    """Draw alternating background regime bands and dashed vertical phase boundaries."""
    phase_list = list(phases)
    for idx, phase in enumerate(phase_list):
        if idx % 2 == 1:
            ax.axvspan(phase.start, phase.end, color="#F1F5F9", alpha=0.65, zorder=0, label="_nolegend_")
        if idx > 0:
            ax.axvline(
                phase.start,
                color="#64748B",
                linestyle="--",
                linewidth=0.95,
                alpha=0.85,
                zorder=2,
                label="_nolegend_",
            )
        if show_labels:
            mid_x = (phase.start + phase.end) / 2.0
            ax.text(
                mid_x,
                label_y,
                phase.label,
                transform=ax.get_xaxis_transform(),
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color="#1E293B",
                bbox=dict(
                    boxstyle="round,pad=0.22",
                    facecolor="#F8FAFC",
                    edgecolor="#CBD5E1",
                    linewidth=0.75,
                ),
            )


def add_panel_badge(
    ax: matplotlib.axes.Axes,
    badge: str = "(a)",
    loc: str = "inside_tl",
) -> None:
    """Add a collision-free panel identifier badge such as '(a)'."""
    if loc == "inside_tl":
        ax.text(
            0.015,
            0.92,
            badge,
            transform=ax.transAxes,
            fontsize=11,
            fontweight="bold",
            va="top",
            ha="left",
            color="#0F172A",
            bbox=dict(
                boxstyle="round,pad=0.18",
                facecolor="white",
                edgecolor="none",
                alpha=0.85,
            ),
            zorder=10,
        )
    else:
        ax.text(
            -0.08,
            1.04,
            badge,
            transform=ax.transAxes,
            fontsize=11,
            fontweight="bold",
            va="bottom",
            ha="right",
            color="#0F172A",
        )


def audit_layout(
    fig: matplotlib.figure.Figure,
    tol_px: float = 2.0,
    storyboard_path: str | Path | None = None,
) -> dict[str, Any]:
    """Detect screen-space bounding-box collisions among titles, axis labels, badges, annotations, and legends."""
    import re as _re

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    items: list[dict[str, Any]] = []
    unit_warnings: list[str] = []
    badge_Order_tokens: list[str] = []
    unit_pat = _re.compile(r"(\([^)]+\)|\[[^\]]+\]|%|[$]|ratio|score|index|p-value)", _re.IGNORECASE)
    badge_pat = _re.compile(r"^\(\s*([a-zA-Z])\s*\)$")

    def _add_box(artist: Any, kind: str, ax_idx: int, label_text: str) -> None:
        if artist is None or not artist.get_visible():
            return
        txt_clean = label_text.strip()
        if not txt_clean and kind != "legend":
            return
        try:
            bbox = artist.get_window_extent(renderer)
        except Exception:
            return
        if bbox.width <= 2.0 * tol_px or bbox.height <= 2.0 * tol_px:
            return
        items.append({
            "kind": kind,
            "ax_idx": ax_idx,
            "text": txt_clean[:60],
            "x0": float(bbox.x0 + tol_px),
            "y0": float(bbox.y0 + tol_px),
            "x1": float(bbox.x1 - tol_px),
            "y1": float(bbox.y1 - tol_px),
        })

    for ax_idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        _add_box(ax.title, "title", ax_idx, ax.get_title())
        xlbl = ax.get_xlabel().strip()
        ylbl = ax.get_ylabel().strip()
        _add_box(ax.xaxis.label, "xlabel", ax_idx, xlbl)
        _add_box(ax.yaxis.label, "ylabel", ax_idx, ylbl)
        if xlbl and not unit_pat.search(xlbl):
            unit_warnings.append(f"ax{ax_idx}:xlabel('{xlbl[:40]}') lacks explicit unit in parentheses/brackets")
        if ylbl and not unit_pat.search(ylbl):
            unit_warnings.append(f"ax{ax_idx}:ylabel('{ylbl[:40]}') lacks explicit unit in parentheses/brackets")
        zaxis = getattr(ax, "zaxis", None)
        if zaxis is not None and hasattr(ax, "get_zlabel"):
            _add_box(zaxis.label, "zlabel", ax_idx, ax.get_zlabel())

        leg = ax.get_legend()
        if leg is not None:
            _add_box(leg, "legend", ax_idx, f"legend_ax{ax_idx}")

        for txt in ax.texts:
            if not txt.get_visible():
                continue
            s = txt.get_text().strip()
            if not s:
                continue
            m_badge = badge_pat.match(s)
            if m_badge:
                badge_Order_tokens.append(m_badge.group(1).lower())
            has_bbox = txt.get_bbox_patch() is not None
            kind = "badge_or_box" if has_bbox else "text"
            _add_box(txt, kind, ax_idx, s)

        tick_list = []
        if ax.xaxis.get_visible():
            tick_list += list(ax.get_xticklabels())
        if ax.yaxis.get_visible():
            tick_list += list(ax.get_yticklabels())
        if hasattr(ax, "get_zticklabels"):
            tick_list += list(ax.get_zticklabels())
        for tick_lbl in tick_list:
            if tick_lbl.get_visible() and tick_lbl.get_text().strip():
                _add_box(tick_lbl, "tick_label", ax_idx, tick_lbl.get_text())

    for fig_leg_idx, leg in enumerate( getattr(fig, "legends", []) ):
        _add_box(leg, "legend", -1 - fig_leg_idx, f"fig_legend_{fig_leg_idx}")

    for fig_txt in getattr(fig, "texts", []):
        if fig_txt.get_visible() and fig_txt.get_text().strip():
            _add_box(fig_txt, "fig_text", -1, fig_txt.get_text())

    collisions: list[dict[str, Any]] = []
    n = len(items)
    for i in range(n):
        a = items[i]
        for j in range(i + 1, n):
            b = items[j]
            # Exclude tick-to-tick overlaps; check tick labels against titles, axis labels (including same-axis zlabel), and badges
            if a["kind"] == "tick_label" and b["kind"] == "tick_label":
                continue
            if a["kind"] == "tick_label" and (
                (a["ax_idx"] == b["ax_idx"] and b["kind"] not in ("zlabel", "title"))
                or b["kind"] not in ("title", "xlabel", "ylabel", "zlabel")
            ):
                continue
            if b["kind"] == "tick_label" and (
                (a["ax_idx"] == b["ax_idx"] and a["kind"] not in ("zlabel", "title"))
                or a["kind"] not in ("title", "xlabel", "ylabel", "zlabel")
            ):
                continue

            overlap_x = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
            overlap_y = min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
            if overlap_x > 0 and overlap_y > 0:
                collisions.append({
                    "item_a": f"ax{a['ax_idx']}:{a['kind']}({a['text']})",
                    "item_b": f"ax{b['ax_idx']}:{b['kind']}({b['text']})",
                    "overlap_px": [round(overlap_x, 2), round(overlap_y, 2)],
                })

    badge_order_warnings: list[str] = []
    if len(badge_Order_tokens) > 1 and badge_Order_tokens != sorted(badge_Order_tokens):
        badge_order_warnings.append(
            f"Panel badges {badge_Order_tokens} are not in monotonic causal order {sorted(badge_Order_tokens)}"
        )

    storyboard_warnings: list[str] = []
    if storyboard_path is not None:
        sb_file = Path(storyboard_path)
        if sb_file.is_file():
            try:
                sb_data = json.loads(sb_file.read_text(encoding="utf-8-sig"))
                hue_map = sb_data.get("semantic_hue_map") or {}
                if isinstance(hue_map, dict) and hue_map:
                    for ax_idx, ax in enumerate(fig.axes):
                        for line in ax.get_lines():
                            lbl = str(line.get_label() or "").strip()
                            if not lbl or lbl.startswith("_"):
                                continue
                            for entity, hue_name in hue_map.items():
                                if entity.lower() in lbl.lower() and hue_name in SOPHIE_TW4_PALETTE:
                                    expected_hex = SOPHIE_TW4_PALETTE[hue_name]["stroke"].lower()
                                    actual_hex = str(matplotlib.colors.to_hex(line.get_color())).lower()
                                    if actual_hex != expected_hex:
                                        storyboard_warnings.append(
                                            f"ax{ax_idx}:line('{lbl}') color {actual_hex} != semantic_hue_map[{entity!r}] ({hue_name}:{expected_hex})"
                                        )
            except Exception as exc:
                storyboard_warnings.append(f"Could not parse storyboard '{sb_file}': {exc}")

    return {
        "collision_count": len(collisions),
        "collisions": collisions,
        "unit_warnings": unit_warnings,
        "badge_order_warnings": badge_order_warnings,
        "storyboard_warnings": storyboard_warnings,
    }


def _read_png_ihdr_dimensions(png_path: str | Path | None) -> dict[str, int] | None:
    """Parse actual PNG pixel width and height from the binary IHDR header."""
    if png_path is None:
        return None
    p = Path(png_path)
    if not p.is_file():
        return None
    try:
        header = p.read_bytes()[:24]
        if len(header) >= 24 and header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR":
            width = int.from_bytes(header[16:20], byteorder="big", signed=False)
            height = int.from_bytes(header[20:24], byteorder="big", signed=False)
            return {"width": width, "height": height}
    except Exception:
        return None
    return None


def _is_decorative_nolegend(artist: Any) -> bool:
    lbl = str(getattr(artist, "get_label", lambda: "")() or "").strip()
    return lbl == "_nolegend_"


def _is_helper_or_colorbar_axis(ax: matplotlib.axes.Axes) -> bool:
    """Return True if an Axes instance is a colorbar, legend-only/spacer axis, or tiny inset helper."""
    if not ax.get_visible():
        return True
    lbl = str(ax.get_label() or "").lower()
    if "<colorbar>" in lbl or "colorbar" in lbl or getattr(ax, "_colorbar", None) is not None:
        return True
    if not getattr(ax, "axison", True):
        has_data_artists = (
            bool(getattr(ax, "images", []))
            or bool(getattr(ax, "collections", []))
            or bool(getattr(ax, "containers", []))
            or bool(getattr(ax, "patches", []))
            or any(
                ln.get_visible() and not _is_decorative_nolegend(ln) and len(ln.get_xdata()) > 0
                for ln in ax.get_lines()
            )
        )
        if not has_data_artists:
            return True
    pos = ax.get_position()
    if pos.width < 0.06 or pos.height < 0.06:
        return True
    return False


def _group_primary_panels(fig: matplotlib.figure.Figure) -> list[list[matplotlib.axes.Axes]]:
    """Group visible non-helper axes into physical panels (merging twin axes that share identical bounds)."""
    panels: list[tuple[tuple[float, float, float, float], list[matplotlib.axes.Axes]]] = []
    for ax in fig.axes:
        if _is_helper_or_colorbar_axis(ax):
            continue
        pos = ax.get_position()
        bounds = (round(float(pos.x0), 2), round(float(pos.y0), 2), round(float(pos.width), 2), round(float(pos.height), 2))
        matched = False
        for b_key, ax_group in panels:
            if all(abs(a - b) <= 0.02 for a, b in zip(bounds, b_key)):
                ax_group.append(ax)
                matched = True
                break
        if not matched:
            panels.append((bounds, [ax]))
    return [grp for _, grp in panels]


def _count_panel_series(ax_group: list[matplotlib.axes.Axes]) -> int:
    """Count distinct data series across an axis and any attached twin axes."""
    total = 0
    for ax in ax_group:
        container_artists: set[int] = set()
        for cont in getattr(ax, "containers", []):
            for child in getattr(cont, "get_children", lambda: [])():
                container_artists.add(id(child))
            for patch in getattr(cont, "patches", []):
                container_artists.add(id(patch))
            if _is_decorative_nolegend(cont):
                continue
            total += 1

        for im in getattr(ax, "images", []):
            if not im.get_visible() or id(im) in container_artists or _is_decorative_nolegend(im):
                continue
            total += 1

        x_trans = ax.get_xaxis_transform()
        y_trans = ax.get_yaxis_transform()
        for ln in ax.get_lines():
            if not ln.get_visible() or id(ln) in container_artists or _is_decorative_nolegend(ln):
                continue
            tr = ln.get_transform()
            if tr == x_trans or tr == y_trans:
                continue
            xdata = np.asarray(ln.get_xdata(), dtype=float) if len(ln.get_xdata()) else np.array([])
            if xdata.size == 0:
                continue
            total += 1

        for coll in ax.collections:
            if not coll.get_visible() or id(coll) in container_artists or _is_decorative_nolegend(coll):
                continue
            if isinstance(coll, matplotlib.collections.QuadMesh):
                total += 1
                continue
            arr = getattr(coll, "get_array", lambda: None)()
            if arr is not None and np.size(arr) > 0:
                total += 1
                continue
            if hasattr(coll, "get_facecolor"):
                fc = coll.get_facecolor()
                if len(fc) == 0:
                    continue
                if len(fc) == 1 and float(fc[0][-1]) == 0.0:
                    continue
            total += 1

        if total == 0 and getattr(ax, "patches", []):
            vis_patches = [
                p
                for p in ax.patches
                if p.get_visible()
                and id(p) not in container_artists
                and not _is_decorative_nolegend(p)
                and p.get_transform() not in (x_trans, y_trans)
            ]
            if vis_patches:
                face_colors = {str(p.get_facecolor()) for p in vis_patches}
                total += max(1, len(face_colors))
    return total


_MATH_WRAP_RE = re.compile(r"\\(?:mathdefault|mathrm|mathsf|mathbf|mathit)\{([^{}]*)\}")
_SCI_POW_RE = re.compile(r"^(?:([+-]?\d+(?:\.\d+)?)\s*[×x*\\times]+\s*)?10\^\{?([+-]?\d+)\}?$")


def _strip_math_wrappers(txt: str) -> str:
    s = str(txt or "").strip()
    if "$" in s:
        s = s.replace("$", "")
    prev = None
    while prev != s:
        prev = s
        s = _MATH_WRAP_RE.sub(r"\1", s)
    return s.strip()


def _is_numeric_tick_label(txt: str) -> bool:
    cleaned = _strip_math_wrappers(txt).replace("\u2212", "-").replace("−", "-").replace(",", "").rstrip("%°").strip()
    if not cleaned:
        return True
    m_pow = _SCI_POW_RE.match(cleaned)
    if m_pow:
        return True
    try:
        float(cleaned)
        return True
    except ValueError:
        return False


def _append_clean_label_lines(target: list[str], raw_text: str) -> None:
    unwrapped = _strip_math_wrappers(raw_text)
    for line in unwrapped.splitlines():
        part = line.strip()
        if part:
            target.append(part)


def _count_panel_categories_and_labels(ax_group: list[matplotlib.axes.Axes]) -> tuple[int, list[str]]:
    """Count rendered x/y tick categories and collect all visible tick/axis/title label strings."""
    primary = ax_group[0]
    label_strings: list[str] = []
    for ax in ax_group:
        for s in (ax.get_title(), ax.get_xlabel(), ax.get_ylabel()):
            s_clean = str(s or "").strip()
            if s_clean:
                _append_clean_label_lines(label_strings, s_clean)

    # Check if categorical bar containers exist
    bar_cat_count = 0
    for ax in ax_group:
        for cont in getattr(ax, "containers", []):
            if not _is_decorative_nolegend(cont) and hasattr(cont, "patches") and len(cont.patches) > 0:
                bar_cat_count = max(bar_cat_count, len(cont.patches))

    in_bounds_xticks: list[str] = []
    if primary.xaxis.get_visible():
        x0, x1 = primary.get_xlim()
        x_lo, x_hi = min(float(x0), float(x1)) - 1e-6, max(float(x0), float(x1)) + 1e-6
        for pos, lbl_obj in zip(primary.get_xticks(), primary.get_xticklabels()):
            if not lbl_obj.get_visible():
                continue
            txt = lbl_obj.get_text().strip()
            if txt and x_lo <= float(pos) <= x_hi:
                in_bounds_xticks.append(txt)
                _append_clean_label_lines(label_strings, txt)

    for ax in ax_group:
        if ax.yaxis.get_visible():
            y0, y1 = ax.get_ylim()
            y_lo, y_hi = min(float(y0), float(y1)) - 1e-6, max(float(y0), float(y1)) + 1e-6
            for pos, lbl_obj in zip(ax.get_yticks(), ax.get_yticklabels()):
                if not lbl_obj.get_visible():
                    continue
                txt = lbl_obj.get_text().strip()
                if txt and y_lo <= float(pos) <= y_hi:
                    _append_clean_label_lines(label_strings, txt)

    if bar_cat_count > 0:
        cat_count = bar_cat_count
    else:
        has_non_numeric = any(not _is_numeric_tick_label(t) for t in in_bounds_xticks)
        cat_count = len(in_bounds_xticks) if has_non_numeric else 0
    return cat_count, label_strings


def extract_figure_manifest(
    fig: matplotlib.figure.Figure,
    pdf_path: str | Path | None = None,
    png_path: str | Path | None = None,
    figure_id: str | None = None,
    max_panels: int = 4,
    max_panels_per_row: int = 3,
    max_categories_per_panel: int = 8,
    max_series_per_panel: int = 4,
    max_label_chars_limit: int = 28,
    min_font_pt: float = 8.0,
    min_rendered_font_pt: float = 6.5,
    target_latex_width_in: float = 6.75,
    storyboard_path: str | Path | None = None,
    source_ids: Sequence[str] | None = None,
    dpi: int | float | None = None,
) -> dict[str, Any]:
    """Extract live Matplotlib renderer density metrics and build figure_manifest.json entry (BRIEF.md 4.8)."""
    import hashlib as _hashlib

    audit_res = audit_layout(fig, storyboard_path=storyboard_path)
    fig._q1_audit_result = audit_res  # type: ignore[attr-defined]

    panel_groups = _group_primary_panels(fig)
    n_panels = len(panel_groups)

    # Group panels into rows by vertical position y0
    row_buckets: list[tuple[float, int]] = []
    for grp in panel_groups:
        y0 = float(grp[0].get_position().y0)
        matched_idx = -1
        for idx, (r_y, _) in enumerate(row_buckets):
            if abs(y0 - r_y) <= 0.08:
                matched_idx = idx
                break
        if matched_idx >= 0:
            r_y, cnt = row_buckets[matched_idx]
            row_buckets[matched_idx] = (r_y, cnt + 1)
        else:
            row_buckets.append((y0, 1))
    panels_per_row = max((cnt for _, cnt in row_buckets), default=0)

    series_per_panel: list[int] = []
    categories_per_panel: list[int] = []
    all_label_strings: list[str] = []

    for grp in panel_groups:
        series_per_panel.append(_count_panel_series(grp))
        cat_cnt, lbls = _count_panel_categories_and_labels(grp)
        categories_per_panel.append(cat_cnt)
        all_label_strings.extend(lbls)

    max_series_obs = max(series_per_panel, default=0)
    max_categories_obs = max(categories_per_panel, default=0)
    max_label_chars = max((len(s) for s in all_label_strings), default=0)

    # Collect visible text font sizes across the figure
    font_sizes: list[float] = []
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        for t_obj in [ax.title, ax.xaxis.label, ax.yaxis.label] + list(ax.texts):
            if t_obj is not None and t_obj.get_visible() and str(t_obj.get_text() or "").strip():
                font_sizes.append(float(t_obj.get_fontsize()))
        if ax.xaxis.get_visible():
            x0, x1 = ax.get_xlim()
            x_lo, x_hi = min(float(x0), float(x1)) - 1e-6, max(float(x0), float(x1)) + 1e-6
            for pos, t_obj in zip(ax.get_xticks(), ax.get_xticklabels()):
                if t_obj.get_visible() and str(t_obj.get_text() or "").strip() and x_lo <= float(pos) <= x_hi:
                    font_sizes.append(float(t_obj.get_fontsize()))
        if ax.yaxis.get_visible():
            y0, y1 = ax.get_ylim()
            y_lo, y_hi = min(float(y0), float(y1)) - 1e-6, max(float(y0), float(y1)) + 1e-6
            for pos, t_obj in zip(ax.get_yticks(), ax.get_yticklabels()):
                if t_obj.get_visible() and str(t_obj.get_text() or "").strip() and y_lo <= float(pos) <= y_hi:
                    font_sizes.append(float(t_obj.get_fontsize()))
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            for lt in leg.get_texts():
                if str(lt.get_text() or "").strip():
                    font_sizes.append(float(lt.get_fontsize()))
    for leg in getattr(fig, "legends", []):
        if leg.get_visible():
            for lt in leg.get_texts():
                if str(lt.get_text() or "").strip():
                    font_sizes.append(float(lt.get_fontsize()))
    for ft in getattr(fig, "texts", []):
        if ft.get_visible() and str(ft.get_text() or "").strip():
            font_sizes.append(float(ft.get_fontsize()))

    min_font_size_pt = round(min(font_sizes) if font_sizes else float(plt.rcParams.get("font.size", 10.0)), 2)
    fig_width_in = max(float(fig.get_figwidth()), 1e-6)
    scale_factor = min(1.0, float(target_latex_width_in) / fig_width_in)
    estimated_min_rendered_font_pt = round(min_font_size_pt * scale_factor, 2)

    resolved_dpi = int(round(float(dpi if dpi is not None else (plt.rcParams.get("savefig.dpi", 300) or 300))))
    png_dims = _read_png_ihdr_dimensions(png_path)
    if png_dims is None:
        png_dims = {
            "width": int(round(float(fig.get_figwidth()) * resolved_dpi)),
            "height": int(round(float(fig.get_figheight()) * resolved_dpi)),
        }

    budget_violations: list[str] = []
    if n_panels > max_panels:
        budget_violations.append(f"n_panels ({n_panels}) exceeds max_panels ({max_panels})")
    if panels_per_row > max_panels_per_row:
        budget_violations.append(
            f"panels_per_row ({panels_per_row}) exceeds max_panels_per_row ({max_panels_per_row})"
        )
    for idx, s_cnt in enumerate(series_per_panel):
        if s_cnt > max_series_per_panel:
            budget_violations.append(
                f"panel {idx} series_per_panel ({s_cnt}) exceeds max_series_per_panel ({max_series_per_panel})"
            )
    for idx, c_cnt in enumerate(categories_per_panel):
        if c_cnt > max_categories_per_panel:
            budget_violations.append(
                f"panel {idx} categories_per_panel ({c_cnt}) exceeds max_categories_per_panel ({max_categories_per_panel})"
            )
    if max_label_chars > max_label_chars_limit:
        budget_violations.append(
            f"max_label_chars ({max_label_chars}) exceeds max_label_chars_limit ({max_label_chars_limit})"
        )
    if min_font_size_pt < min_font_pt:
        budget_violations.append(
            f"min_font_size_pt ({min_font_size_pt}pt) is below min_font_pt ({min_font_pt}pt)"
        )
    if estimated_min_rendered_font_pt < min_rendered_font_pt:
        budget_violations.append(
            f"estimated_min_rendered_font_pt ({estimated_min_rendered_font_pt}pt at {target_latex_width_in}in) "
            f"is below min_rendered_font_pt ({min_rendered_font_pt}pt)"
        )
    if audit_res.get("storyboard_warnings"):
        for sw in audit_res["storyboard_warnings"]:
            budget_violations.append(f"storyboard_hue_mismatch: {sw}")

    collisions_detected = int(audit_res.get("collision_count", 0))
    passed = collisions_detected == 0 and len(budget_violations) == 0

    resolved_fig_id = figure_id
    if not resolved_fig_id:
        if pdf_path is not None:
            resolved_fig_id = Path(pdf_path).stem
        elif png_path is not None:
            resolved_fig_id = Path(png_path).stem
        else:
            resolved_fig_id = "figure"

    resolved_source_ids: list[str] = [str(s) for s in source_ids if str(s).strip()] if source_ids else []
    if not resolved_source_ids and storyboard_path is not None and Path(storyboard_path).is_file():
        try:
            sb_data = json.loads(Path(storyboard_path).read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid storyboard JSON in '{storyboard_path}': {exc}") from exc
        if isinstance(sb_data, dict):
            for sb_fig in sb_data.get("figures", []):
                if isinstance(sb_fig, dict) and str(sb_fig.get("id", "")).lower() == str(resolved_fig_id).lower():
                    if isinstance(sb_fig.get("source_ids"), list) and sb_fig["source_ids"]:
                        resolved_source_ids = [str(x) for x in sb_fig["source_ids"] if str(x).strip()]
                        break
    if not resolved_source_ids:
        resolved_source_ids = [f"figure:{resolved_fig_id}"]

    pdf_sha256 = None
    if pdf_path is not None and Path(pdf_path).is_file():
        pdf_sha256 = _hashlib.sha256(Path(pdf_path).read_bytes()).hexdigest()
    png_sha256 = None
    if png_path is not None and Path(png_path).is_file():
        png_sha256 = _hashlib.sha256(Path(png_path).read_bytes()).hexdigest()

    return {
        "figure_id": str(resolved_fig_id),
        "pdf_path": str(pdf_path) if pdf_path is not None else None,
        "png_path": str(png_path) if png_path is not None else None,
        "pdf_sha256": pdf_sha256,
        "png_sha256": png_sha256,
        "png_dimensions_px": png_dims,
        "dpi": resolved_dpi,
        "n_panels": n_panels,
        "panels": n_panels,
        "panels_per_row": panels_per_row,
        "series_per_panel": series_per_panel,
        "max_series_per_panel": max_series_obs,
        "max_series": max_series_obs,
        "categories_per_panel": categories_per_panel,
        "max_categories_per_panel": max_categories_obs,
        "max_categories": max_categories_obs,
        "max_label_chars": max_label_chars,
        "min_font_size_pt": min_font_size_pt,
        "estimated_min_rendered_font_pt": estimated_min_rendered_font_pt,
        "target_latex_width_in": float(target_latex_width_in),
        "collisions_detected": collisions_detected,
        "Collision_Audit_Passed": collisions_detected == 0,
        "Density_Budget_Passed": bool(passed),
        "collisions": audit_res.get("collisions", []),
        "budget_violations": budget_violations,
        "source_ids": resolved_source_ids,
        "passed": passed,
        "thresholds": {
            "max_panels": max_panels,
            "max_panels_per_row": max_panels_per_row,
            "max_categories_per_panel": max_categories_per_panel,
            "max_series_per_panel": max_series_per_panel,
            "max_label_chars_limit": max_label_chars_limit,
            "min_font_pt": min_font_pt,
            "min_rendered_font_pt": min_rendered_font_pt,
        },
    }


def _write_manifest_files(base: Path, manifest: dict[str, Any]) -> Path:
    """Write <stem>.manifest.json and merge into figure_manifest.json in the same directory."""
    sidecar = base.with_name(f"{base.name}.manifest.json")
    sidecar.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    agg_path = base.parent / "figure_manifest.json"
    agg_data: dict[str, Any] = {"schema_version": "1.0", "figures": {}, "entries": [], "manifests": []}
    if agg_path.is_file():
        try:
            loaded = json.loads(agg_path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in '{agg_path}': {exc}") from exc
        if isinstance(loaded, dict) and "figures" in loaded and isinstance(loaded["figures"], dict):
            agg_data = loaded
    fig_id = str(manifest.get("figure_id") or base.name)
    agg_data.setdefault("figures", {})[fig_id] = manifest
    manifest_list = list(agg_data["figures"].values())
    agg_data["entries"] = manifest_list
    agg_data["manifests"] = manifest_list
    # Also copy top-level keys of the latest manifest so single-figure readers of figure_manifest.json work directly
    for k, v in manifest.items():
        if k not in ("figures", "entries", "manifests", "schema_version"):
            agg_data[k] = v
    agg_path.write_text(json.dumps(agg_data, indent=2, ensure_ascii=False), encoding="utf-8")
    return sidecar


def finalize_figure(
    fig: matplotlib.figure.Figure,
    out_path: str | Path,
    formats: Sequence[str] = ("png", "pdf"),
    dpi: int = 300,
    close: bool = True,
    verify: bool = True,
    transparent: bool = False,
    storyboard_path: str | Path | None = None,
    strict: bool = False,
    figure_id: str | None = None,
    max_panels: int = 4,
    max_panels_per_row: int = 3,
    max_categories_per_panel: int = 8,
    max_series_per_panel: int = 4,
    max_label_chars_limit: int = 28,
    min_font_pt: float = 8.0,
    min_rendered_font_pt: float = 6.5,
    target_latex_width_in: float = 6.75,
    source_ids: Sequence[str] | None = None,
) -> list[Path]:
    """Export figure to high-DPI PNG and lossless TrueType vector PDF, writing <stem>.manifest.json."""
    if verify or strict:
        audit_res = audit_layout(fig, storyboard_path=storyboard_path)
        fig._q1_audit_result = audit_res  # type: ignore[attr-defined]
        if audit_res["collision_count"] > 0:
            print(
                f"[q1_style.audit_layout] WARNING: {audit_res['collision_count']} bounding-box collision(s) detected: "
                f"{json.dumps(audit_res['collisions'])}"
            )
        if audit_res.get("storyboard_warnings"):
            print(
                f"[q1_style.audit_layout] STORYBOARD WARNING: {json.dumps(audit_res['storyboard_warnings'])}"
            )

    base = Path(out_path)
    if base.suffix:
        base = base.with_suffix("")
    base.parent.mkdir(parents=True, exist_ok=True)

    saved: list[Path] = []
    fc = "none" if transparent else "white"
    pdf_out: Path | None = None
    png_out: Path | None = None
    for fmt in formats:
        ext = fmt.lstrip(".").lower()
        target = base.with_suffix(f".{ext}")
        fig.savefig(target, dpi=dpi, bbox_inches="tight", facecolor=fc, transparent=transparent)
        saved.append(target)
        if ext == "pdf":
            pdf_out = target
        elif ext == "png":
            png_out = target

    manifest = extract_figure_manifest(
        fig,
        pdf_path=pdf_out,
        png_path=png_out,
        figure_id=figure_id or base.name,
        max_panels=max_panels,
        max_panels_per_row=max_panels_per_row,
        max_categories_per_panel=max_categories_per_panel,
        max_series_per_panel=max_series_per_panel,
        max_label_chars_limit=max_label_chars_limit,
        min_font_pt=min_font_pt,
        min_rendered_font_pt=min_rendered_font_pt,
        target_latex_width_in=target_latex_width_in,
        storyboard_path=storyboard_path,
        source_ids=source_ids,
        dpi=dpi,
    )
    fig._q1_manifest = manifest  # type: ignore[attr-defined]
    _write_manifest_files(base, manifest)

    if close:
        plt.close(fig)

    if strict and not manifest["passed"]:
        reasons: list[str] = []
        if manifest["collisions_detected"] > 0:
            reasons.append(f"collisions_detected={manifest['collisions_detected']}: {manifest['collisions']}")
        if manifest["budget_violations"]:
            reasons.append(f"budget_violations={manifest['budget_violations']}")
        raise ValueError(f"[q1_style] Strict figure audit failed for '{base.name}': {'; '.join(reasons)}")

    return saved


def save_q1(
    fig: matplotlib.figure.Figure,
    out_path: str | Path,
    *,
    strict: bool = True,
    **kwargs: Any,
) -> list[Path]:
    """Save Q1 figure with live Matplotlib renderer manifest extraction and strict=True gate."""
    return finalize_figure(fig, out_path, strict=strict, **kwargs)


def audit_and_save(
    fig: matplotlib.figure.Figure,
    out_path: str | Path,
    *,
    strict: bool = True,
    **kwargs: Any,
) -> list[Path]:
    """Alias for save_q1() enforcing live renderer manifest extraction and strict collision/budget gates."""
    return finalize_figure(fig, out_path, strict=strict, **kwargs)


def audit_manifest_file(manifest_path: str | Path) -> dict[str, Any]:
    """Validate a <stem>.manifest.json or figure_manifest.json file against BRIEF.md Section 4.8 contracts."""
    p = Path(manifest_path)
    if not p.is_file():
        return {"passed": False, "errors": [f"Manifest file not found: {p}"]}
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return {"passed": False, "errors": [f"Invalid JSON in {p}: {exc}"]}

    required_keys = (
        "figure_id",
        "pdf_path",
        "png_path",
        "png_dimensions_px",
        "n_panels",
        "panels_per_row",
        "series_per_panel",
        "categories_per_panel",
        "max_label_chars",
        "min_font_size_pt",
        "estimated_min_rendered_font_pt",
        "collisions_detected",
        "budget_violations",
        "passed",
    )
    entries = data.get("entries") if isinstance(data.get("entries"), list) and data.get("entries") else [data]
    errors: list[str] = []
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"Entry {idx} is not an object")
            continue
        for k in required_keys:
            if k not in entry:
                errors.append(f"Entry {idx} ({entry.get('figure_id', '?')}) missing required key '{k}'")
        if int(entry.get("collisions_detected", 0)) > 0:
            errors.append(
                f"Entry {idx} ({entry.get('figure_id', '?')}) has collisions_detected={entry.get('collisions_detected')}"
            )
        if entry.get("budget_violations"):
            errors.append(
                f"Entry {idx} ({entry.get('figure_id', '?')}) has budget_violations={entry.get('budget_violations')}"
            )
        if not entry.get("passed", False):
            errors.append(f"Entry {idx} ({entry.get('figure_id', '?')}) has passed=False")
        dims = entry.get("png_dimensions_px") or {}
        if not isinstance(dims, dict) or int(dims.get("width", 0)) <= 0 or int(dims.get("height", 0)) <= 0:
            errors.append(f"Entry {idx} ({entry.get('figure_id', '?')}) has invalid png_dimensions_px={dims}")

    return {
        "manifest_path": str(p),
        "entries_checked": len(entries),
        "passed": len(errors) == 0,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# 4. CLI Entrypoint
# ---------------------------------------------------------------------------

def _run_demo(out_dir: Path, preset: str) -> list[Path]:
    apply_q1_style(preset=preset, font_size=10)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.6))
    set_perceptual_grouping(fig, group_axis="row", tight_gap=0.24, wide_gap=0.28)

    x = np.linspace(0, 100, 18)
    y1 = 92.0 + 4.5 * np.sin(x / 18.0)
    y2 = 84.0 + 6.0 * np.cos(x / 22.0)

    plot_paired_series(ax1, x, y1, hue="blue", label="Proposed FR-MBR", marker="o", primary=True)
    plot_paired_series(ax1, x, y2, hue="rose", label="Baseline MBR", marker="s", linestyle="--", primary=False)
    ax1.set_xlabel("Operating time (day)", fontweight="bold")
    ax1.set_ylabel("COD removal (%)", fontweight="bold")
    ax1.set_ylim(70, 102)
    ax1.grid(True, linestyle=":", alpha=0.45)
    ax1.legend(loc="lower right")
    add_panel_badge(ax1, "(a)")

    plot_paired_bars(
        ax2,
        categories=["TN-Per", "TP-Per", "COD-Per"],
        series=[[0.91, 0.89, 0.94], [0.83, 0.79, 0.88]],
        labels=["Random Forest", "DNN"],
        hues=("blue", "emerald"),
        ylabel="Test $R^2$ score",
        annotate=True,
    )
    ax2.set_ylim(0, 1.48)
    ax2.legend(loc="upper right", ncol=1, fontsize=9)
    add_panel_badge(ax2, "(b)")

    return save_q1(fig, out_dir / f"q1_demo_{preset}", strict=True)


def _run_audit_demo(out_dir: Path) -> dict[str, Any]:
    apply_q1_style(preset="sophie_tw4", font_size=10)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.6))
    set_perceptual_grouping(fig, group_axis="row", tight_gap=0.26, wide_gap=0.30)

    rng = np.random.default_rng(42)
    x = np.linspace(0, 10, 40)
    y = 2.1 * x + 4.0 + rng.normal(0, 1.8, size=len(x))

    plot_scatter_with_fit(ax1, x, y, hue="blue", emphasize="fit", label_samples="Noisy Lab Days", label_fit="Linear Trend")
    ax1.set_title("Emphasize Fit Hierarchy", fontweight="bold")
    ax1.set_xlabel("OLR (kg COD/m³·d)", fontweight="bold")
    ax1.set_ylabel("Effluent TN (mg/L)", fontweight="bold")
    ax1.legend(loc="lower right")
    add_panel_badge(ax1, "(a)")

    plot_scatter_with_fit(ax2, x, y, hue="teal", emphasize="samples", label_samples="Measured Samples", label_fit="Background Fit")
    ax2.set_title("Emphasize Samples Hierarchy", fontweight="bold")
    ax2.set_xlabel("OLR (kg COD/m³·d)", fontweight="bold")
    ax2.set_ylabel("Effluent TN (mg/L)", fontweight="bold")
    ax2.legend(loc="lower right")
    add_panel_badge(ax2, "(b)")

    audit_clean = audit_layout(fig)
    saved = save_q1(fig, out_dir / "q1_audit_demo", close=True, verify=True, strict=True)
    return {
        "saved": [str(p) for p in saved],
        "audit": audit_clean,
    }


def _run_self_test() -> dict[str, Any]:
    """Run deterministic self-tests for live renderer manifest extraction and strict budget/collision gating."""
    import tempfile

    assert isinstance(PALETTE, dict) and "blue_main" in PALETTE
    assert isinstance(DEFAULT_COLORS, list) and len(DEFAULT_COLORS) >= 5

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 1. Positive test: compliant 2-panel Q1 figure via save_q1(..., strict=True)
        apply_q1_style(preset="sophie_tw4", font_size=10)
        fig_ok, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.5, 3.4))
        set_perceptual_grouping(fig_ok, group_axis="row", tight_gap=0.26, wide_gap=0.28)
        x = np.linspace(0, 10, 15)
        plot_paired_series(ax1, x, np.sin(x), hue="blue", label="FR-MBR")
        ax1.plot(x, np.zeros_like(x), linestyle="--", color="#94A3B8", label="_nolegend_")
        ax1.set_xlabel("Time (h)")
        ax1.set_ylabel("TMP (kPa)")
        add_panel_badge(ax1, "(a)")

        plot_paired_bars(
            ax2,
            categories=["C1", "C2", "C3"],
            series=[[0.9, 0.85, 0.92], [0.8, 0.75, 0.81]],
            labels=["Proposed", "Baseline"],
            ylabel="Accuracy (%)",
            annotate=False,
        )
        add_panel_badge(ax2, "(b)")
        save_q1(fig_ok, tmp_dir / "fig_clean", strict=True)
        manifest_file = tmp_dir / "fig_clean.manifest.json"
        assert manifest_file.is_file(), "Expected sidecar fig_clean.manifest.json to exist"
        audit_rep = audit_manifest_file(manifest_file)
        assert audit_rep["passed"], f"Expected clean manifest to pass audit, got: {audit_rep}"
        manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
        assert manifest_data["n_panels"] == 2 and manifest_data["panels"] == 2
        assert manifest_data["series_per_panel"] == [1, 2]
        assert manifest_data["Collision_Audit_Passed"] is True
        assert manifest_data["Density_Budget_Passed"] is True
        assert isinstance(manifest_data["source_ids"], list) and len(manifest_data["source_ids"]) > 0
        assert manifest_data["png_dimensions_px"]["width"] > 1000, "Expected valid IHDR PNG width"

        # 1b. Helper axes test: twinx(), colorbar(), imshow(), nature_npg ticks, and set_axis_off() legend panel
        apply_q1_style(preset="nature_npg", font_size=10)
        fig_twin, (ax_t1, ax_hm, ax_leg) = plt.subplots(1, 3, figsize=(8.2, 3.2))
        fig_twin.subplots_adjust(wspace=0.58)
        ax_t1.plot([0, 1, 2], [10, 20, 30], label="TMP")
        ax_t1.set_xticks(np.linspace(0, 2, 9))
        ax_t1.set_xticklabels([f"$\\mathdefault{{{v:.2f}}}$" for v in np.linspace(0, 2, 9)])
        ax_t1.set_xlabel("Time (h)")
        ax_t1.set_ylabel("TMP (kPa)")
        ax_t2 = ax_t1.twinx()
        ax_t2.plot([0, 1, 2], [1.0, 2.0, 3.0], color="#E11D48", label="Flux")
        ax_t2.set_ylabel("Flux (LMH)")

        im = ax_hm.imshow(np.eye(4), cmap="viridis")
        ax_hm.set_xticks(range(4), labels=["F1", "F2", "F3", "F4"])
        ax_hm.set_yticks(range(4), labels=["F1", "F2", "F3", "F4"])
        fig_twin.colorbar(im, ax=ax_hm, label="Corr (r)")

        handles, labels = ax_t1.get_legend_handles_labels()
        ax_leg.set_axis_off()
        ax_leg.legend(handles, labels, loc="center")

        save_q1(fig_twin, tmp_dir / "fig_twin", strict=True)
        twin_manifest = json.loads((tmp_dir / "fig_twin.manifest.json").read_text(encoding="utf-8"))
        assert twin_manifest["n_panels"] == 2 and twin_manifest["series_per_panel"] == [2, 1] and twin_manifest["passed"] is True
        assert twin_manifest["categories_per_panel"] == [0, 4] and twin_manifest["min_font_size_pt"] >= 8.0

        # 2. Negative test: overcrowded figure (6 panels > 4, 6 series > 4, tiny 5pt font, >28 char tick label) must raise ValueError under strict=True
        apply_q1_style(preset="sophie_tw4", font_size=10)
        fig_bad, axes_bad = plt.subplots(2, 3, figsize=(8.0, 4.5))
        ax_bad = axes_bad[0, 0]
        for idx in range(6):
            ax_bad.plot([0, 1, 2], [idx, idx + 1, idx + 2], label=f"Series_{idx}")
        ax_bad.set_xticks([0, 1, 2])
        ax_bad.set_xticklabels(["Short", "Medium", "Extremely_Long_Category_Label_Exceeding_Twenty_Eight_Chars"])
        ax_bad.text(0.5, 0.5, "Tiny text", fontsize=5.0, transform=ax_bad.transAxes)
        strict_caught = False
        try:
            audit_and_save(fig_bad, tmp_dir / "fig_bad", strict=True)
        except ValueError:
            strict_caught = True
        assert strict_caught, "Expected audit_and_save(..., strict=True) to raise ValueError on budget violations"
        bad_mf = json.loads((tmp_dir / "fig_bad.manifest.json").read_text(encoding="utf-8"))
        assert bad_mf["Collision_Audit_Passed"] == (bad_mf["collisions_detected"] == 0)
        assert bad_mf["Density_Budget_Passed"] is False
        bad_manifest_audit = audit_manifest_file(tmp_dir / "fig_bad.manifest.json")
        assert not bad_manifest_audit["passed"], "Expected bad manifest to fail audit_manifest_file"

    return {
        "passed": True,
        "tests_run": [
            "palette_exports",
            "save_q1_clean_manifest",
            "ihdr_dimensions",
            "twinx_heatmap_nature_npg_and_legend_axes",
            "strict_budget_violation_gate",
            "audit_manifest_cli",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Q1 Scientific Figure Style & Helper CLI")
    parser.add_argument("--list-presets", action="store_true", help="List available Q1 style presets")
    parser.add_argument("--palette", type=str, help="Print JSON color palette (sophie_tw4, npg, elsevier, figures4papers)")
    parser.add_argument("--demo", type=str, help="Generate a demo figure in the specified directory")
    parser.add_argument("--audit-demo", type=str, help="Run layout audit demo with plot_scatter_with_fit")
    parser.add_argument("--audit-manifest", type=str, help="Validate a <stem>.manifest.json or figure_manifest.json file")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests for manifest extraction and strict gates")
    parser.add_argument("--preset", type=str, default="sophie_tw4", help="Preset to use with --demo")
    args = parser.parse_args()

    if args.self_test:
        res = _run_self_test()
        print(json.dumps(res, indent=2))
        return

    if args.audit_manifest:
        res = audit_manifest_file(args.audit_manifest)
        print(json.dumps(res, indent=2))
        if not res["passed"]:
            raise SystemExit(1)
        return

    if args.list_presets:
        print(json.dumps({
            "presets": {
                "sophie_tw4": "Sophie Wang Tailwind v4 OKLCH 400-fill / 600-stroke + vector PDF fonttype 42",
                "nature_npg": "SciencePlots Nature + NPG palette (inward ticks, compact sans-serif)",
                "elsevier_jece": "Classic Elsevier Q1 (Water Research / JECE) high-contrast outward ticks",
                "figures4papers": "Bold axes and print-safe grouped bars from figures4papers",
            }
        }, indent=2))
        return

    if args.palette:
        mapping = {
            "sophie_tw4": SOPHIE_TW4_PALETTE,
            "npg": NPG_PALETTE,
            "elsevier": ELSEVIER_PALETTE,
            "figures4papers": FIGURES4PAPERS_PALETTE,
        }
        key = args.palette.lower()
        if key not in mapping:
            raise SystemExit(f"Unknown palette '{key}'. Valid: {', '.join(mapping)}")
        print(json.dumps(mapping[key], indent=2))
        return

    if args.demo:
        saved = _run_demo(Path(args.demo), args.preset)
        print(json.dumps({"saved": [str(p) for p in saved]}, indent=2))
        return

    if args.audit_demo:
        res = _run_audit_demo(Path(args.audit_demo))
        print(json.dumps(res, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()

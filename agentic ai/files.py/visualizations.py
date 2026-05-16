"""
=============================================================================
MULTI-AGENT INSURANCE ADVISORY SYSTEM
File: visualizations.py
Description: Generate matplotlib charts comparing structured vs free-text
             communication across all metrics.
=============================================================================
"""

import os
import matplotlib
matplotlib.use("Agg")  # headless rendering (no display needed)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# =============================================================================
# CHART CONFIGURATION
# =============================================================================

COLORS = {
    "structured": "#2563EB",   # blue
    "free_text":  "#DC2626",   # red
    "bg":         "#F8FAFC",
    "grid":       "#E2E8F0",
    "text":       "#1E293B",
    "accent":     "#0EA5E9"
}

plt.rcParams.update({
    "font.family":  "DejaVu Sans",
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "figure.facecolor": COLORS["bg"],
    "axes.facecolor": "white",
    "axes.edgecolor": COLORS["grid"],
    "axes.grid": True,
    "grid.color": COLORS["grid"],
    "grid.linewidth": 0.8,
    "xtick.color": COLORS["text"],
    "ytick.color": COLORS["text"],
})


def _bar_pair(ax, labels, s_vals, f_vals, title, ylabel,
              invert=False, fmt=".1f"):
    """Helper to draw a grouped bar chart (structured vs free-text)."""
    x = np.arange(len(labels))
    w = 0.35
    bars_s = ax.bar(x - w/2, s_vals, w, label="Structured (JSON)",
                    color=COLORS["structured"], alpha=0.85, zorder=3)
    bars_f = ax.bar(x + w/2, f_vals, w, label="Free-Text",
                    color=COLORS["free_text"],  alpha=0.85, zorder=3)

    # Value labels on bars
    for bar in bars_s:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.5,
                f"{h:{fmt}}", ha='center', va='bottom', fontsize=9,
                color=COLORS["structured"], fontweight='bold')
    for bar in bars_f:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.5,
                f"{h:{fmt}}", ha='center', va='bottom', fontsize=9,
                color=COLORS["free_text"], fontweight='bold')

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9, rotation=15, ha='right')
    ax.set_title(title, fontweight='bold', color=COLORS["text"], pad=10)
    ax.set_ylabel(ylabel, color=COLORS["text"])
    ax.legend(fontsize=9)
    ax.set_axisbelow(True)


# =============================================================================
# CHART 1 — Accuracy Comparison
# =============================================================================

def plot_accuracy(sm: dict, fm: dict, out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.suptitle("Decision Accuracy by Dimension", fontsize=15, fontweight='bold',
                 color=COLORS["text"], y=1.02)

    labels = ["Overall", "Policy Type", "Eligibility", "Risk Tier", "Compliance"]
    s_vals = [
        sm["accuracy"]["overall_pct"],
        sm["accuracy"]["policy_pct"],
        sm["accuracy"]["eligibility_pct"],
        sm["accuracy"]["risk_tier_pct"],
        sm["accuracy"]["compliance_pct"],
    ]
    f_vals = [
        fm["accuracy"]["overall_pct"],
        fm["accuracy"]["policy_pct"],
        fm["accuracy"]["eligibility_pct"],
        fm["accuracy"]["risk_tier_pct"],
        fm["accuracy"]["compliance_pct"],
    ]
    _bar_pair(ax, labels, s_vals, f_vals, "Accuracy (%) — JSON vs Free-Text", "Accuracy (%)")
    ax.set_ylim(0, 115)

    plt.tight_layout()
    path = os.path.join(out_dir, "chart_accuracy.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    return path


# =============================================================================
# CHART 2 — Error Rates
# =============================================================================

def plot_errors(sm: dict, fm: dict, out_dir: str) -> str:
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    fig.suptitle("Communication Error Analysis", fontsize=15, fontweight='bold',
                 color=COLORS["text"])

    # Left: parse error rate per message
    ax = axes[0]
    categories = ["Parse\nErrors", "Ambiguous\nMessages", "Total Pipeline\nErrors"]
    s_vals = [
        sm["communication"]["parse_errors"],
        sm["communication"]["ambiguity_count"],
        sm["errors"]["total_errors"]
    ]
    f_vals = [
        fm["communication"]["parse_errors"],
        fm["communication"]["ambiguity_count"],
        fm["errors"]["total_errors"]
    ]
    _bar_pair(ax, categories, s_vals, f_vals, "Error Counts (5 cases)", "Count", fmt=".0f")

    # Right: parse error rate %
    ax2 = axes[1]
    s_rate = sm["communication"]["parse_error_rate_pct"]
    f_rate = fm["communication"]["parse_error_rate_pct"]
    bars = ax2.bar(["Structured (JSON)", "Free-Text"],
                   [s_rate, f_rate],
                   color=[COLORS["structured"], COLORS["free_text"]],
                   alpha=0.85, width=0.4, zorder=3)
    for bar in bars:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2, h + 0.3,
                 f"{h:.1f}%", ha='center', va='bottom', fontsize=11, fontweight='bold')
    ax2.set_title("Parse Error Rate (%)", fontweight='bold', color=COLORS["text"])
    ax2.set_ylabel("Error Rate (%)")
    ax2.set_ylim(0, max(s_rate, f_rate) * 1.4 + 5)
    ax2.set_axisbelow(True)

    plt.tight_layout()
    path = os.path.join(out_dir, "chart_errors.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    return path


# =============================================================================
# CHART 3 — Per-Case Success Heatmap
# =============================================================================

def plot_per_case_heatmap(sm: dict, fm: dict, out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(10, 4))

    cases = [d["case_id"] for d in sm["per_case"]]
    dimensions = ["Overall", "Policy", "Eligibility", "Risk Tier", "Compliance"]

    # Build 2 matrices: [dim x case] for each mode
    def build_matrix(per_case_data):
        keys = ["overall", "policy", "eligibility", "risk_tier", "compliance"]
        mat = []
        for key in keys:
            mat.append([1 if d["accuracy"][key] else 0 for d in per_case_data])
        return np.array(mat, dtype=float)

    s_mat = build_matrix(sm["per_case"])
    f_mat = build_matrix(fm["per_case"])

    # Stack: structured on top, free-text below, separated by blank row
    blank = np.full((1, len(cases)), np.nan)
    combined = np.vstack([s_mat, blank, f_mat])

    im = ax.imshow(combined, cmap="RdYlGn", vmin=0, vmax=1, aspect='auto')

    ax.set_xticks(np.arange(len(cases)))
    ax.set_xticklabels(cases, fontsize=9)

    ylabels = (
        [f"S:{d}" for d in dimensions] +
        ["─────"] +
        [f"F:{d}" for d in dimensions]
    )
    ax.set_yticks(np.arange(len(ylabels)))
    ax.set_yticklabels(ylabels, fontsize=8)
    ax.set_title("Per-Case Accuracy Heatmap  (S=Structured · F=Free-Text · 🟢=Correct · 🔴=Wrong)",
                 fontweight='bold', color=COLORS["text"], fontsize=11)

    # Annotate cells
    for row in range(combined.shape[0]):
        for col in range(combined.shape[1]):
            val = combined[row, col]
            if not np.isnan(val):
                ax.text(col, row, "✓" if val == 1 else "✗",
                        ha='center', va='center', fontsize=11,
                        color="white" if val == 1 else "black", fontweight='bold')

    plt.tight_layout()
    path = os.path.join(out_dir, "chart_heatmap.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    return path


# =============================================================================
# CHART 4 — Summary Radar / Spider
# =============================================================================

def plot_radar(sm: dict, fm: dict, out_dir: str) -> str:
    """Radar chart comparing structured vs free-text across 5 key dimensions."""
    labels = ["Task\nSuccess", "Overall\nAccuracy", "Low\nParse Errors",
              "Low\nAmbiguity", "Low\nPipeline Errors"]

    n = len(labels)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles += angles[:1]  # close the polygon

    max_success = 100
    max_errors  = 10  # normalise errors out of 10

    def make_values(m):
        vals = [
            m["task_success_rate"],
            m["accuracy"]["overall_pct"],
            max(0, 100 - m["communication"]["parse_error_rate_pct"] * 10),
            max(0, 100 - m["communication"]["ambiguity_count"] * 20),
            max(0, 100 - m["errors"]["total_errors"] * 10),
        ]
        vals += vals[:1]
        return vals

    s_vals = make_values(sm)
    f_vals = make_values(fm)

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(polar=True))
    ax.set_facecolor("white")

    ax.plot(angles, s_vals, 'o-', linewidth=2, color=COLORS["structured"], label="Structured (JSON)")
    ax.fill(angles, s_vals, alpha=0.2, color=COLORS["structured"])

    ax.plot(angles, f_vals, 's-', linewidth=2, color=COLORS["free_text"], label="Free-Text")
    ax.fill(angles, f_vals, alpha=0.2, color=COLORS["free_text"])

    ax.set_thetagrids(np.degrees(angles[:-1]), labels, fontsize=10)
    ax.set_ylim(0, 110)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=7, color="gray")
    ax.set_title("Overall Performance Radar\n(higher = better)", fontsize=13,
                 fontweight='bold', color=COLORS["text"], pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.15), fontsize=10)

    plt.tight_layout()
    path = os.path.join(out_dir, "chart_radar.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    return path


# =============================================================================
# GENERATE ALL CHARTS
# =============================================================================

def generate_all_charts(sm: dict, fm: dict, out_dir: str = ".") -> list[str]:
    """Generate all 4 charts and return their file paths."""
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    paths.append(plot_accuracy(sm, fm, out_dir))
    paths.append(plot_errors(sm, fm, out_dir))
    paths.append(plot_per_case_heatmap(sm, fm, out_dir))
    paths.append(plot_radar(sm, fm, out_dir))
    print(f"\n✅ Generated {len(paths)} charts in '{out_dir}/'")
    return paths

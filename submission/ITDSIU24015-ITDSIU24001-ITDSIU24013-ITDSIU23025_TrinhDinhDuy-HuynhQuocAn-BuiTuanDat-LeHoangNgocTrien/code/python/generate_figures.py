"""Generate 6 publication-grade 300-DPI English figures for the DM project (Phase A).

Cohesive Navy / Teal / Coral academic styling. Reads the verified JSON artifacts and
the raw/clean CSVs; writes reports/figs/fig1..fig6.png (dpi=300, tight bounding boxes).

Run: python code/generate_figures.py [--work <root>] [path overrides]
Requires: run_phase3_matrix.py (matrix.json) and run_phase4_experiments.py (holdout_summary.json).
"""
import argparse
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
import seaborn as sns

import dm_common as dc

NAVY = "#1B2A4A"
TEAL = "#2A9D8F"
CORAL = "#E76F51"
GRID = "#D8DCE3"
INK = "#1F2937"
MUTED = "#6B7280"
STABLE_C = TEAL
UNSTABLE_C = CORAL

FEATURES = dc.FEATURES
SYM = {**{f"tau{i}": rf"$\tau_{i}$" for i in range(1, 5)},
       **{f"p{i}": rf"$p_{i}$" for i in range(1, 5)},
       **{f"g{i}": rf"$\gamma_{i}$" for i in range(1, 5)}}
UNIT = {**{f"tau{i}": "[s]" for i in range(1, 5)},
        **{f"p{i}": r"[s$^{-2}$]" for i in range(1, 5)},
        **{f"g{i}": r"[s$^{-1}$]" for i in range(1, 5)}}
ROLE = {**{f"tau{i}": "reaction time" for i in range(1, 5)},
        **{f"p{i}": "nominal power" for i in range(1, 5)},
        **{f"g{i}": "price elasticity" for i in range(1, 5)}}


def set_style():
    sns.set_theme(style="whitegrid", context="paper")
    plt.rcParams.update({
        "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 10,
        "axes.edgecolor": GRID, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False, "figure.autolayout": False,
    })


def save(fig, fig_dir, name):
    path = pathlib.Path(fig_dir) / name
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"wrote {path}  ({path.stat().st_size / 1024:.1f} KB)")


def fig1(raw, fig_dir):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    counts = raw["stabf"].value_counts()
    order = ["stable", "unstable"]
    vals = [int(counts[c]) for c in order]
    colors = [STABLE_C, UNSTABLE_C]
    bars = ax1.bar(order, vals, color=colors, width=0.6, edgecolor="white")
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 90, f"{v:,}\n({v / len(raw):.1%})",
                 ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax1.set_title("Target class balance (stabf)")
    ax1.set_ylabel("Number of episodes")
    ax1.set_ylim(0, max(vals) * 1.18)
    ax1.set_xlabel("")

    for cls, c in zip(order, colors):
        ax2.hist(raw.loc[raw["stabf"] == cls, "stab"], bins=60, density=True,
                 color=c, alpha=0.6, label=cls, edgecolor="white", linewidth=0.3)
    ax2.axvline(0.0, color=NAVY, linestyle="--", linewidth=1.6)
    ax2.text(0.0, ax2.get_ylim()[1] * 0.96, "  stab = 0", color=NAVY, fontsize=9, va="top")
    ax2.set_title("Deterministic leakage: sign(stab) = stabf")
    ax2.set_xlabel(r"stab (stability eigenvalue real part, s$^{-1}$)")
    ax2.set_ylabel("Density")
    ax2.legend(title="stabf")
    agree = int(((raw["stab"] > 0) == (raw["stabf"] == "unstable")).sum())
    ax2.text(0.02, 0.02, f"{agree:,}/{len(raw):,} rows: stab > 0 $\\Leftrightarrow$ unstable",
             transform=ax2.transAxes, fontsize=8.5, color=MUTED)
    fig.suptitle("Figure 1. Class balance and target leakage (UCI 471, N = 10,000)",
                 fontweight="bold", fontsize=13, y=1.02)
    save(fig, fig_dir, "fig1_class_balance_and_leakage.png")


def fig2(clean, fig_dir):
    fig, axes = plt.subplots(3, 4, figsize=(13, 8.5))
    for ax, feat in zip(axes.ravel(), FEATURES):
        for cls, c in zip(["stable", "unstable"], [STABLE_C, UNSTABLE_C]):
            data = clean.loc[clean["stabf"] == cls, feat]
            ax.hist(data, bins=35, density=True, color=c, alpha=0.40, edgecolor="white", linewidth=0.3)
            sns.kdeplot(data, ax=ax, color=c, linewidth=1.6, warn_singular=False)
        ax.set_title(f"{SYM[feat]} {UNIT[feat]}", fontsize=10.5)
        ax.set_xlabel(ROLE[feat], fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8)
        ax.set_ylabel("")
    handles = [Line2D([0], [0], color=STABLE_C, lw=3, label="stable"),
               Line2D([0], [0], color=UNSTABLE_C, lw=3, label="unstable")]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.995, 0.995), fontsize=9)
    fig.suptitle("Figure 2. Predictor distributions by class "
                 r"($\tau$: reaction time [s]; $p$: nominal power [s$^{-2}$]; $\gamma$: price elasticity [s$^{-1}$])",
                 fontweight="bold", fontsize=12.5, y=1.005)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    save(fig, fig_dir, "fig2_predictor_distributions.png")


def fig3(clean, fig_dir):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.4), gridspec_kw={"width_ratios": [1.35, 1]})
    corr = clean[FEATURES].corr()
    mask = np.zeros_like(corr, dtype=bool)
    sns.heatmap(corr, ax=ax1, cmap="RdBu_r", vmin=-1, vmax=1, center=0,
                annot=True, fmt=".2f", annot_kws={"size": 6.3},
                square=True, linewidths=0.5, linecolor="white",
                cbar_kws={"shrink": 0.8, "label": "Pearson r"})
    ax1.set_title("Pearson correlation (12 predictors)")
    ax1.set_xticklabels([SYM[f] for f in FEATURES], rotation=45, ha="right", fontsize=9)
    ax1.set_yticklabels([SYM[f] for f in FEATURES], rotation=0, fontsize=9)
    ax1.text(0.0, -0.16, r"$p_1 = -(p_2+p_3+p_4)$: structural $r \approx -0.58$; near-zero elsewhere",
             transform=ax1.transAxes, fontsize=8.5, color=MUTED)

    residual = clean[["p1", "p2", "p3", "p4"]].sum(axis=1).abs()
    ax2.hist(residual * 1e15, bins=40, color=NAVY, alpha=0.85, edgecolor="white")
    ax2.set_title("Exact algebraic collinearity")
    ax2.set_xlabel(r"$|p_1+p_2+p_3+p_4|$  ($\times 10^{-15}$)")
    ax2.set_ylabel("Number of episodes")
    ax2.axvline(residual.max() * 1e15, color=CORAL, linestyle="--", linewidth=1.5)
    ax2.text(0.97, 0.95, f"max = {residual.max():.2e}\n(< 1e-14 for all 10,000 rows)",
             transform=ax2.transAxes, ha="right", va="top", fontsize=9,
             bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor=GRID))
    fig.suptitle("Figure 3. Correlation structure and exact power conservation",
                 fontweight="bold", fontsize=13, y=1.02)
    save(fig, fig_dir, "fig3_correlation_collinearity.png")


def fig4(matrix, fig_dir):
    rows = matrix["rows"]
    clfs = ["j48", "j48_M10", "nb", "ibk_K5", "smo", "rf"]
    labels = ["J48", "J48 -M 10", "NaiveBayes", "IBk K=5", "SMO", "RandomForest"]
    variants = ["full", "no_p1", "no_p"]
    vcolors = {"full": NAVY, "no_p1": TEAL, "no_p": CORAL}
    vlabels = {"full": "full (12)", "no_p1": "no_p1 (11)", "no_p": "no_p (8)"}
    acc = {(r["clf"], r["variant"]): r["accuracyPct"] for r in rows}
    zeror = matrix.get("zeror_baseline_accuracyPct", 63.80)

    fig, ax = plt.subplots(figsize=(11, 5.2))
    x = np.arange(len(clfs))
    width = 0.26
    peak = max(rows, key=lambda r: r["accuracyPct"])
    for i, v in enumerate(variants):
        vals = [acc[(c, v)] for c in clfs]
        bars = ax.bar(x + (i - 1) * width, vals, width, label=vlabels[v],
                      color=vcolors[v], edgecolor="white", linewidth=0.6)
        for b, val in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, val + 0.4, f"{val:.1f}",
                    ha="center", va="bottom", fontsize=7.3, rotation=0, color=INK)
    ax.axhline(zeror, color=MUTED, linestyle="--", linewidth=1.5)
    px = clfs.index(peak["clf"]) + (variants.index(peak["variant"]) - 1) * width
    ax.annotate(f"peak: {peak['accuracyPct']:.2f}%", xy=(px, peak["accuracyPct"]),
                xytext=(px - 0.9, peak["accuracyPct"] + 4.5), fontsize=9.5, fontweight="bold",
                color=CORAL, arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.3))
    ax.set_xticks(x, labels)
    ax.set_ylabel("10-fold CV accuracy (%)")
    ax.set_ylim(55, 100)
    ax.set_title("Figure 4. Classifier x feature-set accuracy matrix (10-fold CV, seed 1)")
    handles = [Patch(facecolor=vcolors[v], edgecolor="white", label=vlabels[v]) for v in variants]
    handles.append(Line2D([0], [0], color=MUTED, linestyle="--", linewidth=1.5,
                          label=f"ZeroR baseline = {zeror:.2f}%"))
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4, fontsize=9)
    save(fig, fig_dir, "fig4_model_accuracy_matrix.png")


def fig5(holdout, fig_dir):
    models = {m["name"]: m for m in holdout["models"]}
    dt = models["DECISIONTREE"]
    rf = models["RANDOMFOREST"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    classes = ["stable", "unstable"]
    red = holdout["errorReduction"]["reductionPct"]
    for ax, m, title in [(axes[0], dt, "Step 2: DECISIONTREE (J48)"),
                         (axes[1], rf, "Step 3: RANDOMFOREST")]:
        cm = np.array(m["confusionMatrix"])
        sns.heatmap(cm, ax=ax, annot=True, fmt="d", cmap="Blues", cbar=False,
                    annot_kws={"size": 15, "fontweight": "bold"},
                    xticklabels=classes, yticklabels=classes, linewidths=1.5, linecolor="white",
                    vmin=0, vmax=max(cm.max(), 1200))
        ax.set_title(f"{title}\n{m['accuracyPct']:.2f}% accuracy, {m['errors']} errors", fontsize=11)
        ax.set_xlabel("Predicted label")
        ax.set_ylabel("Actual label")
    fig.suptitle(f"Figure 5. Holdout confusion matrices (N = 2,000) - "
                 f"{red:.1f}% error reduction ({dt['errors']} $\\rightarrow$ {rf['errors']})",
                 fontweight="bold", fontsize=12.5, y=1.04)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save(fig, fig_dir, "fig5_confusion_matrices.png")


def fig6(matrix, fig_dir):
    rows = [r for r in matrix["rows"] if r["variant"] == "no_p"]
    label_map = {"j48": "J48", "j48_M10": "J48 -M 10", "nb": "NaiveBayes",
                 "ibk_K5": "IBk K=5", "smo": "SMO", "rf": "RandomForest"}
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    cmap = {"j48": TEAL, "j48_M10": "#5FB3A8", "nb": NAVY, "ibk_K5": "#8C6BB1",
            "smo": MUTED, "rf": CORAL}
    for r in rows:
        ax.scatter(r["cvMs"], r["accuracyPct"], s=130, color=cmap[r["clf"]],
                   edgecolor="white", linewidth=1.2, zorder=3)
        dy = 0.7 if r["clf"] != "smo" else -1.4
        ax.annotate(label_map[r["clf"]], (r["cvMs"], r["accuracyPct"]),
                    textcoords="offset points", xytext=(8, dy), fontsize=9.5, color=INK)
    ax.set_xscale("log")
    ax.set_xlabel("10-fold CV runtime (ms, log scale)")
    ax.set_ylabel("10-fold CV accuracy (%)")
    ax.set_title("Figure 6. Accuracy vs runtime trade-off (no_p feature set)")
    accs = [r["accuracyPct"] for r in rows]
    ax.set_ylim(min(accs) - 3, max(accs) + 3)
    ax.grid(True, which="both", alpha=0.5)
    best = max(rows, key=lambda r: r["accuracyPct"])
    fastest = min(rows, key=lambda r: r["cvMs"])
    ax.annotate("accuracy leader", (best["cvMs"], best["accuracyPct"]),
                textcoords="offset points", xytext=(-30, 12), fontsize=8.5, color=CORAL, fontweight="bold")
    ax.annotate("fastest", (fastest["cvMs"], fastest["accuracyPct"]),
                textcoords="offset points", xytext=(6, -14), fontsize=8.5, color=NAVY, fontweight="bold")
    save(fig, fig_dir, "fig6_accuracy_vs_runtime.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    dc.add_path_args(ap)
    args = ap.parse_args()
    paths = dc.resolve_paths(args)
    fig_dir = paths["figs_dir"]
    dc.ensure_dirs(fig_dir)
    set_style()

    raw = pd.read_csv(paths["raw"])
    clean = pd.read_csv(paths["clean_dir"] / "grid_stability_clean.csv")
    matrix = json.loads((paths["reports_dir"] / "phase3_runs" / "matrix.json").read_text(encoding="utf-8"))
    holdout = json.loads((paths["reports_dir"] / "phase4_runs" / "holdout_summary.json").read_text(encoding="utf-8"))

    fig1(raw, fig_dir)
    fig2(clean, fig_dir)
    fig3(clean, fig_dir)
    fig4(matrix, fig_dir)
    fig5(holdout, fig_dir)
    fig6(matrix, fig_dir)
    print("All 6 figures generated in", fig_dir)


if __name__ == "__main__":
    main()

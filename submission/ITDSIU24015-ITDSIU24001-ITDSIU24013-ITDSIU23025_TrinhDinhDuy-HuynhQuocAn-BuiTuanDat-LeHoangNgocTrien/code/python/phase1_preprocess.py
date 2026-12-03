"""Phase 1 - Pre-processing + EDA for the IT160IU Data Mining project (Fall 2026).

Input : raw CSV (UCI Electrical Grid Stability Simulated Data, Dataset 471).
Output: <clean-dir>/grid_stability_clean.csv
        <clean-dir>/grid_stability_clean.arff  (12 numeric features + nominal class stabf)
        <reports-dir>/eda_stats.json
        <figs-dir>/*.png  (basic EDA figures; the 6 publication figures are generate_figures.py)

Cleaning decisions (see reports/PHASE1_REPORT.md):
  - Drop `stab`: its sign IS the label `stabf` -> keeping it leaks the target (10000/10000).
  - Keep all 10000 rows: no missing, no duplicates; extreme values are valid simulation
    operating points (uniform by design), not measurement errors.
  - Keep all 12 features including p1 even though p1 is linearly dependent on p2..p4
    (multicollinearity warning for linear / NaiveBayes models; trees are unaffected).

Run: python code/phase1_preprocess.py [--raw <csv>] [--work <root>] [path overrides]
Auto-detects DM_Project_Work/ (data/clean/) vs submission/.../code/ (datasets/).
"""
import argparse
import hashlib
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import dm_common as dc

FEATURES = dc.FEATURES
TARGET = dc.TARGET
LEAK_COL = "stab"
CLASSES = dc.CLASSES


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def iqr_outliers(s: pd.Series) -> int:
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    return int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", help="work root override (legacy alias for --work)")
    dc.add_path_args(ap)
    args = ap.parse_args()
    if args.out and not args.work:
        args.work = args.out

    paths = dc.resolve_paths(args)
    raw = paths["raw"]
    clean_dir = paths["clean_dir"]
    rep_dir = paths["reports_dir"]
    fig_dir = paths["figs_dir"]
    dc.ensure_dirs(clean_dir, rep_dir, fig_dir)

    df = pd.read_csv(raw)
    expected = FEATURES + [LEAK_COL, TARGET]
    if list(df.columns) != expected:
        raise SystemExit(f"unexpected schema: {list(df.columns)} != {expected}")

    stats = {
        "source_file": str(raw),
        "source_sha256": sha256(raw),
        "raw_rows": int(len(df)),
        "raw_cols": list(df.columns),
        "missing_per_col": {c: int(df[c].isna().sum()) for c in df.columns},
        "duplicate_rows": int(df.duplicated().sum()),
        "class_counts": {k: int(v) for k, v in df[TARGET].value_counts().items()},
        "describe": json.loads(df[FEATURES + [LEAK_COL]].describe().round(6).to_json()),
        "iqr_outlier_counts": {c: iqr_outliers(df[c]) for c in FEATURES},
        "power_balance_max_abs": float((df[FEATURES[4:8]].sum(axis=1)).abs().max()),
        "leak_check": pd.crosstab(df[LEAK_COL] > 0, df[TARGET]).to_dict(),
    }

    y = (df[TARGET] == "unstable").astype(int)
    corr_target = {c: float(np.corrcoef(df[c], y)[0, 1]) for c in FEATURES}
    stats["point_biserial_with_target"] = corr_target
    top4 = sorted(corr_target, key=lambda c: abs(corr_target[c]), reverse=True)[:4]
    stats["top4_features"] = top4
    stats["group_means_top4"] = json.loads(df.groupby(TARGET)[top4].mean().round(6).to_json())
    corr_mat = df[FEATURES + [LEAK_COL]].corr()
    stats["max_abs_corr_between_features"] = float(
        corr_mat.where(~np.eye(len(corr_mat), dtype=bool)).abs().max().max())

    clean = df[FEATURES + [TARGET]].copy()
    if clean.isna().any().any():
        raise SystemExit("missing values remain after cleaning - stopping")
    if clean.duplicated().any():
        raise SystemExit("duplicate rows remain after cleaning - stopping")
    if set(clean[TARGET].unique()) != set(CLASSES):
        raise SystemExit("labels are not {stable,unstable} - stopping")

    csv_path = clean_dir / "grid_stability_clean.csv"
    arff_path = clean_dir / "grid_stability_clean.arff"
    clean.to_csv(csv_path, index=False)
    dc.write_arff(clean, FEATURES, arff_path, "grid_stability_clean")

    stats["clean_rows"] = int(len(clean))
    stats["clean_cols"] = list(clean.columns)
    stats["dropped_cols"] = [LEAK_COL]
    stats["clean_csv_sha256"] = sha256(csv_path)
    stats["clean_arff_sha256"] = sha256(arff_path)
    stats["majority_baseline_accuracy"] = round(max(stats["class_counts"].values()) / stats["clean_rows"], 6)

    _eda_figures(clean, corr_mat, stats, fig_dir)

    (rep_dir / "eda_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "raw_rows": stats["raw_rows"], "clean_rows": stats["clean_rows"],
        "class_counts": stats["class_counts"], "dropped_cols": stats["dropped_cols"],
        "power_balance_max_abs": stats["power_balance_max_abs"],
        "max_abs_corr_between_features": stats["max_abs_corr_between_features"],
        "top4_features": top4, "majority_baseline_accuracy": stats["majority_baseline_accuracy"],
        "outputs": [str(csv_path), str(arff_path), str(rep_dir / "eda_stats.json")],
    }, indent=2))


def _eda_figures(clean, corr_mat, stats, fig_dir):
    fig, ax = plt.subplots(figsize=(5, 3.4))
    counts = [stats["class_counts"][c] for c in CLASSES]
    ax.bar(CLASSES, counts, color=["#15803D", "#B45309"])
    for i, v in enumerate(counts):
        ax.text(i, v + 80, f"{v} ({v / stats['clean_rows']:.1%})", ha="center")
    ax.set_title("Class balance (stabf)")
    ax.set_ylabel("rows")
    fig.tight_layout()
    fig.savefig(fig_dir / "class_balance.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(3, 4, figsize=(13, 8))
    for ax, c in zip(axes.ravel(), FEATURES):
        for cls, color in zip(CLASSES, ["#15803D", "#B45309"]):
            ax.hist(clean.loc[clean[TARGET] == cls, c], bins=30, alpha=0.55, label=cls, color=color, density=True)
        ax.set_title(c, fontsize=10)
        ax.tick_params(labelsize=7)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Predictor distributions by class (density)")
    fig.tight_layout()
    fig.savefig(fig_dir / "distributions_by_class.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    im = ax.imshow(corr_mat.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr_mat)), corr_mat.columns, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(corr_mat)), corr_mat.columns, fontsize=8)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Pearson correlation (12 features + stab)")
    fig.tight_layout()
    fig.savefig(fig_dir / "correlation_heatmap.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()

"""Phase 3 benchmark matrix: 6 classifiers x 3 feature sets, 10-fold CV (seed 1).

All runs use the CANONICAL train ARFF (8000 rows) with --drop-cols for feature selection,
so every cell shares one source of truth. Each cell collects:
  - 10-fold CV: accuracy, kappa, ROC AUC, weighted F1/precision/recall, confusion matrix, cvMs
  - single full-train fit (fitMs) and holdout predict on the canonical test (predictMs, accuracy)

Outputs: reports/phase3_runs/<variant>__<tag>.json (per cell), matrix.json (summary + chosen),
         matrix_full.json (full per-cell metrics), zeror_baseline.json.

Model selection rule (registered BEFORE seeing results):
  1) highest CV accuracy  2) tie -> higher kappa  3) tie -> lower cvMs
  4) tie -> fewer features, then simpler classifier (j48 < j48_M10 < nb < ibk < smo < rf)

Run: python code/run_phase3_matrix.py [--work <root>] [--weka-jar ...] [--classes-dir ...]
"""
import argparse
import json
import pathlib

import dm_common as dc

CLFS = [
    ("j48", "", "j48"),
    ("j48", "-M 10", "j48_M10"),
    ("nb", "", "nb"),
    ("ibk", "-K 5", "ibk_K5"),
    ("smo", "", "smo"),
    ("rf", "-I 100 -S 1", "rf"),
]
VARIANTS = {"full": "", "no_p1": "p1", "no_p": "p1,p2,p3,p4"}
N_FEATURES = {"full": 12, "no_p1": 11, "no_p": 8}
SIMPLE_ORDER = {"j48": 0, "j48_M10": 1, "nb": 2, "ibk_K5": 3, "smo": 4, "rf": 5}


def drop_args(drop):
    return ["--drop-cols", drop] if drop else []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    dc.add_path_args(ap)
    args = ap.parse_args()
    paths = dc.resolve_paths(args)
    runs = paths["reports_dir"] / "phase3_runs"
    model_dir = paths["root"] / "models" / "matrix"
    dc.ensure_dirs(runs, model_dir)

    train_arff = paths["clean_dir"] / dc.CANONICAL_TRAIN
    test_arff = paths["clean_dir"] / dc.CANONICAL_TEST

    # ZeroR baseline (majority class) on the canonical train, 10-fold CV.
    zr = dc.run_java(paths, "eval", "--algo", "zeror", "--train", str(train_arff),
                     "--folds", "10", "--seed", "1",
                     json_out=runs / "zeror_baseline.json", quiet=True)
    print(f"ZeroR baseline CV accuracy = {zr['accuracyPct']:.4f}%  (expected 63.80%)")

    cells = []
    for variant, drop in VARIANTS.items():
        for clf, opts, tag in CLFS:
            cell_json = runs / f"{variant}__{tag}.json"
            model_path = model_dir / f"{variant}__{tag}"
            base = ["--algo", clf, "--train", str(train_arff)] + drop_args(drop)
            if opts:
                base += ["--opts", opts]

            ev = dc.run_java(paths, "eval", *base, "--folds", "10", "--seed", "1",
                             json_out=cell_json, quiet=True)
            dc.run_java(paths, "train", *base, "--model", str(model_path), quiet=True)
            pr = dc.run_java(paths, "predict", "--model", str(model_path),
                             "--test", str(test_arff),
                             json_out=runs / f"{variant}__{tag}__predict.json", quiet=True)

            cell = {
                "variant": variant, "clf": tag, "algo": clf, "options": opts,
                "n_features": N_FEATURES[variant], "drop_cols": drop,
                "accuracyPct": ev["accuracyPct"], "kappa": ev["kappa"],
                "rocAuc": ev["weightedRocAuc"], "weightedF1": ev["weightedF1"],
                "weightedPrecision": ev["weightedPrecision"], "weightedRecall": ev["weightedRecall"],
                "mae": ev["mae"], "rmse": ev["rmse"],
                "recall_stable": ev["perClass"]["stable"]["recall"],
                "recall_unstable": ev["perClass"]["unstable"]["recall"],
                "confusionMatrix": ev["confusionMatrix"], "perClass": ev["perClass"],
                "cvMs": ev["cvMs"], "fitMs": ev["singleFitMs"], "scoreMs": ev["singleScoreMs"],
                "holdoutAccuracyPct": pr["accuracyPct"], "holdoutKappa": pr["kappa"],
                "predictMs": pr["predictMs"], "loadMs": pr["loadMs"],
                "holdoutConfusionMatrix": pr["confusionMatrix"],
                "json": cell_json.name, "model": str(model_path.relative_to(paths["root"])),
            }
            cells.append(cell)
            print(f"{variant:6s} {tag:8s} CV={ev['accuracyPct']:8.4f}%  kappa={ev['kappa']:.4f} "
                  f"ROC={ev['weightedRocAuc']:.4f}  holdout={pr['accuracyPct']:7.4f}%  "
                  f"cvMs={ev['cvMs']}  fitMs={ev['singleFitMs']}  predMs={pr['predictMs']}")

    cells.sort(key=lambda r: (-r["accuracyPct"], -r["kappa"], r["cvMs"], r["n_features"], SIMPLE_ORDER[r["clf"]]))
    chosen = cells[0]
    protocol = {"folds": 10, "seed": 1, "population": "canonical train ARFF (8000 rows)",
                "feature_selection": "--drop-cols on canonical 12-feature train",
                "holdout": "canonical test ARFF (2000 rows)"}
    matrix = {"protocol": protocol,
              "selection_rule": "max CV accuracy; tie->kappa; tie->cvMs; tie->fewer features then simpler clf",
              "zeror_baseline_accuracyPct": zr["accuracyPct"],
              "rows": [{k: c[k] for k in ("variant", "clf", "options", "n_features", "accuracyPct", "kappa",
                                          "rocAuc", "weightedF1", "recall_stable", "recall_unstable",
                                          "cvMs", "fitMs", "predictMs", "holdoutAccuracyPct", "json")} for c in cells],
              "chosen": {k: chosen[k] for k in ("variant", "clf", "options", "n_features", "accuracyPct", "kappa", "cvMs")}}
    (runs / "matrix.json").write_text(json.dumps(matrix, indent=2), encoding="utf-8")
    (runs / "matrix_full.json").write_text(json.dumps({"protocol": protocol, "cells": cells}, indent=2), encoding="utf-8")
    print("\nCHOSEN:", json.dumps(matrix["chosen"]))
    print("wrote:", runs / "matrix.json", "and", runs / "matrix_full.json")


if __name__ == "__main__":
    main()

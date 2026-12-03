"""Phase 4 experiments: clustering, cluster-augmented classification, sequential pattern
mining, and holdout verification on the canonical test split (N=2000).

Outputs (reports/phase4_runs/):
  clustering_results.json  - SimpleKMeans (K=2,3,4,6) on full & no_p + cluster-augmented
                             10-fold CV (j48/rf, K=2/4, full/no_p)
  seqmine_results.json     - Intra-Episode Reaction-Delay sequential patterns + holdout validation
  holdout_summary.json     - train+predict for the 8 required models on the canonical test

Run: python code/run_phase4_experiments.py [--work <root>] [path overrides]
"""
import argparse
import json
import pathlib

import dm_common as dc

CLUSTER_K = [2, 3, 4, 6]
AUG_K = [2, 4]
AUG_CLFS = [("j48", "", "j48"), ("rf", "-I 100 -S 1", "rf")]
VARIANTS = {"full": "", "no_p": "p1,p2,p3,p4"}

HOLDOUT_MODELS = [
    ("DECISIONTREE", "j48", "", ""),
    ("J48_no_p", "j48", "", "p1,p2,p3,p4"),
    ("NaiveBayes_full", "nb", "", ""),
    ("NaiveBayes_no_p", "nb", "", "p1,p2,p3,p4"),
    ("IBk_K5_no_p", "ibk", "-K 5", "p1,p2,p3,p4"),
    ("SMO_no_p", "smo", "", "p1,p2,p3,p4"),
    ("RandomForest_full", "rf", "-I 100 -S 1", ""),
    ("RANDOMFOREST", "rf", "-I 100 -S 1", "p1,p2,p3,p4"),
]


def drop_args(drop):
    return ["--drop-cols", drop] if drop else []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    dc.add_path_args(ap)
    args = ap.parse_args()
    paths = dc.resolve_paths(args)
    runs = paths["reports_dir"] / "phase4_runs"
    model_dir = paths["root"] / "models" / "holdout"
    dc.ensure_dirs(runs, model_dir)
    train_arff = paths["clean_dir"] / dc.CANONICAL_TRAIN
    test_arff = paths["clean_dir"] / dc.CANONICAL_TEST

    # ---- 1. Clustering (full & no_p, K=2,3,4,6) ----
    clustering = []
    for variant, drop in VARIANTS.items():
        for k in CLUSTER_K:
            cj = runs / f"cluster__{variant}__K{k}.json"
            d = dc.run_java(paths, "cluster", "--data", str(train_arff), "--k", str(k),
                            "--seed", "42", *drop_args(drop), json_out=cj, quiet=True)
            clustering.append({"variant": variant, "k": k, "seed": 42, "sse": d["sse"],
                               "clusterSizes": d["clusterSizes"], "purity": d["purity"],
                               "majorityVoteAccuracyPct": d["majorityVoteAccuracyPct"],
                               "clusterMs": d["clusterMs"], "contingency": d["contingency"]})
            print(f"cluster {variant:5s} K={k}: SSE={d['sse']:.2f} purity={d['purity']:.4f} sizes={d['clusterSizes']}")

    # ---- 2. Cluster-augmented classification (10-fold CV, zero leakage) ----
    augmented = []
    for variant, drop in VARIANTS.items():
        for clf, opts, tag in AUG_CLFS:
            for k in AUG_K:
                aj = runs / f"cluster_aug__{variant}__{tag}__K{k}.json"
                base = ["--algo", clf, "--train", str(train_arff), "--add-clusters", str(k)] + drop_args(drop)
                if opts:
                    base += ["--opts", opts]
                d = dc.run_java(paths, "eval", *base, "--folds", "10", "--seed", "1", json_out=aj, quiet=True)
                augmented.append({"variant": variant, "clf": tag, "k": k, "accuracyPct": d["accuracyPct"],
                                  "kappa": d["kappa"], "rocAuc": d["weightedRocAuc"], "weightedF1": d["weightedF1"],
                                  "cvMs": d["cvMs"], "confusionMatrix": d["confusionMatrix"]})
                print(f"aug {variant:5s} {tag:4s} K={k}: CV={d['accuracyPct']:.4f}% kappa={d['kappa']:.4f} cvMs={d['cvMs']}")

    (runs / "clustering_results.json").write_text(json.dumps({
        "protocol": {"clusterer": "SimpleKMeans", "init": "k-means++ (-init 1)", "seed": 42,
                     "cv": "10-fold seed 1", "population": "canonical train ARFF (8000 rows)"},
        "clustering": clustering, "clusterAugmented": augmented}, indent=2), encoding="utf-8")

    # ---- 3. Sequential pattern mining ----
    sm = dc.run_java(paths, "seqmine", "--train", str(train_arff), "--test", str(test_arff),
                     "--bins", "3", "--min-support", "0.06", "--min-conf", "0.72", "--max-len", "3",
                     json_out=runs / "seqmine_results.json", quiet=True)
    print(f"seqmine: {sm['numFrequentPatterns']} frequent patterns, {sm['numRules']} rules, "
          f"top lift={sm['topRules'][0]['lift']:.4f}, seqmineMs={sm['seqmineMs']}")

    # ---- 4. Holdout verification (N=2000) ----
    holdout = []
    for name, clf, opts, drop in HOLDOUT_MODELS:
        mp = model_dir / name
        base = ["--algo", clf, "--train", str(train_arff)] + drop_args(drop)
        if opts:
            base += ["--opts", opts]
        dc.run_java(paths, "train", *base, "--model", str(mp), quiet=True)
        pj = runs / f"holdout__{name}.json"
        d = dc.run_java(paths, "predict", "--model", str(mp), "--test", str(test_arff),
                        "--pred-out", str(runs / f"holdout__{name}_predictions.csv"), json_out=pj, quiet=True)
        cm = d["confusionMatrix"]
        errors = int(sum(sum(row) for row in cm) - sum(cm[i][i] for i in range(len(cm))))
        holdout.append({"name": name, "algo": clf, "options": opts, "drop_cols": drop,
                        "n_features": 12 - len(drop.split(",")) if drop else 12,
                        "accuracyPct": d["accuracyPct"], "kappa": d["kappa"], "errors": errors,
                        "confusionMatrix": cm, "predictMs": d["predictMs"], "loadMs": d["loadMs"],
                        "recall_stable": d["perClass"]["stable"]["recall"],
                        "recall_unstable": d["perClass"]["unstable"]["recall"]})
        print(f"holdout {name:18s}: {d['accuracyPct']:.4f}% ({2000 - errors}/2000) errors={errors} predMs={d['predictMs']}")

    dt = next(h for h in holdout if h["name"] == "DECISIONTREE")
    rf = next(h for h in holdout if h["name"] == "RANDOMFOREST")
    reduction = (dt["errors"] - rf["errors"]) / dt["errors"] * 100 if dt["errors"] else 0
    summary = {"testRows": 2000, "testFile": str(test_arff), "models": holdout,
               "errorReduction": {"DECISIONTREE_errors": dt["errors"], "RANDOMFOREST_errors": rf["errors"],
                                  "reductionPct": round(reduction, 4)}}
    (runs / "holdout_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nError reduction DECISIONTREE({dt['errors']}) -> RANDOMFOREST({rf['errors']}): {reduction:.2f}%")
    print("wrote clustering_results.json, seqmine_results.json, holdout_summary.json")


if __name__ == "__main__":
    main()

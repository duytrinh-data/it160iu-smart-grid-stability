"""Generate feature variants for Phase 3 from the canonical seed-42 stratified split.

Three variants, each with train + test ARFF sharing the SAME rows as the canonical split:
  full   : 12 original features (tau1-4, p1-4, g1-4)
  no_p1  : drop p1 (linearly redundant: p1+p2+p3+p4 = 0)
  no_p   : drop the whole p group (near-zero marginal correlation with the label) -> tau + g

Parity is verified: every variant has the same row/class counts as the canonical split,
and the full variant is checked against the canonical train/test files.

Run: python code/make_feature_variants.py [--clean <csv>] [--work <root>] [path overrides]
"""
import argparse
import json
import pathlib

import pandas as pd

import dm_common as dc

ALL = dc.FEATURES
VARIANTS = {
    "full": ALL,
    "no_p1": [c for c in ALL if c != "p1"],
    "no_p": [c for c in ALL if not c.startswith("p")],
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--clean", help="clean CSV path")
    ap.add_argument("--out", help="work root override (legacy alias for --work)")
    dc.add_path_args(ap)
    args = ap.parse_args()
    if args.out and not args.work:
        args.work = args.out

    paths = dc.resolve_paths(args)
    clean_dir = paths["clean_dir"]
    rep_dir = paths["reports_dir"]
    vdir = clean_dir / "variants"
    dc.ensure_dirs(vdir, rep_dir)

    clean_csv = pathlib.Path(args.clean) if args.clean else clean_dir / "grid_stability_clean.csv"
    clean = pd.read_csv(clean_csv)
    train, test = dc.stratified_split(clean)

    train_counts = {"rows": int(len(train)), **{c: int((train[dc.TARGET] == c).sum()) for c in dc.CLASSES}}
    test_counts = {"rows": int(len(test)), **{c: int((test[dc.TARGET] == c).sum()) for c in dc.CLASSES}}
    if train_counts != dc.EXPECTED_TRAIN or test_counts != dc.EXPECTED_TEST:
        raise SystemExit(f"variant split does not match canonical parity: {train_counts} / {test_counts}")

    stats = {"seed": dc.SEED, "variants": {}}
    for name, feats in VARIANTS.items():
        dc.write_arff(train, feats, vdir / f"{name}_train.arff", f"grid_{name}_train")
        dc.write_arff(test, feats, vdir / f"{name}_test.arff", f"grid_{name}_test")
        stats["variants"][name] = {"features": feats, "n_features": len(feats),
                                   "train": train_counts, "test": test_counts}

    # Parity: the full variant must match the canonical train/test row-for-row.
    for split_name, canonical in [("train", dc.CANONICAL_TRAIN), ("test", dc.CANONICAL_TEST)]:
        canon_path = clean_dir / canonical
        if canon_path.exists():
            canon = dc.arff_counts(canon_path)
            full = dc.arff_counts(vdir / f"full_{split_name}.arff")
            if canon != full:
                raise SystemExit(f"full_{split_name} does not match canonical {canonical}: {full} vs {canon}")
            stats.setdefault("parity", {})[split_name] = "matches-canonical"

    (rep_dir / "feature_variants.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps({k: {"n_features": v["n_features"], "train_rows": v["train"]["rows"]}
                      for k, v in stats["variants"].items()}, indent=2))
    print("parity:", stats.get("parity", {}))


if __name__ == "__main__":
    main()

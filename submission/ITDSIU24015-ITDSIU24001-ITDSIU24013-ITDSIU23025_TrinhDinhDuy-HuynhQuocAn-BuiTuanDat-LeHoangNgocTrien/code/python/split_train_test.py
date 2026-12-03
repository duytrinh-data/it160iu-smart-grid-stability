"""Stratified 80/20 split (seed 42) into train/test ARFF for Phase 2.

Reproduces the canonical split exactly (8000 train: 2896 stable / 5104 unstable;
2000 test: 724 stable / 1276 unstable). The canonical files are PROTECTED: if they
already exist and the recomputed split is byte-identical they are left untouched;
if they differ the script refuses to overwrite unless --force is given.

Run: python code/split_train_test.py [--clean <csv>] [--work <root>] [path overrides]
Auto-detects DM_Project_Work/ (data/clean/) vs submission/.../code/ (datasets/).
"""
import argparse
import hashlib
import json
import pathlib

import pandas as pd

import dm_common as dc


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--clean", help="clean CSV path (default: <clean-dir>/grid_stability_clean.csv)")
    ap.add_argument("--out", help="work root override (legacy alias for --work)")
    ap.add_argument("--force", action="store_true", help="allow overwriting a differing canonical split")
    dc.add_path_args(ap)
    args = ap.parse_args()
    if args.out and not args.work:
        args.work = args.out

    paths = dc.resolve_paths(args)
    clean_dir = paths["clean_dir"]
    rep_dir = paths["reports_dir"]
    dc.ensure_dirs(clean_dir, rep_dir)

    clean_csv = pathlib.Path(args.clean) if args.clean else clean_dir / "grid_stability_clean.csv"
    clean = pd.read_csv(clean_csv)

    train, test = dc.stratified_split(clean)

    # Reconcile before writing: no lost rows, no class drift.
    assert len(train) + len(test) == len(clean), "lost rows during split"
    for c in dc.CLASSES:
        assert (train[dc.TARGET] == c).sum() + (test[dc.TARGET] == c).sum() == (clean[dc.TARGET] == c).sum(), \
            f"class drift for {c}"
    train_counts = {"rows": int(len(train)), **{c: int((train[dc.TARGET] == c).sum()) for c in dc.CLASSES}}
    test_counts = {"rows": int(len(test)), **{c: int((test[dc.TARGET] == c).sum()) for c in dc.CLASSES}}
    if train_counts != dc.EXPECTED_TRAIN or test_counts != dc.EXPECTED_TEST:
        raise SystemExit(f"split does not match canonical seed-42 parity: train={train_counts} test={test_counts}")

    train_path = clean_dir / dc.CANONICAL_TRAIN
    test_path = clean_dir / dc.CANONICAL_TEST
    train_text = _arff_text(train, "grid_stability_train")
    test_text = _arff_text(test, "grid_stability_test")

    status = {}
    for path, text, name in [(train_path, train_text, "train"), (test_path, test_text, "test")]:
        if path.exists():
            existing = path.read_text(encoding="utf-8")
            if existing == text:
                status[name] = "verified-unchanged"
            elif args.force:
                path.write_text(text, encoding="utf-8")
                status[name] = "overwritten (--force)"
            else:
                raise SystemExit(
                    f"REFUSING to overwrite canonical {path}: recomputed split differs. "
                    f"Use --force only if you intend to replace the canonical split.")
        else:
            path.write_text(text, encoding="utf-8")
            status[name] = "created"

    stats = {"seed": dc.SEED, "frac": dc.FRAC,
             "clean": {"rows": int(len(clean)), **{c: int((clean[dc.TARGET] == c).sum()) for c in dc.CLASSES}},
             "train": train_counts, "test": test_counts,
             "train_sha256": sha256_text(train_text), "test_sha256": sha256_text(test_text),
             "status": status, "layout": paths["layout"]}
    (rep_dir / "split_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))


def _arff_text(df, relation: str) -> str:
    lines = ["@relation " + relation, ""]
    for c in dc.FEATURES:
        lines.append(f"@attribute {c} numeric")
    lines.append("@attribute " + dc.TARGET + " {" + ",".join(dc.CLASSES) + "}")
    lines.append("")
    lines.append("@data")
    for row in df.itertuples(index=False):
        vals = [format(float(v), ".10g") for v in row[:-1]]
        vals.append(str(row[-1]))
        lines.append(",".join(vals))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()

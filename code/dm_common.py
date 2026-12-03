"""Shared helpers for the DM project scripts: path auto-detection + Weka invocation.

Auto-detects whether the script runs from DM_Project_Work/ (data/clean/) or a
submission/.../code/ folder (datasets/). Every path can be overridden on the CLI.
The canonical stratified split (seed 42: 8000 train / 2000 test) is protected.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

FEATURES = ["tau1", "tau2", "tau3", "tau4", "p1", "p2", "p3", "p4", "g1", "g2", "g3", "g4"]
TARGET = "stabf"
CLASSES = ["stable", "unstable"]
SEED = 42
FRAC = 0.8

CANONICAL_TRAIN = "grid_stability_train.arff"
CANONICAL_TEST = "grid_stability_test.arff"
EXPECTED_TRAIN = {"rows": 8000, "stable": 2896, "unstable": 5104}
EXPECTED_TEST = {"rows": 2000, "stable": 724, "unstable": 1276}


def add_path_args(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--work", help="work root override (contains data/ or datasets/)")
    ap.add_argument("--raw", help="raw CSV path override")
    ap.add_argument("--clean-dir", help="clean data directory override")
    ap.add_argument("--reports-dir", help="reports directory override")
    ap.add_argument("--figs-dir", help="figures directory override")
    ap.add_argument("--weka-jar", help="weka.jar path override")
    ap.add_argument("--classes-dir", help="compiled classes directory override")


def detect_root(explicit=None):
    """Return (root, clean_dir, layout) by probing cwd and script locations."""
    script_dir = pathlib.Path(__file__).resolve().parent
    candidates = []
    if explicit:
        candidates.append(pathlib.Path(explicit))
    candidates += [pathlib.Path.cwd(), script_dir, script_dir.parent]
    for c in candidates:
        c = c.resolve()
        if (c / "data" / "clean").is_dir():
            return c, c / "data" / "clean", "work"
        if (c / "datasets").is_dir():
            return c, c / "datasets", "submission"
    root = script_dir.parent.resolve()
    return root, root / "data" / "clean", "work"


def resolve_paths(args):
    root, clean_dir, layout = detect_root(getattr(args, "work", None))
    if getattr(args, "clean_dir", None):
        clean_dir = pathlib.Path(args.clean_dir).resolve()
    reports_dir = pathlib.Path(args.reports_dir).resolve() if getattr(args, "reports_dir", None) else root / "reports"
    figs_dir = pathlib.Path(args.figs_dir).resolve() if getattr(args, "figs_dir", None) else reports_dir / "figs"
    # In the submission layout the detected root IS the code/ dir (it holds datasets/,
    # lib/, classes/, java/, models/), so code_dir == root and the raw CSV lives in datasets/.
    if layout == "work":
        code_dir = root / "code"
        raw_default = root / "data" / "raw" / "Data_for_UCI_named.csv"
    else:
        code_dir = root
        raw_default = clean_dir / "Data_for_UCI_named.csv"
    weka_jar = pathlib.Path(args.weka_jar).resolve() if getattr(args, "weka_jar", None) else code_dir / "lib" / "weka.jar"
    classes_dir = pathlib.Path(args.classes_dir).resolve() if getattr(args, "classes_dir", None) else code_dir / "classes"
    raw = pathlib.Path(args.raw).resolve() if getattr(args, "raw", None) else raw_default
    return {
        "root": root, "layout": layout, "clean_dir": clean_dir, "reports_dir": reports_dir,
        "figs_dir": figs_dir, "weka_jar": weka_jar, "classes_dir": classes_dir,
        "lib_dir": weka_jar.parent, "raw": raw,
    }


def ensure_dirs(*dirs):
    for d in dirs:
        pathlib.Path(d).mkdir(parents=True, exist_ok=True)


def java_cmd(paths, *subargs):
    """Build a java command using classes + all jars in lib (weka.jar + runtime deps)."""
    cp = f"{paths['classes_dir']}{os.pathsep}{paths['lib_dir']}{os.pathsep}{paths['lib_dir']}/*"
    logging_props = paths["classes_dir"].parent / "logging.properties"
    cmd = ["java"]
    if logging_props.exists():
        cmd.append(f"-Djava.util.logging.config.file={logging_props}")
    cmd += ["-cp", cp, "DmClassifier", *subargs]
    return cmd


def run_java(paths, *subargs, json_out=None, quiet=False):
    """Run DmClassifier; raise on non-zero exit. Return parsed JSON if json_out given."""
    args = list(subargs)
    if json_out is not None:
        args += ["--json-out", str(json_out)]
    cmd = java_cmd(paths, *args)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"java exited {r.returncode}: {' '.join(subargs[:3])}\n{r.stderr.strip()[:500]}")
    if not quiet:
        print(r.stdout.strip()[-400:])
    if json_out is not None and pathlib.Path(json_out).exists():
        return json.loads(pathlib.Path(json_out).read_text(encoding="utf-8"))
    return None


def arff_counts(path):
    """Count rows and class labels in an ARFF without loading pandas."""
    from collections import Counter
    rows = 0
    labels = Counter()
    in_data = False
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("%"):
            continue
        if s.lower() == "@data":
            in_data = True
            continue
        if s.startswith("@"):
            continue
        if in_data:
            rows += 1
            labels[s.split(",")[-1]] += 1
    return {"rows": rows, **{c: labels.get(c, 0) for c in CLASSES}}


def write_arff(df, feats, path, relation):
    lines = ["@relation " + relation, ""]
    for c in feats:
        lines.append(f"@attribute {c} numeric")
    lines.append("@attribute " + TARGET + " {" + ",".join(CLASSES) + "}")
    lines.append("")
    lines.append("@data")
    for row in df[feats + [TARGET]].itertuples(index=False):
        vals = [format(float(v), ".10g") for v in row[:-1]]
        vals.append(str(row[-1]))
        lines.append(",".join(vals))
    pathlib.Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def stratified_split(clean):
    """Reproduce the canonical seed-42 stratified 80/20 split (pandas groupby.sample)."""
    train = clean.groupby(TARGET, group_keys=False).sample(frac=FRAC, random_state=SEED)
    test = clean.drop(train.index)
    return train, test
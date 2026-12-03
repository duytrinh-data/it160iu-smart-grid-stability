# IT160IU Data Mining — Fall 2026 · Submission Code

**Project:** Smart Grid Stability Prediction (UCI Dataset 471 — Decentralized Smart Grid Control)
**Course:** IT160IU — Principles of Data Mining (Fall 2026), International University — VNU-HCM (HCMIU)

| # | Member | Student ID |
|---|--------|-----------|
| 1 | Trịnh Đình Duy | ITDSIU24015 |
| 2 | Huỳnh Quốc An | ITDSIU24001 |
| 3 | Bùi Tuấn Đạt | ITDSIU24013 |
| 4 | Lê Hoàng Ngọc Triển | ITDSIU23025 |

A leakage-safe, schema-safe, reproducible **Java + Weka 3.8.6** framework with Python orchestration.
Headline result: `FilteredClassifier[Remove(p1..p4) + RandomForest]` reaches **92.1375%** 10-fold CV and
**92.75%** holdout (1,855/2,000), a **46.30%** relative error reduction over the J48 baseline (86.50%).

## Requirements
- **Java 17+** (tested on Java 24). `javac` and `java` on PATH.
- **Python 3.9+** with `pandas`, `numpy`, `matplotlib`, `seaborn` (only for the Python orchestration/figures).
- Weka 3.8.6 and companion jars are **bundled** in `lib/` — no download needed.

## Layout
```
code/
  README.md  run.bat  run.sh  logging.properties
  java/DmClassifier.java        classes/*.class
  lib/weka.jar + companion jars
  models/DECISIONTREE  models/RANDOMFOREST
  datasets/Data_for_UCI_named.csv  grid_stability_clean.arff  grid_stability_clean.csv
           grid_stability_train.arff  grid_stability_test.arff
  python/dm_common.py  phase1_preprocess.py  split_train_test.py  make_feature_variants.py
         run_phase3_matrix.py  run_phase4_experiments.py  generate_figures.py
  reports/phase3_runs/matrix.json  reports/phase4_runs/holdout_summary.json   (figure inputs)
```

## Quick start (one command)
From this `code/` directory:
- **Windows (PowerShell):** `.\run.bat`
- **Windows (CMD):** `run.bat`
- **UNIX/macOS:** `./run.sh`  (LF line endings; classpath `classes:lib/*`)

Both compile `DmClassifier.java`, check `preprocess`, train + evaluate `DECISIONTREE` and `RANDOMFOREST`,
predict on the **12-feature** holdout `datasets/grid_stability_test.arff`, then run `cluster` and `seqmine`.
Pass any subcommand to forward a custom command, e.g. `.\run.bat eval --algo nb --train datasets/grid_stability_train.arff --folds 10 --seed 1`.

## The six subcommands (Java)
All file arguments accept **relative OR absolute** paths (`Paths.get`). Errors exit with code 2 and a clear
`ERROR:` / `SCHEMA_MISMATCH:` message. Models are binary bundles `[Classifier, Instances header]`; `predict`
rejects misaligned test schemas via `equalHeadersMsg` (exit code 2).

Windows classpath uses `;` — `classes;lib/*`. UNIX uses `:` — `classes:lib/*`.
Wrap `-Djava.util.logging.config.file=logging.properties` in quotes (`"-Djava.util.logging.config.file=logging.properties"`) so commands run cleanly in both **Windows PowerShell** and **CMD**.

### 1) preprocess — raw CSV → clean ARFF (drops leaky `stab`), prints integrity audit
```powershell
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier preprocess --input datasets/Data_for_UCI_named.csv --clean-arff datasets/grid_stability_clean.arff
```
### 2) train — fit + serialize the binary model
```powershell
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier train --algo j48 --train datasets/grid_stability_train.arff --model models/DECISIONTREE
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier train --algo rf --opts "-I 100 -S 1" --drop-cols p1,p2,p3,p4 --train datasets/grid_stability_train.arff --model models/RANDOMFOREST
```
### 3) eval — 10-fold cross-validation (seed 1)
```powershell
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier eval --algo rf --opts "-I 100 -S 1" --drop-cols p1,p2,p3,p4 --train datasets/grid_stability_train.arff --folds 10 --seed 1
```
### 4) predict — load binary model, schema-check, score the holdout
```powershell
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier predict --model models/RANDOMFOREST --test datasets/grid_stability_test.arff
```
### 5) cluster — SimpleKMeans (k-means++ init)
```powershell
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier cluster --data datasets/grid_stability_train.arff --k 4 --seed 42 --drop-cols p1,p2,p3,p4
```
### 6) seqmine — intra-episode reaction-cascade sequential patterns + holdout validation
```powershell
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier seqmine --train datasets/grid_stability_train.arff --test datasets/grid_stability_test.arff --bins 3 --min-support 0.06 --min-conf 0.72 --max-len 3
```

### Absolute-path example (identical behaviour)
```powershell
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier predict --model "D:/path/to/code/models/RANDOMFOREST" --test "D:/path/to/code/datasets/grid_stability_test.arff"
```
UNIX: replace `;` with `:` and use forward slashes, e.g. `-cp "classes:lib/*"`.

## Python orchestration (from this `code/` directory)
The scripts auto-detect this submission layout (`datasets/`) and resolve `lib/`, `classes/`, `models/`
relative to it, so they run directly with no extra flags:
```bash
python python/phase1_preprocess.py        # EDA + clean CSV/ARFF + reports/eda_stats.json
python python/split_train_test.py         # canonical seed-42 stratified 80/20 split (protected)
python python/make_feature_variants.py    # full / no_p1 / no_p variant ARFFs
python python/run_phase3_matrix.py        # 18-run matrix + ZeroR + matrix_full.json
python python/run_phase4_experiments.py   # clustering + seqmine + 8-model holdout suite
python python/generate_figures.py         # fig1..fig6 (300 DPI) into reports/figs/
```
Every path can be overridden (`--work`, `--raw`, `--clean-dir`, `--reports-dir`, `--figs-dir`,
`--weka-jar`, `--classes-dir`). The canonical split (8,000 train / 2,000 test; 2,896/5,104 and 724/1,276)
is protected: a differing recomputation is refused unless `--force`.

## Reproducibility seeds
split = 42 · cross-validation = 1 · RandomForest `-S 1` · SimpleKMeans = 42.
Expected: J48 CV 86.1125% / holdout 86.50%; RandomForest CV 92.1375% / holdout 92.75%;
error reduction 46.30%; seqmine top holdout lift ≈ 2.46×.
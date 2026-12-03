# IT160IU — Principles of Data Mining (Fall 2026, HCMIU)
## Smart Grid Stability Prediction Framework (UCI Dataset 471)

A leakage-safe, schema-safe, reproducible **Java 17 + Weka 3.8.6** data mining pipeline (paired with Python orchestration, visual figures, 13-page technical report, and 20-slide defense deck) for predicting 4-node Decentralized Smart Grid Control (DSGC) stability.

**Interactive Project Guide (Web):** https://it160iu-smart-grid-guide.netlify.app/

---

## Quick Links for Team & Oral Defense

| Deliverable | File | Notes |
|---|---|---|
| **Presentation Slides (PPTX)** | [`IT160IU_Group_Presentation.pptx`](IT160IU_Group_Presentation.pptx) | 20 slides, IBM Carbon Light, EN + `[VI cue]` speaker notes |
| **Presentation Slides (PDF)** | [`reports/IT160IU_Group_Presentation.pdf`](reports/IT160IU_Group_Presentation.pdf) | 20-page exported defense PDF |
| **Speaker Split & Rehearsal Guide** | [`reports/PRESENTATION_PREP.md`](reports/PRESENTATION_PREP.md) | 7–7–6 live split + 1-min live CLI demo script |
| **Technical Report (13 A4 Pages)** | [`reports/report.pdf`](reports/report.pdf) | Official template Sections 1–7, Appendix A & Submission Checklist |
| **Turnkey Submission Package** | [`submission/ITDSIU24015-ITDSIU24001-ITDSIU24013-ITDSIU23025_TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien/`](submission/ITDSIU24015-ITDSIU24001-ITDSIU24013-ITDSIU23025_TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien/) | Self-contained Java + bundled Weka jars + datasets + models |

---

## Team & 7–7–6 Presentation Split

| # | Member | Student ID | Slides | Presentation Focus |
|---|---|---|---|---|
| 1 | **Huỳnh Quốc An** | `ITDSIU24001` | **01–07** (7 slides) | Welcome, Opening Cover, Meet the Team, 4-Node DSGC Physics, Step 1 Audit, Java CLI & Seed-42 Split |
| 2 | **Bùi Tuấn Đạt** | `ITDSIU24013` | **08–14** (7 slides) | ZeroR & J48 Baseline, NaiveBayes, SMO (Linear SVM), IBk (K=5), RandomForest Champion, 18-Run Matrix & Pruning Wrapper |
| 3 | **Lê Hoàng Ngọc Triển** | `ITDSIU23025` | **15–20** (6 slides) | SimpleKMeans & AddCluster, SeqMine Cascades, Final Holdout (`-46.30%`), Pareto Runtime, Live CLI Demo & Thank You / Q&A |
| 4 | **Trịnh Đình Duy** | `ITDSIU24015` | **0 slides** (Non-presenting) | Lead Engineering, Core Java/Weka CLI, 18-Run Experiment Pipeline & Technical Q&A Backup |

---

## Verified Experimental Results (UCI Dataset 471: 10,000 × 14)

- **Integrity Audit (Step 1):** Dropped `stab` (`100%` deterministic target leak across `10,000/10,000` rows); proved exact algebraic conservation `p1 + p2 + p3 + p4 = 0` (`max |Σp| = 5.77e-15`, SVD rank `3`, `|r_pb| <= 0.023`). Note: `g1..g4` denote economic price elasticity $\gamma$ (`s^-1`), not mechanical damping.
- **Protected Split:** Stratified `Seed-42` partition into `8,000` train (`2,896 stable / 5,104 unstable`) and `2,000` untouched holdout (`724 / 1,276`), compared identically across `full (12)`, `no_p1 (11)`, and `no_p (8)` features.

| Method / Model | Scope | 10-Fold CV (`seed=1`) | Holdout (`N=2,000`) | Key Engineering Takeaway |
|---|---|---|---|---|
| `ZeroR` | Baseline floor | `63.80%` | `63.80%` | Majority-class floor |
| `SMO` (Linear SVM) | `full` / `no_p` | `81.30%` / `81.26%` | `82.25%` (`no_p`) | Flat plateau proves stability boundary is nonlinear |
| `NaiveBayes` | `no_p` (8 cols) | `83.11%` | `84.00%` | Fastest CV (`337 ms`), limited by feature independence |
| `J48` (`DECISIONTREE`) | Step 2 Baseline | `86.11%` | `86.50%` (270 errs) | `367` leaves (`97.63%` train resubstitution -> `-11.51 pp` overfit gap) |
| `IBk (K=5)` | `no_p` (8 cols) | `89.23%` | `89.95%` (201 errs) | Largest pruning recovery (`+4.84 pp` CV), but `925 ms` query bottleneck |
| **`RandomForest` (`RANDOMFOREST`)** | **`no_p` inside `FilteredClassifier`** | **`92.14%`** | **`92.75%` (145 errs)** | **Champion:** `-46.30%` errors vs J48, ROC AUC `0.984`, κ `0.842`, `~70–199 ms` / 2k |
| `SimpleKMeans` (`seed=42`) | Clustering control | Purity `63.80%` (`full K=2..4`) | — | Matches `ZeroR` parity; `AddCluster + RF` adds at most `+0.24 pp` |
| `seqmine` (Java `SeqMiner`) | Lag-ordered cascades | — | **`2.46×` lift (`88.97%` conf)** | `532` closed patterns & `218` rules mined in `316 ms` (train-only tertiles) |

---

## Quick Start (Run Live Demo in One Command)

Requirements: **Java 17+** (`javac` & `java` on `PATH`). All Weka 3.8.6 jars are bundled inside `code/lib/`.

```powershell
cd submission/ITDSIU24015-ITDSIU24001-ITDSIU24013-ITDSIU23025_TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien/code
.\run.bat
```

On macOS/Linux (note classpath uses `:` instead of `;`):

```bash
cd submission/ITDSIU24015-ITDSIU24001-ITDSIU24013-ITDSIU23025_TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien/code
./run.sh
```

Focused holdout & sequential-pattern CLI commands:

```powershell
.\run.bat predict --model models\RANDOMFOREST --test datasets\grid_stability_test.arff
.\run.bat seqmine --train datasets\grid_stability_train.arff --test datasets\grid_stability_test.arff --bins 3 --min-support 0.06 --min-conf 0.72 --max-len 3
```

---

## Repository Structure

```text
├── IT160IU_Group_Presentation.pptx   # 20-slide defense deck (with EN + VI presenter notes)
├── code/                             # Build, evaluation, report, figure & slide scripts
├── data/                             # Raw CSV, clean ARFF/CSV, train/test splits & variant ARFFs
├── models/                           # Serialized Step-2 DECISIONTREE & Step-3 RANDOMFOREST bundles
├── reports/                          # report.pdf, 20-slide PDF, PRESENTATION_PREP.md & JSON benchmarks
└── submission/
    └── ITDSIU24015-ITDSIU24001-ITDSIU24013-ITDSIU23025_TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien/
        ├── report.pdf
        └── code/                     # Standalone submission bundle (Java CLI, lib/*.jar, run.bat/run.sh)
```

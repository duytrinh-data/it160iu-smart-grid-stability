# Presentation Prep — IT160IU Data Mining (Fall 2026)

> Rehearsal guide for the 20-slide Algorithm-by-Algorithm Group Presentation (~13–15 min + Q&A).
> Every number below traces directly to the verified Phase A JSON artifacts
> (`reports/eda_stats.json`, `phase2_runs/`, `phase3_runs/matrix_full.json`,
> `phase4_runs/clustering_results.json`, `seqmine_results.json`, `holdout_summary.json`)
> and to `reports/report.pdf`.

## Team & Presenter Split (7–7–6 Live Speakers; Duy Non-Presenting Lead Engineering)

| # | Presenter / Role | Student ID | Slides | Focus |
|---|---|---|---|---|
| 1 | Huỳnh Quốc An | ITDSIU24001 | 01–07 (7 slides) | Welcome, Opening Cover, Team & Roadmap, 4-Node DSGC Physics, Step 1 Audit, Java CLI & Seed-42 Split |
| 2 | Bùi Tuấn Đạt | ITDSIU24013 | 08–14 (7 slides) | ZeroR & J48 Baseline, NaiveBayes, SMO (Linear SVM), IBk (K=5), RandomForest Champion, 18-Run Matrix & Pruning Wrapper |
| 3 | Lê Hoàng Ngọc Triển | ITDSIU23025 | 15–20 (6 slides) | SimpleKMeans & AddCluster, SeqMine Cascades, Holdout (-46.30%), Pareto Runtime, Live Demo & Thank You / Q&A |
| 4 | Trịnh Đình Duy | ITDSIU24015 | 0 slides (Non-presenting) | Lead Engineering, Java/Weka CLI, Verification & Deep Technical Q&A Backup |

Deck: `IT160IU_Group_Presentation.pptx` & `reports/IT160IU_Group_Presentation.pdf` (20 pure-white slides, full bilingual EN + `[VI cue]` speaker scripts in the Notes pane).

---

## Presenter Slide-by-Slide Outline

### Huỳnh Quốc An — Slides 01–07 (7 slides)
- **Slide 01 (Welcome / Greeting):** Warm opening welcome to Professor and classmates; introduce today's presentation topic (`Smart Grid Stability Prediction Framework`, UCI Dataset 471, Java/Weka 3.8.6 CLI) and all 4 team members.
- **Slide 02 (Opening Cover & KPIs):** Frame the end-to-end scope (`10,000 x 14`, `6` modular CLI commands, Seed-42 `8,000 / 2,000`), team roles (`01–07` An, `08–14` Đạt, `15–20` Triển, Duy `0 slides`), 4-node star diagram, and 3 headline KPIs (`92.75%` holdout, `-46.30%` relative errors, `8 Algos / 2.46×` lift).
- **Slide 03 (Meet the Team & 3-Act Presentation Roadmap):** Dedicated 4-card team introduction (`Huỳnh Quốc An`, `Bùi Tuấn Đạt`, `Lê Hoàng Ngọc Triển`, `Trịnh Đình Duy — Lead Eng | 0 Slides`) paired with the 3-act roadmap across all 20 slides (`7–7–6`).
- **Slide 04 (Domain & 4-Node Star Physics):** `1` central producer + `3` consumers; `N = 10,000` (`36.20%` stable / `63.80%` unstable); `p1 + p2 + p3 + p4 = 0`; **`g1..g4` = price elasticity γ [s⁻¹], NOT mechanical damping**.
- **Slide 05 (Step 1 Data Audit):** `0` missing, `0` duplicates; leakage proof (`stab > 0 <=> unstable` on `10,000/10,000` rows -> drop); collinearity (`max pair |r| = 0.5846` vs `max |Sum p| = 5.77e-15`, SVD rank `3`).
- **Slide 06 (Java / Weka 3.8.6 CLI Architecture):** Single `DmClassifier.java` (6 modes: `preprocess`, `train`, `eval`, `predict`, `cluster`, `seqmine`); `Paths.get()` relative + absolute paths; `[Classifier, Header]` `SCHEMA_MISMATCH` (`exit 2`); `FixedSeedClassifier` preserving `-S 1`.
- **Slide 07 (Seed-42 Split & Signal Geometry):** ARFF conversion (`12` clean features); stratified `8,000` train (`2,896 / 5,104`) and `2,000` test (`724 / 1,276`); paired variants `full (12)`, `no_p1 (11)`, `no_p (8)`; Figure 3 proving `p1..p4` overlap (`|r_pb| <= 0.023`). Hand off: *"Now Dat takes over Act 2 (Slides 8 to 14) covering all six supervised learners from ZeroR and J48 through our champion RandomForest."*

### Bùi Tuấn Đạt — Slides 08–14 (7 slides)
- **Slide 08 (Algorithms: ZeroR & J48 Step 2 Baseline):** `ZeroR` floor = `63.80%`; `J48` C4.5 (`models/DECISIONTREE`) achieves `86.11%` CV / `86.50%` holdout (`270` errors, `[[581,143],[127,1149]]`) but grows `367` leaves (`733` nodes) -> `97.63%` resubstitution (`-11.51 pp` overfit gap) and `80.25%` stable recall.
- **Slide 09 (Algorithm: NaiveBayes):** Univariate Gaussian per-class densities + conditional independence; fastest 10-fold CV (`337 ms` on `no_p`, `8 ms` fit); `83.11%` CV / `84.00%` holdout (`67.27%` stable recall) because independence misses coupled `τ · γ` interactions.
- **Slide 10 (Algorithm: SMO Linear SVM):** Sequential Minimal Optimization max-margin linear hyperplane; stalls flat at `~81.3%` across `full (81.30%)`, `no_p1 (81.29%)`, `no_p (81.26% CV / 82.25% HO)` while costing `10.7–20.4s` CV -> empirical proof the stability manifold is curved nonlinear geometry.
- **Slide 11 (Algorithm: IBk K = 5):** Lazy Euclidean k-NN; recovers **`+4.84 pp` CV** (`84.39% -> 89.23%`, `89.95%` holdout) once isotropic `p1..p4` noise axes are removed (`no_p1` adds only `+0.60 pp`); `4 ms` fit vs `925 ms` query bottleneck per 2,000 test episodes.
- **Slide 12 (Algorithm: RandomForest Champion):** `100` bootstrap trees (`-I 100 -S 1`) + random subspace `mtry` over 8 `(τ, γ)` features; avoids wasting split draws on `p`; **`92.14%` CV / `92.75%` holdout** (`1,855/2,000`, `ROC AUC 0.984`), matching `+0.95 pp` pruning lift across both Weka and independent scikit-learn checks.
- **Slide 13 (Step 3 Full 18-Run Matrix):** All `6` learners × `3` subsets under identical 10-fold CV (`seed = 1`) governed by pre-registered 4-tier protocol (`max CV% -> kappa -> lower cvMs -> fewer feats`). `RandomForest no_p` wins Criterion 1 outright.
- **Slide 14 (Pruning Mechanisms & Wrapper Architecture):** Contrasts `IBk (+4.84 pp)` vs `RF (+0.63 pp CV / +0.95 pp HO)` vs `SMO (~81.3% flat)`; `FilteredClassifier[Remove(p1..p4) + FixedSeedClassifier]` sealed inside `models/RANDOMFOREST` so inference accepts standard 12-feature ARFF files safely. Hand off: *"Over to Trien for Slides 15 to 20."*

### Lê Hoàng Ngọc Triển — Slides 15–20 (6 slides)
- **Slide 15 (Algorithm: SimpleKMeans & AddCluster):** `SimpleKMeans` (`seed = 42`) purity pinned at `63.80%` (`K = 2, 3, 4` on `full`) = `ZeroR` majority parity; `no_p K = 4` = `69.80%`; `AddCluster + RF` adds at most `+0.24 pp` (`91.75% < 92.14%`), proving uniformly distributed 8D inputs lack spherical clusters.
- **Slide 16 (Algorithm: SeqMine — Closed Sequential Pattern Mining):** Fulfills Overview's sequence-mining mandate without inventing fake clocks: each row maps to a 4-step physical reaction cascade (`Producer -> Consumers sorted by ascending τ`), discretized using train-only `Low/Med/High` tertile bins. Extracts `532` closed patterns and `218` rules in `316 ms`; top holdout rule (`C_tau=Low -> C_g=Low -> C_g=Low => stable`) reaches `88.97%` confidence and **`2.46×` lift** (`145` hits).
- **Slide 17 (Step 4 Holdout Head-to-Head):** Untouched `2,000`-row evaluation: errors drop `270 -> 145` (**`-46.30%`**), stable recall rises `80.25% -> 88.40%` (`+59` rescued episodes), `κ/MCC` rise `0.706 -> 0.842`, `RMSE` falls `0.351 -> 0.240`, weighted `ROC AUC` reaches `0.984`.
- **Slide 18 (Step 4 Runtime Pareto Frontier):** Maps 10-fold CV accuracy vs log10 runtime + 2,000-row inference speed on `no_p`: `NaiveBayes` (`337 ms` CV), `IBk` (`4 ms` fit / `925 ms` predict), `SMO` (`10.7s` CV), `RandomForest` (`1.87s` fit once -> `70–199 ms` per 2k scoring). Deploy `RandomForest` for SCADA/EMS centers and `J48` (`9–16 ms`) where explicit `IF-THEN` relay rules are required.
- **Slide 19 (Takeaways, Boundaries & 60s Live CLI Demo):** Summarizes 3 verified pillars + honest boundaries (synthetic ODEs without timestamps/PMU noise; `7.25%` residual along `stab = 0`) + live verified PowerShell output screenshot (`1,855/2,000 = 92.75%`, `[[640,84],[61,1215]]`, `predict ms: 70`) + `.\run.bat` demo.
- **Slide 20 (Thank You & Oral Defense Q&A Index):** Six ready Q&A cards covering all 8 algorithms + 4-member credits (`An 01–07`, `Đạt 08–14`, `Triển 15–20`, `Trịnh Đình Duy — 0 slides`).

---

## Exact 1-Minute Live CLI Demo (Run inside `submission/.../code/`)

```powershell
.\run.bat
```

Single focused holdout & sequence-mining commands (work identically with relative or absolute paths):

```powershell
.\run.bat predict --model models\RANDOMFOREST --test datasets\grid_stability_test.arff
.\run.bat seqmine --train datasets\grid_stability_train.arff --test datasets\grid_stability_test.arff --bins 3 --min-support 0.06 --min-conf 0.72 --max-len 3
```

# Submission Checklist — IT160IU Data Mining (Fall 2026)

Updated 24 November 2026. Status per item; anything awaiting a person names who it awaits.
Submission folder (per the memberIDs_Names rule, full roster with **Lê Hoàng Ngọc Triển**):

```
submission/ITDSIU24015-ITDSIU24001-ITDSIU24013-ITDSIU23025_TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien/
```

| # | Item | Status | Evidence / note |
|---|------|--------|-----------------|
| 1 | Folder named per memberIDs_Names rule | DONE | 4 student IDs + 4 full names (TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien). Old legacy-named folder and zip removed. |
| 2 | report.pdf matching official 1–7 + Appendix + Checklist template | DONE | `report.pdf` (13 A4 pages): Title Block / Abstract / 1. Introduction / 2. Data Pre-Processing / 3. Classification/Prediction Algorithm / 4. Improvement of Results / 5. Model Evaluation / 6. Conclusions / 7. References / Appendix + Submission Checklist. |
| 3 | Code runs end-to-end on a clean machine | DONE (tested) | `run.bat` / `run.sh` compile + preprocess + train/eval DECISIONTREE & RANDOMFOREST + predict (12-feature holdout) + cluster + seqmine; reproduces 86.1125% CV and 92.75% holdout. Requires Java 17+; Weka + companion jars bundled in `code/lib/`. |
| 4 | Dataset bundled in code/ | DONE | `code/datasets/`: raw `Data_for_UCI_named.csv`, `grid_stability_clean.arff` (+ clean CSV), `grid_stability_train.arff`, `grid_stability_test.arff`. |
| 5 | Binary models named by method | DONE | `code/models/DECISIONTREE`, `code/models/RANDOMFOREST` (verified Phase A bundles `[Classifier, header]`); `train` regenerates them. |
| 6 | Accepts absolute AND relative paths | DONE (tested) | `Paths.get` throughout; predict verified with relative and absolute paths; README documents both. |
| 7 | 10-fold CV + runtime in report | DONE | Report §2.2/§2.4: CV/holdout/kappa/per-class + MCC/ROC-AUC/MAE/RMSE; runtime table (cvMs/fitMs/scoreMs/predictMs/ms-per-1k); protocol seed 1. |
| 8 | Whole folder zipped | DONE | `submission/<folder>.zip` (Python zipfile, ZIP_DEFLATED); integrity + entry count + `run.sh` LF-only verified; unzip + `run.bat` tested. |
| 9 | Upload to IU Blackboard before deadline | AWAITING DUY + INSTRUCTOR | Deadline is ~2 months away (`To be updated` with exact instructor confirmation); upload performed by Duy/team. |

## Pre-upload verification (all green)
- [x] `report.pdf` renders (13 pages, 6 embedded figures, no truncation / scrollbars).
- [x] `IT160IU_Group_Presentation.pptx` = 20 pure-white English slides (Welcome + Cover + Team + per-algorithm deep-dives + Live Demo + Q&A), 16:9, synchronized 7–7–6 speaker split (`An 01–07`, `Đạt 08–14`, `Triển 15–20`, `Duy = Lead Engineering / 0 slides`), speaker notes on every slide, synced `.pdf` + repo copies.
- [x] `DM_Project_2026/docs/slides.html` = English 12-slide deck, ← / → navigation, print-to-PDF media query, synced with `.pptx`.
- [x] `run.sh` is LF-only (zero `\r` bytes); `run.bat` uses `classes;lib/*`, `run.sh` uses `classes:lib/*`; `README.md` uses PowerShell+CMD-safe single-line commands (`"-Djava.util.logging.config.file=logging.properties"`).
- [x] Grep clean: zero occurrences of the legacy roster placeholder, the damping mistranslation, or the draft-review banner in any deliverable.
- [x] Roster exact everywhere: Trịnh Đình Duy ITDSIU24015 · Huỳnh Quốc An ITDSIU24001 · Bùi Tuấn Đạt ITDSIU24013 · Lê Hoàng Ngọc Triển ITDSIU23025.
- [x] Metrics consistent everywhere: J48 CV 86.1125% / holdout 86.50%; RandomForest CV 92.1375% / holdout 92.75%; error reduction 46.30%; seqmine holdout lift ≤ 2.46×; γ = price elasticity.

## Remaining human actions
1. Confirm exact submission & presentation date with the Lab instructor (~2 months away, `To be updated`).
2. Duy (or team) uploads `<folder>.zip` to IU Blackboard before the instructor-confirmed deadline.
3. Optional: instructor confirms the official folder-naming convention; the current name already follows memberIDs_Names.
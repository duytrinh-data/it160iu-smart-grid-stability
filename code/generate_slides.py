"""Generate the 12-slide IT160IU_Group_Presentation.pptx in the "Precision Grid Telemetry" system.

Widescreen 16:9 (13.333 x 7.5 in). Midnight Slate / Porcelain canvas / Signal Teal /
Fault Crimson-Coral / Electric Indigo. Segoe UI + Segoe UI Semibold for copy, Consolas
for every numeric, ID, formula and CLI block (full Vietnamese diacritics support).

This module is also the single source of truth shared with build_docs.py:
  slide_facts(d, rep)  -> every number shown on a slide, read from the verified Phase A JSONs
  speaker_notes(F)     -> the 12 rehearsal scripts (identical in .pptx notes and the HTML drawer)

Layout contract: content lives between y = 1.15" and y = 6.85", footers at y = 7.03",
zero overlapping shapes, zero dead half-slides.

Run:  python code/generate_slides.py --work <DM_Project_Work> --docs <DM_Project_2026>
"""
import argparse
import pathlib
import re
import shutil
import tempfile
from decimal import Decimal, ROUND_HALF_UP

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn

import dm_common as dc
import generate_report as gr

# ---------------------------------------------------------------------------
# Color tokens (exact 6 hex roles)
# ---------------------------------------------------------------------------
MIDNIGHT = RGBColor(0x0A, 0x19, 0x2F)   # title hero, top bar, table headers, terminal
INK = RGBColor(0x0D, 0x25, 0x3D)        # primary body copy
SLATE = RGBColor(0x5A, 0x6B, 0x82)      # secondary unit / caption metadata
CANVAS = RGBColor(0xF6, 0xF9, 0xFC)     # porcelain schematic canvas
CARD = RGBColor(0xFF, 0xFF, 0xFF)       # pure card surface
LINE = RGBColor(0xDC, 0xE4, 0xEE)       # hairline border
TEAL = RGBColor(0x0D, 0x94, 0x88)       # stable / verified / winning RF
TEAL_TINT = RGBColor(0xE6, 0xF6, 0xF3)
TEAL_DARK = RGBColor(0x0B, 0x6E, 0x63)
CRIMSON = RGBColor(0xD9, 0x48, 0x3B)    # unstable / leakage / overfitting
CRIMSON_TINT = RGBColor(0xFD, 0xF0, 0xEE)
INDIGO = RGBColor(0x3B, 0x5B, 0xDB)     # Java / Weka architecture, filters, seqmine
INDIGO_TINT = RGBColor(0xED, 0xF2, 0xFF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HERO_CARD = RGBColor(0x10, 0x27, 0x40)
HERO_LINE = RGBColor(0x1E, 0x3A, 0x5F)
HERO_TEXT = RGBColor(0xA9, 0xBD, 0xD4)

FONT = "Segoe UI"
FONT_SB = "Segoe UI Semibold"
MONO = "Consolas"

SW, SH = 13.333, 7.5
MX = 0.45                    # side margin
CW = SW - 2 * MX             # 12.433 content width
TOP, BOT = 1.15, 6.85        # content band
CH = BOT - TOP               # 5.70
GAP = 0.22
BAR_H = 0.92

PRESENTERS = {1: "Huỳnh Quốc An", 2: "Huỳnh Quốc An", 3: "Huỳnh Quốc An", 4: "Huỳnh Quốc An",
              5: "Bùi Tuấn Đạt", 6: "Bùi Tuấn Đạt", 7: "Bùi Tuấn Đạt", 8: "Bùi Tuấn Đạt",
              9: "Lê Hoàng Ngọc Triển", 10: "Lê Hoàng Ngọc Triển", 11: "Lê Hoàng Ngọc Triển", 12: "Lê Hoàng Ngọc Triển"}

MODULE_TAGS = {
    "Trịnh Đình Duy": "Lead Engineering · Weka/Java CLI & Pipeline (0 Slides)",
    "Huỳnh Quốc An": "Slides 01–04 · Domain, Data Audit & CLI Architecture",
    "Bùi Tuấn Đạt": "Slides 05–08 · Split, J48 Baseline & 18-Run Ablation",
    "Lê Hoàng Ngọc Triển": "Slides 09–12 · Clustering, SeqMine, Holdout & Demo",
}

PRESENTERS_14 = {
    1: "Huỳnh Quốc An", 2: "Huỳnh Quốc An", 3: "Huỳnh Quốc An", 4: "Huỳnh Quốc An", 5: "Huỳnh Quốc An",
    6: "Bùi Tuấn Đạt", 7: "Bùi Tuấn Đạt", 8: "Bùi Tuấn Đạt", 9: "Bùi Tuấn Đạt",
    10: "Lê Hoàng Ngọc Triển", 11: "Lê Hoàng Ngọc Triển", 12: "Lê Hoàng Ngọc Triển",
    13: "Lê Hoàng Ngọc Triển", 14: "Lê Hoàng Ngọc Triển",
}

MODULE_TAGS_14 = {
    "Trịnh Đình Duy": "Lead Engineering · Java/Weka CLI & Pipeline (0 Slides)",
    "Huỳnh Quốc An": "Slides 01–05 · Opening, Team, Physics, Audit & CLI",
    "Bùi Tuấn Đạt": "Slides 06–09 · Split, J48 Baseline, 18-Run Matrix & Wrapper",
    "Lê Hoàng Ngọc Triển": "Slides 10–14 · Clustering, SeqMine, Holdout, Demo & Q&A",
}

PRESENTERS_15 = {
    1: "Huỳnh Quốc An", 2: "Huỳnh Quốc An", 3: "Huỳnh Quốc An", 4: "Huỳnh Quốc An", 5: "Huỳnh Quốc An", 6: "Huỳnh Quốc An",
    7: "Bùi Tuấn Đạt", 8: "Bùi Tuấn Đạt", 9: "Bùi Tuấn Đạt", 10: "Bùi Tuấn Đạt",
    11: "Lê Hoàng Ngọc Triển", 12: "Lê Hoàng Ngọc Triển", 13: "Lê Hoàng Ngọc Triển",
    14: "Lê Hoàng Ngọc Triển", 15: "Lê Hoàng Ngọc Triển",
}

MODULE_TAGS_15 = {
    "Trịnh Đình Duy": "Lead Engineering · Java/Weka CLI & Pipeline (0 Slides)",
    "Huỳnh Quốc An": "Slides 01–06 · Welcome, Cover, Team, Physics, Audit & CLI",
    "Bùi Tuấn Đạt": "Slides 07–10 · Split, J48 Baseline, 18-Run Matrix & Wrapper",
    "Lê Hoàng Ngọc Triển": "Slides 11–15 · Clustering, SeqMine, Holdout, Demo & Q&A",
}

PRESENTERS_20 = {
    1: "Huỳnh Quốc An", 2: "Huỳnh Quốc An", 3: "Huỳnh Quốc An",
    4: "Huỳnh Quốc An", 5: "Huỳnh Quốc An", 6: "Huỳnh Quốc An", 7: "Huỳnh Quốc An",
    8: "Bùi Tuấn Đạt", 9: "Bùi Tuấn Đạt", 10: "Bùi Tuấn Đạt",
    11: "Bùi Tuấn Đạt", 12: "Bùi Tuấn Đạt", 13: "Bùi Tuấn Đạt", 14: "Bùi Tuấn Đạt",
    15: "Lê Hoàng Ngọc Triển", 16: "Lê Hoàng Ngọc Triển", 17: "Lê Hoàng Ngọc Triển",
    18: "Lê Hoàng Ngọc Triển", 19: "Lê Hoàng Ngọc Triển", 20: "Lê Hoàng Ngọc Triển",
}

MODULE_TAGS_20 = {
    "Trịnh Đình Duy": "Lead Engineering · Java/Weka CLI & Pipeline (0 Slides)",
    "Huỳnh Quốc An": "Slides 01–07 · Welcome, Cover, Team, Physics, Audit, CLI & Split",
    "Bùi Tuấn Đạt": "Slides 08–14 · ZeroR & J48, NaiveBayes, SMO, IBk K=5, RF, 18 Runs & Wrapper",
    "Lê Hoàng Ngọc Triển": "Slides 15–20 · SimpleKMeans, SeqMine, Holdout, Pareto, Demo & Q&A",
}


def num(x, nd=2):
    """Round-half-up so 97.625 -> 97.63 and 0.625 -> 0.63 (matches the verified report)."""
    return str(Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def pc(x, nd=2):
    return num(x, nd) + "%"


def slide_facts(d, rep):
    """Every number on every slide, traced to a verified Phase A artifact."""
    eda, ev, tr, pr = d["eda"], d["eval"], d["train"], d["predict"]
    by = {(c["clf"], c["variant"]): c for c in d["matrix"]["cells"]}
    ho, hdt, hrf, seq, clu = d["holdout"], d["h_dt"], d["h_rf"], d["seq"], d["cluster"]
    split = gr.load_json(rep / "split_stats.json")
    variants = gr.load_json(rep / "feature_variants.json")
    log = (rep / "phase2_runs" / "train.stdout.log").read_text(encoding="utf-8", errors="replace")
    leaves = int(re.search(r"Number of Leaves\s*:\s*(\d+)", log).group(1))
    nodes = int(re.search(r"Size of the tree\s*:\s*(\d+)", log).group(1))

    cl = {(c["variant"], c["k"]): c for c in clu["clustering"]}
    aug_gain = max(a["accuracyPct"] - by[(a["clf"], a["variant"])]["accuracyPct"]
                   for a in clu["clusterAugmented"])
    aug_best = max(clu["clusterAugmented"],
                   key=lambda a: a["accuracyPct"] - by[(a["clf"], a["variant"])]["accuracyPct"])
    best_rule = max(seq["topRules"][:8], key=lambda r: r["holdout"]["lift"])
    hs = {m["name"]: m for m in ho["models"]}
    rf_nop = by[("rf", "no_p")]

    F = {}
    F["n"] = eda["raw_rows"]
    F["ncols"] = len(eda["raw_cols"])
    F["missing"] = sum(eda["missing_per_col"].values())
    F["dups"] = eda["duplicate_rows"]
    F["stable_n"] = eda["class_counts"]["stable"]
    F["unstable_n"] = eda["class_counts"]["unstable"]
    F["stable_pct"] = pc(100 * eda["class_counts"]["stable"] / eda["raw_rows"])
    F["unstable_pct"] = pc(100 * eda["class_counts"]["unstable"] / eda["raw_rows"])
    lc = eda["leak_check"]
    F["leak_pct"] = pc(100 * (lc["stable"]["false"] + lc["unstable"]["true"]) / eda["raw_rows"], 0)
    F["max_sum_p"] = f"{eda['power_balance_max_abs']:.2e}"
    F["max_corr"] = num(eda["max_abs_corr_between_features"], 4)
    F["zeror"] = pc(d["zeror"]["accuracyPct"])
    F["seed"] = split["seed"]
    F["train_rows"] = split["train"]["rows"]
    F["train_stable"] = split["train"]["stable"]
    F["train_unstable"] = split["train"]["unstable"]
    F["test_rows"] = split["test"]["rows"]
    F["test_stable"] = split["test"]["stable"]
    F["test_unstable"] = split["test"]["unstable"]
    F["n_full"] = variants["variants"]["full"]["n_features"]
    F["n_no_p1"] = variants["variants"]["no_p1"]["n_features"]
    F["n_no_p"] = variants["variants"]["no_p"]["n_features"]
    F["split_status"] = split["status"]["train"]

    F["j48_cv"] = pc(ev["accuracyPct"])
    F["j48_cv4"] = num(ev["accuracyPct"], 4)
    F["j48_kappa"] = num(ev["kappa"], 4)
    F["j48_cvms"] = ev["cvMs"]
    F["j48_ho"] = pc(pr["accuracyPct"])
    F["j48_ho_ok"] = round(pr["accuracyPct"] / 100 * pr["rows"])
    F["j48_resub"] = pc(tr["accuracyPct"])
    F["gap"] = num(tr["accuracyPct"] - ev["accuracyPct"])
    F["leaves"] = leaves
    F["nodes"] = nodes
    F["cm_dt"] = pr["confusionMatrix"]
    F["dt_st_recall"] = pc(100 * pr["perClass"]["stable"]["recall"])
    F["dt_un_recall"] = pc(100 * pr["perClass"]["unstable"]["recall"])

    F["rf_cv"] = pc(rf_nop["accuracyPct"])
    F["rf_cv4"] = num(rf_nop["accuracyPct"], 4)
    F["rf_ho"] = pc(rf_nop["holdoutAccuracyPct"])
    F["rf_ho_ok"] = round(rf_nop["holdoutAccuracyPct"] / 100 * F["test_rows"])
    F["rf_full_cv"] = pc(by[("rf", "full")]["accuracyPct"])
    F["rf_full_ho"] = pc(by[("rf", "full")]["holdoutAccuracyPct"])
    F["rf_gain"] = num(rf_nop["accuracyPct"] - by[("rf", "full")]["accuracyPct"])
    F["ibk_full"] = pc(by[("ibk_K5", "full")]["accuracyPct"])
    F["ibk_nop"] = pc(by[("ibk_K5", "no_p")]["accuracyPct"])
    F["ibk_ho_full"] = pc(by[("ibk_K5", "full")]["holdoutAccuracyPct"])
    F["ibk_ho_nop"] = pc(by[("ibk_K5", "no_p")]["holdoutAccuracyPct"])
    F["ibk_gain"] = num(by[("ibk_K5", "no_p")]["accuracyPct"] - by[("ibk_K5", "full")]["accuracyPct"])
    F["nb_nop"] = pc(by[("nb", "no_p")]["accuracyPct"])
    F["nb_nop_ho"] = pc(by[("nb", "no_p")]["holdoutAccuracyPct"])
    F["j48_nop"] = pc(by[("j48", "no_p")]["accuracyPct"])
    F["j48_nop_ho"] = pc(by[("j48", "no_p")]["holdoutAccuracyPct"])
    F["smo_cv"] = pc(by[("smo", "full")]["accuracyPct"])
    F["smo_ho"] = pc(by[("smo", "no_p")]["holdoutAccuracyPct"])
    F["n_runs"] = len(d["matrix"]["cells"])
    F["folds"] = d["matrix"]["protocol"]["folds"]
    F["cv_seed"] = d["matrix"]["protocol"]["seed"]

    F["dt_err"] = ho["errorReduction"]["DECISIONTREE_errors"]
    F["rf_err"] = ho["errorReduction"]["RANDOMFOREST_errors"]
    F["red"] = pc(ho["errorReduction"]["reductionPct"])
    F["red1"] = pc(ho["errorReduction"]["reductionPct"], 1)
    F["dt_err_pct"] = pc(100 * F["dt_err"] / F["test_rows"])
    F["rf_err_pct"] = pc(100 * F["rf_err"] / F["test_rows"])
    F["cm_rf"] = hrf["confusionMatrix"]
    F["dt"] = {"acc": pc(hdt["accuracyPct"]), "kappa": num(hdt["kappa"], 3),
               "mcc": num(gr.mcc(hdt["confusionMatrix"]), 3), "rmse": num(hdt["rmse"], 3),
               "sf1": num(hdt["perClass"]["stable"]["f1"], 3),
               "uf1": num(hdt["perClass"]["unstable"]["f1"], 3),
               "auc": num(hdt["weightedRocAuc"], 3),
               "srec": pc(100 * hdt["perClass"]["stable"]["recall"]),
               "urec": pc(100 * hdt["perClass"]["unstable"]["recall"])}
    F["rf"] = {"acc": pc(hrf["accuracyPct"]), "kappa": num(hrf["kappa"], 3),
               "mcc": num(gr.mcc(hrf["confusionMatrix"]), 3), "rmse": num(hrf["rmse"], 3),
               "sf1": num(hrf["perClass"]["stable"]["f1"], 3),
               "uf1": num(hrf["perClass"]["unstable"]["f1"], 3),
               "auc": num(hrf["weightedRocAuc"], 3),
               "srec": pc(100 * hrf["perClass"]["stable"]["recall"]),
               "urec": pc(100 * hrf["perClass"]["unstable"]["recall"])}

    F["k234"] = pc(100 * cl[("full", 2)]["purity"])
    F["k6"] = pc(100 * cl[("full", 6)]["purity"])
    F["nop_k4"] = pc(100 * cl[("no_p", 4)]["purity"])
    F["aug_gain"] = num(aug_gain)
    F["aug_best"] = pc(aug_best["accuracyPct"])
    F["patterns"] = seq["numClosedPatterns"]
    F["rules"] = seq["numRules"]
    F["seq_ms"] = seq["seqmineMs"]
    F["rule_pat"] = best_rule["pattern"].replace(" -> ", " → ")
    F["rule_conf"] = pc(100 * best_rule["holdout"]["confidence"])
    F["rule_lift"] = num(best_rule["holdout"]["lift"]) + "×"
    F["rule_hits"] = best_rule["holdout"]["hits"]
    F["top_rules"] = [{"pat": r["pattern"].replace(" -> ", " → "),
                       "conf": pc(100 * r["holdout"]["confidence"]),
                       "lift": num(r["holdout"]["lift"]) + "×",
                       "hits": r["holdout"]["hits"]} for r in seq["topRules"][:3]]

    rt = [("NaiveBayes", "nb", "NaiveBayes_no_p", "fastest CV"),
          ("J48", "j48", "J48_no_p", "cheap, overfits"),
          ("IBk K=5", "ibk_K5", "IBk_K5_no_p", "slow inference"),
          ("SMO", "smo", "SMO_no_p", "slow + weak"),
          ("RandomForest", "rf", "RANDOMFOREST", "accuracy / latency champion")]
    F["runtime"] = [{"name": n, "cv": f"{by[(c, 'no_p')]['cvMs']:,}",
                     "fit": f"{by[(c, 'no_p')]['fitMs']:,}",
                     "infer": f"{hs[h]['predictMs']:,}", "verdict": v} for n, c, h, v in rt]
    F["rf_fit_s"] = num(rf_nop["fitMs"] / 1000)
    F["rf_cv_s"] = num(rf_nop["cvMs"] / 1000, 1)
    F["ms1k_lo"] = num(rf_nop["predictMs"] / 2, 0)
    F["ms1k_hi"] = num(hs["RANDOMFOREST"]["predictMs"] / 2, 1)
    F["modes"] = ["preprocess", "train", "eval", "predict", "cluster", "seqmine"]
    F["weka"] = tr["weka"]
    F["boundary"] = F["rf_err_pct"]
    return F


def speaker_notes(F):
    """The 12 exact rehearsal scripts (4-4-4 English speaker split; Duy = non-presenting engineering lead)."""
    return [
        # 1 (An)
        "Good morning everyone. Our team — Trinh Dinh Duy, Huynh Quoc An, Bui Tuan Dat, and Le Hoang Ngoc Trien — "
        "built a Smart Grid Stability Prediction framework on UCI Dataset 471. Duy led the core Java and Weka engineering, "
        "while the three of us split the presentation evenly four slides each: I cover Slides 1 to 4 on domain physics, "
        "data audit, and CLI architecture; Dat covers Slides 5 to 8 on model ablation; and Trien closes Slides 9 to 12 "
        "with clustering, sequence mining, evaluation, and our live demo. On the right are our three headline results: "
        f"{F['rf_ho']} holdout accuracy ({F['rf_ho_ok']:,} of {F['test_rows']:,} unseen episodes), a {F['red']} error "
        f"reduction over baseline J48, and one modular Weka {F['weka']} Java CLI with {len(F['modes'])} subcommands.",
        # 2 (An)
        "Slide 2 frames the four-node Decentralized Smart Grid Control system: one central producer feeding three consumers. "
        "Each row records twelve operating parameters plus the binary stability label. Two physical details guide our modeling. "
        "First, g1 through g4 are economic price elasticity coefficients gamma in inverse seconds — how strongly participants "
        "adapt demand to price — and must never be called mechanical damping. When long reaction delays tau pair with steep "
        "price elasticity, control overshoots and the grid becomes unstable. Second, power conservation forces p1 + p2 + p3 + p4 = 0, "
        f"making p1 algebraically redundant. Across {F['n']:,} rows, {F['stable_pct']} are stable and {F['unstable_pct']} are unstable, "
        "so we track recall, kappa, MCC, and ROC AUC alongside accuracy.",
        # 3 (An)
        f"Step 1 audits the raw {F['n']:,} by {F['ncols']} table: {F['missing']} missing values, {F['dups']} duplicates, and all "
        "extreme values are legitimate uniform design points. However, we uncover two structural traps before splitting. "
        f"First, in Figure 1 on the left, stab > 0 matches unstable on {F['leak_pct']} of rows ({F['unstable_n']:,}/{F['unstable_n']:,} "
        f"unstable and {F['stable_n']:,}/{F['stable_n']:,} stable). Keeping stab would cause complete target leakage, so we drop it. "
        f"Second, on the right, pairwise correlations stay below {F['max_corr']}, hiding that |p1+p2+p3+p4| is at most {F['max_sum_p']} "
        f"(machine epsilon). After removing stab, we lock a seed-{F['seed']} stratified 80/20 split: {F['train_rows']:,} train "
        f"and {F['test_rows']:,} test rows.",
        # 4 (An -> Dat)
        f"Slide 4 shows how our single Java class, DmClassifier, enforces reproducibility across Weka {F['weka']}'s six modes: "
        f"{', '.join(F['modes'])}. Three engineering contracts protect every run. First, Path Agnosticism uses Java NIO Paths.get() "
        "so identical code runs with either relative or absolute paths from any folder. Second, our Fail-Fast Schema Guard "
        "serializes the trained classifier together with its header via SerializationHelper.writeAll; at predict time, "
        "equalHeadersMsg() catches column mismatches and aborts with exit code 2. Third, FixedSeedClassifier stops Weka's "
        "FilteredClassifier from overwriting random seeds, keeping -S 1 deterministic and logging every run to JSON. "
        "Next, Dat will present our ARFF split, J48 baseline, and 18-run optimization in Slides 5 to 8.",
        # 5 (Dat)
        "Thank you, An. I am Bui Tuan Dat, continuing on Slide 5. After dropping stab, we export clean 12-feature ARFF files and "
        f"lock a protected seed-{F['seed']} stratified 80/20 split: {F['train_rows']:,} training rows ({F['train_stable']:,} stable, "
        f"{F['train_unstable']:,} unstable) and {F['test_rows']:,} unseen test rows ({F['test_stable']:,}, {F['test_unstable']:,}). "
        "Across those exact same row indices, we create three paired feature variants: full (12), no_p1 (11), and no_p (8), "
        "so ablation isolates feature signal rather than split noise. Figure 3 on the right visually justifies testing p-removal: "
        "reaction times tau separate classes strongly and elasticity g moderately, whereas all four power injections p1..p4 overlap "
        "completely with near-zero target correlation (|r_pb| <= 0.023).",
        # 6 (Dat)
        f"Step 2 establishes an honest C4.5 baseline using J48 on all {F['n_full']} clean features. It scores {F['j48_cv4']}% under "
        f"{F['folds']}-fold cross-validation (kappa {F['j48_kappa']}) and {F['j48_ho']} on the holdout ({F['j48_ho_ok']:,} of "
        f"{F['test_rows']:,} correct), saved as the binary DECISIONTREE bundle. However, the left chart exposes classic overfitting: "
        f"to approximate curved physical boundaries with axis-aligned cuts, J48 grows {F['leaves']} leaves and {F['nodes']} nodes, "
        f"reaching {F['j48_resub']} on training data — an {F['gap']} percentage-point generalization gap. On the right confusion "
        f"matrix, minority stable recall reaches only {F['dt_st_recall']} (143 false alarms), directly motivating Step 3's pruning "
        "and ensemble upgrade.",
        # 7 (Dat)
        f"Slide 7 presents our pre-registered {F['n_runs']}-run ablation: six learners — RandomForest, IBk K=5, J48, J48 -M 10, "
        "NaiveBayes, and linear SMO — crossed with full, no_p1, and no_p under identical 10-fold CV (seed 1) and benchmarked against "
        f"ZeroR majority voting at {F['zeror']}. We locked our selection protocol before seeing results: highest CV accuracy first, "
        "then kappa, lower runtime, and fewer features. Reading the table on the right, SMO stalls around 81.3%, NaiveBayes hits "
        f"{F['nb_nop']}, J48 reaches {F['j48_nop']}, IBk jumps from {F['ibk_full']} to {F['ibk_nop']}, and RandomForest on no_p "
        f"wins Criterion 1 outright at {F['rf_cv']} CV and {F['rf_ho']} holdout ({F['rf_ho_ok']:,}/{F['test_rows']:,}).",
        # 8 (Dat -> Trien)
        "Why does pruning p1..p4 affect learners differently? First, IBk recovers +4.84 percentage points because four uninformative "
        "power axes inject noise into Euclidean distances; dropping them sharpens neighborhoods. Second, RandomForest gains +0.63 "
        "points in CV and +0.95 points on holdout because random splits stop wasting draws on p — an identical +0.95 point gain "
        "reproduced independently in scikit-learn. Third, linear SMO hits an ~81.3% ceiling across every subset because flat "
        "hyperplanes cannot separate coupled nonlinear tau-gamma interactions. On the right is our deployment blueprint: Remove(p1..p4) "
        "is embedded inside FilteredClassifier alongside FixedSeedRandomForest, so inference still accepts standard 12-feature ARFF "
        "files with fail-fast header safety. Over to Trien for Slides 9 through 12.",
        # 9 (Trien)
        "Thank you, Dat. I am Le Hoang Ngoc Trien, covering Slides 9 to 12. Slide 9 contrasts two unsupervised methods. On the left, "
        f"SimpleKMeans (seed 42) produces an honest negative control: purity on full stays pinned at {F['k234']} for K=2, 3, and 4 — "
        f"matching ZeroR — and AddCluster adds at most +{F['aug_gain']} pp to full RandomForest. Uniformly sampled inputs cannot be "
        "sliced by Euclidean spheres. On the right, seqmine honors the dataset truthfully: UCI 471 has no wall-clock timestamps, so "
        "we model each episode as a 4-step physical reaction cascade — Producer first, then Consumers sorted by ascending lag tau — "
        f"using train-locked Low/Med/High quantiles. In {F['seq_ms']} ms, seqmine extracts {F['patterns']} closed patterns and "
        f"{F['rules']} rules; fast, low-elasticity cascades reach {F['rule_conf']} holdout confidence and {F['rule_lift']} lift.",
        # 10 (Trien)
        f"Slide 10 compares Step-2 J48 against Step-3 RandomForest on the untouched {F['test_rows']:,}-row holdout. Total errors drop "
        f"from {F['dt_err']} ({F['dt_err_pct']}) down to {F['rf_err']} ({F['rf_err_pct']}) — a {F['red']} relative error reduction. "
        "Crucially, improvement holds across every calibration metric in the right-hand table rather than from threshold tuning: "
        f"minority stable recall climbs from {F['dt']['srec']} to {F['rf']['srec']} (+59 rescued stable episodes), Cohen's kappa and "
        f"Matthews MCC both rise from {F['dt']['kappa']} to {F['rf']['kappa']}, RMSE drops from {F['dt']['rmse']} to {F['rf']['rmse']}, "
        f"and weighted ROC AUC surges from {F['dt']['auc']} to {F['rf']['auc']}. Both stable and unstable F1 scores improve cleanly.",
        # 11 (Trien)
        "Accuracy alone is not enough — operational grids care about latency. Slide 11 maps 10-fold CV accuracy against log-scale "
        "runtime on no_p. NaiveBayes cross-validates fastest in 337 ms at lower accuracy. Lazy IBk fits in 4 ms by storing training "
        "rows, then pays a heavy 925 ms penalty per 2,000 queries scanning neighbors. Linear SMO spends 10.7 seconds only to trail "
        f"behind. RandomForest invests {F['rf_fit_s']} seconds for an offline fit ({F['rf_cv_s']} seconds CV), then scores 1,000 "
        f"episodes in roughly {F['ms1k_lo']} to {F['ms1k_hi']} ms once serialized — making it our accuracy-latency champion for "
        "SCADA screening, while reserving J48 only where explicit IF-THEN rules are mandatory.",
        # 12 (Trien)
        f"To conclude, our reproducible Java/Weka framework achieves {F['rf_ho']} holdout accuracy and cuts errors by {F['red1']} over "
        "J48. Algebraic Σp = 0 pruning, embedded FilteredClassifier schema safety, and 4-step seqmine cascades (2.46× lift) reinforce "
        "both accuracy and interpretability. We acknowledge three honest limits: UCI 471 is an idealized 4-node ODE simulation without "
        f"real timestamps or sensor noise, leaving a {F['boundary']} residual along the stab ≈ 0 boundary. Next work includes isotonic "
        "calibration with a reject band, gradient boosting, and real PMU/SCADA telemetry. I will now run our 60-second live CLI demo "
        "from submission/code using run.bat, predict, and seqmine. Thank you — we welcome your questions.",
    ]


def speaker_notes_14(F):
    """The 14 exact rehearsal scripts (Opening + Team Intro + 11 technical slides + Thank You & Q&A)."""
    base = speaker_notes(F)
    return [
        # 1 (Opening Cover - An)
        "Good morning everyone. Today our team presents a Smart Grid Stability Prediction Framework built on UCI Dataset 471 "
        "for IT160IU Principles of Data Mining. At a glance on the right: our pruned RandomForest achieves "
        f"{F['rf_ho']} unseen holdout accuracy ({F['rf_ho_ok']:,} of {F['test_rows']:,} episodes), cuts errors by "
        f"{F['red']} relative to our baseline J48 tree, and discovers {F['patterns']} closed reaction-cascade patterns with up to "
        f"{F['rule_lift']} holdout lift — all executed through one reproducible Java and Weka {F['weka']} CLI with {len(F['modes'])} modes.",
        # 2 (Team Intro & Roadmap - An)
        "Before diving into the physics, let us introduce our team and how we split today's 14-slide defense. "
        "Trinh Dinh Duy (ITDSIU24015) served as our Lead Engineer, building the core Java/Weka CLI architecture and the 18-run JSON "
        "experiment harness, and stands ready for deep technical support during Q&A. The three of us present in English: I am "
        "Huynh Quoc An (ITDSIU24001), covering Slides 1 to 5 on Opening, Team Roadmap, DSGC Physics, Data Audit, and CLI contracts; "
        "Bui Tuan Dat (ITDSIU24013) presents Act II in Slides 6 to 9 on the Seed-42 split, J48 baseline, and 18-run ablation; and "
        "Le Hoang Ngoc Trien (ITDSIU23025) closes Act III in Slides 10 to 14 with clustering, seqmine, holdout evaluation, live CLI demo, "
        "and Thank-You Q&A.",
        # 3 (Physics - An)
        base[1].replace("Slide 2 frames", "Slide 3 frames"),
        # 4 (Data Audit - An)
        base[2],
        # 5 (CLI Architecture - An -> Dat)
        base[3].replace("Slide 4 shows", "Slide 5 shows").replace("Slides 5 to 8.", "Slides 6 to 9."),
        # 6 (Protected Split - Dat)
        base[4].replace("on Slide 5.", "on Slide 6."),
        # 7 (J48 Baseline - Dat)
        base[5],
        # 8 (18-Run Matrix - Dat)
        base[6].replace("Slide 7 presents", "Slide 8 presents"),
        # 9 (Pruning & Wrapper - Dat -> Trien)
        base[7].replace("Slides 9 through 12.", "Slides 10 through 14."),
        # 10 (Clustering & SeqMine - Trien)
        base[8].replace("Slides 9 to 12. Slide 9 contrasts", "Slides 10 to 14. Slide 10 contrasts"),
        # 11 (Holdout Evaluation - Trien)
        base[9].replace("Slide 10 compares", "Slide 11 compares"),
        # 12 (Runtime Pareto - Trien)
        base[10].replace("Slide 11 maps", "Slide 12 maps"),
        # 13 (Takeaways, Boundaries & Live Demo - Trien)
        f"Slide 13 summarizes our verified findings, honest boundaries, and live CLI demo. Our reproducible Java/Weka framework achieves "
        f"{F['rf_ho']} holdout accuracy and cuts errors by {F['red1']} over J48, supported by algebraic sigma-p pruning, FilteredClassifier "
        f"header safety, and {F['rule_lift']} seqmine cascade lift. Honestly, UCI 471 is an idealized 4-node ODE simulation without wall-clock "
        f"timestamps or sensor noise, leaving a {F['boundary']} residual concentrated along the stab = 0 boundary. Next steps include probability "
        "calibration with a reject band, gradient boosting, and real PMU/SCADA telemetry. I will now run our 60-second live PowerShell demo "
        "using run.bat, predict, and seqmine.",
        # 14 (Thank You & Q&A - Trien)
        "Thank you for your attention. On behalf of Huynh Quoc An, Bui Tuan Dat, Trinh Dinh Duy, and myself, Le Hoang Ngoc Trien, "
        "we appreciate your time and feedback. Shown on screen are six ready defense topics — from algebraic sigma-p pruning and SMO's linear "
        "ceiling to fail-fast exit code 2, KMeans parity, lag-ordered seqmine cascades, and price elasticity gamma. We now welcome your questions.",
    ]


def speaker_notes_15(F):
    """The 15 exact rehearsal scripts (Welcome + Cover + Team Intro + 11 technical slides + Thank You & Q&A)."""
    s14 = speaker_notes_14(F)
    return [
        # 1 (Welcome - An)
        "Good morning Professor and classmates. Thank you for being here for our Fall 2026 IT160IU Principles of Data Mining "
        "presentation at International University — VNU-HCM. On behalf of Trinh Dinh Duy, Bui Tuan Dat, Le Hoang Ngoc Trien, and myself, "
        "Huynh Quoc An, we are excited to share our Smart Grid Stability Prediction Framework built on UCI Dataset 471 using a "
        f"reproducible Java and Weka {F['weka']} CLI.",
        # 2 (Opening Cover - An)
        s14[0],
        # 3 (Team Intro & Roadmap - An)
        "Before diving into the physics, let us introduce our team and 15-slide roadmap. "
        "Trinh Dinh Duy (ITDSIU24015) served as our Lead Engineer, building the core Java/Weka CLI architecture and the 18-run JSON "
        "experiment harness, and stands ready for deep technical support during Q&A. The three of us present in English: I am "
        "Huynh Quoc An (ITDSIU24001), covering Slides 1 to 6 on Welcome, Project Cover, Team Roadmap, DSGC Physics, Data Audit, and CLI; "
        "Bui Tuan Dat (ITDSIU24013) presents Act II in Slides 7 to 10 on the Seed-42 split, J48 baseline, and 18-run ablation; and "
        "Le Hoang Ngoc Trien (ITDSIU23025) closes Act III in Slides 11 to 15 with clustering, seqmine, holdout evaluation, live CLI demo, "
        "and Thank-You Q&A.",
        # 4 (Physics - An)
        s14[2].replace("Slide 3 frames", "Slide 4 frames"),
        # 5 (Data Audit - An)
        s14[3],
        # 6 (CLI Architecture - An -> Dat)
        s14[4].replace("Slide 5 shows", "Slide 6 shows").replace("Slides 6 to 9.", "Slides 7 to 10."),
        # 7 (Protected Split - Dat)
        s14[5].replace("on Slide 6.", "on Slide 7."),
        # 8 (J48 Baseline - Dat)
        s14[6],
        # 9 (18-Run Matrix - Dat)
        s14[7].replace("Slide 8 presents", "Slide 9 presents"),
        # 10 (Pruning & Wrapper - Dat -> Trien)
        s14[8].replace("Slides 10 through 14.", "Slides 11 through 15."),
        # 11 (Clustering & SeqMine - Trien)
        s14[9].replace("Slides 10 to 14. Slide 10 contrasts", "Slides 11 to 15. Slide 11 contrasts"),
        # 12 (Holdout Evaluation - Trien)
        s14[10].replace("Slide 11 compares", "Slide 12 compares"),
        # 13 (Runtime Pareto - Trien)
        s14[11].replace("Slide 12 maps", "Slide 13 maps"),
        # 14 (Takeaways, Boundaries & Live Demo - Trien)
        s14[12].replace("Slide 13 summarizes", "Slide 14 summarizes"),
        # 15 (Thank You & Q&A - Trien)
        s14[13],
    ]


def speaker_notes_20(F):
    """The 20 algorithm-by-algorithm rehearsal scripts (7-7-6 split; Duy = 0 slides)."""
    return [
        # 1 (Welcome / Greeting - An)
        "Good morning Professor and classmates. Welcome to our IT160IU Principles of Data Mining project presentation at HCMIU. "
        "My name is Huynh Quoc An, presenting alongside Bui Tuan Dat, Le Hoang Ngoc Trien, and our non-presenting Lead Engineer Trinh Dinh Duy on our Smart Grid Stability Prediction Framework. "
        "[VI cue: Chao co va ca lop; gioi thieu ten de tai Smart Grid Stability Prediction Framework va du 4 thanh vien nhom.]",
        # 2 (Opening Cover & KPIs - An)
        f"Slide 2 frames our project at a glance: {F['n']:,} grid episodes, a modular Java 17 and Weka {F['weka']} CLI with six subcommands, and a locked Seed-{F['seed']} 80/20 split. "
        f"Our best model reaches {F['rf_ho']} holdout accuracy ({F['rf_ho_ok']:,}/{F['test_rows']:,}), cutting holdout errors by {F['red']} compared with a standalone J48 tree while mining {F['patterns']} closed cascade patterns. "
        "[VI cue: Tom tat nhanh 3 con so chot: 92.75% holdout, giam 46.30% loi so voi J48, va ket hop tron ven 8 thuat toan.]",
        # 3 (Meet the Team & 7-7-6 Roadmap - An)
        "Slide 3 introduces our four-person engineering and presentation split. Trinh Dinh Duy (ITDSIU24015) architected our core Java/Weka CLI and 18-run harness (0 slides, live technical Q&A backup). "
        "The three of us divide all 20 slides in a clean 7-7-6 algorithm-by-algorithm arc: I present Slides 1 to 7 covering Welcome, Team, Domain Physics, Step 1 Audit, CLI, and Seed-42 Split; "
        "Dat presents Slides 8 to 14 covering all six supervised learners from ZeroR and J48 to Champion RandomForest; and Trien closes Slides 15 to 20 on KMeans, SeqMine, Holdout Evaluation, Pareto Latency, Demo, and Q&A. "
        "[VI cue: Gioi thieu tung thanh vien va vai tro: Duy lam Lead Engineering 0 slide ho tro ky thuat; An 01-07, Dat 08-14, Trien 15-20.]",
        # 4 (Physics - An)
        "Slide 4 frames the 4-node Decentralized Smart Grid Control system: one central producer P1 feeding three consumers C2 through C4. "
        "Each row records tau (reaction delay), p (nominal power with p1+p2+p3+p4 = 0), and g1..g4. Crucially, g1..g4 measure economic price elasticity gamma in inverse seconds — NEVER mechanical damping. "
        f"Across {F['n']:,} rows, {F['stable_pct']} are stable and {F['unstable_pct']} are unstable. "
        "[VI cue: Luoi 4 nut hinh sao; NHO KY g1..g4 la do nhay gia dien (price elasticity), CAM GOI la he so can co hoc.]",
        # 5 (Step 1 Audit - An)
        f"Step 1 audits the raw {F['n']:,} by {F['ncols']} CSV: 0 missing values, 0 duplicate rows, and legitimate uniform operating bounds. "
        f"However, Figure 1 catches 100% deterministic leakage in stab (stab > 0 matches unstable on all 10,000 rows), so we drop stab permanently. "
        f"Figure 2 reveals pairwise correlations stay below {F['max_corr']}, hiding exact power conservation |Sum p| <= {F['max_sum_p']} (SVD rank 3). "
        "[VI cue: Buoc 1 kiem toan: 0 thieu/trung, bat qua tang cot stab ro ri 100% nen vut han; phat hien Sum(p)=0 bang SVD rank 3.]",
        # 6 (Architecture - An)
        f"Slide 6 summarizes DmClassifier.java wrapping Weka {F['weka']} behind six subcommands: preprocess, train, eval, predict, cluster, and seqmine. "
        "Three contracts keep every experiment reproducible: Java NIO Paths.get() handles relative and absolute paths cleanly; [Classifier, Header] serialization with equalHeadersMsg() aborts schema drift at exit code 2; "
        "and FixedSeedClassifier locks -S 1 deterministically while writing JSON truth logs. "
        "[VI cue: 1 file Java DmClassifier 6 lenh; Paths.get chay moi thu muc; lech cot ngat code 2; FixedSeedClassifier giu cung seed.]",
        # 7 (Seed-42 Split - An -> Dat)
        "To close Act 1, Slide 7 locks our Seed-42 stratified 80/20 split: 8,000 train rows (2,896 stable / 5,104 unstable) and 2,000 untouched holdout rows (724 / 1,276). "
        "Over identical row indices, we build full (12 features), no_p1 (11), and no_p (8 features dropping p1..p4). Figure 3 shows tau separates classes strongly and g moderately, while p1..p4 overlap flatly (|r_pb| <= 0.023). "
        "Now Dat takes over Act 2 on Slides 8 to 14 to walk through every supervised algorithm from ZeroR and J48 to our champion RandomForest. "
        "[VI cue: Chia 80/20 seed 42 (8k train / 2k test); hinh 3 chung minh p1..p4 nhieu (|r_pb| <= 0.023) -> Trao mic cho Dat Slide 08-14.]",
        # 8 (ZeroR & J48 Baseline - Dat opens Act 2)
        f"Thank you, An. I am Bui Tuan Dat opening Act 2 on Slide 8 with our ZeroR floor ({F['zeror']} majority guessing) and Step 2 J48 (C4.5) baseline serialized as models/DECISIONTREE. "
        f"J48 achieves {F['j48_cv']} 10-fold CV and {F['j48_ho']} holdout (270 errors, [[581, 143], [127, 1149]]), but Figure 4A shows it staircases curved boundaries into {F['leaves']} leaves, "
        f"hitting {F['j48_resub']} on train — an overfit gap of {F['gap']} percentage points with only {F['dt']['srec']} stable recall. "
        "[VI cue: Dat mo dau Slide 08: ZeroR doan mo 63.80%; J48 moc 367 la bi hoc vet (97.63% train tut con 86.11% CV / 86.50% HO).]",
        # 9 (NaiveBayes - Dat)
        f"Slide 9 evaluates NaiveBayes using Bayes' rule with univariate Gaussian class likelihoods. NaiveBayes runs 10-fold CV fastest of all six learners in 337 ms (8 ms fit), "
        f"scoring {F['nb_nop']} CV and {F['nb_nop_ho']} holdout on no_p. However, because conditional independence ignores coupled tau-gamma interactions, stable recall drops to 67.27% (320 errors). "
        "[VI cue: NaiveBayes chay CV nhanh nhat 337 ms nhung gia dinh doc lap khong bat duoc tuong tac cheo tau-gamma, dat 84.00% HO.]",
        # 10 (SMO - Dat)
        f"Slide 10 tests Weka SMO, a linear support vector machine optimizing a flat max-margin hyperplane. Notice the flat diagnostic plateau in Figure 4C: CV accuracy stays frozen at ~81.3% across full, no_p1, and no_p "
        f"({F['smo_ho']} holdout, 355 errors) while costing 10.7 to 20.4 seconds in CV. That proves the stability manifold is fundamentally curved, so linear models cannot solve it. "
        "[VI cue: SMO tuyen tinh dung yen o ~81.3% tren ca 3 bo cot va chay cham 10.7-20.4s -> chung minh ranh gioi bai toan la phi tuyen.]",
        # 11 (IBk K=5 - Dat)
        f"Slide 11 highlights IBk with K = 5 nearest neighbors. Because lazy k-NN relies directly on Euclidean distance across every axis, keeping 4 uninformative p columns dilutes distances; dropping p1..p4 jumps CV by +{F['ibk_gain']} pp "
        f"from {F['ibk_full']} to {F['ibk_nop']} ({F['ibk_ho_nop']} holdout). Yet lazy lookup incurs a 925 ms batch query tax at test time despite 4 ms training. "
        "[VI cue: IBk K=5 nhay manh nhat +4.84 diem % (84.39 -> 89.23%) nho bo 4 truc nhieu p lam sach khoang cach Euclid, nhung doan cham nhat 925 ms.]",
        # 12 (RandomForest - Dat)
        f"Slide 12 presents our champion algorithm: RandomForest with 100 bootstrap trees (-I 100 -S 1) and random feature-subspace splits (mtry) over the 8 pruned (tau, gamma) features. "
        f"Pruning p stops trees from wasting a third of node draws on noise, lifting CV to {F['rf_cv']} and unseen holdout to {F['rf_ho']} ({F['rf_ho_ok']:,}/{F['test_rows']:,}, ROC AUC {F['rf']['auc']}), with an identical +0.95 pp lift confirmed independently in scikit-learn. "
        "[VI cue: RandomForest 100 cay giam phuong sai J48 va tranh boc cot rac p -> vo dich 92.14% CV / 92.75% HO, khop tang +0.95 pp tren ca sklearn.]",
        # 13 (18-Run Matrix - Dat)
        f"Slide 13 pulls all {F['n_runs']} pre-registered experiments together (6 learners x 3 feature subsets under identical 10-fold CV seed 1). Governed strictly by Criterion 1 (highest CV accuracy) locked before seeing results, "
        f"RandomForest no_p leads cleanly at {F['rf_cv']} CV and {F['rf_ho']} holdout with zero post-hoc tuning tricks. "
        "[VI cue: Tong ket ma tran 18 lan chay theo tieu chi khoa truoc: RandomForest no_p dung dau bang ca CV (92.14%) lan Holdout (92.75%).]",
        # 14 (Pruning Mechanisms & Wrapper - Dat -> Trien)
        "Slide 14 explains why all learners react differently to pruning p1..p4: IBk recovers Euclidean distance (+4.84 pp), RandomForest focuses subspace splits (+0.63 pp CV / +0.95 pp HO), while linear SMO remains flat at ~81.3%. "
        "On the right, embedding Remove(p1..p4) inside FilteredClassifier alongside FixedSeedClassifier lets models/RANDOMFOREST ingest native 12-feature ARFF files safely with fail-fast schema validation. Over to Trien for Slides 15 to 20. "
        "[VI cue: Giai thich co che 3 phan ung khac nhau + so do bo loc Remove nam SAN trong RandomForest nhan file 12 cot -> Trao mic cho Trien Slide 15-20.]",
        # 15 (SimpleKMeans - Trien)
        f"Thank you, Dat. I am Le Hoang Ngoc Trien closing Act 3 on Slides 15 to 20. Slide 15 reports our unsupervised SimpleKMeans (seed 42) control: on full K=2, 3, and 4, cluster purity sits pinned at {F['k234']} — equal to ZeroR majority guessing — "
        f"because uniformly sampled 8D inputs have no separated clusters. Even feeding cluster IDs into RandomForest via AddCluster gains at most +{F['aug_gain']} pp ({F['aug_best']}), still behind pruned RF ({F['rf_cv']}). "
        "[VI cue: Trien mo dau Slide 15: SimpleKMeans do trung thuc duoi ZeroR (63.80%) vi du lieu rai deu 8 chieu, ghep AddCluster chi nhich +0.24 pp.]",
        # 16 (SeqMine - Trien)
        f"Slide 16 satisfies the assignment's Overview requirement for sequence mining honestly without fabricating timestamps. Each row maps to a 4-step physical reaction cascade — Producer first, then Consumers sorted by ascending delay tau — "
        f"discretized with train-only Low/Med/High tertile bins. In {F['seq_ms']} ms, our Java SeqMiner finds {F['patterns']} closed patterns and {F['rules']} rules; fast, price-inelastic cascades hit {F['rule_conf']} holdout confidence and {F['rule_lift']} lift. "
        "[VI cue: SeqMine dap ung yeu cau Overview ma KHONG bia gio gia: xep theo thu tu phan ung tau tang dan, dat Lift 2.46x (88.97% conf) tren Holdout.]",
        # 17 (Holdout Head-to-Head - Trien)
        f"Slide 17 puts DECISIONTREE (Step 2) head-to-head against RANDOMFOREST (Step 3) on all {F['test_rows']:,} unseen holdout episodes. Total errors drop from {F['dt_err']} to {F['rf_err']} (-{F['red']}), "
        f"minority stable recall rises from {F['dt']['srec']} to {F['rf']['srec']} (+59 saved stable cases), kappa/MCC climb +0.136 to {F['rf']['kappa']}, RMSE drops to {F['rf']['rmse']}, and weighted ROC AUC reaches {F['rf']['auc']}. "
        "[VI cue: Doi dau Holdout 2,000 ca: loi giam 46.30% (270 -> 145), bat dung ca on dinh tang len 88.40%, AUC dat 0.984.]",
        # 18 (Pareto Latency - Trien)
        f"Slide 18 follows Step 4's runtime rubric by mapping accuracy against log10 CV latency and batch prediction speed on no_p. NaiveBayes runs CV in 337 ms at lower accuracy; IBk takes 4 ms fit but pays 925 ms per 2,000 queries; "
        f"SMO burns 10.7s only to lag at 81.26%. RandomForest pays {F['rf_fit_s']} s once offline, then scores 2,000 rows in ~70-199 ms — champion for SCADA/EMS centers, while J48 stays useful where edge relays need explicit IF-THEN rules. "
        "[VI cue: Bieu do Pareto toc do: RF train offline 1.87s, doan 2,000 ca chi ~70-199 ms -> chot dung SCADA; J48 danh cho ro-le bien.]",
        # 19 (Takeaways, Boundaries & Live Demo - Trien)
        f"Slide 19 recaps our three verified pillars ({F['rf_ho']} holdout, FilteredClassifier schema safety, and 2.46x seqmine lift) alongside honest limits: synthetic 4-node ODEs without clock timestamps or PMU noise, plus {F['boundary']} boundary error near stab = 0. "
        "On the right is verified live PowerShell output from submission/code demonstrating 1,855/2,000 (92.75%) holdout accuracy in 70 ms predict time across absolute paths. Let us run the live demo. "
        "[VI cue: Tong ket 3 diem chinh + neu trung thuc 3 gioi han + chieu man hinh PowerShell demo that 92.75% (70 ms predict).]",
        # 20 (Thank You & Q&A - Trien)
        "Thank you for listening! On screen are six ready defense topics covering all eight algorithms and our engineering safeguards, along with full credits for Huynh Quoc An (Slides 1-7), Bui Tuan Dat (Slides 8-14), "
        "Le Hoang Ngoc Trien (Slides 15-20), and non-presenting Lead Engineer Trinh Dinh Duy. We welcome your questions! "
        "[VI cue: Cam on co & lop; san sang tra loi 6 nhom cau hoi ve tat ca 8 thuat toan va Duy ho tro ky thuat khi can.]",
    ]


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------
def new_slide(prs, dark=False):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = MIDNIGHT if dark else CANVAS
    if not dark:
        _apply_canvas(s)
    return s


_CANVAS_TMP = None
_CANVAS_PNG = None


def canvas_texture():
    """24px coordinate dot grid: rgba(13,37,61,0.045) 1px dots over #F6F9FC."""
    global _CANVAS_TMP, _CANVAS_PNG
    if _CANVAS_PNG is None:
        _CANVAS_TMP = tempfile.TemporaryDirectory(prefix="dm_canvas_")
        p = pathlib.Path(_CANVAS_TMP.name) / "canvas_dotgrid.png"
        im = Image.new("RGB", (1280, 720), (0xF6, 0xF9, 0xFC))
        dr = ImageDraw.Draw(im)
        for y in range(0, 720, 24):
            for x in range(0, 1280, 24):
                dr.ellipse([x, y, x + 1, y + 1], fill=(0xEC, 0xEF, 0xF3))
        im.save(p)
        _CANVAS_PNG = p
    return _CANVAS_PNG


def _apply_canvas(s):
    """Picture background so the PPTX carries the same schematic texture as the HTML."""
    _, rId = s.part.get_or_add_image_part(str(canvas_texture()))
    bg = s._element.cSld.find(qn("p:bg"))
    for ch in list(bg):
        bg.remove(ch)
    bgPr = bg.makeelement(qn("p:bgPr"), {})
    bf = bgPr.makeelement(qn("a:blipFill"), {"dpi": "0", "rotWithShape": "1"})
    bf.append(bf.makeelement(qn("a:blip"), {qn("r:embed"): rId}))
    st = bf.makeelement(qn("a:stretch"), {})
    st.append(st.makeelement(qn("a:fillRect"), {}))
    bf.append(st)
    bgPr.append(bf)
    bgPr.append(bgPr.makeelement(qn("a:effectLst"), {}))
    bg.append(bgPr)


def soft_shadow(sh):
    """0 2px 10px rgba(13,37,61,0.04) — the card shadow of the design system."""
    spPr = sh._element.spPr
    for tag in ("a:effectLst", "a:effectDag"):
        for e in spPr.findall(qn(tag)):
            spPr.remove(e)
    eff = spPr.makeelement(qn("a:effectLst"), {})
    shdw = eff.makeelement(qn("a:outerShdw"), {
        "blurRad": "95250", "dist": "19050", "dir": "5400000",
        "rotWithShape": "0"})
    clr = shdw.makeelement(qn("a:srgbClr"), {"val": "0D253D"})
    alpha = clr.makeelement(qn("a:alpha"), {"val": "4000"})
    clr.append(alpha)
    shdw.append(clr)
    eff.append(shdw)
    spPr.append(eff)


def rect(s, x, y, w, h, color, line=None, name=None, lw=0.75):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    sh.shadow.inherit = False
    if name:
        sh.name = name
    return sh


def rrect(s, x, y, w, h, color, line=None, radius=0.10, name=None, shadow=False, lw=0.75):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    try:
        sh.adjustments[0] = max(0.0, min(0.5, radius / min(w, h)))
    except (IndexError, ValueError):
        pass
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    sh.shadow.inherit = False
    if shadow:
        soft_shadow(sh)
    if name:
        sh.name = name
    return sh


def card(s, x, y, w, h, name=None, fill=CARD, line=LINE):
    return rrect(s, x, y, w, h, fill, line=line, radius=0.10, name=name, shadow=True)


def oval(s, x, y, w, h, fill, line=None, name=None, lw=1.0):
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    sh.shadow.inherit = False
    if name:
        sh.name = name
    return sh


def edge(s, x1, y1, x2, y2, color=LINE, lw=1.25, name=None):
    cn = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    cn.line.color.rgb = color
    cn.line.width = Pt(lw)
    cn.shadow.inherit = False
    if name:
        cn.name = name
    return cn


def tb(s, x, y, w, h, anchor=MSO_ANCHOR.TOP, name=None, margin=0.02):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    if name:
        box.name = name
    return tf


def para(tf, text, size=13, color=INK, bold=False, align=PP_ALIGN.LEFT, space_after=4,
         first=False, font=FONT, italic=False, spacing=1.0, space_before=0):
    # Semibold is its own weight: asking for bold on top of it synthesizes a heavier,
    # wider face that overruns the title box.
    if font == FONT_SB:
        bold = False
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    p.space_before = Pt(space_before)
    p.line_spacing = spacing
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.name = font
    r.font.color.rgb = color
    r.font.bold = bold
    r.font.italic = italic
    return p


def shape_text(sh, lines, anchor=MSO_ANCHOR.MIDDLE, margin=0.08):
    """lines = [(text, size, color, bold, font, align, space_after), ...]"""
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for i, ln in enumerate(lines):
        text, size, color, bold, font, align, sa = ln
        para(tf, text, size=size, color=color, bold=bold, font=font, align=align,
             space_after=sa, first=(i == 0), spacing=1.0)
    return tf


def C(text, size, color=INK, bold=False, font=FONT, align=PP_ALIGN.LEFT, sa=4):
    return (text, size, color, bold, font, align, sa)


def card_title(s, x, y, w, text, color=TEAL_DARK, size=11.5, name=None):
    tf = tb(s, x, y, w, 0.30, name=name)
    para(tf, text.upper(), size=size, color=color, bold=True, font=FONT_SB, first=True, space_after=0)
    return tf


def chip(s, x, y, w, h, text, fill=TEAL, color=WHITE, size=11, font=FONT_SB, name=None,
         line=None, radius=0.09):
    sh = rrect(s, x, y, w, h, fill, line=line, radius=radius, name=name)
    shape_text(sh, [C(text, size, color, True, font, PP_ALIGN.CENTER, 0)], margin=0.05)
    return sh


def header(s, idx, title, subtitle=None):
    rect(s, 0, 0, SW, BAR_H, MIDNIGHT, name="topbar")
    rect(s, 0, BAR_H, SW, 0.035, TEAL, name="topbar_accent")
    tf = tb(s, MX, 0.10, 9.45, 0.74, anchor=MSO_ANCHOR.MIDDLE, name="slide_title")
    para(tf, title, size=23, color=WHITE, bold=True, font=FONT_SB, first=True, space_after=1, spacing=1.0)
    if subtitle:
        para(tf, subtitle, size=10.5, color=HERO_TEXT, space_after=0, spacing=1.0)
    chip(s, 10.13, 0.24, 2.75, 0.44, PRESENTERS[idx], fill=TEAL, size=11.5, name="presenter_chip")


def footer(s, idx, dark=False):
    rule = HERO_LINE if dark else LINE
    txt = HERO_TEXT if dark else SLATE
    rect(s, MX, 7.03, CW, 0.012, rule, name="footer_rule")
    tf = tb(s, MX, 7.07, 8.6, 0.33, name="footer_left")
    para(tf, f"IT160IU · Principles of Data Mining · Fall 2026 · HCMIU   |   Slide {idx}/12",
         size=9.5, color=txt, font=MONO, first=True, space_after=0)
    tf2 = tb(s, 9.10, 7.07, 3.783, 0.33, name="footer_right")
    para(tf2, PRESENTERS[idx], size=9.5, color=TEAL, bold=True, font=FONT_SB,
         align=PP_ALIGN.RIGHT, first=True, space_after=0)


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def fit_fig(path, max_w, max_h):
    im = Image.open(path)
    ar = im.size[1] / im.size[0]
    w = max_w
    h = w * ar
    if h > max_h:
        h = max_h
        w = h / ar
    return w, h


def add_fig(s, path, x, y, max_w, max_h, name=None):
    """Fit inside (max_w, max_h), centred horizontally. Returns (x, y, w, h)."""
    w, h = fit_fig(path, max_w, max_h)
    px = x + (max_w - w) / 2
    pic = s.shapes.add_picture(str(path), Inches(px), Inches(y), Inches(w), Inches(h))
    pic.name = name or pathlib.Path(path).stem
    return px, y, w, h


def caption(s, x, y, w, text, size=9.5, h=0.42, color=SLATE, name=None):
    tf = tb(s, x, y, w, h, name=name)
    para(tf, text, size=size, color=color, italic=True, first=True, space_after=0, spacing=1.0)
    return tf


def cell_borders(cell, hexval="DCE4EE", w_pt=0.75):
    """Hairline 1px #DCE4EE cell borders (design system), inserted before the fill."""
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnB", "a:lnT", "a:lnR", "a:lnL"):
        for e in tcPr.findall(qn(tag)):
            tcPr.remove(e)
        ln = tcPr.makeelement(qn(tag), {"w": str(int(w_pt * 12700)), "cap": "flat",
                                        "cmpd": "sng", "algn": "ctr"})
        sf = ln.makeelement(qn("a:solidFill"), {})
        sf.append(sf.makeelement(qn("a:srgbClr"), {"val": hexval}))
        ln.append(sf)
        tcPr.insert(0, ln)


def plain_table_style(gt):
    """No Style / No Grid so the theme cannot repaint our explicit fills and hairlines."""
    tblPr = gt._tbl.find(qn("a:tblPr"))
    for e in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(e)
    e = tblPr.makeelement(qn("a:tableStyleId"), {})
    e.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    tblPr.append(e)


def colw(total, parts):
    """Column widths that sum exactly to the table width (no drift)."""
    ssum = sum(parts)
    return [total * p / ssum for p in parts]


def make_table(s, data, x, y, w, col_w, row_h=0.46, font_size=11, mono_cols=(),
               highlight=None, left_cols=(0,), header=True, name=None, head_size=None):
    rows, cols = len(data), len(data[0])
    gf = s.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(row_h * rows))
    if name:
        gf.name = name
    gt = gf.table
    gt.first_row = header
    gt.horz_banding = False
    plain_table_style(gt)
    for c, cw in enumerate(col_w):
        gt.columns[c].width = Inches(cw)
    highlight = highlight or {}
    for r in range(rows):
        gt.rows[r].height = Inches(row_h)
        for c in range(cols):
            cell = gt.cell(r, c)
            cell_borders(cell)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.07)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c in left_cols else PP_ALIGN.CENTER
            p.line_spacing = 1.0
            run = p.add_run()
            run.text = str(data[r][c])
            is_head = header and r == 0
            is_mono = c in mono_cols and not is_head
            run.font.name = MONO if is_mono else (FONT_SB if is_head else FONT)
            run.font.size = Pt((head_size or font_size) if is_head else font_size)
            if is_head:
                cell.fill.solid()
                cell.fill.fore_color.rgb = MIDNIGHT
                run.font.color.rgb = WHITE
                run.font.bold = False
            else:
                cell.fill.solid()
                if r in highlight:
                    fill, fcolor = highlight[r]
                    cell.fill.fore_color.rgb = fill
                    run.font.bold = True
                    run.font.color.rgb = fcolor
                else:
                    cell.fill.fore_color.rgb = CARD if r % 2 else CANVAS
                    run.font.color.rgb = INK
    return gt


def kpi(s, x, y, w, h, value, label, sub=None, accent=TEAL, name=None, vsize=21):
    card(s, x, y, w, h, name=name)
    rect(s, x + 0.001, y + 0.001, w - 0.002, 0.055, accent, name=(name or "kpi") + "_accent")
    tf = tb(s, x + 0.10, y + 0.13, w - 0.20, h - 0.20, anchor=MSO_ANCHOR.MIDDLE,
            name=(name or "kpi") + "_text")
    para(tf, value, size=vsize, color=INK, bold=True, font=MONO, first=True,
         space_after=2, align=PP_ALIGN.CENTER, spacing=1.0)
    para(tf, label, size=9.5, color=SLATE, align=PP_ALIGN.CENTER, space_after=0,
         font=FONT_SB, spacing=1.0)
    if sub:
        para(tf, sub, size=9, color=accent, align=PP_ALIGN.CENTER, space_after=0,
             font=MONO, spacing=1.0)


def pill(s, x, y, w, h, value, label, accent=TEAL, tint=TEAL_TINT, name=None):
    sh = rrect(s, x, y, w, h, tint, line=LINE, radius=0.09, name=name)
    shape_text(sh, [C(value, 16, accent, True, MONO, PP_ALIGN.CENTER, 1),
                    C(label, 8.8, SLATE, False, FONT, PP_ALIGN.CENTER, 0)], margin=0.06)
    return sh


def hbar(s, x, y, w, h, label, value_pct, display, color, tint, name=None):
    tf = tb(s, x, y, w, 0.24, name=(name or "bar") + "_label")
    para(tf, label, size=10.5, color=INK, bold=True, font=FONT_SB, first=True, space_after=0)
    tfv = tb(s, x + w - 1.30, y, 1.30, 0.24, name=(name or "bar") + "_value")
    para(tfv, display, size=11.5, color=color, bold=True, font=MONO,
         align=PP_ALIGN.RIGHT, first=True, space_after=0)
    rect(s, x, y + 0.28, w, h, tint, name=(name or "bar") + "_track")
    rect(s, x, y + 0.28, max(0.05, w * value_pct / 100.0), h, color,
         name=(name or "bar") + "_fill")


def split_cols(frac, gap=GAP):
    lw = (CW - gap) * frac
    rw = (CW - gap) * (1 - frac)
    return MX, lw, MX + lw + gap, rw


def star_diagram(s, cx, cy, scale=1.0, dark=False, prefix="star", dx=None, dy=None, dy2=None):
    """4-node star: producer centre + 3 consumers. Shapes named <prefix>_edge* / _node*."""
    node_c = HERO_CARD if dark else INDIGO_TINT
    node_l = HERO_LINE if dark else INDIGO
    prod_c = MIDNIGHT if not dark else TEAL_DARK
    txt_c = HERO_TEXT if dark else INK
    line_c = HERO_LINE if dark else LINE
    r_p = 0.55 * scale
    r_c = 0.45 * scale
    dx = 1.81 * scale if dx is None else dx
    dy = 1.15 * scale if dy is None else dy
    dy2 = 1.55 * scale if dy2 is None else dy2
    cons = [(cx - dx, cy - dy), (cx + dx, cy - dy), (cx, cy + dy2)]
    for i, (nx, ny) in enumerate(cons, 2):
        edge(s, cx, cy, nx, ny, color=line_c, lw=1.5, name=f"{prefix}_edge{i}")
    for i, (nx, ny) in enumerate(cons, 2):
        sh = oval(s, nx - r_c, ny - r_c, 2 * r_c, 2 * r_c, node_c, line=node_l,
                  name=f"{prefix}_node{i}", lw=1.25)
        shape_text(sh, [C(str(i), 17 * scale, txt_c, True, MONO, PP_ALIGN.CENTER, 0)], margin=0.02)
    sh = oval(s, cx - r_p, cy - r_p, 2 * r_p, 2 * r_p, prod_c, line=None,
              name=f"{prefix}_node1")
    shape_text(sh, [C("1", 21 * scale, WHITE, True, MONO, PP_ALIGN.CENTER, 0)], margin=0.02)


# ---------------------------------------------------------------------------
# The 12 slides
# ---------------------------------------------------------------------------
def build(prs, F, figs):
    notes_all = speaker_notes(F)
    roster = gr.ROSTER

    # ---------------- 1 · Title hero (An) ----------------
    s = new_slide(prs, dark=True)
    rect(s, 0, 0, SW, SH, MIDNIGHT, name="hero_bg")
    rect(s, 0, 0, 0.14, SH, TEAL, name="hero_accent")
    lx, lw = 0.55, 7.55
    rx, rw = 8.45, 4.433
    badge = rrect(s, lx, 0.52, lw, 0.44, HERO_CARD, line=HERO_LINE, radius=0.09, name="course_badge")
    shape_text(badge, [C("IT160IU · Principles of Data Mining · Fall 2026 · HCMIU", 11.5,
                         TEAL, True, FONT_SB, PP_ALIGN.LEFT, 0)], margin=0.16)
    tf = tb(s, lx, 1.14, lw, 1.50, name="hero_title")
    para(tf, "Smart Grid Stability Prediction Framework", size=34, color=WHITE, bold=True,
         font=FONT_SB, first=True, space_after=0, spacing=1.02)
    tf = tb(s, lx, 2.70, lw, 0.62, name="hero_subtitle")
    para(tf, "Leakage-Safe Weka / Java Pipeline · UCI Dataset 471 (DSGC)", size=14.5,
         color=HERO_TEXT, first=True, space_after=0, spacing=1.05)
    cw_, chh, gx, gy = 3.665, 1.06, 0.22, 0.20
    for i, (nm, sid) in enumerate(roster):
        cx = lx + (i % 2) * (cw_ + gx)
        cy = 3.52 + (i // 2) * (chh + gy)
        card(s, cx, cy, cw_, chh, name=f"roster_{i}", fill=HERO_CARD, line=HERO_LINE)
        t = tb(s, cx + 0.16, cy + 0.10, cw_ - 0.32, chh - 0.20, anchor=MSO_ANCHOR.MIDDLE,
               name=f"roster_{i}_text")
        para(t, nm, size=14, color=WHITE, bold=True, font=FONT_SB, first=True, space_after=2, spacing=1.0)
        para(t, sid, size=11, color=TEAL, font=MONO, space_after=2, spacing=1.0)
        para(t, MODULE_TAGS[nm], size=9, color=HERO_TEXT, space_after=0, spacing=1.0)
    tf = tb(s, lx, 6.06, lw, 0.34, name="hero_split")
    para(tf, "Equal split · An 1–3 · Đạt 4–6 · Triển 7–9 · Duy 10–12", size=11,
         color=HERO_TEXT, font=FONT_SB, first=True, space_after=0)
    tf = tb(s, lx, 6.44, lw, 0.40, name="hero_trace")
    para(tf, f"Every metric traced to a verified JSON run artifact · Weka {F['weka']} · seed {F['seed']}",
         size=9.5, color=SLATE, font=MONO, first=True, space_after=0)
    star_diagram(s, rx + rw / 2, 1.55, scale=0.70, dark=True, prefix="watermark")
    heroes = [(F["rf_ho"], "Unseen Holdout", f"[{F['rf_ho_ok']:,} / {F['test_rows']:,}]", TEAL),
              ("-" + F["red"], "Error Reduction vs J48", f"[{F['dt_err']} → {F['rf_err']}]", CRIMSON),
              (f"{len(F['modes'])} Modes", "End-to-End Weka CLI", "preprocess … seqmine", INDIGO)]
    for i, (v, k, sub, ac) in enumerate(heroes):
        y = 3.02 + i * 1.25
        card(s, rx, y, rw, 1.12, name=f"hero_metric_{i}", fill=HERO_CARD, line=HERO_LINE)
        rect(s, rx + 0.001, y + 0.001, 0.055, 1.118, ac, name=f"hero_metric_{i}_accent")
        t = tb(s, rx + 0.20, y + 0.10, rw - 0.36, 0.92, anchor=MSO_ANCHOR.MIDDLE,
               name=f"hero_metric_{i}_text")
        para(t, v, size=25, color=ac, bold=True, font=MONO, first=True, space_after=1, spacing=1.0)
        para(t, k, size=11, color=WHITE, bold=True, font=FONT_SB, space_after=1, spacing=1.0)
        para(t, sub, size=9.5, color=HERO_TEXT, font=MONO, space_after=0, spacing=1.0)
    footer(s, 1, dark=True)
    notes(s, notes_all[0])

    # ---------------- 2 · Problem & DSGC physics (An) ----------------
    s = new_slide(prs)
    header(s, 2, "Problem Statement & DSGC 4-Node Star Physics",
           "Why grid stability matters · what each attribute really means")
    lx, lw, rx, rw = split_cols(0.46)
    card(s, lx, TOP, lw, CH, name="s2_star_card")
    card_title(s, lx + 0.18, TOP + 0.14, lw - 0.36, "4-node star topology · DSGC", color=INDIGO,
               name="s2_star_title")
    ccx, ccy = lx + lw / 2, TOP + 1.95
    star_diagram(s, ccx, ccy, scale=0.92, prefix="s2star", dx=1.70, dy=1.00, dy2=1.20)
    labs = [("Producer 1", "τ₁ [s] · p₁ > 0 · γ₁", ccx - 1.05, TOP + 0.92, 2.10, 0.44),
            ("Consumer 2", "τ₂ · p₂ < 0 · γ₂", ccx - 2.55, TOP + 1.44, 1.70, 0.50),
            ("Consumer 3", "τ₃ · p₃ < 0 · γ₃", ccx + 0.85, TOP + 1.44, 1.70, 0.50),
            ("Consumer 4", "τ₄ · p₄ < 0 · γ₄", ccx - 0.85, TOP + 3.60, 1.70, 0.50)]
    for i, (role, spec, tx, ty, tw, thh) in enumerate(labs):
        t = tb(s, tx, ty, tw, thh, name=f"s2_nodelabel_{i}")
        para(t, role, size=10, color=INK, bold=True, font=FONT_SB, first=True,
             space_after=0, align=PP_ALIGN.CENTER, spacing=1.0)
        para(t, spec, size=9, color=SLATE, font=MONO, space_after=0,
             align=PP_ALIGN.CENTER, spacing=1.0)
    law = rrect(s, lx + 0.30, TOP + 4.16, lw - 0.60, 0.50, TEAL_TINT, line=LINE,
                radius=0.08, name="s2_law")
    shape_text(law, [C("p₁ + p₂ + p₃ + p₄ = 0", 15, TEAL_DARK, True, MONO, PP_ALIGN.CENTER, 0)])
    t = tb(s, lx + 0.24, TOP + 4.80, lw - 0.48, 0.86, name="s2_physics")
    para(t, "Lagging response (large τ) + high price elasticity (γ) makes the coupled system diverge "
            "→ stab > 0 → unstable. Conservation makes p₁ algebraically redundant.",
         size=10.5, color=SLATE, first=True, space_after=0, spacing=1.08)
    card(s, rx, TOP, rw, 3.62, name="s2_table_card")
    card_title(s, rx + 0.18, TOP + 0.14, rw - 0.36, "Physical variable contract", name="s2_table_title")
    data = [["Attribute", "Physical meaning", "Unit"],
            ["tau1..4", "Reaction times (τ₁ producer)", "[s]"],
            ["p1..4", "Nominal power · Σp = 0", "[s⁻²]"],
            ["g1..4", "Price elasticity γ — NOT damping", "[s⁻¹]"],
            ["stab", "LEAKAGE: sign = label → Removed", "[s⁻¹]"],
            ["stabf", f"Target {{stable {F['stable_pct']}, unstable {F['unstable_pct']}}}", "class"]]
    make_table(s, data, rx + 0.18, TOP + 0.52, rw - 0.36, colw(rw - 0.36, [1.20, 3.85, 1.18]),
               row_h=0.49, font_size=10.5, mono_cols=(0, 2),
               highlight={3: (CRIMSON_TINT, CRIMSON), 4: (CRIMSON_TINT, CRIMSON)},
               name="s2_variables")
    card(s, rx, TOP + 3.84, rw, CH - 3.84, name="s2_rule_card", fill=CRIMSON_TINT, line=LINE)
    rect(s, rx + 0.001, TOP + 3.841, 0.055, CH - 3.842, CRIMSON, name="s2_rule_accent")
    t = tb(s, rx + 0.24, TOP + 3.98, rw - 0.44, CH - 4.10, name="s2_rule_text")
    para(t, "DOMAIN RULE", size=10, color=CRIMSON, bold=True, font=FONT_SB, first=True, space_after=4)
    para(t, "g1..g4 are price elasticity coefficients γ [s⁻¹] — how strongly participants adapt to "
            "price signals. They are NOT damping coefficients.", size=11.5, color=INK,
         space_after=5, spacing=1.08)
    para(t, f"stab must be dropped: its sign IS the label on {F['leak_pct']} of {F['n']:,} rows. "
            f"Task: classify each episode stable / unstable ({F['stable_pct']} / {F['unstable_pct']}).",
         size=11, color=CRIMSON, bold=True, space_after=0, spacing=1.08)
    footer(s, 2)
    notes(s, notes_all[1])

    # ---------------- 3 · Step 1 audit (An) ----------------
    s = new_slide(prs)
    header(s, 3, "Step 1 — Data Integrity, Leakage Proof & Exact Collinearity",
           "Audit before modelling · two structural traps found and removed")
    pills = [(f"{F['n']:,} × {F['ncols']}", "Raw CSV", INDIGO, INDIGO_TINT),
             (f"{F['missing']}", "Missing / Duplicates", TEAL, TEAL_TINT),
             (F["leak_pct"], "sign(stab) = stabf leak", CRIMSON, CRIMSON_TINT),
             (F["max_sum_p"], "Max |Σp| residual", INDIGO, INDIGO_TINT),
             (f"{F['train_rows']:,} / {F['test_rows']:,}", f"Seed-{F['seed']} split", TEAL, TEAL_TINT)]
    pw = (CW - 4 * 0.16) / 5
    for i, (v, k, ac, tint) in enumerate(pills):
        pill(s, MX + i * (pw + 0.16), TOP, pw, 0.92, v, k, ac, tint, name=f"s3_pill_{i}")
    fy, fh = TOP + 1.10, CH - 1.10
    fw = (CW - GAP) / 2
    for i, (fname, title, cap, stats) in enumerate([
        ("fig1_class_balance_and_leakage.png", "Fig 1 · Class balance & leakage proof",
         f"sign(stab) reproduces stabf on {F['n']:,}/{F['n']:,} rows — perfect separation at stab = 0.",
         [(f"{F['stable_n']:,} stable · {F['unstable_n']:,} unstable", TEAL_DARK),
          (f"imbalance {F['stable_pct']} / {F['unstable_pct']} → track recall + MCC", SLATE)]),
        ("fig3_correlation_collinearity.png", "Fig 3 · Correlation & exact collinearity",
         f"Power-conservation residual collapses to {F['max_sum_p']}; p₁ = −(p₂+p₃+p₄).",
         [(f"max |Σp| = {F['max_sum_p']} → p₁ perfectly redundant", CRIMSON),
          (f"max pairwise |r| = {F['max_corr']} → correlation alone would miss it", SLATE)]),
    ]):
        x = MX + i * (fw + GAP)
        card(s, x, fy, fw, fh, name=f"s3_figcard_{i}")
        card_title(s, x + 0.18, fy + 0.13, fw - 0.36, title, name=f"s3_figtitle_{i}")
        _, iy, _, ih = add_fig(s, figs / fname, x + 0.16, fy + 0.50, fw - 0.32, fh - 1.90,
                               name=f"s3_fig_{i}")
        caption(s, x + 0.18, iy + ih + 0.07, fw - 0.36, cap, h=0.40, name=f"s3_cap_{i}")
        for j, (txt, col) in enumerate(stats):
            t = tb(s, x + 0.18, fy + fh - 0.78 + j * 0.34, fw - 0.36, 0.32,
                   name=f"s3_stat_{i}_{j}")
            para(t, txt, size=10, color=col, bold=(j == 0), font=MONO if j == 0 else FONT,
                 first=True, space_after=0, spacing=1.0)
    footer(s, 3)
    notes(s, notes_all[2])

    # ---------------- 4 · Architecture (Đạt) ----------------
    s = new_slide(prs)
    header(s, 4, "End-to-End Java / Weka 3.8.6 Architecture",
           "One modular class · six modes · three engineering contracts")
    top_h = 2.62
    card(s, MX, TOP, CW, top_h, name="s4_pipeline_card")
    card_title(s, MX + 0.18, TOP + 0.13, CW - 0.36, "4-stage pipeline", color=INDIGO,
               name="s4_pipeline_title")
    stages = [("1", "Input CSV / ARFF", f"{F['n_full']} numeric + nominal stabf\nnative schema", INDIGO),
              ("2", "DmClassifier.java CLI", " | ".join(F["modes"]), MIDNIGHT),
              ("3", f"Weka {F['weka']}", "FilteredClassifier\n+ FixedSeedClassifier", INDIGO),
              ("4", "Bundle + JSON Logs", "{Model, Header}\nSerializationHelper", TEAL)]
    inner = CW - 0.36
    aw = 0.36
    bw = (inner - 3 * aw) / 4
    by, bh = TOP + 0.56, top_h - 0.76
    for i, (n_, title, detail, ac) in enumerate(stages):
        x = MX + 0.18 + i * (bw + aw)
        b = rrect(s, x, by, bw, bh, CARD, line=LINE, radius=0.09, name=f"s4_stage_{i}", shadow=True)
        rect(s, x + 0.001, by + 0.001, bw - 0.002, 0.05, ac, name=f"s4_stage_{i}_accent")
        t = tb(s, x + 0.12, by + 0.14, bw - 0.24, bh - 0.26, name=f"s4_stage_{i}_text")
        para(t, "STAGE " + n_, size=9, color=ac, bold=True, font=MONO, first=True, space_after=3)
        para(t, title, size=12.5, color=INK, bold=True, font=FONT_SB, space_after=4, spacing=1.02)
        for k, dl in enumerate(detail.split("\n")):
            para(t, dl, size=9.5 if i == 1 else 10, color=SLATE, font=MONO if i == 1 else FONT,
                 space_after=2, spacing=1.05)
        if i < 3:
            a = tb(s, x + bw, by + bh / 2 - 0.16, aw, 0.32, name=f"s4_arrow_{i}")
            para(a, "→", size=17, color=INDIGO, bold=True, align=PP_ALIGN.CENTER, first=True, space_after=0)
    bento = [("01 · Path Agnosticism",
              ["Paths.get() accepts relative AND absolute train / test / model paths.",
               "Same compiled binary runs from the research dir or the submission folder."],
              "Paths.get(model)", INDIGO),
             ("02 · Fail-Fast Schema Guard",
              ["SerializationHelper.writeAll saves [Classifier, Instances header].",
               "equalHeadersMsg() catches misalignment → SCHEMA_MISMATCH, exit code 2."],
              "exit 2", CRIMSON),
             ("03 · Reproducible Orchestration",
              ["FixedSeedClassifier prevents FilteredClassifier resetting the -S 1 seed.",
               "Python suites log every run to JSON — the source of truth for this deck."],
              "-S 1 fixed", TEAL)]
    byy = TOP + top_h + GAP
    bhh = CH - top_h - GAP
    bww = (CW - 2 * GAP) / 3
    for i, (title, lines, code, ac) in enumerate(bento):
        x = MX + i * (bww + GAP)
        card(s, x, byy, bww, bhh, name=f"s4_bento_{i}")
        rect(s, x + 0.001, byy + 0.001, bww - 0.002, 0.055, ac, name=f"s4_bento_{i}_accent")
        t = tb(s, x + 0.20, byy + 0.20, bww - 0.40, bhh - 0.40, name=f"s4_bento_{i}_text")
        para(t, title, size=13.5, color=INK, bold=True, font=FONT_SB, first=True, space_after=7,
             spacing=1.02)
        for ln in lines:
            para(t, ln, size=11, color=SLATE, space_after=6, spacing=1.12)
        cb = rrect(s, x + 0.20, byy + bhh - 0.62, bww - 0.40, 0.42, CANVAS, line=LINE,
                   radius=0.07, name=f"s4_bento_{i}_code")
        shape_text(cb, [C(code, 11, ac, True, MONO, PP_ALIGN.CENTER, 0)])
    footer(s, 4)
    notes(s, notes_all[3])

    # ---------------- 5 · Stratified ARFF pipeline (Đạt) ----------------
    s = new_slide(prs)
    header(s, 5, "Step 1→2 — Stratified ARFF Pipeline & Predictor Distributions",
           "CSV → ARFF · protected seed-42 split · paired feature variants")
    lx, lw, rx, rw = split_cols(0.36)
    steps = [("01 · Clean CSV → ARFF",
              f"Drop stab, keep {F['n_full']} numeric attributes + nominal stabf. "
              f"{F['n']:,} rows retained (uniform sampling ⇒ extremes valid).", INDIGO),
             ("02 · Protected Seed-42 Stratified 80/20",
              f"{F['train_rows']:,} train ({F['train_stable']:,}/{F['train_unstable']:,}) · "
              f"{F['test_rows']:,} test ({F['test_stable']:,}/{F['test_unstable']:,}). "
              f"Ratio {F['stable_pct']} / {F['unstable_pct']} preserved; status {F['split_status']}.", TEAL),
             ("03 · Paired Variants",
              f"full {F['n_full']} · no_p1 {F['n_no_p1']} · no_p {F['n_no_p']} on the SAME rows "
              "⇒ a fair paired ablation, not a re-split.", INDIGO)]
    sh_ = 1.42
    for i, (title, body, ac) in enumerate(steps):
        y = TOP + i * (sh_ + 0.16)
        card(s, lx, y, lw, sh_, name=f"s5_step_{i}")
        rect(s, lx + 0.001, y + 0.001, 0.055, sh_ - 0.002, ac, name=f"s5_step_{i}_accent")
        t = tb(s, lx + 0.22, y + 0.14, lw - 0.42, sh_ - 0.28, name=f"s5_step_{i}_text")
        para(t, title, size=12, color=INK, bold=True, font=FONT_SB, first=True, space_after=5,
             spacing=1.02)
        para(t, body, size=10.5, color=SLATE, space_after=0, spacing=1.12)
    vy = TOP + 3 * (sh_ + 0.16)
    vh = BOT - vy
    card(s, lx, vy, lw, vh, name="s5_verdict", fill=TEAL_TINT)
    t = tb(s, lx + 0.20, vy + 0.12, lw - 0.40, vh - 0.24, name="s5_verdict_text")
    para(t, "SIGNAL VERDICT (FIG 2)", size=9.5, color=TEAL_DARK, bold=True, font=FONT_SB,
         first=True, space_after=4)
    para(t, "τ strong · γ moderate · p overlapping", size=12, color=TEAL_DARK, bold=True,
         font=MONO, space_after=3, spacing=1.0)
    para(t, "p carries little marginal signal → prune candidate.",
         size=9.5, color=SLATE, space_after=0, spacing=1.05)
    card(s, rx, TOP, rw, CH, name="s5_figcard")
    card_title(s, rx + 0.18, TOP + 0.13, rw - 0.36, "Fig 2 · Predictor distributions by class",
               name="s5_figtitle")
    _, iy, _, ih = add_fig(s, figs / "fig2_predictor_distributions.png", rx + 0.16, TOP + 0.50,
                           rw - 0.32, CH - 1.10, name="s5_fig2")
    caption(s, rx + 0.18, iy + ih + 0.07, rw - 0.36,
            "Per-class densities for τ, p and γ on the canonical train split. τ shifts most; "
            "p distributions overlap almost completely.", h=0.44, name="s5_cap")
    footer(s, 5)
    notes(s, notes_all[4])

    # ---------------- 6 · J48 baseline (Đạt) ----------------
    s = new_slide(prs)
    header(s, 6, "Step 2 — Baseline DECISIONTREE (J48) & Overfitting Diagnosis",
           "Honest baseline · the generalization gap that motivates Step 3")
    kw = (CW - 3 * 0.18) / 4
    kpis = [(F["j48_cv"], "10-Fold CV", f"seed {F['cv_seed']} · {F['train_rows']:,} rows", TEAL),
            (F["j48_kappa"], "CV Kappa", "Cohen's κ", INDIGO),
            (F["j48_ho"], "Holdout", f"[{F['j48_ho_ok']:,}/{F['test_rows']:,}]", TEAL),
            (F["j48_resub"], "Resubstitution", "OVERFIT ALERT", CRIMSON)]
    for i, (v, k, sub, ac) in enumerate(kpis):
        kpi(s, MX + i * (kw + 0.18), TOP, kw, 1.02, v, k, sub, ac, name=f"s6_kpi_{i}")
    ky, kh = TOP + 1.20, CH - 1.20
    lx, lw, rx, rw = split_cols(0.52)
    card(s, lx, ky, lw, kh, name="s6_gap_card")
    card_title(s, lx + 0.18, ky + 0.13, lw - 0.36, "Generalization gap", name="s6_gap_title")
    bars = [("Train resubstitution", float(F["j48_resub"].rstrip('%')), F["j48_resub"], CRIMSON, CRIMSON_TINT),
            (f"{F['folds']}-fold CV", float(F["j48_cv"].rstrip('%')), F["j48_cv"], INDIGO, INDIGO_TINT),
            ("Unseen holdout", float(F["j48_ho"].rstrip('%')), F["j48_ho"], TEAL, TEAL_TINT)]
    for i, (lab, val, disp, col, tint) in enumerate(bars):
        hbar(s, lx + 0.22, ky + 0.56 + i * 0.78, lw - 0.44, 0.26, lab, val, disp, col, tint,
             name=f"s6_bar_{i}")
    gapbox = rrect(s, lx + 0.22, ky + 3.02, lw - 0.44, 0.66, CRIMSON_TINT, line=LINE,
                   radius=0.08, name="s6_gap_callout")
    shape_text(gapbox, [C(f"-{F['gap']} pp overfitting gap", 14, CRIMSON, True, MONO, PP_ALIGN.CENTER, 1),
                        C("resubstitution minus cross-validation", 9.5, SLATE, False, FONT,
                          PP_ALIGN.CENTER, 0)], margin=0.08)
    t = tb(s, lx + 0.22, ky + 3.82, lw - 0.44, 0.56, name="s6_tree")
    para(t, f"Tree diagnosis: {F['leaves']} leaves / {F['nodes']} nodes on {F['train_rows']:,} rows × "
            f"{F['n_full']} features — the deep tree memorizes noise.", size=10.5, color=SLATE,
         first=True, space_after=0, spacing=1.1)
    card(s, rx, ky, rw, kh, name="s6_cm_card")
    card_title(s, rx + 0.18, ky + 0.13, rw - 0.36, "Holdout confusion matrix · N = 2,000",
               name="s6_cm_title")
    cm = F["cm_dt"]
    cellw, cellh = (rw - 0.44 - 0.14) / 2, 1.00
    gx0, gy0 = rx + 0.22, ky + 0.72
    cells = [(cm[0][0], "Stable → Stable", "correct stable", TEAL, TEAL_TINT),
             (cm[0][1], "Stable → Unstable", f"FN · stable recall {F['dt_st_recall']}", CRIMSON, CRIMSON_TINT),
             (cm[1][0], "Unstable → Stable", "FP · false alarm", CRIMSON, CRIMSON_TINT),
             (cm[1][1], "Unstable → Unstable", f"correct · recall {F['dt_un_recall']}", TEAL, TEAL_TINT)]
    for i, (v, lab, sub, ac, tint) in enumerate(cells):
        x = gx0 + (i % 2) * (cellw + 0.14)
        y = gy0 + (i // 2) * (cellh + 0.14)
        b = rrect(s, x, y, cellw, cellh, tint, line=LINE, radius=0.08, name=f"s6_cm_{i}")
        shape_text(b, [C(f"{v:,}", 22, ac, True, MONO, PP_ALIGN.CENTER, 1),
                       C(lab, 10, INK, True, FONT_SB, PP_ALIGN.CENTER, 1),
                       C(sub, 8.8, SLATE, False, FONT, PP_ALIGN.CENTER, 0)], margin=0.06)
    t = tb(s, rx + 0.22, gy0 + 2 * cellh + 0.28, rw - 0.44, 0.30, name="s6_cm_axis")
    para(t, "rows = actual · columns = predicted", size=9, color=SLATE, font=MONO,
         align=PP_ALIGN.CENTER, first=True, space_after=0)
    tk = rrect(s, rx + 0.22, ky + kh - 0.92, rw - 0.44, 0.72, INDIGO_TINT, line=LINE,
               radius=0.08, name="s6_takeaway")
    shape_text(tk, [C("Minority class under-detected → Step 3: prune p, fixed-seed ensemble.",
                      10.5, INDIGO, True, FONT_SB, PP_ALIGN.CENTER, 0)], margin=0.10)
    footer(s, 6)
    notes(s, notes_all[5])

    # ---------------- 7 · 18-run matrix (Triển) ----------------
    s = new_slide(prs)
    header(s, 7, "Step 3 — 18-Run Classifier × Feature Matrix",
           f"6 learners × 3 subsets · {F['folds']}-fold CV seed {F['cv_seed']} · + ZeroR baseline")
    lx, lw, rx, rw = split_cols(0.60)
    card(s, lx, TOP, lw, CH, name="s7_figcard")
    card_title(s, lx + 0.18, TOP + 0.13, lw - 0.36, "Fig 4 · CV accuracy matrix", name="s7_figtitle")
    _, iy, _, ih = add_fig(s, figs / "fig4_model_accuracy_matrix.png", lx + 0.16, TOP + 0.50,
                           lw - 0.32, CH - 1.72, name="s7_fig4")
    caption(s, lx + 0.18, iy + ih + 0.07, lw - 0.36,
            f"Dashed line = ZeroR majority baseline {F['zeror']}. Rows = learners, columns = feature subsets.",
            h=0.40, name="s7_cap")
    pr = rrect(s, lx + 0.18, BOT - 0.66, lw - 0.36, 0.50, CANVAS, line=LINE, radius=0.08,
               name="s7_protocol")
    shape_text(pr, [C(f"protocol: {F['folds']}-fold CV · seed {F['cv_seed']} · {F['train_rows']:,} rows · "
                      f"{F['n_runs']} runs + ZeroR · holdout {F['test_rows']:,}", 10, SLATE, False, MONO,
                      PP_ALIGN.CENTER, 0)])
    th = 3.80
    card(s, rx, TOP, rw, th, name="s7_table_card")
    card_title(s, rx + 0.18, TOP + 0.13, rw - 0.36, "Highlights", name="s7_table_title")
    data = [["Learner", "CV %", "Hold %"],
            ["ZeroR", F["zeror"].rstrip('%'), F["zeror"].rstrip('%')],
            ["SMO (plateau)", "~" + num(float(F["smo_cv"].rstrip('%')), 1), "~" + num(float(F["smo_ho"].rstrip('%')), 1)],
            ["NaiveBayes no_p", F["nb_nop"].rstrip('%'), F["nb_nop_ho"].rstrip('%')],
            ["J48 no_p", F["j48_nop"].rstrip('%'), F["j48_nop_ho"].rstrip('%')],
            ["IBk K=5 full→no_p", F["ibk_full"].rstrip('%') + "→" + F["ibk_nop"].rstrip('%'),
             F["ibk_ho_full"].rstrip('%') + "→" + F["ibk_ho_nop"].rstrip('%')],
            ["RF no_p (chosen)", F["rf_cv"].rstrip('%'), F["rf_ho"].rstrip('%')]]
    make_table(s, data, rx + 0.18, TOP + 0.52, rw - 0.36, colw(rw - 0.36, [2.05, 1.30, 1.17]),
               row_h=0.455, font_size=10, mono_cols=(1, 2),
               highlight={6: (TEAL_TINT, TEAL_DARK)}, name="s7_highlights")
    ry = TOP + th + GAP
    card(s, rx, ry, rw, BOT - ry, name="s7_rule_card", fill=INDIGO_TINT)
    t = tb(s, rx + 0.20, ry + 0.14, rw - 0.40, BOT - ry - 0.28, name="s7_rule_text")
    para(t, "PRE-REGISTERED SELECTION RULE", size=9.5, color=INDIGO, bold=True, font=FONT_SB,
         first=True, space_after=5)
    para(t, "max CV% → Kappa → lower cvMs → fewer features", size=11.5, color=INK, bold=True,
         font=MONO, space_after=5, spacing=1.05)
    para(t, f"RandomForest no_p wins on the first criterion: {F['rf_cv']} CV / {F['rf_ho']} holdout "
            f"({F['rf_ho_ok']:,}/{F['test_rows']:,}). No tie-break needed.", size=10, color=SLATE,
         space_after=0, spacing=1.1)
    footer(s, 7)
    notes(s, notes_all[6])

    # ---------------- 8 · Pruning + wrapper (Triển) ----------------
    s = new_slide(prs)
    header(s, 8, "Why Pruning p1..p4 + the FilteredClassifier Wrapper Works",
           "Three mechanisms · one schema-safe inference path")
    lx, lw, rx, rw = split_cols(0.52)
    mechs = [(f"IBk +{F['ibk_gain']} pp", f"{F['ibk_full']} → {F['ibk_nop']} CV",
              "Euclidean distance dilution fix: 4 redundant power dims add variance, no label "
              "signal. Pruning sharpens neighbourhoods.", INDIGO),
             (f"RandomForest +{F['rf_gain']} pp", f"{F['rf_full_cv']} → {F['rf_cv']} CV",
              "Split focus onto τ, γ: a random split is less likely to waste itself on a "
              "redundant power feature.", TEAL),
             (f"SMO ~{num(float(F['smo_cv'].rstrip('%')), 1)}%", "plateau on every subset",
              "Nonlinear τ·γ manifold limit: the default hyperplane cannot represent the "
              "multiplicative boundary — model class, not features.", CRIMSON)]
    mh = (CH - 2 * 0.16) / 3
    for i, (title, sub, body, ac) in enumerate(mechs):
        y = TOP + i * (mh + 0.16)
        card(s, lx, y, lw, mh, name=f"s8_mech_{i}")
        rect(s, lx + 0.001, y + 0.001, 0.055, mh - 0.002, ac, name=f"s8_mech_{i}_accent")
        t = tb(s, lx + 0.24, y + 0.16, lw - 0.46, mh - 0.32, name=f"s8_mech_{i}_text")
        para(t, title, size=16, color=ac, bold=True, font=MONO, first=True, space_after=2, spacing=1.0)
        para(t, sub, size=10, color=SLATE, font=MONO, space_after=6, spacing=1.0)
        para(t, body, size=11, color=INK, space_after=0, spacing=1.14)
    card(s, rx, TOP, rw, CH, name="s8_blueprint_card")
    card_title(s, rx + 0.18, TOP + 0.13, rw - 0.36, "Connected inference blueprint", color=INDIGO,
               name="s8_bp_title")
    stages = [("Native 12-Feature ARFF", "grid_stability_test.arff", INDIGO, INDIGO_TINT),
              ("Header Check · equalHeadersMsg()", "Exit 2 if mismatched", CRIMSON, CRIMSON_TINT),
              (f"Embedded Remove(p1..p4) · {F['n_full']} → {F['n_no_p']}", "inside FilteredClassifier",
               INDIGO, INDIGO_TINT),
              ("FixedSeedRandomForest (-I 100 -S 1)", f"→ {F['rf_ho']} Holdout", TEAL, TEAL_TINT)]
    bh2, agap = 1.02, 0.26
    for i, (title, sub, ac, tint) in enumerate(stages):
        y = TOP + 0.56 + i * (bh2 + agap)
        b = rrect(s, rx + 0.24, y, rw - 0.48, bh2, tint, line=LINE, radius=0.09,
                  name=f"s8_bp_{i}")
        shape_text(b, [C(title, 12, INK, True, FONT_SB, PP_ALIGN.CENTER, 2),
                       C(sub, 10, ac, True, MONO, PP_ALIGN.CENTER, 0)], margin=0.08)
        if i < 3:
            a = tb(s, rx + rw / 2 - 0.25, y + bh2 + 0.01, 0.50, 0.24, name=f"s8_bp_arrow_{i}")
            para(a, "▼", size=12, color=INDIGO, bold=True, align=PP_ALIGN.CENTER, first=True, space_after=0)
    footer(s, 8)
    notes(s, notes_all[7])

    # ---------------- 9 · Clustering + seqmine (Triển) ----------------
    s = new_slide(prs)
    header(s, 9, "Unsupervised Clustering & Reaction-Cascade Sequence Mining",
           "Track A · SimpleKMeans + AddCluster   |   Track B · intra-episode seqmine")
    lx, lw, rx, rw = split_cols(0.48)
    card(s, lx, TOP, lw, CH, name="s9_trackA")
    card_title(s, lx + 0.18, TOP + 0.13, lw - 0.36, "Track A · SimpleKMeans & AddCluster",
               color=INDIGO, name="s9_tA_title")
    data = [["Configuration", "Purity / CV", "Read-out"],
            ["K = 2, 3, 4 (full)", F["k234"], "majority parity"],
            ["K = 6 (full)", F["k6"], "slight structure"],
            ["no_p K = 4", F["nop_k4"], "best purity"],
            ["AddCluster + RF", "+" + F["aug_gain"] + " pp", f"{F['aug_best']} vs {F['rf_full_cv']}"]]
    make_table(s, data, lx + 0.18, TOP + 0.52, lw - 0.36, colw(lw - 0.36, [2.05, 1.45, 1.98]),
               row_h=0.50, font_size=10, mono_cols=(1,),
               highlight={4: (TEAL_TINT, TEAL_DARK)}, name="s9_cluster_table")
    iy = TOP + 0.52 + 5 * 0.50 + 0.20
    card(s, lx + 0.18, iy, lw - 0.36, BOT - iy - 0.18, name="s9_insight", fill=CANVAS)
    t = tb(s, lx + 0.34, iy + 0.14, lw - 0.68, BOT - iy - 0.46, name="s9_insight_text")
    para(t, "WHY SPHERES FAIL", size=9.5, color=INDIGO, bold=True, font=FONT_SB, first=True, space_after=5)
    para(t, "Predictors are uniformly sampled and independent of stabf, so Euclidean spheres just "
            "recover the class prior. The stability boundary is a coupled nonlinear τ·γ manifold.",
         size=10.5, color=INK, space_after=5, spacing=1.12)
    para(t, "Honest verdict: clustering buys interpretability, not accuracy.", size=10.5,
         color=SLATE, bold=True, space_after=0, spacing=1.1)
    card(s, rx, TOP, rw, CH, name="s9_trackB")
    card_title(s, rx + 0.18, TOP + 0.13, rw - 0.36, "Track B · Intra-episode seqmine cascade",
               color=INDIGO, name="s9_tB_title")
    flow = [("Producer", "τ₁ · γ₁"), ("Consumer", "τ(2) · γ"), ("Consumer", "τ(3) · γ"),
            ("Consumer", "τ(4) · γ")]
    aw2, ow = 0.30, 0.86
    fw = (rw - 0.36 - 4 * aw2 - ow) / 4
    for i, (role, spec) in enumerate(flow):
        x = rx + 0.18 + i * (fw + aw2)
        b = rrect(s, x, TOP + 0.54, fw, 0.86, INDIGO_TINT, line=LINE, radius=0.08,
                  name=f"s9_flow_{i}")
        shape_text(b, [C(role, 9.5, INDIGO, True, FONT_SB, PP_ALIGN.CENTER, 1),
                       C(spec, 10, INK, True, MONO, PP_ALIGN.CENTER, 0)], margin=0.04)
        a = tb(s, x + fw, TOP + 0.80, aw2, 0.30, name=f"s9_flow_arrow_{i}")
        para(a, "→", size=14, color=INDIGO, bold=True, align=PP_ALIGN.CENTER, first=True, space_after=0)
    ob = rrect(s, rx + 0.18 + 4 * (fw + aw2), TOP + 0.54, ow, 0.86, TEAL, line=None, radius=0.08,
               name="s9_flow_out")
    shape_text(ob, [C("stabf", 11, WHITE, True, MONO, PP_ALIGN.CENTER, 0)], margin=0.03)
    t = tb(s, rx + 0.18, TOP + 1.50, rw - 0.36, 0.34, name="s9_flow_note")
    para(t, "consumers sorted by ascending lag · Low/Med/High bins · no fabricated timestamps",
         size=9, color=SLATE, font=MONO, first=True, space_after=0)
    ry = TOP + 1.92
    data = [["Top holdout rule", "Conf", "Lift"],
            [F["top_rules"][0]["pat"], F["top_rules"][0]["conf"], F["top_rules"][0]["lift"]],
            [F["top_rules"][1]["pat"], F["top_rules"][1]["conf"], F["top_rules"][1]["lift"]],
            [F["top_rules"][2]["pat"], F["top_rules"][2]["conf"], F["top_rules"][2]["lift"]]]
    make_table(s, data, rx + 0.18, ry, rw - 0.36, colw(rw - 0.36, [3.85, 1.10, 1.04]),
               row_h=0.50, font_size=9.5, mono_cols=(1, 2),
               highlight={1: (TEAL_TINT, TEAL_DARK)}, name="s9_rules_table")
    sy = ry + 4 * 0.50 + 0.18
    sb = rrect(s, rx + 0.18, sy, rw - 0.36, 0.50, MIDNIGHT, line=None, radius=0.08, name="s9_seq_stats")
    shape_text(sb, [C(f"{F['patterns']} closed patterns · {F['rules']} rules · {F['seq_ms']} ms",
                      11.5, WHITE, True, MONO, PP_ALIGN.CENTER, 0)])
    t = tb(s, rx + 0.18, sy + 0.62, rw - 0.36, BOT - sy - 0.80, name="s9_seq_note")
    para(t, f"Best cascade {F['rule_pat']} → stable reaches {F['rule_conf']} confidence and "
            f"{F['rule_lift']} holdout lift on {F['rule_hits']} hits — fast, price-inelastic reactions "
            "precede stability, exactly as the physics predicts.", size=10, color=SLATE,
         first=True, space_after=0, spacing=1.12)
    footer(s, 9)
    notes(s, notes_all[8])

    # ---------------- 10 · Holdout generalization (Duy) ----------------
    s = new_slide(prs)
    header(s, 10, "Step 4 — Holdout Generalization & Confusion Matrices",
           "DECISIONTREE → RANDOMFOREST on the unseen 2,000-row holdout")
    kw = (CW - 3 * 0.18) / 4
    kpis = [(f"{F['dt_err']} → {F['rf_err']}", "Errors / 2,000", f"{F['dt_err_pct']} → {F['rf_err_pct']}", CRIMSON),
            ("-" + F["red"], "Error Reduction", "relative vs J48", TEAL),
            (f"{F['dt']['srec']} → {F['rf']['srec']}", "Stable Recall", "minority class", TEAL),
            (f"{F['dt']['auc']} → {F['rf']['auc']}", "Weighted ROC AUC", "ranking quality", INDIGO)]
    for i, (v, k, sub, ac) in enumerate(kpis):
        kpi(s, MX + i * (kw + 0.18), TOP, kw, 1.02, v, k, sub, ac, name=f"s10_kpi_{i}", vsize=17)
    ky, kh = TOP + 1.20, CH - 1.20
    lx, lw, rx, rw = split_cols(0.58)
    card(s, lx, ky, lw, kh, name="s10_figcard")
    card_title(s, lx + 0.18, ky + 0.13, lw - 0.36, "Fig 5 · Holdout confusion matrices",
               name="s10_figtitle")
    _, iy, _, ih = add_fig(s, figs / "fig5_confusion_matrices.png", lx + 0.16, ky + 0.50,
                           lw - 0.32, kh - 1.62, name="s10_fig5")
    caption(s, lx + 0.18, iy + ih + 0.06, lw - 0.36,
            f"N = {F['test_rows']:,}: {F['dt_err']} → {F['rf_err']} errors. The gain is concentrated on "
            "recovering stable episodes.", h=0.40, name="s10_cap")
    nb = rrect(s, lx + 0.18, BOT - 0.56, lw - 0.36, 0.40, TEAL_TINT, line=LINE, radius=0.07,
               name="s10_note")
    shape_text(nb, [C(f"stable FN {F['cm_dt'][0][1]} → {F['cm_rf'][0][1]} · false alarms "
                      f"{F['cm_dt'][1][0]} → {F['cm_rf'][1][0]}", 10, TEAL_DARK, True, MONO,
                      PP_ALIGN.CENTER, 0)])
    card(s, rx, ky, rw, kh, name="s10_table_card")
    card_title(s, rx + 0.18, ky + 0.13, rw - 0.36, "Head-to-head · holdout", name="s10_table_title")
    data = [["Metric", "DECISIONTREE", "RANDOMFOREST"],
            ["Accuracy", F["dt"]["acc"], F["rf"]["acc"]],
            ["Kappa", F["dt"]["kappa"], F["rf"]["kappa"]],
            ["MCC", F["dt"]["mcc"], F["rf"]["mcc"]],
            ["RMSE", F["dt"]["rmse"], F["rf"]["rmse"]],
            ["Stable F1", F["dt"]["sf1"], F["rf"]["sf1"]],
            ["Unstable F1", F["dt"]["uf1"], F["rf"]["uf1"]]]
    make_table(s, data, rx + 0.18, ky + 0.52, rw - 0.36, colw(rw - 0.36, [1.55, 1.62, 1.62]),
               row_h=0.475, font_size=10.5, mono_cols=(1, 2),
               highlight={1: (TEAL_TINT, TEAL_DARK)}, head_size=9.5, name="s10_headtohead")
    vb = rrect(s, rx + 0.18, BOT - 0.56, rw - 0.36, 0.40, CANVAS, line=LINE, radius=0.07,
               name="s10_verdict")
    shape_text(vb, [C("real generalization, not threshold tuning", 9.5, SLATE, True, FONT_SB,
                      PP_ALIGN.CENTER, 0)])
    footer(s, 10)
    notes(s, notes_all[9])

    # ---------------- 11 · Runtime trade-off (Duy) ----------------
    s = new_slide(prs)
    header(s, 11, "Step 4 — Accuracy vs Runtime Trade-off",
           "cvMs · fitMs · inference on 2,000 rows · deployment verdict")
    lx, lw, rx, rw = split_cols(0.56)
    card(s, lx, TOP, lw, CH, name="s11_figcard")
    card_title(s, lx + 0.18, TOP + 0.13, lw - 0.36, "Fig 6 · Accuracy vs CV runtime", name="s11_figtitle")
    _, iy, _, ih = add_fig(s, figs / "fig6_accuracy_vs_runtime.png", lx + 0.16, TOP + 0.50,
                           lw - 0.32, CH - 1.72, name="s11_fig6")
    caption(s, lx + 0.18, iy + ih + 0.07, lw - 0.36,
            "Log-scale CV runtime on the no_p subset. RandomForest buys accuracy with offline "
            "training cost, not serving latency.", h=0.40, name="s11_cap")
    pb = rrect(s, lx + 0.18, BOT - 0.66, lw - 0.36, 0.50, CANVAS, line=LINE, radius=0.08,
               name="s11_protocol")
    shape_text(pb, [C(f"CV / fit: {F['n_runs']}-run matrix (no_p) · inference: deployed-bundle holdout suite",
                      9.5, SLATE, False, MONO, PP_ALIGN.CENTER, 0)])
    th = 3.55
    card(s, rx, TOP, rw, th, name="s11_table_card")
    card_title(s, rx + 0.18, TOP + 0.13, rw - 0.36, "Runtime breakdown · no_p", name="s11_table_title")
    data = [["Learner", "CV ms", "Fit ms", "Infer 2k", "Verdict"]] + \
           [[r["name"], r["cv"], r["fit"], r["infer"], r["verdict"]] for r in F["runtime"]]
    make_table(s, data, rx + 0.18, TOP + 0.52, rw - 0.36,
               colw(rw - 0.36, [1.12, 0.83, 0.78, 0.83, 1.45]),
               row_h=0.48, font_size=9.5, mono_cols=(1, 2, 3),
               highlight={5: (TEAL_TINT, TEAL_DARK)}, head_size=9, name="s11_runtime")
    dy = TOP + th + GAP
    card(s, rx, dy, rw, BOT - dy, name="s11_deploy", fill=TEAL_TINT)
    rect(s, rx + 0.001, dy + 0.001, 0.055, BOT - dy - 0.002, TEAL, name="s11_deploy_accent")
    t = tb(s, rx + 0.24, dy + 0.14, rw - 0.46, BOT - dy - 0.28, name="s11_deploy_text")
    para(t, "OPERATIONAL DEPLOYMENT", size=9.5, color=TEAL_DARK, bold=True, font=FONT_SB,
         first=True, space_after=5)
    para(t, f"Train RF offline: ~{F['rf_fit_s']} s fit / {F['rf_cv_s']} s CV.", size=11.5,
         color=INK, bold=True, font=MONO, space_after=4, spacing=1.05)
    para(t, f"Serve low-latency: ~{F['ms1k_lo']}–{F['ms1k_hi']} ms per 1,000 episodes.", size=11.5,
         color=TEAL_DARK, bold=True, font=MONO, space_after=5, spacing=1.05)
    para(t, "IBk's zero train cost hides a heavy per-batch inference bill; SMO is slowest and "
            "weakest. Accuracy / latency champion: RandomForest.", size=10, color=SLATE,
         space_after=0, spacing=1.1)
    footer(s, 11)
    notes(s, notes_all[10])

    # ---------------- 12 · Conclusions + live CLI (Duy) ----------------
    s = new_slide(prs)
    header(s, 12, "Conclusions, Honest Limitations & Live CLI Defense",
           "Engineering takeaways · what we would do next · ~1 minute demo")
    lx, lw, rx, rw = split_cols(0.50)
    ah = 2.72
    card(s, lx, TOP, lw, ah, name="s12_takeaways")
    rect(s, lx + 0.001, TOP + 0.001, lw - 0.002, 0.055, TEAL, name="s12_takeaways_accent")
    t = tb(s, lx + 0.22, TOP + 0.18, lw - 0.44, ah - 0.36, name="s12_takeaways_text")
    para(t, "ENGINEERING TAKEAWAYS", size=10, color=TEAL_DARK, bold=True, font=FONT_SB,
         first=True, space_after=6)
    for txt in [f"Leakage-safe + schema-safe: {F['rf_ho']} holdout, {F['red1']} error reduction vs J48.",
                "Exact algebra (Σp = 0) beats correlation screening; embedded Remove keeps "
                f"{F['n_full']}-feature inference safe.",
                f"Clustering + seqmine add interpretability ({F['rule_lift']} holdout lift) even when "
                "they do not beat the ensemble."]:
        para(t, "•  " + txt, size=11, color=INK, space_after=6, spacing=1.12)
    ly = TOP + ah + GAP
    lh = BOT - ly
    card(s, lx, ly, lw, lh, name="s12_limits", fill=CRIMSON_TINT)
    rect(s, lx + 0.001, ly + 0.001, lw - 0.002, 0.055, CRIMSON, name="s12_limits_accent")
    t = tb(s, lx + 0.22, ly + 0.18, lw - 0.44, lh - 0.36, name="s12_limits_text")
    para(t, "HONEST LIMITATIONS & NEXT STEPS", size=10, color=CRIMSON, bold=True, font=FONT_SB,
         first=True, space_after=6)
    para(t, f"Synthetic star-topology ODEs · {F['boundary']} boundary residual near stab ≈ 0 · "
            "seqmine assumes intra-episode reaction-lag ordering (no real timestamps).",
         size=11, color=INK, space_after=7, spacing=1.12)
    para(t, "Next: calibration + reject band near the boundary · gradient boosting · real "
            "PMU/SCADA telemetry.", size=11, color=CRIMSON, bold=True, space_after=0, spacing=1.12)
    th = 3.55
    card(s, rx, TOP, rw, th, name="s12_terminal", fill=MIDNIGHT, line=HERO_LINE)
    for i, dc_ in enumerate([CRIMSON, RGBColor(0xE0, 0xA8, 0x2E), TEAL]):
        oval(s, rx + 0.20 + i * 0.20, TOP + 0.19, 0.11, 0.11, dc_, name=f"s12_dot_{i}")
    t = tb(s, rx + 0.86, TOP + 0.13, rw - 1.06, 0.26, name="s12_term_title")
    para(t, "run.bat — live CLI defense", size=9.5, color=HERO_TEXT, font=MONO, first=True, space_after=0)
    rect(s, rx + 0.18, TOP + 0.46, rw - 0.36, 0.012, HERO_LINE, name="s12_term_rule")
    lines = [(r"> .\run.bat", HERO_TEXT),
             ('> java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier predict --model models/RANDOMFOREST --test datasets/grid_stability_test.arff', HERO_TEXT),
             (f"=> {F['rf_ho']} ({F['rf_ho_ok']:,}/{F['test_rows']:,})", TEAL),
             ('> java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier seqmine --train datasets/grid_stability_train.arff --test datasets/grid_stability_test.arff', HERO_TEXT),
             (f"=> {F['patterns']} patterns / {F['rules']} rules / {F['seq_ms']} ms", TEAL)]
    t = tb(s, rx + 0.22, TOP + 0.58, rw - 0.44, th - 0.76, name="s12_term_body")
    for i, (ln, col) in enumerate(lines):
        para(t, ln, size=10, color=col, font=MONO, bold=col == TEAL, first=(i == 0),
             space_after=3, spacing=1.0)
    qy = TOP + th + GAP
    qh = BOT - qy
    card(s, rx, qy, rw, qh, name="s12_qa")
    card_title(s, rx + 0.18, qy + 0.12, rw - 0.36, "Q&A topics", name="s12_qa_title")
    topics = ["p1..p4 removal", "SMO plateau", "Schema safety · exit 2", "KMeans vs RandomForest",
              "seqmine cascade", "γ = price elasticity"]
    pw2 = (rw - 0.36 - 0.16) / 2
    ph2 = 0.40
    for i, tp in enumerate(topics):
        x = rx + 0.18 + (i % 2) * (pw2 + 0.16)
        y = qy + 0.50 + (i // 2) * (ph2 + 0.10)
        chip(s, x, y, pw2, ph2, tp, fill=INDIGO_TINT, color=INDIGO, size=10, name=f"s12_qa_{i}")
    footer(s, 12)
    notes(s, notes_all[11])

    return prs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    dc.add_path_args(ap)
    ap.add_argument("--docs", help="DM_Project_2026 root (for the third .pptx copy)")
    args = ap.parse_args()
    paths = dc.resolve_paths(args)
    rep = paths["reports_dir"]
    figs = paths["figs_dir"]
    d = gr.load_data(rep)
    F = slide_facts(d, rep)

    import pptx_deck_editorial as pde
    import pptx_motion as pm
    import render_ibm_figs as rif

    white_figs = rep / "slide_figs_white"
    if not white_figs.exists() or len(list(white_figs.glob("svg-*.png"))) < 18:
        rif.render_all(paths["root"])

    prs = Presentation()
    pde.build_editorial_pptx(
        prs,
        F,
        d,
        gr.ROSTER,
        PRESENTERS_20,
        MODULE_TAGS_20,
        speaker_notes_20(F),
        white_figs,
    )

    out = rep / "IT160IU_Group_Presentation.pptx"
    with tempfile.TemporaryDirectory(prefix="pptx_stage_") as td:
        staged = pathlib.Path(td) / "IT160IU_Group_Presentation.pptx"
        prs.save(str(staged))
        val_report = pm.validate_pptx_ooxml(staged)
        n_notes = sum(1 for sl in prs.slides
                      if sl.has_notes_slide and sl.notes_slide.notes_text_frame.text.strip())
        assert len(prs.slides) == n_notes == pde.TOTAL_SLIDES, f"Mismatch slides={len(prs.slides)} notes={n_notes} expected={pde.TOTAL_SLIDES}"

        targets = [out, paths["root"] / "IT160IU_Group_Presentation.pptx"]
        docs_root = pathlib.Path(args.docs).resolve() if args.docs else paths["root"].parent / "DM_Project_2026"
        if docs_root.exists():
            targets.append(docs_root / "IT160IU_Group_Presentation.pptx")
        else:
            print("WARNING: docs root not found:", docs_root)
        web_dl = paths["root"].parent / "DM_Storytelling_Web" / "public" / "downloads"
        if web_dl.exists():
            targets.append(web_dl / "IT160IU_Group_Presentation.pptx")

        print(f"built {staged.stat().st_size/1024:.0f} KB, slides={len(prs.slides)}, notes={n_notes}, ooxml={val_report['status']}")
        for dst in targets:
            try:
                shutil.copyfile(staged, dst)
                print("copied", dst)
            except PermissionError:
                print("LOCKED (close PowerPoint to sync):", dst)

        pdf_out = rep / "IT160IU_Group_Presentation.pdf"
        staged_pdf = pathlib.Path(td) / "IT160IU_Group_Presentation.pdf"
        try:
            import win32com.client  # type: ignore
            app = win32com.client.DispatchEx("PowerPoint.Application")
            pres = None
            try:
                pres = app.Presentations.Open(str(staged.resolve()), ReadOnly=True, Untitled=False, WithWindow=False)
                pres.SaveAs(str(staged_pdf.resolve()), 32)
            finally:
                if pres is not None:
                    pres.Close()
                app.Quit()
            try:
                shutil.copyfile(staged_pdf, pdf_out)
                print("exported pdf", pdf_out)
            except PermissionError:
                print("LOCKED PDF (close PDF viewer to sync):", pdf_out)
        except Exception as exc:
            print("WARNING: PDF export skipped/failed:", exc)


if __name__ == "__main__":
    main()
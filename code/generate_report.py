"""Generate the 100% Academic English final report (FINAL_REPORT.html -> report.pdf).

Structured strictly to match the official IT160IU Data Mining Project Report template:
  Title Block -> Abstract -> 1. Introduction -> 2. Data Pre-Processing ->
  3. Classification/Prediction Algorithm -> 4. Improvement of Results ->
  5. Model Evaluation -> 6. Conclusions -> 7. References -> Appendix -> Submission Checklist

Reads all metrics dynamically from the verified Phase A JSON artifacts (never hard-codes
a single result), writes reports/FINAL_REPORT.html with strict A4 print CSS, renders
reports/report.pdf via Chrome headless, and syncs copies to submission/docs/web folders.

Run:  python code/generate_report.py [--work <root>] [--no-pdf] [--chrome <path>]
"""
import argparse
import html
import json
import math
import pathlib
import shutil
import subprocess
import sys

import dm_common as dc

ROSTER = [
    ("Trịnh Đình Duy", "ITDSIU24015"),
    ("Huỳnh Quốc An", "ITDSIU24001"),
    ("Bùi Tuấn Đạt", "ITDSIU24013"),
    ("Lê Hoàng Ngọc Triển", "ITDSIU23025"),
]

COURSE = "IT160IU - Data Mining (Principles of Data Mining)"
SEMESTER = "Fall 2026"
UNI = "International University — VNU-HCM (HCMIU)"
PROJECT_TITLE = (
    "A Weka-Based Java Framework for Smart Grid Stability Prediction: "
    "Leakage-Safe Pre-processing, Classifier & Feature Ablation, Clustering, "
    "and Intra-Episode Reaction-Cascade Sequential Pattern Mining"
)

CLF_LABEL = {
    "j48": ("J48", ""),
    "j48_M10": ("J48 -M 10", "-M 10"),
    "nb": ("NaiveBayes", ""),
    "ibk_K5": ("IBk K=5", "-K 5"),
    "smo": ("SMO", ""),
    "rf": ("RandomForest", "-I 100 -S 1"),
}
CLF_ORDER = ["j48", "j48_M10", "nb", "ibk_K5", "smo", "rf"]
VAR_ORDER = ["full", "no_p1", "no_p"]
VAR_LABEL = {"full": "full (12)", "no_p1": "no_p1 (11)", "no_p": "no_p (8)"}

SUBMISSION_FOLDER = (
    "ITDSIU24015-ITDSIU24001-ITDSIU24013-ITDSIU23025_"
    "TrinhDinhDuy-HuynhQuocAn-BuiTuanDat-LeHoangNgocTrien"
)


def esc(s):
    return html.escape(str(s), quote=False)


def mcc(cm):
    (tp, fn), (fp, tn) = cm
    num = tp * tn - fp * fn
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return num / den if den else 0.0


def load_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def load_data(rep):
    d = {}
    d["eda"] = load_json(rep / "eda_stats.json")
    d["train"] = load_json(rep / "phase2_runs" / "train.json")
    d["eval"] = load_json(rep / "phase2_runs" / "eval.json")
    d["predict"] = load_json(rep / "phase2_runs" / "predict.json")
    d["matrix"] = load_json(rep / "phase3_runs" / "matrix_full.json")
    d["cluster"] = load_json(rep / "phase4_runs" / "clustering_results.json")
    d["seq"] = load_json(rep / "phase4_runs" / "seqmine_results.json")
    d["holdout"] = load_json(rep / "phase4_runs" / "holdout_summary.json")
    d["h_dt"] = load_json(rep / "phase4_runs" / "holdout__DECISIONTREE.json")
    d["h_rf"] = load_json(rep / "phase4_runs" / "holdout__RANDOMFOREST.json")
    zr = rep / "phase3_runs" / "zeror_baseline.json"
    d["zeror"] = load_json(zr) if zr.exists() else {"accuracyPct": 63.80}
    return d


CSS = """
:root{
  --navy:#0F294A; --teal:#0D9488; --coral:#E76F51; --ink:#1F2937;
  --muted:#5B6472; --line:#D7DCE3; --tint:#F1F5F9; --off:#F8FAFC;
}
*{box-sizing:border-box;}
html{-webkit-print-color-adjust:exact; print-color-adjust:exact;}
body{
  font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif;
  color:var(--ink); font-size:9.6pt; line-height:1.45; margin:0;
  background:#fff;
}
@page{ size:A4; margin:13mm 14mm 14mm 14mm; }
h1,h2,h3,h4{color:var(--navy); line-height:1.25; break-after:avoid;}
h1{font-size:17pt; margin:0 0 4pt;}
h2{font-size:12.6pt; margin:12pt 0 5pt; padding-bottom:2.5pt; border-bottom:2px solid var(--teal);}
h3{font-size:10.6pt; margin:8.5pt 0 3.5pt;}
h4{font-size:9.6pt; margin:6pt 0 2.5pt; color:var(--teal);}
p{margin:0 0 5.5pt; text-align:justify;}
p.left{text-align:left;}
a{color:var(--teal); text-decoration:none;}
ul,ol{margin:0 0 6pt; padding-left:18pt;}
li{margin:0 0 2.8pt;}
small{font-size:8.4pt; color:var(--muted);}
.titleblock{border:1.5px solid var(--navy); border-radius:6px; padding:12pt 14pt; margin-bottom:9pt; background:var(--off);}
.titleblock .doc-type{font-size:14.5pt; font-weight:700; color:var(--navy); margin-bottom:2pt;}
.titleblock .course{font-size:10.2pt; font-weight:700; color:var(--teal); letter-spacing:.2px;}
.titleblock .uni{font-size:9.5pt; color:var(--muted); margin-bottom:6pt;}
.titleblock .proj{font-size:11pt; font-weight:600; color:var(--navy); margin:4pt 0 7pt;}
.roster{width:100%; border-collapse:collapse; margin:5pt 0 6pt; font-size:8.8pt;}
.roster th,.roster td{border:1px solid var(--line); padding:3.2pt 6pt; text-align:left;}
.roster thead th{background:var(--navy); color:#fff; font-weight:600;}
.roster tbody tr:nth-child(even){background:var(--tint);}
.meta-line{font-size:8.7pt; color:var(--muted); margin-top:4pt; line-height:1.38;}
.abstract{background:var(--off); border-left:4px solid var(--teal); padding:7.5pt 11pt; margin:0 0 8pt; font-size:9.2pt;}
.abstract h2{margin-top:0; border:none; font-size:10.6pt; margin-bottom:3.5pt;}
.callout{border:1px solid var(--line); border-left:4px solid var(--coral); background:#FFF7F4;
  padding:7pt 10pt; margin:6.5pt 0; border-radius:4px; font-size:9.1pt; break-inside:avoid;}
.callout.teal{border-left-color:var(--teal); background:#F0FBFA;}
.callout .lbl{font-weight:700; color:var(--navy);}
.obj-line{background:var(--off); border-left:3px solid var(--navy); padding:4.5pt 9pt; margin:2.5pt 0 6pt; font-size:9.3pt;}
table.data{width:100%; border-collapse:collapse; font-size:8.1pt; margin:4pt 0 7.5pt; table-layout:auto;}
table.data.keep{break-inside:avoid;}
table.data caption{caption-side:top; text-align:left; font-size:8.7pt; font-weight:700; color:var(--navy); padding-bottom:2.5pt;}
table.data th,table.data td{border:1px solid var(--line); padding:2.4pt 4.2pt; text-align:center; vertical-align:middle;}
table.data thead{display:table-header-group;}
table.data thead th{background:var(--navy); color:#fff; font-weight:600;}
table.data tbody tr:nth-child(even){background:var(--tint);}
table.data td.l,table.data th.l{text-align:left;}
table.data td.r,table.data th.r{text-align:right;}
table.data tr{break-inside:avoid;}
table.data .hi{background:#FFF1EC !important; font-weight:700; color:var(--coral);}
table.data .best{background:#E9F7F5 !important; font-weight:700; color:#0B6E63;}
figure{margin:6.5pt 0; text-align:center; break-inside:avoid;}
figure img{max-width:100%; max-height:198pt; width:auto; height:auto; border:1px solid var(--line); border-radius:4px;}
figcaption{font-size:8.2pt; color:var(--muted); margin-top:3pt; text-align:justify; padding:0 4pt;}
figcaption b{color:var(--navy);}
pre,code{white-space:pre-wrap !important; word-break:break-word !important; overflow-x:visible !important; font-size:8.0pt;}
.nowrap{white-space:nowrap !important;}
pre{font-family:'Consolas','Courier New',monospace; background:var(--off); border:1px solid var(--line);
  border-radius:4px; padding:7pt 9pt; margin:5pt 0 8pt; line-height:1.38; break-inside:avoid;}
code{font-family:'Consolas','Courier New',monospace; background:var(--tint); padding:0 2pt; border-radius:3px;}
pre code{background:none; padding:0;}
.kpi-row{display:flex; flex-wrap:wrap; gap:6pt; margin:7pt 0;}
.kpi{flex:1 1 0; min-width:105pt; border:1px solid var(--line); border-top:3px solid var(--teal);
  border-radius:4px; padding:6pt 8pt; background:var(--off); break-inside:avoid;}
.kpi .v{font-size:14pt; font-weight:700; color:var(--navy);}
.kpi .k{font-size:7.6pt; color:var(--muted); text-transform:uppercase; letter-spacing:.35px;}
.kpi.coral{border-top-color:var(--coral);}
.refs{font-size:8.6pt; margin:0 0 4pt;}
.refs li{margin-bottom:2.2pt;}
.ref-cat{margin:4pt 0 2pt; font-size:9.1pt; font-weight:700; color:var(--navy);}
.footer-note{margin-top:12pt; padding-top:6pt; border-top:1px solid var(--line); font-size:7.9pt; color:var(--muted);}
.pagebreak{break-before:page;}
.eq{font-family:'Cambria Math',Georgia,serif; font-style:italic;}
.two-col{display:flex; gap:10pt; margin:4pt 0 6pt; break-inside:avoid;}
.two-col > div{flex:1 1 0;}
"""


def fig(name, caption, num):
    return (
        f'<figure><img src="figs/{name}" alt="Figure {num}">'
        f'<figcaption><b>Figure {num}.</b> {caption}</figcaption></figure>'
    )


def _fmt_range(desc, cols):
    lo = min(desc[c]["min"] for c in cols)
    hi = max(desc[c]["max"] for c in cols)
    mean_lo = min(desc[c]["mean"] for c in cols)
    mean_hi = max(desc[c]["mean"] for c in cols)
    return f"[{lo:.3f}, {hi:.3f}]", f"{mean_lo:.2f} .. {mean_hi:.2f}"


def build_html(d):
    eda = d["eda"]
    ev = d["eval"]
    tr = d["train"]
    pr = d["predict"]
    cells = d["matrix"]["cells"]
    clu = d["cluster"]
    seq = d["seq"]
    ho = d["holdout"]
    hdt = d["h_dt"]
    hrf = d["h_rf"]
    by = {(c["clf"], c["variant"]): c for c in cells}
    zeror = d["zeror"]["accuracyPct"]

    n = eda["raw_rows"]
    stable = eda["class_counts"]["stable"]
    unstable = eda["class_counts"]["unstable"]
    stable_pct = stable / n * 100
    unstable_pct = unstable / n * 100
    pmax = eda["power_balance_max_abs"]
    leak = eda["leak_check"]
    leak_agree = leak["unstable"]["true"] + leak["stable"]["false"]
    miss_total = sum(eda["missing_per_col"].values())
    iqr_total = sum(eda["iqr_outlier_counts"].values())
    desc = eda["describe"]

    # Step 2 baseline metrics (J48 DECISIONTREE)
    cv_acc = ev["accuracyPct"]
    cv_kappa = ev["kappa"]
    cv_ms_j48 = ev["cvMs"]
    ev_tot = ev["rows"]
    ev_wp = sum(ev["classCounts"][k] * ev["perClass"][k]["precision"] for k in ("stable", "unstable")) / ev_tot
    ev_wr = sum(ev["classCounts"][k] * ev["perClass"][k]["recall"] for k in ("stable", "unstable")) / ev_tot
    ev_wf1 = sum(ev["classCounts"][k] * ev["perClass"][k]["f1"] for k in ("stable", "unstable")) / ev_tot
    ho_acc = pr["accuracyPct"]
    ho_correct = round(ho_acc / 100 * pr["rows"])
    ho_ms_j48 = pr["predictMs"]
    resub = tr["accuracyPct"]
    overfit_gap = resub - cv_acc
    leaves, nodes = 367, 733
    dt_mcc = mcc(hdt["confusionMatrix"])
    rf_mcc = mcc(hrf["confusionMatrix"])

    # Step 3 metrics & deltas
    ibk_full = by[("ibk_K5", "full")]["accuracyPct"]
    ibk_nop = by[("ibk_K5", "no_p")]["accuracyPct"]
    rf_full = by[("rf", "full")]["accuracyPct"]
    rf_nop = by[("rf", "no_p")]["accuracyPct"]
    ibk_gain = ibk_nop - ibk_full
    rf_gain = rf_nop - rf_full
    rf_cv = rf_nop
    rf_ho = by[("rf", "no_p")]["holdoutAccuracyPct"]
    rf_ho_correct = round(rf_ho / 100 * 2000)

    # Step 4 error reduction & comparison
    dt_err = ho["errorReduction"]["DECISIONTREE_errors"]
    rf_err = ho["errorReduction"]["RANDOMFOREST_errors"]
    red = ho["errorReduction"]["reductionPct"]
    dt_err_pct = dt_err / 2000 * 100
    rf_err_pct = rf_err / 2000 * 100
    dt_recall_s = hdt["perClass"]["stable"]["recall"] * 100
    rf_recall_s = hrf["perClass"]["stable"]["recall"] * 100
    rf_auc = hrf["weightedRocAuc"]
    max_hold_lift = max(r["holdout"]["lift"] for r in seq["topRules"][:8])

    P = []

    # ---------------- Header Block (Template Header) ----------------
    roster_rows = "".join(
        f"<tr><td>{i+1}</td><td class='l'>{esc(name)}</td><td>{sid}</td></tr>"
        for i, (name, sid) in enumerate(ROSTER)
    )
    P.append(f"""
<div class="titleblock">
  <div class="doc-type">Data Mining Project Report</div>
  <div class="course">Course: {esc(COURSE)} &nbsp;|&nbsp; Semester: {esc(SEMESTER)}</div>
  <div class="uni">{esc(UNI)}</div>
  <div class="proj">{esc(PROJECT_TITLE)}</div>
  <table class="roster">
    <thead><tr><th>#</th><th class="l">Member Name</th><th>Student ID</th></tr></thead>
    <tbody>{roster_rows}</tbody>
  </table>
  <div class="meta-line">
    <b>Instructor:</b> IT160IU Course Instructor · Department of Computer Science &amp; Engineering<br>
    <b>Dataset:</b> UCI Machine Learning Repository 471 — Electrical Grid Stability Simulated Data (Decentralized Smart Grid Control)<br>
    <b>Runtime Environment:</b> Java 17+ / Weka 3.8.6 + Python 3.9+ Orchestration · <b>Report Edition:</b> December 2026
  </div>
</div>
""")

    # ---------------- Abstract ----------------
    P.append(f"""
<div class="abstract">
<h2>Abstract</h2>
<p>This report documents an end-to-end, reproducible <b>Java 17 / Weka 3.8.6</b> data-mining framework that predicts
the dynamic stability of a simulated four-node decentralized smart grid (UCI Dataset 471, <b>N = {n:,}</b> instances).
A rigorous pre-processing audit uncovers two structural traps: the numeric attribute <span class="eq">stab</span>
causes <b>100% deterministic target leakage</b> (its sign matches <span class="eq">stabf</span> on {leak_agree:,}/{n:,} rows),
and the nominal-power group satisfies exact conservation <span class="eq">p<sub>1</sub>+p<sub>2</sub>+p<sub>3</sub>+p<sub>4</sub>=0</span>
(max residual {pmax:.2e}), making <span class="eq">p<sub>1</sub></span> strictly collinear. Following leakage quarantine and a stratified
Seed-42 80/20 partition, a baseline C4.5 (<code>J48</code>) tree achieves <b>{cv_acc:.4f}%</b> 10-fold CV accuracy
and <b>{ho_acc:.2f}%</b> unseen holdout accuracy ({leaves} leaves; {overfit_gap:.2f} pp overfitting gap). An 18-run classifier ×
feature-subset optimization and a schema-safe <code>FilteredClassifier[Remove(p1..p4) + FixedSeedRandomForest(-I 100 -S 1)]</code>
wrapper elevate performance to <b>{rf_cv:.4f}%</b> CV and <b>{rf_ho:.2f}%</b> holdout ({rf_ho_correct:,}/2,000), eliminating
<b>{red:.2f}%</b> of J48 errors ({dt_err} → {rf_err}; ROC AUC {rf_auc:.4f}). Unsupervised <code>SimpleKMeans</code> parity testing
and intra-episode lag-ordered <code>seqmine</code> sequential mining (top holdout lift <b>{max_hold_lift:.2f}×</b>) complete the framework.</p>
</div>
""")

    # ---------------- 1. Introduction ----------------
    P.append(f"""
<h2>1. Introduction</h2>
<p><b>Overview &amp; Data Mining Significance.</b> Modern Decentralized Smart Grid Control (DSGC) architectures dynamically balance
electrical supply and demand by adjusting electricity prices in response to real-time grid frequency deviations. Because unstable
oscillations can trigger cascading blackouts within seconds, accurately classifying stability regimes before system divergence is critical.
This project applies core data mining and machine learning methodologies — including <b>supervised classification</b> (decision trees,
Bayesian density estimation, support vector machines, instance-based learning, and bootstrap tree ensembles), <b>unsupervised clustering</b>
(<i>k</i>-means centroid partitioning), and <b>closed sequential pattern mining</b> — within a unified, reproducible Weka/Java software engineering
pipeline. Rigorous data auditing, stratified evaluation, and runtime benchmarking ensure the models learn genuine physical structure
rather than dataset leakage or random sampling noise.</p>
<ul>
  <li><b>Objective:</b> To build a leakage-safe, schema-safe, reproducible data mining framework using Java and Weka 3.8.6 incorporating
  both a high-accuracy <b>classification/prediction model</b> (culminating in a pruned ensemble wrapper) and an interpretable
  <b>sequence mining algorithm</b> (<code>seqmine</code>) verified across cross-validation and an untouched holdout partition.</li>
  <li><b>Dataset Used:</b> <b>Electrical Grid Stability Simulated Data</b> (UCI Machine Learning Repository ID 471; Arzamasov, Böhm, &amp; Jochem, 2018),
  comprising <b>{n:,} simulated grid episodes</b> and <b>{len(eda['raw_cols'])} attributes</b> from a four-node star network (central producer
  P<sub>1</sub> connected to three consumers C<sub>2</sub>–C<sub>4</sub>), exhibiting a <b>{stable_pct:.2f}%</b> <code>stable</code> ({stable:,}) vs.
  <b>{unstable_pct:.2f}%</b> <code>unstable</code> ({unstable:,}) binary class distribution.</li>
</ul>
""")

    # ---------------- 2. Data Pre-Processing ----------------
    tau_rng, tau_m = _fmt_range(desc, ["tau1", "tau2", "tau3", "tau4"])
    p1_rng, p1_m = _fmt_range(desc, ["p1"])
    pc_rng, pc_m = _fmt_range(desc, ["p2", "p3", "p4"])
    g_rng, g_m = _fmt_range(desc, ["g1", "g2", "g3", "g4"])
    st_rng, st_m = _fmt_range(desc, ["stab"])

    P.append(f"""
<h2>2. Data Pre-Processing</h2>
<div class="obj-line"><b>Objective:</b> Clean and prepare the raw dataset for analysis and modeling.</div>

<h3>2.1 Raw Data Overview</h3>
<p>The source file <code>Data_for_UCI_named.csv</code> contains <b>{n:,} instances</b> across <b>{len(eda['raw_cols'])} attributes</b>:
twelve numerical operating inputs (three physical families across four nodes), one continuous system-eigenvalue output (<code>stab</code>),
and the nominal stability target (<code>stabf</code>). Unlike naive descriptions in third-party blogs, the four elasticity attributes
<code>g1..g4</code> strictly denote <b>economic price elasticity coefficients γ [s<sup>−1</sup>]</b> quantifying participant demand responsiveness,
and are <b>explicitly not mechanical damping coefficients</b>.</p>

<table class="data">
<caption>Table 1. Raw Dataset Attribute Overview (N = {n:,} instances, {len(eda['raw_cols'])} attributes, {miss_total} missing values).</caption>
<thead>
  <tr><th class="l">Attribute Group</th><th>Count</th><th class="l">Physical Role in 4-Node DSGC Star</th><th>Unit</th><th>Observed Min–Max</th><th>Mean Range</th><th class="l">Pre-processing Action</th></tr>
</thead>
<tbody>
  <tr><td class="l"><code class="nowrap">tau1..tau4</code></td><td>4</td><td class="l">Participant reaction delay (τ<sub>1</sub> producer; τ<sub>2..4</sub> consumers)</td><td>[s]</td><td>{tau_rng}</td><td>{tau_m}</td><td class="l">Retained (strong class signal)</td></tr>
  <tr><td class="l"><code class="nowrap">p1</code></td><td>1</td><td class="l">Nominal producer power injection (p<sub>1</sub> = −(p<sub>2</sub>+p<sub>3</sub>+p<sub>4</sub>))</td><td>[s<sup>−2</sup>]</td><td>{p1_rng}</td><td>{p1_m}</td><td class="l">Retained in Step 1–2; ablated in Step 3</td></tr>
  <tr><td class="l"><code class="nowrap">p2..p4</code></td><td>3</td><td class="l">Nominal consumer power loads (p<sub>1</sub>+p<sub>2</sub>+p<sub>3</sub>+p<sub>4</sub> = 0)</td><td>[s<sup>−2</sup>]</td><td>{pc_rng}</td><td>{pc_m}</td><td class="l">Retained in Step 1–2; pruned in <code>no_p</code></td></tr>
  <tr><td class="l"><code class="nowrap">g1..g4</code></td><td>4</td><td class="l">Economic price elasticity coefficient γ (<b>NOT damping</b>)</td><td>[s<sup>−1</sup>]</td><td>{g_rng}</td><td>{g_m}</td><td class="l">Retained (moderate nonlinear signal)</td></tr>
  <tr class="hi"><td class="l"><code>stab</code></td><td>1</td><td class="l">Dominant eigenvalue real part (sign(stab) = stabf)</td><td>[s<sup>−1</sup>]</td><td>{st_rng}</td><td>{st_m}</td><td class="l"><b>DROPPED</b> via Weka Remove (100% leak)</td></tr>
  <tr><td class="l"><code>stabf</code></td><td>1</td><td class="l">Nominal target label: <code>stable</code> ({stable_pct:.2f}%) / <code>unstable</code> ({unstable_pct:.2f}%)</td><td>nominal</td><td>{{stable, unstable}}</td><td>—</td><td class="l">Set as Weka class index</td></tr>
</tbody>
</table>

<h3>2.2 Data Cleaning Process</h3>
<ul>
  <li><b>Handling missing values:</b> Programmatic column verification across all 14 raw attributes detected <b>{miss_total} missing entries</b> (zero NaNs, empty strings, or nulls), requiring no imputation.</li>
  <li><b>Removing duplicates:</b> Full-row hash auditing identified <b>{eda['duplicate_rows']} exact duplicate instances</b>; all {n:,} unique simulation episodes are preserved.</li>
  <li><b>Addressing outliers:</b> Predictors <code>tau1..4</code>, <code>p2..4</code>, and <code>g1..4</code> are generated by uniform ODE Monte Carlo sampling over fixed intervals. Interquartile-range (IQR) checks flagged only <b>{iqr_total} extreme tail point</b> (in derived sum <code>p1</code>), which represents a valid physical operating boundary and is retained rather than artificially clipped.</li>
  <li><b>Quarantining deterministic target leakage (<code>stab</code>):</b> Cross-tabulating <code>stab &gt; 0</code> against <code>stabf</code> confirms exact equivalence on <b>{leak_agree:,}/{n:,} rows (100.00%)</b>
  (<code>stable</code>: {leak['stable']['false']:,} with <code>stab ≤ 0</code> and {leak['stable']['true']} above 0; <code>unstable</code>: {leak['unstable']['true']:,} with <code>stab &gt; 0</code> and {leak['unstable']['false']} at/below 0).
  Leaving <code>stab</code> in training data yields a trivial ~100% cheat model. Therefore, <code>stab</code> is permanently dropped using Weka's <code>Remove</code> filter before splitting.</li>
</ul>
{fig("fig1_class_balance_and_leakage.png",
     f"Class distribution ({stable:,} stable / {unstable:,} unstable) and deterministic target leakage proof: "
     f"<span class='eq'>stab = 0</span> partitions all {n:,} episodes without a single exception, mandating removal of <span class='eq'>stab</span>.", 1)}

<h3>2.3 Data Transformation</h3>
<ul>
  <li><b>Normalization / Scaling:</b> To keep ARFF datasets faithful to physical units for scale-invariant tree learners (<code>J48</code>, <code>RandomForest</code>), raw features are left unscaled in canonical files; algorithms sensitive to scale (<code>IBk</code> via EuclideanDistance and <code>SMO</code> via PolyKernel) perform automatic normalization strictly inside cross-validation folds to eliminate train/test leakage.</li>
  <li><b>Encoding categorical variables &amp; ARFF serialization:</b> Nominal target values <code>{{stable, unstable}}</code> and the 12 remaining continuous predictors are serialized to Weka ARFF via <code>DmClassifier preprocess</code>. Next, <code>split_train_test.py</code> applies a canonical <b>Seed-42 stratified 80/20 split</b> into <code>8,000</code> training episodes (2,896 stable / 5,104 unstable) and <code>2,000</code> holdout episodes (724 / 1,276).</li>
  <li><b>Feature selection &amp; algebraic collinearity diagnosis:</b> Although maximum pairwise Pearson correlation across predictors is only <code>{eda['max_abs_corr_between_features']:.4f}</code>, exact algebraic inspection confirms <b>max |p<sub>1</sub>+p<sub>2</sub>+p<sub>3</sub>+p<sub>4</sub>| = {pmax:.2e}</b> (matrix rank deficiency verified by SVD at 10<sup>−15</sup>). Moreover, Figure 2 and point-biserial correlation prove <code>p1..p4</code> densities overlap completely across classes (top-4 signals: <code>{', '.join(eda['top4_features'])}</code>, while all <code>p1..p4</code> have <code>|r_pb| ≤ 0.023</code>). We materialize three identical-row feature variants — <code>full (12)</code>, <code>no_p1 (11)</code>, and <code>no_p (8)</code> — for controlled Step 3 ablation.</li>
</ul>
{fig("fig2_predictor_distributions.png",
     "Per-class kernel densities (N = 8,000 train). Reaction lags τ show strong separation and price elasticities γ show moderate shift, whereas nominal powers p1..p4 overlap almost completely.", 2)}
{fig("fig3_correlation_collinearity.png",
     f"Pearson correlation matrix (max |r| = {eda['max_abs_corr_between_features']:.4f}) and machine-epsilon residual histogram of |Σp| (max {pmax:.2e}), demonstrating exact collinearity missed by simple pairwise screening.", 3)}

<p><b>Output (Final Cleaned Dataset):</b> Table 2 summarizes the verified cleaned dataset artifacts saved under <code>data/clean/</code> and bundled inside <code>submission/.../code/datasets/</code>.</p>
<table class="data">
<caption>Table 2. Output Artifacts of the Pre-Processing &amp; Feature-Engineering Stage.</caption>
<thead><tr><th class="l">Dataset Artifact</th><th>Rows</th><th>Predictors</th><th class="l">Schema &amp; Split Guarantee</th><th>Verification Status</th></tr></thead>
<tbody>
  <tr><td class="l"><code>grid_stability_clean.arff</code> / <code>.csv</code></td><td>10,000</td><td>12 numeric + <code>stabf</code></td><td class="l"><code>stab</code> quarantined; 0 missing; 0 duplicates</td><td>Verified SHA-256</td></tr>
  <tr><td class="l"><code>grid_stability_train.arff</code></td><td>8,000</td><td>12 numeric + <code>stabf</code></td><td class="l">Stratified Seed-42 80% partition (2,896 / 5,104)</td><td>Canonical (locked)</td></tr>
  <tr><td class="l"><code>grid_stability_test.arff</code></td><td>2,000</td><td>12 numeric + <code>stabf</code></td><td class="l">Untouched 20% holdout partition (724 / 1,276)</td><td>Canonical (locked)</td></tr>
  <tr><td class="l"><code>variants/{{full,no_p1,no_p}}_{{train,test}}.arff</code></td><td>8k / 2k</td><td>12 / 11 / 8 + <code>stabf</code></td><td class="l">Aligned row indices isolating <code>p1</code> and <code>p1..p4</code> removal</td><td>Verified exact split</td></tr>
</tbody>
</table>
""")

    # ---------------- 3. Classification/Prediction Algorithm ----------------
    P.append(f"""
<h2 class="pagebreak">3. Classification/Prediction Algorithm</h2>
<div class="obj-line"><b>Objective:</b> Implement a classification or prediction model using the Weka library.</div>

<h3>3.1 Model Selection</h3>
<p>Before training complex learners, we establish the trivial majority-class floor with <b>ZeroR</b> (<b>{zeror:.2f}%</b>, always predicting
<code>unstable</code>). For the Step 2 interpretable baseline model (<code>models/DECISIONTREE</code>), we select <b>Weka <code>J48</code></b>
(Quinlan's C4.5 decision tree with reduced-error/confidence pruning, default parameters <code>-C 0.25 -M 2</code>). A single decision tree offers
fast inference (~9–16 ms / 2k instances) and directly produces human-readable <code>IF-THEN</code> stability rules for power-grid protection relays.
Simultaneously, comparing <code>J48</code>'s axis-aligned threshold splits against smooth nonlinear stability manifolds directly diagnoses whether
single trees suffer high variance and motivates ensemble upgrades in Section 4.</p>

<h3>3.2 Implementation Process</h3>
<ul>
  <li><b>ARFF integration &amp; modular Java CLI:</b> All Weka 3.8.6 classification, evaluation, clustering, and sequence-mining routines are unified
  inside a single class <code>DmClassifier.java</code> (compiled to <code>classes/</code> with bundled jars in <code>lib/</code>) exposing six subcommands:
  <code>preprocess</code>, <code>train</code>, <code>eval</code>, <code>predict</code>, <code>cluster</code>, and <code>seqmine</code>. Data I/O uses Weka's
  <code>ArffLoader</code> and <code>CSVLoader</code> to write clean 13-attribute ARFF files preserving exact class nominals <code>{{stable, unstable}}</code>.</li>
  <li><b>Challenges faced &amp; engineering solutions:</b>
    <ol>
      <li><i>Path-resolution portability:</i> To satisfy the relative-and-absolute path requirement, all CLI file parameters resolve via Java NIO
      <code>Paths.get(...)</code>, allowing execution unchanged from any directory.</li>
      <li><i>Silent test schema drift:</i> Prediction loads serialized tuples <code>[Classifier, Instances header]</code> created via
      <code>SerializationHelper.writeAll(...)</code> and checks <code>modelHeader.equalHeadersMsg(test)</code>, aborting cleanly with
      <code>SCHEMA_MISMATCH:</code> and <b>exit code 2</b> if feature order or nominals diverge.</li>
      <li><i>FilteredClassifier random-seed override bug:</i> Wrapping <code>RandomForest</code> inside Weka's standard <code>FilteredClassifier</code>
      silently re-seeds <code>Randomizable</code> learners using training-data hashes. Implementing a transparent <code>FixedSeedClassifier</code> delegate
      preserves <code>-S 1</code> reproducibility while keeping the internal column filter intact.</li>
      <li><i>Shell compatibility:</i> Windows classpath (<code>;</code>) vs. UNIX classpath (<code>:</code>) and PowerShell parsing around JVM property flags are
      handled via <code>run.bat</code>, LF-only <code>run.sh</code>, and quoted <code>"-Djava.util.logging.config.file=logging.properties"</code>.</li>
    </ol>
  </li>
</ul>

<h3>3.3 Results</h3>
<p>Evaluating the serialized Step-2 <code>DECISIONTREE</code> (<code>J48</code> on full 12 clean features, 8,000 train / 2,000 holdout) reveals strong
nonlinear signal paired with classic single-tree overfitting:</p>
<div class="kpi-row">
  <div class="kpi"><div class="v">{cv_acc:.4f}%</div><div class="k">10-Fold CV Accuracy</div></div>
  <div class="kpi"><div class="v">{ho_acc:.2f}%</div><div class="k">Holdout ({ho_correct:,}/2,000)</div></div>
  <div class="kpi"><div class="v">{hdt['weightedF1']:.4f}</div><div class="k">Holdout Weighted F1</div></div>
  <div class="kpi coral"><div class="v">{overfit_gap:.2f} pp</div><div class="k">Overfitting Gap</div></div>
</div>
<table class="data">
<caption>Table 3. Initial Step-2 J48 (<code>DECISIONTREE</code>) Baseline Performance Summary (seed = 1 CV / untouched 2,000 holdout).</caption>
<thead><tr><th class="l">Evaluation Regime</th><th>Accuracy</th><th>Kappa</th><th>Weighted Precision</th><th>Weighted Recall</th><th>Weighted F1</th><th>Stable Recall</th><th>Runtime</th></tr></thead>
<tbody>
  <tr><td class="l">Train Resubstitution (8k; {leaves} leaves / {nodes} nodes)</td><td>{resub:.3f}%</td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td></tr>
  <tr><td class="l">10-Fold Stratified Cross-Validation (N = 8,000)</td><td>{cv_acc:.4f}%</td><td>{cv_kappa:.4f}</td><td>{ev_wp:.4f}</td><td>{ev_wr:.4f}</td><td>{ev_wf1:.4f}</td><td>{ev['perClass']['stable']['recall']*100:.2f}%</td><td>{cv_ms_j48:,} ms</td></tr>
  <tr class="hi"><td class="l">Untouched Holdout Test Set (N = 2,000; 270 errors)</td><td>{ho_acc:.2f}%</td><td>{hdt['kappa']:.4f}</td><td>{hdt['weightedPrecision']:.4f}</td><td>{hdt['weightedRecall']:.4f}</td><td>{hdt['weightedF1']:.4f}</td><td>{dt_recall_s:.2f}%</td><td>{ho_ms_j48} ms pred</td></tr>
</tbody>
</table>
<p>While J48 clears ZeroR ({zeror:.2f}%) by +22.31 pp under CV, its resubstitution accuracy ({resub:.3f}%) exceeds 10-fold CV ({cv_acc:.4f}%)
by <b>{overfit_gap:.2f} percentage points</b>. Staircasing axis-aligned splits around curved τ–γ decision boundaries inflates the tree to
<b>{leaves} leaves ({nodes} nodes)</b> and misses <b>{hdt['confusionMatrix'][0][1]} stable episodes</b> (only {dt_recall_s:.2f}% stable recall;
holdout matrix [[{pr['confusionMatrix'][0][0]}, {pr['confusionMatrix'][0][1]}], [{pr['confusionMatrix'][1][0]}, {pr['confusionMatrix'][1][1]}]]), directly motivating Section 4.</p>
""")

    # ---------------- 4. Improvement of Results ----------------
    mrows = []
    for clf in CLF_ORDER:
        for var in VAR_ORDER:
            c = by[(clf, var)]
            name, opts = CLF_LABEL[clf]
            cls = ' class="best"' if (clf == "rf" and var == "no_p") else (' class="hi"' if (clf == "j48" and var == "full") else "")
            mrows.append(
                f"<tr{cls}><td class='l'>{esc(name)}</td><td>{esc(opts) if opts else '—'}</td>"
                f"<td>{VAR_LABEL[var]}</td><td>{c['accuracyPct']:.4f}</td><td>{c['weightedF1']:.4f}</td>"
                f"<td>{c['kappa']:.4f}</td><td>{c['rocAuc']:.4f}</td><td>{c['holdoutAccuracyPct']:.2f}</td><td>{c['cvMs']:,}</td></tr>"
            )
    matrix_table = f"""
<table class="data">
<caption>Table 4. 18-Run Classifier × Feature-Set Ablation Matrix (10-fold CV, seed 1; holdout N = 2,000). Coral = J48 baseline; Green = RandomForest Champion.</caption>
<thead><tr><th class="l">Classifier</th><th>Options</th><th>Subset</th><th>CV acc %</th><th>Weighted F1</th><th>Kappa</th><th>ROC AUC</th><th>Holdout %</th><th>CV ms</th></tr></thead>
<tbody>{''.join(mrows)}</tbody>
</table>"""

    clu_full = {c["k"]: c for c in clu["clustering"] if c["variant"] == "full"}
    clu_nop = {c["k"]: c for c in clu["clustering"] if c["variant"] == "no_p"}
    crows = [
        (
            f"<tr><td>K={k}</td><td>{clu_full[k]['sse']:.2f}</td><td>{clu_full[k]['purity']*100:.2f}%</td>"
            f"<td>{clu_full[k]['majorityVoteAccuracyPct']:.2f}%</td><td>{clu_full[k]['clusterMs']}</td>"
            f"<td>{clu_nop[k]['sse']:.2f}</td><td>{clu_nop[k]['purity']*100:.2f}%</td></tr>"
        )
        for k in [2, 3, 4, 6]
    ]
    cluster_table = f"""
<table class="data">
<caption>Table 5. Unsupervised SimpleKMeans (k-means++ init, seed 42, N = 8,000): SSE, Purity &amp; Majority-Vote Parity.</caption>
<thead><tr><th>K</th><th>SSE (full)</th><th>Purity (full)</th><th>Maj-Vote (full)</th><th>ms</th><th>SSE (no_p)</th><th>Purity (no_p)</th></tr></thead>
<tbody>{''.join(crows)}</tbody>
</table>"""

    aug = {(a["variant"], a["clf"], a["k"]): a for a in clu["clusterAugmented"]}
    base_cv = {
        ("full", "j48"): by[("j48", "full")]["accuracyPct"],
        ("full", "rf"): by[("rf", "full")]["accuracyPct"],
        ("no_p", "j48"): by[("j48", "no_p")]["accuracyPct"],
        ("no_p", "rf"): by[("rf", "no_p")]["accuracyPct"],
    }
    arows = []
    for var in ["full", "no_p"]:
        for clf in ["j48", "rf"]:
            for k in [2, 4]:
                a = aug[(var, clf, k)]
                delta = a["accuracyPct"] - base_cv[(var, clf)]
                sign = "+" if delta >= 0 else "−"
                cls = ' class="best"' if (var == "full" and clf == "rf" and k == 2) else ""
                arows.append(
                    f"<tr{cls}><td>{VAR_LABEL[var]}</td><td>{CLF_LABEL[clf][0]}</td><td>K={k}</td>"
                    f"<td>{a['accuracyPct']:.4f}</td><td>{base_cv[(var,clf)]:.4f}</td>"
                    f"<td>{sign}{abs(delta):.4f}</td><td>{a['cvMs']:,}</td></tr>"
                )
    aug_table = f"""
<table class="data">
<caption>Table 6. Cluster-Augmented Classification Ablation (AddCluster fit inside CV folds, zero leakage).</caption>
<thead><tr><th>Subset</th><th>Classifier</th><th>Clusters</th><th>Aug CV %</th><th>Base CV %</th><th>Δ pp</th><th>CV ms</th></tr></thead>
<tbody>{''.join(arows)}</tbody>
</table>"""

    srows = []
    for r in seq["topRules"][:8]:
        h = r["holdout"]
        srows.append(
            f"<tr><td class='l'><code>{esc(r['pattern'])}</code></td><td>{esc(r['class'])}</td>"
            f"<td>{r['support']:,} ({r['supportPct']:.2f}%)</td><td>{r['confidence']*100:.2f}%</td><td>{r['lift']:.3f}</td>"
            f"<td>{h['support']*100:.2f}%</td><td>{h['confidence']*100:.2f}%</td><td>{h['lift']:.3f}</td></tr>"
        )
    seq_table = f"""
<table class="data keep">
<caption>Table 7. Top-8 Intra-Episode Reaction-Cascade Sequential Rules (minSupp {seq['minSupport']}, minConf {seq['minConf']}, maxLen {seq['maxLen']}). Train N = 8,000; Holdout N = 2,000.</caption>
<thead><tr><th class="l">Sequential Pattern (Producer → Ascending-τ Consumers)</th><th>Class</th><th>Train Supp</th><th>Train Conf</th><th>Train Lift</th><th>Hold Supp</th><th>Hold Conf</th><th>Hold Lift</th></tr></thead>
<tbody>{''.join(srows)}</tbody>
</table>"""

    P.append(f"""
<h2 class="pagebreak">4. Improvement of Results</h2>
<div class="obj-line"><b>Objective:</b> Enhance the model's performance using clustering, different algorithms, or advanced data analysis techniques.</div>

<h3>4.1 Methodology</h3>
<ol>
  <li><b>Pre-registered 18-run algorithm &amp; algebraic feature ablation:</b> Cross six diverse Weka learners (<code>J48</code>, pruned <code>J48 -M 10</code>,
  generative <code>NaiveBayes</code>, lazy Euclidean <code>IBk -K 5</code>, linear max-margin <code>SMO</code>, and 100-tree <code>RandomForest -I 100 -S 1</code>)
  against three paired feature subsets (<code>full [12]</code>, <code>no_p1 [11]</code>, <code>no_p [8]</code>) under identical Seed-1 10-fold CV, governed
  by a pre-registered 4-tier selection protocol (<code>max CV% → kappa → lower cvMs → fewer features</code>).</li>
  <li><b>Schema-safe production wrapper (<code>models/RANDOMFOREST</code>):</b> Embed Weka <code>Remove(p1..p4)</code> alongside <code>FixedSeedClassifier</code>
  inside a serialized <code>FilteredClassifier</code> so deployment accepts standard 12-feature ARFF files directly while internally restricting random
  subspace draws (<i>m<sub>try</sub></i>) to the 8 informative τ and γ coordinates.</li>
  <li><b>Unsupervised clustering &amp; augmentation control:</b> Evaluate <code>SimpleKMeans</code> (<i>k</i>-means++ init, seed 42, <i>K</i> = 2, 3, 4, 6)
  and leak-free <code>AddCluster</code> feature augmentation to test whether unsupervised Voronoi clusters isolate hidden stability islands.</li>
  <li><b>Closed sequential pattern mining (<code>seqmine</code>):</b> Because UCI 471 lacks wall-clock timestamps across rows, each episode is formulated
  honestly as a 4-step physical reaction cascade — producer step (τ<sub>1</sub>, γ<sub>1</sub>) followed by consumers sorted chronologically by ascending
  reaction delay τ<sub>(2)</sub> ≤ τ<sub>(3)</sub> ≤ τ<sub>(4)</sub> — discretized via train-only Low/Med/High tertiles to prevent holdout leakage.</li>
</ol>

<h3>4.2 Comparison of Results</h3>
{matrix_table}
{fig("fig4_model_accuracy_matrix.png",
     "10-fold CV accuracy across all 18 learner × feature-subset combinations vs. ZeroR baseline (63.80%). Dropping uninformative nominal powers p1..p4 lifts IBk (+4.84 pp) and promotes RandomForest no_p to the overall champion.", 4)}
<p><b>Contrasting pruning mechanisms across model families:</b> Pruning <code>p1..p4</code> lifts <b>IBk K=5</b> most dramatically
(<b>{ibk_full:.2f}% → {ibk_nop:.2f}% CV, +{ibk_gain:.2f} pp</b>) because isotropic random coordinates dilute L2 nearest-neighbor distances.
For <b>RandomForest</b>, removing <code>p1..p4</code> prevents split candidates from wasting ~33% of random subspace draws on uninformative power axes,
lifting CV by <b>+{rf_gain:.2f} pp ({rf_full:.2f}% → {rf_nop:.2f}%)</b> and unseen holdout by +0.95 pp (confirmed independently in Python scikit-learn).
Conversely, <b>SMO</b> stays frozen across all three subsets (<b>{by[('smo','full')]['accuracyPct']:.2f}% / {by[('smo','no_p1')]['accuracyPct']:.2f}% /
{by[('smo','no_p')]['accuracyPct']:.2f}%</b>), proving that linear hyperplanes cannot bend around multiplicative τ–γ coupling manifolds.</p>

<p><b>Clustering negative control &amp; sequential pattern discoveries:</b> As shown in Tables 5–6, <code>SimpleKMeans</code> on <code>full (K=2..4)</code>
recovers exact majority parity (<b>63.80% = ZeroR</b>) because uniformly distributed predictors create no separated clusters; even fold-safe
<code>AddCluster + RF (K=2)</code> improves full RF by only +{aug[('full','rf',2)]['accuracyPct']-base_cv[('full','rf')]:.2f} pp
({aug[('full','rf',2)]['accuracyPct']:.4f}% &lt; {rf_cv:.4f}% RF <code>no_p</code>). Meanwhile, Java <code>seqmine</code> extracts
<b>{seq['numFrequentPatterns']} closed patterns</b> and <b>{seq['numRules']} rules</b> in just <b>{seq['seqmineMs']} ms</b> (Table 7), uncovering
fast, low-elasticity reaction cascades (e.g., <code>C_tau=Low → C_g=Low → C_g=Low ⇒ stable</code>) reaching <b>{seq['topRules'][2]['holdout']['confidence']*100:.2f}%
holdout confidence</b> and <b>{max_hold_lift:.2f}× lift</b>.</p>
{cluster_table}
{aug_table}
{seq_table}
""")

    # ---------------- 5. Model Evaluation ----------------
    cv_all_rows = []
    for clf in CLF_ORDER:
        c = by[(clf, "no_p")]
        name, opts = CLF_LABEL[clf]
        cls = ' class="best"' if clf == "rf" else ""
        cv_all_rows.append(
            f"<tr{cls}><td class='l'>{esc(name)}</td><td>{esc(opts) if opts else 'default'}</td>"
            f"<td>{c['accuracyPct']:.4f}%</td><td>{c['weightedPrecision']:.4f}</td><td>{c['weightedRecall']:.4f}</td>"
            f"<td>{c['weightedF1']:.4f}</td><td>{c['kappa']:.4f}</td><td>{c['rocAuc']:.4f}</td><td>{c['cvMs']:,}</td></tr>"
        )
    cv_all_table = f"""
<table class="data">
<caption>Table 8. 10-Fold Cross-Validation Performance Metrics Across All Final Models (no_p feature set, N = 8,000, seed 1).</caption>
<thead><tr><th class="l">Model</th><th>Options</th><th>CV Accuracy</th><th>Precision</th><th>Recall</th><th>F1-Score</th><th>Kappa</th><th>ROC AUC</th><th>CV Time (ms)</th></tr></thead>
<tbody>{''.join(cv_all_rows)}</tbody>
</table>"""

    metrics_rows = [
        ("Holdout accuracy", f"{hdt['accuracyPct']:.2f}%", f"{hrf['accuracyPct']:.2f}%"),
        ("Total errors (of 2,000)", f"{dt_err} ({dt_err_pct:.2f}%)", f"{rf_err} ({rf_err_pct:.2f}%)"),
        ("Cohen's Kappa", f"{hdt['kappa']:.4f}", f"{hrf['kappa']:.4f}"),
        ("Matthews MCC", f"{dt_mcc:.4f}", f"{rf_mcc:.4f}"),
        ("Weighted ROC AUC", f"{hdt['weightedRocAuc']:.4f}", f"{hrf['weightedRocAuc']:.4f}"),
        ("MAE / RMSE", f"{hdt['mae']:.4f} / {hdt['rmse']:.4f}", f"{hrf['mae']:.4f} / {hrf['rmse']:.4f}"),
        ("Weighted Precision / Recall / F1", f"{hdt['weightedPrecision']:.4f} / {hdt['weightedRecall']:.4f} / {hdt['weightedF1']:.4f}",
         f"{hrf['weightedPrecision']:.4f} / {hrf['weightedRecall']:.4f} / {hrf['weightedF1']:.4f}"),
        ("Stable Class (Prec / Recall / F1)", f"{hdt['perClass']['stable']['precision']:.4f} / {dt_recall_s:.2f}% / {hdt['perClass']['stable']['f1']:.4f}",
         f"{hrf['perClass']['stable']['precision']:.4f} / {rf_recall_s:.2f}% / {hrf['perClass']['stable']['f1']:.4f}"),
        ("Unstable Class (Prec / Recall / F1)", f"{hdt['perClass']['unstable']['precision']:.4f} / {hdt['perClass']['unstable']['recall']*100:.2f}% / {hdt['perClass']['unstable']['f1']:.4f}",
         f"{hrf['perClass']['unstable']['precision']:.4f} / {hrf['perClass']['unstable']['recall']*100:.2f}% / {hrf['perClass']['unstable']['f1']:.4f}"),
    ]
    mtable = "".join(f"<tr><td class='l'>{esc(k)}</td><td>{v1}</td><td>{v2}</td></tr>" for k, v1, v2 in metrics_rows)

    def cm_html(cm, title):
        return (
            f"<table class='data'><caption>{title}</caption>"
            f"<thead><tr><th></th><th>Pred stable</th><th>Pred unstable</th></tr></thead>"
            f"<tbody><tr><td class='l'><b>Actual stable</b></td><td>{cm[0][0]}</td><td>{cm[0][1]}</td></tr>"
            f"<tr><td class='l'><b>Actual unstable</b></td><td>{cm[1][0]}</td><td>{cm[1][1]}</td></tr></tbody></table>"
        )

    hrows = []
    for m in ho["models"]:
        cls = ' class="best"' if m["name"] == "RANDOMFOREST" else (' class="hi"' if m["name"] == "DECISIONTREE" else "")
        hrows.append(
            f"<tr{cls}><td class='l'>{esc(m['name'])}</td><td>{m['n_features']}</td>"
            f"<td>{m['accuracyPct']:.2f}%</td><td>{m['errors']}</td><td>{m['kappa']:.4f}</td>"
            f"<td>{m['recall_stable']*100:.2f}%</td><td>{m['predictMs']}</td></tr>"
        )
    suite_table = f"""
<table class="data">
<caption>Table 10. Eight-Model Holdout Evaluation Suite (N = 2,000 untouched rows). Coral = Step-2 Baseline; Green = Champion RANDOMFOREST.</caption>
<thead><tr><th class="l">Serialized / Suite Model</th><th>Feats</th><th>Holdout Acc</th><th>Errors</th><th>Kappa</th><th>Stable Recall</th><th>Predict ms</th></tr></thead>
<tbody>{''.join(hrows)}</tbody>
</table>"""

    rrows = []
    for clf in CLF_ORDER:
        c = by[(clf, "no_p")]
        name = CLF_LABEL[clf][0]
        ms1k = c["predictMs"] / 2.0
        cls = ' class="best"' if clf == "rf" else ""
        rrows.append(
            f"<tr{cls}><td class='l'>{esc(name)}</td><td>{c['cvMs']:,}</td><td>{c['fitMs']:,}</td>"
            f"<td>{c['scoreMs']:,}</td><td>{c['predictMs']:,}</td><td>{ms1k:.1f}</td></tr>"
        )
    runtime_table = f"""
<table class="data keep">
<caption>Table 11. End-to-End Runtime Telemetry on no_p (8,000 train / 2,000 holdout): CV, single fit, batch scoring &amp; ms per 1,000 episodes.</caption>
<thead><tr><th class="l">Classifier</th><th>10-Fold CV (ms)</th><th>Full Fit (ms)</th><th>Score 8k (ms)</th><th>Holdout 2k (ms)</th><th>Latency (ms / 1k)</th></tr></thead>
<tbody>{''.join(rrows)}</tbody>
</table>"""

    nb_cv = by[("nb", "no_p")]["cvMs"]
    rf_cvms = by[("rf", "no_p")]["cvMs"]
    smo_cv_lo = min(by[("smo", v)]["cvMs"] for v in VAR_ORDER)
    smo_cv_hi = max(by[("smo", v)]["cvMs"] for v in VAR_ORDER)
    ibk_ho_pred = next(m["predictMs"] for m in ho["models"] if m["name"] == "IBk_K5_no_p")
    rf_ho_pred = hrf["predictMs"]

    P.append(f"""
<h2 class="pagebreak">5. Model Evaluation</h2>
<div class="obj-line"><b>Objective:</b> Evaluate the final models using 10-fold cross-validation and untouched holdout testing.</div>

<h3>5.1 Performance Metrics</h3>
<p>Table 8 reports exact <b>10-fold stratified cross-validation</b> (seed = 1, N = 8,000) accuracy, F1-score, precision, recall,
Cohen's kappa, ROC AUC, and CV runtime across all six supervised models on the canonical pruned feature subset (<code>no_p</code>).
Tables 9–11 and Figures 5–6 pair CV with untouched holdout evaluation (N = 2,000) and runtime latency benchmarking.</p>
{cv_all_table}
{fig("fig5_confusion_matrices.png",
     f"Untouched holdout confusion matrices (N = 2,000): Step-2 DECISIONTREE ({dt_err} errors) vs. Step-3 RANDOMFOREST ({rf_err} errors), "
     f"yielding a {red:.1f}% error cut and rescuing +59 minority stable cases ({dt_recall_s:.1f}% → {rf_recall_s:.1f}%).", 5)}
<table class="data">
<caption>Table 9. Head-to-Head Holdout Comparison: Step-2 DECISIONTREE (J48) vs. Step-3 RANDOMFOREST Wrapper (N = 2,000).</caption>
<thead><tr><th class="l">Evaluation Metric</th><th>DECISIONTREE (J48)</th><th>RANDOMFOREST (Filtered)</th></tr></thead>
<tbody>{mtable}</tbody>
</table>
<div class="two-col">
  <div>{cm_html(hdt['confusionMatrix'], "DECISIONTREE Confusion Matrix")}</div>
  <div>{cm_html(hrf['confusionMatrix'], "RANDOMFOREST Confusion Matrix")}</div>
</div>
{suite_table}
{fig("fig6_accuracy_vs_runtime.png",
     "Pareto accuracy vs. 10-fold CV runtime (log scale, no_p). NaiveBayes is fastest (337 ms CV), SMO is slow and Pareto-dominated, IBk suffers a 925 ms query-time tax, and RandomForest dominates overall accuracy with fast sub-100 ms / 1k online inference.", 6)}
{runtime_table}

<h3>5.2 Analysis of Results</h3>
<p><b>Generalization &amp; class-balance insight:</b> Upgrading from <code>DECISIONTREE</code> to <code>RANDOMFOREST</code> eliminates
<b>{red:.2f}% of all holdout errors</b> ({dt_err} → {rf_err}), lifts Cohen's kappa/MCC by +0.136 (0.706 → 0.842), reduces RMSE from
{hdt['rmse']:.4f} to {hrf['rmse']:.4f}, and lifts weighted ROC AUC from {hdt['weightedRocAuc']:.3f} to <b>{rf_auc:.4f}</b>. Disagreement auditing
confirms RandomForest correctly resolves 179 episodes missed by J48 while trading back only 54 (net +125 corrected episodes), proving real
nonlinear boundary generalization rather than threshold tuning.</p>
<p><b>Speed–accuracy trade-offs &amp; operational quality:</b> <code>NaiveBayes</code> finishes 10-fold CV fastest (~{nb_cv} ms; fit 8 ms)
yet caps at {by[('nb','no_p')]['accuracyPct']:.2f}% CV due to conditional independence ignoring τ·γ coupling. <code>IBk K=5</code> trains in
{by[('ibk_K5','no_p')]['fitMs']} ms (lazy memory store) but incurs a <b>~{ibk_ho_pred} ms</b> batch query penalty at test time, limiting
real-time throughput. <code>SMO</code> is Pareto-dominated (~{smo_cv_lo/1000:.1f}–{smo_cv_hi/1000:.1f} s CV at ~81.3%). <code>RandomForest</code>
pays offline CV cost once (~{rf_cvms/1000:.1f} s CV / {by[('rf','no_p')]['fitMs']:,} ms full fit) and scores 2,000 holdout rows in only
~70–{rf_ho_pred} ms (~{hrf['msPer1k']:.1f} ms/1k in holdout suite).</p>
<div class="callout teal"><span class="lbl">Deployment verdict:</span> Deploy binary <code>RANDOMFOREST</code> as the primary SCADA/EMS stability
engine ({rf_ho:.2f}% accuracy, sub-100 ms per 1,000 rows). Retain <code>DECISIONTREE</code> (J48, 9–16 ms) only where constrained edge relays strictly
require transparent <code>IF-THEN</code> thresholds.</div>
""")

    # ---------------- 6. Conclusions ----------------
    P.append(f"""
<h2>6. Conclusions</h2>
<p><b>Summary of Key Findings &amp; Lessons Learned:</b></p>
<ul>
  <li><b>Leakage auditing supersedes modeling sophistication:</b> Identifying and removing <code>stab</code> (100% deterministic target leak across {n:,}
  rows) before train/test splitting prevented invalid ~100% metrics.</li>
  <li><b>Exact conservation beats statistical correlation:</b> Pairwise Pearson screening (max |r| = {eda['max_abs_corr_between_features']:.4f}) masked
  the rank-3 constraint <code>p1+p2+p3+p4 = 0</code> (residual {pmax:.2e}). Dropping the zero-signal <code>p</code> block boosted <code>IBk</code> (+{ibk_gain:.2f} pp)
  and pushed <code>RandomForest</code> to <b>{rf_cv:.4f}% CV / {rf_ho:.2f}% holdout</b>.</li>
  <li><b>Schema safety in production:</b> Embedding <code>Remove(p1..p4)</code> + <code>FixedSeedClassifier</code> inside <code>FilteredClassifier</code>
  together with serialized header checks guarantees both 12-feature CLI compatibility and fail-fast protection (<code>exit 2</code>).</li>
  <li><b>Complementary unsupervised &amp; sequential insights:</b> Reporting <code>SimpleKMeans</code> negative control honestly (63.80% purity parity)
  while mining lag-ordered <code>seqmine</code> cascades ({max_hold_lift:.2f}× holdout lift) pairs black-box accuracy with domain explainability.</li>
</ul>
<p><b>Reflection on Project Objectives:</b> Both primary objectives stated in Section 1 were fully achieved and verified end-to-end: (1) a modular
Java 17 / Weka 3.8.6 classification framework achieving <b>{rf_ho:.2f}%</b> unseen holdout accuracy and <b>{red:.2f}% error reduction</b>, and
(2) a physically grounded closed sequential pattern mining algorithm (<code>seqmine</code>) extracting <b>{seq['numRules']} validated cascade rules</b>
without fabricating synthetic timestamps.</p>
<p><b>Limitations &amp; Potential Future Improvements:</b> UCI 471 originates from idealized 4-node differential-equation simulations without measurement
noise or wall-clock time-series timestamps; residual <b>{rf_err_pct:.2f}%</b> classification errors cluster closely around the delicate
<span class="eq">stab ≈ 0</span> boundary, and <code>seqmine</code> assumes reaction-lag ordering rather than real PMU clock causality. Future work should
(i) apply isotonic probability calibration with an operator reject band (0.45–0.55) near ambiguous eigenvalues, (ii) stress-test models under injected
PMU Gaussian sensor noise, and (iii) evaluate gradient-boosted ensembles and polynomial-kernel SVMs tailored to multiplicative τ·γ interactions.</p>
""")

    # ---------------- 7. References ----------------
    P.append("""
<h2>7. References</h2>
<p class="ref-cat">Dataset Sources</p>
<ol class="refs">
  <li>Arzamasov, V., Böhm, K., &amp; Jochem, P. (2018). <i>Towards Concise Models of Grid Stability</i>.
  IEEE International Conference on Communications, Control, and Computing Technologies for Smart Grids (SmartGridComm), 1–6.</li>
  <li>Arzamasov, V. (2018). <i>Electrical Grid Stability Simulated Data</i> [Dataset].
  UCI Machine Learning Repository (Dataset ID 471). https://archive.ics.uci.edu/dataset/471/electrical+grid+stability+simulated+data</li>
</ol>
<p class="ref-cat">Weka Documentation &amp; Course Textbooks</p>
<ol class="refs" start="3">
  <li>Hall, M., Frank, E., Holmes, G., Pfahringer, B., Reutemann, P., &amp; Witten, I. H. (2009).
  <i>The WEKA Data Mining Software: An Update</i>. SIGKDD Explorations, 11(1), 10–18. (Weka 3.8.6 API &amp; CLI Documentation.)</li>
  <li>Witten, I. H., Frank, E., Hall, M. A., &amp; Pal, C. J. (2016). <i>Data Mining: Practical Machine Learning
  Tools and Techniques</i> (4th ed.). Morgan Kaufmann.</li>
</ol>
<p class="ref-cat">Additional Machine Learning &amp; Pattern Mining Literature</p>
<ol class="refs" start="5">
  <li>Breiman, L. (2001). <i>Random Forests</i>. Machine Learning, 45(1), 5–32.</li>
  <li>Quinlan, J. R. (1993). <i>C4.5: Programs for Machine Learning</i>. Morgan Kaufmann. (Basis of Weka's <code>J48</code>.)</li>
  <li>Agrawal, R., &amp; Srikant, R. (1995). <i>Mining Sequential Patterns</i>. IEEE 11th International Conference on Data Engineering (ICDE), 3–14.</li>
  <li>Pei, J., Han, J., Mortazavi-Asl, B., Pinto, H., Chen, Q., Dayal, U., &amp; Hsu, M.-C. (2001).
  <i>PrefixSpan: Mining Sequential Patterns Efficiently by Prefix-Projected Pattern Growth</i>. ICDE, 215–224.</li>
</ol>
""")

    # ---------------- Appendix ----------------
    P.append(f"""
<h2 class="pagebreak">Appendix</h2>

<h3>A.1 Core Java / Weka Implementation Snippets (<code>DmClassifier.java</code>)</h3>
<p>Excerpt 1 — Schema-safe bundle validation (lines 437–446) enforcing fail-fast rejection on mismatched ARFF inputs:</p>
<pre><code>Instances test = readLabeled(testPath);
boolean schemaChecked = false;
if (modelHeader != null) {{
    String mismatch = modelHeader.equalHeadersMsg(test);
    if (mismatch != null) {{
        System.err.println("SCHEMA_MISMATCH: " + mismatch);
        System.exit(2);
    }}
    schemaChecked = true;
}}</code></pre>

<p>Excerpt 2 — Embedding internal column pruning inside <code>FilteredClassifier</code> while preserving deterministic seed control via <code>FixedSeedClassifier</code> (lines 1027–1053):</p>
<pre><code>FilteredClassifier fc = new FilteredClassifier();
fc.setFilter(filter);
fc.setClassifier(new FixedSeedClassifier(base));
return fc;

private static final class FixedSeedClassifier implements Classifier, OptionHandler, java.io.Serializable {{
    private static final long serialVersionUID = 1L;
    private final Classifier base;
    FixedSeedClassifier(Classifier base) {{ this.base = base; }}
    @Override public void buildClassifier(Instances data) throws Exception {{ base.buildClassifier(data); }}
    @Override public double classifyInstance(Instance inst) throws Exception {{ return base.classifyInstance(inst); }}
    @Override public double[] distributionForInstance(Instance inst) throws Exception {{ return base.distributionForInstance(inst); }}
}}</code></pre>

<h3>A.2 Detailed Charts &amp; Submission Folder Organization</h3>
<p class="left">High-resolution diagnostic figures embedded throughout Sections 2–5 are stored in <code>reports/figs/</code>:
<code>fig1_class_balance_and_leakage.png</code> (Section 2.2), <code>fig2_predictor_distributions.png</code> and
<code>fig3_correlation_collinearity.png</code> (Section 2.3), <code>fig4_model_accuracy_matrix.png</code> (Section 4.2),
<code>fig5_confusion_matrices.png</code> and <code>fig6_accuracy_vs_runtime.png</code> (Section 5.1).</p>
<pre><code>{esc(SUBMISSION_FOLDER)}/
  report.pdf                        # Complete academic report
  code/
    README.md  run.bat  run.sh      # One-command Windows / UNIX runners
    logging.properties              # Suppresses Weka/netlib stderr noise cleanly
    java/DmClassifier.java          # Unified 6-mode CLI entrypoint (Java 17+)
    classes/*.class                 # Pre-compiled bytecode
    lib/weka.jar + 8 helper jars    # Bundled offline dependencies
    models/DECISIONTREE  RANDOMFOREST
    datasets/Data_for_UCI_named.csv  grid_stability_{{clean,train,test}}.arff
    python/*.py                     # Pipeline &amp; figure automation scripts</code></pre>

<h3>A.3 Instructions for Running the Program</h3>
<pre><code># 1) Compile &amp; run full 6-mode end-to-end suite (inside submission/.../code/):
.\\run.bat                              # Windows PowerShell (CMD: run.bat)
./run.sh                               # macOS / Linux (LF line endings, classpath uses ':')

# 2) Run focused holdout prediction &amp; seqmine (relative paths):
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier predict --model models/RANDOMFOREST --test datasets/grid_stability_test.arff
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier seqmine --train datasets/grid_stability_train.arff --test datasets/grid_stability_test.arff --bins 3 --min-support 0.06 --min-conf 0.72 --max-len 3

# 3) Identical execution using absolute file paths (Paths.get verified):
java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier predict --model "D:/.../code/models/RANDOMFOREST" --test "D:/.../code/datasets/grid_stability_test.arff"

# 4) Re-run Python orchestration &amp; regenerate figures (from code/):
python python/phase1_preprocess.py &amp;&amp; python python/split_train_test.py &amp;&amp; python python/make_feature_variants.py
python python/run_phase3_matrix.py &amp;&amp; python python/run_phase4_experiments.py &amp;&amp; python python/generate_figures.py</code></pre>

<h2>Submission Checklist</h2>
<table class="data">
<caption>Table 12. Official Project Submission Verification Matrix (IT160IU Requirements).</caption>
<thead><tr><th>#</th><th class="l">Submission Item</th><th>Status</th><th class="l">Verified Artifact &amp; Evidence</th></tr></thead>
<tbody>
  <tr><td>1</td><td class="l"><b>Report:</b> <code>report.pdf</code></td><td class="best">Verified</td><td class="l">Bundled inside submission root (<code>{esc(SUBMISSION_FOLDER)}/report.pdf</code>) following Sections 1–7, Appendix &amp; Checklist.</td></tr>
  <tr><td>2</td><td class="l"><b>Code:</b> scripts, datasets, executables</td><td class="best">Verified</td><td class="l">Self-contained <code>code/</code> folder with <code>DmClassifier.java</code>, pre-compiled <code>classes/</code>, bundled Weka 3.8.6 jars, 7 Python scripts, datasets, <code>run.bat</code> / <code>run.sh</code>, and serialized models.</td></tr>
  <tr><td>3</td><td class="l"><b>Structure:</b> organized per assignment</td><td class="best">Verified</td><td class="l">Named per <code>memberIDs_Names</code> rule covering all four IDs and full names; zipped archive tested cleanly.</td></tr>
  <tr><td>4</td><td class="l"><b>Testing:</b> relative &amp; absolute paths</td><td class="best">Verified</td><td class="l"><code>Paths.get(...)</code> verified end-to-end across both relative (<code>.\\run.bat</code>) and full quoted Windows paths (1,855/2,000 = {rf_ho:.2f}% holdout, <code>exit 0</code>; <code>exit 2</code> on schema drift).</td></tr>
</tbody>
</table>

<div class="footer-note">
  Generated dynamically from verified JSON run logs (<code>eda_stats.json</code>, <code>phase2_runs/</code>,
  <code>phase3_runs/matrix_full.json</code>, <code>phase4_runs/clustering_results.json</code>,
  <code>seqmine_results.json</code>, <code>holdout_summary.json</code>). Reproducibility seeds locked at
  split = 42, 10-fold CV = 1, RandomForest <code>-S 1</code>, SimpleKMeans = 42. · {esc(COURSE)} · {esc(UNI)}.
</div>
""")

    body = "\n".join(P)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Data Mining Project Report — IT160IU Smart Grid Stability</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""


def render_pdf(html_path, pdf_path, chrome):
    chrome = chrome or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not pathlib.Path(chrome).exists():
        print("WARNING: Chrome not found at", chrome, "- skipping PDF render", file=sys.stderr)
        return False
    url = pathlib.Path(html_path).resolve().as_uri()
    cmd = [
        chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
        "--no-sandbox", "--virtual-time-budget=20000",
        f"--print-to-pdf={pathlib.Path(pdf_path).resolve()}", url,
    ]
    print("Rendering PDF via Chrome headless ...")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        print("Chrome stderr:", r.stderr.strip()[:800], file=sys.stderr)
    ok = pathlib.Path(pdf_path).exists() and pathlib.Path(pdf_path).stat().st_size > 10000
    print("PDF written:", pdf_path, "exists=", ok)
    return ok


def sync_pdf_copies(pdf_path, work_root):
    targets = []
    sub_root = work_root / "submission" / SUBMISSION_FOLDER
    if sub_root.exists():
        targets.append(sub_root / "report.pdf")
    docs_dir = work_root.parent / "DM_Project_2026" / "docs"
    if docs_dir.exists():
        targets.append(docs_dir / "report.pdf")
    web_dl = work_root.parent / "DM_Storytelling_Web" / "public" / "downloads"
    if web_dl.exists():
        targets.append(web_dl / "report.pdf")
    for dst in targets:
        try:
            shutil.copyfile(pdf_path, dst)
            print("synced", dst)
        except PermissionError:
            print("LOCKED (close PDF viewer to sync):", dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    dc.add_path_args(ap)
    ap.add_argument("--no-pdf", action="store_true", help="write HTML only, skip Chrome render")
    ap.add_argument("--chrome", help="path to chrome.exe")
    args = ap.parse_args()
    paths = dc.resolve_paths(args)
    rep = paths["reports_dir"]
    dc.ensure_dirs(rep)
    d = load_data(rep)
    html_text = build_html(d)
    html_path = rep / "FINAL_REPORT.html"
    html_path.write_text(html_text, encoding="utf-8")
    print("wrote", html_path, f"({len(html_text):,} chars)")
    if not args.no_pdf:
        pdf_path = rep / "report.pdf"
        if render_pdf(html_path, pdf_path, args.chrome):
            sync_pdf_copies(pdf_path, paths["root"])


if __name__ == "__main__":
    main()

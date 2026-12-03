"""Render all 10 publication SVG figures onto a crisp pure-white IBM Carbon canvas.

Reuses the verified data-driven SVG builders from ``slide_deck_editorial.py``
(plus a native light-theme 4-stage Java CLI pipeline SVG), remaps palette colors
to IBM Carbon Light (#FFFFFF canvas, #F4F4F4 surfaces, #0F62FE IBM Blue,
#DA1E28 semantic Red, #161616 charcoal, #E0E0E0 hairlines) and unifies fonts
to ``Segoe UI Light`` / ``Segoe UI Semilight``, then rasterizes at 2x scale
via headless Chrome into ``reports/slide_figs_white/``.
"""

from __future__ import annotations

import argparse
import html
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

import generate_report as gr
import generate_slides as gs
import slide_deck_editorial as sde

CHROME_CANDIDATES = [
    pathlib.Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

_HEX_REMAP = {
    "#F6F4EF": "#FFFFFF",
    "#EFECE4": "#F4F4F4",
    "#EDE9DF": "#F4F4F4",
    "#D6D1C4": "#E0E0E0",
    "#111315": "#161616",
    "#181B1F": "#F4F4F4",
    "#2A2F36": "#E0E0E0",
    "#4A4E54": "#525252",
    "#686D75": "#8D8D8D",
    "#6E737B": "#8D8D8D",
    "#7A828C": "#A8A8A8",
    "#0B6E63": "#0F62FE",
    "#2DD4BF": "#0F62FE",
    "#E3F1EE": "#EDF5FF",
    "#C83E2B": "#DA1E28",
    "#F87171": "#DA1E28",
    "#F9E6E3": "#FFF1F1",
    "#FAE9E6": "#FFF1F1",
}


def find_browser() -> pathlib.Path:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Neither Google Chrome nor Microsoft Edge found for headless SVG capture.")


def remap_svg_ibm_white(svg_str: str) -> str:
    """Remap colors and fonts inside an SVG string to pure-white IBM Carbon Light."""
    out = svg_str
    for old_hex, new_hex in _HEX_REMAP.items():
        out = re.sub(re.escape(old_hex), new_hex, out, flags=re.IGNORECASE)

    # Remap fonts strictly to Windows native thin pair
    out = out.replace("Source Serif 4,Georgia,serif", "'Segoe UI Light','Segoe UI',sans-serif")
    out = out.replace("Plus Jakarta Sans,sans-serif", "'Segoe UI Semilight','Segoe UI',sans-serif")
    out = out.replace("JetBrains Mono,monospace", "'Segoe UI Semilight','Segoe UI',sans-serif")
    out = re.sub(r'font-weight="700"', 'font-weight="600"', out)
    return out


def svg_pipeline_arch_white(F: dict) -> str:
    """Pure-white IBM Carbon 4-stage pipeline schematic for Slide 05."""
    W, H = 1168, 184
    stages = [
        ("01", "Input schema", "Data_for_UCI_named.csv -> ARFF", f"{F['n_full']} numeric + nominal stabf", "", False),
        ("02", "DmClassifier.java CLI", "Single modular Java entrypoint", "preprocess / train / eval", "predict / cluster / seqmine", True),
        ("03", f"Weka {F['weka']} core", "FilteredClassifier wrapper", "FixedSeedClassifier (-S 1 lock)", "", False),
        ("04", "Artifact & telemetry", "SerializationHelper.writeAll", "{Model, Header} + JSON logs", "", True),
    ]
    bw, gap = 256, 48
    elems = [
        '<defs><marker id="arr-arch-w" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#0F62FE"/></marker></defs>'
    ]
    for i, (num_s, title, line1, line2, line3, accent) in enumerate(stages):
        x = i * (bw + gap)
        fill = "#EDF5FF" if i == 3 else "#F4F4F4"
        stroke = "#0F62FE" if accent else "#E0E0E0"
        elems.append(f'<rect x="{x}" y="10" width="{bw}" height="162" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
        if accent:
            elems.append(f'<rect x="{x}" y="10" width="{bw}" height="3" fill="#0F62FE"/>')
        elems.append(f'<text x="{x+18}" y="38" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#0F62FE">Stage {num_s}</text>')
        elems.append(f'<text x="{x+18}" y="68" font-family="\'Segoe UI Light\',sans-serif" font-size="21" font-weight="300" fill="#161616">{html.escape(title)}</text>')
        elems.append(f'<text x="{x+18}" y="100" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#525252">{html.escape(line1)}</text>')
        elems.append(f'<text x="{x+18}" y="128" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" fill="{"#0043CE" if i == 3 else "#525252"}">{html.escape(line2)}</text>')
        if line3:
            elems.append(f'<text x="{x+18}" y="148" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" fill="#525252">{html.escape(line3)}</text>')
        if i < 3:
            ax0, ax1 = x + bw + 6, x + bw + gap - 8
            elems.append(f'<line x1="{ax0}" y1="91" x2="{ax1}" y2="91" stroke="#0F62FE" stroke-width="1.6" marker-end="url(#arr-arch-w)"/>')

    return f'<svg id="svg-arch" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img">{"".join(elems)}</svg>'


def _algo_svg_wrap(svg_id: str, w: int, h: int, body: list[str]) -> str:
    return (
        f'<svg id="{svg_id}" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet" role="img">'
        + "".join(body)
        + "</svg>"
    )


def svg_algo_j48(F: dict) -> str:
    """ZeroR floor + J48 axis-aligned staircase vs curved boundary & 97.63% -> 86.11% overfit bars."""
    W, H = 1160, 560
    el = [
        '<rect x="0" y="0" width="1160" height="560" fill="#FFFFFF"/>',
        # Left panel: axis-aligned cuts vs curved manifold
        '<rect x="12" y="12" width="548" height="536" fill="#F4F4F4" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="34" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Why J48 needs 367 leaves</text>',
        '<text x="34" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Axis-aligned splits staircase around curved (tau, gamma) boundary</text>',
        '<rect x="44" y="92" width="484" height="390" fill="#FFFFFF" stroke="#E0E0E0"/>',
        # Axes
        '<line x1="76" y1="450" x2="508" y2="450" stroke="#161616" stroke-width="1.5"/>',
        '<line x1="76" y1="112" x2="76" y2="450" stroke="#161616" stroke-width="1.5"/>',
        '<text x="292" y="474" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#525252">Reaction lag tau (s)</text>',
        '<text x="58" y="280" text-anchor="middle" transform="rotate(-90 58 280)" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#525252">Price elasticity gamma (s^-1)</text>',
        # Stable curve region (smooth hyperbola-like corner)
        '<path d="M 76 140 Q 220 295 480 415 L 480 450 L 76 450 Z" fill="#EDF5FF" stroke="none"/>',
        '<path d="M 76 140 Q 220 295 480 415" fill="none" stroke="#0F62FE" stroke-width="2.6"/>',
        '<text x="160" y="395" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#0043CE">True Stable Zone (36.2%)</text>',
        '<text x="330" y="178" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#DA1E28">Unstable Zone (63.8%)</text>',
        # Axis-aligned red staircase approximation
        '<path d="M 76 155 H 148 V 225 H 218 V 285 H 295 V 342 H 382 V 392 H 480" fill="none" stroke="#DA1E28" stroke-width="2.4" stroke-dasharray="7 5"/>',
        '<text x="260" y="238" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" font-weight="600" fill="#DA1E28">J48 staircase (367 leaves / 733 nodes)</text>',
        '<text x="34" y="520" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#161616">Each step cuts 1 feature at a time -&gt; memorizes local training noise</text>',
        # Right panel: Accuracy comparison bars (zero-baselined)
        '<rect x="580" y="12" width="568" height="536" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="606" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Overfitting gap vs ZeroR floor</text>',
        '<text x="606" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Zero-baselined accuracy (%) on 12 clean features (DECISIONTREE)</text>',
    ]
    x0, y0, bw_max = 606, 128, 430
    # ZeroR dashed vertical line at 63.80%
    zx = x0 + 0.6380 * bw_max
    el.append(f'<line x1="{zx:.1f}" y1="108" x2="{zx:.1f}" y2="438" stroke="#8D8D8D" stroke-width="1.6" stroke-dasharray="6 4"/>')
    el.append(f'<text x="{zx:.1f}" y="100" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" font-weight="600" fill="#525252">ZeroR majority floor: {F["zeror"]}</text>')

    bars = [
        ("Train Resubstitution", 97.625, "#DA1E28", f"{F['j48_resub']} (memorized — do not report)"),
        ("10-Fold CV (seed 1)", 86.1125, "#161616", f"{F['j48_cv']} (κ = {F['j48_kappa']})"),
        ("Unseen Holdout (2k)", 86.50, "#0F62FE", f"{F['j48_ho']} (270 errors, AUC {F['dt']['auc']})"),
    ]
    for bi, (lbl, pct, col, note_s) in enumerate(bars):
        by = y0 + bi * 102
        bw = (pct / 100.0) * bw_max
        el.append(f'<text x="{x0}" y="{by}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="14" font-weight="600" fill="#161616">{html.escape(lbl)}</text>')
        el.append(f'<rect x="{x0}" y="{by + 12}" width="{bw_max}" height="34" fill="#F4F4F4" stroke="#E0E0E0"/>')
        el.append(f'<rect x="{x0}" y="{by + 12}" width="{bw:.1f}" height="34" fill="{col}"/>')
        el.append(f'<text x="{x0}" y="{by + 64}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" font-weight="600" fill="{col}">{html.escape(note_s)}</text>')

    # Gap callout bracket between 97.63 and 86.11
    rx1 = x0 + 0.97625 * bw_max
    rx2 = x0 + 0.861125 * bw_max
    el.append(f'<line x1="{rx2:.1f}" y1="196" x2="{rx1:.1f}" y2="196" stroke="#DA1E28" stroke-width="2"/>')
    el.append(f'<line x1="{rx2:.1f}" y1="189" x2="{rx2:.1f}" y2="203" stroke="#DA1E28" stroke-width="2"/>')
    el.append(f'<line x1="{rx1:.1f}" y1="189" x2="{rx1:.1f}" y2="203" stroke="#DA1E28" stroke-width="2"/>')
    el.append(f'<text x="{(rx1+rx2)/2:.1f}" y="216" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" font-weight="600" fill="#DA1E28">-{F["gap"]} pp gap</text>')

    el.append('<rect x="606" y="446" width="516" height="78" fill="#FFF1F1" stroke="#DA1E28" stroke-width="1"/>')
    el.append(f'<text x="624" y="476" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#DA1E28">Step 2 Diagnosis: J48 stable recall drops to {F["dt"]["srec"]} (143 false alarms)</text>')
    el.append('<text x="624" y="502" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#161616">Direct motivation for Step 3: prune p1..p4 and upgrade to RandomForest.</text>')
    return _algo_svg_wrap("svg-algo-j48", W, H, el)


def svg_algo_nb(d: dict, F: dict) -> str:
    """NaiveBayes Gaussian likelihood overlap + 3-subset accuracy & 337 ms fastest CV."""
    W, H = 1160, 560
    by = {(c["clf"], c["variant"]): c for c in d["matrix"]["cells"]}
    el = [
        '<rect x="0" y="0" width="1160" height="560" fill="#FFFFFF"/>',
        '<rect x="12" y="12" width="548" height="536" fill="#F4F4F4" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="34" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Gaussian Independence Assumption</text>',
        '<text x="34" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Models each feature x_i independently as a single bell curve per class</text>',
        '<rect x="44" y="92" width="484" height="330" fill="#FFFFFF" stroke="#E0E0E0"/>',
        '<line x1="74" y1="382" x2="500" y2="382" stroke="#161616" stroke-width="1.5"/>',
        '<text x="287" y="406" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#525252">Single feature axis x_i (ignores tau * gamma cross-coupling)</text>',
        # Two smooth Gaussian bell curves
        '<path d="M 85 382 C 130 380, 155 150, 225 150 C 295 150, 320 380, 365 382 Z" fill="#EDF5FF" fill-opacity="0.85" stroke="#0F62FE" stroke-width="2.4"/>',
        '<path d="M 190 382 C 235 380, 275 180, 345 180 C 415 180, 445 380, 490 382 Z" fill="#FFF1F1" fill-opacity="0.65" stroke="#DA1E28" stroke-width="2.4"/>',
        '<text x="210" y="136" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#0043CE">P(x_i | stable)</text>',
        '<text x="360" y="168" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#DA1E28">P(x_i | unstable)</text>',
        '<rect x="44" y="438" width="484" height="86" fill="#FFFFFF" stroke="#E0E0E0"/>',
        '<text x="62" y="466" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#161616">P(stabf | x) proportional to P(stabf) * Product P(x_i | stabf)</text>',
        '<text x="62" y="494" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#525252">Blind to multiplicative interactions between reaction lag tau and elasticity gamma.</text>',
        # Right panel: NB metrics
        '<rect x="580" y="12" width="568" height="536" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="606" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">NaiveBayes across 3 feature subsets</text>',
        '<text x="606" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Fastest 10-fold CV across all 6 learners (337 ms on no_p)</text>',
    ]
    rows = [
        ("full (12 features) CV", by[("nb", "full")]["accuracyPct"], "#525252", f"{by[('nb','full')]['accuracyPct']:.2f}% CV  |  {by[('nb','full')]['holdoutAccuracyPct']:.2f}% HO  ({by[('nb','full')]['cvMs']} ms CV)"),
        ("no_p1 (11 features) CV", by[("nb", "no_p1")]["accuracyPct"], "#525252", f"{by[('nb','no_p1')]['accuracyPct']:.2f}% CV  |  {by[('nb','no_p1')]['holdoutAccuracyPct']:.2f}% HO  ({by[('nb','no_p1')]['cvMs']} ms CV)"),
        ("no_p (8 features) CV", by[("nb", "no_p")]["accuracyPct"], "#0F62FE", f"{by[('nb','no_p')]['accuracyPct']:.2f}% CV  |  {by[('nb','no_p')]['holdoutAccuracyPct']:.2f}% HO  ({by[('nb','no_p')]['cvMs']} ms CV)"),
        ("no_p Holdout (2,000 rows)", by[("nb", "no_p")]["holdoutAccuracyPct"], "#0043CE", f"{by[('nb','no_p')]['holdoutAccuracyPct']:.2f}% Holdout  |  {by[('nb','no_p')]['predictMs']} ms batch"),
    ]
    x0, bw_max = 606, 430
    for i, (lbl, pct, col, cap) in enumerate(rows):
        yy = 104 + i * 82
        bw = (pct / 100.0) * bw_max
        el.append(f'<text x="{x0}" y="{yy}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#161616">{html.escape(lbl)}</text>')
        el.append(f'<rect x="{x0}" y="{yy + 8}" width="{bw_max}" height="28" fill="#F4F4F4" stroke="#E0E0E0"/>')
        el.append(f'<rect x="{x0}" y="{yy + 8}" width="{bw:.1f}" height="28" fill="{col}"/>')
        el.append(f'<text x="{x0}" y="{yy + 53}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" fill="{col}">{html.escape(cap)}</text>')

    el.append('<rect x="606" y="446" width="516" height="78" fill="#EDF5FF" stroke="#0F62FE" stroke-width="1"/>')
    el.append('<text x="624" y="476" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#0043CE">Verdict: ultra-fast 8 ms train / 337 ms CV, but misses coupled boundary</text>')
    el.append('<text x="624" y="502" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#161616">Holdout stable recall stops at 67.27% (320 total errors on no_p vs RF 145).</text>')
    return _algo_svg_wrap("svg-algo-nb", W, H, el)


def svg_algo_smo(d: dict, F: dict) -> str:
    """SMO linear hyperplane geometric bottleneck + flat 81.3% plateau vs RF 92.14%."""
    W, H = 1160, 560
    by = {(c["clf"], c["variant"]): c for c in d["matrix"]["cells"]}
    el = [
        '<rect x="0" y="0" width="1160" height="560" fill="#FFFFFF"/>',
        '<rect x="12" y="12" width="548" height="536" fill="#F4F4F4" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="34" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Linear SVM Hyperplane Bottleneck</text>',
        '<text x="34" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">A flat hyperplane cannot bend around multiplicative tau * gamma curves</text>',
        '<rect x="44" y="92" width="484" height="390" fill="#FFFFFF" stroke="#E0E0E0"/>',
        '<line x1="76" y1="450" x2="508" y2="450" stroke="#161616" stroke-width="1.5"/>',
        '<line x1="76" y1="112" x2="76" y2="450" stroke="#161616" stroke-width="1.5"/>',
        # True curved manifold
        '<path d="M 76 142 Q 215 292 480 412 L 480 450 L 76 450 Z" fill="#EDF5FF"/>',
        '<path d="M 76 142 Q 215 292 480 412" fill="none" stroke="#0F62FE" stroke-width="2.6"/>',
        # Straight SVM decision line + margin lines cutting through curve
        '<line x1="88" y1="190" x2="460" y2="444" stroke="#DA1E28" stroke-width="3"/>',
        '<line x1="88" y1="158" x2="495" y2="432" stroke="#DA1E28" stroke-width="1.2" stroke-dasharray="5 5"/>',
        '<line x1="76" y1="224" x2="415" y2="450" stroke="#DA1E28" stroke-width="1.2" stroke-dasharray="5 5"/>',
        '<circle cx="105" cy="182" r="7" fill="#DA1E28"/>',
        '<circle cx="435" cy="422" r="7" fill="#DA1E28"/>',
        '<text x="275" y="255" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#DA1E28">Flat SMO hyperplane (w^T x + b = 0)</text>',
        '<text x="148" y="425" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" font-weight="600" fill="#0043CE">True curved stable manifold</text>',
        '<text x="34" y="520" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#161616">Red dots mark structural errors forced by linear geometry</text>',
        # Right panel: Flat plateau across all feature subsets
        '<rect x="580" y="12" width="568" height="536" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="606" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Flat ~81.3% ceiling across subsets</text>',
        '<text x="606" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Dropping p1 or p1..p4 leaves linear SMO completely unchanged</text>',
    ]
    x0, bw_max = 606, 430
    rfx = x0 + 0.9214 * bw_max
    el.append(f'<line x1="{rfx:.1f}" y1="108" x2="{rfx:.1f}" y2="430" stroke="#0F62FE" stroke-width="1.8" stroke-dasharray="6 4"/>')
    el.append(f'<text x="{rfx - 6:.1f}" y="100" text-anchor="end" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" font-weight="600" fill="#0043CE">RandomForest no_p: {F["rf_cv"]} CV</text>')

    rows = [
        ("SMO full (12 features)", by[("smo", "full")]["accuracyPct"], "#DA1E28", f"{by[('smo','full')]['accuracyPct']:.2f}% CV  |  cvMs = {by[('smo','full')]['cvMs']:,} ms"),
        ("SMO no_p1 (11 features)", by[("smo", "no_p1")]["accuracyPct"], "#DA1E28", f"{by[('smo','no_p1')]['accuracyPct']:.2f}% CV  |  cvMs = {by[('smo','no_p1')]['cvMs']:,} ms"),
        ("SMO no_p (8 features)", by[("smo", "no_p")]["accuracyPct"], "#DA1E28", f"{by[('smo','no_p')]['accuracyPct']:.2f}% CV  |  cvMs = {by[('smo','no_p')]['cvMs']:,} ms"),
        ("SMO no_p Holdout (2k)", by[("smo", "no_p")]["holdoutAccuracyPct"], "#525252", f"{by[('smo','no_p')]['holdoutAccuracyPct']:.2f}% Holdout (355 errors, 16 ms pred)"),
    ]
    for i, (lbl, pct, col, cap) in enumerate(rows):
        yy = 114 + i * 78
        bw = (pct / 100.0) * bw_max
        el.append(f'<text x="{x0}" y="{yy}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#161616">{html.escape(lbl)}</text>')
        el.append(f'<rect x="{x0}" y="{yy + 8}" width="{bw_max}" height="26" fill="#F4F4F4" stroke="#E0E0E0"/>')
        el.append(f'<rect x="{x0}" y="{yy + 8}" width="{bw:.1f}" height="26" fill="{col}"/>')
        el.append(f'<text x="{x0}" y="{yy + 50}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" fill="{col}">{html.escape(cap)}</text>')

    el.append('<rect x="606" y="446" width="516" height="78" fill="#FFF1F1" stroke="#DA1E28" stroke-width="1"/>')
    el.append('<text x="624" y="476" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#DA1E28">Diagnostic proof: model linearity — not collinearity — limits SMO</text>')
    el.append('<text x="624" y="502" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#161616">Confirms nonlinear learners (RandomForest / IBk) are strictly required.</text>')
    return _algo_svg_wrap("svg-algo-smo", W, H, el)


def svg_algo_ibk(d: dict, F: dict) -> str:
    """IBk K=5 Euclidean dilution in 12D vs +4.84 pp recovery in 8D & 925 ms query tax."""
    W, H = 1160, 560
    by = {(c["clf"], c["variant"]): c for c in d["matrix"]["cells"]}
    el = [
        '<rect x="0" y="0" width="1160" height="560" fill="#FFFFFF"/>',
        '<rect x="12" y="12" width="548" height="536" fill="#F4F4F4" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="34" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Why IBk (K = 5) Jumps +4.84 pp</text>',
        '<text x="34" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Euclidean distance stops getting diluted by 4 noisy power axes</text>',
        # Left top box: noisy 12D
        '<rect x="34" y="92" width="504" height="196" fill="#FFFFFF" stroke="#DA1E28" stroke-width="1.2"/>',
        '<text x="54" y="120" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#DA1E28">full (12D): p1..p4 inject isotropic noise into d(x, q)</text>',
        '<text x="54" y="148" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" fill="#525252">d^2 = Sum_4 (Delta tau)^2 + Sum_4 (Delta g)^2 + [NOISE: Sum_4 (Delta p)^2]</text>',
        '<circle cx="170" cy="218" r="52" fill="#FFF1F1" stroke="#DA1E28" stroke-dasharray="4 4"/>',
        '<circle cx="170" cy="218" r="7" fill="#161616"/>',
        '<circle cx="148" cy="200" r="6" fill="#0F62FE"/><circle cx="195" cy="195" r="6" fill="#DA1E28"/>',
        '<circle cx="144" cy="238" r="6" fill="#DA1E28"/><circle cx="198" cy="236" r="6" fill="#0F62FE"/><circle cx="172" cy="180" r="6" fill="#DA1E28"/>',
        '<text x="248" y="212" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#161616">Nearest neighbors warped by random p values</text>',
        '<text x="248" y="236" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" font-weight="600" fill="#DA1E28">-&gt; 10-fold CV drops to 84.39%</text>',
        # Left bottom box: clean 8D
        '<rect x="34" y="308" width="504" height="216" fill="#EDF5FF" stroke="#0F62FE" stroke-width="1.4"/>',
        '<text x="54" y="338" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#0043CE">no_p (8D): clean Euclidean neighborhood over (tau, gamma)</text>',
        '<text x="54" y="366" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" fill="#161616">d^2 = Sum_4 (Delta tau)^2 + Sum_4 (Delta g)^2   (zero power dilution)</text>',
        '<circle cx="170" cy="442" r="46" fill="#FFFFFF" stroke="#0F62FE" stroke-width="1.8"/>',
        '<circle cx="170" cy="442" r="7" fill="#161616"/>',
        '<circle cx="152" cy="428" r="6" fill="#0F62FE"/><circle cx="188" cy="426" r="6" fill="#0F62FE"/>',
        '<circle cx="150" cy="458" r="6" fill="#0F62FE"/><circle cx="192" cy="456" r="6" fill="#0F62FE"/><circle cx="170" cy="410" r="6" fill="#0F62FE"/>',
        '<text x="248" y="434" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#161616">Consistent physics neighbors recover cleanly</text>',
        '<text x="248" y="460" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#0043CE">-&gt; Jumps +4.84 pp to 89.23% CV (89.95% HO)</text>',
        # Right panel: Accuracy progression + 925ms latency tax
        '<rect x="580" y="12" width="568" height="536" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="606" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Largest Pruning Gain, Highest Query Latency</text>',
        '<text x="606" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Lazy IBk stores 8,000 rows in 4 ms, then scans all 8,000 per test query</text>',
    ]
    x0, bw_max = 606, 430
    from decimal import Decimal, ROUND_HALF_UP
    def _r2(v):
        return f"{Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"
    r_full = _r2(by[("ibk_K5", "full")]["accuracyPct"])
    r_ho_full = _r2(by[("ibk_K5", "full")]["holdoutAccuracyPct"])
    r_nop1 = _r2(by[("ibk_K5", "no_p1")]["accuracyPct"])
    r_nop = _r2(by[("ibk_K5", "no_p")]["accuracyPct"])
    r_ho_nop = _r2(by[("ibk_K5", "no_p")]["holdoutAccuracyPct"])
    rows = [
        ("IBk K=5 full (12D) CV", by[("ibk_K5", "full")]["accuracyPct"], "#525252", f"{r_full}% CV  |  {r_ho_full}% HO"),
        ("IBk K=5 no_p1 (11D) CV", by[("ibk_K5", "no_p1")]["accuracyPct"], "#8D8D8D", f"{r_nop1}% CV  (+0.60 pp only; p2..p4 still hurt!)"),
        ("IBk K=5 no_p (8D) CV", by[("ibk_K5", "no_p")]["accuracyPct"], "#0F62FE", f"{r_nop}% CV  (+4.84 pp gain)  |  {r_ho_nop}% Holdout"),
    ]
    for i, (lbl, pct, col, cap) in enumerate(rows):
        yy = 104 + i * 94
        bw = (pct / 100.0) * bw_max
        el.append(f'<text x="{x0}" y="{yy}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#161616">{html.escape(lbl)}</text>')
        el.append(f'<rect x="{x0}" y="{yy + 10}" width="{bw_max}" height="30" fill="#F4F4F4" stroke="#E0E0E0"/>')
        el.append(f'<rect x="{x0}" y="{yy + 10}" width="{bw:.1f}" height="30" fill="{col}"/>')
        el.append(f'<text x="{x0}" y="{yy + 58}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" font-weight="600" fill="{col}">{html.escape(cap)}</text>')

    el.append('<rect x="606" y="400" width="516" height="124" fill="#FFF1F1" stroke="#DA1E28" stroke-width="1"/>')
    el.append('<text x="624" y="430" font-family="\'Segoe UI Semilight\',sans-serif" font-size="14" font-weight="600" fill="#DA1E28">Why IBk loses to RandomForest in deployment</text>')
    el.append('<text x="624" y="458" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#161616">Train fit: 4 ms (lazy storage)  --&gt;  Predict 2,000 rows: 925 ms (slowest!)</text>')
    el.append(f'<text x="624" y="484" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#525252">RandomForest is both higher accuracy ({F["rf_ho"]} vs 89.95%) and ~5x faster online.</text>')
    return _algo_svg_wrap("svg-algo-ibk", W, H, el)


def svg_algo_rf(d: dict, F: dict) -> str:
    """RandomForest 100-tree Bagging + Random Subspace architecture & Weka/sklearn +0.95 pp lift."""
    W, H = 1160, 560
    el = [
        '<rect x="0" y="0" width="1160" height="560" fill="#FFFFFF"/>',
        '<defs><marker id="arr-rf" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#0F62FE"/></marker></defs>',
        '<rect x="12" y="12" width="1136" height="330" fill="#F4F4F4" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="34" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">RandomForest Architecture: Bagging + Random Subspace on 8 Clean Features</text>',
        '<text x="34" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">100 decorrelated trees (-I 100 -S 1) reduce J48 variance cleanly without losing 12-column schema compatibility</text>',
        # Step 1 box
        '<rect x="34" y="102" width="218" height="206" fill="#FFFFFF" stroke="#161616" stroke-width="1.2"/>',
        '<text x="50" y="130" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#0043CE">STEP A  |  INPUT</text>',
        '<text x="50" y="160" font-family="\'Segoe UI Light\',sans-serif" font-size="19" fill="#161616">8,000 Train Rows</text>',
        '<text x="50" y="188" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" fill="#525252">Embedded Remove(p1..p4)</text>',
        '<text x="50" y="212" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" fill="#161616">Leaves 8 true signals:</text>',
        '<text x="50" y="236" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" font-weight="600" fill="#0043CE">tau1..4  +  g1..4</text>',
        '<text x="50" y="276" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11" fill="#525252">Zero split draws wasted on p</text>',
        '<line x1="252" y1="205" x2="294" y2="205" stroke="#0F62FE" stroke-width="2" marker-end="url(#arr-rf)"/>',
        # Step 2 box: 100 trees
        '<rect x="296" y="102" width="496" height="206" fill="#FFFFFF" stroke="#0F62FE" stroke-width="1.4"/>',
        '<text x="314" y="130" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#0043CE">STEP B  |  100 BOOTSTRAP TREES + m_try SUBSPACE</text>',
    ]
    for ti, tx, tlbl, tvote in [
        (1, 314, "Tree #001", "vote: stable"),
        (2, 474, "Tree #002", "vote: stable"),
        (100, 634, "Tree #100", "vote: unstable"),
    ]:
        col = "#0043CE" if tvote.endswith("stable") and ti < 100 else "#DA1E28"
        bg = "#EDF5FF" if ti < 100 else "#FFF1F1"
        el.append(f'<rect x="{tx}" y="152" width="142" height="132" fill="{bg}" stroke="#E0E0E0"/>')
        el.append(f'<text x="{tx+71}" y="178" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#161616">{tlbl}</text>')
        el.append(f'<text x="{tx+71}" y="206" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11" fill="#525252">Bootstrap N=8,000</text>')
        el.append(f'<text x="{tx+71}" y="226" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11" fill="#525252">m_try random (tau, g)</text>')
        el.append(f'<text x="{tx+71}" y="262" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12" font-weight="600" fill="{col}">{tvote}</text>')

    el.extend([
        '<line x1="792" y1="205" x2="834" y2="205" stroke="#0F62FE" stroke-width="2" marker-end="url(#arr-rf)"/>',
        # Step 3 box: Majority Vote -> Prediction
        '<rect x="836" y="102" width="290" height="206" fill="#EDF5FF" stroke="#0F62FE" stroke-width="1.6"/>',
        '<rect x="836" y="102" width="290" height="4" fill="#0F62FE"/>',
        '<text x="854" y="130" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#0043CE">STEP C  |  MAJORITY VOTE</text>',
        f'<text x="854" y="176" font-family="\'Segoe UI Light\',sans-serif" font-size="36" fill="#0043CE">{F["rf_ho"]}</text>',
        f'<text x="854" y="206" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="#161616">Holdout ({F["rf_ho_ok"]:,} / {F["test_rows"]:,} correct)</text>',
        f'<text x="854" y="238" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#161616">10-fold CV: {F["rf_cv"]}  |  AUC: {F["rf"]["auc"]}</text>',
        f'<text x="854" y="266" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#0043CE">Errors cut -{F["red"]} vs J48</text>',
        # Bottom verification bar: Weka + scikit-learn cross-check
        '<rect x="12" y="360" width="1136" height="186" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="34" y="394" font-family="\'Segoe UI Light\',sans-serif" font-size="20" fill="#161616">Cross-Engine Verification: Dropping p1..p4 Delivers Identical +0.95 pp Holdout Gain</text>',
        '<rect x="34" y="418" width="526" height="106" fill="#F4F4F4" stroke="#E0E0E0"/>',
        f'<text x="52" y="448" font-family="\'Segoe UI Semilight\',sans-serif" font-size="14" font-weight="600" fill="#161616">Weka 3.8.6 RandomForest (-I 100 -S 1)</text>',
        f'<text x="52" y="478" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" fill="#525252">full (12D): {F["rf_full_ho"]}   --&gt;   no_p (8D): {F["rf_ho"]}</text>',
        '<text x="52" y="506" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#0043CE">Exact Holdout lift: +0.95 percentage points (164 -&gt; 145 errors)</text>',
        '<rect x="592" y="418" width="534" height="106" fill="#EDF5FF" stroke="#0F62FE" stroke-width="1.2"/>',
        '<text x="610" y="448" font-family="\'Segoe UI Semilight\',sans-serif" font-size="14" font-weight="600" fill="#0043CE">Independent scikit-learn Cross-Check</text>',
        '<text x="610" y="478" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" fill="#161616">full (12D): 92.60%   --&gt;   no_p (8D): 93.55%</text>',
        '<text x="610" y="506" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#0043CE">Identical +0.95 percentage points confirmed across independent runtimes!</text>',
    ])
    return _algo_svg_wrap("svg-algo-rf", W, H, el)


def svg_algo_kmeans(d: dict, F: dict) -> str:
    """SimpleKMeans spherical Voronoi failure on uniform hypercube + Purity & AddCluster bars."""
    W, H = 1160, 560
    cl = {(c["variant"], c["k"]): c for c in d["cluster"]["clustering"]}
    el = [
        '<rect x="0" y="0" width="1160" height="560" fill="#FFFFFF"/>',
        '<rect x="12" y="12" width="520" height="536" fill="#F4F4F4" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="34" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Why Spherical Clusters Fail Here</text>',
        '<text x="34" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Uniform 8D box has zero separated islands -&gt; both Voronoi cells stay ~64% unstable</text>',
        '<rect x="34" y="92" width="476" height="390" fill="#FFFFFF" stroke="#E0E0E0"/>',
        # Spherical Voronoi partition over uniform points
        '<line x1="272" y1="92" x2="272" y2="482" stroke="#161616" stroke-width="2" stroke-dasharray="7 5"/>',
        '<circle cx="155" cy="285" r="88" fill="#EDF5FF" fill-opacity="0.4" stroke="#8D8D8D" stroke-dasharray="4 4"/>',
        '<circle cx="388" cy="285" r="88" fill="#FFF1F1" fill-opacity="0.4" stroke="#8D8D8D" stroke-dasharray="4 4"/>',
    ]
    # Deterministic uniform scatter points across both cells
    pts = [
        (78,130,0),(112,175,1),(150,145,1),(198,162,0),(235,140,1),
        (92,225,1),(142,245,0),(190,220,1),(242,250,1),(110,315,0),
        (165,330,1),(220,305,0),(85,390,1),(145,420,1),(215,405,0),(245,442,1),
        (305,135,1),(355,165,1),(405,142,0),(462,170,1),(320,230,0),
        (372,215,1),(438,242,1),(470,295,0),(315,320,1),(385,335,1),
        (445,355,1),(310,412,0),(375,432,1),(452,425,1),
    ]
    for px, py, cls in pts:
        c_hex = "#DA1E28" if cls == 1 else "#0F62FE"
        el.append(f'<circle cx="{px}" cy="{py}" r="5.5" fill="{c_hex}"/>')
    el.extend([
        '<circle cx="155" cy="285" r="9" fill="#161616"/><text x="155" y="268" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#161616">Centroid C0</text>',
        '<circle cx="388" cy="285" r="9" fill="#161616"/><text x="388" y="268" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#161616">Centroid C1</text>',
        '<text x="34" y="520" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#DA1E28">Unstable majority (63.8%) dominates every Voronoi cell on full K=2,3,4</text>',
        # Right panel: verified Purity + AddCluster metrics
        '<rect x="552" y="12" width="596" height="536" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="578" y="46" font-family="\'Segoe UI Light\',sans-serif" font-size="22" fill="#161616">Honest Negative Control Results (seed = 42)</text>',
        '<text x="578" y="70" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" fill="#525252">Purity across K and downstream AddCluster + RandomForest CV check</text>',
    ])
    x0, bw_max = 578, 450
    zx = x0 + 0.638 * bw_max
    el.append(f'<line x1="{zx:.1f}" y1="100" x2="{zx:.1f}" y2="424" stroke="#DA1E28" stroke-width="1.6" stroke-dasharray="5 4"/>')
    el.append(f'<text x="{zx:.1f}" y="93" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#DA1E28">ZeroR 63.80%</text>')

    bars = [
        ("KMeans full K=2, 3, 4 (purity)", 63.80, "#DA1E28", f"63.80% — exact tie with majority voting ZeroR"),
        ("KMeans full K=6 (purity)", cl[("full", 6)]["purity"] * 100, "#525252", f"{cl[('full',6)]['purity']*100:.2f}% (+2.81 pp above ZeroR only)"),
        ("KMeans no_p K=4 (purity)", cl[("no_p", 4)]["purity"] * 100, "#525252", f"{cl[('no_p',4)]['purity']*100:.2f}% (best unsupervised purity)"),
        ("AddCluster + RF (full K=2, CV)", float(F["aug_best"].rstrip("%")), "#8D8D8D", f"{F['aug_best']} CV (+{F['aug_gain']} pp over full RF; still trails RF no_p)"),
        ("Winner: RF no_p (no clusters, CV)", float(F["rf_cv"].rstrip("%")), "#0F62FE", f"{F['rf_cv']} CV / {F['rf_ho']} Holdout (no clustering needed)"),
    ]
    for i, (lbl, pct, col, cap) in enumerate(bars):
        yy = 112 + i * 64
        bw = (pct / 100.0) * bw_max
        el.append(f'<text x="{x0}" y="{yy}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" font-weight="600" fill="#161616">{html.escape(lbl)}</text>')
        el.append(f'<rect x="{x0}" y="{yy + 7}" width="{bw_max}" height="22" fill="#F4F4F4" stroke="#E0E0E0"/>')
        el.append(f'<rect x="{x0}" y="{yy + 7}" width="{bw:.1f}" height="22" fill="{col}"/>')
        el.append(f'<text x="{x0}" y="{yy + 42}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" fill="{col}">{html.escape(cap)}</text>')

    el.append('<rect x="578" y="452" width="544" height="72" fill="#FFF1F1" stroke="#DA1E28" stroke-width="1"/>')
    el.append('<text x="596" y="482" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13.5" font-weight="600" fill="#DA1E28">Why report negative control honestly?</text>')
    el.append('<text x="596" y="506" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#161616">Proves stability lies on a nonlinear manifold that unsupervised distances cannot isolate.</text>')
    return _algo_svg_wrap("svg-algo-kmeans", W, H, el)


def svg_algo_seqmine_bars(d: dict, F: dict) -> str:
    """Horizontal holdout lift comparison for top 4 SeqMine rules."""
    W, H = 1120, 420
    rules = sorted(d["seq"]["topRules"], key=lambda r: r["holdout"]["lift"], reverse=True)[:4]
    el = [
        '<rect x="0" y="0" width="1120" height="420" fill="#FFFFFF"/>',
        '<rect x="6" y="6" width="1108" height="408" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1.2"/>',
        '<text x="28" y="38" font-family="\'Segoe UI Light\',sans-serif" font-size="20" fill="#161616">Top Holdout Sequential Rules Ranked by Lift (N = 2,000 unseen episodes)</text>',
        '<text x="28" y="60" font-family="\'Segoe UI Semilight\',sans-serif" font-size="12.5" fill="#525252">Quantile bin edges (Low/Med/High) fit strictly on train 8,000 rows -&gt; zero test leakage</text>',
    ]
    x0, bw_max = 28, 660
    # 1.0x baseline rendered per-bar so it never crosses monospace rule captions
    bx1 = x0 + (1.0 / 3.0) * bw_max

    for idx, r in enumerate(rules):
        yy = 94 + idx * 72
        pat = r["pattern"].replace(" -> ", " -> ") + " => " + r["class"]
        lift = r["holdout"]["lift"]
        conf = r["holdout"]["confidence"] * 100.0
        hits = r["holdout"]["hits"]
        bw = min(bw_max, (lift / 3.0) * bw_max)
        col = "#0F62FE" if idx == 0 else "#525252"
        txt_col = "#0043CE" if idx == 0 else "#161616"
        el.append(f'<text x="{x0}" y="{yy}" font-family="Consolas,monospace" font-size="12.5" font-weight="700" fill="{txt_col}">{html.escape(pat)}</text>')
        el.append(f'<rect x="{x0}" y="{yy + 10}" width="{bw_max}" height="28" fill="#F4F4F4" stroke="#E0E0E0"/>')
        el.append(f'<rect x="{x0}" y="{yy + 10}" width="{bw:.1f}" height="28" fill="{col}"/>')
        el.append(f'<line x1="{bx1:.1f}" y1="{yy + 10}" x2="{bx1:.1f}" y2="{yy + 38}" stroke="#FFFFFF" stroke-width="1.8" stroke-dasharray="4 3"/>')
        el.append(f'<line x1="{bx1:.1f}" y1="{yy + 38}" x2="{bx1:.1f}" y2="{yy + 44}" stroke="#DA1E28" stroke-width="1.8"/>')
        el.append(f'<text x="{x0 + bw_max + 18}" y="{yy + 29}" font-family="\'Segoe UI Semilight\',sans-serif" font-size="13" font-weight="600" fill="{txt_col}">{lift:.2f}x lift  |  {conf:.2f}% conf  ({hits} hits)</text>')

    el.append(f'<line x1="{bx1:.1f}" y1="348" x2="{bx1:.1f}" y2="376" stroke="#DA1E28" stroke-width="1.5" stroke-dasharray="4 3"/>')
    el.append(f'<text x="{bx1:.1f}" y="392" text-anchor="middle" font-family="\'Segoe UI Semilight\',sans-serif" font-size="11.5" font-weight="600" fill="#DA1E28">Random prior (1.00x lift = 36.20% stable)</text>')

    return _algo_svg_wrap("svg-algo-seqmine-bars", W, H, el)


def svg_terminal_demo(F: dict) -> str:
    """High-contrast dark PowerShell live CLI output card showing exact verified holdout output."""
    W, H = 1120, 610
    lines = [
        ("PS submission\\code> .\\run.bat predict --model models\\RANDOMFOREST --test datasets\\grid_stability_test.arff", "#78A9FF", True),
        ("=== HOLDOUT TEST (model loaded from binary) ===", "#A8A8A8", False),
        ("", "#F4F4F4", False),
        (f"Correctly Classified Instances       {F['rf_ho_ok']}              {F['rf_ho']}   %", "#42BE65", True),
        (f"Incorrectly Classified Instances      {F['rf_err']}               {F['rf_err_pct']}  %", "#FF8389", False),
        (f"Kappa statistic                         {F['rf']['kappa']}", "#F4F4F4", False),
        ("Root mean squared error                 0.2404", "#F4F4F4", False),
        (f"Total Number of Instances            {F['test_rows']}", "#F4F4F4", False),
        ("", "#F4F4F4", False),
        ("=== Detailed Accuracy By Class ===", "#A8A8A8", False),
        ("               TP Rate  FP Rate  Precision  Recall   MCC    ROC Area  Class", "#A8A8A8", False),
        ("                 0.884    0.048      0.913   0.884  0.842     0.984   stable", "#78A9FF", False),
        ("                 0.952    0.116      0.935   0.952  0.842     0.984   unstable", "#78A9FF", False),
        ("Weighted Avg.    0.928    0.091      0.927   0.928  0.842     0.984", "#F4F4F4", True),
        ("", "#F4F4F4", False),
        ("=== Confusion Matrix ===", "#A8A8A8", False),
        ("    a    b   <-- classified as", "#F4F4F4", False),
        ("  640   84 |   a = stable", "#42BE65", True),
        ("   61 1215 |   b = unstable", "#42BE65", True),
        ("", "#F4F4F4", False),
        ("load ms: 194   predict ms: 70   ms/1k: 35.000   SCHEMA_OK (exit 0)", "#42BE65", True),
    ]
    el = [
        '<rect x="0" y="0" width="1120" height="610" fill="#161616"/>',
        '<rect x="0" y="0" width="1120" height="38" fill="#262626"/>',
        '<text x="20" y="24" font-family="Consolas,monospace" font-size="13.5" font-weight="700" fill="#F4F4F4">Windows PowerShell  --  Verified Live CLI Execution Output (RANDOMFOREST)</text>',
        '<line x1="0" y1="38" x2="1120" y2="38" stroke="#393939" stroke-width="1"/>',
    ]
    for i, (txt, col, is_b) in enumerate(lines):
        yy = 68 + i * 25
        wt = "700" if is_b else "400"
        el.append(f'<text x="22" y="{yy}" xml:space="preserve" font-family="Consolas,monospace" font-size="14" font-weight="{wt}" fill="{col}">{html.escape(txt)}</text>')
    return _algo_svg_wrap("svg-terminal-demo", W, H, el)


def _extract_viewbox(svg_str: str) -> tuple[int, int]:
    m = re.search(r'viewBox="\s*0\s+0\s+([0-9.]+)\s+([0-9.]+)\s*"', svg_str)
    if not m:
        raise ValueError("SVG missing viewBox")
    return int(round(float(m.group(1)))), int(round(float(m.group(2))))


def capture_svg_png(browser: pathlib.Path, svg_str: str, out_png: pathlib.Path, tmp_dir: pathlib.Path):
    w, h = _extract_viewbox(svg_str)
    html_file = tmp_dir / f"{out_png.stem}.html"
    html_doc = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        f"html,body{{margin:0;padding:0;background:#ffffff;overflow:hidden;width:{w}px;height:{h}px;}}"
        f"svg{{display:block;width:{w}px;height:{h}px;}}"
        f"</style></head><body>{svg_str}</body></html>"
    )
    html_file.write_text(html_doc, encoding="utf-8")

    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        f"--window-size={w},{h}",
        f"--screenshot={out_png}",
        html_file.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0 or not out_png.exists():
        raise RuntimeError(f"Headless capture failed for {out_png.name}: {res.stderr}")

    with Image.open(out_png) as im:
        im.verify()


def render_all(work_root: pathlib.Path | str) -> pathlib.Path:
    work = pathlib.Path(work_root).resolve()
    rep = work / "reports"
    out_dir = rep / "slide_figs_white"
    out_dir.mkdir(parents=True, exist_ok=True)

    d = gr.load_data(rep)
    F = gs.slide_facts(d, rep)
    raw_df = sde._load_raw_csv(work)
    train_df = sde._load_train_arff(work)
    browser = find_browser()

    svgs = {
        "svg-leakage.png": remap_svg_ibm_white(sde.svg_leakage_hist(raw_df, F)),
        "svg-collinearity.png": remap_svg_ibm_white(sde.svg_collinearity_proof(raw_df, F)),
        "svg-arch.png": svg_pipeline_arch_white(F),
        "svg-signal.png": remap_svg_ibm_white(sde.svg_predictor_signal(train_df, d["eda"])),
        "svg-j48-gap.png": remap_svg_ibm_white(sde.svg_j48_gap(F)),
        "svg-matrix18.png": remap_svg_ibm_white(sde.svg_matrix_18(d, F)),
        "svg-wrapper.png": remap_svg_ibm_white(sde.svg_wrapper_flow(F)),
        "svg-seqcascade.png": remap_svg_ibm_white(sde.svg_seqmine_cascade()),
        "svg-cm-compare.png": remap_svg_ibm_white(sde.svg_cm_compare(F)),
        "svg-pareto.png": remap_svg_ibm_white(sde.svg_runtime_pareto(d, F)),
        "svg-algo-j48.png": svg_algo_j48(F),
        "svg-algo-nb.png": svg_algo_nb(d, F),
        "svg-algo-smo.png": svg_algo_smo(d, F),
        "svg-algo-ibk.png": svg_algo_ibk(d, F),
        "svg-algo-rf.png": svg_algo_rf(d, F),
        "svg-algo-kmeans.png": svg_algo_kmeans(d, F),
        "svg-algo-seqmine-bars.png": svg_algo_seqmine_bars(d, F),
        "svg-terminal-demo.png": svg_terminal_demo(F),
    }

    with tempfile.TemporaryDirectory(prefix="ibm_figs_") as td:
        tmp_dir = pathlib.Path(td)
        for fname, svg_str in svgs.items():
            out_png = out_dir / fname
            capture_svg_png(browser, svg_str, out_png, tmp_dir)
            with Image.open(out_png) as im:
                print(f"rendered {fname}: {im.size[0]}x{im.size[1]} ({out_png.stat().st_size} B)")

    return out_dir


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--work",
        default=str(pathlib.Path(__file__).resolve().parent.parent),
        help="Path to DM_Project_Work",
    )
    args = ap.parse_args()
    out = render_all(args.work)
    print("All white IBM Carbon figures ready ->", out)


if __name__ == "__main__":
    main()

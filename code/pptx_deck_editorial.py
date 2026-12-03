"""Pure-White IBM Carbon Light PPTX deck builder (20 slides, 7-7-6 split, Morph transitions).

Design system inherited from IBM Carbon Light (``DESIGN.md``):
  - Pure #FFFFFF white canvas across all 20 slides (zero AI dark-neon blobs)
  - Strictly clean Windows-native typography (`Segoe UI Light` headings, `Segoe UI Semilight` copy)
  - Architectural flat #F4F4F4 tiles, 1px #E0E0E0 hairlines, zero shadows
  - IBM Blue (#0F62FE / #0043CE) primary accent + strict semantic red (#DA1E28)
  - Optimal 7-7-6 live presenter allocation (Welcome + Cover + Team restored on Slides 01-03):
      * Huỳnh Quốc An  (ITDSIU24001): Slides 01–07 (Welcome, Cover, Team, Physics, Audit, CLI, Seed-42 Split)
      * Bùi Tuấn Đạt   (ITDSIU24013): Slides 08–14 (ZeroR & J48, NaiveBayes, SMO, IBk K=5, RandomForest, 18-Run Matrix, Pruning Wrapper)
      * Lê Hoàng Ngọc Triển (ITDSIU23025): Slides 15–20 (SimpleKMeans, SeqMine, Holdout Eval, Pareto Runtime, Demo, Q&A)
      * Trịnh Đình Duy (ITDSIU24015): Lead Engineering & Technical Support (0 Slides — non-presenting)
"""

from __future__ import annotations

import math
import pathlib
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

import pptx_motion as pm

# ---------------------------------------------------------------------------
# IBM Carbon Light Design Tokens (Pure White + Architectural Blue)
# ---------------------------------------------------------------------------
CANVAS = RGBColor(0xFF, 0xFF, 0xFF)       # #FFFFFF
SURFACE = RGBColor(0xF4, 0xF4, 0xF4)      # #F4F4F4 flat architectural tile
SURFACE_ALT = RGBColor(0xFA, 0xFA, 0xFA)  # #FAFAFA subtle inset
SURFACE_BLUE = RGBColor(0xED, 0xF5, 0xFF) # #EDF5FF IBM Blue 10
SURFACE_RED = RGBColor(0xFF, 0xF1, 0xF1)  # #FFF1F1 IBM Red 10

INK = RGBColor(0x16, 0x16, 0x16)          # #161616 Gray 100
INK_MUTED = RGBColor(0x52, 0x52, 0x52)    # #525252 Gray 70
INK_SUBTLE = RGBColor(0x8D, 0x8D, 0x8D)   # #8D8D8D Gray 50
HAIRLINE = RGBColor(0xE0, 0xE0, 0xE0)     # #E0E0E0 Gray 20

PRIMARY = RGBColor(0x0F, 0x62, 0xFE)      # #0F62FE IBM Blue 60
PRIMARY_DARK = RGBColor(0x00, 0x43, 0xCE) # #0043CE IBM Blue 70
SEMANTIC_RED = RGBColor(0xDA, 0x1E, 0x28) # #DA1E28 IBM Red 60

FONT_HEAD = "Segoe UI Light"
FONT_BODY = "Segoe UI Semilight"

SLIDE_W = Inches(13.3333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 20
MX = 0.55
CONTENT_W = 13.3333 - 2 * MX

ACTS = {
    1: "Welcome / Greeting",
    2: "Opening / Smart Grid Stability monograph",
    3: "Opening / Team & 7-7-6 presentation roadmap",
    4: "Act 1 / Problem domain & 4-node DSGC star physics",
    5: "Act 1 / Step 1 data integrity audit & collinearity proof",
    6: "Act 1 / Modular Java 17 & Weka 3.8.6 CLI architecture",
    7: "Act 1 / Seed-42 stratified split & feature signal geometry",
    8: "Act 2 / Algorithms: ZeroR (63.80%) & J48 Decision Tree (Step 2)",
    9: "Act 2 / Algorithm: NaiveBayes (Gaussian probabilistic classifier)",
    10: "Act 2 / Algorithm: SMO (Linear SVM nonlinearity probe)",
    11: "Act 2 / Algorithm: IBk K=5 (k-NN Euclidean recovery)",
    12: "Act 2 / Algorithm: RandomForest (-I 100 -S 1 Champion)",
    13: "Act 2 / Step 3 pre-registered 18-run benchmark matrix",
    14: "Act 2 / Algebraic pruning & FilteredClassifier wrapper",
    15: "Act 3 / Algorithm: SimpleKMeans & AddCluster control",
    16: "Act 3 / Algorithm: seqmine (Closed sequential pattern mining)",
    17: "Act 3 / Step 4 final holdout head-to-head (-46.30% errors)",
    18: "Act 3 / Step 4 Pareto accuracy vs runtime frontier",
    19: "Act 3 / Verified takeaways, boundaries & 60s live CLI demo",
    20: "Closing / Thank you & oral defense Q&A quick index",
}

STUDENT_IDS = {
    "Huỳnh Quốc An": "ITDSIU24001",
    "Bùi Tuấn Đạt": "ITDSIU24013",
    "Lê Hoàng Ngọc Triển": "ITDSIU23025",
    "Trịnh Đình Duy": "ITDSIU24015",
}


def _rgb_hex(c: RGBColor) -> str:
    return f"{c[0]:02X}{c[1]:02X}{c[2]:02X}"


# ---------------------------------------------------------------------------
# Low-level Primitives
# ---------------------------------------------------------------------------
def new_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = CANVAS
    return slide


def hline(slide, x: float, y: float, w: float, h: float = 0.012, color: RGBColor = HAIRLINE, morph_key: str | None = None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    if morph_key:
        pm.mark_morph(shp, morph_key)
    return shp


def vline(slide, x: float, y: float, h: float, w: float = 0.012, color: RGBColor = HAIRLINE, morph_key: str | None = None):
    return hline(slide, x, y, w, h, color, morph_key=morph_key)


def rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: RGBColor | None = None,
    line_color: RGBColor | None = None,
    line_pt: float = 0.75,
    morph_key: str | None = None,
):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    if morph_key:
        pm.mark_morph(shp, morph_key)
    return shp


def rrect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: RGBColor | None = None,
    line_color: RGBColor | None = None,
    line_pt: float = 0.75,
    radius: float = 0.08,
    morph_key: str | None = None,
):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    try:
        shp.adjustments[0] = max(0.0, min(0.5, radius / max(0.01, min(w, h))))
    except (IndexError, ValueError):
        pass
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    if morph_key:
        pm.mark_morph(shp, morph_key)
    return shp


def oval(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: RGBColor | None = None,
    line_color: RGBColor | None = None,
    line_pt: float = 1.0,
    alpha_pct: int = 100,
    morph_key: str | None = None,
):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
        if alpha_pct < 100:
            pm.set_shape_fill_alpha(shp, alpha_pct)
    else:
        shp.fill.background()
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    if morph_key:
        pm.mark_morph(shp, morph_key)
    return shp


def add_tb_shape(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    *,
    font: str = FONT_BODY,
    size: float = 11.0,
    bold: bool = False,
    color: RGBColor = INK,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.20,
    margin: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
    morph_key: str | None = None,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin[0])
    tf.margin_right = Inches(margin[1])
    tf.margin_top = Inches(margin[2])
    tf.margin_bottom = Inches(margin[3])
    if text:
        lines = text.split("\n")
        for idx, ln in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            p.space_before = Pt(0)
            p.space_after = Pt(2) if idx < len(lines) - 1 else Pt(0)
            r = p.add_run()
            r.text = ln
            r.font.name = font
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = color
    if morph_key:
        pm.mark_morph(tb, morph_key)
    return tb, tf


def add_tb(slide, x: float, y: float, w: float, h: float, text: str = "", **kwargs):
    _, tf = add_tb_shape(slide, x, y, w, h, text, **kwargs)
    return tf


def add_runs(
    tf,
    runs: list[tuple[str, str, float, bool, RGBColor]],
    *,
    first_para: bool = True,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    line_spacing: float = 1.22,
    space_after: float = 4.0,
):
    p = tf.paragraphs[0] if first_para else tf.add_paragraph()
    p.alignment = align
    p.line_spacing = line_spacing
    p.space_before = Pt(0)
    p.space_after = Pt(space_after)
    for text, font_name, size, bold, color in runs:
        r = p.add_run()
        r.text = text
        r.font.name = font_name
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return p


# ---------------------------------------------------------------------------
# Architectural Morph Stage (Clean White IBM Carbon Grid, ZERO floating blobs)
# ---------------------------------------------------------------------------
def add_morph_stage(slide, idx: int):
    if idx == 1:
        rect(slide, 0.0, -0.22, 13.3333, 0.04, HAIRLINE, morph_key="ProgressTrack")
        rect(slide, 0.0, -0.22, 0.45, 0.04, PRIMARY, morph_key="ProgressFill")
        rect(slide, 6.066, 2.02, 1.20, 0.036, PRIMARY, morph_key="AccentRule")
        hline(slide, 1.10, 0.60, 11.133, 0.012, HAIRLINE, morph_key="HeaderRule")
    elif idx == 2:
        prog_w = max(0.55, 13.3333 / (TOTAL_SLIDES - 1))
        rect(slide, 0.0, 0.0, 13.3333, 0.04, HAIRLINE, morph_key="ProgressTrack")
        rect(slide, 0.0, 0.0, prog_w, 0.04, PRIMARY, morph_key="ProgressFill")
        rect(slide, MX, 0.84, 0.045, 1.38, PRIMARY, morph_key="AccentRule")
        hline(slide, MX, 0.48, 6.65, 0.012, HAIRLINE, morph_key="HeaderRule")
    elif idx == TOTAL_SLIDES:
        rect(slide, 0.0, 0.0, 13.3333, 0.04, HAIRLINE, morph_key="ProgressTrack")
        rect(slide, 0.0, 0.0, 13.3333, 0.04, PRIMARY, morph_key="ProgressFill")
        rect(slide, 6.066, 0.94, 1.20, 0.036, PRIMARY, morph_key="AccentRule")
        hline(slide, 1.10, 2.52, 11.133, 0.012, HAIRLINE, morph_key="HeaderRule")
    else:
        prog_w = max(0.55, 13.3333 * (idx - 1) / (TOTAL_SLIDES - 1))
        rect(slide, 0.0, 0.0, 13.3333, 0.04, HAIRLINE, morph_key="ProgressTrack")
        rect(slide, 0.0, 0.0, prog_w, 0.04, PRIMARY, morph_key="ProgressFill")
        rect(slide, MX, 0.24, 0.68, 0.032, PRIMARY, morph_key="AccentRule")
        hline(slide, MX, 1.24, CONTENT_W, 0.012, HAIRLINE, morph_key="HeaderRule")

    hline(slide, MX, 6.96, CONTENT_W, 0.010, HAIRLINE, morph_key="FooterRule")


def add_chrome(slide, idx: int, title: str, lead: str, presenters: dict[int, str]):
    if idx <= 2 or idx >= TOTAL_SLIDES:
        return
    presenter = presenters[idx]
    sid = STUDENT_IDS.get(presenter, "")

    add_tb(slide, MX + 0.82, 0.16, 6.8, 0.22, ACTS[idx], font=FONT_BODY, size=9.2, color=INK_MUTED)
    add_tb(
        slide,
        MX + 7.6,
        0.16,
        CONTENT_W - 7.6,
        0.22,
        f"{presenter}   |   {sid}   |   {idx:02d} / {TOTAL_SLIDES:02d}",
        font=FONT_BODY,
        size=9.2,
        bold=True,
        color=PRIMARY_DARK,
        align=PP_ALIGN.RIGHT,
    )

    t_len = len(title)
    t_size = 23.5 if t_len <= 58 else (21.5 if t_len <= 70 else 20.0)
    add_tb(slide, MX, 0.44, CONTENT_W, 0.44, title, font=FONT_HEAD, size=t_size, bold=False, color=INK, line_spacing=1.08)
    add_tb(slide, MX, 0.92, CONTENT_W, 0.24, lead, font=FONT_BODY, size=10.4, color=INK_MUTED, line_spacing=1.15)

    add_tb(
        slide,
        MX,
        7.04,
        7.5,
        0.22,
        "IT160IU Principles of Data Mining — HCMIU Fall 2026",
        font=FONT_BODY,
        size=8.8,
        color=INK_SUBTLE,
        morph_key="FooterCourse",
    )
    add_tb(
        slide,
        MX + 7.5,
        7.04,
        CONTENT_W - 7.5,
        0.22,
        f"Slide {idx:02d} / {TOTAL_SLIDES:02d}   |   Presenter: {presenter}",
        font=FONT_BODY,
        size=8.8,
        color=INK_SUBTLE,
        align=PP_ALIGN.RIGHT,
    )


def add_pic_fit(slide, img_path: pathlib.Path, x: float, y: float, box_w: float, box_h: float):
    from PIL import Image

    with Image.open(img_path) as im:
        px_w, px_h = im.size
    scale = min(box_w / px_w, box_h / px_h)
    w, h = px_w * scale, px_h * scale
    px = x + (box_w - w) / 2.0
    py = y + (box_h - h) / 2.0
    return slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), Inches(w), Inches(h))


# ---------------------------------------------------------------------------
# IBM Carbon Hairline Table
# ---------------------------------------------------------------------------
def _make_ln(tag: str, width_pt: float, hex_color: str | None) -> etree._Element:
    el = etree.Element(qn(f"a:{tag}"))
    if hex_color is None or width_pt <= 0:
        el.set("w", "0")
        etree.SubElement(el, qn("a:noFill"))
    else:
        el.set("w", str(int(round(width_pt * 12700))))
        el.set("cap", "flat")
        el.set("cmpd", "sng")
        el.set("algn", "ctr")
        sf = etree.SubElement(el, qn("a:solidFill"))
        srgb = etree.SubElement(sf, qn("a:srgbClr"))
        srgb.set("val", hex_color)
        prst = etree.SubElement(el, qn("a:prstDash"))
        prst.set("val", "solid")
    return el


def _set_cell_borders(cell, *, top: tuple[float, str | None] = (0.0, None), bottom: tuple[float, str | None] = (0.0, None), fill_rgb: RGBColor | None = None):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("lnL", "lnR", "lnT", "lnB", "lnTlToBr", "lnBlToTr", "noFill", "solidFill", "gradFill"):
        old = tcPr.find(qn(f"a:{tag}"))
        if old is not None:
            tcPr.remove(old)

    for pos, ln in enumerate(
        (
            _make_ln("lnL", 0.0, None),
            _make_ln("lnR", 0.0, None),
            _make_ln("lnT", top[0], top[1]),
            _make_ln("lnB", bottom[0], bottom[1]),
        )
    ):
        tcPr.insert(pos, ln)

    if fill_rgb is not None:
        sf = etree.Element(qn("a:solidFill"))
        srgb = etree.SubElement(sf, qn("a:srgbClr"))
        srgb.set("val", _rgb_hex(fill_rgb))
        tcPr.insert(4, sf)
    else:
        tcPr.insert(4, etree.Element(qn("a:noFill")))


def _strip_table_theme(tbl):
    tblPr = tbl._tbl.tblPr
    if tblPr is None:
        return
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    tblPr.set("firstCol", "0")
    tblPr.set("lastCol", "0")
    style_id = tblPr.find(qn("a:tableStyleId"))
    if style_id is not None:
        tblPr.remove(style_id)


def add_ibm_table(
    slide,
    x: float,
    y: float,
    w: float,
    col_widths: list[float],
    headers: list[str],
    rows: list[list[str]],
    *,
    row_h: float = 0.36,
    hdr_h: float = 0.34,
    font_size: float = 10.0,
    hdr_size: float = 9.0,
    left_cols: tuple[int, ...] = (0,),
    win_rows: tuple[int, ...] = (),
    warn_rows: tuple[int, ...] = (),
    win_col: int | None = None,
):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(hdr_h + row_h * len(rows)))
    tbl = shape.table
    _strip_table_theme(tbl)

    for c_i, cw in enumerate(col_widths):
        tbl.columns[c_i].width = Inches(cw)

    ink_hex = _rgb_hex(INK)
    rule_hex = _rgb_hex(HAIRLINE)

    tbl.rows[0].height = Inches(hdr_h)
    for c_i, htxt in enumerate(headers):
        cell = tbl.cell(0, c_i)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        _set_cell_borders(cell, top=(1.2, ink_hex), bottom=(0.8, ink_hex), fill_rgb=SURFACE)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if c_i in left_cols else PP_ALIGN.RIGHT
        r = p.add_run()
        r.text = htxt
        r.font.name = FONT_BODY
        r.font.size = Pt(hdr_size)
        r.font.bold = True
        r.font.color.rgb = INK

    for r_i, rdata in enumerate(rows, start=1):
        tbl.rows[r_i].height = Inches(row_h)
        is_last = r_i == len(rows)
        is_win = r_i in win_rows
        is_warn = r_i in warn_rows
        bot_rule = (1.2, ink_hex) if is_last else (0.5, rule_hex)

        for c_i, val in enumerate(rdata):
            cell = tbl.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)

            is_wc = win_col is not None and c_i == win_col
            if is_warn:
                bg, fg, is_b = SURFACE_RED, SEMANTIC_RED, True
            elif is_win or is_wc:
                bg, fg, is_b = SURFACE_BLUE, PRIMARY_DARK, True
            else:
                bg, fg, is_b = CANVAS, INK if c_i == 0 else INK_MUTED, False

            _set_cell_borders(cell, top=(0.0, None), bottom=bot_rule, fill_rgb=bg)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_i in left_cols else PP_ALIGN.RIGHT
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT_BODY
            r.font.size = Pt(font_size)
            r.font.bold = is_b
            r.font.color.rgb = fg
    return shape


# ---------------------------------------------------------------------------
# Reusable Left-Hand Algorithm Analysis Panel
# ---------------------------------------------------------------------------
def add_algo_slide_layout(
    slide,
    *,
    role_badge: str,
    role_color: RGBColor,
    bullets: list[tuple[str, str]],
    config_title: str,
    config_line: str,
    verdict_title: str,
    verdict_body: str,
    verdict_good: bool,
    img_path: pathlib.Path,
    img_caption: str,
):
    lx, lw = MX, 5.05
    vline(slide, 5.82, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")

    # Role badge box
    rrect(slide, lx, 1.42, lw, 0.34, SURFACE_BLUE if verdict_good else SURFACE, role_color, line_pt=0.8, radius=0.05)
    add_tb(slide, lx + 0.14, 1.47, lw - 0.28, 0.24, role_badge, font=FONT_BODY, size=9.4, bold=True, color=role_color)

    # Bullets section
    tf_b = add_tb(slide, lx, 1.88, lw, 2.38)
    for bi, (head, desc) in enumerate(bullets):
        add_runs(
            tf_b,
            [
                (f"{head}: ", FONT_BODY, 10.2, True, INK),
                (desc, FONT_BODY, 10.2, False, INK_MUTED),
            ],
            first_para=(bi == 0),
            line_spacing=1.22,
            space_after=6.0,
        )

    # Weka Configuration card
    rrect(slide, lx, 4.34, lw, 0.88, SURFACE, HAIRLINE, line_pt=0.75, radius=0.07)
    add_tb(slide, lx + 0.16, 4.44, lw - 0.32, 0.20, config_title, font=FONT_BODY, size=8.8, bold=True, color=INK_SUBTLE)
    add_tb(slide, lx + 0.16, 4.68, lw - 0.32, 0.44, config_line, font=FONT_BODY, size=9.6, bold=True, color=INK, line_spacing=1.18)

    # Verdict callout card
    v_bg = SURFACE_BLUE if verdict_good else SURFACE_RED
    v_fg = PRIMARY_DARK if verdict_good else SEMANTIC_RED
    rrect(slide, lx, 5.38, lw, 1.32, v_bg, HAIRLINE, line_pt=0.75, radius=0.07)
    rect(slide, lx, 5.48, 0.045, 1.12, v_fg)
    add_tb(slide, lx + 0.18, 5.50, lw - 0.32, 0.22, verdict_title, font=FONT_BODY, size=9.2, bold=True, color=v_fg)
    add_tb(slide, lx + 0.18, 5.76, lw - 0.32, 0.84, verdict_body, font=FONT_BODY, size=10.0, color=INK, line_spacing=1.24)

    # Right diagram
    add_pic_fit(slide, img_path, 6.02, 1.40, 6.76, 4.86)
    add_tb(slide, 6.02, 6.34, 6.76, 0.44, img_caption, font=FONT_BODY, size=9.6, color=INK_MUTED, line_spacing=1.22)


def draw_star_topology(slide, cx: float, cy: float, radius: float, *, detailed: bool = True, compact: bool = False, morph: bool = True):
    angles_deg = [-90, 30, 150]
    consumers = []
    for k, deg in enumerate(angles_deg, start=2):
        rad = math.radians(deg)
        consumers.append((k, cx + radius * math.cos(rad), cy + radius * math.sin(rad)))

    for k, nx, ny in consumers:
        conn = slide.shapes.add_connector(1, Inches(cx), Inches(cy), Inches(nx), Inches(ny))
        conn.line.color.rgb = PRIMARY if k == 2 else RGBColor(0xA8, 0xA8, 0xA8)
        conn.line.width = Pt(1.4 if compact else (2.0 if k == 2 else 1.5))
        if morph:
            pm.mark_morph(conn, f"StarEdge{k}")
        if detailed:
            mx = (cx + nx) / 2.0 + (0.28 if k == 2 else 0.0)
            my = (cy + ny) / 2.0 - (0.04 if k == 2 else 0.20)
            add_tb(slide, mx - 0.35, my - 0.12, 0.70, 0.22, f"K₁{k}", font=FONT_BODY, size=8.8, color=INK_MUTED, align=PP_ALIGN.CENTER)

    pr = 0.42 if detailed else (0.16 if compact else 0.32)
    p_oval = oval(slide, cx - pr, cy - pr, 2 * pr, 2 * pr, SURFACE_BLUE, PRIMARY, line_pt=1.5 if compact else 2.0, morph_key="StarP1" if morph else None)
    add_tb(
        slide,
        cx - pr,
        cy - pr,
        2 * pr,
        2 * pr,
        "P1\n(τ₁,p₁,γ₁)" if detailed else "P1",
        font=FONT_BODY,
        size=8.5 if detailed else (6.8 if compact else 10.0),
        bold=True,
        color=PRIMARY_DARK,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
        line_spacing=1.05,
        morph_key="StarLabelP1" if morph else None,
    )

    cr = 0.34 if detailed else (0.14 if compact else 0.26)
    for k, nx, ny in consumers:
        oval(
            slide,
            nx - cr,
            ny - cr,
            2 * cr,
            2 * cr,
            SURFACE_RED if k == 4 else SURFACE,
            SEMANTIC_RED if k == 4 else INK,
            line_pt=1.2 if compact else 1.6,
            morph_key=f"StarC{k}" if morph else None,
        )
        add_tb(
            slide,
            nx - cr,
            ny - cr,
            2 * cr,
            2 * cr,
            f"C{k}\n(τ{k},p{k},γ{k})" if detailed else f"C{k}",
            font=FONT_BODY,
            size=8.0 if detailed else (6.2 if compact else 9.0),
            color=SEMANTIC_RED if k == 4 else INK,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
            line_spacing=1.05,
            morph_key=f"StarLabelC{k}" if morph else None,
        )
    return p_oval


def add_ledger_strip(slide, y: float, items: list[tuple[str, str, str, RGBColor]], h: float = 0.92):
    n = len(items)
    col_w = CONTENT_W / n
    shapes = [hline(slide, MX, y, CONTENT_W, 0.015, INK), hline(slide, MX, y + h, CONTENT_W, 0.012, INK)]
    for i, (val, key, sub, col) in enumerate(items):
        x = MX + i * col_w
        if i > 0:
            shapes.append(vline(slide, x, y + 0.10, h - 0.20, 0.010, HAIRLINE))
        v_s, _ = add_tb_shape(slide, x + 0.10, y + 0.06, col_w - 0.16, 0.38, val, font=FONT_HEAD, size=20.0, bold=False, color=col, line_spacing=1.0)
        k_s, _ = add_tb_shape(slide, x + 0.10, y + 0.47, col_w - 0.16, 0.20, key, font=FONT_BODY, size=9.4, bold=True, color=INK)
        s_s, _ = add_tb_shape(slide, x + 0.10, y + 0.67, col_w - 0.16, 0.18, sub, font=FONT_BODY, size=8.5, color=INK_SUBTLE)
        shapes.extend([v_s, k_s, s_s])
    return shapes


# ---------------------------------------------------------------------------
# 18 Pure-White IBM Carbon Slides (6-6-6 Algorithm-by-Algorithm Deck)
# ---------------------------------------------------------------------------
def build_editorial_pptx(
    prs: Presentation,
    F: dict,
    d: dict,
    roster: list[tuple[str, str]],
    presenters: dict[int, str],
    module_tags: dict[str, str],
    notes: list[str],
    slide_figs_dir: pathlib.Path,
):
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    def fig(name: str) -> pathlib.Path:
        return slide_figs_dir / name

    by = {(c["clf"], c["variant"]): c for c in d["matrix"]["cells"]}
    hs = {m["name"]: m for m in d["holdout"]["models"]}

    # =========================================================================
    # SLIDE 01 · Welcome / Greeting (An)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 1)
    # Stage star off-canvas right so Slide 02 Morph glides it smoothly into frame
    draw_star_topology(s, 15.60, 1.66, 0.45, detailed=False, compact=True, morph=True)
    vline(s, 15.40, 0.52, 6.18, 0.012, HAIRLINE, morph_key="DividerV")

    add_tb(
        s,
        1.10,
        0.24,
        11.133,
        0.24,
        "International University — VNU-HCM (HCMIU)   /   IT160IU Principles of Data Mining",
        font=FONT_BODY,
        size=9.6,
        color=INK_MUTED,
        align=PP_ALIGN.CENTER,
    )
    add_tb(
        s,
        1.10,
        2.22,
        11.133,
        1.12,
        "Welcome",
        font=FONT_HEAD,
        size=62.0,
        bold=False,
        color=INK,
        align=PP_ALIGN.CENTER,
        line_spacing=1.0,
    )
    add_tb(
        s,
        1.60,
        3.46,
        10.133,
        0.64,
        "Good morning Professor and classmates — thank you for joining our Fall 2026 Data Mining project presentation.",
        font=FONT_BODY,
        size=14.0,
        color=INK_MUTED,
        align=PP_ALIGN.CENTER,
        line_spacing=1.32,
    )

    rrect(s, 1.60, 4.54, 10.133, 1.44, SURFACE, HAIRLINE, line_pt=0.75, radius=0.09)
    rect(s, 1.60, 4.64, 0.045, 1.24, PRIMARY)
    add_tb(s, 1.88, 4.70, 9.56, 0.22, "Today's presentation topic", font=FONT_BODY, size=9.2, bold=True, color=PRIMARY_DARK)
    add_tb(s, 1.88, 4.96, 9.56, 0.42, "Smart Grid Stability Prediction Framework", font=FONT_HEAD, size=20.0, bold=False, color=INK)
    add_tb(
        s,
        1.88,
        5.48,
        9.56,
        0.26,
        "UCI Dataset 471   |   Java / Weka 3.8.6 CLI   |   Huỳnh Quốc An, Bùi Tuấn Đạt, Lê Hoàng Ngọc Triển, Trịnh Đình Duy",
        font=FONT_BODY,
        size=9.8,
        color=INK_MUTED,
    )

    add_tb(
        s,
        MX,
        7.04,
        7.5,
        0.22,
        "IT160IU Principles of Data Mining — HCMIU Fall 2026",
        font=FONT_BODY,
        size=8.8,
        color=INK_SUBTLE,
        morph_key="FooterCourse",
    )
    add_tb(
        s,
        MX + 7.5,
        7.04,
        CONTENT_W - 7.5,
        0.22,
        f"Slide 01 / {TOTAL_SLIDES:02d}   |   Presenter: {presenters[1]}",
        font=FONT_BODY,
        size=8.8,
        color=INK_SUBTLE,
        align=PP_ALIGN.RIGHT,
    )

    # =========================================================================
    # SLIDE 02 · Opening Cover Monograph (An)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 2)
    pm.add_morph_transition(s, duration_ms=700)

    add_tb(s, MX, 0.18, 6.65, 0.22, "IT160IU Principles of Data Mining   /   HCMIU Fall 2026", font=FONT_BODY, size=9.6, color=INK_MUTED)
    add_tb(
        s,
        MX + 7.2,
        0.18,
        CONTENT_W - 7.2,
        0.22,
        f"{presenters[2]}   |   {STUDENT_IDS[presenters[2]]}   |   02 / {TOTAL_SLIDES:02d}",
        font=FONT_BODY,
        size=9.2,
        bold=True,
        color=PRIMARY_DARK,
        align=PP_ALIGN.RIGHT,
    )

    add_tb(s, 0.72, 0.80, 6.50, 1.38, "Smart Grid Stability\nPrediction Framework", font=FONT_HEAD, size=38.0, bold=False, color=INK, line_spacing=1.06)
    add_tb(
        s,
        0.72,
        2.28,
        6.45,
        0.68,
        f"Algorithm-by-algorithm Java 17 & Weka {F['weka']} walkthrough: 6 supervised learners across 18 runs, KMeans parity check, and lag-ordered SeqMine on UCI Dataset 471.",
        font=FONT_BODY,
        size=11.4,
        color=INK_MUTED,
        line_spacing=1.28,
    )

    meta_tiles = [
        ("Dataset scope", f"{F['n']:,} episodes x {F['ncols']} cols"),
        (f"Weka {F['weka']} CLI", f"{len(F['modes'])} modular commands"),
        ("Protected split", f"Seed-{F['seed']}  8,000 / 2,000"),
    ]
    for pi, (pk, pv) in enumerate(meta_tiles):
        px = 0.55 + pi * 2.26
        rrect(s, px, 3.22, 2.12, 0.80, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
        rect(s, px + 0.10, 3.22, 1.92, 0.032, PRIMARY if pi == 0 else INK)
        add_tb(s, px + 0.14, 3.34, 1.84, 0.20, pk, font=FONT_BODY, size=8.8, color=INK_SUBTLE)
        add_tb(s, px + 0.14, 3.58, 1.84, 0.30, pv, font=FONT_BODY, size=10.2, bold=True, color=INK)

    rrect(s, 0.55, 4.30, 6.64, 2.34, SURFACE, HAIRLINE, line_pt=0.75, radius=0.09)
    add_tb(s, 0.74, 4.46, 6.26, 0.24, "Project team & 7-7-6 presentation roles", font=FONT_BODY, size=10.0, bold=True, color=INK)
    hline(s, 0.74, 4.76, 6.26, 0.010, HAIRLINE)
    add_tb(
        s,
        0.74,
        4.88,
        6.26,
        1.64,
        "Huỳnh Quốc An (ITDSIU24001)  —  Welcome, team, physics, audit & split (Slides 01–07)\n"
        "Bùi Tuấn Đạt (ITDSIU24013)  —  ZeroR, J48, NaiveBayes, SMO, IBk & RF (Slides 08–14)\n"
        "Lê Hoàng Ngọc Triển (ITDSIU23025)  —  KMeans, SeqMine, holdout & demo (Slides 15–20)\n"
        "Trịnh Đình Duy (ITDSIU24015)  —  Lead engineering, Java/Weka CLI & Q&A (0 slides)",
        font=FONT_BODY,
        size=9.0,
        color=INK_MUTED,
        line_spacing=1.42,
    )

    vline(s, 7.56, 0.52, 6.18, 0.012, HAIRLINE, morph_key="DividerV")
    draw_star_topology(s, 10.28, 1.62, 0.80, detailed=False, morph=True)
    add_tb(s, 7.82, 2.60, 4.94, 0.22, "4-node DSGC star topology  (Σp = 0 conservation)", font=FONT_BODY, size=9.0, color=INK_MUTED, align=PP_ALIGN.CENTER)

    cover_stats = [
        (3.06, F["rf_ho"], PRIMARY, "Unseen holdout accuracy (RandomForest no_p)", f"{F['rf_ho_ok']:,} / {F['test_rows']:,} episodes   |   ROC AUC {F['rf']['auc']}"),
        (4.32, f"-{F['red']}", SEMANTIC_RED, "Relative error reduction vs baseline J48", f"{F['dt_err']} -> {F['rf_err']} errors   |   Stable recall {F['dt']['srec']} -> {F['rf']['srec']}"),
        (5.58, f"8 Algos / {F['rule_lift']}", INK, "All 8 data-mining methods integrated cleanly", f"18 supervised runs + KMeans + {F['patterns']} SeqMine patterns"),
    ]
    for cy_pos, big, ac_c, lbl, meta in cover_stats:
        rrect(s, 7.82, cy_pos, 4.94, 1.06, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
        rect(s, 7.82, cy_pos + 0.10, 0.045, 0.86, ac_c)
        add_tb(s, 8.04, cy_pos + 0.08, 4.58, 0.44, big, font=FONT_HEAD, size=26.0, color=ac_c, line_spacing=1.0)
        add_tb(s, 8.04, cy_pos + 0.56, 4.58, 0.22, lbl, font=FONT_BODY, size=9.8, bold=True, color=INK)
        add_tb(s, 8.04, cy_pos + 0.80, 4.58, 0.20, meta, font=FONT_BODY, size=8.6, color=INK_SUBTLE)

    add_tb(s, MX, 7.04, 7.5, 0.22, f"IT160IU Principles of Data Mining — HCMIU Fall 2026   |   Seed-{F['seed']} split", font=FONT_BODY, size=8.8, color=INK_SUBTLE, morph_key="FooterCourse")
    add_tb(s, MX + 7.5, 7.04, CONTENT_W - 7.5, 0.22, f"Slide 02 / {TOTAL_SLIDES:02d}   |   Presenter: {presenters[2]}", font=FONT_BODY, size=8.8, color=INK_SUBTLE, align=PP_ALIGN.RIGHT)

    # =========================================================================
    # SLIDE 03 · Meet the Team and 3-Act Presentation Roadmap (An)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 3)
    pm.add_morph_transition(s, duration_ms=700)
    add_chrome(
        s,
        3,
        "Meet the Team and 3-Act Presentation Roadmap",
        "Engineering ownership paired with an algorithm-by-algorithm English defense across 20 slides.",
        presenters,
    )

    members = [
        ("QA", "Huỳnh Quốc An", "ITDSIU24001", "Slides 01–07  |  Presenter 1", "Welcome, cover & team intro\n4-node DSGC star physics\nStep 1 audit (stab leak, Sum p)\nJava CLI & Seed-42 split", True),
        ("TĐ", "Bùi Tuấn Đạt", "ITDSIU24013", "Slides 08–14  |  Presenter 2", "ZeroR floor & J48 baseline\nNaiveBayes, SMO & IBk (K=5)\nRandomForest Champion & 18 runs\nFilteredClassifier wrapper", True),
        ("NT", "Lê Hoàng Ngọc Triển", "ITDSIU23025", "Slides 15–20  |  Presenter 3", "SimpleKMeans & AddCluster\nSeqMine cascades (2.46× lift)\nFinal holdout (-46.30% errors)\nPareto runtime, demo & Q&A", True),
        ("ĐD", "Trịnh Đình Duy", "ITDSIU24015", "Lead Eng  |  0 Slides", "Java 17 & Weka 3.8.6 CLI core\n18-run JSON experiment harness\nSeed lock & schema guard design\nLive terminal & Q&A tech support", False),
    ]
    cw_m = 2.88
    gap_m = 0.237
    for mi, (minit, mname, mid, mrole, mscope, is_pres) in enumerate(members):
        mx = MX + mi * (cw_m + gap_m)
        my, mh = 1.44, 3.44
        ac_c = PRIMARY if is_pres else INK_MUTED
        rrect(s, mx, my, cw_m, mh, SURFACE, HAIRLINE, line_pt=0.75, radius=0.09)
        rect(s, mx + 0.10, my, cw_m - 0.20, 0.04, ac_c)
        rrect(s, mx + 0.20, my + 0.24, 0.50, 0.50, SURFACE_BLUE if is_pres else CANVAS, ac_c, line_pt=1.0, radius=0.07)
        add_tb(s, mx + 0.20, my + 0.24, 0.50, 0.50, minit, font=FONT_HEAD, size=14.0, color=PRIMARY_DARK if is_pres else INK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_tb(s, mx + 0.80, my + 0.32, cw_m - 0.98, 0.34, mrole, font=FONT_BODY, size=8.5, bold=True, color=PRIMARY_DARK if is_pres else INK_MUTED, align=PP_ALIGN.RIGHT)
        add_tb(s, mx + 0.20, my + 0.90, cw_m - 0.40, 0.36, mname, font=FONT_HEAD, size=14.5, color=INK)
        add_tb(s, mx + 0.20, my + 1.28, cw_m - 0.40, 0.22, mid, font=FONT_BODY, size=9.0, color=INK_SUBTLE)
        hline(s, mx + 0.20, my + 1.56, cw_m - 0.40, 0.010, HAIRLINE)
        add_tb(s, mx + 0.20, my + 1.70, cw_m - 0.40, 1.58, mscope, font=FONT_BODY, size=9.6, color=INK_MUTED, line_spacing=1.40)

    add_tb(s, MX, 5.06, 9.95, 0.22, "Presentation arc across 20 slides (7-7-6 live speaker split)", font=FONT_BODY, size=9.2, bold=True, color=INK_MUTED)
    acts_row = [
        ("Act 1   |   Slides 01–07", "Opening, Audit & Split (An)", "Welcome, team, DSGC physics, stab leak, CLI & Seed-42"),
        ("Act 2   |   Slides 08–14", "All 6 Supervised Algos (Đạt)", "ZeroR/J48, NaiveBayes, SMO, IBk, RF Champion & 18 runs"),
        ("Act 3   |   Slides 15–20", "Mining, Eval & Demo (Triển)", "KMeans, SeqMine 2.46× lift, -46.30% holdout & live CLI"),
    ]
    for ai, (ak, at, ad) in enumerate(acts_row):
        ax = MX + ai * 3.36
        rrect(s, ax, 5.34, 3.16, 1.40, CANVAS, HAIRLINE, line_pt=0.75, radius=0.08)
        rect(s, ax, 5.44, 0.04, 1.20, PRIMARY)
        add_tb(s, ax + 0.16, 5.46, 2.86, 0.20, ak, font=FONT_BODY, size=8.6, bold=True, color=PRIMARY_DARK)
        add_tb(s, ax + 0.16, 5.70, 2.86, 0.28, at, font=FONT_BODY, size=10.6, bold=True, color=INK)
        add_tb(s, ax + 0.16, 6.02, 2.86, 0.60, ad, font=FONT_BODY, size=9.3, color=INK_MUTED, line_spacing=1.26)

    rrect(s, 10.74, 5.34, 2.04, 1.40, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
    draw_star_topology(s, 11.76, 5.95, 0.36, detailed=False, compact=True, morph=True)
    add_tb(s, 10.82, 6.46, 1.88, 0.20, "Next: 4-node DSGC star", font=FONT_BODY, size=8.2, color=PRIMARY_DARK, align=PP_ALIGN.CENTER)

    # =========================================================================
    # SLIDE 04 · DSGC Star Physics (An)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 4)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 4, "Coupled-Oscillator Physics Define Every Modeling Constraint", "Understanding the 4-node DSGC star equation prevents both target leakage and collinearity traps.", presenters)

    add_tb(s, MX, 1.40, 5.25, 0.22, "Decentralized Smart Grid Control (DSGC) star topology", font=FONT_BODY, size=9.4, bold=True, color=INK_MUTED)
    draw_star_topology(s, 3.10, 3.22, 1.30, detailed=True, morph=True)
    hline(s, MX, 5.14, 5.25, 0.015, INK)
    add_tb(s, MX, 5.25, 5.25, 0.34, "p1 + p2 + p3 + p4 = 0", font=FONT_HEAD, size=20.0, color=PRIMARY_DARK)
    add_tb(s, MX, 5.65, 5.25, 0.90, "Slow reaction lag (tau) paired with steep price elasticity (gamma) overshoots frequency control (stab > 0). Power balance makes p1 algebraically redundant.", font=FONT_BODY, size=10.4, color=INK_MUTED, line_spacing=1.28)
    hline(s, MX, 6.62, 5.25, 0.010, HAIRLINE)

    vline(s, 6.02, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_tb(s, 6.24, 1.40, 6.54, 0.22, "Physical variable contract (UCI Dataset 471 — 10,000 rows x 14 cols)", font=FONT_BODY, size=9.4, bold=True, color=INK_MUTED)
    add_ibm_table(
        s,
        6.24,
        1.70,
        6.54,
        [1.15, 4.35, 1.04],
        ["Attribute", "Physical role in DSGC star", "Unit"],
        [
            ["tau1..4", "Participant reaction delay (tau1 producer)", "[s]"],
            ["p1..4", "Nominal power (p1 + p2 + p3 + p4 = 0)", "[s^-2]"],
            ["g1..4", "Price elasticity gamma — NOT damping", "[s^-1]"],
            ["stab", "Leakage: sign(stab) = stabf -> DROPPED", "[s^-1]"],
            ["stabf", f"Target class {{stable {F['stable_pct']}, unstable {F['unstable_pct']}}}", "nominal"],
        ],
        row_h=0.40,
        hdr_h=0.34,
        font_size=10.0,
        left_cols=(0, 1),
        warn_rows=(4, 5),
    )
    rrect(s, 6.24, 4.46, 6.54, 2.22, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
    rect(s, 6.24, 4.56, 0.045, 2.02, SEMANTIC_RED)
    add_tb(s, 6.44, 4.62, 6.18, 0.24, "Critical domain corrections", font=FONT_BODY, size=9.6, bold=True, color=SEMANTIC_RED)
    tf2 = add_tb(s, 6.44, 4.94, 6.18, 1.60)
    add_runs(tf2, [("Elasticity, not damping: ", FONT_BODY, 10.6, True, INK), ("g1..g4 measure economic ", FONT_BODY, 10.6, False, INK_MUTED), ("price elasticity gamma [s^-1]", FONT_BODY, 10.6, True, INK), (" (demand response to electricity price).", FONT_BODY, 10.6, False, INK_MUTED)], first_para=True, line_spacing=1.30, space_after=10.0)
    add_runs(tf2, [("Zero-tolerance leak removal: ", FONT_BODY, 10.6, True, SEMANTIC_RED), (f"stab determines stabf on {F['leak_pct']} of rows (10,000/10,000) and is quarantined before splitting.", FONT_BODY, 10.6, True, SEMANTIC_RED)], first_para=False, line_spacing=1.30, space_after=0.0)

    # =========================================================================
    # SLIDE 05 · Step 1 Integrity Audit (An)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 5)
    pm.add_morph_transition(s, duration_ms=650)
    draw_star_topology(s, -3.20, 3.22, 0.35, detailed=False, compact=True, morph=True)
    add_chrome(s, 5, "Step 1 Audit Uncovers Deterministic Leakage and Exact Redundancy", "Linear algebra & crosstab inspection catch two traps before splitting into Train and Holdout.", presenters)

    add_ledger_strip(
        s,
        1.36,
        [
            (f"{F['n']:,} x {F['ncols']}", "Raw dataset", "0 missing, 0 duplicates", INK),
            (F["stable_pct"], "Stable prior", f"{F['stable_n']:,} minority rows", PRIMARY_DARK),
            (F["leak_pct"], "sign(stab) = stabf", "Perfect target leakage", SEMANTIC_RED),
            (F["max_sum_p"], "Max |Sum p|", f"Max pair |r| = {F['max_corr']} (SVD rank 3)", SEMANTIC_RED),
            ("8,000 / 2,000", f"Seed-{F['seed']} 80/20", "Stratified split locked", PRIMARY_DARK),
        ],
    )
    add_pic_fit(s, fig("svg-leakage.png"), 0.55, 2.42, 5.90, 3.84)
    add_tb(s, 0.55, 6.32, 5.90, 0.48, "Figure 1  |  100% target leakage at stab = 0: stab > 0 matches unstable on all 6,380/6,380 rows.", font=FONT_BODY, size=9.8, color=INK_MUTED, line_spacing=1.24)
    vline(s, 6.66, 2.42, 4.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_pic_fit(s, fig("svg-collinearity.png"), 6.88, 2.42, 5.90, 3.84)
    add_tb(s, 6.88, 6.32, 5.90, 0.48, "Figure 2  |  Exact rank deficiency: max pair |r| = 0.585 hides p1 = -(p2 + p3 + p4) at ~10^-15.", font=FONT_BODY, size=9.8, color=INK_MUTED, line_spacing=1.24)

    # =========================================================================
    # SLIDE 06 · Java / Weka CLI Architecture (An)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 6)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 6, "One Modular Java CLI Enforces Determinism and Fail-Fast Schema Safety", f"DmClassifier.java wraps Weka {F['weka']} across six operational modes backed by machine-readable JSON logs.", presenters)

    add_pic_fit(s, fig("svg-arch.png"), 0.55, 1.44, CONTENT_W, 1.98)
    hline(s, MX, 3.60, CONTENT_W, 0.012, HAIRLINE)

    contracts = [
        ("Contract 01", PRIMARY, "Path agnosticism", "Java NIO Paths.get() resolves every file input cleanly — runs from any directory with relative or absolute dataset/model paths.", "Paths.get(train / test / model)", PRIMARY_DARK),
        ("Contract 02", SEMANTIC_RED, "Fail-fast schema guard", "Serializes [Classifier, Header] via SerializationHelper.writeAll; predict calls equalHeadersMsg() and aborts on drift.", "SCHEMA_MISMATCH -> exit code 2", SEMANTIC_RED),
        ("Contract 03", PRIMARY, "Seed-locked determinism", "FixedSeedClassifier shields -S 1 inside FilteredClassifier; Python harnesses record every metric directly to JSON.", "10-fold CV (-S 1 lock) -> JSON SSoT", PRIMARY_DARK),
    ]
    cw4 = (CONTENT_W - 0.52) / 3.0
    for ic, (ctag, ccol, ch3, cbody, ccode, ccode_col) in enumerate(contracts):
        cx = MX + ic * (cw4 + 0.26)
        rrect(s, cx, 3.82, cw4, 2.86, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
        rect(s, cx + 0.10, 3.82, cw4 - 0.20, 0.04, ccol)
        add_tb(s, cx + 0.18, 3.98, cw4 - 0.36, 0.22, ctag, font=FONT_BODY, size=9.0, bold=True, color=ccol)
        add_tb(s, cx + 0.18, 4.24, cw4 - 0.36, 0.36, ch3, font=FONT_HEAD, size=17.5, color=INK)
        add_tb(s, cx + 0.18, 4.68, cw4 - 0.36, 1.40, cbody, font=FONT_BODY, size=10.2, color=INK_MUTED, line_spacing=1.30)
        hline(s, cx + 0.18, 6.20, cw4 - 0.36, 0.010, HAIRLINE)
        add_tb(s, cx + 0.18, 6.30, cw4 - 0.36, 0.26, ccode, font=FONT_BODY, size=9.6, bold=True, color=ccode_col)

    # =========================================================================
    # SLIDE 07 · Protected Split & Signal Geometry (An -> Đạt)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 7)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 7, "Protected Stratified Split Pairs Three Feature Sets Over Identical Rows", "Empirical densities and point-biserial correlations show p1..p4 carry near-zero class signal.", presenters)

    steps = [
        (1.42, "Step 01  |  Clean CSV -> ARFF", f"{F['n_full']} numeric predictors + target", f"Drop stab; convert all {F['n']:,} valid operating rows to Weka ARFF."),
        (2.64, "Step 02  |  Protected stratified split", f"Seed-{F['seed']} 80 / 20 partition", f"{F['train_rows']:,} train ({F['train_stable']:,}/{F['train_unstable']:,}) and {F['test_rows']:,} holdout ({F['test_stable']:,}/{F['test_unstable']:,})."),
        (3.86, "Step 03  |  Paired feature variants", f"full ({F['n_full']})  /  no_p1 ({F['n_no_p1']})  /  no_p ({F['n_no_p']})", "Built over identical row indices so ablation isolates signal cleanly."),
    ]
    for ks, (sy, sk, st, sd) in enumerate(steps):
        if ks > 0:
            hline(s, MX, sy - 0.12, 4.45, 0.010, HAIRLINE)
        add_tb(s, MX, sy, 4.45, 0.20, sk, font=FONT_BODY, size=8.8, bold=True, color=PRIMARY_DARK)
        add_tb(s, MX, sy + 0.22, 4.45, 0.28, st, font=FONT_BODY, size=11.6, bold=True, color=INK)
        add_tb(s, MX, sy + 0.52, 4.45, 0.52, sd, font=FONT_BODY, size=10.0, color=INK_MUTED, line_spacing=1.24)

    rrect(s, MX, 5.20, 4.45, 1.48, SURFACE_BLUE, HAIRLINE, line_pt=0.75, radius=0.08)
    rect(s, MX, 5.30, 0.045, 1.28, PRIMARY)
    add_tb(s, MX + 0.18, 5.34, 4.10, 0.20, "Empirical signal verdict", font=FONT_BODY, size=9.0, bold=True, color=PRIMARY_DARK)
    add_tb(s, MX + 0.18, 5.60, 4.10, 0.34, "tau strong   |   gamma moderate   |   p flat", font=FONT_BODY, size=11.5, bold=True, color=INK)
    add_tb(s, MX + 0.18, 5.98, 4.10, 0.54, "Pruning p1..p4 is tested across all 6 supervised learners next (Handoff to Dat).", font=FONT_BODY, size=10.0, color=INK_MUTED, line_spacing=1.24)

    vline(s, 5.18, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_pic_fit(s, fig("svg-signal.png"), 5.38, 1.40, 7.40, 4.92)
    add_tb(s, 5.38, 6.38, 7.40, 0.44, "Figure 3  |  Train densities & target signal (N = 8,000): p1..p4 overlap completely (|r_pb| <= 0.023).", font=FONT_BODY, size=9.8, color=INK_MUTED, line_spacing=1.24)

    # =========================================================================
    # SLIDE 08 · Algorithms: ZeroR Floor & J48 Decision Tree Baseline (Đạt)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 8)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 8, f"ZeroR ({F['zeror']}) & Step 2 Baseline: J48 / C4.5 Decision Tree", f"J48 grows {F['leaves']} leaves ({F['j48_resub']} train vs {F['j48_cv']} CV), exposing a -{F['gap']} pp overfit gap.", presenters)

    add_algo_slide_layout(
        s,
        role_badge="Step 2 Baseline + Majority Floor  |  Dat opens Act 2 (Supervised Learners)",
        role_color=SEMANTIC_RED,
        bullets=[
            ("ZeroR Majority Floor (63.80%)", "Predicts unstable for every row regardless of features (kappa = 0.000). Any useful model must clearly clear 63.80%."),
            ("J48 / C4.5 Tree Mechanism", "Selects single-attribute threshold splits via Information Gain Ratio and applies confidence pruning (-C 0.25 -M 2)."),
            ("Why Single Trees Overfit Here", f"Axis-aligned cuts staircase around curved (tau, gamma) manifolds, bloating to {F['leaves']} leaves ({F['nodes']} nodes) to score {F['j48_resub']} train."),
            ("Step 2 Holdout Evidence", f"Reaches {F['j48_ho']} ({F['j48_ho_ok']:,}/{F['test_rows']:,}, matrix [[581, 143], [127, 1149]], 270 errors); minor stable recall sits at only {F['dt']['srec']}."),
        ],
        config_title="Serialized Step-2 Weka Model",
        config_line="weka.classifiers.rules.ZeroR  |  weka.classifiers.trees.J48  ->  models/DECISIONTREE",
        verdict_title="Diagnostic Takeaway -> Step 3 Motivation",
        verdict_body="J48 predicts fast (9-16 ms / 2k) with readable IF-THEN rules, yet its \u221211.51 pp overfit gap demands pruning and ensemble learning.",
        verdict_good=False,
        img_path=fig("svg-algo-j48.png"),
        img_caption="Figure 4A  |  Left: J48 orthogonal staircase approximation vs true stability curve. Right: zero-baselined resubstitution gap (-11.51 pp).",
    )

    # =========================================================================
    # SLIDE 09 · Algorithm: NaiveBayes (Đạt)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 9)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 9, "Algorithm Deep-Dive: NaiveBayes (Gaussian Probabilistic Classifier)", "Fastest cross-validation across the entire benchmark (337 ms), constrained by feature independence.", presenters)

    add_algo_slide_layout(
        s,
        role_badge="Step 3 Benchmark Learner  |  Generative Gaussian Baseline (Speed Reference)",
        role_color=PRIMARY_DARK,
        bullets=[
            ("How NaiveBayes Classifies", "Computes P(stabf | x) using Bayes theorem, modeling each numeric attribute independently as a Gaussian N(mu, sigma^2) per class."),
            ("Ultra-Low Compute Cost", "Needs a single linear pass to estimate means and variances: trains 8,000 rows in just 8 ms and runs 10-fold CV in 337 ms (fastest overall)."),
            ("Behavior Across Pruning Variants", f"Barely moves from full ({by[('nb','full')]['accuracyPct']:.2f}%) to no_p ({F['nb_nop']} CV, {F['nb_nop_ho']} holdout) because p distributions overlap identically across classes."),
            ("Structural Weakness", "Conditional independence ignores multiplicative (tau, gamma) cross-interactions, dropping holdout stable recall to 67.27% (320 errors)."),
        ],
        config_title="Weka Class & Binary Variant",
        config_line="weka.classifiers.bayes.NaiveBayes  (no hyperparameters; NaiveBayes_no_p 8 features)",
        verdict_title="Engineering Role",
        verdict_body="Beats ZeroR by ~19.3 pp in a fraction of a second; ideal only under extreme sub-second training constraints, superseded by ensembles.",
        verdict_good=True,
        img_path=fig("svg-algo-nb.png"),
        img_caption="Figure 4B  |  Gaussian class-conditional curves (left) ignore joint tau-gamma interactions, capping holdout accuracy at 84.00%.",
    )

    # =========================================================================
    # SLIDE 10 · Algorithm: SMO (Linear SVM) (Đạt)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 10)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 10, "Algorithm Deep-Dive: SMO (Linear SVM Nonlinearity Probe)", "Sequential Minimal Optimization stalls around 81.3% CV regardless of feature pruning, proving boundary curvature.", presenters)

    add_algo_slide_layout(
        s,
        role_badge="Step 3 Benchmark Learner  |  Linear Hyperplane Ceiling Diagnostic",
        role_color=SEMANTIC_RED,
        bullets=[
            ("How SMO Optimizes", "Solves the dual SVM quadratic program analytically two multipliers at a time to place a flat max-margin hyperplane (PolyKernel d = 1)."),
            ("Zero Gain from Feature Pruning", f"Flat across full ({by[('smo','full')]['accuracyPct']:.2f}%), no_p1 ({by[('smo','no_p1')]['accuracyPct']:.2f}%), and no_p ({by[('smo','no_p')]['accuracyPct']:.2f}% CV; {F['smo_ho']} holdout / 355 errors)."),
            ("Heavy Training Latency", "Iterative QP optimization takes 10.72 s (no_p) to 20.40 s (full) in 10-fold CV — over 30x slower than NaiveBayes while scoring worse."),
            ("Why We Kept SMO in Matrix", "Acts as an empirical linearity test: invariance across 12, 11, and 8 features proves the bottleneck is linear model geometry."),
        ],
        config_title="Weka Class & Evaluated Scope",
        config_line="weka.classifiers.functions.SMO  (default PolyKernel degree 1; SMO_no_p holdout)",
        verdict_title="Pareto-Dominated Model",
        verdict_body="Dominated in both speed and accuracy (81.26% CV, 10,720 ms CV). Confirms curved nonlinear learners (IBk / RandomForest) are essential.",
        verdict_good=False,
        img_path=fig("svg-algo-smo.png"),
        img_caption="Figure 4C  |  Flat hyperplane leaves structural errors along the curved stable corner, freezing CV accuracy at ~81.3%.",
    )

    # =========================================================================
    # SLIDE 11 · Algorithm: IBk K=5 (Đạt)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 11)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 11, "Algorithm Deep-Dive: IBk (k-Nearest Neighbors, K = 5)", "Dropping 4 noisy power axes rescues Euclidean neighborhoods (+4.84 pp CV), but lazy prediction stalls at 925 ms.", presenters)

    add_algo_slide_layout(
        s,
        role_badge="Step 3 Benchmark Learner  |  Largest Pruning Recovery (+4.84 pp CV)",
        role_color=PRIMARY_DARK,
        bullets=[
            ("Lazy Instance-Based Mechanism", "Stores normalized training points in memory at build time (4 ms) and votes across the 5 closest Euclidean neighbors on each query."),
            ("Dramatic +4.84 pp Pruning Recovery", f"Jumps from {F['ibk_full']} (full) to {F['ibk_nop']} CV and {F['ibk_ho_nop']} holdout (201 errors) once isotropic p1..p4 noise is removed."),
            ("Why no_p1 Was Not Enough", f"Removing only p1 recovers just +0.60 pp ({by[('ibk_K5','no_p1')]['accuracyPct']:.2f}%), proving all four p2..p4 dimensions pollute L2 distance equally."),
            ("Lazy-Learning Serving Bottleneck", "Zero training cost trades directly into slow prediction: 925 ms to score 2,000 holdout rows vs ~106-199 ms for RandomForest."),
        ],
        config_title="Weka Class & Evaluated Bundle",
        config_line="weka.classifiers.lazy.IBk -K 5  (EuclideanDistance; IBk_K5_no_p on 8 features)",
        verdict_title="Runner-Up Strength & Limitation",
        verdict_body="Strong nonparametric proof that (tau, gamma) geometry governs stability, yet slower and 2.80 pp behind RandomForest on unseen holdout.",
        verdict_good=True,
        img_path=fig("svg-algo-ibk.png"),
        img_caption="Figure 4D  |  Removing p1..p4 eliminates Euclidean distance dilution (+4.84 pp CV), exposing IBk's 925 ms query-time tax.",
    )

    # =========================================================================
    # SLIDE 12 · Algorithm: RandomForest Champion (Đạt)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 12)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 12, f"Champion Algorithm: RandomForest (-I 100 -S 1) Hits {F['rf_ho']} Holdout", "100 bootstrap trees with random subspace splits over 8 (tau, gamma) features eliminate J48 overfitting cleanly.", presenters)

    add_algo_slide_layout(
        s,
        role_badge=f"Step 3 Winning Model  |  Criterion 1 Winner ({F['rf_cv']} CV / {F['rf_ho']} Holdout)",
        role_color=PRIMARY_DARK,
        bullets=[
            ("Bagging + Random Subspace", "Trains 100 trees on bootstrap samples; each node splits a random feature subset for low variance."),
            ("Why Removing p1..p4 Helps Trees", f"Stopping mtry splits from wasting ~33% of draws on p lifts CV +{F['rf_gain']} pp and holdout +0.95 pp."),
            ("Zero Overfit Collapse", f"Holdout hits {F['rf_ho']} ({F['rf_ho_ok']:,}/{F['test_rows']:,}), cutting errors by {F['red']} vs J48 (ROC AUC {F['rf']['auc']})."),
            ("Deterministic Schema-Safe Bundle", "Sealed inside FilteredClassifier[Remove(p1..p4) + FixedSeed] as models/RANDOMFOREST."),
        ],
        config_title="Winning Production Weka Pipeline",
        config_line="RandomForest -I 100 -S 1 inside FilteredClassifier(Remove p1..p4 + FixedSeed) -> RANDOMFOREST",
        verdict_title="Selected Champion Across All 18 Runs",
        verdict_body=f"Offline fit takes {F['rf_fit_s']} s once; online scoring serves 2,000 rows in 106-199 ms (~35-99.5 ms/1k) with kappa {F['rf']['kappa']}.",
        verdict_good=True,
        img_path=fig("svg-algo-rf.png"),
        img_caption="Figure 4E  |  100-tree ensemble architecture + identical +0.95 pp holdout gain verified independently on Weka and scikit-learn.",
    )

    # =========================================================================
    # SLIDE 13 · Full 18-Run Ablation Matrix (Đạt)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 13)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 13, "Pre-Registered 18-Run Benchmark Matrix (6 Learners x 3 Feature Sets)", "All 6 algorithms compete on identical Seed-42 splits and 10-fold CV (seed 1) governed by upfront selection rules.", presenters)

    add_pic_fit(s, fig("svg-matrix18.png"), 0.55, 1.40, 7.20, 5.38)
    vline(s, 7.94, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_tb(s, 8.14, 1.40, 4.64, 0.22, "Leaderboard summary (ranked by Criterion 1 CV%)", font=FONT_BODY, size=9.4, bold=True, color=INK_MUTED)
    add_ibm_table(
        s,
        8.14,
        1.70,
        4.64,
        [2.32, 1.16, 1.16],
        ["Learner", "CV %", "Hold %"],
        [
            ["ZeroR (majority floor)", F["zeror"].rstrip("%"), F["zeror"].rstrip("%")],
            ["SMO (linear ceiling)", f"{by[('smo','full')]['accuracyPct']:.2f}", f"{by[('smo','no_p')]['holdoutAccuracyPct']:.2f}"],
            ["NaiveBayes no_p", F["nb_nop"].rstrip("%"), F["nb_nop_ho"].rstrip("%")],
            ["J48 (baseline -> no_p)", f"{F['j48_cv'].rstrip('%')}->{F['j48_nop'].rstrip('%')}", f"{F['j48_ho'].rstrip('%')}->{F['j48_nop_ho'].rstrip('%')}"],
            ["IBk K=5 (full -> no_p)", f"{F['ibk_full'].rstrip('%')}->{F['ibk_nop'].rstrip('%')}", f"{F['ibk_ho_full'].rstrip('%')}->{F['ibk_ho_nop'].rstrip('%')}"],
            ["RandomForest no_p", F["rf_cv"].rstrip("%"), F["rf_ho"].rstrip("%")],
        ],
        row_h=0.40,
        hdr_h=0.34,
        font_size=9.5,
        left_cols=(0,),
        win_rows=(6,),
    )
    rrect(s, 8.14, 4.74, 4.64, 1.94, SURFACE_BLUE, HAIRLINE, line_pt=0.75, radius=0.08)
    rect(s, 8.14, 4.84, 0.045, 1.74, PRIMARY)
    add_tb(s, 8.32, 4.88, 4.30, 0.22, "Pre-registered selection protocol", font=FONT_BODY, size=9.2, bold=True, color=PRIMARY_DARK)
    add_tb(s, 8.32, 5.16, 4.30, 0.28, "max CV% -> kappa -> lower cvMs -> fewer feats", font=FONT_BODY, size=9.8, bold=True, color=INK)
    add_tb(s, 8.32, 5.50, 4.30, 1.06, f"RandomForest no_p wins Criterion 1 outright ({F['rf_cv']} CV / {F['rf_ho']} holdout) with zero post-hoc cherry-picking.", font=FONT_BODY, size=10.2, color=INK_MUTED, line_spacing=1.28)

    # =========================================================================
    # SLIDE 14 · Algebraic Pruning & FilteredClassifier Wrapper (Đạt -> Triển)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 14)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 14, "Why Pruning Helps Each Learner Differently + Schema-Safe Wrapper", "Embedded Remove(p1..p4) inside FilteredClassifier guarantees clean 12-feature production scoring (Handoff to Trien).", presenters)

    mechs = [
        (1.46, f"+{F['ibk_gain']} pp", PRIMARY_DARK, SURFACE_BLUE, f"{F['ibk_full']} -> {F['ibk_nop']}", "IBk (K = 5) Euclidean dilution recovery", "Four zero-signal p axes add isotropic distance noise; pruning p1..p4 sharpens k-NN neighborhoods cleanly."),
        (3.26, f"+{F['rf_gain']} pp", PRIMARY_DARK, SURFACE_BLUE, f"{F['rf_full_cv']} -> {F['rf_cv']}", "RandomForest random-subspace focus", "mtry draws stop wasting 1/3 of split candidates on p, concentrating 100 trees on nonlinear (tau, gamma)."),
        (5.06, f"~{float(F['smo_cv'].rstrip('%')):.1f}%", SEMANTIC_RED, SURFACE_RED, "Flat across 12, 11, 8 cols", "SMO linear hyperplane manifold ceiling", "Flat decision boundaries cannot curve around multiplicative tau * gamma couplings regardless of pruning."),
    ]
    for my, md, mc, mbg, msub, mnm, mds in mechs:
        rrect(s, MX, my, 6.26, 1.56, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
        rrect(s, MX + 0.12, my + 0.12, 1.56, 1.32, mbg, None, radius=0.06)
        rect(s, MX, my + 0.12, 0.045, 1.32, mc)
        add_tb(s, MX + 0.10, my + 0.34, 1.56, 0.48, md, font=FONT_HEAD, size=24.0, color=mc, align=PP_ALIGN.CENTER, line_spacing=1.0)
        add_tb(s, MX + 0.10, my + 0.88, 1.56, 0.38, msub, font=FONT_BODY, size=8.6, color=INK_MUTED, align=PP_ALIGN.CENTER)
        add_tb(s, MX + 1.92, my + 0.24, 4.18, 0.28, mnm, font=FONT_BODY, size=11.4, bold=True, color=INK)
        add_tb(s, MX + 1.92, my + 0.58, 4.18, 0.86, mds, font=FONT_BODY, size=10.0, color=INK_MUTED, line_spacing=1.28)

    vline(s, 7.04, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_tb(s, 7.26, 1.40, 5.52, 0.22, "Schema-safe production wrapper (models/RANDOMFOREST)", font=FONT_BODY, size=9.4, bold=True, color=INK_MUTED)
    add_pic_fit(s, fig("svg-wrapper.png"), 7.26, 1.70, 5.52, 5.08)

    # =========================================================================
    # SLIDE 15 · Algorithm: SimpleKMeans & AddCluster (Triển)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 15)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 15, "Unsupervised Clustering: SimpleKMeans (seed = 42) & AddCluster", "Spherical Euclidean clustering recovers the 63.80% ZeroR majority prior — an honest geometric negative control.", presenters)

    lx, lw = MX, 5.20
    add_tb(s, lx, 1.40, lw, 0.22, "Track A  |  SimpleKMeans & AddCluster benchmark (N = 8,000 train)", font=FONT_BODY, size=9.4, bold=True, color=INK_MUTED)
    add_ibm_table(
        s,
        lx,
        1.70,
        lw,
        [1.90, 1.25, 2.05],
        ["KMeans config", "Purity / CV", "Scientific read-out"],
        [
            ["K = 2, 3, 4 (full)", F["k234"], "Matches ZeroR majority prior"],
            ["K = 6 (full)", F["k6"], "Marginal +2.81 pp shift"],
            ["no_p K = 4", F["nop_k4"], "Highest unsupervised purity"],
            ["AddCluster + RF", f"+{F['aug_gain']} pp", f"{F['aug_best']} CV (< RF no_p)"],
        ],
        row_h=0.40,
        hdr_h=0.34,
        font_size=9.5,
        left_cols=(0, 2),
        win_rows=(3,),
        warn_rows=(1,),
    )
    tf_km = add_tb(s, lx, 3.84, lw, 1.65)
    add_runs(tf_km, [("How SimpleKMeans runs: ", FONT_BODY, 10.2, True, INK), ("Partitions data by Euclidean distance to K centroids (seed = 42), then augments classifiers via AddCluster.", FONT_BODY, 10.2, False, INK_MUTED)], first_para=True, line_spacing=1.24, space_after=6.0)
    add_runs(tf_km, [("Why spheres fail here: ", FONT_BODY, 10.2, True, INK), ("Uniformly sampled 8D inputs create zero density islands, so every Voronoi cell stays ~64% unstable.", FONT_BODY, 10.2, False, INK_MUTED)], first_para=False, line_spacing=1.24, space_after=0.0)

    rrect(s, lx, 5.50, lw, 1.20, SURFACE_RED, HAIRLINE, line_pt=0.75, radius=0.08)
    rect(s, lx, 5.60, 0.045, 1.00, SEMANTIC_RED)
    add_tb(s, lx + 0.18, 5.62, lw - 0.32, 0.22, "Honest Negative-Control Verdict", font=FONT_BODY, size=9.2, bold=True, color=SEMANTIC_RED)
    add_tb(s, lx + 0.18, 5.88, lw - 0.32, 0.72, f"Cluster IDs add at most +{F['aug_gain']} pp to full RF ({F['aug_best']}), still below RF no_p ({F['rf_cv']}). Unsupervised clustering cannot replace supervised tree ensembles here.", font=FONT_BODY, size=9.8, color=INK, line_spacing=1.22)

    vline(s, 5.96, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_pic_fit(s, fig("svg-algo-kmeans.png"), 6.14, 1.40, 6.64, 4.86)
    add_tb(s, 6.14, 6.34, 6.64, 0.44, "Figure 4F  |  Left: Euclidean centroids split uniform points cleanly down the middle. Right: purity parity vs ZeroR.", font=FONT_BODY, size=9.6, color=INK_MUTED, line_spacing=1.22)

    # =========================================================================
    # SLIDE 16 · Algorithm: seqmine Closed Sequential Pattern Mining (Triển)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 16)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 16, f"Sequential Mining: seqmine Discovers {F['patterns']} Patterns ({F['rule_lift']} Lift)", "Custom Java SeqMiner fulfills the Overview's sequence-mining mandate cleanly using reaction-lag cascades.", presenters)

    lx, lw = MX, 5.35
    rrect(s, lx, 1.42, lw, 0.34, SURFACE_BLUE, PRIMARY_DARK, line_pt=0.8, radius=0.05)
    add_tb(s, lx + 0.14, 1.47, lw - 0.28, 0.24, "Overview Requirement Fulfilled  |  Custom Java Closed SeqMiner", font=FONT_BODY, size=9.4, bold=True, color=PRIMARY_DARK)

    tf_sq = add_tb(s, lx, 1.88, lw, 2.35)
    for qi, (qh, qb) in enumerate([
        ("No fake timestamps", "UCI 471 has no wall-clock column. Each row maps to a 4-step physical reaction cascade: Producer P1 -> Consumers sorted by ascending lag tau."),
        ("Train-only quantile bins", "Tertile edges (Low / Med / High) are fit strictly on 8,000 train rows and frozen for the 2,000-row holdout."),
        ("Closed pattern & rule yield", f"Mined {F['patterns']} closed patterns and {F['rules']} rules in {F['seq_ms']} ms (minSupport = 0.06, minConf = 0.72, maxLen = 3)."),
    ]):
        add_runs(tf_sq, [(f"{qh}: ", FONT_BODY, 10.2, True, INK), (qb, FONT_BODY, 10.2, False, INK_MUTED)], first_para=(qi == 0), line_spacing=1.24, space_after=7.0)

    add_ibm_table(
        s,
        lx,
        4.30,
        lw,
        [3.35, 1.00, 1.00],
        ["Top Holdout Rule (=> stable)", "Conf", "Lift"],
        [[r["pat"], r["conf"], r["lift"]] for r in F["top_rules"]],
        row_h=0.38,
        hdr_h=0.32,
        font_size=9.1,
        left_cols=(0,),
        win_rows=(1,),
    )

    rrect(s, lx, 5.92, lw, 0.80, SURFACE_BLUE, HAIRLINE, line_pt=0.75, radius=0.07)
    rect(s, lx, 6.00, 0.045, 0.64, PRIMARY)
    add_tb(s, lx + 0.16, 6.02, lw - 0.28, 0.62, f"Physics alignment: fast, price-inelastic consumers reach {F['rule_conf']} holdout confidence and {F['rule_lift']} lift ({F['rule_hits']} hits).", font=FONT_BODY, size=9.8, color=INK, line_spacing=1.22)

    vline(s, 6.10, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_pic_fit(s, fig("svg-seqcascade.png"), 6.26, 1.40, 6.52, 1.18)
    add_tb(s, 6.26, 2.60, 6.52, 0.20, "4-step intra-episode cascade: Producer first -> Consumers ordered by ascending tau", font=FONT_BODY, size=8.8, color=INK_SUBTLE, align=PP_ALIGN.CENTER)
    add_pic_fit(s, fig("svg-algo-seqmine-bars.png"), 6.26, 2.86, 6.52, 3.88)

    # =========================================================================
    # SLIDE 17 · Step 4 Final Holdout Evaluation (Triển)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 17)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 17, f"Step 4 Final Holdout: RandomForest Cuts Errors by {F['red']}", f"Head-to-head scoring on {F['test_rows']:,} untouched rows proves true generalization across every calibration metric.", presenters)

    add_ledger_strip(
        s,
        1.36,
        [
            (f"{F['dt_err']} -> {F['rf_err']}", f"Errors / {F['test_rows']:,}", f"{F['dt_err_pct']} -> {F['rf_err_pct']}", SEMANTIC_RED),
            (f"-{F['red']}", "Error reduction", "Relative to J48", PRIMARY_DARK),
            (f"{F['dt']['srec']} -> {F['rf']['srec']}", "Stable recall", "+59 episodes rescued", PRIMARY_DARK),
            (f"{F['dt']['auc']} -> {F['rf']['auc']}", "Weighted ROC AUC", "Class-ranking margin", INK),
        ],
    )
    add_pic_fit(s, fig("svg-cm-compare.png"), 0.55, 2.44, 6.70, 4.34)
    vline(s, 7.46, 2.44, 4.34, 0.012, HAIRLINE, morph_key="DividerV")
    add_tb(s, 7.66, 2.44, 5.12, 0.22, f"Head-to-head holdout evaluation (N = {F['test_rows']:,})", font=FONT_BODY, size=9.4, bold=True, color=INK_MUTED)
    add_ibm_table(
        s,
        7.66,
        2.74,
        5.12,
        [2.22, 1.35, 1.55],
        ["Metric", "J48", "RandomForest"],
        [
            ["Accuracy", F["dt"]["acc"], F["rf"]["acc"]],
            ["Cohen's kappa", F["dt"]["kappa"], F["rf"]["kappa"]],
            ["Matthews MCC", F["dt"]["mcc"], F["rf"]["mcc"]],
            ["RMSE", F["dt"]["rmse"], F["rf"]["rmse"]],
            ["Stable F1", F["dt"]["sf1"], F["rf"]["sf1"]],
            ["Unstable F1", F["dt"]["uf1"], F["rf"]["uf1"]],
        ],
        row_h=0.40,
        hdr_h=0.34,
        font_size=10.0,
        left_cols=(0,),
        win_rows=(1,),
        win_col=2,
    )
    rrect(s, 7.66, 5.72, 5.12, 0.96, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
    add_tb(s, 7.84, 5.88, 4.76, 0.66, "Disagreement audit: RF rescues 179 errors missed by J48 (net +125), lifting kappa/MCC by +0.136 cleanly.", font=FONT_BODY, size=10.0, color=INK_MUTED, line_spacing=1.26)

    # =========================================================================
    # SLIDE 18 · Step 4 Runtime Pareto Frontier (Triển)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 18)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 18, "Step 4 Runtime Analysis: Pareto Accuracy vs Latency Trade-Off", "Per Step 4 rubric: comparing build time (fit/CV) against online 2,000-episode prediction speed.", presenters)

    add_pic_fit(s, fig("svg-pareto.png"), 0.55, 1.40, 6.50, 5.38)
    vline(s, 7.24, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_tb(s, 7.44, 1.40, 5.34, 0.22, "no_p runtime telemetry (CV/Fit on 8k, Predict on 2k)", font=FONT_BODY, size=9.2, bold=True, color=INK_MUTED)
    add_ibm_table(
        s,
        7.44,
        1.70,
        5.34,
        [1.24, 0.72, 0.70, 0.70, 1.98],
        ["Learner", "CV ms", "Fit ms", "Inf 2k", "Deployment verdict"],
        [[r["name"], r["cv"], r["fit"], r["infer"], r["verdict"]] for r in F["runtime"]],
        row_h=0.44,
        hdr_h=0.34,
        font_size=9.4,
        hdr_size=8.6,
        left_cols=(0, 4),
        win_rows=(5,),
    )
    rrect(s, 7.44, 4.72, 5.34, 1.96, SURFACE_BLUE, HAIRLINE, line_pt=0.75, radius=0.08)
    rect(s, 7.44, 4.82, 0.045, 1.76, PRIMARY)
    add_tb(s, 7.62, 4.86, 4.98, 0.22, "Two-tier operational deployment rule", font=FONT_BODY, size=9.2, bold=True, color=PRIMARY_DARK)
    tf12 = add_tb(s, 7.62, 5.14, 4.98, 0.60)
    add_runs(tf12, [(f"SCADA/EMS Center -> RandomForest ({F['rf_ho']}, ~70-199 ms / 2k)", FONT_BODY, 10.2, True, PRIMARY_DARK)], first_para=True, space_after=4.0)
    add_runs(tf12, [("Edge Relay Rules -> J48 (86.50%, 9-16 ms, explicit IF-THEN)", FONT_BODY, 10.2, True, INK)], first_para=False, space_after=0.0)
    add_tb(s, 7.62, 5.84, 4.98, 0.72, "Pay 1.87 s training offline once; serve binary RANDOMFOREST at sub-100 ms latency per 1k grid episodes.", font=FONT_BODY, size=9.8, color=INK_MUTED, line_spacing=1.24)

    # =========================================================================
    # SLIDE 19 · Verified Takeaways, Boundaries & Live CLI Demo (Triển)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 19)
    pm.add_morph_transition(s, duration_ms=650)
    add_chrome(s, 19, "Verified Takeaways, Honest Boundaries and Live CLI Demo", "End-to-end reproducibility verified from submission/code on both relative and absolute paths.", presenters)

    lx, lw = MX, 5.45
    rrect(s, lx, 1.42, lw, 2.40, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
    rect(s, lx, 1.52, 0.045, 2.20, PRIMARY)
    add_tb(s, lx + 0.18, 1.56, lw - 0.32, 0.24, "Verified engineering takeaways", font=FONT_BODY, size=9.6, bold=True, color=PRIMARY_DARK)
    add_tb(
        s,
        lx + 0.18,
        1.88,
        lw - 0.32,
        1.82,
        f"1.  {F['rf_ho']} unseen holdout accuracy (-{F['red1']} errors vs J48: {F['dt_err']} -> {F['rf_err']}; ROC AUC {F['rf']['auc']}).\n"
        "2.  Sum(p) = 0 pruning sealed inside FilteredClassifier (keeps 12-feature CLI compatibility).\n"
        f"3.  Lag-ordered seqmine cascades hit {F['rule_lift']} holdout lift ({F['rule_conf']} conf, {F['rules']} rules in {F['seq_ms']} ms).",
        font=FONT_BODY,
        size=10.0,
        color=INK,
        line_spacing=1.32,
    )

    rrect(s, lx, 3.98, lw, 1.58, SURFACE_RED, HAIRLINE, line_pt=0.75, radius=0.08)
    rect(s, lx, 4.08, 0.045, 1.38, SEMANTIC_RED)
    add_tb(s, lx + 0.18, 4.12, lw - 0.32, 0.22, "Honest methodological boundaries", font=FONT_BODY, size=9.4, bold=True, color=SEMANTIC_RED)
    add_tb(s, lx + 0.18, 4.40, lw - 0.32, 1.04, f"UCI 471 simulates idealized 4-node ODEs without wall-clock timestamps or PMU sensor noise; residual {F['boundary']} error clusters near the stab = 0 manifold boundary.", font=FONT_BODY, size=9.8, color=INK_MUTED, line_spacing=1.26)

    rrect(s, lx, 5.72, lw, 0.96, SURFACE, HAIRLINE, line_pt=0.75, radius=0.08)
    add_tb(s, lx + 0.18, 5.82, lw - 0.32, 0.20, "Future deployment & calibration roadmap", font=FONT_BODY, size=9.0, bold=True, color=INK)
    add_tb(s, lx + 0.18, 6.06, lw - 0.32, 0.52, "Apply isotonic probability calibration, PMU Gaussian noise stress-tests, and a 0.45-0.55 operator reject band on SCADA feeds.", font=FONT_BODY, size=9.5, color=INK_MUTED, line_spacing=1.22)

    vline(s, 6.20, 1.40, 5.38, 0.012, HAIRLINE, morph_key="DividerV")
    add_tb(s, 6.38, 1.40, 6.40, 0.22, "Verified live execution screenshot (submission/code/run.bat)", font=FONT_BODY, size=9.4, bold=True, color=PRIMARY_DARK)
    add_pic_fit(s, fig("svg-terminal-demo.png"), 6.38, 1.70, 6.40, 4.02)

    rrect(s, 6.38, 5.86, 6.40, 0.82, SURFACE_BLUE, HAIRLINE, line_pt=0.75, radius=0.07)
    add_tb(s, 6.54, 5.96, 6.08, 0.20, "Full 6-mode demo command (Windows PowerShell inside submission/code):", font=FONT_BODY, size=8.8, bold=True, color=PRIMARY_DARK)
    add_tb(s, 6.54, 6.20, 6.08, 0.38, r".\run.bat   (compiles DmClassifier.java + runs J48, RF, KMeans & seqmine in ~60s)", font=FONT_BODY, size=9.4, bold=True, color=INK)

    # =========================================================================
    # SLIDE 20 · Thank You & Complete Algorithm Q&A Defense Index (Triển)
    # =========================================================================
    s = new_slide(prs)
    add_morph_stage(s, 20)
    pm.add_morph_transition(s, duration_ms=700)

    add_tb(s, 1.10, 0.64, 11.133, 0.24, "IT160IU Principles of Data Mining   /   HCMIU Fall 2026", font=FONT_BODY, size=9.6, color=PRIMARY_DARK, align=PP_ALIGN.CENTER)
    add_tb(s, 1.10, 1.04, 11.133, 0.90, "Thank You", font=FONT_HEAD, size=50.0, color=INK, align=PP_ALIGN.CENTER, line_spacing=1.0)
    add_tb(s, 1.10, 2.02, 11.133, 0.32, "We welcome your questions and live CLI verification across all 8 data-mining methods.", font=FONT_BODY, size=12.5, color=INK_MUTED, align=PP_ALIGN.CENTER)

    add_tb(s, 1.10, 2.66, 11.133, 0.22, "Oral defense Q&A quick index (all algorithms & safety contracts)", font=FONT_BODY, size=9.4, bold=True, color=INK_MUTED, align=PP_ALIGN.CENTER)

    qa_items = [
        ("01", "Why drop stab & p1..p4?", "stab leaks 100%; Sum(p)=0 & |r|<=0.023 -> RandomForest +0.95 pp"),
        ("02", "Why does J48 hit 97.63% train?", "367-leaf overfitting; true unseen score is 86.11% CV / 86.50% HO"),
        ("03", "Why do SMO & NaiveBayes trail?", "Curved tau*gamma boundary beats flat hyperplanes & independence"),
        ("04", "Why does IBk jump +4.84 pp?", "No p1..p4 distance noise (89.95% HO), yet 925 ms query penalty"),
        ("05", "SimpleKMeans parity vs SeqMine?", "Uniform box keeps KMeans at 63.80%; lag cascade hits 2.46x lift"),
        ("06", "Schema guard & g1..g4 physics?", "Exit code 2 on drift; g1..g4 = economic price elasticity [s^-1]"),
    ]
    qx_cols = (1.10, 6.82)
    for qi, (qnum, qtitle, qsub) in enumerate(qa_items):
        ci = qi % 2
        ri = qi // 2
        qx = qx_cols[ci]
        qy = 2.98 + ri * 0.84
        rrect(s, qx, qy, 5.42, 0.72, SURFACE, HAIRLINE, line_pt=0.75, radius=0.07)
        rect(s, qx, qy + 0.10, 0.045, 0.52, PRIMARY)
        add_tb(s, qx + 0.16, qy + 0.12, 0.42, 0.26, qnum, font=FONT_BODY, size=10.5, bold=True, color=PRIMARY_DARK)
        add_tb(s, qx + 0.58, qy + 0.10, 4.68, 0.24, qtitle, font=FONT_BODY, size=10.6, bold=True, color=INK)
        add_tb(s, qx + 0.58, qy + 0.38, 4.68, 0.24, qsub, font=FONT_BODY, size=9.2, color=INK_MUTED)

    rrect(s, 1.10, 5.74, 11.133, 0.92, SURFACE_BLUE, HAIRLINE, line_pt=0.75, radius=0.08)
    add_tb(
        s,
        1.30,
        5.86,
        10.733,
        0.26,
        "Huỳnh Quốc An (01–07)   |   Bùi Tuấn Đạt (08–14)   |   Lê Hoàng Ngọc Triển (15–20)   |   Trịnh Đình Duy (Lead Eng, 0 Slides)",
        font=FONT_BODY,
        size=10.0,
        bold=True,
        color=INK,
        align=PP_ALIGN.CENTER,
    )
    add_tb(
        s,
        1.30,
        6.22,
        10.733,
        0.24,
        f"RandomForest no_p: {F['rf_ho']} holdout   |   -{F['red']} errors vs J48   |   ROC AUC {F['rf']['auc']}   |   {F['patterns']} SeqMine patterns ({F['rule_lift']} lift)",
        font=FONT_BODY,
        size=9.2,
        color=PRIMARY_DARK,
        align=PP_ALIGN.CENTER,
    )

    add_tb(s, MX, 7.04, 7.5, 0.22, "IT160IU Principles of Data Mining — HCMIU Fall 2026", font=FONT_BODY, size=8.8, color=INK_SUBTLE, morph_key="FooterCourse")
    add_tb(s, MX + 7.5, 7.04, CONTENT_W - 7.5, 0.22, f"Slide {TOTAL_SLIDES:02d} / {TOTAL_SLIDES:02d}   |   Presenter: {presenters[TOTAL_SLIDES]}", font=FONT_BODY, size=8.8, color=INK_SUBTLE, align=PP_ALIGN.RIGHT)

    for slide, note in zip(prs.slides, notes):
        slide.notes_slide.notes_text_frame.text = note

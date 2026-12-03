"""OOXML Morph transition, visual depth, auto-play animation, and validator helpers.

Implements Microsoft PowerPoint Morph (``p159:morph`` with ``p:fade`` fallback),
``!!``-prefixed morph object matching across consecutive slides, subtle linear
gradients and soft outer shadows, staggered auto-play ``<p:timing>`` entrance
builds (``evt="onBegin"`` + ``withEffect``), and strict schema-order OOXML
verification.
"""

from __future__ import annotations

import pathlib
import zipfile
from typing import Iterable

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn

NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
NS_P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
NS_P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"

# Strict <p:sld> schema order
_SLD_ORDER = {
    qn("p:cSld"): 0,
    qn("p:clrMapOvr"): 1,
    qn("p:transition"): 2,
    f"{{{NS_MC}}}AlternateContent": 2,
    qn("p:timing"): 3,
    qn("p:extLst"): 4,
}


def mark_morph(shape, key: str):
    """Tag shape with PowerPoint's ``!!`` morph-lock prefix."""
    clean = key[2:] if key.startswith("!!") else key
    shape.name = f"!!{clean}"
    return shape


def apply_outer_shadow(
    shape,
    *,
    blur_pt: float = 10.0,
    dist_pt: float = 3.0,
    angle_deg: float = 90.0,
    color_hex: str = "0D1B2A",
    alpha_pct: int = 14,
):
    """Apply a crisp, subtle outer drop shadow in strict DrawingML spPr order."""
    spPr = shape._element.spPr
    for tag in ("a:effectLst", "a:effectDag"):
        for old in spPr.findall(qn(tag)):
            spPr.remove(old)

    eff = etree.Element(qn("a:effectLst"))
    shdw = etree.SubElement(
        eff,
        qn("a:outerShdw"),
        {
            "blurRad": str(int(round(blur_pt * 12700))),
            "dist": str(int(round(dist_pt * 12700))),
            "dir": str(int(round((angle_deg % 360.0) * 60000))),
            "algn": "tl",
            "rotWithShape": "0",
        },
    )
    clr = etree.SubElement(shdw, qn("a:srgbClr"), {"val": color_hex.upper()})
    etree.SubElement(clr, qn("a:alpha"), {"val": str(int(alpha_pct * 1000))})

    # Insert before extLst if present
    ext = spPr.find(qn("a:extLst"))
    if ext is not None:
        spPr.insert(list(spPr).index(ext), eff)
    else:
        spPr.append(eff)
    return shape


def apply_linear_gradient(
    shape,
    color1_hex: str,
    color2_hex: str,
    *,
    angle_deg: float = 135.0,
    alpha1_pct: int = 100,
    alpha2_pct: int = 100,
):
    """Replace shape fill with a smooth 2-stop linear gradient."""
    spPr = shape._element.spPr
    for tag in ("a:noFill", "a:solidFill", "a:gradFill", "a:pattFill", "a:blipFill"):
        for old in spPr.findall(qn(tag)):
            spPr.remove(old)

    grad = etree.Element(qn("a:gradFill"), {"rotWithShape": "1"})
    gs_lst = etree.SubElement(grad, qn("a:gsLst"))

    for pos, col, apct in ((0, color1_hex, alpha1_pct), (100000, color2_hex, alpha2_pct)):
        gs = etree.SubElement(gs_lst, qn("a:gs"), {"pos": str(pos)})
        srgb = etree.SubElement(gs, qn("a:srgbClr"), {"val": col.upper()})
        if apct < 100:
            etree.SubElement(srgb, qn("a:alpha"), {"val": str(int(apct * 1000))})

    etree.SubElement(
        grad,
        qn("a:lin"),
        {"ang": str(int(round((angle_deg % 360.0) * 60000))), "scaled": "1"},
    )

    # Insert after prstGeom / custGeom and before ln / effectLst
    insert_idx = len(list(spPr))
    for i, child in enumerate(spPr):
        if child.tag in (qn("a:ln"), qn("a:effectLst"), qn("a:effectDag"), qn("a:extLst")):
            insert_idx = i
            break
    spPr.insert(insert_idx, grad)
    return shape


def set_shape_fill_alpha(shape, alpha_pct: int):
    """Set opacity percentage (0-100) on an existing solid-filled shape."""
    spPr = shape._element.spPr
    sf = spPr.find(qn("a:solidFill"))
    if sf is None:
        return shape
    srgb = sf.find(qn("a:srgbClr"))
    if srgb is None:
        return shape
    for old in srgb.findall(qn("a:alpha")):
        srgb.remove(old)
    etree.SubElement(srgb, qn("a:alpha"), {"val": str(int(max(0, min(100, alpha_pct)) * 1000))})
    return shape


def _insert_in_sld_order(sld, elem):
    target_rank = _SLD_ORDER.get(elem.tag, 99)
    idx = len(list(sld))
    for i, ch in enumerate(sld):
        if _SLD_ORDER.get(ch.tag, 99) > target_rank:
            idx = i
            break
    sld.insert(idx, elem)


def add_morph_transition(slide, *, duration_ms: int = 950, option: str = "byObject"):
    """Attach PowerPoint 2019+/365 Morph transition with safe fade fallback."""
    sld = slide._element
    for tag in (qn("p:transition"), f"{{{NS_MC}}}AlternateContent"):
        for old in sld.findall(tag):
            sld.remove(old)

    mc = etree.Element(
        f"{{{NS_MC}}}AlternateContent",
        nsmap={"mc": NS_MC},
    )
    choice = etree.SubElement(
        mc,
        f"{{{NS_MC}}}Choice",
        {"Requires": "p159"},
        nsmap={"p159": NS_P159},
    )
    trans_c = etree.SubElement(
        choice,
        f"{{{NS_P}}}transition",
        {"spd": "med", f"{{{NS_P14}}}dur": str(int(duration_ms))},
        nsmap={"p14": NS_P14},
    )
    etree.SubElement(trans_c, f"{{{NS_P159}}}morph", {"option": option})

    fb = etree.SubElement(mc, f"{{{NS_MC}}}Fallback")
    trans_fb = etree.SubElement(fb, f"{{{NS_P}}}transition", {"spd": "med"})
    etree.SubElement(trans_fb, f"{{{NS_P}}}fade")

    _insert_in_sld_order(sld, mc)
    return mc


def _is_filled_autoshape(shape) -> bool:
    """Return True if shape is an AutoShape with a visible solid/gradient fill."""
    el = shape._element
    if not el.tag.endswith("}sp"):
        return False
    nv = el.find(qn("p:nvSpPr"))
    if nv is not None:
        cNvSpPr = nv.find(qn("p:cNvSpPr"))
        if cNvSpPr is not None and cNvSpPr.get("txBox") == "1":
            return False
    spPr = el.find(qn("p:spPr"))
    if spPr is None:
        return False
    return spPr.find(qn("a:solidFill")) is not None or spPr.find(qn("a:gradFill")) is not None


_EFFECT_SPEC = {
    "fade": (10, 0, "fade", False),
    "wipe_left": (22, 8, "wipe(left)", False),
    "wipe_down": (22, 4, "wipe(down)", False),
    "rise": (42, 0, "fade", True),
}


def add_auto_timing(slide, entries: Iterable[tuple[object, str, int, int]]):
    """Build automatic staggered entrance animations (zero click-traps).

    Args:
        slide: python-pptx Slide object.
        entries: iterable of ``(shape, effect, delay_ms, dur_ms)`` where
            ``effect`` is one of ``fade``, ``wipe_left``, ``wipe_down``, ``rise``.
            Any shape prefixed with ``!!`` is automatically skipped so Morph
            interpolation and entrance timing never conflict.
    """
    filtered: list[tuple[object, str, int, int]] = []
    seen_ids: set[int] = set()
    for shp, effect, delay_ms, dur_ms in entries:
        if shp is None:
            continue
        name = getattr(shp, "name", "") or ""
        if name.startswith("!!"):
            continue
        sid = int(shp.shape_id)
        if sid in seen_ids:
            continue
        if effect not in _EFFECT_SPEC:
            raise ValueError(f"Unsupported animation effect: {effect!r}")
        seen_ids.add(sid)
        filtered.append((shp, effect, max(0, int(delay_ms)), max(120, int(dur_ms))))

    sld = slide._element
    for old in sld.findall(qn("p:timing")):
        sld.remove(old)

    if not filtered:
        return None

    next_id = 1

    def alloc_id() -> str:
        nonlocal next_id
        val = str(next_id)
        next_id += 1
        return val

    timing = etree.Element(f"{{{NS_P}}}timing")
    tn_lst = etree.SubElement(timing, f"{{{NS_P}}}tnLst")

    # Root tmRoot (id=1)
    root_par = etree.SubElement(tn_lst, f"{{{NS_P}}}par")
    root_ctn = etree.SubElement(
        root_par,
        f"{{{NS_P}}}cTn",
        {"id": alloc_id(), "dur": "indefinite", "restart": "never", "nodeType": "tmRoot"},
    )
    root_children = etree.SubElement(root_ctn, f"{{{NS_P}}}childTnLst")

    # mainSeq (id=2)
    seq_id = alloc_id()
    seq = etree.SubElement(root_children, f"{{{NS_P}}}seq", {"concurrent": "1", "nextAc": "seek"})
    seq_ctn = etree.SubElement(
        seq,
        f"{{{NS_P}}}cTn",
        {"id": seq_id, "dur": "indefinite", "nodeType": "mainSeq"},
    )
    seq_children = etree.SubElement(seq_ctn, f"{{{NS_P}}}childTnLst")

    # Outer click/begin container required by PowerPoint for Previous/Next slide navigation
    outer_par = etree.SubElement(seq_children, f"{{{NS_P}}}par")
    outer_ctn = etree.SubElement(outer_par, f"{{{NS_P}}}cTn", {"id": alloc_id(), "fill": "hold"})
    outer_st = etree.SubElement(outer_ctn, f"{{{NS_P}}}stCondLst")
    etree.SubElement(outer_st, f"{{{NS_P}}}cond", {"delay": "indefinite"})
    begin_cond = etree.SubElement(outer_st, f"{{{NS_P}}}cond", {"evt": "onBegin", "delay": "0"})
    etree.SubElement(begin_cond, f"{{{NS_P}}}tn", {"val": seq_id})
    outer_children = etree.SubElement(outer_ctn, f"{{{NS_P}}}childTnLst")

    # Inner with-group wrapper (delay="0") holding all staggered withEffect items
    with_par = etree.SubElement(outer_children, f"{{{NS_P}}}par")
    with_ctn = etree.SubElement(with_par, f"{{{NS_P}}}cTn", {"id": alloc_id(), "fill": "hold"})
    with_st = etree.SubElement(with_ctn, f"{{{NS_P}}}stCondLst")
    etree.SubElement(with_st, f"{{{NS_P}}}cond", {"delay": "0"})
    auto_children = etree.SubElement(with_ctn, f"{{{NS_P}}}childTnLst")

    for shp, effect, delay_ms, dur_ms in filtered:
        sid_str = str(int(shp.shape_id))
        preset_id, preset_sub, filt, has_rise = _EFFECT_SPEC[effect]

        item_par = etree.SubElement(auto_children, f"{{{NS_P}}}par")
        item_ctn = etree.SubElement(
            item_par,
            f"{{{NS_P}}}cTn",
            {
                "id": alloc_id(),
                "presetID": str(preset_id),
                "presetClass": "entr",
                "presetSubtype": str(preset_sub),
                "fill": "hold",
                "grpId": "0",
                "nodeType": "withEffect",
            },
        )
        st = etree.SubElement(item_ctn, f"{{{NS_P}}}stCondLst")
        etree.SubElement(st, f"{{{NS_P}}}cond", {"delay": str(delay_ms)})
        item_ch = etree.SubElement(item_ctn, f"{{{NS_P}}}childTnLst")

        # 1. Reveal visibility
        p_set = etree.SubElement(item_ch, f"{{{NS_P}}}set")
        s_bhvr = etree.SubElement(p_set, f"{{{NS_P}}}cBhvr")
        s_ctn = etree.SubElement(
            s_bhvr,
            f"{{{NS_P}}}cTn",
            {"id": alloc_id(), "dur": "1", "fill": "hold"},
        )
        s_st = etree.SubElement(s_ctn, f"{{{NS_P}}}stCondLst")
        etree.SubElement(s_st, f"{{{NS_P}}}cond", {"delay": "0"})
        s_tgt = etree.SubElement(s_bhvr, f"{{{NS_P}}}tgtEl")
        etree.SubElement(s_tgt, f"{{{NS_P}}}spTgt", {"spid": sid_str})
        s_attr = etree.SubElement(s_bhvr, f"{{{NS_P}}}attrNameLst")
        etree.SubElement(s_attr, f"{{{NS_P}}}attrName").text = "style.visibility"
        s_to = etree.SubElement(p_set, f"{{{NS_P}}}to")
        etree.SubElement(s_to, f"{{{NS_P}}}strVal", {"val": "visible"})

        # 2. Visual filter (fade / wipe)
        p_eff = etree.SubElement(
            item_ch,
            f"{{{NS_P}}}animEffect",
            {"transition": "in", "filter": filt},
        )
        e_bhvr = etree.SubElement(p_eff, f"{{{NS_P}}}cBhvr")
        etree.SubElement(e_bhvr, f"{{{NS_P}}}cTn", {"id": alloc_id(), "dur": str(dur_ms)})
        e_tgt = etree.SubElement(e_bhvr, f"{{{NS_P}}}tgtEl")
        etree.SubElement(e_tgt, f"{{{NS_P}}}spTgt", {"spid": sid_str})

        # 3. Subtle Y float-up for 'rise'
        if has_rise:
            p_anim = etree.SubElement(
                item_ch,
                f"{{{NS_P}}}anim",
                {"calcmode": "lin", "valueType": "num"},
            )
            a_bhvr = etree.SubElement(p_anim, f"{{{NS_P}}}cBhvr", {"additive": "base"})
            etree.SubElement(
                a_bhvr,
                f"{{{NS_P}}}cTn",
                {"id": alloc_id(), "dur": str(dur_ms), "fill": "hold"},
            )
            a_tgt = etree.SubElement(a_bhvr, f"{{{NS_P}}}tgtEl")
            etree.SubElement(a_tgt, f"{{{NS_P}}}spTgt", {"spid": sid_str})
            a_attr = etree.SubElement(a_bhvr, f"{{{NS_P}}}attrNameLst")
            etree.SubElement(a_attr, f"{{{NS_P}}}attrName").text = "ppt_y"
            tav_lst = etree.SubElement(p_anim, f"{{{NS_P}}}tavLst")
            for tm, expr in (("0", "#ppt_y+.032"), ("100000", "#ppt_y")):
                tav = etree.SubElement(tav_lst, f"{{{NS_P}}}tav", {"tm": tm})
                val = etree.SubElement(tav, f"{{{NS_P}}}val")
                etree.SubElement(val, f"{{{NS_P}}}strVal", {"val": expr})

    # prev / next conditions on seq
    prev_lst = etree.SubElement(seq, f"{{{NS_P}}}prevCondLst")
    pc = etree.SubElement(prev_lst, f"{{{NS_P}}}cond", {"evt": "onPrev", "delay": "0"})
    pt = etree.SubElement(pc, f"{{{NS_P}}}tgtEl")
    etree.SubElement(pt, f"{{{NS_P}}}sldTgt")

    next_lst = etree.SubElement(seq, f"{{{NS_P}}}nextCondLst")
    nc = etree.SubElement(next_lst, f"{{{NS_P}}}cond", {"evt": "onNext", "delay": "0"})
    nt = etree.SubElement(nc, f"{{{NS_P}}}tgtEl")
    etree.SubElement(nt, f"{{{NS_P}}}sldTgt")

    # bldLst matching every animated spid
    bld_lst = etree.SubElement(timing, f"{{{NS_P}}}bldLst")
    for shp, _eff, _dly, _dur in filtered:
        attrs = {"spid": str(int(shp.shape_id)), "grpId": "0"}
        if _is_filled_autoshape(shp):
            attrs["animBg"] = "1"
        etree.SubElement(bld_lst, f"{{{NS_P}}}bldP", attrs)

    _insert_in_sld_order(sld, timing)
    return timing


def validate_pptx_ooxml(pptx_path: pathlib.Path | str) -> dict:
    """Validate PPTX zip structure, strict OOXML ordering, animations, and Morph pairs."""
    path = pathlib.Path(pptx_path)
    errors: list[str] = []

    if not path.exists():
        raise FileNotFoundError(path)

    with zipfile.ZipFile(path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            errors.append(f"Corrupt ZIP member: {bad}")

    prs = Presentation(str(path))
    n_slides = len(prs.slides)
    morph_history: list[set[str]] = []
    slide_reports: list[dict] = []

    for idx, slide in enumerate(prs.slides, start=1):
        sld = slide._element

        # 1. Strict <p:sld> child order
        ranks = [_SLD_ORDER.get(ch.tag, 99) for ch in sld]
        if ranks != sorted(ranks):
            tags = [etree.QName(ch).localname for ch in sld]
            errors.append(f"Slide {idx:02d}: invalid <p:sld> child order {tags}")

        # 2. Zero unfilled placeholders
        phs = sld.findall(f".//{{{NS_P}}}ph")
        if phs:
            errors.append(f"Slide {idx:02d}: found {len(phs)} unfilled placeholder(s)")

        # 3. Shape IDs & !! morph names in spTree
        sp_ids: set[str] = set()
        morph_ids: set[str] = set()
        morph_names: set[str] = set()
        sp_tree = sld.find(f".//{{{NS_P}}}spTree")
        if sp_tree is not None:
            for cnv in sp_tree.findall(f".//{{{NS_P}}}cNvPr"):
                sid = cnv.get("id")
                nm = cnv.get("name", "")
                if sid:
                    sp_ids.add(sid)
                    if nm.startswith("!!"):
                        morph_ids.add(sid)
                        morph_names.add(nm)
        morph_history.append(morph_names)

        # 4. Timing cTn uniqueness & spid verification
        timing_el = sld.find(f"{{{NS_P}}}timing")
        ctn_ids = [el.get("id") for el in timing_el.findall(f".//{{{NS_P}}}cTn") if el.get("id")] if timing_el is not None else []
        if len(ctn_ids) != len(set(ctn_ids)):
            errors.append(f"Slide {idx:02d}: duplicate <p:cTn> id values in <p:timing>")

        tgt_spids = {el.get("spid") for el in timing_el.findall(f".//{{{NS_P}}}spTgt") if el.get("spid")} if timing_el is not None else set()
        bld_spids = {el.get("spid") for el in timing_el.findall(f".//{{{NS_P}}}bldP") if el.get("spid")} if timing_el is not None else set()
        missing_spids = (tgt_spids | bld_spids) - sp_ids
        if missing_spids:
            errors.append(f"Slide {idx:02d}: <p:timing> references missing spid(s) {sorted(missing_spids)}")
        if tgt_spids != bld_spids:
            errors.append(f"Slide {idx:02d}: spTgt {sorted(tgt_spids)} != bldP {sorted(bld_spids)}")

        overlap_morph = (tgt_spids | bld_spids) & morph_ids
        if overlap_morph:
            errors.append(f"Slide {idx:02d}: morph-locked !! shapes also animated in timing: {sorted(overlap_morph)}")

        # 5. Verify genuine PowerPoint WithPrevious mainSeq wrapper (prevents ← back-nav lock)
        if timing_el is not None:
            main_seq_ctn = None
            for el in timing_el.findall(f".//{{{NS_P}}}cTn"):
                if el.get("nodeType") == "mainSeq":
                    main_seq_ctn = el
                    break
            if main_seq_ctn is None:
                errors.append(f"Slide {idx:02d}: <p:timing> missing mainSeq <p:cTn>")
            else:
                ms_id = main_seq_ctn.get("id")
                outer_ctn = main_seq_ctn.find(f"./{{{NS_P}}}childTnLst/{{{NS_P}}}par/{{{NS_P}}}cTn")
                if outer_ctn is None:
                    errors.append(f"Slide {idx:02d}: mainSeq missing outer container <p:cTn>")
                else:
                    conds = outer_ctn.findall(f"./{{{NS_P}}}stCondLst/{{{NS_P}}}cond")
                    has_indef = any(c.get("delay") == "indefinite" for c in conds)
                    has_tn_begin = any(
                        c.get("evt") == "onBegin"
                        and c.get("delay") == "0"
                        and (c.find(f"./{{{NS_P}}}tn") is not None and c.find(f"./{{{NS_P}}}tn").get("val") == ms_id)
                        for c in conds
                    )
                    if not (has_indef and has_tn_begin):
                        errors.append(
                            f"Slide {idx:02d}: mainSeq outer container missing delay='indefinite' + onBegin tn={ms_id}"
                        )
                    inner_ctn = outer_ctn.find(f"./{{{NS_P}}}childTnLst/{{{NS_P}}}par/{{{NS_P}}}cTn")
                    if inner_ctn is None or not any(
                        c.get("delay") == "0" for c in inner_ctn.findall(f"./{{{NS_P}}}stCondLst/{{{NS_P}}}cond")
                    ):
                        errors.append(f"Slide {idx:02d}: mainSeq missing nested delay='0' with-group wrapper")

        has_morph = bool(sld.findall(f".//{{{NS_P159}}}morph"))
        matched_prev = len(morph_names & morph_history[-2]) if idx >= 2 else 0
        if idx >= 2 and not has_morph:
            errors.append(f"Slide {idx:02d}: missing p159:morph transition")
        if idx >= 2 and matched_prev < 4:
            errors.append(f"Slide {idx:02d}: only {matched_prev} matched !! morph pairs from slide {idx - 1:02d} (< 4)")

        slide_reports.append(
            {
                "slide": idx,
                "morph": has_morph,
                "morph_shapes": len(morph_names),
                "matched_prev": matched_prev,
                "animated_shapes": len(bld_spids),
            }
        )

    if errors:
        raise ValueError("OOXML validation failed:\n  - " + "\n  - ".join(errors))

    return {
        "path": str(path),
        "slides": n_slides,
        "status": "PASS",
        "details": slide_reports,
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python pptx_motion.py <path-to-pptx>")
        sys.exit(2)
    report = validate_pptx_ooxml(sys.argv[1])
    print(f"OOXML Validation: {report['status']} ({report['slides']} slides) -> {report['path']}")
    for row in report["details"]:
        print(
            f"  Slide {row['slide']:02d} | morph={row['morph']} "
            f"| !!_shapes={row['morph_shapes']} (matched_prev={row['matched_prev']}) "
            f"| animated={row['animated_shapes']}"
        )

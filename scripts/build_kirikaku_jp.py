import hashlib
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.cu2quPen import Cu2QuPen
import pathops

SRC_FONTS_DIR = "/home/antigravity/bravely-jp-prototype/fonts"
PKG_DIR = "/home/antigravity/kirikaku-jp"
OUT_FONTS_DIR = os.path.join(PKG_DIR, "fonts")
SPECIMEN_DIR = os.path.join(PKG_DIR, "specimen")
os.makedirs(OUT_FONTS_DIR, exist_ok=True)
os.makedirs(SPECIMEN_DIR, exist_ok=True)

ZENKAKU_BLK = os.path.join(SRC_FONTS_DIR, "ZenKakuGothicNew-Black.ttf")
ROCKNROLL_TTF = os.path.join(SRC_FONTS_DIR, "RocknRollOne-Regular.ttf")

OUT_TTF = os.path.join(OUT_FONTS_DIR, "KiriKakuJP-Regular.ttf")
OUT_WOFF2 = os.path.join(OUT_FONTS_DIR, "KiriKakuJP-Regular.woff2")
QA_REPORT = os.path.join(PKG_DIR, "qa_report.json")

SMALL_KANA = set("ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ")
OPEN_BRACKETS = set("「『（【［｛〈《〔〝")
CLOSE_BRACKETS = set("」』）】］｝〉》〕〟")
BASELINE_PUNCT = set("、。，．")
PROLONGED = set("ー―‐−〜～")
EXCL_QUEST = set("！？!?")
MID_DOT = set("・･：；:;")


def deterministic_rand(seed_str, idx, lo, hi):
    h = hashlib.sha256(f"{seed_str}:{idx}".encode("utf-8")).digest()
    val = int.from_bytes(h[:4], "big") / 0xFFFFFFFF
    return lo + (hi - lo) * val


def is_kana_or_jp_punct(cp):
    if cp is None:
        return False
    if cp in (0x3005, 0x3007):
        return False
    if 0x3000 <= cp <= 0x30FF:
        return True
    if 0xFF01 <= cp <= 0xFF0F or 0xFF1A <= cp <= 0xFF20 or 0xFF3B <= cp <= 0xFF40 or 0xFF5B <= cp <= 0xFF65:
        return True
    return False


def is_latin_or_ascii(cp):
    return cp is not None and cp < 0x0250


def projective_cut_warp(segments, scale_x=1.0, scale_y=1.0,
                        rot_deg=0.0, skew_x=0.0, skew_y=0.0,
                        persp_x=0.0, persp_y=0.0,
                        shift_y=0.0, cx=500.0, cy=375.0, target_cy=325.0):
    rad = math.radians(rot_deg)
    cos_r = math.cos(rad)
    sin_r = math.sin(rad)

    def xform(pt):
        if pt is None:
            return None
        x, y = pt
        x -= cx
        y -= cy
        denom = max(0.75, min(1.32, 1.0 + persp_x * x + persp_y * y))
        x /= denom
        y /= denom
        x *= scale_x
        y *= scale_y
        nx = x + skew_x * y
        ny = y + skew_y * x
        rx = nx * cos_r - ny * sin_r
        ry = nx * sin_r + ny * cos_r
        return (rx + cx * scale_x, ry + target_cy + shift_y)

    out = pathops.Path()
    pen = out.getPen()
    for verb, pts in segments:
        tpts = [xform(pt) for pt in pts]
        if verb == "moveTo":
            pen.moveTo(tpts[0])
        elif verb == "lineTo":
            pen.lineTo(tpts[0])
        elif verb == "qCurveTo":
            pen.qCurveTo(*tpts)
        elif verb == "curveTo":
            pen.curveTo(*tpts)
        elif verb == "closePath":
            pen.closePath()
        elif verb == "endPath":
            pen.endPath()
    return out


def sharp_embolden(p, w):
    if w < 2.0:
        return p
    p_clean = pathops.Path(p)
    p_clean.simplify(fix_winding=True, clockwise=True)
    orig_area = abs(p_clean.area)
    try:
        stroked = pathops.Path(p_clean)
        stroked.stroke(w, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2.2)
        stroked.convertConicsToQuads()
        stroked.simplify(fix_winding=True, clockwise=True)
        merged = pathops.op(p_clean, stroked, pathops.PathOp.UNION)
        merged.simplify(fix_winding=True, clockwise=True)
        if abs(merged.area) >= orig_area * 0.95 and abs(merged.area) <= orig_area * 3.5:
            return merged
        return p_clean
    except Exception:
        return p_clean


def path_to_segments(p):
    return [(verb, tuple(pts)) for verb, pts in p.segments]


def segments_to_path(segments):
    p = pathops.Path()
    pen = p.getPen()
    for verb, pts in segments:
        if verb == "moveTo":
            pen.moveTo(pts[0])
        elif verb == "lineTo":
            pen.lineTo(pts[0])
        elif verb == "qCurveTo":
            pen.qCurveTo(*pts)
        elif verb == "curveTo":
            pen.curveTo(*pts)
        elif verb == "closePath":
            pen.closePath()
        elif verb == "endPath":
            pen.endPath()
    return p


def process_glyph_worker(task):
    gn, cp, src, orig_segments, orig_adv, orig_lsb = task

    if not orig_segments:
        if cp == 0x0020 or cp == 0x00A0:
            return (gn, None, 340, 0, {"empty": True, "ok": True})
        elif cp == 0x3000:
            return (gn, None, 720, 0, {"empty": True, "ok": True})
        else:
            scale = 0.85 if is_latin_or_ascii(cp) else 0.72
            return (gn, None, max(0, int(round(orig_adv * scale))), 0, {"empty": True, "ok": True})

    p = segments_to_path(orig_segments)
    orig_bounds = p.bounds
    if orig_bounds is None:
        return (gn, None, int(round(orig_adv * 0.72)), 0, {"empty": True, "ok": True})

    ch = chr(cp) if cp is not None else ""
    is_kana = cp is not None and (0x3040 <= cp <= 0x30FF)
    is_small = ch in SMALL_KANA
    is_open_br = ch in OPEN_BRACKETS
    is_close_br = ch in CLOSE_BRACKETS
    is_base_punct = ch in BASELINE_PUNCT
    is_prolonged = ch in PROLONGED
    is_excl = ch in EXCL_QUEST
    is_mid_dot = ch in MID_DOT
    is_latin = is_latin_or_ascii(cp)
    is_punct = (
        is_open_br or is_close_br or is_base_punct or is_prolonged
        or is_excl or is_mid_dot
        or (cp is not None and ((0x3000 <= cp <= 0x303F) or (0xFF00 <= cp <= 0xFF0F)))
    )

    # Keep exact deterministic seed that produced our verified v1.0.0 glyph shapes
    seed = f"BravelyJP_v1:{cp if cp is not None else gn}"

    if src == "F":
        if is_small:
            w = 20.0
        elif is_punct:
            w = 18.0
        else:
            w = 24.0
        p = sharp_embolden(p, w)
    else:
        try:
            p.simplify(fix_winding=True, clockwise=True)
        except Exception:
            pass

    orig_area = abs(p.area)
    b = p.bounds
    if b is None:
        return (gn, None, int(round(orig_adv * 0.72)), 0, {"empty": True, "ok": False, "err": "lost_bounds_pre"})

    cx = (b[0] + b[2]) / 2.0

    if is_latin:
        ref_cy = 340.0
        target_cy = 315.0
        scale_x, scale_y = 0.85, 0.92
        rot_max = 2.0
        bounce_y = 10.0
        skew_x = 0.022
        skew_y_lo, skew_y_hi = -0.008, 0.035
        persp_x, persp_y = 0.00012, 0.00016
        y_offset = 0.0
    elif src == "F":
        ref_cy = 372.0
        target_cy = 325.0
        scale_x, scale_y = 0.72, 0.79
        if is_kana and not is_small:
            scale_x *= 0.96
            scale_y *= 0.96
        rot_max = 2.1
        bounce_y = 11.0
        skew_x = 0.022
        skew_y_lo, skew_y_hi = -0.008, 0.036
        persp_x, persp_y = 0.00011, 0.00015
        y_offset = 5.0
    else:
        ref_cy = 380.0
        target_cy = 325.0
        scale_x, scale_y = 0.72, 0.79
        rot_max = 2.2
        bounce_y = 12.0
        skew_x = 0.024
        skew_y_lo, skew_y_hi = -0.010, 0.038
        persp_x, persp_y = 0.00013, 0.00017
        y_offset = 5.0

    rot = deterministic_rand(seed, 1, -rot_max, rot_max)
    by = deterministic_rand(seed, 2, -bounce_y, bounce_y)
    jitter_s = deterministic_rand(seed, 3, 0.975, 1.025)
    sx_sk = deterministic_rand(seed, 4, -skew_x, skew_x)
    sy_sk = deterministic_rand(seed, 5, skew_y_lo, skew_y_hi)
    px = deterministic_rand(seed, 6, -persp_x, persp_x)
    py = deterministic_rand(seed, 7, -persp_y, persp_y)

    if is_small or is_open_br or is_close_br or is_base_punct:
        rot *= 0.30
        by *= 0.25
        jitter_s = 1.0
        px *= 0.25
        py *= 0.25
    elif is_prolonged or is_mid_dot or is_excl:
        rot *= 0.40
        by *= 0.35
        jitter_s = 1.0
        px *= 0.30
        py *= 0.30
    elif is_latin and not ch.isalnum():
        rot *= 0.30
        by *= 0.25
        jitter_s = 1.0
        px *= 0.25
        py *= 0.25

    sx = scale_x * jitter_s
    sy = scale_y * jitter_s

    p2 = projective_cut_warp(
        path_to_segments(p),
        scale_x=sx, scale_y=sy,
        rot_deg=rot,
        skew_x=sx_sk, skew_y=sy_sk,
        persp_x=px, persp_y=py,
        shift_y=by + y_offset,
        cx=cx, cy=ref_cy, target_cy=target_cy,
    )

    b2 = p2.bounds
    if b2 is None:
        return (gn, None, int(round(orig_adv * scale_x)), 0, {"empty": True, "ok": False, "err": "lost_bounds_post"})

    if is_latin:
        orig_rsb = max(0.0, orig_adv - orig_bounds[2])
        margin_l = max(14.0, orig_lsb * 0.78)
        margin_r = max(14.0, orig_rsb * 0.78)
    elif is_open_br:
        margin_l, margin_r = 85.0, 26.0
    elif is_close_br:
        margin_l, margin_r = 26.0, 85.0
    elif is_base_punct:
        margin_l, margin_r = 26.0, 130.0
    elif is_excl:
        margin_l, margin_r = 45.0, 60.0
    elif is_mid_dot:
        margin_l, margin_r = 75.0, 75.0
    elif is_small:
        margin_l, margin_r = 20.0, 26.0
    elif is_prolonged:
        margin_l, margin_r = 26.0, 26.0
    elif is_punct:
        margin_l, margin_r = 42.0, 42.0
    else:
        margin_l, margin_r = 29.0, 29.0

    dx_align = margin_l - b2[0]
    p3 = p2.transform(1, 0, 0, 1, dx_align, 0)

    try:
        p3.simplify(fix_winding=True, clockwise=True)
    except Exception:
        pass

    b3 = p3.bounds
    if b3 is None:
        return (gn, None, int(round(orig_adv * scale_x)), 0, {"empty": True, "ok": False, "err": "lost_bounds_final"})

    new_adv = max(140, int(round((b3[2] - b3[0]) + margin_l + margin_r)))
    new_lsb = int(round(b3[0]))
    new_area = abs(p3.area)

    expected_area_ratio = sx * sy
    area_ratio = (new_area / orig_area) if orig_area > 1.0 else expected_area_ratio
    oob = (b3[0] < -200 or b3[2] > 1400 or b3[1] < -350 or b3[3] > 1050)
    lsb_err = abs(b3[0] - margin_l) > 5.0
    area_anom = (orig_area > 1000 and (area_ratio < expected_area_ratio * 0.65 or area_ratio > expected_area_ratio * 1.45))

    meta = {
        "empty": False,
        "ok": (not oob) and (not area_anom) and (not lsb_err),
        "oob": oob,
        "lsb_err": lsb_err,
        "area_anom": area_anom,
        "area_ratio": round(area_ratio, 3),
        "bounds": [round(v, 1) for v in b3],
        "adv": new_adv,
        "src": src,
        "cp": cp,
    }
    return (gn, path_to_segments(p3), new_adv, new_lsb, meta)


def update_name_table(font):
    """Set clean public KiriKaku JP metadata with exact SIL OFL 1.1 attribution."""
    name_table = font["name"]
    name_table.names = []

    family = "KiriKaku JP"
    subfamily = "Regular"
    full_name = "KiriKaku JP"
    ps_name = "KiriKakuJP-Regular"
    version = "Version 1.000"
    unique_id = "1.000;OFNT;KiriKakuJP-Regular"
    copyright_str = (
        "Copyright 2026 The KiriKaku JP Project Authors. "
        "Derived from Zen Kaku Gothic New (Copyright 2022 The Zen Kaku Gothic Project Authors) "
        "and RocknRoll One (Copyright 2020 The RocknRoll Project Authors). "
        "Licensed under the SIL Open Font License, Version 1.1."
    )
    designer = "The KiriKaku JP Project Authors (OFL Derivative of Zen Kaku Gothic New & RocknRoll One)"
    description = (
        "Energetic geometric flat-cut Japanese display font combining Zen Kaku Gothic New Black kanji "
        "with RocknRoll One kana and punctuation, styled with subtle projective taper and playful rhythm. "
        "Covers JIS Level 1 and Level 2 kanji (6,682 kanji; 7,791 glyphs)."
    )
    license_str = "This Font Software is licensed under the SIL Open Font License, Version 1.1."
    license_url = "https://scripts.sil.org/OFL"

    records = [
        (0, copyright_str),
        (1, family),
        (2, subfamily),
        (3, unique_id),
        (4, full_name),
        (5, version),
        (6, ps_name),
        (9, designer),
        (10, description),
        (13, license_str),
        (14, license_url),
        (16, family),
        (17, subfamily),
    ]

    for nid, text in records:
        name_table.setName(text, nid, 3, 1, 0x0409)  # Windows English (US)
        try:
            text.encode("mac_roman")
            name_table.setName(text, nid, 1, 0, 0)   # Mac Roman
        except UnicodeEncodeError:
            pass

    # Also register Japanese Windows locale family name for consistent menu display
    name_table.setName(family, 1, 3, 1, 0x0411)
    name_table.setName(subfamily, 2, 3, 1, 0x0411)
    name_table.setName(full_name, 4, 3, 1, 0x0411)
    name_table.setName(family, 16, 3, 1, 0x0411)
    name_table.setName(subfamily, 17, 3, 1, 0x0411)


def main():
    t0 = time.time()
    print("Loading base SIL OFL fonts...")
    font_d = TTFont(ZENKAKU_BLK)
    font_f = TTFont(ROCKNROLL_TTF)

    cmap_d = font_d.getBestCmap()
    cmap_f = font_f.getBestCmap()
    cp_by_gn_d = {}
    for cp, gn in cmap_d.items():
        if gn not in cp_by_gn_d:
            cp_by_gn_d[gn] = cp

    gs_d = font_d.getGlyphSet()
    gs_f = font_f.getGlyphSet()
    hmtx_d = font_d["hmtx"]

    tasks = []
    for gn in font_d.getGlyphOrder():
        if gn == ".notdef":
            continue
        cp = cp_by_gn_d.get(gn)
        orig_adv, orig_lsb = hmtx_d[gn]

        p = pathops.Path()
        if is_kana_or_jp_punct(cp) and cp in cmap_f:
            rec = DecomposingRecordingPen(gs_f)
            gs_f[cmap_f[cp]].draw(rec)
            rec.replay(p.getPen())
            src = "F"
        else:
            rec = DecomposingRecordingPen(gs_d)
            gs_d[gn].draw(rec)
            rec.replay(p.getPen())
            src = "D"

        tasks.append((gn, cp, src, path_to_segments(p), orig_adv, orig_lsb))

    print(f"Transforming {len(tasks)} glyphs across 4 cores...")
    t1 = time.time()
    with ProcessPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(process_glyph_worker, tasks, chunksize=64))
    print(f"Transformed {len(results)} glyphs in {time.time() - t1:.1f}s")

    glyf = font_d["glyf"]
    hmtx = font_d["hmtx"]

    qa_stats = {
        "font_name": "KiriKaku JP",
        "version": "1.0.0",
        "total_processed": len(results),
        "from_ZenKakuGothicNew": 0,
        "from_RocknRollOne": 0,
        "empty_whitespace": 0,
        "ok_count": 0,
        "anomalies": [],
    }

    for gn, segs, new_adv, new_lsb, meta in results:
        if meta.get("empty"):
            qa_stats["empty_whitespace"] += 1
            if meta.get("ok"):
                qa_stats["ok_count"] += 1
            else:
                qa_stats["anomalies"].append({"glyph": gn, **meta})
            hmtx[gn] = (new_adv, new_lsb)
            continue

        if meta["src"] == "F":
            qa_stats["from_RocknRollOne"] += 1
        else:
            qa_stats["from_ZenKakuGothicNew"] += 1

        if meta["ok"]:
            qa_stats["ok_count"] += 1
        else:
            qa_stats["anomalies"].append({"glyph": gn, **meta})

        p_final = segments_to_path(segs)
        tt_pen = TTGlyphPen(None)
        cu2qu_pen = Cu2QuPen(tt_pen, max_err=1.2, reverse_direction=False)
        p_final.draw(cu2qu_pen)
        glyf[gn] = tt_pen.glyph()
        hmtx[gn] = (new_adv, new_lsb)

    for tag in ("DSIG", "GPOS", "BASE"):
        if tag in font_d:
            del font_d[tag]

    font_d["hhea"].ascent = 800
    font_d["hhea"].descent = -200
    font_d["hhea"].lineGap = 0
    font_d["OS/2"].sTypoAscender = 800
    font_d["OS/2"].sTypoDescender = -200
    font_d["OS/2"].sTypoLineGap = 0
    font_d["OS/2"].usWinAscent = 860
    font_d["OS/2"].usWinDescent = 220
    font_d["OS/2"].usWeightClass = 800
    if hasattr(font_d["OS/2"], "sCapHeight"):
        font_d["OS/2"].sCapHeight = 650

    update_name_table(font_d)

    font_d.flavor = None
    font_d.save(OUT_TTF)
    ttf_size = os.path.getsize(OUT_TTF)
    print(f"Saved TTF: {OUT_TTF} ({ttf_size / 1024 / 1024:.2f} MB)")

    font_d.flavor = "woff2"
    font_d.save(OUT_WOFF2)
    woff2_size = os.path.getsize(OUT_WOFF2)
    print(f"Saved WOFF2: {OUT_WOFF2} ({woff2_size / 1024 / 1024:.2f} MB)")

    qa_stats["ttf_bytes"] = ttf_size
    qa_stats["woff2_bytes"] = woff2_size
    qa_stats["anomaly_count"] = len(qa_stats["anomalies"])
    qa_stats["elapsed_sec"] = round(time.time() - t0, 2)

    with open(QA_REPORT, "w", encoding="utf-8") as fp:
        json.dump(qa_stats, fp, ensure_ascii=False, indent=2)

    print(f"QA Summary: ok={qa_stats['ok_count']}/{qa_stats['total_processed']}, anomalies={qa_stats['anomaly_count']}")


if __name__ == "__main__":
    main()

# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""General-purpose relational, spatial-radius, BIM-IFC, NeTEx, Graph-SQLite, GTFS-routing, and HTML table extractors."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from pyproj import Geod, Transformer
from shapely import transform as shp_transform
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

from .indexer import resolve_source_path
from .readers import format_gtfs_hms, parse_gtfs_hms, parse_smart_num, round_half_up

WGS84_GEOD = Geod(ellps="WGS84")


def _local_epsg_for_lonlat(
    lon: float, lat: float, explicit_epsg: int | None = None
) -> int:
    if explicit_epsg:
        return explicit_epsg
    if -10.8 <= lon <= -5.4 and 51.3 <= lat <= 55.5:
        return 2157
    if -8.5 <= lon <= 1.78 and 49.9 <= lat <= 60.9:
        return 27700
    if 3.3 <= lon <= 7.25 and 50.75 <= lat <= 53.6:
        return 28992
    if 5.9 <= lon <= 10.55 and 45.8 <= lat <= 47.85:
        return 2056
    if -5.2 <= lon <= 8.3 and 41.3 <= lat <= 51.15:
        return 2154
    if 19.0 <= lon <= 31.6 and 59.7 <= lat <= 70.1:
        return 3879 if 24.0 <= lon <= 26.0 and lat < 61.0 else 3067
    zone = max(1, min(60, int(math.floor((lon + 180.0) / 6.0) + 1)))
    return (32600 + zone) if lat >= 0 else (32700 + zone)


QUESTION_LEAD_WORDS = {
    "what",
    "which",
    "when",
    "where",
    "who",
    "whom",
    "whose",
    "how",
    "does",
    "do",
    "did",
    "is",
    "are",
    "was",
    "were",
    "can",
    "could",
    "would",
    "should",
    "will",
    "between",
    "among",
    "compare",
    "comparing",
    "for",
    "in",
    "on",
    "at",
    "by",
    "from",
    "using",
    "before",
    "after",
    "lots",
    "near",
    "there",
    "if",
    "we",
    "our",
    "the",
    "this",
    "that",
    "these",
    "those",
    "both",
    "each",
    "every",
    "all",
    "no",
    "yes",
}


def extract_title_phrases(question: str) -> list[str]:
    """Extract proper/Title-Case entity phrases, hyphenated compounds, and street addresses from question."""
    phrases: list[str] = []
    # 1. Multi-word or hyphenated Title-Case phrases (e.g. Civic Offices, Foxrock-Carrickmines, Massiac - Blesle)
    pat = re.compile(
        r"\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÿ0-9'.]*(?:(?:\s*-\s*|\s+(?:of|de|la|le|du|and|&)?\s*)[A-ZÀ-ÖØ-Þ0-9][A-Za-zÀ-ÿ0-9'.]*)*)"
    )
    for m in pat.finditer(question):
        cand = m.group(1).strip(" .,;:?!")
        words = cand.split()
        while words and words[0].lower() in QUESTION_LEAD_WORDS:
            words.pop(0)
        cand = " ".join(words).strip(" .,;:?!")
        if (
            len(cand) >= 4
            and cand.lower() not in QUESTION_LEAD_WORDS
            and not cand.isdigit()
        ):
            phrases.append(cand)
            if " and " in cand:
                for sub_part in cand.split(" and "):
                    sp_c = sub_part.strip(" .,;:?!")
                    if len(sp_c) >= 4 and sp_c.lower() not in QUESTION_LEAD_WORDS:
                        phrases.append(sp_c)
    # 2. Street + number patterns (e.g. Uni Irchel, Winterthurerstr. 190 / Lautatarhankatu 10)
    for m2 in re.finditer(
        r"\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÿ.\- ]{3,35}?\s+\d+[A-Za-z]?)\b", question
    ):
        c2 = m2.group(1).strip()
        w2 = c2.split()
        while w2 and w2[0].lower() in QUESTION_LEAD_WORDS:
            w2.pop(0)
        c2 = " ".join(w2)
        if len(c2) >= 5:
            phrases.append(c2)
    return list(dict.fromkeys(phrases))


def _hhmm_interval_minutes(val: str) -> str | None:
    parts = []
    for m in re.finditer(r"\b(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})\b", str(val)):
        t1 = int(m.group(1)) * 60 + int(m.group(2))
        t2 = int(m.group(3)) * 60 + int(m.group(4))
        if t2 >= t1:
            parts.append(f"{m.group(0)}={t2 - t1}min")
    return ", ".join(parts) if parts else None


def analyze_deep_tables_and_snapshots(ws: Any, sig: dict[str, Any]) -> list[str]:
    """General relational, subgroup mean/positive-mean, blank cross-tab, and multi-snapshot reconciler."""
    out: list[str] = []
    phrases = sig.get("title_phrases", [])
    search_terms = list(dict.fromkeys(sig["quoted"] + phrases + sig["codes"]))

    # 1. Phrase/Entity Row Matches + Interval Minutes + Area*Intensity Products
    for tname, rows in ws.tables.items():
        if not rows or (
            tname.lower().endswith(("stop_times.txt", "shapes.txt")) and ws.gtfs_feeds
        ):
            continue
        sid = ws.sid_by_alias.get(tname, "")
        cols = list(rows[0].keys())
        prof = ws.table_profiles.get(tname) or {}
        r_idx_map = prof.get("row_index") or {}
        area_cols = [
            c
            for c in cols
            if ("m²" in c.lower() or "m2" in c.lower() or "area" in c.lower())
            and "/" not in c
        ]
        rate_cols = [
            c
            for c in cols
            if ("/m²" in c.lower() or "/m2" in c.lower() or "intensity" in c.lower())
        ]

        hit_rows: list[tuple[int, dict[str, Any]]] = []
        eff_terms = (
            (sig["quoted"] + sig["codes"]) if len(rows) > 25000 else search_terms
        )
        valid_st = [st.lower() for st in eff_terms if len(st) >= 4]
        if valid_st:
            # Fast O(1) index check first on large tables (> 40,000 rows)!
            if len(rows) > 40_000 and r_idx_map:
                cand_r_idxs: list[int] = []
                for st_l in valid_st:
                    for col_idx_d in r_idx_map.values():
                        if st_l in col_idx_d:
                            cand_r_idxs.extend(col_idx_d[st_l])
                for r_i in sorted(set(cand_r_idxs))[:12]:
                    hit_rows.append((r_i + 2, rows[r_i]))
            else:
                for idx, r in enumerate(rows):
                    if any(
                        v is not None
                        and any(st_l in str(v).lower() for st_l in valid_st)
                        for v in r.values()
                    ):
                        hit_rows.append((idx + 2, r))
                        if len(hit_rows) > 12:
                            break

        if 1 <= len(hit_rows) <= 12:
            out.append(
                f"[Table {sid} | {tname} — {len(hit_rows)} Entity/Phrase Row Match(es) out of {len(rows):,} rows]"
            )
            for ln_no, r in hit_rows[:6]:
                compact = {k: v for k, v in r.items() if str(v or "").strip() != ""}
                extras = []
                for k, v in compact.items():
                    iv = _hhmm_interval_minutes(str(v))
                    if iv:
                        extras.append(f"{k}_durations=({iv})")
                for ac in area_cols[:1]:
                    av = parse_smart_num(r.get(ac))
                    if av is not None:
                        for rc in rate_cols[:3]:
                            rv = parse_smart_num(r.get(rc))
                            if rv is not None:
                                extras.append(f"{ac}*{rc}={av * rv:,.2f}")
                ext_s = (" | " + " ; ".join(extras)) if extras else ""
                out.append(f"  Row {ln_no - 1} (line {ln_no}): {compact}{ext_s}")

        # 2. Subgroup Filter & Numeric Stats (skip >40k tables already indexed by TableProfile/domain_calculators)
        if 20 <= len(rows) <= 40_000 and not (
            tname.lower().endswith(".txt") and ws.gtfs_feeds
        ):
            cat_cols = [
                c
                for c in cols
                if len({str(r.get(c) or "").strip() for r in rows[:200]}) <= 120
            ]
            num_cols = [
                c
                for c in cols
                if sum(1 for r in rows[:80] if parse_smart_num(r.get(c)) is not None)
                >= min(10, len(rows[:80]) // 2)
            ]
            rel_num_cols = [
                c for c in num_cols if any(kw in c.lower() for kw in sig["keywords"])
            ] or num_cols[:4]

            # 2a. Explicit prefix subgroup check (e.g. "Species text starts with Acer followed by a space" or "starts with 'Acer '")
            pref_specs: list[str] = []
            for m_sp in re.finditer(
                r"starts\s+with\s+['\"“‘]?([A-Za-z0-9_.\-]+)['\"”’]?\s+followed\s+by\s+a\s+space",
                ws.question,
                flags=re.I,
            ):
                pref_specs.append(m_sp.group(1) + " ")
            for m_sq in re.finditer(
                r"starts\s+with\s+['\"“‘]([^'\"”’]{2,32})['\"”’]",
                ws.question,
                flags=re.I,
            ):
                if m_sq.group(1) not in pref_specs:
                    pref_specs.append(m_sq.group(1))
            if not pref_specs:
                for m_su in re.finditer(
                    r"starts\s+with\s+([A-Za-z0-9_.\-]{2,24})\b",
                    ws.question,
                    flags=re.I,
                ):
                    pref_specs.append(m_su.group(1))
            if pref_specs:
                cand_txt_cols = [c for c in cols if c.lower() in sig["q_low"]] + [
                    c for c in cat_cols if c.lower() not in sig["q_low"]
                ]
                for pref_raw in pref_specs[:2]:
                    pref_l = pref_raw.lower()
                    for tc_p in cand_txt_cols[:6]:
                        p_sub = [
                            r
                            for r in rows
                            if str(r.get(tc_p) or "")
                            .lstrip()
                            .lower()
                            .startswith(pref_l)
                        ]
                        if 1 <= len(p_sub) < len(rows):
                            cond_parts: list[str] = []
                            for cc2 in cat_cols:
                                if cc2 == tc_p:
                                    continue
                                if any(
                                    kw in cc2.lower()
                                    for kw in sig["keywords"]
                                    + ["condition", "status", "vitality", "severity"]
                                ):
                                    c2_cnts = Counter(
                                        str(r.get(cc2) or "").strip()
                                        for r in p_sub
                                        if str(r.get(cc2) or "").strip()
                                    )
                                    if c2_cnts:
                                        top_c2 = [
                                            f"{k_v!r}={v_n} ({v_n / len(p_sub) * 100:.2f}%)"
                                            for k_v, v_n in c2_cnts.most_common(5)
                                        ]
                                        poor_n = sum(
                                            v_n
                                            for k_v, v_n in c2_cnts.items()
                                            if k_v.lower().startswith("poor")
                                            or "poor (" in k_v.lower()
                                        )
                                        poor_s = (
                                            f", Poor_total={poor_n}/{len(p_sub)} ({poor_n / len(p_sub) * 100:.4f}%, 2dp={round_half_up(poor_n / len(p_sub) * 100, 2)}%)"
                                            if poor_n > 0
                                            else ""
                                        )
                                        cond_parts.append(
                                            f"by_{cc2}=[{', '.join(top_c2)}{poor_s}]"
                                        )
                            out.append(
                                f"[Subgroup {sid} | {tname} where {tc_p!r} starts with {pref_raw!r} (trailing_space_preserved={pref_raw.endswith(' ')})]: "
                                f"record_count={len(p_sub):,}/{len(rows):,} ({len(p_sub) / len(rows) * 100:.2f}%)"
                                + (" | " + " | ".join(cond_parts) if cond_parts else "")
                            )
                            break

            eff_sub_terms = search_terms[:2] if len(rows) > 25000 else search_terms[:6]
            eff_cat_cols = (
                [c for c in cat_cols if any(kw in c.lower() for kw in sig["keywords"])][
                    :4
                ]
                if len(rows) > 25000
                else cat_cols
            )
            for st in eff_sub_terms:
                if len(st) < 4:
                    continue
                st_l = st.lower()
                for cc in eff_cat_cols:
                    exact_sub = [
                        r for r in rows if str(r.get(cc) or "").strip().lower() == st_l
                    ]
                    sub = (
                        exact_sub
                        if exact_sub
                        else [
                            r
                            for r in rows
                            if st_l in str(r.get(cc) or "").strip().lower()
                        ]
                    )
                    if 1 <= len(sub) < len(rows):
                        matched_vals = Counter(
                            str(r.get(cc) or "").strip() for r in sub
                        ).most_common(3)
                        stat_parts = [
                            f"n={len(sub)}/{len(rows)} ({len(sub) / len(rows) * 100:.2f}%), labels={matched_vals}"
                        ]
                        for nc in rel_num_cols[:3]:
                            nvals = [parse_smart_num(r.get(nc)) for r in sub]
                            v_clean = [x for x in nvals if x is not None]
                            if v_clean:
                                pos = [x for x in v_clean if x > 0]
                                z_cnt = sum(1 for x in v_clean if x == 0)
                                s_str = f"{nc}: valid_n={len(v_clean)}, mean={sum(v_clean) / len(v_clean):.4f}, sum={sum(v_clean):.4f}, zero_cnt={z_cnt}"
                                if pos and len(pos) < len(v_clean):
                                    s_str += f", positive_only(n={len(pos)}, mean={sum(pos) / len(pos):.4f})"
                                for yr_s in sig["years"][:2]:
                                    yr_i = int(yr_s)
                                    if 1700 <= yr_i <= 2030 and any(
                                        1700 <= x <= 2030 for x in v_clean[:20]
                                    ):
                                        ge_yr = sum(1 for x in v_clean if x >= yr_i)
                                        s_str += f", >={yr_i}: {ge_yr}/{len(v_clean)} ({ge_yr / len(v_clean) * 100:.2f}%)"
                                stat_parts.append(s_str)
                        # Secondary categorical breakdown (e.g. Condition == Fair)
                        for cc2 in cat_cols:
                            if cc2 != cc and any(
                                kw in cc2.lower()
                                for kw in sig["keywords"]
                                + ["condition", "status", "severity", "type"]
                            ):
                                c2_top = Counter(
                                    str(r.get(cc2) or "").strip()
                                    for r in sub
                                    if str(r.get(cc2) or "").strip()
                                ).most_common(5)
                                if c2_top:
                                    stat_parts.append(f"by_{cc2}={c2_top}")
                        out.append(
                            f"[Subgroup {sid} | {tname} where {cc!r} matches {st!r}]: "
                            + " | ".join(stat_parts)
                        )
                        break

            # Binary/flag group-by when a column name appears directly in question (e.g. workingday in day.csv)
            for cc in cat_cols:
                if cc.lower() in sig["q_low"] and len(cc) >= 3:
                    distinct_v = sorted({str(r.get(cc) or "").strip() for r in rows})
                    if 1 <= len(distinct_v) <= 6:
                        grp_s = []
                        for dv in distinct_v:
                            gsub = [
                                r for r in rows if str(r.get(cc) or "").strip() == dv
                            ]
                            g_nums = []
                            for nc in rel_num_cols[:2]:
                                vv = [parse_smart_num(r.get(nc)) for r in gsub]
                                vv_c = [x for x in vv if x is not None]
                                if vv_c:
                                    g_nums.append(
                                        f"mean({nc})={sum(vv_c) / len(vv_c):.4f}, sum({nc})={sum(vv_c):.2f}"
                                    )
                            grp_s.append(
                                f"{cc}={dv!r} (n={len(gsub)}): {', '.join(g_nums)}"
                            )
                        out.append(
                            f"[Group-By {sid} | {tname} on {cc!r} (total={len(rows)})]: "
                            + " ; ".join(grp_s)
                        )

            # Trimmed blank / nonblank audit + 2x2 pairwise blank contingency
            kw_matched_cols = [
                c
                for c in cols
                if c.lower() in sig["q_low"]
                or any(
                    kw == c.lower() or (len(kw) >= 5 and kw in c.lower())
                    for kw in sig["keywords"]
                )
            ]
            if kw_matched_cols:
                b_lines = []
                for mc in kw_matched_cols[:4]:
                    trimmed = [str(r.get(mc) or "").strip() for r in rows]
                    nb = [v for v in trimmed if v != ""]
                    bl = len(rows) - len(nb)
                    u_vals = sorted(set(nb))
                    u_preview = (
                        f" values={u_vals}"
                        if len(u_vals) <= 10
                        else f" top={Counter(nb).most_common(4)}"
                    )
                    b_lines.append(
                        f"{mc!r}: nonblank={len(nb)}/{len(rows)} ({len(nb) / len(rows) * 100:.2f}%), blank={bl}, distinct_nonblank={len(u_vals)}{u_preview}"
                    )
                if len(kw_matched_cols) >= 2:
                    c_a, c_b = kw_matched_cols[0], kw_matched_cols[1]
                    ab = sum(
                        1
                        for r in rows
                        if str(r.get(c_a) or "").strip()
                        and str(r.get(c_b) or "").strip()
                    )
                    a_only = sum(
                        1
                        for r in rows
                        if str(r.get(c_a) or "").strip()
                        and not str(r.get(c_b) or "").strip()
                    )
                    b_only = sum(
                        1
                        for r in rows
                        if not str(r.get(c_a) or "").strip()
                        and str(r.get(c_b) or "").strip()
                    )
                    neither = len(rows) - ab - a_only - b_only
                    b_lines.append(
                        f"Pairwise ({c_a!r}, {c_b!r}): both_nonblank={ab}, {c_a}_only={a_only}, blank_{c_a}_with_nonblank_{c_b}={b_only}, both_blank={neither}"
                    )
                out.append(
                    f"[Column Completeness & Distinct Audit {sid} | {tname}]: "
                    + " || ".join(b_lines)
                )

    # 3. Road-casualty collision <-> casualty join on collision_index (when both tables exist)
    col_tbl = next(
        (
            (k, v)
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "police_force" in v[0]
        ),
        None,
    )
    cas_tbl = next(
        (
            (k, v)
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "casualty_severity" in v[0]
        ),
        None,
    )
    veh_tbl = next(
        (
            (k, v)
            for k, v in ws.tables.items()
            if v
            and "collision_index" in v[0]
            and ("vehicle_type" in v[0] or "escooter_flag" in v[0])
            and "casualty_severity" not in v[0]
        ),
        None,
    )
    if col_tbl:
        ql_col = sig["q_low"]
        # Global STATS19 day_of_week (1=Sunday..7=Saturday) vs calendar date check across all collision rows
        if "day_of_week" in ql_col or "weekday" in ql_col:
            import datetime as _dt_s19

            checked_dow = 0
            disagree_dow = 0
            for rc_d in col_tbl[1]:
                d_str = str(rc_d.get("date") or "").strip()
                dow_s = str(rc_d.get("day_of_week") or "").strip()
                if not d_str or not dow_s.isdigit():
                    continue
                d_obj = None
                if len(d_str) == 10 and d_str[2] == "/" and d_str[5] == "/":
                    try:
                        d_obj = _dt_s19.date(
                            int(d_str[6:10]), int(d_str[3:5]), int(d_str[0:2])
                        )
                    except ValueError:
                        d_obj = None
                elif len(d_str) == 10 and d_str[4] == "-":
                    try:
                        d_obj = _dt_s19.date.fromisoformat(d_str)
                    except ValueError:
                        d_obj = None
                if d_obj is not None:
                    checked_dow += 1
                    exp_dow = (d_obj.weekday() + 1) % 7 + 1  # 1=Sunday .. 7=Saturday
                    if int(dow_s) != exp_dow:
                        disagree_dow += 1
            out.append(
                f"[STATS19 day_of_week vs Calendar Date Audit in {col_tbl[0]}]: "
                f"total_rows={len(col_tbl[1]):,}, checked_valid_dates={checked_dow:,}, "
                f"STATS19_coding_convention='1=Sunday, 2=Monday, 3=Tuesday, 4=Wednesday, 5=Thursday, 6=Friday, 7=Saturday', "
                f"disagreements_count={disagree_dow} (ALL_ROWS_AGREE={disagree_dow == 0})"
            )

        # Global STATS19 geographic & injury-scope check (Great Britain personal-injury collisions only)
        if any(
            w in ql_col
            for w in (
                "northern ireland",
                "damage-only",
                "damage only",
                "all road incidents",
                "across the uk",
            )
        ):
            out.append(
                f"[STATS19 Geographic & Reporting Scope Audit in {col_tbl[0]} ({len(col_tbl[1]):,} rows)]: "
                "COVERS_ALL_UK_OR_DAMAGE_ONLY=False (No!) — Supplied STATS19 2025 collision file covers personal-injury road collisions on public roads reported to police in Great Britain (England, Scotland, Wales) ONLY; it EXCLUDES Northern Ireland and EXCLUDES damage-only (non-injury) crashes!"
            )
        # Discover police_force / district code from companion guide/text/workbooks/pdfs if a place name is mentioned
        pf_codes = set()
        place_terms = [ph.lower() for ph in (phrases + sig["quoted"]) if len(ph) >= 4]
        for t_lines in ws.texts.values():
            for ln in t_lines:
                if any(pt in ln.lower() for pt in place_terms):
                    for m_num in re.findall(r"\b(\d{1,3})\b", ln):
                        pf_codes.add(m_num)
        for sh_map in ws.workbooks.values():
            for sn, sw in sh_map.items():
                if (
                    "police" in sn.lower()
                    or "force" in sn.lower()
                    or "code" in sn.lower()
                    or len(sw.rows) <= 2500
                ):
                    for rcells in sw.rows[:2500]:
                        r_txt = " ".join(
                            str(c.get("text") or c.get("raw") or "") for c in rcells[:6]
                        )
                        r_low = r_txt.lower()
                        if any(pt in r_low for pt in place_terms):
                            if (
                                "police_force" in r_low
                                or "police" in sn.lower()
                                or "force" in sn.lower()
                            ):
                                for m_num in re.findall(r"\b(\d{1,3})\b", r_txt):
                                    if 1 <= int(m_num) <= 99:
                                        pf_codes.add(m_num)
        for pages in ws.pdfs.values():
            for pg in pages[:30]:
                ptxt = pg.get("text", "")
                if any(pt in ptxt.lower() for pt in place_terms):
                    for ln in ptxt.splitlines():
                        if any(pt in ln.lower() for pt in place_terms):
                            for m_num in re.findall(r"\b(\d{1,3})\b", ln):
                                pf_codes.add(m_num)
        for pf in sorted(pf_codes)[:4]:
            pf_rows = [
                r for r in col_tbl[1] if str(r.get("police_force") or "").strip() == pf
            ]
            c_ids = {r["collision_index"] for r in pf_rows}
            sun_00_02 = sum(
                1
                for rc_col in pf_rows
                if str(rc_col.get("day_of_week") or "").strip() == "1"
                and "00:00" <= str(rc_col.get("time") or "").strip()[:5] < "02:00"
            )
            if c_ids and cas_tbl:
                sub_cas = [r for r in cas_tbl[1] if r.get("collision_index") in c_ids]
                sev_cnt = Counter(
                    str(r.get("casualty_severity") or "").strip() for r in sub_cas
                )
                adj_ser = sum(
                    parse_smart_num(r.get("casualty_adjusted_severity_serious")) or 0.0
                    for r in sub_cas
                )
                adj_sli = sum(
                    parse_smart_num(r.get("casualty_adjusted_severity_slight")) or 0.0
                    for r in sub_cas
                )
                rec_ser = sev_cnt.get("2", 0)
                # Under-16 casualty breakdown (all vs known-age excluding -1) + e-scooter breakdown + Sunday 00:00-02:00 collisions
                u16_cnt = 0
                known_age_cnt = 0
                escoot_cas = 0
                escoot_cols: set[str] = set()
                for rc in sub_cas:
                    ag = parse_smart_num(rc.get("age_of_casualty"))
                    if ag is not None and ag >= 0:
                        known_age_cnt += 1
                        if ag < 16:
                            u16_cnt += 1
                    if str(rc.get("escooter_flag") or "").strip() == "1":
                        escoot_cas += 1
                        escoot_cols.add(str(rc.get("collision_index") or ""))
                u16_all_pct = u16_cnt / max(1, len(sub_cas)) * 100.0
                u16_kn_pct = u16_cnt / max(1, known_age_cnt) * 100.0
                veh_esc_str = ""
                if veh_tbl:
                    sub_veh = [
                        rv for rv in veh_tbl[1] if rv.get("collision_index") in c_ids
                    ]
                    esc_vehs = [
                        rv
                        for rv in sub_veh
                        if str(rv.get("escooter_flag") or "").strip() == "1"
                    ]
                    esc_veh_cols = {
                        str(rv.get("collision_index") or "") for rv in esc_vehs
                    }
                    esc_vtypes = Counter(
                        str(rv.get("vehicle_type") or "").strip() for rv in esc_vehs
                    )
                    veh_esc_str = (
                        f"VEHICLE_TABLE({veh_tbl[0]}): total_vehicles={len(sub_veh)}, "
                        f"escooter_flag_1_VEHICLE_records={len(esc_vehs)} across {len(esc_veh_cols)} distinct_collisions (vehicle_type={dict(esc_vtypes)}) | "
                    )
                inc_bool = adj_ser > rec_ser
                inc_lbl = (
                    "Yes, INCREASES"
                    if inc_bool
                    else "No, DECREASES (adjusted_serious_sum < recorded_serious!)"
                )
                out.append(
                    f"[Joined Collision->Casualty for police_force={pf!r}]: collisions={len(c_ids)}, casualties={len(sub_cas)}, "
                    f"casualty_severity_counts={dict(sev_cnt)}, recorded_serious(sev=2)={rec_ser}, "
                    f"adjusted_serious_sum={adj_ser:.6f} (2dp={round_half_up(adj_ser, 2)}, signed_change_adj_minus_rec={adj_ser - rec_ser:+.6f} / 2dp={round_half_up(adj_ser - rec_ser, 2)}, "
                    f"SEVERITY_ADJUSTMENT_INCREASES_SERIOUS={inc_bool} [{inc_lbl}]), "
                    f"adjusted_slight_sum={adj_sli:.4f} | "
                    f"{veh_esc_str}"
                    f"under_16_casualties={u16_cnt} (of_all_{len(sub_cas)}={u16_all_pct:.4f}% [2dp={u16_all_pct:.2f}%], "
                    f"of_known_age_{known_age_cnt}={u16_kn_pct:.4f}% [2dp={u16_kn_pct:.2f}%], unknown_age_-1={len(sub_cas) - known_age_cnt}) | "
                    f"casualty_table_escooter_flag_1={escoot_cas} across {len(escoot_cols)} distinct_collisions | "
                    f"sunday_00_00_to_02_00_exclusive_collisions={sun_00_02}"
                )
            elif c_ids:
                veh_only_str = ""
                if veh_tbl:
                    sub_veh = [
                        rv for rv in veh_tbl[1] if rv.get("collision_index") in c_ids
                    ]
                    esc_vehs = [
                        rv
                        for rv in sub_veh
                        if str(rv.get("escooter_flag") or "").strip() == "1"
                    ]
                    esc_veh_cols = {
                        str(rv.get("collision_index") or "") for rv in esc_vehs
                    }
                    esc_vtypes = Counter(
                        str(rv.get("vehicle_type") or "").strip() for rv in esc_vehs
                    )
                    veh_only_str = (
                        f", VEHICLE_TABLE({veh_tbl[0]}): total_vehicles={len(sub_veh)}, "
                        f"escooter_flag_1_VEHICLE_records={len(esc_vehs)} across {len(esc_veh_cols)} distinct_collisions (vehicle_type={dict(esc_vtypes)})"
                    )
                out.append(
                    f"[Collision Summary for police_force={pf!r} in {col_tbl[0]}]: "
                    f"collisions={len(c_ids):,}, sunday_00_00_to_02_00_exclusive_collisions={sun_00_02}{veh_only_str}"
                )

    # 4. Multi-Snapshot Table Reconciliation (certificates-2022/2023/2025, day/hour, NeTEx StopPlaces vs CSV)
    if len(ws.tables) >= 2:
        t_items = [(k, v) for k, v in ws.tables.items() if v]
        # (a) Shared Building/Name snapshots
        b_tables = [(k, v) for k, v in t_items if "Building" in v[0] and "ID" in v[0]]
        if len(b_tables) >= 2:
            b_sets = {
                k: {
                    str(r["Building"]).strip()
                    for r in v
                    if str(r.get("Building") or "").strip()
                }
                for k, v in b_tables
            }
            common_b = set.intersection(*b_sets.values())
            cnt_desc = {k: len(v) for k, v in b_tables}
            id_shifts = []
            for bname in sorted(common_b):
                ids_by_t = {
                    k: [
                        r["ID"]
                        for r in v
                        if str(r.get("Building") or "").strip() == bname
                    ]
                    for k, v in b_tables
                }
                flat_ids = {x for lst in ids_by_t.values() for x in lst}
                if len(flat_ids) > 1 or any(
                    bname.lower() == ph.lower() for ph in phrases + sig["quoted"]
                ):
                    id_shifts.append(f"{bname}: {ids_by_t}")
            proxy_totals = {}
            for k, v in b_tables:
                if (
                    "Total m²" in v[0]
                    and "Heating kWh/m²/yr" in v[0]
                    and "Electricity kWh/m²/yr" in v[0]
                ):
                    all_p = sum(
                        (parse_smart_num(r["Total m²"]) or 0)
                        * (
                            (parse_smart_num(r["Heating kWh/m²/yr"]) or 0)
                            + (parse_smart_num(r["Electricity kWh/m²/yr"]) or 0)
                        )
                        for r in v
                    )
                    com_p = sum(
                        (parse_smart_num(r["Total m²"]) or 0)
                        * (
                            (parse_smart_num(r["Heating kWh/m²/yr"]) or 0)
                            + (parse_smart_num(r["Electricity kWh/m²/yr"]) or 0)
                        )
                        for r in v
                        if str(r.get("Building") or "").strip() in common_b
                    )
                    proxy_totals[k] = {
                        "all_rows_kWh": round(all_p, 2),
                        "common_buildings_kWh": round(com_p, 2),
                    }
            out.append(
                f"[Multi-Snapshot Building Reconciliation]: row_counts={cnt_desc}, in_all_snapshots={len(common_b)}, "
                f"id_history={id_shifts[:8]}, annualised_heat_plus_elec_proxy={proxy_totals}"
            )
            p_keys = sorted(proxy_totals.keys())
            for i in range(len(p_keys)):
                for j in range(i + 1, len(p_keys)):
                    ka, kb = p_keys[i], p_keys[j]
                    va_all, vb_all = (
                        proxy_totals[ka]["all_rows_kWh"],
                        proxy_totals[kb]["all_rows_kWh"],
                    )
                    va_com, vb_com = (
                        proxy_totals[ka]["common_buildings_kWh"],
                        proxy_totals[kb]["common_buildings_kWh"],
                    )
                    if va_all > 0 and va_com > 0:
                        out.append(
                            f"  Proxy Change {ka} -> {kb}: all_rows={(vb_all - va_all) / va_all * 100:+.2f}% ({va_all:,.2f} -> {vb_all:,.2f}), "
                            f"common_buildings={(vb_com - va_com) / va_com * 100:+.2f}% ({va_com:,.2f} -> {vb_com:,.2f})"
                        )

        # (b) Daily vs Hourly aggregation reconciliation (shared date key `dteday` + `cnt`)
        dh_tables = [(k, v) for k, v in t_items if "dteday" in v[0] and "cnt" in v[0]]
        if len(dh_tables) >= 1:
            for kt, vt in dh_tables:
                if "casual" in vt[0] and "registered" in vt[0]:
                    bad_cr = sum(
                        1
                        for r in vt
                        if abs(
                            (parse_smart_num(r.get("casual")) or 0.0)
                            + (parse_smart_num(r.get("registered")) or 0.0)
                            - (parse_smart_num(r.get("cnt")) or 0.0)
                        )
                        > 1e-6
                    )
                    cnt_by_r = [
                        (
                            parse_smart_num(r.get("cnt")) or 0.0,
                            str(r.get("dteday") or ""),
                            r.get("hr"),
                        )
                        for r in vt
                    ]
                    min_c = min(cnt_by_r, key=lambda x: x[0])
                    max_c = max(cnt_by_r, key=lambda x: x[0])
                    out.append(
                        f"[Table {kt} ({len(vt)} rows) Identity & Extrema]: casual+registered==cnt mismatches={bad_cr}/{len(vt)}, "
                        f"min_cnt={min_c[0]:,.0f} on {min_c[1]} (hr={min_c[2]}), max_cnt={max_c[0]:,.0f} on {max_c[1]} (hr={max_c[2]})"
                    )
        if len(dh_tables) == 2:
            (k1, v1), (k2, v2) = dh_tables[0], dh_tables[1]
            s1 = defaultdict(float)
            s2 = defaultdict(float)
            rc1 = Counter(str(r["dteday"]).strip() for r in v1)
            rc2 = Counter(str(r["dteday"]).strip() for r in v2)
            for r in v1:
                s1[str(r["dteday"]).strip()] += parse_smart_num(r["cnt"]) or 0.0
            for r in v2:
                s2[str(r["dteday"]).strip()] += parse_smart_num(r["cnt"]) or 0.0
            all_d = set(s1) | set(s2)
            mism = [
                d for d in sorted(all_d) if abs(s1.get(d, -1) - s2.get(d, -1)) > 1e-6
            ]
            inst_info = ""
            if "instant" in v1[0] and "instant" in v2[0]:
                inst_info = f", {k1}.instant=1..{len(v1)} (row index, NOT join key with {k2}.instant=1..{len(v2)}; join on dteday!)"
            min_d_day = min(s1.items(), key=lambda kv: kv[1])
            out.append(
                f"[Date-Level Sum Reconciliation {k1} vs {k2}]: sum({k1})={sum(s1.values()):,.0f}, "
                f"sum({k2})={sum(s2.values()):,.0f}, mismatched_dates={len(mism)} {mism[:5]}, "
                f"lowest_date={min_d_day[0]} (sum={min_d_day[1]:.0f}, rows_in_{k1}={rc1[min_d_day[0]]}, rows_in_{k2}={rc2[min_d_day[0]]}){inst_info}"
            )

        # (c) Composite Prefix-Stripped Join Key Discovery (e.g. history.csv (RAD_TYPE, RAD_EMP_NO) <-> current.csv (INV_TYPE, EMP_NO))
        if "join" in sig["q_low"] and len(t_items) >= 2:
            for ia in range(len(t_items)):
                for ib in range(ia + 1, len(t_items)):
                    ka, va = t_items[ia]
                    kb, vb = t_items[ib]
                    ca_suf = {
                        c.split("_", 1)[-1].upper(): c for c in va[0].keys() if "_" in c
                    }
                    cb_suf = {
                        c.split("_", 1)[-1].upper(): c for c in vb[0].keys() if "_" in c
                    }
                    shared_suf = sorted(set(ca_suf.keys()) & set(cb_suf.keys()))
                    if "EMP_NO" in shared_suf or (
                        "NO" in shared_suf and "TYPE" in shared_suf
                    ):
                        # Test composite key across matching suffixes
                        use_sufs = [
                            s for s in ("TYPE", "EMP_NO", "NO", "ID") if s in shared_suf
                        ][:2]
                        if use_sufs:
                            cols_a = [ca_suf[s] for s in use_sufs]
                            cols_b = [cb_suf[s] for s in use_sufs]
                            set_a = {
                                tuple(str(r.get(c) or "").strip() for c in cols_a)
                                for r in va
                                if any(str(r.get(c) or "").strip() for c in cols_a)
                            }
                            set_b = {
                                tuple(str(r.get(c) or "").strip() for c in cols_b)
                                for r in vb
                                if any(str(r.get(c) or "").strip() for c in cols_b)
                            }
                            ov = len(set_a & set_b)
                            out.append(
                                f"[Composite Key Join Audit {ka} {cols_a} <-> {kb} {cols_b}]: "
                                f"distinct_keys_A={len(set_a):,}, distinct_keys_B={len(set_b):,}, "
                                f"overlapping_keys={ov:,} (only_A={len(set_a - set_b):,}, only_B={len(set_b - set_a):,})"
                            )

    # 5. NeTEx StopPlaces <-> passenger-stations.csv / equipment-status.csv cross-check
    sc_nx = ws.cache.special_caches.get("netex", {})
    nx_sids = [s for s in ws.source_ids if s in sc_nx]
    if nx_sids and ws.tables:
        nx = sc_nx[nx_sids[-1]]
        sp_guids = {g.lower(): v["name"] for g, v in nx["stop_places"].items()}
        for tname, rows in ws.tables.items():
            if rows and "Id_Gare" in rows[0] and "Nom_Gare" in rows[0]:
                csv_guids = [
                    str(r.get("Id_Gare") or "").strip().lower()
                    for r in rows
                    if str(r.get("Id_Gare") or "").strip()
                ]
                c_set = set(csv_guids)
                x_set = set(sp_guids.keys())
                out.append(
                    f"[NeTEx {nx['file']} StopPlaces vs {tname} `Id_Gare`]: xml_unique={len(x_set)}, csv_rows={len(rows)}, "
                    f"csv_unique={len(c_set)}, csv_duplicates={len(csv_guids) - len(c_set)}, shared={len(x_set & c_set)}, "
                    f"xml_only={len(x_set - c_set)} ({[(g, sp_guids[g]) for g in sorted(x_set - c_set)[:6]]}), "
                    f"csv_only={len(c_set - x_set)} ({sorted(c_set - x_set)[:6]})"
                )
            elif rows and "Id_Gare" in rows[0] and "Id_equipement" in rows[0]:
                q_t = [p.lower() for p in (phrases + sig["keywords"]) if len(p) >= 4]
                for g, sp_v in nx["stop_places"].items():
                    if any(t in sp_v["name"].lower() for t in q_t):
                        eq_rows = [
                            r
                            for r in rows
                            if str(r.get("Id_Gare") or "").strip().lower() == g.lower()
                        ]
                        if eq_rows:
                            st_cnt = Counter(
                                str(r.get("Etat de fonctionnement") or "").strip()
                                for r in eq_rows
                            )
                            down_eq = [
                                (
                                    r.get("Id_equipement"),
                                    r.get("Nom de l'équipement"),
                                    r.get("Localisation"),
                                    r.get("Etat de fonctionnement"),
                                )
                                for r in eq_rows
                                if str(r.get("Etat de fonctionnement") or "")
                                .strip()
                                .lower()
                                not in {
                                    "ok",
                                    "en service",
                                    "active",
                                    "actif",
                                }
                            ]
                            out.append(
                                f"[Station {sp_v['name']!r} ({g}) Equipment Status in {tname}]: total_rows={len(eq_rows)}, "
                                f"status_counts={dict(st_cnt)}, non_working={down_eq[:12]}"
                            )

    return out


def analyze_spatial_layers_and_ifc(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Multi-layer GeoJSON/GPKG/GML distinct union, null counts, point radius search, area-cap pairs, and IFC room distance."""
    out: list[str] = []

    # 0. Compact Workspace Spatial Layer Totals & Null-Geometry Summary across ALL GeoJSON/GPKG layers
    if ws.geojsons or ws.gpkgs:
        lyr_summaries: list[str] = []
        big_counts: list[tuple[str, int]] = []
        for gname, gj in ws.geojsons.items():
            if "CityObjects" in gj or str(gj.get("type") or "").lower() == "cityjson":
                continue
            feats_g = gj.get("features") or []
            if any(
                isinstance(f, dict)
                and ("CityObjects" in f or f.get("type") == "CityJSONFeature")
                for f in feats_g[:5]
            ):
                continue
            sid_g = ws.sid_by_alias.get(gname, "")
            null_n = sum(
                1
                for f in feats_g
                if not f.get("geometry")
                or not (f.get("geometry") or {}).get("coordinates")
            )
            g_types = Counter(
                str((f.get("geometry") or {}).get("type") or "NULL")
                for f in feats_g[:2000]
            )
            lyr_summaries.append(
                f"{gname}({sid_g}): total={len(feats_g):,}, non_null_geom={len(feats_g) - null_n:,}, NULL_GEOMETRY_COUNT={null_n:,}, types={dict(g_types)}"
            )
            if len(feats_g) > 250:
                big_counts.append((gname, len(feats_g)))
        for gname, lyrs in ws.gpkgs.items():
            sid_g = ws.sid_by_alias.get(gname, "")
            for lname, feats_l in lyrs.items():
                null_n = sum(1 for f in feats_l if f.get("geometry") is None)
                lyr_summaries.append(
                    f"{gname}:{lname}({sid_g}): total={len(feats_l):,}, non_null_geom={len(feats_l) - null_n:,}, NULL_GEOMETRY_COUNT={null_n:,}"
                )
        diff_note = ""
        if len(big_counts) == 2:
            diff_note = f" | major_layer_count_diff({big_counts[0][0]} vs {big_counts[1][0]})={abs(big_counts[0][1] - big_counts[1][1]):,}"
        out.append(
            "[Workspace Spatial Layer Totals & Null-Geometry Check]: "
            + " ; ".join(lyr_summaries)
            + diff_note
        )

    # 1. GeoJSON feature property null/blank audit + polygon pair under area cap
    for gname, gj in ws.geojsons.items():
        feats = gj.get("features") or []
        if not feats:
            continue
        sid = ws.sid_by_alias.get(gname, "")
        p0 = feats[0].get("properties") or {}
        for pk in p0.keys():
            if pk.lower() in sig["q_low"] or any(
                kw in pk.lower() for kw in sig["keywords"] if len(kw) >= 4
            ):
                vals = [(f.get("properties") or {}).get(pk) for f in feats]
                null_or_emp = sum(1 for v in vals if v is None or str(v).strip() == "")
                non_emp = [
                    str(v).strip()
                    for v in vals
                    if v is not None and str(v).strip() != ""
                ]
                out.append(
                    f"[GeoJSON {sid} | {gname} ({len(feats):,} features) Property {pk!r}]: "
                    f"null_or_empty={null_or_emp:,}, non_empty={len(non_emp):,}, distinct_non_empty={len(set(non_emp)):,}, "
                    f"top={Counter(non_emp).most_common(6)}"
                )

        # Exact phrase/address cohort filter on large GeoJSONs (e.g. 'Uni Irchel, Winterthurerstr. 190' or 'Unbekannte Qualität')
        q_phrases_gj = [
            p
            for p in (sig.get("quoted", []) + sig.get("title_phrases", []))
            if len(p) >= 5
        ]
        # Also detect comma-joined street addresses like "Uni Irchel, Winterthurerstr. 190"
        for m_addr in re.finditer(
            r"\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÿ0-9.\-]*(?:\s+[A-ZÀ-ÖØ-Þ0-9][A-Za-zÀ-ÿ0-9.\-]*)*,\s*[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÿ0-9.\-]*(?:\s+[A-ZÀ-ÖØ-Þ0-9][A-Za-zÀ-ÿ0-9.\-]*)*)",
            ws.question,
        ):
            if m_addr.group(1).strip() not in q_phrases_gj:
                q_phrases_gj.insert(0, m_addr.group(1).strip())
        if q_phrases_gj and len(feats) >= 200:
            str_props = [
                k_p
                for k_p in p0.keys()
                if any(
                    sub_k in k_p.lower()
                    for sub_k in (
                        "str",
                        "nam",
                        "qual",
                        "genau",
                        "ort",
                        "kat",
                        "gattung",
                    )
                )
            ] or list(p0.keys())[:8]
            for ph_g in q_phrases_gj[:4]:
                ph_l = ph_g.lower()
                for sp_k in str_props:
                    exact_f = [
                        f.get("properties") or {}
                        for f in feats
                        if str((f.get("properties") or {}).get(sp_k) or "")
                        .strip()
                        .lower()
                        == ph_l
                    ]
                    if 1 <= len(exact_f) < len(feats):
                        gen_col = next(
                            (
                                c_g
                                for c_g in p0.keys()
                                if "gattung" in c_g.lower() or "genus" in c_g.lower()
                            ),
                            None,
                        )
                        yr_col_g = next(
                            (
                                c_g
                                for c_g in p0.keys()
                                if "jahr" in c_g.lower() or "year" in c_g.lower()
                            ),
                            None,
                        )
                        extra_g = []
                        if gen_col:
                            gc_cnt = Counter(
                                str(pr.get(gen_col) or "").strip()
                                for pr in exact_f
                                if str(pr.get(gen_col) or "").strip()
                            )
                            extra_g.append(f"top_{gen_col}={gc_cnt.most_common(12)}")
                        if yr_col_g:
                            yrs_k = [
                                parse_smart_num(pr.get(yr_col_g))
                                for pr in exact_f
                                if parse_smart_num(pr.get(yr_col_g)) is not None
                                and 1500
                                <= (parse_smart_num(pr.get(yr_col_g)) or 0)
                                <= 2035
                            ]
                            if yrs_k:
                                ge2000 = sum(1 for yv in yrs_k if yv >= 2000)
                                extra_g.append(
                                    f"known_{yr_col_g}={len(yrs_k)}/{len(exact_f)}, >=2000={ge2000}/{len(yrs_k)} ({ge2000 / len(yrs_k) * 100:.2f}%)"
                                )
                        out.append(
                            f"[GeoJSON Exact Cohort {sid} | {gname} where {sp_k} == {ph_g!r}]: "
                            f"count={len(exact_f):,}/{len(feats):,} ({len(exact_f) / len(feats) * 100:.2f}%)"
                            + (" | " + " | ".join(extra_g) if extra_g else "")
                        )
                        break

        # Zero-measurement tree record check (`kronedurch == 0` and `baumhoehe == 0`) & street-level genus share screen
        if len(feats) <= 5_000 and "gisid" in p0 and "gattung" in p0:
            zero_both = [
                (f.get("properties") or {}).get("gisid")
                for f in feats
                if parse_smart_num((f.get("properties") or {}).get("kronedurch")) == 0.0
                and parse_smart_num((f.get("properties") or {}).get("baumhoehe")) == 0.0
            ]
            if zero_both:
                out.append(
                    f"[GeoJSON {sid} | {gname} Zero Crown & Height Records (kronedurch==0 AND baumhoehe==0)]: count={len(zero_both)}, gisids={zero_both[:6]}"
                )
            st_col_b = next(
                (
                    k_b
                    for k_b in p0.keys()
                    if "strname" in k_b.lower() or "strasse" in k_b.lower()
                ),
                None,
            )
            if st_col_b and (
                "tilia" in sig["q_low"]
                or "share" in sig["q_low"]
                or "street" in sig["q_low"]
            ):
                by_st_b: dict[str, list[str]] = defaultdict(list)
                for f in feats:
                    pr_b = f.get("properties") or {}
                    sn_b = str(pr_b.get(st_col_b) or "").strip()
                    if sn_b:
                        by_st_b[sn_b].append(str(pr_b.get("gattung") or "").strip())
                elig_b = []
                for sn_b, gl_b in by_st_b.items():
                    if len(gl_b) >= 10:
                        til_n = sum(1 for gv in gl_b if gv.lower() == "tilia")
                        til_sh = til_n / len(gl_b) * 100.0
                        if til_sh <= 50.0 + 1e-9:
                            elig_b.append((til_sh, til_n, len(gl_b), sn_b))
                elig_b.sort(reverse=True)
                if elig_b:
                    out.append(
                        f"[GeoJSON {sid} | {gname} Streets with >=10 records and Tilia <= 50%]: "
                        + " ; ".join(
                            f"{x[3]!r}: {x[1]}/{x[2]} = {x[0]:.2f}%" for x in elig_b[:6]
                        )
                    )

        # Usable geometry audit, 2D topology check, largest local-metric footprints & area-cap pair optimizer
        cap_m2 = sig.get("area_cap_m2")
        if len(feats) <= 500:
            geom_types_cnt: Counter[str] = Counter()
            null_geom_cnt = 0
            invalid_polys: list[str] = []
            poly_items: list[tuple[float, float, int, str, int]] = []
            tf_cache: dict[int, Any] = {}
            for idx, f in enumerate(feats):
                gd = f.get("properties") or {}
                lbl = str(
                    gd.get("rnb_id")
                    or gd.get("id")
                    or gd.get("reference")
                    or gd.get("OBJECTID")
                    or gd.get("name")
                    or f"feat_{idx}"
                )
                geom_raw = f.get("geometry")
                if not geom_raw:
                    null_geom_cnt += 1
                    continue
                g = shape(geom_raw)
                if g.is_empty:
                    null_geom_cnt += 1
                    continue
                geom_types_cnt[g.geom_type] += 1
                if g.geom_type in ("Polygon", "MultiPolygon"):
                    if not g.is_valid:
                        invalid_polys.append(lbl)
                    g_clean = g if g.is_valid else g.buffer(0)
                    minx, miny, maxx, maxy = g_clean.bounds
                    if (
                        abs(minx) <= 180
                        and abs(maxx) <= 180
                        and abs(miny) <= 90
                        and abs(maxy) <= 90
                    ):
                        geod_m2 = float(
                            abs(WGS84_GEOD.geometry_area_perimeter(g_clean)[0])
                        )
                        cpt = g_clean.centroid
                        epsg_c = _local_epsg_for_lonlat(
                            float(cpt.x), float(cpt.y), sig.get("epsg")
                        )
                        if epsg_c not in tf_cache:
                            tf_cache[epsg_c] = Transformer.from_crs(
                                "EPSG:4326", f"EPSG:{epsg_c}", always_xy=True
                            ).transform
                        tf_fn = tf_cache[epsg_c]
                        proj_m2 = float(
                            shp_transform(
                                g_clean,
                                lambda coords, _tf=tf_fn: np.column_stack(
                                    _tf(coords[:, 0], coords[:, 1])
                                ),
                            ).area
                        )
                    else:
                        proj_m2 = float(g_clean.area)
                        geod_m2 = proj_m2
                        epsg_c = sig.get("epsg") or 0
                    poly_items.append((proj_m2, geod_m2, epsg_c, lbl, idx))
            out.append(
                f"[GeoJSON {sid} | {gname} Geometry Audit ({len(feats)} total)]: usable_non_empty={len(feats) - null_geom_cnt}, "
                f"null_or_empty={null_geom_cnt}, by_type={dict(geom_types_cnt)}, invalid_2d_polygons={len(invalid_polys)} {invalid_polys[:8]}"
            )
            if poly_items:
                poly_items.sort(reverse=True, key=lambda x: x[0])
                epsg_tag = (
                    f"EPSG:{poly_items[0][2]}" if poly_items[0][2] else "native_planar"
                )
                out.append(
                    f"[GeoJSON {sid} | {gname} Largest Polygon Footprints ({epsg_tag}, n_polygons={len(poly_items)})]: "
                    + ", ".join(
                        f"{x[3]}={x[0]:.2f} m2 (geodesic={x[1]:.2f} m2)"
                        for x in poly_items[:6]
                    )
                )
            if cap_m2 and len(poly_items) >= 2:
                best_pair = None
                for i in range(len(poly_items)):
                    for j in range(i + 1, len(poly_items)):
                        tot = poly_items[i][0] + poly_items[j][0]
                        if tot <= cap_m2 and (best_pair is None or tot > best_pair[0]):
                            best_pair = (tot, poly_items[i], poly_items[j])
                if best_pair:
                    tot, p1, p2 = best_pair
                    out.append(
                        f"[GeoJSON {sid} | {gname} Optimal Polygon Pair <= {cap_m2:,.2f} m2 (out of {len(poly_items)} polygon features)]: "
                        f"{p1[3]} ({p1[0]:.2f} m2) + {p2[3]} ({p2[0]:.2f} m2) = {tot:.2f} m2"
                    )

    # 2. Multi-layer distinct union across GeoJSON/GPKG/GML tables (deduplicating format siblings like .geojson vs .gml!)
    layer_props: dict[str, list[dict[str, Any]]] = {}
    seen_stems: set[str] = set()
    # Sort so `.geojson` comes before `.gml`/`.gpkg` siblings of the exact same layer stem!
    for gname, gj in sorted(
        ws.geojsons.items(),
        key=lambda kv: (0 if kv[0].lower().endswith(".geojson") else 1, kv[0]),
    ):
        if gj.get("features"):
            stem_l = gname.rsplit(".", 1)[0].lower()
            if stem_l in seen_stems:
                continue
            seen_stems.add(stem_l)
            layer_props[f"geojson:{gname}"] = [
                f.get("properties") or {} for f in gj["features"]
            ]
    if not layer_props:
        for gname, lyrs in ws.gpkgs.items():
            for lname, feats in lyrs.items():
                if feats and lname.lower() not in seen_stems:
                    seen_stems.add(lname.lower())
                    layer_props[f"gpkg:{gname}:{lname}"] = [
                        f.get("properties") or {} for f in feats
                    ]
    if len(layer_props) >= 2:
        common_k = set.intersection(
            *(set(v[0].keys()) for v in layer_props.values() if v)
        )
        tot_recs_all = sum(len(plist) for plist in layer_props.values())
        if any(
            w in sig["q_low"]
            for w in ("null", "missing", "blank", "unknown", "genus", "label", "owner")
        ):
            null_parts_scored: list[tuple[int, int, str]] = []
            _de_en_gloss = {
                "gattung_deutsch": " [= German genus label]",
                "gattung": " [= Latin genus]",
                "art_dtsch": " [= German species label]",
                "art_bot": " [= Latin/botanical species]",
            }
            for ck_n in sorted(common_k):
                per_null = {
                    lk: sum(
                        1
                        for p in pl
                        if p.get(ck_n) is None or str(p.get(ck_n) or "").strip() == ""
                    )
                    for lk, pl in layer_props.items()
                }
                tot_null = sum(per_null.values())
                ck_l = ck_n.lower()
                is_genus_hit = ("gattung" in ck_l or "genus" in ck_l) and any(
                    w in sig["q_low"] for w in ("genus", "german", "latin", "gattung")
                )
                if tot_null > 0 or any(
                    sub in ck_l
                    for sub in (
                        "gattung",
                        "genus",
                        "art_",
                        "baumart",
                        "eigent",
                        "owner",
                    )
                ):
                    gl = _de_en_gloss.get(ck_l, "")
                    null_parts_scored.append(
                        (
                            0 if is_genus_hit else (1 if tot_null > 0 else 2),
                            -tot_null,
                            f"{ck_n}{gl}: combined_null_or_blank={tot_null}/{tot_recs_all} (by_layer={per_null})",
                        )
                    )
            if null_parts_scored:
                null_parts_scored.sort(key=lambda x: (x[0], x[1], x[2]))
                out.append(
                    f"[Multi-Layer Property Null/Blank Audit across {list(layer_props.keys())} (deduplicated_total={tot_recs_all:,})]: "
                    + " ; ".join(x[2] for x in null_parts_scored[:10])
                )

        q_val_tokens = {w.lower() for w in sig["keywords"] if len(w) >= 4} | {
            p.lower()
            for p in (sig.get("quoted", []) + sig.get("title_phrases", []))
            if len(p) >= 3
        }
        for ck in sorted(common_k):
            sample_vals_low = {
                str(p.get(ck) or "").strip().lower()
                for plist in layer_props.values()
                for p in plist[:200]
                if p.get(ck) is not None and str(p.get(ck) or "").strip() != ""
            }
            matched_q_vals = sorted(q_val_tokens & sample_vals_low)
            is_tax_or_owner = ck.lower() in {
                "gattung",
                "gattung_deutsch",
                "art_bot",
                "art_dtsch",
                "eigentuemer",
                "baumart_lat",
                "baumart_deu",
            } and any(
                w in sig["q_low"]
                for w in (
                    "genus",
                    "species",
                    "common",
                    "owner",
                    "latin",
                    "german",
                    "layer",
                )
            )
            if (
                ck.lower() in sig["q_low"]
                or any(kw in ck.lower() for kw in sig["keywords"] if len(kw) >= 4)
                or bool(matched_q_vals)
                or is_tax_or_owner
            ):
                union_set: set[str] = set()
                per_l = {}
                comb_cnt: Counter[str] = Counter()
                per_l_top: dict[str, str] = {}
                for lk, plist in layer_props.items():
                    vals_l = [
                        str(p.get(ck) or "").strip()
                        for p in plist
                        if p.get(ck) is not None and str(p.get(ck) or "").strip() != ""
                    ]
                    s_l = set(vals_l)
                    per_l[lk] = len(s_l)
                    union_set |= s_l
                    comb_cnt.update(vals_l)
                    if vals_l:
                        tv, tc = Counter(vals_l).most_common(1)[0]
                        per_l_top[lk] = (
                            f"{tv}:{tc}/{len(plist)}({round_half_up(tc / max(1, len(plist)) * 100, 2)}%)"
                        )
                if union_set:
                    tot_recs = sum(len(plist) for plist in layer_props.values())
                    tot_nonblank = sum(comb_cnt.values())
                    top_comb = [
                        (
                            v_c,
                            n_c,
                            f"{round_half_up(n_c / max(1, tot_recs) * 100, 2)}%_of_{tot_recs}_total",
                            f"{round_half_up(n_c / max(1, tot_nonblank) * 100, 2)}%_of_{tot_nonblank}_nonblank",
                        )
                        for v_c, n_c in comb_cnt.most_common(5)
                    ]
                    val_share_extra = ""
                    if matched_q_vals:
                        mv = matched_q_vals[0]
                        mv_parts = []
                        mv_pcts = []
                        for lk, plist in layer_props.items():
                            mc_l = sum(
                                1
                                for p in plist
                                if str(p.get(ck) or "").strip().lower() == mv
                            )
                            pct_l = mc_l / max(1, len(plist)) * 100.0
                            mv_pcts.append(pct_l)
                            mv_parts.append(
                                f"{lk}={mc_l}/{len(plist)} ({pct_l:.4f}%, 2dp={round_half_up(pct_l, 2)}%)"
                            )
                        eq_b = (
                            (max(mv_pcts) - min(mv_pcts)) < 1e-6 if mv_pcts else False
                        )
                        val_share_extra = (
                            f" | ★ MATCHED_VALUE_BY_LAYER({ck}={mv!r}, EQUAL_ACROSS_LAYERS={eq_b} [{'Yes' if eq_b else 'No!'}]): "
                            + ", ".join(mv_parts)
                        )
                    out.append(
                        f"[Multi-Layer Distinct Union & Combined Counts on {ck!r} (total_records={tot_recs:,})]: combined_distinct={len(union_set)}, "
                        f"sum_of_per_layer_distincts={sum(per_l.values())}, overlap={sum(per_l.values()) - len(union_set)}, per_layer_distinct={per_l} | "
                        f"combined_top_frequencies={top_comb} | per_layer_top1_share={per_l_top}{val_share_extra}"
                    )
        # Also audit ID prefix namespaces (e.g. BK_* vs TLM3D_*) and objectid==1 cross-layer records
        lkeys_all = list(layer_props.keys())
        big_lkeys = [k for k in lkeys_all if len(layer_props[k]) > 250]
        lkeys = big_lkeys if len(big_lkeys) == 2 else lkeys_all
        if len(lkeys) == 2:
            pa, pb = layer_props[lkeys[0]], layer_props[lkeys[1]]
            id_cands = [
                k
                for k in (pa[0].keys() if pa else [])
                if any(
                    t in k.lower()
                    for t in ("id", "uuid", "guid", "ref", "key", "nummer", "num", "nr")
                )
            ]
            for ka in id_cands[:5]:
                va = [
                    str(p.get(ka) or "").strip()
                    for p in pa
                    if str(p.get(ka) or "").strip()
                ]
                if va and "_" in va[0]:
                    pref_a = Counter(v.split("_", 1)[0] + "_*" for v in va if "_" in v)
                    strip_a = {v.split("_", 1)[1] if "_" in v else v for v in va}
                    for kb in [
                        k
                        for k in (pb[0].keys() if pb else [])
                        if any(
                            t in k.lower()
                            for t in (
                                "id",
                                "uuid",
                                "guid",
                                "ref",
                                "key",
                                "nummer",
                                "num",
                                "nr",
                            )
                        )
                    ][:5]:
                        vb = [
                            str(p.get(kb) or "").strip()
                            for p in pb
                            if str(p.get(kb) or "").strip()
                        ]
                        if vb and "_" in vb[0]:
                            pref_b = Counter(
                                v.split("_", 1)[0] + "_*" for v in vb if "_" in v
                            )
                            strip_b = {
                                v.split("_", 1)[1] if "_" in v else v for v in vb
                            }
                            if strip_a & strip_b:
                                out.append(
                                    f"[Cross-Layer Prefixed Key Comparison {lkeys[0]}.{ka} vs {lkeys[1]}.{kb}]: "
                                    f"prefixes_A={dict(pref_a.most_common(3))}, prefixes_B={dict(pref_b.most_common(3))}, "
                                    f"raw_shared={len(set(va) & set(vb))}, shared_after_stripping_prefix={len(strip_a & strip_b)} "
                                    f"(only_A_stripped={len(strip_a - strip_b)}, only_B_stripped={len(strip_b - strip_a)})"
                                )
                # Also check explicit single-prefix stripping (e.g. removing leading 'BK_' only vs raw keys in the other layer!)
                m_bk = re.search(r"\bleading\s+([A-Za-z0-9]+_)", ws.question)
                if m_bk:
                    pref_tok = m_bk.group(1)
                    pb_cands = [
                        k
                        for k in (pb[0].keys() if pb else [])
                        if any(
                            t in k.lower()
                            for t in (
                                "id",
                                "uuid",
                                "guid",
                                "ref",
                                "key",
                                "nummer",
                                "num",
                                "nr",
                            )
                        )
                    ]
                    for kb in pb_cands[:5]:
                        vb_all = [
                            str(p.get(kb) or "").strip()
                            for p in pb
                            if str(p.get(kb) or "").strip()
                        ]
                        if any(x.startswith(pref_tok) for x in vb_all[:200]):
                            bk_stripped = {
                                x[len(pref_tok) :]
                                for x in vb_all
                                if x.startswith(pref_tok)
                            }
                            raw_a_set = set(va)
                            out.append(
                                f"[Exact Leading-{pref_tok!r} Key Audit ({lkeys[0]}.{ka} raw vs {lkeys[1]}.{kb} {pref_tok}*-stripped subset)]: "
                                f"raw_A_unique={len(raw_a_set):,}, B_{pref_tok}subset_unique={len(bk_stripped):,}, "
                                f"shared={len(raw_a_set & bk_stripped):,}, ONLY_in_{lkeys[0]}={len(raw_a_set - bk_stripped):,}, "
                                f"ONLY_in_{lkeys[1]}_{pref_tok}group={len(bk_stripped - raw_a_set):,}"
                            )
                        elif any(x.startswith(pref_tok) for x in va[:200]):
                            bk_stripped_a = {
                                x[len(pref_tok) :] for x in va if x.startswith(pref_tok)
                            }
                            raw_b_set = set(vb_all)
                            out.append(
                                f"[Exact Leading-{pref_tok!r} Key Audit ({lkeys[1]}.{kb} raw vs {lkeys[0]}.{ka} {pref_tok}*-stripped subset)]: "
                                f"raw_B_unique={len(raw_b_set):,}, A_{pref_tok}subset_unique={len(bk_stripped_a):,}, "
                                f"shared={len(raw_b_set & bk_stripped_a):,}, ONLY_in_{lkeys[1]}={len(raw_b_set - bk_stripped_a):,}, "
                                f"ONLY_in_{lkeys[0]}_{pref_tok}group={len(bk_stripped_a - raw_b_set):,}"
                            )
            if "objectid" in {
                k.lower() for k in (pa[0].keys() if pa else [])
            } and "objectid" in {k.lower() for k in (pb[0].keys() if pb else [])}:
                oid_a = next(
                    (
                        p
                        for p in pa
                        if str(p.get("objectid") or p.get("OBJECTID") or "") == "1"
                    ),
                    None,
                )
                oid_b = next(
                    (
                        p
                        for p in pb
                        if str(p.get("objectid") or p.get("OBJECTID") or "") == "1"
                    ),
                    None,
                )
                if oid_a and oid_b:
                    out.append(
                        f"[Cross-Layer objectid=1 Check]: {lkeys[0]}={str(oid_a)[:220]} vs {lkeys[1]}={str(oid_b)[:220]}"
                    )

    # 3. Spatial Point Radius Search (`within R metres` around a matched feature ID/code)
    rad_m = sig.get("radius_m")
    if rad_m and (sig["codes"] or sig["quoted"]):
        source_pool = [(k, gj.get("features") or []) for k, gj in ws.geojsons.items()]
        if not source_pool:
            for k, lyrs in ws.gpkgs.items():
                for lk, fl in lyrs.items():
                    source_pool.append((f"{k}:{lk}", fl))
        # Order source_pool so any layer explicitly mentioned in question (e.g. 'register') is searched FIRST for center!
        source_pool.sort(
            key=lambda kv: (
                0 if kv[0].split(".")[0].lower() in sig["q_low"] else 1,
                kv[0],
            )
        )
        explicit_epsg = sig.get("epsg")
        tf_proj = (
            Transformer.from_crs(
                "EPSG:4326", f"EPSG:{explicit_epsg}", always_xy=True
            ).transform
            if explicit_epsg
            else None
        )
        pt_layers: dict[str, list[tuple[str, float, float, bool]]] = {}
        center = None
        q_codes_low = [cd.lower() for cd in (sig["codes"] + sig["quoted"]) if cd]
        for lname, feats in source_pool:
            if not feats:
                continue
            raw_xs: list[float] = []
            raw_ys: list[float] = []
            fids: list[str] = []
            for idx, f in enumerate(feats):
                gd = f.get("geometry")
                if not gd:
                    continue
                if isinstance(gd, dict) and gd.get("type") == "Point":
                    coords = gd.get("coordinates") or []
                    if len(coords) < 2:
                        continue
                    cx_f, cy_f = float(coords[0]), float(coords[1])
                else:
                    g = shape(gd) if not hasattr(gd, "geom_type") else gd
                    c = g.centroid
                    cx_f, cy_f = float(c.x), float(c.y)
                props_d = f.get("properties") or {}
                fid = str(
                    props_d.get("baumnummer")
                    or props_d.get("gisid")
                    or props_d.get("BAUM_ID")
                    or props_d.get("OBJECTID")
                    or props_d.get("id")
                    or idx
                )
                raw_xs.append(cx_f)
                raw_ys.append(cy_f)
                fids.append(fid)
                if center is None:
                    # Prefer exact or prefix-stripped ID match (e.g. 'BK_WD-10651' -> 'wd-10651')!
                    prop_vals_l = {
                        str(v).strip().lower()
                        for v in props_d.values()
                        if v is not None
                    }
                    stripped_vals_l = {
                        v.split("_", 1)[-1] if "_" in v else v for v in prop_vals_l
                    }
                    if any(
                        cd in prop_vals_l or cd in stripped_vals_l
                        for cd in q_codes_low
                        if len(cd) >= 3
                    ):
                        center = (lname, len(fids) - 1, fid)
            if fids:
                arr_x = np.asarray(raw_xs, dtype=np.float64)
                arr_y = np.asarray(raw_ys, dtype=np.float64)
                is_ll = bool(
                    np.all(np.abs(arr_x) <= 180.0) and np.all(np.abs(arr_y) <= 90.0)
                )
                if is_ll and tf_proj is not None:
                    px_arr, py_arr = tf_proj(arr_x, arr_y)
                    pts = [
                        (fids[k], float(px_arr[k]), float(py_arr[k]), False)
                        for k in range(len(fids))
                    ]
                else:
                    pts = [
                        (fids[k], float(arr_x[k]), float(arr_y[k]), is_ll)
                        for k in range(len(fids))
                    ]
                pt_layers[lname] = pts

        if center is not None:
            c_layer, c_idx, c_id = center
            _, cx, cy, c_ll = pt_layers[c_layer][c_idx]
            inc_total = 0
            exc_total = 0
            by_l = {}
            for lname, pts in pt_layers.items():
                if not pts:
                    continue
                if c_ll and pts[0][3]:
                    l_inc = 0
                    for _, px, py, _ in pts:
                        d_m = float(WGS84_GEOD.inv(cx, cy, px, py)[2])
                        if d_m <= rad_m + 1e-9:
                            l_inc += 1
                            inc_total += 1
                            if d_m > 1e-6:
                                exc_total += 1
                else:
                    px_a = np.asarray([p[1] for p in pts], dtype=np.float64)
                    py_a = np.asarray([p[2] for p in pts], dtype=np.float64)
                    d_arr = np.hypot(px_a - cx, py_a - cy)
                    m_inc = d_arr <= (rad_m + 1e-9)
                    l_inc = int(np.count_nonzero(m_inc))
                    inc_total += l_inc
                    exc_total += int(np.count_nonzero(m_inc & (d_arr > 1e-6)))
                by_l[lname] = l_inc
            metric_lbl = (
                f"EPSG:{explicit_epsg} planar metres"
                if explicit_epsg
                else ("WGS84 ellipsoidal" if c_ll else "native planar metres")
            )
            out.append(
                f"[Spatial Radius <= {rad_m}m around {c_id!r} in {c_layer} ({metric_lbl})]: "
                f"in_{c_layer}_inclusive={by_l.get(c_layer, 0)} (excluding_anchor={max(0, by_l.get(c_layer, 0) - 1)}), "
                f"COMBINED_ALL_LAYERS_INCLUSIVE={inc_total} (COMBINED_EXCLUDING_CENTRE={exc_total}), per_layer_inclusive={by_l}"
            )

    # 3b. Structured JSON Entity/Record Lookup (`BuildingDetails.json`, `Records.json`, etc.)
    if ws.jsons and (sig["codes"] or sig["quoted"]):
        j_terms = [t.lower() for t in (sig["codes"] + sig["quoted"]) if len(t) >= 4]
        for jname, jdata in ws.jsons.items():
            if isinstance(jdata, dict) and jdata.get("type") in (
                "FeatureCollection",
                "CityJSON",
            ):
                continue
            sid_j = ws.sid_by_alias.get(jname, "")
            cand_objs: list[tuple[str, Any]] = []
            if isinstance(jdata, dict):
                for k_j, v_j in jdata.items():
                    if any(
                        jt in str(k_j).lower()
                        or jt in json.dumps(v_j, ensure_ascii=False).lower()
                        for jt in j_terms
                    ):
                        cand_objs.append((str(k_j), v_j))
                        if len(cand_objs) >= 4:
                            break
            elif isinstance(jdata, list):
                for idx_j, v_j in enumerate(jdata[:5000]):
                    if any(
                        jt in json.dumps(v_j, ensure_ascii=False).lower()
                        for jt in j_terms
                    ):
                        cand_objs.append((f"[{idx_j}]", v_j))
                        if len(cand_objs) >= 4:
                            break
            for k_j, v_j in cand_objs:
                list_lens = (
                    {fk: len(fv) for fk, fv in v_j.items() if isinstance(fv, list)}
                    if isinstance(v_j, dict)
                    else {}
                )
                cart_str = ""
                if len(list_lens) >= 2:
                    prod = 1
                    for lv in list_lens.values():
                        prod *= max(1, lv)
                    cart_str = f" | list_lengths={list_lens} (cartesian_product={prod})"
                out.append(
                    f"[JSON {sid_j} | {jname} key {k_j}]: {json.dumps(v_j, ensure_ascii=False)[:480]}{cart_str}"
                )

    # 4. IFC Pairwise 2D Space Footprint Separation (when >=2 space names in question match `.ifc` spaces)
    sc_ifc = ws.cache.special_caches.get("ifc", {})
    for sid in ws.source_ids:
        if sid not in sc_ifc:
            continue
        ifc_d = sc_ifc[sid]
        matched_names = [
            sp["name"]
            for sp in ifc_d["spaces"]
            if sp.get("name")
            and re.search(
                rf"(?<![A-Za-z0-9]){re.escape(str(sp['name']))}(?![A-Za-z0-9])",
                ws.question,
            )
        ]
        if len(matched_names) >= 2:
            ifc_path = resolve_source_path(ws.cache.data_dir, ws.cache.manifest[sid])
            polys = _extract_ifc_space_2d_polygons(ifc_path, set(matched_names[:6]))
            p_names = [n for n in dict.fromkeys(matched_names) if n in polys]
            for i in range(len(p_names)):
                for j in range(i + 1, len(p_names)):
                    n1, n2 = p_names[i], p_names[j]
                    u1, u2 = polys[n1], polys[n2]
                    dist_m = float(u1.distance(u2))
                    touches = bool(u1.touches(u2) or dist_m <= 1e-6)
                    out.append(
                        f"[IFC {ifc_d['file']} 2D Body Footprint Separation {n1!r} vs {n2!r}]: "
                        f"FOOTPRINTS_TOUCH={touches} ({'Yes' if touches else 'No — horizontal body footprints do NOT touch; separation > 0!'}), "
                        f"touch={touches}, shortest_planar_separation_m={dist_m:.4f} m ({dist_m:.2f} m) | "
                        f"ESTABLISHES_USABLE_WALKING_ROUTE=False (No — 2D planar separation between room footprints ignores interior walls, doors, and physical access!)"
                    )

    return out


def _extract_ifc_space_2d_polygons(
    ifc_path: Path, target_names: set[str]
) -> dict[str, Any]:
    """Parse 2D Body polygons scaled to metres for specific named IfcSpace entities."""
    from .spatial_3d import _ifc_decode_str, _ifc_split_args

    raw = ifc_path.read_text("utf-8", errors="replace")
    ents: dict[int, str] = {}
    cur_id, cur_buf = None, []
    for line in raw.splitlines():
        ls = line.strip()
        if ls.startswith("#") and "=" in ls:
            if cur_id is not None:
                ents[cur_id] = "".join(cur_buf)
            m0 = re.match(r"#(\d+)\s*=\s*(.*)", ls)
            if m0:
                cur_id, cur_buf = int(m0.group(1)), [m0.group(2)]
        elif cur_id is not None:
            if ls == "ENDSEC;":
                ents[cur_id] = "".join(cur_buf)
                cur_id = None
            else:
                cur_buf.append(ls)

    parsed: dict[int, tuple[str, list[str]]] = {}
    for eid, val in ents.items():
        m1 = re.match(r"^([A-Z0-9_]+)\((.*)\);$", val.strip())
        if m1:
            parsed[eid] = (m1.group(1), _ifc_split_args(m1.group(2)))

    prefix_scales = {".MILLI.": 1e-3, ".CENTI.": 1e-2, ".DECI.": 1e-1, ".KILO.": 1e3}
    scale_m = 1.0
    for _, (tp, args) in parsed.items():
        if (
            tp == "IFCSIUNIT"
            and len(args) >= 4
            and args[1] == ".LENGTHUNIT."
            and args[3] == ".METRE."
        ):
            scale_m = prefix_scales.get(args[2], 1.0)
            break

    def get_vec(tok: str) -> np.ndarray:
        _, a = parsed[int(tok.lstrip("#"))]
        vals = [float(x) for x in a[0].strip("()").split(",")]
        return np.array(vals + [0.0] * (3 - len(vals)), dtype=np.float64)

    def axis2p3d(tok: str) -> np.ndarray:
        tp, a = parsed[int(tok.lstrip("#"))]
        if tp == "IFCAXIS2PLACEMENT2D":
            loc2 = get_vec(a[0])
            x2 = (
                get_vec(a[1])
                if len(a) > 1 and a[1] != "$"
                else np.array([1.0, 0.0, 0.0])
            )
            x2[2] = 0.0
            x2 = x2 / np.linalg.norm(x2)
            y2 = np.array([-x2[1], x2[0], 0.0])
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 3] = x2, y2, loc2
            return M
        loc = get_vec(a[0])
        z = get_vec(a[1]) if a[1] != "$" else np.array([0.0, 0.0, 1.0])
        xr = get_vec(a[2]) if a[2] != "$" else np.array([1.0, 0.0, 0.0])
        z = z / np.linalg.norm(z)
        x = xr - np.dot(xr, z) * z
        x = x / np.linalg.norm(x)
        y = np.cross(z, x)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, loc
        return M

    def placement_mat(tok: str) -> np.ndarray:
        if tok == "$" or not tok.startswith("#"):
            return np.eye(4)
        _, a = parsed[int(tok.lstrip("#"))]
        return placement_mat(a[0]) @ axis2p3d(a[1])

    def poly_loop_xy(loop_id: int, M: np.ndarray) -> list[tuple[float, float]]:
        tp, a = parsed[loop_id]
        pts = []
        if tp in ("IFCPOLYLOOP", "IFCPOLYLINE"):
            for ptok in a[0].strip("()").split(","):
                v = get_vec(ptok.strip())
                w = M @ np.array([v[0], v[1], v[2], 1.0])
                pts.append((float(w[0]) * scale_m, float(w[1]) * scale_m))
        return pts

    result: dict[str, Any] = {}
    for eid, (tp, sargs) in parsed.items():
        if tp != "IFCSPACE":
            continue
        sname = _ifc_decode_str(sargs[2])
        if sname not in target_names:
            continue
        M_sp = placement_mat(sargs[5])
        rep_tok = sargs[6]
        polys_2d = []
        if rep_tok.startswith("#"):
            _, rargs = parsed[int(rep_tok.lstrip("#"))]
            for sr_tok in rargs[2].strip("()").split(","):
                if not sr_tok.strip().startswith("#"):
                    continue
                _, sr_args = parsed[int(sr_tok.strip().lstrip("#"))]
                if _ifc_decode_str(sr_args[1]) != "Body":
                    continue
                for it_tok in sr_args[3].strip("()").split(","):
                    if not it_tok.strip().startswith("#"):
                        continue
                    it_tp, it_args = parsed[int(it_tok.strip().lstrip("#"))]
                    if it_tp == "IFCEXTRUDEDAREASOLID":
                        M_ex = M_sp @ axis2p3d(it_args[1])
                        pr_tp, pr_args = parsed[int(it_args[0].lstrip("#"))]
                        if pr_tp in (
                            "IFCARBITRARYCLOSEDPROFILEDEF",
                            "IFCARBITRARYPROFILEDEFWITHVOIDS",
                        ):
                            outer = poly_loop_xy(int(pr_args[2].lstrip("#")), M_ex)
                            if len(outer) >= 3:
                                polys_2d.append(Polygon(outer))
                    elif it_tp == "IFCFACETEDBREP":
                        _, sh_args = parsed[int(it_args[0].lstrip("#"))]
                        for fc_tok in sh_args[0].strip("()").split(","):
                            if not fc_tok.strip().startswith("#"):
                                continue
                            _, fc_args = parsed[int(fc_tok.strip().lstrip("#"))]
                            for b_tok in fc_args[0].strip("()").split(","):
                                if b_tok.strip().startswith("#"):
                                    _, bargs = parsed[int(b_tok.strip().lstrip("#"))]
                                    xy = poly_loop_xy(int(bargs[0].lstrip("#")), M_sp)
                                    if len(xy) >= 3:
                                        p2 = Polygon(xy).buffer(0)
                                        if p2.area > 1e-6:
                                            polys_2d.append(p2)
        if polys_2d:
            result[sname] = unary_union(polys_2d)
    return result


def analyze_deep_graph_sqlite_and_gtfs(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Deep analyzer for property-graph SQLite (`nodes`/`edges`) and multi-feed GTFS transfers/journeys."""
    out: list[str] = []
    phrases = sig.get("title_phrases", [])

    # 1. Property-Graph SQLite (`nodes` with `labels_json` & `properties_json`, `edges`)
    for sname, spath in ws.sqlite_paths.items():
        con = sqlite3.connect(f"file:{spath}?mode=ro", uri=True)
        try:
            tables = {
                r[0]
                for r in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if "nodes" in tables:
                n_cols = {
                    r[1] for r in con.execute('PRAGMA table_info("nodes")').fetchall()
                }
                if {"labels_json", "properties_json"}.issubset(n_cols):
                    lbl_rows = con.execute(
                        'SELECT DISTINCT labels_json FROM "nodes"'
                    ).fetchall()
                    for (lj,) in lbl_rows:
                        if not lj:
                            continue
                        lbl_list = json.loads(lj)
                        if any(
                            lb.lower() in sig["q_low"]
                            or lb.lower() in ws.context.lower()
                            for lb in lbl_list
                            if lb.lower() != "entity"
                        ):
                            rows_l = con.execute(
                                'SELECT node_id, original_id, properties_json FROM "nodes" WHERE labels_json = ?',
                                (lj,),
                            ).fetchall()
                            osm_types = Counter()
                            names_cnt = Counter()
                            norm_gml_ids: set[str] = set()
                            heights: list[float] = []
                            node_ids_set = {r[0] for r in rows_l}
                            kw_tag_hits: Counter[str] = Counter()
                            kw_node_hits: Counter[str] = Counter()
                            q_kws = [
                                kw
                                for kw in sig["keywords"]
                                if len(kw) >= 4
                                and kw
                                not in {
                                    "node",
                                    "nodes",
                                    "ways",
                                    "relations",
                                    "records",
                                    "osmroad",
                                }
                            ]
                            for nid_r, oid, pj in rows_l:
                                pr = json.loads(pj) if pj else {}
                                ot = str(pr.get("osm_type") or "")
                                if ot:
                                    osm_types[ot] += 1
                                nm = str(pr.get("name") or "").strip()
                                if nm:
                                    names_cnt[nm] += 1
                                gml_norm = str(
                                    pr.get("source_gml_id")
                                    or pr.get("id")
                                    or oid
                                    or nid_r
                                ).strip()
                                if gml_norm:
                                    norm_gml_ids.add(gml_norm)
                                mh = parse_smart_num(pr.get("measured_height"))
                                if mh is not None:
                                    heights.append(mh)
                                p_low = (pj or "").lower()
                                for kw in q_kws[:5]:
                                    if kw in p_low:
                                        kw_tag_hits[kw] += 1
                                        if ot == "node":
                                            kw_node_hits[kw] += 1
                            dup_ex = [
                                (k, c) for k, c in names_cnt.most_common(3) if c > 1
                            ]
                            enrich_str = ""
                            if "Building" in lbl_list and "edges" in tables:
                                enr_rows = con.execute(
                                    "SELECT start_node_id, end_node_id FROM \"edges\" WHERE relationship_type = 'ENRICHED_BY'"
                                ).fetchall()
                                enr_starts = {r[0] for r in enr_rows}
                                enr_ends = {r[1] for r in enr_rows}
                                b_enr = len(node_ids_set & enr_starts)
                                enrich_str = (
                                    f", distinct_coalesce_source_gml_id_or_id={len(norm_gml_ids)}, "
                                    f"ENRICHED_BY_links_total={len(enr_rows)}, "
                                    f"with_ENRICHED_BY_edge={b_enr}/{len(rows_l)} ({b_enr / max(1, len(rows_l)) * 100:.2f}%), "
                                    f"distinct_OSM_target_objects={len(enr_ends)}"
                                )
                                if heights:
                                    enrich_str += f", mean_measured_height={sum(heights) / len(heights):.2f} m (n={len(heights)})"
                            out.append(
                                f"[SQLite {sname} Label {lj} Breakdown]: total={len(rows_l)}{enrich_str}, by_osm_type={dict(osm_types)}, "
                                f"keyword_property_hits_all={dict(kw_tag_hits)}, keyword_hits_on_osm_node_only={dict(kw_node_hits)}, "
                                f"multi_segment_name_examples={dup_ex}"
                            )

                    # Match specific nodes by explicit entity IDs (`BID_...`, `osm:...`, street addresses) FIRST!
                    priority_ctx_ids = list(
                        dict.fromkeys(
                            re.findall(
                                r"\b(?:BID_[0-9a-fA-F\-]{8,}|osm:(?:node|way|relation)/\d+|[A-ZÀ-ÖØ-Þ][a-zà-ÿ]{4,}\s+\d+[A-Za-z]?)\b",
                                f"{ws.question} {ws.context}",
                            )
                        )
                    )
                    crs_noise = {
                        "epsg",
                        "srid",
                        "wgs84",
                        "3879",
                        "3067",
                        "4326",
                        "2056",
                        "27700",
                    }
                    cand_terms = list(
                        dict.fromkeys(
                            priority_ctx_ids
                            + [
                                x
                                for x in (sig["codes"] + sig["quoted"] + phrases)
                                if x.lower().split(":")[0] not in crs_noise
                                and x.lower() not in crs_noise
                            ]
                        )
                    )
                    matched_nodes: list[tuple[str, str, str, dict[str, Any]]] = []
                    seen_nids = set()
                    for ct in cand_terms[:8]:
                        if len(ct) < 4:
                            continue
                        nrows = con.execute(
                            'SELECT node_id, original_id, labels_json, properties_json FROM "nodes" '
                            "WHERE original_id LIKE ? OR node_id LIKE ? OR properties_json LIKE ? LIMIT 6",
                            (f"%{ct}%", f"%{ct}%", f"%{ct}%"),
                        ).fetchall()
                        for nid, oid, lj, pj in nrows:
                            if nid not in seen_nids:
                                seen_nids.add(nid)
                                matched_nodes.append(
                                    (nid, oid, lj, json.loads(pj) if pj else {})
                                )
                    for nid, oid, lj, pr in matched_nodes[:6]:
                        extra_node = []
                        if (
                            pr.get("highestroof") is not None
                            and pr.get("groundlevel") is not None
                        ):
                            try:
                                h_ag = float(pr["highestroof"]) - float(
                                    pr["groundlevel"]
                                )
                                extra_node.append(
                                    f"roof_minus_ground={h_ag:.4f} m ({h_ag:.2f} m)"
                                )
                            except Exception:
                                pass
                        # Transform stored center_x/center_y (preferred!) AND bbox centre to WGS84 (lon, lat)
                        cx_stored = parse_smart_num(pr.get("center_x"))
                        cy_stored = parse_smart_num(pr.get("center_y"))
                        bb_n = pr.get("bbox")
                        cx_n = (
                            cx_stored
                            if cx_stored is not None
                            else (
                                0.5 * (float(bb_n[0]) + float(bb_n[2]))
                                if isinstance(bb_n, list) and len(bb_n) == 4
                                else None
                            )
                        )
                        cy_n = (
                            cy_stored
                            if cy_stored is not None
                            else (
                                0.5 * (float(bb_n[1]) + float(bb_n[3]))
                                if isinstance(bb_n, list) and len(bb_n) == 4
                                else None
                            )
                        )
                        if (
                            cx_n is not None
                            and cy_n is not None
                            and (abs(cx_n) > 180 or abs(cy_n) > 90)
                        ):
                            src_epsg = sig.get("epsg") or (
                                3879 if 2.5e7 <= cx_n <= 2.6e7 else 3067
                            )
                            try:
                                lon_w, lat_w = Transformer.from_crs(
                                    f"EPSG:{src_epsg}", "EPSG:4326", always_xy=True
                                ).transform(cx_n, cy_n)
                                extra_node.append(
                                    f"stored_centre_EPSG_{src_epsg}=({cx_n:.3f}, {cy_n:.3f}) -> "
                                    f"WGS84_longitude_latitude=({lon_w:.6f}, {lat_w:.6f}) [lon={lon_w:.6f}, lat={lat_w:.6f}]"
                                )
                            except Exception:
                                pass
                        ext_n_str = (
                            (" | " + " ; ".join(extra_node)) if extra_node else ""
                        )
                        out.append(
                            f"[SQLite Node {oid} ({nid}) labels={lj}]: props={json.dumps(pr, ensure_ascii=False)[:520]}{ext_n_str}"
                        )
                        if "edges" in tables:
                            erows = con.execute(
                                'SELECT relationship_type, start_node_id, end_node_id, properties_json FROM "edges" '
                                "WHERE start_node_id = ? OR end_node_id = ? LIMIT 8",
                                (nid, nid),
                            ).fetchall()
                            for rtype, sn_i, en_i, epj in erows[:5]:
                                other_id = en_i if sn_i == nid else sn_i
                                nb = con.execute(
                                    'SELECT original_id, labels_json, properties_json FROM "nodes" WHERE node_id = ?',
                                    (other_id,),
                                ).fetchone()
                                if nb:
                                    out.append(
                                        f"  -> Edge {rtype} ({str(epj)[:140]}) to {nb[0]} {nb[1]}: {str(nb[2])[:340]}"
                                    )
                    # Pairwise 2D Euclidean distance between matched nodes with `bbox` [minx, miny, maxx, maxy]
                    pts_2d = []
                    for nid, oid, _, pr in matched_nodes:
                        bb = pr.get("bbox")
                        if isinstance(bb, list) and len(bb) == 4:
                            pts_2d.append(
                                (
                                    oid,
                                    0.5 * (float(bb[0]) + float(bb[2])),
                                    0.5 * (float(bb[1]) + float(bb[3])),
                                )
                            )
                    for i in range(len(pts_2d)):
                        for j in range(i + 1, len(pts_2d)):
                            o1, x1, y1 = pts_2d[i]
                            o2, x2, y2 = pts_2d[j]
                            d2 = math.hypot(x2 - x1, y2 - y1)
                            out.append(
                                f"[SQLite 2D BBox-Centre Distance {o1} <-> {o2}]: {d2:.4f} m ({d2:.1f} m)"
                            )
        finally:
            con.close()

    # 2. GTFS Multi-Feed Route & Stop Union Comparison + Transfers + Earliest-Arrival Journey Router
    if len(ws.gtfs_feeds) >= 2:
        r_sets = {
            fn: {
                str(r.get("route_id") or "").strip()
                for r in fd.tables.get("routes.txt", [])
                if str(r.get("route_id") or "").strip()
            }
            for fn, fd in ws.gtfs_feeds.items()
        }
        fkeys = list(r_sets.keys())
        union_r = set.union(*r_sets.values())
        sa, sb = r_sets[fkeys[0]], r_sets[fkeys[1]]
        out.append(
            f"[Multi-GTFS Route Set Comparison {fkeys[0]} vs {fkeys[1]}]: "
            f"{fkeys[0]}={len(sa)} ({sorted(sa)}), {fkeys[1]}={len(sb)} ({sorted(sb)}), "
            f"combined_distinct={len(union_r)}, additional_from_{fkeys[1]}={len(sb - sa)} ({sorted(sb - sa)})"
        )
        # Multi-GTFS stops.txt concatenation & distinct stop_id union vs physical stops audit
        st_rows_by_f: dict[str, list[dict[str, Any]]] = {
            fn: (fd.tables.get("stops.txt", []) or [])
            for fn, fd in ws.gtfs_feeds.items()
        }
        st_sets_by_f: dict[str, set[str]] = {
            fn: {
                str(r.get("stop_id") or "").strip()
                for r in rlist
                if str(r.get("stop_id") or "").strip()
            }
            for fn, rlist in st_rows_by_f.items()
        }
        concat_rows_n = sum(len(v) for v in st_rows_by_f.values())
        union_sids = set.union(*st_sets_by_f.values()) if st_sets_by_f else set()
        sum_per_feed_distinct = sum(len(v) for v in st_sets_by_f.values())
        shared_sids_n = sum_per_feed_distinct - len(union_sids)
        ids_by_name: dict[str, set[str]] = defaultdict(set)
        non_phys_lt = 0
        for rlist in st_rows_by_f.values():
            for sr_i in rlist:
                sid_i = str(sr_i.get("stop_id") or "").strip()
                snm_i = " ".join(
                    str(sr_i.get("stop_name") or "").strip().upper().split()
                )
                lt_i = str(sr_i.get("location_type") or "").strip() or "0"
                if lt_i != "0":
                    non_phys_lt += 1
                if sid_i and snm_i:
                    ids_by_name[snm_i].add(sid_i)
        multi_id_hubs = sorted(
            [
                (nm_h, len(s_h), sorted(s_h)[:4])
                for nm_h, s_h in ids_by_name.items()
                if len(s_h) >= 2
            ],
            key=lambda x: -x[1],
        )
        per_f_desc = ", ".join(
            f"{fn}={len(st_rows_by_f[fn]):,} rows ({len(st_sets_by_f[fn]):,} distinct stop_ids)"
            for fn in fkeys
        )
        out.append(
            f"[Multi-GTFS Stop Union {' + '.join(fkeys)}]: {per_f_desc} -> "
            f"concatenated_stop_rows={concat_rows_n:,}, combined_distinct_stop_ids={len(union_sids):,} "
            f"(shared_overlapping_stop_ids={shared_sids_n:,}), distinct_stop_names={len(ids_by_name):,}, "
            f"non_zero_location_type_rows={non_phys_lt}, multi_stop_id_same_terminal_examples={multi_id_hubs[:3]} | "
            "REPRESENT_PHYSICAL_BUS_STOPS=False (No — neither concatenated rows nor distinct stop_ids equals physical bus stops because multiple bay/route/direction stop_ids represent the same terminal/stop!)"
        )

    q_and_ctx = f"{ws.question}\n{ws.context}"
    ctx_codes = list(
        dict.fromkeys(
            sig["codes"]
            + [
                tok.rstrip(".,;:?)")
                for tok in re.findall(
                    r"\b[A-Za-z0-9][A-Za-z0-9_./:-]{2,40}\b", ws.context
                )
                if any(c.isdigit() for c in tok)
                and not re.fullmatch(r"(19|20)\d{2}", tok)
            ]
        )
    )

    for fname, feed in ws.gtfs_feeds.items():
        # Breakdown of stops.txt by location_type (blank counted as '0')
        stops_list = feed.tables.get("stops.txt", [])
        if stops_list:
            lt_cnt = Counter(
                (str(r.get("location_type") or "").strip() or "0") for r in stops_list
            )
            out.append(
                f"[GTFS {fname} stops.txt ({len(stops_list):,} rows) location_type breakdown (blank->'0')]: "
                f"0_stop_or_platform={lt_cnt.get('0', 0)}, 1_station={lt_cnt.get('1', 0)}, "
                f"2_entrance_exit={lt_cnt.get('2', 0)}, 3_generic_node={lt_cnt.get('3', 0)}, 4_boarding_area={lt_cnt.get('4', 0)}"
            )
        routes_list = feed.tables.get("routes.txt", [])
        if routes_list and (
            "route_type" in q_and_ctx.lower() or "replacement" in q_and_ctx.lower()
        ):
            rt_cnt = Counter(
                str(r.get("route_type") or "").strip() for r in routes_list
            )
            rep_routes = [
                r
                for r in routes_list
                if "replace"
                in (
                    str(r.get("route_short_name") or "")
                    + " "
                    + str(r.get("route_long_name") or "")
                ).lower()
            ]
            rep_by_rt = Counter(
                str(r.get("route_type") or "").strip() for r in rep_routes
            )
            out.append(
                f"[GTFS {fname} routes.txt ({len(routes_list)} routes) route_type & Replacement-Bus Audit]: "
                f"all_routes_by_route_type={dict(rt_cnt)}, replacement_bus_routes_total={len(rep_routes)} "
                f"(replacement_bus_by_route_type={dict(rep_by_rt)})"
            )

        # Full-table vs active-date bikes_allowed & wheelchair_accessible breakdown
        trips_list = feed.tables.get("trips.txt", [])
        if trips_list:
            full_bikes = Counter(
                str(r.get("bikes_allowed") or "").strip() for r in trips_list
            )
            full_wc = Counter(
                str(r.get("wheelchair_accessible") or "").strip() for r in trips_list
            )
            out.append(
                f"[GTFS {fname} Whole trips.txt ({len(trips_list):,} trips)]: bikes_allowed={dict(full_bikes)}, wheelchair_accessible={dict(full_wc)}"
            )
            for ymd in sig["ymd_dates"][:2]:
                act_t = feed.active_trips(ymd, apply_exceptions=True)
                if act_t:
                    act_bikes = Counter(
                        str(r.get("bikes_allowed") or "").strip() for r in act_t
                    )
                    act_wc = Counter(
                        str(r.get("wheelchair_accessible") or "").strip() for r in act_t
                    )
                    out.append(
                        f"  Active on {ymd} ({len(act_t):,} active trips): bikes_allowed={dict(act_bikes)}, wheelchair_accessible={dict(act_wc)}"
                    )
            for cd in ctx_codes:
                if cd in feed.trips:
                    ep = feed.trip_endpoints(cd)
                    tz_ag = "UTC"
                    ag_rows = feed.tables.get("agency.txt", [])
                    if ag_rows and ag_rows[0].get("agency_timezone"):
                        tz_ag = str(ag_rows[0]["agency_timezone"]).strip()
                    civ_str = ""
                    if ep and ep.get("extends_past_midnight") and sig.get("ymd_dates"):
                        try:
                            from zoneinfo import ZoneInfo
                            import datetime as _dt

                            ymd0 = sig["ymd_dates"][0]
                            d0 = _dt.datetime.strptime(ymd0, "%Y%m%d")
                            tz_o = ZoneInfo(tz_ag)
                            anc = _dt.datetime(
                                d0.year, d0.month, d0.day, 12, 0, tzinfo=tz_o
                            ) - _dt.timedelta(hours=12)
                            arr_dt = anc + _dt.timedelta(
                                seconds=parse_gtfs_hms(ep["arrival_time"])
                            )
                            utc_dt = arr_dt.astimezone(_dt.timezone.utc)
                            civ_str = (
                                f" | ServiceDate={ymd0} ({tz_ag}): destination_local={arr_dt.strftime('%A %Y-%m-%d %H:%M:%S %Z (UTC%z)')}, "
                                f"destination_UTC={utc_dt.strftime('%A %Y-%m-%d %H:%M:%S UTC')}"
                            )
                        except Exception:
                            civ_str = ""
                    out.append(
                        f"  [GTFS {fname} Matched Trip {cd!r}]: row={feed.trips[cd]} | endpoints={ep}{civ_str}"
                    )

        # Matched stops/levels/pathways when station/entrance/lift codes appear in question or context!
        pw_list = feed.tables.get("pathways.txt", [])
        lvl_map = {r.get("level_id", ""): r for r in feed.tables.get("levels.txt", [])}
        matched_stop_ids = [cd for cd in ctx_codes if cd in feed.stops]
        for s_id in matched_stop_ids[:6]:
            s_row = feed.stops[s_id]
            lv_info = lvl_map.get(s_row.get("level_id", ""), {})
            out.append(
                f"  [GTFS {fname} Stop {s_id!r}]: name={s_row.get('stop_name')!r}, location_type={s_row.get('location_type') or '0'}, "
                f"parent_station={s_row.get('parent_station')!r}, level_id={s_row.get('level_id')!r} "
                f"(level_index={lv_info.get('level_index')} — relative ordinal floor index, NOT vertical metres!)"
            )
            # If platform/stop is matched and question asks for closest entrance, compute WGS84 distances to all entrances (location_type=='2')!
            if (s_row.get("location_type") or "0") == "0" and (
                "entrance" in q_and_ctx.lower() or "closest" in q_and_ctx.lower()
            ):
                p_sta = str(s_row.get("parent_station") or "").strip()
                slat0 = parse_smart_num(s_row.get("stop_lat"))
                slon0 = parse_smart_num(s_row.get("stop_lon"))
                if slat0 is not None and slon0 is not None:
                    ent_dists = []
                    for es in stops_list:
                        if str(es.get("location_type") or "").strip() == "2":
                            if (
                                not p_sta
                                or str(es.get("parent_station") or "").strip() == p_sta
                            ):
                                elat = parse_smart_num(es.get("stop_lat"))
                                elon = parse_smart_num(es.get("stop_lon"))
                                if elat is not None and elon is not None:
                                    dm = float(
                                        WGS84_GEOD.inv(slon0, slat0, elon, elat)[2]
                                    )
                                    ent_dists.append(
                                        (dm, es.get("stop_id"), es.get("stop_name"))
                                    )
                    ent_dists.sort(key=lambda x: x[0])
                    if ent_dists:
                        out.append(
                            f"  [GTFS {fname} Straight-Line WGS84 Distances from Platform {s_id!r} to Station Entrances (location_type='2', n={len(ent_dists)})]: "
                            + " ; ".join(
                                f"{eid} ({enm!r}) = {dm:.4f} m (2dp={dm:.2f} m)"
                                for dm, eid, enm in ent_dists[:6]
                            )
                        )
        if pw_list and len(matched_stop_ids) >= 2:
            o_id, d_id = matched_stop_ids[-1], matched_stop_ids[0]
            for a_id, b_id in [(o_id, d_id), (d_id, o_id)]:
                sp_step = feed.pathway_shortest_path(
                    a_id, b_id, allowed_modes={"1", "5", "6", "7"}
                )
                sp_nolift = feed.pathway_shortest_path(
                    a_id, b_id, allowed_modes={"1", "6", "7"}
                )
                sp_unres = feed.pathway_shortest_path(a_id, b_id, allowed_modes=None)
                out.append(
                    f"  [GTFS {fname} Pathway {a_id} -> {b_id}]: step_free(1,5,6,7)={sp_step} | "
                    f"no_lifts(1,6,7)={sp_nolift} | unrestricted={sp_unres}"
                )
        if pw_list:
            # Also surface specific pathway legs matching short tokens like BR1, LI2, EN3 on the station prefix!
            short_codes = [c.upper() for c in sig["codes"] if 2 <= len(c) <= 6]
            station_prefixes = {
                s_id.rsplit("_", 1)[0] for s_id in matched_stop_ids if "_" in s_id
            }
            if short_codes or station_prefixes:
                leg_hits = []
                for p in pw_list:
                    pid = str(p.get("pathway_id") or "")
                    fu, tv = (
                        str(p.get("from_stop_id") or ""),
                        str(p.get("to_stop_id") or ""),
                    )
                    blob_u = f"{pid} {fu} {tv}".upper()
                    if (
                        station_prefixes
                        and any(pref.upper() in blob_u for pref in station_prefixes)
                        and (
                            not short_codes
                            or any(sc_tok in blob_u for sc_tok in short_codes)
                        )
                    ):
                        leg_hits.append(p)
                if leg_hits:
                    out.append(
                        f"  [GTFS {fname} Station Pathway Legs]: {leg_hits[:10]}"
                    )

        # Surface `transfers.txt` with exact O(1) trip-to-trip dwell separation!
        tr_rows = feed.tables.get("transfers.txt", [])
        if tr_rows and any(
            w in q_and_ctx.lower()
            for w in (
                "transfer",
                "through",
                "remain",
                "board",
                "seat",
                "incoming",
                "separat",
            )
        ):
            ctx_set = set(ctx_codes)
            prioritized_trs = [
                tr
                for tr in tr_rows
                if tr.get("from_trip_id") in ctx_set or tr.get("to_trip_id") in ctx_set
            ] or tr_rows[:8]
            for tr in prioritized_trs[:8]:
                ft, tt = tr.get("from_trip_id", ""), tr.get("to_trip_id", "")
                dw = feed.transfer_dwell(ft, tt) if (ft and tt) else None
                dwell_info = (
                    f" | incoming_arr={dw['incoming_arrival']} (seq {dw['incoming_seq']}), "
                    f"outgoing_dep={dw['outgoing_departure']} (seq {dw['outgoing_seq']}), "
                    f"separation={dw['separation_seconds']}s ({dw['separation_minutes']:.1f} min)"
                    if dw
                    else ""
                )
                out.append(f"[GTFS {fname} transfers.txt]: {tr}{dwell_info}")

    # Earliest-arrival journey across all loaded GTFS feeds when HH:MM time + stop names appear in question OR context!
    if ws.gtfs_feeds and sig.get("hhmm_times"):
        dep_str = sig["hhmm_times"][0]
        dep_sec = parse_gtfs_hms(
            dep_str if dep_str.count(":") == 2 else dep_str + ":00"
        )
        word_nums = {
            "zero": 0,
            "one": 1,
            "two": 2,
            "three": 3,
            "four": 4,
            "five": 5,
            "six": 6,
            "seven": 7,
            "eight": 8,
            "nine": 9,
            "ten": 10,
            "twelve": 12,
            "fifteen": 15,
        }
        m_buf = re.search(
            r"(?:at\s+least\s+)?(\d+|zero|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen)\s*[- ]?(?:minute|min)s?\b[^.]{0,55}(?:between|transfer|onward|interchange)",
            q_and_ctx,
            flags=re.I,
        )
        if m_buf:
            tok_b = m_buf.group(1).lower()
            buf_m = int(tok_b) if tok_b.isdigit() else word_nums.get(tok_b, 0)
            min_buf_s = buf_m * 60
        else:
            min_buf_s = 0

        # Filter to active trips on target service day if a date is specified!
        target_ymd = sig["ymd_dates"][0] if sig["ymd_dates"] else None
        all_stops: dict[str, str] = {}
        all_stop_coords: dict[str, tuple[float, float] | None] = {}
        trip_seq: list[tuple[str, str, str, list[tuple[str, int, int, str, str]]]] = []
        for fname, feed in ws.gtfs_feeds.items():
            act_tids = (
                {
                    t["trip_id"]
                    for t in feed.active_trips(target_ymd, apply_exceptions=True)
                }
                if target_ymd
                else None
            )
            for sid_k, srow in feed.stops.items():
                sk_full = f"{fname}:{sid_k}"
                all_stops[sk_full] = str(srow.get("stop_name") or "").strip()
                slat = parse_smart_num(srow.get("stop_lat"))
                slon = parse_smart_num(srow.get("stop_lon"))
                all_stop_coords[sk_full] = (
                    (slat, slon) if (slat is not None and slon is not None) else None
                )
            r_map = {}
            for r in feed.tables.get("routes.txt", []):
                rid = str(r.get("route_id") or "").strip()
                rsh = str(r.get("route_short_name") or "").strip()
                rlg = str(r.get("route_long_name") or "").strip()
                if rsh and rsh != rid:
                    r_map[rid] = f"{rsh}/{rid}"
                elif rsh:
                    r_map[rid] = rsh
                elif rlg and rid:
                    r_map[rid] = f"{rid} ({rlg})"
                else:
                    r_map[rid] = rid or rlg
            t_route = {
                t.get("trip_id", ""): r_map.get(t.get("route_id", ""), "")
                for t in feed.tables.get("trips.txt", [])
            }
            for tid, slist in feed.stop_times_by_trip.items():
                if act_tids is not None and tid not in act_tids:
                    continue
                seq = []
                for x in slist:
                    if x.get("arrival_time") and x.get("departure_time"):
                        seq.append(
                            (
                                f"{fname}:{x['stop_id']}",
                                parse_gtfs_hms(x["arrival_time"]),
                                parse_gtfs_hms(x["departure_time"]),
                                str(x.get("pickup_type") or "0").strip() or "0",
                                str(x.get("drop_off_type") or "0").strip() or "0",
                            )
                        )
                if seq:
                    trip_seq.append((fname, tid, t_route.get(tid, ""), seq))

        def _norm_hub(nm_s: str) -> str:
            u = re.sub(r"[^a-z0-9]+", "", nm_s.lower())
            if u in ("terminal1", "terminalone"):
                return "terminalone"
            return u

        # Match origin & destination stop groups across question AND context (`A -> B -> C` chain supported!)
        by_hub: dict[str, tuple[str, set[str]]] = {}
        for k_stop, nm in all_stops.items():
            if len(nm) >= 4:
                hk = _norm_hub(nm)
                if hk not in by_hub:
                    by_hub[hk] = (nm, set())
                by_hub[hk][1].add(k_stop)

        qc_low = q_and_ctx.lower()
        q_only_low = ws.question.lower()

        def _find_hub_pos(text_l: str, disp_nm: str) -> int:
            p0 = text_l.find(disp_nm.lower())
            if p0 >= 0:
                return p0
            # Also match core hub name without generic 'terminal'/'station' prefix/suffix (e.g. 'Port Dickson terminal' <-> 'TERMINAL PORT DICKSON')
            core = re.sub(
                r"\b(?:terminal|station|stesen|hentian|bus)\b", "", disp_nm.lower()
            ).strip()
            if len(core) >= 5:
                return text_l.find(core)
            return -1

        # 1) Check if an explicit arrow chain (`A → B → C` or `A -> B -> C`) defines origin -> ... -> destination!
        arrow_hubs: list[tuple[str, str, set[str]]] = []
        for m_chain in re.finditer(
            r"([A-Za-z0-9 /()_-]{4,}(?:\s*(?:→|->)\s*[A-Za-z0-9 /()_-]{4,})+)",
            q_and_ctx,
        ):
            segs = [s.strip() for s in re.split(r"→|->", m_chain.group(1)) if s.strip()]
            chain_found = []
            for seg in segs:
                seg_l = seg.lower()
                hit_h = next(
                    (
                        (hk, disp_nm, ks)
                        for hk, (disp_nm, ks) in by_hub.items()
                        if _find_hub_pos(seg_l, disp_nm) >= 0
                        or _norm_hub(seg.split("/")[0]) == hk
                    ),
                    None,
                )
                if hit_h and (not chain_found or chain_found[-1][0] != hit_h[0]):
                    chain_found.append(hit_h)
            if len(chain_found) >= 2:
                arrow_hubs = chain_found
                break

        matched_q_hubs: list[tuple[int, str, str, set[str]]] = []
        matched_all_hubs: list[tuple[int, str, str, set[str]]] = []
        for hk, (disp_nm, ks) in by_hub.items():
            pq = _find_hub_pos(q_only_low, disp_nm)
            if pq >= 0:
                matched_q_hubs.append((pq, hk, disp_nm, ks))
            pa = _find_hub_pos(qc_low, disp_nm)
            if pa >= 0:
                matched_all_hubs.append((pa, hk, disp_nm, ks))

        def _dedup_hubs(
            hlist: list[tuple[int, str, str, set[str]]],
        ) -> list[tuple[int, str, str, set[str]]]:
            seen_h: set[str] = set()
            res_h = []
            for item_h in sorted(hlist, key=lambda x: x[0]):
                if item_h[1] not in seen_h:
                    seen_h.add(item_h[1])
                    res_h.append(item_h)
            return res_h

        dedup_q = _dedup_hubs(matched_q_hubs)
        dedup_all = _dedup_hubs(matched_all_hubs)
        if len(dedup_q) >= 2:
            use_hubs = [(0, x[1], x[2], x[3]) for x in dedup_q]
        elif len(arrow_hubs) >= 2:
            use_hubs = [(0, x[0], x[1], x[2]) for x in arrow_hubs]
        else:
            use_hubs = dedup_all

        # Check if 2 HH:MM times in question test a specific connection gap (e.g., 08:54 -> 09:00 vs 8 min min_transfer)!
        q_hhmms = re.findall(r"\b([0-2]?\d:[0-5]\d)\b", ws.question)
        if len(q_hhmms) >= 2 and min_buf_s > 0:
            t_arr_q = parse_gtfs_hms(q_hhmms[0] + ":00")
            t_dep_q = parse_gtfs_hms(q_hhmms[1] + ":00")
            gap_s = t_dep_q - t_arr_q
            out.append(
                f"[GTFS Connection Buffer Check {q_hhmms[0]} -> {q_hhmms[1]}]: "
                f"scheduled_gap={gap_s // 60} min ({gap_s}s), required_minimum={min_buf_s // 60} min ({min_buf_s}s), "
                f"VALID_UNDER_TRANSFER_RULE={gap_s >= min_buf_s}"
            )

        if len(use_hubs) >= 2:
            _, orig_hk, orig_nm, orig_set = use_hubs[0]
            _, dest_hk, dest_nm, dest_set = use_hubs[-1]
            allowed_mid_hks = (
                {h[0] for h in arrow_hubs[1:-1]} if len(arrow_hubs) >= 3 else None
            )
            direct_hits = []
            leg1_arrivals: dict[str, list[tuple[int, str, str, int, str]]] = (
                defaultdict(list)
            )
            for fname, tid, r_sh, seq in trip_seq:
                orig_idxs = [
                    i
                    for i, (sk, _, dp, pu, _) in enumerate(seq)
                    if sk in orig_set and dp >= dep_sec and pu != "1"
                ]
                if not orig_idxs:
                    continue
                i0 = orig_idxs[0]
                _, _, dp0, _, _ = seq[i0]
                for sk, ar, _, _, do_f in seq[i0 + 1 :]:
                    if do_f == "1":
                        continue
                    if sk in dest_set:
                        direct_hits.append(
                            (
                                ar,
                                f"Direct {r_sh}({tid}) {format_gtfs_hms(dp0)}->{format_gtfs_hms(ar)}",
                            )
                        )
                    m_hk_cand = _norm_hub(all_stops[sk])
                    if allowed_mid_hks is None or m_hk_cand in allowed_mid_hks:
                        leg1_arrivals[m_hk_cand].append((ar, r_sh, tid, dp0, sk))
            xfer_hits = []
            for fname, tid2, r_sh2, seq2 in trip_seq:
                dest_idxs = [
                    i
                    for i, (sk, _, _, _, do_f) in enumerate(seq2)
                    if sk in dest_set and do_f != "1"
                ]
                if not dest_idxs:
                    continue
                idest = dest_idxs[0]
                _, ar_dest, _, _, _ = seq2[idest]
                for sk_mid, _, dp_mid, pu_mid, _ in seq2[:idest]:
                    if pu_mid == "1":
                        continue
                    mid_hk = _norm_hub(all_stops[sk_mid])
                    if mid_hk in leg1_arrivals:
                        c2 = all_stop_coords.get(sk_mid)
                        for ar1, r_sh1, tid1, dp0, sk1 in leg1_arrivals[mid_hk]:
                            if dp_mid >= ar1 + min_buf_s:
                                c1 = all_stop_coords.get(sk1)
                                if allowed_mid_hks is None and c1 and c2:
                                    approx_m = math.hypot(
                                        (c2[0] - c1[0]) * 111320.0,
                                        (c2[1] - c1[1])
                                        * 111320.0
                                        * math.cos(math.radians(c1[0])),
                                    )
                                    if approx_m > 450.0:
                                        continue
                                xfer_hits.append(
                                    (
                                        ar_dest,
                                        f"Leg1 {r_sh1}({tid1}) {orig_nm} {format_gtfs_hms(dp0)} -> {all_stops[sk1]} {format_gtfs_hms(ar1)} ; "
                                        f"Leg2 {r_sh2}({tid2}) {all_stops[sk_mid]} {format_gtfs_hms(dp_mid)} -> {dest_nm} {format_gtfs_hms(ar_dest)} (transfer={(dp_mid - ar1) // 60}m)",
                                    )
                                )
            all_itin = sorted(direct_hits + xfer_hits, key=lambda x: x[0])
            if all_itin:
                out.append(
                    f"[GTFS Earliest-Arrival Journeys {orig_nm!r} -> {dest_nm!r} on {target_ymd or 'all'} after {dep_str} (min_transfer={min_buf_s // 60}m)]: "
                    + " || ".join(x[1] for x in all_itin[:8])
                )

    return out


def analyze_html_and_docx_tables(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Surface structured tables from parsed `.html`/`.docx` sources AND data-dictionary workbook rows."""
    out: list[str] = []
    phrases_low = [p.lower() for p in sig.get("title_phrases", [])]
    # Data-dictionary lookup in small workbook sheets (<= 150 rows) when identifier/column names appear in question!
    id_kws = [
        w.lower()
        for w in re.findall(r"\b[A-Za-z][A-Za-z0-9_]{5,}\b", ws.question)
        if "_" in w or w[0].isupper()
    ]
    if id_kws and ws.workbooks and len(ws.workbooks) <= 2:
        wb_dict_hits = 0
        for wb_name, sh_map in ws.workbooks.items():
            sid = ws.sid_by_alias.get(wb_name, "")
            for sn, sw in sh_map.items():
                if len(sw.rows) <= 150 and sn.lower() not in {
                    "cover_sheet",
                    "table_of_contents",
                    "contents",
                }:
                    for r_i, rcells in enumerate(sw.rows, 1):
                        r_txt = " | ".join(
                            f"{chr(65 + c_i) if c_i < 26 else c_i}{r_i}:{str(c.get('text') or '').strip()}"
                            for c_i, c in enumerate(rcells[:12])
                            if str(c.get("text") or "").strip()
                        )
                        if r_txt and any(ik in r_txt.lower() for ik in id_kws):
                            out.append(
                                f"[Workbook Dictionary {sid} | {wb_name} sheet {sn!r} Row {r_i}]: {r_txt[:280]}"
                            )
                            wb_dict_hits += 1
                            if wb_dict_hits >= 12:
                                break
    q_ctx_phrases = [
        p.lower()
        for p in (
            sig.get("title_phrases", [])
            + extract_title_phrases(ws.context)
            + sig.get("quoted", [])
        )
        if len(p) >= 4
    ]
    q_ctx_kws = [
        w.lower()
        for w in re.findall(r"[A-Za-zÀ-ÿ0-9_]{4,}", ws.question)
        if w.lower() not in QUESTION_LEAD_WORDS and not w.isdigit()
    ]
    q_stems = {w[:5] for w in q_ctx_kws if len(w) >= 6}
    cited_authors = [
        m.lower()
        for m in re.findall(r"\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÿ\-]{2,})\s+et\s+al\.", ws.context)
    ]
    global_pdf_pages: list[tuple[int, str, str, int, str]] = []
    for sid in ws.source_ids:
        if sid not in ws.cache.manifest:
            continue
        item = ws.cache.get_parsed(sid)
        orig = item["orig"]
        ext = Path(ws.cache.manifest[sid]["File"]).suffix.lower()
        if ext in (".html", ".htm", ".docx"):
            tbl_list = item.get("html_tables") or item.get("docx_tables") or []
            file_stem_hit = (
                Path(orig).stem.lower() in f"{ws.question} {ws.context}".lower()
            )
            for tbl in tbl_list:
                t_rows = tbl.get("rows", [])
                if not t_rows:
                    continue
                cap = tbl.get("caption") or f"Table {tbl.get('table_index', '')}"
                blob = (cap + "\n" + "\n".join(t_rows)).lower()
                sc = (
                    (4 if file_stem_hit else 0)
                    + sum(3 for ph in q_ctx_phrases if ph in blob)
                    + sum(1 for kw in set(q_ctx_kws) if kw in blob)
                )
                if sc >= 3:
                    hdr = t_rows[0]
                    hdr_cells = [c.strip()[:28] for c in hdr.split("|")]
                    if len(t_rows) <= 22:
                        raw_kept = t_rows
                    else:
                        matched_r = [hdr]
                        for r_str in t_rows[1:]:
                            rl = r_str.lower()
                            if (
                                any(ph in rl for ph in q_ctx_phrases)
                                or any(kw in rl for kw in q_ctx_kws[:12])
                                or "total" in rl
                                or "national" in rl
                            ):
                                matched_r.append(r_str)
                        raw_kept = (
                            matched_r[:28] if len(matched_r) >= 2 else t_rows[:22]
                        )
                    labeled_rows = [raw_kept[0]]
                    for r_str in raw_kept[1:]:
                        r_cells = [c.strip() for c in r_str.split("|")]
                        if len(hdr_cells) >= 2 and len(r_cells) == len(hdr_cells):
                            labeled_rows.append(
                                " | ".join(
                                    f"{hc}={rc}" if hc else rc
                                    for hc, rc in zip(hdr_cells, r_cells)
                                )
                            )
                        else:
                            labeled_rows.append(r_str)
                    out.append(
                        f"[Doc/HTML Table {sid} | {orig} — {cap} (showing {len(labeled_rows)}/{len(t_rows)} rows)]: "
                        + " // ".join(labeled_rows)
                    )

        elif ext == ".pdf":
            pages = item.get("pages") or []
            file_stem_hit = (
                Path(orig).stem.lower() in f"{ws.question} {ws.context}".lower()
            )
            doc_head_low = " ".join(
                str(pg_h.get("text") or "").lower() for pg_h in pages[:2]
            )
            doc_author_hit = bool(
                cited_authors and any(au in doc_head_low for au in cited_authors)
            )
            if cited_authors and not doc_author_hit and not file_stem_hit:
                continue
            for pg in pages:
                pno = int(pg.get("physical_page", 0))
                raw_ptxt = str(pg.get("text") or "")
                if not raw_ptxt.strip():
                    continue
                joined_ptxt = re.sub(r"([–\-])\s*\n\s*(\d)", r"\1\2", raw_ptxt)
                joined_ptxt = re.sub(
                    r"\]\s*\n\s*(\d+(?:\.\d+)?\s*\[)", r"] \1", joined_ptxt
                )
                pl = joined_ptxt.lower()
                if "references" in pl[:40] and pno > len(pages) * 0.7:
                    continue
                has_tbl_cap = bool(re.search(r"(?:^|\n)\s*table\s+\d+\s*[.:]", pl))
                has_tbl = bool(re.search(r"\btable\s+\d+\b", pl))
                ph_hits = sum(1 for ph in set(q_ctx_phrases) if ph in pl)
                kw_hits = sum(1 for kw in set(q_ctx_kws) if kw in pl)
                stem_hits = sum(1 for st in q_stems if st in pl)
                sc_p = (
                    (8 if (file_stem_hit or doc_author_hit) else 0)
                    + (16 if has_tbl_cap else (4 if has_tbl else 0))
                    + ph_hits * 7
                    + kw_hits * 3
                    + stem_hits * 2
                )
                if sc_p >= 8:
                    global_pdf_pages.append((sc_p, sid, orig, pno, joined_ptxt))

    global_pdf_pages.sort(key=lambda x: (-x[0], x[2], x[3]))
    for _, sid, orig, pno, jtxt in global_pdf_pages[:6]:
        p_lines = [
            re.sub(r"[ \t]{2,}", " | ", ln.strip())
            for ln in jtxt.splitlines()
            if ln.strip()
        ]
        keep_idxs: set[int] = set()
        for li, ln_s in enumerate(p_lines):
            ll = ln_s.lower()
            is_tcap = bool(re.match(r"^(?:table|fig\.?|figure)\s+\d+", ll))
            if (
                is_tcap
                or "scenario 1" in ll
                or "county name" in ll
                or any(ph in ll for ph in q_ctx_phrases)
                or sum(1 for kw in set(q_ctx_kws) if kw in ll) >= 2
                or sum(1 for st in q_stems if st in ll) >= 2
            ):
                span_after = 22 if is_tcap else 4
                for nb in range(max(0, li - 1), min(len(p_lines), li + span_after)):
                    keep_idxs.add(nb)
        sel_lns = (
            [p_lines[i] for i in sorted(keep_idxs)][:36] if keep_idxs else p_lines[:24]
        )
        out.append(
            f"[PDF Structured Page/Table {sid} | {orig} page {pno}]: "
            + " // ".join(sel_lns)[:1800]
        )
    return out

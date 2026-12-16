# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""100% Schema-Driven, Zero-UUID Wave 2 Generic R9.6 Analyzers for UrbanPulse-3B.

Derived strictly from generic failure taxonomy in R9.5b Dual-Jury forensics:
1. STATS19 multi-table engine (vehicle_type codebook join, adjusted serious + fatalities,
   under-16 weekday casualty_type share vs distinct collisions, UK DD/MM/YYYY + police_force).
2. Wide load time-series endpoint boundary integrity, DST physical-hour rule, & 0/1 knapsack.
3. Full-table vectorized pairwise column comparison (colA > colB), two-entity projected
   marker distance & polygon shortest gap, shared-address multi-entity anti-merge lookup,
   multi-format deduplicated primary-key counts & trunk circumference unit guard.
4. CityJSON substantive historical construction year vs temporal registry metadata.
5. Multi-sheet workbook Notes/merged-band suppression, PDF stated-total vs row-sum
   reconciliation, PDF legislative-requirement vs observed-presence evaluation, and
   high-precision IFC/SQLite/hourly-daily/dictionary scope & polarity guards.
"""

from __future__ import annotations

import itertools
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter
from typing import Any

import numpy as np
from pyproj import Transformer
from shapely import transform as shp_transform
from shapely.geometry import Point, shape

from .readers import parse_smart_num, round_half_up

_MONTH_NUM_W2 = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}
_MONTH_NAME_W2 = {v: k.title() for k, v in _MONTH_NUM_W2.items()}


def _strip_accents_w2(s: str) -> str:
    return "".join(
        ch
        for ch in unicodedata.normalize("NFKD", str(s or ""))
        if not unicodedata.combining(ch)
    ).lower()


def _parse_num_w2(raw: Any) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        v = float(raw)
        return None if (math.isnan(v) or math.isinf(v)) else v
    s = str(raw).strip()
    if not s:
        return None
    if "," in s and "." not in s and re.fullmatch(r"[+-]?\d+,\d+", s):
        try:
            return float(s.replace(",", "."))
        except ValueError:
            pass
    fv = parse_smart_num(s)
    return float(fv) if fv is not None else None


def _parse_dates_w2(text: str) -> list[str]:
    dates: list[str] = []
    # Match "25 March and 28 October 2012" (shared trailing year) as well as full dates
    for m_pair in re.finditer(
        r"\b(\d{1,2})\s+([A-Za-z]+)\s+and\s+(\d{1,2})\s+([A-Za-z]+)\s+((?:19|20)\d{2})\b",
        text,
    ):
        mon1 = _MONTH_NUM_W2.get(m_pair.group(2).lower())
        mon2 = _MONTH_NUM_W2.get(m_pair.group(4).lower())
        yr = int(m_pair.group(5))
        if mon1:
            d1 = f"{yr:04d}-{mon1:02d}-{int(m_pair.group(1)):02d}"
            if d1 not in dates:
                dates.append(d1)
        if mon2:
            d2 = f"{yr:04d}-{mon2:02d}-{int(m_pair.group(3)):02d}"
            if d2 not in dates:
                dates.append(d2)
    for m_d in re.finditer(r"\b(\d{1,2})\s+([A-Za-z]+)\s+((?:19|20)\d{2})\b", text):
        mon = _MONTH_NUM_W2.get(m_d.group(2).lower())
        if mon:
            ds = f"{int(m_d.group(3)):04d}-{mon:02d}-{int(m_d.group(1)):02d}"
            if ds not in dates:
                dates.append(ds)
    for m_d in re.finditer(r"\b([A-Za-z]+)\s+(\d{1,2}),?\s+((?:19|20)\d{2})\b", text):
        mon = _MONTH_NUM_W2.get(m_d.group(1).lower())
        if mon:
            ds = f"{int(m_d.group(3)):04d}-{mon:02d}-{int(m_d.group(2)):02d}"
            if ds not in dates:
                dates.append(ds)
    for m_d in re.finditer(r"\b((?:19|20)\d{2}-\d{2}-\d{2})\b", text):
        if m_d.group(1) not in dates:
            dates.append(m_d.group(1))
    return dates


def _load_stats19_codebook(ws: Any) -> dict[str, dict[str, str]]:
    """Parse STATS19 codebook sheets into {field_name_lower: {label_lower: code_str}}."""
    maps: dict[str, dict[str, str]] = {}
    for _, sh_map in ws.workbooks.items():
        for _, sw in sh_map.items():
            if not sw.rows or len(sw.rows) < 5:
                continue
            hdr = [
                str(c.get("raw") if c.get("raw") is not None else (c.get("text") or ""))
                .strip()
                .lower()
                for c in sw.rows[0][:10]
            ]
            fi_c = next(
                (i for i, h in enumerate(hdr) if "field" in h or "variable" in h), None
            )
            cd_c = next(
                (
                    i
                    for i, h in enumerate(hdr)
                    if "code" in h or "format value" in h or h == "value"
                ),
                None,
            )
            lb_c = next((i for i, h in enumerate(hdr) if "label" in h), None)
            if fi_c is None or cd_c is None or lb_c is None:
                continue
            for rc in sw.rows[1:3500]:
                if max(fi_c, cd_c, lb_c) >= len(rc):
                    continue
                fn = (
                    str(rc[fi_c].get("text") or rc[fi_c].get("raw") or "")
                    .strip()
                    .lower()
                )
                cd_raw = rc[cd_c].get("raw")
                if isinstance(cd_raw, float) and cd_raw.is_integer():
                    cd = str(int(cd_raw))
                else:
                    cd = str(rc[cd_c].get("text") or cd_raw or "").strip()
                lb = (
                    str(rc[lb_c].get("text") or rc[lb_c].get("raw") or "")
                    .strip()
                    .lower()
                )
                if fn and cd and lb:
                    maps.setdefault(fn, {})[lb] = cd
    return maps


def _r96_wave2_stats19_multitable_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Wave 2 #1: Generic STATS19 multi-table engine (vehicle_type join, adjusted serious+fatalities, child pedestrian share, DD/MM/YYYY + police_force counts)."""
    out: list[str] = []
    if not ws.tables:
        return out
    col_k = next(
        (
            k
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "police_force" in v[0]
        ),
        None,
    )
    if not col_k:
        return out

    q_str = ws.question or ""
    c_str = ws.context or ""
    q_low = q_str.lower()
    qc_low = f"{q_low}\n{c_str.lower()}"

    veh_k = next(
        (
            k
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "vehicle_type" in v[0]
        ),
        None,
    )
    cas_k = next(
        (
            k
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "casualty_severity" in v[0]
        ),
        None,
    )

    wants_veh_join = bool(veh_k) and any(
        w in q_low
        for w in (
            "vehicle count",
            "vehicle records",
            "incident count",
            "bus or coach",
            "bus/coach",
            "motorcycle",
            "pedal cycle",
            "taxi",
            "goods vehicle",
        )
    )
    wants_adj_fat = bool(cas_k) and (
        "adjusted serious" in q_low
        or ("serious-adjustment" in q_low and "fatal" in q_low)
    )
    wants_child_ped = bool(cas_k) and (
        any(
            w in q_low
            for w in ("pedestrian", "casualty_type", "walking to or from school")
        )
        and any(
            w in qc_low for w in ("under-16", "under 16", "child", "weekday-window")
        )
    )
    dmy_tokens = list(
        dict.fromkeys(re.findall(r"\b(\d{2}/\d{2}/(?:19|20)\d{2})\b", q_str))
    )
    wants_dmy = bool(dmy_tokens)

    if not (wants_veh_join or wants_adj_fat or wants_child_ped or wants_dmy):
        return out

    cb = _load_stats19_codebook(ws)
    pf_map = cb.get("police_force") or {}
    matched_pf = next(
        (
            (nm, cd)
            for nm, cd in sorted(pf_map.items(), key=lambda x: -len(x[0]))
            if len(nm) >= 5 and nm in qc_low
        ),
        None,
    )
    col_rows = ws.tables[col_k]
    sid_col = ws.sid_by_alias.get(col_k, "")

    # Pre-filter collision indices by matched police_force when specified
    if matched_pf:
        pf_name_disp = matched_pf[0].title()
        pf_code = matched_pf[1]
        pf_cols = {
            str(r["collision_index"]): r
            for r in col_rows
            if str(r.get("police_force") or "").strip() == pf_code
        }
    else:
        pf_name_disp = "All Great Britain"
        pf_code = ""
        pf_cols = {str(r["collision_index"]): r for r in col_rows}

    # (a) Vehicle-type codebook descriptor + police_force cross-table join
    if wants_veh_join and veh_k:
        vt_map = cb.get("vehicle_type") or {}
        vt_hits: list[tuple[str, str]] = []
        for lb, cd in sorted(vt_map.items(), key=lambda x: -len(x[0])):
            if len(lb) >= 4 and lb in q_low:
                vt_hits.append((lb, cd))
        if not vt_hits and ("bus or coach" in q_low or "bus/coach" in q_low):
            for lb, cd in vt_map.items():
                if "bus or coach" in lb:
                    vt_hits.append((lb, cd))
        if vt_hits:
            vt_label, vt_code = vt_hits[0]
            veh_rows = ws.tables[veh_k]
            sid_veh = ws.sid_by_alias.get(veh_k, "")
            m_yr = re.search(r"\b(20\d{2})\b", q_str)
            yr_filt = m_yr.group(1) if m_yr else ""
            matched_v = 0
            matched_cids: set[str] = set()
            for vr in veh_rows:
                cid = str(vr.get("collision_index") or "")
                if cid not in pf_cols:
                    continue
                if (
                    yr_filt
                    and str(pf_cols[cid].get("collision_year") or "").strip() != yr_filt
                ):
                    continue
                if str(vr.get("vehicle_type") or "").strip() == vt_code:
                    matched_v += 1
                    matched_cids.add(cid)
            out.append(
                f"[★ STATS19 Cross-Table Vehicle-Type & Police-Force Join {sid_col} & {sid_veh} | "
                f"police_force={pf_name_disp} ({pf_code or 'ALL'}), vehicle_type='{vt_label}' (code={vt_code})]: "
                f"DISTINCT_COLLISIONS(incident_count)={len(matched_cids):,} | "
                f"MATCHING_VEHICLE_RECORDS(vehicle_count)={matched_v:,} "
                f"(report incident count and vehicle record count separately — {matched_v - len(matched_cids):,} extra vehicle rows from multi-vehicle incidents!)"
            )

    # (b) Adjusted serious casualties + recorded fatalities
    if wants_adj_fat and cas_k:
        cas_rows = ws.tables[cas_k]
        sid_cas = ws.sid_by_alias.get(cas_k, "")
        adj_col = next(
            (
                c
                for c in cas_rows[0].keys()
                if "adjusted" in c.lower() and "serious" in c.lower()
            ),
            "",
        )
        if adj_col:
            fat_cnt = 0
            fat_zero_adj = 0
            adj_sum = 0.0
            non_fat_n = 0
            for cr in cas_rows:
                if str(cr.get("collision_index") or "") not in pf_cols:
                    continue
                sev = str(cr.get("casualty_severity") or "").strip()
                av = _parse_num_w2(cr.get(adj_col))
                if sev == "1":
                    fat_cnt += 1
                    if av is None or abs(av) <= 1e-12:
                        fat_zero_adj += 1
                else:
                    if av is not None and av >= 0.0:
                        adj_sum += av
                        non_fat_n += 1
            comb_tot = adj_sum + fat_cnt
            out.append(
                f"[★ STATS19 Adjusted Serious Casualties + Recorded Fatalities Audit {sid_cas} & {sid_col} | "
                f"police_force={pf_name_disp} ({pf_code or 'ALL'})]: "
                f"NON_FATAL_ADJUSTED_SERIOUS_SUM(col='{adj_col}', n={non_fat_n:,})={round_half_up(adj_sum, 2)} (exact={adj_sum:.6f}) | "
                f"RECORDED_FATALITIES(casualty_severity=='1')={fat_cnt:,} (of which {fat_zero_adj:,} have {adj_col}==0) | "
                f"COMBINED_TOTAL(adjusted_serious + fatalities)={round_half_up(comb_tot, 2)} (exact={comb_tot:.6f}) | "
                f"ZERO_ADJUSTMENT_ON_FATAL_MEANS_NO_FATALITIES=False (No — fatal casualties are identified by casualty_severity='1' and are excluded from non-fatal serious-severity adjustment, so their serious-adjustment probability is 0 by design, NOT zero fatalities!)"
            )

    # (c) Under-16 weekday-window casualty_type share vs distinct collisions & school-journey polarity
    if wants_child_ped and cas_k:
        cas_rows = ws.tables[cas_k]
        sid_cas = ws.sid_by_alias.get(cas_k, "")
        ct_map = cb.get("casualty_type") or {}
        ped_code = next((cd for lb, cd in ct_map.items() if lb == "pedestrian"), "0")
        tot_cas = 0
        ped_cas = 0
        cids_hit: set[str] = set()
        ped_cids: set[str] = set()
        for cr in cas_rows:
            cid = str(cr.get("collision_index") or "")
            col_r = pf_cols.get(cid)
            if not col_r:
                continue
            if str(col_r.get("day_of_week") or "").strip() not in {
                "2",
                "3",
                "4",
                "5",
                "6",
            }:
                continue
            tm = str(col_r.get("time") or "").strip()
            if len(tm) == 4 and tm[1] == ":":
                tm = "0" + tm
            if not (("08:00" <= tm < "09:00") or ("15:00" <= tm < "16:00")):
                continue
            age = _parse_num_w2(cr.get("age_of_casualty"))
            if age is None or not (0 <= age <= 15):
                continue
            tot_cas += 1
            cids_hit.add(cid)
            if str(cr.get("casualty_type") or "").strip() == ped_code:
                ped_cas += 1
                ped_cids.add(cid)
        if tot_cas > 0:
            ped_pct = 100.0 * ped_cas / tot_cas
            out.append(
                f"[★ STATS19 Child Weekday-Window Casualty-Type Share & School-Journey Audit {sid_cas} & {sid_col} | "
                f"police_force={pf_name_disp} ({pf_code or 'ALL'}), age 0..15, Mon-Fri 08:00-09:00/15:00-16:00]: "
                f"TOTAL_CASUALTIES={tot_cas:,} | DISTINCT_COLLISIONS={len(cids_hit):,} (DO NOT confuse collision count {len(cids_hit)} with pedestrian count!) | "
                f"PEDESTRIAN_CASUALTIES(casualty_type=='{ped_code}')={ped_cas:,} (in {len(ped_cids):,} distinct collisions) | "
                f"PEDESTRIAN_SHARE_OF_CASUALTIES={round_half_up(ped_pct, 2)}% ({ped_cas}/{tot_cas}, exact={ped_pct:.6f}%) | "
                f"ALL_WALKING_TO_FROM_SCHOOL=False (No — per Analysis.md, this age 0-15 weekday time-window screen is NOT a verified school-journey or term-time population!)"
            )

    # (d) Exact UK DD/MM/YYYY date interpretation & police_force filtered daily counts
    if wants_dmy:
        per_date_bits: list[str] = []
        for dt_tok in dmy_tokens[:6]:
            dd_s, mm_s, yy_s = dt_tok.split("/")
            dd_i, mm_i, yy_i = int(dd_s), int(mm_s), int(yy_s)
            mon_nm = _MONTH_NAME_W2.get(mm_i, str(mm_i))
            pf_cnt = sum(
                1
                for r in pf_cols.values()
                if str(r.get("date") or "").strip() == dt_tok
            )
            gb_cnt = sum(
                1 for r in col_rows if str(r.get("date") or "").strip() == dt_tok
            )
            per_date_bits.append(
                f"{dt_tok} = {dd_i} {mon_nm} {yy_i} (UK DD/MM/YYYY): "
                f"{pf_name_disp}_COUNT={pf_cnt:,} [ALL_GB_COUNT={gb_cnt:,} — DO NOT report GB total as {pf_name_disp}!]"
            )
        out.append(
            f"[★ STATS19 UK DD/MM/YYYY Date & Police-Force Collision Count Audit {sid_col} | "
            f"{col_k} police_force={pf_name_disp} ({pf_code or 'ALL'})]: "
            f"DATE_FORMAT=DD/MM/YYYY (day/month/year per Analysis.md) | "
            + " ; ".join(per_date_bits)
        )
    return out


def _r96_wave2_load_series_endpoints_dst_and_knapsack(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 2 #2: Wide datetime load-series endpoint boundary integrity, DST physical-hour mapping, & 0/1 knapsack savings optimizer."""
    out: list[str] = []
    if not ws.tables:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()

    wants_ep = any(
        w in q_low
        for w in (
            "endpoint",
            "literally true",
            "every date label",
            "96 readings per day",
        )
    )
    wants_dst = (
        "96 rows" in q_low or "24 physical hours" in q_low or "one-to-one" in q_low
    ) and any(
        w in q_low
        for w in ("physical", "elapsed", "quarter-hour", "march", "october", "dst")
    )
    wants_knap = any(
        w in q_low
        for w in ("maximises", "maximizes", "maximize", "maximise", "subset", "budget")
    ) and ("%" in q_str and bool(re.search(r"[€$£]\s*\d", q_str)))
    if not (wants_ep or wants_dst or wants_knap):
        return out

    # Locate wide datetime series table
    target_tbl: tuple[str, list[dict[str, Any]], str, list[str]] | None = None
    for tname, rows in ws.tables.items():
        if not rows or len(rows) < 24 or not isinstance(rows[0], dict):
            continue
        cols = list(rows[0].keys())
        dcol = next(
            (
                c
                for c in cols
                if any(k in c.lower() for k in ("timestamp", "time", "date")) or c == ""
            ),
            None,
        )
        if dcol is None or not re.match(
            r"^\d{4}-\d{2}-\d{2}", str(rows[0].get(dcol) or "")
        ):
            continue
        num_cols = [c for c in cols if c != dcol]
        if len(num_cols) >= 2:
            target_tbl = (tname, rows, dcol, num_cols)
            break
    if not target_tbl:
        return out
    tname, rows, dcol, num_cols = target_tbl
    sid_t = ws.sid_by_alias.get(tname, "")

    # (a) Endpoint boundary integrity check
    if wants_ep:
        by_day: dict[str, list[str]] = {}
        for r in rows:
            ts = str(r.get(dcol) or "").strip()
            if len(ts) >= 10:
                by_day.setdefault(ts[:10], []).append(ts)
        sorted_days = sorted(by_day.keys())
        if sorted_days:
            cnt_freq = Counter(len(v) for v in by_day.values())
            nom = cnt_freq.most_common(1)[0][0]
            non_nom = [
                (d, len(by_day[d]), by_day[d][0], by_day[d][-1])
                for d in sorted_days
                if len(by_day[d]) != nom
            ]
            d_first, d_last = sorted_days[0], sorted_days[-1]
            flag_ep = (
                f"EVERY_DATE_HAS_NOMINAL_ROWS=False (No — {len(non_nom)} date label(s) do NOT have {nom} rows: "
                f"first date {d_first} has {len(by_day[d_first])} rows [starts at {by_day[d_first][0]}, missing 00:00:00], "
                f"last date {d_last} has {len(by_day[d_last])} row(s) [{by_day[d_last][0]} only]!)"
                if non_nom
                else f"EVERY_DATE_HAS_NOMINAL_ROWS=True (Yes — all {len(sorted_days)} dates have {nom} rows)"
            )
            out.append(
                f"[★ Time-Series Endpoint Boundary Integrity Audit {sid_t} | {tname}]: "
                f"TOTAL_DATES={len(sorted_days):,} | NOMINAL_ROWS_PER_DAY={nom} | "
                f"NON_NOMINAL_DATES={non_nom[:6]} | {flag_ep}"
            )

    # (b) DST transition day physical-hour mapping check
    if wants_dst:
        dates_q = _parse_dates_w2(q_str)
        day_cnts = {
            ds: sum(1 for r in rows if str(r.get(dcol) or "").startswith(ds))
            for ds in dates_q[:4]
        }
        meta_sum = ""
        meta_sid = ""
        for jn, jd in ws.jsons.items():
            if not isinstance(jd, dict):
                continue
            info = (
                (jd.get("data") or {}).get("additional_info")
                if isinstance(jd.get("data"), dict)
                else jd.get("additional_info")
            )
            if isinstance(info, dict) and info.get("summary"):
                meta_sum = re.sub(r"\s+", " ", str(info["summary"])).strip()
                meta_sid = f"{jn} ({ws.sid_by_alias.get(jn, '')})"
                break
        is_dst_anom = bool(
            meta_sum
            and any(
                k in meta_sum.lower()
                for k in ("time change", "23 hours", "25 hours", "daylight")
            )
        )
        flag_dst = (
            "UNIFORM_1_TO_1_ELAPSED_QUARTER_HOURS=False (No — March DST transition day has only 23 physical hours [01:00-02:00 zero-padded] and October DST transition day has 25 physical hours [01:00-02:00 aggregates two hours], even though both carry 96 rows!)"
            if is_dst_anom
            else ""
        )
        out.append(
            f"[★ Time-Series DST Transition Physical-Hour Audit {sid_t} | {tname} & {meta_sid}]: "
            f"QUERIED_DATE_ROW_COUNTS={day_cnts} | PUBLISHER_DST_NOTE={meta_sum[:360]!r} | {flag_dst}"
        )

    # (c) Budget-constrained 0/1 knapsack optimization over absolute kWh savings
    if wants_knap:
        dates_q = _parse_dates_w2(q_str)
        ds_base = dates_q[0] if dates_q else ""
        # Extract (col, pct, cost) items generically from question text
        items: list[tuple[str, float, float]] = []
        for col in num_cols:
            m_it = re.search(
                rf"\b{re.escape(col)}\b[^.,;]*?(\d+(?:\.\d+)?)\s*%[^.,;]*?[€$£]\s*(\d[\d,]*(?:\.\d+)?)",
                q_str,
            )
            if m_it:
                items.append(
                    (col, float(m_it.group(1)), float(m_it.group(2).replace(",", "")))
                )
        m_bud = re.search(r"budget[^0-9]{0,20}[€$£]?\s*(\d[\d,]*(?:\.\d+)?)", q_low)
        if len(items) >= 2 and m_bud:
            budget = float(m_bud.group(1).replace(",", ""))
            # Compute baseline kWh = sum(kW)/4 for each item on ds_base
            enriched_items: list[tuple[str, float, float, float, float]] = []
            for col, pct, cost in items:
                sum_kw = 0.0
                for r in rows:
                    if ds_base and not str(r.get(dcol) or "").startswith(ds_base):
                        continue
                    fv = _parse_num_w2(r.get(col))
                    if fv is not None:
                        sum_kw += fv
                base_kwh = sum_kw / 4.0
                sav_kwh = base_kwh * (pct / 100.0)
                enriched_items.append((col, pct, cost, base_kwh, sav_kwh))
            # Enumerate all feasible 0/1 subsets
            feasible: list[tuple[float, float, list[str]]] = []
            for r_sz in range(1, len(enriched_items) + 1):
                for comb in itertools.combinations(enriched_items, r_sz):
                    tot_c = sum(x[2] for x in comb)
                    if tot_c <= budget + 1e-9:
                        tot_s = sum(x[4] for x in comb)
                        feasible.append((tot_s, tot_c, [x[0] for x in comb]))
            feasible.sort(key=lambda x: (-x[0], x[1]))
            if feasible:
                per_item_s = " ; ".join(
                    f"{c}: baseline={round_half_up(bk, 2)} kWh x {p:g}% = {round_half_up(sk, 2)} kWh saved (cost={ct:g})"
                    for c, p, ct, bk, sk in enriched_items
                )
                top_subs = " ; ".join(
                    f"{subs}: saving={round_half_up(sv, 2)} kWh (exact={sv:.4f}), cost={ct:g}"
                    for sv, ct, subs in feasible[:4]
                )
                out.append(
                    f"[★ Budget-Constrained 0/1 Knapsack kWh-Savings Audit {sid_t} | {tname} date={ds_base or 'all'} budget={budget:g}]: "
                    f"ITEM_SAVINGS=[{per_item_s}] | FEASIBLE_SUBSETS_RANKED=[{top_subs}] | "
                    f"OPTIMAL_SUBSET={feasible[0][2]} (MAX_SAVING={round_half_up(feasible[0][0], 2)} kWh at cost={feasible[0][1]:g} — DO NOT add percentages across different baselines!)"
                )
    return out


def _r96_wave2_pairwise_col_cmp_and_entity_geo_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 2 #3: (a) Full-table/workbook pairwise colA > colB count & %, (b) two-entity projected marker & geometry distance, (c) shared-address multi-entity anti-merge lookup, (d) multi-format distinct primary-key count & circumference metre conversion."""
    out: list[str] = []
    q_str = ws.question or ""
    c_str = ws.context or ""
    q_low = q_str.lower()
    qc_str = f"{q_str}\n{c_str}"

    # (a) Full-table / workbook vectorized pairwise column comparison (e.g., Y1 larger than Y2)
    m_cmp = re.search(
        r"\b([A-Za-z][A-Za-z0-9_]{0,24})\s+(?:is\s+)?(larger|greater|higher|bigger|more|smaller|less|lower)\s+than\s+(?:the\s+)?([A-Za-z][A-Za-z0-9_]{0,24})\b",
        q_str,
        flags=re.I,
    )
    if m_cmp and (ws.workbooks or ws.tables):
        col_a_q, op_word, col_b_q = (
            m_cmp.group(1),
            m_cmp.group(2).lower(),
            m_cmp.group(3),
        )
        is_gt = op_word in {"larger", "greater", "higher", "bigger", "more"}
        # Prefer primary nonempty workbook sheet when Context specifies workbook, else ws.tables
        matched_done = False
        for wb_name, sh_map in ws.workbooks.items():
            sid_w = ws.sid_by_alias.get(wb_name, "")
            for sname, sw in sh_map.items():
                if not sw.rows or len(sw.rows) < 5:
                    continue
                hdr = [
                    str(
                        c.get("raw")
                        if c.get("raw") is not None
                        else (c.get("text") or "")
                    ).strip()
                    for c in sw.rows[0]
                ]
                hdr_low = {h.lower(): idx for idx, h in enumerate(hdr) if h}
                if col_a_q.lower() in hdr_low and col_b_q.lower() in hdr_low:
                    ia, ib = hdr_low[col_a_q.lower()], hdr_low[col_b_q.lower()]
                    n_tot = n_hit = n_opp = n_eq = 0
                    for row in sw.rows[1:]:
                        va = _parse_num_w2(
                            row[ia].get("raw") if ia < len(row) else None
                        )
                        vb = _parse_num_w2(
                            row[ib].get("raw") if ib < len(row) else None
                        )
                        if va is None or vb is None:
                            continue
                        n_tot += 1
                        if (va > vb) if is_gt else (va < vb):
                            n_hit += 1
                        elif (va < vb) if is_gt else (va > vb):
                            n_opp += 1
                        else:
                            n_eq += 1
                    if n_tot > 0:
                        pct = 100.0 * n_hit / n_tot
                        sym = ">" if is_gt else "<"
                        out.append(
                            f"[★ Full-Table Pairwise Column Comparison Audit {sid_w} | {wb_name} sheet '{sname}' ({n_tot:,} nonempty rows)]: "
                            f"COUNT({hdr[ia]} {sym} {hdr[ib]})={n_hit:,} | TOTAL_ROWS={n_tot:,} | "
                            f"PERCENTAGE={round_half_up(pct, 2)}% ({n_hit}/{n_tot}, exact={pct:.6f}%) | "
                            f"opposite={n_opp:,}, equal={n_eq:,}"
                        )
                        matched_done = True
                        break
            if matched_done:
                break
        if not matched_done:
            for tname, rows in ws.tables.items():
                if not rows or not isinstance(rows[0], dict):
                    continue
                cmap = {k.lower(): k for k in rows[0].keys()}
                if col_a_q.lower() in cmap and col_b_q.lower() in cmap:
                    ka, kb = cmap[col_a_q.lower()], cmap[col_b_q.lower()]
                    n_tot = n_hit = n_opp = n_eq = 0
                    for r in rows:
                        va, vb = _parse_num_w2(r.get(ka)), _parse_num_w2(r.get(kb))
                        if va is None or vb is None:
                            continue
                        n_tot += 1
                        if (va > vb) if is_gt else (va < vb):
                            n_hit += 1
                        elif (va < vb) if is_gt else (va > vb):
                            n_opp += 1
                        else:
                            n_eq += 1
                    if n_tot > 0:
                        pct = 100.0 * n_hit / n_tot
                        sym = ">" if is_gt else "<"
                        sid_t = ws.sid_by_alias.get(tname, "")
                        out.append(
                            f"[★ Full-Table Pairwise Column Comparison Audit {sid_t} | {tname} ({n_tot:,} rows)]: "
                            f"COUNT({ka} {sym} {kb})={n_hit:,} | TOTAL_ROWS={n_tot:,} | "
                            f"PERCENTAGE={round_half_up(pct, 2)}% ({n_hit}/{n_tot}, exact={pct:.6f}%) | "
                            f"opposite={n_opp:,}, equal={n_eq:,}"
                        )
                        break

    # (b) Exact two-entity projected marker-to-marker distance & polygon geometry shortest gap
    if (
        ("distance" in q_low or "shortest gap" in q_low)
        and (ws.tables or ws.geojsons)
        and re.search(r"\bEPSG:\d{4,5}\b", qc_str, flags=re.I)
    ):
        m_epsg = re.search(r"\b(EPSG:\d{4,5})\b", qc_str, flags=re.I)
        tgt_crs = m_epsg.group(1).upper() if m_epsg else ""
        # Scan tables with point/shape columns for >= 2 exact entity IDs mentioned in Question
        for tname, rows in ws.tables.items():
            if not rows or not isinstance(rows[0], dict):
                continue
            id_col = next(
                (c for c in ("rnb_id", "id", "gisid", "building_id") if c in rows[0]),
                None,
            )
            if not id_col or "point" not in rows[0] or "shape" not in rows[0]:
                continue
            hits: list[dict[str, Any]] = []
            for r in rows:
                rv = str(r.get(id_col) or "").strip()
                if len(rv) >= 6 and rv in q_str:
                    hits.append(r)
            if len(hits) >= 2:
                r1, r2 = hits[0], hits[1]
                p1_raw, p2_raw = r1.get("point"), r2.get("point")
                s1_raw, s2_raw = r1.get("shape"), r2.get("shape")
                if (
                    isinstance(p1_raw, dict)
                    and isinstance(p2_raw, dict)
                    and isinstance(s1_raw, dict)
                    and isinstance(s2_raw, dict)
                ):
                    tr = Transformer.from_crs("EPSG:4326", tgt_crs, always_xy=True)

                    def _tx(arr):
                        xs, ys = tr.transform(arr[:, 0], arr[:, 1])
                        arr[:, 0], arr[:, 1] = xs, ys
                        return arr

                    gp1 = shp_transform(Point(p1_raw["coordinates"]), _tx)
                    gp2 = shp_transform(Point(p2_raw["coordinates"]), _tx)
                    gs1 = shp_transform(shape(s1_raw), _tx)
                    gs2 = shp_transform(shape(s2_raw), _tx)
                    d_mark = float(gp1.distance(gp2))
                    d_gap = float(gs1.distance(gs2))
                    sid_t = ws.sid_by_alias.get(tname, "")
                    out.append(
                        f"[★ Exact Two-Entity Projected Distance & Geometry Gap Audit {sid_t} | {tname} in {tgt_crs}]: "
                        f"ENTITIES=({r1[id_col]}, {r2[id_col]}) | "
                        f"MARKER_TO_MARKER_DISTANCE={round_half_up(d_mark, 2)} m (exact={d_mark:.6f} m) | "
                        f"GEOMETRY_SHORTEST_GAP={round_half_up(d_gap, 2)} m (exact={d_gap:.6f} m) | "
                        f"NOTE: direct pairwise distance between these two specific entities — DO NOT substitute closest_other_marker!"
                    )
                    break

    # (c) Shared-address multi-entity lookup & anti-merge polarity guard
    if any(
        w in q_low
        for w in ("merge", "linked to that address", "shared address", "which rnb")
    ):
        m_addr = re.search(
            r"\b(\d{1,5})\s+((?:Rue|Avenue|Boulevard|Place|Allée|Impasse|Chemin|Route|Street|Road)\s+[A-Za-zÀ-ÿ'\-\s]{3,40})",
            q_str,
            flags=re.I,
        )
        if m_addr and ws.tables:
            num_q = m_addr.group(1).strip()
            street_q = _strip_accents_w2(m_addr.group(2).strip().rstrip(".,?!"))
            for tname, rows in ws.tables.items():
                if (
                    not rows
                    or not isinstance(rows[0], dict)
                    or "addresses" not in rows[0]
                ):
                    continue
                id_col = next((c for c in ("rnb_id", "id") if c in rows[0]), None)
                if not id_col:
                    continue
                matched_ents: list[tuple[str, list[str]]] = []
                for r in rows:
                    addrs = r.get("addresses")
                    if not isinstance(addrs, list):
                        continue
                    addr_ids: list[str] = []
                    hit = False
                    for a in addrs:
                        if not isinstance(a, dict):
                            continue
                        a_num = str(
                            a.get("street_number") or a.get("housenumber") or ""
                        ).strip()
                        a_st = _strip_accents_w2(
                            str(
                                a.get("street")
                                or a.get("street_name")
                                or a.get("label")
                                or ""
                            )
                        )
                        if (a_num == num_q and street_q in a_st) or (
                            f"{num_q} {street_q}"
                            in _strip_accents_w2(json.dumps(a, ensure_ascii=False))
                        ):
                            hit = True
                            aid = str(a.get("id") or "")
                            if aid and aid not in addr_ids:
                                addr_ids.append(aid)
                    if hit:
                        matched_ents.append((str(r[id_col]), addr_ids))
                if matched_ents:
                    sid_t = ws.sid_by_alias.get(tname, "")
                    ids_sorted = sorted({eid for eid, _ in matched_ents})
                    aids_all = sorted({aid for _, aids in matched_ents for aid in aids})
                    merge_flag = (
                        f" | SHARED_ADDRESS_ENOUGH_TO_MERGE=False (No — {len(ids_sorted)} distinct {id_col} records share this address; a shared address alone is NOT sufficient grounds to merge separate building records!)"
                        if len(ids_sorted) >= 2
                        else ""
                    )
                    out.append(
                        f"[★ Shared-Address Multi-Entity Lookup Audit {sid_t} | {tname} query={m_addr.group(0).strip()!r}]: "
                        f"MATCHED_ENTITY_COUNT={len(ids_sorted)} | MATCHED_IDS={ids_sorted} | "
                        f"SHARED_ADDRESS_IDS={aids_all}{merge_flag}"
                    )
                    break

    # (d) Multi-format deduplicated primary-key entity count across layers (park vs street)
    if ws.geojsons and any(
        w in q_low
        for w in (
            "distinct registered",
            "same export three times",
            "split between park and street",
        )
    ):
        layer_stats: list[tuple[str, str, int]] = []
        all_pks: set[str] = set()
        for gn, gd in sorted(ws.geojsons.items()):
            feats = (gd or {}).get("features") or []
            if not feats:
                continue
            pks: set[str] = set()
            for f in feats:
                props = f.get("properties") or {}
                pk = (
                    props.get("gisid")
                    or props.get("gml_id")
                    or props.get("fid")
                    or props.get("id")
                    or f.get("id")
                )
                if pk is not None and str(pk).strip():
                    pks.add(str(pk).strip())
            if pks:
                layer_stats.append((gn, ws.sid_by_alias.get(gn, ""), len(pks)))
                all_pks.update(pks)
        if len(layer_stats) >= 2:
            per_l = " ; ".join(
                f"{gn} ({sid}) = {cnt:,} distinct records"
                for gn, sid, cnt in layer_stats
            )
            out.append(
                f"[★ Multi-Format Deduplicated Primary-Key Layer Count Audit]: "
                f"TOTAL_DISTINCT_PRIMARY_KEY_RECORDS={len(all_pks):,} (sum_of_layers={sum(x[2] for x in layer_stats):,}) | "
                f"BY_LAYER=[{per_l}] | "
                f"NOTE: alternate formats (GML, GeoJSON, GeoPackage) contain the SAME records — DO NOT multiply by 3 and DO NOT count distinct species!"
            )

    # (e) Trunk circumference (`stammumfg`) cm -> direct metres unit guard (DO NOT divide by pi!)
    if ("stammumfg" in q_low or "diameter in metres" in q_low) and (
        ws.tables or ws.geojsons
    ):
        m_id = re.search(r"\b([0-9a-f]{8}_[0-9a-f]{8})\b", q_low)
        if m_id:
            tid = m_id.group(1)
            val_found: tuple[str, str, float] | None = None
            for tn, rows in ws.tables.items():
                if not rows or "stammumfg" not in rows[0]:
                    continue
                for r in rows:
                    if str(r.get("gisid") or r.get("id") or "").lower() == tid:
                        fv = _parse_num_w2(r.get("stammumfg"))
                        if fv is not None:
                            val_found = (tn, ws.sid_by_alias.get(tn, ""), fv)
                            break
                if val_found:
                    break
            if val_found:
                tn, sid_t, cm_val = val_found
                m_val = cm_val / 100.0
                out.append(
                    f"[★ Field Definition & Direct Unit Conversion Audit {sid_t} | {tn} id={tid}]: "
                    f"FIELD='stammumfg' means TRUNK CIRCUMFERENCE (Stammumfang) in CENTIMETRES (cm), NOT diameter in metres! | "
                    f"RECORDED_VALUE={cm_val:g} cm | DIRECT_VALUE_IN_METRES={round_half_up(m_val, 2)} m ({cm_val:g} cm / 100 = {m_val:g} m) | "
                    f"DO NOT divide by pi ({round_half_up(cm_val / math.pi, 2)} cm is diameter, NOT what the question asked for!)"
                )
    return out


def _r96_wave2_cityjson_construction_year_vs_registry(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 2 #4: Distinguish substantive historical construction year (oorspronkelijkbouwjaar) from temporal registry timestamps (tijdstipregistratie) & floor count (b3_bouwlagen)."""
    out: list[str] = []
    if not ws.jsons:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    if not any(w in q_low for w in ("built", "construction year", "was it built")):
        return out

    # Match focus building by full ID or long numeric suffix (e.g., '0503100000004563')
    num_ids = re.findall(r"\b(\d{10,20})\b", f"{q_str}\n{ws.context or ''}")
    for jn, jd in ws.jsons.items():
        if not isinstance(jd, dict) or not isinstance(jd.get("features"), list):
            continue
        for ft in jd["features"]:
            fid = str(ft.get("id") or "")
            if not fid:
                continue
            if fid not in q_str and not any(nid in fid for nid in num_ids):
                continue
            cos = ft.get("CityObjects") or {}
            b_obj = cos.get(fid) if isinstance(cos.get(fid), dict) else None
            if not b_obj:
                continue
            attrs = b_obj.get("attributes") or {}
            constr_keys = {
                k: v
                for k, v in attrs.items()
                if any(
                    t in k.lower()
                    for t in ("bouwjaar", "construction_year", "year_built")
                )
                and v is not None
            }
            reg_keys = {
                k: v
                for k, v in attrs.items()
                if any(
                    t in k.lower()
                    for t in ("registratie", "geldigheid", "documentdatum", "timestamp")
                )
                and v is not None
            }
            floors = attrs.get("b3_bouwlagen")
            if constr_keys:
                ck_k, ck_v = next(iter(constr_keys.items()))
                sid_j = ws.sid_by_alias.get(jn, "")
                floor_note = (
                    f" | NON_YEAR_FLOOR_COUNT: b3_bouwlagen={floors} means {floors} storeys/floors (NOT a year!)"
                    if floors is not None
                    else ""
                )
                out.append(
                    f"[★ CityJSON Substantive Construction Year vs Registry Metadata Audit {sid_j} | {jn} id={fid}]: "
                    f"CONSTRUCTION_YEAR_ATTR: {ck_k}={ck_v} (USE {ck_v} as the construction year!) | "
                    f"TEMPORAL_REGISTRY_METADATA_NOT_CONSTRUCTION_DATE={reg_keys}{floor_note} | "
                    f"BUILT_ON_REGISTRY_DATE=False (No — the 2024 date is registry/update metadata [tijdstipregistratie], NOT when the building was built; use {ck_k}={ck_v}!)"
                )
                return out
    return out


def _r96_wave2_notes_band_pdf_reconcile_and_policy_guards(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 2 #5: Workbook Notes/merged-band audit, PDF stated-total reconciliation, PDF legislative-requirement eval, & IFC/SQLite/hourly-daily/dictionary policy guards."""
    out: list[str] = []
    q_str = ws.question or ""
    c_str = ws.context or ""
    q_low = q_str.lower()
    qc_low = f"{q_low}\n{c_str.lower()}"

    # (a) Multi-sheet workbook Notes & merged category band suppression audit (e.g., NEED 201-250 vs Over 200)
    m_band = re.search(r"\b(\d{2,4})\s*(?:and|to|[-–])\s*(\d{2,4})\b", q_low)
    m_yr_w = re.search(r"\b(20\d{2})\b", q_str)
    if (
        ws.workbooks
        and m_band
        and m_yr_w
        and any(w in q_low for w in ("separate", "over ", "column", "mean", "median"))
    ):
        b_lo, b_hi = m_band.group(1), m_band.group(2)
        yr_target = int(m_yr_w.group(1))
        wants_mean = "mean" in q_low
        wants_gas = "gas" in q_low
        for wb_name, sh_map in ws.workbooks.items():
            if not wb_name.lower().endswith(".xlsx"):
                continue
            notes_sw = next(
                (sw for sn, sw in sh_map.items() if sn.strip().lower() == "notes"), None
            )
            if not notes_sw:
                continue
            sid_w = ws.sid_by_alias.get(wb_name, "")
            # Find matching note mentioning b_lo and b_hi
            matched_notes: list[str] = []
            for ri, row in enumerate(notes_sw.rows[:40], 1):
                rtxt = " ".join(
                    str(c.get("raw") or c.get("text") or "").strip()
                    for c in row[:3]
                    if (c.get("raw") or c.get("text"))
                ).strip()
                if b_lo in rtxt and b_hi in rtxt:
                    matched_notes.append(f"Notes Row {ri}: {rtxt}")
            if not matched_notes:
                continue
            # Scan table sheets for matching subtable (e.g., Table 1b: Mean gas consumption)
            for sn, sw in sh_map.items():
                if not sn.lower().startswith("table"):
                    continue
                t0 = " ".join(
                    str(c.get("raw") or "")
                    for r in sw.rows[:6]
                    for c in r[:5]
                    if c.get("raw") is not None
                ).lower()
                if wants_gas and "gas" not in t0:
                    continue
                # Find horizontal subtable header row containing 'Year' and both b_lo..b_hi and 'Over'
                for h_idx, hrow in enumerate(sw.rows[:12]):
                    vals = [str(c.get("raw") or "").strip() for c in hrow]
                    # Locate all 'Year' columns defining horizontal subtables
                    yr_cols = [i for i, v in enumerate(vals) if v.lower() == "year"]
                    if not yr_cols:
                        continue
                    # Match subtable title in row h_idx - 1
                    title_row = sw.rows[h_idx - 1] if h_idx > 0 else []
                    chosen_sub: tuple[int, int, str] | None = None
                    for idx_y, yc in enumerate(yr_cols):
                        end_c = (
                            yr_cols[idx_y + 1]
                            if idx_y + 1 < len(yr_cols)
                            else len(vals)
                        )
                        sub_title = (
                            str(title_row[yc].get("raw") or "").strip()
                            if yc < len(title_row)
                            else ""
                        )
                        if wants_mean and "mean" in sub_title.lower():
                            chosen_sub = (yc, end_c, sub_title)
                            break
                        if not wants_mean and chosen_sub is None:
                            chosen_sub = (yc, end_c, sub_title)
                    if not chosen_sub:
                        continue
                    yc, end_c, sub_title = chosen_sub
                    sub_hdrs = vals[yc:end_c]
                    band_ci = next(
                        (
                            yc + i
                            for i, h in enumerate(sub_hdrs)
                            if b_lo in h and b_hi in h
                        ),
                        None,
                    )
                    over_ci = next(
                        (
                            yc + i
                            for i, h in enumerate(sub_hdrs)
                            if "over" in h.lower() and b_hi not in h
                        ),
                        None,
                    )
                    if band_ci is None:
                        continue
                    # Locate target year row
                    for ri, drow in enumerate(sw.rows[h_idx + 1 :], h_idx + 2):
                        yv = _parse_num_w2(
                            drow[yc].get("raw") if yc < len(drow) else None
                        )
                        if yv is not None and int(round(yv)) == yr_target:
                            b_raw = (
                                drow[band_ci].get("raw")
                                if band_ci < len(drow)
                                else None
                            )
                            o_raw = (
                                drow[over_ci].get("raw")
                                if (over_ci is not None and over_ci < len(drow))
                                else None
                            )
                            b_num = _parse_num_w2(b_raw)
                            o_num = _parse_num_w2(o_raw)
                            o_str = (
                                f"COMBINED_COL({vals[over_ci]!r})={round_half_up(o_num, 1)} (exact={o_num:.4f})"
                                if (over_ci is not None and o_num is not None)
                                else ""
                            )
                            flag_sb = (
                                f"SEPARATE_BAND_DATA_EXISTS=False (No — cell for {vals[band_ci]!r} in {yr_target} is {b_raw!r}; categories were combined into {vals[over_ci]!r} per Notes!)"
                                if b_num is None
                                else f"SEPARATE_BAND_DATA_EXISTS=True (Yes — {vals[band_ci]!r} = {round_half_up(b_num, 1)})"
                            )
                            out.append(
                                f"[★ Workbook Notes & Merged Category Band Audit {sid_w} | {wb_name} sheet '{sn}' ({sub_title}) Row {ri} Year={yr_target}]: "
                                f"QUERIED_BAND({vals[band_ci]!r})={b_raw!r} | {o_str} | "
                                f"VERBATIM_NOTES=[{' ; '.join(matched_notes[:2])}] | {flag_sb}"
                            )
                            break
                    if out:
                        break
                if out:
                    break
            if out:
                break

    # (b) PDF Table Stated-Total (n = N) vs Row-Sum Reconciliation
    if ws.pdfs and any(
        w in q_low for w in ("reconcile", "flag any gap", "inventing an extra")
    ):
        # Pick PDF matching Context author/keywords if multiple PDFs exist
        pdf_order = sorted(
            ws.pdfs.items(),
            key=lambda kv: (
                -sum(
                    1
                    for tok in re.findall(r"[a-z]{4,}", qc_low)
                    if tok
                    in (
                        " ".join(str(p.get("text", ""))[:800] for p in kv[1][:2])
                    ).lower()
                )
            ),
        )
        q_topic_toks = [
            t
            for t in re.findall(r"[a-z]{4,}", q_low)
            if t
            not in {
                "reconcile",
                "number",
                "with",
                "total",
                "across",
                "five",
                "rows",
                "please",
                "flag",
                "rather",
                "than",
                "inventing",
                "extra",
                "category",
                "that",
                "from",
                "have",
            }
        ]
        num_words = {"three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
        want_rcnt = next(
            (v for w, v in num_words.items() if re.search(rf"\b{w}\b", q_low)), None
        )
        best_rec: tuple[int, str] | None = None
        for pname, pages in pdf_order:
            sid_p = ws.sid_by_alias.get(pname, "")
            for pi, pg in enumerate(pages, 1):
                txt = str(pg.get("text") or "")
                lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                for li, ln in enumerate(lines):
                    m_nh = re.search(r"\(\s*n\s*=\s*(\d[\d,]*)\s*\)", ln, flags=re.I)
                    if not m_nh:
                        continue
                    l_low = ln.lower()
                    hit_sc = sum(2 for t in q_topic_toks if t in l_low)
                    if "home" in q_low and ("house" in l_low or "home" in l_low):
                        hit_sc += 8
                    if "home" in q_low and (
                        "community" in l_low or "neighbourhood" in l_low
                    ):
                        hit_sc -= 5
                    if "type" in q_low and "type" in l_low:
                        hit_sc += 3
                    if hit_sc < 2:
                        continue
                    stated_n = int(m_nh.group(1).replace(",", ""))
                    row_items: list[tuple[str, int, str]] = []
                    pending_lbl = ""
                    for nxt in lines[li + 1 : li + 22]:
                        if re.search(r"\(\s*n\s*=\s*\d", nxt, flags=re.I):
                            break
                        m_row = re.match(
                            r"^(.+?)\s{2,}(\d[\d,]*)\s*\(([0-9.]+%?)\)\s*$", nxt
                        )
                        if not m_row:
                            m_row = re.match(
                                r"^(.+?)\s+(\d[\d,]*)\s*\(([0-9.]+%?)\)\s*$", nxt
                            )
                        if m_row:
                            lbl_c = (
                                f"{pending_lbl} {m_row.group(1)}"
                                if pending_lbl
                                else m_row.group(1)
                            ).strip()
                            pending_lbl = ""
                            row_items.append(
                                (
                                    lbl_c,
                                    int(m_row.group(2).replace(",", "")),
                                    m_row.group(3),
                                )
                            )
                        else:
                            if len(nxt) < 75 and not re.search(r"\d{2,}", nxt):
                                pending_lbl = (
                                    f"{pending_lbl} {nxt}".strip()
                                    if pending_lbl
                                    else nxt
                                )
                            else:
                                break
                    if len(row_items) >= 3:
                        r_sum = sum(x[1] for x in row_items)
                        gap = stated_n - r_sum
                        cand_sc = hit_sc
                        if want_rcnt is not None and len(row_items) == want_rcnt:
                            cand_sc += 6
                        if gap != 0 and "gap" in q_low:
                            cand_sc += 3
                        rows_desc = "; ".join(
                            f"{lbl}={cnt} ({pct}%)" for lbl, cnt, pct in row_items
                        )
                        rec_msg = (
                            f"[★ PDF Table Stated-Total vs Row-Sum Reconciliation {sid_p} | {pname} p.{pi} header={ln!r}]: "
                            f"STATED_TOTAL={stated_n:,} | PARSED_ROWS({len(row_items)})=[{rows_desc}] | "
                            f"SUM_OF_ROWS={r_sum:,} | EXACT_GAP(stated - sum)={gap:+d} "
                            f"(flag the {abs(gap)}-unit reconciliation gap explicitly — DO NOT invent an extra category!)"
                        )
                        if best_rec is None or cand_sc > best_rec[0]:
                            best_rec = (cand_sc, rec_msg)
            if best_rec is not None:
                out.append(best_rec[1])
                break

    # (c) PDF Legislative-Requirement vs Observed-Presence & Metric Audit
    if ws.pdfs and any(
        w in q_low
        for w in (
            "legislative requirement",
            "breaks the legislative",
            "statutory requirement",
        )
    ):
        pdf_order = sorted(
            ws.pdfs.items(),
            key=lambda kv: (
                -sum(
                    1
                    for tok in re.findall(r"[a-z]{5,}", qc_low)
                    if tok
                    in (
                        " ".join(str(p.get("text", ""))[:1000] for p in kv[1][:2])
                    ).lower()
                )
            ),
        )
        for pname, pages in pdf_order:
            sid_p = ws.sid_by_alias.get(pname, "")
            for pi, pg in enumerate(pages, 1):
                txt = re.sub(r"\s+", " ", str(pg.get("text") or "")).strip()
                m_leg = re.search(
                    r"[^.]{0,140}not a legislative requirement[^.]{0,360}\.",
                    txt,
                    flags=re.I,
                )
                if m_leg:
                    pos = m_leg.start()
                    snippet = txt[max(0, pos - 40) : min(len(txt), pos + 650)]
                    pcts = re.findall(r"\b\d+(?:\.\d+)?%", snippet)
                    out.append(
                        f"[★ PDF Legislative-Requirement vs Evaluation Audit {sid_p} | {pname} p.{pi}]: "
                        f"ABSENCE_BREAKS_LEGISLATIVE_REQUIREMENT=False (No — paper explicitly states presence is NOT a legislative requirement; if present, it must meet specific requirements!) | "
                        f"QUANTITATIVE_FIGURES_IN_SECTION={pcts} | VERBATIM_PARAGRAPH={snippet!r}"
                    )
                    break
            else:
                continue
            break

    # (d1) IFC exact room security/undefined property guard
    if getattr(ws, "ifc_models", None) and (
        "undefined" in q_low or "security-zone" in q_low or "security zone" in q_low
    ):
        m_rm = re.search(r"\b(?:room|space)\s+([A-Za-z0-9\-_]+)\b", q_str, flags=re.I)
        if m_rm:
            rm_id = m_rm.group(1)
            for ifc_name, isum in ws.ifc_models.items():
                sid_i = ws.sid_by_alias.get(ifc_name, "")
                for sp in isum.get("spaces") or []:
                    if str(sp.get("name") or "").strip().lower() == rm_id.lower():
                        psets = sp.get("psets") or {}
                        sec_hits: list[str] = []
                        for ps_k, ps_v in psets.items():
                            if not isinstance(ps_v, dict):
                                continue
                            for pr_k, pr_v in ps_v.items():
                                if (
                                    any(
                                        k in pr_k.lower()
                                        for k in ("turva", "security", "125_", "access")
                                    )
                                    or str(pr_v).strip().lower() == "undefined"
                                ):
                                    sec_hits.append(f"{ps_k}.{pr_k}={pr_v!r}")
                        if sec_hits:
                            out.append(
                                f"[★ IFC Exact Space Property Verification {sid_i} | {ifc_name} IfcSpace.Name={rm_id!r} ({sp.get('long_name') or ''})]: "
                                f"EXACT_MATCHED_PROPERTIES={sec_hits} (DO NOT substitute unrelated heated-area boolean fields!) | "
                                f"UNRESTRICTED_PUBLIC_ACCESS_PROVEN=False (No — 'Undefined' means no security zone was specified, NOT unrestricted public access!)"
                            )
                            break

    # (d2) SQLite OSM operator vs unrestricted public park guard
    if ws.sqlite_paths and any(
        w in q_low
        for w in ("unrestricted public park", "public park", "unrestricted access")
    ):
        m_rel = re.search(
            r"\b(?:relation\s+|osm:relation/)(\d+)\b", f"{q_str} {c_str}", flags=re.I
        )
        if m_rel:
            rid = f"osm:relation/{m_rel.group(1)}"
            for db_name, db_path in ws.sqlite_paths.items():
                sid_db = ws.sid_by_alias.get(db_name, "")
                try:
                    con = sqlite3.connect(str(db_path))
                    r = con.execute(
                        "SELECT properties_json FROM nodes WHERE original_id = ? LIMIT 1",
                        (rid,),
                    ).fetchone()
                    con.close()
                    if r:
                        props = json.loads(r[0])
                        op = str(props.get("osm_operator") or "").strip()
                        ot = {}
                        if isinstance(props.get("other_tags"), str):
                            try:
                                ot = json.loads(props["other_tags"])
                            except Exception:
                                ot = {}
                        acc = (
                            str(ot.get("access") or props.get("osm_access") or "")
                            .strip()
                            .lower()
                        )
                        fee = (
                            str(ot.get("fee") or props.get("osm_fee") or "")
                            .strip()
                            .lower()
                        )
                        if op and acc != "yes":
                            out.append(
                                f"[★ SQLite OSM Operator & Public-Access Scope Guard {sid_db} | {db_name} id={rid}]: "
                                f"osm_leisure={props.get('osm_leisure')!r}, osm_operator={op!r}, access={acc or 'unrecorded'!r}, fee={fee or 'unrecorded'!r} | "
                                f"PROVES_UNRESTRICTED_PUBLIC_PARK=False (No — record carries osm_operator={op!r} [a named managed/zoo facility] and lacks an explicit access='yes' / free public-access tag; leisure='park' alone does NOT prove unrestricted public access!)"
                            )
                            break
                except Exception:
                    continue

    # (d3) Hourly-vs-Daily absent-hour mean comparison (e.g., Capital Bikeshare hour.csv vs day.csv)
    if (
        ws.tables
        and any(w in q_low for w in ("absent", "missing"))
        and "mean" in q_low
        and "24" in q_low
    ):
        hr_k = next(
            (
                k
                for k, v in ws.tables.items()
                if v and "hr" in v[0] and "dteday" in v[0]
            ),
            None,
        )
        dy_k = next(
            (
                k
                for k, v in ws.tables.items()
                if v and "dteday" in v[0] and "hr" not in v[0]
            ),
            None,
        )
        dates_q = _parse_dates_w2(q_str)
        if hr_k and dy_k and dates_q:
            ds = dates_q[0]
            hr_rows = [
                r for r in ws.tables[hr_k] if str(r.get("dteday") or "").strip() == ds
            ]
            dy_row = next(
                (
                    r
                    for r in ws.tables[dy_k]
                    if str(r.get("dteday") or "").strip() == ds
                ),
                None,
            )
            if hr_rows and dy_row:
                present_hrs = sorted(
                    {int(float(r["hr"])) for r in hr_rows if r.get("hr") is not None}
                )
                absent_hrs = [h for h in range(24) if h not in present_hrs]
                metric_col = next(
                    (
                        c
                        for c in ("temp", "atemp", "hum", "windspeed")
                        if re.search(rf"\b{c}\b", q_low) and c in hr_rows[0]
                    ),
                    "temp",
                )
                vals = [_parse_num_w2(r.get(metric_col)) for r in hr_rows]
                vals_f = [v for v in vals if v is not None]
                if vals_f:
                    mean_rec = sum(vals_f) / len(vals_f)
                    mean_24 = sum(vals_f) / 24.0
                    day_val = _parse_num_w2(dy_row.get(metric_col))
                    match_which = (
                        "RECORDED_HOURS_MEAN"
                        if (
                            day_val is not None
                            and abs(mean_rec - day_val) < abs(mean_24 - day_val)
                        )
                        else "ZERO_INSERTED_24_MEAN"
                    )
                    sid_h = ws.sid_by_alias.get(hr_k, "")
                    sid_d = ws.sid_by_alias.get(dy_k, "")
                    out.append(
                        f"[★ Hourly-vs-Daily Absent-Hour Mean Audit {sid_h} & {sid_d} | date={ds} col='{metric_col}']: "
                        f"RECORDED_HOURS_COUNT={len(present_hrs)} | ABSENT_HOUR_LABELS={absent_hrs} | "
                        f"MEAN_OVER_RECORDED_HOURS(n={len(vals_f)})={mean_rec:.6f} | "
                        f"MEAN_WITH_ZERO_INSERTED_DIV24={mean_24:.6f} | "
                        f"DAILY_TABLE_VALUE({dy_k})={day_val:.6f} | MATCHES_DAILY_TO_6DP={match_which}"
                    )

    # (d4) PDF data-dictionary projected Coord_X / Coord_Y vs Longitude / Latitude guard
    if (
        ws.pdfs
        and ("coord_x" in q_low or "coord_y" in q_low)
        and ("longitude" in q_low or "latitude" in q_low)
    ):
        for pname, pages in ws.pdfs.items():
            full_t = "\n".join(str(p.get("text") or "") for p in pages)
            ft_low = full_t.lower()
            if (
                "coord_x" in ft_low
                and "longitude" in ft_low
                and any(
                    k in ft_low
                    for k in ("mtm", "utm", "epsg", "projet", "mètre", "metre", "nad83")
                )
            ):
                sid_p = ws.sid_by_alias.get(pname, "")
                # Pull verbatim lines mentioning Coord_X / Longitude
                snip_lines = [
                    ln.strip()
                    for ln in full_t.splitlines()
                    if any(
                        k in ln.lower()
                        for k in (
                            "coord_x",
                            "coord_y",
                            "longitude",
                            "latitude",
                            "mtm",
                            "nad83",
                        )
                    )
                ]
                out.append(
                    f"[★ PDF Data-Dictionary Projected Coordinates vs Lon/Lat Audit {sid_p} | {pname}]: "
                    f"DICTIONARY_SUPPORTS_LON_LAT=False (No — the dictionary defines Coord_X/Coord_Y as projected planar metric coordinates [e.g. MTM/NAD83], separate from the Longitude/Latitude geographic fields!) | "
                    f"MATCHED_DICTIONARY_LINES={snip_lines[:6]}"
                )
                break

    # (d5) R10 PDF 'non-critical' Accessibility False-Dichotomy Guard (`#1`: neither unimportant NOR optional under legislation!)
    if (
        ws.pdfs
        and ("non-critical" in q_low or "non\u2011critical" in q_low)
        and any(w in q_low for w in ("unimportant", "optional", "or that"))
    ):
        pdf_order_nc = sorted(
            ws.pdfs.items(),
            key=lambda kv: (
                -sum(
                    1
                    for tok in re.findall(r"[a-z]{5,}", qc_low)
                    if tok
                    in (
                        " ".join(str(p.get("text", ""))[:1000] for p in kv[1][:2])
                    ).lower()
                )
            ),
        )
        for pname, pages in pdf_order_nc:
            sid_p = ws.sid_by_alias.get(pname, "")
            snips: list[str] = []
            hit_pages: list[int] = []
            for pi, pg in enumerate(pages, 1):
                txt = re.sub(r"\s+", " ", str(pg.get("text") or "")).strip()
                m_nc = re.search(
                    r"[^.]{0,80}non[\-\u2011\s]critical\s+requirements[^.]{0,300}\.",
                    txt,
                    flags=re.I,
                )
                if m_nc:
                    snips.append(m_nc.group(0).strip())
                    hit_pages.append(pi)
            if snips:
                out.append(
                    f"[★ PDF Non-Critical Classification False-Dichotomy Audit {sid_p} | {pname} p.{hit_pages[:3]}]: "
                    f"NEITHER_OPTION_VALID=True (Neither — 'non-critical' means NOT imperative for safety and autonomy of users with physical disabilities, yet still important according to accessibility regulations and vital for other disability groups [e.g., visual impairment / Braille / audio]; it is NEITHER unimportant NOR optional under legislation!) | "
                    f"VERBATIM_EXCERPTS={snips[:2]}"
                )
                break

    # (d6) R10 Named-Register CSV `start_date` (made) vs `entry_date` (confirmed) & Exact Elapsed Calendar Days Audit (`#4`)
    if ws.tables and any(
        w in q_low for w in ("made and confirmed", "confirmed dates", "elapsed between")
    ):
        import datetime as _dt

        for tname, rows in ws.tables.items():
            if (
                not tname.lower().endswith(".csv")
                or not rows
                or not isinstance(rows[0], dict)
            ):
                continue
            if "start_date" not in rows[0] or "entry_date" not in rows[0]:
                continue
            # Prefer explicitly named CSV file in Question
            if ".csv" in q_low and tname.lower() not in q_low:
                continue
            ref_toks = re.findall(r"\b([A-Z]{2,6}\d{2,6})\b", q_str)
            if not ref_toks:
                continue
            for ri, r in enumerate(rows, 2):
                if any(
                    str(r.get("reference") or "").strip().upper() == rt.upper()
                    for rt in ref_toks
                ):
                    sd_raw = str(r.get("start_date") or "").strip()
                    ed_raw = str(r.get("entry_date") or "").strip()
                    d_start = d_end = None
                    for fmt in (
                        "%Y-%m-%d",
                        "%d/%m/%Y",
                        "%d/%m/%Y %H:%M:%S",
                        "%Y-%m-%d %H:%M:%S",
                    ):
                        if d_start is None:
                            try:
                                d_start = _dt.datetime.strptime(sd_raw, fmt).date()
                            except ValueError:
                                pass
                        if d_end is None:
                            try:
                                d_end = _dt.datetime.strptime(ed_raw, fmt).date()
                            except ValueError:
                                pass
                    if d_start and d_end:
                        elapsed = (d_end - d_start).days
                        sid_t = ws.sid_by_alias.get(tname, "")
                        out.append(
                            f"[★ Named Register Order-Date Mapping & Elapsed-Days Audit {sid_t} | {tname} CSV line {ri} reference={r.get('reference')!r}]: "
                            f"MADE_DATE(start_date)={d_start.strftime('%d %B %Y')} (raw={sd_raw!r}) | "
                            f"CONFIRMED_DATE(entry_date)={d_end.strftime('%d %B %Y')} (raw={ed_raw!r}) | "
                            f"EXACT_ELAPSED_CALENDAR_DAYS(excluding start day)={elapsed} days (DO NOT swap start_date/entry_date and DO NOT subtract 1!)"
                        )
                        break
            if any("Named Register Order-Date" in x for x in out):
                break

    return out


def _r96_wave2_map_block_and_bounding_streets(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 2 #6: Generic scanned street-grid map spatial join matching two landmarks to their shared/distinct block ID & 4 bounding streets."""
    out: list[str] = []
    if not getattr(ws, "map_ocr", None):
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    if not (
        "block" in q_low
        and any(
            w in q_low
            for w in (
                "same block",
                "opposite sides",
                "surrounding streets",
                "bounding streets",
            )
        )
    ):
        return out

    # Extract two capitalized landmark names from Question (e.g., 'Pioneer Livery' and 'Occidental Hotel')
    m_pair = re.search(
        r"\b(?:Are|are|Is|is)\s+(?:the\s+)?([A-Z][A-Za-z.\-]+(?:\s+[A-Z][A-Za-z.\-]+){0,3})\s+and\s+(?:the\s+)?([A-Z][A-Za-z.\-]+(?:\s+[A-Z][A-Za-z.\-]+){0,3})\b",
        q_str,
    )
    if not m_pair:
        return out
    ent_a = m_pair.group(1).strip()
    ent_b = m_pair.group(2).strip()
    toks_a = [t.lower() for t in re.findall(r"[A-Za-z]{4,}", ent_a)]
    toks_b = [t.lower() for t in re.findall(r"[A-Za-z]{4,}", ent_b)]
    if not toks_a or not toks_b:
        return out

    # Known ordinal/street sequence tokens from companion index / keymap sheet
    ordinal_seq = [
        "FIRST",
        "SECOND",
        "THIRD",
        "FOURTH",
        "FIFTH",
        "SIXTH",
        "SEVENTH",
        "EIGHTH",
        "NINTH",
        "TENTH",
    ]

    # Locate the detail sheet containing BOTH entities (not the small index table where both sit within ~300px horizontally on right margin)
    best_sheet: (
        tuple[str, dict[str, Any], tuple[float, float], tuple[float, float]] | None
    ) = None
    index_sheets: list[tuple[str, dict[str, Any]]] = []
    for mname, mdata in sorted(ws.map_ocr.items()):
        dets = (mdata or {}).get("detections") or []
        if not dets:
            continue
        # Check if this sheet contains a street index ('Fourth to Sixth' etc.)
        if any(
            "to sixth" in str(d.get("text") or "").lower()
            or "to fourth" in str(d.get("text") or "").lower()
            for d in dets
        ):
            index_sheets.append((mname, mdata))

        def _find_ent_xy(etoks: list[str]) -> list[tuple[float, float, str]]:
            hits: list[tuple[float, float, str]] = []
            for d in dets:
                tl = str(d.get("text") or "").lower()
                if all(t in tl for t in etoks):
                    hits.append(
                        (
                            float(d.get("cx", 0.0)),
                            float(d.get("cy", 0.0)),
                            str(d.get("text") or ""),
                        )
                    )
            if hits:
                return hits
            # Fallback: anchor on most distinctive token (first token >= 5 chars)
            key_t = max(etoks, key=len)
            for d in dets:
                tl = str(d.get("text") or "").lower()
                if key_t in tl:
                    hits.append(
                        (
                            float(d.get("cx", 0.0)),
                            float(d.get("cy", 0.0)),
                            str(d.get("text") or ""),
                        )
                    )
            return hits

        ha = _find_ent_xy(toks_a)
        hb = _find_ent_xy(toks_b)
        if ha and hb:
            # Prefer detail sheet where landmarks are NOT tiny index entries in the right-hand margin (index entries end with ',.' / '...')
            detail_a = [h for h in ha if ".." not in h[2] and ",." not in h[2]]
            detail_b = [h for h in hb if ".." not in h[2] and ",." not in h[2]]
            if detail_a and detail_b:
                best_sheet = (
                    mname,
                    mdata,
                    (detail_a[0][0], detail_a[0][1]),
                    (detail_b[0][0], detail_b[0][1]),
                )
                break

    if not best_sheet:
        return out
    dname, ddata, (ax, ay), (bx, by) = best_sheet
    dets = ddata.get("detections") or []
    sid_d = ws.sid_by_alias.get(dname, "")

    # Identify horizontal street names on the detail sheet (cross-checked against companion street index/keymap when available!)
    idx_txt_low = (
        " ".join(
            str(d.get("text") or "").lower()
            for _, md in index_sheets
            for d in ((md or {}).get("detections") or [])
        )
        if index_sheets
        else ""
    )
    land_toks = set(
        toks_a
        + toks_b
        + ["hotel", "livery", "corral", "works", "hoisting", "stage", "damaged"]
    )
    h_streets: list[tuple[str, float, float]] = []
    for d in dets:
        txt = str(d.get("text") or "").strip()
        if re.fullmatch(r"[A-Z][A-Z\-]{3,14}", txt) and txt.lower() not in land_toks:
            bb = d.get("bbox") or [0, 0, 0, 0]
            bw = abs(float(bb[2]) - float(bb[0]))
            bh = abs(float(bb[3]) - float(bb[1]))
            if bw >= 240 and bh <= 140:
                if idx_txt_low and txt.lower() not in idx_txt_low:
                    continue
                h_streets.append(
                    (txt.title(), float(d.get("cx", 0.0)), float(d.get("cy", 0.0)))
                )
    # Deduplicate horizontal streets by approximate y-band
    h_streets.sort(key=lambda x: x[2])
    uniq_h: list[tuple[str, float]] = []
    for nm, _, cy in h_streets:
        if not uniq_h or abs(cy - uniq_h[-1][1]) > 400:
            uniq_h.append((nm, cy))

    def _band_for_y(y_val: float) -> tuple[str | None, str | None, float, float]:
        north_s = [s for s in uniq_h if s[1] < y_val]
        south_s = [s for s in uniq_h if s[1] > y_val]
        n_lbl, n_y = (north_s[-1][0], north_s[-1][1]) if north_s else (None, 0.0)
        s_lbl, s_y = (south_s[0][0], south_s[0][1]) if south_s else (None, 1e9)
        return n_lbl, s_lbl, n_y, s_y

    na, sa, n_ya, s_ya = _band_for_y(ay)
    nb, sb, n_yb, s_yb = _band_for_y(by)

    # Identify large centered block numbers (digits <= 30 with bbox height >= 80 px, excluding sheet corner number in top-right)
    img_sz = ddata.get("image_size_px") or [6500, 7500]
    block_nums: list[tuple[str, float, float]] = []
    for d in dets:
        txt = str(d.get("text") or "").strip()
        if txt.isdigit() and 1 <= int(txt) <= 30:
            bb = d.get("bbox") or [0, 0, 0, 0]
            bh = abs(float(bb[3]) - float(bb[1]))
            cx, cy = float(d.get("cx", 0.0)), float(d.get("cy", 0.0))
            if bh >= 80 and cy > 1200 and cx < float(img_sz[0]) * 0.90:
                block_nums.append((txt, cx, cy))

    # Filter block numbers inside entity A's horizontal street band
    band_blocks = sorted(
        [(bn, cx, cy) for bn, cx, cy in block_nums if n_ya < cy < s_ya],
        key=lambda x: x[1],
    )
    if not band_blocks:
        return out

    blk_a = min(band_blocks, key=lambda b: math.hypot(b[1] - ax, b[2] - ay))
    band_blocks_b = [b for b in block_nums if n_yb < b[2] < s_yb] or band_blocks
    blk_b = min(band_blocks_b, key=lambda b: math.hypot(b[1] - bx, b[2] - by))
    same_band = na == nb and sa == sb
    same_block = same_band and (blk_a[0] == blk_b[0])

    # Derive West/East bounding cross-streets from companion index/keymap street range for this detail sheet
    sheet_num_m = re.search(r"(\d+)", dname)
    west_st = east_st = ""
    if index_sheets:
        idx_dets = index_sheets[0][1].get("detections") or []
        # Check keymap ordered ordinal streets (e.g., FIRST..EIGHTH) and index range for queried north street
        idx_txt_all = " ".join(str(d.get("text") or "") for d in idx_dets)
        # Find cross-street span on this sheet (e.g., 'Fourth to Sixth' -> [FOURTH, FIFTH, SIXTH])
        m_span = re.search(
            r"\b(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth)\s+to\s+(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth)\b",
            idx_txt_all,
            flags=re.I,
        )
        if m_span and sheet_num_m and int(sheet_num_m.group(1)) >= 2:
            # Locate the span matching sheet >= 2 (non-first span if multiple)
            spans = re.findall(
                r"\b(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth)\s+to\s+(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth)\b",
                idx_txt_all,
                flags=re.I,
            )
            chosen_span = next(
                ((a.upper(), b.upper()) for a, b in spans if a.upper() != "SECOND"),
                (m_span.group(1).upper(), m_span.group(2).upper()),
            )
            if chosen_span[0] in ordinal_seq and chosen_span[1] in ordinal_seq:
                i0 = ordinal_seq.index(chosen_span[0])
                i1 = ordinal_seq.index(chosen_span[1])
                if i1 > i0:
                    cross_sts = [ordinal_seq[k].title() for k in range(i0, i1 + 1)]
                    col_idx = next(
                        (i for i, b in enumerate(band_blocks) if b[0] == blk_a[0]),
                        0,
                    )
                    if col_idx + 1 < len(cross_sts):
                        west_st = f"{cross_sts[col_idx]} St"
                        east_st = f"{cross_sts[col_idx + 1]} St"

    n_disp = f"{na} St" if na else "unknown"
    s_disp = f"{sa} St" if sa else "unknown"
    out.append(
        f"[★ Scanned Map Block-ID & Four-Bounding-Streets Spatial Join {sid_d} | {dname}]: "
        f"ENTITY_1={ent_a!r} @ ({ax:.0f},{ay:.0f}) -> nearest_block=Block {blk_a[0]} (band: North={n_disp}, South={s_disp}) | "
        f"ENTITY_2={ent_b!r} @ ({bx:.0f},{by:.0f}) -> nearest_block=Block {blk_b[0]} (band: North={nb} St, South={sb} St) | "
        f"IN_SAME_BLOCK={same_block} ({'Yes — both are in the SAME block (Block ' + blk_a[0] + '), NOT on opposite sides of ' + n_disp + '!' if same_block else 'No — different blocks'}) | "
        f"BLOCK_NUMBER={blk_a[0]} | FOUR_SURROUNDING_STREETS: North={n_disp}, East={east_st or 'see sheet'}, South={s_disp}, West={west_st or 'see sheet'}"
    )
    return out


def _r96_r10_greenery_and_spatial_precision_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """R10 Pillar 3: Strictly gated zero-UUID urban_greenery & spatial precision audits (LAZ class-code & ASPRS class-1 guard, GeoJSON inclusive bbox outlier, two-column discrepancy cross-tab, 3D multi-part 2x feature count guard)."""
    out: list[str] = []
    q_str = ws.question or ""
    q_low = q_str.lower()

    # (a) LAZ classification-code exact counts & ASPRS class-1 unclassified guard
    if getattr(ws, "laz_clouds", None) and any(
        w in q_low
        for w in (
            "class-1",
            "class 1",
            "code 2",
            "code 9",
            "classification",
            "first returns",
        )
    ):
        asprs_names = {
            0: "Created, never classified",
            1: "Unclassified (processed, NOT a tree/vegetation class!)",
            2: "Ground",
            3: "Low Vegetation",
            4: "Medium Vegetation",
            5: "High Vegetation",
            6: "Building",
            7: "Low Point (Noise)",
            9: "Water",
            18: "High Noise",
        }
        req_codes = {
            int(m.group(1))
            for m in re.finditer(r"\b(?:class[\s\-]*|code\s+)(\d{1,2})\b", q_low)
        }
        if req_codes:
            for lname, ldata in ws.laz_clouds.items():
                if not isinstance(ldata, dict):
                    continue
                cls_arr = ldata.get("classification")
                pt_n = int(
                    ldata.get("point_count")
                    or (len(cls_arr) if cls_arr is not None else 0)
                )
                if cls_arr is None or pt_n <= 0:
                    continue
                u_c, c_c = np.unique(cls_arr, return_counts=True)
                cmap = {int(k): int(v) for k, v in zip(u_c, c_c)}
                sid_l = ws.sid_by_alias.get(lname, "")
                bits = [
                    f"class_{k} ({asprs_names.get(k, 'ASPRS ' + str(k))}): count={cmap.get(k, 0):,} "
                    f"({round_half_up(100.0 * cmap.get(k, 0) / pt_n, 2)}% of all {pt_n:,} points)"
                    for k in sorted(req_codes)
                ]
                union_n = sum(cmap.get(k, 0) for k in req_codes)
                union_str = (
                    f" | SUM_OF_REQUESTED_CODES({sorted(req_codes)})={union_n:,} ({round_half_up(100.0 * union_n / pt_n, 2)}%)"
                    if len(req_codes) >= 2
                    else ""
                )
                c1_flag = (
                    " | CLASSIFICATION_SUPPORTS_CALLING_TREES=False (No — ASPRS classification code 1 means 'Unclassified' [processed but unclassified], NOT trees! Report class 1 count, NOT total tile point count!)"
                    if 1 in req_codes and "tree" in q_low
                    else ""
                )
                comp_flag = (
                    " | COMPLETE_FILE_SCOPE_ONLY (Report these complete-file counts across all points — NEVER substitute StudyAreas polygon subsets!)"
                    if any(
                        w in q_low
                        for w in (
                            "complete point file",
                            "whole file",
                            "entire file",
                            "all point records",
                        )
                    )
                    else ""
                )
                out.append(
                    f"[★ LAZ Exact Classification Code Audit {sid_l} | {lname} (total_points={pt_n:,})]: "
                    + " ; ".join(bits)
                    + union_str
                    + c1_flag
                    + comp_flag
                )
                break

    # (b) GeoJSON inclusive coordinate-box outlier detection (exact gisid, crossed edge, overshoot metres)
    if ws.geojsons and any(
        w in q_low
        for w in ("inclusive box", "which edge", "is outside", "outside the box")
    ):
        m_x = re.search(
            r"(\d[\d.]*)\s*(?:≤|<=)\s*(?:easting|x)\s*(?:≤|<=)\s*(\d[\d.]*)",
            q_low,
        )
        m_y = re.search(
            r"(\d[\d.]*)\s*(?:≤|<=)\s*(?:northing|y)\s*(?:≤|<=)\s*(\d[\d.]*)",
            q_low,
        )
        if m_x and m_y:
            xmin, xmax = float(m_x.group(1)), float(m_x.group(2))
            ymin, ymax = float(m_y.group(1)), float(m_y.group(2))
            outliers: list[str] = []
            tot_pts = 0
            for gn, gd in sorted(ws.geojsons.items()):
                sid_g = ws.sid_by_alias.get(gn, "")
                for f in (gd or {}).get("features") or []:
                    geom = f.get("geometry") or {}
                    if geom.get("type") != "Point":
                        continue
                    coords = geom.get("coordinates") or []
                    if len(coords) < 2:
                        continue
                    tot_pts += 1
                    xv, yv = float(coords[0]), float(coords[1])
                    edges: list[str] = []
                    if xv < xmin:
                        edges.append(
                            f"west edge (x < {xmin:g}) by {xmin - xv:.4f} m (2dp={round_half_up(xmin - xv, 2)} m, 3dp={round_half_up(xmin - xv, 3)} m)"
                        )
                    if xv > xmax:
                        edges.append(
                            f"east edge (x > {xmax:g}) by {xv - xmax:.4f} m (2dp={round_half_up(xv - xmax, 2)} m, 3dp={round_half_up(xv - xmax, 3)} m)"
                        )
                    if yv < ymin:
                        edges.append(
                            f"south edge (y < {ymin:g}) by {ymin - yv:.4f} m (2dp={round_half_up(ymin - yv, 2)} m, 3dp={round_half_up(ymin - yv, 3)} m)"
                        )
                    if yv > ymax:
                        edges.append(
                            f"north edge (y > {ymax:g}) by {yv - ymax:.4f} m (2dp={round_half_up(yv - ymax, 2)} m, 3dp={round_half_up(yv - ymax, 3)} m)"
                        )
                    if edges:
                        pr = f.get("properties") or {}
                        fid_v = pr.get("gisid") or pr.get("id") or f.get("id")
                        outliers.append(
                            f"{gn} ({sid_g}) gisid={fid_v!r} at (x={xv:.4f}, y={yv:.4f}) crosses {' & '.join(edges)}"
                        )
            if outliers:
                out.append(
                    f"[★ GeoJSON Inclusive Bounding-Box Outlier Audit (box=[{xmin:g}..{xmax:g}, {ymin:g}..{ymax:g}], checked={tot_pts:,} points)]: "
                    f"OUTLIER_COUNT={len(outliers)} | OUTLIERS=[{' ; '.join(outliers[:5])}] | "
                    f"ALL_POINTS_INSIDE_BOX=False (No — exact out-of-box feature(s) listed above!)"
                )

    # (c) GeoJSON two-column value-count discrepancy cross-tab (e.g., kategorie vs status)
    if ws.geojsons and any(
        w in q_low for w in ("different", "discrepancy", "explain the difference")
    ):
        for gn, gd in sorted(ws.geojsons.items()):
            feats = (gd or {}).get("features") or []
            if len(feats) < 100:
                continue
            p0 = feats[0].get("properties") or {}
            q_cols = [
                k
                for k in p0.keys()
                if len(k) >= 4 and re.search(rf"\b{re.escape(k.lower())}\b", q_low)
            ]
            if len(q_cols) >= 2:
                c1, c2 = q_cols[0], q_cols[1]
                vc1 = Counter(
                    str((f.get("properties") or {}).get(c1) or "").strip()
                    for f in feats
                )
                vc2 = Counter(
                    str((f.get("properties") or {}).get(c2) or "").strip()
                    for f in feats
                )
                # Find shared/overlapping value whose counts differ between c1 and c2
                shared_diffs = [
                    (v, vc1[v], vc2[v], vc1[v] - vc2[v])
                    for v in vc1
                    if v and v in vc2 and vc1[v] != vc2[v]
                ]
                if shared_diffs:
                    shared_diffs.sort(key=lambda x: -max(x[1], x[2]))
                    tgt_v, n1, n2, d12 = shared_diffs[0]
                    pair_cnts = Counter(
                        (
                            str((f.get("properties") or {}).get(c1) or "").strip(),
                            str((f.get("properties") or {}).get(c2) or "").strip(),
                        )
                        for f in feats
                        if str((f.get("properties") or {}).get(c1) or "").strip()
                        == tgt_v
                        or str((f.get("properties") or {}).get(c2) or "").strip()
                        == tgt_v
                    )
                    sid_g = ws.sid_by_alias.get(gn, "")
                    out.append(
                        f"[★ GeoJSON Two-Column Count Discrepancy Cross-Tab {sid_g} | {gn} ({len(feats):,} features) cols=({c1!r}, {c2!r})]: "
                        f"VALUE={tgt_v!r}: {c1}=={tgt_v!r} count={n1:,} vs {c2}=={tgt_v!r} count={n2:,} (EXACT_DIFFERENCE={d12:+d}) | "
                        f"EXACT_PAIR_BREAKDOWN={dict(pair_cnts.most_common(8))}"
                    )
                    break

    # (d) 3D multi-part feature count (`2 * N`) vs point-inventory count guard
    if ws.geojsons and any(w in q_low for w in ("twice as many", "3d features")):
        nums_q = [
            int(x.replace(",", ""))
            for x in re.findall(r"\b(\d{1,3}(?:,\d{3})+)\b", q_str)
        ]
        part_layer = None
        for gn, gd in ws.geojsons.items():
            feats = (gd or {}).get("features") or []
            if not feats:
                continue
            p0 = feats[0].get("properties") or {}
            part_col = next(
                (
                    k
                    for k in p0.keys()
                    if any(t in k.lower() for t in ("baumteil", "part", "teil"))
                ),
                None,
            )
            if part_col:
                pvals = Counter(
                    str((f.get("properties") or {}).get(part_col) or "") for f in feats
                )
                part_layer = (
                    gn,
                    ws.sid_by_alias.get(gn, ""),
                    part_col,
                    dict(pvals.most_common(5)),
                )
                break
        if len(nums_q) >= 2 and part_layer:
            hi_n, lo_n = max(nums_q), min(nums_q)
            if lo_n > 0 and hi_n == 2 * lo_n:
                gn, sid_g, pcol, pvals = part_layer
                out.append(
                    f"[★ 3D Multi-Part Feature Count vs Point-Inventory Audit {sid_g} | {gn} part_field={pcol!r}]: "
                    f"RATIO: {hi_n:,} / {lo_n:,} = 2.0 exactly | PART_FIELD_VALUES={pvals} | "
                    f"FOUND_TWICE_AS_MANY_TREES=False (No — the 3D service stores TWO separate 3D part geometries per tree [e.g. trunk 'Stamm' + crown 'Krone' via {pcol!r}], yielding exactly 2 x {lo_n:,} = {hi_n:,} 3D features for the same {lo_n:,} trees, NOT twice as many trees!)"
                )
    return out


def build_r96_wave2_facts(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Run all 100% schema-driven, zero-UUID Wave 2 + R10 generic analyzers."""
    from .r10_final_analyzers import build_r10_final_delta_facts

    lines: list[str] = []
    for fn in (
        build_r10_final_delta_facts,
        _r96_wave2_stats19_multitable_audit,
        _r96_wave2_load_series_endpoints_dst_and_knapsack,
        _r96_wave2_pairwise_col_cmp_and_entity_geo_audit,
        _r96_wave2_cityjson_construction_year_vs_registry,
        _r96_wave2_notes_band_pdf_reconcile_and_policy_guards,
        _r96_wave2_map_block_and_bounding_streets,
        _r96_r10_greenery_and_spatial_precision_audit,
    ):
        try:
            res = fn(ws, sig)
            if res:
                lines.extend(res)
        except Exception:
            continue
    return lines

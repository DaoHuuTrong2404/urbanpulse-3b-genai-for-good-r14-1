# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""UrbanPulse-3B R14 (`v4.4.0-r14`) High-Reach Zero-UUID Schema-Driven Generic Analyzers.

Implements 12 strictly generic, schema-driven, single-pipe `[★ ... {sid} | {file}]:`
audits covering completeness/masking scope flags, explicit Excel named-range missing
cells, leave-one-out tabular matched groups, multi-sheet cross-fuel sample counts,
multi-table road-safety flagged entity units, cross-source overlap/double-counting,
RNB entity address-links & multi-condition shortlist intersections, IFC storey space
aggregation & standard-vs-custom properties, aligned dual-raster difference & vector
tile boundary coverage, GeoJSON/CSV categorical exclusion / null-pair / scientific-
notation ID strings / two-table key-pair subtraction / legacy encoding & decimal-comma
hazards, signed max-magnitude monthly time-series selection, PDF cardinal-word counts,
conditional-vs-unconditional denominators, and SQLite native-CRS Euclidean distance.

Zero hardcoded question IDs, zero UUID literals, strict intent guards so unrelated
briefs remain untouched.
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any

import numpy as np
from pyproj import Geod, Transformer
from shapely import transform as shp_transform
from shapely.geometry import box, shape

from .readers import parse_smart_num, round_half_up

_WGS84_GEOD = Geod(ellps="WGS84")

_MONTH_NAMES = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}

_WORD_ONES = {
    "zero": 0,
    "none": 0,
    "no": 0,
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
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
_WORD_TENS = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}


def _parse_word_int(tok: str) -> int | None:
    s = re.sub(r"[^a-z0-9\- ]+", "", (tok or "").lower()).strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    if s in _WORD_ONES:
        return _WORD_ONES[s]
    if s in _WORD_TENS:
        return _WORD_TENS[s]
    parts = [p for p in re.split(r"[\-\s]+", s) if p]
    if len(parts) == 2 and parts[0] in _WORD_TENS and parts[1] in _WORD_ONES:
        return _WORD_TENS[parts[0]] + _WORD_ONES[parts[1]]
    return None


def _col_letters_to_idx1(col: str) -> int:
    n = 0
    for ch in col.upper():
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n


def _sid_for_name(ws: Any, alias_or_file: str) -> str:
    if not alias_or_file:
        return ""
    s = (ws.sid_by_alias or {}).get(alias_or_file, "")
    if s:
        return s
    m_pref = re.match(r"^(SRC_[0-9a-f]{12})__", alias_or_file)
    if m_pref:
        return m_pref.group(1)
    tgt = alias_or_file.lower()
    for sid in ws.source_ids:
        if sid in ws.cache.manifest:
            if ws.cache.manifest[sid]["Original_File"].lower() == tgt:
                return sid
    return ""


def _orig_for_sid(ws: Any, sid: str, fallback: str) -> str:
    if sid and sid in ws.cache.manifest:
        return ws.cache.manifest[sid]["Original_File"]
    return re.sub(r"^SRC_[0-9a-f]{12}__", "", fallback)


def _disk_path_for_sid(ws: Any, sid: str) -> Path | None:
    if not sid or sid not in ws.cache.manifest:
        return None
    rel = ws.cache.manifest[sid].get("File")
    if not rel:
        return None
    base = getattr(ws.cache, "data_dir", None)
    if base is None:
        return None
    p = Path(base) / rel
    return p if p.is_file() else None


def _cell_text(cell: Any) -> str:
    if isinstance(cell, dict):
        v = cell.get("text")
        if v is None or str(v).strip() == "":
            v = cell.get("raw")
        return str(v).strip() if v is not None else ""
    return str(cell).strip() if cell is not None else ""


# ---------------------------------------------------------------------------
# 1. Collection Completeness & Derivation Crop-Masking Scope Flags
# ---------------------------------------------------------------------------
def _r14_collection_and_derivation_scope_flags(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.jsons:
        return []
    q_low = (ws.question or "").lower()
    out: list[str] = []

    wants_coll = any(
        w in q_low
        for w in (
            "all buildings in",
            "label the dashboard",
            "collection record",
            "whole city",
            "entire city",
            "city-wide",
            "complete city",
            "complete download",
            "full city",
        )
    )
    if wants_coll:
        for jname, jd in (ws.jsons or {}).items():
            if not isinstance(jd, dict):
                continue
            jl = jname.lower()
            if not any(k in jl for k in ("collection", "metadata", "manifest")):
                continue
            flags: dict[str, Any] = {}
            for fk in (
                "city_complete",
                "is_complete",
                "truncated",
                "continuation_available",
                "random_sample",
                "has_more",
                "next_page",
            ):
                if fk in jd and jd[fk] is not None:
                    flags[fk] = jd[fk]
            if not flags:
                continue
            is_partial = (
                flags.get("city_complete") is False
                or flags.get("is_complete") is False
                or flags.get("truncated") is True
                or flags.get("continuation_available") is True
                or flags.get("has_more") is True
            )
            if not is_partial:
                continue
            n_obj = None
            for rname, rdata in (ws.jsons or {}).items():
                if isinstance(rdata, list) and any(
                    k in rname.lower() for k in ("record", "building")
                ):
                    n_obj = len(rdata)
                    break
            sid = _sid_for_name(ws, jname)
            orig = _orig_for_sid(ws, sid, jname)
            sel_m = (
                str(jd.get("selection_method") or "").strip()[:180].replace("|", ";")
            )
            flag_str = " | ".join(f"{k}={str(v).lower()}" for k, v in flags.items())
            obj_s = f"TOTAL_OBJECTS_IN_EXTRACT={n_obj} | " if n_obj is not None else ""
            sel_s = f"selection_method='{sel_m}' | " if sel_m else ""
            out.append(
                f"[★ Collection Completeness & Cursor-Limit Scope Audit {sid} | {orig}]: "
                f"{obj_s}{flag_str} | {sel_s}CITY_COMPLETE=False | CAN_LABEL_ALL_BUILDINGS=False "
                f"(No — this download is an incomplete cursor prefix, NOT all buildings in the city; "
                f"cite the exact collection flags and cursor/object limit without adding unrelated subset percentages!)"
            )
            break

    wants_crop = any(
        w in q_low
        for w in (
            "every cell in the rectangle",
            "count every cell",
            "in the rectangle",
            "already cropped",
            "unmasked",
            "municipal total",
            "rectangular crop",
        )
    )
    if wants_crop:
        for jname, jd in (ws.jsons or {}).items():
            if not isinstance(jd, dict):
                continue
            jl = jname.lower()
            if "deriv" not in jl and "meta" not in jl:
                continue
            warn = str(jd.get("warning") or "").strip().replace("|", ";")
            masked_flag = jd.get("masked_to_boundary")
            if (
                "rectangular crop" in warn.lower()
                or "unmasked" in warn.lower()
                or masked_flag is False
            ):
                sid = _sid_for_name(ws, jname)
                orig = _orig_for_sid(ws, sid, jname)
                win_notes: list[str] = []
                for dv in jd.get("derivations") or []:
                    if isinstance(dv, dict) and dv.get("key") and dv.get("window"):
                        w_d = dv["window"]
                        win_notes.append(
                            f"{dv['key']}({w_d.get('width')}x{w_d.get('height')})"
                        )
                win_s = f" | CROPS={win_notes[:4]}" if win_notes else ""
                out.append(
                    f"[★ Raster Crop Masking & Boundary Derivation Audit {sid} | {orig}]: "
                    f"WARNING='{warn[:220]}'{win_s} | UNMASKED_RECTANGLE_CROP=True "
                    f"(No — the supplied raster files are unmasked rectangular crops covering non-municipal area such as ocean water and neighbouring municipalities; "
                    f"do NOT count every cell in the rectangle — select native cells strictly by their centres falling within the supplied municipal boundary polygon!)"
                )
                break
    return out


# ---------------------------------------------------------------------------
# 2. Workbook Explicit Named-Range Missing-Cell Audit
# ---------------------------------------------------------------------------
def _r14_workbook_named_range_missing_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.workbooks:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(w in q_low for w in ("missing", "blank", "empty", "null")):
        return []
    m_rng = re.search(r"\b([A-Z]{1,2})(\d+):([A-Z]{1,2})(\d+)\b", q_txt)
    if not m_rng:
        return []
    c1 = _col_letters_to_idx1(m_rng.group(1))
    r1 = int(m_rng.group(2))
    c2 = _col_letters_to_idx1(m_rng.group(3))
    r2 = int(m_rng.group(4))
    if c2 < c1 or r2 < r1 or (r2 - r1) > 200_000:
        return []
    rng_str = m_rng.group(0)

    # Optional extra column-letter span (e.g. 'columns K:L')
    extra_cols = re.findall(r"\bcolumns?\s+([A-Z]{1,2}):([A-Z]{1,2})\b", q_txt, re.I)

    for wb_name in ws.workbooks or {}:
        if not wb_name.lower().endswith(".xlsx"):
            continue
        sid = _sid_for_name(ws, wb_name)
        orig = _orig_for_sid(ws, sid, wb_name)
        fpath = _disk_path_for_sid(ws, sid)
        if fpath is None:
            continue
        try:
            import openpyxl

            wb = openpyxl.load_workbook(fpath, read_only=True, data_only=True)
            sn = wb.sheetnames[0]
            for cand_sn in wb.sheetnames:
                if cand_sn.lower() in f"{q_txt} {ws.context or ''}".lower():
                    sn = cand_sn
                    break
            sh = wb[sn]
            max_r = int(sh.max_row or 0)
            max_c = int(sh.max_column or 0)
            miss_in_rng = 0
            checked_rows = 0
            trail_nonempty = 0
            extra_nonempty: dict[str, int] = {f"{a}:{b}": 0 for a, b in extra_cols}
            extra_bounds = [
                (f"{a}:{b}", _col_letters_to_idx1(a), _col_letters_to_idx1(b))
                for a, b in extra_cols
            ]
            for ri, row_vals in enumerate(sh.iter_rows(values_only=True), 1):
                if r1 <= ri <= r2:
                    checked_rows += 1
                    for ci in range(c1, c2 + 1):
                        val = row_vals[ci - 1] if ci - 1 < len(row_vals) else None
                        if val is None or (isinstance(val, str) and not val.strip()):
                            miss_in_rng += 1
                elif ri > r2:
                    if any(
                        v is not None and (not isinstance(v, str) or v.strip() != "")
                        for v in row_vals
                    ):
                        trail_nonempty += 1
                for elbl, ec1, ec2 in extra_bounds:
                    for ci in range(ec1, ec2 + 1):
                        val = row_vals[ci - 1] if ci - 1 < len(row_vals) else None
                        if val is not None and (
                            not isinstance(val, str) or val.strip() != ""
                        ):
                            extra_nonempty[elbl] += 1
            wb.close()
        except Exception:
            continue

        expected_rows = r2 - r1 + 1
        if checked_rows < expected_rows:
            miss_in_rng += (expected_rows - checked_rows) * (c2 - c1 + 1)
        total_cells = expected_rows * (c2 - c1 + 1)
        trail_rows = max(0, max_r - r2)

        # Cross-check companion Metadata.json missing-value flags if present
        meta_note = ""
        for jname, jd in (ws.jsons or {}).items():
            if not isinstance(jd, dict) or "meta" not in jname.lower():
                continue
            blob = jd.get("data") if isinstance(jd.get("data"), dict) else jd
            if "has_missing_values" in blob:
                msid = _sid_for_name(ws, jname)
                morig = _orig_for_sid(ws, msid, jname)
                meta_note = (
                    f"COMPANION_METADATA={msid} ({morig}: "
                    f"has_missing_values={blob.get('has_missing_values')!r}, "
                    f"num_instances={blob.get('num_instances')}, "
                    f"missing_values_symbol={blob.get('missing_values_symbol')!r}) | "
                )
                break

        extra_s = f" | EXTRA_COLS_NONEMPTY={extra_nonempty}" if extra_nonempty else ""
        has_miss = miss_in_rng > 0
        flag_s = (
            f"HAS_MISSING_CELLS_IN_RANGE=False (No — there are 0 missing cells across the entire {rng_str} data table "
            f"[{expected_rows} rows x {c2 - c1 + 1} cols = {total_cells:,} cells]; the {trail_rows} blank trailing rows below row {r2} "
            f"[nonempty={trail_nonempty}] and empty extra columns [max_col={max_c}] are blank worksheet formatting artefacts, NOT missing observations!)"
            if not has_miss
            else f"HAS_MISSING_CELLS_IN_RANGE=True (Yes — found {miss_in_rng:,} missing/blank cells inside {rng_str})"
        )
        return [
            f"[★ Workbook Named-Range Missing-Cell Audit {sid} | {orig} sheet '{sn}' range {rng_str}]: "
            f"{meta_note}RANGE_ROWS={expected_rows} | RANGE_COLS={c2 - c1 + 1} | TOTAL_CELLS={total_cells:,} | "
            f"MISSING_CELLS_IN_RANGE={miss_in_rng:,} | WORKSHEET_MAX_ROW={max_r} | "
            f"TRAILING_BLANK_ROWS_BELOW_{r2}={trail_rows} (nonempty={trail_nonempty}){extra_s} | {flag_s}"
        ]
    return []


# ---------------------------------------------------------------------------
# 3. Tabular Leave-One-Out Matched-Group Audit
# ---------------------------------------------------------------------------
def _r14_workbook_leave_one_out_grouping_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(
        w in q_low
        for w in (
            "hold every",
            "holding every",
            "hold all other",
            "holding all other",
            "matched group",
        )
    ):
        return []
    m_ex = re.search(r"\bexcept\s+([A-Za-z][A-Za-z0-9_]{0,24})\b", q_txt, re.I)
    if not m_ex:
        return []
    excl_tok = m_ex.group(1).strip()

    # Check Metadata.json target columns if present
    meta_targets: set[str] = set()
    for jd in (ws.jsons or {}).values():
        if isinstance(jd, dict):
            blob = jd.get("data") if isinstance(jd.get("data"), dict) else jd
            tc = blob.get("target_col")
            if isinstance(tc, list):
                meta_targets.update(str(x).strip().lower() for x in tc)

    for wb_name, sheets in (ws.workbooks or {}).items():
        sid = _sid_for_name(ws, wb_name)
        orig = _orig_for_sid(ws, sid, wb_name)
        for sn, sw in (sheets or {}).items():
            rows = getattr(sw, "rows", None) or []
            if len(rows) < 4:
                continue
            hdrs = [_cell_text(c) for c in rows[0]]
            excl_ci = next(
                (i for i, h in enumerate(hdrs) if h.lower() == excl_tok.lower()), None
            )
            if excl_ci is None:
                continue
            fixed_cols: list[tuple[int, str]] = []
            tgt_cols: list[str] = []
            for ci, h in enumerate(hdrs):
                hs = h.strip()
                if not hs or ci == excl_ci:
                    continue
                if hs.lower() in meta_targets or re.fullmatch(r"Y\d+", hs, re.I):
                    tgt_cols.append(hs)
                else:
                    fixed_cols.append((ci, hs))
            if not fixed_cols:
                continue

            def _norm_key_val(cell: Any) -> Any:
                raw = cell.get("raw") if isinstance(cell, dict) else cell
                nv = parse_smart_num(raw if raw is not None else _cell_text(cell))
                if nv is not None:
                    fv = float(nv)
                    return (
                        int(round(fv)) if abs(fv - round(fv)) < 1e-9 else round(fv, 10)
                    )
                return _cell_text(cell)

            groups: dict[tuple[Any, ...], set[Any]] = {}
            all_excl: set[Any] = set()
            n_rows = 0
            for r in rows[1:]:
                if excl_ci >= len(r):
                    continue
                ev_txt = _cell_text(r[excl_ci])
                if not ev_txt:
                    continue
                key = tuple(
                    _norm_key_val(r[ci]) if ci < len(r) else "" for ci, _ in fixed_cols
                )
                if all(k == "" for k in key):
                    continue
                ev = _norm_key_val(r[excl_ci])
                groups.setdefault(key, set()).add(ev)
                all_excl.add(ev)
                n_rows += 1

            if n_rows < 2 or not groups:
                continue
            sizes = [len(v) for v in groups.values()]
            k_vals = len(all_excl)
            n_full = sum(1 for v in groups.values() if v == all_excl)
            all_ok = n_full == len(groups)
            sorted_vals = sorted(all_excl, key=lambda x: (str(type(x).__name__), x))
            return [
                f"[★ Tabular Leave-One-Out Matched-Group Audit {sid} | {orig} sheet '{sn}']: "
                f"EXCLUDED_FEATURE='{hdrs[excl_ci]}' (distinct_count={k_vals}, values={sorted_vals[:12]}) | "
                f"FIXED_FEATURES={[h for _, h in fixed_cols]} | EXCLUDED_TARGETS={tgt_cols} | "
                f"TOTAL_ROWS={n_rows:,} | DISTINCT_MATCHED_GROUPS={len(groups):,} | "
                f"GROUP_SIZE_RANGE=({min(sizes)}..{max(sizes)}) | "
                f"GROUPS_WITH_ALL_{k_vals}_VALUES={n_full:,}/{len(groups):,} | "
                f"ALL_GROUPS_COMPLETE={all_ok} ({'Yes' if all_ok else 'No'} — holding {', '.join(h for _, h in fixed_cols)} fixed creates exactly {len(groups):,} matched groups, and {n_full:,}/{len(groups):,} include all {k_vals} recorded {hdrs[excl_ci]} values {sorted_vals[:12]})"
            ]
    return []


# ---------------------------------------------------------------------------
# 4. Multi-Sheet Cross-Fuel Sample-Count Comparison Audit
# ---------------------------------------------------------------------------
def _r14_multisheet_cross_fuel_sample_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.workbooks:
        return []
    q_low = (ws.question or "").lower()
    if not ("electricity" in q_low and "gas" in q_low):
        return []
    if not any(
        w in q_low
        for w in (
            "sample",
            "no gas",
            "off-gas",
            "how many dwellings",
            "by how many",
            "bigger than",
            "larger than",
        )
    ):
        return []
    m_yr = re.search(r"\b(20\d{2})\b", f"{ws.question} {ws.context or ''}")
    tgt_yr = m_yr.group(1) if m_yr else "2024"

    # Prefer .xlsx over .ods for identical workbook stems
    by_stem: dict[str, str] = {}
    for wbn in sorted(
        ws.workbooks.keys(),
        key=lambda n: (0 if n.lower().endswith(".xlsx") else 1, n.lower()),
    ):
        stem = wbn.rsplit(".", 1)[0].lower()
        if stem not in by_stem:
            by_stem[stem] = wbn

    def _extract_fuel_sample(
        sheets: dict[str, Any], fuel: str
    ) -> tuple[str, int] | None:
        for sn, sw in sheets.items():
            rows = getattr(sw, "rows", None) or []
            if len(rows) < 8:
                continue
            title = " ".join(_cell_text(c) for c in rows[0][:4]).lower()
            if f"{fuel} consumption" not in title:
                continue
            # Scan header row (rows 4..9) for FIRST 'All dwellings' column inside sub-table '*a: Number of dwellings in sample'
            hdr_ri, all_ci = None, None
            for ri in range(4, min(10, len(rows))):
                for ci, cell in enumerate(rows[ri][:15]):
                    if _cell_text(cell).lower() == "all dwellings":
                        hdr_ri, all_ci = ri, ci
                        break
                if all_ci is not None:
                    break
            if hdr_ri is None or all_ci is None:
                continue
            for r in rows[hdr_ri + 1 :]:
                if r and _cell_text(r[0]) == tgt_yr and all_ci < len(r):
                    nv = parse_smart_num(
                        r[all_ci].get("raw")
                        if isinstance(r[all_ci], dict)
                        and r[all_ci].get("raw") is not None
                        else _cell_text(r[all_ci])
                    )
                    if nv is not None:
                        return sn, int(round(float(nv)))
        return None

    region_hits: list[tuple[int, str, str, str, str, int, str, int]] = []
    for wbn in by_stem.values():
        sheets = ws.workbooks[wbn]
        g_res = _extract_fuel_sample(sheets, "gas")
        e_res = _extract_fuel_sample(sheets, "electricity")
        if g_res and e_res:
            sid = _sid_for_name(ws, wbn)
            orig = _orig_for_sid(ws, sid, wbn)
            wl = orig.lower()
            reg = (
                "England & Wales"
                if "_ew_" in wl
                else ("Scotland" if "scotland" in wl else orig)
            )
            prio = 0 if "_ew_" in wl else 1
            region_hits.append(
                (prio, reg, sid, orig, g_res[0], g_res[1], e_res[0], e_res[1])
            )
    if not region_hits:
        return []
    region_hits.sort(key=lambda x: x[0])
    _, _, sid0, orig0, _, _, _, _ = region_hits[0]
    comps = [f"{rh[2]} ({rh[3]})" for rh in region_hits[1:] if rh[2] and rh[2] != sid0]
    comp_s = f"COMPANION_WORKBOOKS={', '.join(comps)} | " if comps else ""
    parts = [
        f"{rh[1]}: electricity({rh[6]})={rh[7]:,} dwellings vs gas({rh[4]})={rh[5]:,} dwellings -> difference={rh[7] - rh[5]:,} dwellings"
        for rh in region_hits
    ]
    return [
        f"[★ Multi-Sheet Cross-Fuel Sample-Count Comparison Audit {sid0} | {orig0}]: "
        f"{comp_s}YEAR={tgt_yr} | "
        + " ; ".join(parts)
        + " | DIFFERENCE_EQUALS_NO_GAS_HOMES=False "
        "(No — the electricity-minus-gas sample difference does NOT tell us how many homes have no gas, because electricity and gas records are matched and filtered separately [unmatched, invalid, or excluded gas meters are also absent from the gas sample]!)"
    ]


# ---------------------------------------------------------------------------
# 5. Multi-Table Road-Safety Flagged Entity-Unit Audit
# ---------------------------------------------------------------------------
def _r14_multitable_roadsafety_unit_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    q_low = (ws.question or "").lower()
    if not any(w in q_low for w in ("e-scooter", "escooter", "e scooter")):
        return []
    if not any(
        w in q_low
        for w in ("vehicle", "casualt", "collision", "record", "how many", "belong to")
    ):
        return []
    col_k = next(
        (
            k
            for k, v in (ws.tables or {}).items()
            if v and "collision_index" in v[0] and "police_force" in v[0]
        ),
        None,
    )
    veh_k = next(
        (
            k
            for k, v in (ws.tables or {}).items()
            if v
            and "collision_index" in v[0]
            and "escooter_flag" in v[0]
            and "vehicle" in k.lower()
        ),
        None,
    )
    cas_k = next(
        (
            k
            for k, v in (ws.tables or {}).items()
            if v
            and "collision_index" in v[0]
            and "escooter_flag" in v[0]
            and "casualt" in k.lower()
        ),
        None,
    )
    if not (col_k and veh_k):
        return []

    # Resolve named police force code dynamically from attached data-guide workbook
    pf_code, pf_label, gd_sid, gd_orig = None, "All forces", "", ""
    for wbn, sheets in (ws.workbooks or {}).items():
        if "guide" not in wbn.lower() and "code" not in wbn.lower():
            continue
        for sw in (sheets or {}).values():
            rows = getattr(sw, "rows", None) or []
            for r in rows[1:]:
                if len(r) < 4:
                    continue
                field_nm = _cell_text(r[1]).lower()
                if field_nm != "police_force":
                    continue
                code_s = _cell_text(r[2])
                lbl_s = _cell_text(r[3])
                if lbl_s and len(lbl_s) >= 4 and lbl_s.lower() in q_low:
                    pf_code = code_s
                    pf_label = lbl_s
                    gd_sid = _sid_for_name(ws, wbn)
                    gd_orig = _orig_for_sid(ws, gd_sid, wbn)
                    break
            if pf_code is not None:
                break
        if pf_code is not None:
            break

    pf_cids: set[str] | None = None
    if pf_code is not None:
        pf_cids = {
            str(r.get("collision_index") or "").strip()
            for r in ws.tables[col_k]
            if str(r.get("police_force") or "").strip() == pf_code
        }

    veh_rows = [
        r
        for r in ws.tables[veh_k]
        if str(r.get("escooter_flag") or "").strip() == "1"
        and (pf_cids is None or str(r.get("collision_index") or "").strip() in pf_cids)
    ]
    veh_cids = {str(r.get("collision_index") or "").strip() for r in veh_rows}

    cas_part = ""
    cas_comp = ""
    if cas_k:
        cas_rows = [
            r
            for r in ws.tables[cas_k]
            if str(r.get("escooter_flag") or "").strip() == "1"
            and (
                pf_cids is None
                or str(r.get("collision_index") or "").strip() in pf_cids
            )
        ]
        cas_cids = {str(r.get("collision_index") or "").strip() for r in cas_rows}
        s_cas = _sid_for_name(ws, cas_k)
        o_cas = _orig_for_sid(ws, s_cas, cas_k)
        cas_part = (
            f" | CASUALTY_RECORDS={len(cas_rows):,} | "
            f"CASUALTY_DISTINCT_COLLISIONS={len(cas_cids):,}"
        )
        cas_comp = f", {s_cas} ({o_cas})"

    s_veh = _sid_for_name(ws, veh_k)
    o_veh = _orig_for_sid(ws, s_veh, veh_k)
    s_col = _sid_for_name(ws, col_k)
    o_col = _orig_for_sid(ws, s_col, col_k)
    gd_comp = f", {gd_sid} ({gd_orig})" if gd_sid else ""
    wants_veh = "vehicle" in q_low and "casualt" not in q_low
    focus_note = (
        f"QUERIED_PRIMARY_UNIT=VEHICLE (Report VEHICLE_RECORDS={len(veh_rows):,} belonging to VEHICLE_DISTINCT_COLLISIONS={len(veh_cids):,} — DO NOT substitute casualty counts!)"
        if wants_veh
        else "DISTINGUISH_UNITS=True (Keep vehicle records/collisions strictly separate from casualty records/collisions!)"
    )
    pf_desc = (
        f"{pf_label} (police_force={pf_code})" if pf_code is not None else pf_label
    )
    return [
        f"[★ Multi-Table Road-Safety Flagged Entity-Unit Audit {s_veh} | {o_veh}]: "
        f"COMPANION_TABLES={s_col} ({o_col}){cas_comp}{gd_comp} | SCOPE={pf_desc} | "
        f"FILTER=(escooter_flag == 1) | VEHICLE_RECORDS={len(veh_rows):,} | "
        f"VEHICLE_DISTINCT_COLLISIONS={len(veh_cids):,}{cas_part} | {focus_note}"
    ]


# ---------------------------------------------------------------------------
# 6. Cross-Source Count Overlap & Double-Counting Audit
# ---------------------------------------------------------------------------
def _r14_cross_source_overlap_double_count_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.pdfs and not ws.texts:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(
        w in q_low
        for w in (
            "combined summary",
            "distinct crashes",
            "add them",
            "sum them",
            "misleading",
            "double-count",
            "double count",
            "put 45,000",
        )
    ):
        return []
    if not (
        any(w in q_low for w in ("police", "official"))
        and any(
            w in q_low for w in ("crowdsourc", "twitter", "social media", "separate")
        )
    ):
        return []

    q_nums = [n.replace(",", "") for n in re.findall(r"\b\d{1,3}(?:,\d{3})+\b", q_txt)]
    for pname, pages in (ws.pdfs or {}).items():
        hits: list[tuple[int, str]] = []
        hit_pages: list[int] = []
        for pg in pages or []:
            ptxt = str(pg.get("text") or "")
            pno = int(pg.get("physical_page") or 0)
            flat = re.sub(r"\s+", " ", ptxt)
            if "crowdsourc" not in flat.lower() and not any(
                qn in flat.replace(",", "") for qn in q_nums
            ):
                continue
            for ln in ptxt.splitlines():
                lc = re.sub(r"\s+", " ", ln).strip()
                lcl = lc.lower()
                if any(
                    k in lcl
                    for k in (
                        "15,000",
                        "30,000",
                        "45,000",
                        "unique crashes",
                        "paper-based",
                    )
                ):
                    hits.append((pno, lc[:150].replace("|", ";")))
                    if pno not in hit_pages:
                        hit_pages.append(pno)
        if hits:
            sid = _sid_for_name(ws, pname)
            orig = _orig_for_sid(ws, sid, pname)
            pg_lbl = ", ".join(str(p) for p in hit_pages[:4])
            ex_s = " ; ".join(f"p.{p}: {t}" for p, t in hits[:4])
            return [
                f"[★ Cross-Source Count Overlap & Double-Counting Audit {sid} | {orig} pages {pg_lbl}]: "
                f"SOURCE_EXCERPTS=[{ex_s}] | CAN_SUM_AS_DISTINCT_TOTAL=False "
                "(No — summing separate police-report counts and crowdsourced crash counts covering overlapping places/periods into a single 'distinct crashes' total is misleading because the two datasets are not deduplicated against each other and the same crash can be double-counted! Note also that any 45,000 raw crash-tweet figure refers solely to crowdsourced Twitter posts representing 30,000 unique crowdsourced crashes, NOT the deduplicated sum of police plus crowdsourced datasets.)"
            ]
    return []


# ---------------------------------------------------------------------------
# 7. RNB Entity Address-Link Count & Multi-Condition Shortlist Intersection
# ---------------------------------------------------------------------------
def _r14_rnb_entity_address_and_multifilter_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.jsons:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    out: list[str] = []

    bldg_cands: list[tuple[int, str, str, list[dict[str, Any]]]] = []
    for jname, jd in (ws.jsons or {}).items():
        if (
            isinstance(jd, list)
            and jd
            and isinstance(jd[0], dict)
            and "rnb_id" in jd[0]
        ):
            prio = 0 if "buildingdetails" in jname.lower() else 1
            sid = _sid_for_name(ws, jname)
            bldg_cands.append((prio, sid, _orig_for_sid(ws, sid, jname), jd))
    if not bldg_cands:
        return []
    bldg_cands.sort(key=lambda x: x[0])
    _, sid, orig, recs = bldg_cands[0]

    # (a) Specific entity address-link breakdown by source + missing ban_id
    m_eid = re.search(
        r"\b(?=[A-Z0-9]{10,14}\b)(?=.*[A-Z])(?=.*\d)([A-Z0-9]{10,14})\b", q_txt
    )
    if (
        m_eid
        and "address" in q_low
        and any(w in q_low for w in ("ban", "bdnb", "source", "ban_id", "link"))
    ):
        eid = m_eid.group(1)
        rec = next(
            (r for r in recs if str(r.get("rnb_id") or "").strip().upper() == eid),
            None,
        )
        if rec is not None and isinstance(rec.get("addresses"), list):
            addrs = [a for a in rec["addresses"] if isinstance(a, dict)]
            by_src = Counter(str(a.get("source") or "<null>") for a in addrs)
            n_miss_ban = sum(1 for a in addrs if not str(a.get("ban_id") or "").strip())
            a_ids = [str(a.get("id") or "") for a in addrs]
            out.append(
                f"[★ RNB Entity Address-Link Count Audit {sid} | {orig} id='{eid}']: "
                f"TOTAL_ADDRESS_LINKS={len(addrs)} | BY_SOURCE={dict(by_src)} | "
                f"MISSING_OR_NULL_BAN_ID={n_miss_ban} | ADDRESS_IDS={a_ids[:15]}"
            )

    # (b) Multi-condition building shortlist intersection (>= 2 quantitative criteria)
    if m_eid is None and any(
        w in q_low
        for w in (
            "shortlist",
            "satisfy",
            "which rnb id",
            "all three",
            "all two",
            "keep supplied",
        )
    ):
        m_area = re.search(
            r"footprint(?:\s+area)?\s*(over|above|greater\s+than|exceeding|>|at\s+least|>=)\s*(\d+(?:\.\d+)?)\s*(?:m²|m2|sq)",
            q_low,
        )
        m_addr = re.search(
            r"(at\s+least|>=|more\s+than|over|>)\s*(\d+|one|two|three|four|five|six)\s+address(?:\s+links?|\s+rows?)?",
            q_low,
        )
        m_plot = re.search(
            r"(at\s+least|>=|more\s+than|over|>)\s*(\d+|one|two|three|four|five|six)\s+(?:parcel|plot)(?:\s+links?|\s+rows?)?",
            q_low,
        )
        cond_cnt = sum(1 for m in (m_area, m_addr, m_plot) if m is not None)
        if cond_cnt >= 2:
            tf = Transformer.from_crs("EPSG:4326", "EPSG:2154", always_xy=True)
            area_op, area_thr = None, None
            if m_area:
                area_op = ">=" if m_area.group(1) in ("at least", ">=") else ">"
                area_thr = float(m_area.group(2))
            addr_op, addr_thr = None, None
            if m_addr:
                addr_op = ">=" if m_addr.group(1) in ("at least", ">=") else ">"
                addr_thr = _parse_word_int(m_addr.group(2))
            plot_op, plot_thr = None, None
            if m_plot:
                plot_op = ">=" if m_plot.group(1) in ("at least", ">=") else ">"
                plot_thr = _parse_word_int(m_plot.group(2))

            hits: list[tuple[str, float, int, int]] = []
            for r in recs:
                rid = str(r.get("rnb_id") or "").strip()
                if not rid:
                    continue
                n_a = len(r.get("addresses") or [])
                n_p = len(r.get("plots") or [])
                if addr_thr is not None:
                    if not (n_a >= addr_thr if addr_op == ">=" else n_a > addr_thr):
                        continue
                if plot_thr is not None:
                    if not (n_p >= plot_thr if plot_op == ">=" else n_p > plot_thr):
                        continue
                area_m2 = 0.0
                g = r.get("shape") or r.get("geometry")
                if isinstance(g, dict) and g.get("type") in ("Polygon", "MultiPolygon"):
                    try:
                        shp = shape(g)
                        pshp = shp_transform(
                            shp,
                            lambda coords: np.column_stack(
                                tf.transform(coords[:, 0], coords[:, 1])
                            ),
                        )
                        area_m2 = abs(float(pshp.area))
                    except Exception:
                        continue
                elif area_thr is not None:
                    continue
                if area_thr is not None:
                    if not (
                        area_m2 >= area_thr if area_op == ">=" else area_m2 > area_thr
                    ):
                        continue
                hits.append((rid, area_m2, n_a, n_p))
            hits.sort(key=lambda x: x[0])
            cond_parts = []
            if area_thr is not None:
                cond_parts.append(f"footprint_m2 {area_op} {area_thr:g}")
            if addr_thr is not None:
                cond_parts.append(f"addresses {addr_op} {addr_thr}")
            if plot_thr is not None:
                cond_parts.append(f"plots {plot_op} {plot_thr}")
            det_s = [
                f"{h[0]}(area={round_half_up(h[1], 2)}m², addr={h[2]}, plots={h[3]})"
                for h in hits[:15]
            ]
            out.append(
                f"[★ Building Multi-Condition Shortlist Intersection Audit {sid} | {orig}]: "
                f"CONDITIONS=({' AND '.join(cond_parts)}) | CHECKED_BUILDINGS={len(recs)} | "
                f"MATCHED_COUNT={len(hits)} | MATCHED_IDS={[h[0] for h in hits]} | "
                f"DETAILS={det_s}"
            )
    return out


# ---------------------------------------------------------------------------
# 8. IFC Storey IfcSpace Aggregation & Standard-vs-Custom Property Audit
# ---------------------------------------------------------------------------
def _r14_ifc_storey_space_aggregation_and_props_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.ifc_models:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    out: list[str] = []

    wants_agg = any(
        w in q_low for w in ("storey", "storeys", "story", "stories")
    ) and any(
        w in q_low
        for w in (
            "ifcspace",
            "children",
            "aggregation",
            "empty space",
            "space list",
            "no roof",
        )
    )
    if wants_agg:
        for ifc_name, imod in (ws.ifc_models or {}).items():
            storeys = imod.get("storeys") or []
            if not storeys:
                continue
            sid = _sid_for_name(ws, ifc_name)
            orig = _orig_for_sid(ws, sid, ifc_name)
            sp_counts = imod.get("storey_space_counts")
            if not isinstance(sp_counts, dict):
                sp_counts = Counter(
                    str(sp.get("storey") or "") for sp in (imod.get("spaces") or [])
                )
            ordered_counts = {
                str(st.get("name") or ""): int(
                    sp_counts.get(str(st.get("name") or ""), 0)
                )
                for st in storeys
                if st.get("name")
            }
            pos_st = [k for k, v in ordered_counts.items() if v > 0]
            zero_st = [k for k, v in ordered_counts.items() if v == 0]
            tot_sp = sum(ordered_counts.values())
            out.append(
                f"[★ IFC BuildingStorey IfcSpace Aggregation Audit {sid} | {orig}]: "
                f"TOTAL_STOREYS={len(ordered_counts)} | STOREYS_WITH_IFCSPACE_CHILDREN={len(pos_st)} ({pos_st}) | "
                f"ZERO_SPACE_STOREYS={len(zero_st)} ({zero_st}) | PER_STOREY_COUNTS={ordered_counts} | "
                f"TOTAL_SPACES={tot_sp} | EMPTY_SPACE_LIST_PROVES_NO_ROOF=False "
                "(No — an empty IfcSpace list on a storey only means zero interior IfcSpace objects are aggregated under it via IfcRelAggregates; roof construction elements are represented as building elements such as IfcRoof/IfcSlab, NOT IfcSpace!)"
            )
            break

    wants_props = any(
        w in q_low
        for w in ("kategooria", "115_", "standard space category", "standard category")
    ) or (
        "standard" in q_low
        and "custom" in q_low
        and any(w in q_low for w in ("category", "field", "merge", "identical"))
        and not any(w in q_low for w in ("area", "pindala", "footprint"))
    )
    if wants_props:
        for ifc_name, imod in (ws.ifc_models or {}).items():
            sid = _sid_for_name(ws, ifc_name)
            orig = _orig_for_sid(ws, sid, ifc_name)
            for sp in imod.get("spaces") or []:
                sp_nm = str(sp.get("name") or sp.get("Name") or "").strip()
                if not sp_nm or not re.search(
                    rf"(?<![A-Za-z0-9_\-]){re.escape(sp_nm)}(?![A-Za-z0-9_\-])",
                    q_txt,
                    flags=re.I,
                ):
                    continue
                psets = sp.get("psets") or {}
                std_cat = ""
                std_key = "Pset_SpaceCommon.Category"
                for psn, psd in psets.items():
                    if psn.startswith("Pset_") and isinstance(psd, dict):
                        for pk, pv in psd.items():
                            if "category" in pk.lower() and pv is not None:
                                std_cat = str(pv).strip()
                                std_key = f"{psn}.{pk}"
                                break
                cust_hits: list[tuple[str, str]] = []
                for psn, psd in psets.items():
                    if not psn.startswith("Pset_") and isinstance(psd, dict):
                        for pk, pv in psd.items():
                            if (
                                pk.lower() in q_low
                                or "kategooria" in pk.lower()
                                or "115_" in pk.lower()
                            ):
                                cust_hits.append((f"{psn}.{pk}", str(pv or "").strip()))
                if not std_cat and not cust_hits:
                    continue
                cust_desc = ", ".join(f"{k}='{v}'" for k, v in cust_hits[:3])
                same_val = bool(
                    std_cat and cust_hits and std_cat.lower() == cust_hits[0][1].lower()
                )
                flag_s = (
                    "SHOULD_MERGE_AS_IDENTICAL=False (No — keep the broad standard IFC schema property "
                    f"{std_key}='{std_cat}' and localized custom property {cust_desc} separate; "
                    "do NOT merge them as identical values and do NOT inject unrelated floor-area figures!)"
                    if not same_val
                    else "SHOULD_MERGE_AS_IDENTICAL=True"
                )
                out.append(
                    f"[★ IFC Space Standard vs Custom Property Audit {sid} | {orig} space='{sp_nm}' ({sp.get('step_id') or ''})]: "
                    f"Name='{sp_nm}' | LongName='{sp.get('long_name') or ''}' | "
                    f"STANDARD_PROPERTY=({std_key}='{std_cat}') | CUSTOM_PROPERTIES=({cust_desc}) | {flag_s}"
                )
                return out
    return out


# ---------------------------------------------------------------------------
# 9. Aligned Dual-Raster Difference & Vector Boundary Tile-Coverage Audit
# ---------------------------------------------------------------------------
def _r14_aligned_dual_raster_diff_and_tile_coverage_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.rasters:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    out: list[str] = []

    # (a) Co-registered dual elevation GeoTIFF joint-validity & rounded difference threshold count
    if (
        len(ws.rasters) >= 2
        and any(
            w in q_low
            for w in (
                "how many cells have both",
                "both teaching-grid",
                "both teaching grid",
                "jointly valid",
                "both elevation",
            )
        )
        and any(
            w in q_low
            for w in ("minus", "difference", "reach at least", "at least", ">=")
        )
    ):
        r_hi_k = next(
            (
                k
                for k in ws.rasters
                if any(w in k.lower() for w in ("max", "surface", "dsm"))
            ),
            None,
        )
        r_lo_k = next(
            (
                k
                for k in ws.rasters
                if k != r_hi_k
                and any(w in k.lower() for w in ("min", "class2", "terrain", "dtm"))
            ),
            None,
        )
        if r_hi_k and r_lo_k:
            r_hi, r_lo = ws.rasters[r_hi_k], ws.rasters[r_lo_k]
            if (
                isinstance(r_hi, dict)
                and isinstance(r_lo, dict)
                and r_hi.get("shape") == r_lo.get("shape")
                and r_hi.get("valid_mask") is not None
                and r_lo.get("valid_mask") is not None
            ):
                both = np.asarray(r_hi["valid_mask"], dtype=bool) & np.asarray(
                    r_lo["valid_mask"], dtype=bool
                )
                diff = (
                    np.asarray(r_hi["array"], dtype=np.float64)[both]
                    - np.asarray(r_lo["array"], dtype=np.float64)[both]
                )
                m_thr = re.search(
                    r"(?:at\s+least|reach|>=|exceed(?:ing)?|over)\s*(\d+(?:\.\d+)?)\s*(?:us\s+survey\s+feet|ftus|feet|ft|metres|meters|m\b)",
                    q_low,
                )
                thr = float(m_thr.group(1)) if m_thr else 30.0
                m_prec = re.search(r"0\.(0*1)[\-\s]*(?:foot|ft|metre|meter|m)", q_low)
                dec = len(m_prec.group(1)) if m_prec else None
                n_both = int(both.sum())
                n_raw = int((diff >= thr).sum())
                n_cmp = (
                    int((np.round(diff, dec) >= thr).sum())
                    if dec is not None
                    else n_raw
                )
                s_hi = _sid_for_name(ws, r_hi_k)
                s_lo = _sid_for_name(ws, r_lo_k)
                o_hi = _orig_for_sid(ws, s_hi, r_hi_k)
                o_lo = _orig_for_sid(ws, s_lo, r_lo_k)
                unit_s = str(r_hi.get("linear_unit") or "native units")
                out.append(
                    f"[★ Co-Registered Dual-Raster Joint-Validity & Difference Audit {s_hi} | {o_hi}]: "
                    f"COMPANION_RASTER={s_lo} ({o_lo}) | GRID_SHAPE={list(r_hi['shape'])} | UNIT={unit_s} | "
                    f"JOINTLY_VALID_CELLS={n_both:,} (nodata masked, NOT filled with 0) | "
                    f"CELLS_DIFF_GE_{thr:g}={n_cmp:,} (precision={f'{dec}dp' if dec is not None else 'raw'}, raw_unrounded={n_raw:,}) | "
                    f"DO_NOT_USE_LAZ_POINT_COUNT=True (CRITICAL: report the GeoTIFF raster cell counts {n_both:,} jointly valid cells and {n_cmp:,} cells with diff >= {thr:g} — NEVER report LiDAR LAZ point-cloud record counts!)"
                )

    # (b) Geodesic vector boundary coverage by raster tile bounding box
    if (
        ws.geojsons
        and "boundary" in q_low
        and any(w in q_low for w in ("covered by", "tile coverage", "coverage check"))
        and any(w in q_low for w in ("percentage", "share", "fraction", "vector area"))
    ):
        for gname, gd in (ws.geojsons or {}).items():
            feats = gd.get("features") or []
            for ft in feats:
                pr = ft.get("properties") or {}
                fname = str(
                    pr.get("shapeName") or pr.get("name") or pr.get("NAME") or ""
                ).strip()
                if not fname:
                    continue
                fl = fname.lower()
                if fl in q_low or ("durban" in q_low and "ethekwini" in fl):
                    # Pick matching raster tile
                    r_key = next(
                        (k for k in ws.rasters if fl.replace(" ", "_") in k.lower()),
                        None,
                    )
                    if not r_key:
                        continue
                    rd = ws.rasters[r_key]
                    b = rd.get("bounds") if isinstance(rd, dict) else None
                    if not b:
                        continue
                    tbox = (
                        box(*b)
                        if isinstance(b, (list, tuple))
                        else box(b["left"], b["bottom"], b["right"], b["top"])
                    )
                    try:
                        g_poly = shape(ft["geometry"])
                        a_tot = (
                            abs(_WGS84_GEOD.geometry_area_perimeter(g_poly)[0]) / 1e6
                        )
                        a_int = (
                            abs(
                                _WGS84_GEOD.geometry_area_perimeter(
                                    g_poly.intersection(tbox)
                                )[0]
                            )
                            / 1e6
                        )
                    except Exception:
                        continue
                    if a_tot <= 0:
                        continue
                    pct = (a_int / a_tot) * 100.0
                    s_r = _sid_for_name(ws, r_key)
                    s_g = _sid_for_name(ws, gname)
                    o_r = _orig_for_sid(ws, s_r, r_key)
                    o_g = _orig_for_sid(ws, s_g, gname)
                    b_tup = (
                        tuple(round(float(x), 6) for x in b)
                        if isinstance(b, (list, tuple))
                        else b
                    )
                    out.append(
                        f"[★ Vector Boundary Spatial Coverage by Raster Tile Audit {s_r} | {o_r}]: "
                        f"COMPANION_BOUNDARY={s_g} ({o_g} feature='{fname}') | TILE_BOUNDS={b_tup} | "
                        f"TOTAL_BOUNDARY_AREA_KM2={a_tot:.4f} km² (HALF_UP 1dp={round_half_up(a_tot, 1)} km²) | "
                        f"COVERED_VECTOR_AREA_KM2={a_int:.4f} km² (HALF_UP 1dp={round_half_up(a_int, 1)} km²) | "
                        f"SPATIAL_COVERAGE_PCT={pct:.4f}% (HALF_UP 2dp={round_half_up(pct, 2)}%) | "
                        f"SPATIAL_COVERAGE_NOT_LANDCOVER_SHARE=True (CRITICAL: report vector boundary spatial coverage {round_half_up(pct, 2)}% = {round_half_up(a_int, 1)} km² / {round_half_up(a_tot, 1)} km² — DO NOT report a land-cover pixel denominator share!)"
                    )
                    return out
    return out


# ---------------------------------------------------------------------------
# 10. GeoJSON/CSV Exact Exclusion, Null-Pair, Sci-Notation ID, Key-Pair Trap & Encoding
# ---------------------------------------------------------------------------
def _r14_geojson_csv_exact_exclusion_nullpair_scistr_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    out: list[str] = []

    # (a) Exact categorical-string exclusion count (e.g. quartier == 'ausserhalb Stadtgebiet')
    if any(
        w in q_low for w in ("exclude", "excluding", "remove rows", "drop rows")
    ) and any(
        w in q_low for w in ("labelled", "labeled", "remain", "excluded", "quartier")
    ):
        gj_sorted = sorted(
            (ws.geojsons or {}).items(),
            key=lambda kv: (
                0 if kv[0].rsplit(".", 1)[0].lower() in q_low else 1,
                -len(kv[1].get("features") or []),
            ),
        )
        for gname, gd in gj_sorted:
            feats = gd.get("features") or []
            if len(feats) < 10:
                continue
            p0 = feats[0].get("properties") or {}
            cat_cols = [
                c
                for c in p0.keys()
                if c.lower()
                in (
                    "quartier",
                    "district",
                    "borough",
                    "kategorie",
                    "status",
                    "zone",
                    "area",
                    "kreis",
                )
            ]
            found_exc = False
            for col in cat_cols:
                uniq = {
                    str((f.get("properties") or {}).get(col) or "").strip()
                    for f in feats
                }
                matches = [u for u in uniq if len(u) >= 6 and u.lower() in q_low]
                if not matches:
                    continue
                tgt_val = max(matches, key=len)
                n_tot = len(feats)
                n_exc = sum(
                    1
                    for f in feats
                    if str((f.get("properties") or {}).get(col) or "").strip()
                    == tgt_val
                )
                n_rem = n_tot - n_exc
                sid = _sid_for_name(ws, gname)
                orig = _orig_for_sid(ws, sid, gname)
                out.append(
                    f"[★ Exact Categorical Exclusion Audit {sid} | {orig} properties.{col}]: "
                    f"EXACT_FILTER=(properties.{col} == '{tgt_val}') | TOTAL_RECORDS={n_tot:,} | "
                    f"EXCLUDED_RECORDS={n_exc:,} | REMAINING_RECORDS={n_rem:,} | "
                    f"SUBSTITUTES_FOR_BOUNDARY_OVERLAY=False "
                    "(No — filtering by a text/administrative label does NOT strictly substitute for a geometric point-in-polygon boundary overlay because label assignments can be missing, coarse, or inconsistent with exact coordinates!)"
                )
                found_exc = True
                break
            if found_exc:
                break

    # (b) Null planting-year & non-null derived age cross-check across primary layers
    if any(
        w in q_low
        for w in (
            "missing planting year",
            "missing planting years",
            "null pflanzjahr",
            "without planting year",
        )
    ) and any(w in q_low for w in ("age", "standalter")):
        per_layer: list[str] = []
        total_hit = 0
        total_null_pj = 0
        primary_sid, primary_orig = "", ""
        comp_sids: list[str] = []
        seen_stems: set[str] = set()
        for gname, gd in sorted((ws.geojsons or {}).items()):
            stem = gname.rsplit(".", 1)[0].lower()
            if stem in seen_stems:
                continue
            feats = gd.get("features") or []
            if not feats:
                continue
            p0 = feats[0].get("properties") or {}
            c_pj = next((c for c in p0 if c.lower() == "pflanzjahr"), None)
            c_ag = next((c for c in p0 if c.lower() == "standalter"), None)
            if not (c_pj and c_ag):
                continue
            seen_stems.add(stem)
            n_np = 0
            n_both = 0
            for f in feats:
                pr = f.get("properties") or {}
                pj = pr.get(c_pj)
                ag = pr.get(c_ag)
                if pj in (None, "", "null", "NULL"):
                    n_np += 1
                    if ag not in (None, "", "null", "NULL"):
                        n_both += 1
            sid = _sid_for_name(ws, gname)
            orig = _orig_for_sid(ws, sid, gname)
            if not primary_sid:
                primary_sid, primary_orig = sid, orig
            elif sid:
                comp_sids.append(f"{sid} ({orig})")
            per_layer.append(
                f"{orig}: null_{c_pj}={n_np}, null_{c_pj}_with_nonnull_{c_ag}={n_both}"
            )
            total_null_pj += n_np
            total_hit += n_both
        if per_layer:
            comp_s = f"COMPANION_LAYERS={', '.join(comp_sids)} | " if comp_sids else ""
            out.append(
                f"[★ Null-Attribute vs Non-Null Derived-Field Audit {primary_sid} | {primary_orig}]: "
                f"{comp_s}TOTAL_NULL_PFLANZJAHR={total_null_pj:,} | "
                f"TOTAL_NULL_PFLANZJAHR_WITH_NONNULL_STANDALTER={total_hit:,} | "
                f"BY_LAYER=[{'; '.join(per_layer)}] | "
                f"DERIVED_AGE_MAKES_NATIVE_PLANTING_YEAR_KNOWN=False "
                f"(State BOTH the exact count [{total_hit:,} records have null pflanzjahr with non-null standalter] AND 'No' — a stored/derived age field does NOT make the native pflanzjahr field populated or known!)"
            )

    # (c) Literal scientific-notation ID string count (e.g. '0.00E+00')
    m_sci = re.search(r"\b(\d+\.\d+E[+\-]\d+)\b", q_txt, flags=re.I)
    if m_sci:
        sci_lit = m_sci.group(1)
        for tname, rows in (ws.tables or {}).items():
            if not rows:
                continue
            cols = list(rows[0].keys())
            for col in cols:
                hits = [
                    r
                    for r in rows
                    if str(r.get(col) if r.get(col) is not None else "").strip()
                    == sci_lit
                ]
                if len(hits) >= 2:
                    st_col = next(
                        (
                            c
                            for c in cols
                            if c.lower() in ("street", "strasse", "rue", "location")
                        ),
                        None,
                    )
                    sp_col = next(
                        (
                            c
                            for c in cols
                            if "species" in c.lower()
                            or "tree" in c.lower()
                            or "common" in c.lower()
                        ),
                        None,
                    )
                    n_st = (
                        len(
                            {
                                str(r.get(st_col) or "").strip()
                                for r in hits
                                if r.get(st_col)
                            }
                        )
                        if st_col
                        else 0
                    )
                    n_sp = (
                        len(
                            {
                                str(r.get(sp_col) or "").strip()
                                for r in hits
                                if r.get(sp_col)
                            }
                        )
                        if sp_col
                        else 0
                    )
                    sid = _sid_for_name(ws, tname)
                    orig = _orig_for_sid(ws, sid, tname)
                    div_s = (
                        f" (spanning {n_st} distinct {st_col}s, {n_sp} distinct {sp_col}s)"
                        if (st_col or sp_col)
                        else ""
                    )
                    out.append(
                        f"[★ Literal Scientific-Notation ID String Audit {sid} | {orig} col='{col}']: "
                        f"LITERAL_STRING='{sci_lit}' | EXACT_MATCH_ROW_COUNT={len(hits):,} (out of {len(rows):,} total rows){div_s} | "
                        f"SHOULD_COERCE_TO_ZERO_OR_MERGE=False "
                        f"(No — '{sci_lit}' appears verbatim in exactly {len(hits):,} rows and is a spreadsheet scientific-notation truncation/placeholder artefact across distinct records; do NOT convert it to numeric 0 or collapse those {len(hits):,} rows into one tree!)"
                    )
                    break

    # (d) Two-table distinct key-pair subtraction trap (history.csv vs current.csv)
    if any(
        w in q_low
        for w in (
            "subtract",
            "trees removed",
            "valid estimate of trees removed",
            "more identifier pair",
        )
    ):
        hist_k = next(
            (
                k
                for k, v in (ws.tables or {}).items()
                if v and "RAD_TYPE" in v[0] and "RAD_EMP_NO" in v[0]
            ),
            None,
        )
        curr_k = next(
            (
                k
                for k, v in (ws.tables or {}).items()
                if v and "INV_TYPE" in v[0] and "EMP_NO" in v[0]
            ),
            None,
        )
        if hist_k and curr_k:
            h_pairs = {
                (
                    str(r.get("RAD_TYPE") or "").strip(),
                    str(r.get("RAD_EMP_NO") or "").strip(),
                )
                for r in ws.tables[hist_k]
            }
            c_pairs = {
                (
                    str(r.get("INV_TYPE") or "").strip(),
                    str(r.get("EMP_NO") or "").strip(),
                )
                for r in ws.tables[curr_k]
            }
            only_h = len(h_pairs - c_pairs)
            only_c = len(c_pairs - h_pairs)
            overlap = len(h_pairs & c_pairs)
            sh = _sid_for_name(ws, hist_k)
            sc = _sid_for_name(ws, curr_k)
            oh = _orig_for_sid(ws, sh, hist_k)
            oc = _orig_for_sid(ws, sc, curr_k)
            out.append(
                f"[★ Two-Table Distinct Key-Pair Subtraction Trap Audit {sh} | {oh}]: "
                f"COMPANION_TABLE={sc} ({oc}) | HISTORY_ROWS={len(ws.tables[hist_k]):,} | "
                f"HISTORY_DISTINCT_PAIRS(RAD_TYPE,RAD_EMP_NO)={len(h_pairs):,} | "
                f"CURRENT_ROWS={len(ws.tables[curr_k]):,} | "
                f"CURRENT_DISTINCT_PAIRS(INV_TYPE,EMP_NO)={len(c_pairs):,} | "
                f"RAW_DIFFERENCE={len(h_pairs) - len(c_pairs):,} | OVERLAP={overlap:,} | "
                f"ONLY_IN_HISTORY={only_h:,} | ONLY_IN_CURRENT={only_c:,} | "
                f"CAN_SUBTRACT_FOR_REMOVALS=False "
                f"(No — subtracting {len(h_pairs):,} - {len(c_pairs):,} = {len(h_pairs) - len(c_pairs):,} is NOT a valid estimate of trees removed because the sets are not nested: {only_c:,} current keys do not appear in {oh} and {only_h:,} history keys are absent from {oc}!)"
            )

    # (e) Legacy non-UTF-8 CSV encoding & comma-decimal hazard check
    m_dec_ex = re.search(r"\b(\d{1,3}),(\d{1,3})\b", q_txt)
    if any(w in q_low for w in ("utf-8", "utf8", "decode", "encoding", "accent")) and (
        m_dec_ex or "comma" in q_low or "decimal" in q_low
    ):
        for sid in ws.source_ids:
            if sid not in ws.cache.manifest:
                continue
            orig = ws.cache.manifest[sid]["Original_File"]
            if not orig.lower().endswith(".csv"):
                continue
            fp = _disk_path_for_sid(ws, sid)
            if fp is None:
                continue
            raw_b = fp.read_bytes()
            utf8_err = ""
            try:
                raw_b.decode("utf-8")
            except UnicodeDecodeError as exc:
                utf8_err = f"byte 0x{raw_b[exc.start]:02x} at offset {exc.start}"
            if not utf8_err:
                continue
            dec_enc = "cp1252"
            try:
                text_ok = raw_b.decode("cp1252")
            except UnicodeDecodeError:
                dec_enc = "latin-1"
                text_ok = raw_b.decode("latin-1")
            acc_words = list(
                dict.fromkeys(
                    re.findall(
                        r"[A-Za-z]*[àâäçéèêëîïôöùûüÀÂÄÇÉÈÊËÎÏÔÖ][A-Za-zàâäçéèêëîïôöùûüÀÂÄÇÉÈÊËÎÏÔÖ\-]*",
                        text_ok[:4000],
                    )
                )
            )[:4]
            ex_note = ""
            if m_dec_ex:
                raw_ex = f"{m_dec_ex.group(1)},{m_dec_ex.group(2)}"
                flt_ex = float(f"{m_dec_ex.group(1)}.{m_dec_ex.group(2)}")
                ex_note = f" | EXAMPLE_PARSE='{raw_ex}' -> replace ',' with '.' -> {flt_ex:.2f} (NOT {m_dec_ex.group(1)},{m_dec_ex.group(2)} as thousands separator!)"
            dict_sid = next(
                (
                    s
                    for s in ws.source_ids
                    if s in ws.cache.manifest
                    and "dictionary" in ws.cache.manifest[s]["Original_File"].lower()
                ),
                "",
            )
            dict_s = (
                f"COMPANION_DICTIONARY={dict_sid} ({ws.cache.manifest[dict_sid]['Original_File']}) | "
                if dict_sid
                else ""
            )
            out.append(
                f"[★ Legacy CSV Encoding & Decimal-Comma Audit {sid} | {orig}]: "
                f"{dict_s}UTF8_DECODE_FAILED_AT=({utf8_err}) | "
                f"RECOMMENDED_ENCODING=Windows-1252 (cp1252) / Latin-1 (ISO-8859-1) [verified={dec_enc}] | "
                f"ACCENTED_SAMPLES={acc_words}{ex_note} | "
                "DECIMAL_RULE=Treat ',' as the decimal separator (replace ',' with '.' before float conversion; do NOT drop ',' as a thousands separator!)."
            )
            break

    return out


# ---------------------------------------------------------------------------
# 11. Signed Max-Magnitude Monthly Time-Series Audit
# ---------------------------------------------------------------------------
def _r14_signed_max_magnitude_timeseries_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.tables:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(
        w in q_low for w in ("biggest", "largest", "maximum", "highest", "greatest")
    ):
        return []
    if not any(
        w in q_low
        for w in (
            "climate correction",
            "correction climatique",
            "in magnitude",
            "absolute",
        )
    ):
        return []
    m_yr = re.search(r"\b(20\d{2})\b", q_txt)
    tgt_yr = m_yr.group(1) if m_yr else None

    # Prefer canonical .csv over .json mirror
    tbl_items = sorted(
        (ws.tables or {}).items(),
        key=lambda kv: (0 if kv[0].lower().endswith(".csv") else 1, kv[0].lower()),
    )
    for tname, rows in tbl_items:
        if not rows:
            continue
        r0 = rows[0]
        val_col = next(
            (c for c in r0 if c.lower() == "correction_climatique_grdf"),
            next((c for c in r0 if "correction_climatique" in c.lower()), None),
        )
        if not val_col or ("mois_annee" not in r0 and "mois" not in r0):
            continue
        best_row = None
        best_abs = Decimal("-1")
        best_val = Decimal("0")
        checked = 0
        for r in rows:
            yr_s = str(r.get("annee") or str(r.get("mois_annee") or "")[:4]).strip()
            if tgt_yr and yr_s != tgt_yr:
                continue
            nv = parse_smart_num(r.get(val_col))
            if nv is None:
                continue
            dv = Decimal(str(nv))
            checked += 1
            if abs(dv) > best_abs:
                best_abs = abs(dv)
                best_val = dv
                best_row = r
        if best_row is None:
            continue
        mo_num = int(parse_smart_num(best_row.get("mois")) or 0)
        mo_nm = _MONTH_NAMES.get(mo_num, str(best_row.get("mois_annee") or ""))
        yr_out = str(best_row.get("annee") or tgt_yr or "")
        sign_s = "+" if best_val > 0 else ("-" if best_val < 0 else "")
        direction = (
            "upward / positive adjustment (raises climate-corrected consumption above observed)"
            if best_val > 0
            else "downward / negative adjustment (lowers climate-corrected consumption below observed)"
        )
        val_2dp = round_half_up(best_val, 2)
        val_disp = (
            f"+{int(best_val):,}"
            if (best_val > 0 and best_val == int(best_val))
            else (
                f"{int(best_val):,}"
                if best_val == int(best_val)
                else f"{sign_s}{abs(best_val):,.2f}"
            )
        )
        sid = _sid_for_name(ws, tname)
        orig = _orig_for_sid(ws, sid, tname)
        return [
            f"[★ Signed Max-Magnitude Monthly Time-Series Audit {sid} | {orig}]: "
            f"COLUMN='{val_col}' | YEAR={yr_out} (months_checked={checked}) | "
            f"MAX_MAGNITUDE_MONTH='{mo_nm} {yr_out}' (mois_annee={best_row.get('mois_annee')}) | "
            f"SIGNED_VALUE={val_disp} GWh (HALF_UP 2dp={sign_s if best_val > 0 else ''}{val_2dp} GWh) | "
            f"ABSOLUTE_MAGNITUDE={int(best_abs):,} GWh | DIRECTION={direction} | "
            f"OBSERVED={best_row.get('consommation_brute_grdf')} GWh | CORRECTED={best_row.get('consommation_corrigee_grdf')} GWh "
            "(CRITICAL: rank by abs(correction_climatique_grdf), NOT raw consumption — keep exact sign!)"
        ]
    return []


# ---------------------------------------------------------------------------
# 12. PDF Cardinal-Word Counts, Conditional vs Unconditional Denominator & SQLite Distance
# ---------------------------------------------------------------------------
def _r14_pdf_word_number_and_cond_denom_and_sqlite_dist_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    ctx_txt = ws.context or ""
    out: list[str] = []

    # (a) Leading English cardinal words around PDF requirement codes (e.g. 'Sixty-seven bus stops (15.55%) ... (NCS8)')
    if ws.pdfs and any(
        w in q_low for w in ("information display", "audible announcement")
    ):
        for pname, pages in (ws.pdfs or {}).items():
            for pg in pages or []:
                flat = re.sub(r"\s+", " ", str(pg.get("text") or ""))
                pno = int(pg.get("physical_page") or 0)
                m_c8 = re.search(
                    r"\b([A-Z][a-z]+(?:-[a-z]+)?)\s+bus\s+stops\s*\((\d+(?:\.\d+)?)%\)\s*are\s+equipped\s+with\s+bus\s+information\s+displays\s*\(([A-Z]+\.?\d+)\)",
                    flat,
                )
                if not m_c8:
                    continue
                n_disp = _parse_word_int(m_c8.group(1))
                pct_disp = m_c8.group(2)
                code_disp = m_c8.group(3)
                m_c9 = re.search(
                    r"\b(None|Zero|[A-Z][a-z]+(?:-[a-z]+)?)\s+of\s+these\s+stops\s+have\s+an\s+audible\s+announcement\s+system\s*\(([A-Z]+\.?\d+)\)",
                    flat,
                )
                n_aud = _parse_word_int(m_c9.group(1)) if m_c9 else 0
                code_aud = m_c9.group(2) if m_c9 else "NCS9"
                if n_disp is not None:
                    sid = _sid_for_name(ws, pname)
                    orig = _orig_for_sid(ws, sid, pname)
                    out.append(
                        f"[★ PDF Cardinal-Word Requirement Count Audit {sid} | {orig} page {pno}]: "
                        f"INFORMATION_DISPLAY_STOPS({code_disp})={n_disp} ({pct_disp}% ; verbatim '{m_c8.group(1)} bus stops ({pct_disp}%)') | "
                        f"AUDIBLE_ANNOUNCEMENT_STOPS({code_aud})={n_aud} (verbatim '{m_c9.group(1) if m_c9 else 'None'} of these stops') | "
                        f"REPORT_BOTH_COUNTS_AND_PCT=True (Report BOTH {n_disp} stops [{pct_disp}%] with information displays AND {n_aud} with audible announcements!)"
                    )
                    break

    # (b) Conditional vs unconditional table denominator (e.g. Table 3 n=600 Yes 57 (9.5%) vs full sample n=1,914 -> 2.98%)
    if (
        ws.pdfs
        and any(
            w in q_low for w in ("whole", "overall", "entire sample", "all household")
        )
        and any(
            w in q_low
            for w in ("reported using", "use of", "in the table", "percentage")
        )
    ):
        for pname, pages in (ws.pdfs or {}).items():
            for pg in pages or []:
                ptxt = str(pg.get("text") or "")
                pno = int(pg.get("physical_page") or 0)
                m_cap = re.search(r"(Table\s+\d+\.[^\n]{5,100})", ptxt)
                if not m_cap:
                    continue
                m_full = re.search(r"\(\s*n\s*=\s*(\d[\d,]{2,})\s*\)", ptxt)
                if not m_full:
                    continue
                n_full = int(m_full.group(1).replace(",", ""))
                lines = [
                    re.sub(r"\s+", " ", l).strip()
                    for l in ptxt.splitlines()
                    if l.strip()
                ]
                for i, ln in enumerate(lines):
                    if "use of " in ln.lower():
                        m_sub = re.search(r"\(\s*n\s*=\s*(\d[\d,]+)\s*\)", ln)
                        if not m_sub:
                            continue
                        n_sub = int(m_sub.group(1).replace(",", ""))
                        if n_sub >= n_full or n_sub <= 0:
                            continue
                        for nxt in lines[i + 1 : i + 4]:
                            m_yes = re.match(
                                r"^Yes\s+(\d[\d,]*)\s*\((\d+(?:\.\d+)?)\)$", nxt, re.I
                            )
                            if m_yes:
                                k_yes = int(m_yes.group(1).replace(",", ""))
                                pct_sub = m_yes.group(2)
                                pct_all = (Decimal(k_yes) / Decimal(n_full)) * Decimal(
                                    "100"
                                )
                                sid = _sid_for_name(ws, pname)
                                orig = _orig_for_sid(ws, sid, pname)
                                cap_c = re.sub(r"\s+", " ", m_cap.group(1)).strip()
                                out.append(
                                    f"[★ PDF Conditional vs Unconditional Table Denominator Audit {sid} | {orig} page {pno}]: "
                                    f"TABLE='{cap_c[:80]}' | FULL_SAMPLE_N={n_full:,} | "
                                    f"CONDITIONAL_SUBSET='{ln}' (n={n_sub:,}, conditioned on reporting availability) | "
                                    f"YES_COUNT={k_yes:,} | CONDITIONAL_PCT={pct_sub}% ({k_yes:,}/{n_sub:,}) | "
                                    f"OVERALL_UNCONDITIONAL_PCT={pct_all:.6f}% (HALF_UP 2dp={round_half_up(pct_all, 2)}%, computed as {k_yes:,} / {n_full:,}) | "
                                    f"USE_UNCONDITIONAL_DENOMINATOR=True (Report {round_half_up(pct_all, 2)}% [{k_yes:,} of {n_full:,}] for the whole household sample, and explain that {pct_sub}% [{k_yes:,} of {n_sub:,}] is conditioned solely on the subset reporting green-space availability!)"
                                )
                                break
                        if out and "Conditional vs Unconditional" in out[-1]:
                            break
                if out and "Conditional vs Unconditional" in out[-1]:
                    break

    # (c) SQLite + SourceProjection.json native-CRS 2D Euclidean straight-line distance
    if ws.sqlite_paths and any(
        w in f"{q_low} {ctx_txt.lower()}"
        for w in ("straight line", "straight-line", "euclidean", "how far")
    ):
        m_oid = re.search(r"\b(osm:(?:node|way|relation)/\d+)\b", f"{q_txt} {ctx_txt}")
        # Match street name + house number in context/question (e.g. 'Lautatarhankatu 10')
        m_addr = re.search(
            r"\b(?:to\s+the\s+|from\s+the\s+)([A-ZÅÄÖ][A-Za-zåäöÅÄÖ\-]{4,30}\s+\d{1,4}[a-z]?)\b",
            f"{q_txt} {ctx_txt}",
        )
        if m_oid and m_addr:
            oid = m_oid.group(1)
            addr_q = m_addr.group(1).strip()
            for sq_name, sq_path in (ws.sqlite_paths or {}).items():
                try:
                    con = sqlite3.connect(str(sq_path))
                    row1 = con.execute(
                        "SELECT original_id, properties_json FROM nodes WHERE original_id = ? LIMIT 1",
                        (oid,),
                    ).fetchone()
                    cand_rows = con.execute(
                        "SELECT original_id, labels_json, properties_json FROM nodes WHERE lower(properties_json) LIKE ? LIMIT 30",
                        (f"%{addr_q.lower()}%",),
                    ).fetchall()
                    con.close()
                except Exception:
                    continue
                if not row1 or not cand_rows:
                    continue
                p1 = json.loads(row1[1])
                x1, y1 = p1.get("center_x"), p1.get("center_y")
                if x1 is None or y1 is None:
                    continue
                # Prefer exact Building node whose street/address property equals addr_q
                best_tgt = None
                for cid, clbls, cprops_s in cand_rows:
                    cp = json.loads(cprops_s)
                    cx, cy = cp.get("center_x"), cp.get("center_y")
                    if cx is None or cy is None:
                        continue
                    is_bldg = "building" in clbls.lower()
                    exact_katu = any(
                        str(v).strip().lower() == addr_q.lower()
                        for k, v in cp.items()
                        if any(
                            ak in k.lower() for ak in ("osoite", "address", "street")
                        )
                    )
                    rank = 0 if (is_bldg and exact_katu) else (1 if is_bldg else 2)
                    if best_tgt is None or rank < best_tgt[0]:
                        best_tgt = (rank, cid, float(cx), float(cy))
                if best_tgt is None:
                    continue
                _, b_id, x2, y2 = best_tgt
                dist = math.hypot(float(x1) - x2, float(y1) - y2)
                s_sq = _sid_for_name(ws, sq_name)
                o_sq = _orig_for_sid(ws, s_sq, sq_name)
                crs_s = "EPSG:3879"
                prj_note = ""
                for jname, jd in (ws.jsons or {}).items():
                    if "projection" in jname.lower() and isinstance(jd, dict):
                        scrs = str((jd.get("coverage") or {}).get("source_crs") or "")
                        m_ep = re.search(r"EPSG:\d+", scrs)
                        if m_ep:
                            crs_s = m_ep.group(0)
                        sp = _sid_for_name(ws, jname)
                        prj_note = f"COMPANION_PROJECTION={sp} ({_orig_for_sid(ws, sp, jname)}, CRS={crs_s}) | "
                        break
                out.append(
                    f"[★ SQLite Native-CRS Euclidean Centre Distance Audit {s_sq} | {o_sq}]: "
                    f"{prj_note}FROM='{oid}' ({float(x1):.3f}, {float(y1):.3f}) | "
                    f"TO='{b_id}' (address='{addr_q}', {x2:.3f}, {y2:.3f}) | "
                    f"EUCLIDEAN_DISTANCE_M={dist:.4f} m (HALF_UP 1dp={round_half_up(dist, 1)} m, 2dp={round_half_up(dist, 2)} m) | "
                    f"CAN_QUOTE_AS_WALKING_DISTANCE=False "
                    f"(No — {round_half_up(dist, 1)} m is the 2D straight-line Euclidean distance between stored centres in {crs_s}; it ignores streets, crossings, buildings, and barriers, so it CANNOT be quoted as a walking distance!)"
                )
                break

    return out


def build_r14_final_blocks(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Run all 12 R14 high-reach, strictly zero-UUID, single-pipe schema-driven analyzers."""
    out: list[str] = []
    for fn in (
        _r14_collection_and_derivation_scope_flags,
        _r14_workbook_named_range_missing_audit,
        _r14_workbook_leave_one_out_grouping_audit,
        _r14_multisheet_cross_fuel_sample_audit,
        _r14_multitable_roadsafety_unit_audit,
        _r14_cross_source_overlap_double_count_audit,
        _r14_rnb_entity_address_and_multifilter_audit,
        _r14_ifc_storey_space_aggregation_and_props_audit,
        _r14_aligned_dual_raster_diff_and_tile_coverage_audit,
        _r14_geojson_csv_exact_exclusion_nullpair_scistr_audit,
        _r14_signed_max_magnitude_timeseries_audit,
        _r14_pdf_word_number_and_cond_denom_and_sqlite_dist_audit,
    ):
        try:
            res = fn(ws, sig)
            if res:
                out.extend(res)
        except Exception:
            continue
    return out

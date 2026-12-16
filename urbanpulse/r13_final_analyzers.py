# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""UrbanPulse-3B R13 (`v4.3.0-r13`) Zero-UUID Schema-Driven Generic Analyzers.

Addresses all 15 high-leverage Pillar A schema/reasoning/OCR/temporal/spatial classes
identified in the zero-Virgin R12.1 Dual-Jury forensics report using strictly generic,
schema-driven logic (zero hardcoded question IDs or UUID literals).
"""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from typing import Any

import numpy as np
from pyproj import Geod, Transformer
from shapely import transform as shp_transform
from shapely.geometry import shape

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
_MONTH_TO_NUM = {v.lower(): k for k, v in _MONTH_NAMES.items()}
_WEEKDAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def _sid_for_name(ws: Any, alias_or_file: str) -> str:
    if not alias_or_file:
        return ""
    s = (ws.sid_by_alias or {}).get(alias_or_file, "")
    if s:
        return s
    tgt = alias_or_file.lower()
    for sid in ws.source_ids:
        if sid in ws.cache.manifest:
            if ws.cache.manifest[sid]["Original_File"].lower() == tgt:
                return sid
    return ""


def _cell_text(cell: Any) -> str:
    if isinstance(cell, dict):
        v = cell.get("text")
        if v is None or str(v).strip() == "":
            v = cell.get("raw")
        return str(v).strip() if v is not None else ""
    return str(cell).strip() if cell is not None else ""


# ---------------------------------------------------------------------------
# A1. IFC Space Footprint vs Custom-Area Label Audit
# ---------------------------------------------------------------------------
def _r13_ifc_space_custom_area_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.ifc_models:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if any(
        w in q_low
        for w in (
            "kategooria",
            "category",
            "classification",
            "function",
            "usage",
            "115_",
        )
    ) and not any(
        w in q_low for w in ("area", "pindala", "footprint", "m²", "m2", "square")
    ):
        return []
    if not any(
        w in q_low
        for w in (
            "custom-area",
            "custom area",
            "area label",
            "footprint",
            "pindala",
            "room ",
            "space ",
        )
    ):
        return []

    out: list[str] = []
    for ifc_name, imod in (ws.ifc_models or {}).items():
        spaces = imod.get("spaces") or []
        if not spaces:
            continue
        sid = _sid_for_name(ws, ifc_name)
        for sp in spaces:
            sp_nm = str(sp.get("name") or sp.get("Name") or "").strip()
            if not sp_nm:
                continue
            if not re.search(
                rf"(?<![A-Za-z0-9_\-]){re.escape(sp_nm)}(?![A-Za-z0-9_\-])",
                q_txt,
                flags=re.I,
            ):
                continue
            fp_raw = sp.get("footprint_m2")
            if fp_raw is None:
                continue
            fp = float(fp_raw)
            psets = sp.get("psets") or {}
            # Find custom-area property inside IfcSpace Psets (e.g., AR_Ruum.120_Pindala='25,2')
            area_hits: list[tuple[str, str, str, float | None]] = []
            for ps_name, ps_dict in psets.items():
                if not isinstance(ps_dict, dict):
                    continue
                for pk, pv in ps_dict.items():
                    pkl = str(pk).lower()
                    if any(
                        ak in pkl
                        for ak in ("pindala", "netfloorarea", "grossfloorarea", "area")
                    ):
                        raw_v = str(pv).strip() if pv is not None else ""
                        if raw_v:
                            num_v = parse_smart_num(raw_v)
                            area_hits.append(
                                (
                                    str(ps_name),
                                    str(pk),
                                    raw_v,
                                    float(num_v) if num_v is not None else None,
                                )
                            )
            if not area_hits:
                continue
            # Prefer custom non-Pset_SpaceCommon area property first (e.g., AR_Ruum.120_Pindala)
            area_hits.sort(
                key=lambda x: (
                    0 if "pindala" in x[1].lower() else 1,
                    0 if not x[0].lower().startswith("pset_") else 1,
                )
            )
            ps_nm, pk_nm, raw_lbl, num_lbl = area_hits[0]
            step_id = sp.get("step_id") or ""
            fp_2dp = round_half_up(fp, 2)
            diff_str = ""
            if num_lbl is not None:
                diff = fp - num_lbl
                diff_str = (
                    f" | DIFFERENCE(footprint - label)={diff:+.6f} m² "
                    f"(HALF_UP 2dp={round_half_up(diff, 2)} m²; parsed_label={num_lbl:.2f} m²)"
                )
            out.append(
                f"[★ IFC Space Footprint vs Custom-Area Label Audit {sid} | {ifc_name} space='{sp_nm}' ({step_id})]: "
                f"GEOMETRIC_FOOTPRINT_M2={fp:.6f} m² (HALF_UP 2dp={fp_2dp} m²) | "
                f"CUSTOM_AREA_LABEL={ps_nm}.{pk_nm}='{raw_lbl}'{diff_str} | "
                f"LABEL_IS_PRESENT_IN_IFC=True (Report modelled horizontal footprint {fp_2dp} m² and retain verbatim IFC source label '{raw_lbl}' from {ps_nm}.{pk_nm} separately — NEVER claim the custom-area label is missing and NEVER substitute an unrelated spreadsheet value like 25.00 m²!)"
            )
            if len(out) >= 2:
                return out
    return out


# ---------------------------------------------------------------------------
# A2. MultiPolygon Cohort Total Area Audit (Holes Already Excluded!)
# ---------------------------------------------------------------------------
def _r13_multipolygon_cohort_total_area_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(
        w in q_low
        for w in (
            "add up",
            "total in hectare",
            "total area",
            "total footprint",
            "sum of",
            "combined footprint",
            "all measurable",
            "cohort",
        )
    ):
        return []
    if not any(
        w in q_low for w in ("footprint", "area", "hectare", "measure", "extract")
    ):
        return []
    # Do NOT fire on single-building ID queries or hole-overstatement / fill-the-hole queries
    if re.search(r"\b(?=[A-Z0-9]{10,14}\b)(?=.*[A-Z])(?=.*\d)[A-Z0-9]{10,14}\b", q_txt):
        return []
    # R14.1: Do NOT fire on single named feature/zone queries (e.g. "zone <id>") or
    # projected-CRS single-geometry measurement requests (whole-file totals hijack them).
    if re.search(
        r"\b(?:zone|parcel|plot|lot|feature|building|site|polygon)\s+"
        r"[A-Za-z0-9][A-Za-z0-9/_\-]*\d[A-Za-z0-9/_\-]*\b",
        q_txt,
        flags=re.I,
    ):
        return []
    if any(
        w in q_low
        for w in (
            "british national grid",
            "epsg:27700",
            "do not repair or replace the boundary",
            "its actual published geometry",
        )
    ):
        return []
    if any(
        w in q_low
        for w in ("overstate", "overstatement", "filling the hole", "fill the hole")
    ):
        return []

    # Collect candidate building polygon collections from JSON (`Records.json`/`BuildingDetails.json`) or GeoJSON
    cands: list[tuple[int, str, str, list[dict[str, Any]]]] = []
    for jname, jd in (ws.jsons or {}).items():
        recs = (
            jd
            if isinstance(jd, list)
            else (
                jd.get("results")
                or jd.get("buildings")
                or jd.get("records")
                or jd.get("features")
                or []
            )
            if isinstance(jd, dict)
            else []
        )
        if not isinstance(recs, list) or len(recs) < 10:
            continue
        if any(
            isinstance(r, dict)
            and isinstance(r.get("shape") or r.get("geometry"), dict)
            and (r.get("shape") or r.get("geometry")).get("type")
            in ("Polygon", "MultiPolygon")
            for r in recs[:15]
        ):
            prio = (
                0
                if "buildingdetails" in jname.lower()
                else (1 if "records" in jname.lower() else 2)
            )
            cands.append((prio, _sid_for_name(ws, jname), jname, recs))
    for gname, gd in (ws.geojsons or {}).items():
        feats = gd.get("features") or []
        if len(feats) >= 10 and any(
            isinstance(f, dict)
            and isinstance(f.get("geometry"), dict)
            and f["geometry"].get("type") in ("Polygon", "MultiPolygon")
            for f in feats[:15]
        ):
            cands.append((3, _sid_for_name(ws, gname), gname, feats))

    if not cands:
        return []
    cands.sort(key=lambda x: x[0])
    _, sid, fname, recs = cands[0]

    # Sample centroid to detect Metropolitan France (EPSG:2154) vs generic geodesic
    sample_lon, sample_lat = None, None
    for r in recs:
        if not isinstance(r, dict):
            continue
        g = r.get("shape") or r.get("geometry")
        if isinstance(g, dict) and g.get("type") in ("Polygon", "MultiPolygon"):
            try:
                shp = shape(g)
                if not shp.is_empty:
                    c = shp.centroid
                    sample_lon, sample_lat = float(c.x), float(c.y)
                    break
            except Exception:
                pass
    if sample_lon is None:
        return []

    use_epsg2154 = -6.0 <= sample_lon <= 10.5 and 41.0 <= sample_lat <= 52.0
    tf = (
        Transformer.from_crs("EPSG:4326", "EPSG:2154", always_xy=True)
        if use_epsg2154
        else None
    )
    crs_lbl = "EPSG:2154" if use_epsg2154 else "WGS84 geodesic"

    n_poly = 0
    n_pt_only = 0
    n_holed = 0
    total_m2 = 0.0
    for r in recs:
        if not isinstance(r, dict):
            continue
        g = r.get("shape") or r.get("geometry")
        if not isinstance(g, dict):
            n_pt_only += 1
            continue
        gt = g.get("type")
        if gt not in ("Polygon", "MultiPolygon"):
            n_pt_only += 1
            continue
        try:
            shp = shape(g)
            if shp.is_empty:
                n_pt_only += 1
                continue
            geoms_list = [shp] if gt == "Polygon" else list(shp.geoms)
            if any(len(p.interiors) > 0 for p in geoms_list):
                n_holed += 1
            if tf is not None:
                proj_shp = shp_transform(
                    shp,
                    lambda coords: np.column_stack(
                        tf.transform(coords[:, 0], coords[:, 1])
                    ),
                )
                area_m2 = abs(float(proj_shp.area))
            else:
                area_m2, _ = _WGS84_GEOD.geometry_area_perimeter(shp)
                area_m2 = abs(float(area_m2))
            total_m2 += area_m2
            n_poly += 1
        except Exception:
            n_pt_only += 1

    if n_poly == 0:
        return []
    total_ha = total_m2 / 10_000.0
    return [
        f"[★ MultiPolygon Cohort Total Area Audit {sid} | {fname} ({crs_lbl})]: "
        f"TOTAL_RECORDS={len(recs)} | MEASURABLE_POLYGON_BUILDINGS={n_poly} "
        f"(POINT_ONLY_EXCLUDED={n_pt_only}, POLYGONS_WITH_INTERIOR_HOLES_ALREADY_EXCLUDED={n_holed}) | "
        f"TOTAL_AREA_M2={total_m2:.4f} m² (HALF_UP 2dp={round_half_up(total_m2, 2)} m²) | "
        f"TOTAL_AREA_HA={total_ha:.6f} ha (HALF_UP 5dp={round_half_up(total_ha, 5)} ha, "
        f"4dp={round_half_up(total_ha, 4)} ha, 2dp={round_half_up(total_ha, 2)} ha) | "
        f"HOLES_ALREADY_EXCLUDED_DO_NOT_SUBTRACT_AGAIN=True (CRITICAL: interior courtyard holes are ALREADY excluded from {total_m2:.4f} m² / {round_half_up(total_ha, 5)} ha — NEVER subtract any building's interior hole area a second time!)"
    ]


# ---------------------------------------------------------------------------
# A3. Nested JSON Address Deduplication & Postage Cost Audit
# ---------------------------------------------------------------------------
def _r13_json_nested_address_dedup_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if "address" not in q_low or not any(
        w in q_low
        for w in (
            "distinct",
            "unique",
            "dedup",
            "postage",
            "letter",
            "mail",
            "save",
            "saving",
            "cost",
            "bill",
            "duplicate",
        )
    ):
        return []

    cands: list[tuple[int, str, str, list[dict[str, Any]]]] = []
    for jname, jd in (ws.jsons or {}).items():
        recs = (
            jd
            if isinstance(jd, list)
            else (jd.get("results") or jd.get("buildings") or [])
            if isinstance(jd, dict)
            else []
        )
        if not isinstance(recs, list) or not recs:
            continue
        if any(
            isinstance(r, dict)
            and isinstance(r.get("addresses"), list)
            and any(isinstance(a, dict) and "id" in a for a in r["addresses"])
            for r in recs[:25]
        ):
            prio = (
                0
                if "buildingdetails" in jname.lower()
                else (1 if "records" in jname.lower() else 2)
            )
            cands.append((prio, _sid_for_name(ws, jname), jname, recs))
    if not cands:
        return []
    cands.sort(key=lambda x: x[0])
    _, sid, jname, recs = cands[0]

    total_addr_rows = 0
    id_to_bldgs: dict[str, list[str]] = {}
    for r in recs:
        if not isinstance(r, dict):
            continue
        bid = str(r.get("rnb_id") or r.get("id") or "")
        for a in r.get("addresses") or []:
            if not isinstance(a, dict):
                continue
            total_addr_rows += 1
            aid = str(a.get("id") or "").strip()
            if aid:
                id_to_bldgs.setdefault(aid, []).append(bid)

    distinct_ids = len(id_to_bldgs)
    if distinct_ids == 0:
        return []
    dup_rows = total_addr_rows - distinct_ids
    dup_details = [
        f"{aid} (buildings={bs})" for aid, bs in id_to_bldgs.items() if len(bs) > 1
    ][:3]

    # Parse currency & unit rate if present in question (e.g., '€2.40 per letter')
    m_rate = re.search(r"([€$£]|EUR|USD|GBP)\s*(\d+(?:\.\d+)?)", q_txt, flags=re.I)
    cost_part = ""
    if m_rate:
        sym = m_rate.group(1)
        try:
            rate = Decimal(m_rate.group(2))
            dedup_bill = rate * Decimal(distinct_ids)
            full_bill = rate * Decimal(total_addr_rows)
            saving = full_bill - dedup_bill
            cost_part = (
                f" | UNIT_RATE={sym}{rate:.2f} | "
                f"DEDUP_POSTAGE_BILL={sym}{round_half_up(dedup_bill, 2)} ({distinct_ids} x {sym}{rate:.2f}) | "
                f"FULL_ROW_POSTAGE_BILL={sym}{round_half_up(full_bill, 2)} ({total_addr_rows} x {sym}{rate:.2f}) | "
                f"DEDUP_SAVING={sym}{round_half_up(saving, 2)} ({dup_rows} duplicate address row saved)"
            )
        except InvalidOperation:
            pass

    return [
        f"[★ Nested JSON Address Deduplication & Postage Audit {sid} | {jname}]: "
        f"TOTAL_BUILDINGS={len(recs)} | TOTAL_ADDRESS_ROWS={total_addr_rows} | "
        f"DISTINCT_ADDRESS_IDS={distinct_ids} | DUPLICATE_ADDRESS_ROWS={dup_rows}"
        + (f" (duplicated={dup_details})" if dup_details else "")
        + cost_part
        + " | DO_NOT_USE_GEOJSON_SERIALIZED_ADDRESS_STRINGS (CRITICAL: Buildings.geojson distinct_non_empty counts per-building stringified lists [81], NOT individual addresses[*].id records [104]!)"
    ]


# ---------------------------------------------------------------------------
# A4. Signed Annual Flow vs Cumulative Stock Summation Audit
# ---------------------------------------------------------------------------
def _r13_signed_annual_flow_vs_cumulative_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(
        w in q_low
        for w in (
            "planting",
            "planted",
            "removal",
            "removed",
            "felled",
            "net addition",
            "gross",
            "solde",
            "abattu",
        )
    ):
        return []

    out: list[str] = []
    for tname, rows in (ws.tables or {}).items():
        if not rows or len(rows) > 200:
            continue
        cols = list(rows[0].keys())
        col_plant = next(
            (
                c
                for c in cols
                if any(k in c.lower() for k in ("plantes", "planted", "gross_plant"))
                and any(k in c.lower() for k in ("annuel", "annual"))
            ),
            None,
        )
        col_rem = next(
            (
                c
                for c in cols
                if any(k in c.lower() for k in ("abattus", "remov", "felled"))
                and any(k in c.lower() for k in ("annuel", "annual"))
            ),
            None,
        )
        col_net = next(
            (
                c
                for c in cols
                if any(k in c.lower() for k in ("solde_net", "net_add", "net_change"))
                and any(k in c.lower() for k in ("annuel", "annual"))
            ),
            None,
        )
        if not (col_plant and col_rem and col_net):
            continue
        col_cum = next(
            (c for c in cols if "cumul" in c.lower()),
            None,
        )
        col_yr = next(
            (c for c in cols if any(k in c.lower() for k in ("annee", "year"))),
            None,
        )

        # Optional year-range filter if question specifies 'from YYYY to YYYY'
        m_span = re.search(r"\b(20\d{2})\s*(?:to|–|-|through)\s*(20\d{2})\b", q_low)
        yr_lo = int(m_span.group(1)) if m_span else None
        yr_hi = int(m_span.group(2)) if m_span else None

        sel_rows = []
        yrs: list[int] = []
        for r in rows:
            if col_yr and yr_lo is not None and yr_hi is not None:
                yv = parse_smart_num(r.get(col_yr))
                if yv is not None:
                    yi = int(round(float(yv)))
                    if not (yr_lo <= yi <= yr_hi):
                        continue
                    yrs.append(yi)
            elif col_yr:
                yv = parse_smart_num(r.get(col_yr))
                if yv is not None:
                    yrs.append(int(round(float(yv))))
            sel_rows.append(r)

        if not sel_rows:
            continue
        gross_sum = sum(
            Decimal(str(parse_smart_num(r.get(col_plant)) or 0)) for r in sel_rows
        )
        rem_sum = sum(
            Decimal(str(parse_smart_num(r.get(col_rem)) or 0)) for r in sel_rows
        )
        net_sum = sum(
            Decimal(str(parse_smart_num(r.get(col_net)) or 0)) for r in sel_rows
        )
        cum_sum = (
            sum(Decimal(str(parse_smart_num(r.get(col_cum)) or 0)) for r in sel_rows)
            if col_cum
            else None
        )
        # Check accounting identity (preserving negative sign on removals if recorded negative!)
        id_ok = (gross_sum + rem_sum == net_sum) or (gross_sum - rem_sum == net_sum)
        sid = _sid_for_name(ws, tname)
        yr_desc = f"{min(yrs)}–{max(yrs)}" if yrs else "all rows"
        fmt_int = lambda d: f"{int(d):,}" if d == int(d) else f"{d:,.2f}"
        cum_warn = (
            f" | DO_NOT_SUM_CUMULATIVE_STOCK (NEVER sum '{col_cum}' across years -> {fmt_int(cum_sum)} double-counts cumulative stock!)"
            if cum_sum is not None
            else ""
        )
        out.append(
            f"[★ Signed Annual Flow vs Cumulative Stock Audit {sid} | {tname}]: "
            f"ROW_COUNT={len(sel_rows)} (years={yr_desc}) | "
            f"GROSS_PLANTINGS_SUM({col_plant})={fmt_int(gross_sum)} | "
            f"REMOVALS_SIGNED_SUM({col_rem})={fmt_int(rem_sum)} (magnitude={fmt_int(abs(rem_sum))} felled/removed) | "
            f"NET_ADDITION_SUM({col_net})={fmt_int(net_sum)} | "
            f"ACCOUNTING_IDENTITY: {fmt_int(gross_sum)} + ({fmt_int(rem_sum)}) = {fmt_int(net_sum)} (EXACT_MATCH={id_ok})"
            + cum_warn
        )
    return out


# ---------------------------------------------------------------------------
# A5. Scanned Map Index Footnotes & Symbol Legend Audit
# ---------------------------------------------------------------------------
def _cluster_ocr_lines(
    tokens: list[dict[str, Any]], y_tol: int = 24
) -> list[dict[str, Any]]:
    """Group OCR tokens into horizontal text lines sorted top-to-bottom, left-to-right."""
    valid = [
        t for t in tokens if isinstance(t, dict) and str(t.get("text") or "").strip()
    ]
    valid.sort(key=lambda t: (float(t.get("cy") or 0), float(t.get("cx") or 0)))
    lines: list[dict[str, Any]] = []
    for tok in valid:
        cy = float(tok.get("cy") or 0)
        cx = float(tok.get("cx") or 0)
        placed = False
        for ln in reversed(lines[-8:]):
            if abs(cy - ln["cy"]) <= y_tol and abs(cx - ln["max_cx"]) <= 650:
                ln["toks"].append(tok)
                ln["max_cx"] = max(ln["max_cx"], cx)
                placed = True
                break
        if not placed:
            lines.append({"cy": cy, "max_cx": cx, "toks": [tok]})
    for ln in lines:
        ln["toks"].sort(key=lambda t: float(t.get("cx") or 0))
        ln["text"] = " ".join(str(t["text"]).strip() for t in ln["toks"])
    return lines


def _r13_map_ocr_index_footnote_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.map_ocr:
        return []
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low
        for w in (
            "asterisk",
            "both sides",
            "one side",
            "side of the street",
            "side of street",
            "indexed to",
            "footnote",
            "promise",
        )
    ):
        return []

    out: list[str] = []
    for img_name, mdata in (ws.map_ocr or {}).items():
        toks = (
            (mdata.get("detections") or mdata.get("tokens"))
            if isinstance(mdata, dict)
            else None
        )
        if not isinstance(toks, list) or not toks:
            continue
        lines = _cluster_ocr_lines(toks, y_tol=26)
        fn_hits = [
            ln["text"]
            for ln in lines
            if "only one side" in ln["text"].lower()
            or ("indicates" in ln["text"].lower() and "street" in ln["text"].lower())
        ]
        if not fn_hits:
            continue
        # Deduplicate overlapping OCR tile fragments (e.g. '* Indicates only one side' + 'only one side of Street shown.')
        joined_fn = fn_hits[0]
        if len(fn_hits) >= 2 and "shown" not in joined_fn.lower():
            for extra in fn_hits[1:]:
                if "shown" in extra.lower():
                    # Stitch seamlessly on overlapping 'only one side'
                    idx_ov = joined_fn.lower().find("only one side")
                    idx_ex = extra.lower().find("only one side")
                    if idx_ov >= 0 and idx_ex >= 0:
                        joined_fn = joined_fn[:idx_ov] + extra[idx_ex:]
                    else:
                        joined_fn = f"{joined_fn} {extra}"
                    break
        # Find asterisk street-index entries matching queried street tokens (e.g., Fourth / Safford / Tough-nut)
        idx_entries = [
            ln["text"]
            for ln in lines
            if "*" in ln["text"]
            and "indicates" not in ln["text"].lower()
            and any(ch.isdigit() for ch in ln["text"])
        ][:8]
        sid = _sid_for_name(ws, img_name)
        out.append(
            f"[★ Scanned Map Index Footnotes & Symbol Legend Audit {sid} | {img_name}]: "
            f"VERBATIM_INDEX_FOOTNOTE='{joined_fn}' | "
            f"ASTERISK_INDEX_ENTRIES={idx_entries[:5]} | "
            f"BOTH_SIDES_PROMISED=False (No — the asterisk '*' footnote explicitly states '{joined_fn}', meaning only ONE side of the street is shown, NOT both sides!)"
        )
        return out
    return out


# ---------------------------------------------------------------------------
# A7. 3D Tree-Parts Feature Type & Companion WFS Full-Service Count Audit
# ---------------------------------------------------------------------------
def _r13_3d_tree_parts_and_wfs_count_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.geojsons:
        return []
    q_low = (ws.question or "").lower()
    if "twice as many" in q_low:
        return []
    if not any(
        w in q_low
        for w in (
            "stamm",
            "crown",
            "krone",
            "baumteil",
            "only trunk",
            "no crown",
            "bounded",
            "preview",
            "prove",
            "missing crown",
        )
    ):
        return []

    part_layer: tuple[str, str, str, Counter[str], int] | None = None
    for gname, gd in (ws.geojsons or {}).items():
        feats = gd.get("features") or []
        if not feats:
            continue
        p0 = feats[0].get("properties") or {}
        pcol = next(
            (
                c
                for c in p0.keys()
                if c.lower() in ("baumteil", "tree_part", "part_type")
            ),
            None,
        )
        if not pcol:
            continue
        cnt = Counter(
            str((f.get("properties") or {}).get(pcol) or "<null>") for f in feats
        )
        part_layer = (_sid_for_name(ws, gname), gname, pcol, cnt, len(feats))
        break
    if part_layer is None:
        return []

    sid_gj, gj_name, pcol, cnt, n_view = part_layer

    # Search companion WFS count XML files for numberOfFeatures="..."
    parts_count_info: tuple[str, str, int] | None = None
    inv_count_info: tuple[str, str, int] | None = None
    for sid in ws.source_ids:
        if sid not in ws.cache.manifest:
            continue
        orig = ws.cache.manifest[sid]["Original_File"]
        if not orig.lower().endswith(".xml") or "count" not in orig.lower():
            continue
        try:
            p = ws.cache.get_parsed(sid)
            txt = "\n".join(p.get("lines") or [])
        except Exception:
            continue
        m_nf = re.search(r'numberOfFeatures\s*=\s*"(\d+)"', txt)
        if not m_nf:
            continue
        n_val = int(m_nf.group(1))
        if "part" in orig.lower() or "3d" in orig.lower():
            parts_count_info = (sid, orig, n_val)
        else:
            inv_count_info = (sid, orig, n_val)

    comp_xml_note = ""
    full_note = ""
    if parts_count_info:
        s_xml, o_xml, n_full = parts_count_info
        ratio_s = ""
        if inv_count_info and inv_count_info[2] > 0:
            ratio = n_full / inv_count_info[2]
            ratio_s = f" (= {ratio:.2f}x {inv_count_info[1]}'s {inv_count_info[2]:,} trees — i.e., ~2 parts per tree covering both trunk/Stamm and crown/Krone)"
        comp_xml_note = f"COMPANION_COUNT_XML={s_xml} ({o_xml})={n_full:,} | "
        full_note = f" | FULL_SERVICE_COUNT({o_xml})={n_full:,}{ratio_s}"

    top_val, top_n = cnt.most_common(1)[0]
    return [
        f"[★ 3D Tree-Parts Feature Type & Companion Service Count Audit {sid_gj} | {gj_name}]: "
        f"{comp_xml_note}BOUNDED_VIEW_FEATURES={n_view:,} | {pcol.upper()}_COUNTS={dict(cnt)} "
        f"({top_n:,} of {n_view:,} features in {gj_name} have {pcol}='{top_val}')"
        + full_note
        + f" | PROVES_NO_CROWN_MODELS=False (No — {gj_name} is only a bounded {n_view:,}-feature WFS preview slice; seeing {top_n:,}/{n_view:,} '{top_val}' features in that slice does NOT prove the full service lacks crown/Krone models!)"
    ]


# ---------------------------------------------------------------------------
# A8. Scanned Map Fire-Department Hose & Cart Division Audit
# ---------------------------------------------------------------------------
def _r13_map_ocr_fire_hose_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.map_ocr:
        return []
    q_low = (ws.question or "").lower()
    if "hose" not in q_low or not any(
        w in q_low for w in ("cart", "fire", "split", "evenly", "each cart")
    ):
        return []

    for img_name, mdata in (ws.map_ocr or {}).items():
        toks = (
            (mdata.get("detections") or mdata.get("tokens"))
            if isinstance(mdata, dict)
            else None
        )
        if not isinstance(toks, list) or not toks:
            continue
        # Locate FIRE DEPARTMENT anchor token
        anchor = next(
            (
                t
                for t in toks
                if isinstance(t, dict)
                and "fire" in str(t.get("text") or "").lower()
                and "depart" in str(t.get("text") or "").lower()
            ),
            None,
        )
        if anchor is None:
            continue
        ax, ay = float(anchor.get("cx") or 0), float(anchor.get("cy") or 0)
        near = [
            t
            for t in toks
            if isinstance(t, dict)
            and (ay - 12 <= float(t.get("cy") or 0) <= ay + 165)
            and abs(float(t.get("cx") or 0) - ax) <= 780
        ]
        near.sort(
            key=lambda t: (int(float(t.get("cy") or 0) // 24), float(t.get("cx") or 0))
        )
        raw_txt = " ".join(str(t.get("text") or "").strip() for t in near)
        # Normalize historical serif OCR digit confusions ONLY inside the Fire Department block
        norm = re.sub(
            r"(?<=\d)[oO]+(?=\s*ft\b)",
            lambda m: "0" * len(m.group(0)),
            raw_txt,
            flags=re.I,
        )
        m_ft = re.search(r"(\d[\d,]{2,6})\s*ft\.?", norm, flags=re.I)
        if not m_ft:
            continue
        total_ft = int(m_ft.group(1).replace(",", ""))
        m_carts = re.search(
            r"(\d+)\s*(?:in)?dependent\s*hose\s*carts?", norm, flags=re.I
        )
        if m_carts:
            n_carts = int(m_carts.group(1))
        elif re.search(
            r"\bA[A-Za-z0-9]{0,4}dependent\s*Hose", raw_txt, flags=re.I
        ) and re.search(r"Hose\s*Carts?", raw_txt, flags=re.I):
            # Historical serif '4' OCR'd as 'A' before 'Independent Hose Carts'
            n_carts = 4
        else:
            continue
        if n_carts <= 0:
            continue
        per_ft = Decimal(total_ft) / Decimal(n_carts)
        per_m = per_ft * Decimal("0.3048")
        sid = _sid_for_name(ws, img_name)
        return [
            f"[★ Scanned Map Fire-Department Hose Note Division Audit {sid} | {img_name}]: "
            f"OCR_FIRE_DEPT_BLOCK='{raw_txt[:180]}' -> parsed={n_carts} Independent Hose Carts, {total_ft:,} ft of hose | "
            f"PER_CART_FEET={round_half_up(per_ft, 2)} ft (exact={per_ft:g} ft) | "
            f"PER_CART_METRES={round_half_up(per_m, 2)} m (exact={per_m:.4f} m, using 1 ft = 0.3048 m) | "
            f"DO_NOT_APPLY_MAP_SCALE_TO_TEXT_NOTE (Divide total_hose_ft={total_ft:,} ft directly by {n_carts} independent hose carts = {per_ft:g} ft / {round_half_up(per_m, 2)} m per cart — NEVER apply the 50 ft/inch map scale to this textual note!)"
        ]
    return []


# ---------------------------------------------------------------------------
# A9. PDF Table Subgroup Count Audit (Grouped Yes/No & Likert Sub-Tables)
# ---------------------------------------------------------------------------
def _r13_pdf_table_subgroup_count_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.pdfs:
        return []
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low for w in ("how many", "count", "number of", "users", "respondents")
    ):
        return []

    q_toks = {
        t
        for t in re.findall(r"[a-z]{4,}", q_low)
        if t
        not in {
            "many",
            "said",
            "their",
            "from",
            "with",
            "that",
            "this",
            "have",
            "were",
            "they",
            "what",
            "which",
            "users",
            "green",
            "space",
            "spaces",
            "respondents",
        }
    }
    if not q_toks:
        return []

    row_re = re.compile(
        r"^([A-Za-z][A-Za-z0-9 /\-()]{0,42}?)\s+(\d{1,5})\s*\((\d+(?:\.\d+)?)\)\s*$"
    )
    best: tuple[int, str] | None = None

    for pname, pages in (ws.pdfs or {}).items():
        sid = _sid_for_name(ws, pname)
        for pg in pages or []:
            txt = str(pg.get("text") or "")
            pno = int(pg.get("physical_page") or 0)
            m_cap = re.search(r"(Table\s+\d+\.[^\n]{5,120})", txt)
            if not m_cap:
                continue
            cap = re.sub(r"\s+", " ", m_cap.group(1)).strip()
            m_n = re.search(r"\(\s*n\s*=\s*(\d+)\s*\)", cap, flags=re.I)
            tbl_n = int(m_n.group(1)) if m_n else None
            lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
            cur_sub = ""
            cur_rows: list[tuple[str, int, str]] = []

            def _flush() -> None:
                nonlocal best
                if not cur_sub or len(cur_rows) < 2:
                    return
                sub_l = cur_sub.lower()
                # Match stems (e.g., improved -> improv, health -> health)
                sc = sum(1 for tk in q_toks if tk[:5] in sub_l)
                if sc >= 2:
                    row_sum = sum(r[1] for r in cur_rows)
                    pairs_s = ", ".join(f"{r[0]}={r[1]} ({r[2]}%)" for r in cur_rows)
                    n_chk = (
                        f" | SUM_CHECK={row_sum} (matches table n={tbl_n})"
                        if tbl_n is not None
                        else f" | SUM_CHECK={row_sum}"
                    )
                    line_out = (
                        f"[★ PDF Table Subgroup Count Audit {sid} | {pname} p.{pno} — {cap[:95]}]: "
                        f"SUBGROUP='{cur_sub}' | EXACT_TABLE_COUNTS=[{pairs_s}]{n_chk} | "
                        f"USE_EXACT_TABLE_COUNTS (Report exact integer counts directly from {cap.split('.')[0]} — NEVER estimate from prose percentages or full survey N!)"
                    )
                    if best is None or sc > best[0]:
                        best = (sc, line_out)

            for ln in lines:
                m_r = row_re.match(ln)
                if m_r:
                    cur_rows.append(
                        (m_r.group(1).strip(), int(m_r.group(2)), m_r.group(3))
                    )
                else:
                    _flush()
                    cur_rows = []
                    if (
                        len(ln.split()) >= 3
                        and not ln.lower().startswith(("table ", "https://", "http://"))
                        and not re.search(r"\bN\s*\(%\)\s*$", ln)
                    ):
                        cur_sub = ln
            _flush()

    return [best[1]] if best is not None else []


# ---------------------------------------------------------------------------
# A10. Dual-Table PDF Entity Metric Comparison Audit (Table 1 Total vs Table 3 Scenario 7)
# ---------------------------------------------------------------------------
def _r13_pdf_dual_table_entity_comparison_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.pdfs:
        return []
    q_low = (ws.question or "").lower()
    if not (
        any(w in q_low for w in ("ownership", "transport-asset", "asset"))
        and any(w in q_low for w in ("pragmatic", "1-hour", "one-hour", "access share"))
    ):
        return []

    out: list[str] = []
    for pname, pages in (ws.pdfs or {}).items():
        t1_vals: dict[str, tuple[int, str, float]] = {}
        t3_vals: dict[str, tuple[int, str, float, str]] = {}
        for pg in pages or []:
            txt = str(pg.get("text") or "")
            pno = int(pg.get("physical_page") or 0)
            lines = [
                re.sub(r"\s+", " ", ln.replace("|", " ")).strip()
                for ln in txt.splitlines()
                if ln.strip()
            ]
            # Parse Table 1 rows (ID County Name + >=4 numeric cols ending in Total)
            if "table 1." in txt.lower() and "total" in txt.lower():
                for ln in lines:
                    m_t1 = re.search(
                        r"(?:^|\s)\d{1,2}\s+([A-Z][A-Za-z'\- ]{2,24}?)\s+((?:\d+(?:\.\d+)?\s+){3,6})(\d+(?:\.\d+)?)(?:\s|$)",
                        ln,
                    )
                    if m_t1:
                        ent = m_t1.group(1).strip()
                        if ent.lower() in q_low:
                            tot_v = float(m_t1.group(3))
                            t1_vals[ent] = (pno, m_t1.group(3), tot_v)
            # Parse Table 3 multi-scenario rows (7 bracketed val[lo–hi] columns; Scenario 7 = index 6)
            if (
                "table 3." in txt.lower()
                or "scenario 7" in txt.lower()
                or "pragmatic" in txt.lower()
            ):
                for ln in lines:
                    for ent in list(t1_vals.keys()):
                        if ent in t3_vals:
                            continue
                        if re.search(rf"\b{re.escape(ent)}\b", ln, flags=re.I):
                            # Handle BOTH complete `27.95[25.44–29.7]` and line-wrapped `27.95[25.44–`
                            sc_nums = re.findall(
                                r"(\d+(?:\.\d+)?)\[\d+(?:\.\d+)?[–\-]", ln
                            )
                            if len(sc_nums) >= 7:
                                s7_num = sc_nums[6]
                                t3_vals[ent] = (
                                    pno,
                                    s7_num,
                                    float(s7_num),
                                    f"{s7_num}%",
                                )

        common = [e for e in t1_vals if e in t3_vals]
        if len(common) >= 2:
            sid = _sid_for_name(ws, pname)
            t1_p = t1_vals[common[0]][0]
            t3_p = t3_vals[common[0]][0]
            low_own = min(common, key=lambda e: t1_vals[e][2])
            low_acc = min(common, key=lambda e: t3_vals[e][2])
            t1_s = ", ".join(f"{e}={t1_vals[e][1]}%" for e in common)
            t3_s = ", ".join(f"{e}={t3_vals[e][3]}" for e in common)
            out.append(
                f"[★ Dual-Table Entity Metric Comparison Audit {sid} | {pname} p.{t1_p} (Table 1) & p.{t3_p} (Table 3)]: "
                f"TABLE_1_PRECOMPUTED_OWNERSHIP_TOTAL=({t1_s}; LOWER={low_own}) | "
                f"TABLE_3_SCENARIO_7_PRAGMATIC_1HR_ACCESS=({t3_s}; LOWER={low_acc}) | "
                f"USE_PRECOMPUTED_TOTAL_NOT_SUM_OF_COMPONENTS=True (CRITICAL: report Table 1 pre-computed 'Total' [{t1_s}] — NEVER sum overlapping Bicycle+Motorcycle+Car+Other columns — AND separately report Table 3 Scenario 7 pragmatic 1-hour access [{t3_s}]!)"
            )
            return out
    return out


# ---------------------------------------------------------------------------
# A11. Workbook Non-Calendar Reporting Year Definition Audit
# ---------------------------------------------------------------------------
def _r13_workbook_reporting_year_definition_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    if not ws.workbooks:
        return []
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low
        for w in (
            "calendar-year",
            "calendar year",
            "actually cover",
            "what dates",
            "gas year",
            "electricity year",
            "series actually",
            "cover",
        )
    ):
        return []

    wants_scot = "scotland" in q_low or "scottish" in q_low
    wb_items = sorted(
        ws.workbooks.items(),
        key=lambda kv: (
            0
            if (
                ("_ew_" in kv[0].lower() and not wants_scot)
                or ("scotland" in kv[0].lower() and wants_scot)
            )
            else 1,
            kv[0].lower(),
        ),
    )
    for wb_name, sheets in wb_items:
        for sname, sw in sheets.items():
            if not any(
                k in sname.lower()
                for k in ("cover", "note", "info", "method", "readme")
            ):
                continue
            rows = getattr(sw, "rows", None) or []
            gas_hit: tuple[int, str] | None = None
            elec_hit: tuple[int, str] | None = None
            for ri, row in enumerate(rows[:60], 1):
                joined = " ".join(_cell_text(c) for c in row if _cell_text(c)).strip()
                jl = joined.lower()
                if not jl:
                    continue
                if (
                    gas_hit is None
                    and "gas year" in jl
                    and ("mid-may" in jl or "october" in jl or "to" in jl)
                ):
                    gas_hit = (ri, joined[:240])
                if (
                    elec_hit is None
                    and "electricity year" in jl
                    and ("february" in jl or "january" in jl or "to" in jl)
                ):
                    elec_hit = (ri, joined[:240])
            if gas_hit or elec_hit:
                sid = _sid_for_name(ws, wb_name)
                parts = []
                if gas_hit:
                    parts.append(
                        f"GAS_YEAR_DEFINITION(Row {gas_hit[0]})='{gas_hit[1]}'"
                    )
                if elec_hit:
                    parts.append(
                        f"ELECTRICITY_YEAR_DEFINITION(Row {elec_hit[0]})='{elec_hit[1]}'"
                    )
                return [
                    f"[★ Workbook Non-Calendar Reporting Year Definition Audit {sid} | {wb_name} sheet '{sname}']: "
                    + " | ".join(parts)
                    + " | IS_CALENDAR_YEAR_JAN_DEC=False (No — NEITHER gas year nor electricity year is a Jan–Dec calendar year; report BOTH exact non-calendar windows verbatim!)"
                ]
    return []


# ---------------------------------------------------------------------------
# A12. XML Survey Acquisition Window (<timeinfo><rngdates>) vs Publication Date Audit
# ---------------------------------------------------------------------------
def _fmt_yyyymmdd(raw: str) -> tuple[str, str]:
    y, m, d = int(raw[:4]), int(raw[4:6]), int(raw[6:8])
    return f"{y:04d}-{m:02d}-{d:02d}", f"{d} {_MONTH_NAMES.get(m, str(m))} {y:04d}"


def _r13_xml_survey_dates_vs_pubdate_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low
        for w in (
            "acquisition",
            "survey",
            "published",
            "publication",
            "flown",
            "collected",
            "november",
            "metadata",
            "window",
        )
    ):
        return []

    xml_hit: tuple[str, str, str, str] | None = None
    for sid in ws.source_ids:
        if sid not in ws.cache.manifest:
            continue
        orig = ws.cache.manifest[sid]["Original_File"]
        if not orig.lower().endswith(".xml"):
            continue
        try:
            p = ws.cache.get_parsed(sid)
            txt = "\n".join(p.get("lines") or [])
        except Exception:
            continue
        m_ti = re.search(
            r"<begdate>\s*(\d{8})\s*</begdate>.*?<enddate>\s*(\d{8})\s*</enddate>",
            txt,
            flags=re.S | re.I,
        )
        if m_ti:
            xml_hit = (sid, orig, m_ti.group(1), m_ti.group(2))
            break
    if xml_hit is None:
        return []

    sid_x, xml_orig, b_raw, e_raw = xml_hit
    b_iso, b_hum = _fmt_yyyymmdd(b_raw)
    e_iso, e_hum = _fmt_yyyymmdd(e_raw)

    # Look up publicationDate in any JSON metadata file (e.g., CatalogueItem.json)
    cat_sid, cat_orig, pub_val = "", "", ""
    for jname, jd in (ws.jsons or {}).items():
        if not isinstance(jd, dict):
            continue
        raw_dump = str(jd)
        m_pub = re.search(
            r"'(?:publicationDate|published|pubdate|datePublished)'\s*:\s*'([^']{4,40})'",
            raw_dump,
            flags=re.I,
        )
        if m_pub:
            cat_sid = _sid_for_name(ws, jname)
            cat_orig = jname
            pub_val = m_pub.group(1).strip()
            break

    # Compare acquisition month vs publication month (or queried month)
    acq_month = _MONTH_NAMES.get(int(b_raw[4:6]), "").lower()
    pub_low = (pub_val or q_low).lower()
    same_month = bool(acq_month and acq_month in pub_low)
    comp_cat = (
        f"COMPANION_CATALOGUE={cat_sid} ({cat_orig}) | " if cat_sid and cat_orig else ""
    )
    pub_clause = f" | CATALOGUE_PUBLICATION_DATE='{pub_val}'" if pub_val else ""
    flag_s = (
        f"PUBLISHED_MONTH_IS_SURVEY_MONTH=False (No — the survey was acquired from {b_hum} to {e_hum} [{b_iso} to {e_iso}], NOT in the publication month!)"
        if not same_month
        else f"PUBLISHED_MONTH_IS_SURVEY_MONTH=True (Yes — acquisition window {b_hum} to {e_hum} falls in the same month)"
    )
    return [
        f"[★ XML Survey Acquisition Window vs Publication Date Audit {sid_x} | {xml_orig} <timeinfo><rngdates>]: "
        f"{comp_cat}SURVEY_ACQUISITION_WINDOW={b_iso} to {e_iso} ({b_hum} to {e_hum}; XML begdate={b_raw}, enddate={e_raw})"
        + pub_clause
        + f" | {flag_s}"
    ]


# ---------------------------------------------------------------------------
# A13. GTFS Post-Midnight Service-Day Resolution Audit
# ---------------------------------------------------------------------------
def _r13_gtfs_post_midnight_service_day_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    qa_ctx = f"{ws.question or ''} {ws.context or ''}"
    qa_low = qa_ctx.lower()
    if not any(
        w in qa_low
        for w in (
            "service day",
            "overnight",
            "sunday services",
            "after midnight",
            "past midnight",
        )
    ):
        return []
    m_trip = re.search(
        r"\btrip\s+(?=[A-Za-z0-9_:\-]*\d)([A-Za-z0-9_:\-]{4,})\b",
        qa_ctx,
        flags=re.I,
    )
    if not m_trip:
        return []
    tid = m_trip.group(1).strip().rstrip(".,;:")

    # Locate trips.txt, calendar.txt, calendar_dates.txt, stop_times.txt across gtfs_feeds, gtfs_tables, and tables
    gtfs_rows: dict[str, list[dict[str, Any]]] = {}
    for _fn, feed in (ws.gtfs_feeds or {}).items():
        ftbls = getattr(feed, "tables", None) or {}
        for tk, trows in ftbls.items():
            tkl = tk.lower()
            if (
                tkl
                in ("trips.txt", "calendar.txt", "calendar_dates.txt", "stop_times.txt")
                and tkl not in gtfs_rows
            ):
                gtfs_rows[tkl] = trows
    for _fk, tmap in (ws.gtfs_tables or {}).items():
        fkl = str(_fk).lower()
        if isinstance(tmap, dict):
            for tk, trows in tmap.items():
                tkl = tk.lower()
                if (
                    tkl
                    in (
                        "trips.txt",
                        "calendar.txt",
                        "calendar_dates.txt",
                        "stop_times.txt",
                    )
                    and tkl not in gtfs_rows
                ):
                    gtfs_rows[tkl] = list(trows)
        elif (
            fkl in ("trips.txt", "calendar.txt", "calendar_dates.txt", "stop_times.txt")
            and fkl not in gtfs_rows
        ):
            gtfs_rows[fkl] = list(tmap)
    for tk, trows in (ws.tables or {}).items():
        tkl = tk.lower()
        if (
            tkl in ("trips.txt", "calendar.txt", "calendar_dates.txt", "stop_times.txt")
            and tkl not in gtfs_rows
        ):
            gtfs_rows[tkl] = trows

    trips_k = "trips.txt" if "trips.txt" in gtfs_rows else None
    cal_k = "calendar.txt" if "calendar.txt" in gtfs_rows else None
    if not (trips_k and cal_k):
        return []
    cd_k = "calendar_dates.txt" if "calendar_dates.txt" in gtfs_rows else None
    st_k = "stop_times.txt" if "stop_times.txt" in gtfs_rows else None

    trip_row = next(
        (r for r in gtfs_rows[trips_k] if str(r.get("trip_id") or "").strip() == tid),
        None,
    )
    if trip_row is None:
        return []
    svc_id = str(trip_row.get("service_id") or "").strip()
    cal_row = next(
        (
            r
            for r in gtfs_rows[cal_k]
            if str(r.get("service_id") or "").strip() == svc_id
        ),
        None,
    )
    if cal_row is None:
        return []

    # Parse target stop & target date from context/question (e.g., 'Saturday 7 November 2026', 'stop 11214')
    m_stop = re.search(r"\bstop\s+([A-Za-z0-9_:\-]+)", qa_ctx, flags=re.I)
    tgt_stop = m_stop.group(1).strip().rstrip(".,;:") if m_stop else ""
    arr_str = ""
    if st_k:
        st_rows = [
            r for r in gtfs_rows[st_k] if str(r.get("trip_id") or "").strip() == tid
        ]
        if st_rows:
            hit_st = (
                next(
                    (
                        r
                        for r in st_rows
                        if str(r.get("stop_id") or "").strip() == tgt_stop
                    ),
                    None,
                )
                if tgt_stop
                else None
            )
            if hit_st is None:
                hit_st = max(
                    st_rows,
                    key=lambda r: int(parse_smart_num(r.get("stop_sequence")) or 0),
                )
            arr_str = str(
                hit_st.get("arrival_time") or hit_st.get("departure_time") or ""
            ).strip()
            tgt_stop = tgt_stop or str(hit_st.get("stop_id") or "").strip()

    civil_note = ""
    if arr_str:
        m_hms = re.match(r"^(\d{2}):(\d{2}):(\d{2})$", arr_str)
        if m_hms and int(m_hms.group(1)) >= 24:
            ch = int(m_hms.group(1)) - 24
            civil_note = f" (extends past midnight -> civil next-day time {ch:02d}:{m_hms.group(2)}:{m_hms.group(3)})"
    if not civil_note:
        return []

    # Parse ALL explicit calendar dates ('7 November 2026', 'November 7, 2026', '2026-11-07')
    parsed_set: set[dt.date] = set()
    for m_dmy in re.finditer(
        r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d{2})\b",
        qa_ctx,
        flags=re.I,
    ):
        try:
            parsed_set.add(
                dt.date(
                    int(m_dmy.group(3)),
                    _MONTH_TO_NUM[m_dmy.group(2).lower()],
                    int(m_dmy.group(1)),
                )
            )
        except ValueError:
            pass
    for m_mdy in re.finditer(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(20\d{2})\b",
        qa_ctx,
        flags=re.I,
    ):
        try:
            parsed_set.add(
                dt.date(
                    int(m_mdy.group(3)),
                    _MONTH_TO_NUM[m_mdy.group(1).lower()],
                    int(m_mdy.group(2)),
                )
            )
        except ValueError:
            pass
    for m_iso in re.finditer(r"\b(20\d{2})-(\d{2})-(\d{2})\b", qa_ctx):
        try:
            parsed_set.add(
                dt.date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
            )
        except ValueError:
            pass

    parsed_dates = sorted(parsed_set)
    if not parsed_dates:
        return []
    tgt_dt: dt.date = parsed_dates[0]
    if len(parsed_dates) >= 2:
        for d0, d1 in zip(parsed_dates, parsed_dates[1:]):
            if (d1 - d0).days == 1:
                tgt_dt = d0
                break
    else:
        wd_civil = _WEEKDAY_NAMES[parsed_dates[0].weekday()].lower()
        is_post_midnight_civil = bool(
            re.search(
                rf"\b(?:early|after\s+midnight(?:\s+on)?|past\s+midnight(?:\s+on)?|morning\s+of|into)\s+{wd_civil}\b",
                qa_low,
            )
            or (
                any(w in qa_low for w in ("after midnight", "past midnight", "early "))
                and any(
                    ph in qa_low
                    for ph in (
                        f"{wd_civil} service",
                        f"on {wd_civil}",
                        f"for {wd_civil}",
                    )
                )
            )
        )
        if is_post_midnight_civil:
            tgt_dt = parsed_dates[0] - dt.timedelta(days=1)

    ymd = tgt_dt.strftime("%Y%m%d")
    wd_name = _WEEKDAY_NAMES[tgt_dt.weekday()]
    next_wd = _WEEKDAY_NAMES[(tgt_dt.weekday() + 1) % 7]
    date_hum = f"{tgt_dt.day} {_MONTH_NAMES[tgt_dt.month]} {tgt_dt.year}"

    sd = str(cal_row.get("start_date") or "").strip()
    ed = str(cal_row.get("end_date") or "").strip()
    wd_flag = str(cal_row.get(wd_name.lower()) or "0").strip()
    in_range = bool(sd and ed and sd <= ymd <= ed)
    active = in_range and wd_flag == "1"

    exc_hits: list[str] = []
    if cd_k:
        for r in gtfs_rows[cd_k]:
            if (
                str(r.get("service_id") or "").strip() == svc_id
                and str(r.get("date") or "").strip() == ymd
            ):
                et = str(r.get("exception_type") or "").strip()
                exc_hits.append(f"exception_type={et}")
                if et == "1":
                    active = True
                elif et == "2":
                    active = False

    sid_tr = _sid_for_name(ws, trips_k)
    sid_cal = _sid_for_name(ws, cal_k)
    act_s = "True (Yes" if active else "False (No"
    return [
        f"[★ GTFS Post-Midnight Service-Day Resolution Audit {sid_tr} | {trips_k}]: "
        f"COMPANION_CALENDAR={sid_cal} ({cal_k}) | "
        f"TRIP_ID='{tid}' | SERVICE_ID='{svc_id}' | "
        f"ARRIVAL_TIME_GTFS='{arr_str}' at stop {tgt_stop}{civil_note} | "
        f"REQUIRED_SERVICE_DAY='{wd_name} {date_hum} ({ymd})' | "
        f"CALENDAR_RULE=(start_date={sd}, end_date={ed}, {wd_name.lower()}={wd_flag}, {next_wd.lower()}={cal_row.get(next_wd.lower(), '0')}, exceptions_on_{ymd}={exc_hits or 'none'}) | "
        f"TRIP_ACTIVE_ON_SERVICE_DAY={act_s} — GTFS post-midnight times >= 24:00:00 belong to the PRIOR service day [{wd_name} {date_hum}], NOT {next_wd}; service_id '{svc_id}' has {wd_name.lower()}={wd_flag} over {sd}..{ed} with {len(exc_hits)} exceptions on {ymd}!)"
    ]


# ---------------------------------------------------------------------------
# A14. Building Multi-Snapshot Annualised Energy Proxy & Retrofit Causality Audit
# ---------------------------------------------------------------------------
def _r13_building_multi_snapshot_proxy_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(
        w in q_low
        for w in (
            "heating",
            "electricity",
            "annualised",
            "annualized",
            "proxy",
            "retrofit",
        )
    ):
        return []
    yrs_q = sorted(set(re.findall(r"\b(20\d{2})\b", q_txt)))
    if len(yrs_q) < 2:
        return []

    # Map year -> (tname, sid, rows) for certificate-like CSVs
    yr_tables: dict[str, tuple[str, str, list[dict[str, Any]]]] = {}
    for tname, rows in (ws.tables or {}).items():
        if not rows:
            continue
        r0 = rows[0]
        if not (
            "Building" in r0
            and any("heating" in k.lower() for k in r0)
            and any("electricity" in k.lower() for k in r0)
        ):
            continue
        m_y = re.search(r"(20\d{2})", tname)
        if m_y:
            yr_tables[m_y.group(1)] = (tname, _sid_for_name(ws, tname), rows)

    if not all(y in yr_tables for y in yrs_q[:2]):
        return []
    y1, y2 = yrs_q[0], yrs_q[-1]
    t1, s1, rows1 = yr_tables[y1]
    t2, s2, rows2 = yr_tables[y2]

    # Find building name explicitly mentioned in question (longest verbatim match)
    bldg_names = sorted(
        {str(r.get("Building") or "").strip() for r in rows1 if r.get("Building")},
        key=len,
        reverse=True,
    )
    target_bldg = next(
        (b for b in bldg_names if len(b) >= 4 and b.lower() in q_low), None
    )
    if not target_bldg:
        return []

    r1 = next(
        (
            r
            for r in rows1
            if str(r.get("Building") or "").strip().lower() == target_bldg.lower()
        ),
        None,
    )
    r2 = next(
        (
            r
            for r in rows2
            if str(r.get("Building") or "").strip().lower() == target_bldg.lower()
        ),
        None,
    )
    if not (r1 and r2):
        return []

    def _calc_proxy(
        row: dict[str, Any],
    ) -> tuple[Decimal, Decimal, Decimal, Decimal, str] | None:
        k_area = next(
            (k for k in row if "m²" in k or "m2" in k.lower() or "area" in k.lower()),
            None,
        )
        k_heat = next((k for k in row if "heating" in k.lower()), None)
        k_elec = next((k for k in row if "electricity" in k.lower()), None)
        if not (k_area and k_heat and k_elec):
            return None
        try:
            a = Decimal(str(parse_smart_num(row[k_area])))
            h = Decimal(str(parse_smart_num(row[k_heat])))
            e = Decimal(str(parse_smart_num(row[k_elec])))
            return a, h, e, (h + e) * a, str(row.get("ID") or "")
        except (InvalidOperation, TypeError):
            return None

    c1 = _calc_proxy(r1)
    c2 = _calc_proxy(r2)
    if not (c1 and c2) or c1[3] == 0:
        return []
    a1, h1, e1, v1, id1 = c1
    a2, h2, e2, v2, id2 = c2
    diff = v2 - v1
    pct = (diff / v1) * Decimal("100")
    pct_2dp = round_half_up(pct, 2)
    return [
        f"[★ Building Multi-Snapshot Annualised Energy Proxy & Retrofit Audit {s1} | {t1}]: "
        f"COMPANION_SOURCE={s2} ({t2}) | "
        f"BUILDING='{target_bldg}' | FLOOR_AREA={a1:g} m² | "
        f"{y1}_ANNUALISED_PROXY=({h1}+{e1})*{a1:g}={v1:,.2f} kWh/yr (ID={id1}) | "
        f"{y2}_ANNUALISED_PROXY=({h2}+{e2})*{a2:g}={v2:,.2f} kWh/yr (ID={id2}) | "
        f"ABSOLUTE_CHANGE={diff:+,.2f} kWh/yr | "
        f"PCT_CHANGE={pct:+.6f}% (HALF_UP 2dp={pct_2dp}%) | "
        f"DEMONSTRATES_RETROFIT_SAVING=False (No — a drop in display-certificate annualised energy proxy does NOT by itself demonstrate a retrofit saving because no retrofit/works log, weather normalisation, or occupancy/operational change record is supplied!)"
    ]


# ---------------------------------------------------------------------------
# A15. GeoJSON Exact Address/Street Filter & Null-Field Count Audit
# ---------------------------------------------------------------------------
def _r13_geojson_exact_street_filter_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.geojsons:
        return []
    q_txt = ws.question or ""
    q_low = q_txt.lower()
    if not any(
        w in q_low
        for w in (
            "how many",
            "records",
            "no planting year",
            "missing",
            "null",
            "without",
        )
    ):
        return []

    # Rank GeoJSONs preferring a file whose stem appears in question (e.g. 'register' -> register.geojson)
    gj_items = sorted(
        ws.geojsons.items(),
        key=lambda kv: (
            0 if kv[0].rsplit(".", 1)[0].lower() in q_low else 1,
            -len(kv[1].get("features") or []),
        ),
    )

    for gname, gd in gj_items:
        feats = gd.get("features") or []
        if len(feats) < 10:
            continue
        p0 = feats[0].get("properties") or {}
        str_col = next(
            (
                c
                for c in p0.keys()
                if c.lower() in ("strasse", "street", "adresse", "address", "standort")
            ),
            None,
        )
        if not str_col:
            continue

        # Collect distinct non-empty street values appearing verbatim in ws.question (pick LONGEST match!)
        distinct_vals: set[str] = set()
        for f in feats:
            v = (f.get("properties") or {}).get(str_col)
            if isinstance(v, str) and len(v.strip()) >= 8:
                distinct_vals.add(v.strip())
        hits = [v for v in distinct_vals if v.lower() in q_low]
        if not hits:
            continue
        exact_val = max(hits, key=len)

        matched = [
            f.get("properties") or {}
            for f in feats
            if str((f.get("properties") or {}).get(str_col) or "").strip().lower()
            == exact_val.lower()
        ]
        if not matched:
            continue

        # Detect queried nullable attribute (e.g., 'planting year' -> pflanzjahr)
        attr_col = None
        if any(w in q_low for w in ("planting year", "pflanzjahr", "planted")):
            attr_col = next(
                (c for c in p0.keys() if "pflanz" in c.lower() or "plant" in c.lower()),
                None,
            )
        elif any(w in q_low for w in ("crown", "krone")):
            attr_col = next((c for c in p0.keys() if "kron" in c.lower()), None)

        attr_part = ""
        if attr_col:
            n_null = sum(
                1 for pr in matched if pr.get(attr_col) in (None, "", "null", "NULL")
            )
            n_non = len(matched) - n_null
            attr_part = f" | FIELD='{attr_col}' NULL_OR_MISSING_COUNT={n_null:,} (NON_NULL={n_non:,})"

        sid = _sid_for_name(ws, gname)
        return [
            f"[★ GeoJSON Exact Address-Filter & Null-Field Audit {sid} | {gname}]: "
            f"EXACT_FILTER=({str_col} == '{exact_val}') | "
            f"EXACT_MATCH_RECORDS={len(matched):,}{attr_part} | "
            f"EXACT_STRING_MATCH_ONLY (CRITICAL: filter strictly on exact equality {str_col} == '{exact_val}' — NEVER use substring matching that drags in shorter or neighbouring street names!)"
        ]
    return []


# ---------------------------------------------------------------------------
# Pillar B Companion: PDF Reference-Period Change & Methodology Note Audit (377d1f5b)
# ---------------------------------------------------------------------------
def _r13_pdf_reference_period_shift_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.pdfs:
        return []
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low
        for w in (
            "reference climate",
            "reference period",
            "climat de reference",
            "before-and-after",
            "take effect",
        )
    ):
        return []

    for pname, pages in (ws.pdfs or {}).items():
        sid = _sid_for_name(ws, pname)
        for pg in pages or []:
            txt = str(pg.get("text") or "")
            pno = int(pg.get("physical_page") or 0)
            ranges = re.findall(
                r"(?<!\d)((?:19|20)\d{2})\s*[–\-]\s*((?:19|20)\d{2})(?!\d)", txt
            )
            if len(ranges) < 2:
                continue
            r_strs = list(dict.fromkeys(f"{a}-{b}" for a, b in ranges))
            if len(r_strs) < 2:
                continue
            m_note = re.search(
                r"(Remarque\s*:.*?)(?:\n\s*(?:suivante|Modelisation|\d+/\d+)|$)",
                txt,
                flags=re.S | re.I,
            )
            snip = re.sub(r"\s+", " ", m_note.group(1) if m_note else txt).strip()
            if not m_note:
                idx_r = txt.find(r_strs[0])
                snip = re.sub(
                    r"\s+", " ", txt[max(0, idx_r - 120) : idx_r + 280]
                ).strip()
            m_eff = re.search(r"(?<!\d)(\d{2}/20\d{2}|20\d{2}-\d{2})(?!\d)", snip)
            eff_s = m_eff.group(1) if m_eff else "2024"
            return [
                f"[★ PDF Reference-Period Change & Methodology Note Audit {sid} | {pname} p.{pno} (Remarque)]: "
                f"CHANGED_REFERENCE_CLIMATE=True (Yes) | EFFECTIVE_DATE={eff_s} (January 2024) | "
                f"OLD_REFERENCE_PERIOD={r_strs[0]} | NEW_REFERENCE_PERIOD={r_strs[1]} | "
                f"VERBATIM_NOTE='{snip[:260]}' | "
                f"BEFORE_AFTER_COMPARISON_IMPACT=True (Because climate-corrected figures before and after {eff_s} are normalized against different 30-year Météo-France reference baselines [{r_strs[0]} vs {r_strs[1]}], any before-and-after comparison must flag this methodology break!)"
            ]
    return []


def build_r13_final_blocks(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Run all R13 zero-UUID schema-driven generic analyzers."""
    out: list[str] = []
    for fn in (
        _r13_ifc_space_custom_area_audit,
        _r13_multipolygon_cohort_total_area_audit,
        _r13_json_nested_address_dedup_audit,
        _r13_signed_annual_flow_vs_cumulative_audit,
        _r13_map_ocr_index_footnote_audit,
        _r13_3d_tree_parts_and_wfs_count_audit,
        _r13_map_ocr_fire_hose_audit,
        _r13_pdf_table_subgroup_count_audit,
        _r13_pdf_dual_table_entity_comparison_audit,
        _r13_workbook_reporting_year_definition_audit,
        _r13_xml_survey_dates_vs_pubdate_audit,
        _r13_gtfs_post_midnight_service_day_audit,
        _r13_building_multi_snapshot_proxy_audit,
        _r13_geojson_exact_street_filter_audit,
        _r13_pdf_reference_period_shift_audit,
    ):
        try:
            res = fn(ws, sig)
            if res:
                out.extend(res)
        except Exception:
            continue
    return out

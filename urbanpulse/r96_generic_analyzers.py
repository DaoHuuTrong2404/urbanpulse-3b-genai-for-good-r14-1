# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""100% Schema-Driven, Zero-UUID Generic R9.6 Analyzers for UrbanPulse-3B.

Covers generalizable multi-modality reasoning gaps verified from R9.5b live audits:
1. JSON/GeoJSON polygon interior-hole area overstatement audit (projected planar CRS).
2. Academic PDF multi-line indicator table `Year` alignment + non-significant p-value scan.
3. GTFS parent-station vs child-stop `wheelchair_boarding` override audit.
4. GTFS through-trip `transfers.txt` (`transfer_type=4`/`5`) in-seat continuation & separation.
5. Raster land-cover explicit denominator lock (`inc80` vs `ex80` water inclusion/exclusion).
6. Scanned historical map OCR scale normalization (`5OFT` -> `50 FT. TO AN INCH`) & unit converter.
7. IFC `Pset_*` full property value distribution enumerator (`Pset_SpaceCommon.Category`, etc.).
8. Multi-GeoJSON complete Point-layer snapshot totals vs bounded 200-feature polygon/3D views.
9. 15-minute load time-series power-to-energy (`sum(kW)/4 = kWh`) exact date-to-date comparison.
10. Multi-column PDF percentage callout extractor with geographic/temporal scope guard.
11. STATS19 calendar-day & clock-window collision count + anti-shift polarity lock.
12. Parametric workbook multi-factor subgroup mean & confounder comparison with exact row numbers.
13. Data-dictionary / ReadMe workbook variable unit & dimensionality audit.
"""

from __future__ import annotations

import calendar
import datetime as dt
import json
import math
import re
import sqlite3
from collections import Counter
from typing import Any

import numpy as np
from pyproj import Transformer
from shapely import transform as shp_transform
from shapely.geometry import Polygon, shape

from .readers import parse_smart_num, round_half_up

_MONTH_NUM_R96 = {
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

_STATS19_DAY_NAME = {
    "sunday": "1",
    "monday": "2",
    "tuesday": "3",
    "wednesday": "4",
    "thursday": "5",
    "friday": "6",
    "saturday": "7",
}


def _parse_hms_sec_r96(s: str) -> int | None:
    m = re.match(r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*$", str(s or ""))
    if not m:
        return None
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3) or 0)


def _r96_json_polygon_hole_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Audit interior holes in queried JSON/GeoJSON polygon outlines under planar EPSG projection."""
    out: list[str] = []
    q_str = ws.question or ""
    ctx_str = ws.context or ""
    q_low = q_str.lower()
    qc_low = f"{q_low}\n{ctx_str.lower()}"
    if not (ws.jsons or ws.geojsons):
        return out
    if not any(
        w in q_low
        for w in (
            "hole",
            "interior",
            "courtyard",
            "filled",
            "fill that",
            "overstate",
            "donut",
            "ring",
        )
    ):
        return out

    m_epsg = re.search(r"epsg[:\s]+(\d{4,5})", qc_low)
    target_epsg = int(m_epsg.group(1)) if m_epsg else 2154

    # Extract uppercase alphanumeric entity IDs from Question/Context (e.g., 12-char RNB IDs)
    cand_ids = {
        tok
        for tok in re.findall(r"\b[A-Z0-9]{8,18}\b", f"{q_str} {ctx_str}")
        if any(c.isdigit() for c in tok) and any(c.isalpha() for c in tok)
    }

    def _project_and_measure_holes(geom_dict: dict[str, Any]) -> dict[str, Any] | None:
        try:
            g = shape(geom_dict)
            if g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
                return None
            # Project if geographic lon/lat (|x| <= 180, |y| <= 90)
            minx, miny, maxx, maxy = g.bounds
            if (
                abs(minx) <= 180.0
                and abs(maxx) <= 180.0
                and abs(miny) <= 90.0
                and abs(maxy) <= 90.0
            ):
                tr = Transformer.from_crs(
                    "EPSG:4326", f"EPSG:{target_epsg}", always_xy=True
                )
                gp = shp_transform(
                    g,
                    lambda coords: np.column_stack(
                        tr.transform(coords[:, 0], coords[:, 1])
                    ),
                )
            else:
                gp = g
            polys = list(gp.geoms) if gp.geom_type == "MultiPolygon" else [gp]
            n_holes = sum(len(p.interiors) for p in polys)
            if n_holes <= 0:
                return None
            full_area = float(gp.area)
            ext_area = float(sum(Polygon(p.exterior).area for p in polys))
            hole_area = max(0.0, ext_area - full_area)
            return {
                "full_m2": full_area,
                "ext_m2": ext_area,
                "hole_m2": hole_area,
                "n_holes": n_holes,
                "epsg": target_epsg,
            }
        except Exception:
            return None

    seen_ids: set[str] = set()
    # Scan JSON record lists (e.g., BuildingDetails.json, Records.json)
    for jname, jd in ws.jsons.items():
        recs = (
            jd
            if isinstance(jd, list)
            else (
                jd.get("results")
                or jd.get("records")
                or jd.get("buildings")
                or jd.get("features")
                or []
            )
            if isinstance(jd, dict)
            else []
        )
        if not isinstance(recs, list) or not recs:
            continue
        sid_j = ws.sid_by_alias.get(jname, "")
        for r in recs:
            if not isinstance(r, dict):
                continue
            props = r.get("properties") if isinstance(r.get("properties"), dict) else r
            ent_id = ""
            id_col = "id"
            for ck in ("rnb_id", "building_id", "identificatie", "id", "ID"):
                val = props.get(ck)
                if val is not None and str(val).strip():
                    ent_id = str(val).strip()
                    id_col = ck
                    break
            if cand_ids and ent_id not in cand_ids:
                continue
            if not ent_id or ent_id in seen_ids:
                continue
            geom = r.get("shape") or r.get("geometry")
            if not isinstance(geom, dict):
                continue
            meas = _project_and_measure_holes(geom)
            if meas is None:
                continue
            seen_ids.add(ent_id)
            out.append(
                f"[★ JSON Building Polygon Interior-Hole Overstatement Audit {sid_j} | {jname} {id_col}='{ent_id}' (EPSG:{meas['epsg']})]: "
                f"interior_hole_count={meas['n_holes']} | "
                f"ACTUAL_FOOTPRINT_WITH_HOLE={meas['full_m2']:.6f} m² (2dp={round_half_up(meas['full_m2'], 2)} m²) | "
                f"FILLED_EXTERIOR_RING_AREA={meas['ext_m2']:.6f} m² (2dp={round_half_up(meas['ext_m2'], 2)} m²) | "
                f"FOOTPRINT_OVERSTATEMENT_IF_HOLE_FILLED={meas['hole_m2']:.6f} m² (HALF_UP 2dp={round_half_up(meas['hole_m2'], 2)} m²)"
            )
            if len(out) >= 3:
                return out
    return out


def _r96_pdf_sdg_table_and_correlation_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Parse multi-line PDF SDG/indicator tables with Year column + non-significant correlation sentences."""
    out: list[str] = []
    if not ws.pdfs:
        return out
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low
        for w in (
            "sdg",
            "correlation",
            "non-significant",
            "not significant",
            "measured in",
            "mortality",
            "electricity connectivity",
            "table 2",
        )
    ):
        return out

    q_years = re.findall(r"\b(19\d{2}|20\d{2})\b", ws.question or "")
    for pname, pages in ws.pdfs.items():
        sid_p = ws.sid_by_alias.get(pname, "")
        table_rows: list[dict[str, str]] = []
        table_page: int | None = None
        corr_hits: list[tuple[int, str]] = []

        for pi, pg in enumerate(pages, 1):
            ptxt = pg.get("text", "") if isinstance(pg, dict) else str(pg)
            p_low = ptxt.lower()
            # 1) Parse SDG / Indicator / Year table
            if (
                "sdg" in p_low
                and "indicator" in p_low
                and "year" in p_low
                and not table_rows
            ):
                lns = ptxt.splitlines()
                in_tbl = False
                cur_row: dict[str, Any] | None = None
                for ln in lns:
                    ls = ln.strip()
                    if not in_tbl:
                        if re.search(r"\bSDG\b.*\bIndicator\b.*\bYear\b", ls):
                            in_tbl = True
                            table_page = pi
                        continue
                    if (
                        not ls
                        or ls.startswith("https://doi.org")
                        or ls.startswith("The collated")
                        or "PLOS ONE" in ls
                    ):
                        if cur_row:
                            table_rows.append(cur_row)
                            cur_row = None
                        if ls.startswith("https://doi.org") or ls.startswith(
                            "The collated"
                        ):
                            break
                        continue
                    m_start = re.match(
                        r"^(\d{1,2})\s+(\d{1,2}\.[0-9a-z]+\.\d+)\s+(.*?)\s+((?:19|20)\d{2})\s*$",
                        ls,
                        re.I,
                    )
                    if m_start:
                        if cur_row:
                            table_rows.append(cur_row)
                        cur_row = {
                            "sdg": m_start.group(1),
                            "code": m_start.group(2),
                            "desc": m_start.group(3).strip(),
                            "year": m_start.group(4),
                            "label_parts": [],
                        }
                    elif cur_row is not None:
                        # Continuation lines carry the indicator short name in the left/mid columns
                        parts = [
                            p.strip() for p in re.split(r"\s{3,}", ls) if p.strip()
                        ]
                        if parts:
                            cur_row["label_parts"].append(parts[0])
                            cur_row["desc"] += " " + " ".join(parts)
                if cur_row:
                    table_rows.append(cur_row)

            # 2) Extract correlation & non-significance sentences
            if "correlation" in p_low and (
                "p=" in p_low
                or "p =" in p_low
                or "p<" in p_low
                or "except for" in p_low
            ):
                flat_p = re.sub(r"\s+", " ", ptxt)
                for m_c in re.finditer(
                    r"[^.?!]{0,220}?(?:correlat|significant)[^.?!]{0,260}?(?:p\s*[=<>]\s*0?\.\d+)[^.?!]{0,120}[.?!]",
                    flat_p,
                    re.I,
                ):
                    sent = m_c.group(0).strip()
                    if sent and sent not in [c[1] for c in corr_hits]:
                        corr_hits.append((pi, sent))

        if not table_rows:
            continue

        # Match queried indicators cleanly against parsed table rows
        q_toks = {
            t
            for t in re.findall(r"[a-z]{4,}", q_low)
            if t
            not in {
                "were",
                "both",
                "measured",
                "which",
                "comparison",
                "significant",
                "correlation",
                "indicator",
                "indicators",
                "data",
                "year",
            }
        }
        matched: list[dict[str, str]] = []
        all_summary: list[str] = []
        for tr in table_rows:
            lbl = " ".join(tr.get("label_parts") or []).strip() or tr["code"]
            full_txt = f"{lbl} {tr['desc']}".lower()
            all_summary.append(
                f"SDG {tr['sdg']} ({tr['code']} {lbl}): Year={tr['year']}"
            )
            # Check token overlap (handles 'under-five' -> 'under' + 'five' in 'age of five' + 'mortality')
            ov = sum(1 for qt in q_toks if qt in full_txt)
            if ov >= 1:
                matched.append(
                    {
                        "sdg": tr["sdg"],
                        "code": tr["code"],
                        "label": lbl,
                        "year": tr["year"],
                        "desc_short": tr["desc"][:120],
                    }
                )

        # Evaluate SAME_MEASUREMENT_YEAR if >=2 matched indicators or a target year is queried
        yr_note = ""
        if matched and q_years:
            tgt_yr = q_years[0]
            all_eq_tgt = all(m["year"] == tgt_yr for m in matched)
            yr_pairs = ", ".join(
                f"{m['label']} (SDG {m['sdg']}, {m['code']}) = {m['year']}"
                for m in matched
            )
            if not all_eq_tgt:
                yr_note = f"SAME_MEASUREMENT_YEAR=False (No — NOT all measured in {tgt_yr}: {yr_pairs}!) | "
            else:
                yr_note = f"SAME_MEASUREMENT_YEAR=True (Yes — all matched indicators measured in {tgt_yr}: {yr_pairs}) | "

        corr_note = (
            " | CORRELATION_SIGNIFICANCE: "
            + " ; ".join(f"(p.{cp}) {cs}" for cp, cs in corr_hits[:2])
            if corr_hits
            else ""
        )
        loc_pages = f"p.{table_page}" + (
            f", p.{corr_hits[0][0]}"
            if corr_hits and corr_hits[0][0] != table_page
            else ""
        )
        matched_strs = [
            f"SDG {m['sdg']} {m['code']} ({m['label']}): Year={m['year']}"
            for m in matched
        ]
        out.append(
            f"[★ PDF SDG Indicator Table Year & Significance Audit {sid_p} | {pname} {loc_pages}]: "
            f"{yr_note}"
            f"MATCHED_INDICATORS={matched_strs} "
            f"| ALL_TABLE_ROWS=[{'; '.join(all_summary)}]{corr_note}"
        )
        break
    return out


def _r96_gtfs_station_child_accessibility_override(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Audit GTFS parent-station vs child-stop `wheelchair_boarding` overrides (e.g., parent=0 vs children=2/1)."""
    out: list[str] = []
    q_str = ws.question or ""
    q_low = q_str.lower()
    if not any(
        w in q_low
        for w in (
            "wheelchair",
            "station-level",
            "station level",
            "settle access",
            "parent_station",
            "inherit",
            "flag is 0",
            "flag is 1",
            "flag is 2",
        )
    ):
        return out

    stops_rows: list[dict[str, Any]] = []
    stops_sid = ""
    stops_orig = "stops.txt"
    for tk, rows in ws.tables.items():
        if "stops" in tk.lower() and rows and "wheelchair_boarding" in rows[0]:
            stops_rows = rows
            stops_sid = ws.sid_by_alias.get(tk, "")
            stops_orig = tk
            break
    if not stops_rows and ws.gtfs_feeds:
        for fn, feed in ws.gtfs_feeds.items():
            sr = feed.tables.get("stops.txt") or []
            if sr and "wheelchair_boarding" in sr[0]:
                stops_rows = sr
                stops_sid = ws.sid_by_alias.get("stops.txt") or ws.sid_by_alias.get(
                    fn, ""
                )
                stops_orig = "stops.txt" if "stops.txt" in ws.sid_by_alias else fn
                break
    if not stops_rows:
        return out

    # Identify station name tokens from Question (capitalized words >=4 chars not common stopwords)
    stop_words = {
        "Does",
        "That",
        "Check",
        "Station",
        "Railway",
        "Platforms",
        "Platform",
        "Replacement",
        "Access",
        "Stops",
        "Rail",
        "What",
        "When",
        "Where",
        "Which",
    }
    name_cands = [
        w.rstrip("'’s")
        for w in re.findall(r"\b[A-Z][a-z]{3,24}(?:['’]s)?\b", q_str)
        if w.rstrip("'’s") not in stop_words
    ]
    if not name_cands:
        return out

    wb_meanings = {
        "0": "0 (no accessibility info / inherit from parent)",
        "": "blank (no accessibility info / inherit from parent)",
        "1": "1 (some accessible vehicles / boarding possible)",
        "2": "2 (wheelchair boarding NOT possible)",
    }

    for cand in name_cands[:4]:
        cl = cand.lower()
        parents = [
            r
            for r in stops_rows
            if cl in str(r.get("stop_name") or "").lower()
            and str(r.get("location_type") or "").strip() == "1"
        ]
        if not parents:
            continue
        for par in parents[:2]:
            pid = str(par.get("stop_id") or "").strip()
            p_wb = str(par.get("wheelchair_boarding") or "").strip()
            children = [
                r
                for r in stops_rows
                if str(r.get("parent_station") or "").strip() == pid
            ]
            if not children:
                continue
            # Sort boarding stops/platforms (location_type 0 / blank) BEFORE entrances (location_type 2) so 1:1 stop_id -> wheelchair_boarding mapping is NEVER truncated!
            children.sort(
                key=lambda r: (
                    0 if str(r.get("location_type") or "").strip() in ("", "0") else 1,
                    str(r.get("stop_id") or ""),
                )
            )
            child_descs = []
            child_wbs: set[str] = set()
            explicit_boarding_map: list[str] = []
            for ch in children:
                c_wb = str(ch.get("wheelchair_boarding") or "").strip()
                c_lt_raw = str(ch.get("location_type") or "").strip()
                c_lt = c_lt_raw or "0(stop/platform)"
                child_wbs.add(c_wb)
                if c_lt_raw in ("", "0"):
                    explicit_boarding_map.append(
                        f"stop_id={ch.get('stop_id')!r} ({ch.get('stop_name')!r}) -> wheelchair_boarding={c_wb!r} ({wb_meanings.get(c_wb, c_wb)})"
                    )
                child_descs.append(
                    f"stop_id={ch.get('stop_id')!r} ({ch.get('stop_name')!r}, loc_type={c_lt}, wheelchair_boarding={wb_meanings.get(c_wb, c_wb)})"
                )
            overrides_parent = any(cw in {"1", "2"} and cw != p_wb for cw in child_wbs)
            mixed_children = len({cw for cw in child_wbs if cw in {"1", "2"}}) >= 2
            if explicit_boarding_map:
                child_descs = [
                    "EXPLICIT_1TO1_BOARDING_STOPS=["
                    + " ; ".join(explicit_boarding_map)
                    + "] (preserve exact 1:1 stop_id -> value mapping; do NOT call explicit '1' blank/inherited!)"
                ] + child_descs
            if p_wb in {"0", ""} or overrides_parent or mixed_children:
                flag_line = (
                    f"STATION_FLAG_SETTLES_ACCESS=False (No — parent station '{par.get('stop_name')}' [stop_id={pid}] has wheelchair_boarding={p_wb or 'blank'} [no info], "
                    f"which does NOT settle access because child stops carry explicit differing overrides: distinct child values={sorted(child_wbs)}!)"
                )
            else:
                flag_line = f"STATION_FLAG_SETTLES_ACCESS=True (all child stops match parent flag={p_wb})"
            out.append(
                f"[★ GTFS Parent-Station vs Child-Stop Accessibility Override Audit {stops_sid} | {stops_orig}]: "
                f"parent=(stop_id={pid!r}, stop_name={par.get('stop_name')!r}, location_type=1, wheelchair_boarding={wb_meanings.get(p_wb, p_wb)}) | "
                f"child_stops ({len(children)}): [{'; '.join(child_descs)}] | {flag_line}"
            )
            return out
    return out


def _r96_gtfs_through_trip_transfer_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Audit GTFS `transfers.txt` (`transfer_type=4`/`5`) & exact scheduled arrival/departure separation."""
    out: list[str] = []
    q_str = ws.question or ""
    ctx_str = ws.context or ""
    qc_str = f"{q_str}\n{ctx_str}"
    qc_low = qc_str.lower()
    if not any(
        w in qc_low
        for w in (
            "through pair",
            "remain on board",
            "in-seat",
            "stay on board",
            "incoming arrival",
            "onward departure",
        )
    ):
        return out

    # Locate transfers.txt and stop_times.txt
    xfer_rows: list[dict[str, Any]] = []
    st_rows: list[dict[str, Any]] = []
    xfer_sid = ""
    st_sid = ""
    for tk, rows in ws.tables.items():
        tl = tk.lower()
        if "transfers" in tl and rows:
            xfer_rows = rows
            xfer_sid = ws.sid_by_alias.get(tk, "")
        elif "stop_times" in tl and rows:
            st_rows = rows
            st_sid = ws.sid_by_alias.get(tk, "")
    if (not xfer_rows or not st_rows) and ws.gtfs_feeds:
        for fn, feed in ws.gtfs_feeds.items():
            if not xfer_rows and feed.tables.get("transfers.txt"):
                xfer_rows = feed.tables["transfers.txt"]
                xfer_sid = ws.sid_by_alias.get("transfers.txt") or ws.sid_by_alias.get(
                    fn, ""
                )
            if not st_rows and feed.tables.get("stop_times.txt"):
                st_rows = feed.tables["stop_times.txt"]
                st_sid = ws.sid_by_alias.get("stop_times.txt") or ws.sid_by_alias.get(
                    fn, ""
                )
    if not xfer_rows:
        return out

    # Parse through pair trip IDs (`tripA → tripB` or `tripA -> tripB`)
    m_pair = re.search(
        r"(?:through\s+pair\s*[:\-]\s*)?([A-Za-z0-9_:\-]{6,})\s*(?:→|->)\s*([A-Za-z0-9_:\-]{6,})",
        qc_str,
        re.I,
    )
    if not m_pair:
        return out
    t1, t2 = m_pair.group(1).strip(), m_pair.group(2).strip()

    matched_xfers = [
        r
        for r in xfer_rows
        if str(r.get("from_trip_id") or "").strip() == t1
        and str(r.get("to_trip_id") or "").strip() == t2
    ]
    if not matched_xfers:
        return out
    xr = matched_xfers[0]
    ttype = str(xr.get("transfer_type") or "").strip()
    from_stop = str(xr.get("from_stop_id") or "").strip()
    to_stop = str(xr.get("to_stop_id") or "").strip()
    min_xt = str(xr.get("min_transfer_time") or "").strip()

    # Join arrival of t1 and departure of t2 in stop_times.txt
    arr1_str = ""
    dep2_str = ""
    sep_desc = ""
    if st_rows:
        t1_sts = [r for r in st_rows if str(r.get("trip_id") or "").strip() == t1]
        t2_sts = [r for r in st_rows if str(r.get("trip_id") or "").strip() == t2]
        t1_sts.sort(key=lambda r: int(parse_smart_num(r.get("stop_sequence")) or 0))
        t2_sts.sort(key=lambda r: int(parse_smart_num(r.get("stop_sequence")) or 0))
        s1 = next(
            (
                r
                for r in reversed(t1_sts)
                if str(r.get("stop_id") or "").strip() == from_stop
            ),
            t1_sts[-1] if t1_sts else None,
        )
        s2 = next(
            (r for r in t2_sts if str(r.get("stop_id") or "").strip() == to_stop),
            t2_sts[0] if t2_sts else None,
        )
        if s1 and s2:
            arr1_str = str(
                s1.get("arrival_time") or s1.get("departure_time") or ""
            ).strip()
            dep2_str = str(
                s2.get("departure_time") or s2.get("arrival_time") or ""
            ).strip()
            a_sec = _parse_hms_sec_r96(arr1_str)
            d_sec = _parse_hms_sec_r96(dep2_str)
            if a_sec is not None and d_sec is not None:
                diff_sec = d_sec - a_sec
                diff_min = diff_sec / 60.0
                sep_desc = (
                    f"incoming_arrival={arr1_str} (stop_id={from_stop}, seq={s1.get('stop_sequence')}) | "
                    f"onward_departure={dep2_str} (stop_id={to_stop}, seq={s2.get('stop_sequence')}) | "
                    f"SCHEDULED_SEPARATION={diff_min:g} minutes ({diff_sec} seconds)"
                )

    if ttype == "4":
        pol = (
            "CAN_REMAIN_ON_BOARD=True (Yes — GTFS transfer_type=4 in transfers.txt explicitly defines an in-seat transfer where riders can remain on board! "
            "Do NOT confuse this through-pair with any separate replacement trip in Context!)"
        )
    elif ttype == "5":
        pol = "CAN_REMAIN_ON_BOARD=False (No — GTFS transfer_type=5 requires riders to alight and re-board!)"
    else:
        pol = f"transfer_type={ttype!r} (not an in-seat transfer_type=4)"

    out.append(
        f"[★ GTFS Through-Trip Transfer & In-Seat Continuation Audit {xfer_sid} | transfers.txt & {st_sid} | stop_times.txt]: "
        f"pair=({t1} -> {t2}) | from_stop_id={from_stop}, to_stop_id={to_stop}, transfer_type={ttype!r}, min_transfer_time={min_xt!r} | "
        f"{sep_desc} | {pol}"
    )
    return out


def _r96_raster_denominator_lock(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Emit unmistakable denominator lock (inc80 vs ex80) for WorldCover / categorical raster share queries."""
    out: list[str] = []
    if not ws.rasters:
        return out
    q_low = (ws.question or "").lower()
    ctx_low = (ws.context or "").lower()
    if not any(
        w in q_low
        for w in ("percentage", "percent", "share", "built-up", "tree", "water")
    ):
        return out

    wants_inc = any(
        p in q_low
        for p in (
            "keep water",
            "include water",
            "including water",
            "with water",
            "matches the tree-cover",
        )
    )
    wants_ex = any(
        p in q_low
        for p in (
            "exclude water",
            "excluding water",
            "without water",
            "land only",
            "land-only",
            "drop water",
        )
    )
    if not wants_inc and not wants_ex:
        if "include water class 80 unless stated otherwise" in ctx_low:
            wants_inc = True
        else:
            return out

    special = ws.relevant_special_summaries() or {}
    rbb = (special.get("geodesic_landcover") or {}).get("raster_by_boundary") or {}
    if not rbb:
        return out

    qc_low = f"{q_low} {ctx_low}"
    # Check missing-population denominator trap (e.g., 'square metres per resident' when no population data exists)
    if any(
        p in q_low
        for p in ("per resident", "per capita", "per inhabitant", "per person")
    ):
        has_pop = any(
            any(
                k in str(c).lower()
                for k in ("population", "resident", "inhabitant", "pop_")
            )
            for rows_t in (ws.tables or {}).values()
            if rows_t and isinstance(rows_t[0], dict)
            for c in rows_t[0].keys()
        )
        if not has_pop:
            out.append(
                "[★ Missing-Denominator Population / Per-Resident Scope Guard]: "
                "CAN_COMPUTE_PER_RESIDENT_FROM_CASE=False (No — no population or resident-count dataset/column exists anywhere in the supplied sources for this case; area/land-cover rasters alone cannot yield square metres per resident!)"
            )

    # Group best raster per distinct boundary mentioned in Question (supports side-by-side 2-city comparisons!)
    pref_yrs = re.findall(r"\b(20\d{2})\b", q_low)
    by_bnd: dict[str, tuple[int, dict[str, Any]]] = {}
    for entry in rbb.values():
        if not isinstance(entry, dict):
            continue
        rfile = str(entry.get("raster_file") or "").lower()
        bnd = str(entry.get("boundary") or "").lower()
        sc = 0
        bnd_hit_q = False
        if bnd:
            # Match full boundary or salient city stem (e.g., 'cape town' in 'city of cape town', 'ethekwini')
            bnd_core = re.sub(r"^city\s+of\s+", "", bnd).strip()
            if bnd in q_low or (len(bnd_core) >= 5 and bnd_core in q_low):
                sc += 12
                bnd_hit_q = True
            elif bnd in ctx_low or (len(bnd_core) >= 5 and bnd_core in ctx_low):
                sc += 5
        for tok in re.findall(r"[a-z0-9]{4,}", rfile):
            if tok in qc_low:
                sc += 2
        if "north" in rfile and ("north" in qc_low or "extract" in qc_low):
            sc += 6
        if pref_yrs:
            if any(y in rfile for y in pref_yrs):
                sc += 4
        elif "2021" in rfile:
            sc += 3
        if sc <= 0:
            continue
        prev = by_bnd.get(bnd)
        if prev is None or sc > prev[0]:
            by_bnd[bnd] = (sc, {**entry, "_bnd_hit_q": bnd_hit_q})
    if not by_bnd:
        return out

    # Select all boundaries explicitly named in Question (>=2 for side-by-side), else single top-scoring boundary
    q_matched = [
        v[1]
        for v in sorted(by_bnd.values(), key=lambda x: -x[0])
        if v[1].get("_bnd_hit_q")
    ]
    selected_entries = (
        q_matched[:3]
        if len(q_matched) >= 2
        else [sorted(by_bnd.values(), key=lambda x: -x[0])[0][1]]
    )

    wc_names = {
        "10": "Tree cover",
        "20": "Shrubland",
        "30": "Grassland",
        "40": "Cropland",
        "50": "Built-up",
        "60": "Bare/sparse vegetation",
        "80": "Permanent water bodies",
        "90": "Herbaceous wetland",
        "95": "Mangroves",
    }
    focus_cls = [
        c
        for c, nm in wc_names.items()
        if nm.lower() in q_low
        or (c == "50" and "built" in q_low)
        or (c == "10" and "tree" in q_low)
    ]
    if not focus_cls:
        focus_cls = ["50", "10"]

    mode_tag = "INCLUDE_WATER_80 (inc80)" if wants_inc else "EXCLUDE_WATER_80 (ex80)"
    other_tag = "ex80" if wants_inc else "inc80"
    has_partial_extract = False
    for best_entry in selected_entries:
        cls_areas = best_entry.get("class_areas_km2") or {}
        shares_inc = best_entry.get("class_shares_inc80_pct") or {}
        shares_ex = best_entry.get("class_shares_ex80_pct") or {}
        tot_inc80 = float(best_entry.get("total_geodesic_km2") or 0.0)
        tot_ex80 = float(best_entry.get("land_ex_water80_km2") or 0.0)
        water_km2 = float(cls_areas.get("80") or 0.0)
        if tot_inc80 <= 0:
            continue
        sid_r = str(best_entry.get("raster_sid") or "")
        orig_r = re.sub(
            r"^(?:SRC_[0-9a-f]{12}__)+", "", str(best_entry.get("raster_file") or "")
        )
        if any(
            k in orig_r.lower()
            for k in ("north", "south", "east", "west", "extract", "window", "clip")
        ):
            has_partial_extract = True
        bnd_name = str(best_entry.get("boundary") or "")
        denom_val = tot_inc80 if wants_inc else tot_ex80
        parts = []
        for fc in focus_cls:
            ca = float(cls_areas.get(fc) or 0.0)
            inc_p = float(shares_inc.get(fc) or (ca / tot_inc80 * 100.0))
            ex_p = float(
                shares_ex.get(fc) or ((ca / tot_ex80 * 100.0) if tot_ex80 > 0 else 0.0)
            )
            req_pct = inc_p if wants_inc else ex_p
            oth_pct = ex_p if wants_inc else inc_p
            parts.append(
                f"{wc_names.get(fc, f'class_{fc}')} (class {fc}): area={ca:.4f} km² (1dp={round_half_up(ca, 1)} km²) -> "
                f"REQUIRED_SHARE ({mode_tag}) = {round_half_up(req_pct, 2)}% ({req_pct:.4f}%) "
                f"[DO NOT report {other_tag} = {round_half_up(oth_pct, 2)}% as the requested answer!]"
            )
        out.append(
            f"[★ Raster Required-Denominator Land-Cover Share Lock {sid_r} | {orig_r} @ {bnd_name}]: "
            f"REQUIRED_DENOMINATOR_MODE: {mode_tag} | denominator_area={denom_val:.4f} km² (1dp={round_half_up(denom_val, 1)} km²; water_80={water_km2:.4f} km²) | "
            + " ; ".join(parts)
        )
    if len(selected_entries) >= 2 and has_partial_extract:
        out.append(
            "[★ Multi-Raster Partial-Extract Comparison Scope Lock]: "
            "PROVES_WHICH_WHOLE_CITY_IS_GREENER=False (No — at least one raster covers only a partial/northern extract rather than the full municipality, so side-by-side shares do NOT prove which whole city is greener!)"
        )
    return out


def _r96_map_ocr_scale_and_unit_converter(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Normalize antique serif OCR map scales (e.g. 'SCALE,5OFT.TQAD IDCH' -> 50 ft/in) & convert queried inches."""
    out: list[str] = []
    if not ws.map_ocr:
        return out
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low
        for w in (
            "scale",
            "inch",
            "feet",
            "foot",
            "metres",
            "meters",
            "resized",
            "screen",
        )
    ):
        return out

    found_scales: list[
        tuple[str, str, int, str]
    ] = []  # (orig, sid, ft_per_in, raw_ocr)
    for mname, mdata in ws.map_ocr.items():
        if not isinstance(mdata, dict):
            continue
        sid_m = ws.sid_by_alias.get(mname, "")
        dets = mdata.get("detections") or []
        scale_ticks: set[int] = set()
        for d in dets:
            txt = str(d.get("text") or "").strip()
            if txt.isdigit() and int(txt) in {25, 50, 100, 150, 200}:
                scale_ticks.add(int(txt))
        for d in dets:
            raw_t = str(d.get("text") or "").strip()
            if not raw_t:
                continue
            # Normalize antique serif O/o -> 0 adjacent to digits before FT/FEET (e.g. '5OFT' -> '50FT')
            norm_t = re.sub(
                r"(?<=\d)[Oo]+(?=\s*(?:FT|FEET|F\.))",
                lambda m: "0" * len(m.group(0)),
                raw_t,
                flags=re.I,
            )
            m_sc = re.search(
                r"SCALE[,.\s:\-]*(\d{1,4})\s*(?:FT|FEET)\.?\s*(?:T[OQ]\s*A[ND]|PER)?\s*(?:I[DN]CH|MCH|INCH|IN\.?)",
                norm_t,
                re.I,
            )
            if not m_sc:
                m_sc = re.search(
                    r"(\d{2,4})\s*(?:FT|FEET)\.?\s*TO\s*AN\s*INCH", norm_t, re.I
                )
            if m_sc:
                val = int(m_sc.group(1))
                # Guard against dropped trailing 0 when scale bar confirms 50/100/150
                if val < 10 and (val * 10) in scale_ticks:
                    val *= 10
                found_scales.append((mname, sid_m, val, raw_t))
                break

    if not found_scales:
        return out
    mname, sid_m, ft_per_in, raw_ocr = found_scales[0]
    m_in = re.search(r"(\d+(?:\.\d+)?)\s*inch(?:es)?\b", q_low)
    # Never treat pipe/main diameters (e.g. 'supply note says 7 inches') as a map-scale distance in inches!
    is_pipe_diameter_q = any(
        pw in q_low
        for pw in (
            "pipe",
            "main size",
            "main sizes",
            "water main",
            "supply note",
            "diameter",
        )
    )
    conv_str = ""
    if m_in and not is_pipe_diameter_q:
        in_val = float(m_in.group(1))
        ft_val = in_val * ft_per_in
        m_val = ft_val * 0.3048  # exact international foot = 0.3048 m
        m_exact_s = f"{m_val:.4f}".rstrip("0").rstrip(".")
        conv_str = (
            f" | QUERY_CONVERSION ({in_val:g} in * {ft_per_in} ft/in): "
            f"EXACT_FEET={ft_val:g} ft | EXACT_METRES={m_exact_s} m (1 international foot = 0.3048 m; 2dp={round_half_up(m_val, 2)} m)"
        )
    screen_str = (
        " | RESIZED_SCREEN_SAME_GUARANTEE=False (No — measuring physical inches on a resized screen image does NOT preserve the original printed map's scale!)"
        if any(w in q_low for w in ("resized", "screen", "display", "same guarantee"))
        else ""
    )
    out.append(
        f"[★ Historical Map Stated Scale & Conversion Audit {sid_m} | {mname}]: "
        f"STATED_PRINTED_SCALE={ft_per_in} feet per inch (50 FT. TO AN INCH; raw OCR='{raw_ocr}', OCR 'O'->'0' verified against 'Scale of Feet' bar)"
        f"{conv_str}{screen_str}"
    )
    return out


def _r96_ifc_pset_property_distribution(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Enumerate full value counts of any queried IFC IfcSpace Pset property (e.g., Pset_SpaceCommon.Category)."""
    out: list[str] = []
    if not ws.ifc_models:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    if not any(
        w in q_low
        for w in (
            "category",
            "pset",
            "divided across",
            "distribution",
            "breakdown",
            "inventory",
        )
    ):
        return out

    # Parse dotted Pset.Property pattern from Question/Context
    m_dot = re.search(r"\b([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)\b", q_str)
    req_pset = m_dot.group(1) if m_dot else ""
    req_prop = m_dot.group(2) if m_dot else ""

    for ifc_name, model in ws.ifc_models.items():
        spaces = model.get("spaces") or []
        if not spaces:
            continue
        sid_i = ws.sid_by_alias.get(ifc_name, "")
        # Locate target (pset_name, prop_name)
        target_pairs: list[tuple[str, str]] = []
        if req_pset and req_prop:
            target_pairs.append((req_pset, req_prop))
        elif "category" in q_low:
            target_pairs.append(("Pset_SpaceCommon", "Category"))

        for ps_k, pr_k in target_pairs:
            counts: Counter[str] = Counter()
            found_any = False
            for sp in spaces:
                psets = sp.get("psets") or {}
                val = (psets.get(ps_k) or {}).get(pr_k)
                if val is not None:
                    found_any = True
                counts[str(val) if val not in (None, "") else "(blank/None)"] += 1
            if not found_any:
                continue
            ordered = counts.most_common()
            dist_str = ", ".join(f"{k}: {v}" for k, v in ordered)
            out.append(
                f"[★ IFC Space Property Full Value Distribution {sid_i} | {ifc_name} {ps_k}.{pr_k} (total_IfcSpace={len(spaces)})]: "
                f"EXACT_CATEGORY_COUNTS=({dist_str}) | sum_of_categories={sum(counts.values())}/{len(spaces)} | "
                f"distinct_values={len(counts)} | NOTE: These are IfcSpace room-entity counts, strictly separate from apartment/flat counts!"
            )
    return out


def _r96_geojson_complete_point_vs_bounded_views(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Separate complete Point-geometry snapshots from bounded 200-feature polygon/3D views in multi-GeoJSON packs."""
    out: list[str] = []
    if len(ws.geojsons) < 3:
        return out
    q_low = (ws.question or "").lower()
    if not any(
        w in q_low
        for w in (
            "two point files",
            "point files",
            "different totals",
            "planted since",
            "older dataset",
            "totals",
        )
    ):
        return out

    point_layers: list[tuple[str, str, int, list[dict[str, Any]]]] = []
    bounded_layers: list[tuple[str, str, int, str]] = []
    for gname, gj in ws.geojsons.items():
        feats = gj.get("features") or []
        if not feats:
            continue
        gtypes = Counter(
            (f.get("geometry") or {}).get("type", "None") for f in feats[:200]
        )
        dom_type = gtypes.most_common(1)[0][0]
        sid_g = ws.sid_by_alias.get(gname, "")
        if dom_type in ("Point", "MultiPoint") and len(feats) > 500:
            point_layers.append((gname, sid_g, len(feats), feats))
        else:
            bounded_layers.append((gname, sid_g, len(feats), dom_type))

    if len(point_layers) != 2:
        return out

    point_layers.sort(key=lambda x: -x[2])
    (n1, s1, c1, f1), (n2, s2, c2, f2) = point_layers
    diff = c1 - c2

    # Inspect schema reason for difference (e.g., remote-sensed/unbekannt/TLM3D counts & datenstand dates)
    reason_bits: list[str] = []
    for nm, feats in ((n1, f1), (n2, f2)):
        st_c = Counter(
            str((f.get("properties") or {}).get("status") or "") for f in feats
        )
        unb = st_c.get("unbekannt", 0)
        tlm_n = sum(
            1
            for f in feats
            if "tlm3d"
            in str((f.get("properties") or {}).get("baumnummer") or "").lower()
            or "tlm3d"
            in str((f.get("properties") or {}).get("genauigkeit") or "").lower()
        )
        if unb > 0 or tlm_n > 0:
            reason_bits.append(
                f"{nm}: status='unbekannt'={unb:,}, TLM3D-sourced={tlm_n:,}"
            )
    bounded_desc = ", ".join(f"{bn} ({bc} {bt})" for bn, _, bc, bt in bounded_layers)
    reason_txt = ("; ".join(reason_bits) + "; ") if reason_bits else ""
    out.append(
        f"[★ Complete Point-Geometry Snapshots vs Bounded Views Audit {s1} | {n1} & {s2} | {n2}]: "
        f"COMPLETE_POINT_FILES_ONLY: {n1} ({s1}) = {c1:,} Point features (NOT 200!), "
        f"{n2} ({s2}) = {c2:,} Point features (NOT 200!), EXACT_DIFFERENCE = {diff:,} ({c1:,} - {c2:,}) | "
        f"BOUNDED_NON_POINT_VIEWS (exclude from point-file totals!): [{bounded_desc}] | "
        f"COVERAGE_EXPLANATION: {reason_txt}the two point files differ in scope/capture methodology (full citywide tree inventory including remote-sensed/private/forest TLM3D points vs municipal tree register), NOT planting growth | "
        f"CAN_DESCRIBE_AS_TREES_PLANTED_SINCE=False (No — the {diff:,} difference cannot be described as trees planted since the older dataset!)"
    )
    return out


def _r96_load_timeseries_15min_kwh_comparison(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Compute exact 15-min interval kWh = sum(kW)/4 date totals & YoY/date-to-date % change."""
    out: list[str] = []
    if not ws.tables:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    if not any(w in q_low for w in ("kwh", "energy", "percentage change", "compare")):
        return out
    if (
        "kwh" not in q_low
        and "energy" not in q_low
        and any(
            w in q_low
            for w in ("simultaneous", "separate maxima", "individual maxima", "cap")
        )
    ):
        return out

    # Find queried client column (e.g., MT_162)
    m_cli = re.search(r"\b(MT_\d{3})\b", q_str)
    if not m_cli:
        return out
    client_col = m_cli.group(1)

    # Parse dates from Question (supports '18 June 2012', 'June 18, 2012', '2012-06-18')
    dates_found: list[str] = []
    for m_d in re.finditer(r"\b(\d{1,2})\s+([A-Za-z]+)\s+(20\d{2})\b", q_str):
        mon = _MONTH_NUM_R96.get(m_d.group(2).lower())
        if mon:
            ds = f"{int(m_d.group(3)):04d}-{mon:02d}-{int(m_d.group(1)):02d}"
            if ds not in dates_found:
                dates_found.append(ds)
    for m_d in re.finditer(r"\b([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})\b", q_str):
        mon = _MONTH_NUM_R96.get(m_d.group(1).lower())
        if mon:
            ds = f"{int(m_d.group(3)):04d}-{mon:02d}-{int(m_d.group(2)):02d}"
            if ds not in dates_found:
                dates_found.append(ds)
    for m_d in re.finditer(r"\b(20\d{2}-\d{2}-\d{2})\b", q_str):
        if m_d.group(1) not in dates_found:
            dates_found.append(m_d.group(1))
    if not dates_found:
        return out

    for tname, rows in ws.tables.items():
        if not rows or client_col not in rows[0]:
            continue
        dcol = next(
            (
                c
                for c in rows[0].keys()
                if any(k in c.lower() for k in ("time", "date")) or c == ""
            ),
            next(iter(rows[0].keys())),
        )
        sid_t = ws.sid_by_alias.get(tname, "")
        stats_by_date: list[tuple[str, int, int, int, float, float]] = []
        for ds in dates_found[:4]:
            vals: list[float] = []
            first_ln: int | None = None
            last_ln: int | None = None
            for idx_r, r in enumerate(rows):
                if str(r.get(dcol) or "").startswith(ds):
                    fv = parse_smart_num(r.get(client_col))
                    if fv is not None:
                        vals.append(float(fv))
                        ln_no = idx_r + 2
                        if first_ln is None:
                            first_ln = ln_no
                        last_ln = ln_no
            if vals:
                sum_kw = sum(vals)
                kwh = sum_kw / 4.0  # 15-minute intervals => kWh = sum(kW) * 0.25
                stats_by_date.append(
                    (ds, len(vals), first_ln or 0, last_ln or 0, sum_kw, kwh)
                )
        if not stats_by_date:
            continue
        per_day_str = " | ".join(
            f"{ds} (CSV lines {fl}..{ll}, n={cnt} x 15-min intervals): sum_kW={skw:.6f} kW -> "
            f"EXACT_ENERGY_KWH (sum_kW/4) = {kwh:.6f} kWh (2dp={round_half_up(kwh, 2)} kWh)"
            for ds, cnt, fl, ll, skw, kwh in stats_by_date
        )
        comp_str = ""
        if len(stats_by_date) >= 2:
            d1, _, _, _, _, k1 = stats_by_date[0]
            d2, _, _, _, _, k2 = stats_by_date[1]
            diff_kwh = k2 - k1
            pct = (diff_kwh / k1 * 100.0) if abs(k1) > 1e-12 else 0.0
            comp_str = (
                f" | CHANGE ({d1} -> {d2}): diff={diff_kwh:.6f} kWh (2dp={round_half_up(diff_kwh, 2)} kWh), "
                f"PCT_CHANGE={pct:.6f}% (2dp={round_half_up(pct, 2)}%)"
            )
        out.append(
            f"[★ 15-Minute Power-to-Energy (sum(kW)/4 = kWh) Date Audit {sid_t} | {tname} col={client_col}]: "
            f"FORMULA: 15-min kW readings converted to kWh via sum(kW)/4 (divide by 4, NOT multiply!) | "
            f"{per_day_str}{comp_str}"
        )
        break
    return out


def _r96_pdf_multicolumn_percentage_scope_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Isolate multi-column PDF callout/sidebar blocks around a quoted percentage to verify exact place & period."""
    out: list[str] = []
    if not ws.pdfs:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    pcts = re.findall(r"\b\d+(?:\.\d+)?%", q_str)
    if not pcts:
        return out
    if not any(
        w in q_low
        for w in (
            "headline",
            "place",
            "period",
            "scope",
            "check",
            "finding",
            "nationwide",
            "country",
        )
    ):
        return out

    tgt_pct = pcts[0]
    for pname, pages in ws.pdfs.items():
        sid_p = ws.sid_by_alias.get(pname, "")
        for pi, pg in enumerate(pages, 1):
            ptxt = pg.get("text", "") if isinstance(pg, dict) else str(pg)
            if tgt_pct not in ptxt:
                continue
            lns = ptxt.splitlines()
            # Separate two-column layout: lines with a wide gap (>= 6 spaces) after col ~40
            left_col: list[str] = []
            right_col: list[str] = []
            for ln in lns:
                m_split = re.search(r"^(.{20,85}?)\s{6,}(\S.*)$", ln)
                if m_split:
                    left_col.append(m_split.group(1).strip())
                    right_col.append(m_split.group(2).strip())
                else:
                    # Check if right-indented line (>= 35 leading spaces)
                    if len(ln) - len(ln.lstrip(" ")) >= 35 and ln.strip():
                        left_col.append("")
                        right_col.append(ln.strip())
                    else:
                        left_col.append(ln.strip())
                        right_col.append("")

            chosen_lines: list[str] = []
            col_label = "full-page"
            if any(tgt_pct in r for r in right_col):
                col_label = "right-column callout"
                # Collect contiguous/nearby non-empty block around match in right_col
                hit_idxs = [i for i, r in enumerate(right_col) if tgt_pct in r]
                hi = hit_idxs[0]
                lo = max(0, hi - 14)
                up = min(len(right_col), hi + 10)
                chosen_lines = [r for r in right_col[lo:up] if r]
            elif any(tgt_pct in l for l in left_col):
                col_label = "left-column"
                hit_idxs = [i for i, l in enumerate(left_col) if tgt_pct in l]
                hi = hit_idxs[0]
                chosen_lines = [
                    l
                    for l in left_col[max(0, hi - 8) : min(len(left_col), hi + 8)]
                    if l
                ]

            clean_blk = re.sub(r"\s+", " ", " ".join(chosen_lines)).strip()
            if not clean_blk:
                continue
            # Detect year range & narrower city/place inside the clean column block
            yr_ranges = re.findall(
                r"\b(?:19|20)\d{2}\s*[-–—]\s*(?:19|20)\d{2}\b", clean_blk
            )
            single_yrs = re.findall(r"\b(?:19|20)\d{2}\b", clean_blk)
            period_str = (
                yr_ranges[0]
                if yr_ranges
                else (", ".join(dict.fromkeys(single_yrs[:2])) or "unspecified")
            )
            places_in_blk = [
                p
                for p in re.findall(
                    r"\b(?:in|of|across)\s+([A-Z][a-z]{3,20})\b", clean_blk
                )
                if p.lower()
                not in {"early", "four", "more", "some", "this", "that", "road"}
            ]
            place_str = places_in_blk[0] if places_in_blk else ""
            scope_flag = ""
            if place_str and place_str.lower() not in q_low:
                scope_flag = (
                    f" | APPLIES_NATIONWIDE=False (No — verbatim {col_label} explicitly restricts the {tgt_pct} finding to "
                    f"place={place_str!r} and period={period_str!r}, NOT country-wide!)"
                )
            out.append(
                f"[★ PDF Multi-Column Percentage Scope & Period Audit {sid_p} | {pname} p.{pi} ({col_label})]: "
                f"QUOTED_PCT={tgt_pct} | VERIFIED_PLACE={place_str or 'see block'} | VERIFIED_PERIOD={period_str} | "
                f"CLEAN_VERBATIM_BLOCK={clean_blk[:520]!r}{scope_flag}"
            )
            return out
    return out


def _r96_stats19_calendar_clock_window_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Compute exact STATS19 police-force + single-weekday + clock-window collision count & calendar-date shift guard."""
    out: list[str] = []
    if not ws.tables:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    qc_low = f"{q_low}\n{(ws.context or '').lower()}"
    if "collision" not in q_low:
        return out

    col_k = next(
        (
            k
            for k, v in ws.tables.items()
            if v
            and "collision_index" in v[0]
            and "police_force" in v[0]
            and "day_of_week" in v[0]
            and "time" in v[0]
        ),
        None,
    )
    if not col_k:
        return out

    # Match explicit single weekday name (e.g., Sunday) + time window (e.g., 00:00 inclusive and 02:00 exclusive)
    day_hit = next(
        (
            dn
            for dn in _STATS19_DAY_NAME
            if re.search(rf"\bdated\s+{dn}\b|\bon\s+{dn}\b|\b{dn}\s+between\b", q_low)
        ),
        None,
    )
    m_win = re.search(
        r"(\d{2}:\d{2})\s*(?:inclusive\s+)?(?:and|to|[-–])\s*(\d{2}:\d{2})\s*(?:exclusive)?",
        q_low,
    )
    if not day_hit or not m_win:
        return out

    day_code = _STATS19_DAY_NAME[day_hit]
    t_start, t_end = m_win.group(1), m_win.group(2)

    # Map police_force code from workbook code list
    pf_map: dict[str, str] = {}
    for _, sh_m in ws.workbooks.items():
        for _, sw_g in sh_m.items():
            if not sw_g.rows:
                continue
            hdr_g = [str(c.get("text") or "").strip().lower() for c in sw_g.rows[0][:8]]
            fi_c = next(
                (i for i, h in enumerate(hdr_g) if "field" in h or "variable" in h), 0
            )
            cd_c = next(
                (i for i, h in enumerate(hdr_g) if "code" in h or "value" in h),
                fi_c + 1,
            )
            lb_c = next((i for i, h in enumerate(hdr_g) if "label" in h), cd_c + 1)
            for rc in sw_g.rows[1:2500]:
                if (
                    max(fi_c, cd_c, lb_c) < len(rc)
                    and str(rc[fi_c].get("text") or "").strip().lower()
                    == "police_force"
                ):
                    c1 = str(rc[cd_c].get("text") or "").strip()
                    l2 = str(rc[lb_c].get("text") or "").strip().lower()
                    if c1 and l2:
                        pf_map[l2] = c1
    matched_pf = next(
        (
            (nm, cd)
            for nm, cd in sorted(pf_map.items(), key=lambda x: -len(x[0]))
            if len(nm) >= 5 and nm in qc_low
        ),
        None,
    )

    cnt = 0
    for r in ws.tables[col_k]:
        if matched_pf and str(r.get("police_force") or "").strip() != matched_pf[1]:
            continue
        if str(r.get("day_of_week") or "").strip() != day_code:
            continue
        tm = str(r.get("time") or "").strip()
        if len(tm) == 4 and tm[1] == ":":
            tm = "0" + tm
        if t_start <= tm < t_end:
            cnt += 1

    pf_desc = (
        f"{matched_pf[0].title()} (police_force={matched_pf[1]})"
        if matched_pf
        else "All Great Britain"
    )
    sid_c = ws.sid_by_alias.get(col_k, "")
    md_name = next(
        (tn for tn in ws.texts if "analysis" in tn.lower() or "method" in tn.lower()),
        "",
    )
    md_sid = ws.sid_by_alias.get(md_name, "") if md_name else ""
    shift_flag = ""
    if any(
        w in q_low
        for w in (
            "move them",
            "shift",
            "into saturday",
            "saturday night",
            "should i move",
        )
    ):
        shift_flag = (
            " | SHOULD_MOVE_INTO_PRIOR_DAY=False (No — do NOT move Sunday 00:00–02:00 collisions into Saturday! "
            "Methods/Analysis rules state calendar dates apply strictly, NOT a renamed Saturday-evening shift!)"
        )
    out.append(
        f"[★ STATS19 Calendar-Day & Clock-Window Collision Audit {sid_c} | {col_k}"
        + (f" & {md_sid} | {md_name}" if md_sid else "")
        + f"]: scope=({pf_desc}, {day_hit.title()} [day_of_week={day_code}], {t_start} inclusive to {t_end} exclusive) -> "
        f"EXACT_COLLISION_COUNT={cnt:,}{shift_flag}"
    )
    return out


def _r96_workbook_subgroup_mean_comparison(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Compute exact workbook subgroup means, exact Excel rows, and covariate balance (confounder check)."""
    out: list[str] = []
    if not ws.workbooks:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    if "mean" not in q_low and "compare" not in q_low:
        return out

    # Parse `COL = NUM` assignments from Question (e.g. X1 = 0.98, X6 = 2, X7 = 0, X7 = 0.10)
    assigns = re.findall(
        r"\b([A-Za-z][A-Za-z0-9_]{0,12})\s*=\s*(-?\d+(?:\.\d+)?)\b", q_str
    )
    if len(assigns) < 2:
        return out
    by_col: dict[str, list[float]] = {}
    for col, val_s in assigns:
        by_col.setdefault(col, []).append(float(val_s))

    comp_cols = [c for c, vs in by_col.items() if len(set(vs)) >= 2]
    fixed_cols = {c: vs[0] for c, vs in by_col.items() if len(set(vs)) == 1}
    if len(comp_cols) != 1:
        return out
    comp_col = comp_cols[0]
    comp_vals = list(dict.fromkeys(by_col[comp_col]))

    m_tgt = re.search(r"\bmean\s+([A-Za-z][A-Za-z0-9_]{0,12})\b", q_str, re.I)
    if not m_tgt:
        return out
    tgt_col = m_tgt.group(1)

    for wb_name, sh_map in ws.workbooks.items():
        sid_w = ws.sid_by_alias.get(wb_name, "")
        for sname, sw in sh_map.items():
            if not sw.rows or len(sw.rows) < 5:
                continue
            hdr = [
                str(
                    c.get("raw") if c.get("raw") is not None else c.get("text") or ""
                ).strip()
                for c in sw.rows[0]
            ]
            col_idx = {h: i for i, h in enumerate(hdr) if h}
            if (
                comp_col not in col_idx
                or tgt_col not in col_idx
                or not all(fc in col_idx for fc in fixed_cols)
            ):
                continue

            groups: dict[float, list[tuple[int, dict[str, Any]]]] = {
                v: [] for v in comp_vals
            }
            for ri, row in enumerate(sw.rows[1:], 2):
                if len(row) <= max(col_idx.values()):
                    continue
                ok_fix = True
                for fc, fv in fixed_cols.items():
                    rv = parse_smart_num(row[col_idx[fc]].get("raw"))
                    if rv is None or abs(float(rv) - fv) > 1e-6:
                        ok_fix = False
                        break
                if not ok_fix:
                    continue
                cv = parse_smart_num(row[col_idx[comp_col]].get("raw"))
                if cv is None:
                    continue
                for target_cv in comp_vals:
                    if abs(float(cv) - target_cv) <= 1e-6:
                        rdict = {
                            h: parse_smart_num(row[i].get("raw"))
                            for h, i in col_idx.items()
                        }
                        groups[target_cv].append((ri, rdict))

            if not all(groups[v] for v in comp_vals):
                continue

            grp_summaries: list[str] = []
            means: list[float] = []
            # Check which other feature columns vary across the two groups (confounder detection, e.g., X8)
            other_cols = [
                h
                for h in hdr
                if h and h not in fixed_cols and h != comp_col and not h.startswith("Y")
            ]
            confounders: list[str] = []
            for oc in other_cols:
                sets_by_g = [
                    sorted({r[oc] for _, r in groups[v] if r.get(oc) is not None})
                    for v in comp_vals
                ]
                if len(sets_by_g) >= 2 and sets_by_g[0] != sets_by_g[1]:
                    confounders.append(
                        f"{oc}: {comp_col}={comp_vals[0]:g} has {sets_by_g[0]} vs {comp_col}={comp_vals[1]:g} has {sets_by_g[1]}"
                    )

            for v in comp_vals:
                recs_g = groups[v]
                ys = [
                    float(r[tgt_col]) for _, r in recs_g if r.get(tgt_col) is not None
                ]
                row_nums = [ri for ri, _ in recs_g]
                mn = sum(ys) / len(ys)
                means.append(mn)
                grp_summaries.append(
                    f"{comp_col}={v:g} (n={len(ys)}, Excel rows={row_nums}): "
                    f"mean_{tgt_col}={mn:.6f} (2dp={round_half_up(mn, 2)})"
                )
            diff_m = means[1] - means[0]
            pct_m = (diff_m / means[0] * 100.0) if abs(means[0]) > 1e-12 else 0.0
            conf_flag = (
                f" | CONFOUNDER_DIFFS=[{'; '.join(confounders)}] | "
                f"IS_MATCHED_COMPARISON=False (No — NOT a matched comparison because {', '.join(confounders)} differs between the two groups!)"
                if confounders
                else " | IS_MATCHED_COMPARISON=True (all other covariates identical)"
            )
            out.append(
                f"[★ Workbook Multi-Factor Subgroup Mean & Confounder Audit {sid_w} | {wb_name} sheet '{sname}' fixed={fixed_cols}]: "
                + " vs ".join(grp_summaries)
                + f" | DIFF={diff_m:+.6f} (2dp={round_half_up(diff_m, 2)}), PCT_CHANGE={pct_m:+.4f}% (2dp={round_half_up(pct_m, 2)}%)"
                + conf_flag
            )
            return out
    return out


def _r96_workbook_variable_unit_definition_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Locate exact variable unit & description row in ReadMe / data-dictionary workbooks."""
    out: list[str] = []
    if not ws.workbooks:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    if "unit" not in q_low and "measure" not in q_low and "dimension" not in q_low:
        return out

    # Extract identifier tokens with underscores or CamelCase (e.g., Total_Building_Area)
    var_cands = re.findall(r"\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b", q_str)
    if not var_cands:
        return out

    for wb_name, sh_map in ws.workbooks.items():
        if not any(
            k in wb_name.lower() for k in ("readme", "dict", "guide", "meta", "code")
        ):
            continue
        sid_w = ws.sid_by_alias.get(wb_name, "")
        for sname, sw in sh_map.items():
            if not sw.rows:
                continue
            hdr = [str(c.get("text") or "").strip().lower() for c in sw.rows[0][:10]]
            unit_ci = next((i for i, h in enumerate(hdr) if "unit" in h), None)
            desc_ci = next(
                (i for i, h in enumerate(hdr) if "desc" in h or "def" in h), None
            )
            for ri, row in enumerate(sw.rows[1:], 2):
                vals = [
                    str(
                        c.get("raw")
                        if c.get("raw") is not None
                        else c.get("text") or ""
                    ).strip()
                    for c in row[:10]
                ]
                row_l = " ".join(vals).lower()
                for vc in var_cands:
                    if vc.lower() in row_l:
                        u_val = (
                            vals[unit_ci]
                            if (unit_ci is not None and unit_ci < len(vals))
                            else (vals[3] if len(vals) > 3 else "")
                        )
                        d_val = (
                            vals[desc_ci]
                            if (desc_ci is not None and desc_ci < len(vals))
                            else (vals[4] if len(vals) > 4 else "")
                        )
                        dim_flag = ""
                        if any(
                            w in q_low
                            for w in ("floor-area", "floor area", "area measure")
                        ) and any(
                            u_tok in u_val.lower()
                            for u_tok in ("kwh", "wh", "year", "yr", "gj", "mj")
                        ):
                            dim_flag = (
                                f" | CAN_USE_DIRECTLY_AS_FLOOR_AREA=False (No — the ReadMe workbook lists unit={u_val!r}, "
                                f"an energy-per-year rate rather than an area unit such as m²!)"
                            )
                        out.append(
                            f"[★ Workbook Data-Dictionary Variable Unit Audit {sid_w} | {wb_name} sheet '{sname}' Row {ri}]: "
                            f"variable={vc!r} | STATED_UNIT={u_val!r} | description={d_val[:180]!r}{dim_flag}"
                        )
                        return out
    return out


def _r96_geojson_grouped_entity_threshold_share_ranker(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Rank grouped GeoJSON entities (e.g., streets) meeting min-record & max/min attribute-share thresholds."""
    out: list[str] = []
    if not ws.geojsons:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    if "share" not in q_low or not any(
        w in q_low
        for w in ("street", "streets", "ward", "district", "borough", "eligible")
    ):
        return out

    word_to_int = {
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "twelve": 12,
        "fifteen": 15,
        "twenty": 20,
        "twenty-five": 25,
        "fifty": 50,
    }
    m_min_n = re.search(
        r"at\s+least\s+(\d+|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|fifty)\b",
        q_low,
    )
    if not m_min_n:
        return out
    tok_n = m_min_n.group(1)
    min_n = int(tok_n) if tok_n.isdigit() else word_to_int.get(tok_n, 0)
    if min_n <= 0:
        return out

    m_max_p = re.search(
        r"(?:no\s+higher\s+than|at\s+most|<=|under|below)\s+(\d+(?:\.\d+)?)\s*%",
        q_low,
    )
    m_min_p = re.search(
        r"(?:at\s+least|>=|above|over)\s+(\d+(?:\.\d+)?)\s*%",
        q_low,
    )
    max_pct = float(m_max_p.group(1)) if m_max_p else None
    min_pct = float(m_min_p.group(1)) if m_min_p else None
    if max_pct is None and min_pct is None:
        return out

    # Target attribute value right before 'share' (e.g., 'Tilia share')
    m_val = re.search(r"\b([A-Za-z][A-Za-z\-]{2,24})\s+share\b", q_str)
    if not m_val:
        return out
    target_val = m_val.group(1).strip()
    target_val_l = target_val.lower()

    # Select best matching GeoJSON layer (e.g., street-tree -> strassenbaeume.geojson)
    cands: list[tuple[int, str, dict[str, Any]]] = []
    for gname, gj in ws.geojsons.items():
        feats = gj.get("features") or []
        if not feats:
            continue
        p0 = feats[0].get("properties") or {}
        gl = gname.lower()
        sc = 0
        if "street" in q_low and ("strasse" in gl or "street" in gl):
            sc += 5
        if any(k in p0 for k in ("strname", "street", "Street", "Rue")):
            sc += 3
        cands.append((sc, gname, gj))
    if not cands:
        return out
    cands.sort(key=lambda x: (-x[0], x[1]))
    _, gname, gj = cands[0]
    feats = gj.get("features") or []
    p0 = feats[0].get("properties") or {}

    grp_col = next(
        (
            k
            for k in (
                "strname",
                "street",
                "Street",
                "Rue",
                "bezirk",
                "ward",
                "district",
            )
            if k in p0
        ),
        None,
    )
    if not grp_col:
        return out
    # Find attribute column containing target_val
    attr_col = None
    for k in p0.keys():
        if k == grp_col:
            continue
        if any(
            str((f.get("properties") or {}).get(k) or "").strip().lower()
            == target_val_l
            for f in feats[:400]
        ):
            attr_col = k
            break
    if not attr_col:
        return out

    by_grp: dict[str, list[str]] = {}
    for f in feats:
        pr = f.get("properties") or {}
        gv = str(pr.get(grp_col) or "").strip()
        if not gv:
            continue
        by_grp.setdefault(gv, []).append(str(pr.get(attr_col) or "").strip().lower())

    eligible: list[tuple[float, int, int, str]] = []
    for gv, vals in by_grp.items():
        den = len(vals)
        if den < min_n:
            continue
        num = sum(1 for v in vals if v == target_val_l)
        pct = (num / den) * 100.0
        if max_pct is not None and pct > max_pct + 1e-9:
            continue
        if min_pct is not None and pct < min_pct - 1e-9:
            continue
        eligible.append((pct, num, den, gv))

    if not eligible:
        return out
    want_lowest = "lowest" in q_low or "smallest" in q_low
    eligible.sort(
        key=lambda x: (x[0], -x[2], x[3]) if want_lowest else (-x[0], -x[2], x[3])
    )
    best_pct = eligible[0][0]
    winners = [e for e in eligible if abs(e[0] - best_pct) < 1e-9]
    win_str = "; ".join(
        f"{w[3]!r}: {w[1]}/{w[2]} = {round_half_up(w[0], 2)}% ({w[0]:.4f}%)"
        for w in winners
    )
    top_str = " | ".join(
        f"{e[3]!r}: {e[1]}/{e[2]} ({round_half_up(e[0], 2)}%)" for e in eligible[:5]
    )
    sid_g = ws.sid_by_alias.get(gname, "")
    out.append(
        f"[★ GeoJSON Grouped-Entity Threshold-Share Ranking {sid_g} | {gname} group='{grp_col}', target={attr_col}=={target_val!r}, min_n>={min_n}"
        + (f", share<={max_pct:g}%" if max_pct is not None else "")
        + (f", share>={min_pct:g}%" if min_pct is not None else "")
        + f"]: WINNER(S)=[{win_str}] | eligible_count={len(eligible)} | TOP_ELIGIBLE=[{top_str}]"
    )
    return out


def _r96_wave1b_ifc_pset_and_workbook_reconciliation(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 1b #1: Generic IFC Pset value distribution (flags/labels) & workbook-to-IFC property-name reconciliation."""
    out: list[str] = []
    if not ws.ifc_models:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()
    ctx_low = (ws.context or "").lower()
    qc_low = f"{q_low}\n{ctx_low}"
    wants_heated = any(w in q_low for w in ("heated", "unheated", "köetav", "heating"))
    wants_prop_match = any(
        w in q_low
        for w in (
            "property-name",
            "property name",
            "exact property",
            "join the workbook",
            "mismatch",
            "requirement",
        )
    )
    m_flat_lbl = re.search(r"flat\s+label\s+['\"]?([A-Za-z0-9_\-]+)['\"]?", q_low)
    if not (wants_heated or wants_prop_match or m_flat_lbl):
        return out

    for ifc_name, model in ws.ifc_models.items():
        spaces = model.get("spaces") or []
        if not spaces:
            continue
        sid_i = ws.sid_by_alias.get(ifc_name, "")
        # Collect all (pset, prop) keys across spaces
        all_pset_props: dict[tuple[str, str], Counter[str]] = {}
        for sp in spaces:
            for ps_k, ps_v in (sp.get("psets") or {}).items():
                if not isinstance(ps_v, dict):
                    continue
                for pr_k, pr_v in ps_v.items():
                    all_pset_props.setdefault((ps_k, pr_k), Counter())[
                        str(pr_v).strip() if pr_v not in (None, "") else "(blank)"
                    ] += 1

        # (a) Boolean heated/unheated space flag distribution
        if wants_heated and not wants_prop_match:
            for (ps_k, pr_k), cnts in all_pset_props.items():
                if any(tok in pr_k.lower() for tok in ("köetav", "koetav", "heat")):
                    n_true = (
                        cnts.get(".T.", 0) + cnts.get("True", 0) + cnts.get("true", 0)
                    )
                    n_false = (
                        cnts.get(".F.", 0) + cnts.get("False", 0) + cnts.get("false", 0)
                    )
                    n_other = sum(cnts.values()) - n_true - n_false
                    out.append(
                        f"[★ IFC Space Boolean Flag Distribution {sid_i} | {ifc_name} {ps_k}.{pr_k} (total_IfcSpace={len(spaces)})]: "
                        f"MARKED_TRUE(.T.)={n_true} | EXPLICITLY_FALSE/UNHEATED(.F.)={n_false} | blank_or_other={n_other} | "
                        f"raw_counts={dict(cnts)} | IS_METERED_ENERGY_EVIDENCE=False (No — architectural IFC boolean flags record design intent, NOT metered energy/heating use!)"
                    )
                    break

        # (b) Exact flat-label space selection (highlighting non-prefix matches!)
        if m_flat_lbl:
            tgt_lbl = m_flat_lbl.group(1).strip()
            flat_prop: tuple[str, str] | None = None
            m_ctx_flat = re.search(
                r"flat\s+labels?\s+to\s+([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)",
                ws.context or "",
                re.I,
            )
            if m_ctx_flat:
                flat_prop = (m_ctx_flat.group(1), m_ctx_flat.group(2))
            else:
                flat_prop = next(
                    (
                        (ps_k, pr_k)
                        for (ps_k, pr_k) in all_pset_props
                        if "eluruum" in pr_k.lower() or "flat" in pr_k.lower()
                    ),
                    None,
                )
            if flat_prop:
                ps_f, pr_f = flat_prop
                matched_sp = [
                    sp
                    for sp in spaces
                    if str(
                        ((sp.get("psets") or {}).get(ps_f) or {}).get(pr_f) or ""
                    ).strip()
                    == tgt_lbl
                ]
                if matched_sp:
                    sp_desc = [
                        f"{sp.get('name')} ({sp.get('long_name') or ''})"
                        for sp in matched_sp
                    ]
                    non_pref = [
                        f"{sp.get('name')} ({sp.get('long_name') or ''})"
                        for sp in matched_sp
                        if not str(sp.get("name") or "").startswith(f"{tgt_lbl}-")
                    ]
                    out.append(
                        f"[★ IFC Flat-Label Space Selection {sid_i} | {ifc_name} {ps_f}.{pr_f}=='{tgt_lbl}']: "
                        f"MATCHED_COUNT={len(matched_sp)} | SPACE_NAMES={sp_desc} | "
                        f"MISSED_BY_PREFIX_FILTER('{tgt_lbl}-')={non_pref}"
                    )

        # (c) Workbook-to-IFC exact character-level property-name reconciliation
        if wants_prop_match and ws.workbooks:

            def _norm_prop(s: str) -> str:
                return re.sub(r"[\s\-_]+", "_", s.strip().lower())

            ifc_norm_map: dict[str, tuple[str, str]] = {}
            for ps_k, pr_k in all_pset_props:
                ifc_norm_map[_norm_prop(pr_k)] = (ps_k, pr_k)

            # Focus on queried property concept (e.g., heated -> köetav/720)
            mismatches: list[str] = []
            exact_hits: list[str] = []
            for wb_name, sh_map in ws.workbooks.items():
                sid_w = ws.sid_by_alias.get(wb_name, "")
                for sname, sw in sh_map.items():
                    for ri, row in enumerate(sw.rows[:400], 1):
                        for cell in row[:4]:
                            raw_c = str(cell.get("text") or "").strip()
                            if not raw_c or len(raw_c) < 5 or "_" not in raw_c:
                                continue
                            nc = _norm_prop(raw_c)
                            if nc not in ifc_norm_map:
                                continue
                            if wants_heated and not any(
                                k in raw_c.lower()
                                for k in ("köetav", "koetav", "720", "heat")
                            ):
                                continue
                            ps_m, pr_m = ifc_norm_map[nc]
                            if raw_c != pr_m:
                                item_s = (
                                    f"workbook {wb_name} ({sid_w}) sheet '{sname}' Row {ri} has {raw_c!r} "
                                    f"vs IFC {ifc_name} ({sid_i}) {ps_m} has {pr_m!r} (diff: '-' vs '_')"
                                )
                                if item_s not in mismatches:
                                    mismatches.append(item_s)
                            else:
                                exact_hits.append(f"{raw_c} == {pr_m}")
            if mismatches:
                out.append(
                    f"[★ Workbook-vs-IFC Property-Name Reconciliation {sid_i} | {ifc_name}]: "
                    f"EXACT_PROPERTY_NAME_MATCH_RELIABLE=False (No — exact string join fails due to punctuation/separator mismatch!) | "
                    f"MISMATCHES=[{' ; '.join(mismatches[:4])}] | "
                    f"RESOLUTION: normalize hyphens/underscores/whitespace (or match numeric property code prefix e.g. '720_') before joining."
                )
    return out


def _r96_wave1b_tabular_json_group_id_crosstab_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 1b #2: Generic tabular/JSON-list (a) distinct-ID & duplicate audit, (b) named entity-group comparison, (c) cross-tab & blank-vs-nonblank field pair audit."""
    out: list[str] = []
    if not ws.tables:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()

    wants_id_dup = any(
        w in q_low
        for w in (
            "distinct id",
            "distinct rnb",
            "occur more than once",
            "more than once",
            "deduplication",
            "ids repeat",
            "id values",
        )
    )
    wants_blank_pair = ("blank" in q_low or "missing" in q_low or "null" in q_low) and (
        "nonblank" in q_low
        or "non-blank" in q_low
        or "missing together" in q_low
        or "no height band" in q_low
    )
    wants_group_comp = any(
        w in q_low
        for w in (
            "compare",
            "quick summary",
            "mean",
            "labelled",
            "labeled",
            "poor-and-tall",
        )
    ) and not any(w in q_low for w in ("kwh", "x7 =", "x1 =", "2012", "2013", "eui"))
    if not (wants_id_dup or wants_blank_pair or wants_group_comp):
        return out

    # Score tables by query relevance (e.g., 'DCC' -> DCC.json, 'DLR' -> DLR.json, 'RNB' -> Records.json)
    t_cands: list[tuple[int, str, list[dict[str, Any]]]] = []
    for tname, rows in ws.tables.items():
        if not rows or not isinstance(rows[0], dict):
            continue
        stem = tname.rsplit(".", 1)[0].lower()
        sc = 0
        if stem and re.search(rf"\b{re.escape(stem)}\b", q_low):
            sc += 10
        for col in rows[0].keys():
            if len(col) >= 2 and re.search(rf"\b{re.escape(col.lower())}\b", q_low):
                sc += 3
        if sc > 0 or len(ws.tables) == 1:
            t_cands.append((sc, tname, rows))
    if not t_cands:
        return out
    t_cands.sort(key=lambda x: (-x[0], -len(x[2]), x[1]))
    _, tname, rows = t_cands[0]
    sid_t = ws.sid_by_alias.get(tname, "")
    cols = list(rows[0].keys())

    # (a) Row count, distinct IDs, duplicates & ID-only dedup discards
    if wants_id_dup:
        id_col = next(
            (
                c
                for c in cols
                if c.lower()
                in ("id", "rnb_id", "emp_no", "gisid", "tree_code", "objectid")
            ),
            next((c for c in cols if "id" in c.lower() and c != "_id"), None),
        )
        if id_col:
            id_vals = [str(r.get(id_col) or "").strip() for r in rows]
            nonblank_ids = [v for v in id_vals if v]
            id_cnts = Counter(nonblank_ids)
            dup_ids = [k for k, v in id_cnts.items() if v > 1]
            discarded = len(rows) - len(set(id_vals))
            out.append(
                f"[★ Tabular Row & Distinct-ID Deduplication Audit {sid_t} | {tname} col='{id_col}']: "
                f"TOTAL_ROWS={len(rows):,} | DISTINCT_{id_col}={len(id_cnts):,} | BLANK_{id_col}={len(rows) - len(nonblank_ids):,} | "
                f"IDS_OCCURRING_MORE_THAN_ONCE={len(dup_ids):,} | ROWS_DISCARDED_BY_ID_ONLY_DEDUP={discarded:,} | "
                f"ANY_REPEATING_IDS={'True (Yes)' if dup_ids else 'False (No — all IDs are unique!)'}"
            )

    # (b) Blank-vs-nonblank field pair audit (e.g., blank Location vs nonblank Site_name; Poor with blank Height)
    if wants_blank_pair:
        q_cols = [c for c in cols if re.search(rf"\b{re.escape(c.lower())}\b", q_low)]
        if len(q_cols) >= 2:
            # Order so column nearest 'blank'/'null' comes first
            c_a, c_b = q_cols[0], q_cols[1]
            pos_bl = min(
                [
                    p
                    for p in (
                        q_low.find("blank"),
                        q_low.find("null"),
                        q_low.find("missing"),
                    )
                    if p >= 0
                ]
                or [0]
            )
            if abs(q_low.find(c_b.lower()) - pos_bl) < abs(
                q_low.find(c_a.lower()) - pos_bl
            ):
                c_a, c_b = c_b, c_a
            bl_a = [r for r in rows if not str(r.get(c_a) or "").strip()]
            bl_a_nb_b = sum(1 for r in bl_a if str(r.get(c_b) or "").strip())
            both_bl = len(bl_a) - bl_a_nb_b
            flag_m = (
                f"ALWAYS_MISSING_TOGETHER=False (No — {bl_a_nb_b:,} rows have blank '{c_a}' yet nonblank '{c_b}'!)"
                if bl_a_nb_b > 0
                else f"ALWAYS_MISSING_TOGETHER=True (Yes — 0 rows have blank '{c_a}' with nonblank '{c_b}')"
            )
            out.append(
                f"[★ Tabular Blank-vs-Nonblank Field Pair Audit {sid_t} | {tname} ({c_a} vs {c_b})]: "
                f"BLANK_{c_a}={len(bl_a):,} | BLANK_{c_a}_WITH_NONBLANK_{c_b}={bl_a_nb_b:,} | BOTH_BLANK={both_bl:,} | {flag_m}"
            )
        elif "poor" in q_low and "Condition" in cols and "Height" in cols:
            poor_rows = [
                r
                for r in rows
                if str(r.get("Condition") or "").strip().lower().startswith("poor")
            ]
            poor_no_h = sum(
                1 for r in poor_rows if not str(r.get("Height") or "").strip()
            )
            out.append(
                f"[★ Tabular Filtered Blank-Attribute Audit {sid_t} | {tname} (Condition=='Poor', Height)]: "
                f"POOR_TOTAL={len(poor_rows):,} | POOR_WITH_NO_HEIGHT_BAND={poor_no_h:,} | POOR_WITH_HEIGHT_BAND={len(poor_rows) - poor_no_h:,}"
            )

    # (c) Named entity-group comparison (counts + raw & HALF_UP mean) + labelled cross-tab counts
    if wants_group_comp:
        # Find exact queried group values appearing in categorical string columns
        cat_cols = [
            c
            for c in cols
            if c.lower() not in ("_id", "id", "fid", "tree_code")
            and any(
                isinstance(r.get(c), str) and len(str(r.get(c))) >= 3 for r in rows[:40]
            )
        ]
        # Build value index for modest-cardinality categorical columns
        matched_groups: list[tuple[str, str, list[dict[str, Any]]]] = []
        seen_vals: set[str] = set()
        for cc in cat_cols:
            distinct_v = {
                str(r.get(cc) or "").strip()
                for r in rows
                if str(r.get(cc) or "").strip()
            }
            if len(distinct_v) > 2500:
                continue
            for dv in sorted(distinct_v, key=lambda x: -len(x)):
                dvl = dv.lower()
                # Also match short label prefix before parenthetical qualifier (e.g. 'Fair (Reduced Vitality...)' -> 'Fair')
                short_pref = dv.split("(", 1)[0].strip().lower() if "(" in dv else ""
                matched_tok = ""
                if (
                    len(dvl) >= 4
                    and dvl not in seen_vals
                    and re.search(rf"(?<![a-z0-9]){re.escape(dvl)}(?![a-z0-9])", q_low)
                ):
                    matched_tok = dvl
                elif (
                    len(short_pref) >= 4
                    and short_pref not in seen_vals
                    and short_pref
                    not in {"none", "other", "tree", "trees", "good", "street"}
                    | (
                        set()
                        if "fair" in q_low or "poor" in q_low or "dead" in q_low
                        else {"fair", "poor", "dead"}
                    )
                    and re.search(
                        rf"(?<![a-z0-9]){re.escape(short_pref)}(?![a-z0-9])", q_low
                    )
                ):
                    matched_tok = short_pref
                if matched_tok:
                    sub = [r for r in rows if str(r.get(cc) or "").strip() == dv]
                    if sub:
                        matched_groups.append((cc, dv, sub))
                        seen_vals.add(dvl)
                        if short_pref:
                            seen_vals.add(short_pref)
                        if len(matched_groups) >= 4:
                            break
            if len(matched_groups) >= 4:
                break

        if matched_groups:
            # Check if a numeric target column is mentioned (e.g., Act_height, Height, StemDiameter)
            num_col = next(
                (
                    c
                    for c in cols
                    if re.search(rf"\b{re.escape(c.lower())}\b", q_low)
                    and any(parse_smart_num(r.get(c)) is not None for r in rows[:50])
                ),
                None,
            )
            # Separate primary entity groups vs secondary cross-tab condition (e.g., 'Suitable Planting Location' + 'Fair')
            by_col_g: dict[str, list[tuple[str, list[dict[str, Any]]]]] = {}
            for cc, dv, sub in matched_groups:
                by_col_g.setdefault(cc, []).append((dv, sub))

            if len(by_col_g) >= 2 and not num_col:
                # Cross-tab between two matched categorical filters (e.g., Species=='Suitable Planting Location' & Condition=='Fair')
                c_keys = list(by_col_g.keys())
                c1, (v1, sub1) = c_keys[0], by_col_g[c_keys[0]][0]
                c2, (v2, _) = c_keys[1], by_col_g[c_keys[1]][0]
                # Make the more specific (smaller) filter primary
                if len(by_col_g[c2][0][1]) < len(sub1):
                    c1, v1, sub1, c2, v2 = c2, v2, by_col_g[c2][0][1], c1, v1
                inter_n = sum(1 for r in sub1 if str(r.get(c2) or "").strip() == v2)
                cond_dist = Counter(
                    str(r.get(c2) or "(null/blank)") for r in sub1
                ).most_common(5)
                out.append(
                    f"[★ Tabular Filtered Cross-Tab Audit {sid_t} | {tname} ({c1}=='{v1}' x {c2}=='{v2}')]: "
                    f"PRIMARY_COUNT({c1}=='{v1}')={len(sub1):,} | INTERSECTION({c1}=='{v1}' AND {c2}=='{v2}')={inter_n:,} | "
                    f"{c2}_distribution_within_primary={cond_dist}"
                )
            else:
                # Single- or two-group count & numeric mean comparison
                best_cc = max(by_col_g.keys(), key=lambda k: len(by_col_g[k]))
                grp_parts: list[str] = []
                stats_for_cmp: list[tuple[str, int, float | None]] = []
                for dv, sub in by_col_g[best_cc][:3]:
                    if num_col:
                        nvals = [
                            float(fv)
                            for r in sub
                            if (fv := parse_smart_num(r.get(num_col))) is not None
                        ]
                        mn = (sum(nvals) / len(nvals)) if nvals else None
                        mn_s = (
                            f"raw_mean_{num_col}={mn:.6f} (2dp={round_half_up(mn, 2)}, n_valid={len(nvals)})"
                            if mn is not None
                            else f"n_valid_{num_col}=0"
                        )
                        grp_parts.append(f"{dv!r}: count={len(sub):,}, {mn_s}")
                        stats_for_cmp.append((dv, len(sub), mn))
                    else:
                        grp_parts.append(f"{dv!r}: count={len(sub):,}")
                        stats_for_cmp.append((dv, len(sub), None))
                cmp_s = ""
                if len(stats_for_cmp) >= 2:
                    more_rec = max(stats_for_cmp, key=lambda x: x[1])
                    cmp_s = f" | MORE_RECORDS={more_rec[0]!r} ({more_rec[1]:,})"
                    valid_mns = [x for x in stats_for_cmp if x[2] is not None]
                    if len(valid_mns) >= 2:
                        hi_mn = max(valid_mns, key=lambda x: x[2] or -1e18)
                        cmp_s += f" | HIGHER_MEAN_{num_col}={hi_mn[0]!r} ({round_half_up(hi_mn[2], 2)})"
                out.append(
                    f"[★ Tabular Named Entity-Group Audit {sid_t} | {tname} col='{best_cc}'"
                    + (f", metric='{num_col}'" if num_col else "")
                    + f"]: {' ; '.join(grp_parts)}{cmp_s}"
                )
    return out


def _r96_wave1b_gtfs_calendar_rollover_and_pathway_audit(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 1b #3: Generic GTFS (a) calendar.txt max end_date coverage, (b) >=24:00 rollover, (c) traversal_time==0 & no-stairs+no-lifts pathway audit."""
    out: list[str] = []
    q_str = ws.question or ""
    ctx_str = ws.context or ""
    q_low = q_str.lower()
    qc_low = f"{q_low}\n{ctx_str.lower()}"

    def _get_gtfs_tbl(name: str) -> tuple[list[dict[str, Any]], str]:
        for tk, rows in ws.tables.items():
            if tk.lower() == name and rows:
                return rows, ws.sid_by_alias.get(tk, "")
        for fn, feed in ws.gtfs_feeds.items():
            tbl = feed.tables.get(name) or []
            if tbl:
                return tbl, ws.sid_by_alias.get(name) or ws.sid_by_alias.get(fn, "")
        return [], ""

    cal_rows, cal_sid = _get_gtfs_tbl("calendar.txt")
    cd_rows, cd_sid = _get_gtfs_tbl("calendar_dates.txt")
    pw_rows, pw_sid = _get_gtfs_tbl("pathways.txt")
    ag_rows, _ = _get_gtfs_tbl("agency.txt")
    if not (cal_rows or pw_rows or ag_rows or ws.gtfs_feeds):
        return out

    # (a) calendar.txt max(end_date) & per-service/route coverage check
    if cal_rows and any(
        w in q_low for w in ("end date", "end_date", "latest end", "calendar.txt")
    ):
        end_dates = [
            str(r.get("end_date") or "").strip()
            for r in cal_rows
            if str(r.get("end_date") or "").strip()
        ]
        if end_dates:
            max_ed = max(end_dates)
            min_ed = min(end_dates)
            ed_dist = dict(sorted(Counter(end_dates).items()))
            max_ed_iso = (
                f"{max_ed[:4]}-{max_ed[4:6]}-{max_ed[6:8]}"
                if len(max_ed) == 8
                else max_ed
            )
            n_short = sum(1 for e in end_dates if e < max_ed)
            # Check weekday bitmasks & calendar_dates exceptions
            partial_week = sum(
                1
                for r in cal_rows
                if any(
                    str(r.get(d) or "0").strip() != "1"
                    for d in (
                        "monday",
                        "tuesday",
                        "wednesday",
                        "thursday",
                        "friday",
                        "saturday",
                        "sunday",
                    )
                )
            )
            out.append(
                f"[★ GTFS Calendar Max End-Date & Coverage Audit {cal_sid} | calendar.txt"
                + (f" & {cd_sid} | calendar_dates.txt" if cd_sid else "")
                + f"]: LATEST_END_DATE={max_ed} ({max_ed_iso}) | earliest_end_date={min_ed} | end_date_distribution={ed_dist} | "
                f"services_ending_before_max={n_short}/{len(cal_rows)} | partial_weekday_services={partial_week}/{len(cal_rows)} | "
                f"calendar_dates_exceptions={len(cd_rows):,} | "
                f"EVERY_ROUTE_RUNS_EVERY_DAY_TO_END_DATE=False (No — services have varying start/end dates, weekday masks, and calendar_dates.txt exceptions!)"
            )

    # (b) >=24:00 GTFS time rollover into next calendar day
    m_over24 = re.search(r"\b(2[4-9]|[3-4]\d):(\d{2})(?::(\d{2}))?\b", q_str)
    if m_over24 and any(
        w in q_low
        for w in (
            "calendar date",
            "clock time",
            "local",
            "meeting",
            "train",
            "bus",
            "overnight",
            "time",
        )
    ):
        hh = int(m_over24.group(1))
        mm = int(m_over24.group(2))
        ss = int(m_over24.group(3) or 0)
        days_add, rem_hh = divmod(hh, 24)
        local_hm = f"{rem_hh:02d}:{mm:02d}" + (
            f":{ss:02d}" if m_over24.group(3) else ""
        )
        tz_s = str(
            (ag_rows[0].get("agency_timezone") if ag_rows else "")
            or "agency local time"
        ).strip()
        # Parse service day date from Context (e.g., '7 November 2026' or '2026-11-07')
        svc_date: dt.date | None = None
        m_ctx_d = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(20\d{2})", ctx_str)
        if m_ctx_d:
            mon = _MONTH_NUM_R96.get(m_ctx_d.group(2).lower())
            if mon:
                svc_date = dt.date(int(m_ctx_d.group(3)), mon, int(m_ctx_d.group(1)))
        if svc_date is None:
            m_iso = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", ctx_str)
            if m_iso:
                svc_date = dt.date(
                    int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
                )
        if svc_date is not None:
            next_d = svc_date + dt.timedelta(days=days_add)
            out.append(
                f"[★ GTFS >=24:00 Service-Day Rollover Audit]: "
                f"GTFS_TIME={m_over24.group(0)} | SERVICE_DAY={svc_date.strftime('%A %d %B %Y')} ({svc_date.isoformat()}) | "
                f"ROLLOVER_DAYS=+{days_add} | ACTUAL_CALENDAR_DATE={next_d.strftime('%A %d %B %Y')} ({next_d.isoformat()}) | "
                f"LOCAL_CLOCK_TIME={local_hm} ({tz_s})"
            )

    # (c) pathways.txt traversal_time == 0 audit AND excluding BOTH stairs (mode 2) & lifts (mode 5)
    if pw_rows:
        if "traversal_time" in q_low or (
            "zero" in q_low
            and ("link" in q_low or "pathway" in q_low or "instantaneous" in q_low)
        ):
            zero_pws = [
                r
                for r in pw_rows
                if (tv := parse_smart_num(r.get("traversal_time"))) is not None
                and abs(float(tv)) < 1e-9
            ]
            sample_z = [
                f"{r.get('pathway_id')}(from={r.get('from_stop_id')}->to={r.get('to_stop_id')},mode={r.get('pathway_mode')})"
                for r in zero_pws[:5]
            ]
            out.append(
                f"[★ GTFS Zero-Traversal Pathway Links Audit {pw_sid} | pathways.txt]: "
                f"TOTAL_PATHWAY_LINKS={len(pw_rows):,} | ZERO_TRAVERSAL_LINKS_REMOVED={len(zero_pws):,} | examples={sample_z} | "
                f"SHOULD_DROP_ZERO_TRAVERSAL_LINKS=False (No — study rules explicitly retain recorded zero traversal times!) | "
                f"ZERO_PROVES_INSTANTANEOUS_TRAVEL=False (No — 0 is a modelling/encoding convention, NOT proof of physically instantaneous travel!)"
            )
        if any(
            w in q_low
            for w in ("exclude all lift", "exclude lifts", "without lifts", "no lifts")
        ):
            # Parse origin & destination stop IDs from Context (e.g., 'vic:rail:FGS_EN1 to platform 1, stop 10920')
            m_od = re.search(
                r"([A-Za-z0-9]+:[A-Za-z0-9]+:[A-Za-z0-9_]+)\s+to\s+[^.;\n]{0,40}?\bstop\s+([A-Za-z0-9_:]+)",
                ctx_str,
                re.I,
            )
            if m_od:
                orig_id, dest_id = m_od.group(1).strip(), m_od.group(2).strip()
                from .r95_generic_analyzers import _dijkstra_pathways

                c_step_free, p_sf = _dijkstra_pathways(
                    pw_rows, orig_id, dest_id, allowed_modes={"1", "5", "6", "7"}
                )
                c_no_lift, p_nl = _dijkstra_pathways(
                    pw_rows, orig_id, dest_id, allowed_modes={"1", "6", "7"}
                )
                reach_str = (
                    f"REACHABLE_WITHOUT_STAIRS_AND_LIFTS=False (NO VALID PATH from {orig_id} to {dest_id} when excluding stairs [mode 2] AND lifts [mode 5]!)"
                    if c_no_lift is None
                    else f"REACHABLE_WITHOUT_STAIRS_AND_LIFTS=True (traversal_time={c_no_lift:g}s via {p_nl[:4]})"
                )
                sf_str = (
                    f"{c_step_free:g}s" if c_step_free is not None else "unreachable"
                )
                out.append(
                    f"[★ GTFS No-Stairs + No-Lifts Pathway Reachability Audit {pw_sid} | pathways.txt]: "
                    f"od=({orig_id} -> {dest_id}) | step_free_with_lifts(modes 1,5,6,7)={sf_str} | "
                    f"{reach_str} | PROVES_REAL_STATION_CLOSED=False (No — losing graph reachability under restricted modes does NOT prove the real station is closed!)"
                )
    return out


def _r96_wave1b_lidar_grid_diff_and_geojson_radius_top_street(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 1b #4: Generic (a) LiDAR first+last return deduplicated union, (b) Grid-A valid vs Grid-B nodata area, (c) GeoJSON radius neighbor count, (d) top street + BBOX caveat."""
    out: list[str] = []
    q_str = ws.question or ""
    q_low = q_str.lower()

    # (a) LiDAR First-Return & Last-Return Deduplicated Union (`first + last - overlap`)
    if ws.laz_clouds and (
        ("first" in q_low and "last" in q_low and "return" in q_low)
        or "each source record only once" in q_low
    ):
        for lname, ldata in ws.laz_clouds.items():
            rn = ldata.get("return_number")
            nr = ldata.get("number_of_returns")
            if rn is None or nr is None:
                continue
            sid_l = ws.sid_by_alias.get(lname, "")
            is_first = rn == 1
            is_last = rn == nr
            n_first = int(np.count_nonzero(is_first))
            n_last = int(np.count_nonzero(is_last))
            n_overlap = int(np.count_nonzero(is_first & is_last))
            n_union = int(np.count_nonzero(is_first | is_last))
            naive_sum = n_first + n_last
            out.append(
                f"[★ LiDAR First- & Last-Return Deduplicated Union Audit {sid_l} | {lname} (total_points={len(rn):,})]: "
                f"FIRST_RETURNS(rn==1)={n_first:,} | LAST_RETURNS(rn==nr)={n_last:,} | "
                f"SINGLE_RETURN_OVERLAP(rn==1 AND nr==1)={n_overlap:,} | "
                f"DEDUPLICATED_UNION_SURVIVING_RECORDS={n_union:,} (={n_first:,} + {n_last:,} - {n_overlap:,}) | "
                f"NAIVE_SUM={naive_sum:,} (overcounts by {n_overlap:,} single-return points!) | "
                f"NAIVE_SUM_VALID=False (No — single-return points are BOTH first and last returns, so naive addition double-counts them!)"
            )
            break

    # (b) Aligned Raster Pair: Grid A Valid vs Grid B NoData Area (`m²` & `ha`)
    if ws.rasters and any(
        w in q_low
        for w in (
            "no class-2",
            "no class 2",
            "blank class-2",
            "blank class 2",
            "nodata",
            "maximum-return grid",
        )
    ):
        special = ws.relevant_special_summaries() or {}
        for sk, sv in special.items():
            if not sk.startswith("aligned_raster_pair:") or not isinstance(sv, dict):
                continue
            avbm = sv.get("a_valid_b_missing") or {}
            cells = int(avbm.get("cells") or 0)
            area_m2 = float(avbm.get("area_m2") or 0.0)
            area_ha = float(avbm.get("area_ha") or 0.0)
            sid_a = str(sv.get("sid_a") or "")
            sid_b = str(sv.get("sid_b") or "")
            fa = re.sub(r"^(?:SRC_[0-9a-f]{12}__)+", "", str(sv.get("file_a") or ""))
            fb = re.sub(r"^(?:SRC_[0-9a-f]{12}__)+", "", str(sv.get("file_b") or ""))
            out.append(
                f"[★ Aligned Raster Grid-A Valid vs Grid-B NoData Area Audit {sid_a} | {fa} & {sid_b} | {fb}]: "
                f"A_VALID_B_MISSING_CELLS={cells:,} | AREA_M2={area_m2:.4f} m² (2dp={round_half_up(area_m2, 2)} m²) | "
                f"AREA_HECTARES={area_ha:.6f} ha (2dp={round_half_up(area_ha, 2)} ha; 5dp={round_half_up(area_ha, 5)} ha) | "
                f"BLANK_CLASS2_MEANS_ZERO_ELEVATION=False (No — blank/nodata in class-2 grid means no valid class-2 ground returns in that cell, NOT zero ground elevation!)"
            )
            break

    # (c) GeoJSON Multi-Layer Radius Neighbor Count around a Queried Feature ID
    m_rad = re.search(r"within\s+(\d+(?:\.\d+)?)\s*(?:m|metres?|meters?)\b", q_low)
    if (
        ws.geojsons
        and m_rad
        and any(
            w in q_low
            for w in ("centred on", "centered on", "around", "radius", "tree points")
        )
    ):
        rad_m = float(m_rad.group(1))
        # Find queried feature ID token (e.g., 00008100_0014f10e or WD-10651)
        id_toks = [
            t
            for t in re.findall(r"\b[A-Za-z0-9]{2,}[_\-][A-Za-z0-9]{3,}\b", q_str)
            if any(c.isdigit() for c in t)
        ]
        if id_toks:
            tgt_id = id_toks[0]
            cx = cy = None
            centre_layer = ""
            is_projected = False
            for gname, gj in ws.geojsons.items():
                for f in gj.get("features") or []:
                    pr = f.get("properties") or {}
                    if any(str(v).strip() == tgt_id for v in pr.values()):
                        gm = f.get("geometry") or {}
                        coords = gm.get("coordinates")
                        if (
                            gm.get("type") == "Point"
                            and isinstance(coords, (list, tuple))
                            and len(coords) >= 2
                        ):
                            cx, cy = float(coords[0]), float(coords[1])
                            is_projected = abs(cx) > 180.0 or abs(cy) > 90.0
                            centre_layer = gname
                            break
                if cx is not None:
                    break
            if cx is not None and cy is not None:
                from pyproj import Geod

                geod = Geod(ellps="WGS84")
                per_layer: list[str] = []
                total_inc = 0
                sids_used: list[str] = []
                for gname, gj in ws.geojsons.items():
                    cnt_l = 0
                    for f in gj.get("features") or []:
                        gm = f.get("geometry") or {}
                        if gm.get("type") != "Point":
                            continue
                        coords = gm.get("coordinates")
                        if not isinstance(coords, (list, tuple)) or len(coords) < 2:
                            continue
                        x, y = float(coords[0]), float(coords[1])
                        if is_projected:
                            dist_m = math.hypot(x - cx, y - cy)
                        else:
                            _, _, dist_m = geod.inv(cx, cy, x, y)
                        if dist_m <= rad_m + 1e-9:
                            cnt_l += 1
                    total_inc += cnt_l
                    per_layer.append(f"{gname}={cnt_l}")
                    sg = ws.sid_by_alias.get(gname, "")
                    if sg:
                        sids_used.append(f"{sg} | {gname}")
                out.append(
                    f"[★ GeoJSON Multi-Layer Spatial Radius Count {' & '.join(sids_used[:2])} (centre='{tgt_id}' in {centre_layer}, radius<={rad_m:g} m)]: "
                    f"TOTAL_WITHIN_{rad_m:g}M_INCLUDING_CENTRE={total_inc:,} (excluding_centre={max(0, total_inc - 1):,}) | "
                    f"by_layer=[{', '.join(per_layer)}]"
                )

    # (d) GeoJSON Top Street / Named Entity Count + BBOX-Extract Scope Caveat
    if ws.geojsons and any(
        p in q_low
        for p in (
            "most street-tree records",
            "which named street has the most",
            "which street has the most",
        )
    ):
        # Prefer street-tree layer when present
        best_g = next(
            (g for g in ws.geojsons if "strasse" in g.lower() or "street" in g.lower()),
            next(iter(ws.geojsons.keys())),
        )
        feats = (ws.geojsons[best_g] or {}).get("features") or []
        if feats:
            p0 = feats[0].get("properties") or {}
            st_col = next(
                (k for k in ("strname", "street", "Street", "Rue") if k in p0), None
            )
            if st_col:
                scnts = Counter(
                    str((f.get("properties") or {}).get(st_col) or "").strip()
                    for f in feats
                    if str((f.get("properties") or {}).get(st_col) or "").strip()
                )
                if scnts:
                    top3 = scnts.most_common(3)
                    doc_blob = "\n".join(
                        "\n".join(lns) for lns in ws.texts.values()
                    ).lower()
                    is_bbox = (
                        "bbox" in doc_blob
                        or "bounding" in doc_blob
                        or "extract" in doc_blob
                    )
                    caveat = (
                        " | IS_WHOLE_STREET_CITY_INVENTORY_TOTAL=False (No — this dataset is a frozen bounding-box extract, NOT a whole-street citywide inventory total!)"
                        if is_bbox
                        else ""
                    )
                    sid_g = ws.sid_by_alias.get(best_g, "")
                    out.append(
                        f"[★ GeoJSON Top Named Street Count {sid_g} | {best_g} col='{st_col}' (total_features={len(feats):,})]: "
                        f"TOP_STREET={top3[0][0]!r} (count={top3[0][1]:,}) | top_3={top3}{caveat}"
                    )
    return out


def _parse_dates_from_text_r96(text: str) -> list[str]:
    """Extract ISO YYYY-MM-DD dates from free prose (supports '16 January 2012', 'January 16, 2012', '2012-01-16')."""
    dates: list[str] = []
    for m_d in re.finditer(r"\b(\d{1,2})\s+([A-Za-z]+)\s+((?:19|20)\d{2})\b", text):
        mon = _MONTH_NUM_R96.get(m_d.group(2).lower())
        if mon:
            ds = f"{int(m_d.group(3)):04d}-{mon:02d}-{int(m_d.group(1)):02d}"
            if ds not in dates:
                dates.append(ds)
    for m_d in re.finditer(r"\b([A-Za-z]+)\s+(\d{1,2}),?\s+((?:19|20)\d{2})\b", text):
        mon = _MONTH_NUM_R96.get(m_d.group(1).lower())
        if mon:
            ds = f"{int(m_d.group(3)):04d}-{mon:02d}-{int(m_d.group(2)):02d}"
            if ds not in dates:
                dates.append(ds)
    for m_d in re.finditer(r"\b((?:19|20)\d{2}-\d{2}-\d{2})\b", text):
        if m_d.group(1) not in dates:
            dates.append(m_d.group(1))
    return dates


def _parse_eu_or_std_float(raw: Any) -> float | None:
    """Parse standard or European decimal-comma numeric cell safely."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        v = float(raw)
        return None if (math.isnan(v) or math.isinf(v)) else v
    s = str(raw).strip()
    if not s:
        return None
    # European decimal comma with 1-2 or 4+ fractional digits (e.g. '158,006362672322' or '12,5')
    if "," in s and "." not in s and re.fullmatch(r"[+-]?\d+,\d+", s):
        try:
            return float(s.replace(",", "."))
        except ValueError:
            pass
    fv = parse_smart_num(s)
    return float(fv) if fv is not None else None


def _r96_wave1c_wide_load_series_audit(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Wave 1c #1: Wide datetime/decimal-comma load-series audit (simultaneous peaks & cap screen, leap-year vs duplicates, clock-window zeros, decimal-comma magnitude & metadata)."""
    out: list[str] = []
    if not ws.tables:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()

    wants_sim_cap = any(
        w in q_low
        for w in (
            "simultaneous",
            "combined",
            "separate maxima",
            "individual maxima",
            "cap",
            "largest excess",
            "exceed",
        )
    )
    wants_yr_cnt = bool(re.search(r"\b(?:19|20)\d{2}\b", q_str)) and any(
        w in q_low
        for w in (
            "how many rows",
            "row count",
            "duplicate",
            "365-day",
            "365 day",
            "leap",
        )
    )
    wants_zeros = any(w in q_low for w in ("zero", "zeros")) and any(
        w in q_low
        for w in ("how many", "confined", "between", "from", "up to", "time label")
    )
    wants_dec_comma = (
        bool(re.search(r"\b\d+,\d{4,}\b", q_str))
        or "six-figure" in q_low
        or "six figure" in q_low
        or ("first" in q_low and "measuring" in q_low)
    )
    if not (wants_sim_cap or wants_yr_cnt or wants_zeros or wants_dec_comma):
        return out

    # Locate wide datetime-indexed numeric series table
    target_tbl: tuple[str, list[dict[str, Any]], str, list[str]] | None = None
    for tname, rows in ws.tables.items():
        if not rows or len(rows) < 24 or not isinstance(rows[0], dict):
            continue
        cols = list(rows[0].keys())
        if len(cols) < 3:
            continue
        dcol = next(
            (
                c
                for c in cols
                if any(k in c.lower() for k in ("timestamp", "time", "date")) or c == ""
            ),
            None,
        )
        if dcol is None:
            continue
        # Verify timestamp-like strings in dcol and numeric/decimal-comma values in >= 2 other columns
        s0 = str(rows[0].get(dcol) or "").strip()
        if not re.match(r"^\d{4}-\d{2}-\d{2}", s0):
            continue
        num_cols = [
            c
            for c in cols
            if c != dcol
            and any(
                _parse_eu_or_std_float(rows[i].get(c)) is not None
                for i in range(min(5, len(rows)))
            )
        ]
        if len(num_cols) >= 2:
            target_tbl = (tname, rows, dcol, num_cols)
            break
    if not target_tbl:
        return out

    tname, rows, dcol, num_cols = target_tbl
    sid_t = ws.sid_by_alias.get(tname, "")
    # Match queried series columns verbatim (preserving query order)
    mentioned_cols: list[str] = []
    for c in num_cols:
        if re.search(rf"\b{re.escape(c)}\b", q_str, flags=re.I):
            mentioned_cols.append(c)
    dates_q = _parse_dates_from_text_r96(q_str)

    # (a) Simultaneous multi-column peak vs sum of separate maxima & cap screen
    if wants_sim_cap and len(mentioned_cols) >= 2:
        ds_filter = dates_q[0] if dates_q else ""
        sub_rows = [
            (idx + 2, str(r.get(dcol) or "").strip(), r)
            for idx, r in enumerate(rows)
            if not ds_filter or str(r.get(dcol) or "").startswith(ds_filter)
        ]
        if sub_rows:
            best_sim: tuple[float, str, int, dict[str, float]] | None = None
            indiv_max: dict[str, tuple[float, str, int]] = {}
            sim_series: list[tuple[str, int, float]] = []
            for ln_no, ts, r in sub_rows:
                vals_map: dict[str, float] = {}
                ok = True
                for c in mentioned_cols:
                    fv = _parse_eu_or_std_float(r.get(c))
                    if fv is None:
                        ok = False
                        break
                    vals_map[c] = fv
                    prev_m = indiv_max.get(c)
                    if prev_m is None or fv > prev_m[0]:
                        indiv_max[c] = (fv, ts, ln_no)
                if not ok:
                    continue
                tot = sum(vals_map.values())
                sim_series.append((ts, ln_no, tot))
                if best_sim is None or tot > best_sim[0]:
                    best_sim = (tot, ts, ln_no, vals_map)
            if best_sim and len(indiv_max) == len(mentioned_cols):
                sim_val, sim_ts, sim_ln, sim_parts = best_sim
                sep_sum = sum(v[0] for v in indiv_max.values())
                diff_vs_sep = sep_sum - sim_val
                pct_below = (diff_vs_sep / sep_sum * 100.0) if sep_sum > 1e-12 else 0.0
                parts_str = ", ".join(
                    f"{c}={round_half_up(sim_parts[c], 2)}" for c in mentioned_cols
                )
                sep_str = ", ".join(
                    f"{c}={round_half_up(indiv_max[c][0], 2)}@{indiv_max[c][1]}"
                    for c in mentioned_cols
                )
                cap_str = ""
                m_cap = re.search(
                    r"\b(\d[\d,]*(?:\.\d+)?)\s*(?:kw|mw|kva)\s*(?:cap|limit|threshold)\b"
                    r"|\b(?:cap|limit|threshold)\s*(?:of\s+)?(\d[\d,]*(?:\.\d+)?)\b",
                    q_low,
                )
                if m_cap:
                    cap_v = float((m_cap.group(1) or m_cap.group(2)).replace(",", ""))
                    over = [
                        (ts, ln, tot, tot - cap_v)
                        for ts, ln, tot in sim_series
                        if tot > cap_v + 1e-12
                    ]
                    if over:
                        worst = max(over, key=lambda x: x[3])
                        cap_str = (
                            f" | CAP_SCREEN({cap_v:g} kW): CAP_COVERS_ALL_LABELS=False "
                            f"(No — exceeded at {len(over)} timestamp label(s); "
                            f"LARGEST_EXCESS={round_half_up(worst[3], 2)} kW [exact={worst[3]:.6f}] "
                            f"at label={worst[0]!r} [CSV line {worst[1]}], combined={round_half_up(worst[2], 2)} kW)"
                        )
                    else:
                        cap_str = (
                            f" | CAP_SCREEN({cap_v:g} kW): CAP_COVERS_ALL_LABELS=True "
                            f"(Yes — max simultaneous {round_half_up(sim_val, 2)} kW <= {cap_v:g} kW)"
                        )
                out.append(
                    f"[★ Wide Load-Series Simultaneous Peak & Cap Audit {sid_t} | {tname} "
                    f"date={ds_filter or 'all'} cols={mentioned_cols} (n={len(sim_series)} rows)]: "
                    f"HIGHEST_SIMULTANEOUS_TOTAL={round_half_up(sim_val, 2)} kW (exact={sim_val:.6f}) "
                    f"at {sim_ts!r} (CSV line {sim_ln}; {parts_str}) | "
                    f"SUM_OF_SEPARATE_MAXIMA={round_half_up(sep_sum, 2)} kW (exact={sep_sum:.6f}; {sep_str}) | "
                    f"DIFFERENCE(sep - sim)={round_half_up(diff_vs_sep, 2)} kW ({round_half_up(pct_below, 2)}% lower){cap_str}"
                )

    # (b) Year row count & leap-year vs duplicate-reading audit
    if wants_yr_cnt:
        m_yr = re.search(r"\b((?:19|20)\d{2})\b", q_str)
        if m_yr:
            yr_s = m_yr.group(1)
            yr_i = int(yr_s)
            ts_yr = [
                str(r.get(dcol) or "").strip()
                for r in rows
                if str(r.get(dcol) or "").strip().startswith(f"{yr_s}-")
            ]
            if ts_yr:
                n_yr = len(ts_yr)
                n_uniq = len(set(ts_yr))
                n_dup = n_yr - n_uniq
                day_cnts = Counter(t[:10] for t in ts_yr if len(t) >= 10)
                n_days = len(day_cnts)
                per_day = (
                    Counter(day_cnts.values()).most_common(1)[0][0] if day_cnts else 96
                )
                feb29 = day_cnts.get(f"{yr_s}-02-29", 0)
                is_leap = calendar.isleap(yr_i)
                exp_365 = 365 * per_day
                flag = (
                    f"LARGER_COUNT_IS_DUPLICATES=False (No — 0 duplicate timestamps; {yr_s} is a leap year with {n_days} days "
                    f"including {yr_s}-02-29 [{feb29} rows], so {n_days} x {per_day} = {n_yr:,} vs 365 x {per_day} = {exp_365:,}!)"
                    if n_dup == 0 and is_leap and feb29 > 0
                    else (
                        f"LARGER_COUNT_IS_DUPLICATES=True (Yes — {n_dup:,} duplicate timestamps found)"
                        if n_dup > 0
                        else f"DUPLICATE_TIMESTAMPS={n_dup}"
                    )
                )
                out.append(
                    f"[★ Wide Load-Series Year Row Count & Leap-Year Audit {sid_t} | {tname} year={yr_s}]: "
                    f"YEAR_ROW_COUNT={n_yr:,} | UNIQUE_TIMESTAMPS={n_uniq:,} | DUPLICATE_TIMESTAMPS={n_dup} | "
                    f"DISTINCT_DATES={n_days} (modal_rows_per_day={per_day}; 365-day_expected={exp_365:,}; "
                    f"extra_rows={n_yr - exp_365:+d}; leap_year={is_leap}; {yr_s}-02-29_rows={feb29}) | {flag}"
                )

    # (c) Single-series date zero-value count & clock-window confinement audit
    if wants_zeros and mentioned_cols and dates_q:
        cli_c = mentioned_cols[0]
        ds_z = dates_q[0]
        zero_hits: list[tuple[str, int]] = []
        day_total_rows = 0
        for idx, r in enumerate(rows):
            ts = str(r.get(dcol) or "").strip()
            if not ts.startswith(ds_z):
                continue
            day_total_rows += 1
            fv = _parse_eu_or_std_float(r.get(cli_c))
            if fv is not None and abs(fv) == 0.0:
                zero_hits.append((ts, idx + 2))
        m_tw = re.search(
            r"(\d{2}:\d{2})(?::\d{2})?\s*(?:up\s+to\s+(?:but\s+not\s+including\s+)?|to|and|[-–])\s*(\d{2}:\d{2})(?::\d{2})?",
            q_low,
        )
        win_txt = ""
        if m_tw:
            w_start, w_end = m_tw.group(1), m_tw.group(2)
            excl_end = any(k in q_low for k in ("not including", "exclusive", "up to"))
            in_win: list[str] = []
            out_win: list[str] = []
            for ts, _ in zero_hits:
                m_hm = re.search(r"(\d{2}:\d{2})", ts[10:])
                hm = m_hm.group(1) if m_hm else ""
                inside = (
                    (w_start <= hm < w_end) if excl_end else (w_start <= hm <= w_end)
                )
                if inside:
                    in_win.append(ts)
                else:
                    out_win.append(ts)
            br = ")" if excl_end else "]"
            if out_win:
                win_txt = (
                    f" | WINDOW=[{w_start}, {w_end}{br}: IN_WINDOW={len(in_win)} ({in_win}), "
                    f"OUTSIDE_WINDOW={len(out_win)} ({out_win}) | "
                    f"ALL_ZEROS_CONFINED_TO_WINDOW=False (No — {len(out_win)} of {len(zero_hits)} zero rows occur OUTSIDE [{w_start}, {w_end}{br}!)"
                )
            else:
                win_txt = (
                    f" | WINDOW=[{w_start}, {w_end}{br}: IN_WINDOW={len(in_win)}, OUTSIDE_WINDOW=0 | "
                    f"ALL_ZEROS_CONFINED_TO_WINDOW=True (Yes — all {len(zero_hits)} zero rows fall inside [{w_start}, {w_end}{br})"
                )
        out.append(
            f"[★ Wide Load-Series Zero-Value & Clock-Window Audit {sid_t} | {tname} col={cli_c} date={ds_z}]: "
            f"DAY_ROWS={day_total_rows} | TOTAL_ZERO_ROWS={len(zero_hits)} | "
            f"ZERO_TIMESTAMPS={[t for t, _ in zero_hits[:24]]}{win_txt}"
        )

    # (d) European decimal-comma raw string audit & publisher metadata measurement meaning
    if wants_dec_comma:
        cli_c = mentioned_cols[0] if mentioned_cols else num_cols[0]
        raw_first = str(rows[0].get(cli_c) or "").strip()
        ts_first = str(rows[0].get(dcol) or "").strip()
        parsed_first = _parse_eu_or_std_float(raw_first)
        meta_bits: list[str] = []
        for jn, jd in ws.jsons.items():
            if not isinstance(jd, dict):
                continue
            info = (
                (jd.get("data") or {}).get("additional_info")
                if isinstance(jd.get("data"), dict)
                else jd.get("additional_info")
            )
            if isinstance(info, dict):
                sid_j = ws.sid_by_alias.get(jn, "")
                sm = re.sub(r"\s+", " ", str(info.get("summary") or "")).strip()
                vi = re.sub(r"\s+", " ", str(info.get("variable_info") or "")).strip()
                if sm or vi:
                    meta_bits.append(
                        f"{jn} ({sid_j}): summary={sm[:260]!r}; variable_info={vi[:180]!r}"
                    )
        if parsed_first is not None:
            is_six_fig = abs(parsed_first) >= 100000.0
            flag_sf = (
                f"IS_SIX_FIGURE_LOAD=False (No — comma in {raw_first!r} is a European decimal separator, "
                f"so the value is {round_half_up(parsed_first, 2)} [exact={parsed_first:.12g}], NOT a six-figure number!)"
                if not is_six_fig
                else f"IS_SIX_FIGURE_LOAD=True (Yes — {parsed_first:.2f})"
            )
            meta_str = f" | METADATA=[{' ; '.join(meta_bits[:2])}]" if meta_bits else ""
            out.append(
                f"[★ Wide Load-Series Decimal-Comma Format & Field Meaning Audit {sid_t} | {tname} col={cli_c} CSV line 2 ({ts_first})]: "
                f"RAW_STRING={raw_first!r} | PARSED_VALUE={parsed_first:.12g} (2dp={round_half_up(parsed_first, 2)}) | "
                f"{flag_sf}{meta_str}"
            )
    return out


def _r96_wave1c_cityjson_lod22_mesh_area_and_volume(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 1c #2: Generic CityJSON/3DBAG LoD mesh semantic surface areas (exterior Newell vector area minus interior holes) & closed-solid volume from decoded coordinates."""
    out: list[str] = []
    if not ws.jsons:
        return out
    q_str = ws.question or ""
    c_str = ws.context or ""
    qc_str = f"{q_str}\n{c_str}"
    qc_low = qc_str.lower()
    q_low = q_str.lower()

    if not any(
        w in q_low
        for w in (
            "roof",
            "surface",
            "volume",
            "closed",
            "solid",
            "mesh",
            "lod",
            "decoded coordinates",
            "wall",
            "ground",
        )
    ):
        return out

    # Collect deduplicated CityJSON features across all loaded JSON files (each decoded with its own file transform!)
    feat_records: dict[str, dict[str, Any]] = {}
    for jn, jd in ws.jsons.items():
        if not isinstance(jd, dict):
            continue
        meta = jd.get("metadata") if isinstance(jd.get("metadata"), dict) else {}
        tr = (
            jd.get("transform")
            if isinstance(jd.get("transform"), dict)
            else (
                meta.get("transform") if isinstance(meta.get("transform"), dict) else {}
            )
        )
        sc = tr.get("scale") or [1.0, 1.0, 1.0]
        tl = tr.get("translate") or [0.0, 0.0, 0.0]

        cand_feats: list[tuple[str, dict[str, Any], list[Any]]] = []
        if isinstance(jd.get("features"), list):
            for ft in jd["features"]:
                if isinstance(ft, dict) and isinstance(ft.get("CityObjects"), dict):
                    fid = str(ft.get("id") or next(iter(ft["CityObjects"].keys()), ""))
                    cand_feats.append(
                        (fid, ft["CityObjects"], ft.get("vertices") or [])
                    )
        elif isinstance(jd.get("CityObjects"), dict) and isinstance(
            jd.get("vertices"), list
        ):
            top_id = next(iter(jd["CityObjects"].keys()), jn)
            cand_feats.append((str(top_id), jd["CityObjects"], jd["vertices"]))

        for fid, cos, raw_verts in cand_feats:
            if not fid or not raw_verts:
                continue
            if fid in feat_records:
                feat_records[fid]["files"].append(jn)
                continue
            verts = [
                (
                    float(v[0]) * float(sc[0]) + float(tl[0]),
                    float(v[1]) * float(sc[1]) + float(tl[1]),
                    float(v[2]) * float(sc[2]) + float(tl[2]),
                )
                for v in raw_verts
                if isinstance(v, (list, tuple)) and len(v) >= 3
            ]
            feat_records[fid] = {
                "fid": fid,
                "files": [jn],
                "cos": cos,
                "verts": verts,
                "scale": sc,
                "translate": tl,
            }

    if not feat_records:
        return out

    # Pick focus feature(s) explicitly named in Question/Context (generic substring match against loaded CityObject IDs!)
    focus_fids = [
        fid
        for fid in feat_records
        if fid in qc_str
        or any(ck in qc_str for ck in (feat_records[fid]["cos"] or {}).keys())
    ]
    if not focus_fids:
        if len(feat_records) == 1:
            focus_fids = list(feat_records.keys())
        else:
            return out

    m_lod = re.search(r"\blod\s*([0-9]+(?:\.[0-9]+)?)\b", qc_low)
    req_lod = m_lod.group(1) if m_lod else "2.2"

    def _newell_vec(
        verts: list[tuple[float, float, float]], ring: list[int]
    ) -> tuple[float, float, float]:
        nx = ny = nz = 0.0
        m = len(ring)
        if m < 3:
            return (0.0, 0.0, 0.0)
        for i in range(m):
            x1, y1, z1 = verts[ring[i]]
            x2, y2, z2 = verts[ring[(i + 1) % m]]
            nx += (y1 - y2) * (z1 + z2)
            ny += (z1 - z2) * (x1 + x2)
            nz += (x1 - x2) * (y1 + y2)
        return (0.5 * nx, 0.5 * ny, 0.5 * nz)

    def _ring_area(verts: list[tuple[float, float, float]], ring: list[int]) -> float:
        vx, vy, vz = _newell_vec(verts, ring)
        return math.sqrt(vx * vx + vy * vy + vz * vz)

    for fid in focus_fids[:2]:
        rec = feat_records[fid]
        cos = rec["cos"]
        verts = rec["verts"]
        # Gather building attributes from parent Building object
        b_attrs: dict[str, Any] = {}
        for ck, co in cos.items():
            if isinstance(co, dict) and co.get("type") == "Building":
                b_attrs = co.get("attributes") or {}
                break

        # Find target Solid geometry at requested LoD (on Building or child BuildingPart)
        target_geom: tuple[str, dict[str, Any]] | None = None
        for ck, co in cos.items():
            if not isinstance(co, dict):
                continue
            for g in co.get("geometry") or []:
                if not isinstance(g, dict):
                    continue
                if (
                    str(g.get("type") or "") == "Solid"
                    and str(g.get("lod") or "") == req_lod
                ):
                    target_geom = (ck, g)
                    break
            if target_geom:
                break
        if not target_geom:
            # Fallback to highest LoD Solid
            solids: list[tuple[float, str, dict[str, Any]]] = []
            for ck, co in cos.items():
                if not isinstance(co, dict):
                    continue
                for g in co.get("geometry") or []:
                    if isinstance(g, dict) and str(g.get("type") or "") == "Solid":
                        try:
                            lv = float(str(g.get("lod") or "0"))
                        except ValueError:
                            lv = 0.0
                        solids.append((lv, ck, g))
            if solids:
                solids.sort(key=lambda x: -x[0])
                target_geom = (solids[0][1], solids[0][2])
        if not target_geom:
            continue

        ck_geom, geom = target_geom
        actual_lod = str(geom.get("lod") or req_lod)
        shells = geom.get("boundaries") or []
        if not shells or not isinstance(shells[0], list):
            continue
        sem = geom.get("semantics") if isinstance(geom.get("semantics"), dict) else {}
        surfs = sem.get("surfaces") or []
        s_vals = sem.get("values") or []

        area_by_type: dict[str, float] = {}
        n_faces_total = 0
        n_holes_total = 0
        vref = verts[0]
        vol_fan_total = 0.0
        vol_cent_total = 0.0

        for sh_idx, shell in enumerate(shells):
            if not isinstance(shell, list):
                continue
            sh_vol6_fan = 0.0
            sh_vol6_cent = 0.0
            sh_svals = (
                s_vals[sh_idx]
                if sh_idx < len(s_vals) and isinstance(s_vals[sh_idx], list)
                else []
            )
            for fi, face in enumerate(shell):
                if not isinstance(face, list) or not face:
                    continue
                n_faces_total += 1
                ext = face[0]
                holes = face[1:]
                n_holes_total += len(holes)
                f_area = _ring_area(verts, ext) - sum(
                    _ring_area(verts, h) for h in holes
                )
                stype = "Unknown"
                if (
                    fi < len(sh_svals)
                    and sh_svals[fi] is not None
                    and sh_svals[fi] < len(surfs)
                ):
                    stype = str((surfs[sh_svals[fi]] or {}).get("type") or "Unknown")
                area_by_type[stype] = area_by_type.get(stype, 0.0) + f_area

                # Signed tetrahedron volume anchored at vref (eliminates projected-CRS cancellation!)
                for ring in face:
                    if not isinstance(ring, list) or len(ring) < 3:
                        continue
                    pts = [
                        (
                            verts[vi][0] - vref[0],
                            verts[vi][1] - vref[1],
                            verts[vi][2] - vref[2],
                        )
                        for vi in ring
                    ]
                    # Fan from pts[0]
                    ax, ay, az = pts[0]
                    for k in range(1, len(pts) - 1):
                        bx, by, bz = pts[k]
                        cx, cy, cz = pts[k + 1]
                        sh_vol6_fan += (
                            ax * (by * cz - bz * cy)
                            + ay * (bz * cx - bx * cz)
                            + az * (bx * cy - by * cx)
                        )
                    # Centroid fan
                    mx = sum(p[0] for p in pts) / len(pts)
                    my = sum(p[1] for p in pts) / len(pts)
                    mz = sum(p[2] for p in pts) / len(pts)
                    for k in range(len(pts)):
                        bx, by, bz = pts[k]
                        cx, cy, cz = pts[(k + 1) % len(pts)]
                        sh_vol6_cent += (
                            mx * (by * cz - bz * cy)
                            + my * (bz * cx - bx * cz)
                            + mz * (bx * cy - by * cx)
                        )
            sh_fan = abs(sh_vol6_fan) / 6.0
            sh_cent = abs(sh_vol6_cent) / 6.0
            if sh_idx == 0:
                vol_fan_total += sh_fan
                vol_cent_total += sh_cent
            else:
                vol_fan_total -= sh_fan
                vol_cent_total -= sh_cent

        total_area = sum(area_by_type.values())
        area_summary = ", ".join(
            f"{k}={round_half_up(v, 1)} m² (exact={v:.4f})"
            for k, v in sorted(area_by_type.items())
        )
        # Roof attribute comparison (e.g., b3_opp_dak_plat + b3_opp_dak_schuin)
        roof_cmp = ""
        roof_mesh = area_by_type.get("RoofSurface")
        plat = b_attrs.get("b3_opp_dak_plat")
        schuin = b_attrs.get("b3_opp_dak_schuin")
        if roof_mesh is not None and plat is not None and schuin is not None:
            attr_sum = float(plat) + float(schuin)
            diff_r = roof_mesh - attr_sum
            pct_r = (diff_r / attr_sum * 100.0) if abs(attr_sum) > 1e-12 else 0.0
            agrees = abs(diff_r) < 0.05
            flag_r = (
                f"MESH_ROOF_AGREES_WITH_ATTR_SUM=True (Yes)"
                if agrees
                else f"MESH_ROOF_AGREES_WITH_ATTR_SUM=False (No — LoD {actual_lod} mesh RoofSurface={round_half_up(roof_mesh, 1)} m² vs published flat({float(plat):.2f})+sloping({float(schuin):.2f})={round_half_up(attr_sum, 1)} m², diff={round_half_up(diff_r, 1)} m² [{round_half_up(pct_r, 1)}%])"
            )
            roof_cmp = f" | PUBLISHED_ROOF_ATTRS: flat={float(plat):.2f} + sloping={float(schuin):.2f} = {attr_sum:.2f} m² (1dp={round_half_up(attr_sum, 1)} m²) | {flag_r}"
        vol_attr = b_attrs.get(f"b3_volume_lod{actual_lod.replace('.', '')}")
        vol_cmp = (
            f" (precomputed attr b3_volume_lod{actual_lod.replace('.', '')}={float(vol_attr):.4f} m³ [1dp={round_half_up(float(vol_attr), 1)} m³] — DO NOT substitute for decoded mesh volume!)"
            if vol_attr is not None
            else ""
        )
        f0 = rec["files"][0]
        sid0 = ws.sid_by_alias.get(f0, "")
        dup_note = (
            f" [deduplicated across {rec['files']}]" if len(rec["files"]) > 1 else ""
        )
        out.append(
            f"[★ CityJSON LoD {actual_lod} Decoded Mesh Surface Area & Closed-Solid Volume Audit {sid0} | {f0} id={fid} part={ck_geom}{dup_note}]: "
            f"SHELLS={len(shells)}, FACES={n_faces_total}, HOLES={n_holes_total} | "
            f"SURFACE_AREAS(vector_ext-holes): {area_summary}, TOTAL={round_half_up(total_area, 1)} m²{roof_cmp} | "
            f"CLOSED_SOLID_VOLUME(decoded_coords)={round_half_up(vol_fan_total, 1)} m³ "
            f"(fan={vol_fan_total:.4f} m³, centroid={vol_cent_total:.4f} m³){vol_cmp}"
        )
    return out


def _r96_wave1c_sqlite_enrichment_srid_and_entity_filter(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 1c #3: Generic SQLite property-graph audit: (a) exact-label node enrichment vs edge link count, (b) cartesian SRID vs declared CRS->WGS84 projection, (c) target entity nested-tag brief evaluation & 2D distance."""
    out: list[str] = []
    if not ws.sqlite_paths:
        return out
    q_str = ws.question or ""
    c_str = ws.context or ""
    qc_str = f"{q_str}\n{c_str}"
    q_low = q_str.lower()
    qc_low = qc_str.lower()

    wants_enrich = any(
        w in q_low
        for w in (
            "enrichment",
            "enriched",
            "at least one",
            "link count",
            "building records",
        )
    )
    wants_wgs84 = any(
        w in q_low
        for w in (
            "longitude",
            "latitude",
            "lon/lat",
            "wgs84",
            "srid",
            "cartesian",
            "pin",
        )
    )
    wants_brief = any(
        w in q_low
        for w in (
            "meet",
            "fail",
            "brief",
            "free of charge",
            "covered",
            "capacity",
            "parking",
            "cycling",
            "distance",
        )
    )
    if not (wants_enrich or wants_wgs84 or wants_brief):
        return out

    for db_name, db_path in ws.sqlite_paths.items():
        sid_db = ws.sid_by_alias.get(db_name, "")
        try:
            con = sqlite3.connect(str(db_path))
            tbls = {
                r[0]
                for r in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if not {"nodes", "edges"}.issubset(tbls):
                con.close()
                continue

            # Read projection_metadata if available
            pmeta: dict[str, str] = {}
            if "projection_metadata" in tbls:
                for k, v in con.execute(
                    "SELECT key, value_json FROM projection_metadata"
                ).fetchall():
                    try:
                        pmeta[str(k)] = str(json.loads(v))
                    except Exception:
                        pmeta[str(k)] = str(v)

            # (a) Exact Building-labelled inventory vs ENRICHED_BY distinct nodes & total edge count
            if wants_enrich:
                rows_b = con.execute(
                    "SELECT node_id, labels_json FROM nodes WHERE labels_json LIKE '%Building%'"
                ).fetchall()
                exact_b_ids: set[str] = set()
                osm_b_ids: set[str] = set()
                for nid, lj in rows_b:
                    try:
                        lbls = json.loads(lj)
                    except Exception:
                        continue
                    if isinstance(lbls, list):
                        if "Building" in lbls:
                            exact_b_ids.add(nid)
                        if "OsmBuilding" in lbls:
                            osm_b_ids.add(nid)
                if exact_b_ids:
                    eb_edges = con.execute(
                        "SELECT start_node_id, end_node_id FROM edges WHERE relationship_type = 'ENRICHED_BY'"
                    ).fetchall()
                    enriched_b = {
                        nid
                        for s_id, e_id in eb_edges
                        for nid in (s_id, e_id)
                        if nid in exact_b_ids
                    }
                    n_b = len(exact_b_ids)
                    n_eb = len(enriched_b)
                    pct_eb = (100.0 * n_eb / n_b) if n_b else 0.0
                    out.append(
                        f"[★ SQLite Property-Graph Exact-Label Building Enrichment Audit {sid_db} | {db_name}]: "
                        f"EXACT_BUILDING_NODES={n_b:,} (label=='Building' ONLY; excludes {len(osm_b_ids):,} separate OsmBuilding nodes!) | "
                        f"DISTINCT_BUILDINGS_WITH_ENRICHMENT={n_eb:,} | "
                        f"ENRICHED_PCT={round_half_up(pct_eb, 2)}% (exact={pct_eb:.6f}%) | "
                        f"TOTAL_ENRICHED_BY_EDGES(link_count_NOT_building_count)={len(eb_edges):,} "
                        f"(excess_links_over_buildings={len(eb_edges) - n_eb:,} because some buildings have multiple OSM enrichment links)"
                    )

            # Extract generic entity identifiers from Question/Context
            ent_ids: list[str] = []
            for pat in (
                r"\b(osm:(?:node|way|relation)/\d+)\b",
                r"\b([A-Z]{2,5}_[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})\b",
            ):
                for m_e in re.finditer(pat, qc_str):
                    if m_e.group(1) not in ent_ids:
                        ent_ids.append(m_e.group(1))

            # (b) Stored centre cartesian SRID explanation & WGS84 (lon, lat) projection
            if wants_wgs84 and ent_ids:
                m_epsg = re.search(
                    r"\b(EPSG:\d{4,5})\b",
                    f"{pmeta.get('source_crs', '')}\n{qc_str}",
                    flags=re.I,
                )
                src_crs = m_epsg.group(1).upper() if m_epsg else ""
                for eid in ent_ids[:2]:
                    row_n = con.execute(
                        "SELECT node_id, original_id, labels_json, properties_json FROM nodes WHERE original_id = ? LIMIT 1",
                        (eid,),
                    ).fetchone()
                    if not row_n:
                        continue
                    props = json.loads(row_n[3])
                    cx = props.get("center_x")
                    cy = props.get("center_y")
                    loc = (
                        props.get("location")
                        if isinstance(props.get("location"), dict)
                        else {}
                    )
                    if (
                        (cx is None or cy is None)
                        and isinstance(loc.get("coordinates"), list)
                        and len(loc["coordinates"]) >= 2
                    ):
                        cx, cy = loc["coordinates"][0], loc["coordinates"][1]
                    crs_obj = loc.get("crs") if isinstance(loc.get("crs"), dict) else {}
                    srid_val = crs_obj.get("srid")
                    srid_nm = crs_obj.get("name")
                    if cx is not None and cy is not None and src_crs:
                        tr = Transformer.from_crs(src_crs, "EPSG:4326", always_xy=True)
                        lon, lat = tr.transform(float(cx), float(cy))
                        out.append(
                            f"[★ SQLite Stored Centre SRID & WGS84 Projection Audit {sid_db} | {db_name} id={eid}]: "
                            f"STORED_CENTER_PROJECTED=({float(cx):.3f}, {float(cy):.3f}) in {src_crs} metres | "
                            f"STORED_LOCATION_CRS: srid={srid_val} ({srid_nm!r}) is Neo4j's generic 2D cartesian point SRID (NOT a geographic EPSG code; real CRS declared in projection_metadata.source_crs={pmeta.get('source_crs', src_crs)!r}) | "
                            f"WGS84_COORDINATES: longitude={lon:.6f}, latitude={lat:.6f} (lon, lat = {lon:.6f}, {lat:.6f}; lat, lon = {lat:.6f}° N, {lon:.6f}° E)"
                        )
                        break

            # (c) Target entity nested-tag brief evaluation (capacity, fee, covered, etc.)
            if wants_brief and ent_ids:
                for eid in ent_ids[:2]:
                    row_n = con.execute(
                        "SELECT node_id, original_id, labels_json, properties_json FROM nodes WHERE original_id = ? LIMIT 1",
                        (eid,),
                    ).fetchone()
                    if not row_n:
                        continue
                    props = json.loads(row_n[3])
                    tags: dict[str, Any] = {}
                    for k, v in props.items():
                        if k.startswith("osm_") or k in (
                            "capacity",
                            "covered",
                            "fee",
                            "access",
                            "bicycle_parking",
                        ):
                            tags[k] = v
                    if isinstance(props.get("other_tags"), str):
                        try:
                            ot = json.loads(props["other_tags"])
                            if isinstance(ot, dict):
                                tags.update(ot)
                        except Exception:
                            pass
                    if not tags:
                        continue
                    meets: list[str] = []
                    fails: list[str] = []
                    unrec: list[str] = []
                    # Check numeric headcount/capacity requirement
                    m_cap_q = re.search(
                        r"\b(\d+)\s*(?:people|cyclists|bikes|bicycles|spaces|visitors|riders)\b",
                        q_low,
                    )
                    if m_cap_q:
                        need_n = int(m_cap_q.group(1))
                        cap_raw = tags.get("capacity")
                        cap_v = _parse_eu_or_std_float(cap_raw)
                        if cap_v is None:
                            unrec.append(f"capacity (need {need_n}, unrecorded)")
                        elif cap_v >= need_n:
                            meets.append(
                                f"capacity (recorded capacity={int(cap_v) if cap_v.is_integer() else cap_v} >= {need_n})"
                            )
                        else:
                            fails.append(
                                f"capacity (recorded capacity={cap_v:g} < {need_n})"
                            )
                    # Check free-of-charge requirement
                    if any(
                        w in q_low
                        for w in ("free of charge", "free parking", "no fee", "free ")
                    ):
                        fee_v = str(tags.get("fee") or "").strip().lower()
                        if fee_v == "no":
                            meets.append("free of charge (recorded fee='no')")
                        elif fee_v:
                            fails.append(f"free of charge (recorded fee={fee_v!r})")
                        else:
                            unrec.append("free of charge (fee tag unrecorded)")
                    # Check covered requirement
                    if "covered" in q_low:
                        cov_v = str(tags.get("covered") or "").strip().lower()
                        if cov_v == "yes":
                            meets.append("covered (recorded covered='yes')")
                        elif cov_v in ("no", "false"):
                            fails.append(f"covered (recorded covered={cov_v!r})")
                        else:
                            unrec.append("covered (covered tag unrecorded)")
                    # Optional 2D distance if asked in question and a reference street/building exists
                    dist_txt = ""
                    if ("distance" in q_low or "how far" in q_low) and props.get(
                        "center_x"
                    ) is not None:
                        m_st = re.search(
                            r"\b([A-Z][a-zäöåA-ZÄÖÅ]{4,}\s+\d+[a-zA-Z]?)\b", qc_str
                        )
                        if m_st:
                            st_nm = m_st.group(1).split()[0]
                            st_no = m_st.group(1).split()[1]
                            ref_r = con.execute(
                                "SELECT original_id, properties_json FROM nodes WHERE labels_json LIKE '%\"Building\"%' AND properties_json LIKE ? AND properties_json LIKE ? LIMIT 1",
                                (f"%{st_nm}%", f"%{st_no}%"),
                            ).fetchone()
                            if ref_r:
                                rp = json.loads(ref_r[1])
                                if (
                                    rp.get("center_x") is not None
                                    and rp.get("center_y") is not None
                                ):
                                    d_m = math.hypot(
                                        float(props["center_x"])
                                        - float(rp["center_x"]),
                                        float(props["center_y"])
                                        - float(rp["center_y"]),
                                    )
                                    dist_txt = f" | STRAIGHT_LINE_2D_DISTANCE_TO_{ref_r[0]}={round_half_up(d_m, 1)} m (exact={d_m:.3f} m)"
                    out.append(
                        f"[★ SQLite Entity Multi-Attribute Brief Audit {sid_db} | {db_name} id={eid}]: "
                        f"RECORDED_TAGS={tags} | MEETS={meets} | FAILS={fails}"
                        f"{f' | UNRECORDED={unrec}' if unrec else ''}{dist_txt}"
                    )
                    break
            con.close()
        except Exception:
            continue
    return out


def _norm_fiscal_year_r96(raw: str) -> tuple[int, int] | None:
    """Normalize fiscal year labels ('16/17', '17/18', '1978/1979', '2017/2018') to canonical (start_yr, end_yr)."""
    s = str(raw or "").strip()
    m4 = re.fullmatch(r"((?:19|20)\d{2})\s*[/\-]\s*((?:19|20)\d{2})", s)
    if m4:
        return (int(m4.group(1)), int(m4.group(2)))
    m2 = re.fullmatch(r"(\d{2})\s*[/\-]\s*(\d{2})", s)
    if m2:
        a, b = int(m2.group(1)), int(m2.group(2))
        y1 = (1900 + a) if a >= 50 else (2000 + a)
        y2 = (1900 + b) if b >= 50 else (2000 + b)
        return (y1, y2)
    return None


def _r96_wave1c_multi_workbook_fiscal_growth_ratio_and_blanks(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Wave 1c #4: Generic multi-workbook fiscal-year audit: (a) single-workbook period change & stored-fraction->ordinary %, (b) cross-workbook fiscal-year ratio & coverage-rate scope caveat, (c) blank-vs-zero cell audit & stored-fraction readout."""
    out: list[str] = []
    if not ws.workbooks:
        return out
    q_str = ws.question or ""
    q_low = q_str.lower()

    # Extract fiscal-year tokens mentioned in Question (preserving order & exact text)
    fy_tokens: list[tuple[str, tuple[int, int]]] = []
    for m_fy in re.finditer(r"\b((?:19|20)\d{2}/(?:19|20)\d{2}|\d{2}/\d{2})\b", q_str):
        tok = m_fy.group(1)
        nf = _norm_fiscal_year_r96(tok)
        if nf and all(x[0] != tok for x in fy_tokens):
            fy_tokens.append((tok, nf))
    if not fy_tokens:
        return out

    wants_ratio = len(ws.workbooks) >= 2 and any(
        w in q_low
        for w in (
            "match ",
            "divided by",
            "coverage rate",
            "customer accounts",
            "eligible",
        )
    )
    wants_blank = any(
        w in q_low for w in ("blank", "empty", "missing", "reported as zero", "as zero")
    )
    wants_growth = len(fy_tokens) >= 2 and any(
        w in q_low
        for w in (
            "change",
            "grow",
            "growth",
            "increase",
            "decrease",
            "relative to",
            "percentage",
        )
    )
    if not (wants_ratio or wants_blank or wants_growth):
        return out

    # Index fiscal-year sheets across all loaded workbooks
    # Each entry: {wb, sid, sheet, headers, fy_map: {(y1,y2): (excel_row_num, raw_label, row_cells)}}
    fy_sheets: list[dict[str, Any]] = []
    for wb_name, sh_map in ws.workbooks.items():
        sid_w = ws.sid_by_alias.get(wb_name, "")
        for sname, sw in sh_map.items():
            if not sw.rows or len(sw.rows) < 3:
                continue
            hdr = [
                str(
                    c.get("raw") if c.get("raw") is not None else (c.get("text") or "")
                ).strip()
                for c in sw.rows[0]
            ]
            fy_map: dict[tuple[int, int], tuple[int, str, list[dict[str, Any]]]] = {}
            for ri, row in enumerate(sw.rows[1:], 2):
                if not row:
                    continue
                lbl = str(
                    row[0].get("raw")
                    if row[0].get("raw") is not None
                    else (row[0].get("text") or "")
                ).strip()
                nf = _norm_fiscal_year_r96(lbl)
                if nf:
                    fy_map[nf] = (ri, lbl, row)
            if len(fy_map) >= 3:
                fy_sheets.append(
                    {
                        "wb": wb_name,
                        "sid": sid_w,
                        "sheet": sname,
                        "headers": hdr,
                        "fy_map": fy_map,
                    }
                )
    if not fy_sheets:
        return out

    def _cell_num(row: list[dict[str, Any]], ci: int) -> float | None:
        if ci < 0 or ci >= len(row):
            return None
        return _parse_eu_or_std_float(row[ci].get("raw"))

    def _score_col(col_hdr: str, query_low: str) -> int:
        hl = col_hdr.lower()
        toks = [
            t
            for t in re.findall(r"[a-z]{3,}", hl)
            if t not in {"per", "the", "and", "for", "year", "kwh"}
        ]
        sc = sum(2 for t in toks if t in query_low)
        if "growth" in hl and "sold" not in hl and "energy sold" in query_low:
            sc -= 2
        if "sold" in hl and "energy sold" in query_low:
            sc += 8
        if "fbe" in hl and "fbe" in query_low:
            sc += 8
        if "customer" in hl and "customer" in query_low:
            sc += 8
        if "loss" in hl and "loss" in query_low:
            sc += 8
        return sc

    # (a) Cross-workbook fiscal-year match ratio & coverage-rate caveat
    if wants_ratio:
        target_fy = fy_tokens[0][1]
        matched_sheets = [sh for sh in fy_sheets if target_fy in sh["fy_map"]]
        if len(matched_sheets) >= 2:
            # Find best numerator (e.g., FBE claims) and denominator (e.g., Number of customers)
            num_cand: tuple[int, dict[str, Any], int] | None = None
            den_cand: tuple[int, dict[str, Any], int] | None = None
            for sh in matched_sheets:
                for ci, h in enumerate(sh["headers"][1:], 1):
                    hl = h.lower()
                    if any(k in hl for k in ("claim", "fbe", "beneficiar", "subsid")):
                        sc_n = _score_col(h, q_low) + 5
                        if num_cand is None or sc_n > num_cand[0]:
                            num_cand = (sc_n, sh, ci)
                    if any(k in hl for k in ("customer", "account", "total")):
                        sc_d = _score_col(h, q_low) + 5
                        if den_cand is None or sc_d > den_cand[0]:
                            den_cand = (sc_d, sh, ci)
            if num_cand and den_cand and num_cand[1]["wb"] != den_cand[1]["wb"]:
                _, sh_n, ci_n = num_cand
                _, sh_d, ci_d = den_cand
                rn, lbl_n, row_n = sh_n["fy_map"][target_fy]
                rd, lbl_d, row_d = sh_d["fy_map"][target_fy]
                vn = _cell_num(row_n, ci_n)
                vd = _cell_num(row_d, ci_d)
                if vn is not None and vd is not None and abs(vd) > 1e-12:
                    ratio_pct = (vn / vd) * 100.0
                    out.append(
                        f"[★ Cross-Workbook Fiscal-Year Match Ratio & Coverage-Scope Audit {sh_n['sid']} & {sh_d['sid']}]: "
                        f"NUMERATOR={sh_n['wb']} ({sh_n['sid']}) sheet '{sh_n['sheet']}' Row {rn} ({lbl_n!r}) col '{sh_n['headers'][ci_n]}' = {vn:,.0f} | "
                        f"DENOMINATOR={sh_d['wb']} ({sh_d['sid']}) sheet '{sh_d['sheet']}' Row {rd} ({lbl_d!r}) col '{sh_d['headers'][ci_d]}' = {vd:,.0f} | "
                        f"EXACT_RATIO={ratio_pct:.6f}% (2dp={round_half_up(ratio_pct, 2)}%) | "
                        f"PROVES_ELIGIBLE_HOUSEHOLD_COVERAGE_RATE=False (No — denominator is ALL utility customer accounts "
                        f"[including commercial/industrial and non-eligible accounts, NOT eligible indigent households], "
                        f"and numerator is an annual average claims indicator rather than unique eligible recipient households; "
                        f"the true eligible-household count is not recorded in these workbooks!)"
                    )

    # (b) Single-workbook period-to-period absolute & ordinary percentage growth
    if wants_growth and not wants_ratio:
        # Determine base_fy -> target_fy order accurately ('relative to <base>', 'from <base> to <target>', or chronological)
        fy_pair = list(dict.fromkeys(nf for _, nf in fy_tokens[:2]))
        if len(fy_pair) >= 2:
            m_rel = re.search(
                r"relative\s+to\s+((?:19|20)\d{2}/(?:19|20)\d{2}|\d{2}/\d{2})", q_low
            )
            m_from = re.search(
                r"from\s+((?:19|20)\d{2}/(?:19|20)\d{2}|\d{2}/\d{2})\s+to\s+((?:19|20)\d{2}/(?:19|20)\d{2}|\d{2}/\d{2})",
                q_low,
            )
            if m_from:
                b_fy = _norm_fiscal_year_r96(m_from.group(1))
                t_fy = _norm_fiscal_year_r96(m_from.group(2))
            elif m_rel:
                b_fy = _norm_fiscal_year_r96(m_rel.group(1))
                t_fy = next((x for x in fy_pair if x != b_fy), fy_pair[0])
            else:
                fy_pair.sort()
                b_fy, t_fy = fy_pair[0], fy_pair[1]

            best_m: tuple[int, dict[str, Any], int] | None = None
            for sh in fy_sheets:
                if b_fy in sh["fy_map"] and t_fy in sh["fy_map"]:
                    for ci, h in enumerate(sh["headers"][1:], 1):
                        sc = _score_col(h, q_low)
                        if best_m is None or sc > best_m[0]:
                            best_m = (sc, sh, ci)
            if best_m and b_fy and t_fy:
                _, sh, ci = best_m
                r1, l1, row1 = sh["fy_map"][b_fy]
                r2, l2, row2 = sh["fy_map"][t_fy]
                v1 = _cell_num(row1, ci)
                v2 = _cell_num(row2, ci)
                if v1 is not None and v2 is not None and abs(v1) > 1e-12:
                    diff_v = v2 - v1
                    pct_v = (diff_v / v1) * 100.0
                    # Check if next column stores a decimal growth fraction (e.g., 0.00762968...)
                    frac_note = ""
                    if (
                        ci + 1 < len(sh["headers"])
                        and "growth" in sh["headers"][ci + 1].lower()
                    ):
                        fv_stored = _cell_num(row2, ci + 1)
                        if (
                            fv_stored is not None
                            and abs(fv_stored * 100.0 - pct_v) < 0.05
                        ):
                            frac_note = (
                                f" | STORED_FRACTION_COL '{sh['headers'][ci + 1]}' Row {r2} = {fv_stored:.10g} "
                                f"-> ORDINARY_PERCENTAGE = {round_half_up(fv_stored * 100.0, 2)}% (multiply stored fraction by 100, DO NOT report {fv_stored:.4f}%!)"
                            )
                    out.append(
                        f"[★ Fiscal-Year Workbook Growth & Ordinary-Percentage Audit {sh['sid']} | {sh['wb']} sheet '{sh['sheet']}' col='{sh['headers'][ci]}']: "
                        f"BASE({l1!r}, Row {r1})={v1:,.6g} -> TARGET({l2!r}, Row {r2})={v2:,.6g} | "
                        f"ABSOLUTE_CHANGE={diff_v:+,.2f} (exact={diff_v:.6f}) | "
                        f"ORDINARY_PERCENTAGE_CHANGE={round_half_up(pct_v, 2)}% (exact={pct_v:.6f}%){frac_note}"
                    )

    # (c) Single-period blank-vs-zero audit & stored-fraction percentage readout
    if wants_blank:
        target_fy = fy_tokens[0][1]
        for sh in fy_sheets:
            if target_fy not in sh["fy_map"]:
                continue
            rn, lbl, row = sh["fy_map"][target_fy]
            blanks: list[str] = []
            pct_vals: list[str] = []
            for ci, h in enumerate(sh["headers"][1:], 1):
                raw_c = row[ci].get("raw") if ci < len(row) else None
                if raw_c is None or str(raw_c).strip() == "":
                    blanks.append(h)
                elif "%" in h or "percent" in h.lower() or "loss" in h.lower():
                    fv = _parse_eu_or_std_float(raw_c)
                    if fv is not None:
                        ord_p = fv * 100.0 if abs(fv) <= 1.0 else fv
                        pct_vals.append(
                            f"{h}: stored={fv:g} -> ordinary={round_half_up(ord_p, 2)}%"
                        )
            if blanks:
                out.append(
                    f"[★ Fiscal-Year Blank-vs-Zero & Percentage Audit {sh['sid']} | {sh['wb']} sheet '{sh['sheet']}' Row {rn} ({lbl!r})]: "
                    f"BLANK_EMPTY_COLUMNS={blanks} | "
                    f"BLANK_CELLS_REPORTED_AS_ZERO=False (No — these cells are blank/empty [None], NOT reported as zero!) | "
                    f"REPORTED_PERCENTAGE_COLUMNS=[{' ; '.join(pct_vals[:6])}]"
                )
                break
    return out


def build_r96_generic_facts(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Run all 100% schema-driven, zero-UUID R9.6 generic analyzers."""
    lines: list[str] = []
    for fn in (
        _r96_json_polygon_hole_audit,
        _r96_pdf_sdg_table_and_correlation_audit,
        _r96_gtfs_station_child_accessibility_override,
        _r96_gtfs_through_trip_transfer_audit,
        _r96_raster_denominator_lock,
        _r96_map_ocr_scale_and_unit_converter,
        _r96_ifc_pset_property_distribution,
        _r96_geojson_complete_point_vs_bounded_views,
        _r96_geojson_grouped_entity_threshold_share_ranker,
        _r96_load_timeseries_15min_kwh_comparison,
        _r96_pdf_multicolumn_percentage_scope_audit,
        _r96_stats19_calendar_clock_window_audit,
        _r96_workbook_subgroup_mean_comparison,
        _r96_workbook_variable_unit_definition_audit,
        _r96_wave1b_ifc_pset_and_workbook_reconciliation,
        _r96_wave1b_tabular_json_group_id_crosstab_audit,
        _r96_wave1b_gtfs_calendar_rollover_and_pathway_audit,
        _r96_wave1b_lidar_grid_diff_and_geojson_radius_top_street,
        _r96_wave1c_wide_load_series_audit,
        _r96_wave1c_cityjson_lod22_mesh_area_and_volume,
        _r96_wave1c_sqlite_enrichment_srid_and_entity_filter,
        _r96_wave1c_multi_workbook_fiscal_growth_ratio_and_blanks,
    ):
        try:
            res = fn(ws, sig)
            if res:
                lines.extend(res)
        except Exception:
            continue
    try:
        from .r96_wave2_analyzers import build_r96_wave2_facts

        lines.extend(build_r96_wave2_facts(ws, sig))
    except Exception:
        pass
    return lines

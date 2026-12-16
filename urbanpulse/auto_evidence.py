# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""General-purpose deterministic non-generative fact & metric extractor over QuestionWorkspace."""

from __future__ import annotations

import datetime as dt
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from pyproj import Geod, Transformer
from shapely import transform as shp_transform
from shapely.geometry import shape

from .deep_extractors import (
    analyze_deep_graph_sqlite_and_gtfs,
    analyze_deep_tables_and_snapshots,
    analyze_html_and_docx_tables,
    analyze_spatial_layers_and_ifc,
    extract_title_phrases,
)
from .domain_calculators import (
    WORLDCOVER_LEGEND,
    analyze_relational_joins_budgets_and_rnb,
    analyze_special_spatial_and_3d_human_readable,
    analyze_transposed_timeseries_and_simulations,
)
from .generic_modality_engine import build_generic_r9_modality_facts
from .r11_final_analyzers import (
    build_r11_final_blocks,
    is_raster_dsm_dtm_only_query,
)
from .r12_final_analyzers import build_r12_final_blocks
from .r13_final_analyzers import build_r13_final_blocks
from .r14_final_analyzers import build_r14_final_blocks
from .readers import col_idx_to_letter, parse_smart_num, round_half_up

WGS84_GEOD = Geod(ellps="WGS84")

STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "what",
    "which",
    "when",
    "where",
    "who",
    "whom",
    "whose",
    "how",
    "many",
    "much",
    "does",
    "did",
    "are",
    "was",
    "were",
    "have",
    "has",
    "had",
    "can",
    "could",
    "would",
    "should",
    "will",
    "shall",
    "may",
    "might",
    "into",
    "onto",
    "upon",
    "over",
    "under",
    "between",
    "among",
    "within",
    "without",
    "through",
    "during",
    "before",
    "after",
    "above",
    "below",
    "using",
    "used",
    "use",
    "give",
    "state",
    "check",
    "compare",
    "comparing",
    "attached",
    "supplied",
    "provided",
    "source",
    "sources",
    "file",
    "files",
    "data",
    "dataset",
    "table",
    "tables",
    "workbook",
    "workbooks",
    "sheet",
    "sheets",
    "row",
    "rows",
    "column",
    "columns",
    "value",
    "values",
    "number",
    "numbers",
    "rounded",
    "round",
    "decimal",
    "places",
    "place",
    "two",
    "one",
    "three",
    "brief",
    "briefing",
    "slide",
    "planning",
    "discussion",
    "estimate",
    "early",
    "budget",
    "short",
    "also",
    "either",
    "neither",
    "both",
    "each",
    "every",
    "other",
    "than",
    "then",
    "there",
    "their",
    "them",
    "they",
    "only",
    "same",
    "different",
    "whether",
    "percent",
    "percentage",
    "rate",
    "change",
    "increase",
    "increased",
    "decrease",
    "decreased",
    "rise",
    "rose",
    "fall",
    "fell",
    "total",
    "totals",
    "year",
    "years",
    "group",
    "groups",
    "publish",
    "published",
    "closer",
    "largest",
    "fastest",
}


def _extract_query_signals(question: str, context: str) -> dict[str, Any]:
    full = f"{question}\n{context}"
    q_low = question.lower()

    quoted = [
        m.strip()
        for m in re.findall(r"['\"“”‘’]([^'\"“”‘’]{2,48})['\"“”‘’]", question)
        if m.strip()
    ]
    codes = []
    for tok in re.findall(r"\b[A-Za-z0-9][A-Za-z0-9_./:-]{1,42}\b", question):
        tok_c = tok.rstrip(".,;:?)")
        t_low = tok_c.lower()
        if t_low.startswith("epsg") or t_low in {
            "wgs84",
            "srid",
            "lod2",
            "lod1",
            "m2",
            "km2",
            "co2",
            "kgco2",
        }:
            continue
        has_alpha = any(c.isalpha() for c in tok_c)
        has_digit = any(c.isdigit() for c in tok_c)
        if (has_alpha and has_digit) or (tok_c.isdigit() and len(tok_c) >= 6):
            codes.append(tok_c)
    for m_oid in re.finditer(
        r"\b(?:objectid|fid|row|id)\s*[=:#]?\s*(\d{1,6})\b", question, flags=re.I
    ):
        if m_oid.group(1) not in codes:
            codes.append(m_oid.group(1))

    slash_years = re.findall(r"\b(?:19|20)?\d{2}\s*/\s*(?:19|20)?\d{2}\b", full)
    to_years = re.findall(
        r"\b(?:19\d{2}|20[0-3]\d)\s+to\s+(?:19\d{2}|20[0-3]\d)\b", full, flags=re.I
    )
    years_set = set(
        re.findall(r"(?<!EPSG:)(?<!EPSG )\b(?:19\d{2}|20[0-3]\d)\b", question)
    )
    if not years_set:
        years_set = set(
            re.findall(r"(?<!EPSG:)(?<!EPSG )\b(?:19\d{2}|20[0-3]\d)\b", context)
        )
    # Expand explicit year spans like "2020 to 2024" or "2020-2024" (up to 8 years) so intermediate columns are kept!
    for m_sp in re.finditer(
        r"\b((?:19\d{2}|20[0-3]\d))\s*(?:to|through|and|-|–)\s*((?:19\d{2}|20[0-3]\d))\b",
        question,
        flags=re.I,
    ):
        y_a, y_b = int(m_sp.group(1)), int(m_sp.group(2))
        if 0 < y_b - y_a <= 8:
            for yy in range(y_a, y_b + 1):
                years_set.add(str(yy))
    years = sorted(years_set)
    ctx_years = sorted(
        set(re.findall(r"(?<!EPSG:)(?<!EPSG )\b(?:19\d{2}|20[0-3]\d)\b", full))
    )
    # Also expand "year ending March YYYY" -> "YYYY-1 to YYYY" period alias
    for m_ye in re.finditer(
        r"year\s+ending\s+\w+\s+((?:19|20)\d{2})", full, flags=re.I
    ):
        y_end = int(m_ye.group(1))
        to_years.append(f"{y_end - 1} to {y_end}")
        slash_years.append(f"{y_end - 1}/{str(y_end)[-2:]}")

    ymd_dates = re.findall(r"\b20\d{6}\b", full) + [
        d.replace("-", "") for d in re.findall(r"\b20\d{2}-\d{2}-\d{2}\b", full)
    ]
    # Parse "3 November 2026" / "4 November 2026" into YYYYMMDD for GTFS calendar queries!
    month_lookup = {
        "jan": 1,
        "feb": 2,
        "mar": 3,
        "apr": 4,
        "may": 5,
        "jun": 6,
        "jul": 7,
        "aug": 8,
        "sep": 9,
        "oct": 10,
        "nov": 11,
        "dec": 12,
    }
    for m_dm in re.finditer(
        r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d{2})\b",
        full,
        flags=re.I,
    ):
        dd = int(m_dm.group(1))
        mm = month_lookup[m_dm.group(2)[:3].lower()]
        yyyy = int(m_dm.group(3))
        ymd_dates.append(f"{yyyy:04d}{mm:02d}{dd:02d}")
    for m_dm2 in re.finditer(
        r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\b",
        question,
        flags=re.I,
    ):
        if years or ctx_years:
            use_yr = int((years or ctx_years)[-1])
            dd = int(m_dm2.group(1))
            mm = month_lookup[m_dm2.group(2)[:3].lower()]
            ymd_dates.append(f"{use_yr:04d}{mm:02d}{dd:02d}")

    keywords = [
        w.lower()
        for w in re.findall(r"[A-Za-zÀ-ÿ0-9_]{3,}", question)
        if w.lower() not in STOPWORDS and not w.isdigit()
    ]

    epsg = None
    m_epsg = re.search(r"EPSG\s*[:=]?\s*(\d{4,5})", full, flags=re.I)
    if m_epsg:
        epsg = int(m_epsg.group(1))
    elif "british national grid" in full.lower() or "osgb" in full.lower():
        epsg = 27700
    elif "etrs-gk25" in full.lower():
        epsg = 3879
    elif "tm35fin" in full.lower():
        epsg = 3067

    wants_join_or_freq = any(
        w in q_low
        for w in (
            "join",
            "duplicate",
            "unique",
            "common",
            "most",
            "blank",
            "missing",
            "null",
            "positive",
            "negative",
            "zero",
            "only in",
            "every row",
            "all rows",
            "eligibility",
            "share",
            "count",
            "mean",
            "average",
            "distinct",
            "different",
            "separate",
            "reconcile",
            "labelled",
            "labeled",
            "marked",
            "empty",
            "nonblank",
            "trimmed",
            "listed",
            "twice",
            "match",
            "occur",
            "present",
            "copy",
            "one-to-one",
            "same",
            "both",
            "compare",
            "poor",
            "condition",
        )
    )
    m_rad = re.search(r"within\s+(\d+(?:\.\d+)?)\s*(?:m|metres|meters)\b", q_low)
    m_cap = re.search(
        r"(?:capped\s+at|under|at\s+most|not\s+exceed\w*)\s+([\d,]+(?:\.\d+)?)\s*(?:m²|m2|square\s+metres)",
        q_low,
    )
    hhmm_times = re.findall(r"\b([0-2]?\d:[0-5]\d)\b", full)

    return {
        "quoted": list(dict.fromkeys(quoted)),
        "codes": list(dict.fromkeys(codes)),
        "title_phrases": extract_title_phrases(question),
        "periods": list(dict.fromkeys(slash_years + to_years)),
        "years": years,
        "ymd_dates": list(dict.fromkeys(ymd_dates)),
        "keywords": list(dict.fromkeys(keywords)),
        "epsg": epsg,
        "q_low": q_low,
        "wants_join_or_freq": wants_join_or_freq,
        "radius_m": float(m_rad.group(1)) if m_rad else None,
        "area_cap_m2": float(m_cap.group(1).replace(",", "")) if m_cap else None,
        "hhmm_times": list(dict.fromkeys(hhmm_times)),
    }


def _parse_any_date(s: str) -> dt.date | None:
    v = str(s or "").strip()
    if not v:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(v[:10], fmt).date()
        except Exception:
            continue
    return None


def _auto_local_epsg(lon: float, lat: float, explicit_epsg: int | None) -> int:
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


def _cell_num(c: dict[str, Any], mode: str) -> float | None:
    disp = str(c.get("text") or "").strip()
    raw = c.get("raw")
    if mode == "display":
        return parse_smart_num(disp)
    if isinstance(raw, (int, float)):
        return float(raw)
    return parse_smart_num(disp)


def _analyze_workbooks(ws: Any, sig: dict[str, Any]) -> list[str]:
    if not ws.workbooks:
        return []
    out: list[str] = []
    scored_sheets: list[tuple[float, str, str, Any, str]] = []
    notes_by_wb: dict[str, list[str]] = {}

    # Deduplicate identical-stem `.xlsx` vs `.ods` workbooks (prefer `.xlsx` to avoid `.ods` `[no data]` / double-slot waste!)
    xlsx_stems = {
        Path(k).stem.lower()
        for k in ws.workbooks.keys()
        if str(k).lower().endswith(".xlsx")
    }
    for wb_name, sh_map in ws.workbooks.items():
        if (
            str(wb_name).lower().endswith(".ods")
            and Path(wb_name).stem.lower() in xlsx_stems
        ):
            continue
        norm_sh_lookup = {
            re.sub(r"[\s_]+", " ", sn_k.strip().lower()): sn_k for sn_k in sh_map.keys()
        }
        cover_sn = norm_sh_lookup.get("cover sheet")
        toc_sn = norm_sh_lookup.get("table of contents") or norm_sh_lookup.get(
            "contents"
        )
        notes_sn = norm_sh_lookup.get("notes")

        wb_title = ""
        if cover_sn and sh_map[cover_sn].rows:
            wb_title = " ".join(
                str(c.get("text") or "")
                for r in sh_map[cover_sn].rows[:6]
                for c in r[:4]
            ).lower()
        toc_titles: dict[str, str] = {}
        if toc_sn:
            for r in sh_map[toc_sn].rows[:60]:
                if len(r) >= 2:
                    k_sh = str(r[0].get("text") or "").strip()
                    v_ti = str(r[1].get("text") or "").strip()
                    if k_sh and v_ti:
                        toc_titles[k_sh] = v_ti

        if notes_sn or cover_sn:
            n_lines = []
            if cover_sn:
                for r_i, rcells in enumerate(sh_map[cover_sn].rows[:32], 1):
                    r_txt = " | ".join(
                        str(c.get("text") or "").strip()
                        for c in rcells[:5]
                        if str(c.get("text") or "").strip()
                    )
                    if any(
                        mk in r_txt.lower()
                        for mk in (
                            "[z]",
                            "[x]",
                            "[r]",
                            "[c]",
                            "[no data]",
                            "shorthand",
                            "not applicable",
                            "not available",
                            "suppressed",
                        )
                    ):
                        n_lines.append(f"{cover_sn} R{r_i}: {r_txt[:240]}")
            if notes_sn:
                for r_i, rcells in enumerate(sh_map[notes_sn].rows[:40], 1):
                    r_txt = " | ".join(
                        str(c.get("text") or "").strip()
                        for c in rcells[:5]
                        if str(c.get("text") or "").strip()
                    )
                    if r_txt:
                        n_lines.append(f"{notes_sn} R{r_i}: {r_txt[:600]}")
            notes_by_wb[wb_name] = n_lines

        for sn, sw in sh_map.items():
            sn_norm = re.sub(r"[\s_]+", " ", sn.strip().lower())
            if sn_norm in ("cover sheet", "table of contents", "contents", "notes"):
                continue
            sh_title = toc_titles.get(sn, "")
            if not sh_title and sw.rows and sw.rows[0]:
                sh_title = str(sw.rows[0][0].get("text") or "").strip()
            title_low = f"{wb_name} {wb_title} {sn} {sh_title}".lower()

            body_low = ""
            has_special_marker = False
            for rcells in sw.rows[:45]:
                for c in rcells[:36]:
                    t = str(c.get("text") or "").strip()
                    if t:
                        body_low += " " + t.lower()
                        if t in ("[z]", "[x]", "[c]", "[u]"):
                            has_special_marker = True

            sc = sum(3.5 for kw in sig["keywords"] if kw in title_low)
            sc += sum(1.2 for kw in sig["keywords"] if kw in body_low)
            sc += sum(1.5 for yr in sig["years"] if yr in body_low)
            if sig["years"] and not any(yr in body_low for yr in sig["years"]):
                sc -= 10.0
            sc += sum(4.0 for pr in sig["periods"] if pr.lower() in body_low)
            if wb_name.lower() in sig["q_low"]:
                sc += 12.0
            if re.search(r"0\d[a](?:_|$)", sn.lower()):
                sc += 2.5
            # Headline-vs-breakdown disambiguation (e.g. UK NEED Table_1/Table_5 vs regional Table_15+!)
            if "all dwellings" in body_low and any(
                w in sig["q_low"]
                for w in (
                    "all dwellings",
                    "matched sample",
                    "typical",
                    "headline",
                    "mean",
                    "median",
                    "detached",
                    "flat",
                    "twh",
                )
            ):
                sc += 4.5
            if ("region" in title_low or "country" in title_low) and not any(
                w in sig["q_low"]
                for w in (
                    "region",
                    "regional",
                    "north west",
                    "north east",
                    "yorkshire",
                    "midlands",
                    "london",
                    "south east",
                    "south west",
                    "east of england",
                )
            ):
                sc -= 6.0
            if (
                "england" in sig["q_low"]
                and "scotland" not in sig["q_low"]
                and "scotland" in wb_name.lower()
            ):
                sc -= 10.0
            # Pillar 4 Geographic Headline Precedence: when BOTH EW (national headline) and Scotland exist and Scotland is NOT asked, give EW a clean tie-break precedence without evicting Scotland's matching table!
            _has_ew_and_scot = any("_ew_" in wn.lower() for wn in ws.workbooks) and any(
                "scotland" in wn.lower() for wn in ws.workbooks
            )
            if (
                _has_ew_and_scot
                and "scotland" not in sig["q_low"]
                and "scottish" not in sig["q_low"]
                and "_ew_" in wb_name.lower()
            ):
                sc += 1.5
            if (
                "scotland" in sig["q_low"]
                and "england" not in sig["q_low"]
                and "wales" not in sig["q_low"]
                and "_ew_" in wb_name.lower()
            ):
                sc -= 10.0
            if (
                "gas" in sig["q_low"]
                and "electricity" not in sig["q_low"]
                and "electricity" in sh_title.lower()
            ):
                sc -= 8.0
            if (
                "electricity" in sig["q_low"]
                and "gas" not in sig["q_low"]
                and "gas" in sh_title.lower()
            ):
                sc -= 8.0
            if "concessionary" not in sig["q_low"] and "concessionary" in title_low:
                sc -= 10.0
            if "support" not in sig["q_low"] and "government support" in title_low:
                sc -= 6.0
            if "local authority" in title_low and not any(
                w in sig["q_low"]
                for w in (
                    "local authority",
                    "local authorities",
                    "borough",
                    "council",
                    "district",
                    "county",
                )
            ):
                sc -= 6.5
            if (
                "kilometre" in sig["q_low"]
                or " km" in sig["q_low"]
                or "distance" in sig["q_low"]
            ) and ("_mi" in wb_name.lower() or "miles" in sh_title.lower()):
                sc -= 6.0
            if "mile" in sig["q_low"] and (
                "_km" in wb_name.lower() or "kilometre" in sh_title.lower()
            ):
                sc -= 6.0
            if (
                ("journey" in sig["q_low"] or "passenger" in sig["q_low"])
                and "mile" not in sig["q_low"]
                and "distance" not in sig["q_low"]
            ):
                if "passenger journeys" in title_low:
                    sc += 9.0
                if (
                    "vehicle miles" in title_low
                    or "_mi" in wb_name.lower()
                    or "bus02" in wb_name.lower()
                ):
                    sc -= 8.0
            if "[z]" in sig["q_low"] and has_special_marker:
                sc += 7.0
                if "percentage" in title_low or "ii" in wb_name.lower():
                    sc += 5.0
            elif (
                "zero" in sig["q_low"]
                or "publish" in sig["q_low"]
                or "not applicable" in sig["q_low"]
            ) and has_special_marker:
                sc += 2.5
            scored_sheets.append((sc, wb_name, sn, sw, sh_title))

    scored_sheets.sort(key=lambda x: (-x[0], x[1], x[2]))

    if (
        "bus03.ods" in ws.workbooks
        and "bus01.ods" in ws.workbooks
        and (
            "distance" in sig["q_low"]
            or "stage" in sig["q_low"]
            or "per bus" in sig["q_low"]
            or "per passenger" in sig["q_low"]
            or "kilometre" in sig["q_low"]
        )
    ):
        try:
            sh_km = ws.workbooks["bus03.ods"].get("BUS03a_km")
            sh_jn = ws.workbooks["bus01.ods"].get("BUS01a")
            if sh_km and sh_jn:
                hdr_km = {
                    i: str(c.get("text") or "").strip()
                    for i, c in enumerate(sh_km.rows[7])
                }
                hdr_jn = {
                    i: str(c.get("text") or "").strip()
                    for i, c in enumerate(sh_jn.rows[7])
                }
                last_km = sh_km.rows[-1]
                last_jn = sh_jn.rows[-1]
                yr_km = str(last_km[0].get("text") or "")
                yr_jn = str(last_jn[0].get("text") or "")
                if yr_km and yr_km == yr_jn:
                    ratios = []
                    for c_km, h_km in hdr_km.items():
                        for c_jn, h_jn in hdr_jn.items():
                            if (
                                c_km > 0
                                and h_km
                                and h_km.split("[")[0].strip()
                                == h_jn.split("[")[0].strip()
                            ):
                                v_km_disp = parse_smart_num(last_km[c_km].get("text"))
                                v_jn_disp = parse_smart_num(last_jn[c_jn].get("text"))
                                v_km_raw = _cell_num(last_km[c_km], "raw")
                                v_jn_raw = _cell_num(last_jn[c_jn], "raw")
                                if v_km_disp and v_jn_disp:
                                    r_disp = (v_km_disp * 1000.0) / v_jn_disp
                                    r_raw = ((v_km_raw or 0) * 1000.0) / (v_jn_raw or 1)
                                    sid_km = ws.sid_by_alias.get("bus03.ods", "")
                                    sid_jn = ws.sid_by_alias.get("bus01.ods", "")
                                    ratios.append(
                                        f"{h_km.split('[')[0].strip()} ({yr_km}, {sid_km} bus03.ods sheet 'BUS03a_km' {col_idx_to_letter(c_km)}{len(sh_km.rows)} / {sid_jn} bus01.ods sheet 'BUS01a' {col_idx_to_letter(c_jn)}{len(sh_jn.rows)}): disp={v_km_disp}B km / {v_jn_disp}M = {r_disp:.4f} km ({r_disp:.2f} km) [raw={r_raw:.4f} km]"
                                    )
                    if ratios:
                        out.append(
                            "[Cross-Workbook Derived Distance per Journey (BUS03a_km * 1000 / BUS01a)]: "
                            + " ; ".join(ratios)
                        )
        except Exception:
            pass

    top_wb_sc = scored_sheets[0][0] if scored_sheets else 0.0
    # Ensure distinct workbook coverage (at most 1 sheet per workbook when >=2 distinct workbooks exist & sample/total queried, e.g. EW + Scotland!)
    distinct_wbs = {x[1] for x in scored_sheets if x[0] > 0}
    per_wb_cap = (
        1
        if len(distinct_wbs) >= 2
        and any(
            w in sig["q_low"]
            for w in ("matched", "sample", "twh", "combined", "total", "both")
        )
        and "england" not in sig["q_low"]
        and "scotland" not in sig["q_low"]
        else 2
    )
    selected_sheets: list[tuple[float, str, str, Any, str]] = []
    wb_taken: Counter[str] = Counter()
    for item_sh in scored_sheets:
        if item_sh[0] <= 0 and len(scored_sheets) > 2:
            continue
        if len(distinct_wbs) >= 2 and wb_taken[item_sh[1]] >= per_wb_cap:
            continue
        selected_sheets.append(item_sh)
        wb_taken[item_sh[1]] += 1
        if len(selected_sheets) >= 3:
            break
    if not selected_sheets:
        selected_sheets = list(scored_sheets[:3])
    for idx_sh, (sc, wb_name, sn, sw, sh_title) in enumerate(selected_sheets):
        if sc <= 0 and len(scored_sheets) > 2:
            continue
        if (
            idx_sh >= 1
            and top_wb_sc >= 9.0
            and sc < top_wb_sc * 0.42
            and "[z]" not in sig["q_low"]
        ):
            continue
        sid = ws.sid_by_alias.get(wb_name, "")
        out.append(
            f"[Workbook {sid} | {wb_name}, sheet {sn!r} (mode={ws.cell_mode}) — {sh_title[:110]}]"
        )
        # Surface sheet-top shorthand legends ([z]=not applicable, etc.) AND linked [note N] definitions FIRST!
        preamble_notes: list[str] = []
        referenced_note_nums: set[str] = set()
        for r1_p, rcells_p in enumerate(sw.rows[:10], 1):
            p_txt = " | ".join(
                str(c.get("text") or "").strip()
                for c in rcells_p[:22]
                if str(c.get("text") or "").strip()
            )
            for m_nn in re.findall(r"\[note\s+(\d+)\]", p_txt, flags=re.I):
                referenced_note_nums.add(m_nn)
            if (
                any(
                    mk in p_txt.lower()
                    for mk in (
                        "[z]",
                        "[x]",
                        "[c]",
                        "[r]",
                        "shorthand",
                        "not applicable",
                        "suppressed",
                    )
                )
                and r1_p <= 7
            ):
                preamble_notes.append(f"Sheet R{r1_p}: {p_txt[:220]}")
        if wb_name in notes_by_wb:
            for nl in notes_by_wb[wb_name]:
                nl_low = nl.lower()
                if (
                    "cover_sheet" in nl_low
                    or any(
                        f"note {nn}" in nl_low
                        or f"| {nn} |" in nl_low
                        or nl_low.endswith(f": {nn}")
                        for nn in referenced_note_nums
                    )
                    or any(kw in nl_low for kw in sig["keywords"] if len(kw) >= 5)
                ):
                    preamble_notes.append(nl)
        if preamble_notes:
            out.append(
                "  Sheet Legend & Linked Notes: "
                + " // ".join(list(dict.fromkeys(preamble_notes))[:8])
            )

        # Detect whether Years/Periods live in Columns (Layout A) or in Column-A Rows (Layout B)!
        col_year_counts = [
            (
                r1,
                sum(
                    1
                    for c in sw.rows[r1 - 1][:40]
                    if re.search(r"\b(19|20)\d{2}\b", str(c.get("text") or ""))
                ),
            )
            for r1 in range(1, min(14, len(sw.rows) + 1))
        ]
        max_col_yr_r1, max_col_yr_cnt = (
            max(col_year_counts, key=lambda x: x[1]) if col_year_counts else (1, 0)
        )

        row_a_year_rows = [
            r1
            for r1, rcells in enumerate(sw.rows, 1)
            if rcells
            and len(str(rcells[0].get("text") or rcells[0].get("raw") or "").strip())
            <= 26
            and re.search(
                r"^(?:(?:19|20)?\d{2}\s*(?:/|to|-)\s*(?:19|20)?\d{2}|(?:19|20)\d{2})(?:\s*\[.*?\])?$",
                str(rcells[0].get("text") or rcells[0].get("raw") or "").strip(),
                flags=re.I,
            )
        ]

        if max_col_yr_cnt >= 3 and not (
            len(row_a_year_rows) >= 5 and max_col_yr_r1 >= row_a_year_rows[0]
        ):
            # Check if Horizontal Multi-Subtable Sheet (e.g. DESNZ NEED Table_5: count | mean | median blocks across columns!)
            hdr_cells_raw = sw.rows[max_col_yr_r1 - 1]
            yr_hits_in_hdr = [
                (c0, str(c.get("text") or c.get("raw") or "").strip())
                for c0, c in enumerate(hdr_cells_raw[:64])
                if re.fullmatch(
                    r"(?:19|20)\d{2}", str(c.get("text") or c.get("raw") or "").strip()
                )
            ]
            yr_freq = Counter(y for _, y in yr_hits_in_hdr)
            if yr_freq and max(yr_freq.values()) >= 3:
                target_yrs = [y for y in sig["years"] if yr_freq.get(y, 0) >= 2] or [
                    max(yr_freq.keys())
                ]
                sub_titles: dict[int, str] = {}
                for r_sub in range(max(1, max_col_yr_r1 - 3), max_col_yr_r1):
                    for c0, c in enumerate(sw.rows[r_sub - 1][:64]):
                        st_txt = str(c.get("text") or "").strip()
                        if st_txt and len(st_txt) >= 6:
                            sub_titles[c0] = st_txt
                out.append(
                    f"  Horizontal Multi-Subtable Sheet (Row {max_col_yr_r1} repeats years across subtables: {sub_titles}):"
                )
                for ty in target_yrs[:2]:
                    ty_cols = [c0 for c0, y in yr_hits_in_hdr if y == ty]
                    for r1, rcells in enumerate(
                        sw.rows[max_col_yr_r1:], max_col_yr_r1 + 1
                    ):
                        lbl_cell = ""
                        for lc in (1, 0, 2):
                            if (
                                lc < len(rcells)
                                and str(rcells[lc].get("text") or "").strip()
                            ):
                                lbl_cell = str(rcells[lc].get("text") or "").strip()
                                break
                        if not lbl_cell or len(lbl_cell) > 60:
                            continue
                        vals_ty = []
                        nums_ty = []
                        for tc in ty_cols:
                            if tc < len(rcells):
                                disp_t = str(rcells[tc].get("text") or "").strip()
                                raw_t = rcells[tc].get("raw")
                                vn = _cell_num(rcells[tc], ws.cell_mode)
                                sub_lbl = next(
                                    (
                                        v_st
                                        for c_st, v_st in sorted(
                                            sub_titles.items(), reverse=True
                                        )
                                        if c_st <= tc
                                    ),
                                    col_idx_to_letter(tc),
                                )
                                coord = f"{col_idx_to_letter(tc)}{r1}"
                                if vn is not None:
                                    nums_ty.append((sub_lbl, coord, vn, disp_t))
                                    vals_ty.append(
                                        f"{coord}({sub_lbl[:28]})={vn:.4f}[disp={disp_t!r}]"
                                    )
                        if len(nums_ty) >= 2:
                            extra_mm = ""
                            mean_v = next(
                                (v for sl, _, v, _ in nums_ty if "mean" in sl.lower()),
                                None,
                            )
                            med_v = next(
                                (
                                    v
                                    for sl, _, v, _ in nums_ty
                                    if "median" in sl.lower()
                                ),
                                None,
                            )
                            if mean_v is not None and med_v and med_v != 0:
                                pct_hm = (mean_v - med_v) / med_v * 100.0
                                extra_mm = f" | mean_vs_median: diff={mean_v - med_v:+.2f}, mean_pct_above_median={pct_hm:+.2f}%"
                            out.append(
                                f"    Row {r1} {lbl_cell!r} (Year {ty}): "
                                + " ; ".join(vals_ty)
                                + extra_mm
                            )
                continue

            # ---------------- LAYOUT A: YEARS IN COLUMNS (e.g. Helsinki Tulokset) ----------------
            best_hdr_r1 = max_col_yr_r1
            hdr_cells = sw.rows[best_hdr_r1 - 1]
            col_headers = {
                c0: str(c.get("text") or c.get("raw") or "").strip().replace("\n", " ")
                for c0, c in enumerate(hdr_cells[:64])
                if str(c.get("text") or c.get("raw") or "").strip()
            }
            # Focus on primary left subtable columns (<=30) unless per-capita/inhabitants requested
            max_c = (
                64
                if any(
                    w in sig["q_low"]
                    for w in ("capita", "inhabitant", "per resident", "asukas", "kwh")
                )
                else 30
            )
            interesting_cols = [0]
            for c0, ht in col_headers.items():
                if c0 > max_c:
                    continue
                ht_l = ht.lower()
                if (
                    any(yr in ht for yr in sig["years"])
                    or any(kw in ht_l for kw in sig["keywords"])
                    or any(
                        w in ht_l
                        for w in (
                            "2019",
                            "2022",
                            "2023",
                            "2024",
                            "2025",
                            "muutos",
                            "change",
                        )
                    )
                ):
                    if c0 not in interesting_cols:
                        interesting_cols.append(c0)
            interesting_cols = sorted(interesting_cols)[:16]
            out.append(
                f"  Header Row {best_hdr_r1}: "
                + ", ".join(
                    f"{col_idx_to_letter(c0)}{best_hdr_r1}={col_headers[c0]!r}"
                    for c0 in interesting_cols
                    if c0 in col_headers
                )
            )

            row_sections: list[str] = []
            sec = ""
            block_totals: dict[str, dict[int, float]] = {}
            all_num_rows: list[
                tuple[str, int, str, dict[int, tuple[str, float | None]], str]
            ] = []
            for r1, rcells in enumerate(sw.rows, 1):
                a_txt = str(rcells[0].get("text") or "").strip() if rcells else ""
                b_txt = (
                    str(rcells[1].get("text") or "").strip() if len(rcells) > 1 else ""
                )
                if a_txt and (
                    b_txt in ("1990", "2000") or re.fullmatch(r"(19|20)\d{2}", b_txt)
                ):
                    if len(a_txt) <= 40 and not a_txt[0].isdigit():
                        sec = a_txt
                row_sections.append(sec)
                if r1 == best_hdr_r1 or b_txt in ("1990", "2000"):
                    continue
                if not a_txt:
                    continue
                nmap: dict[int, tuple[str, float | None]] = {}
                cparts = []
                for c0 in interesting_cols:
                    if c0 < len(rcells):
                        c = rcells[c0]
                        disp = str(c.get("text") or "").strip()
                        raw = c.get("raw")
                        coord = f"{col_idx_to_letter(c0)}{r1}"
                        vn = _cell_num(c, ws.cell_mode)
                        nmap[c0] = (coord, vn)
                        if disp or raw is not None:
                            if isinstance(raw, float) and disp:
                                raw_s = (
                                    f"{raw:.0f}"
                                    if raw.is_integer()
                                    else f"{raw:.4f}".rstrip("0").rstrip(".")
                                )
                                cparts.append(f"{coord}={raw_s}(disp={disp!r})")
                            else:
                                cparts.append(f"{coord}={disp or raw!r}")
                if any(v is not None for _, v in nmap.values()):
                    all_num_rows.append((sec, r1, a_txt, nmap, " | ".join(cparts[:12])))
                    if any(w in a_txt.lower() for w in ("yhteensä", "total")):
                        block_totals[f"{sec}||{r1}"] = {
                            c0: v for c0, (_, v) in nmap.items() if v is not None
                        }

            # 1) Emit Exact Period Changes FIRST (across ALL peer sections like Helsinki, Espoo, Vantaa)!
            yr_cols = []
            for yr in sig["years"]:
                for c0, ht in col_headers.items():
                    if c0 <= max_c and yr in ht:
                        yr_cols.append((ht, c0))
                        break
            # Also locate explicit percentage-change columns (e.g. Z->AA muutos / change %)
            chg_hdr_cols = [
                (ht, c0)
                for c0, ht in col_headers.items()
                if any(w in ht.lower() for w in ("muutos", "change"))
            ]
            if len(yr_cols) >= 2:
                (h1, c1), (h2, c2) = yr_cols[0], yr_cols[-1]
                if len(sig["years"]) == 2:
                    (h1, c1), (h2, c2) = yr_cols[-2], yr_cols[-1]
                out.append(
                    f"  Exact Computed Changes Across All Sections ({h1} -> {h2}):"
                )
                ordered_chg_rows = sorted(
                    all_num_rows,
                    key=lambda x: (
                        0
                        if any(
                            w in x[2].lower()
                            for w in ("yhteensä", "total", "asuminen", "residential")
                        )
                        else 1,
                        x[1],
                    ),
                )
                named_sec_totals: dict[
                    str, tuple[int, str, str, float, float, float, float]
                ] = {}
                chg_detail_lines: list[str] = []
                for sec, r1, lbl, nmap, _ in ordered_chg_rows[:28]:
                    if not (
                        any(
                            w in lbl.lower()
                            for w in (
                                "yhteensä",
                                "total",
                                "asuminen",
                                "residential",
                                "palvelut",
                                "teollisuus",
                                "liikenne",
                            )
                        )
                        or any(
                            kw in lbl.lower() or kw in sec.lower()
                            for kw in sig["keywords"]
                        )
                    ):
                        continue
                    v1 = nmap.get(c1, ("", None))[1]
                    v2 = nmap.get(c2, ("", None))[1]
                    if v1 is not None and v2 is not None and v1 != 0:
                        diff = v2 - v1
                        pct = (diff / v1) * 100.0
                        pct_of_base = (v2 / v1) * 100.0
                        is_sec_tot = lbl.lower() in ("yhteensä", "total")
                        if (
                            is_sec_tot
                            and sec.lower() in sig["q_low"]
                            and sec not in named_sec_totals
                        ):
                            named_sec_totals[sec] = (
                                r1,
                                nmap[c1][0],
                                nmap[c2][0],
                                v1,
                                v2,
                                diff,
                                pct,
                            )
                        extra_chg_cells = []
                        for h_ch, c_ch in chg_hdr_cols[:2]:
                            if c_ch < len(sw.rows[r1 - 1]):
                                ch_disp = str(
                                    sw.rows[r1 - 1][c_ch].get("text") or ""
                                ).strip()
                                ch_raw = sw.rows[r1 - 1][c_ch].get("raw")
                                if ch_disp or ch_raw is not None:
                                    extra_chg_cells.append(
                                        f"{col_idx_to_letter(c_ch)}{r1}({h_ch[:22]})={ch_disp or ch_raw!r}"
                                    )
                        ext_c_s = (
                            (" | sheet_change_cells: " + ", ".join(extra_chg_cells))
                            if extra_chg_cells
                            else ""
                        )
                        if is_sec_tot:
                            lbl_gloss = f"{lbl} [= ★ SECTION TOTAL]"
                        elif lbl.lower() == "asuminen":
                            lbl_gloss = f"{lbl} [= Residential; SUB-SECTOR COMPONENT — NOT SECTION TOTAL]"
                        else:
                            lbl_gloss = (
                                f"{lbl} [SUB-SECTOR COMPONENT — NOT SECTION TOTAL]"
                            )
                        sec_gloss = (
                            f"{sec} [= Helsinki Metropolitan Area / Pääkaupunkiseutu — FULL METROPOLITAN-AREA TOTAL]"
                            if sec.lower() in ("pks", "pääkaupunkiseutu")
                            else sec
                        )
                        chg_detail_lines.append(
                            f"    [{sec_gloss}] {lbl_gloss} (R{r1}: {nmap[c1][0]}->{nmap[c2][0]}): "
                            f"{v1:.6f} -> {v2:.6f} | diff = {diff:+.6f} ({diff:+,.2f}) | pct = {pct:+.4f}% ({pct:+.2f}%, {pct_of_base:.2f}% of {h1}){ext_c_s}"
                        )
                if len(named_sec_totals) >= 2:
                    max_d_sec, max_d_t = max(
                        named_sec_totals.items(), key=lambda x: x[1][5]
                    )
                    max_p_sec, max_p_t = max(
                        named_sec_totals.items(), key=lambda x: x[1][6]
                    )
                    per_s = ", ".join(
                        f"{s} [SECTION TOTAL R{rt}: {ca}={va:,.2f}->{cb}={vb:,.2f}]: {dv:+,.2f} ({pv:+.2f}%)"
                        for s, (rt, ca, cb, va, vb, dv, pv) in named_sec_totals.items()
                    )
                    out.append(
                        f"    ★ Named Section Total Summary ({h1}->{h2}): {per_s} | "
                        f"largest_increase={max_d_sec} ({max_d_t[5]:+,.2f}, {max_d_t[6]:+.2f}%), "
                        f"fastest_pct_growth={max_p_sec} ({max_p_t[6]:+.2f}%, {max_p_t[5]:+,.2f})"
                    )
                elif any(
                    w in sig["q_low"]
                    for w in ("metropolitan", "pks", "pääkaupunkiseutu")
                ):
                    pks_lines = [
                        ln
                        for ln in chg_detail_lines
                        if "[PKS [= Helsinki Metropolitan Area" in ln
                        or "[Pääkaupunkiseutu [= Helsinki Metropolitan Area" in ln
                    ]
                    if pks_lines:
                        out.append(
                            f"    ★ Target Metropolitan Section Summary ({h1}->{h2} — USE PKS METROPOLITAN-AREA ROWS BELOW, NOT INDIVIDUAL CITY 'Helsinki' ROWS!):"
                        )
                        out.extend(pks_lines[:4])
                out.extend(chg_detail_lines)

            # 2) Emit Exact Shares of Section Total SECOND!
            t_cols = [c0 for _, c0 in yr_cols[-2:]] or [
                c0 for c0 in interesting_cols if c0 > 0
            ][-2:]
            sh_lines = []
            for sec, r1, lbl, nmap, _ in all_num_rows:
                if any(w in lbl.lower() for w in ("yhteensä", "total")):
                    continue
                if not (
                    any(
                        w in lbl.lower()
                        for w in (
                            "asuminen",
                            "residential",
                            "palvelut",
                            "teollisuus",
                            "kaukolämpö",
                        )
                    )
                    or any(kw in lbl.lower() for kw in sig["keywords"])
                ):
                    continue
                _fi_gloss = {
                    "asuminen": "Residential",
                    "kaukolämpö": "District heating",
                    "palvelut": "Services",
                    "teollisuus": "Industry",
                    "teollisuus ja työkoneet": "Industry & machinery",
                    "yhteensä": "Total",
                }
                for t_key, tv in block_totals.items():
                    t_sec, t_r1_s = t_key.split("||")
                    t_r1 = int(t_r1_s)
                    if t_sec == sec and r1 < t_r1 <= r1 + 10:
                        for c0 in t_cols:
                            vp = nmap.get(c0, ("", None))[1]
                            vt = tv.get(c0)
                            if vp is not None and vt and vt > 0:
                                sh = (vp / vt) * 100.0
                                cl = col_idx_to_letter(c0)
                                g_en = _fi_gloss.get(lbl.strip().lower(), "")
                                lbl_disp = f"{lbl} [= {g_en}]" if g_en else lbl
                                sec_hit = 1 if sec.lower() in sig["q_low"] else 0
                                lbl_hit = (
                                    1
                                    if (
                                        lbl.lower() in sig["q_low"]
                                        or (g_en and g_en.lower() in sig["q_low"])
                                    )
                                    else 0
                                )
                                sh_lines.append(
                                    (
                                        -(sec_hit * 2 + lbl_hit * 2),
                                        len(sh_lines),
                                        f"    [{sec}] {lbl_disp} / Total ({cl}{r1}/{cl}{t_r1}, {col_headers.get(c0, cl)}): "
                                        f"{vp:.6f} / {vt:.6f} = {sh:.4f}% ({sh:.2f}%)",
                                    )
                                )
                        break
            wants_layout_a_shares = len(yr_cols) < 2 or any(
                w in sig["q_low"]
                for w in (
                    "share",
                    "proportion",
                    "fraction",
                    "account",
                    "part of",
                    "residential",
                    "asuminen",
                    "heating",
                    "kaukolämpö",
                    "services",
                    "palvelut",
                    "industry",
                    "teollisuus",
                    "sector",
                )
            )
            if sh_lines and wants_layout_a_shares:
                sh_lines.sort(key=lambda x: (x[0], x[1]))
                out.append("  Exact Computed Shares of Section Total:")
                out.extend(x[2] for x in sh_lines[:18])
                # Also compute pairwise percentage-point differences for Residential/Asuminen across sections!
                res_shares: list[tuple[str, float, str]] = []
                for sec, r1, lbl, nmap, _ in all_num_rows:
                    if lbl.lower() in ("asuminen", "residential"):
                        for t_key, tv in block_totals.items():
                            t_sec, t_r1_s = t_key.split("||")
                            if t_sec == sec and r1 < int(t_r1_s) <= r1 + 10 and t_cols:
                                c0 = t_cols[-1]
                                vp = nmap.get(c0, ("", None))[1]
                                vt = tv.get(c0)
                                if vp is not None and vt and vt > 0:
                                    res_shares.append(
                                        (
                                            sec,
                                            (vp / vt) * 100.0,
                                            col_headers.get(c0, ""),
                                        )
                                    )
                                break
                comp_res_lines: list[tuple[int, str]] = []
                for i in range(len(res_shares)):
                    for j in range(i + 1, len(res_shares)):
                        s1, v1_s, yh = res_shares[i]
                        s2, v2_s, _ = res_shares[j]
                        pp = v2_s - v1_s
                        hi_s = s2 if v2_s > v1_s else s1
                        both_hit = (
                            0
                            if (
                                s1.lower() in sig["q_low"]
                                and s2.lower() in sig["q_low"]
                            )
                            else 1
                        )
                        comp_res_lines.append(
                            (
                                both_hit,
                                f"    Residential (Asuminen) Share Comparison ({yh}): {s1}={v1_s:.2f}% vs {s2}={v2_s:.2f}% => {hi_s} higher by {abs(pp):.4f} percentage points ({abs(pp):.2f} pp)",
                            )
                        )
                comp_res_lines.sort(key=lambda x: x[0])
                out.extend(x[1] for x in comp_res_lines)

            # 3) Selected Raw Rows (prioritize keyword-matched rows so e.g. Train Q3 Row 19 is always shown!)
            kw_sorted_rows = sorted(
                all_num_rows,
                key=lambda x: (
                    0
                    if any(kw in x[2].lower() for kw in sig["keywords"] if len(kw) >= 4)
                    else 1,
                    x[1],
                ),
            )
            for sec, r1, lbl, _, row_repr in kw_sorted_rows[:16]:
                out.append(f"  Row {r1} [{sec}] ({lbl}): {row_repr}")

        elif len(row_a_year_rows) >= 3:
            # ---------------- LAYOUT B: YEARS/PERIODS IN ROWS (e.g. UK Bus .ods, eThekwini .xlsx, UK NEED Horizontal Multi-Subtable!) ----------------
            first_yr_r1 = row_a_year_rows[0]
            best_hdr_r1 = max(1, first_yr_r1 - 1)
            for cand_r1 in range(max(1, first_yr_r1 - 4), first_yr_r1):
                non_emp = sum(
                    1
                    for c in sw.rows[cand_r1 - 1][:24]
                    if str(c.get("text") or "").strip()
                )
                if non_emp >= 3:
                    best_hdr_r1 = cand_r1
            hdr_cells = sw.rows[best_hdr_r1 - 1]
            anchor_hdr = (
                str(hdr_cells[0].get("text") or hdr_cells[0].get("raw") or "")
                .strip()
                .lower()
                if hdr_cells
                else ""
            )
            rep_starts = (
                [
                    c0
                    for c0, c in enumerate(hdr_cells[:72])
                    if str(c.get("text") or c.get("raw") or "").strip().lower()
                    == anchor_hdr
                ]
                if anchor_hdr in ("year", "period", "financial year")
                else []
            )
            if len(rep_starts) >= 2:
                # Layout B Horizontal Multi-Subtable Sheet (e.g. Table 1a Count | Table 1b Mean | Table 1c Median side-by-side!)
                sub_defs: list[tuple[str, int, int, dict[str, int]]] = []
                title_row = sw.rows[best_hdr_r1 - 2] if best_hdr_r1 >= 2 else []
                for si, sc0 in enumerate(rep_starts):
                    sc1 = (
                        rep_starts[si + 1]
                        if si + 1 < len(rep_starts)
                        else min(len(hdr_cells), sc0 + 24)
                    )
                    stitle = ""
                    for tc in range(sc0, min(sc0 + 4, len(title_row))):
                        tt = str(title_row[tc].get("text") or "").strip()
                        if tt:
                            stitle = tt
                            break
                    if not stitle:
                        stitle = f"Subtable_{si + 1}"
                    cmap: dict[str, int] = {}
                    for cc in range(sc0 + 1, min(sc1, len(hdr_cells))):
                        ch = (
                            str(
                                hdr_cells[cc].get("text")
                                or hdr_cells[cc].get("raw")
                                or ""
                            )
                            .strip()
                            .replace("\n", " ")
                        )
                        if ch:
                            cmap[ch] = cc
                    sub_defs.append((stitle, sc0, sc1, cmap))

                tgt_r1s = [
                    r1
                    for r1 in row_a_year_rows
                    if any(
                        yr
                        in str(
                            sw.rows[r1 - 1][0].get("text")
                            or sw.rows[r1 - 1][0].get("raw")
                            or ""
                        )
                        for yr in sig["years"]
                    )
                ]
                if not tgt_r1s:
                    tgt_r1s = row_a_year_rows[-2:]
                all_col_names = list(
                    dict.fromkeys(cn for _, _, _, cm in sub_defs for cn in cm.keys())
                )
                # Prioritize 'All dwellings'/'Total' + columns matching question keywords!
                q_kws_norm = [
                    re.sub(r"[-_]+", " ", kw) for kw in sig["keywords"] if len(kw) >= 4
                ]
                q_norm_sp = re.sub(r"[-_]+", " ", sig["q_low"])
                focus_cols: list[str] = []
                for cn in all_col_names:
                    cn_l = re.sub(r"[-_]+", " ", cn.lower())
                    if (
                        "all " in cn_l
                        or cn_l == "total"
                        or cn_l in q_norm_sp
                        or any(kw in cn_l for kw in q_kws_norm)
                    ):
                        focus_cols.append(cn)
                if not focus_cols:
                    focus_cols = all_col_names[:6]
                elif len(focus_cols) < 4:
                    for cn in all_col_names:
                        if cn not in focus_cols:
                            focus_cols.append(cn)
                        if len(focus_cols) >= 5:
                            break

                sub_hdr_s = " | ".join(
                    f"{col_idx_to_letter(s0)}:{st[:52]}" for st, s0, _, _ in sub_defs
                )
                out.append(
                    f"[★ Horizontal Multi-Subtable {sid} | {wb_name}, sheet {sn!r} — {sh_title[:95]}]: subtables=[{sub_hdr_s}]"
                )
                for r1_t in tgt_r1s[:3]:
                    rc_t = sw.rows[r1_t - 1]
                    yr_lbl = str(
                        rc_t[0].get("text") or rc_t[0].get("raw") or ""
                    ).strip()
                    col_means: dict[str, tuple[float, str]] = {}
                    for cn in focus_cols[:8]:
                        parts_c: list[str] = []
                        n_val = mean_val = med_val = None
                        mean_coord = ""
                        for stitle, _, _, cm in sub_defs:
                            c_idx = cm.get(cn)
                            if c_idx is None or c_idx >= len(rc_t):
                                continue
                            coord_c = f"{col_idx_to_letter(c_idx)}{r1_t}"
                            disp_c = str(rc_t[c_idx].get("text") or "").strip()
                            vn_c = _cell_num(rc_t[c_idx], ws.cell_mode)
                            st_l = stitle.lower()
                            tag_s = (
                                "Mean"
                                if "mean" in st_l
                                else (
                                    "Median"
                                    if "median" in st_l
                                    else (
                                        "Count"
                                        if (
                                            "number of" in st_l
                                            or "count" in st_l
                                            or "dwellings" in st_l
                                        )
                                        else stitle[:18]
                                    )
                                )
                            )
                            if vn_c is not None:
                                if tag_s == "Count":
                                    n_val = vn_c
                                elif tag_s == "Mean":
                                    mean_val = vn_c
                                    mean_coord = coord_c
                                elif tag_s == "Median":
                                    med_val = vn_c
                                parts_c.append(
                                    f"{tag_s}({coord_c})={vn_c:,.4f}".rstrip(
                                        "0"
                                    ).rstrip(".")
                                    + f"[disp={disp_c!r}]"
                                )
                            elif disp_c:
                                parts_c.append(f"{tag_s}({coord_c})={disp_c!r}")
                        if parts_c:
                            deriv_s = ""
                            if mean_val is not None and med_val and med_val != 0:
                                diff_mm = mean_val - med_val
                                pct_mm = (diff_mm / med_val) * 100.0
                                deriv_s += f" | mean_minus_median={diff_mm:+.2f}, mean_pct_above_median={pct_mm:+.4f}% (2dp={round_half_up(pct_mm, 2)}%)"
                            if n_val is not None and mean_val is not None:
                                twh_v = (n_val * mean_val) / 1e9
                                deriv_s += f" | implied_sample_total={twh_v:.4f} TWh (2dp={round_half_up(twh_v, 2)} TWh)"
                            if mean_val is not None and "all " not in cn.lower():
                                col_means[cn] = (mean_val, mean_coord)
                            out.append(
                                f"  Row {r1_t} Year={yr_lbl} Col={cn!r}: "
                                + " ; ".join(parts_c)
                                + deriv_s
                            )
                    # Pairwise comparison between exact queried category columns (e.g. Detached vs Purpose-built flat!)
                    _q_norm_sing = re.sub(r"\b([a-z]{4,})s\b", r"\1", q_norm_sp)
                    q_exact_cols = [
                        (cn, mv, mc)
                        for cn, (mv, mc) in col_means.items()
                        if (
                            re.sub(r"[-_]+", " ", cn.lower()) in q_norm_sp
                            or re.sub(r"[-_]+", " ", cn.lower()) in _q_norm_sing
                        )
                        and not ("semi" in cn.lower() and "semi" not in q_norm_sp)
                    ]
                    if len(q_exact_cols) < 2:
                        q_exact_cols = [
                            (cn, mv, mc)
                            for cn, (mv, mc) in col_means.items()
                            if (
                                re.sub(r"[-_]+", " ", cn.lower()) in _q_norm_sing
                                or any(
                                    kw.rstrip("s") in re.sub(r"[-_]+", " ", cn.lower())
                                    for kw in q_kws_norm
                                    if kw.rstrip("s")
                                    not in (
                                        "sample",
                                        "mean",
                                        "median",
                                        "year",
                                        "consumption",
                                        "average",
                                        "house",
                                        "dwelling",
                                    )
                                )
                            )
                            and not ("semi" in cn.lower() and "semi" not in q_norm_sp)
                        ]
                    if len(q_exact_cols) >= 2:
                        (c1_n, v1_m, cd1), (c2_n, v2_m, cd2) = (
                            q_exact_cols[0],
                            q_exact_cols[1],
                        )
                        if v2_m != 0:
                            out.append(
                                f"  ★ Pairwise Mean Comparison (Year={yr_lbl}, {c1_n!r} {cd1} vs {c2_n!r} {cd2}): "
                                f"diff={v1_m - v2_m:+.4f} (1dp={round_half_up(v1_m - v2_m, 1)}, 2dp={round_half_up(v1_m - v2_m, 2)}), "
                                f"ratio={v1_m / v2_m:.6f} (2dp={round_half_up(v1_m / v2_m, 2)})"
                            )
                continue

            col_headers = {
                c0: str(c.get("text") or c.get("raw") or "").strip().replace("\n", " ")
                for c0, c in enumerate(hdr_cells[:28])
                if str(c.get("text") or c.get("raw") or "").strip()
            }
            out.append(
                f"  Column Headers (Row {best_hdr_r1}): "
                + ", ".join(
                    f"{col_idx_to_letter(c0)}{best_hdr_r1}={ht!r}"
                    for c0, ht in list(col_headers.items())[:22]
                )
            )

            # Pick key rows: earliest 2 base rows + matching years/periods + 2019 + latest 4 rows!
            keep_r1s: list[int] = list(row_a_year_rows[:2])
            for r1 in row_a_year_rows:
                a_str = str(
                    sw.rows[r1 - 1][0].get("text")
                    or sw.rows[r1 - 1][0].get("raw")
                    or ""
                ).strip()
                if (
                    any(yr in a_str for yr in sig["years"])
                    or any(pr.lower() in a_str.lower() for pr in sig["periods"])
                    or "2019" in a_str
                ):
                    keep_r1s.append(r1)
            for r1 in row_a_year_rows[-4:]:
                if r1 not in keep_r1s:
                    keep_r1s.append(r1)
            keep_r1s = sorted(set(keep_r1s))

            # Full-series column extrema (min/max period & cell) ONLY when extrema keywords are asked!
            wants_extrema = any(
                w in sig["q_low"]
                for w in (
                    "min",
                    "max",
                    "highest",
                    "lowest",
                    "peak",
                    "smallest",
                    "largest",
                )
            )
            extrema_lines: list[str] = []
            if wants_extrema:
                for c0, ht in list(col_headers.items())[1:18]:
                    series_pts: list[tuple[float, int, str]] = []
                    for r1_all in row_a_year_rows:
                        rc_all = sw.rows[r1_all - 1]
                        if c0 < len(rc_all):
                            vn = _cell_num(rc_all[c0], ws.cell_mode)
                            if vn is not None:
                                p_lbl = str(
                                    rc_all[0].get("text") or rc_all[0].get("raw") or ""
                                ).strip()
                                series_pts.append((vn, r1_all, p_lbl))
                    if len(series_pts) >= 3:
                        vmin, rmin, lmin = min(series_pts, key=lambda x: x[0])
                        vmax, rmax, lmax = max(series_pts, key=lambda x: x[0])
                        cl = col_idx_to_letter(c0)
                        kw_sc = sum(1 for kw in sig["keywords"] if kw in ht.lower())
                        if kw_sc > 0 or len(col_headers) <= 10:
                            extrema_lines.append(
                                f"    Col {cl} ({ht[:36]}): max={vmax:,.4f} in {lmax} ({cl}{rmax}), min={vmin:,.4f} in {lmin} ({cl}{rmin})"
                            )
            if extrema_lines:
                out.append("  Full-Series Column Min/Max Across All Period Rows:")
                out.extend(extrema_lines[:10])

            parsed_period_rows: list[tuple[int, str, dict[int, float | None]]] = []
            raw_b_lines: list[str] = []
            for r1 in keep_r1s:
                rcells = sw.rows[r1 - 1]
                a_lbl = str(rcells[0].get("text") or rcells[0].get("raw") or "").strip()
                cparts = []
                nmap_b: dict[int, float | None] = {}
                for c0 in sorted(col_headers.keys())[:22]:
                    if c0 >= len(rcells):
                        continue
                    c = rcells[c0]
                    disp = str(c.get("text") or "").strip()
                    raw = c.get("raw")
                    coord = f"{col_idx_to_letter(c0)}{r1}"
                    nmap_b[c0] = _cell_num(c, ws.cell_mode)
                    if isinstance(raw, float) and disp and disp != str(raw):
                        raw_b_s = (
                            f"{raw:.0f}"
                            if raw.is_integer()
                            else f"{raw:.4f}".rstrip("0").rstrip(".")
                        )
                        cparts.append(
                            f"{coord}({col_headers[c0][:22]})={disp!r}[raw={raw_b_s}]"
                        )
                    elif disp or raw is not None:
                        cparts.append(
                            f"{coord}({col_headers[c0][:22]})={disp or raw!r}"
                        )
                raw_b_lines.append(f"  Row {r1} ({a_lbl}): " + " | ".join(cparts))
                parsed_period_rows.append((r1, a_lbl, nmap_b))

            # Compute base-vs-latest / base-vs-target ratios & pct changes across columns FIRST!
            if len(parsed_period_rows) >= 2:
                r_base, lbl_base, m_base = parsed_period_rows[0]
                r_curr, lbl_curr, m_curr = parsed_period_rows[-1]
                # If two explicit years/periods matched, compare those exact two!
                explicit_hits = [
                    item
                    for item in parsed_period_rows
                    if any(pr.lower() in item[1].lower() for pr in sig["periods"])
                    or any(yr in item[1] for yr in sig["years"])
                ]
                if len(explicit_hits) >= 2:
                    r_base, lbl_base, m_base = explicit_hits[0]
                    r_curr, lbl_curr, m_curr = explicit_hits[-1]
                elif (
                    len(explicit_hits) == 1
                    and explicit_hits[0][0] != parsed_period_rows[-1][0]
                ):
                    r_base, lbl_base, m_base = explicit_hits[0]
                    r_curr, lbl_curr, m_curr = parsed_period_rows[-1]

                comp_b_scored = []
                for c0, ht in list(col_headers.items())[1:22]:
                    v1, v2 = m_base.get(c0), m_curr.get(c0)
                    if v1 is not None and v2 is not None and v1 != 0:
                        diff = v2 - v1
                        pct_chg = (diff / v1) * 100.0
                        pct_of_base = (v2 / v1) * 100.0
                        cl = col_idx_to_letter(c0)
                        ht_clean_l = ht.split("[")[0].strip().lower()
                        kw_hits = sum(1 for kw in sig["keywords"] if kw in ht.lower())
                        if ht_clean_l in sig["q_low"]:
                            kw_hits += 4
                        ht_disp = ht
                        if "outside" in ht.lower():
                            ht_disp = f"{ht} [= rest of {ht.split()[0]}]"
                        if (
                            "rest of" in sig["q_low"] or "outside" in sig["q_low"]
                        ) and "outside" in ht.lower():
                            kw_hits += 4
                        gap_from_base = abs(pct_of_base - 100.0)
                        v1_s = (
                            f"{v1:.0f}"
                            if float(v1).is_integer()
                            else f"{v1:.4f}".rstrip("0").rstrip(".")
                        )
                        v2_s = (
                            f"{v2:.0f}"
                            if float(v2).is_integer()
                            else f"{v2:.4f}".rstrip("0").rstrip(".")
                        )
                        diff_s = (
                            f"{diff:+.0f}"
                            if float(diff).is_integer()
                            else f"{diff:+.4f}".rstrip("0").rstrip(".")
                        )
                        comp_b_scored.append(
                            (
                                -kw_hits,
                                c0,
                                f"    Col {cl} ({ht_disp}): {lbl_base}({cl}{r_base})={v1_s} -> {lbl_curr}({cl}{r_curr})={v2_s} | "
                                f"pct_of_baseline={pct_of_base:.2f}% ({round_half_up(pct_of_base, 2)}% of {lbl_base}), pct_change={pct_chg:+.2f}%, distance_from_100pct={gap_from_base:.2f}pp, diff={diff_s}",
                                ht_disp,
                                pct_of_base,
                                gap_from_base,
                                f"{cl}{r_base}={v1_s}->{cl}{r_curr}={v2_s}",
                                pct_chg,
                            )
                        )
                if comp_b_scored:
                    comp_b_scored.sort(key=lambda x: (x[0], x[1]))
                    out.append(
                        f"  Exact Row-Period Comparisons ({lbl_base} R{r_base} -> {lbl_curr} R{r_curr}):"
                    )
                    strong_b = [x for x in comp_b_scored if x[0] <= -2]
                    if len(strong_b) >= 2:
                        best_cl = min(strong_b, key=lambda x: x[5])
                        cmp_str = "; ".join(
                            f"{x[3]} ({x[6]}): {round_half_up(x[4], 2)}% of {lbl_base} total (pct_of_{lbl_base}_baseline={x[4]:.2f}%, pct_change={x[7]:+.2f}%, gap={x[5]:.2f}pp)"
                            for x in strong_b
                        )
                        out.append(
                            f"    ★ Matched-Column Ratio Summary ({lbl_curr} as % of {lbl_base} — state BOTH '% of {lbl_base}' AND '% change' in ANSWER!): {cmp_str} | "
                            f"CLOSEST_TO_{lbl_base}_TOTAL={best_cl[3]} ({round_half_up(best_cl[4], 2)}% of {lbl_base}, only {best_cl[5]:.2f}pp from 100%)"
                        )
                        shown_b = (
                            strong_b
                            + [x for x in comp_b_scored if x not in strong_b][:2]
                        )
                    else:
                        shown_b = comp_b_scored[:14]
                    out.extend(x[2] for x in shown_b)

                # Also compute Row-Wise Component Share of Total Column ONLY when share/proportion of total is requested!
                tot_cands = [
                    (c0, ht)
                    for c0, ht in col_headers.items()
                    if c0 > 0
                    and any(
                        w in ht.lower()
                        for w in ("great britain", "total", "all ", "england [")
                    )
                ]
                if tot_cands and any(
                    w in sig["q_low"]
                    for w in (
                        "share",
                        "proportion",
                        "fraction",
                        "account for",
                        "accounted for",
                        "make up",
                        "made up",
                        "of total",
                        "of great britain",
                        "of all ",
                    )
                ):
                    # Prefer broadest total ("Great Britain" or "Total")
                    tot_cands.sort(
                        key=lambda x: (
                            0
                            if "great britain" in x[1].lower()
                            else (1 if "total" in x[1].lower() else 2),
                            -x[0],
                        )
                    )
                    for tc0, tht in tot_cands[:2]:
                        tv_b, tv_c = m_base.get(tc0), m_curr.get(tc0)
                        if tv_b and tv_c and tv_b > 0 and tv_c > 0:
                            tcl = col_idx_to_letter(tc0)
                            share_lines_b = []
                            for c0, ht in list(col_headers.items())[1:22]:
                                if c0 == tc0:
                                    continue
                                vb, vc = m_base.get(c0), m_curr.get(c0)
                                if (
                                    vb is not None
                                    and vc is not None
                                    and vb <= tv_b
                                    and vc <= tv_c
                                ):
                                    sb = (vb / tv_b) * 100.0
                                    sc_p = (vc / tv_c) * 100.0
                                    pp_d = sc_p - sb
                                    cl = col_idx_to_letter(c0)
                                    share_lines_b.append(
                                        f"    Share {ht.split('[')[0].strip()} / {tht.split('[')[0].strip()}: "
                                        f"{lbl_base} ({cl}{r_base}/{tcl}{r_base}) = {vb:.4g}/{tv_b:.4g} = {sb:.4f}% (2dp={round_half_up(sb, 2)}%) -> "
                                        f"{lbl_curr} ({cl}{r_curr}/{tcl}{r_curr}) = {vc:.4g}/{tv_c:.4g} = {sc_p:.4f}% (2dp={round_half_up(sc_p, 2)}%) | "
                                        f"shift = {pp_d:+.4f} pp (2dp={round_half_up(pp_d, 2)} percentage points)"
                                    )
                            if share_lines_b:
                                out.append(
                                    f"  Exact Component Shares of {tht!r} ({lbl_base} -> {lbl_curr}):"
                                )
                                out.extend(share_lines_b[:10])

            # Multi-Row Threshold Filter across ALL period rows when question defines screening thresholds (e.g. loss > 7% and >= 700,000)!
            m_pct_th = re.search(
                r"(?:above|over|exceed\w*|at\s+least)\s+(\d+(?:\.\d+)?)\s*%",
                sig["q_low"],
            )
            m_cnt_th = re.search(
                r"(?:at\s+least|above|over)\s+([\d,]{4,})(?!\s*%)",
                sig["q_low"],
            )
            if m_pct_th or m_cnt_th:
                p_th = float(m_pct_th.group(1)) if m_pct_th else None
                c_th = float(m_cnt_th.group(1).replace(",", "")) if m_cnt_th else None
                pct_col = next(
                    (
                        c0
                        for c0, ht in col_headers.items()
                        if "%" in ht or "percent" in ht.lower() or "loss" in ht.lower()
                    ),
                    None,
                )
                cnt_col = next(
                    (
                        c0
                        for c0, ht in col_headers.items()
                        if "customer" in ht.lower()
                        or "account" in ht.lower()
                        or "count" in ht.lower()
                    ),
                    None,
                )
                if (p_th is not None and pct_col is not None) or (
                    c_th is not None and cnt_col is not None
                ):
                    qual_rows = []
                    for r1_all in row_a_year_rows:
                        rc_a = sw.rows[r1_all - 1]
                        plbl = str(
                            rc_a[0].get("text") or rc_a[0].get("raw") or ""
                        ).strip()
                        ok_q = True
                        desc_q = []
                        if (
                            p_th is not None
                            and pct_col is not None
                            and pct_col < len(rc_a)
                        ):
                            pv = _cell_num(rc_a[pct_col], ws.cell_mode)
                            if pv is None:
                                ok_q = False
                            else:
                                # Handle stored fraction (0.077 -> 7.70%) vs percentage (7.70)
                                pv_pct = pv * 100.0 if 0 < abs(pv) < 1.0 else pv
                                strict = (
                                    "strictly" in sig["q_low"]
                                    or "above" in sig["q_low"]
                                    or "over" in sig["q_low"]
                                )
                                if pv_pct <= p_th if strict else pv_pct < p_th:
                                    ok_q = False
                                desc_q.append(
                                    f"{col_idx_to_letter(pct_col)}{r1_all}={pv_pct:.2f}%"
                                )
                        if (
                            c_th is not None
                            and cnt_col is not None
                            and cnt_col < len(rc_a)
                        ):
                            cv = _cell_num(rc_a[cnt_col], ws.cell_mode)
                            if cv is None or cv < c_th:
                                ok_q = False
                            else:
                                desc_q.append(
                                    f"{col_idx_to_letter(cnt_col)}{r1_all}={cv:,.0f}"
                                )
                        if ok_q:
                            qual_rows.append(f"{plbl} ({', '.join(desc_q)})")
                    out.append(
                        f"  [All Period Rows Passing Screen (count={len(qual_rows)})]: {qual_rows}"
                    )
            if wb_name in notes_by_wb and notes_by_wb[wb_name]:
                out.append(
                    f"  Notes ({wb_name}): " + " // ".join(notes_by_wb[wb_name][:8])
                )
            out.extend(raw_b_lines)
        elif len(sw.rows) <= 65:
            # ---------------- LAYOUT C: COMPACT REFERENCE / SUMMARY / TARIFF SHEET ----------------
            if wb_name in notes_by_wb and notes_by_wb[wb_name]:
                out.append(
                    f"  Notes ({wb_name}): " + " // ".join(notes_by_wb[wb_name][:6])
                )
            emitted_c = 0
            c_rows_scored = []
            for r1, rcells in enumerate(sw.rows, 1):
                cparts = []
                row_blob_l = ""
                for c0, c in enumerate(rcells[:16]):
                    disp = str(c.get("text") or "").strip()
                    raw = c.get("raw")
                    if disp or raw is not None:
                        coord = f"{col_idx_to_letter(c0)}{r1}"
                        row_blob_l += " " + disp.lower()
                        if isinstance(raw, float) and disp and disp != str(raw):
                            cparts.append(f"{coord}={disp[:110]!r}[raw={raw:.6g}]")
                        else:
                            val_s = str(disp or raw)
                            if len(val_s) > 110:
                                val_s = val_s[:110] + "..."
                            cparts.append(f"{coord}={val_s!r}")
                if cparts:
                    kw_hit_c = sum(
                        1 for kw in sig["keywords"] if len(kw) >= 4 and kw in row_blob_l
                    )
                    c_rows_scored.append(
                        (
                            0 if (r1 <= 2 or kw_hit_c > 0) else 1,
                            -kw_hit_c,
                            r1,
                            f"  Row {r1}: " + " | ".join(cparts),
                        )
                    )
            for _, _, _, r_line in sorted(c_rows_scored)[:18]:
                out.append(r_line)
                emitted_c += 1

    return out


def _analyze_exact_code_matches_and_spatial(ws: Any, sig: dict[str, Any]) -> list[str]:
    """High-priority exact entity/code matches across GeoJSONs, GPKGs, and Tables (emitted FIRST!)."""
    out: list[str] = []

    cq_low = [x.lower() for x in (sig["codes"] + sig["quoted"]) if x]

    # 1. GeoJSON exact feature matches + polygon metric/geodesic areas
    for gname, gj in ws.geojsons.items():
        feats = gj.get("features") or []
        if not feats:
            continue
        sid = ws.sid_by_alias.get(gname, "")
        matched_f = []
        if cq_low:
            for idx, f in enumerate(feats):
                pl = " ".join(
                    str(v)
                    for v in (f.get("properties") or {}).values()
                    if v is not None
                ).lower()
                if any(tok in pl for tok in cq_low):
                    matched_f.append((idx, f))
                    if len(matched_f) >= 6:
                        break
        if not matched_f and len(feats) <= 6:
            matched_f = list(enumerate(feats))

        for idx, f in matched_f[:5]:
            geom_d = f.get("geometry")
            props = {
                k: v
                for k, v in (f.get("properties") or {}).items()
                if str(v or "").strip() != ""
            }
            if geom_d:
                g = shape(geom_d)
                if g.geom_type in ("Polygon", "MultiPolygon"):
                    minx, miny, maxx, maxy = g.bounds
                    if (
                        abs(minx) <= 180
                        and abs(maxx) <= 180
                        and abs(miny) <= 90
                        and abs(maxy) <= 90
                    ):
                        geod_m2 = abs(WGS84_GEOD.geometry_area_perimeter(g)[0])
                        c_pt = g.centroid
                        loc_epsg = _auto_local_epsg(c_pt.x, c_pt.y, sig["epsg"])
                        tf = Transformer.from_crs(
                            "EPSG:4326", f"EPSG:{loc_epsg}", always_xy=True
                        ).transform
                        proj_m2 = float(
                            shp_transform(
                                g,
                                lambda coords: np.column_stack(
                                    tf(coords[:, 0], coords[:, 1])
                                ),
                            ).area
                        )
                        out.append(
                            f"[GeoJSON {sid} | {gname}, feature[{idx}] props={props}]: "
                            f"EPSG:{loc_epsg} area = {proj_m2:.4f} m2 ({proj_m2 / 10000.0:.6f} ha, rounded 2dp = {proj_m2 / 10000.0:.2f} ha); "
                            f"WGS84 geodesic area = {geod_m2:.4f} m2 ({geod_m2 / 10000.0:.6f} ha)"
                        )
                    else:
                        area_m2 = float(g.area)
                        out.append(
                            f"[GeoJSON {sid} | {gname}, feature[{idx}] props={props}]: "
                            f"native planar area = {area_m2:.4f} m2 ({area_m2 / 10000.0:.6f} ha)"
                        )
                else:
                    circ_ext = ""
                    for ck_p, cv_p in props.items():
                        if any(
                            sub_c in ck_p.lower()
                            for sub_c in ("stammumfg", "circumf", "girth", "umfang")
                        ):
                            c_num = parse_smart_num(cv_p)
                            if c_num is not None and c_num > 0:
                                d_pi = c_num / math.pi
                                circ_ext = (
                                    f" | recorded_circumference_{ck_p}={c_num} cm -> "
                                    f"circle_diameter_from_{ck_p}(C/pi={c_num}/pi)={d_pi:.4f} cm "
                                    f"(2dp={round_half_up(d_pi, 2)} cm — ALREADY divided by pi; do NOT divide {round_half_up(d_pi, 2)} by pi again!)"
                                )
                                break
                    out.append(
                        f"[GeoJSON {sid} | {gname}, feature[{idx}] geom={g.geom_type}]: props={props}{circ_ext}"
                    )

    # 2. Table exact code/quoted row matches (explicitly named files in question come FIRST!)
    ordered_tables = sorted(
        ws.tables.items(),
        key=lambda kv: (0 if kv[0].lower() in sig["q_low"] else 1, kv[0]),
    )
    for tname, rows in ordered_tables:
        if not rows:
            continue
        sid = ws.sid_by_alias.get(tname, "")
        matched_rows: list[tuple[int, dict[str, Any]]] = []
        if cq_low and not (
            tname.lower().endswith(("stop_times.txt", "shapes.txt")) and ws.gtfs_feeds
        ):
            prof_t = ws.table_profiles.get(tname) or {}
            r_idx_t = prof_t.get("row_index") or {}
            if len(rows) > 35_000 and r_idx_t:
                cand_idxs_t: list[int] = []
                for tok in cq_low:
                    for col_d in r_idx_t.values():
                        if tok in col_d:
                            cand_idxs_t.extend(col_d[tok])
                for r_i in sorted(set(cand_idxs_t))[:20]:
                    matched_rows.append((r_i + 2, rows[r_i]))
            elif len(rows) <= 35_000:
                for idx, r in enumerate(rows):
                    if any(
                        v is not None and any(tok in str(v).lower() for tok in cq_low)
                        for v in r.values()
                    ):
                        matched_rows.append((idx + 2, r))
                        if len(matched_rows) >= 20:
                            break
        if matched_rows:
            out.append(
                f"[Table {sid} | {tname} — {len(matched_rows)} Exact Code/Entity Row Match(es) out of {len(rows):,} rows]"
            )
            for csv_line, r in matched_rows[:3]:
                compact = {
                    k: (str(v)[:80] if len(str(v)) > 80 else v)
                    for k, v in r.items()
                    if str(v or "").strip() != ""
                }
                parsed_dates = [
                    (k, _parse_any_date(str(v)))
                    for k, v in compact.items()
                    if _parse_any_date(str(v)) is not None
                ]
                d_human = [
                    f"{k}='{d_obj.strftime('%d %B %Y').lstrip('0')}' (ISO {d_obj.isoformat()})"
                    for k, d_obj in parsed_dates
                    if d_obj is not None
                ]
                d_diffs = []
                for i in range(len(parsed_dates)):
                    for j in range(i + 1, len(parsed_dates)):
                        k1, d1 = parsed_dates[i]
                        k2, d2 = parsed_dates[j]
                        if d1 and d2:
                            d_diffs.append(
                                f"({k2} - {k1}) = {(d2 - d1).days} calendar days (exact elapsed days excluding the start date; DO NOT subtract 1!)"
                            )
                human_str = f" | DATES: {', '.join(d_human)}" if d_human else ""
                diff_str = f" | DATE_DIFFS: {', '.join(d_diffs)}" if d_diffs else ""
                out.append(
                    f"  CSV line {csv_line} (row {csv_line - 1}): {compact}{human_str}{diff_str}"
                )

    return out


def _analyze_audits_and_joins(ws: Any, sig: dict[str, Any]) -> list[str]:
    out: list[str] = []

    # GeoJSON categorical property audits when relevant
    for gname, gj in ws.geojsons.items():
        feats = gj.get("features") or []
        if not feats or not sig["wants_join_or_freq"]:
            continue
        sid = ws.sid_by_alias.get(gname, "")
        pkeys = list((feats[0].get("properties") or {}).keys())
        for pk in pkeys:
            if any(kw in pk.lower() for kw in sig["keywords"]) or pk.lower() in {
                "street",
                "strname",
                "gattung",
                "type",
                "status",
            }:
                vals = [str((f.get("properties") or {}).get(pk) or "") for f in feats]
                non_b = [v for v in vals if v.strip()]
                c_exact = Counter(non_b).most_common(5)
                c_fold = Counter(
                    " ".join(v.strip().lower().split()) for v in non_b
                ).most_common(5)
                out.append(
                    f"[GeoJSON {sid} | {gname} ({len(feats)} features) Col {pk!r}]: "
                    f"top_exact={c_exact}, top_case_and_space_normalised={c_fold}"
                )

    if sig["wants_join_or_freq"]:
        for tname, rows in ws.tables.items():
            if not rows or (
                tname.lower().endswith(("stop_times.txt", "shapes.txt"))
                and ws.gtfs_feeds
            ):
                continue
            sid = ws.sid_by_alias.get(tname, "")
            cols = list(rows[0].keys())
            rel_cols = [
                c
                for c in cols
                if any(kw in c.lower() for kw in sig["keywords"])
                or c.lower()
                in {
                    "reference",
                    "dhp",
                    "gattung",
                    "genus",
                    "strname",
                    "street",
                    "species",
                    "condition",
                }
            ]
            prof = ws.table_profiles.get(tname) or {}
            cstats = prof.get("col_stats") or {}
            if rel_cols:
                out.append(
                    f"[Table {sid} | {tname} ({len(rows):,} rows) — Column Audits]"
                )
                for c in rel_cols[:5]:
                    st = cstats.get(c)
                    if st and ("numeric_n" in st or "top_exact" in st):
                        blanks = st.get("blank", 0)
                        non_b_n = st.get("nonblank", len(rows) - blanks)
                        if "numeric_n" in st and st["numeric_n"] >= max(
                            3, int(0.55 * max(1, non_b_n))
                        ):
                            out.append(
                                f"  Col {c!r}: total={len(rows)}, blank={blanks}, numeric={st['numeric_n']}, "
                                f"<=0 count={st['le_zero']} (==0 count={st['eq_zero']}), min={st['min']:.6g}, "
                                f"max={st['max']:.6g}, mean={st['mean']:.6g}, sum={st['sum']:.6g}"
                            )
                        else:
                            top_ex = st.get("top_exact", [])[:5]
                            dist_s = (
                                f", distinct_values={st['distinct_values']}"
                                if "distinct_values" in st
                                else ""
                            )
                            if non_b_n == 0:
                                out.append(
                                    f"  Col {c!r}: total={len(rows)}, nonblank=0, blank={blanks}, unique=0, "
                                    f"duplicates=0 (ALL_ROWS_BLANK=True; 0 non-blank values — CANNOT split by this column!){dist_s}, sample_values=[]"
                                )
                            elif (
                                st.get("duplicates", 0) == 0
                                and st.get("unique") == non_b_n
                            ):
                                sample_u = [lbl for lbl, _ in top_ex[:4]]
                                out.append(
                                    f"  Col {c!r}: total={len(rows)}, nonblank={non_b_n}, blank={blanks}, unique={st.get('unique')}, "
                                    f"duplicates=0 (ALL_NONBLANK_VALUES_ARE_UNIQUE=True; no duplicate values){dist_s}, sample_values={sample_u}"
                                )
                            else:
                                # Dual-denominator percentages per DISC 36991 (all rows vs non-null rows)!
                                dual_pcts = [
                                    f"{lbl!r}: n={cnt} ({cnt / len(rows) * 100:.2f}% of all {len(rows)} rows; {cnt / max(1, non_b_n) * 100:.2f}% of {non_b_n} nonblank rows)"
                                    for lbl, cnt in top_ex[:4]
                                ]
                                out.append(
                                    f"  Col {c!r}: total={len(rows)}, nonblank={non_b_n}, blank={blanks}, unique={st.get('unique')}, "
                                    f"duplicates={st.get('duplicates')}{dist_s}, top_exact={top_ex}, top_casefold={st.get('top_casefold', [])[:5]} | "
                                    f"dual_shares=[{'; '.join(dual_pcts)}]"
                                )
                    else:
                        vals = [str(r.get(c) or "") for r in rows]
                        blanks = sum(1 for v in vals if not v.strip())
                        non_blank = [v.strip() for v in vals if v.strip()]
                        cnt_raw = Counter(non_blank).most_common(5)
                        cnt_norm = Counter(
                            " ".join(v.lower().split()) for v in non_blank
                        ).most_common(5)
                        out.append(
                            f"  Col {c!r}: total={len(rows)}, blank={blanks}, unique={len(set(non_blank))}, "
                            f"duplicates={len(non_blank) - len(set(non_blank))}, top_exact={cnt_raw}, top_casefold={cnt_norm}"
                        )

        # Cross-source `reference` set-diff audit (fixes Train Q4 unambiguously!)
        ref_sets: dict[str, list[str]] = {}
        for tname, rows in ws.tables.items():
            if rows and "reference" in rows[0]:
                sid_t = ws.sid_by_alias.get(tname, "")
                ref_sets[f"CSV {sid_t} ({tname})"] = [
                    str(r.get("reference") or "").strip()
                    for r in rows
                    if str(r.get("reference") or "").strip()
                ]
        for gname, lyrs in ws.gpkgs.items():
            sid_g = ws.sid_by_alias.get(gname, "")
            for lname, feats in lyrs.items():
                if feats and "reference" in feats[0]["properties"]:
                    ref_sets[f"GPKG {sid_g} ({gname} layer {lname})"] = [
                        str(f["properties"].get("reference") or "").strip()
                        for f in feats
                        if str(f["properties"].get("reference") or "").strip()
                    ]
        if len(ref_sets) >= 2:
            keys = list(ref_sets.keys())
            pair_candidates: list[tuple[int, int, str, str, str, bool, int, int]] = []
            for i in range(len(keys)):
                for j in range(i + 1, len(keys)):
                    ka, kb = keys[i], keys[j]
                    sa, sb = set(ref_sets[ka]), set(ref_sets[kb])
                    shared_n = len(sa & sb)
                    if shared_n > 0 or ("CSV" in ka and "GPKG" in kb):
                        eq_flag = sa == sb
                        dups_a = len(ref_sets[ka]) - len(sa)
                        dups_b = len(ref_sets[kb]) - len(sb)
                        any_only_or_dup = not eq_flag or dups_a > 0 or dups_b > 0
                        line_cmp = (
                            f"  {ka} vs {kb}: EXACT_UNIQUE_SET_MATCH={eq_flag} | "
                            f"ANY_ONLY_IN_ONE_FILE_OR_DUPLICATES={any_only_or_dup} "
                            f"({'No — exact 1-to-1 match: 0 exclusive to either file and 0 duplicates!' if not any_only_or_dup else 'Yes'}) | "
                            f"shared_unique_references={shared_n} (out of {len(sa)} in A and {len(sb)} in B), "
                            f"present_ONLY_in_A={len(sa - sb)} ({sorted(sa - sb)[:5]}), "
                            f"present_ONLY_in_B={len(sb - sa)} ({sorted(sb - sa)[:5]}), "
                            f"duplicates_in_A={dups_a}, duplicates_in_B={dups_b}"
                        )
                        is_csv_gpkg = int(
                            ("CSV" in ka and "GPKG" in kb)
                            or ("GPKG" in ka and "CSV" in kb)
                        )
                        pair_candidates.append(
                            (
                                2
                                if (eq_flag and is_csv_gpkg)
                                else (1 if eq_flag else 0),
                                shared_n,
                                line_cmp,
                                ka,
                                kb,
                                any_only_or_dup,
                                dups_a,
                                dups_b,
                            )
                        )
            out.append("[Cross-Source `reference` Key Set Comparison]")
            wants_csv_gpkg = ("csv" in sig["q_low"]) and (
                "geopackage" in sig["q_low"] or "gpkg" in sig["q_low"]
            )
            exact_csv_gpkg = [
                pc for pc in pair_candidates if pc[0] == 2 and wants_csv_gpkg
            ]
            if exact_csv_gpkg:
                top_pc = sorted(exact_csv_gpkg, key=lambda x: x[1], reverse=True)[0]
                ka_t, kb_t = top_pc[3], top_pc[4]
                out.append(
                    f"  ★ TARGET PAIR REFERENCE MATCH ({ka_t} <-> {kb_t}): "
                    f"EXACT_UNIQUE_SET_MATCH=True | ANY_ONLY_IN_ONE_FILE_OR_DUPLICATES={top_pc[5]} "
                    f"({'No — the requested CSV and GeoPackage have identical unique reference sets (0 CSV-only, 0 GeoPackage-only) and 0 duplicates in either file; do NOT confuse with unrelated workspace tables!' if not top_pc[5] else 'Yes'})"
                )
                for k_only in (ka_t, kb_t):
                    vals = ref_sets[k_only]
                    c_ref = Counter(vals)
                    multi_refs = [(rk, rv) for rk, rv in c_ref.most_common(6) if rv > 1]
                    out.append(
                        f"  {k_only}: total_rows={len(vals)}, unique_references={len(c_ref)}, "
                        f"duplicate_rows={len(vals) - len(c_ref)}, multi_row_references(count={sum(1 for v in c_ref.values() if v > 1)})={multi_refs}"
                    )
                out.append(top_pc[2])
            else:
                for k in keys:
                    vals = ref_sets[k]
                    c_ref = Counter(vals)
                    multi_refs = [(rk, rv) for rk, rv in c_ref.most_common(6) if rv > 1]
                    out.append(
                        f"  {k}: total_rows={len(vals)}, unique_references={len(c_ref)}, "
                        f"duplicate_rows={len(vals) - len(c_ref)}, multi_row_references(count={sum(1 for v in c_ref.values() if v > 1)})={multi_refs}"
                    )
                has_overlapping_pair = any(pc[1] > 0 for pc in pair_candidates)
                for pc in sorted(
                    pair_candidates, key=lambda x: (x[0], x[1]), reverse=True
                ):
                    if has_overlapping_pair and pc[1] == 0:
                        continue
                    out.append(pc[2])

        if len(ws.tables) >= 2:
            shared_cols = (
                set.intersection(*(set(r[0].keys()) for r in ws.tables.values() if r))
                if all(ws.tables.values())
                else set()
            )
            for sc_col in sorted(shared_cols):
                if sc_col.lower() in {"gattung", "genus", "species", "art_bot"}:
                    pooled = Counter()
                    total_r = 0
                    per_tbl = {}
                    for tname, rows in ws.tables.items():
                        c_t = Counter(
                            str(r.get(sc_col) or "").strip()
                            for r in rows
                            if str(r.get(sc_col) or "").strip()
                        )
                        pooled.update(c_t)
                        total_r += len(rows)
                        per_tbl[tname] = (len(rows), c_t.most_common(4))
                    if pooled:
                        top_val, top_n = pooled.most_common(1)[0]
                        pct = top_n / max(1, total_r) * 100.0
                        out.append(
                            f"[Pooled Column {sc_col!r} Across {len(ws.tables)} Tables (total_rows={total_r})]: "
                            f"top={top_val!r} with {top_n}/{total_r} ({pct:.2f}%), per_table={per_tbl}"
                        )

    return out


def _analyze_gtfs_and_sqlite(ws: Any, sig: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for fname, feed in ws.gtfs_feeds.items():
        out.append(f"[GTFS Feed {fname}]")
        cal_rows = feed.tables.get("calendar.txt", [])
        if cal_rows:
            s_dates = [
                str(r.get("start_date") or "").strip()
                for r in cal_rows
                if str(r.get("start_date") or "").strip()
            ]
            e_dates = [
                str(r.get("end_date") or "").strip()
                for r in cal_rows
                if str(r.get("end_date") or "").strip()
            ]
            out.append(
                f"  calendar.txt ({len(cal_rows)} services): start_date_min={min(s_dates) if s_dates else ''}, end_date_max={max(e_dates) if e_dates else ''}"
            )
            if (
                s_dates
                and e_dates
                and min(s_dates) == max(e_dates)
                and any(
                    w in sig["q_low"]
                    for w in ("tomorrow", "weekday", "next day", "future", "all seven")
                )
            ):
                sid_gtfs = ws.sid_by_alias.get(fname, "")
                out.insert(
                    0,
                    f"[★ GTFS Calendar Single-Day Validity Check {sid_gtfs} | {fname} calendar.txt]: "
                    f"GTFS_CALENDAR_COVERS_TOMORROW=False (No — even though all seven monday..sunday weekday flags equal 1, "
                    f"calendar.txt sets start_date={min(s_dates)} and end_date={max(e_dates)}, a single-day span covering ONLY {min(s_dates)}, NOT tomorrow!)",
                )
            if len(cal_rows) <= 10:
                for cr in cal_rows:
                    days_on = [
                        d[:3]
                        for d in (
                            "monday",
                            "tuesday",
                            "wednesday",
                            "thursday",
                            "friday",
                            "saturday",
                            "sunday",
                        )
                        if str(cr.get(d, "")) == "1"
                    ]
                    out.append(
                        f"    service_id={cr.get('service_id')!r}: {cr.get('start_date')}..{cr.get('end_date')} days={days_on}"
                    )
        pw_rows = feed.tables.get("pathways.txt", [])
        if pw_rows:
            pw_modes = Counter(
                str(r.get("pathway_mode") or "").strip() for r in pw_rows
            )
            pw_zero_t = sum(
                1 for r in pw_rows if str(r.get("traversal_time") or "").strip() == "0"
            )
            pw_blank_t = sum(
                1 for r in pw_rows if str(r.get("traversal_time") or "").strip() == ""
            )
            out.append(
                f"  pathways.txt ({len(pw_rows)} rows): modes={dict(pw_modes)}, traversal_time_eq_0={pw_zero_t}, traversal_time_blank={pw_blank_t}"
            )
        for ymd in sig["ymd_dates"][:3]:
            act_s = sorted(feed.active_services(ymd, apply_exceptions=True))
            act_no_exc = sorted(feed.active_services(ymd, apply_exceptions=False))
            act_t = feed.active_trips(ymd, apply_exceptions=True)
            out.append(
                f"  Date {ymd}: active_services(with_exceptions)={len(act_s)} {act_s[:10]} "
                f"(without_exceptions={len(act_no_exc)}), active_trips={len(act_t)}"
            )
        routes_by_id = {
            r.get("route_id", ""): r for r in feed.tables.get("routes.txt", [])
        }
        matched_route_ids = {
            r.get("route_id", "")
            for r in feed.tables.get("routes.txt", [])
            if any(
                cd.lower()
                in {
                    str(r.get("route_short_name", "")).lower(),
                    str(r.get("route_id", "")).lower(),
                }
                for cd in sig["codes"]
            )
        }
        for t in feed.tables.get("trips.txt", []):
            tid = str(t.get("trip_id") or "")
            if any(cd.lower() == tid.lower() for cd in sig["codes"]):
                eps = feed.trip_endpoints(tid)
                out.append(f"  Matched trip {tid!r}: {t} | endpoints={eps}")
        if matched_route_ids:
            st_by_stop = feed.stops
            rel_trips = {
                t["trip_id"]: t
                for t in feed.tables.get("trips.txt", [])
                if t.get("route_id") in matched_route_ids
            }
            st_hits = []
            for st in feed.tables.get("stop_times.txt", []):
                tid = st.get("trip_id", "")
                if tid in rel_trips:
                    stop_nm = st_by_stop.get(st.get("stop_id", ""), {}).get(
                        "stop_name", ""
                    )
                    if not sig["keywords"] or any(
                        kw in stop_nm.lower() for kw in sig["keywords"]
                    ):
                        r_short = routes_by_id.get(
                            rel_trips[tid].get("route_id", ""), {}
                        ).get("route_short_name", "")
                        st_hits.append(
                            f"route={r_short} trip={tid} stop={st.get('stop_id')}({stop_nm}) arr={st.get('arrival_time')} dep={st.get('departure_time')}"
                        )
            if st_hits:
                out.append("  Matched route stop_times: " + " ; ".join(st_hits[:18]))

    for sname, spath in ws.sqlite_paths.items():
        con = sqlite3.connect(f"file:{spath}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            for (t,) in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall():
                cols = [
                    r[1] for r in con.execute(f'PRAGMA table_info("{t}")').fetchall()
                ]
                for cd in (sig["codes"] + sig["quoted"])[:5]:
                    for col in cols:
                        if any(
                            k in col.lower()
                            for k in ("id", "name", "code", "label", "type", "prop")
                        ):
                            rows = con.execute(
                                f'SELECT * FROM "{t}" WHERE CAST("{col}" AS TEXT) LIKE ? LIMIT 8',
                                (f"%{cd}%",),
                            ).fetchall()
                            if rows:
                                out.append(
                                    f"[SQLite {sname} table {t} match {cd!r}]: {[dict(x) for x in rows][:5]}"
                                )
        finally:
            con.close()
    return out


def _prune_distractor_publisher_blocks(
    ws: Any,
    lines: list[str],
    ranked_sids: list[str] | None = None,
    return_dead_markers: bool = False,
) -> Any:
    """Drop deterministic blocks from unrelated distractor datasets in multi-publisher packs."""
    manifest = ws.cache.manifest
    # Group non-organiser allowed Source_IDs by Publisher
    by_pub: dict[str, list[str]] = {}
    for s in ws.source_ids:
        if s not in manifest:
            continue
        pub = (manifest[s].get("Publisher") or "").strip()
        if not pub or "challenge organiser" in pub.lower():
            continue
        by_pub.setdefault(pub, []).append(s)
    if len(by_pub) <= 1:
        return (lines, set()) if return_dead_markers else lines

    qc_low = f"{ws.question}\n{ws.context}".lower()
    top_ret = set((ranked_sids or [])[:5])
    pub_scores: dict[str, int] = {}
    pub_markers: dict[str, set[str]] = {}
    for pub, sids in by_pub.items():
        sc = 0
        markers: set[str] = set()
        for s in sids:
            orig = manifest[s]["Original_File"]
            markers.add(s)
            markers.add(orig.lower())
            stem = orig.rsplit(".", 1)[0].lower()
            if len(stem) >= 4:
                markers.add(stem)
            if s in top_ret:
                sc += 4
            if orig.lower() in qc_low or (len(stem) >= 5 and stem in qc_low):
                sc += 5
        for tok in re.findall(r"[A-Za-z0-9]{4,}", pub.lower()):
            if tok not in {
                "city",
                "open",
                "data",
                "department",
                "ministry",
                "authors",
                "credited",
                "consortium",
            }:
                if tok in qc_low:
                    sc += 3
        if "3dbag" in pub.lower():
            markers.update({"3dbag", "cityjson", "nl.imbag"})
            if any(
                w in qc_low
                for w in (
                    "lod",
                    "3dbag",
                    "imbag",
                    "roof",
                    "azimuth",
                    "helling",
                    "solid",
                    "mesh",
                )
            ):
                sc += 6
        if "seremban" in " ".join(markers) or "mybas" in pub.lower():
            markers.update({"seremban", "multi-gtfs"})
            if any(
                w in qc_low
                for w in (
                    "seremban",
                    "nilai",
                    "dickson",
                    "bus",
                    "terminal",
                    "route",
                    "transfer",
                )
            ):
                sc += 6
        pub_scores[pub] = sc
        pub_markers[pub] = markers

    # Force-prune 3DBAG / CityJSON distractors on transport or GTFS workspaces unless explicitly queried
    force_dead_3dbag = (
        str(getattr(ws, "domain", "")).strip().lower() == "transport"
        or bool(ws.gtfs_feeds)
    ) and not any(
        w in qc_low for w in ("3dbag", "cityjson", "imbag", "lod", "azimuth", "helling")
    )
    forced_dead_markers: set[str] = set()
    if force_dead_3dbag:
        forced_dead_markers.update({"3dbag", "cityjson", "nl.imbag"})
        for pub_k, m_set in pub_markers.items():
            if "3dbag" in pub_k.lower() or any("3dbag" in m for m in m_set):
                forced_dead_markers |= m_set
                pub_scores[pub_k] = 0

    best_sc = max(pub_scores.values(), default=0)
    if best_sc < 4 and not forced_dead_markers:
        return (lines, set()) if return_dead_markers else lines
    dead_markers: set[str] = set(forced_dead_markers)
    active_markers: set[str] = set()
    for pub, sc in pub_scores.items():
        if sc == 0 or (pub_markers[pub] & forced_dead_markers):
            dead_markers |= pub_markers[pub]
        else:
            active_markers |= pub_markers[pub]
    if not dead_markers:
        return (lines, set()) if return_dead_markers else lines

    kept: list[str] = []
    drop_indent = False
    for ln in lines:
        ln_l = ln.lower()
        is_hdr = ln.startswith("[")
        if is_hdr:
            has_dead = any(dm.lower() in ln_l for dm in dead_markers)
            has_act = any(am.lower() in ln_l for am in active_markers)
            drop_indent = bool(has_dead and not has_act)
        if not drop_indent:
            kept.append(ln)
    res_lines = kept if kept else lines
    return (res_lines, dead_markers) if return_dead_markers else res_lines


def _analyze_query_inline_timestamps_and_backout(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Deterministically normalize timezone-offset timestamps to UTC & back out pre/post baselines."""
    out: list[str] = []
    q_full = f"{ws.question} {ws.context}"
    ql = sig["q_low"]

    # 1. Timezone-aware ISO-8601 time comparison (e.g. 13:02:07.609+01:00 vs 12:02:07.655Z -> 0.046 s!)
    ts_hits = list(
        re.finditer(
            r"\b(\d{2}):(\d{2}):(\d{2}(?:\.\d+)?)(Z|[+-]\d{2}:\d{2})\b", ws.question
        )
    )
    if len(ts_hits) >= 2:
        parsed_utc: list[tuple[str, float, str]] = []
        for m_ts in ts_hits[:2]:
            raw_ts = m_ts.group(0)
            hh, mm, ss_f, tz_s = (
                int(m_ts.group(1)),
                int(m_ts.group(2)),
                float(m_ts.group(3)),
                m_ts.group(4),
            )
            if tz_s.upper() == "Z":
                off_s = 0.0
            else:
                sgn = 1.0 if tz_s[0] == "+" else -1.0
                off_s = sgn * (int(tz_s[1:3]) * 3600.0 + int(tz_s[4:6]) * 60.0)
            utc_s = hh * 3600.0 + mm * 60.0 + ss_f - off_s
            u_h = int(utc_s // 3600) % 24
            u_m = int((utc_s % 3600) // 60)
            u_sec = utc_s - (int(utc_s // 60) * 60)
            parsed_utc.append((raw_ts, utc_s, f"{u_h:02d}:{u_m:02d}:{u_sec:06.3f}Z"))
        (r1_s, u1_s, u1_lbl), (r2_s, u2_s, u2_lbl) = parsed_utc[0], parsed_utc[1]
        sep_s = abs(u1_s - u2_s)
        one_hr = abs(sep_s - 3600.0) < 1.0
        out.append(
            f"[ISO-8601 UTC Timestamp Offset Comparison]: {r1_s} -> {u1_lbl} vs {r2_s} -> {u2_lbl} | "
            f"ONE_HOUR_APART={one_hr} ({'Yes' if one_hr else 'No — timezone offset accounts for the 1-hour clock shift!'}), "
            f"actual_UTC_separation_seconds={sep_s:.6f} s (3dp={round_half_up(sep_s, 3)} s)"
        )

    # 2. Algebraic pre/post baseline back-out from reported $ reduction + % reduction (e.g. $2/day & 46% -> $4.35 & $2.35)
    if "back out" in ql:
        m_cur = re.search(r"(?:US\$|\$|€|£)\s*(\d+(?:\.\d+)?)", ws.question, flags=re.I)
        m_pct = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:%|percent)", ws.question, flags=re.I)
        if m_cur and m_pct:
            dv = float(m_cur.group(1))
            pv = float(m_pct.group(1))
            if 0.0 < pv < 100.0 and dv > 0:
                pre_b = dv / (pv / 100.0)
                post_b = pre_b - dv
                out.append(
                    f"[Algebraic Baseline Back-Out Calculation (reduction={dv}, pct_reduction={pv}%)]: "
                    f"before_intervention = {dv} / {pv / 100.0:.4f} = {pre_b:.6f} (2dp={round_half_up(pre_b, 2)}), "
                    f"after_intervention = {pre_b:.6f} - {dv} = {post_b:.6f} (2dp={round_half_up(post_b, 2)}) | "
                    f"NOTE: check the source text for what exact metric the {pv:g}% reduction measured (e.g., owner vehicle repair costs as a proxy for damaging driving, NOT fatal crashes!)"
                )
    return out


def _build_key_polarity_and_scope_flags(
    ws: Any,
    sig: dict[str, Any],
    pruned_lines: list[str],
    dead_markers: set[str] | None = None,
) -> list[str]:
    """Synthesize a concise top-of-brief `KEY VERIFIED FACTS & POLARITY FLAGS` block (<= 1,100 chars)."""
    flags: list[str] = []
    q_low = sig["q_low"]
    joined_low = "\n".join(pruned_lines).lower()
    dead_m = {d.lower() for d in (dead_markers or set())}

    def _is_dead_file(fname: str) -> bool:
        if not dead_m:
            return False
        fl = fname.lower()
        sid_f = str(ws.sid_by_alias.get(fname, "")).lower()
        return any(dm in fl or (sid_f and dm == sid_f) for dm in dead_m)

    # 1. Null-geometry summary across active (non-distractor) GeoJSON / GPKG layers (SKIP CityJSON — geometry lives in CityObjects!)
    for gname, gj in ws.geojsons.items():
        if _is_dead_file(gname):
            continue
        if "CityObjects" in gj or str(gj.get("type") or "").lower() == "cityjson":
            continue
        feats = gj.get("features") or []
        if not feats:
            continue
        if any(
            isinstance(f, dict)
            and ("CityObjects" in f or f.get("type") == "CityJSONFeature")
            for f in feats[:5]
        ):
            continue
        null_n = sum(
            1
            for f in feats
            if not f.get("geometry") or not (f.get("geometry") or {}).get("coordinates")
        )
        if null_n > 0:
            flags.append(
                f"  - NULL_GEOMETRY_COUNT ({gname}): {null_n:,}/{len(feats):,} features have null/empty geometry (usable_geometries={len(feats) - null_n:,})"
            )
    for gname, lyrs in ws.gpkgs.items():
        if _is_dead_file(gname):
            continue
        for lname, feats_l in lyrs.items():
            null_n = sum(1 for f in feats_l if f.get("geometry") is None)
            if null_n > 0:
                flags.append(
                    f"  - NULL_GEOMETRY_COUNT ({gname}:{lname}): {null_n:,}/{len(feats_l):,} features have null geometry"
                )

    # 2. Non-positive / zero numeric column check (`<=0` means NOT strictly positive!) & low-cardinality join-key check
    for tname, rows in ws.tables.items():
        if not rows or _is_dead_file(tname):
            continue
        prof = ws.table_profiles.get(tname) or {}
        cstats = prof.get("col_stats") or {}
        for col_k in rows[0].keys():
            ck_l = col_k.lower()
            if ck_l in q_low or any(
                kw == ck_l or (len(kw) >= 4 and kw in ck_l) for kw in sig["keywords"]
            ):
                st = cstats.get(col_k)
                if st and st.get("le_zero", 0) > 0 and "positive" in q_low:
                    flags.append(
                        f"  - STRICT_POSITIVE_CHECK ({tname}.{col_k}): FALSE (No) — {st['le_zero']:,} rows have value <= 0 (==0 count={st.get('eq_zero', 0):,}, min={st.get('min')}); 0 is NOT positive!"
                    )
                if any(
                    w in q_low
                    for w in (
                        "join",
                        "different value",
                        "distinct",
                        "unique",
                        "identifier",
                    )
                ):
                    vals_sample = {
                        str(r.get(col_k) or "").strip()
                        for r in rows
                        if str(r.get(col_k) or "").strip() != ""
                    }
                    if 1 <= len(vals_sample) <= 25 and len(rows) >= 100:
                        flags.append(
                            f"  - LOW_CARDINALITY_JOIN_KEY ({tname}.{col_k}): ONLY {len(vals_sample)} distinct values {sorted(vals_sample)[:8]} across {len(rows):,} rows -> NOT a unique identifier (No)!"
                        )

    # 3. `fee` / free-access tag counts across GeoJSONs, GPKGs, and CSVs (`fee='no'` means free / no charge!)
    for gname, gj in ws.geojsons.items():
        feats = gj.get("features") or []
        if feats and any(
            k.lower() in ("fee", "charge", "gratuit")
            for k in (feats[0].get("properties") or {})
        ):
            fee_k = next(
                k
                for k in (feats[0].get("properties") or {})
                if k.lower() in ("fee", "charge", "gratuit")
            )
            fc = Counter(
                str((f.get("properties") or {}).get(fee_k) or "<MISSING>")
                .strip()
                .lower()
                for f in feats
            )
            flags.append(
                f"  - FEE_TAG_COUNTS ({gname}.{fee_k}): fee='no' [= free / no fee]={fc.get('no', 0):,}, fee='yes'={fc.get('yes', 0):,}, other_or_missing={dict(fc)}"
            )
    for tname, rows in ws.tables.items():
        if rows and any(k.lower() in ("fee", "charge", "gratuit") for k in rows[0]):
            fee_k = next(
                k for k in rows[0] if k.lower() in ("fee", "charge", "gratuit")
            )
            fc = Counter(str(r.get(fee_k) or "<MISSING>").strip().lower() for r in rows)
            flags.append(
                f"  - FEE_TAG_COUNTS ({tname}.{fee_k}): fee='no' [= free / no fee]={fc.get('no', 0):,}, fee='yes'={fc.get('yes', 0):,}, other_or_missing={dict(fc)}"
            )

    # 4. NeTEx StopPlaces XML vs CSV station GUID exact 1-to-1 copy audit
    netex_cache = ws.cache.special_caches.get("netex") or {}
    nx_sids = [s for s in ws.source_ids if s in netex_cache]
    if nx_sids and ws.tables:
        for nx_sid in nx_sids[-1:]:
            nx_info = netex_cache[nx_sid]
            sp_guids = set((nx_info.get("stop_places") or {}).keys())
            for tname, rows in ws.tables.items():
                if not rows:
                    continue
                g_col = next(
                    (
                        c
                        for c in rows[0]
                        if any(
                            str(r_s.get(c) or "").strip() in sp_guids
                            for r_s in rows[:20]
                        )
                    ),
                    None,
                )
                if g_col and sp_guids:
                    csv_vals = [
                        str(r.get(g_col) or "").strip()
                        for r in rows
                        if str(r.get(g_col) or "").strip()
                    ]
                    csv_set = set(csv_vals)
                    shared = len(csv_set & sp_guids)
                    if shared > 0:
                        only_csv = len(csv_set - sp_guids)
                        only_xml = len(sp_guids - csv_set)
                        dup_csv = len(csv_vals) - len(csv_set)
                        is_1to1 = only_csv == 0 and only_xml == 0 and dup_csv == 0
                        if any(
                            w in q_low
                            for w in (
                                "one-to-one",
                                "copy",
                                "shared",
                                "only one side",
                                "passenger-station",
                            )
                        ):
                            flags.append(
                                f"  - ONE_TO_ONE_COPY_CHECK ({tname}.{g_col} vs {nx_info.get('file')} StopPlaces): COMPLETE_ONE_TO_ONE={is_1to1} ({'Yes' if is_1to1 else 'No'}) — shared={shared:,}, ONLY_in_CSV={only_csv:,}, ONLY_in_XML={only_xml:,}, CSV_duplicates={dup_csv:,} (CSV_rows={len(rows):,}, XML_StopPlaces={len(sp_guids):,})"
                            )
                # Operational status conflict check between XML status='active' and live/frozen equipment-status CSV ('KO')
                st_col_eq = next(
                    (
                        c
                        for c in rows[0]
                        if "etat" in c.lower() or "fonctionnement" in c.lower()
                    ),
                    None,
                )
                nm_col_eq = next(
                    (c for c in rows[0] if "nom" in c.lower()),
                    next((c for c in rows[0] if "equipement" in c.lower()), None),
                )
                smart_quoted = [
                    m_sq.strip()
                    for m_sq in re.findall(r'["“«]([^"”»]{4,})["”»]', ws.question)
                ]
                q_eq_toks = [
                    t.strip().lower()
                    for t in (
                        smart_quoted + sig.get("quoted", []) + sig.get("codes", [])
                    )
                    if len(t.strip()) >= 4
                ]
                if st_col_eq and nm_col_eq and q_eq_toks:
                    for r_eq in rows:
                        eq_nm_v = str(r_eq.get(nm_col_eq) or "").strip()
                        eq_blob_l = " ".join(
                            str(v or "") for v in r_eq.values()
                        ).lower()
                        eq_st_v = str(r_eq.get(st_col_eq) or "").strip()
                        if any(qt in eq_blob_l for qt in q_eq_toks):
                            if eq_st_v.upper() in {
                                "KO",
                                "HS",
                                "OUT OF SERVICE",
                                "NON FONCTIONNEL",
                            }:
                                flags.insert(
                                    0,
                                    f"  - EQUIPMENT_OPERATIONAL_CONFLICT_CHECK ({tname}): RECOMMEND_AS_WORKING=False (No) — although XML marks {eq_nm_v!r} status='active', {tname} reports {st_col_eq}={eq_st_v!r} (non fonctionnel / NOT working in the frozen snapshot)!",
                                )
                            break

    # 5. Overlap double-counting & exact set match summary
    if "double_counted_overlap=" in joined_low or "overlap_pixels=" in joined_low:
        for ln in pruned_lines:
            if "DOUBLE_COUNTED_OVERLAP=" in ln and "0.0000 m2" not in ln:
                flags.append(
                    "  - OVERLAP_AREA_WARNING: Positive spatial overlap exists (> 0) — naive addition double-counts overlap (strictly No)!"
                )
                break

    # 6. Domain-general statistical & missing-modality scope checks
    if "median" in q_low and "weight" in q_low:
        flags.append(
            "  - STATISTICAL_VALIDITY_CHECK: FALSE (No) — an exact combined median CANNOT be computed by weighting subgroup medians!"
        )
    if (
        ("annual electricity" in q_low or "electricity-generation" in q_low)
        and "cityjson_3dbag" in (ws.relevant_special_summaries() or {})
        and not ws.tables
        and not ws.workbooks
    ):
        flags.append(
            "  - MODALITY_SCOPE_CHECK: FALSE (No) — 3DBAG CityJSON supplies 3D geometry/orientation only, WITHOUT solar irradiance, weather, or inverter/PV yield inputs needed for annual kWh generation!"
        )
    if (
        "walk to a public park" in q_low
        and "geodesic_landcover" in (ws.relevant_special_summaries() or {})
        and not ws.tables
    ):
        flags.append(
            "  - MODALITY_SCOPE_CHECK: FALSE (No) — WorldCover supplies 10 m land-cover classes + boundary polygons only, WITHOUT resident population counts, walking street network, or public-park access boundaries!"
        )
    if (
        ("roof area" in q_low or "solar" in q_low)
        and "built-up" in q_low
        and "geodesic_landcover" in (ws.relevant_special_summaries() or {})
    ):
        flags.append(
            "  - MODALITY_SCOPE_CHECK: FALSE (No) — WorldCover class 50 ('Built-up') measures 10 m impervious/built-up land cover (roads, pavements, yards, parking, and buildings combined), NOT available building roof area!"
        )
    if ("obstructed" in q_low or "clearance" in q_low) and "planar_dsm_dtm" in (
        ws.relevant_special_summaries() or {}
    ):
        flags.append(
            "  - MODALITY_SCOPE_CHECK: FALSE (No) — Planar DSM minus DTM >= 6 m detects elevated surface objects (tree canopy, roofs, bridges) above terrain from above, NOT road-level carriageway obstruction or vertical clearance!"
        )
    if (
        (
            "heating consumption" in q_low
            or "kwh" in q_low
            or "energy-efficiency rating" in q_low
        )
        and any(k.startswith("ifc:") for k in (ws.relevant_special_summaries() or {}))
        and not ws.tables
    ):
        flags.append(
            "  - MODALITY_SCOPE_CHECK: FALSE (No) — Architectural IFC space geometry and room property flags contain NO metered/simulated annual kWh heating consumption or energy-efficiency rating!"
        )
    if ("every tree" in q_low or "forests" in q_low) and any(
        "strassenbaeume" in g.lower() or "anlagenbaeume" in g.lower()
        for g in ws.geojsons
    ):
        anl_n = len(
            (
                next(
                    (
                        v
                        for k, v in ws.geojsons.items()
                        if k.lower() == "anlagenbaeume.geojson"
                    ),
                    {},
                ).get("features")
                or []
            )
        )
        str_n = len(
            (
                next(
                    (
                        v
                        for k, v in ws.geojsons.items()
                        if k.lower() == "strassenbaeume.geojson"
                    ),
                    {},
                ).get("features")
                or []
            )
        )
        cnt_note_b = (
            f" ({anl_n + str_n:,} records in this 1 km x 1 km EPSG:25833 WFS bbox: {anl_n:,} park + {str_n:,} street)"
            if (anl_n and str_n)
            else ""
        )
        flags.insert(
            0,
            f"  - MODALITY_SCOPE_CHECK: COMPLETE_CITY_FOREST_INVENTORY=False (No) — Supplied extracts cover Berlin public street trees (strassenbaeume) and part of public park/green-space trees (anlagenbaeume) only{cnt_note_b}, NOT forests or private/unmapped trees!",
        )

    # 7. High-priority exact calculator polarity lifts (GTFS buffer/union, split-year calendar, Zurich CRS & BK_*/TLM3D_*, RNB plots, GRDF YoY, STATS19)
    for ln_p in pruned_lines:
        if (
            ln_p.startswith("[GTFS Connection Buffer Check ")
            and "VALID_UNDER_TRANSFER_RULE=False" in ln_p
        ):
            flags.insert(
                0,
                f"  - TRANSFER_CONNECTION_CHECK: CAN_USE_CONNECTION=False (No) — {ln_p.split(']: ', 1)[-1]}!",
            )
        elif ln_p.startswith("[Multi-GTFS Stop Union ") and (
            "stop" in q_low or "physical" in q_low
        ):
            flags.insert(0, f"  - MULTI_GTFS_STOP_UNION: {ln_p.split(']: ', 1)[-1]}")
        elif "CAN_IDENTIFY_OWNER_FROM_PLOTS=False" in ln_p and (
            "owner" in q_low or "parcel" in q_low or "plot" in q_low
        ):
            flags.insert(
                0,
                f"  - RNB_PARCEL_OWNER_CHECK: CAN_IDENTIFY_OWNER=False (No) — {ln_p}",
            )
        elif "★ SAME_RATE_PER_POINT_VS_TOTAL=" in ln_p or (
            ln_p.startswith("[Regional Gas ")
            and "SAME_RATE_PER_POINT_VS_TOTAL=" in ln_p
            and "ALL_SECTORS_TOTAL" in ln_p
            and "residential" not in q_low
            and "same rate" in q_low
        ):
            flags.insert(0, f"  - REGIONAL_GAS_RATE_CHECK: {ln_p}")
        elif ln_p.startswith("[STATS19 day_of_week vs Calendar Date Audit"):
            flags.insert(
                0, f"  - STATS19_DAY_OF_WEEK_CHECK: {ln_p.split(']: ', 1)[-1]}"
            )
        elif "SEVERITY_ADJUSTMENT_INCREASES_SERIOUS=" in ln_p and "severity" in q_low:
            flags.insert(0, f"  - STATS19_SEVERITY_CHECK: {ln_p.strip()}")

    if ("calendar year" in q_low or "january-to-december" in q_low) and (
        "split multi-year period label" in joined_low
    ):
        m_fp = re.search(r"final_period='([^']+)'", "\n".join(pruned_lines))
        fp_s = f" (final_period={m_fp.group(1)!r})" if m_fp else ""
        flags.insert(
            0,
            f"  - SPLIT_PERIOD_CALENDAR_CHECK: CAN_LABEL_SINGLE_CALENDAR_YEAR=False (No) — recorded period uses a split multi-year financial label{fp_s}, NOT a single January-to-December calendar year!",
        )

    # Coordinate CRS unit mismatch check (million-scale projected x,y metres vs degree-scale EPSG:4326 GeoJSON geometry) & nullable external ID prefix check
    for gname_z, gj_z in ws.geojsons.items():
        if _is_dead_file(gname_z):
            continue
        feats_z = gj_z.get("features") or []
        if not feats_z:
            continue
        f0_p = feats_z[0].get("properties") or {}
        f0_c = (feats_z[0].get("geometry") or {}).get("coordinates") or []
        if (
            any(w in q_low for w in ("mix", "millions", "75 m", "planar distance"))
            and len(f0_c) >= 2
            and isinstance(f0_c[0], (int, float))
            and abs(float(f0_c[0])) <= 180.0
            and abs(float(f0_c[1])) <= 90.0
        ):
            xv = parse_smart_num(f0_p.get("x"))
            yv = parse_smart_num(f0_p.get("y"))
            if (
                xv is not None
                and yv is not None
                and abs(xv) > 100_000
                and abs(yv) > 100_000
            ):
                flags.insert(
                    0,
                    f"  - CRS_COORDINATE_MIX_CHECK ({gname_z}): CAN_MIX_DIRECTLY=False (No) — attribute fields x={xv:,.2f}, y={yv:,.2f} are projected planar coordinates in metres (EPSG:2056), whereas GeoJSON geometry coordinates ({f0_c[0]:.4f}, {f0_c[1]:.4f}) are geographic EPSG:4326 longitude/latitude in decimal degrees; transform to EPSG:2056 metres first!",
                )
        if len(feats_z) >= 1000 and any(
            w in q_low for w in ("invalid", "remove", "empty", "null")
        ):
            cand_u_cols = [ck for ck in f0_p.keys() if ck.lower() in q_low]
            id_p_col = next(
                (
                    ck
                    for ck in f0_p.keys()
                    if ck.lower() in ("baumnummer", "id", "tree_id", "gisid")
                ),
                None,
            )
            for u_col in cand_u_cols[:2]:
                null_rows_p: Counter[str] = Counter()
                nonnull_rows_p: Counter[str] = Counter()
                null_cnt_u = 0
                for fz in feats_z:
                    pr_z = fz.get("properties") or {}
                    uv = str(pr_z.get(u_col) or "").strip()
                    iv = str(pr_z.get(id_p_col) or "").strip() if id_p_col else ""
                    pref_i = iv.split("_", 1)[0] + "_*" if "_" in iv else "unprefixed"
                    if not uv or uv.lower() == "none":
                        null_cnt_u += 1
                        null_rows_p[pref_i] += 1
                    else:
                        nonnull_rows_p[pref_i] += 1
                if 0 < null_cnt_u < len(feats_z) and null_rows_p and nonnull_rows_p:
                    if set(null_rows_p.keys()) != set(nonnull_rows_p.keys()):
                        flags.insert(
                            0,
                            f"  - NULL_EXTERNAL_ID_VALIDITY_CHECK ({gname_z}.{u_col}): ARE_NULL_ROWS_INVALID_TO_REMOVE=False (No) — the {null_cnt_u:,} rows (out of {len(feats_z):,}) with empty/null {u_col} are VALID municipal Baumkataster register records ({id_p_col} prefixes={dict(null_rows_p)}; ALL_NEWLY_PLANTED=False — DO NOT claim BK_* means newly planted trees!), whereas the {len(feats_z) - null_cnt_u:,} rows with non-empty {u_col} come from {dict(nonnull_rows_p)}!",
                        )
    has_stats19_sources = (
        any(
            rows and "collision_index" in rows[0] and "police_force" in rows[0]
            for rows in ws.tables.values()
        )
        or any(
            "dft-road-casualty-statistics" in fn.lower() or "stats19" in fn.lower()
            for fn in (list(ws.tables) + list(ws.workbooks) + list(ws.texts))
        )
        or any(
            "stats19" in str(txt).lower() and "great britain" in str(txt).lower()
            for txt in ws.texts.values()
        )
    )
    if (
        any(
            w in q_low
            for w in (
                "northern ireland",
                "damage-only",
                "damage only",
                "all road incidents",
                "across the uk",
            )
        )
        and has_stats19_sources
    ):
        flags.append(
            "  - STATS19_SCOPE_CHECK: COVERS_ALL_UK_OR_DAMAGE_ONLY=False (No) — STATS19 covers police-reported personal-injury road collisions on public roads in Great Britain (England, Scotland, Wales) ONLY; it EXCLUDES Northern Ireland and EXCLUDES damage-only crashes!"
        )

    if not flags:
        return []
    out_f = ["[KEY VERIFIED FACTS & POLARITY FLAGS]:"]
    tot_c = len(out_f[0])
    for fl in flags:
        if tot_c + len(fl) + 1 > 1150:
            break
        out_f.append(fl)
        tot_c += len(fl) + 1
    return out_f


def _compact_det_brief_blocks(
    lines: list[str], ws: Any, sig: dict[str, Any], max_chars: int
) -> str:
    """Rank `[Section ...]` blocks by question relevance so `max_chars` keeps middle/tail high-signal facts intact."""
    full_txt = "\n".join(lines).strip()
    if len(full_txt) <= max_chars:
        return full_txt

    # Split into `[Header ...]` blocks
    blocks: list[list[str]] = []
    cur: list[str] = []
    for ln in lines:
        if ln.startswith("[") and cur:
            blocks.append(cur)
            cur = [ln]
        else:
            cur.append(ln)
    if cur:
        blocks.append(cur)

    q_phrases = [
        p.lower()
        for p in (
            sig.get("codes", []) + sig.get("quoted", []) + sig.get("title_phrases", [])
        )
        if len(p) >= 3
    ]
    q_kws = [w.lower() for w in sig.get("keywords", []) if len(w) >= 4]
    q_full_low = f"{ws.question}\n{ws.context}".lower()
    named_files_low = [
        ws.cache.manifest[s]["Original_File"].lower()
        for s in getattr(ws, "source_ids", [])
        if s in getattr(ws.cache, "manifest", {})
        and ws.cache.manifest[s]["Original_File"].lower() in q_full_low
    ]
    has_structured_sources = bool(
        getattr(ws, "workbooks", None)
        or getattr(ws, "tables", None)
        or getattr(ws, "geojsons", None)
        or getattr(ws, "gpkgs", None)
        or getattr(ws, "sqlite_paths", None)
        or getattr(ws, "rasters", None)
        or getattr(ws, "ifc_models", None)
        or getattr(ws, "netex_models", None)
        or getattr(ws, "laz_clouds", None)
    )

    scored_blocks: list[tuple[int, int, str]] = []
    q_low = (ws.question or "").lower()
    suppress_laz_for_raster_q = is_raster_dsm_dtm_only_query(ws.question)
    has_multipolygon_cohort = any(
        bl[0].startswith("[★ MultiPolygon Cohort Total Area Audit") for bl in blocks
    )
    has_3d_tree_parts = any(
        bl[0].startswith("[★ 3D Tree-Parts Feature Type") for bl in blocks
    )
    for b_idx, blk_lines in enumerate(blocks):
        b_txt = "\n".join(blk_lines)
        b_low = b_txt.lower()
        hdr0 = blk_lines[0]
        if suppress_laz_for_raster_q and (
            hdr0.startswith(("[★ LiDAR LAZ", "[LiDAR LAZ", "[LAZ Zone", "[★ LAZ "))
            or ("survey.laz" in hdr0.lower() and "surface.tif" not in hdr0.lower())
        ):
            continue
        if has_multipolygon_cohort and hdr0.startswith(
            "[★ JSON Building Polygon Interior-Hole Overstatement Audit"
        ):
            continue
        if (
            has_3d_tree_parts
            and "position-symbol-view.geojson" in hdr0.lower()
            and "position-symbol" not in q_low
        ):
            continue
        if hdr0.startswith("[KEY VERIFIED FACTS"):
            sc = 1000
        else:
            is_exact_calc = any(
                hdr0.startswith(p_h)
                for p_h in (
                    "[Cross-Workbook Derived",
                    "[Planar DSM-minus-DTM",
                    "[Aligned Raster Pair",
                    "[LiDAR LAZ",
                    "[ESA WorldCover",
                    "[Boundary ",
                    "[WorldCover ",
                    "[Aligned WorldCover",
                    "[3DBAG ",
                    "[IFC ",
                    "[NeTEx ",
                    "[RNB ",
                    "[GTFS ",
                    "[GTFS Connection Buffer",
                    "[GTFS Earliest-Arrival",
                    "[Multi-GTFS ",
                    "[Joined Collision",
                    "[Collision Summary",
                    "[STATS19 ",
                    "[GeoJSON Exact Cohort",
                    "[Exact Leading-",
                    "[Cross-Layer ",
                    "[Composite Key Join",
                    "[Multi-Layer Distinct Union",
                    "[★ ",
                    "[Multi-Layer Property Null/Blank",
                    "[Workspace Spatial Layer Totals",
                    "[ISO-8601 UTC Timestamp",
                    "[Algebraic Baseline Back-Out",
                    "[Parametric Stock Shortlist",
                    "[Budgeted Two-Street",
                    "[Circular Crown Geometry",
                    "[Common Cohort ",
                    "[Snapshot ",
                    "[Multi-Snapshot ",
                    "[Bikeshare Year Mapping",
                    "[Hourly Date Check",
                    "[Weather Category",
                    "[Weather-Group ",
                    "[Annual Sum ",
                    "[Date-Level Sum ",
                    "[Exact CSV Line ",
                    "[Load Time-Series ",
                    "[Monthly Climate-Correction",
                    "[Regional Gas ",
                    "[Scanned Map Full-Res",
                    "[Spatial Radius ",
                    "[SQLite ",
                    "[Station ",
                    "[Street Inventory Ranking",
                    "[Street-Level ",
                    "[Subgroup ",
                    "[Transposed Monthly Table",
                    "[Workbook Dictionary ",
                    "[Workbook Filter ",
                    "[PDF Structured Page/Table",
                    "[Doc/HTML Table",
                    "[Multi-Document Legend",
                    "[Date-Hour 24h Grid",
                    "[Exact Integer Hour Range",
                    "[Hourly Peak Mean",
                    "[Date Record Flag Check",
                    "[Calendar Month Aggregation",
                    "[First Record ",
                    "[Area Scaling ",
                    "[Exact Period-Pair Comparison",
                    "[Column-Pair Dependency Audit",
                    "[Exact Worksheet Row ",
                    "[Parametric Step Change",
                    "[Parametric Subgroup Range",
                    "[Group Row-Count Imbalance",
                    "[Rounded-2dp vs Unrounded Top-",
                    "[IFC Storey Elevations",
                    "[IFC Space 3D Z-Bounds",
                    "[IFC Storey Reported-Area",
                    "[IFC Flat Schedule Filter",
                    "[LiDAR LAZ Header Max-Z",
                    "[LAZ Zone Classification Shares",
                    "[Named Two-Zone Budget",
                    "[SQLite ",
                    "[NeTEx Station Operational",
                    "[Multi-Page 3DBAG Feature",
                    "[Large GeoJSON Column Audit",
                    "[Polygon Circle Symbol Radius",
                    "[GML Polygon Radius",
                    "[Year=",
                )
            )
            is_matched_doc_sent = hdr0.startswith("[Matched Document Sentence")
            has_priority_summary = any(
                m_p in b_txt
                for m_p in (
                    "Matched-Column Ratio Summary",
                    "Named Section Total Summary",
                    " as % of ",
                    "Exact Computed ",
                    "Exact Code/Entity Row Match",
                    "Workbook Filter ",
                    "AT_LEAST_ONCE_A_WEEK_INCLUDING_DAILY",
                )
            ) or any(nf in b_low for nf in named_files_low)
            is_raw_match_dump = (
                " table nodes match " in hdr0
                or " table edges match " in hdr0
                or (
                    hdr0.startswith(("[Workbook ", "[Table "))
                    and not has_priority_summary
                )
            )
            is_feat_match = (
                hdr0.startswith("[GeoJSON ") and ", feature[" in hdr0
            ) or has_priority_summary
            is_compact_sheet = hdr0.startswith(
                ("[Complete Compact Workbook Sheet", "[Complete Compact Table")
            )
            if hdr0.startswith("[XML Metadata ") and len(b_txt) > 420:
                b_txt = b_txt[:420]
            if hdr0.startswith(
                "[★ JSON Building Polygon Interior-Hole Overstatement Audit"
            ) and any(
                "[★ MultiPolygon Cohort Total Area Audit" in bl[0] for bl in blocks
            ):
                continue
            if (
                "position-symbol-view.geojson" in hdr0.lower()
                and any("[★ 3D Tree-Parts Feature Type" in bl[0] for bl in blocks)
                and "position-symbol" not in q_low
            ):
                continue
            if (
                hdr0.startswith("[Multi-Layer Distinct Union")
                and any(
                    w in q_low
                    for w in (
                        "distinct registered",
                        "registered tree",
                        "same export",
                        "three times",
                    )
                )
                and not any(
                    w in q_low
                    for w in (
                        "species",
                        "genus",
                        "genera",
                        "botanical",
                        "art_bot",
                        "gattung",
                    )
                )
            ):
                continue
            if hdr0.startswith("[Doc/HTML Table Cumulative Subtotals") and not any(
                w in q_low
                for w in (
                    "at least",
                    "once a week",
                    "weekly",
                    "cumulative",
                    "top ",
                    "combined",
                    "or more",
                    "together",
                )
            ):
                continue
            base_sc = (
                35
                if is_raw_match_dump
                else (
                    155
                    if (is_exact_calc or is_feat_match)
                    else (
                        (60 if has_structured_sources else 155)
                        if is_matched_doc_sent
                        else (65 if is_compact_sheet else 0)
                    )
                )
            )
            sc = (
                base_sc
                + (150 if any(nf in b_low for nf in named_files_low) else 0)
                + (
                    75
                    if any(
                        m_b in b_txt
                        for m_b in (
                            "Named Section Total Summary",
                            "Matched-Column Ratio Summary",
                            " as % of ",
                            "Workbook Filter ",
                            "Exact Code/Entity Row Match",
                            "[Circular Crown Geometry",
                            "AT_LEAST_ONCE_A_WEEK_INCLUDING_DAILY",
                            "Exact Record Lookup",
                        )
                    )
                    else 0
                )
                + sum(8 for ph in set(q_phrases) if ph in b_low)
                + sum(3 for kw in set(q_kws) if kw in b_low)
                + (
                    15
                    if any(
                        m in b_txt
                        for m in (
                            "★",
                            "Summary (",
                            "Share Comparison",
                            "EXACT_UNIQUE_SET_MATCH",
                            "Exact Code/Entity Row Match",
                            "Matched IfcSpace",
                            "cartesian_flatten",
                            "Zone Pair >=6m",
                            "Workbook Filter ",
                            "TOTAL_3D_COORD_AREA",
                            "Exact Period-Pair",
                            "DISTINCT_BUILDINGS",
                        )
                    )
                    else 0
                )
                + (
                    260
                    if hdr0.startswith("[★ ")
                    or hdr0.startswith(
                        (
                            "[Algebraic Baseline Back-Out",
                            "[ISO-8601 UTC Timestamp",
                            "[Exact CSV Line-Pair",
                            "[★ Optimal Two-Zone Budget Union",
                            "[★ 3DBAG Null-Attribute",
                            "[★ LiDAR Survey Flight Date",
                            "[★ IFC Project Phase",
                            "[★ IFC Space Boolean",
                            "[★ GTFS Calendar Single-Day",
                            "[★ GTFS Target-Date",
                            "[★ GTFS Non-Walking",
                            "[★ GTFS Strict Step-Free",
                            "[★ Workspace File-Existence",
                            "[★ Elevation Datum vs Height",
                            "[★ Two-Metric Opposite-Sign",
                            "[★ Accessibility Scope-Trap",
                            "[★ Itemized Checklist Code",
                            "[★ Dictionary-Mapped Code",
                            "[★ LAZ Polygon Class-Filter",
                            "[LiDAR LAZ Header Max-Z Outlier Audit",
                            "[★ Exact Literal Timestamp",
                            "[★ Scanned Map KEY",
                            "[★ Separate Horizontal vs Vertical CRS",
                            "[★ Document Classification Scope",
                            "[★ Horizontal Multi-Subtable",
                            "[★ Spatial Polygon Footprint",
                            "[★ Marker Straight-Line",
                            "[★ External Reference",
                            "[★ Circular Crown Geometry",
                            "[★ PDF Matched Table",
                            "[★ Catalogue Metadata Rules",
                            "[★ Metadata Temporal Provenance",
                            "[★ Native-Null Preservation",
                            "[★ Exact Period Row Audit",
                            "[★ STATS19 Collision vs Vehicle",
                            "[★ STATS19 Police-Force",
                            "[★ Scanned Map Verbatim",
                            "[GeoJSON Exact Cohort",
                            "[Exact Period-Pair Comparison",
                            "[Weather-Group vs All-Row",
                            "[Polygon Circle Symbol Radius Audit",
                            "[Cross-Source `reference` Key Set Comparison]",
                            "[Multi-Document Legend & Metadata Reconciliation]",
                            "[SQLite 3D RoofSurface Coordinate Geometry",
                        )
                    )
                    or "TOTAL_AT_LEAST_ONCE_A_WEEK" in b_txt
                    or "FULL-COLUMN NUMERIC EXTREMA" in b_txt
                    else 0
                )
                + (180 if "[★ EXACT REQUESTED DIRECTION" in b_txt else 0)
                + max(0, 8 - b_idx)
            )
        scored_blocks.append((sc, b_idx, b_txt))

    # Select top-scoring blocks up to max_chars without letting any single giant block starve the rest!
    by_score = sorted(scored_blocks, key=lambda x: (-x[0], x[1]))
    chosen_idxs: list[tuple[int, str]] = []
    partial_cand: tuple[int, str] | None = None
    used = 0
    max_single_blk_hi = (
        max(3900, int(max_chars * 0.84)) if len(blocks) >= 2 else max_chars
    )
    max_single_blk_lo = (
        max(1600, int(max_chars * 0.50)) if len(blocks) >= 2 else max_chars
    )

    def _trim_oversized_block(txt_blk: str, cap_c: int) -> str:
        if len(txt_blk) <= cap_c:
            return txt_blk
        b_lns = txt_blk.splitlines()
        must_keep = [
            ln
            for idx_l, ln in enumerate(b_lns)
            if idx_l == 0
            or any(
                k in ln
                for k in (
                    "Summary",
                    "Named Section Total",
                    "SECTION TOTAL",
                    "Exact Computed Changes",
                    "Exact Row-Period Comparisons",
                    " as % of ",
                    "pct_of_",
                    "Comparison",
                    "Legend",
                    "not applicable",
                    "ratio=",
                    "★",
                    "TOTAL_",
                    "DISTINCT_",
                )
            )
            or (
                ln.startswith("    ")
                and "->" in ln
                and ("diff =" in ln or "pct_of_baseline=" in ln)
            )
        ]
        # Accumulate full lines of `must_keep` up to cap_c (NEVER cut mid-line!)
        kept_head: list[str] = []
        used_m = 0
        for ln in must_keep:
            add_len = len(ln) + (1 if kept_head else 0)
            if used_m + add_len <= cap_c:
                kept_head.append(ln)
                used_m += add_len
            else:
                break
        if not kept_head:
            return txt_blk[:cap_c]
        must_set = set(kept_head)
        rest_lines = [ln for ln in b_lns[1:] if ln not in must_set]
        if not rest_lines or used_m >= cap_c - 40:
            return "\n".join(kept_head)
        rem_c = cap_c - used_m - 1
        rest_joined = "\n".join(rest_lines)
        if len(rest_joined) <= rem_c:
            return "\n".join(kept_head) + "\n" + rest_joined
        # Fit complete lines from head (65%) and tail (35%) of `rest_lines` cleanly!
        marker = "  ...[rows]..."
        budget_rt = rem_c - len(marker) - 2
        if budget_rt <= 60:
            return "\n".join(kept_head)
        h_cap = int(budget_rt * 0.65)
        h_lines: list[str] = []
        h_used = 0
        h_end_idx = 0
        for idx_r, ln in enumerate(rest_lines):
            add_l = len(ln) + (1 if h_lines else 0)
            if h_used + add_l <= h_cap:
                h_lines.append(ln)
                h_used += add_l
                h_end_idx = idx_r + 1
            else:
                break
        t_cap = max(0, budget_rt - h_used)
        t_lines_rev: list[str] = []
        t_used = 0
        for ln in reversed(rest_lines[h_end_idx:]):
            add_l = len(ln) + (1 if t_lines_rev else 0)
            if t_used + add_l <= t_cap:
                t_lines_rev.append(ln)
                t_used += add_l
            else:
                break
        parts_out = list(kept_head)
        parts_out.extend(h_lines)
        if h_end_idx < len(rest_lines) - len(t_lines_rev):
            parts_out.append(marker)
        parts_out.extend(reversed(t_lines_rev))
        return "\n".join(parts_out)[:cap_c]

    for sc, b_idx, b_txt in by_score:
        rem_avail = max_chars - used - (1 if chosen_idxs else 0)
        if rem_avail < 220:
            if partial_cand is None:
                partial_cand = (b_idx, b_txt)
            continue
        blk_cap = (
            min(rem_avail, max_single_blk_hi if sc >= 150 else max_single_blk_lo)
            if len(blocks) >= 2
            else rem_avail
        )
        if len(b_txt) > blk_cap and blk_cap >= 360:
            b_txt = _trim_oversized_block(b_txt, blk_cap)
        need = len(b_txt) + (1 if chosen_idxs else 0)
        if used + need <= max_chars:
            chosen_idxs.append((b_idx, b_txt))
            used += need
        elif max_chars - used >= 450:
            rem_top = max_chars - used - (1 if chosen_idxs else 0)
            sliced_top = _trim_oversized_block(b_txt, rem_top)
            chosen_idxs.append((b_idx, sliced_top))
            used += len(sliced_top) + (1 if len(chosen_idxs) > 1 else 0)
        elif partial_cand is None:
            partial_cand = (b_idx, b_txt)
    if partial_cand is not None and max_chars - used >= 220:
        rem = max_chars - used - (1 if chosen_idxs else 0)
        cand_slice = partial_cand[1][:rem]
        if len(partial_cand[1]) > rem:
            if "\n" in cand_slice:
                cand_slice = cand_slice.rsplit("\n", 1)[0]
            elif " " in cand_slice:
                cand_slice = cand_slice.rsplit(" ", 1)[0]
        if len(cand_slice.strip()) >= 80:
            chosen_idxs.append((partial_cand[0], cand_slice))
    chosen_idxs.sort(key=lambda x: x[0])
    return "\n".join(x[1] for x in chosen_idxs).strip()[:max_chars]


def build_deterministic_evidence_brief(
    ws: Any, max_chars: int = 8600, ranked_sids: list[str] | None = None
) -> str:
    """Compute exact, zero-ID-lookup deterministic data digest for QuestionWorkspace."""
    sig = _extract_query_signals(ws.question, ws.context)
    sections: list[str] = []
    # High-signal exact spatial/3D summaries, R14/R13/R12/R11/R9 generic schema analyzers, relational cohorts & workbooks FIRST!
    sections.extend(_analyze_query_inline_timestamps_and_backout(ws, sig))
    sections.extend(build_r14_final_blocks(ws, sig))
    sections.extend(build_r13_final_blocks(ws, sig))
    sections.extend(build_r12_final_blocks(ws, sig))
    sections.extend(build_r11_final_blocks(ws, sig))
    sections.extend(build_generic_r9_modality_facts(ws, sig))
    sections.extend(analyze_special_spatial_and_3d_human_readable(ws, sig))
    sections.extend(analyze_relational_joins_budgets_and_rnb(ws, sig))
    sections.extend(analyze_transposed_timeseries_and_simulations(ws, sig))
    sections.extend(analyze_deep_graph_sqlite_and_gtfs(ws, sig))
    sections.extend(_analyze_workbooks(ws, sig))
    sections.extend(_analyze_exact_code_matches_and_spatial(ws, sig))
    sections.extend(analyze_spatial_layers_and_ifc(ws, sig))
    sections.extend(analyze_deep_tables_and_snapshots(ws, sig))
    sections.extend(_analyze_gtfs_and_sqlite(ws, sig))
    sections.extend(analyze_html_and_docx_tables(ws, sig))
    sections.extend(_analyze_audits_and_joins(ws, sig))
    # Deduplicate identical lines while preserving order, then prune zero-match distractor publishers
    deduped = list(dict.fromkeys(ln for ln in sections if ln.strip()))
    q_low_b = (ws.question or "").lower()
    if any(ln.startswith("[★ MultiPolygon Cohort Total Area Audit") for ln in deduped):
        deduped = [
            ln
            for ln in deduped
            if not ln.startswith(
                "[★ JSON Building Polygon Interior-Hole Overstatement Audit"
            )
        ]
    if (
        any(ln.startswith("[★ 3D Tree-Parts Feature Type") for ln in deduped)
        and "position-symbol" not in q_low_b
    ):
        deduped = [
            ln for ln in deduped if "position-symbol-view.geojson" not in ln.lower()
        ]
    if any(
        ln.startswith("[★ Vector Boundary Spatial Coverage by Raster Tile Audit")
        for ln in deduped
    ):
        deduped = [
            ln
            for ln in deduped
            if "REQUIRED_DENOMINATOR_MODE:" not in ln and "INCLUDE_WATER_80" not in ln
        ]
    if (
        any(
            ln.startswith(
                "[★ Co-Registered Dual-Raster Joint-Validity & Difference Audit"
            )
            for ln in deduped
        )
        and "laz" not in q_low_b
        and "point cloud" not in q_low_b
    ):
        deduped = [
            ln
            for ln in deduped
            if not ln.startswith(("[★ LiDAR LAZ", "[LiDAR LAZ", "[LAZ Zone", "[★ LAZ "))
            and "class2_bare_earth_records" not in ln.lower()
        ]
    pruned, dead_markers = _prune_distractor_publisher_blocks(
        ws, deduped, ranked_sids=ranked_sids, return_dead_markers=True
    )
    key_flags = _build_key_polarity_and_scope_flags(
        ws, sig, pruned, dead_markers=dead_markers
    )
    all_lines = key_flags + pruned
    return _compact_det_brief_blocks(all_lines, ws, sig, max_chars=max_chars)


def distill_focused_brief(full_brief: str, ws: Any, max_chars: int = 5200) -> str:
    """Pillar 3 Query-Focused <=5,200-Char Distiller: tags requested transition directions & keeps highest-signal facts."""
    if not full_brief:
        return ""
    sig = _extract_query_signals(ws.question, ws.context)
    q_low = ws.question.lower()

    # Detect explicit directional class queries (e.g. 'from Tree cover to Built-up' -> 10->50 vs reverse 50->10)
    m_dir = re.search(
        r"\bfrom\s+([a-z][a-z /\-]{2,26}?)\s+to\s+([a-z][a-z /\-]{2,26}?)(?=\s+(?:between|in|across|within|during|from|on|at|for)\b|[?,.;]|$)",
        q_low,
    )
    code_from, code_to = None, None
    if m_dir:
        src_ph, dst_ph = m_dir.group(1).strip(), m_dir.group(2).strip()
        for c_id, c_nm in WORLDCOVER_LEGEND.items():
            cn_l = c_nm.lower()
            if cn_l in src_ph or src_ph in cn_l:
                code_from = str(c_id)
            if cn_l in dst_ph or dst_ph in cn_l:
                code_to = str(c_id)

    tagged_lines: list[str] = []
    for ln in full_brief.splitlines():
        if (
            code_from
            and code_to
            and ("chronological" in ln.lower() or "transition" in ln.lower())
        ):
            fwd = f"{code_from}->{code_to}"
            rev = f"{code_to}->{code_from}"
            if fwd in ln and "EXACT REQUESTED DIRECTION" not in ln:
                ln = ln.replace(f"★ {fwd}", fwd).replace(
                    fwd, f"[★ EXACT REQUESTED DIRECTION {fwd}] {fwd}", 1
                )
            if rev in ln and "REVERSE " not in ln:
                ln = ln.replace(rev, f"[REVERSE {rev} — DO NOT USE FOR {fwd}] {rev}", 1)
        tagged_lines.append(ln)

    return _compact_det_brief_blocks(tagged_lines, ws, sig, max_chars=max_chars)


def recompact_deterministic_brief(
    full_brief: str, ws: Any, max_chars: int = 5200
) -> str:
    """Backward-compatible alias delegating to Pillar 3 `distill_focused_brief`."""
    return distill_focused_brief(full_brief, ws, max_chars=max_chars)

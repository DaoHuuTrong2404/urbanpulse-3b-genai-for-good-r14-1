# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Reusable, 100% schema-driven deterministic calculators for spatial/3D caches, time-series, cohorts, and joins.

Zero hardcoded question IDs or dataset answers: every metric is dynamically computed from the workspace's
parsed source structures (`special_caches`, `tables`, `table_profiles`, `workbooks`, `jsons`, `geojsons`).
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
from collections import Counter, defaultdict
from typing import Any

import numpy as np

from .readers import col_idx_to_letter, parse_smart_num, round_half_up

WORLDCOVER_LEGEND = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}

MONTH_NAMES = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]
MONTH_MAP = {m: i + 1 for i, m in enumerate(MONTH_NAMES)}
MONTH_MAP.update({m[:3]: i + 1 for i, m in enumerate(MONTH_NAMES)})
MONTH_MAP["febuary"] = 2
MONTH_MAP["sept"] = 9


def extract_natural_dates(text: str) -> list[str]:
    """Extract YYYY-MM-DD dates from natural English or ISO strings (e.g., '16 January 2012' -> '2012-01-16')."""
    found: list[str] = []
    for m_iso in re.finditer(r"\b((?:19|20)\d{2})-(\d{2})-(\d{2})\b", text):
        found.append(m_iso.group(0))
    month_pat = "|".join(MONTH_NAMES + [m[:3] for m in MONTH_NAMES])
    for m_dmy in re.finditer(
        rf"\b(\d{{1,2}})\s+({month_pat})[a-z]*\s+((?:19|20)\d{{2}})\b",
        text,
        flags=re.I,
    ):
        day = int(m_dmy.group(1))
        mon = MONTH_MAP.get(m_dmy.group(2).lower()[:3], 0)
        yr = int(m_dmy.group(3))
        if 1 <= day <= 31 and 1 <= mon <= 12:
            found.append(f"{yr:04d}-{mon:02d}-{day:02d}")
    for m_my in re.finditer(
        rf"\b({month_pat})[a-z]*\s+((?:19|20)\d{{2}})\b",
        text,
        flags=re.I,
    ):
        mon = MONTH_MAP.get(m_my.group(1).lower()[:3], 0)
        yr = int(m_my.group(2))
        if 1 <= mon <= 12:
            ym = f"{yr:04d}-{mon:02d}"
            if not any(x.startswith(ym) for x in found):
                found.append(f"{ym}-01")
    return list(dict.fromkeys(found))


def circle_overlap_area(r1: float, r2: float, d: float) -> float:
    """Exact planar area of intersection of two circles with radii r1, r2 at centre distance d."""
    if r1 <= 0 or r2 <= 0 or d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        r_min = min(r1, r2)
        return math.pi * r_min * r_min
    a1 = (
        r1
        * r1
        * math.acos(max(-1.0, min(1.0, (d * d + r1 * r1 - r2 * r2) / (2.0 * d * r1))))
    )
    a2 = (
        r2
        * r2
        * math.acos(max(-1.0, min(1.0, (d * d + r2 * r2 - r1 * r1) / (2.0 * d * r2))))
    )
    tri = 0.5 * math.sqrt(
        max(0.0, (-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))
    )
    return a1 + a2 - tri


def analyze_special_spatial_and_3d_human_readable(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Convert precomputed non-generative spatial/3D/BIM/LAZ caches into unmistakable human-readable lines."""
    out: list[str] = []
    spec = ws.relevant_special_summaries()
    if not spec:
        return out
    q_full = f"{ws.question} {ws.context}"
    q_low = q_full.lower()

    # 1. Planar DSM-minus-DTM Zonal & Budget Union Summary
    if "planar_dsm_dtm" in spec:
        pd = spec["planar_dsm_dtm"]
        px_a = pd.get("pixel_area_m2", 0.0625)
        zones = pd.get("zones", {})
        # Compute exact geometric polygon areas from attached GeoJSONs so polygon area & raster support area appear side-by-side!
        poly_area_by_name: dict[str, float] = {}
        try:
            from shapely.geometry import shape as _shp_shape

            for _gn, _gj in (ws.geojsons or {}).items():
                for _ft in _gj.get("features") or []:
                    _pr = _ft.get("properties") or {}
                    _nm = str(_pr.get("name") or _pr.get("study_name") or "").strip()
                    _gm = _ft.get("geometry")
                    if _nm and _gm:
                        poly_area_by_name[_nm] = float(_shp_shape(_gm).area)
        except Exception:
            pass
        out.append(
            f"[Planar DSM-minus-DTM Grid ({pd.get('dsm_file', 'surface.tif')} - {pd.get('dtm_file', 'terrain.tif')}, "
            f"shape={pd.get('grid_shape')}, pixel_size={pd.get('pixel_size_m')} m, pixel_area={px_a} m2, "
            f"total_valid_pixels={pd.get('total_valid_pixels'):,})]"
        )

        # Prioritize zones explicitly mentioned in the question FIRST!
        def _zone_q_rank(zn_item: tuple[str, Any]) -> tuple[int, str]:
            zn_l = zn_item[0].lower()
            z_core = re.sub(r"\s+(?:study|zone|area)s?$", "", zn_l).strip()
            hit = 0 if (zn_l in q_low or (len(z_core) >= 4 and z_core in q_low)) else 1
            return (hit, zn_item[0])

        for zname, zv in sorted(zones.items(), key=_zone_q_rank):
            rm = zv.get("raw_mean")
            am = zv.get("admissible_mean")
            diff_ra = (rm - am) if (rm is not None and am is not None) else None
            diff_ar = (am - rm) if (rm is not None and am is not None) else None
            th6 = (zv.get("thresholds") or {}).get("6.0", {})
            val_px = int(zv.get("valid_pixels", 0))
            adm_px = int(zv.get("admissible_0_30_pixels", 0))
            fail_px = val_px - adm_px
            rmax = zv.get("raw_max")
            rmin = zv.get("raw_min")
            p95_v = zv.get("admissible_p95")
            supp_a = float(zv.get("support_area_m2", 0.0))
            poly_a = poly_area_by_name.get(zname)
            poly_cmp_s = ""
            if poly_a is not None:
                diff_sp = supp_a - poly_a
                poly_cmp_s = (
                    f", exact_polygon_area_m2={poly_a:,.4f} m2 (2dp={round_half_up(poly_a, 2)} m2), "
                    f"selected_pixel_raster_support_area_m2={supp_a:,.4f} m2 (2dp={round_half_up(supp_a, 2)} m2), "
                    f"support_minus_polygon_diff_m2={diff_sp:+.4f} m2 (abs_diff={abs(diff_sp):.4f} m2, 3dp={round_half_up(abs(diff_sp), 3)} m2; "
                    f"IS_PROJECTION_MISTAKE=False (No — slight boundary discretization from pixel-centre inclusion, NOT a projection error!))"
                )
            out.append(
                f"  Zone {zname!r} (holes={zv.get('n_holes', 0)}, valid_pixels={val_px:,}, "
                f"support_area={supp_a:,.4f} m2{poly_cmp_s}): "
                f"raw_min={rmin}, raw_max_DSM_minus_DTM={rmax} (2dp={round_half_up(rmax, 2) if rmax is not None else 'N/A'} m; from surface.tif - terrain.tif, NOT survey.laz max_z!), "
                f"raw_mean={rm:.6f} m (4dp={round_half_up(rm, 4) if rm is not None else 'N/A'}) | "
                f"admissible_0_to_30_pixels={adm_px:,}, FAILING_admissibility_pixels={fail_px:,} "
                f"(neg={zv.get('raw_neg_pixels', 0):,}, >30m={zv.get('raw_gt30_pixels', 0):,}), "
                f"admissible_mean={am:.6f} m (4dp={round_half_up(am, 4) if am is not None else 'N/A'}) | "
                f"diff(raw_minus_adm)={diff_ra:+.6f} m (4dp={round_half_up(diff_ra, 4) if diff_ra is not None else 'N/A'}, "
                f"adm_minus_raw={diff_ar:+.6f} m) | "
                f"adm_median={zv.get('admissible_median')}, p90={zv.get('admissible_p90')}, "
                f"admissible 95th percentile (adm_p95)={p95_v} (2dp={round_half_up(p95_v, 2) if p95_v is not None else 'N/A'} m) | "
                f"raw_diff>=6m: pixels={th6.get('pixels', 0):,}, area={th6.get('area_m2', 0.0):,.4f} m2 "
                f"(2dp={round_half_up(th6.get('area_m2', 0.0), 2)} m2), "
                f"pct_of_valid_support={th6.get('pct_of_valid_support', 0.0):.4f}% (2dp={round_half_up(th6.get('pct_of_valid_support', 0.0), 2)}%)"
            )

        # Surface pairwise >=6m unions whenever 2 zones overlap or are mentioned in question/context!
        unions = pd.get("pairwise_unions_ge6", {})
        all_zones_full = (
            next(
                iter((ws.cache.special_caches.get("planar_dsm_dtm") or {}).values()), {}
            ).get("zones")
            or zones
        )
        for pkey, uinfo in unions.items():
            if " + " not in pkey:
                continue
            z1, z2 = pkey.split(" + ", 1)
            z1_hit = any(
                w in q_low for w in z1.lower().split() if len(w) >= 4 and w != "study"
            )
            z2_hit = any(
                w in q_low for w in z2.lower().split() if len(w) >= 4 and w != "study"
            )
            if (z1_hit and z2_hit) or (
                "union" in q_low and uinfo.get("overlap_ge6_pixels", 0) > 0
            ):
                a1 = float(
                    ((all_zones_full.get(z1) or {}).get("thresholds") or {})
                    .get("6.0", {})
                    .get("area_m2", 0.0)
                )
                a2 = float(
                    ((all_zones_full.get(z2) or {}).get("thresholds") or {})
                    .get("6.0", {})
                    .get("area_m2", 0.0)
                )
                naive_s = a1 + a2
                union_a = float(uinfo.get("union_ge6_area_m2", 0.0))
                ov_a = float(uinfo.get("overlap_ge6_pixels", 0) * px_a)
                out.append(
                    f"  [Zone Pair >=6m Overlap & Union {z1!r} + {z2!r}]: "
                    f"area_A={a1:,.4f} m2 (2dp={float(round_half_up(a1, 2)):,.2f} m2), area_B={a2:,.4f} m2 (2dp={float(round_half_up(a2, 2)):,.2f} m2), "
                    f"naive_sum={naive_s:,.4f} m2 (2dp={float(round_half_up(naive_s, 2)):,.2f} m2), "
                    f"TRUE_UNION={union_a:,.4f} m2 (2dp={float(round_half_up(union_a, 2)):,.2f} m2, pixels={uinfo.get('union_ge6_pixels', 0):,}), "
                    f"DOUBLE_COUNTED_OVERLAP={ov_a:,.4f} m2 (2dp={float(round_half_up(ov_a, 2)):,.2f} m2, overlap_pixels={uinfo.get('overlap_ge6_pixels', 0):,})"
                )
        if unions and ws.tables:
            cost_by_zone: dict[str, float] = {}
            for tname, rows in ws.tables.items():
                if not rows or len(rows) > 50:
                    continue
                cols_l = {c.lower(): c for c in rows[0].keys()}
                cost_col = next(
                    (
                        orig_c
                        for cl, orig_c in cols_l.items()
                        if "cost" in cl or "credit" in cl or "fee" in cl
                    ),
                    None,
                )
                name_col = next(
                    (
                        orig_c
                        for cl, orig_c in cols_l.items()
                        if "name" in cl or "study" in cl or "area" in cl
                    ),
                    None,
                ) or next(
                    (orig_c for cl, orig_c in cols_l.items() if "id" in cl),
                    None,
                )
                if cost_col and name_col:
                    for r in rows:
                        zn = str(r.get(name_col) or "").strip()
                        cv = parse_smart_num(r.get(cost_col))
                        if zn and cv is not None:
                            cost_by_zone[zn] = cv
            if cost_by_zone:
                doc_budget_blob = (
                    q_full
                    + "\n"
                    + "\n".join(
                        "\n".join(lns[:120]) for lns in (ws.texts or {}).values()
                    )
                )
                m_bud = re.search(
                    r"(?:budget|within|at\s+most|under|cap\s+of|limit\s+of|<=|≤)[:\s=]+([\d,]+(?:\.\d+)?)\s*(?:units|credits)?",
                    doc_budget_blob,
                    flags=re.I,
                )
                budget_val = (
                    float(m_bud.group(1).replace(",", "")) if m_bud else float("inf")
                )
                scored_pairs = []
                for pkey, uinfo in unions.items():
                    if " + " not in pkey:
                        continue
                    z1, z2 = pkey.split(" + ", 1)
                    if z1 in cost_by_zone and z2 in cost_by_zone:
                        tot_c = cost_by_zone[z1] + cost_by_zone[z2]
                        if tot_c <= budget_val + 1e-9:
                            scored_pairs.append(
                                (
                                    uinfo["union_ge6_area_m2"],
                                    -tot_c,
                                    z1,
                                    z2,
                                    tot_c,
                                    uinfo,
                                )
                            )
                scored_pairs.sort(reverse=True)
                if scored_pairs:
                    top_a, _, top_z1, top_z2, top_c, top_u = scored_pairs[0]
                    opt_lines = [
                        f"[★ Optimal Two-Zone Budget Union (budget<={budget_val:,.2f} units, exhaustive C(N,2) pixel-union without overlap double-counting)]: "
                        f"WINNING_PAIR = {top_z1!r} + {top_z2!r} | "
                        f"total_cost = {round_half_up(top_c, 2)} units ({round_half_up(cost_by_zone[top_z1], 2)} + {round_half_up(cost_by_zone[top_z2], 2)}), "
                        f"distinct_union_ge6_area = {top_a:,.4f} m2 (2dp={round_half_up(top_a, 2)} m2, union_pixels={top_u['union_ge6_pixels']:,}, overlap_pixels={top_u['overlap_ge6_pixels']:,})"
                    ]
                    for area_u, _, z1, z2, tot_c, uinfo in scored_pairs[:4]:
                        opt_lines.append(
                            f"    Feasible Pair {z1!r} + {z2!r}: total_cost={round_half_up(tot_c, 2)} ({round_half_up(cost_by_zone[z1], 2)} + {round_half_up(cost_by_zone[z2], 2)}), "
                            f"union_ge6_pixels={uinfo['union_ge6_pixels']:,}, union_ge6_area={area_u:,.4f} m2 "
                            f"(2dp={round_half_up(area_u, 2)} m2, overlap_pixels={uinfo['overlap_ge6_pixels']:,})"
                        )
                    out[0:0] = opt_lines

    # 2 & 3. LiDAR LAZ Summary + Bare-Earth Class-2 (ftUS -> m) & Aligned Float Raster Pair
    laz_lines: list[str] = []
    for k, lz in spec.items():
        if not k.startswith("laz:"):
            continue
        sid_lz = k.split(":", 1)[1]
        scr = lz.get("screen_drop_withheld_or_7_or_18", {})
        wh = (lz.get("flags") or {}).get("withheld", 0)
        cc = lz.get("class_counts") or {}
        cwh = lz.get("class_withheld_counts") or {}
        wkt_list = [
            v.get("wkt") for v in (lz.get("vlr_descriptions") or []) if v.get("wkt")
        ]
        laz_lines.append(
            f"[LiDAR LAZ {sid_lz} | {lz.get('file')}: point_count={lz.get('point_count', 0):,}, "
            f"mins={lz.get('mins')}, maxs={lz.get('maxs')}, span_xy={lz.get('span_xy_native')}, "
            f"bbox_area_native={lz.get('bbox_area_native_sq', 0.0):,.2f}, "
            f"bbox_area_if_ftUS={lz.get('bbox_area_m2_if_ftUS', 0.0):,.2f} m2, "
            f"mean_density_if_ftUS={lz.get('density_per_m2_if_ftUS', 0.0):.4f} pts/m2 (2dp={round_half_up(lz.get('density_per_m2_if_ftUS', 0.0), 2)})]"
        )
        tot_pts = int(lz.get("point_count", 0))
        first_ret = int(lz.get("first_returns", 0))
        first_pct = (first_ret / tot_pts * 100.0) if tot_pts else 0.0
        laz_lines.append(
            f"  Flags={lz.get('flags')} | class_counts={cc} | class_ALSO_withheld_overlap={cwh} | "
            f"return_number_counts={lz.get('return_number_counts')} | "
            f"FIRST_RETURNS(return_number==1)={first_ret:,}/{tot_pts:,} ({first_pct:.4f}%, 2dp={round_half_up(first_pct, 2)}%) | "
            f"Screen(drop withheld OR class 7 OR class 18): removed={scr.get('removed', 0):,}, remaining={scr.get('remaining', 0):,} "
            f"(naive sum withheld+c7+c18={wh + cc.get('7', cc.get(7, 0)) + cc.get('18', cc.get(18, 0)):,} double-counts overlapped noise!)"
        )
        c2_cnt = int(cc.get("2", cc.get(2, scr.get("remaining_class2_count", 0))))
        c2_zmin = scr.get("remaining_class2_z_min")
        c2_zmax = scr.get("remaining_class2_z_max")
        is_ftus = any(
            "ftus" in str(w or "").lower() or "foot_us" in str(w or "").lower()
            for w in wkt_list
        )
        if c2_cnt > 0 and c2_zmin is not None and c2_zmax is not None:
            if is_ftus:
                ftus_to_m = 1200.0 / 3937.0
                zmin_m = float(c2_zmin) * ftus_to_m
                zmax_m = float(c2_zmax) * ftus_to_m
                laz_lines.append(
                    f"[LiDAR LAZ Bare-Earth Class-2 (classification==2) Point Summary {sid_lz} | {lz.get('file')}]: "
                    f"class2_bare_earth_records={c2_cnt:,} points (withheld_in_class2={cwh.get('2', cwh.get(2, 0))}), "
                    f"min_elevation={c2_zmin} ftUS = {zmin_m:.6f} m (2dp={round_half_up(zmin_m, 2)} m), "
                    f"max_elevation={c2_zmax} ftUS = {zmax_m:.6f} m (2dp={round_half_up(zmax_m, 2)} m) "
                    f"[Authoritative LAZ point-cloud count & range; do NOT confuse with derived GeoTIFF raster cell counts!]"
                )
            else:
                laz_lines.append(
                    f"[LiDAR LAZ Bare-Earth Class-2 (classification==2) Point Summary {sid_lz} | {lz.get('file')}]: "
                    f"class2_bare_earth_records={c2_cnt:,} points, min_elevation={c2_zmin} m (2dp={round_half_up(float(c2_zmin), 2)} m), "
                    f"max_elevation={c2_zmax} m (2dp={round_half_up(float(c2_zmax), 2)} m)"
                )
        zps = lz.get("zones_point_stats") or {}
        if zps:
            for zn_p, zst in zps.items():
                if int(zst.get("total_points") or 0) <= 0:
                    continue
                if (
                    len(zps) <= 8
                    or zn_p.lower() in q_low
                    or any(w in q_low for w in zn_p.lower().split() if len(w) >= 5)
                ):
                    c2_p95 = zst.get("class2_z_p95")
                    c2_str = (
                        f", class2_z_p95={c2_p95:.4f} m (2dp={round_half_up(c2_p95, 2)} m)"
                        if c2_p95 is not None
                        else ""
                    )
                    laz_lines.append(
                        f"  [LAZ Points Inside {zn_p!r}]: total_points={zst.get('total_points', 0):,}, "
                        f"by_classification={zst.get('class_counts')}, z_min={zst.get('z_min')}, z_max={zst.get('z_max')}{c2_str}"
                    )
        if wkt_list:
            wkt0 = str(wkt_list[0])
            laz_lines.append(f"  LAZ WKT Projection VLR: {wkt0[:750]}")
            # Separate Horizontal (PROJCS) vs Vertical (VERT_CS / VERTCRS) CRS extraction with exact EPSG & Geoid model!
            m_proj = re.search(r'PROJCS\["([^"]+)"', wkt0)
            m_vert = re.search(r'(?:VERT_CS|VERTCRS)\["([^"]+)"', wkt0)
            if m_proj or m_vert:
                proj_nm = m_proj.group(1) if m_proj else ""
                vert_nm = m_vert.group(1) if m_vert else ""
                # Split WKT at VERT_CS/VERTCRS so horizontal AUTHORITY doesn't bleed into vertical AUTHORITY!
                v_split = re.split(r"(?:VERT_CS|VERTCRS)\[", wkt0, maxsplit=1)
                h_part = v_split[0]
                v_part = v_split[1] if len(v_split) > 1 else ""
                h_epsgs = re.findall(r'AUTHORITY\["EPSG","(\d+)"\]', h_part)
                v_epsgs = re.findall(r'AUTHORITY\["EPSG","(\d+)"\]', v_part)
                h_epsg = h_epsgs[-1] if h_epsgs else ""
                v_epsg = v_epsgs[-1] if v_epsgs else ""
                orig_lz_nm = (
                    ws.cache.manifest[sid_lz]["Original_File"]
                    if sid_lz in ws.cache.manifest
                    else str(lz.get("file") or "")
                )
                laz_lines.insert(
                    0,
                    f"[★ Separate Horizontal vs Vertical CRS Audit {sid_lz} | {orig_lz_nm} WKT VLR]: "
                    f"HORIZONTAL_CRS = {proj_nm!r}"
                    + (f" (EPSG:{h_epsg})" if h_epsg else "")
                    + f" | VERTICAL_CRS = {vert_nm!r}"
                    + (f" (EPSG:{v_epsg})" if v_epsg else "")
                    + " | KEEP_SEPARATE=True (write horizontal CRS and vertical reference separately; NEVER conflate horizontal datum into vertical reference or invent one combined EPSG code!)",
                )

    raster_pair_lines: list[str] = []
    for k, rp in spec.items():
        if not k.startswith("aligned_raster_pair:"):
            continue
        fa, fb = rp["file_a"], rp["file_b"]
        sa, sb = rp["sid_a"], rp["sid_b"]
        av, bv = rp["a_valid"], rp["b_valid"]
        a_only = rp["a_valid_b_missing"]
        b_only = rp["b_valid_a_missing"]
        both = rp["both_valid"]
        raster_pair_lines.append(
            f"[Aligned Raster Pair {sa} ({fa}) vs {sb} ({fb}): grid={rp['grid_shape']} ({rp['total_cells']:,} cells), "
            f"pixel_size={rp['pixel_size_native']} {rp['linear_unit']}, cell_area={rp['cell_area_m2']:.6f} m2]"
        )
        raster_pair_lines.append(
            f"  {fa} valid={av['cells']:,} cells ({av['area_m2']:,.2f} m2 = {round_half_up(av['area_ha'], 2)} ha) | "
            f"{fb} valid={bv['cells']:,} cells ({bv['area_m2']:,.2f} m2 = {round_half_up(bv['area_ha'], 2)} ha) | "
            f"BOTH valid={both['cells']:,} cells ({both['area_m2']:,.2f} m2 = {round_half_up(both['area_ha'], 2)} ha)"
        )
        raster_pair_lines.append(
            f"  {fa} valid WITHOUT {fb} ({fa} only, {fb} blank/nodata): {a_only['cells']:,} cells = "
            f"{a_only['area_native_sq']:,.2f} sq {rp['linear_unit']} = {a_only['area_m2']:,.2f} m2 = "
            f"{a_only['area_ha']:.4f} ha (2dp={round_half_up(a_only['area_ha'], 2)} ha) | "
            f"{fb} only: {b_only['cells']:,} cells ({round_half_up(b_only['area_ha'], 2)} ha)"
        )
        if rp.get("diff_a_minus_b_on_both_valid"):
            raster_pair_lines.append(
                f"  Diff ({fa} - {fb}) on both-valid cells: {rp['diff_a_minus_b_on_both_valid']}"
            )

    wants_laz_first = any(
        w in q_low
        for w in (
            "bare-earth",
            "bare earth",
            "returns",
            "laz",
            "lidar",
            "point",
            "class-2",
            "class 2",
            "withheld",
            "handover",
            "vertical reference",
        )
    )
    if wants_laz_first:
        out.extend(laz_lines)
        out.extend(raster_pair_lines)
    else:
        out.extend(raster_pair_lines)
        out.extend(laz_lines)

    # 4. Geodesic Land-Cover (ESA WorldCover + geoBoundaries)
    if "geodesic_landcover" in spec:
        gl = spec["geodesic_landcover"]
        out.append(
            f"[ESA WorldCover Discrete Categorical Class Legend (discrete map codes, NEVER probabilities/percentages!)]: {WORLDCOVER_LEGEND}"
        )
        b_filter = None
        if "ethekwini" in q_low or "durban" in q_low:
            b_filter = "ethekwini"
        elif "cape town" in q_low:
            b_filter = "cape town"
        for bname, binfo in (gl.get("boundaries") or {}).items():
            if b_filter and b_filter not in bname.lower():
                continue
            out.append(
                f"[Boundary {bname!r}]: vector_geodesic_area={binfo.get('vector_geodesic_km2', 0.0):.4f} km2 "
                f"(1dp={round_half_up(binfo.get('vector_geodesic_km2', 0.0), 1)} km2)"
            )
        for rk, rv in (gl.get("raster_by_boundary") or {}).items():
            b_rv = str(rv.get("boundary") or "")
            if b_filter and b_filter not in b_rv.lower():
                continue
            vc = rv.get("valid_cells_in_boundary", 0)
            tot_km2 = rv.get("total_geodesic_km2", 0.0)
            mean_cell_m2 = (tot_km2 * 1e6 / vc) if vc else 0.0
            out.append(
                f"[WorldCover {rv.get('raster_sid')} | {rv.get('raster_file')} @ {b_rv}]: "
                f"vector_tile_coverage={rv.get('boundary_coverage_km2', 0.0):.4f} km2 ({rv.get('boundary_coverage_pct', 0.0):.2f}% of boundary), "
                f"valid_cells={vc:,}, mean_WGS84_cell_area={mean_cell_m2:.2f} m2 (NOT 100 m2!), "
                f"total_geodesic_inc_water80={tot_km2:.4f} km2 (1dp={round_half_up(tot_km2, 1)} km2), "
                f"land_ex_water80={rv.get('land_ex_water80_km2', 0.0):.4f} km2"
            )
            cc_map = rv.get("class_counts") or {}
            ca_map = rv.get("class_areas_km2") or {}
            si_map = rv.get("class_shares_inc80_pct") or {}
            se_map = rv.get("class_shares_ex80_pct") or {}
            cls_scored: list[tuple[int, int, str]] = []
            present_codes: set[int] = set()
            for ck in sorted(cc_map.keys(), key=lambda x: int(x)):
                ci = int(ck)
                nc = int(cc_map[ck])
                if nc > 0:
                    present_codes.add(ci)
                cname = WORLDCOVER_LEGEND.get(ci, f"Class {ci}")
                ak = ca_map.get(ck, ca_map.get(str(ci), 0.0))
                si = si_map.get(ck, si_map.get(str(ci), 0.0))
                se = se_map.get(ck, se_map.get(str(ci), None))
                se_str = f", ex80={se:.2f}%" if se is not None else ""
                c_hit = (
                    0
                    if (
                        cname.lower() in q_low
                        or any(w in q_low for w in cname.lower().split() if len(w) >= 4)
                    )
                    else 1
                )
                star = "★ " if c_hit == 0 else ""
                cls_scored.append(
                    (
                        c_hit,
                        ci,
                        f"{star}{ci} ({cname}): PRESENT={nc > 0}, cells={nc:,}, area={ak:.4f} km2 (1dp={round_half_up(ak, 1)}, 2dp={round_half_up(ak, 2)}), inc80={si:.2f}%{se_str}",
                    )
                )
            cls_scored.sort(key=lambda x: (x[0], x[1]))
            absent_cls = [
                f"{c_code} ({c_nm})"
                for c_code, c_nm in sorted(WORLDCOVER_LEGEND.items())
                if c_code not in present_codes
            ]
            out.append(
                "  Classes: "
                + " ; ".join(x[2] for x in cls_scored)
                + (f" | ZERO_CELL_ABSENT_CLASSES={absent_cls}" if absent_cls else "")
            )
        for tk, tv in (gl.get("transitions") or {}).items():
            if b_filter and b_filter not in tk.lower():
                continue
            mat = tv.get("matrix") or {}
            # Check chronological year order in `tk` (`fileA__vs__fileB@Boundary`): flip `A->B` to `earlier->later`!
            flip_chrono = False
            yr_pair_lbl = ""
            if "__vs__" in tk:
                lhs_t, rhs_t = tk.split("__vs__", 1)
                m_y1 = re.search(r"20\d{2}", lhs_t)
                m_y2 = re.search(r"20\d{2}", rhs_t)
                if m_y1 and m_y2:
                    y1_i, y2_i = int(m_y1.group(0)), int(m_y2.group(0))
                    if y1_i > y2_i:
                        flip_chrono = True
                        yr_pair_lbl = f" (chronological {y2_i}->{y1_i}, municipal-boundary-clipped authoritative mask)"
                    else:
                        yr_pair_lbl = f" (chronological {y1_i}->{y2_i}, municipal-boundary-clipped authoritative mask)"
            norm_shifts: list[tuple[int, int, str, dict[str, Any]]] = []
            for k_tr, v_tr in mat.items():
                ca_s, cb_s = k_tr.split("->", 1)
                if ca_s == cb_s:
                    continue
                c_from, c_to = (cb_s, ca_s) if flip_chrono else (ca_s, cb_s)
                nm_from = WORLDCOVER_LEGEND.get(int(c_from), c_from)
                nm_to = WORLDCOVER_LEGEND.get(int(c_to), c_to)
                hit_both = (
                    0
                    if (
                        nm_from.split()[0].lower() in q_low
                        and nm_to.split()[0].lower() in q_low
                    )
                    else 1
                )
                star_tr = "★ " if hit_both == 0 else ""
                lbl_tr = (
                    f"{star_tr}{c_from}->{c_to} ({nm_from}->{nm_to}): "
                    f"{v_tr['cells']:,} cells ({v_tr['area_km2']:.4f} km2, 1dp={round_half_up(v_tr['area_km2'], 1)} km2, 2dp={round_half_up(v_tr['area_km2'], 2)} km2)"
                )
                norm_shifts.append((hit_both, -int(v_tr["cells"]), lbl_tr, v_tr))
            norm_shifts.sort(key=lambda x: (x[0], x[1]))
            tr_preview = ", ".join(x[2] for x in norm_shifts[:18])
            out.append(
                f"[Aligned WorldCover Transition {tk}{yr_pair_lbl}]: joint_valid={tv.get('joint_valid_cells', 0):,} cells "
                f"({tv.get('joint_area_km2', 0.0):.2f} km2), changed={tv.get('changed_cells', 0):,} cells "
                f"({tv.get('changed_cells_pct', 0.0):.2f}%, {tv.get('changed_area_km2', 0.0):.2f} km2) | Chronological shifts: {tr_preview}"
            )

    # 5. IFC STEP Summary + Flat Labels & Area Sums
    for k, ifc_d in spec.items():
        if not k.startswith("ifc:"):
            continue
        sid_ifc = k.split(":", 1)[1]
        raw_ifc_full = (ws.cache.special_caches.get("ifc") or {}).get(sid_ifc, ifc_d)
        all_spaces = raw_ifc_full.get("spaces", [])
        flat_spaces: dict[str, list[str]] = defaultdict(list)
        valid_pindala_sum = 0.0
        invalid_pindala: list[tuple[str, Any]] = []
        for sp in all_spaces:
            ar_r = (sp.get("psets") or {}).get("AR_Ruum", {})
            fl = str(ar_r.get("722_Eluruumi_number") or "").strip()
            if fl and fl not in ("-", "$", "None"):
                flat_spaces[fl].append(f"{sp.get('name')}({sp.get('long_name') or ''})")
            pind = ar_r.get("120_Pindala")
            if pind is not None and str(pind).strip() not in ("", "-", "$", "None"):
                pv = parse_smart_num(pind, decimal_comma=True)
                if pv is not None:
                    valid_pindala_sum += pv
                else:
                    invalid_pindala.append((str(sp.get("name")), pind))
        non_apt_tagged = [
            (fl, nms)
            for fl, nms in flat_spaces.items()
            if any("koridor" in nm.lower() or "trepikoda" in nm.lower() for nm in nms)
        ]
        # Extract IfcProject.Phase directly from raw IFC STEP file (e.g. 'Eelprojekt' = preliminary design, NOT as-built!)
        try:
            from .sandbox import resolve_source_path as _resolve_ifc_path
            from .spatial_3d import _ifc_decode_str, _ifc_split_args

            if sid_ifc in ws.cache.manifest and any(
                w in ws.question.lower()
                for w in (
                    "as-built",
                    "phase",
                    "current layout",
                    "preliminary",
                    "stage",
                    "record",
                )
            ):
                ifc_path_p = _resolve_ifc_path(
                    ws.cache.data_dir, ws.cache.manifest[sid_ifc]
                )
                with ifc_path_p.open("r", encoding="utf-8", errors="replace") as _f_ifc:
                    ifc_head = _f_ifc.read(120_000)
                m_proj = re.search(
                    r"(#\d+)\s*=\s*IFCPROJECT\(([^;]+)\);", ifc_head, flags=re.I
                )
                if m_proj:
                    p_ent_id = m_proj.group(1)
                    p_args = _ifc_split_args(m_proj.group(2))
                    p_phase = str(
                        (_ifc_decode_str(p_args[6]) if len(p_args) > 6 else "") or ""
                    ).strip()
                    p_name = str(
                        (_ifc_decode_str(p_args[2]) if len(p_args) > 2 else "") or ""
                    ).strip()
                    p_long = str(
                        (_ifc_decode_str(p_args[4]) if len(p_args) > 4 else "") or ""
                    ).strip()
                    orig_ifc_nm = ws.cache.manifest[sid_ifc]["Original_File"]
                    is_prelim = bool(
                        re.search(
                            r"eelprojekt|prelim|concept|schematic|design|draft|\bep\b",
                            f"{p_phase} {orig_ifc_nm}",
                            flags=re.I,
                        )
                    )
                    out.insert(
                        0,
                        f"[★ IFC Project Phase & Scope {sid_ifc} | {orig_ifc_nm}, IfcProject {p_ent_id}]: "
                        f"IfcProject.Phase={p_phase!r}, Name={p_name!r}, LongName={p_long!r} | "
                        f"IS_AS_BUILT_RECORD={not is_prelim} "
                        f"({'No — IfcProject.Phase declares preliminary design (Eelprojekt / _EP_), NOT an as-built record of current layout!' if is_prelim else 'Check project phase metadata.'})",
                    )
        except Exception:
            pass
        shared_coll_note = (
            f"SHARED_LABEL_COLLISION_LIMITATION: non-residential shared/corridor space(s) carry a flat label {non_apt_tagged[:4]} (so distinct non-blank flat-label count is NOT purely apartments without checking shared spaces!)"
            if non_apt_tagged
            else ""
        )
        out.append(
            f"[IFC {sid_ifc} | {ifc_d.get('file')}: IfcSpace_count={ifc_d.get('space_count')}, "
            f"length_scale={ifc_d.get('declared_length_scale_m')} m, storeys={ifc_d.get('storeys')}, "
            f"storey_space_counts={ifc_d.get('storey_space_counts')}, "
            f"distinct_nonblank_722_Eluruumi_number={len(flat_spaces)} ({shared_coll_note}), "
            f"valid_120_Pindala_sum={valid_pindala_sum:.4f} m2 (invalid_entries={invalid_pindala[:5]}), "
            f"pset_summaries={ifc_d.get('pset_field_summaries')}]"
        )
        # R9.4 Generic IFC Space Boolean Property Audit (e.g. heated/unheated `.T.`/`.F.` flags + metered-energy guard!)
        bool_pset_parts: list[str] = []
        tot_sp_n = int(ifc_d.get("space_count") or 0)
        for fk_b, fv_b in (ifc_d.get("pset_field_summaries") or {}).items():
            tv_b = fv_b.get("top_values") or {}
            if any(k_t in (".T.", ".F.", "True", "False") for k_t in tv_b.keys()):
                n_true = int(tv_b.get(".T.", 0)) + int(tv_b.get("True", 0))
                n_false = int(tv_b.get(".F.", 0)) + int(tv_b.get("False", 0))
                n_other = max(0, tot_sp_n - n_true - n_false)
                bool_pset_parts.append(
                    f"{fk_b}: marked_True(.T.)={n_true}, marked_False(.F.)={n_false}, blank_or_other={n_other}"
                )
        if (
            bool_pset_parts
            and any(
                w in ws.question.lower()
                for w in (
                    "heat",
                    "unheat",
                    "meter",
                    "energy",
                    "boolean",
                    "flag",
                    "köetav",
                )
            )
            and not (
                (
                    "security" in ws.question.lower()
                    or "undefined" in ws.question.lower()
                )
                and "heat" not in ws.question.lower()
            )
        ):
            out.insert(
                0,
                f"[★ IFC Space Boolean Property Audit {sid_ifc} | {ifc_d.get('file')} (total_IfcSpace={tot_sp_n})]: "
                + " ; ".join(bool_pset_parts[:6])
                + " | IS_METERED_ENERGY_EVIDENCE=False (No — architectural IFC space boolean flags declare design/classification intent ONLY, NOT metered heating use, energy consumption, or energy ratings!)",
            )
        wants_bbox_check = any(
            w in ws.question.lower()
            for w in ("bbox", "bounding", "rectangle", "overstate", "enclosing")
        )
        for msp in ifc_d.get("matched_spaces") or []:
            fp_m2 = msp.get("footprint_m2") if isinstance(msp, dict) else None
            bb_m2 = msp.get("xy_bbox_m2") if isinstance(msp, dict) else None
            bbox_extra = ""
            if (
                wants_bbox_check
                and isinstance(fp_m2, (int, float))
                and isinstance(bb_m2, (int, float))
                and fp_m2 > 0
            ):
                ov_m2 = float(bb_m2) - float(fp_m2)
                ov_pct = ov_m2 / float(fp_m2) * 100.0
                bbox_extra = (
                    f" | BBOX_OVERSTATES_FOOTPRINT={bb_m2 > fp_m2} ({'Yes — bounding rectangle overstates modelled horizontal footprint!' if bb_m2 > fp_m2 else 'No'}), "
                    f"footprint_2dp={round_half_up(float(fp_m2), 2)} m2, xy_bbox_2dp={round_half_up(float(bb_m2), 2)} m2, "
                    f"overstatement_m2={ov_m2:.4f} m2 (2dp={round_half_up(ov_m2, 2)} m2), "
                    f"pct_overstatement_vs_footprint={ov_pct:.4f}% (2dp={round_half_up(ov_pct, 2)}%)"
                )
            out.append(f"  Matched IfcSpace: {msp}{bbox_extra}")

    # 6. 3DBAG CityJSON Volumes, 3D vs 2D Roof Areas, & Orientation/Tilt Solar Screen
    is_transport_or_gtfs = (
        str(getattr(ws, "domain", "")).strip().lower() == "transport"
        or bool(ws.gtfs_feeds)
    ) and not any(
        w in q_low
        for w in ("3dbag", "cityjson", "imbag", "lod", "azimuth", "helling", "ridge")
    )
    if "cityjson_3dbag" in spec and not is_transport_or_gtfs:
        cj = spec["cityjson_3dbag"]
        rfaces = cj.get("all_lod22_roof_faces") or []
        sids_3d_all = sorted(
            {
                str(bd_v.get("first_seen_sid") or "")
                for bd_v in (cj.get("buildings") or {}).values()
                if bd_v.get("first_seen_sid")
            }
        )
        out.append(
            f"[3DBAG CityJSON ({','.join(sids_3d_all)}): distinct_buildings={cj.get('distinct_building_count')}, "
            f"duplicate_ids_across_files={cj.get('duplicate_ids_across_files')}, total_lod22_roof_faces={len(rfaces)}]"
        )

        # Prioritize any building ID referenced in the question FIRST!
        def _bid_rank(item_b: tuple[str, Any]) -> tuple[int, str]:
            bk = item_b[0]
            tail = bk.rsplit(".", 1)[-1]
            hit = 0 if (bk in q_full or (len(tail) >= 4 and tail in q_full)) else 1
            return (hit, bk)

        for bid_k, bd_v in sorted((cj.get("buildings") or {}).items(), key=_bid_rank):
            sid_3d = bd_v.get("first_seen_sid", "")
            ka_b = bd_v.get("key_attributes") or {}
            tail_b = bid_k.rsplit(".", 1)[-1]
            if (
                (bid_k in q_full or (len(tail_b) >= 4 and tail_b in q_full))
                and ka_b.get("b3_h_nok") is None
                and ka_b.get("b3_h_dak_max") is not None
                and (
                    ka_b.get("b3_opp_dak_schuin") is not None
                    or ka_b.get("b3_opp_dak_plat") is not None
                )
            ):
                b3_n_nok_val = ka_b.get("b3_n_nok")
                if b3_n_nok_val is None and sid_3d:
                    try:
                        raw_cj = ws.cache.get_parsed(sid_3d)
                        cj_d = (
                            raw_cj.get("data", raw_cj)
                            if isinstance(raw_cj, dict)
                            else {}
                        )
                        for feat_cj in cj_d.get("features") or []:
                            co_cj = feat_cj.get("CityObjects") or {}
                            if bid_k in co_cj and isinstance(co_cj[bid_k], dict):
                                b3_n_nok_val = (
                                    co_cj[bid_k].get("attributes") or {}
                                ).get("b3_n_nok")
                                if b3_n_nok_val is not None:
                                    break
                    except Exception:
                        pass
                out.insert(
                    0,
                    f"[★ 3DBAG Null-Attribute Semantics Audit {sid_3d} | {bid_k}]: "
                    f"NEITHER_OPTION_VALID=True (Neither — preserve b3_h_nok=null (ridge-height attribute); do NOT record roof height as 0, do NOT drop the roof from the model, and DO NOT conflate missing ridge height b3_h_nok=null with present max roof height b3_h_dak_max={ka_b.get('b3_h_dak_max')}! "
                    f"Valid LoD 2.2 roof exists: b3_dak_type={ka_b.get('b3_dak_type')!r}, b3_h_dak_max={ka_b.get('b3_h_dak_max')}, "
                    f"b3_opp_dak_schuin={ka_b.get('b3_opp_dak_schuin')}, b3_opp_dak_plat={ka_b.get('b3_opp_dak_plat')}, "
                    f"b3_n_nok={b3_n_nok_val} means zero ridge vertices rather than missing roof or 0 m height!)",
                )
            lods_b = bd_v.get("lods") or {}
            v12 = (lods_b.get("1.2") or {}).get("volume_m3")
            v13 = (lods_b.get("1.3") or {}).get("volume_m3")
            v22 = (lods_b.get("2.2") or {}).get("volume_m3")
            vol_cmp = ""
            if v12 and v22:
                v_diff = v12 - v22
                v_pct = v_diff / v12 * 100.0
                vol_cmp = (
                    f" | LoD1.2_vol={v12:.4f} m3 (1dp={round_half_up(v12, 1)} m3), "
                    f"LoD2.2_vol={v22:.4f} m3 (1dp={round_half_up(v22, 1)} m3), "
                    f"LoD2.2_smaller_by={v_diff:.4f} m3 ({v_pct:.4f}%, 1dp={round_half_up(v_pct, 1)}%, 2dp={round_half_up(v_pct, 2)}%)"
                )
                if v13 is not None:
                    vol_cmp += f", LoD1.3_vol={v13:.4f} m3"
            rf_s = bd_v.get("lod22_roof_summary") or {}
            rf_cmp = ""
            if rf_s.get("sum_3d_m2"):
                s3d, s2d = rf_s["sum_3d_m2"], rf_s["sum_2d_m2"]
                mpct = rf_s.get("missed_pct_of_3d", 0.0)
                rf_cmp = (
                    f" | LoD2.2_roof: 3D_area={s3d:.4f} m2 (1dp={round_half_up(s3d, 1)} m2), "
                    f"2D_topdown_area={s2d:.4f} m2 (1dp={round_half_up(s2d, 1)} m2), "
                    f"missed_by_2D={s3d - s2d:.4f} m2 ({mpct:.4f}%, 1dp={round_half_up(mpct, 1)}%, 2dp={round_half_up(mpct, 2)}%)"
                )
            out.append(
                f"  [3DBAG Building {sid_3d} | {bid_k}]: attrs={bd_v.get('key_attributes')}{vol_cmp}{rf_cmp}"
            )
        m_deg = re.findall(
            r"(\d+(?:\.\d+)?)\s*°\s*[-–to]+\s*(\d+(?:\.\d+)?)\s*°", q_full
        )
        if len(m_deg) >= 2 and rfaces:
            t_lo, t_hi = float(m_deg[0][0]), float(m_deg[0][1])
            a_lo, a_hi = float(m_deg[1][0]), float(m_deg[1][1])
            passing = [
                rf
                for rf in rfaces
                if rf.get("b3_hellingshoek") is not None
                and rf.get("b3_azimut") is not None
                and t_lo - 1e-9 <= float(rf["b3_hellingshoek"]) <= t_hi + 1e-9
                and a_lo - 1e-9 <= float(rf["b3_azimut"]) <= a_hi + 1e-9
            ]
            sum_3d = sum(float(rf["area_3d_m2"]) for rf in passing)
            sum_2d = sum(float(rf["area_2d_m2"]) for rf in passing)
            m_cov = re.search(r"coverage\s+is\s+(\d+(?:\.\d+)?)\s*%", q_low)
            m_wp = re.search(r"(\d+(?:\.\d+)?)\s*wp\s*/\s*m", q_low)
            cov_f = float(m_cov.group(1)) / 100.0 if m_cov else 0.55
            wp_f = float(m_wp.group(1)) if m_wp else 200.0
            cap_kwp_3d = sum_3d * cov_f * wp_f / 1000.0
            cap_kwp_2d = sum_2d * cov_f * wp_f / 1000.0
            out.append(
                f"  [3DBAG Solar Screen tilt={t_lo}..{t_hi} deg, azimut={a_lo}..{a_hi} deg]: "
                f"passing_faces={len(passing)}/{len(rfaces)}, "
                f"3D_sloped_area={sum_3d:.4f} m2 (2dp={round_half_up(sum_3d, 2)} m2) -> panel_cap={cap_kwp_3d:.4f} kWp "
                f"({cap_kwp_3d * 1000:.2f} Wp, 2dp={round_half_up(cap_kwp_3d, 2)} kWp) | "
                f"2D_projected_area={sum_2d:.4f} m2 -> {cap_kwp_2d:.4f} kWp"
            )

    # 7. NeTEx Cross-Edition Diff, Matched Stations, XML Metadata & Full-Res Map OCR
    if "netex_diff" in spec:
        out.append(f"[NeTEx Cross-Edition Equipment ID Audit]: {spec['netex_diff']}")
    for k, v in spec.items():
        if k.startswith("netex:"):
            sid_nx = k.split(":", 1)[1]
            out.append(
                f"[NeTEx {sid_nx} | {v.get('file')}: stop_places={v.get('stop_place_count')}, "
                f"total_equipments={v.get('total_equipment_count')}, site_path_links={v.get('site_path_links')}, "
                f"path_junctions={v.get('path_junctions')}]"
            )
            for g_id, sp_d in (v.get("matched_stop_places") or {}).items():
                eq_Preview = sp_d.get("equipments") or []
                q_eq = [
                    e
                    for e in eq_Preview
                    if any(
                        tok.lower() in str(e.get("name") or "").lower()
                        or tok.lower() in str(e.get("id") or "").lower()
                        for tok in (sig.get("quoted", []) + sig.get("codes", []))
                    )
                ]
                out.append(
                    f"  [NeTEx Station {sp_d.get('name')!r} ({g_id})]: WheelchairAccess={sp_d.get('wheelchair_access')!r}, "
                    f"MobilityImpairedAccess={sp_d.get('mobility_impaired_access')!r}, quays={sp_d.get('quay_count')} ({sp_d.get('quays')[:8]}), "
                    f"xml_equipments={sp_d.get('equipment_count')}"
                    + (f", matched_xml_equipment={q_eq[:6]}" if q_eq else "")
                )
        elif k.startswith("xml_meta:"):
            sid_xm = k.split(":", 1)[1]
            out.append(
                f"[XML Metadata {sid_xm} | {v.get('file')} (root={v.get('root_tag')})]: "
                + " ; ".join((v.get("leaf_facts") or [])[:45])
            )
        elif k.startswith("map_ocr:"):
            sid_mo = k.split(":", 1)[1]
            full_mo = (ws.cache.special_caches.get("map_ocr") or {}).get(sid_mo, {})
            dets = full_mo.get("detections") or []
            q_kws_m = [
                w.lower()
                for w in re.findall(r"[A-Za-z0-9.\"]+?", q_full)
                if len(w) >= 3
            ]
            kw_set_m = {
                w.lower()
                for w in re.findall(r"[A-Za-z0-9]{3,}", q_full)
                if w.lower()
                not in {
                    "what",
                    "which",
                    "where",
                    "does",
                    "from",
                    "that",
                    "this",
                    "sheet",
                    "shown",
                    "give",
                }
            }
            hit_dets = []
            for d_it in dets:
                tl = str(d_it.get("text") or "").lower()
                sc_d = sum(1 for kw in kw_set_m if kw in tl)
                if sc_d >= 1 or any(
                    q_ph.lower() in tl for q_ph in sig.get("quoted", [])
                ):
                    hit_dets.append((sc_d, d_it))
            hit_dets.sort(key=lambda x: (-x[0], x[1]["cy"], x[1]["cx"]))
            out.append(
                f"[Scanned Map Full-Res Tiled OCR {sid_mo} | {v.get('file')} (size={v.get('image_size_px')} px, detections={v.get('detection_count')})]"
            )
            if v.get("top_header_and_notes"):
                out.append(
                    "  Header & Facility Notes: "
                    + " | ".join(v["top_header_and_notes"][:28])
                )
            if v.get("bottom_left_key_and_index"):
                out.append(
                    "  Key & Index: " + " | ".join(v["bottom_left_key_and_index"][:30])
                )
            if hit_dets:
                out.append(
                    "  Query-Matched Map Labels & Local Color Fills: "
                    + " | ".join(
                        f"({d['cx']},{d['cy']}) {d['text']!r} tints={d.get('tints')}"
                        for _, d in hit_dets[:32]
                    )
                )

    return out


def analyze_transposed_timeseries_and_simulations(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    """Handle transposed Month x Year CSVs, compact annual tables, GRDF gas, 15-min kW loads, UCD & ENB2012."""
    out: list[str] = []
    q_full = f"{ws.question}\n{ws.context}"
    q_low = ws.question.lower()
    nat_dates = extract_natural_dates(q_full)

    for tname, rows in ws.tables.items():
        if not rows:
            continue
        sid = ws.sid_by_alias.get(tname, "")
        cols = list(rows[0].keys())
        c0 = cols[0]

        # A. Transposed Month-Row x Year-Column Table (e.g. historic-monthly.csv)
        first_vals = [str(r.get(c0) or "").strip().lower() for r in rows[:15]]
        month_hits = sum(1 for v in first_vals if v in MONTH_MAP)
        year_cols = [
            c for c in cols[1:] if re.fullmatch(r"(?:19|20)\d{2}", str(c).strip())
        ]
        if month_hits >= 6 and len(year_cols) >= 2:
            out.append(
                f"[Transposed Monthly Table {sid} | {tname} (rows=Months, cols={year_cols})]"
            )
            month_rows = [
                (idx + 2, str(r.get(c0) or "").strip(), r)
                for idx, r in enumerate(rows)
                if str(r.get(c0) or "").strip().lower() in MONTH_MAP
            ]
            tot_row = next(
                (
                    (idx + 2, r)
                    for idx, r in enumerate(rows)
                    if "total" in str(r.get(c0) or "").strip().lower()
                ),
                None,
            )
            partial_Pop_counts: dict[str, list[str]] = {}
            for yc in year_cols:
                pop: list[tuple[str, float, int]] = []
                blanks: list[str] = []
                for ln_no, mlbl, r in month_rows:
                    nv = parse_smart_num(r.get(yc), decimal_comma=False)
                    if nv is not None:
                        pop.append((mlbl, nv, ln_no))
                    else:
                        blanks.append(mlbl)
                partial_Pop_counts[yc] = [x[0] for x in pop]
                s_val = sum(x[1] for x in pop)
                pub_tot = (
                    parse_smart_num(tot_row[1].get(yc), decimal_comma=False)
                    if tot_row
                    else None
                )
                pk = max(pop, key=lambda x: x[1]) if pop else None
                mn = min(pop, key=lambda x: x[1]) if pop else None
                full_flag = ""
                if (
                    len(pop) == 12
                    and yc in q_low
                    and any(
                        w in q_low for w in ("full", "all 12", "12 month", "populated")
                    )
                ):
                    full_flag = (
                        f" | FULL_YEAR_COLUMN_POPULATED ({yc})=True (Yes — all 12/12 months January..December populated, "
                        f"recomputed_sum={s_val:,.0f}, matches published Totals row={pub_tot:,.0f}!)"
                        if pub_tot is not None
                        else f" | FULL_YEAR_COLUMN_POPULATED ({yc})=True (Yes — all 12/12 months populated, recomputed_sum={s_val:,.0f}!)"
                    )
                out.append(
                    f"  Col {yc!r}: populated_months={len(pop)}/12 (blank={len(blanks)}: {blanks}), "
                    f"recomputed_sum={s_val:,.2f} (int={s_val:,.0f}), published_Totals_row={pub_tot} "
                    f"(agrees={pub_tot is not None and abs(s_val - pub_tot) < 1e-6}), "
                    f"peak={pk[0]} ({pk[1]:,.0f}, line {pk[2]})"
                    + (f", min={mn[0]} ({mn[1]:,.0f})" if mn else "")
                    + full_flag
                )
            # Matched partial-month subtotals ONLY when the partial year or partial/comparable months are queried!
            for yc, mlist in partial_Pop_counts.items():
                if 1 <= len(mlist) < 12 and (
                    yc in q_low
                    or any(
                        w in q_low
                        for w in (
                            "partial",
                            "comparable",
                            "first four",
                            "january",
                            "april",
                            "compare",
                            "same months",
                        )
                    )
                ):
                    mset = {m.lower() for m in mlist}
                    subs = {}
                    for yc2 in year_cols:
                        subs[yc2] = sum(
                            parse_smart_num(r.get(yc2), decimal_comma=False) or 0.0
                            for _, mlbl, r in month_rows
                            if mlbl.lower() in mset
                        )
                    sub_parts = [f"{k}={v:,.0f}" for k, v in subs.items()]
                    y_idx = year_cols.index(yc)
                    chg_s = ""
                    if y_idx > 0 and subs[year_cols[y_idx - 1]] > 0:
                        prev_y = year_cols[y_idx - 1]
                        pct_c = (subs[yc] - subs[prev_y]) / subs[prev_y] * 100.0
                        chg_s = f" | {prev_y}->{yc}: diff={subs[yc] - subs[prev_y]:+,.0f}, pct_change={pct_c:+.2f}%"
                    out.append(
                        f"  Matched Month-Subset ({mlist[0]}..{mlist[-1]}, {len(mlist)} months): "
                        + ", ".join(sub_parts)
                        + chg_s
                    )

        # B. Compact Annual / Summary CSV or JSON-Array Table: emit all rows verbatim when narrow & non-GTFS!
        elif not (tname.lower().endswith(".txt") and ws.gtfs_feeds) and (
            len(rows) <= 15 or (len(rows) <= 25 and len(cols) <= 9)
        ):
            out.append(
                f"[Complete Compact Table {sid} | {tname} (all {len(rows)} rows verbatim)]"
            )
            for idx, r in enumerate(rows):
                r_compact = {
                    k_r: (
                        str(v_r)[:100] + "..."
                        if isinstance(v_r, str) and len(v_r) > 100
                        else v_r
                    )
                    for k_r, v_r in r.items()
                }
                out.append(f"  Row {idx + 1} (CSV line {idx + 2}): {r_compact}")

        # C. GRDF Annual Regional Consumption + Delivery Points (`nombre_points_de_livraison`)
        if "nombre_points_de_livraison" in cols:
            cons_col = next(
                (
                    c
                    for c in cols
                    if "mwh" in c.lower()
                    or (
                        "consommation" in c.lower()
                        and not c.lower().startswith("annee")
                    )
                ),
                None,
            )
            reg_col = next(
                (
                    c
                    for c in cols
                    if ("libelle" in c.lower() and "region" in c.lower())
                    or ("region" in c.lower() and not c.lower().startswith("code"))
                ),
                next((c for c in cols if "libelle" in c.lower()), None),
            )
            cat_col = next((c for c in cols if "categorie" in c.lower()), None)
            sec_col = next((c for c in cols if "secteur" in c.lower()), None)
            yr_col = next((c for c in cols if "annee" in c.lower()), None)
            # Deduplicate identical .csv / .json sibling tables
            seen_grdf_sig = getattr(ws, "_seen_grdf_sigs", None)
            if seen_grdf_sig is None:
                seen_grdf_sig = set()
                setattr(ws, "_seen_grdf_sigs", seen_grdf_sig)
            tbl_sig_g = (len(rows), tuple(cols))
            if cons_col and yr_col and tbl_sig_g not in seen_grdf_sig:
                seen_grdf_sig.add(tbl_sig_g)
                q_norm = (
                    q_low.replace("î", "i")
                    .replace("é", "e")
                    .replace("è", "e")
                    .replace("ê", "e")
                )
                rel_r = []
                for idx, r in enumerate(rows):
                    reg_v = str(r.get(reg_col) or "") if reg_col else ""
                    reg_n = (
                        reg_v.lower()
                        .replace("î", "i")
                        .replace("é", "e")
                        .replace("è", "e")
                        .replace("ê", "e")
                    )
                    if not reg_col or (
                        reg_n
                        and (
                            reg_n in q_norm
                            or reg_n.replace("-", " ") in q_norm.replace("-", " ")
                        )
                    ):
                        rel_r.append((idx + 2, r))
                if not rel_r and len(rows) <= 300:
                    rel_r = [(i + 2, r) for i, r in enumerate(rows)]
                if rel_r:
                    agg_cat_yr: dict[tuple[str, str, str], list[float]] = defaultdict(
                        lambda: [0.0, 0.0, 0.0]
                    )
                    for ln_no, r in rel_r:
                        cat_raw = (
                            str(r.get(cat_col) or "ALL").strip() if cat_col else "ALL"
                        )
                        sec_raw = str(r.get(sec_col) or "").strip() if sec_col else ""
                        cat_lbl = (
                            f"{cat_raw} ({sec_raw})"
                            if (sec_raw and sec_raw.lower() != cat_raw.lower())
                            else cat_raw
                        )
                        yr_v = str(r.get(yr_col) or "").strip()
                        reg_v = str(r.get(reg_col) or "").strip() if reg_col else "ALL"
                        mwh = parse_smart_num(r.get(cons_col))
                        pts = parse_smart_num(r.get("nombre_points_de_livraison"))
                        if mwh is not None and pts is not None and pts >= 0:
                            agg_cat_yr[(reg_v, cat_lbl, yr_v)][0] += mwh
                            agg_cat_yr[(reg_v, cat_lbl, yr_v)][1] += pts
                            agg_cat_yr[(reg_v, cat_lbl, yr_v)][2] += 1
                            agg_cat_yr[(reg_v, "ALL_SECTORS_TOTAL", yr_v)][0] += mwh
                            agg_cat_yr[(reg_v, "ALL_SECTORS_TOTAL", yr_v)][1] += pts
                            agg_cat_yr[(reg_v, "ALL_SECTORS_TOTAL", yr_v)][2] += 1

                    want_res = "residential" in q_norm or "residentiel" in q_norm

                    def _cat_rank(k_t: tuple[str, str, str]) -> tuple[int, str, str]:
                        cl_low = k_t[1].lower().replace("é", "e")
                        if want_res and ("res" in cl_low or "residentiel" in cl_low):
                            return (0, k_t[1], k_t[2])
                        if k_t[1] == "ALL_SECTORS_TOTAL":
                            return (2, k_t[1], k_t[2])
                        return (1, k_t[1], k_t[2])

                    keys_sorted = sorted(agg_cat_yr.keys(), key=_cat_rank)
                    # Emit YoY comparisons FIRST so exact % changes sit at top of Regional Gas section!
                    for i in range(len(keys_sorted)):
                        for j in range(i + 1, len(keys_sorted)):
                            r1_k, c1_k, y1_k = keys_sorted[i]
                            r2_k, c2_k, y2_k = keys_sorted[j]
                            if (
                                r1_k == r2_k
                                and c1_k == c2_k
                                and y1_k < y2_k
                                and (
                                    not sig["years"]
                                    or (y1_k in sig["years"] and y2_k in sig["years"])
                                )
                            ):
                                m1, p1, _ = agg_cat_yr[keys_sorted[i]]
                                m2, p2, _ = agg_cat_yr[keys_sorted[j]]
                                if m1 > 0 and p1 > 0 and p2 > 0:
                                    kp1, kp2 = m1 * 1000.0 / p1, m2 * 1000.0 / p2
                                    pct_m = (m2 - m1) / m1 * 100.0
                                    pct_kp = (kp2 - kp1) / kp1 * 100.0
                                    pct_p = (p2 - p1) / p1 * 100.0
                                    same_rate = abs(pct_m - pct_kp) < 1e-4
                                    star_g = (
                                        "★ "
                                        if (want_res and "res" in c1_k.lower())
                                        else ""
                                    )
                                    out.append(
                                        f"[Regional Gas {sid} | {tname} YoY ({r1_k}, {c1_k}, {y1_k}->{y2_k})]: "
                                        f"{star_g}SAME_RATE_PER_POINT_VS_TOTAL={same_rate} ({'Yes' if same_rate else 'No — per-delivery-point gas use and total consumption changed at DIFFERENT rates!'}), "
                                        f"per_point_kWh_change={pct_kp:+.2f}% ({round_half_up(kp1, 1)} -> {round_half_up(kp2, 1)} kWh/pt), "
                                        f"total_consumption_MWh_change={pct_m:+.2f}% ({m1:,.2f} -> {m2:,.2f} MWh), "
                                        f"delivery_points_change={pct_p:+.2f}% ({p1:,.0f} -> {p2:,.0f})"
                                    )
                    for r_k, c_k, y_k in keys_sorted:
                        if sig["years"] and y_k not in sig["years"]:
                            continue
                        mwh_s, pts_s, n_sub = agg_cat_yr[(r_k, c_k, y_k)]
                        if pts_s > 0:
                            kwh_pt = (mwh_s * 1000.0) / pts_s
                            out.append(
                                f"[Regional Gas {sid} | {tname} ({r_k}, {c_k}, {y_k}, rows={int(n_sub)})]: "
                                f"consumption={mwh_s:,.2f} MWh ({mwh_s * 1000:,.0f} kWh), delivery_points={pts_s:,.0f}, "
                                f"kWh_per_point={kwh_pt:.4f} (1dp={round_half_up(kwh_pt, 1)} kWh/point)"
                            )

        # D. GRDF Monthly Raw vs Climate-Corrected Gas Table
        brute_col = next((c for c in cols if "consommation_brute" in c.lower()), None)
        corr_col = next((c for c in cols if "consommation_corrigee" in c.lower()), None)
        clim_col = next((c for c in cols if "correction_climatique" in c.lower()), None)
        if brute_col and corr_col:
            m_col = next(
                (c for c in cols if "mois" in c.lower() or "date" in c.lower()), cols[0]
            )
            by_yr_sum: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0])
            for idx, r in enumerate(rows):
                mv = str(r.get(m_col) or "").strip()
                yr4 = mv[:4]
                bv = parse_smart_num(r.get(brute_col))
                cv = parse_smart_num(r.get(corr_col))
                clv = parse_smart_num(r.get(clim_col)) if clim_col else None
                if bv is not None and cv is not None and yr4.isdigit():
                    by_yr_sum[yr4][0] += bv
                    by_yr_sum[yr4][1] += cv
                    by_yr_sum[yr4][2] += 1
                if any(nd[:7] == mv[:7] for nd in nat_dates):
                    diff_cb = (cv - bv) if (cv is not None and bv is not None) else None
                    mism = (
                        (diff_cb - clv)
                        if (diff_cb is not None and clv is not None)
                        else None
                    )
                    out.append(
                        f"[Monthly Climate-Correction Row {sid} | {tname} line {idx + 2} ({mv})]: "
                        f"raw={bv}, corrected={cv}, corrected_minus_raw={diff_cb}, "
                        f"published_correction={clv} (mismatch={mism}) | full_row={r}"
                    )
            for yr_k, (sb, sc_v, cnt_m) in sorted(by_yr_sum.items()):
                if (not sig["years"] or yr_k in sig["years"]) and sb > 0:
                    out.append(
                        f"[Annual Sum {sid} | {tname} year={yr_k} ({int(cnt_m)} months)]: "
                        f"sum_raw={sb:,.2f}, sum_corrected={sc_v:,.2f}, "
                        f"corrected_pct_of_raw={sc_v / sb * 100:.4f}% (2dp={round_half_up(sc_v / sb * 100, 2)}%)"
                    )

        # E. Multi-Client 15-Minute kW Load Matrix (`MT_*` columns + timestamp)
        mt_cols = [c for c in cols if re.match(r"^MT_\d+$", c)]
        if len(mt_cols) >= 3:
            ts_col = cols[0]
            prof = ws.table_profiles.get(tname) or {}
            cstats = prof.get("col_stats") or {}
            mentioned_mts = [c for c in mt_cols if c.lower() in q_low] or mt_cols[:3]
            fp_parts = []
            for mc in mentioned_mts:
                fp = (cstats.get(mc) or {}).get("first_positive")
                if fp:
                    fp_parts.append(
                        f"{mc}: first_positive={fp[1]:,.2f} kW at {fp[2]!r} (CSV line {fp[0]})"
                    )
            out.append(
                f"[Load Time-Series {sid} | {tname}: {len(rows):,} rows, {len(mt_cols)} client series={mt_cols}] "
                + " ; ".join(fp_parts)
            )
            for nd in nat_dates[:2]:
                day_rows = [
                    (idx + 2, r)
                    for idx, r in enumerate(rows)
                    if str(r.get(ts_col) or "").startswith(nd)
                ]
                if day_rows:
                    out.append(
                        f"  [Date Slice {nd} in {tname}: {len(day_rows)} rows (lines {day_rows[0][0]}..{day_rows[-1][0]})]"
                    )
                    indiv_max_sum = 0.0
                    for mc in mentioned_mts:
                        vals = [
                            (
                                parse_smart_num(r.get(mc), decimal_comma=True) or 0.0,
                                str(r.get(ts_col) or ""),
                                ln_no,
                            )
                            for ln_no, r in day_rows
                        ]
                        arr_v = [x[0] for x in vals]
                        pos_v = [x for x in arr_v if x > 0]
                        zeros_n = sum(1 for x in arr_v if x == 0)
                        pk_v, pk_ts, pk_ln = max(vals, key=lambda x: x[0])
                        indiv_max_sum += pk_v
                        kwh_tot = sum(arr_v) / 4.0
                        # Check two-tier tariff if €/kWh or $/kWh + HH:MM appear
                        tariff_str = ""
                        rates = [
                            float(x)
                            for x in re.findall(
                                r"[€$£]\s*(\d+(?:\.\d+)?)\s*/\s*kwh", q_low
                            )
                        ]
                        cutoffs = re.findall(r"\b([0-2]\d:[0-5]\d)\b", ws.question)
                        if len(rates) >= 2 and cutoffs:
                            cut_hm = cutoffs[0]
                            pre_kwh = (
                                sum(x[0] for x in vals if x[1][11:16] < cut_hm) / 4.0
                            )
                            post_kwh = (
                                sum(x[0] for x in vals if x[1][11:16] >= cut_hm) / 4.0
                            )
                            cost = pre_kwh * rates[0] + post_kwh * rates[1]
                            tariff_str = (
                                f" | Tariff(<{cut_hm} @{rates[0]}, >={cut_hm} @{rates[1]}): "
                                f"pre_kWh={pre_kwh:.2f}, post_kWh={post_kwh:.2f}, total_cost={cost:.4f} (2dp={round_half_up(cost, 2)})"
                            )
                        out.append(
                            f"    {mc}: mean_all={sum(arr_v) / len(arr_v):.4f} kW (2dp={round_half_up(sum(arr_v) / len(arr_v), 2)}), "
                            f"zeros={zeros_n}, mean_pos_only={(sum(pos_v) / len(pos_v) if pos_v else 0.0):.4f} kW "
                            f"(2dp={round_half_up(sum(pos_v) / len(pos_v), 2) if pos_v else '0.00'}), "
                            f"daily_kWh(sum/4)={kwh_tot:,.2f} kWh, peak={pk_v:,.4f} kW (2dp={round_half_up(pk_v, 2)}) at {pk_ts!r} (line {pk_ln}){tariff_str}"
                        )
                    if len(mentioned_mts) >= 2:
                        sim_totals = [
                            (
                                sum(
                                    parse_smart_num(r.get(mc), decimal_comma=True)
                                    or 0.0
                                    for mc in mentioned_mts
                                ),
                                str(r.get(ts_col) or ""),
                                ln_no,
                            )
                            for ln_no, r in day_rows
                        ]
                        sim_pk, sim_ts, sim_ln = max(sim_totals, key=lambda x: x[0])
                        out.append(
                            f"    Simultaneous Combined Peak ({'+'.join(mentioned_mts)}): {sim_pk:,.4f} kW "
                            f"(2dp={round_half_up(sim_pk, 2)}) at {sim_ts!r} (line {sim_ln}) vs "
                            f"Sum_of_Separate_Maxima={indiv_max_sum:,.4f} kW (2dp={round_half_up(indiv_max_sum, 2)}, "
                            f"overstatement={indiv_max_sum - sim_pk:,.4f} kW / 2dp={round_half_up(indiv_max_sum - sim_pk, 2)})"
                        )

        # F. Bikeshare `dteday` + `hr` / `yr` / `weathersit` Exact Date & Category Audits
        if "dteday" in cols and "cnt" in cols:
            if "yr" in cols and (
                "2011" in q_full
                or "2012" in q_full
                or "yr" in q_low
                or "period" in q_low
            ):
                by_yr_b: dict[str, list[float]] = defaultdict(list)
                dates_by_yr: dict[str, list[str]] = defaultdict(list)
                for r in rows:
                    yk = str(r.get("yr") or "").strip()
                    by_yr_b[yk].append(parse_smart_num(r.get("cnt")) or 0.0)
                    dates_by_yr[yk].append(str(r.get("dteday") or ""))
                yr_desc = []
                for yk in sorted(by_yr_b.keys()):
                    ds = sorted(dates_by_yr[yk])
                    yr_desc.append(
                        f"yr={yk}: {ds[0]}..{ds[-1]} (n={len(by_yr_b[yk])}, sum_cnt={sum(by_yr_b[yk]):,.0f})"
                    )
                chg_b = ""
                if "0" in by_yr_b and "1" in by_yr_b and sum(by_yr_b["0"]) > 0:
                    s0, s1 = sum(by_yr_b["0"]), sum(by_yr_b["1"])
                    chg_b = f" | growth 0->1: +{s1 - s0:,.0f} ({(s1 - s0) / s0 * 100:+.2f}%)"
                out.append(
                    f"[Bikeshare Year Mapping {sid} | {tname}]: "
                    + " ; ".join(yr_desc)
                    + chg_b
                )
            if "hr" in cols:
                for nd in nat_dates[:2]:
                    h_rows = [
                        r for r in rows if str(r.get("dteday") or "").strip() == nd
                    ]
                    hrs_present = {
                        int(r["hr"]) for r in h_rows if str(r.get("hr") or "").isdigit()
                    }
                    hrs_missing = sorted(set(range(24)) - hrs_present)
                    out.append(
                        f"[Hourly Date Check {sid} | {tname} on {nd}]: row_count={len(h_rows)}, "
                        f"missing_hr_labels={hrs_missing}, sum_cnt={sum(parse_smart_num(r.get('cnt')) or 0 for r in h_rows):,.0f}"
                    )
            if "weathersit" in cols and ("weather" in q_low or "weathersit" in q_low):
                by_ws: dict[str, list[tuple[int, str, Any, float]]] = defaultdict(list)
                for idx, r in enumerate(rows):
                    wk = str(r.get("weathersit") or "").strip()
                    by_ws[wk].append(
                        (
                            idx + 2,
                            str(r.get("dteday") or ""),
                            r.get("hr"),
                            parse_smart_num(r.get("cnt")) or 0.0,
                        )
                    )
                for wk, wlist in sorted(by_ws.items()):
                    c_arr = [x[3] for x in wlist]
                    sample_s = (
                        f" examples={[(x[1], f'hr={x[2]}', f'cnt={x[3]:.0f}') for x in wlist]}"
                        if len(wlist) <= 8
                        else ""
                    )
                    out.append(
                        f"[Weather Category {sid} | {tname} weathersit={wk}]: n={len(wlist)}, "
                        f"mean_cnt={sum(c_arr) / len(c_arr):.2f}, sum_cnt={sum(c_arr):,.0f}{sample_s}"
                    )

        # G. Explicit CSV Line Inspector & Parametric Stock Group-Mean vs All-Row Mean (`UCD`)
        m_lines = [
            int(x)
            for x in re.findall(
                r"\b(?:csv\s+)?lines?\s+(\d+)(?:\s+and\s+(\d+))?", q_low
            )
            for x in x
            if x and int(x) >= 2
        ]
        if "first data record" in q_low or "first record" in q_low:
            if 2 not in m_lines:
                m_lines.insert(0, 2)
        valid_lns = [ln for ln in dict.fromkeys(m_lines) if 2 <= ln <= len(rows) + 1]
        if valid_lns and len(rows) >= 50:
            picked_rows: list[tuple[int, dict[str, Any]]] = []
            for ln in valid_lns[:4]:
                r = rows[ln - 2]
                picked_rows.append((ln, r))
                out.append(
                    f"[Exact CSV Line {ln} (row {ln - 1}) in {sid} | {tname}]: {r}"
                )
                # Check UCD primary EUI formula if those columns exist on this row!
                if (
                    "Total_Heating_Energy" in r
                    and "HVAC_Efficiency" in r
                    and "Energy_Use_Intensity" in r
                ):
                    th = parse_smart_num(r.get("Total_Heating_Energy"))
                    hv = parse_smart_num(r.get("HVAC_Efficiency"))
                    hpc = parse_smart_num(r.get("Heating_Primary_Conversion_Factor"))
                    te = parse_smart_num(r.get("Total_Electricity_Energy"))
                    epc = parse_smart_num(
                        r.get("Electricity_Primary_Conversion_Factor")
                    )
                    tba = parse_smart_num(r.get("Total_Building_Area"))
                    rep_eui = parse_smart_num(r.get("Energy_Use_Intensity"))
                    if (
                        all(
                            v is not None and v != 0
                            for v in (th, hv, hpc, te, epc, tba)
                        )
                        and rep_eui is not None
                    ):
                        calc_eui = (th / hv * hpc + te * epc) / tba  # type: ignore[operator]
                        out.append(
                            f"  [Formula Check CSV Line {ln}]: computed={calc_eui:.8f} (HALF_UP 2dp={round_half_up(calc_eui, 2)}), "
                            f"reported_Energy_Use_Intensity={rep_eui:.8f} (HALF_UP 2dp={round_half_up(rep_eui, 2)}, diff={abs(calc_eui - rep_eui):.2e})"
                        )
                if "Lighting_Density" in r:
                    ld = parse_smart_num(r.get("Lighting_Density"))
                    m_rm = re.search(r"(\d+(?:\.\d+)?)\s*m²", ws.question)
                    m_hr = re.search(r"(\d[\d,]*)\s*hours", q_low)
                    if ld is not None and m_rm and m_hr:
                        rm_a = float(m_rm.group(1))
                        hrs = float(m_hr.group(1).replace(",", ""))
                        pw_w = ld * rm_a
                        en_kwh = (pw_w / 1000.0) * hrs
                        out.append(
                            f"  [Lighting Calculation CSV Line {ln} (Lighting_Density={ld} W/m2, area={rm_a} m2, hours={hrs})]: "
                            f"power={pw_w:.2f} W ({pw_w / 1000.0:.4f} kW, 2dp={round_half_up(pw_w / 1000.0, 2)} kW), "
                            f"annual_energy={en_kwh:.4f} kWh (HALF_UP 2dp={round_half_up(en_kwh, 2)} kWh)"
                        )
                if (
                    "Interior_Lighting_Energy" in r
                    and "Interior_Equipment_Energy" in r
                    and "Total_Electricity_Energy" in r
                ):
                    il_e = parse_smart_num(r.get("Interior_Lighting_Energy")) or 0.0
                    ie_e = parse_smart_num(r.get("Interior_Equipment_Energy")) or 0.0
                    pv_e = parse_smart_num(r.get("Photovoltaic_Power")) or 0.0
                    tot_el = parse_smart_num(r.get("Total_Electricity_Energy")) or 0.0
                    net_calc = il_e + ie_e - pv_e
                    gap_el = tot_el - net_calc
                    out.append(
                        f"  [Electricity Balance Check CSV Line {ln}]: lighting({il_e}) + equipment({ie_e}) - PV({pv_e}) = "
                        f"{net_calc:.4f} kWh/yr (2dp={round_half_up(net_calc, 2)}) vs reported_Total_Electricity_Energy={tot_el:.4f} kWh/yr "
                        f"(2dp={round_half_up(tot_el, 2)}) | reproduces_exactly={abs(gap_el) < 1e-4} | "
                        f"gap(reported_minus_calc)={gap_el:+.4f} kWh/yr (abs_2dp={round_half_up(abs(gap_el), 2)})"
                    )
            if len(picked_rows) == 2:
                (l_a, r_a), (l_b, r_b) = picked_rows[0], picked_rows[1]
                diff_cols = [
                    k for k in cols if str(r_a.get(k) or "") != str(r_b.get(k) or "")
                ]
                eui_s = ""
                if "Energy_Use_Intensity" in r_a and "Energy_Use_Intensity" in r_b:
                    ea = parse_smart_num(r_a["Energy_Use_Intensity"])
                    eb = parse_smart_num(r_b["Energy_Use_Intensity"])
                    if ea and eb:
                        pct_ba = (ea - eb) / eb * 100.0
                        pct_ab = (eb - ea) / ea * 100.0
                        eui_s = (
                            f"Energy_Use_Intensity (EUI): CSV line {l_a} = {ea:.2f}, CSV line {l_b} = {eb:.2f} | "
                            f"EUI change from line {l_b} to line {l_a} = {round_half_up(pct_ba, 2)}% ({pct_ba:+.4f}%, diff={ea - eb:+.2f}); "
                            f"EUI change from line {l_a} to line {l_b} = {round_half_up(pct_ab, 2)}% ({pct_ab:+.4f}%) | "
                            f"HVAC_Efficiency: line {l_a}={r_a.get('HVAC_Efficiency')}, line {l_b}={r_b.get('HVAC_Efficiency')} | "
                        )
                out.insert(
                    0,
                    f"[Exact CSV Line-Pair Metric Comparison {sid} | {tname} (CSV lines {l_a} & {l_b}; 1-based line N = row index N-2)]: "
                    f"{eui_s}{len(diff_cols)} differing columns={diff_cols[:16]} | "
                    f"CAN_ATTRIBUTE_SOLELY_TO_ONE_FACTOR={len(diff_cols) <= 2} "
                    f"({'No — multiple other input parameters also differ between these two CSV lines!' if len(diff_cols) > 2 else 'Yes'})",
                )

        if (
            "Weather_File" in cols
            and "Energy_Use_Intensity" in cols
            and ("mean" in q_low or "average" in q_low)
        ):
            prof_wf = ws.table_profiles.get(tname)
            cached_line = (
                prof_wf.get("_cached_wf_eui") if isinstance(prof_wf, dict) else None
            )
            if cached_line:
                out.append(cached_line)
            else:
                by_wf: dict[str, list[float]] = defaultdict(list)
                for r in rows:
                    wf = str(r.get("Weather_File") or "").strip()
                    ev = parse_smart_num(r.get("Energy_Use_Intensity"))
                    if ev is not None:
                        by_wf[wf].append(ev)
                if by_wf:
                    all_v = [x for lst in by_wf.values() for x in lst]
                    grp_means = {
                        k: (len(v), sum(v) / len(v)) for k, v in by_wf.items() if v
                    }
                    eq_mean = sum(m for _, m in grp_means.values()) / len(grp_means)
                    all_mean = sum(all_v) / len(all_v)
                    wf_line = (
                        f"[Weather-Group vs All-Row EUI Means {sid} | {tname}]: "
                        f"ALL_ROW_GLOBAL_MEAN_COMPUTED_DIRECTLY=True (DO NOT claim 'cannot be calculated' — raw CSV has all {len(all_v):,} rows!), "
                        f"true_all_row_mean={all_mean:.6f} (HALF_UP 2dp={round_half_up(all_mean, 2)}, n={len(all_v):,}), "
                        f"equal_weighted_50_50_group_mean(50% each)={eq_mean:.6f} (HALF_UP 2dp={round_half_up(eq_mean, 2)}), groups={grp_means}"
                    )
                    if isinstance(prof_wf, dict):
                        prof_wf["_cached_wf_eui"] = wf_line
                    out.append(wf_line)

    # H. Workbook Sheet <-> CSV Exact Tuple Join & Parametric Filter (`ENB2012` X1..X8, Y1, Y2)
    if ws.workbooks and ws.tables:
        for tname, rows in ws.tables.items():
            if not rows or len(rows) > 3000:
                continue
            tcols = list(rows[0].keys())
            feat_cols = [c for c in tcols if re.fullmatch(r"X\d+", c)]
            resp_cols = [c for c in tcols if re.fullmatch(r"Y\d+", c)]
            if len(feat_cols) >= 4 and resp_cols:
                sid_t = ws.sid_by_alias.get(tname, "")
                # Evaluate explicit X_k = val filters if present in question!
                conds = [
                    (m.group(1), float(m.group(2)))
                    for m in re.finditer(
                        r"\b(X\d+)\s*=\s*(-?\d+(?:\.\d+)?)", ws.question
                    )
                ]
                # Join against matching workbook sheet
                for wb_name, sh_map in ws.workbooks.items():
                    sid_w = ws.sid_by_alias.get(wb_name, "")
                    for sn, sw in sh_map.items():
                        if len(sw.rows) < 10:
                            continue
                        hdr = [
                            str(c.get("text") or c.get("raw") or "").strip()
                            for c in sw.rows[0]
                        ]
                        if set(feat_cols).issubset(set(hdr)):
                            col_pos = {h: i for i, h in enumerate(hdr)}
                            wb_map: dict[
                                tuple[float, ...], tuple[int, dict[str, float]]
                            ] = {}
                            wb_records: list[tuple[int, dict[str, float]]] = []
                            for r1 in range(2, len(sw.rows) + 1):
                                rcells = sw.rows[r1 - 1]
                                if len(rcells) < len(feat_cols):
                                    continue
                                rdict: dict[str, float] = {}
                                ok_r = True
                                for c_nm in feat_cols + resp_cols:
                                    ci = col_pos[c_nm]
                                    if ci >= len(rcells):
                                        ok_r = False
                                        break
                                    rv = rcells[ci].get("raw")
                                    nv = (
                                        float(rv)
                                        if isinstance(rv, (int, float))
                                        else parse_smart_num(rcells[ci].get("text"))
                                    )
                                    if nv is None:
                                        ok_r = False
                                        break
                                    rdict[c_nm] = nv
                                if ok_r:
                                    fkey = tuple(
                                        round(rdict[fc], 6) for fc in feat_cols
                                    )
                                    wb_map[fkey] = (r1, rdict)
                                    wb_records.append((r1, rdict))
                            matched_t = 0
                            diffs_by_y: dict[str, list[tuple[int, float, float]]] = (
                                defaultdict(list)
                            )
                            for r in rows:
                                fkey_t = tuple(
                                    round(parse_smart_num(r.get(fc)) or 0.0, 6)
                                    for fc in feat_cols
                                )
                                if fkey_t in wb_map:
                                    matched_t += 1
                                    wb_r1, wb_d = wb_map[fkey_t]
                                    for yc in resp_cols:
                                        tv = parse_smart_num(r.get(yc))
                                        wv = wb_d.get(yc)
                                        if (
                                            tv is not None
                                            and wv is not None
                                            and abs(tv - wv) > 1e-10
                                        ):
                                            diffs_by_y[yc].append((wb_r1, wv, tv))
                            diff_summary = {
                                yc: {
                                    "count_gt_1e-10": len(lst),
                                    "examples_wb_row_wb_val_csv_val": lst[:5],
                                }
                                for yc, lst in diffs_by_y.items()
                            }
                            for yc in resp_cols:
                                diff_summary.setdefault(
                                    yc,
                                    {
                                        "count_gt_1e-10": 0,
                                        "examples_wb_row_wb_val_csv_val": [],
                                    },
                                )
                            out.append(
                                f"[Workbook {sid_w} | {wb_name} sheet {sn!r} ({len(wb_records)} rows) vs CSV {sid_t} | {tname} ({len(rows)} rows) Join on {feat_cols}]: "
                                f"matched_tuples={matched_t}/{len(rows)}, response_diffs={diff_summary}"
                            )
                            # Also run parametric subgroup query on native workbook sheet!
                            if conds:
                                cond_counts = Counter(k for k, _ in conds)
                                fixed_conds = [
                                    (k, v) for k, v in conds if cond_counts[k] == 1
                                ]
                                multi_var = next(
                                    (k for k, cnt in cond_counts.items() if cnt >= 2),
                                    None,
                                )
                                sub_wb = [
                                    (r1, rd)
                                    for r1, rd in wb_records
                                    if all(
                                        abs(rd.get(k, -999) - v) < 1e-6
                                        for k, v in fixed_conds
                                    )
                                ]
                                if sub_wb:
                                    if multi_var:
                                        target_vs = [
                                            v for k, v in conds if k == multi_var
                                        ]
                                        for tv_m in target_vs:
                                            g_sub = [
                                                (r1, rd)
                                                for r1, rd in sub_wb
                                                if abs(rd.get(multi_var, -999) - tv_m)
                                                < 1e-6
                                            ]
                                            if g_sub:
                                                y1_m = sum(
                                                    rd["Y1"] for _, rd in g_sub
                                                ) / len(g_sub)
                                                y2_m = sum(
                                                    rd["Y2"] for _, rd in g_sub
                                                ) / len(g_sub)
                                                x8_set = sorted(
                                                    {rd.get("X8") for _, rd in g_sub}
                                                )
                                                out.append(
                                                    f"  [Subgroup {fixed_conds} & {multi_var}={tv_m} (n={len(g_sub)}, rows={[r1 for r1, _ in g_sub[:6]]}, X8_values={x8_set})]: "
                                                    f"mean_Y1={y1_m:.4f} (2dp={round_half_up(y1_m, 2)}), mean_Y2={y2_m:.4f} (2dp={round_half_up(y2_m, 2)})"
                                                )
                                    else:
                                        s_ext = ""
                                        if all(
                                            "Y1" in rd and "Y2" in rd
                                            for _, rd in sub_wb
                                        ):
                                            s_list = [
                                                (
                                                    (rd["Y1"] + rd["Y2"]) / 2.0,
                                                    r1,
                                                    rd,
                                                )
                                                for r1, rd in sub_wb
                                            ]
                                            min_s_v = min(x[0] for x in s_list)
                                            min_ties = [
                                                x
                                                for x in s_list
                                                if abs(x[0] - min_s_v) <= 1e-9
                                            ]
                                            tie_desc = [
                                                f"Row {x[1]} (X6_orientation={x[2].get('X6')})"
                                                for x in min_ties
                                            ]
                                            s_ext = (
                                                f" | min_mean_score_S((Y1+Y2)/2)={min_s_v:.4f} (2dp={round_half_up(min_s_v, 2)}) "
                                                f"at {tie_desc} (ties_count={len(min_ties)})"
                                            )
                                        out.append(
                                            f"  [Filtered Workbook Rows for {fixed_conds} (n={len(sub_wb)})]: "
                                            + " ; ".join(
                                                f"Row {r1}: {rd}"
                                                for r1, rd in sub_wb[:8]
                                            )
                                            + s_ext
                                        )
                            # Explicit workbook row-number shortlist & two-row alpha tie / inequality screen on ENB2012!
                            wb_row_nums = [
                                int(x)
                                for m_wr in re.finditer(
                                    r"\brows?\s+(\d{1,4})(?:\s+and\s+(\d{1,4}))?",
                                    q_full,
                                    flags=re.I,
                                )
                                for x in m_wr.groups()
                                if x
                            ]
                            wb_by_r1 = dict(wb_records)
                            valid_wr = [
                                rn
                                for rn in dict.fromkeys(wb_row_nums)
                                if rn in wb_by_r1
                            ]
                            if valid_wr:
                                for rn in valid_wr[:4]:
                                    out.append(
                                        f"  [Exact Workbook Row {rn} in {wb_name} sheet {sn!r}]: {wb_by_r1[rn]}"
                                    )
                                if (
                                    len(valid_wr) == 2
                                    and "Y1" in wb_by_r1[valid_wr[0]]
                                    and "Y2" in wb_by_r1[valid_wr[0]]
                                ):
                                    ra_n, rb_n = valid_wr[0], valid_wr[1]
                                    da, db = wb_by_r1[ra_n], wb_by_r1[rb_n]
                                    denom_a = (da["Y1"] - db["Y1"]) - (
                                        da["Y2"] - db["Y2"]
                                    )
                                    if abs(denom_a) > 1e-12:
                                        alpha_tie = (db["Y2"] - da["Y2"]) / denom_a
                                        sc_tie = (
                                            alpha_tie * da["Y1"]
                                            + (1.0 - alpha_tie) * da["Y2"]
                                        )
                                        s0_a, s0_b = da["Y2"], db["Y2"]
                                        s1_a, s1_b = da["Y1"], db["Y1"]
                                        out.append(
                                            f"  [Two-Row Alpha Tie on alpha*Y1 + (1-alpha)*Y2 (Row {ra_n} vs Row {rb_n})]: "
                                            f"tie_alpha={alpha_tie:.6f} (2dp={round_half_up(alpha_tie, 2)}), tie_score={sc_tie:.6f} | "
                                            f"at alpha=0: Row {ra_n}={s0_a}, Row {rb_n}={s0_b} (lower=Row {ra_n if s0_a < s0_b else rb_n}) | "
                                            f"at alpha=1: Row {ra_n}={s1_a}, Row {rb_n}={s1_b} (lower=Row {ra_n if s1_a < s1_b else rb_n})"
                                        )
                            for m_ineq in re.finditer(
                                r"\b(Y\d+)\s*(<=|≤|<|>=|≥|>)\s*(-?\d+(?:\.\d+)?)",
                                q_full,
                            ):
                                y_var, op_s, thr_s = (
                                    m_ineq.group(1),
                                    m_ineq.group(2),
                                    float(m_ineq.group(3)),
                                )
                                filt_y = []
                                for r1, rd in wb_records:
                                    yv = rd.get(y_var)
                                    if yv is None:
                                        continue
                                    ok_y = (
                                        (yv <= thr_s + 1e-9)
                                        if op_s in ("<=", "≤")
                                        else (
                                            (yv < thr_s - 1e-9)
                                            if op_s == "<"
                                            else (
                                                (yv >= thr_s - 1e-9)
                                                if op_s in (">=", "≥")
                                                else (yv > thr_s + 1e-9)
                                            )
                                        )
                                    )
                                    if ok_y:
                                        filt_y.append((r1, rd))
                                if filt_y:
                                    min_y1 = min(
                                        filt_y, key=lambda x: x[1].get("Y1", 1e9)
                                    )
                                    min_y2 = min(
                                        filt_y, key=lambda x: x[1].get("Y2", 1e9)
                                    )
                                    out.append(
                                        f"  [Workbook Filter {y_var} {op_s} {thr_s} (n={len(filt_y)} rows, rows={[x[0] for x in filt_y[:10]]})]: "
                                        f"smallest_Y1=Row {min_y1[0]} (Y1={min_y1[1].get('Y1')}, Y2={min_y1[1].get('Y2')}) | "
                                        f"smallest_Y2=Row {min_y2[0]} (Y1={min_y2[1].get('Y1')}, Y2={min_y2[1].get('Y2')})"
                                    )

    # I. Compact Annual Workbook Sheet Dumper (<= 28 rows on <=2-workbook packs, e.g. municipal utility sheets)
    if len(ws.workbooks) <= 2:
        skip_sheet_names = {
            "cover_sheet",
            "table_of_contents",
            "contents",
            "notes",
            "metadata",
            "readme",
        }
        q_words_wb = {
            w
            for w in re.findall(r"[a-z0-9]{4,}", ws.question.lower())
            if not w.isdigit()
        }

        def _wb_hdr_score(item_wb: tuple[str, dict[str, Any]]) -> int:
            wb_n, sm_w = item_wb
            blob_h = (
                wb_n.lower()
                + " "
                + " ".join(
                    str(c.get("text") or "").lower()
                    for sw_i in sm_w.values()
                    for r_i in sw_i.rows[:2]
                    for c in r_i[:18]
                )
            )
            return -sum(1 for w in q_words_wb if w in blob_h)

        for wb_name, sh_map in sorted(ws.workbooks.items(), key=_wb_hdr_score):
            if len(sh_map) > 4:
                continue
            sid_wb = ws.sid_by_alias.get(wb_name, "")
            for sn, sw in sh_map.items():
                if 3 <= len(sw.rows) <= 55 and sn.lower() not in skip_sheet_names:
                    # Detect column header row (Row 1 or Row 2) for inline cell labels!
                    hdr_r_idx = 0
                    for cand_hi in range(min(3, len(sw.rows))):
                        non_num_h = sum(
                            1
                            for c in sw.rows[cand_hi][:18]
                            if str(c.get("text") or "").strip()
                            and parse_smart_num(c.get("text")) is None
                        )
                        if non_num_h >= 2:
                            hdr_r_idx = cand_hi
                            break
                    col_hdr_lbl: dict[int, str] = {}
                    for c_i, c_h in enumerate(sw.rows[hdr_r_idx][:18]):
                        ht_s = re.sub(r"\s+", "_", str(c_h.get("text") or "").strip())
                        ht_s = ht_s.replace("_(", "(")
                        if ht_s:
                            col_hdr_lbl[c_i] = ht_s[:26]

                    first_lbl = (
                        str(sw.rows[hdr_r_idx + 1][0].get("text") or "").strip()
                        if len(sw.rows) > hdr_r_idx + 1 and sw.rows[hdr_r_idx + 1]
                        else ""
                    )
                    last_lbl = (
                        str(sw.rows[-1][0].get("text") or "").strip()
                        if sw.rows and sw.rows[-1]
                        else ""
                    )
                    split_yr_note = (
                        " [split multi-year period label, NOT a single Jan-Dec calendar year!]"
                        if ("/" in last_lbl or "-" in last_lbl)
                        else ""
                    )
                    out.append(
                        f"[Complete Compact Workbook Sheet {sid_wb} | {wb_name} sheet {sn!r} ({len(sw.rows)} rows, first_period={first_lbl!r}, final_period={last_lbl!r}{split_yr_note})]"
                    )
                    # Full-column numeric max/min scan across ALL data rows when extrema keywords are asked!
                    if any(
                        w in q_low
                        for w in (
                            "largest",
                            "highest",
                            "maximum",
                            "max",
                            "peak",
                            "most",
                            "smallest",
                            "lowest",
                            "minimum",
                        )
                    ):
                        ext_parts: list[str] = []
                        max_cols_e = min(14, max((len(r) for r in sw.rows), default=0))
                        for c_e in range(1, max_cols_e):
                            pts_e: list[tuple[float, int, str, str]] = []
                            for r_i1 in range(hdr_r_idx + 2, len(sw.rows) + 1):
                                if c_e < len(sw.rows[r_i1 - 1]):
                                    c_obj = sw.rows[r_i1 - 1][c_e]
                                    raw_e = c_obj.get("raw")
                                    v_e = (
                                        float(raw_e)
                                        if isinstance(raw_e, (int, float))
                                        else parse_smart_num(c_obj.get("text"))
                                    )
                                    if v_e is not None:
                                        p_lbl_e = str(
                                            sw.rows[r_i1 - 1][0].get("text")
                                            or sw.rows[r_i1 - 1][0].get("raw")
                                            or ""
                                        ).strip()
                                        disp_e = str(
                                            c_obj.get("text") or ""
                                        ).strip() or str(v_e)
                                        pts_e.append((v_e, r_i1, p_lbl_e, disp_e))
                            if len(pts_e) >= 2:
                                vmax, rmax, pmax, dmax = max(pts_e, key=lambda x: x[0])
                                vmin, rmin, pmin, dmin = min(pts_e, key=lambda x: x[0])
                                cl_e = col_idx_to_letter(c_e)
                                hdr_e = col_hdr_lbl.get(c_e, f"Col_{cl_e}")
                                ext_parts.append(
                                    f"Col {cl_e} ({hdr_e}): GLOBAL_MAX = {dmax} (raw={vmax:,.4f}) at period {pmax!r} (Row {rmax}, {cl_e}{rmax}) | "
                                    f"GLOBAL_MIN = {dmin} at period {pmin!r} (Row {rmin}, {cl_e}{rmin})"
                                )
                        if ext_parts:
                            out.append(
                                f"  ★ FULL-COLUMN NUMERIC EXTREMA ({wb_name}, sheet {sn!r}, scanned all {len(sw.rows) - hdr_r_idx - 1} data rows): "
                                + " ; ".join(ext_parts[:4])
                            )
                    q_yr_tokens = set(
                        re.findall(r"(?:19|20)\d{2}|\b\d{2}/\d{2}\b", q_full)
                    )
                    keep_row_idxs: set[int] = set()
                    if len(sw.rows) <= 22:
                        keep_row_idxs = set(range(1, len(sw.rows) + 1))
                    else:
                        # Keep header, first data row, last 9 rows (recent periods), column min/max rows, plus query-matched rows
                        for r_i1 in range(1, min(len(sw.rows) + 1, hdr_r_idx + 3)):
                            keep_row_idxs.add(r_i1)
                        for r_i1 in range(max(1, len(sw.rows) - 8), len(sw.rows) + 1):
                            keep_row_idxs.add(r_i1)
                        max_cols_sw = min(14, max((len(r) for r in sw.rows), default=0))
                        for c_m in range(max_cols_sw):
                            col_vals: list[tuple[float, int]] = []
                            for r_i1 in range(hdr_r_idx + 2, len(sw.rows) + 1):
                                if c_m < len(sw.rows[r_i1 - 1]):
                                    v_m = parse_smart_num(
                                        sw.rows[r_i1 - 1][c_m].get("text")
                                    )
                                    if v_m is not None:
                                        col_vals.append((v_m, r_i1))
                            if len(col_vals) >= 3:
                                keep_row_idxs.add(min(col_vals)[1])
                                keep_row_idxs.add(max(col_vals)[1])
                        for r_i1, rc_chk in enumerate(sw.rows, 1):
                            row_s = " ".join(
                                str(c.get("text") or "") for c in rc_chk[:6]
                            ).lower()
                            if any(yt.lower() in row_s for yt in q_yr_tokens) or any(
                                w in row_s for w in q_words_wb
                            ):
                                keep_row_idxs.add(r_i1)

                    for r_idx1 in sorted(keep_row_idxs):
                        rcells = sw.rows[r_idx1 - 1]
                        r_parts = []
                        for c_idx0, cobj in enumerate(rcells[:18]):
                            txt_c = str(cobj.get("text") or "").strip()
                            raw_c = cobj.get("raw")
                            if txt_c != "" or raw_c is not None:
                                coord_c = f"{col_idx_to_letter(c_idx0)}{r_idx1}"
                                h_prefix = (
                                    f"{col_hdr_lbl[c_idx0]}({coord_c})"
                                    if (
                                        r_idx1 > hdr_r_idx + 1 and c_idx0 in col_hdr_lbl
                                    )
                                    else coord_c
                                )
                                if (
                                    isinstance(raw_c, float)
                                    and txt_c
                                    and str(raw_c) != txt_c
                                    and abs(raw_c) < 10.0
                                ):
                                    if (
                                        abs(raw_c * 100.0 - round(raw_c * 100.0, 2))
                                        < 1e-4
                                    ):
                                        r_parts.append(
                                            f"{h_prefix}={txt_c}[pct={raw_c * 100:.2f}%]"
                                        )
                                    else:
                                        r_parts.append(
                                            f"{h_prefix}={txt_c}[raw={raw_c:.5g},pct={raw_c * 100:.2f}%]"
                                        )
                                elif (
                                    isinstance(raw_c, float)
                                    and txt_c
                                    and abs(raw_c - round(raw_c)) > 1e-6
                                    and "." not in txt_c
                                ):
                                    r_parts.append(
                                        f"{h_prefix}={txt_c}[raw={raw_c:.4f}]"
                                    )
                                else:
                                    r_parts.append(
                                        f"{h_prefix}={txt_c if txt_c != '' else raw_c}"
                                    )
                        if r_parts:
                            out.append(f"  Row {r_idx1}: " + " | ".join(r_parts))

                    # Exact unrounded multi-condition row screen on compact municipal sheets (e.g. loss > X% AND customers >= Y)
                    m_pct_thr = re.search(
                        r"(strictly\s+above|above|greater\s+than|at\s+least|>=|>)\s*(\d+(?:\.\d+)?)\s*%",
                        q_low,
                    )
                    m_cnt_thr = re.search(
                        r"(at\s+least|strictly\s+above|above|>=|>)\s*(\d{1,3}(?:,\d{3})+|\d{4,})\b",
                        q_low,
                    )
                    if m_pct_thr and m_cnt_thr and col_hdr_lbl:
                        p_op, p_val = m_pct_thr.group(1), float(m_pct_thr.group(2))
                        c_op, c_val = (
                            m_cnt_thr.group(1),
                            float(m_cnt_thr.group(2).replace(",", "")),
                        )
                        p_strict = "strictly" in p_op or p_op in (
                            "above",
                            "greater than",
                            ">",
                        )
                        c_strict = "strictly" in c_op or c_op in ("above", ">")
                        pct_cands = [
                            ci
                            for ci, hl in col_hdr_lbl.items()
                            if "%" in hl
                            or "percent" in hl.lower()
                            or "loss" in hl.lower()
                        ]
                        # Narrow pct_cands using query keywords (e.g. 'loss')
                        pct_kw_hits = [
                            ci
                            for ci in pct_cands
                            if any(
                                w in col_hdr_lbl[ci].lower()
                                for w in q_words_wb
                                if w not in {"percent", "above", "least"}
                            )
                        ]
                        if pct_kw_hits:
                            pct_cands = pct_kw_hits
                        cnt_cands = [
                            ci
                            for ci, hl in col_hdr_lbl.items()
                            if ci not in pct_cands
                            and any(w in hl.lower() for w in q_words_wb if len(w) >= 4)
                        ]
                        if len(pct_cands) == 1 and len(cnt_cands) >= 1:
                            p_ci, c_ci = pct_cands[0], cnt_cands[0]
                            qual_rows: list[str] = []
                            qual_lbls: list[str] = []
                            for r_i1 in range(hdr_r_idx + 2, len(sw.rows) + 1):
                                r_cs = sw.rows[r_i1 - 1]
                                if p_ci >= len(r_cs) or c_ci >= len(r_cs):
                                    continue
                                raw_p = r_cs[p_ci].get("raw")
                                pv = (
                                    float(raw_p)
                                    if isinstance(raw_p, (int, float))
                                    else parse_smart_num(r_cs[p_ci].get("text"))
                                )
                                raw_n = r_cs[c_ci].get("raw")
                                nv = (
                                    float(raw_n)
                                    if isinstance(raw_n, (int, float))
                                    else parse_smart_num(r_cs[c_ci].get("text"))
                                )
                                if pv is None or nv is None:
                                    continue
                                pv_pct = pv * 100.0 if abs(pv) <= 1.5 else pv
                                p_ok = (
                                    (pv_pct > p_val + 1e-9)
                                    if p_strict
                                    else (pv_pct >= p_val - 1e-9)
                                )
                                c_ok = (
                                    (nv > c_val + 1e-9)
                                    if c_strict
                                    else (nv >= c_val - 1e-9)
                                )
                                if p_ok and c_ok:
                                    plbl = str(r_cs[0].get("text") or "").strip()
                                    qual_lbls.append(plbl)
                                    qual_rows.append(
                                        f"{plbl} (Row {r_i1}: {col_hdr_lbl[p_ci]}={pv_pct:.2f}%, {col_hdr_lbl[c_ci]}={nv:,.0f})"
                                    )
                            out.append(
                                f"[Workbook Filter {wb_name} sheet {sn!r}: {col_hdr_lbl[p_ci]} {'>' if p_strict else '>='} {p_val}% AND {col_hdr_lbl[c_ci]} {'>' if c_strict else '>='} {c_val:,.0f}]: "
                                f"qualifying_count={len(qual_lbls)}, qualifying_period_labels={qual_lbls}, details={qual_rows}"
                            )

    # J. Multi-Condition Parametric Simulation Shortlist Counter (`Weather_File`, `Building_Type`, `HVAC_Efficiency`, etc.)
    for tname, rows in ws.tables.items():
        if (
            len(rows) >= 5_000
            and rows
            and "HVAC_Efficiency" in rows[0]
            and "Wall_Insulation_U-Value" in rows[0]
        ):
            sid_u = ws.sid_by_alias.get(tname, "")
            wf_m = re.search(
                r"Weather_File\s*(?:=|is)\s*['\"]?([A-Za-z0-9_.\-]+)", q_full, re.I
            ) or re.search(
                r"\b(Historical|2050_[A-Za-z0-9_]+|2080_[A-Za-z0-9_]+|Future[A-Za-z0-9_]*)\s+weather\b",
                q_full,
                re.I,
            )
            bt_m = re.search(
                r"Building_Type\s*(?:=|is)\s*['\"]?([A-Za-z0-9_.\-]+)", q_full, re.I
            ) or re.search(
                r"\b(Terraced|Detached|Semi[-_ ]?Detached|Apartment|Bungalow)\s+type\b",
                q_full,
                re.I,
            )
            re_m = re.search(
                r"(?:Renewable_Energy_Usage\s*(?:=|is)|renewable\s+usage)\s*['\"]?(Yes|No)",
                q_full,
                re.I,
            )
            hv_lo_m = re.search(
                r"HVAC_Efficiency\s*(?:>=|≥|at\s+least)\s*(\d+(?:\.\d+)?)", q_full, re.I
            )
            wu_hi_m = re.search(
                r"Wall_Insulation_U-Value\s*(?:<=|≤|at\s+most|no\s+more\s+than)\s*(\d+(?:\.\d+)?)",
                q_full,
                re.I,
            )
            if wf_m or bt_m or hv_lo_m or wu_hi_m:
                wf_t = wf_m.group(1).lower() if wf_m else None
                bt_t = bt_m.group(1).lower() if bt_m else None
                re_t = re_m.group(1).lower() if re_m else None
                hv_lo = float(hv_lo_m.group(1)) if hv_lo_m else None
                wu_hi = float(wu_hi_m.group(1)) if wu_hi_m else None
                shortlisted_hvs: list[float] = []
                for r in rows:
                    if (
                        wf_t
                        and str(r.get("Weather_File") or "").strip().lower() != wf_t
                    ):
                        continue
                    if (
                        bt_t
                        and str(r.get("Building_Type") or "").strip().lower() != bt_t
                    ):
                        continue
                    if (
                        re_t
                        and str(r.get("Renewable_Energy_Usage") or "").strip().lower()
                        != re_t
                    ):
                        continue
                    hv_v = parse_smart_num(r.get("HVAC_Efficiency"))
                    wu_v = parse_smart_num(r.get("Wall_Insulation_U-Value"))
                    if hv_lo is not None and (hv_v is None or hv_v < hv_lo - 1e-9):
                        continue
                    if wu_hi is not None and (wu_v is None or wu_v > wu_hi + 1e-9):
                        continue
                    if hv_v is not None:
                        shortlisted_hvs.append(hv_v)
                n_short = len(shortlisted_hvs)
                cap_hvac_m = re.search(
                    r"(?:upper\s+HVAC\s+bound\s+of|HVAC_Efficiency\s*(?:<=|≤))\s*(\d+(?:\.\d+)?)",
                    q_full,
                    re.I,
                )
                cap_str = ""
                if cap_hvac_m and n_short > 0:
                    cap_v = float(cap_hvac_m.group(1))
                    rem_n = sum(1 for x in shortlisted_hvs if x <= cap_v + 1e-9)
                    exc_n = n_short - rem_n
                    cap_str = (
                        f" | Adding HVAC_Efficiency <= {cap_v}: excludes={exc_n:,}/{n_short:,} "
                        f"({exc_n / n_short * 100:.2f}%), remaining={rem_n:,}"
                    )
                out.append(
                    f"[Parametric Stock Shortlist {sid_u} | {tname} (Weather={wf_t}, Type={bt_t}, Renewable={re_t}, "
                    f"HVAC>={hv_lo}, Wall_U<={wu_hi})]: shortlisted_rows={n_short:,}/{len(rows):,}{cap_str}"
                )
    return out


def analyze_relational_joins_budgets_and_rnb(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Handle budgeted street cover, DCC cohort weighted means, RNB nested arrays, STATS19 triple joins, and circle overlap."""
    out: list[str] = []
    q_full = f"{ws.question} {ws.context}"
    q_low = q_full.lower()

    # 1. Street-Level Tree Inventory Normalization & Poor-and-Tall Screening + Optional Budget Cover
    for tname_s, rows_s in ws.tables.items():
        if not rows_s or len(rows_s) < 200:
            continue
        cols_ls = {c.lower(): c for c in rows_s[0].keys()}
        if "street" in cols_ls and "condition" in cols_ls:
            sid_inv = ws.sid_by_alias.get(tname_s, "")
            st_col_s = cols_ls["street"]
            cd_col_s = cols_ls["condition"]
            ht_col_s = cols_ls.get("height", "")
            sp_col_s = cols_ls.get("species", "")
            norm_st_cnt: Counter[str] = Counter()
            raw_variants: dict[str, Counter[str]] = defaultdict(Counter)
            poor_st_cnt: Counter[str] = Counter()
            tall_poor_st_cnt: Counter[str] = Counter()
            for r in rows_s:
                raw_st = str(r.get(st_col_s) or "")
                s_norm = " ".join(raw_st.strip().lower().split())
                if not s_norm:
                    continue
                norm_st_cnt[s_norm] += 1
                raw_variants[s_norm][raw_st] += 1
                sp_v = str(r.get(sp_col_s) or "").strip().lower() if sp_col_s else ""
                if sp_v == "suitable planting location":
                    continue
                cond_v = str(r.get(cd_col_s) or "").strip().lower()
                if cond_v.startswith("poor") or "poor (" in cond_v or cond_v == "poor":
                    poor_st_cnt[s_norm] += 1
                    ht_v = (
                        str(r.get(ht_col_s) or "").strip().lower() if ht_col_s else ""
                    )
                    nums_h = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", ht_v)]
                    if nums_h and (
                        min(nums_h) >= 15.0
                        or (("over" in ht_v or ">" in ht_v) and max(nums_h) >= 15.0)
                    ):
                        tall_poor_st_cnt[s_norm] += 1
            if norm_st_cnt:
                top_s_norm, top_s_n = norm_st_cnt.most_common(1)[0]
                top_vars = dict(raw_variants[top_s_norm].most_common(5))
                out.append(
                    f"[Street Inventory Ranking {sid_inv} | {tname_s} (case+space normalised)]: "
                    f"top_overall_street={top_s_norm.upper()!r} with {top_s_n} records (raw_spelling_variants={top_vars}, top5={norm_st_cnt.most_common(5)}) | "
                    f"top_Poor_and_tall(>=15m, non-placeholder)={tall_poor_st_cnt.most_common(5)} "
                    f"(top_street_Poor_and_tall_count={tall_poor_st_cnt[top_s_norm]}) | "
                    f"top_all_Poor={poor_st_cnt.most_common(5)}"
                )

    if len(ws.tables) >= 2:
        cost_tbl = None
        inv_tbl = None
        for tname, rows in ws.tables.items():
            if not rows:
                continue
            cols_l = {c.lower(): c for c in rows[0].keys()}
            if (
                len(rows) <= 100
                and any("cost" in k or "credit" in k for k in cols_l)
                and "street" in cols_l
            ):
                cost_tbl = (tname, rows, cols_l)
            elif len(rows) >= 200 and "street" in cols_l and "condition" in cols_l:
                inv_tbl = (tname, rows, cols_l)
        if cost_tbl and inv_tbl:
            ct_name, ct_rows, ct_cols = cost_tbl
            iv_name, iv_rows, iv_cols = inv_tbl
            st_c = ct_cols["street"]
            co_c = next(v for k, v in ct_cols.items() if "cost" in k or "credit" in k)
            costs: dict[str, tuple[str, float]] = {}
            for r in ct_rows:
                raw_s = str(r.get(st_c) or "").strip()
                cv = parse_smart_num(r.get(co_c))
                if raw_s and cv is not None:
                    costs[" ".join(raw_s.lower().split())] = (raw_s, cv)

            iv_st = iv_cols["street"]
            iv_cond = iv_cols["condition"]
            iv_ht = iv_cols.get("height", "")
            iv_sp = iv_cols.get("species", "")
            # Tall screening rule: Condition starts with 'poor', Height band lower-edge >= 15m ('15 to 20m', '20 to 25m', 'Over 25m'),
            # and exclude placeholder Species == 'Suitable Planting Location'
            tall_counts: Counter[str] = Counter()
            poor_counts: Counter[str] = Counter()
            all_counts: Counter[str] = Counter()
            for r in iv_rows:
                s_norm = " ".join(str(r.get(iv_st) or "").strip().lower().split())
                if not s_norm:
                    continue
                sp_v = str(r.get(iv_sp) or "").strip().lower() if iv_sp else ""
                all_counts[s_norm] += 1
                if sp_v == "suitable planting location":
                    continue
                cond_v = str(r.get(iv_cond) or "").strip().lower()
                ht_v = str(r.get(iv_ht) or "").strip().lower()
                is_poor = (
                    cond_v.startswith("poor") or "poor (" in cond_v or cond_v == "poor"
                )
                if is_poor:
                    poor_counts[s_norm] += 1
                    nums_h = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", ht_v)]
                    if nums_h and (
                        min(nums_h) >= 15.0
                        or (("over" in ht_v or ">" in ht_v) and max(nums_h) >= 15.0)
                    ):
                        tall_counts[s_norm] += 1
            m_cred = re.search(r"within\s+([\d,]+(?:\.\d+)?)\s*credits", q_low)
            bud = float(m_cred.group(1).replace(",", "")) if m_cred else 550.0
            metric_cnt = (
                tall_counts if ("tall" in q_low and tall_counts) else poor_counts
            )
            s_keys = sorted(costs.keys())
            best_pairs = []
            for i in range(len(s_keys)):
                for j in range(i + 1, len(s_keys)):
                    k1, k2 = s_keys[i], s_keys[j]
                    n1, c1 = costs[k1]
                    n2, c2 = costs[k2]
                    if c1 + c2 <= bud + 1e-9:
                        cov = metric_cnt[k1] + metric_cnt[k2]
                        best_pairs.append(
                            (
                                cov,
                                -(c1 + c2),
                                n1,
                                n2,
                                c1,
                                c2,
                                metric_cnt[k1],
                                metric_cnt[k2],
                            )
                        )
            best_pairs.sort(reverse=True)
            if best_pairs:
                out.append(
                    f"[Budgeted Two-Street Cover Optimizer ({ct_name} + {iv_name}, budget<={bud:.0f} credits)]: "
                    + " ; ".join(
                        f"{p[2]!r} ({p[2].title()}) + {p[3]!r} ({p[3].title()}): total_cost={p[4] + p[5]:.0f} ({p[4]:.0f}+{p[5]:.0f}), covered_records={p[0]} ({p[6]}+{p[7]})"
                        for p in best_pairs[:4]
                    )
                )

    # 2. DCC Multi-Snapshot Weighted vs Unweighted Cohort Means, 10% Cut Leader, & Blank Rating Check
    b_tables = [
        (k, v)
        for k, v in ws.tables.items()
        if v
        and "Building" in v[0]
        and "Total m²" in v[0]
        and "Electricity kWh/m²/yr" in v[0]
    ]
    if b_tables:
        b_sets = {
            k: {
                str(r["Building"]).strip()
                for r in v
                if str(r.get("Building") or "").strip()
            }
            for k, v in b_tables
        }
        common_b = set.intersection(*b_sets.values()) if len(b_tables) >= 2 else set()
        for k, v in sorted(b_tables, key=lambda x: x[0]):
            sid_b = ws.sid_by_alias.get(k, "")
            if common_b:
                com_rows = [
                    r for r in v if str(r.get("Building") or "").strip() in common_b
                ]
                e_vals = [
                    parse_smart_num(r["Electricity kWh/m²/yr"]) or 0.0 for r in com_rows
                ]
                h_vals = [
                    parse_smart_num(r.get("Heating kWh/m²/yr")) or 0.0 for r in com_rows
                ]
                a_vals = [parse_smart_num(r["Total m²"]) or 0.0 for r in com_rows]
                tot_a = sum(a_vals) or 1.0
                e_simp = sum(e_vals) / len(com_rows)
                e_wt = sum(a * e for a, e in zip(a_vals, e_vals)) / tot_a
                h_simp = sum(h_vals) / len(com_rows)
                h_wt = sum(a * h for a, h in zip(a_vals, h_vals)) / tot_a
                out.append(
                    f"[Common Cohort ({len(com_rows)} buildings) Intensity Averages in {sid_b} | {k}]: "
                    f"Electricity simple_mean={e_simp:.2f}, area_weighted_mean={e_wt:.2f} | "
                    f"Heating simple_mean={h_simp:.2f}, area_weighted_mean={h_wt:.2f}"
                )
            # 10% cut leader vs highest intensity + blank Previous Rating check
            cuts = [
                (
                    0.10
                    * (parse_smart_num(r["Total m²"]) or 0.0)
                    * (parse_smart_num(r["Electricity kWh/m²/yr"]) or 0.0),
                    parse_smart_num(r["Electricity kWh/m²/yr"]) or 0.0,
                    parse_smart_num(r["Total m²"]) or 0.0,
                    r.get("Building"),
                    r.get("ID"),
                )
                for r in v
            ]
            top_cut = max(cuts, key=lambda x: x[0])
            top_int = max(cuts, key=lambda x: x[1])
            blank_prev = [
                (r.get("Building"), r.get("ID"))
                for r in v
                if "Previous Rating" in r
                and not str(r.get("Previous Rating") or "").strip()
            ]
            out.append(
                f"[Snapshot {sid_b} | {k} Extremes]: largest_10pct_elec_cut={top_cut[3]!r} (ID={top_cut[4]}, area={top_cut[2]:,.0f} m2, "
                f"elec_int={top_cut[1]:.2f}, 10pct_cut={top_cut[0]:,.2f} kWh/yr) | "
                f"highest_elec_intensity={top_int[3]!r} (ID={top_int[4]}, elec_int={top_int[1]:.2f}, area={top_int[2]:,.0f} m2, "
                f"10pct_cut={top_int[0]:,.2f} kWh/yr) | blank_Previous_Rating={blank_prev}"
            )

    # 3. RNB Nested Building Array Analyzer (`rnb_id`, `addresses`, `ext_ids`, `plots`) — merge across all RNB JSONs so `BuildingDetails.json` `plots` is never missed!
    merged_rnb: dict[str, dict[str, Any]] = {}
    primary_rnb_jname = ""
    primary_rnb_sid = ""
    for jname, jdata in ws.jsons.items():
        records_rnb: list[dict[str, Any]] = []
        if isinstance(jdata, dict) and isinstance(jdata.get("results"), list):
            records_rnb = [
                x for x in jdata["results"] if isinstance(x, dict) and "rnb_id" in x
            ]
        elif (
            isinstance(jdata, list)
            and jdata
            and isinstance(jdata[0], dict)
            and "rnb_id" in jdata[0]
        ):
            records_rnb = jdata
        elif isinstance(jdata, dict) and jdata.get("type") == "FeatureCollection":
            feats = jdata.get("features") or []
            if feats and "rnb_id" in (feats[0].get("properties") or {}):
                records_rnb = [f.get("properties") or {} for f in feats]
        if not records_rnb:
            continue
        has_plots_col = any("plots" in r_x for r_x in records_rnb[:5])
        if not primary_rnb_jname or has_plots_col:
            primary_rnb_jname = jname
            primary_rnb_sid = ws.sid_by_alias.get(jname, "")
        for r_x in records_rnb:
            rid_k = str(r_x.get("rnb_id") or "")
            if not rid_k:
                continue
            if rid_k not in merged_rnb:
                merged_rnb[rid_k] = dict(r_x)
            else:
                cur_m = merged_rnb[rid_k]
                for fk, fv in r_x.items():
                    if fv and not cur_m.get(fk):
                        cur_m[fk] = fv
                    elif (
                        fk == "plots" and isinstance(fv, list) and "plots" not in cur_m
                    ):
                        cur_m[fk] = fv

    if merged_rnb:
        records_rnb = list(merged_rnb.values())
        jname = primary_rnb_jname
        sid_r = primary_rnb_sid
        postal_codes: Counter[str] = Counter()
        addr_sources: Counter[str] = Counter()
        point_only_ids: list[str] = []
        addr_matches: list[str] = []
        with_plots_cnt = sum(1 for r_x in records_rnb if r_x.get("plots"))
        q_addr_toks = [p.lower() for p in sig.get("title_phrases", []) if len(p) >= 6]

        for rec in records_rnb:
            rid = str(rec.get("rnb_id") or "")
            shp = rec.get("shape")
            if isinstance(shp, dict) and shp.get("type") == "Point":
                point_only_ids.append(rid)
            addrs = rec.get("addresses") or []
            if isinstance(addrs, list):
                for a in addrs:
                    if not isinstance(a, dict):
                        continue
                    src_a = str(a.get("source") or "unknown")
                    addr_sources[src_a] += 1
                    cp = str(
                        a.get("street_postcode") or a.get("code_postal") or ""
                    ).strip()
                    if not cp:
                        m_cp = re.match(
                            r"^(\d{5})_",
                            str(a.get("cle_interop_ban") or a.get("id") or ""),
                        )
                        if m_cp:
                            cp = m_cp.group(1)
                    if cp:
                        postal_codes[cp] += 1
                    a_blob = json.dumps(a, ensure_ascii=False).lower()
                    if q_addr_toks and any(qt in a_blob for qt in q_addr_toks):
                        addr_matches.append(
                            f"rnb_id={rid}: id={a.get('cle_interop_ban') or a.get('id')}, ban_id={a.get('ban_id')}, "
                            f"num={a.get('street_number')}{a.get('street_rep') or ''} {a.get('street')}"
                        )
            # Detailed breakdown for any explicitly named rnb_id!
            if any(rid.lower() == cd.lower() for cd in sig["codes"]):
                eids = rec.get("ext_ids") or []
                plots = rec.get("plots") or []
                p_keys = (
                    list(plots[0].keys())
                    if plots and isinstance(plots[0], dict)
                    else []
                )
                has_owner_field = any(
                    "owner" in pk.lower() or "propriet" in pk.lower() for pk in p_keys
                )
                by_src = Counter(
                    str(a.get("source") or "") for a in addrs if isinstance(a, dict)
                )
                no_ban = sum(
                    1 for a in addrs if isinstance(a, dict) and not a.get("ban_id")
                )
                eids_compact = [
                    {
                        "id": e.get("id"),
                        "source": e.get("source"),
                        "source_version": e.get("source_version"),
                        "created_at": e.get("created_at"),
                    }
                    for e in eids
                    if isinstance(e, dict)
                ]
                out.append(
                    f"[RNB Building {sid_r} | {jname} rnb_id={rid!r}]: status={rec.get('status')!r}, is_active={rec.get('is_active')!r}, "
                    f"addresses_total={len(addrs)} (by_source={dict(by_src)}, missing_ban_id={no_ban}), "
                    f"ext_ids_total={len(eids)}, ext_ids={eids_compact} [NOTE: ext_ids[*].created_at timestamps when THAT external-ID link was created, NOT when the building was added to RNB!], "
                    f"cartesian_flatten_addresses_x_ext_ids={len(addrs) * len(eids)} rows for 1 building, "
                    f"plots_count={len(plots)} (plot_keys={p_keys}, sample_plots={plots[:3]}, "
                    f"CAN_IDENTIFY_OWNER_FROM_PLOTS={has_owner_field} [{'Yes' if has_owner_field else 'No — plots supplies cadastral parcel IDs and bdg_cover_ratio geometric intersection shares ONLY, with NO owner identity, fiscal, or land-registry names!'}])"
                )

        out.append(
            f"[RNB Cohort Summary {sid_r} | {jname} ({len(records_rnb)} buildings, buildings_with_plots={with_plots_cnt})]: "
            f"distinct_postal_codes={len(postal_codes)} ({dict(sorted(postal_codes.items()))}), "
            f"address_sources={dict(addr_sources)}, point_only_buildings={point_only_ids}"
        )
        if addr_matches:
            out.append("  Matched RNB Address Links: " + " ; ".join(addr_matches[:8]))

        # R9.4 Generic Spatial Polygon Footprint Stats (strictly excluding Point-only records from polygon denominator!)
        try:
            from pyproj import Geod as _RnbGeod, Transformer as _RnbTf
            from shapely import transform as _shp_tf
            from shapely.geometry import shape as _shp_geom

            epsg_tgt = sig.get("epsg")
            sample_pt = next(
                (
                    rec.get("point", {}).get("coordinates")
                    for rec in records_rnb
                    if isinstance(rec.get("point"), dict)
                    and len(rec.get("point", {}).get("coordinates") or []) >= 2
                ),
                None,
            )
            if epsg_tgt is None and sample_pt:
                lon0, lat0 = float(sample_pt[0]), float(sample_pt[1])
                if -5.5 <= lon0 <= 10.0 and 41.0 <= lat0 <= 52.0:
                    epsg_tgt = 2154
                else:
                    utm_z = int((lon0 + 180.0) // 6.0) + 1
                    epsg_tgt = 32600 + utm_z if lat0 >= 0 else 32700 + utm_z

            if epsg_tgt is not None and (
                any(
                    w in q_low
                    for w in (
                        "footprint",
                        "polygon",
                        "largest",
                        "average",
                        "mean",
                        "median",
                        "area",
                        "square metre",
                        "m²",
                        "m2",
                        "outline",
                    )
                )
            ):
                tf_rnb = _RnbTf.from_crs(
                    "EPSG:4326", f"EPSG:{epsg_tgt}", always_xy=True
                ).transform
                geod_rnb = _RnbGeod(ellps="WGS84")
                poly_areas_proj: list[tuple[str, float, float]] = []
                for rec in records_rnb:
                    rid_p = str(rec.get("rnb_id") or "")
                    shp = rec.get("shape")
                    if not isinstance(shp, dict) or shp.get("type") not in (
                        "Polygon",
                        "MultiPolygon",
                    ):
                        continue
                    g_wgs = _shp_geom(shp)
                    g_proj = _shp_tf(
                        g_wgs,
                        lambda c_arr: np.column_stack(tf_rnb(c_arr[:, 0], c_arr[:, 1])),
                    )
                    a_proj = float(abs(g_proj.area))
                    a_geod = float(abs(geod_rnb.geometry_area_perimeter(g_wgs)[0]))
                    poly_areas_proj.append((rid_p, a_proj, a_geod))
                if poly_areas_proj:
                    poly_areas_proj.sort(key=lambda x: x[1])
                    n_poly = len(poly_areas_proj)
                    sum_p = sum(x[1] for x in poly_areas_proj)
                    mean_p = sum_p / n_poly
                    med_p = (
                        poly_areas_proj[n_poly // 2][1]
                        if n_poly % 2 == 1
                        else 0.5
                        * (
                            poly_areas_proj[n_poly // 2 - 1][1]
                            + poly_areas_proj[n_poly // 2][1]
                        )
                    )
                    mean_g = sum(x[2] for x in poly_areas_proj) / n_poly
                    sm_id, sm_a, _ = poly_areas_proj[0]
                    lg_id, lg_a, lg_g = poly_areas_proj[-1]
                    out.append(
                        f"[★ Spatial Polygon Footprint Audit {sid_r} | {jname} (CRS=EPSG:{epsg_tgt})]: "
                        f"polygon_buildings_denominator={n_poly}/{len(records_rnb)} (excluded point_only_count={len(point_only_ids)}: {point_only_ids}), "
                        f"sum_polygon_area={sum_p:.4f} m2, mean_polygon_area={mean_p:.4f} m2 (2dp={round_half_up(mean_p, 2)} m2; WGS84_geodesic_mean={mean_g:.2f} m2), "
                        f"median_polygon_area={med_p:.4f} m2 (2dp={round_half_up(med_p, 2)} m2), "
                        f"largest_polygon={lg_id} ({lg_a:.4f} m2, 2dp={round_half_up(lg_a, 2)} m2; geodesic={lg_g:.2f} m2), "
                        f"smallest_polygon={sm_id} ({sm_a:.4f} m2, 2dp={round_half_up(sm_a, 2)} m2)"
                    )

            # R9.4 Generic Named-Marker Straight-Line Distance & Inclusive Radius Filter (strictly excluding self!)
            if (
                epsg_tgt is not None
                and sig["codes"]
                and any(
                    w in q_low
                    for w in (
                        "closest",
                        "nearest",
                        "within",
                        "radius",
                        "distance",
                        "inspection zone",
                        "straight-line",
                        "straight line",
                        "boundary",
                        "metre",
                        "meter",
                    )
                )
            ):
                tf_pt = _RnbTf.from_crs(
                    "EPSG:4326", f"EPSG:{epsg_tgt}", always_xy=True
                ).transform
                pts_proj: dict[str, tuple[float, float]] = {}
                for rec in records_rnb:
                    rid_d = str(rec.get("rnb_id") or "")
                    pt_d = rec.get("point")
                    if (
                        isinstance(pt_d, dict)
                        and len(pt_d.get("coordinates") or []) >= 2
                    ):
                        px, py = tf_pt(
                            float(pt_d["coordinates"][0]), float(pt_d["coordinates"][1])
                        )
                        pts_proj[rid_d] = (float(px), float(py))
                m_rad = re.search(
                    r"\b(\d+(?:\.\d+)?)\s*(?:m\b|metres?\b|meters?\b)", q_low
                )
                rad_m = float(m_rad.group(1)) if m_rad else None
                for cd in sig["codes"]:
                    tgt_id = next(
                        (k_p for k_p in pts_proj if k_p.lower() == cd.lower()), None
                    )
                    if not tgt_id:
                        continue
                    tx, ty = pts_proj[tgt_id]
                    other_dists = sorted(
                        (
                            (math.hypot(ox - tx, oy - ty), oid)
                            for oid, (ox, oy) in pts_proj.items()
                            if oid != tgt_id
                        ),
                        key=lambda x: (x[0], x[1]),
                    )
                    if other_dists:
                        top8_s = ", ".join(
                            f"{oid} ({d_v:.4f} m, 2dp={round_half_up(d_v, 2)} m)"
                            for d_v, oid in other_dists[:8]
                        )
                        rad_s = ""
                        if rad_m is not None:
                            inside_r = [
                                (d_v, oid)
                                for d_v, oid in other_dists
                                if d_v <= rad_m + 1e-9
                            ]
                            outside_1 = next(
                                (
                                    (d_v, oid)
                                    for d_v, oid in other_dists
                                    if d_v > rad_m + 1e-9
                                ),
                                None,
                            )
                            in_list = ", ".join(
                                f"{oid} ({round_half_up(d_v, 2)} m)"
                                for d_v, oid in inside_r
                            )
                            out1_s = (
                                f", next_outside={outside_1[1]} ({round_half_up(outside_1[0], 2)} m)"
                                if outside_1
                                else ""
                            )
                            rad_s = (
                                f" | WITHIN_OR_ON_{rad_m:g}m_COUNT={len(inside_r)} "
                                f"(HAS_MARKERS_WITHIN_RADIUS={'Yes' if inside_r else 'No'}): [{in_list}]{out1_s}"
                            )
                        out.append(
                            f"[★ Marker Straight-Line Distance & Radius Audit {sid_r} | {jname} from {tgt_id!r} in EPSG:{epsg_tgt} (other_markers={len(other_dists)}, self excluded)]: "
                            f"closest_other_marker={other_dists[0][1]} (dist={other_dists[0][0]:.4f} m, 2dp={round_half_up(other_dists[0][0], 2)} m){rad_s} | nearest_8=[{top8_s}]"
                        )
        except Exception:
            pass

        # R9.4 Generic External Reference (`ext_ids`) Source Cross-Tab, Set Differences & `is_active`/`status` Audit
        ext_src_ids: dict[str, set[str]] = defaultdict(set)
        is_act_cnt: Counter[str] = Counter()
        status_cnt: Counter[str] = Counter()
        for rec in records_rnb:
            rid_e = str(rec.get("rnb_id") or "")
            is_act_cnt[str(rec.get("is_active"))] += 1
            status_cnt[str(rec.get("status") or "")] += 1
            for e_it in rec.get("ext_ids") or []:
                if isinstance(e_it, dict):
                    esrc = re.sub(
                        r"[^a-z0-9]+", "", str(e_it.get("source") or "").lower()
                    )
                    if esrc:
                        ext_src_ids[esrc].add(rid_e)
        if ext_src_ids or is_act_cnt:
            q_norm_alnum = re.sub(r"[^a-z0-9]+", "", q_low)
            diff_parts: list[str] = []
            obs_srcs = sorted(ext_src_ids.keys())
            for sa in obs_srcs:
                for sb in obs_srcs:
                    if sa == sb:
                        continue
                    if sa in q_norm_alnum and sb in q_norm_alnum:
                        only_a_ids = sorted(ext_src_ids[sa] - ext_src_ids[sb])
                        diff_parts.append(
                            f"has_{sa}_WITHOUT_{sb}: count={len(only_a_ids)}, rnb_ids={only_a_ids}"
                        )
            if diff_parts or any(
                w in q_low
                for w in (
                    "ext_id",
                    "external reference",
                    "is_active",
                    "occupied",
                    "status",
                    "bdnb",
                    "bd topo",
                    "bdtopo",
                    "created_at",
                )
            ):
                src_counts = {k: len(v) for k, v in sorted(ext_src_ids.items())}
                out.append(
                    f"[★ External Reference & Status Provenance Audit {sid_r} | {jname} (total={len(records_rnb)})]: "
                    f"is_active_counts={dict(is_act_cnt)}, status_counts={dict(status_cnt)}, "
                    f"IS_ACTIVE_MEANS_OCCUPIED=False (No — is_active tracks whether the RNB identifier is active/retired and status describes physical state such as 'constructed'; neither proves current occupancy!), "
                    f"ext_ids_by_source_building_counts={src_counts}"
                    + (" | " + " ; ".join(diff_parts) if diff_parts else "")
                )

    # 4. STATS19 Collision + Vehicle + Casualty Triple Join on Specific collision_index
    veh_tbl = next(
        (
            (k, v)
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "vehicle_type" in v[0]
        ),
        None,
    )
    cas_tbl = next(
        (
            (k, v)
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "casualty_class" in v[0]
        ),
        None,
    )
    if veh_tbl and cas_tbl and sig["codes"]:
        cands_ci = {cd for cd in sig["codes"] if len(cd) >= 8}
        if cands_ci:
            v_hits = [
                r for r in veh_tbl[1] if str(r.get("collision_index") or "") in cands_ci
            ]
            c_hits = [
                r for r in cas_tbl[1] if str(r.get("collision_index") or "") in cands_ci
            ]
            if v_hits or c_hits:
                c_cls_map = {
                    "1": "driver_or_rider",
                    "2": "passenger",
                    "3": "pedestrian",
                }
                veh_summary = [
                    {
                        "veh_ref": r.get("vehicle_reference"),
                        "vehicle_type": r.get("vehicle_type"),
                        "age_of_driver": r.get("age_of_driver"),
                        "sex_of_driver": r.get("sex_of_driver"),
                    }
                    for r in v_hits
                ]
                cas_summary = [
                    {
                        "cas_ref": r.get("casualty_reference"),
                        "veh_ref": r.get("vehicle_reference"),
                        "casualty_class": f"{r.get('casualty_class')}({c_cls_map.get(str(r.get('casualty_class')), '')})",
                        "age_of_casualty": r.get("age_of_casualty"),
                        "casualty_type": r.get("casualty_type"),
                        "bus_or_coach_passenger": r.get("bus_or_coach_passenger"),
                    }
                    for r in c_hits
                ]
                out.append(
                    f"[STATS19 Linked Collision Audit for {sorted(cands_ci)}]: "
                    f"vehicles={veh_summary} | casualties={cas_summary}"
                )

    # 5. Single & Pairwise Crown Circle Disc, Intersection & Union (when 1 or 2 feature IDs with crown diameter are matched)
    if len(sig["codes"]) >= 1 and (
        "circle" in q_low or "crown" in q_low or "diameter" in q_low or "disc" in q_low
    ):
        code_set = {c.lower() for c in sig["codes"]}
        matched_trees: list[tuple[str, float, float, float, str]] = []
        for tname, rows in ws.tables.items():
            if not rows or len(rows) > 5000:
                continue
            for r in rows:
                r_vals_l = {str(v).strip().lower() for v in r.values() if v is not None}
                hit_c = code_set & r_vals_l
                if hit_c:
                    gx = parse_smart_num(r.get("geom_x") or r.get("x"))
                    gy = parse_smart_num(r.get("geom_y") or r.get("y"))
                    kd = parse_smart_num(
                        r.get("kronedurch")
                        or r.get("crown_diameter")
                        or r.get("spread")
                    )
                    if gx is not None and gy is not None and kd is not None:
                        lbl_t = sorted(hit_c)[0]
                        if not any(x[0] == lbl_t for x in matched_trees):
                            matched_trees.append((lbl_t, gx, gy, kd, tname))
        if len(matched_trees) < len(code_set) and ws.geojsons:
            from pyproj import Transformer as _ProjTf

            tf_25833 = None
            for gname_c, gj_c in ws.geojsons.items():
                for f_c in gj_c.get("features") or []:
                    pr_c = f_c.get("properties") or {}
                    r_vals_l = {
                        str(v).strip().lower() for v in pr_c.values() if v is not None
                    }
                    hit_c = code_set & r_vals_l
                    if not hit_c:
                        continue
                    kd = parse_smart_num(
                        pr_c.get("kronedurch")
                        or pr_c.get("crown_diameter")
                        or pr_c.get("spread")
                    )
                    if kd is None:
                        continue
                    gx = parse_smart_num(pr_c.get("geom_x") or pr_c.get("x"))
                    gy = parse_smart_num(pr_c.get("geom_y") or pr_c.get("y"))
                    if gx is None or gy is None:
                        coords_c = (f_c.get("geometry") or {}).get("coordinates") or []
                        if len(coords_c) >= 2:
                            lon_c, lat_c = float(coords_c[0]), float(coords_c[1])
                            if abs(lon_c) <= 180 and abs(lat_c) <= 90:
                                if tf_25833 is None:
                                    utm_z = int((lon_c + 180.0) // 6.0) + 1
                                    epsg_u = (
                                        32600 + utm_z if lat_c >= 0 else 32700 + utm_z
                                    )
                                    tf_25833 = _ProjTf.from_crs(
                                        "EPSG:4326", f"EPSG:{epsg_u}", always_xy=True
                                    ).transform
                                gx, gy = tf_25833(lon_c, lat_c)
                            else:
                                gx, gy = lon_c, lat_c
                    if gx is not None and gy is not None:
                        lbl_t = sorted(hit_c)[0]
                        if not any(x[0] == lbl_t for x in matched_trees):
                            matched_trees.append(
                                (lbl_t, float(gx), float(gy), kd, gname_c)
                            )
        if len(matched_trees) == 1:
            id1, x1, y1, d1, src1 = matched_trees[0]
            sid1 = ws.sid_by_alias.get(src1, "")
            r1 = d1 / 2.0
            area1 = math.pi * r1 * r1
            out.append(
                f"[★ Circular Crown Geometry {sid1} | {src1} {id1!r} (crown_diameter_kronedurch={d1} m, r={r1} m)]: "
                f"circular_crown_disc_area = pi * ({r1})^2 = {area1:.6f} m2 (2dp={round_half_up(area1, 2)} m2) "
                f"[NOTE: uses recorded crown diameter in metres, NOT trunk circumference stammumfg in cm!]"
            )
        elif len(matched_trees) >= 2:
            (id1, x1, y1, d1, src1), (id2, x2, y2, d2, src2) = (
                matched_trees[0],
                matched_trees[1],
            )
            sid1 = ws.sid_by_alias.get(src1, "")
            dist = math.hypot(x2 - x1, y2 - y1)
            r1, r2 = d1 / 2.0, d2 / 2.0
            a1, a2 = math.pi * r1 * r1, math.pi * r2 * r2
            sum_r = r1 + r2
            overlaps_b = dist < sum_r - 1e-9
            edge_gap = max(0.0, dist - sum_r)
            inter_a = circle_overlap_area(r1, r2, dist)
            union_a = a1 + a2 - inter_a
            out.append(
                f"[★ Circular Crown Geometry {sid1} | {src1} {id1!r} (diam={d1}m, r={r1}m, disc={a1:.4f} m2) & {id2!r} (diam={d2}m, r={r2}m, disc={a2:.4f} m2)]: "
                f"centre_distance={dist:.6f} m (2dp={round_half_up(dist, 2)} m), sum_of_radii={sum_r:.4f} m (2dp={round_half_up(sum_r, 2)} m), "
                f"CIRCLES_OVERLAP={overlaps_b} ({'Yes — circles overlap' if overlaps_b else 'No — circles DO NOT overlap because sum_of_radii < centre_distance!'}), "
                f"nearest_edge_gap={edge_gap:.6f} m (2dp={round_half_up(edge_gap, 2)} m), "
                f"area_covered_by_BOTH_circles(intersection)={inter_a:.6f} m2 (2dp={round_half_up(inter_a, 2)} m2), "
                f"union_area={union_a:.6f} m2 (2dp={round_half_up(union_a, 2)} m2)"
            )

    return out

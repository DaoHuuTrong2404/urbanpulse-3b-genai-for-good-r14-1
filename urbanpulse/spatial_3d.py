# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Reusable spatial, GeoTIFF raster, LiDAR LAZ, 3D CityJSON, STEP IFC, NeTEx XML, and scanned map analyzers."""

from __future__ import annotations

import json
import math
import re
import sqlite3
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import laspy
import numpy as np
import pyproj
import tifffile
from PIL import Image
from pyproj import Geod, Transformer
from shapely import contains_xy, covers
from shapely import transform as shp_transform
from shapely import wkb as shp_wkb
from shapely.geometry import Point, Polygon, box, shape
from shapely.ops import unary_union

WGS84_GEOD = Geod(ellps="WGS84")
FT_US_TO_M = 1200.0 / 3937.0


def parse_gpkg_geom(blob: bytes | None):
    if blob is None:
        return None
    if blob[:2] != b"GP":
        return shp_wkb.loads(blob)
    flags = blob[3]
    empty_flag = (flags >> 4) & 0x01
    if empty_flag:
        return None
    env_ind = (flags >> 1) & 0x07
    env_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    return shp_wkb.loads(blob[8 + env_sizes[env_ind] :])


def read_geotiff_raw(path: Path) -> dict[str, Any]:
    with tifffile.TiffFile(str(path)) as tif:
        page = tif.pages[0]
        arr = page.asarray()
        tags = {t.name: t.value for t in page.tags.values()}
        return {
            "shape": list(arr.shape),
            "dtype": str(arr.dtype),
            "array": arr,
            "scale": list(tags.get("ModelPixelScaleTag") or []),
            "tiepoint": list(tags.get("ModelTiepointTag") or []),
            "geokeys": list(tags.get("GeoKeyDirectoryTag") or []),
            "nodata": tags.get("GDAL_NODATA"),
            "gdal_metadata": tags.get("GDAL_METADATA"),
        }


def polygon_pixel_centre_mask(
    poly, xs: np.ndarray, ys: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Select pixel centres on or inside polygon exterior and NOT strictly inside holes."""
    bx0, by0, bx1, by1 = poly.bounds
    r_idx = np.where((ys >= by0) & (ys <= by1))[0]
    c_idx = np.where((xs >= bx0) & (xs <= bx1))[0]
    if len(r_idx) == 0 or len(c_idx) == 0:
        return r_idx, c_idx, np.zeros((0, 0), dtype=bool)
    mask_2d = np.zeros((len(r_idx), len(c_idx)), dtype=bool)
    xc = xs[c_idx]
    # covers(poly, Point) includes boundary and excludes hole interiors!
    step = 250
    for i0 in range(0, len(r_idx), step):
        rs = r_idx[i0 : i0 + step]
        yy, xx = np.meshgrid(ys[rs], xc, indexing="ij")
        pts = np.empty(xx.shape, dtype=object)
        # Fast vectorised contains_xy + boundary check via prepared/shapely 2
        inside = contains_xy(poly, xx, yy)
        # Also include points lying exactly on exterior/hole boundary
        bnd = poly.boundary
        on_bnd = (
            contains_xy(bnd.buffer(1e-12), xx, yy)
            if not inside.all()
            else np.zeros_like(inside)
        )
        mask_2d[i0 : i0 + step, :] = inside | on_bnd
    return r_idx, c_idx, mask_2d


def analyze_planar_dsm_dtm_zones(
    dsm_path: Path,
    dtm_path: Path,
    zones_geojson_path: Path,
    thresholds: tuple[float, ...] = (6.0,),
) -> dict[str, Any]:
    """Reusable planar DSM-minus-DTM raster & StudyAreas zonal analyzer (float64, pixel centres, hole-aware)."""
    dsm_info = read_geotiff_raw(dsm_path)
    dtm_info = read_geotiff_raw(dtm_path)
    dsm = dsm_info["array"].astype(np.float64)
    dtm = dtm_info["array"].astype(np.float64)
    h, w = dsm.shape
    sx, sy = float(dsm_info["scale"][0]), float(dsm_info["scale"][1])
    px_area = abs(sx * sy)
    x0, y0 = float(dsm_info["tiepoint"][3]), float(dsm_info["tiepoint"][4])
    xs = x0 + (np.arange(w) + 0.5) * sx
    ys = y0 - (np.arange(h) + 0.5) * sy

    valid = np.isfinite(dsm) & np.isfinite(dtm)
    if dsm_info["nodata"] is not None:
        nd = float(str(dsm_info["nodata"]).strip())
        if not math.isnan(nd):
            valid &= dsm != nd
    if dtm_info["nodata"] is not None:
        nd2 = float(str(dtm_info["nodata"]).strip())
        if not math.isnan(nd2):
            valid &= dtm != nd2
    diff_full = np.where(valid, dsm - dtm, np.nan)

    gj = json.loads(zones_geojson_path.read_text("utf-8"))
    zone_summaries: dict[str, Any] = {}
    zone_masks_flat: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    for feat in gj.get("features", []):
        props = feat.get("properties") or {}
        name = (
            props.get("name")
            or props.get("Name")
            or props.get("id")
            or str(feat.get("id"))
        )
        fid = feat.get("id") or props.get("id")
        geom = shape(feat["geometry"])
        r_idx, c_idx, m2d = polygon_pixel_centre_mask(geom, xs, ys)
        sub_valid = valid[np.ix_(r_idx, c_idx)] & m2d
        vals = diff_full[np.ix_(r_idx, c_idx)][sub_valid]
        adm = vals[(vals >= 0.0) & (vals <= 30.0)]
        # Store global linear pixel indices for exact union calculations across overlapping zones
        rr, cc = np.where(sub_valid)
        lin_valid = r_idx[rr] * w + c_idx[cc]

        thresh_stats = {}
        for th in thresholds:
            ge_mask = vals >= th
            n_ge = int(np.count_nonzero(ge_mask))
            rr_ge, cc_ge = np.where(sub_valid & (diff_full[np.ix_(r_idx, c_idx)] >= th))
            lin_ge = r_idx[rr_ge] * w + c_idx[cc_ge]
            zone_masks_flat[f"{name}@{th}"] = (lin_valid, lin_ge)
            thresh_stats[str(th)] = {
                "pixels": n_ge,
                "area_m2": float(n_ge * px_area),
                "pct_of_valid_support": float(n_ge / len(vals) * 100.0)
                if len(vals)
                else 0.0,
            }

        zone_summaries[name] = {
            "id": fid,
            "properties": props,
            "geom_area_m2": float(geom.area),
            "n_holes": sum(
                len(p.interiors)
                for p in (geom.geoms if hasattr(geom, "geoms") else [geom])
            ),
            "valid_pixels": int(len(vals)),
            "support_area_m2": float(len(vals) * px_area),
            "raw_min": float(vals.min()) if len(vals) else None,
            "raw_max": float(vals.max()) if len(vals) else None,
            "raw_mean": float(vals.mean()) if len(vals) else None,
            "raw_neg_pixels": int(np.count_nonzero(vals < 0.0)),
            "raw_gt30_pixels": int(np.count_nonzero(vals > 30.0)),
            "admissible_0_30_pixels": int(len(adm)),
            "admissible_mean": float(adm.mean()) if len(adm) else None,
            "admissible_median": float(np.percentile(adm, 50, method="linear"))
            if len(adm)
            else None,
            "admissible_p90": float(np.percentile(adm, 90, method="linear"))
            if len(adm)
            else None,
            "admissible_p95": float(np.percentile(adm, 95, method="linear"))
            if len(adm)
            else None,
            "thresholds": thresh_stats,
        }

    # Pairwise union stats for >= 6.0 m
    names = sorted(zone_summaries.keys())
    pair_unions = {}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            n1, n2 = names[i], names[j]
            lv1, lg1 = zone_masks_flat[f"{n1}@6.0"]
            lv2, lg2 = zone_masks_flat[f"{n2}@6.0"]
            u_ge = int(len(np.union1d(lg1, lg2)))
            u_val = int(len(np.union1d(lv1, lv2)))
            pair_unions[f"{n1} + {n2}"] = {
                "union_valid_pixels": u_val,
                "union_valid_area_m2": float(u_val * px_area),
                "union_ge6_pixels": u_ge,
                "union_ge6_area_m2": float(u_ge * px_area),
                "overlap_ge6_pixels": int(len(lg1) + len(lg2) - u_ge),
            }

    return {
        "dsm_file": dsm_path.name,
        "dtm_file": dtm_path.name,
        "zones_file": zones_geojson_path.name,
        "grid_shape": [h, w],
        "pixel_size_m": [sx, sy],
        "pixel_area_m2": px_area,
        "total_valid_pixels": int(np.count_nonzero(valid)),
        "zones": zone_summaries,
        "pairwise_unions_ge6": pair_unions,
    }


def analyze_aligned_raster_pair(
    sid_a: str,
    path_a: Path,
    sid_b: str,
    path_b: Path,
) -> dict[str, Any] | None:
    """Reusable aligned floating-point GeoTIFF pair coverage & difference analyzer (supports m, ftUS, ft)."""
    info_a = read_geotiff_raw(path_a)
    info_b = read_geotiff_raw(path_b)
    arr_a = info_a["array"]
    arr_b = info_b["array"]
    if arr_a.ndim != 2 or arr_b.ndim != 2 or arr_a.shape != arr_b.shape:
        return None
    if arr_a.dtype.kind not in ("f", "i", "u") or arr_b.dtype.kind not in (
        "f",
        "i",
        "u",
    ):
        return None
    if not info_a["scale"] or not info_b["scale"]:
        return None
    sx_a, sy_a = float(info_a["scale"][0]), float(info_a["scale"][1])
    sx_b, sy_b = float(info_b["scale"][0]), float(info_b["scale"][1])
    if abs(sx_a - sx_b) > 1e-6 or abs(sy_a - sy_b) > 1e-6:
        return None

    fa = arr_a.astype(np.float64)
    fb = arr_b.astype(np.float64)
    valid_a = np.isfinite(fa)
    valid_b = np.isfinite(fb)
    if info_a["nodata"] is not None:
        try:
            nda = float(str(info_a["nodata"]).strip())
            if not math.isnan(nda):
                valid_a &= fa != nda
        except ValueError:
            pass
    if info_b["nodata"] is not None:
        try:
            ndb = float(str(info_b["nodata"]).strip())
            if not math.isnan(ndb):
                valid_b &= fb != ndb
        except ValueError:
            pass

    meta_blob = f"{path_a.name} {path_b.name} {info_a.get('gdal_metadata') or ''} {info_a.get('geokeys') or ''}".lower()
    if "ftus" in meta_blob or "9003" in str(info_a.get("geokeys") or ""):
        unit_name = "ftUS"
        unit_to_m = FT_US_TO_M
    elif re.search(r"\bfeet\b|\bfoot\b|_ft\b", meta_blob):
        unit_name = "ft"
        unit_to_m = 0.3048
    else:
        unit_name = "m"
        unit_to_m = 1.0

    cell_area_native = abs(sx_a * sy_a)
    cell_area_m2 = cell_area_native * (unit_to_m**2)
    h, w = fa.shape
    total_cells = int(h * w)
    both_valid = valid_a & valid_b
    a_only = valid_a & (~valid_b)
    b_only = (~valid_a) & valid_b
    neither_valid = (~valid_a) & (~valid_b)

    def _cov(n_px: int) -> dict[str, float | int]:
        m2 = float(n_px * cell_area_m2)
        return {
            "cells": int(n_px),
            "area_native_sq": float(n_px * cell_area_native),
            "area_m2": m2,
            "area_ha": m2 / 10000.0,
            "pct_of_grid": float(n_px / total_cells * 100.0) if total_cells else 0.0,
        }

    diff_stats: dict[str, Any] = {}
    if np.any(both_valid):
        dv = (fa - fb)[both_valid]
        diff_stats = {
            "min": float(dv.min()),
            "max": float(dv.max()),
            "mean": float(dv.mean()),
            "median": float(np.percentile(dv, 50)),
            "neg_cells": int(np.count_nonzero(dv < 0.0)),
            "zero_cells": int(np.count_nonzero(dv == 0.0)),
            "pos_cells": int(np.count_nonzero(dv > 0.0)),
        }

    return {
        "sid_a": sid_a,
        "file_a": path_a.name,
        "sid_b": sid_b,
        "file_b": path_b.name,
        "grid_shape": [h, w],
        "total_cells": total_cells,
        "pixel_size_native": [sx_a, sy_a],
        "linear_unit": unit_name,
        "unit_to_m": unit_to_m,
        "cell_area_native_sq": cell_area_native,
        "cell_area_m2": cell_area_m2,
        "a_valid": _cov(int(np.count_nonzero(valid_a))),
        "b_valid": _cov(int(np.count_nonzero(valid_b))),
        "both_valid": _cov(int(np.count_nonzero(both_valid))),
        "a_valid_b_missing": _cov(int(np.count_nonzero(a_only))),
        "b_valid_a_missing": _cov(int(np.count_nonzero(b_only))),
        "neither_valid": _cov(int(np.count_nonzero(neither_valid))),
        "a_value_range": [
            float(fa[valid_a].min()),
            float(fa[valid_a].max()),
            float(fa[valid_a].mean()),
        ]
        if np.any(valid_a)
        else None,
        "b_value_range": [
            float(fb[valid_b].min()),
            float(fb[valid_b].max()),
            float(fb[valid_b].mean()),
        ]
        if np.any(valid_b)
        else None,
        "diff_a_minus_b_on_both_valid": diff_stats,
    }


def analyze_geodesic_landcover(
    tif_paths: dict[str, Path], boundary_geojson_path: Path
) -> dict[str, Any]:
    """Reusable WGS84 geodesic cell-area land-cover & multi-year transition analyzer (all_touched=False)."""
    gj = json.loads(boundary_geojson_path.read_text("utf-8"))
    polys = {}
    for feat in gj.get("features", []):
        props = feat.get("properties") or {}
        nm = props.get("shapeName") or props.get("name") or str(feat.get("id"))
        polys[nm] = (shape(feat["geometry"]), props)

    results: dict[str, Any] = {
        "boundaries": {},
        "raster_by_boundary": {},
        "transitions": {},
    }
    for bname, (geom, props) in polys.items():
        vec_km2 = abs(WGS84_GEOD.geometry_area_perimeter(geom)[0]) / 1e6
        results["boundaries"][bname] = {
            "vector_geodesic_km2": float(vec_km2),
            "properties": props,
        }

    loaded_masks: dict[tuple[str, str], dict[str, Any]] = {}
    for r_sid, tpath in tif_paths.items():
        info = read_geotiff_raw(tpath)
        arr = info["array"]
        h, w = arr.shape
        sx, sy = float(info["scale"][0]), float(info["scale"][1])
        x0, y0 = float(info["tiepoint"][3]), float(info["tiepoint"][4])
        xs = x0 + (np.arange(w) + 0.5) * sx
        ys = y0 - (np.arange(h) + 0.5) * sy
        bounds = (x0, y0 - h * sy, x0 + w * sx, y0)
        rbox = box(*bounds)

        # Crop-wide counts (unmasked rectangle)
        uniq_c, cnt_c = np.unique(arr, return_counts=True)
        crop_counts = {int(k): int(v) for k, v in zip(uniq_c, cnt_c)}

        for bname, (geom, _) in polys.items():
            if not geom.intersects(rbox):
                continue
            inter_km2 = (
                abs(WGS84_GEOD.geometry_area_perimeter(geom.intersection(rbox))[0])
                / 1e6
            )
            vec_km2 = results["boundaries"][bname]["vector_geodesic_km2"]
            bx0, by0, bx1, by1 = geom.bounds
            r_idx = np.where((ys >= by0) & (ys <= by1))[0]
            c_idx = np.where((xs >= bx0) & (xs <= bx1))[0]
            if len(r_idx) == 0 or len(c_idx) == 0:
                continue
            row_km2 = np.zeros(h, dtype=np.float64)
            for r in r_idx:
                yt = y0 - r * sy
                yb = yt - sy
                a_m2, _ = WGS84_GEOD.polygon_area_perimeter(
                    [x0, x0 + sx, x0 + sx, x0], [yb, yb, yt, yt]
                )
                row_km2[r] = abs(a_m2) / 1e6

            counts = Counter()
            areas = defaultdict(float)
            m2d = np.zeros((len(r_idx), len(c_idx)), dtype=bool)
            xc = xs[c_idx]
            for i0 in range(0, len(r_idx), 250):
                rs = r_idx[i0 : i0 + 250]
                yy, xx = np.meshgrid(ys[rs], xc, indexing="ij")
                mc = contains_xy(geom, xx, yy)
                m2d[i0 : i0 + 250, :] = mc
                sub = arr[np.ix_(rs, c_idx)]
                sa = row_km2[rs][:, None]
                for cv in np.unique(sub[mc]):
                    if int(cv) == 0:
                        continue
                    cm = mc & (sub == cv)
                    counts[int(cv)] += int(cm.sum())
                    areas[int(cv)] += float(np.broadcast_to(sa, cm.shape)[cm].sum())

            tot_km2 = float(sum(areas.values()))
            no80_km2 = float(tot_km2 - areas.get(80, 0.0))
            key = f"{r_sid}__{tpath.name}@{bname}"
            results["raster_by_boundary"][key] = {
                "raster_sid": r_sid,
                "raster_file": tpath.name,
                "boundary": bname,
                "grid_shape": [h, w],
                "bounds_lonlat": list(bounds),
                "gdal_metadata": info["gdal_metadata"],
                "crop_total_cells": int(h * w),
                "crop_class_counts": crop_counts,
                "boundary_coverage_km2": float(inter_km2),
                "boundary_coverage_pct": float(inter_km2 / vec_km2 * 100.0)
                if vec_km2
                else 0.0,
                "valid_cells_in_boundary": int(sum(counts.values())),
                "total_geodesic_km2": tot_km2,
                "land_ex_water80_km2": no80_km2,
                "class_counts": dict(sorted(counts.items())),
                "class_areas_km2": {k: float(v) for k, v in sorted(areas.items())},
                "class_shares_inc80_pct": {
                    k: float(v / tot_km2 * 100.0) for k, v in sorted(areas.items())
                }
                if tot_km2
                else {},
                "class_shares_ex80_pct": {
                    k: float(v / no80_km2 * 100.0)
                    for k, v in sorted(areas.items())
                    if k != 80
                }
                if no80_km2
                else {},
            }
            loaded_masks[(r_sid, bname)] = {
                "arr": arr,
                "r_idx": r_idx,
                "c_idx": c_idx,
                "m2d": m2d,
                "row_km2": row_km2,
                "file": tpath.name,
            }

    # Compute transitions for any aligned raster pairs over the same boundary
    keys_list = sorted(loaded_masks.keys())
    for i in range(len(keys_list)):
        for j in range(i + 1, len(keys_list)):
            (s1, b1), (s2, b2) = keys_list[i], keys_list[j]
            if b1 != b2:
                continue
            d1, d2 = loaded_masks[(s1, b1)], loaded_masks[(s2, b2)]
            if d1["arr"].shape != d2["arr"].shape or not np.array_equal(
                d1["r_idx"], d2["r_idx"]
            ):
                continue
            m = d1["m2d"]
            a1 = d1["arr"][np.ix_(d1["r_idx"], d1["c_idx"])][m]
            a2 = d2["arr"][np.ix_(d2["r_idx"], d2["c_idx"])][m]
            wa = np.broadcast_to(d1["row_km2"][d1["r_idx"]][:, None], m.shape)[m]
            jm = (a1 != 0) & (a2 != 0)
            v1, v2, wj = a1[jm], a2[jm], wa[jm]
            ch = v1 != v2
            pair_counts: dict[str, dict[str, Any]] = {}
            for c_from in np.unique(v1):
                for c_to in np.unique(v2):
                    tm = (v1 == c_from) & (v2 == c_to)
                    cnt = int(np.count_nonzero(tm))
                    if cnt > 0:
                        pair_counts[f"{int(c_from)}->{int(c_to)}"] = {
                            "cells": cnt,
                            "area_km2": float(wj[tm].sum()),
                        }
            results["transitions"][f"{d1['file']}__vs__{d2['file']}@{b1}"] = {
                "joint_valid_cells": int(np.count_nonzero(jm)),
                "joint_area_km2": float(wj.sum()),
                "changed_cells": int(np.count_nonzero(ch)),
                "changed_cells_pct": float(
                    np.count_nonzero(ch) / np.count_nonzero(jm) * 100.0
                ),
                "changed_area_km2": float(wj[ch].sum()),
                "changed_area_pct": float(wj[ch].sum() / wj.sum() * 100.0),
                "matrix": pair_counts,
            }
    return results


def analyze_laz_pointcloud(
    laz_path: Path, zones_geojson_path: Path | None = None
) -> dict[str, Any]:
    """Reusable LiDAR LAZ header, classification, flag overlap, return-number, and polygon point selector."""
    las = laspy.read(str(laz_path))
    hdr = las.header
    n_pts = int(hdr.point_count)
    cls_arr = np.asarray(las.classification, dtype=np.int32)
    wh_arr = np.asarray(las.withheld, dtype=bool)
    syn_arr = np.asarray(las.synthetic, dtype=bool)
    kp_arr = np.asarray(las.key_point, dtype=bool)
    ov_arr = (
        np.asarray(las.overlap, dtype=bool)
        if hasattr(las, "overlap")
        else np.zeros(n_pts, dtype=bool)
    )
    ret_num = np.asarray(las.return_number, dtype=np.int32)
    num_ret = np.asarray(las.number_of_returns, dtype=np.int32)
    x = np.asarray(las.x, dtype=np.float64)
    y = np.asarray(las.y, dtype=np.float64)
    z = np.asarray(las.z, dtype=np.float64)

    u_cls, c_cls = np.unique(cls_arr, return_counts=True)
    class_counts = {int(k): int(v) for k, v in zip(u_cls, c_cls)}
    class_withheld = {
        int(k): int(np.count_nonzero((cls_arr == k) & wh_arr)) for k in u_cls
    }
    u_ret, c_ret = np.unique(ret_num, return_counts=True)
    ret_counts = {int(k): int(v) for k, v in zip(u_ret, c_ret)}

    span_x = float(hdr.maxs[0] - hdr.mins[0])
    span_y = float(hdr.maxs[1] - hdr.mins[1])
    rect_native = span_x * span_y
    rect_ftus_to_m2 = rect_native * (FT_US_TO_M**2)

    # Eligible points excluding withheld or class 7 or class 18
    drop_wh_7_18 = wh_arr | (cls_arr == 7) | (cls_arr == 18)
    elig = ~drop_wh_7_18
    elig_cls2 = elig & (cls_arr == 2)

    out: dict[str, Any] = {
        "file": laz_path.name,
        "point_count": n_pts,
        "version": f"{hdr.version.major}.{hdr.version.minor}",
        "point_format_id": int(hdr.point_format.id),
        "creation_date": str(hdr.creation_date),
        "scales": [float(v) for v in hdr.scales],
        "offsets": [float(v) for v in hdr.offsets],
        "mins": [float(v) for v in hdr.mins],
        "maxs": [float(v) for v in hdr.maxs],
        "span_xy_native": [span_x, span_y],
        "bbox_area_native_sq": rect_native,
        "bbox_area_m2_if_ftUS": rect_ftus_to_m2,
        "density_per_native_sq": float(n_pts / rect_native) if rect_native else 0.0,
        "density_per_m2_if_ftUS": float(n_pts / rect_ftus_to_m2)
        if rect_ftus_to_m2
        else 0.0,
        "vlr_descriptions": [
            {
                "user_id": v.user_id,
                "record_id": v.record_id,
                "description": v.description,
                **(
                    {
                        "wkt": v.record_data_bytes()
                        .decode("utf-8", errors="ignore")
                        .strip("\x00 ")[:1200]
                    }
                    if hasattr(v, "record_data_bytes")
                    and (
                        v.record_id in (2111, 2112, 34737)
                        or "wkt" in str(v.description).lower()
                        or "proj" in str(v.user_id).lower()
                    )
                    else (
                        {"wkt": str(getattr(v, "string", "")).strip("\x00 ")[:1200]}
                        if getattr(v, "string", "")
                        else {}
                    )
                ),
            }
            for v in hdr.vlrs
        ],
        "z_min": float(z.min()),
        "z_max": float(z.max()),
        "z_mean": float(z.mean()),
        "z_max_point": (
            lambda idx_mx: {
                "point_index_0based": int(idx_mx),
                "point_index_1based": int(idx_mx) + 1,
                "z": float(z[idx_mx]),
                "classification": int(cls_arr[idx_mx]),
                "withheld": bool(wh_arr[idx_mx]),
                "is_noise_or_withheld": bool(drop_wh_7_18[idx_mx]),
                "z_max_excluding_noise_7_18_withheld": float(z[elig].max())
                if np.any(elig)
                else None,
            }
        )(int(np.argmax(z))),
        "class_counts": class_counts,
        "class_withheld_counts": class_withheld,
        "flags": {
            "withheld": int(np.count_nonzero(wh_arr)),
            "synthetic": int(np.count_nonzero(syn_arr)),
            "key_point": int(np.count_nonzero(kp_arr)),
            "overlap": int(np.count_nonzero(ov_arr)),
        },
        "return_number_counts": ret_counts,
        "first_returns": int(np.count_nonzero(ret_num == 1)),
        "single_returns": int(np.count_nonzero(num_ret == 1)),
        "multi_return_records": int(np.count_nonzero(num_ret > 1)),
        "screen_drop_withheld_or_7_or_18": {
            "removed": int(np.count_nonzero(drop_wh_7_18)),
            "remaining": int(np.count_nonzero(elig)),
            "remaining_z_min": float(z[elig].min()) if np.any(elig) else None,
            "remaining_z_max": float(z[elig].max()) if np.any(elig) else None,
            "remaining_class2_count": int(np.count_nonzero(elig_cls2)),
            "remaining_class2_z_min": float(z[elig_cls2].min())
            if np.any(elig_cls2)
            else None,
            "remaining_class2_z_max": float(z[elig_cls2].max())
            if np.any(elig_cls2)
            else None,
        },
    }

    if zones_geojson_path and zones_geojson_path.exists():
        gj = json.loads(zones_geojson_path.read_text("utf-8"))
        zone_pts: dict[str, Any] = {}
        for feat in gj.get("features", []):
            props = feat.get("properties") or {}
            nm = props.get("name") or str(feat.get("id"))
            geom = shape(feat["geometry"])
            bx0, by0, bx1, by1 = geom.bounds
            cand = np.where((x >= bx0) & (x <= bx1) & (y >= by0) & (y <= by1))[0]
            if len(cand):
                xc, yc = x[cand], y[cand]
                inside = contains_xy(geom, xc, yc) | contains_xy(
                    geom.boundary.buffer(1e-9), xc, yc
                )
                sel = cand[inside]
            else:
                sel = np.array([], dtype=np.int64)
            u_sc, c_sc = (
                np.unique(cls_arr[sel], return_counts=True) if len(sel) else ([], [])
            )
            sel_c2 = (
                sel[cls_arr[sel] == 2] if len(sel) else np.array([], dtype=np.int64)
            )
            zone_pts[nm] = {
                "total_points": int(len(sel)),
                "z_min": float(z[sel].min()) if len(sel) else None,
                "z_max": float(z[sel].max()) if len(sel) else None,
                "z_mean": float(z[sel].mean()) if len(sel) else None,
                "z_p95": float(np.percentile(z[sel], 95, method="linear"))
                if len(sel)
                else None,
                "class2_z_p95": float(np.percentile(z[sel_c2], 95, method="linear"))
                if len(sel_c2)
                else None,
                "class2_z_median": float(np.percentile(z[sel_c2], 50, method="linear"))
                if len(sel_c2)
                else None,
                "class_counts": {int(k): int(v) for k, v in zip(u_sc, c_sc)},
                "class_shares_pct": {
                    int(k): round(float(v) / len(sel) * 100.0, 4)
                    for k, v in zip(u_sc, c_sc)
                }
                if len(sel)
                else {},
            }
        out["zones_point_stats"] = zone_pts
    return out


def _ring_vec_3d(pts: list[tuple[float, float, float]]) -> np.ndarray:
    p0 = np.array(pts[0], dtype=np.float64)
    s = np.zeros(3, dtype=np.float64)
    for i in range(1, len(pts) - 1):
        s += np.cross(
            np.array(pts[i], dtype=np.float64) - p0,
            np.array(pts[i + 1], dtype=np.float64) - p0,
        )
    return 0.5 * s


def _solid_volume_3d(shells: list, verts: list[tuple[float, float, float]]) -> float:
    ref = np.array(verts[0], dtype=np.float64)
    total = 0.0
    for s_idx, shell in enumerate(shells):
        v_s = 0.0
        for surf in shell:
            ext = [np.array(verts[i], dtype=np.float64) - ref for i in surf[0]]
            for k in range(1, len(ext) - 1):
                v_s += float(
                    np.linalg.det(np.vstack([ext[0], ext[k], ext[k + 1]])) / 6.0
                )
        total += v_s if s_idx == 0 else -abs(v_s)
    return abs(total)


def analyze_cityjson_files(paths: dict[str, Path]) -> dict[str, Any]:
    """Reusable 3D CityJSON v1/v2 analyzer (deduplication, LoD volumes, 3D Newell vs 2D roof areas, solar roof faces)."""
    per_file = {}
    unique_buildings: dict[str, tuple[str, dict, list[tuple[float, float, float]]]] = {}
    all_seen_ids_by_file: dict[str, list[str]] = {}

    for sid, p in paths.items():
        pkg = json.loads(p.read_text("utf-8"))
        mtf = (
            (pkg.get("metadata") or {}).get("transform")
            or pkg.get("transform")
            or {"scale": [1, 1, 1], "translate": [0, 0, 0]}
        )
        f_ids = []
        for feat in pkg.get("features", []):
            bid = feat["id"]
            f_ids.append(bid)
            if bid not in unique_buildings:
                tf = feat.get("transform") or mtf
                sc, tr = tf["scale"], tf["translate"]
                verts = [
                    (v[0] * sc[0] + tr[0], v[1] * sc[1] + tr[1], v[2] * sc[2] + tr[2])
                    for v in feat["vertices"]
                ]
                unique_buildings[bid] = (sid, feat, verts)
        all_seen_ids_by_file[f"{sid}__{p.name}"] = f_ids
        per_file[f"{sid}__{p.name}"] = {
            "n_features": len(f_ids),
            "feature_ids": f_ids,
            "metadata": pkg.get("metadata"),
        }

    buildings_detail: dict[str, Any] = {}
    all_roof_faces: list[dict[str, Any]] = []
    for bid, (src_sid, feat, verts) in unique_buildings.items():
        cos = feat.get("CityObjects", {})
        parent = cos.get(bid, {})
        attrs = parent.get("attributes", {})
        part = cos.get(bid + "-0") or next(
            (v for k, v in cos.items() if k != bid), parent
        )
        lods = {}
        roof_faces = []
        for g in part.get("geometry", []):
            lod = str(g.get("lod"))
            gtype = g.get("type")
            entry: dict[str, Any] = {"type": gtype}
            if gtype == "Solid" and g.get("boundaries"):
                entry["volume_m3"] = _solid_volume_3d(g["boundaries"], verts)
                sem = g.get("semantics") or {}
                surfs_meta = sem.get("surfaces") or []
                vals_0 = (sem.get("values") or [[]])[0]
                surf_counts = Counter()
                area3d_by_type = defaultdict(float)
                area2d_by_type = defaultdict(float)
                for idx, surf in enumerate(g["boundaries"][0]):
                    smeta = (
                        surfs_meta[vals_0[idx]]
                        if idx < len(vals_0) and vals_0[idx] is not None
                        else {"type": "Unknown"}
                    )
                    stype = smeta.get("type", "Unknown")
                    surf_counts[stype] += 1
                    ne = _ring_vec_3d([verts[i] for i in surf[0]])
                    a3 = float(np.linalg.norm(ne)) - sum(
                        float(np.linalg.norm(_ring_vec_3d([verts[i] for i in h])))
                        for h in surf[1:]
                    )
                    a2 = float(abs(ne[2])) - sum(
                        float(abs(_ring_vec_3d([verts[i] for i in h])[2]))
                        for h in surf[1:]
                    )
                    area3d_by_type[stype] += a3
                    area2d_by_type[stype] += a2
                    if stype == "RoofSurface" and lod == "2.2":
                        rf = {
                            "building_id": bid,
                            "face_idx": idx,
                            "area_3d_m2": a3,
                            "area_2d_m2": a2,
                            "b3_hellingshoek": smeta.get("b3_hellingshoek"),
                            "b3_azimut": smeta.get("b3_azimut"),
                            "n_holes": len(surf) - 1,
                        }
                        roof_faces.append(rf)
                        all_roof_faces.append(rf)
                entry["surface_counts"] = dict(surf_counts)
                entry["area_3d_by_type"] = dict(area3d_by_type)
                entry["area_2d_by_type"] = dict(area2d_by_type)
            lods[lod] = entry
        buildings_detail[bid] = {
            "first_seen_sid": src_sid,
            "attributes": attrs,
            "lods": lods,
            "lod22_roof_faces": roof_faces,
        }

    return {
        "files": per_file,
        "distinct_building_count": len(unique_buildings),
        "duplicate_ids_across_files": sorted(
            set.intersection(*(set(v) for v in all_seen_ids_by_file.values()))
        )
        if len(all_seen_ids_by_file) > 1
        else [],
        "buildings": buildings_detail,
        "all_lod22_roof_faces": all_roof_faces,
    }


def _ifc_split_args(s: str) -> list[str]:
    args, buf, depth, in_str = [], [], 0, False
    i = 0
    while i < len(s):
        c = s[i]
        if c == "'":
            if in_str and i + 1 < len(s) and s[i + 1] == "'":
                buf.append("''")
                i += 2
                continue
            in_str = not in_str
            buf.append(c)
        elif not in_str:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            elif c == "," and depth == 0:
                args.append("".join(buf).strip())
                buf = []
                i += 1
                continue
            buf.append(c)
        else:
            buf.append(c)
        i += 1
    if buf:
        args.append("".join(buf).strip())
    return args


def _ifc_decode_str(tok: str) -> str | None:
    if tok == "$":
        return None
    s = tok.strip("'")
    return re.sub(
        r"\\X2\\([0-9A-Fa-f]+)\\X0\\",
        lambda mt: "".join(
            chr(int(mt.group(1)[k : k + 4], 16)) for k in range(0, len(mt.group(1)), 4)
        ),
        s,
    )


def analyze_ifc_step(ifc_path: Path) -> dict[str, Any]:
    """Pure-Python STEP IFC parser extracting storeys, IfcSpaces, property sets, quantities, and 3D world XY footprints."""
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
    type_counts = Counter()
    for eid, val in ents.items():
        m1 = re.match(r"^([A-Z0-9_]+)\((.*)\);$", val.strip())
        if m1:
            tp = m1.group(1)
            type_counts[tp] += 1
            parsed[eid] = (tp, _ifc_split_args(m1.group(2)))

    spaces = {eid: args for eid, (tp, args) in parsed.items() if tp == "IFCSPACE"}
    storeys = {
        eid: args for eid, (tp, args) in parsed.items() if tp == "IFCBUILDINGSTOREY"
    }
    space_to_storey: dict[int, str] = {}
    for _, (tp, args) in parsed.items():
        if tp == "IFCRELAGGREGATES" and args[4].startswith("#"):
            par = int(args[4].lstrip("#"))
            if par in storeys:
                st_name = _ifc_decode_str(storeys[par][2]) or str(par)
                for tok in args[5].strip("()").split(","):
                    if tok.strip().startswith("#"):
                        ch = int(tok.strip().lstrip("#"))
                        if ch in spaces:
                            space_to_storey[ch] = st_name

    space_psets: dict[int, dict[str, dict[str, Any]]] = defaultdict(dict)
    space_elem_qty_count = 0
    for _, (tp, args) in parsed.items():
        if tp == "IFCRELDEFINESBYPROPERTIES" and args[5].startswith("#"):
            objs = [
                int(x.strip().lstrip("#"))
                for x in args[4].strip("()").split(",")
                if x.strip().startswith("#")
            ]
            pdef = int(args[5].lstrip("#"))
            if pdef not in parsed:
                continue
            ptp, pargs = parsed[pdef]
            if ptp == "IFCPROPERTYSET":
                pname = _ifc_decode_str(pargs[2]) or f"Pset_{pdef}"
                pvals = {}
                for pid_tok in pargs[4].strip("()").split(","):
                    if not pid_tok.strip().startswith("#"):
                        continue
                    pid = int(pid_tok.strip().lstrip("#"))
                    wtp, wargs = parsed[pid]
                    if wtp == "IFCPROPERTYSINGLEVALUE":
                        k = _ifc_decode_str(wargs[0]) or str(pid)
                        v = wargs[2]
                        if v != "$":
                            vm = re.match(r"^[A-Z0-9_]+\((.*)\)$", v)
                            pvals[k] = _ifc_decode_str(vm.group(1)) if vm else v
                        else:
                            pvals[k] = None
                for o in objs:
                    if o in spaces:
                        space_psets[o][pname] = pvals
            elif ptp == "IFCELEMENTQUANTITY":
                if any(o in spaces for o in objs):
                    space_elem_qty_count += 1

    prefix_scales = {
        ".MILLI.": 1e-3,
        ".CENTI.": 1e-2,
        ".DECI.": 1e-1,
        ".KILO.": 1e3,
        ".MICRO.": 1e-6,
    }
    length_scale_m = 1.0
    for _, (tp, args) in parsed.items():
        if (
            tp == "IFCSIUNIT"
            and len(args) >= 4
            and args[1] == ".LENGTHUNIT."
            and args[3] == ".METRE."
        ):
            length_scale_m = prefix_scales.get(args[2], 1.0)
            break
    area_scale_m2 = length_scale_m**2

    def get_vec(ref_tok: str) -> np.ndarray:
        _, a = parsed[int(ref_tok.lstrip("#"))]
        vals = [float(x) for x in a[0].strip("()").split(",")]
        return np.array(vals + [0.0] * (3 - len(vals)), dtype=np.float64)

    def axis2p3d(ref_tok: str) -> np.ndarray:
        tp, a = parsed[int(ref_tok.lstrip("#"))]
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

    def placement_mat(pl_tok: str) -> np.ndarray:
        if pl_tok == "$" or not pl_tok.startswith("#"):
            return np.eye(4)
        _, a = parsed[int(pl_tok.lstrip("#"))]
        return placement_mat(a[0]) @ axis2p3d(a[1])

    def poly_loop_pts(loop_id: int, M: np.ndarray) -> list[tuple[float, float, float]]:
        tp, a = parsed[loop_id]
        pts = []
        if tp == "IFCPOLYLOOP":
            for ptok in a[0].strip("()").split(","):
                v = get_vec(ptok.strip())
                w = M @ np.array([v[0], v[1], v[2], 1.0])
                pts.append((float(w[0]), float(w[1]), float(w[2])))
        elif tp == "IFCPOLYLINE":
            for ptok in a[0].strip("()").split(","):
                v = get_vec(ptok.strip())
                w = M @ np.array([v[0], v[1], v[2], 1.0])
                pts.append((float(w[0]), float(w[1]), float(w[2])))
        return pts

    space_records = []
    for sid_int, sargs in sorted(spaces.items()):
        guid = _ifc_decode_str(sargs[0])
        sname = _ifc_decode_str(sargs[2])
        long_name = _ifc_decode_str(sargs[7]) if len(sargs) > 7 else None
        M_sp = placement_mat(sargs[5])
        rep_tok = sargs[6]
        polys_2d = []
        all_xyz: list[tuple[float, float, float]] = []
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
                    it_id = int(it_tok.strip().lstrip("#"))
                    it_tp, it_args = parsed[it_id]
                    if it_tp == "IFCEXTRUDEDAREASOLID":
                        M_ex = M_sp @ axis2p3d(it_args[1])
                        prof_id = int(it_args[0].lstrip("#"))
                        pr_tp, pr_args = parsed[prof_id]
                        ext_dir = get_vec(it_args[2])
                        depth = float(it_args[3])
                        if pr_tp in (
                            "IFCARBITRARYCLOSEDPROFILEDEF",
                            "IFCARBITRARYPROFILEDEFWITHVOIDS",
                        ):
                            outer = poly_loop_pts(int(pr_args[2].lstrip("#")), M_ex)
                            holes = []
                            if pr_tp == "IFCARBITRARYPROFILEDEFWITHVOIDS":
                                for htok in pr_args[3].strip("()").split(","):
                                    if htok.strip().startswith("#"):
                                        holes.append(
                                            [
                                                (p[0], p[1])
                                                for p in poly_loop_pts(
                                                    int(htok.strip().lstrip("#")), M_ex
                                                )
                                            ]
                                        )
                            if len(outer) >= 3:
                                polys_2d.append(
                                    Polygon([(p[0], p[1]) for p in outer], holes)
                                )
                                for p in outer:
                                    all_xyz.append(p)
                                    top_v = M_ex @ np.array(
                                        [0, 0, 0, 1.0]
                                    )  # shift along extruded dir
                                # Compute exact extruded top vertices too
                                raw_outer = poly_loop_pts(
                                    int(pr_args[2].lstrip("#")), np.eye(4)
                                )
                                for rp in raw_outer:
                                    tw = M_ex @ np.array(
                                        [
                                            rp[0] + ext_dir[0] * depth,
                                            rp[1] + ext_dir[1] * depth,
                                            rp[2] + ext_dir[2] * depth,
                                            1.0,
                                        ]
                                    )
                                    all_xyz.append(
                                        (float(tw[0]), float(tw[1]), float(tw[2]))
                                    )
                    elif it_tp == "IFCFACETEDBREP":
                        sh_id = int(it_args[0].lstrip("#"))
                        _, sh_args = parsed[sh_id]
                        for fc_tok in sh_args[0].strip("()").split(","):
                            if not fc_tok.strip().startswith("#"):
                                continue
                            _, fc_args = parsed[int(fc_tok.strip().lstrip("#"))]
                            outer_2d = None
                            holes_2d = []
                            for b_tok in fc_args[0].strip("()").split(","):
                                if not b_tok.strip().startswith("#"):
                                    continue
                                btp, bargs = parsed[int(b_tok.strip().lstrip("#"))]
                                lpts = poly_loop_pts(int(bargs[0].lstrip("#")), M_sp)
                                all_xyz.extend(lpts)
                                xy = [(p[0], p[1]) for p in lpts]
                                if len(xy) >= 3:
                                    ptest = Polygon(xy)
                                    if ptest.area > 1e-6:
                                        if (
                                            btp == "IFCFACEOUTERBOUND"
                                            or outer_2d is None
                                        ):
                                            outer_2d = xy
                                        else:
                                            holes_2d.append(xy)
                            if outer_2d is not None:
                                p2 = Polygon(outer_2d, holes_2d)
                                if not p2.is_valid:
                                    p2 = p2.buffer(0)
                                if p2.area > 1e-6:
                                    polys_2d.append(p2)

        fp_area = 0.0
        n_holes = 0
        bbox_area = 0.0
        z_span = None
        z_min_m = None
        z_max_m = None
        z_min_raw = None
        z_max_raw = None
        if polys_2d:
            u = unary_union(polys_2d)
            fp_area = float(u.area) * area_scale_m2
            geoms_u = list(u.geoms) if hasattr(u, "geoms") else [u]
            n_holes = sum(len(g.interiors) for g in geoms_u if hasattr(g, "interiors"))
        if all_xyz:
            raw_xyz = np.array(all_xyz, dtype=np.float64)
            z_min_raw = float(raw_xyz[:, 2].min())
            z_max_raw = float(raw_xyz[:, 2].max())
            arr_xyz = raw_xyz * length_scale_m
            dx = float(arr_xyz[:, 0].max() - arr_xyz[:, 0].min())
            dy = float(arr_xyz[:, 1].max() - arr_xyz[:, 1].min())
            z_min_m = float(arr_xyz[:, 2].min())
            z_max_m = float(arr_xyz[:, 2].max())
            dz = z_max_m - z_min_m
            bbox_area = dx * dy
            z_span = dz

        space_records.append(
            {
                "step_id": f"#{sid_int}",
                "global_id": guid,
                "name": sname,
                "long_name": long_name,
                "storey": space_to_storey.get(sid_int),
                "psets": dict(space_psets.get(sid_int, {})),
                "footprint_m2": fp_area,
                "footprint_holes": n_holes,
                "xy_bbox_m2": bbox_area,
                "z_min_raw": z_min_raw,
                "z_max_raw": z_max_raw,
                "z_min_m": z_min_m,
                "z_max_m": z_max_m,
                "z_span_m": z_span,
            }
        )

    storey_space_counts = Counter(sp["storey"] or "Unassigned" for sp in space_records)
    zones_out = []
    zones_map = {eid: args for eid, (tp, args) in parsed.items() if tp == "IFCZONE"}
    zone_members: dict[int, list[str]] = defaultdict(list)
    for _, (tp, args) in parsed.items():
        if tp == "IFCRELASSIGNSTOGROUP" and len(args) >= 6 and args[5].startswith("#"):
            z_id = int(args[5].lstrip("#"))
            if z_id in zones_map:
                for m_tok in args[4].strip("()").split(","):
                    if m_tok.strip().startswith("#"):
                        m_id = int(m_tok.strip().lstrip("#"))
                        if m_id in spaces:
                            zone_members[z_id].append(
                                _ifc_decode_str(spaces[m_id][2]) or f"#{m_id}"
                            )
    for z_id, z_args in sorted(zones_map.items()):
        zones_out.append(
            {
                "step_id": f"#{z_id}",
                "name": _ifc_decode_str(z_args[2]) if len(z_args) > 2 else None,
                "object_type": _ifc_decode_str(z_args[4]) if len(z_args) > 4 else None,
                "space_names": sorted(zone_members.get(z_id, [])),
            }
        )

    storey_elevations = []
    for st_eid, st_args in sorted(storeys.items()):
        st_nm = _ifc_decode_str(st_args[2])
        elev_raw = None
        if len(st_args) > 9 and st_args[9] != "$":
            try:
                elev_raw = float(st_args[9])
            except ValueError:
                m_ev = re.search(r"-?\d+(?:\.\d+)?", st_args[9])
                elev_raw = float(m_ev.group(0)) if m_ev else None
        storey_elevations.append(
            {
                "step_id": f"#{st_eid}",
                "name": st_nm,
                "elevation_raw": elev_raw,
                "elevation_m": round(elev_raw * length_scale_m, 6)
                if elev_raw is not None
                else None,
            }
        )

    return {
        "file": ifc_path.name,
        "declared_length_scale_m": length_scale_m,
        "declared_area_scale_m2": area_scale_m2,
        "entity_counts": dict(type_counts.most_common(45)),
        "storeys": [_ifc_decode_str(v[2]) for _, v in sorted(storeys.items())],
        "storey_elevations": storey_elevations,
        "storey_space_counts": dict(storey_space_counts),
        "zone_count": len(zones_out),
        "zones": zones_out,
        "space_count": len(space_records),
        "space_element_quantity_count": space_elem_qty_count,
        "spaces": space_records,
    }


def analyze_netex_xml(xml_path: Path) -> dict[str, Any]:
    """Reusable NeTEx station accessibility & equipment XML parser."""
    tree = ET.parse(str(xml_path))
    root = tree.getroot()

    def strip_ns(tag: str) -> str:
        return tag.split("}", 1)[-1] if "}" in tag else tag

    stop_places = {}
    all_equip_ids = set()
    site_path_links = 0
    path_junctions = 0

    for el in root.iter():
        t = strip_ns(el.tag)
        if t == "SitePathLink":
            site_path_links += 1
        elif t == "PathJunction":
            path_junctions += 1

    # Find StopPlaces
    for sp in root.iter():
        if strip_ns(sp.tag) != "StopPlace":
            continue
        sp_id = sp.attrib.get("id", "")
        m_guid = re.search(
            r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})",
            sp_id,
            re.I,
        )
        guid = m_guid.group(1).lower() if m_guid else sp_id
        name = ""
        lon, lat = None, None
        wheelchair = None
        mob_impaired = None
        quays = []
        equipments = []

        for ch in sp:
            ct = strip_ns(ch.tag)
            if ct == "Name" and not name:
                name = (ch.text or "").strip()
            elif ct == "Centroid":
                for sub in ch.iter():
                    st = strip_ns(sub.tag)
                    if st == "Longitude" and sub.text:
                        lon = float(sub.text.strip())
                    elif st == "Latitude" and sub.text:
                        lat = float(sub.text.strip())
            elif ct == "AccessibilityAssessment":
                for sub in ch.iter():
                    st = strip_ns(sub.tag)
                    if st == "WheelchairAccess" and sub.text:
                        wheelchair = sub.text.strip()
                    elif st == "MobilityImpairedAccess" and sub.text:
                        mob_impaired = sub.text.strip()
            elif ct == "quays":
                for q in ch:
                    if strip_ns(q.tag) == "Quay":
                        qname = ""
                        for sub in q:
                            if strip_ns(sub.tag) == "Name" and sub.text:
                                qname = sub.text.strip()
                                break
                        quays.append({"id": q.attrib.get("id", ""), "name": qname})

        # Extract nested placeEquipments inside StopPlace / EquipmentPlace
        for pe in sp.iter():
            if strip_ns(pe.tag) == "placeEquipments":
                for eq in pe:
                    et = strip_ns(eq.tag)
                    eid = eq.attrib.get("id", "")
                    if not eid:
                        continue
                    estatus = eq.attrib.get("status", "")
                    all_equip_ids.add(eid)
                    ename = ""
                    for sub in eq:
                        if strip_ns(sub.tag) == "Name" and sub.text:
                            ename = sub.text.strip()
                            break
                    equipments.append(
                        {
                            "id": eid,
                            "type": et,
                            "status": estatus,
                            "name": ename,
                            "lon": None,
                            "lat": None,
                        }
                    )

        # Map EquipmentPlaces coordinates -> nested equipments or EquipmentRefs
        eq_by_id = {e["id"]: e for e in equipments}
        for ep in sp.iter():
            if strip_ns(ep.tag) == "EquipmentPlace":
                ep_lon, ep_lat = None, None
                refs = []
                for sub in ep.iter():
                    st = strip_ns(sub.tag)
                    if st == "Longitude" and sub.text:
                        ep_lon = float(sub.text.strip())
                    elif st == "Latitude" and sub.text:
                        ep_lat = float(sub.text.strip())
                    elif st.endswith("EquipmentRef") and sub.attrib.get("ref"):
                        refs.append(sub.attrib["ref"])
                    elif st.endswith("Equipment") and sub.attrib.get("id") in eq_by_id:
                        refs.append(sub.attrib["id"])
                if ep_lon is not None and ep_lat is not None:
                    for rf in refs:
                        if rf in eq_by_id:
                            eq_by_id[rf]["lon"] = ep_lon
                            eq_by_id[rf]["lat"] = ep_lat
                            if lon is not None and lat is not None:
                                _, _, d_m = WGS84_GEOD.inv(lon, lat, ep_lon, ep_lat)
                                eq_by_id[rf]["dist_to_centroid_m"] = round(d_m, 4)

        stop_places[guid] = {
            "stop_place_id": sp_id,
            "guid": guid,
            "name": name,
            "lon": lon,
            "lat": lat,
            "wheelchair_access": wheelchair,
            "mobility_impaired_access": mob_impaired,
            "quay_count": len(quays),
            "quays": quays,
            "equipment_count": len(equipments),
            "equipments": equipments,
        }

    return {
        "file": xml_path.name,
        "stop_place_count": len(stop_places),
        "total_equipment_count": len(all_equip_ids),
        "all_equipment_ids": sorted(all_equip_ids),
        "site_path_links": site_path_links,
        "path_junctions": path_junctions,
        "stop_places": stop_places,
    }


def generate_map_crops(img_path: Path, out_dir: Path) -> list[dict[str, str]]:
    """Generate deterministic high-resolution quadrant, 3x3 detail & legend/header crops for scanned map images (.jpg)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    stem = img_path.stem
    specs = [
        ("full_overview", (0, 0, w, h), 1400),
        ("top_right_header_notes", (int(w * 0.48), 0, w, int(h * 0.42)), 1600),
        ("bottom_left_key_index", (0, int(h * 0.50), int(w * 0.52), h), 1600),
        ("upper_left_blocks", (0, 0, int(w * 0.55), int(h * 0.55)), 1600),
        ("lower_right_blocks", (int(w * 0.45), int(h * 0.45), w, h), 1600),
        (
            "center_detail",
            (int(w * 0.18), int(h * 0.18), int(w * 0.82), int(h * 0.82)),
            1600,
        ),
        ("mid_left_blocks", (0, int(h * 0.25), int(w * 0.52), int(h * 0.78)), 1600),
        ("mid_right_blocks", (int(w * 0.48), int(h * 0.25), w, int(h * 0.78)), 1600),
    ]
    crops_meta = []
    for label, box_px, max_side in specs:
        sub = im.crop(box_px)
        sw, sh = sub.size
        scale = min(1.0, max_side / max(sw, sh))
        if scale < 1.0:
            sub = sub.resize(
                (int(sw * scale), int(sh * scale)), Image.Resampling.LANCZOS
            )
        out_p = out_dir / f"{stem}__{label}.jpg"
        sub.save(out_p, quality=90)
        crops_meta.append({"label": label, "path": str(out_p)})
    im.close()
    return crops_meta


def render_visual_pdf_pages(
    sid: str,
    pdf_path: Path,
    pages_meta: list[dict[str, Any]],
    out_dir: Path,
    max_pages: int = 12,
) -> dict[str, str]:
    """Render visual PDF pages (containing tables, figures, charts, maps, or low text density) to JPEG via pypdfium2."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return {}

    visual_re = re.compile(
        r"\b(?:Table|Figure|Fig\.|Chart|Map|Exhibit|Box)\s+\d+", flags=re.I
    )
    candidates: list[tuple[int, int]] = []
    for pg in pages_meta:
        pno = int(pg.get("physical_page", 0))
        if pno < 1:
            continue
        txt = str(pg.get("text") or "")
        vis_hits = len(visual_re.findall(txt))
        score = (
            vis_hits * 3 + (2 if 0 < len(txt) < 550 else 0) + (1 if "  " in txt else 0)
        )
        if score >= 2 or len(pages_meta) <= 8:
            candidates.append((score, pno))

    if not candidates:
        return {}
    candidates.sort(key=lambda x: (-x[0], x[1]))
    selected_pnos = sorted(pno for _, pno in candidates[:max_pages])

    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: dict[str, str] = {}
    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        for pno in selected_pnos:
            if pno - 1 >= len(doc):
                continue
            page = doc[pno - 1]
            bmp = page.render(scale=2.0)
            pil_im = bmp.to_pil().convert("RGB")
            w, h = pil_im.size
            scale = min(1.0, 1400.0 / max(w, h))
            if scale < 1.0:
                pil_im = pil_im.resize(
                    (int(w * scale), int(h * scale)), Image.Resampling.LANCZOS
                )
            out_p = out_dir / f"{sid}__p{pno}.jpg"
            pil_im.save(out_p, quality=88)
            pil_im.close()
            rendered[str(pno)] = str(out_p)
    finally:
        doc.close()
    return rendered

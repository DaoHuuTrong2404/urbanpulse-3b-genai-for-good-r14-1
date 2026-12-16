# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Read-only Python execution sandbox & structured workspace introspection per question."""

from __future__ import annotations

import contextlib
import csv
import datetime as dt
import io
import json
import math
import re
import signal
import sqlite3
import threading
import traceback
from collections import Counter, OrderedDict, defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any

import laspy
import numpy as np
from pyproj import Geod, Transformer
from shapely import contains_xy
from shapely import transform as shp_transform
from shapely.geometry import Point, Polygon, shape
from shapely.ops import unary_union

try:
    import pandas as pd
except (
    ImportError
):  # pragma: no cover - lightweight pure-Python DataFrame view fallback
    pd = None  # type: ignore[assignment]

from .indexer import load_manifest, resolve_source_path
from .readers import (
    GTFSFeed,
    col_idx_to_letter,
    decode_bytes_clean,
    format_gtfs_hms,
    letter_to_col_idx,
    parse_gtfs_hms,
    parse_smart_num,
    read_csv_auto,
    read_docx_structured,
    read_gml_features,
    read_html_structured,
    read_ods_workbook,
    read_pdf_pages,
    read_xlsx_workbook,
    round_half_even,
    round_half_up,
)
from .spatial_3d import (
    FT_US_TO_M,
    parse_gpkg_geom,
    polygon_pixel_centre_mask,
    read_geotiff_raw,
)

WGS84_GEOD = Geod(ellps="WGS84")


class MiniTableFrame(list):
    """Lightweight pure-Python tabular view used when `pandas` is absent, supporting column/mask indexing."""

    @property
    def columns(self) -> list[str]:
        return list(self[0].keys()) if self else []

    def keys(self) -> list[str]:
        return self.columns

    def head(self, n: int = 5) -> "MiniTableFrame":
        return MiniTableFrame(self[:n])

    def to_dict(self, orient: str = "records") -> list[dict[str, Any]]:
        return list(self)

    def __getitem__(self, key: Any) -> Any:  # type: ignore[override]
        if isinstance(key, str):
            return [r.get(key) for r in self]
        if isinstance(key, list) and key and isinstance(key[0], bool):
            return MiniTableFrame([r for r, m in zip(self, key) if m])
        return super().__getitem__(key)


_NON_NUMERIC_COERCE_TOKENS = (
    "id",
    "code",
    "index",
    "date",
    "time",
    "day",
    "year",
    "yr",
    "annee",
    "mnth",
    "month",
    "type",
    "class",
    "force",
    "sex",
    "status",
    "flag",
    "cat",
    "zip",
    "post",
    "stop",
    "route",
    "trip",
    "shape",
    "ref",
    "key",
    "name",
    "label",
    "severity",
    "weather",
    "season",
    "holiday",
    "workingday",
    "weekday",
)


_EURO_DEC_RE = re.compile(r"^-?\d+,(\d+)$")
_PLAIN_INT_RE = re.compile(r"^-?\d+$")


def is_european_decimal_comma_column(
    samp_raw: list[str], semicolon_delimited: bool = False
) -> bool:
    """Detect European decimal-comma numeric columns while strictly guarding against English thousands ('1,234', '12,500')."""
    if len(samp_raw) < 2:
        return False
    comma_vals: list[tuple[str, str]] = []
    valid_cnt = 0
    for s in samp_raw:
        # Reject any column with dot-decimals (e.g. '1,234.56' or mixed conventions) or multiple commas ('1,234,567')
        if "." in s or s.count(",") >= 2:
            return False
        m_c = _EURO_DEC_RE.match(s)
        if m_c:
            valid_cnt += 1
            comma_vals.append((s, m_c.group(1)))
        elif _PLAIN_INT_RE.match(s):
            valid_cnt += 1
    if not comma_vals:
        return False
    if valid_cnt < max(2, int(0.95 * len(samp_raw))):
        return False
    # Mandatory English-thousands guard: require at least one non-3-digit fractional part (e.g. '11,00', '4,5', '158,00636267')
    # OR leading '0,' / '-0,' (English thousands never start with 0,xxx), OR explicit semicolon-delimited European CSV!
    has_non3_frac = any(len(frac) != 3 for _, frac in comma_vals)
    has_zero_lead = any(s.startswith(("0,", "-0,")) for s, _ in comma_vals)
    return bool(has_non3_frac or has_zero_lead or semicolon_delimited)


def coerce_european_decimal_values(values: list[Any]) -> list[float | None]:
    """Pure-Python European decimal-comma coercion helper (used for verification & fallback)."""
    out: list[float | None] = []
    for v in values:
        if v is None:
            out.append(None)
            continue
        s = str(v).strip()
        if not s:
            out.append(None)
            continue
        try:
            fv = float(s.replace(",", "."))
            out.append(fv if math.isfinite(fv) else None)
        except ValueError:
            out.append(None)
    return out


def _as_dataframe(
    records: list[dict[str, Any]], semicolon_delimited: bool = False
) -> Any:
    if pd is None:
        return MiniTableFrame(records)
    df = pd.DataFrame(records)
    if df.empty or len(df.columns) == 0:
        return df
    # Safely auto-coerce clearly quantitative numeric CSV string columns while preserving ID/code/year/categorical string equality!
    n_rows = len(df)
    head_n = min(n_rows, 150)
    stride = max(1, n_rows // 150)
    for col in df.columns:
        if df[col].dtype != object:
            continue
        cl = str(col).lower()
        if any(tok in cl for tok in _NON_NUMERIC_COERCE_TOKENS):
            continue
        # Combine head + strided full-column sample so columns starting with zeros (e.g. MT_003) still expose later decimal commas!
        raw_vals = df[col].iloc[:head_n].tolist()
        if n_rows > head_n:
            raw_vals.extend(df[col].iloc[::stride].tolist())
        samp_raw = [
            str(v).strip() for v in raw_vals if v is not None and str(v).strip() != ""
        ]
        if len(samp_raw) < 3:
            continue
        # Preserve multi-digit leading-zero strings (e.g. postal/asset codes like '0000001')
        if any(len(s) >= 2 and s[0] == "0" and s[1].isdigit() for s in samp_raw[:60]):
            continue
        if is_european_decimal_comma_column(
            samp_raw, semicolon_delimited=semicolon_delimited
        ):
            coerced_eu = pd.to_numeric(
                df[col].astype(str).str.strip().str.replace(",", ".", regex=False),
                errors="coerce",
            )
            if coerced_eu.notna().sum() >= max(3, int(0.85 * len(samp_raw))):
                df[col] = coerced_eu
            continue
        parsed_ok = 0
        has_decimal = False
        for s in samp_raw:
            try:
                fv = float(s)
                if math.isfinite(fv):
                    parsed_ok += 1
                    if "." in s:
                        has_decimal = True
            except ValueError:
                pass
        if parsed_ok >= max(3, int(0.95 * len(samp_raw))) and (
            has_decimal or len(samp_raw) >= 5
        ):
            coerced = pd.to_numeric(df[col], errors="coerce")
            if coerced.notna().sum() >= max(3, int(0.85 * len(samp_raw))):
                df[col] = coerced
    return df


class SourceDict(dict):
    """Dictionary supporting lookup by canonical display key, Original_File, or Source_ID (`SRC_...`)."""

    def __init__(self) -> None:
        super().__init__()
        self._aliases: dict[str, str] = {}

    def register(self, primary_key: str, value: Any, *aliases: str) -> None:
        super().__setitem__(primary_key, value)
        for a in aliases:
            if a and a != primary_key and a not in self and a not in self._aliases:
                self._aliases[a] = primary_key

    def __getitem__(self, key: str) -> Any:
        if super().__contains__(key):
            return super().__getitem__(key)
        if key in self._aliases:
            return super().__getitem__(self._aliases[key])
        raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        return super().__contains__(key) or (
            isinstance(key, str) and key in self._aliases
        )

    def get(self, key: str, default: Any = None) -> Any:
        if key in self:
            return self[key]
        return default


class LazySourceDict(SourceDict):
    """SourceDict that evaluates zero-arg loader callables lazily on first key access and caches the result."""

    def __getitem__(self, key: str) -> Any:
        pkey = key if dict.__contains__(self, key) else self._aliases.get(key, key)
        val = super().__getitem__(pkey)
        if callable(val):
            val = val()
            dict.__setitem__(self, pkey, val)
        return val

    def items(self):  # type: ignore[override]
        for k in list(self.keys()):
            yield k, self[k]

    def values(self):  # type: ignore[override]
        for k in list(self.keys()):
            yield self[k]


class SheetMap(dict):
    """Sheet lookup map tolerating accidental `(66r)` suffixes or case differences."""

    def __getitem__(self, key: str) -> Any:
        if dict.__contains__(self, key):
            return dict.__getitem__(self, key)
        cleaned = re.sub(r"\s*\(\d+r(?:ows)?\)\s*$", "", str(key)).strip()
        if dict.__contains__(self, cleaned):
            return dict.__getitem__(self, cleaned)
        low = cleaned.lower()
        for k, v in self.items():
            if str(k).lower() == low:
                return v
        raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        if dict.__contains__(self, key):
            return True
        cleaned = re.sub(r"\s*\(\d+r(?:ows)?\)\s*$", "", str(key)).strip().lower()
        return any(str(k).lower() == cleaned for k in self.keys())


class SheetWrapper:
    """Provides 1-based Excel cell & range lookups in either 'display' or 'raw' mode."""

    def __init__(
        self,
        sid: str,
        orig: str,
        sheet_name: str,
        rows: list[list[dict[str, Any]]],
        default_mode: str = "raw",
    ):
        self.sid = sid
        self.orig = orig
        self.sheet_name = sheet_name
        self.rows = rows
        self.default_mode = default_mode

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, coord: str) -> Any:
        return self.cell(coord)

    def row(self, r1: int, mode: str | None = None) -> dict[str, Any]:
        if r1 < 1 or r1 > len(self.rows):
            return {}
        out: dict[str, Any] = {}
        for c0 in range(len(self.rows[r1 - 1])):
            col_l = col_idx_to_letter(c0)
            v = self.cell(f"{col_l}{r1}", mode=mode)
            if v is not None and v != "":
                out[col_l] = v
        return out

    def overview(self, max_head_rows: int = 4) -> str:
        """Compact sheet header, subtable boundary columns, row-A labels & footnote marker preview."""
        head_lines = []
        notes_found: set[str] = set()
        row_a_labels: list[str] = []
        for r1, rcells in enumerate(self.rows, 1):
            non_empty_idx: list[tuple[int, str]] = []
            if rcells:
                a_txt = str(rcells[0].get("text") or rcells[0].get("raw") or "").strip()
                if a_txt and len(row_a_labels) < 52 and len(a_txt) <= 48:
                    row_a_labels.append(f"R{r1}:{a_txt[:26]}")
            for c0, c in enumerate(rcells[:68]):
                t = str(c.get("text") or "").strip()
                if t.startswith("[") and t.endswith("]") and len(t) <= 6:
                    notes_found.add(f"{col_idx_to_letter(c0)}{r1}={t}")
                if t or c.get("raw") is not None:
                    non_empty_idx.append(
                        (
                            c0,
                            f"{col_idx_to_letter(c0)}{r1}:{(t or str(c.get('raw')))[:32]}",
                        )
                    )
            if non_empty_idx and len(head_lines) < max_head_rows:
                if len(non_empty_idx) > 10:
                    keep_pos = set(range(min(4, len(non_empty_idx)))) | set(
                        range(max(0, len(non_empty_idx) - 4), len(non_empty_idx))
                    )
                    # Also keep 4 columns before and 1 column after any empty separator column!
                    for k in range(1, len(non_empty_idx)):
                        if non_empty_idx[k][0] - non_empty_idx[k - 1][0] > 1:
                            keep_pos.update(
                                {
                                    max(0, k - 4),
                                    max(0, k - 3),
                                    max(0, k - 2),
                                    k - 1,
                                    k,
                                }
                            )
                    shown = []
                    prev_k = -1
                    for k in sorted(keep_pos):
                        if prev_k != -1 and k - prev_k > 1:
                            shown.append("...")
                        shown.append(non_empty_idx[k][1])
                        prev_k = k
                else:
                    shown = [x[1] for x in non_empty_idx]
                head_lines.append(" | ".join(shown))
        note_str = f" [markers: {sorted(notes_found)[:6]}]" if notes_found else ""
        ra_str = (
            f" // ColA_rows=[{', '.join(row_a_labels[:48])}]" if row_a_labels else ""
        )
        return (
            f"sheet {self.sheet_name!r} ({len(self.rows)} rows){note_str}: "
            + " // ".join(head_lines[:3])
            + ra_str
        )

    def cell(self, coord: str, mode: str | None = None) -> Any:
        m = mode or self.default_mode
        mt = re.match(r"^([A-Za-z]+)(\d+)$", coord.strip())
        if not mt:
            raise ValueError(f"Invalid Excel cell coordinate: {coord}")
        c0 = letter_to_col_idx(mt.group(1))
        r0 = int(mt.group(2)) - 1
        if r0 < 0 or r0 >= len(self.rows) or c0 < 0 or c0 >= len(self.rows[r0]):
            return None
        cobj = self.rows[r0][c0]
        if m == "display":
            txt = cobj.get("text", "").strip()
            cleaned = txt.replace(",", "").replace(" ", "").rstrip("%")
            try:
                return Decimal(cleaned)
            except Exception:
                return txt
        rv = cobj.get("raw")
        if rv is not None:
            return Decimal(str(rv)) if isinstance(rv, (int, float)) else rv
        return cobj.get("text", "")

    def cell_info(self, coord: str) -> dict[str, Any]:
        mt = re.match(r"^([A-Za-z]+)(\d+)$", coord.strip())
        if not mt:
            return {}
        c0 = letter_to_col_idx(mt.group(1))
        r0 = int(mt.group(2)) - 1
        if r0 < 0 or r0 >= len(self.rows) or c0 < 0 or c0 >= len(self.rows[r0]):
            return {"coord": coord.upper(), "raw": None, "text": ""}
        cobj = self.rows[r0][c0]
        return {
            "coord": coord.upper(),
            "raw": cobj.get("raw"),
            "text": cobj.get("text", ""),
        }

    def search(self, pattern: str, max_hits: int = 25) -> list[dict[str, Any]]:
        rx = re.compile(pattern, re.I)
        hits = []
        for r1, rcells in enumerate(self.rows, 1):
            row_str = " | ".join(
                f"{col_idx_to_letter(c0)}{r1}:{c.get('text') or c.get('raw')}"
                for c0, c in enumerate(rcells)
                if c.get("text") or c.get("raw") is not None
            )
            if rx.search(row_str):
                hits.append({"row": r1, "summary": row_str[:600]})
                if len(hits) >= max_hits:
                    break
        return hits


def build_table_profile(
    columns: list[str], rows: list[dict[str, Any]], skip_heavy: bool = False
) -> dict[str, Any]:
    """Compute once-per-file O(N) column audits & fast lookup index so per-question queries run in <2ms."""
    n_rows = len(rows)
    if not rows or not columns:
        return {
            "row_count": n_rows,
            "columns": columns,
            "col_stats": {},
            "row_index": {},
        }

    col_stats: dict[str, dict[str, Any]] = {}
    row_index: dict[str, dict[str, list[int]]] = {}
    sample_check = min(n_rows, 120)

    for c in columns:
        if (
            skip_heavy
            and n_rows > 300_000
            and c
            not in (
                "trip_id",
                "stop_id",
                "shape_id",
                "Weather_File",
                "Building_Type",
                "Total_Building_Area",
                "Energy_Use_Intensity",
                "Lighting_Density",
                "HVAC_Efficiency",
                "EMP_NO",
                "RAD_EMP_NO",
                "ARROND_NOM",
                "Essence_Latin",
                "ESSENCE_LATIN",
            )
        ):
            continue
        # Check if numeric-dominant on sample
        s_nonblank = 0
        s_num = 0
        for r in rows[:sample_check]:
            v = r.get(c)
            if v is not None:
                sv = str(v).strip()
                if sv:
                    s_nonblank += 1
                    if parse_smart_num(sv) is not None:
                        s_num += 1
        likely_num = s_nonblank > 0 and (s_num >= max(3, int(0.55 * s_nonblank)))

        blanks = 0
        exact_cnt: Counter[str] = Counter()
        fold_cnt: Counter[str] = Counter()
        idx_map: dict[str, list[int]] = defaultdict(list)
        num_vals: list[float] = []
        first_pos_row: tuple[int, float, str] | None = None

        keep_str_counts = (
            (not likely_num)
            or n_rows <= 250_000
            or c in ("Total_Building_Area", "yr", "weathersit")
        )
        keep_idx = n_rows <= 250_000 and (
            not likely_num
            or n_rows <= 25_000
            or "id" in c.lower()
            or "index" in c.lower()
            or "no" in c.lower()
            or "code" in c.lower()
        )

        for r_idx, r in enumerate(rows):
            raw_v = r.get(c)
            if raw_v is None:
                blanks += 1
                continue
            sv = str(raw_v).strip()
            if not sv:
                blanks += 1
                continue
            if keep_str_counts and len(exact_cnt) < 80_000:
                exact_cnt[sv] += 1
                fv = " ".join(sv.lower().split())
                fold_cnt[fv] += 1
                if keep_idx and len(idx_map[fv]) < 25:
                    idx_map[fv].append(r_idx)
            elif keep_idx and len(idx_map) < 60_000:
                fv = sv.lower()
                if len(idx_map[fv]) < 15:
                    idx_map[fv].append(r_idx)

            if likely_num:
                nv = parse_smart_num(sv)
                if nv is not None and math.isfinite(nv):
                    num_vals.append(nv)
                    if first_pos_row is None and nv > 0:
                        ts_lbl = str(
                            r.get("timestamp")
                            or r.get("dteday")
                            or r.get("date")
                            or r.get("annee")
                            or ""
                        )
                        first_pos_row = (r_idx + 2, nv, ts_lbl)

        nonblank = n_rows - blanks
        st_entry: dict[str, Any] = {
            "total": n_rows,
            "blank": blanks,
            "nonblank": nonblank,
        }
        if keep_str_counts:
            u_cnt = len(exact_cnt)
            st_entry["unique"] = u_cnt
            st_entry["duplicates"] = nonblank - u_cnt
            st_entry["top_exact"] = exact_cnt.most_common(8)
            st_entry["top_casefold"] = fold_cnt.most_common(8)
            if u_cnt <= 12:
                st_entry["distinct_values"] = sorted(exact_cnt.keys())
        if num_vals:
            arr = np.asarray(num_vals, dtype=np.float64)
            pos_mask = arr > 0
            st_entry["numeric_n"] = int(arr.size)
            st_entry["min"] = float(arr.min())
            st_entry["max"] = float(arr.max())
            st_entry["sum"] = float(arr.sum())
            st_entry["mean"] = float(arr.mean())
            st_entry["median"] = float(np.percentile(arr, 50))
            st_entry["eq_zero"] = int(np.count_nonzero(arr == 0))
            st_entry["le_zero"] = int(np.count_nonzero(arr <= 0))
            st_entry["pos_n"] = int(np.count_nonzero(pos_mask))
            st_entry["pos_mean"] = (
                float(arr[pos_mask].mean()) if np.any(pos_mask) else None
            )
            st_entry["first_positive"] = first_pos_row
        col_stats[c] = st_entry
        if idx_map and len(idx_map) <= 65_000:
            row_index[c] = dict(idx_map)

    return {
        "row_count": n_rows,
        "columns": columns,
        "col_stats": col_stats,
        "row_index": row_index,
    }


class SourceResourceCache:
    """Process-level LRU/shared cache of parsed native files so repeated questions on a Case pack run in <5ms."""

    def __init__(self, data_dir: Path, index_dir: Path, max_entries: int = 24):
        self.data_dir = data_dir
        self.index_dir = index_dir
        self.max_entries = max_entries
        self.manifest = load_manifest(data_dir)
        self.companions: dict[str, list[str]] = json.loads(
            (index_dir / "companions.json").read_text("utf-8")
        )
        self.special_caches: dict[str, Any] = json.loads(
            (index_dir / "special_caches.json").read_text("utf-8")
        )
        self._parsed: OrderedDict[str, Any] = OrderedDict()
        self._flat_gtfs_cache: OrderedDict[tuple[str, ...], GTFSFeed] = OrderedDict()
        self._pdf_ocr_by_sid_page: dict[tuple[str, int], str] | None = None

    def _get_pdf_ocr_page(self, sid: str, phys_page: int) -> str:
        """Lazily load prebuilt `visual figure/table OCR` text from `chunks.json` for sparse/scanned PDF pages."""
        if self._pdf_ocr_by_sid_page is None:
            ocr_map: dict[tuple[str, int], str] = {}
            ch_path = self.index_dir / "chunks.json"
            if ch_path.exists():
                try:
                    for ch in json.loads(ch_path.read_text("utf-8")):
                        loc = str(ch.get("locator") or "")
                        if "visual figure/table ocr" not in loc.lower():
                            continue
                        m_pg = re.search(r"\bpage\s+(\d+)\b", loc, flags=re.I)
                        csid = str(ch.get("sid") or "")
                        ctxt = str(ch.get("text") or "").strip()
                        if csid and m_pg and ctxt:
                            ocr_map[(csid, int(m_pg.group(1)))] = ctxt
                except Exception:
                    pass
            self._pdf_ocr_by_sid_page = ocr_map
        return self._pdf_ocr_by_sid_page.get((sid, int(phys_page)), "")

    def get_parsed(self, sid: str) -> dict[str, Any]:
        if sid in self._parsed:
            self._parsed.move_to_end(sid)
            return self._parsed[sid]
        mrow = self.manifest[sid]
        path = resolve_source_path(self.data_dir, mrow)
        orig = mrow["Original_File"]
        ext = Path(mrow["File"]).suffix.lower() or path.suffix.lower()
        res: dict[str, Any] = {
            "sid": sid,
            "orig": orig,
            "ext": ext,
            "path": path,
            "manifest": mrow,
        }

        if ext in (".ods", ".xlsx"):
            res["kind"] = "workbook"
            res["sheets"] = (
                read_ods_workbook(path) if ext == ".ods" else read_xlsx_workbook(path)
            )
        elif ext == ".csv":
            fns, rows, delim = read_csv_auto(path)
            res["kind"] = "table"
            res["columns"] = fns
            res["rows"] = rows
            res["delimiter"] = delim
            res["profile"] = build_table_profile(fns, rows)
        elif ext == ".zip":
            res["kind"] = "gtfs_zip"
            res["feed"] = GTFSFeed.from_zip(sid, path)
        elif ext in (".json", ".geojson"):
            data = json.loads(path.read_text("utf-8", errors="replace"))
            res["kind"] = "json"
            res["data"] = data
            if isinstance(data, list) and data and isinstance(data[0], dict):
                res["profile"] = build_table_profile(list(data[0].keys()), data)
            elif (
                isinstance(data, dict)
                and isinstance(data.get("features"), list)
                and data.get("type") != "CityJSON"
                and data["features"]
                and isinstance(data["features"][0], dict)
                and isinstance(data["features"][0].get("properties"), dict)
            ):
                p_rows = [f.get("properties") or {} for f in data["features"]]
                res["profile"] = build_table_profile(list(p_rows[0].keys()), p_rows)
        elif ext == ".pdf":
            pm_data = None
            for c_sid in self.companions.get(sid, []):
                if (
                    self.manifest.get(c_sid, {}).get("Original_File", "").lower()
                    == "pagemap.json"
                ):
                    pm_data = json.loads(
                        resolve_source_path(
                            self.data_dir, self.manifest[c_sid]
                        ).read_text("utf-8")
                    )
                    break
            pages_raw = read_pdf_pages(path, pagemap_data=pm_data)
            for pg_d in pages_raw:
                pg_d["report_page"] = (
                    pg_d.get("printed_page_label")
                    or pg_d.get("original_physical_page")
                    or pg_d.get("physical_page")
                )
                alnum_len = len(
                    re.sub(r"[^A-Za-z0-9]+", "", str(pg_d.get("text") or ""))
                )
                if alnum_len < 40:
                    ocr_txt = self._get_pdf_ocr_page(
                        sid, int(pg_d.get("physical_page") or 0)
                    )
                    if ocr_txt:
                        pg_d["text"] = ocr_txt
                        pg_d["ocr_enriched"] = True
            res["kind"] = "pdf"
            res["pages"] = pages_raw
        elif ext == ".gpkg":
            con = sqlite3.connect(str(path))
            con.row_factory = sqlite3.Row
            layers = {}
            for (tname,) in con.execute(
                "SELECT table_name FROM gpkg_contents"
            ).fetchall():
                gcols = [
                    r[0]
                    for r in con.execute(
                        "SELECT column_name FROM gpkg_geometry_columns WHERE table_name=?",
                        (tname,),
                    ).fetchall()
                ]
                gcol = gcols[0] if gcols else None
                feats = []
                for row in con.execute(f'SELECT * FROM "{tname}"').fetchall():
                    d = dict(row)
                    geom = parse_gpkg_geom(d.pop(gcol, None)) if gcol else None
                    feats.append({"properties": d, "geometry": geom})
                layers[tname] = feats
            con.close()
            res["kind"] = "gpkg"
            res["layers"] = layers
        elif ext == ".sqlite":
            res["kind"] = "sqlite"
        elif ext == ".tif":
            res["kind"] = "tif"
            t_info = read_geotiff_raw(path)
            arr_t = t_info["array"]
            valid_t = (
                np.isfinite(arr_t.astype(np.float64))
                if arr_t.ndim == 2
                else np.ones_like(arr_t, dtype=bool)
            )
            if t_info.get("nodata") is not None and arr_t.ndim == 2:
                try:
                    nd_v = float(str(t_info["nodata"]).strip())
                    if not math.isnan(nd_v):
                        valid_t &= arr_t.astype(np.float64) != nd_v
                except ValueError:
                    pass
            if t_info.get("scale") and t_info.get("tiepoint") and arr_t.ndim == 2:
                h_t, w_t = arr_t.shape
                sx_t, sy_t = float(t_info["scale"][0]), float(t_info["scale"][1])
                x0_t, y0_t = float(t_info["tiepoint"][3]), float(t_info["tiepoint"][4])
                xs_t = x0_t + (np.arange(w_t) + 0.5) * sx_t
                ys_t = y0_t - (np.arange(h_t) + 0.5) * sy_t
                bounds_t = (x0_t, y0_t - h_t * sy_t, x0_t + w_t * sx_t, y0_t)
                meta_b = f"{path.name} {t_info.get('gdal_metadata') or ''} {t_info.get('geokeys') or ''}".lower()
                u_m = (
                    FT_US_TO_M
                    if ("ftus" in meta_b or "9003" in str(t_info.get("geokeys") or ""))
                    else (
                        0.3048 if re.search(r"\bfeet\b|\bfoot\b|_ft\b", meta_b) else 1.0
                    )
                )
                u_nm = (
                    "ftUS"
                    if u_m == FT_US_TO_M
                    else (
                        "ft"
                        if u_m == 0.3048
                        else ("deg" if abs(x0_t) <= 180.0 and abs(sx_t) < 0.05 else "m")
                    )
                )
                t_info.update(
                    {
                        "valid_mask": valid_t,
                        "xs": xs_t,
                        "ys": ys_t,
                        "bounds": bounds_t,
                        "linear_unit": u_nm,
                        "pixel_area_m2": abs(sx_t * sy_t) * (u_m**2)
                        if u_nm != "deg"
                        else None,
                    }
                )
            res["tif_info"] = t_info
        elif ext == ".laz":
            res["kind"] = "laz"

            def _load_laz(p_lz: Path = path) -> dict[str, Any]:
                if "laz_loaded" not in res:
                    las = laspy.read(str(p_lz))
                    hdr = las.header
                    wkt_b = " ".join(
                        v.record_data_bytes().decode("utf-8", errors="ignore")
                        for v in hdr.vlrs
                        if hasattr(v, "record_data_bytes")
                    ).lower()
                    u2m = FT_US_TO_M if ("ftus" in wkt_b or "foot_us" in wkt_b) else 1.0
                    res["laz_loaded"] = {
                        "file": p_lz.name,
                        "point_count": int(hdr.point_count),
                        "x": np.asarray(las.x, dtype=np.float64),
                        "y": np.asarray(las.y, dtype=np.float64),
                        "z": np.asarray(las.z, dtype=np.float64),
                        "classification": np.asarray(
                            las.classification, dtype=np.int32
                        ),
                        "return_number": np.asarray(las.return_number, dtype=np.int32),
                        "number_of_returns": np.asarray(
                            las.number_of_returns, dtype=np.int32
                        ),
                        "withheld": np.asarray(las.withheld, dtype=bool),
                        "intensity": np.asarray(las.intensity, dtype=np.int32)
                        if hasattr(las, "intensity")
                        else np.zeros(int(hdr.point_count), dtype=np.int32),
                        "mins": [float(v) for v in hdr.mins],
                        "maxs": [float(v) for v in hdr.maxs],
                        "unit_to_m": u2m,
                    }
                return res["laz_loaded"]

            res["laz_loader"] = _load_laz
        elif ext == ".ifc":
            res["kind"] = "ifc"
        elif ext == ".gml":
            g_info = read_gml_features(path)
            res["kind"] = "gml"
            res["gml_meta"] = g_info["metadata"]
            res["rows"] = g_info["features"]
            if g_info["features"]:
                res["profile"] = build_table_profile(
                    list(g_info["features"][0].keys()), g_info["features"]
                )
        elif ext in (".txt", ".md", ".xml", ".xsd", ".html", ".docx"):
            if ext == ".docx":
                d_info = read_docx_structured(path)
                lines_out = [
                    f"[Paragraph {p['para_num']}] {p['text']}"
                    for p in d_info.get("paragraphs", [])
                ]
                for tbl in d_info.get("tables", []):
                    for r_i, r_txt in enumerate(tbl.get("rows", []), 1):
                        lines_out.append(
                            f"[Table {tbl['table_index']} row {r_i}] {r_txt}"
                        )
                res["kind"] = "text"
                res["lines"] = lines_out
                res["docx_tables"] = d_info.get("tables", [])
            elif ext == ".html":
                h_info = read_html_structured(path)
                lines_out = []
                for sec in h_info.get("sections", []):
                    for ln in sec["text"].splitlines():
                        lines_out.append(f"[{sec['heading']}] {ln}")
                for tbl in h_info.get("tables", []):
                    for r_i, r_txt in enumerate(tbl.get("rows", []), 1):
                        lines_out.append(
                            f"[Table {tbl['table_index']} ({tbl['caption']}) row {r_i}] {r_txt}"
                        )
                res["kind"] = "text"
                res["lines"] = lines_out
                res["html_tables"] = h_info.get("tables", [])
            else:
                raw_txt = decode_bytes_clean(path.read_bytes())
                if ext == ".txt" and orig.lower() in {
                    "agency.txt",
                    "routes.txt",
                    "trips.txt",
                    "stop_times.txt",
                    "stops.txt",
                    "calendar.txt",
                    "calendar_dates.txt",
                    "pathways.txt",
                    "transfers.txt",
                    "levels.txt",
                    "shapes.txt",
                    "frequencies.txt",
                    "feed_info.txt",
                    "attributions.txt",
                }:
                    fns, rows, _ = read_csv_auto(path)
                    res["kind"] = "gtfs_table"
                    res["columns"] = fns
                    res["rows"] = rows
                    if len(rows) <= 50_000 and orig.lower() not in {
                        "stop_times.txt",
                        "shapes.txt",
                    }:
                        res["profile"] = build_table_profile(fns, rows)
                else:
                    res["kind"] = "text"
                    res["lines"] = raw_txt.splitlines()
        else:
            res["kind"] = "binary"

        while len(self._parsed) >= self.max_entries:
            self._parsed.popitem(last=False)
        self._parsed[sid] = res
        return res


class QuestionWorkspace:
    """Isolated read-only Python analysis environment for a single (question, context, source_ids) item."""

    def __init__(
        self,
        cache: SourceResourceCache,
        question: str,
        context: str,
        domain: str,
        source_ids: list[str],
    ):
        self.cache = cache
        self.question = question
        self.context = context
        self.domain = domain
        self.source_ids = sorted(dict.fromkeys(source_ids))
        ctx_low = context.lower()
        self.cell_mode = (
            "display"
            if ("visibly formatted" in ctx_low or "displayed values" in ctx_low)
            else "raw"
        )

        # Include unlisted companion guides for reading context (never as allowed citation SIDs)
        companion_sids = []
        for s in self.source_ids:
            for cs in cache.companions.get(s, []):
                if cs not in self.source_ids and cs not in companion_sids:
                    companion_sids.append(cs)
        self.companion_sids = companion_sids

        self.workbooks: SourceDict = SourceDict()
        self.workbook_dfs: LazySourceDict = LazySourceDict()
        self.tables: SourceDict = SourceDict()
        self.dfs: LazySourceDict = LazySourceDict()
        self.table_profiles: SourceDict = SourceDict()
        self.gtfs_feeds: SourceDict = SourceDict()
        self.gtfs_tables: LazySourceDict = LazySourceDict()
        self.jsons: SourceDict = SourceDict()
        self.geojsons: SourceDict = SourceDict()
        self.gpkgs: SourceDict = SourceDict()
        self.pdfs: SourceDict = SourceDict()
        self.sqlite_paths: SourceDict = SourceDict()
        self.rasters: SourceDict = SourceDict()
        self.laz_clouds: LazySourceDict = LazySourceDict()
        self.ifc_models: LazySourceDict = LazySourceDict()
        self.netex_models: LazySourceDict = LazySourceDict()
        self.texts: SourceDict = SourceDict()
        self.html_tables: SourceDict = SourceDict()
        self.map_ocr: SourceDict = SourceDict()
        self.sid_by_alias: dict[str, str] = {}

        flat_gtfs_tables: dict[str, list[dict[str, str]]] = {}
        flat_gtfs_sids: dict[str, str] = {}

        all_sids = [
            s for s in (self.source_ids + self.companion_sids) if s in cache.manifest
        ]
        orig_counts = Counter(cache.manifest[s]["Original_File"] for s in all_sids)

        for sid in all_sids:
            item = cache.get_parsed(sid)
            orig = item["orig"]
            pkey = orig if orig_counts[orig] == 1 else f"{sid}__{orig}"
            self.sid_by_alias[pkey] = sid
            if orig_counts[orig] == 1:
                self.sid_by_alias[orig] = sid
            self.sid_by_alias[sid] = sid
            kind = item["kind"]

            if kind == "workbook":
                wb_obj = SheetMap(
                    {
                        sn: SheetWrapper(
                            sid, orig, sn, rows, default_mode=self.cell_mode
                        )
                        for sn, rows in item["sheets"].items()
                    }
                )
                self.workbooks.register(pkey, wb_obj, sid, orig)

                def _make_wb_dfs(sh_m: SheetMap = wb_obj) -> SheetMap:
                    out_sm = SheetMap()
                    for sn_i, sw_i in sh_m.items():
                        if not sw_i.rows:
                            out_sm[sn_i] = _as_dataframe([])
                            continue
                        hdr_idx = 0
                        for cand_r in range(min(4, len(sw_i.rows))):
                            non_num = sum(
                                1
                                for c in sw_i.rows[cand_r][:18]
                                if str(c.get("text") or "").strip()
                                and parse_smart_num(c.get("text")) is None
                            )
                            if non_num >= 2:
                                hdr_idx = cand_r
                                break
                        raw_hdr = [
                            str(c.get("text") or c.get("raw") or "").strip()
                            or col_idx_to_letter(ci)
                            for ci, c in enumerate(sw_i.rows[hdr_idx])
                        ]
                        seen_c: Counter[str] = Counter()
                        uniq_hdr = []
                        for h_c in raw_hdr:
                            seen_c[h_c] += 1
                            uniq_hdr.append(
                                h_c if seen_c[h_c] == 1 else f"{h_c}_{seen_c[h_c]}"
                            )
                        recs_w = []
                        for r1_i in range(hdr_idx + 2, len(sw_i.rows) + 1):
                            rc_i = sw_i.rows[r1_i - 1]
                            row_d: dict[str, Any] = {"_excel_row": r1_i}
                            for ci, h_u in enumerate(uniq_hdr):
                                if ci < len(rc_i):
                                    rv = rc_i[ci].get("raw")
                                    row_d[h_u] = (
                                        rv
                                        if rv is not None
                                        else str(rc_i[ci].get("text") or "").strip()
                                    )
                                else:
                                    row_d[h_u] = None
                            recs_w.append(row_d)
                        out_sm[sn_i] = _as_dataframe(recs_w)
                    return out_sm

                self.workbook_dfs.register(pkey, _make_wb_dfs, sid, orig)
            elif kind == "table":
                self.tables.register(pkey, item["rows"], sid, orig)
                self.dfs.register(
                    pkey,
                    lambda r_l=item["rows"], sc=(item.get("delimiter") == ";"): (
                        _as_dataframe(r_l, semicolon_delimited=sc)
                    ),
                    sid,
                    orig,
                )
                if "profile" in item:
                    self.table_profiles.register(pkey, item["profile"], sid, orig)
            elif kind == "gtfs_table":
                self.tables.register(pkey, item["rows"], sid, orig)
                self.dfs.register(
                    pkey,
                    lambda r_l=item["rows"], sc=(item.get("delimiter") == ";"): (
                        _as_dataframe(r_l, semicolon_delimited=sc)
                    ),
                    sid,
                    orig,
                )
                self.gtfs_tables.register(
                    pkey, lambda r_l=item["rows"]: _as_dataframe(r_l), sid, orig
                )
                if "profile" in item:
                    self.table_profiles.register(pkey, item["profile"], sid, orig)
                if sid in self.source_ids:
                    flat_gtfs_tables[orig] = item["rows"]
                    flat_gtfs_sids[orig] = sid
            elif kind == "gtfs_zip":
                self.gtfs_feeds.register(pkey, item["feed"], sid, orig)
                for gt_nm, gt_rows in item["feed"].tables.items():
                    self.gtfs_tables.register(
                        f"{pkey}:{gt_nm}",
                        lambda r_l=gt_rows: _as_dataframe(r_l),
                        gt_nm,
                    )
            elif kind == "json":
                d = item["data"]
                self.jsons.register(pkey, d, sid, orig)
                if isinstance(d, dict) and d.get("type") == "FeatureCollection":
                    self.geojsons.register(pkey, d, sid, orig)
                    if "profile" in item:
                        self.table_profiles.register(pkey, item["profile"], sid, orig)
                elif isinstance(d, list) and d and isinstance(d[0], dict):
                    self.tables.register(pkey, d, sid, orig)
                    self.dfs.register(pkey, lambda r_l=d: _as_dataframe(r_l), sid, orig)
                    if "profile" in item:
                        self.table_profiles.register(pkey, item["profile"], sid, orig)
                elif (
                    isinstance(d, dict)
                    and isinstance(d.get("features"), list)
                    and d.get("type") != "CityJSON"
                ):
                    feats = d["features"]
                    if (
                        feats
                        and isinstance(feats[0], dict)
                        and "properties" in feats[0]
                    ):
                        prop_rows = [f["properties"] for f in feats]
                        self.tables.register(pkey, prop_rows, sid, orig)
                        self.dfs.register(
                            pkey, lambda r_l=prop_rows: _as_dataframe(r_l), sid, orig
                        )
                        if "profile" in item:
                            self.table_profiles.register(
                                pkey, item["profile"], sid, orig
                            )
            elif kind == "gml":
                self.tables.register(pkey, item["rows"], sid, orig)
                self.dfs.register(
                    pkey,
                    lambda r_l=item["rows"], sc=(item.get("delimiter") == ";"): (
                        _as_dataframe(r_l, semicolon_delimited=sc)
                    ),
                    sid,
                    orig,
                )
                if "profile" in item:
                    self.table_profiles.register(pkey, item["profile"], sid, orig)
                self.jsons.register(
                    pkey,
                    {"metadata": item["gml_meta"], "feature_count": len(item["rows"])},
                    sid,
                    orig,
                )
            elif kind == "gpkg":
                self.gpkgs.register(pkey, item["layers"], sid, orig)
            elif kind == "pdf":
                self.pdfs.register(pkey, item["pages"], sid, orig)
            elif kind == "sqlite":
                self.sqlite_paths.register(pkey, item["path"], sid, orig)
            elif kind == "tif":
                self.rasters.register(pkey, item["tif_info"], sid, orig)
            elif kind == "laz":
                self.laz_clouds.register(pkey, item["laz_loader"], sid, orig)
            elif kind == "ifc":
                ifc_cached = (cache.special_caches.get("ifc") or {}).get(sid)
                if ifc_cached:

                    def _make_ifc_obj(
                        ic: dict[str, Any] = ifc_cached,
                    ) -> dict[str, Any]:
                        flat_sp = []
                        for sp in ic.get("spaces") or []:
                            row_sp = {k: v for k, v in sp.items() if k != "psets"}
                            for ps_n, ps_d in (sp.get("psets") or {}).items():
                                for pk, pv in (ps_d or {}).items():
                                    row_sp[f"{ps_n}.{pk}"] = pv
                                    if pk not in row_sp:
                                        row_sp[pk] = pv
                            flat_sp.append(row_sp)
                        return {
                            "file": ic.get("file"),
                            "declared_length_scale_m": ic.get(
                                "declared_length_scale_m", 1.0
                            ),
                            "storeys": ic.get("storey_elevations")
                            or ic.get("storeys")
                            or [],
                            "storey_space_counts": ic.get("storey_space_counts") or {},
                            "zones": ic.get("zones") or [],
                            "entity_counts": ic.get("entity_counts") or {},
                            "spaces": ic.get("spaces") or [],
                            "spaces_df": _as_dataframe(flat_sp),
                        }

                    self.ifc_models.register(pkey, _make_ifc_obj, sid, orig)
            elif kind == "text":
                self.texts.register(pkey, item["lines"], sid, orig)
                if sid in (cache.special_caches.get("netex") or {}):
                    nx_c = cache.special_caches["netex"][sid]

                    def _make_nx_obj(nx_d: dict[str, Any] = nx_c) -> dict[str, Any]:
                        st_lookup: dict[str, dict[str, Any]] = {}
                        for rows_t in self.tables.values():
                            if rows_t and any(
                                "etat" in c.lower() or "fonctionnement" in c.lower()
                                for c in rows_t[0]
                            ):
                                for r_s in rows_t:
                                    for v_s in r_s.values():
                                        sv_s = str(v_s or "").strip()
                                        if len(sv_s) >= 4:
                                            st_lookup[sv_s.lower()] = r_s
                        sp_list = list((nx_d.get("stop_places") or {}).values())
                        eq_flat = []
                        quays_flat = []
                        for sp_i in sp_list:
                            for q_i in sp_i.get("quays") or []:
                                quays_flat.append(
                                    {
                                        "stop_place_guid": sp_i.get("guid"),
                                        "stop_place_name": sp_i.get("name"),
                                        **q_i,
                                    }
                                )
                            for eq_i in sp_i.get("equipments") or []:
                                st_r = st_lookup.get(
                                    str(eq_i.get("name") or "").strip().lower(), {}
                                )
                                op_state = next(
                                    (
                                        str(v_o).strip()
                                        for k_o, v_o in st_r.items()
                                        if "etat" in k_o.lower()
                                        or "fonctionnement" in k_o.lower()
                                    ),
                                    None,
                                )
                                eq_flat.append(
                                    {
                                        "stop_place_guid": sp_i.get("guid"),
                                        "stop_place_name": sp_i.get("name"),
                                        "wheelchair_access": sp_i.get(
                                            "wheelchair_access"
                                        ),
                                        **eq_i,
                                        "csv_operational_status": op_state,
                                    }
                                )
                        return {
                            "file": nx_d.get("file"),
                            "stop_place_count": nx_d.get("stop_place_count"),
                            "total_equipment_count": nx_d.get("total_equipment_count"),
                            "stop_places": sp_list,
                            "quays": quays_flat,
                            "equipments": eq_flat,
                            "equipments_df": _as_dataframe(eq_flat),
                        }

                    self.netex_models.register(pkey, _make_nx_obj, sid, orig)
                if item.get("html_tables"):
                    self.html_tables.register(pkey, item["html_tables"], sid, orig)
                elif item.get("docx_tables"):
                    self.html_tables.register(pkey, item["docx_tables"], sid, orig)
            elif kind == "binary":
                m_ocr = (cache.special_caches.get("map_ocr") or {}).get(sid)
                if m_ocr:
                    self.map_ocr.register(pkey, m_ocr, sid, orig)
                    flat_ocr = [
                        f"[{rn}] {ln}"
                        for rn, rls in (m_ocr.get("region_lines") or {}).items()
                        for ln in rls
                    ]
                    self.texts.register(pkey, flat_ocr, sid, orig)

        if flat_gtfs_tables:
            fg_key = tuple(sorted(flat_gtfs_sids.values()))
            if fg_key in cache._flat_gtfs_cache:
                cache._flat_gtfs_cache.move_to_end(fg_key)
                fg_feed = cache._flat_gtfs_cache[fg_key]
            else:
                fg_feed = GTFSFeed("flat_gtfs", flat_gtfs_tables, flat_gtfs_sids)
                while len(cache._flat_gtfs_cache) >= 4:
                    cache._flat_gtfs_cache.popitem(last=False)
                cache._flat_gtfs_cache[fg_key] = fg_feed
            self.gtfs_feeds.register("flat_gtfs", fg_feed)

    def relevant_special_summaries(self) -> dict[str, Any]:
        """Return compact, truncation-safe non-generative spatial/3D/BIM/LAZ/NeTEx summaries matching Source_IDs."""
        sc = self.cache.special_caches
        s_set = set(self.source_ids)
        q_full_low = f"{self.question} {self.context}".lower()
        q_words = {
            w.lower()
            for w in re.findall(
                r"[A-Za-zÀ-ÿ0-9_\-]{3,}", f"{self.question} {self.context}"
            )
        }
        out: dict[str, Any] = {}

        # 1. Cross-edition NeTEx equipment diff FIRST if 2 NeTEx files are in source_ids!
        nx_sids = [s for s in self.source_ids if s in sc.get("netex", {})]
        if len(nx_sids) == 2:
            s_a, s_b = nx_sids[0], nx_sids[1]
            fa, fb = sc["netex"][s_a]["file"], sc["netex"][s_b]["file"]
            ea = set(sc["netex"][s_a]["all_equipment_ids"])
            eb = set(sc["netex"][s_b]["all_equipment_ids"])
            only_a = sorted(ea - eb)
            only_b = sorted(eb - ea)
            out["netex_diff"] = {
                f"{fa}_count": len(ea),
                f"{fb}_count": len(eb),
                "net_change_b_minus_a": len(eb) - len(ea),
                f"added_in_{fb}_count": len(only_b),
                f"removed_from_{fa}_count": len(only_a),
                "shared_count": len(ea & eb),
                f"added_in_{fb}_ids": only_b[:25],
                f"removed_from_{fa}_ids": only_a[:25],
            }

        # Emit planar_dsm_dtm FIRST (compactly filtered to matched zones if named) so LAZ never truncates it!
        for k, v in sc.get("planar_dsm_dtm", {}).items():
            if any(s in k for s in s_set):
                zones_all = v.get("zones", {})
                matched_z = {
                    zn: zv
                    for zn, zv in zones_all.items()
                    if zn.lower() in q_full_low
                    or any(
                        w in q_full_low
                        for w in zn.lower().split()
                        if len(w) >= 5 and w != "study"
                    )
                }
                out["planar_dsm_dtm"] = {
                    "dsm_file": v.get("dsm_file", "surface.tif"),
                    "dtm_file": v.get("dtm_file", "terrain.tif"),
                    "zones_file": v.get("zones_file", "StudyAreas.geojson"),
                    "grid_shape": v.get("grid_shape"),
                    "pixel_size_m": v.get("pixel_size_m"),
                    "pixel_area_m2": v.get("pixel_area_m2"),
                    "total_valid_pixels": v.get("total_valid_pixels"),
                    "zones": matched_z if matched_z else zones_all,
                    "pairwise_unions_ge6": v.get("pairwise_unions_ge6", {}),
                }

        for k, v in sc.get("aligned_raster_pairs", {}).items():
            if v.get("sid_a") in s_set or v.get("sid_b") in s_set:
                out[f"aligned_raster_pair:{k}"] = v

        for sid in self.source_ids:
            if sid in sc.get("laz", {}):
                out[f"laz:{sid}"] = sc["laz"][sid]
            if sid in sc.get("ifc", {}):
                ifc_d = sc["ifc"][sid]
                q_up = self.question
                matched_sp = [
                    sp
                    for sp in ifc_d["spaces"]
                    if (
                        sp["name"]
                        and re.search(
                            rf"(?<![A-Za-z0-9]){re.escape(str(sp['name']))}(?![A-Za-z0-9])",
                            q_up,
                        )
                    )
                    or (sp["long_name"] and sp["long_name"].lower() in q_up.lower())
                ]
                # Summarize all property-set fields across all spaces without dumping 45,000 chars!
                pset_stats: dict[str, Any] = {}
                for sp in ifc_d["spaces"]:
                    for pset_name, pdict in (sp.get("psets") or {}).items():
                        for pk, pv in (pdict or {}).items():
                            full_k = f"{pset_name}.{pk}"
                            pset_stats.setdefault(full_k, []).append(
                                "" if pv is None else str(pv).strip()
                            )
                pset_compact: dict[str, Any] = {}
                for fk, vals in pset_stats.items():
                    non_empty = [
                        v
                        for v in vals
                        if v and v not in {"-", "Undefined", "None", "$"}
                    ]
                    c_top = dict(Counter(vals).most_common(6))
                    pset_compact[fk] = {
                        "nonblank_non_dash_count": len(non_empty),
                        "distinct_nonblank_non_dash": len(set(non_empty)),
                        "top_values": c_top,
                    }
                out[f"ifc:{sid}"] = {
                    "file": ifc_d["file"],
                    "declared_length_scale_m": ifc_d.get(
                        "declared_length_scale_m", 1.0
                    ),
                    "declared_area_scale_m2": ifc_d.get("declared_area_scale_m2", 1.0),
                    "entity_counts": ifc_d.get("entity_counts", {}),
                    "storeys": ifc_d["storeys"],
                    "storey_space_counts": ifc_d.get("storey_space_counts", {}),
                    "zone_count": ifc_d.get("zone_count", 0),
                    "sample_zones": ifc_d.get("zones", [])[:4],
                    "space_count": ifc_d["space_count"],
                    "space_element_quantity_count": ifc_d[
                        "space_element_quantity_count"
                    ],
                    "pset_field_summaries": pset_compact,
                    "matched_spaces": matched_sp[:12],
                }
            if sid in sc.get("xml_meta", {}):
                out[f"xml_meta:{sid}"] = sc["xml_meta"][sid]
            if sid in sc.get("map_ocr", {}):
                mo = sc["map_ocr"][sid]
                out[f"map_ocr:{sid}"] = {
                    "file": mo.get("file"),
                    "image_size_px": mo.get("image_size_px"),
                    "detection_count": mo.get("detection_count"),
                    "top_header_and_notes": (mo.get("region_lines") or {}).get(
                        "top_header_and_notes", []
                    )[:30],
                    "bottom_left_key_and_index": (mo.get("region_lines") or {}).get(
                        "bottom_left_key_and_index", []
                    )[:35],
                }
            if sid in sc.get("netex", {}):
                nx = sc["netex"][sid]
                matched_stops = {}
                for g, v in nx["stop_places"].items():
                    nm_low = v["name"].lower()
                    nm_toks = [
                        t
                        for t in re.findall(r"[a-zà-ÿ0-9]{4,}", nm_low)
                        if t not in {"gare", "station", "saint", "ville"}
                    ]
                    if (
                        (len(nm_low) >= 4 and nm_low in q_full_low)
                        or g.lower() in q_full_low
                        or (nm_toks and any(t in q_words for t in nm_toks))
                    ):
                        matched_stops[g] = v
                out[f"netex:{sid}"] = {
                    "file": nx["file"],
                    "stop_place_count": nx["stop_place_count"],
                    "total_equipment_count": nx["total_equipment_count"],
                    "site_path_links": nx["site_path_links"],
                    "path_junctions": nx["path_junctions"],
                    "matched_stop_places": matched_stops,
                }

        for k, v in sc.get("geodesic_landcover", {}).items():
            rbb = v.get("raster_by_boundary", {})
            if k in s_set or any(s in rk for rk in rbb for s in s_set):
                want_eth = any(
                    w in q_full_low
                    for w in ("ethekwini", "durban", "mangrove", "s30e030")
                )
                want_cpt = any(
                    w in q_full_low
                    for w in ("cape town", "cape_town", "table mountain", "transition")
                )
                filt_rbb = {}
                for rk, rv in rbb.items():
                    if rv.get("raster_sid") in s_set:
                        if want_eth and not want_cpt and "ethekwini" not in rk.lower():
                            continue
                        if want_cpt and not want_eth and "cape_town" not in rk.lower():
                            continue
                        rv_clean = {
                            kk: vv for kk, vv in rv.items() if kk != "gdal_metadata"
                        }
                        filt_rbb[rk] = rv_clean
                if not filt_rbb:
                    filt_rbb = {
                        rk: {kk: vv for kk, vv in rv.items() if kk != "gdal_metadata"}
                        for rk, rv in rbb.items()
                        if rv.get("raster_sid") in s_set
                    }
                out["geodesic_landcover"] = {
                    "boundaries": v.get("boundaries", {}),
                    "raster_by_boundary": filt_rbb,
                    "transitions": v.get("transitions", {})
                    if (want_cpt or len(filt_rbb) >= 2)
                    else {},
                }

        if any(
            "3dbag" in self.cache.manifest.get(s, {}).get("Original_File", "").lower()
            for s in s_set
        ):
            cj = sc["cityjson"].get("3dbag", {})
            roofs_by_b: dict[str, dict[str, float]] = {}
            for rf in cj.get("all_lod22_roof_faces", []):
                bid = rf["building_id"]
                d_b = roofs_by_b.setdefault(
                    bid, {"faces": 0, "sum_3d_m2": 0.0, "sum_2d_m2": 0.0}
                )
                d_b["faces"] += 1
                d_b["sum_3d_m2"] += float(rf["area_3d_m2"])
                d_b["sum_2d_m2"] += float(rf["area_2d_m2"])
            for bid, d_b in roofs_by_b.items():
                s3, s2 = d_b["sum_3d_m2"], d_b["sum_2d_m2"]
                d_b["missed_m2"] = round(s3 - s2, 4)
                d_b["missed_pct_of_3d"] = (
                    round((s3 - s2) / s3 * 100.0, 4) if s3 > 0 else 0.0
                )
                d_b["sum_3d_m2"] = round(s3, 4)
                d_b["sum_2d_m2"] = round(s2, 4)
            b_slim = {}
            for bid, binfo in cj.get("buildings", {}).items():
                attrs = binfo.get("attributes", {})
                keep_a = {
                    ak: av
                    for ak, av in attrs.items()
                    if any(
                        sub in ak
                        for sub in (
                            "bouwlagen",
                            "dak",
                            "h_",
                            "opp_",
                            "volume",
                            "pand",
                            "kwaliteit",
                            "mutatie",
                        )
                    )
                }
                lods_slim = {}
                for lk, lv in (binfo.get("lods") or {}).items():
                    lods_slim[lk] = {
                        "type": lv.get("type"),
                        "volume_m3": round(float(lv["volume_m3"]), 4)
                        if lv.get("volume_m3") is not None
                        else None,
                        "surface_counts": lv.get("surface_counts"),
                        "area_3d_by_type": {
                            sk: round(float(sv), 4)
                            for sk, sv in (lv.get("area_3d_by_type") or {}).items()
                        },
                        "area_2d_by_type": {
                            sk: round(float(sv), 4)
                            for sk, sv in (lv.get("area_2d_by_type") or {}).items()
                        },
                    }
                b_slim[bid] = {
                    "first_seen_sid": binfo.get("first_seen_sid"),
                    "key_attributes": keep_a,
                    "lods": lods_slim,
                    "lod22_roof_summary": roofs_by_b.get(bid, {}),
                }
            out["cityjson_3dbag"] = {
                "files": cj.get("files", {}),
                "distinct_building_count": cj.get("distinct_building_count"),
                "duplicate_ids_across_files": cj.get("duplicate_ids_across_files"),
                "buildings": b_slim,
                "all_lod22_roof_faces": cj.get("all_lod22_roof_faces", []),
            }
        return out

    def compact_inventory_header(self) -> str:
        """Compact 1-to-8 line exact inventory counts of loaded files for Call 2 Grounded Synthesis."""
        parts: list[str] = []
        if self.tables:
            t_items = [
                f"{k}: {len(v):,} rows (cols={list(v[0].keys())[:10] if v else []})"
                for k, v in self.tables.items()
            ]
            parts.append("Tables: " + " ; ".join(t_items[:8]))
        if self.geojsons:
            g_items = [
                f"{k}: {len(v.get('features') or []):,} features ({sum(1 for f in (v.get('features') or []) if f.get('geometry') is not None):,} non-null geom)"
                for k, v in self.geojsons.items()
            ]
            parts.append("GeoJSONs: " + " ; ".join(g_items[:8]))
        if self.gpkgs:
            gp_items = [
                f"{k}: { {lk: len(lv) for lk, lv in v.items()} }"
                for k, v in self.gpkgs.items()
            ]
            parts.append("GeoPackages: " + " ; ".join(gp_items[:6]))
        if self.gtfs_feeds:
            gt_items = [
                f"{k}: { {tk: len(tv) for tk, tv in v.tables.items()} }"
                for k, v in self.gtfs_feeds.items()
            ]
            parts.append("GTFS: " + " ; ".join(gt_items[:4]))
        return "\n".join(parts)[:900]

    def get_image_crops(
        self, retrieved_chunks: list[dict[str, Any]] | None = None
    ) -> list[str]:
        """Return balanced high-DPI scanned map crops (.jpg) + visual PDF page crops (.pdf) when present."""
        mc = self.cache.special_caches.get("map_crops", {})
        img_sids = [s for s in self.source_ids if s in mc]
        if img_sids:
            ql = self.question.lower()
            per_sid: list[list[str]] = []
            for sid in img_sids:
                items = mc[sid]
                by_lbl = {}
                for it in items:
                    cand_p = Path(str(it["path"]))
                    if not cand_p.exists():
                        cand_p = (
                            self.cache.index_dir
                            / "map_crops"
                            / Path(str(it["path"]).replace("\\", "/")).name
                        )
                    if cand_p.exists():
                        by_lbl[it["label"]] = str(cand_p)
                ordered = []
                if any(
                    w in ql
                    for w in (
                        "key",
                        "color",
                        "colour",
                        "green",
                        "brown",
                        "yellow",
                        "roof",
                        "shingle",
                        "slate",
                        "tin",
                        "index",
                        "specials",
                        "city hall",
                    )
                ):
                    pref_keys = (
                        "bottom_left_key_index",
                        "top_right_header_notes",
                        "center_detail",
                        "mid_left_blocks",
                        "upper_left_blocks",
                        "lower_right_blocks",
                        "full_overview",
                    )
                elif any(
                    w in ql
                    for w in (
                        "water",
                        "pipe",
                        "hydrant",
                        "street",
                        "paved",
                        "sidewalk",
                        "scale",
                        "inch",
                        "copyright",
                        "1885",
                        "1886",
                    )
                ):
                    pref_keys = (
                        "top_right_header_notes",
                        "bottom_left_key_index",
                        "center_detail",
                        "upper_left_blocks",
                        "lower_right_blocks",
                        "full_overview",
                    )
                elif "block l" in ql or "miners" in ql or "fire eng" in ql:
                    pref_keys = (
                        "mid_left_blocks",
                        "upper_left_blocks",
                        "bottom_left_key_index",
                        "center_detail",
                        "mid_right_blocks",
                        "lower_right_blocks",
                    )
                else:
                    pref_keys = (
                        "center_detail",
                        "upper_left_blocks",
                        "lower_right_blocks",
                        "mid_left_blocks",
                        "bottom_left_key_index",
                        "top_right_header_notes",
                    )
                for k in pref_keys:
                    if k in by_lbl:
                        ordered.append(by_lbl[k])
                per_sid.append(ordered)
            interleaved: list[str] = []
            for rank in range(7):
                for lst in per_sid:
                    if rank < len(lst) and len(interleaved) < 6:
                        interleaved.append(lst[rank])
            if interleaved:
                return interleaved

        # Visual PDF page crops when question references tables/figures/charts/maps or retrieved visual PDF pages!
        pdf_mc = self.cache.special_caches.get("pdf_page_crops", {})
        pdf_sids = [s for s in self.source_ids if s in pdf_mc]
        if pdf_sids and retrieved_chunks:
            ql = self.question.lower()
            wants_vis = any(
                w in ql
                for w in (
                    "table",
                    "figure",
                    "fig.",
                    "chart",
                    "map",
                    "plot",
                    "graph",
                    "diagram",
                    "panel",
                    "bar",
                    "column",
                )
            )
            if wants_vis:
                pdf_imgs: list[str] = []
                for ch in retrieved_chunks:
                    csid = ch.get("sid", "")
                    if csid in pdf_mc:
                        m_p = re.search(
                            r"\bpage\s+(\d+)\b", str(ch.get("locator") or ""), re.I
                        )
                        if m_p:
                            p_str = m_p.group(1)
                            raw_p = pdf_mc[csid].get(p_str)
                            if raw_p:
                                cp = Path(str(raw_p))
                                if not cp.exists():
                                    cp = (
                                        self.cache.index_dir
                                        / "pdf_crops"
                                        / Path(str(raw_p).replace("\\", "/")).name
                                    )
                                if cp.exists() and str(cp) not in pdf_imgs:
                                    pdf_imgs.append(str(cp))
                                    if len(pdf_imgs) >= 3:
                                        break
                return pdf_imgs
        return []

    def schema_summary_text(self) -> str:
        """Compact schema overview of all loaded variables in the Python sandbox."""
        allowed_list = [
            f"{s} ({self.cache.manifest[s]['Original_File']})"
            for s in self.source_ids
            if s in self.cache.manifest
        ]
        lines = [
            f"Allowed Citation Source_IDs: {json.dumps(allowed_list)}",
        ]
        if self.workbooks:
            many_wb = len(self.workbooks) > 2
            for wb_name, sh_map in self.workbooks.items():
                sh_names = [repr(sn) for sn in sh_map.keys()]
                title_hint = ""
                if "Cover_Sheet" in sh_map and sh_map["Cover_Sheet"].rows:
                    c_a1 = str(
                        sh_map["Cover_Sheet"].rows[0][0].get("text") or ""
                    ).strip()
                    if c_a1:
                        title_hint = f" title={c_a1[:68]!r},"
                lines.append(
                    f"Workbook workbooks[{wb_name!r}]:{title_hint} sheets=[{', '.join(sh_names)}] (methods: .cell('AA9'), .cell_info('AA9'), .row(2), .search('regex'))"
                )
                if not many_wb:
                    for sn, sw in list(sh_map.items())[:8]:
                        lines.append(f"  - {sw.overview()}")
        if self.tables:
            for tname, rows in self.tables.items():
                cols = list(rows[0].keys())[:24] if rows else []
                srow = json.dumps(rows[0], ensure_ascii=False)[:320] if rows else "{}"
                lines.append(
                    f"Table tables[{tname!r}]: {len(rows):,} rows, cols={cols}, row0={srow}"
                )
        if self.gtfs_feeds:
            for fname, feed in self.gtfs_feeds.items():
                tdesc = {k: len(v) for k, v in feed.tables.items()}
                lines.append(
                    f"GTFS gtfs_feeds[{fname!r}]: tables={tdesc} "
                    f"(methods: .active_services('YYYYMMDD', apply_exceptions=True), .active_trips('YYYYMMDD'), "
                    f".pathway_shortest_path(orig, dest, allowed_modes={{'1','5','6','7'}}), .stops_within_radius_m(stop_id, r_m), .trip_endpoints(trip_id))"
                )
        if self.geojsons:
            for gname, gj in self.geojsons.items():
                feats = gj.get("features") or []
                non_null_g = sum(1 for f in feats if f.get("geometry") is not None)
                p0 = json.dumps(
                    feats[0].get("properties") if feats else {}, ensure_ascii=False
                )[:300]
                lines.append(
                    f"GeoJSON geojsons[{gname!r}]: {len(feats):,} features ({non_null_g:,} non-null geom), crs={gj.get('crs')}, feat0_props={p0}"
                )
        if self.gpkgs:
            for gname, lyrs in self.gpkgs.items():
                ldesc = {k: len(v) for k, v in lyrs.items()}
                lines.append(f"GeoPackage gpkgs[{gname!r}]: layers={ldesc}")
        if self.sqlite_paths:
            for sname, spath in self.sqlite_paths.items():
                con = sqlite3.connect(f"file:{spath}?mode=ro", uri=True)
                tinfo = []
                extra_sq = []
                for (t,) in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall():
                    cnt = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                    cols = [
                        r[1]
                        for r in con.execute(f'PRAGMA table_info("{t}")').fetchall()
                    ]
                    tinfo.append(f"{t}({cnt:,}r, {cols})")
                    if cnt <= 25:
                        mrows = con.execute(f'SELECT * FROM "{t}"').fetchall()
                        extra_sq.append(f"  {t} rows: {str(mrows)[:900]}")
                    else:
                        s3 = con.execute(f'SELECT * FROM "{t}" LIMIT 3').fetchall()
                        extra_sq.append(f"  {t} sample_3_rows: {str(s3)[:550]}")
                    if "labels_json" in cols:
                        lbls = con.execute(
                            f'SELECT labels_json, COUNT(*) FROM "{t}" GROUP BY labels_json ORDER BY COUNT(*) DESC LIMIT 12'
                        ).fetchall()
                        extra_sq.append(f"  {t}.labels_json: {lbls}")
                    elif "relationship_type" in cols:
                        rels = con.execute(
                            f'SELECT relationship_type, COUNT(*) FROM "{t}" GROUP BY relationship_type ORDER BY COUNT(*) DESC LIMIT 12'
                        ).fetchall()
                        extra_sq.append(f"  {t}.relationship_type: {rels}")
                con.close()
                lines.append(
                    f"SQLite query_sqlite({sname!r}, sql_str): tables={', '.join(tinfo)}"
                )
                lines.extend(extra_sq)
        if self.pdfs:
            for pname, pages in self.pdfs.items():
                lines.append(
                    f"PDF pdfs[{pname!r}]: {len(pages)} physical pages (1-indexed dicts with 'physical_page', 'text', optional 'original_physical_page')"
                )
        if self.html_tables:
            for hname, htbls in self.html_tables.items():
                caps = [
                    f"#{t.get('table_index')}: {str(t.get('caption') or '')[:55]} ({len(t.get('rows') or [])}r)"
                    for t in htbls[:10]
                ]
                lines.append(
                    f"HTML/Doc Tables html_tables[{hname!r}]: {len(htbls)} tables {caps} (each dict has 'table_index', 'caption', 'rows' list of ' | '-delimited strings)"
                )
        if self.map_ocr:
            for mname, mobj in self.map_ocr.items():
                lines.append(
                    f"Scanned Map OCR map_ocr[{mname!r}]: size={mobj.get('image_size_px')}, detections={mobj.get('detection_count')} dicts('text','cx','cy','bbox','tints')"
                )
        if self.rasters:
            for rname, rinfo in self.rasters.items():
                lines.append(
                    f"Raster rasters[{rname!r}]: shape={rinfo['shape']}, dtype={rinfo['dtype']}, scale={rinfo['scale']}, nodata={rinfo['nodata']}, bounds={rinfo.get('bounds')} (helper: clip_raster_to_geom({rname!r}, geom))"
                )
        if self.laz_clouds:
            lines.append(
                f"LiDAR Point Clouds laz_clouds[{list(self.laz_clouds.keys())!r}]: arrays ('x','y','z','classification','return_number','number_of_returns','withheld','unit_to_m') + helper select_laz_in_geom(laz_name, geom)"
            )
        if self.ifc_models:
            for iname in self.ifc_models.keys():
                lines.append(
                    f"IFC BIM Model ifc_models[{iname!r}]: keys=('spaces', 'spaces_df' [flattened Psets + footprint_m2 + z_min_m + z_max_m + storey], 'storeys' [with elevation_m], 'zones', 'entity_counts')"
                )
        if self.netex_models:
            for nname in self.netex_models.keys():
                lines.append(
                    f"NeTEx Accessibility XML netex_models[{nname!r}]: keys=('stop_places', 'equipments', 'equipments_df' [pre-joined with csv_operational_status & dist_to_centroid_m], 'quays')"
                )
        spec = self.relevant_special_summaries()
        if spec:
            lines.append(
                f"Precomputed Spatial/3D/BIM/LAZ/NeTEx Dictionary `special`: keys={list(spec.keys())}"
            )
            spec_str = json.dumps(spec, ensure_ascii=False)
            lines.append(f"Precomputed `special` excerpt:\n{spec_str[:4800]}")
        lines.append(
            f"Spreadsheet Default Value Mode from Context: '{self.cell_mode}' ('display' uses visible formatted text; 'raw' uses unrounded stored cell floats)."
        )
        return "\n".join(lines)

    def compact_modality_schema_text(self, max_chars: int = 1400) -> str:
        """Modality-filtered <=1,400-char schema summary listing ONLY globals actually loaded in this workspace."""
        allowed_list = [
            f"{s} ({self.cache.manifest[s]['Original_File']})"
            for s in self.source_ids
            if s in self.cache.manifest
        ]
        entries: list[str] = [
            f"Allowed SIDs: {', '.join(allowed_list[:10])}",
        ]
        if self.ifc_models:
            for iname in self.ifc_models.keys():
                entries.append(
                    f"ifc_models[{iname!r}]: dict('spaces', 'spaces_df' [Psets+footprint_m2+z_min_m+z_max_m+storey], 'storeys' [elevation_m], 'zones')"
                )
        if self.netex_models:
            for nname in self.netex_models.keys():
                entries.append(
                    f"netex_models[{nname!r}]: dict('stop_places', 'equipments_df' [csv_operational_status, dist_to_centroid_m], 'quays')"
                )
        if self.rasters:
            for rname, rinfo in list(self.rasters.items())[:4]:
                entries.append(
                    f"rasters[{rname!r}]: shape={rinfo['shape']}, dtype={rinfo['dtype']}, px_m2={rinfo.get('pixel_area_m2')} (clip_raster_to_geom({rname!r}, geom))"
                )
        if self.laz_clouds:
            entries.append(
                f"laz_clouds[{list(self.laz_clouds.keys())!r}]: ('x','y','z','classification','return_number','withheld') + select_laz_in_geom(laz_name, geom)"
            )
        if self.sqlite_paths:
            for sname, spath in self.sqlite_paths.items():
                con = sqlite3.connect(f"file:{spath}?mode=ro", uri=True)
                try:
                    t_names = [
                        r[0]
                        for r in con.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        ).fetchall()
                        if not str(r[0]).lower().startswith(("sqlite_", "rtree_"))
                    ]
                    t_brief = []
                    for tn in t_names[:6]:
                        cols = [
                            r[1]
                            for r in con.execute(
                                f'PRAGMA table_info("{tn}")'
                            ).fetchall()
                        ][:10]
                        t_brief.append(f"{tn}({cols})")
                finally:
                    con.close()
                entries.append(
                    f"query_sqlite({sname!r}, sql): tables={', '.join(t_brief)}"
                )
        if self.gtfs_feeds:
            for fname, feed in self.gtfs_feeds.items():
                entries.append(
                    f"gtfs_feeds[{fname!r}]: tables={list(feed.tables.keys())} (.active_services('YYYYMMDD'), .active_trips('YYYYMMDD'), .pathway_shortest_path(o,d))"
                )
        if self.workbooks:
            for wb_name, sh_map in list(self.workbooks.items())[:4]:
                entries.append(
                    f"workbooks[{wb_name!r}] (mode={self.cell_mode!r}): sheets={list(sh_map.keys())[:8]} (.cell('AA9'), .row(2), .search('rx'))"
                )
        if self.tables:
            for tname, rows in list(self.tables.items())[:5]:
                cols = list(rows[0].keys())[:12] if rows else []
                entries.append(
                    f"tables[{tname!r}] / dfs[{tname!r}]: {len(rows):,} rows, cols={cols}"
                )
        if self.geojsons:
            for gname, gj in list(self.geojsons.items())[:4]:
                feats = gj.get("features") or []
                p_keys = (
                    list((feats[0].get("properties") or {}).keys())[:10]
                    if feats
                    else []
                )
                entries.append(
                    f"geojsons[{gname!r}]['features']: {len(feats):,} feats, props={p_keys}"
                )
        if self.gpkgs:
            for gname, lyrs in list(self.gpkgs.items())[:3]:
                entries.append(
                    f"gpkgs[{gname!r}]: layers={ {lk: len(lv) for lk, lv in lyrs.items()} }"
                )
        if self.html_tables:
            entries.append(
                f"html_tables: keys={list(self.html_tables.keys())[:5]} (list of {{'caption','rows'}})"
            )
        if self.pdfs:
            entries.append(
                f"pdfs: { {k: len(v) for k, v in list(self.pdfs.items())[:5]} } (1-indexed page dicts)"
            )
        if self.texts:
            entries.append(
                f"texts: { {k: len(v) for k, v in list(self.texts.items())[:5]} }"
            )
        if self.jsons:
            j_parts: list[str] = []
            for jname, jobj in list(self.jsons.items())[:5]:
                if isinstance(jobj, list) and jobj and isinstance(jobj[0], dict):
                    j_parts.append(
                        f"{jname!r}(list[{len(jobj)}], keys={list(jobj[0].keys())[:8]})"
                    )
                elif isinstance(jobj, dict):
                    j_parts.append(f"{jname!r}(dict, keys={list(jobj.keys())[:8]})")
                else:
                    j_parts.append(f"{jname!r}({type(jobj).__name__})")
            entries.append("jsons: " + "; ".join(j_parts))
        if self.map_ocr:
            entries.append(f"map_ocr: keys={list(self.map_ocr.keys())[:4]}")

        out_lines: list[str] = []
        used = 0
        for ent in entries:
            need = len(ent) + (1 if out_lines else 0)
            if used + need > max_chars:
                rem = max_chars - used - (1 if out_lines else 0)
                if rem >= 60:
                    out_lines.append(ent[:rem])
                break
            out_lines.append(ent)
            used += need
        return "\n".join(out_lines)[:max_chars]

    def build_call1_starter_code(self, max_chars: int = 950) -> str:
        """Build a concrete, directly runnable Python starter skeleton listing active workspace globals & keys for `/no_think` Call 1b."""
        q_low_s = f"{self.question} {self.context}".lower()

        def _q_sort_keys(d_map: Any) -> list[str]:
            return sorted(
                list(d_map.keys()),
                key=lambda k: (
                    0
                    if any(
                        tok in k.lower()
                        for tok in re.findall(r"[a-z]{4,}", q_low_s)
                        if tok
                        not in {
                            "from",
                            "with",
                            "that",
                            "this",
                            "what",
                            "when",
                            "does",
                            "file",
                            "data",
                        }
                    )
                    else 1,
                    k.lower(),
                ),
            )

        lines: list[str] = []
        probe_stmt: str | None = None
        if self.tables:
            t_keys = _q_sort_keys(self.tables)
            col_sets: list[tuple[str, set[str]]] = []
            for ti, tname in enumerate(t_keys[:3]):
                rows = self.tables[tname]
                cols = list(rows[0].keys())[:10] if rows else []
                col_sets.append((tname, set(rows[0].keys()) if rows else set()))
                var = "df" if ti == 0 else f"df{ti + 1}"
                sample_r0 = (
                    {k: str(rows[0].get(k, ""))[:22] for k in cols[:5]} if rows else {}
                )
                if tname in self.dfs and not tname.lower().endswith(".json"):
                    lines.append(
                        f"{var} = dfs[{tname!r}]  # {len(rows):,} rows; cols={cols}; row0={sample_r0}"
                    )
                elif tname in self.jsons:
                    lines.append(
                        f"{var} = jsons[{tname!r}]  # {len(rows):,} records; keys={cols}"
                    )
                else:
                    lines.append(
                        f"{var} = tables[{tname!r}]  # {len(rows):,} rows; cols={cols}; row0={sample_r0}"
                    )
                if probe_stmt is None:
                    probe_stmt = f'print("loaded_rows:", len({var}))'
            if len(col_sets) >= 2:
                shared_k = sorted(
                    (col_sets[0][1] & col_sets[1][1])
                    - {"", "id", "status", "year", "date"}
                )
                if shared_k:
                    lines.append(
                        f"# Shared join key(s) between df & df2: {shared_k[:4]}"
                    )
        if self.workbooks:
            wb_keys = [
                k
                for k in _q_sort_keys(self.workbooks)
                if not (
                    k.lower().endswith(".ods")
                    and any(
                        ok.lower().endswith(".xlsx")
                        and Path(ok).stem.lower() == Path(k).stem.lower()
                        for ok in self.workbooks.keys()
                    )
                )
            ] or _q_sort_keys(self.workbooks)
            for wi, wb_name in enumerate(wb_keys[:2]):
                sh_map = self.workbooks[wb_name]
                shs = [
                    sn
                    for sn in sh_map.keys()
                    if re.sub(r"[\s_]+", " ", sn.strip().lower())
                    not in ("cover sheet", "contents", "table of contents", "notes")
                ][:8] or list(sh_map.keys())[:8]
                var = "wb" if wi == 0 else f"wb{wi + 1}"
                lines.append(
                    f"{var} = workbooks[{wb_name!r}]  # sheets={shs}; use {var}[sh].search('term') or workbook_dfs[{wb_name!r}][sh]"
                )
                if probe_stmt is None:
                    probe_stmt = f'print("loaded_sheets:", list({var}.keys()))'
        if self.geojsons:
            for gi, gname in enumerate(_q_sort_keys(self.geojsons)[:2]):
                gj = self.geojsons[gname]
                feats = gj.get("features") or []
                gtypes = Counter(
                    (f.get("geometry") or {}).get("type", "None") for f in feats[:400]
                )
                pkeys = (
                    list((feats[0].get("properties") or {}).keys())[:8] if feats else []
                )
                var = "feats" if gi == 0 else f"feats{gi + 1}"
                lines.append(
                    f"{var} = geojsons[{gname!r}]['features']  # n={len(feats):,}, geoms={dict(gtypes)}, props={pkeys}"
                )
                if probe_stmt is None:
                    probe_stmt = f'print("loaded_features:", len({var}))'
        if self.gpkgs:
            for gname in _q_sort_keys(self.gpkgs)[:2]:
                lyrs = self.gpkgs[gname]
                lines.append(
                    f"gpkg = gpkgs[{gname!r}]  # layers={ {lk: len(lv) for lk, lv in lyrs.items()} }"
                )
                if probe_stmt is None:
                    probe_stmt = 'print("loaded_layers:", list(gpkg.keys()))'
        if self.jsons:
            for ji, jname in enumerate(_q_sort_keys(self.jsons)[:3]):
                jobj = self.jsons[jname]
                var = "jdata" if ji == 0 else f"jdata{ji + 1}"
                if isinstance(jobj, list) and jobj and isinstance(jobj[0], dict):
                    lines.append(
                        f"{var} = jsons[{jname!r}]  # list[{len(jobj)}], keys={list(jobj[0].keys())[:8]}"
                    )
                    if probe_stmt is None:
                        probe_stmt = f'print("loaded_records:", len({var}))'
                elif isinstance(jobj, dict):
                    lines.append(
                        f"{var} = jsons[{jname!r}]  # dict, keys={list(jobj.keys())[:8]}"
                    )
                    if probe_stmt is None:
                        probe_stmt = f'print("loaded_keys:", list({var}.keys())[:8])'
        if self.ifc_models:
            iname = next(iter(self.ifc_models.keys()))
            lines.append(
                f"sp_df = ifc_models[{iname!r}]['spaces_df']  # cols include Psets, footprint_m2, z_min_m, z_max_m, storey"
            )
            if probe_stmt is None:
                probe_stmt = 'print("loaded_spaces:", len(sp_df))'
        if self.netex_models:
            nname = next(iter(self.netex_models.keys()))
            lines.append(
                f"eq_df = netex_models[{nname!r}]['equipments_df']  # includes csv_operational_status, dist_to_centroid_m"
            )
            if probe_stmt is None:
                probe_stmt = 'print("loaded_equipments:", len(eq_df))'
        if self.sqlite_paths:
            sname = next(iter(self.sqlite_paths.keys()))
            lines.append(
                f"rows = query_sqlite({sname!r}, 'SELECT name FROM sqlite_master WHERE type=\"table\"')"
            )
            if probe_stmt is None:
                probe_stmt = 'print("sqlite_tables:", len(rows))'
        if self.gtfs_feeds:
            fname = next(iter(self.gtfs_feeds.keys()))
            lines.append(
                f"feed = gtfs_feeds[{fname!r}]  # tables={list(self.gtfs_feeds[fname].tables.keys())[:8]}"
            )
            if probe_stmt is None:
                probe_stmt = 'print("gtfs_tables:", list(feed.tables.keys())[:8])'
        if self.rasters:
            rname = _q_sort_keys(self.rasters)[0]
            lines.append(
                f"rinfo = rasters[{rname!r}]  # shape={self.rasters[rname]['shape']}, px_m2={self.rasters[rname].get('pixel_area_m2')}"
            )
            if probe_stmt is None:
                probe_stmt = 'print("raster_shape:", rinfo["shape"])'
        if self.laz_clouds:
            lname = _q_sort_keys(self.laz_clouds)[0]
            lines.append(
                f"lz = laz_clouds[{lname!r}]  # keys=('x','y','z','classification','withheld','unit_to_m','point_count')"
            )
            if probe_stmt is None:
                probe_stmt = 'print("laz_points:", lz["point_count"])'
        if self.html_tables:
            hkeys = _q_sort_keys(self.html_tables)
            lines.append(
                f"htbls = html_tables[{hkeys[0]!r}]  # available={hkeys[:4]}; each {{'caption','rows'}}"
            )
            if probe_stmt is None:
                probe_stmt = 'print("html_tables:", len(htbls))'
        if self.pdfs and len(lines) < 4:
            pkeys = _q_sort_keys(self.pdfs)
            lines.append(
                f"pages = pdfs[{pkeys[0]!r}]  # available={pkeys[:4]} ({len(self.pdfs[pkeys[0]])} pages)"
            )
            if probe_stmt is None:
                probe_stmt = 'print("pdf_pages:", len(pages))'
        if not lines and self.texts:
            txkeys = _q_sort_keys(self.texts)
            lines.append(
                f"doc_lines = texts[{txkeys[0]!r}]  # {len(self.texts[txkeys[0]])} lines; available={txkeys[:4]}"
            )
            if probe_stmt is None:
                probe_stmt = 'print("text_lines:", len(doc_lines))'
        if probe_stmt is None:
            probe_stmt = 'print("workspace_sources:", len(manifest))'
        # Fit lines cleanly inside max_chars while ALWAYS preserving the runnable probe_stmt at the end!
        kept: list[str] = []
        budget = max(80, max_chars - len(probe_stmt) - 2)
        used = 0
        for ln in lines:
            need = len(ln) + (1 if kept else 0)
            if used + need > budget:
                break
            kept.append(ln)
            used += need
        kept.append(probe_stmt)
        return "\n".join(kept)

    def build_call1_globals_summary(self, max_chars: int = 1600) -> str:
        """Query-prioritized non-code summary of exact pre-loaded global keys & columns (zero mid-line truncation!)."""
        q_low = f"{self.question} {self.context}".lower()
        q_toks = {
            t.lower()
            for t in re.findall(r"[A-Za-z0-9_]{2,}", f"{self.question} {self.context}")
        }

        def _q_rank(name: str, extra: str = "") -> tuple[int, str]:
            blob = f"{name} {extra}".lower()
            hits = sum(1 for qt in q_toks if qt in blob)
            return (-hits, name)

        parts: list[str] = []
        if self.dfs or self.tables:
            all_tkeys = list(
                dict.fromkeys(list(self.dfs.keys()) + list(self.tables.keys()))
            )
            all_tkeys.sort(
                key=lambda k: _q_rank(
                    k,
                    " ".join(list((self.tables.get(k) or [{}])[0].keys())[:30]),
                )
            )
            t_desc = []
            max_cols_show = 24 if len(all_tkeys) <= 2 else 14
            for k in all_tkeys[:12]:
                rows = self.tables.get(k) or []
                raw_cols = list(rows[0].keys()) if rows else []
                # Put query-matching columns FIRST so columns like DHP / bikes_allowed / Location are never truncated!
                matched_c = [
                    c for c in raw_cols if any(qt in c.lower() for qt in q_toks)
                ]
                other_c = [c for c in raw_cols if c not in matched_c]
                show_cols = (matched_c + other_c)[:max_cols_show]
                in_dfs = k in self.dfs
                tag = "dfs/tables" if in_dfs else "tables"
                # Hint European decimal-comma columns cleanly when present
                eu_hint = ""
                if rows:
                    n_r = len(rows)
                    st_r = max(1, n_r // 60)
                    sample_rows = rows[:60] + (rows[::st_r] if n_r > 60 else [])
                    eu_cols = [
                        c
                        for c in show_cols[:10]
                        if is_european_decimal_comma_column(
                            [
                                str(r.get(c)).strip()
                                for r in sample_rows
                                if r.get(c) is not None and str(r.get(c)).strip() != ""
                            ]
                        )
                    ]
                    if eu_cols:
                        eu_hint = ", decimal_comma_cols->use dfs[k] or parse_num(v)"
                t_desc.append(
                    f"{k!r} ({tag}, {len(rows):,}r, cols={show_cols}{eu_hint})"
                )
            parts.append("dfs / tables keys: " + "; ".join(t_desc))
        if self.workbooks:
            wb_items = sorted(
                self.workbooks.items(),
                key=lambda kv: _q_rank(kv[0], " ".join(kv[1].keys())),
            )
            wb_desc = [f"{k!r} (sheets={list(v.keys())[:8]})" for k, v in wb_items[:4]]
            parts.append("workbooks / workbook_dfs keys: " + "; ".join(wb_desc))
        if self.geojsons:
            gj_items = sorted(
                self.geojsons.items(),
                key=lambda kv: (
                    0
                    if (
                        (kv[1].get("features") or [])
                        and (kv[1]["features"][0].get("properties") or {})
                    )
                    else 1,
                    _q_rank(
                        kv[0],
                        " ".join(
                            list(
                                (
                                    (kv[1].get("features") or [{}])[0].get("properties")
                                    or {}
                                ).keys()
                            )[:16]
                        ),
                    ),
                    -len(kv[1].get("features") or []),
                ),
            )
            gj_desc = []
            for k, v in gj_items[:6]:
                feats = v.get("features") or []
                gtype = (
                    ((feats[0].get("geometry") or {}).get("type") or "None")
                    if feats
                    else "Empty"
                )
                pkeys = list(
                    ((feats[0].get("properties") or {}) if feats else {}).keys()
                )
                mp = [
                    c
                    for c in pkeys
                    if c.lower() in q_low
                    or any(qt in c.lower() for qt in q_toks)
                    or c.lower()
                    in ("pflanzjahr", "baumnummer", "gisid", "rnb_id", "x", "y")
                ]
                op = [c for c in pkeys if c not in mp]
                gj_desc.append(
                    f"{k!r} ({len(feats):,} {gtype} feats, props={(mp + op)[:14]})"
                )
            parts.append("geojsons keys: " + "; ".join(gj_desc))
        if self.jsons:
            j_items = sorted(self.jsons.items(), key=lambda kv: _q_rank(kv[0]))
            j_desc = []
            for k, v in j_items[:6]:
                if isinstance(v, dict):
                    j_desc.append(f"{k!r} (dict, keys={list(v.keys())[:8]})")
                elif isinstance(v, list) and v and isinstance(v[0], dict):
                    sub_hints = []
                    for nk in ("plots", "ext_ids", "addresses"):
                        nv = v[0].get(nk)
                        if isinstance(nv, list) and nv and isinstance(nv[0], dict):
                            sub_hints.append(f"{nk}[0]={list(nv[0].keys())[:4]}")
                    sh_s = (", " + "; ".join(sub_hints)) if sub_hints else ""
                    j_desc.append(
                        f"{k!r} (list[{len(v):,}], item0_keys={list(v[0].keys())[:9]}{sh_s})"
                    )
                else:
                    j_desc.append(f"{k!r} ({type(v).__name__}, n={len(v)})")
            parts.append("jsons keys: " + "; ".join(j_desc))
        if self.gpkgs:
            parts.append(f"gpkgs keys: {list(self.gpkgs.keys())[:4]}")
        if self.ifc_models:
            ifc_descs = []
            for ik, im in list(self.ifc_models.items())[:2]:
                sp_list = im.get("spaces") or []
                sp0_keys = (
                    list(sp_list[0].keys())[:10]
                    if sp_list and isinstance(sp_list[0], dict)
                    else []
                )
                sp_df = im.get("spaces_df")
                df_cols = (
                    list(sp_df.columns)[:12]
                    if sp_df is not None and hasattr(sp_df, "columns")
                    else []
                )
                pset_info = ""
                if sp_list and isinstance(sp_list[0].get("psets"), dict):
                    ps_map = {
                        pk: list(pv.keys())[:6]
                        for pk, pv in list(sp_list[0]["psets"].items())[:4]
                        if isinstance(pv, dict)
                    }
                    pset_info = f", sample_psets={ps_map}"
                ifc_descs.append(
                    f"{ik!r} (spaces={len(sp_list)}, keys=['spaces','spaces_df','storeys','zones'], "
                    f"spaces[0]_keys={sp0_keys}, spaces_df_cols={df_cols}{pset_info}; "
                    f"access pset via sp['psets'].get(pset_name,{{}}).get(prop) or spaces_df)"
                )
            parts.append("ifc_models keys: " + "; ".join(ifc_descs))
        if self.netex_models:
            parts.append(
                f"netex_models keys: {list(self.netex_models.keys())[:2]} (dict: equipments_df, stop_places, quays)"
            )
        if self.sqlite_paths:
            sq_descs = []
            for sk, spath in list(self.sqlite_paths.items())[:2]:
                tbl_s = ""
                try:
                    con_s = sqlite3.connect(f"file:{spath}?mode=ro", uri=True)
                    try:
                        tnames = [
                            row[0]
                            for row in con_s.execute(
                                "SELECT name FROM sqlite_master WHERE type='table'"
                            ).fetchall()
                        ]
                        t_parts = []
                        for tn in tnames[:6]:
                            cols_t = [
                                c[1]
                                for c in con_s.execute(
                                    f'PRAGMA table_info("{tn}")'
                                ).fetchall()
                            ]
                            t_parts.append(f"{tn}({', '.join(cols_t[:8])})")
                        if t_parts:
                            tbl_s = f" tables=[{'; '.join(t_parts)}]"
                    finally:
                        con_s.close()
                except Exception:
                    pass
                sq_descs.append(f"{sk!r}{tbl_s}")
            parts.append(
                "query_sqlite(db, sql) dbs: "
                + "; ".join(sq_descs)
                + " (use json_extract(properties_json, '$.key') for JSON cols)"
            )
        if self.gtfs_feeds:
            gtfs_desc = [
                f"{k!r} (feed.tables keys={sorted(list(v.tables.keys()))[:8]})"
                for k, v in list(self.gtfs_feeds.items())[:3]
            ]
            parts.append("gtfs_feeds keys: " + "; ".join(gtfs_desc))
        if self.rasters:
            parts.append(
                f"rasters keys: {list(self.rasters.keys())[:4]} (use clip_raster_to_geom(tif_key, geom))"
            )
        if self.laz_clouds:
            parts.append(
                f"laz_clouds keys: {list(self.laz_clouds.keys())[:2]} "
                "(dict keys: point_count, x, y, z, classification, return_number, number_of_returns, withheld, intensity, mins, maxs, unit_to_m)"
            )
        if self.html_tables:
            parts.append(f"html_tables keys: {list(self.html_tables.keys())[:4]}")
        if self.pdfs:
            parts.append(
                f"pdfs keys: {list(self.pdfs.keys())[:4]} (list of dicts with 'physical_page','text')"
            )
        if self.texts:
            parts.append(f"texts keys: {list(self.texts.keys())[:6]}")

        # Join complete lines up to max_chars without mid-line chopping
        kept: list[str] = []
        used = 0
        for p in parts:
            if len(p) > max_chars and not kept:
                kept.append(p[:max_chars])
                break
            if used + len(p) + 1 > max_chars:
                rem = max_chars - used - 1
                if rem >= 120:
                    kept.append(p[:rem])
                break
            kept.append(p)
            used += len(p) + 1
        return "\n".join(kept)

    def focused_inspection_hints(
        self, focus_orig_files: list[str] | None = None
    ) -> str:
        """Question-specific sheet previews when a Case contains >2 workbooks (kept outside static prefix)."""
        if len(self.workbooks) <= 2:
            return ""
        q_terms = {
            t.lower()
            for t in re.findall(r"[A-Za-z0-9_]+", f"{self.question} {self.context}")
            if len(t) >= 3
        }
        focus_set = {f.lower() for f in (focus_orig_files or [])}
        scored: list[tuple[float, str, Any]] = []
        for wb_name, sh_map in self.workbooks.items():
            score = 5.0 if wb_name.lower() in focus_set else 0.0
            meta_txt = wb_name.lower()
            for sn, sw in list(sh_map.items())[:4]:
                for r in sw.rows[:8]:
                    meta_txt += (
                        " "
                        + " ".join(
                            str(c.get("text") or "") for c in r[:6] if c.get("text")
                        ).lower()
                    )
            for qt in q_terms:
                if qt in meta_txt:
                    score += 1.0
            scored.append((score, wb_name, sh_map))
        scored.sort(key=lambda x: (-x[0], x[1]))
        out = []
        for _, wb_name, sh_map in scored[:3]:
            out.append(f"Focused Sheet Previews for workbooks[{wb_name!r}]:")
            for sn, sw in list(sh_map.items())[:6]:
                if sn == "Table_of_Contents":
                    continue
                out.append(f"  - {sw.overview()}")
        return "\n".join(out)[:2200]

    def run_runtime_explore_probe(self, max_chars: int = 2000) -> str:
        """R10 Pillar 1: Zero-LLM-call deterministic live runtime schema/value probe (`Explore -> Compute`) across all loaded modalities."""
        q_low = (self.question or "").lower()
        q_toks = {
            t.lower()
            for t in re.findall(r"[A-Za-z0-9_]{2,}", f"{self.question} {self.context}")
        }
        lines: list[str] = []

        # 1. Tables / DataFrames: semantic-affinity ranked counts, query-relevant top value_counts (exposes parenthetical labels!), null vs whitespace blanks
        if self.tables:
            sem_table_boost = {
                "transfers.txt": (
                    "transfer",
                    "remain on board",
                    "through",
                    "in-seat",
                    "separation",
                ),
                "pathways.txt": (
                    "pathway",
                    "stairs",
                    "escalator",
                    "lift",
                    "step-free",
                    "entrance",
                    "platform",
                    "walk",
                ),
                "stops.txt": (
                    "stop",
                    "station",
                    "entrance",
                    "platform",
                    "wheelchair",
                    "closest",
                    "distance",
                ),
                "stop_times.txt": (
                    "arrival",
                    "departure",
                    "time",
                    "through",
                    "separation",
                    "earliest",
                    "schedule",
                ),
                "trips.txt": ("trip", "bike", "wheelchair", "route", "bus", "service"),
                "routes.txt": ("route", "bus", "replacement", "train"),
                "calendar.txt": (
                    "calendar",
                    "holiday",
                    "boxing",
                    "weekday",
                    "sunday",
                    "saturday",
                    "end_date",
                ),
                "calendar_dates.txt": ("exception", "holiday", "boxing", "date"),
            }
            scored_t: list[tuple[int, str, list[dict[str, Any]]]] = []
            for tn, rows in self.tables.items():
                if not rows or not isinstance(rows[0], dict):
                    continue
                tl = tn.lower()
                stem = tl.rsplit(".", 1)[0]
                sc = 10 if (stem and stem in q_low) else 0
                sc += sum(2 for c in rows[0].keys() if c.lower() in q_low)
                if tl in sem_table_boost and any(
                    kw in q_low for kw in sem_table_boost[tl]
                ):
                    sc += 12
                # Deprioritize 1-row agency metadata tables when richer tables exist
                if len(rows) <= 2 and len(self.tables) >= 3:
                    sc -= 6
                scored_t.append((sc, tn, rows))
            scored_t.sort(key=lambda x: (-x[0], x[1]))
            _geom_col_names = {"shape", "point", "geometry", "geom", "wkt_geom"}
            for _, tn, rows in scored_t[:2]:
                cols = list(rows[0].keys())
                q_cols = [
                    c
                    for c in cols
                    if c.lower() not in _geom_col_names
                    and (
                        c.lower() in q_low
                        or any(t in c.lower() for t in q_toks if len(t) >= 4)
                    )
                ]
                if not q_cols:
                    # Prefer nested list[dict] cols & non-geometry cols so rich sub-records (e.g., plots/ext_ids) are never cut off
                    nested_cols = [
                        c
                        for c in cols
                        if c.lower() not in _geom_col_names
                        and any(
                            isinstance(r.get(c), list)
                            and r.get(c)
                            and isinstance(r.get(c)[0], dict)
                            for r in rows[:15]
                        )
                    ]
                    other_cols = [
                        c
                        for c in cols
                        if c.lower() not in _geom_col_names and c not in nested_cols
                    ]
                    q_cols = (nested_cols + other_cols)[:6]
                lines.append(
                    f"[PROBE tables[{tn!r}]] rows={len(rows):,}, cols={cols[:18]}"
                )
                for c in q_cols[:6]:
                    raw_vals = [r.get(c) for r in rows]
                    n_none = sum(1 for v in raw_vals if v is None)
                    n_blank = sum(
                        1 for v in raw_vals if v is None or str(v).strip() == ""
                    )
                    # Summarize nested list-of-dict columns cleanly without dumping huge JSON blobs
                    first_nonempty = next(
                        (
                            v
                            for v in raw_vals
                            if isinstance(v, list) and v and isinstance(v[0], dict)
                        ),
                        None,
                    )
                    if first_nonempty is not None:
                        sub_k = list(first_nonempty[0].keys())[:8]
                        nonempty_n = sum(
                            1 for v in raw_vals if isinstance(v, list) and len(v) > 0
                        )
                        lines.append(
                            f"  col {c!r}: list[dict] nonempty={nonempty_n:,}/{len(rows):,}, elem0_keys={sub_k}, sample0={repr(first_nonempty[0])[:110]}"
                        )
                        continue
                    cnts = Counter(
                        str(v).strip()
                        for v in raw_vals
                        if v is not None and str(v).strip() != ""
                    )
                    top_v = [(kv[:60], kc) for kv, kc in cnts.most_common(7)]
                    lines.append(
                        f"  col {c!r}: nonblank={len(rows) - n_blank:,}, blank_or_ws={n_blank:,}, sql_none={n_none:,}, n_distinct={len(cnts):,}, top_vals={top_v}"
                    )

        # 2. LiDAR LAZ point clouds: exact classification / return_number / withheld counts (suppressed on raster-only DSM-DTM queries!)
        from .r11_final_analyzers import is_raster_dsm_dtm_only_query

        if self.laz_clouds and not is_raster_dsm_dtm_only_query(self.question):
            for ln, ldata in list(self.laz_clouds.items())[:2]:
                if not isinstance(ldata, dict):
                    continue
                pt_n = int(ldata.get("point_count") or 0)
                cls_arr = ldata.get("classification")
                ret_arr = ldata.get("return_number")
                wh_arr = ldata.get("withheld")
                cls_str = ""
                if cls_arr is not None and len(cls_arr):
                    u_c, c_c = np.unique(cls_arr, return_counts=True)
                    cls_str = str(
                        {
                            int(k): f"{int(v):,} ({100.0 * int(v) / max(pt_n, 1):.2f}%)"
                            for k, v in zip(u_c, c_c)
                        }
                    )
                ret_str = ""
                if ret_arr is not None and len(ret_arr):
                    u_r, c_r = np.unique(ret_arr, return_counts=True)
                    ret_str = str({int(k): int(v) for k, v in zip(u_r, c_r)})
                wh_n = (
                    int(np.sum(wh_arr != 0))
                    if wh_arr is not None and len(wh_arr)
                    else 0
                )
                lines.append(
                    f"[PROBE laz_clouds[{ln!r}]] point_count={pt_n:,}, withheld={wh_n:,}, "
                    f"classification={cls_str[:320]}, return_number={ret_str[:160]}"
                )

        # 3. GeoJSON layers: query-ranked complete layers first (skipping empty-prop stub files!), feature counts, property value_counts & pair cross-tab
        if self.geojsons:
            scored_gj: list[tuple[int, int, str, dict[str, Any]]] = []
            for gn, gd in self.geojsons.items():
                feats = (gd or {}).get("features") or []
                if not feats:
                    continue
                p0 = feats[0].get("properties") or {}
                if not p0:
                    continue
                stem_g = gn.rsplit(".", 1)[0].lower()
                gsc = 10 if (stem_g and stem_g in q_low) else 0
                gsc += sum(2 for k in p0.keys() if k.lower() in q_low)
                if len(feats) >= 1000:
                    gsc += 5
                elif "view" in gn.lower() or len(feats) <= 200:
                    gsc -= 3
                scored_gj.append((gsc, len(feats), gn, gd))
            scored_gj.sort(key=lambda x: (-x[0], -x[1], x[2]))
            for _, _, gn, gd in scored_gj[:3]:
                feats = (gd or {}).get("features") or []
                p0 = feats[0].get("properties") or {}
                gtypes = Counter(
                    str((f.get("geometry") or {}).get("type") or "")
                    for f in feats[:2000]
                )
                q_pkeys = [
                    k
                    for k in p0.keys()
                    if k.lower() in q_low
                    or any(t in k.lower() for t in q_toks if len(t) >= 4)
                    or k.lower()
                    in ("pflanzjahr", "baumnummer", "gisid", "kategorie", "status")
                ]
                lines.append(
                    f"[PROBE geojsons[{gn!r}]] features={len(feats):,}, geom_types={dict(gtypes)}, prop_keys={list(p0.keys())[:16]}"
                )
                for pk in q_pkeys[:3]:
                    vc = Counter(
                        str((f.get("properties") or {}).get(pk) or "").strip()
                        for f in feats
                    )
                    lines.append(
                        f"  prop {pk!r}: n_distinct={len(vc):,}, top_vals={vc.most_common(6)}"
                    )
                if len(q_pkeys) >= 2:
                    k1, k2 = q_pkeys[0], q_pkeys[1]
                    pair_vc = Counter(
                        (
                            str((f.get("properties") or {}).get(k1) or "").strip(),
                            str((f.get("properties") or {}).get(k2) or "").strip(),
                        )
                        for f in feats
                    )
                    diffs = [
                        (p, cnt) for p, cnt in pair_vc.most_common(12) if p[0] != p[1]
                    ][:6]
                    if diffs:
                        lines.append(
                            f"  cross_tab ({k1!r} != {k2!r}) top_diffs={diffs}"
                        )

        # 4. GTFS feeds (both zipped `gtfs_feeds` AND flat `gtfs_tables`!): query-matched table columns & sample row
        if self.gtfs_feeds:
            for fk, feed_obj in list(self.gtfs_feeds.items())[:2]:
                tmap = getattr(feed_obj, "tables", None)
                if not isinstance(tmap, dict):
                    continue
                for gtn in (
                    "stops.txt",
                    "routes.txt",
                    "trips.txt",
                    "stop_times.txt",
                    "transfers.txt",
                    "pathways.txt",
                    "calendar.txt",
                ):
                    grows = tmap.get(gtn)
                    if not grows:
                        continue
                    lines.append(
                        f"[PROBE gtfs_feeds[{fk!r}].tables[{gtn!r}]] rows={len(grows):,}, cols={list(grows[0].keys())[:10]}, row0={repr(dict(list(grows[0].items())[:5]))[:120]}"
                    )
        if self.gtfs_tables:
            for fk, tmap in list(self.gtfs_tables.items())[:2]:
                if not isinstance(tmap, dict):
                    continue
                for gtn, grows in list(tmap.items())[:5]:
                    if not grows:
                        continue
                    stem = gtn.replace(".txt", "").lower()
                    if stem in q_low or gtn in (
                        "stops.txt",
                        "routes.txt",
                        "transfers.txt",
                        "pathways.txt",
                        "calendar.txt",
                    ):
                        lines.append(
                            f"[PROBE gtfs_tables[{fk!r}][{gtn!r}]] rows={len(grows):,}, cols={list(grows[0].keys())[:12]}, row0={repr(dict(list(grows[0].items())[:6]))[:140]}"
                        )

        # 5. IFC models: spaces count, exact spaces[0] keys, spaces_df cols, storeys, sample psets & Pset_SpaceCommon.Category value_counts
        if self.ifc_models:
            for iname, imod in list(self.ifc_models.items())[:1]:
                sps = imod.get("spaces") or []
                sp0_keys = (
                    list(sps[0].keys())[:10] if sps and isinstance(sps[0], dict) else []
                )
                sp_df = imod.get("spaces_df")
                df_cols = (
                    list(sp_df.columns)[:12]
                    if sp_df is not None and hasattr(sp_df, "columns")
                    else []
                )
                ps_keys = sorted(
                    {
                        f"{ps}.{pr}"
                        for sp in sps[:30]
                        for ps, d in (sp.get("psets") or {}).items()
                        if isinstance(d, dict)
                        for pr in d.keys()
                    }
                )
                cat_cnts = Counter(
                    str(
                        ((sp.get("psets") or {}).get("Pset_SpaceCommon") or {}).get(
                            "Category"
                        )
                        or ""
                    )
                    for sp in sps
                )
                cat_str = (
                    f", Pset_SpaceCommon.Category={dict(cat_cnts.most_common(8))}"
                    if any(k for k in cat_cnts)
                    else ""
                )
                lines.append(
                    f"[PROBE ifc_models[{iname!r}]] spaces={len(sps):,}, storeys={len(imod.get('storeys') or [])}, "
                    f"spaces[0]_keys={sp0_keys}, spaces_df_cols={df_cols}, pset_props={ps_keys[:14]}{cat_str}"
                )

        # 6. SQLite databases: tables, labels, edge types
        if self.sqlite_paths:
            for dbn, dbp in list(self.sqlite_paths.items())[:1]:
                try:
                    con = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True)
                    tbls = [
                        r[0]
                        for r in con.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        ).fetchall()
                    ]
                    bits = []
                    for t in tbls[:6]:
                        cnt = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                        cols_t = [
                            r[1]
                            for r in con.execute(f'PRAGMA table_info("{t}")').fetchall()
                        ]
                        bits.append(f"{t}({cnt:,} rows, cols={cols_t[:8]})")
                    con.close()
                    lines.append(f"[PROBE sqlite {dbn!r}] " + " ; ".join(bits))
                except Exception:
                    pass

        out_s = "\n".join(lines)
        return out_s[:max_chars]

    def execute_python(self, code: str, timeout_s: int = 25) -> dict[str, Any]:
        """Execute LLM-generated analysis code in a controlled namespace with helper functions and a POSIX SIGALRM CPU timeout."""

        def query_sqlite(
            db_name: str, sql: str, params: tuple = ()
        ) -> list[dict[str, Any]]:
            p = self.sqlite_paths[db_name]
            con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            rows = [dict(r) for r in con.execute(sql, params).fetchall()]
            con.close()
            return rows

        def project_geom_area_m2(
            geom_obj: Any, from_epsg: int = 4326, to_epsg: int = 27700
        ) -> float:
            g = geom_obj if hasattr(geom_obj, "geom_type") else shape(geom_obj)
            if int(from_epsg) == int(to_epsg):
                return float(g.area)
            tf = Transformer.from_crs(
                f"EPSG:{from_epsg}", f"EPSG:{to_epsg}", always_xy=True
            ).transform
            return float(
                shp_transform(
                    g, lambda coords: np.column_stack(tf(coords[:, 0], coords[:, 1]))
                ).area
            )

        def geodesic_area_m2(geom_obj: Any) -> float:
            g = geom_obj if hasattr(geom_obj, "geom_type") else shape(geom_obj)
            minx, miny, maxx, maxy = g.bounds
            if (
                abs(minx) > 180.0
                or abs(maxx) > 180.0
                or abs(miny) > 90.0
                or abs(maxy) > 90.0
            ):
                return float(g.area)
            area, _ = WGS84_GEOD.geometry_area_perimeter(g)
            return float(abs(area))

        def parse_num(val: Any, decimal_comma: bool | None = None) -> float | None:
            return parse_smart_num(val, decimal_comma=decimal_comma)

        reported_facts: list[dict[str, Any]] = []

        def report_fact(
            label: str,
            value: Any,
            raw_value: Any = None,
            numerator: Any = None,
            denominator: Any = None,
            unit: str = "",
            sid: str = "",
            locator: str = "",
        ) -> dict[str, Any]:
            has_num_pair = (
                numerator is not None
                and denominator is not None
                and not isinstance(numerator, bool)
                and not isinstance(denominator, bool)
                and parse_smart_num(numerator) is not None
                and parse_smart_num(denominator) is not None
            )
            num_clean = numerator if has_num_pair else None
            den_clean = denominator if has_num_pair else None
            rec_f = {
                "label": str(label),
                "value": value,
                "raw_value": raw_value,
                "numerator": num_clean,
                "denominator": den_clean,
                "unit": str(unit or ""),
                "sid": str(sid or ""),
                "locator": str(locator or ""),
            }
            reported_facts.append(rec_f)
            parts_f = [f"FACT[{label}] = {value}{(' ' + unit) if unit else ''}"]
            if raw_value is not None:
                parts_f.append(f"raw={raw_value}")
            if has_num_pair:
                parts_f.append(f"ratio={num_clean}/{den_clean}")
            if sid or locator:
                parts_f.append(f"source={sid} | {locator}")
            print(" | ".join(parts_f))
            return rec_f

        def clip_raster_to_geom(
            raster_name: str, geom_obj: Any, geom_epsg: int | None = None, **kw: Any
        ) -> dict[str, Any]:
            rinfo = self.rasters[raster_name]
            g = geom_obj if hasattr(geom_obj, "geom_type") else shape(geom_obj)
            xs_r, ys_r = rinfo["xs"], rinfo["ys"]
            r_idx, c_idx, m2d = polygon_pixel_centre_mask(g, xs_r, ys_r)
            px_m2 = rinfo.get("pixel_area_m2")
            if len(r_idx) == 0 or len(c_idx) == 0:
                return {
                    "valid_pixels": 0,
                    "pixel_count": 0,
                    "pixel_area_m2": px_m2,
                    "values": np.array([]),
                    "area_m2": 0.0,
                    "class_counts": {},
                }
            sub_val = rinfo["valid_mask"][np.ix_(r_idx, c_idx)] & m2d
            vals = rinfo["array"][np.ix_(r_idx, c_idx)][sub_val]
            u_k, u_c = (
                np.unique(vals, return_counts=True)
                if vals.dtype.kind in ("i", "u") and len(vals)
                else ([], [])
            )
            area_m2 = (
                float(len(vals) * px_m2)
                if px_m2 is not None
                else float(geodesic_area_m2(g))
            )
            return {
                "valid_pixels": int(len(vals)),
                "pixel_count": int(len(vals)),
                "pixel_area_m2": px_m2,
                "values": vals,
                "area_m2": area_m2,
                "class_counts": {int(k): int(c) for k, c in zip(u_k, u_c)},
            }

        def select_laz_in_geom(laz_name: str, geom_obj: Any) -> dict[str, Any]:
            lz = self.laz_clouds[laz_name]
            g = geom_obj if hasattr(geom_obj, "geom_type") else shape(geom_obj)
            bx0, by0, bx1, by1 = g.bounds
            x_a, y_a, z_a = lz["x"], lz["y"], lz["z"]
            cand = np.where((x_a >= bx0) & (x_a <= bx1) & (y_a >= by0) & (y_a <= by1))[
                0
            ]
            if len(cand):
                ins = contains_xy(g, x_a[cand], y_a[cand]) | contains_xy(
                    g.boundary.buffer(1e-9), x_a[cand], y_a[cand]
                )
                sel = cand[ins]
            else:
                sel = np.array([], dtype=np.int64)
            cls_s = lz["classification"][sel]
            u_c, cnt_c = np.unique(cls_s, return_counts=True) if len(sel) else ([], [])
            return {
                "indices": sel,
                "count": int(len(sel)),
                "z": z_a[sel],
                "classification": cls_s,
                "return_number": lz["return_number"][sel],
                "withheld": lz["withheld"][sel],
                "class_counts": {int(k): int(v) for k, v in zip(u_c, cnt_c)},
            }

        def num_series(rows_or_df: Any, col: str) -> Any:
            if pd is not None and isinstance(rows_or_df, pd.DataFrame):
                return pd.Series(
                    [parse_smart_num(v) for v in rows_or_df[col].tolist()],
                    index=rows_or_df.index,
                    dtype="float64",
                )
            vals_n = [
                parse_smart_num(r.get(col) if isinstance(r, dict) else r)
                for r in (
                    rows_or_df[col]
                    if isinstance(rows_or_df, MiniTableFrame)
                    else rows_or_df
                )
            ]
            return np.asarray(
                [float("nan") if x is None else float(x) for x in vals_n],
                dtype=np.float64,
            )

        def wgs84_dist_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
            return float(WGS84_GEOD.inv(lon1, lat1, lon2, lat2)[2])

        def gtfs_time_to_civil_and_utc(
            service_yyyymmdd: str, gtfs_hms: str, tz_name: str = "UTC"
        ) -> dict[str, str]:
            from zoneinfo import ZoneInfo

            d0 = dt.datetime.strptime(service_yyyymmdd.replace("-", ""), "%Y%m%d")
            sec = parse_gtfs_hms(
                gtfs_hms if gtfs_hms.count(":") == 2 else f"{gtfs_hms}:00"
            )
            tz = ZoneInfo(tz_name)
            # GTFS service day noon minus 12h anchor per GTFS specification
            noon_local = dt.datetime(d0.year, d0.month, d0.day, 12, 0, 0, tzinfo=tz)
            anchor = noon_local - dt.timedelta(hours=12)
            loc_dt = anchor + dt.timedelta(seconds=sec)
            utc_dt = loc_dt.astimezone(dt.timezone.utc)
            return {
                "local_iso": loc_dt.strftime("%Y-%m-%d %H:%M:%S %Z (UTC%z)"),
                "local_weekday": loc_dt.strftime("%A"),
                "utc_iso": utc_dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "utc_weekday": utc_dt.strftime("%A"),
            }

        def _safe_open(
            file_ref: Any,
            mode: str = "r",
            encoding: str | None = "utf-8-sig",
            **kw: Any,
        ) -> Any:
            if any(ch in str(mode) for ch in ("w", "a", "x", "+")):
                raise PermissionError("Write mode disabled in read-only sandbox")
            key = Path(str(file_ref)).name
            sid = self.sid_by_alias.get(str(file_ref)) or self.sid_by_alias.get(key)
            if not sid or sid not in self.cache.manifest:
                raise FileNotFoundError(
                    f"{file_ref!r} not in workspace; use pre-loaded workbooks/tables/geojsons/gpkgs/pdfs/texts."
                )
            real_p = resolve_source_path(self.cache.data_dir, self.cache.manifest[sid])
            if "b" in str(mode):
                return real_p.open("rb")
            return real_p.open("r", encoding=encoding or "utf-8-sig", errors="replace")

        import builtins as _py_builtins

        _allowed_import_roots = {
            "math",
            "re",
            "json",
            "csv",
            "decimal",
            "collections",
            "datetime",
            "itertools",
            "functools",
            "statistics",
            "operator",
            "fractions",
            "string",
            "copy",
            "heapq",
            "bisect",
            "numpy",
            "pandas",
            "shapely",
            "pyproj",
            "xml",
            "bs4",
            "zoneinfo",
            "pathlib",
            "io",
            "unicodedata",
            "typing",
            "dateutil",
        }

        def _safe_import(
            name: str,
            globals: Any = None,
            locals: Any = None,
            fromlist: tuple = (),
            level: int = 0,
        ) -> Any:
            root = str(name).split(".")[0]
            if root not in _allowed_import_roots:
                raise ImportError(
                    f"Module {name!r} is disabled in read-only sandbox; use pre-loaded workspace variables."
                )
            return _py_builtins.__import__(name, globals, locals, fromlist, level)

        env: dict[str, Any] = {
            "__builtins__": {
                "__import__": _safe_import,
                "open": _safe_open,
                "abs": abs,
                "all": all,
                "any": any,
                "bool": bool,
                "callable": callable,
                "chr": chr,
                "dict": dict,
                "divmod": divmod,
                "enumerate": enumerate,
                "filter": filter,
                "float": float,
                "format": format,
                "frozenset": frozenset,
                "getattr": getattr,
                "hasattr": hasattr,
                "hex": hex,
                "int": int,
                "isinstance": isinstance,
                "issubclass": issubclass,
                "iter": iter,
                "len": len,
                "list": list,
                "map": map,
                "max": max,
                "min": min,
                "next": next,
                "ord": ord,
                "pow": pow,
                "print": print,
                "range": range,
                "repr": repr,
                "reversed": reversed,
                "round": round,
                "set": set,
                "slice": slice,
                "sorted": sorted,
                "str": str,
                "sum": sum,
                "tuple": tuple,
                "type": type,
                "zip": zip,
                "Exception": Exception,
                "ValueError": ValueError,
                "KeyError": KeyError,
                "TypeError": TypeError,
                "IndexError": IndexError,
                "ZeroDivisionError": ZeroDivisionError,
                "AttributeError": AttributeError,
                "StopIteration": StopIteration,
                "RuntimeError": RuntimeError,
                "AssertionError": AssertionError,
                "TimeoutError": TimeoutError,
            },
            "Decimal": Decimal,
            "Counter": Counter,
            "defaultdict": defaultdict,
            "dt": dt,
            "json": json,
            "math": math,
            "np": np,
            "pd": pd,
            "re": re,
            "shape": shape,
            "Point": Point,
            "Polygon": Polygon,
            "unary_union": unary_union,
            "Transformer": Transformer,
            "WGS84_GEOD": WGS84_GEOD,
            "FT_US_TO_M": FT_US_TO_M,
            "round_half_up": round_half_up,
            "round_half_even": round_half_even,
            "parse_gtfs_hms": parse_gtfs_hms,
            "format_gtfs_hms": format_gtfs_hms,
            "parse_num": parse_num,
            "num_series": num_series,
            "report_fact": report_fact,
            "clip_raster_to_geom": clip_raster_to_geom,
            "select_laz_in_geom": select_laz_in_geom,
            "project_geom_area_m2": project_geom_area_m2,
            "geodesic_area_m2": geodesic_area_m2,
            "wgs84_dist_m": wgs84_dist_m,
            "gtfs_time_to_civil_and_utc": gtfs_time_to_civil_and_utc,
            "query_sqlite": query_sqlite,
            "workbooks": self.workbooks,
            "workbook_dfs": self.workbook_dfs,
            "tables": self.tables,
            "dfs": self.dfs,
            "html_tables": self.html_tables,
            "map_ocr": self.map_ocr,
            "gtfs_feeds": self.gtfs_feeds,
            "gtfs_tables": self.gtfs_tables,
            "jsons": self.jsons,
            "geojsons": self.geojsons,
            "gpkgs": self.gpkgs,
            "pdfs": self.pdfs,
            "rasters": self.rasters,
            "laz_clouds": self.laz_clouds,
            "ifc_models": self.ifc_models,
            "netex_models": self.netex_models,
            "texts": self.texts,
            "special": self.relevant_special_summaries(),
            "manifest": {
                s: self.cache.manifest[s]
                for s in self.source_ids
                if s in self.cache.manifest
            },
        }

        import ast as _py_ast

        cand_code = code.strip()
        if cand_code:
            cand_lines = cand_code.splitlines()
            for _ in range(min(12, len(cand_lines))):
                try:
                    _py_ast.parse("\n".join(cand_lines))
                    cand_code = "\n".join(cand_lines)
                    break
                except SyntaxError:
                    cand_lines.pop()

        initial_env_keys = set(env.keys())
        buf = io.StringIO()
        use_alarm = bool(
            timeout_s
            and timeout_s > 0
            and hasattr(signal, "SIGALRM")
            and threading.current_thread() is threading.main_thread()
        )
        old_handler = None
        if use_alarm:

            def _alarm_handler(_signum: int, _frame: Any) -> None:
                raise TimeoutError(
                    f"Sandbox Python execution exceeded {int(timeout_s)}s CPU timeout; vectorize with pandas/numpy instead of nested loops!"
                )

            old_handler = signal.signal(signal.SIGALRM, _alarm_handler)
            signal.alarm(int(timeout_s))
        try:
            with contextlib.redirect_stdout(buf):
                if cand_code:
                    exec(cand_code, env, env)
            out_txt = buf.getvalue().strip()
            if not out_txt and cand_code:
                extra_vals = []
                for k_v, v_v in env.items():
                    if k_v in initial_env_keys or str(k_v).startswith("_"):
                        continue
                    if isinstance(v_v, (int, float, str, bool, Decimal)):
                        extra_vals.append(f"{k_v}={v_v!r}")
                    elif isinstance(v_v, (list, tuple, set, dict)) and len(v_v) <= 12:
                        extra_vals.append(f"{k_v}={repr(v_v)[:240]}")
                if extra_vals:
                    out_txt = " ; ".join(extra_vals[:10])
            # Auto-label valid bare numeric stdout (e.g. `print(155)`) so valid `/no_think` scripts aren't discarded!
            if out_txt and re.fullmatch(
                r"-?\d[\d,]*(?:\.\d+)?(?:\s+-?\d[\d,]*(?:\.\d+)?)*", out_txt
            ):
                last_var = next(
                    (
                        k_v
                        for k_v in reversed(list(env.keys()))
                        if k_v not in initial_env_keys
                        and not str(k_v).startswith("_")
                        and isinstance(env[k_v], (int, float, Decimal, np.number))
                    ),
                    "computed_result",
                )
                out_txt = f"{last_var}: {out_txt}"
            # Guard against raw WGS84 lon/lat degree .area or centroid Point('wkt_geom').area == 0.00 ha
            if out_txt and re.search(
                r"\b0\.0+\s*(?:ha|hectares?|m2|sq\s*m|km2)\b", out_txt, flags=re.I
            ):
                if "wkt_geom" in cand_code or (
                    ".area" in cand_code
                    and "project_geom_area_m2" not in cand_code
                    and "geodesic_area_m2" not in cand_code
                    and "Transformer" not in cand_code
                ):
                    out_txt = f"[SANDBOX_WARNING: Unprojected WGS84 degree or centroid Point .area produced 0.00] {out_txt}"
            return {
                "ok": True,
                "stdout": out_txt[:6000],
                "error": None,
                "reported_facts": reported_facts,
            }
        except Exception:
            return {
                "ok": False,
                "stdout": buf.getvalue().strip()[:3000],
                "error": traceback.format_exc()[-1800:],
                "reported_facts": reported_facts,
            }
        finally:
            if use_alarm:
                signal.alarm(0)
                if old_handler is not None:
                    signal.signal(signal.SIGALRM, old_handler)


def validate_analyst_code_and_stdout(
    code: str, exec_res: dict[str, Any] | str, ws: QuestionWorkspace | None = None
) -> str | None:
    """AST & semantic stdout validator for Call 1 scripts; returns error hint string for Call 1b repair or None if valid."""
    import ast as _ast

    if isinstance(exec_res, str):
        exec_res = {"ok": True, "stdout": exec_res, "error": None}

    if not code.strip():
        return "Empty Python code block; write 8-20 lines using pre-loaded workspace globals and call report_fact(...) or print(...)."

    # 1. AST checks for prohibited file reads and lexicographic string sorting/min/max on numeric CSV columns
    numeric_str_cols: set[str] = {
        "hr",
        "hour",
        "yr",
        "mnth",
        "cnt",
        "casual",
        "registered",
    }
    if ws is not None:
        for tname, prof in ws.table_profiles.items():
            for col_k, st in (prof.get("col_stats") or {}).items():
                if st.get("numeric_n", 0) >= 5:
                    numeric_str_cols.add(col_k)
    try:
        tree = _ast.parse(code)
        for node in _ast.walk(tree):
            if isinstance(node, _ast.Call):
                fn_s = _ast.unparse(node.func) if hasattr(_ast, "unparse") else ""
                if fn_s in (
                    "pd.read_csv",
                    "pd.read_excel",
                    "pd.read_json",
                    "pandas.read_csv",
                    "pandas.read_excel",
                    "pandas.read_json",
                ):
                    return f"Prohibited call `{fn_s}`: files are ALREADY pre-loaded in `dfs`, `tables`, `workbooks`, `workbook_dfs`, `jsons`, `geojsons`!"
                if fn_s in ("min", "max", "sorted") and node.args:
                    arg_s = (
                        _ast.unparse(node.args[0]) if hasattr(_ast, "unparse") else ""
                    )
                    has_key_or_cast = any(
                        kw.arg == "key" for kw in node.keywords
                    ) or any(
                        cast_fn in arg_s
                        for cast_fn in (
                            "int(",
                            "float(",
                            "parse_num(",
                            "Decimal(",
                            "num_series(",
                            "pd.to_numeric(",
                            "to_numeric(",
                        )
                    )
                    if not has_key_or_cast:
                        for ncol in numeric_str_cols:
                            if (
                                f"['{ncol}']" in arg_s
                                or f'["{ncol}"]' in arg_s
                                or f".get('{ncol}'" in arg_s
                                or f'.get("{ncol}"' in arg_s
                            ):
                                return (
                                    f"[SANDBOX_SEMANTIC_ERROR] Lexicographic `{fn_s}(...)` on string-stored numeric column `{ncol}` "
                                    f"(sorts '10' before '2'!). Convert values with `int(...)` or `parse_num(...)` first!"
                                )
    except SyntaxError as exc:
        if not exec_res.get("ok"):
            return f"SyntaxError: {exc}"

    if not exec_res.get("ok"):
        return str(exec_res.get("error") or "Execution failed.")

    stdout = str(exec_res.get("stdout") or "").strip()
    if not stdout:
        return "Script produced empty stdout—call `report_fact(label, value, ...)` or `print('label:', value)`!"
    if "[SANDBOX_WARNING:" in stdout:
        return stdout
    # Bare unlabeled number check
    if re.fullmatch(r"-?\d[\d,]*(?:\.\d+)?(?:\s+-?\d[\d,]*(?:\.\d+)?)*", stdout):
        return f"Stdout `{stdout[:80]}` contains bare unlabeled number(s) without metric names; call `report_fact(label, value, sid=..., locator=...)`!"
    # Reject garbage NaN/None or raw markdown-header dumps printed as computed output!
    if re.fullmatch(r"(?:[A-Za-z0-9_\- ]+:\s*)?(?:nan|NaN|None|inf|-inf)", stdout):
        return f"Script printed invalid `{stdout[:80]}` (NaN/None); fix filter/column logic before printing!"
    if re.search(
        r"['\"]#\s*(?:Provenance|Source|Notes|Analysis)\b", stdout, flags=re.I
    ):
        return "Script printed raw markdown documentation lines instead of computing the requested metric!"
    # Empty slice / empty DataFrame check -> provide distinct column sample hint! (Allow legitimate numeric `0` counts!)
    if re.fullmatch(r"(?:\[\]|\{\}|Empty DataFrame.*)", stdout, flags=re.S):
        sample_hints = []
        if ws is not None:
            for tname, prof in list(ws.table_profiles.items())[:2]:
                top_cols = {
                    ck: [x[0] for x in (st.get("top_exact") or [])[:4]]
                    for ck, st in list((prof.get("col_stats") or {}).items())[:6]
                    if st.get("top_exact")
                }
                if top_cols:
                    sample_hints.append(f"{tname} sample values={top_cols}")
        hint_s = (" | Hint: " + " ; ".join(sample_hints)) if sample_hints else ""
        return f"Filter returned empty output `{stdout[:120]}`—check exact column names/case/types!{hint_s}"
    return None

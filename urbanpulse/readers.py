# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""General-purpose native readers for spreadsheets, CSVs, GTFS feeds, PDFs, HTML, DOCX, and text/JSON."""

from __future__ import annotations

import csv
import datetime as dt
import heapq
import io
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    localcontext,
)
from pathlib import Path
from typing import Any

import openpyxl
import pypdf
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from pyproj import Geod

NS_OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
NS_TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
NS_TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
WGS84_GEOD = Geod(ellps="WGS84")


def col_idx_to_letter(idx0: int) -> str:
    """Convert 0-based column index to Excel column letters (0 -> A, 26 -> AA)."""
    out = ""
    n = idx0 + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def letter_to_col_idx(col_str: str) -> int:
    """Convert Excel column letters to 0-based index (A -> 0, AA -> 26)."""
    acc = 0
    for ch in col_str.strip().upper():
        acc = acc * 26 + (ord(ch) - 64)
    return acc - 1


def round_half_up(val: float | Decimal | str, decimals: int = 2) -> str:
    q = Decimal("1") if decimals == 0 else Decimal("1." + "0" * decimals)
    with localcontext() as ctx:
        ctx.prec = max(80, decimals + 50)
        try:
            d = val if isinstance(val, Decimal) else Decimal(str(val))
            if not d.is_finite():
                return str(val)
            return str(d.quantize(q, rounding=ROUND_HALF_UP))
        except (InvalidOperation, ValueError, ArithmeticError):
            try:
                return f"{float(val):.{decimals}f}"
            except Exception:
                return str(val)


def round_half_even(val: float | Decimal | str, decimals: int = 2) -> str:
    q = Decimal("1") if decimals == 0 else Decimal("1." + "0" * decimals)
    with localcontext() as ctx:
        ctx.prec = max(80, decimals + 50)
        try:
            d = val if isinstance(val, Decimal) else Decimal(str(val))
            if not d.is_finite():
                return str(val)
            return str(d.quantize(q, rounding=ROUND_HALF_EVEN))
        except (InvalidOperation, ValueError, ArithmeticError):
            try:
                return f"{float(val):.{decimals}f}"
            except Exception:
                return str(val)


def format_excel_display(val: Any, number_format: str | None) -> str:
    """Render an openpyxl cell value according to common Excel number_format patterns."""
    if val is None:
        return ""
    if isinstance(val, bool):
        return str(val)
    if not isinstance(val, (int, float, Decimal)):
        return str(val).strip()
    fmt = (number_format or "General").strip()
    if fmt in ("General", "@") or not fmt:
        if isinstance(val, float) and val.is_integer():
            return str(int(val))
        return str(val)
    # Strip colour/condition sections; use first positive format section
    sec = fmt.split(";")[0]
    sec_clean = re.sub(r"\[[^\]]*\]", "", sec)
    is_pct = "%" in sec_clean
    num = Decimal(str(val)) * (Decimal(100) if is_pct else Decimal(1))
    use_comma = "," in sec_clean
    m_dec = re.search(r"\.([0#]+)", sec_clean)
    decimals = (
        len(m_dec.group(1)) if m_dec else (0 if re.search(r"[0#]", sec_clean) else None)
    )
    if decimals is None:
        return str(val)
    s = round_half_up(num, decimals)
    if use_comma:
        neg = s.startswith("-")
        if neg:
            s = s[1:]
        if "." in s:
            w, f = s.split(".")
            s = f"{int(w):,}.{f}"
        else:
            s = f"{int(s):,}"
        if neg:
            s = "-" + s
    return s + ("%" if is_pct else "")


def read_ods_workbook(path: Path) -> dict[str, list[list[dict[str, Any]]]]:
    """Read every sheet in an .ods workbook preserving exact 1-based Excel coordinates, visible text, and raw float."""
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("content.xml"))
    sheets: dict[str, list[list[dict[str, Any]]]] = {}
    for tbl in root.iter(f"{NS_TABLE}table"):
        name = tbl.attrib.get(f"{NS_TABLE}name", "Sheet")
        rows_out: list[list[dict[str, Any]]] = []
        for tr in tbl.iter(f"{NS_TABLE}table-row"):
            row_repeat = int(tr.attrib.get(f"{NS_TABLE}number-rows-repeated", "1"))
            row_cells: list[dict[str, Any]] = []
            for child in tr:
                if child.tag not in (
                    f"{NS_TABLE}table-cell",
                    f"{NS_TABLE}covered-table-cell",
                ):
                    continue
                col_repeat = int(
                    child.attrib.get(f"{NS_TABLE}number-columns-repeated", "1")
                )
                vtype = child.attrib.get(f"{NS_OFFICE}value-type")
                raw_val: Any = None
                if vtype in ("float", "percentage", "currency"):
                    rv = child.attrib.get(f"{NS_OFFICE}value")
                    if rv is not None:
                        raw_val = float(rv)
                elif vtype == "date":
                    raw_val = child.attrib.get(f"{NS_OFFICE}date-value")
                elif vtype == "boolean":
                    raw_val = child.attrib.get(f"{NS_OFFICE}boolean-value")
                text_parts = ["".join(p.itertext()) for p in child.iter(f"{NS_TEXT}p")]
                text = "\n".join(text_parts).strip()
                cobj = {"raw": raw_val, "text": text}
                rep = (
                    min(col_repeat, 64)
                    if (raw_val is None and not text)
                    else min(col_repeat, 512)
                )
                row_cells.extend([cobj] * rep)
            while (
                row_cells and row_cells[-1]["raw"] is None and not row_cells[-1]["text"]
            ):
                row_cells.pop()
            # Preserve exact internal spacer rows; only skip trailing multi-thousand empty row padding
            if not row_cells and row_repeat > 5000:
                continue
            for _ in range(min(row_repeat, 5000)):
                rows_out.append([dict(c) for c in row_cells])
        while rows_out and not rows_out[-1]:
            rows_out.pop()
        sheets[name] = rows_out
    return sheets


def read_xlsx_workbook(path: Path) -> dict[str, list[list[dict[str, Any]]]]:
    """Read every sheet in an .xlsx workbook preserving exact 1-based Excel coordinates, formatted display text, and raw values."""
    wb = openpyxl.load_workbook(path, data_only=True, read_only=False)
    sheets: dict[str, list[list[dict[str, Any]]]] = {}
    for name in wb.sheetnames:
        ws = wb[name]
        cell_map = getattr(ws, "_cells", None)
        if isinstance(cell_map, dict):
            nz_coords = [
                (r_c, c_c)
                for (r_c, c_c), cell_obj in cell_map.items()
                if cell_obj.value is not None
            ]
            max_r = max((r_c for r_c, _ in nz_coords), default=0)
            max_c = min(256, max((c_c for _, c_c in nz_coords), default=0))
        else:
            max_r = min(ws.max_row or 0, 50000)
            max_c = min(ws.max_column or 0, 256)
        rows_out: list[list[dict[str, Any]]] = []
        for r_idx in range(1, max_r + 1):
            row_cells: list[dict[str, Any]] = []
            for c_idx in range(1, max_c + 1):
                cell = (
                    cell_map.get((r_idx, c_idx))
                    if isinstance(cell_map, dict)
                    else ws.cell(r_idx, c_idx)
                )
                if cell is None or cell.value is None:
                    row_cells.append({"raw": None, "text": "", "fmt": "General"})
                    continue
                v = cell.value
                disp = format_excel_display(v, cell.number_format)
                raw = (
                    float(v)
                    if isinstance(v, (int, float)) and not isinstance(v, bool)
                    else v
                )
                row_cells.append({"raw": raw, "text": disp, "fmt": cell.number_format})
            while (
                row_cells and row_cells[-1]["raw"] is None and not row_cells[-1]["text"]
            ):
                row_cells.pop()
            rows_out.append(row_cells)
        while rows_out and not rows_out[-1]:
            rows_out.pop()
        sheets[name] = rows_out
    wb.close()
    return sheets


def decode_bytes_clean(raw_bytes: bytes) -> str:
    """Decode UTF-8 (with BOM) cleanly, falling back to CP1252 for Western European publisher files."""
    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw_bytes.decode("cp1252", errors="replace")


def parse_smart_num(val: Any, decimal_comma: bool | None = None) -> float | None:
    """Locale-aware numeric parser distinguishing English thousand commas ('3,672') from European decimal commas ('295649,90')."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float, Decimal)):
        return float(val)
    s = str(val).strip().replace("\u00a0", "").replace("\u202f", "").replace(" ", "")
    if (
        not s
        or s.startswith("[")
        or s in {"-", "--", ":", "..", "N/A", "n/a", "NA", "null", "None"}
    ):
        return None
    s = s.rstrip("%")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        if decimal_comma is True:
            s = s.replace(",", ".")
        elif decimal_comma is False:
            s = s.replace(",", "")
        elif s.count(",") > 1:
            s = s.replace(",", "")
        elif re.match(r"^-?\d{1,3},\d{3}$", s):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    try:
        return float(s)
    except Exception:
        return None


def read_csv_auto(path: Path) -> tuple[list[str], list[dict[str, str]], str]:
    """Read a CSV/TSV/semicolon-delimited file preserving exact string values and column order."""
    text = decode_bytes_clean(path.read_bytes())
    sample_lines = "\n".join(text.splitlines()[:10])
    delim = ","
    if sample_lines:
        semi = sample_lines.splitlines()[0].count(";")
        comma = sample_lines.splitlines()[0].count(",")
        tab = sample_lines.splitlines()[0].count("\t")
        if tab > comma and tab > semi:
            delim = "\t"
        elif semi > comma:
            delim = ";"
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    fieldnames = list(reader.fieldnames or [])
    rows = list(reader)
    return fieldnames, rows, delim


def read_pdf_pages(
    path: Path, pagemap_data: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Extract per-page text from PDF with layout-aware tabular spacing, 1-based physical pages, and PageMap linkage."""
    pm_by_excerpt: dict[int, dict[str, Any]] = {}
    if pagemap_data and isinstance(pagemap_data.get("pages"), list):
        for idx, rec in enumerate(pagemap_data["pages"]):
            ex_p = rec.get("excerpt_physical_page")
            if isinstance(ex_p, int):
                pm_by_excerpt[ex_p] = {**rec, "pagemap_index": idx}
    reader = pypdf.PdfReader(str(path))
    pages: list[dict[str, Any]] = []
    for i, page in enumerate(reader.pages, 1):
        plain_txt = (page.extract_text() or "").strip()
        layout_txt = ""
        try:
            layout_txt = (page.extract_text(extraction_mode="layout") or "").strip()
        except Exception:
            layout_txt = ""
        if (
            layout_txt
            and len(layout_txt) >= int(0.85 * len(plain_txt))
            and "   " in layout_txt
        ):
            txt = layout_txt
        else:
            txt = plain_txt
        info: dict[str, Any] = {"physical_page": i, "text": txt}
        if i in pm_by_excerpt:
            pm = pm_by_excerpt[i]
            info["printed_page_label"] = pm.get("printed_page_label")
            info["original_physical_page"] = pm.get("original_physical_page")
            info["pagemap_index"] = pm.get("pagemap_index")
        pages.append(info)
    return pages


def read_gml_features(path: Path) -> dict[str, Any]:
    """Parse WFS 2.0 / OGC GML 3.x FeatureCollection XML into structured feature records & collection metadata."""
    root = ET.fromstring(decode_bytes_clean(path.read_bytes()))

    def local_tag(t: str) -> str:
        return t.split("}", 1)[-1] if "}" in t else t

    meta: dict[str, Any] = {
        local_tag(k): v
        for k, v in root.attrib.items()
        if local_tag(k) != "schemaLocation"
    }
    srs_seen: set[str] = set()
    records: list[dict[str, Any]] = []

    for child in root:
        ct = local_tag(child.tag)
        if ct not in ("member", "featureMember", "featureMembers"):
            continue
        for feat in list(child):
            ftype = local_tag(feat.tag)
            gml_id = ""
            for ak, av in feat.attrib.items():
                if local_tag(ak) in ("id", "fid"):
                    gml_id = av
                    break
            rec: dict[str, Any] = {"gml_id": gml_id, "feature_type": ftype}
            for prop in feat:
                pname = local_tag(prop.tag)
                if pname == "boundedBy":
                    continue
                pos_el = None
                srs_name = ""
                for sub in prop.iter():
                    st = local_tag(sub.tag)
                    if "srsName" in sub.attrib and not srs_name:
                        srs_name = sub.attrib["srsName"]
                        srs_seen.add(srs_name)
                    if st in ("pos", "coordinates") and (sub.text or "").strip():
                        pos_el = (sub.text or "").strip()
                if pos_el is not None:
                    parts = pos_el.replace(",", " ").split()
                    if len(parts) >= 2:
                        try:
                            rec["geom_x"] = float(parts[0])
                            rec["geom_y"] = float(parts[1])
                        except ValueError:
                            rec[pname] = pos_el
                    if srs_name:
                        rec["srsName"] = srs_name
                else:
                    rec[pname] = (prop.text or "").strip()
            records.append(rec)

    meta["srs_names"] = sorted(srs_seen)
    meta["parsed_feature_count"] = len(records)
    return {"metadata": meta, "features": records}


def read_html_structured(path: Path) -> dict[str, Any]:
    """Extract headings, clean paragraphs, and Markdown-formatted tables from an HTML document."""
    soup = BeautifulSoup(decode_bytes_clean(path.read_bytes()), "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    tables_out: list[dict[str, Any]] = []
    for idx, tbl in enumerate(soup.find_all("table"), 1):
        cap_el = tbl.find("caption") or tbl.find_previous(["h1", "h2", "h3", "h4", "p"])
        cap = (
            re.sub(r"\s+", " ", cap_el.get_text(" ", strip=True))[:200]
            if cap_el
            else f"Table {idx}"
        )
        rows_txt = []
        for tr in tbl.find_all("tr"):
            cells = [
                re.sub(r"\s+", " ", td.get_text(" ", strip=True))
                for td in tr.find_all(["th", "td"])
            ]
            if any(cells):
                rows_txt.append(" | ".join(cells))
        if rows_txt:
            tables_out.append({"table_index": idx, "caption": cap, "rows": rows_txt})
    sections: list[dict[str, str]] = []
    cur_h = "Document Start"
    cur_buf: list[str] = []
    for el in soup.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
        if el.find_parent("table") is not None:
            continue
        t = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if not t:
            continue
        if el.name in ("h1", "h2", "h3", "h4"):
            if cur_buf:
                sections.append({"heading": cur_h, "text": "\n".join(cur_buf)})
                cur_buf = []
            cur_h = t
        else:
            cur_buf.append(t)
    if cur_buf:
        sections.append({"heading": cur_h, "text": "\n".join(cur_buf)})
    return {"sections": sections, "tables": tables_out}


def read_docx_structured(path: Path) -> dict[str, Any]:
    """Extract numbered paragraphs and tables from a .docx document."""
    doc = DocxDocument(str(path))
    paras = []
    for i, p in enumerate(doc.paragraphs, 1):
        t = p.text.strip()
        if t:
            paras.append({"para_num": i, "text": t})
    tables = []
    for idx, tbl in enumerate(doc.tables, 1):
        rows = []
        for row in tbl.rows:
            cells = [re.sub(r"\s+", " ", c.text.strip()) for c in row.cells]
            if any(cells):
                rows.append(" | ".join(cells))
        if rows:
            tables.append({"table_index": idx, "rows": rows})
    return {"paragraphs": paras, "tables": tables}


def parse_gtfs_hms(hms: str) -> int:
    parts = [int(x) for x in hms.strip().split(":")]
    return parts[0] * 3600 + parts[1] * 60 + (parts[2] if len(parts) > 2 else 0)


def format_gtfs_hms(sec: int) -> str:
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


class GTFSFeed:
    """Reusable GTFS schedule, calendar, pathway, proximity, and transfer analyzer."""

    def __init__(
        self,
        feed_id: str,
        tables: dict[str, list[dict[str, str]]],
        sid_map: dict[str, str],
    ):
        self.feed_id = feed_id
        self.tables = tables
        self.sid_map = sid_map
        self.stops = {
            r["stop_id"]: r for r in tables.get("stops.txt", []) if "stop_id" in r
        }
        self.routes = {
            r["route_id"]: r for r in tables.get("routes.txt", []) if "route_id" in r
        }
        self.trips = {
            r["trip_id"]: r for r in tables.get("trips.txt", []) if "trip_id" in r
        }
        by_trip: dict[str, list[dict[str, str]]] = defaultdict(list)
        for st in tables.get("stop_times.txt", []):
            tid = st.get("trip_id", "")
            if tid:
                by_trip[tid].append(st)
        for tid, slist in by_trip.items():
            slist.sort(key=lambda x: int(x.get("stop_sequence") or 0))
        self.stop_times_by_trip: dict[str, list[dict[str, str]]] = dict(by_trip)

    @classmethod
    def from_zip(cls, sid: str, zip_path: Path) -> "GTFSFeed":
        tables: dict[str, list[dict[str, str]]] = {}
        sid_map: dict[str, str] = {}
        if zip_path.is_dir():
            for p in sorted(zip_path.rglob("*.txt")):
                bn = p.name
                raw = p.read_bytes().decode("utf-8-sig", errors="replace")
                tables[bn] = list(csv.DictReader(io.StringIO(raw)))
                sid_map[bn] = sid
            feed_name = (
                zip_path.name
                if zip_path.name.endswith(".zip")
                else f"{zip_path.name}.zip"
            )
            return cls(feed_name, tables, sid_map)
        with zipfile.ZipFile(zip_path) as zf:
            for fn in zf.namelist():
                bn = Path(fn).name
                if bn.endswith(".txt"):
                    raw = zf.read(fn).decode("utf-8-sig", errors="replace")
                    tables[bn] = list(csv.DictReader(io.StringIO(raw)))
                    sid_map[bn] = sid
        return cls(zip_path.name, tables, sid_map)

    def active_services(self, yyyymmdd: str, apply_exceptions: bool = True) -> set[str]:
        d = dt.datetime.strptime(yyyymmdd, "%Y%m%d")
        wd = [
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        ][d.weekday()]
        active = {
            c["service_id"]
            for c in self.tables.get("calendar.txt", [])
            if c.get("start_date", "") <= yyyymmdd <= c.get("end_date", "")
            and c.get(wd) == "1"
        }
        if apply_exceptions:
            for cd in self.tables.get("calendar_dates.txt", []):
                if cd.get("date") == yyyymmdd:
                    if cd.get("exception_type") == "1":
                        active.add(cd["service_id"])
                    elif cd.get("exception_type") == "2":
                        active.discard(cd["service_id"])
        return active

    def active_trips(
        self, yyyymmdd: str, apply_exceptions: bool = True
    ) -> list[dict[str, str]]:
        svcs = self.active_services(yyyymmdd, apply_exceptions=apply_exceptions)
        return [
            t for t in self.tables.get("trips.txt", []) if t.get("service_id") in svcs
        ]

    def pathway_shortest_path(
        self,
        origin_id: str,
        dest_id: str,
        allowed_modes: set[str] | None = None,
        ignore_direction: bool = False,
    ) -> dict[str, Any] | None:
        adj: dict[str, list[tuple[int, str, str, str]]] = defaultdict(list)
        for p in self.tables.get("pathways.txt", []):
            mode = p.get("pathway_mode", "")
            if allowed_modes is not None and mode not in allowed_modes:
                continue
            tt = p.get("traversal_time", "").strip()
            if tt == "":
                continue
            cost = int(float(tt))
            u, v = p["from_stop_id"], p["to_stop_id"]
            pid = p.get("pathway_id", f"{u}->{v}")
            adj[u].append((cost, v, pid, mode))
            if ignore_direction or p.get("is_bidirectional") == "1":
                adj[v].append((cost, u, pid + "(rev)", mode))
        pq: list[tuple[int, str, list[tuple[str, str, int, str]]]] = [
            (0, origin_id, [])
        ]
        best: dict[str, int] = {}
        while pq:
            cost, node, path = heapq.heappop(pq)
            if node == dest_id:
                return {"total_seconds": cost, "steps": path}
            if node in best and best[node] <= cost:
                continue
            best[node] = cost
            for w, nxt, pid, mode in adj.get(node, []):
                nc = cost + w
                if nxt not in best or nc < best[nxt]:
                    heapq.heappush(pq, (nc, nxt, path + [(nxt, pid, w, mode)]))
        return None

    def stops_within_radius_m(
        self, center_stop_id: str, radius_m: float, include_boundary: bool = True
    ) -> dict[str, Any]:
        c = self.stops[center_stop_id]
        clon, clat = float(c["stop_lon"]), float(c["stop_lat"])
        all_hits = []
        sp_hits = []
        station_keys = set()
        for s in self.tables.get("stops.txt", []):
            if not s.get("stop_lon") or not s.get("stop_lat"):
                continue
            _, _, dist = WGS84_GEOD.inv(
                clon, clat, float(s["stop_lon"]), float(s["stop_lat"])
            )
            ok = (dist <= radius_m) if include_boundary else (dist < radius_m)
            if ok:
                lt = s.get("location_type", "").strip() or "0"
                rec = {
                    "stop_id": s["stop_id"],
                    "stop_name": s.get("stop_name", ""),
                    "location_type": lt,
                    "parent_station": s.get("parent_station", ""),
                    "dist_m": round(dist, 4),
                }
                all_hits.append(rec)
                if lt == "0":
                    sp_hits.append(rec)
                    station_keys.add(
                        s.get("parent_station", "").strip() or s["stop_id"]
                    )
        all_hits.sort(key=lambda x: (x["dist_m"], x["stop_id"]))
        return {
            "total_records": len(all_hits),
            "stop_platform_records": len(sp_hits),
            "unique_station_keys": sorted(station_keys),
            "records": all_hits,
        }

    def trip_endpoints(self, trip_id: str) -> dict[str, Any] | None:
        st = self.stop_times_by_trip.get(trip_id)
        if not st:
            return None
        s0, s1 = st[0], st[-1]
        dep_s = parse_gtfs_hms(s0["departure_time"])
        arr_s = parse_gtfs_hms(s1["arrival_time"])
        return {
            "trip_id": trip_id,
            "service_id": self.trips.get(trip_id, {}).get("service_id"),
            "route_id": self.trips.get(trip_id, {}).get("route_id"),
            "n_stops": len(st),
            "first_seq": int(s0["stop_sequence"]),
            "first_stop_id": s0["stop_id"],
            "departure_time": s0["departure_time"],
            "last_seq": int(s1["stop_sequence"]),
            "last_stop_id": s1["stop_id"],
            "arrival_time": s1["arrival_time"],
            "duration_seconds": arr_s - dep_s,
            "extends_past_midnight": arr_s >= 86400,
        }

    def transfer_dwell(
        self, from_trip_id: str, to_trip_id: str
    ) -> dict[str, Any] | None:
        st_in = self.stop_times_by_trip.get(from_trip_id)
        st_out = self.stop_times_by_trip.get(to_trip_id)
        if not st_in or not st_out:
            return None
        tr_match = [
            r
            for r in self.tables.get("transfers.txt", [])
            if r.get("from_trip_id") == from_trip_id
            and r.get("to_trip_id") == to_trip_id
        ]
        stop_in = st_in[-1]
        stop_out = st_out[0]
        if tr_match and tr_match[0].get("from_stop_id"):
            fsid = tr_match[0]["from_stop_id"]
            tsid = tr_match[0].get("to_stop_id") or fsid
            cand_in = [x for x in st_in if x.get("stop_id") == fsid]
            cand_out = [x for x in st_out if x.get("stop_id") == tsid]
            if cand_in:
                stop_in = cand_in[-1]
            if cand_out:
                stop_out = cand_out[0]
        arr_s = parse_gtfs_hms(stop_in["arrival_time"])
        dep_s = parse_gtfs_hms(stop_out["departure_time"])
        return {
            "from_trip_id": from_trip_id,
            "to_trip_id": to_trip_id,
            "transfer_records": tr_match,
            "from_stop_id": stop_in.get("stop_id"),
            "to_stop_id": stop_out.get("stop_id"),
            "incoming_seq": int(stop_in.get("stop_sequence") or 0),
            "outgoing_seq": int(stop_out.get("stop_sequence") or 0),
            "incoming_arrival": stop_in["arrival_time"],
            "outgoing_departure": stop_out["departure_time"],
            "separation_seconds": dep_s - arr_s,
            "separation_minutes": (dep_s - arr_s) / 60.0,
        }

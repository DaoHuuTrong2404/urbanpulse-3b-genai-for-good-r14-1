# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Offline non-generative multi-format source indexer (outside generative model budget per Rule #35998)."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .readers import (
    GTFSFeed,
    col_idx_to_letter,
    decode_bytes_clean,
    read_csv_auto,
    read_docx_structured,
    read_gml_features,
    read_html_structured,
    read_ods_workbook,
    read_pdf_pages,
    read_xlsx_workbook,
)
from .spatial_3d import (
    analyze_aligned_raster_pair,
    analyze_cityjson_files,
    analyze_geodesic_landcover,
    analyze_ifc_step,
    analyze_laz_pointcloud,
    analyze_netex_xml,
    analyze_planar_dsm_dtm_zones,
    generate_map_crops,
    parse_gpkg_geom,
    read_geotiff_raw,
    render_visual_pdf_pages,
)


def load_manifest(data_dir: Path) -> dict[str, dict[str, str]]:
    with (data_dir / "SourceManifest.csv").open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return {row["Source_ID"]: row for row in csv.DictReader(f)}


def resolve_source_path(data_dir: Path, row: dict[str, str]) -> Path:
    p = data_dir / row["File"]
    if p.exists():
        return p
    p2 = data_dir / "sources" / Path(row["File"]).name
    if p2.exists():
        return p2
    if p.suffix.lower() == ".zip":
        for cand_dir in (p.with_suffix(""), p2.with_suffix("")):
            if cand_dir.is_dir():
                return cand_dir
    raise FileNotFoundError(
        f"Missing source file for {row['Source_ID']}: {row['File']}"
    )


def build_companion_map(
    data_dir: Path, manifest: dict[str, dict[str, str]]
) -> dict[str, list[str]]:
    """Link each Source_ID to companion guide/doc files in the same dataset family (#36088)."""
    family_sids: list[set[str]] = []
    allowed_p = data_dir / "AllowedDatasets.csv"
    if allowed_p.exists():
        with allowed_p.open("r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    sids = set(json.loads(r["Source_IDs"]))
                    if sids:
                        family_sids.append(sids)
                except Exception:
                    pass
    # Also group by (Source_Set, Publisher) fallback for fresh unseen datasets without AllowedDatasets rows
    by_pub: dict[tuple[str, str], set[str]] = defaultdict(set)
    for sid, r in manifest.items():
        pub = (r.get("Publisher") or "").strip()
        if pub:
            by_pub[(r.get("Source_Set", ""), pub)].add(sid)
    for grp in by_pub.values():
        if len(grp) <= 20:
            family_sids.append(grp)

    guide_re = re.compile(
        r"(guide|analysis|note|readme|attribution|pagemap|metadata|dictionary|understanding|guidance)",
        re.I,
    )
    companions: dict[str, set[str]] = defaultdict(set)
    for grp in family_sids:
        guides = {
            s
            for s in grp
            if s in manifest and guide_re.search(manifest[s]["Original_File"])
        }
        for s in grp:
            companions[s].update(guides - {s})
    return {k: sorted(v) for k, v in companions.items()}


def chunk_source_file(
    sid: str,
    mrow: dict[str, str],
    path: Path,
    pagemap_data: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Create verifiable retrieval chunks `{sid, orig_file, locator, text}` for a single source file."""
    orig = mrow["Original_File"]
    ext = path.suffix.lower()
    chunks: list[dict[str, str]] = []

    def add(loc: str, txt: str) -> None:
        txt_c = txt.strip()
        if txt_c:
            chunks.append(
                {
                    "sid": sid,
                    "orig": orig,
                    "locator": f"{orig}, {loc}"
                    if orig.lower() not in loc.lower()
                    else loc,
                    "text": txt_c[:3200],
                }
            )

    # Always add manifest provenance header chunk
    add(
        "SourceManifest record",
        f"Source_ID={sid} | Original_File={orig} | Publisher={mrow.get('Publisher', '')} | "
        f"Licence={mrow.get('Licence', '')} ({mrow.get('Licence_URL', '')}) | Attribution={mrow.get('Attribution', '')} | "
        f"Derivation={mrow.get('Derivation', '')} | Rights_Notes={mrow.get('Rights_Notes', '')}",
    )

    try:
        if ext in (".md", ".txt", ".xsd"):
            # Check if delimited tabular .txt (like GTFS or tab/comma tables) vs prose guide
            raw_txt = path.read_text("utf-8", errors="replace")
            lines = raw_txt.splitlines()
            if (
                len(lines) > 25
                and ext == ".txt"
                and ("," in lines[0] or ";" in lines[0])
                and len(lines[0]) < 240
            ):
                fns, rows, _ = read_csv_auto(path)
                add(
                    f"line 1 header & {len(rows):,} data rows",
                    f"Columns ({len(fns)}): {', '.join(fns)}\nSample rows: {json.dumps(rows[:8], ensure_ascii=False)}",
                )
            else:
                # Number every line 1..N so line citations are 100% exact!
                block = []
                b_start = 1
                for idx, ln in enumerate(lines, 1):
                    block.append(f"L{idx}: {ln}")
                    if sum(len(x) for x in block) > 1800 or idx == len(lines):
                        add(f"lines {b_start}-{idx}", "\n".join(block))
                        block = []
                        b_start = idx + 1

        elif ext in (".ods", ".xlsx"):
            sheets = (
                read_ods_workbook(path) if ext == ".ods" else read_xlsx_workbook(path)
            )
            for sname, rows in sheets.items():
                nonempty_rows = []
                for r1, rcells in enumerate(rows, 1):
                    vals = []
                    for c0, cell in enumerate(rcells):
                        t = cell.get("text", "")
                        rv = cell.get("raw")
                        if t != "" or rv is not None:
                            coord = f"{col_idx_to_letter(c0)}{r1}"
                            if (
                                rv is not None
                                and isinstance(rv, float)
                                and t
                                and str(rv) != t
                            ):
                                vals.append(f"{coord}:disp='{t}'|raw={rv}")
                            else:
                                vals.append(f"{coord}:{t if t != '' else rv}")
                    if vals:
                        nonempty_rows.append((r1, " ; ".join(vals[:64])))
                # Chunk sheet into windows of 14 rows
                for i0 in range(0, len(nonempty_rows), 14):
                    seg = nonempty_rows[i0 : i0 + 14]
                    r_first, r_last = seg[0][0], seg[-1][0]
                    add(
                        f"sheet {sname}, rows {r_first}-{r_last}",
                        "\n".join(f"Row {r}: {s}" for r, s in seg),
                    )

        elif ext == ".csv":
            fns, rows, delim = read_csv_auto(path)
            add(
                f"line 1 header & {len(rows):,} data rows",
                f"Delimiter='{delim}', Total data rows={len(rows):,}, Columns ({len(fns)}): {', '.join(fns)}\n"
                f"First 6 rows: {json.dumps(rows[:6], ensure_ascii=False)}",
            )
            if len(rows) <= 80:
                for i0 in range(0, len(rows), 20):
                    seg = rows[i0 : i0 + 20]
                    add(
                        f"rows {i0 + 2}-{i0 + 1 + len(seg)}",
                        "\n".join(
                            f"Line {i0 + 2 + k}: {json.dumps(r, ensure_ascii=False)}"
                            for k, r in enumerate(seg)
                        ),
                    )

        elif ext == ".pdf":
            pages = read_pdf_pages(path, pagemap_data=pagemap_data)
            for pg in pages:
                pno = pg["physical_page"]
                loc = f"page {pno}"
                if (
                    pg.get("printed_page_label") is not None
                    or pg.get("original_physical_page") is not None
                ):
                    loc += f" (printed p. {pg.get('printed_page_label')}, original p. {pg.get('original_physical_page')})"
                txt = pg["text"]
                if len(txt) <= 2600:
                    add(loc, txt)
                else:
                    for part_idx, off in enumerate(range(0, len(txt), 2200), 1):
                        add(f"{loc}, part {part_idx}", txt[off : off + 2500])

        elif ext == ".html":
            hdoc = read_html_structured(path)
            for t in hdoc["tables"]:
                t_rows = t["rows"]
                if not t_rows:
                    continue
                hdr_row = t_rows[0]
                if len(t_rows) <= 28:
                    add(
                        f"Table {t['table_index']} ({t['caption'][:90]})",
                        "\n".join(t_rows),
                    )
                else:
                    data_rows = t_rows[1:]
                    for part_i, r0 in enumerate(range(0, len(data_rows), 24), 1):
                        seg = [hdr_row] + data_rows[r0 : r0 + 24]
                        add(
                            f"Table {t['table_index']} ({t['caption'][:80]}), rows {r0 + 1}-{r0 + len(seg) - 1} of {len(data_rows)}",
                            "\n".join(seg),
                        )
            for sec in hdoc["sections"]:
                txt = sec["text"]
                for off in range(0, len(txt), 2200):
                    add(f"section '{sec['heading'][:70]}'", txt[off : off + 2400])

        elif ext == ".docx":
            ddoc = read_docx_structured(path)
            buf, p_start = [], 1
            for p in ddoc["paragraphs"]:
                if not buf:
                    p_start = p["para_num"]
                buf.append(f"P{p['para_num']}: {p['text']}")
                if sum(len(x) for x in buf) > 1800:
                    add(f"paragraphs {p_start}-{p['para_num']}", "\n".join(buf))
                    buf = []
            if buf:
                add(
                    f"paragraphs {p_start}-{ddoc['paragraphs'][-1]['para_num']}",
                    "\n".join(buf),
                )
            for t in ddoc["tables"]:
                add(f"Table {t['table_index']}", "\n".join(t["rows"][:40]))

        elif ext in (".json", ".geojson"):
            data = json.loads(path.read_text("utf-8", errors="replace"))
            if isinstance(data, dict) and data.get("type") == "FeatureCollection":
                feats = data.get("features") or []
                crs = data.get("crs")
                non_null_geom = sum(1 for f in feats if f.get("geometry") is not None)
                sample_props = [f.get("properties") for f in feats[:5]]
                add(
                    f"FeatureCollection ({len(feats):,} features)",
                    f"CRS={crs}, features={len(feats):,}, non_null_geometries={non_null_geom:,}, sample_properties={json.dumps(sample_props, ensure_ascii=False)[:2200]}",
                )
            elif isinstance(data, dict) and data.get("type") == "CityJSON":
                feats = data.get("features") or []
                add(
                    f"CityJSON ({len(feats)} features)",
                    f"version={data.get('version')}, metadata={json.dumps(data.get('metadata'), ensure_ascii=False)[:1500]}, feature_ids={[f.get('id') for f in feats]}",
                )
            elif isinstance(data, list):
                add(
                    f"JSON array ({len(data):,} records)",
                    f"Total records={len(data):,}, sample={json.dumps(data[:6], ensure_ascii=False)[:2400]}",
                )
            elif isinstance(data, dict):
                s_dump = json.dumps(data, indent=2, ensure_ascii=False)
                if len(s_dump) <= 2800:
                    add("JSON document", s_dump)
                else:
                    add(
                        "JSON top-level keys & summary",
                        f"Keys={list(data.keys())}\nExcerpt={s_dump[:2600]}",
                    )

        elif ext == ".xml":
            raw_txt = path.read_text("utf-8", errors="replace")
            if raw_txt.__len__() <= 120_000:
                lines = raw_txt.splitlines()
                for i0 in range(0, min(len(lines), 400), 40):
                    seg = [
                        f"L{k}: {lines[k - 1]}"
                        for k in range(i0 + 1, min(i0 + 41, len(lines) + 1))
                    ]
                    add(f"lines {i0 + 1}-{i0 + len(seg)}", "\n".join(seg))
            else:
                add(
                    "XML header excerpt",
                    "\n".join(
                        f"L{k}: {ln}"
                        for k, ln in enumerate(raw_txt.splitlines()[:35], 1)
                    ),
                )

        elif ext == ".gml":
            gdata = read_gml_features(path)
            feats = gdata["features"]
            cols = list(feats[0].keys()) if feats else []
            add(
                f"GML FeatureCollection ({len(feats):,} features)",
                f"Metadata={json.dumps(gdata['metadata'], ensure_ascii=False)}\n"
                f"Fields ({len(cols)}): {cols}\n"
                f"Sample features: {json.dumps(feats[:6], ensure_ascii=False)[:2400]}",
            )

        elif ext == ".gpkg":
            con = sqlite3.connect(str(path))
            tbls = con.execute(
                "SELECT table_name, data_type, srs_id FROM gpkg_contents"
            ).fetchall()
            for tname, dtype, srs in tbls:
                cnt = con.execute(f'SELECT COUNT(*) FROM "{tname}"').fetchone()[0]
                cols = [
                    r[1]
                    for r in con.execute(f'PRAGMA table_info("{tname}")').fetchall()
                ]
                add(
                    f"table {tname} ({cnt:,} rows, srs_id={srs})",
                    f"Columns={cols}, dtype={dtype}, row_count={cnt:,}",
                )
            con.close()

        elif ext == ".sqlite":
            con = sqlite3.connect(str(path))
            tbls = [
                r[0]
                for r in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            ]
            desc = []
            for t in tbls:
                cnt = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                cols = [
                    r[1] for r in con.execute(f'PRAGMA table_info("{t}")').fetchall()
                ]
                desc.append(f"{t} ({cnt:,} rows): {cols}")
                if cnt <= 50:
                    all_r = con.execute(f'SELECT * FROM "{t}"').fetchall()
                    add(
                        f"table {t} (all {cnt} rows)",
                        "\n".join(str(r) for r in all_r),
                    )
                elif "labels_json" in cols:
                    lbls = con.execute(
                        f'SELECT labels_json, COUNT(*) FROM "{t}" GROUP BY labels_json ORDER BY COUNT(*) DESC LIMIT 20'
                    ).fetchall()
                    desc.append(f"  {t}.labels_json counts: {lbls}")
                elif "relationship_type" in cols:
                    rels = con.execute(
                        f'SELECT relationship_type, COUNT(*) FROM "{t}" GROUP BY relationship_type ORDER BY COUNT(*) DESC LIMIT 20'
                    ).fetchall()
                    desc.append(f"  {t}.relationship_type counts: {rels}")
            con.close()
            add("SQLite schema & distributions", "\n".join(desc))

        elif ext == ".zip":
            feed = GTFSFeed.from_zip(sid, path)
            summary = {
                fn: {"rows": len(rs), "cols": list(rs[0].keys()) if rs else []}
                for fn, rs in feed.tables.items()
            }
            add("GTFS archive summary", json.dumps(summary, ensure_ascii=False))

        elif ext == ".tif":
            info = read_geotiff_raw(path)
            info_slim = {k: v for k, v in info.items() if k != "array"}
            add(
                "GeoTIFF header & GDAL metadata",
                json.dumps(info_slim, ensure_ascii=False),
            )

    except Exception as exc:
        add("reader fallback note", f"File {orig} ({path.stat().st_size} bytes): {exc}")

    return chunks


def build_full_index(data_dir: Path, index_dir: Path) -> dict[str, Any]:
    """Build deterministic non-generative retrieval & spatial/3D index for all SourceManifest files."""
    t0 = time.time()
    index_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(data_dir)
    companions = build_companion_map(data_dir, manifest)

    # Pre-load any PageMap.json files so companion PDFs get exact original page mappings
    pagemap_by_family: dict[str, dict[str, Any]] = {}
    for sid, mrow in manifest.items():
        if mrow["Original_File"].lower() == "pagemap.json":
            p = resolve_source_path(data_dir, mrow)
            pm = json.loads(p.read_text("utf-8"))
            pagemap_by_family[sid] = pm

    all_chunks: list[dict[str, str]] = []
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        pm_data = None
        for c_sid in companions.get(sid, []):
            if c_sid in pagemap_by_family:
                pm_data = pagemap_by_family[c_sid]
                break
        all_chunks.extend(chunk_source_file(sid, mrow, p, pagemap_data=pm_data))

    # Build reusable format-specific structural caches (0 generative calls!)
    special_caches: dict[str, Any] = {
        "laz": {},
        "planar_dsm_dtm": {},
        "aligned_raster_pairs": {},
        "geodesic_landcover": {},
        "cityjson": {},
        "ifc": {},
        "netex": {},
        "map_crops": {},
        "pdf_page_crops": {},
    }

    # 1. LAZ files
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        if p.suffix.lower() == ".laz":
            # Check if family has StudyAreas.geojson
            zones_p = None
            for other_sid, orow in manifest.items():
                if (
                    orow.get("Source_Set") == mrow.get("Source_Set")
                    and orow["Original_File"].lower() == "studyareas.geojson"
                ):
                    zones_p = resolve_source_path(data_dir, orow)
                    break
            special_caches["laz"][sid] = analyze_laz_pointcloud(
                p, zones_geojson_path=zones_p
            )

    # 2. Planar DSM/DTM pairs (`surface.tif` + `terrain.tif` + `StudyAreas.geojson`)
    by_orig_test: dict[str, list[str]] = defaultdict(list)
    for sid, mrow in manifest.items():
        by_orig_test[mrow["Original_File"].lower()].append(sid)
    if (
        "surface.tif" in by_orig_test
        and "terrain.tif" in by_orig_test
        and "studyareas.geojson" in by_orig_test
    ):
        dsm_sid = by_orig_test["surface.tif"][0]
        dtm_sid = by_orig_test["terrain.tif"][0]
        za_sid = by_orig_test["studyareas.geojson"][0]
        special_caches["planar_dsm_dtm"][f"{dsm_sid}_{dtm_sid}_{za_sid}"] = (
            analyze_planar_dsm_dtm_zones(
                resolve_source_path(data_dir, manifest[dsm_sid]),
                resolve_source_path(data_dir, manifest[dtm_sid]),
                resolve_source_path(data_dir, manifest[za_sid]),
            )
        )

    # 2b. General aligned float GeoTIFF pairs in the same Source_Set / Publisher family (e.g. max-elevation vs class-2 min-elevation)
    tif_by_family: dict[tuple[str, str], list[tuple[str, Path, dict[str, Any]]]] = (
        defaultdict(list)
    )
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        if p.suffix.lower() == ".tif":
            rinfo = read_geotiff_raw(p)
            if str(rinfo["dtype"]).startswith(("float", "int")):
                fam_key = (mrow.get("Source_Set", ""), mrow.get("Publisher", ""))
                tif_by_family[fam_key].append((sid, p, mrow))
    for _, tlist in tif_by_family.items():
        if 2 <= len(tlist) <= 4:
            tlist_sorted = sorted(
                tlist,
                key=lambda x: (
                    0
                    if (
                        "max" in x[2]["Original_File"].lower()
                        or "surface" in x[2]["Original_File"].lower()
                    )
                    else 1,
                    x[2]["Original_File"].lower(),
                ),
            )
            for i in range(len(tlist_sorted)):
                for j in range(i + 1, len(tlist_sorted)):
                    sa, pa, _ = tlist_sorted[i]
                    sb, pb, _ = tlist_sorted[j]
                    pair_res = analyze_aligned_raster_pair(sa, pa, sb, pb)
                    if pair_res is not None:
                        special_caches["aligned_raster_pairs"][f"{sa}_{sb}"] = pair_res

    # 3. Geodesic land-cover rasters (`municipalities.geojson` + uint8 WorldCover `.tif`s)
    if "municipalities.geojson" in by_orig_test:
        muni_sid = by_orig_test["municipalities.geojson"][0]
        wc_tifs = {}
        for sid, mrow in manifest.items():
            p = resolve_source_path(data_dir, mrow)
            if p.suffix.lower() == ".tif" and "202" in mrow["Original_File"]:
                wc_tifs[sid] = p
        if wc_tifs:
            special_caches["geodesic_landcover"][muni_sid] = analyze_geodesic_landcover(
                wc_tifs, resolve_source_path(data_dir, manifest[muni_sid])
            )

    # 4. CityJSON files
    cj_paths = {}
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        if p.suffix.lower() == ".json" and "3dbag" in mrow["Original_File"].lower():
            cj_paths[sid] = p
    if cj_paths:
        special_caches["cityjson"]["3dbag"] = analyze_cityjson_files(cj_paths)

    # 5. IFC STEP files
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        if p.suffix.lower() == ".ifc":
            special_caches["ifc"][sid] = analyze_ifc_step(p)

    # 6. NeTEx XML files
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        if p.suffix.lower() == ".xml" and "netex" in mrow["Original_File"].lower():
            special_caches["netex"][sid] = analyze_netex_xml(p)

    # 7. Scanned map images (.jpg) & visual PDF page crops (.pdf) + Non-generative RapidOCR (#35849/#35998)
    special_caches["map_ocr"] = {}
    special_caches["xml_meta"] = {}
    ocr_engine = None
    try:
        from rapidocr_onnxruntime import RapidOCR
        from .ocr_maps import extract_fullres_map_ocr, extract_pdf_crop_ocr

        ocr_engine = RapidOCR()
    except Exception:
        ocr_engine = None

    crops_dir = index_dir / "map_crops"
    pdf_crops_dir = index_dir / "pdf_crops"
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        orig = mrow["Original_File"]
        ext_low = p.suffix.lower()
        if ext_low in (".jpg", ".jpeg", ".png"):
            special_caches["map_crops"][sid] = generate_map_crops(p, crops_dir)
            if ocr_engine is not None:
                m_ocr = extract_fullres_map_ocr(p, ocr_engine=ocr_engine)
                special_caches["map_ocr"][sid] = m_ocr
                for reg_name, reg_lines in (m_ocr.get("region_lines") or {}).items():
                    if reg_lines:
                        for b0 in range(0, len(reg_lines), 45):
                            seg = reg_lines[b0 : b0 + 45]
                            all_chunks.append(
                                {
                                    "sid": sid,
                                    "orig": orig,
                                    "locator": f"{orig}, map region {reg_name} (items {b0 + 1}-{b0 + len(seg)})",
                                    "text": "\n".join(seg)[:3200],
                                }
                            )
        elif ext_low == ".pdf":
            pm_data = None
            for c_sid in companions.get(sid, []):
                if c_sid in pagemap_by_family:
                    pm_data = pagemap_by_family[c_sid]
                    break
            pages_meta = read_pdf_pages(p, pagemap_data=pm_data)
            rendered = render_visual_pdf_pages(sid, p, pages_meta, pdf_crops_dir)
            if rendered:
                special_caches["pdf_page_crops"][sid] = rendered
                if ocr_engine is not None:
                    for pno_str, crop_p_str in sorted(
                        rendered.items(), key=lambda kv: int(kv[0])
                    ):
                        fig_txt = extract_pdf_crop_ocr(
                            Path(crop_p_str), ocr_engine=ocr_engine
                        )
                        if len(fig_txt) >= 30:
                            all_chunks.append(
                                {
                                    "sid": sid,
                                    "orig": orig,
                                    "locator": f"{orig}, page {pno_str} visual figure/table OCR",
                                    "text": fig_txt[:3200],
                                }
                            )
        elif ext_low == ".xml" and "netex" not in orig.lower():
            try:
                root = ET.fromstring(decode_bytes_clean(p.read_bytes()))
                kv_pairs = []
                for el in root.iter():
                    t_loc = el.tag.split("}", 1)[-1] if "}" in el.tag else el.tag
                    val_t = (el.text or "").strip()
                    if val_t and len(val_t) <= 240 and len(list(el)) == 0:
                        kv_pairs.append(f"{t_loc}={val_t}")
                    if el.attrib:
                        attr_s = ", ".join(
                            f"{ak.split('}', 1)[-1]}={av}"
                            for ak, av in list(el.attrib.items())[:6]
                        )
                        if attr_s and not val_t:
                            kv_pairs.append(f"{t_loc}[{attr_s}]")
                special_caches["xml_meta"][sid] = {
                    "file": orig,
                    "root_tag": root.tag.split("}", 1)[-1],
                    "leaf_facts": kv_pairs[:160],
                }
            except Exception:
                pass

    (index_dir / "chunks.json").write_text(
        json.dumps(all_chunks, ensure_ascii=False), encoding="utf-8"
    )
    (index_dir / "companions.json").write_text(
        json.dumps(companions, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (index_dir / "special_caches.json").write_text(
        json.dumps(special_caches, ensure_ascii=False), encoding="utf-8"
    )

    meta = {
        "total_sources": len(manifest),
        "total_chunks": len(all_chunks),
        "elapsed_sec": round(time.time() - t0, 2),
        "special_keys": {k: list(v.keys()) for k, v in special_caches.items()},
    }
    (index_dir / "index_meta.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--index-dir", type=Path, required=True)
    args = ap.parse_args()
    meta = build_full_index(args.data_dir, args.index_dir)
    print("INDEX_BUILT_OK:", json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()

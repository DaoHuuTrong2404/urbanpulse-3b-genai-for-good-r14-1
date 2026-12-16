# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Deterministic non-generative OCR, HTML-table chunking, XML metadata, and LAZ zonal percentile index builder (#35849/#35998)."""

from __future__ import annotations

import argparse
import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from urbanpulse.indexer import (
    build_companion_map,
    build_full_index,
    chunk_source_file,
    load_manifest,
    resolve_source_path,
)
from urbanpulse.ocr_maps import extract_fullres_map_ocr, extract_pdf_crop_ocr
from urbanpulse.readers import decode_bytes_clean, read_pdf_pages
from urbanpulse.spatial_3d import analyze_laz_pointcloud, render_visual_pdf_pages


def refresh_index(
    data_dir: Path, index_dir: Path, full_rebuild: bool = False
) -> dict[str, Any]:
    """Refresh chunks.json + map_ocr + xml_meta + laz zones_point_stats (or run full_rebuild from scratch)."""
    if full_rebuild or not (index_dir / "special_caches.json").exists():
        return build_full_index(data_dir, index_dir)

    t0 = time.time()
    manifest = load_manifest(data_dir)
    companions = build_companion_map(data_dir, manifest)
    special_caches = json.loads((index_dir / "special_caches.json").read_text("utf-8"))
    special_caches.setdefault("map_ocr", {})
    special_caches.setdefault("xml_meta", {})

    pagemap_by_family: dict[str, dict[str, Any]] = {}
    for sid, mrow in manifest.items():
        if mrow["Original_File"].lower() == "pagemap.json":
            p = resolve_source_path(data_dir, mrow)
            pagemap_by_family[sid] = json.loads(p.read_text("utf-8"))

    all_chunks: list[dict[str, str]] = []
    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        pm_data = None
        for c_sid in companions.get(sid, []):
            if c_sid in pagemap_by_family:
                pm_data = pagemap_by_family[c_sid]
                break
        all_chunks.extend(chunk_source_file(sid, mrow, p, pagemap_data=pm_data))

    from rapidocr_onnxruntime import RapidOCR

    ocr_engine = RapidOCR()
    pdf_crops_dir = index_dir / "pdf_crops"

    for sid, mrow in manifest.items():
        p = resolve_source_path(data_dir, mrow)
        orig = mrow["Original_File"]
        ext_low = p.suffix.lower()

        if ext_low == ".laz":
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

        elif ext_low in (".jpg", ".jpeg", ".png"):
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
            rendered = (special_caches.get("pdf_page_crops") or {}).get(sid) or {}
            if not rendered:
                pm_data = None
                for c_sid in companions.get(sid, []):
                    if c_sid in pagemap_by_family:
                        pm_data = pagemap_by_family[c_sid]
                        break
                pages_meta = read_pdf_pages(p, pagemap_data=pm_data)
                rendered = render_visual_pdf_pages(sid, p, pages_meta, pdf_crops_dir)
                if rendered:
                    special_caches.setdefault("pdf_page_crops", {})[sid] = rendered
            for pno_str, crop_p_str in sorted(
                rendered.items(), key=lambda kv: int(kv[0])
            ):
                cp = Path(str(crop_p_str))
                if not cp.exists():
                    cp = pdf_crops_dir / Path(str(crop_p_str).replace("\\", "/")).name
                if cp.exists():
                    fig_txt = extract_pdf_crop_ocr(cp, ocr_engine=ocr_engine)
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
        "map_ocr_counts": {
            k: v["detection_count"] for k, v in special_caches["map_ocr"].items()
        },
        "xml_meta_keys": list(special_caches["xml_meta"].keys()),
        "elapsed_sec": round(time.time() - t0, 2),
    }
    (index_dir / "index_meta.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--index-dir", type=Path, required=True)
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args()
    res = refresh_index(args.data_dir, args.index_dir, full_rebuild=args.full)
    print("OCR_AND_INDEX_REFRESHED_OK:", json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

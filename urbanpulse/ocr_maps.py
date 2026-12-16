# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Non-generative full-resolution tiled RapidOCR & HSV legend color-swatch analyzer (#35849/#35998 compliant)."""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def classify_sanborn_rgb_patch(patch_rgb: np.ndarray) -> dict[str, float]:
    """Classify non-paper, non-ink pixels in an RGB map patch into standard cartographic tint categories."""
    if patch_rgb.size == 0:
        return {}
    arr = patch_rgb.reshape(-1, 3).astype(np.float32)
    r, g, b = arr[:, 0], arr[:, 1], arr[:, 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    chroma = mx - mn
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Exclude aged cream/white paper background (high luminance, low chroma) and dark black ink lines
    tinted = (lum > 65.0) & (lum < 238.0) & (chroma >= 16.0)
    n_tint = int(np.count_nonzero(tinted))
    if n_tint < 12:
        return {}

    rt, gt, bt = r[tinted], g[tinted], b[tinted]
    ct = chroma[tinted]
    lt = lum[tinted]

    counts: Counter[str] = Counter()
    for rv, gv, bv, cv, lv in zip(rt, gt, bt, ct, lt):
        # Pink / Red (Brick / Tile)
        if rv >= gv + 16.0 and rv >= bv + 12.0:
            counts["pink_red_tint"] += 1
        # Blue / Cyan (Stone / Concrete / Iron / Water)
        elif bv >= rv + 10.0 and bv >= gv - 6.0:
            counts["blue_grey_tint"] += 1
        # Green (Specials / Adobe-green / Vegetation)
        elif gv >= rv + 8.0 and gv >= bv + 10.0:
            counts["green_tint"] += 1
        # Yellow / Buff vs Olive / Brown (Frame/Wood vs Adobe)
        elif rv > bv + 18.0 and gv > bv + 12.0:
            if lv >= 175.0 and abs(rv - gv) <= 38.0:
                counts["yellow_buff_tint"] += 1
            else:
                counts["olive_brown_tint"] += 1
        else:
            counts["neutral_tinted"] += 1

    total = max(1, sum(counts.values()))
    return {
        k: round(v / total * 100.0, 1)
        for k, v in counts.most_common(4)
        if v / total >= 0.08
    }


def extract_fullres_map_ocr(
    img_path: Path,
    ocr_engine: Any = None,
    grid_cols: int = 4,
    grid_rows: int = 5,
    overlap_ratio: float = 0.18,
) -> dict[str, Any]:
    """Run deterministic overlapping full-resolution tiled OCR + local tint sampling on a large scanned map image."""
    if ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR

        ocr_engine = RapidOCR()

    with Image.open(img_path) as raw_im:
        im = raw_im.convert("RGB")
        w, h = im.size
        full_np = np.asarray(im, dtype=np.uint8)

    tile_w = int(math.ceil(w / (grid_cols - (grid_cols - 1) * overlap_ratio)))
    tile_h = int(math.ceil(h / (grid_rows - (grid_rows - 1) * overlap_ratio)))
    step_x = max(1, int((w - tile_w) / max(1, grid_cols - 1))) if grid_cols > 1 else w
    step_y = max(1, int((h - tile_h) / max(1, grid_rows - 1))) if grid_rows > 1 else h

    raw_items: list[dict[str, Any]] = []
    for r_i in range(grid_rows):
        y0 = min(max(0, r_i * step_y), max(0, h - tile_h))
        y1 = min(h, y0 + tile_h)
        for c_i in range(grid_cols):
            x0 = min(max(0, c_i * step_x), max(0, w - tile_w))
            x1 = min(w, x0 + tile_w)
            sub = full_np[y0:y1, x0:x1]
            # RapidOCR expects RGB/BGR ndarray; cap tile max side at 2000px (~3.2x sharper than R7's 896px whole-sheet!)
            sh, sw = sub.shape[:2]
            scale = min(1.0, 2000.0 / max(sw, sh))
            if scale < 1.0:
                sub_pil = Image.fromarray(sub).resize(
                    (int(sw * scale), int(sh * scale)), Image.Resampling.LANCZOS
                )
                sub_in = np.asarray(sub_pil, dtype=np.uint8)
            else:
                sub_in = sub
            res, _ = ocr_engine(sub_in)
            if not res:
                continue
            inv_s = 1.0 / scale
            for box, txt, conf in res:
                txt_c = str(txt or "").strip()
                if not txt_c or float(conf) < 0.42:
                    continue
                xs = [float(pt[0]) * inv_s + x0 for pt in box]
                ys = [float(pt[1]) * inv_s + y0 for pt in box]
                bx0, bx1 = int(max(0, min(xs))), int(min(w, max(xs)))
                by0, by1 = int(max(0, min(ys))), int(min(h, max(ys)))
                cx = int(0.5 * (bx0 + bx1))
                cy = int(0.5 * (by0 + by1))
                pad_x = max(24, int(0.45 * (bx1 - bx0)))
                pad_y = max(24, int(0.65 * (by1 - by0)))
                patch = full_np[
                    max(0, cy - pad_y) : min(h, cy + pad_y),
                    max(0, cx - pad_x) : min(w, cx + pad_x),
                ]
                tints = classify_sanborn_rgb_patch(patch)
                raw_items.append(
                    {
                        "text": txt_c,
                        "conf": round(float(conf), 3),
                        "cx": cx,
                        "cy": cy,
                        "bbox": [bx0, by0, bx1, by1],
                        "tile": f"R{r_i + 1}C{c_i + 1}",
                        "tints": tints,
                    }
                )

    # Deduplicate overlapping tile detections by normalized text + spatial proximity
    raw_items.sort(key=lambda d: (-d["conf"], d["cy"], d["cx"]))
    deduped: list[dict[str, Any]] = []
    for cand in raw_items:
        tnorm = cand["text"].lower().replace(" ", "")
        is_dup = False
        for prev in deduped:
            if (
                abs(cand["cx"] - prev["cx"]) <= 55
                and abs(cand["cy"] - prev["cy"]) <= 45
            ):
                pnorm = prev["text"].lower().replace(" ", "")
                if tnorm == pnorm or tnorm in pnorm or pnorm in tnorm:
                    is_dup = True
                    break
        if not is_dup:
            deduped.append(cand)

    # Sort in reading order (top-to-bottom bands of 90px, then left-to-right)
    deduped.sort(key=lambda d: (d["cy"] // 90, d["cx"]))

    # Group into named spatial regions so retrieval chunks carry precise map coordinates
    regions: dict[str, list[str]] = {
        "top_header_and_notes": [],
        "bottom_left_key_and_index": [],
        "upper_left_blocks": [],
        "upper_right_blocks": [],
        "mid_left_blocks": [],
        "mid_right_blocks": [],
        "lower_right_blocks": [],
    }
    for it in deduped:
        rx = it["cx"] / max(1.0, float(w))
        ry = it["cy"] / max(1.0, float(h))
        tint_s = (
            f" [fill={','.join(f'{k}:{v}%' for k, v in list(it['tints'].items())[:2])}]"
            if it["tints"]
            else ""
        )
        entry = f"({it['cx']},{it['cy']}) {it['text']}{tint_s}"
        if ry < 0.30 and rx >= 0.42:
            regions["top_header_and_notes"].append(entry)
        if ry >= 0.52 and rx <= 0.50:
            regions["bottom_left_key_and_index"].append(entry)
        if ry < 0.45 and rx < 0.55:
            regions["upper_left_blocks"].append(entry)
        if ry < 0.48 and rx >= 0.45:
            regions["upper_right_blocks"].append(entry)
        if 0.25 <= ry <= 0.78 and rx < 0.55:
            regions["mid_left_blocks"].append(entry)
        if 0.25 <= ry <= 0.78 and rx >= 0.45:
            regions["mid_right_blocks"].append(entry)
        if ry >= 0.48 and rx >= 0.45:
            regions["lower_right_blocks"].append(entry)

    return {
        "file": img_path.name,
        "image_size_px": [w, h],
        "detection_count": len(deduped),
        "detections": deduped,
        "region_lines": regions,
    }


def extract_pdf_crop_ocr(crop_path: Path, ocr_engine: Any = None) -> str:
    """Run RapidOCR on a rendered visual PDF page crop (charts, maps, figures) to capture embedded raster labels."""
    if ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR

        ocr_engine = RapidOCR()
    with Image.open(crop_path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.uint8)
    res, _ = ocr_engine(arr)
    if not res:
        return ""
    items = []
    for box, txt, conf in res:
        tc = str(txt or "").strip()
        if tc and float(conf) >= 0.45:
            cy = int(0.5 * (box[0][1] + box[2][1]))
            cx = int(0.5 * (box[0][0] + box[2][0]))
            items.append((cy // 24, cx, tc))
    items.sort()
    return " | ".join(x[2] for x in items)

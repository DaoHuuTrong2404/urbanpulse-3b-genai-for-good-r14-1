# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Crash-Proof Multi-GPU Kaggle Runner for UrbanPulse-3B R9 (HuggingFaceTB/SmolLM3-3B, Apache-2.0, #35849 compliant).

Guarantees:
1. 100% of execution guarded inside `if __name__ == "__main__": main()` (zero child-worker re-import loops).
2. Zero `torch` imports in parent runner; `Train.csv` and `Test.csv` execute in separate OS `subprocess.run` processes
   with `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`, guaranteeing 100% GPU 0 VRAM release between splits.
3. Fail-fast 9-question `Train.csv` Blind CV sanity gate (`mean_cv >= 0.85`) BEFORE spending `2x Tesla T4` / `L4`
   GPU quota on the 600-question `Test.csv` split with `--dual-audit auto`.
4. Full post-run compliance verification (0 UUID hardcoding, <=3.25B 3B-class params per #35849, <=8 calls/Q, <=9,000 tokens/Q).
"""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any

CODE_OVERLAY_B64 = ""


def _install_dependencies() -> None:
    t0 = time.time()
    print(
        "=== STEP 1: INSTALL & VERIFY R9 DEPENDENCIES (ZERO VLLM, KEEP KAGGLE TORCH) ===",
        flush=True,
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "transformers>=4.57.1,<5.0.0",
            "accelerate>=1.0.0",
            "sentence-transformers>=3.2.0,<5.0.0",
            "huggingface_hub>=0.26.0",
            "rank-bm25>=0.2.2",
            "openpyxl>=3.1.2",
            "pypdf>=4.2.0",
            "pypdfium2>=4.30.0",
            "shapely>=2.0.4",
            "pyproj>=3.6.1",
            "tifffile>=2024.5.22",
            "imagecodecs>=2024.6.1",
            "laspy[lazrs]>=2.5.4",
            "python-docx>=1.1.2",
            "beautifulsoup4>=4.12.3",
            "lxml>=5.2.2",
            "rapidocr-onnxruntime>=1.4.0",
            "onnxruntime>=1.19.0",
        ],
        check=True,
    )
    print(f"Dependencies ready in {time.time() - t0:.1f}s", flush=True)


def _probe_gpus_isolated() -> dict[str, Any]:
    """Probe CUDA GPUs in a short-lived subprocess so parent runner holds 0 bytes of CUDA context."""
    probe_code = (
        "import json, torch, transformers; "
        "gpus = [{'idx': g, 'name': torch.cuda.get_device_name(g), "
        "'cap': list(torch.cuda.get_device_capability(g)), "
        "'gb': round(torch.cuda.get_device_properties(g).total_memory / 1e9, 2)} "
        "for g in range(torch.cuda.device_count())] if torch.cuda.is_available() else []; "
        "print(json.dumps({'torch': torch.__version__, 'transformers': transformers.__version__, 'gpus': gpus}))"
    )
    res = subprocess.run(
        [sys.executable, "-c", probe_code],
        check=True,
        capture_output=True,
        text=True,
    )
    info = json.loads(res.stdout.strip().splitlines()[-1])
    print("Isolated GPU Probe:", json.dumps(info), flush=True)
    return info


def _precache_hf_models() -> None:
    """Pre-download SmolLM3-3B & reranker weights to local SSD so 2x GPU workers never race concurrent HF downloads."""
    t0 = time.time()
    dl_code = (
        "from huggingface_hub import snapshot_download; "
        "snapshot_download('HuggingFaceTB/SmolLM3-3B'); "
        "snapshot_download('BAAI/bge-reranker-v2-m3')"
    )
    subprocess.run([sys.executable, "-c", dl_code], check=True)
    print(f"Pre-cached HF weights to local SSD in {time.time() - t0:.1f}s", flush=True)


def _prepare_workspace(in_root: Path, work_data: Path, work_repo: Path) -> None:
    t0 = time.time()
    ds_dir: Path | None = None
    for cand in sorted(in_root.rglob("SourceManifest.csv")):
        ds_dir = cand.parent
        break
    if ds_dir is None:
        raise FileNotFoundError(f"Could not find SourceManifest.csv under {in_root}")
    print("Found competition data bundle at:", ds_dir, flush=True)

    if work_data.exists():
        shutil.rmtree(work_data)
    if work_repo.exists():
        shutil.rmtree(work_repo)
    work_data.mkdir(parents=True, exist_ok=True)
    work_repo.mkdir(parents=True, exist_ok=True)

    for fn in (
        "Train.csv",
        "Test.csv",
        "SourceManifest.csv",
        "AllowedDatasets.csv",
        "SampleSubmission.md",
    ):
        src_fn = ds_dir / fn
        if src_fn.exists():
            shutil.copy2(src_fn, work_data / fn)

    sm_zip = ds_dir / "SourceMaterials.zip"
    if sm_zip.exists():
        with zipfile.ZipFile(sm_zip) as zf:
            zf.extractall(work_data)
    else:
        src_found: Path | None = None
        for cand_s in (ds_dir / "SourceMaterials" / "sources", ds_dir / "sources"):
            if cand_s.is_dir():
                src_found = cand_s
                break
        if src_found is None:
            for hit in ds_dir.rglob("SRC_*"):
                if hit.parent.name == "sources":
                    src_found = hit.parent
                    break
        if src_found is None:
            raise FileNotFoundError(f"Could not locate sources/ inside {ds_dir}")
        os.symlink(src_found, work_data / "sources")

    pkg_zip: Path | None = None
    hits_r9 = sorted(in_root.rglob("urbanpulse_r9_pkg.zip"))
    if hits_r9:
        pkg_zip = hits_r9[0]

    if pkg_zip is not None:
        print("Extracting R9 code & index package:", pkg_zip, flush=True)
        with zipfile.ZipFile(pkg_zip) as zf:
            zf.extractall(work_repo)
    else:
        copied = False
        best_cj: Path | None = None
        for cj in sorted(in_root.rglob("chunks.json")):
            if (
                cj.parent.parent / "urbanpulse" / "generic_modality_engine.py"
            ).exists():
                best_cj = cj
                break
            if best_cj is None:
                best_cj = cj
        if best_cj is not None:
            print(
                "Copying auto-unzipped R9 package tree from:",
                best_cj.parent.parent,
                flush=True,
            )
            shutil.copytree(best_cj.parent.parent, work_repo, dirs_exist_ok=True)
            copied = True
        if not copied and not CODE_OVERLAY_B64:
            raise FileNotFoundError(
                f"Could not locate R9 urbanpulse package under {in_root}"
            )

    if CODE_OVERLAY_B64.strip():
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(CODE_OVERLAY_B64))) as zf:
            zf.extractall(work_repo)

    ag_sha = hashlib.sha256(
        (work_repo / "urbanpulse" / "agent.py").read_bytes()
    ).hexdigest()[:16]
    n_chunks = len(
        json.loads((work_repo / "prebuilt_index" / "chunks.json").read_text("utf-8"))
    )
    sc_keys = sorted(
        json.loads(
            (work_repo / "prebuilt_index" / "special_caches.json").read_text("utf-8")
        ).keys()
    )
    assert n_chunks >= 2200 and "xml_meta" in sc_keys and "map_ocr" in sc_keys, (
        f"Stale index mounted! n_chunks={n_chunks}, sc_keys={sc_keys}"
    )
    assert (work_repo / "urbanpulse" / "generic_modality_engine.py").exists(), (
        "Missing R9 generic_modality_engine.py in mounted package!"
    )
    print(
        f"VERIFIED_R9_MOUNT: agent_sha={ag_sha} n_chunks={n_chunks} special_keys={sc_keys}",
        flush=True,
    )

    n_src = len(list((work_data / "sources").glob("SRC_*")))
    if n_src < 180:
        raise RuntimeError(
            f"Expected >=180 SRC_* files in {work_data / 'sources'}, found {n_src}"
        )
    print(
        f"Prepared work_data ({n_src} sources) & work_repo in {time.time() - t0:.2f}s",
        flush=True,
    )


def _run_pipeline_isolated(
    work_repo: Path,
    work_data: Path,
    index_dir: Path,
    split: str,
    output_md: Path,
    audit_log: Path,
    batch_size: int,
    max_gpus: int,
    dual_audit: str = "auto",
    ttc_mode: bool = False,
) -> None:
    env = os.environ.copy()
    env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    env["TOKENIZERS_PARALLELISM"] = "false"
    env["PYTHONUTF8"] = "1"
    env["URBANPULSE_LLAMA_CONCURRENCY"] = env.get("URBANPULSE_LLAMA_CONCURRENCY", "4")
    cmd = [
        sys.executable,
        str(work_repo / "run_pipeline.py"),
        "--data-dir",
        str(work_data),
        "--index-dir",
        str(index_dir),
        "--split",
        split,
        "--output-md",
        str(output_md),
        "--audit-log",
        str(audit_log),
        "--batch-size",
        str(batch_size),
        "--max-gpus",
        str(max_gpus),
        "--dual-audit",
        str(dual_audit),
    ]
    if ttc_mode:
        env["URBANPULSE_TTC_MODE"] = "1"
        cmd.append("--ttc-mode")
    print(f"Launching isolated R9 {split} subprocess: {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(work_repo), env=env, check=True)


def _write_and_gate_train_cv(
    work_data: Path, train_md: Path, out_dir: Path
) -> dict[str, Any]:
    pred_txt = train_md.read_text("utf-8")
    pred_blocks = re.split(r"^## (\S+)\s*$", pred_txt, flags=re.M)[1:]
    pred_train: dict[str, dict[str, Any]] = {}
    for i in range(0, len(pred_blocks), 2):
        qid = pred_blocks[i].strip()
        ans, ev = pred_blocks[i + 1].split("\n### Evidence\n", 1)
        pred_train[qid] = {
            "answer": ans.strip(),
            "evidence": [ln.strip() for ln in ev.strip().splitlines() if ln.strip()],
        }

    with (work_data / "Train.csv").open("r", encoding="utf-8-sig", newline="") as f:
        gt_train = list(csv.DictReader(f))

    num_re = re.compile(r"-?\d[\d,]*(?:\.\d+)?")

    def _norm_dates_iso_to_day(txt_s: str) -> str:
        return re.sub(
            r"\b(19\d{2}|20\d{2})-(\d{2})-(\d{2})\b",
            lambda m: str(int(m.group(3))),
            txt_s,
        )

    def _sig_nums(s: str) -> set[str]:
        out = set()
        for m in num_re.findall(_norm_dates_iso_to_day(s)):
            c = m.replace(",", "").lstrip("+")
            if c in {"", "-", "0", "1", "2", "3", "4"} or re.fullmatch(
                r"(?:19|20)\d{2}", c
            ):
                continue
            out.add(c)
        return out

    cv_rows: list[dict[str, Any]] = []
    q_scores: list[float] = []
    for i, r in enumerate(gt_train, 1):
        p = pred_train[r["ID"]]
        q_n = _sig_nums(r["Question"] + " " + r["Context"])
        ref_n = _sig_nums(r["Answer"]) - q_n
        pred_n = _sig_nums(p["answer"]) - q_n
        if ref_n:
            sc = len(ref_n & pred_n) / len(ref_n)
        else:
            ref_no = r["Answer"].strip().lower().startswith("no")
            pred_no = p["answer"].strip().lower().startswith("no")
            sc = 1.0 if (not ref_no or pred_no) else 0.0
        q_scores.append(sc)
        rec = {
            "idx": i,
            "id": r["ID"],
            "domain": r["Domain"],
            "question": r["Question"],
            "ref_answer": r["Answer"],
            "pred_answer": p["answer"],
            "ref_evidence": json.loads(r["Evidence"]),
            "pred_evidence": p["evidence"],
            "numeric_or_polarity_score": round(sc, 3),
        }
        cv_rows.append(rec)
        print(
            f"\n[Train CV #{i} | score={sc:.2f}] ({r['Domain']}) Q: {r['Question']}",
            flush=True,
        )
        print(f"  REF_ANS : {r['Answer']}", flush=True)
        print(f"  PRED_ANS: {p['answer']}", flush=True)
        print(f"  PRED_EV : {p['evidence']}", flush=True)

    mean_cv = sum(q_scores) / max(1, len(q_scores))
    print(f"\n=== R9 TRAIN 9-Q RUBRIC GATE MEAN SCORE: {mean_cv:.4f} ===", flush=True)
    out_json = out_dir / "train_r9_cv_comparison.json"
    with out_json.open("w", encoding="utf-8", newline="\n") as f_out:
        json.dump(cv_rows, f_out, indent=2, ensure_ascii=False)
    assert mean_cv >= 0.85, f"Fail-fast abort: R9 Train CV score {mean_cv:.4f} < 0.85!"
    return {"mean_train_cv_score": round(mean_cv, 4), "rows": len(cv_rows)}


def main() -> None:
    t_boot = time.time()
    cpu_smoke_only = os.environ.get("KAGGLE_CPU_SMOKE_ONLY", "").strip() == "1"
    dual_audit = os.environ.get("URBANPULSE_DUAL_AUDIT", "auto").strip() or "auto"
    ttc_mode = os.environ.get("URBANPULSE_TTC_MODE", "0").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    _install_dependencies()
    gpu_info = _probe_gpus_isolated()
    if not cpu_smoke_only:
        assert gpu_info.get("gpus"), "CUDA GPU required for urbanpulse-r9-smollm3-3b!"
    _precache_hf_models()
    n_gpus = max(1, len(gpu_info.get("gpus") or []))

    in_root = Path(os.environ.get("KAGGLE_INPUT_ROOT", "/kaggle/input"))
    out_dir = Path(os.environ.get("KAGGLE_WORKING_DIR", "/kaggle/working"))
    out_dir.mkdir(parents=True, exist_ok=True)
    work_data = Path("/tmp/urbanpulse_data")
    work_repo = Path("/tmp/urbanpulse_r9")

    _prepare_workspace(in_root, work_data, work_repo)
    index_dir = work_repo / "prebuilt_index"

    print(
        "\n=== STEP 2: ISOLATED BLIND TRAIN.CSV (9 QUESTIONS) FAIL-FAST CV ===",
        flush=True,
    )
    train_md = out_dir / "Train_R9_BlindCV.md"
    train_log = out_dir / "train_call_audit_log.jsonl"
    t_train0 = time.time()
    _run_pipeline_isolated(
        work_repo=work_repo,
        work_data=work_data,
        index_dir=index_dir,
        split="train",
        output_md=train_md,
        audit_log=train_log,
        batch_size=8,
        max_gpus=1,
        dual_audit=dual_audit,
        ttc_mode=ttc_mode,
    )
    train_sec = round(time.time() - t_train0, 2)
    cv_gate = _write_and_gate_train_cv(work_data, train_md, out_dir)
    if cpu_smoke_only:
        print(
            "CPU_SMOKE_ONLY=1 PASSED R9 Train 9-Q Gate cleanly (0.00s GPU spent)!",
            json.dumps({"train_sec": train_sec, **cv_gate}),
            flush=True,
        )
        return

    print(
        "\n=== STEP 3: ISOLATED FULL TEST.CSV (600 QUESTIONS) 2x T4 / L4 INFERENCE ===",
        flush=True,
    )
    test_md = out_dir / "Submission_GenAI_R9.md"
    test_log = out_dir / "call_audit_log.jsonl"
    t_test0 = time.time()
    _run_pipeline_isolated(
        work_repo=work_repo,
        work_data=work_data,
        index_dir=index_dir,
        split="test",
        output_md=test_md,
        audit_log=test_log,
        batch_size=8,
        max_gpus=min(2, n_gpus),
        dual_audit=dual_audit,
        ttc_mode=ttc_mode,
    )
    test_sec = round(time.time() - t_test0, 2)

    print(
        "\n=== STEP 4: FINAL 48H CODE-REVIEW & UTF-8 SUBMISSION AUDIT (R9 CEILINGS) ===",
        flush=True,
    )
    raw_bytes = test_md.read_bytes()
    assert not raw_bytes.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM prohibited!"
    assert b"\r\n" not in raw_bytes, "CRLF prohibited; must use LF newlines!"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "urbanpulse.verify_compliance",
            "--code-dir",
            str(work_repo),
            "--data-dir",
            str(work_data),
            "--submission-md",
            str(test_md),
            "--audit-log",
            str(test_log),
            "--split",
            "test",
        ],
        cwd=str(work_repo),
        check=True,
    )

    summary = {
        "status": "OK",
        "version": "3.4.0-r9.4-gpu",
        "model": "HuggingFaceTB/SmolLM3-3B",
        "total_parameters": 3_075_098_624,
        "dual_audit": dual_audit,
        "train_cv_gate": cv_gate,
        "total_wall_sec": round(time.time() - t_boot, 2),
        "train_wall_sec": train_sec,
        "test_wall_sec": test_sec,
        "gpu_probe": gpu_info,
        "submission_file": str(test_md),
        "submission_bytes": len(raw_bytes),
    }
    (out_dir / "r9_run_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print("R9_KAGGLE_RUN_COMPLETE:", json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()

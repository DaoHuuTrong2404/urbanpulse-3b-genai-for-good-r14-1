# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Multi-GPU / Single-GPU end-to-end UrbanPulse-3B inference entrypoint."""

from __future__ import annotations

import argparse
import csv
import gc
import json
import os
import random
import time
from pathlib import Path
from typing import Any

import numpy as np

try:
    import torch
    import torch.multiprocessing as mp
except ImportError:  # pragma: no cover - optional when running via llama-server CPU
    torch = None  # type: ignore[assignment]
    import multiprocessing as mp  # type: ignore[no-redef]

from urbanpulse.agent import UrbanPulseAgent
from urbanpulse.indexer import build_full_index
from urbanpulse.verify_compliance import (
    verify_submission_and_budget,
    verify_zero_hardcoding,
)


def _cuda_available() -> bool:
    return bool(torch is not None and torch.cuda.is_available())


def set_deterministic_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    if torch is not None:
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)


def render_submission_markdown(
    ordered_ids: list[str], pred_by_id: dict[str, dict[str, Any]]
) -> str:
    chunks = ["# Submission\n"]
    for qid in ordered_ids:
        item = pred_by_id[qid]
        ans = item["answer"].strip()
        evs = item["evidence"]
        chunks.append(
            f"\n## {qid}\n\n{ans}\n\n### Evidence\n"
            + "\n".join(f"- {e}" for e in evs)
            + "\n"
        )
    return "".join(chunks)


def _worker_run(
    worker_idx: int,
    shard_records: list[tuple[str, dict[str, Any]]],
    data_dir_str: str,
    index_dir_str: str,
    use_reranker: bool,
    batch_size: int,
    out_shard_path: str,
    threads_per_worker: int = 0,
    dual_audit: str = "auto",
    ttc_mode: bool = False,
) -> None:
    set_deterministic_seed(42)
    if _cuda_available():
        device = f"cuda:{worker_idx}"
    else:
        device = "cpu"
        multi_urls = [
            u.strip()
            for u in os.environ.get("URBANPULSE_LLAMA_URLS", "").split(",")
            if u.strip()
        ]
        if multi_urls:
            os.environ["URBANPULSE_LLAMA_URL"] = multi_urls[
                worker_idx % len(multi_urls)
            ]
        if threads_per_worker > 0:
            os.environ["OMP_NUM_THREADS"] = str(threads_per_worker)
            os.environ["MKL_NUM_THREADS"] = str(threads_per_worker)
            if torch is not None:
                torch.set_num_threads(threads_per_worker)
    agent = UrbanPulseAgent(
        Path(data_dir_str),
        Path(index_dir_str),
        device=device,
        use_reranker=use_reranker,
        batch_size=batch_size,
        defer_llm_load=True,
        dual_audit=dual_audit,
        ttc_mode=ttc_mode,
    )
    # Strip IDs before passing into agent.answer_items! Support incremental checkpoint + resume!
    partial_path = Path(f"{out_shard_path}.partial.json")
    done_by_id: dict[str, dict[str, Any]] = {}
    if partial_path.exists():
        try:
            for item in json.loads(partial_path.read_text("utf-8")):
                done_by_id[item["id"]] = item
        except Exception:
            done_by_id = {}

    pending = [rec for rec in shard_records if rec[0] not in done_by_id]
    t0 = time.time()
    if pending:
        # Phase A: Batch retrieve + GPU FP16 rerank all pending items, then offload CrossEncoder to free 100% VRAM!
        all_retrieved = agent.retrieve_all_and_offload(
            [rec[1] for rec in pending], top_k=14
        )
        t_ret = time.time() - t0
        print(
            f"[Worker {worker_idx} ({device})] Phase A retrieved & offloaded {len(pending)} items in {t_ret:.1f}s",
            flush=True,
        )
        llm = agent.ensure_llm_loaded()
        step = (
            max(16, agent.batch_size * 2)
            if _cuda_available()
            else max(2, batch_size * 2)
        )
        for i0 in range(0, len(pending), step):
            batch_recs = pending[i0 : i0 + step]
            anon_items = [rec[1] for rec in batch_recs]
            sub_ret = all_retrieved[i0 : i0 + step]
            sub_out = agent.answer_items(anon_items, pre_retrieved=sub_ret)
            for (qid, _), r in zip(batch_recs, sub_out):
                done_by_id[qid] = {
                    "id": qid,
                    "answer": r["answer"],
                    "evidence": r["evidence"],
                    "budget": r["budget"],
                }
            partial_path.write_text(
                json.dumps(list(done_by_id.values()), ensure_ascii=False),
                encoding="utf-8",
            )
            gc.collect()
            if _cuda_available() and torch is not None:
                torch.cuda.empty_cache()
            done = len(done_by_id)
            elapsed = time.time() - t0
            rate = elapsed / max(1, min(i0 + step, len(pending)))
            print(
                f"[Worker {worker_idx} ({llm.device})] Completed {done}/{len(shard_records)} questions ({elapsed:.1f}s, {rate:.2f}s/q)",
                flush=True,
            )

    keyed = [done_by_id[qid] for (qid, _) in shard_records]
    Path(out_shard_path).write_text(
        json.dumps(keyed, ensure_ascii=False), encoding="utf-8"
    )
    if partial_path.exists():
        partial_path.unlink(missing_ok=True)


def run_split(
    data_dir: Path,
    index_dir: Path,
    split: str,
    output_md: Path,
    audit_log: Path,
    use_reranker: bool = True,
    batch_size: int = 8,
    max_gpus: int = 2,
    cpu_workers: int = 1,
    dual_audit: str = "auto",
    ttc_mode: bool = False,
) -> dict[str, Any]:
    t0 = time.time()
    need_rebuild = not (index_dir / "chunks.json").exists()
    if not need_rebuild and (index_dir / "special_caches.json").exists():
        try:
            sc_keys = set(
                json.loads(
                    (index_dir / "special_caches.json").read_text("utf-8")
                ).keys()
            )
            if "aligned_raster_pairs" not in sc_keys:
                need_rebuild = True
        except Exception:
            need_rebuild = True
    if need_rebuild:
        print("Building non-generative index first...", flush=True)
        build_full_index(data_dir, index_dir)

    csv_name = "Test.csv" if split == "test" else "Train.csv"
    with (data_dir / csv_name).open("r", encoding="utf-8-sig", newline="") as f:
        raw_rows = list(csv.DictReader(f))

    ordered_ids = [r["ID"] for r in raw_rows]
    # Group questions by source pack so file cache hit rate inside each worker is ~95%+!
    indexed_records: list[tuple[str, dict[str, Any]]] = []
    for r in raw_rows:
        indexed_records.append(
            (
                r["ID"],
                {
                    "domain": r["Domain"],
                    "question": r["Question"],
                    "context": r["Context"],
                    "source_ids": json.loads(r["Source_IDs"]),
                },
            )
        )
    indexed_records.sort(key=lambda x: tuple(sorted(x[1]["source_ids"])))

    if _cuda_available():
        n_workers = min(max_gpus, torch.cuda.device_count())
        threads_per_worker = 0
    else:
        n_workers = max(1, cpu_workers)
        threads_per_worker = max(1, (os.cpu_count() or 4) // n_workers)

    shard_dir = output_md.parent / f"_shards_{split}"
    shard_dir.mkdir(parents=True, exist_ok=True)

    # On CUDA, ALWAYS isolate workers in spawned child processes so Train releases 100% of GPU 0 VRAM before Test!
    if not _cuda_available() and (n_workers <= 1 or len(indexed_records) <= 12):
        out_p = str(shard_dir / "shard_0.json")
        _worker_run(
            0,
            indexed_records,
            str(data_dir),
            str(index_dir),
            use_reranker,
            batch_size,
            out_p,
            max(1, os.cpu_count() or 4),
            dual_audit,
            ttc_mode,
        )
        shard_files = [Path(out_p)]
    else:
        ctx = mp.get_context("spawn")
        procs = []
        shard_files = []
        chunk_sz = (len(indexed_records) + n_workers - 1) // n_workers
        for g in range(n_workers):
            shard = indexed_records[g * chunk_sz : (g + 1) * chunk_sz]
            if not shard:
                continue
            out_p = shard_dir / f"shard_{g}.json"
            shard_files.append(out_p)
            p = ctx.Process(
                target=_worker_run,
                args=(
                    g,
                    shard,
                    str(data_dir),
                    str(index_dir),
                    use_reranker,
                    batch_size,
                    str(out_p),
                    threads_per_worker,
                    dual_audit,
                    ttc_mode,
                ),
            )
            p.start()
            procs.append(p)
        while any(p.is_alive() for p in procs):
            for p in procs:
                if not p.is_alive() and p.exitcode not in (None, 0):
                    bad_code = p.exitcode
                    for sib in procs:
                        if sib.is_alive():
                            sib.terminate()
                    for sib in procs:
                        sib.join(timeout=10)
                    raise RuntimeError(f"Worker process exited with code {bad_code}")
            time.sleep(2.0)
        for p in procs:
            p.join()
            if p.exitcode != 0:
                raise RuntimeError(f"Worker process exited with code {p.exitcode}")

    pred_by_id: dict[str, dict[str, Any]] = {}
    for sf in shard_files:
        for item in json.loads(sf.read_text("utf-8")):
            pred_by_id[item["id"]] = item

    output_md.parent.mkdir(parents=True, exist_ok=True)
    md_text = render_submission_markdown(ordered_ids, pred_by_id)
    with output_md.open("w", encoding="utf-8", newline="\n") as f_md:
        f_md.write(md_text)

    with audit_log.open("w", encoding="utf-8", newline="\n") as f:
        for qid in ordered_ids:
            it = pred_by_id[qid]
            f.write(
                json.dumps({"id": qid, "budget": it["budget"]}, ensure_ascii=False)
                + "\n"
            )

    code_check = verify_zero_hardcoding(Path(__file__).resolve().parent, data_dir)
    sub_check = verify_submission_and_budget(
        data_dir, output_md, audit_log, split=split
    )
    summary = {
        "split": split,
        "elapsed_sec": round(time.time() - t0, 2),
        **code_check,
        **sub_check,
    }
    print("PIPELINE_COMPLETED_OK:", json.dumps(summary, indent=2), flush=True)
    return summary


def run_shard(
    data_dir: Path,
    index_dir: Path,
    split: str,
    shard_idx: int,
    num_shards: int,
    out_json: Path,
    use_reranker: bool = True,
    batch_size: int = 8,
    target_ids: set[str] | None = None,
    max_gpus: int = 2,
    shard_start: int = -1,
    shard_end: int = -1,
    dual_audit: str = "auto",
    ttc_mode: bool = False,
) -> dict[str, Any]:
    """Run a deterministic contiguous source-grouped shard of `split` and save JSON predictions."""
    t0 = time.time()
    csv_name = "Test.csv" if split == "test" else "Train.csv"
    with (data_dir / csv_name).open("r", encoding="utf-8-sig", newline="") as f:
        raw_rows = list(csv.DictReader(f))
    if target_ids is not None:
        raw_rows = [r for r in raw_rows if r["ID"] in target_ids]
    indexed_records: list[tuple[str, dict[str, Any]]] = [
        (
            r["ID"],
            {
                "domain": r["Domain"],
                "question": r["Question"],
                "context": r["Context"],
                "source_ids": json.loads(r["Source_IDs"]),
            },
        )
        for r in raw_rows
    ]
    indexed_records.sort(key=lambda x: (tuple(sorted(x[1]["source_ids"])), x[0]))
    if shard_start >= 0 and shard_end >= shard_start:
        shard = indexed_records[shard_start:shard_end]
    else:
        chunk_sz = (len(indexed_records) + num_shards - 1) // num_shards
        shard = indexed_records[shard_idx * chunk_sz : (shard_idx + 1) * chunk_sz]
    out_json.parent.mkdir(parents=True, exist_ok=True)
    if (
        _cuda_available()
        and min(max_gpus, torch.cuda.device_count()) >= 2
        and len(shard) >= 8
    ):
        n_w = min(max_gpus, torch.cuda.device_count())
        ctx = mp.get_context("spawn")
        procs = []
        sub_files = []
        sub_sz = (len(shard) + n_w - 1) // n_w
        for g in range(n_w):
            sub_s = shard[g * sub_sz : (g + 1) * sub_sz]
            if not sub_s:
                continue
            sf = out_json.parent / f"{out_json.stem}_gpu{g}.json"
            sub_files.append(sf)
            p = ctx.Process(
                target=_worker_run,
                args=(
                    g,
                    sub_s,
                    str(data_dir),
                    str(index_dir),
                    use_reranker,
                    batch_size,
                    str(sf),
                    0,
                    dual_audit,
                    ttc_mode,
                ),
            )
            p.start()
            procs.append(p)
        while any(p.is_alive() for p in procs):
            for p in procs:
                if not p.is_alive() and p.exitcode not in (None, 0):
                    bad = p.exitcode
                    for sib in procs:
                        if sib.is_alive():
                            sib.terminate()
                    raise RuntimeError(f"Shard GPU worker exited with code {bad}")
            time.sleep(2.0)
        merged_sub = []
        for sf in sub_files:
            merged_sub.extend(json.loads(sf.read_text("utf-8")))
        out_json.write_text(
            json.dumps(merged_sub, ensure_ascii=False), encoding="utf-8"
        )
    else:
        _worker_run(
            0,
            shard,
            str(data_dir),
            str(index_dir),
            use_reranker,
            batch_size,
            str(out_json),
            max(1, os.cpu_count() or 4) if not _cuda_available() else 0,
            dual_audit,
            ttc_mode,
        )
    return {
        "split": split,
        "shard_idx": shard_idx,
        "num_shards": num_shards,
        "questions_completed": len(shard),
        "elapsed_sec": round(time.time() - t0, 2),
    }


def merge_shards(
    data_dir: Path,
    shard_jsons: list[Path],
    output_md: Path,
    audit_log: Path,
    split: str = "test",
) -> dict[str, Any]:
    """Merge deterministic JSON shards into `Submission.md` + `call_audit_log.jsonl` and run full compliance audit."""
    csv_name = "Test.csv" if split == "test" else "Train.csv"
    with (data_dir / csv_name).open("r", encoding="utf-8-sig", newline="") as f:
        ordered_ids = [r["ID"] for r in csv.DictReader(f)]
    pred_by_id: dict[str, dict[str, Any]] = {}
    for sf in shard_jsons:
        for item in json.loads(sf.read_text("utf-8")):
            pred_by_id[item["id"]] = item
    output_md.parent.mkdir(parents=True, exist_ok=True)
    with output_md.open("w", encoding="utf-8", newline="\n") as f_md:
        f_md.write(render_submission_markdown(ordered_ids, pred_by_id))
    with audit_log.open("w", encoding="utf-8", newline="\n") as f:
        for qid in ordered_ids:
            it = pred_by_id[qid]
            f.write(
                json.dumps({"id": qid, "budget": it["budget"]}, ensure_ascii=False)
                + "\n"
            )
    code_check = verify_zero_hardcoding(Path(__file__).resolve().parent, data_dir)
    sub_check = verify_submission_and_budget(
        data_dir, output_md, audit_log, split=split
    )
    return {**code_check, **sub_check}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--index-dir", type=Path, required=True)
    ap.add_argument("--split", choices=["train", "test"], default="test")
    ap.add_argument("--output-md", type=Path, default=None)
    ap.add_argument("--audit-log", type=Path, default=None)
    ap.add_argument("--checkpoint-json", type=Path, default=None)
    ap.add_argument("--shard-idx", type=int, default=-1)
    ap.add_argument("--num-shards", type=int, default=0)
    ap.add_argument("--shard-start", type=int, default=-1)
    ap.add_argument("--shard-end", type=int, default=-1)
    ap.add_argument("--shard-out-json", type=Path, default=None)
    ap.add_argument("--no-reranker", action="store_true")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--max-gpus", type=int, default=2)
    ap.add_argument("--cpu-workers", type=int, default=1)
    ap.add_argument(
        "--dual-audit",
        choices=["auto", "off"],
        default=os.environ.get("URBANPULSE_DUAL_AUDIT", "auto"),
    )
    ap.add_argument(
        "--ttc-mode",
        action="store_true",
        default=os.environ.get("URBANPULSE_TTC_MODE", "0").strip().lower()
        in ("1", "true", "yes"),
    )
    args = ap.parse_args()

    if args.shard_idx >= 0 and args.num_shards > 0:
        assert args.shard_out_json is not None, (
            "--shard-out-json required with --shard-idx!"
        )
        done_ids: set[str] = set()
        if args.checkpoint_json and args.checkpoint_json.exists():
            done_ids = {
                x["id"] for x in json.loads(args.checkpoint_json.read_text("utf-8"))
            }
        csv_name = "Test.csv" if args.split == "test" else "Train.csv"
        with (args.data_dir / csv_name).open(
            "r", encoding="utf-8-sig", newline=""
        ) as f:
            pend_ids = {r["ID"] for r in csv.DictReader(f) if r["ID"] not in done_ids}
        res = run_shard(
            data_dir=args.data_dir,
            index_dir=args.index_dir,
            split=args.split,
            shard_idx=args.shard_idx,
            num_shards=args.num_shards,
            out_json=args.shard_out_json,
            use_reranker=not args.no_reranker,
            batch_size=args.batch_size,
            target_ids=pend_ids,
            max_gpus=args.max_gpus,
            shard_start=args.shard_start,
            shard_end=args.shard_end,
            dual_audit=args.dual_audit,
            ttc_mode=args.ttc_mode,
        )
        print("SHARD_COMPLETED_OK:", json.dumps(res, indent=2), flush=True)
        return

    assert args.output_md is not None and args.audit_log is not None
    run_split(
        data_dir=args.data_dir,
        index_dir=args.index_dir,
        split=args.split,
        output_md=args.output_md,
        audit_log=args.audit_log,
        use_reranker=not args.no_reranker,
        batch_size=args.batch_size,
        max_gpus=args.max_gpus,
        cpu_workers=args.cpu_workers,
        dual_audit=args.dual_audit,
        ttc_mode=args.ttc_mode,
    )


if __name__ == "__main__":
    main()

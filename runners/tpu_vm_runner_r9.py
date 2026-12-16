# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""96-vCPU Kaggle TPU v5e-8 VM Runner for UrbanPulse-3B R9 (8x Isolated Q8_0 llama-server Fleet).

Uses Kaggle's untouched 96-vCPU TPU VM host (`0.00s` GPU quota spent!) to serve `SmolLM3-3B-Q8_0.gguf`
across 8 dedicated `llama-server` processes (`ports 18090..18097`, each `-t 10 -np 4 -cb -c 32768`,
`URBANPULSE_LLAMA_CONCURRENCY="4"`, `32` concurrent Q8_0 slots total):
1. Runs Blind `Train.csv` (9 Questions) Fail-Fast CV Gate (`mean_cv >= 0.85`).
2. Runs Full `Test.csv` (600 Questions) across 8 spawned CPU workers mapped 1:1 to `URBANPULSE_LLAMA_URLS`
   with `--dual-audit auto`.
3. Runs `urbanpulse.verify_compliance` (`<=8` calls/Q, `<=9,000` tokens/Q, `0` UUID literals, UTF-8 LF).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from kaggle_cpu_shard_runner_r9 import (
    _install_cpu_dependencies,
    _locate_or_download_llama_server,
    _locate_or_download_q8_gguf,
    _prepare_data_and_repo,
    _wait_llama_ready,
)
from kaggle_runner_r9 import _write_and_gate_train_cv


def main() -> None:
    t_boot = time.time()
    n_servers = int(os.environ.get("R9_TPU_HOST_SERVERS", "8"))
    concurrency = int(os.environ.get("URBANPULSE_LLAMA_CONCURRENCY", "4") or "4")
    dual_audit = os.environ.get("URBANPULSE_DUAL_AUDIT", "auto").strip() or "auto"
    ttc_mode = os.environ.get("URBANPULSE_TTC_MODE", "0").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    base_port = int(os.environ.get("LLAMA_BASE_PORT", "18090"))
    smoke_train_only = os.environ.get("R9_TRAIN_GATE_ONLY", "0").strip() == "1"

    in_root = Path(os.environ.get("KAGGLE_INPUT_ROOT", "/kaggle/input"))
    out_dir = Path(os.environ.get("KAGGLE_WORKING_DIR", "/kaggle/working"))
    out_dir.mkdir(parents=True, exist_ok=True)
    work_data = Path("/tmp/urbanpulse_data")
    work_repo = Path("/tmp/urbanpulse_r9")

    _install_cpu_dependencies()
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from huggingface_hub import snapshot_download; snapshot_download('BAAI/bge-reranker-v2-m3')",
        ],
        check=True,
    )
    _prepare_data_and_repo(in_root, work_data, work_repo)

    llama_bin = _locate_or_download_llama_server(in_root, Path("/tmp/llama_bin"))
    gguf_path = _locate_or_download_q8_gguf(in_root, Path("/tmp/models"))

    total_vcpus = max(8, os.cpu_count() or 96)
    threads_per_srv = max(2, min(12, (total_vcpus - 8) // max(1, n_servers)))
    ctx_total = 8192 * max(1, concurrency)

    procs: list[subprocess.Popen[Any]] = []
    logs: list[Any] = []
    urls: list[str] = []
    srv_env = os.environ.copy()
    srv_env["LD_LIBRARY_PATH"] = (
        f"{llama_bin.parent}:{srv_env.get('LD_LIBRARY_PATH', '')}"
    )

    try:
        for idx in range(n_servers):
            port = base_port + idx
            url = f"http://127.0.0.1:{port}"
            urls.append(url)
            lf = (out_dir / f"llama_tpu_srv_{idx}.log").open("w", encoding="utf-8")
            logs.append(lf)
            cmd_s = [
                str(llama_bin),
                "-m",
                str(gguf_path),
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "-t",
                str(threads_per_srv),
                "-np",
                str(concurrency),
                "-cb",
                "-c",
                str(ctx_total),
            ]
            procs.append(
                subprocess.Popen(
                    cmd_s, stdout=lf, stderr=subprocess.STDOUT, env=srv_env
                )
            )

        for url, p in zip(urls, procs):
            _wait_llama_ready(url, p, timeout_s=240)
        print(
            f"All {n_servers} Q8_0 llama-server instances healthy ({threads_per_srv} threads x {concurrency} slots each)!",
            flush=True,
        )

        pipe_env = os.environ.copy()
        pipe_env["URBANPULSE_LLAMA_URL"] = urls[0]
        pipe_env["URBANPULSE_LLAMA_URLS"] = ",".join(urls)
        pipe_env["URBANPULSE_LLAMA_CONCURRENCY"] = str(concurrency)
        pipe_env["URBANPULSE_LLAMA_HTTP_TIMEOUT"] = str(
            os.environ.get("URBANPULSE_LLAMA_HTTP_TIMEOUT", "1800") or "1800"
        )
        pipe_env["URBANPULSE_DUAL_AUDIT"] = dual_audit
        if ttc_mode:
            pipe_env["URBANPULSE_TTC_MODE"] = "1"
        pipe_env["TOKENIZERS_PARALLELISM"] = "false"
        pipe_env["PYTHONUTF8"] = "1"

        train_md = out_dir / "Train_R9_BlindCV.md"
        train_log = out_dir / "train_call_audit_log.jsonl"
        t_tr0 = time.time()
        subprocess.run(
            [
                sys.executable,
                str(work_repo / "run_pipeline.py"),
                "--data-dir",
                str(work_data),
                "--index-dir",
                str(work_repo / "prebuilt_index"),
                "--split",
                "train",
                "--output-md",
                str(train_md),
                "--audit-log",
                str(train_log),
                "--batch-size",
                str(concurrency),
                "--cpu-workers",
                "1",
                "--dual-audit",
                dual_audit,
            ]
            + (["--ttc-mode"] if ttc_mode else []),
            cwd=str(work_repo),
            env=pipe_env,
            check=True,
        )
        train_sec = round(time.time() - t_tr0, 2)
        cv_gate = _write_and_gate_train_cv(work_data, train_md, out_dir)
        if smoke_train_only:
            print("R9_TRAIN_GATE_ONLY=1 complete:", json.dumps(cv_gate), flush=True)
            return

        test_md = out_dir / "Submission_GenAI_R9.md"
        test_log = out_dir / "call_audit_log.jsonl"
        t_te0 = time.time()
        subprocess.run(
            [
                sys.executable,
                str(work_repo / "run_pipeline.py"),
                "--data-dir",
                str(work_data),
                "--index-dir",
                str(work_repo / "prebuilt_index"),
                "--split",
                "test",
                "--output-md",
                str(test_md),
                "--audit-log",
                str(test_log),
                "--batch-size",
                str(concurrency),
                "--cpu-workers",
                str(n_servers),
                "--dual-audit",
                dual_audit,
            ]
            + (["--ttc-mode"] if ttc_mode else []),
            cwd=str(work_repo),
            env=pipe_env,
            check=True,
        )
        test_sec = round(time.time() - t_te0, 2)

        raw_bytes = test_md.read_bytes()
        assert not raw_bytes.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM prohibited!"
        assert b"\r\n" not in raw_bytes, "CRLF prohibited!"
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

        ag_sha = hashlib.sha256(
            (work_repo / "urbanpulse" / "agent.py").read_bytes()
        ).hexdigest()[:16]
        summary = {
            "status": "OK",
            "version": "3.4.0-r9.4-tpu-vm-96vcpu",
            "agent_sha16": ag_sha,
            "gguf_file": gguf_path.name,
            "n_servers": n_servers,
            "threads_per_server": threads_per_srv,
            "llama_concurrency": concurrency,
            "dual_audit": dual_audit,
            "train_cv_gate": cv_gate,
            "train_wall_sec": train_sec,
            "test_wall_sec": test_sec,
            "total_wall_sec": round(time.time() - t_boot, 2),
            "submission_file": str(test_md),
            "submission_bytes": len(raw_bytes),
        }
        (out_dir / "r9_tpu_vm_run_summary.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8"
        )
        print("R9_TPU_VM_RUN_COMPLETE:", json.dumps(summary, indent=2), flush=True)
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=10)
            except Exception:
                p.kill()
        for lf in logs:
            lf.close()


if __name__ == "__main__":
    main()

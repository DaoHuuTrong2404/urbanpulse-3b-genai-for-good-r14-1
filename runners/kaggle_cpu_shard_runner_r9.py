# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Lossless Q8_0 / Configurable-Quant 2-Slot Kaggle CPU Shard Runner for UrbanPulse-3B R9.5b.

Upgrades over R9.0:
1. Serves verified HuggingFace GGUFs via `URBANPULSE_GGUF_QUANT` (`Q8_0` default: `SmolLM3-Q8_0.gguf` /
   `HuggingFaceTB_SmolLM3-3B-Q8_0.gguf`, plus `Q6_K`, `Q5_K_M`, `Q4_K_M`).
2. Tunes 2-core (4-vCPU) Kaggle CPU defaults to `-np 2 -cb -c 16384`, `URBANPULSE_LLAMA_CONCURRENCY="2"`,
   `URBANPULSE_DUAL_AUDIT="off"`, and `URBANPULSE_LLAMA_HTTP_TIMEOUT="1800"` (eliminating 600s socket cancels).
3. Supports incremental `.partial.json` checkpoints and 100% multiprocess-safe `if __name__ == "__main__": main()`
   execution with zero top-level `torch` imports.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

GGUF_QUANT_REPOS: dict[str, tuple[tuple[str, str], ...]] = {
    "Q8_0": (
        ("ggml-org/SmolLM3-3B-GGUF", "SmolLM3-Q8_0.gguf"),
        (
            "bartowski/HuggingFaceTB_SmolLM3-3B-GGUF",
            "HuggingFaceTB_SmolLM3-3B-Q8_0.gguf",
        ),
    ),
    "Q6_K": (
        (
            "bartowski/HuggingFaceTB_SmolLM3-3B-GGUF",
            "HuggingFaceTB_SmolLM3-3B-Q6_K.gguf",
        ),
    ),
    "Q5_K_M": (
        (
            "bartowski/HuggingFaceTB_SmolLM3-3B-GGUF",
            "HuggingFaceTB_SmolLM3-3B-Q5_K_M.gguf",
        ),
    ),
    "Q4_K_M": (
        ("ggml-org/SmolLM3-3B-GGUF", "SmolLM3-Q4_K_M.gguf"),
        (
            "bartowski/HuggingFaceTB_SmolLM3-3B-GGUF",
            "HuggingFaceTB_SmolLM3-3B-Q4_K_M.gguf",
        ),
    ),
}
DEFAULT_GGUF_REPOS = GGUF_QUANT_REPOS["Q8_0"]
LLAMA_CPP_RELEASE_API = (
    "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"
)


def _install_cpu_dependencies() -> None:
    t0 = time.time()
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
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
    print(f"CPU dependencies installed in {time.time() - t0:.1f}s", flush=True)


def _locate_or_download_llama_server(in_root: Path, bin_dir: Path) -> Path:
    for cand in sorted(in_root.rglob("llama-server")):
        if cand.is_file():
            os.chmod(cand, 0o755)
            return cand
    bin_dir.mkdir(parents=True, exist_ok=True)
    local_bin = bin_dir / "llama-server"
    if local_bin.exists():
        os.chmod(local_bin, 0o755)
        return local_bin

    req = urllib.request.Request(
        LLAMA_CPP_RELEASE_API, headers={"User-Agent": "urbanpulse-r9"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        rel = json.loads(resp.read().decode("utf-8"))
    asset_url = ""
    asset_name = ""
    for a in rel.get("assets") or []:
        nm = str(a.get("name") or "")
        if "ubuntu-x64" in nm and (nm.endswith(".zip") or nm.endswith(".tar.gz")):
            asset_url = str(a["browser_download_url"])
            asset_name = nm
            break
    if not asset_url:
        raise RuntimeError("Could not find ubuntu-x64 llama-server release asset!")
    arc_path = bin_dir / asset_name
    urllib.request.urlretrieve(asset_url, arc_path)
    if asset_name.endswith(".zip"):
        with zipfile.ZipFile(arc_path) as zf:
            zf.extractall(bin_dir)
    else:
        with tarfile.open(arc_path, "r:gz") as tf:
            tf.extractall(bin_dir)
    for cand in sorted(bin_dir.rglob("llama-server")):
        if cand.is_file():
            os.chmod(cand, 0o755)
            return cand
    raise FileNotFoundError(
        f"llama-server binary not found after extracting {arc_path}"
    )


def _locate_or_download_gguf(
    in_root: Path, model_dir: Path, quant: str | None = None
) -> Path:
    q_key = (
        (quant or os.environ.get("URBANPULSE_GGUF_QUANT", "Q8_0") or "Q8_0")
        .strip()
        .upper()
    )
    if q_key not in GGUF_QUANT_REPOS:
        raise ValueError(
            f"Unsupported URBANPULSE_GGUF_QUANT={q_key!r}; expected one of {sorted(GGUF_QUANT_REPOS)}"
        )
    for cand in sorted(in_root.rglob(f"*SmolLM3*{q_key}*.gguf")):
        if cand.is_file():
            return cand
    model_dir.mkdir(parents=True, exist_ok=True)
    from huggingface_hub import hf_hub_download

    env_repo = os.environ.get("SMOLLM3_GGUF_REPO", "").strip()
    env_file = os.environ.get("SMOLLM3_GGUF_FILE", "").strip()
    base_repos = list(GGUF_QUANT_REPOS[q_key])
    candidates = (
        [(env_repo, env_file)] + base_repos if (env_repo and env_file) else base_repos
    )
    last_err: Exception | None = None
    for repo_id, fname in candidates:
        try:
            p = Path(
                hf_hub_download(
                    repo_id=repo_id, filename=fname, local_dir=str(model_dir)
                )
            )
            print(
                f"Ready {q_key} GGUF: {p} ({p.stat().st_size / 1e9:.2f} GB)",
                flush=True,
            )
            return p
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Failed to download SmolLM3-3B {q_key} GGUF: {last_err}")


def _locate_or_download_q8_gguf(in_root: Path, model_dir: Path) -> Path:
    return _locate_or_download_gguf(in_root, model_dir)


def _wait_llama_ready(
    url: str, proc: subprocess.Popen[Any], timeout_s: int = 180
) -> None:
    t0 = time.time()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    while time.time() - t0 < timeout_s:
        if proc.poll() is not None:
            raise RuntimeError(f"llama-server exited early with code {proc.returncode}")
        try:
            with opener.open(f"{url.rstrip('/')}/health", timeout=5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(1.5)
    raise TimeoutError(
        f"llama-server at {url} did not become healthy within {timeout_s}s"
    )


def _prepare_data_and_repo(in_root: Path, work_data: Path, work_repo: Path) -> None:
    ds_dir = next(iter(sorted(in_root.rglob("SourceManifest.csv")))).parent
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
        if (ds_dir / fn).exists():
            shutil.copy2(ds_dir / fn, work_data / fn)
    sm_zip = ds_dir / "SourceMaterials.zip"
    if sm_zip.exists():
        with zipfile.ZipFile(sm_zip) as zf:
            zf.extractall(work_data)
    else:
        src_found = next(
            (
                c
                for c in (ds_dir / "SourceMaterials" / "sources", ds_dir / "sources")
                if c.is_dir()
            ),
            None,
        )
        if src_found is None:
            raise FileNotFoundError(f"Missing sources/ inside {ds_dir}")
        os.symlink(src_found, work_data / "sources")

    hits_r9 = sorted(in_root.rglob("urbanpulse_r9_pkg.zip"))
    if hits_r9:
        with zipfile.ZipFile(hits_r9[0]) as zf:
            zf.extractall(work_repo)
    else:
        cj = next(
            c
            for c in sorted(in_root.rglob("chunks.json"))
            if (c.parent.parent / "urbanpulse" / "generic_modality_engine.py").exists()
        )
        shutil.copytree(cj.parent.parent, work_repo, dirs_exist_ok=True)


def main() -> None:
    t0 = time.time()
    shard_idx = int(os.environ.get("SHARD_IDX", "0"))
    num_shards = int(os.environ.get("NUM_SHARDS", "5"))
    shard_start = int(os.environ.get("SHARD_START", "-1"))
    shard_end = int(os.environ.get("SHARD_END", "-1"))
    concurrency = int(os.environ.get("URBANPULSE_LLAMA_CONCURRENCY", "2") or "2")
    dual_audit = os.environ.get("URBANPULSE_DUAL_AUDIT", "off").strip() or "off"
    ttc_mode = os.environ.get("URBANPULSE_TTC_MODE", "0").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    http_timeout = int(
        os.environ.get("URBANPULSE_LLAMA_HTTP_TIMEOUT", "1800") or "1800"
    )
    gguf_quant = (
        (os.environ.get("URBANPULSE_GGUF_QUANT", "Q8_0") or "Q8_0").strip().upper()
    )
    use_no_reranker = os.environ.get("URBANPULSE_NO_RERANKER", "0").strip() == "1"
    port = int(os.environ.get("LLAMA_PORT", "18090"))

    in_root = Path(os.environ.get("KAGGLE_INPUT_ROOT", "/kaggle/input"))
    out_dir = Path(os.environ.get("KAGGLE_WORKING_DIR", "/kaggle/working"))
    out_dir.mkdir(parents=True, exist_ok=True)
    work_data = Path("/tmp/urbanpulse_data")
    work_repo = Path("/tmp/urbanpulse_r9")

    _install_cpu_dependencies()
    _prepare_data_and_repo(in_root, work_data, work_repo)

    llama_bin = _locate_or_download_llama_server(in_root, Path("/tmp/llama_bin"))
    gguf_path = _locate_or_download_gguf(in_root, Path("/tmp/models"), quant=gguf_quant)
    threads = max(2, os.cpu_count() or 4)
    ctx_total = 8192 * max(1, concurrency)

    srv_log = (out_dir / f"llama_server_s{shard_idx}.log").open("w", encoding="utf-8")
    srv_cmd = [
        str(llama_bin),
        "-m",
        str(gguf_path),
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "-t",
        str(threads),
        "-np",
        str(concurrency),
        "-cb",
        "-c",
        str(ctx_total),
    ]
    srv_env = os.environ.copy()
    srv_env["LD_LIBRARY_PATH"] = (
        f"{llama_bin.parent}:{srv_env.get('LD_LIBRARY_PATH', '')}"
    )
    print(f"Starting Q8_0 llama-server: {' '.join(srv_cmd)}", flush=True)
    srv_proc = subprocess.Popen(
        srv_cmd, stdout=srv_log, stderr=subprocess.STDOUT, env=srv_env
    )
    try:
        server_url = f"http://127.0.0.1:{port}"
        _wait_llama_ready(server_url, srv_proc, timeout_s=180)
        ag_sha = hashlib.sha256(
            (work_repo / "urbanpulse" / "agent.py").read_bytes()
        ).hexdigest()[:16]

        shard_json = out_dir / f"r9_shard_{shard_idx}_of_{num_shards}.json"
        env = os.environ.copy()
        env["URBANPULSE_LLAMA_URL"] = server_url
        env["URBANPULSE_LLAMA_CONCURRENCY"] = str(concurrency)
        env["URBANPULSE_LLAMA_HTTP_TIMEOUT"] = str(http_timeout)
        env["URBANPULSE_GGUF_QUANT"] = gguf_quant
        env["URBANPULSE_DUAL_AUDIT"] = dual_audit
        if ttc_mode:
            env["URBANPULSE_TTC_MODE"] = "1"
        env["TOKENIZERS_PARALLELISM"] = "false"
        env["PYTHONUTF8"] = "1"

        cmd = [
            sys.executable,
            str(work_repo / "run_pipeline.py"),
            "--data-dir",
            str(work_data),
            "--index-dir",
            str(work_repo / "prebuilt_index"),
            "--split",
            "test",
            "--shard-idx",
            str(shard_idx),
            "--num-shards",
            str(num_shards),
            "--shard-start",
            str(shard_start),
            "--shard-end",
            str(shard_end),
            "--shard-out-json",
            str(shard_json),
            "--batch-size",
            str(concurrency),
            "--dual-audit",
            dual_audit,
        ]
        if use_no_reranker:
            cmd.append("--no-reranker")
        if ttc_mode:
            cmd.append("--ttc-mode")
        subprocess.run(cmd, cwd=str(work_repo), env=env, check=True)

        summary = {
            "status": "OK",
            "version": "3.6.0-r9.6-cpu",
            "ttc_mode": ttc_mode,
            "agent_sha16": ag_sha,
            "gguf_quant": gguf_quant,
            "gguf_file": gguf_path.name,
            "llama_concurrency": concurrency,
            "llama_http_timeout": http_timeout,
            "ctx_total": ctx_total,
            "dual_audit": dual_audit,
            "shard_idx": shard_idx,
            "num_shards": num_shards,
            "shard_json": str(shard_json),
            "elapsed_sec": round(time.time() - t0, 2),
        }
        (out_dir / f"r9_cpu_shard_{shard_idx}_summary.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8"
        )
        print("R9_CPU_SHARD_COMPLETE:", json.dumps(summary, indent=2), flush=True)
    finally:
        srv_proc.terminate()
        try:
            srv_proc.wait(timeout=10)
        except Exception:
            srv_proc.kill()
        srv_log.close()


if __name__ == "__main__":
    main()

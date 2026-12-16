#!/usr/bin/env bash
# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
# End-to-end reproduction script for Zindi submission 94iFzufZ
# (UrbanPulse-3B v4.4.1-r14.1 --ttc-mode via llama.cpp llama-server Q8_0 GGUF).

set -euo pipefail

DATA_DIR="${1:-${GENAI_DATA_DIR:-./data}}"
INDEX_DIR="${INDEX_DIR:-./prebuilt_index}"
OUT_DIR="${OUT_DIR:-./outputs_r14_1}"
LLAMA_BIN="${LLAMA_BIN:-llama-server}"
LLAMA_PORT="${LLAMA_PORT:-18090}"
CONCURRENCY="${URBANPULSE_LLAMA_CONCURRENCY:-4}"
THREADS="${LLAMA_THREADS:-$(nproc 2>/dev/null || echo 8)}"
GGUF_PATH="${GGUF_PATH:-./models/SmolLM3-Q8_0.gguf}"
REBUILD_INDEX="${REBUILD_INDEX:-0}"

mkdir -p "${OUT_DIR}" "$(dirname "${GGUF_PATH}")"

if [[ ! -d "${DATA_DIR}" ]]; then
  echo "ERROR: DATA_DIR not found: ${DATA_DIR}" >&2
  echo "Usage: $0 /path/to/GenAI-for-Good-Challenge" >&2
  exit 1
fi

if [[ ! -f "${GGUF_PATH}" ]]; then
  echo "[1/5] Downloading HuggingFaceTB/SmolLM3-3B Q8_0 GGUF -> ${GGUF_PATH}"
  python -c "
from pathlib import Path
from huggingface_hub import hf_hub_download
dst = Path('${GGUF_PATH}')
p = Path(hf_hub_download('ggml-org/SmolLM3-3B-GGUF', 'SmolLM3-Q8_0.gguf', local_dir=str(dst.parent)))
if p != dst and not dst.exists():
    p.replace(dst)
print('Downloaded GGUF:', dst)
"
fi

if [[ "${REBUILD_INDEX}" == "1" || ! -f "${INDEX_DIR}/chunks.json" ]]; then
  echo "[2/5] Rebuilding deterministic source & OCR index into ${INDEX_DIR}"
  python regenerate_ocr_index.py --data-dir "${DATA_DIR}" --index-dir "${INDEX_DIR}" --full
else
  echo "[2/5] Using verified prebuilt index at ${INDEX_DIR} (set REBUILD_INDEX=1 to rebuild)"
fi

CTX_TOTAL=$((8192 * CONCURRENCY))
echo "[3/5] Starting llama-server (port=${LLAMA_PORT}, np=${CONCURRENCY}, c=${CTX_TOTAL}, threads=${THREADS})"
"${LLAMA_BIN}" \
  -m "${GGUF_PATH}" \
  --host 127.0.0.1 \
  --port "${LLAMA_PORT}" \
  -t "${THREADS}" \
  -np "${CONCURRENCY}" \
  -cb \
  -c "${CTX_TOTAL}" \
  --seed 42 \
  >"${OUT_DIR}/llama_server.log" 2>&1 &
SRV_PID=$!
trap 'kill "${SRV_PID}" 2>/dev/null || true' EXIT

for _ in $(seq 1 90); do
  if curl -fsS "http://127.0.0.1:${LLAMA_PORT}/health" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done
curl -fsS "http://127.0.0.1:${LLAMA_PORT}/health" >/dev/null

export URBANPULSE_LLAMA_URL="http://127.0.0.1:${LLAMA_PORT}"
export URBANPULSE_LLAMA_CONCURRENCY="${CONCURRENCY}"
export URBANPULSE_LLAMA_HTTP_TIMEOUT="${URBANPULSE_LLAMA_HTTP_TIMEOUT:-1800}"
export TOKENIZERS_PARALLELISM=false
export PYTHONUTF8=1

echo "[4/5] Running Train.csv Blind CV sanity check (--ttc-mode)"
python run_pipeline.py \
  --data-dir "${DATA_DIR}" \
  --index-dir "${INDEX_DIR}" \
  --split train \
  --output-md "${OUT_DIR}/Train_R14_1_BlindCV.md" \
  --audit-log "${OUT_DIR}/train_call_audit_log.jsonl" \
  --batch-size "${CONCURRENCY}" \
  --dual-audit auto \
  --ttc-mode

python -m urbanpulse.verify_compliance \
  --code-dir . \
  --data-dir "${DATA_DIR}" \
  --submission-md "${OUT_DIR}/Train_R14_1_BlindCV.md" \
  --audit-log "${OUT_DIR}/train_call_audit_log.jsonl" \
  --split train

echo "[5/5] Running full 600-question Test.csv inference (--ttc-mode --dual-audit auto)"
python run_pipeline.py \
  --data-dir "${DATA_DIR}" \
  --index-dir "${INDEX_DIR}" \
  --split test \
  --output-md "${OUT_DIR}/Submission_GenAI_R14_1_ttc_staged.md" \
  --audit-log "${OUT_DIR}/call_audit_log.jsonl" \
  --batch-size "${CONCURRENCY}" \
  --dual-audit auto \
  --ttc-mode

python -m urbanpulse.verify_compliance \
  --code-dir . \
  --data-dir "${DATA_DIR}" \
  --submission-md "${OUT_DIR}/Submission_GenAI_R14_1_ttc_staged.md" \
  --audit-log "${OUT_DIR}/call_audit_log.jsonl" \
  --split test

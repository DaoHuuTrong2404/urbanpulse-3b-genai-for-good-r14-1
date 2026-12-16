#!/usr/bin/env bash
# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
# GPU FP16/BF16 reproduction script for UrbanPulse-3B v4.4.1-r14.1 --ttc-mode.

set -euo pipefail

DATA_DIR="${1:-${GENAI_DATA_DIR:-./data}}"
INDEX_DIR="${INDEX_DIR:-./prebuilt_index}"
OUT_DIR="${OUT_DIR:-./outputs_r14_1_gpu}"
MAX_GPUS="${MAX_GPUS:-2}"
BATCH_SIZE="${BATCH_SIZE:-8}"
REBUILD_INDEX="${REBUILD_INDEX:-0}"

mkdir -p "${OUT_DIR}"

if [[ ! -d "${DATA_DIR}" ]]; then
  echo "ERROR: DATA_DIR not found: ${DATA_DIR}" >&2
  echo "Usage: $0 /path/to/GenAI-for-Good-Challenge" >&2
  exit 1
fi

export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"
export TOKENIZERS_PARALLELISM=false
export PYTHONUTF8=1

if [[ "${REBUILD_INDEX}" == "1" || ! -f "${INDEX_DIR}/chunks.json" ]]; then
  echo "[1/4] Rebuilding deterministic source & OCR index into ${INDEX_DIR}"
  python regenerate_ocr_index.py --data-dir "${DATA_DIR}" --index-dir "${INDEX_DIR}" --full
else
  echo "[1/4] Using verified prebuilt index at ${INDEX_DIR} (set REBUILD_INDEX=1 to rebuild)"
fi

echo "[2/4] Pre-caching HuggingFace checkpoints (SmolLM3-3B + bge-reranker-v2-m3)"
python -c "
from huggingface_hub import snapshot_download
snapshot_download('HuggingFaceTB/SmolLM3-3B')
snapshot_download('BAAI/bge-reranker-v2-m3')
"

echo "[3/4] Running Train.csv Blind CV sanity check (--ttc-mode)"
python run_pipeline.py \
  --data-dir "${DATA_DIR}" \
  --index-dir "${INDEX_DIR}" \
  --split train \
  --output-md "${OUT_DIR}/Train_R14_1_BlindCV.md" \
  --audit-log "${OUT_DIR}/train_call_audit_log.jsonl" \
  --batch-size "${BATCH_SIZE}" \
  --max-gpus 1 \
  --dual-audit auto \
  --ttc-mode

python -m urbanpulse.verify_compliance \
  --code-dir . \
  --data-dir "${DATA_DIR}" \
  --submission-md "${OUT_DIR}/Train_R14_1_BlindCV.md" \
  --audit-log "${OUT_DIR}/train_call_audit_log.jsonl" \
  --split train

echo "[4/4] Running full 600-question Test.csv inference (--ttc-mode --dual-audit auto)"
python run_pipeline.py \
  --data-dir "${DATA_DIR}" \
  --index-dir "${INDEX_DIR}" \
  --split test \
  --output-md "${OUT_DIR}/Submission_GenAI_R14_1_ttc_staged.md" \
  --audit-log "${OUT_DIR}/call_audit_log.jsonl" \
  --batch-size "${BATCH_SIZE}" \
  --max-gpus "${MAX_GPUS}" \
  --dual-audit auto \
  --ttc-mode

python -m urbanpulse.verify_compliance \
  --code-dir . \
  --data-dir "${DATA_DIR}" \
  --submission-md "${OUT_DIR}/Submission_GenAI_R14_1_ttc_staged.md" \
  --audit-log "${OUT_DIR}/call_audit_log.jsonl" \
  --split test

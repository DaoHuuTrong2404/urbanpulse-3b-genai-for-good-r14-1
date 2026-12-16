# UrbanPulse-3B (`v4.4.1-r14.1 --ttc-mode`) — Code Review Package for Submission `94iFzufZ`

Official open-source (`Apache-2.0`) Phase 1 Technical Assessment solution for the **IEEE Humanitarian Technologies × UNDP GenAI for Good Challenge: Cities Edition** (Zindi submission ID **`94iFzufZ`**, Private Leaderboard **`#120`**, Public Leaderboard **`0.671030092`**, `Submission_GenAI_R14_1_ttc_staged.md`, `510,509` bytes, `SHA-256 = 722b4fc74de426fd61946e66e9826fe45afd0d5e795f12b2d54c14d88e9786b3`).

For full technical documentation covering all nine sections required by the Zindi Documentation Guidelines, see [DOCUMENTATION.md](./DOCUMENTATION.md).

---

## 1. Model, Parameter & Licence Declarations (`#35849` & `#35998` Compliant)

| Component | Role | HuggingFace / Package Checkpoint | Total Parameters | Licence | Generative? |
|---|---|---|---:|---|---|
| **Single Generative Model** | Program-aided Python analyst (`/no_think` & `/think`), grounded synthesis, dual audit & rubric verification | `HuggingFaceTB/SmolLM3-3B` | **`3,075,098,624`** (`3.08B`, within `#35849` `<= 3.2B` 3B class) | **Apache-2.0** | **Yes (1 / 1 allowed)** |
| **Cross-Encoder Reranker** | Non-generative chunk & schema relevance scoring (scalar logits only; unloaded before LLM inference) | `BAAI/bge-reranker-v2-m3` | `567,755,777` | **Apache-2.0** | No (relevance scoring only, `#35849` #2) |
| **Non-Generative Map/Figure OCR** | Offline tiled OCR & legend extraction for scanned `.jpg` maps and visual `.pdf` pages | `rapidocr-onnxruntime` (`PP-OCRv4` ONNX) | `~12,000,000` | **Apache-2.0** | No (deterministic OCR tool, `#35849` #4 & `#35998` #2) |
| **Lexical Retriever** | Non-generative BM25Plus scoring over source chunks | `SimpleBM25Plus` | `0` | **Apache-2.0** | No |

### Strict Competition Compliance Summary
- **No Fine-Tuning & No External Datasets:** Zero fine-tuning, LoRA weights, synthetic training sets, or external datasets are used. All facts, computations, and citations derive strictly from the official Zindi competition files (`Train.csv`, `Test.csv`, `SourceManifest.csv`, and `SourceMaterials/`).
- **Per-Question Compute Ceilings Enforced in Code:** `urbanpulse/verify_compliance.py` enforces `calls_used <= 12 <= 15` and `generated_tokens <= 10,800 <= 12,000` in `--ttc-mode` (`calls_used <= 8` and `generated_tokens <= 9,000` in baseline mode). On `94iFzufZ` across all 600 test questions (`reference_outputs/call_audit_log.jsonl`), `calls_used` spans `min=2 / avg=5.84 / max=10` and `generated_tokens` spans `min=544 / avg=1,965.7 / max=5,295`.
- **Zero Test-ID Leakage / Zero Hardcoding:** Question `ID` and `Case_ID` values are stripped before `UrbanPulseAgent.answer_items(...)`, and `verify_zero_hardcoding(...)` verifies **`0`** prohibited question UUIDs across all scanned `.py` files (`1,579` verified evidence bullets across all 600 test answers).

---

## 2. Repository Layout

```text
urbanpulse-3b-r14-1/
├── LICENSE                         # Apache-2.0 license
├── README.md                       # Quickstart & compliance summary (this file)
├── DOCUMENTATION.md                # Full 9-section Zindi documentation
├── requirements.txt                # Pinned Python dependencies
├── regenerate_ocr_index.py         # Deterministic 9-modality indexer & OCR builder
├── run_pipeline.py                 # End-to-end Train/Test & sharded inference entrypoint
├── urbanpulse/
│   ├── __init__.py                 # Version 4.4.1 & parameter/budget constants
│   ├── agent.py                    # Core multi-stage agent & HF / llama.cpp backends
│   ├── sandbox.py                  # Isolated Python execution sandbox & queryable workspace
│   ├── auto_evidence.py            # Query-focused evidence brief builder & distiller
│   ├── citation_verifier.py        # Grounded SID/locator/faithfulness verifier
│   ├── indexer.py                  # Source manifest loader & chunking engine
│   ├── readers.py                  # CSV, Excel/ODS, PDF, XML, DOCX, HTML readers
│   ├── retriever.py                # BM25Plus + BAAI/bge-reranker-v2-m3 hybrid retriever
│   ├── ocr_maps.py                 # RapidOCR tiled map/figure text extractor
│   ├── spatial_3d.py               # GeoJSON/GPKG, raster, LiDAR LAZ, IFC/BIM, 3D helpers
│   ├── deep_extractors.py          # Deep tabular/relational/document extractors
│   ├── domain_calculators.py       # Domain calculators across transit, energy, greenery
│   ├── generic_modality_engine.py  # Schema-driven zero-UUID cross-modal analyzers
│   ├── r95_generic_analyzers.py    # Schema precision analyzers (R9.5)
│   ├── r96_generic_analyzers.py    # Schema precision analyzers (R9.6)
│   ├── r96_wave2_analyzers.py      # Multi-table, geometry, & metadata analyzers (R9.6w2)
│   ├── r10_final_analyzers.py      # TTC & brief-adherence locks (R10)
│   ├── r11_final_analyzers.py      # Entity-scope & consistency analyzers (R11)
│   ├── r12_final_analyzers.py      # Multi-document reconciliation analyzers (R12)
│   ├── r13_final_analyzers.py      # Temporal, CRS & OCR precision analyzers (R13)
│   ├── r14_final_analyzers.py      # R14 systematic schema & polarity analyzers
│   └── verify_compliance.py        # Zero-UUID, format & token-budget auditor
├── prebuilt_index/                 # Deterministic prebuilt text/OCR/cache index (188 sources, 2,231 chunks)
├── runners/                        # Cloud CPU shard, TPU-VM CPU, and GPU shard runners
├── scripts/                        # End-to-end Linux reproduction scripts (llama.cpp & GPU)
├── tests/test_r9_suite.py          # 64-test verification & compliance suite
└── reference_outputs/              # Exact 94iFzufZ submission, audit logs & verification receipts
```

---

## 3. Reproducing Submission `94iFzufZ` End-to-End

### Environment Requirements
- **Tested OS:** Ubuntu 22.04 / 24.04 LTS (`x86_64`, Python 3.11 or 3.12)
- **Execution Mode Used for `94iFzufZ`:** Linux `x86_64` CPU cloud shards running `llama.cpp` `llama-server` (`ggml-org/SmolLM3-3B-GGUF` `SmolLM3-Q8_0.gguf`, `-np 4 -cb -c 32768 --seed 42`) with `--ttc-mode --dual-audit auto` (`205.8 min` sharded wall-clock runtime across 600 questions).
- **Alternative Native GPU Execution:** `1× RTX 4090` (24 GB VRAM) or `2× NVIDIA Tesla T4` / `L4` running `HuggingFaceTB/SmolLM3-3B` in `FP16`/`BF16` directly via `transformers`.

### Setup & Reproduction Steps

```bash
# 1. Install dependencies
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Place Zindi competition files under ./data (Train.csv, Test.csv, SourceManifest.csv, SourceMaterials/)
#    or export GENAI_DATA_DIR=/path/to/GenAI-for-Good-Challenge

# 3. (Optional) Rebuild prebuilt_index/ deterministically from raw SourceMaterials (takes ~12.1 min)
python regenerate_ocr_index.py --data-dir ./data --index-dir ./prebuilt_index --full

# 4a. Reproduce via llama.cpp llama-server Q8_0 (exact backend used for 94iFzufZ)
bash scripts/reproduce_r14_1_llamacpp.sh ./data

# 4b. OR reproduce directly on 1x/2x NVIDIA GPU (FP16/BF16)
bash scripts/reproduce_r14_1_gpu.sh ./data
```

### Compliance & Test Verification

```bash
# Verify 94iFzufZ reference artifacts against Zindi competition data (zero UUIDs, 600 Qs, token/call budgets)
python -m urbanpulse.verify_compliance \
  --code-dir . \
  --data-dir ./data \
  --submission-md ./reference_outputs/Submission_GenAI_R14_1_ttc_staged.md \
  --audit-log ./reference_outputs/call_audit_log.jsonl \
  --split test

# Run automated verification suite (with competition data mounted)
GENAI_DATA_DIR=./data pytest -q tests/test_r9_suite.py
```

---

## 4. Key Verified Metrics (`94iFzufZ`, `UrbanPulse-3B v4.4.1-r14.1 --ttc-mode`)

- **Zindi Public Leaderboard Score:** `0.671030092` (Submission `94iFzufZ`, uploaded `2026-12-12T06:59:46.975Z`)
- **Zindi Private Leaderboard Rank:** **`#120`** (Cities Edition Phase 1 Technical Assessment)
- **Train Split (9-Question Blind CV):** `0.9861` (`Train_R9_BlindCV_ttc.md`, all 9/9 answer accuracy `1.0`)
- **Gate-B Deterministic Multi-Modality Quantitative Coverage (Unseen-60):** `53/54` (`98.15%`) all-derived-numbers question coverage; `288/289` (`99.65%`) individual derived number recall across all 9 modalities
- **600-Question Test Output Integrity (`verify_compliance.py`):** `600/600` questions, `1,579` verified source-scoped evidence bullets, `0` think-tag leaks, `0` prohibited UUID hits across all `.py` files, `max_calls_per_question = 10`, `max_generated_tokens_per_question = 5,295`.

---

## 5. Licence

Released publicly under the **Apache License 2.0** ([LICENSE](./LICENSE)) in full compliance with Official Challenge Rules Section 9.

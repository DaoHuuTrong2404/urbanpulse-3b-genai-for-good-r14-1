# Technical Documentation — UrbanPulse-3B (`v4.4.1-r14.1 --ttc-mode`)

**Competition:** IEEE Humanitarian Technologies × UNDP GenAI for Good Challenge: Cities Edition (Phase 1 Technical Assessment)
**Team / Zindi Handle:** `daohuutrong2404` (Team: `Dao Huu Trong` & `Le Nguyen Trong Tinh`, City Use Case 2: Rivne, Ukraine)
**Submitted Artifact Verified:** Submission ID **`94iFzufZ`** — `Submission_GenAI_R14_1_ttc_staged.md` (`510,509` bytes, `SHA-256 = 722b4fc74de426fd61946e66e9826fe45afd0d5e795f12b2d54c14d88e9786b3`)
**Leaderboard Position:** **Rank `#120`** on the Private Leaderboard (`0.671030092` Public Score)
**Licence:** Apache-2.0 ([LICENSE](./LICENSE))

---

## 1. Overview and Objectives

Urban municipal engineering and sustainability assessments rely on heterogeneous technical evidence spanning CAD/BIM models (`IFC`), 3D city models (`CityJSON`), aerial point clouds (`LAZ`), multi-band rasters (`GeoTIFF`), vector boundaries (`GeoJSON`/`GeoPackage`), public-transit graphs (`GTFS`, `NeTEx`), multi-sheet engineering workbooks (`XLSX`/`ODS`), regulatory documents (`PDF`/`DOCX`/`HTML`), relational graph databases (`SQLite`), and scanned historical/municipal maps (`JPG`).

**Objective:** Build a strictly reproducible, compliant, zero-hardcoding `<= 3B`-parameter AI agent (`UrbanPulse-3B`) capable of reading arbitrary subsets of the 9 source modalities per municipal question, writing and executing deterministic verification scripts in an isolated Python sandbox, reconciling conflicting metrics or traps across companion documents, and outputting grounded answers backed by exact `Source_ID | Locator | Quote` evidence bullets.

**Compliance Principles:**
- Uses **one** openly licensed `<= 3.2B` generative model (`HuggingFaceTB/SmolLM3-3B`, `3,075,098,624` parameters, Apache-2.0) in full conformance with Organizer Ruling `#35849`.
- Zero external datasets, zero weight fine-tuning, and zero hardcoded Question/Case UUIDs (`0` UUID literals across all `.py` files verified by AST/regex scanning).
- Enforces strict per-question generation limits (`calls_used <= 12 <= 15`, `generated_tokens <= 10,800 <= 12,000` in `--ttc-mode`).

---

## 2. Architecture Diagram

```mermaid
flowchart TD
    A["Raw Challenge Data (Train.csv / Test.csv / SourceManifest.csv / SourceMaterials)"] --> B["ETL & Offline Indexer (regenerate_ocr_index.py)"]
    B --> B1["Chunk Store (chunks.json: 188 sources, 2,231 chunks)"]
    B --> B2["Special Caches (special_caches.json: LAZ, GeoTIFF, IFC, CityJSON, NeTEx, RapidOCR, XML, PageMap)"]
    B --> B3["Companion Map (companions.json: methodology/notes/metadata linkage)"]

    C["Per-Question Input (Question, Context, Allowed Source_IDs; ID Stripped)"] --> D["Hybrid Non-Generative Retrieval"]
    B1 --> D
    B3 --> D
    D1["Lexical BM25Plus (retriever.py)"] --> D
    D2["Cross-Encoder BAAI/bge-reranker-v2-m3 (scalar logits only)"] --> D

    C --> E["Deterministic Modality Workspace (QuestionWorkspace / sandbox.py)"]
    B2 --> E
    E --> F["Schema-Driven Precomputed Fact Analyzers (generic_modality_engine.py, r95-r14 analyzers)"]

    D --> G["Focused Evidence Brief <= 5,200 chars (auto_evidence.py)"]
    F --> G

    G --> H["Stage 1: SmolLM3-3B Program-Aided Analyst (Call 1 /no_think or /think)"]
    H --> I{"Isolated Python Sandbox (25s SIGALRM timeout)"}
    I -- "Runtime/Zero-Output Trap" --> J["Runtime Explore Probe + Call 1b/1c Recovery"]
    J --> I
    I -- "Need Deeper Verification (--ttc-mode)" --> K["Call 1d Follow-Up Compute"]
    K --> I
    I -- "Optional Scope/Join Cross-Check" --> L["Dual Audit Call (Call 1_Audit)"]
    L --> I

    I --> M["Stage 2: Grounded Answer Writer (Call 2 /think 1,664 tok; Call 2b rescue; Call 3 refine)"]
    G --> M
    M --> N["Deterministic Citation Verifier & Polarity Hoister (citation_verifier.py, hoister)"]
    N --> O["Stage 3: TTC Adversarial Rubric Critic & Zero-Regression Repair (Call 4 / Call 4b)"]
    O --> P["Output Submission Markdown + Per-Question Audit JSONL"]
    P --> Q["Automated Compliance Gate (verify_compliance.py)"]
```

Plain-text dataflow summary:
1. **ETL Layer (`regenerate_ocr_index.py`, `indexer.py`, `ocr_maps.py`, `spatial_3d.py`)** converts all 188 competition source files once into structured text chunks (`chunks.json`), companion methodology links (`companions.json`), and geometric/OCR caches (`special_caches.json`).
2. **Retrieval & Sandbox Layer (`retriever.py`, `sandbox.py`, `auto_evidence.py`, analyzers)** scores relevant chunks using `SimpleBM25Plus` + `BAAI/bge-reranker-v2-m3` (unloaded afterwards), mounts allowed sources for that question into an in-memory `QuestionWorkspace`, and computes deterministic schema facts (`[★ ...]`) up to `5,200` characters.
3. **Program-Aided Agent Layer (`agent.py`)** invokes `HuggingFaceTB/SmolLM3-3B` across structured code-generation, sandbox verification, answer drafting, citation verification, and test-time compute (`--ttc-mode`) rubric critique/repair stages, logging every call and token count to `call_audit_log.jsonl`.

---

## 3. ETL Process

### Extract
- Input tables (`Train.csv`: 9 questions; `Test.csv`: 600 questions) and `SourceManifest.csv` (`188` source records spanning all municipal domains: `transport`, `urban_greenery`, `buildings_energy`) are loaded via `utf-8-sig` CSV readers (`urbanpulse/indexer.py`).
- Multi-format source extractors (`urbanpulse/readers.py`, `urbanpulse/spatial_3d.py`) ingest:
  - Tabular & spreadsheets: `.csv`, `.tsv`, `.json`, `.xlsx`, `.ods` (`openpyxl`, `pandas`)
  - Documents & schemas: `.pdf` (`pypdf`, `pypdfium2`), `.docx` (`python-docx`), `.html` (`beautifulsoup4`), `.xml`/`.xsd` (`lxml`, `ElementTree`)
  - Geospatial & 3D: `.geojson`, `.gpkg` (`shapely`, `pyproj`), `.tif`/`.tiff` (`tifffile`, `imagecodecs`, `rasterio`), `.laz`/`.las` (`laspy[lazrs]`), `.ifc`, `.cityjson`
  - Databases & visual assets: `.sqlite`/`.db` (`sqlite3`), scanned `.jpg`/`.png` maps and PDF page figures (`Pillow`, `rapidocr-onnxruntime`).

### Transform
- **Encoding & Numeric Normalization:** Clean UTF-8/CP1252 decoding (`decode_bytes_clean`), European decimal-comma detection (`is_european_decimal_comma_column`) guarded against English thousands separators, Excel 1900 serial date conversion, and lossless `HALF_UP` rounding utilities (`round_half_up`).
- **Companion Source Graph:** `build_companion_map()` links data files in each `Source_Set` to accompanying `ReadMe`, `Methodology`, `SourceNote`, `PageMap.json`, and ISO/INSPIRE `CatalogueRecord` / `capabilities.xml` metadata without using Question IDs.
- **Deterministic Non-Generative Map & PDF OCR:** `regenerate_ocr_index.py` runs `RapidOCR` (`PP-OCRv4` ONNX) on tiled scanned maps (`SRC_78ae4e9d8616`, `SRC_cd7894632d0a`) and visual PDF pages, computes `LAZ` classification/return/study-area zonal statistics (`SRC_*`), extracts `IFC` Psets and storey elevations, and aligns dual DSM/DTM or WorldCover raster grids.
- **Note on Cache Path Portability:** `prebuilt_index/special_caches.json` records image crop references created at index build time; `sandbox.py` automatically falls back to `index_dir` relative resolution if the original build path does not exist, and running `regenerate_ocr_index.py --full` regenerates all caches cleanly on any host.

### Load
- `prebuilt_index/` stores three JSON artifacts (`chunks.json`: `4.82 MB`, `2,231` chunks across `188` sources; `companions.json`: `15.1 KB`; `index_meta.json`: `294 B`) plus `special_caches.json` (`4.95 MB`, cached geometry/OCR/XML/LAZ summaries).
- During inference, `SourceResourceCache` loads these read-only artifacts once per worker with an LRU cache (`max_entries=64`) over lazy-parsed raw objects.

---

## 4. Data Modeling

### Models Used
1. **`HuggingFaceTB/SmolLM3-3B`** (`3,075,098,624` parameters, Apache-2.0): Sole generative model. Dual-mode chat formatting (`/no_think` for structured Python generation & rubric scoring; `/think` for deep grounded reasoning).
   - Serves identically via either HuggingFace `transformers` (`FP16`/`BF16` on GPU) or `llama.cpp` `llama-server` (`SmolLM3-Q8_0.gguf`, 8-bit near-lossless GGUF quantization for CPU execution).
2. **`BAAI/bge-reranker-v2-m3`** (`567,755,777` parameters, Apache-2.0): Non-generative cross-encoder producing scalar relevance scores over candidate chunks; executed before generation and explicitly freed (`del reranker`, `gc.collect()`, `torch.cuda.empty_cache()`) so it shares zero concurrent VRAM/process footprint with generation.
3. **`SimpleBM25Plus`** (`rank_bm25`, `0` parameters) & **`RapidOCR PP-OCRv4`** (`~12M` params ONNX): Non-generative retrieval and OCR utilities.

### Training, Hyperparameters & Reproducibility Seeds
- **Training:** None (`0` gradient steps, `0` LoRA adapters, `0` fine-tuning). All capability comes from schema-driven feature extraction (`build_deterministic_evidence_brief`, `distill_focused_brief`), Python sandbox tooling, and structured test-time inference (`--ttc-mode`).
- **Deterministic Seeding:** `set_deterministic_seed(42)` fixes `random`, `numpy`, `torch`, and `torch.cuda` RNG seeds in `run_pipeline.py`. LLM generation calls use explicit temperature and seed schedules documented in `agent.py` & `r9_package_manifest.json`:
  - `Call 1` (analyst code): `temperature = 0.0`, `seed = 42` (`640` tok `/no_think` direct or `1,280` tok `/think` fallback)
  - `Call 1b` (syntax/runtime repair): `enable_thinking = False`, `max_tokens = 900`, `temperature = 0.2`, `seed = 73`
  - `Call 1c` (salvage without echoing rejected code): `enable_thinking = False`, `max_tokens = 720`, `temperature = 0.45`, `seed = 211`
  - `Call 1d` (TTC follow-up compute): `max_tokens` adaptive recovery driven by runtime explore probe
  - `Call 1_Audit` (`--dual-audit auto`): `max_tokens = 900`, independent polarity/join check
  - `Call 2` (grounded writer): `max_tokens = 1,664` (`Call 2b` rescue `560` tok)
  - `Call 3` (verifier/refiner): `max_tokens = 1,100` (`Call 3b` self-verify `420` tok)
  - `Call 4 / 4b` (TTC rubric critic & zero-regression repair): `Call 4` `/no_think` `max_tokens = 200`, `Call 4b` repair gated strictly by faithfulness & citation non-regression.

### Feature Engineering & Prompt Construction
- Instead of raw text stuffing, `QuestionWorkspace` exposes modality-specific helpers (`dfs`, `workbook_dfs`, `project_geom_area_m2`, `rasters`, `clip_raster_to_geom`, `laz_clouds`, `select_laz_in_geom`, `ifc_models`, `equipments_df`, `gtfs_feeds`, `sqlite` schema previews, `report_fact()` ledger).
- Schema analyzers in `urbanpulse/generic_modality_engine.py` and `r95`–`r14_final_analyzers.py` run deterministically before Stage 1 to pre-surface verified numeric facts, table totals, CRS bounds, and negative/scope checks (up to `5,200` chars).
- Post-generation `verify_and_repair_citations()`, `preserve_verified_fact_precision()`, `clean_answer_prose()`, and `hoist_lead_polarity()` prevent truncated numbers, stripped `<think>` leaks, and buried binary conclusions.

### Validation Strategy
- **Gate A — 9-Question Blind Cross-Validation (`Train.csv`):** Executed before full `Test.csv` runs; scored `0.9861` mean (`1.000` answer accuracy across all 9 questions, `Train_R9_BlindCV_ttc.md`).
- **Gate B — Unseen-60 Quantitative Grounding Coverage:** Evaluated all 9 modalities across 60 unseen questions (54 numeric): achieved **`53/54` (`98.15%`)** question-level all-derived-numbers coverage and **`288/289` (`99.65%`)** individual derived-number recall (`CSV 9/9`, `Excel 13/13`, `GTFS 5/5`, `GeoJSON/GPKG 1/2`, `IFC 7/7`, `NeTEx 1/1`, `PDF 4/4`, `Raster/LAZ 7/7`, `SQLite 6/6`).
- **Gate C — Calibrated Multi-Provider Dual-Jury & 64-Test Pytest Suite:** Held-out diagnostic splits (`Holdout50_v2`: strict `0.6431` / rubric `0.7287`, `Virgin25_v2`: strict `0.5512` / rubric `0.6276`, `Virgin25_v3`: strict `0.4982` / rubric `0.5877`) plus 64 unit/integration tests (`tests/test_r9_suite.py`).

---

## 5. Inference

### Infrastructure Used for `94iFzufZ`
- **Primary Execution Environment:** Linux `x86_64` cloud CPU shards (`_fleet_9d03e4df6639_ttc`, 175 shard files across 600 test questions) serving `HuggingFaceTB/SmolLM3-3B` in lossless/near-lossless **`Q8_0` GGUF** via `llama.cpp` `llama-server` (`ggml-org/SmolLM3-3B-GGUF` `SmolLM3-Q8_0.gguf`, fallback `bartowski/HuggingFaceTB_SmolLM3-3B-GGUF` `HuggingFaceTB_SmolLM3-3B-Q8_0.gguf`, continuous batching `-cb -np 4 -c 32768 --seed 42`, endpoint `URBANPULSE_LLAMA_URL=http://127.0.0.1:18090`).
- **Equivalent Native GPU Execution:** `run_pipeline.py` also runs seamlessly with `URBANPULSE_LLAMA_URL` unset using `SmolLM3SingleModelBackend` (`torch.float16` / `torch.bfloat16`) on `1× RTX 4090` (24 GB) or `2× Tesla T4` / `L4`.

### Input/Output Contract
- **Input:** Each question supplies `Question`, `Context`, `Domain`, and allowed `Source_IDs` (`ID` and `Case_ID` removed prior to agent execution).
- **Flags:** `--ttc-mode --dual-audit auto --batch-size 4 --split test`
- **Output Rendering:** Deterministic Markdown (`# Submission` followed by `## <ID>`, answer body, and `### Evidence` list of `- SRC_<12hex> | <Original_File, locator> | <verbatim snippet>`) matching Zindi's required format (`Submission_GenAI_R14_1_ttc_staged.md`, `510,509` bytes, LF line endings, no UTF-8 BOM) plus paired `call_audit_log.jsonl` (`600` records).

### Versioning & Updates
- Package version is anchored in `urbanpulse/__init__.py` (`__version__ = "4.4.1"`, tagged release `v4.4.1-r14.1`) and reproduced via `requirements.txt`.

---

## 6. Run Time

| Stage / Script | Hardware Configuration | Measured Wall-Clock Time | Notes |
|---|---|---:|---|
| `regenerate_ocr_index.py --full` | Linux `x86_64` workstation/VM (CPU) | **`723.07s` (`12.1 min`)** | Indexes all 188 sources / 2,231 chunks + RapidOCR + LAZ/GeoTIFF/IFC caches (`prebuilt_index/index_meta.json`) |
| `run_pipeline.py --split train --ttc-mode` | `llama-server` `Q8_0` CPU (`np=4`) | **`~2 min`** | 9 labeled blind CV questions (`train_call_audit_log_ttc.jsonl`) |
| `run_pipeline.py --split test --ttc-mode --dual-audit auto` (`94iFzufZ` sharded run) | Sharded Linux `x86_64` CPU cloud nodes (`llama-server Q8_0`, 175 shards) | **`205.8 min` (`3.43 hours`)** | Full 600 Test questions (`2026-12-12 10:04:27 -> 13:30:16`); outputs render identically to `510,509` B |
| `run_pipeline.py --split test --ttc-mode --dual-audit auto` (single-node GPU) | `1× RTX 4090` (24 GB) or `2× T4` `FP16`/`BF16` | **`~1.5–3.5 hours`** | Supported natively via `--max-gpus 2 --batch-size 8` |
| `python -m urbanpulse.verify_compliance ...` | Any CPU | **`< 5s`** | Verifies 0 UUID hits, 600 Qs, 1,579 evidence bullets, call/token budgets |
| `pytest tests/test_r9_suite.py` (all 64 tests) | Local Python 3.12 (`GENAI_DATA_DIR` set) | **`983.39s` (`16.39 min`)** | All 64 unit, compliance, and schema tests pass (`64 passed`) |

---

## 7. Performance Metrics

### Official Competition Scores (`94iFzufZ`)
- **Public Leaderboard Score:** **`0.671030092`** (`Submission_GenAI_R14_1_ttc_staged.md`)
- **Private Leaderboard Rank:** **`#120`** (Cities Edition Phase 1 Technical Assessment; Private score withheld/ranked by Zindi)

### Internal Audit & Verification KPIs (`reference_outputs/r9_four_gate_audit.json` & `call_audit_log.jsonl`)
- **Train 9-Q Blind CV Mean Score:** **`0.9861`** (`1.000` answer score on 9/9; Q2 citation `0.5`, 8/9 full `1.0`)
- **Per-Question Proxy-600 Strict / Rubric Parity:** Strict `0.6090`, Rubric `0.7046`
  - `transport`: Strict `0.5884` / Rubric `0.6853`
  - `urban_greenery`: Strict `0.6244` / Rubric `0.7154`
  - `buildings_energy`: Strict `0.6141` / Rubric `0.7129`
- **Polarity Consistency (`600` Qs):** Lead polarity `80.68%` (`142/176` closed polarity items); agreement `92.76%` (`141/152`)
- **Numeric Recall (Proxy-600):** `464/557` (`83.30%`) unweighted any-number hit; `98.15%` (`53/54`) on Unseen-60 Gate-B
- **Budget & Hygiene Compliance across `600/600` Test Questions:**
  - Calls per question: **`min = 2`**, **`avg = 5.84`**, **`max = 10`** (strictly `<= 12` ceiling and `<= 15` hard limit)
  - Generated tokens per question: **`min = 544`**, **`avg = 1,965.7`**, **`max = 5,295`** (strictly `<= 10,800` ceiling and `<= 12,000` hard limit; total `1,179,403` tokens)
  - Evidence bullets verified against `SourceManifest.csv` & allowed `Source_IDs`: **`1,579`**
  - `<think>` tag leaks: **`0`** | Answer-prefix leaks: **`0`** | Garbled/short outputs: **`0`** | Prohibited UUID literals: **`0` / 25 `.py` files**

---

## 8. Error Handling and Logging

1. **Sandbox Isolation & Hang Protection (`urbanpulse/sandbox.py`):**
   - Python execution blocks run inside an allowlisted namespace blocking network/subprocess/write operations and enforcing a **`25s` POSIX `signal.SIGALRM` timeout** per execution so pathological loops or huge geospatial overlays fail cleanly rather than stalling workers.
2. **Multi-Tier Code Recovery & Runtime Explore Probe (`urbanpulse/agent.py`):**
   - Stage 1 validates syntax via `ast.parse()`, rejects starter-code verbatim copying, suppresses garbage outputs (`NaN`/`None`/empty/markdown-only), and runs a zero-LLM deterministic `run_runtime_explore_probe()` when scripts error or return all-zero counts so `Call 1b` (`seed=73`) and `Call 1c` (`seed=211`) recover with concrete traceback and schema feedback.
3. **GPU VRAM & HTTP Resilience:**
   - `SmolLM3SingleModelBackend` sorts prompts longest-first and halves batch size dynamically on CUDA OOM instead of crashing.
   - `LlamaCppTextBackend` enforces configurable HTTP timeouts (`URBANPULSE_LLAMA_HTTP_TIMEOUT=1800`) and thread-safe slot concurrency (`URBANPULSE_LLAMA_CONCURRENCY`).
4. **Writer & Rubric Critic Safety Gates:**
   - Truncated `Call 2` responses automatically trigger `call2b_nothink_rescue`.
   - TTC `Call 4b` rubric repairs are accepted **only** under strict zero-regression checks (`audit_answer_faithfulness()` + zero meta-prose leaks + valid citations).
5. **Structured Per-Question Telemetry (`call_audit_log.jsonl`) & Compliance Gate (`verify_compliance.py`):**
   - Every run writes per-stage call index, stage name, `generated_tokens`, `think_chars`, `sandbox_stdout_preview`, and `ttc_mode` into JSONL logs, followed by automated assertion checking in `urbanpulse/verify_compliance.py`.

---

## 9. Maintenance and Monitoring

- **Reproducibility Lock:** All core Python packages are constrained in `requirements.txt`, HuggingFace model IDs and parameter counts are asserted in `urbanpulse/__init__.py` and `verify_compliance.py`, and prebuilt caches can be deterministically regenerated from raw source files using `regenerate_ocr_index.py --full`.
- **Scaling & Sharding:** `run_pipeline.py` supports `--shard-idx` / `--num-shards` / `--shard-start` / `--shard-end` and deterministic `merge_shards()`, enabling horizontal parallel execution across CPU nodes or multi-GPU machines without altering model outputs.
- **Zero-Hardcoding Extensibility:** All schema extractors in `urbanpulse/generic_modality_engine.py` and `r95`–`r14_final_analyzers.py` inspect file schemas and question intent rather than fixed filenames or IDs, ensuring clean generalization to **Phase 2 City Use Case deployment** (Pristina transit, **Rivne energy advisory**, and Skopje green infrastructure) under the Apache-2.0 open-source license.

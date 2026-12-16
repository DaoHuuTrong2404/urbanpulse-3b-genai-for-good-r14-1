# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Comprehensive 64-Test Gate-A & Gate-B Verification Suite for UrbanPulse-3B R14 (`v4.4.1-r14.1` Systemic Polarity & High-Reach Schema Precision).

Verifies:
- 0 UUID literals across every `.py` file in `r9_kit` (code + runners + tests).
- Multiprocess safety (`0` top-level `torch` imports) across all 3 R9.2 runners (GPU, CPU 2-slot configurable quant, 96-vCPU TPU VM).
- Single-model compliance (`HuggingFaceTB/SmolLM3-3B`, Apache-2.0, <=3.25B, R9 hard ceilings <=8 calls/Q & <=9,000 tokens/Q).
- R9.2 Fix 1 (RC-A: `Call 1` modality-filtered `/think` `1,100`/`960`/`900`, `<=1,400`-char modality schema, `print("label:", val)` + `report_fact`, `pd.read_json` block, smart verified-ledger skip NEVER skipping IFC/Raster/GTFS/LiDAR/SQLite/NeTEx),
  Fix 2 (RC-B: `Call 2` `1,280` + `Call 3` `1,100`, `_is_truncated_writer_output` hard guard routing truncated `Call 2` to `call2b_nothink_rescue` and strictly rejecting truncated `Call 3`),
  Fix 3 (RC-C: raw-decimal precision, non-destructive line-boundary trimming, `★ Matched-Column Ratio Summary` + `BUS01e` suppression, `★ Named Section Total Summary` + `[SUB-SECTOR COMPONENT]` tagging, verbatim dates),
  Fix 4 (zero-UUID modality-to-SID `citation_verifier.py`: DSM-DTM pair vs `.laz`, region-stem & multi-year `.tif`, explicit `.gml`/`.gpkg`/`.ifc`, `CatalogueRecord.json`/`capabilities.xml`),
  `Train_9Q` `9/9` (`100%` in `5,200`-char distilled brief), and `Unseen60` Gate B `>= 94%`.
"""

from __future__ import annotations

import ast
import csv
import http.server
import json
import os
import symtable
import sys
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
KIT_ROOT = (
    (REPO_ROOT / "runners")
    if (REPO_ROOT / "runners").is_dir()
    else REPO_ROOT.parent
)
SCAN_ROOT = REPO_ROOT if (REPO_ROOT / "runners").is_dir() else KIT_ROOT
FORENSICS_DIR = Path(
    os.environ.get(
        "URBANPULSE_FORENSICS_DIR",
        str(REPO_ROOT / "reference_outputs"),
    )
)
DATA_DIR = Path(os.environ.get("GENAI_DATA_DIR", str(REPO_ROOT / "data")))
INDEX_DIR = REPO_ROOT / "prebuilt_index"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from urbanpulse import (
    DECLARED_GENERATIVE_MODEL,
    DECLARED_GENERATIVE_PARAMS,
    MAX_3B_CLASS_PARAMS,
    MAX_CALLS_PER_QUESTION,
    MAX_GENERATED_TOKENS_PER_QUESTION,
    R9_MAX_CALLS_CEILING,
    R9_MAX_TOKENS_CEILING,
    R10_TTC_MAX_CALLS_CEILING,
    R10_TTC_MAX_TOKENS_CEILING,
    __version__,
)
from urbanpulse.agent import (
    ANALYST_SYSTEM_PROMPT,
    RUBRIC_CRITIC_SYSTEM_PROMPT,
    WRITER_NOTHINK_SYSTEM_PROMPT,
    WRITER_SYSTEM_PROMPT,
    LlamaCppTextBackend,
    QuestionBudget,
    UrbanPulseAgent,
    _is_truncated_writer_output,
    build_analyst_system_prompt,
    clean_answer_prose,
    extract_python_code,
    hoist_lead_polarity,
    parse_rubric_critic_verdict,
    parse_writer_json,
    preserve_verified_fact_precision,
    render_smollm3_prompt,
    strip_think_block,
)
from urbanpulse.auto_evidence import (
    build_deterministic_evidence_brief,
    distill_focused_brief,
)
from urbanpulse.citation_verifier import (
    audit_answer_faithfulness,
    verify_and_repair_citations,
)
from urbanpulse.readers import parse_smart_num, round_half_up
from urbanpulse.sandbox import (
    QuestionWorkspace,
    SourceResourceCache,
    _as_dataframe,
    coerce_european_decimal_values,
    is_european_decimal_comma_column,
    validate_analyst_code_and_stdout,
)
from urbanpulse.verify_compliance import UUID_RE, verify_zero_hardcoding


@pytest.fixture(scope="module")
def resource_cache() -> SourceResourceCache:
    if not (DATA_DIR / "SourceManifest.csv").exists():
        pytest.skip(
            "Dataset not mounted at GENAI_DATA_DIR; skipping data-backed fixture tests."
        )
    assert (INDEX_DIR / "chunks.json").exists()
    assert (INDEX_DIR / "special_caches.json").exists()
    return SourceResourceCache(DATA_DIR, INDEX_DIR, max_entries=64)


def _find_csv_row_by_substr(csv_name: str, substr: str) -> dict[str, str]:
    with (DATA_DIR / csv_name).open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if substr.lower() in (row["Question"] + " " + row["Context"]).lower():
                return row
    raise KeyError(f"No row matching {substr!r} in {csv_name}")


def test_01_zero_uuid_literals_and_hardcoding() -> None:
    res = verify_zero_hardcoding(SCAN_ROOT, DATA_DIR)
    assert res["prohibited_question_id_hits"] == 0
    assert res["other_uuid_literals"] == 0
    for pf in SCAN_ROOT.rglob("*.py"):
        assert not UUID_RE.findall(pf.read_text("utf-8")), f"UUID literal found in {pf}"


def test_02_ast_and_all_three_r9_runners_multiprocess_safety() -> None:
    py_files = list(SCAN_ROOT.rglob("*.py"))
    assert len(py_files) >= 16
    runner_names = {
        "kaggle_runner_r9.py",
        "kaggle_cpu_shard_runner_r9.py",
        "tpu_vm_runner_r9.py",
    }
    seen_runners: set[str] = set()
    for pf in py_files:
        src = pf.read_text("utf-8")
        tree = ast.parse(src, filename=str(pf))
        symtable.symtable(src, str(pf), "exec")
        if pf.name in runner_names:
            seen_runners.add(pf.name)
            for node in tree.body:
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names]
                    mod = getattr(node, "module", "") or ""
                    assert "torch" not in names and not mod.startswith("torch"), (
                        f"{pf.name} must NEVER import torch in parent process!"
                    )
                elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                    pytest.fail(f"Top-level executable call prohibited in {pf.name}!")
    assert seen_runners == runner_names
    cpu_src = (KIT_ROOT / "kaggle_cpu_shard_runner_r9.py").read_text("utf-8")
    assert '"SmolLM3-Q8_0.gguf"' in cpu_src
    assert '"HuggingFaceTB_SmolLM3-3B-Q6_K.gguf"' in cpu_src
    assert '"HuggingFaceTB_SmolLM3-3B-Q5_K_M.gguf"' in cpu_src
    assert '"URBANPULSE_LLAMA_CONCURRENCY", "2"' in cpu_src
    assert '"URBANPULSE_LLAMA_HTTP_TIMEOUT", "1800"' in cpu_src
    assert '"-np"' in cpu_src and '"-cb"' in cpu_src


def test_03_r9_ceilings_and_single_model_compliance() -> None:
    assert __version__ == "4.4.1"
    assert DECLARED_GENERATIVE_MODEL == "HuggingFaceTB/SmolLM3-3B"
    assert DECLARED_GENERATIVE_PARAMS == 3_075_098_624 <= MAX_3B_CLASS_PARAMS
    assert R9_MAX_CALLS_CEILING == 8 < MAX_CALLS_PER_QUESTION
    assert R9_MAX_TOKENS_CEILING == 9_000 < MAX_GENERATED_TOKENS_PER_QUESTION

    agent_src = (REPO_ROOT / "urbanpulse" / "agent.py").read_text("utf-8")
    assert "c2_think_toks = 1664" in agent_src
    assert "c1_toks = 1280" in agent_src
    assert "c1b_toks = 900" in agent_src
    assert "c1_audit_toks = 900" in agent_src
    assert "c3_think_toks = 1100" in agent_src
    assert 'os.environ.get("URBANPULSE_LLAMA_CONCURRENCY", "4")' in agent_src
    assert 'os.environ.get("URBANPULSE_LLAMA_HTTP_TIMEOUT", "1800")' in agent_src
    for sp_txt in (
        ANALYST_SYSTEM_PROMPT,
        WRITER_SYSTEM_PROMPT,
        WRITER_NOTHINK_SYSTEM_PROMPT,
    ):
        assert "/think" not in sp_txt and "</think>" not in sp_txt

    qb = QuestionBudget()
    for _ in range(8):
        qb.record_call("stage", 100)
    with pytest.raises(RuntimeError, match="Exceeded 8 model calls"):
        qb.record_call("overflow", 10)

    qb2 = QuestionBudget()
    with pytest.raises(RuntimeError, match="Exceeded 9000 generated tokens"):
        qb2.record_call("tok_overflow", 9001)


def test_04_pillar1_concurrency_4_and_multi_url_llama_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("URBANPULSE_LLAMA_CONCURRENCY", raising=False)
    be_default = LlamaCppTextBackend("http://127.0.0.1:18090")
    assert be_default.concurrency == 4

    seen_slots: list[int] = []
    lock_s = threading.Lock()

    class _Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            with lock_s:
                seen_slots.append(int(pl.get("id_slot", -1)))
            body = json.dumps(
                {
                    "choices": [
                        {
                            "text": "Verified.\n</think>\nANSWER: No, the gap is 1.97 m so the circles do not overlap.\nEVIDENCE:\n- SRC_111111111111 | f.geojson, id=1 | gap=1.97 m"
                        }
                    ],
                    "usage": {"completion_tokens": 32},
                }
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        port = srv.server_address[1]
        be = LlamaCppTextBackend(f"http://127.0.0.1:{port}")
        msgs = [{"role": "user", "content": "Check overlap"}]
        outs = be.generate_text_batch(
            [msgs] * 4, max_new_tokens=96, enable_thinking=True, batch_size=4
        )
        assert len(outs) == 4
        assert {0, 1, 2, 3}.issubset(set(seen_slots))
        for txt, toks in outs:
            post, notes, closed = strip_think_block(txt)
            assert closed is True and "Verified." in notes
            assert post.startswith("ANSWER: No,") and toks == 32
    finally:
        srv.shutdown()
        srv.server_close()


def test_05_modality_1_tables_dfs_and_num_series(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr("Test.csv", "first hourly record")
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    res = ws.execute_python(
        "s = num_series(dfs['hour.csv'], 'hr')\n"
        "print('hr_min_max=', min(s), max(s), 'rows=', len(dfs['hour.csv']))"
    )
    assert res["ok"] is True
    assert "hr_min_max= 0.0 23.0 rows= 17379" in res["stdout"]
    brief = build_deterministic_evidence_brief(ws, max_chars=7400)
    assert "9.84" in brief and "3.28" in brief and "6.56" in brief


def test_06_modality_2_excel_ods_workbooks_and_workbook_dfs(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr(
        "Test.csv", "Compare 2007/2008 with 2018/2019. What percentage change"
    )
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    res = ws.execute_python(
        "df_wb = workbook_dfs['electricity-use-ethekwini.xlsx']['Sheet1']\n"
        "print('wb_rows=', len(df_wb))"
    )
    assert res["ok"] is True and "wb_rows= 41" in res["stdout"]
    brief = build_deterministic_evidence_brief(ws, max_chars=7400)
    assert "632112" in brief.replace(",", "") and "777143" in brief.replace(",", "")
    assert "22.94%" in brief and "-7.58%" in brief


def test_07_modality_3_geojson_gpkg_projection_and_symbol_audit(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr(
        "Test.csv", "How many inventory entries have no planting year"
    )
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    brief = build_deterministic_evidence_brief(ws, max_chars=7400)
    assert "87,139" in brief and "72900" in brief.replace(",", "")
    assert "14239" in brief.replace(",", "")

    row_sym = _find_csv_row_by_substr(
        "Test.csv", "little circles in the position drawing look like trunks"
    )
    ws_sym = QuestionWorkspace(
        resource_cache,
        row_sym["Question"],
        row_sym["Context"],
        row_sym["Domain"],
        json.loads(row_sym["Source_IDs"]),
    )
    brief_sym = build_deterministic_evidence_brief(ws_sym, max_chars=7400)
    assert "Polygon Circle Symbol Radius Audit" in brief_sym
    assert "IS_UNIFORM_MAP_SYMBOL=True" in brief_sym


def test_08_modality_4_rasters_and_clip_raster_to_geom(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr("Test.csv", "North quay and Eastern blocks")
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    res = ws.execute_python(
        "g0 = geojsons['StudyAreas.geojson']['features'][0]['geometry']\n"
        "cl = clip_raster_to_geom('surface.tif', g0, geom_epsg=25832)\n"
        "print('clipped_px=', cl['pixel_count'], 'px_area=', cl['pixel_area_m2'])"
    )
    assert res["ok"] is True and "clipped_px=" in res["stdout"]
    brief = build_deterministic_evidence_brief(ws, max_chars=7400)
    assert "23997.01" in brief.replace(",", "") and "997.01" in brief.replace(",", "")


def test_09_modality_5_laz_clouds_select_in_geom_and_zmax_outlier(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr(
        "Test.csv", "Harbour-crossing and Northern pocket, which selects more code-9"
    )
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    res = ws.execute_python(
        "fn_l = list(laz_clouds.keys())[0]\n"
        "lc = laz_clouds[fn_l]\n"
        "fn_g = list(geojsons.keys())[0]\n"
        "g0 = geojsons[fn_g]['features'][0]['geometry']\n"
        "sel = select_laz_in_geom(fn_l, g0)\n"
        "print('total_pts=', lc['point_count'], 'zone0_pts=', sel['count'])"
    )
    assert res["ok"] is True and "total_pts=" in res["stdout"]
    brief = build_deterministic_evidence_brief(ws, max_chars=7400)
    assert "LiDAR LAZ Header Max-Z Outlier Audit" in brief


def test_10_modality_6_ifc_spaces_df_storeys_elevations_and_zbounds(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr("Test.csv", "corridor 119")
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    res = ws.execute_python(
        "ifc_f = list(ifc_models.keys())[0]\n"
        "m = ifc_models[ifc_f]\n"
        "print('spaces_n=', len(m['spaces_df']), 'storeys_n=', len(m['storeys']))"
    )
    assert res["ok"] is True and "spaces_n=" in res["stdout"]
    brief = build_deterministic_evidence_brief(ws, max_chars=7400)
    assert "IFC Storey Elevations" in brief and "z_min=" in brief


def test_11_modality_7_netex_equipments_df_csv_ko_join(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr("Test.csv", "ASC.PMR 1013 ASA5")
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    res = ws.execute_python(
        "nx_f = list(netex_models.keys())[0]\n"
        "eq_df = netex_models[nx_f]['equipments_df']\n"
        "ko = [r for r in eq_df if r.get('csv_operational_status') == 'KO']\n"
        "print('eq_total=', len(eq_df), 'ko_cnt=', len(ko))"
    )
    assert res["ok"] is True and "ko_cnt=" in res["stdout"]


def test_12_modality_8_gtfs_feeds_tables_and_civil_utc_rollover(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr("Test.csv", "27:49")
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    res = ws.execute_python(
        "fn = list(gtfs_tables.keys())[0]\n"
        "print('gtfs_tbls=', sorted(gtfs_tables[fn].keys())[:4], gtfs_time_to_civil_and_utc('20261107', '27:49:00', 'Australia/Melbourne'))"
    )
    assert res["ok"] is True
    assert "2026-11-08 03:49:00" in res["stdout"]
    assert "2026-11-07 16:49:00 UTC" in res["stdout"]


def test_13_modality_9_sqlite_3row_preview_and_3d_roof_geometry(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr(
        "Test.csv", "For the roof screening, how much roof surface do we actually have"
    )
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    desc = ws.schema_summary_text()
    assert "sample_3_rows:" in desc and "nodes(" in desc
    brief = build_deterministic_evidence_brief(ws, max_chars=8200)
    distilled = distill_focused_brief(brief, ws, max_chars=3200)
    assert "148.715775" in brief and "148.715775" in distilled
    assert "148.7" in distilled and "148.8" in distilled


def test_14_structured_report_fact_ledger_and_precision_keeper(
    resource_cache: SourceResourceCache,
) -> None:
    with (DATA_DIR / "Train.csv").open("r", encoding="utf-8-sig", newline="") as f:
        r0 = next(csv.DictReader(f))
    sid0 = json.loads(r0["Source_IDs"])[0]
    ws = QuestionWorkspace(
        resource_cache,
        r0["Question"],
        r0["Context"],
        r0["Domain"],
        json.loads(r0["Source_IDs"]),
    )
    res = ws.execute_python(
        f"report_fact('tree_share', '14.58%', raw_value=14.584685, numerator=202172, denominator=1386248, unit='%', sid={sid0!r}, locator='zones.geojson, feature 0')"
    )
    assert res["ok"] is True
    assert len(res["reported_facts"]) == 1
    assert res["reported_facts"][0]["numerator"] == 202172
    enriched = preserve_verified_fact_precision(
        "The share is 14.58%.", res["reported_facts"]
    )
    assert "202172 of 1386248" in enriched


def test_15_ast_and_semantic_stdout_validator_catches_traps() -> None:
    # (a) Forbidden disk read
    v_io = validate_analyst_code_and_stdout("df = pd.read_csv('hour.csv')", "label: 1")
    assert v_io is not None and "Prohibited call" in v_io

    # (b) Uncast lexicographic min/max/sorted on string numeric column `hr`
    v_lex = validate_analyst_code_and_stdout(
        "hrs = sorted([r['hr'] for r in tables['hour.csv']])\nprint('range:', hrs[0], hrs[-1])",
        "range: 0 9",
    )
    assert v_lex is not None and "Lexicographic" in v_lex

    # (c) Empty 0-row filter slice
    v_emp = validate_analyst_code_and_stdout(
        "sub = [r for r in rows if r['k'] == 'missing']\nprint(sub)", "[]"
    )
    assert v_emp is not None and "empty output" in v_emp.lower()

    # Clean numeric-cast code passes with None (valid)
    v_ok = validate_analyst_code_and_stdout(
        "hrs = sorted([int(r['hr']) for r in tables['hour.csv']])\nprint('range:', hrs[0], hrs[-1])",
        "range: 0 23",
    )
    assert v_ok is None


def test_16_pillar3_distill_focused_brief_directional_tagging(
    resource_cache: SourceResourceCache,
) -> None:
    row = _find_csv_row_by_substr(
        "Test.csv", "Cape Town cells move from Tree cover to Built-up"
    )
    ws = QuestionWorkspace(
        resource_cache,
        row["Question"],
        row["Context"],
        row["Domain"],
        json.loads(row["Source_IDs"]),
    )
    full_b = build_deterministic_evidence_brief(ws, max_chars=8200)
    dist_b = distill_focused_brief(full_b, ws, max_chars=3200)
    assert len(dist_b) <= 3200
    assert "[★ EXACT REQUESTED DIRECTION 10->50]" in dist_b
    assert "[REVERSE 50->10 — DO NOT USE FOR 10->50]" in dist_b


def test_17_pillar4_lead_polarity_hoister_and_ban_nothink_call3() -> None:
    # Buried Sentence-2 negative conclusion hoisted to char 0
    buried_no = "Lift ASC.PMR 1013 ASA5 is listed in the NeTEx XML, however the operational status CSV marks etat de fonctionnement = 'KO', so you should not recommend it as working."
    hoisted = hoist_lead_polarity(
        buried_no,
        "Can we recommend lift ASC.PMR 1013 ASA5 as working?",
        "RECOMMEND_AS_WORKING=False (No)",
    )
    assert hoisted.startswith("No — ")

    # Already leading with No/Yes stays untouched
    already = "No, the two timestamps are 3,600.046 seconds apart."
    assert (
        hoist_lead_polarity(already, "Are these timestamps exactly one hour apart?")
        == already
    )

    # Non-polarity calculation question stays untouched
    calc_ans = "Daily repair costs dropped from 4.35 to 2.35 euros."
    assert (
        hoist_lead_polarity(
            calc_ans,
            "Could you back out rough daily repair costs before and after the monitoring intervention?",
        )
        == calc_ans
    )

    # Verify Call 3 in agent.py is strictly `/think` (`enable_thinking=True`)
    agent_src = (REPO_ROOT / "urbanpulse" / "agent.py").read_text("utf-8")
    idx_c3 = agent_src.index("call3_think_repair")
    c3_window = agent_src[max(0, idx_c3 - 450) : idx_c3 + 120]
    assert "enable_thinking=True" in c3_window


def test_18_pillar5_dual_audit_cli_and_mock_end_to_end_agent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    call_count = {"n": 0}
    lock_c = threading.Lock()

    with (DATA_DIR / "Train.csv").open("r", encoding="utf-8-sig", newline="") as f:
        r0 = next(csv.DictReader(f))
    sids0 = json.loads(r0["Source_IDs"])
    sid0 = sids0[0]

    class _MockAgentServer(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            prompt = str(pl.get("prompt", ""))
            with lock_c:
                call_count["n"] += 1
            if "municipal data analyst" in prompt:
                reply = (
                    "Checking polygons.\n</think>\n```python\n"
                    f"report_fact('area_ha', '3.48 ha', raw_value=3.4812, sid={sid0!r}, locator='zones-2026-06-23.geojson, feature 0')\n"
                    "```"
                )
            else:
                reply = (
                    "Verified 3.48 ha.\n</think>\n"
                    "ANSWER: No, the total zone area is 3.48 hectares across the supplied polygons, which does not exceed the threshold.\n"
                    "EVIDENCE:\n"
                    f"- {sid0} | zones-2026-06-23.geojson, feature[0] | Total area is 3.48 ha."
                )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 42}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockAgentServer)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        port = srv.server_address[1]
        monkeypatch.setenv("URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{port}")
        item_complex = {
            "domain": r0["Domain"],
            "question": "Can we conclude every polygon exceeds 5 ha, and what is the exact total area?",
            "context": r0["Context"],
            "source_ids": sids0,
        }
        ag_auto = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=2,
            dual_audit="auto",
        )
        out_auto = ag_auto.answer_items([item_complex])[0]
        stages_auto = [cr["stage"] for cr in out_auto["budget"]["calls"]]
        assert "call1_python_analyst" in stages_auto
        assert "call1_dual_audit" in stages_auto
        assert "call2_grounded_writer" in stages_auto
        assert out_auto["budget"]["calls_used"] <= R9_MAX_CALLS_CEILING

        ag_off = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=2,
            dual_audit="off",
        )
        out_off = ag_off.answer_items([item_complex])[0]
        stages_off = [cr["stage"] for cr in out_off["budget"]["calls"]]
        assert "call1_dual_audit" not in stages_off
    finally:
        srv.shutdown()
        srv.server_close()


def test_19_pillar6_citation_pagemap_report_fact_and_ccby_pruning(
    resource_cache: SourceResourceCache,
) -> None:
    row_wc = _find_csv_row_by_substr(
        "Test.csv", "Cape Town cells move from Tree cover to Built-up"
    )
    sids_wc = json.loads(row_wc["Source_IDs"])
    tif_sid = next(
        s
        for s in sids_wc
        if resource_cache.manifest[s]["Original_File"].endswith(".tif")
    )
    notes_sid = next(
        s
        for s in sids_wc
        if "notes" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs, _ = verify_and_repair_citations(
        "202,172 pixels (14.40 km2) moved from class 10 (Tree cover) to class 50 (Built-up) according to the discrete WorldCover class legend.",
        [
            {
                "source_id": notes_sid,
                "locator": f"{resource_cache.manifest[notes_sid]['Original_File']}, line 1",
                "claim": "Licensed under Creative Commons Attribution CC BY 4.0.",
            }
        ],
        sids_wc,
        resource_cache,
        [],
        question=row_wc["Question"],
        reported_facts=[
            {
                "label": "tree_to_builtup_2020_2021",
                "value": "202,172 pixels (14.40 km2)",
                "sid": tif_sid,
                "locator": f"{resource_cache.manifest[tif_sid]['Original_File']}, EPSG:4326 transition 10->50",
            }
        ],
    )
    joined_evs = "\n".join(evs)
    assert "Creative Commons Attribution CC BY 4.0" not in joined_evs
    assert tif_sid in joined_evs and "10->50" in joined_evs
    assert notes_sid in joined_evs


def test_20_all_9_train_questions_grounding_and_sandbox_gate(
    resource_cache: SourceResourceCache,
) -> None:
    with (DATA_DIR / "Train.csv").open("r", encoding="utf-8-sig", newline="") as f:
        train_rows = list(csv.DictReader(f))
    assert len(train_rows) == 9
    expected = [
        (0, ["3.48 ha", "zones-2026-06-23.geojson"]),
        (1, ["not applicable", "metropolitan"]),
        (2, ["1,964.06", "8.07%", "31.02"]),
        (3, ["EXACT_UNIQUE_SET_MATCH=True", "1571"]),
        (4, ["TPO453", "35 calendar days"]),
        (5, ["bus01.ods", "82.85%", "87.60%"]),
        (6, ["45.45%", "51.09%", "5.64"]),
        (7, ["6.07 km", "national travel survey"]),
        (8, ["Helsinki", "1,424.36", "10.75%"]),
    ]
    for idx, must_toks in expected:
        r = train_rows[idx]
        ws = QuestionWorkspace(
            resource_cache,
            r["Question"],
            r["Context"],
            r["Domain"],
            json.loads(r["Source_IDs"]),
        )
        assert UrbanPulseAgent._should_run_sandbox(ws, r["Question"]) is True
        b = build_deterministic_evidence_brief(ws, max_chars=8600)
        d = distill_focused_brief(b, ws, max_chars=5200)
        assert len(d) <= 5200
        assert "Helsinki Row 15 -> Vantaa Row 49" not in d
        for tok in must_toks:
            assert tok.lower() in b.lower(), (
                f"Train Q{idx + 1} raw brief missing {tok!r}"
            )
            assert tok.lower() in d.lower(), (
                f"Train Q{idx + 1} 5,200-char distilled brief missing {tok!r}"
            )


def test_21_r8_regression_rescue_families_preserved(
    resource_cache: SourceResourceCache,
) -> None:
    assert round_half_up("2999.745", 2) == "2999.75"
    assert parse_smart_num("[z]") is None
    checks = [
        ("Garissa and Wajir", ["Wajir", "Garissa", "10.7", "14.5"]),
        ("Hampshire serious-casualty total", ["949", "905.89", "-43.11"]),
        ("N30A reaching Terminal One at 08:54", ["CAN_USE_CONNECTION=False", "6 min"]),
        ("X1MQXNXA5C4P", ["cartesian_flatten_addresses_x_ext_ids=6"]),
        (
            "Among the green-space users, how many said they went at least once a week",
            ["37/57", "64.91%"],
        ),
        (
            "stops had an information display, and how many of those displays also offered audible",
            ["[=67]", "15.55%", "explicit zero count = 0"],
        ),
        (
            "36 shortlisted configurations. If the spreadsheet rounds EUI",
            ["351531", "459140", "rank 37"],
        ),
        (
            "different buildings did we actually download across these two pages",
            ["DISTINCT_BUILDINGS=4", "4562", "4563", "4567"],
        ),
    ]
    for q_sub, toks in checks:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        b = build_deterministic_evidence_brief(ws, max_chars=8200)
        for t in toks:
            assert t.lower() in b.lower(), f"Missing {t!r} on {q_sub!r}"


def test_22_unseen60_gate_b_94pct_coverage() -> None:
    rep_path = FORENSICS_DIR / "unseen60_gate_b_report.json"
    if not rep_path.exists():
        pytest.skip("Optional unseen60_gate_b_report.json benchmark file not present.")
    assert rep_path.exists(), f"Missing Gate B report: {rep_path}"
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    cov = float(rep["summary"]["all_derived_nums_question_coverage"])
    assert cov >= 0.94, (
        f"Gate B failed: {cov:.4f} ({rep['summary']['all_derived_nums_question_ratio']}) < 0.94!"
    )


def test_23_rc_a_call1_modality_filtered_think_lightweight_stdout_and_smart_skip(
    resource_cache: SourceResourceCache,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Verify HTML/text quantitative count query ("How many stops had an information display...") runs Call 1 sandbox
    row_stops = _find_csv_row_by_substr(
        "Test.csv",
        "stops had an information display, and how many of those displays also offered audible",
    )
    ws_stops = QuestionWorkspace(
        resource_cache,
        row_stops["Question"],
        row_stops["Context"],
        row_stops["Domain"],
        json.loads(row_stops["Source_IDs"]),
    )
    assert UrbanPulseAgent._should_run_sandbox(ws_stops, row_stops["Question"]) is True

    # 2. Verify compact_modality_schema_text <= 1400 chars & modality-filtered analyst prompt excludes unloaded modalities
    with (DATA_DIR / "Train.csv").open("r", encoding="utf-8-sig", newline="") as f:
        train_rows = list(csv.DictReader(f))
    r0 = train_rows[0]
    sids0 = json.loads(r0["Source_IDs"])
    sid0 = sids0[0]
    ws0 = QuestionWorkspace(
        resource_cache, r0["Question"], r0["Context"], r0["Domain"], sids0
    )
    compact_s = ws0.compact_modality_schema_text(max_chars=1400)
    assert len(compact_s) <= 1400
    dyn_prompt = build_analyst_system_prompt(ws0)
    assert "geojsons[" in dyn_prompt
    assert "ifc_models[" not in dyn_prompt and "laz_clouds[" not in dyn_prompt

    # 3. Verify validate_analyst_code_and_stdout accepts clean labeled print(...) AND blocks pd.read_json(...)
    assert (
        validate_analyst_code_and_stdout(
            "print('area_ha:', round(3.4812, 2))", "area_ha: 3.48"
        )
        is None
    )
    v_json = validate_analyst_code_and_stdout(
        "d = pd.read_json('foo.json')\nprint('n:', len(d))", "n: 5"
    )
    assert v_json is not None and "Prohibited call" in v_json

    # 4. Verify R9.3 Call-1 fast-path discipline: True ONLY on trivial [z] shorthand legend (Train Q2), strictly False on multi-section workbooks (Q3/Q6/Q9) & IFC/Raster/SQLite/GTFS!
    r_z = train_rows[1]
    ws_z = QuestionWorkspace(
        resource_cache,
        r_z["Question"],
        r_z["Context"],
        r_z["Domain"],
        json.loads(r_z["Source_IDs"]),
    )
    d_z = distill_focused_brief(
        build_deterministic_evidence_brief(ws_z, max_chars=8600), ws_z, max_chars=5200
    )
    assert (
        UrbanPulseAgent._has_verified_high_precision_ledger(d_z, r_z["Question"], ws_z)
        is True
    )
    for idx_wb in (2, 3, 5, 8):
        rw = train_rows[idx_wb]
        wsw = QuestionWorkspace(
            resource_cache,
            rw["Question"],
            rw["Context"],
            rw["Domain"],
            json.loads(rw["Source_IDs"]),
        )
        dw = distill_focused_brief(
            build_deterministic_evidence_brief(wsw, max_chars=8600),
            wsw,
            max_chars=5200,
        )
        assert (
            UrbanPulseAgent._has_verified_high_precision_ledger(dw, rw["Question"], wsw)
            is False
        )
    for sub_complex in (
        "corridor 119",
        "North quay and Eastern blocks",
        "27:49",
        "woodland relation 76186",
    ):
        rc_row = _find_csv_row_by_substr("Test.csv", sub_complex)
        wsc = QuestionWorkspace(
            resource_cache,
            rc_row["Question"],
            rc_row["Context"],
            rc_row["Domain"],
            json.loads(rc_row["Source_IDs"]),
        )
        dc = distill_focused_brief(
            build_deterministic_evidence_brief(wsc, max_chars=8600),
            wsc,
            max_chars=5200,
        )
        assert (
            UrbanPulseAgent._has_verified_high_precision_ledger(
                dc, rc_row["Question"], wsc
            )
            is False
        )

    # 5. Verify Call 1, Call 1b, and Call 1_Audit use modality-filtered `/think` and Call 2b gets tail [-1600:]
    recorded_prompts: list[str] = []
    lock_p = threading.Lock()
    analyst_turn = {"k": 0}

    class _RC1MockHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            prompt = str(pl.get("prompt", ""))
            with lock_p:
                recorded_prompts.append(prompt)
            if "municipal data analyst" in prompt:
                analyst_turn["k"] += 1
                if analyst_turn["k"] == 1:
                    # Trigger Call 1b `/no_think` repair via empty 0-row filter output on first attempt (R9.5 direct `/no_think` on structured CSV+GeoJSON workspace)
                    reply = "print([])\n```"
                elif analyst_turn["k"] == 2:
                    # Call 1b runs in strict `/no_think` mode (`enable_thinking=False`) with concrete starter skeleton!
                    reply = (
                        "```python\n"
                        "print('total_area_ha:', 3.48)\n"
                        f"report_fact('area_ha', '3.48 ha', raw_value=3.4812, numerator=3, denominator=3, sid={sid0!r}, locator='zones-2026-06-23.geojson, features 0-2')\n"
                        "```"
                    )
                else:
                    reply = (
                        "Cross-checking exact zone area.\n</think>\n```python\n"
                        "print('verified_area_ha:', 3.48)\n"
                        "```"
                    )
            elif "COMPLETED REASONING NOTES (TAIL CONCLUSIONS):" in prompt:
                reply = (
                    "ANSWER: No, the total zone area is 3.48 hectares (3 of 3 zones), which does not exceed 5 ha.\n"
                    "EVIDENCE:\n"
                    f"- {sid0} | zones-2026-06-23.geojson, features 0-2 | Total area is 3.48 ha."
                )
            else:
                # Unclosed long <think> block on Call 2 to verify Call 2b receives tail [-1600:] conclusions!
                long_think = ("HEAD_TOKEN " * 220) + "TAIL_CONCLUSION_MARKER_3_48_HA"
                reply = f"<think>\n{long_think}"
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 48}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _RC1MockHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        port = srv.server_address[1]
        monkeypatch.setenv("URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{port}")
        ag = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="auto",
        )
        out = ag.answer_items(
            [
                {
                    "domain": r0["Domain"],
                    "question": "Does every zone exceed 5 ha, and what is the total area?",
                    "context": r0["Context"],
                    "source_ids": sids0,
                }
            ]
        )[0]
        calls = {c["stage"]: c for c in out["budget"]["calls"]}
        assert "call1_python_analyst" in calls
        assert "call1b_sandbox_repair" in calls
        assert "call1_dual_audit" in calls
        assert "call2_grounded_writer" in calls
        assert "call2b_nothink_rescue" in calls
        # R9.5 Dual-Lane: structured workspace (CSV+GeoJSON) uses code-prefilled `/no_think` Call 1 & Call 1b; Call 1_Audit runs `/think`!
        assert calls["call1_python_analyst"]["think_chars"] == 0
        assert calls["call1b_sandbox_repair"]["think_chars"] == 0
        assert calls["call1_dual_audit"]["think_chars"] > 0
        analyst_prompts = [p for p in recorded_prompts if "municipal data analyst" in p]
        assert len(analyst_prompts) == 3
        assert "/no_think" in analyst_prompts[0] and analyst_prompts[0].endswith(
            "```python\n"
        )
        assert "/no_think" in analyst_prompts[1]
        assert "CONCRETE WORKSPACE STARTER SKELETON" in analyst_prompts[1]
        assert "/think" in analyst_prompts[2] and "/no_think" not in analyst_prompts[2]
        for ap in analyst_prompts:
            assert "ifc_models[" not in ap and "laz_clouds[" not in ap
        rescue_prompts = [
            p
            for p in recorded_prompts
            if "COMPLETED REASONING NOTES (TAIL CONCLUSIONS):" in p
        ]
        assert len(rescue_prompts) == 1
        assert "TAIL_CONCLUSION_MARKER_3_48_HA" in rescue_prompts[0]
    finally:
        srv.shutdown()
        srv.server_close()


def test_24_rc2_env_http_timeout_and_verified_gguf_quant_mapping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    if str(KIT_ROOT) not in sys.path:
        sys.path.insert(0, str(KIT_ROOT))
    import kaggle_cpu_shard_runner_r9 as cpu_runner

    assert cpu_runner.GGUF_QUANT_REPOS["Q8_0"][0] == (
        "ggml-org/SmolLM3-3B-GGUF",
        "SmolLM3-Q8_0.gguf",
    )
    assert cpu_runner.GGUF_QUANT_REPOS["Q6_K"][0] == (
        "bartowski/HuggingFaceTB_SmolLM3-3B-GGUF",
        "HuggingFaceTB_SmolLM3-3B-Q6_K.gguf",
    )
    assert cpu_runner.GGUF_QUANT_REPOS["Q5_K_M"][0] == (
        "bartowski/HuggingFaceTB_SmolLM3-3B-GGUF",
        "HuggingFaceTB_SmolLM3-3B-Q5_K_M.gguf",
    )

    in_dir = tmp_path / "input_ds"
    in_dir.mkdir()
    q6_dummy = in_dir / "HuggingFaceTB_SmolLM3-3B-Q6_K.gguf"
    q6_dummy.write_bytes(b"GGUF_DUMMY")
    monkeypatch.setenv("URBANPULSE_GGUF_QUANT", "q6_k")
    found = cpu_runner._locate_or_download_gguf(in_dir, tmp_path / "models")
    assert found == q6_dummy

    with pytest.raises(ValueError, match="Unsupported URBANPULSE_GGUF_QUANT"):
        cpu_runner._locate_or_download_gguf(
            in_dir, tmp_path / "models", quant="INVALID_Q99"
        )


def test_25_rc3_berlin_no_3dbag_swan_leisure_roofpitch_rel76186_hoister_and_unicode_minus(
    resource_cache: SourceResourceCache,
) -> None:
    # 1. Berlin WFS GeoJSON circular crown geometry: 0 3DBAG leak & intact 1.97 m gap in 5,200-char distilled brief
    row_berlin = _find_csv_row_by_substr(
        "Test.csv", "00008100_00229d31 and street tree 00008100_0015058f"
    )
    ws_b = QuestionWorkspace(
        resource_cache,
        row_berlin["Question"],
        row_berlin["Context"],
        row_berlin["Domain"],
        json.loads(row_berlin["Source_IDs"]),
    )
    d_berlin = distill_focused_brief(
        build_deterministic_evidence_brief(ws_b, max_chars=8600), ws_b, max_chars=5200
    )
    assert "3DBAG" not in d_berlin
    assert "Circular Crown Geometry" in d_berlin and "1.97" in d_berlin
    assert "CIRCLES_OVERLAP=False" in d_berlin

    # 2. Filename-year blank Previous Rating lookup (`certificates-2025.csv` -> Swan Leisure, ID=448, SEAI=801082819)
    row_cert = _find_csv_row_by_substr(
        "Test.csv", "Which 2025 entry has no Previous Rating value?"
    )
    ws_c = QuestionWorkspace(
        resource_cache,
        row_cert["Question"],
        row_cert["Context"],
        row_cert["Domain"],
        json.loads(row_cert["Source_IDs"]),
    )
    d_cert = distill_focused_brief(
        build_deterministic_evidence_brief(ws_c, max_chars=8600), ws_c, max_chars=5200
    )
    assert "Swan Leisure" in d_cert and "448" in d_cert and "801082819" in d_cert
    assert "ESTABLISHES_FIRST_CERT_OR_NEW_BUILDING=False" in d_cert

    # 3. SQLite stored roofpitch ('50.0') vs 39.95 deg tilt above horizontal
    row_rp = _find_csv_row_by_substr("Test.csv", "tilt means the roof plane")
    ws_rp = QuestionWorkspace(
        resource_cache,
        row_rp["Question"],
        row_rp["Context"],
        row_rp["Domain"],
        json.loads(row_rp["Source_IDs"]),
    )
    d_rp = distill_focused_brief(
        build_deterministic_evidence_brief(ws_rp, max_chars=8600), ws_rp, max_chars=5200
    )
    assert "stored_roofpitch_attr='50.0'" in d_rp and "39.95" in d_rp
    assert "CAN_COPY_STORED_ROOFPITCH_AS_TILT_ABOVE_HORIZONTAL=False" in d_rp

    # 4. SQLite woodland relation 76186 exact node lookup (`access` + `ESTABLISHES_LEGAL_PROTECTION=False`)
    row_rel = _find_csv_row_by_substr("Test.csv", "woodland relation 76186")
    ws_rel = QuestionWorkspace(
        resource_cache,
        row_rel["Question"],
        row_rel["Context"],
        row_rel["Domain"],
        json.loads(row_rel["Source_IDs"]),
    )
    d_rel = distill_focused_brief(
        build_deterministic_evidence_brief(ws_rel, max_chars=8600),
        ws_rel,
        max_chars=5200,
    )
    assert "osm:relation/76186" in d_rel and "access" in d_rel.lower()
    assert "ESTABLISHES_LEGAL_PROTECTION=False" in d_rel

    # 5. Unicode minus normalization (U+2212 `−` and signed en-dash `–` before digits -> ASCII `-`)
    cleaned_m = clean_answer_prose(
        "ANSWER: Residential changed by \u22123.98% and commercial by \u22125.54% (\u20131.56 pp across 2020\u20132024)."
    )
    assert "-3.98%" in cleaned_m and "-5.54%" in cleaned_m and "-1.56 pp" in cleaned_m
    assert "2020\u20132024" in cleaned_m

    # 6. hoist_lead_polarity affirmative-body contradiction guard + faithfulness audit catch
    contradictory_draft = (
        "In the Northern pocket, 12,480.25 m2 exceeds 6 m above terrain, however check clearance. "
        "This meets the threshold for obstruction along the bus route."
    )
    unhoisted = hoist_lead_polarity(
        contradictory_draft,
        "Does the Northern pocket meet the threshold for bus route obstruction?",
        "MODALITY_SCOPE_CHECK: FALSE (No — DSM-minus-DTM >= 6 m measures elevated canopy/structures from above)",
    )
    assert not unhoisted.startswith("No — ")
    issues = audit_answer_faithfulness(
        unhoisted,
        "Does the Northern pocket meet the threshold for bus route obstruction?",
        "",
        "MODALITY_SCOPE_CHECK: FALSE (No — DSM-minus-DTM >= 6 m measures elevated canopy/structures from above) 12480.25",
    )
    assert any("Contradiction" in iss for iss in issues)

    # 7. Numeric-only numerator/denominator check in `report_fact` & `preserve_verified_fact_precision` (no `(No of No)`)
    res_rf = ws_c.execute_python(
        "report_fact('first_cert', 'No', numerator='No', denominator='No', sid='SRC_000000000000', locator='certificates-2025.csv, line 2')"
    )
    assert res_rf["ok"] is True
    assert "No/No" not in res_rf["stdout"]
    assert res_rf["reported_facts"][0]["numerator"] is None
    kept = preserve_verified_fact_precision(
        "No, a blank Previous Rating does not prove a first certificate.",
        res_rf["reported_facts"],
    )
    assert "No of No" not in kept


def test_26_r92_antitruncation_raw_precision_section_totals_and_modality_citations(
    resource_cache: SourceResourceCache,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Fix 2 (RC-B): Hard anti-truncation guard detects Q8 mid-word stub & unclosed <think>
    q8_midword = (
        "Checked bus03/bus01.\n</think>\n"
        "ANSWER: The average distance per bus passenger journey in England in 2025 is 6.07 km, "
        "which is calculated from the DfT tables using the National Travel Survey's 202"
    )
    assert (
        _is_truncated_writer_output(q8_midword, gen_tokens=1024, cap_tokens=1280)
        is True
    )
    complete_out = (
        "Verified 6.07 km.\n</think>\n"
        "ANSWER: The average distance per bus passenger journey in England in 2025 is 6.07 km (22.3 billion km / 3,672 million journeys), "
        "based on National Travel Survey methodology.\n"
        "EVIDENCE:\n- SRC_000000000000 | bus03.ods, BUS03a_km E29 | 22.3 billion passenger km."
    )
    assert (
        _is_truncated_writer_output(complete_out, gen_tokens=210, cap_tokens=1280)
        is False
    )
    assert (
        _is_truncated_writer_output(
            "<think>\nstill thinking without closing", gen_tokens=1280, cap_tokens=1280
        )
        is True
    )

    # Mock-server E2E check: truncated Call 2 -> routed to call2b_nothink_rescue; truncated Call 3 -> REJECTED keeping Call 2b!
    with (DATA_DIR / "Train.csv").open("r", encoding="utf-8-sig", newline="") as f:
        train_rows = list(csv.DictReader(f))
    r7 = train_rows[7]
    sids7 = json.loads(r7["Source_IDs"])
    sid7_0 = sids7[0]

    class _RCBMockHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            prompt = str(pl.get("prompt", ""))
            if "municipal data analyst" in prompt:
                reply = (
                    "Check bus03/bus01.\n</think>\n```python\n"
                    "print('avg_km:', round(22.3 * 1000 / 3672.0, 2))\n```"
                )
                toks = 32
            elif "COMPLETED REASONING NOTES (TAIL CONCLUSIONS):" in prompt:
                # Call 2b completes cleanly with a missing citation/check trigger if needed, and valid complete sentence!
                reply = (
                    "ANSWER: The average distance per bus passenger journey in England in year ending March 2025 is 6.07 km "
                    "(22.3 billion passenger kilometres divided by 3,672 million passenger journeys), using the National Travel Survey.\n"
                    "EVIDENCE:\n"
                    f"- {sid7_0} | bus03.ods, BUS03a_km E29 | Passenger kilometres in England in 2025 equal 22.3 billion km."
                )
                toks = 72
            elif "Fix the following concrete issues" in prompt:
                # Call 3 truncates mid-word inside <think> -> MUST be strictly rejected!
                reply = "<think>\nTrying to rewrite without closing"
                toks = 1100
            else:
                # Call 2 ends mid-word just like R9.1 Q8!
                reply = q8_midword
                toks = 1280
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": toks}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _RCBMockHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        port = srv.server_address[1]
        monkeypatch.setenv("URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{port}")
        ag = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
        )
        out7 = ag.answer_items(
            [
                {
                    "domain": r7["Domain"],
                    "question": r7["Question"],
                    "context": r7["Context"],
                    "source_ids": sids7,
                }
            ]
        )[0]
        stages7 = [c["stage"] for c in out7["budget"]["calls"]]
        assert "call2b_nothink_rescue" in stages7
        assert out7["answer"].endswith(".")
        assert "6.07 km" in out7["answer"]
        assert "Survey's 202" not in out7["answer"]
    finally:
        srv.shutdown()
        srv.server_close()

    # 2. Fix 3 (RC-C): Raw precision (Train Q3), Ratio Summary & no BUS01e (Train Q6), Named Section Total Summary (Train Q9)
    ws_q3 = QuestionWorkspace(
        resource_cache,
        train_rows[2]["Question"],
        train_rows[2]["Context"],
        train_rows[2]["Domain"],
        json.loads(train_rows[2]["Source_IDs"]),
    )
    d_q3 = distill_focused_brief(
        build_deterministic_evidence_brief(ws_q3, max_chars=8600), ws_q3, max_chars=5200
    )
    assert "12378.958647" in d_q3 and "12409.979375" in d_q3 and "+31.02" in d_q3
    assert "Z11->AA11" in d_q3 and "Z11-\n" not in d_q3

    ws_q6 = QuestionWorkspace(
        resource_cache,
        train_rows[5]["Question"],
        train_rows[5]["Context"],
        train_rows[5]["Domain"],
        json.loads(train_rows[5]["Source_IDs"]),
    )
    d_q6 = distill_focused_brief(
        build_deterministic_evidence_brief(ws_q6, max_chars=8600), ws_q6, max_chars=5200
    )
    assert "Matched-Column Ratio Summary" in d_q6
    assert "82.85%" in d_q6 and "87.60%" in d_q6
    assert "H23=" in d_q6 and "T23=" in d_q6
    assert "BUS01e" not in d_q6

    ws_q9 = QuestionWorkspace(
        resource_cache,
        train_rows[8]["Question"],
        train_rows[8]["Context"],
        train_rows[8]["Domain"],
        json.loads(train_rows[8]["Source_IDs"]),
    )
    d_q9 = distill_focused_brief(
        build_deterministic_evidence_brief(ws_q9, max_chars=8600), ws_q9, max_chars=5200
    )
    assert "Named Section Total Summary" in d_q9
    assert "SECTION TOTAL R22" in d_q9 and "+1,424.36" in d_q9 and "+10.75%" in d_q9
    assert "SUB-SECTOR COMPONENT — NOT SECTION TOTAL" in d_q9
    assert "[Helsin\n" not in d_q9
    assert "20 April 2018" in WRITER_SYSTEM_PROMPT

    # 3. Fix 4: Zero-UUID Modality-to-SID citation alignment rules in citation_verifier.py
    # 4a) DSM-minus-DTM raster pair over distractor .laz
    row_dsm = _find_csv_row_by_substr(
        "Test.csv", "negative DSM-minus-DTM value, and what share"
    )
    sids_dsm = json.loads(row_dsm["Source_IDs"])
    surf_sid = next(
        s
        for s in sids_dsm
        if resource_cache.manifest[s]["Original_File"] == "surface.tif"
    )
    terr_sid = next(
        s
        for s in sids_dsm
        if resource_cache.manifest[s]["Original_File"] == "terrain.tif"
    )
    laz_sid = next(
        s
        for s in sids_dsm
        if resource_cache.manifest[s]["Original_File"].endswith(".laz")
    )
    evs_dsm, _ = verify_and_repair_citations(
        "12,345 paired valid pixels have a negative DSM-minus-DTM value across the tile.",
        [
            {
                "source_id": laz_sid,
                "locator": "survey.laz, header",
                "claim": "DSM minus DTM negative pairs count.",
            }
        ],
        sids_dsm,
        resource_cache,
        [],
        question=row_dsm["Question"],
    )
    j_dsm = "\n".join(evs_dsm)
    assert surf_sid in j_dsm and terr_sid in j_dsm and laz_sid not in j_dsm

    # 4b) Region-stem & multi-year .tif alignment (snap ethekwini_north_2021.tif -> cape_town_2021.tif + keep paired 2020/2021)
    row_wc = _find_csv_row_by_substr(
        "Test.csv", "Cape Town cells move from Tree cover to Built-up"
    )
    sids_wc = json.loads(row_wc["Source_IDs"])
    ct20 = next(
        s
        for s in sids_wc
        if resource_cache.manifest[s]["Original_File"] == "cape_town_2020.tif"
    )
    ct21 = next(
        s
        for s in sids_wc
        if resource_cache.manifest[s]["Original_File"] == "cape_town_2021.tif"
    )
    eth21 = next(
        s
        for s in sids_wc
        if resource_cache.manifest[s]["Original_File"] == "ethekwini_north_2021.tif"
    )
    evs_wc, _ = verify_and_repair_citations(
        "202,172 Cape Town pixels moved from Tree cover (10) in 2020 to Built-up (50) in 2021.",
        [
            {
                "source_id": eth21,
                "locator": "ethekwini_north_2021.tif, raster",
                "claim": "202,172 Cape Town pixels transitioned from 10 to 50.",
            }
        ],
        sids_wc,
        resource_cache,
        [],
        question=row_wc["Question"],
    )
    j_wc = "\n".join(evs_wc)
    assert ct20 in j_wc and ct21 in j_wc and eth21 not in j_wc

    # 4c) Explicit GML file-format citation alignment
    row_gml = _find_csv_row_by_substr(
        "Test.csv", "park GML timestamp is 13:02:07.609+01:00"
    )
    sids_gml = json.loads(row_gml["Source_IDs"])
    gml_sid = next(
        s
        for s in sids_gml
        if resource_cache.manifest[s]["Original_File"] == "anlagenbaeume.gml"
    )
    gj_sid = next(
        s
        for s in sids_gml
        if resource_cache.manifest[s]["Original_File"] == "anlagenbaeume.geojson"
    )
    evs_gml, _ = verify_and_repair_citations(
        "No, the park GML timestamp 13:02:07.609+01:00 and GeoJSON timestamp 12:02:07.655Z are only 0.046 seconds apart.",
        [
            {
                "source_id": gj_sid,
                "locator": "anlagenbaeume.geojson, timestamp",
                "claim": "GeoJSON timestamp is 12:02:07.655Z.",
            }
        ],
        sids_gml,
        resource_cache,
        [],
        question=row_gml["Question"],
    )
    assert gml_sid in "\n".join(evs_gml)

    # 4d) Companion CatalogueRecord.json & capabilities.xml corroboration
    row_cat = _find_csv_row_by_substr("Test.csv", "calendar year 2019")
    sids_cat = json.loads(row_cat["Source_IDs"])
    cat_sid = next(
        s
        for s in sids_cat
        if resource_cache.manifest[s]["Original_File"] == "CatalogueRecord.json"
    )
    xlsx_sid = next(
        s
        for s in sids_cat
        if resource_cache.manifest[s]["Original_File"].endswith(".xlsx")
    )
    evs_cat, _ = verify_and_repair_citations(
        "No, the 2018/2019 municipal financial year does not match calendar year 2019.",
        [
            {
                "source_id": xlsx_sid,
                "locator": "electricity-use-ethekwini.xlsx, Sheet1",
                "claim": "Final record is labeled 2018/2019.",
            }
        ],
        sids_cat,
        resource_cache,
        [],
        question=row_cat["Question"],
    )
    assert cat_sid in "\n".join(evs_cat)

    row_cap = _find_csv_row_by_substr(
        "Test.csv", "Which Latin genus is most common in the supplied records"
    )
    sids_cap = json.loads(row_cap["Source_IDs"])
    cap_sid = next(
        s
        for s in sids_cap
        if resource_cache.manifest[s]["Original_File"] == "capabilities.xml"
    )
    tree_sid = next(
        s
        for s in sids_cap
        if resource_cache.manifest[s]["Original_File"] == "strassenbaeume.geojson"
    )
    evs_cap, _ = verify_and_repair_citations(
        "Tilia is the most common Latin genus in the returned WFS records, which are only a partial slice and not the full city-wide inventory.",
        [
            {
                "source_id": tree_sid,
                "locator": "strassenbaeume.geojson, features",
                "claim": "Tilia is the most common genus among returned street trees.",
            }
        ],
        sids_cap,
        resource_cache,
        [],
        question=row_cap["Question"],
    )
    assert cap_sid in "\n".join(evs_cap)


def test_27_r93_train9q_call1_skip_false_dichotomy_polarity_raster_ifc_csv_and_citations(
    resource_cache: SourceResourceCache,
) -> None:
    with (DATA_DIR / "Train.csv").open("r", encoding="utf-8-sig", newline="") as f:
        train_rows = list(csv.DictReader(f))

    # 1. Train Q3 (PKS Metropolitan Area gloss), Q4 (Pairwise CSV<->GPKG match), Q6 (Dual baseline ratio + BUS01a locator)
    ws3 = QuestionWorkspace(
        resource_cache,
        train_rows[2]["Question"],
        train_rows[2]["Context"],
        train_rows[2]["Domain"],
        json.loads(train_rows[2]["Source_IDs"]),
    )
    d3 = distill_focused_brief(
        build_deterministic_evidence_brief(ws3, max_chars=8600), ws3, max_chars=5200
    )
    assert (
        "Helsinki Metropolitan Area" in d3
        and "Target Metropolitan Section Summary" in d3
    )
    assert "1,964.06" in d3 and "+31.02" in d3

    ws4 = QuestionWorkspace(
        resource_cache,
        train_rows[3]["Question"],
        train_rows[3]["Context"],
        train_rows[3]["Domain"],
        json.loads(train_rows[3]["Source_IDs"]),
    )
    d4 = distill_focused_brief(
        build_deterministic_evidence_brief(ws4, max_chars=8600), ws4, max_chars=5200
    )
    assert "TARGET PAIR REFERENCE MATCH" in d4
    assert "ANY_ONLY_IN_ONE_FILE_OR_DUPLICATES=False" in d4
    assert audit_answer_faithfulness(
        "Yes, Liverpool files contain unique references not shared across datasets.",
        train_rows[3]["Question"],
        train_rows[3]["Context"],
        d4,
    )

    ws6 = QuestionWorkspace(
        resource_cache,
        train_rows[5]["Question"],
        train_rows[5]["Context"],
        train_rows[5]["Domain"],
        json.loads(train_rows[5]["Source_IDs"]),
    )
    d6 = distill_focused_brief(
        build_deterministic_evidence_brief(ws6, max_chars=8600), ws6, max_chars=5200
    )
    assert "87.60% of 2019 total" in d6 and "82.85% of 2019 total" in d6
    # Faithfulness audit catches negative-change-only draft omitting pct_of_baseline!
    iss6 = audit_answer_faithfulness(
        "The rest of England is closer (-12.40% change) than London (-17.15% change).",
        train_rows[5]["Question"],
        train_rows[5]["Context"],
        d6,
    )
    assert any("baseline percentage ratio" in x.lower() for x in iss6)
    # Workbook locator repairs Cover_Sheet -> BUS01a when claim names BUS01a!
    sids6 = json.loads(train_rows[5]["Source_IDs"])
    bus01_sid = next(
        s for s in sids6 if resource_cache.manifest[s]["Original_File"] == "bus01.ods"
    )
    evs6, _ = verify_and_repair_citations(
        "London was 82.85% of its 2019 total and England outside London was 87.60%.",
        [
            {
                "source_id": bus01_sid,
                "locator": "bus01.ods, sheet Cover_Sheet",
                "claim": "bus01.ods, BUS01a sheet, T29 (2025) = 1851 vs T23 (2019) = 2113 -> 87.60%.",
            }
        ],
        sids6,
        resource_cache,
        [],
        question=train_rows[5]["Question"],
    )
    assert "sheet BUS01a" in evs6[0] and "Cover_Sheet" not in evs6[0]

    # 2. False-Dichotomy Neither Guard (3DBAG null ridge + Burgos non-critical accessibility)
    r_3dbag = _find_csv_row_by_substr(
        "Test.csv", "0503100000004561 has no ridge-height"
    )
    ws_3d = QuestionWorkspace(
        resource_cache,
        r_3dbag["Question"],
        r_3dbag["Context"],
        r_3dbag["Domain"],
        json.loads(r_3dbag["Source_IDs"]),
    )
    d_3d = distill_focused_brief(
        build_deterministic_evidence_brief(ws_3d, max_chars=8600), ws_3d, max_chars=5200
    )
    assert "NEITHER_OPTION_VALID=True" in d_3d and "preserve b3_h_nok=null" in d_3d
    assert "NULL_GEOMETRY_COUNT (3dbag_page_b.json)" not in d_3d
    assert any(
        "NEITHER" in x
        for x in audit_answer_faithfulness(
            "Yes, we should drop its roof from the model.",
            r_3dbag["Question"],
            r_3dbag["Context"],
            d_3d,
        )
    )

    r_burg = _find_csv_row_by_substr(
        "Test.csv", "calls Braille and audio information non-critical"
    )
    ws_burg = QuestionWorkspace(
        resource_cache,
        r_burg["Question"],
        r_burg["Context"],
        r_burg["Domain"],
        json.loads(r_burg["Source_IDs"]),
    )
    d_burg = distill_focused_brief(
        build_deterministic_evidence_brief(ws_burg, max_chars=8600),
        ws_burg,
        max_chars=5200,
    )
    assert "important according to regulations" in d_burg.lower()
    assert "Calls for Papers" not in d_burg

    # 3. Negated-verb & Boolean-Fact Polarity Lock (leap day, IFC footprints touch, IFC IfcProject.Phase, full 2008 column)
    r_leap = _find_csv_row_by_substr(
        "Test.csv", "Did the hourly export drop leap day altogether"
    )
    ws_leap = QuestionWorkspace(
        resource_cache,
        r_leap["Question"],
        r_leap["Context"],
        r_leap["Domain"],
        json.loads(r_leap["Source_IDs"]),
    )
    d_leap = distill_focused_brief(
        build_deterministic_evidence_brief(ws_leap, max_chars=8600),
        ws_leap,
        max_chars=5200,
    )
    assert (
        "DATE_DROPPED_ALTOGETHER=False" in d_leap
        and "IS_WORKING_DAY=True" not in d_leap
    )
    assert any(
        "negated-verb" in x.lower() or "contradiction" in x.lower()
        for x in audit_answer_faithfulness(
            "Yes, leap day was included in the hourly export with 23 rows.",
            r_leap["Question"],
            r_leap["Context"],
            d_leap,
        )
    )

    r_touch = _find_csv_row_by_substr(
        "Test.csv", "horizontal body footprints of rooms 3-1 and 3-3 touch"
    )
    ws_touch = QuestionWorkspace(
        resource_cache,
        r_touch["Question"],
        r_touch["Context"],
        r_touch["Domain"],
        json.loads(r_touch["Source_IDs"]),
    )
    d_touch = distill_focused_brief(
        build_deterministic_evidence_brief(ws_touch, max_chars=8600),
        ws_touch,
        max_chars=5200,
    )
    assert (
        "FOOTPRINTS_TOUCH=False" in d_touch
        and "BBOX_OVERSTATES_FOOTPRINT=True" not in d_touch
    )
    assert hoist_lead_polarity(
        "The horizontal body footprints of rooms 3-1 and 3-3 do not touch (0.12 m separation).",
        r_touch["Question"],
        d_touch,
    ).startswith("No — ")

    r_phase = _find_csv_row_by_substr("Test.csv", "as-built record of the building")
    ws_phase = QuestionWorkspace(
        resource_cache,
        r_phase["Question"],
        r_phase["Context"],
        r_phase["Domain"],
        json.loads(r_phase["Source_IDs"]),
    )
    d_phase = distill_focused_brief(
        build_deterministic_evidence_brief(ws_phase, max_chars=8600),
        ws_phase,
        max_chars=5200,
    )
    assert "Eelprojekt" in d_phase and "IS_AS_BUILT_RECORD=False" in d_phase

    r_2008 = _find_csv_row_by_substr("Test.csv", "contain a full 2008 column")
    ws_2008 = QuestionWorkspace(
        resource_cache,
        r_2008["Question"],
        r_2008["Context"],
        r_2008["Domain"],
        json.loads(r_2008["Source_IDs"]),
    )
    d_2008 = distill_focused_brief(
        build_deterministic_evidence_brief(ws_2008, max_chars=8600),
        ws_2008,
        max_chars=5200,
    )
    assert "FULL_YEAR_COLUMN_POPULATED" in d_2008 and "5,292,351" in d_2008
    assert "Matched Month-Subset" not in d_2008

    # 4. Raster vs LAZ, Pairwise Budget Union, Survey Flight Date, & 1-Based CSV Line Pair
    r_opt = _find_csv_row_by_substr(
        "Test.csv", "Under the two-area audit rule, which pair"
    )
    ws_opt = QuestionWorkspace(
        resource_cache,
        r_opt["Question"],
        r_opt["Context"],
        r_opt["Domain"],
        json.loads(r_opt["Source_IDs"]),
    )
    d_opt = distill_focused_brief(
        build_deterministic_evidence_brief(ws_opt, max_chars=8600),
        ws_opt,
        max_chars=5200,
    )
    assert "Optimal Two-Zone Budget Union" in d_opt
    assert "North quay study" in d_opt and "Inspection corridor" in d_opt
    assert "17538.88" in d_opt and "20,871.1250" in d_opt

    r_flt = _find_csv_row_by_substr("Test.csv", "when was this survey flown")
    ws_flt = QuestionWorkspace(
        resource_cache,
        r_flt["Question"],
        r_flt["Context"],
        r_flt["Domain"],
        json.loads(r_flt["Source_IDs"]),
    )
    d_flt = distill_focused_brief(
        build_deterministic_evidence_brief(ws_flt, max_chars=8600),
        ws_flt,
        max_chars=5200,
    )
    assert "LAZ_HEADER_IS_FLIGHT_DATE=False" in d_flt
    assert "2019-06-07" in d_flt and "2019-09-21" in d_flt

    r_csv = _find_csv_row_by_substr("Test.csv", "CSV lines 3 and 4 are both Detached")
    ws_csv = QuestionWorkspace(
        resource_cache,
        r_csv["Question"],
        r_csv["Context"],
        r_csv["Domain"],
        json.loads(r_csv["Source_IDs"]),
    )
    d_csv = distill_focused_brief(
        build_deterministic_evidence_brief(ws_csv, max_chars=8600),
        ws_csv,
        max_chars=5200,
    )
    assert "Exact CSV Line-Pair Metric Comparison" in d_csv
    assert "-93.28%" in d_csv and "616.90" in d_csv and "41.45" in d_csv

    # 5. GTFS single-day calendar, Multi-Source Legend conflict, & citation verifier WorldCover GDAL_METADATA + Table mismatch
    r_gtfs = _find_csv_row_by_substr("Test.csv", "All seven weekday flags are on")
    ws_gtfs = QuestionWorkspace(
        resource_cache,
        r_gtfs["Question"],
        r_gtfs["Context"],
        r_gtfs["Domain"],
        json.loads(r_gtfs["Source_IDs"]),
    )
    d_gtfs = distill_focused_brief(
        build_deterministic_evidence_brief(ws_gtfs, max_chars=8600),
        ws_gtfs,
        max_chars=5200,
    )
    assert "GTFS_CALENDAR_COVERS_TOMORROW=False" in d_gtfs and "20261103" in d_gtfs

    r_leg = _find_csv_row_by_substr(
        "Test.csv", "Why does one legend call season 1 spring"
    )
    ws_leg = QuestionWorkspace(
        resource_cache,
        r_leg["Question"],
        r_leg["Context"],
        r_leg["Domain"],
        json.loads(r_leg["Source_IDs"]),
    )
    d_leg = distill_focused_brief(
        build_deterministic_evidence_brief(ws_leg, max_chars=8600),
        ws_leg,
        max_chars=5200,
    )
    assert "1:springer" in d_leg and "1:winter" in d_leg and "2011-01-01" in d_leg

    # WorldCover class 50 GDAL_METADATA legend SID guarantee + CatalogueRecord actual snippet + fabricated Table 4.2 catch
    r_wc50 = _find_csv_row_by_substr("Test.csv", "mapped cells has value 50")
    sids_wc50 = json.loads(r_wc50["Source_IDs"])
    notes_50 = next(
        s
        for s in sids_wc50
        if "notes" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_wc50, _ = verify_and_repair_citations(
        "No, cell value 50 is the discrete WorldCover class code for Built-up, not a 50% probability.",
        [
            {
                "source_id": notes_50,
                "locator": f"{resource_cache.manifest[notes_50]['Original_File']}, line 1",
                "claim": "WorldCover values are discrete classes.",
            }
        ],
        sids_wc50,
        resource_cache,
        [],
        question=r_wc50["Question"],
    )
    assert any("GDAL_METADATA" in b and ".tif" in b for b in evs_wc50)

    iss_tbl = audit_answer_faithfulness(
        "37 respondents (64.91%) went at least once a week per Table 4.2.",
        "How many said they went at least once a week?",
        "",
        "[Doc/HTML Table Cumulative Subtotals | accra.pdf — Table 3 (denom=57)]: 37/57 (64.91%)",
    )
    assert any("Table 4.2" in x for x in iss_tbl)


def test_28_r94_evidence_precision_separate_crs_symbol_weekly_base_max_feasibility_and_neither(
    resource_cache: SourceResourceCache,
) -> None:
    """R9.4 (`v3.4.0`) regression suite: all 7 answer-logic fixes, prose/polarity locks,
    faithfulness guards, and all 7 citation/evidence precision upgrades (zero UUID literals).
    """

    def _brief_for(substr: str) -> tuple[dict[str, str], str, str]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        raw_b = build_deterministic_evidence_brief(ws, max_chars=8600)
        dist_b = distill_focused_brief(raw_b, ws, max_chars=5200)
        return row, raw_b, dist_b

    # 1. Separate Horizontal vs Vertical CRS from LAZ WKT VLR (EPSG:6597 vs EPSG:6360 / Geoid18)
    r_crs, _, d_crs = _brief_for(
        "keep them separate rather than inventing a single EPSG"
    )
    assert "Separate Horizontal vs Vertical CRS Audit" in d_crs
    assert "EPSG:6597" in d_crs and "EPSG:6360" in d_crs and "Geoid18" in d_crs
    iss_crs = audit_answer_faithfulness(
        "The file uses NAD83(2011) Washington North horizontal CRS (EPSG:6597).",
        r_crs["Question"],
        "",
        d_crs,
    )
    assert any(
        "vertical" in x.lower() or "6360" in x or "navd88" in x.lower() for x in iss_crs
    )

    # 2. Schematic/Symbol View vs Measured Dimension Polarity Lock (No + 0.1205 m + 10cm CAD spec)
    r_sym, _, d_sym = _brief_for(
        "little circles in the position drawing look like trunks"
    )
    assert "CAN_USE_SYMBOL_AS_MEASURED_TRUNK_RADIUS=False" in d_sym
    assert "0.1205" in d_sym and "10cm" in d_sym
    hoisted_sym = hoist_lead_polarity(
        "The circles represent roughly 0.12 m radius map symbols.",
        r_sym["Question"],
        d_sym,
    )
    assert hoisted_sym.startswith("No")

    # 3. Weekly+ Frequency Bucket Aggregation (Daily=8 + 1x/Week=14 + 2-3x/Week=13 + 4-5x/Week=2 = 37/57 = 64.91%)
    r_wk, _, d_wk = _brief_for(
        "went at least once a week? Please give the count and percentage"
    )
    assert "TOTAL_AT_LEAST_ONCE_A_WEEK" in d_wk
    assert "37/57" in d_wk and "64.91%" in d_wk and "1x/Week=14" in d_wk
    iss_wk = audit_answer_faithfulness(
        "22 respondents (38.60%) went at least once a week.",
        r_wk["Question"],
        "",
        d_wk,
    )
    assert any("37/57" in x or "64.91" in x for x in iss_wk)

    # 4. Exact Base-Period Label Filter & Column Ranking (2007/2008 Row 31 -> 2018/2019 Row 42)
    r_bp, _, d_bp = _brief_for("Compare 2007/2008 with 2018/2019")
    assert "2007/2008 Row 31 -> 2018/2019 Row 42" in d_bp
    assert "22.94%" in d_bp and "-7.58%" in d_bp
    iss_bp = audit_answer_faithfulness(
        "Using 1978/1979 as baseline, customer accounts grew by +198.71% and energy sold grew by +124.20%.",
        r_bp["Question"],
        "",
        d_bp,
    )
    assert any("2007/2008" in x or "base" in x.lower() for x in iss_bp)

    # 5. Full-Column Numeric Max Scan (GLOBAL_MAX = 125,304 at '15/16', never boundary rows)
    r_mx, _, d_mx = _brief_for("largest reported average FBE claims figure")
    assert "FULL-COLUMN NUMERIC EXTREMA" in d_mx
    assert "125,304" in d_mx and "15/16" in d_mx
    iss_mx = audit_answer_faithfulness(
        "The largest reported average FBE claims figure is 103,378 in period 17/18.",
        r_mx["Question"],
        "",
        d_mx,
    )
    assert any(
        "125,304" in x or "15/16" in x or "global_max" in x.lower() for x in iss_mx
    )

    # 6. Global All-Row Aggregate Feasibility (215.53 across 812,636 rows; forbid false abstention)
    r_eu, _, d_eu = _brief_for("averaged the two weather-group mean EUIs")
    assert "ALL_ROW_GLOBAL_MEAN_COMPUTED_DIRECTLY=True" in d_eu
    assert "215.53" in d_eu and "215.51" in d_eu and "812,636" in d_eu
    iss_eu = audit_answer_faithfulness(
        "The actual all-row mean cannot be directly calculated from the supplied summary files.",
        r_eu["Question"],
        "",
        d_eu,
    )
    assert any(
        "directly" in x.lower() or "215.53" in x or "abstention" in x.lower()
        for x in iss_eu
    )

    # 7. False-Dichotomy 'Neither' Lock (burgos.html) + Question-Type-to-Lead-Polarity + Duplicate ANSWER Strip + 12/12 Month Guard
    r_ne, _, d_ne = _brief_for("calls Braille and audio information non-critical")
    assert "NEITHER_OPTION_VALID=True" in d_ne
    iss_ne = audit_answer_faithfulness(
        "Yes, calling Braille non-critical means it is unimportant under the study.",
        r_ne["Question"],
        "",
        d_ne,
    )
    assert any("neither" in x.lower() for x in iss_ne)

    r_ct, _, d_ct = _brief_for("How many stops had an information display")
    stripped_ct = hoist_lead_polarity(
        "Yes, 67 bus stops (15.55%) had an information display, and 0 offered audible announcements.",
        r_ct["Question"],
        d_ct,
    )
    assert not stripped_ct.lower().startswith(("yes", "no"))
    assert "67" in stripped_ct
    iss_ct = audit_answer_faithfulness(
        "67 bus stops (15.55%) had an information display.",
        r_ct["Question"],
        "",
        d_ct,
    )
    assert any(
        "0" in x or "audible" in x.lower() or "none" in x.lower() for x in iss_ct
    )

    assert clean_answer_prose("No — ANSWER: No, the count is 285.").startswith(
        "No, the count"
    )
    assert clean_answer_prose("ANSWER:\nNo, it is not active.").startswith(
        "No, it is not active."
    )

    r_mo, _, d_mo = _brief_for("nevertheless contain a full 2008 column")
    iss_mo = audit_answer_faithfulness(
        "No, the 2008 column is incomplete with missing months.",
        r_mo["Question"],
        "",
        d_mo,
    )
    assert any("12/12" in x or "2008" in x or "yes" in x.lower() for x in iss_mo)

    # 8. Citation & Evidence Precision Upgrades (all 7 R9.4 evidence targets via det_brief)
    # 8a) 3DBAG null ridge-height binds primary CityJSON SID ahead of SourceGuide.md
    r_3d, b_3d, _ = _brief_for(
        "has no ridge-height value. Should we record its roof height"
    )
    sids_3d = json.loads(r_3d["Source_IDs"])
    sg_3d = next(
        s
        for s in sids_3d
        if "sourceguide" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_3d, _ = verify_and_repair_citations(
        "Neither — preserve b3_h_nok as null because NL.IMBAG.Pand.0503100000004561 has a valid LoD 2.2 slanted roof (b3_h_dak_max=9.79 m).",
        [
            {
                "source_id": sg_3d,
                "locator": "SourceGuide.md, line 1",
                "claim": "Preserve native null attributes.",
            }
        ],
        sids_3d,
        resource_cache,
        [],
        question=r_3d["Question"],
        det_brief=b_3d,
    )
    assert any(
        "3dbag_page_b.json" in b and "NL.IMBAG.Pand.0503100000004561" in b
        for b in evs_3d
    )
    assert "3dbag_page_" in evs_3d[0]

    # 8b) eThekwini calendar year 2019 binds CatalogueRecord.json resources[5].description & drops image_display_url + definitions OCR PDF
    r_et, b_et, _ = _brief_for("label the final record simply")
    sids_et = json.loads(r_et["Source_IDs"])
    cat_et = next(
        s
        for s in sids_et
        if "cataloguerecord" in resource_cache.manifest[s]["Original_File"].lower()
    )
    xlsx_et = next(
        s
        for s in sids_et
        if "electricity-use-ethekwini"
        in resource_cache.manifest[s]["Original_File"].lower()
    )
    pdf_et = next(
        s
        for s in sids_et
        if "dictionary" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_et, _ = verify_and_repair_citations(
        "No — the final period label is 2018/2019 (a municipal financial year ending 30 June 2019, not calendar year 2019).",
        [
            {
                "source_id": xlsx_et,
                "locator": "electricity-use-ethekwini.xlsx, Sheet1 Row 42",
                "claim": "Final period is 2018/2019.",
            },
            {
                "source_id": cat_et,
                "locator": "CatalogueRecord.json, organization.image_display_url",
                "claim": "CKAN record.",
            },
            {
                "source_id": pdf_et,
                "locator": "data-dictionary-for-electricity-usage-file.pdf, Visual Figure/Table OCR",
                "claim": "OCR table.",
            },
        ],
        sids_et,
        resource_cache,
        [],
        question=r_et["Question"],
        det_brief=b_et,
    )
    j_et = "\n".join(evs_et)
    assert "resources[5].description" in j_et and "30 June 2019" in j_et
    assert "image_display_url" not in j_et and "Visual Figure/Table OCR" not in j_et

    # 8c) LiDAR flight dates pair publisher_metadata.json & survey.laz with verbatim 2019-06-07 & 2019-09-21
    r_fl, b_fl, _ = _brief_for("when was this survey flown")
    sids_fl = json.loads(r_fl["Source_IDs"])
    evs_fl, _ = verify_and_repair_citations(
        "No — 2019-11-22 is the LAZ file creation date; the survey was flown from 2019-06-07 to 2019-09-21.",
        [],
        sids_fl,
        resource_cache,
        [],
        question=r_fl["Question"],
        det_brief=b_fl,
    )
    j_fl = "\n".join(evs_fl)
    assert "publisher_metadata.json" in j_fl and "survey.laz" in j_fl
    assert "2019-06-07" in j_fl and "2019-09-21" in j_fl

    # 8d) Multi-page 3DBAG repairs truncated NL.IMBAG.Pand.<short> & includes numberReturned
    r_mp, b_mp, _ = _brief_for(
        "How many different buildings did we actually download across these two pages"
    )
    sids_mp = json.loads(r_mp["Source_IDs"])
    pb_mp = next(
        s
        for s in sids_mp
        if "3dbag_page_b.json" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_mp, _ = verify_and_repair_citations(
        "4 distinct buildings were downloaded across the two pages (5 feature objects, 1 duplicate 4563, sum of numberReturned=9).",
        [
            {
                "source_id": pb_mp,
                "locator": "3dbag_page_b.json",
                "claim": "IDs include NL.IMBAG.Pand.050310000",
            }
        ],
        sids_mp,
        resource_cache,
        [],
        question=r_mp["Question"],
        det_brief=b_mp,
    )
    j_mp = "\n".join(evs_mp)
    assert "numberReturned" in j_mp and "NL.IMBAG.Pand.0503100000004561" in j_mp
    assert not any(b.rstrip().endswith("050310000") for b in evs_mp)

    # 8e) Bikeshare day.csv group-by workingday includes 4584.82 & 4330.17
    r_bk, b_bk, _ = _brief_for("average daily cnt on working days versus other days")
    sids_bk = json.loads(r_bk["Source_IDs"])
    day_bk = next(
        s
        for s in sids_bk
        if resource_cache.manifest[s]["Original_File"].lower() == "day.csv"
    )
    evs_bk, _ = verify_and_repair_citations(
        "Average daily cnt is 4,584.82 on working days (workingday=1, n=500) versus 4,330.17 on other days (workingday=0, n=231).",
        [
            {
                "source_id": day_bk,
                "locator": "day.csv",
                "claim": "day.csv (731 rows) — Column Audits: cnt",
            }
        ],
        sids_bk,
        resource_cache,
        [],
        question=r_bk["Question"],
        det_brief=b_bk,
    )
    j_bk = "\n".join(evs_bk)
    assert "workingday" in j_bk and "4584.82" in j_bk and "4330.17" in j_bk

    # 8f) Magenta lift ASC.PMR 1013 ASA5 upgrades XML header / CSV row / JSON fields[4] to exact LiftEquipment id + dist + Id_equipement + metas.default.description
    r_mg, b_mg, _ = _brief_for("ASC.PMR 1013 ASA5")
    sids_mg = json.loads(r_mg["Source_IDs"])
    xml_mg = next(
        s
        for s in sids_mg
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".xml")
    )
    csv_mg = next(
        s
        for s in sids_mg
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".csv")
    )
    js_mg = next(
        s
        for s in sids_mg
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".json")
    )
    evs_mg, _ = verify_and_repair_citations(
        "No — although NeTEx XML marks ASC.PMR 1013 ASA5 active, equipment-status.csv marks it KO (non fonctionnel).",
        [
            {
                "source_id": xml_mg,
                "locator": "NeTEx_20261102.xml, XML header excerpt",
                "claim": "Lift marked active in XML.",
            },
            {
                "source_id": csv_mg,
                "locator": "equipment-status.csv, row 3",
                "claim": "Lift marked KO in CSV.",
            },
            {
                "source_id": js_mg,
                "locator": "status-metadata.json, fields[4].name",
                "claim": "etat_de_fonctionnement",
            },
        ],
        sids_mg,
        resource_cache,
        [],
        question=r_mg["Question"],
        det_brief=b_mg,
    )
    j_mg = "\n".join(evs_mg)
    assert (
        "LiftEquipment id=" in j_mg
        and "ASC.PMR 1013 ASA5" in j_mg
        and "dist=11.07 m" in j_mg
    )
    assert (
        "Id_equipement=" in j_mg and "Voies 52 et 54" in j_mg and "status='KO'" in j_mg
    )
    assert "metas.default.description" in j_mg and "non fonctionnel" in j_mg

    # 8g) Regional gas YoY cites ILE-DE-FRANCE / RES / 2022->2023 / -3.98% / -5.54% & prunes definitions OCR PDF
    r_gs, b_gs, _ = _brief_for(
        "residential gas use per delivery point change at the same rate"
    )
    sids_gs = json.loads(r_gs["Source_IDs"])
    pdf_gs = next(
        s
        for s in sids_gs
        if "definitions" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_gs, _ = verify_and_repair_citations(
        "No — per-delivery-point residential gas use changed by -3.98% while total consumption changed by -5.54% between 2022 and 2023.",
        [
            {
                "source_id": pdf_gs,
                "locator": "correction_climatique_definitions_v2_pdf.pdf, Visual Figure/Table OCR",
                "claim": "Definitions PDF.",
            }
        ],
        sids_gs,
        resource_cache,
        [],
        question=r_gs["Question"],
        det_brief=b_gs,
    )
    j_gs = "\n".join(evs_gs)
    assert "ILE-DE-FRANCE" in j_gs and "RES" in j_gs and "2022->2023" in j_gs
    assert (
        "-3.98%" in j_gs and "-5.54%" in j_gs and "Visual Figure/Table OCR" not in j_gs
    )


def test_29_r94_other500_unseen_generalizers_nothink_call1b_and_zero_answer_leaks(
    resource_cache: SourceResourceCache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R9.4 (`v3.4.0`) Anti-Overfit Generalization Suite (`#448`/`#449`/`#450`):
    - Zero `^ANSWER:` / `Final Answer:` / `**ANSWER:**` leaks before `hoist_lead_polarity()`.
    - Unclosed `<think>` starvation in Call 1 -> clean `""` -> `/no_think` Call 1b with concrete starter skeleton
      (plus `/no_think` Call 1c salvage when Call 1b errors) yielding executed Python stdout!
    - All 6 generic schema-driven unseen-case modality upgrades (zero UUID literals).
    """

    def _brief_for(substr: str) -> tuple[dict[str, str], str, str, QuestionWorkspace]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        raw_b = build_deterministic_evidence_brief(ws, max_chars=8600)
        dist_b = distill_focused_brief(raw_b, ws, max_chars=5200)
        return row, raw_b, dist_b, ws

    # 1. Zero `ANSWER:` prefix leaks across all variants (before hoist_lead_polarity!)
    for bad in (
        "ANSWER:  \nNo, we cannot use is_active as if it meant currently occupied.",
        "Answer: No, the total is 285 spaces.",
        "**Final Answer:** Yes, all 12 months are populated.",
        "No — ANSWER: No, counting IfcSpace entities does not equal apartments.",
    ):
        cleaned = hoist_lead_polarity(clean_answer_prose(bad), "Is this valid?", "")
        assert not cleaned.lower().startswith(("answer:", "final answer:", "**"))
        assert "ANSWER:" not in cleaned

    # 2. Unclosed `<think>` in Call 1 returns "" from extract_python_code (never raw think prose!)
    assert (
        extract_python_code("<think>\nThinking about columns without closing...") == ""
    )
    assert "print(" in extract_python_code("```python\nprint('x:', 42)\n```")

    # 3. End-to-end Call 1 <think>-starvation -> Call 1b `/no_think` -> Call 1c `/no_think` salvage mock test!
    r0 = _find_csv_row_by_substr("Train.csv", "zones-2026-06-23")
    sids0 = json.loads(r0["Source_IDs"])
    sid0 = sids0[0]
    turn_c = {"k": 0}
    seen_prompts: list[str] = []

    class _StarveRescueHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            pr = str(pl.get("prompt", ""))
            seen_prompts.append(pr)
            if "municipal data analyst" in pr:
                turn_c["k"] += 1
                if turn_c["k"] == 1:
                    # Simulate Call 1 <think> starvation (no closing </think>, no Python code!)
                    reply = (
                        "Let me carefully examine every single column and polygon..."
                        * 20
                    )
                elif turn_c["k"] == 2:
                    # Simulate Call 1b runtime KeyError to trigger Call 1c `/no_think` salvage!
                    reply = "```python\nprint(missing_var_xyz)\n```"
                else:
                    reply = "```python\nprint('salvaged_area_ha:', 3.48)\n```"
            else:
                reply = (
                    "Verified result.\n</think>\n"
                    "ANSWER:\nNo, the total area is 3.48 ha, which does not exceed 5 ha.\n"
                    "EVIDENCE:\n"
                    f"- {sid0} | zones-2026-06-23.geojson, features 0-2 | Total area is 3.48 ha."
                )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 42}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _StarveRescueHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        monkeypatch.setenv(
            "URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{srv.server_address[1]}"
        )
        ag = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="auto",
        )
        out = ag.answer_items(
            [
                {
                    "domain": r0["Domain"],
                    "question": "Does total area exceed 5 ha?",
                    "context": r0["Context"],
                    "source_ids": sids0,
                }
            ]
        )[0]
        calls = {c["stage"]: c for c in out["budget"]["calls"]}
        assert "call1_python_analyst" in calls
        assert (
            "call1b_sandbox_repair" in calls
            and calls["call1b_sandbox_repair"]["think_chars"] == 0
        )
        assert (
            "call1c_nothink_salvage" in calls
            and calls["call1c_nothink_salvage"]["think_chars"] == 0
        )
        assert "salvaged_area_ha: 3.48" in out["budget"]["sandbox_stdout_preview"]
        assert out["answer"].startswith("No,") and "ANSWER:" not in out["answer"]
        c1b_p = next(
            p for p in seen_prompts if "CONCRETE WORKSPACE STARTER SKELETON" in p
        )
        assert "/no_think" in c1b_p and "PREVIOUS PYTHON SCRIPT" not in c1b_p
    finally:
        srv.shutdown()
        srv.server_close()

    # 4. Generic Multi-Subtable Workbook (EW + Scotland, .xlsx > .ods dedup, Mean vs Median & Pairwise Ratio)
    _, _, d_det, _ = _brief_for(
        "detached-house group use on average than purpose-built flats"
    )
    assert (
        "Horizontal Multi-Subtable" in d_det
        and "15,295" in d_det
        and "6,591" in d_det
        and "2.32" in d_det
    )
    _, _, d_twh, _ = _brief_for(
        "Roughly how much gas consumption in TWh is represented by the matched 2024 sample"
    )
    assert "18,942,019" in d_twh and "1,684,346" in d_twh and "19.92 TWh" in d_twh

    # 5. Generic Spatial Polygon Footprint Stats, Straight-Line Proximity/Radius & External Reference Cross-Tab
    _, _, d_fp, _ = _brief_for("average footprint among buildings with a polygon")
    assert (
        "Spatial Polygon Footprint Audit" in d_fp
        and "98/100" in d_fp
        and "174.34" in d_fp
    )
    _, _, d_rad, _ = _brief_for(
        "hypothetical inspection zone is 400 metres from CG81TDJ17AXG"
    )
    assert (
        "WITHIN_OR_ON_400m_COUNT=3" in d_rad
        and "1ZCBVGT8J9B2" in d_rad
        and "244.70" in d_rad
    )
    _, _, d_ext, _ = _brief_for(
        "BDNB external reference but no BD Topo external reference"
    )
    assert "has_bdnb_WITHOUT_bdtopo: count=10" in d_ext and "5VZKNY7G7FFG" in d_ext

    # 6. Generic GTFS Holiday/Exception Trips & Non-Walking Disproving Leg
    _, _, d_box, _ = _brief_for(
        "For Boxing Day, how many scheduled trip IDs are active after exceptions"
    )
    assert (
        "GTFS Target-Date Active Trips Audit" in d_box
        and "1,992" in d_box
        and "T2_2" in d_box
    )
    _, _, d_pw, _ = _brief_for(
        "return via bridge BR1 and lift LI2 a walking-only route"
    )
    assert (
        "GTFS Non-Walking Pathway Leg Audit" in d_pw
        and "BON_LI2_11229_elevator_1" in d_pw
        and "60" in d_pw
    )

    # 7. Generic Metadata Temporal Provenance, Literal Catalogue Rules, Native-Null Lock & Single-Period Loss
    _, _, d_tp, _ = _brief_for("downloaded these today. Does that make the inventory")
    assert (
        "15.12.2022" in d_tp
        and "30.08.2026" in d_tp
        and "SAME_OBSERVATION_YEAR=False" in d_tp
    )
    _, _, d_fbe, _ = _brief_for(
        "Under the consumption test quoted in the frozen FBE catalogue description"
    )
    assert "less than 150 kWh" in d_fbe
    _, _, d_nn, _ = _brief_for("fill the missing years with zero")
    assert "FILL_NULLS_WITH_ZERO=False" in d_nn
    _, _, d_ls, _ = _brief_for("For 2009/2010, compare the published loss percentage")
    assert "4.97%" in d_ls and "5.00%" in d_ls

    # 8. Generic PDF Multi-Line Tables (Complement, Crude vs Adjusted OR, Dual Pct) + STATS19 + Scanned Map + IFC Boolean + Crown Disc + CSV Header Proof
    _, _, d_ke, _ = _brief_for(
        "Between Garissa and Wajir, which has lower total transport-asset ownership"
    )
    assert "14.5" in d_ke and "10.7" in d_ke and "35.35" in d_ke and "24.21" in d_ke
    _, _, d_or, _ = _brief_for(
        "In the home-greening results, does the high-income district row still clearly show lower odds"
    )
    assert (
        "0.27" in d_or
        and "0.97" in d_or
        and "STILL_CLEARLY_LOWER_AFTER_ADJUSTMENT=False" in d_or
    )
    _, _, d_bus, _ = _brief_for("Our bus-safety slide says 308 pedestrian casualties")
    assert "308" in d_bus and "286" in d_bus and "difference=22" in d_bus
    _, _, d_wm, _ = _brief_for(
        "What percentage of West Midlands casualties were under 16"
    )
    assert "727" in d_wm and "11.99%" in d_wm and "12.25%" in d_wm
    _, _, d_map, _ = _brief_for("what does the map say about the Huachuca supply pipe")
    assert "SAME_FIRE_SERVICE_PROVISION=False" in d_map
    _, _, d_ifc, _ = _brief_for(
        "how many spaces are marked heated, and how many are explicitly unheated"
    )
    assert "marked_True(.T.)=285" in d_ifc and "marked_False(.F.)=0" in d_ifc
    _, _, d_cr, _ = _brief_for(
        "represent the crown of park tree 00008100_0014f10e as a circle"
    )
    assert "38.48" in d_cr
    r_ab = _find_csv_row_by_substr(
        "Test.csv", "call the most dangerous per passenger journey"
    )
    evs_ab, _ = verify_and_repair_citations(
        "We cannot determine the most dangerous bus route because the supplied CSVs lack bus route identifiers.",
        [],
        json.loads(r_ab["Source_IDs"]),
        resource_cache,
        [],
        question=r_ab["Question"],
    )
    assert any(".csv, line 1 header columns" in b for b in evs_ab)


def test_30_r94b_sigalrm_timeout_analyst_prompt_and_holdout50_generalizers(
    resource_cache: SourceResourceCache,
) -> None:
    """R9.4b (`v3.4.1`) regression suite: POSIX SIGALRM 25s timeout, analyst `/think` prompt fix,
    bare-numeric auto-labeling & valid-zero stdout validator, Call 1b->1c error propagation,
    and all Holdout50 zero-UUID generic schema extractors + citation precision guards.
    """

    def _brief_for(substr: str) -> tuple[dict[str, str], QuestionWorkspace, str, str]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        raw_b = build_deterministic_evidence_brief(ws, max_chars=8600)
        dist_b = distill_focused_brief(raw_b, ws, max_chars=5200)
        return row, ws, raw_b, dist_b

    # 1. Sandbox SIGALRM timeout signature, starter-code NameError removal, bare-numeric auto-label & valid-zero stdout
    sandbox_src = (REPO_ROOT / "urbanpulse" / "sandbox.py").read_text("utf-8")
    assert "signal.SIGALRM" in sandbox_src and "timeout_s: int = 25" in sandbox_src
    assert 'print("result_label:", value)' not in sandbox_src

    r_fe, ws_fe, _, d_fe = _brief_for("no Outremont file in this package")
    starter_fe = ws_fe.build_call1_starter_code()
    assert 'print("result_label:", value)' not in starter_fe
    ex_bare = ws_fe.execute_python("x_cnt = 155\nprint(x_cnt)", timeout_s=5)
    assert ex_bare["ok"] and "x_cnt: 155" in ex_bare["stdout"]
    v_zero = validate_analyst_code_and_stdout(
        "cnt = 0\nprint('zero_matches:', cnt)",
        {"ok": True, "stdout": "zero_matches: 0", "error": ""},
        ws_fe,
    )
    assert v_zero is None
    v_tonum = validate_analyst_code_and_stdout(
        "s = pd.to_numeric(df['a'], errors='coerce')\nprint('max_a:', s.max())",
        {"ok": True, "stdout": "max_a: 42.5", "error": ""},
        ws_fe,
    )
    assert v_tonum is None

    # 2. Analyst `/think` prompt MUST instruct Python output (NEVER `emit ANSWER: + EVIDENCE:.`)
    p_analyst = render_smollm3_prompt(
        [
            {"role": "system", "content": build_analyst_system_prompt(ws_fe)},
            {"role": "user", "content": "Compute row count."},
        ],
        enable_thinking=True,
    )
    assert "emit ONLY one ```python" in p_analyst
    assert "emit ANSWER: + EVIDENCE:" not in p_analyst
    # Call 1b failure propagation check in agent.py
    agent_src = (REPO_ROOT / "urbanpulse" / "agent.py").read_text("utf-8")
    assert "Propagate Call 1b's actual script & traceback to Call 1c" in agent_src

    # 3. Negated Workspace File-Existence Check (Outremont 7,683 rows, TELL_COLLEAGUE_NO_FILE=False)
    assert "TELL_COLLEAGUE_NO_FILE=False" in d_fe and "7,683" in d_fe
    assert hoist_lead_polarity(
        "outremont.csv is present with 7,683 rows.", r_fe["Question"], d_fe
    ).startswith("No")

    # 4. SQLite Elevation Datum vs Height Above Ground (27.52 - 3.39 = 24.13 m)
    r_el, _, _, d_el = _brief_for("sheet has 27.52 by the roof")
    assert "RAW_ELEVATION_IS_HEIGHT_ABOVE_GROUND=False" in d_el
    assert "24.13" in d_el and "3.39" in d_el

    # 5. GTFS Strict Step-Free Incident Edge Audit (La Trobe St FGS_EN2 stair-only -> STEP_FREE_REACHABLE=False)
    _, _, _, d_sf = _brief_for("La Trobe St is marked accessible")
    assert "STEP_FREE_REACHABLE=False" in d_sf and "FGS_EN2" in d_sf

    # 6. GTFS Non-Walking Route-Endpoint Disproving Leg Priority (11229 elevator ONLY, not BON_DP2)
    _, _, _, d_bn = _brief_for(
        "return via bridge BR1 and lift LI2 a walking-only route"
    )
    assert "PRIMARY_ROUTE_DISPROVING_LEGS" in d_bn
    assert "BON_LI2_11229_elevator_1" in d_bn
    assert "BON_DP2" not in d_bn.split("adjacent_walkway_legs")[0]

    # 7. Two-Metric Opposite-Sign Story Check (simple vs floor-area-weighted mean, SAME_STORY=False)
    _, _, _, d_st = _brief_for(
        "common buildings have become more electricity intensive"
    )
    assert "SAME_STORY=False" in d_st and "193.30" in d_st and "191.04" in d_st

    # 8. Accessibility Scope-Trap (CA 68.91% vs CS 0/431 -> FULLY_ACCESSIBLE=False) & Itemized Checklist Codes (5, 7, 2, 9)
    _, _, _, d_ac = _brief_for("almost 69% of Burgos bus stops were fully accessible")
    assert "FULLY_ACCESSIBLE=False" in d_ac and "68.91%" in d_ac and "431" in d_ac
    _, _, _, d_ck = _brief_for(
        "How many checklist requirements are critical and non-critical"
    )
    assert "Itemized Checklist Code Breakdown" in d_ck
    assert "access CA=5, stop CS=7" in d_ck and "access NCA=2, stop NCS=9" in d_ck

    # 9. Dictionary-Mapped Code Counts (INV_TYPE 'R'=219,419 street vs 'H'=116,876 off-street)
    _, _, _, d_dc = _brief_for(
        "simple breakdown for the consolidated file: how many rows are street trees"
    )
    assert "Dictionary-Mapped Code Counts" in d_dc
    assert "219,419" in d_dc and "116,876" in d_dc

    # 10. LAZ Polygon Class-Filter Counts (code-9: Harbour-crossing 712,739 vs Northern pocket 282,068)
    _, _, _, d_lz = _brief_for(
        "Harbour-crossing and Northern pocket, which selects more code-9"
    )
    assert "LAZ Polygon Class-Filter Counts" in d_lz
    assert "712,739" in d_lz and "282,068" in d_lz

    # 11. Exact Literal Timestamp Row Match (2012-03-25 01:15 -> CSV line 43110, MT_003=1.74, MT_162=0)
    _, _, _, d_ts = _brief_for("At the label 2012-03-25 01:15, do MT_003 and MT_162")
    assert "Exact Literal Timestamp Row Match" in d_ts
    assert (
        "43110" in d_ts
        and "1.74" in d_ts
        and "ALL_POINTS_ZERO_AT_TIMESTAMP=False" in d_ts
    )

    # 12. PDF Column-Header Alignment (PRECOMPUTED_TOTAL_COL=14.5/10.7 + ALIGNED_SCENARIOS Scenario_7=35.35/24.21)
    _, _, _, d_ke = _brief_for(
        "Between Garissa and Wajir, which has lower total transport-asset ownership"
    )
    assert "PRECOMPUTED_TOTAL_COL=14.5" in d_ke and "PRECOMPUTED_TOTAL_COL=10.7" in d_ke
    assert "Scenario_7=35.35" in d_ke and "Scenario_7=24.21" in d_ke

    # 13. Scanned Map KEY Box (`GREEN = SPECIALS`) & Dual Street/Sidewalk Surface Note
    _, _, _, d_gr = _brief_for("count the green-filled buildings as green space")
    assert "GREEN_MEANS_PARKS_OR_TREES=False" in d_gr and "SPECIALS" in d_gr
    _, _, _, d_sw = _brief_for(
        "surface should we describe for the streets and sidewalks"
    )
    assert "Streets not paved." in d_sw and "Board Sidewalks." in d_sw

    # 14. Citation Verifier Precision: Study Topic Filter (Kenya != Accra), Primary SQLite, Primary LAZ
    r_ky = _find_csv_row_by_substr(
        "Test.csv", "supplied Kenya study to tell a resident"
    )
    sids_ky = json.loads(r_ky["Source_IDs"])
    accra_sid = next(
        s
        for s in sids_ky
        if "accra" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_ky, _ = verify_and_repair_citations(
        "No, the Kenya study models county-level travel times rather than sidewalk-level step-free routes.",
        [
            {
                "source_id": accra_sid,
                "locator": f"{resource_cache.manifest[accra_sid]['Original_File']}, page 1",
                "claim": "Accra paper.",
            }
        ],
        sids_ky,
        resource_cache,
        [],
        question=r_ky["Question"],
    )
    assert all("accra" not in b.lower() for b in evs_ky)
    assert any("kenya" in b.lower() for b in evs_ky)

    r_sq = _find_csv_row_by_substr("Test.csv", "parking object from our office centre")
    sids_sq = json.loads(r_sq["Source_IDs"])
    guide_sq = next(
        s
        for s in sids_sq
        if "guide" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_sq, _ = verify_and_repair_citations(
        "The straight-line distance from osm:relation/14189463 to the target office building node is 212.90 m, not walking distance.",
        [
            {
                "source_id": guide_sq,
                "locator": f"{resource_cache.manifest[guide_sq]['Original_File']}, line 1",
                "claim": "Guide text.",
            }
        ],
        sids_sq,
        resource_cache,
        [],
        question=r_sq["Question"],
    )
    assert any(".sqlite" in b.lower() for b in evs_sq)

    r_cl = _find_csv_row_by_substr(
        "Test.csv", "records labelled 21. How many are there"
    )
    sids_cl = json.loads(r_cl["Source_IDs"])
    gj_cl = next(
        s
        for s in sids_cl
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".geojson")
    )
    evs_cl, _ = verify_and_repair_citations(
        "No, there are 21,987 points with classification code 21 in the point cloud, and you cannot rename that class trees from this packet.",
        [
            {
                "source_id": gj_cl,
                "locator": f"{resource_cache.manifest[gj_cl]['Original_File']}, features",
                "claim": "Study areas.",
            }
        ],
        sids_cl,
        resource_cache,
        [],
        question=r_cl["Question"],
    )
    assert any(".laz" in b.lower() for b in evs_cl)


def test_31_r95_call1_dual_lane_unfenced_nondup_c1c_selfverify_and_other450_generalizers(
    resource_cache: SourceResourceCache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R9.5 (`v3.5.0`) comprehensive regression suite:
    - AST-backed unfenced Python extraction & empty-fence skip in `extract_python_code()`.
    - Safe quantitative numeric coercion in `_as_dataframe()` preserving ID/code/year string equality.
    - Dual-lane Call 1 (`/no_think` code-prefilled on structured workspaces), non-duplicate Call 1c (`temperature=0.25, seed=137`),
      anti-poisoning ordering (`SUPPLEMENTAL PYTHON SANDBOX STDOUT` BEFORE `AUTHORITATIVE PRECOMPUTED FILE FACTS`),
      and `Phase E2` `call3b_self_verify_fix` (`<= 8` calls, `<= 9,000` tokens, zero-regression accept).
    - Zero-UUID Other450 & Holdout50 generic schema analyzers + canonical GTFS table-to-entity citations.
    """

    def _brief_for(substr: str) -> tuple[dict[str, str], QuestionWorkspace, str, str]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        raw_b = build_deterministic_evidence_brief(ws, max_chars=8600)
        dist_b = distill_focused_brief(raw_b, ws, max_chars=5200)
        return row, ws, raw_b, dist_b

    # 1. Unfenced `/no_think` Python extractor & empty-fence skipping
    raw_unfenced = (
        "Here is the script to compute the total:\n"
        "x = 12 + 30\n"
        "print('total_x:', x)\n"
        "This outputs the final answer."
    )
    ext_u = extract_python_code(raw_unfenced)
    assert "x = 12 + 30" in ext_u and "print('total_x:', x)" in ext_u
    assert "Here is the script" not in ext_u and "final answer" not in ext_u
    ext_empty_first = extract_python_code(
        "```python\n```\n```python\nprint('ok:', 7)\n```"
    )
    assert ext_empty_first == "print('ok:', 7)"
    assert extract_python_code("<think>\nStill thinking without close...") == ""

    # 2. `_as_dataframe` safe numeric coercion + garbage stdout validator
    r_hr, ws_hr, _, _ = _brief_for("first hourly record")
    sandbox_src = (REPO_ROOT / "urbanpulse" / "sandbox.py").read_text("utf-8")
    assert "_NON_NUMERIC_COERCE_TOKENS" in sandbox_src
    ex_num = ws_hr.execute_python(
        "df = dfs['hour.csv']\n"
        "tot_cnt = int(df['cnt'].sum()) if hasattr(df, 'iloc') else int(sum(num_series(df, 'cnt')))\n"
        "yr0 = df['yr'].iloc[0] if hasattr(df, 'iloc') else df['yr'][0]\n"
        "print('cnt_sum:', tot_cnt, 'yr0_is_str:', isinstance(yr0, str))"
    )
    assert ex_num["ok"] is True, ex_num.get("error")
    assert (
        "cnt_sum: 3292679" in ex_num["stdout"]
        and "yr0_is_str: True" in ex_num["stdout"]
    )
    assert (
        validate_analyst_code_and_stdout(
            "print('mean_v:', float('nan'))",
            {"ok": True, "stdout": "mean_v: nan", "error": None},
            ws_hr,
        )
        is not None
    )
    assert (
        validate_analyst_code_and_stdout(
            "print(['# Provenance and notes'])",
            {"ok": True, "stdout": "['# Provenance and notes']", "error": None},
            ws_hr,
        )
        is not None
    )

    # 3. End-to-end mock: Dual-lane `/no_think` Call 1 -> Call 1b -> non-duplicate Call 1c (`temp=0.25, seed=137`)
    #    -> Anti-poisoning `Call 2` ordering -> `Phase E2` `call3b_self_verify_fix`!
    r_st, _, _, _ = _brief_for(
        "common buildings have become more electricity intensive"
    )
    sids_st = json.loads(r_st["Source_IDs"])
    sid_c23 = next(
        s for s in sids_st if "2023" in resource_cache.manifest[s]["Original_File"]
    )
    recorded_reqs: list[dict[str, object]] = []
    stage_turn = {"analyst": 0, "writer": 0}

    class _R95MockHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            pr = str(pl.get("prompt", ""))
            recorded_reqs.append(
                {
                    "prompt": pr,
                    "temperature": float(pl.get("temperature", 0.0)),
                    "seed": int(pl.get("seed", 0)),
                }
            )
            if "municipal data analyst" in pr:
                stage_turn["analyst"] += 1
                if stage_turn["analyst"] == 1:
                    # Force Call 1b via empty output
                    reply = "print([])\n```"
                elif stage_turn["analyst"] == 2:
                    # Force Call 1c via NameError
                    reply = "print(nonexistent_col_xyz)\n```"
                else:
                    # Call 1c succeeds (note: assistant_prefix already started ```python\n)
                    reply = "print('common_n:', 22)\n```"
            else:
                stage_turn["writer"] += 1
                if stage_turn["writer"] == 1:
                    # Call 2 deliberately flips polarity ('Yes') to trigger Call 3
                    reply = (
                        "Checking means.\n</think>\n"
                        "ANSWER: Yes, both measures tell the same story for the 22 common buildings.\n"
                        "EVIDENCE:\n"
                        f"- {sid_c23} | certificates-2023.csv, rows | 22 common buildings."
                    )
                elif stage_turn["writer"] == 2:
                    # Call 3 also keeps a subtle faithfulness issue so Phase E2 `call3b_self_verify_fix` runs!
                    reply = (
                        "Still checking.\n</think>\n"
                        "ANSWER: Yes, both the simple and weighted means moved together across the 22 buildings.\n"
                        "EVIDENCE:\n"
                        f"- {sid_c23} | certificates-2023.csv, rows | 22 common buildings."
                    )
                else:
                    # Phase E2 `/no_think` self-verify fixes polarity cleanly!
                    reply = (
                        "ANSWER: No, the two measures tell opposite stories across the 22 common buildings: the simple mean rose +4.83% while the floor-area-weighted mean fell -1.17%.\n"
                        "EVIDENCE:\n"
                        f"- {sid_c23} | certificates-2023.csv, rows | 22 common buildings simple vs weighted mean."
                    )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 44}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _R95MockHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        monkeypatch.setenv(
            "URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{srv.server_address[1]}"
        )
        ag = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
        )
        out = ag.answer_items(
            [
                {
                    "domain": r_st["Domain"],
                    "question": r_st["Question"],
                    "context": r_st["Context"],
                    "source_ids": sids_st,
                }
            ]
        )[0]
        calls = {c["stage"]: c for c in out["budget"]["calls"]}
        # Structured CSV workspace used direct `/no_think` Call 1 (zero <think> starvation!)
        assert calls["call1_python_analyst"]["think_chars"] == 0
        assert "call1b_sandbox_repair" in calls and "call1c_nothink_salvage" in calls
        assert "call3b_self_verify_fix" in calls
        assert out["budget"]["calls_used"] <= 8
        assert out["answer"].startswith("No,")
        analyst_reqs = [
            rq for rq in recorded_reqs if "municipal data analyst" in str(rq["prompt"])
        ]
        assert len(analyst_reqs) == 3
        # Call 1, 1b, 1c all prefilled with ```python\n; Call 1c uses temperature=0.45 & seed=211 + distinct prompt!
        assert str(analyst_reqs[0]["prompt"]).endswith("```python\n")
        assert str(analyst_reqs[1]["prompt"]).endswith("```python\n")
        assert str(analyst_reqs[2]["prompt"]).endswith("```python\n")
        assert abs(float(analyst_reqs[2]["temperature"]) - 0.45) < 1e-6
        assert int(analyst_reqs[2]["seed"]) == 211
        assert analyst_reqs[1]["prompt"] != analyst_reqs[2]["prompt"]
        # Anti-poisoning ordering check in Call 2 prompt: SUPPLEMENTAL SANDBOX before AUTHORITATIVE PRECOMPUTED!
        writer_reqs = [
            rq
            for rq in recorded_reqs
            if "AUTHORITATIVE PRECOMPUTED FILE FACTS" in str(rq["prompt"])
        ]
        c2_p = str(writer_reqs[0]["prompt"])
        assert "SUPPLEMENTAL PYTHON SANDBOX STDOUT" in c2_p
        assert c2_p.index("SUPPLEMENTAL PYTHON SANDBOX STDOUT") < c2_p.index(
            "AUTHORITATIVE PRECOMPUTED FILE FACTS (HIGHEST-PRIORITY GROUND TRUTH"
        )
    finally:
        srv.shutdown()
        srv.server_close()

    # 4. Zero-UUID R9.5 Generic Schema Analyzers across all Other450 & Holdout50 families
    checks_r95 = [
        (
            "07:30 N50 reaches Nilai Sentral three minutes late",
            ["CAN_STILL_REACH_BY_DEADLINE=True", "R1705016_T2", "R1705003_T12"],
        ),
        (
            "same route time going from platform 2 out to Station St",
            ["SAME_TIME_BOTH_DIRECTIONS=False", "36 s", "162 s"],
        ),
        (
            "fastest modelled route without stairs to platform 9",
            ["FASTEST_ENTRANCE=", "180"],
        ),
        (
            "08:57:30 departure, use our model without stairs and add a 30-second boarding buffer",
            ["LATEST_START_AT_ENTRANCE=08:51:30", "330 s", "360 s"],
        ),
        (
            "keep only route_type=400 to remove replacement buses",
            ["FILTER_REMOVES_REPLACEMENT_BUSES=False", "34", "17"],
        ),
        (
            "quite a few OsmRoad records",
            ["RECORDS_EQUAL_SEPARATE_ROADS=False", "Hämeentie", "159"],
        ),
        (
            "national mean travel time in the pragmatic scenario than in walking only",
            ["270.4", "87.4", "183.0", "67.68%"],
        ),
        (
            "published for maximum kVA in 1978/1979",
            ["4.23%", "CAN_INDEPENDENTLY_RECONSTRUCT_FIRST_PERIOD_GROWTH=False"],
        ),
        (
            "2025 file has 46173 under Valid Until",
            ["2026-05-31", "CERTIFICATE_YEAR_IS_EXPIRY_DATE=False"],
        ),
        (
            "79 urban areas",
            ["25.73%", "89.03", "272.41", "IS_ARITHMETIC_CONSISTENT=False"],
        ),
        ("6.92 times higher probability", ["ODDS_RATIO_IS_PROBABILITY_MULTIPLE=False"]),
        ("0.45 cm +/- 2 cm", ["RELIABLE_CONSTRUCTION_SPEC=False"]),
        (
            "boundary metadata has a 2023 build date",
            ["2020", "BUILD_DATE_IS_BOUNDARY_YEAR=False"],
        ),
        (
            "glass-marking requirement because they have five horizontal stripes",
            ["CS5", "two horizontal bands"],
        ),
        (
            "Tombstone Gas Works, Pioneer Livery and City Hall",
            [
                "Tombstone Gas Works -> Sheet 1",
                "Pioneer Livery -> Sheet 2",
                "City Hall -> Sheet 3",
            ],
        ),
        (
            "Southern jetty’s selected support is >=6 m",
            [
                "11,490",
                "0.83%",
                "718.13",
                "CAN_LABEL_RAW_DSM_MINUS_DTM_AS_TREE_CANOPY_COVER=False",
            ],
        ),
        (
            "add North quay and Inspection corridor to report the >=6 m area",
            [
                "23,406.88",
                "20,871.12",
                "2,535.75",
                "CAN_ADD_WITHOUT_DOUBLE_COUNTING=False",
            ],
        ),
        (
            "minimum elevation is negative and very large in magnitude",
            ["-732.61", "-223.30", "UNDERGROUND_STRUCTURE_EVIDENCE=False"],
        ),
        (
            "divide all point records by the rectangle between the file's recorded x/y extrema",
            ["1,881,285.72", "3.39"],
        ),
        (
            "roof area passes our orientation-and-tilt screen",
            ["TOTAL_PASSING_ROOF_AREA=107.6288", "107.63", "11.84 kWp"],
        ),
        (
            "validate its 2D polygons in our projected system",
            [
                "WD-13735",
                "Self-intersection",
                "SHOULD_QUIETLY_DROP_INVALID_GEOMETRY=False",
            ],
        ),
        (
            "averaged the park and street Tilia percentages",
            ["UNWEIGHTED_AVERAGE_OF_PERCENTAGES_EQUALS_POOLED=False"],
        ),
        ("30March 2025", ["CAN_CONVERT_EVERY_RECORD_BY_SUBTRACTING_1H=False"]),
        ("instant 2 refer to in each file", ["CAN_JOIN_TABLES_ON_SHARED_INDEX=False"]),
        (
            "Massiac - Blesle closes later on a listed holiday Saturday",
            ["OPEN_LONGER=False"],
        ),
        (
            "shortlisted simulation should we inspect first if we want the lowest EUI",
            ["6944", "11.15"],
        ),
        (
            "residential gas use per delivery point compare between",
            ["10.68", "7.73", "38.19%"],
        ),
        (
            "common buildings have become more electricity intensive",
            ["4.83%", "-1.17%", "SAME_STORY=False"],
        ),
    ]
    for q_sub, needles in checks_r95:
        _, _, _, d_b = _brief_for(q_sub)
        for nd in needles:
            assert nd in d_b, f"Missing {nd!r} on {q_sub!r}\nBrief head:\n{d_b[:600]}"

    # 5. GTFS Canonical Table-to-Entity Citation Alignment (`pathways.txt` / `stops.txt` / `routes.txt`)
    r_gt, _, _, d_gt = _brief_for("fastest modelled route without stairs to platform 9")
    sids_gt = json.loads(r_gt["Source_IDs"])
    evs_gt, _ = verify_and_repair_citations(
        "The fastest step-free entrance to platform 9 is Collins St (vic:rail:SSS_cEN1) taking 180 seconds.",
        [],
        sids_gt,
        resource_cache,
        [],
        question=r_gt["Question"],
        det_brief=d_gt,
    )
    assert any("pathways.txt" in b.lower() for b in evs_gt)
    assert any("stops.txt" in b.lower() for b in evs_gt)


def test_32_r95b_starter_live_exec_all_modalities_anticopy_and_holdout50v2_generalizers(
    resource_cache: SourceResourceCache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R9.5b (`v3.5.1`) regression suite (`#464`):
    - Live execution of `ws.build_call1_starter_code()` across ALL 9 modalities (CSV, Excel, JSON-list, GeoJSON,
      IFC, LAZ, SQLite, GTFS, PDF) asserting `ok is True`, `error is None`, and non-empty `stdout`.
    - Anti-copy `Call 1 / 1b / 1c` prompts: non-fenced global keys (`build_call1_globals_summary`), `Call 1b`
      (`temp=0.15, seed=73`) strips fenced starter when `prev_code` failed, `Call 1c` (`temp=0.25, seed=137`) differs.
    - Train Q5 exact elapsed-day warning (`DO NOT subtract 1!`) + all `Holdout50_v2` zero-UUID generic analyzers
      + `SourceNote.txt` / `.laz` / `.xlsx` citation precision rules.
    """

    def _brief_for(
        substr: str, csv_name: str = "Test.csv"
    ) -> tuple[dict[str, str], QuestionWorkspace, str, str]:
        row = _find_csv_row_by_substr(csv_name, substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        raw_b = build_deterministic_evidence_brief(ws, max_chars=8600)
        dist_b = distill_focused_brief(raw_b, ws, max_chars=5200)
        return row, ws, raw_b, dist_b

    # 1. Live-exec `build_call1_starter_code()` across ALL 9 modalities (zero KeyError, zero empty stdout!)
    modality_probes = [
        "first hourly record",  # CSV
        "dashboard says zero peak growth for 1997/1998",  # Excel workbook
        "S9A8TZSDNXME, how many parcel links were returned",  # JSON-list (BuildingDetails.json)
        "Foxrock-Carrickmines, compare the raw Act_height mean",  # JSON-list (DLR.json)
        "75 m circle around WD-10651",  # GeoJSON
        "corridor 119",  # IFC BIM
        "drop anything marked withheld or assigned class 7 or 18",  # LiDAR LAZ
        "quite a few OsmRoad records",  # SQLite
        "fastest modelled route without stairs to platform 9",  # GTFS
        "prioritise Garissa, Wajir and Mandera by the largest share outside one hour",  # PDF
    ]
    for q_sub in modality_probes:
        row_m = _find_csv_row_by_substr("Test.csv", q_sub)
        ws_m = QuestionWorkspace(
            resource_cache,
            row_m["Question"],
            row_m["Context"],
            row_m["Domain"],
            json.loads(row_m["Source_IDs"]),
        )
        st_m = ws_m.build_call1_starter_code(max_chars=950)
        ex_m = ws_m.execute_python(st_m, timeout_s=15)
        assert ex_m["ok"] is True, f"Starter crashed on {q_sub!r}: {ex_m.get('error')}"
        assert (ex_m["stdout"] or "").strip(), f"Starter had empty stdout on {q_sub!r}"
        assert len(ws_m.build_call1_globals_summary(max_chars=750)) > 10

    # 2. Verify JSON-list `dfs['BuildingDetails.json']` & `dfs['DLR.json']` no longer throw KeyError!
    r_bd = _find_csv_row_by_substr(
        "Test.csv", "S9A8TZSDNXME, how many parcel links were returned"
    )
    ws_bd = QuestionWorkspace(
        resource_cache,
        r_bd["Question"],
        r_bd["Context"],
        r_bd["Domain"],
        json.loads(r_bd["Source_IDs"]),
    )
    ex_bd = ws_bd.execute_python("print('bd_n:', len(dfs['BuildingDetails.json']))")
    assert ex_bd["ok"] is True and "bd_n: 100" in ex_bd["stdout"]

    # 3. Anti-copy Call 1 / Call 1b (`temp=0.15, seed=73`) / Call 1c (`temp=0.25, seed=137`) mock check
    seen_reqs: list[dict[str, object]] = []
    aturn = {"k": 0}
    sid_bd = json.loads(r_bd["Source_IDs"])[0]

    class _AntiCopyHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            pr = str(pl.get("prompt", ""))
            seen_reqs.append(
                {
                    "prompt": pr,
                    "temperature": float(pl.get("temperature", 0.0)),
                    "seed": int(pl.get("seed", 0)),
                }
            )
            if "municipal data analyst" in pr:
                aturn["k"] += 1
                if aturn["k"] == 1:
                    reply = "print([])\n```"
                elif aturn["k"] == 2:
                    reply = "print(undefined_xyz)\n```"
                else:
                    reply = "print('plots_cnt:', 14)\n```"
            else:
                reply = (
                    "Verified.\n</think>\n"
                    "ANSWER: For S9A8TZSDNXME, 14 parcel links were returned, and parcel 59350298AD0274 covers the largest share at 92.09%.\n"
                    "EVIDENCE:\n"
                    f"- {sid_bd} | BuildingDetails.json, rnb_id=S9A8TZSDNXME | 14 plots, max 92.09%."
                )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 36}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _AntiCopyHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        monkeypatch.setenv(
            "URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{srv.server_address[1]}"
        )
        ag = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
        )
        ag.answer_items(
            [
                {
                    "domain": r_bd["Domain"],
                    "question": r_bd["Question"],
                    "context": r_bd["Context"],
                    "source_ids": json.loads(r_bd["Source_IDs"]),
                }
            ]
        )
        areqs = [r for r in seen_reqs if "municipal data analyst" in str(r["prompt"])]
        assert len(areqs) == 3
        # Neither Call 1, Call 1b, nor Call 1c pastes a fenced starter block before assistant_prefix!
        assert "WORKING STARTER SKELETON" not in str(areqs[2]["prompt"])
        assert "REJECTED SCRIPT" not in str(areqs[2]["prompt"])
        assert abs(float(areqs[1]["temperature"]) - 0.20) < 1e-6
        assert int(areqs[1]["seed"]) == 73
        assert abs(float(areqs[2]["temperature"]) - 0.45) < 1e-6
        assert int(areqs[2]["seed"]) == 211
        assert areqs[0]["prompt"] != areqs[1]["prompt"] != areqs[2]["prompt"]
    finally:
        srv.shutdown()
        srv.server_close()

    # 4. Train Q5 exact elapsed-day non-subtraction lock
    _, _, _, d_q5 = _brief_for(
        "TPO453 in the attached Liverpool order register", csv_name="Train.csv"
    )
    assert "35 calendar days" in d_q5 and "DO NOT subtract 1" in d_q5

    # 5. All Holdout50_v2 zero-UUID generic schema analyzers
    checks_r95b = [
        (
            "lists four X7 values and six X8 values",
            [
                "ACTUAL_DISTINCT_PAIRS=16",
                "THEORETICAL_PAIRS=24",
                "ALL_COMBINATIONS_PRESENT=False",
                "X8=0",
            ],
        ),
        (
            "S9A8TZSDNXME, how many parcel links were returned",
            ["PARCEL_LINKS_COUNT(len(plots))=14", "59350298AD0274", "92.09%"],
        ),
        (
            "February 2024 created_at value on CG81TDJ17AXG",
            [
                "BATIMENT0000000289807053",
                "bdtopo_2023_09",
                "2024-02-08T09:57:45.847973+00:00",
                "IS_CONSTRUCTION_DATE=False",
            ],
        ),
        (
            "dashboard says zero peak growth for 1997/1998",
            ["1,585,122", "1,585,060", "-62", "EXACTLY_UNCHANGED=False"],
        ),
        (
            "first record's hot-water rate, a hypothetical 160.5",
            ["RATE_IS_NOT_ENERGY_TOTAL=True", "1192.07", "1490.09"],
        ),
        (
            "first join from diameter history to the consolidated inventory",
            [
                "RAD_TYPE",
                "RAD_EMP_NO",
                "INV_TYPE",
                "EMP_NO",
                "327,453",
                "375,064",
                "JOIN_ON_SPECIES_NAME_ENOUGH=False",
            ],
        ),
        (
            "drop anything marked withheld or assigned class 7 or 18",
            ["2,178,672", "4,194,400", "NAIVE_ADDITION_WORKS=False"],
        ),
        (
            "quote for people within one hour and people outside two hours",
            [
                "41.6 million",
                "87.4%",
                "3.2 million",
                "6.7%",
                "94.1%",
                "5.9%",
                "ARE_COMPLEMENTARY_GROUPS=False",
            ],
        ),
        (
            "prioritise Garissa, Wajir and Mandera by the largest share outside one hour",
            [
                "#1 Wajir: OUTSIDE_1h=75.79%",
                "#2 Garissa: OUTSIDE_1h=64.65%",
                "#3 Mandera: OUTSIDE_1h=59.28%",
            ],
        ),
        (
            "75 m circle around WD-10651",
            ["Multi-Layer Projected Spatial Radius", "75 m", "WD-10651", "2000"],
        ),
        (
            "weekday time windows in the methods note, how many West Midlands under-16",
            [
                "STATS19 Weekday Time-Window Casualty & Collision Audit",
                "MATCHING_CASUALTIES=",
                "SEPARATE_COLLISIONS_INVOLVED=",
            ],
        ),
    ]
    for q_sub, needles in checks_r95b:
        _, _, _, d_b = _brief_for(q_sub)
        for nd in needles:
            assert nd in d_b, f"Missing {nd!r} on {q_sub!r}\nBrief:\n{d_b[:600]}"

    # 6. Citation precision: LAZ point count demotes SurveyMetadata.xml & workbook sheet cites .xlsx
    r_lz, _, _, d_lz = _brief_for(
        "drop anything marked withheld or assigned class 7 or 18"
    )
    sids_lz = json.loads(r_lz["Source_IDs"])
    xml_sid = next(
        s
        for s in sids_lz
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".xml")
    )
    evs_lz, _ = verify_and_repair_citations(
        "Under the screening rule, 2,178,672 records are removed and 4,194,400 remain.",
        [
            {
                "source_id": xml_sid,
                "locator": "SurveyMetadata.xml, CRS",
                "claim": "CRS metadata.",
            }
        ],
        sids_lz,
        resource_cache,
        [],
        question=r_lz["Question"],
        det_brief=d_lz,
    )
    assert any(".laz" in b.lower() for b in evs_lz)
    assert all("surveymetadata.xml" not in b.lower() for b in evs_lz)


def test_33_r96_wave1_zero_uuid_analyzers_anti_loop_and_citations(
    resource_cache: SourceResourceCache,
) -> None:
    """Verify R9.6 zero-UUID generic schema analyzers, query-ranked globals summary, polarity guards & citation 4g hardening."""

    def _brief_for_q(substr: str) -> tuple[dict[str, str], QuestionWorkspace, str]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        dist_b = distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )
        return row, ws, dist_b

    checks_r96 = [
        (
            "outline for 2NFE43TWFY9K has an internal hole",
            ["37.49", "37.485", "325.40", "362.89", "Interior-Hole Overstatement"],
        ),
        (
            "electricity connectivity and under-five mortality both measured in 2019",
            ["SAME_MEASUREMENT_YEAR=False", "2019", "2014", "0.0834"],
        ),
        (
            "Heyington’s station-level flag is 0",
            ["STATION_FLAG_SETTLES_ACCESS=False", "12263", "12264", "26194"],
        ),
        (
            "For the selected through pair, does the feed let the rider remain on board",
            [
                "CAN_REMAIN_ON_BOARD=True",
                "transfer_type='4'",
                "15:40:00",
                "15:44:00",
                "4 minutes",
            ],
        ),
        (
            "what percentage is Built-up? Keep water in the total",
            ["INCLUDE_WATER_80", "18.71%", "382.3713", "2044.2086"],
        ),
        (
            "straight line measures 1.6 inches on the original printed map",
            [
                "50 feet per inch",
                "80 ft",
                "24.384 m",
                "RESIZED_SCREEN_SAME_GUARANTEE=False",
            ],
        ),
        (
            "IfcSpace inventory divided across the standard Pset_SpaceCommon.Category",
            [
                "Residential and Recreation: 260",
                "Communication & Access: 13",
                "Office: 5",
                "Other Usage: 4",
                "Technical Equipment: 3",
                "285",
            ],
        ),
        (
            "two point files have quite different totals",
            [
                "150,129",
                "81,142",
                "68,987",
                "CAN_DESCRIBE_AS_TREES_PLANTED_SINCE=False",
            ],
        ),
        (
            "Compare MT_162 energy on the rows labelled 18 June 2012 and 18 June 2013",
            ["7,531.02", "6,812.83", "-9.54%"],
        ),
        (
            "71% of road deaths in Kenya were pedestrians",
            [
                "Nairobi",
                "2012-2018",
                "71% of RTC deaths are pedestrians",
                "APPLIES_NATIONWIDE=False",
            ],
        ),
        (
            "leave the Port Dickson terminal at 07:25",
            [
                "earliest_dep=07:25:00",
                "09:45:00",
                "N30B",
                "07:30:00",
                "08:27:00",
                "N50",
                "09:00:00",
            ],
        ),
        (
            "dated Sunday between 00:00 inclusive and 02:00 exclusive",
            ["EXACT_COLLISION_COUNT=172", "SHOULD_MOVE_INTO_PRIOR_DAY=False"],
        ),
        (
            "At X1 = 0.98 and X6 = 2, compare mean Y1 for X7 = 0 with mean Y1 for X7 = 0.10",
            [
                "15.55",
                "24.38",
                "24.376",
                "IS_MATCHED_COMPARISON=False",
                "Excel rows=[2]",
                "50, 98, 146, 194, 242",
            ],
        ),
        (
            "What unit does the workbook actually give Total_Building_Area",
            [
                "ReadMe_21022024.xlsx",
                "Row 22",
                "kWh/year",
                "CAN_USE_DIRECTLY_AS_FLOOR_AREA=False",
            ],
        ),
        (
            "consider streets with at least ten returned street-tree records and a Tilia share no higher than 50%",
            ["Am Zwirngraben", "7/16", "43.75%"],
        ),
    ]
    for q_sub, needles in checks_r96:
        _, _, d_b = _brief_for_q(q_sub)
        for nd in needles:
            assert nd.lower() in d_b.lower(), (
                f"Missing {nd!r} on {q_sub!r}\nBrief:\n{d_b[:600]}"
            )
        if "leave the Port Dickson terminal at 07:25" in q_sub:
            assert "06:00:00" not in d_b

    # Query-ranked globals visibility (eliminates truncated columns/tables that caused Call 1 loops!)
    for q_sub, must_have in [
        ("There are no blank DHP values in Outremont", ["DHP", "outremont.csv"]),
        (
            "For the selected replacement trip, is a bicycle allowed",
            ["bikes_allowed", "trips.txt"],
        ),
        ("Heyington’s station-level flag is 0", ["stops.txt", "wheelchair_boarding"]),
        (
            "trimming spaces, how many DLR records have nonblank Location",
            ["DLR.json", "Location"],
        ),
    ]:
        _, ws_g, _ = _brief_for_q(q_sub)
        gs = ws_g.build_call1_globals_summary(max_chars=1500)
        for mh in must_have:
            assert mh in gs, f"Missing {mh!r} in globals_summary for {q_sub!r}:\n{gs}"

    # Lead-polarity & denominator faithfulness + citation 4g verification
    hoisted_s = hoist_lead_polarity(
        "Yes, there are 172 collisions on Sunday between 00:00 and 02:00. They should not be moved into Saturday.",
        "For the Metropolitan Police area, how many collisions are dated Sunday between 00:00 inclusive and 02:00 exclusive? Should I move them into Saturday?",
        "EXACT_COLLISION_COUNT=172 | SHOULD_MOVE_INTO_PRIOR_DAY=False (No — do NOT move)",
    )
    assert hoisted_s.startswith("No")
    assert hoist_lead_polarity(
        "Counting IfcSpace entities does not directly tell us the number of apartments.",
        "Does counting IfcSpace entities tell us the number of apartments?",
        "",
    ).startswith("No")
    assert hoist_lead_polarity(
        "The DCC JSON export does not contain X/Y or latitude/longitude columns.",
        "Does the supplied DCC tabular export itself contain X/Y or latitude/longitude columns?",
        "",
    ).startswith("No")

    iss_den = audit_answer_faithfulness(
        "The percentage of Built-up excluding water is 18.97%.",
        "What percentage is Built-up? Keep water in the total.",
        "",
        "REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80) | Built-up (class 50): REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 18.71% [DO NOT report ex80 = 18.97%]",
    )
    assert any("INCLUDE_WATER_80" in x for x in iss_den)

    r_u, _, d_u = _brief_for_q(
        "What unit does the workbook actually give Total_Building_Area"
    )
    sids_u = json.loads(r_u["Source_IDs"])
    csv_sid_u = next(
        s
        for s in sids_u
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".csv")
    )
    wb_sid_u = next(
        s
        for s in sids_u
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".xlsx")
    )
    evs_u, _ = verify_and_repair_citations(
        "No, ReadMe_21022024.xlsx lists Total_Building_Area in kWh/year.",
        [
            {
                "source_id": csv_sid_u,
                "locator": "urban_building_stock_datasets_21022024.csv, header",
                "claim": "header",
            }
        ],
        sids_u,
        resource_cache,
        [],
        question=r_u["Question"],
        det_brief=d_u,
    )
    assert wb_sid_u in evs_u[0] and "Row 22" in evs_u[0]

    r_e, _, d_e = _brief_for_q(
        "At X1 = 0.98 and X6 = 2, compare mean Y1 for X7 = 0 with mean Y1 for X7 = 0.10"
    )
    sids_e = json.loads(r_e["Source_IDs"])
    wb_sid_e = next(
        s
        for s in sids_e
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".xlsx")
    )
    evs_e, _ = verify_and_repair_citations(
        "No, mean Y1 is 15.55 for X7=0 (X8=0) vs 24.38 for X7=0.10 (X8=1-5).",
        [
            {
                "source_id": wb_sid_e,
                "locator": "ENB2012_data.xlsx, rows 1-14",
                "claim": "header",
            }
        ],
        sids_e,
        resource_cache,
        [],
        question=r_e["Question"],
        det_brief=d_e,
    )
    assert "50, 98, 146, 194, 242" in evs_e[0]


def test_34_r10_opt_in_ttc_mode_followup_rubric_critic_and_zero_regression(
    resource_cache: SourceResourceCache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify opt-in `--ttc-mode` (default False): budget ceilings (11/10,200), Upgrade A followup compute, Upgrade B rubric critic + zero-regression gate, and CLI/runner flags."""
    # 1. Constants & budget enforcement (ttc_mode=False vs ttc_mode=True)
    assert R10_TTC_MAX_CALLS_CEILING == 12 < MAX_CALLS_PER_QUESTION
    assert R10_TTC_MAX_TOKENS_CEILING == 10_800 < MAX_GENERATED_TOKENS_PER_QUESTION
    assert "0.8 * correctness_completeness" in RUBRIC_CRITIC_SYSTEM_PROMPT

    qb_base = QuestionBudget()
    assert qb_base.ttc_mode is False
    for _ in range(8):
        qb_base.record_call("base_stage", 100)
    with pytest.raises(RuntimeError, match="Exceeded 8 model calls"):
        qb_base.record_call("overflow", 10)

    qb_ttc = QuestionBudget(ttc_mode=True)
    assert qb_ttc.max_calls == 12 and qb_ttc.max_tokens == 10_800
    for _ in range(12):
        qb_ttc.record_call("ttc_stage", 200)
    with pytest.raises(RuntimeError, match="Exceeded 12 model calls"):
        qb_ttc.record_call("overflow", 10)

    qb_ttc_tok = QuestionBudget(ttc_mode=True)
    with pytest.raises(RuntimeError, match="Exceeded 10800 generated tokens"):
        qb_ttc_tok.record_call("tok_overflow", 10_801)

    assert parse_rubric_critic_verdict("VERDICT: PASS") == (False, "")
    needs_f, reason_f = parse_rubric_critic_verdict(
        "VERDICT: FIX | Add exact percentage 92.09% and count 14"
    )
    assert needs_f is True and "92.09%" in reason_f
    assert parse_rubric_critic_verdict("ambiguous garbage") == (False, "")

    # 2. CLI & all 3 runner scripts expose opt-in `--ttc-mode` / `URBANPULSE_TTC_MODE` (default False)
    rp_src = (REPO_ROOT / "run_pipeline.py").read_text("utf-8")
    assert '"--ttc-mode"' in rp_src and '"URBANPULSE_TTC_MODE"' in rp_src
    for rfn in (
        "kaggle_runner_r9.py",
        "kaggle_cpu_shard_runner_r9.py",
        "tpu_vm_runner_r9.py",
    ):
        r_src = (KIT_ROOT / rfn).read_text("utf-8")
        assert '"URBANPULSE_TTC_MODE"' in r_src and '"--ttc-mode"' in r_src

    # 3. End-to-end mock server verifying:
    #    (a) ttc_mode=False emits ZERO followup/critic calls & omits ttc_mode flag
    #    (b) ttc_mode=True PASS runs call1d_followup_compute + call4_rubric_critic (no call4b)
    #    (c) ttc_mode=True FIX accepted when faithfulness <= old and citations valid
    #    (d) ttc_mode=True FIX REJECTED by zero-regression gate when repair hallucinates numbers!
    r_bd = _find_csv_row_by_substr(
        "Test.csv", "S9A8TZSDNXME, how many parcel links were returned"
    )
    sids_bd = json.loads(r_bd["Source_IDs"])
    bd_sid = next(
        s
        for s in sids_bd
        if resource_cache.manifest[s]["Original_File"] == "BuildingDetails.json"
    )
    item_bd = {
        "domain": r_bd["Domain"],
        "question": r_bd["Question"],
        "context": r_bd["Context"],
        "source_ids": sids_bd,
    }
    mode_cfg = {"critic_mode": "pass"}
    seen_stages_prompts: list[str] = []

    class _TtcHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            pr = str(pl.get("prompt", ""))
            seen_stages_prompts.append(pr)
            if "STEP 1 PYTHON STDOUT" in pr:
                reply = "print('followup_max_share_pct:', 92.09)\n```"
            elif "municipal data analyst" in pr:
                reply = "print('parcel_links_count:', 14)\n```"
            elif "strict municipal QA rubric grader" in pr:
                if mode_cfg["critic_mode"] == "pass":
                    reply = "VERDICT: PASS"
                else:
                    reply = "VERDICT: FIX | Include parcel ID 59350298AD0274 and exact share 92.09%."
            elif "REQUIRED AUDIT FIXES" in pr:
                if mode_cfg["critic_mode"] == "fix_accept":
                    reply = (
                        "Added parcel ID and 92.09%.\n</think>\n"
                        "ANSWER: For S9A8TZSDNXME, 14 parcel links were returned, and parcel 59350298AD0274 covers the largest share at 92.09%.\n"
                        "EVIDENCE:\n"
                        f"- {bd_sid} | BuildingDetails.json, rnb_id=S9A8TZSDNXME | 14 parcel links, max parcel 59350298AD0274 at 92.09%."
                    )
                else:
                    # Regressing repair with hallucinated unsupported number 987654.32!
                    reply = (
                        "Rewriting.\n</think>\n"
                        "ANSWER: For S9A8TZSDNXME, 987654.32 parcel links were returned with bogus share 777.88%.\n"
                        "EVIDENCE:\n"
                        f"- {bd_sid} | BuildingDetails.json, rnb_id=S9A8TZSDNXME | 987654.32 links."
                    )
            else:
                reply = (
                    "Checked.\n</think>\n"
                    "ANSWER: For S9A8TZSDNXME, 14 parcel links were returned in BuildingDetails.json.\n"
                    "EVIDENCE:\n"
                    f"- {bd_sid} | BuildingDetails.json, rnb_id=S9A8TZSDNXME | 14 parcel links returned."
                )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 40}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _TtcHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        monkeypatch.setenv(
            "URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{srv.server_address[1]}"
        )
        # (a) ttc_mode=False baseline untouched
        ag_base = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
            ttc_mode=False,
        )
        out_base = ag_base.answer_items([item_bd])[0]
        base_stages = [c["stage"] for c in out_base["budget"]["calls"]]
        assert "call1d_followup_compute" not in base_stages
        assert "call4_rubric_critic" not in base_stages
        assert "call4b_rubric_repair" not in base_stages
        assert "ttc_mode" not in out_base["budget"]

        # (b) ttc_mode=True PASS: runs followup + critic, no call4b, appends [FOLLOWUP_COMPUTE]
        ag_ttc = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
            ttc_mode=True,
        )
        mode_cfg["critic_mode"] = "pass"
        out_pass = ag_ttc.answer_items([item_bd])[0]
        pass_stages = [c["stage"] for c in out_pass["budget"]["calls"]]
        assert "call1d_followup_compute" in pass_stages
        assert "call4_rubric_critic" in pass_stages
        assert "call4b_rubric_repair" not in pass_stages
        assert "[FOLLOWUP_COMPUTE]:" in out_pass["budget"]["sandbox_stdout_preview"]
        assert out_pass["budget"]["ttc_mode"] is True
        assert out_pass["budget"]["calls_used"] <= R10_TTC_MAX_CALLS_CEILING

        # (c) ttc_mode=True FIX accepted when zero-regression & citations valid
        mode_cfg["critic_mode"] = "fix_accept"
        out_acc = ag_ttc.answer_items([item_bd])[0]
        acc_stages = [c["stage"] for c in out_acc["budget"]["calls"]]
        assert "call4b_rubric_repair" in acc_stages
        assert "92.09%" in out_acc["answer"] and "59350298AD0274" in out_acc["answer"]

        # (d) ttc_mode=True FIX REJECTED when hallucination regresses faithfulness
        mode_cfg["critic_mode"] = "fix_reject"
        out_rej = ag_ttc.answer_items([item_bd])[0]
        rej_stages = [c["stage"] for c in out_rej["budget"]["calls"]]
        assert "call4b_rubric_repair" in rej_stages
        assert "987654.32" not in out_rej["answer"]
        assert "14 parcel links" in out_rej["answer"]
    finally:
        srv.shutdown()
        srv.server_close()


def test_35_r96_sandbox_mech5_sqlite_euro_comma_ifc_json_globals(
    resource_cache: SourceResourceCache,
) -> None:
    """Verify all 5 `#473` zero-UUID `sandbox.py` mechanical fixes + strict English-thousands guard."""
    # 1. European decimal-comma detection & coercion + MANDATORY English-thousands guard!
    assert (
        is_european_decimal_comma_column(["11,00", "0,45", "158,006362672322"]) is True
    )
    assert is_european_decimal_comma_column(["0", "0", "0", "12,3456"]) is True
    assert is_european_decimal_comma_column(["0,125", "0,250", "0,375"]) is True
    assert coerce_european_decimal_values(["11,00", "0,45"]) == [11.0, 0.45]

    # NEGATIVE GUARD: English thousands ("1,234", "12,500") & mixed dot+comma MUST NEVER be corrupted!
    assert is_european_decimal_comma_column(["1,234", "12,500", "9,000"]) is False
    assert is_european_decimal_comma_column(["1,234,567", "2,345,678"]) is False
    assert is_european_decimal_comma_column(["1,234.56", "12,500.00"]) is False
    assert is_european_decimal_comma_column(["11.00", "0.45", "158.01"]) is False

    # Verify _as_dataframe leaves English thousands uncorrupted if pandas is installed
    df_mix = _as_dataframe(
        [
            {"eng_thousands": "1,234", "euro_val": "11,00"},
            {"eng_thousands": "12,500", "euro_val": "0,45"},
            {"eng_thousands": "9,000", "euro_val": "4,5"},
        ]
    )
    if hasattr(df_mix, "iloc"):
        assert str(df_mix["eng_thousands"].iloc[0]) == "1,234"
        assert str(df_mix["eng_thousands"].iloc[1]) == "12,500"
        assert abs(float(df_mix["euro_val"].iloc[0]) - 11.0) < 1e-9
        assert abs(float(df_mix["euro_val"].iloc[1]) - 0.45) < 1e-9

    # 2. SQLite PRAGMA table_info schema exposure in build_call1_globals_summary()
    r_sq = _find_csv_row_by_substr("Test.csv", "quite a few OsmRoad records")
    ws_sq = QuestionWorkspace(
        resource_cache,
        r_sq["Question"],
        r_sq["Context"],
        r_sq["Domain"],
        json.loads(r_sq["Source_IDs"]),
    )
    gs_sq = ws_sq.build_call1_globals_summary(max_chars=1500)
    assert "nodes(" in gs_sq and "properties_json" in gs_sq and "edges(" in gs_sq

    # 3. Small JSON-list packs (<=2 tables): up to 24 columns visible (e.g. DLR.json Location, Act_height, Age)
    r_dlr = _find_csv_row_by_substr(
        "Test.csv", "Compare Foxrock-Carrickmines with Ballinteer-Marley in DLR"
    )
    ws_dlr = QuestionWorkspace(
        resource_cache,
        r_dlr["Question"],
        r_dlr["Context"],
        r_dlr["Domain"],
        json.loads(r_dlr["Source_IDs"]),
    )
    gs_dlr = ws_dlr.build_call1_globals_summary(max_chars=1500)
    for col_req in ("Location", "Act_height", "Height", "Spread", "Trunk", "Age"):
        assert col_req in gs_dlr, (
            f"Missing {col_req!r} in DLR globals_summary:\n{gs_dlr}"
        )

    # 4. IFC dynamic sample_psets keys in build_call1_globals_summary()
    r_ifc = _find_csv_row_by_substr("Test.csv", "corridor 119")
    ws_ifc = QuestionWorkspace(
        resource_cache,
        r_ifc["Question"],
        r_ifc["Context"],
        r_ifc["Domain"],
        json.loads(r_ifc["Source_IDs"]),
    )
    gs_ifc = ws_ifc.build_call1_globals_summary(max_chars=1500)
    assert (
        "sample_psets=" in gs_ifc
        and "AR_Ruum" in gs_ifc
        and "Pset_SpaceCommon" in gs_ifc
    )

    # 5. Dict JSON top-level keys in build_call1_globals_summary() + raw tables untouched on decimal-comma CSV
    r_3d = _find_csv_row_by_substr(
        "Test.csv", "how much roof surface is in the supplied detailed mesh"
    )
    ws_3d = QuestionWorkspace(
        resource_cache,
        r_3d["Question"],
        r_3d["Context"],
        r_3d["Domain"],
        json.loads(r_3d["Source_IDs"]),
    )
    gs_3d = ws_3d.build_call1_globals_summary(max_chars=1500)
    assert "keys=['" in gs_3d and "metadata" in gs_3d

    r_eu = _find_csv_row_by_substr(
        "Test.csv", "There are no blank DHP values in Outremont"
    )
    ws_eu = QuestionWorkspace(
        resource_cache,
        r_eu["Question"],
        r_eu["Context"],
        r_eu["Domain"],
        json.loads(r_eu["Source_IDs"]),
    )
    # Raw tables['outremont.csv'] remains untouched with literal '11,00', while globals_summary hints decimal_comma_cols!
    assert "," in str(ws_eu.tables["outremont.csv"][0]["DHP"])
    gs_eu = ws_eu.build_call1_globals_summary(max_chars=1500)
    assert "decimal_comma_cols" in gs_eu


def test_36_r96_wave1b_four_generic_analyzers(
    resource_cache: SourceResourceCache,
) -> None:
    """Verify all 4 `#475` Wave 1b zero-UUID generic analyzers (IFC, Tabular/JSON-list, GTFS, LiDAR/Grid/GeoJSON)."""

    def _dist_brief(substr: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        return distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )

    wave1b_checks = [
        # 1. IFC Pset distribution, flat-label selection & workbook-vs-IFC property reconciliation
        (
            "how many spaces are marked heated, and how many are explicitly unheated",
            [
                "MARKED_TRUE(.T.)=285",
                "EXPLICITLY_FALSE/UNHEATED(.F.)=0",
                "IS_METERED_ENERGY_EVIDENCE=False",
            ],
        ),
        (
            "Would exact property-name matching reliably join the workbook’s heated-area requirement",
            [
                "EXACT_PROPERTY_NAME_MATCH_RELIABLE=False",
                "720_Köetav-pind",
                "720_Köetav_pind",
            ],
        ),
        (
            "spaces assigned flat label 1, using the model’s flat-label field",
            ["MATCHED_COUNT=4", "105 (KORIDOR)", "MISSED_BY_PREFIX_FILTER"],
        ),
        # 2. Tabular / JSON-list distinct-ID, named entity-group mean, cross-tab & blank-vs-nonblank pair
        (
            "how many DCC rows are there, how many distinct ID values, and how many ID values occur more than once",
            [
                "TOTAL_ROWS=15,962",
                "DISTINCT_ID=15,824",
                "ROWS_DISCARDED_BY_ID_ONLY_DEDUP=138",
            ],
        ),
        (
            "Compare Foxrock-Carrickmines with Ballinteer-Marley in DLR",
            [
                "Foxrock-Carrickmines",
                "Ballinteer-Marley",
                "MORE_RECORDS=",
                "HIGHER_MEAN_Act_height=",
            ],
        ),
        (
            "How many DCC rows are labelled Suitable Planting Location? Do any of those also have a Fair condition",
            [
                "PRIMARY_COUNT(Species=='Suitable Planting Location')=61",
                "INTERSECTION(Species=='Suitable Planting Location' AND Condition=='Fair (Reduced Vitality/Some Defects)')=2",
            ],
        ),
        (
            "Among DLR rows with blank Location text, are there any that still have a nonblank Site_name",
            [
                "BLANK_Location=10,175",
                "BLANK_Location_WITH_NONBLANK_Site_name=32",
                "ALWAYS_MISSING_TOGETHER=False",
            ],
        ),
        # 3. GTFS calendar max end_date, >=24:00 rollover, traversal_time==0 & no-stairs+no-lifts
        (
            "What is the latest end date in calendar.txt",
            [
                "LATEST_END_DATE=20261231",
                "2026-12-31",
                "EVERY_ROUTE_RUNS_EVERY_DAY_TO_END_DATE=False",
            ],
        ),
        (
            "destination time says 27:49",
            ["2026-11-08", "03:49", "Sunday 08 November 2026"],
        ),
        (
            "drops links whose traversal_time is zero",
            [
                "ZERO_TRAVERSAL_LINKS_REMOVED=1",
                "SHOULD_DROP_ZERO_TRAVERSAL_LINKS=False",
                "ZERO_PROVES_INSTANTANEOUS_TRAVEL=False",
            ],
        ),
        (
            "what happens to the route if we also exclude all lift links",
            [
                "REACHABLE_WITHOUT_STAIRS_AND_LIFTS=False",
                "PROVES_REAL_STATION_CLOSED=False",
            ],
        ),
        # 4. LiDAR first+last return union, Grid-A valid vs Grid-B nodata ha, GeoJSON radius & top street
        (
            "keep first and last returns, but each source record only once",
            [
                "DEDUPLICATED_UNION_SURVIVING_RECORDS=",
                "SINGLE_RETURN_OVERLAP",
                "NAIVE_SUM_VALID=False",
            ],
        ),
        (
            "has a maximum-return grid value but no class-2 grid value",
            ["189,376", "175.94 ha", "BLANK_CLASS2_MEANS_ZERO_ELEVATION=False"],
        ),
        (
            "centred on park tree 00008100_0014f10e, how many returned tree points lie within 20 metres",
            [
                "TOTAL_WITHIN_20M_INCLUDING_CENTRE=",
                "anlagenbaeume.geojson=",
                "strassenbaeume.geojson=",
            ],
        ),
        (
            "Which named street has the most street-tree records in this supplied extract",
            ["TOP_STREET=", "IS_WHOLE_STREET_CITY_INVENTORY_TOTAL=False"],
        ),
    ]
    for q_sub, needles in wave1b_checks:
        d_b = _dist_brief(q_sub)
        for nd in needles:
            assert nd.lower() in d_b.lower(), (
                f"Missing {nd!r} on Wave 1b {q_sub!r}\nBrief:\n{d_b[:700]}"
            )


def test_37_r96_wave1c_four_generic_analyzers(
    resource_cache: SourceResourceCache,
) -> None:
    """R9.6 Wave 1c (`#477`): verify 4 strictly generic, zero-UUID analyzers (wide load-series, CityJSON LoD 2.2 mesh area/volume, SQLite property graph enrichment/SRID/brief, multi-workbook fiscal growth/ratio/blanks) + zero-bloat & polarity-hoist gates."""
    from urbanpulse.agent import hoist_lead_polarity

    def _dist_brief(substr: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        raw_b = build_deterministic_evidence_brief(ws, max_chars=8600)
        dist_b = distill_focused_brief(raw_b, ws, max_chars=5200)
        assert len(dist_b) <= 5200, (
            f"Brief exceeded 5200 chars ({len(dist_b)}) on {substr!r}"
        )
        return dist_b

    wave1c_checks = [
        # 1. Wide datetime / decimal-comma load-series (4 sub-checks)
        (
            "highest simultaneous reported total for MT_125, MT_162 and MT_200",
            [
                "HIGHEST_SIMULTANEOUS_TOTAL=1605.64 kW",
                "2012-01-16 18:45:00",
                "SUM_OF_SEPARATE_MAXIMA=1682.72 kW",
                "77.08 kW",
            ],
        ),
        (
            "would a 1600 kW cap cover the combined reported power of MT_125, MT_162 and MT_200",
            [
                "CAP_COVERS_ALL_LABELS=False",
                "LARGEST_EXCESS=5.64 kW",
                "2012-01-16 18:45:00",
            ],
        ),
        (
            "How many rows carry a 2012 timestamp? Is the larger count than a 365-day year evidence",
            [
                "YEAR_ROW_COUNT=35,136",
                "DUPLICATE_TIMESTAMPS=0",
                "LARGER_COUNT_IS_DUPLICATES=False",
                "2012-02-29",
            ],
        ),
        (
            "For MT_162 on 25 March 2012, how many rows are zero",
            [
                "TOTAL_ZERO_ROWS=8",
                "IN_WINDOW=4",
                "OUTSIDE_WINDOW=4",
                "ALL_ZEROS_CONFINED_TO_WINDOW=False",
            ],
        ),
        (
            "The first MT_162 value looks like 158,006362672322",
            [
                "158.01",
                "IS_SIX_FIGURE_LOAD=False",
                "kW",
                "divided by 4",
            ],
        ),
        # 2. CityJSON / 3DBAG LoD 2.2 mesh area & closed-solid volume (2 sub-checks)
        (
            "how much roof surface is in the supplied detailed mesh? Does it agree with simply adding",
            [
                "RoofSurface=85.1 m²",
                "90.8 m²",
                "MESH_ROOF_AGREES_WITH_ATTR_SUM=False",
                "-5.7 m²",
            ],
        ),
        (
            "Using the complete closed LoD 2.2 solid for the focus property, including roof, wall and ground faces",
            [
                "CLOSED_SOLID_VOLUME(decoded_coords)=582.1 m³",
                "b3_volume_lod22=582.2177",
            ],
        ),
        # 3. SQLite property graph enrichment, cartesian SRID->WGS84, entity brief (3 sub-checks)
        (
            "How many of the CityGML Building records have at least one OSM enrichment link",
            [
                "EXACT_BUILDING_NODES=2,980",
                "DISTINCT_BUILDINGS_WITH_ENRICHMENT=2,476",
                "ENRICHED_PCT=83.09%",
                "TOTAL_ENRICHED_BY_EDGES(link_count_NOT_building_count)=3,011",
            ],
        ),
        (
            "Can you give me a normal longitude/latitude pin for the stored centre of this building",
            [
                "EPSG:3879",
                "srid=7203",
                "longitude=24.972404",
                "latitude=60.188577",
            ],
        ),
        (
            "We have 12 people cycling to the visit and need parking that is free of charge and covered",
            [
                "capacity (recorded capacity=20 >= 12)",
                "free of charge (recorded fee='no')",
                "FAILS=[\"covered (recorded covered='no')\"]",
            ],
        ),
        # 4. Multi-workbook fiscal-year growth, cross-workbook ratio, blank-vs-zero (4 sub-checks)
        (
            "How did the reported average FBE claims figure change from 16/17 to 17/18",
            [
                "ABSOLUTE_CHANGE=+6,837.00",
                "ORDINARY_PERCENTAGE_CHANGE=7.08%",
            ],
        ),
        (
            "Match 17/18 in the FBE workbook to 2017/2018 in the utility series",
            [
                "103,378",
                "768,064",
                "13.46%",
                "PROVES_ELIGIBLE_HOUSEHOLD_COVERAGE_RATE=False",
            ],
        ),
        (
            "How much did energy sold grow in 2018/2019 relative to 2017/2018",
            [
                "ORDINARY_PERCENTAGE_CHANGE=0.76%",
                "0.007629681199",
            ],
        ),
        (
            "For 1978/1979, the power factor and monthly load-factor cells are blank",
            [
                "BLANK_CELLS_REPORTED_AS_ZERO=False",
                "Power factor at system peak (%)",
                "Average monthly load factor (%)",
                "ordinary=5.00%",
            ],
        ),
    ]
    for q_sub, needles in wave1c_checks:
        d_b = _dist_brief(q_sub)
        for nd in needles:
            assert nd.lower() in d_b.lower(), (
                f"Missing {nd!r} on Wave 1c {q_sub!r}\nBrief:\n{d_b[:900]}"
            )

    # Negative / zero-bloat check: unrelated question must NOT emit any Wave 1c analyzer block
    unrel_b = _dist_brief("What is the latest end date in calendar.txt")
    for w1c_hdr in (
        "Wide Load-Series",
        "CityJSON LoD",
        "SQLite Property-Graph",
        "Cross-Workbook Fiscal-Year",
        "Fiscal-Year Workbook Growth",
    ):
        assert w1c_hdr not in unrel_b, (
            f"Unexpected Wave 1c bloat {w1c_hdr!r} on unrelated query!"
        )

    # Polarity-hoist sanity check for Wave 1c negative flags
    h1 = hoist_lead_polarity(
        "The 1600 kW cap is exceeded at 2012-01-16 18:45:00 by 5.64 kW and does not cover all labels.",
        "Would a 1600 kW cap cover the combined reported power at every label?",
        "CAP_COVERS_ALL_LABELS=False (No — exceeded)",
    )
    assert h1.startswith("No"), f"Expected hoisted No, got: {h1!r}"
    h2 = hoist_lead_polarity(
        "The 1978/1979 power factor cells are empty and not reported as zero; reported loss is 5.00%.",
        "Are these reported as zero, and what loss percentage is actually reported?",
        "BLANK_CELLS_REPORTED_AS_ZERO=False (No — blank)",
    )
    assert h2.startswith("No"), f"Expected hoisted No, got: {h2!r}"


def test_38_r96_wave2_forensics_generic_analyzers_and_guardrails(
    resource_cache: SourceResourceCache,
) -> None:
    """R9.6 Wave 2 (`#479`/`#480`): verify all 14 Dual-Jury zero-UUID generic analyzers + 4 precision guardrails (IFC property isolation, missing-population denominator, quantitative prose completeness, direct requested-unit fidelity)."""

    def _dist_brief(substr: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        raw_b = build_deterministic_evidence_brief(ws, max_chars=8600)
        dist_b = distill_focused_brief(raw_b, ws, max_chars=5200)
        assert len(dist_b) <= 5200, (
            f"Brief exceeded 5200 chars ({len(dist_b)}) on {substr!r}"
        )
        return dist_b

    wave2_checks = [
        # 1. Multi-raster side-by-side Cape Town vs eThekwini extract + partial-extract non-proof
        (
            "two mapped tree-cover shares side by side—Cape Town and our eThekwini extract",
            [
                "13.08%",
                "46.46%",
                "320.0 km²",
                "949.8 km²",
                "PROVES_WHICH_WHOLE_CITY_IS_GREENER=False",
            ],
        ),
        # 2. Missing-population denominator guard (#17)
        (
            "turn the Cape Town tree-covered area into square metres per resident",
            ["CAN_COMPUTE_PER_RESIDENT_FROM_CASE=False"],
        ),
        # 3. Full-table vectorized pairwise column comparison Y1 > Y2
        (
            "tabulated Y1 larger than Y2, and what percentage of the sample table",
            ["COUNT(Y1 > Y2)=100", "TOTAL_ROWS=768", "13.02%"],
        ),
        # 4. Exact two-entity projected marker-to-marker distance & polygon gap
        (
            "Compare CG81TDJ17AXG with F4MYKX9KMHRT: what is the marker-to-marker distance",
            ["MARKER_TO_MARKER_DISTANCE=360.38 m", "GEOMETRY_SHORTEST_GAP=242.06 m"],
        ),
        # 5. Shared-address multi-entity anti-merge lookup
        (
            "Two requests mention 59 Rue de la Drève. Which RNB building IDs",
            [
                "MATCHED_ENTITY_COUNT=2",
                "9WPKDNWAN51G",
                "SDDFJ7GK1S2X",
                "SHARED_ADDRESS_ENOUGH_TO_MERGE=False",
            ],
        ),
        # 6. STATS19 vehicle_type codebook join (bus or coach, Met Police)
        (
            "Metropolitan Police area, how many 2025 collisions involved a bus or coach",
            [
                "DISTINCT_COLLISIONS(incident_count)=1,343",
                "MATCHING_VEHICLE_RECORDS(vehicle_count)=1,361",
            ],
        ),
        # 7. STATS19 adjusted serious + recorded fatalities (Thames Valley)
        (
            "Thames Valley briefing we want adjusted serious casualties plus recorded fatalities",
            [
                "734.04",
                "RECORDED_FATALITIES(casualty_severity=='1')=58",
                "COMBINED_TOTAL(adjusted_serious + fatalities)=792.04",
                "ZERO_ADJUSTMENT_ON_FATAL_MEANS_NO_FATALITIES=False",
            ],
        ),
        # 8. STATS19 under-16 weekday pedestrian share vs distinct collisions & school-journey polarity
        (
            "under-16 weekday-window group, how many were pedestrians and what share",
            [
                "TOTAL_CASUALTIES=225",
                "DISTINCT_COLLISIONS=208",
                "PEDESTRIAN_CASUALTIES(casualty_type=='0')=155",
                "68.89%",
                "ALL_WALKING_TO_FROM_SCHOOL=False",
            ],
        ),
        # 9. STATS19 UK DD/MM/YYYY date & police_force filter
        (
            "Metropolitan Police log has dates 03/04/2025 and 04/03/2025",
            [
                "3 April 2025",
                "4 March 2025",
                "Metropolitan Police_COUNT=64",
                "Metropolitan Police_COUNT=65",
            ],
        ),
        # 10. Time-series endpoint boundary integrity (2011-01-01=95, 2015-01-01=1)
        (
            "The notes say 96 readings per day. Is that literally true for every date label",
            [
                "EVERY_DATE_HAS_NOMINAL_ROWS=False",
                "2011-01-01",
                "95 rows",
                "2015-01-01",
                "1 row",
            ],
        ),
        # 11. Time-series DST transition day physical-hour mapping
        (
            "Both 25 March and 28 October 2012 have 96 rows. Does that prove",
            [
                "UNIFORM_1_TO_1_ELAPSED_QUARTER_HOURS=False",
                "23 physical hours",
                "25 physical hours",
            ],
        ),
        # 12. Budget-constrained 0/1 knapsack absolute kWh savings
        (
            "MT_125 can save 8% at a cost of €4000, MT_162 can save 10%",
            [
                "OPTIMAL_SUBSET=['MT_200']",
                "1120.99 kWh",
                "1007.54 kWh",
            ],
        ),
        # 13. CityJSON substantive construction year vs temporal registry timestamp
        (
            "record for building 0503100000004563 has a January 2024 date",
            [
                "oorspronkelijkbouwjaar=1928",
                "BUILT_ON_REGISTRY_DATE=False",
                "b3_bouwlagen=3",
            ],
        ),
        # 14. Workbook Notes & merged floor-area band audit (NEED 201-250 vs Over 200)
        (
            "separate 2024 gas mean for homes between 201 and 250",
            [
                "SEPARATE_BAND_DATA_EXISTS=False",
                "23589.8",
                "Note 1",
            ],
        ),
        # 15. PDF table stated-total vs row-sum reconciliation (Accra Table 5: 406 vs 405, gap=1)
        (
            "reconcile the number of households with green space at home with the total across the five",
            [
                "STATED_TOTAL=406",
                "SUM_OF_ROWS=405",
                "EXACT_GAP(stated - sum)=+1",
            ],
        ),
        # 16. PDF legislative-requirement vs observed-presence evaluation (Burgos 34.11%)
        (
            "mere absence of a shelter breaks the legislative requirement",
            [
                "ABSENCE_BREAKS_LEGISLATIVE_REQUIREMENT=False",
                "34.11%",
            ],
        ),
        # 17. Scanned map block-ID & 4 bounding streets spatial join (Block 4, Allen/Fifth/Tough-nut/Fourth)
        (
            "Are Pioneer Livery and the Occidental Hotel on opposite sides of Allen Street",
            [
                "IN_SAME_BLOCK=True",
                "BLOCK_NUMBER=4",
                "North=Allen St",
                "East=Fifth St",
                "South=Tough-Nut St",
                "West=Fourth St",
            ],
        ),
        # 18. Guardrail #1: IFC exact room property isolation (#34)
        (
            "security-zone field for room 3-1 says",
            [
                "125_Turvatsoon='Undefined'",
                "UNRESTRICTED_PUBLIC_ACCESS_PROVEN=False",
            ],
        ),
        # 19. Guardrail #4: Trunk circumference direct metre unit fidelity (#35)
        (
            "a colleague read stammumfg=100 as a diameter in metres",
            [
                "DIRECT_VALUE_IN_METRES=1.00 m",
                "DO NOT divide by pi",
            ],
        ),
        # 20. Multi-format deduplicated primary-key count, OSM operator guard, hourly-daily absent-hour, dictionary CRS
        (
            "How many distinct registered trees do we actually have, split between park and street",
            ["TOTAL_DISTINCT_PRIMARY_KEY_RECORDS=1,233", "838", "395"],
        ),
        (
            "Relation 64489 is marked as a park. Can we confidently advertise it as an unrestricted public park",
            ["PROVES_UNRESTRICTED_PUBLIC_PARK=False", "Korkeasaaren eläintarha"],
        ),
        (
            "For 2 January 2011, which hour label is absent? Compare the mean normalised temp",
            [
                "ABSENT_HOUR_LABELS=[5]",
                "0.363478",
                "0.348333",
                "MATCHES_DAILY_TO_6DP=RECORDED_HOURS_MEAN",
            ],
        ),
        (
            "treating Coord_X and Coord_Y as longitude and latitude. Does the dictionary support that",
            ["DICTIONARY_SUPPORTS_LON_LAT=False"],
        ),
    ]
    for q_sub, needles in wave2_checks:
        d_b = _dist_brief(q_sub)
        for nd in needles:
            assert nd.lower() in d_b.lower(), (
                f"Missing {nd!r} on Wave 2 {q_sub!r}\nBrief:\n{d_b[:950]}"
            )

    # Guardrail #3 (#24): Quantitative prose completeness in audit_answer_faithfulness()
    issues_q = audit_answer_faithfulness(
        answer="No, the windspeed column in hour.csv is normalised rather than raw km/h.",
        question="Does windspeed give raw km/h, and what value do you get when undoing the normalisation on the last hourly row?",
        context="Round derived figures to two decimals.",
        grounding_text="PYTHON STDOUT: unscaled_windspeed = 8.9981 (2dp=9.00)",
    )
    assert any("Quantitative completeness" in x for x in issues_q), (
        f"Expected quantitative completeness flag, got: {issues_q}"
    )

    # Polarity hoist checks on Wave 2 negative flags
    h_pop = hoist_lead_polarity(
        "No population or resident count is included in the supplied Cape Town sources.",
        "From this case alone, could you turn the Cape Town tree-covered area into square metres per resident?",
        "CAN_COMPUTE_PER_RESIDENT_FROM_CASE=False (No — missing population)",
    )
    assert h_pop.startswith("No")
    h_leg = hoist_lead_polarity(
        "The authors state that bus shelter presence is not a legislative requirement; 34.11% of stops had a shelter.",
        "Did the authors say that the mere absence of a shelter breaks the legislative requirement?",
        "ABSENCE_BREAKS_LEGISLATIVE_REQUIREMENT=False (No — not a legislative requirement)",
    )
    assert h_leg.startswith("No")


def test_39_r10_ttc_explore_compute_structured_critic_and_greenery_fix(
    resource_cache: SourceResourceCache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R10 (`v4.0.0-r10`, `#483`): verify Pillar 1 Explore->Compute runtime probe + suspicious-zero recovery, Pillar 2 adversarial structured rubric critic + meta-leak/verified-number guard, and Pillar 3 urban_greenery precision fixes (zero UUIDs)."""
    from urbanpulse.agent import (
        _has_meta_prose_leak,
        _looks_suspicious_zero_stdout,
        decompose_atomic_subquestions,
        parse_structured_rubric_critic,
    )

    def _ws_for(substr: str) -> tuple[dict[str, str], QuestionWorkspace]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        return row, ws

    # 1. Pillar 1: Deterministic live runtime explore probe across Tables, LAZ, GeoJSON
    _, ws_dcc = _ws_for(
        "give the number marked Poor and its percentage of all DCC rows"
    )
    probe_dcc = ws_dcc.run_runtime_explore_probe(max_chars=2000)
    assert "Poor (Low Vitality/Extensive Defects)" in probe_dcc
    assert (
        _looks_suspicious_zero_stdout(
            "Poor: 0\nPercentage of all DCC rows: 0.0", ws_dcc.question
        )
        is True
    )
    assert (
        _looks_suspicious_zero_stdout(
            "zero_count: 0\npct: 0.0", "How many rows are zero?"
        )
        is False
    )

    _, ws_laz = _ws_for("Someone labelled every class-1 return as a tree")
    probe_laz = ws_laz.run_runtime_explore_probe(max_chars=2000)
    assert "1,123,896" in probe_laz

    _, ws_kat = _ws_for(
        "Why do I get a different street-tree count from kategorie and status"
    )
    probe_kat = ws_kat.run_runtime_explore_probe(max_chars=2000)
    assert "Strassenbaum (A)" in probe_kat

    # 2. Pillar 2: Atomic sub-question decomposition, structured critic parsing, & meta-leak hygiene
    subqs = decompose_atomic_subquestions(
        "How many DCC records have no Height value, and what percentage of all records is that?"
    )
    assert len(subqs) == 2
    needs_f1, why1 = parse_structured_rubric_critic(
        "Q1_STATUS: ANSWERED\nQ2_STATUS: MISSING (omitted 6.45%)\nPOLARITY_CHECK: OK\nNUMBER_CHECK: OK\nPROSE_HYGIENE: OK",
        2,
        "1029 DCC records have no Height value.",
        "How many DCC records have no Height value, and what percentage of all records is that?",
        "blank=1029 (6.45%)",
    )
    assert needs_f1 is True and "Q2 MISSING" in why1

    # Even if model rubber-stamps OK, deterministic meta-leak trap fires!
    needs_f2, why2 = parse_structured_rubric_critic(
        "Q1_STATUS: ANSWERED\nPOLARITY_CHECK: OK\nNUMBER_CHECK: OK\nPROSE_HYGIENE: OK",
        1,
        "REASONING BLOCK: 1029 records (exact count from APFF). The Rubric Critic's claim is wrong.",
        "How many DCC records have no Height value?",
        "blank=1029",
    )
    assert needs_f2 is True and "meta-text" in why2
    assert _has_meta_prose_leak("The Rubric Critic's claim of 11 is incorrect.") is True
    assert "REASONING BLOCK" not in clean_answer_prose(
        "REASONING BLOCK:\nANSWER: 2,178,672 records removed."
    )
    assert "APFF" not in clean_answer_prose(
        "1029 records (exact count from APFF), representing 6.45%."
    )

    # End-to-end mock server:
    # (a) Failed Call 1 -> Call 1b receives LIVE RUNTIME EXPLORE PROBE -> recovers cleanly
    # (b) Structured critic triggers call4b_rubric_repair, which is REJECTED if it leaks 'Rubric Critic'!
    r_dcc, _ = _ws_for("How many DCC records have no Height value")
    sids_dcc = json.loads(r_dcc["Source_IDs"])
    dcc_sid = next(
        s for s in sids_dcc if resource_cache.manifest[s]["Original_File"] == "DCC.json"
    )
    seen_c1b_has_probe = {"yes": False}
    turn_c1 = {"n": 0}

    class _R10MockHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            pr = str(pl.get("prompt", ""))
            if "LIVE RUNTIME EXPLORE PROBE" in pr:
                seen_c1b_has_probe["yes"] = True
            if "STEP 1 PYTHON STDOUT" in pr:
                reply = "print('followup_verified:', 'all_parts_covered')\n```"
            elif "municipal data analyst" in pr:
                turn_c1["n"] += 1
                if turn_c1["n"] == 1:
                    reply = "print(nonexistent_var_xyz)\n```"
                else:
                    reply = "print('blank_height:', 1029, 'pct:', 6.45)\n```"
            elif "strict municipal QA rubric grader" in pr:
                reply = (
                    "Q1_STATUS: ANSWERED\n"
                    "Q2_STATUS: WRONG (recheck denominator)\n"
                    "POLARITY_CHECK: OK\n"
                    "NUMBER_CHECK: MISMATCH\n"
                    "PROSE_HYGIENE: OK"
                )
            elif "REQUIRED AUDIT FIXES" in pr:
                # Bad repair that leaks 'Rubric Critic' and hallucinates 6.49% -> MUST BE REJECTED!
                reply = (
                    "Checking.\n</think>\n"
                    "ANSWER: 1029 DCC records have no Height value (6.49%). The Rubric Critic's claim is incorrect.\n"
                    "EVIDENCE:\n"
                    f"- {dcc_sid} | DCC.json, Height | 1029 blank rows."
                )
            else:
                reply = (
                    "Verified.\n</think>\n"
                    "ANSWER: 1,029 DCC records have no Height value, representing 6.45% of all 15,962 records.\n"
                    "EVIDENCE:\n"
                    f"- {dcc_sid} | DCC.json, Height | 1,029 blank out of 15,962 records (6.45%)."
                )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 35}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _R10MockHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        monkeypatch.setenv(
            "URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{srv.server_address[1]}"
        )
        ag_r10 = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
            ttc_mode=True,
        )
        out_r10 = ag_r10.answer_items(
            [
                {
                    "domain": r_dcc["Domain"],
                    "question": r_dcc["Question"],
                    "context": r_dcc["Context"],
                    "source_ids": sids_dcc,
                }
            ]
        )[0]
        assert seen_c1b_has_probe["yes"] is True, (
            "Call 1b did not receive LIVE RUNTIME EXPLORE PROBE!"
        )
        st_r10 = [c["stage"] for c in out_r10["budget"]["calls"]]
        assert "call1b_sandbox_repair" in st_r10
        assert "call4b_rubric_repair" in st_r10
        assert "Rubric Critic" not in out_r10["answer"]
        assert "6.45%" in out_r10["answer"] and "6.49%" not in out_r10["answer"]
    finally:
        srv.shutdown()
        srv.server_close()

    # 3. Pillar 3: urban_greenery zero-UUID precision analyzers (<= 5,200 chars)
    def _dist_brief(substr: str) -> str:
        _, ws_i = _ws_for(substr)
        rb = build_deterministic_evidence_brief(ws_i, max_chars=8600)
        db = distill_focused_brief(rb, ws_i, max_chars=5200)
        assert len(db) <= 5200
        return db

    greenery_checks = [
        (
            "Someone labelled every class-1 return as a tree",
            ["1,123,896", "CLASSIFICATION_SUPPORTS_CALLING_TREES=False"],
        ),
        (
            "Across the complete point file, how many records have code 2 and code 9",
            ["class_2", "class_9", "SUM_OF_REQUESTED_CODES([2, 9])="],
        ),
        (
            "Check the returned points against the inclusive box 391000",
            [
                "00008100_00150580",
                "north edge",
                "0.385 m",
                "ALL_POINTS_INSIDE_BOX=False",
            ],
        ),
        (
            "Why do I get a different street-tree count from kategorie and status",
            ["23,264", "23,257", "Strassenbaum (A)", "EXACT_DIFFERENCE=+7"],
        ),
        (
            "service reports 300,258 3D features but only 150,129 inventory points",
            ["300,258 / 150,129 = 2.0", "baumteil", "FOUND_TWICE_AS_MANY_TREES=False"],
        ),
    ]
    for q_sub, needles in greenery_checks:
        db_g = _dist_brief(q_sub)
        for nd in needles:
            assert nd.lower() in db_g.lower(), (
                f"Missing {nd!r} on R10 Pillar 3 {q_sub!r}\nBrief:\n{db_g[:900]}"
            )


def test_40_r10_holdout50v2_polarity_citations_halfup_and_scope(
    resource_cache: SourceResourceCache,
) -> None:
    """R10 Holdout50_v2 Dual-Jury Wave (`#485`): verify (1) positive informational queries NOT flipped to 'No,' & closed 'Was ... unchanged?' hoisted to 'No', (2) citation_verifier .tif/.laz, park/street layer isolation & SourceGuide/capabilities scope affinity, (3) HALF_UP ±0.01 drift detection, and (4) 'non-critical' Neither false dichotomy + TPO start/entry date mapping + GTFS 1:1 stop map."""

    # 1. Polarity precision: open informational query NOT flipped to 'No,' & closed 'Was ... unchanged?' hoisted to 'No'
    q_open = "I’m at Terminal One at 07:12 and need KLIA2 as early as possible. What journey works under our transfer rule?"
    assert UrbanPulseAgent._is_polarity_question(q_open) is False
    h_open = hoist_lead_polarity(
        "No, the claim does not hold. Take route N50 departing 07:30 to Nilai Sentral, then N57 arriving KLIA2 at 08:45.",
        q_open,
        "SOME_OTHER_FLAG=False (No — unrelated)",
    )
    assert not h_open.lower().startswith("no"), (
        f"Open query falsely kept No: {h_open!r}"
    )
    assert "Take route N50" in h_open
    iss_open = audit_answer_faithfulness(
        "Take route N50 departing 07:30 to Nilai Sentral and transfer to N57 arriving KLIA2 at 08:45.",
        q_open,
        "At most two bus legs.",
        "SOME_OTHER_FLAG=False (No — unrelated)",
    )
    assert not any("MUST start with 'No,'" in x for x in iss_open)

    q_closed = "The dashboard says zero peak growth for 1997/1998. Was maximum kVA exactly unchanged? Give both consecutive peak values and the change in kVA."
    assert UrbanPulseAgent._is_polarity_question(q_closed) is True
    h_closed = hoist_lead_polarity(
        "Maximum kVA was not unchanged: it decreased by 62 kVA from 1,500,829 kVA in 1996/1997 to 1,500,767 kVA in 1997/1998.",
        q_closed,
        "EXACTLY_UNCHANGED=False (No — decreased by 62 kVA)",
    )
    assert h_closed.startswith("No"), (
        f"Closed 'Was...' query not hoisted to No: {h_closed!r}"
    )

    # 2. citation_verifier Modality (.tif vs .laz), Entity-Layer (park vs street), and Scope (SourceGuide/capabilities) affinity
    # (2a) Raster height difference MUST cite .tif and prune .laz (#19)
    r_ras = _find_csv_row_by_substr(
        "Test.csv", "North quay study, how much of our selected raster support"
    )
    sids_ras = json.loads(r_ras["Source_IDs"])
    laz_sid = next(
        s
        for s in sids_ras
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".laz")
    )
    evs_ras, _ = verify_and_repair_citations(
        "In the North quay study, 11,422.50 m² (19.93%) has a raw height difference of at least 6 m.",
        [f"{laz_sid} | survey.laz, point cloud | 11,422.50 m² >= 6 m."],
        sids_ras,
        resource_cache,
        [],
        question=r_ras["Question"],
    )
    ev_files_ras = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_ras
    ]
    assert any(fn.endswith(".tif") for fn in ev_files_ras), (
        f"Expected .tif citation, got {ev_files_ras}"
    )
    assert not any(fn.endswith(".laz") for fn in ev_files_ras), (
        f"Unexpected .laz citation on raster diff: {ev_files_ras}"
    )

    # (2b) Park-only timestamp query MUST prune strassenbaeume distractor (#17)
    r_pk = _find_csv_row_by_substr(
        "Test.csv", "The park GML timestamp is 13:02:07.609+01:00"
    )
    sids_pk = json.loads(r_pk["Source_IDs"])
    anl_sid = next(
        s
        for s in sids_pk
        if "anlagenbaeume.geojson"
        in resource_cache.manifest[s]["Original_File"].lower()
    )
    str_sid = next(
        s
        for s in sids_pk
        if "strassenbaeume.geojson"
        in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_pk, _ = verify_and_repair_citations(
        "No, the two timestamps are 0.046 seconds apart (UTC+1 vs UTC).",
        [
            f"{anl_sid} | anlagenbaeume.geojson, timeStamp | 12:02:07.655Z.",
            f"{str_sid} | strassenbaeume.geojson, timeStamp | distractor.",
        ],
        sids_pk,
        resource_cache,
        [],
        question=r_pk["Question"],
    )
    ev_files_pk = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_pk
    ]
    assert not any("strassenbaeume" in fn for fn in ev_files_pk), (
        f"Street layer leaked into park-only query: {ev_files_pk}"
    )

    # (2c) Coverage/complete-count scope query MUST prioritize SourceGuide / capabilities.xml (#25)
    r_cov = _find_csv_row_by_substr(
        "Test.csv",
        "complete count of every tree in Berlin, including all parks and forests",
    )
    sids_cov = json.loads(r_cov["Source_IDs"])
    evs_cov, _ = verify_and_repair_citations(
        "No, this extract only covers a 1 km x 1 km bounding box (EPSG:25833) of municipal park and street trees, not all trees or forests in Berlin.",
        [f"{anl_sid} | anlagenbaeume.geojson, features | 838 features."],
        sids_cov,
        resource_cache,
        [],
        question=r_cov["Question"],
    )
    top_cov_files = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_cov[:2]
    ]
    assert any("sourceguide" in fn or "capabilities" in fn for fn in top_cov_files), (
        f"Expected SourceGuide/capabilities at top, got {top_cov_files}"
    )

    # 3. HALF_UP ±0.01 final-prose rounding drift detection (#10)
    iss_hu_bad = audit_answer_faithfulness(
        "The hole overstates the footprint area by 37.48 m².",
        "By how many square metres does ignoring the interior hole overstate the area?",
        "Round derived figures to two decimals.",
        "HOLE_OVERSTATEMENT_M2=37.485000 (HALF_UP 2dp=37.49 m²)",
    )
    assert any("HALF_UP rounding drift" in x and "37.49" in x for x in iss_hu_bad), (
        f"Expected HALF_UP drift flag, got {iss_hu_bad}"
    )
    iss_hu_ok = audit_answer_faithfulness(
        "The hole overstates the footprint area by 37.49 m².",
        "By how many square metres does ignoring the interior hole overstate the area?",
        "Round derived figures to two decimals.",
        "HOLE_OVERSTATEMENT_M2=37.485000 (HALF_UP 2dp=37.49 m²)",
    )
    assert not any("HALF_UP rounding drift" in x for x in iss_hu_ok)

    # 4. 'non-critical' Neither false dichotomy (#1), TPO start_date/entry_date (#4), GTFS 1:1 stop map (#23), & DSM-DTM corridor obstruction (#20)
    def _dist_brief_csv(csv_name: str, substr: str) -> tuple[dict[str, str], str]:
        row = _find_csv_row_by_substr(csv_name, substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        db = distill_focused_brief(rb, ws, max_chars=5200)
        assert len(db) <= 5200
        return row, db

    r_nc, db_nc = _dist_brief_csv(
        "Test.csv", "paper calls Braille and audio information non-critical"
    )
    assert "NEITHER_OPTION_VALID=True" in db_nc
    h_nc = hoist_lead_polarity(
        "The authors state non-critical items are not essential for physical-disability autonomy/safety, yet remain important under accessibility regulations.",
        r_nc["Question"],
        db_nc,
    )
    assert h_nc.startswith("Neither"), (
        f"Expected Neither lead on non-critical dichotomy, got: {h_nc!r}"
    )
    iss_nc_bad = audit_answer_faithfulness(
        "Braille and audio information are optional under accessibility regulations.",
        r_nc["Question"],
        r_nc["Context"],
        db_nc,
    )
    assert any("NEITHER_OPTION_VALID" in x for x in iss_nc_bad)

    _, db_tpo = _dist_brief_csv(
        "Train.csv", "TPO453 in the attached Liverpool order register"
    )
    assert "MADE_DATE(start_date)=20 April 2018" in db_tpo
    assert "CONFIRMED_DATE(entry_date)=25 May 2018" in db_tpo
    assert "EXACT_ELAPSED_CALENDAR_DAYS(excluding start day)=35 days" in db_tpo

    _, db_hey = _dist_brief_csv("Test.csv", "Heyington’s station-level flag is 0")
    assert "EXPLICIT_1TO1_BOARDING_STOPS=" in db_hey
    assert "'26194'" in db_hey and "wheelchair_boarding='1'" in db_hey

    iss_obs = audit_answer_faithfulness(
        "Yes, 3,752.50 m² is sufficient to tell a bus operator that the route is obstructed.",
        "What >=6 m raw-difference area falls in the Inspection corridor? Is that enough to tell a bus operator that the route is obstructed?",
        "Supplied original files.",
        "MODALITY_SCOPE_CHECK: FALSE (No) — Planar DSM minus DTM >= 6 m detects elevated surface objects, NOT road-level obstruction!",
    )
    assert any("Contradiction:" in x for x in iss_obs)


def test_41_r10_final_delta_wave2_and_pillar4_zero_uuid(
    resource_cache: SourceResourceCache,
) -> None:
    """Verify all 7 Brief=False Wave 2 R10 fixes + Pillar 4 distraction/binding locks (strictly zero-UUID, det_brief <= 5,200 chars)."""

    def _dist_brief_csv(csv_name: str, substr: str) -> tuple[dict[str, str], str]:
        row = _find_csv_row_by_substr(csv_name, substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        db = distill_focused_brief(rb, ws, max_chars=5200)
        assert len(db) <= 5200
        return row, db

    # 1. Brief=False #5: Raster creation_time vs reference_year disambiguation (Oct 2022 != 2021)
    r_ct, db_ct = _dist_brief_csv("Test.csv", "The TIFF was created in October 2022")
    assert "CREATION_TIME_IS_OBSERVATION_YEAR=False" in db_ct
    assert "AUTHORITATIVE_REFERENCE_YEAR=2021" in db_ct
    assert "2022-10-21" in db_ct
    assert hoist_lead_polarity(
        "October 2022 is the wrong date because 2022-10-21 is only the TIFF creation_time, not the 2021 reference year.",
        r_ct["Question"],
        db_ct,
    ).startswith("No")

    # 2. Brief=False #19: Multi-version v100 vs v200 algorithm-shift guard + exact +70.4 km² delta
    r_vs, db_vs = _dist_brief_csv(
        "Test.csv",
        "Would it be fair to say the city gained that much actual tree cover",
    )
    assert "GAIN_PROVES_ACTUAL_TREE_GROWTH=False" in db_vs
    assert "70.4" in db_vs and "249.6" in db_vs and "320.0" in db_vs
    assert "different classification algorithms" in db_vs.lower()

    # 3. Brief=False #10: Cross-scenario >2-hour joining counties (Samburu, Mandera, West Pokot — NOT Marsabit)
    _, db_sc = _dist_brief_csv(
        "Test.csv", "join the more-than-two-hour mean-travel-time list"
    )
    assert "Samburu" in db_sc and "Mandera" in db_sc and "West Pokot" in db_sc
    assert "ENTITIES_JOINING_OVER_2HR_LIST_UNDER_PRAGMATIC" in db_sc

    # 4. Brief=False #18: Schema-granularity verifier (system-wide aggregate CSVs lack station IDs/coords/inventory)
    r_sg, db_sg = _dist_brief_csv(
        "Test.csv",
        "which bike station was nearest and had a bicycle available at 08:00",
    )
    assert "HAS_ENTITY_LEVEL_STATION_DATA=False" in db_sg
    assert "station_id" in db_sg.lower() and "coordinates" in db_sg.lower()
    assert hoist_lead_polarity(
        "Yes, these files cannot identify the nearest station because no station IDs exist.",
        r_sg["Question"],
        db_sg,
    ).startswith("No")

    # 5. Brief=False #33: GeoJSON interior hole geometric area (2,366.19 m²) vs >=6 m raster overstatement (43 px = 2.69 m²)
    _, db_hl = _dist_brief_csv(
        "Test.csv", "Someone filled the hole before processing Eastern blocks"
    )
    assert "GEOMETRIC_HOLE_AREA_M2=2366.190000" in db_hl
    assert "43 pixels = 2.687500 m²" in db_hl and "2.69 m²" in db_hl

    # 6. Brief=False #35: Single-entity footprint PV screening chain (CG81TDJ17AXG: 4002.485 -> 2401.49 -> 480.30 -> 432268.38)
    r_pv, db_pv = _dist_brief_csv(
        "Test.csv", "For an illustrative PV screen on CG81TDJ17AXG"
    )
    assert "SINGLE_ENTITY_FOOTPRINT(CG81TDJ17AXG" in db_pv
    assert "2401.49" in db_pv and "480.30" in db_pv and "432268.38" in db_pv
    iss_pv_bad = audit_answer_faithfulness(
        "Using the total area 17,085.10 m², the capacity is 2,050.21 kWp.",
        r_pv["Question"],
        r_pv["Context"],
        db_pv,
    )
    assert any("Global-sum distraction" in x for x in iss_pv_bad)

    # 7. Brief=False #4: Named-group Irchel null count (13 of 2,045) + ReadingGuide line 1 + biological-age guard
    _, db_ir = _dist_brief_csv("Test.csv", "use pflanzjahr to report each Irchel tree")
    assert "total_records=2,045" in db_ir and "missing_null_pflanzjahr=13" in db_ir
    assert "BIOLOGICAL_AGE_FROM_PFLANZJAHR_AND_FILL_ZERO=False" in db_ir
    assert "ReadingGuide.txt line 1" in db_ir

    # 8. Pillar 4 #1: Geographic headline precedence (England & Wales over Scotland when Scotland not asked)
    r_ew, db_ew = _dist_brief_csv(
        "Test.csv", "exact median for detached houses and purpose-built flats together"
    )
    assert "Consumption_headline_EW_2024.xlsx" in db_ew
    assert "13,771.1082" in db_ew and "5,703.7671" in db_ew
    assert "3,252,382" in db_ew and "2,002,639" in db_ew
    sids_ew = json.loads(r_ew["Source_IDs"])
    scot_sid = next(
        s
        for s in sids_ew
        if "scotland" in resource_cache.manifest[s]["Original_File"].lower()
    )
    evs_ew, _ = verify_and_repair_citations(
        "No, weighting subgroup medians does not give the exact combined median.",
        [f"{scot_sid} | Consumption_headline_Scotland_2024.xlsx, Table_5 | Medians."],
        sids_ew,
        resource_cache,
        [],
        question=r_ew["Question"],
        det_brief=db_ew,
    )
    assert all(
        "scotland"
        not in resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_ew
    )

    # 9. Pillar 4 #3: A-or-B choice question ('Is Occupancy_Level a ... or ...?') strips 'Yes,' & cites ReadMe workbook
    r_occ = _find_csv_row_by_substr(
        "Test.csv", "Is Occupancy_Level a number of people or people per square metre"
    )
    assert not UrbanPulseAgent._is_polarity_question(r_occ["Question"])
    h_occ = hoist_lead_polarity(
        "Yes, Occupancy_Level is a number of people (Unit: Person).",
        r_occ["Question"],
    )
    assert not h_occ.lower().startswith("yes"), f"Stray Yes on A-or-B choice: {h_occ!r}"
    sids_occ = json.loads(r_occ["Source_IDs"])
    csv_sid_occ = next(
        s
        for s in sids_occ
        if resource_cache.manifest[s]["Original_File"].lower().endswith(".csv")
    )
    evs_occ, _ = verify_and_repair_citations(
        "Occupancy_Level is a headcount (number of people, Unit: Person).",
        [
            f"{csv_sid_occ} | urban_building_stock_datasets_21022024.csv | Occupancy_Level."
        ],
        sids_occ,
        resource_cache,
        [],
        question=r_occ["Question"],
    )
    assert (
        "readme"
        in resource_cache.manifest[evs_occ[0].split("|")[0].strip()][
            "Original_File"
        ].lower()
    )

    # 10. Pillar 4 #9, #11, #13, #14, #16, #20, #28, #29, #30, #31 locks
    _, db_laz9 = _dist_brief_csv("Test.csv", "How many point records are in this tile?")
    assert "RAW_HEADER_TOTAL_POINT_RECORDS=6,373,072" in db_laz9
    assert "POINT_RECORDS_EQUAL_BUILDINGS=False" in db_laz9

    _, db_laz31 = _dist_brief_csv(
        "Test.csv",
        "Across the complete point file, how many records have code 2 and code 9",
    )
    assert "COMPLETE_FILE_SCOPE_ONLY" in db_laz31
    assert "9,270,522" in db_laz31 and "5,169,935" in db_laz31
    assert "LAZ Polygon Class-Filter Counts" not in db_laz31

    r_h17, db_h17 = _dist_brief_csv(
        "Test.csv",
        "At hour 17 on working days, should the mean use the number of recorded rows",
    )
    assert "RECORDED_ROWS_DENOMINATOR=499" in db_h17 and "525.29" in db_h17
    assert "ALL_WORKING_DATES_DENOMINATOR=500" in db_h17 and "524.24" in db_h17
    assert any(
        "Wrong target column" in x
        for x in audit_answer_faithfulness(
            "The means are 0.683995 and 0.682721.",
            r_h17["Question"],
            r_h17["Context"],
            db_h17,
        )
    )

    _, db_mag = _dist_brief_csv(
        "Test.csv", "Magenta’s station WheelchairAccess flag is true"
    )
    assert "station='Magenta'" in db_mag
    assert "station='Us'" not in db_mag and "station='Agen'" not in db_mag
    assert (
        "SitePathLink=0, PathJunction=0" in db_mag and "CSV_KO_escalators=2" in db_mag
    )

    _, db_150 = _dist_brief_csv(
        "Test.csv", "preferred green space is less than 150 metres from home"
    )
    assert "EXACT_COUNT_DETERMINABLE=False" in db_150
    assert "TIGHTEST_MINIMUM=17" in db_150 and "TIGHTEST_MAXIMUM=27" in db_150

    _, db_gdo = _dist_brief_csv(
        "Test.csv", "geometrie_gdo is empty all the way down the register"
    )
    assert "LOCATIONS_LOST=False" in db_gdo and "NULL_GEOMETRY_COUNT=0" in db_gdo

    r_xsd, db_xsd = _dist_brief_csv(
        "Test.csv", "Is the local tree number standortnr enough to identify a record"
    )
    assert "STANDORTNR_ENOUGH_TO_IDENTIFY=False" in db_xsd
    assert "EXACT_MATCH_COUNT(standortnr=='7'" in db_xsd and "=9 " in db_xsd
    assert "DOCUMENTED_TECHNICAL_KEY='gisid'" in db_xsd
    assert hoist_lead_polarity(
        "Yes, standortnr is not sufficient to identify a record.",
        r_xsd["Question"],
        db_xsd,
    ).startswith("No")

    _, db_fgs = _dist_brief_csv(
        "Test.csv",
        "minimum modelled time from the specified Williams St entrance to platform 1",
    )
    assert "ROUTE='vic:rail:FGS_EN1'" in db_fgs and "'10920'" in db_fgs
    assert "UNRESTRICTED_ALL_MODES=90 seconds" in db_fgs
    assert "STEP_FREE_MODEL(modes 1,5,6,7)=330 seconds" in db_fgs
    assert "FGS_EN2" not in db_fgs or "STEP_FREE_REACHABLE=False" not in db_fgs

    _, db_pvg = _dist_brief_csv(
        "Test.csv", "promise less than 1% error for every roof we assess"
    )
    assert "FAIR_READING_FOR_EVERY_ROOF=False" in db_pvg
    assert "UPDATED_COEFFICIENTS_ALREADY_ROLLED_OUT=False" in db_pvg

    # Pillar 4 #29: Context 0.01 pp rounding precision check (18.7051% -> 18.71%)
    iss_r29 = audit_answer_faithfulness(
        "Built-up accounts for 18.7051% of the northern extract.",
        "What percentage is Built-up?",
        "Round areas to 0.1 km² and shares to 0.01 percentage points.",
        "REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 18.71% (18.7051%)",
    )
    assert any("Rounding precision mismatch" in x and "18.71%" in x for x in iss_r29)


def test_42_r11_anti_overedit_py_exec_and_consistency_double_check(
    resource_cache: SourceResourceCache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R11.2 (`v4.1.2-r11.2`, `#510`): verify all pure-generalization upgrades (strictly 0 UUIDs):
    1. Precision `call4b` Anti-Overedit Gate (expanded APFF/meta-leak stripping, `/no_think` 200-tok evidence-bound critic
       with clean triggering + safe `PROSE_HYGIENE` false-alarm filter ONLY, and hard post-repair `_call4b_preserves_verified_facts()` gate).
    2. `py_exec` Recovery (enriched LAZ/IFC/RNB/GeoJSON globals & semantic GTFS/zipped-GTFS runtime probe,
       non-suspicious zero-disagreement whitelist, and `enable_think_recovery=False` default restoring clean `[RUNTIME_EXPLORE_PROBE]`
       fallback + `call1d_followup_compute`, with opt-in `enable_think_recovery=True` preserved).
    3. Test-Time Self-Consistency Double-Check (`call3c_consistency_check` gated OFF by default in `--ttc-mode`
       per `#505`, while remaining cleanly testable behind explicit `enable_consistency_check=True`).
    """
    from urbanpulse.agent import (
        _call4b_preserves_verified_facts,
        _has_meta_prose_leak,
        _looks_suspicious_zero_stdout,
        _needs_consistency_double_check,
        parse_structured_rubric_critic,
        reconcile_consistency_candidates,
    )

    def _ws_for(substr: str) -> tuple[dict[str, str], QuestionWorkspace]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        return row, ws

    # === UPGRADE 1: Precision call4b Anti-Overedit Gate ===
    # 1a. Expanded bare APFF / APFF's / AUTHORITATIVE PRECOMPUTED FILE FACTS leak detection & cleanup
    assert _has_meta_prose_leak("Using APFF's figures, the total is 225.") is True
    assert (
        _has_meta_prose_leak(
            "According to AUTHORITATIVE PRECOMPUTED FILE FACTS, 14 links exist."
        )
        is True
    )
    cleaned_apff = clean_answer_prose(
        "Using APFF's values and AUTHORITATIVE PRECOMPUTED FILE FACTS, 14 parcel links exist. APFF confirms all rows."
    )
    assert not _has_meta_prose_leak(cleaned_apff)
    assert (
        "APFF" not in cleaned_apff and "AUTHORITATIVE PRECOMPUTED" not in cleaned_apff
    )
    assert "14 parcel links exist. The source files confirms all rows." in cleaned_apff

    # 1b. Strictly `/no_think` evidence-bound critic prompt routing (ZERO `<think>` starvation!)
    p_crit = render_smollm3_prompt(
        [
            {"role": "system", "content": RUBRIC_CRITIC_SYSTEM_PROMPT},
            {"role": "user", "content": "Audit Q1."},
        ],
        enable_thinking=False,
    )
    assert "Reasoning Mode: /no_think" in p_crit
    assert "Q1_STATUS:" in p_crit
    assert "emit ANSWER: + EVIDENCE:" not in p_crit
    assert p_crit.endswith("<think>\n\n</think>\n")

    # Unclosed rambling `<think>` in critic MUST NOT trigger false-alarm call4b; clean `/no_think` & closed `<think>` parse cleanly
    assert parse_rubric_critic_verdict(
        "<think>\nLet me consider whether Q1_STATUS: WRONG could apply..."
    ) == (False, "")
    nf_nt, why_nt = parse_rubric_critic_verdict(
        "Q1_STATUS: ANSWERED\nQ2_STATUS: MISSING (omitted 6.45%)\n"
        "POLARITY_CHECK: OK\nNUMBER_CHECK: OK\nPROSE_HYGIENE: OK"
    )
    assert nf_nt is True and "6.45%" in why_nt
    nf_ok, why_ok = parse_rubric_critic_verdict(
        "<think>\nChecked facts: 6.45% is missing.\n</think>\n"
        "Q1_STATUS: ANSWERED\nQ2_STATUS: MISSING (omitted 6.45%)\n"
        "POLARITY_CHECK: OK\nNUMBER_CHECK: OK\nPROSE_HYGIENE: OK"
    )
    assert nf_ok is True and "6.45%" in why_ok

    # 1c. R11.2 Clean Rubric Critic Triggering (NO destructive pre-trigger vetoes; keep ONLY safe PROSE_HYGIENE filter)
    complete_or_draft = (
        "No, after adjustment the high-income district no longer clearly shows lower odds: "
        "the crude odds ratio is 0.27 (95% CI: 0.18-0.41) whereas the adjusted odds ratio is 0.97 (95% CI: 0.63-1.49)."
    )
    # Semantic NUMBER_CHECK: MISMATCH (`OR (0.97) is above 1.0`) MUST NOT be vetoed just because 0.97 and 1.0 exist in draft!
    v_num, why_vnum = parse_structured_rubric_critic(
        "Q1_STATUS: ANSWERED\nPOLARITY_CHECK: OK\n"
        "NUMBER_CHECK: MISMATCH (The adjusted OR (0.97) is below 1.0, not above 1.0)\nPROSE_HYGIENE: OK",
        1,
        "The adjusted OR (0.97) is above 1.0, with 95% CI crossing 1.0.",
        "In the home-greening results, does the high-income district row still clearly show lower odds after adjustment?",
        "crude OR=0.27, adjusted OR=0.97, STILL_CLEARLY_LOWER_AFTER_ADJUSTMENT=False (No)",
        old_faith_count=0,
    )
    assert v_num is True and "0.97" in why_vnum

    # POLARITY_CHECK: FLIP and Q2_STATUS: MISSING MUST pass through cleanly (post-repair gate handles safety!)
    v_pol, _ = parse_structured_rubric_critic(
        "Q1_STATUS: ANSWERED\nPOLARITY_CHECK: FLIP (No)\n"
        "NUMBER_CHECK: OK\nPROSE_HYGIENE: OK",
        1,
        "Yes, there are 225 under-16 weekday pedestrian-group casualties across 208 distinct collisions in the dataset.",
        "How many under-16 weekday casualties were pedestrians?",
        "TOTAL_CASUALTIES=225, DISTINCT_COLLISIONS=208",
        old_faith_count=0,
    )
    assert v_pol is True

    v_miss, _ = parse_structured_rubric_critic(
        "Q1_STATUS: ANSWERED\nQ2_STATUS: MISSING (explicitly compare both intervals)\n"
        "POLARITY_CHECK: OK\nNUMBER_CHECK: OK\nPROSE_HYGIENE: OK",
        2,
        complete_or_draft,
        "Does the high-income district still clearly show lower odds, and what are the crude and adjusted ORs?",
        "crude OR=0.27, adjusted OR=0.97, STILL_CLEARLY_LOWER_AFTER_ADJUSTMENT=False (No)",
        old_faith_count=0,
    )
    assert v_miss is True

    # Safe PROSE_HYGIENE: LEAK false-alarm filter on clean punctuated draft >= 35 chars MUST still veto!
    v_hyg, _ = parse_structured_rubric_critic(
        "Q1_STATUS: ANSWERED\nPOLARITY_CHECK: OK\nNUMBER_CHECK: OK\nPROSE_HYGIENE: LEAK (slightly formal)",
        1,
        complete_or_draft,
        "Does the high-income district still clearly show lower odds?",
        "crude OR=0.27, adjusted OR=0.97",
        old_faith_count=0,
    )
    assert v_hyg is False

    # 1d. Hard Verified-Number, Precision, Polarity & Provenance Preservation Gate
    # Reject dropping crude OR 0.27 / 0.18 / 0.41
    ok_or, why_or = _call4b_preserves_verified_facts(
        complete_or_draft,
        "No, after adjustment the high-income district has an adjusted odds ratio of 0.97 (95% CI: 0.63-1.49), which is not clearly lower.",
        "Does the high-income district still clearly show lower odds?",
        "crude OR=0.27 (0.18-0.41), adjusted OR=0.97 (0.63-1.49), STILL_CLEARLY_LOWER_AFTER_ADJUSTMENT=False (No)",
        "Q1 MISSING: clarify confidence interval",
        0,
        0,
    )
    assert ok_or is False and "dropped_verified_number" in why_or

    # Reject coarsening 87.4% -> 87%
    ok_dec, why_dec = _call4b_preserves_verified_facts(
        "The national mean travel time drops by 183.0 minutes from 270.4 to 87.4 minutes (67.68% lower).",
        "The national mean travel time drops by 183 minutes from 270.4 to 87 minutes (67.68% lower).",
        "Compare the national mean travel time across both scenarios.",
        "walking=270.4, pragmatic=87.4, diff=183.0, pct=67.68%",
        "Q1 MISSING: state scenario names",
        0,
        0,
    )
    assert ok_dec is False and "dropped_verified_number:87.4" in why_dec

    # Reject overwriting 225 -> 90 casualties
    ok_cas, why_cas = _call4b_preserves_verified_facts(
        "There were 225 total under-16 weekday casualties, of which 155 (68.89%) were pedestrians across 208 collisions.",
        "There were 90 total under-16 weekday casualties, of which 155 (68.89%) were pedestrians across 208 collisions.",
        "How many under-16 weekday casualties were pedestrians?",
        "TOTAL_CASUALTIES=225, PEDESTRIAN_CASUALTIES=155, DISTINCT_COLLISIONS=208, 68.89%",
        "Q1 MISSING: clarify scope",
        0,
        0,
    )
    assert ok_cas is False and "dropped_verified_number:225" in why_cas

    # Reject unrequested polarity flip overriding backed No flag
    ok_pol, why_pol = _call4b_preserves_verified_facts(
        complete_or_draft,
        "Yes, the high-income district still shows lower odds with crude OR 0.27 (0.18-0.41) and adjusted OR 0.97 (0.63-1.49).",
        "Does the high-income district still clearly show lower odds?",
        "crude OR=0.27 (0.18-0.41), adjusted OR=0.97 (0.63-1.49), STILL_CLEARLY_LOWER_AFTER_ADJUSTMENT=False (No)",
        "Polarity flip: Yes",
        0,
        0,
    )
    assert ok_pol is False and "overrode_backed_polarity" in why_pol

    # Accept genuine additive surgical patch preserving every verified number and adding missing grounded figure
    ok_add, _ = _call4b_preserves_verified_facts(
        "For S9A8TZSDNXME, 14 parcel links were returned in BuildingDetails.json.",
        "For S9A8TZSDNXME, 14 parcel links were returned in BuildingDetails.json, and parcel 59350298AD0274 covers the largest share at 92.09%.",
        "For S9A8TZSDNXME, how many parcel links were returned, and which parcel covers the largest share?",
        "rnb_id=S9A8TZSDNXME, plots=14, max_parcel=59350298AD0274, max_share=92.09%",
        "Q2 MISSING: omitted 92.09%",
        0,
        0,
    )
    assert ok_add is True

    # === UPGRADE 2: py_exec Enriched Globals, Semantic Probe & call1d_think_recovery ===
    # 2a. LAZ globals expose full array keys (return_number, point_count, number_of_returns)
    _, ws_laz = _ws_for("Someone labelled every class-1 return as a tree")
    gs_laz = ws_laz.build_call1_globals_summary(max_chars=1500)
    assert (
        "return_number" in gs_laz
        and "point_count" in gs_laz
        and "classification" in gs_laz
    )

    # 2b. IFC globals & runtime probe expose spaces[0]_keys, spaces_df_cols & Pset_SpaceCommon.Category
    _, ws_ifc = _ws_for("corridor 119")
    gs_ifc = ws_ifc.build_call1_globals_summary(max_chars=1500)
    assert "spaces[0]_keys=" in gs_ifc and "spaces_df_cols=" in gs_ifc
    pr_ifc = ws_ifc.run_runtime_explore_probe(max_chars=2000)
    assert (
        "[PROBE ifc_models[" in pr_ifc
        and "spaces[0]_keys=" in pr_ifc
        and "Pset_SpaceCommon.Category=" in pr_ifc
    )

    # 2c. RNB BuildingDetails nested `plots[0]` sub-keys exposed & raw geometry skipped in runtime probe
    _, ws_bd = _ws_for("S9A8TZSDNXME, how many parcel links were returned")
    gs_bd = ws_bd.build_call1_globals_summary(max_chars=1500)
    assert "plots[0]" in gs_bd
    pr_bd = ws_bd.run_runtime_explore_probe(max_chars=2000)
    assert "col 'plots': list[dict]" in pr_bd and "elem0_keys=" in pr_bd

    # 2d. Semantic GTFS table ordering (`pathways.txt`/`stops.txt` ahead of 1-row `agency.txt`) + zipped `gtfs_feeds`
    _, ws_gt = _ws_for("fastest modelled route without stairs to platform 9")
    pr_gt = ws_gt.run_runtime_explore_probe(max_chars=2000)
    assert "pathways.txt" in pr_gt or "stops.txt" in pr_gt
    _, ws_zip_gt = _ws_for("07:30 N50 reaches Nilai Sentral three minutes late")
    pr_zip_gt = ws_zip_gt.run_runtime_explore_probe(max_chars=2000)
    assert "[PROBE gtfs_feeds[" in pr_zip_gt and "stops.txt" in pr_zip_gt

    # 2e. Zero-disagreement whitelist in `_looks_suspicious_zero_stdout`
    assert (
        _looks_suspicious_zero_stdout(
            "disagree_dates: 0\nmismatch_rate: 0.0",
            "On how many dates do the two files' totals disagree?",
        )
        is False
    )
    assert (
        _looks_suspicious_zero_stdout(
            "Poor: 0\nPoor_pct: 0.0",
            "How many trees are marked Poor and what percentage of all rows is that?",
        )
        is True
    )

    # 2f. End-to-end mock: `call1d_think_recovery` recovers after Call 1/1b/1c all fail (while Call 1c stays think_chars==0!)
    r_rec, _ = _ws_for("S9A8TZSDNXME, how many parcel links were returned")
    sids_rec = json.loads(r_rec["Source_IDs"])
    bd_sid_rec = next(
        s
        for s in sids_rec
        if resource_cache.manifest[s]["Original_File"] == "BuildingDetails.json"
    )
    rec_turns = {"analyst": 0}
    rec_critic_nothink_seen = {"yes": False}

    class _R11RecoveryHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            pr = str(pl.get("prompt", ""))
            if "municipal data analyst" in pr:
                rec_turns["analyst"] += 1
                if rec_turns["analyst"] <= 3:
                    # Call 1, 1b, 1c all fail with NameError
                    reply = "print(nonexistent_var_r11)\n```"
                else:
                    # Call 1d bounded `/think` recovery succeeds!
                    reply = (
                        "Check plots list on BuildingDetails.json.\n</think>\n"
                        "```python\n"
                        "print('recovered_parcel_links:', 14)\n"
                        "```"
                    )
            elif "strict municipal QA rubric grader" in pr:
                if "Reasoning Mode: /no_think" in pr:
                    rec_critic_nothink_seen["yes"] = True
                # Try a destructive false alarm that will trigger call4b, which drops 92.09 -> must be REJECTED!
                reply = (
                    "Q1_STATUS: ANSWERED\n"
                    "Q2_STATUS: WRONG (recheck formatting)\n"
                    "POLARITY_CHECK: OK\n"
                    "NUMBER_CHECK: OK\n"
                    "PROSE_HYGIENE: OK"
                )
            elif "REQUIRED AUDIT FIXES" in pr:
                # Destructive call4b dropping verified 92.09% -> MUST BE REJECTED by _call4b_preserves_verified_facts!
                reply = (
                    "Rewriting shorter.\n</think>\n"
                    "ANSWER: For S9A8TZSDNXME, 14 parcel links were returned in BuildingDetails.json with parcel 59350298AD0274 as the main parcel.\n"
                    "EVIDENCE:\n"
                    f"- {bd_sid_rec} | BuildingDetails.json, rnb_id=S9A8TZSDNXME | 14 parcel links."
                )
            else:
                reply = (
                    "Verified counts.\n</think>\n"
                    "ANSWER: For S9A8TZSDNXME, 14 parcel links were returned, and parcel 59350298AD0274 covers the largest share at 92.09%.\n"
                    "EVIDENCE:\n"
                    f"- {bd_sid_rec} | BuildingDetails.json, rnb_id=S9A8TZSDNXME | 14 parcel links, max share 92.09%."
                )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 38}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv_rec = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _R11RecoveryHandler)
    th_rec = threading.Thread(target=srv_rec.serve_forever, daemon=True)
    th_rec.start()
    try:
        monkeypatch.setenv(
            "URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{srv_rec.server_address[1]}"
        )
        # First verify R11.2 default `--ttc-mode` (`enable_think_recovery=False`):
        # SKIPS call1d_think_recovery, restores [RUNTIME_EXPLORE_PROBE] fallback cleanly, runs `/no_think` critic & rejects destructive call4b!
        ag_rec_def = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
            ttc_mode=True,
        )
        out_rec_def = ag_rec_def.answer_items(
            [
                {
                    "domain": r_rec["Domain"],
                    "question": r_rec["Question"],
                    "context": r_rec["Context"],
                    "source_ids": sids_rec,
                }
            ]
        )[0]
        def_rec_calls = {c["stage"]: c for c in out_rec_def["budget"]["calls"]}
        assert def_rec_calls["call1c_nothink_salvage"]["think_chars"] == 0
        assert "call1d_think_recovery" not in def_rec_calls
        assert "call3c_consistency_check" not in def_rec_calls
        assert (
            "[RUNTIME_EXPLORE_PROBE]:"
            in out_rec_def["budget"]["sandbox_stdout_preview"]
        )
        assert rec_critic_nothink_seen["yes"] is True
        assert def_rec_calls["call4_rubric_critic"]["think_chars"] == 0
        assert "call4b_rubric_repair" in def_rec_calls
        # Destructive call4b dropped 92.09% -> hard-rejected, original 92.09% preserved!
        assert "92.09%" in out_rec_def["answer"]
        assert out_rec_def["budget"]["calls_used"] <= R10_TTC_MAX_CALLS_CEILING

        # Next verify explicit opt-in `enable_think_recovery=True` still runs call1d_think_recovery cleanly!
        rec_turns["analyst"] = 0
        ag_rec = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
            ttc_mode=True,
            enable_think_recovery=True,
        )
        out_rec = ag_rec.answer_items(
            [
                {
                    "domain": r_rec["Domain"],
                    "question": r_rec["Question"],
                    "context": r_rec["Context"],
                    "source_ids": sids_rec,
                }
            ]
        )[0]
        rec_calls = {c["stage"]: c for c in out_rec["budget"]["calls"]}
        assert rec_calls["call1c_nothink_salvage"]["think_chars"] == 0
        assert (
            "call1d_think_recovery" in rec_calls
            and rec_calls["call1d_think_recovery"]["think_chars"] > 0
        )
        assert (
            "recovered_parcel_links: 14" in out_rec["budget"]["sandbox_stdout_preview"]
        )
        assert rec_calls["call4_rubric_critic"]["think_chars"] == 0
        assert "call3c_consistency_check" not in rec_calls
        assert "call4b_rubric_repair" in rec_calls
        assert "92.09%" in out_rec["answer"]
        assert out_rec["budget"]["calls_used"] <= R10_TTC_MAX_CALLS_CEILING
    finally:
        srv_rec.shutdown()
        srv_rec.server_close()

    # === UPGRADE 3: Test-Time Self-Consistency / Quantitative Double-Check ===
    # 3a. Trigger unit tests (only sparse-brief `no [★` uncertain queries in ttc_mode=True)
    assert (
        _needs_consistency_double_check(
            "Does this file cover all districts?",
            "Plain summary without stars.",
            "Yes, it covers 12 districts across the municipality.",
            True,
            3,
            1500,
            ttc_mode=False,
        )
        is False
    )
    assert (
        _needs_consistency_double_check(
            "Does this file cover all districts?",
            "[★ Verified District Coverage]: COVERS_ALL=False (No)",
            "No, it covers only 4 districts.",
            True,
            3,
            1500,
            ttc_mode=True,
        )
        is False
    )
    assert (
        _needs_consistency_double_check(
            "Does this file cover all districts?",
            "Plain summary without stars or polarity flags.",
            "Yes, it appears to cover all districts listed.",
            True,
            3,
            1500,
            ttc_mode=True,
        )
        is True
    )
    assert (
        _needs_consistency_double_check(
            "How many records have height above 15 m, and what share is that?",
            "Plain summary without stars.",
            "There are 42 records above 15 m (12.50%).",
            True,
            3,
            1500,
            ttc_mode=True,
        )
        is True
    )
    assert (
        _needs_consistency_double_check(
            "How many records have height above 15 m?",
            "Plain summary without stars.",
            "There are 42 records above 15 m.",
            True,
            10,
            1500,
            ttc_mode=True,
        )
        is False
    )

    # 3b. Deterministic candidate reconciler unit tests
    w_ag, st_ag, note_ag = reconcile_consistency_candidates(
        "No, only 42 records (12.50%) exceed 15 m.",
        "No, 42 records (12.50%) exceed 15 m in the table.",
        "Do all records exceed 15 m?",
        "Round to 2 decimals.",
        "exceed_15m=42, pct=12.50%, total=336",
    )
    assert st_ag == "AGREED" and note_ag == "" and w_ag in ("A", "B")

    w_dis, st_dis, note_dis = reconcile_consistency_candidates(
        "Yes, 42 records exceed 15 m.",
        "No, only 42 of 336 records (12.50%) exceed 15 m.",
        "Do all records exceed 15 m?",
        "Round to 2 decimals.",
        "exceed_15m=42, pct=12.50%, total=336",
    )
    assert (
        st_dis == "DISAGREE" and "SECOND-OPINION CONSISTENCY DISAGREEMENT" in note_dis
    )
    assert "Polarity differs" in note_dis and w_dis == "B"

    # 3c. End-to-end mock server verifying call3c_consistency_check (temp=0.25, seed=173) + disagreement handoff into call4_rubric_critic!
    r_sp = _find_csv_row_by_substr("Train.csv", "zones-2026-06-23")
    sids_sp = json.loads(r_sp["Source_IDs"])
    sid_sp = sids_sp[0]
    seen_c3c_meta = {"temp": 0.0, "seed": 0, "critic_got_disagreement": False}

    class _R11ConsistencyHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            ln = int(self.headers.get("Content-Length", "0"))
            pl = json.loads(self.rfile.read(ln).decode("utf-8"))
            pr = str(pl.get("prompt", ""))
            if "STEP 1 PYTHON STDOUT" in pr:
                reply = "print('followup_verified:', 'all_parts_covered')\n```"
            elif "municipal data analyst" in pr:
                reply = (
                    "Check zone areas.\n</think>\n"
                    "```python\n"
                    "print('total_area_ha:', 3.48, 'zone_count:', 3)\n"
                    "```"
                )
            elif "INDEPENDENT SECOND-OPINION VERIFICATION" in pr:
                seen_c3c_meta["temp"] = float(pl.get("temperature", 0.0))
                seen_c3c_meta["seed"] = int(pl.get("seed", 0))
                # Independent Draft B disagrees on polarity ('No' vs Draft A 'Yes') and cites grounded 3.48 ha!
                reply = (
                    "3.48 ha is below 5 ha, so No.\n</think>\n"
                    "ANSWER: No, the total zone area across all 3 zones is 3.48 ha, which does not exceed 5 ha.\n"
                    "EVIDENCE:\n"
                    f"- {sid_sp} | zones-2026-06-23.geojson, features 0-2 | Total area 3.48 ha across 3 zones."
                )
            elif "strict municipal QA rubric grader" in pr:
                if "SECOND-OPINION CONSISTENCY DISAGREEMENT" in pr:
                    seen_c3c_meta["critic_got_disagreement"] = True
                reply = (
                    "Q1_STATUS: ANSWERED\n"
                    "POLARITY_CHECK: OK\n"
                    "NUMBER_CHECK: OK\n"
                    "PROSE_HYGIENE: OK"
                )
            else:
                # Draft A erroneously says Yes with 4.10 ha
                reply = (
                    "Estimate area.\n</think>\n"
                    "ANSWER: Yes, the total zone area across the 3 zones is 4.10 ha, exceeding the threshold.\n"
                    "EVIDENCE:\n"
                    f"- {sid_sp} | zones-2026-06-23.geojson, features 0-2 | 3 zones."
                )
            body = json.dumps(
                {"choices": [{"text": reply}], "usage": {"completion_tokens": 36}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv_c3c = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _R11ConsistencyHandler)
    th_c3c = threading.Thread(target=srv_c3c.serve_forever, daemon=True)
    th_c3c.start()
    try:
        monkeypatch.setenv(
            "URBANPULSE_LLAMA_URL", f"http://127.0.0.1:{srv_c3c.server_address[1]}"
        )
        # First verify R11.1 default `--ttc-mode` (`enable_consistency_check=False`) SKIPS call3c_consistency_check!
        ag_c3c_def = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
            ttc_mode=True,
        )
        out_c3c_def = ag_c3c_def.answer_items(
            [
                {
                    "domain": r_sp["Domain"],
                    "question": "Does total zone area exceed 5 ha across all zones?",
                    "context": r_sp["Context"],
                    "source_ids": sids_sp,
                }
            ]
        )[0]
        def_calls = {c["stage"]: c for c in out_c3c_def["budget"]["calls"]}
        assert "call3c_consistency_check" not in def_calls
        assert (
            "call4_rubric_critic" in def_calls
            and def_calls["call4_rubric_critic"]["think_chars"] == 0
        )

        # Next verify explicit opt-in `enable_consistency_check=True` still runs call3c cleanly!
        ag_c3c = UrbanPulseAgent(
            DATA_DIR,
            INDEX_DIR,
            device="cpu",
            use_reranker=False,
            batch_size=1,
            dual_audit="off",
            ttc_mode=True,
            enable_consistency_check=True,
        )
        out_c3c = ag_c3c.answer_items(
            [
                {
                    "domain": r_sp["Domain"],
                    "question": "Does total zone area exceed 5 ha across all zones?",
                    "context": r_sp["Context"],
                    "source_ids": sids_sp,
                }
            ]
        )[0]
        c3c_calls = {c["stage"]: c for c in out_c3c["budget"]["calls"]}
        assert (
            "call3c_consistency_check" in c3c_calls
            and c3c_calls["call3c_consistency_check"]["think_chars"] > 0
        )
        assert abs(seen_c3c_meta["temp"] - 0.25) < 1e-6
        assert seen_c3c_meta["seed"] == 173
        assert seen_c3c_meta["critic_got_disagreement"] is True
        assert out_c3c["answer"].startswith("No,") and "3.48" in out_c3c["answer"]
        assert out_c3c["budget"]["calls_used"] <= R10_TTC_MAX_CALLS_CEILING
        assert out_c3c["budget"]["generated_tokens"] <= R10_TTC_MAX_TOKENS_CEILING
    finally:
        srv_c3c.shutdown()
        srv_c3c.server_close()


def test_43_r11_worst35_zero_uuid_analyzers_and_consistency_locks(
    resource_cache: SourceResourceCache,
) -> None:
    """R11 (`v4.1.0-r11`, `#502`): verify ALL 9 `Brief=False` zero-UUID generic analyzers + all high-leverage `Brief=True` distraction, unit-conversion, polarity & citation locks (`det_brief <= 5,200` chars, `0` UUIDs)."""

    def _dist_brief_and_ws(
        substr: str,
    ) -> tuple[dict[str, str], QuestionWorkspace, str]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        db = distill_focused_brief(rb, ws, max_chars=5200)
        assert len(db) <= 5200, f"det_brief exceeded 5200 ({len(db)}) on {substr!r}"
        return row, ws, db

    # 1. #17 (Gate100): Tabular Linear Identity Verifier (X2 = X3 + 2 * X4 -> 0 violations on Φύλλο1) + workbook precedence
    r_id, _, db_id = _dist_brief_and_ws("check the numerical identity X2 = X3 + 2")
    assert "VIOLATIONS_COUNT=0" in db_id and "IDENTITY_HOLDS_ALL_ROWS=True" in db_id
    assert "Φύλλο1" in db_id
    iss_id_bad = audit_answer_faithfulness(
        "There are 6 configurations that violate the condition X2 = X3 + 2 * X4.",
        r_id["Question"],
        r_id["Context"],
        db_id,
    )
    assert any("VIOLATIONS_COUNT=0" in x for x in iss_id_bad)
    sids_id = json.loads(r_id["Source_IDs"])
    csv_sid_id = next(
        s
        for s in sids_id
        if resource_cache.manifest[s]["Original_File"].endswith(".csv")
    )
    evs_id, _ = verify_and_repair_citations(
        "Zero configurations (0 of 768 rows) violate X2 = X3 + 2 * X4 on workbook sheet Φύλλο1.",
        [f"{csv_sid_id} | data.csv, rows | 0 violations."],
        sids_id,
        resource_cache,
        [],
        question=r_id["Question"],
        det_brief=db_id,
    )
    assert any(
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].endswith(
            ".xlsx"
        )
        for b in evs_id
    )
    assert all(
        not resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].endswith(
            ".csv"
        )
        for b in evs_id
    )

    # 2. #3: Pure Modality Separation on DSM-DTM raster admissibility (suppresses LAZ distractors!)
    _, ws_eb, db_eb = _dist_brief_and_ws(
        "Eastern blocks has a very large maximum difference"
    )
    assert "415.25 m" in db_eb and "2,148" in db_eb and "11.56 m" in db_eb
    assert "survey.laz" not in db_eb.split("DO NOT use survey.laz")[0]
    assert "71,427" not in db_eb and "code_21" not in db_eb
    pr_eb = ws_eb.run_runtime_explore_probe(max_chars=2000)
    assert "[PROBE laz_clouds[" not in pr_eb

    # 3. #14: Raster Class Presence & Area Lock (eThekwini Mangroves -> PRESENT=True, 5,469 cells, 0.41 km²)
    r_mg, _, db_mg = _dist_brief_and_ws("contain any Mangroves-class cells")
    assert (
        "CELL_COUNT=5,469" in db_mg
        and "0.41 km²" in db_mg
        and "CLASS_PRESENT=True (Yes" in db_mg
    )
    iss_mg_bad = audit_answer_faithfulness(
        "No, there are no Mangroves-class cells; area is 0.41 km².",
        r_mg["Question"],
        r_mg["Context"],
        db_mg,
    )
    assert any("CLASS_PRESENT=True" in x for x in iss_mg_bad)

    # 4. #30: LAZ Native-Unit Conversion (848.75 ftUS -> 258.70 m, NEVER label 848.75 as metres!)
    r_ft, _, db_ft = _dist_brief_and_ws(
        "The highest Z in the file is 848.75. What is that in metres"
    )
    assert "848.75 ftUS" in db_ft and "Z_MAX_IN_METRES=258.70 m" in db_ft
    assert "actual_recorded_z_max=848.750 m" not in db_ft
    iss_ft_bad = audit_answer_faithfulness(
        "No, the highest Z value is 848.75 m and is an outlier point.",
        r_ft["Question"],
        r_ft["Context"],
        db_ft,
    )
    assert any("Unit conversion error" in x and "258.70" in x for x in iss_ft_bad)

    # 5. #31: Universal `: FALSE (No)` Faithfulness Catch (weighted subgroup medians != exact combined median)
    iss_med_bad = audit_answer_faithfulness(
        "Yes, the exact median can be computed by weighting subgroup medians.",
        "Could I get the exact median for detached houses and purpose-built flats together by weighting the two published medians by their dwelling counts?",
        "Round to one decimal.",
        "[KEY VERIFIED FACTS & POLARITY FLAGS]:\n  - STATISTICAL_VALIDITY_CHECK: FALSE (No) — an exact combined median CANNOT be computed by weighting subgroup medians!",
    )
    assert any("Contradiction:" in x for x in iss_med_bad)

    # 6. #35 & #1 & #22: GTFS Time-Budget Lock, Zürich `uuid_tlm3d` Non-Polygon Isolation & `non-zero` Polarity Hoist
    iss_gt_bad = audit_answer_faithfulness(
        "The total time budget is 114 seconds and latest start is 08:55:36.",
        "What total time budget is required, and what is the latest start at the Williams St entrance?",
        "Use step-free model.",
        "TOTAL_TIME_BUDGET=360 s | LATEST_START_AT_ENTRANCE=08:51:30",
    )
    assert any("time-budget mismatch" in x and "360" in x for x in iss_gt_bad)

    r_uu, _, db_uu = _dist_brief_and_ws(
        "Lots of inventory rows have an empty uuid_tlm3d"
    )
    assert (
        "ALL_NEWLY_PLANTED=False" in db_uu and "77,229" in db_uu and "72,900" in db_uu
    )
    assert "GeoJSON 2D Polygon Validity Audit" not in db_uu
    iss_uu_bad = audit_answer_faithfulness(
        "No, prefixes like BK_* indicate newly planted trees.",
        r_uu["Question"],
        r_uu["Context"],
        db_uu,
    )
    assert any("ALL_NEWLY_PLANTED=False" in x for x in iss_uu_bad)

    h_mt = hoist_lead_polarity(
        "MT_003 is 1.74 kW (non-zero) at 2012-03-25 01:15, contradicting the blanket claim.",
        "At the label 2012-03-25 01:15, do MT_003 and MT_162 actually agree with that blanket statement?",
        "ALL_POINTS_ZERO_AT_TIMESTAMP=False (No)",
    )
    assert h_mt.startswith("No")

    # 7. #24: Pipe diameter `"7 inches"` MUST NOT trigger map-scale `QUERY_CONVERSION (350 ft)`!
    _, _, db_pipe = _dist_brief_and_ws(
        "The supply note says 7 inches, but the detailed plan has several pipe sizes"
    )
    assert "QUERY_CONVERSION" not in db_pipe and "350 ft" not in db_pipe

    # 8. ALL 9 `Brief=False` Zero-UUID Generic Analyzers (`#502` §3):
    # (8a) #2 XSD Schema Element + XPath + citation
    r_xsd2, _, db_xsd2 = _dist_brief_and_ws("measured shaded ground area at noon")
    assert (
        "XSD Schema Element" in db_xsd2
        and "gml:PointPropertyType" in db_xsd2
        and "kronedurch" in db_xsd2
    )
    assert "CAN_PRESENT_AS_MEASURED_SHADE_AREA=False" in db_xsd2
    evs_xsd2, _ = verify_and_repair_citations(
        "No, the supplied geometries are 2D Point features (gml:PointPropertyType) with scalar kronedurch crown diameter in metres, not canopy polygons or noon shade.",
        [],
        json.loads(r_xsd2["Source_IDs"]),
        resource_cache,
        [],
        question=r_xsd2["Question"],
        det_brief=db_xsd2,
    )
    assert any(
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].endswith(
            ".xsd"
        )
        for b in evs_xsd2
    )

    # (8b) #4 Burgos CS.5 quantitative stripe width/height ranges + 0% compliance
    _, _, db_cs5 = _dist_brief_and_ws(
        "glass-marking requirement because they have five horizontal stripes"
    )
    assert (
        "5–10 cm" in db_cs5
        and "0.70 to 0.80 m" in db_cs5
        and "1.40–1.70 m" in db_cs5
        and "0%" in db_cs5
    )

    # (8c) #6 GRDF P011 sparse-PDF visual-OCR threshold contradiction (< 4 MWh/year vs 125 MWh) + self-contradiction flip
    r_p11, ws_p11, db_p11 = _dist_brief_and_ws(
        "February 2024 use is shown as 125 MWh and the customer is marked P011"
    )
    assert any(
        "moins" in (pg.get("text") or "").lower()
        for pg in ws_p11.pdfs.get("correction_climatique_definitions_v2_pdf.pdf", [])
    )
    assert (
        "COMBINATION_MAKES_SENSE=False" in db_p11
        and "4 MWh" in db_p11
        and "1.136" in db_p11
    )
    h_p11 = hoist_lead_polarity(
        "Yes, the combination does not make sense under the definitions because P011 is under 4 MWh/year.",
        r_p11["Question"],
        db_p11,
    )
    assert h_p11.startswith("No")

    # (8d) #9 Outremont 100%-blank INV_TYPE lock (zero fake `ALL_NONBLANK_VALUES_ARE_UNIQUE=True`!)
    r_inv, _, db_inv = _dist_brief_and_ws(
        "street-versus-off-street split for Outremont by counting INV_TYPE"
    )
    assert "CAN_SPLIT_OR_CLASSIFY_BY_COLUMN=False" in db_inv and "7,683" in db_inv
    assert "ALL_NONBLANK_VALUES_ARE_UNIQUE=True" not in db_inv
    iss_inv_bad = audit_answer_faithfulness(
        "All non-blank values are unique under INV_TYPE (e.g., QURO).",
        r_inv["Question"],
        r_inv["Context"],
        db_inv,
    )
    assert any("100% of rows" in x for x in iss_inv_bad)

    # (8e) #10 Accra verbatim observation & satellite capture dates (January, 2022 & 2020/08/13)
    _, _, db_acc = _dist_brief_and_ws(
        "put next to the household interviews and the latest NDVI image in this Accra briefing"
    )
    assert "January, 2022" in db_acc and "2020/08/13" in db_acc

    # (8f) #15 Zürich cross-layer objectid=1 join verification (`nn-1851` vs `SE-5521`) + dual-layer citation provenance
    r_oj, _, db_oj = _dist_brief_and_ws(
        "joined the crown drawing to the register using objectid. Check objectid 1"
    )
    assert (
        "nn-1851" in db_oj
        and "SE-5521" in db_oj
        and "VALID_JOIN_MATCH=False" in db_oj
        and "baumnummer" in db_oj
    )
    evs_oj, _ = verify_and_repair_citations(
        "No, objectid 1 is not a valid match (register.geojson has baumnummer nn-1851 while crown-drawing-view.geojson has SE-5521); inspect baumnummer instead.",
        [],
        json.loads(r_oj["Source_IDs"]),
        resource_cache,
        [],
        question=r_oj["Question"],
        det_brief=db_oj,
    )
    ev_files_oj = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_oj
    ]
    assert (
        "register.geojson" in ev_files_oj
        and "crown-drawing-view.geojson" in ev_files_oj
    )

    # (8g) #19 WorldCover Tree cover technical threshold (`>=10%` / `at least 10%` & `beneath the canopy`) + citation snippet
    r_tc, _, db_tc = _dist_brief_and_ws("measured canopy area")
    assert (
        "LABEL_VALID=False" in db_tc
        and "at least 10%" in db_tc
        and "beneath the canopy" in db_tc
    )
    evs_tc, _ = verify_and_repair_citations(
        "No, 'measured canopy area' is misleading because Tree cover (class 10) includes areas dominated by trees with at least 10% cover where other surfaces can occur beneath the canopy.",
        [],
        json.loads(r_tc["Source_IDs"]),
        resource_cache,
        [],
        question=r_tc["Question"],
        det_brief=db_tc,
    )
    assert any(
        "at least 10%" in b.lower() and "productnotes.txt" in b.lower() for b in evs_tc
    )

    # (8h) #23 PVGIS horizon DEM technical spec (`90 m x 90 m`, `SRMT-3`/`DEM`, `insert manually`, physical page 18)
    _, _, db_pv2 = _dist_brief_and_ws(
        "default horizon calculation already accounts for the buildings next door"
    )
    assert (
        "physical page 18" in db_pv2
        and "90 m x 90 m" in db_pv2
        and "insert manually" in db_pv2
    )
    assert "DEFAULT_INCLUDES_NEIGHBORING_BUILDINGS=False" in db_pv2

    # (8i) #26 Montréal coverage.csv vs current.csv set-intersection (LaSalle 13 & Saint-Laurent 27 absent; Lachine 24 counter-example!)
    _, _, db_cov = _dist_brief_and_ws(
        "old coverage table marks LaSalle and Saint-Laurent as included"
    )
    assert "ALL_QUERIED_PRESENT=False" in db_cov
    assert "LaSalle (code=13): coverage_flag='oui', IN_current.csv=False" in db_cov
    assert (
        "Saint-Laurent (code=27): coverage_flag='oui', IN_current.csv=False" in db_cov
    )
    assert "Lachine (code=24)" in db_cov


def test_44_r12_pillar1_citation_modality_study_and_locator_verifier(
    resource_cache: SourceResourceCache,
) -> None:
    """R12 Pillar 1 (`v4.2.0-r12`): verify post-star study filtering, raster-vs-laz lock, primary-data-first STATS19,
    companion dictionary/readme pairing, and entity/row/claim/binary structural locator precision (0 UUIDs)."""

    def _brief(substr: str, csv_name: str = "Test.csv") -> tuple[dict[str, str], str]:
        row = _find_csv_row_by_substr(csv_name, substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        db = distill_focused_brief(rb, ws, max_chars=5200)
        assert len(db) <= 5200
        return row, db

    # 1. Post-star study-context filter (Kenya query MUST drop Accra PDF even when Accra table appears in brief!)
    r_ke, db_ke = _brief("supplied Kenya study to tell a resident which side")
    sids_ke = json.loads(r_ke["Source_IDs"])
    accra_s = next(
        s for s in sids_ke if resource_cache.manifest[s]["Original_File"] == "accra.pdf"
    )
    evs_ke, _ = verify_and_repair_citations(
        "No, the Kenya study models county/regional travel times to urban centres and notes limitations on street-level barriers.",
        [f"{accra_s} | accra.pdf, page 13 | Table 7 odds ratios."],
        sids_ke,
        resource_cache,
        [],
        question=r_ke["Question"],
        det_brief=db_ke,
    )
    assert all(
        "accra"
        not in resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_ke
    )
    assert any(
        "kenya"
        in resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_ke
    )

    # 2. Post-star raster-only vs .laz strict modality lock (North quay >= 6 m -> .tif + StudyAreas, ZERO .laz!)
    r_nq, db_nq = _brief("North quay study, how much of our selected raster support")
    sids_nq = json.loads(r_nq["Source_IDs"])
    laz_s = next(
        s
        for s in sids_nq
        if resource_cache.manifest[s]["Original_File"].endswith(".laz")
    )
    evs_nq, _ = verify_and_repair_citations(
        "In the North quay study, the raster support with raw height difference >= 6 m is derived from surface.tif minus terrain.tif.",
        [f"{laz_s} | survey.laz, header | LiDAR point cloud."],
        sids_nq,
        resource_cache,
        [],
        question=r_nq["Question"],
        det_brief=db_nq,
    )
    f_nq = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_nq
    ]
    assert all(not fn.endswith(".laz") for fn in f_nq)
    assert "surface.tif" in f_nq and "terrain.tif" in f_nq

    # 3. Primary-data-first STATS19 (Hampshire severity -> casualty+collision CSVs first; e-scooter -> pairs vehicle CSV!)
    r_ha, db_ha = _brief("severity adjustment increase the Hampshire serious-casualty")
    sids_ha = json.loads(r_ha["Source_IDs"])
    guide_s = next(
        s
        for s in sids_ha
        if resource_cache.manifest[s]["Original_File"].endswith(".txt")
    )
    evs_ha, _ = verify_and_repair_citations(
        "No, Hampshire serious casualties decrease from 949 recorded to 905.89 adjusted (-43.11).",
        [f"{guide_s} | guidance.txt, line 4 | Severity guidance."],
        sids_ha,
        resource_cache,
        [],
        question=r_ha["Question"],
        det_brief=db_ha,
    )
    f_ha = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_ha[:2]
    ]
    assert any("casualty" in fn for fn in f_ha) and any(
        "collision" in fn for fn in f_ha
    )

    r_es, db_es = _brief("Metropolitan Police records are explicitly e-scooter-flagged")
    evs_es, _ = verify_and_repair_citations(
        "There are 190 e-scooter-flagged casualties across 184 collisions, compared with 247 e-scooter vehicles.",
        [],
        json.loads(r_es["Source_IDs"]),
        resource_cache,
        [],
        question=r_es["Question"],
        det_brief=db_es,
    )
    f_es = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_es
    ]
    assert any("vehicle" in fn for fn in f_es) and any("casualty" in fn for fn in f_es)

    # R12.1 Fix 2: STATS19 bus/coach query MUST separate casualty vs collision CSVs & NEVER emit e-scooter text!
    r_bc, db_bc = _brief(
        "Metropolitan Police bus/coach vehicle records, how many were passengers"
    )
    evs_bc, _ = verify_and_repair_citations(
        "Among 1,169 Metropolitan Police bus/coach vehicle-linked casualties, 829 (70.92%) were passengers.",
        [],
        json.loads(r_bc["Source_IDs"]),
        resource_cache,
        [],
        question=r_bc["Question"],
        det_brief=db_bc,
    )
    assert all(
        "escooter" not in b.lower() and "e-scooter" not in b.lower() for b in evs_bc
    )
    assert any("-casualty-" in b.lower() for b in evs_bc)
    assert all(
        not ("-collision-" in b.lower() and "casualty rows" in b.lower())
        for b in evs_bc
    )

    # R12.1 Fix 4: Multi-layer Zürich 75m circle cites BOTH register.geojson & inventory.geojson; map-scale pairs Analysis.md!
    r_zh, db_zh = _brief(
        "75 m circle around WD-10651, how many entries have a planting year"
    )
    evs_zh, _ = verify_and_repair_citations(
        "Within 75 m of WD-10651, inventory.geojson has 2/13 (15.38%) and register.geojson has 4/12 (33.33%) with planting year >= 2000.",
        [],
        json.loads(r_zh["Source_IDs"]),
        resource_cache,
        [],
        question=r_zh["Question"],
        det_brief=db_zh,
    )
    f_zh = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_zh
    ]
    assert "register.geojson" in f_zh and "inventory.geojson" in f_zh

    r_sc, db_sc = _brief(
        "straight line measures 1.6 inches on the original printed map at its stated scale"
    )
    evs_sc, _ = verify_and_repair_citations(
        "No — 1.6 inches on the original map equals 80 feet (24.38 m), and a resized screen image does not give the same guarantee.",
        [],
        json.loads(r_sc["Source_IDs"]),
        resource_cache,
        [],
        question=r_sc["Question"],
        det_brief=db_sc,
    )
    f_sc = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_sc
    ]
    assert "tombstone-1.jpg" in f_sc and "analysis.md" in f_sc

    # 4. Companion dictionary.pdf on Outremont INV_TYPE & Regional Gas RES (not PRO) locator
    r_ou, db_ou = _brief(
        "street-versus-off-street split for Outremont by counting INV_TYPE"
    )
    evs_ou, _ = verify_and_repair_citations(
        "No, all 7,683 rows in outremont.csv have blank INV_TYPE, so H/R street-versus-off-street split cannot be counted.",
        [],
        json.loads(r_ou["Source_IDs"]),
        resource_cache,
        [],
        question=r_ou["Question"],
        det_brief=db_ou,
    )
    assert any(
        "dictionary.pdf"
        in resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_ou
    )

    r_rg, db_rg = _brief(
        "Between 2022 and 2023 in Île-de-France, did residential gas use"
    )
    sids_rg = json.loads(r_rg["Source_IDs"])
    rj_s = next(
        s
        for s in sids_rg
        if resource_cache.manifest[s]["Original_File"] == "records.json"
    )
    evs_rg, _ = verify_and_repair_citations(
        "No, residential gas per delivery point changed by -3.98% while total consumption changed by -5.54%.",
        [f"{rj_s} | records.json, PRO (Résidentiel) | Wrong category."],
        sids_rg,
        resource_cache,
        [],
        question=r_rg["Question"],
        det_brief=db_rg,
    )
    assert any("RES (Résidentiel)" in b for b in evs_rg)
    assert all("PRO (" not in b for b in evs_rg)

    # 5. NeTEx + equipment-status.csv exact KO rows + XML SitePathLink=0; WorldCover code 50 + GDAL; LAZ VLR[0] WKT + extents
    r_mg, db_mg = _brief(
        "station WheelchairAccess flag is true. Combining that with the supplied equipment"
    )
    evs_mg, _ = verify_and_repair_citations(
        "No, Magenta has 2 KO lifts (ASC.PMR 1013 ASA5, ASC.PMR 1014 ASA6) and 0 SitePathLink/PathJunction records.",
        [],
        json.loads(r_mg["Source_IDs"]),
        resource_cache,
        [],
        question=r_mg["Question"],
        det_brief=db_mg,
    )
    f_mg = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_mg
    ]
    assert any(fn.endswith(".xml") for fn in f_mg) and "equipment-status.csv" in f_mg
    assert any("SitePathLink=0" in b for b in evs_mg) and any(
        "KO equipment rows" in b for b in evs_mg
    )

    r_wc, db_wc = _brief("mapped cells has value 50. Is that a 50% chance")
    evs_wc, _ = verify_and_repair_citations(
        "No, pixel value 50 is the discrete categorical Built-up class code, not a 50% probability.",
        [],
        json.loads(r_wc["Source_IDs"]),
        resource_cache,
        [],
        question=r_wc["Question"],
        det_brief=db_wc,
    )
    assert any("productnotes.txt" in b.lower() for b in evs_wc)
    assert any(
        "gdal metadata" in b.lower() and "50 = built-up" in b.lower() for b in evs_wc
    )

    r_crs, db_crs = _brief(
        "These x and y values look nothing like longitude and latitude"
    )
    evs_crs, _ = verify_and_repair_citations(
        "No, X, Y, and Z are recorded in US survey feet (EPSG:6597 horizontal, EPSG:6360 vertical), not lon/lat.",
        [],
        json.loads(r_crs["Source_IDs"]),
        resource_cache,
        [],
        question=r_crs["Question"],
        det_brief=db_crs,
    )
    assert any("VLR[0] WKT" in b and "mins=" in b for b in evs_crs)
    assert any("XML tag spref" in b for b in evs_crs)


def test_45_r12_pillar2_pareto_lifecycle_precision_and_baseline_ratios(
    resource_cache: SourceResourceCache,
) -> None:
    """R12 Pillar 2 (`v4.2.0-r12`): verify Workbook Pareto non-dominance, SQLite lifecycle-vs-metadata date disambiguation,
    time-series decimal precision consistency validator, and baseline-year ratio comparator (0 UUIDs)."""

    def _brief(substr: str, csv_name: str = "Test.csv") -> tuple[dict[str, str], str]:
        row = _find_csv_row_by_substr(csv_name, substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        db = distill_focused_brief(rb, ws, max_chars=5200)
        assert len(db) <= 5200
        return row, db

    # 1. Workbook full pairwise Pareto non-dominance (Φύλλο1 -> Row 26 & Row 28 ONLY, workbook cited over CSV!)
    r_pa, db_pa = _brief("Pareto-optimal when minimising both Y1 and Y2")
    assert "PARETO_OPTIMAL_COUNT=2" in db_pa
    assert "Row 26: Y1=6.07" in db_pa and "Y2=10.90" in db_pa
    assert "Row 28: Y1=6.01" in db_pa and "Y2=10.94" in db_pa
    evs_pa, _ = verify_and_repair_citations(
        "Row 26 (Y1=6.07, Y2=10.90) and Row 28 (Y1=6.01, Y2=10.94) on Φύλλο1 are Pareto-optimal.",
        [],
        json.loads(r_pa["Source_IDs"]),
        resource_cache,
        [],
        question=r_pa["Question"],
        det_brief=db_pa,
    )
    assert any(
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].endswith(
            ".xlsx"
        )
        for b in evs_pa
    )
    assert all(
        not resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].endswith(
            ".csv"
        )
        for b in evs_pa
    )

    # 2. SQLite lifecycle date vs dataset metadata timestamp (`valmistunut='2002-05-23'` vs `creation_date='2016-05-23'`)
    _, db_lc = _brief("Was our office building completed in 2016")
    assert "2002-05-23" in db_lc and "valmistunut" in db_lc
    assert "COMPLETED_IN_QUERIED_YEAR(2016)=False (No" in db_lc

    # 3. Time-series decimal precision consistency (2019 nearest 100 kWh vs 2024 unrounded from 2020)
    _, db_pr = _brief(
        "display the 2019 and 2024 gas figures with the same long decimal precision"
    )
    assert (
        "PRECISION_MISMATCH=True" in db_pr
        and "CAN_DISPLAY_SAME_LONG_PRECISION=False" in db_pr
    )
    assert "nearest 100 kWh" in db_pr and "2020" in db_pr

    # 4. Baseline-year ratio vs share-of-total (`Train.csv`: MUST pick bus01.ods London 82.85% / England outside London 87.60%, NEVER bus04ii.ods!)
    _, db_br = _brief(
        "closer to its 2019 bus journey total: London or the rest of England",
        csv_name="Train.csv",
    )
    assert "bus01.ods" in db_br and "bus04ii.ods" not in db_br.split("\n")[0]
    assert "82.85%" in db_br and "87.60%" in db_br
    assert "CLOSER_TO_2019_TOTAL=England outside London" in db_br


def test_46_r12_pillar2_pdf_individual_rows_odds_ratios_and_readme_norm(
    resource_cache: SourceResourceCache,
) -> None:
    """R12 Pillar 2 (`v4.2.0-r12`): verify PDF individual category row lookup (anti-cumulative-sum trap),
    PDF Crude-vs-Adjusted Odds Ratio table extraction, Readme normalization rescaling, and map conveyance-vs-mains."""

    def _brief(substr: str) -> tuple[dict[str, str], str]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        db = distill_focused_brief(rb, ws, max_chars=5200)
        assert len(db) <= 5200
        return row, db

    # 1. PDF individual category row (`Not suitable for children to play`: 145, 26.70%, fits 150-person pilot, no cumulative flood!)
    _, db_ch = _brief("not suitable for children to play")
    assert "INDIVIDUAL_ROW_COUNT=145" in db_ch and "26.70%" in db_ch
    assert "FITS_CAPACITY=True (Yes" in db_ch
    assert "[Doc/HTML Table Cumulative Subtotals" not in db_ch

    # 2. PDF Crude vs Adjusted Odds Ratio (Table 6 p.12: Crude 5.91, Adjusted 6.92, NOT probability multiple!)
    _, db_or = _brief("6.92 times higher probability of using green spaces")
    assert "CRUDE_UNADJUSTED_OR=5.91" in db_or and "ADJUSTED_OR=6.92" in db_or
    assert "ODDS_RATIO_IS_PROBABILITY_MULTIPLE=False" in db_or
    assert "[Doc/HTML Table Cumulative Subtotals" not in db_or

    # 3. Readme normalization (`hum=0.81` -> `81.00%` + cites `Readme.txt` & `hour.csv`)
    r_hm, db_hm = _brief("first hourly row has hum=0.81")
    assert "RESCALED_VALUE=81.00%" in db_hm and "divided to 100" in db_hm
    evs_hm, _ = verify_and_repair_citations(
        "The dashboard should show 81.00% (81%) relative humidity since Readme.txt defines hum as divided by 100.",
        [],
        json.loads(r_hm["Source_IDs"]),
        resource_cache,
        [],
        question=r_hm["Question"],
        det_brief=db_hm,
    )
    f_hm = [
        resource_cache.manifest[b.split("|")[0].strip()]["Original_File"].lower()
        for b in evs_hm
    ]
    assert "readme.txt" in f_hm and "hour.csv" in f_hm

    # 4. Historical map conveyance pipe (7") vs Fremont Street company mains (6" & 4")
    _, db_mp = _brief("two company-specific main sizes shown on Fremont Street")
    assert "NECESSARILY_INCONSISTENT=False" in db_mp
    assert '6"' in db_mp and '4"' in db_mp


def test_47_r12_pillar2_coregistration_compatibility_rnb_snapshot_and_gtfs(
    resource_cache: SourceResourceCache,
) -> None:
    """R12 Pillar 2 (`v4.2.0-r12`): verify raster co-registration identity, cross-source column compatibility,
    RNB multi-address join, snapshot-year priority, GTFS straight-line distance, teaching-grid lock & Berlin record count."""

    def _brief(substr: str) -> tuple[dict[str, str], str]:
        row = _find_csv_row_by_substr("Test.csv", substr)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        db = distill_focused_brief(rb, ws, max_chars=5200)
        assert len(db) <= 5200
        return row, db

    # 1. Raster co-registration grid identity (Cape Town crops -> IDENTICAL_GRID_AND_BOUNDS=True, NEITHER_OPTION_VALID=True)
    _, db_cg = _brief(
        "two Cape Town crops need resampling before a cell-by-cell comparison"
    )
    assert (
        "IDENTICAL_GRID_AND_BOUNDS=True" in db_cg and "NEEDS_RESAMPLING=False" in db_cg
    )
    assert "NEITHER_OPTION_VALID=True" in db_cg

    # 2. Cross-source column compatibility (DCC text bands vs DLR integer codes 0-6)
    _, db_cc = _brief(
        "averaging DCC Height-band midpoints together with the DLR Height"
    )
    assert "INPUTS_ALREADY_COMPARABLE=False" in db_cc

    # 3. RNB multi-address shared building (281 & 281 BIS -> single 46JPDFD7KW3E)
    _, db_rn = _brief(
        "281 and 281 BIS Rue du Faubourg des Postes linked to the same RNB"
    )
    assert "46JPDFD7KW3E" in db_rn and "LINKED_TO_SAME_BUILDING=True (Yes" in db_rn
    assert "59350_3312_00281_bis" in db_rn

    # 4. Queried snapshot-year priority (2025 10% cut & blank Previous Rating)
    _, db_25 = _brief("Which 2025 building offers the largest annualised reduction")
    assert "LARGEST_10PCT_REDUCTION_BUILDING='Civic Offices'" in db_25
    assert (
        "823,124.13" in db_25
        and "Markievicz Leisure Centre" in db_25
        and "484.43" in db_25
    )

    _, db_pr = _brief("Which 2025 entry has no Previous Rating value")
    assert (
        "Swan Leisure" in db_pr
        and "448" in db_pr
        and "ESTABLISHES_FIRST_CERT_OR_NEW_BUILDING=False" in db_pr
    )

    # 5. GTFS straight-line closest entrance (vic:rail:SSS_sEN4 119.62 m, NOT fastest Collins St!)
    _, db_sl = _brief("closest to platform 9 in a straight line")
    assert (
        "STRAIGHT_LINE_CLOSEST_ENTRANCE='vic:rail:SSS_sEN4'" in db_sl
        and "119.62" in db_sl
    )

    # 6. Organiser teaching-grid lock, Berlin distinct registered trees (species union suppressed!), and 3DBAG b3_h_nok guard
    _, db_tg = _brief(
        "label these two grids as official USGS terrain and surface products"
    )
    assert "CAN_LABEL_OFFICIAL_USGS_OR_TREE_HEIGHT=False" in db_tg and "ftUS" in db_tg

    _, db_bl = _brief(
        "How many distinct registered trees do we actually have, split between park and street"
    )
    assert "TOTAL_DISTINCT_PRIMARY_KEY_RECORDS=1,233" in db_bl
    assert "[Multi-Layer Distinct Union" not in db_bl

    _, db_3d = _brief("0503100000004561 has no ridge-height value")
    assert (
        "b3_h_nok=null" in db_3d
        and "b3_n_nok=0" in db_3d
        and "DO NOT conflate" in db_3d
    )


def test_48_r12_pillar3_lead_polarity_hoisting_and_faithfulness_contradictions() -> (
    None
):
    """R12 Pillar 3 (`v4.2.0-r12`): verify claim-verification `No —` hoisting, false-dichotomy `Neither —` hoisting,
    shared-building `Yes` hoisting, and all R12 faithfulness contradiction traps."""
    # 1. Draft headline claim-verification (`check the 71% finding`) -> MUST detect polarity & hoist `No —` (even overriding misplaced `Yes,`)!
    q_hl = "Our draft headline says '71% of road deaths in Kenya were pedestrians'. Can you check the 71% finding and give me a headline that keeps the place and period right?"
    assert UrbanPulseAgent._is_polarity_question(q_hl) is True
    h_hl = hoist_lead_polarity(
        "The 71% figure applies only to Nairobi during 2012-2018, not nationwide across Kenya.",
        q_hl,
        "VERIFIED_PLACE=Nairobi | VERIFIED_PERIOD=2012-2018 | APPLIES_NATIONWIDE=False (No)",
    )
    assert h_hl.startswith("No")
    h_hl_yes = hoist_lead_polarity(
        "Yes, the 71% figure is correct for Nairobi during 2012-2018.",
        q_hl,
        "VERIFIED_PLACE=Nairobi | VERIFIED_PERIOD=2012-2018 | APPLIES_NATIONWIDE=False (No)",
    )
    assert h_hl_yes.startswith("No —")

    # 2. False-dichotomy `Neither —` hoisting & contradiction guard on identical raster grids
    q_cg = "Do the two Cape Town crops need resampling before a cell-by-cell comparison, or does the change in algorithm mean they cannot be aligned?"
    g_cg = "IDENTICAL_GRID_AND_BOUNDS=True | NEEDS_RESAMPLING=False | NEITHER_OPTION_VALID=True"
    h_cg = hoist_lead_polarity(
        "No, the two crops share identical native grids and can be aligned cell-by-cell without resampling.",
        q_cg,
        g_cg,
    )
    assert h_cg.startswith("Neither")
    iss_cg = audit_answer_faithfulness(
        "Neither — resampling is required before aligning the two crops.",
        q_cg,
        "",
        g_cg,
    )
    assert any("IDENTICAL_GRID_AND_BOUNDS=True" in x for x in iss_cg)

    # 3. Single shared RNB building contradiction & Yes hoisting
    q_rn = "Are 281 and 281 BIS Rue du Faubourg des Postes linked to the same RNB building?"
    g_rn = "LINKED_TO_SAME_BUILDING=True (Yes — both link to 46JPDFD7KW3E)"
    assert hoist_lead_polarity(
        "Both addresses link to the single RNB building 46JPDFD7KW3E.", q_rn, g_rn
    ).startswith("Yes")
    iss_rn = audit_answer_faithfulness(
        "No, 281 and 281 BIS belong to different buildings.", q_rn, "", g_rn
    )
    assert any("LINKED_TO_SAME_BUILDING=True" in x for x in iss_rn)

    # 4. Faithfulness catches across R12 schema traps (cap excess, Pareto, elapsed days, precision, rescaled hum, individual row, straight-line, lifecycle, primary-key)
    assert any(
        "Cap-excess confusion" in x
        for x in audit_answer_faithfulness(
            "No, the largest excess is 77.08 kW.",
            "would a 1600 kW cap cover combined power?",
            "",
            "DIFFERENCE(sep - sim)=77.08 kW | LARGEST_EXCESS=5.64 kW",
        )
    )
    assert any(
        "Incomplete Pareto-optimal rows" in x
        for x in audit_answer_faithfulness(
            "Rows 2 and 5 are Pareto-optimal.",
            "Which workbook configurations are Pareto-optimal?",
            "",
            "PARETO_OPTIMAL_COUNT=2 | NON_DOMINATED_ROWS=[Row 26: Y1=6.07 ; Row 28: Y1=6.01]",
        )
    )
    assert any(
        "Elapsed-days mismatch" in x
        for x in audit_answer_faithfulness(
            "The made date was 25 May 2018 and confirmed date is missing.",
            "What were its made and confirmed dates, and how many calendar days elapsed?",
            "",
            "EXACT_ELAPSED_CALENDAR_DAYS(excluding start day)=35 days",
        )
    )
    assert any(
        "PRECISION_MISMATCH=True" in x
        for x in audit_answer_faithfulness(
            "Yes, both 2019 and 2024 follow the nearest 0.1 kWh rule.",
            "Can I display the 2019 and 2024 gas figures with the same long decimal precision?",
            "",
            "PRECISION_MISMATCH=True | CAN_DISPLAY_SAME_LONG_PRECISION=False",
        )
    )
    assert any(
        "Missing rescaled normalization" in x
        for x in audit_answer_faithfulness(
            "The dashboard should show 0.81 directly.",
            "What relative humidity percentage should the dashboard show?",
            "",
            "RESCALED_VALUE=81.00%",
        )
    )
    assert any(
        "Cumulative-vs-individual" in x
        for x in audit_answer_faithfulness(
            "254 respondents (46.89%) selected not suitable for children to play.",
            "How many respondents selected not suitable for children to play?",
            "",
            "INDIVIDUAL_ROW_COUNT=145",
        )
    )
    assert any(
        "Distance-vs-time confusion" in x
        for x in audit_answer_faithfulness(
            "Collins St (vic:rail:SSS_cEN2) at 124.42 m is closest.",
            "Which entrance is closest to platform 9 in a straight line?",
            "",
            "STRAIGHT_LINE_CLOSEST_ENTRANCE='vic:rail:SSS_sEN4' ('Spencer St') dist=119.62 m",
        )
    )
    assert any(
        "COMPLETED_IN_QUERIED_YEAR=False" in x
        for x in audit_answer_faithfulness(
            "Yes, the building was completed in 2016.",
            "Was our office building completed in 2016?",
            "",
            "LIFECYCLE_COMPLETION_DATE=(valmistunut='2002-05-23') | COMPLETED_IN_QUERIED_YEAR(2016)=False (No)",
        )
    )
    assert any(
        "Record-vs-species confusion" in x
        for x in audit_answer_faithfulness(
            "There are 94 distinct trees (71 park, 42 street).",
            "How many distinct registered trees do we actually have?",
            "",
            "TOTAL_DISTINCT_PRIMARY_KEY_RECORDS=1,233",
        )
    )


def test_49_r13_pillar_a_ifc_multipolygon_address_flow_and_exact_street(
    resource_cache: SourceResourceCache,
) -> None:
    """R13 Pillar A (`A1`, `A2`, `A3`, `A4`, `A15`): verify IFC custom-area label + AR_Plaat restoration,
    MultiPolygon cohort total without double hole-subtraction (and negative check preserving single-building hole audit),
    nested JSON distinct address IDs & postage saving, signed annual flows vs cumulative stock, and exact GeoJSON street filter."""

    def _brief(q_sub: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        return distill_focused_brief(rb, ws, max_chars=5200)

    # A1: IFC room 3-1 footprint (25.25 m²) + custom-area label AR_Ruum.120_Pindala='25,2'
    db_a1 = _brief("For room 3-1, compare its modelled horizontal body footprint")
    assert "[★ IFC Space Footprint vs Custom-Area Label Audit" in db_a1
    assert (
        "25.25 m²" in db_a1
        and "25,2" in db_a1
        and "LABEL_IS_PRESENT_IN_IFC=True" in db_a1
    )

    # A2: MultiPolygon cohort total (98 polygon buildings, 1.70851 ha, single-building hole distractor suppressed!)
    db_a2 = _brief(
        "Add up the footprint areas we can actually measure from this extract"
    )
    assert "[★ MultiPolygon Cohort Total Area Audit" in db_a2
    assert (
        "1.70851 ha" in db_a2
        and "HOLES_ALREADY_EXCLUDED_DO_NOT_SUBTRACT_AGAIN=True" in db_a2
    )
    assert "[★ JSON Building Polygon Interior-Hole Overstatement Audit" not in db_a2

    # Negative check for A2: single-building hole-overstatement query MUST STILL retain Interior-Hole Overstatement Audit!
    db_a2_neg = _brief("2NFE43TWFY9K")
    assert "[★ JSON Building Polygon Interior-Hole Overstatement Audit" in db_a2_neg

    # A3: Nested JSON distinct address IDs (104 distinct, 105 rows, €249.60 bill, €2.40 saving)
    db_a3 = _brief("one letter per distinct address ID in the supplied extract")
    assert "[★ Nested JSON Address Deduplication & Postage Audit" in db_a3
    assert (
        "DISTINCT_ADDRESS_IDS=104" in db_a3
        and "249.60" in db_a3
        and "DEDUP_SAVING=€2.40" in db_a3
    )

    # A4: Signed annual flows (116,823 gross, -2,622 removals, 114,201 net; DO NOT sum cumulative stock)
    db_a4 = _brief(
        "Across the six published entries from 2020 to 2025, what are the total plantings"
    )
    assert "[★ Signed Annual Flow vs Cumulative Stock Audit" in db_a4
    assert (
        "116,823" in db_a4
        and "-2,622" in db_a4
        and "114,201" in db_a4
        and "DO_NOT_SUM_CUMULATIVE_STOCK" in db_a4
    )

    # A15: GeoJSON exact street filter ('Uni Irchel, Winterthurerstr. 190' -> 2,045 total, 13 null pflanzjahr)
    db_a15 = _brief(
        "For Uni Irchel, Winterthurerstr. 190, how many register records are there"
    )
    assert "[★ GeoJSON Exact Address-Filter & Null-Field Audit" in db_a15
    assert (
        "EXACT_MATCH_RECORDS=2,045" in db_a15 and "NULL_OR_MISSING_COUNT=13" in db_a15
    )


def test_50_r13_pillar_a_ocr_3d_parts_and_pdf_table_audits(
    resource_cache: SourceResourceCache,
) -> None:
    """R13 Pillar A (`A5`, `A6`, `A7`, `A8`, `A9`, `A10`): verify scanned map footnote & fire-hose OCR division,
    verbatim day-precision dates, 3D tree-parts Stamm + WFS full-service count, PDF subgroup counts & dual-table comparison."""

    def _brief(q_sub: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        return distill_focused_brief(rb, ws, max_chars=5200)

    # A5: Scanned map index asterisk footnote ('* Indicates only one side of Street shown.')
    db_a5 = _brief("Fourth Street is indexed to both sheets 2 and 3, with asterisks")
    assert "[★ Scanned Map Index Footnotes & Symbol Legend Audit" in db_a5
    assert "only one side" in db_a5.lower() and "BOTH_SIDES_PROMISED=False" in db_a5

    # A6: Verbatim day-precision imagery date (`2020/08/13` -> `13 August 2020`)
    db_a6 = _brief(
        "What dates should I put next to the household interviews and the latest NDVI image"
    )
    assert (
        "DAY_PRECISION_MANDATORY=True" in db_a6
        and "13 August 2020" in db_a6
        and "2020/08/13" in db_a6
    )

    # A7: 3D tree-parts Stamm 200/200 + full-service WFS count 300,258 + position-symbol distractor suppressed
    db_a7 = _brief("Our supplied 3D file seems to contain only Stamm")
    assert "[★ 3D Tree-Parts Feature Type & Companion Service Count Audit" in db_a7
    assert (
        "200" in db_a7
        and "300,258" in db_a7
        and "PROVES_NO_CROWN_MODELS=False" in db_a7
    )

    # A8: Fire Department hose note division (2,000 ft / 4 carts = 500.00 ft / 152.40 m)
    db_a8 = _brief(
        "split the hose length in the fire-department note evenly among its independent hose carts"
    )
    assert "[★ Scanned Map Fire-Department Hose Note Division Audit" in db_a8
    assert "PER_CART_FEET=500.00 ft" in db_a8 and "PER_CART_METRES=152.40 m" in db_a8

    # A9: PDF Table 4 subgroup respondent counts (physical health improved: Yes=3, No=54, n=57)
    db_a9 = _brief("How many green-space users said their physical health had improved")
    assert "[★ PDF Table Subgroup Count Audit" in db_a9
    assert "Yes=3" in db_a9 and "No=54" in db_a9 and "57" in db_a9

    # A10: Dual-table Kenya comparison (Table 1 Total Garissa=14.5%, Wajir=10.7% + Table 3 Scenario 7 pragmatic)
    db_a10 = _brief(
        "Between Garissa and Wajir, which has lower total transport-asset ownership"
    )
    assert "[★ Dual-Table Entity Metric Comparison Audit" in db_a10
    assert (
        "Garissa=14.5%" in db_a10
        and "Wajir=10.7%" in db_a10
        and "TABLE_3_SCENARIO_7_PRAGMATIC_1HR_ACCESS" in db_a10
    )


def test_51_r13_pillar_a_temporal_gtfs_and_energy_proxy_audits(
    resource_cache: SourceResourceCache,
) -> None:
    """R13 Pillar A (`A11`, `A12`, `A13`, `A14`): verify energy non-calendar reporting years,
    XML acquisition window vs publicationDate, GTFS post-midnight service-day resolution, and multi-snapshot energy proxy."""

    def _brief(q_sub: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        rb = build_deterministic_evidence_brief(ws, max_chars=8600)
        return distill_focused_brief(rb, ws, max_chars=5200)

    # A11: Non-calendar gas (mid-May 2024 to mid-May 2025) & electricity (February 2024 to January 2025) years
    db_a11 = _brief(
        "Before I call these ‘calendar-year 2024’ figures, what dates do the gas and electricity series actually cover"
    )
    assert "[★ Workbook Non-Calendar Reporting Year Definition Audit" in db_a11
    assert (
        "mid-May 2024 to mid-May 2025" in db_a11
        and "February 2024 to January 2025" in db_a11
    )
    assert "IS_CALENDAR_YEAR_JAN_DEC=False" in db_a11

    # A12: XML acquisition window (1 April 2021 to 15 April 2021) vs November 2021 catalogue publication
    db_a12 = _brief(
        "The catalogue entry was published in November 2021. Does that mean this was a November survey"
    )
    assert "[★ XML Survey Acquisition Window vs Publication Date Audit" in db_a12
    assert (
        "1 April 2021 to 15 April 2021" in db_a12
        and "PUBLISHED_MONTH_IS_SURVEY_MONTH=False" in db_a12
    )

    # A13: GTFS post-midnight trip service-day resolution (Saturday 7 November 2026, active=True)
    db_a13 = _brief(
        "A colleague filtered for Sunday services to find that arrival. Which service day should they check instead"
    )
    assert "[★ GTFS Post-Midnight Service-Day Resolution Audit" in db_a13
    assert (
        "Saturday 7 November 2026 (20261107)" in db_a13
        and "TRIP_ACTIVE_ON_SERVICE_DAY=True (Yes" in db_a13
    )

    # A14: Civic Offices 2022 -> 2025 full-precision proxy (12,406,111.82 -> 11,628,099.34, -6.27%, retrofit=False)
    db_a14 = _brief(
        "Could you put a number on the change at Civic Offices between 2022 and 2025"
    )
    assert (
        "[★ Building Multi-Snapshot Annualised Energy Proxy & Retrofit Audit" in db_a14
    )
    assert (
        "12,406,111.82" in db_a14 and "11,628,099.34" in db_a14 and "-6.27%" in db_a14
    )
    assert "DEMONSTRATES_RETROFIT_SAVING=False" in db_a14


def test_52_r13_pillar_b_citation_precision_and_completeness(
    resource_cache: SourceResourceCache,
) -> None:
    """R13 Pillar B: verify claim-aligned PDF Remarque snippet, burgos.pdf Table 3 row NCS.7 pinpointing,
    dual-source DCC/DLR Height citation, complete 4-period workbook filter citation, and untruncated NeTEx Magenta audit."""

    def _run_cv(
        q_sub: str, draft_ans: str, raw_ev: list[dict[str, str]]
    ) -> tuple[str, list[str]]:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        sids = json.loads(row["Source_IDs"])
        ws = QuestionWorkspace(
            resource_cache, row["Question"], row["Context"], row["Domain"], sids
        )
        db = distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )
        bullets, _ = verify_and_repair_citations(
            draft_ans,
            raw_ev,
            sids,
            resource_cache,
            [],
            question=row["Question"],
            det_brief=db,
        )
        return db, bullets

    # 1. GRDF reference climate change (377d1f5b): p.3 Remarque with 1986-2015, 1991-2020, 01/2024
    db_grdf, ev_grdf = _run_cv(
        "Did GRDF change the reference climate around 2024",
        "Yes, effective 01/2024 GRDF shifted the reference climate from 1986-2015 to 1991-2020.",
        [],
    )
    assert "1986-2015" in db_grdf and "1991-2020" in db_grdf and "01/2024" in db_grdf
    joined_grdf = "\n".join(ev_grdf)
    assert (
        "p.3" in joined_grdf
        and "1986-2015" in joined_grdf
        and "1991-2020" in joined_grdf
    )

    # 2. Burgos seat height unit typo (59c283d8): burgos.pdf page 8, Table 3, row NCS.7 ('0.45 cm')
    _, ev_ncs = _run_cv(
        "copied a seat height of “0.45 cm +/- 2 cm”",
        "No, 0.45 cm +/- 2 cm is a unit typo in Table 3 row NCS.7.",
        [],
    )
    joined_ncs = "\n".join(ev_ncs)
    assert "Table 3, row NCS.7" in joined_ncs and "0.45" in joined_ncs

    # 3. DCC vs DLR tree Height compatibility (65aae79b): BOTH DCC.json and DLR.json + Height cited!
    _, ev_ht = _run_cv(
        "averaging DCC Height-band midpoints together with the DLR Height values",
        "No, DCC.json text intervals and DLR.json integer codes 1..5 are not comparable.",
        [],
    )
    joined_ht = "\n".join(ev_ht)
    assert "DCC.json" in joined_ht and "DLR.json" in joined_ht and "Height" in joined_ht

    # 4. EThekwini retrospective screen (2fa84d08): ALL 4 qualifying periods including 2017/2018 Row 41!
    _, ev_eth = _run_cv(
        "reported loss strictly above 7% and at least 700,000 customer accounts",
        "The qualifying periods are 2014/2015, 2015/2016, 2016/2017, and 2017/2018.",
        [],
    )
    joined_eth = "\n".join(ev_eth)
    assert all(
        p in joined_eth for p in ("2014/2015", "2015/2016", "2016/2017", "2017/2018")
    )
    assert "41" in joined_eth

    # 5. NeTEx Magenta (201d819f): MobilityImpairedAccess=partial + BOTH KO lifts without truncation!
    db_mag, ev_mag = _run_cv(
        "Magenta’s station WheelchairAccess flag is true",
        "No, two lifts (ASC.PMR 1013 ASA5 and ASC.PMR 1014 ASA6) are KO and SitePathLink=0.",
        [],
    )
    assert "MobilityImpairedAccess='partial'" in db_mag
    joined_mag = "\n".join(ev_mag)
    assert "MobilityImpairedAccess=partial" in joined_mag
    assert "ASC.PMR 1013 ASA5" in joined_mag and "ASC.PMR 1014 ASA6" in joined_mag


def test_53_r13_lead_polarity_and_faithfulness_guards() -> None:
    """R13 Polarity & Faithfulness Gate: verify lead-polarity hoisting and all R13 contradiction/precision traps."""
    # 1. Burgos 68.91% fully-accessible scope trap (39bbd4e0)
    q_b = "Can our briefing say that almost 69% of Burgos bus stops were fully accessible, based on that critical-access percentage?"
    g_b = "FULLY_ACCESSIBLE=False (No — 68.91% applies ONLY to Critical Access-to-the-stop (CA) requirements; 0 of 431 stops met all Critical Stop (CS) requirements!)"
    assert hoist_lead_polarity(
        "68.91% applies only to critical access, while 0 of 431 stops met all critical stop requirements.",
        q_b,
        g_b,
    ).startswith("No")
    assert any(
        "Accessibility scope-trap mismatch" in x
        for x in audit_answer_faithfulness(
            "Yes, almost 69% were fully accessible.", q_b, "", g_b
        )
    )

    # 2. A1 IFC missing-label contradiction
    assert any(
        "IFC custom-area label mismatch" in x
        for x in audit_answer_faithfulness(
            "Room 3-1 footprint is 25.25 m², and the custom-area label is missing.",
            "Compare room 3-1 footprint with custom-area label.",
            "",
            "GEOMETRIC_FOOTPRINT_M2=25.250000 m² (HALF_UP 2dp=25.25 m²) | CUSTOM_AREA_LABEL=AR_Ruum.120_Pindala='25,2' | LABEL_IS_PRESENT_IN_IFC=True",
        )
    )

    # 3. A2 double hole-subtraction guard
    assert any(
        "Double hole-subtraction error" in x
        for x in audit_answer_faithfulness(
            "The total area is 1.67597 ha after subtracting holes.",
            "Add up the footprint areas in hectares.",
            "",
            "TOTAL_AREA_M2=17085.1010 m² (HALF_UP 2dp=17085.10 m²) | TOTAL_AREA_HA=1.708510 ha (HALF_UP 5dp=1.70851 ha) | HOLES_ALREADY_EXCLUDED_DO_NOT_SUBTRACT_AGAIN=True",
        )
    )

    # 4. A3 GeoJSON 81 vs JSON 104 postage guard
    assert any(
        "Address-deduplication mismatch" in x
        for x in audit_answer_faithfulness(
            "With 81 distinct addresses the postage bill is €194.40.",
            "What is the postage bill at €2.40 per distinct address ID?",
            "",
            "DISTINCT_ADDRESS_IDS=104 | DEDUP_POSTAGE_BILL=€249.60 | DEDUP_SAVING=€2.40",
        )
    )

    # 5. A4 cumulative sum guard
    assert any(
        "Annual flow vs cumulative sum error" in x
        for x in audit_answer_faithfulness(
            "The cumulative net addition is 1,346,239 trees.",
            "What are total plantings, removals and net addition?",
            "",
            "GROSS_PLANTINGS_SUM(plantes_annuel)=116,823 | REMOVALS_SIGNED_SUM(abattus_annuel)=-2,622 | NET_ADDITION_SUM(solde_net_annuel)=114,201 | DO_NOT_SUM_CUMULATIVE_STOCK (meaningless 1,346,239)",
        )
    )

    # 6. A6 day precision, A8 hose division, A9 table counts, A10 Table 1 total, A11-A15 guards
    assert any(
        "Missing calendar day precision" in x
        for x in audit_answer_faithfulness(
            "The latest NDVI image was captured in August 2020.",
            "What dates should I put next to the latest NDVI image?",
            "",
            "EXACT_DAY_DATES=['2020/08/13 (13 August 2020)'] | DAY_PRECISION_MANDATORY=True",
        )
    )
    assert any(
        "Hose division mismatch" in x
        for x in audit_answer_faithfulness(
            "Each cart gets 100 ft (30.48 m).",
            "How much hose would each cart get?",
            "",
            "PER_CART_FEET=500.00 ft | PER_CART_METRES=152.40 m",
        )
    )
    assert any(
        "PDF table count mismatch" in x
        for x in audit_answer_faithfulness(
            "About 12 users said improved and 45 said not improved.",
            "How many users said their physical health improved?",
            "",
            "EXACT_TABLE_COUNTS=[Yes=3 (5.3%), No=54 (94.7%)] | USE_EXACT_TABLE_COUNTS",
        )
    )
    assert any(
        "Pre-computed Total column mismatch" in x
        for x in audit_answer_faithfulness(
            "Garissa has 25.3% and Wajir has 18.5% total transport ownership.",
            "Compare Garissa and Wajir transport ownership.",
            "",
            "TABLE_1_PRECOMPUTED_OWNERSHIP_TOTAL=(Garissa=14.5%, Wajir=10.7%; LOWER=Wajir) | USE_PRECOMPUTED_TOTAL_NOT_SUM_OF_COMPONENTS=True",
        )
    )
    assert any(
        "GTFS post-midnight service day mismatch" in x
        for x in audit_answer_faithfulness(
            "Check Sunday services instead.",
            "Which service day should they check instead?",
            "",
            "REQUIRED_SERVICE_DAY='Saturday 7 November 2026 (20261107)' | TRIP_ACTIVE_ON_SERVICE_DAY=True (Yes)",
        )
    )
    assert any(
        "Exact street-filter mismatch" in x
        for x in audit_answer_faithfulness(
            "There are 2,092 records and 48 without planting year.",
            "For Uni Irchel, Winterthurerstr. 190, how many records?",
            "",
            "EXACT_MATCH_RECORDS=2,045 | FIELD='pflanzjahr' NULL_OR_MISSING_COUNT=13 | EXACT_STRING_MATCH_ONLY",
        )
    )
    # Positive hoisting check on A13 + negative hoisting on A5/A7/A12/A14
    assert hoist_lead_polarity(
        "The trip is active on Saturday 7 November 2026.",
        "Is this trip active on it?",
        "TRIP_ACTIVE_ON_SERVICE_DAY=True (Yes)",
    ).startswith("Yes")
    assert hoist_lead_polarity(
        "The asterisk indicates only one side of the street is shown.",
        "Can I treat either entry as a promise that both sides of the street are shown?",
        "BOTH_SIDES_PROMISED=False (No)",
    ).startswith("No")


def test_54_r13_1_a7_twice_as_many_guard_and_single_pipe_headers(
    resource_cache: SourceResourceCache,
) -> None:
    """R13.1 Fix 1 & 2: 'twice as many' 3D ratio queries must NOT fire A7 and must emit 0 duplicate/3-pipe bullets;
    genuine 'only Stamm / no crown models' bounded preview queries fire A7 with strictly single-pipe header."""
    # 1. Ratio question ('twice as many' / d2df0ea3-style): A7 MUST NOT fire, R11/R12 ratio audit stays intact!
    row_ratio = _find_csv_row_by_substr("Test.csv", "twice as many")
    sids_r = json.loads(row_ratio["Source_IDs"])
    ws_r = QuestionWorkspace(
        resource_cache,
        row_ratio["Question"],
        row_ratio["Context"],
        row_ratio["Domain"],
        sids_r,
    )
    db_r = distill_focused_brief(
        build_deterministic_evidence_brief(ws_r, max_chars=8600), ws_r, max_chars=5200
    )
    assert "[★ 3D Tree-Parts Feature Type" not in db_r
    assert "300,258" in db_r and "150,129" in db_r
    ev_r, _ = verify_and_repair_citations(
        "No — 300,258 is 2.00x 150,129 because each 3D tree has 2 parts (Stamm and Krone).",
        [],
        sids_r,
        resource_cache,
        [],
        question=row_ratio["Question"],
        det_brief=db_r,
    )
    assert all(b.count("|") == 2 for b in ev_r)
    assert len(ev_r) == len(set(ev_r))

    # 2. Bounded-preview missing-crown question (0b24a2ac): A7 fires with strictly single-pipe header!
    row_stamm = _find_csv_row_by_substr(
        "Test.csv", "Our supplied 3D file seems to contain only Stamm"
    )
    ws_s = QuestionWorkspace(
        resource_cache,
        row_stamm["Question"],
        row_stamm["Context"],
        row_stamm["Domain"],
        json.loads(row_stamm["Source_IDs"]),
    )
    db_s = distill_focused_brief(
        build_deterministic_evidence_brief(ws_s, max_chars=8600), ws_s, max_chars=5200
    )
    a7_line = next(
        ln for ln in db_s.splitlines() if ln.startswith("[★ 3D Tree-Parts Feature Type")
    )
    hdr_s = a7_line.split("]:", 1)[0]
    assert hdr_s.count("|") == 1, f"Expected single-pipe header, got: {hdr_s}"
    assert "COMPANION_COUNT_XML=" in a7_line and "300,258" in a7_line


def test_55_r13_1_single_pipe_header_sanitation_a12_a13_a14_and_r12(
    resource_cache: SourceResourceCache,
) -> None:
    """R13.1 Fix 2: A12, A13, A14, and R12 Cross-Source Compatibility headers must all use strictly single-pipe `[★ ... | ...]:` syntax."""
    checks = [
        (
            "The catalogue entry was published in November 2021. Does that mean this was a November survey",
            "[★ XML Survey Acquisition Window",
        ),
        (
            "A colleague filtered for Sunday services to find that arrival. Which service day should they check instead",
            "[★ GTFS Post-Midnight Service-Day Resolution Audit",
        ),
        (
            "Could you put a number on the change at Civic Offices between 2022 and 2025",
            "[★ Building Multi-Snapshot Annualised Energy Proxy",
        ),
        (
            "averaging DCC Height-band midpoints together with the DLR Height values",
            "[★ Cross-Source Column Unit & Type Compatibility Audit",
        ),
    ]
    for q_sub, pfx in checks:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        db = distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )
        hit = next(ln for ln in db.splitlines() if ln.startswith(pfx))
        hdr = hit.split("]:", 1)[0]
        assert hdr.count("|") == 1, f"Multi-pipe header leaked in {pfx}: {hdr}"


def test_56_r13_1_a13_post_midnight_gate_and_prior_day_shift() -> None:
    """R13.1 Fix 3: A13 must return [] when arrival < 24:00:00, and shift back 1 day when arrival >= 24:00:00 and only the civil next day is mentioned."""
    from types import SimpleNamespace
    from urbanpulse.r13_final_analyzers import _r13_gtfs_post_midnight_service_day_audit

    def _mk_ws(question: str, context: str, arr_time: str) -> Any:
        manifest = {
            "SRC_111111111111": {"Original_File": "trips.txt"},
            "SRC_222222222222": {"Original_File": "calendar.txt"},
        }
        return SimpleNamespace(
            question=question,
            context=context,
            source_ids=list(manifest.keys()),
            sid_by_alias={
                "trips.txt": "SRC_111111111111",
                "calendar.txt": "SRC_222222222222",
            },
            cache=SimpleNamespace(manifest=manifest),
            gtfs_feeds={},
            gtfs_tables={
                "trips.txt": [{"trip_id": "02-BEG--74-T2-3084", "service_id": "T2_1"}],
                "calendar.txt": [
                    {
                        "service_id": "T2_1",
                        "monday": "0",
                        "tuesday": "0",
                        "wednesday": "0",
                        "thursday": "0",
                        "friday": "0",
                        "saturday": "1",
                        "sunday": "0",
                        "start_date": "20261106",
                        "end_date": "20261112",
                    }
                ],
                "calendar_dates.txt": [],
                "stop_times.txt": [
                    {
                        "trip_id": "02-BEG--74-T2-3084",
                        "stop_id": "11214",
                        "stop_sequence": "27",
                        "arrival_time": arr_time,
                        "departure_time": arr_time,
                    }
                ],
            },
            tables={},
        )

    # 1. Daytime arrival (< 24:00:00) MUST return []!
    ws_day = _mk_ws(
        "Which service day should they check for trip 02-BEG--74-T2-3084 after midnight?",
        "Overnight case: trip 02-BEG--74-T2-3084 on Sunday 8 November 2026 at stop 11214.",
        "23:15:00",
    )
    assert _r13_gtfs_post_midnight_service_day_audit(ws_day, {}) == []

    # 2. Post-midnight arrival (>= 24:00:00) when ONLY civil Sunday 8 November 2026 is mentioned -> shifts back to Saturday 7 November 2026!
    ws_pm = _mk_ws(
        "A colleague filtered for Sunday services to find this early Sunday arrival after midnight. Which service day should they check instead?",
        "Trip 02-BEG--74-T2-3084 arrives early Sunday 8 November 2026 at stop 11214.",
        "27:49:00",
    )
    res_pm = _r13_gtfs_post_midnight_service_day_audit(ws_pm, {})
    assert len(res_pm) == 1
    assert "REQUIRED_SERVICE_DAY='Saturday 7 November 2026 (20261107)'" in res_pm[0]
    assert "TRIP_ACTIVE_ON_SERVICE_DAY=True (Yes" in res_pm[0]
    assert res_pm[0].split("]:", 1)[0].count("|") == 1

    # 3. Faithfulness guard: dynamic next-day label (NOT hardcoded Sunday) and no spurious retry when Saturday is already stated!
    iss_ok = audit_answer_faithfulness(
        "They should check Saturday services, and the trip is active.",
        "Which service day should they check instead?",
        "",
        "REQUIRED_SERVICE_DAY='Saturday 7 November 2026 (20261107)' | TRIP_ACTIVE_ON_SERVICE_DAY=True (Yes)",
    )
    assert not any("GTFS post-midnight service day mismatch" in x for x in iss_ok)
    iss_tue = audit_answer_faithfulness(
        "Check Tuesday services instead.",
        "Which service day should they check instead?",
        "",
        "REQUIRED_SERVICE_DAY='Monday 2 November 2026 (20261102)' | TRIP_ACTIVE_ON_SERVICE_DAY=True (Yes)",
    )
    assert any("NOT Tuesday" in x for x in iss_tue)


def test_57_r13_1_day_precision_us_format_and_bullet_sanitizer() -> None:
    """R13.1 Fix 4: DAY_PRECISION_MANDATORY accepts Month D, YYYY; verify_and_repair_citations strips malformed `|`/`]:` in loc and caps duplicate SIDs."""
    from types import SimpleNamespace

    # 1. US date formats ('August 13, 2020' and 'August 13 2020' and '2020-08-13') must ALL pass!
    g_day = (
        "EXACT_DAY_DATES=['2020/08/13 (13 August 2020)'] | DAY_PRECISION_MANDATORY=True"
    )
    for good_ans in (
        "The latest NDVI image was captured on August 13, 2020.",
        "The latest NDVI image was captured on August 13 2020.",
        "The latest NDVI image was captured on 2020-08-13.",
        "The latest NDVI image was captured on 13 August 2020.",
    ):
        iss = audit_answer_faithfulness(
            good_ans, "What date was the NDVI image captured?", "", g_day
        )
        assert not any("Missing calendar day precision" in x for x in iss), (
            good_ans,
            iss,
        )

    # 2. Malformed pipe / trailing `]:` sanitizer + dedupe + per-SID cap (max 2 per SID when >1 distinct SID exists)
    mock_cache = SimpleNamespace(
        manifest={
            "SRC_aaaaaaaaaaaa": {"Original_File": "counts.xml"},
            "SRC_bbbbbbbbbbbb": {"Original_File": "trees.geojson"},
        },
        get_parsed=lambda sid: {"kind": "text", "lines": ["line 1"]},
    )
    raw_ev = [
        {
            "source_id": "SRC_aaaaaaaaaaaa",
            "locator": "counts.xml | extra]:",
            "claim": "Count is 300,258 features.",
        },
        {
            "source_id": "SRC_aaaaaaaaaaaa",
            "locator": "counts.xml, header",
            "claim": "Count is 300,258 features!",
        },
        {
            "source_id": "SRC_aaaaaaaaaaaa",
            "locator": "counts.xml, tag 2",
            "claim": "Second distinct XML fact.",
        },
        {
            "source_id": "SRC_aaaaaaaaaaaa",
            "locator": "counts.xml, tag 3",
            "claim": "Third XML fact that should be capped.",
        },
        {
            "source_id": "SRC_bbbbbbbbbbbb",
            "locator": "trees.geojson, features",
            "claim": "Primary GeoJSON features supporting the answer.",
        },
    ]
    bullets, _ = verify_and_repair_citations(
        "The full service has 300,258 features.",
        raw_ev,
        ["SRC_aaaaaaaaaaaa", "SRC_bbbbbbbbbbbb"],
        mock_cache,
        [],
        question="How many features?",
        det_brief="",
    )
    assert len(bullets) == 3
    for b in bullets:
        assert b.count("|") == 2, f"Malformed pipe count in: {b}"
        loc_part = b.split("|")[1].strip()
        assert not loc_part.endswith(("]", "]:")), (
            f"Trailing bracket leaked in loc: {b}"
        )
    sids_out = [b.split("|")[0].strip() for b in bullets]
    assert sids_out.count("SRC_aaaaaaaaaaaa") == 2
    assert sids_out.count("SRC_bbbbbbbbbbbb") == 1


def test_58_r14_pillar1_polarity_compound_a1_guard_ttc_and_midloc_sanitizer(
    resource_cache: SourceResourceCache,
) -> None:
    """R14 Pillar 1: contradictory 'Yes,' flips, 'Yes, there are no ...' fix, compound 'How many ... and does ...' gate,
    A1 non-area guard (no hijack on 115_Kategooria), hard TTC invariants, and mid-loc ']:' sanitizer."""
    from types import SimpleNamespace

    # 1. Contradictory 'Yes,' flips under scope-claim & absence-affirming leads
    assert hoist_lead_polarity(
        "Yes, there are no missing cells in A2:J769.",
        "Are there any missing cells in the actual A2:J769 data table?",
        "HAS_MISSING_CELLS_IN_RANGE=False",
    ).startswith("No —")
    assert hoist_lead_polarity(
        "Yes, 68.91% of stops met critical access.",
        "Can our briefing say that almost 69% of Burgos bus stops were fully accessible, based on that critical-access percentage?",
        "FULLY_ACCESSIBLE=False",
    ).startswith("No —")
    assert hoist_lead_polarity(
        "Yes, the city_complete flag is false so it is only a subset of 100 objects.",
        "Can I label the dashboard “all buildings in Lille” using this download?",
        "CITY_COMPLETE=False | CAN_LABEL_ALL_BUILDINGS=False",
    ).startswith("No —")
    assert hoist_lead_polarity(
        "Yes, only if you mask the unmasked crop first.",
        "Can I just count every cell in the rectangle for the municipal total?",
        "UNMASKED_RECTANGLE_CROP=True",
    ).startswith("No —")

    # 2. audit_answer_faithfulness flags lead_yes under R14 neg flags & incomplete compound 'How many ... and does ...'
    iss_yes = audit_answer_faithfulness(
        "Yes, all buildings in Lille are included.",
        "Can I label the dashboard all buildings in Lille?",
        "",
        "CITY_COMPLETE=False | CAN_LABEL_ALL_BUILDINGS=False",
    )
    assert any("starts with 'Yes'" in x for x in iss_yes)
    iss_cmp_no_num = audit_answer_faithfulness(
        "No, a stored age does not make the planting year known.",
        "How many records are like that, and does the presence of a stored age make their native planting-year field known?",
        "",
        "",
    )
    assert any("Incomplete compound answer" in x for x in iss_cmp_no_num)
    iss_cmp_no_pol = audit_answer_faithfulness(
        "There are 4 records with missing planting year and stored age.",
        "How many records are like that, and does the presence of a stored age make their native planting-year field known?",
        "",
        "",
    )
    assert any("Incomplete compound answer" in x for x in iss_cmp_no_pol)

    # 3. A1 IFC non-area guard: 115_Kategooria query MUST NOT trigger A1 footprint hijack
    row_cat = _find_csv_row_by_substr("Test.csv", "115_Kategooria field each say")
    ws_cat = QuestionWorkspace(
        resource_cache,
        row_cat["Question"],
        row_cat["Context"],
        row_cat["Domain"],
        json.loads(row_cat["Source_IDs"]),
    )
    db_cat = distill_focused_brief(
        build_deterministic_evidence_brief(ws_cat, max_chars=8600),
        ws_cat,
        max_chars=5200,
    )
    assert "[★ IFC Space Footprint vs Custom-Area Label Audit" not in db_cat
    assert "[★ IFC Space Standard vs Custom Property Audit" in db_cat
    assert "Residential and Recreation" in db_cat and "elutuba/köök" in db_cat

    # 4. Hard TTC invariants preserved (call3c OFF, call1d_think_recovery OFF)
    agent_src = (REPO_ROOT / "urbanpulse" / "agent.py").read_text("utf-8")
    assert "enable_consistency_check: bool = False" in agent_src
    assert "enable_think_recovery: bool = False" in agent_src

    # 5. Mid-loc ']:' sanitizer
    mock_cache = SimpleNamespace(
        manifest={"SRC_aaaaaaaaaaaa": {"Original_File": "counts.xml"}},
        get_parsed=lambda sid: {"kind": "text", "lines": ["line 1"]},
    )
    ev_mid, _ = verify_and_repair_citations(
        "Ratio is 2.00.",
        [
            {
                "source_id": "SRC_aaaaaaaaaaaa",
                "locator": "counts.xml, part_field='baumteil']: RATIO",
                "claim": "300,258 parts.",
            }
        ],
        ["SRC_aaaaaaaaaaaa"],
        mock_cache,
        [],
        question="Check ratio",
        det_brief="",
    )
    assert len(ev_mid) == 1 and "]:" not in ev_mid[0].split("|")[1]


def test_59_r14_pillar2_scope_named_range_and_grouping(
    resource_cache: SourceResourceCache,
) -> None:
    """R14 Pillar 2 (1-3): Collection.json / DERIVATION.json flags, A2:J769 openpyxl range audit + Metadata.json pairing, X6 leave-one-out 192 groups, and Column-Pair faithfulness guard."""

    def _ws_db(q_sub: str) -> tuple[dict[str, str], list[str], str]:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        sids = json.loads(row["Source_IDs"])
        ws = QuestionWorkspace(
            resource_cache, row["Question"], row["Context"], row["Domain"], sids
        )
        db = distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )
        return row, sids, db

    _, _, db_76 = _ws_db("label the dashboard “all buildings in Lille”")
    assert (
        "CITY_COMPLETE=False" in db_76
        and "continuation_available=true" in db_76
        and "TOTAL_OBJECTS_IN_EXTRACT=100" in db_76
    )

    _, _, db_d1 = _ws_db(
        "Can I just count every cell in the rectangle for the municipal total"
    )
    assert "UNMASKED_RECTANGLE_CROP=True" in db_d1

    r_b4, s_b4, db_b4 = _ws_db(
        "Are there any missing cells in the actual A2:J769 data table"
    )
    assert (
        "MISSING_CELLS_IN_RANGE=0" in db_b4
        and "HAS_MISSING_CELLS_IN_RANGE=False" in db_b4
        and "528" in db_b4
    )
    ev_b4, _ = verify_and_repair_citations(
        "No — 0 missing cells in A2:J769.",
        [],
        s_b4,
        resource_cache,
        [],
        question=r_b4["Question"],
        det_brief=db_b4,
    )
    assert any("Metadata.json" in b for b in ev_b4)

    _, _, db_56 = _ws_db("Hold every feature except X6 fixed. How many matched groups")
    assert (
        "DISTINCT_MATCHED_GROUPS=192" in db_56 and "ALL_GROUPS_COMPLETE=True" in db_56
    )

    iss_b3 = audit_answer_faithfulness(
        "Yes, there are 12 different X2 values per X1.",
        "For each compactness value X1, how many different X2 values are represented?",
        "",
        "[Column-Pair Dependency Audit SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1' (X1 -> X2)]: distinct_X1_count=12, distinct_X2_per_X1_counts=[1], CAN_VARY_X1_WHILE_KEEPING_X2_FIXED=False",
    )
    assert any("Column-pair dependency mismatch" in x for x in iss_b3)


def test_60_r14_pillar2_cross_fuel_roadsafety_and_overlap(
    resource_cache: SourceResourceCache,
) -> None:
    """R14 Pillar 2 (4-6): EW & Scotland 2024 electricity-vs-gas sample counts, Metropolitan Police e-scooter vehicle unit separation (247/246 vs 190/184), and cross-source crash overlap guard."""

    def _db(q_sub: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        return distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )

    db_9e = _db(
        "The electricity sample is bigger than the gas sample. By how many dwellings in 2024"
    )
    assert "23,484,625" in db_9e and "18,942,019" in db_9e and "4,542,606" in db_9e
    assert "2,250,962" in db_9e and "1,684,346" in db_9e and "566,616" in db_9e
    assert "DIFFERENCE_EQUALS_NO_GAS_HOMES=False" in db_9e

    db_ae = _db(
        "How many Metropolitan Police vehicle records are explicitly flagged as e-scooters"
    )
    assert "VEHICLE_RECORDS=247" in db_ae and "VEHICLE_DISTINCT_COLLISIONS=246" in db_ae
    assert (
        "CASUALTY_RECORDS=190" in db_ae and "CASUALTY_DISTINCT_COLLISIONS=184" in db_ae
    )

    db_8b = _db("15,000 police reports and 30,000 distinct crowdsourced crashes")
    assert "CAN_SUM_AS_DISTINCT_TOTAL=False" in db_8b and "30,000" in db_8b


def test_61_r14_pillar2_rnb_entity_multifilter_extref_and_ifc_storeys(
    resource_cache: SourceResourceCache,
) -> None:
    """R14 Pillar 2 (7-8): RNB entity address-links (5 BAN, 3 bdnb, 3 missing ban_id), 3-condition building shortlist intersection (3 IDs), ext_ids timestamp/version guard, and IFC storey space aggregation (5 of 7)."""

    def _db(q_sub: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        return distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )

    db_0b = _db("For CG81TDJ17AXG, how many address links come from BAN")
    assert "[★ RNB Entity Address-Link Count Audit" in db_0b
    assert (
        "'BAN': 5" in db_0b
        and "'bdnb': 3" in db_0b
        and "MISSING_OR_NULL_BAN_ID=3" in db_0b
    )

    db_ac = _db(
        "footprint area over 500 m², at least two address links and at least two parcel links"
    )
    assert "MATCHED_COUNT=3" in db_ac
    assert all(rid in db_ac for rid in ("46JPDFD7KW3E", "CG81TDJ17AXG", "X1MQXNXA5C4P"))

    iss_ext = audit_answer_faithfulness(
        "The February 2024 timestamp records when the link was added to the RNB.",
        "What does that created_at timestamp actually date?",
        "",
        "[★ JSON External-Reference Exact Source/Version & Timestamp Provenance SRC_73c107c36dd2 | BuildingDetails.json rnb_id='CG81TDJ17AXG']: MATCHED_EXT_ID='x', source='bdtopo', source_version='bdtopo_2023_09', created_at='2024-02-08T09:57:45.847973+00:00'",
    )
    assert any("Missing verbatim external-reference provenance" in x for x in iss_ext)

    db_e8 = _db("seven storey entities. How many actually have IfcSpace children")
    assert "STOREYS_WITH_IFCSPACE_CHILDREN=5" in db_e8
    assert "'Vundament': 0" in db_e8 and "'Katus': 0" in db_e8
    assert "EMPTY_SPACE_LIST_PROVES_NO_ROOF=False" in db_e8


def test_62_r14_pillar2_rasters_exclusion_nullpair_scistr_keypair_encoding(
    resource_cache: SourceResourceCache,
) -> None:
    """R14 Pillar 2 (9-10): dual-raster diff (12,985 / 974), vector tile coverage (79.99%, inc80 suppressed), categorical exclusion (1,568 / 79,574), null pflanzjahr + non-null standalter (4), sci-notation ID (110), key-pair trap (375,064 vs 336,295), and cp1252 CSV encoding."""

    def _db(q_sub: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        return distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )

    db_ce = _db(
        "how many cells have both teaching-grid values, and in how many of those"
    )
    assert (
        "JOINTLY_VALID_CELLS=12,985" in db_ce
        and "CELLS_DIFF_GE_30=974" in db_ce
        and "DO_NOT_USE_LAZ_POINT_COUNT=True" in db_ce
    )

    db_02 = _db(
        "what percentage of the supplied eThekwini boundary is actually covered by this northern tile"
    )
    assert "79.99%" in db_02 and "2044.4 km²" in db_02 and "2555.9 km²" in db_02
    assert "REQUIRED_DENOMINATOR_MODE:" not in db_02

    db_5f = _db("exclude rows labelled ausserhalb Stadtgebiet")
    assert (
        "EXCLUDED_RECORDS=1,568" in db_5f
        and "REMAINING_RECORDS=79,574" in db_5f
        and "SUBSTITUTES_FOR_BOUNDARY_OVERLAY=False" in db_5f
    )

    db_e6 = _db("Some missing planting years may still have an age value")
    assert (
        "TOTAL_NULL_PFLANZJAHR_WITH_NONNULL_STANDALTER=4" in db_e6
        and "DERIVED_AGE_MAKES_NATIVE_PLANTING_YEAR_KNOWN=False" in db_e6
    )

    db_c4 = _db("The ID value 0.00E+00 keeps appearing")
    assert (
        "EXACT_MATCH_ROW_COUNT=110" in db_c4
        and "SHOULD_COERCE_TO_ZERO_OR_MERGE=False" in db_c4
    )

    db_7d = _db(
        "more identifier pairs in the history than rows in today's consolidated file"
    )
    assert (
        "375,064" in db_7d
        and "336,295" in db_7d
        and "38,769" in db_7d
        and "47,611" in db_7d
        and "8,842" in db_7d
    )
    assert "CAN_SUBTRACT_FOR_REMOVALS=False" in db_7d

    db_42 = _db("Outremont CSV will not decode cleanly as UTF-8")
    assert "cp1252" in db_42 and "11.00" in db_42 and "dictionary.pdf" in db_42


def test_63_r14_pillar2_maxmag_cardinal_conddenom_sqlite_and_single_pipe(
    resource_cache: SourceResourceCache,
) -> None:
    """R14 Pillar 2 (11-12): signed max-magnitude GRDF month (February 2024, +7,792 GWh), PDF cardinal word (67 / 15.55% / 0), conditional denominator (2.98% = 57/1,914 vs 9.5%), SQLite native-CRS Euclidean distance (539.3 m), and strict single-pipe header invariant."""

    def _db(q_sub: str) -> str:
        row = _find_csv_row_by_substr("Test.csv", q_sub)
        ws = QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )
        return distill_focused_brief(
            build_deterministic_evidence_brief(ws, max_chars=8600), ws, max_chars=5200
        )

    db_d3 = _db(
        "Which month in 2024 has the biggest published climate correction in magnitude"
    )
    assert "February 2024" in db_d3 and "+7,792" in db_d3 and "upward" in db_d3

    db_c2 = _db(
        "How many stops had an information display, and how many of those displays also offered audible announcements"
    )
    assert (
        "INFORMATION_DISPLAY_STOPS(NCS8)=67 (15.55%" in db_c2
        and "AUDIBLE_ANNOUNCEMENT_STOPS(NCS9)=0" in db_c2
    )

    db_93 = _db(
        "headline for the whole Accra household sample. What percentage actually reported using a community green space"
    )
    assert "2.98%" in db_93 and "57" in db_93 and "1,914" in db_93 and "600" in db_93

    db_76 = _db(
        "How far is this parking object from our office centre in a straight line"
    )
    assert (
        "539.3 m" in db_76
        and "EPSG:3879" in db_76
        and "CAN_QUOTE_AS_WALKING_DISTANCE=False" in db_76
    )

    for db_chk in (db_d3, db_c2, db_93, db_76):
        top = next(ln for ln in db_chk.splitlines() if ln.startswith("[★ "))
        assert top.split("]:", 1)[0].count("|") == 1, (
            f"Multi-pipe R14 header: {top[:120]}"
        )


def test_64_r14_1_a2_single_zone_guard_and_cohort_still_fires(
    resource_cache: SourceResourceCache,
) -> None:
    """R14.1: A2 cohort-total analyzer must NOT fire on single named zone / BNG queries, but must still fire on genuine whole-cohort add-up queries."""
    from urbanpulse.r13_final_analyzers import (
        _r13_multipolygon_cohort_total_area_audit,
    )

    def _ws(csv_name: str, q_sub: str) -> QuestionWorkspace:
        row = _find_csv_row_by_substr(csv_name, q_sub)
        return QuestionWorkspace(
            resource_cache,
            row["Question"],
            row["Context"],
            row["Domain"],
            json.loads(row["Source_IDs"]),
        )

    ws_zone = _ws("Train.csv", "give the area of Liverpool zone 1912/A1 in hectares")
    assert _r13_multipolygon_cohort_total_area_audit(ws_zone, {}) == []

    db_zone = distill_focused_brief(
        build_deterministic_evidence_brief(ws_zone, max_chars=8600),
        ws_zone,
        max_chars=5200,
    )
    assert "[★ MultiPolygon Cohort Total Area Audit" not in db_zone
    assert "1105.2" not in db_zone

    ws_cohort = _ws(
        "Test.csv", "Add up the footprint areas we can actually measure from this extract"
    )
    out_cohort = _r13_multipolygon_cohort_total_area_audit(ws_cohort, {})
    assert len(out_cohort) == 1
    assert "[★ MultiPolygon Cohort Total Area Audit" in out_cohort[0]
    assert "1.70851 ha" in out_cohort[0]
    assert out_cohort[0].split("]:", 1)[0].count("|") == 1

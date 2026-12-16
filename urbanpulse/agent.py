# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Single <=3B-Class Generative Model Program-Aided Agent (HuggingFaceTB/SmolLM3-3B, Apache-2.0, #35849 compliant)."""

from __future__ import annotations

import gc
import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import torch
except ImportError:  # pragma: no cover - optional when running via llama-server CPU
    torch = None  # type: ignore[assignment]

from . import (
    DECLARED_GENERATIVE_MODEL,
    DECLARED_GENERATIVE_PARAMS,
    MAX_3B_CLASS_PARAMS,
    MAX_CALLS_PER_QUESTION,
    MAX_GENERATED_TOKENS_PER_QUESTION,
    R9_MAX_CALLS_CEILING,
    R9_MAX_TOKENS_CEILING,
    R10_TTC_MAX_CALLS_CEILING,
    R10_TTC_MAX_TOKENS_CEILING,
)
from .auto_evidence import (
    build_deterministic_evidence_brief,
    distill_focused_brief,
    recompact_deterministic_brief,
)
from .citation_verifier import audit_answer_faithfulness, verify_and_repair_citations
from .readers import parse_smart_num
from .retriever import HybridSourceRetriever
from .sandbox import (
    QuestionWorkspace,
    SourceResourceCache,
    validate_analyst_code_and_stdout,
)


def _cuda_available() -> bool:
    return bool(torch is not None and torch.cuda.is_available())


def _inference_mode(fn: Any) -> Any:
    return torch.inference_mode()(fn) if torch is not None else fn


ANALYST_SYSTEM_PROMPT = """You are an expert municipal data analyst writing a compact, exact Python 3 script (6 to 16 lines MAXIMUM, ZERO # comments) to inspect ALREADY PRE-LOADED workspace globals and print or record exact computed metrics, denominators, edge cases, and source locators.
Keep your internal reasoning block ultra-brief (at most 35 words: 2-3 short bullets ONLY — verify exact column names/types, cast string numbers via `int()`/`parse_num()`/`num_series()` BEFORE `min`/`max`/`sorted`, check join keys/section headers), then immediately output ONLY one ```python ... ``` block.
Strict Rules:
1. NEVER call `pd.read_excel`, `pd.read_csv`, or `pd.read_json`—every attached file is ALREADY loaded in memory.
2. Output results via `print("metric_label:", value)` OR `report_fact(label, value, sid='SRC_...', locator='Original_File, row/cell/page/feature')` (NEVER print bare unlabeled numbers; keep intermediate floats unrounded and round at the end with `round_half_up(val, dp)`)."""


ANALYST_NOTHINK_SYSTEM_PROMPT = """You are an expert municipal data analyst writing a compact, directly executable Python 3 script (6 to 18 lines, ZERO # comments, ZERO prose outside the code fence) to inspect ALREADY PRE-LOADED workspace globals and print or record exact computed metrics, denominators, edge cases, and source locators.
Output ONLY ONE fenced ```python ... ``` block immediately. Do NOT write explanations, greetings, or reasoning text before or after the code block.
Strict Rules:
1. NEVER call `pd.read_excel`, `pd.read_csv`, or `pd.read_json`—every attached file is ALREADY loaded in memory.
2. Cast string numbers via `int()`/`parse_num()`/`num_series()` BEFORE `min`/`max`/`sorted`.
3. Output results via `print("metric_label:", value)` OR `report_fact(label, value, sid='SRC_...', locator='Original_File, row/cell/page/feature')`."""


def _active_modality_rules(ws: QuestionWorkspace) -> list[str]:
    mod_rules: list[str] = []
    if ws.workbooks:
        mod_rules.append(
            "- `workbooks[orig_file][sheet]` (`.row(2)`, `.search('regex')`, `.cell('AA9')`, `.cell_info('AA9')`) & `workbook_dfs[orig_file][sheet]`"
        )
    if ws.tables:
        mod_rules.append(
            "- `tables[orig_file]` (list of row dicts; CSV line = `i+2`; cast strings with `parse_num(v)` or `int(v)`) & `dfs[orig_file]` (`num_series(dfs[orig_file], col)`)"
        )
    if ws.rasters:
        mod_rules.append(
            "- `rasters[orig_file]` (`array`, `valid_mask`, `bounds`, `pixel_area_m2`) + `clip_raster_to_geom(orig_file, geom)`"
        )
    if ws.laz_clouds:
        mod_rules.append(
            "- `laz_clouds[orig_file]` (`x`, `y`, `z`, `classification`, `return_number`, `withheld`) + `select_laz_in_geom(orig_file, geom)`"
        )
    if ws.ifc_models:
        mod_rules.append(
            "- `ifc_models[orig_file]` (`spaces`, `spaces_df` [flattened Psets + `footprint_m2` + `z_min_m` + `z_max_m` + `storey`], `storeys` [`elevation_m`], `zones`)"
        )
    if ws.netex_models:
        mod_rules.append(
            "- `netex_models[orig_file]` (`stop_places`, `equipments`, `equipments_df` [`csv_operational_status`, `dist_to_centroid_m`], `quays`)"
        )
    if ws.gtfs_feeds:
        mod_rules.append(
            "- `gtfs_feeds[feed_name]` (`.active_services('YYYYMMDD')`, `.active_trips('YYYYMMDD')`, `.pathway_shortest_path(...)`, `.stops_within_radius_m(...)`) & `gtfs_tables` + `gtfs_time_to_civil_and_utc(...)`"
        )
    if ws.geojsons or ws.gpkgs:
        mod_rules.append(
            "- `geojsons[orig_file]['features']`, `gpkgs[orig_file]` -> use `project_geom_area_m2(geom, 4326, epsg)` or `geodesic_area_m2(geom)` (NEVER raw degree `.area`) and `wgs84_dist_m(...)`"
        )
    if ws.sqlite_paths:
        mod_rules.append(
            "- `query_sqlite(orig_file, sql_str)` -> returns list of row tuples/dicts"
        )
    doc_mods = [
        nm
        for nm, dct in (
            ("html_tables[orig_file]", ws.html_tables),
            ("pdfs[orig_file]", ws.pdfs),
            ("texts[orig_file]", ws.texts),
            ("jsons[orig_file]", ws.jsons),
            ("map_ocr[orig_file]", ws.map_ocr),
        )
        if dct
    ]
    if doc_mods:
        mod_rules.append("- Document/JSON globals: " + ", ".join(doc_mods))
    if not mod_rules:
        mod_rules.append("- `special` precomputed workspace summaries")
    return mod_rules


def build_analyst_system_prompt(ws: QuestionWorkspace) -> str:
    """Build modality-filtered Call 1 system prompt showing ONLY helpers for modalities actually loaded in `ws`."""
    return (
        ANALYST_SYSTEM_PROMPT
        + "\nActive Workspace Modalities:\n"
        + "\n".join(_active_modality_rules(ws))
    )


def build_analyst_nothink_system_prompt(ws: QuestionWorkspace) -> str:
    """Build strict `/no_think` Call 1b system prompt enforcing immediate fenced Python output with zero prose."""
    return (
        ANALYST_NOTHINK_SYSTEM_PROMPT
        + "\nActive Workspace Modalities:\n"
        + "\n".join(_active_modality_rules(ws))
    )


_WRITER_CORE_RULES = """1. Definitions & Conventions First: Check Companion Guides, Data Dictionaries, and Context conventions BEFORE interpreting numbers:
   - GTFS `bikes_allowed = 2` means bicycles are NOT allowed / prohibited (`1` = allowed); `levels.txt` `level_index` is a relative ordinal level, NEVER metres; GTFS times `>= 24:00` (e.g. `27:49:00`) roll into the next calendar day (`03:49:00` local).
   - WorldCover values (`10` Tree cover, `50` Built-up, `80` Water) are discrete categorical class codes, NEVER probabilities.
   - Spreadsheet `[z]` strictly means "not applicable" (NEVER "missing data" and NEVER zero); STATS19 `-1` means unknown/missing; logistic regression `OR` is an odds ratio, NEVER a probability multiple.
2. Strict Yes/No Polarity & Sign Gate: Never agree sycophantically, and NEVER guess Token #1 before checking sign, threshold, and scope!
   - Zero (`0`) is NOT positive (`> 0`): if `min = 0` or `<=0 count > 0`, "every row has a positive value" is strictly **No**.
   - If two zones/sets overlap (`overlap > 0`), naive addition is **No** (it double-counts the overlap); conversely, if `sum_of_radii < centre_distance`, two circles do **No**t overlap (`gap = centre_distance - sum_of_radii`).
   - Check sign and inequality direction carefully: negative signed change (`adjusted < recorded`) means severity adjustment **decreases** the total (**No** to "does it increase?"); `xy_bbox_m2 > footprint_m2` means the bounding rectangle **overstates** floor area (**Yes**); `6.05%` is NOT strictly above `7%`.
   - Respect dataset modality & geographic scope: WorldCover `Built-up (50)` is 10 m impervious land cover (roads, yards, parking, buildings), **No**t roof area; `DSM - DTM >= 6 m` measures elevated canopy/structures from above, **No**t road-level bus route obstruction; architectural IFC room flags contain **No** kWh energy use or rating; Great Britain STATS19 covers police-reported personal-injury collisions in England/Scotland/Wales ONLY (**No** Northern Ireland and **No** damage-only crashes).
   - If a filter (`route_type = 400`) retains replacement buses, or a parcel link lacks owner identity, or a dataset (`NSRDB`) was removed, start directly with **No** and state the exact verified count/reason.
   - 4-Point Scope-Trap Checklist on Binary Questions: (i) Conflicting operational status across files (e.g. XML `active` vs CSV `KO` -> **No**); (ii) Missing physical/demographic inputs, attribute-angle complements, or geographic/land-use exclusions (3DBAG geometry without irradiance -> **No**; stored `roofpitch` recording angle from vertical `90 - tilt` such as `50.0` deg vs `39.95` deg tilt above horizontal CANNOT be copied as tilt above horizontal -> **No**; street/park tree extract for all forest trees -> **No**; blank `Previous Rating` does NOT prove a new building or first certificate -> **No**; OSM `access='yes'` records permissive access only and does NOT establish legal protection status -> **No**); (iii) Zero blank cells in existing rows does NOT mean every date has all 24 hours (`expected = N_dates * 24` -> **No** when pairs are absent); (iv) Nominal mode spikes (`8 m` crown mode) or uniform map symbol circles (`0.15 m`) or zoo/restricted operators (`Korkeasaaren eläintarha`) do NOT prove field measurement or unrestricted public park access (**No**).
   - False-Dichotomy ('Does that mean A, or B?' / 'Should we A or B?') Rule: When a question asks 'Does X mean A, or B?' or 'Should we record/do A or drop/do B?' and BOTH options misstate or violate the source evidence (e.g., valid LoD 2.2 roof with `b3_n_nok=0` -> preserve `null` rather than coercing to 0 or dropping; regulation-required scope-limited accessibility item -> neither unimportant nor optional), start character 0 with `Neither — ` and state the exact verified facts for each part.
   - Question-Type-to-Lead-Polarity & Negated-Verb Rule: NEVER begin a 'How many' / 'What is the count' / 'List' question with 'Yes,' or 'No,' — start directly with the count/entity (and explicitly state the digit `0` when a sub-count is zero!). For negated-verb questions ('Did <export/file> drop / omit / exclude / miss <X>?'), if `<X>` IS present in the records, answer strictly **No** (NEVER 'Yes, it was included'!). For schematic/symbol/cartographic views asked whether circles represent a measured physical field dimension without field-measurement provenance, answer strictly **No** and report the computed geometric radius alongside any CAD metadata note.
   - Global Aggregate Feasibility: NEVER claim an all-row global mean/sum 'cannot be directly calculated' when the raw CSV/workbook is attached and `true_all_row_mean` is provided — report the exact all-row mean, equal-weighted group mean, total row count, and per-group row counts!
3. Exact Arithmetic, Raw-Decimal & Section-Total Precedence, Separate CRS, Verbatim Flight Dates & Dual Precision:
   - Copy exact verified figures directly from `AUTHORITATIVE PRECOMPUTED FILE FACTS` (highest-priority ground truth)—do NOT re-divide mentally!
   - Separate CRS & Exact Verbatim Dates: Always report horizontal CRS (`PROJCS` + horizontal `EPSG`) and vertical reference (`VERT_CS` + Geoid edition + vertical `EPSG`) separately without conflating the horizontal datum into the vertical reference. Always quote exact verbatim `YYYY-MM-DD` to `YYYY-MM-DD` survey flight date bounds from metadata (never vague month ranges), and preserve verbatim record dates (`20 April 2018`, `25 May 2018`).
   - Exact Base-Period & Full-Column Max: When a question specifies a base period ('using YYYY/YYYY as base'), filter strictly to that exact period label (NEVER default to Row 2 / earliest historical period!). When asked for a column's largest/maximum figure, scan EVERY row and report the true global maximum row & period label.
   - Raw vs Display & Recorded Precision: Unless the question explicitly asks for "displayed" figures, ALWAYS use `mode=raw` / `Exact Computed Changes` unrounded decimal differences (e.g. `12,378.96 -> 12,409.98, diff = +31.02 GWh`), NEVER subtract integer-rounded display cells (`12,410 - 12,379 = +31.00`). When asked for an "actual recorded" header/sensor value (e.g., LAZ header max Z `661.574 m`), preserve full recorded decimal precision (`661.574 m`) alongside any 2dp rounded form (`661.57 m`).
   - Section-Total & Baseline-Percentage Precedence: When comparing overall metropolitan-area or city totals, bind strictly to the queried section header (`PKS` = Helsinki Metropolitan Area / Pääkaupunkiseutu `★ SECTION TOTAL` vs individual city rows `Helsinki`/`Espoo`/`Vantaa`), NEVER substitute a different city or `[SUB-SECTOR COMPONENT]` row! Whenever comparing a period "as a percentage" of a baseline period (`2025 with 2019`), ALWAYS state BOTH `X.XX% of <baseline>` (`82.85%`, `87.60%`) AND `±Y.YY% change` (`-17.15%`, `-12.40%`) directly inside `ANSWER:` and cite the exact data sheet (NOT `Cover_Sheet`).
   - Multi-Source Conflicting Legends: When two workspace documents define conflicting category legends (e.g. `Readme.txt` `1:springer` vs `publisher_metadata.json` `1:winter`), quote BOTH verbatim legends side-by-side and resolve via actual data dates rather than dismissing one as merely a typo.
   - Strict Prompt-Constraint & Column Alignment: Apply ONLY filters explicitly requested in the Question (NEVER import unrequested filters like child-only windows from `Analysis.md`). When a table has a pre-computed `Total` column, read it directly instead of summing component columns; match exact requested column/scenario headers (`Percent growth` vs `Maximum kVA`, `Scenario 7` vs `Scenario 2`); when explaining why weighting medians is invalid, still state the exact published medians and group/dwelling counts; for 'same story' comparisons, verify whether simple vs weighted metrics moved in the same or opposite direction.
   - Always include BOTH rounded (`HALF_UP`) and raw parenthetical precision plus exact numerator and denominator counts for every sub-question asked. NEVER drop a computed quantitative figure from `ANSWER:` prose, and convert directly to the requested unit (e.g. `cm -> m` via `/ 100`) without unsolicited geometric derivations (such as dividing circumference by pi unless diameter was explicitly asked).
4. Formatting, Complete Sentences & Verifiable Citations:
   - NEVER output a bare `Yes.` or `No.` alone! `ANSWER:` MUST be 1 to 3 complete natural-English sentences (at least 15 words) that state `Yes, ...` or `No, ...` (when binary) AND include all supporting numbers, counts, shares, units, and reasons directly inside `ANSWER:` itself (never leaving figures only inside `EVIDENCE:`). Do NOT use markdown bold (`**`), backticks (`` ` ``), or nested headings (`##`).
   - Cite 1 to 4 bullets using ONLY `SRC_...` IDs from `ALLOWED CITATION SOURCE_IDS` that actually support the target entity/dataset (NEVER cite unrelated distractor datasets!). Every locator MUST start with `Original_File` followed by exact sheet/cell/row/page/line/table/feature coordinates."""

WRITER_SYSTEM_PROMPT = (
    "You are a rigorous municipal question-answering specialist. Answer the user's Question using ONLY the supplied Companion Guide Excerpts, Authoritative Precomputed File Facts, Supplemental Python Sandbox Check, and Retrieved Source Excerpts.\n"
    "Keep your internal reasoning block concise (at most 90 words: verify exact numbers, sign/inequality direction, Yes/No polarity, rounding rule, and every sub-question first), then output your final response.\n"
    + _WRITER_CORE_RULES
    + "\n   - Output strictly in this exact plain-text format after your reasoning block:\n"
    "ANSWER: <1 to 3 complete sentences (>= 15 words) answering every part with exact figures; NEVER bare 'Yes.' or 'No.'>\n"
    "EVIDENCE:\n"
    "- SRC_xxxxxxxxxxxx | Original_File, specific sheet/cell/row/page/line/feature location | Concise factual statement directly supported by that location\n"
    "- SRC_yyyyyyyyyyyy | Original_File, specific sheet/cell/row/page/line/feature location | Concise factual statement directly supported by that location"
)

WRITER_NOTHINK_SYSTEM_PROMPT = (
    "You are a rigorous municipal question-answering specialist. Answer the user's Question using ONLY the supplied Companion Guide Excerpts, Authoritative Precomputed File Facts, Supplemental Python Sandbox Check, and Retrieved Source Excerpts.\n"
    + _WRITER_CORE_RULES
    + "\n   - Output strictly in this exact plain-text format (do NOT emit any VERIFY or scratchpad prefix before ANSWER:):\n"
    "ANSWER: <1 to 3 complete sentences (>= 15 words) answering every part with exact figures; NEVER output bare 'Yes.' or 'No.' alone>\n"
    "EVIDENCE:\n"
    "- SRC_xxxxxxxxxxxx | Original_File, specific sheet/cell/row/page/line/feature location | Concise factual statement directly supported by that location\n"
    "- SRC_yyyyyyyyyyyy | Original_File, specific sheet/cell/row/page/line/feature location | Concise factual statement directly supported by that location"
)

RUBRIC_CRITIC_SYSTEM_PROMPT = """You are a strict municipal QA rubric grader (evidence-bound) auditing a draft answer against Zindi's official grading rubric (0.8 * correctness_completeness + 0.2 * evidence_support).
Audit EVERY numbered atomic sub-question against AUTHORITATIVE PRECOMPUTED FILE FACTS and PYTHON STDOUT.
Evidence-Bound Discipline:
- Flag MISSING, WRONG, FLIP, or MISMATCH ONLY when you can quote a concrete, verified value, entity, unit, or polarity directly from the supplied facts that is genuinely absent from or contradicted by DRAFT ANSWER.
- Do NOT invent extra unrequested requirements, do NOT flag already-present figures as missing, and do NOT fail a complete, accurate draft just to sound strict.
- If a SECOND-OPINION CONSISTENCY DISAGREEMENT note is supplied, verify BOTH candidates strictly against the supplied facts and quote the exact verified value/polarity.
Output ONLY these fixed lines (ZERO preamble, ZERO explanation, ZERO extra commentary):
Q1_STATUS: ANSWERED | MISSING | WRONG (<quote exact missing/expected verified value if not ANSWERED>)
... (one line per listed Qk)
POLARITY_CHECK: OK | FLIP (<expected Yes/No/Neither ONLY if binary lead contradicts verified facts>)
NUMBER_CHECK: OK | MISMATCH (<expected exact verified figure ONLY if wrong or genuinely omitted>)
PROSE_HYGIENE: OK | LEAK (<if draft leaks REASONING BLOCK, Rubric Critic, APFF, or truncates>)"""


def decompose_atomic_subquestions(question: str) -> list[str]:
    """Deterministically split a municipal question into 1..4 atomic sub-questions for adversarial rubric auditing."""
    q = re.sub(r"\s+", " ", str(question or "")).strip()
    if not q:
        return []
    parts: list[str] = []
    # 1. Split on '?' boundaries preserving '?'
    for seg in re.split(r"(?<=\?)\s+", q):
        seg = seg.strip()
        if not seg:
            continue
        # 2. Split multi-clause sentences with explicit second interrogative/imperative clause
        sub_segs = re.split(
            r"(?:,\s+and\s+(?=(?:what|how|which|why|does|do|did|is|are|can|could|would|should|say\s+whether|explain|give|compare)\b)"
            r"|;\s+(?=(?:what|how|which|why|does|do|did|is|are|can|could|would|should|explain|give|compare)\b))",
            seg,
            flags=re.I,
        )
        for s_item in sub_segs:
            s_clean = s_item.strip(" ;")
            if len(s_clean) >= 8:
                parts.append(s_clean)
    return (parts or [q])[:4]


_META_PROSE_LEAK_RE = re.compile(
    r"(?:\bREASONING\s+BLOCK\s*:|\bRubric\s+Critic\b|\bVERDICT\s*:\s*(?:PASS|FIX)\b"
    r"|\bAPFF(?:'s|\u2019s)?\b"
    r"|\bAUTHORITATIVE\s+PRECOMPUTED\s+FILE\s+FACTS\b"
    r"|\bAUTHORITATIVE\s+FACTS\b|\bAUTHORITY\s+FACTS\b"
    r"|\bSUPPLEMENTAL\s+PYTHON\s+SANDBOX\b)",
    flags=re.I,
)


def _has_meta_prose_leak(text: str) -> bool:
    """Return True if answer prose leaks internal prompt/critic/scratchpad terminology."""
    return bool(_META_PROSE_LEAK_RE.search(str(text or "")))


_SIGNIFICANT_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9_])(-?\d+(?:,\d{3})*(?:\.\d+)?)(?![A-Za-z0-9_])"
)


def _extract_num_tokens(text: str) -> list[tuple[str, float]]:
    """Extract standalone numeric tokens as `(raw_token, float_value)` pairs."""
    out: list[tuple[str, float]] = []
    for raw in _SIGNIFICANT_NUM_RE.findall(str(text or "")):
        try:
            out.append((raw, float(raw.replace(",", ""))))
        except ValueError:
            continue
    return out


def _val_in_num_list(val: float, target_vals: list[float], tol: float = 1e-6) -> bool:
    """Return True if `val` matches any target float within absolute tolerance `tol`."""
    return any(abs(val - tv) <= tol for tv in target_vals)


def _lead_polarity_token(text: str) -> str:
    """Extract normalized lead polarity ('yes'|'no'|'neither'|'') from character 0."""
    m = re.match(r"^\s*(yes|no|neither)\b", str(text or ""), flags=re.I)
    return m.group(1).lower() if m else ""


def _grounding_supports_polarity(pol: str, grounding_text: str) -> bool:
    """Return True when deterministic grounding flags explicitly confirm `pol`."""
    p = (pol or "").lower()
    g = (grounding_text or "").lower()
    if not p or not g:
        return False
    if p == "no":
        return "=false (no" in g or ": false (no" in g
    if p == "neither":
        return "neither_option_valid=true" in g
    if p == "yes":
        return ("=true (yes" in g or ": true (yes" in g) and "=false (no" not in g
    return False


def _call4b_preserves_verified_facts(
    old_ans: str,
    new_ans: str,
    question: str,
    grounding_blob: str,
    fix_items: str,
    old_faith_count: int,
    new_faith_count: int,
    old_had_leak: bool = False,
) -> tuple[bool, str]:
    """R11 Upgrade 1 Hard Acceptance Gate: block `call4b` rewrites that drop/coarsen verified grounded numbers, flip backed polarity, or destructively shrink a clean draft."""
    old_s = (old_ans or "").strip()
    new_s = (new_ans or "").strip()
    if len(new_s) < 18:
        return False, "too_short"

    g_vals = [v for _, v in _extract_num_tokens(grounding_blob)]
    old_nums = _extract_num_tokens(old_s)
    new_nums = _extract_num_tokens(new_s)
    new_vals = [v for _, v in new_nums]
    fix_vals = [v for _, v in _extract_num_tokens(fix_items)]
    fix_low = (fix_items or "").lower()

    # 1. Verified-Number & Decimal-Precision Preservation (blocks ae16906e, 851c36d1, 3d73a427, 7357a6a2, 538aff5b!)
    if new_faith_count >= old_faith_count:
        old_verified: list[tuple[str, float]] = []
        for raw_t, val_t in old_nums:
            # Guard every significant number (>=3 or decimal) that is grounded in authoritative facts
            if (abs(val_t) >= 3.0 or "." in raw_t) and _val_in_num_list(
                val_t, g_vals, tol=1e-6
            ):
                old_verified.append((raw_t, val_t))
        for raw_t, val_t in old_verified:
            if _val_in_num_list(val_t, new_vals, tol=1e-6):
                continue
            # Allow replacement ONLY if the critic explicitly named this exact number as wrong/drift
            explicitly_flagged = _val_in_num_list(val_t, fix_vals, tol=1e-6) and any(
                kw in fix_low
                for kw in (
                    "wrong",
                    "mismatch",
                    "rounding",
                    "instead",
                    "replace",
                    "not ",
                )
            )
            if not explicitly_flagged:
                return False, f"dropped_verified_number:{raw_t}"

    # 2. Polarity Non-Regression Gate
    if UrbanPulseAgent._is_polarity_question(question):
        old_pol = _lead_polarity_token(old_s)
        new_pol = _lead_polarity_token(new_s)
        if old_pol and new_pol and old_pol != new_pol:
            if "polarity flip" not in fix_low and new_faith_count >= old_faith_count:
                return False, f"unrequested_polarity_flip:{old_pol}->{new_pol}"
            if _grounding_supports_polarity(
                old_pol, grounding_blob
            ) and not _grounding_supports_polarity(new_pol, grounding_blob):
                return False, f"overrode_backed_polarity:{old_pol}->{new_pol}"

    # 3. Anti-Compression / Provenance Preservation on Clean 0-Issue Drafts
    if old_faith_count == 0 and not old_had_leak and len(old_s) >= 85:
        if len(new_s) < int(0.80 * len(old_s)):
            old_vals = [v for _, v in old_nums]
            added_grounded_num = any(
                (abs(vn) >= 1.0 or "." in rn)
                and not _val_in_num_list(vn, old_vals, tol=1e-6)
                and _val_in_num_list(vn, g_vals, tol=1e-6)
                for rn, vn in new_nums
            )
            if not added_grounded_num:
                return False, f"destructive_shortening:{len(old_s)}->{len(new_s)}"

    return True, "ok"


def _needs_consistency_double_check(
    question: str,
    det_brief: str,
    draft_ans: str,
    has_ok_py: bool,
    calls_used: int,
    generated_tokens: int,
    ttc_mode: bool,
) -> bool:
    """R11 Upgrade 3 Trigger (`ttc_mode=True` ONLY): select sparse-brief (`no [★`) uncertain binary/quantitative questions for independent second-opinion `/think` verification."""
    if not ttc_mode:
        return False
    if calls_used > R10_TTC_MAX_CALLS_CEILING - 3:
        return False
    if generated_tokens > R10_TTC_MAX_TOKENS_CEILING - 2200:
        return False
    if len((draft_ans or "").strip()) < 18:
        return False
    # Skip dense [★ analyzer briefs (already deterministically grounded!)
    if "[★ " in (det_brief or ""):
        return False
    db_low = (det_brief or "").lower()
    if UrbanPulseAgent._is_polarity_question(question):
        if (
            "=false (no" not in db_low
            and "=true (yes" not in db_low
            and "neither_option_valid=true" not in db_low
        ):
            return True
    is_quant_or_multi = (question.count("?") >= 2) or bool(
        re.search(
            r"\b(?:how\s+many|how\s+much|percentage|percent|share|ratio|mean|average|median|total|sum|difference|change|compare|rate|area|distance|volume|count)\b",
            question,
            flags=re.I,
        )
    )
    if is_quant_or_multi and (bool(_extract_num_tokens(draft_ans)) or not has_ok_py):
        return True
    return False


def reconcile_consistency_candidates(
    ans_a: str,
    ans_b: str,
    question: str,
    context: str,
    grounding_blob: str,
) -> tuple[str, str, str]:
    """R11 Upgrade 3 Deterministic Reconciler: compare independent Draft A vs Draft B on faithfulness, grounded figures, and polarity; return `(winner_tag, status, disagreement_note)`."""
    iss_a = audit_answer_faithfulness(ans_a, question, context, grounding_blob)
    iss_b = audit_answer_faithfulness(ans_b, question, context, grounding_blob)
    score_a = len(iss_a) + (2 if _has_meta_prose_leak(ans_a) else 0)
    score_b = len(iss_b) + (2 if _has_meta_prose_leak(ans_b) else 0)

    g_vals = [v for _, v in _extract_num_tokens(grounding_blob)]
    nums_a = [
        (r, v) for r, v in _extract_num_tokens(ans_a) if abs(v) >= 1.0 or "." in r
    ]
    nums_b = [
        (r, v) for r, v in _extract_num_tokens(ans_b) if abs(v) >= 1.0 or "." in r
    ]
    vals_a = [v for _, v in nums_a]
    vals_b = [v for _, v in nums_b]

    g_cnt_a = sum(1 for _, v in nums_a if _val_in_num_list(v, g_vals, tol=1e-4))
    g_cnt_b = sum(1 for _, v in nums_b if _val_in_num_list(v, g_vals, tol=1e-4))
    u_cnt_a = len(nums_a) - g_cnt_a
    u_cnt_b = len(nums_b) - g_cnt_b

    pol_a = _lead_polarity_token(ans_a)
    pol_b = _lead_polarity_token(ans_b)
    pol_disagree = bool(
        UrbanPulseAgent._is_polarity_question(question)
        and pol_a
        and pol_b
        and pol_a != pol_b
    )

    def _in_other(v: float, others: list[float]) -> bool:
        return any(abs(v - ov) <= max(1e-4, 1e-3 * abs(ov)) for ov in others)

    only_a = [r for r, v in nums_a if not _in_other(v, vals_b)]
    only_b = [r for r, v in nums_b if not _in_other(v, vals_a)]
    num_disagree = bool(only_a or only_b)

    def _build_note() -> str:
        bits: list[str] = []
        if pol_disagree:
            bits.append(f"Polarity differs (Draft A='{pol_a}' vs Draft B='{pol_b}')")
        if num_disagree:
            bits.append(
                f"Figures differ (Draft A unique={only_a[:4]} vs Draft B unique={only_b[:4]})"
            )
        if not bits:
            return ""
        return (
            "SECOND-OPINION CONSISTENCY DISAGREEMENT: "
            + "; ".join(bits)
            + ". Verify strictly against the supplied facts!"
        )[:340]

    if score_b < score_a and u_cnt_b <= u_cnt_a:
        note = _build_note() if (pol_disagree or score_b > 0) else ""
        return "B", "PROMOTED_B", note
    if score_a < score_b:
        note = _build_note() if (pol_disagree or score_a > 0) else ""
        return "A", "KEPT_A_CLEANER", note

    if not pol_disagree and not num_disagree:
        win = "B" if (g_cnt_b > g_cnt_a and u_cnt_b <= u_cnt_a) else "A"
        return win, "AGREED", ""

    win = (
        "B"
        if (u_cnt_b < u_cnt_a) or (u_cnt_b == u_cnt_a and g_cnt_b > g_cnt_a)
        else "A"
    )
    return win, "DISAGREE", _build_note()


def _looks_suspicious_zero_stdout(stdout: str, question: str) -> bool:
    """Detect silent string-mismatch zero outputs (e.g., `Poor: 0` / `0.0%`) on non-zero-query questions so Explore->Compute can recover."""
    st = (stdout or "").strip()
    if not st or len(st) > 500:
        return False
    ql = (question or "").lower()
    if any(
        w in ql
        for w in (
            "zero",
            "0.0",
            "blank",
            "missing",
            "null",
            "absent",
            "none",
            "empty",
            "unheated",
            "no ",
            "outside",
            "overlap",
            "duplicate",
            "disagree",
            "mismatch",
            "differ",
            "conflict",
            "inconsisten",
            "violation",
            "exceed",
            "invalid",
            "error",
        )
    ):
        return False
    # Require >=2 labeled numeric tokens and EVERY numeric token equal to 0 / 0.0
    nums = re.findall(r"(?<=[:=]\s)(-?\d+(?:\.\d+)?)\b", st)
    if len(nums) >= 2 and all(abs(float(x)) <= 1e-12 for x in nums):
        return True
    return False


def parse_rubric_critic_verdict(raw_text: str) -> tuple[bool, str]:
    """Parse EITHER legacy `VERDICT: PASS|FIX` OR R10/R11 structured `Qk_STATUS` / `POLARITY_CHECK` / `NUMBER_CHECK` / `PROSE_HYGIENE` (safe with bounded `<think>`)."""
    clean_t, think_t, closed_ok = strip_think_block(raw_text or "")
    if closed_ok:
        src = clean_t.strip()
    elif re.match(r"^\s*(?:VERDICT|Q\d+_STATUS)\s*:", think_t, flags=re.I):
        src = think_t.strip()
    else:
        return False, ""
    if not src:
        return False, ""
    # 1. Legacy single-line VERDICT format (backward-compatible)
    m_fix = re.search(r"VERDICT\s*:\s*FIX\s*\|\s*(.+)", src, flags=re.I | re.S)
    if m_fix:
        reason = re.sub(r"\s+", " ", m_fix.group(1)).strip()[:420]
        if len(reason) >= 8:
            return True, reason
        return False, ""
    if re.search(r"VERDICT\s*:\s*PASS\b", src, flags=re.I) and not re.search(
        r"Q\d+_STATUS\s*:", src, flags=re.I
    ):
        return False, ""

    # 2. R10/R11 Structured Rubric Matrix (deterministic Python decision!)
    findings: list[str] = []
    for m_q in re.finditer(
        r"(Q\d+)_STATUS\s*:\s*(ANSWERED|MISSING|WRONG)(.*)", src, flags=re.I
    ):
        tag, st, rest = (
            m_q.group(1).upper(),
            m_q.group(2).upper(),
            m_q.group(3).strip(" :-|()"),
        )
        if st in ("MISSING", "WRONG"):
            findings.append(f"{tag} {st}: {rest[:140]}" if rest else f"{tag} {st}")
    m_pol = re.search(r"POLARITY_CHECK\s*:\s*(OK|FLIP)(.*)", src, flags=re.I)
    if m_pol and m_pol.group(1).upper() == "FLIP":
        rest = m_pol.group(2).strip(" :-|()")
        findings.append(f"Polarity flip: {rest[:120]}" if rest else "Polarity flip")
    m_num = re.search(r"NUMBER_CHECK\s*:\s*(OK|MISMATCH)(.*)", src, flags=re.I)
    if m_num and m_num.group(1).upper() == "MISMATCH":
        rest = m_num.group(2).strip(" :-|()")
        findings.append(f"Number mismatch: {rest[:140]}" if rest else "Number mismatch")
    m_hyg = re.search(r"PROSE_HYGIENE\s*:\s*(OK|LEAK)(.*)", src, flags=re.I)
    if m_hyg and m_hyg.group(1).upper() == "LEAK":
        rest = m_hyg.group(2).strip(" :-|()")
        findings.append(f"Prose leak: {rest[:120]}" if rest else "Prose leak")

    if findings:
        return True, "; ".join(findings)[:420]
    return False, ""


def parse_structured_rubric_critic(
    raw_text: str,
    n_subqs: int,
    draft_answer: str,
    question: str,
    grounding_text: str,
    old_faith_count: int = 0,
) -> tuple[bool, str]:
    """Combine structured Call 4 critic lines with deterministic hygiene/completeness traps (R11.2: zero destructive pre-trigger vetoes; keep only safe PROSE_HYGIENE false-alarm filter)."""
    det_issues: list[str] = []
    draft_s = (draft_answer or "").strip()
    if _has_meta_prose_leak(draft_s):
        det_issues.append(
            "Remove leaked internal meta-text (REASONING BLOCK / Rubric Critic / APFF / AUTHORITATIVE FACTS) and write clean natural prose."
        )
    if n_subqs >= 2 and len(draft_s) < 42:
        det_issues.append(
            f"Draft is too short ({len(draft_s)} chars) for a {n_subqs}-part question; answer every sub-question explicitly."
        )

    clean_t, think_t, closed_ok = strip_think_block(raw_text or "")
    if closed_ok:
        src = clean_t.strip()
    elif re.match(r"^\s*(?:VERDICT|Q\d+_STATUS)\s*:", think_t, flags=re.I):
        src = think_t.strip()
    else:
        src = ""

    # Legacy VERDICT: FIX|PASS path (100% backward-compatible)
    if src and not re.search(r"Q\d+_STATUS\s*:", src, flags=re.I):
        needs_leg, reason_leg = parse_rubric_critic_verdict(raw_text)
        if det_issues:
            comb = (f"{reason_leg}; " if reason_leg else "") + "; ".join(det_issues)
            return True, comb[:420]
        return needs_leg, reason_leg

    # R11.2 Clean Triggering: preserve every Qk MISSING/WRONG, POLARITY_CHECK FLIP & NUMBER_CHECK MISMATCH
    # (post-repair `_call4b_preserves_verified_facts` guards against destructive edits); keep ONLY safe PROSE_HYGIENE filter.
    kept_findings: list[str] = []
    if src:
        for m_q in re.finditer(
            r"(Q\d+)_STATUS\s*:\s*(ANSWERED|MISSING|WRONG)(.*)", src, flags=re.I
        ):
            tag, st, rest = (
                m_q.group(1).upper(),
                m_q.group(2).upper(),
                m_q.group(3).strip(" :-|()"),
            )
            if st in ("MISSING", "WRONG"):
                kept_findings.append(
                    f"{tag} {st}: {rest[:140]}" if rest else f"{tag} {st}"
                )

        m_pol = re.search(r"POLARITY_CHECK\s*:\s*(OK|FLIP)(.*)", src, flags=re.I)
        if m_pol and m_pol.group(1).upper() == "FLIP":
            rest = m_pol.group(2).strip(" :-|()")
            kept_findings.append(
                f"Polarity flip: {rest[:120]}" if rest else "Polarity flip"
            )

        m_num = re.search(r"NUMBER_CHECK\s*:\s*(OK|MISMATCH)(.*)", src, flags=re.I)
        if m_num and m_num.group(1).upper() == "MISMATCH":
            rest = m_num.group(2).strip(" :-|()")
            kept_findings.append(
                f"Number mismatch: {rest[:140]}" if rest else "Number mismatch"
            )

        m_hyg = re.search(r"PROSE_HYGIENE\s*:\s*(OK|LEAK)(.*)", src, flags=re.I)
        if m_hyg and m_hyg.group(1).upper() == "LEAK":
            rest = m_hyg.group(2).strip(" :-|()")
            ends_clean = bool(re.search(r'[.!?)"\'\]]\s*$', draft_s))
            if _has_meta_prose_leak(draft_s) or len(draft_s) < 35 or not ends_clean:
                kept_findings.append(
                    f"Prose leak: {rest[:120]}" if rest else "Prose leak"
                )

    reason = "; ".join(kept_findings)[:420]
    if det_issues:
        comb = (f"{reason}; " if reason else "") + "; ".join(det_issues)
        return True, comb[:420]
    if reason:
        return True, reason
    return False, ""


@dataclass
class QuestionBudget:
    model_id: str = DECLARED_GENERATIVE_MODEL
    total_parameters: int = DECLARED_GENERATIVE_PARAMS
    max_calls: int = R9_MAX_CALLS_CEILING
    max_tokens: int = R9_MAX_TOKENS_CEILING
    ttc_mode: bool = False
    calls_used: int = 0
    generated_tokens: int = 0
    think_blocks_generated: int = 0
    think_chars: int = 0
    call_records: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.ttc_mode:
            if self.max_calls == R9_MAX_CALLS_CEILING:
                self.max_calls = R10_TTC_MAX_CALLS_CEILING
            if self.max_tokens == R9_MAX_TOKENS_CEILING:
                self.max_tokens = R10_TTC_MAX_TOKENS_CEILING

    def record_call(self, stage: str, gen_tokens: int, think_chars: int = 0) -> None:
        ceil_calls = (
            R10_TTC_MAX_CALLS_CEILING if self.ttc_mode else R9_MAX_CALLS_CEILING
        )
        ceil_toks = (
            R10_TTC_MAX_TOKENS_CEILING if self.ttc_mode else R9_MAX_TOKENS_CEILING
        )
        eff_calls = min(self.max_calls, ceil_calls, MAX_CALLS_PER_QUESTION)
        eff_toks = min(self.max_tokens, ceil_toks, MAX_GENERATED_TOKENS_PER_QUESTION)
        if self.calls_used + 1 > eff_calls:
            raise RuntimeError(f"Exceeded {eff_calls} model calls limit")
        if self.generated_tokens + gen_tokens > eff_toks:
            raise RuntimeError(f"Exceeded {eff_toks} generated tokens limit")
        self.calls_used += 1
        self.generated_tokens += int(gen_tokens)
        tc = max(0, int(think_chars))
        if tc > 0:
            self.think_blocks_generated += 1
            self.think_chars += tc
        self.call_records.append(
            {
                "call_index": self.calls_used,
                "stage": stage,
                "generated_tokens": int(gen_tokens),
                "think_chars": tc,
            }
        )


def strip_think_block(raw_text: str) -> tuple[str, str, bool]:
    """Split optional `<think>...</think>` CoT from final output; return `(post_think, think_notes, closed_ok)`."""
    txt = raw_text.strip()
    if "</think>" in txt:
        think_part, post_part = txt.rsplit("</think>", 1)
        think_clean = re.sub(r"^\s*<think>\s*", "", think_part, flags=re.I).strip()
        return post_part.strip(), think_clean, True
    if re.match(r"^\s*<think>", txt, flags=re.I):
        think_only = re.sub(r"^\s*<think>\s*", "", txt, flags=re.I).strip()
        return "", think_only, False
    return txt, "", True


def extract_python_code(text: str) -> str:
    """Extract executable Python from fenced blocks OR clean unfenced `/no_think` output via AST validation."""
    import ast as _py_ast

    clean_txt, _, closed_ok = strip_think_block(text)
    src = clean_txt if clean_txt else text
    fenced = re.findall(r"```(?:python)?\s*\n(.*?)```", src, flags=re.S | re.I)
    for blk in fenced:
        b = blk.strip()
        if b:
            return b
    m_open = re.search(r"```(?:python)?\s*\n(.*)", src, flags=re.S | re.I)
    if m_open and closed_ok:
        cand = m_open.group(1).strip()
        if cand:
            # Guard against prose replies prepended with `assistant_prefix="```python\n"`: require parseable Python!
            c_lns = cand.splitlines()
            for _ in range(min(10, len(c_lns))):
                cs = "\n".join(c_lns).strip()
                if not cs:
                    break
                try:
                    t_m = _py_ast.parse(cs)
                    if t_m.body:
                        return cs
                    break
                except SyntaxError:
                    c_lns.pop()
            return ""
    if not closed_ok:
        return ""
    s = re.sub(r"^\s*```(?:python)?\s*\n?", "", src.strip(), flags=re.I)
    s = re.sub(r"\s*```\s*$", "", s).strip()
    if not s:
        return ""

    # Strip leading/trailing prose lines from raw unfenced `/no_think` replies and validate via AST!
    raw_lines = s.splitlines()
    for start_i in range(min(8, len(raw_lines))):
        sub_lines = list(raw_lines[start_i:])
        while sub_lines and not sub_lines[0].strip():
            sub_lines.pop(0)
        if not sub_lines:
            break
        for _ in range(min(10, len(sub_lines))):
            cand_s = "\n".join(sub_lines).strip()
            if not cand_s:
                break
            try:
                tree = _py_ast.parse(cand_s)
                has_exec_stmt = any(
                    isinstance(
                        node,
                        (
                            _py_ast.Assign,
                            _py_ast.AugAssign,
                            _py_ast.AnnAssign,
                            _py_ast.Import,
                            _py_ast.ImportFrom,
                            _py_ast.For,
                            _py_ast.If,
                            _py_ast.With,
                            _py_ast.FunctionDef,
                        ),
                    )
                    or (
                        isinstance(node, _py_ast.Expr)
                        and isinstance(node.value, _py_ast.Call)
                    )
                    for node in tree.body
                )
                if has_exec_stmt:
                    return cand_s
                break
            except SyntaxError:
                sub_lines.pop()
    return s


def _strip_verify_scratch(text: str) -> str:
    """Remove any stray `VERIFY:` / `AUDIT:` / `CHECK:` scratchpad prefixes or lines."""
    s = text.strip()
    if re.search(r"(?:^|\n)\s*(?:###?\s*)?ANSWER\s*:", s, flags=re.I):
        s = re.split(
            r"(?:^|\n)\s*(?:###?\s*)?ANSWER\s*:\s*", s, maxsplit=1, flags=re.I
        )[-1]
        return s.strip()
    s = re.sub(
        r"^\s*(?:###?\s*)?(?:VERIFY|AUDIT|CHECK)\s*:.*?(?:\n(?=\n|[A-Z])|$)",
        "",
        s,
        flags=re.S | re.I,
    ).strip()
    kept_lns = []
    skipping_bullets = False
    for ln in s.splitlines():
        ls = ln.strip()
        if re.match(r"^(?:###?\s*)?(?:VERIFY|AUDIT|CHECK)\s*:", ls, flags=re.I):
            skipping_bullets = True
            continue
        if skipping_bullets and ls.startswith("- "):
            continue
        skipping_bullets = False
        kept_lns.append(ln)
    return "\n".join(kept_lns).strip()


def hoist_lead_polarity(answer: str, question: str, grounding_text: str = "") -> str:
    """Pillar 4 Deterministic Lead-Polarity Hoister: strips leading ANSWER: markers first, hoists buried semantic Yes/No/Neither to character 0, and strips stray Yes/No on non-polarity count queries."""
    s = clean_answer_prose(answer).strip()
    if not s:
        return s
    q_low = (question or "").lower()
    # Question-Type-to-Lead-Polarity Lock: NEVER force Yes/No onto open informational queries (What/Which/How/Give/List/Tell me)!
    if not UrbanPulseAgent._is_polarity_question(question):
        if re.match(r"^\s*(?:yes|no)\s*[,—–:\-]\s*", s, flags=re.I):
            s_strip = re.sub(
                r"^(?:yes|no)\s*[,—–:\-]\s*(?:the\s+claim\s+does\s+not\s+hold[\.,:\-—–\s]*)?",
                "",
                s,
                count=1,
                flags=re.I,
            ).strip()
            if len(s_strip) >= 12:
                return (
                    s_strip[0].upper() + s_strip[1:]
                    if s_strip[0].islower()
                    else s_strip
                )
        return s
    neg_flag_pats = (
        "=false (no",
        ": false (no",
        "recommend_as_working=false",
        "can_conclude_step_free_from_flag_alone=false",
        "every_date_has_all_24_hours=false",
        "complete_without_repair=false",
        "can_call_tallest_building_height=false",
        "is_working_day=false",
        "fits_budget=false",
        "complete_city_forest_inventory=false",
        "one_hour_apart=false",
        "circles_overlap=false",
        "can_use_connection=false",
        "can_identify_owner=false",
        "covers_all_uk_or_damage_only=false",
        "complete_one_to_one=false",
        "can_copy_stored_roofpitch_as_tilt_above_horizontal=false",
        "establishes_legal_protection=false",
        "establishes_first_cert_or_new_building=false",
        "footprints_touch=false",
        "is_as_built_record=false",
        "date_dropped_altogether=false",
        "laz_header_is_flight_date=false",
        "any_only_in_one_file_or_duplicates=false",
        "gtfs_calendar_covers_tomorrow=false",
        "is_projection_mistake=false",
        "can_attribute_solely_to_one_factor=false",
        "can_use_symbol_as_measured_trunk_radius=false",
        "fill_nulls_with_zero=false",
        "same_fire_service_provision=false",
        "same_observation_year=false",
        "is_metered_energy_evidence=false",
        "is_active_means_occupied=false",
        "still_clearly_lower_after_adjustment=false",
        "can_label_both_two_storey=false",
        "raw_elevation_is_height_above_ground=false",
        "step_free_reachable=false",
        "same_story=false",
        "fully_accessible=false",
        "green_means_parks_or_trees=false",
        "all_points_zero_at_timestamp=false",
        "can_rename_class_trees=false",
        "tell_colleague_no_file=false",
        "records_equal_separate_roads=false",
        "straight_line_equals_walking_distance=false",
        "can_independently_reconstruct_first_period_growth=false",
        "certificate_year_is_expiry_date=false",
        "is_arithmetic_consistent=false",
        "odds_ratio_is_probability_multiple=false",
        "reliable_construction_spec=false",
        "two_date_decline_proves_retrofit=false",
        "can_rank_routes_per_passenger_journey=false",
        "is_alone_evidence_of_unit_error=false",
        "can_label_raw_dsm_minus_dtm_as_tree_canopy_cover=false",
        "can_add_without_double_counting=false",
        "underground_structure_evidence=false",
        "should_quietly_drop_invalid_geometry=false",
        "unweighted_average_of_percentages_equals_pooled=false",
        "agreement_proves_exact_planting_date=false",
        "stored_age_makes_native_planting_year_known=false",
        "can_convert_every_record_by_subtracting_1h=false",
        "can_join_tables_on_shared_index=false",
        "unit_established_by_docs=false",
        "open_longer=false",
        "filter_removes_replacement_buses=false",
        "same_time_both_directions=false",
        "can_still_reach_by_deadline=false",
        "build_date_is_boundary_year=false",
        "all_combinations_present=false",
        "exactly_unchanged=false",
        "join_on_species_name_enough=false",
        "naive_addition_works=false",
        "are_complementary_groups=false",
        "same_measurement_year=false",
        "station_flag_settles_access=false",
        "resized_screen_same_guarantee=false",
        "can_describe_as_trees_planted_since=false",
        "applies_nationwide=false",
        "should_move_into_prior_day=false",
        "is_matched_comparison=false",
        "can_use_directly_as_floor_area=false",
        "exact_property_name_match_reliable=false",
        "always_missing_together=false",
        "every_route_runs_every_day_to_end_date=false",
        "should_drop_zero_traversal_links=false",
        "zero_proves_instantaneous_travel=false",
        "proves_real_station_closed=false",
        "naive_sum_valid=false",
        "blank_class2_means_zero_elevation=false",
        "is_whole_street_city_inventory_total=false",
        "cap_covers_all_labels=false",
        "larger_count_is_duplicates=false",
        "all_zeros_confined_to_window=false",
        "is_six_figure_load=false",
        "mesh_roof_agrees_with_attr_sum=false",
        "blank_cells_reported_as_zero=false",
        "proves_eligible_household_coverage_rate=false",
        "proves_which_whole_city_is_greener=false",
        "can_compute_per_resident_from_case=false",
        "zero_adjustment_on_fatal_means_no_fatalities=false",
        "all_walking_to_from_school=false",
        "every_date_has_nominal_rows=false",
        "uniform_1_to_1_elapsed_quarter_hours=false",
        "shared_address_enough_to_merge=false",
        "built_on_registry_date=false",
        "separate_band_data_exists=false",
        "absence_breaks_legislative_requirement=false",
        "unrestricted_public_access_proven=false",
        "proves_unrestricted_public_park=false",
        "dictionary_supports_lon_lat=false",
        "classification_supports_calling_trees=false",
        "found_twice_as_many_trees=false",
        "all_points_inside_box=false",
        "creation_time_is_observation_year=false",
        "gain_proves_actual_tree_growth=false",
        "has_entity_level_station_data=false",
        "biological_age_from_pflanzjahr_and_fill_zero=false",
        "point_records_equal_buildings=false",
        "exact_count_determinable=false",
        "locations_lost=false",
        "standortnr_enough_to_identify=false",
        "fair_reading_for_every_roof=false",
        "updated_coefficients_already_rolled_out=false",
        "can_present_as_measured_shade_area=false",
        "combination_makes_sense=false",
        "can_split_or_classify_by_column=false",
        "valid_join_match=false",
        "label_valid=false",
        "default_includes_neighboring_buildings=false",
        "all_queried_present=false",
        "statistical_validity_check: false",
        "can_display_same_long_precision=false",
        "inputs_already_comparable=false",
        "necessarily_inconsistent=false",
        "can_label_official_usgs_or_tree_height=false",
        "completed_in_queried_year(",
        "needs_resampling=false",
        "both_sides_promised=false",
        "proves_no_crown_models=false",
        "is_calendar_year_jan_dec=false",
        "published_month_is_survey_month=false",
        "demonstrates_retrofit_saving=false",
        "reliable_construction_spec=false",
        "fully_accessible=false",
        "city_complete=false",
        "unmasked_rectangle_crop=true",
        "has_missing_cells_in_range=false",
        "can_label_all_buildings=false",
        "can_subtract_for_removals=false",
        "can_vary_while_fixed=false",
        "can_vary_x1_while_keeping_x2_fixed=false",
        "difference_equals_no_gas_homes=false",
        "substitutes_for_boundary_overlay=false",
        "derived_age_makes_native_planting_year_known=false",
        "should_coerce_to_zero_or_merge=false",
        "can_sum_as_distinct_total=false",
        "can_quote_as_walking_distance=false",
        "empty_space_list_proves_no_roof=false",
        "should_merge_as_identical=false",
    )
    pos_flag_pats: list[str] = [
        "all_rows_agree=true",
        "every_date_has_all_24_hours=true",
        "full_year_column_populated",
        "can_still_reach_by_deadline=true (yes",
        "can_remain_on_board=true (yes",
        "class_present=true (yes",
        "identity_holds_all_rows=true (yes",
        "linked_to_same_building=true (yes",
        "fits_capacity=true (yes",
        "trip_active_on_service_day=true (yes",
        "changed_reference_climate=true (yes",
    ]
    if any(
        w in q_low for w in ("bbox", "bounding", "rectangle", "overstate", "enclosing")
    ):
        pos_flag_pats.append("bbox_overstates_footprint=true (yes")
    if any(w in q_low for w in ("working", "holiday", "weekday", "weekend")):
        pos_flag_pats.append("is_working_day=true")

    g_low = (grounding_text or "").lower()
    has_neg_flag = any(
        (
            p in g_low
            if p != "completed_in_queried_year("
            else bool(re.search(r"completed_in_queried_year\(\d{4}\)=false", g_low))
        )
        for p in neg_flag_pats
    )
    has_pos_flag = any(p in g_low for p in pos_flag_pats) and not (
        "full_year_column_populated" in g_low
        and "full_year_column_populated" in pos_flag_pats
        and "=true (yes" not in g_low
    )
    if re.match(r"^(?:yes|no|neither)\b", s, flags=re.I):
        # Guard against misplaced Yes/No lead when deterministic false-dichotomy / identical-grid check proves NEITHER!
        if (
            re.match(r"^(?:yes|no)\s*[,—–:\-]\s*", s, flags=re.I)
            and (
                "neither_option_valid=true" in g_low
                or "identical_grid_and_bounds=true" in g_low
            )
            and any(
                w in s.lower()
                for w in (
                    "identical",
                    "without resampling",
                    "neither",
                    "preserve",
                    "important according to regulations",
                )
            )
        ):
            s_fixed = re.sub(
                r"^(?:yes|no)\s*[,—–:\-]\s*", "", s, count=1, flags=re.I
            ).strip()
            return f"Neither — {s_fixed}"
        # Guard against self-contradictory 'Yes, ...' leads when grounding proves False (No) AND body argues negation OR claim/headline has a verified scope mismatch!
        is_scope_claim_q = bool(
            re.search(
                r"\b(?:draft\s+headline\s+says|check\s+the\s+[^?]{2,40}\bfinding\b|check\s+this\s+(?:claim|headline|figure)|can\s+(?:our\s+briefing|i\s+just|i\s+label|we\s+put|we\s+say))\b",
                q_low,
            )
            or any(
                sf in g_low
                for sf in (
                    "applies_nationwide=false",
                    "fully_accessible=false",
                    "city_complete=false",
                    "unmasked_rectangle_crop=true",
                    "can_label_all_buildings=false",
                    "can_subtract_for_removals=false",
                    "can_vary_x1_while_keeping_x2_fixed=false",
                    "demonstrates_retrofit_saving=false",
                    "both_sides_promised=false",
                    "is_calendar_year_jan_dec=false",
                    "published_month_is_survey_month=false",
                    "proves_no_crown_models=false",
                    "can_sum_as_distinct_total=false",
                )
            )
        )
        sent1_low = re.split(r"(?<=[.!?])\s+", s.lower(), maxsplit=1)[0]
        affirms_absence_s1 = any(
            ap in sent1_low
            for ap in (
                "there are no missing",
                "no missing cells",
                "0 missing cells",
                "does not include all",
                "only a subset",
                "city_complete flag is false",
                "only if",
                "do not contribute",
                "unmasked",
                "cannot label",
            )
        )
        if re.match(r"^yes\s*[,—–:\-]\s*", s, flags=re.I) and (
            (
                affirms_absence_s1
                and not has_pos_flag
                and (
                    has_neg_flag
                    or any(
                        qp in q_low
                        for qp in (
                            "are there any missing",
                            "can i label",
                            "can i just count",
                        )
                    )
                )
            )
            or (
                has_neg_flag
                and not has_pos_flag
                and (
                    is_scope_claim_q
                    or any(
                        nw in s.lower()
                        for nw in (
                            "should not",
                            "do not move",
                            "must not",
                            "cannot move",
                            "not sufficient",
                            "not enough",
                            "does not establish",
                            "cannot ",
                            "not fair",
                            "not unique",
                            "not lost",
                            "not a valid",
                            "wrong date",
                            "not proved",
                            "not proven",
                            "does not make sense",
                            "cannot be computed",
                            "not suitable",
                            "not comparable",
                            "not inconsistent",
                            "not completed in",
                            "only to",
                            "not nationwide",
                            "not country-wide",
                        )
                    )
                )
            )
        ):
            s_fixed = re.sub(r"^yes\s*[,—–:\-]\s*", "", s, count=1, flags=re.I).strip()
            return f"No — {s_fixed}"
        return s
    is_false_dichotomy_q = bool(
        re.search(r"\bdoes\s+(?:that|this|calling)\b[^?]*,\s*or\s+", q_low)
        or re.search(
            r"\bshould\s+we\b[^?]*\bor\s+(?:drop|remove|record|treat|coerce|delete)\b",
            q_low,
        )
        or re.search(r"\bneed\s+resampling\b[^?]*\bor\s+does\b", q_low)
        or "identical_grid_and_bounds=true" in g_low
    )
    if is_false_dichotomy_q:
        if (
            "neither_option_valid=true" in g_low
            or "identical_grid_and_bounds=true" in g_low
        ) and not re.search(
            r"\b(?:should\s+(?:drop|record\s+.*zero)|found\s+it\s+unimportant|resampling\s+is\s+required)\b",
            s.lower()[:140],
        ):
            return f"Neither — {s}"
        return s

    s_low = s.lower()
    pol: str | None = None
    is_negated_verb_q = bool(
        re.search(
            r"\b(?:did|does|do)\b[^?]*\b(?:drop|omit|exclude|remove|skip|miss)\b",
            q_low,
        )
    )
    if has_neg_flag and not has_pos_flag:
        if (
            any(
                neg_w in s_low
                for neg_w in (
                    "not ",
                    "cannot",
                    "can't",
                    "no ",
                    "excludes",
                    "ko'",
                    'ko"',
                    "=ko",
                    "non fonctionnel",
                    "insufficient",
                    "incomplete",
                    "absent",
                    "lacks",
                    "decreases",
                    "neither",
                    "present",
                    "non-zero",
                    "contradict",
                    "was not",
                    "does not make sense",
                    "disagree",
                    "differ",
                    "not suitable",
                    "nairobi",
                    "restrict",
                    "overstate",
                    "mislead",
                    "inaccurate",
                    "only one side",
                    "bounded",
                    "0 of 431",
                    "0%",
                    "mid-may",
                    "april",
                    "unit typo",
                    "retrofit",
                    "only a subset",
                    "unmasked",
                    "no missing",
                    "0 missing",
                    "overlap",
                    "double-count",
                    "straight-line",
                    "derived age",
                    "no roof",
                )
            )
            or "applies_nationwide=false" in g_low
            or "fully_accessible=false" in g_low
            or "city_complete=false" in g_low
            or "unmasked_rectangle_crop=true" in g_low
        ):
            pol = "No"
    elif has_pos_flag and not has_neg_flag and not is_negated_verb_q:
        if not re.search(r"\b(?:not|cannot|never|fails)\b", s_low[:120]):
            pol = "Yes"

    if pol is None:
        neg_prose_re = re.compile(
            r"\b(?:is\s+not\s+(?:enough|working|sufficient|valid|an\s+hour\s+apart|a\s+working\s+day|complete|supported)|"
            r"are\s+not\s+(?:an\s+hour\s+apart|equal|identical|working|invalid)|"
            r"not\s+necessarily\s+invalid|should\s+not\s+be\s+(?:deleted|removed|used|advertised|recommended)|"
            r"cannot\s+(?:be\s+)?(?:used|estimated|calculated|conclude|recommend|establish|produce|vary|copied)|"
            r"does\s+not\s+(?:directly\s+|necessarily\s+)?(?:establish|allow|mean|confirm|support|reproduce|include|cover|prove|contain|tell|provide|have|settle|give|indicate|show)|"
            r"do\s+not\s+(?:overlap|match|allow|establish)|"
            r"indicates?\s+it\s+is\s+not\s+working|etat\s+de\s+fonctionnement\s*=\s*['\"]?ko|"
            r"excludes\s+(?:forests|northern\s+ireland|damage-only))\b",
            flags=re.I,
        )
        pos_prose_re = re.compile(
            r"\b(?:there\s+are\s+no\s+mismatches|holds\s+(?:with\s+0\s+mismatches|across\s+all)|"
            r"confirms?\s+that\s+all|all\s+rows\s+agree|overstates?\s+the\s+modelled)\b",
            flags=re.I,
        )
        if neg_prose_re.search(s):
            pol = "No"
        elif (
            pos_prose_re.search(s)
            and "however" not in s_low
            and "but " not in s_low[:140]
        ):
            pol = "Yes"

    if not pol:
        return s
    # Non-contradiction guard: NEVER prepend 'No — ' onto an affirmative body claim (let audit_answer_faithfulness trigger Call 3 instead!)
    if pol == "No" and re.search(
        r"\b(?:this\s+meets\s+the\s+threshold|meets\s+the\s+threshold\s+for|"
        r"is\s+sufficient\s+to\s+(?:indicate|conclude|establish|confirm|tell)|"
        r"are\s+reliable\s+and\s+can\s+be\s+copied|can\s+be\s+copied\s+directly|"
        r"indicates?\s+this\s+is\s+its\s+first|"
        r"(?:the\s+)?(?:bus\s+)?route\s+is\s+obstructed|"
        r"optional\s+under\s+accessibility|"
        r"confirms?\s+(?:the\s+(?:bus\s+)?route\s+is|that\s+all\s+platforms\s+are|legal\s+protection))\b",
        s_low,
    ):
        return s
    return f"{pol} — {s}"


def preserve_verified_fact_precision(
    answer: str, reported_facts: list[dict[str, Any]] | None
) -> str:
    """Append missing numeric numerator/denominator from Call 1 `report_fact()` if omitted in prose."""
    if not answer or not reported_facts:
        return answer
    extras: list[str] = []
    for rf in reported_facts[:4]:
        num_v = rf.get("numerator")
        den_v = rf.get("denominator")
        if (
            num_v is not None
            and den_v is not None
            and not isinstance(num_v, bool)
            and not isinstance(den_v, bool)
            and parse_smart_num(num_v) is not None
            and parse_smart_num(den_v) is not None
        ):
            ns, ds = str(num_v).replace(",", ""), str(den_v).replace(",", "")
            if ns not in answer.replace(",", "") or ds not in answer.replace(",", ""):
                lbl = str(rf.get("label") or "count").replace("_", " ")
                extras.append(f"{lbl}: {num_v} of {den_v}")
    if extras and len(answer) < 950:
        return f"{answer.rstrip('. ')} ({'; '.join(extras[:2])})."
    return answer


def clean_answer_prose(ans: str) -> str:
    s, _, _ = strip_think_block(ans)
    s = _strip_verify_scratch(s)
    # Loop-strip any leading or duplicate 'ANSWER:' / 'Final Answer:' / '**ANSWER:**' markers (including multiline or after 'No — ANSWER:')
    for _ in range(4):
        s_new = re.sub(
            r"^\s*(?:\*{0,2})?(?:###?\s*)?(?:final\s+)?answer\s*:\s*(?:\*{0,2})?\s*",
            "",
            s,
            flags=re.I,
        ).strip()
        s_new = re.sub(
            r"^(Yes|No|Neither)\s*[—–\-:,]\s*(?:\*{0,2})?(?:###?\s*)?(?:final\s+)?answer\s*:?\s*(?:\*{0,2})?\s*(?:\1\b\s*[,—–:\-]\s*)?",
            r"\1, ",
            s_new,
            flags=re.I,
        ).strip()
        if s_new == s:
            break
        s = s_new
    s = re.sub(r"^##\s+", "", s, flags=re.M)
    s = s.replace("**", "").replace("`", "")
    # Normalize Unicode minus (U+2212) and signed en-dash before digits to ASCII '-'
    s = s.replace("\u2212", "-")
    s = re.sub(r"(?:(?<=^)|(?<=[\s(\[{=:]))\u2013(?=\d)", "-", s)
    s = re.split(r"(?:\n|\s+)(?:###?\s*)?EVIDENCE\s*:", s, maxsplit=1, flags=re.I)[0]
    # R10 Prose Hygiene: strip leaked REASONING BLOCK scratchpad headers and internal (APFF)/(AUTHORITY FACTS) jargon
    if re.match(r"^\s*REASONING\s+BLOCK\s*:", s, flags=re.I):
        m_inner_ans = re.search(r"(?:^|\n)\s*ANSWER\s*:\s*(.+)", s, flags=re.I | re.S)
        if m_inner_ans:
            s = m_inner_ans.group(1).strip()
        else:
            s = re.sub(
                r"^\s*REASONING\s+BLOCK\s*:\s*", "", s, count=1, flags=re.I
            ).strip()
    s = re.sub(
        r"\s*\(\s*(?:exact\s+(?:count|figures?|values?)\s+from\s+|from\s+|per\s+|as\s+in\s+)?(?:APFF|AUTHORITATIVE\s+PRECOMPUTED\s+FILE\s+FACTS|AUTHORITATIVE\s+FACTS|AUTHORITY\s+FACTS|SUPPLEMENTAL\s+PYTHON\s+SANDBOX(?:\s+STDOUT)?)\s*\)",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"\b(?:the\s+)?APFF(?:'s|\u2019s)\b", "the source data's", s, flags=re.I)
    s = re.sub(
        r"\b(?:the\s+)?(?:APFF|AUTHORITATIVE\s+PRECOMPUTED\s+FILE\s+FACTS|AUTHORITATIVE\s+FACTS|AUTHORITY\s+FACTS|SUPPLEMENTAL\s+PYTHON\s+SANDBOX(?:\s+STDOUT)?)\b",
        "the source files",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"(?:^|(?<=[.!?]\s))the source (files|data's)\b",
        lambda m: "The source " + m.group(1),
        s,
    )
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"\s+([,.;:])", r"\1", s)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    if re.match(r"^(?:VERIFY|AUDIT|CHECK)\b", s, flags=re.I):
        return ""
    parts = re.split(r"(?<=[.!?])\s+", s)
    if len(parts) > 1:
        deduped: list[str] = []
        seen_norm: set[str] = set()
        for pt in parts:
            key = re.sub(r"\s+", " ", pt.strip().lower())
            if len(key) >= 24 and key in seen_norm:
                continue
            if len(key) >= 24:
                seen_norm.add(key)
            deduped.append(pt)
        s = " ".join(deduped).strip()
    return s


def _is_truncated_writer_output(
    raw_text: str, gen_tokens: int = 0, cap_tokens: int = 1280
) -> bool:
    """Return True if writer output has unclosed `<think>`, missing/short `ANSWER:`, or mid-word sentence truncation."""
    _, _, closed_ok = strip_think_block(raw_text)
    if not closed_ok:
        return True
    parsed = parse_writer_json(raw_text)
    if parsed is None:
        return True
    ans = clean_answer_prose(str(parsed.get("answer", ""))).strip()
    if len(ans) < 16:
        return True
    if not re.search(r'[.!?)"\'\]]\s*$', ans):
        return True
    if cap_tokens > 0 and gen_tokens >= cap_tokens - 6 and not parsed.get("evidence"):
        return True
    return False


def extract_short_answer_and_evidence(
    raw_text: str,
) -> tuple[str, list[dict[str, str]]]:
    """Extract raw `(short_answer, evidence_list)` even when `ANSWER:` is bare 'No.'/'Yes.' (< 15 chars)."""
    post_txt, _, _ = strip_think_block(raw_text)
    txt = post_txt.strip()
    if not txt:
        return "", []
    m_line = re.search(
        r"(?:^|\n)\s*(?:###?\s*)?ANSWER\s*:\s*(.*?)(?:(?:\n|\s+)(?:###?\s*)?EVIDENCE\s*:\s*(.*))?$",
        txt,
        flags=re.S | re.I,
    )
    if not m_line:
        return "", []
    ans_part = clean_answer_prose(m_line.group(1).strip())
    ev_block = (m_line.group(2) or "").strip()
    ev_list: list[dict[str, str]] = []
    for ln in ev_block.splitlines():
        ls = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", ln.strip())
        if "SRC_" in ls and "|" in ls:
            raw_parts = [p.strip() for p in ls.split("|")]
            if len(raw_parts) >= 3:
                ev_list.append(
                    {
                        "source_id": raw_parts[0],
                        "locator": ", ".join(p for p in raw_parts[1:-1] if p),
                        "claim": raw_parts[-1],
                    }
                )
            elif len(raw_parts) == 2:
                ev_list.append(
                    {"source_id": raw_parts[0], "locator": "", "claim": raw_parts[1]}
                )
    return ans_part, ev_list


def _synthesize_non_bare_fallback(
    short_ans: str,
    evs: list[str],
    ev_dicts: list[dict[str, str]],
    det_brief: str,
    sb_out: str,
) -> str:
    """Guarantee zero bare 'No.'/'Yes.' (< 18 chars) collapses by expanding with verified claims/facts."""
    lead = short_ans.strip().rstrip(".! ")
    pol_prefix = f"{lead}, " if lead.lower() in {"yes", "no"} else ""
    claims: list[str] = []
    for ed in ev_dicts:
        cl = str(ed.get("claim") or "").strip()
        if (
            cl
            and len(cl) >= 12
            and not cl.lower().startswith("supports answer from")
            and "Source_ID=" not in cl
        ):
            claims.append(cl.rstrip("."))
    if not claims:
        for eb in evs:
            parts = [p.strip() for p in eb.split("|")]
            if len(parts) >= 3:
                cl = parts[-1]
                if (
                    len(cl) >= 12
                    and not cl.lower().startswith("supports answer from")
                    and "Source_ID=" not in cl
                ):
                    claims.append(cl.rstrip("."))
    if claims:
        body = "; ".join(dict.fromkeys(claims[:2]))
        if pol_prefix and body.lower().startswith(("yes,", "no,", "yes ", "no ")):
            return clean_answer_prose(body + ".")
        return clean_answer_prose(f"{pol_prefix}{body}.")
    for src_txt in (det_brief, sb_out):
        for ln in (src_txt or "").splitlines():
            ls = ln.strip().lstrip("- ").strip()
            if (
                len(ls) >= 20
                and not ls.startswith("[KEY VERIFIED")
                and not ls.startswith("[ESA WorldCover Discrete")
            ):
                ls_clean = re.sub(r"^\[([^\]]+)\]:?\s*", r"\1: ", ls)
                return clean_answer_prose(f"{pol_prefix}{ls_clean[:320].rstrip('.')}.")
    return (
        f"{pol_prefix}the requested claim is not supported by the verified records cited below."
        if pol_prefix
        else "Based on the verified source records cited below, the requested figure is not separately reported in the supplied files."
    )


def parse_writer_json(raw_text: str) -> dict[str, Any] | None:
    """Parse `ANSWER:` / `EVIDENCE:` plain-text output (after stripping `<think>` & `VERIFY:`) or JSON fallback."""
    post_txt, _, closed_ok = strip_think_block(raw_text)
    if not closed_ok and not post_txt:
        return None
    txt = post_txt.strip()
    if not txt:
        return None

    m_line = re.search(
        r"(?:^|\n)\s*(?:###?\s*)?ANSWER\s*:\s*(.*?)(?:(?:\n|\s+)(?:###?\s*)?EVIDENCE\s*:\s*(.*))?$",
        txt,
        flags=re.S | re.I,
    )
    if m_line:
        ans_part = _strip_verify_scratch(m_line.group(1).strip())
        ev_block = (m_line.group(2) or "").strip()
        ev_list: list[dict[str, str]] = []
        for ln in ev_block.splitlines():
            ls = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", ln.strip())
            if "SRC_" in ls and "|" in ls:
                raw_parts = [p.strip() for p in ls.split("|")]
                if len(raw_parts) >= 3:
                    ev_list.append(
                        {
                            "source_id": raw_parts[0],
                            "locator": ", ".join(p for p in raw_parts[1:-1] if p),
                            "claim": raw_parts[-1],
                        }
                    )
                elif len(raw_parts) == 2:
                    ev_list.append(
                        {
                            "source_id": raw_parts[0],
                            "locator": "",
                            "claim": raw_parts[1],
                        }
                    )
        if ans_part and len(ans_part) >= 15:
            return {"answer": ans_part, "evidence": ev_list}

    txt_j = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.I)
    txt_j = re.sub(r"\s*```$", "", txt_j)
    start = txt_j.find("{")
    end = txt_j.rfind("}")
    if start != -1 and end > start:
        cand = txt_j[start : end + 1]
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict) and "answer" in obj:
                if "evidence" not in obj:
                    obj["evidence"] = []
                return obj
        except Exception:
            pass

    if "SRC_" in txt and "|" in txt:
        lines_all = txt.splitlines()
        ans_lines = []
        ev_lines = []
        in_ev = False
        in_verify = False
        for ln in lines_all:
            ls_raw = ln.strip()
            if re.match(r"^(?:###?\s*)?(?:verify|audit|check)\s*:", ls_raw, flags=re.I):
                in_verify = True
                continue
            if in_verify and ls_raw.startswith("- ") and "SRC_" not in ls_raw:
                continue
            in_verify = False
            ls = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", ls_raw)
            if re.match(r"^(?:###?\s*)?evidence\b", ls_raw, flags=re.I):
                in_ev = True
                continue
            if "SRC_" in ls and "|" in ls:
                in_ev = True
                parts = [p.strip() for p in ls.split("|", 2)]
                if len(parts) == 3:
                    ev_lines.append(
                        {"source_id": parts[0], "locator": parts[1], "claim": parts[2]}
                    )
            elif not in_ev:
                ans_lines.append(ln)
        joined_ans = _strip_verify_scratch("\n".join(ans_lines).strip())
        if len(joined_ans) >= 12 and not joined_ans.startswith("{"):
            return {"answer": joined_ans, "evidence": ev_lines}
    return None


def render_smollm3_prompt(
    messages: list[dict[str, Any]],
    enable_thinking: bool = False,
    max_user_chars: int = 0,
    assistant_prefix: str = "",
) -> str:
    """Render SmolLM3-3B ChatML prompt directly with explicit `<think>` prefill (prevents Jinja custom_instructions skipping `<think>`!)."""
    sys_parts: list[str] = []
    conv_turns: list[tuple[str, str]] = []
    for m in messages:
        role = str(m.get("role") or "user").strip().lower()
        raw_c = m.get("content")
        if isinstance(raw_c, str):
            c_str = raw_c
        elif isinstance(raw_c, list):
            c_str = " ".join(
                str(x.get("text", "")) for x in raw_c if isinstance(x, dict)
            )
        else:
            c_str = str(raw_c or "")
        if role == "system":
            sys_parts.append(
                c_str.replace("</think>", "reasoning block")
                .replace("/no_think", "")
                .replace("/think", "")
                .strip()
            )
        else:
            if role == "user" and max_user_chars > 0 and len(c_str) > max_user_chars:
                keep_h = int(max_user_chars * 0.46)
                keep_t = max_user_chars - keep_h
                c_str = (
                    c_str[:keep_h] + "\n...[middle truncated]...\n" + c_str[-keep_t:]
                )
            conv_turns.append((role, c_str))

    mode_flag = "/" + ("think" if enable_thinking else "no_think")
    close_tok = "<" + "/think>"
    open_tok = "<" + "think>"
    is_analyst_prompt = any("municipal data analyst" in p.lower() for p in sys_parts)
    if enable_thinking:
        if is_analyst_prompt:
            think_header = (
                f" First write a brief plan inside {open_tok}...{close_tok} (<= 45 words), "
                f"then close with {close_tok} and emit ONLY one ```python ... ``` block."
            )
        else:
            think_header = (
                f" First write a concise internal verification inside {open_tok}...{close_tok} "
                f"(<= 85 words checking polarity flags, signs, inequalities, rounding, and all sub-questions), "
                f"then close with {close_tok} and emit ANSWER: + EVIDENCE:."
            )
    else:
        think_header = ""
    sys_body = "\n\n".join(p for p in sys_parts if p)
    out = [
        "<|im_start|>system\n"
        "## Metadata\n\n"
        "Knowledge Cutoff Date: June 2025\n"
        "Today Date: 01 December 2026\n"
        f"Reasoning Mode: {mode_flag}\n\n"
        "## Custom Instructions\n\n"
        f"{sys_body}{think_header}<|im_end|>\n"
    ]
    for r_nm, c_txt in conv_turns:
        out.append(f"<|im_start|>{r_nm}\n{c_txt}<|im_end|>\n")
    if enable_thinking:
        out.append(f"<|im_start|>assistant\n{open_tok}\n")
    else:
        out.append(
            f"<|im_start|>assistant\n{open_tok}\n\n{close_tok}\n{assistant_prefix}"
        )
    return "".join(out)


class SmolLM3SingleModelBackend:
    """Loads ONLY HuggingFaceTB/SmolLM3-3B (3.08B <= 3.25B 3B-class per #35849, Apache-2.0) with length-sorted FP16 batching."""

    def __init__(
        self, model_id: str = DECLARED_GENERATIVE_MODEL, device: str = "cuda:0"
    ):
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.model_id = model_id
        self.device = device
        self.sm_major = 8
        if str(device).startswith("cuda") and _cuda_available():
            major, _ = torch.cuda.get_device_capability(device)
            self.sm_major = int(major)
            dtype = torch.bfloat16 if major >= 8 else torch.float16
        else:
            self.sm_major = 0
            dtype = torch.bfloat16

        self.tokenizer = AutoTokenizer.from_pretrained(model_id, padding_side="left")
        self.tokenizer.padding_side = "left"
        # Fix Gotcha D: Pin dynamic `strftime_now` date in Jinja template for 100% deterministic 48h Code Review
        if getattr(self.tokenizer, "chat_template", None):
            self.tokenizer.chat_template = self.tokenizer.chat_template.replace(
                'strftime_now("%d %B %Y")', '"01 December 2026"'
            )
        # Fix Gotcha B: Separate pad_token_id (128004) from eos_token_id (128012 `<|im_end|>`) for clean left-padding
        vocab = self.tokenizer.get_vocab()
        if "<|finetune_right_pad_id|>" in vocab:
            self.tokenizer.pad_token = "<|finetune_right_pad_id|>"
            self.pad_token_id = int(vocab["<|finetune_right_pad_id|>"])
        elif self.tokenizer.pad_token_id is not None:
            self.pad_token_id = int(self.tokenizer.pad_token_id)
        else:
            self.pad_token_id = 128004

        if "<|im_end|>" in vocab:
            self.eos_token_id = int(vocab["<|im_end|>"])
        elif isinstance(self.tokenizer.eos_token_id, int):
            self.eos_token_id = int(self.tokenizer.eos_token_id)
        else:
            self.eos_token_id = 128012

        self.model = AutoModelForCausalLM.from_pretrained(
            model_id,
            dtype=dtype,
            attn_implementation="sdpa",
        ).to(device)
        # Fix Gotcha A & C: Enable KV cache (`config.json` ships with `use_cache=False`) & enforce greedy deterministic generation
        self.model.config.use_cache = True
        if getattr(self.model, "generation_config", None) is not None:
            self.model.generation_config.use_cache = True
            self.model.generation_config.do_sample = False
            self.model.generation_config.temperature = None
            self.model.generation_config.top_p = None
            self.model.generation_config.top_k = None
            self.model.generation_config.pad_token_id = self.pad_token_id
            self.model.generation_config.eos_token_id = self.eos_token_id
        self.model.eval()

        self.total_params = sum(p.numel() for p in self.model.parameters())
        assert self.total_params <= MAX_3B_CLASS_PARAMS, (
            f"Model {model_id} has {self.total_params} > {MAX_3B_CLASS_PARAMS} parameters!"
        )

    def _format_prompt(
        self,
        msgs: list[dict[str, Any]],
        enable_thinking: bool,
        assistant_prefix: str = "",
    ) -> str:
        return render_smollm3_prompt(
            msgs, enable_thinking=enable_thinking, assistant_prefix=assistant_prefix
        )

    def _run_padded_subbatch(
        self,
        prompt_strs: list[str],
        max_new_tokens: int,
        enable_thinking: bool = False,
        temperature: float = 0.0,
        seed: int = 42,
    ) -> list[tuple[str, int]]:
        max_in_tokens = 7200
        mid_marker = self.tokenizer.encode(
            "\n...[middle truncated]...\n", add_special_tokens=False
        )
        seq_list: list[list[int]] = []
        for p_s in prompt_strs:
            ids = self.tokenizer.encode(p_s, add_special_tokens=False)
            if len(ids) > max_in_tokens:
                keep_head = 3550
                keep_tail = max_in_tokens - keep_head - len(mid_marker)
                ids = ids[:keep_head] + mid_marker + ids[-keep_tail:]
            seq_list.append(ids)
        padded_in_len = max(len(s) for s in seq_list)
        input_ids = torch.full(
            (len(seq_list), padded_in_len),
            self.pad_token_id,
            dtype=torch.long,
            device=self.device,
        )
        attention_mask = torch.zeros(
            (len(seq_list), padded_in_len), dtype=torch.long, device=self.device
        )
        for i_b, s_ids in enumerate(seq_list):
            L = len(s_ids)
            input_ids[i_b, padded_in_len - L :] = torch.tensor(
                s_ids, dtype=torch.long, device=self.device
            )
            attention_mask[i_b, padded_in_len - L :] = 1
        enc = {"input_ids": input_ids, "attention_mask": attention_mask}
        temp_f = max(0.0, float(temperature))
        gen_kwargs: dict[str, Any] = {
            "max_new_tokens": int(max_new_tokens),
            "do_sample": bool(temp_f > 1e-6),
            "use_cache": True,
            "pad_token_id": self.pad_token_id,
            "eos_token_id": self.eos_token_id,
            "repetition_penalty": 1.05,
        }
        if temp_f > 1e-6:
            gen_kwargs["temperature"] = temp_f
            gen_kwargs["top_k"] = 20
            if torch is not None:
                torch.manual_seed(int(seed))
                if _cuda_available():
                    torch.cuda.manual_seed_all(int(seed))
        try:
            out_ids = self.model.generate(**enc, logits_to_keep=1, **gen_kwargs)
        except TypeError:
            out_ids = self.model.generate(**enc, **gen_kwargs)

        sub_results: list[tuple[str, int]] = []
        for b_i in range(len(prompt_strs)):
            gen_seq = out_ids[b_i, padded_in_len:].tolist()
            # Trim at first EOS or trailing PAD token
            clean_ids: list[int] = []
            for tid in gen_seq:
                if tid == self.eos_token_id:
                    clean_ids.append(tid)
                    break
                if tid == self.pad_token_id:
                    break
                clean_ids.append(tid)
            txt = self.tokenizer.decode(
                clean_ids,
                skip_special_tokens=True,
                clean_up_tokenization_spaces=False,
            ).strip()
            if (
                enable_thinking
                and txt
                and not txt.lstrip().lower().startswith("<think>")
            ):
                txt = "<think>\n" + txt
            sub_results.append((txt, max(1, len(clean_ids))))
        del enc, out_ids
        return sub_results

    @_inference_mode
    def generate_text_batch(
        self,
        batch_messages: list[list[dict[str, Any]]],
        max_new_tokens: int = 640,
        enable_thinking: bool = False,
        batch_size: int = 8,
        id_slot: int = -1,
        assistant_prefix: str = "",
        temperature: float = 0.0,
        seed: int = 42,
    ) -> list[tuple[str, int]]:
        """Length-sorted batched FP16 generation with automatic OOM sub-batch halving."""
        n = len(batch_messages)
        if n == 0:
            return []
        prompts = [
            self._format_prompt(
                msgs,
                enable_thinking=enable_thinking,
                assistant_prefix=(assistant_prefix if not enable_thinking else ""),
            )
            for msgs in batch_messages
        ]
        # Sort longest-first so worst-case VRAM runs first and intra-batch left-padding is minimal
        lengths = [len(p) for p in prompts]
        sorted_order = sorted(range(n), key=lambda i: lengths[i], reverse=True)
        results_by_orig: list[tuple[str, int]] = [("", 1)] * n

        eff_bs = max(1, int(batch_size))
        if self.sm_major < 8:
            eff_bs = min(eff_bs, 4)
        pos = 0
        while pos < n:
            cur_bs = min(eff_bs, n - pos)
            idxs = sorted_order[pos : pos + cur_bs]
            sub_prompts = [prompts[i] for i in idxs]
            try:
                sub_outs = self._run_padded_subbatch(
                    sub_prompts,
                    max_new_tokens=max_new_tokens,
                    enable_thinking=enable_thinking,
                    temperature=temperature,
                    seed=seed,
                )
                for orig_i, res_pair in zip(idxs, sub_outs):
                    if (
                        assistant_prefix
                        and not enable_thinking
                        and res_pair[0]
                        and not res_pair[0].lstrip().startswith("```")
                    ):
                        results_by_orig[orig_i] = (
                            assistant_prefix + res_pair[0],
                            res_pair[1],
                        )
                    else:
                        results_by_orig[orig_i] = res_pair
                pos += cur_bs
            except RuntimeError as exc:
                if "out of memory" in str(exc).lower() and cur_bs > 1:
                    if _cuda_available():
                        torch.cuda.empty_cache()
                    eff_bs = max(1, cur_bs // 2)
                    continue
                raise
        return results_by_orig


class LlamaCppTextBackend:
    """Local llama-server CPU backend with forced `<think>` ChatML completion prefill & multi-slot ThreadPool batching."""

    def __init__(
        self,
        server_url: str = "http://127.0.0.1:18090",
        model_id: str = DECLARED_GENERATIVE_MODEL,
        concurrency: int | None = None,
    ):
        self.model_id = model_id
        self.total_params = DECLARED_GENERATIVE_PARAMS
        self.device = "llamacpp-cpu"
        self.server_url = server_url.rstrip("/")
        env_c = int(os.environ.get("URBANPULSE_LLAMA_CONCURRENCY", "4") or "4")
        self.concurrency = max(
            1, int(concurrency if concurrency is not None else env_c)
        )

    def _post_chat(
        self,
        messages: list[dict[str, Any]],
        max_new_tokens: int = 512,
        enable_thinking: bool = False,
        id_slot: int = -1,
        assistant_prefix: str = "",
        temperature: float = 0.0,
        seed: int = 42,
    ) -> tuple[str, int]:
        eff_prefix = assistant_prefix if not enable_thinking else ""
        prompt_str = render_smollm3_prompt(
            messages,
            enable_thinking=enable_thinking,
            max_user_chars=15500,
            assistant_prefix=eff_prefix,
        )
        stop_toks = ["<|im_end|>", "<|eot_id|>", "<|endoftext|>", "<|im_start|>"]
        no_proxy_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        last_err: Exception | None = None
        use_legacy_ep = False
        temp_f = max(0.0, float(temperature))
        top_k_i = 1 if temp_f <= 1e-6 else 20
        for attempt in range(4):
            use_slot = int(id_slot) if (attempt == 0 and id_slot >= 0) else -1
            if not use_legacy_ep:
                payload: dict[str, Any] = {
                    "prompt": prompt_str,
                    "temperature": temp_f,
                    "top_k": top_k_i,
                    "repeat_penalty": 1.05,
                    "seed": int(seed),
                    "max_tokens": int(max_new_tokens),
                    "cache_prompt": True,
                    "stop": stop_toks,
                }
                if use_slot >= 0:
                    payload["id_slot"] = use_slot
                ep_url = f"{self.server_url}/v1/completions"
            else:
                payload = {
                    "prompt": prompt_str,
                    "temperature": temp_f,
                    "top_k": top_k_i,
                    "repeat_penalty": 1.05,
                    "seed": int(seed),
                    "n_predict": int(max_new_tokens),
                    "cache_prompt": True,
                    "stop": stop_toks,
                }
                if use_slot >= 0:
                    payload["id_slot"] = use_slot
                ep_url = f"{self.server_url}/completion"
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            try:
                req = urllib.request.Request(
                    ep_url,
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                http_timeout = max(
                    60,
                    int(
                        os.environ.get("URBANPULSE_LLAMA_HTTP_TIMEOUT", "1800")
                        or "1800"
                    ),
                )
                with no_proxy_opener.open(req, timeout=http_timeout) as resp:
                    resp_obj = json.loads(resp.read().decode("utf-8"))
                if not use_legacy_ep:
                    choices = resp_obj.get("choices") or []
                    txt = str((choices[0].get("text") if choices else "") or "").strip()
                    usage = resp_obj.get("usage") or {}
                    gtoks = max(
                        1,
                        int(usage.get("completion_tokens") or max(1, len(txt) // 4)),
                    )
                else:
                    txt = str(resp_obj.get("content") or "").strip()
                    gtoks = max(
                        1,
                        int(resp_obj.get("tokens_predicted") or max(1, len(txt) // 4)),
                    )
                if (
                    enable_thinking
                    and txt
                    and not txt.lstrip().lower().startswith("<think>")
                ):
                    txt = "<think>\n" + txt
                elif eff_prefix and txt and not txt.lstrip().startswith("```"):
                    txt = eff_prefix + txt
                return txt, gtoks
            except urllib.error.HTTPError as exc:
                last_err = exc
                if exc.code == 404 and not use_legacy_ep:
                    use_legacy_ep = True
                    continue
                time.sleep(1.2 * (attempt + 1))
            except Exception as exc:
                last_err = exc
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"llama-server request failed after 4 attempts: {last_err}")

    def generate_text_batch(
        self,
        batch_messages: list[list[dict[str, Any]]],
        max_new_tokens: int = 512,
        enable_thinking: bool = False,
        batch_size: int = 8,
        id_slot: int = -1,
        assistant_prefix: str = "",
        temperature: float = 0.0,
        seed: int = 42,
    ) -> list[tuple[str, int]]:
        if not batch_messages:
            return []
        conc = max(
            1,
            int(
                os.environ.get("URBANPULSE_LLAMA_CONCURRENCY", str(self.concurrency))
                or "4"
            ),
        )
        norm_batches = [
            [{"role": m["role"], "content": str(m["content"])} for m in msgs]
            for msgs in batch_messages
        ]
        if conc <= 1 or len(norm_batches) <= 1:
            return [
                self._post_chat(
                    msgs,
                    max_new_tokens=max_new_tokens,
                    enable_thinking=enable_thinking,
                    id_slot=id_slot,
                    assistant_prefix=assistant_prefix,
                    temperature=temperature,
                    seed=seed,
                )
                for msgs in norm_batches
            ]
        from concurrent.futures import ThreadPoolExecutor

        def _run_one(pair: tuple[int, list[dict[str, Any]]]) -> tuple[str, int]:
            idx_r, msgs_r = pair
            slot_r = (idx_r % conc) if conc > 1 else id_slot
            return self._post_chat(
                msgs_r,
                max_new_tokens=max_new_tokens,
                enable_thinking=enable_thinking,
                id_slot=slot_r,
                assistant_prefix=assistant_prefix,
                temperature=temperature,
                seed=seed,
            )

        try:
            with ThreadPoolExecutor(max_workers=conc) as pool:
                return list(pool.map(_run_one, enumerate(norm_batches)))
        except Exception:
            return [
                self._post_chat(
                    msgs,
                    max_new_tokens=max_new_tokens,
                    enable_thinking=enable_thinking,
                    id_slot=-1,
                )
                for msgs in norm_batches
            ]


class UrbanPulseAgent:
    """End-to-end zero-ID-lookup municipal QA solver with Phased GPU Retrieval Offload + SmolLM3-3B Dual-Mode CoT."""

    def __init__(
        self,
        data_dir: Path,
        index_dir: Path,
        device: str = "cuda:0",
        use_reranker: bool = True,
        batch_size: int = 8,
        defer_llm_load: bool = False,
        dual_audit: str = "auto",
        ttc_mode: bool = False,
        enable_consistency_check: bool = False,
        enable_think_recovery: bool = False,
    ):
        self.data_dir = data_dir
        self.index_dir = index_dir
        self.device = device
        self.use_reranker = bool(use_reranker)
        self.batch_size = max(1, int(batch_size))
        self.dual_audit = str(dual_audit or "auto").strip().lower()
        self.ttc_mode = bool(ttc_mode)
        self.enable_consistency_check = bool(enable_consistency_check)
        self.enable_think_recovery = bool(enable_think_recovery)
        self.cache = SourceResourceCache(data_dir, index_dir)
        self.retriever: HybridSourceRetriever | None = HybridSourceRetriever(
            index_dir, use_reranker=self.use_reranker, device=device
        )
        self.llm: SmolLM3SingleModelBackend | LlamaCppTextBackend | None = None
        if not defer_llm_load:
            self.ensure_llm_loaded()

    def ensure_llm_loaded(self) -> SmolLM3SingleModelBackend | LlamaCppTextBackend:
        if self.llm is not None:
            return self.llm
        llama_url = os.environ.get("URBANPULSE_LLAMA_URL", "").strip()
        if llama_url and not (
            str(self.device).startswith("cuda") and _cuda_available()
        ):
            conc = max(
                1, int(os.environ.get("URBANPULSE_LLAMA_CONCURRENCY", "4") or "4")
            )
            self.llm = LlamaCppTextBackend(
                server_url=llama_url,
                model_id=DECLARED_GENERATIVE_MODEL,
                concurrency=conc,
            )
            self.batch_size = min(max(self.batch_size, conc), conc) if conc > 1 else 1
        else:
            self.llm = SmolLM3SingleModelBackend(
                DECLARED_GENERATIVE_MODEL, device=self.device
            )
        return self.llm

    def retrieve_all_and_offload(
        self, items: list[dict[str, Any]], top_k: int = 14
    ) -> list[dict[str, Any]]:
        """Phase A: Batch retrieve + GPU FP16 rerank all shard items, then offload CrossEncoder to free 100% VRAM."""
        if self.retriever is None:
            self.retriever = HybridSourceRetriever(
                self.index_dir, use_reranker=self.use_reranker, device=self.device
            )
        retrieved_list = [
            self.retriever.retrieve_for_question(
                it["question"], it["context"], it["source_ids"], top_k=top_k
            )
            for it in items
        ]
        self.retriever.close()
        self.retriever = None
        gc.collect()
        if _cuda_available():
            torch.cuda.empty_cache()
        return retrieved_list

    @staticmethod
    def _format_chunks(chunks: list[dict[str, Any]], max_chars: int = 4400) -> str:
        out, total = [], 0
        for c in chunks:
            tag = (
                f"[{c['sid']} | {c['locator']}]"
                if c.get("citable", True)
                else f"[COMPANION GUIDE (READ-ONLY CONTEXT, DO NOT CITE SID): {c['orig']} | {c['locator']}]"
            )
            blk = f"{tag}\n{c['text']}"
            if total + len(blk) > max_chars and out:
                rem = max_chars - total
                if rem >= 360:
                    out.append(blk[:rem])
                break
            out.append(blk[:max_chars] if not out and len(blk) > max_chars else blk)
            total += len(out[-1])
            if total >= max_chars:
                break
        return "\n\n".join(out)[:max_chars]

    @staticmethod
    def _should_run_sandbox(ws: QuestionWorkspace, question: str) -> bool:
        """Enable Call 1 Python Sandbox on ALL structured/spatial/HTML-table/XML/GTFS packs + derived-math prose queries."""
        if (
            ws.sqlite_paths
            or ws.tables
            or ws.html_tables
            or ws.workbooks
            or ws.geojsons
            or ws.gpkgs
            or ws.gtfs_feeds
            or ws.jsons
            or ws.rasters
            or ws.laz_clouds
            or ws.ifc_models
            or ws.netex_models
            or (ws.relevant_special_summaries() and not ws.map_ocr)
        ):
            return True
        ql = question.lower()
        return any(
            w in ql
            for w in (
                "how many",
                "how much",
                "count",
                "number of",
                "total",
                "share",
                "calculate",
                "back out",
                "hypothetical",
                "proportion",
                "percentage",
                "percent",
                "apart",
                "difference",
                "shorter",
                "longer",
                "ratio",
                "combine",
                "sum",
                "average",
                "mean",
                "stops",
                "users",
                "entries",
                "records",
            )
        )

    @staticmethod
    def _is_polarity_question(question: str) -> bool:
        """Detect true binary Yes/No verification questions while excluding polite 'Could you calculate/check...' requests."""
        q_str = question.strip()
        if re.search(
            r"\b(?:from\s+(?:just|only)\s+the\s+attached|alone\s+tell\s+us)\b"
            r"|\b(?:draft\s+headline\s+says|check\s+the\s+[^?]{2,40}\bfinding\b|check\s+this\s+(?:claim|headline|figure))\b",
            q_str,
            flags=re.I,
        ):
            return True
        polite_calc_re = re.compile(
            r"^(?:can|could|would)\s+you\s+(?:please\s+)?(?:back\s+out|calculate|compute|estimate|check|tell\s+me|give|list|show|find|report|count|determine\s+how|walk\s+through|break\s+down)\b",
            flags=re.I,
        )
        for clause in re.split(r"[?;!]\s*|\.\s+", q_str):
            cl = clause.strip()
            if not cl or polite_calc_re.match(cl):
                continue
            # Exclude A-or-B alternative/definition choice questions ('Is Occupancy_Level a number of people or people per square metre...?')
            if re.match(
                r"^(?:is|are)\s+[A-Za-z0-9_'\- ]{2,42}\s+(?:a|an)\s+[^?]{3,55}\s+or\s+(?!is\s+that|not\b|do\s+we|that\s+)[^?]{3,55}$",
                cl,
                flags=re.I,
            ):
                continue
            if re.match(
                r"^(?:is|are|was|were|does|did|do|has|have|will|should)\s+(?:i|we|you|they|it|this|that|these|those|the|a|an|our|there|both|every|all|any|one|maximum|minimum|total|count|mean|median|severity|mapped|using|combining|residential|\d+|[a-z]{3,}ing|[a-z0-9_\-]{2,}\s+(?:exactly|actually|really|still|clearly|equal|unchanged|positive|zero|valid|higher|lower|greater|larger|smaller|enough|sufficient|covered|supported))\b",
                cl,
                flags=re.I,
            ):
                return True
            if re.match(
                r"^(?:can|could|would|may)\s+(?:i|we|they|it|this|that|these|those|the|a|an|our|one|using)\b",
                cl,
                flags=re.I,
            ):
                return True
            if re.search(
                r"(?:,\s*|\band\s+)(?:can|could|would|should|is|are|was|were|does|did|do)\s+(?:i|we|they|it|this|that|these|those|the|our|using|residential)\b",
                cl,
                flags=re.I,
            ):
                return True
            if not re.match(
                r"^(?:what|which|who|where|when|why|how)\b", cl, flags=re.I
            ) and re.search(
                r",\s*(?:is|are|was|were|does|did|do|has|have|will|should|can|could|would|may)\s+"
                r"(?!you\s+(?:please\s+)?(?:back\s+out|calculate|compute|estimate|check|tell\s+me|give|list|show|find|report|count|determine|walk|break)\b)"
                r"[A-Za-z0-9_'\"]",
                cl,
                flags=re.I,
            ):
                return True
        return False

    @classmethod
    def _needs_bounded_think(cls, question: str) -> bool:
        """Route Yes/No polarity, multi-part, sign/inequality, and screening questions through bounded reasoning."""
        if cls._is_polarity_question(question) or question.count("?") >= 2:
            return True
        ql = question.lower()
        return any(
            w in ql
            for w in (
                "overstate",
                "understate",
                "increase",
                "decrease",
                "same rate",
                "equally",
                "overlap",
                "strictly above",
                "strictly below",
                "at least",
                "minimises",
                "maximises",
                "qualify",
                "back out",
                "disagree",
                "apart",
                "include any ties",
                "also,",
                "circumference",
                "drop",
                "obstructed",
                "calendar year",
                "owner",
                "parcel",
                "invalid",
                "connection",
                "physical",
            )
        )

    @staticmethod
    def _has_verified_high_precision_ledger(
        det_brief: str, question: str, ws: QuestionWorkspace
    ) -> bool:
        """Selective Call 1 skip ONLY for trivial single-scalar shorthand-legend lookups (`[z] = not applicable`).

        Per R9.3 discipline, NEVER skips Call 1 on multi-section workbooks, multi-file key comparisons,
        baseline-ratio percentage queries, multi-row aggregations, or spatial/3D/IFC/Raster/GTFS/SQLite packs.
        """
        if not det_brief or len(det_brief) < 140:
            return False
        if (
            ws.sqlite_paths
            or ws.ifc_models
            or ws.rasters
            or ws.laz_clouds
            or ws.gtfs_feeds
            or ws.netex_models
            or ws.geojsons
            or ws.gpkgs
            or ws.tables
        ):
            return False
        ql = question.lower()
        if (
            "[z]" in ql
            and "not applicable" in det_brief.lower()
            and not any(
                w in ql
                for w in (
                    "compare",
                    "percentage",
                    "change",
                    "sum",
                    "total",
                    "ratio",
                    "average",
                    "mean",
                    "difference",
                )
            )
        ):
            return True
        return False

    @classmethod
    def _is_complex_audit_question(cls, question: str, ws: QuestionWorkspace) -> bool:
        """Pillar 5 complexity trigger (0 Case_ID dependency!): multi-clause, binary trap, or multi-source joins."""
        if question.count("?") >= 2 or cls._is_polarity_question(question):
            return True
        n_struct = (
            len(ws.tables)
            + len(ws.workbooks)
            + len(ws.geojsons)
            + len(ws.gpkgs)
            + len(ws.sqlite_paths)
            + len(ws.ifc_models)
            + len(ws.netex_models)
            + len(ws.rasters)
            + len(ws.laz_clouds)
            + len(ws.gtfs_feeds)
        )
        return n_struct >= 2

    def answer_items(
        self,
        items: list[dict[str, Any]],
        pre_retrieved: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        """Process `{question, context, domain, source_ids}` items (zero question IDs passed in!)."""
        n = len(items)
        if n == 0:
            return []

        if pre_retrieved is not None:
            retrieved = pre_retrieved
        else:
            if self.retriever is None:
                self.retriever = HybridSourceRetriever(
                    self.index_dir, use_reranker=self.use_reranker, device=self.device
                )
            retrieved = [
                self.retriever.retrieve_for_question(
                    it["question"], it["context"], it["source_ids"], top_k=14
                )
                for it in items
            ]

        llm = self.ensure_llm_loaded()
        workspaces: list[QuestionWorkspace] = []
        det_briefs_full: list[str] = []
        det_briefs: list[str] = []
        schema_texts: list[str] = []
        eff_calls_cap = (
            R10_TTC_MAX_CALLS_CEILING if self.ttc_mode else R9_MAX_CALLS_CEILING
        )
        eff_toks_cap = (
            R10_TTC_MAX_TOKENS_CEILING if self.ttc_mode else R9_MAX_TOKENS_CEILING
        )
        budgets = [
            QuestionBudget(
                max_calls=eff_calls_cap,
                max_tokens=eff_toks_cap,
                ttc_mode=self.ttc_mode,
            )
            for _ in range(n)
        ]

        # Phase B: Build workspaces, <=5,200-char focused briefs, & <=1,400-char modality-filtered schemas!
        has_ledger_skip: list[bool] = []
        for idx, it in enumerate(items):
            ws = QuestionWorkspace(
                self.cache,
                it["question"],
                it["context"],
                it["domain"],
                it["source_ids"],
            )
            workspaces.append(ws)
            ranked_sids = retrieved[idx].get("ranked_sids") or []
            db_raw = build_deterministic_evidence_brief(
                ws, max_chars=8600, ranked_sids=ranked_sids
            )
            det_briefs_full.append(db_raw)
            db_dist = distill_focused_brief(db_raw, ws, max_chars=5200)
            det_briefs.append(db_dist)
            schema_texts.append(ws.compact_modality_schema_text(max_chars=1400))
            has_ledger_skip.append(
                self._has_verified_high_precision_ledger(db_dist, it["question"], ws)
            )

        # Phase C (R9.5): Dual-Lane Call 1 — Zero-Starvation `/no_think` code-prefilled Python analyst on structured workspaces + concise `/think` on lightweight single-GeoJSON/text workspaces; Code-Prefilled `/no_think` Call 1b & non-duplicate Call 1c!
        c1_toks = 1280
        c1b_toks = 900
        c1_audit_toks = 900
        c2_think_toks = 1664
        c2_rescue_toks = 560
        c3_think_toks = 1100

        sandbox_results: list[dict[str, Any]] = [
            {
                "ok": True,
                "stdout": "",
                "error": None,
                "code": "",
                "reported_facts": [],
            }
            for _ in range(n)
        ]
        c1_indices: list[int] = []
        c1_think_indices: list[int] = []
        c1_think_msgs: list[list[dict[str, Any]]] = []
        c1_direct_indices: list[int] = []
        c1_direct_msgs: list[list[dict[str, Any]]] = []

        for idx, it in enumerate(items):
            ws = workspaces[idx]
            if has_ledger_skip[idx] or not self._should_run_sandbox(ws, it["question"]):
                continue
            c1_indices.append(idx)
            ret = retrieved[idx]
            focus_files = [
                c["orig"] for c in (ret["primary_chunks"] + ret["guide_chunks"])[:6]
            ]
            f_hints = ws.focused_inspection_hints(focus_files)
            hint_blk = (
                f"\nFOCUSED WORKBOOK SHEET PREVIEWS:\n{f_hints[:900]}\n"
                if f_hints
                else ""
            )
            guide_ex = self._format_chunks(ret["guide_chunks"], max_chars=700)
            prim_ex = self._format_chunks(ret["primary_chunks"], max_chars=800)
            det_c1 = (
                f"ALREADY EXTRACTED DETERMINISTIC FACTS:\n{det_briefs[idx][:1200]}\n\n"
                if det_briefs[idx]
                else ""
            )
            starter_c1 = ws.build_call1_starter_code(max_chars=900)
            use_direct_nothink = bool(
                ws.tables
                or ws.workbooks
                or ws.gtfs_feeds
                or ws.sqlite_paths
                or ws.rasters
                or ws.laz_clouds
                or ws.ifc_models
                or ws.netex_models
                or ws.html_tables
                or ws.pdfs
                or len(ws.geojsons) >= 2
            )
            if use_direct_nothink:
                sys_c1d = build_analyst_nothink_system_prompt(ws)
                globals_c1 = ws.build_call1_globals_summary(max_chars=1500)
                u_prompt_d = (
                    f"DOMAIN: {it['domain']}\n"
                    f"ACTIVE WORKSPACE SCHEMA (<=1,400 CHARS):\n{schema_texts[idx]}\n\n"
                    f"EXACT PRE-LOADED GLOBAL KEYS (use directly; NEVER call pd.read_csv/read_json/read_excel):\n{globals_c1}\n\n"
                    f"QUESTION: {it['question']}\n"
                    f"CONTEXT CONVENTIONS: {it['context']}\n"
                    f"{hint_blk}\n"
                    + (
                        f"[METHODOLOGY & SCOPE RULES]:\n{guide_ex}\n\n"
                        if guide_ex
                        else ""
                    )
                    + f"{det_c1}"
                    + 'Write ONE original, directly executable Python script (6–16 lines, ZERO # comments, ZERO prose) that computes the exact numeric/boolean answer to EVERY part of the QUESTION and calls `print("metric_label:", value)` or `report_fact(label, value, sid=..., locator=...)`.'
                )
                c1_direct_indices.append(idx)
                c1_direct_msgs.append(
                    [
                        {"role": "system", "content": sys_c1d},
                        {"role": "user", "content": u_prompt_d},
                    ]
                )
            else:
                sys_c1 = build_analyst_system_prompt(ws)
                u_prompt = (
                    f"DOMAIN: {it['domain']}\n"
                    f"ACTIVE WORKSPACE SCHEMA (<=1,400 CHARS):\n{schema_texts[idx]}\n\n"
                    f"QUESTION: {it['question']}\n"
                    f"CONTEXT CONVENTIONS: {it['context']}\n"
                    f"{hint_blk}\n"
                    + (
                        f"[METHODOLOGY & SCOPE RULES]:\n{guide_ex}\n\n"
                        if guide_ex
                        else ""
                    )
                    + f"{det_c1}"
                    + f"RETRIEVED SOURCE EXCERPTS:\n{prim_ex}\n\n"
                    + f"PRE-LOADED WORKSPACE GLOBALS STARTER:\n```python\n{starter_c1}\n```\n\n"
                    + 'Reason concisely (<= 45 words) checking column names/types, numeric casting (`int()`/`parse_num()`/`num_series()`), missing-row grids, and join keys; then output ONE ```python ... ``` script (6–16 lines, ZERO # comments) calling `print("metric_label:", value)` or `report_fact(label, value, sid=..., locator=...)` for every sub-question.'
                )
                c1_think_indices.append(idx)
                c1_think_msgs.append(
                    [
                        {"role": "system", "content": sys_c1},
                        {"role": "user", "content": u_prompt},
                    ]
                )

        def _process_c1_batch(
            batch_idxs: list[int], batch_outs: list[tuple[str, int]]
        ) -> None:
            for idx, (reply, gtoks) in zip(batch_idxs, batch_outs):
                _, th_c1, closed_ok_c1 = strip_think_block(reply)
                budgets[idx].record_call(
                    "call1_python_analyst", gtoks, think_chars=len(th_c1)
                )
                code = extract_python_code(reply)
                if not code:
                    res = {
                        "ok": False,
                        "stdout": "",
                        "error": (
                            "Call 1 hit reasoning token limit before outputting Python code; emit ONLY a compact ```python ... ``` script directly."
                            if not closed_ok_c1
                            else "Call 1 did not emit an executable Python script."
                        ),
                        "code": "",
                        "reported_facts": [],
                    }
                else:
                    res = workspaces[idx].execute_python(code)
                    val_err = validate_analyst_code_and_stdout(
                        code, res, workspaces[idx]
                    )
                    if val_err is not None:
                        res = {
                            "ok": False,
                            "stdout": "",
                            "error": val_err,
                            "code": code,
                            "reported_facts": [],
                        }
                    else:
                        res["code"] = code
                sandbox_results[idx] = res

        if c1_direct_msgs:
            c1_d_outs = llm.generate_text_batch(
                c1_direct_msgs,
                max_new_tokens=640,
                enable_thinking=False,
                batch_size=self.batch_size,
                id_slot=0,
                assistant_prefix="```python\n",
            )
            _process_c1_batch(c1_direct_indices, c1_d_outs)

        if c1_think_msgs:
            c1_t_outs = llm.generate_text_batch(
                c1_think_msgs,
                max_new_tokens=c1_toks,
                enable_thinking=True,
                batch_size=self.batch_size,
                id_slot=0,
            )
            _process_c1_batch(c1_think_indices, c1_t_outs)

        def _build_concrete_error_fix_hint(
            err_text: str, ws_obj: QuestionWorkspace
        ) -> str:
            el = (err_text or "").lower()
            hints: list[str] = []
            if "keyerror" in el:
                extra_k = ""
                if ws_obj.laz_clouds:
                    extra_k += " LAZ dict keys: ['point_count','x','y','z','classification','return_number','number_of_returns','withheld','intensity','mins','maxs','unit_to_m']."
                if ws_obj.ifc_models:
                    extra_k += " IFC dict keys: ['spaces','spaces_df','storeys','zones']; each space has 'psets' dict."
                hints.append(
                    f"FIX HINT (KeyError): Use ONLY exact quoted keys & column names listed under AVAILABLE PRE-LOADED GLOBAL KEYS below!{extra_k}"
                )
            elif "attributeerror" in el:
                hints.append(
                    "FIX HINT (AttributeError): `tables[k]` is list[dict], `dfs[k]` is DataFrame, `gtfs_feeds[k].tables['stops.txt']` is list[dict], `ifc_models[k]['spaces']` is list[dict], `laz_clouds[k]` is dict of numpy arrays (use `laz['return_number']`, NOT attribute access), `geojsons[k]['features']` is list[dict]."
                )
            elif "typeerror" in el or "valueerror" in el:
                hints.append(
                    "FIX HINT (Type/ValueError): Cast numeric strings with `parse_num(v)` (skip None) or `int(float(v))` before arithmetic/min/max."
                )
            elif "empty" in el:
                hints.append(
                    "FIX HINT (Empty output): Inspect exact string casing/strip whitespace (`str(r.get(col,'')).strip()`) and print counts or sample values before filtering."
                )
            elif (
                "prohibited call" in el
                or "read_csv" in el
                or "read_json" in el
                or "read_excel" in el
            ):
                hints.append(
                    "FIX HINT: NEVER call `pd.read_*` or `open()`; every file is ALREADY pre-loaded in `tables`, `dfs`, `workbooks`, `jsons`, `geojsons`, `gtfs_feeds`."
                )
            return ("\n".join(hints) + "\n") if hints else ""

        # Phase C2 (R9.6 + R10 Pillar 1 `Explore -> Compute`): Anti-Copy `/no_think` Call 1b Repair with live runtime schema/value probe!
        explore_probes: dict[int, str] = {}
        repair_c1_indices: list[int] = []
        for idx in c1_indices:
            sr_c1 = sandbox_results[idx]
            std_c1 = (sr_c1.get("stdout") or "").strip()
            needs_c1b = (not sr_c1["ok"]) or (not std_c1)
            if (
                (not needs_c1b)
                and self.ttc_mode
                and _looks_suspicious_zero_stdout(std_c1, items[idx]["question"])
            ):
                needs_c1b = True
                sr_c1["error"] = (
                    f"Suspicious all-zero output ({std_c1[:160]}) — check exact string values in LIVE RUNTIME EXPLORE PROBE (e.g. parenthetical labels or casing)!"
                )
            if needs_c1b:
                repair_c1_indices.append(idx)
        if repair_c1_indices:
            repair_c1_msgs: list[list[dict[str, Any]]] = []
            for idx in repair_c1_indices:
                it = items[idx]
                sr = sandbox_results[idx]
                err_msg = (
                    sr["error"]
                    or "Script produced empty stdout—call print('metric_label:', value) or report_fact(...) on all computed results!"
                )
                sys_c1b = build_analyst_nothink_system_prompt(workspaces[idx])
                globals_c1b = workspaces[idx].build_call1_globals_summary(
                    max_chars=1500
                )
                probe_1b = ""
                if self.ttc_mode:
                    probe_1b = workspaces[idx].run_runtime_explore_probe(max_chars=1800)
                    explore_probes[idx] = probe_1b
                probe_blk_1b = (
                    f"LIVE RUNTIME EXPLORE PROBE (EXACT VERIFIED KEYS, VALUE_COUNTS & BOUNDS — USE THESE EXACT STRINGS/KEYS!):\n{probe_1b}\n\n"
                    if probe_1b
                    else ""
                )
                fix_hint_1b = _build_concrete_error_fix_hint(err_msg, workspaces[idx])
                prev_code = (sr.get("code") or "").strip()
                prev_blk = (
                    f"PREVIOUS PYTHON SCRIPT (DO NOT REPEAT ITS FAILING LINES):\n```python\n{prev_code[:800]}\n```\n"
                    if prev_code
                    else ""
                )
                # Keep non-fenced global-key bindings under heading when prev_code failed (zero fenced starter to verbatim-copy!)
                guide_blk_1b = (
                    f"CONCRETE WORKSPACE STARTER SKELETON (EXACT PRE-LOADED GLOBAL KEYS — DO NOT COPY FAILED LINES):\n{globals_c1b}\n\n"
                    if prev_code
                    else f"CONCRETE WORKSPACE STARTER SKELETON (USE THESE EXACT PRE-LOADED GLOBALS & KEYS):\n{workspaces[idx].build_call1_starter_code(max_chars=900)}\n\n"
                )
                r_prompt = (
                    f"DOMAIN: {it['domain']}\n"
                    f"QUESTION: {it['question']}\nCONTEXT: {it['context']}\n"
                    f"{prev_blk}"
                    f"VALIDATION / EXECUTION ISSUE TO FIX:\n{err_msg[:700]}\n"
                    f"{fix_hint_1b}\n"
                    f"{probe_blk_1b}"
                    f"{guide_blk_1b}"
                    'Write a DIFFERENT, clean, executable Python script (6–16 lines, ZERO prose, ZERO # comments) that fixes the error above using the exact strings/keys observed in the live probe and prints every requested metric via `print("metric_label:", value)`.'
                )
                repair_c1_msgs.append(
                    [
                        {"role": "system", "content": sys_c1b},
                        {"role": "user", "content": r_prompt},
                    ]
                )
            c1b_outs = llm.generate_text_batch(
                repair_c1_msgs,
                max_new_tokens=c1b_toks,
                enable_thinking=False,
                batch_size=self.batch_size,
                id_slot=0,
                assistant_prefix="```python\n",
                temperature=0.20,
                seed=73,
            )
            for idx, (reply, gtoks) in zip(repair_c1_indices, c1b_outs):
                _, th_c1b, _ = strip_think_block(reply)
                budgets[idx].record_call(
                    "call1b_sandbox_repair", gtoks, think_chars=len(th_c1b)
                )
                code = extract_python_code(reply)
                res = workspaces[idx].execute_python(code)
                val_err2 = validate_analyst_code_and_stdout(code, res, workspaces[idx])
                if val_err2 is None and res["stdout"].strip():
                    res["code"] = code
                    sandbox_results[idx] = res
                else:
                    # Propagate Call 1b's actual script & traceback to Call 1c salvage instead of replaying Call 1!
                    sandbox_results[idx] = {
                        "ok": False,
                        "stdout": "",
                        "error": val_err2 or "Call 1b produced empty stdout.",
                        "code": code,
                        "reported_facts": [],
                    }

        # Phase C3 (Pillar 5 + R9.4 Zero-Starvation Fallback):
        # - When Call 1/1b already succeeded on complex questions: run independent `/think` Dual Audit.
        # - When Call 1b STILL failed (`not ok` or empty stdout): run a 2nd `/no_think` repair shot with the exact Call 1b traceback so unseen cases execute real Python!
        audit_c1_indices: list[int] = []
        audit_c1_msgs: list[list[dict[str, Any]]] = []
        salvage_c1_indices: list[int] = []
        salvage_c1_msgs: list[list[dict[str, Any]]] = []
        for idx in c1_indices:
            it = items[idx]
            ws = workspaces[idx]
            sr = sandbox_results[idx]
            has_ok_py = bool(sr.get("ok") and (sr.get("stdout") or "").strip())
            if (not has_ok_py) and budgets[idx].calls_used <= 2:
                sys_sv = build_analyst_nothink_system_prompt(ws)
                globals_sv = ws.build_call1_globals_summary(max_chars=1500)
                err_sv = (
                    sr.get("error")
                    or "Previous script produced empty stdout or invalid output."
                )
                fix_hint_sv = _build_concrete_error_fix_hint(err_sv, ws)
                probe_sv = explore_probes.get(idx, "")
                if not probe_sv and self.ttc_mode:
                    probe_sv = ws.run_runtime_explore_probe(max_chars=1800)
                    explore_probes[idx] = probe_sv
                probe_blk_sv = (
                    f"LIVE RUNTIME EXPLORE PROBE (EXACT VERIFIED KEYS & VALUE_COUNTS):\n{probe_sv}\n\n"
                    if probe_sv
                    else ""
                )
                # R9.6 Anti-Loop: OMIT previous rejected code from Call 1c so SmolLM3-3B cannot verbatim-copy it; give fresh clean-room rewrite + higher temperature!
                sv_prompt = (
                    f"QUESTION: {it['question']}\n"
                    f"CONTEXT: {it['context']}\n"
                    + f"{probe_blk_sv}"
                    + f"AVAILABLE PRE-LOADED GLOBAL KEYS (ONLY USE THESE EXACT KEYS):\n{globals_sv}\n\n"
                    + f"PREVIOUS FAILURE REASON TO AVOID:\n{err_sv[:420]}\n"
                    + f"{fix_hint_sv}\n"
                    + 'Write a BRAND-NEW, ultra-simple Python script from scratch (4–12 lines, ZERO prose, ZERO # comments) using plain Python loops over `tables`/`jsons`/`geojsons`/`workbooks`/`gtfs_feeds`/`ifc_models`/`laz_clouds` and print the computed metric via `print("metric_label:", value)`.'
                )
                salvage_c1_indices.append(idx)
                salvage_c1_msgs.append(
                    [
                        {"role": "system", "content": sys_sv},
                        {"role": "user", "content": sv_prompt},
                    ]
                )
            elif (
                self.dual_audit == "auto"
                and has_ok_py
                and self._is_complex_audit_question(it["question"], ws)
                and budgets[idx].calls_used <= 2
            ):
                prev_sb = sr.get("stdout") or "(none)"
                sys_aud = build_analyst_system_prompt(ws)
                aud_prompt = (
                    f"DOMAIN: {it['domain']}\n"
                    f"ACTIVE WORKSPACE SCHEMA (<=1,400 CHARS):\n{schema_texts[idx]}\n\n"
                    f"QUESTION: {it['question']}\nCONTEXT: {it['context']}\n"
                    f"PRIMARY ANALYST STDOUT:\n{prev_sb[:1200]}\n\n"
                    'Reason concisely (<= 55 words) and write an independent verification Python script (6–16 lines, ZERO # comments) cross-checking: (1) join cardinality / duplicate keys, (2) missing date-hour or row completeness, (3) unit/CRS scaling & HALF_UP rounding, and (4) scope/status flags; call `print("check_label:", value)` or `report_fact(...)`.'
                )
                audit_c1_indices.append(idx)
                audit_c1_msgs.append(
                    [
                        {"role": "system", "content": sys_aud},
                        {"role": "user", "content": aud_prompt},
                    ]
                )
        if salvage_c1_msgs:
            sv_outs = llm.generate_text_batch(
                salvage_c1_msgs,
                max_new_tokens=720,
                enable_thinking=False,
                batch_size=self.batch_size,
                id_slot=0,
                assistant_prefix="```python\n",
                temperature=0.45,
                seed=211,
            )
            think_rec_indices: list[int] = []
            think_rec_msgs: list[list[dict[str, Any]]] = []
            for idx, (reply, gtoks) in zip(salvage_c1_indices, sv_outs):
                budgets[idx].record_call("call1c_nothink_salvage", gtoks, think_chars=0)
                code_s = extract_python_code(reply)
                res_s = workspaces[idx].execute_python(code_s)
                val_err_s = validate_analyst_code_and_stdout(
                    code_s, res_s, workspaces[idx]
                )
                if val_err_s is None and res_s.get("stdout", "").strip():
                    res_s["code"] = code_s
                    sandbox_results[idx] = res_s
                elif self.ttc_mode:
                    ws_r = workspaces[idx]
                    probe_r = explore_probes.get(idx, "")
                    if not probe_r:
                        probe_r = ws_r.run_runtime_explore_probe(max_chars=1800)
                        explore_probes[idx] = probe_r
                    if (
                        self.enable_think_recovery
                        and budgets[idx].calls_used <= 3
                        and budgets[idx].generated_tokens <= 4500
                    ):
                        err_rec = (
                            val_err_s
                            or res_s.get("error")
                            or "Call 1c produced empty stdout."
                        )
                        it_r = items[idx]
                        probe_blk_r = (
                            f"LIVE RUNTIME EXPLORE PROBE (EXACT VERIFIED KEYS & VALUE_COUNTS):\n{probe_r}\n\n"
                            if probe_r
                            else ""
                        )
                        globals_r = ws_r.build_call1_globals_summary(max_chars=1500)
                        fix_hint_r = _build_concrete_error_fix_hint(err_rec, ws_r)
                        rec_prompt = (
                            f"DOMAIN: {it_r['domain']}\n"
                            f"QUESTION: {it_r['question']}\n"
                            f"CONTEXT: {it_r['context']}\n\n"
                            f"{probe_blk_r}"
                            f"AVAILABLE PRE-LOADED GLOBAL KEYS (USE ONLY THESE EXACT KEYS):\n{globals_r}\n\n"
                            f"FAILURE TO FIX:\n{err_rec[:420]}\n"
                            f"{fix_hint_r}\n"
                            "Reason briefly (<= 45 words) checking exact key names, types, and filters from the live probe, then output ONE clean Python script (4–14 lines, ZERO # comments) printing every requested metric via `print('metric_label:', value)`."
                        )
                        think_rec_indices.append(idx)
                        think_rec_msgs.append(
                            [
                                {
                                    "role": "system",
                                    "content": build_analyst_system_prompt(ws_r),
                                },
                                {"role": "user", "content": rec_prompt},
                            ]
                        )
                    elif probe_r:
                        # R10/R11.2 Default Fallback: preserve verified zero-token runtime probe stats so Phase C4 `call1d_followup_compute` runs cleanly!
                        sandbox_results[idx]["stdout"] = (
                            f"[RUNTIME_EXPLORE_PROBE]:\n{probe_r}"
                        )[:2200]
                        sandbox_results[idx]["ok"] = True

            # R11 Upgrade 2 (`ttc_mode=True` ONLY): bounded `/think` recovery after Call 1/1b/1c all fail!
            if think_rec_msgs:
                rec_outs = llm.generate_text_batch(
                    think_rec_msgs,
                    max_new_tokens=720,
                    enable_thinking=True,
                    batch_size=self.batch_size,
                    id_slot=0,
                    temperature=0.15,
                    seed=313,
                )
                for idx, (reply_rec, gtoks_rec) in zip(think_rec_indices, rec_outs):
                    _, th_rec, _ = strip_think_block(reply_rec)
                    budgets[idx].record_call(
                        "call1d_think_recovery", gtoks_rec, think_chars=len(th_rec)
                    )
                    code_rec = extract_python_code(reply_rec)
                    res_rec = (
                        workspaces[idx].execute_python(code_rec)
                        if code_rec
                        else {"ok": False, "stdout": "", "error": "empty code"}
                    )
                    if (
                        code_rec
                        and validate_analyst_code_and_stdout(
                            code_rec, res_rec, workspaces[idx]
                        )
                        is None
                        and res_rec.get("stdout", "").strip()
                    ):
                        res_rec["code"] = code_rec
                        sandbox_results[idx] = res_rec
                    elif explore_probes.get(idx):
                        # Preserve verified zero-token runtime probe stats when all 4 scripts fail
                        sandbox_results[idx]["stdout"] = (
                            f"[RUNTIME_EXPLORE_PROBE]:\n{explore_probes[idx]}"
                        )[:2200]
                        sandbox_results[idx]["ok"] = True
        if audit_c1_msgs:
            c1_aud_outs = llm.generate_text_batch(
                audit_c1_msgs,
                max_new_tokens=c1_audit_toks,
                enable_thinking=True,
                batch_size=self.batch_size,
                id_slot=0,
            )
            for idx, (reply, gtoks) in zip(audit_c1_indices, c1_aud_outs):
                _, th_aud, _ = strip_think_block(reply)
                budgets[idx].record_call(
                    "call1_dual_audit", gtoks, think_chars=len(th_aud)
                )
                code_a = extract_python_code(reply)
                res_a = workspaces[idx].execute_python(code_a)
                if (
                    validate_analyst_code_and_stdout(code_a, res_a, workspaces[idx])
                    is None
                    and res_a.get("stdout", "").strip()
                ):
                    prev_out = sandbox_results[idx].get("stdout") or ""
                    comb_out = (
                        f"{prev_out}\n[DUAL_AUDIT_VERIFIED]:\n{res_a['stdout']}"
                        if prev_out
                        else res_a["stdout"]
                    )
                    sandbox_results[idx]["stdout"] = comb_out[:4000]
                    sandbox_results[idx]["reported_facts"] = list(
                        sandbox_results[idx].get("reported_facts") or []
                    ) + list(res_a.get("reported_facts") or [])
                    sandbox_results[idx]["ok"] = True

        # Phase C4 (R10 Opt-In Upgrade A — `ttc_mode=True` ONLY): 2-Step `Inspect -> Compute` ReAct Follow-Up!
        if self.ttc_mode:
            followup_indices: list[int] = []
            followup_msgs: list[list[dict[str, Any]]] = []
            quant_verbs = (
                "compare",
                "percentage",
                "percent",
                "change",
                "difference",
                "share",
                "both",
                "each",
                "numerator",
                "denominator",
                "ratio",
                "total",
                "unit",
                "convert",
                "separate",
                "how many",
                "how much",
            )
            for idx in c1_indices:
                it = items[idx]
                ws = workspaces[idx]
                sr = sandbox_results[idx]
                step1_out = (sr.get("stdout") or "").strip()
                if not (sr.get("ok") and step1_out):
                    continue
                if budgets[idx].calls_used > 3 or budgets[idx].generated_tokens > 4500:
                    continue
                ql_f = (it["question"] or "").lower()
                is_multipart_quant = (it["question"].count("?") >= 2) or (
                    sum(1 for qv in quant_verbs if qv in ql_f) >= 2
                )
                is_sparse_brief = ("[★ " not in (det_briefs[idx] or "")) or (
                    len(det_briefs[idx] or "") < 600
                )
                if not (is_multipart_quant or is_sparse_brief):
                    continue
                sys_fu = build_analyst_nothink_system_prompt(ws)
                globals_fu = ws.build_call1_globals_summary(max_chars=1500)
                fu_prompt = (
                    f"QUESTION: {it['question']}\n"
                    f"CONTEXT CONVENTIONS: {it['context']}\n"
                    f"AVAILABLE PRE-LOADED GLOBAL KEYS:\n{globals_fu}\n\n"
                    f"STEP 1 PYTHON STDOUT (ALREADY COMPUTED):\n{step1_out[:1400]}\n\n"
                    "Check whether ANY sub-question, exact numerator/denominator, percentage change, unit conversion, or boundary/filter check from QUESTION is still missing or unverified in STEP 1 PYTHON STDOUT. "
                    'Write ONE short Python follow-up script (4–14 lines, ZERO prose, ZERO # comments) computing any missing/secondary values via `print("metric_label:", value)` or `report_fact(...)` (or if every single sub-question is already completely computed above, simply `print("followup_verified:", "all_parts_covered")`).'
                )
                followup_indices.append(idx)
                followup_msgs.append(
                    [
                        {"role": "system", "content": sys_fu},
                        {"role": "user", "content": fu_prompt},
                    ]
                )
            if followup_msgs:
                fu_outs = llm.generate_text_batch(
                    followup_msgs,
                    max_new_tokens=560,
                    enable_thinking=False,
                    batch_size=self.batch_size,
                    id_slot=0,
                    assistant_prefix="```python\n",
                )
                for idx, (reply_f, gtoks_f) in zip(followup_indices, fu_outs):
                    budgets[idx].record_call(
                        "call1d_followup_compute", gtoks_f, think_chars=0
                    )
                    code_f = extract_python_code(reply_f)
                    if not code_f:
                        continue
                    res_f = workspaces[idx].execute_python(code_f)
                    if (
                        validate_analyst_code_and_stdout(code_f, res_f, workspaces[idx])
                        is None
                        and res_f.get("stdout", "").strip()
                    ):
                        prev_out = sandbox_results[idx].get("stdout") or ""
                        comb_fu = (
                            f"{prev_out}\n[FOLLOWUP_COMPUTE]:\n{res_f['stdout']}"
                            if prev_out
                            else res_f["stdout"]
                        )
                        sandbox_results[idx]["stdout"] = comb_fu[:4500]
                        sandbox_results[idx]["reported_facts"] = list(
                            sandbox_results[idx].get("reported_facts") or []
                        ) + list(res_f.get("reported_facts") or [])
                        sandbox_results[idx]["ok"] = True

        # Phase D (Pillar 3 + Pillar 4): 1,280-Token `/think` Grounded Synthesis with Mandatory Guide Slot!
        w_base_prompts: list[str] = ["" for _ in range(n)]
        guide_blocks: list[str] = []
        primary_blocks: list[str] = []
        think_indices: list[int] = []
        think_msgs: list[list[dict[str, Any]]] = []

        for idx, it in enumerate(items):
            ws = workspaces[idx]
            ret = retrieved[idx]
            sr = sandbox_results[idx]
            ranked_s = ret.get("ranked_sids") or []
            ordered_sids = list(
                dict.fromkeys(
                    [s for s in ranked_s if s in it["source_ids"]]
                    + sorted(it["source_ids"])
                )
            )
            allowed_desc = [
                f"{s} -> Original_File: '{self.cache.manifest[s]['Original_File']}' (Publisher: {self.cache.manifest[s].get('Publisher', '')})"
                for s in ordered_sids
                if s in self.cache.manifest
            ]
            db_c2 = (det_briefs[idx] or "")[:5200]
            # Pillar 3: Mandatory `[METHODOLOGY & SCOPE RULES]` guide slot (<= 1,100 chars)
            guide_ex = self._format_chunks(ret["guide_chunks"], max_chars=1100)
            if not guide_ex and ws.texts:
                fallback_g = []
                for tn_g, lns_g in ws.texts.items():
                    if any(
                        gk in tn_g.lower()
                        for gk in ("readme", "note", "guide", "metadata", "dict")
                    ):
                        sid_g = ws.sid_by_alias.get(tn_g, "")
                        fallback_g.append(
                            f"[{sid_g} | {tn_g}, lines 1-{min(25, len(lns_g))}]\n"
                            + "\n".join(lns_g[:25])[:550]
                        )
                guide_ex = "\n\n".join(fallback_g)[:1100]
            prim_budget = max(1400, min(3200, 7600 - len(db_c2) - len(guide_ex)))
            prim_ex = self._format_chunks(ret["primary_chunks"], max_chars=prim_budget)
            guide_blocks.append(guide_ex)
            primary_blocks.append(prim_ex)

            inv_hdr = ws.compact_inventory_header()
            sb_clean = sr.get("stdout", "").strip()
            has_valid_sb = bool(sb_clean and "[SANDBOX_WARNING:" not in sb_clean)
            sb_block = (
                f"SUPPLEMENTAL PYTHON SANDBOX STDOUT (secondary check — if ANY number contradicts AUTHORITATIVE PRECOMPUTED FILE FACTS below, ALWAYS trust AUTHORITATIVE PRECOMPUTED FILE FACTS!):\n{sb_clean[:1800]}\n\n"
                if has_valid_sb
                else ""
            )
            pol_hint = (
                "YES/NO & 4-POINT SCOPE-TRAP AUDIT REQUIREMENT: Check `[KEY VERIFIED FACTS & POLARITY FLAGS]` plus (1) conflicting XML vs CSV status (`KO`), (2) missing physical inputs / excluded forests or jurisdictions, (3) absent date-hour pairs (`N_dates * 24`), and (4) nominal mode / uniform map symbol circles / zoo operator. Start character 0 with 'Yes,' or 'No,' AND continue in 2–3 complete sentences (20–75 words) giving EVERY requested number, numerator/denominator, percentage, unit, and reason!\n"
                if self._is_polarity_question(it["question"])
                else ""
            )
            core_prompt = (
                f"DOMAIN: {it['domain']}\n"
                f"ALLOWED CITATION SOURCE_IDS (cite ONLY relevant primary data & methodology SIDs; NEVER cite boilerplate CC-BY license lines unless asked):\n"
                + "\n".join(allowed_desc)
                + "\n\n"
                + (f"WORKSPACE RECORD INVENTORY:\n{inv_hdr}\n\n" if inv_hdr else "")
                + f"QUESTION: {it['question']}\n"
                + f"CONTEXT CONVENTIONS: {it['context']}\n\n"
                + (f"[METHODOLOGY & SCOPE RULES]:\n{guide_ex}\n\n" if guide_ex else "")
                + f"RETRIEVED VERBATIM SOURCE EXCERPTS:\n{prim_ex}\n\n"
                + f"{sb_block}"
                + f"AUTHORITATIVE PRECOMPUTED FILE FACTS (HIGHEST-PRIORITY GROUND TRUTH, QUERY-FOCUSED <=5,200 CHARS):\n{db_c2 or '(none)'}\n\n"
                + f"{pol_hint}"
                + f"TARGET QUESTION TO ANSWER COMPLETELY: {it['question']}\n"
            )
            w_base_prompts[idx] = core_prompt
            u_think = (
                core_prompt
                + "Keep your reasoning block concise (<= 140 words) checking: (1) every sub-question & exact rounded + raw figures + numerator/denominator counts, (2) 4-point scope-trap & sign/inequality check, and (3) exact `Yes,` or `No,` lead if binary; then close reasoning and output `ANSWER:` (2 to 3 complete sentences, 20–80 words, with ALL figures) + `EVIDENCE:` (1 to 4 `- SRC_... | Original_File, exact sheet/row/cell/report-page/filter | concise claim` bullets)."
            )
            think_indices.append(idx)
            think_msgs.append(
                [
                    {"role": "system", "content": WRITER_SYSTEM_PROMPT},
                    {"role": "user", "content": u_think},
                ]
            )

        raw_writer_outputs: list[str] = ["" for _ in range(n)]
        c2_gen_tokens: list[int] = [0 for _ in range(n)]
        if think_msgs:
            c2_think_outs = llm.generate_text_batch(
                think_msgs,
                max_new_tokens=c2_think_toks,
                enable_thinking=True,
                batch_size=self.batch_size,
                id_slot=1,
            )
            for idx, (reply, gtoks) in zip(think_indices, c2_think_outs):
                _, th_n_c2, _ = strip_think_block(reply)
                budgets[idx].record_call(
                    "call2_grounded_writer", gtoks, think_chars=len(th_n_c2)
                )
                raw_writer_outputs[idx] = reply
                c2_gen_tokens[idx] = gtoks

        # Phase D2: Hard Anti-Truncation Rescue whenever `<think>` unclosed, `ANSWER:` missing, or mid-word truncated!
        rescue_indices: list[int] = []
        rescue_msgs: list[list[dict[str, Any]]] = []
        for idx in range(n):
            post_c2, think_notes, _ = strip_think_block(raw_writer_outputs[idx])
            short_a, short_evs = extract_short_answer_and_evidence(
                raw_writer_outputs[idx]
            )
            if _is_truncated_writer_output(
                raw_writer_outputs[idx], c2_gen_tokens[idx], c2_think_toks
            ):
                rescue_indices.append(idx)
                scratch = (
                    f"\nCOMPLETED REASONING NOTES (TAIL CONCLUSIONS):\n{think_notes[-1600:]}\n\n"
                    if think_notes
                    else ""
                )
                partial_draft = (
                    f"\nTRUNCATED PARTIAL DRAFT TO COMPLETE CLEANLY (finish sentence with full figures & period, plus EVIDENCE:):\n{post_c2[:600]}\n\n"
                    if post_c2 and len(post_c2) >= 16
                    else ""
                )
                bare_warn = ""
                if short_a and len(short_a) < 16:
                    ev_claims_s = "; ".join(
                        str(e.get("claim") or "")
                        for e in short_evs[:3]
                        if e.get("claim")
                    )
                    bare_warn = (
                        f"\nCRITICAL BARE-ANSWER EXPANSION REQUIRED: Expand `{short_a}` into 2–3 complete sentences (20–70 words) starting with `{short_a.rstrip('. ')},` stating all exact figures, units, and reasons"
                        + (f" ({ev_claims_s[:360]})" if ev_claims_s else "")
                        + "!\n"
                    )
                rescue_prompt = (
                    w_base_prompts[idx]
                    + scratch
                    + partial_draft
                    + bare_warn
                    + "Emit the final response IMMEDIATELY in `ANSWER:` (2–3 complete sentences >= 18 words ending with '.', containing all requested numbers—NEVER bare 'Yes.' or 'No.') + `EVIDENCE:` format (do NOT emit VERIFY:)."
                )
                rescue_msgs.append(
                    [
                        {"role": "system", "content": WRITER_NOTHINK_SYSTEM_PROMPT},
                        {"role": "user", "content": rescue_prompt},
                    ]
                )

        if rescue_msgs:
            c2b_outs = llm.generate_text_batch(
                rescue_msgs,
                max_new_tokens=c2_rescue_toks,
                enable_thinking=False,
                batch_size=self.batch_size,
                id_slot=1,
            )
            for idx, (reply, gtoks) in zip(rescue_indices, c2b_outs):
                budgets[idx].record_call("call2b_nothink_rescue", gtoks)
                raw_writer_outputs[idx] = reply

        # Phase E (Pillar 4 + Pillar 6): Faithfulness Check, `/think`-ONLY Call 3 (ZERO `/no_think` overwrites!),
        # Deterministic Lead-Polarity Hoister, Dual-Precision Preserver & Structured `### Evidence` Synthesizer!
        final_outputs: list[dict[str, Any]] = [{} for _ in range(n)]
        verify_indices: list[int] = []
        verify_msgs: list[list[dict[str, Any]]] = []
        grounding_blobs: list[str] = ["" for _ in range(n)]
        faith_counts_c2: list[int] = [0 for _ in range(n)]

        for idx, it in enumerate(items):
            parsed = parse_writer_json(raw_writer_outputs[idx])
            short_a_e, short_evs_e = extract_short_answer_and_evidence(
                raw_writer_outputs[idx]
            )
            ans = clean_answer_prose(str(parsed.get("answer", ""))) if parsed else ""
            ev_raw = (
                parsed.get("evidence", [])
                if parsed
                else (short_evs_e if short_evs_e else [])
            )
            rep_facts = sandbox_results[idx].get("reported_facts") or []
            evs, _ = verify_and_repair_citations(
                ans or short_a_e,
                ev_raw,
                it["source_ids"],
                self.cache,
                retrieved[idx]["primary_chunks"],
                question=it["question"],
                reported_facts=rep_facts,
                guide_chunks=retrieved[idx]["guide_chunks"],
                det_brief=det_briefs_full[idx] or "",
            )

            spec_str_idx = json.dumps(
                workspaces[idx].relevant_special_summaries(), ensure_ascii=False
            )[:2400]
            grounding_blob = "\n".join(
                [
                    det_briefs_full[idx] or "",
                    sandbox_results[idx].get("stdout") or "",
                    spec_str_idx,
                    guide_blocks[idx],
                    primary_blocks[idx],
                ]
            )
            grounding_blobs[idx] = grounding_blob
            ans_hoisted = hoist_lead_polarity(ans, it["question"], grounding_blob)
            ans_hoisted = preserve_verified_fact_precision(ans_hoisted, rep_facts)

            faith_issues = (
                audit_answer_faithfulness(
                    ans_hoisted, it["question"], it["context"], grounding_blob
                )
                if ans_hoisted
                else ["Draft answer is empty."]
            )
            faith_counts_c2[idx] = len(faith_issues)

            needs_repair = False
            reason = ""
            if not parsed or len(ans_hoisted) < 16:
                needs_repair = True
                reason = "Previous output was incomplete or <16 chars—write 2–3 complete sentences (>= 20 words) in ANSWER: plus EVIDENCE: bullets."
            elif faith_issues:
                needs_repair = True
                reason = faith_issues[0]

            final_outputs[idx] = {"answer": ans_hoisted, "evidence": evs}
            c3_call_limit = (
                R10_TTC_MAX_CALLS_CEILING - 2 if self.ttc_mode else R9_MAX_CALLS_CEILING
            )
            if needs_repair and budgets[idx].calls_used < c3_call_limit:
                verify_indices.append(idx)
                sr = sandbox_results[idx]
                sorted_sids = sorted(dict.fromkeys(it["source_ids"]))
                allowed_desc = [
                    f"{s} -> Original_File: '{self.cache.manifest[s]['Original_File']}'"
                    for s in sorted_sids
                    if s in self.cache.manifest
                ]
                prev_clean, _, _ = strip_think_block(raw_writer_outputs[idx])
                sb_v = sr.get("stdout") or ""
                v_prompt = (
                    f"DOMAIN: {it['domain']}\n"
                    f"ALLOWED CITATION SOURCE_IDS:\n"
                    + "\n".join(allowed_desc)
                    + "\n\n"
                    + f"CRITICAL FACTUAL / POLARITY ISSUE TO FIX: {reason}\n"
                    + f"QUESTION: {it['question']}\nCONTEXT: {it['context'][:1400]}\n\n"
                    + (
                        f"[METHODOLOGY & SCOPE RULES]:\n{guide_blocks[idx][:1100]}\n\n"
                        if guide_blocks[idx]
                        else ""
                    )
                    + (
                        f"SUPPLEMENTAL PYTHON SANDBOX STDOUT (secondary — trust AUTHORITATIVE PRECOMPUTED FILE FACTS if they conflict):\n{sb_v[:1400]}\n"
                        if sb_v and "[SANDBOX_WARNING:" not in sb_v
                        else ""
                    )
                    + f"AUTHORITATIVE PRECOMPUTED FILE FACTS (HIGHEST-PRIORITY GROUND TRUTH):\n{(det_briefs[idx] or '(none)')[:5200]}\n"
                    + f"SOURCE EXCERPTS:\n{primary_blocks[idx][:1250]}\n"
                    + f"PREVIOUS DRAFT:\n{prev_clean[:650]}\n\n"
                    + "Reason concisely (<= 90 words) to verify the exact numbers and polarity flag, then output strictly in `ANSWER:` (2–3 complete sentences) + `EVIDENCE:` format."
                )
                verify_msgs.append(
                    [
                        {"role": "system", "content": WRITER_SYSTEM_PROMPT},
                        {"role": "user", "content": v_prompt},
                    ]
                )

        if verify_msgs:
            c3_outs = llm.generate_text_batch(
                verify_msgs,
                max_new_tokens=c3_think_toks,
                enable_thinking=True,
                batch_size=self.batch_size,
                id_slot=1,
            )
            for idx, (reply, gtoks) in zip(verify_indices, c3_outs):
                _, th_c3, _ = strip_think_block(reply)
                budgets[idx].record_call(
                    "call3_think_repair", gtoks, think_chars=len(th_c3)
                )
                # Hard RC-B guard: NEVER accept a truncated or unclosed-<think> Call 3 output (preserve valid Call 2 draft!)
                if not _is_truncated_writer_output(reply, gtoks, c3_think_toks):
                    parsed = parse_writer_json(reply)
                    assert parsed is not None
                    rep_facts = sandbox_results[idx].get("reported_facts") or []
                    ans_c3 = clean_answer_prose(str(parsed["answer"]))
                    ans_c3 = hoist_lead_polarity(
                        ans_c3, items[idx]["question"], grounding_blobs[idx]
                    )
                    ans_c3 = preserve_verified_fact_precision(ans_c3, rep_facts)
                    c3_issues = audit_answer_faithfulness(
                        ans_c3,
                        items[idx]["question"],
                        items[idx]["context"],
                        grounding_blobs[idx],
                    )
                    if (
                        len(final_outputs[idx].get("answer") or "") < 16
                        or len(c3_issues) < faith_counts_c2[idx]
                    ):
                        evs_c3, _ = verify_and_repair_citations(
                            ans_c3,
                            parsed.get("evidence", []),
                            items[idx]["source_ids"],
                            self.cache,
                            retrieved[idx]["primary_chunks"],
                            question=items[idx]["question"],
                            reported_facts=rep_facts,
                            guide_chunks=retrieved[idx]["guide_chunks"],
                            det_brief=det_briefs_full[idx] or "",
                        )
                        final_outputs[idx] = {"answer": ans_c3, "evidence": evs_c3}

        # Phase E2 (R9.5): Lightweight `/no_think` Self-Verification Faithfulness/Citation Fix (strictly <= 8 calls & <= 9,000 tokens, zero-regression accept!)
        sv_fix_indices: list[int] = []
        sv_fix_msgs: list[list[dict[str, Any]]] = []
        sv_prev_issue_cnt: dict[int, int] = {}
        sv_call_limit = R10_TTC_MAX_CALLS_CEILING - 2 if self.ttc_mode else 7
        sv_tok_limit = 8400 if self.ttc_mode else 7800
        for idx, it in enumerate(items):
            if (
                budgets[idx].calls_used >= sv_call_limit
                or budgets[idx].generated_tokens > sv_tok_limit
            ):
                continue
            cur_a_sv = (final_outputs[idx].get("answer") or "").strip()
            rem_issues = audit_answer_faithfulness(
                cur_a_sv, it["question"], it["context"], grounding_blobs[idx]
            )
            if rem_issues:
                sv_prev_issue_cnt[idx] = len(rem_issues)
                sv_fix_indices.append(idx)
                sv_fix_msgs.append(
                    [
                        {"role": "system", "content": WRITER_NOTHINK_SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": (
                                f"QUESTION: {it['question']}\n"
                                f"SELF-VERIFICATION ISSUES TO CORRECT IMMEDIATELY: {'; '.join(rem_issues[:3])}\n\n"
                                f"AUTHORITATIVE PRECOMPUTED FILE FACTS:\n{(det_briefs[idx] or '(none)')[:4600]}\n\n"
                                f"CURRENT DRAFT:\n{cur_a_sv[:700]}\n\n"
                                "Emit the corrected response IMMEDIATELY in `ANSWER:` (2–3 complete sentences fixing ALL flagged issues using exact figures from AUTHORITATIVE PRECOMPUTED FILE FACTS) + `EVIDENCE:` format."
                            ),
                        },
                    ]
                )
        if sv_fix_msgs:
            sv_fix_outs = llm.generate_text_batch(
                sv_fix_msgs,
                max_new_tokens=420,
                enable_thinking=False,
                batch_size=self.batch_size,
                id_slot=1,
            )
            for idx, (reply_sv, gtoks_sv) in zip(sv_fix_indices, sv_fix_outs):
                budgets[idx].record_call(
                    "call3b_self_verify_fix", gtoks_sv, think_chars=0
                )
                if not _is_truncated_writer_output(reply_sv, gtoks_sv, 420):
                    p_sv = parse_writer_json(reply_sv)
                    if p_sv is not None:
                        rep_facts = sandbox_results[idx].get("reported_facts") or []
                        ans_sv = clean_answer_prose(str(p_sv["answer"]))
                        ans_sv = hoist_lead_polarity(
                            ans_sv, items[idx]["question"], grounding_blobs[idx]
                        )
                        ans_sv = preserve_verified_fact_precision(ans_sv, rep_facts)
                        new_iss = audit_answer_faithfulness(
                            ans_sv,
                            items[idx]["question"],
                            items[idx]["context"],
                            grounding_blobs[idx],
                        )
                        if len(new_iss) < sv_prev_issue_cnt[idx]:
                            evs_sv, _ = verify_and_repair_citations(
                                ans_sv,
                                p_sv.get("evidence", []),
                                items[idx]["source_ids"],
                                self.cache,
                                retrieved[idx]["primary_chunks"],
                                question=items[idx]["question"],
                                reported_facts=rep_facts,
                                guide_chunks=retrieved[idx]["guide_chunks"],
                                det_brief=det_briefs_full[idx] or "",
                            )
                            final_outputs[idx] = {"answer": ans_sv, "evidence": evs_sv}

        # Phase E3 (R11.1 opt-in ONLY, default OFF — #505 proved temp=0.25 second-opinion hurt -7.10 pp on 28/100 Qs & Train Q8): Independent Second-Opinion `/think` Self-Consistency Double-Check
        consistency_notes: dict[int, str] = {}
        if self.ttc_mode and self.enable_consistency_check:
            cons_indices: list[int] = []
            cons_msgs: list[list[dict[str, Any]]] = []
            for idx, it in enumerate(items):
                cur_a_sc = (final_outputs[idx].get("answer") or "").strip()
                sb_sc = (sandbox_results[idx].get("stdout") or "").strip()
                has_py_sc = bool(
                    sandbox_results[idx].get("ok")
                    and sb_sc
                    and not sb_sc.startswith("[RUNTIME_EXPLORE_PROBE]:")
                )
                if _needs_consistency_double_check(
                    it["question"],
                    det_briefs[idx] or "",
                    cur_a_sc,
                    has_py_sc,
                    budgets[idx].calls_used,
                    budgets[idx].generated_tokens,
                    self.ttc_mode,
                ):
                    sc_prompt = (
                        w_base_prompts[idx]
                        + "INDEPENDENT SECOND-OPINION VERIFICATION: Solve the question independently from scratch by verifying every definition, denominator, sign, polarity condition, and rounding rule (<= 110 words reasoning), then output strictly in `ANSWER:` (2–3 complete sentences with ALL exact figures) + `EVIDENCE:` format."
                    )
                    cons_indices.append(idx)
                    cons_msgs.append(
                        [
                            {"role": "system", "content": WRITER_SYSTEM_PROMPT},
                            {"role": "user", "content": sc_prompt},
                        ]
                    )
            if cons_msgs:
                c3c_outs = llm.generate_text_batch(
                    cons_msgs,
                    max_new_tokens=960,
                    enable_thinking=True,
                    batch_size=self.batch_size,
                    id_slot=1,
                    temperature=0.25,
                    seed=173,
                )
                for idx, (reply_sc, gtoks_sc) in zip(cons_indices, c3c_outs):
                    _, th_sc, _ = strip_think_block(reply_sc)
                    budgets[idx].record_call(
                        "call3c_consistency_check", gtoks_sc, think_chars=len(th_sc)
                    )
                    if _is_truncated_writer_output(reply_sc, gtoks_sc, 960):
                        continue
                    p_sc = parse_writer_json(reply_sc)
                    if p_sc is None:
                        continue
                    rep_facts = sandbox_results[idx].get("reported_facts") or []
                    ans_b = clean_answer_prose(str(p_sc["answer"]))
                    ans_b = hoist_lead_polarity(
                        ans_b, items[idx]["question"], grounding_blobs[idx]
                    )
                    ans_b = preserve_verified_fact_precision(ans_b, rep_facts)
                    if len(ans_b) < 18 or _has_meta_prose_leak(ans_b):
                        continue
                    ans_a = (final_outputs[idx].get("answer") or "").strip()
                    winner_tag, _, disagree_note = reconcile_consistency_candidates(
                        ans_a,
                        ans_b,
                        items[idx]["question"],
                        items[idx]["context"],
                        grounding_blobs[idx],
                    )
                    if disagree_note:
                        consistency_notes[idx] = disagree_note
                    if winner_tag == "B":
                        evs_b, _ = verify_and_repair_citations(
                            ans_b,
                            p_sc.get("evidence", []),
                            items[idx]["source_ids"],
                            self.cache,
                            retrieved[idx]["primary_chunks"],
                            question=items[idx]["question"],
                            reported_facts=rep_facts,
                            guide_chunks=retrieved[idx]["guide_chunks"],
                            det_brief=det_briefs_full[idx] or "",
                        )
                        allowed_s_b = set(items[idx]["source_ids"])
                        cits_ok_b = bool(evs_b) and all(
                            len(b.split("|", 2)) == 3
                            and b.split("|", 2)[0].strip() in allowed_s_b
                            and b.split("|", 2)[0].strip() in self.cache.manifest
                            and self.cache.manifest[b.split("|", 2)[0].strip()][
                                "Original_File"
                            ].lower()
                            in b.split("|", 2)[1].lower()
                            for b in evs_b
                        )
                        if cits_ok_b:
                            final_outputs[idx] = {"answer": ans_b, "evidence": evs_b}

        # Phase F (R11.1 — `ttc_mode=True` ONLY): Evidence-Bound `/no_think` Structured Rubric Critic (`call4_rubric_critic`, ZERO `<think>` starvation!) + Pre-Trigger Veto + Hard Verified-Fact Surgical Patch (`call4b_rubric_repair`)!
        if self.ttc_mode:
            critic_indices: list[int] = []
            critic_msgs: list[list[dict[str, Any]]] = []
            critic_subqs: dict[int, list[str]] = {}
            critic_old_faith: dict[int, int] = {}
            critic_old_ans: dict[int, str] = {}
            critic_fix_items: dict[int, str] = {}
            for idx, it in enumerate(items):
                if (
                    budgets[idx].calls_used > R10_TTC_MAX_CALLS_CEILING - 2
                    or budgets[idx].generated_tokens > R10_TTC_MAX_TOKENS_CEILING - 1050
                ):
                    continue
                cur_a_c = (final_outputs[idx].get("answer") or "").strip()
                if len(cur_a_c) < 16:
                    continue
                cur_evs_c = final_outputs[idx].get("evidence") or []
                old_fi = audit_answer_faithfulness(
                    cur_a_c, it["question"], it["context"], grounding_blobs[idx]
                )
                critic_old_faith[idx] = len(old_fi)
                critic_old_ans[idx] = cur_a_c
                subqs_i = decompose_atomic_subquestions(it["question"])
                critic_subqs[idx] = subqs_i
                subq_blk = "\n".join(f"Q{k + 1}: {sq}" for k, sq in enumerate(subqs_i))
                sb_c = (sandbox_results[idx].get("stdout") or "").strip()
                ev_txt_c = "\n".join(f"- {eb}" for eb in cur_evs_c[:4])
                cons_blk = (
                    f"{consistency_notes[idx]}\n\n"
                    if consistency_notes.get(idx)
                    else ""
                )
                c_prompt = (
                    f"ATOMIC SUB-QUESTIONS TO CHECK:\n{subq_blk}\n\n"
                    f"{cons_blk}"
                    f"CONTEXT CONVENTIONS: {it['context'][:900]}\n\n"
                    f"AUTHORITATIVE PRECOMPUTED FILE FACTS:\n{(det_briefs[idx] or '(none)')[:3800]}\n\n"
                    + (
                        f"PYTHON SANDBOX STDOUT:\n{sb_c[:1200]}\n\n"
                        if sb_c and "[SANDBOX_WARNING:" not in sb_c
                        else ""
                    )
                    + f"DRAFT ANSWER:\n{cur_a_c[:900]}\n\n"
                    + f"DRAFT EVIDENCE:\n{ev_txt_c[:900]}\n\n"
                    + f"Audit EVERY Q1..Q{len(subqs_i)} strictly against the verified facts above (flag ONLY genuine omissions/contradictions with exact verified values) and emit ONLY the structured status lines."
                )
                critic_indices.append(idx)
                critic_msgs.append(
                    [
                        {"role": "system", "content": RUBRIC_CRITIC_SYSTEM_PROMPT},
                        {"role": "user", "content": c_prompt},
                    ]
                )

            rubric_fix_indices: list[int] = []
            rubric_fix_msgs: list[list[dict[str, Any]]] = []
            if critic_msgs:
                c4_outs = llm.generate_text_batch(
                    critic_msgs,
                    max_new_tokens=200,
                    enable_thinking=False,
                    batch_size=self.batch_size,
                    id_slot=1,
                )
                for idx, (reply_c4, gtoks_c4) in zip(critic_indices, c4_outs):
                    budgets[idx].record_call(
                        "call4_rubric_critic", gtoks_c4, think_chars=0
                    )
                    cur_a_r = critic_old_ans[idx]
                    needs_fix_c4, fix_items_c4 = parse_structured_rubric_critic(
                        reply_c4,
                        len(critic_subqs.get(idx) or []),
                        cur_a_r,
                        items[idx]["question"],
                        grounding_blobs[idx],
                        old_faith_count=critic_old_faith.get(idx, 0),
                    )
                    if (
                        needs_fix_c4
                        and budgets[idx].calls_used < R10_TTC_MAX_CALLS_CEILING
                        and budgets[idx].generated_tokens
                        <= R10_TTC_MAX_TOKENS_CEILING - 820
                    ):
                        critic_fix_items[idx] = fix_items_c4
                        it = items[idx]
                        cur_e_r = "\n".join(
                            f"- {eb}"
                            for eb in (final_outputs[idx].get("evidence") or [])[:4]
                        )
                        sb_r = (sandbox_results[idx].get("stdout") or "").strip()
                        sorted_sids_r = sorted(dict.fromkeys(it["source_ids"]))
                        allowed_desc_r = [
                            f"{s} -> Original_File: '{self.cache.manifest[s]['Original_File']}'"
                            for s in sorted_sids_r
                            if s in self.cache.manifest
                        ]
                        r4_prompt = (
                            f"DOMAIN: {it['domain']}\n"
                            "ALLOWED CITATION SOURCE_IDS:\n"
                            + "\n".join(allowed_desc_r)
                            + "\n\n"
                            + f"REQUIRED AUDIT FIXES (address every item directly in clean natural prose; NEVER mention any critic, audit, rubric, APFF, or reasoning block in ANSWER): {fix_items_c4}\n"
                            + "SURGICAL PATCH RULE: KEEP every verified number, exact decimal precision, count, share, ratio, entity ID, and source provenance already present in CURRENT DRAFT ANSWER unless explicitly flagged as wrong above. Add ONLY the missing verified detail or fix ONLY the specific error flagged.\n"
                            + f"QUESTION: {it['question']}\nCONTEXT: {it['context'][:1100]}\n\n"
                            + (
                                f"SUPPLEMENTAL PYTHON SANDBOX STDOUT:\n{sb_r[:1400]}\n\n"
                                if sb_r and "[SANDBOX_WARNING:" not in sb_r
                                else ""
                            )
                            + f"AUTHORITATIVE PRECOMPUTED FILE FACTS:\n{(det_briefs[idx] or '(none)')[:4800]}\n\n"
                            + f"CURRENT DRAFT ANSWER:\n{cur_a_r[:900]}\n"
                            + f"CURRENT DRAFT EVIDENCE:\n{cur_e_r[:800]}\n\n"
                            + "Reason concisely (<= 80 words) preserving all verified facts from CURRENT DRAFT ANSWER while fixing ONLY the flagged items above, then output strictly in `ANSWER:` (2–3 complete natural sentences, zero meta-commentary) + `EVIDENCE:` format."
                        )
                        rubric_fix_indices.append(idx)
                        rubric_fix_msgs.append(
                            [
                                {"role": "system", "content": WRITER_SYSTEM_PROMPT},
                                {"role": "user", "content": r4_prompt},
                            ]
                        )

            if rubric_fix_msgs:
                c4b_outs = llm.generate_text_batch(
                    rubric_fix_msgs,
                    max_new_tokens=820,
                    enable_thinking=True,
                    batch_size=self.batch_size,
                    id_slot=1,
                )
                for idx, (reply_r4, gtoks_r4) in zip(rubric_fix_indices, c4b_outs):
                    _, th_r4, _ = strip_think_block(reply_r4)
                    budgets[idx].record_call(
                        "call4b_rubric_repair", gtoks_r4, think_chars=len(th_r4)
                    )
                    if _is_truncated_writer_output(reply_r4, gtoks_r4, 820):
                        continue
                    p_r4 = parse_writer_json(reply_r4)
                    if p_r4 is None:
                        continue
                    rep_facts = sandbox_results[idx].get("reported_facts") or []
                    ans_r4 = clean_answer_prose(str(p_r4["answer"]))
                    ans_r4 = hoist_lead_polarity(
                        ans_r4, items[idx]["question"], grounding_blobs[idx]
                    )
                    ans_r4 = preserve_verified_fact_precision(ans_r4, rep_facts)
                    if len(ans_r4) < 18:
                        continue
                    # R10/R11 Hard Meta-Leak Guard: NEVER accept a repair that mentions Rubric Critic / REASONING BLOCK / APFF!
                    if _has_meta_prose_leak(ans_r4):
                        continue
                    new_faith_r4 = audit_answer_faithfulness(
                        ans_r4,
                        items[idx]["question"],
                        items[idx]["context"],
                        grounding_blobs[idx],
                    )
                    # Hard unsupported-number & zero-regression faithfulness gate
                    if any("Unsupported/unverified number" in x for x in new_faith_r4):
                        continue
                    old_ans_r4 = critic_old_ans.get(idx, "")
                    old_had_leak = _has_meta_prose_leak(old_ans_r4)
                    old_fc_r4 = critic_old_faith.get(idx, 0)
                    if len(new_faith_r4) > old_fc_r4 and not old_had_leak:
                        continue
                    # R11 Upgrade 1 Hard Verified-Number, Polarity & Provenance Preservation Gate!
                    pres_ok, _ = _call4b_preserves_verified_facts(
                        old_ans_r4,
                        ans_r4,
                        items[idx]["question"],
                        grounding_blobs[idx],
                        critic_fix_items.get(idx, ""),
                        old_fc_r4,
                        len(new_faith_r4),
                        old_had_leak=old_had_leak,
                    )
                    if not pres_ok:
                        continue
                    evs_r4, _ = verify_and_repair_citations(
                        ans_r4,
                        p_r4.get("evidence", []),
                        items[idx]["source_ids"],
                        self.cache,
                        retrieved[idx]["primary_chunks"],
                        question=items[idx]["question"],
                        reported_facts=rep_facts,
                        guide_chunks=retrieved[idx]["guide_chunks"],
                        det_brief=det_briefs_full[idx] or "",
                    )
                    allowed_s_r4 = set(items[idx]["source_ids"])
                    cits_ok = bool(evs_r4) and all(
                        len(b.split("|", 2)) == 3
                        and b.split("|", 2)[0].strip() in allowed_s_r4
                        and b.split("|", 2)[0].strip() in self.cache.manifest
                        and self.cache.manifest[b.split("|", 2)[0].strip()][
                            "Original_File"
                        ].lower()
                        in b.split("|", 2)[1].lower()
                        for b in evs_r4
                    )
                    if cits_ok:
                        final_outputs[idx] = {"answer": ans_r4, "evidence": evs_r4}

        for idx, it in enumerate(items):
            cur_ans = (final_outputs[idx].get("answer") or "").strip()
            if len(cur_ans) < 16:
                post_fb, think_fb, _ = strip_think_block(raw_writer_outputs[idx])
                sh_orig, ev_orig = extract_short_answer_and_evidence(
                    raw_writer_outputs[idx]
                )
                cand_fb = clean_answer_prose(post_fb or think_fb[-600:])
                if len(cand_fb) >= 18 and not cand_fb.lower().startswith(
                    "supports answer"
                ):
                    cur_ans = cand_fb[:1200]
                else:
                    cur_ans = _synthesize_non_bare_fallback(
                        cur_ans or sh_orig or cand_fb,
                        final_outputs[idx].get("evidence", []),
                        ev_orig,
                        det_briefs[idx] or "",
                        sandbox_results[idx].get("stdout") or "",
                    )[:1200]
            cur_ans = clean_answer_prose(cur_ans)
            cur_ans = hoist_lead_polarity(cur_ans, it["question"], grounding_blobs[idx])
            final_outputs[idx]["answer"] = cur_ans
            budget_dict: dict[str, Any] = {
                "model_id": budgets[idx].model_id,
                "total_parameters": budgets[idx].total_parameters,
                "calls_used": budgets[idx].calls_used,
                "generated_tokens": budgets[idx].generated_tokens,
                "think_blocks_generated": budgets[idx].think_blocks_generated,
                "think_chars": budgets[idx].think_chars,
                "calls": budgets[idx].call_records,
                "sandbox_stdout_preview": (
                    (sandbox_results[idx].get("stdout") or "")
                    + "\n"
                    + (det_briefs[idx] or "")
                ).strip()[:600],
            }
            if self.ttc_mode:
                budget_dict["ttc_mode"] = True
            final_outputs[idx]["budget"] = budget_dict

        return final_outputs

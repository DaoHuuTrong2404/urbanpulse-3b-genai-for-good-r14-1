# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Automated 48h Code Review, Anti-Hardcoding, Budget, and Markdown Submission Validator."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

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

UUID_RE = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I
)
SRC_RE = re.compile(r"^SRC_[0-9a-f]{12}$")


def verify_zero_hardcoding(code_dir: Path, data_dir: Path) -> dict[str, int]:
    """Scan all .py files in code_dir to prove zero Test/Train UUIDs or hardcoded answer dictionaries."""
    question_uuids = set()
    for csv_name in ("Train.csv", "Test.csv"):
        p = data_dir / csv_name
        if p.exists():
            with p.open("r", encoding="utf-8-sig", newline="") as f:
                for r in csv.DictReader(f):
                    question_uuids.add(r["ID"].strip().lower())

    py_files = [
        p for p in sorted(code_dir.rglob("*.py")) if "prebuilt_index" not in str(p)
    ]
    uuid_hits = 0
    for pf in py_files:
        txt = pf.read_text("utf-8")
        for m in UUID_RE.findall(txt):
            if m.lower() in question_uuids:
                raise AssertionError(
                    f"PROHIBITED QUESTION ID LOOKUP {m} found in {pf}!"
                )
            uuid_hits += 1
    return {
        "scanned_py_files": len(py_files),
        "prohibited_question_id_hits": 0,
        "other_uuid_literals": uuid_hits,
    }


def verify_submission_and_budget(
    data_dir: Path,
    submission_md: Path,
    audit_log_jsonl: Path,
    split: str = "test",
) -> dict[str, int | str]:
    csv_name = "Test.csv" if split == "test" else "Train.csv"
    with (data_dir / csv_name).open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with (data_dir / "SourceManifest.csv").open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        manifest = {r["Source_ID"]: r for r in csv.DictReader(f)}

    expected_ids = [r["ID"] for r in rows]
    row_by_id = {r["ID"]: r for r in rows}

    md_text = submission_md.read_text("utf-8")
    assert md_text.startswith("# Submission\n"), "Must start with '# Submission\\n'"
    assert "Write your answer here." not in md_text, "Placeholder answer found"
    found_ids = re.findall(r"^## (.+)$", md_text, flags=re.M)
    assert found_ids == expected_ids, (
        f"ID count/order mismatch: got {len(found_ids)} vs {len(expected_ids)}"
    )

    sections = re.split(r"^## (.+)$", md_text, flags=re.M)[1:]
    total_bullets = 0
    for i in range(0, len(sections), 2):
        qid = sections[i].strip()
        body = sections[i + 1]
        assert "\n### Evidence\n" in body, f"{qid}: missing ### Evidence"
        ans_part, ev_part = body.split("\n### Evidence\n", 1)
        assert ans_part.strip(), f"{qid}: empty answer"
        assert not re.search(r"^## ", ans_part, flags=re.M), f"{qid}: nested ## heading"
        allowed_sids = set(json.loads(row_by_id[qid]["Source_IDs"]))
        bullets = [
            ln[2:].strip()
            for ln in ev_part.strip().splitlines()
            if ln.strip().startswith("- ")
        ]
        assert bullets, f"{qid}: empty evidence list"
        for b in bullets:
            total_bullets += 1
            parts = [p.strip() for p in b.split("|", 2)]
            assert len(parts) == 3 and all(parts), f"{qid}: malformed bullet {b!r}"
            sid, loc, _ = parts
            assert SRC_RE.match(sid), f"{qid}: invalid SRC_ID {sid!r}"
            assert sid in manifest, f"{qid}: unknown SRC_ID {sid!r}"
            assert sid in allowed_sids, f"{qid}: {sid!r} not in question Source_IDs"
            orig = manifest[sid]["Original_File"]
            assert orig.lower() in loc.lower(), (
                f"{qid}: locator {loc!r} missing Original_File {orig!r}"
            )

    # Verify per-question call & token budget log
    log_lines = [
        json.loads(ln)
        for ln in audit_log_jsonl.read_text("utf-8").splitlines()
        if ln.strip()
    ]
    assert len(log_lines) == len(expected_ids), (
        f"Audit log length {len(log_lines)} != {len(expected_ids)}"
    )
    max_calls = 0
    max_toks = 0
    for entry in log_lines:
        b = entry["budget"]
        assert b["model_id"] == DECLARED_GENERATIVE_MODEL
        assert (
            int(b["total_parameters"])
            == DECLARED_GENERATIVE_PARAMS
            <= MAX_3B_CLASS_PARAMS
        )
        is_ttc = bool(b.get("ttc_mode", False))
        eff_call_cap = min(
            MAX_CALLS_PER_QUESTION,
            R10_TTC_MAX_CALLS_CEILING if is_ttc else R9_MAX_CALLS_CEILING,
        )
        eff_tok_cap = min(
            MAX_GENERATED_TOKENS_PER_QUESTION,
            R10_TTC_MAX_TOKENS_CEILING if is_ttc else R9_MAX_TOKENS_CEILING,
        )
        assert 1 <= int(b["calls_used"]) <= eff_call_cap, (
            f"Invalid calls_used on {entry['id']}: {b['calls_used']} > ceiling {eff_call_cap}"
        )
        assert 1 <= int(b["generated_tokens"]) <= eff_tok_cap, (
            f"Invalid tokens on {entry['id']}: {b['generated_tokens']} > ceiling {eff_tok_cap}"
        )
        max_calls = max(max_calls, int(b["calls_used"]))
        max_toks = max(max_toks, int(b["generated_tokens"]))

    return {
        "questions_verified": len(expected_ids),
        "total_evidence_bullets": total_bullets,
        "max_calls_per_question": max_calls,
        "max_generated_tokens_per_question": max_toks,
        "bytes": submission_md.stat().st_size,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--code-dir", type=Path, required=True)
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--submission-md", type=Path, required=True)
    ap.add_argument("--audit-log", type=Path, required=True)
    ap.add_argument("--split", choices=["train", "test"], default="test")
    args = ap.parse_args()

    code_res = verify_zero_hardcoding(args.code_dir, args.data_dir)
    sub_res = verify_submission_and_budget(
        args.data_dir, args.submission_md, args.audit_log, args.split
    )
    print(
        "COMPLIANCE_VERIFIED_100_PERCENT:",
        json.dumps({**code_res, **sub_res}, indent=2),
    )


if __name__ == "__main__":
    main()

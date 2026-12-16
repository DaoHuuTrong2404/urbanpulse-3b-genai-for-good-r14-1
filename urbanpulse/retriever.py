# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""Non-generative BM25Plus + GPU FP16 Cross-Encoder (BAAI/bge-reranker-v2-m3) Retriever (#35849 compliant)."""

from __future__ import annotations

import gc
import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"[A-Za-z0-9_.\-]+")


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if len(t) >= 2 or t.isdigit()]


class SimpleBM25Plus:
    """Zero-dependency pure-Python BM25+ scorer over a per-question candidate chunk pool."""

    def __init__(
        self, docs: list[str], k1: float = 1.5, b: float = 0.75, delta: float = 1.0
    ):
        self.k1 = k1
        self.b = b
        self.delta = delta
        self.toks = [tokenize(d) for d in docs]
        self.doc_lens = [len(t) for t in self.toks]
        self.avgdl = (sum(self.doc_lens) / len(self.doc_lens)) if self.doc_lens else 1.0
        self.n_docs = len(docs)
        df: Counter[str] = Counter()
        self.tfs: list[Counter[str]] = []
        for t in self.toks:
            c = Counter(t)
            self.tfs.append(c)
            for term in c:
                df[term] += 1
        self.idf = {
            term: math.log(1.0 + (self.n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def score_all(self, query: str) -> list[float]:
        q_terms = tokenize(query)
        scores = [0.0] * self.n_docs
        for i in range(self.n_docs):
            tf_i = self.tfs[i]
            dl = self.doc_lens[i]
            s = 0.0
            for qt in q_terms:
                f = tf_i.get(qt, 0)
                if f > 0:
                    idf = self.idf.get(qt, 0.0)
                    denom = f + self.k1 * (
                        1.0 - self.b + self.b * dl / max(self.avgdl, 1.0)
                    )
                    s += idf * (self.delta + (f * (self.k1 + 1.0)) / denom)
            scores[i] = s
        return scores


def _norm_snippet_sig(txt: str) -> set[str]:
    words = [w.lower() for w in re.findall(r"[A-Za-z0-9]{4,}", txt[:900])]
    return set(words[:80])


class HybridSourceRetriever:
    """Retrieves verifiable chunks from allowed Source_IDs + companion guides using BM25+ and GPU FP16 BGE CrossEncoder."""

    def __init__(
        self, index_dir: Path, use_reranker: bool = False, device: str = "cpu"
    ):
        self.index_dir = index_dir
        self.device = device
        chunks_list = json.loads((index_dir / "chunks.json").read_text("utf-8"))
        self.companions: dict[str, list[str]] = json.loads(
            (index_dir / "companions.json").read_text("utf-8")
        )
        self.chunks_by_sid: dict[str, list[dict[str, str]]] = defaultdict(list)
        for ch in chunks_list:
            self.chunks_by_sid[ch["sid"]].append(ch)

        self.reranker = None
        self.ce_dev = "cpu"
        if use_reranker:
            import torch
            from sentence_transformers import CrossEncoder

            force_cpu = os.environ.get("URBANPULSE_CPU_RERANKER") == "1"
            ce_dev = (
                "cpu"
                if (
                    force_cpu
                    or not (
                        str(device).startswith("cuda") and torch.cuda.is_available()
                    )
                )
                else device
            )
            self.ce_dev = ce_dev
            is_cuda_ce = str(ce_dev).startswith("cuda")
            ce_max_len = 512 if is_cuda_ce else 192
            try:
                cpu_bf16_ok = Path("/proc/cpuinfo").exists() and (
                    "avx512_bf16"
                    in Path("/proc/cpuinfo").read_text("utf-8", errors="ignore").lower()
                    or "amx_bf16"
                    in Path("/proc/cpuinfo").read_text("utf-8", errors="ignore").lower()
                )
                model_kw = (
                    {"dtype": torch.float16}
                    if is_cuda_ce
                    else (
                        {"dtype": torch.bfloat16}
                        if cpu_bf16_ok
                        else {"dtype": torch.float32}
                    )
                )
                self.reranker = CrossEncoder(
                    "BAAI/bge-reranker-v2-m3",
                    device=ce_dev,
                    max_length=ce_max_len,
                    model_kwargs=model_kw,
                )
            except Exception:
                try:
                    self.reranker = CrossEncoder(
                        "BAAI/bge-reranker-v2-m3",
                        device=ce_dev,
                        max_length=ce_max_len,
                    )
                except Exception:
                    self.reranker = CrossEncoder(
                        "BAAI/bge-reranker-v2-m3", device="cpu", max_length=192
                    )

    def close(self) -> None:
        """Explicitly release GPU VRAM held by the CrossEncoder before loading the 3B generative model."""
        if self.reranker is not None:
            del self.reranker
            self.reranker = None
            gc.collect()
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass

    def retrieve_for_question(
        self,
        question: str,
        context: str,
        allowed_source_ids: list[str],
        top_k: int = 14,
    ) -> dict[str, Any]:
        allowed_set = set(allowed_source_ids)
        companion_set: set[str] = set()
        for sid in allowed_source_ids:
            for c_sid in self.companions.get(sid, []):
                if c_sid not in allowed_set:
                    companion_set.add(c_sid)

        pool: list[dict[str, Any]] = []
        for sid in allowed_source_ids:
            for ch in self.chunks_by_sid.get(sid, []):
                pool.append({**ch, "citable": True})
        for c_sid in sorted(companion_set):
            for ch in self.chunks_by_sid.get(c_sid, []):
                pool.append({**ch, "citable": False})

        if not pool:
            return {"primary_chunks": [], "guide_chunks": [], "ranked_sids": []}

        query = f"{question}\n{context}"
        bm25 = SimpleBM25Plus(
            [f"{p['orig']} {p['locator']}\n{p['text']}" for p in pool]
        )
        bm_scores = bm25.score_all(query)

        # Boost structured HTML/DOCX table chunks & visual figure OCR chunks slightly when table/figure/share terms appear
        q_low = query.lower()
        wants_tbl = any(
            w in q_low
            for w in (
                "table",
                "figure",
                "fig",
                "scenario",
                "share",
                "percent",
                "odds",
                "adjusted",
                "county",
                "counties",
                "users",
                "band",
            )
        )
        adj_bm = list(bm_scores)
        if wants_tbl:
            for i, p in enumerate(pool):
                loc_l = p["locator"].lower()
                if (
                    "table " in loc_l
                    or "visual figure" in loc_l
                    or "map region" in loc_l
                ):
                    adj_bm[i] *= 1.18

        ranked_idx = sorted(range(len(pool)), key=lambda i: adj_bm[i], reverse=True)
        is_cuda_ce = str(self.ce_dev).startswith("cuda")
        cand_cap = 32 if is_cuda_ce else 14
        snippet_cap = 1400 if is_cuda_ce else 480
        cand_idx = ranked_idx[: min(len(pool), cand_cap)]
        tail_idx = ranked_idx[len(cand_idx) : min(len(pool), 28)]

        citable_total = sum(1 for p in pool if p["citable"])
        if self.reranker is not None and len(cand_idx) > 1 and citable_total > 6:
            q_ce = query if is_cuda_ce else query[:380]
            pairs = [
                (
                    q_ce,
                    f"[{pool[i]['orig']} | {pool[i]['locator']}]\n{pool[i]['text'][:snippet_cap]}",
                )
                for i in cand_idx
            ]
            ce_bs = 48 if is_cuda_ce else 14
            ce_scores = self.reranker.predict(
                pairs, batch_size=ce_bs, show_progress_bar=False
            )
            cand_idx = [
                i
                for _, i in sorted(
                    zip(ce_scores, cand_idx), key=lambda x: float(x[0]), reverse=True
                )
            ] + tail_idx

        # Deduplicate near-identical prose chunks across .html + .pdf siblings while keeping table chunks intact
        primary_selected: list[dict[str, Any]] = []
        seen_prose_sigs: list[tuple[str, set[str]]] = []
        for i in cand_idx:
            cand = pool[i]
            if not cand["citable"]:
                continue
            stem = Path(cand["orig"]).stem.lower()
            loc_l = cand["locator"].lower()
            is_table_or_ocr = (
                ("table " in loc_l) or ("ocr" in loc_l) or ("map region" in loc_l)
            )
            if not is_table_or_ocr and len(cand["text"]) >= 220:
                sig_c = _norm_snippet_sig(cand["text"])
                dup_sibling = False
                for prev_stem, prev_sig in seen_prose_sigs:
                    if prev_stem == stem and sig_c and prev_sig:
                        ov = len(sig_c & prev_sig) / max(
                            1, min(len(sig_c), len(prev_sig))
                        )
                        if ov >= 0.78:
                            dup_sibling = True
                            break
                if dup_sibling:
                    continue
                seen_prose_sigs.append((stem, sig_c))
            primary_selected.append(cand)
            if len(primary_selected) >= top_k:
                break

        ranked_sids: list[str] = []
        for c in primary_selected:
            if c["sid"] not in ranked_sids:
                ranked_sids.append(c["sid"])

        companion_selected = [pool[i] for i in cand_idx if not pool[i]["citable"]][:5]
        guide_re = re.compile(
            r"(guide|analysis|note|readme|pagemap|dictionary|attribution|guidance)",
            re.I,
        )
        seen_keys = {
            (c["sid"], c["locator"]) for c in (primary_selected + companion_selected)
        }
        extra_guides = []
        # Prioritize guide chunks from publishers/files close to top ranked primary chunks
        top_stems = {Path(c["orig"]).stem.lower() for c in primary_selected[:6]}
        guide_pool = [
            p
            for p in pool
            if guide_re.search(p["orig"])
            and "SourceManifest record" not in p["locator"]
        ]
        guide_pool.sort(
            key=lambda p: 0 if Path(p["orig"]).stem.lower() in top_stems else 1
        )
        for p in guide_pool:
            k = (p["sid"], p["locator"])
            if k not in seen_keys and len(extra_guides) < 6:
                seen_keys.add(k)
                extra_guides.append(p)

        return {
            "primary_chunks": primary_selected,
            "guide_chunks": companion_selected + extra_guides,
            "ranked_sids": ranked_sids,
        }

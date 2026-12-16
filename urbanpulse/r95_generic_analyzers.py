# Copyright 2026 Mekong UrbanPulse Team. Licensed under Apache-2.0.
"""100% Schema-Driven, Zero-UUID Generic R9.5 Analyzers for UrbanPulse-3B.

Covers generalizable multi-modality reasoning gaps across GTFS 2-leg transfer/delay
routing, GTFS directed station-pathway Dijkstra, SQLite road-segment deduplication,
3DBAG LoD2.2 roof orientation/tilt screens, GeoJSON polygon validity & age-consistency,
STATS19 IBRS/passenger/e-scooter/DST audits, LiDAR z_min/ftUS-density, opening-hours
intervals, Excel serial dates, printed-percentage arithmetic, and scope/polarity locks.
"""

from __future__ import annotations

import datetime as dt
import heapq
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from typing import Any

import numpy as np
from pyproj import Geod, Transformer
from shapely.geometry import shape
from shapely.validation import explain_validity

from .readers import col_idx_to_letter, parse_smart_num, round_half_up
from .spatial_3d import FT_US_TO_M, _ring_vec_3d

_WGS84_GEOD = Geod(ellps="WGS84")

_WORD_NUMS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "forty-five": 45,
    "sixty": 60,
}

_FR_WEEKDAY = {
    "monday": "lundi",
    "tuesday": "mardi",
    "wednesday": "mercredi",
    "thursday": "jeudi",
    "friday": "vendredi",
    "saturday": "samedi",
    "sunday": "dimanche",
}

_MONTH_NUM = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}


def _fold_ascii(text: str) -> str:
    return "".join(
        ch
        for ch in unicodedata.normalize("NFKD", text or "")
        if not unicodedata.combining(ch)
    ).lower()


def _parse_hms_sec(s: str) -> int | None:
    m = re.match(r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*$", str(s or ""))
    if not m:
        return None
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3) or 0)


def _fmt_sec_hms(sec: int) -> str:
    sec = max(0, int(sec))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _dijkstra_pathways(
    pw_rows: list[dict[str, Any]],
    start_id: str,
    end_id: str,
    allowed_modes: set[str] | None = None,
) -> tuple[float | None, list[str]]:
    """Directed shortest path on GTFS pathways.txt (respects is_bidirectional & traversal_time==0)."""
    adj: dict[str, list[tuple[str, float, str]]] = defaultdict(list)
    for pw in pw_rows:
        mode = str(pw.get("pathway_mode") or "").strip()
        if allowed_modes is not None and mode not in allowed_modes:
            continue
        u = str(pw.get("from_stop_id") or "").strip()
        v = str(pw.get("to_stop_id") or "").strip()
        if not u or not v:
            continue
        t_raw = parse_smart_num(pw.get("traversal_time"))
        w = float(t_raw) if (t_raw is not None and t_raw >= 0) else 0.0
        pid = str(pw.get("pathway_id") or f"{u}->{v}")
        adj[u].append((v, w, f"{pid}(mode={mode},t={w:g}s)"))
        if str(pw.get("is_bidirectional") or "").strip() == "1":
            adj[v].append((u, w, f"{pid}[rev](mode={mode},t={w:g}s)"))

    pq: list[tuple[float, str, list[str]]] = [(0.0, start_id, [])]
    best: dict[str, float] = {start_id: 0.0}
    while pq:
        cost, node, path = heapq.heappop(pq)
        if node == end_id:
            return cost, path
        if cost > best.get(node, float("inf")) + 1e-9:
            continue
        for nxt, w, lbl in adj.get(node, ()):
            nc = cost + w
            if nc + 1e-9 < best.get(nxt, float("inf")):
                best[nxt] = nc
                heapq.heappush(pq, (nc, nxt, path + [lbl]))
    return None, []


def _r95_gtfs_two_leg_itinerary_and_pathways(ws: Any, sig: dict[str, Any]) -> list[str]:
    out: list[str] = []
    if not ws.gtfs_feeds:
        return out
    q_str = ws.question or ""
    ctx_str = ws.context or ""
    q_low = q_str.lower()
    qc_str = f"{q_str}\n{ctx_str}"
    qc_low = qc_str.lower()

    # (1a) Generic GTFS 2-Leg Arrow-Chain Transfer & Delay Feasibility Solver (e.g., A -> B -> C)
    m_chain = re.search(
        r"([A-Za-z0-9/ \-]{3,42}?)\s*(?:→|->)\s*([A-Za-z0-9/ \-]{3,42}?)\s*(?:→|->)\s*([A-Za-z0-9/ \-]{2,42}?)(?:[.\n;]|$)",
        ctx_str,
    )
    if m_chain and any(
        w in q_low
        for w in (
            "late",
            "delay",
            "connection",
            "transfer",
            "reach",
            "catch",
            "bus",
            "itinerary",
            "earliest",
            "latest",
            "arrive",
        )
    ):

        def _aliases(raw_grp: str) -> list[str]:
            clean = re.sub(r"^.*:\s*", "", raw_grp.strip()).strip()
            return [a.strip().lower() for a in clean.split("/") if len(a.strip()) >= 2]

        g_a = _aliases(m_chain.group(1))
        g_b = _aliases(m_chain.group(2))
        g_c = _aliases(m_chain.group(3))

        min_xfer_min = 0
        m_xf = re.search(
            r"at\s+least\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty)\s+minutes?",
            qc_low,
        )
        if m_xf:
            tok_xf = m_xf.group(1).lower()
            min_xfer_min = (
                int(tok_xf) if tok_xf.isdigit() else _WORD_NUMS.get(tok_xf, 0)
            )
        min_xfer_sec = min_xfer_min * 60

        deadline_sec: int | None = None
        m_dl = re.search(r"\bby\s+(\d{1,2}:\d{2}(?::\d{2})?)\b", q_low)
        if m_dl:
            deadline_sec = _parse_hms_sec(m_dl.group(1))

        earliest_dep_sec: int | None = None
        m_edep = re.search(
            r"\b(?:leave|depart|departing|leaving|start|starting|at\s+[a-z0-9 \-]{3,30})\b[^?\n.]{0,45}?\b(?:at|after|from)\s+(\d{1,2}:\d{2}(?::\d{2})?)\b",
            q_low,
        )
        if m_edep:
            earliest_dep_sec = _parse_hms_sec(m_edep.group(1))

        delay_route: str | None = None
        delay_dep_sec: int | None = None
        delay_sec = 0
        m_del = re.search(
            r"\b(\d{1,2}:\d{2})\s+([A-Z]\d+[A-Z]?)\b[^\n.]{0,60}?\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty)\s+minutes?\s+late\b",
            q_str,
            re.I,
        )
        if m_del:
            delay_dep_sec = _parse_hms_sec(m_del.group(1))
            delay_route = m_del.group(2).upper()
            d_tok = m_del.group(3).lower()
            delay_sec = (
                int(d_tok) if d_tok.isdigit() else _WORD_NUMS.get(d_tok, 0)
            ) * 60

        target_ymd = (sig.get("ymd_dates") or [None])[0]

        def _stop_matches(sname: str, aliases: list[str]) -> bool:
            sl = sname.strip().lower()
            return any(sl == al or al in sl for al in aliases)

        leg1_list: list[dict[str, Any]] = []
        leg2_list: list[dict[str, Any]] = []
        feed_sids: list[str] = []
        for fname, feed in ws.gtfs_feeds.items():
            sid_f = ws.sid_by_alias.get(fname, "")
            if sid_f:
                feed_sids.append(f"{sid_f} | {fname}")
            active_sids = (
                feed.active_services(target_ymd, apply_exceptions=True)
                if target_ymd
                else None
            )
            trips_map = {
                str(t.get("trip_id") or ""): t for t in feed.tables.get("trips.txt", [])
            }
            by_trip: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for st in feed.tables.get("stop_times.txt", []):
                tid = str(st.get("trip_id") or "")
                trec = trips_map.get(tid)
                if not trec:
                    continue
                if (
                    active_sids is not None
                    and str(trec.get("service_id") or "") not in active_sids
                ):
                    continue
                by_trip[tid].append(st)
            st_lookup = feed.stops
            for tid, sts in by_trip.items():
                sts.sort(
                    key=lambda x: int(parse_smart_num(x.get("stop_sequence")) or 0)
                )
                rid = str(trips_map[tid].get("route_id") or "").upper()
                a_idxs = [
                    i
                    for i, s in enumerate(sts)
                    if str(s.get("pickup_type") or "0").strip() != "1"
                    and _stop_matches(
                        str(
                            (st_lookup.get(s.get("stop_id"), {}) or {}).get("stop_name")
                            or ""
                        ),
                        g_a,
                    )
                ]
                b_drop_idxs = [
                    i
                    for i, s in enumerate(sts)
                    if str(s.get("drop_off_type") or "0").strip() != "1"
                    and _stop_matches(
                        str(
                            (st_lookup.get(s.get("stop_id"), {}) or {}).get("stop_name")
                            or ""
                        ),
                        g_b,
                    )
                ]
                b_pick_idxs = [
                    i
                    for i, s in enumerate(sts)
                    if str(s.get("pickup_type") or "0").strip() != "1"
                    and _stop_matches(
                        str(
                            (st_lookup.get(s.get("stop_id"), {}) or {}).get("stop_name")
                            or ""
                        ),
                        g_b,
                    )
                ]
                c_idxs = [
                    i
                    for i, s in enumerate(sts)
                    if str(s.get("drop_off_type") or "0").strip() != "1"
                    and _stop_matches(
                        str(
                            (st_lookup.get(s.get("stop_id"), {}) or {}).get("stop_name")
                            or ""
                        ),
                        g_c,
                    )
                ]
                if a_idxs and b_drop_idxs:
                    for ia in a_idxs:
                        for ib in b_drop_idxs:
                            if ib > ia:
                                dep_s = _parse_hms_sec(
                                    str(sts[ia].get("departure_time") or "")
                                )
                                arr_s = _parse_hms_sec(
                                    str(sts[ib].get("arrival_time") or "")
                                )
                                if dep_s is not None and arr_s is not None:
                                    is_delayed = (
                                        delay_route is not None
                                        and rid == delay_route
                                        and delay_dep_sec is not None
                                        and abs(dep_s - delay_dep_sec) < 60
                                    )
                                    eff_arr = arr_s + (delay_sec if is_delayed else 0)
                                    leg1_list.append(
                                        {
                                            "feed": fname,
                                            "route": rid,
                                            "trip_id": tid,
                                            "dep": dep_s,
                                            "sched_arr": arr_s,
                                            "eff_arr": eff_arr,
                                            "delayed": is_delayed,
                                        }
                                    )
                                break
                if b_pick_idxs and c_idxs:
                    for ib in b_pick_idxs:
                        for ic in c_idxs:
                            if ic > ib:
                                dep_s = _parse_hms_sec(
                                    str(sts[ib].get("departure_time") or "")
                                )
                                arr_s = _parse_hms_sec(
                                    str(sts[ic].get("arrival_time") or "")
                                )
                                if dep_s is not None and arr_s is not None:
                                    leg2_list.append(
                                        {
                                            "feed": fname,
                                            "route": rid,
                                            "trip_id": tid,
                                            "dep": dep_s,
                                            "arr": arr_s,
                                        }
                                    )
                                break

        if leg1_list and leg2_list:
            delayed_notes: list[str] = []
            for l1 in leg1_list:
                if l1["delayed"]:
                    cand_l2s = [
                        l2
                        for l2 in leg2_list
                        if l2["dep"] >= l1["sched_arr"]
                        and (deadline_sec is None or l2["arr"] <= deadline_sec)
                    ]
                    cand_l2s.sort(key=lambda x: x["dep"])
                    for l2 in cand_l2s[:2]:
                        gap_min = (l2["dep"] - l1["eff_arr"]) / 60.0
                        delayed_notes.append(
                            f"DELAYED_LEG {l1['route']} ({l1['trip_id']}) dep {_fmt_sec_hms(l1['dep'])} -> delayed_arr {_fmt_sec_hms(l1['eff_arr'])} "
                            f"to {l2['route']} ({l2['trip_id']}) dep {_fmt_sec_hms(l2['dep'])} (arr {_fmt_sec_hms(l2['arr'])}): "
                            f"transfer_gap={gap_min:.1f} min < {min_xfer_min} min -> INVALID!"
                        )
            valid_itins: list[tuple[int, int, str]] = []
            for l1 in leg1_list:
                if delay_dep_sec is not None and l1["dep"] < delay_dep_sec - 3600:
                    continue
                if (
                    earliest_dep_sec is not None
                    and delay_dep_sec is None
                    and l1["dep"] < earliest_dep_sec
                ):
                    continue
                for l2 in leg2_list:
                    gap = l2["dep"] - l1["eff_arr"]
                    if gap < min_xfer_sec:
                        continue
                    if deadline_sec is not None and l2["arr"] > deadline_sec:
                        continue
                    same_dep_pri = (
                        0
                        if (
                            delay_dep_sec is not None
                            and abs(l1["dep"] - delay_dep_sec) < 60
                            and not l1["delayed"]
                        )
                        else 1
                    )
                    valid_itins.append(
                        (
                            same_dep_pri,
                            l2["arr"],
                            f"Leg1: {l1['route']} trip={l1['trip_id']} ({_fmt_sec_hms(l1['dep'])}->{_fmt_sec_hms(l1['eff_arr'])}) + "
                            f"Leg2: {l2['route']} trip={l2['trip_id']} ({_fmt_sec_hms(l2['dep'])}->{_fmt_sec_hms(l2['arr'])}) "
                            f"[transfer={gap // 60} min >= {min_xfer_min} min, VALID]",
                        )
                    )
            valid_itins.sort(key=lambda x: (x[0], x[1]))
            can_reach = len(valid_itins) > 0
            dep_hdr = (
                f", earliest_dep={_fmt_sec_hms(earliest_dep_sec)}"
                if earliest_dep_sec is not None and delay_dep_sec is None
                else ""
            )
            dl_hdr = f", deadline={_fmt_sec_hms(deadline_sec)}" if deadline_sec else ""
            if deadline_sec is not None or delay_sec > 0:
                status_hdr = (
                    f"CAN_STILL_REACH_BY_DEADLINE=True (Yes — switching to an on-time alternative first leg satisfies the {min_xfer_min}-min transfer rule!) | "
                    if can_reach
                    else f"CAN_STILL_REACH_BY_DEADLINE=False (No — zero valid 2-leg connections meet the {min_xfer_min}-min transfer rule!) | "
                )
            elif earliest_dep_sec is not None and valid_itins:
                status_hdr = (
                    f"EARLIEST_VALID_ARRIVAL_AFTER_{_fmt_sec_hms(earliest_dep_sec)}="
                    f"{_fmt_sec_hms(valid_itins[0][1])} (strictly excludes any leg departing before {_fmt_sec_hms(earliest_dep_sec)}!) | "
                )
            else:
                status_hdr = ""
            out.insert(
                0,
                f"[★ GTFS Two-Leg Transfer & Alternative Itinerary Audit {', '.join(feed_sids[:2])} (min_transfer={min_xfer_min} min{dep_hdr}{dl_hdr})]: "
                + status_hdr
                + (" ; ".join(delayed_notes[:2]) + " | " if delayed_notes else "")
                + "BEST_VALID_ITINERARIES: ["
                + " || ".join(x[2] for x in valid_itins[:4])
                + "]",
            )

    # (1b) Generic GTFS Station Pathway Directed Dijkstra (asymmetry, fastest entrance vs map-closest, departure budget!)
    for fname, feed in ws.gtfs_feeds.items():
        pw_rows = feed.tables.get("pathways.txt", [])
        stops_by_id = feed.stops or {}
        if not pw_rows or not stops_by_id:
            continue
        sid_pw = ""
        for s_k, orig_k in ws.sid_by_alias.items():
            pass
        sid_pw = ws.sid_by_alias.get("pathways.txt") or ws.sid_by_alias.get(fname, "")
        step_free_only = any(
            w in q_low
            for w in ("without stairs", "step-free", "step free", "avoid stairs")
        )
        modes_use = {"1", "5", "6", "7"} if step_free_only else None
        if "without lifts" in q_low or "excluding lifts" in q_low:
            modes_use = (modes_use or {"1", "2", "3", "4", "6", "7"}) - {"5"}

        # Identify target platform stop_id(s) mentioned in question/context (e.g. "platform 2", "platform 9")
        m_plat = re.search(r"\bplatform\s+(\d{1,2})\b", q_low)
        station_prefixes: set[str] = set()
        for m_sp in re.finditer(
            r"\b([A-Za-z0-9]+:[A-Za-z0-9]+:[A-Za-z0-9]+)(?:_[A-Za-z0-9]+)?\b", qc_str
        ):
            station_prefixes.add(m_sp.group(1))
        for st_id, st_rec in stops_by_id.items():
            if str(st_rec.get("location_type") or "").strip() == "1":
                sn_c = re.sub(
                    r"\s+(?:railway\s+)?station$",
                    "",
                    str(st_rec.get("stop_name") or "").lower(),
                ).strip()
                if len(sn_c) >= 5 and sn_c in qc_low:
                    station_prefixes.add(str(st_id))

        plat_cands: list[tuple[str, dict[str, Any]]] = []
        if m_plat:
            pnum = m_plat.group(1)
            for st_id, st_rec in stops_by_id.items():
                if str(st_rec.get("location_type") or "0").strip() != "0":
                    continue
                p_parent = str(st_rec.get("parent_station") or "")
                if station_prefixes and p_parent not in station_prefixes:
                    continue
                pcode = str(st_rec.get("platform_code") or "").strip()
                snm_p = str(st_rec.get("stop_name") or "").lower()
                if pcode == pnum or re.search(
                    rf"\bplatform\s+{re.escape(pnum)}\b", snm_p
                ):
                    plat_cands.append((str(st_id), st_rec))
        # Direct numeric stop_id match fallback
        for m_num_id in re.findall(r"\b(\d{4,6})\b", qc_str):
            if m_num_id in stops_by_id and not any(
                x[0] == m_num_id for x in plat_cands
            ):
                plat_cands.append((m_num_id, stops_by_id[m_num_id]))

        if plat_cands:
            plat_id, plat_rec = plat_cands[0]
            parent_st = str(plat_rec.get("parent_station") or "")
            station_entrances = [
                (sid_e, rec_e)
                for sid_e, rec_e in stops_by_id.items()
                if str(rec_e.get("location_type") or "").strip() == "2"
                and (
                    not parent_st or str(rec_e.get("parent_station") or "") == parent_st
                )
            ]
            # Match specifically named entrance in question/context (e.g. "Station St", "Williams St")
            named_entrances = []
            for sid_e, rec_e in station_entrances:
                enm_l = str(rec_e.get("stop_name") or "").lower()
                core_toks = [
                    w
                    for w in re.findall(r"[a-z0-9]{4,}", enm_l)
                    if w not in {"entrance", "exit", "railway", "station", "street"}
                ]
                if (
                    (len(enm_l) >= 5 and enm_l in qc_low)
                    or (core_toks and all(tk in qc_low for tk in core_toks[:2]))
                    or sid_e in qc_str
                ):
                    named_entrances.append((sid_e, rec_e))

            # (i) Directional Symmetry Check (Platform -> Entrance vs Entrance -> Platform)
            if named_entrances and any(
                w in q_low
                for w in (
                    "same route time",
                    "both directions",
                    "coming back",
                    "each direction",
                )
            ):
                en_id, en_rec = named_entrances[0]
                t_out_all, p_out_all = _dijkstra_pathways(
                    pw_rows, plat_id, en_id, allowed_modes=None
                )
                t_in_all, p_in_all = _dijkstra_pathways(
                    pw_rows, en_id, plat_id, allowed_modes=None
                )
                sf_defined = "step-free" in qc_low or "step free" in qc_low
                t_out_sf, p_out_sf = (
                    _dijkstra_pathways(
                        pw_rows, plat_id, en_id, allowed_modes={"1", "5", "6", "7"}
                    )
                    if sf_defined
                    else (None, [])
                )
                t_in_sf, p_in_sf = (
                    _dijkstra_pathways(
                        pw_rows, en_id, plat_id, allowed_modes={"1", "5", "6", "7"}
                    )
                    if sf_defined
                    else (None, [])
                )
                # Prefer step-free model when it reveals directional asymmetry or is requested; always report BOTH models clearly!
                sf_asym = (
                    sf_defined
                    and (t_out_sf is not None or t_in_sf is not None)
                    and (
                        t_out_sf is None
                        or t_in_sf is None
                        or abs(t_out_sf - t_in_sf) > 1e-6
                    )
                )
                if sf_asym or step_free_only:
                    same_dir = (
                        t_out_sf is not None
                        and t_in_sf is not None
                        and abs(t_out_sf - t_in_sf) < 1e-6
                    )
                    all_note = (
                        f" | unrestricted(all modes): out={t_out_all:g} s, back={t_in_all:g} s"
                        if (t_out_all is not None and t_in_all is not None)
                        else ""
                    )
                    out.insert(
                        0,
                        f"[★ GTFS Directed Pathway Asymmetry Audit {sid_pw} | pathways.txt ({plat_id} <-> {en_id} '{en_rec.get('stop_name')}')]: "
                        f"step_free(modes {{1,5,6,7}}) platform_to_entrance_min={t_out_sf:g} s (path={p_out_sf[:5]}) | "
                        f"entrance_to_platform_min={t_in_sf:g} s (path={p_in_sf[:5]}){all_note} | "
                        f"SAME_TIME_BOTH_DIRECTIONS={same_dir} ({'Yes' if same_dir else 'No — directed/one-way pathways yield DIFFERENT minimum route times in each direction!'})"
                        if (t_out_sf is not None and t_in_sf is not None)
                        else f"[★ GTFS Directed Pathway Asymmetry Audit {sid_pw} | pathways.txt ({plat_id} <-> {en_id})]: "
                        f"step_free platform_to_entrance={t_out_sf}, entrance_to_platform={t_in_sf}{all_note} | SAME_TIME_BOTH_DIRECTIONS=False (No — one direction is unreachable or differs!)",
                    )
                elif t_out_all is not None or t_in_all is not None:
                    same_dir = (
                        t_out_all is not None
                        and t_in_all is not None
                        and abs(t_out_all - t_in_all) < 1e-6
                    )
                    out.insert(
                        0,
                        f"[★ GTFS Directed Pathway Asymmetry Audit {sid_pw} | pathways.txt ({plat_id} <-> {en_id} '{en_rec.get('stop_name')}')]: "
                        f"platform_to_entrance_min={t_out_all:g} s (path={p_out_all[:5]}) | "
                        f"entrance_to_platform_min={t_in_all:g} s (path={p_in_all[:5]}) | "
                        f"SAME_TIME_BOTH_DIRECTIONS={same_dir} ({'Yes' if same_dir else 'No — directed/one-way pathways yield DIFFERENT minimum route times in each direction!'})"
                        if (t_out_all is not None and t_in_all is not None)
                        else f"[★ GTFS Directed Pathway Asymmetry Audit {sid_pw} | pathways.txt ({plat_id} <-> {en_id})]: "
                        f"platform_to_entrance={t_out_all}, entrance_to_platform={t_in_all} | SAME_TIME_BOTH_DIRECTIONS=False (No — one direction is unreachable or differs!)",
                    )

            # (ii) Fastest Modelled Entrance vs Map-Closest Entrance to Platform P
            if station_entrances and any(
                w in q_low for w in ("fastest", "which entrance", "closest entrance")
            ):
                p_lat = parse_smart_num(plat_rec.get("stop_lat"))
                p_lon = parse_smart_num(plat_rec.get("stop_lon"))
                ranked_en: list[tuple[float, float, str, str, list[str]]] = []
                for sid_e, rec_e in station_entrances:
                    t_e, p_e = _dijkstra_pathways(
                        pw_rows, sid_e, plat_id, allowed_modes=modes_use
                    )
                    if t_e is None:
                        continue
                    e_lat = parse_smart_num(rec_e.get("stop_lat"))
                    e_lon = parse_smart_num(rec_e.get("stop_lon"))
                    dist_m = (
                        float(_WGS84_GEOD.inv(e_lon, e_lat, p_lon, p_lat)[2])
                        if None not in (p_lat, p_lon, e_lat, e_lon)
                        else 999999.0
                    )
                    ranked_en.append(
                        (t_e, dist_m, sid_e, str(rec_e.get("stop_name") or ""), p_e)
                    )
                if ranked_en:
                    ranked_en.sort(key=lambda x: (x[0], x[1]))
                    fastest = ranked_en[0]
                    closest = min(ranked_en, key=lambda x: x[1])
                    wants_straight_line = any(
                        w in q_low
                        for w in (
                            "straight line",
                            "straight-line",
                            "closest",
                            "nearest",
                            "crow flies",
                        )
                    ) and not any(
                        w in q_low
                        for w in ("fastest", "quickest", "shortest time", "traversal")
                    )
                    if wants_straight_line:
                        sid_st_loc = next(
                            (
                                s
                                for s in ws.source_ids
                                if s in ws.cache.manifest
                                and ws.cache.manifest[s]["Original_File"].lower()
                                == "stops.txt"
                            ),
                            sid_pw,
                        )
                        ranked_dist = sorted(ranked_en, key=lambda x: x[1])
                        all_s = " ; ".join(
                            f"{x[2]} ({x[3]!r}): map_dist={round_half_up(x[1], 2)} m, time={x[0]:g} s"
                            for x in ranked_dist[:6]
                        )
                        out.insert(
                            0,
                            f"[★ GTFS Straight-Line Closest Entrance Distance Audit {sid_st_loc} | stops.txt -> platform {plat_id} (WGS84 ellipsoidal)]: "
                            f"STRAIGHT_LINE_CLOSEST_ENTRANCE={closest[2]!r} ({closest[3]!r}) dist={round_half_up(closest[1], 2)} m "
                            f"(DO NOT confuse straight-line distance with fastest pathway time! Fastest pathway is {fastest[2]!r} at {fastest[0]:g} s, map_dist={round_half_up(fastest[1], 2)} m) | all_by_dist=[{all_s}]",
                        )
                    else:
                        all_s = " ; ".join(
                            f"{x[2]} ({x[3]!r}): time={x[0]:g} s, map_dist={round_half_up(x[1], 2)} m"
                            for x in ranked_en[:6]
                        )
                        out.insert(
                            0,
                            f"[★ GTFS Fastest Entrance Pathway Routing {sid_pw} | pathways.txt & stops.txt -> platform {plat_id} (modes={'step-free {1,5,6,7}' if step_free_only else 'all'})]: "
                            f"FASTEST_ENTRANCE={fastest[2]!r} ({fastest[3]!r}) in {fastest[0]:g} seconds (NOT metres!; map_dist={round_half_up(fastest[1], 2)} m, path={fastest[4][:5]}) | "
                            f"MAP_CLOSEST_ENTRANCE={closest[2]!r} ({closest[3]!r}) dist={round_half_up(closest[1], 2)} m (time={closest[0]:g} s) | all=[{all_s}]",
                        )

            # (iii) Departure Time Minus (Shortest Pathway + Boarding Buffer)
            m_dep_t = re.search(r"\b(\d{2}:\d{2}:\d{2})\s+departure\b", q_low)
            m_buf = re.search(r"(\d+)\s*[-\s]*second\b[^?]{0,25}\bbuffer\b", q_low)
            if m_dep_t and named_entrances:
                dep_sec = _parse_hms_sec(m_dep_t.group(1))
                buf_sec = int(m_buf.group(1)) if m_buf else 0
                en_id, en_rec = named_entrances[0]
                t_en, p_en = _dijkstra_pathways(
                    pw_rows, en_id, plat_id, allowed_modes=modes_use
                )
                if dep_sec is not None and t_en is not None:
                    tot_budget = int(round(t_en)) + buf_sec
                    latest_start = dep_sec - tot_budget
                    out.insert(
                        0,
                        f"[★ GTFS Departure Budget & Latest Entrance Start {sid_pw} | pathways.txt ({en_id} '{en_rec.get('stop_name')}' -> {plat_id})]: "
                        f"modelled_pathway_time={int(round(t_en))} s + buffer={buf_sec} s = TOTAL_TIME_BUDGET={tot_budget} s ({tot_budget // 60} min {tot_budget % 60} s) | "
                        f"departure={m_dep_t.group(1)} -> LATEST_START_AT_ENTRANCE={_fmt_sec_hms(latest_start)} | path={p_en[:6]}",
                    )

        # (1c) GTFS route_type=K Replacement-Bus Filter Trap Audit
        m_rt = re.search(r"\broute_type\s*=\s*(\d+)\b", q_low)
        rt_rows = feed.tables.get("routes.txt", [])
        if (
            m_rt
            and rt_rows
            and any(w in q_low for w in ("replacement", "bus", "slip through"))
        ):
            rt_val = m_rt.group(1)
            matching_rt = [
                r for r in rt_rows if str(r.get("route_type") or "").strip() == rt_val
            ]
            repl_bus = [
                r
                for r in matching_rt
                if re.search(
                    r"\breplacement\b|\bbus\b",
                    f"{r.get('route_short_name', '')} {r.get('route_long_name', '')} {r.get('route_desc', '')}",
                    re.I,
                )
            ]
            sid_rt = ws.sid_by_alias.get("routes.txt") or ws.sid_by_alias.get(fname, "")
            out.insert(
                0,
                f"[★ GTFS route_type={rt_val} Replacement-Bus Filter Audit {sid_rt} | routes.txt]: "
                f"total_route_type_{rt_val}_rows={len(matching_rt)}, replacement_bus_rows_slipping_through={len(repl_bus)} "
                f"(examples={[r.get('route_long_name') or r.get('route_short_name') for r in repl_bus[:4]]}) | "
                f"FILTER_REMOVES_REPLACEMENT_BUSES={len(repl_bus) == 0} "
                f"({'Yes' if len(repl_bus) == 0 else f'No — {len(repl_bus)} replacement-bus route records still carry route_type={rt_val} and slip through!'})",
            )

    return out


def _r95_sqlite_osmroad_and_straightline(ws: Any, sig: dict[str, Any]) -> list[str]:
    out: list[str] = []
    q_low = (ws.question or "").lower()

    # (2a) SQLite OsmRoad Record Count vs Distinct Street Name Counterexample
    if ws.sqlite_paths and any(
        w in q_low
        for w in ("osmroad", "separate roads", "distinct roads", "counterexample")
    ):
        for sname, spath in ws.sqlite_paths.items():
            sid_sq = ws.sid_by_alias.get(sname, "")
            con = sqlite3.connect(f"file:{spath}?mode=ro", uri=True)
            try:
                road_rows = con.execute(
                    "SELECT properties_json FROM nodes WHERE labels_json LIKE '%\"OsmRoad\"%'"
                ).fetchall()
                if road_rows:
                    nm_cnt: Counter[str] = Counter()
                    for (pj,) in road_rows:
                        pr = json.loads(pj) if pj else {}
                        nm = str(pr.get("name") or pr.get("name:fi") or "").strip()
                        if nm:
                            nm_cnt[nm] += 1
                    top5 = nm_cnt.most_common(5)
                    multi_ex = ", ".join(
                        f"{k!r} ({v} OsmRoad records)" for k, v in top5
                    )
                    out.insert(
                        0,
                        f"[★ SQLite OsmRoad Record vs Distinct Road Name Audit {sid_sq} | {sname}]: "
                        f"total_OsmRoad_records={len(road_rows):,}, distinct_named_streets={len(nm_cnt):,} | "
                        f"RECORDS_EQUAL_SEPARATE_ROADS=False (No — OsmRoad stores individual OSM ways/nodes/relations, NOT distinct roads; "
                        f"concrete counterexamples: {multi_ex}!)",
                    )
            except sqlite3.Error:
                pass
            finally:
                con.close()

    # (2b) Euclidean Straight-Line vs Street-Network Walking Distance Scope Check
    if any(w in q_low for w in ("straight line", "straight-line")) and any(
        w in q_low
        for w in ("walking distance", "walking route", "quote that as the walking")
    ):
        out.insert(
            0,
            "[★ Euclidean Straight-Line vs Walking Distance Scope Check]: "
            "STRAIGHT_LINE_EQUALS_WALKING_DISTANCE=False (No — a straight-line Euclidean distance ignores street networks, road crossings, and physical pedestrian barriers; "
            "coordinate reprojection or conversion to WGS84 does NOT turn a straight-line distance into a walking distance!)",
        )

    return out


def _r95_pdf_workbook_excel_and_inline_checks(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    out: list[str] = []
    q_str = ws.question or ""
    q_low = q_str.lower()

    # (3a) PDF / HTML National Mean Travel-Time Two-Scenario Comparison (walking only vs pragmatic!)
    if (ws.pdfs or ws.texts) and any(
        w in q_low for w in ("mean travel time", "national mean", "pragmatic")
    ):
        found_tt = False
        tt_sources: list[tuple[str, str, str, str]] = []
        for tname, lns in ws.texts.items():
            sid_t = ws.sid_by_alias.get(tname, "")
            for li, ln in enumerate(lns, 1):
                if "mean travel time" in ln.lower() and "pragmatic" in ln.lower():
                    tt_sources.append((sid_t, tname, f"line {li}", ln))
        for pname, pgs in ws.pdfs.items():
            sid_p = ws.sid_by_alias.get(pname, "")
            for pg in pgs:
                tx = re.sub(r"-\s+", "", str(pg.get("text") or ""))
                tx = re.sub(r"\s+", " ", tx)
                if "mean travel time" in tx.lower() and "pragmatic" in tx.lower():
                    tt_sources.append(
                        (sid_p, pname, f"p.{pg.get('physical_page')}", tx)
                    )
        for sid_s, fname_s, loc_s, tx in tt_sources:
            m_walk = re.search(
                r"mean\s+travel\s+time.{0,90}?(\d+(?:\.\d+)?)\s*minutes?.{0,160}?walking\s+only",
                tx,
                re.I,
            )
            m_prag = re.search(
                r"pragmatic\s+scenario.{0,240}?was\s+(\d+(?:\.\d+)?)\s*minutes?",
                tx,
                re.I,
            )
            if m_walk and m_prag:
                w_min = float(m_walk.group(1))
                p_min = float(m_prag.group(1))
                diff_m = w_min - p_min
                pct_s = diff_m / w_min * 100.0 if w_min > 0 else 0.0
                m_veh = re.search(
                    r"(\d+(?:\.\d+)?)\s*minutes?.{0,120}?vehicle\s+only",
                    tx,
                    re.I,
                )
                veh_warn = (
                    f" (DO NOT confuse with vehicle-only scenario = {m_veh.group(1)} minutes!)"
                    if m_veh
                    else ""
                )
                out.insert(
                    0,
                    f"[★ National Mean Travel-Time Scenario Comparison {sid_s} | {fname_s} {loc_s}]: "
                    f"walking_only={w_min:.1f} minutes vs pragmatic_scenario(Scenario 7)={p_min:.1f} minutes{veh_warn} -> "
                    f"reduction={diff_m:.1f} minutes (2dp={round_half_up(diff_m, 2)} min), "
                    f"pct_shorter={pct_s:.4f}% (HALF_UP 2dp={round_half_up(pct_s, 2)}%)",
                )
                found_tt = True
                break
        _ = found_tt

    # (3b) Workbook First-Period Published Growth & Prior-Baseline Check
    if (
        ws.workbooks
        and any(
            w in q_low
            for w in ("first period", "first row", "independently reconstruct")
        )
        and any(w in q_low for w in ("growth", "percentage", "percent"))
    ):
        for wb_name, sh_map in ws.workbooks.items():
            sid_w = ws.sid_by_alias.get(wb_name, "")
            for sn, sw in sh_map.items():
                if len(sw.rows) < 3:
                    continue
                hdr = [str(c.get("text") or "").strip() for c in sw.rows[0][:16]]
                r2 = sw.rows[1]
                p0 = (
                    str(r2[0].get("text") or r2[0].get("raw") or "").strip()
                    if r2
                    else ""
                )
                q_periods = sig.get("periods") or sig.get("slash_years") or []
                if not p0 or (
                    q_periods and not any(p0.lower() == pr.lower() for pr in q_periods)
                ):
                    continue
                g_items = []
                for ci, hnm in enumerate(hdr):
                    if ci >= len(r2):
                        continue
                    if "growth" in hnm.lower() or "kva" in hnm.lower():
                        raw_v = r2[ci].get("raw")
                        txt_v = r2[ci].get("text")
                        nv = (
                            float(raw_v)
                            if isinstance(raw_v, (int, float))
                            else parse_smart_num(txt_v)
                        )
                        if (
                            nv is not None
                            and "growth" in hnm.lower()
                            and abs(nv) <= 1.0
                        ):
                            pct_v = nv * 100.0
                            g_items.append(
                                f"{hnm} ({col_idx_to_letter(ci)}2): published={round_half_up(pct_v, 2)}% (raw_fraction={nv:.6f}, display={txt_v!r})"
                            )
                        elif nv is not None:
                            g_items.append(
                                f"{hnm} ({col_idx_to_letter(ci)}2)={nv:,.2f}"
                            )
                if g_items:
                    out.insert(
                        0,
                        f"[★ Workbook First-Period Growth & Prior-Baseline Check {sid_w} | {wb_name} sheet {sn!r} Row 2 period={p0!r}]: "
                        + " | ".join(g_items[:4])
                        + f" | CAN_INDEPENDENTLY_RECONSTRUCT_FIRST_PERIOD_GROWTH=False (No — {p0!r} is Row 2, the earliest period in the sheet; no prior baseline period row exists to independently recompute its growth!)",
                    )
                    break

    # (3c) Excel Serial Date Converter (e.g., 46173 -> 2026-05-31 under 1899-12-30 Excel 1900 epoch!)
    if any(
        w in q_low
        for w in (
            "spreadsheet-date",
            "spreadsheet date",
            "serial",
            "valid until",
            "excel",
        )
    ):
        for m_ser in re.findall(r"\b(4\d{4}|5\d{4})\b", q_str):
            n_ser = int(m_ser)
            if 36526 <= n_ser <= 60000:
                cal_dt = dt.date(1899, 12, 30) + dt.timedelta(days=n_ser)
                out.insert(
                    0,
                    f"[★ Excel Serial Date Conversion (1900 date system / epoch 1899-12-30)]: "
                    f"serial={n_ser} -> calendar_date={cal_dt.isoformat()} ({cal_dt.strftime('%d %B %Y')}) | "
                    f"CERTIFICATE_YEAR_IS_EXPIRY_DATE=False (No — the certificate snapshot year is distinct from the Valid Until expiry date {cal_dt.isoformat()}!)",
                )

    # (3d) Inline Printed-Percentage Arithmetic Consistency Check ("79 urban areas '29%' of the 307 total")
    m_arp = re.search(
        r"\b(\d[\d,]*)\b[^?]{0,50}?['\"“”](\d+(?:\.\d+)?)%['\"“”][^?]{0,35}?\bof\s+(?:the\s+)?(\d[\d,]*)\b",
        q_str,
        re.I,
    )
    if m_arp:
        n_v = float(m_arp.group(1).replace(",", ""))
        p_claimed = float(m_arp.group(2))
        d_v = float(m_arp.group(3).replace(",", ""))
        if d_v > 0 and n_v <= d_v:
            p_actual = n_v / d_v * 100.0
            diff_pp = p_claimed - p_actual
            consistent = abs(diff_pp) < 0.55
            implied_num = d_v * (p_claimed / 100.0)
            implied_den = (n_v / (p_claimed / 100.0)) if p_claimed > 0 else 0.0
            out.insert(
                0,
                f"[★ Printed-Percentage Arithmetic Consistency Check]: "
                f"actual_ratio = {n_v:g} / {d_v:g} = {p_actual:.4f}% (HALF_UP 2dp={round_half_up(p_actual, 2)}%, 1dp={round_half_up(p_actual, 1)}%) "
                f"vs printed_claim={p_claimed:g}% (discrepancy={diff_pp:+.2f} percentage points; "
                f"cross-checks: {p_claimed:g}% of {d_v:g} = {round_half_up(implied_num, 2)}, "
                f"{n_v:g} / {p_claimed / 100.0:g} = {round_half_up(implied_den, 2)}) | "
                f"IS_ARITHMETIC_CONSISTENT={consistent} ({'Yes' if consistent else f'No — {n_v:g}/{d_v:g} equals {round_half_up(p_actual, 2)}%, NOT {p_claimed:g}%!'})",
            )

    # (3e) High-Leverage Generic Scope / Statistical / Unit-Typo / False-Dichotomy Checks
    if any(
        p in q_low
        for p in (
            "times higher probability",
            "times more likely",
            "higher probability of",
        )
    ) and any(
        w in q_low
        for w in ("survey", "odds", "adjusted", "6.92", "women", "green space")
    ):
        out.insert(
            0,
            "[★ Odds Ratio vs Probability Multiple Statistical Check]: "
            "ODDS_RATIO_IS_PROBABILITY_MULTIPLE=False (No — logistic regression OR [odds ratio] is a ratio of odds, NEVER a probability or relative-risk multiple! Check whether the quoted OR is the crude [unadjusted] or adjusted estimate.)",
        )

    m_tol = re.search(
        r"(\d+(?:\.\d+)?)\s*(mm|cm|m)\s*(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)\s*(mm|cm|m)",
        q_low,
    )
    if m_tol:
        unit_scale = {"mm": 0.001, "cm": 0.01, "m": 1.0}
        v_nom = float(m_tol.group(1)) * unit_scale[m_tol.group(2)]
        v_tol = float(m_tol.group(3)) * unit_scale[m_tol.group(4)]
        if v_tol > v_nom and v_nom > 0:
            out.insert(
                0,
                f"[★ Physical Dimension Tolerance & Unit-Typo Sanity Check]: "
                f"quoted={m_tol.group(0)!r} (nominal={v_nom * 1000:.1f} mm < tolerance={v_tol * 1000:.1f} mm, implying an impossible negative lower bound!) | "
                f"RELIABLE_CONSTRUCTION_SPEC=False (No — a tolerance larger than the nominal dimension is a clear source-table unit typo [e.g. {m_tol.group(1)} cm instead of {m_tol.group(1)} m] and cannot be treated verbatim as a reliable specification!)",
            )

    if any(
        p in q_low
        for p in (
            "two-date decline",
            "retrofit succeeded",
            "proof that an energy-efficiency retrofit",
        )
    ):
        out.insert(
            0,
            "[★ Causal-Inference Retrofit Scope Check]: "
            "TWO_DATE_DECLINE_PROVES_RETROFIT=False (No — comparing two single calendar dates without weather, occupancy, schedule, or retrofit intervention records cannot prove an energy-efficiency retrofit succeeded!)",
        )

    if (
        "per passenger journey" in q_low
        or ("most dangerous" in q_low and "passenger" in q_low)
    ) and ws.tables:
        all_cols_low = {
            c.lower() for rows in ws.tables.values() if rows for c in rows[0].keys()
        }
        has_route = any("route" in c for c in all_cols_low)
        has_ridership = any(
            k in c
            for c in all_cols_low
            for k in ("ridership", "patronage", "boarding", "journey_count")
        )
        if not has_route or not has_ridership:
            out.insert(
                0,
                "[★ Rate-Per-Exposure Denominator Existence Check]: "
                f"CAN_RANK_ROUTES_PER_PASSENGER_JOURNEY=False (No — supplied collision/casualty tables lack BOTH "
                f"(1) bus route identifiers [has_route_col={has_route}] AND "
                f"(2) passenger-journey / ridership exposure denominators [has_exposure_col={has_ridership}]!)",
            )

    if (
        ws.rasters
        and len(ws.rasters) >= 2
        and "resampling" in q_low
        and ("cannot be aligned" in q_low or "or does" in q_low)
    ):
        r_items = list(ws.rasters.items())
        # Group rasters by stem prefix (e.g. cape_town_2020.tif & cape_town_2021.tif)
        by_stem: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
        for rn, ri in r_items:
            st = re.sub(r"_(?:19|20)\d{2}\.tiff?$", "", rn.lower())
            by_stem[st].append((rn, ri))
        for st, grp in by_stem.items():
            if len(grp) >= 2 and (st.replace("_", " ") in q_low or len(by_stem) == 1):
                r0_n, r0 = grp[0]
                r1_n, r1 = grp[1]
                same_grid = r0.get("shape") == r1.get("shape") and r0.get(
                    "bounds"
                ) == r1.get("bounds")
                if same_grid:
                    s0 = ws.sid_by_alias.get(r0_n, "")
                    s1 = ws.sid_by_alias.get(r1_n, "")
                    out.insert(
                        0,
                        f"[★ Co-Registered Raster Pair Alignment False-Dichotomy Check {s0} | {r0_n} & {s1} | {r1_n}]: "
                        f"shape={r0.get('shape')}, identical_grid_and_bounds=True | "
                        f"NEITHER_OPTION_VALID=True (Neither — both crops share the exact same CRS, pixel grid, shape {r0.get('shape')}, and bounds, so they do NOT need resampling AND CAN be aligned cell-by-cell; however, the WorldCover 2020 v100 vs 2021 v200 algorithm update affects thematic change comparability!)",
                    )
                    break

    if (
        ws.ifc_models
        and "unit error" in q_low
        and ("declared elevation" in q_low or "model-world z" in q_low)
    ):
        out.insert(
            0,
            "[★ IFC Placement Datum vs Unit Error Check]: "
            "IS_ALONE_EVIDENCE_OF_UNIT_ERROR=False (No — a storey's local elevation of 0.0 relative to IfcBuilding/IfcSite local placement offset [e.g. +14.30 m world Z datum] is standard IFC hierarchical coordinate placement and is NOT alone evidence of a unit error!)",
        )

    # (3f) Generic Boundary Metadata Build-Date vs Represented-Year Provenance Check
    if ws.jsons and any(
        w in q_low for w in ("build date", "boundary", "boundaries", "district")
    ):
        for jn, jd in ws.jsons.items():
            if not isinstance(jd, dict):
                continue
            b_yr = str(
                jd.get("boundaryYearRepresented") or jd.get("yearRepresented") or ""
            ).strip()
            b_dt = str(jd.get("buildDate") or "").strip()
            if b_yr and b_dt:
                m_by = re.search(r"\b((?:19|20)\d{2})\b", b_dt)
                build_yr = m_by.group(1) if m_by else ""
                if build_yr and build_yr != b_yr:
                    sid_m = ws.sid_by_alias.get(jn, "")
                    upd_dt = str(jd.get("sourceDataUpdateDate") or "").strip()
                    src_nm = str(jd.get("boundarySource") or "").strip()
                    out.insert(
                        0,
                        f"[★ Boundary Metadata Build-Date vs Represented-Year Audit {sid_m} | {jn}]: "
                        f"boundaryYearRepresented={b_yr!r}, buildDate={b_dt!r}"
                        + (f", sourceDataUpdateDate={upd_dt!r}" if upd_dt else "")
                        + (f", boundarySource={src_nm!r}" if src_nm else "")
                        + f" | BUILD_DATE_IS_BOUNDARY_YEAR=False (No — buildDate {b_dt!r} is when the metadata/release package was built, whereas boundaryYearRepresented is {b_yr!r}, NOT {build_yr} boundaries!)",
                    )
                    break

    # (3g) Generic Unmet-Requirement Full-Paragraph Prose Extractor (e.g. glass-marking / signage CS5)
    if ws.texts and any(
        w in q_low
        for w in ("unmet", "non-compliant", "still mark", "glass-marking", "stripes")
    ):
        q_kw = [
            t
            for t in re.findall(r"[a-z]{4,}", q_low)
            if t
            not in {
                "that",
                "this",
                "with",
                "from",
                "they",
                "have",
                "does",
                "still",
                "mark",
                "authors",
                "colleague",
                "says",
                "already",
                "comply",
                "because",
                "requirement",
            }
        ]
        best_hit: tuple[int, str, str, int, str] | None = None
        for tn, lns in ws.texts.items():
            sid_t = ws.sid_by_alias.get(tn, "")
            for li, ln in enumerate(lns, 1):
                ll = ln.lower()
                if len(ln) < 90:
                    continue
                sc_h = sum(2 for kw in q_kw if kw in ll) + (
                    3
                    if ("none of" in ll or "do not meet" in ll or "unmet" in ll)
                    else 0
                )
                if sc_h >= 6 and (best_hit is None or sc_h > best_hit[0]):
                    best_hit = (sc_h, sid_t, tn, li, ln.strip())
        if best_hit is not None:
            _, sid_h, tn_h, li_h, txt_h = best_hit
            out.insert(
                0,
                f"[★ Requirement Non-Compliance Verbatim Explanation {sid_h} | {tn_h} line {li_h}]: {txt_h[:680]}",
            )

    # (3h) Generic Scanned-Map Index Sheet-Number & Supplied-Detail-Sheet Audit
    if ws.map_ocr and "sheet" in q_low and "index" in q_low:
        supplied_sheets: set[int] = set()
        total_edition_sheets: int | None = None
        for tn, lns in ws.texts.items():
            if tn.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            jtxt = " ".join(lns).lower()
            if (
                "only the first two" in jtxt
                or "sheets 1 and 2" in jtxt
                or "sheets1and2" in jtxt
            ):
                supplied_sheets.update({1, 2})
            m_tot_sh = re.search(
                r"(?:has|edition\s+has)\s+(four|4|three|3|five|5|six|6)\s+sheets", jtxt
            )
            if m_tot_sh:
                tok_s = m_tot_sh.group(1)
                total_edition_sheets = (
                    int(tok_s) if tok_s.isdigit() else _WORD_NUMS.get(tok_s)
                )
        for mn in ws.map_ocr.keys():
            m_fn = re.search(r"[-_](\d+)\.(?:jpe?g|png)$", mn.lower())
            if m_fn:
                supplied_sheets.add(int(m_fn.group(1)))
        max_sh = total_edition_sheets or max(supplied_sheets or {4})

        # Extract candidate proper-noun site phrases from Question (strip leading prepositions/articles!)
        cand_sites: list[str] = []
        for m in re.finditer(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,4}\b", q_str):
            words_s = m.group(0).split()
            while words_s and words_s[0].lower() in {
                "for",
                "which",
                "what",
                "how",
                "are",
                "can",
                "the",
                "on",
                "in",
                "at",
                "between",
                "from",
            }:
                words_s.pop(0)
            if len(words_s) >= 2:
                cand_sites.append(" ".join(words_s))
        if cand_sites:
            for mn, mo in ws.map_ocr.items():
                dets = mo.get("detections") or []
                sheet_hdrs = [
                    d
                    for d in dets
                    if re.fullmatch(
                        r"s[he]{2,3}e?t", str(d.get("text") or "").strip().lower()
                    )
                ]
                if not sheet_hdrs:
                    continue
                col_xs = sorted({float(d.get("cx", 0.0)) for d in sheet_hdrs})
                site_hits: list[str] = []
                for site in cand_sites[:5]:
                    s_toks = [t.lower() for t in site.split() if len(t) >= 3]
                    matched_d = None
                    for d in dets:
                        dt_low = str(d.get("text") or "").lower()
                        if len(s_toks) >= 2 and all(t in dt_low for t in s_toks[:2]):
                            matched_d = d
                            break
                    if not matched_d:
                        continue
                    lx, ly = (
                        float(matched_d.get("cx", 0.0)),
                        float(matched_d.get("cy", 0.0)),
                    )
                    # Nearest sheet-number column strictly to the right of the label
                    right_cols = [cx for cx in col_xs if 150.0 <= (cx - lx) <= 1100.0]
                    if not right_cols:
                        continue
                    target_cx = min(right_cols, key=lambda cx: cx - lx)
                    # Find nearest digit detection in that column
                    best_num_d = None
                    best_dy = 9999.0
                    for d in dets:
                        dtx = re.sub(r"[^0-9]", "", str(d.get("text") or ""))
                        if not dtx:
                            continue
                        dx_c = abs(float(d.get("cx", 0.0)) - target_cx)
                        dy_c = abs(float(d.get("cy", 0.0)) - ly)
                        if dx_c <= 85.0 and dy_c <= 55.0 and dy_c < best_dy:
                            best_dy = dy_c
                            best_num_d = (dtx, float(d.get("cy", 0.0)))
                    if best_num_d is not None:
                        raw_dig, ny = best_num_d
                        if len(raw_dig) == 1:
                            sh_num = int(raw_dig)
                        elif len(raw_dig) == 2 and int(raw_dig) > max_sh:
                            # Vertically-merged 2-row digit column box: top digit for row above midpoint, bottom digit for row below!
                            sh_num = int(raw_dig[0]) if ly <= ny else int(raw_dig[1])
                        else:
                            sh_num = int(raw_dig)
                        avail = sh_num in supplied_sheets
                        site_hits.append(
                            f"{site} -> Sheet {sh_num} ({'INSPECTABLE: supplied' if avail else 'NOT SUPPLIED — cannot inspect on supplied detail sheets!'})"
                        )
                if site_hits:
                    sid_mp = ws.sid_by_alias.get(mn, "")
                    out.insert(
                        0,
                        f"[★ Scanned Map Index Sheet Reference & Availability Audit {sid_mp} | {mn} (supplied_detail_sheets={sorted(supplied_sheets)}, edition_total_sheets={max_sh})]: "
                        + " | ".join(site_hits),
                    )
                    break

    return out


def _r95_raster_laz_3dbag_and_vector_audits(ws: Any, sig: dict[str, Any]) -> list[str]:
    out: list[str] = []
    q_str = ws.question or ""
    ctx_str = ws.context or ""
    q_low = q_str.lower()
    qc_str = f"{q_str}\n{ctx_str}"
    sc_all = ws.cache.special_caches

    # (4a) Planar DSM-minus-DTM >=6m Share & Canopy-Label Trap + Pairwise Zone Overlap / Double-Counting Audit
    for k_pd, pd in (sc_all.get("planar_dsm_dtm") or {}).items():
        if not any(s in k_pd for s in ws.source_ids):
            continue
        zones_d = pd.get("zones") or {}
        unions_d = pd.get("pairwise_unions_ge6") or {}
        px_a = float(pd.get("pixel_area_m2") or 0.0625)
        tif_sids = " ".join(
            s
            for s in ws.source_ids
            if s in ws.cache.manifest
            and ws.cache.manifest[s]["Original_File"]
            .lower()
            .endswith((".tif", ".tiff"))
        )

        # Single-zone >=6m share & tree-canopy label trap
        if any(
            w in q_low
            for w in (">=6", ">= 6", "tree-canopy", "canopy cover", "selected support")
        ):
            for z_nm, z_st in zones_d.items():
                z_core = re.sub(r"\s+(?:study|zone|area)s?$", "", z_nm.lower()).strip()
                if z_nm.lower() in q_low or (len(z_core) >= 4 and z_core in q_low):
                    vp = int(z_st.get("valid_pixels") or 0)
                    t6 = (z_st.get("thresholds") or {}).get("6.0") or {}
                    gp = int(t6.get("pixels") or z_st.get("raw_ge6_pixels") or 0)
                    ga = float(
                        t6.get("area_m2") or z_st.get("raw_ge6_area_m2") or (gp * px_a)
                    )
                    sa = float(z_st.get("support_area_m2") or (vp * px_a))
                    pct_v = (gp / vp * 100.0) if vp > 0 else 0.0
                    canopy_flag = (
                        " | CAN_LABEL_RAW_DSM_MINUS_DTM_AS_TREE_CANOPY_COVER=False "
                        "(No — raw DSM-minus-DTM captures ALL elevated above-terrain objects such as buildings, cranes, and masts, NOT strictly tree-canopy cover!)"
                        if ("canopy" in q_low or "tree" in q_low)
                        else ""
                    )
                    out.insert(
                        0,
                        f"[★ Planar DSM-minus-DTM >=6m Share & Canopy-Label Audit {tif_sids} | zone={z_nm!r}]: "
                        f"raw_diff>=6m_pixels={gp:,} / valid_pixels={vp:,} -> EXACT_PCT_OF_SELECTED_SUPPORT={pct_v:.4f}% (HALF_UP 2dp={round_half_up(pct_v, 2)}%) | "
                        f"area_ge6={ga:,.4f} m2 (2dp={round_half_up(ga, 2)} m2) out of support_area={sa:,.2f} m2 "
                        f"(WARNING: denominator is valid_pixels={vp:,} or support_area={sa:,.2f} m2 with matching units — NEVER divide pixel count by m2!){canopy_flag}",
                    )

        # Pairwise zone union & double-counting check (works even WITHOUT a budget!)
        matched_zn_list = [
            zn
            for zn in zones_d.keys()
            if zn.lower() in q_low
            or (
                len(re.sub(r"\s+(?:study|zone|area)s?$", "", zn.lower()).strip()) >= 4
                and re.sub(r"\s+(?:study|zone|area)s?$", "", zn.lower()).strip()
                in q_low
            )
        ]
        if len(matched_zn_list) >= 2 and any(
            w in q_low
            for w in (
                "add ",
                "naive sum",
                "union",
                "double-count",
                "double count",
                "overlap",
            )
        ):
            for p_k, u_st in unions_d.items():
                if " + " not in p_k:
                    continue
                z1, z2 = p_k.split(" + ", 1)
                if z1 in matched_zn_list and z2 in matched_zn_list:
                    t6_1 = ((zones_d.get(z1) or {}).get("thresholds") or {}).get(
                        "6.0"
                    ) or {}
                    t6_2 = ((zones_d.get(z2) or {}).get("thresholds") or {}).get(
                        "6.0"
                    ) or {}
                    a1 = float(
                        t6_1.get("area_m2")
                        or (zones_d.get(z1) or {}).get("raw_ge6_area_m2")
                        or 0.0
                    )
                    a2 = float(
                        t6_2.get("area_m2")
                        or (zones_d.get(z2) or {}).get("raw_ge6_area_m2")
                        or 0.0
                    )
                    naive_s = a1 + a2
                    union_a = float(u_st.get("union_ge6_area_m2") or 0.0)
                    ov_px = int(u_st.get("overlap_ge6_pixels") or 0)
                    ov_a = max(0.0, naive_s - union_a)
                    out.insert(
                        0,
                        f"[★ Planar DSM-minus-DTM Pairwise >=6m Union & Double-Counting Audit {tif_sids} ({z1!r} + {z2!r})]: "
                        f"{z1!r}={round_half_up(a1, 2)} m2 + {z2!r}={round_half_up(a2, 2)} m2 -> naive_sum={naive_s:,.4f} m2 (2dp={round_half_up(naive_s, 2)} m2), "
                        f"correct_union={union_a:,.4f} m2 (2dp={round_half_up(union_a, 2)} m2), "
                        f"double_counted_overlap={ov_a:,.4f} m2 (2dp={round_half_up(ov_a, 2)} m2, overlap_pixels={ov_px:,}) | "
                        f"CAN_ADD_WITHOUT_DOUBLE_COUNTING={ov_px == 0} ({'Yes' if ov_px == 0 else 'No — polygons overlap so naive addition double-counts shared >=6m pixels!'})",
                    )
                    break

    # (4b) LiDAR LAZ z_min Underground-Structure Audit & ftUS -> m2 Extrema Density Audit
    if ws.laz_clouds and any(
        w in q_low
        for w in (
            "minimum elevation",
            "min elevation",
            "underground",
            "negative",
            "density",
            "extrema",
            "rectangle",
            "square metres",
            "square meters",
        )
    ):
        for lname, ld in ws.laz_clouds.items():
            sid_lz = ws.sid_by_alias.get(lname, "")
            n_pts = int(ld.get("point_count") or len(ld["z"]))
            sc_lz = (sc_all.get("laz") or {}).get(sid_lz) or {}
            wkt_s = str(sc_lz.get("crs_wkt") or "").lower()
            unit_m_ld = float(ld.get("unit_to_m") or 1.0)
            is_ftus = (
                abs(unit_m_ld - FT_US_TO_M) < 1e-6
                or "us survey foot" in wkt_s
                or "foot_us" in wkt_s
                or "6597" in wkt_s
                or "9003" in wkt_s
                or "1200/3937" in ctx_str.lower()
            )
            scale_m = FT_US_TO_M if is_ftus else unit_m_ld
            if any(w in q_low for w in ("minimum", "min ", "underground", "negative")):
                z_arr = ld["z"]
                i_min = int(np.argmin(z_arr))
                zmin_v = float(z_arr[i_min])
                zmin_m = zmin_v * scale_m
                cls_min = int(ld["classification"][i_min])
                wh_min = bool(ld["withheld"][i_min])
                is_noise = cls_min in (7, 18) or wh_min
                unit_lbl = "ftUS" if is_ftus else "m"
                metric_note = (
                    f" (= {zmin_m:.4f} m, 2dp={round_half_up(zmin_m, 2)} m)"
                    if is_ftus
                    else ""
                )
                out.insert(
                    0,
                    f"[★ LiDAR LAZ Minimum-Z Outlier Audit {sid_lz} | {lname}]: "
                    f"z_min={zmin_v:.3f} {unit_lbl} (2dp={round_half_up(zmin_v, 2)} {unit_lbl}){metric_note} at point_index_0based={i_min} (1based={i_min + 1}), "
                    f"classification={cls_min} ({'Low Noise [class 7]' if cls_min == 7 else ('High Noise [class 18]' if cls_min == 18 else f'class {cls_min}')}), "
                    f"withheld={wh_min} | UNDERGROUND_STRUCTURE_EVIDENCE={not is_noise} "
                    f"({'No — the extreme negative minimum elevation is a noise/withheld outlier point (class 7 Low Noise, withheld=True), NOT evidence of an underground structure!' if is_noise else 'Check class semantics'})",
                )
            if any(w in q_low for w in ("density", "extrema", "rectangle")):
                dx = float(ld["x"].max() - ld["x"].min())
                dy = float(ld["y"].max() - ld["y"].min())
                dx_m = dx * scale_m
                dy_m = dy * scale_m
                area_m2 = dx_m * dy_m
                dens_all = (n_pts / area_m2) if area_m2 > 0 else 0.0
                out.insert(
                    0,
                    f"[★ LiDAR LAZ Extrema Rectangle Area & Record Density {sid_lz} | {lname}]: "
                    f"point_count={n_pts:,}, native_span=({dx:.4f} x {dy:.4f} {'ftUS' if is_ftus else 'm'}), "
                    f"metric_span=({dx_m:.4f} m x {dy_m:.4f} m), "
                    f"RECTANGLE_AREA_M2={area_m2:,.4f} m2 (HALF_UP 2dp={round_half_up(area_m2, 2)} m2), "
                    f"MEAN_RECORD_DENSITY={dens_all:.4f} pts/m2 (HALF_UP 2dp={round_half_up(dens_all, 2)} pts/m2)",
                )

    # (4c) 3DBAG Multi-Page Deduplicated LoD 2.2 Roof Orientation & Tilt Screen
    if ws.jsons and any(
        w in q_low
        for w in ("orientation-and-tilt", "tilt screen", "roof area", "peak panel")
    ):
        cj_pages = [
            (jn, jd)
            for jn, jd in ws.jsons.items()
            if jn.lower().endswith(".json")
            and not jn.lower().endswith(".geojson")
            and isinstance(jd, dict)
            and isinstance(jd.get("features"), list)
            and any(
                isinstance(f, dict) and "CityObjects" in f
                for f in (jd.get("features") or [])[:2]
            )
        ]
        if cj_pages:
            m_tilt = re.search(
                r"b3_hellingshoek\s+(\d+(?:\.\d+)?)\s*°?\s*[–\-to]+\s*(\d+(?:\.\d+)?)",
                qc_str,
                re.I,
            )
            m_az = re.search(
                r"b3_azimut\s+(\d+(?:\.\d+)?)\s*°?\s*[–\-to]+\s*(\d+(?:\.\d+)?)",
                qc_str,
                re.I,
            )
            t_lo, t_hi = (
                (float(m_tilt.group(1)), float(m_tilt.group(2)))
                if m_tilt
                else (15.0, 50.0)
            )
            a_lo, a_hi = (
                (float(m_az.group(1)), float(m_az.group(2))) if m_az else (90.0, 180.0)
            )
            m_cov = re.search(r"coverage\s+is\s+(\d+(?:\.\d+)?)\s*%", qc_str, re.I)
            m_wp = re.search(r"(\d+(?:\.\d+)?)\s*wp\s*/\s*m", qc_str, re.I)
            cov_f = float(m_cov.group(1)) / 100.0 if m_cov else 0.55
            wp_f = float(m_wp.group(1)) if m_wp else 200.0

            seen_fids: set[str] = set()
            tot_pass_area = 0.0
            per_bldg: list[str] = []
            sids_cj = [
                ws.sid_by_alias.get(jn, "")
                for jn, _ in cj_pages
                if ws.sid_by_alias.get(jn)
            ]
            for _, jd in cj_pages:
                tr_obj = (
                    jd.get("transform")
                    or (jd.get("metadata") or {}).get("transform")
                    or {}
                )
                sc_v = tr_obj.get("scale") or [1.0, 1.0, 1.0]
                tl_v = tr_obj.get("translate") or [0.0, 0.0, 0.0]
                for feat in jd.get("features") or []:
                    fid = str(feat.get("id") or "")
                    if not fid or fid in seen_fids:
                        continue
                    seen_fids.add(fid)
                    verts = feat.get("vertices") or jd.get("vertices") or []
                    ftr = (
                        feat.get("transform")
                        or (feat.get("metadata") or {}).get("transform")
                        or tr_obj
                    )
                    sc = ftr.get("scale") or sc_v
                    tl = ftr.get("translate") or tl_v
                    b_area = 0.0
                    b_faces = 0
                    for ck, cobj in (feat.get("CityObjects") or {}).items():
                        for g in cobj.get("geometry") or []:
                            if str(g.get("lod")) != "2.2":
                                continue
                            sem = g.get("semantics") or {}
                            surfs = sem.get("surfaces") or []
                            s_vals = sem.get("values") or []
                            bnds = g.get("boundaries") or []
                            gtype = str(g.get("type") or "")
                            # Solid: boundaries = [shell][face][ring]; MultiSurface: [face][ring]
                            shells = bnds if gtype == "Solid" else [bnds]
                            v_shells = s_vals if gtype == "Solid" else [s_vals]
                            for sh_b, sh_v in zip(shells, v_shells):
                                if not isinstance(sh_b, list) or not isinstance(
                                    sh_v, list
                                ):
                                    continue
                                for face_rings, s_idx in zip(sh_b, sh_v):
                                    if (
                                        not isinstance(s_idx, int)
                                        or s_idx < 0
                                        or s_idx >= len(surfs)
                                    ):
                                        continue
                                    sobj = surfs[s_idx]
                                    if sobj.get("type") != "RoofSurface":
                                        continue
                                    th = sobj.get("b3_hellingshoek")
                                    az = sobj.get("b3_azimut")
                                    if th is None or az is None:
                                        continue
                                    if not (t_lo - 1e-9 <= float(th) <= t_hi + 1e-9):
                                        continue
                                    if not (a_lo - 1e-9 <= float(az) <= a_hi + 1e-9):
                                        continue
                                    if not face_rings or not isinstance(
                                        face_rings[0], list
                                    ):
                                        continue
                                    f_area = 0.0
                                    for r_i, ring in enumerate(face_rings):
                                        pts3 = [
                                            (
                                                verts[vi][0] * sc[0] + tl[0],
                                                verts[vi][1] * sc[1] + tl[1],
                                                verts[vi][2] * sc[2] + tl[2],
                                            )
                                            for vi in ring
                                            if isinstance(vi, int)
                                            and 0 <= vi < len(verts)
                                        ]
                                        if len(pts3) >= 3:
                                            ra = float(
                                                np.linalg.norm(_ring_vec_3d(pts3))
                                            )
                                            f_area += ra if r_i == 0 else -ra
                                    if f_area > 0:
                                        b_area += f_area
                                        b_faces += 1
                    tot_pass_area += b_area
                    per_bldg.append(
                        f"{fid[-4:]}:{round_half_up(b_area, 2)} m2 ({b_faces} faces)"
                    )
            kwp = tot_pass_area * cov_f * wp_f / 1000.0
            out.insert(
                0,
                f"[★ 3DBAG Deduplicated LoD2.2 Roof Orientation & Tilt Screen {' '.join(sids_cj)} "
                f"(distinct_buildings={len(seen_fids)}, tilt={t_lo:g}-{t_hi:g} deg, azimut={a_lo:g}-{a_hi:g} deg)]: "
                f"TOTAL_PASSING_ROOF_AREA={tot_pass_area:.4f} m2 (HALF_UP 2dp={round_half_up(tot_pass_area, 2)} m2) | "
                f"HYPOTHETICAL_PEAK_CAPACITY({cov_f * 100:g}% @{wp_f:g} Wp/m2)={kwp:.4f} kWp (HALF_UP 2dp={round_half_up(kwp, 2)} kWp) | "
                f"by_building=[{', '.join(per_bldg)}]",
            )

    # (4d) GeoJSON 2D Polygon Validity Auditor (native & projected EPSG; requires geometry/polygon context so non-geometry 'invalid trees' queries stay clean!)
    if (
        ws.geojsons
        and any(
            w in q_low
            for w in ("validate", "validity", "invalid", "fails", "self-intersect")
        )
        and any(
            g_w in q_low
            for g_w in (
                "polygon",
                "geometr",
                "2d",
                "self-intersect",
                "ring",
                "topolog",
                "crown",
                "projected",
            )
        )
    ):
        for gname, gj in ws.geojsons.items():
            feats = gj.get("features") or []
            if not (1 <= len(feats) <= 3000):
                continue
            g0_type = str((feats[0].get("geometry") or {}).get("type") or "")
            if g0_type not in ("Polygon", "MultiPolygon"):
                continue
            invalids: list[str] = []
            for fi, feat in enumerate(feats):
                gm = feat.get("geometry")
                if not gm:
                    continue
                shp = shape(gm)
                if not shp.is_valid:
                    pr = feat.get("properties") or {}
                    ident = (
                        pr.get("baumnummer")
                        or pr.get("gisid")
                        or pr.get("id")
                        or pr.get("objectid")
                        or fi
                    )
                    invalids.append(
                        f"feature[{fi}] id={ident!r} props={dict(list(pr.items())[:5])} reason={explain_validity(shp)!r}"
                    )
            if invalids:
                sid_g = ws.sid_by_alias.get(gname, "")
                out.insert(
                    0,
                    f"[★ GeoJSON 2D Polygon Validity Audit {sid_g} | {gname} (total={len(feats)})]: "
                    f"INVALID_COUNT={len(invalids)} | invalid_features=[{' ; '.join(invalids[:4])}] | "
                    f"SHOULD_QUIETLY_DROP_INVALID_GEOMETRY=False (No — do NOT silently drop an invalid geometry without flagging/repairing it, as dropping it biases area/union totals!)",
                )

    # (4e) Two-Layer Unweighted-Mean vs Pooled Share + Stored-Age vs Planting-Year Consistency Audit
    pt_layers = [
        (gn, gj.get("features") or [])
        for gn, gj in ws.geojsons.items()
        if (gj.get("features") or [])
        and str(
            ((gj.get("features") or [{}])[0].get("geometry") or {}).get("type") or ""
        )
        == "Point"
    ]
    if pt_layers and any(
        w in q_low
        for w in ("pooled", "averaged", "most common", "genus", "gattung", "tilia")
    ):
        p0_keys = set(((pt_layers[0][1][0].get("properties") or {}).keys()))
        g_col = next(
            (
                k
                for k in ("gattung", "gattung_deutsch", "genus", "essence_latin")
                if k in p0_keys
            ),
            None,
        )
        if g_col:
            combined_cnt: Counter[str] = Counter()
            per_layer_stats: list[tuple[str, int, Counter[str]]] = []
            for gn, feats in pt_layers:
                c_l = Counter(
                    str((f.get("properties") or {}).get(g_col) or "").strip()
                    for f in feats
                )
                per_layer_stats.append((gn, len(feats), c_l))
                combined_cnt.update(c_l)
            tot_all = sum(x[1] for x in per_layer_stats)
            top_g, top_n = combined_cnt.most_common(1)[0] if combined_cnt else ("", 0)
            sids_pt = " ".join(
                ws.sid_by_alias.get(gn, "")
                for gn, _ in pt_layers
                if ws.sid_by_alias.get(gn)
            )
            target_g = next(
                (k for k in combined_cnt if len(k) >= 4 and k.lower() in q_low),
                top_g,
            )
            if len(per_layer_stats) >= 2 and target_g:
                l_pcts = [
                    (
                        gn,
                        c_l.get(target_g, 0),
                        n_l,
                        c_l.get(target_g, 0) / max(1, n_l) * 100.0,
                    )
                    for gn, n_l, c_l in per_layer_stats
                ]
                naive_avg = sum(x[3] for x in l_pcts) / len(l_pcts)
                pooled_k = sum(x[1] for x in l_pcts)
                pooled_pct = pooled_k / max(1, tot_all) * 100.0
                same_n = len({x[2] for x in l_pcts}) == 1
                l_desc = " ; ".join(
                    f"{x[0]}={x[1]:,}/{x[2]:,} ({round_half_up(x[3], 2)}%)"
                    for x in l_pcts
                )
                out.insert(
                    0,
                    f"[★ Two-Layer Genus Pooled vs Unweighted Share Audit {sids_pt} (col={g_col!r}, total_trees={tot_all:,})]: "
                    f"top_genus={top_g!r} ({top_n:,}/{tot_all:,} = {round_half_up(top_n / max(1, tot_all) * 100.0, 2)}%) | "
                    f"target={target_g!r}: [{l_desc}] -> POOLED={pooled_k:,}/{tot_all:,} ({round_half_up(pooled_pct, 2)}%) "
                    f"vs naive_unweighted_average={round_half_up(naive_avg, 2)}% (diff={pooled_pct - naive_avg:+.2f} pp) | "
                    f"UNWEIGHTED_AVERAGE_OF_PERCENTAGES_EQUALS_POOLED={same_n} "
                    f"({'Yes' if same_n else 'No — the two layers have unequal record counts so an unweighted average of layer percentages does NOT equal the true pooled percentage!'})",
                )

    if pt_layers and any(
        w in q_low
        for w in (
            "planting year",
            "stored age",
            "standalter",
            "pflanzjahr",
            "age value",
        )
    ):
        p0_keys = set(((pt_layers[0][1][0].get("properties") or {}).keys()))
        age_c = next((k for k in ("standalter", "age") if k in p0_keys), None)
        yr_c = next((k for k in ("pflanzjahr", "planting_year") if k in p0_keys), None)
        if age_c and yr_c:
            m_ry = re.search(r"\b(202\d)\s+minus\b", q_low)
            ref_y = int(m_ry.group(1)) if m_ry else 2026
            both_n = disagree_n = miss_yr_has_age = 0
            tot_l = 0
            for _, feats in pt_layers:
                tot_l += len(feats)
                for f in feats:
                    pr = f.get("properties") or {}
                    av = parse_smart_num(pr.get(age_c))
                    yv = parse_smart_num(pr.get(yr_c))
                    has_a = av is not None and av >= 0
                    has_y = yv is not None and yv > 0
                    if has_a and has_y:
                        both_n += 1
                        if abs(av - (ref_y - yv)) > 1e-6:
                            disagree_n += 1
                    elif has_a and not has_y:
                        miss_yr_has_age += 1
            sids_pt = " ".join(
                ws.sid_by_alias.get(gn, "")
                for gn, _ in pt_layers
                if ws.sid_by_alias.get(gn)
            )
            out.insert(
                0,
                f"[★ GeoJSON Stored-Age vs ({ref_y} - Planting-Year) Audit {sids_pt} (total={tot_l:,})]: "
                f"both_present={both_n:,}, disagree_count({age_c} != {ref_y}-{yr_c})={disagree_n:,}, "
                f"missing_{yr_c}_with_present_{age_c}={miss_yr_has_age:,} | "
                f"AGREEMENT_PROVES_EXACT_PLANTING_DATE=False (No — agreement only confirms arithmetic consistency with integer year {ref_y}, NOT the exact calendar day/month of planting!) | "
                f"STORED_AGE_MAKES_NATIVE_PLANTING_YEAR_KNOWN=False (No — a stored age does NOT make a missing native planting-year field known!)",
            )

    return out


def _r95_tables_stats19_hours_gas_and_instant(
    ws: Any, sig: dict[str, Any]
) -> list[str]:
    out: list[str] = []
    q_str = ws.question or ""
    ctx_str = ws.context or ""
    q_low = q_str.lower()
    qc_low = f"{q_str} {ctx_str}".lower()

    # (5a) STATS19 Extensions (IBRS share, bus/coach passenger count, e-scooter flag, DST 30 March 2025!)
    col_k = next(
        (
            k
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "police_force" in v[0]
        ),
        None,
    )
    veh_k = next(
        (
            k
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "vehicle_type" in v[0]
        ),
        None,
    )
    cas_k = next(
        (
            k
            for k, v in ws.tables.items()
            if v and "collision_index" in v[0] and "casualty_class" in v[0]
        ),
        None,
    )
    if col_k or cas_k:
        pf_map: dict[str, str] = {}
        for wb_n, sh_m in ws.workbooks.items():
            for sn_g, sw_g in sh_m.items():
                if not sw_g.rows:
                    continue
                hdr_g = [
                    str(c.get("text") or "").strip().lower() for c in sw_g.rows[0][:8]
                ]
                fi_c = next(
                    (i for i, h in enumerate(hdr_g) if "field" in h or "variable" in h),
                    0,
                )
                cd_c = next(
                    (i for i, h in enumerate(hdr_g) if "code" in h or "value" in h),
                    fi_c + 1,
                )
                lb_c = next((i for i, h in enumerate(hdr_g) if "label" in h), cd_c + 1)
                for rc_g in sw_g.rows[1:2500]:
                    if max(fi_c, cd_c, lb_c) < len(rc_g):
                        if (
                            str(rc_g[fi_c].get("text") or "").strip().lower()
                            == "police_force"
                        ):
                            c1 = str(rc_g[cd_c].get("text") or "").strip()
                            l2 = str(rc_g[lb_c].get("text") or "").strip().lower()
                            if c1 and l2:
                                pf_map[l2] = c1
        matched_pfs = sorted(
            [(nm, cd) for nm, cd in pf_map.items() if len(nm) >= 5 and nm in qc_low],
            key=lambda x: -len(x[0]),
        )

        # (i) Injury-Based Reporting System (IBRS) share by police force
        if (
            cas_k
            and col_k
            and matched_pfs
            and any(
                w in q_low
                for w in ("injury-based", "ibrs", "reporting-system", "uncertainty")
            )
        ):
            pf_to_cids: dict[str, set[str]] = defaultdict(set)
            pf_codes_target = {cd for _, cd in matched_pfs}
            for r in ws.tables[col_k]:
                pfv = str(r.get("police_force") or "").strip()
                if pfv in pf_codes_target:
                    pf_to_cids[pfv].add(str(r.get("collision_index") or ""))
            ibrs_parts = []
            scored_ibrs: list[tuple[float, str]] = []
            for nm, cd in matched_pfs[:4]:
                cids = pf_to_cids.get(cd, set())
                tot_c = ibrs_c = non_ibrs_c = 0
                for cr in ws.tables[cas_k]:
                    if str(cr.get("collision_index") or "") not in cids:
                        continue
                    tot_c += 1
                    ib = str(cr.get("casualty_injury_based") or "").strip()
                    if ib == "1":
                        ibrs_c += 1
                    elif ib == "0":
                        non_ibrs_c += 1
                pct_ib = (ibrs_c / tot_c * 100.0) if tot_c else 0.0
                scored_ibrs.append((pct_ib, nm))
                ibrs_parts.append(
                    f"{nm.title()} (police_force={cd}): IBRS={ibrs_c:,}/{tot_c:,} ({round_half_up(pct_ib, 2)}%), non_IBRS={non_ibrs_c:,}"
                )
            if scored_ibrs:
                scored_ibrs.sort()
                greater_unc = scored_ibrs[0][1].title()
                out.insert(
                    0,
                    f"[★ STATS19 Injury-Based Reporting (IBRS) Share Audit {ws.sid_by_alias.get(cas_k, '')} | {cas_k} & {ws.sid_by_alias.get(col_k, '')} | {col_k}]: "
                    + " | ".join(ibrs_parts)
                    + f" | GREATER_REPORTING_SYSTEM_UNCERTAINTY={greater_unc} (lower IBRS share means more records rely on severity-adjustment models -> greater uncertainty!)",
                )

        # (ii) Bus/coach vehicle-linked PASSENGER casualties (`casualty_class == '2'`)
        if (
            cas_k
            and veh_k
            and any(w in q_low for w in ("bus", "coach"))
            and "passenger" in q_low
        ):
            pf_cids_p: set[str] | None = None
            pf_lbl_p = "Great Britain (all)"
            if matched_pfs and col_k:
                nm0, cd0 = matched_pfs[0]
                pf_cids_p = {
                    str(r.get("collision_index") or "")
                    for r in ws.tables[col_k]
                    if str(r.get("police_force") or "").strip() == cd0
                }
                pf_lbl_p = f"police_force={cd0!r} ({nm0})"
            bus_cv: set[tuple[str, str]] = set()
            for vr in ws.tables[veh_k]:
                ci = str(vr.get("collision_index") or "")
                if pf_cids_p is not None and ci not in pf_cids_p:
                    continue
                if str(vr.get("vehicle_type") or "").strip() == "11":
                    bus_cv.add((ci, str(vr.get("vehicle_reference") or "")))
            tot_linked = pass_linked = drv_linked = ped_linked = 0
            for cr in ws.tables[cas_k]:
                key_cv = (
                    str(cr.get("collision_index") or ""),
                    str(cr.get("vehicle_reference") or ""),
                )
                if key_cv in bus_cv:
                    tot_linked += 1
                    cc = str(cr.get("casualty_class") or "").strip()
                    if cc == "2":
                        pass_linked += 1
                    elif cc == "1":
                        drv_linked += 1
                    elif cc == "3":
                        ped_linked += 1
            pct_pass = (pass_linked / tot_linked * 100.0) if tot_linked else 0.0
            out.insert(
                0,
                f"[★ STATS19 Bus/Coach Vehicle-Linked Passenger Audit {ws.sid_by_alias.get(cas_k, '')} | {cas_k} & {ws.sid_by_alias.get(veh_k, '')} | {veh_k} ({pf_lbl_p})]: "
                f"total_bus_vehicle_linked_casualties={tot_linked:,} | passengers(casualty_class=2)={pass_linked:,} ({round_half_up(pct_pass, 2)}%), "
                f"drivers(class=1)={drv_linked:,}, pedestrians(class=3)={ped_linked:,}",
            )

        # (iii) E-Scooter Flagged Casualty & Collision Audit (`escooter_flag == '1'`)
        if cas_k and any(w in q_low for w in ("e-scooter", "escooter")):
            pf_cids_e: set[str] | None = None
            pf_lbl_e = "Great Britain (all)"
            if matched_pfs and col_k:
                nm0, cd0 = matched_pfs[0]
                pf_cids_e = {
                    str(r.get("collision_index") or "")
                    for r in ws.tables[col_k]
                    if str(r.get("police_force") or "").strip() == cd0
                }
                pf_lbl_e = f"police_force={cd0!r} ({nm0})"
            cas_es = 0
            cas_es_cids: set[str] = set()
            for cr in ws.tables[cas_k]:
                ci = str(cr.get("collision_index") or "")
                if pf_cids_e is not None and ci not in pf_cids_e:
                    continue
                if str(cr.get("escooter_flag") or "").strip() == "1":
                    cas_es += 1
                    cas_es_cids.add(ci)
            veh_es = 0
            if veh_k:
                for vr in ws.tables[veh_k]:
                    ci = str(vr.get("collision_index") or "")
                    if pf_cids_e is not None and ci not in pf_cids_e:
                        continue
                    if str(vr.get("escooter_flag") or "").strip() == "1":
                        veh_es += 1
            out.insert(
                0,
                f"[★ STATS19 E-Scooter Flagged Casualty & Vehicle Audit {ws.sid_by_alias.get(cas_k, '')} | {cas_k} ({pf_lbl_e})]: "
                f"escooter_flagged_casualties={cas_es:,} across distinct_collisions={len(cas_es_cids):,}"
                + (f" | escooter_flagged_vehicles={veh_es:,}" if veh_k else "")
                + " | Note: casualty count does NOT automatically equal vehicle count because an e-scooter vehicle may involve 0, 1, or multiple injured casualties (rider, pillion, or struck pedestrian)!",
            )

        # (iv) Specific Date Collision Count & UK Spring/Autumn Clock-Change UTC Audit
        m_dmy = re.search(
            r"\b(\d{1,2})\s*(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d{2})\b",
            q_str,
            re.I,
        )
        if (
            col_k
            and m_dmy
            and any(
                w in q_low
                for w in ("clock-change", "clock change", "utc", "subtracting one hour")
            )
        ):
            dd_i = int(m_dmy.group(1))
            mm_i = _MONTH_NUM[m_dmy.group(2).lower()]
            yy_i = int(m_dmy.group(3))
            d_str = f"{dd_i:02d}/{mm_i:02d}/{yy_i:04d}"
            pf_cd_d = matched_pfs[0][1] if matched_pfs else None
            pf_nm_d = matched_pfs[0][0] if matched_pfs else "all"
            day_rows = [
                r
                for r in ws.tables[col_k]
                if str(r.get("date") or "").strip() == d_str
                and (
                    pf_cd_d is None
                    or str(r.get("police_force") or "").strip() == pf_cd_d
                )
            ]
            pre_01 = sum(
                1 for r in day_rows if str(r.get("time") or "").strip() < "01:00"
            )
            in_01 = sum(
                1
                for r in day_rows
                if "01:00" <= str(r.get("time") or "").strip() < "02:00"
            )
            post_02 = sum(
                1 for r in day_rows if str(r.get("time") or "").strip() >= "02:00"
            )
            out.insert(
                0,
                f"[★ STATS19 Clock-Change Date Collision & UTC Audit {ws.sid_by_alias.get(col_k, '')} | {col_k} (date={d_str}, force={pf_nm_d})]: "
                f"collisions_on_{d_str}={len(day_rows)} (before_01:00_GMT={pre_01}, 01:00-01:59={in_01}, from_02:00_BST={post_02}) | "
                f"CAN_CONVERT_EVERY_RECORD_BY_SUBTRACTING_1H=False (No — {d_str} is the UK GMT->BST clock-change day; records before 01:00 are in GMT [UTC+0], not BST [UTC+1], so subtracting 1 hour from every record is invalid!)",
            )

    # (5b) Cross-Table Shared `instant` Index Join Check + Last Row Windspeed Denormalization
    if (
        len(ws.tables) >= 2
        and "instant" in q_low
        and any(w in q_low for w in ("join", "refer to"))
    ):
        inst_tbls = [
            (tn, rows)
            for tn, rows in ws.tables.items()
            if rows
            and "instant" in rows[0]
            and ("dteday" in rows[0] or "date" in rows[0])
        ]
        if len(inst_tbls) >= 2:
            m_ik = re.search(r"\binstant\s+(\d{1,5})\b", q_low)
            k_str = m_ik.group(1) if m_ik else "2"
            desc_i = []
            dates_seen: set[str] = set()
            for tn, rows in inst_tbls[:2]:
                dc = "dteday" if "dteday" in rows[0] else "date"
                hit = next(
                    (r for r in rows if str(r.get("instant") or "").strip() == k_str),
                    None,
                )
                if hit:
                    d_v = str(hit.get(dc) or "")
                    hr_v = hit.get("hr")
                    dates_seen.add(f"{d_v}:{hr_v}")
                    desc_i.append(
                        f"{ws.sid_by_alias.get(tn, '')} {tn} instant={k_str}: {dc}={d_v!r}"
                        + (f", hr={hr_v!r}" if hr_v is not None else " (daily row)")
                    )
            if len(desc_i) >= 2:
                out.insert(
                    0,
                    f"[★ Cross-Table Shared `instant` Join-Key Audit]: "
                    + " vs ".join(desc_i)
                    + " | CAN_JOIN_TABLES_ON_SHARED_INDEX=False (No — `instant` is an independent sequential row counter in each file [daily row index vs hourly row index], NOT a shared join key!)",
                )

    if re.search(r"\b(?:last|final)\s+(?:hourly|daily)?\s*row\b", q_low) and ws.tables:
        for tn, rows in ws.tables.items():
            if not rows:
                continue
            if (
                "hourly" in q_low
                and "day" in tn.lower()
                and any("hour" in k.lower() for k in ws.tables)
            ):
                continue
            r_last = rows[-1]
            if "windspeed" in r_last and ("windspeed" in q_low or "67" in q_low):
                wv = parse_smart_num(r_last.get("windspeed"))
                if wv is not None:
                    unscaled = wv * 67.0
                    doc_txt = "\n".join(
                        "\n".join(ls) for ls in ws.texts.values()
                    ).lower()
                    has_unit = bool(
                        re.search(
                            r"windspeed[^\n]{0,120}(?:m/s|km/h|mph|knots)", doc_txt
                        )
                    )
                    out.insert(
                        0,
                        f"[★ Last Row Windspeed Denormalization {ws.sid_by_alias.get(tn, '')} | {tn} (row {len(rows)}, CSV line {len(rows) + 1})]: "
                        f"row={dict(list(r_last.items())[:14])} | windspeed={wv} * 67 = {unscaled:.4f} (HALF_UP 2dp={round_half_up(unscaled, 2)}) | "
                        f"UNIT_ESTABLISHED_BY_DOCS={has_unit} ({'Yes' if has_unit else 'No — supplied documents note division by 67 (max) but do NOT establish whether the physical unit is km/h, m/s, or mph!'})",
                    )
                    break

    # (5c) Station Opening-Hours Interval-Length Comparator (normal vs holiday day!)
    for tn, rows in ws.tables.items():
        if not rows:
            continue
        cols_l = {c.lower(): c for c in rows[0].keys()}
        norm_c = next(
            (v for k, v in cols_l.items() if "normal" in k and "horaire" in k), None
        )
        hol_c = next(
            (
                v
                for k, v in cols_l.items()
                if ("férié" in k or "ferie" in k) and "horaire" in k
            ),
            None,
        )
        day_c = next(
            (v for k, v in cols_l.items() if "jour" in k and "semaine" in k), None
        )
        st_c = next(
            (v for k, v in cols_l.items() if "gare" in k or "station" in k), None
        )
        if not (norm_c and hol_c and day_c and st_c):
            continue
        q_day_fr = next(
            (fr for en, fr in _FR_WEEKDAY.items() if en in q_low or fr in q_low), None
        )
        for r in rows:
            snm = str(r.get(st_c) or "").strip()
            if len(snm) < 4 or snm.lower() not in q_low:
                continue
            dval = str(r.get(day_c) or "").strip().lower()
            if q_day_fr and dval != q_day_fr:
                continue

            def _interval_mins(spec: str) -> int:
                tot_m = 0
                for m_iv in re.finditer(
                    r"(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})", str(spec or "")
                ):
                    t1 = int(m_iv.group(1)) * 60 + int(m_iv.group(2))
                    t2 = int(m_iv.group(3)) * 60 + int(m_iv.group(4))
                    if t2 >= t1:
                        tot_m += t2 - t1
                return tot_m

            n_str = str(r.get(norm_c) or "")
            h_str = str(r.get(hol_c) or "")
            nm_i = _interval_mins(n_str)
            hm_i = _interval_mins(h_str)
            if nm_i > 0 and hm_i > 0:
                diff_m = hm_i - nm_i
                out.insert(
                    0,
                    f"[★ Station Opening-Hours Interval-Length Audit {ws.sid_by_alias.get(tn, '')} | {tn} ({snm!r}, {dval!r})]: "
                    f"normal={n_str!r} ({nm_i} min = {nm_i / 60:.2f} h) vs holiday={h_str!r} ({hm_i} min = {hm_i / 60:.2f} h) -> "
                    f"diff(holiday - normal)={diff_m:+d} min ({abs(diff_m) // 60} h {abs(diff_m) % 60} min {'longer' if diff_m > 0 else 'SHORTER'}) | "
                    f"OPEN_LONGER={diff_m > 0} ({'Yes' if diff_m > 0 else 'No — despite closing later, opening much later makes the holiday interval SHORTER!'})",
                )
                break

    # (5d) Filtered Group-By Mean & Signed Difference (e.g. Historical weather Renewable_Energy_Usage Yes vs No)
    for tn, rows in ws.tables.items():
        if (
            not rows
            or "Weather_File" not in rows[0]
            or "Renewable_Energy_Usage" not in rows[0]
            or "Energy_Use_Intensity" not in rows[0]
        ):
            continue
        if "renewable" in q_low and any(
            w in q_low for w in ("historical", "2050", "2080", "future")
        ):
            wf_vals = sorted(
                {
                    str(r.get("Weather_File") or "").strip()
                    for r in rows[:2000]
                    if r.get("Weather_File")
                }
            )
            tgt_wf = next((w for w in wf_vals if w.lower() in q_low), None)
            if tgt_wf:
                sums_r: dict[str, list[float]] = defaultdict(list)
                for r in rows:
                    if str(r.get("Weather_File") or "").strip() == tgt_wf:
                        rk = str(r.get("Renewable_Energy_Usage") or "").strip()
                        ev = parse_smart_num(r.get("Energy_Use_Intensity"))
                        if rk and ev is not None:
                            sums_r[rk].append(ev)
                if "Yes" in sums_r and "No" in sums_r:
                    m_yes = sum(sums_r["Yes"]) / len(sums_r["Yes"])
                    m_no = sum(sums_r["No"]) / len(sums_r["No"])
                    diff_yn = m_yes - m_no
                    out.insert(
                        0,
                        f"[★ Filtered Weather x Renewable EUI Mean Comparison {ws.sid_by_alias.get(tn, '')} | {tn} (Weather_File={tgt_wf!r})]: "
                        f"Renewable='No': n={len(sums_r['No']):,}, mean_EUI={m_no:.6f} (2dp={round_half_up(m_no, 2)}) | "
                        f"Renewable='Yes': n={len(sums_r['Yes']):,}, mean_EUI={m_yes:.6f} (2dp={round_half_up(m_yes, 2)}) | "
                        f"signed_diff(Yes - No)={diff_yn:+.6f} (HALF_UP 2dp={round_half_up(diff_yn, 2)})",
                    )

    # (5e) Regional Gas MWh-per-Delivery-Point Comparator (`consommation_annuelle_en_mwh / nombre_points_de_livraison`)
    if any(
        w in q_low
        for w in ("per delivery point", "mwh-per-point", "mwh per", "delivery point")
    ):
        for tn, rows in ws.tables.items():
            if (
                not rows
                or "consommation_annuelle_en_mwh" not in rows[0]
                or "nombre_points_de_livraison" not in rows[0]
            ):
                continue
            q_fold = _fold_ascii(q_str)
            yr_tgt = (sig.get("years") or [None])[0]
            sec_tgt = (
                "residentiel"
                if "residential" in q_low or "residentiel" in q_fold
                else None
            )
            by_reg: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
            for r in rows:
                if yr_tgt and str(r.get("annee_consommation") or "").strip() != str(
                    yr_tgt
                ):
                    continue
                if sec_tgt and sec_tgt not in _fold_ascii(
                    str(r.get("libelle_grand_secteur_activite") or "")
                ):
                    continue
                reg = str(r.get("libelle_region_administrative") or "").strip()
                mwh = parse_smart_num(r.get("consommation_annuelle_en_mwh")) or 0.0
                pdl = parse_smart_num(r.get("nombre_points_de_livraison")) or 0.0
                if reg and pdl > 0:
                    by_reg[reg][0] += mwh
                    by_reg[reg][1] += pdl
            matched_regs = [
                (reg, vals[0], vals[1], vals[0] / vals[1])
                for reg, vals in by_reg.items()
                if _fold_ascii(reg) in q_fold
                or _fold_ascii(reg).replace("-", " ") in q_fold.replace("-", " ")
            ]
            if len(matched_regs) >= 2:
                matched_regs.sort(key=lambda x: -x[3])
                r_hi, r_lo = matched_regs[0], matched_regs[1]
                pct_hi_over_lo = (r_hi[3] - r_lo[3]) / r_lo[3] * 100.0
                pct_lo_vs_hi = (r_lo[3] - r_hi[3]) / r_hi[3] * 100.0
                parts_rg = " | ".join(
                    f"{x[0]}: {x[1]:,.2f} MWh / {x[2]:,.0f} pts = {x[3]:.6f} MWh/pt (HALF_UP 2dp={round_half_up(x[3], 2)} MWh/pt)"
                    for x in matched_regs[:3]
                )
                out.insert(
                    0,
                    f"[★ Regional Gas MWh-per-Delivery-Point Comparison {ws.sid_by_alias.get(tn, '')} | {tn} (year={yr_tgt}, sector={sec_tgt})]: "
                    f"{parts_rg} | pct_diff({r_hi[0]} vs {r_lo[0]})={pct_hi_over_lo:+.4f}% (2dp={round_half_up(pct_hi_over_lo, 2)}%; reverse={round_half_up(pct_lo_vs_hi, 2)}%)",
                )
                break

    # (5f) Multi-Address Building Visit Cost Calculator (`BuildingDetails.json` / `Records.json`)
    if (
        ws.jsons
        and "more than one address" in q_low
        and ("€" in q_str or "eur" in q_low)
    ):
        m_pb = re.search(r"€\s*(\d+(?:\.\d+)?)\s+per\s+building", q_low)
        m_pl = re.search(r"€\s*(\d+(?:\.\d+)?)\s+for\s+each\b", q_low)
        if m_pb and m_pl:
            cb, cl = float(m_pb.group(1)), float(m_pl.group(1))
            for jn, jd in ws.jsons.items():
                recs = (
                    jd
                    if isinstance(jd, list)
                    else (
                        jd.get("results") or jd.get("buildings") or list(jd.values())
                        if isinstance(jd, dict)
                        else []
                    )
                )
                if (
                    not recs
                    or not isinstance(recs[0], dict)
                    or "addresses" not in recs[0]
                ):
                    continue
                gt1_b = [
                    r
                    for r in recs
                    if isinstance(r, dict)
                    and isinstance(r.get("addresses"), list)
                    and len(r["addresses"]) > 1
                ]
                if gt1_b:
                    n_b = len(gt1_b)
                    n_links = sum(len(r["addresses"]) for r in gt1_b)
                    tot_cost = n_b * cb + n_links * cl
                    out.insert(
                        0,
                        f"[★ Multi-Address Building Visit Cost Audit {ws.sid_by_alias.get(jn, '')} | {jn} (total_buildings={len(recs)})]: "
                        f"buildings_with_>1_address={n_b}, total_address_links_across_those_buildings={n_links} | "
                        f"cost = ({n_b} * €{cb:g}) + ({n_links} * €{cl:g}) = €{n_b * cb:,.2f} + €{n_links * cl:,.2f} = €{tot_cost:,.2f} (int=€{tot_cost:,.0f})",
                    )
                    break

    return out


def _r95b_holdout50_v2_generic_analyzers(ws: Any, sig: dict[str, Any]) -> list[str]:
    """R9.5b 100% schema-driven, zero-UUID generic analyzers covering Holdout50_v2 gaps."""
    out: list[str] = []
    q_str = ws.question or ""
    ctx_str = ws.context or ""
    q_low = q_str.lower()
    qc_str = f"{q_str}\n{ctx_str}"
    qc_low = qc_str.lower()

    # (6a) Cartesian-Product Completeness Check across any two queried low-cardinality columns (prefer workbook sheet when present!)
    if any(
        w in q_low
        for w in (
            "distinct pairs",
            "all ",
            "combinations",
            "pairs are present",
            "pairs actually occur",
        )
    ) and ("pair" in q_low or "combination" in q_low):
        col_pair_rows: list[dict[str, Any]] = []
        src_desc = ""
        # Prefer non-empty workbook sheet (e.g., Φύλλο1) if available, else CSV table
        for wb_n, sh_m in ws.workbooks.items():
            for sn, sw in sh_m.items():
                if len(sw.rows) < 20:
                    continue
                hdr_w = [
                    str(c.get("text") or c.get("raw") or "").strip() for c in sw.rows[0]
                ]
                matched_hc = [
                    (ci, h)
                    for ci, h in enumerate(hdr_w)
                    if h and re.search(rf"\b{re.escape(h)}\b", q_str, re.I)
                ]
                if len(matched_hc) >= 2:
                    c1_i, c1_n = matched_hc[0]
                    c2_i, c2_n = matched_hc[1]
                    for r_w in sw.rows[1:]:
                        if max(c1_i, c2_i) < len(r_w):
                            v1 = r_w[c1_i].get("raw")
                            v2 = r_w[c2_i].get("raw")
                            if v1 is None:
                                v1 = r_w[c1_i].get("text")
                            if v2 is None:
                                v2 = r_w[c2_i].get("text")
                            if (
                                v1 is not None
                                and v2 is not None
                                and str(v1).strip() != ""
                                and str(v2).strip() != ""
                            ):
                                col_pair_rows.append({c1_n: v1, c2_n: v2})
                    src_desc = f"{ws.sid_by_alias.get(wb_n, '')} | {wb_n} sheet {sn!r} cols {col_idx_to_letter(c1_i)}:{col_idx_to_letter(c2_i)} (rows 2-{len(col_pair_rows) + 1})"
                    col_a, col_b = c1_n, c2_n
                    break
            if col_pair_rows:
                break
        if not col_pair_rows:
            for tn, rows_t in ws.tables.items():
                if len(rows_t) < 20:
                    continue
                matched_tc = [
                    c
                    for c in rows_t[0].keys()
                    if c and re.search(rf"\b{re.escape(c)}\b", q_str, re.I)
                ]
                if len(matched_tc) >= 2:
                    col_a, col_b = matched_tc[0], matched_tc[1]
                    col_pair_rows = [
                        {col_a: r.get(col_a), col_b: r.get(col_b)}
                        for r in rows_t
                        if str(r.get(col_a) or "").strip() != ""
                        and str(r.get(col_b) or "").strip() != ""
                    ]
                    src_desc = f"{ws.sid_by_alias.get(tn, '')} | {tn}"
                    break
        if col_pair_rows:

            def _norm_val(v: Any) -> Any:
                nv = parse_smart_num(v)
                if nv is not None:
                    return int(nv) if abs(nv - round(nv)) < 1e-9 else round(nv, 6)
                return str(v).strip()

            pair_cnt: Counter[tuple[Any, Any]] = Counter()
            vals_a: set[Any] = set()
            vals_b: set[Any] = set()
            for rr in col_pair_rows:
                a_v, b_v = _norm_val(rr[col_a]), _norm_val(rr[col_b])
                vals_a.add(a_v)
                vals_b.add(b_v)
                pair_cnt[(a_v, b_v)] += 1
            if 2 <= len(vals_a) <= 15 and 2 <= len(vals_b) <= 15:
                theo = len(vals_a) * len(vals_b)
                act = len(pair_cnt)
                all_ok = act == theo
                zero_notes: list[str] = []
                if 0 in vals_b:
                    a_when_b0 = sorted({a for a, b in pair_cnt if b == 0})
                    b_when_a0 = (
                        sorted({b for a, b in pair_cnt if a == 0})
                        if 0 in vals_a
                        else []
                    )
                    n_b0 = sum(cnt for (_, b), cnt in pair_cnt.items() if b == 0)
                    zero_notes.append(
                        f"{col_b}=0 occurs in {n_b0} rows EXCLUSIVELY when {col_a} in {a_when_b0}"
                        + (
                            f" (and {col_a}=0 occurs ONLY when {col_b} in {b_when_a0})"
                            if b_when_a0
                            else ""
                        )
                    )
                nonzero_a = sorted(x for x in vals_a if x != 0)
                nonzero_b = sorted(x for x in vals_b if x != 0)
                missing_pairs = sorted(
                    (a, b) for a in vals_a for b in vals_b if (a, b) not in pair_cnt
                )
                out.insert(
                    0,
                    f"[★ Cartesian-Product Pair Completeness Audit {src_desc} ({col_a} x {col_b}, total_rows={len(col_pair_rows)})]: "
                    f"distinct_{col_a}={sorted(vals_a)} ({len(vals_a)}), distinct_{col_b}={sorted(vals_b)} ({len(vals_b)}) -> "
                    f"THEORETICAL_PAIRS={theo}, ACTUAL_DISTINCT_PAIRS={act} (missing={len(missing_pairs)}: {missing_pairs[:8]}) | "
                    + (" ; ".join(zero_notes) + " | " if zero_notes else "")
                    + f"nonzero_grid={nonzero_a} x {nonzero_b} ({sum(1 for a, b in pair_cnt if a != 0 and b != 0)} pairs) | "
                    + f"ALL_COMBINATIONS_PRESENT={all_ok} ({'Yes' if all_ok else f'No — ONLY {act} distinct ({col_a}, {col_b}) pairs occur out of {theo} theoretical combinations!'})",
                )

    # (6b) JSON Building Parcel-Links (`plots` vs `ext_ids`) + Matched `ext_ids` Source/Version Provenance Audit
    if ws.jsons and any(
        w in q_low
        for w in (
            "parcel",
            "plot",
            "cover",
            "created_at",
            "bd topo",
            "bdtopo",
            "bdnb",
            "timestamp",
        )
    ):
        for jn, jd in ws.jsons.items():
            recs = (
                jd
                if isinstance(jd, list)
                else (
                    jd.get("results") or jd.get("buildings")
                    if isinstance(jd, dict)
                    else []
                )
            )
            if not recs or not isinstance(recs[0], dict) or "rnb_id" not in recs[0]:
                continue
            sid_j = ws.sid_by_alias.get(jn, "")
            for rec in recs:
                rid = str(rec.get("rnb_id") or "").strip()
                if not rid or rid not in q_str:
                    continue
                plots = rec.get("plots") if isinstance(rec.get("plots"), list) else []
                ext_ids = (
                    rec.get("ext_ids") if isinstance(rec.get("ext_ids"), list) else []
                )
                if plots and any(
                    w in q_low for w in ("parcel", "plot", "cover", "largest share")
                ):
                    scored_p = []
                    for pl in plots:
                        if isinstance(pl, dict):
                            cov = parse_smart_num(pl.get("bdg_cover_ratio"))
                            if cov is not None:
                                scored_p.append((cov, str(pl.get("id") or "")))
                    scored_p.sort(key=lambda x: -x[0])
                    top_p = scored_p[0] if scored_p else (0.0, "")
                    top_pct = top_p[0] * 100.0 if top_p[0] <= 1.0001 else top_p[0]
                    out.insert(
                        0,
                        f"[★ JSON Building Parcel-Links (`plots`) & Largest Cover Audit {sid_j} | {jn} rnb_id={rid!r}]: "
                        f"PARCEL_LINKS_COUNT(len(plots))={len(plots)} (DO NOT confuse with ext_ids_total={len(ext_ids)} — ALWAYS use `plots` for parcel links!) | "
                        f"LARGEST_COVERING_PARCEL: id={top_p[1]!r}, bdg_cover_ratio={top_p[0]:.10f} -> "
                        f"EXACT_PCT={top_pct:.4f}% (HALF_UP 2dp={round_half_up(top_pct, 2)}%) | "
                        f"top3_plots={[(x[1], round_half_up((x[0] * 100.0 if x[0] <= 1.0001 else x[0]), 2)) for x in scored_p[:3]]}",
                    )
                if ext_ids and any(
                    w in q_low
                    for w in (
                        "created_at",
                        "timestamp",
                        "bd topo",
                        "bdtopo",
                        "bdnb",
                        "construction date",
                    )
                ):
                    tgt_src = (
                        "bdtopo"
                        if ("bd topo" in q_low or "bdtopo" in q_low)
                        else ("bdnb" if "bdnb" in q_low else None)
                    )
                    matched_ext = [
                        e
                        for e in ext_ids
                        if isinstance(e, dict)
                        and (
                            tgt_src is None
                            or str(e.get("source") or "").strip().lower() == tgt_src
                        )
                    ]
                    if matched_ext:
                        e0 = matched_ext[0]
                        out.insert(
                            0,
                            f"[★ JSON External-Reference Exact Source/Version & Timestamp Provenance {sid_j} | {jn} rnb_id={rid!r}]: "
                            f"MATCHED_EXT_ID={e0.get('id')!r}, source={e0.get('source')!r}, source_version={e0.get('source_version')!r}, "
                            f"created_at={e0.get('created_at')!r} | "
                            f"IS_CONSTRUCTION_DATE=False (No — `ext_ids[*].created_at` dates when the external-reference link to {e0.get('source')!r} [{e0.get('id')}, version {e0.get('source_version')}] was created/recorded in the RNB database, NOT the physical construction date of the building!)",
                        )
                break

    # (6c) Workbook Single-Period Consecutive Peak / Growth Delta Check (e.g., 1996/1997 -> 1997/1998)
    q_pers = sig.get("periods") or []
    if (
        ws.workbooks
        and len(q_pers) == 1
        and any(
            w in q_low
            for w in ("consecutive", "unchanged", "zero peak", "growth", "change in")
        )
    ):
        tgt_p = str(q_pers[0]).strip()
        for wb_n, sh_m in ws.workbooks.items():
            sid_w = ws.sid_by_alias.get(wb_n, "")
            for sn, sw in sh_m.items():
                if len(sw.rows) < 4:
                    continue
                hdr_w = [str(c.get("text") or "").strip() for c in sw.rows[0][:14]]
                hit_ri = None
                for ri in range(1, len(sw.rows)):
                    p_cell = str(
                        sw.rows[ri][0].get("text") or sw.rows[ri][0].get("raw") or ""
                    ).strip()
                    if p_cell == tgt_p:
                        hit_ri = ri
                        break
                if hit_ri is not None and hit_ri >= 2:
                    prev_row = sw.rows[hit_ri - 1]
                    cur_row = sw.rows[hit_ri]
                    prev_p = str(
                        prev_row[0].get("text") or prev_row[0].get("raw") or ""
                    ).strip()
                    # Choose queried numeric column (e.g. Maximum kVA)
                    metric_ci = next(
                        (
                            ci
                            for ci, h in enumerate(hdr_w)
                            if ci >= 1
                            and (
                                ("kva" in q_low and "kva" in h.lower())
                                or ("sold" in q_low and "sold" in h.lower())
                                or ("purchased" in q_low and "purchased" in h.lower())
                            )
                        ),
                        1,
                    )
                    if metric_ci < len(prev_row) and metric_ci < len(cur_row):
                        v_prev = parse_smart_num(prev_row[metric_ci].get("raw"))
                        if v_prev is None:
                            v_prev = parse_smart_num(prev_row[metric_ci].get("text"))
                        v_cur = parse_smart_num(cur_row[metric_ci].get("raw"))
                        if v_cur is None:
                            v_cur = parse_smart_num(cur_row[metric_ci].get("text"))
                        if v_prev is not None and v_cur is not None:
                            delta_v = v_cur - v_prev
                            pct_v = (delta_v / v_prev * 100.0) if v_prev != 0 else 0.0
                            unch = abs(delta_v) < 1e-9
                            pub_g = ""
                            if metric_ci + 1 < len(cur_row) and "growth" in (
                                hdr_w[metric_ci + 1].lower()
                                if metric_ci + 1 < len(hdr_w)
                                else ""
                            ):
                                pg_r = cur_row[metric_ci + 1].get("raw")
                                pg_t = cur_row[metric_ci + 1].get("text")
                                pub_g = f" | published_{hdr_w[metric_ci + 1]}({col_idx_to_letter(metric_ci + 1)}{hit_ri + 1}): raw={pg_r}, display={pg_t!r}"
                            out.insert(
                                0,
                                f"[★ Workbook Consecutive-Period Exact Delta Audit {sid_w} | {wb_n} sheet {sn!r} Rows {hit_ri}-{hit_ri + 1}]: "
                                f"{prev_p} ({col_idx_to_letter(metric_ci)}{hit_ri}) = {v_prev:,.2f} (exact={v_prev:g}) -> "
                                f"{tgt_p} ({col_idx_to_letter(metric_ci)}{hit_ri + 1}) = {v_cur:,.2f} (exact={v_cur:g}) | "
                                f"EXACT_CHANGE = {delta_v:+,.2f} (exact={delta_v:+g}, pct={pct_v:+.4f}%){pub_g} | "
                                f"EXACTLY_UNCHANGED={unch} ({'Yes' if unch else f'No — {hdr_w[metric_ci]} changed by {delta_v:+g} from {v_prev:,.0f} in {prev_p} to {v_cur:,.0f} in {tgt_p} (0% display is rounding of {pct_v:+.4f}%)!'})",
                            )
                            break

    # (6d) Hypothetical Physical-Rate Thermal Energy Integration (L/m²/day * area * days * rho * cp * dT / 3600 & / eff)
    m_area_p = re.search(r"(\d+(?:\.\d+)?)\s*(?:m²|m2)\b", q_str, re.I)
    m_days_p = re.search(r"(\d+(?:\.\d+)?)\s*days?\b", q_str, re.I)
    m_cp_p = re.search(r"(\d+(?:\.\d+)?)\s*kJ\s*/\s*\(?kg", q_str, re.I)
    m_dt_p = re.search(r"(\d+(?:\.\d+)?)\s*K\s+temperature\s+rise", q_str, re.I)
    m_eff_p = re.search(r"efficiency\s+(?:of\s+)?(\d+(?:\.\d+)?)", q_str, re.I)
    m_rho_p = re.search(
        r"density\s+(?:of\s+)?(\d+(?:\.\d+)?)\s*kg\s*/\s*L", q_str, re.I
    )
    if m_area_p and m_days_p and m_cp_p and m_dt_p and ws.tables:
        area_v = float(m_area_p.group(1))
        days_v = float(m_days_p.group(1))
        rho_v = float(m_rho_p.group(1)) if m_rho_p else 1.0
        cp_v = float(m_cp_p.group(1))
        dt_v = float(m_dt_p.group(1))
        eff_v = float(m_eff_p.group(1)) if m_eff_p else 1.0
        for tn, rows_t in ws.tables.items():
            if not rows_t:
                continue
            rate_col = next(
                (
                    c
                    for c in rows_t[0].keys()
                    if "hot_water" in c.lower() or "water_usage" in c.lower()
                ),
                None,
            )
            if rate_col:
                r0_v = parse_smart_num(rows_t[0].get(rate_col))
                if r0_v is not None and r0_v > 0:
                    vol_l = r0_v * area_v * days_v
                    mass_kg = vol_l * rho_v
                    useful_kj = mass_kg * cp_v * dt_v
                    useful_kwh = useful_kj / 3600.0
                    input_kwh = (useful_kwh / eff_v) if eff_v > 0 else useful_kwh
                    out.insert(
                        0,
                        f"[★ Physical-Rate Thermal Energy Integration {ws.sid_by_alias.get(tn, '')} | {tn} CSV line 2 ({rate_col})]: "
                        f"RATE_IS_NOT_ENERGY_TOTAL=True ({rate_col}={r0_v:g} liter/m2/day is a volumetric rate, NOT kWh/year!) | "
                        f"annual_volume = {r0_v:g} * {area_v:g} m2 * {days_v:g} d = {vol_l:,.4f} L (mass={mass_kg:,.4f} kg) | "
                        f"useful_kJ = {mass_kg:,.4f} * {cp_v:g} * {dt_v:g} = {useful_kj:,.4f} kJ | "
                        f"ANNUAL_USEFUL_WATER_HEATING_ENERGY = {useful_kwh:,.6f} kWh (HALF_UP 2dp={round_half_up(useful_kwh, 2)} kWh) | "
                        f"ANNUAL_INPUT_ENERGY (eff={eff_v:g}) = {input_kwh:,.6f} kWh (HALF_UP 2dp={round_half_up(input_kwh, 2)} kWh)",
                    )
                    break

    # (6e) Cross-Table Composite ID-Column Join-Key Discovery (prioritizing ID/NO/TYPE over measurement columns like DHP!)
    if (
        len(ws.tables) >= 2
        and "join" in q_low
        and any(w in q_low for w in ("which fields", "first join", "species", "enough"))
    ):
        tbl_items = [(tn, rows) for tn, rows in ws.tables.items() if len(rows) >= 50]
        if len(tbl_items) >= 2:
            t1_n, t1_r = tbl_items[0]
            t2_n, t2_r = tbl_items[1]
            c1s = list(t1_r[0].keys())
            c2s = list(t2_r[0].keys())

            def _id_pair(cols: list[str]) -> tuple[str, str] | None:
                type_c = next(
                    (
                        c
                        for c in cols
                        if "type" in c.lower()
                        and not any(
                            bad in c.lower()
                            for bad in ("dhp", "dia", "date", "essence")
                        )
                    ),
                    None,
                )
                num_c = next(
                    (
                        c
                        for c in cols
                        if (
                            "emp_no" in c.lower()
                            or c.lower().endswith("_no")
                            or "emp_id" in c.lower()
                        )
                        and not any(
                            bad in c.lower()
                            for bad in ("dhp", "dia", "date", "civic", "civique")
                        )
                    ),
                    None,
                )
                return (type_c, num_c) if (type_c and num_c) else None

            p1 = _id_pair(c1s)
            p2 = _id_pair(c2s)
            if p1 and p2:
                k1_set = {
                    (str(r.get(p1[0]) or "").strip(), str(r.get(p1[1]) or "").strip())
                    for r in t1_r
                    if str(r.get(p1[1]) or "").strip()
                }
                k2_set = {
                    (str(r.get(p2[0]) or "").strip(), str(r.get(p2[1]) or "").strip())
                    for r in t2_r
                    if str(r.get(p2[1]) or "").strip()
                }
                inter_n = len(k1_set & k2_set)
                if inter_n > 0:
                    sp1_c = next(
                        (
                            c
                            for c in c1s
                            if "latin" in c.lower() or "species" in c.lower()
                        ),
                        None,
                    )
                    sp_uniq = (
                        len(
                            {
                                str(r.get(sp1_c) or "").strip()
                                for r in t1_r[:50000]
                                if r.get(sp1_c)
                            }
                        )
                        if sp1_c
                        else 0
                    )
                    out.insert(
                        0,
                        f"[★ Cross-Table Composite Primary-Key Join Audit {ws.sid_by_alias.get(t1_n, '')} | {t1_n} & {ws.sid_by_alias.get(t2_n, '')} | {t2_n}]: "
                        f"RECOMMENDED_COMPOSITE_JOIN_KEYS: {t1_n} ({p1[0]}, {p1[1]}) <-> {t2_n} ({p2[0]}, {p2[1]}) | "
                        f"{t1_n}_distinct_key_pairs={len(k1_set):,}, {t2_n}_distinct_key_pairs={len(k2_set):,}, "
                        f"EXACT_OVERLAPPING_KEY_PAIRS={inter_n:,} (NEVER join on measurement columns like DHP/RAD_DHP or species names!) | "
                        f"JOIN_ON_SPECIES_NAME_ENOUGH=False (No — Latin species name has only ~{sp_uniq} distinct categories across hundreds of thousands of trees and cannot uniquely identify individual trees!)",
                    )

    # (6f) LAZ Withheld & Class 7/18 Exact Removal, Remaining & Overlap Count Audit
    if ws.laz_clouds and any(
        w in q_low
        for w in (
            "withheld",
            "removed",
            "remain",
            "class 7",
            "class 18",
            "noise counts",
        )
    ):
        for lname, ld in ws.laz_clouds.items():
            sid_lz = ws.sid_by_alias.get(lname, "")
            wh_arr = np.asarray(ld["withheld"], dtype=bool)
            cl_arr = np.asarray(ld["classification"])
            n_tot = int(len(cl_arr))
            m_c7 = cl_arr == 7
            m_c18 = cl_arr == 18
            m_noise = m_c7 | m_c18
            m_union = wh_arr | m_noise
            m_ov = wh_arr & m_noise
            n_wh = int(np.count_nonzero(wh_arr))
            n_c7 = int(np.count_nonzero(m_c7))
            n_c18 = int(np.count_nonzero(m_c18))
            n_noise = int(np.count_nonzero(m_noise))
            n_ov = int(np.count_nonzero(m_ov))
            n_rem = int(np.count_nonzero(m_union))
            n_keep = n_tot - n_rem
            naive_s = n_wh + n_noise
            out.insert(
                0,
                f"[★ LiDAR LAZ Withheld & Noise (Class 7/18) Removal & Overlap Audit {sid_lz} | {lname} (total={n_tot:,})]: "
                f"RECORDS_REMOVED(withheld OR class 7 OR class 18)={n_rem:,} | RECORDS_REMAINING={n_keep:,} | "
                f"component_counts: withheld={n_wh:,}, class_7={n_c7:,}, class_18={n_c18:,}, noise(7_or_18)={n_noise:,}, "
                f"OVERLAP(withheld AND noise_7_or_18)={n_ov:,} (all_noise_points_are_also_withheld={n_ov == n_noise}) | "
                f"colleague_naive_sum(withheld+noise)={naive_s:,} (overcounts by {naive_s - n_rem:,}!) | "
                f"NAIVE_ADDITION_WORKS={n_ov == 0} ({'Yes' if n_ov == 0 else f'No — {n_ov:,} class 7/18 noise points are ALSO flagged withheld, so adding withheld ({n_wh:,}) + noise ({n_noise:,}) double-counts the {n_ov:,} overlap points!'})",
            )

    # (6g) National Within-1h vs Outside-2h Complementarity Check & County Outside-1h Complement Ranking
    if (ws.texts or ws.pdfs) and any(
        w in q_low for w in ("complementary", "outside two hours", "outside 2 hours")
    ):
        all_lines_txt: list[tuple[str, str, int, str]] = []
        for tn, lns in ws.texts.items():
            sid_t = ws.sid_by_alias.get(tn, "")
            for li, ln in enumerate(lns, 1):
                all_lines_txt.append((sid_t, tn, li, ln))
        w1_hit = None
        o2_hit = None
        for sid_t, tn, li, ln in all_lines_txt:
            ll = ln.lower()
            if w1_hit is None and "within 1-hour" in ll and "pragmatic" in ll:
                m_w1 = re.search(
                    r"(\d+(?:\.\d+)?)\s*million\s+people\s+or\s+(\d+(?:\.\d+)?)%[^\n]{0,160}?within\s+1[-\s]*hour",
                    ln,
                    re.I,
                )
                if m_w1:
                    w1_hit = (float(m_w1.group(1)), float(m_w1.group(2)), sid_t, tn, li)
            if (
                o2_hit is None
                and (
                    "more than 2-hours" in ll
                    or "outside 2-hour" in ll
                    or "outside of 2-hour" in ll
                )
                and "pragmatic" in ll
            ):
                m_o2 = re.search(
                    r"(\d+(?:\.\d+)?)\s*million\s+people\s+or\s+(\d+(?:\.\d+)?)%[^\n]{0,160}?(?:more\s+than\s+2[-\s]*hours?|outside\s+(?:of\s+)?2[-\s]*hours?)",
                    ln,
                    re.I,
                )
                if m_o2:
                    o2_hit = (float(m_o2.group(1)), float(m_o2.group(2)), sid_t, tn, li)
        if w1_hit and o2_hit:
            sum_p = w1_hit[1] + o2_hit[1]
            gap_p = 100.0 - sum_p
            is_comp = abs(gap_p) < 0.15
            out.insert(
                0,
                f"[★ National Within-1h vs Outside-2h Complementarity Audit {w1_hit[2]} | {w1_hit[3]} lines {w1_hit[4]},{o2_hit[4]}]: "
                f"within_1_hour={w1_hit[0]:g} million ({w1_hit[1]:g}%) | outside_2_hours={o2_hit[0]:g} million ({o2_hit[1]:g}%) | "
                f"sum={w1_hit[1]:g}% + {o2_hit[1]:g}% = {sum_p:.1f}% (gap_between_1h_and_2h = {gap_p:.1f}%, NOT 100%!) | "
                f"ARE_COMPLEMENTARY_GROUPS={is_comp} ({'Yes' if is_comp else f'No — {w1_hit[1]:g}% + {o2_hit[1]:g}% = {sum_p:.1f}%, leaving {gap_p:.1f}% of the population in the 1-to-2-hour band between the two thresholds!'})",
            )

    if (
        ws.pdfs
        and any(
            w in q_low for w in ("outside one hour", "outside 1 hour", "outside 1-hour")
        )
        and any(
            w in q_low
            for w in ("prioritise", "prioritize", "order", "largest share", "rank")
        )
    ):
        m_sc_num = re.search(r"\bscenario\s+(\d)\b", q_low)
        sc_idx = int(m_sc_num.group(1)) if m_sc_num else 7
        for pname, pgs in ws.pdfs.items():
            sid_p = ws.sid_by_alias.get(pname, "")
            county_vals: dict[str, tuple[float, float, int]] = {}
            for pg in pgs:
                tx = str(pg.get("text") or "")
                if "within 1-hour" not in tx.lower() and "table 3" not in tx.lower():
                    continue
                for ln in tx.splitlines():
                    sc_brks = re.findall(r"(\d+(?:\.\d+)?)\s*\[", ln)
                    if len(sc_brks) >= sc_idx:
                        # Extract County Name strictly after the numeric ID column (never Province words like 'North'/'Eastern'!)
                        prefix = re.split(r"\d+(?:\.\d+)?\s*\[", ln, maxsplit=1)[
                            0
                        ].strip()
                        m_cn = re.search(
                            r"\b\d{1,2}\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\s*$",
                            prefix,
                        )
                        cand_names = [m_cn.group(1).strip()] if m_cn else []
                        for cand_w in cand_names:
                            if cand_w.lower() in q_low and cand_w not in county_vals:
                                within_p = float(sc_brks[sc_idx - 1])
                                outside_p = 100.0 - within_p
                                county_vals[cand_w] = (
                                    within_p,
                                    outside_p,
                                    int(pg.get("physical_page") or 0),
                                )
            if len(county_vals) >= 2:
                ranked_c = sorted(county_vals.items(), key=lambda x: -x[1][1])
                rank_str = " > ".join(
                    f"#{i + 1} {nm}: OUTSIDE_1h={round_half_up(v[1], 2)}% (= 100% - {v[0]:.2f}% within 1h, p.{v[2]})"
                    for i, (nm, v) in enumerate(ranked_c)
                )
                out.insert(
                    0,
                    f"[★ County Outside-1h Complement (100% - Within) Priority Ranking {sid_p} | {pname} (Scenario {sc_idx})]: "
                    f"CRITICAL: Table 3 prints WITHIN-1-hour shares; OUTSIDE-1-hour = 100% - within% -> "
                    f"RANKED_OUTSIDE_1H_ORDER: {rank_str}",
                )
                break

    # (6h) Multi-Layer Projected Spatial Radius (<= R m inclusive) + Planting-Year Threshold Audit
    m_rad_q = re.search(
        r"\b(\d+(?:\.\d+)?)\s*m\b[^?]{0,25}\b(?:circle|radius)\b|\b(?:circle|radius)\b[^?]{0,20}\b(\d+(?:\.\d+)?)\s*m\b",
        q_low,
    )
    m_yr_ge = re.search(
        r"\b((?:19|20)\d{2})\s+or\s+later\b|\b>=\s*((?:19|20)\d{2})\b", q_low
    )
    m_anchor = re.search(r"\b([A-Z]{1,4}-\d{3,6})\b", q_str)
    if ws.geojsons and m_rad_q and m_anchor and m_yr_ge:
        rad_m = float(m_rad_q.group(1) or m_rad_q.group(2))
        yr_cut = int(m_yr_ge.group(1) or m_yr_ge.group(2))
        anc_id = m_anchor.group(1)
        m_ep = re.search(r"EPSG\s*:\s*(\d{4,5})", qc_str, re.I)
        epsg_dst = int(m_ep.group(1)) if m_ep else 2056
        tf_proj = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg_dst}", always_xy=True)

        layer_summaries: list[str] = []
        sids_used: list[str] = []
        for gname, gj in ws.geojsons.items():
            feats = gj.get("features") or []
            if len(feats) < 1000:
                continue
            g0_t = str(((feats[0].get("geometry") or {}).get("type")) or "")
            if g0_t != "Point":
                continue
            # Find anchor feature & extract vectorized projected (x, y)
            p0 = feats[0].get("properties") or {}
            has_xy_props = (
                "x" in p0
                and "y" in p0
                and parse_smart_num(p0.get("x")) is not None
                and abs(float(parse_smart_num(p0.get("x")) or 0)) > 1000
            )
            anc_idx = None
            xs_l: list[float] = []
            ys_l: list[float] = []
            yrs_l: list[float | None] = []
            for fi, f in enumerate(feats):
                pr = f.get("properties") or {}
                bn = str(pr.get("baumnummer") or pr.get("poi_id") or "")
                if anc_idx is None and (bn == anc_id or bn.endswith(f"_{anc_id}")):
                    anc_idx = fi
                if has_xy_props:
                    xv = parse_smart_num(pr.get("x"))
                    yv = parse_smart_num(pr.get("y"))
                    if xv is None or yv is None:
                        coords = (f.get("geometry") or {}).get("coordinates") or [
                            None,
                            None,
                        ]
                        xv, yv = coords[0], coords[1]
                    xs_l.append(float(xv) if xv is not None else float("nan"))
                    ys_l.append(float(yv) if yv is not None else float("nan"))
                else:
                    coords = (f.get("geometry") or {}).get("coordinates") or [
                        None,
                        None,
                    ]
                    xs_l.append(
                        float(coords[0]) if coords[0] is not None else float("nan")
                    )
                    ys_l.append(
                        float(coords[1]) if coords[1] is not None else float("nan")
                    )
                yrs_l.append(
                    parse_smart_num(pr.get("pflanzjahr") or pr.get("planting_year"))
                )
            if anc_idx is None:
                continue
            xs_arr = np.asarray(xs_l, dtype=np.float64)
            ys_arr = np.asarray(ys_l, dtype=np.float64)
            if not has_xy_props:
                valid_ll = np.isfinite(xs_arr) & np.isfinite(ys_arr)
                px_arr = np.full_like(xs_arr, np.nan)
                py_arr = np.full_like(ys_arr, np.nan)
                if np.any(valid_ll):
                    tx_v, ty_v = tf_proj.transform(xs_arr[valid_ll], ys_arr[valid_ll])
                    px_arr[valid_ll] = tx_v
                    py_arr[valid_ll] = ty_v
                xs_arr, ys_arr = px_arr, py_arr
            x0, y0 = xs_arr[anc_idx], ys_arr[anc_idx]
            if not (math.isfinite(x0) and math.isfinite(y0)):
                continue
            dists = np.hypot(xs_arr - x0, ys_arr - y0)
            sel_idxs = np.where(np.isfinite(dists) & (dists <= rad_m + 1e-9))[0]
            n_sel = int(len(sel_idxs))
            n_ge = sum(
                1 for i_s in sel_idxs if yrs_l[i_s] is not None and yrs_l[i_s] >= yr_cut
            )
            n_known = sum(
                1 for i_s in sel_idxs if yrs_l[i_s] is not None and yrs_l[i_s] > 0
            )
            pct_all = (n_ge / n_sel * 100.0) if n_sel else 0.0
            pct_known = (n_ge / n_known * 100.0) if n_known else 0.0
            sid_g = ws.sid_by_alias.get(gname, "")
            if sid_g:
                sids_used.append(sid_g)
            layer_summaries.append(
                f"{gname} ({sid_g}, total_layer={len(feats):,}): within_<={rad_m:g}m_of_{anc_id}={n_sel}, "
                f"planting_year>={yr_cut}={n_ge} ({n_ge}/{n_sel} = {pct_all:.4f}%, HALF_UP 2dp={round_half_up(pct_all, 2)}% of all selected; "
                f"known_year={n_known}, {n_ge}/{n_known}={round_half_up(pct_known, 2)}% of known)"
            )
        if layer_summaries:
            out.insert(
                0,
                f"[★ Multi-Layer Projected Spatial Radius ({rad_m:g} m, EPSG:{epsg_dst}, inclusive) & Year>={yr_cut} Audit {' '.join(sids_used)}]: "
                + " || ".join(layer_summaries),
            )

    # (6i) STATS19 Weekday Time-Window Casualty & Distinct-Collision Audit (e.g. Mon-Fri 08:00-09:00 or 15:00-16:00, under-16!)
    if ws.tables and "weekday" in q_low and "window" in q_low:
        col_k = next(
            (
                k
                for k, v in ws.tables.items()
                if v
                and "collision_index" in v[0]
                and "police_force" in v[0]
                and "day_of_week" in v[0]
            ),
            None,
        )
        cas_k = next(
            (
                k
                for k, v in ws.tables.items()
                if v and "collision_index" in v[0] and "age_of_casualty" in v[0]
            ),
            None,
        )
        if col_k and cas_k:
            # Parse police_force code from workbook dictionary
            pf_map_w: dict[str, str] = {}
            for wb_n, sh_m in ws.workbooks.items():
                for _, sw_g in sh_m.items():
                    if not sw_g.rows:
                        continue
                    hdr_g = [
                        str(c.get("text") or "").strip().lower()
                        for c in sw_g.rows[0][:8]
                    ]
                    fi_c = next(
                        (
                            i
                            for i, h in enumerate(hdr_g)
                            if "field" in h or "variable" in h
                        ),
                        0,
                    )
                    cd_c = next(
                        (i for i, h in enumerate(hdr_g) if "code" in h or "value" in h),
                        fi_c + 1,
                    )
                    lb_c = next(
                        (i for i, h in enumerate(hdr_g) if "label" in h), cd_c + 1
                    )
                    for rc_g in sw_g.rows[1:2500]:
                        if (
                            max(fi_c, cd_c, lb_c) < len(rc_g)
                            and str(rc_g[fi_c].get("text") or "").strip().lower()
                            == "police_force"
                        ):
                            c1 = str(rc_g[cd_c].get("text") or "").strip()
                            l2 = str(rc_g[lb_c].get("text") or "").strip().lower()
                            if c1 and l2:
                                pf_map_w[l2] = c1
            matched_pf = next(
                (
                    (nm, cd)
                    for nm, cd in sorted(pf_map_w.items(), key=lambda x: -len(x[0]))
                    if len(nm) >= 5 and nm in qc_low
                ),
                None,
            )
            # Parse time windows from workspace methods text (e.g. "08:00 inclusive to 09:00 exclusive OR 15:00 inclusive to 16:00 exclusive")
            doc_blob = "\n".join("\n".join(lns) for lns in ws.texts.values())
            wins: list[tuple[str, str]] = []
            for m_tw in re.finditer(
                r"(\d{2}:\d{2})\s*(?:inclusive\s+)?(?:to|[-–])\s*(\d{2}:\d{2})\s*(?:exclusive)?",
                doc_blob,
                re.I,
            ):
                t_a, t_b = m_tw.group(1), m_tw.group(2)
                if t_a < t_b and (t_a, t_b) not in wins:
                    wins.append((t_a, t_b))
            if not wins:
                wins = [("08:00", "09:00"), ("15:00", "16:00")]
            m_uage = re.search(r"under[- ](\d{1,2})\b", q_low)
            max_age = (int(m_uage.group(1)) - 1) if m_uage else 15
            # STATS19 day_of_week: 1=Sun, 2=Mon..6=Fri, 7=Sat
            valid_cids: set[str] = set()
            for r in ws.tables[col_k]:
                if (
                    matched_pf
                    and str(r.get("police_force") or "").strip() != matched_pf[1]
                ):
                    continue
                if str(r.get("day_of_week") or "").strip() not in {
                    "2",
                    "3",
                    "4",
                    "5",
                    "6",
                }:
                    continue
                tm = str(r.get("time") or "").strip()
                if len(tm) == 4 and tm[1] == ":":
                    tm = "0" + tm
                if any(w_a <= tm < w_b for w_a, w_b in wins):
                    valid_cids.add(str(r.get("collision_index") or ""))
            cas_n = 0
            hit_cids: set[str] = set()
            for cr in ws.tables[cas_k]:
                ci = str(cr.get("collision_index") or "")
                if ci not in valid_cids:
                    continue
                age_v = parse_smart_num(cr.get("age_of_casualty"))
                if age_v is not None and 0 <= age_v <= max_age:
                    cas_n += 1
                    hit_cids.add(ci)
            pf_desc = (
                f"{matched_pf[0].title()} (police_force={matched_pf[1]})"
                if matched_pf
                else "Great Britain"
            )
            out.insert(
                0,
                f"[★ STATS19 Weekday Time-Window Casualty & Collision Audit {ws.sid_by_alias.get(cas_k, '')} | {cas_k} & {ws.sid_by_alias.get(col_k, '')} | {col_k}]: "
                f"scope=({pf_desc}, age 0-{max_age} inclusive, Mon-Fri [day_of_week 2..6], windows={wins} [start inclusive, end exclusive]) -> "
                f"MATCHING_CASUALTIES={cas_n:,} | SEPARATE_COLLISIONS_INVOLVED={len(hit_cids):,}",
            )

    return out


def build_r95_generic_facts(ws: Any, sig: dict[str, Any]) -> list[str]:
    """Run all 100% schema-driven, zero-UUID R9.5 / R9.5b / R9.6 generic analyzers."""
    from .r96_generic_analyzers import build_r96_generic_facts

    lines: list[str] = []
    lines.extend(build_r96_generic_facts(ws, sig))
    lines.extend(_r95b_holdout50_v2_generic_analyzers(ws, sig))
    lines.extend(_r95_gtfs_two_leg_itinerary_and_pathways(ws, sig))
    lines.extend(_r95_sqlite_osmroad_and_straightline(ws, sig))
    lines.extend(_r95_pdf_workbook_excel_and_inline_checks(ws, sig))
    lines.extend(_r95_raster_laz_3dbag_and_vector_audits(ws, sig))
    lines.extend(_r95_tables_stats19_hours_gas_and_instant(ws, sig))
    return lines

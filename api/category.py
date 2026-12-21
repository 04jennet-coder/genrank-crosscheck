"""Vercel Python function: GET /api/category?key=<category-key>&w=<week_start>

Calls four GenRank.com API v2 routes (rankings, matrix, history, citations)
with the server-side GENRANK_API_KEY environment variable, derives the
cross-check verdict (V / C / S / T) and returns one compact JSON payload.

The key never reaches the browser. Responses are cached on the Vercel CDN per
category and per week (`w`), so a category is fetched from GenRank.com at most
once a week. Responses are: `Cache-Control: public, s-maxage=604800,
stale-while-revalidate=86400`.

The same `build_payload()` function is reused by scripts/build_snapshot.py to
write the weekly static snapshot under data/featured/.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler

API_BASE = "https://www.genrank.com/api/v2"
API_VERSION = "v2.11.1"
SOURCE_NAME = "GenRank.com"
SOURCE_URL = "https://www.genrank.com/ko-kr/c/{key}"
CACHE_CONTROL = "public, s-maxage=604800, stale-while-revalidate=86400"
CACHE_CONTROL_PARTIAL = "public, s-maxage=900, stale-while-revalidate=300"
SCHEMA_VERSION = 1

KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
KST = timezone(timedelta(hours=9))

# 7.0 does not break comparison with 4.x-6.x (GenRank API changelog 2.9.4).
# A later major (8.x and up) would again be a break.
COMPARABLE_MAJORS = {4, 5, 6, 7}

GRADE_LABELS = {
    "unanimous": "만장일치",
    "strong": "강한 합의",
    "majority": "다수파 1위",
    "close_leaders": "높은 근접도",
    "split": "표심 분열",
    "divided": "의견 대립",
    "pending": "판정 보류",
}


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #

def iso_week_label(week_start: str | None) -> str:
    """Turn a GenRank week_start (Sunday, KST) into its ISO week label.

    GenRank week 2026-12-20 covers Mon 2026-12-21 - Sun 2026-12-27, i.e. ISO
    week 2026-52, which is how the site names its weekly editions.
    """
    if not week_start or not re.match(r"^\d{4}-\d{2}-\d{2}$", week_start):
        return ""
    try:
        sunday = date.fromisoformat(week_start)
    except ValueError:
        return ""
    monday = sunday + timedelta(days=1)
    iso = monday.isocalendar()
    return "%d-%02d주" % (iso[0], iso[1])


def major_of(version: str | None) -> int | None:
    if not version:
        return None
    m = re.match(r"^(\d+)", str(version))
    return int(m.group(1)) if m else None


def comparable(version_a: str | None, version_b: str | None) -> bool:
    """Whether two methodology versions can be read on one line."""
    a, b = major_of(version_a), major_of(version_b)
    if a is None or b is None:
        return False
    if a == b:
        return True
    return a in COMPARABLE_MAJORS and b in COMPARABLE_MAJORS


def _safe_float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _round3(value):
    return None if value is None else round(float(value), 3)


# --------------------------------------------------------------------------- #
# Verdict
# --------------------------------------------------------------------------- #

def compute_verdict(rankings: list, matrix: dict | None, history: dict | None) -> dict:
    """Derive the cross-check verdict from raw API data.

    Definitions (this app's own composite reading; NOT a GenRank.com score):

    * V  "1위 지목률"  - weighted share of surfaces whose most-mentioned brand
                        in the 4-week matrix is the overall #1. A tie for the
                        top spot splits the vote (1 / number of tied brands).
    * C  "근접 합의도" - weighted average of (leader mentions / surface top
                        mentions). 1.0 means the leader is the top brand on
                        every surface; 0.7 means it sits at about 70% of each
                        surface's top count.
    * S  "언급 확산도" - share of scored surfaces where the leader appears in
                        at least half of that surface's answers.
    * T  "4주 수성력"  - among the last up to 4 comparable kept weeks, the
                        share of weeks in which the leader held rank 1.

    Grades combine V and C (see `grade_for`). When matrix or rankings are
    missing the verdict is `pending` (판정 보류) instead of a zero score.
    """
    out = {
        "leader": None,
        "code": "pending",
        "label": GRADE_LABELS["pending"],
        "headline": "",
        "summary": "",
        "close_call": False,
        "V": None,
        "C": None,
        "S": None,
        "T": None,
        "V_pct": None,
        "V_unweighted": None,
        "V_unweighted_pct": None,
        "C_pct": None,
        "S_pct": None,
        "T_pct": None,
        "surface_count": 0,
        "valid_surface_count": 0,
        "top_surface_count": 0,
        "top_surface_weight_pct": 0.0,
        "per_surface": [],
        "weeks_used": 0,
        "leader_rank_history": [],
        "rank_gap": None,
        "momentum": None,
        "notes": [],
        "reason": None,
    }

    if not rankings:
        out["reason"] = "no_rankings"
        out["headline"] = "이 카테고리의 순위 데이터를 찾지 못했어요"
        out["summary"] = "GenRank.com에 아직 이 카테고리의 주간 순위가 없습니다."
        return out

    leader = rankings[0]
    out["leader"] = {
        "id": leader.get("id"),
        "slug": leader.get("slug"),
        "name": leader.get("name"),
        "rank": leader.get("rank", 1),
        "score": leader.get("score"),
        "previous_rank": leader.get("previous_rank"),
        "delta": (leader.get("previous_rank") - leader.get("rank", 1))
        if leader.get("previous_rank") is not None else None,
    }

    # ---- 1위 격차 (rank gap, from GenRank.com raw scores) ------------------ #
    # gap_pct = (score[1st] - score[2nd]) / score[1st] * 100, within the same
    # category and week only (scores are not comparable across categories).
    if len(rankings) >= 2 and (_safe_float(leader.get("score"), 0.0) or 0.0) > 0:
        s1 = _safe_float(leader.get("score"), 0.0)
        s2 = _safe_float(rankings[1].get("score"), 0.0)
        out["rank_gap"] = {
            "leader_score": round(s1, 4),
            "runner_up": rankings[1].get("name"),
            "runner_up_score": round(s2, 4),
            "gap_pct": round(100.0 * (s1 - s2) / s1, 1),
        }

    # momentum defaults (no history yet)
    out["momentum"] = {
        "previous_rank": leader.get("previous_rank"),
        "delta": out["leader"]["delta"],
        "rank_4w_ago": None,
        "change_4w": None,
        "streak_at_1": None,
        "reversed_4w": False,
        "weeks": [],
    }

    # ---- T: 4-week hold (independent of matrix) --------------------------- #
    hist_weeks = []
    if history:
        raw_weeks = history.get("weeks") or []
        raw_weeks = sorted(raw_weeks, key=lambda w: w.get("week_start") or "")
        latest_major = raw_weeks[-1].get("methodology_version") if raw_weeks else None
        chain = []
        for w in reversed(raw_weeks):
            if latest_major and not comparable(w.get("methodology_version"), latest_major):
                break
            chain.append(w)
        if len(chain) < len(raw_weeks):
            out["notes"].append("방법론 메이저 변경으로 비교가 끊기는 이전 주는 수성력 계산에서 제외했습니다")
        hist_weeks = list(reversed(chain))[-4:]

        leader_id = leader.get("id")
        leader_name = leader.get("name")
        entity_id = None
        for ent in history.get("entities") or []:
            if ent.get("id") == leader_id or ent.get("name") == leader_name:
                entity_id = ent.get("id")
                break
        points_by_week = {}
        for p in history.get("points") or []:
            if entity_id is not None and p.get("entity_id") != entity_id:
                continue
            points_by_week.setdefault(p.get("week_start"), p.get("rank"))
        ranks = []
        for w in hist_weeks:
            wk = w.get("week_start")
            ranks.append({"week_start": wk, "rank": points_by_week.get(wk)})
        out["leader_rank_history"] = ranks
        out["weeks_used"] = len(hist_weeks)
        if hist_weeks:
            held = sum(1 for r in ranks if r["rank"] == 1)
            out["T"] = _round3(held / len(hist_weeks))
            out["T_pct"] = round(100.0 * held / len(hist_weeks))
            out["notes"].append(
                "4주 수성력 T: 비교 가능한 최근 %d주 중 %d주를 1위로 지킴" % (len(hist_weeks), held)
            )
        # (weeks beyond the last 4 are simply not used for T)

        # ---- 주간 순위 모멘텀 (momentum / reversal) ----------------------- #
        seq = [r["rank"] for r in ranks]
        known = [r for r in seq if r is not None]
        last_rank = seq[-1] if seq else None
        streak = 0
        for rk in reversed(seq):
            if rk == 1:
                streak += 1
            else:
                break
        prior_known = [r for r in seq[:-1] if r is not None]
        rank_before_streak = seq[-streak - 1] if (seq and streak and len(seq) > streak) else None
        reversed_4w = bool(last_rank == 1 and rank_before_streak not in (None, 1))
        first_rank = next((r for r in seq if r is not None), None)
        out["momentum"] = {
            "previous_rank": leader.get("previous_rank"),
            "delta": out["leader"]["delta"],
            "rank_4w_ago": first_rank,
            "change_4w": (first_rank - 1) if (first_rank is not None and last_rank == 1) else None,
            "streak_at_1": streak if seq else None,
            "rank_before_streak": rank_before_streak,
            "reversed_4w": reversed_4w,
            "weeks": ranks,
        }

    # ---- matrix-based components (V, C, S) -------------------------------- #
    if not matrix or not (matrix.get("surfaces") or []) or not (matrix.get("rows") or []):
        out["reason"] = "no_matrix"
        out["headline"] = "AI별 비교 데이터가 아직 없어 판정을 보류합니다"
        out["summary"] = (
            "%s의 이번 주 1위는 %s이지만, 6개 AI의 언급 표본이 아직 쌓이지 않아 이번 주는 순위만 보여드립니다."
            % (out["leader"]["name"], out["leader"]["name"])
        )
        return out

    surfaces = [s for s in matrix.get("surfaces") or [] if s.get("role", "scored") == "scored"]
    if not surfaces:
        surfaces = list(matrix.get("surfaces") or [])
    rows = matrix.get("rows") or []

    weights = {}
    for s in surfaces:
        w = _safe_float(s.get("weight"), 0.0) or 0.0
        weights[s.get("model_id")] = w
    total_w = sum(weights.values())
    if total_w <= 0:
        # fall back to matrix weights as fractions, or equal weights
        for s in surfaces:
            weights[s.get("model_id")] = 1.0
        total_w = float(len(surfaces))

    # Index rows per surface
    n_surf = len(surfaces)
    surface_ids = [s.get("model_id") for s in surfaces]

    def row_mentions(row):
        cells = row.get("cells") or []
        return [int(c.get("mentions") or 0) for c in cells]

    def row_trials(row):
        cells = row.get("cells") or []
        return [int(c.get("trials") or 0) for c in cells]

    leader_row = None
    for r in rows:
        if r.get("id") == leader.get("id") or r.get("name") == leader.get("name"):
            leader_row = r
            break

    if leader_row is None:
        out["reason"] = "leader_not_in_matrix"
        out["headline"] = "참고: 이번 주 1위가 AI별 비교 상위 목록 밖에 있어 판정을 보류합니다"
        out["summary"] = (
            "최근 4주 언급 상위 50개 밖의 브랜드가 이번 주 1위가 되어, 표면별 비교를 계산할 수 없습니다."
        )
        return out

    l_mentions = row_mentions(leader_row)
    l_trials = row_trials(leader_row)

    v_num = 0.0
    c_num = 0.0
    v_den = 0.0
    c_den = 0.0
    s_hits = 0
    s_den = 0
    top_surface_count = 0
    top_surface_weight = 0.0
    close_any = False
    per_surface = []

    for i, s in enumerate(surfaces):
        mid = s.get("model_id")
        w = weights.get(mid, 0.0)
        mentions_at = [row_mentions(r)[i] if i < len(r.get("cells") or []) else 0 for r in rows]
        max_m = max(mentions_at) if mentions_at else 0
        ascending = sorted(set(mentions_at), reverse=True)
        second_m = ascending[1] if len(ascending) > 1 else 0
        top_rows = [r for r in rows if (row_mentions(r)[i] if i < len(r.get("cells") or []) else 0) == max_m and max_m > 0]
        top_ids = {r.get("id") for r in top_rows}
        in_top = leader.get("id") in top_ids
        tie_count = len(top_rows) if in_top else 0
        vote_share = (1.0 / tie_count) if (in_top and tie_count) else 0.0

        m_leader = l_mentions[i] if i < len(l_mentions) else 0
        trials = l_trials[i] if i < len(l_trials) else 0
        ratio = (m_leader / max_m) if max_m > 0 else None
        inclusion = (m_leader / trials) if trials > 0 else None
        margin = max_m - second_m if in_top else None
        close = bool(in_top and trials > 0 and margin is not None and margin <= math.sqrt(trials))

        if ratio is not None:
            c_num += w * ratio
            c_den += w
        if in_top:
            v_num += w * vote_share
        v_den += w
        if inclusion is not None:
            s_den += 1
            if inclusion >= 0.5:
                s_hits += 1
        if in_top:
            top_surface_count += 1
            top_surface_weight += w
            if close:
                close_any = True

        per_surface.append({
            "model_id": mid,
            "name": s.get("name"),
            "weight_pct": round(100.0 * w / total_w, 1) if total_w else None,
            "role": s.get("role", "scored"),
            "top_name": top_rows[0].get("name") if len(top_rows) == 1 else (
                " · ".join(r.get("name") for r in top_rows[:3]) if top_rows else None
            ),
            "top_mentions": max_m,
            "top_tie_count": len(top_rows),
            "leader_mentions": m_leader,
            "trials": trials,
            "leader_ratio": _round3(ratio),
            "leader_inclusion": _round3(inclusion),
            "is_leader_top": bool(in_top),
            "is_leader_only_top": bool(in_top and tie_count == 1),
            "vote_share": _round3(vote_share),
            "margin": margin,
            "close": close,
        })

    out["surface_count"] = n_surf
    out["valid_surface_count"] = s_den
    out["top_surface_count"] = top_surface_count
    out["top_surface_weight_pct"] = round(100.0 * top_surface_weight / total_w, 1) if total_w else 0.0
    out["V"] = _round3(v_num / v_den) if v_den else None
    out["C"] = _round3(c_num / c_den) if c_den else None
    out["S"] = _round3(s_hits / s_den) if s_den else None
    out["V_pct"] = round(100.0 * out["V"]) if out["V"] is not None else None
    out["C_pct"] = round(100.0 * out["C"]) if out["C"] is not None else None
    out["S_pct"] = round(100.0 * out["S"]) if out["S"] is not None else None
    # unweighted view: how many surfaces pinned the leader as their top pick
    shares = [ps["vote_share"] or 0.0 for ps in per_surface]
    if shares:
        out["V_unweighted"] = _round3(sum(shares) / len(shares))
        out["V_unweighted_pct"] = round(100.0 * sum(shares) / len(shares))
    out["per_surface"] = per_surface
    out["close_call"] = close_any

    out["code"] = grade_for(out["V"], out["C"])
    out["label"] = GRADE_LABELS[out["code"]]
    out["headline"], out["summary"] = verdict_copy(out, out["leader"], out["code"])

    # 4-week total mention leader vs weekly rank leader
    totals = []
    for r in rows:
        t = r.get("total") or {}
        totals.append((int(t.get("mentions") or 0), r.get("name")))
    totals.sort(reverse=True)
    if totals and totals[0][1] and totals[0][1] != leader.get("name"):
        top_name, top_mentions = totals[0][1], totals[0][0]
        leader_total = int((leader_row.get("total") or {}).get("mentions") or 0)
        if top_mentions > leader_total:
            out["mentions_leader_4w"] = {
                "name": top_name,
                "mentions": top_mentions,
                "leader_mentions": leader_total,
            }
            out["notes"].append(
                "최근 4주 언급 합계는 %s(%d개)가 %s(%d개)보다 많습니다. 주간 순위와 4주 누적 빈도는 다를 수 있습니다."
                % (top_name, top_mentions, leader.get("name"), leader_total)
            )

    if out["code"] == "unanimous" and out["close_call"]:
        out["notes"].append("일부 표면의 차이가 답변 수 대비 오차 범위 안에 있어 박빙일 수 있습니다")

    return out


def grade_for(v, c) -> str:
    """Grade code from V (1위 지목률) and C (근접 합의도).

    * unanimous      - every scored surface picked the leader as its sole top
                       pick (V == 1.0)
    * strong         - V >= 0.85 (weighted) but not every surface
    * majority       - V >= 0.50 (weighted)
    * close_leaders  - V < 0.50 but C >= 0.85: the leader's first-place
                       mentions are scattered, yet every surface mentions it
                       nearly as often as that surface's own top pick
    * split          - C >= 0.50
    * divided        - C < 0.50
    """
    if v is None or c is None:
        return "pending"
    if v >= 0.999:
        return "unanimous"
    if v >= 0.85:
        return "strong"
    if v >= 0.50:
        return "majority"
    if c >= 0.85:
        return "close_leaders"
    if c >= 0.50:
        return "split"
    return "divided"


def verdict_copy(verdict: dict, leader: dict, code: str):
    name = leader.get("name") or ""
    n = verdict.get("surface_count") or 0
    top_n = verdict.get("top_surface_count") or 0
    if code == "unanimous":
        headline = "%s — 6개 AI 모두가 1순위로 꼽았습니다" % name
        summary = (
            "%d개 AI 표면 모두가 최근 4주 최다 언급으로 %s를 단독 지목했습니다."
            % (n, name)
        )
    elif code == "strong":
        headline = "%s — 6개 AI 중 다수가 1순위로 꼽았습니다" % name
        summary = (
            "%d개 AI 표면 중 %d곳이 최근 4주 최다 언급으로 %s를 꼽았습니다. 가중 지목률이 높아 합의가 강한 편입니다."
            % (n, top_n, name)
        )
    elif code == "majority":
        if verdict.get("close_call"):
            headline = "%s — 다수파 1위, 다만 표면별 차이는 박빙" % name
            summary = (
                "%d개 표면 중 %d곳이 최다 언급으로 %s를 꼽았고, 나머지 표면에서도 최다 언급과의 차이가 답변 수 대비 오차 범위 안입니다."
                % (n, top_n, name)
            )
        else:
            headline = "%s — %d개 AI가 1순위로 꼽았습니다" % (name, top_n)
            summary = (
                "%d개 AI 표면 중 %d곳이 최근 4주 최다 언급으로 %s를 꼽았습니다. 나머지 표면은 다른 이름을 더 많이 불렀습니다."
                % (n, top_n, name)
            )
    elif code == "close_leaders":
        headline = "%s — 먼저 꺼낸 이름은 갈려도, 모두 비슷하게 언급" % name
        summary = (
            "%s를 표면별 1순위로 꼽은 곳은 %d곳이지만, 모든 표면에서 최다 언급과 거의 같은 빈도로 언급됩니다. "
            "1순위 지목은 갈렸어도 언급량은 고르게 높은 유형입니다."
            % (name, top_n)
        )
    elif code == "split":
        headline = "%s — AI마다 먼저 꺼낸 이름이 다릅니다" % name
        summary = (
            "이번 주 종합 1위는 %s이지만, 최근 4주 표면별 최다 언급을 1위로 꼽은 AI는 %d곳뿐입니다. "
            "정답이 하나가 아니라, 고르는 기준이 갈리는 품목입니다." % (name, top_n)
        )
    elif code == "divided":
        headline = "%s — AI 6곳의 추천이 크게 갈렸습니다" % name
        summary = (
            "이번 주 종합 1위는 %s이지만 표면별 최다 언급과의 차이가 커, AI에 따라 추천이 크게 달라집니다. "
            "사기 전에 최소 두 곳 이상의 답을 더 확인해 보세요." % name
        )
    else:
        headline = "AI별 비교 데이터가 아직 없어 판정을 보류합니다"
        summary = "이번 주 순위만 제공합니다."
    return headline, summary


# --------------------------------------------------------------------------- #
# Summaries for the UI
# --------------------------------------------------------------------------- #

def summarize_matrix(matrix: dict | None, limit_rows: int = 50) -> dict | None:
    if not matrix or not (matrix.get("surfaces") or []) or not (matrix.get("rows") or []):
        return None
    surfaces = []
    for s in matrix.get("surfaces") or []:
        surfaces.append({
            "model_id": s.get("model_id"),
            "name": s.get("name"),
            "weight": s.get("weight"),
            "role": s.get("role", "scored"),
        })
    rows = []
    for r in (matrix.get("rows") or [])[:limit_rows]:
        cells = r.get("cells") or []
        rows.append({
            "id": r.get("id"),
            "slug": r.get("slug"),
            "name": r.get("name"),
            "rank": r.get("rank"),
            "total": r.get("total") or {},
            "mentions": [int(c.get("mentions") or 0) for c in cells],
            "trials": [int(c.get("trials") or 0) for c in cells],
        })
    return {
        "window": matrix.get("window") or {},
        "surfaces": surfaces,
        "rows": rows,
        "row_count": len(matrix.get("rows") or []),
        "all_names": [r.get("name") for r in (matrix.get("rows") or []) if r.get("name")],
    }


def summarize_history(history: dict | None, leader: dict | None, weeks_keep: int = 6, series_keep: int = 10) -> dict | None:
    if not history:
        return None
    weeks = sorted(history.get("weeks") or [], key=lambda w: w.get("week_start") or "")
    weeks = weeks[-weeks_keep:]
    week_starts = [w.get("week_start") for w in weeks]
    entities = history.get("entities") or []
    # keep the leader first, then current top N
    ordered = []
    if leader:
        for e in entities:
            if e.get("id") == leader.get("id") or e.get("name") == leader.get("name"):
                ordered.append(e)
                break
    for e in entities:
        if len(ordered) >= series_keep:
            break
        if e not in ordered:
            ordered.append(e)
    series = []
    for e in ordered[:series_keep]:
        pts = []
        for wk in week_starts:
            rank = None
            for p in history.get("points") or []:
                if p.get("week_start") == wk and p.get("entity_id") == e.get("id"):
                    rank = p.get("rank")
                    break
            pts.append({"week_start": wk, "rank": rank})
        series.append({"id": e.get("id"), "slug": e.get("slug"), "name": e.get("name"),
                       "current_rank": e.get("current_rank"), "points": pts})
    return {
        "weeks": [{"week_start": w.get("week_start"), "methodology_version": w.get("methodology_version")} for w in weeks],
        "series": series,
    }


TYPE_KO = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "리뷰·중개",
    "shopping": "쇼핑", "media": "언론", "reference": "참고 자료", "public": "공공", "other": "그 밖",
}


def compute_citation_index(cit: dict | None) -> dict | None:
    """출처 편중/다양성 지수 (this app's own derived index, NOT a GenRank.com score).

    Uses the complete `types` breakdown of the citations response (all nine
    source types, folded over every domain of the week, not cut by `limit`).

    * hhi            Herfindahl index over the nine type shares (0..1).
                     A higher value means the answers lean on fewer source types.
    * diversity_pct  100 * (1 - hhi) : simple diversity score (0..100).
    * top_type       the type with the largest share of citing answers.
    * top_domain     the most cited domain and its share of all citing answers.
    * ai_top_domains per-surface most-cited domain (from the domains returned,
                     limit=8) and how many distinct domains the surfaces rely on.
    """
    if not cit:
        return None
    types_raw = cit.get("types") or []
    rows = []
    for t in types_raw:
        responses = sum(int(b.get("responses") or 0) for b in (t.get("by_model") or []))
        rows.append({"type": t.get("type"), "label": TYPE_KO.get(t.get("type"), t.get("type")), "responses": responses})
    total = sum(r["responses"] for r in rows)
    if total <= 0:
        return None
    for r in rows:
        r["share_pct"] = round(100.0 * r["responses"] / total, 1)
    rows.sort(key=lambda r: -r["responses"])
    shares = [r["responses"] / total for r in rows if r["responses"] > 0]
    hhi = sum(s * s for s in shares)

    cited_total = sum(int(a.get("cited_answers") or 0) for a in (cit.get("answers") or []))
    for r in rows:
        r["cited_pct"] = round(100.0 * r["responses"] / cited_total, 1) if cited_total else None
    named = [r for r in rows if r["type"] != "other"]
    top_named_type = None
    if named and cited_total:
        n0 = named[0]
        top_named_type = {
            "type": n0["type"], "label": n0["label"], "responses": n0["responses"],
            "share_pct": n0["share_pct"], "cited_pct": n0["cited_pct"],
        }

    top_domain = None
    domains = cit.get("domains") or []
    if domains and cited_total > 0:
        d0 = domains[0]
        top_domain = {
            "domain": d0.get("domain"),
            "type": d0.get("type"),
            "type_label": TYPE_KO.get(d0.get("type"), d0.get("type")),
            "responses": int(d0.get("responses") or 0),
            "share_pct": round(100.0 * int(d0.get("responses") or 0) / cited_total, 1),
        }

    # per-surface most-cited domain (over the domains returned by limit=8)
    ai_top = []
    for a in cit.get("answers") or []:
        mid = a.get("model_id")
        best = None
        for d in domains:
            for b in d.get("by_model") or []:
                if b.get("model_id") == mid and int(b.get("responses") or 0) > 0:
                    if best is None or int(b.get("responses") or 0) > best["responses"]:
                        best = {"model_id": mid, "domain": d.get("domain"), "type": d.get("type"),
                                "responses": int(b.get("responses") or 0), "answers": int(b.get("answers") or 0)}
        if best:
            ai_top.append(best)
    distinct_ai_domains = len({x["domain"] for x in ai_top})

    return {
        "hhi": round(hhi, 3),
        "diversity_pct": int(round(100.0 * (1.0 - hhi))),
        "active_types": sum(1 for r in rows if r["responses"] > 0),
        "top_type": rows[0],
        "top_named_type": top_named_type,
        "types": rows,
        "top_domain": top_domain,
        "ai_top_domains": ai_top,
        "distinct_ai_top_domains": distinct_ai_domains,
        "cited_answers": cited_total,
    }


def summarize_citations(cit: dict | None, domains_keep: int = 6) -> dict | None:
    if not cit or cit.get("week_start") is None:
        return None
    answers = []
    tot = {"asked": 0, "answers": 0, "cited_answers": 0}
    for a in cit.get("answers") or []:
        item = {
            "model_id": a.get("model_id"),
            "asked": int(a.get("asked") or 0),
            "answers": int(a.get("answers") or 0),
            "cited_answers": int(a.get("cited_answers") or 0),
        }
        answers.append(item)
        for k in tot:
            tot[k] += item[k]

    types = []
    for t in cit.get("types") or []:
        by_model = [{"model_id": b.get("model_id"), "responses": int(b.get("responses") or 0)}
                    for b in (t.get("by_model") or [])]
        responses = sum(int(b.get("responses") or 0) for b in (t.get("by_model") or []))
        types.append({"type": t.get("type"), "label": TYPE_KO.get(t.get("type"), t.get("type")),
                      "responses": responses, "by_model": by_model})
    types.sort(key=lambda x: -x["responses"])

    domains = []
    for d in (cit.get("domains") or [])[:domains_keep]:
        domains.append({
            "domain": d.get("domain"),
            "type": d.get("type"),
            "type_label": TYPE_KO.get(d.get("type"), d.get("type")),
            "responses": int(d.get("responses") or 0),
            "questions": int(d.get("questions") or 0),
            "models": int(d.get("models") or 0),
            "by_model": [
                {"model_id": b.get("model_id"), "responses": int(b.get("responses") or 0), "answers": int(b.get("answers") or 0)}
                for b in (d.get("by_model") or []) if int(b.get("responses") or 0) > 0
            ],
            "urls": [
                {"url": u.get("url"), "title": u.get("title"), "responses": int(u.get("responses") or 0)}
                for u in (d.get("urls") or [])[:1]
            ],
        })

    # per-surface most-cited domain (over the domains returned by the API call)
    top_by_model = []
    for a in answers:
        mid = a.get("model_id")
        best = None
        for d in cit.get("domains") or []:
            for b in d.get("by_model") or []:
                if b.get("model_id") == mid and int(b.get("responses") or 0) > 0:
                    if best is None or int(b.get("responses") or 0) > best["responses"]:
                        best = {
                            "model_id": mid,
                            "domain": d.get("domain"),
                            "type": d.get("type"),
                            "responses": int(b.get("responses") or 0),
                            "answers": int(b.get("answers") or 0),
                        }
        if best:
            top_by_model.append(best)

    return {
        "week_start": cit.get("week_start"),
        "weeks": (cit.get("weeks") or [])[:6],
        "answers": answers,
        "totals": tot,
        "types": types,
        "domains": domains,
        "top_by_model": top_by_model,
        "index": compute_citation_index(cit),
    }


def canonical_json(value) -> str:
    """Stable JSON string (sorted keys, no spaces) for the raw excerpt digest."""
    if isinstance(value, dict):
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canonical_json(value[k]) for k in sorted(value.keys())) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(canonical_json(v) for v in value) + "]"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else repr(value)
    if isinstance(value, int):
        return str(value)
    return json.dumps(value, ensure_ascii=False)


def raw_digest(raw: dict) -> str:
    return hashlib.sha256(canonical_json(raw).encode("utf-8")).hexdigest()[:8]


def raw_excerpts(rankings_resp: dict, matrix_resp: dict | None, history_resp: dict | None,
                 citations_resp: dict | None, leader: dict | None) -> dict:
    """Raw API v2 fields that the screen numbers are read from (for the verify drawer).

    Only the fields the UI uses are kept: rankings top 3, matrix surfaces and
    top 3 rows, the leader's history points, citations answers / types / top 2
    domains. Endpoints are listed verbatim so a reader can compare with the
    GenRank.com API docs.
    """
    leader = leader or {}
    key = ((rankings_resp or {}).get("category") or {}).get("key") or ""
    out = {
        "endpoints": [
            "GET /categories/%s/rankings?language=ko&limit=10" % key,
            "GET /categories/%s/matrix?language=ko&limit=50" % key,
            "GET /categories/%s/history?language=ko&weeks=8&top=10" % key,
            "GET /categories/%s/citations?language=ko&limit=8&urls=2" % key,
        ]
    }
    if rankings_resp:
        out["rankings"] = {
            "week_start": rankings_resp.get("week_start"),
            "previous_week": rankings_resp.get("previous_week"),
            "methodology_version": rankings_resp.get("methodology_version"),
            "total": rankings_resp.get("total"),
            "rankings": [
                {k: r.get(k) for k in ("id", "slug", "name", "rank", "score", "previous_rank")}
                for r in (rankings_resp.get("rankings") or [])[:3]
            ],
        }
    if matrix_resp:
        mrows = matrix_resp.get("rows") or []
        # top 3 rows + the row each surface picked as its most-mentioned brand
        keep_idx = list(range(min(3, len(mrows))))
        for si in range(len(matrix_resp.get("surfaces") or [])):
            best_i, best_m = None, 0
            for ri, r in enumerate(mrows):
                cells = r.get("cells") or []
                if si < len(cells):
                    mv = int(cells[si].get("mentions") or 0)
                    if mv > best_m:
                        best_i, best_m = ri, mv
            if best_i is not None and best_i not in keep_idx:
                keep_idx.append(best_i)
        keep_idx.sort()
        rows = []
        for ri in keep_idx:
            r = mrows[ri]
            rows.append({
                "id": r.get("id"),
                "slug": r.get("slug"),
                "name": r.get("name"),
                "rank": r.get("rank"),
                "cells": [{"model_id": c.get("model_id"), "trials": c.get("trials"), "mentions": c.get("mentions")}
                          for c in (r.get("cells") or [])],
                "total": r.get("total"),
            })
        out["matrix"] = {
            "window": matrix_resp.get("window"),
            "surfaces": [{k: s.get(k) for k in ("model_id", "name", "role", "weight")}
                         for s in (matrix_resp.get("surfaces") or [])],
            "rows": rows,
            "rows_returned": len(mrows),
        }
    if history_resp:
        weeks = sorted(history_resp.get("weeks") or [], key=lambda w: w.get("week_start") or "")[-6:]
        target = None
        for e in history_resp.get("entities") or []:
            if e.get("id") == leader.get("id") or e.get("name") == leader.get("name"):
                target = e
                break
        pts = []
        if target is not None:
            for p in history_resp.get("points") or []:
                if p.get("entity_id") == target.get("id"):
                    pts.append({"week_start": p.get("week_start"), "entity_id": p.get("entity_id"),
                                "rank": p.get("rank"), "score": p.get("score")})
        out["history"] = {
            "weeks": [{"week_start": w.get("week_start"), "methodology_version": w.get("methodology_version")} for w in weeks],
            "entity": ({"id": target.get("id"), "slug": target.get("slug"), "name": target.get("name"),
                        "current_rank": target.get("current_rank")} if target else None),
            "points": pts,
        }
    if citations_resp:
        domains = []
        for d in (citations_resp.get("domains") or [])[:2]:
            domains.append({
                "domain": d.get("domain"),
                "type": d.get("type"),
                "responses": d.get("responses"),
                "questions": d.get("questions"),
                "models": d.get("models"),
                "by_model": [{"model_id": b.get("model_id"), "responses": b.get("responses"),
                              "questions": b.get("questions"), "answers": b.get("answers")}
                             for b in (d.get("by_model") or [])],
                "urls": [{"url": u.get("url"), "title": u.get("title"), "responses": u.get("responses")}
                         for u in (d.get("urls") or [])[:1]],
            })
        out["citations"] = {
            "week_start": citations_resp.get("week_start"),
            "weeks": (citations_resp.get("weeks") or [])[:6],
            "answers": [{k: a.get(k) for k in ("model_id", "asked", "answers", "cited_answers")}
                        for a in (citations_resp.get("answers") or [])],
            "types": [{"type": t.get("type"),
                       "by_model": [{"model_id": b.get("model_id"), "responses": b.get("responses"),
                                     "questions": b.get("questions"), "answers": b.get("answers")}
                                    for b in (t.get("by_model") or [])]}
                      for t in (citations_resp.get("types") or [])],
            "domains": domains,
        }
    return out


def build_payload(rankings_resp: dict, matrix_resp: dict | None, history_resp: dict | None,
                  citations_resp: dict | None, source: str = "live",
                  stale_at: str | None = None, generated_at: str | None = None,
                  partial: list | None = None) -> dict:
    """Assemble the JSON payload used by both /api/category and data/featured."""
    rankings_resp = rankings_resp or {}
    cat = rankings_resp.get("category") or {}
    week_start = rankings_resp.get("week_start")
    rankings = rankings_resp.get("rankings") or []

    verdict = compute_verdict(rankings, matrix_resp, history_resp)
    citations_summary = summarize_citations(citations_resp)
    raw = raw_excerpts(rankings_resp, matrix_resp, history_resp, citations_resp, verdict.get("leader"))

    rank_rows = []
    for r in rankings[:10]:
        prev = r.get("previous_rank")
        rank_rows.append({
            "id": r.get("id"),
            "slug": r.get("slug"),
            "name": r.get("name"),
            "rank": r.get("rank"),
            "score": r.get("score"),
            "previous_rank": prev,
            "delta": (prev - r.get("rank")) if (prev is not None and r.get("rank") is not None) else None,
        })

    payload = {
        "category": {
            "key": cat.get("key"),
            "name_ko": cat.get("name_ko"),
            "name_en": cat.get("name_en"),
            "level": cat.get("level"),
            "geo_mode": cat.get("geo_mode"),
        },
        "week": {
            "week_start": week_start,
            "week_label": iso_week_label(week_start),
            "previous_week": rankings_resp.get("previous_week"),
            "methodology_version": rankings_resp.get("methodology_version"),
            "matrix_window": (matrix_resp or {}).get("window") if matrix_resp else None,
            "citations_week": (citations_resp or {}).get("week_start") if citations_resp else None,
        },
        "source_url": SOURCE_URL.format(key=cat.get("key") or ""),
        "rankings": rank_rows,
        "total_ranked": rankings_resp.get("total"),
        "matrix": summarize_matrix(matrix_resp),
        "history": summarize_history(history_resp, verdict.get("leader")),
        "citations": citations_summary,
        "verdict": verdict,
        "raw": raw,
        "meta": {
            "source": SOURCE_NAME,
            "api_version": API_VERSION,
            "provenance": source,          # "live" | "snapshot" | "archive"
            "payload_schema": SCHEMA_VERSION,
            "stale_at": stale_at,          # X-GenRank-Stale header value, if any
            "generated_at": generated_at or datetime.now(timezone.utc).isoformat(),
            "raw_digest_8": raw_digest(raw),
            "partial": partial or [],
            "disclaimer": "AI 추천 빈도 기준 · 품질·판매 순위 아님. 조합 지표는 GenRank.com 점수가 아닌 이 앱의 자체 지표입니다.",
        },
    }
    return payload


# --------------------------------------------------------------------------- #
# GenRank.com API access (server side only)
# --------------------------------------------------------------------------- #

class UpstreamError(Exception):
    def __init__(self, status: int, code: str, message: str, retry_after: str | None = None,
                 stale_at: str | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.retry_after = retry_after
        self.stale_at = stale_at


def genrank_get(path: str, params: dict, timeout: float = 8.0) -> tuple[dict, dict]:
    """One GenRank.com API v2 GET. Returns (body_dict, meta_headers)."""
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        raise UpstreamError(503, "NOT_CONFIGURED", "GENRANK_API_KEY is not configured on the server")
    url = API_BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + key,
        "Accept": "application/json",
        "User-Agent": "genrank-crosscheck/1.0 (serverless proxy)",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            headers = dict(resp.headers.items())
            status = resp.status
    except urllib.error.HTTPError as err:
        body = err.read()
        headers = dict(err.headers.items()) if err.headers else {}
        status = err.code
    except Exception as err:  # timeout, DNS, connection reset
        raise UpstreamError(503, "UNAVAILABLE", "GenRank.com에 연결하지 못했어요 (%s)" % type(err).__name__) from err

    lower = {k.lower(): v for k, v in headers.items()}
    stale_at = lower.get("x-genrank-stale")
    retry_after = lower.get("retry-after")

    try:
        parsed = json.loads(body.decode("utf-8"))
    except Exception:
        parsed = {}

    if status == 200:
        return parsed, {
            "stale_at": stale_at,
            "retry_after": retry_after,
            "rate_limit": lower.get("x-ratelimit-limit"),
            "quota_remaining": lower.get("x-quota-remaining"),
            "quota_month_remaining": lower.get("x-quota-month-remaining"),
        }

    code = parsed.get("code") or ("HTTP_%d" % status)
    message = parsed.get("error") or ("GenRank.com responded %d" % status)
    raise UpstreamError(status, code, message, retry_after=retry_after, stale_at=stale_at)


def fetch_category(key: str, timeout: float = 8.0) -> dict:
    """Fetch the four category routes in parallel and build the payload.

    Raises UpstreamError when rankings fail; matrix / history / citations
    failures degrade gracefully and are listed in meta.partial.
    """
    routes = {
        "rankings": ("/categories/%s/rankings" % key, {"language": "ko", "limit": "10"}),
        "matrix": ("/categories/%s/matrix" % key, {"language": "ko", "limit": "50"}),
        "history": ("/categories/%s/history" % key, {"language": "ko", "weeks": "8", "top": "10"}),
        "citations": ("/categories/%s/citations" % key, {"language": "ko", "limit": "8", "urls": "2"}),
    }
    results = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(genrank_get, path, params, timeout): name
                   for name, (path, params) in routes.items()}
        for fut in list(futures):
            name = futures[fut]
            try:
                results[name] = fut.result()
            except UpstreamError as err:
                results[name] = err
            except Exception as err:  # pragma: no cover - defensive
                results[name] = UpstreamError(503, "UNAVAILABLE", str(err))

    rankings_result = results.get("rankings")
    if isinstance(rankings_result, UpstreamError):
        raise rankings_result
    rankings, meta = rankings_result

    partial = []
    stale_at = meta.get("stale_at")
    cleaned = {}
    for name in ("matrix", "history", "citations"):
        res = results.get(name)
        if isinstance(res, UpstreamError):
            if res.status in (429, 503, 401, 403) and name == "matrix":
                # Rate limit / outage: surface it instead of silently degrading
                raise res
            partial.append("%s:%s" % (name, res.code))
            cleaned[name] = None
        else:
            body, m = res
            cleaned[name] = body
            stale_at = stale_at or m.get("stale_at")

    return build_payload(rankings, cleaned.get("matrix"), cleaned.get("history"), cleaned.get("citations"),
                         source="live", stale_at=stale_at, partial=partial)


def error_body(code: str, message: str, key: str | None = None) -> dict:
    body = {"error": message, "code": code}
    if key:
        body["key"] = key
    return body


# --------------------------------------------------------------------------- #
# Vercel handler (BaseHTTPRequestHandler)
# --------------------------------------------------------------------------- #

def resolve_category(key: str) -> tuple[int, dict, dict]:
    """Return (http_status, body, extra_headers) for one category key.

    Shared by the Vercel handler and the local dev server.
    """
    try:
        payload = fetch_category(key)
    except UpstreamError as err:
        status = err.status
        headers = {"Cache-Control": "no-store"}
        if err.retry_after:
            headers["Retry-After"] = str(err.retry_after)
        if status == 404:
            return 404, error_body("NOT_FOUND", "GenRank.com에서 이 카테고리를 찾을 수 없어요", key), headers
        if status == 410:
            return 410, error_body("GONE", "이 카테고리는 GenRank.com에서 제외되었어요", key), headers
        if status == 429:
            code = err.code if err.code in ("RATE_LIMITED", "QUOTA_EXCEEDED") else "RATE_LIMITED"
            return 429, error_body(code, "GenRank.com 호출 한도에 도달했어요. 잠시 후 다시 시도해 주세요", key), headers
        if status in (401, 403):
            return 503, error_body("NOT_CONFIGURED", "서버의 GenRank.com API 키가 설정되지 않았어요", key), headers
        if status == 503:
            return 503, error_body("UNAVAILABLE", "GenRank.com이 지금 응답하지 않아요. 잠시 후 다시 시도해 주세요", key), headers
        return 502, error_body("UPSTREAM_ERROR", "GenRank.com 응답을 처리하지 못했어요", key), headers

    headers = {
        # Only a complete live response is cached for a full week on the CDN.
        # Stale (X-GenRank-Stale) or partial responses get a short TTL.
        "Cache-Control": CACHE_CONTROL_PARTIAL if (payload["meta"].get("stale_at") or payload["meta"].get("partial")) else CACHE_CONTROL,
        "X-Data-Source": "genrank-api-v2",
        "X-Payload-Schema": str(SCHEMA_VERSION),
    }
    if payload["week"].get("week_start"):
        headers["X-Week-Start"] = payload["week"]["week_start"]
    if payload["meta"].get("stale_at"):
        headers["X-Crosscheck-Stale"] = str(payload["meta"]["stale_at"])
    return 200, payload, headers


class handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # keep logs free of query strings / secrets
        return

    def _send(self, status: int, body: dict, extra_headers: dict | None = None):
        raw = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if not parsed.path.rstrip("/").endswith("/category"):
            self._send(404, error_body("NOT_FOUND", "Unknown route"), {"Cache-Control": "no-store"})
            return
        qs = urllib.parse.parse_qs(parsed.query)
        key = (qs.get("key") or [""])[0].strip().lower()
        if not key or not KEY_RE.match(key):
            self._send(400, error_body("VALIDATION_ERROR", "key 파라미터가 없거나 형식이 올바르지 않아요", key),
                       {"Cache-Control": "no-store"})
            return
        status, body, headers = resolve_category(key)
        self._send(status, body, headers)

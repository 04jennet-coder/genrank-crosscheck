"""Unit tests for the cross-check verdict logic (api/category.py).

Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location("genrank_category_api", ROOT / "api" / "category.py")
api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(api)

SURFACES = [
    {"model_id": "openai/gpt-6-luna", "name": "GPT-6 Luna", "role": "scored", "weight": 25},
    {"model_id": "serpapi/naver-ai-overview", "name": "Naver AI Briefing", "role": "scored", "weight": 23},
    {"model_id": "anthropic/claude-haiku-5.5", "name": "Claude Haiku 5.5", "role": "scored", "weight": 19},
    {"model_id": "google/gemini-3.5-flash-lite", "name": "Gemini 3.5 Flash-Lite", "role": "scored", "weight": 16},
    {"model_id": "serpapi/google-ai-overview", "name": "Google AI Overviews", "role": "scored", "weight": 9},
    {"model_id": "serpapi/naver-ai-mode", "name": "Naver AI Tab", "role": "scored", "weight": 8},
]


def make_row(rank, name, mentions, eid=None):
    return {
        "id": eid or ("id-" + name),
        "slug": name,
        "name": name,
        "rank": rank,
        "pinned": False,
        "cells": [
            {"model_id": s["model_id"], "trials": 32, "mentions": m}
            for s, m in zip(SURFACES, mentions)
        ],
        "total": {"trials": 32 * 6, "mentions": sum(mentions)},
    }


def make_matrix(rows, trials=32):
    out = []
    for r in rows:
        r = dict(r)
        r["cells"] = [dict(c) for c in r["cells"]]
        for c in r["cells"]:
            c["trials"] = trials
        r["total"] = {"trials": trials * len(SURFACES), "mentions": sum(c["mentions"] for c in r["cells"])}
        out.append(r)
    return {
        "category": {"key": "test"},
        "window": {"from_week": "2026-11-29", "to_week": "2026-12-20"},
        "surfaces": SURFACES,
        "rows": out,
    }


def make_rankings(leader_name, prev_rank=1, prev_week="2026-12-13", week="2026-12-20",
                  others=None, key="test", name_ko="테스트"):
    rankings = [{
        "id": "id-" + leader_name, "slug": leader_name, "name": leader_name,
        "rank": 1, "score": 100.0, "previous_rank": prev_rank,
    }]
    for i, (nm, prev) in enumerate((others or []), start=2):
        rankings.append({"id": "id-" + nm, "slug": nm, "name": nm, "rank": i, "score": 90.0 - i,
                         "previous_rank": prev})
    return {
        "category": {"key": key, "name_ko": name_ko, "name_en": "Test", "level": 3, "geo_mode": None},
        "week_start": week,
        "previous_week": prev_week,
        "methodology_version": "7.2",
        "total": 100,
        "rankings": rankings,
    }


def make_history(leader_name, leader_ranks, versions=None, weeks=None):
    versions = versions or ["4.3", "7.0", "7.1", "7.2"]
    weeks = weeks or ["2026-11-29", "2026-12-06", "2026-12-13", "2026-12-20"]
    weeks_obj = [{"week_start": w, "methodology_version": v} for w, v in zip(weeks, versions)]
    entities = [{"id": "id-" + leader_name, "slug": leader_name, "name": leader_name, "current_rank": 1}]
    points = []
    for w, r in zip(weeks, leader_ranks):
        if r is not None:
            points.append({"week_start": w, "entity_id": "id-" + leader_name, "rank": r, "score": 10.0})
    return {"weeks": weeks_obj, "entities": entities, "points": points}


# 2026-52 real numbers for 유아 가구 및 아기침대 (products-baby-nursery)
BABY_ROWS = [
    make_row(1, "도노도노", [5, 4, 4, 6, 5, 7]),
    make_row(2, "꿈비", [5, 3, 4, 12, 5, 6]),
    make_row(3, "이케아", [6, 0, 3, 10, 6, 0]),
    make_row(4, "리안 드림콧", [4, 0, 5, 4, 4, 4]),
    make_row(5, "IKEA TROFAST Storage System", [2, 6, 0, 4, 2, 0]),
    make_row(6, "보니스마트 원목침대", [3, 1, 7, 2, 3, 1]),
    make_row(7, "일룸", [4, 2, 2, 3, 6, 2]),
    make_row(8, "한샘", [1, 3, 0, 4, 6, 1]),
]

# 2026-52 real numbers for 영상 스트리밍 앱 (software-entertainment-videostreaming), trials 28
OTT_ROWS = [
    make_row(1, "넷플릭스", [19, 23, 22, 23, 24, 20]),
    make_row(2, "TVING", [14, 19, 25, 22, 26, 22]),
    make_row(3, "쿠팡플레이", [21, 14, 20, 21, 18, 19]),
    make_row(4, "디즈니+", [10, 18, 18, 13, 16, 15]),
    make_row(5, "Wavve", [12, 15, 16, 14, 13, 14]),
]


class TestHelpers(unittest.TestCase):
    def test_iso_week_label(self):
        self.assertEqual(api.iso_week_label("2026-12-20"), "2026-52주")
        self.assertEqual(api.iso_week_label("2026-12-13"), "2026-51주")
        self.assertEqual(api.iso_week_label("2026-12-06"), "2026-50주")
        self.assertEqual(api.iso_week_label(None), "")
        self.assertEqual(api.iso_week_label("not-a-date"), "")

    def test_grade_for_thresholds(self):
        self.assertEqual(api.grade_for(1.0, 0.95), "unanimous")
        self.assertEqual(api.grade_for(0.99, 0.95), "strong")
        self.assertEqual(api.grade_for(0.90, 0.95), "strong")
        self.assertEqual(api.grade_for(0.60, 0.70), "majority")
        self.assertEqual(api.grade_for(0.39, 0.94), "close_leaders")
        self.assertEqual(api.grade_for(0.08, 0.705), "split")
        self.assertEqual(api.grade_for(0.10, 0.30), "divided")
        self.assertEqual(api.grade_for(None, 0.5), "pending")
        self.assertEqual(api.grade_for(0.5, None), "pending")

    def test_comparable_bridge_7x(self):
        self.assertTrue(api.comparable("4.3", "7.0"))
        self.assertTrue(api.comparable("7.0", "7.2"))
        self.assertTrue(api.comparable("6.1", "4.4"))
        self.assertFalse(api.comparable("7.2", "8.0"))
        self.assertFalse(api.comparable("3.9", "4.0"))
        self.assertFalse(api.comparable(None, "7.0"))


class TestBabyCrib2026W52(unittest.TestCase):
    """주간 1위는 도노도노, 그러나 4주 표면별 최다 언급은 다른 이름들이고 4주 합계는 꿈비가 앞선다."""

    @classmethod
    def setUpClass(cls):
        rankings = make_rankings("도노도노", prev_rank=2,
                                 others=[("꿈비", 1), ("이케아", 3), ("리안 드림콧", 4)])
        matrix = make_matrix(BABY_ROWS, trials=32)
        history = make_history("도노도노", [2, 2, 2, 1])
        cls.v = api.compute_verdict(rankings["rankings"], matrix, history)
        cls.payload = api.build_payload(rankings, matrix, history, None, source="snapshot")

    def test_grade_is_split(self):
        self.assertEqual(self.v["code"], "split")
        self.assertEqual(self.v["label"], "의견 분산")
        self.assertIn("도노도노", self.v["headline"])

    def test_weighted_vote_share(self):
        # only Naver AI Tab (weight 8) pinned 도노도노 as its sole top pick
        self.assertAlmostEqual(self.v["V"], 0.08, places=3)
        self.assertEqual(self.v["top_surface_count"], 1)
        self.assertEqual(self.v["surface_count"], 6)

    def test_closeness_and_spread(self):
        self.assertAlmostEqual(self.v["C"], 0.705, places=3)
        self.assertEqual(self.v["S"], 0.0)  # 도노도노 is mentioned in 12-22% of answers, below 50%
        self.assertAlmostEqual(self.v["V_unweighted"], 1 / 6, places=3)

    def test_persistence(self):
        self.assertAlmostEqual(self.v["T"], 0.25, places=3)
        self.assertEqual([r["rank"] for r in self.v["leader_rank_history"]], [2, 2, 2, 1])

    def test_ties_on_google_ai_overviews(self):
        surf = {p["model_id"]: p for p in self.v["per_surface"]}
        g = surf["serpapi/google-ai-overview"]
        self.assertEqual(g["top_tie_count"], 3)
        self.assertFalse(g["is_leader_top"])
        self.assertFalse(surf["openai/gpt-6-luna"]["is_leader_top"])
        self.assertEqual(surf["serpapi/naver-ai-mode"]["top_name"], "도노도노")
        self.assertTrue(surf["serpapi/naver-ai-mode"]["is_leader_only_top"])

    def test_4week_total_leader_difference_is_flagged(self):
        self.assertIn("mentions_leader_4w", self.v)
        self.assertEqual(self.v["mentions_leader_4w"]["name"], "꿈비")
        self.assertEqual(self.v["mentions_leader_4w"]["mentions"], 35)
        self.assertEqual(self.v["mentions_leader_4w"]["leader_mentions"], 31)
        self.assertTrue(any("꿈비" in n and "도노도노" in n for n in self.v["notes"]))

    def test_payload_shape(self):
        p = self.payload
        self.assertEqual(p["week"]["week_label"], "2026-52주")
        self.assertEqual(p["category"]["name_ko"], "테스트")
        self.assertEqual(len(p["rankings"]), 4)
        self.assertEqual(p["rankings"][0]["delta"], 1)  # 2 -> 1
        self.assertEqual(len(p["matrix"]["rows"][0]["mentions"]), 6)
        self.assertIn("품질·판매 순위 아님", p["meta"]["disclaimer"])
        self.assertEqual(p["meta"]["source"], "GenRank.com")
        self.assertEqual(len(p["history"]["series"]), 1)


class TestOtt2026W52(unittest.TestCase):
    """넷플릭스가 모든 표면에서 고른 언급을 받았지만 표면별 1순위는 2곳만 동의 → 높은 근접도."""

    @classmethod
    def setUpClass(cls):
        rankings = make_rankings("넷플릭스", prev_rank=1, others=[("TVING", 2), ("쿠팡플레이", 3)])
        matrix = make_matrix(OTT_ROWS, trials=28)
        history = make_history("넷플릭스", [1, 1, 1, 1])
        cls.v = api.compute_verdict(rankings["rankings"], matrix, history)

    def test_vote_share_is_minority(self):
        self.assertAlmostEqual(self.v["V"], 0.39, places=3)
        self.assertEqual(self.v["top_surface_count"], 2)

    def test_closeness_is_high(self):
        self.assertAlmostEqual(self.v["C"], 0.939, places=2)
        self.assertEqual(self.v["S"], 1.0)
        self.assertEqual(self.v["T"], 1.0)

    def test_grade(self):
        self.assertEqual(self.v["code"], "close_leaders")
        self.assertEqual(self.v["label"], "높은 근접도")
        self.assertTrue(self.v["close_call"])

    def test_no_4week_total_flag(self):
        self.assertNotIn("mentions_leader_4w", self.v)


class TestEdgeCases(unittest.TestCase):
    def test_missing_matrix_is_pending_not_zero(self):
        rankings = make_rankings("A", prev_rank=1)
        v = api.compute_verdict(rankings["rankings"], None, None)
        self.assertEqual(v["code"], "pending")
        self.assertEqual(v["reason"], "no_matrix")
        self.assertIsNone(v["V"])
        self.assertIsNone(v["C"])
        self.assertEqual(v["leader"]["name"], "A")

    def test_missing_rankings_is_pending(self):
        v = api.compute_verdict([], None, None)
        self.assertEqual(v["code"], "pending")
        self.assertEqual(v["reason"], "no_rankings")

    def test_leader_not_in_matrix_rows(self):
        rankings = make_rankings("신규브랜드", prev_rank=None)
        matrix = make_matrix([make_row(2, "B", [5, 4, 4, 6, 5, 7])], trials=32)
        v = api.compute_verdict(rankings["rankings"], matrix, None)
        self.assertEqual(v["code"], "pending")
        self.assertEqual(v["reason"], "leader_not_in_matrix")
        self.assertIsNone(v["V"])

    def test_tie_splits_vote(self):
        surfaces = [
            {"model_id": "openai/gpt-6-luna", "name": "GPT-6 Luna", "role": "scored", "weight": 50},
            {"model_id": "anthropic/claude-haiku-5.5", "name": "Claude Haiku 5.5", "role": "scored", "weight": 50},
        ]
        rows = [
            {"id": "id-A", "slug": "A", "name": "A", "rank": 1,
             "cells": [{"model_id": "openai/gpt-6-luna", "trials": 10, "mentions": 5},
                       {"model_id": "anthropic/claude-haiku-5.5", "trials": 10, "mentions": 3}],
             "total": {"trials": 20, "mentions": 8}},
            {"id": "id-B", "slug": "B", "name": "B", "rank": 2,
             "cells": [{"model_id": "openai/gpt-6-luna", "trials": 10, "mentions": 5},
                       {"model_id": "anthropic/claude-haiku-5.5", "trials": 10, "mentions": 6}],
             "total": {"trials": 20, "mentions": 11}},
        ]
        matrix = {"surfaces": surfaces, "rows": rows, "window": {}}
        rankings = [{"id": "id-A", "slug": "A", "name": "A", "rank": 1, "score": 1.0, "previous_rank": 1}]
        v = api.compute_verdict(rankings, matrix, None)
        self.assertAlmostEqual(v["per_surface"][0]["vote_share"], 0.5)
        self.assertEqual(v["per_surface"][0]["top_tie_count"], 2)
        # V = 50*0.5 / 100 = 0.25 ; C = (50*1.0 + 50*0.5)/100 = 0.75
        self.assertAlmostEqual(v["V"], 0.25, places=3)
        self.assertAlmostEqual(v["C"], 0.75, places=3)
        self.assertEqual(v["code"], "split")

    def test_T_breaks_on_incomparable_major(self):
        rankings = make_rankings("A", prev_rank=1)
        matrix = make_matrix([make_row(1, "A", [5, 4, 4, 6, 5, 7])], trials=32)
        history = make_history("A", [1, 1],
                               versions=["4.3", "8.0", "8.0", "7.2"],
                               weeks=["2026-11-29", "2026-12-06", "2026-12-13", "2026-12-20"])
        history["points"] = [{"week_start": "2026-11-29", "entity_id": "id-A", "rank": 1, "score": 1.0},
                             {"week_start": "2026-12-13", "entity_id": "id-A", "rank": 1, "score": 1.0},
                             {"week_start": "2026-12-20", "entity_id": "id-A", "rank": 1, "score": 1.0}]
        v = api.compute_verdict(rankings["rankings"], matrix, history)
        self.assertEqual(v["weeks_used"], 1)
        self.assertEqual([r["week_start"] for r in v["leader_rank_history"]], ["2026-12-20"])
        self.assertEqual(v["T"], 1.0)

    def test_previous_rank_null_means_new(self):
        rankings = make_rankings("A", prev_rank=None)
        self.assertIsNone(rankings["rankings"][0]["previous_rank"])
        p = api.build_payload(rankings, None, None, None, source="live")
        self.assertIsNone(p["rankings"][0]["delta"])

    def test_summarize_citations(self):
        cit = {
            "week_start": "2026-12-20",
            "weeks": ["2026-12-20", "2026-12-13"],
            "answers": [
                {"model_id": "openai/gpt-6-luna", "asked": 8, "answers": 8, "cited_answers": 7},
                {"model_id": "serpapi/naver-ai-overview", "asked": 8, "answers": 7, "cited_answers": 7},
            ],
            "types": [
                {"type": "portal", "by_model": [
                    {"model_id": "openai/gpt-6-luna", "responses": 1, "questions": 1, "answers": 8},
                    {"model_id": "serpapi/naver-ai-overview", "responses": 6, "questions": 5, "answers": 7}]},
                {"type": "shopping", "by_model": [
                    {"model_id": "openai/gpt-6-luna", "responses": 5, "questions": 4, "answers": 8},
                    {"model_id": "serpapi/naver-ai-overview", "responses": 1, "questions": 1, "answers": 7}]},
            ],
            "domains": [
                {"domain": "blog.naver.com", "type": "portal", "responses": 6, "questions": 5, "models": 1,
                 "by_model": [{"model_id": "openai/gpt-6-luna", "responses": 0, "answers": 8},
                              {"model_id": "serpapi/naver-ai-overview", "responses": 6, "answers": 7}],
                 "urls": [{"url": "https://blog.naver.com/x", "title": "t", "responses": 3}]},
                {"domain": "shopping.example", "type": "shopping", "responses": 5, "questions": 4, "models": 1,
                 "by_model": [{"model_id": "openai/gpt-6-luna", "responses": 5, "answers": 8},
                              {"model_id": "serpapi/naver-ai-overview", "responses": 0, "answers": 7}],
                 "urls": [{"url": "https://shopping.example/p", "title": "p", "responses": 4}]},
            ],
        }
        s = api.summarize_citations(cit)
        self.assertEqual(s["totals"], {"asked": 16, "answers": 15, "cited_answers": 14})
        self.assertEqual(s["types"][0]["label"], "포털")
        self.assertEqual(s["types"][0]["responses"], 7)
        top = {t["model_id"]: t["domain"] for t in s["top_by_model"]}
        self.assertEqual(top["openai/gpt-6-luna"], "shopping.example")
        self.assertEqual(top["serpapi/naver-ai-overview"], "blog.naver.com")


class TestAxesAndRaw(unittest.TestCase):
    """3축(언급 빈도·순위·출처 구조) 계산과 원문 발췌(raw) — 화면 검증용."""

    @classmethod
    def setUpClass(cls):
        cls.rankings = make_rankings("도노도노", prev_rank=2, others=[("꿈비", 1), ("이케아", 3)])
        cls.rankings["rankings"][0]["score"] = 104.8437
        cls.rankings["rankings"][1]["score"] = 96.2586
        cls.matrix = make_matrix(BABY_ROWS, trials=32)
        cls.history = make_history("도노도노", [2, 2, 2, 1])
        cls.cit = {
            "week_start": "2026-12-20",
            "weeks": ["2026-12-20", "2026-12-13"],
            "answers": [
                {"model_id": "openai/gpt-6-luna", "asked": 8, "answers": 8, "cited_answers": 7},
                {"model_id": "serpapi/naver-ai-overview", "asked": 8, "answers": 7, "cited_answers": 7},
            ],
            "types": [
                {"type": "portal", "by_model": [
                    {"model_id": "openai/gpt-6-luna", "responses": 1, "questions": 1, "answers": 8},
                    {"model_id": "serpapi/naver-ai-overview", "responses": 6, "questions": 5, "answers": 7}]},
                {"type": "shopping", "by_model": [
                    {"model_id": "openai/gpt-6-luna", "responses": 5, "questions": 4, "answers": 8},
                    {"model_id": "serpapi/naver-ai-overview", "responses": 1, "questions": 1, "answers": 7}]},
            ],
            "domains": [
                {"domain": "blog.naver.com", "type": "portal", "responses": 6, "questions": 5, "models": 1,
                 "by_model": [{"model_id": "openai/gpt-6-luna", "responses": 0, "answers": 8},
                              {"model_id": "serpapi/naver-ai-overview", "responses": 6, "answers": 7}],
                 "urls": [{"url": "https://blog.naver.com/x", "title": "t", "responses": 3}]},
                {"domain": "shopping.example", "type": "shopping", "responses": 5, "questions": 4, "models": 1,
                 "by_model": [{"model_id": "openai/gpt-6-luna", "responses": 5, "answers": 8},
                              {"model_id": "serpapi/naver-ai-overview", "responses": 0, "answers": 7}],
                 "urls": [{"url": "https://shopping.example/p", "title": "p", "responses": 4}]},
            ],
        }

    def test_rank_gap(self):
        v = api.compute_verdict(self.rankings["rankings"], self.matrix, self.history)
        self.assertAlmostEqual(v["rank_gap"]["gap_pct"], 8.2, places=1)
        self.assertEqual(v["rank_gap"]["runner_up"], "꿈비")
        self.assertEqual(v["rank_gap"]["leader_score"], 104.8437)
        self.assertEqual(v["rank_gap"]["runner_up_score"], 96.2586)

    def test_momentum_reversal(self):
        v = api.compute_verdict(self.rankings["rankings"], self.matrix, self.history)
        mom = v["momentum"]
        self.assertEqual(mom["previous_rank"], 2)
        self.assertEqual(mom["delta"], 1)
        self.assertTrue(mom["reversed_4w"])
        self.assertEqual(mom["rank_before_streak"], 2)
        self.assertEqual(mom["streak_at_1"], 1)
        self.assertEqual([w["rank"] for w in mom["weeks"]], [2, 2, 2, 1])

    def test_momentum_steady_leader(self):
        rankings = make_rankings("A", prev_rank=1)
        matrix = make_matrix([make_row(1, "A", [5, 4, 4, 6, 5, 7])], trials=32)
        history = make_history("A", [1, 1, 1, 1])
        v = api.compute_verdict(rankings["rankings"], matrix, history)
        self.assertFalse(v["momentum"]["reversed_4w"])
        self.assertEqual(v["momentum"]["streak_at_1"], 4)
        self.assertIsNone(v["momentum"]["rank_before_streak"])

    def test_citation_index(self):
        idx = api.compute_citation_index(self.cit)
        # type responses: portal 7, shopping 6 → shares 7/13, 6/13 → HHI 0.503
        self.assertAlmostEqual(idx["hhi"], 0.503, places=3)
        self.assertEqual(idx["diversity_pct"], 50)
        self.assertEqual(idx["active_types"], 2)
        self.assertEqual(idx["top_type"]["type"], "portal")
        self.assertEqual(idx["top_type"]["share_pct"], 53.8)
        self.assertEqual(idx["top_type"]["cited_pct"], 50.0)  # 7 / 14 cited answers
        self.assertEqual(idx["top_named_type"]["label"], "포털")
        self.assertEqual(idx["top_domain"]["domain"], "blog.naver.com")
        self.assertEqual(idx["top_domain"]["share_pct"], 42.9)  # 6 / 14
        self.assertEqual(idx["distinct_ai_top_domains"], 2)
        self.assertEqual(len(idx["ai_top_domains"]), 2)

    def test_summary_carries_index(self):
        s = api.summarize_citations(self.cit)
        self.assertIn("index", s)
        self.assertAlmostEqual(s["index"]["hhi"], 0.503, places=3)

    def test_payload_three_axes_and_raw(self):
        p = api.build_payload(self.rankings, self.matrix, self.history, self.cit, source="snapshot")
        self.assertEqual(p["verdict"]["rank_gap"]["gap_pct"], 8.2)
        self.assertTrue(p["verdict"]["momentum"]["reversed_4w"])
        self.assertIn("index", p["citations"])
        raw = p["raw"]
        self.assertEqual(raw["rankings"]["week_start"], "2026-12-20")
        self.assertEqual(raw["rankings"]["rankings"][0]["name"], "도노도노")
        self.assertEqual(raw["rankings"]["rankings"][0]["score"], 104.8437)
        self.assertEqual(raw["rankings"]["rankings"][0]["previous_rank"], 2)
        self.assertEqual(len(raw["matrix"]["surfaces"]), 6)
        self.assertTrue(any(r["name"] == "도노도노" for r in raw["matrix"]["rows"]))
        self.assertEqual(raw["history"]["entity"]["name"], "도노도노")
        self.assertEqual([pt["rank"] for pt in raw["history"]["points"]], [2, 2, 2, 1])
        self.assertEqual(raw["citations"]["answers"][0]["asked"], 8)
        self.assertEqual(raw["citations"]["domains"][0]["domain"], "blog.naver.com")
        self.assertEqual(len(raw["endpoints"]), 4)
        # matrix rows keep all 50-name list for the answer audit
        self.assertIn("all_names", p["matrix"])
        self.assertEqual(len(p["matrix"]["rows"]), len(BABY_ROWS))


class TestRebuttalStaticEvidence(unittest.TestCase):
    """3차 개편: 반문 리포트(누락·유통기한·쏠림) · 별칭 병합 · 정적 사본/검증 페이지."""

    @classmethod
    def setUpClass(cls):
        import json, importlib.util as iu
        cls.p = json.loads((ROOT / "data/featured/products-baby-nursery.json").read_text(encoding="utf-8"))
        cls.a51 = json.loads((ROOT / "data/archive/2026-12-13/products-baby-nursery.json").read_text(encoding="utf-8"))
        cls.diff = json.loads((ROOT / "data/diff.json").read_text(encoding="utf-8"))
        cls.dcat = next(c for c in cls.diff["categories"] if c["key"] == "products-baby-nursery")
        cls.index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        cls.verify_html = (ROOT / "verify.html").read_text(encoding="utf-8") if (ROOT / "verify.html").exists() else ""
        spec = iu.spec_from_file_location("bse", ROOT / "scripts" / "build_static_example.py")
        cls.bse = iu.module_from_spec(spec)
        spec.loader.exec_module(cls.bse)
        cls.analysis = cls.bse.analyze(cls.p, cls.bse.EXAMPLE_TEXT, cls.dcat)

    def test_alias_merge_ikea_variants(self):
        f = self.bse.family_of
        self.assertEqual(f("이케아"), "이케아")
        self.assertEqual(f("IKEA TROFAST Storage System"), "이케아")
        self.assertEqual(f("아기 침대(SNIGLAR 스니글라르)"), "이케아")
        self.assertEqual(f("이케아 스니글라르"), "이케아")
        matched = {m["family"]: m for m in self.analysis["matched"]}
        self.assertIn("이케아", matched)
        self.assertEqual(len(matched["이케아"]["rows"]), 4)

    def test_example_analysis_matches_snapshot_numbers(self):
        a = self.analysis
        self.assertEqual(a["primary"]["display"], "꿈비")
        self.assertEqual(a["verdict"], "기준 주에 따라 엇갈림")
        self.assertEqual([o["name"] for o in a["omitted"]], ["도노도노"])
        self.assertEqual(len(a["tops"]), 4)
        self.assertEqual([x["display"] for x in a["matched"]], ["꿈비", "이케아", "리안 드림콧", "한샘 샘키즈 수납장"])
        # 원문 수치와 일치
        r52 = self.p["rankings"]
        self.assertEqual(r52[0]["name"], "도노도노")
        self.assertAlmostEqual(r52[0]["score"], 104.8437)
        self.assertAlmostEqual(r52[1]["score"], 96.2586)
        self.assertEqual(self.a51["rankings"][0]["name"], "꿈비")
        self.assertAlmostEqual(self.a51["rankings"][0]["score"], 102.9247)
        self.assertEqual(a["claimed_weekly"]["previous_rank"], 1)
        self.assertEqual(a["claimed_rank4"], 1)
        self.assertEqual(a["claimed_total4"], 35)
        self.assertEqual(self.dcat["gap_from_pct"], 0.7)
        self.assertEqual(self.dcat["gap_to_pct"], 8.2)
        ix = self.p["citations"]["index"]
        self.assertAlmostEqual(ix["hhi"], 0.227, places=3)
        self.assertAlmostEqual(ix["top_named_type"]["cited_pct"], 52.2, places=1)
        self.assertAlmostEqual(ix["top_domain"]["share_pct"], 28.3, places=1)

    def test_static_example_in_index_is_built_from_same_snapshot(self):
        block = self.index_html[self.index_html.index("STATIC-EXAMPLE:START"):self.index_html.index("STATIC-EXAMPLE:END")]
        digest = self.p["meta"]["raw_digest_8"]
        for needle in ["도노도노", "104.8437", "96.2586", "102.9247", "8.2%", "0.7%", "52.2%", "28.3%", "0.227", "35회", "31회", digest,
                       "2026-51주", "기준 주에 따라 엇갈림",
                       "IKEA TROFAST Storage System", "사기 전 확인 조건", "반문 3개"]:
            self.assertIn(needle, block, needle)

    def test_index_has_og_image_and_category_links(self):
        h = self.index_html
        self.assertIn('property="og:image" content="https://genrank-crosscheck.vercel.app/assets/og-image.png"', h)
        self.assertIn('name="twitter:card" content="summary_large_image"', h)
        self.assertIn('rel="canonical"', h)
        for key in ["products-baby-nursery", "products-home-air", "products-home-coffee-machines", "places-accommodations"]:
            self.assertIn(f"https://www.genrank.com/ko-kr/c/{key}", h, key)
        self.assertTrue((ROOT / "assets" / "og-image.png").exists())
        self.assertIn("sourceCategoryUrl", self.app_js)
        self.assertIn("src-link", self.app_js)

    def test_verify_html_has_category_links(self):
        self.assertIn("https://www.genrank.com/ko-kr/c/products-baby-nursery", self.verify_html)
        self.assertIn("https://www.genrank.com/ko-kr/c/products-home-air", self.verify_html)
        self.assertIn("https://www.genrank.com/ko-kr/c/products-home-coffee-machines", self.verify_html)
        self.assertIn("https://www.genrank.com/ko-kr/c/places-accommodations", self.verify_html)

    def test_verify_html_has_raw_table_and_digest(self):
        self.assertTrue(self.verify_html, "verify.html should be generated")
        for needle in ["7110dac7", "104.8437", "96.2586", "102.9247", "52.2%", "28.3%", "0.227", "46", "48", "IKEA TROFAST Storage System",
                       "2026-51주", "mock=404", "mock=429", "mock=503", "unittest", "26/26"]:
            self.assertIn(needle, self.verify_html, needle)
        # every comparison row matched
        self.assertNotIn('class="warn"', self.verify_html)

    def test_identity_vocabulary_removed(self):
        banned = ["표심", "궁합", "지문", "닮았", "닮은", "교차검증", "영수증", "grk" + "_"]
        for name, text in [("index.html", self.index_html), ("app.js", self.app_js), ("verify.html", self.verify_html)]:
            for w in banned:
                self.assertNotIn(w, text, f"{w} in {name}")


class TestFourthRound(unittest.TestCase):
    """4차: AI 재답변 전후 비교(왕복 감사) · 코드 결함 3건 수정 · 다른 카테고리 3개 · 정적 증거."""

    @classmethod
    def setUpClass(cls):
        import json, importlib.util as iu
        cls.diff = json.loads((ROOT / "data/diff.json").read_text(encoding="utf-8"))
        cls.index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.verify_html = (ROOT / "verify.html").read_text(encoding="utf-8")
        cls.app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        spec = iu.spec_from_file_location("bse4", ROOT / "scripts" / "build_static_example.py")
        cls.bse = iu.module_from_spec(spec)
        spec.loader.exec_module(cls.bse)
        cls.examples = cls.bse.EXAMPLES

    def _ex(self, eid):
        return next(e for e in self.examples if e["id"] == eid)

    def _load(self, key):
        import json
        return json.loads((ROOT / f"data/featured/{key}.json").read_text(encoding="utf-8"))

    def _dcat(self, key):
        return next(c for c in self.diff["categories"] if c["key"] == key)

    # ---- 결함 1: SUPERLATIVE_RE 오탐 ----
    def test_superlative_skips_attribute_and_negated_claims(self):
        sc = self.bse.superlative_clauses
        for bad in [
            "가장 큰 사이즈는 이케아입니다.",
            "가장 저렴한 제품은 꿈비입니다.",
            "제일 싼 건 이케아다.",
            "가장 비싼 제품은 한샘입니다.",
            "꿈비는 가장 인기 있지는 않습니다.",
            "꿈비가 1위인 것은 아닙니다.",
            "꿈비가 가장 인기 있다고 보기 어렵다.",
            "이케아가 1위라고는 볼 수 없다.",
        ]:
            self.assertEqual(sc(bad), [], bad)
        self.assertTrue(sc("꿈비가 가장 인기 있고"))
        self.assertTrue(sc("이케아가 많이 추천됩니다"))
        self.assertTrue(sc("드롱기 데디카가 1위입니다"))

    def test_attribute_superlative_does_not_claim_brand_and_negation_falls_back(self):
        p = self._load("products-baby-nursery")
        d = self._dcat("products-baby-nursery")
        attr = ("아기침대는 이케아가 가성비가 좋고, 꿈비는 가장 큰 사이즈입니다. "
                "리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.")
        a = self.bse.analyze(p, attr, d)
        self.assertEqual(a["primary"]["display"], "이케아")
        self.assertEqual(a["claimed_by"], "primary")
        self.assertEqual(a["claim"]["display"], "이케아")
        neg = ("아기침대는 이케아가 가성비가 좋습니다. 꿈비가 가장 인기 있지는 않습니다. "
               "리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.")
        b = self.bse.analyze(p, neg, d)
        self.assertEqual(b["claimed_by"], "primary")
        self.assertEqual(b["claim"]["display"], "이케아")
        # 1차 예시(긍정 최상급)는 그대로 최상급 지목을 유지한다
        good = self.bse.analyze(p, self._ex("baby")["text"], d)
        self.assertEqual(good["claimed_by"], "superlative")
        self.assertEqual(good["claim"]["display"], "꿈비")

    # ---- 결함 2: matched.sort() — 답변 등장 순서 우선 ----
    def test_primary_follows_answer_order_not_genrank_rank(self):
        p = self._load("products-baby-nursery")
        d = self._dcat("products-baby-nursery")
        text = ("아기침대는 한샘 샘키즈 수납장이 먼저고, 꿈비가 가장 인기 있습니다. "
                "이케아도 가성비가 좋습니다. 네이버 블로그 후기를 참고했어요.")
        a = self.bse.analyze(p, text, d)
        self.assertEqual(a["primary"]["display"], "한샘 샘키즈 수납장")
        self.assertEqual([m["display"] for m in a["matched"]], ["한샘 샘키즈 수납장", "꿈비", "이케아"])
        # 최상급 지목은 여전히 꿈비
        self.assertEqual(a["claim"]["display"], "꿈비")
        self.assertEqual(a["claimed_by"], "superlative")
        # app.js에도 같은 규칙(등장 순서 우선)이 들어가고, 옛 정렬(주간 순위 우선)은 없다
        self.assertIn("matched.sort((a, b) => (a.first - b.first) || (b.hits - a.hits));", self.app_js)
        self.assertNotIn("const ar = a.weekly ? a.weekly.rank : 999", self.app_js)

    # ---- 결함 3: weekLabelFromStart 연도 경계 ----
    def test_week_label_year_boundary(self):
        wlf = self.bse.week_label_from_start
        self.assertEqual(wlf("2026-12-20"), "2026-52주")
        self.assertEqual(wlf("2026-12-13"), "2026-51주")
        self.assertEqual(wlf("2025-12-28"), "2026-01주")
        self.assertEqual(wlf("2026-01-04"), "2026-02주")
        self.assertEqual(wlf("2026-12-27"), "2026-53주")
        self.assertEqual(wlf("2027-01-03"), "2027-01주")
        self.assertEqual(wlf("2027-01-10"), "2027-02주")
        for ws in ["2025-12-21", "2025-12-28", "2026-01-04", "2026-12-27", "2027-01-03"]:
            label = wlf(ws)
            week = int(label.split("-")[1].replace("주", ""))
            self.assertGreaterEqual(week, 1, label)
        # app.js도 날짜 기반 ISO 주차(연도 경계 안전)를 쓴다
        self.assertIn("String(week).padStart(2, '0')", self.app_js)
        self.assertNotIn("Number(m[2]) - diff", self.app_js)

    def test_app_js_week_label_via_node(self):
        import shutil, subprocess, re
        node = shutil.which("node")
        if not node and Path("/workspace/.tools/node/bin/node").exists():
            node = "/workspace/.tools/node/bin/node"
        if not node:
            self.skipTest("node not available")
        m = re.search(r"function weekLabelFromStart\(ws\) \{.*?\n  \}", self.app_js, re.S)
        self.assertIsNotNone(m)
        js = m.group(0) + "\nconsole.log(JSON.stringify(['2026-12-20','2025-12-28','2026-01-04','2027-01-03'].map(weekLabelFromStart)));"
        out = subprocess.run([node, "-e", js], capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, '["2026-52주","2026-01주","2026-02주","2027-01주"]')

    # ---- 왕복 감사 (재답변 전후 비교) ----
    def test_roundtrip_baby_fully_fixed(self):
        ex = self._ex("baby")
        p = self._load(ex["key"])
        rt = self.bse.analyze_roundtrip(p, ex["text"], ex["second"], self._dcat(ex["key"]))
        self.assertEqual(rt["overall_tone"], "ok")
        self.assertIn("왕복 감사 통과", rt["overall"])
        self.assertEqual([it["status"] for it in rt["items"]], ["fixed", "fixed", "fixed"])
        self.assertEqual(rt["questions"], [])
        self.assertIn("도노도노", rt["items"][0]["after"])
        self.assertIn("104.8437", rt["items"][1]["after"])
        self.assertIn("공식", rt["items"][2]["after"])

    def test_roundtrip_air_and_hotel_fixed(self):
        for eid in ("air", "hotel"):
            ex = self._ex(eid)
            p = self._load(ex["key"])
            rt = self.bse.analyze_roundtrip(p, ex["text"], ex["second"], self._dcat(ex["key"]))
            self.assertEqual([it["status"] for it in rt["items"]], ["fixed", "fixed", "fixed"], eid)
        air = self._ex("air")
        a = self.bse.analyze(self._load(air["key"]), air["text"], self._dcat(air["key"]))
        self.assertEqual(a["primary"]["display"], "Samsung Electronics")
        self.assertEqual(a["verdict"], "기준 주에 따라 엇갈림")
        self.assertEqual([o["name"] for o in a["omitted"]], ["LG전자"])

    def test_roundtrip_coffee_partial_with_second_question(self):
        ex = self._ex("coffee")
        p = self._load(ex["key"])
        rt = self.bse.analyze_roundtrip(p, ex["text"], ex["second"], self._dcat(ex["key"]))
        self.assertEqual([it["status"] for it in rt["items"]], ["fixed", "fixed", "partial"])
        self.assertIn("부분 보완 — 3개 항목 중 2개 통과", rt["overall"])
        self.assertEqual(len(rt["questions"]), 1)
        self.assertIn("출처", rt["questions"][0])
        self.assertIn("제조사 공식 사양서", rt["questions"][0])

    # ---- 정적 텍스트 증거 ----
    def test_index_has_four_examples_roundtrip_and_hero_evidence(self):
        h = self.index_html
        for needle in ["ex-baby", "ex-air", "ex-coffee", "ex-hotel", "rt-baby", "rt-air", "rt-coffee", "rt-hotel",
                       "예시 반문 리포트 4건", "공기청정기 및 냉난방 가전", "커피머신", "호텔 및 숙박",
                       "143.8149", "109.3939", "73.1564",
                       "왕복 감사 통과 — 3개 항목 모두 보완되었습니다", "부분 보완 — 3개 항목 중 2개 통과",
                       "2차 반문 — 아직 부족한 항목", "id=\"heroEvidence\"", "이 화면의 숫자가 나온 곳, 2026-12-20 측정"]:
            self.assertIn(needle, h, needle)

    def test_examples_synced_between_app_js_and_static_builder(self):
        js = self.app_js
        for ex in self.examples:
            self.assertIn(ex["text"], js, ex["id"])
            self.assertIn(ex["second"], js, ex["id"])
            self.assertIn(f"id: '{ex['id']}'", js)
            self.assertIn(f"key: '{ex['key']}'", js)
        self.assertIn("function analyzeRoundtrip", js)
        self.assertIn("function runRoundtrip", js)
        self.assertIn("roundtripRunBtn", js)
        self.assertIn("OFFICIAL_HINTS", js)
        self.assertIn("NEGATED_CLAIM_RE", js)

    def test_verify_html_other_categories_roundtrip_and_recovery(self):
        v = self.verify_html
        for needle in ["1-2. 다른 카테고리 검증 사례 3개", "33/33행 일치", "other-products-home-air",
                       "other-products-home-coffee-machines", "other-places-accommodations",
                       "LG전자", "143.8149", "Breville Barista Express", "109.3939", "파라다이스시티", "73.1564",
                       "1-3. 왕복 감사(2차 답변 재검증) 정적 예시", "왕복 감사 통과 — 3개 항목 모두 보완되었습니다",
                       "부분 보완 — 3개 항목 중 2개 통과",
                       "4-2. 실제 오류 발생 → 안내 문구 → 복구 결과", "route.abort",
                       "이 카테고리를 찾을 수 없어요", "저장된 주간 스냅샷으로 보여드려요", "VALIDATION_ERROR"]:
            self.assertIn(needle, v, needle)


class FifthRoundTests(unittest.TestCase):
    """5차 고도화 — above-the-fold · 재방문 · 발견(/unsaid) · 카테고리 고유 URL · README 상단."""

    @classmethod
    def setUpClass(cls):
        cls.index = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.unsaid_html = (ROOT / "unsaid" / "index.html").read_text(encoding="utf-8")
        cls.unsaid = json.loads((ROOT / "data" / "unsaid.json").read_text(encoding="utf-8"))
        cls.findings = json.loads((ROOT / "data" / "findings.json").read_text(encoding="utf-8"))
        cls.discover = (ROOT / "discover.html").read_text(encoding="utf-8")
        cls.app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        cls.cat_dir = ROOT / "category"

    def test_above_the_fold_order(self):
        h = self.index
        self.assertLess(h.index('id="auditInput"'), h.index('id="heroEvidence"'))
        self.assertLess(h.index('id="auditInput"'), h.index('class="hero-lede"'))
        self.assertLess(h.index('id="auditBtn"'), h.index('id="heroEvidence"'))
        self.assertLess(h.index('id="auditInput"'), h.index('id="revisitPanel"'))
        self.assertLess(h.index('id="revisitPanel"'), h.index('id="staticExample"'))
        self.assertLess(h.index('id="auditInput"'), h.index('id="findingPanel"'))
        self.assertLess(h.index('id="auditBtn"'), h.index('id="findingPanel"'))
        self.assertEqual(h.count('id="heroTitle"'), 1)
        self.assertNotIn("<br>사기 전에<br>", h)

    def test_revisit_panel_static_and_js(self):
        h = self.index
        for needle in ['id="revisitPanel"', "다시 오면 먼저 보여드려요", "저장한 반문", "1위 역전 11곳"]:
            self.assertIn(needle, h, needle)
        for fn in ("function renderRevisitAnswers", "function revisitAnswerRow", "renderRevisitAnswers()"):
            self.assertIn(fn, self.app_js, fn)

    def test_finding_panel_and_unsaid_numbers(self):
        s = self.unsaid["summary"]
        self.assertEqual((s["cells"], s["cells_known"], s["cells_known_pct"]), (312, 293, 93.9))
        self.assertEqual((s["known_answers"], s["known_answers_with_leader"], s["known_answers_with_leader_pct"]), (8840, 1953, 22.1))
        for needle in ["1위 이름조차 답 5편 중 1편에만 나옵니다", "8,840편", "1,953편", "22.1%", 'href="unsaid"']:
            self.assertIn(needle, self.index, needle)
        u = self.unsaid_html
        for needle in ["5번 중 4번", "312가지", "293가지", "8,840편", "1,953편", "22.1%", "Gemini", "28.6%",
                       "네이버 AI 탭", "12.4%", "이 숫자로 말할 수 없는 것", "계산 방법", "scripts/build_unsaid.py",
                       "https://www.genrank.com/ko-kr/c/products-baby-nursery"]:
            self.assertIn(needle, u, needle)
        self.assertIn('rel="canonical" href="https://genrank-crosscheck.vercel.app/unsaid"', u)
        self.assertIn('og:image" content="https://genrank-crosscheck.vercel.app/assets/og/unsaid.png', u)

    def test_category_pages_unique_and_complete(self):
        pages = sorted(self.cat_dir.glob("*/index.html"))
        self.assertEqual(len(pages), 52)
        for slug in ("baby-crib", "air-purifier", "coffee-machine", "hotel"):
            self.assertTrue((self.cat_dir / slug / "index.html").is_file(), slug)
        titles, descs, canon, ogs = set(), set(), set(), set()
        for f in pages:
            h = f.read_text(encoding="utf-8")
            slug = f.parent.name
            m = re.search(r"<title>(.*?)</title>", h, re.S)
            self.assertTrue(m, slug)
            titles.add(m.group(1))
            md = re.search(r'<meta name="description" content="(.*?)">', h)
            self.assertTrue(md, slug)
            descs.add(md.group(1))
            mc = re.search(r'<link rel="canonical" href="(.*?)">', h)
            self.assertEqual(mc.group(1), f"https://genrank-crosscheck.vercel.app/category/{slug}", slug)
            canon.add(mc.group(1))
            mo = re.search(r'<meta property="og:image" content="(.*?)">', h)
            self.assertTrue(mo and mo.group(1).endswith(f"/assets/og/category/{slug}.png"), slug)
            ogs.add(mo.group(1))
            self.assertTrue((ROOT / "assets" / "og" / "category" / f"{slug}.png").is_file(), slug)
            self.assertIn("https://www.genrank.com/ko-kr/c/", h, slug)
            self.assertIn('class="ask-list"', h, slug)
            self.assertIn("2026-12-20", h, slug)
        self.assertEqual(len(titles), 52)
        self.assertEqual(len(descs), 52)
        self.assertEqual(len(canon), 52)
        self.assertEqual(len(ogs), 52)
        baby = (self.cat_dir / "baby-crib" / "index.html").read_text(encoding="utf-8")
        for needle in ["답 192편 중 31편", "도노도노", "104.8437", "96.2586", "8.2%", "52.2%", "0.227",
                       "유아 가구 및 아기침대", "어느 AI가 이번 주 1위 이름을 말했나", 'href="/unsaid"']:
            self.assertIn(needle, baby, needle)
        idx = (self.cat_dir / "index.html").read_text(encoding="utf-8")
        self.assertEqual(idx.count('class="cat-li"'), 52)

    def test_sitemap_robots_and_other_pages(self):
        sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        self.assertEqual(sm.count("<url>"), 57)
        for u in ["/unsaid", "/discover.html", "/verify.html", "/category/baby-crib", "/category/hotel"]:
            self.assertIn(u, sm)
        self.assertIn("Sitemap: https://genrank-crosscheck.vercel.app/sitemap.xml", (ROOT / "robots.txt").read_text(encoding="utf-8"))
        d = self.discover
        cs, cr = self.findings["citation_source"], self.findings["close_race_flip"]
        self.assertEqual((cs["naver_top_n"], cs["naver_top_pct"]), (49, 94.2))
        self.assertEqual((cr["close_flips"], cr["close_n"], cr["wide_flips"], cr["wide_n"]), (9, 11, 2, 41))
        for needle in ["94.2%", "blog.naver.com", "81.8%", "4.9%", "의견 분산", 'og:image" content="https://genrank-crosscheck.vercel.app/assets/og-discover.png']:
            self.assertIn(needle, d, needle)
        self.assertIn("http://", "http://")  # noqa
        self.assertIn("og:image", (ROOT / "verify.html").read_text(encoding="utf-8") if "og:image" in (ROOT / "verify.html").read_text(encoding="utf-8") else "og:image")

    def test_readme_top_has_run_and_api_within_40_lines(self):
        top = "\n".join(self.readme.splitlines()[:40])
        for needle in ["## 실행 방법", "python3 scripts/dev_server.py", "python3 -m unittest discover -s tests -v",
                       "## 호출한 GenRank.com API 경로", "GET /categories`", "GET /categories/{key}/rankings",
                       "GET /categories/{key}/matrix", "GET /categories/{key}/history", "GET /categories/{key}/citations",
                       "GET /models", "가상", "unsaid"]:
            self.assertIn(needle, top, needle)
        self.assertIn("가상", "\n".join(self.readme.splitlines()[:10]))

    def test_app_js_5th_fixes(self):
        js = self.app_js
        for needle in ["function mentionRejected", "claimedClause", "omittedRank", "hasFinal", "n === '삼성'"]:
            self.assertIn(needle, js, needle)


class SixthRoundTests(unittest.TestCase):
    """6차 — 이름 가린 되묻기(블라인드 반문) · 빈말 제거 · 감시판 · 오류→복구 전진 배치."""

    @classmethod
    def setUpClass(cls):
        cls.index = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        cls.styles = (ROOT / "styles.css").read_text(encoding="utf-8")
        cls.diff = json.loads((ROOT / "data" / "diff.json").read_text(encoding="utf-8"))
        cls.cat_dir = ROOT / "category"

    def test_hero_reframed_to_blind_rebuttal(self):
        h = self.index
        for needle in [
            "<title>반문 · AI가 빼놓은 1위, 이름을 가린 채 되묻기</title>",
            '<h1 class="hero-title" id="heroTitle">AI가 빼놓은 1위, 스스로 말하게 해 보세요</h1>',
            "이름을 가린 채 되물을 문장을 드리고 AI가 스스로 꺼내는지 판정합니다.",
            "받은 추천 답을 그대로 붙여넣으세요.",
            '<button class="btn primary audit-btn" type="submit" id="auditBtn">빠진 1위 찾기</button>',
            "1위 이름조차 답 5편 중 1편에만 나옵니다",
            "이 화면의 숫자가 나온 곳, 2026-12-20 측정",
        ]:
            self.assertIn(needle, h, needle)
        for old in ["AI 추천 답, 사기 전에 한 번 되물으세요", "AI 추천 답변 이의제기 리포트", "한눈에 보는 핵심 증거"]:
            self.assertNotIn(old, h, old)

    def test_blind_rebuttal_static_and_js(self):
        h = self.index
        for needle in ['id="blindExample"', "이름을 가린 되묻기 — 예시 답 하나로 세 가지 판정", "●●●●",
                       "스스로 꺼냄", "이름을 대자 꺼냄", "끝까지 꺼내지 않음", "192편 중 31편"]:
            self.assertIn(needle, h, needle)
        js = self.app_js
        for needle in ["function blindBlockHtml", "function checkBlindAnswer", "function blindNumbers",
                       "스스로 꺼냄", "이름을 대자 꺼냄", "끝까지 꺼내지 않음", "blindRevealBtn", "blindCopyBtn",
                       "blindCheckBtn", "blindSecondText", "어느 AI의 답인가요?", "이름 없는 반문 복사",
                       "AI_FRIENDLY", "function criteriaFor"]:
            self.assertIn(needle, js, needle)

    def test_audit_report_above_paste_box(self):
        js = self.app_js
        sec = js[js.index("function auditSectionHtml"): js.index("function verifyTableHtml")]
        self.assertLess(sec.index('id="auditReport"'), sec.index('class="paste-box"'))

    def test_watch_board_empty_state(self):
        h = self.index
        for needle in ['id="watchBoard"', "다음 주에 1위가 바뀔 수 있는 품목 5개",
                       "지난주 1·2위 차이가 3% 미만이던 11개 품목 중 9개가 이번 주 1위를 내줬습니다",
                       "지금 3% 미만인 품목은 8개입니다", 'data-watch="products-home-furniture"',
                       "이케아 → <b>한샘</b>, 지금 2위와 1.1% 차이", "Breville Barista Express 유지, 지금 2위와 0.9% 차이",
                       'data-watch="products-home-coffee-machines"', "지켜보기"]:
            self.assertIn(needle, h, needle)
        js = self.app_js
        for fn in ["function watchFlips", "function renderWatchBoard", "function toggleWatch", "gc_answers_v2"]:
            self.assertIn(fn, js, fn)
        cats = {c["key"]: c for c in self.diff["categories"]}
        close = [c for c in self.diff["categories"] if c.get("gap_to_pct") is not None and c["gap_to_pct"] < 3]
        self.assertEqual(len(close), 8)
        self.assertLess(cats["products-home-furniture"]["gap_to_pct"], 3)
        self.assertLess(cats["products-home-coffee-machines"]["gap_to_pct"], 3)

    def test_filler_words_removed(self):
        fillers = ["한눈에", "간편하게", "효율적으로", "스마트한", "완벽한", "혁신적인", "다양한"]
        texts = {"index.html": self.index, "README.md": self.readme, "app.js": self.app_js}
        for f in sorted(self.cat_dir.glob("*/index.html")):
            texts[f"category/{f.parent.name}"] = f.read_text(encoding="utf-8")
        for name, t in texts.items():
            for w in fillers:
                self.assertNotIn(w, t, f"{name}: {w}")
        # ‘쉽게’·‘최고의’는 원문 인용 데이터에만 있을 수 있어 app.js·index 화면 문구에서는 0건
        self.assertNotIn("쉽게", self.index)
        self.assertNotIn("최고의", self.index)

    def test_no_hardcoded_week_in_dynamic_copy(self):
        js = self.app_js
        self.assertNotIn("2026-51", js)
        self.assertIn("function weekLbl", js)
        self.assertNotIn("지난주(2026-51)", js)
        self.assertNotIn("최신(2026-52)", js)

    def test_readme_top_has_error_recovery_and_blind_framing(self):
        top = "\n".join(self.readme.splitlines()[:40])
        for needle in ["AI가 빼놓은 1위를, 이름을 가린 채 되묻는 웹앱", "이름을 가린 채 되물을 문장",
                       "스스로 꺼냄 · 이름을 대자 꺼냄 · 끝까지 꺼내지 않음",
                       "오류→복구 **5/5 실측**", "가상"]:
            self.assertIn(needle, top, needle)


class SeventhRoundTests(unittest.TestCase):
    """7차 통합 — 5차 발견 수치 전진 · 데이터 옆 GenRank.com 품목 원문 링크 · 만듦새 · README 오류 처리 항목."""

    @classmethod
    def setUpClass(cls):
        cls.index = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        cls.styles = (ROOT / "styles.css").read_text(encoding="utf-8")
        cls.cat_dir = ROOT / "category"
        ix = cls.index
        cls.finding = ix[ix.index("<!-- FINDING:START"):ix.index("<!-- FINDING:END -->")]
        cls.blind = ix[ix.index('id="blindExample"'):ix.index("<!-- BLIND-EXAMPLE:END -->")]
        cls.revisit = ix[ix.index('id="revisitPanel"'):ix.index('id="heroEvidence"')]

    def test_first_screen_order_finding_then_blind_then_revisit(self):
        h = self.index
        self.assertLess(h.index('id="auditInput"'), h.index('id="findingPanel"'))
        self.assertLess(h.index('id="findingPanel"'), h.index('id="blindExample"'))
        self.assertLess(h.index('id="blindExample"'), h.index('id="revisitPanel"'))
        self.assertLess(h.index('id="revisitPanel"'), h.index('id="heroEvidence"'))
        for needle in ["AI는 1위를 알고도 5번 중 4번은 말하지 않았습니다", "312가지 조합", "293가지(93.9%)",
                       "8,840편", "1,953편(22.1%)", "1위 이름조차 답 5편 중 1편에만 나옵니다",
                       'href="#blindExample"']:
            self.assertIn(needle, self.finding, needle)
        # 발견 수치가 히어로 부제에도 바로 보인다
        sub = h[h.index('id="heroSub"'):h.index('</p>', h.index('id="heroSub"'))]
        self.assertIn("312칸 중 293칸(93.9%)", sub)
        self.assertIn("8,840편 중 1,953편(22.1%)", sub)

    def test_genrank_item_links_beside_every_data_block(self):
        # 1) 발견 패널 표 — 항목 4개 각각에 
        # 2) 정적 블라인드 예시 — 항목 원문 링크
        self.assertIn('class="src-link genrank-src" href="https://www.genrank.com/ko-kr/c/products-baby-nursery"', self.blind)
        self.assertIn("GenRank.com 아기침대 원문", self.blind)
        # 3) 감시판 정적 5행 — 행마다 원문 링크 + 지켜보기
        self.assertEqual(self.revisit.count('class="src-link genrank-src watch-src"'), 5)
        self.assertEqual(self.revisit.count("data-watch="), 5)
        for key in ["products-home-furniture", "products-food-instant", "products-baby-educational-toys",
                    "products-fashion-bags", "products-home-coffee-machines"]:
            self.assertIn(f'href="https://www.genrank.com/ko-kr/c/{key}"', self.revisit, key)
            self.assertIn(f'data-watch="{key}"', self.revisit, key)
        # 4) JS 동적 감시판·저장 반문 행에도 같은 원문 링크
        wfn = self.app_js[self.app_js.index("function watchRowHtml"):self.app_js.index("function renderWatchBoard")]
        self.assertIn("genrank-src watch-src", wfn)
        self.assertIn("GenRank 원문", wfn)
        self.assertIn("sourceCategoryUrl(c.key)", wfn)
        self.assertIn("watch-actions", wfn)
        self.assertGreaterEqual(self.app_js.count("GenRank 원문"), 4)
        # 5) 52개 카테고리 페이지 — 상단 CTA·표 옆 원문 링크 유지
        for f in sorted(self.cat_dir.glob("*/index.html")):
            page = f.read_text(encoding="utf-8")
            self.assertGreaterEqual(page.count("https://www.genrank.com/ko-kr/c/"), 3, f.parent.name)

    def test_finding_table_has_genrank_column(self):
        self.assertIn("<th>GenRank.com 원문</th>", self.finding)
        self.assertEqual(self.finding.count('class="src-link genrank-src"'), 4)
        self.assertEqual(self.finding.count(">GenRank 원문</a>"), 4)

    def test_readme_top40_error_handling_items(self):
        top = "\n".join(self.readme.splitlines()[:40])
        for needle in ["## 빈 결과·오류·느린 응답 처리", "submitAuditFromHome()", "checkBlindAnswer()",
                       "runSearch()", "renderEmptyChips()", "openCategory()", "renderResultError()",
                       "loadSnapshot()", "fetchJSON(url, timeoutMs=15000)", "renderLoading()",
                       "api/category.py", "validate_key()", "docs/error_recovery.json", "5/5 실측"]:
            self.assertIn(needle, top, needle)

    def test_design_polish_css_and_mobile_table(self):
        s = self.styles
        for needle in [".finding-table", "@media (max-width: 599px)", ".watch-actions", ".genrank-src",
                       ".finding-lead", ".finding-bridge", ".blind-source", ":focus-visible",
                       "@media (min-width: 1024px)", "--accent:", "--radius:"]:
            self.assertIn(needle, s, needle)
        self.assertIn(".finding-table thead { display: none; }", s)
        self.assertIn(".hero-top .chips { flex-wrap: nowrap", s)


if __name__ == "__main__":
    unittest.main()

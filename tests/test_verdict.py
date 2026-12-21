"""Unit tests for the cross-check verdict logic (api/category.py).

Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import importlib.util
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


if __name__ == "__main__":
    unittest.main()

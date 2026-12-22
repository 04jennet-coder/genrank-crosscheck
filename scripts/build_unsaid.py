#!/usr/bin/env python3
"""'알고도 말하지 않은 1위' 계산 → data/unsaid.json (API 호출 0회).

입력  data/featured/{key}.json   이번 주 스냅샷 (rankings, matrix)
      data/diff.json             지난주 1위 이름
출력  data/unsaid.json           요약 1개 + 카테고리별 1줄 (첫 화면 문장, /unsaid 표, 재방문 비교에 공용)

정의
  칸           카테고리 1개 × AI 1곳 (52 × 6 = 312칸)
  말한 적 있음  matrix.rows[1위].cells[AI].mentions >= 1 (최근 4주)
  등장률        1위 이름이 나온 답 ÷ 받은 답. '말한 적 있는 칸'만 모아 계산한다.
실행  python3 scripts/build_unsaid.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def pct(a: int, b: int) -> float:
    return round(100.0 * a / b, 1) if b else 0.0


def build() -> dict:
    prev = {c["key"]: c for c in json.loads((DATA / "diff.json").read_text(encoding="utf-8"))["categories"]}
    cats, ais, week, window, method = [], None, None, None, None
    for f in sorted((DATA / "featured").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        m, rk = d["matrix"], d["rankings"]
        lead = rk[0]
        row = next((r for r in m["rows"] if r["id"] == lead["id"]), None)
        if row is None:            # 1위가 matrix 상위 50 밖이면 계산하지 않고 드러낸다
            raise SystemExit("leader not in matrix: %s" % d["category"]["key"])
        ais = ais or [{"id": s["model_id"], "name": s["name"]} for s in m["surfaces"]]
        assert [s["model_id"] for s in m["surfaces"]] == [a["id"] for a in ais], "AI 순서가 카테고리마다 다름"
        week, window, method = d["week"]["week_start"], m["window"], d["week"]["methodology_version"]
        p = prev.get(d["category"]["key"]) or {}
        cats.append({
            "key": d["category"]["key"], "name": d["category"]["name_ko"],
            "leader": lead["name"], "score": lead["score"],
            "second": rk[1]["name"], "gap": round(100 * (lead["score"] - rk[1]["score"]) / lead["score"], 1),
            "said": row["mentions"], "asked": row["trials"],
            "said_sum": sum(row["mentions"]), "asked_sum": sum(row["trials"]),
            "prev_leader": p.get("leader_from"), "prev_gap": p.get("gap_from_pct"),
            "top10": [r["name"] for r in rk],
        })
    cells = [(s, a) for c in cats for s, a in zip(c["said"], c["asked"])]
    known = [(s, a) for s, a in cells if s >= 1]
    S, A = sum(s for s, _ in cells), sum(a for _, a in cells)
    ks, ka = sum(s for s, _ in known), sum(a for _, a in known)
    by_ai = []
    for i, ai in enumerate(ais):
        s, a = sum(c["said"][i] for c in cats), sum(c["asked"][i] for c in cats)
        by_ai.append({**ai, "said": s, "asked": a, "pct": pct(s, a), "never": sum(c["said"][i] == 0 for c in cats)})
    return {
        "source": "GenRank.com", "week_start": week, "window": window, "methodology_version": method,
        "summary": {
            "categories": len(cats), "cells": len(cells), "cells_known": len(known), "cells_known_pct": pct(len(known), len(cells)),
            "answers": A, "answers_with_leader": S, "answers_with_leader_pct": pct(S, A),
            "known_answers": ka, "known_answers_with_leader": ks, "known_answers_with_leader_pct": pct(ks, ka),
            "categories_leader_in_under_half": sum(2 * c["said_sum"] < c["asked_sum"] for c in cats),
        },
        "ais": by_ai, "categories": cats,
    }


if __name__ == "__main__":
    out = build()
    (DATA / "unsaid.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    s = out["summary"]
    print("측정 주 %s · 방법론 v%s · 최근 4주 %s ~ %s" % (out["week_start"], out["methodology_version"], out["window"]["from_week"], out["window"]["to_week"]))
    print("%d칸 중 %d칸(%.1f%%)에서 AI가 이번 주 1위를 한 번 이상 말함" % (s["cells"], s["cells_known"], s["cells_known_pct"]))
    print("그 칸들의 답 %s편 중 1위 이름이 나온 답 %s편 = %.1f%%" % (format(s["known_answers"], ","), format(s["known_answers_with_leader"], ","), s["known_answers_with_leader_pct"]))
    print("전체 답 %s편 중 %s편 = %.1f%% · 1위가 절반도 못 나온 카테고리 %d/%d" % (format(s["answers"], ","), format(s["answers_with_leader"], ","), s["answers_with_leader_pct"], s["categories_leader_in_under_half"], s["categories"]))
    for a in out["ais"]:
        print("  %-22s 등장 %4d/%4d = %4.1f%%  한 번도 말 안 한 카테고리 %d" % (a["name"], a["said"], a["asked"], a["pct"], a["never"]))
    print("unsaid.json %d bytes" % (DATA / "unsaid.json").stat().st_size)

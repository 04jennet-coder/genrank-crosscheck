#!/usr/bin/env python3
"""질문별 답에서 이름을 세어 data/questions/<품목>.json과 summary.json을 만든다.

    export GENRANK_API_KEY=...            # 또는 .env.local
    python3 scripts/build_questions.py    # 품목 52개, 호출 한도 약 440건(질문 1개가 1건으로 차감)

쓰는 경로 2개:
    GET /categories/{key}/questions?language=ko&limit=8     품목마다 AI에게 물은 질문
    GET /questions/results?language=ko&slugs=a,b,...        질문별 AI 답과 최근 4주 언급 수(cells_4w)

화면에는 순위 대신 편수(답 24편 중 N편)를 쓴다. 이 응답에는 GenRank.com의 질문별 순위가 없어서,
편수로 줄을 세우면 GenRank.com 질문 화면의 순위와 어긋날 수 있다.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "questions"
PLACE_PREFIX = ("places-", "services-", "software-")
MIN_SAID = 2      # 답 1편에만 나온 이름은 우연일 수 있어 그 질문의 이름으로 보지 않는다


def load_snapshot_module():
    spec = importlib.util.spec_from_file_location("build_snapshot", ROOT / "scripts" / "build_snapshot.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.API_BASE = os.environ.get("GENRANK_API_BASE", mod.API_BASE)
    return mod


def count_names(result: dict) -> tuple[list[dict], int]:
    """질문 하나의 cells_4w를 이름별 편수로 더한다."""
    names = {e["id"]: e["name"] for e in result.get("entities") or []}
    said, rank_sum, trials = collections.Counter(), collections.Counter(), collections.Counter()
    for c in (result.get("cells_4w") or {}).get("cells") or []:
        m = c.get("mentions") or 0
        said[c["entity_id"]] += m
        rank_sum[c["entity_id"]] += m * (c.get("mean_rank") or 99)
        trials[c["model_id"]] = max(trials[c["model_id"]], c.get("trials") or 0)
    of = sum(trials.values())
    order = sorted((e for e in said if said[e] >= MIN_SAID and e in names), key=lambda e: (-said[e], rank_sum[e] / said[e], names[e]))
    return [{"name": names[e], "said": said[e], "of": of} for e in order], of


def mixed_names(result: dict, rows: list[dict], slug: str) -> list[list[str]]:
    """이번 주 답마다 섞인 이름을 찾는다. 기준은 split.js와 같다:
    물은 질문에서 많이 나온 10개 안(3편 이상)이 아니면서, 같은 품목의 다른 질문에서 더 많이 나온 이름."""
    here = {n["name"]: (i, n["said"]) for q in rows if q["slug"] == slug for i, n in enumerate(q["names"])}
    away = collections.Counter()
    for q in rows:
        if q["slug"] != slug:
            for n in q["names"]:
                away[n["name"]] = max(away[n["name"]], n["said"])
    out = []
    for r in result.get("responses") or []:
        names = [e["name"] for e in r.get("entities") or []]
        out.append([n for n in names if not (here.get(n, (99, 0))[0] < 10 and here[n][1] >= 3) and away[n] > here.get(n, (99, 0))[1]])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="쉼표로 나눈 품목 key만 받기(시험용)")
    args = ap.parse_args()
    bs = load_snapshot_module()
    bs.load_local_env()
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        print("GENRANK_API_KEY가 없습니다. .env.local에 넣거나 export 해 주세요.", file=sys.stderr)
        return 1
    api = bs.Api(key)
    keys = args.only.split(",") if args.only else list(bs.FEATURED)

    listed = {}
    for k in keys:
        qs = api.get(f"/categories/{k}/questions", {"language": "ko", "limit": "8"}).get("questions") or []
        listed[k] = [{"slug": q["slug"], "text": q["text"]} for q in qs if q.get("status", "active") == "active"]
    slugs = list(dict.fromkeys(q["slug"] for qs in listed.values() for q in qs))
    results = {}
    for i in range(0, len(slugs), 50):
        body = api.get("/questions/results", {"language": "ko", "slugs": ",".join(slugs[i:i + 50])}, timeout=90.0)
        results.update({r["question"]["slug"]: r for r in body.get("results") or []})
        if body.get("missing"):
            print("  답이 없는 질문:", ", ".join(map(str, body["missing"])))

    OUT.mkdir(parents=True, exist_ok=True)
    s = collections.Counter()
    examples = []
    for k, qs in listed.items():
        feat = json.loads((ROOT / "data" / "featured" / f"{k}.json").read_text(encoding="utf-8"))
        overall = feat["rankings"][0]["name"]
        rows, said_in = [], collections.defaultdict(dict)
        for q in qs:
            if q["slug"] not in results:
                continue
            names, of = count_names(results[q["slug"]])
            rows.append({**q, "of": of, "names": names})
            for n in names:
                said_in[n["name"]][q["slug"]] = n["said"]
        if not rows:
            continue
        week = results[rows[0]["slug"]]["week_start"]
        nxt = (date.fromisoformat(week) + timedelta(days=7)).isoformat()
        for q in rows:
            s["questions"] += 1
            s["overall_first"] += bool(q["names"]) and q["names"][0]["said"] == said_in[overall].get(q["slug"], -1)
            for r, mix in zip(results[q["slug"]].get("responses") or [], mixed_names(results[q["slug"]], rows, q["slug"])):
                if r.get("entities"):
                    s["answers"] += 1
                    s["answers_mixed"] += bool(mix)
                    if mix and len(examples) < 40:
                        examples.append({"category": k, "asked": q["text"], "model": r.get("model_id"), "mixed": ", ".join(mix)})
        s["leader_said"] += sum(said_in[overall].values())
        s["leader_said_top_question"] += max(said_in[overall].values() or [0])
        s["categories"] += 1
        doc = {"source": "GenRank.com", "key": k, "name": feat["category"]["name_ko"], "kind": "place" if k.startswith(PLACE_PREFIX) else "goods",
               "overall": overall, "week_start": week, "week_label": feat["week"]["week_label"], "next_week_start": nxt,
               "basis": "GET /questions/results의 cells_4w(최근 4주)를 이름별로 더한 편수", "questions": rows}
        (OUT / f"{k}.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    pct = lambda a, b: round(100 * s[a] / s[b], 1) if s[b] else None
    summary = {**s, "overall_first_pct": pct("overall_first", "questions"), "answers_mixed_pct": pct("answers_mixed", "answers"),
               "leader_top_question_pct": pct("leader_said_top_question", "leader_said"), "examples": examples}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"품목 {s['categories']}개, 질문 {s['questions']}개, 호출 {api.calls}번")
    print(f"종합 1위가 그 질문에서도 가장 많이 나온 질문: {s['overall_first']}개({summary['overall_first_pct']}%)")
    print(f"이름이 나온 답 {s['answers']}편 중 다른 질문의 이름이 섞인 답: {s['answers_mixed']}편({summary['answers_mixed_pct']}%)")
    print(f"종합 1위 이름이 나온 답 중 한 질문에 몰린 몫: {summary['leader_top_question_pct']}%")
    if s["categories"] < len(keys):
        print("받지 못한 품목:", ", ".join(k for k in keys if not listed[k]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

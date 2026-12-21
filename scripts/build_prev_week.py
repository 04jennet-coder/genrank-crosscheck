#!/usr/bin/env python3
"""Archive the previous weekly edition (rankings + citations) for the week-over-week diff.

The GenRank.com API keeps weekly editions of `rankings` and `citations` (selectable
with `week=<week_start>`), while `matrix` always covers the latest four-week window.
So the previous week's archive stores what the API can still return for that week:
the weekly ranking (top 10, with previous_rank) and the citation summary.

Usage (from the repository root):

    export GENRANK_API_KEY=...          # or put it in .env.local (gitignored)
    python3 scripts/build_prev_week.py --week 2026-12-13
    python3 scripts/build_prev_week.py --week 2026-12-13 --only products-baby-nursery,products-baby-strollers

Output:
    data/archive/{week}/{key}.json      week summary (kind = "week-summary")
    data/archive/{week}/index.json      list of archived categories for that week
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_snapshot as bs  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--week", required=True, help="week_start of the edition (Sunday, YYYY-MM-DD)")
    parser.add_argument("--only", default="", help="comma separated category keys (default: all FEATURED)")
    parser.add_argument("--delay", type=float, default=2.1, help="seconds between API calls")
    args = parser.parse_args()

    bs.load_local_env()
    key = __import__("os").environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        sys.exit("GENRANK_API_KEY is not set (env or .env.local)")

    api_mod = bs.load_category_module()
    api = bs.Api(key, delay=args.delay)
    data_dir = ROOT / "data"

    only = [k.strip() for k in args.only.split(",") if k.strip()]
    targets = only or list(bs.FEATURED)

    out_dir = data_dir / "archive" / args.week
    out_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for i, k in enumerate(targets, 1):
        print("[%d/%d] %s @ %s" % (i, len(targets), k, args.week), flush=True)
        rankings = api.get("/categories/%s/rankings" % k, {"language": "ko", "week": args.week, "limit": "10"})
        citations = None
        try:
            citations = api.get("/categories/%s/citations" % k,
                                {"language": "ko", "week": args.week, "limit": "8", "urls": "2"})
        except Exception as err:  # citations may be missing for older weeks
            print("  ! citations failed: %s" % str(err)[:120], flush=True)

        cat = rankings.get("category") or {}
        rows = []
        for r in rankings.get("rankings") or []:
            prev = r.get("previous_rank")
            rows.append({
                "id": r.get("id"),
                "slug": r.get("slug"),
                "name": r.get("name"),
                "rank": r.get("rank"),
                "score": r.get("score"),
                "previous_rank": prev,
                "delta": (prev - r.get("rank")) if (prev is not None and r.get("rank") is not None) else None,
            })
        week_start = rankings.get("week_start") or args.week
        summary = {
            "schema": 1,
            "kind": "week-summary",
            "source": "GenRank.com",
            "week_start": week_start,
            "week_label": api_mod.iso_week_label(week_start),
            "previous_week": rankings.get("previous_week"),
            "methodology_version": rankings.get("methodology_version"),
            "category": {
                "key": cat.get("key") or k,
                "name_ko": cat.get("name_ko"),
                "name_en": cat.get("name_en"),
                "level": cat.get("level"),
                "geo_mode": cat.get("geo_mode"),
            },
            "total_ranked": rankings.get("total"),
            "rankings": rows,
            "citations": api_mod.summarize_citations(citations),
            "meta": {
                "source": "GenRank.com",
                "api_version": api_mod.API_VERSION,
                "provenance": "archive-week",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "note": "이 주의 주간 순위(rankings)와 인용 출처(citations)는 GenRank.com API v2에서 week 파라미터로 그 주차 값을 받아 보관한 것입니다. matrix(4주 창)는 지난 주차 값을 따로 조회할 수 없어 이 파일에는 없습니다.",
            },
        }
        bs.write_json(out_dir / ("%s.json" % k), summary)
        written += 1

    # index of archived weeks / categories (for the front-end)
    idx_path = out_dir / "index.json"
    keys = sorted(p.stem for p in out_dir.glob("*.json") if p.stem != "index")
    bs.write_json(idx_path, {
        "schema": 1,
        "source": "GenRank.com",
        "week_start": args.week,
        "week_label": api_mod.iso_week_label(args.week),
        "kind": "week-summary",
        "count": len(keys),
        "keys": keys,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    })
    print("done: %d categories written, %d API calls" % (written, api.calls))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build data/findings.json — cross-category discoveries only this app can compute.

Reads the 52 featured snapshots (data/featured/*.json) and data/diff.json (2026-51 -> 2026-52)
and derives the numbers behind the "이번 주 52개 카테고리 발견 보고서" (discover.html,
index.html static block, README):

  1. citation_source   — in how many of the 52 categories the most-cited domain is blog.naver.com,
                         and which AI surfaces those citations come from.
  2. close_race_flip  — 51주 1위 격차 < 3% categories vs >= 3%: how many flipped 1위 in 52주.
  3. consensus_grades — how many categories each GenRank verdict grade covers.
  4. flips            — the 11 categories whose 1위 flipped between 2026-51 and 2026-52.

Every number is a count over the same weekly snapshot files the app serves.
Usage: python3 scripts/build_findings.py
"""
from __future__ import annotations

import glob
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "findings.json"

GAP_SHARP_PCT = 3.0  # 51주 1위 격차 기준 (같은 앱의 '판도 변동 주의' 기준과 동일)


def pct(n: int, d: int) -> float:
    return round(100.0 * n / d, 1) if d else 0.0


def main() -> None:
    diff = json.loads((DATA / "diff.json").read_text(encoding="utf-8"))
    cats = diff["categories"]
    n = len(cats)

    # ---- 1. citation source concentration ---------------------------------- #
    files = sorted(glob.glob(str(DATA / "featured" / "*.json")))
    top_domains: Counter[str] = Counter()
    top_share: list[tuple[str, float]] = []
    by_model_naver: dict[str, float] = defaultdict(float)
    by_model_total: dict[str, float] = defaultdict(float)
    model_names: dict[str, str] = {}
    naver_share_cats: list[dict] = []
    for f in files:
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        cit = d.get("citations") or {}
        doms = cit.get("domains") or []
        if not doms:
            continue
        top = doms[0]
        top_domains[top["domain"]] += 1
        for s in (d.get("matrix") or {}).get("surfaces") or []:
            model_names[s["model_id"]] = s.get("name") or s["model_id"]
        for dm in doms:
            for bm in dm.get("by_model") or []:
                by_model_total[bm["model_id"]] += bm.get("responses") or 0
                if dm["domain"] == "blog.naver.com":
                    by_model_naver[bm["model_id"]] += bm.get("responses") or 0
                model_names.setdefault(bm["model_id"], bm["model_id"])
        answers = sum(a.get("cited_answers") or 0 for a in cit.get("answers") or [])
        if answers:
            top_share.append((d["category"]["key"], round(100.0 * top["responses"] / answers, 1)))
        naver_share_cats.append({
            "key": d["category"]["key"],
            "name_ko": d["category"]["name_ko"],
            "domain": top["domain"],
            "responses": top["responses"],
            "cited_answers": answers,
            "share_pct": round(100.0 * top["responses"] / answers, 1) if answers else None,
        })

    naver_top = top_domains.get("blog.naver.com", 0)
    over40 = sorted(
        [c for c in naver_share_cats if c["domain"] == "blog.naver.com" and (c["share_pct"] or 0) >= 40.0],
        key=lambda c: -(c["share_pct"] or 0),
    )
    per_surface = []
    for mid, tot in sorted(by_model_total.items(), key=lambda kv: -kv[1]):
        nv = by_model_naver.get(mid, 0)
        per_surface.append({
            "model_id": mid,
            "name": model_names.get(mid, mid),
            "naver_responses": int(nv),
            "listed_responses": int(tot),
            "share_pct": pct(int(nv), int(tot)),
        })
    citing_surfaces = [s for s in per_surface if s["naver_responses"] > 0]

    # ---- 2. close race -> flip --------------------------------------------- #
    close = [c for c in cats if (c.get("gap_from_pct") or 0) < GAP_SHARP_PCT]
    wide = [c for c in cats if (c.get("gap_from_pct") or 0) >= GAP_SHARP_PCT]
    close_flips = [c for c in close if c.get("flipped")]
    wide_flips = [c for c in wide if c.get("flipped")]
    buckets = []
    for lo, hi, label in [(0, 1, "0~1%"), (1, 3, "1~3%"), (3, 5, "3~5%"), (5, 10, "5~10%"), (10, None, "10% 이상")]:
        b = [c for c in cats if (c.get("gap_from_pct") or 0) >= lo and (hi is None or (c.get("gap_from_pct") or 0) < hi)]
        buckets.append({
            "label": label, "n": len(b), "flips": sum(1 for c in b if c.get("flipped")),
            "flip_pct": pct(sum(1 for c in b if c.get("flipped")), len(b)),
        })

    # ---- 3. verdict grades -------------------------------------------------- #
    grades = Counter(c.get("grade_to") or "—" for c in cats)
    grade_rows = [{"label": k, "n": v} for k, v in grades.most_common()]

    # ---- 4. flips list ------------------------------------------------------ #
    flips = sorted(
        [c for c in cats if c.get("flipped")],
        key=lambda c: -(c.get("gap_to_pct") or 0),
    )
    flip_rows = [{
        "key": c["key"], "name_ko": c["name_ko"],
        "leader_from": c.get("leader_from"), "leader_to": c.get("leader_to"),
        "gap_from_pct": c.get("gap_from_pct"), "gap_to_pct": c.get("gap_to_pct"),
        "text": c.get("text"),
    } for c in flips]

    payload = {
        "schema": 1,
        "source": "GenRank.com",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "week": {"to": diff.get("to_week"), "to_label": diff.get("to_label"), "from": diff.get("from_week"), "from_label": diff.get("from_label")},
        "category_count": n,
        "citation_source": {
            "n": n,
            "naver_top_n": naver_top,
            "naver_top_pct": pct(naver_top, n),
            "other_top": [{"domain": k, "n": v} for k, v in top_domains.most_common() if k != "blog.naver.com"],
            "over40": over40,
            "per_surface": per_surface,
            "citing_surfaces": citing_surfaces,
            "citing_surface_count": len(citing_surfaces),
            "top_share_min": min(s for _, s in top_share) if top_share else None,
            "top_share_max": max(s for _, s in top_share) if top_share else None,
        },
        "close_race_flip": {
            "threshold_pct": GAP_SHARP_PCT,
            "close_n": len(close), "close_flips": len(close_flips), "close_flip_pct": pct(len(close_flips), len(close)),
            "wide_n": len(wide), "wide_flips": len(wide_flips), "wide_flip_pct": pct(len(wide_flips), len(wide)),
            "buckets": buckets,
            "close_flip_names": [c["name_ko"] for c in close_flips],
            "wide_flip_names": [c["name_ko"] for c in wide_flips],
        },
        "consensus_grades": grade_rows,
        "flips": flip_rows,
        "flip_count": len(flip_rows),
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
    print("citation: naver top", naver_top, "/", n, "=%.1f%%" % pct(naver_top, n), "| citing surfaces", len(citing_surfaces))
    print("close race:", len(close_flips), "/", len(close), "vs wide", len(wide_flips), "/", len(wide))
    print("grades:", dict(grades))


if __name__ == "__main__":
    main()

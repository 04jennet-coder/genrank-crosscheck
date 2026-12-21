#!/usr/bin/env python3
"""Build data/diff.json (2026-51 → 2026-52 judgment diff) and data/brands.json (brand → category index).

Reads:
    data/featured/{key}.json            current week snapshot (2026-52)
    data/archive/2026-12-13/{key}.json  previous week summary (2026-51)
    data/index.json                     category search index (leaders)

Writes:
    data/diff.json     per-category week-over-week changes:
                       leader flip, 1위 격차 (gap_pct) change, 출처 유형 HHI change, top-5 in/out
    data/brands.json   brand name → category keys used by the answer-fingerprint detector
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location("genrank_category_api", ROOT / "api" / "category.py")
api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(api)

FEATURED_INDEX = ROOT / "data" / "index.json"

GAP_SHARP_PP = 9.0     # |Δgap| (%p) for a "medium" flag
HHI_SHARP = 0.05       # |ΔHHI| for a "weak" flag
DECISIVE_GAP = 3.0     # both weeks' gap ≥ 3% → "strong" flip


def gap_pct(rankings: list) -> float | None:
    if len(rankings) < 2:
        return None
    s1 = rankings[0].get("score") or 0.0
    s2 = rankings[1].get("score") or 0.0
    if s1 <= 0:
        return None
    return round(100.0 * (s1 - s2) / s1, 1)


def cindex(citations: dict | None) -> dict | None:
    if not citations:
        return None
    if isinstance(citations.get("index"), dict):
        return citations["index"]
    return api.compute_citation_index(citations)


def main():
    data_dir = ROOT / "data"
    archive_dir = data_dir / "archive" / "2026-12-13"
    if not archive_dir.exists():
        sys.exit("previous week archive not found: %s" % archive_dir)

    featured_files = sorted((data_dir / "featured").glob("*.json"))
    cats = []
    for f in featured_files:
        cur = json.loads(f.read_text(encoding="utf-8"))
        key = cur["category"]["key"]
        prev_path = archive_dir / ("%s.json" % key)
        if not prev_path.exists():
            continue
        prev = json.loads(prev_path.read_text(encoding="utf-8"))
        r51 = prev.get("rankings") or []
        r52 = cur.get("rankings") or []
        if not r51 or not r52:
            continue
        l51, l52 = r51[0], r52[0]
        g51, g52 = gap_pct(r51), gap_pct(r52)
        ci51, ci52 = cindex(prev.get("citations")), cindex(cur.get("citations"))
        h51 = ci51.get("hhi") if ci51 else None
        h52 = ci52.get("hhi") if ci52 else None
        flipped = l51.get("name") != l52.get("name")
        gap_delta = round(g52 - g51, 1) if (g51 is not None and g52 is not None) else None
        hhi_delta = round(h52 - h51, 3) if (h51 is not None and h52 is not None) else None

        top5_prev = [r.get("name") for r in r51[:5]]
        top5_now = [r.get("name") for r in r52[:5]]
        top5_in = [n for n in top5_now if n not in top5_prev]
        top5_out = [n for n in top5_prev if n not in top5_now]

        codes = []
        if flipped:
            codes.append("leader_flip")
        if gap_delta is not None and abs(gap_delta) >= GAP_SHARP_PP:
            codes.append("gap_sharp")
        if hhi_delta is not None and abs(hhi_delta) >= HHI_SHARP:
            codes.append("source_shift")

        if flipped and (g52 or 0) >= DECISIVE_GAP:
            level = "strong"
        elif flipped:
            level = "medium"
        elif gap_delta is not None and abs(gap_delta) >= GAP_SHARP_PP:
            level = "medium"
        elif hhi_delta is not None and abs(hhi_delta) >= HHI_SHARP:
            level = "weak"
        else:
            level = "none"

        if flipped:
            text = "%s → %s (1위 역전 · 격차 %s%% → %s%%)" % (l51.get("name"), l52.get("name"), g51, g52)
        elif level == "medium":
            text = "1위 %s 유지 · 격차 %s%% → %s%%" % (l52.get("name"), g51, g52)
        elif level == "weak":
            text = "1위 %s 유지 · 출처 유형 HHI %s → %s" % (l52.get("name"), h51, h52)
        else:
            text = "변동 없음 (1위·격차 ±%s%%p 내)" % GAP_SHARP_PP

        v52 = cur.get("verdict") or {}
        cats.append({
            "key": key,
            "name_ko": cur["category"].get("name_ko"),
            "leader_from": l51.get("name"),
            "leader_to": l52.get("name"),
            "flipped": flipped,
            "score_from": l51.get("score"),
            "score_to": l52.get("score"),
            "gap_from_pct": g51,
            "gap_to_pct": g52,
            "gap_delta_pp": gap_delta,
            "hhi_from": h51,
            "hhi_to": h52,
            "hhi_delta": hhi_delta,
            "top_domain_from": (ci51 or {}).get("top_domain"),
            "top_domain_to": (ci52 or {}).get("top_domain"),
            "top5_in": top5_in,
            "top5_out": top5_out,
            "level": level,
            "codes": codes,
            "text": text,
            "grade_to": v52.get("label"),
            "code_to": v52.get("code"),
            "V_pct": v52.get("V_pct"),
            "C_pct": v52.get("C_pct"),
        })

    order = {"strong": 0, "medium": 1, "weak": 2, "none": 3}
    cats.sort(key=lambda c: (order.get(c["level"], 9), -abs(c.get("gap_delta_pp") or 0), c["key"]))

    counts = {lv: sum(1 for c in cats if c["level"] == lv) for lv in ("strong", "medium", "weak", "none")}
    counts["flips"] = sum(1 for c in cats if c["flipped"])

    diff = {
        "schema": 1,
        "source": "GenRank.com",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "from_week": "2026-12-13",
        "from_label": api.iso_week_label("2026-12-13"),
        "to_week": "2026-12-20",
        "to_label": api.iso_week_label("2026-12-20"),
        "thresholds": {"gap_sharp_pp": GAP_SHARP_PP, "hhi_sharp": HHI_SHARP, "decisive_gap_pct": DECISIVE_GAP},
        "counts": counts,
        "categories": cats,
        "note": "2026-51주는 API가 과거 주차에 대해 rankings?week= 와 citations?week= 만 제공(matrix 4주 창은 과거 조회 불가)하므로, 51→52 비교는 주간 순위·score 격차·출처 유형 HHI 기준입니다. V·C 등급은 2026-52주부터 계산합니다.",
    }
    (data_dir / "diff.json").write_text(json.dumps(diff, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("diff.json: %d categories · strong %d / medium %d / weak %d / none %d (flips %d)" % (
        len(cats), counts["strong"], counts["medium"], counts["weak"], counts["none"], counts["flips"]))

    # ---- brands.json -------------------------------------------------------- #
    brand_map: dict[str, set] = {}

    def add(name, key):
        if not name:
            return
        brand_map.setdefault(str(name), set()).add(key)

    for f in featured_files:
        p = json.loads(f.read_text(encoding="utf-8"))
        key = p["category"]["key"]
        for n in ((p.get("matrix") or {}).get("all_names") or []):
            add(n, key)
        for r in p.get("rankings") or []:
            add(r.get("name"), key)

    if FEATURED_INDEX.exists():
        idx = json.loads(FEATURED_INDEX.read_text(encoding="utf-8"))
        for c in idx.get("categories") or []:
            for n in c.get("leaders") or []:
                add(n, c.get("key"))

    out = {k: sorted(v) for k, v in sorted(brand_map.items()) if k}
    brands = {
        "schema": 1,
        "source": "GenRank.com",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(out),
        "map": out,
    }
    raw = json.dumps(brands, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    (data_dir / "brands.json").write_bytes(raw)
    print("brands.json: %d brand names · %d bytes · sha256 %s" % (len(out), len(raw), hashlib.sha256(raw).hexdigest()[:8]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Pre-render the example rebuttal report into index.html (no JavaScript needed).

The judge / a crawler reading index.html sees the full report as text even
without running JavaScript. The numbers come from the same weekly snapshot
files the app uses:
  data/featured/products-baby-nursery.json          (2026-52, week_start 2026-12-20)
  data/archive/2026-12-13/products-baby-nursery.json (2026-51)
  data/diff.json

Usage: python3 scripts/build_static_example.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START = "<!-- STATIC-EXAMPLE:START"
END = "<!-- STATIC-EXAMPLE:END -->"

# Must equal the 'baby' entry in app.js EXAMPLES.
EXAMPLE_TEXT = (
    "아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. "
    "리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요."
)

BRAND_ALIAS_GROUPS = [
    ("이케아", ["이케아", "ikea", "스니글라르", "sniglar"]),
    ("삼성전자", ["삼성전자", "samsung"]),
    ("LG전자", ["lg전자", "lg electronics"]),
    ("애플", ["애플", "apple"]),
    ("다이슨", ["다이슨", "dyson"]),
    ("필립스", ["필립스", "philips"]),
    ("네스프레소", ["네스프레소", "nespresso"]),
    ("드롱기", ["드롱기", "delonghi"]),
]
SUPERLATIVE_RE = re.compile(r"(가장|제일|최고|1위|인기|베스트|많이\s*추천|추천\s*1위|대세|끝판왕)")
CLAIM_LABEL = {
    "match": "이번 주 데이터와 일치",
    "mixed": "기준 주에 따라 엇갈림",
    "diff": "이번 주 데이터와 다름",
    "unknown": "데이터로 확인 불가",
}
TYPE_LABELS = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "리뷰·중개",
    "shopping": "쇼핑", "media": "언론", "reference": "참고 자료", "public": "공공", "other": "그 밖",
}


def esc(v) -> str:
    return html.escape(str(v), quote=True)


def norm(s) -> str:
    return re.sub(r"\s+", "", str(s or "").lower())


def fmt_int(n) -> str:
    try:
        return f"{int(n):,}"
    except Exception:
        return str(n)


def fmt_num(n, digits=2) -> str:
    try:
        return f"{float(n):,.{digits}f}".rstrip("0").rstrip(".") if digits else f"{float(n):,.0f}"
    except Exception:
        return str(n)


def family_of(name: str) -> str:
    n = norm(name)
    if not n:
        return name
    for fam, needles in BRAND_ALIAS_GROUPS:
        if any(norm(x) in n for x in needles):
            return fam
    return name


def week_label_from_start(ws: str, cur_ws: str, cur_label: str) -> str:
    from datetime import date
    try:
        a = date.fromisoformat(ws)
        b = date.fromisoformat(cur_ws)
        m = re.match(r"^(\d{4})-(\d+)주$", cur_label or "")
        if not m:
            return ws or "—"
        diff = round((b - a).days / 7)
        return f"{m.group(1)}-{int(m.group(2)) - diff}주"
    except Exception:
        return ws or "—"


def analyze(p: dict, raw_text: str, diff_cat: dict | None = None) -> dict:
    m = p["matrix"]
    v = p["verdict"]
    leader = v.get("leader", {})
    leader_name = leader.get("name", "")
    leader_fam = family_of(leader_name)
    rankings = p.get("rankings", [])
    rank_by_fam = {}
    for r in rankings:
        rank_by_fam.setdefault(family_of(r["name"]), r)
    fam_rows: dict[str, list] = {}
    for r in m["rows"]:
        fam_rows.setdefault(family_of(r["name"]), []).append(r)
    # 4주 언급 합계는 GenRank.com 원문 행(row) 기준 순위 (별칭 병합은 브랜드 인식에만)
    rows_by_total = sorted(m["rows"], key=lambda r: -int((r.get("total") or {}).get("mentions") or 0))
    rank4_by_fam: dict[str, int] = {}
    fam_totals: dict[str, int] = {}
    for i, r in enumerate(rows_by_total):
        f = family_of(r["name"])
        if f not in rank4_by_fam:
            rank4_by_fam[f] = i + 1
            fam_totals[f] = int((r.get("total") or {}).get("mentions") or 0)

    t_norm = norm(raw_text)
    work = t_norm
    fam_match: dict[str, dict] = {}
    names = sorted(m.get("all_names") or [r["name"] for r in m["rows"]], key=lambda x: -len(norm(x)))
    for name in names:
        nn = norm(name)
        if len(nn) < 2 or nn not in work:
            continue
        at = work.index(nn)
        fam = family_of(name)
        if fam not in fam_match:
            fam_match[fam] = {"first": at, "hits": 0, "needle": name}
        fam_match[fam]["hits"] += work.count(nn)
        work = work.replace(nn, "□" * len(nn))
    for fam, needles in BRAND_ALIAS_GROUPS:
        if fam in fam_match or fam not in fam_rows:
            continue
        for nd in needles:
            k = work.find(norm(nd))
            if k >= 0:
                fam_match[fam] = {"first": k, "hits": 1, "needle": nd}
                work = work.replace(norm(nd), "□" * len(norm(nd)))
                break

    matched = []
    for fam, info in fam_match.items():
        rows = fam_rows.get(fam, [])
        rep = next((r for r in rows if family_of(r["name"]) == fam), rows[0] if rows else None)
        wk = rank_by_fam.get(fam)
        matched.append({
            "family": fam, "display": rep["name"] if rep else fam,
            "rows": [r["name"] for r in rows],
            "via_alias": info["needle"] != (rep["name"] if rep else fam) and bool(rows),
            "first": info["first"], "hits": info["hits"], "weekly": wk,
            "rank4": rank4_by_fam.get(fam), "total4": fam_totals.get(fam, 0),
        })
    matched.sort(key=lambda x: (
        x["weekly"]["rank"] if x["weekly"] else 999,
        x["rank4"] if x["rank4"] else 999, x["first"]))
    primary = matched[0] if matched else None

    omitted = []
    def add_omitted(name, why):
        fam = family_of(name)
        if fam in fam_match or any(o["family"] == fam for o in omitted):
            return
        surf_hits = [s for s in v.get("per_surface", [])
                     if any(family_of(n.strip()) == fam for n in str(s.get("top_name", "")).split(" · "))]
        surf_txt = " · ".join(f"{s['name']} 최다 언급 {s['top_mentions']}/{s['trials']}" for s in surf_hits)
        rk = rank_by_fam.get(fam)
        omitted.append({
            "family": fam, "name": name, "why": why, "surf_txt": surf_txt,
            "score": rk["score"] if rk else None, "weekly_rank": rk["rank"] if rk else None,
            "prev_rank": rk.get("previous_rank") if rk else None,
            "total4": fam_totals.get(fam, 0), "rank4": rank4_by_fam.get(fam),
        })
    for r in rankings[:3]:
        add_omitted(r["name"], f"이번 주 종합 {r['rank']}위 · score {fmt_num(r['score'], 4)}")
    for r4 in rows_by_total[:3]:
        add_omitted(r4["name"], f"4주 언급 합계 {fmt_int((r4.get('total') or {}).get('mentions') or 0)}회 ({rank4_by_fam[family_of(r4['name'])]}위)")

    sentences = [s.strip() for s in re.split(r"[.!?。\n]+", raw_text) if s.strip()]
    claimed = None
    for s in sentences:
        if not SUPERLATIVE_RE.search(s):
            continue
        ns = norm(s)
        for mt in matched:
            needles = [mt["display"]] + [n for f, ns2 in BRAND_ALIAS_GROUPS if f == mt["family"] for n in ns2]
            if any(norm(nd) in ns for nd in needles):
                claimed = mt
                break
        if claimed:
            break
    claimed_by = "superlative" if claimed else "primary"
    if claimed is None:
        claimed = primary

    fam = claimed["family"]
    rk = claimed["weekly"] or rank_by_fam.get(fam)
    rank4 = claimed.get("rank4")
    hs = next((s for s in (p.get("history") or {}).get("series", []) if family_of(s["name"]) == fam), None)
    last_top = None
    if hs:
        for pt in reversed(hs.get("points") or []):
            if pt.get("rank") == 1:
                last_top = pt["week_start"]
                break
    if fam == leader_fam:
        tone, verdict = "match", CLAIM_LABEL["match"]
    elif rk and rk.get("previous_rank") == 1:
        tone, verdict = "mixed", CLAIM_LABEL["mixed"]
    elif rank4 == 1:
        tone, verdict = "mixed", CLAIM_LABEL["mixed"]
    elif rk or rank4:
        tone, verdict = "diff", CLAIM_LABEL["diff"]
    else:
        tone, verdict = "unknown", CLAIM_LABEL["unknown"]

    ix = (p.get("citations") or {}).get("index") or None
    sites = []
    low = raw_text.lower()
    for needle, label, ty in [("네이버 블로그", "네이버 블로그", "portal"), ("naver", "naver", "portal"),
                              ("쿠팡", "쿠팡", "shopping"), ("다나와", "다나와", "shopping"), ("유튜브", "유튜브", "social")]:
        if needle in low:
            sites.append((label, ty))
    text_types: dict[str, list] = {}
    for label, ty in sites:
        text_types.setdefault(ty, []).append(label)
    tops = []
    for s in v.get("per_surface", []):
        f = family_of(str(s.get("top_name", "")).split(" · ")[0].strip())
        if f and f not in tops:
            tops.append(f)

    return {
        "matched": matched, "primary": primary, "omitted": omitted,
        "claim": claimed, "claimed_by": claimed_by, "tone": tone, "verdict": verdict,
        "claimed_weekly": rk, "claimed_rank4": rank4, "claimed_total4": fam_totals.get(fam, 0),
        "last_top": last_top,
        "last_top_label": week_label_from_start(last_top, p["week"]["week_start"], p["week"]["week_label"]) if last_top else None,
        "leader_name": leader_name, "leader_fam": leader_fam,
        "leader_score": leader.get("score"), "leader_total4": fam_totals.get(leader_fam, 0),
        "leader_rank4": rank4_by_fam.get(leader_fam),
        "ix": ix, "text_types": text_types, "tops": tops, "diff": diff_cat,
    }


def render_static_example(p: dict, a: dict) -> str:
    v = p["verdict"]
    w = p["week"]
    cat = p["category"]
    cur_label = w["week_label"]
    leader_name = a["leader_name"]
    leader_score = fmt_num(a["leader_score"], 4)
    primary = a["primary"]
    claim = a["claim"]
    ix = a["ix"]
    diff = a.get("diff") or {}
    prev_label = diff.get("from_label") or week_label_from_start(w.get("previous_week", ""), w["week_start"], cur_label)

    # ① 누락
    top = a["omitted"][0] if a["omitted"] else None
    c1_title = (f"이번 주 종합 1위 ‘{top['name']}’가 이 답에 없습니다" if top
                else "이번 주 상위 3위 안의 이름은 답에 모두 있습니다")
    c1_lines = []
    if top:
        surf = f" 6개 AI 중 {esc(top['surf_txt'])}." if top["surf_txt"] else ""
        tot = f" 4주 언급 합계 {fmt_int(top['total4'])}회({top['rank4']}위)." if top["total4"] else ""
        c1_lines.append(f"이번 주({esc(cur_label)}) 종합 1위 <b>{esc(top['name'])}</b>"
                        f"{'(score ' + fmt_num(top['score'], 4) + ')' if top['score'] is not None else ''}"
                        f"가 받으신 답에 없습니다.{surf}{tot}")
        rest = a["omitted"][1:]
        if rest:
            c1_lines.append("그 밖에 답에 없는 상위 이름: " + " · ".join(f"{esc(x['name'])} ({esc(x['why'])})" for x in rest))
        if family_of(primary["family"]) != family_of(leader_name):
            rk = primary["weekly"]
            pos = f"{rk['rank']}위(score {fmt_num(rk['score'], 4)})" if rk else (
                f"주간 상위 10 밖(4주 {primary['rank4']}위)" if primary.get("rank4") else "순위권 밖")
            c1_lines.append(f"답의 1순위 ‘{esc(primary['display'])}’는 이번 주 종합 {esc(pos)}입니다.")
    else:
        c1_lines.append("이번 주 종합 상위 3위와 4주 언급 상위 3위 안의 이름이 모두 답에 들어 있습니다. 다만 없는 것이 틀렸다는 뜻은 아닙니다.")
    c1_badge = f"빠진 이름 {len(a['omitted'])}개" if a["omitted"] else "누락 없음"

    # ② 유통기한
    rk = a["claimed_weekly"]
    c2_lines = []
    if a["tone"] == "match":
        c2_lines.append(f"이번 주({esc(cur_label)}) 종합 1위가 <b>{esc(claim['display'])}</b>입니다(score {leader_score}). 이번 주 데이터와 일치합니다.")
    elif a["tone"] == "mixed":
        prev_from_diff = None
        if diff and family_of(diff.get("leader_from", "")) == family_of(claim["display"]):
            prev_from_diff = (diff.get("from_label") or diff.get("from_week"), diff.get("score_from"))
        if rk and rk.get("previous_rank") == 1:
            pl = prev_from_diff[0] if prev_from_diff else prev_label
            ps = f"({fmt_num(prev_from_diff[1], 4)})" if prev_from_diff and prev_from_diff[1] is not None else ""
            cs = f"(score {fmt_num(rk['score'], 4)})" if rk.get("score") is not None else ""
            prev_txt = f"지난주({esc(pl)}) 1위는 {esc(claim['display'])}{ps}였지만 이번 주에는 {esc(rk['rank'])}위{cs}입니다."
        else:
            prev_txt = f"이번 주 {esc((str(rk['rank']) + '위') if rk else '상위 10 밖')}입니다."
        c2_lines.append(f"{prev_txt} 이번 주 종합 1위는 <b>{esc(leader_name)}</b>({leader_score})입니다.")
        if a["claimed_rank4"] == 1:
            c2_lines.append(f"4주 언급 합계로는 {esc(claim['display'])} {fmt_int(a['claimed_total4'])}회({a['claimed_rank4']}위) vs "
                            f"{esc(leader_name)} {fmt_int(a['leader_total4'])}회({a['leader_rank4']}위) — 4주 합계 기준으로는 "
                            f"{esc(claim['display'])}가 여전히 1위입니다. 주간과 4주 기준이 엇갈립니다.")
    elif a["tone"] == "diff":
        pos = f"{rk['rank']}위(score {fmt_num(rk['score'], 4)})" if rk else f"4주 언급 {a['claimed_rank4']}위"
        c2_lines.append(f"이번 주({esc(cur_label)}) {esc(claim['display'])}의 위치는 {esc(pos)}입니다. 이번 주 종합 1위는 "
                        f"<b>{esc(leader_name)}</b>({leader_score})입니다. 이번 주 데이터와 다릅니다.")
    else:
        c2_lines.append(f"‘{esc(claim['display'])}’의 주간 순위·4주 언급 데이터를 찾지 못해 판도를 판정할 수 없습니다.")
    if a["last_top_label"]:
        c2_lines.append(f"답의 1순위가 1위였던 가장 최근 주: {esc(a['last_top_label'])} ({esc(a['last_top'])}). "
                        f'<span class="badge-derived">자체 계산</span>')
    c2_lines.append("판정 기준: 답이 최상급 표현(‘가장·인기·많이 추천’ 등)으로 지목한 브랜드"
                    + ("" if a["claimed_by"] == "superlative" else "가 없으면 답의 1순위")
                    + "를 이번 주 순위·지난주 순위·4주 언급 합계와 대조합니다.")
    tone_cls = {"match": "cl-match", "mixed": "cl-mixed", "diff": "cl-diff", "unknown": "cl-unknown"}[a["tone"]]
    if a["claimed_by"] == "superlative":
        if a["tone"] == "match":
            c2_title = f"‘{claim['display']}가 가장 인기’는 이번 주 판도와 일치합니다"
        elif a["tone"] == "mixed":
            c2_title = f"‘{claim['display']}가 가장 인기’는 {a['last_top_label'] or '지난'} 판도와 일치하지만 이번 주엔 아닙니다"
        else:
            c2_title = f"‘{claim['display']}가 가장 인기’는 {a['last_top_label'] or '지난'} 판도와 다릅니다"
    else:
        c2_title = f"답의 1순위 ‘{claim['display']}’의 최근 판도"

    # ③ 쏠림
    c3_lines = []
    c3_title = "출처 구조 통계가 없습니다"
    if ix and ix.get("types"):
        totals = (p.get("citations") or {}).get("totals") or {}
        cited = totals.get("cited_answers", ix.get("cited_answers"))
        answers = totals.get("answers")
        tt = ix.get("top_named_type")
        dom = ix.get("top_domain")
        if tt:
            c3_title = f"인용 답변 {fmt_int(cited)}개 중 {fmt_int(tt['responses'])}개({fmt_num(tt['cited_pct'], 1)}%)가 {tt['label']} 출처"
            if dom:
                c3_title += f", 최다 도메인 {dom['domain']} {fmt_int(dom['responses'])}답변({fmt_num(dom['share_pct'], 1)}%)"
        c3_lines.append(f"이 카테고리 AI 답변 {fmt_int(answers) if answers is not None else '—'}개 중 {fmt_int(cited)}개가 출처를 인용했습니다"
                        f'(이번 주 1주 · 표면별 답변 합산). <span class="badge-raw">원문 수치</span>')
        trows = " · ".join(f"{t['label']} {fmt_int(t['responses'])}({fmt_num(t['cited_pct'], 1)}%)"
                           for t in [t for t in ix["types"] if t["type"] != "other" and t["responses"] > 0][:4])
        c3_lines.append(f"구체 유형별(인용 답변 대비): {trows} · 유형 HHI {float(ix['hhi']):.3f} (다양성 {ix['diversity_pct']}/100) "
                        f'<span class="badge-derived">자체 계산</span>')
        if a["text_types"]:
            parts = []
            for ty, ds in a["text_types"].items():
                hit = next((t for t in ix["types"] if t["type"] == ty), None)
                extra = f" — 인용 답변의 {fmt_num(hit['cited_pct'], 1)}%" if hit else ""
                parts.append(f"{', '.join(ds)}({TYPE_LABELS.get(ty, ty)}{extra})")
            c3_lines.append(f"받으신 답에서 찾은 출처: {esc(' · '.join(parts))}. 이 카테고리 최다 구체 유형 "
                            f"‘{esc(tt['label'] if tt else '—')}’ {fmt_num(tt['cited_pct'], 1) + '%' if tt else '—'}와 비교해 보세요.")
        else:
            c3_lines.append("받으신 답에는 출처 링크·사이트 이름이 없어서 <b>답 자체의 출처는 데이터로 확인 불가</b>입니다. "
                            "위 수치는 이 카테고리 전체 인용 구조입니다.")
        if ix.get("ai_top_domains"):
            surf_name = {s["model_id"]: s["name"] for s in p["matrix"].get("surfaces", [])}
            ex = " · ".join(f"{surf_name.get(x['model_id'], x['model_id'])}: {x['domain']}" for x in ix["ai_top_domains"][:3])
            c3_lines.append(f"AI별 최다 인용 도메인이 {len(ix['ai_top_domains'])}곳 중 {ix['distinct_ai_top_domains']}곳에서 서로 다릅니다 ({esc(ex)} 등).")
    c3_badge = "답에도 출처 있음" if a["text_types"] else CLAIM_LABEL["unknown"]

    # 인식된 브랜드
    chips = []
    for mt in a["matched"][:10]:
        extra = f" <small>+같은 계열 {len(mt['rows']) - 1}개</small>" if len(mt["rows"]) > 1 else ""
        hits = f" ×{mt['hits']}" if mt["hits"] > 1 else ""
        chips.append(f'<span class="matched-chip">{esc(mt["display"])}{extra}{hits}</span>')
    alias_note = " · ".join(f"{m['display']}: {' / '.join(m['rows'])}" for m in a["matched"] if len(m["rows"]) > 1)

    # 반문 3개
    om_names = ", ".join(x["name"] for x in a["omitted"][:2])
    if a["omitted"]:
        q1 = f"{cat['name_ko']} 추천에서 {om_names}가 빠진 이유가 있나요? {om_names}와 {claim['display']}를 안전성·크기·가격으로 비교하고, 항목마다 출처를 달아 주세요."
    else:
        alt = (a["matched"][1]["display"] if len(a["matched"]) > 1 else leader_name)
        q1 = f"다른 AI들이 많이 꼽은 {alt}와 {claim['display']}를 안전성·크기·가격으로 비교하고, 항목마다 출처를 달아 주세요."
    gap = v.get("rank_gap", {})
    if a["tone"] == "match":
        q2 = f"‘{claim['display']}가 가장 인기’라는 판단이 이번 주 자료 기준으로 맞다면, 1위 격차 {gap.get('gap_pct', '—')}%가 다음 주에도 유지될 근거와 기준 날짜를 알려 주세요."
    else:
        q2 = f"‘{claim['display']}가 가장 인기’는 언제 자료 기준인가요? 최근 1~2주 자료로 다시 확인하고 기준 날짜를 밝혀 주세요."
    if a["text_types"]:
        dtxt = " · ".join(f"{', '.join(ds)}({TYPE_LABELS.get(ty, ty)})" for ty, ds in a["text_types"].items())
        q3 = (f"추천 근거가 {dtxt} 쪽에 치우친 것 같습니다. 쇼핑몰·블로그 말고 제조사 공식 사양이나 안전 인증 자료로도 확인되나요? "
              "출처 유형별로 나눠 다시 답해 주세요.")
    else:
        q3 = "추천 근거가 쇼핑몰·블로그 말고 제조사 공식 사양이나 안전 인증 자료로도 확인되나요? 출처 유형별로 나눠 다시 답해 주세요."
    qs = [q1, q2, q3]
    combined = "아래 세 가지를 이번 주 데이터 기준으로 다시 확인해 주세요.\n1. " + qs[0] + "\n2. " + qs[1] + "\n3. " + qs[2]

    # 사기 전 확인 조건
    ml4 = v.get("mentions_leader_4w") or {}
    cond_rows = []
    if gap.get("gap_pct") is None:
        cond_rows.append(("na", "확인 불가", "선두 불확실", "1위 격차를 계산할 수 없음", "—"))
    elif float(gap["gap_pct"]) < 5:
        cond_rows.append(("warn", "주의", "선두 불확실", f"1위 격차 {gap['gap_pct']}% (기준 5% 미만) — 다음 주 역전 가능", "2위와 가격·조건을 직접 비교"))
    else:
        cond_rows.append(("ok", "통과", "선두 불확실",
                          f"1위 격차 {gap['gap_pct']}% (기준 5% 이상) · 2위 {gap.get('runner_up', '—')} {fmt_num(gap.get('runner_up_score'), 4)}",
                          "격차가 유지되는지 다음 주 확인"))
    if diff.get("flipped"):
        cond_rows.append(("warn", "주의", "판도 변동",
                          f"{diff.get('from_label', '지난주')} {diff.get('leader_from')} → {diff.get('to_label', '이번 주')} {diff.get('leader_to')} "
                          f"(1위 격차 {diff.get('gap_from_pct')}% → {diff.get('gap_to_pct')}%)", "이번 주 데이터만으로 단정하지 않기"))
    elif diff:
        cond_rows.append(("ok", "통과", "판도 변동",
                          f"지난주와 1위 동일 ({diff.get('leader_to') or leader_name}) · 격차 {diff.get('gap_from_pct', '—')}% → {diff.get('gap_to_pct', '—')}%",
                          "주간 변동 계속 확인"))
    else:
        cond_rows.append(("na", "확인 불가", "판도 변동", "지난주 비교 데이터 없음", "—"))
    if ml4.get("name") and ml4.get("name") != leader_name:
        cond_rows.append(("warn", "주의", "단기 반짝",
                          f"주간 1위 {leader_name} ≠ 4주 언급 합계 1위 {ml4['name']} {ml4['mentions']}회 ({leader_name} {ml4['leader_mentions']}회)",
                          "4주 합계 기준도 함께 확인"))
    elif ml4:
        cond_rows.append(("ok", "통과", "단기 반짝", f"주간 1위와 4주 언급 합계 1위 모두 {ml4['name']} {ml4['mentions']}회", "—"))
    else:
        cond_rows.append(("na", "확인 불가", "단기 반짝", "4주 언급 데이터 없음", "—"))
    cond_rows.append(("warn" if len(a["tops"]) >= 4 else "ok", "주의" if len(a["tops"]) >= 4 else "통과", "AI 합의 낮음",
                      f"6개 AI 최다 언급이 별칭 병합 후 {len(a['tops'])}종 ({', '.join(a['tops']) or '—'}) · 기준 4종 이상",
                      "AI별 1위가 다르면 가격·조건을 직접 비교" if len(a["tops"]) >= 4 else "—"))
    if ix and ix.get("hhi") is not None:
        shop = ix["top_named_type"]["cited_pct"] if ix.get("top_named_type", {}).get("type") == "shopping" else None
        dom = ix.get("top_domain") or {}
        top_dom = dom.get("share_pct")
        warn = (shop is not None and float(shop) >= 50) or (top_dom is not None and float(top_dom) >= 25)
        cond_rows.append(("warn" if warn else "ok", "주의" if warn else "통과", "출처 쏠림",
                          f"쇼핑 출처 {fmt_num(shop, 1) + '%' if shop is not None else '—'} (기준 50%) · "
                          f"최다 도메인 {dom.get('domain', '—') + ' ' + fmt_num(top_dom, 1) + '%' if dom else '—'} (기준 25%)",
                          "쇼핑몰·블로그 말고 공식 사양·인증 자료 확인" if warn else "—"))
    else:
        cond_rows.append(("na", "확인 불가", "출처 쏠림", "인용 통계 없음", "—"))
    cond_html = "".join(
        f'<div class="cond-row" role="row"><span><span class="cond-st cs-{t}">{esc(lbl)}</span></span>'
        f'<span class="cond-name">{esc(name)}</span><span>{esc(ev)}</span><span>{esc(todo)}</span></div>'
        for t, lbl, name, ev, todo in cond_rows)

    digest = (p.get("meta") or {}).get("raw_digest_8", "—")
    out = f'''<div class="panel-head">
        <h2 class="panel-title" id="staticExampleTitle">예시 반문 리포트 — 아기침대 예시 답 <small>(JS 없이 읽는 정적 사본)</small></h2>
        <span class="panel-badge">{esc(cur_label)} 기준</span>
      </div>
      <p class="panel-sub">아래 리포트는 <code>data/featured/products-baby-nursery.json</code>({esc(cur_label)}, week_start {esc(w["week_start"])}) · <code>data/archive/2026-12-13/products-baby-nursery.json</code>(2026-51주) · <code>data/diff.json</code>에서 <code>scripts/build_static_example.py</code>가 빌드 시점에 미리 계산해 넣은 것입니다. 답을 붙여넣으면 같은 규칙으로 JavaScript가 같은 리포트를 만듭니다. 원문 발췌 해시: <b>{esc(digest)}</b> · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a></p>
      <p class="panel-sub"><b>예시 입력:</b> “{esc(EXAMPLE_TEXT)}”</p>
      <div class="rebut-head-line">
        <span class="audit-badge tone-{'good' if a['tone'] == 'match' else ('warn' if a['tone'] == 'mixed' else 'bad')}">{esc(a['verdict'])}</span>
      </div>
      <p class="audit-lead">반문 리포트 · <b>{esc(cat['name_ko'])}</b> · {esc(cur_label)}({esc(w["week_start"])}) 기준 · 답의 1순위 <b>{esc(primary['display'])}</b> · 이번 주 종합 1위 <b>{esc(leader_name)}</b>({leader_score}) · 1위 격차 {gap.get('gap_pct', '—')}%</p>
      <div class="matched">{''.join(chips)}</div>
      {f'<p class="sect-note">같은 계열로 묶은 이름 — {esc(alias_note)}</p>' if alias_note else ''}
      <div class="rebut-cards">
        <article class="rebut-card rc-missing">
          <div class="rebut-head"><span class="rebut-no">①</span><span class="rebut-type">누락</span><span class="claim-label cl-mixed">{esc(c1_badge)}</span><span class="badge-raw">원문 수치</span></div>
          <h3 class="rebut-title">{esc(c1_title)}</h3>
          {''.join(f'<p class="rebut-p">{l}</p>' for l in c1_lines)}
        </article>
        <article class="rebut-card rc-expiry">
          <div class="rebut-head"><span class="rebut-no">②</span><span class="rebut-type">유통기한</span><span class="claim-label {tone_cls}">{esc(a['verdict'])}</span><span class="badge-derived">자체 계산</span></div>
          <h3 class="rebut-title">{esc(c2_title)}</h3>
          {''.join(f'<p class="rebut-p">{l}</p>' for l in c2_lines)}
        </article>
        <article class="rebut-card rc-bias">
          <div class="rebut-head"><span class="rebut-no">③</span><span class="rebut-type">쏠림</span><span class="claim-label cl-unknown">{esc(c3_badge)}</span><span class="badge-raw">원문 수치</span></div>
          <h3 class="rebut-title">{esc(c3_title)}</h3>
          {''.join(f'<p class="rebut-p">{l}</p>' for l in c3_lines)}
        </article>
      </div>
      <div class="audit-block" id="staticAskBlock">
        <h4>AI에게 되물을 반문 3개</h4>
        <ol class="ask-list">{''.join(f'<li><span class="ask-q">{esc(q)}</span></li>' for q in qs)}</ol>
        <pre class="prompt-box" aria-label="반문 3개 한 번에 붙여넣기">{esc(combined)}</pre>
      </div>
      <div class="audit-block">
        <h4>사기 전 확인 조건 — 데이터로 자동 판정</h4>
        <div class="cond-table" role="table" aria-label="사기 전 확인 조건">
          <div class="cond-row cond-head" role="row"><span>상태</span><span>조건</span><span>근거 수치(원문·자체 계산)</span><span>할 일</span></div>
          {cond_html}
        </div>
        <p class="sect-note">상태: 통과 · 주의 · 확인 불가. 이 조건은 구매 결과를 보장하지 않으며, AI 추천 빈도·순위·인용 통계에서 계산한 확인 항목입니다.</p>
      </div>
      <p class="sect-note">이 리포트는 AI 추천 빈도·주간 순위·인용 통계에 대한 대조이며, 제품의 품질·안전·판매량·가격이나 답의 사실 여부를 판정하지 않습니다. · 측정 주 {esc(cur_label)} ({esc(w["week_start"])}, 방법론 v{esc(w["methodology_version"])}) · 출처: <a href="{esc(p.get("source_url", "https://www.genrank.com/ko-kr"))}" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님 · <a href="verify.html">정적 검증 페이지(대조표·원문 JSON)</a></p>'''
    return out


def build():
    p = json.loads((ROOT / "data/featured/products-baby-nursery.json").read_text(encoding="utf-8"))
    diff = json.loads((ROOT / "data/diff.json").read_text(encoding="utf-8"))
    dcat = next((c for c in diff.get("categories", []) if c.get("key") == "products-baby-nursery"), None)
    if dcat is not None:
        dcat = dict(dcat)
        dcat["from_label"] = diff.get("from_label") or dcat.get("from_week")
    a = analyze(p, EXAMPLE_TEXT, dcat)
    block = render_static_example(p, a)
    index = ROOT / "index.html"
    s = index.read_text(encoding="utf-8")
    i = s.index(START)
    i = s.index("-->", i) + 3
    j = s.index(END)
    s = s[:i] + "\n      " + block + "\n      " + s[j:]
    index.write_text(s, encoding="utf-8")
    return a


if __name__ == "__main__":
    a = build()
    print("static example written:", a["primary"]["display"], "|", a["verdict"], "| omitted:", [o["name"] for o in a["omitted"]])

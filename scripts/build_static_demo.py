#!/usr/bin/env python3
"""Build pre-rendered static snapshot pages (no JavaScript needed to read the numbers).

For readers (or judges) who read the HTML/JSON without executing app.js:
    demo/snapshot-baby-nursery.html   products-baby-nursery   (2026-52)
    demo/snapshot-home-air.html       products-home-air       (2026-52)

Each page prints the same numbers as the live receipt — verdict, three-axis
cross signals, 6-vote panel, 4-week trend, citations / source bias, 51→52 diff,
an example answer audit (answer fingerprint) and the raw API excerpt digest —
with "출처: GenRank.com" and the measurement week.

Usage:
    python3 scripts/build_static_demo.py
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "demo"

TYPE_KO = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "리뷰·중개",
    "shopping": "쇼핑", "media": "언론", "reference": "참고 자료", "public": "공공", "other": "그 밖",
}
LEVEL_KO = {"strong": "강", "medium": "중", "weak": "약", "none": "변동 없음"}

PAGES = [
    ("products-baby-nursery", "snapshot-baby-nursery.html",
     "아기침대는 꿈비가 디자인이 좋고 가성비는 이케아가 좋아요. 리안 드림콧, 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요."),
    ("products-home-air", "snapshot-home-air.html",
     "공기청정기는 LG전자와 위닉스가 많이 추천돼요. 경동나비엔은 난방 겸용으로 보이고, 쿠팡 후기가 많습니다."),
]


def esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def canonical(v) -> str:
    if isinstance(v, dict):
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canonical(v[k]) for k in sorted(v.keys())) + "}"
    if isinstance(v, list):
        return "[" + ",".join(canonical(x) for x in v) + "]"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else repr(v)
    if isinstance(v, int):
        return str(v)
    return json.dumps(v, ensure_ascii=False)


def norm(s: str) -> str:
    return re.sub(r"\s+", "", str(s or "").lower())


def compute_flags(p: dict) -> list:
    v = p.get("verdict") or {}
    gap = v.get("rank_gap") or {}
    mom = v.get("momentum") or {}
    ix = ((p.get("citations") or {}).get("index") or {})
    flags = []
    leader = (v.get("leader") or {}).get("name") or ""
    prev = mom.get("previous_rank")
    if prev is not None and prev != 1:
        flags.append(("warn", "1위 역전", f"지난주 {prev}위 → 이번 주 1위 ({leader})"))
    if gap.get("gap_pct") is not None:
        if gap["gap_pct"] < 5:
            flags.append(("warn", "박빙", f"1위·2위 score 격차 {gap['gap_pct']}% — 다음 주 역전 가능"))
        elif gap["gap_pct"] >= 25:
            flags.append(("good", "격차 큼", f"1위·2위 score 격차 {gap['gap_pct']}%"))
    if mom.get("reversed_4w") and not (prev is not None and prev != 1):
        flags.append(("warn", "4주 내 역전", f"최근 4주 사이 1위가 바뀌었습니다 (직전 {mom.get('rank_before_streak')}위 → 이번 주 1위, {mom.get('streak_at_1')}주 연속 1위)"))
    if ix.get("hhi") is not None:
        if ix["hhi"] >= 0.30:
            flags.append(("warn", "출처 편중", f"출처 유형 HHI {ix['hhi']:.3f} · {ix.get('active_types')}종 — 한 유형에 쏠림"))
        elif ix["hhi"] <= 0.19:
            flags.append(("good", "출처 분산", f"출처 유형 {ix.get('active_types')}종 · HHI {ix['hhi']:.3f}"))
        if (ix.get("distinct_ai_top_domains") or 0) >= 4:
            flags.append(("info", "AI별 출처 분리", f"AI별 최다 인용 도메인이 표면 {len(ix.get('ai_top_domains') or [])}곳 중 {ix['distinct_ai_top_domains']}곳에서 서로 다릅니다"))
    ml4 = v.get("mentions_leader_4w")
    if ml4:
        flags.append(("info", "주간↔4주 불일치", f"주간 1위 {leader} vs 4주 언급 합계 {ml4['name']} {ml4['mentions']}개 > {leader} {ml4['leader_mentions']}개"))
    return flags


def audit_example(p: dict, text: str) -> dict:
    m = p.get("matrix") or {}
    rows = m.get("rows") or []
    names = m.get("all_names") or []
    row_by_name = {r.get("name"): r for r in rows}
    tnorm = norm(text)
    matched = []
    for nm in names:
        nn = norm(nm)
        if len(nn) < 2:
            continue
        idx = tnorm.find(nn)
        if idx >= 0:
            matched.append({"name": nm, "idx": idx, "count": tnorm.count(nn), "row": row_by_name.get(nm)})
    matched.sort(key=lambda x: x["idx"])
    if not matched:
        return {"matched": []}
    surfaces = m.get("surfaces") or []
    sums = []
    for i in range(len(surfaces)):
        sums.append(sum(((f["row"] or {}).get("mentions") or [0] * 6)[i] for f in matched))
    total = sum(sums)
    shares = [round(1000 * s / total) / 10 if total else 0 for s in sums]
    best = max(range(len(shares)), key=lambda i: shares[i]) if shares else 0
    primary = matched[0]["name"]
    v = p.get("verdict") or {}
    leader = (v.get("leader") or {}).get("name") or ""
    # consensus for primary
    weighted = 0.0
    den = 0.0
    top_count = 0
    for i, s in enumerate(surfaces):
        w = float(s.get("weight") or 0)
        mentions = [(r.get("mentions") or [0] * 6)[i] for r in rows]
        mx = max(mentions) if mentions else 0
        tops = [r.get("name") for r, mv in zip(rows, mentions) if mv == mx and mx > 0]
        in_top = primary in tops
        share = (1.0 / len(tops)) if in_top else 0.0
        weighted += w * share
        den += w
        if in_top:
            top_count += 1
    vpct = round(100 * weighted / den) if den else None
    ranking = next((r for r in (p.get("rankings") or []) if r.get("name") == primary), None)
    series = next((s for s in ((p.get("history") or {}).get("series") or []) if s.get("name") == primary), None)
    hist_ranks = [pt.get("rank") for pt in (series or {}).get("points", [])]
    matched_names = {x["name"] for x in matched}
    weekly_top = [r.get("name") for r in (p.get("rankings") or [])[:3]]
    total_top = [r.get("name") for r in sorted(rows, key=lambda r: -((r.get("total") or {}).get("mentions") or 0))[:3]]
    missing = [n for n in weekly_top if n not in matched_names]
    for n in total_top:
        if n not in matched_names and n not in missing:
            missing.append(n)
    return {
        "matched": matched, "shares": shares, "best": best, "surfaces": surfaces,
        "primary": primary, "leader": leader, "aligned": primary == leader,
        "top_count": top_count, "v_pct": vpct, "ranking": ranking, "hist_ranks": hist_ranks,
        "missing": missing, "fp_surface": surfaces[best] if surfaces else None, "fp_share": shares[best] if shares else 0,
    }


def build(key: str, filename: str, example_text: str):
    p = json.loads((DATA / "featured" / f"{key}.json").read_text(encoding="utf-8"))
    diff = json.loads((DATA / "diff.json").read_text(encoding="utf-8"))
    df = next((c for c in diff["categories"] if c["key"] == key), None)
    v = p["verdict"]
    w = p["week"]
    cat = p["category"]
    ix = (p.get("citations") or {}).get("index") or {}
    gap = v.get("rank_gap") or {}
    mom = v.get("momentum") or {}
    flags = compute_flags(p)
    audit = audit_example(p, example_text)
    raw = p.get("raw") or {}
    digest = hashlib.sha256(canonical(raw).encode("utf-8")).hexdigest()[:8]

    votes = "".join(
        f"<tr><td>{esc(s.get('name'))}</td><td>{esc(s.get('top_name'))}</td>"
        f"<td class='num'>{s.get('top_mentions')}/{s.get('trials')}</td>"
        f"<td class='num'>{s.get('weight_pct')}%</td><td>{'예' if s.get('is_leader_top') else '아니오'}</td></tr>"
        for s in v.get("per_surface") or []
    )
    rank_rows = "".join(
        f"<tr><td class='num'>{r['rank']}</td><td>{esc(r['name'])}</td><td class='num'>{r['score']:.4f}</td>"
        f"<td class='num'>{'' if r.get('previous_rank') is None else r.get('previous_rank')}</td></tr>"
        for r in (p.get("rankings") or [])[:5]
    )
    series_rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td>{' → '.join('—' if pt.get('rank') is None else str(pt['rank']) for pt in s.get('points') or [])}</td></tr>"
        for s in ((p.get("history") or {}).get("series") or [])[:5]
    )
    type_rows = "".join(
        f"<tr><td>{esc(t['label'])}</td><td class='num'>{t['responses']}</td><td class='num'>{t['share_pct']}%</td><td class='num'>{t.get('cited_pct')}%</td></tr>"
        for t in (ix.get("types") or [])[:6]
    )
    dom_rows = "".join(
        f"<tr><td>{esc(d['domain'])}</td><td>{esc(d['type_label'])}</td><td class='num'>{d['responses']}</td><td class='num'>{d['models']}곳</td></tr>"
        for d in ((p.get("citations") or {}).get("domains") or [])[:5]
    )
    flag_html = "".join(f"<li class='f-{tone}'><b>{esc(label)}</b> {esc(text)}</li>" for tone, label, text in flags)
    fp_rows = "".join(
        f"<tr{' class=best' if i == audit['best'] else ''}><td>{esc(sc.get('name'))}</td><td class='num'>{sh}%</td></tr>"
        for i, (sc, sh) in enumerate(zip(audit["surfaces"], audit["shares"]))
    )
    matched_chips = "".join(f"<span class='chip'>{esc(f['name'])} ×{f['count']}</span>" for f in audit["matched"])
    missing_chips = "".join(f"<span class='chip miss'>{esc(n)}</span>" for n in audit["missing"])
    ranking = audit.get("ranking") or {}
    hist_txt = " → ".join("—" if r is None else str(r) for r in audit.get("hist_ranks") or [])
    diff_html = ""
    if df:
        diff_html = f"""
        <h2>이번 주 판정 변동 Diff ({esc(diff['from_label'])} → {esc(diff['to_label'])})</h2>
        <p><span class="lv lv-{esc(df['level'])}">{esc(LEVEL_KO.get(df['level'], df['level']))}</span> {esc(df['text'])}</p>
        <ul><li>1위 격차: {df['gap_from_pct']}% → {df['gap_to_pct']}%</li>
        <li>출처 유형 HHI: {df['hhi_from']} → {df['hhi_to']}</li>
        <li>Top5 진입: {esc(', '.join(df.get('top5_in') or []) or '—')} · Top5 이탈: {esc(', '.join(df.get('top5_out') or []) or '—')}</li></ul>
        <p class="note">2026-51주는 API가 과거 주차에 대해 rankings?week=·citations?week=만 제공해(matrix 4주 창 과거 조회 불가) V·C 등급을 다시 계산할 수 없습니다. 그래서 51→52 비교는 주간 순위·score 격차·출처 유형 HHI 기준입니다.</p>"""

    page = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI 교차검증 영수증 · 정적 스냅샷 · {esc(cat['name_ko'])} ({esc(w['week_label'])})</title>
<style>
body{{font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;background:#f6f2ea;color:#1b1a17;margin:0;line-height:1.55}}
main{{max-width:720px;margin:0 auto;padding:18px 16px 40px}}
h1{{font-size:26px;margin:6px 0 2px}} h2{{font-size:17px;margin:22px 0 6px;border-top:1px dashed #d3cabb;padding-top:14px}}
.meta{{font-size:12.5px;color:#6f695e}} .chips{{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}} .chip{{font-size:12px;background:#e7f0ea;color:#1f4d3f;border-radius:999px;padding:3px 9px;font-weight:700}} .chip.miss{{background:#f1eee6;color:#3d3a34}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}} td,th{{border-bottom:1px solid #e3dccf;padding:5px 4px;text-align:left}} .num{{text-align:right;font-family:ui-monospace,Menlo,monospace;font-variant-numeric:tabular-nums}}
.badge{{display:inline-block;border:2px solid #b05c06;color:#b05c06;border-radius:10px;padding:3px 10px;font-weight:800}} .note{{font-size:11.5px;color:#6f695e}}
ul.flags{{list-style:none;padding:0;margin:8px 0}} ul.flags li{{font-size:12.5px;border-radius:10px;padding:6px 9px;margin:4px 0}} li.f-warn{{background:#fbf3e2;color:#6a4a08}} li.f-good{{background:#e7f0ea;color:#1c5539}} li.f-info{{background:#eef4fb;color:#1c3f66}}
pre{{background:#fffdf8;border:1px solid #e3dccf;border-radius:10px;padding:8px;font-size:10.5px;white-space:pre-wrap;word-break:break-all;max-height:320px;overflow:auto}}
.lv{{font-size:11.5px;font-weight:800;border-radius:999px;padding:2px 8px}} .lv-strong{{background:#fbeceb;color:#9c2e21}} .lv-medium{{background:#fbf3e2;color:#7a5508}} .lv-weak{{background:#eef4fb;color:#1c4c8a}} .lv-none{{background:#f1eee6;color:#6f695e}}
a{{color:#1d4f91}} .foot{{margin-top:24px;font-size:12px;color:#6f695e}}
</style></head><body><main>
<p class="meta">AI 교차검증 영수증 · 정적 스냅샷 (JavaScript 없이 숫자 확인) · <a href="../">앱으로 돌아가기</a> · <a href="../data/featured/{esc(key)}.json">원문 스냅샷 JSON</a></p>
<h1>{esc(cat['name_ko'])}</h1>
<p class="meta">{esc(w['week_label'])} · week_start {esc(w['week_start'])} 측정 · 방법론 v{esc(w['methodology_version'])} · 전체 {p.get('total_ranked')}개 브랜드 · 출처: <a href="{esc(p.get('source_url'))}">GenRank.com</a></p>

<h2>판정 영수증</h2>
<p><span class="badge">{esc(v['label'])}</span> <span class="meta">{esc(v['code'])}</span></p>
<p><b>{esc(v['headline'])}</b></p>
<p>{esc(v['summary'])}</p>
<p>이번 주 종합 1위 <b style="font-size:22px">{esc(v['leader']['name'])}</b> (score {v['leader']['score']:.4f} · 지난주 {v['leader']['previous_rank']}위)</p>
<table><tr><th>지표</th><th>값</th><th>뜻</th></tr>
<tr><td>V 1위 지목률</td><td class="num">{v['V_pct']}%</td><td>표면별 최다 언급이 종합 1위와 같은 표면의 가중 비율 (동률 1/n)</td></tr>
<tr><td>C 근접 합의도</td><td class="num">{v['C_pct']}%</td><td>표면별 (1위 언급/그 표면 최다 언급) 가중 평균</td></tr>
<tr><td>S 언급 확산도</td><td class="num">{v['S_pct']}%</td><td>표면 답변의 50% 이상에서 언급된 표면 수/6</td></tr>
<tr><td>T 4주 수성력</td><td class="num">{v['T_pct']}%</td><td>비교 가능한 최근 4주 중 1위였던 주 수/4</td></tr></table>
<p class="note">V·C·S·T와 등급은 이 앱의 자체 조합 지표이며 GenRank.com 점수가 아닙니다. 순위·score·mentions/trials·인용 수는 GenRank.com API v2 원문 값입니다.</p>

<h2>3축 교차 신호</h2>
<ul class="flags">{flag_html}</ul>
<p>① 표심: V {v['V_pct']}% · C {v['C_pct']}% · 6개 표면 중 {v.get('top_surface_count')}곳이 이번 주 1위를 최다 언급으로 지목</p>
<p>② 순위 탄력: 지난주 {mom.get('previous_rank')}위 → 이번 주 1위 · 1위 격차 {gap.get('gap_pct')}% (2위 {esc(gap.get('runner_up'))} {gap.get('runner_up_score')}) · 최근 4주 {[x.get('rank') for x in mom.get('weeks') or []]}</p>
<p>③ 출처 구조: 유형 HHI {ix.get('hhi')} · 최다 유형 {esc((ix.get('top_named_type') or {}).get('label'))} {esc((ix.get('top_named_type') or {}).get('cited_pct'))}% (인용 답변 기준) · 최다 도메인 {esc((ix.get('top_domain') or {}).get('domain'))} {esc((ix.get('top_domain') or {}).get('share_pct'))}% · AI별 최다 인용 도메인 {ix.get('distinct_ai_top_domains')}/6 서로 다름</p>

<h2>6표 패널 (최근 4주 {esc((p.get('matrix') or {}).get('window', {}).get('from_week'))} ~ {esc((p.get('matrix') or {}).get('window', {}).get('to_week'))}, 표면별 답변 {esc((v.get('per_surface') or [{}])[0].get('trials'))}개)</h2>
<table><tr><th>AI 표면</th><th>최다 언급</th><th>언급/답변</th><th>가중</th><th>종합 1위 지목</th></tr>{votes}</table>

<h2>이번 주 순위 상위 5</h2>
<table><tr><th>순위</th><th>이름</th><th>score</th><th>지난주</th></tr>{rank_rows}</table>
<h2>최근 4주 순위 흐름</h2>
<table><tr><th>이름</th><th>4주 순위</th></tr>{series_rows}</table>

<h2>근거 출처 ({esc((p.get('citations') or {}).get('week_start'))} 주 · 이번 주 1주 기준)</h2>
<p>답변 {p['citations']['totals']['answers']}개 중 {p['citations']['totals']['cited_answers']}개가 출처를 인용 (표면 질의 {p['citations']['totals']['asked']}개). 6표의 답변 수(최근 4주 창)와 인용의 답변 수(이번 주 1주)는 분모가 다릅니다.</p>
<table><tr><th>출처 유형</th><th>인용 답변</th><th>유형 비중</th><th>인용 답변 대비</th></tr>{type_rows}</table>
<table><tr><th>도메인</th><th>유형</th><th>인용 답변</th><th>AI 수</th></tr>{dom_rows}</table>
{diff_html}

<h2>예시 답 감사 (답변 지문)</h2>
<p class="meta">예시로 붙여넣은 답: “{esc(example_text)}”</p>
<p>이 답의 1순위: <b>{esc(audit['primary'])}</b>{' (이번 주 ' + str(ranking.get('rank')) + '위)' if ranking else ' (주간 상위 10 밖)'} · 6개 AI 중 <b>{audit['top_count']}곳</b>이 최다 언급 1순위로 지목 (가중 {audit['v_pct']}%) · 이번 주 종합 1위 <b>{esc(audit['leader'])}</b> → {'일치' if audit['aligned'] else '어긋남'}</p>
<div class="chips">{matched_chips}</div>
<p><b>답변 지문: {esc((audit['fp_surface'] or {}).get('name'))}형 {audit['fp_share']}%</b> — 받은 답에 나온 브랜드들의 표면별 최근 4주 언급 횟수 비중입니다.</p>
<table><tr><th>표면</th><th>비중</th></tr>{fp_rows}</table>
<p>순위: 이번 주 {('' if not ranking else str(ranking.get('rank')) + '위')}{' (지난주 ' + str(ranking.get('previous_rank')) + '위)' if ranking and ranking.get('previous_rank') is not None else ''} · 최근 4주 순위 {esc(hist_txt)}</p>
<p>이 답에 없는 강자: {missing_chips or '—'}</p>
<p class="note">이 감사는 AI 추천 빈도·순위·인용 통계에 대한 대조이며 제품의 성능·안전성·사실 여부를 판정하지 않습니다. 예시 답은 데모용으로 쓴 가상의 답변입니다.</p>

<h2>원문 API 데이터 검증 (발췌)</h2>
<p>원문 발췌 지문(SHA-256 앞 8자리, raw 객체의 정렬 JSON 해시): <b>{digest}</b></p>
<p class="note">엔드포인트: {' / '.join(raw.get('endpoints') or [])} — 아래는 화면에 쓴 필드만 발췌한 것입니다. 전체는 <a href="../data/featured/{esc(key)}.json">data/featured/{esc(key)}.json</a>의 <code>raw</code> 필드에 있습니다.</p>
<pre>{esc(json.dumps({k: raw.get(k) for k in ('rankings', 'matrix', 'history', 'citations') if k in raw}, ensure_ascii=False, indent=1))}</pre>

<p class="foot"><b>출처: <a href="https://www.genrank.com/ko-kr">GenRank.com</a></b> · AI 추천 빈도 기준 · 품질·판매 순위 아님 · 측정 주 {esc(w['week_label'])} ({esc(w['week_start'])}) · 방법론 v{esc(w['methodology_version'])}<br>
이 페이지는 앱과 같은 스냅샷에서 생성한 정적 HTML입니다 (scripts/build_static_demo.py).</p>
</main></body></html>"""
    (OUT / filename).write_text(page, encoding="utf-8")
    print("wrote demo/%s (%d bytes)" % (filename, len(page.encode("utf-8"))))


def main():
    for key, filename, example_text in PAGES:
        build(key, filename, example_text)


if __name__ == "__main__":
    main()

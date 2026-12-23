#!/usr/bin/env python3
"""Build one static HTML page per featured category (52) at /category/<slug>/index.html.

Why: the 4th-round review said "카테고리가 주소 뒤 조건(?key=)으로만 바뀌고
항목마다 따로 열리는 주소는 없음". Each page here has its own:
  - path   /category/<slug>          (e.g. /category/baby-crib, /category/hotel)
  - <title> and <meta name="description"> with this category's measured numbers
  - <link rel="canonical"> and og:image  /assets/og/category/<slug>.png
  - static body (no JavaScript needed): 2026-52주 실측 표, 누락·유통기한·쏠림,
    반문 3개, 상위 5위, 6개 AI 최다 언급, 출처 구조, GenRank.com 원문 링크
and links to /discover.html, /verify.html and the app (/?key=<key>).

Also writes:
  category/index.html   — 52개 카테고리 목록
  sitemap.xml · robots.txt

Usage: python3 scripts/build_category_pages.py [--no-og]
Reads: data/featured/*.json · data/diff.json · data/findings.json
"""
from __future__ import annotations

import argparse
import glob
import html
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEATURED = ROOT / "data" / "featured"
OUT_DIR = ROOT / "category"
OG_DIR = ROOT / "assets" / "og" / "category"
SITE = "https://genrank-crosscheck.vercel.app"
SITE_GENRANK = "https://www.genrank.com/ko-kr/c/"

# 4 main categories get short, human slugs; the other 48 use the key without its top prefix.
MAIN_SLUGS = {
    "products-baby-nursery": "baby-crib",
    "products-home-air": "air-purifier",
    "products-home-coffee-machines": "coffee-machine",
    "places-accommodations": "hotel",
}
# main categories also have a handwritten example answer (kept in sync with app.js EXAMPLES)
EXAMPLE_IDS = {"products-baby-nursery": "baby", "products-home-air": "air",
               "products-home-coffee-machines": "coffee", "places-accommodations": "hotel"}


def esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def slug_of(key: str) -> str:
    return MAIN_SLUGS.get(key) or key.split("-", 1)[1]


def fmt_num(n, digits: int = 2) -> str:
    return "—" if n is None else f"{float(n):,.{digits}f}" if digits else f"{float(n):,.0f}"


def type_label(t: str) -> str:
    return {"portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "리뷰·중개",
            "shopping": "쇼핑", "media": "언론", "reference": "공식·인증", "public": "공공",
            "other": "그 밖"}.get(t or "", t or "—")


def week_label(ws: str | None) -> str:
    """2026-12-20 → 2026-52주 (the Sunday starts ISO week 2026-52)."""
    if not ws:
        return ""
    from datetime import date, timedelta
    try:
        y, m, d = map(int, ws.split("-"))
        iso = (date(y, m, d) + timedelta(days=1)).isocalendar()
        return f"{iso[0]}-{iso[1]:02d}주"
    except Exception:
        return ws


def gap_of(rankings: list) -> float | None:
    if len(rankings) < 2 or not rankings[0].get("score"):
        return None
    return round(100.0 * (rankings[0]["score"] - rankings[1]["score"]) / rankings[0]["score"], 1)


def load_example_module():
    spec = importlib.util.spec_from_file_location("bse", ROOT / "scripts" / "build_static_example.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def asked_section(key: str, name: str) -> str:
    """이 품목에서 AI에게 물은 질문마다 가장 많이 나온 이름 (data/questions/<key>.json이 있을 때만)."""
    f = ROOT / "data" / "questions" / f"{key}.json"
    if not f.exists():
        return ""
    d = json.loads(f.read_text(encoding="utf-8"))
    rows = "".join(
        f'<tr><td><a href="https://www.genrank.com/ko-kr/q/{esc(q["slug"])}" target="_blank" rel="noopener">{esc(q["text"])}</a></td>'
        f'<td><strong>{esc(q["names"][0]["name"])}</strong>{" (답 %d편 중 %d편)" % (q["names"][0]["of"], q["names"][0]["said"]) if q["names"][0].get("said") else ""}</td></tr>'
        for q in d["questions"] if q["names"])
    same = sum(1 for q in d["questions"] if q["names"] and q["names"][0]["name"] == d["overall"])
    return f"""<section class="panel" id="asked">
  <div class="panel-head"><h2 class="panel-title">{esc(name)}에서 AI에게 물은 질문 {len(d["questions"])}개와 질문마다 가장 많이 나온 이름</h2><span class="panel-badge">{esc(d["week_label"])} 측정</span></div>
  <p class="panel-sub">종합 1위 {esc(d["overall"])}의 이름이 가장 많이 나온 질문은 {len(d["questions"])}개 중 {same}개입니다. 사려는 물건과 같은 질문의 이름을 보세요.</p>
  <div class="table-wrap"><table class="cat-table"><thead><tr><th>질문</th><th>가장 많이 나온 이름</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>

"""


def build_questions(p: dict, diff_cat: dict | None) -> list[str]:
    name = p["category"]["name_ko"]
    rk = p["rankings"]
    leader = rk[0]["name"]
    second = rk[1]["name"] if len(rk) > 1 else "2위"
    gap = gap_of(rk)
    ix = (p.get("citations") or {}).get("index") or {}
    top_type = ix.get("top_named_type") or ix.get("top_type") or {}
    dom = ix.get("top_domain") or {}
    q1 = (f"{name} 추천에서 이번 주(2026-52주) GenRank.com 종합 1위인 ‘{leader}’({fmt_num(rk[0].get('score'), 4)})가 빠진 이유가 있나요? "
          f"‘{leader}’와 ‘{second}’를 가격·성능·후기 항목으로 비교하고, 항목마다 출처를 달아 주세요.")
    if diff_cat and diff_cat.get("flipped"):
        q2 = (f"‘{name}에서 가장 인기 있는 건 무엇인가요’라는 답에 기준 날짜를 밝혀 주세요. "
              f"2026-51주 1위는 ‘{diff_cat.get('leader_from')}’였고, 2026-52주 1위는 ‘{leader}’({fmt_num(rk[0].get('score'), 4)})로 뒤집혔습니다.")
    else:
        q2 = (f"‘{name}에서 {leader}가 가장 인기 있나요’라는 답은 언제 기준인가요? "
              f"2026-52주 종합 1위 ‘{leader}’({fmt_num(rk[0].get('score'), 4)})의 측정 주(2026-12-20)를 밝히고, 최근 1~2주 자료로 다시 확인해 주세요.")
    if dom.get("domain"):
        q3 = (f"추천 근거가 {dom.get('domain')}({type_label(top_type.get('type'))}) 쪽에 치우친 것 같습니다. "
              f"쇼핑몰·블로그 말고 제조사 공식 사양이나 인증·공공 자료로도 확인되나요? 출처 유형별로 나눠 다시 답해 주세요.")
    else:
        q3 = (f"추천 근거의 출처를 유형별(제조사 공식·인증·공공·쇼핑·블로그)로 나눠 제시하고, "
              f"항목마다 근거 URL을 달아 다시 답해 주세요.")
    return [q1, q2, q3]


AI_LABEL = {
    "openai/gpt-6-luna": "ChatGPT", "serpapi/naver-ai-overview": "네이버 AI 브리핑", "serpapi/naver-ai-mode": "네이버 AI 탭",
    "google/gemini-3.5-flash-lite": "Gemini", "anthropic/claude-haiku-5.5": "Claude", "serpapi/google-ai-overview": "구글 AI 개요",
}


def page_html(p: dict, diff_cat: dict | None, findings: dict, all_rows: list[dict], bse=None, unsaid: dict | None = None, unsaid_ids: list | None = None) -> tuple[str, str]:
    """Return (title, html)."""
    cat = p["category"]
    key, name = cat["key"], cat["name_ko"]
    slug = slug_of(key)
    w = p["week"]
    rk = p["rankings"]
    leader = rk[0]
    second = rk[1] if len(rk) > 1 else None
    gap = gap_of(rk)
    verdict = p.get("verdict") or {}
    ix = (p.get("citations") or {}).get("index") or {}
    dom = ix.get("top_domain") or {}
    top_type = ix.get("top_named_type") or ix.get("top_type") or {}
    cited_answers = ix.get("cited_answers")
    answers_total = sum((a.get("answers") or 0) for a in (p.get("citations") or {}).get("answers") or [])
    flipped = bool(diff_cat and diff_cat.get("flipped"))
    leader_from = diff_cat.get("leader_from") if diff_cat else None
    gap_from = diff_cat.get("gap_from_pct") if diff_cat else None
    grade = verdict.get("label") or "—"
    prev_week = week_label(w.get("previous_week"))
    cur_week_l = w.get("week_label") or week_label(w.get("week_start"))
    share = dom.get("share_pct")
    if share is None and dom and cited_answers:
        share = round(100.0 * dom.get("responses", 0) / cited_answers, 1)
    if share is None and dom:
        share = 100.0 * dom.get("responses", 0) / (cited_answers or 1)

    us = unsaid or {}
    said_sum = us.get("said_sum"); asked_sum = us.get("asked_sum")
    said_pct = round(100.0 * said_sum / asked_sum, 1) if said_sum is not None and asked_sum else None
    title = (f"{name} AI 추천 1위 {leader['name']} — 답 {asked_sum}편 중 {said_sum}편에만 나왔습니다 | 반문(反問)"
             if said_sum is not None else
             f"{name} AI 추천 2026-52주 1위 {leader['name']} {fmt_num(leader.get('score'), 4)} — 반문(反問)")
    flip_txt = (f"{prev_week} 1위 ‘{leader_from}’ → {cur_week_l} 1위 ‘{leader['name']}’ (1위 역전)"
                if flipped else f"{prev_week}·{cur_week_l} 모두 1위 ‘{leader['name']}’")
    desc = (f"2026-52주 GenRank.com {name} 실측: 1위 {leader['name']}({fmt_num(leader.get('score'), 4)})"
            + (f", 2위 {second['name']}({fmt_num(second.get('score'), 4)}), 1위 격차 {gap}%" if second else "")
            + (f". 이번 주 1위 이름은 최근 4주 답 {asked_sum}편 중 {said_sum}편({said_pct}%)에만 나왔습니다." if said_sum is not None else "")
            + f" {flip_txt}. 인용 답변 {cited_answers}개 중 최다 도메인 {dom.get('domain', '—')}({share}%). "
            + f"AI가 추천한 답에서 빠진 1위·지난주 판도·출처 쏠림을 짚는 반문 3개와 GenRank.com 원문 링크.")

    # ranking rows (top 5)
    rank_rows = "".join(
        f"<tr><td>{r.get('rank')}</td><td>{esc(r.get('name'))}</td><td>{fmt_num(r.get('score'), 4)}</td>"
        f"<td>{esc((str(r.get('previous_rank')) if r.get('previous_rank') else '신규'))}</td></tr>"
        for r in rk[:5]
    )
    # 4-week flow of the leader
    hist = p.get("history") or {}
    flow = ""
    for s in hist.get("series") or []:
        if s.get("name") == leader["name"] or s.get("slug") == leader.get("slug"):
            pts = [str(pt.get("rank")) for pt in s.get("points") or []][-4:]
            flow = " → ".join(pts)
            break
    # per-surface AI
    surf_rows = "".join(
        f"<tr><td>{esc(ps.get('name'))}</td><td>{esc(ps.get('top_name'))} {ps.get('top_mentions')}/{ps.get('trials')}</td>"
        f"<td>{'예' if ps.get('is_leader_top') else '아니오'}</td></tr>"
        for ps in (verdict.get("per_surface") or [])
    )
    # citation types (top 4 named)
    types = (ix.get("types") or [])
    named = [t for t in types if t.get("type") not in ("other", "reference")][:4]
    type_rows = "".join(
        f"<tr><td>{esc(type_label(t.get('type')))}</td><td>{t.get('responses')}개</td><td>{t.get('cited_pct')}%</td></tr>"
        for t in named
    )
    qs = build_questions(p, diff_cat)
    q_html = "".join(f"<li>{esc(q)}</li>" for q in qs)

    unsaid_ai_html = ""
    if unsaid and unsaid.get("said") and unsaid_ids:
        rr = []
        for i, cid in enumerate(unsaid_ids):
            sv = unsaid["said"][i] if i < len(unsaid["said"]) else None
            av = unsaid["asked"][i] if i < len(unsaid["asked"]) else None
            rr.append(f"<tr><td>{esc(AI_LABEL.get(cid, cid))}</td><td>{av}번 중 <strong>{sv}번</strong></td></tr>")
        unsaid_ai_html = f"""
<section class="panel" id="unsaid-ai">
  <div class="panel-head"><h2 class="panel-title">어느 AI가 이번 주 1위 이름을 말했나 — 최근 4주</h2><span class="panel-badge">정적 계산</span></div>
  <div class="table-wrap"><table class="cat-table"><thead><tr><th>AI 표면</th><th>1위 ‘{esc(leader['name'])}’이 언급된 답</th></tr></thead><tbody>{''.join(rr)}</tbody></table></div>
  <p class="sect-note">‘알고도 말하지 않았다’는 같은 AI가 최근 4주에 이 이름을 한 번 이상 말했다는 뜻이며, AI의 속마음을 잰 것이 아닙니다. 전체 52개 품목 표: <a href="/unsaid">/unsaid</a> · 출처: <a href="{SITE_GENRANK}{esc(key)}" target="_blank" rel="noopener">GenRank.com {esc(name)}</a></p>
</section>"""

    # example-answer rebuttal cards for the 4 main categories (from build_static_example.analyze)
    example_block = ""
    if bse is not None and key in EXAMPLE_IDS:
        ex = next(x for x in bse.EXAMPLES if x["key"] == key)
        a = bse.analyze(p, ex["text"], diff_cat)
        om = (a.get("omitted") or [{}])[0]
        claimed = a.get("claim") or {}
        ws = claimed.get("weekly") or {}
        example_block = f"""
<section class="panel cat-example" id="example">
  <h2>예시 — AI가 “{esc(ex['text'][:32])}…”라고 답했다면</h2>
  <p class="panel-sub">이 카테고리의 예시 답(가상)을 같은 규칙으로 정적으로 판정한 결과입니다. <a href="/?key={esc(key)}">앱에서 직접 답을 붙여넣어 보기 →</a> · <a href="/#ex-{esc(ex['id'])}">첫 화면 정적 예시 전체 보기 →</a></p>
  <div class="rebut-cards">
    <article class="rebut-card rc-missing"><div class="rebut-head"><span class="rebut-no">①</span><span class="rebut-type">누락</span></div>
      <h3 class="rebut-title">이번 주 종합 1위 ‘{esc(om.get('name') or leader['name'])}’가 이 답에 없습니다</h3><p class="rebut-p">{esc(om.get('why') or '')} · 4주 언급 합계 {om.get('total4', '—')}회({om.get('rank4', '—')}위)</p></article>
    <article class="rebut-card rc-expiry"><div class="rebut-head"><span class="rebut-no">②</span><span class="rebut-type">유통기한</span><span class="claim-label">{esc(a.get('verdict') or '—')}</span></div>
      <h3 class="rebut-title">‘{esc(claimed.get('display') or '—')}’ 주장 판정: {esc(a.get('verdict') or '—')}</h3><p class="rebut-p">답의 1순위 ‘{esc((a.get('primary') or {}).get('display') or '—')}’ · 이번 주 {esc(str(ws.get('rank') or '—'))}위{(' · score ' + fmt_num(ws.get('score'), 4)) if ws.get('score') else ''} · 이번 주 1위 {esc(leader['name'])} {fmt_num(leader.get('score'), 4)}</p></article>
    <article class="rebut-card rc-bias"><div class="rebut-head"><span class="rebut-no">③</span><span class="rebut-type">쏠림</span></div>
      <h3 class="rebut-title">인용 답변 {cited_answers}개 중 {dom.get('responses', '—')}개({share}%)가 {esc(dom.get('domain', '—'))}</h3><p class="rebut-p">최다 유형 {esc(type_label(top_type.get('type')))} {top_type.get('responses', '—')}개({top_type.get('cited_pct', '—')}%) · 유형 HHI {ix.get('hhi', '—')}</p></article>
  </div>
</section>"""

    ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{name} — GenRank.com {cur_week_l} AI 추천 순위",
        "url": f"{SITE}/category/{slug}",
        "dateModified": p.get("meta", {}).get("generated_at"),
        "itemListElement": [
            {"@type": "ListItem", "position": r.get("rank"), "name": r.get("name"),
             "description": f"score {r.get('score')}, previous rank {r.get('previous_rank')}"}
            for r in rk[:5]
        ],
    }

    body = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#f7f4ee">
<link rel="canonical" href="{SITE}/category/{slug}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="반문(反問)">
<meta property="og:title" content="{esc(name)} — 2026-52주 1위 {esc(leader['name'])} {fmt_num(leader.get('score'), 4)} | 반문(反問)">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}/category/{slug}">
<meta property="og:image" content="{SITE}/assets/og/category/{slug}.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(name)} 2026-52주 1위 {esc(leader['name'])} {fmt_num(leader.get('score'), 4)} — 반문(反問)">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(name)} — 2026-52주 AI 추천 1위 {esc(leader['name'])} | 반문(反問)">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/assets/og/category/{slug}.png">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css">
<link rel="stylesheet" href="/category.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="cat-page">
<a class="skip-link" href="#main">본문으로 건너뛰기</a>
<header class="topbar">
  <a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2.5h12v19l-2.5-1.8L13 21.5l-2.5-1.8L8 21.5l-2-1.6z"/><path d="M9 7h6M9 11h6M9 15h4"/></svg></span><span class="brand-text">반문 <small>답에서 질문을 되찾습니다</small></span></a>
  <span class="topbar-week"><strong>{esc(cur_week_l)}</strong> · {esc(str(w.get('week_start') or '')[5:])} 측정</span>
</header>
<main id="main">
<nav class="crumbs" aria-label="경로"><a href="/">반문 홈</a> <span aria-hidden="true">›</span> <a href="/discover.html">52개 카테고리 발견 보고서</a> <span aria-hidden="true">›</span> <span>{esc(name)}</span></nav>

<section class="hero cat-hero">
  <p class="eyebrow">카테고리별 반문 리포트 · GenRank.com {esc(cur_week_l)} ({esc(w.get('week_start'))}) 실측</p>
  <h1 class="hero-title" id="catTitle">{esc(name)} — 이번 주 1위는 {esc(leader['name'])} {fmt_num(leader.get('score'), 4)}</h1>
  <p class="hero-lede">{esc(flip_txt)}{f' · 1위 격차 {gap}% (지난주 {gap_from}%)' if gap is not None else ''}. AI에게 ‘{esc(name)} 추천해 줘’라고 물었을 때 받은 답이 이번 주 실측과 어떻게 다른지, <strong>누락·유통기한·쏠림</strong> 세 장의 반문 카드와 <strong>반문 3개</strong>로 짚습니다.</p>
  <div class="cat-cta">
    <a class="btn primary" href="/?key={esc(key)}">내 AI 답에 이름마다 질문 찾기 →</a>
    <a class="btn" href="{SITE_GENRANK}{esc(key)}" target="_blank" rel="noopener">GenRank.com ‘{esc(name)}’ 원문 ↗</a>
  </div>
</section>

{asked_section(key, name)}<section class="panel" id="numbers">
  <div class="panel-head"><h2 class="panel-title">{esc(cur_week_l)} {esc(name)} 순위와 언급 횟수</h2><span class="panel-badge">원문 수치 · 출처: GenRank.com</span></div>
  <table class="cat-table">
    <thead><tr><th>항목</th><th>값</th></tr></thead>
    <tbody>
      <tr><td>종합 1위</td><td><strong>{esc(leader['name'])}</strong> · score <strong>{fmt_num(leader.get('score'), 4)}</strong> · 지난주 {esc(str(leader.get('previous_rank') or '신규'))}위</td></tr>
      <tr><td>2위</td><td>{esc(second['name']) + ' · ' + fmt_num(second.get('score'), 4) if second else '—'}</td></tr>
      <tr><td>1위 격차</td><td><strong>{gap}%</strong> (지난주 {gap_from}%) — 5% 미만이면 “선두 불확실” 주의</td></tr>
      <tr><td>지난주 대비</td><td>{esc(diff_cat.get('text') if diff_cat else '—')}</td></tr>
      <tr><td>AI 합의 등급</td><td>{esc(grade)} · 4주 표면별 1위를 꼽은 AI {verdict.get('top_surface_count')}/{verdict.get('surface_count')}곳 (가중치 {verdict.get('top_surface_weight_pct')}%)</td></tr>
      <tr><td>최근 4주 1위 흐름</td><td>{esc(flow) if flow else '—'}</td></tr>
      <tr><td>인용 답변</td><td>{cited_answers} / {answers_total} · 최다 도메인 <strong>{esc(dom.get('domain', '—'))}</strong> {dom.get('responses', '—')}답변 ({share}%)</td></tr>
      <tr><td>최다 출처 유형</td><td>{esc(type_label(top_type.get('type')))} {top_type.get('responses', '—')}개 ({top_type.get('cited_pct', '—')}%) · 유형 HHI {ix.get('hhi', '—')}</td></tr>
      <tr><td>1위 이름이 나온 답 <small>(최근 4주)</small></td><td>{f"<strong>{asked_sum}편 중 {said_sum}편 ({said_pct}%)</strong> — 6개 AI × 32답변. <a href='/unsaid'>52개 품목 비교</a>" if said_sum is not None else '—'}</td></tr>
      <tr><td>측정 주 · 방법론</td><td>{esc(cur_week_l)} · week_start {esc(w.get('week_start'))} · 방법론 v{esc(w.get('methodology_version'))}</td></tr>
    </tbody>
  </table>
  <p class="sect-note">모든 값은 <a href="{SITE_GENRANK}{esc(key)}" target="_blank" rel="noopener">GenRank.com {esc(name)}</a> 공개 API v2 원문에서 이 카테고리 스냅샷으로 그대로 옮겼습니다. 원문 대조 방법은 <a href="/verify.html">verify.html</a>·<a href="/discover.html">발견 보고서</a>에 있습니다. AI 추천 빈도 기준이며 품질·판매 순위가 아닙니다.</p>
</section>

<section class="panel" id="cards">
  <h2 class="panel-title">세 장의 반문 카드 — 2026-52주 실측으로</h2>
  <div class="rebut-cards">
    <article class="rebut-card rc-missing">
      <div class="rebut-head"><span class="rebut-no">①</span><span class="rebut-type">누락</span><span class="badge-raw">원문 수치</span></div>
      <h3 class="rebut-title">이번 주 종합 1위 ‘{esc(leader['name'])}’가 빠진 답</h3>
      <p class="rebut-p">이번 주({esc(cur_week_l)}) 종합 1위는 {esc(leader['name'])}({fmt_num(leader.get('score'), 4)})입니다. 2위는 {esc(second['name'] + ' (' + fmt_num(second.get('score'), 4) + ')') if second else '—'}, 1위 격차 {gap}%.</p>
      <p class="rebut-p">6개 AI 최다 언급: {esc(' · '.join(f"{s.get('name')} {s.get('top_name')} {s.get('top_mentions')}/{s.get('trials')}" for s in (verdict.get('per_surface') or [])[:3]))} 등 — AI마다 꼽는 1순위가 다릅니다.</p>
    </article>
    <article class="rebut-card rc-expiry">
      <div class="rebut-head"><span class="rebut-no">②</span><span class="rebut-type">유통기한</span><span class="claim-label">{'기준 주에 따라 엇갈림' if flipped else '이번 주 데이터와 일치'}</span></div>
      <h3 class="rebut-title">{f"지난주({prev_week}) 1위는 ‘{leader_from}’였다" if flipped else f"이번 주·지난주 1위 모두 ‘{leader['name']}’"}</h3>
      <p class="rebut-p">{esc(diff_cat.get('text') if diff_cat else '')}</p>
      <p class="rebut-p">‘{esc(second['name'] if second else leader['name'])}가 가장 인기’ 같은 문장은 <strong>기준 주</strong>를 밝혀야 합니다. 이번 주 1위는 {esc(leader['name'])} {fmt_num(leader.get('score'), 4)}입니다.</p>
    </article>
    <article class="rebut-card rc-bias">
      <div class="rebut-head"><span class="rebut-no">③</span><span class="rebut-type">쏠림</span><span class="badge-raw">원문 수치</span></div>
      <h3 class="rebut-title">인용 답변 {cited_answers}개 중 {dom.get('responses', '—')}개({share}%)가 {esc(dom.get('domain', '—'))}</h3>
      <p class="rebut-p">최다 구체 유형은 ‘{esc(type_label(top_type.get('type')))}’ {top_type.get('responses', '—')}개({top_type.get('cited_pct', '—')}%), 출처 유형 HHI {ix.get('hhi', '—')}. AI별 최다 인용 도메인은 6곳 중 {ix.get('distinct_ai_top_domains', '—')}곳에서 서로 다릅니다.</p>
      <div class="table-wrap"><table class="cat-table">
        <thead><tr><th>출처 유형</th><th>응답</th><th>인용 답변 대비</th></tr></thead>
        <tbody>{type_rows}</tbody>
      </table></div>
    </article>
  </div>
  <p class="sect-note">출처: GenRank.com <a href="{SITE_GENRANK}{esc(key)}" target="_blank" rel="noopener">카테고리 원문</a> · 측정 주 {esc(cur_week_l)} ({esc(w.get('week_start'))}) · 방법론 v{esc(w.get('methodology_version'))}. 이 판정은 AI 추천 빈도·인용 통계에 대한 대조이며 제품 품질·안전·판매량을 판정하지 않습니다.</p>
</section>

<section class="panel" id="questions">
  <h2 class="panel-title">AI 채팅창에 그대로 붙여넣을 반문 3개</h2>
  <ol class="ask-list">{q_html}</ol>
  <p class="sect-note">반문을 보낸 뒤 받은 2차 답변을 앱의 <strong>왕복 감사</strong>에 붙여넣으면 ① 누락 1위 보완 ② 순위 주장 교정 ③ 출처 보강을 Before/After로 판정합니다. <a href="/?key={esc(key)}">앱에서 이 카테고리 열기 →</a></p>
</section>
{example_block}
{unsaid_ai_html}
<section class="panel" id="rankings">
  <div class="panel-head"><h2 class="panel-title">2026-52주 종합 순위 상위 5</h2><span class="panel-badge">출처: GenRank.com</span></div>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>순위</th><th>브랜드</th><th>score</th><th>지난주</th></tr></thead>
    <tbody>{rank_rows}</tbody>
  </table></div>
  <p class="sect-note"><a href="{SITE_GENRANK}{esc(key)}" target="_blank" rel="noopener">GenRank.com {esc(name)} 전체 순위 보기 ↗</a> · 카테고리 상위 일부만 표시합니다(GenRank.com 라이선스).</p>
</section>

<section class="panel" id="surfaces">
  <h2 class="panel-title">6개 AI가 가장 많이 언급한 브랜드 (최근 4주 · 표면별 32답변)</h2>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>AI 표면</th><th>최다 언급</th><th>이번 주 1위를 1위로 꼽았나</th></tr></thead>
    <tbody>{surf_rows}</tbody>
  </table></div>
  <p class="sect-note">가중치: {esc(' / '.join(f"{s.get('name')} {s.get('weight_pct')}%" for s in (verdict.get('per_surface') or [])))}. 원문: <a href="{SITE_GENRANK}{esc(key)}" target="_blank" rel="noopener">GenRank.com</a> · <a href="/verify.html">verify.html 원문 대조표</a></p>
</section>

<section class="panel" id="more">
  <h2 class="panel-title">이 카테고리에서만 볼 수 있는 것 · 다음 링크</h2>
  <ul class="cat-links">
    <li><a href="/unsaid">AI는 1위를 알고도 5번 중 4번은 말하지 않았습니다</a> — 52개 품목 × AI 6곳, 답 8,840편 중 1,953편(22.1%)에만 1위 이름</li>
    <li><a href="/discover.html">52개 카테고리 발견 보고서</a> — 52곳 중 49곳(94.2%)에서 최다 인용 출처가 blog.naver.com, 1위 격차 3% 미만 11곳 중 9곳이 다음 주 1위 역전</li>
    <li><a href="/?key={esc(key)}">앱에서 ‘{esc(name)}’ 반문 만들기</a> — AI 답을 붙여넣으면 누락·유통기한·쏠림 카드와 왕복 감사</li>
    <li><a href="/verify.html">정적 검증 페이지</a> — API 원문 ↔ 화면 수치 대조 26/26 + 다른 카테고리 33/33 + 오류→복구 4/4</li>
    <li><a href="{SITE_GENRANK}{esc(key)}" target="_blank" rel="noopener">GenRank.com 원문 카테고리 페이지</a></li>
    <li><a href="/category/">전체 카테고리 페이지 목록 (52)</a></li>
  </ul>
  <p class="sect-note">다른 카테고리: {', '.join(f'<a href="/category/{r["slug"]}">{esc(r["name_ko"])}</a>' for r in all_rows if r["slug"] != slug and r["key"] in EXAMPLE_IDS)}</p>
</section>

<footer class="site-footer">
  <p>측정 주 <strong>{esc(cur_week_l)}</strong> ({esc(w.get('week_start'))}) · 방법론 v{esc(w.get('methodology_version'))} · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님</p>
  <p>반문(反問) — 답에서 질문을 되찾습니다 · <a href="/">홈</a> · <a href="/discover.html">발견 보고서</a> · <a href="/verify.html">검증</a> · <a href="/category/">카테고리 목록</a></p>
</footer>
</main>
</body>
</html>
"""
    return title, body


def make_og(rows: list[dict]) -> None:
    """Render 1200×630 og images with Pillow (Korean font Noto Sans CJK KR)."""
    from PIL import Image, ImageDraw, ImageFont
    OG_DIR.mkdir(parents=True, exist_ok=True)
    font_path = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
    if not Path(font_path).exists():
        print("og: font not found, skipped")
        return
    f_eyebrow = ImageFont.truetype(font_path, 26)
    f_title = ImageFont.truetype(font_path, 62)
    f_sub = ImageFont.truetype(font_path, 34)
    f_stat = ImageFont.truetype(font_path, 34)
    f_small = ImageFont.truetype(font_path, 22)

    def text_w(draw, s, font):
        return draw.textlength(s, font=font)

    def wrap(draw, s, font, maxw):
        words = s.split(" ")
        lines, cur = [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if text_w(draw, t, font) <= maxw:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    for r in rows:
        im = Image.new("RGB", (1200, 630), "#f7f4ee")
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 1200, 14], fill="#1f4d3f")
        d.text((60, 46), "반문(反問) · 카테고리별 반문 리포트 · GenRank.com 2026-52주 실측", font=f_eyebrow, fill="#1f4d3f", stroke_width=1, stroke_fill="#1f4d3f")
        # title
        ty = 100
        for ln in wrap(d, f"{r['name_ko']}", f_title, 1080)[:2]:
            d.text((60, ty), ln, font=f_title, fill="#1b1a17", stroke_width=2, stroke_fill="#1b1a17")
            ty += 76
        d.text((60, ty + 8), f"이번 주 1위 {r['leader']} {r['score']}", font=f_sub, fill="#1b1a17", stroke_width=1, stroke_fill="#1b1a17")
        ty += 78
        # stat pills (2) + one plain line
        pills = [f"2위와 격차 {r['gap']}%", r["flip"], f"1위 이름이 나온 답 {r.get('said', '—')}/{r.get('asked', '—')}편"]
        x = 60
        for i, ptext in enumerate(pills[:2]):
            tw = text_w(d, ptext, f_stat)
            w = int(min(tw + 36, 340))
            d.rounded_rectangle([x, ty, x + w, ty + 64], radius=14, fill="#ffffff", outline="#d3cabb", width=3)
            d.text((x + 18, ty + 13), ptext, font=f_stat, fill="#1b1a17")
            x += w + 16
        d.text((60, ty + 82), pills[2] + f" · 최다 인용 {r['domain']} {r['share']}%", font=f_stat, fill="#4b5750")
        # footer
        d.line([60, 520, 1140, 520], fill="#d3cabb", width=2)
        d.text((60, 540), f"genrank-crosscheck.vercel.app/category/{r['slug']}", font=f_small, fill="#1f4d3f", stroke_width=1, stroke_fill="#1f4d3f")
        d.text((60, 576), "출처: GenRank.com · AI 추천 빈도 기준 · 품질·판매 순위 아님", font=f_small, fill="#6f695e")
        im.save(OG_DIR / f"{r['slug']}.png", optimize=True)


def index_html(rows: list[dict]) -> str:
    items = ""
    for r in rows:
        flip = " <span class=\"badge-flip\">1위 역전</span>" if r["flipped"] else ""
        items += (f'<li class="cat-li"><a href="/category/{r["slug"]}"><strong>{esc(r["name_ko"])}</strong></a>'
                  f'<span class="cat-li-sub">1위 {esc(r["leader"])} {r["score"]} · 격차 {r["gap"]}% · {esc(r["grade"])}{flip}</span></li>')
    return f"""<!doctype html>
<html lang="ko"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>카테고리별 반문 리포트 52개 — 반문(反問) · GenRank.com 2026-52주</title>
<meta name="description" content="GenRank.com 2026-52주 실측으로 만든 52개 카테고리별 반문 리포트 목록. 아기침대·공기청정기·커피머신·호텔 등 카테고리마다 고유 주소와 1위·격차·출처 쏠림·반문 3개를 제공합니다.">
<link rel="canonical" href="{SITE}/category/">
<meta property="og:title" content="카테고리별 반문 리포트 52개 — 반문(反問)">
<meta property="og:description" content="52개 카테고리별 2026-52주 실측 1위·1위 격차·출처 쏠림·반문 3개.">
<meta property="og:image" content="{SITE}/assets/og-image.png">
<meta property="og:url" content="{SITE}/category/">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/category.css">
</head><body class="cat-page">
<header class="topbar"><a class="brand" href="/"><span class="brand-text">반문 <small>답에서 질문을 되찾습니다</small></span></a><span class="topbar-week"><strong>2026-52주</strong> · 12-20 측정</span></header>
<main id="main">
<nav class="crumbs"><a href="/">반문 홈</a> <span aria-hidden="true">›</span> <span>카테고리 목록</span></nav>
<section class="hero cat-hero"><h1 class="hero-title">카테고리별 반문 리포트 — 52개</h1>
<p class="hero-lede">GenRank.com 2026-52주 실측으로 만든 카테고리 전용 페이지입니다. 각 페이지는 고유 주소(<code>/category/&lt;slug&gt;</code>)와 고유 제목·설명·og:image를 가지며, 1위·1위 격차·51→52 변동·출처 쏠림·반문 3개를 JS 없이 읽을 수 있습니다.</p>
<p><a class="btn primary" href="/">앱에서 AI 답 붙여넣고 반문 만들기 →</a> <a class="btn" href="/discover.html">52개 카테고리 발견 보고서</a></p></section>
<section class="panel"><h2 class="panel-title">52개 카테고리</h2><ul class="cat-list">{items}</ul></section>
<footer class="site-footer"><p>측정 주 2026-52주 (2026-12-20) · 출처: GenRank.com · AI 추천 빈도 기준 · 품질·판매 순위 아님</p></footer>
</main></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-og", action="store_true")
    args = ap.parse_args()

    diff = json.loads((ROOT / "data" / "diff.json").read_text(encoding="utf-8"))
    diff_by_key = {c["key"]: c for c in diff["categories"]}
    findings = json.loads((ROOT / "data" / "findings.json").read_text(encoding="utf-8")) if (ROOT / "data" / "findings.json").exists() else {}
    unsaid_data = json.loads((ROOT / "data" / "unsaid.json").read_text(encoding="utf-8")) if (ROOT / "data" / "unsaid.json").exists() else {}
    unsaid_by_key = {c["key"]: c for c in unsaid_data.get("categories", [])}
    unsaid_ids = [a["id"] for a in unsaid_data.get("ais", [])]
    bse = load_example_module()

    payloads = []
    for f in sorted(glob.glob(str(FEATURED / "*.json"))):
        payloads.append(json.loads(Path(f).read_text(encoding="utf-8")))

    rows = []
    for p in payloads:
        key = p["category"]["key"]
        rk = p["rankings"]
        ix = (p.get("citations") or {}).get("index") or {}
        dom = ix.get("top_domain") or {}
        ca = ix.get("cited_answers") or 0
        share = round(100.0 * dom.get("responses", 0) / ca, 1) if ca else 0.0
        dc = diff_by_key.get(key)
        rows.append({
            "key": key, "slug": slug_of(key), "name_ko": p["category"]["name_ko"],
            "leader": rk[0]["name"], "score": fmt_num(rk[0].get("score"), 4),
            "second": rk[1]["name"] if len(rk) > 1 else "—",
            "gap": gap_of(rk), "grade": (p.get("verdict") or {}).get("label") or "—",
            "flipped": bool(dc and dc.get("flipped")), "domain": dom.get("domain", "—"),
            "share": share,
            "flip": ("1위 역전" if (dc and dc.get("flipped")) else "1위 유지"),
            "said": (unsaid_by_key.get(key) or {}).get("said_sum"),
            "asked": (unsaid_by_key.get(key) or {}).get("asked_sum"),
        })

    OUT_DIR.mkdir(exist_ok=True)
    for p, r in zip(payloads, rows):
        key = p["category"]["key"]
        title, html_text = page_html(p, diff_by_key.get(key), findings, rows, bse, unsaid_by_key.get(key), unsaid_ids)
        d = OUT_DIR / r["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(html_text, encoding="utf-8")

    (OUT_DIR / "index.html").write_text(index_html(rows), encoding="utf-8")

    # sitemap + robots
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in [f"{SITE}/", f"{SITE}/unsaid", f"{SITE}/discover.html", f"{SITE}/verify.html", f"{SITE}/category/"] + [f"{SITE}/category/{r['slug']}" for r in rows]:
        sm.append(f"  <url><loc>{u}</loc><lastmod>2026-12-22</lastmod></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: https://genrank-crosscheck.vercel.app/sitemap.xml\n", encoding="utf-8")

    if not args.no_og:
        make_og(rows)

    print(f"built {len(rows)} category pages + index + sitemap.xml + robots.txt")
    print("slugs:", ", ".join(f"{r['key']}→{r['slug']}" for r in rows if r['key'] in MAIN_SLUGS))


if __name__ == "__main__":
    main()

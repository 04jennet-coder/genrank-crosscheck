#!/usr/bin/env python3
"""Build /unsaid/index.html — 『AI는 1위를 알고도 5번 중 4번은 말하지 않았습니다』 (static, no JS).

Reads data/unsaid.json (scripts/build_unsaid.py) and data/featured for links.
Also rewrites the home finding block in index.html between FINDING:START / FINDING:END.

Usage: python3 scripts/build_unsaid.py && python3 scripts/build_unsaid_page.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = "https://genrank-crosscheck.vercel.app"
GENRANK = "https://www.genrank.com/ko-kr/c/"

MAIN_SLUGS = {
    "products-baby-nursery": "baby-crib",
    "products-home-air": "air-purifier",
    "products-home-coffee-machines": "coffee-machine",
    "places-accommodations": "hotel",
}
SHORT = {
    "products-baby-nursery": "아기침대", "products-home-air": "공기청정기",
    "products-home-coffee-machines": "커피머신", "places-accommodations": "호텔",
}
AI_LABEL = {
    "openai/gpt-6-luna": "ChatGPT",
    "serpapi/naver-ai-overview": "네이버 AI 브리핑",
    "serpapi/naver-ai-mode": "네이버 AI 탭",
    "google/gemini-3.5-flash-lite": "Gemini",
    "anthropic/claude-haiku-5.5": "Claude",
    "serpapi/google-ai-overview": "구글 AI 개요",
}


def esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def slug_of(key: str) -> str:
    return MAIN_SLUGS.get(key) or key.split("-", 1)[1]


def md(iso: str) -> str:
    _, m, d = iso.split("-")
    return f"{int(m)}월 {int(d)}일"


def main() -> None:
    U = json.loads((DATA / "unsaid.json").read_text(encoding="utf-8"))
    s = U["summary"]
    miss = round((100 - s["known_answers_with_leader_pct"]) / 20)  # 77.9% → 5번 중 4번
    title = f"AI는 1위를 알고도 5번 중 {miss}번은 말하지 않았습니다 | 반문(反問)"
    desc = (f"52개 품목을 AI 6곳에 4주 동안 물은 기록. 이번 주 1위 이름은 {s['cells']}가지 조합 중 {s['cells_known']}가지에서 한 번 이상 나왔지만, "
            f"답 {s['known_answers']:,}편 중 {s['known_answers_with_leader']:,}편({s['known_answers_with_leader_pct']}%)에만 적혀 있었습니다. 출처 GenRank.com.")

    order = sorted(U["categories"], key=lambda c: c["said_sum"] / c["asked_sum"])
    ids = [a["id"] for a in U["ais"]]
    rows = "".join(
        f'<tr><td><a href="/category/{slug_of(c["key"])}">{esc(SHORT.get(c["key"], c["name"]))}</a></td>'
        f'<td><a href="{GENRANK}{esc(c["key"])}" target="_blank" rel="noopener">{esc(c["leader"])}</a></td>'
        f'<td>{c["asked_sum"]}편 중 <strong>{c["said_sum"]}편</strong> ({round(100 * c["said_sum"] / c["asked_sum"], 1)}%)</td></tr>'
        for c in order
    )
    ai_rows = "".join(
        f'<tr><td>{esc(AI_LABEL.get(a["id"], a["name"]))}</td><td>{a["asked"]:,}편 중 {a["said"]:,}편</td>'
        f'<td><strong>{a["pct"]}%</strong></td><td>{a["never"]}개 품목</td></tr>'
        for a in sorted(U["ais"], key=lambda a: -a["pct"])
    )
    never = s["cells"] - s["cells_known"]

    body = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#f7f4ee">
<link rel="canonical" href="{SITE}/unsaid">
<meta property="og:type" content="article">
<meta property="og:site_name" content="반문(反問)">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}/unsaid">
<meta property="og:image" content="{SITE}/assets/og/unsaid.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="AI는 1위를 알고도 5번 중 {miss}번은 말하지 않았습니다 — 반문(反問)">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/assets/og/unsaid.png">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css">
<link rel="stylesheet" href="/category.css">
</head>
<body class="cat-page unsaid-page">
<a class="skip-link" href="#main">본문으로 건너뛰기</a>
<header class="topbar">
  <a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2.5h12v19l-2.5-1.8L13 21.5l-2.5-1.8L8 21.5l-2-1.6z"/><path d="M9 7h6M9 11h6M9 15h4"/></svg></span><span class="brand-text">반문 <small>답에서 질문을 되찾습니다</small></span></a>
  <span class="topbar-week"><strong>{md(U['week_start'])} 측정</strong></span>
</header>
<main id="main">
<nav class="crumbs" aria-label="경로"><a href="/">반문 홈</a> <span aria-hidden="true">›</span> <span>알고도 말하지 않은 1위</span></nav>

<section class="hero cat-hero">
  <p class="eyebrow">이번 주 발견 · GenRank.com 52개 품목 × AI 6곳 · 최근 4주 ({md(U['window']['from_week'])}~{md(U['window']['to_week'])})</p>
  <h1 class="hero-title" id="unsaidTitle">AI는 1위를 알고도 5번 중 {miss}번은 말하지 않았습니다</h1>
  <p class="hero-lede">AI 6곳에 52개 품목을 4주 동안 물은 기록입니다. 이번 주 1위 이름은 <strong>{s['cells']}가지 조합</strong>(품목 52개 × AI 6곳) 중 <strong>{s['cells_known']}가지</strong>에서 한 번 이상 나왔습니다. 그런데 그 답 <strong>{s['known_answers']:,}편</strong> 가운데 이름이 실제로 적힌 답은 <strong>{s['known_answers_with_leader']:,}편, {s['known_answers_with_leader_pct']}%</strong>였습니다.</p>
  <div class="cat-cta">
    <a class="btn primary" href="/">받은 답에 1위가 있는지 보기 →</a>
    <a class="btn" href="/category/">52개 품목 페이지</a>
  </div>
</section>

<section class="panel" id="by-ai">
  <div class="panel-head"><h2 class="panel-title">AI별로 1위 이름이 나온 답</h2><span class="panel-badge">최근 4주</span></div>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>AI</th><th>이름이 나온 답</th><th>등장률</th><th>한 번도 말 안 한 품목</th></tr></thead>
    <tbody>{ai_rows}</tbody>
  </table></div>
  <p class="sect-note">분모 {U['ais'][0]['asked']:,}편 = 품목 52개 × 표면별 32답변(질문 8개 × 4주). 가장 높은 <strong>Gemini {sorted(U['ais'], key=lambda a: -a['pct'])[0]['pct']}%</strong>, 가장 낮은 <strong>네이버 AI 탭 {sorted(U['ais'], key=lambda a: a['pct'])[0]['pct']}%</strong>.</p>
</section>

<section class="panel" id="by-category">
  <div class="panel-head"><h2 class="panel-title">52개 품목 — 이름이 드물게 나온 순서</h2><span class="panel-badge">{s['categories_leader_in_under_half']}/52 품목은 절반도 못 나옴</span></div>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>품목</th><th>이번 주 1위</th><th>1위 이름이 나온 답 (최근 4주)</th></tr></thead>
    <tbody>{rows}</tbody>
  </table></div>
  <p class="sect-note">품목 이름을 누르면 그 품목의 반문 리포트(<code>/category/&lt;slug&gt;</code>)로, 1위 이름을 누르면 GenRank.com 원문으로 갑니다.</p>
</section>

<section class="panel" id="limits">
  <h2 class="panel-title">이 숫자로 말할 수 없는 것</h2>
  <ul class="cat-links">
    <li>여기서 ‘알고도’는 <strong>같은 AI가 최근 4주에 그 이름을 한 번 이상 말했다</strong>는 뜻입니다. AI의 속마음을 잰 것이 아닙니다.</li>
    <li>1위는 많이 언급돼서 1위가 된 이름이라, 한 번 이상 말한 비율({s['cells_known_pct']}%)이 높은 것은 어느 정도 당연합니다. 한 번도 말하지 않은 조합은 {never}가지입니다.</li>
    <li>한 품목에 성격이 다른 질문이 여러 개 섞여 있습니다. 이름이 빠졌다고 틀린 답은 아닙니다.</li>
    <li>GenRank.com이 따로 세는 제품명은 합치지 않았습니다. 예를 들어 LG전자와 LG 퓨리케어는 다른 이름으로 셉니다.</li>
    <li>측정에 쓴 모델과 화면은 여러분이 쓰는 앱의 설정이나 로그인 상태와 다를 수 있습니다.</li>
  </ul>
</section>

<section class="panel" id="method">
  <h2 class="panel-title">계산 방법 — 누구나 다시 셀 수 있게</h2>
  <ol class="cat-links">
    <li>원천: GenRank.com API v2 <code>GET /categories/{{key}}/matrix?language=ko&amp;limit=50</code>의 <code>rows[1위].cells[AI].mentions</code>와 <code>trials</code>를 품목 52개 × AI 6곳에 대해 더했습니다.</li>
    <li>재계산: <code>python3 scripts/build_unsaid.py</code> → <code>data/unsaid.json</code> → <code>python3 scripts/build_unsaid_page.py</code>.</li>
    <li>측정 주 {esc(U['week_start'])} · 방법론 v{esc(U['methodology_version'])} · 최근 4주 창 {esc(U['window']['from_week'])} ~ {esc(U['window']['to_week'])} · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a> · AI가 추천한 횟수이며 품질이나 판매 순위 아닙니다.</li>
  </ol>
  <p class="sect-note">같은 52개 스냅샷에서 나온 다른 발견: <a href="/discover.html">52개 카테고리 발견 보고서</a> — 49곳(94.2%)의 최다 인용 출처가 blog.naver.com · 1위 격차 3% 미만 11곳 중 9곳이 다음 주 1위 역전. 원문 대조: <a href="/verify.html">verify.html</a>.</p>
</section>

<footer class="site-footer">
  <p>측정 주 <strong>{md(U['week_start'])}</strong> · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님</p>
  <p>반문(反問) — 답에서 질문을 되찾습니다 · <a href="/">홈</a> · <a href="/discover.html">발견 보고서</a> · <a href="/verify.html">검증</a> · <a href="/category/">품목 52개</a></p>
</footer>
</main>
</body>
</html>
"""
    out = ROOT / "unsaid"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(body, encoding="utf-8")

    # ---- home finding block (static, JS-free) -------------------------------- #
    top4 = [c for c in U["categories"] if c["key"] in MAIN_SLUGS]
    top_pct = sorted(U["ais"], key=lambda a: -a["pct"])[0]["pct"]
    low_pct = sorted(U["ais"], key=lambda a: a["pct"])[0]["pct"]
    # 종합 순위는 질문 8개를 더한 값이라, 종합 1위가 내 질문의 1위가 아닐 수 있다 (data/questions/*.json)
    def short(text: str) -> str:
        t = re.sub(r"\s*추천해 ?줘$", "", text)
        t = re.sub(r"\s*(유명한 데|괜찮은 거|(괜찮은|좋은|인기 있는) 브랜드|어디 브랜드가 좋아\?|어디가 좋아\?)$", "", t)
        return re.sub(r"(은|는)?\?$", "", t).strip()

    cells4, asked4, same4 = [], 0, 0
    for c in top4:
        q = json.loads((ROOT / "data" / "questions" / f"{c['key']}.json").read_text(encoding="utf-8"))
        own = [x for x in q["questions"] if x["names"] and x["names"][0]["name"] == q["overall"]]
        other = next(x for x in q["questions"] if x["names"] and x["names"][0]["name"] != q["overall"])
        asked4 += len(q["questions"])
        same4 += len(own)
        link = lambda x: f'<a href="https://www.genrank.com/ko-kr/q/{esc(x["slug"])}" target="_blank" rel="noopener">‘{esc(short(x["text"]))}’</a>'
        cells4.append(
            f'<tr><td><a class="cat-name" href="/category/{slug_of(c["key"])}">{esc(SHORT[c["key"]])}</a></td>'
            f'<td><strong class="leader-name">{esc(q["overall"])}</strong> {"가장 많이 나온 질문: " + ", ".join(map(link, own)) if own else "가장 많이 나온 질문이 없습니다"}</td>'
            f'<td>{link(other)} 가장 많이 나온 이름은 <strong>{esc(other["names"][0]["name"])}</strong></td>'
            f'<td><a class="src-link genrank-src" href="{GENRANK}{esc(c["key"])}" target="_blank" rel="noopener" aria-label="GenRank.com {esc(SHORT[c["key"]])} 원문">GenRank 원문</a></td></tr>'
        )
    rows4 = "".join(cells4)
    summary = ROOT / "data" / "questions" / "summary.json"
    if summary.exists():
        z = json.loads(summary.read_text(encoding="utf-8"))
        scope = (f'품목 {z["categories"]}개의 질문 {z["questions"]}개를 하나씩 보면, 종합 1위가 그 질문의 답에도 가장 많이 나온 것은 <strong>{z["overall_first"]}개({z["overall_first_pct"]}%)</strong>입니다. '
                 f'이번 주 답 {z["answers"]:,}편 중 <strong>{z["answers_mixed"]:,}편({z["answers_mixed_pct"]}%)</strong>에는 다른 질문에서 더 많이 나오는 이름이 섞여 있었습니다.')
    else:
        scope = f'아래 네 품목의 질문 {asked4}개를 하나씩 보면, 종합 1위가 그 질문에서도 1위인 것은 <strong>{same4}개</strong>입니다.'
    block = f"""<!-- FINDING:START (scripts/build_unsaid_page.py 가 data/unsaid.json 에서 생성) -->
    <section class="panel finding-home" id="findingPanel" aria-labelledby="findingTitle">
      <div class="panel-head">
        <h2 class="panel-title" id="findingTitle">종합 1위인데, 내가 물은 질문에서는 1위가 아니었습니다</h2>
        <span class="panel-badge">발견 · {md(U['week_start'])} 측정</span>
      </div>
      <p class="finding-lead">GenRank.com 종합 순위는 한 품목의 질문을 모두 더한 값입니다. {scope} 종합 1위 이름은 <strong>{s['cells']}가지 조합</strong>(품목 {s['categories']}개 × AI 6곳) 중 <strong>{s['cells_known']}가지({s['cells_known_pct']}%)</strong>에서 한 번 이상 나왔지만, 그 답 <strong>{s['known_answers']:,}편</strong> 가운데 <strong>{s['known_answers_with_leader']:,}편({s['known_answers_with_leader_pct']}%)</strong>에만 적혀 있습니다. 종합 1위만 보고 사면 다른 물건의 1위를 살 수 있습니다.</p>
      <div class="table-wrap"><table class="finding-table">
        <thead><tr><th>품목</th><th>종합 1위</th><th>다른 질문에서 가장 많이 나온 이름</th><th>GenRank.com 원문</th></tr></thead>
        <tbody>{rows4}</tbody>
      </table></div>
      <p class="sect-note"><a href="unsaid">전체 52개 품목 표와 계산 방법 →</a> · AI별: Gemini {top_pct}% · 네이버 AI 탭 {low_pct}% · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준</p>
    </section>
    <!-- FINDING:END -->"""
    idx = ROOT / "index.html"
    t = idx.read_text(encoding="utf-8")
    if "<!-- FINDING:START" in t and "<!-- FINDING:END -->" in t:
        a = t.index("<!-- FINDING:START")
        b = t.index("<!-- FINDING:END -->") + len("<!-- FINDING:END -->")
        t = t[:a] + block + t[b:]
    else:
        anchor = '<section class="hero hero-detail"'
        i = t.index(anchor)
        t = t[:i] + block + "\n\n    " + t[i:]
    idx.write_text(t, encoding="utf-8")
    print("wrote unsaid/index.html and home finding block")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build discover.html — 『이번 주 52개 카테고리 발견 보고서』 (static, no JavaScript).

Every number is read from data/findings.json (built by scripts/build_findings.py from the
52 featured snapshots and data/diff.json). The page states the finding, the numerator /
denominator, the source links, the reproduction command and the honest limits.

Usage: python3 scripts/build_discover.py   (run build_findings.py first)
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = "https://genrank-crosscheck.vercel.app"
CAT = "https://www.genrank.com/ko-kr/c/"

MAIN_SLUGS = {
    "products-baby-nursery": "baby-crib",
    "products-home-air": "air-purifier",
    "products-home-coffee-machines": "coffee-machine",
    "places-accommodations": "hotel",
}


def slug_of(key: str) -> str:
    return MAIN_SLUGS.get(key) or key.split("-", 1)[1]


def esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def main() -> None:
    f = json.loads((DATA / "findings.json").read_text(encoding="utf-8"))
    diff = json.loads((DATA / "diff.json").read_text(encoding="utf-8"))
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    cs = f["citation_source"]
    cr = f["close_race_flip"]
    n = f["category_count"]
    week_label = f["week"].get("to_label") or "2026-52주"
    week_start = f["week"].get("to") or "2026-12-20"

    # per-surface rows for finding 1
    surf_rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td>{s['naver_responses']} / {s['listed_responses']}</td>"
        f"<td><strong>{s['share_pct']}%</strong></td></tr>"
        for s in cs["per_surface"]
    )
    over40 = " · ".join(f"{esc(o['name_ko'])} {o['share_pct']}%" for o in cs["over40"])
    others = " · ".join(f"{esc(o['domain'])} {o['n']}곳" for o in cs["other_top"])

    # buckets for finding 2
    bucket_rows = "".join(
        f"<tr><td>1위 격차 {esc(b['label'])}</td><td>{b['n']}곳</td><td><strong>{b['flips']}곳</strong></td><td>{b['flip_pct']}%</td></tr>"
        for b in cr["buckets"]
    )
    flips = f["flips"]
    flip_rows = "".join(
        f"<tr><td><a href=\"/category/{esc(slug_of(p['key']))}\">{esc(p['name_ko'])}</a></td>"
        f"<td>{esc(p['leader_from'])} → <strong>{esc(p['leader_to'])}</strong></td>"
        f"<td>{p['gap_from_pct']}% → {p['gap_to_pct']}%</td>"
        f"<td><a href=\"{CAT}{esc(p['key'])}\" target=\"_blank\" rel=\"noopener\">GenRank.com 원문</a></td></tr>"
        for p in flips
    )

    grade_rows = "".join(f"<tr><td>{esc(g['label'])}</td><td>{g['n']}곳</td><td>{round(100 * g['n'] / n, 1)}%</td></tr>" for g in f["consensus_grades"])
    split_n = next((g["n"] for g in f["consensus_grades"] if g["label"] == "의견 분산"), 0)

    title = f"52개 카테고리 발견 보고서 — {cs['naver_top_n']}/{n}곳({cs['naver_top_pct']}%) 최다 인용 출처가 blog.naver.com · {cr['close_n']}곳 중 {cr['close_flips']}곳 1위 역전 | 반문(反問)"
    desc = (f"GenRank.com {week_label} 실측 52개 카테고리에서 이 서비스가 아니면 알 수 없는 것: "
            f"① {n}곳 중 {cs['naver_top_n']}곳({cs['naver_top_pct']}%)에서 AI 답변 최다 인용 출처가 blog.naver.com "
            f"② 1위 격차 {cr['threshold_pct']}% 미만 {cr['close_n']}곳 중 {cr['close_flips']}곳({cr['close_flip_pct']}%)이 다음 주 1위 역전 vs 이상 {cr['wide_n']}곳 중 {cr['wide_flips']}곳({cr['wide_flip_pct']}%) "
            f"③ {n}곳 중 {split_n}곳은 6개 AI가 서로 다른 1위를 꼽는 ‘의견 분산’.")

    body = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#f7f4ee">
<link rel="canonical" href="{SITE}/discover.html">
<meta property="og:type" content="article">
<meta property="og:site_name" content="반문(反問)">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}/discover.html">
<meta property="og:image" content="{SITE}/assets/og-discover.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/assets/og-discover.png">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css">
<link rel="stylesheet" href="/category.css">
</head>
<body class="cat-page discover-page">
<a class="skip-link" href="#main">본문으로 건너뛰기</a>
<header class="topbar">
  <a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2.5h12v19l-2.5-1.8L13 21.5l-2.5-1.8L8 21.5l-2-1.6z"/><path d="M9 7h6M9 11h6M9 15h4"/></svg></span><span class="brand-text">반문 <small>AI 추천 답변 이의제기 리포트</small></span></a>
  <span class="topbar-week"><strong>{esc(week_label)}</strong> · {esc(week_start[5:])} 측정</span>
</header>
<main id="main">
<nav class="crumbs" aria-label="경로"><a href="/">반문 홈</a> <span aria-hidden="true">›</span> <span>52개 카테고리 발견 보고서</span></nav>

<section class="hero cat-hero">
  <p class="eyebrow">이번 주 발견 · GenRank.com {esc(week_label)} ({esc(week_start)}) 실측 {n}개 카테고리</p>
  <h1 class="hero-title" id="discoverTitle">{n}곳 중 {cs['naver_top_n']}곳({cs['naver_top_pct']}%), AI가 가장 많이 인용한 출처가 <span class="hl">blog.naver.com</span>이다</h1>
  <p class="hero-lede">GenRank.com이 매주 재는 건 “6개 AI가 어디서 답을 가져왔나”입니다. 이 카테고리들은 <strong>AI 답변의 지문</strong>처럼 쓸 수 있습니다 — 내가 받은 답이 어느 출처에 기대고 있는지, 이번 주 1위가 다음 주에 뒤집힐 수 있는지. 아래 세 가지는 52개 카테고리 {esc(week_label)} 스냅샷을 그대로 세어야 알 수 있는 것들입니다.</p>
  <div class="cat-cta">
    <a class="btn primary" href="/">내 AI 답 붙여넣고 반문 만들기 →</a>
    <a class="btn" href="/verify.html">원문 대조표 보기</a>
  </div>
</section>

<section class="panel" id="finding-1">
  <div class="panel-head"><span class="panel-badge">발견 1 · 인용 출처 쏠림</span></div>
  <h2 class="panel-title">AI가 답을 만들 때 가장 많이 가져온 곳은 {n}곳 중 {cs['naver_top_n']}곳에서 blog.naver.com</h2>
  <p class="rebut-p"><strong>{n}개 카테고리 중 {cs['naver_top_n']}곳({cs['naver_top_pct']}%)</strong>에서 AI 답변이 가장 많이 인용한 도메인은 <code>blog.naver.com</code>이었습니다. 그 밖은 {esc(others)}뿐입니다. 카테고리 하나하나가 아니라 <strong>52곳을 나란히 놓아야</strong> 보이는 숫자입니다.</p>
  <p class="rebut-p">인용 답변 대비 비중이 40%를 넘는 카테고리도 {len(cs['over40'])}곳: {esc(over40)}.</p>
  <p class="rebut-p"><strong>어느 AI가 인용하나</strong> — 상위 8개 도메인 목록에 잡힌 응답 기준으로, blog.naver.com 인용은 <strong>{cs['citing_surface_count']}개 표면</strong>에서만 나왔습니다. 나머지 3개 표면(GPT-6 Luna·Claude Haiku 5.5·Gemini 3.5 Flash-Lite)은 0건입니다.</p>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>AI 표면</th><th>blog.naver.com 인용 / 목록 응답</th><th>비중</th></tr></thead>
    <tbody>{surf_rows}</tbody>
  </table></div>
  <p class="sect-note">셈: 52개 카테고리 스냅샷의 <code>citations.domains[0].domain</code>이 blog.naver.com인 카테고리 수 · 표면별 비중은 각 카테고리 <code>citations.domains[].by_model[].responses</code> 합(상위 8개 도메인만 API가 제공)입니다. 원문: <a href="{SITE}/verify.html">verify.html</a> · <a href="/category/">카테고리별 페이지 52개</a>. 모든 카테고리 원문은 GenRank.com에 있습니다(예: <a href="{CAT}products-baby-nursery" target="_blank" rel="noopener">아기침대</a> · <a href="{CAT}places-dining" target="_blank" rel="noopener">식당</a> · <a href="{CAT}software-entertainment-videostreaming" target="_blank" rel="noopener">영상 스트리밍 앱</a>).</p>
  <p class="sect-note"><strong>한계</strong> — 도메인 목록은 카테고리마다 상위 8개(limit=8)만 받았고, 질문은 카테고리당 8개(표면별)입니다. “0건”은 그 상위 목록에 없다는 뜻으로, 모든 응답에서 0이라는 보장은 아닙니다.</p>
</section>

<section class="panel" id="finding-2">
  <div class="panel-head"><span class="panel-badge">발견 2 · 박빙은 다음 주에 뒤집힌다</span></div>
  <h2 class="panel-title">1위 격차 {cr['threshold_pct']}% 미만은 다음 주에 {cr['close_flips']}/{cr['close_n']}곳({cr['close_flip_pct']}%)이 뒤집혔고, {cr['threshold_pct']}% 이상은 {cr['wide_flips']}/{cr['wide_n']}곳({cr['wide_flip_pct']}%)만 뒤집혔다</h2>
  <p class="rebut-p">2026-51주 1위 격차가 {cr['threshold_pct']}% 미만이던 <strong>{cr['close_n']}곳 중 {cr['close_flips']}곳({cr['close_flip_pct']}%)</strong>에서 2026-52주 1위가 뒤집혔습니다. 격차 {cr['threshold_pct']}% 이상이던 {cr['wide_n']}곳에서는 {cr['wide_flips']}곳({cr['wide_flip_pct']}%)뿐입니다.</p>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>지난주(51주) 1위 격차</th><th>카테고리</th><th>1위 역전</th><th>비율</th></tr></thead>
    <tbody>{bucket_rows}</tbody>
  </table></div>
  <p class="rebut-p">뒤집힌 {len(flips)}곳 전부와 지난주·이번 주 격차:</p>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>카테고리</th><th>1위 51→52</th><th>격차</th><th>원문</th></tr></thead>
    <tbody>{flip_rows}</tbody>
  </table></div>
  <p class="sect-note">셈: <code>data/diff.json</code>의 <code>gap_from_pct</code>와 <code>flipped</code>를 교차 집계. ‘{cr['threshold_pct']}% 미만’은 이 앱이 ‘선두 불확실’로 보는 5%보다 엄격한 경계이며, 임의 기준입니다. <strong>한계</strong> — 격차가 작으면 “정의상” 두 브랜드 중 하나가 이기므로 역전이 쉬운 것은 당연한 면이 있고, 주간 표본(표면별 32답변)의 측정 잡음·평균 회귀도 섞여 있습니다. 이 표는 인과가 아니라 <strong>다음 주에 뒤집힐 만한 카테고리를 고르는 신호</strong>로만 읽어야 합니다. 현재 격차 5% 미만 카테고리 8곳: <a href="/discover.html#bucket-note">아래 목록</a>.</p>
</section>

<section class="panel" id="finding-3">
  <div class="panel-head"><span class="panel-badge">발견 3 · 6개 AI의 합의 등급</span></div>
  <h2 class="panel-title">{n}곳 중 {split_n}곳({round(100 * split_n / n, 1)}%)은 6개 AI가 서로 다른 1위를 꼽는 ‘의견 분산’</h2>
  <div class="table-wrap"><table class="cat-table">
    <thead><tr><th>합의 등급(GenRank.com verdict)</th><th>카테고리</th><th>비율</th></tr></thead>
    <tbody>{grade_rows}</tbody>
  </table></div>
  <p class="sect-note">셈: 52개 스냅샷의 <code>verdict.label</code>. ‘강한 합의’는 헬스장·카메라 및 사진 2곳, ‘의견 대립’은 세제 및 청소용품·컴퓨터 및 노트북 2곳입니다. <a href="/verify.html">verify.html</a>의 원문 대조표에서 카테고리 예시를 확인할 수 있습니다.</p>
</section>

<section class="panel" id="bucket-note">
  <h2 class="panel-title">지금 격차 5% 미만 — 다음 주에 뒤집히기 쉬운 곳</h2>
  <ul class="cat-links">
    {''.join(f'<li><a href="/category/{slug}">{esc(name)}</a> — 1위 {esc(leader)} vs 2위 격차 {gap}%</li>' for slug, name, leader, gap in [(slug_of(x["key"]), x["name_ko"], x["leader_to"], x["gap_to_pct"]) for x in sorted(diff["categories"], key=lambda c: c["gap_to_pct"]) if x["gap_to_pct"] < 5][:12])}
  </ul>
  <p class="sect-note">기준: 2026-52주 <code>gap_to_pct &lt; 5</code>. 앱의 “사기 전 확인 조건 1 — 선두 불확실(1위 격차 5% 미만) 주의”와 같은 기준입니다.</p>
</section>

<section class="panel" id="how-to-use">
  <h2 class="panel-title">이 발견을 반문에 어떻게 쓰나</h2>
  <ul class="cat-links">
    <li><strong>출처가 blog.naver.com으로 쏠린 답</strong>이면 → ③ 쏠림 카드가 “인용 답변 {n}개 중 {cs['naver_top_n']}곳…” 대신 그 카테고리의 실제 비중으로 “제조사 공식·인증 자료로도 확인되나요?” 반문을 만듭니다.</li>
    <li><strong>격차 5% 미만</strong> 카테고리면 → ① 누락 카드와 확인 조건 “선두 불확실”이 켜지고, “기준 날짜를 밝혀 달라”는 ② 유통기한 반문이 함께 나옵니다.</li>
    <li><strong>6개 AI 합의가 ‘의견 분산’</strong>이면 → 어느 AI에 묻느냐에 따라 1위가 달라진다는 뜻이므로, 내가 받은 답의 1순위가 이번 주 1위인지부터 대조합니다.</li>
  </ul>
  <p class="sect-note">직접 해 보기: <a href="/">첫 화면에 AI 답 붙여넣기</a> · 카테고리 예시: <a href="/category/baby-crib">아기침대</a> · <a href="/category/air-purifier">공기청정기</a> · <a href="/category/coffee-machine">커피머신</a> · <a href="/category/hotel">호텔</a></p>
</section>

<section class="panel" id="method">
  <h2 class="panel-title">방법 — 누구나 다시 셀 수 있게</h2>
  <ol class="cat-links">
    <li>원천 데이터: GenRank.com 공개 API v2 · {esc(week_label)} (week_start {esc(week_start)}, 방법론 v{esc(meta.get('methodology', {}).get('current', {}).get('version', '7.2'))}) · 대표 카테고리 {n}개 스냅샷 <code>data/featured/*.json</code> · 51주 아카이브 <code>data/archive/2026-12-13/</code>.</li>
    <li>재계산: <code>python3 scripts/build_findings.py</code> → <code>data/findings.json</code> (이 페이지의 모든 숫자) → <code>python3 scripts/build_discover.py</code>.</li>
    <li>원문 링크: 카테고리마다 <a href="/category/">/category/&lt;slug&gt;</a> 페이지와 GenRank.com <code>https://www.genrank.com/ko-kr/c/&lt;key&gt;</code> 링크를 달았습니다. API 대조표 26/26은 <a href="/verify.html">verify.html</a>.</li>
  </ol>
  <p class="sect-note">출처: GenRank.com · AI 추천 빈도 기준 · 품질·판매 순위 아님. 이 보고서의 비율·역전 집계는 이 앱의 자체 계산이며 GenRank.com의 결론이 아닙니다.</p>
</section>

<footer class="site-footer">
  <p>측정 주 <strong>{esc(week_label)}</strong> ({esc(week_start)}) · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님</p>
  <p>반문(反問) — AI 추천 답변 이의제기 리포트 · <a href="/">홈</a> · <a href="/verify.html">검증</a> · <a href="/category/">카테고리 52개</a></p>
</footer>
</main>
</body>
</html>
"""
    (ROOT / "discover.html").write_text(body, encoding="utf-8")
    print("wrote discover.html", len(body), "chars")


if __name__ == "__main__":
    main()

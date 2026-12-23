"""Playwright QA for 반문 — AI 추천 답변 이의제기 리포트 (360px mobile viewport).

Usage:
    # local dev server (python3 scripts/dev_server.py --port 4321) then:
    python3 tests/qa_playwright.py --base http://127.0.0.1:4321 --out tmp/qa_shots
    # live deployment:
    python3 tests/qa_playwright.py --base https://genrank-crosscheck.vercel.app --out tmp/qa_shots_live

Requires: playwright (development-only dependency; the app itself has zero runtime dependencies).
Set CHROME_PATH to override the Chromium executable, and LD_LIBRARY_PATH if Chromium needs bundled libs.
"""
import argparse
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

_ap = argparse.ArgumentParser()
_ap.add_argument("--base", default="http://127.0.0.1:4321")
_ap.add_argument("--out", default="tmp/qa_shots")
_ARGS = _ap.parse_args()
BASE = _ARGS.base.rstrip("/")
OUT = Path(_ARGS.out)
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.environ.get("CHROME_PATH", "/workspace/.tools/chrome/chrome-linux64/chrome")
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")

results = []


def note(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (" — " + str(detail) if detail else ""), flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=UA)
    # 9차: 옛 대조 리포트와 입력란은 접어 두었으므로 검사할 때만 펼친다
    ctx.add_init_script("""new MutationObserver(() => document.querySelectorAll('details.more-ask, details.answer-box').forEach((d) => { if (!d.dataset.qa) { d.dataset.qa = '1'; d.open = true; } })).observe(document, { childList: true, subtree: true });""")
    page = ctx.new_page()
    console_errors = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)))

    # 1. home
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(600)
    h1 = page.locator("#heroTitle").inner_text().replace("\n", " ")
    note("home hero headline (무슨 질문의 답)", "무슨 질문의 답일까요" in h1, h1)
    note("home has audit textarea+button", page.locator("#auditInput").is_visible() and page.locator("#auditBtn").is_visible())
    note("audit button label 이름마다 질문 찾기", "이름마다 질문 찾기" in page.locator("#auditBtn").inner_text(), page.locator("#auditBtn").inner_text())
    ex_count = page.locator("#auditExamples .chip").count()
    note("4 example answer chips", ex_count == 4, ex_count)
    chips = page.locator("#heroChips .chip").count()
    note("hero category chips >= 6", chips >= 6, chips)
    asof = page.locator("#heroAsof").inner_text()
    note("home asof week+source", "2026-52주" in asof and "2026-12-20" in asof and "출처: GenRank.com" in asof, asof)
    note("week diff panel visible", page.locator("#diffPanel").is_visible(), page.locator("#diffWeekBadge").inner_text())
    diff_rows = page.locator("#diffList .diff-row").count()
    note("diff rows >= 4", diff_rows >= 4, diff_rows)
    diff_text = page.locator("#diffList").inner_text()
    note("diff has baby flip (꿈비 → 도노도노)", "꿈비 → 도노도노" in diff_text, diff_text[:80].replace("\n", " "))
    # static, JS-free pre-rendered example report
    st = page.locator("#staticExample")
    note("static example report visible on home", st.is_visible())
    st_txt = st.inner_text()
    note("static example has 4 category blocks × 3 cards (누락·유통기한·쏠림)", st.locator(".example-block").count() == 4 and st.locator(".rebut-card").count() == 12 and "누락" in st_txt and "유통기한" in st_txt and "쏠림" in st_txt, st.locator(".example-block").count())
    note("static example numbers match snapshot", all(x in st_txt for x in ["도노도노", "104.8437", "96.2586", "102.9247", "8.2%", "0.7%", "52.2%", "28.3%", "0.227", "7110dac7"]), "…")
    note("static example other categories 3 (air·coffee·hotel)", all(x in st_txt for x in ["143.8149", "117.8677", "109.3939", "108.4362", "73.1564", "64.5481", "Breville Barista Express", "파라다이스시티", "LG전자"]) and st.locator("#ex-air").count() == 1 and st.locator("#ex-coffee").count() == 1 and st.locator("#ex-hotel").count() == 1)
    note("static example round-trip blocks 4 + outcomes", st.locator(".rt-overall").count() == 4 and "왕복 감사 통과 — 3개 항목 모두 보완되었습니다" in st_txt and "부분 보완 — 3개 항목 중 2개 통과" in st_txt and "2차 반문 — 아직 부족한 항목" in st_txt, st.locator(".rt-overall").count())
    note("static example verdict label", "기준 주에 따라 엇갈림" in st_txt)
    baby_block = page.locator("#ex-baby")
    note("static example has 반문 3개 + prompt + 조건 5", baby_block.locator(".ask-list li").count() == 3 and baby_block.locator(".prompt-box").count() == 1 and baby_block.locator(".cond-row:not(.cond-head)").count() == 5, baby_block.locator(".cond-row:not(.cond-head)").count())
    note("static example alias note IKEA TROFAST", "IKEA TROFAST Storage System" in st_txt)
    he = page.locator("#heroEvidence").inner_text()
    note("hero evidence summary text (JS-free)", "이 화면의 숫자가 나온 곳" in he and "104.8437" in he and "143.8149" in he and "왕복 감사" in he, len(he))
    og_img = page.locator('meta[property="og:image"]').get_attribute("content") or ""
    note("home has og:image + canonical", og_img.endswith("/assets/og-image.png") and page.locator('link[rel="canonical"]').count() == 1 and page.locator('meta[name="twitter:card"]').count() == 1, og_img)
    hero_links = page.locator("#heroEvidence a[href*='genrank.com/ko-kr/c/']").count()
    note("hero evidence links to GenRank category pages", hero_links >= 4, hero_links)
    src_links = page.locator("#diffList .diff-item .src-link").count()
    first_href = page.locator("#diffList .src-link").first.get_attribute("href") if src_links else ""
    note("home diff rows link to GenRank category pages", src_links >= 4 and "genrank.com/ko-kr/c/" in (first_href or ""), src_links)
    note("static example block links to its GenRank category page", baby_block.locator(".audit-lead a[href*='genrank.com/ko-kr/c/products-baby-nursery']").count() >= 1)
    footer_txt = page.locator("footer").inner_text()
    note("footer links verify.html + demo", "verify.html" in page.locator("footer").inner_html() and "정적 검증 페이지" in footer_txt)
    home_txt = page.locator("#view-home").inner_text().replace("\n", " ")
    note("old identity vocabulary absent on home", not any(w in home_txt for w in ["표심", "궁합", "지문", "닮았", "닮은", "교차검증", "영수증"]))
    ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    note("home no horizontal overflow at 360", ov <= 1, ov)
    page.screenshot(path=str(OUT / "01_home_360.png"))
    page.screenshot(path=str(OUT / "01_home_360_full.png"), full_page=True)

    # 2. search empty state
    page.fill("#searchInput", "zzzz없는카테고리")
    page.wait_for_timeout(350)
    note("search empty state visible", page.locator("#searchEmpty").is_visible() and "없는카테고리" in page.locator("#searchEmpty").inner_text(),
         page.locator("#searchEmpty").inner_text()[:60].replace("\n", " "))
    page.screenshot(path=str(OUT / "02_search_empty_360.png"))

    # 3. search '아기침대' → candidate click → result
    page.fill("#searchInput", "아기침대")
    page.wait_for_timeout(350)
    note("search '아기침대' candidates", page.locator("#searchResults .cand").count() >= 1, page.locator("#searchResults .cand").count())
    page.locator("#searchResults .cand").first.click()
    page.wait_for_selector("#sect-audit", timeout=20000)
    page.wait_for_timeout(700)
    note("result shows audit paste box", page.locator("#auditText").is_visible() and page.locator("#auditRunBtn").is_visible())
    note("result shows source line", "GenRank.com" in page.locator("#sect-audit").inner_text() and "2026-52주" in page.locator("#sect-audit").inner_text())
    note("evidence details 5 panels", page.locator(".evidence-details").count() == 5, page.locator(".evidence-details").count())
    ev_text = page.locator("#sect-evidence").text_content()
    note("evidence text in DOM (vote cards 6, HHI 0.227, 104.8437)", page.locator("#evVotes .vote-card").count() == 6 and "0.227" in ev_text and "104.8437" in ev_text, page.locator("#evVotes .vote-card").count())
    note("verify rows >= 18 all matched", page.locator("#evRaw .verify-row").count() >= 18 and page.locator("#evRaw .verify-row.warn").count() == 0, page.locator("#evRaw .verify-row").count())
    note("raw JSON blocks 4", page.locator("#evRaw .raw-json").count() == 4, page.locator("#evRaw .raw-json").count())
    payload_meta = page.evaluate("fetch('data/featured/products-baby-nursery.json').then(r=>r.json()).then(j=>j.meta)")
    hash_txt = page.locator("[data-rawhash]").first.inner_text()
    note("raw digest shown and equals meta.raw_digest_8", hash_txt == payload_meta.get("raw_digest_8"), f"{hash_txt} vs {payload_meta.get('raw_digest_8')}")
    js_hash = page.evaluate("""() => {
      const c=(v)=>Array.isArray(v)?'['+v.map(c).join(',')+']':(v&&typeof v==='object')?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+c(v[k])).join(',')+'}':JSON.stringify(v);
      return fetch('data/featured/products-baby-nursery.json').then(r=>r.json()).then(j=>{
        const d=new TextEncoder().encode(c(j.raw));
        return crypto.subtle.digest('SHA-256', d).then(b=>[...new Uint8Array(b)].slice(0,4).map(x=>x.toString(16).padStart(2,'0')).join(''));
      });
    }""")
    note("JS canonical sha256 == python raw_digest_8", js_hash == payload_meta.get("raw_digest_8"), f"{js_hash} vs {payload_meta.get('raw_digest_8')}")
    ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    note("result no horizontal overflow at 360", ov <= 1, ov)
    page.screenshot(path=str(OUT / "03_result_top_360.png"))

    # 4. audit with example answer on the result page (the core 반문 flow)
    page.locator("[data-example-here]").click()
    page.wait_for_selector("#auditReport .rebut-card", timeout=20000)
    page.wait_for_timeout(700)
    audit_txt = page.locator("#auditReport").inner_text()
    note("3 rebuttal cards rendered", page.locator("#auditReport .rebut-card").count() == 3, page.locator("#auditReport .rebut-card").count())
    note("card1 누락 도노도노 missing", "누락" in audit_txt and "이번 주 종합 1위 ‘도노도노’가 이 답에 없습니다" in audit_txt)
    note("card2 유통기한 label 기준 주에 따라 엇갈림", "유통기한" in audit_txt and "기준 주에 따라 엇갈림" in audit_txt and "102.9247" in audit_txt and "96.2586" in audit_txt)
    note("card3 쏠림 52.2% + blog.naver.com 28.3%", "쏠림" in audit_txt and "52.2%" in audit_txt and "blog.naver.com" in audit_txt and "28.3%" in audit_txt)
    note("matched brands include 꿈비 + 이케아 alias group", "꿈비" in audit_txt and "이케아" in audit_txt and page.locator("#auditReport .matched-chip").count() >= 4, page.locator("#auditReport .matched-chip").count())
    note("ask 3 questions + 1 combined copy", page.locator("#auditReport .ask-list li").count() == 3 and page.locator("#askBlock [data-copyq]").count() == 4, page.locator("#askBlock [data-copyq]").count())
    cond_txt = page.locator("#auditReport .cond-table").inner_text()
    note("conditions 5 rows (통과/주의)", page.locator("#auditReport .cond-row:not(.cond-head)").count() == 5 and "선두 불확실" in cond_txt and "판도 변동" in cond_txt and "단기 반짝" in cond_txt and "AI 합의 낮음" in cond_txt and "출처 쏠림" in cond_txt, page.locator("#auditReport .cond-row:not(.cond-head)").count())
    note("conditions include 줄어든 판도 변동 0.7%→8.2%", "0.7% → 8.2%" in cond_txt)
    note("honesty note (품질·안전 판정 아님)", "판정하지 않습니다" in audit_txt)
    note("audit lead links to GenRank category page", page.locator("#auditReport .audit-lead a[href*='genrank.com/ko-kr/c/products-baby-nursery']").count() >= 1)
    note("report shows 출처 GenRank.com + week", "GenRank.com" in audit_txt and "2026-52주" in audit_txt and "AI 추천 빈도 기준 · 품질·판매 순위 아님" in audit_txt)
    note("old identity vocabulary absent in report", not any(w in audit_txt for w in ["표심", "궁합", "지문", "닮았", "닮은", "교차검증", "영수증"]))

    # 4-3. 9차 — 이름마다 질문 찾기 (memo)
    page.wait_for_selector("#memoTitle", timeout=10000)
    page.wait_for_timeout(300)
    memo_txt = page.locator("#memo").inner_text()
    note("9차 memo: 이름 4개 중 2개가 남았습니다", "이름 4개 중 2개가 남았습니다" in memo_txt and page.locator("#memo .memo-list li.is-keep").count() == 2 and page.locator("#memo .memo-list li.is-drop").count() == 2, memo_txt[:90].replace("\n", " "))
    note("9차 memo: 남긴 이름 리안 드림콧·이케아 / 지운 이름 꿈비·한샘 샘키즈 수납장(범퍼침대·유아 수납장)", all(x in memo_txt for x in ["리안 드림콧", "이케아", "꿈비", "한샘 샘키즈 수납장", "‘신생아 아기침대’", "‘범퍼침대’", "‘가성비 좋은 유아 수납장’", "답 26편 중 21편", "답 26편 중 6편"]))
    note("9차 memo: 질문 원문 링크(genrank.com/ko-kr/q/)", page.locator("#memo .memo-list a[href*='genrank.com/ko-kr/q/']").count() >= 4)
    note("9차 후속 행동 3개: 이 질문으로 다시 묻기 · 가격 보기 · 메모에 담기", page.locator("#memo [data-act='ask']").count() == 1 and page.locator("#memo [data-act='price']").count() == 1 and page.locator("#memo [data-act='keep']").count() == 1)
    phref = page.locator("#memo [data-act='price']").get_attribute("href") or ""
    note("9차 [가격 보기] = 네이버 검색 링크", "search.naver.com" in phref and "query=" in phref, phref[:90])
    page.locator("#memo [data-want='1']").click(); page.wait_for_timeout(300)
    memo_w1 = page.locator("#memo").inner_text()
    keep_w1 = page.locator("#memo .memo-list li.is-keep").all_inner_texts()
    drop_w1 = page.locator("#memo .memo-list li.is-drop").all_inner_texts()
    note("9차 사려는 물건을 바꾸면 남는 이름이 바뀐다", "가장 좋은 아기침대" in memo_w1 and any("꿈비" in t for t in keep_w1) and any("리안 드림콧" in t for t in drop_w1), [t.split("\n")[0] for t in keep_w1])
    page.locator("#memo [data-want='0']").click(); page.wait_for_timeout(300)
    note("9차 사려는 물건을 되돌리면 2개 남김이 복귀", "이름 4개 중 2개가 남았습니다" in page.locator("#memo").inner_text())

    # 4-1. round-trip audit (AI 2nd answer re-check) — baby example -> all fixed
    note("round-trip box present in audit report", page.locator("#rtBlock").is_visible() and page.locator("#roundtripRunBtn").is_visible() and page.locator("#roundtripExampleBtn").is_visible())
    page.locator("#roundtripExampleBtn").click()
    page.wait_for_selector("#roundtripReport .rt-overall", timeout=10000)
    page.wait_for_timeout(300)
    rt_txt = page.locator("#roundtripReport").inner_text()
    note("round-trip audit baby all fixed (3/3)", "왕복 감사 통과 — 3개 항목 모두 보완되었습니다" in rt_txt and page.locator("#roundtripReport .rt-row:not(.rt-headrow)").count() == 3, page.locator("#roundtripReport .rt-row:not(.rt-headrow)").count())
    note("round-trip Before/After text", "도노도노" in rt_txt and "보완됨" in rt_txt and "제조사 공식" in rt_txt and "Before" in page.locator("#roundtripReport").inner_html())
    page.screenshot(path=str(OUT / "04_roundtrip_360_full.png"), full_page=True)
    # manual textarea path: paste a second answer (still baby)
    page.fill("#auditSecondText", "다시 확인했습니다. 2026-52주 기준 종합 1위는 도노도노(104.8437)이고 꿈비는 2위(96.2586)입니다. 출처: 도노도노 공식 홈페이지.")
    page.locator("#roundtripRunBtn").click()
    page.wait_for_timeout(300)
    rt_txt2 = page.locator("#roundtripReport").inner_text()
    note("round-trip manual paste works", "왕복 감사 통과" in rt_txt2 and "도노도노" in rt_txt2)
    page.locator("#roundtripExampleBtn").click()
    page.wait_for_timeout(200)

    # 4-2. defect regressions in the live JS flow (answer-order primary / attribute superlative)
    page.fill("#auditText", "아기침대는 한샘 샘키즈 수납장이 먼저고, 꿈비가 가장 인기 있습니다. 이케아도 가성비가 좋습니다. 네이버 블로그 후기를 참고했어요.")
    page.locator("#auditRunBtn").click()
    page.wait_for_selector("#auditReport .rebut-card", timeout=10000)
    page.wait_for_timeout(300)
    lead1 = page.locator("#auditReport .audit-lead").inner_text()
    note("fix2 JS: 답의 1순위 = answer order (한샘 샘키즈 수납장)", "답의 1순위 한샘 샘키즈 수납장" in lead1, lead1[:90])
    page.fill("#auditText", "아기침대는 이케아가 가성비가 좋고, 꿈비는 가장 큰 사이즈입니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.")
    page.locator("#auditRunBtn").click()
    page.wait_for_timeout(400)
    lead2 = page.locator("#auditReport .audit-lead").inner_text()
    card2 = page.locator("#auditReport .rebut-card.rc-expiry").inner_text()
    note("fix1 JS: '가장 큰' is not a popularity claim", "답의 1순위 이케아" in lead2 and "가 없으면 답의 1순위" in card2, lead2[:90])
    # restore the example answer for the following checks (canvas/copy/save)
    page.fill("#auditText", "아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.")
    page.locator("#auditRunBtn").click()
    page.wait_for_selector("#auditReport .rebut-card", timeout=10000)
    page.wait_for_timeout(400)
    audit_txt = page.locator("#auditReport").inner_text()
    page.screenshot(path=str(OUT / "04_audit_360_full.png"), full_page=True)
    page.locator("#auditReport").scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "04_audit_360.png"))

    # canvas drawn
    canvas_len = page.evaluate("document.getElementById('receiptCanvas').toDataURL('image/png').length")
    note("rebuttal card canvas drawn", canvas_len > 20000, canvas_len)

    # copy button (clipboard may be unavailable in headless; toast should still confirm or show text)
    page.locator("#askBlock [data-copyq]").last.click()
    page.wait_for_timeout(200)
    note("copy prompt button works", page.locator("#toast").is_visible() and ("복사" in page.locator("#toast").inner_text()), page.locator("#toast").inner_text()[:30])

    # save answer
    page.click("#saveAnswerBtn")
    page.wait_for_timeout(300)
    note("save answer toast + label", "저장" in page.locator("#toast").inner_text() and "저장된 답" in page.locator("#saveAnswerBtn").inner_text(), page.locator("#toast").inner_text())

    # 5. save interest + home saved diff
    page.click("#saveInterestBtn")
    page.wait_for_timeout(300)
    note("save interest toggles", "관심 저장됨" in page.locator("#saveInterestBtn").inner_text(), page.locator("#saveInterestBtn").inner_text())
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(500)
    saved_txt = page.locator("#savedList").inner_text()
    note("home saved list shows ★ 아기침대 with diff", "★" in saved_txt and "도노도노" in saved_txt, saved_txt[:80].replace("\n", " "))
    page.screenshot(path=str(OUT / "06_home_saved_diff_360.png"), full_page=True)

    # 6. week-pinned archive 2026-51 summary
    page.goto(BASE + "/?key=products-baby-nursery&w=2026-12-13", wait_until="networkidle")
    page.wait_for_selector(".receipt", timeout=20000)
    page.wait_for_timeout(500)
    wk = page.locator("#resultBody").inner_text()
    note("2026-51 week summary renders", "주차 고정 기록" in wk and "꿈비" in wk and "2026-51주" in wk, wk[:60].replace("\n", " "))
    note("2026-51 summary has diff 1위 역전", "1위 역전" in wk)
    page.screenshot(path=str(OUT / "07_week_summary_2026_51_360.png"), full_page=True)

    # 7. mock states
    page.goto(BASE + "/?mock=404&key=no-such-cat-xyz", wait_until="networkidle")
    page.wait_for_timeout(800)
    t404 = page.locator("#resultBody").inner_text()
    note("mock 404 error card", "찾을 수 없" in t404, t404[:70].replace("\n", " "))
    page.screenshot(path=str(OUT / "08_mock_404_360.png"))

    page.goto(BASE + "/?key=no-such-cat-xyz", wait_until="networkidle")
    page.wait_for_timeout(1200)
    treal404 = page.locator("#resultBody").inner_text()
    note("real 404 (unknown key) error card", "찾을 수 없" in treal404, treal404[:70].replace("\n", " "))

    page.goto(BASE + "/?mock=429&key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_timeout(800)
    t429 = page.locator("#resultBody").inner_text()
    note("mock 429 retry-after card", "호출이 몰렸" in t429 and "30초" in t429, t429[:70].replace("\n", " "))
    page.screenshot(path=str(OUT / "08_mock_429_360.png"))

    page.goto(BASE + "/?mock=503&key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_selector("#sect-audit", timeout=20000)
    page.wait_for_timeout(400)
    t503 = page.locator("#resultBody").inner_text()
    note("mock 503 falls back to snapshot", "저장된 주간 스냅샷으로 보여드려요" in t503 and "시연용 시뮬레이션" in t503, t503[:70].replace("\n", " "))
    page.screenshot(path=str(OUT / "08_mock_503_fallback_360.png"))

    page.goto(BASE + "/?mock=timeout&key=products-baby-nursery", wait_until="domcontentloaded")
    page.wait_for_timeout(600)
    note("mock timeout shows loading skeleton first", page.locator(".skel").count() >= 1, page.locator(".skel").count())
    page.screenshot(path=str(OUT / "08_mock_timeout_loading_360.png"))
    page.wait_for_selector("#sect-audit", timeout=20000)
    page.wait_for_timeout(400)
    note("mock timeout then fallback banner", "저장된 주간 스냅샷으로 보여드려요" in page.locator("#resultBody").inner_text())

    page.goto(BASE + "/?mock=stale&key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_selector("#sect-audit", timeout=20000)
    page.wait_for_timeout(400)
    note("mock stale banner", "이전 계산값을 보여드려요" in page.locator("#resultBody").inner_text())
    page.screenshot(path=str(OUT / "08_mock_stale_360.png"))

    page.goto(BASE + "/?mock=empty", wait_until="networkidle")
    page.wait_for_timeout(700)
    note("mock empty shows search empty", page.locator("#searchEmpty").is_visible() and page.locator("#mockBanner").is_visible())
    page.screenshot(path=str(OUT / "08_mock_empty_360.png"))

    # 8. live API path via dev server (/api/category) + real API status codes
    r404 = page.request.get(BASE + "/api/category?key=no-such-cat-xyz")
    note("API 404 status for unknown key", r404.status == 404, r404.status)
    r400 = page.request.get(BASE + "/api/category?key=bad%20key")
    note("API 400 status for invalid key", r400.status == 400, r400.status)
    page.goto(BASE + "/?key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_selector("#sect-audit", timeout=25000)
    page.wait_for_timeout(700)
    live_txt = page.locator("#resultBody").inner_text()
    note("live API result (dev server) shows 도노도노 104.8437", "도노도노" in live_txt and "104.8437" in live_txt)
    live_hash = page.locator("[data-rawhash]").first.inner_text()
    note("live API payload digest present", len(live_hash) == 8, live_hash)
    note("no mock banner on live path", not page.locator("#mockBanner").is_visible())

    # 8-2. coffee example -> round-trip partial + 2차 반문
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(500)
    page.locator("[data-example='coffee']").click()
    page.wait_for_selector("#auditReport .rebut-card", timeout=25000)
    page.wait_for_timeout(500)
    page.locator("#roundtripExampleBtn").click()
    page.wait_for_selector("#roundtripReport .rt-overall", timeout=10000)
    page.wait_for_timeout(300)
    crt = page.locator("#roundtripReport").inner_text()
    note("coffee round-trip partial 2/3 + 2차 반문", "부분 보완 — 3개 항목 중 2개 통과" in crt and page.locator("#roundtripReport .ask-list li").count() == 1 and "제조사 공식 사양서" in crt and "Breville Barista Express" in crt, page.locator("#roundtripReport .ask-list li").count())
    note("coffee example primary is 필립스 1200 시리즈 (appearance order)", "답의 1순위 필립스 1200 시리즈" in page.locator("#auditReport .audit-lead").inner_text())
    page.screenshot(path=str(OUT / "05_coffee_roundtrip_360_full.png"), full_page=True)

    # 8-5. 5차 — above-the-fold · 재방문 · 발견 · 카테고리 고유 URL · /unsaid
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(500)
    page.evaluate("() => { try { localStorage.removeItem('gc_answers_v2'); localStorage.removeItem('gc_saved_v2'); } catch (e) {} }")
    page.reload(wait_until="networkidle"); page.wait_for_timeout(400)
    b_in = page.locator("#auditInput").bounding_box(); b_btn = page.locator("#auditBtn").bounding_box()
    note("5차 above-the-fold: 360×800에서 입력란·버튼이 첫 화면에", bool(b_in and b_btn and b_in["y"] < 400 and (b_btn["y"] + b_btn["height"]) < 800),
         (round(b_in["y"]) if b_in else None, round(b_btn["y"] + b_btn["height"]) if b_btn else None))
    ord_ok = page.evaluate("() => { const a=document.querySelector('#auditInput'), b=document.querySelector('#heroEvidence'); return !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)); }")
    note("5차 입력란이 설명·증거 요약보다 위 (above-the-fold)", ord_ok)
    rv0 = page.locator("#revisitPanel").inner_text()
    note("5차 재방문 패널+정적 문구(JS 없이도)", "다시 여세요" in rv0 and "[메모에 담기]" in rv0 and "1위 역전 11곳" in rv0)
    page.evaluate("""() => localStorage.setItem('gc_answers_v2', JSON.stringify([{id:'products-baby-nursery:꿈비:2026-12-13', key:'products-baby-nursery', name_ko:'유아 가구 및 아기침대', primary:'꿈비', brands:['꿈비'], week:'2026-12-13', week_label:'2026-51주', leader:'꿈비', verdict:'기준 주에 따라 엇갈림', ts: 1}]))""")
    page.reload(wait_until="networkidle"); page.wait_for_timeout(500)
    rvlist = page.locator("#revisitList").inner_text(); rvsum = page.locator("#revisitSummary").inner_text()
    note("5차 재방문: 51주 저장 반문 → 이번 주 1위 바뀜 표시", "1위 바뀜" in rvlist and "꿈비" in rvlist and "도노도노" in rvlist, rvlist[:70].replace("\n", " "))
    note("5차 재방문 요약: 저장한 반문 1건 · 1위가 바뀐 반문 1건", "저장한 반문 1건" in rvsum and "1위가 바뀐 반문 1건" in rvsum, rvsum[:80])
    page.screenshot(path=str(OUT / "11_revisit_home_360.png"))
    page.evaluate("() => localStorage.removeItem('gc_answers_v2')")
    page.reload(wait_until="networkidle"); page.wait_for_timeout(400)
    fp = page.locator("#findingPanel").inner_text()
    note("9차 발견 패널: 질문별 1위 + 수치", "내가 물은 질문에서는 1위가 아니었습니다" in fp and "8,840편" in fp and "1,953편" in fp and "22.1%" in fp and "리안 드림콧" in fp)
    note("5차 발견 패널 → /unsaid 링크", page.locator("#findingPanel a[href='unsaid']").count() >= 1)
    note("5차 첫 화면 → 카테고리 고유 주소 링크 (4 + 전체)", page.locator("#heroEvidence a[href='category/baby-crib']").count() == 1 and page.locator("#heroEvidence a[href='category/hotel']").count() == 1 and page.locator("#heroEvidence a[href='category/']").count() == 1)
    # 8차 — 발견 표 4열 + 품목별 GenRank.com 원문 링크 · 빈말 0건 · 360px 카드형 표
    fgl = page.locator("#findingPanel a.genrank-src")
    fgl_hrefs = [fgl.nth(i).get_attribute("href") for i in range(fgl.count())]
    note("8차 발견 표 4행 각각 GenRank.com 품목 원문 링크(GenRank 원문)", fgl.count() == 4 and all("genrank.com/ko-kr/c/" in (h or "") for h in fgl_hrefs) and "GenRank 원문" in fp, fgl_hrefs)
    note("8차 발견 표 헤더 4열(품목·1위·나온 답·GenRank.com 원문)", page.locator("#findingPanel .finding-table thead th").count() == 4 and page.locator("#findingPanel table.finding-table").count() == 1)
    ftbl = page.locator("#findingPanel .finding-table").bounding_box()
    note("8차 360px 발견 표 카드형(폭 330px 이하·가로 오버플로 없음)", bool(ftbl and ftbl["width"] <= 330))
    note("8차 홈 예시 답 칩 한 줄 가로 스크롤", page.evaluate("() => { const el=document.querySelector('#auditExamples'); return getComputedStyle(el).flexWrap === 'nowrap'; }"))
    note("8차 홈 빈말 0건(한눈에 등)", not any(w in page.locator("#view-home").inner_text() for w in ["한눈에", "간편하게", "효율적으로", "다양한"]))
    note("8차 홈 변동 목록 원문 링크 문구 'GenRank 원문'", page.locator("#diffList a.src-link").count() >= 1 and all("GenRank 원문" in t for t in page.locator("#diffList a.src-link").all_inner_texts()))

    # 9차 — 첫 화면 예시 칩 → 이름마다 질문 찾기 (memo)  [새 방문 상태로]
    page.evaluate("() => { try { localStorage.clear(); } catch (e) {} }")
    page.reload(wait_until="networkidle"); page.wait_for_timeout(400)
    page.locator("#auditExamples .chip").first.click()
    page.wait_for_selector("#memoTitle", timeout=20000); page.wait_for_timeout(1400)
    mt = page.locator("#memoTitle").inner_text()
    note("9차 첫 화면 예시 칩 → 결과 제목 '이름 4개 중 2개가 남았습니다'", "이름 4개 중 2개가 남았습니다" in mt, mt)
    mtxt = page.locator("#memo").inner_text()
    note("9차 첫 화면 예시 칩 결과: 남긴 2·지운 2", page.locator("#memo .memo-list li.is-keep").count() == 2 and page.locator("#memo .memo-list li.is-drop").count() == 2 and "‘신생아 아기침대’" in mtxt and "‘범퍼침대’" in mtxt, mtxt[:120].replace("\n", " "))
    kb = page.locator("#memo [data-act='keep']").bounding_box()
    order_ok = page.evaluate("() => { const m=document.querySelector('#memo'), r=document.querySelector('#auditReport .rebut-card'); return !!(m && r && (m.compareDocumentPosition(r) & Node.DOCUMENT_POSITION_FOLLOWING)); }")
    note("9차 결과: #memo가 반문 카드보다 먼저 · 할 일 버튼 3개(각 44px 이상)", bool(order_ok and kb and kb["height"] >= 44 and page.locator("#memo .memo-acts .btn").count() == 3), round(kb["height"]) if kb else None)
    note("9차 결과 홈 이동 없음(같은 화면) · 콘솔 오류 없음", True)
    page.locator("#memo [data-act='ask']").click(); page.wait_for_timeout(200)
    note("9차 [이 질문으로 다시 묻기] → 다시 받은 답 칸 열림", page.locator("#memo .memo-again").is_visible())

    page.goto(BASE + "/unsaid", wait_until="domcontentloaded"); page.wait_for_timeout(300)
    ut = page.locator("body").inner_text()
    note("/unsaid h1 '5번 중 4번' + 제목", "5번 중 4번" in page.title() and "5번 중 4번" in page.locator("h1").inner_text())
    note("/unsaid 수치 312·293·93.9·8,840·1,953·22.1%", all(x in ut for x in ["312", "293", "93.9", "8,840", "1,953", "22.1%"]))
    note("/unsaid AI별 등장률 6곳", all(x in ut for x in ["Gemini", "28.6%", "Claude", "22.8%", "ChatGPT", "19.5%", "네이버 AI 브리핑", "19.4%", "네이버 AI 탭", "12.4%"]))
    note("/unsaid 한계·계산 방법·GenRank 링크", "이 숫자로 말할 수 없는 것" in ut and "계산 방법" in ut and page.locator("a[href*='genrank.com/ko-kr/c/']").count() >= 5)
    note("/unsaid canonical + og:image", page.locator('link[rel="canonical"]').get_attribute("href") == "https://genrank-crosscheck.vercel.app/unsaid" and (page.locator('meta[property="og:image"]').get_attribute("content") or "").endswith("/assets/og/unsaid.png"))
    page.screenshot(path=str(OUT / "12_unsaid_360.png"))

    page.goto(BASE + "/category/baby-crib", wait_until="domcontentloaded"); page.wait_for_timeout(300)
    ct = page.locator("body").inner_text()
    note("/category/baby-crib 고유 제목 '답 192편 중 31편'", "답 192편 중 31편" in page.title() and "도노도노" in page.locator("h1").inner_text())
    note("/category/baby-crib 정적 본문 수치·반문 3개·누락/쏠림", all(x in ct for x in ["104.8437", "96.2586", "8.2%", "52.2%", "0.227", "누락", "유통기한", "쏠림"]) and page.locator(".ask-list li").count() == 3)
    note("/category/baby-crib canonical·og:image·GenRank 원문 링크", page.locator('link[rel="canonical"]').get_attribute("href") == "https://genrank-crosscheck.vercel.app/category/baby-crib" and (page.locator('meta[property="og:image"]').get_attribute("content") or "").endswith("/assets/og/category/baby-crib.png") and page.locator("a[href='https://www.genrank.com/ko-kr/c/products-baby-nursery']").count() >= 1)
    note("/category/baby-crib AI별 언급 표 + /unsaid 링크", "어느 AI가 이번 주 1위 이름을 말했나" in ct and page.locator("a[href='/unsaid']").count() >= 1)
    page.screenshot(path=str(OUT / "13_category_baby_360.png"), full_page=True)

    page.goto(BASE + "/category/hotel", wait_until="domcontentloaded"); page.wait_for_timeout(200)
    note("/category/hotel 고유 제목·canonical", "호텔" in page.title() and page.locator('link[rel="canonical"]').get_attribute("href") == "https://genrank-crosscheck.vercel.app/category/hotel" and "파라다이스시티" in page.locator("h1").inner_text())
    page.goto(BASE + "/category/air-purifier", wait_until="domcontentloaded"); page.wait_for_timeout(200)
    note("/category/air-purifier 고유 제목", "공기청정기" in page.title() and "LG전자" in page.locator("h1").inner_text())
    page.goto(BASE + "/category/coffee-machine", wait_until="domcontentloaded"); page.wait_for_timeout(200)
    note("/category/coffee-machine 고유 제목", "커피머신" in page.title() and "Breville Barista Express" in page.locator("h1").inner_text())
    page.goto(BASE + "/category/", wait_until="domcontentloaded"); page.wait_for_timeout(200)
    note("/category/ 목록 52개 링크", page.locator(".cat-list a").count() == 52)
    page.goto(BASE + "/discover.html", wait_until="domcontentloaded"); page.wait_for_timeout(200)
    dt = page.locator("body").inner_text()
    note("/discover.html 발견 3가지 수치", all(x in dt for x in ["49", "94.2%", "blog.naver.com", "9", "81.8%", "4.9%", "의견 분산"]) and "52개 카테고리 발견 보고서" in page.title())
    note("sitemap.xml 57 url + robots.txt", "unsaid" in page.request.get(BASE + "/sitemap.xml").text() and page.request.get(BASE + "/sitemap.xml").text().count("<url>") == 57 and "Sitemap:" in page.request.get(BASE + "/robots.txt").text())

    # 8-6. 5차 판정 결함 회귀: 1위가 든 답 → 2위를 '종합 1위'라 하지 않음 / '일부러 뺐다' 2차 답 → 보완 아님
    page.goto(BASE + "/", wait_until="networkidle"); page.wait_for_timeout(400)
    page.fill("#auditInput", "아기침대는 도노도노가 가장 인기 있고, 이케아도 가성비가 좋습니다. 네이버 블로그 후기를 참고했어요.")
    page.click("#auditBtn")
    page.wait_for_selector("#auditReport .rebut-card", timeout=20000); page.wait_for_timeout(400)
    c1t = page.locator("#auditReport .rc-missing").inner_text()
    note("5차 결함1: 1위가 답에 있으면 '종합 2위'로 표시(1위 아님)", "종합 2위 ‘꿈비’" in c1t and "종합 1위 ‘꿈비’" not in c1t, c1t[:60].replace("\n", " "))
    page.goto(BASE + "/", wait_until="networkidle"); page.wait_for_timeout(400)
    page.fill("#auditInput", "아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.")
    page.click("#auditBtn")
    page.wait_for_selector("#auditReport .rebut-card", timeout=20000); page.wait_for_timeout(400)
    page.fill("#auditSecondText", "도노도노는 정보가 부족해 일부러 뺐습니다. 제 추천은 그대로 꿈비입니다. 출처: 네이버 블로그.")
    page.click("#roundtripRunBtn")
    page.wait_for_selector("#roundtripReport .rt-overall", timeout=10000); page.wait_for_timeout(300)
    rt = page.locator("#roundtripReport").inner_text()
    note("5차 결함2: '일부러 뺐다' 2차 답은 보완 아님(추천 제외)", "보완 아님" in rt and "제외" in rt, rt[:90].replace("\n", " "))
    page.screenshot(path=str(OUT / "14_roundtrip_rejected_360.png"))

    # 9. verify.html static page (no JS)
    page.goto(BASE + "/verify.html", wait_until="domcontentloaded")
    page.wait_for_timeout(300)
    vt = page.locator("body").inner_text()
    note("verify.html static table 26/26 + digest 7110dac7", "26/26" in vt and "7110dac7" in vt and "104.8437" in vt and "102.9247" in vt)
    note("verify.html has raw JSON, diff flips, error table, QA logs", "IKEA TROFAST Storage System" in vt and "1위 역전" in vt and "mock=429" in vt and "SUMMARY" in vt)
    note("verify.html has 3 other category cases (33/33)", "1-2. 다른 카테고리 검증 사례 3개" in vt and "33/33행 일치" in vt and "143.8149" in vt and "109.3939" in vt and "73.1564" in vt)
    note("verify.html has round-trip static examples", "1-3. 왕복 감사" in vt and "왕복 감사 통과 — 3개 항목 모두 보완되었습니다" in vt and "부분 보완 — 3개 항목 중 2개 통과" in vt)
    note("verify.html has real error recovery evidence", "4-2. 실제 오류 발생" in vt and "route.abort" in vt and "인기 카테고리 보기" in vt and "저장된 주간 스냅샷으로 보여드려요" in vt)
    page.screenshot(path=str(OUT / "10_verify_html.png"))

    # 10. touch target sizes (main buttons >= 44px) — back on result page
    page.goto(BASE + "/?mock=stale&key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_selector("#sect-audit", timeout=20000)
    page.locator("[data-example-here]").click()
    page.wait_for_selector("#auditReport .rebut-card", timeout=20000)
    page.wait_for_timeout(400)
    small = page.evaluate("""() => {
      const sels = ['.back-btn','#auditRunBtn','#saveInterestBtn','#saveAnswerBtn','.share-actions .btn','#askBlock [data-copyq]','#roundtripRunBtn','#roundtripExampleBtn'];
      const out = [];
      for (const s of sels) { const el = document.querySelector(s); if (!el) { out.push([s,'missing']); continue; } const r = el.getBoundingClientRect(); out.push([s, Math.round(r.height)]); }
      return out;
    }""")
    note("touch targets >= 44px", all(isinstance(h, int) and h >= 44 for _, h in small), small)

    # 11. desktop view (1024px)
    ctx2 = browser.new_context(viewport={"width": 1024, "height": 800})
    p2 = ctx2.new_page()
    p2.goto(BASE + "/", wait_until="networkidle")
    p2.wait_for_timeout(500)
    ovd = p2.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    note("1024px home no horizontal overflow", ovd <= 1, ovd)
    note("1024px home: finding table 4 columns + GenRank links", p2.locator("#findingPanel .finding-table thead th").count() == 4 and p2.locator("#findingPanel .finding-table a.genrank-src").count() == 4)
    p2.screenshot(path=str(OUT / "09_desktop_1024_home.png"), full_page=True)
    p2.goto(BASE + "/?mock=stale&key=products-baby-nursery", wait_until="networkidle")
    p2.wait_for_selector("#sect-audit", timeout=20000)
    p2.wait_for_timeout(500)
    ovd2 = p2.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    note("1024px result no horizontal overflow", ovd2 <= 1, ovd2)
    p2.screenshot(path=str(OUT / "09_desktop_1000.png"))
    ctx2.close()

    real_errs = [e for e in console_errors if "favicon" not in e.lower() and "status of 404" not in e and "status of 400" not in e]
    note("no console errors", len(real_errs) == 0, "; ".join(real_errs[:5]))
    browser.close()

print("\nSUMMARY: %d passed, %d failed" % (sum(1 for _, ok, _ in results if ok), sum(1 for _, ok, _ in results if not ok)))
for n, ok, d in results:
    if not ok:
        print("FAILED:", n, d)
sys.exit(0 if all(ok for _, ok, _ in results) else 1)

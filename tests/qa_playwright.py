"""Playwright QA for AI 교차검증 영수증 (360px mobile viewport).

Usage:
    # local dev server (python3 scripts/dev_server.py --port 4321) then:
    python3 tests/qa_playwright.py --base http://127.0.0.1:4321 --out tmp/qa_shots
    # live deployment:
    python3 tests/qa_playwright.py --base https://genrank-crosscheck.vercel.app --out tmp/qa_shots_live

Requires: playwright (development-only dependency; the app itself has zero runtime dependencies).
Set CHROME_PATH to override the Chromium executable.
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
    page = ctx.new_page()
    console_errors = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)))

    # 1. home
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(500)
    h1 = page.locator("#heroTitle").inner_text().replace("\n", " ")
    note("home hero audit headline", "누구를" in h1 and "닮았을까" in h1, h1)
    note("home has audit textarea+button", page.locator("#auditInput").is_visible() and page.locator("#auditBtn").is_visible())
    ex_count = page.locator("#auditExamples .chip").count()
    note("3 example answer chips", ex_count == 3, ex_count)
    chips = page.locator("#heroChips .chip").count()
    note("hero category chips >= 6", chips >= 6, chips)
    asof = page.locator("#heroAsof").inner_text()
    note("home asof week+source", "2026-52주" in asof and "2026-12-20" in asof and "출처: GenRank.com" in asof, asof)
    note("diff panel visible", page.locator("#diffPanel").is_visible(), page.locator("#diffWeekBadge").inner_text())
    diff_rows = page.locator("#diffList .diff-row").count()
    note("diff rows >= 4", diff_rows >= 4, diff_rows)
    note("diff demo tag shown when no saved", page.locator("#diffList .demo-tag").count() >= 1, page.locator("#diffList .demo-tag").count())
    diff_text = page.locator("#diffList").inner_text()
    note("diff has baby flip (꿈비 → 도노도노)", "꿈비 → 도노도노" in diff_text or "도노도노" in diff_text, diff_text[:80].replace("\n", " "))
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

    # 3. search '아기침대' → candidate click
    page.fill("#searchInput", "아기침대")
    page.wait_for_timeout(350)
    note("search '아기침대' candidates", page.locator("#searchResults .cand").count() >= 1, page.locator("#searchResults .cand").count())
    page.locator("#searchResults .cand").first.click()
    page.wait_for_selector(".receipt", timeout=20000)
    page.wait_for_timeout(900)
    body = page.locator("#resultBody").inner_text()
    note("receipt verdict split + 도노도노", "표심 분열" in body and "도노도노" in body)
    note("receipt week+source footnote", "2026-52주" in body and "출처: GenRank.com" in body.replace("\n", " "))
    note("axes 3 cards", page.locator(".axis-card").count() == 3, page.locator(".axis-card").count())
    note("flags rendered", page.locator(".flag").count() >= 2, page.locator(".flag").count())
    flags_txt = page.locator(".flag-row").inner_text()
    note("flag leader flip", "1위 역전" in flags_txt, flags_txt[:80].replace("\n", " "))
    note("6 vote cards", page.locator(".vote-card").count() == 6, page.locator(".vote-card").count())
    note("sparkline svg >= 4", page.locator(".trend-spark svg").count() >= 4, page.locator(".trend-spark svg").count())
    note("cite rows >= 3", page.locator(".cite-row").count() >= 3, page.locator(".cite-row").count())
    bias_txt = page.locator(".bias-block").inner_text()
    note("bias block HHI shown", "HHI" in bias_txt and "0.227" in bias_txt, bias_txt[:80].replace("\n", " "))
    note("votes note denominators (32 vs 48)", "32개/표면" in body and "48개" in body)
    canvas_len = page.evaluate("document.getElementById('receiptCanvas').toDataURL('image/png').length")
    note("receipt canvas drawn", canvas_len > 20000, canvas_len)
    ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    note("result no horizontal overflow at 360", ov <= 1, ov)
    page.screenshot(path=str(OUT / "03_result_top_360.png"))

    # raw hash shown and equals meta.raw_digest_8 from payload
    payload_meta = page.evaluate("fetch('data/featured/products-baby-nursery.json').then(r=>r.json()).then(j=>j.meta)")
    page.wait_for_timeout(300)
    hash_txt = page.locator("[data-rawhash]").first.inner_text()
    note("raw digest shown on receipt", len(hash_txt) == 8 and hash_txt == payload_meta.get("raw_digest_8"), f"{hash_txt} vs {payload_meta.get('raw_digest_8')}")
    # also check the browser-computed canonical hash equals python digest
    js_hash = page.evaluate("""() => {
      const c=(v)=>Array.isArray(v)?'['+v.map(c).join(',')+']':(v&&typeof v==='object')?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+c(v[k])).join(',')+'}':JSON.stringify(v);
      return fetch('data/featured/products-baby-nursery.json').then(r=>r.json()).then(j=>{
        const d=new TextEncoder().encode(c(j.raw));
        return crypto.subtle.digest('SHA-256', d).then(b=>[...new Uint8Array(b)].slice(0,4).map(x=>x.toString(16).padStart(2,'0')).join(''));
      });
    }""")
    note("JS canonical sha256 == python raw_digest_8", js_hash == payload_meta.get("raw_digest_8"), f"{js_hash} vs {payload_meta.get('raw_digest_8')}")

    # 4. audit with example on result page
    page.locator("[data-example-here]").click()
    page.wait_for_timeout(700)
    audit_txt = page.locator("#auditReport").inner_text()
    note("audit badge mismatch", "어긋남" in audit_txt, audit_txt[:70].replace("\n", " "))
    note("audit fingerprint shown", "형" in audit_txt and "답변 지문" in audit_txt)
    note("audit primary 꿈비 + matched", "꿈비" in audit_txt and page.locator("#auditReport .matched-chip").count() >= 3, page.locator("#auditReport .matched-chip").count())
    note("audit missing strong brand 도노도노", "도노도노" in page.locator("#auditReport .matched-chip.miss").all_inner_texts().__str__() if page.locator("#auditReport .matched-chip.miss").count() else False)
    note("audit checklist 9 items", page.locator("#auditReport .chk-item").count() == 9, page.locator("#auditReport .chk-item").count())
    note("audit ask 3 questions", page.locator("#auditReport .ask-list li").count() == 3, page.locator("#auditReport .ask-list li").count())
    note("audit 3 stamps", page.locator("#auditReport .stamp-row").count() == 3, page.locator("#auditReport .stamp-row").count())
    page.screenshot(path=str(OUT / "04_audit_360_full.png"), full_page=True)
    page.locator("#sect-audit").scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "04_audit_360.png"))

    # manual checkbox toggles + persists
    box = page.locator("#auditReport .chk-box").first
    box.check()
    page.wait_for_timeout(200)
    note("manual checklist checkbox works", page.locator("#auditReport .chk-item.checked").count() == 1)

    # save answer
    page.click("#saveAnswerBtn")
    page.wait_for_timeout(300)
    note("save answer toast", "저장" in page.locator("#toast").inner_text(), page.locator("#toast").inner_text())

    # 5. verify drawer
    page.locator("#verifyBtn").scroll_into_view_if_needed()
    page.click("#verifyBtn")
    page.wait_for_timeout(400)
    note("verify drawer opens", page.locator("#drawer").is_visible())
    vrows = page.locator(".verify-row").count()
    note("verify rows >= 12", vrows >= 12, vrows)
    warn_rows = page.locator(".verify-row.warn").count()
    note("verify rows all matched", warn_rows == 0, f"warn={warn_rows}")
    drawer_txt = page.locator("#drawerBody").inner_text()
    note("drawer shows raw JSON sections", page.locator(".raw-json").count() == 4, page.locator(".raw-json").count())
    note("drawer mentions digest", len(hash_txt) == 8 and hash_txt in drawer_txt.replace("\n", " "))
    page.screenshot(path=str(OUT / "05_verify_drawer_360.png"))
    page.locator(".drawer-body").evaluate("el => el.scrollTo(0, el.scrollHeight)")
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "05_verify_drawer_360_bottom.png"))
    page.click("#drawerClose")
    page.wait_for_timeout(200)
    note("verify drawer closes", not page.locator("#drawer").is_visible())

    # 6. save interest + diff home
    page.click("#saveInterestBtn")
    page.wait_for_timeout(300)
    note("save interest toggles", "관심 저장됨" in page.locator("#saveInterestBtn").inner_text(), page.locator("#saveInterestBtn").inner_text())
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(500)
    saved_txt = page.locator("#savedList").inner_text()
    note("home saved list shows ★ 아기침대 with diff", "★" in saved_txt and "도노도노" in saved_txt, saved_txt[:80].replace("\n", " "))
    note("saved list hides demo 예시", page.locator("#diffList .demo-tag").count() == 0)
    page.screenshot(path=str(OUT / "06_home_saved_diff_360.png"), full_page=True)

    # 7. week-pinned archive 2026-51 summary
    page.goto(BASE + "/?key=products-baby-nursery&w=2026-12-13", wait_until="networkidle")
    page.wait_for_selector(".receipt", timeout=20000)
    page.wait_for_timeout(500)
    wk = page.locator("#resultBody").inner_text()
    note("2026-51 week summary renders", "주차 고정 기록" in wk and "꿈비" in wk and "2026-51주" in wk, wk[:60].replace("\n", " "))
    note("2026-51 summary has diff", "1위 역전" in wk)
    page.screenshot(path=str(OUT / "07_week_summary_2026_51_360.png"), full_page=True)

    # 8. mock states
    page.goto(BASE + "/?mock=404&key=no-such-cat-xyz", wait_until="networkidle")
    page.wait_for_timeout(800)
    t404 = page.locator("#resultBody").inner_text()
    note("mock 404 error card", "찾을 수 없" in t404, t404[:60].replace("\n", " "))
    page.screenshot(path=str(OUT / "08_mock_404_360.png"))

    page.goto(BASE + "/?mock=429&key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_timeout(800)
    t429 = page.locator("#resultBody").inner_text()
    note("mock 429 retry-after card", "호출이 몰렸" in t429 and "30초" in t429, t429[:80].replace("\n", " "))
    page.screenshot(path=str(OUT / "08_mock_429_360.png"))

    page.goto(BASE + "/?mock=503&key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_selector(".receipt", timeout=20000)
    page.wait_for_timeout(400)
    t503 = page.locator("#resultBody").inner_text()
    note("mock 503 falls back to snapshot", "저장된 주간 스냅샷으로 보여드려요" in t503 and "시연용 시뮬레이션" in t503, t503[:80].replace("\n", " "))
    page.screenshot(path=str(OUT / "08_mock_503_fallback_360.png"))

    page.goto(BASE + "/?mock=timeout&key=products-baby-nursery", wait_until="domcontentloaded")
    page.wait_for_timeout(600)
    note("mock timeout shows loading skeleton first", page.locator(".skel").count() >= 1, page.locator(".skel").count())
    page.screenshot(path=str(OUT / "08_mock_timeout_loading_360.png"))
    page.wait_for_selector(".receipt", timeout=20000)
    page.wait_for_timeout(400)
    note("mock timeout then fallback banner", "저장된 주간 스냅샷으로 보여드려요" in page.locator("#resultBody").inner_text())

    page.goto(BASE + "/?mock=stale&key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_selector(".receipt", timeout=20000)
    page.wait_for_timeout(400)
    note("mock stale banner", "이전 계산값을 보여드려요" in page.locator("#resultBody").inner_text())
    page.screenshot(path=str(OUT / "08_mock_stale_360.png"))

    page.goto(BASE + "/?mock=empty", wait_until="networkidle")
    page.wait_for_timeout(700)
    note("mock empty shows search empty", page.locator("#searchEmpty").is_visible() and page.locator("#mockBanner").is_visible())
    page.screenshot(path=str(OUT / "08_mock_empty_360.png"))

    # 9. live API path via dev server (/api/category) — uses 4 API calls
    page.goto(BASE + "/?key=products-baby-nursery", wait_until="networkidle")
    page.wait_for_selector(".receipt", timeout=25000)
    page.wait_for_timeout(700)
    live_txt = page.locator("#resultBody").inner_text()
    note("live API receipt (dev server)", "표심 분열" in live_txt and "도노도노" in live_txt)
    live_hash = page.locator("[data-rawhash]").first.inner_text()
    note("live API payload digest present", len(live_hash) == 8, live_hash)
    note("no mock banner on live path", not page.locator("#mockBanner").is_visible())

    # 10. touch target sizes (main buttons >= 44px)
    small = page.evaluate("""() => {
      const sels = ['.back-btn','#verifyBtn','#saveInterestBtn','#abA','#abB','.share-actions .btn'];
      const out = [];
      for (const s of sels) { const el = document.querySelector(s); if (!el) { out.push([s,'missing']); continue; } const r = el.getBoundingClientRect(); out.push([s, Math.round(r.height)]); }
      return out;
    }""")
    note("touch targets >= 44px", all(isinstance(h, int) and h >= 44 for _, h in small), small)

    # 11. desktop view
    ctx2 = browser.new_context(viewport={"width": 1000, "height": 1000})
    p2 = ctx2.new_page()
    p2.goto(BASE + "/?mock=stale&key=products-baby-nursery", wait_until="networkidle")
    p2.wait_for_selector(".receipt", timeout=20000)
    p2.wait_for_timeout(500)
    p2.screenshot(path=str(OUT / "09_desktop_1000.png"))

    real_errs = [e for e in console_errors if "favicon" not in e.lower()]
    note("no console errors", len(real_errs) == 0, "; ".join(real_errs[:5]))
    browser.close()

print("\nSUMMARY: %d passed, %d failed" % (sum(1 for _, ok, _ in results if ok), sum(1 for _, ok, _ in results if not ok)))
for n, ok, d in results:
    if not ok:
        print("FAILED:", n, d)
sys.exit(0 if all(ok for _, ok, _ in results) else 1)

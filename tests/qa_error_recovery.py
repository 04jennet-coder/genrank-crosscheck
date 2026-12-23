"""Real error -> guidance -> recovery evidence capture (local dev server).

Runs a headless Chromium (360px mobile) against the local dev server and records, for each
case, the actual error state text, the guidance shown, and the text after recovery.
The result is written to docs/error_recovery.json and rendered into verify.html by
scripts/build_verify.py (JavaScript-free evidence page).

Usage:
    python3 scripts/dev_server.py --port 4321 &
    python3 tests/qa_error_recovery.py --base http://127.0.0.1:4321
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

_ap = argparse.ArgumentParser()
_ap.add_argument("--base", default="http://127.0.0.1:4321")
_ap.add_argument("--out", default="docs/error_recovery.json")
_ARGS = _ap.parse_args()
BASE = _ARGS.base.rstrip("/")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / _ARGS.out
CHROME = os.environ.get("CHROME_PATH", "/workspace/.tools/chrome/chrome-linux64/chrome")
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
KST = timezone(timedelta(hours=9))
cases = []


def add(case_id, name, trigger, error_state, guidance, recovery, ok, evidence):
    cases.append({
        "id": case_id, "name": name, "trigger": trigger, "error_state": error_state,
        "guidance": guidance, "recovery": recovery, "ok": bool(ok), "evidence": evidence,
    })
    print(("PASS " if ok else "FAIL ") + name + " — " + evidence[:140], flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=UA)
    # 9차: 옛 대조 리포트는 접어 두었으므로 검사할 때만 펼친다
    ctx.add_init_script("""new MutationObserver(() => document.querySelectorAll('details.more-ask, details.answer-box').forEach((d) => { if (!d.dataset.qa) { d.dataset.qa = '1'; d.open = true; } })).observe(document, { childList: true, subtree: true });""")
    page = ctx.new_page()

    # --- A. real 404 (unknown category key) -> error card -> 인기 카테고리 보기 -> normal report
    api404 = page.request.get(BASE + "/api/category?key=no-such-cat-xyz")
    body404 = api404.text()
    page.goto(BASE + "/?key=no-such-cat-xyz", wait_until="networkidle")
    page.wait_for_timeout(1200)
    err_box = page.locator("#resultBody .error-card")
    err_visible = err_box.count() > 0
    err_txt = err_box.inner_text().replace("\n", " / ") if err_visible else "(no error card)"
    home_btn = page.locator("#errHomeBtn")
    guidance_404 = home_btn.inner_text().strip() if home_btn.count() else "(no button)"
    api_ok_text = "도노도노 104.8437"
    if home_btn.count():
        home_btn.click()
        page.wait_for_timeout(700)
        chip = page.locator("#heroChips .chip[data-cat='products-baby-nursery']").first
        chip.click()
        page.wait_for_selector("#auditReport", timeout=25000)
        page.wait_for_timeout(800)
        rec_txt = page.locator("#resultBody").inner_text()
        rec_ok = "반문 리포트" in rec_txt and "도노도노" in rec_txt and "104.8437" in rec_txt
    else:
        rec_txt, rec_ok = "", False
    add(
        "not_found_404",
        "없는 카테고리 (실제 API 404)",
        f"GET /api/category?key=no-such-cat-xyz → HTTP {api404.status} · 화면 /?key=no-such-cat-xyz",
        f"화면: {err_txt}",
        f"[{guidance_404}] 버튼 → 홈 인기 카테고리 칩 [아기침대]",
        ("홈 → 아기침대 클릭 → 2026-52주 리포트 정상 표시: '반문 리포트', '도노도노', '104.8437' 확인"
         if rec_ok else "복구 실패: " + rec_txt[:160].replace("\n", " ")),
        err_visible and "찾을 수 없" in err_txt and rec_ok,
        f"API {api404.status} 본문: {body404[:200]}",
    )

    # --- B. real network failure of /api/category (route.abort) -> snapshot fallback banner -> report
    page2 = ctx.new_page()
    page2.route("**/api/category*", lambda route: route.abort())
    page2.goto(BASE + "/?key=products-baby-nursery", wait_until="networkidle")
    try:
        page2.wait_for_selector("#sect-audit", timeout=25000)
    except Exception:
        pass
    page2.wait_for_timeout(600)
    btxt = page2.locator("#resultBody").inner_text()
    banner = page2.locator("#resultBody .banner").first.inner_text().replace("\n", " / ") if page2.locator("#resultBody .banner").count() else "(no banner)"
    # after the fallback loaded, run the example audit on the fallback snapshot (real user recovery step)
    audit_ok = False
    if page2.locator("[data-example-here]").count():
        page2.locator("[data-example-here]").click()
        try:
            page2.wait_for_selector("#auditReport .rebut-card", timeout=15000)
            page2.wait_for_timeout(500)
            atxt = page2.locator("#auditReport").inner_text()
            audit_ok = ("이번 주 종합 1위 ‘도노도노’가 이 답에 없습니다" in atxt
                        and "기준 주에 따라 엇갈림" in atxt and "52.2%" in atxt)
        except Exception:
            atxt = ""
    fb_ok = ("저장된 주간 스냅샷으로 보여드려요" in btxt and "반문 리포트" in btxt
             and "104.8437" in btxt and audit_ok)
    add(
        "network_fail_fallback",
        "실시간 API 네트워크 실패 → 저장 스냅샷 폴백 → 반문 리포트 복구",
        "Playwright가 /api/category 요청을 중단(route.abort) → fetch 실패 → 클라이언트가 data/featured/products-baby-nursery.json 자동 전환 · 화면 /?key=products-baby-nursery",
        "오류 카드 대신 저장 스냅샷 리포트 + 상단 배너: " + banner,
        "배너 안내: '실시간 API 호출이 어려워 2026-52주 (2026-12-20) 저장본(2026-12-21)을 사용했습니다. 수치는 같은 주 기준입니다.' → '예시 답 넣어 보기'로 반문 리포트 실행",
        ("저장 스냅샷으로 반문 카드 3개 정상 렌더: ‘도노도노’ 누락 · ‘기준 주에 따라 엇갈림’ · 쇼핑 52.2% 확인"
         if fb_ok else "폴백 실패: " + btxt[:200].replace("\n", " ")),
        fb_ok,
        f"배너={'저장된 주간 스냅샷으로 보여드려요' in btxt}, 반문 카드(도노도노/엇갈림/52.2%)={audit_ok}",
    )
    page2.close()

    # --- C. invalid key format (real API 400)
    api400 = page.request.get(BASE + "/api/category?key=bad%20key")
    body400 = api400.text()
    add(
        "invalid_key_400",
        "잘못된 key 형식 (실제 API 400)",
        "GET /api/category?key=bad%20key",
        f"HTTP {api400.status} · {body400[:160]}",
        "api/category.py validate_key() → {\"error\":\"key 파라미터가 없거나 형식이 올바르지 않아요\",\"code\":\"VALIDATION_ERROR\"}",
        "형식 검증으로 잘못된 요청을 400으로 즉시 반환 (실제 카테고리 조회 없음)",
        api400.status == 400 and "VALIDATION_ERROR" in body400,
        f"status={api400.status} body={body400[:160]}",
    )

    # --- D. search 0 results -> empty state guidance -> chip click -> candidates -> report
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_timeout(500)
    page.fill("#searchInput", "zzzz없는카테고리")
    page.wait_for_timeout(400)
    empty_txt = page.locator("#searchEmpty").inner_text().replace("\n", " / ") if page.locator("#searchEmpty").is_visible() else "(no empty state)"
    chip = page.locator("#emptyChips .chip[data-term='아기침대']").first
    chip_txt = chip.inner_text().strip() if chip.count() else "(no chip)"
    cand_ok = False
    rec_ok2 = False
    if chip.count():
        chip.click()
        page.wait_for_timeout(500)
        cands = page.locator("#searchResults .cand")
        cand_ok = cands.count() >= 1
        if cand_ok:
            cands.first.click()
            page.wait_for_selector("#sect-audit", timeout=25000)
            page.wait_for_timeout(700)
            rt = page.locator("#resultBody").inner_text()
            rec_ok2 = "반문 리포트" in rt and "도노도노" in rt
    add(
        "search_empty",
        "카테고리 검색 0건 → 빈 상태 안내 → 추천 검색어 칩",
        "홈 검색창에 'zzzz없는카테고리' 입력 (클라이언트 즉시 검색)",
        f"화면: {empty_txt}",
        f"추천 검색어 칩 [{chip_txt}] 클릭",
        ("추천 검색어 칩 클릭 → 검색 결과 후보 카드 표시 → 첫 후보 클릭 → 2026-52주 반문 리포트 정상 표시"
         if (cand_ok and rec_ok2) else "복구 실패"),
        "없는카테고리" in empty_txt and cand_ok and rec_ok2,
        f"빈 상태 문구에 '없는카테고리'={'없는카테고리' in empty_txt}, 후보 카드={cand_ok}, 리포트 복구={rec_ok2}",
    )

    # --- E. slow response (mock=timeout → 3s delay) → slow notice → snapshot fallback → report
    page3 = ctx.new_page()
    page3.goto(BASE + "/?mock=timeout&key=products-baby-nursery", wait_until="domcontentloaded")
    slow_txt = "(no slow note)"
    try:
        page3.wait_for_selector("#resultBody .loading-note", timeout=5000)
        page3.wait_for_timeout(1600)
        slow_txt = page3.locator("#resultBody .loading-note").inner_text().strip()
    except Exception:
        pass
    try:
        page3.wait_for_selector("#sect-audit", timeout=15000)
    except Exception:
        pass
    page3.wait_for_timeout(400)
    stxt = page3.locator("#resultBody").inner_text()
    slow_ok = ("응답이 늦어지고 있습니다" in slow_txt and "저장된 주간 스냅샷으로 보여드려요" in stxt
               and "반문 리포트" in stxt and "104.8437" in stxt)
    add(
        "slow_response",
        "느린 응답(3초 지연) → 늦음 안내 → 저장 스냅샷 폴백 → 리포트 복구",
        "화면 /?mock=timeout&key=products-baby-nursery · 시연용 3초 지연 후 503으로 전환",
        f"로딩 중 안내 문구: {slow_txt}",
        "‘응답이 늦어지고 있습니다. 저장해 둔 2026-52주 자료로 먼저 볼 수 있습니다.’ → 3초 뒤 저장 스냅샷 폴백 배너",
        ("저장 스냅샷 폴백 배너 + 반문 리포트 정상 표시(도노도노 104.8437)" if slow_ok else "폴백 실패: " + stxt[:180].replace("\n", " ")),
        slow_ok,
        f"늦음 안내={'응답이 늦어지고 있습니다' in slow_txt}, 배너={'저장된 주간 스냅샷으로 보여드려요' in stxt}",
    )
    page3.close()

    browser.close()

doc = {
    "schema": 1,
    "ran_at": datetime.now(KST).isoformat(timespec="seconds"),
    "base": BASE,
    "note": "로컬 dev_server.py(Vercel 함수 api/category.py와 같은 핸들러)에서 360px 헤드리스 Chromium으로 실측한 오류→안내→복구 기록입니다.",
    "cases": cases,
}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
passed = sum(1 for c in cases if c["ok"])
print(f"\nSUMMARY: {passed}/{len(cases)} error-recovery cases passed -> {OUT.relative_to(ROOT)}")
sys.exit(0 if passed == len(cases) else 1)

#!/usr/bin/env python3
"""휴대폰 폭에서 첫 화면과 결과 화면을 재어 docs/phone.md에 적는다. 손으로 고치지 않는다.

    python3 scripts/dev_server.py --port 4321 &
    python3 tests/measure_phone.py --base http://127.0.0.1:4321     # CHROME_PATH로 브라우저 지정 가능
"""
import argparse
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ANSWER = "아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다."
HOME = [("제목", "#heroTitle"), ("한 줄 설명", "#heroSub"), ("답 붙여넣는 칸", "#auditInput"), ("[이름마다 질문 찾기]", "#auditBtn"),
        ("예시 답 고르기", "#auditExamples"), ("예시 결과 제목", "#splitTitle"), ("줄 그은 답", "#splitExample .memo-answer")]
RESULT = [("결과 제목", "#memoTitle"), ("사려는 물건 고르기", ".wants"), ("이름 목록", "#memo .memo-list"),
          ("[이 질문으로 다시 묻기]", '[data-act="ask"]'), ("[가격 보기]", '[data-act="price"]'), ("[메모에 담기]", '[data-act="keep"]')]
WIDTHS = [(320, 568), (360, 800), (390, 844), (430, 932)]
JS = """() => {
  const ok = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('.sr-only,.skip-link'); };
  let min = 99; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode, e = n.parentElement; if (n.textContent.trim() && ok(e) && !e.closest('script,style')) min = Math.min(min, parseFloat(getComputedStyle(e).fontSize)); }
  let low = 999; document.querySelectorAll('button,summary,input,textarea,a.btn,.chip').forEach((e) => { if (ok(e)) low = Math.min(low, Math.round(e.getBoundingClientRect().height)); });
  return { over: Math.max(0, document.documentElement.scrollWidth - innerWidth), min, low };
}"""


def table(page, rows, height):
    out = []
    for name, sel in rows:
        b = page.locator(sel).first.bounding_box()
        f = page.locator(sel).first.evaluate("(e) => { const s = getComputedStyle(e); return `${parseFloat(s.fontSize)}px ${s.fontWeight}`; }")
        out.append(f"| {name} | {round(b['y'])} | {round(b['width'])}×{round(b['height'])} | {f} | {'예' if b['y'] + b['height'] <= height else '아래'} |")
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="http://127.0.0.1:4321"); ap.add_argument("--shots")
    a = ap.parse_args()
    md, checks = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-sandbox"])
        for w, h in WIDTHS:
            c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
            page = c.new_page(); page.goto(a.base + "/", wait_until="networkidle")
            m1 = page.evaluate(JS); home = table(page, HOME, h)
            if a.shots: page.screenshot(path=f"{a.shots}/home_{w}.png")
            page.fill("#auditInput", ANSWER); page.click("#auditBtn"); page.wait_for_selector("#memoTitle", timeout=20000); page.wait_for_timeout(900)
            m2 = page.evaluate(JS); result = table(page, RESULT, h)
            if a.shots: page.screenshot(path=f"{a.shots}/result_{w}.png")
            for name, m in (("첫 화면", m1), ("결과 화면", m2)):
                good = m["over"] == 0 and m["min"] >= 13 and m["low"] >= 44
                checks.append(f"| {name} | {w}×{h} | {m['over']}px | {m['min']:g}px | {m['low']}px | {'통과' if good else '고칠 것'} |")
            if w == 360: keep = (home, result)
            c.close()
        b.close()
    head = "| 위에서부터 | 시작(px) | 크기(px) | 글자 | 첫 화면 안 |\n|---|---|---|---|---|"
    md += ["# 휴대폰에서 잰 값", "", "`python3 tests/measure_phone.py`가 Chromium으로 재서 적은 표입니다.", "",
           "## 첫 화면 배치 (360×800)", "", head, *keep[0], "", "## [이름마다 질문 찾기]를 누른 뒤 (360×800)", "", head, *keep[1], "",
           "## 폭 4가지에서 잰 값", "", "기준: 가로 넘침 0px, 가장 작은 글자 13px 이상, 누르는 곳 높이 44px 이상", "",
           "| 화면 | 크기 | 가로 넘침 | 가장 작은 글자 | 가장 낮은 누르는 곳 | 결과 |", "|---|---|---|---|---|---|", *checks, ""]
    (ROOT / "docs" / "phone.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

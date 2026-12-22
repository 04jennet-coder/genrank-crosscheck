#!/usr/bin/env python3
"""Shared images for /unsaid and /discover.html (1200×630) — Pillow + Noto Sans CJK KR.

Usage: python3 scripts/build_og_static.py   → assets/og/unsaid.png · assets/og-discover.png
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"


def wrap(draw, text, font, maxw):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render(path: Path, eyebrow: str, title_lines: list[str], big: str, sub: str, url: str) -> None:
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1200, 630), "#f7f4ee")
    d = ImageDraw.Draw(im)
    f_eyebrow = ImageFont.truetype(FONT, 26)
    f_title = ImageFont.truetype(FONT, 66)
    f_big = ImageFont.truetype(FONT, 74)
    f_sub = ImageFont.truetype(FONT, 30)
    f_small = ImageFont.truetype(FONT, 22)
    d.rectangle([0, 0, 1200, 14], fill="#1f4d3f")
    d.text((60, 46), eyebrow, font=f_eyebrow, fill="#1f4d3f", stroke_width=1, stroke_fill="#1f4d3f")
    y = 100
    for ln in title_lines:
        d.text((60, y), ln, font=f_title, fill="#1b1a17", stroke_width=2, stroke_fill="#1b1a17")
        y += 80
    d.rounded_rectangle([56, y + 8, 1140, y + 122], radius=14, fill="#ffd84d")
    d.text((76, y + 24), big, font=f_big, fill="#1b1a17", stroke_width=2, stroke_fill="#1b1a17")
    y += 146
    for ln in wrap(d, sub, f_sub, 1080)[:2]:
        d.text((60, y), ln, font=f_sub, fill="#3d3a34")
        y += 40
    d.line([60, 520, 1140, 520], fill="#d3cabb", width=2)
    d.text((60, 540), url, font=f_small, fill="#1f4d3f", stroke_width=1, stroke_fill="#1f4d3f")
    d.text((60, 576), "출처: GenRank.com · AI 추천 빈도 기준 · 품질·판매 순위 아님", font=f_small, fill="#6f695e")
    im.save(path, optimize=True)


def main() -> None:
    u = json.loads((ROOT / "data" / "unsaid.json").read_text(encoding="utf-8"))
    s = u["summary"]
    miss = round((100 - s["known_answers_with_leader_pct"]) / 20)
    render(
        ASSETS / "og" / "unsaid.png",
        "반문(反問) · 이번 주 발견 · GenRank.com 52개 품목 × AI 6곳 · 최근 4주",
        ["AI는 1위를 알고도", f"5번 중 {miss}번은 말하지 않았습니다"],
        f"{s['known_answers']:,}편 중 {s['known_answers_with_leader']:,}편 ({s['known_answers_with_leader_pct']}%)",
        f"이번 주 1위 이름은 {s['cells']}가지 조합 중 {s['cells_known']}가지에서 한 번 이상 나왔지만, 답에 적힌 건 {s['known_answers_with_leader_pct']}%뿐",
        "genrank-crosscheck.vercel.app/unsaid",
    )
    f = json.loads((ROOT / "data" / "findings.json").read_text(encoding="utf-8"))
    cs, cr = f["citation_source"], f["close_race_flip"]
    render(
        ASSETS / "og-discover.png",
        "반문(反問) · 52개 카테고리 발견 보고서 · GenRank.com 2026-52주",
        ["AI가 가장 많이 인용한 출처는", f"{cs['naver_top_n']}/{cs['n']}곳에서 blog.naver.com"],
        f"박빙 {cr['close_n']}곳 중 {cr['close_flips']}곳이 1위 역전",
        f"1위 격차 {cr['threshold_pct']}% 미만 {cr['close_flips']}/{cr['close_n']}({cr['close_flip_pct']}%) vs 이상 {cr['wide_flips']}/{cr['wide_n']}({cr['wide_flip_pct']}%) · 최다 인용 출처 {cs['naver_top_pct']}%",
        "genrank-crosscheck.vercel.app/discover.html",
    )
    print("wrote assets/og/unsaid.png, assets/og-discover.png")


if __name__ == "__main__":
    main()

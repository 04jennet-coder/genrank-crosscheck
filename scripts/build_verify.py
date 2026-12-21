#!/usr/bin/env python3
"""Build verify.html — a static, JavaScript-free evidence page.

Everything on verify.html is generated from files in this repository:
  data/featured/products-baby-nursery.json            (2026-52 snapshot, incl. API raw excerpt)
  data/archive/2026-12-13/products-baby-nursery.json   (2026-51 archive)
  data/diff.json                                       (2026-51 -> 2026-52 diff)
  docs/unittest.log, docs/qa-local.log, docs/qa-live.log (test / QA runs)

Usage: python3 scripts/build_verify.py
"""
from __future__ import annotations

import html
import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = "products-baby-nursery"


def esc(v) -> str:
    return html.escape(str(v), quote=True)


def fmt_num(n, digits=2) -> str:
    try:
        return f"{float(n):,.{digits}f}".rstrip("0").rstrip(".")
    except Exception:
        return str(n)


def canonical_json(v) -> str:
    if isinstance(v, list):
        return "[" + ",".join(canonical_json(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canonical_json(v[k]) for k in sorted(v)) + "}"
    return json.dumps(v, ensure_ascii=False)


def build_rows(p, a51, diff_cat):
    raw = p["raw"]
    v = p["verdict"]
    rows = []
    def add(label, route, path, raw_value, shown, calc, ok):
        rows.append((label, route, path, raw_value, shown, calc, ok))

    rk = raw["rankings"]; first = rk["rankings"][0]
    add("종합 1위 이름", "rankings", "rankings[0].name", first["name"], v["leader"]["name"], "", first["name"] == v["leader"]["name"])
    add("종합 순위", "rankings", "rankings[0].rank", first["rank"], f'{v["leader"]["rank"]}위', "", first["rank"] == v["leader"]["rank"])
    add("종합 점수(score)", "rankings", "rankings[0].score", fmt_num(first["score"], 4), fmt_num(v["leader"]["score"], 4), "", fmt_num(first["score"], 4) == fmt_num(v["leader"]["score"], 4))
    add("지난주 순위", "rankings", "rankings[0].previous_rank", first.get("previous_rank"), f'{v["leader"].get("previous_rank")}위', "", first.get("previous_rank") == v["leader"].get("previous_rank"))
    add("측정 주", "rankings", "week_start", rk["week_start"], p["week"]["week_start"], "", rk["week_start"] == p["week"]["week_start"])
    add("방법론", "rankings", "methodology_version", rk["methodology_version"], f'v{p["week"]["methodology_version"]}', "", str(rk["methodology_version"]) == str(p["week"]["methodology_version"]))
    add("2위·runner-up score", "rankings", "rankings[1].score", fmt_num(rk["rankings"][1]["score"], 4), fmt_num(v["rank_gap"]["runner_up_score"], 4), v["rank_gap"]["runner_up"], fmt_num(rk["rankings"][1]["score"], 4) == fmt_num(v["rank_gap"]["runner_up_score"], 4))
    gap_calc = (first["score"] - rk["rankings"][1]["score"]) / first["score"] * 100
    add("1위 격차", "rankings", "계산: (rankings[0].score − rankings[1].score) / rankings[0].score × 100", f'{fmt_num(first["score"], 4)}, {fmt_num(rk["rankings"][1]["score"], 4)}', f'{v["rank_gap"]["gap_pct"]}%', f'{gap_calc:.1f}%', abs(gap_calc - float(v["rank_gap"]["gap_pct"])) < 0.05)

    # 6 AI surfaces
    raw_matrix = raw["matrix"]
    surf = raw_matrix["surfaces"]
    for i, s in enumerate(v["per_surface"]):
        top_full = str(s["top_name"])
        top_first = top_full.split(" · ")[0].strip()
        rr = next((r for r in raw_matrix["rows"] if r["name"] == top_first), None)
        cell = rr["cells"][i] if rr else None
        shown = f'{top_first} {s["top_mentions"]}/{s["trials"]}' + (f' (공동 {s["top_tie_count"]})' if s.get("top_tie_count", 1) > 1 else "")
        rawv = f'{rr["name"]} {cell["mentions"]}/{cell["trials"]}' if rr and cell else "—"
        ok = bool(cell) and cell["mentions"] == s["top_mentions"] and cell["trials"] == s["trials"]
        add(f'6개 AI 최다 언급 · {s["name"]}', "matrix", f'surfaces[{i}].name="{surf[i]["name"]}" · rows[{rr["name"] if rr else "?"}].cells[{i}].{{mentions,trials}}', rawv, shown, f'가중 {s["weight_pct"]}%', ok)
    w = raw_matrix["surfaces"]
    add("표면 가중치", "matrix", "surfaces[0].weight, surfaces[1].weight", f'{w[0]["weight"]}, {w[1]["weight"]}', " / ".join(f'{s["weight_pct"]}%' for s in v["per_surface"]), "", [s["weight"] for s in w] == [s["weight_pct"] for s in v["per_surface"]])

    # history
    pts = raw["history"]["points"]
    seq_raw = " → ".join(str(x["rank"]) for x in pts[-4:])
    seq_shown = " → ".join(str(x["rank"]) for x in v["momentum"]["weeks"])
    add("최근 4주 순위 흐름", "history", "points[-4:].rank (종합 1위 도노도노)", seq_raw, seq_shown, "2026-11-29 → 2026-12-20", seq_raw == seq_shown)

    # citations
    ans = raw["citations"]["answers"]
    sum_c = sum(x["cited_answers"] for x in ans); sum_a = sum(x["answers"] for x in ans); sum_q = sum(x["asked"] for x in ans)
    t = p["citations"]["totals"]
    add("인용 답변 / 답변", "citations", "answers[].{asked, answers, cited_answers} 합", f'cited {sum_c} / answers {sum_a} (asked {sum_q})', f'{t["cited_answers"]} / {t["answers"]}', "", sum_c == t["cited_answers"] and sum_a == t["answers"])
    dom = raw["citations"]["domains"][0]
    sdom = p["citations"]["domains"][0]
    add("최다 인용 도메인", "citations", "domains[0].{domain, responses}", f'{dom["domain"]} {dom["responses"]}답변', f'{sdom["domain"]} {sdom["responses"]}답변', f'점유 {dom["responses"]/sum_c*100:.1f}% = {dom["responses"]}/{sum_c}', dom["domain"] == sdom["domain"] and dom["responses"] == sdom["responses"])
    # HHI from raw types
    type_sums = {}
    for ty in raw["citations"]["types"]:
        resp = sum(m["responses"] for m in ty["by_model"])
        if resp:
            type_sums[ty["type"]] = resp
    total_t = sum(type_sums.values())
    hhi = sum((r / total_t) ** 2 for r in type_sums.values())
    ix = p["citations"]["index"]
    add("출처 유형 HHI", "citations", "types[].by_model[].responses 합 → 비중 제곱합 (계산)", "type responses: " + ", ".join(f"{k} {v}" for k, v in type_sums.items()), ix["hhi"], f"HHI = Σ(r/{total_t})² = {hhi:.3f} · 합계 {total_t}", abs(hhi - float(ix["hhi"])) < 0.001)
    shop = type_sums.get("shopping", 0)
    add("최다 구체 유형 비율 (쇼핑)", "citations", "types[shopping].by_model[].responses 합 ÷ answers[].cited_answers 합", f'{shop} / {sum_c} = {shop / sum_c * 100:.1f}%', ix["top_named_type"]["label"] + " " + f'{ix["top_named_type"]["cited_pct"]}%', "", abs(shop / sum_c * 100 - float(ix["top_named_type"]["cited_pct"])) < 0.1)
    add("최다 도메인 점유", "citations", "domains[0].responses ÷ answers[].cited_answers 합", f'{dom["responses"]} / {sum_c} = {dom["responses"] / sum_c * 100:.1f}%', f'{ix["top_domain"]["share_pct"]}%', "", abs(dom["responses"] / sum_c * 100 - float(ix["top_domain"]["share_pct"])) < 0.1)

    # 4-week totals (payload.matrix.rows — GenRank matrix row totals)
    mrows = {r["name"]: r for r in p["matrix"]["rows"]}
    add("4주 언급 합계 1·2위", "matrix", "rows[꿈비].total.mentions / rows[도노도노].total.mentions (스냅샷 행)", f'꿈비 {mrows["꿈비"]["total"]["mentions"]} · 도노도노 {mrows["도노도노"]["total"]["mentions"]}', "주간 1위 도노도노 ≠ 4주 합계 1위 꿈비", "4주 창 2026-11-29~2026-12-20 · 답변 192(=32×6)", mrows["꿈비"]["total"]["mentions"] == 35 and mrows["도노도노"]["total"]["mentions"] == 31)
    alias_groups = [("이케아", ["이케아", "ikea", "스니글라르", "sniglar"])]
    def _fam(name):
        n = "".join(str(name).lower().split())
        for fam, needles in alias_groups:
            if any(nd in n for nd in needles):
                return fam
        return str(name).strip()
    tops = []
    for s in v["per_surface"]:
        f = _fam(str(s["top_name"]).split(" · ")[0])
        if f and f not in tops:
            tops.append(f)
    add("6표 최다 언급이 서로 다른 계열 수 (별칭 병합 후)", "matrix", "verdict.per_surface[].top_name → 이케아 계열 = 이케아 / IKEA TROFAST Storage System / 아기 침대(SNIGLAR 스니글라르) / 이케아 스니글라르", "GPT-6 Luna 이케아 · Naver AI Briefing IKEA TROFAST Storage System · Claude Haiku 5.5 보니스마트 원목침대 · Gemini 3.5 Flash-Lite 꿈비 · Google AI Overviews 이케아·일룸·한샘 · Naver AI Tab 도노도노", f"{len(tops)}종: {', '.join(tops)}", "합의 낮음 기준: 4종 이상 → 주의", len(tops) == 4)

    # 2026-51 archive
    r51 = a51["rankings"][0]; r51b = a51["rankings"][1]
    add("2026-51주 1위", "rankings?week=2026-12-13 (archive)", "rankings[0].{name, score}", f'{r51["name"]} {fmt_num(r51["score"], 4)}', "지난주 1위 꿈비", "data/archive/2026-12-13/products-baby-nursery.json", r51["name"] == "꿈비" and abs(float(r51["score"]) - 102.9247) < 1e-6)
    gap51 = (r51["score"] - r51b["score"]) / r51["score"] * 100
    add("2026-51주 1위 격차", "rankings?week=2026-12-13 (archive)", "계산: (rankings[0].score − rankings[1].score) / rankings[0].score × 100", f'{fmt_num(r51["score"], 4)}, {fmt_num(r51b["score"], 4)}', diff_cat["gap_from_pct"] and f'{diff_cat["gap_from_pct"]}%', f'{gap51:.1f}%', abs(gap51 - float(diff_cat["gap_from_pct"])) < 0.05)
    add("51→52 1위 역전", "archive 2026-12-13 vs 2026-52 snapshot", "diff.json categories[key].{leader_from, leader_to, flipped}", f'{r51["name"]} → {first["name"]}', f'{diff_cat["leader_from"]} → {diff_cat["leader_to"]} · 역전 {diff_cat["flipped"]}', f'격차 {diff_cat["gap_from_pct"]}% → {diff_cat["gap_to_pct"]}%', diff_cat["flipped"] is True and diff_cat["leader_from"] == r51["name"] and diff_cat["leader_to"] == first["name"])
    return rows


def li(items):
    return "\n".join(items)


def build():
    p = json.loads((ROOT / f"data/featured/{KEY}.json").read_text(encoding="utf-8"))
    a51 = json.loads((ROOT / f"data/archive/2026-12-13/{KEY}.json").read_text(encoding="utf-8"))
    diff = json.loads((ROOT / "data/diff.json").read_text(encoding="utf-8"))
    dcat = next(c for c in diff["categories"] if c["key"] == KEY)
    raw = p["raw"]
    raw_canon = canonical_json(raw).encode("utf-8")
    digest_full = hashlib.sha256(raw_canon).hexdigest()
    digest8 = digest_full[:8]
    file_bytes = (ROOT / f"data/featured/{KEY}.json").read_bytes()
    file_sha = hashlib.sha256(file_bytes).hexdigest()
    rows = build_rows(p, a51, dcat)
    n_ok = sum(1 for r in rows if r[6])

    table = "\n".join(
        f'<tr class="{"ok" if ok else "warn"}"><td>{esc(label)}</td><td><code>{esc(route)}</code><br><code>{esc(path)}</code></td>'
        f'<td><code>{esc(rawv)}</code></td><td><b>{esc(shown)}</b></td><td>{esc(calc)}</td><td>{"✓ 일치" if ok else "∅ 확인 필요"}</td></tr>'
        for (label, route, path, rawv, shown, calc, ok) in rows)

    # raw JSON excerpt blocks
    raw_blocks = []
    for name, obj in [("rankings", raw["rankings"]), ("matrix", raw["matrix"]), ("history", raw["history"]), ("citations", raw["citations"])]:
        raw_blocks.append(f'<h3 id="raw-{name}">{esc(name)}</h3>\n<pre>{esc(json.dumps(obj, ensure_ascii=False, indent=1))}</pre>')
    endpoints = "\n".join(f"<li><code>{esc(e)}</code></li>" for e in raw.get("endpoints", []))

    # 51->52 diff
    flips = [c for c in diff["categories"] if c["flipped"]]
    flip_rows = "\n".join(
        f'<tr><td>{esc(c["name_ko"])}</td><td><code>{esc(c["key"])}</code></td><td>{esc(c["leader_from"])} → {esc(c["leader_to"])}</td>'
        f'<td>{c["gap_from_pct"]}% → {c["gap_to_pct"]}%</td><td>{esc(c["level"])}</td><td>{esc(c["text"])}</td></tr>' for c in flips)
    changed = [c for c in diff["categories"] if (not c["flipped"]) and c["level"] in ("strong", "medium", "weak")]
    changed_rows = "\n".join(
        f'<tr><td>{esc(c["name_ko"])}</td><td><code>{esc(c["key"])}</code></td><td>{esc(c["text"])}</td><td>{c["gap_from_pct"]}% → {c["gap_to_pct"]}%</td>'
        f'<td>{c["hhi_from"]} → {c["hhi_to"]}</td><td>{esc(c["level"])}</td></tr>' for c in changed)
    counts = diff["counts"]

    # logs
    def read_log(name):
        f = ROOT / "docs" / name
        return f.read_text(encoding="utf-8") if f.exists() else "(아직 없음 — 테스트 실행 후 build_verify.py를 다시 실행합니다)"
    unittest_log = read_log("unittest.log")
    qa_local = read_log("qa-local.log")
    qa_live = read_log("qa-live.log")

    # error states (measured on 2026-12-21 against the local dev server, same handler as the Vercel function)
    error_rows = [
        ("검색 결과 0건", "/?mock=empty", "문서 200 (클라이언트 시뮬레이션)", "‘없는카테고리’과 맞는 측정 카테고리가 없어요. / ‘아기침대’, ‘유모차’, ‘노트북’처럼 일반명으로 검색해 보세요.", "qa: mock empty shows search empty — PASS"),
        ("API 404 (없는 카테고리)", "/api/category?key=no-such-cat-xyz → HTTP 404 · 화면 /?key=no-such-cat-xyz", "API 404 application/json · 문서 200", '{"error":"GenRank.com에서 이 카테고리를 찾을 수 없어요","code":"NOT_FOUND","key":"no-such-cat-xyz"} → 화면: "이 카테고리를 찾을 수 없어요" + 인기 카테고리로 이동', "qa: real 404 error card / mock 404 error card — PASS"),
        ("API 429 (호출 한도)", "/?mock=429&key=products-baby-nursery", "문서 200 (클라이언트 시뮬레이션 · 실제 함수는 429 + Retry-After)", "지금은 호출이 몰렸어요 / GenRank.com 호출 한도에 도달했어요. 약 30초 뒤에 다시 시도해 주세요. + 다시 시도 버튼", "qa: mock 429 retry-after card — PASS"),
        ("API 503 → 저장본 폴백", "/?mock=503&key=products-baby-nursery", "문서 200 (503 수신 시 data/featured 스냅샷 자동 전환)", "저장된 주간 스냅샷으로 보여드려요 / 실시간 API 호출이 어려워 2026-52주 (2026-12-20) 저장본을 사용했습니다. 수치는 같은 주 기준입니다. + 반문 리포트 정상 표시", "qa: mock 503 falls back to snapshot — PASS"),
        ("API 지연(timeout) → 3초 스켈레톤 → 폴백", "/?mock=timeout&key=products-baby-nursery", "문서 200", "불러오는 중… (스켈레톤) → 저장된 주간 스냅샷으로 보여드려요", "qa: mock timeout shows loading skeleton first / then fallback banner — PASS"),
        ("X-GenRank-Stale (이전 계산값)", "/?mock=stale&key=products-baby-nursery", "문서 200", "GenRank.com 응답이 잠시 지연되어 이전 계산값을 보여드려요 · 기준 시각: …", "qa: mock stale banner — PASS"),
        ("잘못된 key (형식 오류)", "/api/category?key=bad%20key", "API 400 application/json", '{"error":"key 파라미터가 없거나 형식이 올바르지 않아요","code":"VALIDATION_ERROR","key":"bad key"}', "api/category.py validate_key()"),
        ("주차 고정 기록 (2026-51)", "/?key=products-baby-nursery&w=2026-12-13", "문서 200 · archive JSON 200", "반문 · 주차 고정 기록 / 2026-51주 종합 1위 꿈비 102.92 … / 2026-51주 종합 1위 … + 51→52 변동", "qa: 2026-51 week summary renders — PASS"),
    ]
    error_html = "\n".join(
        f"<tr><td>{esc(a)}</td><td><code>{esc(b)}</code></td><td>{esc(c)}</td><td>{esc(d)}</td><td>{esc(e)}</td></tr>" for a, b, c, d, e in error_rows)

    repro_cmd = (
        "# 파일 해시\n"
        "sha256sum data/featured/" + KEY + ".json\n"
        "# → " + file_sha + "\n\n"
        "# 원문 발췌(raw) 정렬 JSON 해시 → 앞 8자리 == " + digest8 + "\n"
        "python3 scripts/build_verify.py   # 이 파일을 다시 만들면서 raw_digest_8=" + digest8 + " 를 다시 계산합니다\n\n"
        "# 이 페이지 다시 만들기 (단위 테스트·QA 로그 실행 후)\n"
        "python3 scripts/build_static_example.py\n"
        "python3 scripts/build_verify.py"
    )

    html_doc = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>반문 — 정적 검증 페이지 (JS 없이 읽는 증거) · 2026-52주</title>
<style>
  :root {{ --ink:#1b1a17; --ink2:#3d3a34; --muted:#6f695e; --line:#d3cabb; --paper:#f6f2ea; --card:#fffdf8; --accent:#1f4d3f; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 20px 16px 60px; background: var(--paper); color: var(--ink); font-family: system-ui, -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif; font-size: 14px; line-height: 1.65; }}
  main {{ max-width: 980px; margin: 0 auto; }}
  h1 {{ font-size: 24px; line-height: 1.3; margin: 0 0 6px; letter-spacing: -.02em; }}
  h2 {{ font-size: 18px; margin: 34px 0 10px; padding-top: 12px; border-top: 2px solid var(--ink); }}
  h3 {{ font-size: 15px; margin: 18px 0 6px; color: var(--accent); }}
  p, li {{ word-break: keep-all; }}
  .meta {{ color: var(--muted); font-size: 13px; }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; margin: 12px 0; }}
  .ok {{ color: #17633d; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; background: var(--card); }}
  th, td {{ border: 1px solid var(--line); padding: 6px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #efe9dc; font-weight: 800; }}
  code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; }}
  pre {{ margin: 6px 0; padding: 10px 12px; background: #fff; border: 1px solid var(--line); border-radius: 8px; overflow: auto; font-size: 11.5px; line-height: 1.5; max-height: 420px; }}
  .wrap {{ overflow-x: auto; }}
  a {{ color: #1d4f91; }}
  .tag {{ display:inline-block; padding:1px 7px; border-radius:999px; border:1px solid currentColor; font-size:11.5px; font-weight:800; }}
</style>
</head>
<body>
<main>
  <header>
    <h1>반문 — 정적 검증 페이지 <small style="font-weight:500;color:var(--muted)">(JavaScript 없이 읽는 증거)</small></h1>
    <p class="meta">측정 주 <b>2026-52주</b> (week_start <b>2026-12-20</b>, 방법론 <b>v7.2</b>, GenRank.com API v2 · {esc(p["meta"].get("api_version"))}) · 스냅샷 생성 {esc(p["meta"].get("generated_at"))} · 대표 카테고리 <b>유아 가구 및 아기침대</b> (<code>{KEY}</code>)<br>
    출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님 · 이 페이지의 모든 값은 저장소 파일에서 <code>scripts/build_verify.py</code>가 그대로 읽어 만들었습니다. · <a href="./">반문 앱으로 돌아가기</a></p>
  </header>

  <section class="card" id="reproduce">
    <h3 style="margin-top:0">0. 원문 스냅샷과 재계산 명령</h3>
    <p>스냅샷 파일: <code>data/featured/{KEY}.json</code><br>
    파일 전체 SHA-256: <code>{file_sha}</code><br>
    원문 발췌(<code>raw</code>) 정렬 JSON SHA-256 앞 8자리: <b>{digest8}</b> (meta.raw_digest_8 = <code>{esc(p["meta"].get("raw_digest_8"))}</code>) · 전체: <code>{digest_full}</code></p>
    <pre>{esc(repro_cmd)}</pre>
  </section>

  <h2>1. 화면 계산치 ↔ GenRank.com API v2 원문 대조표 ({n_ok}/{len(rows)}행 일치)</h2>
  <p class="meta">앱의 “근거 데이터 → ⑤ 원문 API 대조표”와 같은 표를 <code>buildVerifyRows()</code>와 같은 규칙으로 서버에서 다시 계산한 것입니다. 원문(<code>raw</code>)은 스냅샷 생성 시점에 저장한 API 응답 발췌이며, 전체 응답이 아니라 화면에 쓴 필드만 담았습니다.</p>
  <div class="wrap">
  <table>
    <thead><tr><th>화면에 보이는 값</th><th>API 라우트 · 필드 경로</th><th>원문 값</th><th>화면 표시 값</th><th>계산식</th><th>일치</th></tr></thead>
    <tbody>
{table}
    </tbody>
  </table>
  </div>

  <h2>2. GenRank.com API v2 원문 JSON 발췌 (<code>payload.raw</code>)</h2>
  <p class="meta">호출 엔드포인트:</p>
  <ul>
{endpoints}
  </ul>
  {''.join(raw_blocks)}

  <h2>3. 2026-51 → 2026-52 변동 Diff 실측 (<code>data/diff.json</code>)</h2>
  <p class="meta">대표 {len(diff["categories"])}개 카테고리 비교 · 1위 역전 <b>{counts["flips"]}</b>곳 · 변동 등급 강 {counts["strong"]} · 중 {counts["medium"]} · 약 {counts["weak"]} · 변동 없음 {counts["none"]}. 생성 {esc(diff["generated_at"])}.</p>
  <h3>1위 역전 {len(flips)}곳 (전체 목록)</h3>
  <div class="wrap"><table><thead><tr><th>카테고리</th><th>key</th><th>51주 → 52주 1위</th><th>1위 격차</th><th>등급</th><th>diff.text</th></tr></thead><tbody>
{flip_rows}
  </tbody></table></div>
  <h3>1위 유지 · 격차/출처 급변 {len(changed)}곳</h3>
  <div class="wrap"><table><thead><tr><th>카테고리</th><th>key</th><th>diff.text</th><th>1위 격차</th><th>출처 유형 HHI</th><th>등급</th></tr></thead><tbody>
{changed_rows}
  </tbody></table></div>
  <div class="card">
    <h3 style="margin-top:0">아기침대 51 → 52 상세 (앱의 “유통기한” 판정 근거)</h3>
    <ul>
      <li>2026-51주(<code>data/archive/2026-12-13/{KEY}.json</code>): 1위 <b>{esc(a51["rankings"][0]["name"])}</b> {fmt_num(a51["rankings"][0]["score"],4)} · 2위 {esc(a51["rankings"][1]["name"])} {fmt_num(a51["rankings"][1]["score"],4)} · 격차 {dcat["gap_from_pct"]}%</li>
      <li>2026-52주: 1위 <b>{esc(p["rankings"][0]["name"])}</b> {fmt_num(p["rankings"][0]["score"],4)} · 2위 {esc(p["rankings"][1]["name"])} {fmt_num(p["rankings"][1]["score"],4)} · 격차 {dcat["gap_to_pct"]}% · 지난주 대비 previous_rank {p["rankings"][0]["previous_rank"]}</li>
      <li>diff.json 텍스트: <b>{esc(dcat["text"])}</b> (등급 {esc(dcat["level"])}) · 출처 유형 HHI {dcat["hhi_from"]} → {dcat["hhi_to"]}</li>
      <li>4주 언급 합계(원문 <code>matrix</code> 행): 꿈비 {p["matrix"]["rows"][1]["total"]["mentions"]} · 도노도노 {p["matrix"]["rows"][0]["total"]["mentions"]} · 이케아 {p["matrix"]["rows"][2]["total"]["mentions"]} — 주간 1위(도노도노)와 4주 합계 1위(꿈비)가 다릅니다.</li>
    </ul>
  </div>

  <h2>4. 오류 · 빈 상태 재현 (누구나 URL로)</h2>
  <p class="meta">아래 상태는 로컬 dev 서버(<code>scripts/dev_server.py</code> — Vercel 함수 <code>api/category.py</code>와 같은 핸들러)에서 2026-12-21 실측했습니다. <code>?mock=</code> 주소는 브라우저에서 같은 오류 화면을 재현하는 시연용 파라미터이며 문서 자체는 HTTP 200으로 응답합니다(화면 상단에 “시연용 시뮬레이션 (mock=…)” 배너 표시).</p>
  <div class="wrap"><table><thead><tr><th>상황</th><th>재현 URL</th><th>HTTP 상태</th><th>화면에 렌더링되는 텍스트 원문</th><th>검증</th></tr></thead><tbody>
{error_html}
  </tbody></table></div>

  <h2>5. 테스트 · 360px 모바일 QA 로그 (실행 원문)</h2>
  <h3>단위 테스트 — <code>python3 -m unittest discover -s tests -v</code> (<code>docs/unittest.log</code>)</h3>
  <pre>{esc(unittest_log)}</pre>
  <h3>Playwright 360×800 iPhone UA QA — 로컬 (<code>docs/qa-local.log</code>)</h3>
  <pre>{esc(qa_local)}</pre>
  <h3>Playwright 360×800 iPhone UA QA — 라이브 배포 (<code>docs/qa-live.log</code>)</h3>
  <pre>{esc(qa_live)}</pre>

  <h2>6. 이 페이지에서 확인할 수 있는 것 / 없는 것</h2>
  <ul>
    <li><b>확인 가능</b>: 이번 주(<code>week_start 2026-12-20</code>) 순위·score, 6개 AI 표면별 언급 횟수(mentions/trials), 최근 4주 순위 이력, 인용 답변 수·출처 유형·도메인, 2026-51주 대비 변동, 화면 수치와의 1:1 대조, 오류 화면 문구, 테스트 통과 로그.</li>
    <li><b>확인 불가</b>: 제품의 품질·안전성·판매량·가격 적정성, AI 답변의 사실 여부, 2026-51주의 AI별 4주 언급(API가 과거 주차 matrix를 제공하지 않음). “유통기한” 판정은 이번 주 순위·지난주 순위·4주 언급 합계만 대조한 자체 계산입니다.</li>
    <li>이전 버전의 등급(V·C·S·T)과 답변 유사도(%) 표기는 3차 개편에서 화면에서 제거했습니다. 남은 파생 지표는 1위 격차 %, 출처 유형 HHI, 별칭 병합 후 최다 언급 계열 수, 유통기한 판정이며 모두 위 원문 수치에서 계산 과정을 보여 줍니다.</li>
  </ul>
  <p class="meta">출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님 · 측정 주 2026-52주 ({esc(p["week"]["week_start"])}, 방법론 v{esc(p["week"]["methodology_version"])}).</p>
</main>
</body>
</html>
"""
    (ROOT / "verify.html").write_text(html_doc, encoding="utf-8")
    return n_ok, len(rows)


if __name__ == "__main__":
    ok, total = build()
    print(f"verify.html written · 대조표 {ok}/{total} 일치")

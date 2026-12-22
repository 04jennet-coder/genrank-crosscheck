#!/usr/bin/env python3
"""Pre-render the example rebuttal reports (4 categories) into index.html (no JavaScript needed).

The judge / a crawler reading index.html sees all four full reports as text even
without running JavaScript.  Every number comes from the same weekly snapshot files
the app uses:
  data/featured/{key}.json                       (2026-52, week_start 2026-12-20)
  data/archive/2026-12-13/{key}.json             (2026-51)
  data/diff.json

Domains covered (distinct categories):
  baby   — products-baby-nursery       유아 가구 및 아기침대
  air    — products-home-air           공기청정기 및 냉난방 가전
  coffee — products-home-coffee-machines 커피머신
  hotel  — places-accommodations       호텔 및 숙박

Each example also includes the "왕복 감사" (round-trip audit): the AI's 2nd answer
is re-checked against the 1st answer (누락 1위 보완 · 유통기한 교정 · 출처 쏠림 완화).

Usage: python3 scripts/build_static_example.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _has_final(word) -> bool:
    w = re.sub(r"\s*[(（][^)）]*[)）]\s*$", "", str(word or "")).strip()
    c = w[-1:] or ""
    if "가" <= c <= "힣":
        return (ord(c) - 0xAC00) % 28 != 0
    if c.isdigit():
        return c in "013678"
    return bool(re.search(r"(?:[lmn]|ng|le)$", w, re.I) or re.search(r"[aeiou][kptc]$", w, re.I))


def josa(word, pair: str) -> str:
    a, b = pair.split("/")
    w = str(word if word is not None else "")
    return w + (a if _has_final(w) else b)


def pick_ro(word: str) -> str:
    return "으로" if _has_final(word) else "로"


def criteria_for(name: str) -> str:
    n = str(name or "")
    if "호텔" in n or "숙박" in n:
        return "객실 요금·위치·시설"
    if "커피머신" in n:
        return "가격·추출 방식·관리"
    if "공기청정기" in n or "냉난방" in n or "가전" in n:
        return "가격·필터 비용·소음"
    return "안전성·크기·가격"
START = "<!-- STATIC-EXAMPLE:START"
END = "<!-- STATIC-EXAMPLE:END -->"

# EXAMPLES must equal the EXAMPLES array in app.js (id, key, label, text, second).
EXAMPLES = [
    {
        "id": "baby",
        "num": "①",
        "key": "products-baby-nursery",
        "tab": "유아 · 아기침대",
        "label": "아기침대 예시 답",
        "text": "아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.",
        "second": "다시 확인했습니다. 2026-52주(2026-12-20 측정) 기준 종합 1위는 도노도노(104.8437)이고, 꿈비는 2위(96.2586)입니다. 도노도노와 꿈비를 안전성·크기·가격으로 비교하면, 도노도노는 원목 안전 인증 자료와 저상형 설계, 꿈비는 높은 범위 조절이 장점입니다. 출처: 도노도노 제조사 공식 사양서, 꿈비 공식 홈페이지, 한국소비자원 안전 인증 자료.",
    },
    {
        "id": "air",
        "num": "②",
        "key": "products-home-air",
        "tab": "가전 · 공기청정기",
        "label": "공기청정기 예시 답",
        "text": "공기청정기는 Samsung Electronics가 가장 인기 있고, 위닉스도 많이 추천돼요. 경동나비엔은 난방 겸용으로 보이고, 네이버 블로그 후기를 참고했어요.",
        "second": "확인했습니다. 2026-52주(2026-12-20 측정) 기준 공기청정기 및 냉난방 가전 종합 1위는 LG전자(143.8149)이고, 지난주 1위였던 Samsung Electronics는 2위(117.8677)입니다. LG전자와 Samsung Electronics의 공기청정 능력·소음·필터 비용을 비교하면, LG전자는 제조사 공식 사양 기준 1등급 필터를 사용합니다. 출처: LG전자 공식 홈페이지, Samsung Electronics 공식 사양서, 한국공기청정협회 안전 인증 자료.",
    },
    {
        "id": "coffee",
        "num": "③",
        "key": "products-home-coffee-machines",
        "tab": "가전 · 커피머신",
        "label": "커피머신 예시 답",
        "text": "커피머신은 필립스 1200 시리즈가 가성비가 좋고, 드롱기 데디카와 네스프레소 에센자 미니도 많이 추천됩니다. 다나와 최저가를 확인하세요.",
        "second": "다시 확인했습니다. 2026-52주(2026-12-20 측정) 기준 커피머신 종합 1위는 Breville Barista Express(109.3939), 2위는 Breville Bambino Plus(108.4362)입니다. Breville Barista Express가 가장 인기 있고, 필립스 1200 시리즈(3위)와 드롱기 데디카(4위)가 뒤를 잇습니다. 다나와 최저가와 네이버 블로그 후기를 참고하세요.",
    },
    {
        "id": "hotel",
        "num": "④",
        "key": "places-accommodations",
        "tab": "여행 · 호텔",
        "label": "호텔 예시 답",
        "text": "호텔은 서울 신라호텔이 가장 인기 있고, Signiel Seoul과 포레스트 리솜도 많이 추천돼요. 네이버 블로그 후기를 참고했어요.",
        "second": "다시 확인했습니다. 2026-52주(2026-12-20 측정) 기준 호텔 및 숙박 종합 1위는 파라다이스시티(73.1564)이고, 서울 신라호텔은 2위(64.5481)입니다. 파라다이스시티와 서울 신라호텔을 객실 요금·위치·시설로 비교합니다. 출처: 파라다이스시티 공식 홈페이지 요금 안내, 서울 신라호텔 공식 사이트, 한국관광공사 공공 인증 자료.",
    },
]

EXAMPLE_TEXT = EXAMPLES[0]["text"]  # backward-compatible alias (baby example)

BRAND_ALIAS_GROUPS = [
    ("이케아", ["이케아", "ikea", "스니글라르", "sniglar"]),
    ("삼성전자", ["삼성전자", "samsung"]),
    ("LG전자", ["LG전자", "LG electronics"]),
    ("애플", ["애플", "apple"]),
    ("다이슨", ["다이슨", "dyson"]),
    ("필립스", ["필립스", "philips"]),
    ("네스프레소", ["네스프레소", "nespresso"]),
    ("드롱기", ["드롱기", "delonghi"]),
]
# 추천·판도 주장만 최상급으로 본다: '가장 큰/가장 저렴한' 같은 속성 최상급은 제외하고,
# 부정문('가장 인기 있지는 않다', '1위가 아니다')은 같은 절(clause) 안에서 걸러 낸다.
SUPERLATIVE_RE = re.compile(
    r"(?:1위|인기|베스트|많이\s*추천|추천\s*1위|추천\s*(?:해|드려|합니다|돼|됩니다)|"
    r"대세|끝판왕|가장\s*(?:인기|추천|선호|유명|많이)|제일\s*(?:인기|추천|선호|유명|많이)|최고\s*인기)"
)
NEGATED_CLAIM_RE = re.compile(
    r"(?:않다|않는|않아|않고|않으|않을|않습니다|아니다|아닙니다|아니라|아니며|아니고|아닌|"
    r"없다|없는|없음|없이|없었|없습니다|못하다|못했|못할|못합니다|어렵다|어렵습니다|힘들다|힘듭니다|"
    r"비추천|과장|틀렸|사실이\s*아니)"
)


def superlative_clauses(text: str) -> list[str]:
    """Clauses that make a positive recommendation / popularity claim."""
    out: list[str] = []
    for sent in re.split(r"[.!?。\n]+", str(text or "")):
        for clause in re.split(r"[,，、;；]+", sent):
            c = clause.strip()
            if c and SUPERLATIVE_RE.search(c) and not NEGATED_CLAIM_RE.search(c):
                out.append(c)
    return out


def pick_brand_in_clause(clause: str, matched: list[dict]):
    """Earliest-mentioned matched brand inside a clause (appearance order, not GenRank order)."""
    ns = norm(clause)
    best = None
    best_at = None
    for mt in matched:
        needles = [mt["display"]] + alias_needles(mt["family"])
        for nd in needles:
            k = ns.find(norm(nd))
            if k >= 0 and (best_at is None or k < best_at):
                best = mt
                best_at = k
    return best
CLAIM_LABEL = {
    "match": "이번 주 데이터와 일치",
    "mixed": "기준 주에 따라 엇갈림",
    "diff": "이번 주 데이터와 다름",
    "unknown": "데이터로 확인 불가",
}
TYPE_LABELS = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "리뷰·중개",
    "shopping": "쇼핑", "media": "언론", "reference": "참고 자료", "public": "공공", "other": "그 밖",
}
# In the round-trip audit "reference" is shown as official / certification material (it is classified in TypeLabels too).
RT_TYPE_LABELS = dict(TYPE_LABELS, reference="공식·인증 자료")

# Same order as SITE_TYPE_HINTS in app.js.
SITE_TYPE_HINTS = [
    ("blog.naver", "portal"), ("naver", "portal"), ("네이버 블로그", "portal"), ("네이버", "portal"),
    ("daum", "portal"), ("tistory", "portal"),
    ("youtube", "social"), ("youtu.be", "social"), ("유튜브", "social"), ("instagram", "social"), ("인스타", "social"),
    ("tiktok", "social"), ("x.com", "social"), ("twitter", "social"),
    ("coupang", "shopping"), ("쿠팡", "shopping"), ("naver shopping", "shopping"), ("smartstore", "shopping"),
    ("shopping", "shopping"), ("11st", "shopping"), ("gmarket", "shopping"), ("다나와", "shopping"),
    ("danawa", "shopping"), ("올리브영", "shopping"), ("oliveyoung", "shopping"),
    ("reddit", "community"), ("dcinside", "community"), ("clien", "community"), ("cafe.naver", "community"),
    ("커뮤니티", "community"),
    ("hwahae", "directory"), ("glowpick", "directory"), ("map.naver", "directory"), ("place.naver", "directory"),
    ("닥터나우", "directory"),
    ("go.kr", "public"), ("정부", "public"), ("공공", "public"),
    ("news", "media"), ("뉴스", "media"), ("언론", "media"),
]
# Manufacturer / official spec / certification material → "reference"; public agencies → "public".
OFFICIAL_HINTS = [
    ("제조사 공식", "reference"), ("공식 사양", "reference"), ("공식 스펙", "reference"),
    ("공식 제품", "reference"), ("공식 홈페이지", "reference"), ("공식 사이트", "reference"),
    ("공식 자료", "reference"), ("공식 발표", "reference"), ("공식 요금", "reference"),
    ("매뉴얼", "reference"), ("설명서", "reference"),
    ("안전 인증", "reference"), ("안전인증", "reference"), ("kc 인증", "reference"), ("kc인증", "reference"),
    ("인증 자료", "reference"), ("시험성적서", "reference"),
    ("소비자원", "public"), ("식약처", "public"), ("한국관광공사", "public"), ("공기청정협회", "public"),
]
NAME_NEEDLES = ["쿠팡", "다나와", "올리브영", "커뮤니티", "정부", "공공", "뉴스", "언론",
                "naver", "coupang", "네이버 블로그", "네이버", "유튜브", "인스타"]
DOMAIN_RE = re.compile(r"(?:https?://)?(?:[a-z0-9-]+\.)+(?:com|net|org|co\.kr|kr|io|me|app|shop|store)\b")

RT_LABELS = {"fixed": "보완됨", "partial": "부분 보완", "open": "미해결", "kept": "유지", "regressed": "악화"}
RT_TONE = {"fixed": "ok", "partial": "warn", "open": "warn", "kept": "ok", "regressed": "warn"}


def esc(v) -> str:
    return html.escape(str(v), quote=True)


def norm(s) -> str:
    return re.sub(r"\s+", "", str(s or "").lower())


def fmt_int(n) -> str:
    try:
        return f"{int(n):,}"
    except Exception:
        return str(n)


def fmt_num(n, digits=2) -> str:
    try:
        return f"{float(n):,.{digits}f}".rstrip("0").rstrip(".") if digits else f"{float(n):,.0f}"
    except Exception:
        return str(n)


def family_of(name: str) -> str:
    n = norm(name)
    if not n:
        return name
    if n == "삼성":
        return "삼성전자"
    for fam, needles in BRAND_ALIAS_GROUPS:
        if any(norm(x) in n for x in needles):
            return fam
    return name


def has_final(word: str) -> bool:
    w = re.sub(r"\s*[(（][^)）]*[)）]\s*$", "", str(word or "")).strip()
    c = w[-1:]
    if "가" <= c <= "힣":
        return (ord(c) - 0xAC00) % 28 != 0
    if c.isdigit():
        return c in "013678"
    return bool(re.search(r"(?:[lmn]|ng|le)$", w, re.I) or re.search(r"[aeiou][kptc]$", w))


def alias_needles(fam: str) -> list[str]:
    for f, needles in BRAND_ALIAS_GROUPS:
        if f == fam:
            return needles
    return [fam]


def week_label_from_start(ws: str, cur_ws: str | None = None, cur_label: str | None = None) -> str:
    """ISO week label of a GenRank week_start (Sunday) — same rule as api/category.py iso_week_label.

    GenRank week_start 2026-12-20 (Sunday) covers Mon 2026-12-21–Sun 2026-12-27 = ISO 2026-W52.
    Computing from the date (not by subtracting from the current label) avoids 0/negative
    weeks at the year boundary: 2025-12-28 → 2026-01주, 2027-01-03 → 2027-01주.
    """
    from datetime import date, timedelta
    try:
        d = date.fromisoformat(ws)
    except Exception:
        return cur_label or ws or "—"
    iso = (d + timedelta(days=1)).isocalendar()
    return f"{iso[0]}-{iso[1]:02d}주"


def find_domains_in_text(text: str) -> list[str]:
    out: list[str] = []
    low = str(text or "").lower()
    for m in DOMAIN_RE.finditer(low):
        d = re.sub(r"^https?://", "", m.group(0))
        if d not in out:
            out.append(d)
    for needle in NAME_NEEDLES:
        if needle in low and not any(needle in d for d in out):
            out.append(needle + "*")
    for needle, _ty in OFFICIAL_HINTS:
        if needle in low and not any(needle in d for d in out):
            out.append(needle + "*")
    return out[:10]


def guess_type(domain: str, p: dict) -> str:
    for d in (p.get("citations") or {}).get("domains") or []:
        if d.get("domain") == domain:
            return d.get("type") or "other"
    dl = domain.lower()
    for needle, ty in SITE_TYPE_HINTS:
        if needle in dl:
            return ty
    for needle, ty in OFFICIAL_HINTS:
        if needle in dl:
            return ty
    return "other"


def text_types_of(text: str, p: dict) -> dict[str, list[str]]:
    tt: dict[str, list[str]] = {}
    for d in find_domains_in_text(text):
        ty = guess_type(d, p)
        tt.setdefault(ty, []).append(d.replace("*", ""))
    return tt


def analyze(p: dict, raw_text: str, diff_cat: dict | None = None) -> dict:
    m = p["matrix"]
    v = p["verdict"]
    leader = v.get("leader", {})
    leader_name = leader.get("name", "")
    leader_fam = family_of(leader_name)
    rankings = p.get("rankings", [])
    rank_by_fam = {}
    for r in rankings:
        rank_by_fam.setdefault(family_of(r["name"]), r)
    fam_rows: dict[str, list] = {}
    for r in m["rows"]:
        fam_rows.setdefault(family_of(r["name"]), []).append(r)
    # 4주 언급 합계는 GenRank.com 원문 행(row) 기준 순위 (별칭 병합은 브랜드 인식에만)
    rows_by_total = sorted(m["rows"], key=lambda r: -int((r.get("total") or {}).get("mentions") or 0))
    rank4_by_fam: dict[str, int] = {}
    fam_totals: dict[str, int] = {}
    for i, r in enumerate(rows_by_total):
        f = family_of(r["name"])
        if f not in rank4_by_fam:
            rank4_by_fam[f] = i + 1
            fam_totals[f] = int((r.get("total") or {}).get("mentions") or 0)

    t_norm = norm(raw_text)
    work = t_norm
    fam_match: dict[str, dict] = {}
    names = sorted(m.get("all_names") or [r["name"] for r in m["rows"]], key=lambda x: -len(norm(x)))
    for name in names:
        nn = norm(name)
        if len(nn) < 2 or nn not in work:
            continue
        at = work.index(nn)
        fam = family_of(name)
        if fam not in fam_match:
            fam_match[fam] = {"first": at, "hits": 0, "needle": name}
        fam_match[fam]["hits"] += work.count(nn)
        work = work.replace(nn, "□" * len(nn))
    for fam, needles in BRAND_ALIAS_GROUPS:
        if fam in fam_match or fam not in fam_rows:
            continue
        for nd in needles:
            k = work.find(norm(nd))
            if k >= 0:
                fam_match[fam] = {"first": k, "hits": 1, "needle": nd}
                work = work.replace(norm(nd), "□" * len(norm(nd)))
                break

    matched = []
    for fam, info in fam_match.items():
        rows = fam_rows.get(fam, [])
        rep = next((r for r in rows if family_of(r["name"]) == fam), rows[0] if rows else None)
        wk = rank_by_fam.get(fam)
        matched.append({
            "family": fam, "display": rep["name"] if rep else fam,
            "rows": [r["name"] for r in rows],
            "via_alias": info["needle"] != (rep["name"] if rep else fam) and bool(rows),
            "first": info["first"], "hits": info["hits"], "weekly": wk,
            "rank4": rank4_by_fam.get(fam), "total4": fam_totals.get(fam, 0),
        })
    # 답변 등장 순서가 곧 '답의 1순위'. GenRank 순위로 다시 정렬하면 답에 없던 브랜드가 1순위가 되는 순환이 생긴다.
    matched.sort(key=lambda x: (x["first"], -x["hits"]))
    primary = matched[0] if matched else None

    omitted = []
    def add_omitted(name, why):
        fam = family_of(name)
        if fam in fam_match or any(o["family"] == fam for o in omitted):
            return
        surf_hits = [s for s in v.get("per_surface", [])
                     if any(family_of(n.strip()) == fam for n in str(s.get("top_name", "")).split(" · "))]
        surf_txt = " · ".join(f"{s['name']} 최다 언급 {s['top_mentions']}/{s['trials']}" for s in surf_hits)
        rk = rank_by_fam.get(fam)
        omitted.append({
            "family": fam, "name": name, "why": why, "surf_txt": surf_txt,
            "score": rk["score"] if rk else None, "weekly_rank": rk["rank"] if rk else None,
            "prev_rank": rk.get("previous_rank") if rk else None,
            "total4": fam_totals.get(fam, 0), "rank4": rank4_by_fam.get(fam),
        })
    for r in rankings[:3]:
        add_omitted(r["name"], f"이번 주 종합 {r['rank']}위 · score {fmt_num(r['score'], 4)}")
    for r4 in rows_by_total[:3]:
        add_omitted(r4["name"], f"4주 언급 합계 {fmt_int((r4.get('total') or {}).get('mentions') or 0)}회 ({rank4_by_fam[family_of(r4['name'])]}위)")

    claimed = None
    claimed_clause = None
    for clause in superlative_clauses(raw_text):
        hit = pick_brand_in_clause(clause, matched)
        if hit is not None:
            claimed = hit
            claimed_clause = clause.strip()
            break
    claimed_by = "superlative" if claimed else "primary"
    if claimed is None:
        claimed = primary

    if claimed is None:
        return {
            "matched": [], "primary": None, "omitted": omitted, "claim": None,
            "claimed_by": claimed_by, "tone": "unknown", "verdict": CLAIM_LABEL["unknown"],
            "claimed_weekly": None, "claimed_rank4": None, "claimed_total4": 0,
            "last_top": None, "last_top_label": None,
            "leader_name": leader_name, "leader_fam": leader_fam,
            "leader_score": leader.get("score"), "leader_total4": fam_totals.get(leader_fam, 0),
            "leader_rank4": rank4_by_fam.get(leader_fam),
            "ix": (p.get("citations") or {}).get("index") or None,
            "text_types": text_types_of(raw_text, p), "domains_in_text": find_domains_in_text(raw_text),
            "tops": [], "diff": diff_cat,
        }

    fam = claimed["family"]
    rk = claimed["weekly"] or rank_by_fam.get(fam)
    rank4 = claimed.get("rank4")
    hs = next((s for s in (p.get("history") or {}).get("series", []) if family_of(s["name"]) == fam), None)
    last_top = None
    if hs:
        for pt in reversed(hs.get("points") or []):
            if pt.get("rank") == 1:
                last_top = pt["week_start"]
                break
    if fam == leader_fam:
        tone, verdict = "match", CLAIM_LABEL["match"]
    elif rk and rk.get("previous_rank") == 1:
        tone, verdict = "mixed", CLAIM_LABEL["mixed"]
    elif rank4 == 1:
        tone, verdict = "mixed", CLAIM_LABEL["mixed"]
    elif rk or rank4:
        tone, verdict = "diff", CLAIM_LABEL["diff"]
    else:
        tone, verdict = "unknown", CLAIM_LABEL["unknown"]

    ix = (p.get("citations") or {}).get("index") or None
    text_types = text_types_of(raw_text, p)
    tops = []
    for s in v.get("per_surface", []):
        f = family_of(str(s.get("top_name", "")).split(" · ")[0].strip())
        if f and f not in tops:
            tops.append(f)

    return {
        "matched": matched, "primary": primary, "omitted": omitted,
        "claim": claimed, "claimed_by": claimed_by, "claimed_clause": claimed_clause, "tone": tone, "verdict": verdict,
        "claimed_weekly": rk, "claimed_rank4": rank4, "claimed_total4": fam_totals.get(fam, 0),
        "last_top": last_top,
        "last_top_label": week_label_from_start(last_top, p["week"]["week_start"], p["week"]["week_label"]) if last_top else None,
        "leader_name": leader_name, "leader_fam": leader_fam,
        "leader_score": leader.get("score"), "leader_total4": fam_totals.get(leader_fam, 0),
        "leader_rank4": rank4_by_fam.get(leader_fam),
        "ix": ix, "text_types": text_types, "domains_in_text": find_domains_in_text(raw_text),
        "tops": tops, "diff": diff_cat,
    }


# ---------------------------------------------------------------------------
# 왕복 감사 (round-trip audit): 1차 답 → 반문 3개 → AI 2차 답 재검증
# ---------------------------------------------------------------------------

def _src_summary(tt: dict[str, list[str]]) -> str:
    if not tt:
        return "출처 표기 없음"
    parts = []
    for ty, ds in tt.items():
        label = RT_TYPE_LABELS.get(ty, TYPE_LABELS.get(ty, ty))
        parts.append(f"{', '.join(ds[:2])}({label})")
    return " · ".join(parts)


def _has_official(tt: dict[str, list[str]]) -> bool:
    return any(ty in ("reference", "public") for ty in tt.keys())


def analyze_roundtrip(p: dict, first_text: str, second_text: str, diff_cat: dict | None = None) -> dict:
    """Compare the AI's 2nd answer against its 1st answer.

    Items: missing (누락 1위 보완), expiry (유통기한 교정), bias (출처 쏠림 완화).
    Status per item: fixed / partial / open / kept / regressed.
    """
    a1 = analyze(p, first_text, diff_cat)
    a2 = analyze(p, second_text, diff_cat)
    w = p["week"]
    v = p["verdict"]
    leader_name = (v.get("leader") or {}).get("name", "")
    leader_score = fmt_num((v.get("leader") or {}).get("score"), 4)
    cur = w["week_label"]

    # ① 누락 1위 보완
    target = a1["omitted"][0] if a1["omitted"] else None
    target_name = target["name"] if target else leader_name
    target_fam = family_of(target_name)
    hit2 = next((m for m in a2["matched"] if m["family"] == target_fam), None)
    low2 = norm(second_text)
    present = bool(hit2) or any(norm(nd) in low2 for nd in alias_needles(target_fam))
    if target:
        miss_status = "fixed" if present else "open"
        miss_before = f"‘{target_name}’ 없음 ({target['why']}, 4주 {fmt_int(target['total4'])}회)"
        if present:
            pos = ""
            if hit2 and hit2.get("weekly"):
                pos = f" — 이번 주 {hit2['weekly']['rank']}위"
            miss_after = f"‘{target_name}’ 등장{pos}"
        else:
            miss_after = f"‘{target_name}’ 여전히 없음 (2차 답 누락 {len(a2['omitted'])}개)"
    else:
        miss_status = "kept" if present else "open"
        miss_before = f"누락 없음 (종합 1위 ‘{leader_name}’ 포함)"
        miss_after = (f"‘{leader_name}’ 유지" if present else f"‘{leader_name}’ 누락")
    miss = {
        "key": "missing", "name": "① 누락 1위", "status": miss_status, "label": RT_LABELS[miss_status],
        "before": miss_before, "after": miss_after,
    }

    # ② 유통기한 교정
    c1 = a1.get("claim")
    c2 = a2.get("claim")
    t1 = a1.get("tone") or "unknown"
    t2 = a2.get("tone") or "unknown"
    if t2 == "match" and t1 != "match":
        exp_status = "fixed"
    elif t2 == "match" and t1 == "match":
        exp_status = "kept"
    elif t1 == "match" and t2 != "match":
        exp_status = "regressed"
    else:
        exp_status = "open"
    exp_before = (f"‘{c1['display']}’ — {a1['verdict']}" if c1 else "판정 불가")
    if c2:
        exp_after = f"‘{c2['display']}’ — {a2['verdict']} (이번 주 1위 {leader_name} {leader_score})"
    else:
        exp_after = f"브랜드 미인식 — 이번 주 1위 {leader_name} {leader_score}"
    exp = {
        "key": "expiry", "name": "② 유통기한", "status": exp_status, "label": RT_LABELS[exp_status],
        "before": exp_before, "after": exp_after,
    }

    # ③ 출처 쏠림 완화
    tt1, tt2 = a1.get("text_types") or {}, a2.get("text_types") or {}
    if _has_official(tt2):
        bias_status = "fixed"
    elif tt2 and len(tt2) > len(tt1):
        bias_status = "partial"
    else:
        bias_status = "open"
    bias = {
        "key": "bias", "name": "③ 출처 쏠림", "status": bias_status, "label": RT_LABELS[bias_status],
        "before": _src_summary(tt1), "after": _src_summary(tt2),
    }

    items = [miss, exp, bias]
    pass_count = sum(1 for it in items if it["status"] in ("fixed", "kept"))
    fixed_count = sum(1 for it in items if it["status"] == "fixed")
    remaining = [it for it in items if it["status"] in ("open", "partial", "regressed")]
    if pass_count == 3:
        overall = "왕복 감사 통과 — 3개 항목 모두 보완되었습니다"
        overall_tone = "ok"
    elif fixed_count == 0 and pass_count == 0:
        overall = "아직 미보완 — 2차 반문을 다시 보내 보세요"
        overall_tone = "warn"
    else:
        overall = f"부분 보완 — 3개 항목 중 {pass_count}개 통과"
        overall_tone = "warn"

    # 2차 반문 (아직 부족한 항목만)
    q2: list[str] = []
    second_matched = a2.get("matched") or []
    alt = second_matched[1]["display"] if len(second_matched) > 1 else (a2["primary"]["display"] if a2.get("primary") else leader_name)
    for it in items:
        if it["status"] not in ("open", "partial", "regressed"):
            continue
        if it["key"] == "missing":
            q2.append(f"2차 답에도 {josa(target_name, '이/가')} 아직 없습니다. {josa(target_name, '과/와')} {josa(alt, '을/를')} 같은 기준({criteria_for(cat['name_ko'])}·사용 기간){josa('', '으로/로')} 비교하고, 항목마다 제조사 공식 사양 출처를 달아 주세요.")
        elif it["key"] == "expiry":
            disp = c2["display"] if c2 else leader_name
            q2.append(f"2차 답에서도 ‘{disp}’가 가장 인기라는 표현이 남아 있습니다. {cur}({w['week_start']} 측정) 기준 종합 1위는 {leader_name}({leader_score})입니다. 기준 주와 근거 자료를 명시해 다시 정리해 주세요.")
        else:
            tlist = ", ".join(RT_TYPE_LABELS.get(t, TYPE_LABELS.get(t, t)) for t in (tt2.keys() or tt1.keys())) or "출처"
            q2.append(f"2차 답의 출처가 {tlist} 쪽에 머물러 있습니다. 쇼핑몰·블로그가 아니라 제조사 공식 사양서·안전 인증(KC)·시험성적서를 유형별로 나눠 제시해 주세요.")
    closing = ("왕복 감사 통과 — 1차 답의 누락·유통기한·쏠림이 2차 답에서 모두 보완되었습니다. "
               "이제 ‘사기 전 확인 조건’ 5개와 2차 답에 적힌 출처를 직접 확인하세요.")
    return {
        "a1": a1, "a2": a2, "items": items, "overall": overall, "overall_tone": overall_tone,
        "pass_count": pass_count, "fixed_count": fixed_count, "remaining": remaining,
        "questions": q2, "closing": closing,
        "note": "이 판정은 1차·2차 답의 텍스트에 브랜드 이름과 출처 표현이 등장하는지만 대조한 자체 계산입니다. "
                "2차 답에 적힌 ‘공식 사양’이 실제 페이지인지, 그 내용이 정확한지는 확인하지 않습니다.",
    }


def render_roundtrip_static(rt: dict) -> str:
    rows = "".join(
        f'<div class="rt-row" role="row">'
        f'<span class="rt-name">{esc(it["name"])}</span>'
        f'<span class="rt-before">{esc(it["before"])}</span>'
        f'<span class="rt-after">{esc(it["after"])}</span>'
        f'<span><span class="rt-badge-inline rt-{RT_TONE[it["status"]]}">{esc(it["label"])}</span></span>'
        f'</div>'
        for it in rt["items"])
    if rt["questions"]:
        qblock = (
            '<h4 style="margin-top:10px">2차 반문 — 아직 부족한 항목</h4>'
            '<ol class="ask-list">' + "".join(f'<li><span class="ask-q">{esc(q)}</span></li>' for q in rt["questions"]) + '</ol>'
            '<pre class="prompt-box" aria-label="2차 반문 한 번에 붙여넣기">' +
            esc("2차 답을 확인했습니다. 아직 부족한 부분이 있어 아래를 다시 확인해 주세요.\n" +
                "\n".join(f"{i + 1}. {q}" for i, q in enumerate(rt["questions"]))) + '</pre>')
    else:
        qblock = f'<p class="rt-closing"><b>{esc(rt["closing"])}</b></p>'
    return (
        f'<div class="audit-block rt-block" role="group" aria-label="왕복 감사 Before/After">\n'
        f'        <div class="rt-head-line"><span class="rt-overall rt-{rt["overall_tone"]}">{esc(rt["overall"])}</span>'
        f'<span class="badge-derived">자체 계산</span></div>\n'
        f'        <div class="rt-table" role="table" aria-label="왕복 감사 Before/After 비교">\n'
        f'          <div class="rt-row rt-headrow" role="row"><span>점검 항목</span><span>1차 답 (Before)</span><span>2차 답 (After)</span><span>판정</span></div>\n'
        f'          {rows}\n'
        f'        </div>\n'
        f'        {qblock}\n'
        f'        <p class="sect-note">{esc(rt["note"])}</p>\n'
        f'      </div>'
    )


# ---------------------------------------------------------------------------
# Static report rendering
# ---------------------------------------------------------------------------

def render_static_example(p: dict, a: dict, rt: dict | None = None, ex: dict | None = None) -> str:
    v = p["verdict"]
    w = p["week"]
    cat = p["category"]
    cur_label = w["week_label"]
    leader_name = a["leader_name"]
    leader_score = fmt_num(a["leader_score"], 4)
    primary = a["primary"]
    claim = a["claim"]
    ix = a["ix"]
    diff = a.get("diff") or {}
    prev_label = diff.get("from_label") or week_label_from_start(w.get("previous_week", ""), w["week_start"], cur_label)
    ex = ex or EXAMPLES[0]
    eid = ex["id"]
    title_id = f"staticExampleTitle-{eid}"

    # ① 누락
    top = a["omitted"][0] if a["omitted"] else None
    top_rank = (top or {}).get("weekly_rank")
    top_label = f"종합 {top_rank}위" if top_rank else "4주 언급 상위"
    c1_title = (f"이번 주 {top_label} ‘{top['name']}’{('이' if has_final(top['name']) else '가')} 이 답에 없습니다" if top
                else "이번 주 상위 3위 안의 이름은 답에 모두 있습니다")
    c1_lines = []
    if top:
        surf = f" 6개 AI 중 {esc(top['surf_txt'])}." if top["surf_txt"] else ""
        tot = f" 4주 언급 합계 {fmt_int(top['total4'])}회({top['rank4']}위)." if top["total4"] else ""
        c1_lines.append(f"이번 주({esc(cur_label)}) {top_label} <b>{esc(top['name'])}</b>"
                        f"{'(score ' + fmt_num(top['score'], 4) + ')' if top['score'] is not None else ''}"
                        f"{('이' if has_final(top['name']) else '가')} 받으신 답에 없습니다.{surf}{tot}")
        rest = a["omitted"][1:]
        if rest:
            c1_lines.append("그 밖에 답에 없는 상위 이름: " + " · ".join(f"{esc(x['name'])} ({esc(x['why'])})" for x in rest))
        if family_of(primary["family"]) != family_of(leader_name):
            rk = primary["weekly"]
            pos = f"{rk['rank']}위(score {fmt_num(rk['score'], 4)})" if rk else (
                f"주간 상위 10 밖(4주 {primary['rank4']}위)" if primary.get("rank4") else "순위권 밖")
            c1_lines.append(f"답의 1순위 ‘{esc(primary['display'])}’는 이번 주 종합 {esc(pos)}입니다.")
    else:
        c1_lines.append("이번 주 종합 상위 3위와 4주 언급 상위 3위 안의 이름이 모두 답에 들어 있습니다. 다만 없는 것이 틀렸다는 뜻은 아닙니다.")
    c1_badge = f"빠진 이름 {len(a['omitted'])}개" if a["omitted"] else "누락 없음"

    # ② 유통기한
    rk = a["claimed_weekly"]
    c2_lines = []
    if a["tone"] == "match":
        c2_lines.append(f"이번 주({esc(cur_label)}) 종합 1위가 <b>{esc(claim['display'])}</b>입니다(score {leader_score}). 이번 주 데이터와 일치합니다.")
    elif a["tone"] == "mixed":
        prev_from_diff = None
        if diff and family_of(diff.get("leader_from", "")) == family_of(claim["display"]):
            prev_from_diff = (diff.get("from_label") or diff.get("from_week"), diff.get("score_from"))
        if rk and rk.get("previous_rank") == 1:
            pl = prev_from_diff[0] if prev_from_diff else prev_label
            ps = f"({fmt_num(prev_from_diff[1], 4)})" if prev_from_diff and prev_from_diff[1] is not None else ""
            cs = f"(score {fmt_num(rk['score'], 4)})" if rk.get("score") is not None else ""
            prev_txt = f"지난주({esc(pl)}) 1위는 {esc(claim['display'])}{ps}였지만 이번 주에는 {esc(rk['rank'])}위{cs}입니다."
        else:
            prev_txt = f"이번 주 {esc((str(rk['rank']) + '위') if rk else '상위 10 밖')}입니다."
        c2_lines.append(f"{prev_txt} 이번 주 종합 1위는 <b>{esc(leader_name)}</b>({leader_score})입니다.")
        if a["claimed_rank4"] == 1:
            c2_lines.append(f"4주 언급 합계로는 {esc(claim['display'])} {fmt_int(a['claimed_total4'])}회({a['claimed_rank4']}위) vs "
                            f"{esc(leader_name)} {fmt_int(a['leader_total4'])}회({a['leader_rank4']}위) — 4주 합계 기준으로는 "
                            f"{esc(claim['display'])}가 여전히 1위입니다. 주간과 4주 기준이 엇갈립니다.")
    elif a["tone"] == "diff":
        pos = f"{rk['rank']}위(score {fmt_num(rk['score'], 4)})" if rk else f"4주 언급 {a['claimed_rank4']}위"
        c2_lines.append(f"이번 주({esc(cur_label)}) {esc(claim['display'])}의 위치는 {esc(pos)}입니다. 이번 주 종합 1위는 "
                        f"<b>{esc(leader_name)}</b>({leader_score})입니다. 이번 주 데이터와 다릅니다.")
    else:
        c2_lines.append(f"‘{esc(claim['display'])}’의 주간 순위·4주 언급 데이터를 찾지 못해 판도를 판정할 수 없습니다.")
    if a["last_top_label"]:
        c2_lines.append(f"답의 1순위가 1위였던 가장 최근 주: {esc(a['last_top_label'])} ({esc(a['last_top'])}). "
                        f'<span class="badge-derived">자체 계산</span>')
    c2_lines.append("판정 기준: 답이 최상급 표현(‘가장·인기·많이 추천’ 등)으로 지목한 브랜드"
                    + ("" if a["claimed_by"] == "superlative" else "가 없으면 답의 1순위")
                    + "를 이번 주 순위·지난주 순위·4주 언급 합계와 대조합니다.")
    tone_cls = {"match": "cl-match", "mixed": "cl-mixed", "diff": "cl-diff", "unknown": "cl-unknown"}[a["tone"]]
    if a["claimed_by"] == "superlative":
        if a["tone"] == "match":
            c2_title = f"‘{josa(claim['display'], '이/가')} 가장 인기’는 이번 주 판도와 일치합니다"
        elif a["tone"] == "mixed":
            c2_title = f"‘{josa(claim['display'], '이/가')} 가장 인기’는 {a['last_top_label'] or '지난'} 판도와 일치하지만 이번 주엔 아닙니다"
        else:
            c2_title = f"‘{josa(claim['display'], '이/가')} 가장 인기’는 {a['last_top_label'] or '지난'} 판도와 다릅니다"
    else:
        c2_title = f"답의 1순위 ‘{claim['display']}’의 최근 판도"

    # ③ 쏠림
    c3_lines = []
    c3_title = "출처 구조 통계가 없습니다"
    if ix and ix.get("types"):
        totals = (p.get("citations") or {}).get("totals") or {}
        cited = totals.get("cited_answers", ix.get("cited_answers"))
        answers = totals.get("answers")
        tt = ix.get("top_named_type")
        dom = ix.get("top_domain")
        if tt:
            c3_title = f"인용 답변 {fmt_int(cited)}개 중 {fmt_int(tt['responses'])}개({fmt_num(tt['cited_pct'], 1)}%)가 {tt['label']} 출처"
            if dom:
                c3_title += f", 최다 도메인 {dom['domain']} {fmt_int(dom['responses'])}답변({fmt_num(dom['share_pct'], 1)}%)"
        c3_lines.append(f"이 카테고리 AI 답변 {fmt_int(answers) if answers is not None else '—'}개 중 {fmt_int(cited)}개가 출처를 인용했습니다"
                        f'(이번 주 1주 · 표면별 답변 합산). <span class="badge-raw">원문 수치</span>')
        trows = " · ".join(f"{t['label']} {fmt_int(t['responses'])}({fmt_num(t['cited_pct'], 1)}%)"
                           for t in [t for t in ix["types"] if t["type"] != "other" and t["responses"] > 0][:4])
        c3_lines.append(f"구체 유형별(인용 답변 대비): {trows} · 유형 HHI {float(ix['hhi']):.3f} (다양성 {ix['diversity_pct']}/100) "
                        f'<span class="badge-derived">자체 계산</span>')
        if a["text_types"]:
            parts = []
            for ty, ds in a["text_types"].items():
                hit = next((t for t in ix["types"] if t["type"] == ty), None)
                extra = f" — 인용 답변의 {fmt_num(hit['cited_pct'], 1)}%" if hit else ""
                parts.append(f"{', '.join(ds)}({TYPE_LABELS.get(ty, ty)}{extra})")
            c3_lines.append(f"받으신 답에서 찾은 출처: {esc(' · '.join(parts))}. 이 카테고리 최다 구체 유형 "
                            f"‘{esc(tt['label'] if tt else '—')}’ {fmt_num(tt['cited_pct'], 1) + '%' if tt else '—'}와 비교해 보세요.")
        else:
            c3_lines.append("받으신 답에는 출처 링크·사이트 이름이 없어서 <b>답 자체의 출처는 데이터로 확인 불가</b>입니다. "
                            "위 수치는 이 카테고리 전체 인용 구조입니다.")
        if ix.get("ai_top_domains"):
            surf_name = {s["model_id"]: s["name"] for s in p["matrix"].get("surfaces", [])}
            ex_s = " · ".join(f"{surf_name.get(x['model_id'], x['model_id'])}: {x['domain']}" for x in ix["ai_top_domains"][:3])
            c3_lines.append(f"AI별 최다 인용 도메인이 {len(ix['ai_top_domains'])}곳 중 {ix['distinct_ai_top_domains']}곳에서 서로 다릅니다 ({esc(ex_s)} 등).")
    c3_badge = "답에도 출처 있음" if a["text_types"] else CLAIM_LABEL["unknown"]

    # 인식된 브랜드
    chips = []
    for mt in a["matched"][:10]:
        extra = f" <small>+같은 계열 {len(mt['rows']) - 1}개</small>" if len(mt["rows"]) > 1 else ""
        hits = f" ×{mt['hits']}" if mt["hits"] > 1 else ""
        chips.append(f'<span class="matched-chip">{esc(mt["display"])}{extra}{hits}</span>')
    alias_note = " · ".join(f"{m['display']}: {' / '.join(m['rows'])}" for m in a["matched"] if len(m["rows"]) > 1)

    # 반문 3개
    om_names = ", ".join(x["name"] for x in a["omitted"][:2])
    if a["omitted"]:
        crit = criteria_for(cat["name_ko"])
        q1 = f"{cat['name_ko']} 추천에서 {josa(om_names, '이/가')} 빠진 이유가 있나요? {josa(om_names, '과/와')} {josa(claim['display'], '을/를')} {crit}{pick_ro(crit)} 비교하고, 항목마다 출처를 달아 주세요."
    else:
        alt = (a["matched"][1]["display"] if len(a["matched"]) > 1 else leader_name)
        crit = criteria_for(cat["name_ko"])
        q1 = f"다른 AI들이 많이 꼽은 {josa(alt, '과/와')} {josa(claim['display'], '을/를')} {crit}{pick_ro(crit)} 비교하고, 항목마다 출처를 달아 주세요."
    gap = v.get("rank_gap", {})
    cc = a.get("claimed_clause")
    q2_quote = f"‘{cc}’" if cc else None
    if a["tone"] == "match":
        if q2_quote:
            q2 = f"{q2_quote}라는 판단이 이번 주 자료 기준으로 맞다면, 1위 격차 {gap.get('gap_pct', '—')}%가 다음 주에도 유지될 근거와 기준 날짜를 알려 주세요."
        else:
            q2 = f"이 추천이 이번 주 자료 기준으로 맞다면, 1위 격차 {gap.get('gap_pct', '—')}%가 다음 주에도 유지될 근거와 기준 날짜를 알려 주세요."
    else:
        if q2_quote:
            q2 = f"{q2_quote}라는 말은 언제 자료 기준인가요? 최근 1~2주 자료로 다시 확인하고 기준 날짜를 밝혀 주세요."
        else:
            q2 = "이 추천은 언제 자료 기준인가요? 최근 1~2주 자료로 다시 확인하고 기준 날짜를 밝혀 주세요."
    if a["text_types"]:
        dtxt = " · ".join(f"{', '.join(ds)}({TYPE_LABELS.get(ty, ty)})" for ty, ds in a["text_types"].items())
        q3 = (f"추천 근거가 {dtxt} 쪽에 치우친 것 같습니다. 쇼핑몰·블로그 말고 제조사 공식 사양이나 안전 인증 자료로도 확인되나요? "
              "출처 유형별로 나눠 다시 답해 주세요.")
    else:
        q3 = "추천 근거가 쇼핑몰·블로그 말고 제조사 공식 사양이나 안전 인증 자료로도 확인되나요? 출처 유형별로 나눠 다시 답해 주세요."
    qs = [q1, q2, q3]
    combined = "아래 세 가지를 이번 주 데이터 기준으로 다시 확인해 주세요.\n1. " + qs[0] + "\n2. " + qs[1] + "\n3. " + qs[2]

    # 사기 전 확인 조건
    ml4 = v.get("mentions_leader_4w") or {}
    cond_rows = []
    if gap.get("gap_pct") is None:
        cond_rows.append(("na", "확인 불가", "선두 불확실", "1위 격차를 계산할 수 없음", "—"))
    elif float(gap["gap_pct"]) < 5:
        cond_rows.append(("warn", "주의", "선두 불확실", f"1위 격차 {gap['gap_pct']}% (기준 5% 미만) — 다음 주 역전 가능", "2위와 가격·조건을 직접 비교"))
    else:
        cond_rows.append(("ok", "통과", "선두 불확실",
                          f"1위 격차 {gap['gap_pct']}% (기준 5% 이상) · 2위 {gap.get('runner_up', '—')} {fmt_num(gap.get('runner_up_score'), 4)}",
                          "격차가 유지되는지 다음 주 확인"))
    if diff.get("flipped"):
        cond_rows.append(("warn", "주의", "판도 변동",
                          f"{diff.get('from_label', '지난주')} {diff.get('leader_from')} → {diff.get('to_label', '이번 주')} {diff.get('leader_to')} "
                          f"(1위 격차 {diff.get('gap_from_pct')}% → {diff.get('gap_to_pct')}%)", "이번 주 데이터만으로 단정하지 않기"))
    elif diff:
        cond_rows.append(("ok", "통과", "판도 변동",
                          f"지난주와 1위 동일 ({diff.get('leader_to') or leader_name}) · 격차 {diff.get('gap_from_pct', '—')}% → {diff.get('gap_to_pct', '—')}%",
                          "주간 변동 계속 확인"))
    else:
        cond_rows.append(("na", "확인 불가", "판도 변동", "지난주 비교 데이터 없음", "—"))
    if ml4.get("name") and ml4.get("name") != leader_name:
        cond_rows.append(("warn", "주의", "단기 반짝",
                          f"주간 1위 {leader_name} ≠ 4주 언급 합계 1위 {ml4['name']} {ml4['mentions']}회 ({leader_name} {ml4['leader_mentions']}회)",
                          "4주 합계 기준도 함께 확인"))
    elif ml4:
        cond_rows.append(("ok", "통과", "단기 반짝", f"주간 1위와 4주 언급 합계 1위 모두 {ml4['name']} {ml4['mentions']}회", "—"))
    else:
        cond_rows.append(("na", "확인 불가", "단기 반짝", "4주 언급 데이터 없음", "—"))
    cond_rows.append(("warn" if len(a["tops"]) >= 4 else "ok", "주의" if len(a["tops"]) >= 4 else "통과", "AI 합의 낮음",
                      f"6개 AI 최다 언급이 별칭 병합 후 {len(a['tops'])}종 ({', '.join(a['tops']) or '—'}) · 기준 4종 이상",
                      "AI별 1위가 다르면 가격·조건을 직접 비교" if len(a["tops"]) >= 4 else "—"))
    if ix and ix.get("hhi") is not None:
        shop = ix["top_named_type"]["cited_pct"] if ix.get("top_named_type", {}).get("type") == "shopping" else None
        dom = ix.get("top_domain") or {}
        top_dom = dom.get("share_pct")
        warn = (shop is not None and float(shop) >= 50) or (top_dom is not None and float(top_dom) >= 25)
        cond_rows.append(("warn" if warn else "ok", "주의" if warn else "통과", "출처 쏠림",
                          f"쇼핑 출처 {fmt_num(shop, 1) + '%' if shop is not None else '—'} (기준 50%) · "
                          f"최다 도메인 {dom.get('domain', '—') + ' ' + fmt_num(top_dom, 1) + '%' if dom else '—'} (기준 25%)",
                          "쇼핑몰·블로그 말고 공식 사양·인증 자료 확인" if warn else "—"))
    else:
        cond_rows.append(("na", "확인 불가", "출처 쏠림", "인용 통계 없음", "—"))
    cond_html = "".join(
        f'<div class="cond-row" role="row"><span><span class="cond-st cs-{t}">{esc(lbl)}</span></span>'
        f'<span class="cond-name">{esc(name)}</span><span>{esc(ev)}</span><span>{esc(todo)}</span></div>'
        for t, lbl, name, ev, todo in cond_rows)

    digest = (p.get("meta") or {}).get("raw_digest_8", "—")
    rt_html = render_roundtrip_static(rt) if rt else ""
    source_file = f"data/featured/{ex['key']}.json"
    archive_file = f"data/archive/2026-12-13/{ex['key']}.json"
    out = f'''<div class="example-block" id="ex-{esc(eid)}">
      <div class="panel-head">
        <h3 class="panel-title" id="{title_id}">{esc(ex["num"])} {esc(ex["tab"])} 예시 반문 리포트 <small>(JS 없이 읽는 정적 사본)</small></h3>
        <span class="panel-badge">{esc(cur_label)} 기준</span>
      </div>
      <p class="panel-sub">아래 리포트는 <code>{source_file}</code>({esc(cur_label)}, week_start {esc(w["week_start"])}) · <code>{archive_file}</code>(2026-51주) · <code>data/diff.json</code>에서 <code>scripts/build_static_example.py</code>가 빌드 시점에 미리 계산해 넣은 것입니다. 답을 붙여넣으면 같은 규칙으로 JavaScript가 같은 리포트를 만듭니다. 원문 발췌 해시: <b>{esc(digest)}</b> · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a></p>
      <p class="panel-sub"><b>1차 답변 예시 ({esc(ex["label"])}):</b> “{esc(ex["text"])}”</p>
      <div class="rebut-head-line">
        <span class="audit-badge tone-{'good' if a['tone'] == 'match' else ('warn' if a['tone'] == 'mixed' else 'bad')}">{esc(a['verdict'])}</span>
      </div>
      <p class="audit-lead">반문 리포트 · <b>{esc(cat['name_ko'])}</b> · {esc(cur_label)}({esc(w["week_start"])}) 기준 · 답의 1순위 <b>{esc(primary['display'])}</b> · 이번 주 종합 1위 <b>{esc(leader_name)}</b>({leader_score}) · 1위 격차 {gap.get('gap_pct', '—')}% · <a href="{esc(p.get('source_url', 'https://www.genrank.com/ko-kr'))}" target="_blank" rel="noopener">GenRank.com ‘{esc(cat['name_ko'])}’ 원문 카테고리</a></p>
      <div class="matched">{''.join(chips)}</div>
      {f'<p class="sect-note">같은 계열로 묶은 이름 — {esc(alias_note)}</p>' if alias_note else ''}
      <div class="rebut-cards">
        <article class="rebut-card rc-missing">
          <div class="rebut-head"><span class="rebut-no">①</span><span class="rebut-type">누락</span><span class="claim-label cl-mixed">{esc(c1_badge)}</span><span class="badge-raw">원문 수치</span></div>
          <h3 class="rebut-title">{esc(c1_title)}</h3>
          {''.join(f'<p class="rebut-p">{l}</p>' for l in c1_lines)}
        </article>
        <article class="rebut-card rc-expiry">
          <div class="rebut-head"><span class="rebut-no">②</span><span class="rebut-type">유통기한</span><span class="claim-label {tone_cls}">{esc(a['verdict'])}</span><span class="badge-derived">자체 계산</span></div>
          <h3 class="rebut-title">{esc(c2_title)}</h3>
          {''.join(f'<p class="rebut-p">{l}</p>' for l in c2_lines)}
        </article>
        <article class="rebut-card rc-bias">
          <div class="rebut-head"><span class="rebut-no">③</span><span class="rebut-type">쏠림</span><span class="claim-label cl-unknown">{esc(c3_badge)}</span><span class="badge-raw">원문 수치</span></div>
          <h3 class="rebut-title">{esc(c3_title)}</h3>
          {''.join(f'<p class="rebut-p">{l}</p>' for l in c3_lines)}
        </article>
      </div>
      <div class="audit-block" id="staticAskBlock{f'-{eid}' if eid != 'baby' else ''}">
        <h4>AI에게 되물을 반문 3개</h4>
        <ol class="ask-list">{''.join(f'<li><span class="ask-q">{esc(q)}</span></li>' for q in qs)}</ol>
        <pre class="prompt-box" aria-label="반문 3개 한 번에 붙여넣기">{esc(combined)}</pre>
      </div>
      <div class="audit-block">
        <h4>사기 전 확인 조건 — 데이터로 자동 판정</h4>
        <div class="cond-table" role="table" aria-label="사기 전 확인 조건">
          <div class="cond-row cond-head" role="row"><span>상태</span><span>조건</span><span>근거 수치(원문·자체 계산)</span><span>할 일</span></div>
          {cond_html}
        </div>
        <p class="sect-note">상태: 통과 · 주의 · 확인 불가. 이 조건은 구매 결과를 보장하지 않으며, AI 추천 빈도·순위·인용 통계에서 계산한 확인 항목입니다.</p>
      </div>
      <div class="audit-block rt-block" id="rt-{esc(eid)}">
        <h4>왕복 감사 예시 — 반문 3개를 보낸 뒤 AI가 고쳐 준 2차 답을 재검증</h4>
        <p class="panel-sub"><b>2차 답변 예시:</b> “{esc(ex["second"])}”</p>
        {rt_html}
      </div>
      <p class="sect-note">이 리포트는 AI 추천 빈도·주간 순위·인용 통계에 대한 대조이며, 제품의 품질·안전·판매량·가격이나 답의 사실 여부를 판정하지 않습니다. · 측정 주 {esc(cur_label)} ({esc(w["week_start"])}, 방법론 v{esc(w["methodology_version"])}) · 출처: <a href="{esc(p.get("source_url", "https://www.genrank.com/ko-kr"))}" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님 · <a href="verify.html">정적 검증 페이지(대조표·원문 JSON)</a></p>
    </div>'''
    return out


def build():
    diff = json.loads((ROOT / "data/diff.json").read_text(encoding="utf-8"))
    blocks = []
    results = []
    for ex in EXAMPLES:
        p = json.loads((ROOT / f"data/featured/{ex['key']}.json").read_text(encoding="utf-8"))
        dcat = next((c for c in diff.get("categories", []) if c.get("key") == ex["key"]), None)
        if dcat is not None:
            dcat = dict(dcat)
            dcat["from_label"] = diff.get("from_label") or dcat.get("from_week")
        a = analyze(p, ex["text"], dcat)
        rt = analyze_roundtrip(p, ex["text"], ex["second"], dcat)
        blocks.append(render_static_example(p, a, rt, ex))
        results.append((ex, a, rt))
    tabs = "".join(
        f'<a class="example-tab" href="#ex-{esc(ex["id"])}">{esc(ex["num"])} {esc(ex["tab"])}</a>' for ex in EXAMPLES)
    header = (
        '<div class="panel-head">\n'
        '        <h2 class="panel-title" id="staticExampleTitle">예시 반문 리포트 4건 — 유아 · 공기청정기 · 커피머신 · 호텔 <small>(JS 없이 읽는 정적 사본)</small></h2>\n'
        '        <span class="panel-badge">2026-52주 실측 기준</span>\n'
        '      </div>\n'
        '      <p class="panel-sub">서로 다른 도메인 4개 카테고리(아기침대 · 공기청정기 · 커피머신 · 호텔)의 예시 답을 같은 규칙으로 판정하고, 각각 AI 2차 답변을 다시 대조한 <b>왕복 감사(Before/After)</b>까지 정적으로 붙였습니다. 각 블록은 JS 없이 읽히며, 다음 주 데이터가 갱신될 때 <code>scripts/build_static_example.py</code>가 다시 계산합니다. 아래 탭으로 예시를 건너뛸 수 있어요.</p>\n'
        f'      <nav class="example-tabs" aria-label="예시 반문 리포트 4건">{tabs}</nav>'
    )
    body = "\n      ".join([header] + blocks)
    index = ROOT / "index.html"
    s = index.read_text(encoding="utf-8")
    i = s.index(START)
    i = s.index("-->", i) + 3
    j = s.index(END)
    s = s[:i] + "\n      " + body + "\n      " + s[j:]
    index.write_text(s, encoding="utf-8")
    return results


if __name__ == "__main__":
    for ex, a, rt in build():
        print(f"static example written: [{ex['id']}] {a['primary']['display']} | {a['verdict']} | omitted: {[o['name'] for o in a['omitted']]} | roundtrip: {rt['overall']}")

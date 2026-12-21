#!/usr/bin/env python3
"""Build the weekly static snapshot under data/ from the GenRank.com API v2.

Usage (from the repository root):

    export GENRANK_API_KEY=...          # or put it in .env.local (gitignored)
    python3 scripts/build_snapshot.py   # full weekly build (~52 categories x 4 calls)

Output:
    data/index.json               all categories as a small search index
    data/meta.json                week, methodology, panel, featured list, lead changes
    data/featured/{key}.json      full payload (same shape as /api/category) for featured categories
    data/archive/{week}/{key}.json  week-pinned copy of the featured payloads (reproducible receipts)

The script reuses api/category.py's `build_payload()` so the static snapshot and
the serverless function return exactly the same structure.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

API_BASE = "https://www.genrank.com/api/v2"

# 52 categories people commonly research before a large purchase, plus a few
# popular everyday categories. Order matters: it is the order of the home chips.
FEATURED: list[str] = [
    # baby & kids
    "products-baby-nursery",
    "products-baby-strollers",
    "products-baby-safety",
    "products-baby-diapering",
    "products-baby-formula",
    "products-baby-toys",
    "products-baby-educational-toys",
    # home appliances & living
    "products-home-air",
    "products-home-vacuums",
    "products-home-mattresses",
    "products-home-appliances-major",
    "products-home-appliances-small",
    "products-home-coffee-machines",
    "products-home-water-purifiers",
    "products-home-bedding",
    "products-home-lighting",
    "products-home-cleaning",
    # electronics
    "products-electronics-computers",
    "products-electronics-phones",
    "products-electronics-audio",
    "products-electronics-wearables",
    "products-electronics-tvs",
    "products-electronics-peripherals",
    "products-electronics-speakers",
    "products-electronics-cameras",
    # fashion & beauty
    "products-fashion-shoes",
    "products-fashion-bags",
    "products-fashion-outerwear",
    "products-fashion-luggage",
    "products-fashion-watches",
    "products-beauty-fragrance",
    "products-beauty-haircare",
    "products-beauty-devices",
    # food
    "products-food-coffee",
    "products-food-snacks",
    "products-food-instant",
    # pets
    "products-pets-dog-food",
    "products-pets-cat-food",
    "products-pets-beds",
    # sports
    "products-sports-camping",
    "products-sports-golf",
    "products-sports-cycling",
    # services & media
    "software-entertainment-videostreaming",
    "places-accommodations",
    "services-logistics-courier",
    "places-dining",
    "services-health-dental",
    # more home / services
    "products-home-furniture",
    "products-home-cookware",
    "products-home-storage",
    "services-fitness-gyms",
    "services-beauty-spa",
]

HOME_CHIPS = [
    "products-baby-nursery",
    "products-baby-strollers",
    "products-electronics-computers",
    "products-home-air",
    "products-home-vacuums",
    "software-entertainment-videostreaming",
    "products-home-mattresses",
    "products-electronics-phones",
]


def load_local_env():
    """Read .env.local into os.environ without overwriting real env vars."""
    env_path = ROOT / ".env.local"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def load_category_module():
    spec = importlib.util.spec_from_file_location("genrank_category_api", ROOT / "api" / "category.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


class Api:
    def __init__(self, key: str, delay: float = 2.1):
        self.key = key
        self.delay = delay
        self.calls = 0
        self._last_call = 0.0
        self.last_meta: dict = {}

    def _pace(self):
        wait = self.delay - (time.time() - self._last_call)
        if wait > 0:
            time.sleep(wait)

    def get(self, path: str, params: dict, timeout: float = 30.0, retries: int = 3):
        qs = urllib.parse.urlencode(params)
        url = API_BASE + path + ("?" + qs if qs else "")
        for attempt in range(retries + 1):
            self._pace()
            req = urllib.request.Request(url, headers={
                "Authorization": "Bearer " + self.key,
                "Accept": "application/json",
                "User-Agent": "genrank-crosscheck-snapshot/1.0",
            })
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    body = resp.read()
                    headers = {k.lower(): v for k, v in resp.headers.items()}
                self._last_call = time.time()
                self.calls += 1
                self.last_meta = headers
                return json.loads(body.decode("utf-8"))
            except urllib.error.HTTPError as err:
                self._last_call = time.time()
                self.calls += 1
                headers = {k.lower(): v for k, v in (err.headers.items() if err.headers else [])}
                if err.code == 429 and attempt < retries:
                    retry_after = headers.get("retry-after")
                    wait = float(retry_after) if (retry_after and retry_after.isdigit()) else 20.0
                    print("  429 on %s — waiting %.0fs (Retry-After)" % (path, wait), flush=True)
                    self._last_call = time.time() + wait - self.delay
                    continue
                if err.code >= 500 and attempt < retries:
                    time.sleep(3 * (attempt + 1))
                    continue
                body = err.read().decode("utf-8", "replace")
                raise RuntimeError("GET %s -> %d %s" % (path, err.code, body[:200]))
            except Exception:
                if attempt < retries:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise


def fetch_category(api_mod, api: Api, key: str) -> dict:
    """Fetch the four routes for one category and build the shared payload."""
    rankings = api.get("/categories/%s/rankings" % key, {"language": "ko", "limit": "10"})
    matrix = history = citations = None
    partial = []
    for name, path, params in [
        ("matrix", "/categories/%s/matrix" % key, {"language": "ko", "limit": "50"}),
        ("history", "/categories/%s/history" % key, {"language": "ko", "weeks": "8", "top": "10"}),
        ("citations", "/categories/%s/citations" % key, {"language": "ko", "limit": "8", "urls": "2"}),
    ]:
        try:
            body = api.get(path, params)
        except RuntimeError as err:
            partial.append("%s:HTTP_ERROR" % name)
            print("  ! %s %s failed: %s" % (key, name, str(err)[:120]), flush=True)
            continue
        if name == "matrix":
            matrix = body
        elif name == "history":
            history = body
        else:
            citations = body
    payload = api_mod.build_payload(rankings, matrix, history, citations, source="snapshot", partial=partial)
    payload["meta"]["generated_at"] = datetime.now(timezone.utc).isoformat()
    return payload, rankings, history


def previous_leader_name(history: dict | None, prev_week: str | None) -> str | None:
    if not history or not prev_week:
        return None
    id_to_name = {e.get("id"): e.get("name") for e in history.get("entities") or []}
    for p in history.get("points") or []:
        if p.get("week_start") == prev_week and p.get("rank") == 1:
            return id_to_name.get(p.get("entity_id"))
    return None


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="", help="comma separated keys to rebuild (skip meta/index rewrite)")
    parser.add_argument("--meta-only", action="store_true", help="only rebuild data/meta.json and data/index.json from existing featured files")
    parser.add_argument("--no-meta", action="store_true", help="with --only: skip the meta.json rewrite (saves /models, /methodology, /runs calls)")
    parser.add_argument("--delay", type=float, default=2.1, help="seconds between API calls (default 2.1 => <30/min)")
    parser.add_argument("--skip-index", action="store_true")
    args = parser.parse_args()

    load_local_env()
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        sys.exit("GENRANK_API_KEY is not set (env or .env.local)")

    api_mod = load_category_module()
    api = Api(key, delay=args.delay)
    data_dir = ROOT / "data"

    only = [k.strip() for k in args.only.split(",") if k.strip()]

    categories = []
    if not (args.no_meta and args.skip_index):
        categories_resp = api.get("/categories", {"language": "ko", "limit": "1000"})
        categories = categories_resp.get("categories") or []
        by_key = {c["key"]: c for c in categories}
        missing = [k for k in FEATURED if k not in by_key]
        if missing:
            sys.exit("featured keys not found in /categories: %s" % ", ".join(missing))

    targets = [] if args.meta_only else (only or list(FEATURED))

    payloads: dict[str, dict] = {}
    prev_leaders: dict[str, str | None] = {}
    lead_changes = []

    # keep existing featured payloads when rebuilding a subset
    for k in FEATURED:
        p = data_dir / "featured" / ("%s.json" % k)
        if p.exists() and (k not in targets):
            try:
                payloads[k] = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                pass

    for i, k in enumerate(targets, 1):
        print("[%d/%d] %s" % (i, len(targets), k), flush=True)
        payload, rankings, history = fetch_category(api_mod, api, k)
        payloads[k] = payload
        write_json(data_dir / "featured" / ("%s.json" % k), payload)
        week_start = payload["week"].get("week_start") or "unknown"
        write_json(data_dir / "archive" / week_start / ("%s.json" % k), payload)

        # lead change bookkeeping
        leader = payload["verdict"].get("leader") or {}
        prev_week = payload["week"].get("previous_week")
        if leader.get("previous_rank") not in (None, 1):
            prev_leaders[k] = previous_leader_name(history, prev_week)
            lead_changes.append({
                "key": k,
                "name_ko": payload["category"].get("name_ko"),
                "leader": leader.get("name"),
                "previous_leader": prev_leaders[k],
                "label": payload["verdict"].get("label"),
            })

    # --- index.json ---------------------------------------------------------- #
    if not args.skip_index:
        featured_set = set(FEATURED)
        index_cats = []
        for c in categories:
            leaders = [l.get("name") for l in (c.get("leaders") or []) if l.get("name")]
            index_cats.append({
                "key": c.get("key"),
                "name_ko": c.get("name_ko"),
                "name_en": c.get("name_en"),
                "level": c.get("level"),
                "parent_key": c.get("parent_key"),
                "questions": c.get("questions"),
                "regional_questions": c.get("regional_questions"),
                "brands": c.get("brands"),
                "leaders": leaders[:3],
                "featured": c.get("key") in featured_set,
            })
        index_cats.sort(key=lambda c: (0 if c["featured"] else 1, c["level"] or 9, -(c["brands"] or 0)))
        write_json(data_dir / "index.json", {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source": "GenRank.com",
            "count": len(index_cats),
            "categories": index_cats,
        })

    # --- meta.json ----------------------------------------------------------- #
    if payloads and not args.no_meta:
        first = next(iter(payloads.values()))
        week_start = first["week"].get("week_start")
        week_label = first["week"].get("week_label")

        models_resp = api.get("/models", {"language": "ko"})
        meth_resp = api.get("/methodology", {"language": "ko"})
        runs_resp = api.get("/runs", {"language": "ko", "weeks": "4"})

        runs = [{
            "week_start": r.get("week_start"),
            "status": r.get("status"),
            "completed_at": r.get("completed_at"),
            "questions_total": r.get("questions_total"),
            "questions_completed": r.get("questions_completed"),
        } for r in (runs_resp.get("runs") or []) if r.get("scope") == "national" and r.get("language") in ("ko", None)]

        # rebuild lead_changes from all payloads (works also for partial rebuilds)
        lead_changes = []
        for k in FEATURED:
            p = payloads.get(k)
            if not p:
                continue
            leader = p.get("verdict", {}).get("leader") or {}
            if leader.get("previous_rank") not in (None, 1):
                prev_name = prev_leaders.get(k)
                if prev_name is None:
                    prev_week = (p.get("week") or {}).get("previous_week")
                    for s in ((p.get("history") or {}).get("series") or []):
                        for pt in (s.get("points") or []):
                            if pt.get("week_start") == prev_week and pt.get("rank") == 1:
                                prev_name = s.get("name")
                        if prev_name:
                            break
                lead_changes.append({
                    "key": k,
                    "name_ko": p["category"].get("name_ko"),
                    "leader": leader.get("name"),
                    "previous_leader": prev_name,
                    "label": p.get("verdict", {}).get("label"),
                })

        featured_entries = []
        for k in FEATURED:
            p = payloads.get(k)
            if not p:
                continue
            v = p.get("verdict") or {}
            featured_entries.append({
                "key": k,
                "name_ko": p["category"].get("name_ko"),
                "name_en": p["category"].get("name_en"),
                "leader": (v.get("leader") or {}).get("name"),
                "label": v.get("label"),
                "code": v.get("code"),
            })

        meta = {
            "schema": 1,
            "source": "GenRank.com",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "week_start": week_start,
            "week_label": week_label,
            "previous_week": first["week"].get("previous_week"),
            "methodology": {
                "current": meth_resp.get("current"),
                "next": meth_resp.get("next"),
            },
            "models": [{
                "model_id": m.get("model_id"),
                "name": m.get("name"),
                "provider": m.get("provider"),
                "weight": m.get("weight"),
                "collection": m.get("collection"),
            } for m in (models_resp.get("models") or [])],
            "retired_models": [m.get("name") for m in (models_resp.get("retired") or [])][:6],
            "runs": runs,
            "category_count": len(categories),
            "featured_count": len(featured_entries),
            "featured": featured_entries,
            "home_chips": [k for k in HOME_CHIPS if k in {e["key"] for e in featured_entries}],
            "lead_changes": lead_changes,
            "next_update_note": "GenRank.com 한국어 지수는 매주 일요일 00:00 KST에 새 측정 주가 시작됩니다. 이 스냅샷은 매주 월요일 오전에 갱신됩니다.",
        }
        write_json(data_dir / "meta.json", meta)

    print("done: %d categories, %d API calls this run" % (len(targets), api.calls))


if __name__ == "__main__":
    main()

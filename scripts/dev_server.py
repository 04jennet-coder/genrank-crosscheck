#!/usr/bin/env python3
"""Local development server: static files + /api/category without Vercel.

    python3 scripts/dev_server.py            # http://localhost:4321
    python3 scripts/dev_server.py --port 8080

Reads GENRANK_API_KEY from the environment or from .env.local (gitignored).
Uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_local_env():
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


def load_api_module():
    spec = importlib.util.spec_from_file_location("category_api", ROOT / "api" / "category.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


class DevHandler(SimpleHTTPRequestHandler):
    api_mod = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        # never log query strings (a key would never be in them, but keep logs clean)
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_json(self, status, body, headers):
        raw = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.rstrip("/") == "/api/category":
            qs = urllib.parse.parse_qs(parsed.query)
            key = (qs.get("key") or [""])[0].strip().lower()
            if not key or not self.api_mod.KEY_RE.match(key):
                self._send_json(400, self.api_mod.error_body("VALIDATION_ERROR", "key 파라미터가 없거나 형식이 올바르지 않아요", key),
                                {"Cache-Control": "no-store"})
                return
            status, body, headers = self.api_mod.resolve_category(key)
            self._send_json(status, body, headers)
            return
        if parsed.path in ("", "/"):
            self.path = "/index.html"
        else:
            # clean URLs like Vercel: /category/baby-crib → /category/baby-crib/index.html, /unsaid → /unsaid/index.html
            clean = parsed.path.rstrip("/")
            if clean and "." not in clean.rsplit("/", 1)[-1]:
                cand = ROOT / clean.lstrip("/") / "index.html"
                if cand.is_file():
                    self.path = clean + "/index.html"
        super().do_GET()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=4321)
    args = parser.parse_args()
    load_local_env()
    DevHandler.api_mod = load_api_module()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), DevHandler)
    print("Serving http://127.0.0.1:%d  (Ctrl+C to stop)" % args.port, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

"""The Kaggle key must never reach a host that a redirect names (2026-12-23). Local only: two servers on 127.0.0.1, a
dummy key, no network. Run: python3 -I tests/test_kaggle_redirect.py  (exit 0 = safe)."""
import threading, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer


def header_reaches_redirect_target():
    seen = {}

    class Second(BaseHTTPRequestHandler):
        def do_GET(self):
            seen["second"] = self.headers.get("Authorization"); self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
        def log_message(self, *a): pass

    class First(BaseHTTPRequestHandler):
        def do_GET(self):
            seen["first"] = self.headers.get("Authorization"); self.send_response(302); self.send_header("Location", f"http://localhost:{s2.server_port}/file"); self.end_headers()
        def log_message(self, *a): pass

    s1, s2 = HTTPServer(("127.0.0.1", 0), First), HTTPServer(("127.0.0.1", 0), Second)
    for s in (s1, s2): threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        r = urllib.request.Request(f"http://127.0.0.1:{s1.server_port}/download", headers={"User-Agent": "csi-analysis"})
        r.add_unredirected_header("Authorization", "Bearer DUMMY-NOT-A-REAL-KEY")          # exactly as tools/kaggle_fetch.py adds it
        urllib.request.urlopen(r, timeout=10).read()
    finally:
        s1.shutdown(); s2.shutdown()
    return seen.get("first") is not None, seen.get("second") is not None


if __name__ == "__main__":
    first, second = header_reaches_redirect_target()
    print(f"key header at the first host: {first}; at the redirect's host: {second}")
    raise SystemExit(0 if first and not second else 1)

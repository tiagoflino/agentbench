#!/usr/bin/env python3
"""Reference shop server for task t24 (site + JSON API, shared state)."""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = {"orders": [], "next_id": 1}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        return

    def _send(self, code, payload=None, ctype="application/json"):
        body = b"" if payload is None else (payload if isinstance(payload, bytes)
                                            else json.dumps(payload).encode())
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _static(self, name, ctype):
        path = os.path.join("site", name)
        if not os.path.isfile(path):
            return self._send(404, {"error": "not_found"})
        self._send(200, open(path, "rb").read(), ctype)

    def do_GET(self):
        if self.path == "/":
            return self._static("index.html", "text/html")
        if self.path == "/app.js":
            return self._static("app.js", "application/javascript")
        if self.path == "/api/orders":
            return self._send(200, {"orders": STATE["orders"]})
        return self._send(404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/api/orders":
            return self._send(404, {"error": "not_found"})
        n = int(self.headers.get("Content-Length") or 0)
        data = json.loads(self.rfile.read(n) or b"{}")
        item = data.get("item")
        qty = int(data.get("qty") or 0)
        if item not in ("tee", "hoodie") or qty <= 0:
            return self._send(422, {"error": "bad_order"})
        price = 4500 if item == "tee" else 6000
        order = {"id": STATE["next_id"], "item": item, "qty": qty,
                 "total_cents": price * qty}
        STATE["next_id"] += 1
        STATE["orders"].append(order)
        return self._send(201, order)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    a = ap.parse_args()
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()

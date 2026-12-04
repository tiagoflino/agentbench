import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ITEMS = {}


def err(code, field=None):
    payload = {"error": {"code": code}}
    if field:
        payload["error"]["field"] = field
    return payload


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return

    def _send(self, code, payload=None):
        body = b"" if payload is None else json.dumps(payload).encode()
        self.send_response(code)
        if payload is not None:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if ctype != "application/json":
            return None, "unsupported_media_type"
        try:
            return json.loads(raw or b"{}"), None
        except Exception:
            return None, "bad_json"

    def _item_id(self):
        m = re.fullmatch(r"/items/(\d+)", self.path.split("?")[0])
        return int(m.group(1)) if m else None

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            return self._send(200, {"status": "ok"})
        if path == "/items":
            items = sorted(ITEMS.values(), key=lambda i: i["id"])
            query = self.path.split("?")[1] if "?" in self.path else ""
            if query.startswith("done="):
                want = query.split("=")[1] == "true"
                items = [i for i in items if i["done"] == want]
            return self._send(200, {"items": items})
        iid = self._item_id()
        if iid is not None:
            if iid not in ITEMS:
                return self._send(404, err("not_found"))
            return self._send(200, ITEMS[iid])
        return self._send(404, err("not_found"))

    def do_POST(self):
        if self.path.split("?")[0] != "/items":
            return self._send(404, err("not_found"))
        data, problem = self._body()
        if problem:
            return self._send(415, err("unsupported_media_type"))
        name = data.get("name") if isinstance(data, dict) else None
        if not isinstance(name, str) or not name.strip():
            return self._send(422, err("missing_field", "name"))
        iid = max(ITEMS, default=0) + 1
        item = {"id": iid, "name": name, "done": bool(data.get("done", False))}
        ITEMS[iid] = item
        return self._send(201, item)

    def _update(self):
        iid = self._item_id()
        if iid is None or iid not in ITEMS:
            return self._send(404, err("not_found"))
        data, problem = self._body()
        if problem:
            return self._send(415, err("unsupported_media_type"))
        item = ITEMS[iid]
        if "name" in data:
            if not isinstance(data["name"], str) or not data["name"].strip():
                return self._send(422, err("missing_field", "name"))
            item["name"] = data["name"]
        if "done" in data:
            item["done"] = bool(data["done"])
        return self._send(200, item)

    def do_PATCH(self):
        return self._update()

    def do_DELETE(self):
        iid = self._item_id()
        if iid is None or iid not in ITEMS:
            return self._send(404, err("not_found"))
        del ITEMS[iid]
        return self._send(204, None)

    def do_PUT(self):
        return self._send(405, err("method_not_allowed"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    args = ap.parse_args()
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()

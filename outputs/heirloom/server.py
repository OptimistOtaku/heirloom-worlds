"""Same-origin, loopback-only Heirloom lab. Run with python -B server.py."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlsplit

from heirloom import observe
from heirloom.compiler import compile_world, example_sources
from heirloom.lab import exercise

WEB = Path(__file__).resolve().parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
         ".svg": "image/svg+xml", ".woff2": "font/woff2"}


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, code, kind, body):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if kind == "application/json" else "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def reply(self, body, code=200):
        self.send_bytes(code, "application/json", json.dumps(body, allow_nan=False).encode())

    def authorized(self):
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        return self.headers.get("Host") in allowed and self.headers.get("Origin") in (
            None, "http://" + self.headers["Host"])

    def do_GET(self):
        if not self.authorized():
            return self.reply({"error": "Use the local application URL."}, 403)
        path = urlsplit(self.path).path
        if path == "/api/example":
            return self.reply({"sources": example_sources(), "observe": observe.status()})
        target = (WEB / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if not target.is_relative_to(WEB) or not target.is_file() or target.suffix not in TYPES:
            return self.reply({"error": "Not found."}, 404)
        self.send_bytes(200, TYPES[target.suffix], target.read_bytes())

    def do_POST(self):
        if not self.authorized() or self.headers.get_content_type() != "application/json":
            return self.reply({"error": "Local JSON requests only."}, 403)
        if self.path not in ("/api/lab", "/api/export"):
            return self.reply({"error": "Not found."}, 404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 700000:
                return self.reply({"error": "Limit each source to 64 KB."}, 413)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not isinstance(data.get("sources"), dict):
                raise ValueError("Select four source files first.")
            result = exercise(compile_world(**data["sources"]), data)
            if self.path == "/api/export":
                if data.get("confirm") is not True or data.get("branch") not in ("baseline", "inherited"):
                    raise ValueError("Confirm the specific trace for export.")
                return self.reply(observe.publish(result["comparison"][data["branch"]]))
            return self.reply(result)
        except (TypeError, KeyError, AttributeError, RecursionError, OverflowError):
            return self.reply({"error": "Invalid inputs. Review your source fields and lesson."}, 400)
        except ValueError as err:
            return self.reply({"error": str(err)}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8731)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as httpd:
        print(f"Heirloom Worlds at http://127.0.0.1:{httpd.server_port}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass

"""Same-origin, loopback-only Heirloom lab. Run with python -B server.py."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from heirloom import arena_lab, city, discovery, dispatch, dream, expert, interview, lessons, observe, parallel, search
from heirloom.world import train, transfer, trace, packet, rerun_audit

WEB = Path(__file__).resolve().parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
         ".svg": "image/svg+xml", ".woff2": "font/woff2"}


class PreviewServer(ThreadingHTTPServer):
    # Each 3D tab opens a burst of short connections for modules and assets.
    # Keep simultaneous demo tabs from overflowing Python 3.13's five-slot queue.
    request_queue_size = max(64, ThreadingHTTPServer.request_queue_size)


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
        if path == "/api/expert":
            if self.path != path:
                return self.reply({"error":"Start a new local interview."},400)
            try:
                return self.reply(expert.lab.open())
            except (OSError, ValueError, KeyError):
                return self.reply({"error":"Check the transfer test manifests."},503)
        if path == "/api/discover":
            args = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
            modes = args.get("mode", ["archive"])
            if set(args) - {"mode"} or len(modes) != 1 or modes[0] not in ("archive","teach"):
                return self.reply({"error": "Choose recorded departures or teach a skill."}, 400)
            try:
                return self.reply(discovery.lab.open(modes[0]))
            except (OSError, ValueError, KeyError, TypeError):
                return self.reply({"error": "Check the local discovery evidence."}, 503)
        if path == "/api/interview":
            try:
                return self.reply(interview.lab.open())
            except (OSError, ValueError, KeyError):
                return self.reply({"error": "Check the live interview models and manifests."}, 503)
        if path == "/api/dispatch/study":
            try:
                return self.reply(dispatch.study())
            except (ValueError, KeyError, TypeError, OSError):
                return self.reply({"error":"Check the dispatch study and model versions."},503)
        if path == "/api/dispatch":
            args = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
            try:
                route = args.get("route", ["1415"])
                pair = args.get("pair", ["0"])
                if (set(args) - {"route", "pair"} or pair not in (["0"], ["1"])
                        or len(route) != 1 or not route[0].isdigit() or len(route[0]) > 4):
                    raise ValueError()
                return self.reply(dispatch.lab.open(int(route[0]), pair == ["1"]))
            except (ValueError, KeyError, TypeError, OSError, lessons.zlib.error):
                return self.reply({"error":"Check the route number and local dispatch data."},400)
        if path == "/api/parallel":
            args = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
            number = args.get("skill", ["1"])
            if set(args) - {"skill"} or number not in (["1"], ["2"], ["3"]):
                return self.reply({"error":"Choose one skill from 1 to 3."},400)
            try:
                return self.reply(parallel.lab.open(int(number[0])))
            except (ValueError,KeyError,TypeError,OSError,lessons.zlib.error):
                return self.reply({"error":"Check the replay, lesson and Arena evidence."},503)
        if path == "/api/city" or path.startswith("/api/city/"):
            try:
                if path == "/api/city":
                    return self.reply(city.catalog())
                token = path[len("/api/city/"):]
                if not token.isascii() or not token.isdigit() or len(token)>4 or int(token)>=3052:
                    return self.reply({"error":"Unknown route."},404)
                return self.reply(city.replay(int(token)))
            except (ValueError,KeyError,TypeError,OSError,city.zlib.error):
                return self.reply({"error":"Check the city archive and planner receipt."},503)
        if path=="/api/arena":
            try:
                return self.reply(arena_lab.lab.open())
            except (ValueError,KeyError,TypeError,OSError,lessons.zlib.error):
                return self.reply({"error":"Check the Arena evidence and offline receipt."},503)
        if path=="/api/lessons":
            try:
                return self.reply(lessons.lab.open())
            except (ValueError,KeyError,TypeError,OSError,lessons.zlib.error):
                return self.reply({"error":"Check the lesson packet, teaching bank and audit receipt."},503)
        if path=="/api/search" or path.startswith("/api/search/"):
            try:
                lab = search.study()
                args = parse_qs(urlsplit(self.path).query)
                if path=="/api/search":
                    return self.reply(lab.results())
                if path=="/api/search/receipt":
                    return self.reply(lab.receipt)
                if path=="/api/search/skill":
                    return self.reply(lab.bundle)
                if path=="/api/search/queue":
                    return self.reply(lab.page(int(args["budget"][0]),int(args["offset"][0])))
                if path=="/api/search/reveal":
                    return self.reply(lab.reveal(int(args["id"][0])))
                return self.reply({"error":"Unknown search operation."},404)
            except (ValueError,KeyError,TypeError,OverflowError,OSError,search.sqlite3.Error,search.zlib.error):
                return self.reply({"error":"Check the review request, local index and evaluation receipt."},400)
        if path in ("/api/dream","/api/dream/skill","/api/dream/receipt"):
            try:
                if path == "/api/dream":
                    return self.reply(dream.lab.open())
                return self.reply(dream.study().bundle if path.endswith("/skill") else dream.study().receipt)
            except (ValueError, KeyError, TypeError, OSError, dream.zlib.error):
                return self.reply({"error":"Check the Dream Engine evidence and receipt."},503)
        if path == "/api/skill":
            return self.reply(packet())
        if path == "/api/world":
            try:
                return self.reply({**train(), "observe": observe.status()})
            except (ValueError, OSError):
                return self.reply({"error": "Check the model, report and local evaluation receipt."}, 503)
        target = (WEB / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if not target.is_relative_to(WEB) or not target.is_file() or target.suffix not in TYPES:
            return self.reply({"error": "Not found."}, 404)
        self.send_bytes(200, TYPES[target.suffix], target.read_bytes())

    def do_POST(self):
        if not self.authorized() or self.headers.get_content_type() != "application/json":
            return self.reply({"error": "Local JSON requests only."}, 403)
        if self.path not in ("/api/transfer", "/api/export", "/api/audit", "/api/dream", "/api/lessons", "/api/arena", "/api/parallel", "/api/dispatch", "/api/interview", "/api/discover", "/api/expert"):
            return self.reply({"error": "Not found."}, 404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 2048:
                return self.reply({"error": "Invalid request size."}, 413)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")
            if self.path == "/api/expert":
                try:
                    return self.reply(expert.lab.change(data))
                except OSError:
                    return self.reply({"error":"Check the transfer test evidence."},503)
            if self.path == "/api/discover":
                try:
                    return self.reply(discovery.lab.change(data))
                except OSError:
                    return self.reply({"error": "Check the local discovery manifests."}, 503)
            if self.path == "/api/interview":
                try:
                    return self.reply(interview.lab.change(data))
                except OSError:
                    return self.reply({"error": "Recheck local rehearsal evidence."}, 503)
            if self.path == "/api/dispatch":
                return self.reply(dispatch.lab.change(data))
            if self.path == "/api/parallel":
                return self.reply(parallel.lab.change(data))
            if self.path == "/api/arena":
                return self.reply(arena_lab.lab.change(data))
            if self.path == "/api/lessons":
                return self.reply(lessons.lab.change(data))
            if self.path == "/api/dream":
                return self.reply(dream.lab.change(data))
            if self.path == "/api/audit":
                return self.reply(rerun_audit(data.get("approval")))
            result = transfer(data.get("approval"))
            if self.path == "/api/export":
                if data.get("confirm") is not True or data.get("branch") not in ("baseline", "inherited"):
                    raise ValueError("Confirm the specific trace for export.")
                return self.reply(observe.publish(trace(result, data["branch"])))
            return self.reply(result)
        except (TypeError, KeyError, AttributeError, RecursionError, OverflowError):
            return self.reply({"error": "Invalid request. Review your approval."}, 400)
        except ValueError as err:
            return self.reply({"error": str(err)}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8731)
    args = parser.parse_args()
    with PreviewServer(("127.0.0.1", args.port), Handler) as httpd:
        print(f"Heirloom Worlds at http://127.0.0.1:{httpd.server_port}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass

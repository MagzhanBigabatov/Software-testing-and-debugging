import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WORKERS = 8

ROUTES = (
    (re.compile(r"^/items$"), 0.050),
    (re.compile(r"^/items/\d+$"), 0.020),
    (re.compile(r"^/search$"), 0.200),
)
NOT_FOUND_SECONDS = 0.001

gate = threading.Semaphore(WORKERS)


def work_time(path: str) -> tuple[float, int]:
    path = path.split("?", 1)[0]
    for pattern, seconds in ROUTES:
        if pattern.match(path):
            return seconds, 200
    return NOT_FOUND_SECONDS, 404


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        seconds, status = work_time(self.path)
        with gate:
            time.sleep(seconds)
            body = json.dumps({"ok": status == 200, "path": self.path}).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    mean_seconds = 0.6 * 0.050 + 0.3 * 0.020 + 0.1 * 0.200
    print("listening on http://127.0.0.1:8000")
    print(f"workers: {WORKERS}; mean work time: {mean_seconds * 1000:.0f} ms")
    print(f"theoretical capacity: {WORKERS / mean_seconds:.1f} requests per second")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()

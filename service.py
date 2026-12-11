"""Sample release probe. Set RELEASE_FAULT=1 to demonstrate a bad revision."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def response(path):
    if path == "/health":
        return 200, "ready"
    if path == "/":
        if os.getenv("RELEASE_FAULT") == "1":
            return 503, "controlled release failure"
        return 200, os.getenv("RELEASE", "baseline")
    return 404, "unknown route"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, message = response(self.path)
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(message.encode())


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()

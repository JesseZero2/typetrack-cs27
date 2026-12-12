"""Developer: Codex; activity: allowlisted loopback-only browser layout fixture.

Run: python -m tests.browser_ranked_passage
Open: http://127.0.0.1:8767/
No application factory, database, credentials, directory listing or arbitrary files.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    '/': ('tests/browser_ranked_passage.html', 'text/html; charset=utf-8'),
    '/typetrack_ui/static/js/passage.js': ('typetrack_ui/static/js/passage.js', 'text/javascript; charset=utf-8'),
    '/typetrack_ui/static/css/style.css': ('typetrack_ui/static/css/style.css', 'text/css; charset=utf-8'),
}


class FixtureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        asset = ASSETS.get(self.path)
        if asset is None:
            self.send_error(404)
            return
        name, content_type = asset
        body = (ROOT / name).read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    HTTPServer(('127.0.0.1', 8767), FixtureHandler).serve_forever()

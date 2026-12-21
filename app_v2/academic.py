"""The frozen academic demo (productlens_web, INFO 7375), served at /academic/ without changing its code.

It runs in its own thread on a private loopback port, in public mock-only mode exactly as on Render today.
Its page asks for absolute paths (/app.css, /app.js, /api/...), so those paths are forwarded to it unchanged;
the 2.0 app uses /assets/ and /v2/api/ and never claims them.
"""

import http.client
import threading

from productlens_web.server import serve

ACADEMIC_PATHS = ("/academic", "/app.css", "/app.js", "/api/")
HOP_HEADERS = {"connection", "keep-alive", "transfer-encoding", "te", "trailer", "upgrade",
               "proxy-authorization", "proxy-authenticate", "content-length", "host"}


class Academic:
    def __init__(self, root=None):
        self.httpd, self.backend = serve(host="127.0.0.1", port=0, root=root, public=True)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def forward(self, method, path, query, headers, body):
        """Blocking forward to the academic server; returns (status, headers, body)."""
        if path in ("/academic", "/academic/"):
            path = "/"
        target = path + (f"?{query}" if query else "")
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            out = {k: v for k, v in headers.items() if k.lower() not in HOP_HEADERS}
            out["Host"] = "127.0.0.1"
            conn.request(method, target, body=body or None, headers=out)
            r = conn.getresponse()
            data = r.read()
            hdrs = [(k, v) for k, v in r.getheaders() if k.lower() not in HOP_HEADERS]
            return r.status, hdrs, data
        finally:
            conn.close()

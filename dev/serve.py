# -*- coding: utf-8 -*-
"""Serveur local pour tester l'éditeur (config.html) avec des données fictives.

Usage : python dev/serve.py   puis ouvrir http://localhost:8765/config.html
Sert la racine du projet ; dans config.html, injecte dev/mock-data.js avant hosted.js.
"""
from __future__ import print_function

import os
import sys

try:
    from http.server import HTTPServer, SimpleHTTPRequestHandler
except ImportError:  # Python 2
    from BaseHTTPServer import HTTPServer
    from SimpleHTTPServer import SimpleHTTPRequestHandler

PORT = 8765
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTED_TAG = '<script src="hosted.js"></script>'
MOCK_TAG = '<script src="dev/mock-data.js"></script>'


def inject_mock(html):
    return html.replace(HOSTED_TAG, MOCK_TAG + "\n  " + HOSTED_TAG, 1)


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] != "/config.html":
            return SimpleHTTPRequestHandler.do_GET(self)
        with open(os.path.join(ROOT, "config.html"), "rb") as f:
            body = inject_mock(f.read().decode("utf-8")).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        SimpleHTTPRequestHandler.end_headers(self)


def main():
    os.chdir(ROOT)
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    httpd = HTTPServer(("127.0.0.1", port), Handler)
    print("Editeur : http://localhost:%d/config.html" % port)
    httpd.serve_forever()


if __name__ == "__main__":
    main()

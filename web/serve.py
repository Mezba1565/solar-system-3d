#!/usr/bin/env python3
"""Serve the browser version (this web/ folder) on http://127.0.0.1:8000 and open it.

Usage:  python web/serve.py [port] [--no-browser]

Everything, including three.js (web/vendor/three), is served from this folder, so it works
without an internet connection.

Why not just double-click index.html? Browsers refuse to load ES modules from
file:// URLs. This also forces the correct MIME type for .js files, which
Python's built-in server sometimes gets wrong on Windows (it reads the registry),
and which breaks <script type="module">.
"""
import argparse
import functools
import http.server
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mjs": "text/javascript",
        ".css": "text/css",
        ".json": "application/json",
        ".svg": "image/svg+xml",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the 3D Solar System locally.")
    parser.add_argument("port", nargs="?", type=int, default=8000, help="port to listen on (default 8000)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    args = parser.parse_args()

    handler = functools.partial(Handler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as httpd:
        url = f"http://127.0.0.1:{args.port}/"  # same as localhost, but never tries IPv6 first
        print(f"Serving {ROOT} at {url}  (press Ctrl+C to stop)", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()

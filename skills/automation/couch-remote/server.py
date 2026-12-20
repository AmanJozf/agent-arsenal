"""CouchRemote - Zero-dependency Wi-Fi phone remote for VLC, KMPlayer, and Chrome on Windows."""

from __future__ import annotations

import argparse
import json
import mimetypes
import socket
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from keys import execute_action

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"


def get_lan_ip() -> str:
    """Detect the laptop's active Wi-Fi/LAN IPv4 address (avoiding loopback 127.0.0.1)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    finally:
        sock.close()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                return ip
    except OSError:
        pass
    return "127.0.0.1"


def make_handler(remote_url: str, lan_ip: str, port: int) -> type[BaseHTTPRequestHandler]:
    class RemoteHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, path: Path) -> None:
            if not path.exists() or not path.is_file():
                self._send_json({"error": "Not found"}, status=404)
                return
            mime, _ = mimetypes.guess_type(str(path))
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            route = urlparse(self.path).path
            if route == "/":
                self._send_file(WEB_DIR / "index.html")
                return
            if route == "/pair":
                self._send_file(WEB_DIR / "pair.html")
                return
            if route == "/api/info":
                self._send_json({"url": remote_url, "ip": lan_ip, "port": port, "host": socket.gethostname()})
                return
            if route.startswith("/static/"):
                target = (WEB_DIR / route[len("/static/") :]).resolve()
                if WEB_DIR.resolve() not in target.parents:
                    self._send_json({"error": "Forbidden"}, status=403)
                    return
                self._send_file(target)
                return
            self._send_json({"error": "Not found"}, status=404)

        def do_POST(self) -> None:
            if urlparse(self.path).path != "/api/action":
                self._send_json({"error": "Not found"}, status=404)
                return
            length = int(self.headers.get("Content-Length") or 0)
            if length > 4096:
                self._send_json({"error": "Payload too large"}, status=413)
                return
            try:
                raw = self.rfile.read(length) if length else b"{}"
                payload = json.loads(raw.decode("utf-8"))
                action = str(payload.get("action") or "").strip()
                player = str(payload.get("player") or "vlc").strip()
                result = execute_action(action, player)
                print(f"  [Remote] {player.upper():8s} -> {result['sent']}", flush=True)
                self._send_json({"ok": True, **result})
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=500)

    return RemoteHandler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CouchRemote — Wi-Fi phone remote for movies")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    lan_ip = get_lan_ip()
    remote_url = f"http://{lan_ip}:{args.port}"
    pair_url = f"http://127.0.0.1:{args.port}/pair"

    server = ThreadingHTTPServer(("0.0.0.0", args.port), make_handler(remote_url, lan_ip, args.port))
    print("=" * 52)
    print("  CouchRemote is live!")
    print(f"  Open on your phone (same Wi-Fi): {remote_url}")
    print(f"  QR Pairing screen on laptop:     {pair_url}")
    print("  Supports: VLC, KMPlayer, Chrome")
    print("  Press Ctrl+C to stop.")
    print("=" * 52, flush=True)

    if not args.no_browser:
        threading.Thread(target=lambda: (time.sleep(0.5), webbrowser.open(pair_url)), daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nCouchRemote stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

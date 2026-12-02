"""Mock weather-ingest for on-device firmware tests (runs on the laptop).

Modes (switch with GET /mode/<name>):
  ok     -> 201 for every POST, payload saved to received.jsonl
  stall  -> accept the request, read it, then never reply (the 1 Dec failure)
  error  -> 500
A second plain TCP port (STALL_PORT) accepts connections and never sends a byte,
for testing connect/TLS-handshake stalls.
"""

import json
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "received.jsonl"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18090
STALL_PORT = PORT + 1
state = {"mode": "ok"}


class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(time.strftime("%H:%M:%S"), self.client_address[0], fmt % args, flush=True)

    def do_GET(self):
        if self.path.startswith("/mode/"):
            state["mode"] = self.path.split("/")[-1]
            self._reply(200, {"mode": state["mode"]})
        else:
            self._reply(200, {"mode": state["mode"]})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(n)
        rec = {
            "t": time.time(),
            "mode": state["mode"],
            "auth": bool(self.headers.get("Authorization")),
            "body": body.decode("utf-8", "replace"),
        }
        with OUT.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        if state["mode"] == "stall":
            print(time.strftime("%H:%M:%S"), "POST received; stalling", flush=True)
            time.sleep(3600)
            return
        if state["mode"] == "error":
            self._reply(500, {"error": "mock"})
            return
        self._reply(201, {"status": "created"})

    def _reply(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def stall_listener():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", STALL_PORT))
    s.listen(8)
    held = []
    while True:
        c, a = s.accept()
        print(time.strftime("%H:%M:%S"), "stall port: connection from", a[0], flush=True)
        held.append(c)  # keep it open, never send anything


threading.Thread(target=stall_listener, daemon=True).start()
print(f"mock ingest on :{PORT}, stall port :{STALL_PORT}", flush=True)
ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()

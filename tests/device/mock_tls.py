import json, ssl, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HERE = Path(__file__).parent; OUT = HERE / "received_tls.jsonl"; state = {"mode": "ok"}
class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a): print(time.strftime("%H:%M:%S"), fmt % a, flush=True)
    def do_GET(self):
        if self.path.startswith("/mode/"): state["mode"] = self.path.split("/")[-1]
        self._r(200, {"mode": state["mode"]})
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        with OUT.open("a") as f:
            f.write(json.dumps({"t": time.time(), "mode": state["mode"], "auth": bool(self.headers.get("Authorization")), "auth_user": __import__("base64").b64decode(self.headers.get("Authorization", "Basic ").split()[-1] or "").split(b":")[0].decode() if self.headers.get("Authorization") else None, "body": body.decode()}) + "\n")
        if state["mode"] == "stall":
            print(time.strftime("%H:%M:%S"), "POST received; stalling", flush=True); time.sleep(3600); return
        self._r(500 if state["mode"] == "error" else 201, {"status": state["mode"]})
    def _r(self, c, o):
        b = json.dumps(o).encode(); self.send_response(c); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(("0.0.0.0", 18443), H)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(HERE / "cert.pem", HERE / "key.pem")
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
print("tls mock on :18443", flush=True); srv.serve_forever()

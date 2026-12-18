"""Quiz geek da ilha: servidor do quiz com ranking compartilhado (só biblioteca padrão).

Rodar:  python server.py          (outra porta: python server.py 9000)
"""
import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer

DIR = Path(__file__).resolve().parent
PAGE = (DIR / "index.html").read_bytes()
FILE = DIR / "ranking.json"
lock = threading.Lock()
scores = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else []


def save():
    FILE.write_text(json.dumps(scores, ensure_ascii=False, indent=2), encoding="utf-8")


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body=b"", ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def js(self, code, obj):
        self.send(code, json.dumps(obj, ensure_ascii=False).encode())

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/healthz":
            self.send(200, b"ok", "text/plain")
        elif path == "/":
            self.send(200, PAGE, "text/html; charset=utf-8")
        elif path == "/api/scores":
            with lock:
                self.js(200, sorted(scores, key=lambda s: -s["pts"]))
        else:
            self.send(404)

    def do_HEAD(self):
        # health check do Render e afins
        self.send_response(200 if self.path.split("?")[0] in ("/", "/healthz") else 404)
        self.end_headers()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/scores":
            return self.send(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 1024:
                raise ValueError
            s = json.loads(self.rfile.read(n))
            name = str(s["name"]).strip()
            pts, ok = int(s["pts"]), int(s["ok"])
            if not name or len(name) > 30 or not 0 <= pts <= 120000 or not 0 <= ok <= 40:
                raise ValueError
        except Exception:
            return self.js(400, {"error": "dados inválidos"})
        with lock:
            if any(x["name"].lower() == name.lower() for x in scores):
                return self.js(409, {"error": "nome já jogou"})
            row = {"name": name, "pts": pts, "ok": ok, "at": int(time.time() * 1000)}
            scores.append(row)
            save()
        print(f"{name} fez {pts} pontos ({ok} acertos)", flush=True)
        self.js(201, row)

    def do_DELETE(self):
        # zera o ranking: curl -X DELETE http://localhost:8080/api/scores
        if self.path.split("?")[0] != "/api/scores":
            return self.send(404)
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            return self.js(403, {"error": "só da máquina que roda o servidor"})
        with lock:
            scores.clear()
            save()
        self.send(204)

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):
        # pula o getfqdn() do HTTPServer, que faz DNS reverso e pode travar em
        # container (Render) antes do listen(), deixando a porta sem responder
        TCPServer.server_bind(self)
        self.server_name, self.server_port = "localhost", self.server_address[1]


def local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return socket.gethostbyname(socket.gethostname())


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8080))
    server = Server(("0.0.0.0", port), Handler)  # abre a porta antes de qualquer outra coisa
    print(f"Quiz geek da ilha rodando na porta {port}", flush=True)
    if not os.environ.get("RENDER"):
        print("Mande este endereço pra galera:")
        print(f"  http://{local_ip()}:{port}")
        print(f"  (nesta máquina: http://localhost:{port})", flush=True)
    server.serve_forever()

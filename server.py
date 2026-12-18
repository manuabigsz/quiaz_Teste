"""Quiz da ilha: servidor dos quizzes com ranking compartilhado (só biblioteca padrão).

Serve cinco jogos, cada um com seu ranking:
  /         quiz geek                       (index.html, ranking.json)
  /geral/   quiz de conhecimentos gerais    (geral.html, ranking-geral.json)
  /jogos/   quiz de games, Marvel e animes  (jogos.html, ranking-jogos.json)
  /sobrevivencia/  quiz de sobrevivência   (sobrevivencia.html, ranking-sobrevivencia.json)
  /fazenda/ quiz da fazenda (agronomia)     (fazenda.html, ranking-fazenda.json)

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
lock = threading.Lock()


class Quiz:
    def __init__(self, page, ranking):
        self.page = (DIR / page).read_bytes()
        self.file = DIR / ranking
        self.scores = json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else []

    def save(self):
        self.file.write_text(json.dumps(self.scores, ensure_ascii=False, indent=2), encoding="utf-8")


# prefixo da URL -> quiz
QUIZZES = {
    "/geral": Quiz("geral.html", "ranking-geral.json"),
    "/jogos": Quiz("jogos.html", "ranking-jogos.json"),
    "/sobrevivencia": Quiz("sobrevivencia.html", "ranking-sobrevivencia.json"),
    "/fazenda": Quiz("fazenda.html", "ranking-fazenda.json"),
    "": Quiz("index.html", "ranking.json"),
}


def route(raw):
    """Devolve (quiz, resto do caminho). '/geral/api/scores' -> (quiz geral, '/api/scores')."""
    path = raw.split("?")[0]
    for prefix, quiz in QUIZZES.items():
        if prefix and (path == prefix or path.startswith(prefix + "/")):
            return quiz, path[len(prefix):]
    return QUIZZES[""], path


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
        quiz, path = route(self.path)
        if self.path.split("?")[0] == "/healthz":
            self.send(200, b"ok", "text/plain")
        elif path == "":  # /geral sem barra: a página usa caminhos relativos
            self.send_response(301)
            self.send_header("Location", self.path.split("?")[0] + "/")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif path == "/":
            self.send(200, quiz.page, "text/html; charset=utf-8")
        elif path == "/api/scores":
            with lock:
                self.js(200, sorted(quiz.scores, key=lambda s: -s["pts"]))
        else:
            self.send(404)

    def do_HEAD(self):
        # health check do Render e afins
        _, path = route(self.path)
        self.send_response(200 if path in ("/", "/healthz") else 404)
        self.end_headers()

    def do_POST(self):
        quiz, path = route(self.path)
        if path != "/api/scores":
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
            if any(x["name"].lower() == name.lower() for x in quiz.scores):
                return self.js(409, {"error": "nome já jogou"})
            row = {"name": name, "pts": pts, "ok": ok, "at": int(time.time() * 1000)}
            quiz.scores.append(row)
            quiz.save()
        print(f"[{quiz.file.stem}] {name} fez {pts} pontos ({ok} acertos)", flush=True)
        self.js(201, row)

    def do_DELETE(self):
        # zera o ranking: curl -X DELETE http://localhost:8080/api/scores
        #             ou: curl -X DELETE http://localhost:8080/geral/api/scores  (ou /jogos/..., /sobrevivencia/..., /fazenda/...)
        quiz, path = route(self.path)
        if path != "/api/scores":
            return self.send(404)
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            return self.js(403, {"error": "só da máquina que roda o servidor"})
        with lock:
            quiz.scores.clear()
            quiz.save()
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
    print(f"Quiz da ilha rodando na porta {port}", flush=True)
    if not os.environ.get("RENDER"):
        ip = local_ip()
        print("Mande um destes endereços pra galera:")
        print(f"  Quiz geek:                 http://{ip}:{port}/")
        print(f"  Quiz conhecimentos gerais: http://{ip}:{port}/geral/")
        print(f"  Quiz games/Marvel/animes:  http://{ip}:{port}/jogos/")
        print(f"  Quiz sobrevivência:        http://{ip}:{port}/sobrevivencia/")
        print(f"  Quiz da fazenda:           http://{ip}:{port}/fazenda/")
        print(f"  (nesta máquina: http://localhost:{port})", flush=True)
    server.serve_forever()

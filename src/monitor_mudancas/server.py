"""Servidor local do ARA 606 — só 127.0.0.1:6060, sem rede externa."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__
from .core import comparar, demo_dados
from .web import pagina

PORTA = 6060


class Manipulador(BaseHTTPRequestHandler):
    def _json(self, dados, status=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            corpo = pagina().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == "/api/health":
            self._json({"ok": True, "agente": "ara606", "versao": __version__, "porta": PORTA})
        elif self.path == "/api/demo":
            self._json(demo_dados())
        else:
            self._json({"erro": "rota não encontrada"}, 404)

    def do_POST(self):
        if self.path != "/api/comparar":
            return self._json({"erro": "rota não encontrada"}, 404)
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
            pedido = json.loads(self.rfile.read(tamanho) or b"{}")
            resultado = comparar(str(pedido.get("antes", "")), str(pedido.get("depois", "")),
                                 float(pedido.get("limiar_pct", 5.0)))
        except (ValueError, TypeError) as e:
            return self._json({"erro": f"pedido inválido: {e}"}, 400)
        self._json(resultado)

    def log_message(self, *args):  # silêncio: nada de log com dados do usuário
        pass


def criar_servidor(porta: int = PORTA) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)


def serve(porta: int = PORTA) -> int:
    servidor = criar_servidor(porta)
    print(f"ARA 606 Monitor de Mudanças em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0

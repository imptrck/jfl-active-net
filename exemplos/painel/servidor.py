#!/usr/bin/env python3
"""
Painel do alarme: um servidorzinho que fala com o Home Assistant e serve uma página
com o estado da central, das zonas e botões de armar e desarmar.

Funciona com QUALQUER integração de alarme no Home Assistant que crie uma entidade
alarm_control_panel (a JFL incluída). O token do HA fica só aqui no servidor; a página
nunca o vê.

    cp config.exemplo.json config.json   # e edite
    python3 servidor.py
    # abra http://localhost:8099 no PC, ou http://<ip-desta-maquina>:8099 no celular

Python 3.8+, sem dependências.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CFG = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
HA = CFG["ha_url"].rstrip("/")
TOKEN = os.environ.get("HA_TOKEN") or Path(os.path.expanduser(CFG["ha_token_file"])).read_text().strip()
ALARME = CFG["alarme"]
ZONAS = CFG.get("zonas", [])
CODIGO = CFG.get("codigo")  # só se a sua entidade exigir código para armar/desarmar


def ha(metodo, caminho, corpo=None):
    req = urllib.request.Request(
        HA + caminho,
        method=metodo,
        data=json.dumps(corpo).encode() if corpo is not None else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read() or b"null")


def estado():
    todos = {s["entity_id"]: s for s in ha("GET", "/api/states")}
    al = todos.get(ALARME, {})
    attrs = al.get("attributes", {})
    zonas = []
    for z in ZONAS:
        s = todos.get(z["id"], {})
        zonas.append({
            "n": z.get("n"),
            "nome": z.get("nome", z["id"]),
            "movimento": bool(z.get("mov")),
            "estado": s.get("state", "indisponivel"),
        })
    return {
        "alarme": al.get("state", "indisponivel"),
        # atributos extras, se a sua integração expuser (a nossa expõe estes três)
        "particao_a": attrs.get("particao_a"),
        "particao_b": attrs.get("particao_b"),
        "baterias_baixas": attrs.get("baterias_baixas", []),
        "zonas": zonas,
    }


def acao(qual):
    servico = {"armar": "alarm_arm_away", "armar_casa": "alarm_arm_home", "desarmar": "alarm_disarm"}[qual]
    corpo = {"entity_id": ALARME}
    if CODIGO:
        corpo["code"] = CODIGO
    ha("POST", f"/api/services/alarm_control_panel/{servico}", corpo)


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, status=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            b = (AQUI / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b)
        elif self.path == "/api/estado":
            try:
                self._json(estado())
            except (urllib.error.URLError, OSError) as e:
                self._json({"erro": f"Home Assistant fora do ar: {e}"}, 502)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/acao":
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            qual = json.loads(self.rfile.read(n) or b"{}").get("acao")
            if qual not in ("armar", "armar_casa", "desarmar"):
                return self._json({"erro": "ação inválida"}, 400)
            acao(qual)
            self._json({"ok": True})
        except (urllib.error.URLError, OSError) as e:
            self._json({"erro": str(e)}, 502)

    def log_message(self, *args):
        pass  # silencioso


if __name__ == "__main__":
    host = CFG.get("escutar", "127.0.0.1")
    porta = int(CFG.get("porta", 8099))
    if host not in ("127.0.0.1", "localhost"):
        print("Atenção: o painel arma e desarma o alarme. Só deixe acessível na sua rede de casa"
              " (ou via VPN). NUNCA exponha na internet.", file=sys.stderr)
    print(f"Painel em http://{'localhost' if host in ('0.0.0.0', '127.0.0.1') else host}:{porta}")
    ThreadingHTTPServer((host, porta), Handler).serve_forever()

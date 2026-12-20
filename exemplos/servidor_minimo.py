#!/usr/bin/env python3
"""
Servidor mínimo para centrais JFL que falam o protocolo Active Net.

A central conecta neste servidor (configure o "IP de destino 1" dela para o IP desta
máquina e a porta abaixo). O script responde os ACKs, pede o status a cada N segundos e
mostra no terminal: partições, zonas, bateria e eventos.

Por padrão ele SÓ LÊ (comando de status puro: não arma, não desarma, não gera evento).
Para mandar UM comando de armar ou desarmar logo após conectar:

    python3 servidor_minimo.py --enviar armar:A
    python3 servidor_minimo.py --enviar desarmar:A

Leia docs/armadilhas.md antes. É o alarme da sua casa.

Python 3.8+, sem dependências.
"""
import argparse
import datetime
import socket
import sys

# ---------------------------------------------------------------- protocolo

def checksum(dados: bytes) -> int:
    ck = 0
    for b in dados:
        ck ^= b
    return ck


def comando(acao: int, particao: int) -> bytes:
    """B3 36 AA PP 00 00 00 CK (acao: 0 status, 1 armar, 2 desarmar; particao: 1=A, 2=B)."""
    base = bytes([0xB3, 0x36, acao, particao, 0x00, 0x00, 0x00])
    return base + bytes([checksum(base)])


CMD_STATUS = comando(0x00, 0x00)          # b3 36 00 00 00 00 00 85
ACK_IDENT = bytes([0x2B])
ACK_EVENTO = bytes([0x40, 0x05])

TAMANHOS = {0x21: 30, 0x24: 16, 0x36: 66}

EVENTOS = {
    "401": "arme/desarme por usuário",
    "403": "arme/desarme automático",
    "407": "arme/desarme remoto",
    "409": "arme/desarme por keyswitch",
    "441": "armou em casa (stay)",
    "130": "ALARME (intrusão)",
    "570": "zona inibida",
    "384": "bateria fraca (sensor sem fio)",
}

ESTADO_ZONA = {0x8: "fechada", 0x7: "ABERTA", 0x5: "fechada/bateria fraca", 0x2: "DISPAROU"}
PARTICAO = {0x01: "desarmada", 0x02: "ARMADA"}


def agora() -> str:
    return datetime.datetime.now().strftime("%H:%M:%S")


# ---------------------------------------------------------------- parsers

def ler_identificacao(p: bytes) -> str:
    mac = p[16:22].hex(":")
    modelo = {0xA1: "Active 20 Ultra"}.get(p[27], f"desconhecido (0x{p[27]:02X})")
    return f"central conectada: modelo {modelo}, MAC {mac}"


def ler_evento(p: bytes) -> str:
    txt = p[1:15].decode("ascii", "replace")
    conta, q, eee, part, zona = txt[0:4], txt[4], txt[5:8], txt[8:10], txt[10:13]
    nome = EVENTOS.get(eee, f"evento {eee}")
    if eee in ("401", "403", "407", "409"):
        nome += " -> " + ("ARMOU" if q == "3" else "DESARMOU")
    elif q == "3":
        nome += " (restaurado)"
    return f"evento: {nome} | partição {part} | zona/usuário {zona} | conta {conta}"


def ler_status(p: bytes, anterior: dict) -> list:
    """Devolve só as linhas que mudaram desde o último status."""
    linhas = []
    estado = {"A": PARTICAO.get(p[27], f"?{p[27]}"), "B": PARTICAO.get(p[28], f"?{p[28]}")}
    for nome, v in estado.items():
        if anterior.get("part_" + nome) != v:
            linhas.append(f"partição {nome}: {v}")
            anterior["part_" + nome] = v
    for i in range(22):
        b = p[31 + i]
        if b == 0x00:
            continue  # zona desabilitada
        st = ESTADO_ZONA.get(b & 0x0F, f"? (0x{b:02X})")
        chave = f"zona_{i + 1}"
        if anterior.get(chave) != st:
            linhas.append(f"zona {i + 1:2d}: {st}")
            anterior[chave] = st
    return linhas


# ---------------------------------------------------------------- servidor

def atender(conn: socket.socket, intervalo: float, enviar: bytes = None) -> None:
    buf = b""
    estado = {}
    enviado = False
    conn.settimeout(intervalo)
    while True:
        try:
            chunk = conn.recv(4096)
            if not chunk:
                print(f"[{agora()}] central desconectou")
                return
            buf += chunk
        except socket.timeout:
            pass

        while buf:
            tipo = buf[0]
            tam = TAMANHOS.get(tipo)
            if tam is None:
                # pacote que não conheço (ex.: resposta de 14 bytes ao B3 93). Mostra e descarta.
                print(f"[{agora()}] desconhecido ({len(buf)} bytes): {buf.hex(' ')}")
                buf = b""
                break
            if len(buf) < tam:
                break  # espera o resto
            pacote, buf = buf[:tam], buf[tam:]
            if tipo == 0x21:
                print(f"[{agora()}] {ler_identificacao(pacote)}")
                conn.sendall(ACK_IDENT)
            elif tipo == 0x24:
                print(f"[{agora()}] {ler_evento(pacote)}")
                conn.sendall(ACK_EVENTO)
            elif tipo == 0x36:
                if checksum(pacote[:-1]) != pacote[-1]:
                    print(f"[{agora()}] status com checksum errado, ignorado")
                    continue
                for linha in ler_status(pacote, estado):
                    print(f"[{agora()}] {linha}")

        if enviar and not enviado and estado:
            print(f"[{agora()}] enviando comando: {enviar.hex(' ')}")
            conn.sendall(enviar)
            enviado = True
        else:
            conn.sendall(CMD_STATUS)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace", line_buffering=True)  # sem UTF-8 não quebra; linha a linha
    ap = argparse.ArgumentParser(description="Servidor mínimo JFL Active Net")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--porta", type=int, default=8085)
    ap.add_argument("--intervalo", type=float, default=3.0, help="segundos entre pedidos de status")
    ap.add_argument("--enviar", help="UM comando após conectar: armar:A, armar:B, desarmar:A, desarmar:B")
    a = ap.parse_args()

    enviar = None
    if a.enviar:
        acao_txt, _, part_txt = a.enviar.partition(":")
        acao = {"armar": 0x01, "desarmar": 0x02}.get(acao_txt)
        part = {"A": 0x01, "B": 0x02}.get(part_txt.upper())
        if not acao or not part:
            sys.exit("use --enviar armar:A | armar:B | desarmar:A | desarmar:B")
        resp = input(f"Vou mandar '{a.enviar}' para a central assim que ela conectar. Confirma? [s/N] ")
        if resp.strip().lower() != "s":
            sys.exit("cancelado")
        enviar = comando(acao, part)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((a.host, a.porta))
        s.listen(1)
        print(f"[{agora()}] esperando a central em {a.host}:{a.porta} ...")
        while True:
            conn, addr = s.accept()
            print(f"[{agora()}] conexão de {addr[0]}")
            with conn:
                try:
                    atender(conn, a.intervalo, enviar)
                except (ConnectionError, OSError) as e:
                    print(f"[{agora()}] conexão caiu: {e}")
            enviar = None  # o comando é só para a primeira conexão


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()

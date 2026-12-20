# JFL Active Net — o protocolo, documentado

> 🇬🇧 **In English:** reverse-engineered documentation of the network protocol that
> **JFL Active** alarm panels (a Brazilian brand; tested on an *Active 20 Ultra*, firmware
> 5.3) use to talk to JFL's "Active Net" software. It covers the panel's identification
> packet, Contact ID events, the 66-byte status frame with per-zone state (open, closed,
> low battery, triggered), and the `B3 36` arm/disarm/status commands with their XOR
> checksum. Included: a dependency-free Python server that receives the panel and prints
> everything, and a small web panel that arms and disarms through Home Assistant. Docs are
> in Portuguese; the byte tables in [`docs/protocolo.md`](docs/protocolo.md) should be
> readable either way. Not affiliated with JFL.

Documentação do protocolo de rede que a central de alarme **JFL Active 20 Ultra** usa
para falar com o software **Active Net**. Ela foi levantada por engenharia reversa na minha
própria central, capturando pacote por pacote, abrindo porta por porta e anotando o que
mudava.

Com isso dá para **ler o estado do alarme e de cada zona em tempo real e armar ou desarmar
pela sua rede local**, sem nuvem e sem mensalidade: Home Assistant, script, painel no PC
ou no celular.

> ⚠️ **Projeto independente.** Não tem nenhuma relação com a JFL Alarmes. "JFL", "Active" e
> "Active Net" são marcas dos seus donos. Use por sua conta e risco: é o **alarme da sua
> casa**. Leia [as armadilhas](docs/armadilhas.md) antes de mandar qualquer comando.

## O que tem aqui

| | |
|---|---|
| 📡 [`docs/protocolo.md`](docs/protocolo.md) | Pacotes byte a byte: identificação, eventos Contact ID, status de 66 bytes, comandos e checksum |
| 🧨 [`docs/armadilhas.md`](docs/armadilhas.md) | O que aprendi apanhando (inclusive como **desarmar o alarme sem querer** 😬) |
| 🐍 [`exemplos/servidor_minimo.py`](exemplos/servidor_minimo.py) | Servidor de ~150 linhas em Python puro, sem dependências, que recebe a central e mostra tudo no terminal |
| 🖥️ [`exemplos/painel/`](exemplos/painel/) | Painel web do alarme (status, zonas, bateria, armar e desarmar) via Home Assistant, para PC, tablet ou celular |

## Como funciona, em uma figura

```
 ┌──────────────┐   TCP (a central é o CLIENTE)   ┌────────────────────┐
 │ Central JFL  │ ──────────────────────────────▶ │ Seu servidor       │
 │ Active 20    │   identificação, eventos CID,   │ (escuta numa porta │
 │ Ultra        │ ◀────────────────────────────── │  ex.: 8085)        │
 └──────────────┘   ACKs, pedido de status,       └────────────────────┘
                    armar/desarmar
```

A central **liga para você**. Você configura na central o IP e a porta de destino (o
"IP do Active Net"), sobe um servidor TCP escutando ali e responde do jeito que ela espera.

## Testado em

| Central | Firmware | Placa | Status |
|---|---|---|---|
| Active 20 Ultra | 5.3 | — | ✅ tudo deste repositório |

Outras centrais da linha Active **podem** falar o mesmo protocolo, mas não testei. Se
funcionar (ou não) na sua, abre uma issue contando o modelo e o firmware.

## Começo rápido (só olhar, sem mandar comando)

1. Na central (pelo Programador JFL ou pelo teclado), aponte o **IP de destino 1** para o
   computador que vai rodar o script, numa porta livre (ex.: `8085`). Deixe o IP 2 vazio
   (ver [armadilhas](docs/armadilhas.md#dois-ips-de-destino)).
2. Rode:
   ```bash
   python3 exemplos/servidor_minimo.py --porta 8085
   ```
3. Em até ~1 minuto a central conecta e você vê o estado das partições e das zonas. Abra
   uma porta e veja a zona mudar.

O script, por padrão, **só pede status** (comando que não arma, não desarma e não gera
evento). Armar e desarmar estão documentados, mas ficam fora do modo padrão de propósito.

## Pague um cafezinho ☕

Se isso te poupou um fim de semana de Wireshark, um café ajuda a manter o projeto vivo.

<img src="assets/pix.png" alt="QR code Pix" width="220">

**Pix copia e cola:**

```
00020126580014BR.GOV.BCB.PIX0136424978b1-2602-4b2a-8489-132d3bf870f35204000053039865802BR5924Patrick Franca Del Bello6009SAO PAULO621405104JCGRFr2LB63042431
```

**Ou pela chave aleatória:** `424978b1-2602-4b2a-8489-132d3bf870f3`

Obrigado! 🙏

## Licença

[MIT](LICENSE): use, copie e modifique à vontade.

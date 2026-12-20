# O protocolo Active Net, byte a byte

Tudo aqui foi observado numa **Active 20 Ultra, firmware 5.3**. Campos que eu não consegui
explicar estão marcados como **desconhecido**. Prefiro deixar o buraco à mostra a inventar.

Convenções:
- bytes em hexadecimal (`0x36`, ou só `36` nas tabelas);
- posições contadas a partir de **0**;
- "CK" é o byte de checksum (ver [Checksum](#checksum)).

---

## 1. Conexão

- A central é o **cliente TCP**. Ela conecta no IP e na porta configurados como destino 1
  (o "IP do Active Net" no programador).
- Você é o **servidor**: escuta a porta, aceita a conexão e responde.
- Se a conexão cair ou você não responder, a central tenta de novo sozinha. Na prática ela
  volta em 1–2 minutos.
- A mesma conexão TCP carrega tudo: identificação, eventos, status e comandos.

Sequência típica:

```
central → servidor   0x21 …  (identificação, 30 bytes)
servidor → central   0x2B    (ACK da identificação)
servidor → central   B3 36 00 00 00 00 00 85   (pede status)
central → servidor   0x36 …  (status, 66 bytes)
…
central → servidor   0x24 …  (evento Contact ID, 16 bytes)   ← quando algo acontece
servidor → central   40 05   (ACK do evento)
```

---

## 2. Identificação, 30 bytes (`0x21`)

Primeira coisa que a central manda ao conectar.

| Posição | Exemplo | Significado |
|---|---|---|
| 0 | `21` | tipo: identificação |
| 1–15 | `FF FF … FF` | IMEI do módulo GPRS; `FF` quando não tem |
| 16–21 | `04 91 62 xx xx xx` | **MAC** da central |
| 22–23 | `00 01` | conta da partição A |
| 24–25 | `00 02` | conta da partição B |
| 26 | `53` | desconhecido |
| 27 | `A1` | **modelo**: `A1` = Active 20 Ultra |
| 28–29 | `06 08` | desconhecido |

**Resposta:** um byte só, `2B`. Sem esse ACK a central não segue adiante.

---

## 3. Eventos Contact ID, 16 bytes (`0x24`, "$")

Quando acontece algo (armou, desarmou, disparou, bateria fraca…), a central manda um
evento no formato **Contact ID**, em ASCII:

```
 $   0001   3407   01   099   C   0x10
 │   │      │      │    │     │   └─ terminador
 │   │      │      │    │     └───── checksum do evento (1 caractere; algoritmo desconhecido)
 │   │      │      │    └─────────── zona ou usuário (3 dígitos)
 │   │      │      └──────────────── partição (01 = A, 02 = B)
 │   │      └─────────────────────── Q + EEE: qualificador + código do evento
 │   └────────────────────────────── conta (4 dígitos)
 └────────────────────────────────── 0x24
```

| Posição | Tamanho | Campo |
|---|---|---|
| 0 | 1 | `24` |
| 1–4 | 4 | conta (ASCII) |
| 5 | 1 | **Q**: `1` = novo evento / desarme, `3` = restauração / arme |
| 6–8 | 3 | **EEE**: código do evento |
| 9–10 | 2 | partição |
| 11–13 | 3 | zona (eventos de zona) ou usuário (arme/desarme) |
| 14 | 1 | checksum do evento (não precisa validar para funcionar) |
| 15 | 1 | `10` |

**Resposta:** `40 05`. Sem ela a central reenvia o evento.

### Eventos que vi na prática

| Q+EEE | O que é |
|---|---|
| `3407` / `1407` | armou / desarmou **remotamente** (app, PC, comando) |
| `3401` / `1401` | armou / desarmou **por usuário** (teclado, controle) |
| `3403` / `1403` | arme / desarme automático |
| `3409` / `1409` | arme / desarme por *keyswitch* |
| `3441` | armou em modo "em casa" (*stay*) |
| `1130` / `3130` | **alarme disparou** / alarme restaurado |
| `1570` / `3570` | **zona inibida** (*bypass*) / inibição removida. A zona vem nos bytes 11–13 |
| `1384` / `3384` | **bateria fraca** de sensor sem fio / bateria normalizou |

O usuário `099` aparece em comandos remotos (ex.: desarme mandado pelo seu servidor).

Os códigos seguem o padrão Contact ID da indústria. Uma tabela completa de "EEE" de
qualquer referência Contact ID serve.

---

## 4. Status, 66 bytes (`0x36`)

O pacote mais útil: **estado das partições e de cada zona**. A central **só manda quando
você pede** (ver [comandos](#5-comandos-b3-36)). Não chega sozinho.

| Posição | Exemplo | Significado |
|---|---|---|
| 0 | `36` | tipo: status |
| 1 | `A1` | modelo (igual à identificação) |
| 2 | `02` | desconhecido |
| 3–5 | `05 18 46` | **hora** em BCD: 05:18:46 |
| 6–8 | `20 12 26` | **data** em BCD: 20/12/26 |
| 9–26 | … | desconhecido (contadores? eletrificador? PGMs?) |
| 27 | `01` | **partição A**: `01` desarmada, `02` armada |
| 28 | `01` | **partição B**: `01` desarmada, `02` armada |
| 29–30 | `01 01` | desconhecido (provavelmente partições C/D em centrais maiores) |
| 31–52 | `88 88 88 85 …` | **zonas 1 a 22**, 1 byte por zona |
| 53–64 | … | desconhecido |
| 65 | `13` | **CK** (XOR dos bytes 0–64) |

### O byte de cada zona

- `00` = **zona desabilitada** (não cadastrada).
- O **nibble de baixo** (os 4 bits da direita) é o estado:

| Nibble | Estado |
|---|---|
| `8` | fechada / normal |
| `7` | **aberta** |
| `5` | fechada, mas com **bateria fraca** |
| `2` | **disparada** |

- O nibble de cima veio sempre `8` nas zonas habilitadas que observei. Significado exato:
  desconhecido.

Exemplo real (zonas 1–10 habilitadas, zona 4 com bateria fraca):

```
posição: 31 32 33 34 35 36 37 38 39 40 41 …
byte:    88 88 88 85 88 88 88 88 88 88 00 …
zona:     1  2  3  4  5  6  7  8  9 10 11
```

> A numeração das zonas é a da central. **Os nomes cadastrados nela podem não bater com a
> porta real.** Confirme abrindo uma porta de cada vez e vendo qual byte muda.

---

## 5. Comandos (`B3 36`)

Todos os comandos que usei têm o mesmo formato, 8 bytes:

```
B3 36 AA PP 00 00 00 CK
```

| Byte | Significado |
|---|---|
| `B3 36` | cabeçalho do comando |
| `AA` | ação: `00` = só status, `01` = **armar**, `02` = **desarmar** |
| `PP` | partição: `01` = A, `02` = B (`00` com a ação de status) |
| `00 00 00` | sempre zero nos meus testes |
| `CK` | XOR dos 7 bytes anteriores |

Comandos prontos:

| Comando | Bytes |
|---|---|
| Só status (seguro) | `B3 36 00 00 00 00 00 85` |
| Armar A | `B3 36 01 01 00 00 00 85` |
| Armar B | `B3 36 01 02 00 00 00 86` |
| Desarmar A | `B3 36 02 01 00 00 00 86` |
| Desarmar B | `B3 36 02 02 00 00 00 85` |

**Resposta:** a central devolve o **status de 66 bytes** para qualquer um deles. Armar e
desarmar também geram o evento Contact ID correspondente (`3407` / `1407`, usuário `099`).

- **"Só status" é o jeito certo de fazer *polling*.** Pedi a cada 3 segundos por semanas,
  sem efeito colateral: não arma, não desarma, não grava evento.
- Mandar desarmar com tudo já desarmado não faz nada visível, mas **grava "Desarme via PC"
  no histórico da central.** Não use como *polling*.

### O `B3 93`

O software Active Net oficial manda periodicamente `B3 93 …`. A central responde com
**14 bytes sem informação de zona**. Serve como *keepalive*. Para status de zona, use o
`B3 36 00`.

---

## 6. Checksum

**XOR de todos os bytes anteriores.** Vale para os comandos `B3 36` e para o status de 66
bytes (testado em pacote real).

```python
def checksum(dados: bytes) -> int:
    ck = 0
    for b in dados:
        ck ^= b
    return ck

cmd = bytes([0xB3, 0x36, 0x00, 0x00, 0x00, 0x00, 0x00])
cmd += bytes([checksum(cmd)])   # → b3 36 00 00 00 00 00 85
```

O caractere de checksum dentro do evento Contact ID (posição 14) **não** é esse XOR, e eu
não descobri qual é. A central não reclama se você não validar.

---

## 7. Modo "proxy" (manter o Active Net oficial funcionando junto)

Se você quer o seu servidor **e** o software Active Net oficial, sem trocar um pelo outro:

1. A central conecta no seu servidor.
2. Ao receber a identificação (`0x21`), o servidor abre uma conexão própria com o Active
   Net (porta padrão **2034**) e repassa a identificação.
3. O ACK que o Active Net devolver vai para a central.
4. Daí em diante, o servidor repassa tudo nos dois sentidos e **lê** os pacotes no meio do
   caminho (eventos e status).
5. Os seus comandos são injetados na conexão com a central.

Se o Active Net estiver fechado, o servidor responde ele mesmo o ACK `2B` e segue em
"modo direto".

---

## 8. Outras centrais e o protocolo `0x7B`

Algumas centrais e firmwares da linha Active falam outro formato, com quadros que começam
em `0x7B` (ex.: *keepalive* `7B 05 02 4D` + CK, ACK `7B 06 01 40 01` + CK). A minha
Active 20 Ultra 5.3 **não** usa esse formato: ela só fala o descrito acima. Se a sua manda
`0x7B`, ela é de outra família de protocolo.

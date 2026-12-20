# Armadilhas (aprendidas na marra)

## 🧨 Nunca faça loop de desarmar

A história: eu estava testando portas e deixei um laço mandando **desarmar** a cada 3–4
segundos, achando que era só um jeito de ler o status. Nesse meio-tempo, alguém em casa
armou o alarme quatro vezes, pelo app e pelo teclado. **O meu script desarmou as quatro**,
segundos depois de cada uma, e ainda encheu o grupo da família de avisos de
"armado/desarmado".

- Para *polling*, use **só** `B3 36 00 00 00 00 00 85` (status puro).
- Qualquer automação que mande desarmar precisa de trava: confirmação, limite de
  frequência, nunca em laço.
- Teste comandos de armar e desarmar **com as pessoas da casa avisadas**.

## "Desarmar" como status deixa rastro

`B3 36 02 …` com o alarme já desarmado parece inofensivo, porque devolve o status e nada
muda. Mas grava **"Desarme via PC"** no histórico da central toda vez. Polling com isso
enche o histórico de lixo e esconde eventos de verdade.

## O status de zona não chega sozinho

O pacote de 66 bytes com as zonas **só vem como resposta** a um `B3 36`. Se você só
escuta, recebe eventos Contact ID (armou, disparou…), mas **não** vê porta abrindo e
fechando. Peça status de tempos em tempos: a cada 3 segundos funcionou bem.

## Nomes das zonas ≠ portas reais

Os nomes cadastrados na central estavam trocados em relação às portas físicas. O mapa
confiável saiu de **abrir uma porta de cada vez** e ver qual byte mudava no status. Faça
isso antes de criar qualquer automação.

## Dois IPs de destino

A central aceita dois destinos (IP 1 e IP 2). Com os dois preenchidos, a segunda conexão
ficava "em espera" e o comportamento ficava estranho. **Use só o IP 1.** Se quiser o Active
Net oficial junto, use o [modo proxy](protocolo.md#7-modo-proxy-manter-o-active-net-oficial-funcionando-junto).

## A central some da rede de vez em quando

De tempos em tempos ela some até do *ping*. Às vezes volta em segundos, às vezes fica
horas fora, até alguém armar ou desarmar pelo controle, quando ela volta em 1–2 minutos.

- Monitore: avise se passar de ~10 minutos sem conexão (o alarme físico continua
  funcionando, mas o seu sistema fica cego).
- Para forçar uma reconexão (ex.: depois de reiniciar o seu servidor), derrube a conexão
  TCP dela. No Linux: `ss -K dst <ip-da-central>`.

## O Programador JFL não conecta ("conexão recusada", erro 10061)

Na minha central, a porta de "modo servidor" (onde o programador tenta conectar direto)
fica **fechada**. O programador só conectou com o **Active Net aberto no PC** e a central
chegando até ele. Se você usa o modo proxy, o proxy precisa estar ativo, e ele só liga
quando a central reconecta.

## Zona inibida não é defeito

O evento `1570` ("zona inibida") a cada arme pode ser proposital: quem arma inibiu
aquela zona (porta em obra, sensor esperando bateria…). Não trate como falha
automaticamente. E lembre que **zona inibida = entrada desprotegida** enquanto o alarme
estiver armado.

## Bateria: só "ok" ou "fraca"

Não existe porcentagem, nem no app oficial. As duas fontes que funcionam:
- o evento `1384` / `3384`;
- o nibble `5` da zona no status de 66 bytes.

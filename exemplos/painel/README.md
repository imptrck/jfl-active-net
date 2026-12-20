# Painel do alarme (web e PC)

Uma página para ver e controlar o alarme pelo navegador do PC, do tablet ou do celular:

- estado geral (desarmado, armado, **disparado** pulsando em vermelho);
- partições A e B;
- cada zona: aberta ou fechada, movimento, **bateria fraca**;
- botões **Armar**, **Armar em casa** e **Desarmar**, com confirmação em dois toques
  (o primeiro deixa o botão amarelo por 3 s, o segundo executa).

Ele fala com o **Home Assistant**, então funciona com qualquer integração de alarme que crie
uma entidade `alarm_control_panel`. Os atributos `particao_a`, `particao_b` e
`baterias_baixas` aparecem se a sua integração expuser esses atributos; se não, a página
simplesmente não mostra.

## Rodando

1. Crie um **token de longa duração** no Home Assistant (seu perfil → Segurança) e salve
   num arquivo, por exemplo `~/.painel-alarme/ha_token.txt`.
2. Copie a configuração e edite com as suas entidades:
   ```bash
   cp config.exemplo.json config.json
   ```
3. Rode:
   ```bash
   python3 servidor.py
   ```
4. Abra `http://localhost:8099`.

### No PC, como app

Qualquer navegador baseado em Chromium abre como janela própria, sem barra:

```bash
chrome --app=http://localhost:8099
```

(no Edge, `msedge --app=...`). Dá para criar um atalho na área de trabalho com esse comando.

### No celular

Mude `"escutar"` para `"0.0.0.0"` no `config.json` e abra
`http://<ip-do-computador>:8099` no celular, **na mesma rede de casa**. No Android ou no
iPhone, "Adicionar à tela inicial" deixa com cara de app.

## Segurança

- **O token do Home Assistant fica só no servidor.** A página nunca recebe o token.
- Esse painel **arma e desarma o seu alarme**. Deixe acessível só na rede de casa ou por
  VPN (Tailscale, WireGuard…). **Nunca** abra uma porta para a internet.
- Se a sua entidade exige código, coloque em `"codigo"` no `config.json`. Lembre que isso
  significa que quem abrir o painel não vai precisar digitar o código.

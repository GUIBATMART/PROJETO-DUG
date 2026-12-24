<img src="imagens/logo_escuro.svg" alt="Dug Business" height="40">

# Dug Business — Scanner de Liquidez e POI XAUUSD

Site: https://tradedug.streamlit.app · repositório PROJETO-DUG

Projeto completo do scanner de liquidez do XAUUSD. **Nada aqui envia ordens.**

- **Indicador MT5** (`MQL5/`): liquidez → captura → CHoCH + BOS → POI → retorno ao POI com X amarelo e alerta.
- **App web** (Streamlit, https://tradedug.streamlit.app): o simulador do scanner e um agente de IA (Groq).
- **Regras da metodologia** (apostila + respostas do operador): [`docs/ESPECIFICACAO_METODOLOGIA.md`](docs/ESPECIFICACAO_METODOLOGIA.md).

## Resumo da regra principal

1. **Topo/fundo válido (padrão "N"):** perna impulsiva → retração → retomada que **quebra a estrutura**
   (candle M15 fecha além do extremo da perna 1). O extremo da retração vira liquidez:
   - na baixa, **topo de liquidez M15** (stops acima);
   - na alta, **fundo de liquidez M15** (stops abaixo).
2. Sem tamanho mínimo. Cada retração que gera quebra cria um nível novo.
3. O nível vale até ser **capturado** (o preço passa dele). A oportunidade vem depois da captura:
   CHoCH + BOS no M5 e entrada no retorno ao POI.

Só usa velas fechadas: o que é marcado não muda depois (sem repintura).

## App web: abas (na barra lateral)

**Scanner de Liquidez**
- O simulador do scanner, igual ao site publicado: gráfico M1/M5/M15 (arrastar, pinça/roda para zoom),
  níveis, CHoCH/BOS, POI, X amarelo no retorno, replay, setups, alertas e parâmetros.
- Só **dados reais**: abre com as velas de 1 minuto do ouro futuro GC=F no Yahoo Finance (últimos 7 dias;
  se o M1 não vier, usa M5 ou M15). Pode diferir alguns dólares do XAUUSD da corretora.
  **Atualizar dados reais** busca as velas mais novas.
- O último dado real que deu certo fica **salvo** (no servidor, em `dados_salvos/`, e no navegador do aparelho).
  Se o Yahoo falhar, o app mostra esse último dado com um aviso, em vez de ficar em branco.
- A lua no canto de cima à direita troca o site entre escuro e claro (abre sempre no escuro).

**Assistente Dug Business** (página própria)
- Chat com o Analista de Liquidez sobre os topos e fundos válidos M15 (dados reais do Yahoo, velas M15).
- **Analisar com IA:** um time de agentes (notícias do ouro + analista de liquidez) explica o cenário.

Dados: só reais, do Yahoo Finance (ouro futuro **GC=F**). O app não usa dados inventados.

## Publicar no Streamlit Community Cloud

1. https://share.streamlit.io → **Create app → Deploy a public app from GitHub**.
2. Repository `GUIBATMART/PROJETO-DUG` · Branch `main` · Main file path `streamlit_app.py`.
3. **Advanced settings → Secrets**:
   ```
   GROQ_API_KEY = "sua_chave_aqui"
   GROQ_API_KEY_2 = "segunda_chave_opcional"
   GROQ_MODEL = "openai/gpt-oss-120b"
   ```
   Pode ter até 9 chaves (`GROQ_API_KEY`, `GROQ_API_KEY_2` … `GROQ_API_KEY_9`). Quando uma bate no limite
   da Groq, o assistente passa sozinho para a próxima. A barra lateral do assistente mostra quantas chaves achou.
4. **Deploy**. Para mudar os Secrets depois: no app, **Manage app → ⋮ → Settings → Secrets**.

## Rodar no computador

```
pip install -r requirements.txt
cp .env.example .env        # coloque a GROQ_API_KEY no .env
streamlit run streamlit_app.py
```

## Arquivos

| Arquivo | O que é |
|---|---|
| `streamlit_app.py` | entrada do app: monta as abas |
| `paginas/scanner.py` | aba Scanner de Liquidez (o simulador) |
| `grafico/simulador.html` | o simulador (cópia do site publicado) |
| `grafico_simulador.py` | coloca o simulador direto na página, sem iframe |
| `paginas/agente.py` | aba Assistente Dug Business (chat e análise) |
| `comum.py` | dados, gráfico e contexto compartilhados |
| `agentes.py` | agentes de IA (phidata + Groq) e a metodologia |
| `liq_engine.py` | motor: estrutura, quebras e topos/fundos válidos (mesmas regras do indicador MT5) |
| `requirements.txt` | dependências |
| `.env.example` | modelo do `.env` (nunca suba o `.env` para o GitHub) |
| `MQL5/Indicators/LiquidityPOIScanner/` | indicador MT5 (detalhes abaixo) |
| `imagens/` | logo Dug Business (escuro/claro) e ícone do site |
| `tema.py` | modo escuro/claro do site inteiro (abre no escuro) |
| `docs/ESPECIFICACAO_METODOLOGIA.md` | todas as regras combinadas, decisões e pendências |

## Avisos

- O plano grátis da Groq limita os tokens por minuto. Se aparecer "limite de uso", espere 1 minuto.
- GC=F é ouro futuro: pode diferir alguns dólares do XAUUSD da corretora. Para o preço exato, use o CSV do MT5.
- Ferramenta de análise, não é recomendação de investimento.

# Indicador MT5

Versão atual: **0.4 — Etapas 1 a 5**.

### Estrutura

```
MQL5/Indicators/LiquidityPOIScanner/
├── LiquidityPOIScanner.mq5      ← indicador principal (inputs, ciclo, alertas, painel, CSV)
└── LiqScanner/
    ├── Types.mqh                ← tipos compartilhados (níveis, eventos, swings, quebras, setups)
    ├── Swings.mqh               ← fractais e ATR
    ├── Structure.mqh            ← swing de qualidade, tendência, CHoCH/BOS (usado no M15 e no M5)
    ├── Liquidity.mqh            ← ETAPAS 1 e 2: liquidez e captura (M15)
    ├── Setups.mqh               ← ETAPAS 3, 4 e 5: CHoCH + BOS, POI, retorno (M5 / M1)
    ├── Draw.mqh                 ← desenho no gráfico
    └── Alerts.mqh               ← notificações (grava a fila do Discord/Telegram)
MQL5/Experts/LiquidityPOIScanner/
└── LiqScannerAvisos.mq5         ← EA que envia a fila para o Discord/Telegram (não opera)
```

### Instalação

1. No MT5: **Arquivo → Abrir pasta de dados**.
2. Copie a pasta `MQL5/Indicators/LiquidityPOIScanner` para `MQL5/Indicators/` (mantendo a subpasta `LiqScanner`).
3. Abra `LiquidityPOIScanner.mq5` no MetaEditor e compile (F7).
4. Arraste o indicador para um gráfico de XAUUSD. Ele funciona em qualquer TF do gráfico: a liquidez é calculada no M15, a estrutura/POI no M5 e o retorno no M1 (configurável). Recomendado: gráfico M5 ou M1.

### Como a lógica funciona

O motor percorre as velas **fechadas** do TF de contexto em ordem cronológica, como se
estivesse ao vivo. Nenhuma decisão usa a vela em formação nem velas futuras, então o que
aparece marcado não muda depois (sem repintura).

#### Etapa 1 — Liquidez

- **Topo/fundo válido (padrão "N", liquidez principal):** perna impulsiva → retração → retomada que
  **quebra a estrutura** (candle M15 fecha além do extremo da perna 1). O extremo da retração (pavio)
  vira **topo de liquidez M15** (na baixa) ou **fundo de liquidez M15** (na alta) no fechamento da vela
  da quebra. Sem tamanho mínimo; cada retração que gera quebra cria um nível novo; o nível vale até ser
  capturado e depois sai de cena. Alertas: "válido formado" e "captura do válido". Setups que nascem
  dessa captura ganham +1 na nota (`InpOnlyValidSetups` deixa só eles).

- **Swing de qualidade [p489] (padrão):** um topo só é confirmado quando uma vela posterior perde a mínima da vela que fez a máxima (fundo: espelhado). Com `InpSwingMode = fractal` volta ao fractal simples `SwingLeft`/`SwingRight`.
- **Topos/Fundos nivelados (EQH/EQL):** dois ou mais swings cujos preços cabem dentro da **tolerância** (padrão: 10% do ATR(14) do M15), separados por `MinBarsBetween`..`MaxBarsBetween` velas, **sem que o nível tenha sido rompido entre eles**. A zona desenhada vai do toque mais interno ao mais externo; a linha fica no mais externo (onde estão os stops).
- **Topo/Fundo expressivo:** swing que domina uma janela maior (`MajorLeft` / `MajorRight`, padrão 20/8 velas). Só é marcado depois que as velas da direita fecham.
- Um nível que fica `MaxAgeBars` velas sem novo toque **expira**.

#### Modelo de POI "estrutura 1-2-3" (opção, v0.5)

Regras enviadas pelo Cleverson em 20/12/2026 (detalhes em `docs/ESPECIFICACAO_METODOLOGIA.md`, seção 12).
Liga com `InpPoiModel = Estrutura 1-2-3` no MT5 ou "Modelo de POI" no simulador. Depois da captura no M15,
no M1/M2/M5 (compra; venda é o espelho):

1. topo 1 → fundo 2 → topo 3 acima do 1;
2. a correção passa do fundo 2 (o pavio basta);
3. uma vela **fecha** acima do topo 3;
4. POI = caixa do topo 3 até a mínima da correção; X amarelo no primeiro toque; stop além da mínima;
5. invalida se uma vela fechar além da caixa; dois padrões da mesma direção não se encavalam.

#### Etapa 2 — Captura de liquidez

Quando uma vela fechada ultrapassa um nível ativo (EQH/EQL ou expressivo):

| Situação | Estado | Desenho |
|---|---|---|
| Pavio além do nível, **fechamento de volta** | Capturada (pavio) | linha cinza pontilhada + seta magenta |
| **Fechamento além** do nível | Capturada (fechamento) | idem, texto diferente |

As duas são capturas. A distinção fica registrada para a Etapa 3 decidir o que conta como
"entrada de oferta/demanda" depois da captura.

#### Etapa 3 — CHoCH + BOS (M5)

Depois de cada captura no M15, o scanner olha a estrutura do M5:

1. **CHoCH:** primeira quebra contra a tendência do M5, na direção oposta à liquidez capturada (capturou topo → quebra para baixo). Precisa acontecer em até `MaxBarsToChoch` velas M5.
2. **BOS:** quebra seguinte, na mesma direção, confirmando o CHoCH, em até `MaxBarsToBos` velas. Se vier uma quebra contrária antes, ou o preço passar do extremo da captura, o setup é descartado.

Quebra = **fechamento** além do nível (pavio não conta [p482]):
- **Q1:** fechou além do pavio do topo/fundo → quebra forte.
- **Q2:** fechou além só do corpo → quebra válida, mais fraca (aparece como "(corpo)" no gráfico).

#### Etapa 4 — POI (M5)

- **Bloco** = última vela contrária antes da impulsão que fez o BOS [p391]. A zona vai da borda **proximal** (abertura/máxima do lado do preço) até a **distal** (extremo, incluindo a ponta da impulsão).
- **Premium/discount:** POI de venda precisa estar acima dos 50% da perna; de compra, abaixo (`RequirePremium`).
- O POI só existe depois do fechamento da vela do BOS **e** do fechamento da vela M15 da captura (nada de olhar o futuro).

#### Etapa 5 — Retorno ao POI (M1)

- No **primeiro toque** de uma vela M1 fechada na borda proximal aparece o **X amarelo** e dispara o alerta.
- O POI é **invalidado** se vier quebra contrária no M5 antes do toque, e **expira** após `PoiExpiryMin` minutos.

#### Nota do setup

| Item | Pontos |
|---|---|
| Liquidez a favor da tendência do M15 | +1 (contra: −1, não descarta) |
| Captura expressiva (≥ 0,25 × ATR) | +1 |
| Liquidez com 3+ toques | +1 |
| Liquidez é topo/fundo válido ("N") | +1 |
| CHoCH Q1 | +1 |
| BOS Q1 | +1 |
| Imbalance/FVG na impulsão | +1 |

Nota: **A+** ≥ 5, **A** ≥ 3, **B** abaixo. `MinScoreAlert` filtra os alertas.

### Parâmetros principais

| Parâmetro | Padrão | Observação |
|---|---|---|
| TF contexto / setup / entrada | M15 / M5 / M1 | |
| Velas analisadas | 2000 M15 / 4000 M5 | o M1 cobre o mesmo período (até 60 000 velas) |
| Swings | qualidade | ou fractal 3/3 |
| Tolerância EQH/EQL | ATR × 0,10 | ou pontos fixos (`InpTolPoints`; confira os dígitos da corretora) |
| Expressivo | 20 / 8 | |
| Entre toques | 3 a 150 velas | |
| Captura → CHoCH / CHoCH → BOS | 36 / 48 velas M5 | |
| Bloco | última vela contrária | ou grupo de velas contrárias |
| Expiração do POI | 360 min | |
| Modelo de POI (`InpPoiModel`) | CHoCH + BOS | ou **estrutura 1-2-3** (Cleverson) |
| 1-2-3: tempo gráfico (`InpTF123`) | M1 | M1, M2 ou M5 |
| 1-2-3: janela (`InpMax123Bars`) | 120 velas | da captura até a quebra do 3 |

### Alertas

- Padrão: alerta **topo/fundo válido formado**, **captura do válido** e **retorno ao POI** (X amarelo). Opcionais: POI armado, outras capturas, EQH/EQL formado.
- Push no celular: ative `Notificação no celular` e configure o MetaQuotes ID em *Ferramentas → Opções → Notificações*.
- Recalcula no fechamento de cada vela M1. Alerta só eventos que acabaram de acontecer; **nunca** alerta histórico ao carregar o indicador.

### Avisos no Discord, Telegram e/ou e-mail (Etapa 6)

No MT5 o indicador não pode acessar a internet. Por isso: o indicador grava cada alerta numa fila
(`MQL5/Files/LiqScanner_avisos.txt`) e o EA **`LiqScannerAvisos`** lê a fila e envia.
O EA **não opera**: não tem nenhuma função de ordem.

**1. Pegar o endereço de destino**
- **Discord:** no seu servidor, clique na engrenagem do canal → **Integrações → Webhooks → Novo webhook → Copiar URL do webhook**.
- **Telegram:** no Telegram, fale com **@BotFather** → `/newbot` → copie o **token**. Mande qualquer mensagem
  para o seu bot e pegue o **chat ID** abrindo `https://api.telegram.org/bot<TOKEN>/getUpdates` no navegador
  (campo `"chat":{"id": ...}`).

- **E-mail:** usa o envio de e-mail do próprio MT5 (veja o passo 2b). Com Gmail, crie uma **senha de app**
  em *Conta Google → Segurança → Verificação em duas etapas → Senhas de app* (a senha normal não funciona).

**2. Liberar a internet no MT5**
- **Ferramentas → Opções → Expert Advisors → Permitir WebRequest para as URLs listadas** e adicione
  `https://discord.com` e/ou `https://api.telegram.org`.

**2b. Configurar o e-mail no MT5** (só se for usar e-mail)
- **Ferramentas → Opções → E-mail**: marque **Habilitar** e preencha:
  - Servidor SMTP: `smtp.gmail.com:465` (Gmail) — ou o do seu provedor;
  - Login: seu e-mail; Senha: a **senha de app**;
  - De: seu e-mail; Para: o e-mail que vai receber os alertas.
- Clique em **Teste**: tem que chegar um e-mail. Se não chegar, o EA também não vai conseguir.

**3. Instalar o EA**
- Copie `MQL5/Experts/LiquidityPOIScanner/LiqScannerAvisos.mq5` para a pasta `MQL5/Experts/` do MT5 e compile (F7).
- Arraste o EA para **outro gráfico** (o EA e o indicador não precisam estar no mesmo) e cole o webhook e/ou
  o token + chat ID e/ou ponha `Mandar por e-mail` = **true**. Ative **Algo Trading** (o botão só libera o EA rodar; ele não manda ordens).
- Ao iniciar ele manda uma **mensagem de teste**. Se não chegar, veja a aba **Experts** do MT5.

**4. Ligar no indicador**
- Nas entradas do `LiquidityPOIScanner`, grupo **Alertas**: `Enviar para Discord/Telegram/e-mail` = **true**.
- No e-mail, alertas que chegam juntos vão num e-mail só (no máximo um a cada 15 s, ajustável).
- Os alertas que vão para lá são os mesmos da janela de alerta (válido formado, captura do válido, X amarelo…).

Cuidados: o webhook, o token e a senha de app do e-mail são **senhas**. Não poste em lugar público nem suba para o GitHub.
O MT5 precisa ficar aberto (no PC ou numa VPS) para os avisos saírem.

### Validação com operações reais

Ative **Gravar eventos em CSV**. Em `MQL5/Files/`:
- `LiqScanner_XAUUSD_M15.csv`: eventos de liquidez (EQH/EQL, expressivos, capturas);
- `LiqScanner_XAUUSD_setups.csv`: cada setup com captura, CHoCH, BOS, zona do POI, nota, estado e horário do X.

Compare com suas operações reais para calibrar os parâmetros.

### Limitações conhecidas desta versão

- O código ainda não foi compilado no MetaEditor (foi escrito fora do Windows). Se aparecer erro de compilação, envie a mensagem que corrigimos.
- A linha do nível começa no primeiro toque, mas o nível só passa a existir para o scanner na vela em que foi confirmado. Os alertas respeitam isso; visualmente, no histórico, lembre-se do atraso de confirmação.
- Máximas e mínimas diárias, semanais e de sessão ainda não estão incluídas.
- O POI ainda não é refinado no M1 [p496]; o X marca o toque no bloco do M5.
- Ainda não pontua: divergência de IFR, inducement, "POI sobre suporte/resistência" [p704].
- Recalcula tudo a cada vela M1 fechada; em VPS fraca reduza `InpLookbackSetup`.

# Pendências

- **Captura com fechamento além do nível:** pergunta enviada ao Cleverson (captura ou rompimento?).
  Até a resposta, o app e o indicador aceitam os dois jeitos e marcam qual foi (pavio / fechou além).
- **Avisos fora do MT5:** EA `LiqScannerAvisos` pronto para Discord e Telegram (ainda não compilado/testado no MT5).
  E-mail adicionado na v0.20 do EA (usa o e-mail configurado no MT5).

# Roadmap

- [x] Etapa 1: liquidez (topo/fundo válido "N", EQH/EQL, topos/fundos expressivos)
- [x] Etapa 2: captura de liquidez
- [x] Etapa 3: CHoCH + BOS por fechamento (Q1/Q2) no M5
- [x] Etapa 4: POI (bloco de origem) com premium/discount e nota
- [x] Etapa 5: retorno ao POI: X amarelo + alerta
- [ ] Refino do POI no M1, inducement, divergência
- [x] App web com o simulador e o agente de IA (tradedug.streamlit.app)
- [x] Etapa 6: avisos no Discord/Telegram (EA `LiqScannerAvisos`; falta testar no MT5)
- [ ] Dashboard e estatísticas
- [ ] Liquidez de sessão / diária / semanal

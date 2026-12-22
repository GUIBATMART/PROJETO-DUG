# Especificação — da apostila "ET completa" para regras do scanner

Fonte: `ET_completa.pdf` (721 slides). Números entre colchetes, como **[p706]**, são a página do PDF.
Este documento traduz cada conceito do material em uma regra que o código consegue testar,
separando o que é **obrigatório** do que é **confluência** (aumenta a nota do sinal).

---

## 0. Mapa do material

| Páginas | Conteúdo | Uso no scanner |
|---|---|---|
| 1–82 | Mentalidade, gestão de risco, plano de trading | nenhum (stop barato XAUUSD: até 300 pips [p81]) |
| 83–235 | Mercado, leilão, VSA (volume, spread, absorção) | futuro (volume de tick como confluência) |
| 236–358 | Wyckoff: acumulação/distribuição, Spring/UTAD, fases | conceito de captura e teste |
| 359–506 | **SMC/ICT: Order Block, BOS, CHoCH, inducement, premium/discount** | **núcleo das Etapas 3–5** |
| 507–618 | Elliott | não usado |
| 619–695 | RSI, padrões, Volume Profile (vários slides repetidos) | RSI = confluência |
| 696–720 | **Checklists operacionais (Modelos #1, #2, #3)** | **define o fluxo do scanner** |

## 1. Qual modelo o scanner implementa

O fluxo descrito no projeto (liquidez → captura → oferta/demanda → quebra → POI → retorno)
corresponde quase exatamente ao **Modelo #1** [p705]:

1. Encontrar a liquidez nítida
2. Captura de liquidez expressiva
3. Divergência no RSI na captura *(confluência, não obrigatória [p710])*
4. Entrada de interesse contrário com **CHoCH**
5. Ponto de entrada nítido (Order Block / 50%) e risco × retorno

O **Modelo #2** [p696] (OB forte → criação de liquidez antes da mitigação → entrada no início ou nos 50% do bloco)
e o **Modelo #3** [p701] (CHoCH de indução → zona abaixo/acima dos 50% → a favor da última captura → inválido sobre S/R)
entram como **critérios de qualidade do POI** (Etapa 4) e podem virar modos separados depois.

> ⚠️ **Terminologia:** no projeto está escrito "BOS" depois da captura. No material, a primeira quebra
> contra o movimento que capturou é um **CHoCH** [p422, p711]; **BOS** é a quebra a favor do fluxo
> (continuação) [p413–417], e o material sugere um BOS confirmando o CHoCH [p434] com dois pontos
> de entrada possíveis [p435]. Ver decisão D1.

---

## 2. Etapa 1 — Liquidez (M15)

### 2.1 Tipos de liquidez [p706–708]

| Tipo | Definição no material | Regra no código | Status v0.2 |
|---|---|---|---|
| **EQH / EQL** | topos/fundos nivelados; "quanto mais nítido melhor" | ≥2 swings dentro da tolerância, nível intacto entre eles; nota sobe com nº de toques | ✅ feito |
| **BSL / SSL** | topo/fundo extremo de onde saiu o movimento forte | swing que originou uma perna que rompeu estrutura | ≈ "expressivo" (aproximação por janela) |
| **SH / SL** | topos de baixa / fundos de alta deixados nos retrocessos da tendência | último fundo válido em alta (que gerou BOS); último topo válido em baixa | ❌ falta (depende do motor de estrutura) |

### 2.2 Qualidade conforme a tendência [p459, p644]

- Em **tendência de alta**, a liquidez boa está nos **fundos** (abaixo dos pullbacks); liquidez em topo é "não tão boa".
- Em **tendência de baixa**, a boa está nos **topos**.
- Fundos/topos que **começam a nivelar** acumulam ainda mais liquidez [p644].

→ O scanner precisa saber a tendência (motor de estrutura da Etapa 3) para dar nota à liquidez.
Regra: `liquidez a favor` = SSL em alta / BSL em baixa → nota maior.

### 2.3 Swing de qualidade [p488–489]

> "Retrocessos de qualidade são aqueles que capturam a liquidez abaixo dos mínimos ou acima dos máximos;
> fora isso, consideramos como um movimento só. Para isso o retrocesso deve **perder a mínima do último
> candle que criou a última máxima**."

Isso é uma regra objetiva e diferente do fractal (N velas de cada lado) da v0.2:

```
Em perna de alta, com máxima atual H criada pelo candle k:
  um topo só fica confirmado quando algum candle posterior fizer low < low[k].
  Enquanto isso não acontecer, novas máximas apenas estendem a mesma perna.
(espelhado para a baixa)
```

### 2.4 Topo/fundo válido (significativo) [p423]

> "É aquele deixado antes de uma renovação de estrutura… o fundo ou topo deixado antes da realização do BOS."

```
Em alta: quando o preço faz BOS (fecha acima do último topo válido),
         o fundo mais baixo entre esse topo e o BOS vira o "fundo válido" (proteção).
Perder o fundo válido = CHoCH de baixa.
```

---

## 3. Etapa 2 — Captura de liquidez

| Critério | Fonte | Regra |
|---|---|---|
| Ultrapassar o nível | [p643] stops ficam além de todo topo/fundo | `high > nível` (topos) — ✅ v0.2 |
| **Pavio x fechamento** | Spring/UTAD exigem fechamento além [p315]; em SMC um BOS só por pavio "pode ser captura" [p482] | classificar os dois — ✅ v0.2 |
| **Captura expressiva x sutil** | [p709] expressiva = "CHoCH **em posição** de captura" (genuíno); sutil = "CHoCH **após** a captura" (possível, inferior) | profundidade além do nível ≥ X·ATR **e** CHoCH acontecendo com o preço ainda na região da captura |
| Retorno rápido | [p301] "é importante que os preços retornem relativamente rápido" | nº de velas até fechar de volta do lado de dentro ≤ N |
| Divergência RSI | [p710] preço renova, RSI não | confluência opcional |
| Captura a favor da tendência maior | [p427, p703] "a favor da última captura de liquidez melhor" | confluência |

---

## 4. Etapa 3 — Oferta/Demanda e quebra de estrutura (M5)

### 4.1 Quebra (CHoCH / BOS) — 3 qualidades [p413–415, p424–426]

| Nível | Definição | Uso |
|---|---|---|
| **Q1** | fechamento além do **pavio** do topo/fundo válido | melhor — aceito |
| **Q2** | fechamento além do **fechamento** do topo/fundo, sem passar o pavio | bom — aceito |
| **Q3** | só **pavio** além, nenhum fechamento | pior — **rejeitado** (pode ser captura [p482]) |

Isso bate com "confirmação pelo fechamento do corpo" do projeto: aceitar Q1 e Q2, com Q1 valendo mais.

### 4.2 Intenção (deslocamento) [p418, p431, p702]

> "Se a impulsão que quebra o CHoCH mostrar interesse, **candles mais cheios, direcional, ineficiência**, deixará o cenário melhor."

Regras mensuráveis para a perna que quebra:
- corpo/range médio das velas da perna ≥ `X` (ex.: 0,6);
- amplitude da perna ≥ `k` × ATR;
- existência de **FVG/ineficiência** na perna (gap entre máxima da vela i‑1 e mínima da vela i+1) [p409, p432];
- CHoCH **sem ineficiência** = configuração possivelmente ruim [p470].

### 4.3 Sinais de alerta (invalidação)

- CHoCH cujo movimento **parou em cima de um suporte/resistência** = bandeira vermelha [p586].
- Zona de compra **sobre uma resistência** (ou de venda sobre suporte) não é válida [p701 item 4, p704].
- CHoCH antes de mitigar um bloco de TF maior pode ser **inducement** (CHoCH falso) [p428–429, p500].

---

## 5. Etapa 4 — POI (M5, refino M1)

### 5.1 O que é o bloco

| Tipo | Definição | Fonte |
|---|---|---|
| OB clássico | última vela contrária antes do impulso que quebrou estrutura (pode ser doji/absorção) | [p391] |
| OB engolfado | se a última vela contrária for muito extensa, usar a vela antes do "engolfo" | [p392] |
| Wick OB | pavios ≥ 2× o corpo; o bloco é o pavio da **primeira** vela do impulso | [p473] |
| BTS / STB | vela cheia repentina que rompe a mín./máx. da anterior e é ignorada em seguida; ideal após forte captura | [p491] |
| Fair Value OB | FVG no meio do impulso | [p406] |

### 5.2 O que valida o bloco como POI (obrigatórios)

1. **Efeito:** o impulso que saiu do bloco **rompeu estrutura** (CHoCH/BOS Q1–Q2) [p363, p416].
2. **Contexto de liquidez:** o bloco está na região que **limpou a liquidez** (ou muito perto dela) [p371–374]. É a própria definição de POI no material: *"região que limpou toda a liquidez e costuma dar direcionamento"* [p371].
3. **Localização em desconto:** para compra, abaixo dos 50% da última impulsão (acima para venda) [p350, p701, p712].

### 5.3 Confluências (nota)

| Confluência | Fonte |
|---|---|
| Deixou **ineficiência** após o bloco | [p409, p697] |
| OB engolfado | [p697] |
| **Criação de liquidez antes da mitigação** (EQL/EQH se formando acima do bloco de compra) | Modelo #2 [p698–699], [p401, p647] |
| Características de BTS/STB | [p411, p491] |
| A favor do fluxo do TF maior | [p370, p427, p496] |
| Bloco de TF maior contém o bloco refinado (M1 dentro do M5) | [p429, p496] |
| Divergência no RSI na captura | [p710] |

### 5.4 Inducement (rebaixa a nota ou aponta outro POI)

- FVG/bloco **mal posicionado** (acima dos 50% numa compra) costuma ser inducement [p408].
- Se há **outra ineficiência com outro bloco mais abaixo**, o mais próximo tende a ser inducement e o mais distante, o melhor [p410].

---

## 6. Etapa 5 — Retorno ao POI e alerta

| Regra | Fonte |
|---|---|
| Mitigação costuma acontecer **ao tocar** o bloco ou por volta dos **50% do bloco** | [p385] |
| Entrar no toque se o risco já for pequeno; senão nos 50% | [p386, p700] |
| Stop além do extremo da captura | [p354] |
| Aproximações ao bloco geram sweep (liquidez) e confirmam a mitigação | [p492] |
| Marcador **amarelo** no ponto de entrada (os slides usam esse mesmo círculo amarelo) | [p458, p460, p491] |

**Invalidação do POI:** vela fecha além do bloco (do lado do stop), ou o preço forma nova estrutura contrária antes de voltar, ou o POI expira por tempo.

---

## 7. Pontuação proposta (para ser calibrada com operações reais)

```
OBRIGATÓRIO (se faltar, não há sinal)
  [Etapa 2] captura de liquidez nítida (EQH/EQL, BSL/SSL, SH/SL)
  [Etapa 3] CHoCH de qualidade Q1 ou Q2 na direção oposta à captura
  [Etapa 4] OB/POI na origem do impulso, em desconto (≤50% da impulsão)
  [Etapa 4] POI não está em cima de S/R contrário

CONFLUÊNCIAS (+1 cada; A+ ≥ 4, A = 2–3, B = 0–1)
  captura expressiva (CHoCH em posição de captura)
  quebra Q1 (fechamento além do pavio)
  ineficiência (FVG) na perna do CHoCH
  liquidez a favor da tendência (SSL em alta / BSL em baixa)
  EQH/EQL com 3+ toques
  divergência RSI na captura
  liquidez criada antes da mitigação
  BOS de confirmação após o CHoCH
```

---

## 8. Ajustes recomendados na v0.2 (Etapas 1–2)

1. **Swing pela regra do material** [p489] em vez do fractal fixo, ou os dois como opção (manter fractal para comparação).
2. Adicionar **SH/SL** (fundos válidos da tendência) e renomear "expressivo" para **BSL/SSL**.
3. Dar **nota à liquidez pela tendência** [p459] depois que o motor de estrutura existir.
4. Medir **profundidade** e **tempo de retorno** da captura (para "expressiva x sutil").

## 9. Decisões (respondidas pelo operador)

- **D1 — CHoCH ou BOS?** → **CHoCH + BOS.** O POI só é armado depois do BOS que confirma o CHoCH.
- **D2 — Qual modelo primeiro?** → Modelo #1 (fluxo do projeto). #2/#3 ficam como modos futuros.
- **D3 — Onde marca o X amarelo?** → **No primeiro toque no bloco** (borda proximal).
- **D4 — Liquidez contra a tendência** → **não é descartada, recebe nota menor** (−1 na pontuação).
- **D5 — Qual vela é o OB** quando há várias velas contrárias seguidas → padrão do material [p391]:
  **só a última vela contrária** (`InpObMode = OB_LAST_CANDLE`). A opção `OB_CANDLE_GROUP` usa o
  grupo inteiro (zona maior, mais toques, stop maior). Pode ser trocada no input.

## 10. Topo/fundo válido — padrão "N" (validado com o operador, v0.4)

Exemplos enviados pelo operador (XAUUSD M15) e respostas:

1. **Formação:** perna impulsiva → retração → retomada. O extremo da retração (pavio) é o topo/fundo válido.
2. **Validação:** quando a perna 3 quebra a estrutura (fecha além do extremo da perna 1). Antes disso não é liquidez.
3. **Tamanho:** sem mínimo. O que conta como perna é o retrocesso de qualidade (p489).
4. **Quantidade:** cada retração que gera quebra cria um nível novo; vários podem estar ativos.
5. **Oportunidade:** vem depois da captura do topo/fundo válido (fluxo CHoCH + BOS → POI → X amarelo).
6. **Fim:** depois de capturado, o nível é deixado de lado.

Implementação: cada quebra do motor de estrutura M15 traz `originIdx` = maior máxima (quebra de baixa)
ou menor mínima (quebra de alta) entre o nível rompido e a vela da quebra. Esse é o extremo da retração.
Quebras de CHoCH também geram nível (opção `InpValidOnlyBos` para ignorá-las).

Pendente com o operador: captura com **fechamento** além do nível conta como captura ou já é rompimento?
Hoje aceita os dois e o alerta diz qual foi.

## 11. Pendências (combinadas em 18/12/2026)

- **Captura com fechamento além do nível:** pergunta enviada ao Cleverson (conta como captura ou já é
  rompimento?). Até a resposta, **mantém os dois jeitos**: o app aceita pavio e fechamento além e marca qual foi.
- **Avisos fora do MT5 (Etapa 6):** escolhido o **Discord**; o EA `LiqScannerAvisos` também aceita Telegram.
  Indicador grava a fila (`InpQueue`) → EA envia por WebRequest. Falta compilar e testar no MT5.
- **Repositório:** daqui pra frente o projeto inteiro fica só no **PROJETO-DUG** (indicador MT5, simulador,
  app Streamlit com o agente e esta especificação). O repositório Trade não recebe mais atualizações.
- **Estrutura do POI 1-2-3 (seção 12):** programada como modo a mais (12.5). Ajustar quando o Cleverson
  responder a seção 12.4. Falta compilar no MT5.

## 12. Estrutura do POI 1-2-3 (exemplos do operador, 20/12/2026)

Material: 14 prints enviados pelo Cleverson (`Nova pasta.zip`), com o título **"estrutura POI — 1, 2 ou 5 min"**.
Comentário dele: *"ele precisa identificar esses padrões, após a captura de topo ou fundo válido"* e
*"ele já tá lendo massa os topos e fundos"* (aprovou a leitura de topo/fundo válido da seção 10).

### 12.1 O padrão (compra; venda é o espelho)

1. **Topo 1 → fundo 2 → topo 3**, com o topo 3 acima do topo 1 (estrutura de alta, padrão "N").
2. **"Puxa pra baixo, quebra fundo 2":** a correção depois do topo 3 passa abaixo do fundo 2 (captura a liquidez do fundo 2).
3. **"Puxa pra cima, quebra topo 3":** o preço volta e rompe o topo 3. Aqui o padrão fica confirmado.
4. **Região de POI:** caixa que começa no topo 3 e vai **do nível do topo 3 até a mínima (pavio) da correção** que quebrou o fundo 2.
5. **Entrada:** quando o preço volta à caixa depois do rompimento do topo 3 (X amarelo no primeiro toque).

Venda: fundo 1 → topo 2 → fundo 3 (abaixo do fundo 1); a correção passa acima do topo 2; o preço rompe o fundo 3;
a caixa vai do nível do fundo 3 até a máxima da correção.

Prints que mostram o padrão: `poi compra`, `xauusd`, `venda`, `estrutura POI`, `poidemanda1/2/3`, `poioferta`,
`poioferta2`, `CHAT192` ("POI lindo"), `Captura 230502` (sem caixa).

### 12.2 Força do POI (`dug1.png`)

- **Mais forte:** POI formado logo na estrutura (a correção que capturou o fundo 2), com retorno próximo.
- **Tende a ser mais fraco:** POI na base de uma lateralização antiga, depois de uma subida longa, com retorno distante.
  Proposta: nota menor para POI longe da estrutura ou formado depois de lateralização longa.

### 12.3 Diferenças para o que o scanner faz hoje (v0.4)

| Hoje | Novo padrão |
|---|---|
| CHoCH + BOS no M5 | 1-2-3 + captura do 2 + rompimento do 3, no M1/M2/M5 |
| POI = última vela contrária (OB) | POI = região do topo 3 até o extremo da correção |
| Sem exigência de captura interna | A correção **precisa** quebrar o fundo 2 (topo 2 na venda) |

### 12.4 Perguntas para o operador (antes de programar)

1. A correção precisa **fechar** abaixo do fundo 2 ou basta o **pavio**?
2. A entrada é no toque no topo da caixa (nível do topo 3) ou nos 50% da caixa?
3. Stop além da mínima da correção (fundo da caixa)?
4. O padrão substitui o CHoCH + BOS + último candle ou entra como um **modo a mais** do scanner?
5. Ele precisa vir depois da captura de um topo/fundo válido do **M15**, ou vale sozinho no M1/M2/M5?
6. Qual tempo gráfico usar por padrão: M1, M2 ou M5? (M2 é montado juntando 2 velas de M1.)
7. O print `Captura 225931` (queda sem caixa) é exemplo de quê?

### 12.5 Implementado como modo a mais (v0.5, 20/12/2026)

O operador do projeto mandou programar já, enquanto as perguntas da 12.4 não têm resposta. Escolhas provisórias:

- Modo a mais: `InpPoiModel` (MT5) / "Modelo de POI" (simulador). O padrão continua CHoCH + BOS.
- O padrão é procurado depois de **qualquer captura** do M15 (com `InpOnlyValidSetups`, só depois de topo/fundo válido).
- Tempo gráfico padrão **M1** (M2 e M5 como opção); janela de 120 velas da captura até a quebra do 3.
- Captura do 2 por **pavio**; quebra do 3 por **fechamento**.
- Entrada no **toque no topo da caixa** (nível do 3); stop além do extremo da correção.
- Invalida se uma vela fechar além da caixa; expira em `InpPoiExpiryMin`.
- Dois padrões da mesma direção não se encavalam (o próximo começa depois da quebra do anterior).
- Nota: tendência do M15 (±1), captura expressiva, liquidez com 3+ toques, topo/fundo válido, FVG na perna da quebra,
  vela da quebra a favor (+1 cada).

## 13. POI 2027 — regras do operador (22/12/2026)

Material: `docs/exemplos_operador/poi_2027/POI2027_print.png` (desenho "POI2027" com as regras escritas) e a mensagem:
*"preciso que localize esse POI após a captura de topo válido, na pernada de baixa pós captura, mesma coisa para fundo,
pós captura de fundo válido na pernada pra cima. Preciso que localize primeiro os topos e fundos válidos e assim após a
captura dos mesmos esperar formação do POI."* Pedido final: rodar no MetaTrader 5.

### 13.1 Regras (texto do operador)

**POI de demanda (compra)**
1. Pernadas 1, 2 e 3 obrigatoriamente formam um BOS.
2. Pernada 4 obrigatoriamente faz um CHoCH.
3. Pernada 5 obrigatoriamente quebra o topo 3.
4. Todas as quebras feitas com o corpo da vela.
5. Região de POI formada pelas velas da puxada 4, compreendendo somente os pavios de baixo.

**POI de oferta (venda):** espelho — 1, 2, 3 formam BOS de baixa; a 4 faz CHoCH (passa acima do topo 2);
a 5 quebra o fundo 3; POI nos pavios de cima das velas da puxada 4.

### 13.2 Leitura (compra)

- Sequência: topo 1 → fundo 2 → topo 3, com o **corpo** de uma vela fechando acima do topo 1 (BOS).
- Puxada 4: o preço cai e uma vela **fecha** abaixo do fundo 2 (CHoCH).
- Pernada 5: o preço sobe e uma vela **fecha** acima do topo 3. O POI fica confirmado aqui.
- Caixa do POI: da **mínima da puxada 4** até o **menor corpo** das velas dessa puxada (só a região dos pavios).
- Contexto: só vale depois da **captura de um fundo válido** (M15), na pernada de alta que vem depois da captura.

### 13.3 O que muda em relação ao 1-2-3 da v0.5 (seção 12)

| v0.5 (1-2-3) | POI 2027 |
|---|---|
| Topo 3 acima do topo 1 (preço) | Topo 3 rompe o topo 1 com **fechamento** (BOS) |
| Correção captura o fundo 2 por **pavio** | Puxada 4 **fecha** abaixo do fundo 2 (CHoCH) |
| Quebra do 3 por fechamento | Igual |
| Caixa do topo 3 até a mínima da correção | Caixa **só nos pavios** da puxada 4 (bem mais estreita) |
| Depois de qualquer captura (opção só válido) | **Só** depois de captura de topo/fundo válido |

Isso responde as perguntas 1, 4 (vira o modelo principal desse tipo) e 5 da seção 12.4.

### 13.4 Perguntas que ainda faltam

1. Caixa: "pavios de baixo" é só a vela da mínima da puxada 4, ou todas as velas da puxada (da mínima até o menor corpo)?
2. Entrada no toque no topo da caixa (borda dos pavios)? Stop abaixo da mínima da 4?
3. Tempo gráfico: M1, M2 ou M5 (o título dos prints anteriores dizia "1, 2 ou 5 min")?
4. Prazo: quantas velas no máximo entre a captura do válido e a quebra do 3 (pernada 5)?
5. Invalida se uma vela fechar abaixo da mínima da 4?

### 13.5 No simulador (22/12/2026) — escolhas provisórias

Modelo "POI 2027" em Parâmetros → POI → Modelo de POI (o 1-2-3 e o CHoCH+BOS continuam como opção).

- Só depois de captura de topo/fundo **válido** do M15; procura na pernada que vem depois da captura.
- BOS do 1-2-3: uma vela entre o 1 e o 3 **fecha** além do 1. CHoCH (4): uma vela **fecha** além do 2.
  Quebra do 3 (5): uma vela **fecha** além do 3.
- Caixa: do extremo da puxada 4 até o corpo mais próximo dele entre as velas da puxada (só pavios).
- Entrada no toque na borda da caixa; stop além do extremo da 4; invalida se uma vela fechar além do extremo; expira em
  `POI expira (min)`. Tempo gráfico padrão M1 (M2/M5 como opção) e janela de 120 velas (campo "procurar até").
- No gráfico: números 1 a 5 e as linhas "BOS (1-2-3)", "CHoCH (4)" e "quebra do 3 (5)".
- MT5: fica para depois da aprovação do operador no replay (v0.6).

### 13.6 Respostas do operador (23/12/2026)

1. Caixa = **todas as velas da puxada 4**, só os pavios da mínima (demanda) / da máxima (oferta). Confirma o 13.5.
2. Entrada no **reteste da região, no começo da caixa** (borda). Confirma o 13.5.
3. **Todos os tempos gráficos (M1, M2 e M5)** — os POIs mais precisos são nesses. Agora o padrão do simulador é
   "M1+M2+M5": procura nos três e junta; se o mesmo POI aparece em mais de um (mesma direção, zonas que se cruzam e
   armados com até 2 h de diferença), fica só o do menor tempo gráfico. Cada setup mostra em qual TF foi achado.
4. Pergunta sobre invalidação não ficou clara para ele. Reformulada: "depois de formado o POI, se uma vela **fechar**
   abaixo da mínima da puxada 4 (fundo da caixa) — acima da máxima na oferta —, o POI deixa de valer?"

### 13.7 Correção da caixa (operador, 23/12/2026) — `exemplo_xauusd_m15.png`

*"Marcar todas as velas da pernada 4; no caso do POI de demanda compreender não só o corpo da vela, mas também os
pavios; a parte de cima da caixa, que é o começo da pernada 4, marcar somente o corpo da vela sem pavio."*

- Caixa (compra): **topo = corpo da primeira vela da puxada 4** (a primeira vela de baixa depois do 3; sem pavio);
  **fundo = pavio da mínima** da puxada 4. Venda: espelho (fundo no corpo da primeira vela de alta, topo no pavio da máxima).
- No exemplo dele (XAUUSD M15) o topo 3 só fica acima do topo 1 contando o **corpo** (pelo pavio o 1 é mais alto).
  Por isso, no POI 2027, os níveis 1, 2 e 3 passaram a ser medidos pelo corpo das velas, e as quebras por fechamento.
- O exemplo é em **M15**: adicionado M15 como opção de tempo gráfico (o padrão continua M1+M2+M5).
- Pergunta 4 (invalidação): mandada em PDF com desenho; resposta pendente.

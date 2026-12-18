# PROJETO DUG — Scanner de Liquidez XAUUSD com Agentes de IA

App web em Streamlit que marca os **topos e fundos válidos M15** do XAUUSD (padrão "N") e usa
agentes de IA (Groq) para analisar a liquidez e as notícias do ouro. **Não envia ordens.**

## Como funciona

1. **Topo/fundo válido (padrão "N"):** perna impulsiva → retração → retomada que **quebra a estrutura**
   (candle M15 fecha além do extremo da perna 1). O extremo da retração vira liquidez:
   - na baixa, **topo de liquidez M15** (stops acima);
   - na alta, **fundo de liquidez M15** (stops abaixo).
2. Sem tamanho mínimo. Cada retração que gera quebra cria um nível novo.
3. O nível vale até ser **capturado** (o preço passa dele). A oportunidade vem depois da captura:
   CHoCH + BOS no M5 e entrada no retorno ao POI.

Só usa velas fechadas: o que é marcado não muda depois (sem repintura).

## Abas (na barra lateral)

**Scanner de Liquidez**
- O simulador do scanner, igual ao site publicado: gráfico M1/M5/M15 (arrastar, pinça/roda para zoom),
  níveis, CHoCH/BOS, POI, X amarelo no retorno, replay, setups, alertas e parâmetros.
- Dados de exemplo ou CSV de barras do MT5 importado no próprio simulador.

**Agente de IA** (página própria)
- Chat com o Analista de Liquidez sobre os topos e fundos válidos M15 (fonte escolhida na barra lateral).
- **Analisar com IA:** um time de agentes (notícias do ouro + analista de liquidez) explica o cenário.

Fontes de dados: Yahoo Finance (ouro futuro **GC=F**, 15m), **CSV de barras do MT5** ou dados de exemplo.

## Publicar no Streamlit Community Cloud

1. https://share.streamlit.io → **Create app → Deploy a public app from GitHub**.
2. Repository `GUIBATMART/PROJETO-DUG` · Branch `main` · Main file path `streamlit_app.py`.
3. **Advanced settings → Secrets**:
   ```
   GROQ_API_KEY = "sua_chave_aqui"
   GROQ_MODEL = "openai/gpt-oss-120b"
   ```
4. **Deploy**.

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
| `paginas/agente.py` | aba Agente de IA (chat e análise) |
| `comum.py` | dados, gráfico e contexto compartilhados |
| `agentes.py` | agentes de IA (phidata + Groq) e a metodologia |
| `liq_engine.py` | motor: estrutura, quebras e topos/fundos válidos (mesmas regras do indicador MT5) |
| `requirements.txt` | dependências |
| `.env.example` | modelo do `.env` (nunca suba o `.env` para o GitHub) |

O indicador MT5 completo (Etapas 1–5, alertas e X amarelo) está em
[GUIBATMART/Trade](https://github.com/GUIBATMART/Trade).

## Avisos

- O plano grátis da Groq limita os tokens por minuto. Se aparecer "limite de uso", espere 1 minuto.
- GC=F é ouro futuro: pode diferir alguns dólares do XAUUSD da corretora. Para o preço exato, use o CSV do MT5.
- Ferramenta de análise, não é recomendação de investimento.

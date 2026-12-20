# Agentes de IA (padrao do dsa_app.py: phidata + Groq)
import os
import re

import streamlit as st
from dotenv import load_dotenv
from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools.duckduckgo import DuckDuckGo

# Carrega o arquivo de variaveis de ambiente (GROQ_API_KEY e, opcional, GROQ_MODEL)
load_dotenv()
os.environ.setdefault("PHI_TELEMETRY", "false")   # nao envia estatisticas de uso para a phidata

# Modelo padrao. Os modelos do dsa_app.py (deepseek-r1-distill-llama-70b e llama-3.3-70b-versatile)
# foram retirados da Groq. Pode trocar no .env com GROQ_MODEL ou na barra lateral.
MODELO_PADRAO = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

METODOLOGIA = """
Metodologia do operador (XAUUSD). E a mesma do scanner Dug Business (indicador MT5 + simulador).
LIQUIDEZ (M15):
- Principal: topo/fundo VALIDO (padrao "N"): perna impulsiva -> retracao -> retomada que quebra a
  estrutura. O extremo da retracao vira topo valido (liquidez ACIMA, stops de vendidos) ou fundo valido
  (liquidez ABAIXO, stops de comprados). Todo nivel do contexto ja passou por isso: nao repita como condicao.
- Outras liquidezes: EQH/EQL (topos/fundos nivelados, 2+ toques) e topo/fundo forte. Liquidez contra a
  tendencia do M15 nao e descartada, so ganha nota menor.
CAPTURA: o preco passa do nivel. Vale pavio ou fechamento alem (o scanner aceita os dois e informa qual foi;
  ainda em confirmacao com o operador). Depois de capturado, o nivel e deixado de lado.
  Captura de TOPO -> procurar VENDA. Captura de FUNDO -> procurar COMPRA.
POI, modelo padrao (apostila): no M5, CHoCH (primeira quebra contra o movimento da captura) + BOS na mesma
  direcao confirmando. POI = ultima vela contraria antes do impulso que fez o BOS, na metade de desconto
  (compra abaixo dos 50% da impulsao; venda acima).
POI, modelo 1-2-3 (operador Cleverson, M1/M2/M5), compra (venda e o espelho): topo 1 -> fundo 2 -> topo 3
  acima do 1 -> a correcao passa do fundo 2 -> uma vela FECHA acima do topo 3. POI = caixa do topo 3 ate a
  minima da correcao. POI formado na propria estrutura e mais forte; POI na base de uma lateralizacao antiga,
  depois de subida longa, tende a ser mais fraco.
ENTRADA: no primeiro toque do preco no POI (X amarelo). Stop alem do extremo da captura/correcao.
  Invalida se o preco fecha alem do POI ou forma estrutura contraria antes de voltar; expira em 6 horas.
NOTA do setup (+1 cada): captura a favor da tendencia do M15 (-1 se contra), captura expressiva (>= 0,25 ATR),
  liquidez com 3+ toques, liquidez de topo/fundo valido, quebra fechando alem do pavio, ineficiencia (FVG)
  na perna. A+ = 5 ou mais, A = 3-4, B = ate 2.
LIMITE DO CONTEXTO: voce recebe so os topos/fundos validos do M15 e as ultimas capturas. Voce NAO ve POIs,
  CHoCH/BOS nem o padrao 1-2-3 ja formados: diga o que precisa acontecer e mande conferir no Scanner.
"""


# Roda um agente e transforma erros comuns da Groq em mensagens claras
def dsa_roda(agente, pedido, modelo):
    try:
        return dsa_limpa_resposta(agente.run(pedido).content)
    except Exception as erro:
        msg = str(erro)
        if "rate_limit" in msg or "429" in msg:
            st.error("Limite de uso da Groq atingido (plano grátis: tokens por minuto). Espere 1 minuto e tente de novo.")
        elif "model_not_found" in msg or "decommissioned" in msg or "does not exist" in msg:
            st.error(f"O modelo '{modelo}' não está disponível na Groq. Troque o modelo na barra lateral.")
        elif "invalid_api_key" in msg or "401" in msg:
            st.error("Chave da Groq inválida. Confira a GROQ_API_KEY no .env.")
        else:
            st.error(f"Erro ao chamar a IA: {msg[:300]}")
        return None


# Remove os blocos de ferramentas e o raciocinio <think> dos modelos DeepSeek R1
def dsa_limpa_resposta(texto):
    texto = re.sub(r"<think>[\s\S]*?</think>", "", texto or "")
    return re.sub(r"(Running:[\s\S]*?\n\n)|(^transfer_task_to_.*\n?)", "", texto, flags=re.MULTILINE).strip()

########## Agentes de IA ##########

@st.cache_resource
def dsa_cria_agentes(modelo):
    dsa_agente_noticias = Agent(name="DSA Agente de Noticias do Ouro",
                                role="Buscar na web as noticias que movem o ouro hoje (Fed, juros, dolar, inflacao, geopolitica)",
                                model=Groq(id=modelo),
                                tools=[DuckDuckGo()],
                                instructions=["Sempre inclua as fontes", "Responda em portugues do Brasil"],
                                show_tool_calls=True, markdown=True)

    dsa_agente_liquidez = Agent(name="Assistente Dug Business",
                                role="Assistente Dug Business: interpretar a liquidez do XAUUSD segundo a metodologia do operador",
                                model=Groq(id=modelo),
                                instructions=[METODOLOGIA,
                                              "Use SOMENTE os niveis e precos do contexto enviado; nao invente precos",
                                              "Diga qual liquidez esta mais perto e o que precisa acontecer para virar oportunidade",
                                              "Nunca mande comprar ou vender agora: descreva o cenario e o que esperar",
                                              "Escreva como mensagem de chat: frases curtas e diretas, tom de conversa",
                                              "Nunca use titulos ou cabecalhos markdown (#, ##, ###) nem emojis",
                                              "Use no maximo uma tabela pequena (ate 3 colunas) e so quando listar niveis",
                                              "Em conversa simples (oi, tudo bem) responda em uma ou duas frases",
                                              "Distancias e precos em dolares (US$), nunca em pips",
                                              "Responda em portugues do Brasil"],
                                markdown=True)

    multi_ai_agent = Agent(team=[dsa_agente_noticias, dsa_agente_liquidez],
                           model=Groq(id=modelo),
                           instructions=["Sempre inclua as fontes das noticias",
                                         "Formato de chat: paragrafos curtos, sem titulos ou cabecalhos markdown (#) e sem emojis",
                                         "No maximo uma tabela pequena (ate 3 colunas)",
                                         "Responda em portugues do Brasil",
                                         "Termine com um aviso curto de que e analise e nao recomendacao de investimento"],
                           show_tool_calls=True, markdown=True)
    return dsa_agente_liquidez, multi_ai_agent

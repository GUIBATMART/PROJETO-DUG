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
Metodologia do operador (XAUUSD, grafico M15). Siga exatamente estas definicoes:
1. FORMACAO (ja aconteceu para todo nivel listado no contexto): perna impulsiva -> retracao ->
   retomada que quebra a estrutura. O extremo da retracao virou topo valido (liquidez ACIMA, stops
   de vendidos) ou fundo valido (liquidez ABAIXO, stops de comprados). Nao repita essa regra como
   condicao futura.
2. CAPTURA (o que se espera agora): o preco PASSA do nivel. Basta o pavio de um candle M15 ir alem do
   preco do nivel (topo: maxima acima; fundo: minima abaixo). Nao exige fechamento alem do nivel e
   nao tem relacao com a perna 1.
3. DEPOIS DA CAPTURA, no M5: CHoCH (primeira quebra contra o movimento da captura) e BOS na mesma
   direcao confirmando. Captura de TOPO -> procurar VENDA. Captura de FUNDO -> procurar COMPRA.
4. POI = bloco de origem (ultima vela contraria) da impulsao que fez o BOS. A entrada e no RETORNO do
   preco ao POI. Stop alem do extremo da captura.
5. Depois de capturado, o nivel e deixado de lado.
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

    dsa_agente_liquidez = Agent(name="DSA Agente Analista de Liquidez",
                                role="Interpretar os topos e fundos validos do XAUUSD M15 segundo a metodologia do operador",
                                model=Groq(id=modelo),
                                instructions=[METODOLOGIA,
                                              "Use SOMENTE os niveis e precos do contexto enviado; nao invente precos",
                                              "Diga qual liquidez esta mais perto e o que precisa acontecer para virar oportunidade",
                                              "Nunca mande comprar ou vender agora: descreva o cenario e o que esperar",
                                              "Use tabelas para mostrar os niveis",
                                              "Distancias e precos em dolares (US$), nunca em pips",
                                              "Responda em portugues do Brasil"],
                                markdown=True)

    multi_ai_agent = Agent(team=[dsa_agente_noticias, dsa_agente_liquidez],
                           model=Groq(id=modelo),
                           instructions=["Sempre inclua as fontes das noticias",
                                         "Use tabelas para mostrar os dados",
                                         "Responda em portugues do Brasil",
                                         "Termine com um aviso curto de que e analise e nao recomendacao de investimento"],
                           show_tool_calls=True, markdown=True)
    return dsa_agente_liquidez, multi_ai_agent

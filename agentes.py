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


# Chaves da Groq em revezamento: GROQ_API_KEY, GROQ_API_KEY_2 ... GROQ_API_KEY_9 (ou GROQ_API_KEYS separadas
# por virgula). Quando uma chave bate no limite (ou e recusada), o assistente passa sozinho para a proxima.
def dsa_chaves():
    nomes = ["GROQ_API_KEY"] + [f"GROQ_API_KEY_{n}" for n in range(2, 10)]
    chaves = [os.getenv(n, "").strip() for n in nomes]
    chaves += [c.strip() for c in os.getenv("GROQ_API_KEYS", "").split(",")]
    vistas = []
    for c in chaves:
        if c and c not in vistas:
            vistas.append(c)
    return vistas


@st.cache_resource
def _dsa_revezamento():
    return {"atual": 0}                 # chave em uso (vale para todos os usuarios do app)


# Roda o agente ("liquidez" ou "time") revezando as chaves; erros viram mensagens claras
def dsa_roda(tipo, pedido, modelo):
    chaves = dsa_chaves()
    if not chaves:
        st.error("Nenhuma chave da Groq configurada.")
        return None
    estado = _dsa_revezamento()
    inicio = estado["atual"] % len(chaves)
    ultimo = ""
    for passo in range(len(chaves)):
        i = (inicio + passo) % len(chaves)
        liquidez, time_agentes = dsa_cria_agentes(modelo, chaves[i])
        agente = liquidez if tipo == "liquidez" else time_agentes
        try:
            resposta = dsa_limpa_resposta(agente.run(pedido).content)
            if i != estado["atual"] % len(chaves):
                st.toast(f"Chave {estado['atual'] % len(chaves) + 1} no limite: usando a chave {i + 1} da Groq.")
            estado["atual"] = i
            return resposta
        except Exception as erro:
            ultimo = str(erro)
            limite = "rate_limit" in ultimo or "429" in ultimo
            recusada = "invalid_api_key" in ultimo or "401" in ultimo
            if not (limite or recusada):
                break                    # erro que outra chave nao resolve
    msg = ultimo
    if "rate_limit" in msg or "429" in msg:
        st.error(f"Limite de uso da Groq atingido nas {len(chaves)} chave(s) (plano grátis: tokens por minuto). "
                 "Espere 1 minuto e tente de novo.")
    elif "model_not_found" in msg or "decommissioned" in msg or "does not exist" in msg:
        st.error(f"O modelo '{modelo}' não está disponível na Groq. Troque o GROQ_MODEL nos Secrets do Streamlit.")
    elif "invalid_api_key" in msg or "401" in msg:
        st.error("Chave da Groq inválida. Confira as chaves nos Secrets do Streamlit.")
    else:
        st.error(f"Erro ao chamar a IA: {msg[:300]}")
    return None


# Remove os blocos de ferramentas e o raciocinio <think> dos modelos DeepSeek R1
def dsa_limpa_resposta(texto):
    texto = re.sub(r"<think>[\s\S]*?</think>", "", texto or "")
    return re.sub(r"(Running:[\s\S]*?\n\n)|(^transfer_task_to_.*\n?)", "", texto, flags=re.MULTILINE).strip()

########## Agentes de IA ##########

@st.cache_resource(show_spinner=False)
def dsa_cria_agentes(modelo, chave):
    dsa_agente_noticias = Agent(name="DSA Agente de Noticias do Ouro",
                                role="Buscar na web as noticias que movem o ouro hoje (Fed, juros, dolar, inflacao, geopolitica)",
                                model=Groq(id=modelo, api_key=chave),
                                tools=[DuckDuckGo(fixed_max_results=5, timeout=8)],
                                instructions=["Sempre inclua as fontes", "Responda em portugues do Brasil"],
                                show_tool_calls=True, markdown=True)

    dsa_agente_liquidez = Agent(name="Assistente Dug Business",
                                role="Assistente Dug Business: interpretar a liquidez do XAUUSD segundo a metodologia do operador",
                                model=Groq(id=modelo, api_key=chave),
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
                           model=Groq(id=modelo, api_key=chave),
                           instructions=["Sempre inclua as fontes das noticias",
                                         "Formato de chat: paragrafos curtos, sem titulos ou cabecalhos markdown (#) e sem emojis",
                                         "No maximo uma tabela pequena (ate 3 colunas)",
                                         "Responda em portugues do Brasil",
                                         "Termine com um aviso curto de que e analise e nao recomendacao de investimento"],
                           show_tool_calls=True, markdown=True)
    return dsa_agente_liquidez, multi_ai_agent

# Pagina extra do App de Day Trade Analytics: Scanner de Liquidez XAUUSD com Agentes de IA
# Segue o padrao do dsa_app.py: Streamlit + yfinance + Plotly + Agentes phidata com modelo Groq.
# A pagina NAO executa ordens: so mostra a liquidez e uma analise gerada por IA.

# Imports
import os
import re
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from dotenv import load_dotenv
from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools.duckduckgo import DuckDuckGo

# Permite importar o motor que fica na mesma pasta
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from liq_engine import (dsa_dados_exemplo, dsa_estrutura, dsa_le_csv_mt5,  # noqa: E402
                        dsa_niveis_validos, dsa_para_m15)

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

########## Analytics ##########

# Usa o cache de dados do Streamlit para evitar baixar de novo a cada clique
@st.cache_data(ttl=300)
def dsa_extrai_dados_ouro(ticker="GC=F", period="30d"):
    # Yahoo Finance nao tem XAUUSD a vista em 15m: GC=F (ouro futuro) e o mais proximo
    hist = yf.Ticker(ticker).history(period=period, interval="15m")
    if hist.empty:
        return hist
    hist = hist[["Open", "High", "Low", "Close"]]
    # Descarta a vela ainda em formacao (o scanner so usa velas fechadas)
    agora = pd.Timestamp.now(tz=hist.index.tz)
    if hist.index[-1] + pd.Timedelta(minutes=15) > agora:
        hist = hist.iloc[:-1]
    return hist


# Grafico de candlestick com os topos/fundos validos
def dsa_plot_liquidez(hist, niveis, titulo, ultimas=300):
    dados = hist.iloc[-ultimas:]
    inicio, fim = dados.index[0], dados.index[-1]
    fig = go.Figure(data=[go.Candlestick(x=dados.index, open=dados["Open"], high=dados["High"],
                                         low=dados["Low"], close=dados["Close"], name="M15")])
    for nv in niveis:
        x1 = nv["captura"] if nv["captura"] is not None else fim
        if x1 < inicio:
            continue
        cor = "#d62728" if nv["topo"] else "#1f77b4"
        ativo = nv["estado"] == "ativo"
        fig.add_shape(type="line", x0=max(nv["origem"], inicio), x1=x1, y0=nv["preco"], y1=nv["preco"],
                      line=dict(color=cor if ativo else "gray", width=2 if ativo else 1,
                                dash="solid" if ativo else "dot"))
        fig.add_annotation(x=max(nv["origem"], inicio), y=nv["preco"], showarrow=False,
                           text=("topo" if nv["topo"] else "fundo") + " válido M15" + ("" if ativo else " (capturado)"),
                           yshift=8 if nv["topo"] else -8, xanchor="left",
                           font=dict(size=10, color=cor if ativo else "gray"))
        if nv["captura"] is not None:
            fig.add_trace(go.Scatter(x=[nv["captura"]], y=[nv["extremo_captura"]], mode="markers",
                                     marker=dict(symbol="triangle-down" if nv["topo"] else "triangle-up",
                                                 size=10, color="magenta"),
                                     name="captura", showlegend=False))
    fig.update_layout(title=titulo, xaxis_rangeslider_visible=False, height=620)
    st.plotly_chart(fig, use_container_width=True)


# Texto com o contexto que vai para os agentes (os agentes nao veem o grafico).
# Curto de proposito: o plano gratis da Groq limita os tokens por minuto.
def dsa_contexto(hist, niveis, tendencia, origem_dados, max_ativos=8):
    preco = float(hist["Close"].iloc[-1])
    tend = {1: "ALTA", -1: "BAIXA", 0: "indefinida"}[int(tendencia[-1])]
    ativos = sorted([n for n in niveis if n["estado"] == "ativo"], key=lambda n: abs(n["preco"] - preco))[:max_ativos]
    capt = [n for n in niveis if n["estado"] == "capturado"][-4:]
    linhas = [f"Fonte dos dados: {origem_dados}",
              f"Ultima vela M15 fechada: {hist.index[-1]:%d/%m/%Y %H:%M} (UTC) | fechamento {preco:.2f}",
              f"Tendencia da estrutura M15: {tend}", "",
              f"Niveis validos ATIVOS mais proximos do preco (ate {max_ativos}, ainda nao capturados):"]
    for n in sorted(ativos, key=lambda x: -x["preco"]):
        linhas.append(f"- {n['tipo']} {n['preco']:.2f} | formado {n['formado']:%d/%m %H:%M} | "
                      f"distancia {n['preco'] - preco:+.2f} | {'nasceu de CHoCH' if n['choch'] else 'a favor da tendencia'}")
    if not ativos:
        linhas.append("- nenhum")
    linhas += ["", "Ultimas capturas de niveis validos:"]
    for n in capt:
        linhas.append(f"- {n['tipo']} {n['preco']:.2f} capturado em {n['captura']:%d/%m %H:%M} "
                      f"(extremo {n['extremo_captura']:.2f}, {'fechou alem' if n['fechou_alem'] else 'so pavio'})")
    if not capt:
        linhas.append("- nenhuma")
    return "\n".join(linhas)


# Roda um agente e transforma erros comuns da Groq em mensagens claras
def dsa_roda(agente, pedido):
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

########## App Web ##########

st.set_page_config(page_title="Scanner de Liquidez XAUUSD", page_icon=":chart_with_upwards_trend:", layout="wide")

st.sidebar.title("Instruções")
st.sidebar.markdown("""
### Como utilizar a página:

- Escolha a fonte dos dados: Yahoo Finance (ouro futuro **GC=F**), o **CSV do MT5** ou dados de exemplo.
- O scanner marca os **topos e fundos válidos** (padrão "N") do M15 e as capturas.
- Clique em **Analisar com IA** para o time de agentes cruzar a liquidez com as notícias do dia.
- Faça perguntas ao **Analista de Liquidez** no chat no fim da página.

### CSV do MT5:
*Exibir → Símbolos → Barras → XAUUSD (M1, M5 ou M15) → Exportar barras.*

### Finalidade:
Apoio à leitura de liquidez do XAUUSD. A página não envia ordens.
""")
modelo = st.sidebar.text_input("Modelo Groq", MODELO_PADRAO)
so_bos = st.sidebar.checkbox("Só níveis a favor da tendência (ignorar os de CHoCH)", value=False)

st.title(":chart_with_upwards_trend: Scanner de Liquidez XAUUSD")
st.header("Topos e fundos válidos M15 com Agentes de IA")

fonte = st.radio("Fonte dos dados", ["Yahoo Finance (GC=F)", "CSV do MT5", "Dados de exemplo"], horizontal=True)

hist, origem_dados = pd.DataFrame(), ""
if fonte == "Yahoo Finance (GC=F)":
    with st.spinner("Buscando os dados em tempo real. Aguarde..."):
        try:
            hist = dsa_extrai_dados_ouro()
        except Exception as erro:  # rede, limite do Yahoo etc.
            st.error(f"Não consegui baixar do Yahoo Finance: {erro}")
    if hist.empty:
        st.error("O Yahoo Finance não devolveu dados agora. Tente de novo ou use o CSV do MT5.")
        st.stop()
    origem_dados = "Yahoo Finance GC=F (ouro futuro, pode diferir alguns dolares do XAUUSD da corretora)"
elif fonte == "CSV do MT5":
    arquivo = st.file_uploader("Arquivo de barras exportado do MT5", type=["csv", "txt"])
    if arquivo is not None:
        hist = dsa_para_m15(dsa_le_csv_mt5(arquivo.getvalue().decode("utf-8", errors="ignore")))
        origem_dados = f"CSV do MT5 ({arquivo.name})"
else:
    hist = dsa_dados_exemplo()
    origem_dados = "dados de exemplo (inventados)"
    st.info("Dados inventados, só para ver a página funcionando.")

if hist.empty or len(hist) < 50:
    if origem_dados:  # no CSV, so avisa depois que um arquivo foi enviado
        st.warning("Poucas velas para analisar (mínimo 50 velas M15).")
    st.stop()

quebras, tendencia = dsa_estrutura(hist)
niveis = dsa_niveis_validos(hist, quebras, so_bos=so_bos)
ativos = [n for n in niveis if n["estado"] == "ativo"]
preco = float(hist["Close"].iloc[-1])
acima = [n for n in ativos if n["topo"] and n["preco"] > preco]
abaixo = [n for n in ativos if not n["topo"] and n["preco"] < preco]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Último fechamento M15", f"{preco:.2f}")
c2.metric("Tendência M15", {1: "Alta", -1: "Baixa", 0: "Indefinida"}[int(tendencia[-1])])
c3.metric("Topo válido mais próximo", f"{min(acima, key=lambda n: n['preco'])['preco']:.2f}" if acima else "—",
          f"{min(n['preco'] for n in acima) - preco:+.2f}" if acima else None)
c4.metric("Fundo válido mais próximo", f"{max(abaixo, key=lambda n: n['preco'])['preco']:.2f}" if abaixo else "—",
          f"{max(n['preco'] for n in abaixo) - preco:+.2f}" if abaixo else None)

dsa_plot_liquidez(hist, niveis, f"XAUUSD M15 — topos e fundos válidos ({origem_dados})")

st.subheader("Níveis válidos")
tabela = pd.DataFrame([{"Tipo": n["tipo"], "Preço": round(n["preco"], 2), "Formado": n["formado"],
                        "Estado": n["estado"], "Captura": n["captura"],
                        "Como capturou": ("fechou além" if n["fechou_alem"] else "pavio") if n["captura"] is not None else "",
                        "Origem": "CHoCH" if n["choch"] else "BOS"} for n in reversed(niveis)])
st.dataframe(tabela, use_container_width=True, hide_index=True)

contexto = dsa_contexto(hist, niveis, tendencia, origem_dados)
tem_chave = bool(os.getenv("GROQ_API_KEY", "").strip())

st.subheader("Análise Gerada Por IA")
if not tem_chave:
    st.warning("Configure GROQ_API_KEY no arquivo .env para usar os agentes de IA.")
elif st.button("Analisar com IA"):
    with st.spinner("Os agentes estão analisando a liquidez e as notícias. Aguarde..."):
        agente_liquidez, time_agentes = dsa_cria_agentes(modelo)
        texto = dsa_roda(time_agentes, "Analise a liquidez do XAUUSD abaixo e cruze com as noticias de hoje "
                                       "que podem mover o ouro.\n\n" + contexto)
        if texto:
            st.markdown(texto)

st.subheader("Pergunte ao Analista de Liquidez")
if "dsa_chat" not in st.session_state:
    st.session_state.dsa_chat = []
for papel, texto in st.session_state.dsa_chat:
    with st.chat_message(papel):
        st.markdown(texto)
pergunta = st.chat_input("Ex.: qual liquidez está mais perto e o que preciso esperar?", disabled=not tem_chave)
if pergunta:
    st.session_state.dsa_chat.append(("user", pergunta))
    with st.chat_message("user"):
        st.markdown(pergunta)
    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            agente_liquidez, _ = dsa_cria_agentes(modelo)
            historico = "\n".join(f"{p}: {t}" for p, t in st.session_state.dsa_chat[-6:])
            texto = dsa_roda(agente_liquidez, f"Contexto atual:\n{contexto}\n\nConversa:\n{historico}")
            if texto:
                st.markdown(texto)
    if texto:
        st.session_state.dsa_chat.append(("assistant", texto))

with st.expander("Contexto enviado aos agentes"):
    st.code(contexto)

# Fim

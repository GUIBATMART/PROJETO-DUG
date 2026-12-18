# Funcoes compartilhadas pelas abas: dados, grafico e contexto para o agente
import json
import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from liq_engine import (dsa_dados_exemplo, dsa_estrutura, dsa_le_csv_mt5,  # noqa: E402
                        dsa_niveis_validos, dsa_para_m15)

FONTES = ["Yahoo Finance (GC=F)", "CSV do MT5", "Dados de exemplo"]
ORIGEM_YAHOO = "Yahoo Finance GC=F (ouro futuro, pode diferir alguns dolares do XAUUSD da corretora)"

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


# Estrutura e niveis validos a partir das velas M15
def dsa_analisa(hist, so_bos=False):
    quebras, tendencia = dsa_estrutura(hist)
    return dsa_niveis_validos(hist, quebras, so_bos=so_bos), tendencia


# Dados guardados pela aba Scanner (ou Yahoo, se o usuario abriu direto a aba do agente)
def dsa_dados_atuais():
    dados = st.session_state.get("dsa_dados")
    if dados is not None:
        return dados
    try:
        hist = dsa_extrai_dados_ouro()
    except Exception:
        hist = pd.DataFrame()
    if hist.empty or len(hist) < 50:
        return None
    dados = {"hist": hist, "origem": ORIGEM_YAHOO, "so_bos": False}
    st.session_state["dsa_dados"] = dados
    return dados


# Grafico do simulador (arrastar, zoom, M1/M5/M15, replay, X amarelo) dentro do app.
# Recebe as velas mais finas disponiveis (M1 do CSV do MT5 ou M15 do Yahoo).
_SIMULADOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grafico", "simulador.html")


def dsa_grafico_simulador(base, rotulo, so_bos=False, altura=1150, max_velas=40000):
    b = base.iloc[-max_velas:]
    velas = [[int(t.timestamp()), round(float(o), 2), round(float(h), 2), round(float(l), 2), round(float(c), 2)]
             for t, o, h, l, c in zip(b.index, b["Open"], b["High"], b["Low"], b["Close"])]
    dados = json.dumps(velas, separators=(",", ":"))
    texto = json.dumps(rotulo).replace("</", "<\\/")
    injeta = (f"<script>window.DUG_DATA={dados};window.DUG_LABEL={texto};"
              f"window.DUG_SO_BOS={'true' if so_bos else 'false'};</script>")
    with open(_SIMULADOR, encoding="utf-8") as f:
        html = f.read().replace("<body>", "<body>\n" + injeta, 1)
    components.html(html, height=altura, scrolling=True)

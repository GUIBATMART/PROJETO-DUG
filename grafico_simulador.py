"""Grafico do simulador (canvas) embutido no Streamlit."""
import json
import os

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf

# Grafico do simulador (arrastar, zoom, M1/M5/M15, replay, X amarelo) dentro do app.
# Recebe as velas mais finas disponiveis (M1 do CSV do MT5 ou M15 do Yahoo).
_SIMULADOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grafico", "simulador.html")


# Velas M1 do Yahoo (o Yahoo so da M1 dos ultimos 7 dias) para o grafico ter M1/M5/M15
@st.cache_data(ttl=300)
def dsa_ouro_m1(ticker="GC=F", period="7d"):
    hist = yf.Ticker(ticker).history(period=period, interval="1m")
    if hist.empty:
        return hist
    hist = hist[["Open", "High", "Low", "Close"]]
    if hist.index[-1] + pd.Timedelta(minutes=1) > pd.Timestamp.now(tz=hist.index.tz):
        hist = hist.iloc[:-1]   # descarta a vela em formacao
    return hist


# base=None: o simulador usa os proprios dados de exemplo (igual ao simulador original)
def dsa_grafico_simulador(base, rotulo, so_bos=False, altura=1250, max_velas=40000):
    if base is None:
        injeta = f"<script>window.DUG_EMBED=true;window.DUG_SO_BOS={'true' if so_bos else 'false'};</script>"
        with open(_SIMULADOR, encoding="utf-8") as f:
            html = f.read().replace("<body>", "<body>\n" + injeta, 1)
        components.html(html, height=altura, scrolling=True)
        return
    b = base.iloc[-max_velas:]
    velas = [[int(t.timestamp()), round(float(o), 2), round(float(h), 2), round(float(l), 2), round(float(c), 2)]
             for t, o, h, l, c in zip(b.index, b["Open"], b["High"], b["Low"], b["Close"])]
    dados = json.dumps(velas, separators=(",", ":"))
    texto = json.dumps(rotulo).replace("</", "<\\/")
    injeta = (f"<script>window.DUG_EMBED=true;window.DUG_DATA={dados};window.DUG_LABEL={texto};"
              f"window.DUG_SO_BOS={'true' if so_bos else 'false'};</script>")
    with open(_SIMULADOR, encoding="utf-8") as f:
        html = f.read().replace("<body>", "<body>\n" + injeta, 1)
    components.html(html, height=altura, scrolling=True)

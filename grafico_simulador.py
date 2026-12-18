"""Simulador (grafico/simulador.html) direto na pagina do Streamlit, sem iframe.

O arquivo grafico/simulador.html e uma copia exata do simulador publicado.
Aqui ele e adaptado na hora para viver dentro da pagina:
- o CSS passa a valer so dentro de <div id="lps"> (nao mexe no resto do Streamlit);
- o modo claro/escuro fica no proprio quadro e abre sempre no escuro;
- no iPhone/iPad a pinca da zoom no grafico, nao na pagina.
"""
import base64
import json
import os
import re
from functools import lru_cache

import pandas as pd
import streamlit as st
import yfinance as yf

_ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grafico", "simulador.html")


def _escopo_seletor(sel):
    sel = sel.strip()
    if sel.startswith(":root"):
        return "#lps" + sel[len(":root"):]
    if sel == "body":
        return "#lps"
    if sel == "*":
        return "#lps,#lps *"
    return "#lps " + sel


def _escopo_css(css):
    saida, i = [], 0
    while i < len(css):
        abre = css.find("{", i)
        if abre < 0:
            break
        cabeca = css[i:abre].strip()
        if cabeca.startswith("@"):            # @media(...){ regras }
            nivel, j = 1, abre + 1
            while nivel:
                nivel += {"{": 1, "}": -1}.get(css[j], 0)
                j += 1
            saida.append(cabeca + "{" + _escopo_css(css[abre + 1:j - 1]) + "}")
            i = j
        else:
            fecha = css.index("}", abre)
            seletores = ",".join(_escopo_seletor(s) for s in cabeca.split(","))
            saida.append(seletores + css[abre:fecha + 1])
            i = fecha + 1
    return "\n".join(saida)


def _troca(texto, velho, novo):
    assert velho in texto, f"trecho nao encontrado no simulador: {velho[:60]}"
    return texto.replace(velho, novo)


@lru_cache(maxsize=1)
def _fragmento(_mtime):
    with open(_ARQUIVO, encoding="utf-8") as f:
        html = f.read()
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    corpo = re.search(r"<body>(.*?)<script>", html, re.S).group(1)
    js = re.search(r"<script>(.*)</script>", html, re.S).group(1)
    fonte = re.search(r'href="(https://fonts.googleapis.com/css2[^"]*)"', html)
    importa = f"@import url('{fonte.group(1)}');" if fonte else ""

    css = _escopo_css(css) + "\n#lps{border-radius:8px;overflow:clip}\n#lps label.file{display:none}"
    # "Importar CSV do MT5" sai; no lugar entra o botao de dados reais (Yahoo)
    corpo = _troca(corpo, '<label class="file">', '<button id="real">Dados reais (ouro)</button><label class="file">')
    # cores do canvas e tema ficam no quadro, nao no <html> do Streamlit
    js = _troca(js, "document.body.appendChild(probe)", "document.getElementById('lps').appendChild(probe)")
    js = _troca(js, "mo.observe(document.documentElement,", "mo.observe(document.getElementById('lps'),")
    js = _troca(js, "const root=document.documentElement;", "const root=document.getElementById('lps');")
    # o site abre sempre no escuro; a escolha do botao vale ate fechar a aba
    js = _troca(js, "try{const t=localStorage.getItem('lps-theme');if(t==='dark'||t==='light')root.dataset.theme=t}catch(e){}",
                "{let t='dark';try{t=sessionStorage.getItem('lps-tema')||'dark'}catch(e){}root.dataset.theme=t==='light'?'light':'dark'}")
    # o botao do simulador troca o tema do site inteiro (tema.py)
    js = _troca(js, "try{localStorage.setItem('lps-theme',t)}catch(e){}", "if(window.lpsTema)window.lpsTema(t);")
    # atalhos de teclado so quando o grafico esta na tela e nunca enquanto digita (ex.: chat do agente)
    js = _troca(js, "addEventListener('keydown',e=>{if(e.target.closest('input,select'))return;",
                "addEventListener('keydown',e=>{if(!cv.isConnected||e.target.closest('input,select,textarea,[contenteditable]'))return;")
    # iPhone/iPad: a pinca vai para o grafico, nao para a pagina
    js = _troca(js, "const ptrs=new Map();",
                "for(const ev of ['gesturestart','gesturechange','gestureend'])$('wrap').addEventListener(ev,e=>e.preventDefault(),{passive:false});\n"
                "$('wrap').addEventListener('touchmove',e=>e.preventDefault(),{passive:false});\nconst ptrs=new Map();")
    # comeca com os dados reais quando o app mandou (window.DUG_DATA); senao, dados de exemplo
    js = _troca(js, "load(synth(4127),'dados de exemplo');",
                "if(Array.isArray(window.DUG_DATA)&&window.DUG_DATA.length>50){"
                "load(window.DUG_DATA.map(a=>({t:a[0],o:a[1],h:a[2],l:a[3],c:a[4]})),window.DUG_LABEL||'dados reais');"
                "$('real').textContent='Atualizar dados reais';if(window.DUG_INFO)$('msg').textContent=window.DUG_INFO}"
                "else{load(synth(4127),'dados de exemplo');if(window.DUG_ERRO)$('msg').textContent=window.DUG_ERRO}\n"
                "$('real').addEventListener('click',()=>{pause();$('real').textContent='Baixando...';$('real').disabled=true;"
                "const u=new URL(location.href);u.searchParams.set('dados','reais');u.searchParams.set('t',Date.now());location.href=u.href});")
    js = _troca(js, "$('gen').addEventListener('click',()=>{pause();",
                "$('gen').addEventListener('click',()=>{pause();$('real').textContent='Dados reais (ouro)';"
                "try{const u=new URL(location.href);u.searchParams.delete('dados');u.searchParams.delete('t');history.replaceState(null,'',u.href)}catch(e){}")
    # O Streamlit filtra o HTML (DOMPurify) e apaga <script> com texto parecido com tag;
    # por isso o JavaScript vai em base64 e e decodificado no navegador.
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    roda = ("(0,eval)(new TextDecoder().decode(Uint8Array.from(atob('" + b64 + "'),c=>c.charCodeAt(0))))")
    return f'<style>{importa}{css}</style><div id="lps">{corpo}</div><script>{roda}</script>'


# Velas reais do ouro no Yahoo (GC=F, ouro futuro). M1 so existe para os ultimos 7 dias;
# se nao vier, tenta M5 e M15.
@st.cache_data(ttl=300, show_spinner=False)
def dsa_ouro_real(ticker="GC=F"):
    for intervalo, periodo, nome in (("1m", "7d", "M1"), ("5m", "30d", "M5"), ("15m", "60d", "M15")):
        try:
            h = yf.Ticker(ticker).history(period=periodo, interval=intervalo)
        except Exception:
            h = pd.DataFrame()
        if h is None or len(h) < 200:
            continue
        h = h[["Open", "High", "Low", "Close"]].dropna()
        passo = pd.Timedelta(intervalo.replace("m", "min"))
        if h.index[-1] + passo > pd.Timestamp.now(tz=h.index.tz):
            h = h.iloc[:-1]                      # descarta a vela em formacao
        return h.iloc[-15000:], nome
    return None, None


def _dados_reais_js():
    hist, tf = dsa_ouro_real()
    if hist is None:
        erro = ("Não consegui baixar os dados reais do Yahoo agora. Mostrando dados de exemplo; "
                "tente de novo em alguns minutos.")
        return "window.DUG_DATA=null;window.DUG_ERRO=" + json.dumps(erro) + ";"
    velas = [[int(t.timestamp()), round(float(o), 2), round(float(hi), 2), round(float(lo), 2), round(float(c), 2)]
             for t, o, hi, lo, c in zip(hist.index, hist["Open"], hist["High"], hist["Low"], hist["Close"])]
    ultima = hist.index[-1].tz_convert("UTC").strftime("%d/%m %H:%M")
    rotulo = f"ouro real · Yahoo {tf}"                     # curto: aparece ao lado do Replay
    info = (f"Dados reais: ouro futuro GC=F (Yahoo, {tf}, última vela {ultima} UTC). "
            "Pode diferir alguns dólares do XAUUSD da corretora.")
    return ("window.DUG_DATA=" + json.dumps(velas, separators=(",", ":")) + ";window.DUG_LABEL="
            + json.dumps(rotulo) + ";window.DUG_INFO=" + json.dumps(info) + ";window.DUG_ERRO=null;")


def dsa_simulador():
    if st.query_params.get("dados") == "reais":
        with st.spinner("Baixando as velas reais do ouro..."):
            dados = _dados_reais_js()
    else:
        dados = "window.DUG_DATA=null;window.DUG_ERRO=null;"
    dados = dados.replace("<", "\\u003c")
    st.html("<script>" + dados + "</script>" + _fragmento(os.path.getmtime(_ARQUIVO)), unsafe_allow_javascript=True)

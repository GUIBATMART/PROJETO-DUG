"""Simulador (grafico/simulador.html) direto na pagina do Streamlit, sem iframe.

O arquivo grafico/simulador.html e uma copia exata do simulador publicado.
Aqui ele e adaptado na hora para viver dentro da pagina:
- o CSS passa a valer so dentro de <div id="lps"> (nao mexe no resto do Streamlit);
- usa so velas reais do ouro (Yahoo); nada de dados inventados;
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
# ultimo dado real que deu certo (para nao ficar em branco se o Yahoo falhar)
_SALVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados_salvos", "ouro.json")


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

    # so dados reais: saem "Novos dados de exemplo" e "Importar CSV do MT5"; entra "Atualizar dados reais"
    css = _escopo_css(css) + "\n#lps{border-radius:8px;overflow:clip}\n#lps label.file,#lps #gen{display:none}" + (
        # barra do replay: nunca some; no celular ganha uma linha inteira embaixo do botao
        "\n#lps .grow{flex-wrap:wrap}#lps #slider{flex:1 1 140px;min-width:140px}"
        "#lps #now{-webkit-user-select:none;user-select:none}"
        "@media(max-width:600px){#lps #slider{flex:1 1 100%;order:3;height:28px}#lps #now{order:2}}"
        # velocidade com a mesma altura e borda dos botoes (o iPhone desenhava o select menor)
        "#lps #speed{-webkit-appearance:none;appearance:none;box-sizing:border-box;height:40px;min-height:40px;"
        "padding:0 30px 0 14px;font-size:15px;line-height:38px;background-repeat:no-repeat;background-position:right 10px center;"
        "background-size:12px;background-image:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%23888' stroke-width='2'/%3E%3C/svg%3E\")}"
        "#lps .bar button,#lps .bar label.file{box-sizing:border-box;height:40px}"
        # titulo igual ao do Assistente Dug Business (fonte, tamanho e posicao)
        "#lps header{padding:0 1rem 8px}#lps header h1{font-family:'Source Sans',sans-serif;font-size:1.3rem;"
        "font-weight:700;line-height:1.3}"
        "@media(min-width:736px){#lps header{padding-left:5rem;padding-right:5rem}}")
    corpo = _troca(corpo, '<label class="file">', '<button id="real">Atualizar dados reais</button><label class="file">')
    # cores do canvas e tema ficam no quadro, nao no <html> do Streamlit
    # o script original fica dentro de um bloco { }: o "vivo" e ligado logo depois do canvas existir
    js = _troca(js, "const $=id=>document.getElementById(id),cv=$('cv'),ctx=cv.getContext('2d');",
                "const $=id=>document.getElementById(id),cv=$('cv'),ctx=cv.getContext('2d');"
                "vivo=()=>GERACAO===window.__lpsGeracao&&cv.isConnected;")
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
                "addEventListener('keydown',e=>{if(!vivo()||e.target.closest('input,select,textarea,[contenteditable]'))return;")
    # iPhone/iPad: a pinca vai para o grafico, nao para a pagina
    js = _troca(js, "const ptrs=new Map();",
                "for(const ev of ['gesturestart','gesturechange','gestureend'])$('wrap').addEventListener(ev,e=>e.preventDefault(),{passive:false});\n"
                "$('wrap').addEventListener('touchmove',e=>e.preventDefault(),{passive:false});\nconst ptrs=new Map();")
    # comeca com as velas reais que o app manda (window.DUG_DATA). Se o app nao tiver nada
    # (Yahoo fora e nada salvo no servidor), usa o ultimo dado salvo neste aparelho (localStorage).
    # O Streamlit pode redesenhar o quadro (reconexao do celular, dados novos do cache) e rodar
    # este codigo de novo. Cada copia fica no proprio escopo e a copia antiga se desliga sozinha;
    # sem isso, dois replays rodavam juntos e o alerta/horario/listas pulavam de um para o outro.
    js = _troca(js, "function draw(){", "function draw(){if(!D||!vivo())return;")
    js = _troca(js, "function panel(){", "function panel(){if(!D||!vivo())return;")
    js = _troca(js, "function setNow(i){", "function setNow(i){if(!D||!vivo())return;")
    js = _troca(js, "function play(){", "function play(){if(!D||!vivo())return;")
    js = _troca(js, "function loop(ts){if(!playing)return;", "function loop(ts){if(!playing)return;if(!vivo()){playing=false;return}")
    js = _troca(js, "load(synth(4127),'dados de exemplo');",
                "{let dd=window.DUG_DATA,lab=window.DUG_LABEL,inf=window.DUG_INFO;"
                "if(Array.isArray(dd)&&dd.length>50){if(window.DUG_FRESCO){try{localStorage.setItem('lps-ultimo',JSON.stringify({d:dd,l:lab,i:inf}))}catch(e){}}}"
                "else{try{const sv=JSON.parse(localStorage.getItem('lps-ultimo')||'null');"
                "if(sv&&Array.isArray(sv.d)){dd=sv.d;lab=sv.l;inf='O Yahoo não respondeu agora. Mostrando os últimos dados salvos neste aparelho. '+(sv.i||'')}}catch(e){}}"
                "if(Array.isArray(dd)&&dd.length>50){load(dd.map(a=>({t:a[0],o:a[1],h:a[2],l:a[3],c:a[4]})),lab||'ouro real');if(inf)$('msg').textContent=inf}"
                "else{$('msg').textContent='O Yahoo não respondeu e ainda não há dados salvos. Toque em Atualizar dados reais daqui a alguns minutos.'}}\n"
                "$('real').addEventListener('click',()=>{pause();$('real').textContent='Baixando...';$('real').disabled=true;"
                "const u=new URL(location.href);u.searchParams.set('atualizar',Date.now());location.href=u.href});")
    # O Streamlit filtra o HTML (DOMPurify) e apaga <script> com texto parecido com tag;
    # por isso o JavaScript vai em base64 e e decodificado no navegador.
    js = ("window.__lpsGeracao=(window.__lpsGeracao||0)+1;(()=>{const GERACAO=window.__lpsGeracao;"
          "let vivo=()=>false;\n" + js + "\n})();")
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


def _salva(velas, tf):
    try:
        os.makedirs(os.path.dirname(_SALVO), exist_ok=True)
        tmp = _SALVO + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"tf": tf, "velas": velas}, f, separators=(",", ":"))
        os.replace(tmp, _SALVO)
    except OSError:
        pass


def _carrega():
    try:
        with open(_SALVO, encoding="utf-8") as f:
            d = json.load(f)
        return d["velas"], d["tf"]
    except (OSError, ValueError, KeyError):
        return None, None


def _quando(epoch):
    return pd.Timestamp(epoch, unit="s", tz="UTC").strftime("%d/%m %H:%M")


def _dados_reais_js():
    hist, tf = dsa_ouro_real()
    fresco = hist is not None
    if fresco:
        velas = [[int(t.timestamp()), round(float(o), 2), round(float(hi), 2), round(float(lo), 2), round(float(c), 2)]
                 for t, o, hi, lo, c in zip(hist.index, hist["Open"], hist["High"], hist["Low"], hist["Close"])]
        _salva(velas, tf)
        aviso = ""
    else:
        velas, tf = _carrega()
        if velas is None:     # nada no servidor: o navegador tenta o que salvou no aparelho
            return "window.DUG_DATA=null;window.DUG_FRESCO=false;"
        aviso = "O Yahoo não respondeu agora. Mostrando os últimos dados salvos. "
    rotulo = f"ouro real · Yahoo {tf}"                     # curto: aparece ao lado do Replay
    info = (aviso + f"Dados reais: ouro futuro GC=F (Yahoo, {tf}, última vela {_quando(velas[-1][0])} UTC). "
            "Pode diferir alguns dólares do XAUUSD da corretora.")
    return ("window.DUG_DATA=" + json.dumps(velas, separators=(",", ":")) + ";window.DUG_LABEL="
            + json.dumps(rotulo) + ";window.DUG_INFO=" + json.dumps(info)
            + ";window.DUG_FRESCO=" + ("true" if fresco else "false") + ";")


def dsa_simulador():
    # "Atualizar dados reais" recarrega a pagina com ?atualizar=...: busca de novo no Yahoo
    if "atualizar" in st.query_params:
        dsa_ouro_real.clear()
        del st.query_params["atualizar"]
    with st.spinner("Baixando as velas reais do ouro..."):
        dados = _dados_reais_js()
    dados = dados.replace("<", "\\u003c")
    st.html("<script>" + dados + "</script>" + _fragmento(os.path.getmtime(_ARQUIVO)), unsafe_allow_javascript=True)

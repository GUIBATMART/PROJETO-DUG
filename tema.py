"""Tema claro/escuro do site inteiro.

- O site abre sempre no escuro.
- O botao "Modo claro/escuro" do simulador troca o site todo (Streamlit, barra lateral, aba do agente
  e a pagina do Streamlit Cloud em volta do app, que o Safari usa para pintar as barras do iPhone).
- A escolha vale so ate fechar a aba (sessionStorage).
- Esconde os botoes do canto de cima do cabecalho (Share, Deploy, menu...).
"""
import base64
import os

import streamlit as st

_PASTA = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_PASTA, "imagens", "logo_claro.svg"), "rb") as _f:
    _LOGO_CLARO = "data:image/svg+xml;base64," + base64.b64encode(_f.read()).decode("ascii")

ESCURO, CLARO = "#1a1a19", "#ffffff"   # mesmos fundos do simulador

# Esconde os botoes do canto de cima (Share, estrela, lapis, GitHub, Deploy, menu).
# O ">>" da barra lateral e a logo continuam.
_CSS_BASE = (
    "[data-testid=stToolbarActions],[data-testid=stMainMenu],"
    "[data-testid=stAppDeployButton],.stAppDeployButton,.stDeployButton{display:none!important}"
)

_CSS_ESCURO = _CSS_BASE + (
    "html,body,.stApp,[data-testid=stAppViewContainer],[data-testid=stHeader],"
    "[data-testid=stBottom],[data-testid=stBottom]>div{background:" + ESCURO + "!important}"
    "html{color-scheme:dark}"
)

_CSS_CLARO = _CSS_BASE + (
    "html,body,.stApp,[data-testid=stAppViewContainer],[data-testid=stHeader],"
    "[data-testid=stBottom],[data-testid=stBottom]>div{background:" + CLARO + "!important}"
    "html{color-scheme:light}"
    "[data-testid=stSidebar],[data-testid=stSidebar]>div{background:#f0f0ee!important}"
    "[data-testid=stHeader] *,[data-testid=stSidebar] *,[data-testid=stBottom] *,"
    "[data-testid=stMain] *:not(#lps):not(#lps *){color:#111111!important}"
    "[data-testid=stCaptionContainer],[data-testid=stCaptionContainer] *{color:#6b6b66!important}"
    "[data-baseweb=input],[data-baseweb=input]>div,[data-baseweb=input] input,[data-baseweb=textarea],"
    "[data-baseweb=textarea] textarea,[data-testid=stChatInput],[data-testid=stChatInput]>div,"
    "[data-testid=stChatInput] textarea{background:#f0f0ee!important}"
    "[data-testid=stBaseButton-secondary],[data-testid=stExpander] details,[data-testid=stExpander] summary,"
    "[data-testid=stFileUploaderDropzone]{background:" + CLARO + "!important;border-color:#c4c4bf!important}"
    "[data-testid=stChatMessage]{background:#f5f5f3!important}"
    # logo com o texto escuro
    "img.stLogo{content:url('" + _LOGO_CLARO + "')}"
)

# Sem "<" seguido de letra no texto do script: o Streamlit apaga scripts assim (filtro DOMPurify).
_JS = """
(function(){
  var CSS = {dark: %(escuro_css)r, light: %(claro_css)r};
  var FUNDO = {dark: %(escuro)r, light: %(claro)r};
  function pintaPagina(w, t){
    try{
      var d = w.document;
      d.documentElement.style.background = FUNDO[t];
      d.documentElement.style.colorScheme = t;
      if(d.body){ d.body.style.background = FUNDO[t]; }
      var m = d.querySelector("meta[name=theme-color]");
      if(!m){ m = d.createElement("meta"); m.name = "theme-color"; d.head.appendChild(m); }
      m.content = FUNDO[t];
    }catch(e){}
  }
  window.lpsTema = function(t){
    t = (t === "light") ? "light" : "dark";
    try{ sessionStorage.setItem("lps-tema", t); }catch(e){}
    var s = document.getElementById("lps-tema-css");
    if(!s){ s = document.createElement("style"); s.id = "lps-tema-css"; document.head.appendChild(s); }
    s.textContent = CSS[t];
    pintaPagina(window, t);
    try{ if(window.parent !== window){ pintaPagina(window.parent, t); } }catch(e){}
    try{ if(window.top !== window){ pintaPagina(window.top, t); } }catch(e){}
  };
  var salvo = "dark";
  try{ salvo = sessionStorage.getItem("lps-tema") || "dark"; }catch(e){}
  window.lpsTema(salvo);
})();
""" % {"escuro_css": _CSS_ESCURO, "claro_css": _CSS_CLARO, "escuro": ESCURO, "claro": CLARO}


def dsa_tema():
    st.html("<script>" + _JS + "</script>", unsafe_allow_javascript=True)

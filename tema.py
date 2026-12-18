"""Tema claro/escuro do site inteiro.

- O site abre sempre no escuro.
- A lua no canto de cima a direita troca o site todo (Streamlit, barra lateral, aba do agente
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
    # o tema agora e trocado pela lua do cabecalho
    "#lps #theme{display:none!important}"
    "#lps-lua{position:fixed;top:0.6rem;right:1rem;z-index:1000000;width:2.5rem;height:2.5rem;"
    "display:flex;align-items:center;justify-content:center;border:0;border-radius:50%;"
    "background:transparent;cursor:pointer;padding:0}"
    "#lps-lua:hover{background:rgba(128,128,128,.18)}"
    "#lps-lua svg{width:1.35rem;height:1.35rem}"
)

_CSS_ESCURO = _CSS_BASE + (
    "html,body,.stApp,[data-testid=stAppViewContainer],[data-testid=stHeader],"
    "[data-testid=stBottom],[data-testid=stBottom]>div{background:" + ESCURO + "!important}"
    "html{color-scheme:dark}"
    "#lps-lua{color:#ecebe6}"
)

_CSS_CLARO = _CSS_BASE + (
    "html,body,.stApp,[data-testid=stAppViewContainer],[data-testid=stHeader],"
    "[data-testid=stBottom],[data-testid=stBottom]>div{background:" + CLARO + "!important}"
    "html{color-scheme:light}"
    "#lps-lua{color:#111111}"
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
    var sim = document.getElementById("lps");
    if(sim && sim.dataset.theme !== t){ sim.dataset.theme = t; }   // o simulador redesenha sozinho
    var lua = document.getElementById("lps-lua");
    if(lua){ lua.setAttribute("aria-label", t === "dark" ? "Mudar para o modo claro" : "Mudar para o modo escuro"); lua.title = lua.getAttribute("aria-label"); }
    try{ if(window.parent !== window){ pintaPagina(window.parent, t); } }catch(e){}
    try{ if(window.top !== window){ pintaPagina(window.top, t); } }catch(e){}
  };
  window.lpsTemaAtual = function(){
    var t = "dark";
    try{ t = sessionStorage.getItem("lps-tema") || "dark"; }catch(e){}
    return t;
  };
  // botao da lua no canto de cima a direita (fica no body: sobrevive as trocas de aba)
  if(!document.getElementById("lps-lua")){
    var NS = "http://www.w3.org/2000/svg";
    var b = document.createElement("button");
    b.id = "lps-lua"; b.type = "button";
    var svg = document.createElementNS(NS, "svg"); svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("aria-hidden", "true");
    var p = document.createElementNS(NS, "path");
    p.setAttribute("d", "M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z");
    p.setAttribute("fill", "currentColor");
    svg.appendChild(p); b.appendChild(svg);
    b.addEventListener("click", function(){ window.lpsTema(window.lpsTemaAtual() === "dark" ? "light" : "dark"); });
    document.body.appendChild(b);
  }
  var salvo = "dark";
  try{ salvo = sessionStorage.getItem("lps-tema") || "dark"; }catch(e){}
  window.lpsTema(salvo);
})();
""" % {"escuro_css": _CSS_ESCURO, "claro_css": _CSS_CLARO, "escuro": ESCURO, "claro": CLARO}


def dsa_tema():
    st.html("<script>" + _JS + "</script>", unsafe_allow_javascript=True)

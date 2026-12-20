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
    "[data-testid=stChatInput] textarea{font-size:16px!important}"
    # chat do assistente com cara de chat: baloes, letra normal, tabela rolando dentro do balao
    ".dug-tit{font-size:1.3rem;font-weight:700;line-height:1.3;margin:0 0 .1rem}"
    # barra lateral mais larga (no celular quase a tela toda) para o texto nao quebrar tanto
    "@media(min-width:737px){[data-testid=stSidebar][aria-expanded=true]{width:22rem!important;min-width:22rem!important}}"
    "@media(max-width:736px){[data-testid=stSidebar][aria-expanded=true]{width:92vw!important;min-width:92vw!important;max-width:92vw!important}}"
    "[data-testid=stSidebar] [data-testid=stMarkdownContainer] p,[data-testid=stSidebar] li{font-size:.92rem}"
    "[data-testid=stMainBlockContainer]:has(.dug-tit){padding-top:3.6rem!important}"
    "[data-testid=stChatMessage]:not(#a):not(#b){background:transparent!important;padding:.15rem 0!important;gap:0;width:100%;justify-content:flex-start!important}"
    "[data-testid=stChatMessage] [data-testid^=stChatMessageAvatar]{display:none}"
    "[data-testid=stChatMessageContent]:not(#a){margin:0 auto 0 0!important;flex:0 1 auto;max-width:85%;min-width:0;padding:.55rem .85rem;border-radius:18px 18px 18px 4px;"
    " background:rgba(128,128,128,.16)}"
    "[data-testid=stChatMessage]:not(#a):not(#b):has([data-testid=stChatMessageAvatarUser]){justify-content:flex-end!important}"
    "[data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]) [data-testid=stChatMessageContent]:not(#a):not(#b){margin:0 0 0 auto!important;"
    " border-radius:18px 18px 4px 18px;background:rgba(227,167,47,.22)}"
    "[data-testid=stChatMessageContent] *{font-size:.95rem!important;line-height:1.45!important}"
    "[data-testid=stChatMessageContent] h1,[data-testid=stChatMessageContent] h2,[data-testid=stChatMessageContent] h3,"
    "[data-testid=stChatMessageContent] h4,[data-testid=stChatMessageContent] h5,[data-testid=stChatMessageContent] h6{"
    " font-weight:700!important;margin:.35rem 0 .2rem!important;padding:0!important}"
    "[data-testid=stChatMessageContent] [data-testid=stHeaderActionElements]{display:none}"
    "[data-testid=stChatMessageContent] table{display:block;overflow-x:auto;max-width:100%}"
    "[data-testid=stChatMessageContent] th,[data-testid=stChatMessageContent] td{padding:.25rem .5rem!important;font-size:.85rem!important}"
    "[data-testid=stMain]{overflow-x:hidden}"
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
    "#dug-rodape b:not(#a):not(#b):not(#c):not(#d){color:#B8831A!important}"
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
      // sem zoom na pagina (o grafico tem o zoom proprio); evita o zoom automatico do iPhone no chat
      var v = d.querySelector("meta[name=viewport]");
      if(!v){ v = d.createElement("meta"); v.name = "viewport"; d.head.appendChild(v); }
      v.content = "width=device-width, initial-scale=1, maximum-scale=1, viewport-fit=cover";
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


# Rodape: "Desenvolvido por GBMTECH" + Instagram e WhatsApp
_INSTA = "https://www.instagram.com/gbmtech_/"
_ZAP = "https://wa.me/5561983833004"
_CSS_RODAPE = (
    "<style>#dug-rodape{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:.4rem 1.2rem;"
    "margin:2.5rem 0 .5rem;padding-top:1rem;border-top:1px solid rgba(128,128,128,.25);"
    "font-size:.85rem;opacity:.75}"
    "#dug-rodape a{display:inline-flex;align-items:center;gap:.35rem;color:inherit;text-decoration:none}"
    "#dug-rodape a:hover{opacity:.7}"
    "#dug-rodape i{display:inline-block;width:1.05rem;height:1.05rem;background:currentColor;-webkit-mask:var(--ic) center/contain no-repeat;mask:var(--ic) center/contain no-repeat}"
    "#dug-rodape i.insta{--ic:url(\"data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20viewBox%3D%270%200%2024%2024%27%3E%3Cpath%20d%3D%27M12%202.2c3.2%200%203.6%200%204.8.1%201.2.1%201.8.2%202.2.4.6.2%201%20.5%201.4.9.4.4.7.8.9%201.4.2.4.4%201%20.4%202.2.1%201.3.1%201.6.1%204.8s0%203.6-.1%204.8c-.1%201.2-.2%201.8-.4%202.2-.2.6-.5%201-.9%201.4-.4.4-.8.7-1.4.9-.4.2-1%20.4-2.2.4-1.3.1-1.6.1-4.8.1s-3.6%200-4.8-.1c-1.2-.1-1.8-.2-2.2-.4-.6-.2-1-.5-1.4-.9-.4-.4-.7-.8-.9-1.4-.2-.4-.4-1-.4-2.2C2.2%2015.6%202.2%2015.2%202.2%2012s0-3.6.1-4.8c.1-1.2.2-1.8.4-2.2.2-.6.5-1%20.9-1.4.4-.4.8-.7%201.4-.9.4-.2%201-.4%202.2-.4C8.4%202.2%208.8%202.2%2012%202.2zm0%201.8c-3.1%200-3.5%200-4.7.1-1.1.1-1.7.2-2.1.4-.5.2-.9.4-1.2.8-.4.4-.6.7-.8%201.2-.2.4-.3%201-.4%202.1C2.7%208.8%202.7%209.2%202.7%2012s0%203.2.1%204.4c.1%201.1.2%201.7.4%202.1.2.5.4.9.8%201.2.4.4.7.6%201.2.8.4.2%201%20.3%202.1.4%201.2.1%201.6.1%204.7.1s3.5%200%204.7-.1c1.1-.1%201.7-.2%202.1-.4.5-.2.9-.4%201.2-.8.4-.4.6-.7.8-1.2.2-.4.3-1%20.4-2.1.1-1.2.1-1.6.1-4.4s0-3.2-.1-4.4c-.1-1.1-.2-1.7-.4-2.1-.2-.5-.4-.9-.8-1.2-.4-.4-.7-.6-1.2-.8-.4-.2-1-.3-2.1-.4C15.5%204%2015.1%204%2012%204zm0%203.1a4.9%204.9%200%201%201%200%209.8%204.9%204.9%200%200%201%200-9.8zm0%208a3.1%203.1%200%201%200%200-6.2%203.1%203.1%200%200%200%200%206.2zm5.1-9.4a1.1%201.1%200%201%201%200%202.3%201.1%201.1%200%200%201%200-2.3z%27/%3E%3C/svg%3E\")}"
    "#dug-rodape i.zap{--ic:url(\"data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20viewBox%3D%270%200%2024%2024%27%3E%3Cpath%20d%3D%27M12%202a10%2010%200%200%200-8.6%2015.1L2%2022l5-1.3A10%2010%200%201%200%2012%202zm0%2018.2c-1.5%200-3-.4-4.2-1.2l-.3-.2-3%20.8.8-2.9-.2-.3A8.2%208.2%200%201%201%2012%2020.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8%201c-.1.2-.3.2-.5.1-.7-.3-1.4-.7-2-1.3-.6-.5-1-1.1-1.4-1.8-.1-.2%200-.4.1-.5l.4-.5.3-.4v-.5l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5c-.2%200-.5.1-.7.3-.6.6-.9%201.4-.9%202.2%200%20.9.4%201.8%201%202.6%201.1%201.6%202.5%202.8%204.2%203.5%201.4.6%202%20.6%202.7.5.8-.1%201.5-.6%201.8-1.3.2-.5.2-.9.1-1-.1-.2-.2-.2-.4-.3z%27/%3E%3C/svg%3E\")}"
    "#dug-rodape b:not(#a):not(#b):not(#c){color:#E3A72F!important;font-weight:700}"
    "[data-testid=stSidebar] #dug-rodape{flex-direction:column;align-items:flex-start;margin-top:1.5rem}"
    # aba do assistente: rodape fixo logo abaixo da caixa de escrever
    "#dug-rodape.fixo{position:fixed;left:0;right:0;bottom:0;z-index:100000;margin:0;border-top:0;opacity:.7;"
    "flex-wrap:nowrap;gap:.9rem;font-size:.72rem;white-space:nowrap;padding:.15rem .5rem calc(.4rem + env(safe-area-inset-bottom))}"
    "#dug-rodape.fixo i{width:.85rem;height:.85rem}"
    "body:has(#dug-rodape.fixo) [data-testid=stBottomBlockContainer]{padding-bottom:1.9rem!important}"
    "@media(min-width:736px){#dug-rodape.fixo{left:var(--dug-lateral,0)}}</style>"
)


def dsa_rodape(fixo=False):
    # na aba do assistente fica fixo embaixo da caixa de escrever (no meio da pagina ficava entre a conversa e o chat)
    st.html(
        _CSS_RODAPE + '<div id="dug-rodape"' + (' class="fixo"' if fixo else '') + '>'
        '<span>Desenvolvido por <b>GBMTECH</b></span>'
        f'<a href="{_INSTA}" target="_blank" rel="noopener"><i class="insta"></i>@gbmtech_</a>'
        f'<a href="{_ZAP}" target="_blank" rel="noopener"><i class="zap"></i>(61) 98383-3004</a>'
        "</div>"
    )

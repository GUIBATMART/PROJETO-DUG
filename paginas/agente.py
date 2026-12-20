# Aba 2: Assistente Dug Business (analista de liquidez) com chat proprio.
# Usa so dados reais: ouro futuro GC=F do Yahoo Finance, velas M15 (nada inventado).
import os
import sys

import pandas as pd
import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agentes import MODELO_PADRAO, dsa_cria_agentes, dsa_roda  # noqa: E402
from comum import ORIGEM_YAHOO, dsa_analisa, dsa_contexto, dsa_extrai_dados_ouro  # noqa: E402
from grafico_simulador import dsa_ouro_real  # noqa: E402


def dsa_m15_com_m1(h15):
    try:
        base, tf = dsa_ouro_real()
    except Exception:
        return h15
    if base is None or tf == "M15" or len(base) < 100:
        return h15
    base = base.tz_convert("UTC") if base.index.tz is not None else base.tz_localize("UTC")
    m15 = base.resample("15min", label="left", closed="left").agg(
        {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    passo = pd.Timedelta(minutes=1 if tf == "M1" else 5)
    if base.index[-1] + passo < m15.index[-1] + pd.Timedelta(minutes=15):
        m15 = m15.iloc[:-1]                       # ultima M15 ainda incompleta
    if m15.empty:
        return h15
    h15 = h15.tz_convert("UTC") if h15.index.tz is not None else h15.tz_localize("UTC")
    return pd.concat([h15[h15.index < m15.index[0]], m15])

st.sidebar.title("Assistente Dug Business")
st.sidebar.markdown("""
- Conhece todas as regras do scanner: topo/fundo válido ("N"), captura, CHoCH + BOS, estrutura 1-2-3, POI, nota.
- **Analisar com IA** cruza a liquidez com as notícias do ouro.
- Não envia ordens e não é recomendação de investimento.
""")
so_bos = st.sidebar.checkbox("Só níveis a favor da tendência", value=st.session_state.get("dsa_so_bos", False))
st.session_state["dsa_so_bos"] = so_bos
modelo = st.sidebar.text_input("Modelo Groq", MODELO_PADRAO)
if st.sidebar.button("Limpar conversa"):
    st.session_state.dsa_chat = []

# Cara de chat: baloes (usuario a direita), letra normal, sem titulos grandes e tabela rolando dentro do balao
st.html("""<style>
.dug-tit{font-size:1.3rem;font-weight:700;line-height:1.3;margin:.2rem 0 .1rem}
[data-testid=stChatMessage]:not(#a):not(#b){background:transparent!important;padding:.15rem 0!important;gap:0;width:100%;justify-content:flex-start!important}
[data-testid=stChatMessage] [data-testid^=stChatMessageAvatar]{display:none}
[data-testid=stChatMessageContent]:not(#a){margin:0 auto 0 0!important;flex:0 1 auto;max-width:85%;min-width:0;padding:.55rem .85rem;border-radius:18px 18px 18px 4px;
 background:rgba(128,128,128,.16)}
[data-testid=stChatMessage]:not(#a):not(#b):has([data-testid=stChatMessageAvatarUser]){justify-content:flex-end!important}
[data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]) [data-testid=stChatMessageContent]:not(#a):not(#b){margin:0 0 0 auto!important;
 border-radius:18px 18px 4px 18px;background:rgba(227,167,47,.22)}
[data-testid=stChatMessageContent] *{font-size:.95rem!important;line-height:1.45!important}
[data-testid=stChatMessageContent] h1,[data-testid=stChatMessageContent] h2,[data-testid=stChatMessageContent] h3,
[data-testid=stChatMessageContent] h4,[data-testid=stChatMessageContent] h5,[data-testid=stChatMessageContent] h6{
 font-weight:700!important;margin:.35rem 0 .2rem!important;padding:0!important}
[data-testid=stChatMessageContent] [data-testid=stHeaderActionElements]{display:none}
[data-testid=stChatMessageContent] table{display:block;overflow-x:auto;max-width:100%}
[data-testid=stChatMessageContent] th,[data-testid=stChatMessageContent] td{padding:.25rem .5rem!important;font-size:.85rem!important}
[data-testid=stMain]{overflow-x:hidden}
</style>""")
st.markdown('<div class="dug-tit">Assistente Dug Business</div>', unsafe_allow_html=True)

tem_chave = bool(os.getenv("GROQ_API_KEY", "").strip())
if not tem_chave:
    st.warning("Configure GROQ_API_KEY (no .env ou nos Secrets do Streamlit) para usar o agente.")

# ultimo dado real que deu certo: usado se o Yahoo falhar (para nao ficar em branco)
_SALVO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados_salvos", "ouro_m15.pkl")
try:
    hist = dsa_extrai_dados_ouro()
except Exception:
    hist = None
origem = ORIGEM_YAHOO
if hist is not None and len(hist) >= 50:
    try:
        os.makedirs(os.path.dirname(_SALVO), exist_ok=True)
        hist.to_pickle(_SALVO)
    except OSError:
        pass
else:
    try:
        hist = pd.read_pickle(_SALVO)
        origem = ORIGEM_YAHOO + " — o Yahoo não respondeu agora; usando os últimos dados salvos"
    except Exception:
        hist = None
if hist is None or len(hist) < 50:
    st.error("O Yahoo Finance não devolveu os dados do ouro agora. Tente de novo em alguns minutos.")
    if st.button("Tentar de novo"):
        dsa_extrai_dados_ouro.clear()
        st.rerun()
    st.stop()
# Junta as velas M1 do Scanner (mais recentes) com o M15 de 30 dias: as duas abas mostram o mesmo momento
hist = dsa_m15_com_m1(hist)
dados = {"hist": hist, "origem": origem}
dados["so_bos"] = so_bos
st.session_state["dsa_dados"] = dados

niveis, tendencia = dsa_analisa(dados["hist"], dados["so_bos"])
contexto = dsa_contexto(dados["hist"], niveis, tendencia, dados["origem"])
st.caption(f"Dados: {dados['origem']} · última vela M15 {dados['hist'].index[-1]:%d/%m %H:%M} (UTC)")

if st.button("Analisar com IA", disabled=not tem_chave):
    with st.spinner("Os agentes estão analisando a liquidez e as notícias. Aguarde..."):
        _, time_agentes = dsa_cria_agentes(modelo)
        texto = dsa_roda(time_agentes, "Analise a liquidez do XAUUSD abaixo e cruze com as noticias de hoje "
                                       "que podem mover o ouro.\n\n" + contexto, modelo)
        if texto:
            st.session_state.setdefault("dsa_chat", []).append(("assistant", texto))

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
        lugar = st.empty()                    # um so elemento: a resposta entra no lugar do "Pensando..."
        with lugar.container(), st.spinner("Pensando..."):
            agente_liquidez, _ = dsa_cria_agentes(modelo)
            historico = "\n".join(f"{p}: {t}" for p, t in st.session_state.dsa_chat[-6:])
            texto = dsa_roda(agente_liquidez, f"Contexto atual:\n{contexto}\n\nConversa:\n{historico}", modelo)
        if texto:
            lugar.markdown(texto)
    if texto:
        st.session_state.dsa_chat.append(("assistant", texto))

with st.sidebar.expander("Dados que o assistente recebe"):
    st.code(contexto)

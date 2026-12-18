# Aba 2: Agente de IA (Analista de Liquidez) com chat proprio.
# Usa os mesmos dados da aba Scanner; se o usuario abrir esta aba primeiro, busca no Yahoo Finance.
import os
import sys

import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agentes import MODELO_PADRAO, dsa_cria_agentes, dsa_roda  # noqa: E402
from comum import (FONTES, ORIGEM_YAHOO, dsa_analisa, dsa_contexto,  # noqa: E402
                   dsa_dados_exemplo, dsa_extrai_dados_ouro, dsa_le_csv_mt5, dsa_para_m15)

st.sidebar.title("Agente de IA")
st.sidebar.markdown("""
- O analista conhece a metodologia do topo/fundo válido ("N") e a captura de liquidez.
- **Analisar com IA** cruza a liquidez com as notícias do ouro.
- Não envia ordens e não é recomendação de investimento.
""")
fonte = st.sidebar.radio("Dados para o agente", FONTES,
                         index=FONTES.index(st.session_state.get("dsa_fonte", FONTES[0])))
st.session_state["dsa_fonte"] = fonte
so_bos = st.sidebar.checkbox("Só níveis a favor da tendência", value=st.session_state.get("dsa_so_bos", False))
st.session_state["dsa_so_bos"] = so_bos
modelo = st.sidebar.text_input("Modelo Groq", MODELO_PADRAO)
if st.sidebar.button("Limpar conversa"):
    st.session_state.dsa_chat = []

st.title("🤖 Agente de IA — Analista de Liquidez")

tem_chave = bool(os.getenv("GROQ_API_KEY", "").strip())
if not tem_chave:
    st.warning("Configure GROQ_API_KEY (no .env ou nos Secrets do Streamlit) para usar o agente.")

dados = None
if fonte == FONTES[0]:
    try:
        hist = dsa_extrai_dados_ouro()
    except Exception:
        hist = None
    if hist is None or len(hist) < 50:
        st.error("O Yahoo Finance não devolveu dados agora. Escolha CSV do MT5 ou dados de exemplo na barra lateral.")
        st.stop()
    dados = {"hist": hist, "origem": ORIGEM_YAHOO}
elif fonte == FONTES[1]:
    arquivo = st.file_uploader("Arquivo de barras exportado do MT5 (M1, M5 ou M15)", type=["csv", "txt"])
    if arquivo is not None:
        dados = {"hist": dsa_para_m15(dsa_le_csv_mt5(arquivo.getvalue().decode("utf-8", errors="ignore"))),
                 "origem": f"CSV do MT5 ({arquivo.name})"}
    elif st.session_state.get("dsa_dados", {}).get("origem", "").startswith("CSV"):
        dados = st.session_state["dsa_dados"]
    else:
        st.info("Envie o CSV do MT5 para o agente analisar.")
        st.stop()
else:
    dados = {"hist": dsa_dados_exemplo(), "origem": "dados de exemplo (inventados)"}
if len(dados["hist"]) < 50:
    st.warning("Poucas velas para analisar (mínimo 50 velas M15).")
    st.stop()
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
        with st.spinner("Pensando..."):
            agente_liquidez, _ = dsa_cria_agentes(modelo)
            historico = "\n".join(f"{p}: {t}" for p, t in st.session_state.dsa_chat[-6:])
            texto = dsa_roda(agente_liquidez, f"Contexto atual:\n{contexto}\n\nConversa:\n{historico}", modelo)
            if texto:
                st.markdown(texto)
    if texto:
        st.session_state.dsa_chat.append(("assistant", texto))

with st.expander("Contexto enviado ao agente"):
    st.code(contexto)

# Dug Business (PROJETO DUG): app com duas abas
#   1) Scanner de Liquidez (o simulador)
#   2) Agente de IA (analista de liquidez com chat)
# Main file path no Streamlit Cloud: streamlit_app.py
import streamlit as st

from tema import dsa_tema

st.set_page_config(page_title="Dug Business", page_icon="imagens/icone.png", layout="wide")
# Logo no cabecalho (no modo claro o tema.py troca pela versao de texto escuro)
st.logo("imagens/logo_escuro.svg", size="large")

paginas = st.navigation([
    st.Page("paginas/scanner.py", title="Scanner de Liquidez", icon=":material/show_chart:", default=True),
    st.Page("paginas/agente.py", title="Agente de IA", icon=":material/smart_toy:"),
], position="sidebar")
# Tema claro/escuro do site todo (abre no escuro; o botao do simulador troca tudo)
dsa_tema()
paginas.run()

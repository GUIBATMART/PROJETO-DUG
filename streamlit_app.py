# PROJETO DUG: app com duas abas
#   1) Scanner de Liquidez XAUUSD (grafico, niveis e tabela)
#   2) Agente de IA (analista de liquidez com chat)
# Main file path no Streamlit Cloud: streamlit_app.py
import streamlit as st

st.set_page_config(page_title="Scanner de Liquidez XAUUSD", page_icon=":chart_with_upwards_trend:", layout="wide")

paginas = st.navigation([
    st.Page("paginas/scanner.py", title="Scanner de Liquidez", icon=":material/show_chart:", default=True),
    st.Page("paginas/agente.py", title="Agente de IA", icon=":material/smart_toy:"),
], position="sidebar")
paginas.run()

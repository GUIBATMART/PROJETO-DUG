# Dug Business (PROJETO DUG): app com duas abas
#   1) Scanner de Liquidez (o simulador)
#   2) Assistente Dug Business (analista de liquidez com chat)
# Main file path no Streamlit Cloud: streamlit_app.py
import importlib
import os
import sys

import streamlit as st

# O Streamlit Cloud baixa o codigo novo mas pode manter na memoria a versao antiga dos modulos
# do projeto. Recarrega os que mudaram (na ordem das dependencias).
_MODULOS = ("liq_engine", "comum", "agentes", "tema", "grafico_simulador")
_datas = sys.modules.setdefault("_dsa_datas_modulos", type(sys)("_dsa_datas_modulos")).__dict__
_mudou = False
for _nome in _MODULOS:
    _m = sys.modules.get(_nome)
    _arq = getattr(_m, "__file__", None)
    if _arq and os.path.exists(_arq):
        _data = os.path.getmtime(_arq)
        if _mudou or _datas.get(_nome, _data) != _data:
            importlib.reload(_m)   # recarrega tambem os que vem depois (dependem dele)
            _mudou = True
        _datas[_nome] = _data

from tema import dsa_tema, dsa_rodape  # noqa: E402

st.set_page_config(page_title="Dug Business", page_icon="imagens/icone.png", layout="wide")
# Logo no cabecalho (no modo claro o tema.py troca pela versao de texto escuro)
st.logo("imagens/logo_escuro.svg", size="large")

paginas = st.navigation([
    st.Page("paginas/scanner.py", title="Scanner de Liquidez", icon=":material/show_chart:", default=True),
    st.Page("paginas/agente.py", title="Assistente Dug Business", icon=":material/smart_toy:"),
], position="sidebar")
# Tema claro/escuro do site todo (abre no escuro; o botao do simulador troca tudo)
dsa_tema()
paginas.run()
dsa_rodape(lateral=paginas.url_path == "agente")

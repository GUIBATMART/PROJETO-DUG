# Aba 1: o simulador do Scanner de Liquidez e POI, igual ao site publicado. Sem IA.
import os
import sys

import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import grafico_simulador  # noqa: E402
from painel_lateral import dsa_painel_lateral  # noqa: E402

# Ocupa a pagina inteira, como o site do simulador
st.markdown("<style>.block-container{padding:2.6rem 0 1rem;max-width:100%}</style>", unsafe_allow_html=True)
grafico_simulador.dsa_simulador()
dsa_painel_lateral()

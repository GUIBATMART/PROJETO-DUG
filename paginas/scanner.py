# Aba 1: Scanner de Liquidez XAUUSD (grafico, niveis e tabela). Sem IA.
import os
import sys

import pandas as pd
import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comum import (FONTES, ORIGEM_YAHOO, dsa_analisa, dsa_dados_exemplo,  # noqa: E402
                   dsa_extrai_dados_ouro, dsa_le_csv_mt5, dsa_para_m15)
import importlib  # noqa: E402

import grafico_simulador  # noqa: E402

importlib.reload(grafico_simulador)   # o Streamlit Cloud as vezes guarda a versao antiga na memoria

st.sidebar.title("Instruções")
st.sidebar.markdown("""
### Como utilizar:

- Escolha a fonte dos dados: Yahoo Finance (ouro futuro **GC=F**), o **CSV do MT5** ou dados de exemplo.
- O scanner marca os **topos e fundos válidos** (padrão "N") do M15 e as capturas.
- Na aba **Agente de IA** você conversa com o analista sobre estes níveis.

### CSV do MT5:
*Exibir → Símbolos → Barras → XAUUSD (M1, M5 ou M15) → Exportar barras.*

### Finalidade:
Apoio à leitura de liquidez do XAUUSD. O app não envia ordens.
""")
so_bos = st.sidebar.checkbox("Só níveis a favor da tendência (ignorar os de CHoCH)",
                             value=st.session_state.get("dsa_so_bos", False))
st.session_state["dsa_so_bos"] = so_bos

st.title(":chart_with_upwards_trend: Scanner de Liquidez XAUUSD")
st.header("Topos e fundos válidos M15")

fonte = st.radio("Fonte dos dados", FONTES, horizontal=True,
                 index=FONTES.index(st.session_state.get("dsa_fonte", FONTES[0])))
st.session_state["dsa_fonte"] = fonte

hist, origem_dados = pd.DataFrame(), ""
base = None   # velas mais finas para o grafico (M1 do CSV); se None, usa as M15
if fonte == FONTES[0]:
    with st.spinner("Buscando os dados em tempo real. Aguarde..."):
        try:
            hist = dsa_extrai_dados_ouro()
        except Exception as erro:  # rede, limite do Yahoo etc.
            st.error(f"Não consegui baixar do Yahoo Finance: {erro}")
    if hist.empty:
        st.error("O Yahoo Finance não devolveu dados agora. Tente de novo ou use o CSV do MT5.")
        st.stop()
    origem_dados = ORIGEM_YAHOO
elif fonte == FONTES[1]:
    arquivo = st.file_uploader("Arquivo de barras exportado do MT5", type=["csv", "txt"])
    if arquivo is not None:
        base = dsa_le_csv_mt5(arquivo.getvalue().decode("utf-8", errors="ignore"))
        hist = dsa_para_m15(base)
        origem_dados = f"CSV do MT5 ({arquivo.name})"
    elif st.session_state.get("dsa_dados", {}).get("origem", "").startswith("CSV"):
        hist = st.session_state["dsa_dados"]["hist"]          # CSV enviado antes de trocar de aba
        base = st.session_state["dsa_dados"].get("base")
        origem_dados = st.session_state["dsa_dados"]["origem"]
else:
    hist = dsa_dados_exemplo()
    origem_dados = "dados de exemplo (inventados)"
    st.info("Dados inventados, só para ver a página funcionando.")

if hist.empty or len(hist) < 50:
    if origem_dados:  # no CSV, so avisa depois que um arquivo foi enviado
        st.warning("Poucas velas para analisar (mínimo 50 velas M15).")
    st.stop()

# Guarda para a aba do agente usar os mesmos dados
st.session_state["dsa_dados"] = {"hist": hist, "origem": origem_dados, "so_bos": so_bos, "base": base}

niveis, tendencia = dsa_analisa(hist, so_bos)
ativos = [n for n in niveis if n["estado"] == "ativo"]
preco = float(hist["Close"].iloc[-1])
acima = [n for n in ativos if n["topo"] and n["preco"] > preco]
abaixo = [n for n in ativos if not n["topo"] and n["preco"] < preco]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Último fechamento M15", f"{preco:.2f}")
c2.metric("Tendência M15", {1: "Alta", -1: "Baixa", 0: "Indefinida"}[int(tendencia[-1])])
c3.metric("Topo válido mais próximo", f"{min(acima, key=lambda n: n['preco'])['preco']:.2f}" if acima else "—",
          f"{min(n['preco'] for n in acima) - preco:+.2f}" if acima else None)
c4.metric("Fundo válido mais próximo", f"{max(abaixo, key=lambda n: n['preco'])['preco']:.2f}" if abaixo else "—",
          f"{max(n['preco'] for n in abaixo) - preco:+.2f}" if abaixo else None)

# Grafico do simulador: velas mais finas disponiveis (M1) para ter M1/M5/M15
if fonte == FONTES[0]:
    try:
        base = grafico_simulador.dsa_ouro_m1()
    except Exception:
        base = None
    if base is None or base.empty:
        base = hist                      # sem M1 do Yahoo: mostra o M15
elif fonte == FONTES[2]:
    base = None   # o simulador gera os proprios dados de exemplo
if fonte != FONTES[2] and (base is None or len(base) <= len(hist)):
    base = hist
grafico_simulador.dsa_grafico_simulador(base, origem_dados, so_bos)

st.subheader("Níveis válidos")
tabela = pd.DataFrame([{"Tipo": n["tipo"], "Preço": round(n["preco"], 2), "Formado": n["formado"],
                        "Estado": n["estado"], "Captura": n["captura"],
                        "Como capturou": ("fechou além" if n["fechou_alem"] else "pavio") if n["captura"] is not None else "",
                        "Origem": "CHoCH" if n["choch"] else "BOS"} for n in reversed(niveis)])
st.dataframe(tabela, use_container_width=True, hide_index=True)

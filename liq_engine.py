# Motor do Scanner de Liquidez (porta em Python das regras do indicador MT5)
# Mesmas regras de LiqScanner/Structure.mqh e do topo/fundo valido de Liquidity.mqh:
#   - swing de qualidade (p489): topo confirmado quando uma vela perde a minima da vela da maxima
#   - quebra por FECHAMENTO: Q1 alem do pavio, Q2 alem do corpo
#   - topo/fundo valido (padrao "N"): extremo da retracao que ficou antes de cada quebra
# Percorre so velas fechadas, em ordem: nada usa o futuro (sem repintura).

import re
from datetime import datetime, timezone

import numpy as np
import pandas as pd


def dsa_estrutura(df):
    """Retorna (quebras, tendencia) a partir de um DataFrame com Open/High/Low/Close em ordem cronologica."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("Open", "High", "Low", "Close"))
    n = len(df)
    tendencia = np.zeros(n, dtype=int)
    quebras = []
    if n < 3:
        return quebras, tendencia

    zz, hi, lo = 1, 0, 0
    trend, sh, sl, ph, pl = 0, -1, -1, -1, -1

    for t in range(1, n):
        # 1) confirmacao de topos/fundos (retrocesso de qualidade)
        if zz == 1:
            if h[t] >= h[hi]:
                hi = t
            elif l[t] < l[hi]:
                if trend == 1:
                    if sh < 0 or h[hi] > h[sh]:
                        sh = hi
                elif trend == 0:
                    sh = hi
                lo = hi + 1 + int(np.argmin(l[hi + 1:t + 1]))
                zz = -1
        else:
            if l[t] <= l[lo]:
                lo = t
            elif h[t] > h[lo]:
                if trend == -1:
                    if sl < 0 or l[lo] < l[sl]:
                        sl = lo
                elif trend == 0:
                    sl = lo
                hi = lo + 1 + int(np.argmax(h[lo + 1:t + 1]))
                zz = 1

        # 2) quebra para cima
        quebrou = False
        up = ph if trend == -1 else sh
        if 0 <= up < t and c[t] > max(o[up], c[up]):
            m = up + int(np.argmin(l[up:t + 1]))
            quebras.append(dict(idx=t, dir=1, choch=(trend == -1), tier=1 if c[t] > h[up] else 2,
                                nivel_idx=up, origem_idx=m))
            trend, pl, sh, sl, ph, quebrou = 1, m, -1, -1, -1, True

        # 3) quebra para baixo
        if not quebrou:
            dn = pl if trend == 1 else sl
            if 0 <= dn < t and c[t] < min(o[dn], c[dn]):
                m = dn + int(np.argmax(h[dn:t + 1]))
                quebras.append(dict(idx=t, dir=-1, choch=(trend == 1), tier=1 if c[t] < l[dn] else 2,
                                    nivel_idx=dn, origem_idx=m))
                trend, ph, sl, sh, pl = -1, m, -1, -1, -1

        tendencia[t] = trend
    return quebras, tendencia


def dsa_niveis_validos(df, quebras, so_bos=False):
    """Topos/fundos validos e suas capturas. Um nivel nasce no fechamento da vela da quebra
    e vale ate ser capturado (pavio ou fechamento alem)."""
    h, l, c = (df[k].to_numpy(float) for k in ("High", "Low", "Close"))
    tempos = df.index
    n = len(df)
    niveis, vistos = [], set()
    for q in quebras:
        if so_bos and q["choch"]:
            continue
        t, o = q["idx"], q["origem_idx"]
        if o <= q["nivel_idx"] or o >= t:
            continue                          # sem retracao entre a perna 1 e a quebra
        topo = q["dir"] < 0
        if (topo, o) in vistos:
            continue
        vistos.add((topo, o))
        preco = h[o] if topo else l[o]
        nv = dict(tipo="Topo válido" if topo else "Fundo válido", topo=topo, preco=float(preco),
                  origem=tempos[o], formado=tempos[t], choch=q["choch"], estado="ativo",
                  captura=None, extremo_captura=None, fechou_alem=None)
        for j in range(t + 1, n):
            if (h[j] > preco) if topo else (l[j] < preco):
                nv["estado"] = "capturado"
                nv["captura"] = tempos[j]
                nv["extremo_captura"] = float(h[j] if topo else l[j])
                nv["fechou_alem"] = bool(c[j] > preco) if topo else bool(c[j] < preco)
                break
        niveis.append(nv)
    return niveis


########## Dados ##########

def dsa_le_csv_mt5(texto):
    """Le o CSV de barras exportado do MT5 (ou qualquer CSV com data, hora, abertura, maxima, minima, fechamento)."""
    padrao = re.compile(r"(\d{4})[.\-/](\d{2})[.\-/](\d{2})[\sT,;]+(\d{1,2}):(\d{2})(?::(\d{2}))?")
    linhas = []
    for linha in texto.splitlines():
        m = padrao.search(linha)
        if not m:
            continue
        nums = [x for x in re.split(r"[\t;, ]+", linha[m.end():]) if x]
        try:
            o, h, l, c = (float(x) for x in nums[:4])
        except ValueError:
            continue
        if h < l:
            continue
        ts = datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), int(m[6] or 0), tzinfo=timezone.utc)
        linhas.append((ts, o, h, l, c))
    df = pd.DataFrame(linhas, columns=["Date", "Open", "High", "Low", "Close"]).set_index("Date").sort_index()
    return df[~df.index.duplicated()]


def dsa_para_m15(df):
    """Agrupa velas menores em M15 (velas ja em M15 passam iguais)."""
    if df.empty:
        return df
    return df.resample("15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()


def dsa_dados_exemplo(semente=4127, velas=12 * 96):
    """Velas M15 inventadas, so para demonstrar a pagina sem internet."""
    rng = np.random.default_rng(semente)
    t0 = pd.Timestamp("2026-12-01", tz="UTC")
    p, drift, resto, linhas = 2650.0, 0.0, 0, []
    t = t0
    while len(linhas) < velas:
        if t.weekday() >= 5:
            t += pd.Timedelta(minutes=15)
            continue
        if resto <= 0:
            resto, drift = int(rng.integers(10, 40)), rng.normal(0, 0.6)
        resto -= 1
        sess = 1.6 if 12 <= t.hour < 17 else 1.2 if 7 <= t.hour < 12 else 0.7
        passos = p + np.cumsum(rng.normal(drift / 6, 0.9 * sess, 6))
        o, c = p, passos[-1]
        linhas.append((t, round(o, 2), round(max(o, passos.max()), 2), round(min(o, passos.min()), 2), round(c, 2)))
        p, t = c, t + pd.Timedelta(minutes=15)
    return pd.DataFrame(linhas, columns=["Date", "Open", "High", "Low", "Close"]).set_index("Date")

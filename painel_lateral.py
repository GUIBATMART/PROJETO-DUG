# Barra lateral do Scanner: preco atual do ouro e as noticias fortes do dia (agenda economica).
import json
import os

import pandas as pd
import requests
import streamlit as st

from grafico_simulador import dsa_ouro_real

FUSO = "America/Sao_Paulo"                     # horarios mostrados em Brasilia
_AGENDA_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
_AGENDA_SALVA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados_salvos", "agenda.json")

_CSS = (
    "<style>"
    ".dug-lat{font-size:.85rem;line-height:1.35}"
    ".dug-lat.sep{border-top:1px solid rgba(128,128,128,.25);padding-top:.9rem}"
    ".dug-lat .ev .pt{min-width:.8rem;font-size:.7rem;padding-top:.15rem}"
    ".dug-lat .rot{font-size:.72rem;opacity:.6;text-transform:uppercase;letter-spacing:.04em;margin:0 0 .25rem}"
    ".dug-lat .preco{font-size:1.55rem;font-weight:700;line-height:1.15}"
    ".dug-lat .sobe{color:#26a269}.dug-lat .desce{color:#e5484d}"
    ".dug-lat .peq{font-size:.72rem;opacity:.6}"
    ".dug-lat .ev{display:flex;gap:.6rem;padding:.35rem 0;border-top:1px solid rgba(128,128,128,.18)}"
    ".dug-lat .ev:first-of-type{border-top:0}"
    ".dug-lat .ev .h{font-weight:700;min-width:2.9rem;font-variant-numeric:tabular-nums}"
    ".dug-lat .ev.passou{opacity:.4}"
    ".dug-lat .ev .seta{font-size:.7rem;opacity:.65;display:block}"
    ".dug-lat .dia{font-size:.75rem;font-weight:700;opacity:.75;margin:.6rem 0 .1rem}"
    "</style>"
)


# ---------- 1. preco do ouro ----------

def _sessao(idx):
    # o dia de negociacao do ouro (CME) vira as 17h de Nova York
    ny = idx.tz_convert("America/New_York")
    return (ny + pd.Timedelta(hours=7)).date


def dsa_preco_ouro():
    hist, tf = dsa_ouro_real()
    if hist is None or len(hist) < 2:
        return None
    sess = pd.Series(_sessao(hist.index), index=hist.index)
    ultimo = float(hist["Close"].iloc[-1])
    anteriores = hist["Close"][sess != sess.iloc[-1]]
    ref = float(anteriores.iloc[-1]) if len(anteriores) else float(hist["Open"].iloc[0])
    hoje = hist[sess == sess.iloc[-1]]
    return {"preco": ultimo, "var": ultimo - ref, "pct": (ultimo / ref - 1) * 100,
            "max": float(hoje["High"].max()), "min": float(hoje["Low"].min()),
            "hora": hist.index[-1].tz_convert(FUSO), "tf": tf}


def _bloco_preco():
    p = dsa_preco_ouro()
    if p is None:
        st.html(_CSS + '<div class="dug-lat"><div class="rot">Ouro agora</div>'
                '<div class="peq">O Yahoo não respondeu agora. Tente de novo em alguns minutos.</div></div>')
        return
    classe = "sobe" if p["var"] >= 0 else "desce"
    sinal = "+" if p["var"] >= 0 else "−"
    st.html(
        _CSS + '<div class="dug-lat"><div class="rot">Ouro agora (GC=F)</div>'
        f'<div class="preco">US$ {p["preco"]:,.2f}</div>'
        f'<div class="{classe}"><b>{sinal}{abs(p["var"]):,.2f} ({sinal}{abs(p["pct"]):.2f}%)</b> no dia</div>'
        f'<div class="peq">Máx {p["max"]:,.2f} · Mín {p["min"]:,.2f}</div>'
        f'<div class="peq">Última vela {p["hora"]:%d/%m %H:%M} (Brasília) · Yahoo, atraso de alguns minutos</div></div>'
    )


# ---------- 2. sessao do mercado ----------

# (nome, fuso da cidade, abre, fecha) no horario local de cada praca
SESSOES = (("Ásia (Tóquio)", "Asia/Tokyo", 9, 18),
           ("Londres", "Europe/London", 8, 17),
           ("Nova York", "America/New_York", 8, 17))


def _fechado_fim_de_semana(t):
    # ouro (CME) fecha sexta 17h e reabre domingo 18h de Nova York
    ny = t.tz_convert("America/New_York")
    return (ny.weekday() == 4 and ny.hour >= 17) or ny.weekday() == 5 or (ny.weekday() == 6 and ny.hour < 18)


def _proxima_abertura(fuso, abre, agora):
    loc = agora.tz_convert(fuso)
    t = loc.normalize() + pd.Timedelta(hours=abre)
    while t <= loc or t.weekday() >= 5:
        t = (t + pd.Timedelta(days=1)).normalize() + pd.Timedelta(hours=abre)
        t = t.tz_localize(None).tz_localize(fuso)
    return t.tz_convert(FUSO)


def dsa_sessoes(agora=None):
    agora = agora or pd.Timestamp.now(tz=FUSO)
    fim_semana = _fechado_fim_de_semana(agora)
    linhas = []
    for nome, fuso, abre, fecha in SESSOES:
        loc = agora.tz_convert(fuso)
        aberta = (not fim_semana) and loc.weekday() < 5 and abre <= loc.hour < fecha
        if aberta:
            fim = (loc.normalize() + pd.Timedelta(hours=fecha)).tz_convert(FUSO)
            linhas.append({"nome": nome, "aberta": True, "quando": fim, "falta": fim - agora})
        else:
            ini = _proxima_abertura(fuso, abre, agora)
            linhas.append({"nome": nome, "aberta": False, "quando": ini, "falta": ini - agora})
    return linhas, fim_semana


def _dur(td):
    m = int(td.total_seconds() // 60)
    return f"{m // 60}h{m % 60:02d}" if m >= 60 else f"{m} min"


def _bloco_sessoes():
    linhas, fim_semana = dsa_sessoes()
    html = _CSS + '<div class="dug-lat sep"><div class="rot">Sessão do mercado</div>'
    if fim_semana:
        html += '<div class="peq" style="margin-bottom:.3rem">Fim de semana: ouro fechado até domingo 18h de Nova York.</div>'
    for x in linhas:
        if x["aberta"]:
            html += (f'<div class="ev"><span class="pt sobe">●</span><span><b>{x["nome"]}</b> aberta'
                     f'<span class="seta">fecha às {x["quando"]:%H:%M} (em {_dur(x["falta"])})</span></span></div>')
        else:
            html += (f'<div class="ev passou-n"><span class="pt" style="opacity:.4">○</span><span>{x["nome"]}'
                     f'<span class="seta">abre {x["quando"]:%a %H:%M} (em {_dur(x["falta"])})</span></span></div>')
    html += ('<div class="peq" style="margin-top:.4rem">Horário de Brasília. A liquidez costuma ser capturada '
             'na abertura de Londres e de Nova York.</div></div>')
    dias = {"Mon": "seg", "Tue": "ter", "Wed": "qua", "Thu": "qui", "Fri": "sex", "Sat": "sáb", "Sun": "dom"}
    for en, pt in dias.items():
        html = html.replace(f"abre {en} ", f"abre {pt} ")
    st.html(html)


# ---------- 3. noticias fortes (agenda economica) ----------

@st.cache_data(ttl=3600, show_spinner=False)
def _baixa_agenda():
    try:
        r = requests.get(_AGENDA_URL, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        dados = r.json()
        if isinstance(dados, list):
            try:
                os.makedirs(os.path.dirname(_AGENDA_SALVA), exist_ok=True)
                with open(_AGENDA_SALVA, "w", encoding="utf-8") as f:
                    json.dump(dados, f)
            except OSError:
                pass
            return dados
    except Exception:
        pass
    try:                                       # ultima agenda que deu certo
        with open(_AGENDA_SALVA, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def dsa_noticias_fortes(agora=None):
    dados = _baixa_agenda()
    if dados is None:
        return None
    agora = agora or pd.Timestamp.now(tz=FUSO)
    hoje = agora.normalize()
    eventos = []
    for e in dados:
        if e.get("country") != "USD" or e.get("impact") != "High":
            continue
        try:
            t = pd.Timestamp(e["date"]).tz_convert(FUSO)
        except Exception:
            continue
        if hoje <= t.normalize() <= hoje + pd.Timedelta(days=1):
            eventos.append({"t": t, "titulo": e.get("title", ""), "prev": e.get("forecast") or "",
                            "ant": e.get("previous") or ""})
    return sorted(eventos, key=lambda x: x["t"])


def _bloco_noticias():
    agora = pd.Timestamp.now(tz=FUSO)
    ev = dsa_noticias_fortes(agora)
    html = _CSS + '<div class="dug-lat sep"><div class="rot">Notícias fortes do dólar</div>'
    if ev is None:
        html += '<div class="peq">Não consegui carregar a agenda econômica agora.</div></div>'
        st.html(html)
        return
    for rotulo, dia in (("Hoje", agora.normalize()), ("Amanhã", agora.normalize() + pd.Timedelta(days=1))):
        do_dia = [e for e in ev if e["t"].normalize() == dia]
        html += f'<div class="dia">{rotulo} · {dia:%d/%m}</div>'
        if not do_dia:
            html += '<div class="peq">Nenhuma notícia de alto impacto.</div>'
        for e in do_dia:
            passou = " passou" if e["t"] < agora - pd.Timedelta(minutes=5) else ""
            hora = f'{e["t"]:%H:%M}'
            detalhe = " · ".join(x for x in (f'prev. {e["prev"]}' if e["prev"] else "",
                                            f'ant. {e["ant"]}' if e["ant"] else "") if x)
            html += (f'<div class="ev{passou}"><span class="h">{hora}</span><span>{e["titulo"]}'
                     + (f'<span class="seta">{detalhe}</span>' if detalhe else "") + '</span></div>')
    html += ('<div class="peq" style="margin-top:.5rem">Horário de Brasília. Fonte: Forex Factory. '
             'Perto dessas notícias o ouro costuma dar picos: cuidado com entradas.</div></div>')
    st.html(html)


@st.fragment(run_every="60s")
def _atualiza():
    _bloco_preco()
    _bloco_sessoes()
    _bloco_noticias()


def dsa_painel_lateral():
    with st.sidebar:
        _atualiza()

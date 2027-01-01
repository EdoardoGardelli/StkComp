# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Fondi personali: andamento complessivo di un gruppo di titoli, in una sola valuta.

Due tipi di fondo:
- "p", percentuali: ogni titolo ha un peso, riportato al valore scelto all'inizio di ogni mese. Parte da 100.
- "a", acquisti: quantita', data e prezzo. L'andamento percentuale non conta i versamenti come guadagno
  (rendimento "time-weighted"); il guadagno in denaro e' valore di oggi meno quanto speso.
Dividendi, commissioni e tasse sono esclusi. Qui non si scarica nulla: i prezzi li fornisce app.py.
"""
import datetime as dt
import math
import re

import numpy as np
import pandas as pd

import monete

CENTESIMI = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS"}
SIMBOLO = re.compile(r"^[A-Za-z0-9.\-^=&]{1,24}$")
MASSIMO = 40


class FondoErrore(Exception):
    """Messaggio per l'utente, con gli argomenti da inserire nel testo tradotto."""


def _numero(x, massimo):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not 0 < x <= massimo:
        raise FondoErrore("Controlla i numeri inseriti nel fondo.")
    return float(x)


def leggi(d):
    """Controlla la richiesta della pagina e rende (tipo, valuta, voci)."""
    tipo, valuta, voci = d.get("tipo"), d.get("valuta"), d.get("voci")
    if tipo not in ("p", "a") or valuta not in monete.CODICI or not isinstance(voci, list) or not 0 < len(voci) <= MASSIMO:
        raise FondoErrore("Controlla i numeri inseriti nel fondo.")
    out = []
    for v in voci:
        s = v.get("s")
        if not isinstance(s, str) or not SIMBOLO.match(s):
            raise FondoErrore("Controlla i numeri inseriti nel fondo.")
        if tipo == "p":
            out.append({"s": s, "peso": _numero(v.get("peso"), 100)})
            continue
        try:
            g = dt.date.fromisoformat(v.get("d"))
        except (TypeError, ValueError):
            raise FondoErrore("Inserisci la data di ogni acquisto.")
        if not dt.date(1990, 1, 1) <= g <= dt.date.today():
            raise FondoErrore("La data di acquisto di {0} non è valida.", s)
        out.append({"s": s, "q": _numero(v.get("q"), 1e12), "d": g, "p": None if v.get("p") is None else _numero(v["p"], 1e12)})
    return tipo, valuta, out


def _giorni(s):
    """Un valore per giorno. Chi non tratta nel fine settimana ha a volte un valore attuale di sabato: diventa quello di venerdi'."""
    s = s[~s.index.duplicated(keep="last")].sort_index()
    sempre = (s.index.dayofweek >= 5).mean() > .1
    return (s if sempre else monete.feriali(s)), sempre


def prezzi(simboli, valuta, storia):
    """Tabella giorno x titolo nella valuta del fondo, e per ogni titolo {valuta, cambio, chiusura, frazionamenti}."""
    dati, serie, sempre = {}, {}, True
    for s in simboli:
        c, fr, v = storia(s)
        if not v:
            raise FondoErrore("Non conosco la valuta di {0}: toglilo dal fondo.", s)
        serie[s], x = _giorni(c)
        sempre = sempre and x
        b = CENTESIMI.get(v, v)
        dati[s] = {"valuta": v, "base": b, "div": 100 if b != v else 1, "fraz": fr, "serie": serie[s]}
    griglia = pd.DatetimeIndex(sorted(set().union(*(c.index for c in serie.values()))))
    if not sempre:
        griglia = griglia[griglia.dayofweek < 5]

    def in_dollari(c):  # unita' di c per un dollaro, sui giorni della griglia
        if c == "USD":
            return pd.Series(1.0, index=griglia)
        x = _giorni(storia(c + "=X")[0])[0]
        return x.reindex(x.index.union(griglia)).ffill().bfill().reindex(griglia)
    fondo = None
    tab = {}
    for s in simboli:
        k = dati[s]
        if k["base"] == valuta:
            k["cambio"] = pd.Series(1.0, index=griglia)
        else:
            fondo = in_dollari(valuta) if fondo is None else fondo
            k["cambio"] = fondo / in_dollari(k["base"])
        k["chiusura"] = serie[s].reindex(serie[s].index.union(griglia)).ffill().reindex(griglia)
        tab[s] = k["chiusura"] / k["div"] * k["cambio"]
    return pd.DataFrame(tab), dati


def _pulito(v):
    return [None if not math.isfinite(x) else float(f"{x:.7g}") for x in v]


def calcola(d, storia):
    tipo, valuta, voci = leggi(d)
    simboli = list(dict.fromkeys(v["s"] for v in voci))
    T, dati = prezzi(simboli, valuta, storia)
    r = _percentuali(T, voci) if tipo == "p" else _acquisti(T, voci, dati)
    T = T.loc[r["giorni"][0]:].reindex(r["giorni"])
    return {"tipo": tipo, "valuta": valuta, "d": [str(x.date()) for x in r["giorni"]], "c": _pulito(r["indice"]),
            "v": _pulito(r["valore"]) if "valore" in r else None, "k": _pulito(r["speso"]) if "speso" in r else None,
            "titoli": [{"s": s, "valuta": dati[s]["valuta"], "c": _pulito(T[s]), **r["titoli"][s]} for s in simboli], "acquisti": r.get("acquisti", [])}


def _percentuali(T, voci):
    T = T.dropna()
    if len(T) < 2:
        raise FondoErrore("I titoli scelti non hanno un periodo in comune: il fondo non si può calcolare.")
    peso = {}
    for v in voci:
        peso[v["s"]] = peso.get(v["s"], 0) + v["peso"]
    tot = sum(peso.values())
    if abs(tot - 100) > .05:
        raise FondoErrore("Le percentuali devono fare 100.")
    w, P, mesi = np.array([peso[s] / tot for s in T.columns]), T.to_numpy(), T.index.month
    quote, ind = w * 100 / P[0], [100.0]
    for i in range(1, len(P)):
        if mesi[i] != mesi[i - 1]:  # primo giorno del mese: si riparte dai pesi scelti, ai prezzi della chiusura precedente
            quote = w * ind[-1] / P[i - 1]
        ind.append(float(quote @ P[i]))
    ora = quote * P[-1] / ind[-1] * 100
    return {"giorni": T.index, "indice": ind, "titoli": {s: {"peso": peso[s], "ora": round(float(x), 2)} for s, x in zip(T.columns, ora)}}


def _acquisti(T, voci, dati):
    G = T.index
    ult = len(G) - 1
    val, speso, flussi = np.zeros(len(G)), np.zeros(len(G)), np.zeros(len(G))
    tit = {s: {"q": 0.0, "costo": 0.0} for s in T.columns}
    righe, primo = [], ult
    for v in voci:
        s, k = v["s"], dati[v["s"]]
        g = pd.Timestamp(v["d"])
        i = min(int(G.searchsorted(g)), ult)        # giorno di borsa chiusa: vale il primo giorno utile
        p0 = T[s].iloc[i]
        if not math.isfinite(p0):
            raise FondoErrore("Yahoo Finance non ha prezzi di {0} alla data dell'acquisto.", s)
        fr = k["fraz"]
        # Yahoo riscrive i prezzi vecchi dopo un frazionamento: si adegua la quantita' comprata prima.
        suoi = k["serie"]
        j = min(int(suoi.index.searchsorted(g)), len(suoi) - 1)   # il suo giorno: una criptovaluta ha anche il sabato
        fattore = float(np.prod(fr[fr.index > max(g, suoi.index[j])].to_numpy())) if len(fr) else 1.0
        chiusura = float(suoi.iloc[j]) * fattore               # il prezzo che si vedeva davvero quel giorno
        p = v["p"] if v["p"] is not None else chiusura
        q = v["q"] * fattore
        costo = v["q"] * p / k["div"] * float(k["cambio"].iloc[i])
        pr = T[s].to_numpy()
        val[i:] += q * pr[i:]
        speso[i:] += costo
        flussi[i] += costo
        tit[s]["q"] += q
        tit[s]["costo"] += costo
        primo = min(primo, i)
        righe.append({"p": float(f"{p:.7g}"), "chiusura": float(f"{chiusura:.7g}"), "fattore": float(f"{fattore:.6g}"), "strano": abs(p / chiusura - 1) > .25})
    # Rendimento senza l'effetto dei versamenti: ogni giorno il denaro nuovo entra prima del movimento dei prezzi.
    ind, x, prima = [], 100.0, 0.0
    for i in range(primo, len(G)):
        x *= val[i] / (prima + flussi[i])
        prima = val[i]
        ind.append(x)
    # Il punto di partenza, 100, sta al giorno prima del primo acquisto: cosi' conta anche il movimento del primo giorno.
    g0 = G[primo - 1] if primo else G[0] - pd.Timedelta(days=1)
    giorni = G[primo:].insert(0, g0)
    for s, t in tit.items():
        t["valore"] = float(f"{t['q'] * T[s].iloc[-1]:.8g}")
        t["costo"] = float(f"{t['costo']:.8g}")
        t["q"] = float(f"{t['q']:.8g}")
    return {"giorni": giorni, "indice": [100.0, *ind], "valore": [float("nan"), *val[primo:]], "speso": [float("nan"), *speso[primo:]], "titoli": tit, "acquisti": righe}

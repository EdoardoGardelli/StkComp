# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Comparatore di titoli: piccolo server locale. I dati arrivano da Yahoo Finance tramite yfinance."""
import calendar
import datetime as dt
import json
import math
import os
import re
import sys
import threading
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen

import numpy as np
import pandas as pd
import yfinance as yf

import aggiorna
import foto
import fondi
import mercati
import monete
import notizie
import rete
import sec
import settori
import titolistato
import temi
import trad
from casa import CASA
from versione import VERSIONE

PORTA = int(os.environ.get("COMPARATORE_PORTA", "8765"))
QUI = os.path.dirname(os.path.abspath(__file__))
SIMBOLO = re.compile(r"^[A-Za-z0-9.\-^=&]{1,24}$")

_cache, _blocchi, _lock = {}, {}, threading.Lock()
_limite = threading.Semaphore(5)
if sys.platform == "darwin":
    rete.prepara()


class Errore(Exception):
    """Messaggio in italiano con segnaposto {0}: la pagina lo traduce usandolo come chiave."""
    def __init__(self, msg, codice=502, *a):
        super().__init__(msg.format(*a))
        self.codice, self.chiave, self.a = codice, msg, a

    def json(self):
        return {"errore": str(self), "k": self.chiave, "a": self.a}


def con_cache(chiave, durata, f):
    """Una sola richiesta a Yahoo per chiave, riusata finche' non scade. Gli errori non si salvano."""
    with _lock:
        b = _blocchi.setdefault(chiave, threading.Lock())
    with b:
        v = _cache.get(chiave)
        if v and time.time() - v[0] < durata:
            return v[1]
        r = f()
        _cache[chiave] = (time.time(), r)
        return r


def yahoo(f, tentativi=2):
    for i in range(tentativi):
        try:
            with _limite:
                return f()
        except Exception as e:
            nome = type(e).__name__
            if "RateLimit" in nome:
                raise Errore("Yahoo Finance sta limitando le richieste. Riprova tra qualche minuto.", 429)
            if i + 1 == tentativi:
                raise Errore("Yahoo Finance non ha risposto ({0}).", 502, nome)
            time.sleep(0.8)


def num(x):
    try:
        x = float(x)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


# ---------- valute ----------
CENTESIMI = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS"}


def valuta_base(c):
    return CENTESIMI.get(c, c)


def cambio_eur(c):
    c = valuta_base(c)
    if not c:
        return None
    if c == "EUR":
        return 1.0

    def f():
        h = yahoo(lambda: yf.Ticker(f"{c}EUR=X").history(period="5d"))
        s = h["Close"].dropna() if len(h) else []
        if not len(s):
            raise Errore("cambio assente")
        return float(s.iloc[-1])
    try:
        return con_cache(("fx", c), 6 * 3600, f)
    except Errore:
        return None


# ---------- ricerca ----------
MINORI = (".DU", ".HM", ".HA", ".MU", ".BE", ".SG", ".DUS", ".XC", ".XD")  # listini secondari: duplicati


def _yahoo_cerca(q):
    return con_cache(("q", q.lower()), 3600, lambda: yahoo(lambda: yf.Search(q, max_results=20, news_count=0, lists_count=0, recommended=0).quotes) or [])


def cerca(q):
    return [{"s": x["symbol"], "nome": x.get("longname") or x.get("shortname") or x["symbol"],
             "borsa": x.get("exchDisp") or x.get("exchange") or "", "campo": x.get("industry") or x.get("sector")}
            for x in _yahoo_cerca(q) if x.get("quoteType") == "EQUITY" and x.get("symbol")]


# Tutto cio' che ha una quotazione e non e' un'azione. I nomi li traduce la pagina.
TIPI = {"ETF": "ETF", "MUTUALFUND": "Fondo", "INDEX": "Indice", "FUTURE": "Future", "CURRENCY": "Valuta", "CRYPTOCURRENCY": "Criptovaluta"}


GENERICHE = set("fondo fondi fund funds fonds fondos etf etc indice indici index indices future futures prezzo price precio prix preis quotazione valore azioni".split())


def cerca_strumenti(q):
    """ETF, fondi, indici, futures, valute e criptovalute che corrispondono al testo, anche in inglese."""
    def nomi(p):
        def f():
            df = yahoo(lambda: yf.Lookup(p).get_all(count=60), 1)
            return [{**r, "symbol": s} for s, r in zip(df.index, df.to_dict("records"))]
        try:
            return con_cache(("tutto", p.lower()), 3600, f)
        except Errore:
            return []
    ing = settori.in_inglese(q) if len(q) > 3 else None
    # "fondo pimco", "etf oro": la parola generica non fa parte del nome su Yahoo
    senza = " ".join(p for p in q.split() if p.lower() not in GENERICHE)
    parole = list(dict.fromkeys(x for x in (q, ing, senza if senza != q else None) if x))
    out, visti, quanti, errore = [], set(), {}, None
    for fonte in [_yahoo_cerca] + [nomi] * (len(q) > 2):
        for p in parole:
            try:
                righe = fonte(p)
            except Errore as e:
                errore, righe = e, []
            for x in righe:
                tipo, s = TIPI.get(str(x.get("quoteType") or "").upper()), str(x.get("symbol") or "")
                nome = next((v for v in (x.get("longname"), x.get("shortname"), x.get("shortName")) if isinstance(v, str) and v), s)
                k = (tipo, _nome_chiave(nome))
                if not tipo or s in visti or not SIMBOLO.match(s) or s.endswith(MINORI) or quanti.get(k, 0) >= 3 or quanti.get(tipo, 0) >= 15:
                    continue
                visti.add(s)
                quanti[k], quanti[tipo] = quanti.get(k, 0) + 1, quanti.get(tipo, 0) + 1
                borsa = x.get("exchDisp") or x.get("exchange")
                out.append({"s": s, "nome": nome, "borsa": borsa if isinstance(borsa, str) else "", "tipo": tipo})
    if not out and errore:
        raise errore
    return out[:40]


def per_nome(q):
    """Azioni il cui nome contiene il testo (elenco piu' lungo di quello della ricerca)."""
    def f():
        df = yahoo(lambda: yf.Lookup(q).get_stock(count=100), 1)
        testo = lambda v: v if isinstance(v, str) else ""
        return [{"s": str(s), "nome": testo(r.get("shortName")) or str(s), "borsa": testo(r.get("exchange")),
                 "campo": testo(r.get("industryName")) or None} for s, r in df.iterrows()]
    try:
        return con_cache(("nome", q.lower()), 3600, f)
    except Errore:
        return []


def cerca_ampia(q):
    """Ricerca della barra: nome o simbolo, poi le aziende che contengono la parola, anche in inglese."""
    try:
        base, errore = cerca(q), None
    except Errore as e:
        base, errore = [], e
    ing = settori.in_inglese(q) if len(q) > 3 else None
    altri = per_nome(q) if len(q) > 2 else []
    if ing and ing != q.lower():
        altri = altri + per_nome(ing)
    if not base and not altri and " " in q:  # frase senza risultati: si prova la parola piu' lunga
        altri = per_nome(max((ing or q).split(), key=len))
    out, visti, quante = [], set(), {}
    for x in base + [x for x in altri if not x["s"].endswith(MINORI)]:
        k = _nome_chiave(x["nome"])
        if x["s"] in visti or quante.get(k, 0) >= 4:
            continue
        visti.add(x["s"])
        quante[k] = quante.get(k, 0) + 1
        out.append(x)
    if not out and errore:
        raise errore
    return out


def risolvi(q):
    trovati = cerca(q)
    esatto = [x for x in trovati if x["s"].upper() == q.upper()]
    scelto = esatto[0] if esatto else (trovati[0] if trovati else None)
    if not scelto and SIMBOLO.match(q) and (q.isupper() or "." in q):
        scelto = {"s": q.upper(), "nome": q.upper(), "borsa": "", "campo": None}
    return {"scelto": scelto, "altri": [x for x in trovati if x is not scelto][:6]}


# Borse principali per mercato: le liste secondarie (Francoforte, OTC...) duplicherebbero i titoli.
# Un gruppo = una valuta, cosi' l'ordinamento per capitalizzazione di Yahoo ha senso.
MERCATI = {
    "it": [["MIL"]],
    "eu": [["GER", "PAR", "AMS", "MCE", "BRU", "HEL", "VIE", "LIS", "ISE"], ["LSE"], ["EBS"], ["STO"], ["CPH"], ["OSL"]],
    "us": [["NMS", "NYQ", "NGM", "NCM", "ASE"]],
    "as": [["JPX"], ["HKG"], ["SHH", "SHZ"], ["KSC"], ["TAI"], ["NSI"], ["TOR"], ["ASX"], ["SAO"], ["SES"]],
}


def _gruppo(campo, valore, borse):
    EQ = yf.EquityQuery

    def f():
        e = EQ("is-in", ["exchange"] + borse) if len(borse) > 1 else EQ("eq", ["exchange", borse[0]])
        r = yahoo(lambda: yf.screen(EQ("and", [EQ("eq", [campo, valore]), e]), size=120,
                                    sortField="intradaymarketcap", sortAsc=False))
        return (r or {}).get("quotes") or []
    return con_cache(("scr", campo, valore, tuple(borse)), 3600, f)


def _nome_chiave(n):
    n = re.sub(r"[^a-z0-9 ]", "", (n or "").lower())
    fine = {"spa", "sa", "nv", "ag", "se", "plc", "inc", "corp", "corporation", "co", "ltd", "limited", "company", "group", "ab",
            "holding", "holdings", "adr", "the", "asa", "oyj", "kgaa"}
    return " ".join(w for w in n.split() if w not in fine) or n


MERCATO_DI = {**dict.fromkeys(["MI"], "it"), **dict.fromkeys("T HK KS KQ TW SS SZ TO V AX SA NS BO SI MX SR JO JK".split(), "as")}


def quote(simboli):
    """Nome, prezzo e capitalizzazione di molti titoli con poche richieste; quelli inesistenti mancano dal risultato."""
    from yfinance.data import YfData
    out = []
    for i in range(0, len(simboli), 50):
        r = yahoo(lambda: YfData().get_raw_json("https://query1.finance.yahoo.com/v7/finance/quote",
                                                params={"symbols": ",".join(simboli[i:i + 50]), "formatted": "false"}))
        out += ((r or {}).get("quoteResponse") or {}).get("result") or []
    return [q for q in out if q.get("symbol") and q.get("quoteType") == "EQUITY" and num(q.get("regularMarketPrice"))]


def tema(ident, simboli, mercati):
    nota = "Selezione indicativa, non completa: Yahoo non ha un settore per questo tema."
    dove = lambda s: MERCATO_DI.get(s.rsplit(".", 1)[1], "eu") if "." in s else "us"
    try:
        dati = con_cache(("tema", ident), 1800, lambda: quote(simboli))
    except Errore:
        dati = []
    if not dati:  # Yahoo non risponde: si mostrano almeno i simboli
        return {"nome": ident, "righe": [{"s": s, "nome": s, "borsa": "", "campo": ident} for s in simboli if dove(s) in mercati], "nota": nota}
    with ThreadPoolExecutor(5) as ex:
        valute = {q.get("currency") for q in dati if q.get("currency")}
        fx = dict(zip(valute, ex.map(cambio_eur, valute)))
    righe = []
    for q in dati:
        if dove(q["symbol"]) in mercati:
            cap, r = num(q.get("marketCap")), fx.get(q.get("currency"))
            righe.append({"s": q["symbol"], "nome": q.get("longName") or q.get("shortName") or q["symbol"],
                          "borsa": q.get("fullExchangeName") or "", "cap": cap * r if cap and r else None,
                          "var": num(q.get("regularMarketChangePercent"))})
    righe.sort(key=lambda x: -(x["cap"] or 0))
    return {"nome": ident, "righe": righe, "nota": nota}


def area(ident, mercati):
    tipo, _, val = ident.partition(":")
    if tipo == "t" and val in temi.TEMI:
        return tema(ident, temi.TEMI[val]["simboli"], mercati)
    diz = {"i": ("industry", settori.INDUSTRIE), "s": ("sector", settori.SETTORI)}.get(tipo)
    if not diz or val not in diz[1]:
        raise Errore("Area non riconosciuta.", 400)
    # Gli USA si interrogano sempre: servono a riconoscere i titoli americani quotati anche in Europa.
    lavori = [(m, g) for m in MERCATI if m in mercati or m == "us" for g in MERCATI[m]]
    errori = []

    def uno(l):
        try:
            return l[0], _gruppo(diz[0], val, l[1])
        except Errore as e:
            errori.append(e)
            return l[0], []
    with ThreadPoolExecutor(5) as ex:
        blocchi = list(ex.map(uno, lavori))
        if len(errori) == len(lavori):
            raise errori[0]
        valute = {q.get("currency") for _, b in blocchi for q in b if q.get("currency")}
        fx = dict(zip(valute, ex.map(cambio_eur, valute)))
    per_nome = {}
    for m, b in blocchi:
        for q in b:
            r = fx.get(q.get("currency"))
            prezzo = num(q.get("regularMarketPrice")) or 0
            if q.get("currency") in CENTESIMI:
                prezzo /= 100
            cap = num(q.get("marketCap"))
            x = {"s": q["symbol"], "nome": q.get("longName") or q.get("shortName") or q["symbol"],
                 "borsa": q.get("fullExchangeName") or q.get("exchange") or "", "mercato": m,
                 "cap": cap * r if cap and r else None, "var": num(q.get("regularMarketChangePercent")),
                 "scambi": (num(q.get("averageDailyVolume3Month")) or 0) * prezzo * (r or 0)}
            per_nome.setdefault(_nome_chiave(x["nome"]), []).append(x)
    righe = []
    for g in per_nome.values():
        # Borsa "di casa": un listino fuori dagli USA con scambi veri vince sulla copia americana, e viceversa.
        top = max(x["scambi"] for x in g)
        veri = [x for x in g if x["scambi"] >= 0.05 * top] or g
        veri.sort(key=lambda x: (x["mercato"] == "us", -x["scambi"]))
        x = veri[0]
        if x["mercato"] not in mercati:
            continue
        x.pop("scambi")
        righe.append(x)
    righe.sort(key=lambda x: -(x["cap"] or 0))
    nota = "Alcuni mercati non hanno risposto: l'elenco può essere incompleto." if errori else None
    return {"nome": val, "righe": righe[:240], "nota": nota}


# ---------- scheda di un titolo ----------
VOCI = [
    ("Conto economico", "income_stmt", [
        ("ricavi", "Ricavi", ["Total Revenue", "Operating Revenue"]),
        ("lordo", "Utile lordo", ["Gross Profit"]),
        ("ebitda", "EBITDA", ["EBITDA", "Normalized EBITDA"]),
        ("operativo", "Risultato operativo", ["Operating Income", "EBIT"]),
        ("utile", "Utile netto", ["Net Income", "Net Income Common Stockholders"]),
        ("eps", "Utile per azione (diluito)", ["Diluted EPS", "Basic EPS"])]),
    ("Stato patrimoniale", "balance_sheet", [
        ("attivo", "Totale attività", ["Total Assets"]),
        ("passivo", "Totale passività", ["Total Liabilities Net Minority Interest"]),
        ("patrimonio", "Patrimonio netto", ["Stockholders Equity", "Common Stock Equity"]),
        ("debito", "Debito finanziario", ["Total Debt"]),
        ("cassa", "Liquidità", ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"])]),
    ("Flussi di cassa", "cashflow", [
        ("cfo", "Flusso di cassa operativo", ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"]),
        ("capex", "Investimenti", ["Capital Expenditure"]),
        ("fcf", "Flusso di cassa libero", ["Free Cash Flow"]),
        ("dividendi", "Dividendi pagati", ["Cash Dividends Paid", "Common Stock Dividend Paid"])]),
]


def bilanci(t):
    """{'date': [...], 'voci': {chiave: [valori]}} dal piu' vecchio al piu' recente, massimo 5 esercizi."""
    grezzi, errore = {}, None
    for _, attr, righe in VOCI:
        try:
            df = yahoo(lambda a=attr: getattr(t, a))
        except Errore as e:
            errore = e
            continue
        if df is None or df.empty:
            continue
        for col in df.columns:
            d = str(col)[:10]
            for k, _, nomi in righe:
                for n in nomi:
                    if n in df.index:
                        v = df.loc[n, col]
                        v = num(v.iloc[0] if hasattr(v, "iloc") else v)
                        if v is not None:
                            grezzi.setdefault(d, {})[k] = v
                            break
    # Yahoo a volte restituisce un quinto anno quasi vuoto: si tiene solo se ha almeno 3 voci.
    date = sorted(d for d, v in grezzi.items() if len(v) >= 3)[-5:]
    tutte = [k for _, _, r in VOCI for k, _, _ in r]
    return {"date": date, "voci": {k: [grezzi[d].get(k) for d in date] for k in tutte}, "errore": str(errore) if errore else None}


def indicatori(d, c, bil, info, finanziaria):
    """Numeri usati dai punteggi. Rendimenti e percentuali sono in punti percentuali."""
    m = {}
    c = np.asarray(c, float)
    oggi = d[-1]

    def rend(mesi):
        # Mesi di calendario, come nella tabella dei rendimenti della pagina
        a, me = divmod(oggi.year * 12 + oggi.month - 1 - mesi, 12)
        lim = dt.date(a, me + 1, min(oggi.day, calendar.monthrange(a, me + 1)[1]))
        i = next((i for i in range(len(d) - 1, -1, -1) if d[i] <= lim), None)
        return None if i is None else (c[-1] / c[i] - 1) * 100
    m["r1m"], m["r3m"], m["r6m"], m["r12m"] = rend(1), rend(3), rend(6), rend(12)
    if len(c) >= 50:
        m["mm50"] = (c[-1] / c[-50:].mean() - 1) * 100
    if len(c) >= 200:
        m["mm200"] = (c[-1] / c[-200:].mean() - 1) * 100
    if len(c) >= 64:
        m["vol"] = float(np.std(np.diff(np.log(c[-64:])), ddof=1) * math.sqrt(252) * 100)
    if len(c) >= 500:
        m["ddmax"] = float((c / np.maximum.accumulate(c) - 1).min() * 100)
    v = bil["voci"]

    def ult(k):
        return v[k][-1] if v[k] else None

    def cresc(k):
        x = v[k]
        return (x[-1] / x[-2] - 1) * 100 if len(x) > 1 and x[-1] is not None and x[-2] and x[-2] > 0 else None
    m["cric"], m["cutile"] = cresc("ricavi"), cresc("utile")
    ric = [(i, x) for i, x in enumerate(v["ricavi"]) if x is not None and x > 0]
    if len(ric) >= 3:
        (i0, a), (i1, b) = ric[0], ric[-1]
        m["cagr"] = ((b / a) ** (1 / (i1 - i0)) - 1) * 100
    roe = [u / p * 100 for u, p in zip(v["utile"], v["patrimonio"]) if u is not None and p and p > 0]
    if len(roe) >= 2:
        m["roe"] = float(np.mean(roe))
    r = ult("ricavi")
    if r and r > 0:
        if ult("utile") is not None:
            m["margine"] = ult("utile") / r * 100
        if ult("fcf") is not None and not finanziaria:
            m["fcfm"] = ult("fcf") / r * 100
    p = ult("patrimonio")
    if ult("debito") is not None and p is not None and not finanziaria:
        m["de"] = ult("debito") / p if p > 0 else 99
    m["pe"] = num(info.get("trailingPE"))
    if m["pe"] is None and ult("utile") is not None and ult("utile") <= 0:
        m["pe"] = 999  # in perdita: P/E non definito, punteggio minimo
    return {k: num(x) for k, x in m.items()}


def titolo(s):
    def f():
        t = yf.Ticker(s)
        inizio = (dt.date.today() - dt.timedelta(days=5 * 366 + 12)).isoformat()
        h = yahoo(lambda: t.history(start=inizio, interval="1d", auto_adjust=False))
        chiusure = h["Close"].dropna() if h is not None and len(h) else []
        if not len(chiusure):
            raise Errore("Nessun dato di borsa per {0}.", 404, s)
        prima = None
        try:
            md = t.history_metadata or {}
            x = md.get("firstTradeDate")
            if x is not None:
                prima = ((dt.datetime(1970, 1, 1) + dt.timedelta(seconds=float(x))).date().isoformat()
                         if isinstance(x, (int, float)) else str(x)[:10])
        except Exception:
            md = {}
        avvisi = []
        try:
            info = yahoo(lambda: t.info) or {}
        except Errore:
            info = {}
            avvisi.append("Anagrafica non disponibile.")
        bil = bilanci(t)
        if bil["errore"]:
            avvisi.append("Bilanci incompleti.")
        if not prima and num(info.get("firstTradeDateMilliseconds")) is not None:
            prima = (dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=info["firstTradeDateMilliseconds"])).date().isoformat()
        d = [x.date() for x in chiusure.index]
        c = [float(x) for x in chiusure]
        valuta = info.get("currency") or md.get("currency") or ""
        vbil = info.get("financialCurrency") or valuta_base(valuta)
        cap, fx = num(info.get("marketCap")), cambio_eur(valuta)
        finanz = info.get("sector") == "Financial Services"
        return {
            "s": s, "nome": info.get("longName") or info.get("shortName") or md.get("longName") or s,
            "borsa": info.get("fullExchangeName") or md.get("fullExchangeName") or "",
            "usa": "." not in s, "valuta": valuta, "valutaBilancio": vbil, "fxBilancio": cambio_eur(vbil),
            "settore": info.get("sector"), "industria": info.get("industry"),
            "paese": info.get("country"), "sito": info.get("website"), "descrizione": info.get("longBusinessSummary"),
            "dipendenti": num(info.get("fullTimeEmployees")), "capEur": cap * fx if cap and fx else None,
            "pe": num(info.get("trailingPE")), "dividendo": num(info.get("dividendYield")),
            "prima": prima, "finanziaria": finanz, "d": [x.isoformat() for x in d], "c": [round(x, 5) for x in c],
            "bilanci": con_sec(s, bil, vbil), "ind": indicatori(d, c, bil, info, finanz), "avvisi": avvisi,
            "aggiornato": dt.datetime.now().isoformat(timespec="minutes")}
    v = _cache.get(("tit", s))
    # Una scheda incompleta scade subito, cosi' "Aggiorna" ritenta.
    return con_cache(("tit", s), 60 if v and v[1]["avvisi"] else 600, f)


def intraday(s, r):
    per, passo = {"1g": ("1d", "5m"), "5g": ("5d", "15m")}[r]

    def f():
        h = yahoo(lambda: yf.Ticker(s).history(period=per, interval=passo, auto_adjust=False))
        c = h["Close"].dropna() if h is not None and len(h) else []
        # Ora locale della borsa, senza fuso
        return {"t": [x.strftime("%Y-%m-%dT%H:%M") for x in c.index] if len(c) else [], "c": [float(x) for x in c]}
    return con_cache(("intra", s, r), 120, f)


def con_sec(s, bil, valuta):
    """Aggiunge il quinto anno dalla SEC. Se la SEC non risponde, restano i bilanci di Yahoo."""
    if "." in s or not bil["date"] or len(bil["date"]) >= 5:
        return bil
    try:
        cik = con_cache(("sec-elenco",), 24 * 3600, sec.scarica_elenco).get(s)
        if not cik:
            return bil
        return sec.completa(bil, con_cache(("sec", cik), 12 * 3600, lambda: sec.scarica_fatti(cik)), valuta)
    except Exception as e:
        cod = getattr(getattr(e, "response", None), "status_code", None)
        print("SEC:", type(e).__name__, cod or e, file=sys.stderr)
        return {**bil, "secErrore": s}


_scarico = threading.Lock()  # yf.download usa variabili globali: una richiesta alla volta


def quotazioni(gruppo):
    def f():
        inizio = (dt.date.today() - dt.timedelta(days=378)).isoformat()
        with _scarico:
            df = yahoo(lambda: yf.download([s for s, _ in mercati.GRUPPI[gruppo]], start=inizio, interval="1d", auto_adjust=False,
                                           progress=False))
        r = mercati.estrai(df, gruppo) if df is not None and len(df) else []
        if not r:
            raise Errore("Quotazioni non disponibili in questo momento.")
        return r
    return con_cache(("mer", gruppo), 240, f)


def monete_da(base):
    """Le monete del mondo rispetto a quella scelta. La tabella in dollari vale un quarto d'ora per qualsiasi base."""
    def f():
        with _scarico:
            df = yahoo(lambda: yf.download(monete.SIMBOLI, start=(dt.date.today() - dt.timedelta(days=378)).isoformat(), interval="1d",
                                           auto_adjust=False, progress=False))
        t = monete.tabella(df) if df is not None and len(df) else {}
        if len(t) < 5:
            raise Errore("Quotazioni non disponibili in questo momento.")
        return t
    t = con_cache(("monete",), 900, f)
    if base not in t:
        raise Errore("Yahoo Finance non fornisce ora il cambio di questa moneta: scegline un'altra.", 404)
    return monete.contro(t, base)


def stati():
    """Rendimenti dei titoli di Stato: la Riksbank accetta poche richieste al minuto, quindi le serie giornaliere arrivano in piu' giri."""
    v = _cache.get("stati")
    if v and time.time() - v[0] < (70 if v[1][1] else 3 * 3600):
        return v[1][0]
    try:
        r = titolistato.rendimenti()
    except Exception as e:
        raise Errore("I rendimenti dei titoli di Stato non sono disponibili ora ({0}).", 502, type(e).__name__)
    _cache["stati"] = (time.time(), r)
    return r[0]


def strumento(s):
    """Prezzi dell'ultimo anno di un solo strumento, per la schermata dei mercati."""
    def f():
        t = yf.Ticker(s)
        h = yahoo(lambda: t.history(start=(dt.date.today() - dt.timedelta(days=378)).isoformat(), interval="1d", auto_adjust=False))
        c = h["Close"].dropna() if h is not None and len(h) else []
        if len(c) < 2:
            raise Errore("Nessun dato di borsa per {0}.", 404, s)
        try:
            valuta = (t.history_metadata or {}).get("currency") or ""
        except Exception:
            valuta = ""
        return {"s": s, "d": [str(x)[:10] for x in c.index], "c": [float(f"{x:.6g}") for x in c], "valuta": valuta}
    return con_cache(("str", s), 240, f)


def storia(s, anno):
    """Chiusure e frazionamenti dal dicembre prima di `anno`: (prezzi per giorno, frazionamenti, valuta). Serve ai fondi."""
    def f():
        t = yf.Ticker(s)
        h = yahoo(lambda: t.history(start=f"{anno - 1}-12-10", interval="1d", auto_adjust=False))
        if h is None or not len(h) or not len(h["Close"].dropna()):
            raise Errore("Nessun dato di borsa per {0}.", 404, s)
        h.index = pd.DatetimeIndex([x.strftime("%Y-%m-%d") for x in h.index])
        fr = h["Stock Splits"] if "Stock Splits" in h else h["Close"].iloc[:0]
        try:
            valuta = (t.history_metadata or {}).get("currency") or ""
        except Exception:
            valuta = ""
        return h["Close"].dropna(), fr[fr > 0], valuta
    return con_cache(("storia", s, anno), 240, f)


def fondo(d):
    try:
        tipo, valuta, voci = fondi.leggi(d)
        anno = min([dt.date.today().year - 5] if tipo == "p" else [v["d"].year for v in voci])
        nomi = {v["s"] for v in voci}
        with ThreadPoolExecutor(5) as ex:  # si scaricano insieme; gli errori escono poi, nel calcolo
            for x in [ex.submit(storia, s, anno) for s in nomi]:
                x.exception()
        return fondi.calcola(d, lambda s: storia(s, anno))
    except fondi.FondoErrore as e:
        raise Errore(e.args[0], 400, *e.args[1:])


def del_giorno(lista):
    def f():
        r = yahoo(lambda: yf.screen(mercati.LISTE[lista], count=8))
        return [{"s": q["symbol"], "nome": q.get("longName") or q.get("shortName") or q["symbol"], "borsa": q.get("fullExchangeName") or "",
                 "prezzo": num(q.get("regularMarketPrice")), "var": num(q.get("regularMarketChangePercent"))}
                for q in (r or {}).get("quotes", []) if q.get("symbol")]
    return con_cache(("giorno", lista), 240, f)


def ultime_notizie(lingue):
    def prendi(fonte, lingua):
        return con_cache(("rss", fonte[1]), 240, lambda: notizie.scarica(fonte, lingua))
    with ThreadPoolExecutor(8) as ex:
        return {**notizie.raccogli(lingue, prendi, ex.map), "ora": dt.datetime.now().strftime("%H:%M")}


STATICI = {"/LICENSE.txt": "text/plain", "/LICENZE_TERZI.txt": "text/plain", "/lingue.js": "text/javascript", "/mercati.js": "text/javascript", "/guida.js": "text/javascript", "/fondi.js": "text/javascript", "/trad/translator.js": "text/javascript",
           "/trad/translator-worker.js": "text/javascript", "/trad/bergamot-translator-worker.js": "text/javascript",
           "/trad/bergamot-translator-worker.wasm": "application/wasm"}

STRUTTURA = [{"titolo": t, "voci": [[k, n] for k, n, _ in r]} for t, _, r in VOCI]


mostra_finestra = None  # impostata da desktop.py


def carica_gestore():
    """Componente del creatore (elenco degli iscritti): c'e' solo sul suo PC e non viene distribuito."""
    p = os.path.join(CASA, "gestore", "gestore.py")
    if not os.path.exists(p):
        return None
    try:
        import importlib.util
        s = importlib.util.spec_from_file_location("gestore", p)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        return m
    except Exception as e:
        print("Gestione iscritti:", type(e).__name__, e, file=sys.stderr)
        return None


gestore = carica_gestore()


class Servizio(ThreadingHTTPServer):
    """Il server di Python all'avvio chiede alla rete il nome del computer: qui non serve, e su Mac fa comparire una richiesta di accesso alla rete locale."""
    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class Gestore(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def rispondi(self, codice, corpo, tipo="application/json; charset=utf-8"):
        if not isinstance(corpo, bytes):
            corpo = json.dumps(corpo, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(codice)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            # L'intestazione propria impedisce ad altri siti aperti nel browser di usare questo servizio.
            if (self.headers.get("Host") or "").split(":")[0] not in ("127.0.0.1", "localhost") or not self.headers.get("X-StkComp"):
                self.close_connection = True
                return self.rispondi(403, {"errore": "Accesso negato"})
            if self.path == "/api/aggiorna":
                return self.rispondi(200, aggiorna.installa())
            if self.path == "/api/iscrivi" and 0 < n <= 2000:
                d = json.loads(self.rfile.read(n))
                return self.rispondi(200, aggiorna.iscrivi(d.get("iscritto") is not False, str(d.get("testo") or ""), d.get("gmail") is True))
            if self.path == "/api/fondo" and 0 < n <= 20_000:
                return self.rispondi(200, fondo(json.loads(self.rfile.read(n))))
            if gestore and self.path.startswith("/api/gestore/") and 0 < n <= 100_000:
                return self.rispondi(200, gestore.gestisci(self.path[13:], json.loads(self.rfile.read(n))))
            if self.path != "/api/foto" or not 0 < n <= 25_000_000:
                self.close_connection = True
                return self.rispondi(400, {"errore": "Foto troppo grande: il massimo è 25 MB.", "k": "Foto troppo grande: il massimo è 25 MB."})
            self.rispondi(200, leggi_foto(self.rfile.read(n)))
        except Errore as e:
            self.rispondi(e.codice, e.json())
        except (BrokenPipeError, ConnectionError):
            pass
        except Exception as e:
            print("Errore:", self.path, type(e).__name__, e, file=sys.stderr)
            m = "Errore nella lettura della foto." if self.path == "/api/foto" else "Errore interno."
            self.rispondi(500, {"errore": m, "k": m})

    def do_GET(self):
        # Solo questo computer: rifiuta richieste arrivate con un altro nome host.
        if (self.headers.get("Host") or "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.rispondi(403, {"errore": "Accesso negato"})
        u = urlparse(self.path)
        a = {k: v[0].strip() for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/":
                with open(os.path.join(QUI, "pagina.html"), "rb") as fh:
                    return self.rispondi(200, fh.read(), "text/html; charset=utf-8")
            if u.path == "/gestore.js" and gestore:
                with open(os.path.join(CASA, "gestore", "gestore.js"), "rb") as fh:
                    return self.rispondi(200, fh.read(), "text/javascript; charset=utf-8")
            if u.path in STATICI:
                with open(os.path.join(QUI, *u.path[1:].split("/")), "rb") as fh:
                    return self.rispondi(200, fh.read(), STATICI[u.path] + "; charset=utf-8" * STATICI[u.path].startswith("text/"))
            if u.path == "/api/mercati" and a.get("g") in mercati.GRUPPI and a["g"] != "monete":
                return self.rispondi(200, stati() if a["g"] == "stati" else quotazioni(a["g"]))
            if u.path == "/api/monete" and a.get("b") in monete.CODICI:
                return self.rispondi(200, monete_da(a["b"]))
            if u.path == "/api/obbligazioni":
                return self.rispondi(200, titolistato.cerca(a["q"][:80]) if a.get("q") else {"stato": "pronto", "n": 0, "voci": []})
            if u.path == "/api/catalogo":
                return self.rispondi(200, mercati.catalogo())
            if u.path == "/api/strumenti":
                return self.rispondi(200, cerca_strumenti(a["q"][:80]) if a.get("q") else [])
            if u.path == "/api/strumento" and SIMBOLO.match(a.get("s", "")):
                return self.rispondi(200, strumento(a["s"]))
            if u.path == "/api/giorno" and a.get("l") in mercati.LISTE:
                return self.rispondi(200, del_giorno(a["l"]))
            if u.path == "/api/notizie":
                lingue = [x for x in dict.fromkeys(a.get("l", "it").split(",")) if x in notizie.FONTI]
                return self.rispondi(200, ultime_notizie(lingue or ["it"]))
            if u.path == "/api/traduttore":
                return self.rispondi(200, trad.stato(a.get("l", ""), avvia=a.get("avvia") == "1"))
            if u.path == "/api/modello":
                p = trad.percorso(a.get("l"), a.get("p"))
                if p and os.path.exists(p):
                    with open(p, "rb") as fh:
                        return self.rispondi(200, fh.read(), "application/octet-stream")
            if u.path == "/api/lingua" and a.get("l") in ("it", "en", "es", "fr", "de"):
                os.makedirs(CASA, exist_ok=True)
                with open(os.path.join(CASA, "lingua.txt"), "w") as fh:
                    fh.write(a["l"])
                return self.rispondi(200, {})
            if u.path == "/api/ping":
                return self.rispondi(200, {"app": "comparatore-titoli", "versione": VERSIONE, "struttura": STRUTTURA, "nomi": settori.tabella(), "gestore": bool(gestore)})
            if u.path == "/api/aggiornamento":
                return self.rispondi(200, aggiorna.stato(subito=a.get("subito") == "1"))
            if u.path == "/api/mostra":
                if mostra_finestra:
                    mostra_finestra()
                return self.rispondi(200, {"app": "comparatore-titoli"})
            if u.path == "/api/aree":
                return self.rispondi(200, settori.cerca_aree(a["q"]) if a.get("q") else settori.tutte())
            if u.path == "/api/cerca":
                return self.rispondi(200, cerca_ampia(a["q"][:80]) if a.get("q") else [])
            if u.path == "/api/risolvi" and a.get("q"):
                return self.rispondi(200, risolvi(a["q"][:80]))
            if u.path == "/api/area":
                return self.rispondi(200, area(a.get("id", ""), set(a.get("m", "it,eu,us,as").split(","))))
            if u.path in ("/api/titolo", "/api/intraday"):
                s = a.get("s", "").upper()
                if not SIMBOLO.match(s):
                    raise Errore("Simbolo non valido.", 400)
                if u.path == "/api/titolo":
                    return self.rispondi(200, titolo(s))
                if a.get("r") in ("1g", "5g"):
                    return self.rispondi(200, intraday(s, a["r"]))
            self.rispondi(404, {"errore": "Non trovato"})
        except Errore as e:
            self.rispondi(e.codice, e.json())
        except (BrokenPipeError, ConnectionError):
            pass
        except Exception as e:
            print("Errore:", type(e).__name__, e, file=sys.stderr)
            self.rispondi(500, {"errore": "Errore interno.", "k": "Errore interno."})


def leggi_foto(dati):
    def prova(q):
        try:
            return cerca(q)
        except Errore as e:
            if e.codice == 429:
                raise
            return []
    try:
        with ThreadPoolExecutor(5) as ex:
            return foto.titoli(dati, prova, _nome_chiave, ex.map)
    except foto.FotoErrore as e:
        raise Errore(str(e), 400)


def main():
    url = f"http://127.0.0.1:{PORTA}/"
    try:
        srv = Servizio(("127.0.0.1", PORTA), Gestore) if not gia_attivo(url) else None
    except OSError as e:
        sys.exit(f"Impossibile usare la porta {PORTA}: {e}")
    if srv is None:
        print("Il comparatore e' gia' aperto: riapro la pagina.")
        webbrowser.open(url)
        return
    print(f"\n  Comparatore di titoli attivo: {url}\n  Lascia aperta questa finestra; chiudila per spegnerlo.\n")
    if not os.environ.get("COMPARATORE_NO_BROWSER"):
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def gia_attivo(url):
    try:
        with urlopen(url + "api/ping", timeout=1) as r:
            return json.load(r).get("app") == "comparatore-titoli"
    except Exception:
        return False


if __name__ == "__main__":
    main()

# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Legge i titoli da una foto o da una schermata. Il riconoscimento del testo avviene sul computer."""
import io
import re
import threading
import unicodedata

_motore, _blocco = None, threading.Lock()

SUFFISSI = ("MI DE F PA AS MC BR HE VI LS IR L IL SW ST CO OL WA AT T HK SS SZ KS KQ TW NS BO TO V AX SA SI MX JO TA IS NZ JK BK").split()
# Solo i formati comuni: gli altri lettori di Pillow (TIFF, EPS...) restano spenti.
FORMATI = ["JPEG", "PNG", "WEBP", "GIF", "BMP", "HEIF"]
EURO = ["MI", "DE", "PA", "AS", "MC", "BR", "HE", "VI", "LS", "IR", "F"]
VUOTE = set("""titolo titoli nome simbolo ticker prezzo prezzi ultimo ultima var variazione valore quantita qta quota quote azioni azione
portafoglio watchlist preferiti lista liste mercato mercati borsa borse oggi ieri giorno settimana mese anno acquista vendi compra ordine ordini
totale saldo guadagno perdita utile profitto rendimento medio apertura chiusura massimo minimo volume bid ask denaro lettera ora data settore
grafico notizie home cerca ricerca modifica aggiungi altro tutti tutte indietro menu profilo conto cassa liquidita disponibile controvalore
symbol name last price change chg pct open high low close vol market markets stock stocks shares share buy sell order orders portfolio total
balance gain loss profit return average avg today day week month year news search edit add all more back account cash available value holdings
eur usd gbp chf jpy euro dollaro dollari isin wifi lte etf etc fondi fund index indice ftse mib nasdaq nyse dax sp dow jones milan milano xetra
le la il lo gli i un una di da in con su per tra e o the of and my mie miei mio mia aziende azienda societa""".split())
LEGALI = set("spa sa nv ag se plc inc corp corporation co ltd limited company group ab holding holdings adr the asa oyj kgaa ord azioni".split())


class FotoErrore(Exception):
    pass


def _norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = re.sub(r"(?<=\b\w)\.(?=\w\b)", "", "".join(c for c in s if not unicodedata.combining(c)))
    return re.sub(r"[^a-z0-9& ]+", " ", s.replace("'", " ")).split()


def _nome(s):
    p = _norm(s)
    return [w for w in p if w not in LEGALI] or p


def leggi(dati):
    """Righe di testo trovate nell'immagine, dall'alto in basso."""
    global _motore
    try:
        import numpy as np
        from PIL import Image, ImageOps
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()  # foto dell'iPhone
        except ImportError:
            FORMATI[:] = [x for x in FORMATI if x != "HEIF"]
        with _blocco:
            if _motore is None:
                from rapidocr import RapidOCR
                _motore = RapidOCR()
    except Exception as e:
        print("Lettore foto:", type(e).__name__, e)
        raise FotoErrore("La lettura delle foto non è installata. Rilancia \"Installa StkComp.bat\".")
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(dati), formats=FORMATI))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
        im = im.convert("RGB")
    except Exception:
        raise FotoErrore("Non riesco ad aprire questo file come immagine.")
    lato = max(im.size)
    k = 2400 / lato if lato > 2400 else 2 if lato < 900 else 1
    if k != 1:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    with _blocco:
        r = _motore(np.asarray(im)[:, :, ::-1])
    if r is None or r.txts is None:
        return []
    righe = [(float(min(p[1] for p in b)), t) for b, t, c in zip(r.boxes, r.txts, r.scores) if c >= 0.6 and t.strip()]
    return [t.strip() for _, t in sorted(righe, key=lambda x: x[0])]


NUMERO = re.compile(r"[+\-−–▲▼△▽↑↓]?\s*[$€£¥]?\s*\d[\d.,'’:/]*\s*(?:%|€|\$|£|¥|(?:mln|mld|bln|mila|pz|eur|usd|[kmb])\b)?", re.I)
CON_SUFF = re.compile(r"(?<![A-Z0-9.])([A-Z0-9]{1,9}(?:-[A-Z]{1,2})?\.(?:%s))(?![A-Z0-9])" % "|".join(SUFFISSI))
ESPLICITO = re.compile(r"(?:\(\s*|\$|(?:NASDAQ|NYSE|BIT|MIL|AMEX)\s*:\s*)([A-Z]{1,5}(?:[.-][A-Z])?)\b\s*\)?")


def candidati(righe):
    """Testi da cercare: {'q': [ricerche da provare], 'simbolo': bool, 'testo': originale}."""
    out, visti = [], set()

    def metti(q, simbolo, testo):
        k = (q[0].lower(), simbolo)
        if k not in visti:
            visti.add(k)
            out.append({"q": q, "simbolo": simbolo, "testo": testo})
    for riga in righe:
        for pezzo in re.split(r"[;,|•·]\s+|\s{3,}|[;|•·]", riga):
            trovati = CON_SUFF.findall(pezzo) + ESPLICITO.findall(pezzo)
            trovati = [t for t in trovati if t.lower() not in VUOTE]
            if trovati:
                for t in trovati:
                    metti([t], True, t)
                continue
            t = re.sub(r"\s+", " ", NUMERO.sub(" ", pezzo)).strip(" .…:-–+*#()[]<>=/\\\"'")
            parole = [w for w in t.split() if re.search(r"[^\W\d_]", w)]
            if not parole or len(parole) > 6 or all(w in VUOTE for w in _norm(t)) or len(re.findall(r"[^\W\d_]", t)) < 2:
                continue
            t = " ".join(parole)
            sigla = re.fullmatch(r"[A-Z]{1,5}(?:[.-][A-Z])?", parole[0])
            if sigla and len(parole) > 1 and parole[1] != parole[1].upper() and parole[0].lower() not in VUOTE:
                metti([" ".join(parole[1:]), parole[0]], False, t)  # "AAPL Apple Inc"
            else:
                q = [t]
                if len(parole) > 2:
                    q.append(" ".join(parole[:2]))  # nome troncato o con testo in piu'
                metti(q, False, t)
    return out[:40]


def _preferito(lista, euro):
    if euro:
        for suf in EURO:
            for x in lista:
                if x["s"].endswith("." + suf) and not x["s"][0].isdigit():
                    return x
    return lista[0]


def abbina(c, cerca, euro):
    """(titolo, sicuro) oppure None."""
    for n, q in enumerate(c["q"]):
        ris = cerca(q)
        if not ris:
            continue
        esatto = [x for x in ris if x["s"].upper() == q.upper()] if q == q.upper() else []
        if c["simbolo"]:
            if esatto:
                return esatto[0], True
            continue
        p = _nome(q)
        inizio = [x for x in ris if (m := _nome(x["nome"]))[:len(p)] == p
                  or (len(p[-1]) >= 3 and m[:len(p) - 1] == p[:-1] and len(m) >= len(p) and m[len(p) - 1].startswith(p[-1]))]
        if inizio and len("".join(p)) >= 3:
            intero = [x for x in inizio if _nome(x["nome"]) == p]
            parola = [x for x in inizio if _nome(x["nome"])[:len(p)] == p]
            # "Eni" e' certo; un pezzo di parola ("Appl") o una seconda ricerca abbreviata va controllata
            return _preferito(intero or parola or inizio, euro), bool(intero or parola) and n == 0
        if esatto:
            return esatto[0], len(q) >= 3
        contiene = [x for x in ris if set(p) <= set(_nome(x["nome"]))]
        if contiene and len("".join(p)) >= 4:
            return _preferito(contiene, euro), False
    return None


def titoli(dati, cerca, chiave_nome, mappa=map):
    righe = leggi(dati)
    tutto = " ".join(righe)
    euro = bool(re.search(r"€|\bEUR\b", tutto)) and not re.search(r"\$|\bUSD\b", tutto)
    cand = candidati(righe)
    esiti = list(mappa(lambda c: abbina(c, cerca, euro), cand))
    per_nome, persi = {}, []
    for c, e in zip(cand, esiti):
        if e is None:
            persi.append(c["testo"])
            continue
        x, sicuro = e
        k = chiave_nome(x["nome"])
        v = per_nome.get(k)
        peso = (sicuro, c["simbolo"])
        if v is None or peso > v[1]:
            per_nome[k] = ({**x, "letto": c["testo"]}, peso)
    return {"sicuri": [x for x, p in per_nome.values() if p[0]], "dubbi": [x for x, p in per_nome.values() if not p[0]],
            "persi": persi[:8], "testo": len(righe)}

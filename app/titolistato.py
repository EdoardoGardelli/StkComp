# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Titoli di Stato e obbligazioni da fonti ufficiali e gratuite.

- Rendimenti a 10 anni: Sveriges Riksbank (giornalieri, 10 Paesi) e OCSE (medie mensili, tutti gli altri).
- Singole obbligazioni: elenco della Banca centrale europea (ISIN, emittente, cedola, scadenza; senza prezzi).
"""
import csv
import datetime as dt
import gzip
import io
import json
import os
import re
import sys
import threading
import time
import unicodedata
from urllib.request import Request, urlopen

import versione as V

CASA = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "StkComp")
BCE = "https://www.ecb.europa.eu"
# codice | codice OCSE | inizio dei nomi con cui si puo' cercare, nelle cinque lingue ("+" = parole vicine)
_P = """IT|ITA|ital
DE|DEU|germania germany tedesc aleman allemagne allemand deutsch
FR|FRA|francia france francese francesi frances francais french frankreich franzos
ES|ESP|spagn spain spani espan espag
PT|PRT|portog portug
GR|GRC|grecia greci greco greek greece grece grec griech
BE|BEL|belg
NL|NLD|oland paesi+bassi netherl holland paises+bajos pays+bas niederl neerland
AT|AUT|austria austriac autrich osterreich
IE|IRL|irland ireland irish
FI|FIN|finland finlan finnl
US|USA|usa stati+uniti america united+states estados+unidos etats+unis treasury tbond
GB|GBR|regno+unito inghilterra ingles uk britann britis united+kingdom reino+unido royaume+uni england angleterre gilt
JP|JPN|giappon japan japon jgb
CH|CHE|svizzer switzerl swiss suiz suisse schweiz
CA|CAN|canad kanad
AU|AUS|australi
NZ|NZL|nuova+zelanda new+zealand nueva+zelanda nouvelle+zelande neuseeland
SE|SWE|svezia svedes sweden swedish suecia suede schwed
NO|NOR|norveg norweg norueg
DK|DNK|danim danes denmark danish dinamarc danemark danois
PL|POL|polon polacc poland polish polen polni
CZ|CZE|cech czech checa tschech tcheq
HU|HUN|ungher unghar hungar hungr hongr
RO|ROU|romania romen rumania rumanien roumanie
BG|BGR|bulgar
HR|HRV|croaz croat kroat
SI|SVN|sloven slowen esloven
SK|SVK|slovac slovak slowak eslovaq slovaq
LT|LTU|lituan lithuan litau
LV|LVA|letton latvi letoni lettl
EE|EST|estoni estland
LU|LUX|lussemb luxemb
IS||island iceland islande
MT||malta malte
CY||cipro cyprus chipre chypre zypern
KR|KOR|corea korea coree
CN|CHN|cina china chine cines
IN|IND|india inde indien
MX|MEX|messic mexic mexik
BR|BRA|brasil brazil bresil
CL|CHL|cile chile chili
CO|COL|colombia colombie kolumb
CR|CRI|costa+rica
IL|ISR|israel
ZA|ZAF|sudafric south+africa sudafrik afrique+du+sud"""
PAESI = {r.split("|")[0]: r.split("|")[1:] for r in _P.splitlines()}
SOPRANNOMI = {"IT": "btp bot cct btpi", "DE": "bund bobl schatz bubill", "FR": "oat btf", "ES": "bonos letras", "US": "treasury", "GB": "gilt", "JP": "jgb",
              "BE": "olo", "AT": "ragb", "NL": "dsl", "PT": "ot"}
GENERICHE = "titoli titolo di stato obbligazioni obbligazione buoni tesoro bond bonds government govt treasury rendimento 10 anni yield deuda publica obligations etat staatsanleihen anleihen"
RIKSBANK = {"DE": "DEGVB10Y", "FR": "FRGVB10Y", "GB": "GBGVB10Y", "US": "USGVB10Y", "JP": "JPGVB10Y", "NL": "NLGVB10Y", "NO": "NOGVB10Y",
            "DK": "DKGVB10Y", "FI": "FIGVB10Y"}


def voci():
    """Per il catalogo della pagina: (simbolo, nome, parole). I nomi dei Paesi li scrive la pagina nella sua lingua."""
    out = [("TS:" + p, "paese:" + p, f"{s[1].replace('+', ' ')} {SOPRANNOMI.get(p, '')} {GENERICHE}") for p, s in PAESI.items() if s[0]]
    out.insert(1, ("TS:EA", "Area euro", "eurozona euro area zone zona eurozone euroraum bce " + GENERICHE))
    return out


def _scarica(url, massimo, accetta="*/*"):
    with urlopen(Request(url, headers={"User-Agent": f"StkComp/{V.VERSIONE} (+https://github.com/{V.REPO or 'EdoardoGardelli/StkComp'})", "Accept": accetta}), timeout=25) as r:
        b = r.read(massimo + 1)
    if len(b) > massimo:
        raise ValueError("risposta troppo grande")
    return b


def _mensili():
    da = dt.date.today() - dt.timedelta(days=440)
    t = _scarica(f"https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_FINMARK,4.0/.M.IRLT.PA.....?startPeriod={da:%Y-%m}"
                 "&dimensionAtObservation=AllDimensions&format=csvfile", 5_000_000, "application/vnd.sdmx.data+csv, text/csv, */*").decode("utf-8-sig")
    out = {}
    for r in csv.DictReader(io.StringIO(t)):
        m, v = re.fullmatch(r"(\d{4})-(\d\d)", r.get("TIME_PERIOD") or ""), r.get("OBS_VALUE")
        if m and v and r.get("UNIT_MULT") in ("0", "", None):
            y, n = int(m[1]), int(m[2])
            fine = dt.date(y + n // 12, n % 12 + 1, 1) - dt.timedelta(days=1)
            out.setdefault(r["REF_AREA"], {})[str(fine)] = round(float(v), 3)
    return {k: sorted(v.items()) for k, v in out.items()}


def _serie(base, tratto, s):
    return [(x["date"], round(float(x["value"]), 3)) for x in json.loads(_scarica(f"{base}{s}/{tratto}", 2_000_000)) if x.get("value") is not None]


_storie = {}  # serie giornaliere gia' scaricate: simbolo -> (quando, dati)


def rendimenti():
    """[{s, nome, d, c, mese}] come per gli altri mercati; mese=True se sono medie mensili."""
    errore = None
    try:
        mesi = _mensili()
    except Exception as e:
        print("OCSE:", type(e).__name__, e, file=sys.stderr)
        mesi, errore = {}, e
    ora, chieste = time.time(), 0
    for p, s in {**RIKSBANK, "SE": "SEGVB10YC"}.items():
        if chieste >= 4 or ora - _storie.get(p, (0,))[0] < 6 * 3600:
            continue
        chieste += 1
        try:
            oggi = dt.date.today()
            _storie[p] = (ora, _serie("https://api.riksbank.se/swea/v1/Observations/", f"{oggi - dt.timedelta(days=364)}/{oggi}", s))
        except Exception as e:
            print("Riksbank:", type(e).__name__, e, file=sys.stderr)
            break
    out = []
    for s, nome, _ in voci():
        p = s[3:]
        g = _storie.get(p, (0, []))[1]
        m = mesi.get("EA20" if p == "EA" else PAESI[p][0], [])
        # Le serie ferme da tempo non si mostrano come se fossero attuali.
        m = m if m and m[-1][0] > str(dt.date.today() - dt.timedelta(days=150)) else []
        serie, mese = (g, False) if len(g) > 1 else (m, True)
        if len(serie) > 1:
            out.append({"s": s, "nome": nome, "d": [x[0] for x in serie], "c": [x[1] for x in serie], "mese": mese})
    if not out and errore:
        raise errore
    return out, any(p not in _storie for p in RIKSBANK)


# ---------- singole obbligazioni ----------
_blocco = threading.Lock()
_elenco = {"stato": "vuoto", "righe": [], "data": None, "provato": 0}  # vuoto, scarico, pronto, errore


def _norm(s):
    return re.sub(r"[^a-z0-9.,%]+", " ", unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()).strip()


def _giorno(s):
    return f"{s[6:10]}-{s[3:5]}-{s[:2]}"


def _sigla(paese, ced, anni):
    """Il nome d'uso del titolo di Stato, dedotto da Paese, tipo di cedola (CD1 zero, CD2 variabile, CD4 fissa) e durata."""
    breve = ced == "CD1" and anni <= 1.1
    if paese == "IT":
        return "BOT" if breve else "BTP" if ced == "CD4" else "CCT" if ced == "CD2" and anni <= 8.1 else ""
    if paese == "DE":
        return "Bubill" if breve else "" if ced != "CD4" else "Bund" if anni > 6 else "Bobl" if anni > 3 else "Schatz"
    if paese == "FR":
        return "BTF" if breve else "OAT" if ced == "CD4" else ""
    if ced == "CD4":
        return {"BE": "OLO", "AT": "RAGB", "NL": "DSL", "PT": "OT"}.get(paese, "Bono" if anni <= 5.6 else "Obligación") if paese in ("BE", "AT", "NL", "PT", "ES") else ""
    return "Letra" if paese == "ES" and ced == "CD1" and anni <= 1.6 else ""


def leggi(b):
    """Dal file della BCE (UTF-16, campi separati da tabulazioni) alle righe che servono."""
    if b[:2] == b"\x1f\x8b":
        with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:
            b = g.read(80_000_001)
        if len(b) > 80_000_000:
            raise ValueError("elenco troppo grande")
    righe = [r.split("\t") for r in b.decode("utf-16").splitlines() if r]
    k = {n: i for i, n in enumerate(righe[0])}
    c = [k[n] for n in ("ISIN_CODE", "ISSUER_NAME", "ISSUER_RESIDENCE", "ISSUER_GROUP", "DENOMINATION", "ISSUANCE_DATE", "MATURITY_DATE", "COUPON_RATE (%)", "COUPON_DEFINITION", "TYPE")]
    out = []
    for r in righe[1:]:
        if len(r) != len(k):
            continue
        isin, nome, res, gruppo, val, emis, scad, ced, tipo, forma = (r[i].strip() for i in c)
        if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}\d", isin) or len(scad) < 10:
            continue
        emis, scad = _giorno(emis) if len(emis) >= 10 else "", _giorno(scad)
        paese, stato = res[2:] if len(res) == 4 else "", gruppo == "IG2"
        anni = (dt.date.fromisoformat(scad) - dt.date.fromisoformat(emis)).days / 365.25 if emis else 99
        try:
            ced = float(ced) if ced else 0.0
        except ValueError:
            ced = None
        nome = re.sub(r"^central government:\s*", "", nome, flags=re.I)
        out.append({"isin": isin, "nome": nome, "paese": paese, "stato": stato, "val": val, "scad": scad, "ced": ced, "var": tipo == "CD2",
                    "sigla": _sigla(paese, tipo, anni) if stato and isin[:2] == paese and forma != "AT02" else ""  # i titoli XS o emessi con programmi MTN non sono BTP, Bund...
                   , "parole": _norm(nome).split()})
    if len(out) < 1000:
        raise ValueError("elenco incompleto")
    return out


def _carica():
    p = os.path.join(CASA, "obbligazioni-bce.gz")
    try:
        nuovo = not os.path.exists(p) or time.time() - os.path.getmtime(p) > 3 * 86400
        if nuovo:
            try:
                pag = _scarica(BCE + "/mopo/coll/assets/html/list-MID.en.html", 3_000_000).decode("utf-8", "replace")
                m = re.search(r'href="(?:https://www\.ecb\.europa\.eu)?(/paym/coll/assets/html/dla/ea_MID/ea_csv_(\d{6})\.csv\.gz)"', pag)
                b = _scarica(BCE + m[1], 20_000_000)
                righe = leggi(b)
                os.makedirs(CASA, exist_ok=True)
                with open(p + ".tmp", "wb") as f:
                    f.write(b)
                os.replace(p + ".tmp", p)
                with open(p + ".data", "w") as f:
                    f.write(f"20{m[2][:2]}-{m[2][2:4]}-{m[2][4:]}")
            except Exception:
                if not os.path.exists(p):
                    raise
                nuovo = False
        if not nuovo:
            with open(p, "rb") as f:
                righe = leggi(f.read())
        with open(p + ".data") as f:
            data = f.read(10)
        _elenco.update(righe=righe, data=data, stato="pronto")
    except Exception as e:
        print("Elenco BCE:", type(e).__name__, e, file=sys.stderr)
        _elenco.update(stato="errore")


def _prepara():
    with _blocco:
        s, eta = _elenco["stato"], time.time() - _elenco["provato"]
        if s == "vuoto" or (s == "errore" and eta > 60) or (s == "pronto" and eta > 86400):
            _elenco["provato"] = time.time()
            if s != "pronto":
                _elenco["stato"] = "scarico"
            threading.Thread(target=_carica, daemon=True).start()
    return _elenco["stato"]


_VUOTE = re.compile(r"(di|del|della|dei|de|la|le|el|du|d|a|al|tasso|fisso|titol[oi]|obblig\w*|obligac\w*|obligat\w*|bonds?|bonos?|anleihen?|buon[oi]|poliennal[ei]|tesoro|rendiment\w*|"
                    r"prezz[oi]|scadenz\w*|cedol\w*|yields?|aziendal[ei]|corporate)$")
_STATO = re.compile(r"(stato|statali|sovran[oi]|government|govt|sovereign|state|estado|deuda|publica|etat|staat|staatsanleihen?|gouvernement)$")
SIGLE = {"btp": "BTP", "bot": "BOT", "cct": "CCT", "bund": "Bund", "bunds": "Bund", "bobl": "Bobl", "schatz": "Schatz", "bubill": "Bubill", "oat": "OAT",
         "btf": "BTF", "olo": "OLO", "dsl": "DSL", "ragb": "RAGB", "letra": "Letra", "letras": "Letra"}


def paesi_in(q):
    """(codici dei Paesi nominati, testo senza quei nomi)"""
    testo, trovati = f" {q} ", []
    for p, (_, nomi) in PAESI.items():
        for n in nomi.split():
            nuovo = re.sub(r" " + n.replace("+", " ") + (r" " if "+" in n or len(n) < 4 else r"[a-z]* "), " ", testo)
            if nuovo != testo:
                testo = nuovo
                if p not in trovati:
                    trovati.append(p)
    return trovati, testo.split()


def cerca(q):
    """Obbligazioni che corrispondono al testo: ISIN, sigla (BTP, Bund...), Paese, emittente, anno di scadenza, cedola."""
    q = _norm(q)
    if not _prepara() == "pronto":
        return {"stato": _elenco["stato"], "n": 0, "voci": [], "data": None}
    vuoto = {"stato": "pronto", "n": 0, "voci": [], "data": _elenco["data"]}
    R, oggi = _elenco["righe"], str(dt.date.today())
    if re.fullmatch(r"[a-z]{2}[a-z0-9]{2,9}\d?", q) and re.search(r"\d", q) and len(q) >= 6:
        v = [r for r in R if r["isin"].startswith(q.upper())]
    else:
        paesi, resto = paesi_in(q)
        sigla = anno = ced = None
        stato, nomi = False, []
        for w in resto:
            if w in SIGLE:
                sigla = SIGLE[w]
            elif _STATO.match(w):
                stato = True
            elif re.fullmatch(r"20[2-9]\d|21\d\d", w):
                anno = w
            elif re.fullmatch(r"\d{1,2}([.,]\d{1,3})?%|\d{1,2}[.,]\d{1,3}", w):
                ced = float(w.rstrip("%").replace(",", "."))
            elif w not in ("%",) and not _VUOTE.match(w):
                nomi.append(w.strip(".,%"))
        nomi = [n for n in nomi if n]
        if not (sigla or paesi or nomi) or any(len(n) < 2 for n in nomi):
            return vuoto
        stato = stato or bool(paesi and not nomi)

        def ok(r):
            return ((not sigla or r["sigla"] == sigla) and (not paesi or r["paese"] in paesi) and (not stato or r["stato"]) and (not anno or r["scad"][:4] == anno)
                    and (ced is None or r["ced"] is not None and abs(r["ced"] - ced) < 0.0005)
                    and all(any(p == n or len(n) > 3 and p.startswith(n) for p in r["parole"]) for n in nomi))
        v = [r for r in R if ok(r)]
    v = [r for r in v if r["scad"] >= oggi]
    # Prima i titoli con cedola, poi quelli senza (buoni a breve e cedole separate); dentro ogni gruppo per scadenza.
    v.sort(key=lambda r: (not r["ced"] and r["sigla"] == "", r["scad"], r["isin"]))
    return {"stato": "pronto", "n": len(v), "data": _elenco["data"], "voci": [{k: x for k, x in r.items() if k != "parole"} for r in v[:80]]}

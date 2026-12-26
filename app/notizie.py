# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Notizie per i mercati dai feed RSS pubblici dei giornali online.

Ogni voce ha titolo, breve descrizione (quella pubblicata dal giornale nel feed), testata, data e collegamento all'articolo.
L'importanza e' stimata da: argomento, numero di testate che ne parlano, quanto e' recente.
"""
import datetime as dt
import hashlib
import html
import math
import re
import unicodedata
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import requests
from lxml import etree

TESTATE = {"User-Agent": "StkComp/6.0 (lettore RSS personale)", "Accept": "application/rss+xml, application/xml, text/xml, */*;q=0.5"}
# (testata, indirizzo, True se la sezione e' economica)
FONTI = {
    "it": [("ANSA", "https://www.ansa.it/sito/notizie/economia/economia_rss.xml", True),
           ("ANSA", "https://www.ansa.it/sito/notizie/mondo/mondo_rss.xml", False),
           ("ANSA", "https://www.ansa.it/sito/notizie/tecnologia/tecnologia_rss.xml", False),
           ("Il Sole 24 Ore", "https://www.ilsole24ore.com/rss/finanza.xml", True),
           ("Il Sole 24 Ore", "https://www.ilsole24ore.com/rss/mondo.xml", False),
           ("la Repubblica", "https://www.repubblica.it/rss/economia/rss2.0.xml", True),
           ("AGI", "https://www.agi.it/economia/rss", True)],
    "en": [("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html", True),
           ("CNBC", "https://www.cnbc.com/id/19854910/device/rss/rss.html", False),
           ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories", True),
           ("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml", True),
           ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml", False),
           ("The Guardian", "https://www.theguardian.com/business/rss", True),
           ("The Guardian", "https://www.theguardian.com/world/rss", False),
           ("The New York Times", "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml", True),
           ("The New York Times", "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml", False)],
    "es": [("El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/economia/portada", True),
           ("El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada", False),
           ("El Mundo", "https://e00-elmundo.uecdn.es/elmundo/rss/economia.xml", True),
           ("Expansión", "https://e00-expansion.uecdn.es/rss/mercados.xml", True)],
    "fr": [("Le Monde", "https://www.lemonde.fr/economie/rss_full.xml", True),
           ("Le Monde", "https://www.lemonde.fr/international/rss_full.xml", False),
           ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_economie.xml", True),
           ("France 24", "https://www.france24.com/fr/%C3%A9co-tech/rss", True)],
    "de": [("tagesschau", "https://www.tagesschau.de/wirtschaft/index~rss2.xml", True),
           ("tagesschau", "https://www.tagesschau.de/ausland/index~rss2.xml", False),
           ("Der Spiegel", "https://www.spiegel.de/wirtschaft/index.rss", True),
           ("F.A.Z.", "https://www.faz.net/rss/aktuell/wirtschaft/", True),
           ("Handelsblatt", "https://www.handelsblatt.com/contentexport/feed/finanzen", True)],
}

# categoria -> (peso, radici in piu' lingue); il testo e' gia' minuscolo e senza accenti
ARGOMENTI = {
    "banche": (3, r"fed|federal reserve|bce|ecb|ezb|lagarde|powell|warsh|boj|bank of (?:japan|england)|banc[ah]e? central\w*|banco central|"
                  r"central banks?|banques? centrales?|notenbank\w*|tass[oi] (?:di interesse|d'interesse|bce|fed)|tassi|interest rates?|rate (?:cut|hike)s?|"
                  r"tipos de interes|taux|leitzins\w*|zinsen|inflazione|inflation\w*|inflacion"),
    "mercati": (3, r"bors[ae]|piazza affari|wall street|mercat[oi] (?:finanziar|azionar)\w*|stock markets?|stocks?|shares|bolsas?|bourses?|boerse\w*|borse\w*|"
                   r"aktien\w*|spread|btp|bonds?|treasur\w+|dax|nasdaq|ftse|ibex|cac 40|s&p 500|dow jones|bitcoin|crypto\w*|criptovalut\w*|rally|sell-?off"),
    "conflitti": (2.5, r"guerr[ae]s?|war|wars|krieg\w*|ucrain\w*|ukrain\w*|gaza|israel\w*|iran\w*|taiwan\w*|missil\w*|rakete\w*|ceasefire|"
                       r"cessate il fuoco|alto el fuego|cessez-le-feu|waffenruhe|waffenstillstand\w*|tregua|treve|nato|otan|hormuz|houthi\w*|hezbollah|"
                       r"truppe|troops|raid|airstrikes?"),
    "politica": (2, r"trump|dazi|dazio|tariffs?|aranceles?|droits de douane|zoell?e|zolle?|zolle\w*|sanzion\w*|sanctions?|sanciones|sanktion\w*|xi jinping|putin|"
                    r"casa bianca|white house|casa blanca|maison blanche|weisses haus|elezion\w*|elections?|elecciones|wahlen|congress|congreso|"
                    r"shutdown|manovra|legge di bilancio|budget|haushalt\w*|commissione europea|european commission|ue|eu|g7|g20|opec\+? meeting"),
    "tecnologia": (2.2, r"intelligenza artificiale|artificial intelligence|inteligencia artificial|intelligence artificielle|kuenstliche intelligenz|"
                        r"kunstliche intelligenz|a\.?i\.?|ia|ki|nvidia|jensen huang|openai|anthropic|chips?|semicon\w*|halbleiter\w*|quantum|quantistic\w*|"
                        r"cuantic\w*|quantique\w*|quanten\w*|crittograf\w*|encrypt\w*|cryptograph\w*|cifrado|chiffrement|verschlussel\w*|cyber\w*|ciber\w*|"
                        r"hacker\w*|apple|microsoft|google|alphabet|amazon|meta platforms|tesla|tsmc|asml"),
    "energia": (2, r"petroli\w*|oil|crude|brent|wti|opec|opep|gas|petrole|petroleo|erdol|olpreis\w*|oro|gold|goldpreis\w*|rame|copper|cobre|uranio|uranium|"
                   r"nuclear\w*|nucleaire|energi[ae]\w*|energy|lng|gnl"),
    "aziende": (1.8, r"ceo|amministratore delegato|chief executive|consejero delegado|directeur general|vorstandschef\w*|dimission\w*|dimette|resigns?|steps? down|"
                     r"dimite|demission\w*|rucktritt|acquisizion\w*|acquires?|merger|fusion\w*|opa|takeover|ubernahme|bancarotta|fallimento|bankruptcy|"
                     r"insolven\w*|trimestral\w*|earnings|utili|quartalszahlen|ipo|licenziament\w*|layoffs?|despidos|unicredit|stellantis|enel|eni|volkswagen"),
}
ARGOMENTI = {k: (p, re.compile(r"(?<![\w.])(?:%s)(?![\w])" % r)) for k, (p, r) in ARGOMENTI.items()}
FUORI = re.compile(r"(?<!\w)(?:calcio|serie a|football|premier league|nba|tennis|oroscopo|horoscope|gossip|celebrity|recipe|ricett\w+|futbol|fussball|"
                   r"royal family|sudoku|quiz|podcast|crossword|cruciverba|lotto|superenalotto)(?!\w)")
VUOTE = set("""della delle degli dello nella nelle sulla sulle dopo prima come sono with from that this after over have will says said what
para como tras sobre desde pour dans avec apres plus sont nach uber wird werden einer eine oder nicht about into amid more than""".split())


def _piano(s):
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("’", "'").replace("ß", "ss"))
    return "".join(c for c in s if not unicodedata.combining(c))


def _testo(s, massimo=None):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s or "")
    s = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s)))
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*(?:Continue reading\.*|Leggi tutto\.*|Lire la suite\.*|Seguir leyendo\.*|\[…\]|\[\.\.\.\])$", "", s)
    if massimo and len(s) > massimo:
        s = s[:massimo].rsplit(" ", 1)[0].rstrip(",;:. ") + "…"
    return s


def _data(s):
    s = (s or "").strip()
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def analizza(xml, testata, economica, lingua):
    """Voci di un feed RSS o Atom."""
    p = etree.XMLParser(resolve_entities=False, no_network=True, recover=True, huge_tree=False)
    radice = etree.fromstring(xml, p)
    if radice is None:
        return []
    out = []
    for e in radice.iter("{*}item", "{*}entry"):
        c = {}
        for f in e:
            if isinstance(f.tag, str):
                n = etree.QName(f).localname.lower()
                if n == "link":
                    v = (f.text or "").strip() or (f.get("href") if f.get("rel", "alternate") == "alternate" else "")
                else:
                    v = "".join(f.itertext())
                if v and n not in c:
                    c[n] = v
        titolo, url = _testo(c.get("title"), 220), (c.get("link") or "").strip()
        quando = _data(c.get("pubdate") or c.get("published") or c.get("updated") or c.get("date"))
        if not titolo or not quando or urlsplit(url).scheme not in ("http", "https"):
            continue
        testo = _testo(c.get("description") or c.get("summary"), 340)
        out.append({"titolo": titolo, "testo": "" if _piano(testo) == _piano(titolo) else testo, "url": url, "fonte": testata,
                    "data": quando, "lingua": lingua, "eco": economica})
    return out


def scarica(fonte, lingua):
    testata, url, eco = fonte
    with requests.get(url, headers=TESTATE, timeout=12, stream=True) as r:
        r.raise_for_status()
        dati = r.raw.read(4_000_000, decode_content=True)
    return analizza(dati, testata, eco, lingua)


def _valuta(v, ora):
    t, d = _piano(v["titolo"]), _piano(v["testo"])
    if FUORI.search(t):
        return None
    punti, trovati = 0, {}
    for k, (peso, r) in ARGOMENTI.items():
        nt = len({m for m in r.findall(t)})
        nd = len({m for m in r.findall(d)})
        if nt or nd:
            trovati[k] = peso * (min(nt, 2) + 0.35 * min(nd, 2))
            punti += min(trovati[k], peso * 1.6)
    if not trovati and not v["eco"]:
        return None
    if not v["eco"] and max(trovati.values()) < 1.5:
        return None
    punti = min(punti, 9) + (1.2 if v["eco"] else 0)
    ore = max(0, (ora - v["data"]).total_seconds() / 3600)
    v["cat"] = max(trovati, key=trovati.get) if trovati else "economia"
    v["_p"] = punti
    v["_ore"] = ore
    v["_parole"] = {w[:7] for w in re.findall(r"[a-z0-9]{4,}", t) if w not in VUOTE}
    return v


def classifica(voci, ora=None, massimo=40):
    ora = ora or dt.datetime.now(dt.timezone.utc)
    buone, visti = [], set()
    for v in voci:
        k = v["url"].split("?")[0]
        if k in visti or (v["data"] - ora).total_seconds() > 3600:
            continue
        visti.add(k)
        if (v := _valuta(v, ora)) and v["_ore"] <= 96:
            buone.append(v)
    buone.sort(key=lambda v: -v["_p"] * math.exp(-v["_ore"] / 20))
    gruppi = []
    for v in buone:
        for g in gruppi:
            a, b = v["_parole"], g[0]["_parole"]
            comuni = len(a & b)
            if v["lingua"] == g[0]["lingua"] and comuni >= 3 and comuni / max(1, min(len(a), len(b))) >= 0.5:
                g.append(v)
                break
        else:
            gruppi.append([v])
    out = []
    for g in gruppi:
        v, testate = g[0], {x["fonte"] for x in g}
        altre, gia = [], {v["fonte"]}
        for x in g[1:]:
            if x["fonte"] not in gia:
                gia.add(x["fonte"])
                altre.append({"fonte": x["fonte"], "url": x["url"]})
        forza = (v["_p"] + 2.5 * (len(testate) - 1)) * math.exp(-v["_ore"] / 20)
        out.append((forza, {"id": hashlib.sha1(v["url"].encode()).hexdigest()[:12], "titolo": v["titolo"], "testo": v["testo"] or next((x["testo"] for x in g if x["testo"]), ""),
                            "url": v["url"], "fonte": v["fonte"], "lingua": v["lingua"], "cat": v["cat"],
                            "data": v["data"].strftime("%Y-%m-%dT%H:%M:%SZ"), "altre": altre}))
    out.sort(key=lambda x: -x[0])
    return [x[1] for x in out[:massimo]]


def raccogli(lingue, prendi, mappa=map):
    """`prendi(fonte, lingua)` restituisce le voci di un feed (con cache) oppure solleva un errore."""
    def uno(x):
        try:
            return x[0][0], prendi(*x)
        except Exception as e:
            print("Notizie:", x[0][0], type(e).__name__, str(e)[:120])
            return x[0][0], None
    esiti = list(mappa(uno, [(f, l) for l in lingue for f in FONTI[l]]))
    ok = sorted({n for n, v in esiti if v})
    ko = sorted({n for n, v in esiti if not v} - set(ok))
    # le voci si copiano: la classifica vi scrive sopra
    per_lingua = [classifica([dict(x) for f, (n, v) in zip([l for l in lingue for _ in FONTI[l]], esiti) if v and f == l for x in v]) for l in lingue]
    # si alternano le lingue, cosi' la stampa inglese (piu' numerosa) non nasconde quella nazionale
    voci = []
    for i in range(max(map(len, per_lingua), default=0)):
        voci += [p[i] for p in per_lingua if i < len(p)]
    return {"voci": voci[:40], "fonti": ok, "mancanti": ko}

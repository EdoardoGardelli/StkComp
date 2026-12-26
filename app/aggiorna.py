# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Aggiornamenti da GitHub e iscrizione agli avvisi via mail."""
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import firma
import versione as V

CASA = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "StkComp")
API = "https://api.github.com"
SITO = "https://github.com"
NOME_FILE = "StkComp-Setup.exe"
MASSIMO = 600_000_000
chiudi = None  # impostata da desktop.py: chiude la finestra e quindi il programma

_blocco = threading.Lock()
_ultimo = {"quando": 0, "durata": 0, "dati": None, "errore": False}
_scarico = {"stato": "fermo", "percento": 0}  # fermo, scarico, avvio, errore


def numeri(v):
    """"v7.10" -> (7, 10); None se non e' un numero di versione."""
    m = re.fullmatch(r"v?(\d{1,4}(?:\.\d{1,4}){0,3})", v or "")
    if not m:
        return None
    n = [int(x) for x in m[1].split(".")]
    while n and n[-1] == 0:
        n.pop()
    return tuple(n)


def pubblicata():
    """L'ultima versione pubblicata su GitHub, se ha un file con impronta SHA-256."""
    r = Request(f"{API}/repos/{V.REPO}/releases/latest",
                headers={"Accept": "application/vnd.github+json", "User-Agent": "StkComp/" + V.VERSIONE})
    with urlopen(r, timeout=10) as f:
        d = json.loads(f.read(2_000_000))
    n = numeri(d.get("tag_name"))
    if not n:
        return None
    for a in d.get("assets", []):
        impronta = re.fullmatch(r"sha256:([0-9a-f]{64})", a.get("digest") or "")
        url = a.get("browser_download_url") or ""
        if a.get("name") == NOME_FILE and impronta and 0 < a.get("size", 0) <= MASSIMO \
                and url.startswith(f"{SITO}/{V.REPO}/releases/download/"):
            return {"versione": d["tag_name"].lstrip("v"), "note": (d.get("body") or "")[:4000], "url": url,
                    "impronta": impronta[1], "byte": a["size"]}
    return None


def firmata(d, chiave):
    """Vero se accanto al programma c'e' la firma del creatore per questa versione e questo file."""
    try:
        with urlopen(Request(d["url"] + ".firma", headers={"User-Agent": "StkComp/" + V.VERSIONE}), timeout=10) as r:
            f = bytes.fromhex(r.read(1000).decode("ascii").strip())
    except HTTPError as e:
        if e.code == 404:
            return False
        raise
    except ValueError:
        return False
    return firma.verifica(bytes.fromhex(chiave), firma.messaggio(d["versione"], d["impronta"]), f)


def _chiedi():
    d = pubblicata()
    if not d or numeri(d["versione"]) <= numeri(V.VERSIONE):
        return None
    if V.CHIAVE and not firmata(d, V.CHIAVE):  # senza firma valida la versione nuova non si propone nemmeno
        print("Aggiornamento", d["versione"], "ignorato: firma mancante o non valida.", file=sys.stderr)
        return None
    return d


def stato(subito=False):
    if V.REPO:
        with _blocco:
            eta = time.time() - _ultimo["quando"]
            if eta > _ultimo["durata"] or (subito and eta > 20):
                try:
                    _ultimo.update(dati=_chiedi(), errore=False, durata=6 * 3600)
                except Exception as e:
                    print("Aggiornamenti:", type(e).__name__, e, file=sys.stderr)
                    _ultimo.update(errore=True, durata=900)
                _ultimo["quando"] = time.time()
    d = _ultimo["dati"]
    return {"attivo": bool(V.REPO), "errore": _ultimo["errore"], "nuova": d and {k: d[k] for k in ("versione", "note", "byte")},
            "sito": f"{SITO}/{V.REPO}/releases/latest" if V.REPO else None, "mail": bool(V.POSTA), **_scarico}


def _scarica(d):
    cart = os.path.join(CASA, "aggiornamento")
    finale = os.path.join(cart, NOME_FILE)
    try:
        os.makedirs(cart, exist_ok=True)
        h, fatti = hashlib.sha256(), 0
        with urlopen(Request(d["url"], headers={"User-Agent": "StkComp/" + V.VERSIONE}), timeout=30) as r, open(finale + ".parte", "wb") as f:
            while b := r.read(1 << 18):
                fatti += len(b)
                if fatti > d["byte"]:
                    raise ValueError("file piu' grande del previsto")
                h.update(b)
                f.write(b)
                _scarico["percento"] = fatti * 100 // d["byte"]
        if h.hexdigest() != d["impronta"]:
            raise ValueError("impronta SHA-256 diversa")
        os.replace(finale + ".parte", finale)
        _scarico["stato"] = "avvio"
        subprocess.Popen([finale, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/AGGIORNA=1"], cwd=cart, close_fds=True)
        time.sleep(1.5)  # il tempo di mostrare "Sto installando" nella pagina
        if chiudi:
            chiudi()
    except Exception as e:
        print("Aggiornamento non riuscito:", type(e).__name__, e, file=sys.stderr)
        for p in (finale, finale + ".parte"):
            try:
                os.remove(p)
            except OSError:
                pass
        _scarico["stato"] = "errore"


def installa():
    with _blocco:
        d = _ultimo["dati"]
        if d and sys.platform == "win32" and _scarico["stato"] in ("fermo", "errore"):
            _scarico.update(stato="scarico", percento=0)
            threading.Thread(target=_scarica, args=(d,), daemon=True).start()
    return stato()


def iscrivi(iscritto=True, testo="", gmail=False):
    """Apre una mail gia' scritta verso il creatore: si iscrive (o si cancella) solo chi la invia davvero."""
    oggetto = "StkComp iscrizione" if iscritto else "StkComp cancellazione"
    if gmail:
        url = "https://mail.google.com/mail/?" + urlencode({"view": "cm", "to": V.POSTA, "su": oggetto, "body": testo[:500]})
    else:
        url = f"mailto:{V.POSTA}?" + urlencode({"subject": oggetto, "body": testo[:500]}, quote_via=quote)
    try:
        return {"ok": bool(webbrowser.open(url)), "posta": V.POSTA, "oggetto": oggetto}
    except Exception:
        return {"ok": False, "posta": V.POSTA, "oggetto": oggetto}

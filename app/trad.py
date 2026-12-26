# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Modelli di traduzione dall'inglese di Mozilla (gli stessi di Firefox Translations).

Si scaricano una sola volta, solo dall'archivio ufficiale di Mozilla su GitHub, e si accettano soltanto se
l'impronta SHA-256 coincide con quella pubblicata nel repository (commit e7957fc). La traduzione avviene poi sul PC.
"""
import gzip
import hashlib
import io
import os
import threading

import requests

BASE = "https://media.githubusercontent.com/media/mozilla/firefox-translations-models/e7957fc/models/base-memory/en{l}/{f}"
FILE = {
    "it": {
        "model": ("model.enit.intgemm.alphas.bin.gz",
                  "cfff470e9f29e27132723589a8bc985648f92773410e5f6fc43293d9e19f97f1", 23892889),
        "lex": ("lex.50.50.enit.s2t.bin.gz",
                  "cd7ef06c0b872c15286a9796f105eb62693f14665490546ac70ce1c6c8f16d47", 2209348),
        "vocab": ("vocab.enit.spm.gz",
                  "8f99a6f493bf7e1a03fbba19928d7dc7bf9a1b7938238467f3e80a58c0d50485", 407598),
    },
    "es": {
        "model": ("model.enes.intgemm.alphas.bin.gz",
                  "fe4025fde24a4d5f80533cfb7acd53d0eb7f194dfc2d8f427f0d4563cfb6ac06", 22698792),
        "lex": ("lex.50.50.enes.s2t.bin.gz",
                  "37a067966f28ff0ba430fddb7412bc5b07afa2cd2fd5a46d9ad74045a1a06380", 2265250),
        "vocab": ("vocab.enes.spm.gz",
                  "ae2760c04bc6eb5362b16e5c2f145c376bb04bac421c33ba3c0766805e6f03b3", 409312),
    },
    "fr": {
        "model": ("model.enfr.intgemm.alphas.bin.gz",
                  "22cdaf3dc9a1da6e5818b5576737182467f3cd97e6fd6f94e4273eb7b56d1e3f", 23045432),
        "lex": ("lex.50.50.enfr.s2t.bin.gz",
                  "055987f0b585b61c4914fb4469e2392fda0b25d3f7784275974f920e7b631997", 2297334),
        "vocab": ("vocab.enfr.spm.gz",
                  "5dcadaad8191fb4eb7677bce07098a20221dec95976a4db796f3a17cc82b4541", 409706),
    },
    "de": {
        "model": ("model.ende.intgemm.alphas.bin.gz",
                  "e3a74458faba3ab2752ed8355c5e3979f13395279c8fc1bd3f54a3c2316e4975", 22992073),
        "lex": ("lex.50.50.ende.s2t.bin.gz",
                  "0370d79cda6fed5dfa8f9b2a0009459bd2766893825bb5b8b5114169d18da6c4", 2314750),
        "vocab": ("vocab.ende.spm.gz",
                  "3b2ddbfac73f994f151a8994447d6b3d41ab0d3435da56f79c233f34d03e45c2", 413879),
    },
}

_stato, _lock = {}, threading.Lock()


def cartella():
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "StkComp", "traduttore")


def percorso(lingua, parte):
    return os.path.join(cartella(), f"en{lingua}.{parte}") if lingua in FILE and parte in FILE[lingua] else None


def pronta(lingua):
    return all(os.path.exists(percorso(lingua, p)) for p in FILE[lingua])


def _scarica(lingua):
    try:
        os.makedirs(cartella(), exist_ok=True)
        totale = sum(x[2] for x in FILE[lingua].values())
        fatto = 0
        for parte, (nome, impronta, dim) in FILE[lingua].items():
            dest = percorso(lingua, parte)
            if os.path.exists(dest):
                fatto += dim
                continue
            buf = io.BytesIO()
            with requests.get(BASE.format(l=lingua, f=nome), stream=True, timeout=30) as r:
                r.raise_for_status()
                for pezzo in r.iter_content(1 << 16):
                    buf.write(pezzo)
                    if buf.tell() > dim:
                        raise ValueError("dimensione inattesa")
                    _stato[lingua] = {"stato": "scarico", "perc": round((fatto + buf.tell()) / totale * 100)}
            dati = buf.getvalue()
            if hashlib.sha256(dati).hexdigest() != impronta:
                raise ValueError("impronta diversa da quella di Mozilla: file rifiutato")
            fatto += dim
            with open(dest + ".tmp", "wb") as fh:
                fh.write(gzip.decompress(dati))
            os.replace(dest + ".tmp", dest)
        _stato[lingua] = {"stato": "pronta"}
    except Exception as e:
        print("Traduttore:", type(e).__name__, e)
        _stato[lingua] = {"stato": "errore"}


def stato(lingua, avvia=False):
    if lingua not in FILE:
        return {"stato": "assente"}
    if pronta(lingua):
        return {"stato": "pronta"}
    with _lock:
        s = _stato.get(lingua)
        if avvia and (not s or s["stato"] == "errore"):
            s = _stato[lingua] = {"stato": "scarico", "perc": 0}
            threading.Thread(target=_scarica, args=(lingua,), daemon=True).start()
    return s or {"stato": "da scaricare", "mb": round(sum(x[2] for x in FILE[lingua].values()) / 1e6)}

# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Solo per Mac. Il componente che scarica da Yahoo chiede gli indirizzi dei siti direttamente al router: per macOS e'
un accesso alla rete locale, che fa comparire una richiesta di permesso e, se negato, lascerebbe l'app senza dati.
Qui gli indirizzi li cerca macOS, che non ha bisogno di permessi, e si passano gia' pronti."""
import socket
import threading
import time
from urllib.parse import urlsplit

SITI = ("query1.finance.yahoo.com", "query2.finance.yahoo.com", "finance.yahoo.com", "fc.yahoo.com", "guce.yahoo.com", "consent.yahoo.com")
_noti, _lucchetto = {}, threading.Lock()


def indirizzi(sito):
    """La voce "+sito:443:indirizzi" per curl, rinnovata ogni 5 minuti; None se il sito non si trova."""
    with _lucchetto:
        v = _noti.get(sito)
    if v and time.time() - v[0] < 300:
        return v[1]
    try:
        ip = list(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(sito, 443, type=socket.SOCK_STREAM)))
    except OSError:
        return v[1] if v else None
    voce = f"+{sito}:443:" + ",".join(f"[{x}]" if ":" in x else x for x in ip)
    with _lucchetto:
        _noti[sito] = (time.time(), voce)
    return voce


def prepara():
    from curl_cffi import CurlOpt
    from curl_cffi.requests import Session
    originale = Session.request

    def richiesta(self, method, url, *a, **k):
        siti = dict.fromkeys((urlsplit(str(url)).hostname or "", *SITI))
        voci = [v for v in (indirizzi(s) for s in siti if s) if v]
        k["curl_options"] = {**(k.get("curl_options") or {}), CurlOpt.RESOLVE: voci}
        return originale(self, method, url, *a, **k)
    Session.request = richiesta

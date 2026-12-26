# Controllo informativo: confronta i cambi fissi ufficiali con Yahoo e cerca le monete senza dati. Uso: python cambi.py cartella-app
import sys
sys.path.insert(0, sys.argv[1])
import monete
import yfinance as yf


def scarica(s):
    return yf.download(s, period="1mo", interval="1d", auto_adjust=False, progress=False)["Close"]


try:
    c = scarica(monete.SIMBOLI)
    t = {k[:3]: c[k].dropna() for k in c if len(c[k].dropna())}
    for k, (rif, v) in monete.FISSE.items():
        if k in t and (rif == "USD" or rif in t):
            r = t[k] / (v * (1 if rif == "USD" else t[rif])) - 1
            print("scarto", k, rif, " ".join(f"{100 * x:+.1f}%" for x in r.dropna().iloc[-10:]))
    senza = [k for k in monete.CODICI if k != "USD" and k not in t]
    print("senza dati:", " ".join(senza))
    altri = [f(k) for k in senza for f in (lambda k: "USD" + k + "=X", lambda k: "EUR" + k + "=X", lambda k: k + "USD=X")]
    c = scarica(altri)
    print("con un altro simbolo:", " ".join(f"{k}({c[k].dropna().iloc[-1]:.6g}, {len(c[k].dropna())})" for k in c if len(c[k].dropna())))
except Exception as e:
    print("cambi:", type(e).__name__, e)

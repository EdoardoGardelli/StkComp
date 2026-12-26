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
    df = yf.download(monete.SIMBOLI, period="1y", interval="1d", auto_adjust=False, progress=False)
    tab = monete.tabella(df)
    print("senza dati:", " ".join(k for k in monete.CODICI if k not in tab))
    print("solo valore attuale:", " ".join(k for k in tab if len(tab[k]) < 2))
    print("irregolari:", " ".join(k for k in tab if tab[k].attrs.get("incerta")))
    print("fisse:", " ".join(k for k in tab if tab[k].attrs.get("fissa")))
    for k in "EUR PLN TRY KES DOP GEL".split():
        g = df["Close"][k + "=X"].dropna()
        print(k, "Yahoo", " ".join(f"{x:.5g}" for x in g.iloc[-8:]), "| StkComp", " ".join(f"{x:.5g}" for x in tab.get(k, g).iloc[-8:]))
    var = {k: 100 * (s.iloc[-1] / s.iloc[-2] - 1) for k, s in tab.items() if len(s) > 1 and not s.attrs.get("incerta")}
    print("variazioni oltre l'1,5% rimaste:", " ".join(f"{k} {v:+.1f}%" for k, v in var.items() if abs(v) > 1.5))
except Exception as e:
    print("cambi:", type(e).__name__, e)

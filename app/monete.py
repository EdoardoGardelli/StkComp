# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Tutte le monete rispetto a una moneta di base. Da Yahoo si scaricano i cambi con il dollaro, gli altri si calcolano."""
import pandas as pd

# Codici ISO 4217, prima le monete piu' scambiate. I nomi, nella lingua scelta, li scrive la pagina.
PRIME = "EUR USD GBP JPY CHF CNY CAD AUD NZD SEK NOK DKK".split()
CODICI = PRIME + """
ISK PLN CZK HUF RON RSD MKD ALL BAM MDL UAH BYN RUB TRY GEL AMD AZN KZT UZS TJS TMT ILS JOD LBP SYP IQD IRR KWD BHD QAR SAR AED OMR YER
EGP LYD TND DZD MAD MRU SDG ETB ERN DJF SOS KES UGX TZS RWF BIF CDF AOA ZMW MWK MZN ZAR NAD BWP LSL SZL MGA MUR SCR KMF XOF XAF CVE
GMD GNF SLE LRD GHS NGN STN INR PKR BDT LKR NPR BTN MVR AFN MMK THB LAK KHR VND IDR MYR SGD BND PHP TWD HKD MOP KRW KPW MNT PGK FJD SBD VUV
WST TOP XPF CNH MXN GTQ BZD HNL NIO CRC PAB CUP DOP HTG JMD TTD BBD BSD BMD KYD XCD AWG XCG COP VES GYD SRD PEN BOB PYG UYU ARS CLP BRL FKP
GIP SHP""".split()
SIMBOLI = [c + "=X" for c in CODICI if c not in ("USD", "BTN")]  # il BTN vale sempre una rupia indiana
# Mercati grandi: qui un movimento del 2-3% in un giorno e' reale.
LIQUIDE = PRIME + "PLN CZK HUF RON TRY ILS ZAR MXN BRL CLP COP INR KRW SGD HKD THB TWD PHP MYR IDR".split()
# Cambi fissati ufficialmente: moneta -> (moneta di riferimento, unita' per 1 di quella). Yahoo per queste sbaglia anche del 3%.
FISSE = {"AED": ("USD", 3.6725), "SAR": ("USD", 3.75), "QAR": ("USD", 3.64), "BHD": ("USD", .376), "OMR": ("USD", .3845), "JOD": ("USD", .709),
         "BSD": ("USD", 1), "BMD": ("USD", 1), "PAB": ("USD", 1), "BBD": ("USD", 2), "BZD": ("USD", 2), "AWG": ("USD", 1.79), "XCG": ("USD", 1.79),
         "XCD": ("USD", 2.7), "KYD": ("USD", 1 / 1.2), "DJF": ("USD", 177.721), "ERN": ("USD", 15), "TMT": ("USD", 3.5),
         "XOF": ("EUR", 655.957), "XAF": ("EUR", 655.957), "KMF": ("EUR", 491.96775), "CVE": ("EUR", 110.265), "STN": ("EUR", 24.5),
         "BAM": ("EUR", 1.95583), "XPF": ("EUR", 1000 / 8.38), "FKP": ("GBP", 1), "GIP": ("GBP", 1), "SHP": ("GBP", 1),
         "NAD": ("ZAR", 1), "LSL": ("ZAR", 1), "SZL": ("ZAR", 1), "BTN": ("INR", 1), "NPR": ("INR", 1.6), "BND": ("SGD", 1), "MOP": ("HKD", 1.03)}
VECCHIO = 12  # giorni senza dati dopo i quali un cambio non si mostra piu'


def voci():
    """Per il catalogo: simbolo interno, nome (lo completa la pagina), parole per la ricerca."""
    return [("FX:" + c, "moneta:" + c, c.lower() + " valuta moneta cambio") for c in CODICI]


def pulisci(s):
    """Toglie i valori isolati e assurdi: un giorno lontano oltre il 15% da entrambi i vicini, che tra loro concordano."""
    s = s[s > 0]
    p, d = s.shift(1), s.shift(-1)
    if len(s) < 3:
        return s
    return s[~(((s / p - 1).abs() > .15) & ((s / d - 1).abs() > .15) & ((p / d - 1).abs() < .05))]


def feriali(s):
    """Senza sabati e domeniche. Nel fine settimana Yahoo mette li' il valore attuale: diventa quello di venerdi'."""
    if s.index[-1].dayofweek >= 5:
        g = s.index[-1] - pd.Timedelta(days=s.index[-1].dayofweek - 4)
        s = pd.concat([s[s.index < g], pd.Series([s.iloc[-1]], index=[g])])
    return s[s.index.dayofweek < 5]


def irregolare(s, liquida=False):
    """Vero se lo storico non e' affidabile: per molte monete poco scambiate le chiusure di Yahoo ballano di qualche punto
    percentuale da un giorno all'altro, oppure stanno tutte un po' sotto al valore attuale."""
    if len(s) < 12:
        return False
    p = s.iloc[-121:-1]
    balla = ((p / p.rolling(11, center=True, min_periods=4).median() - 1).abs() > .012).mean()
    v = p.pct_change().dropna()
    torna = float((v.iloc[1:].to_numpy() * v.iloc[:-1].to_numpy()).mean() / (v.var() or 1))  # vicino a -0,5 se ogni salto si annulla il giorno dopo
    return (balla > .06 and torna < -.2) or not liquida and (
        .02 < abs(s.iloc[-1] / s.iloc[-11:-1].median() - 1) < .06 or .012 < abs(s.iloc[-1] / s.iloc[-2] - 1) < .06)


def liscia(s):
    """Lo storico irregolare diventa una mediana mobile, raccordata al valore attuale se la distanza e' quella tipica di questi difetti."""
    m = s.iloc[:-1].rolling(11, center=True, min_periods=4).median().bfill().ffill()
    salto = s.iloc[-1] / s.iloc[-11:-1].median()
    if abs(salto - 1) < .06:
        m = m * salto
    return pd.concat([m, s.iloc[-1:]])


def tabella(df):
    """Da yf.download a {codice: quante unita' vale un dollaro, giorno per giorno}."""
    c = df["Close"]
    out = {}
    for k in CODICI:
        if k + "=X" in c:
            s = c[k + "=X"].dropna()
            if len(s):
                s = pulisci(feriali(s))
                if k not in PRIME and irregolare(s, k in LIQUIDE):
                    s = liscia(s)
                    s.attrs["incerta"] = True
                out[k] = s
    fine = max((s.index[-1] for s in out.values()), default=None)
    out = {k: s for k, s in out.items() if (fine - s.index[-1]).days <= VECCHIO}
    if out:
        giorni = sorted(set().union(*(s.index for s in out.values())))
        out["USD"] = pd.Series(1.0, index=pd.DatetimeIndex(giorni))
        for k, (rif, v) in FISSE.items():
            # Se Yahoo dice tutt'altro (oltre il 10%), il cambio fisso potrebbe essere stato abbandonato: vale Yahoo.
            if rif in out and (k not in out or abs(out[k].iloc[-5:].median() / (out[rif].iloc[-1] * v) - 1) < .1):
                out[k] = out[rif] * v
                out[k].attrs["fissa"] = rif
    return out


def contro(tab, base):
    """Quanto vale 1 unita' di `base` nelle altre monete: [{s, nome, cod, d, c}]. Le monete di cui Yahoo da' solo il valore attuale hanno un punto solo."""
    b = tab[base]
    out = []
    for k in CODICI:
        if k == base or k not in tab:
            continue
        s = tab[k]
        if k == "USD" or tab[k].attrs.get("fissa") == "USD":
            s = s.reindex(b.index).ffill().bfill()
        r = (s / b.reindex(b.index.union(s.index)).ffill(limit=5).reindex(s.index)).dropna()
        if len(r):
            a = {x: v for x, v in tab[k].attrs.items() if x in ("fissa", "incerta")}
            if tab[base].attrs.get("incerta"):
                a["incerta"] = True
            out.append({**a, "s": "FX:" + k, "nome": "moneta:" + k, "cod": k, "d": [str(x)[:10] for x in r.index], "c": [float(f"{x:.6g}") for x in r]})
    return out

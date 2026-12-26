# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Quotazioni dei principali mercati, dei titoli del giorno e relativi andamenti (Yahoo Finance)."""
# (simbolo, nome) - i nomi in italiano vengono tradotti dalla pagina
GRUPPI = {
    "indici": [("FTSEMIB.MI", "FTSE MIB"), ("^STOXX50E", "Euro Stoxx 50"), ("^GDAXI", "DAX"), ("^FCHI", "CAC 40"), ("^IBEX", "IBEX 35"),
               ("^FTSE", "FTSE 100"), ("^SSMI", "SMI"), ("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"),
               ("^RUT", "Russell 2000"), ("^VIX", "VIX (paura)"), ("^N225", "Nikkei 225"), ("^HSI", "Hang Seng"),
               ("000001.SS", "Shanghai"), ("^KS11", "KOSPI"), ("^BSESN", "Sensex"), ("^BVSP", "Bovespa")],
    "futures": [("ES=F", "S&P 500"), ("NQ=F", "Nasdaq 100"), ("YM=F", "Dow Jones"), ("RTY=F", "Russell 2000"), ("NKD=F", "Nikkei 225"),
                ("ZN=F", "Treasury 10 anni")],
    "materie": [("GC=F", "Oro"), ("SI=F", "Argento"), ("PL=F", "Platino"), ("HG=F", "Rame"), ("ALI=F", "Alluminio"),
                ("BZ=F", "Petrolio Brent"), ("CL=F", "Petrolio WTI"), ("NG=F", "Gas naturale USA"), ("TTF=F", "Gas naturale Europa"),
                ("ZW=F", "Grano"), ("ZC=F", "Mais"), ("ZS=F", "Soia"), ("KC=F", "Caffè"), ("CC=F", "Cacao"), ("SB=F", "Zucchero")],
    "valute": [("EURUSD=X", "EUR/USD"), ("EURGBP=X", "EUR/GBP"), ("EURCHF=X", "EUR/CHF"), ("EURJPY=X", "EUR/JPY"), ("GBPUSD=X", "GBP/USD"),
               ("JPY=X", "USD/JPY"), ("CNY=X", "USD/CNY"), ("DX-Y.NYB", "Indice del dollaro")],
    "cripto": [("BTC-USD", "Bitcoin"), ("ETH-USD", "Ethereum"), ("BNB-USD", "BNB"), ("SOL-USD", "Solana"), ("XRP-USD", "XRP")],
    "tassi": [("^IRX", "USA 3 mesi"), ("^FVX", "USA 5 anni"), ("^TNX", "USA 10 anni"), ("^TYX", "USA 30 anni")],
}
LISTE = {"rialzi": "day_gainers", "ribassi": "day_losers", "scambi": "most_actives"}


def estrai(df, gruppo):
    """Da yf.download a [{s, nome, d, c}], saltando i simboli senza dati."""
    out = []
    for s, nome in GRUPPI[gruppo]:
        try:
            c = df["Close"][s].dropna()
        except KeyError:
            continue
        if len(c) >= 2:
            out.append({"s": s, "nome": nome, "d": [str(x)[:10] for x in c.index], "c": [float(f"{x:.6g}") if x < 100 else round(float(x), 3) for x in c]})
    return out

# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Quotazioni dei principali mercati, dei titoli del giorno e relativi andamenti (Yahoo Finance)."""
import monete
import titolistato

# Un gruppo per riga "@chiave|titolo", poi "simbolo|nome|altre parole per trovarlo". I nomi in italiano li traduce la pagina.
# I simboli senza dati si saltano: cosi' un future nuovo compare da solo quando Yahoo comincia a fornirlo (TUG=F, tungsteno).
_T = """
@indici|Borse principali
FTSEMIB.MI|FTSE MIB|italia milano piazza affari italy italie italien
^STOXX50E|Euro Stoxx 50|europa europe
^GDAXI|DAX|germania francoforte germany alemania allemagne deutschland
^FCHI|CAC 40|francia parigi france frankreich
^IBEX|IBEX 35|spagna madrid spain espana espagne spanien
^FTSE|FTSE 100|regno unito londra uk london
^SSMI|SMI|svizzera zurigo switzerland suiza suisse schweiz
^GSPC|S&P 500|sp500 usa america stati uniti
^IXIC|Nasdaq|usa america tecnologia
^DJI|Dow Jones|usa america industriale
^RUT|Russell 2000|usa piccole aziende small cap
^VIX|VIX (paura)|volatilita volatility
^N225|Nikkei 225|giappone tokyo japan japon
^HSI|Hang Seng|hong kong cina
000001.SS|Shanghai|cina china chine
^KS11|KOSPI|corea seul korea
^BSESN|Sensex|india bombay
^BVSP|Bovespa|brasile brazil brasil
@metalli|Metalli
GC=F|Oro|
SI=F|Argento|
PL=F|Platino|
PA=F|Palladio|
HG=F|Rame|
ALI=F|Alluminio|aluminum
ZNC=F|Zinco|
NICK.L|Nichel (ETC)|nickel niquel
TINM.L|Stagno (ETC)|tin estano etain zinn
LEED.L|Piombo (ETC)|lead plomo plomb blei
TUG=F|Tungsteno|wolframio wolfram
TIO=F|Minerale di ferro|ferro iron hierro fer eisen
HRC=F|Acciaio in rotoli|steel acero acier stahl
@energia|Energia
BZ=F|Petrolio Brent|oil greggio crude
CL=F|Petrolio WTI|oil greggio crude
NG=F|Gas naturale USA|metano
TTF=F|Gas naturale Europa|metano ttf
RB=F|Benzina|carburante
HO=F|Gasolio da riscaldamento|diesel
U-UN.TO|Uranio (fondo Sprott)|uranium nucleare
CO2.L|Quote di CO2 europee (ETC)|emissioni carbonio ets carbon anidride
@agricoli|Prodotti agricoli
ZW=F|Grano|frumento cereali
KE=F|Grano duro invernale|frumento cereali
ZC=F|Mais|granturco cereali
ZO=F|Avena|cereali
ZR=F|Riso|cereali
ZS=F|Soia|
ZL=F|Olio di soia|
ZM=F|Farina di soia|mangimi
KC=F|Caffè|
CC=F|Cacao|cioccolato
SB=F|Zucchero|
CT=F|Cotone|tessile
OJ=F|Succo d'arancia|arance agrumi
LBR=F|Legname|legno wood
LE=F|Bovini da macello|carne manzo bestiame beef
GF=F|Vitelli da ingrasso|carne bovini bestiame
HE=F|Suini|carne maiale pork
DC=F|Latte|latticini
CB=F|Burro|latticini
@valute|Valute
EURUSD=X|EUR/USD|euro dollaro cambio dollar
EURGBP=X|EUR/GBP|euro sterlina cambio pound
EURCHF=X|EUR/CHF|euro franco svizzero cambio
EURJPY=X|EUR/JPY|euro yen cambio
GBPUSD=X|GBP/USD|sterlina dollaro cambio pound
JPY=X|USD/JPY|dollaro yen cambio
CNY=X|USD/CNY|dollaro yuan renminbi cambio
DX-Y.NYB|Indice del dollaro|dxy
@cripto|Criptovalute
BTC-USD|Bitcoin|btc cripto crypto
ETH-USD|Ethereum|eth ether cripto crypto
BNB-USD|BNB|binance cripto crypto
SOL-USD|Solana|sol cripto crypto
XRP-USD|XRP|ripple cripto crypto
ADA-USD|Cardano|ada cripto crypto
DOGE-USD|Dogecoin|doge cripto crypto
TRX-USD|TRON|trx cripto crypto
LINK-USD|Chainlink|link cripto crypto
AVAX-USD|Avalanche|avax cripto crypto
DOT-USD|Polkadot|dot cripto crypto
LTC-USD|Litecoin|ltc cripto crypto
BCH-USD|Bitcoin Cash|bch cripto crypto
XLM-USD|Stellar|xlm cripto crypto
XMR-USD|Monero|xmr cripto crypto
HBAR-USD|Hedera|hbar cripto crypto
UNI7083-USD|Uniswap|uni cripto crypto
ATOM-USD|Cosmos|atom cripto crypto
ETC-USD|Ethereum Classic|etc cripto crypto
@tassi|Titoli di Stato USA: rendimenti
^IRX|USA 3 mesi|treasury bond tassi obbligazioni
^FVX|USA 5 anni|treasury bond tassi obbligazioni
^TNX|USA 10 anni|treasury bond tassi obbligazioni
^TYX|USA 30 anni|treasury bond tassi obbligazioni
@futures|Futures sugli indici e sui tassi
ES=F|S&P 500|sp500
NQ=F|Nasdaq 100|
YM=F|Dow Jones|
RTY=F|Russell 2000|
NKD=F|Nikkei 225|
ZT=F|Treasury 2 anni|bond obbligazioni
ZF=F|Treasury 5 anni|bond obbligazioni
ZN=F|Treasury 10 anni|bond obbligazioni
ZB=F|Treasury 30 anni|bond obbligazioni
@etf|ETF: mondo, obbligazioni e immobili
SWDA.MI|Azioni di tutto il mondo sviluppato|msci world ishares swda iwda
VWCE.MI|Azioni di tutto il mondo|all world vanguard vwce
CSSPX.MI|Azioni USA, S&P 500|sp500 ishares
CSNDX.MI|Azioni USA, Nasdaq 100|ishares
MEUD.MI|Azioni europee|stoxx 600 amundi
EIMI.MI|Azioni dei Paesi emergenti|msci emerging markets ishares
SGLD.MI|Oro fisico (ETC)|gold invesco
IPRP.MI|Immobiliare europeo|real estate reit
AGGH.MI|Obbligazioni di tutto il mondo|bond aggregate
SEGA.MI|Titoli di Stato dell'area euro|bond obbligazioni btp bund govt
IEAC.MI|Obbligazioni di aziende europee|bond corporate
IHYG.MI|Obbligazioni ad alto rendimento|bond high yield
ITPS.MI|Obbligazioni legate all'inflazione USA|bond tips
XEON.MI|Mercato monetario in euro|liquidita estr overnight
@etftemi|ETF per tema
SMH.MI|Semiconduttori|semiconductor chip vaneck
AIAI.MI|Intelligenza artificiale|ai artificial intelligence
RBOT.MI|Robotica e automazione|robot automation
LOCK.MI|Sicurezza informatica|cyber digital security
DFNS.MI|Difesa|defense vaneck
NUCL.MI|Energia nucleare|uranio uranium nuclear vaneck
INRG.MI|Energie rinnovabili|clean energy ishares
IH2O.MI|Acqua|water
REMX|Terre rare e metalli strategici|rare earth litio cobalto
LIT|Litio e batterie|lithium battery
COPX|Miniere di rame|copper
@indicieu|Altre borse europee
^STOXX|STOXX Europe 600|europa
^AEX|AEX|olanda amsterdam paesi bassi netherlands
^BFX|BEL 20|belgio bruxelles belgium
PSI20.LS|PSI|portogallo lisbona portugal
^ATX|ATX|austria vienna wien
^OMX|OMX Stockholm 30|svezia sweden
^OMXC25|OMX Copenhagen 25|danimarca denmark
^OMXH25|OMX Helsinki 25|finlandia finland
OBX.OL|OBX Oslo|norvegia norway
^ISEQ|ISEQ|irlanda dublino ireland
GD.AT|Athex|grecia atene greece
XU100.IS|BIST 100|turchia istanbul turkey
@indicimondo|Altre borse nel mondo
^NDX|Nasdaq 100|usa america
^SOX|PHLX Semiconductor|usa semiconduttori chip sox
^GSPTSE|S&P/TSX|canada toronto
^MXX|IPC Mexico|messico mexico
^AXJO|S&P/ASX 200|australia sydney
^NZ50|NZX 50|nuova zelanda new zealand
^TWII|TAIEX|taiwan
399001.SZ|Shenzhen|cina china
^NSEI|Nifty 50|india
^STI|STI|singapore
^JKSE|IDX Composite|indonesia
^KLSE|KLCI|malesia malaysia
^TA125.TA|TA-125|israele tel aviv israel
@volatilita|Indici della paura
^VXN|Volatilità del Nasdaq|vxn volatility
^OVX|Volatilità del petrolio|ovx volatility oil
^GVZ|Volatilità dell'oro|gvz volatility gold
^SKEW|SKEW|rischio risk
@euro|Euro contro altre valute
EURAUD=X|EUR/AUD|australia dollaro australiano
EURNZD=X|EUR/NZD|nuova zelanda
EURCAD=X|EUR/CAD|canada dollaro canadese
EURSEK=X|EUR/SEK|corona svedese svezia
EURNOK=X|EUR/NOK|corona norvegese norvegia
EURDKK=X|EUR/DKK|corona danese danimarca
EURPLN=X|EUR/PLN|zloty polonia
EURCZK=X|EUR/CZK|corona ceca cechia
EURHUF=X|EUR/HUF|fiorino ungheria
EURRON=X|EUR/RON|leu romania
EURTRY=X|EUR/TRY|lira turca turchia
EURCNY=X|EUR/CNY|yuan renminbi cina
EURINR=X|EUR/INR|rupia india
EURBRL=X|EUR/BRL|real brasile
EURMXN=X|EUR/MXN|peso messico
EURZAR=X|EUR/ZAR|rand sudafrica
EURKRW=X|EUR/KRW|won corea
EURSGD=X|EUR/SGD|singapore
EURHKD=X|EUR/HKD|hong kong
EURILS=X|EUR/ILS|shekel israele
@dollaro|Dollaro contro altre valute
CHF=X|USD/CHF|franco svizzero svizzera
CAD=X|USD/CAD|canada dollaro canadese
AUDUSD=X|AUD/USD|australia dollaro australiano
NZDUSD=X|NZD/USD|nuova zelanda
INR=X|USD/INR|rupia india
KRW=X|USD/KRW|won corea
TRY=X|USD/TRY|lira turca turchia
BRL=X|USD/BRL|real brasile
MXN=X|USD/MXN|peso messico
RUB=X|USD/RUB|rublo russia
"""
GRUPPI, TITOLI, PAROLE = {}, {}, {}
for _l in _T.strip().splitlines():
    _r = _l.split("|")
    if _l[0] == "@":
        _g = _r[0][1:]
        GRUPPI[_g], TITOLI[_g] = [], _r[1]
    else:
        GRUPPI[_g].append((_r[0], _r[1]))
        PAROLE[_r[0]] = _r[2]

# I rendimenti dei titoli di Stato arrivano da OCSE e Riksbank, non da Yahoo.
_ordine = list(GRUPPI)
_ordine.insert(_ordine.index("tassi"), "stati")
TITOLI["stati"] = "Titoli di Stato nel mondo: rendimento a 10 anni"
GRUPPI["stati"] = [(s, n) for s, n, _ in titolistato.voci()]
PAROLE.update({s: p for s, _, p in titolistato.voci()})
# Le monete del mondo si calcolano rispetto alla moneta di base scelta nella pagina.
_ordine.insert(_ordine.index("valute") + 1, "monete")
TITOLI["monete"] = "Monete del mondo"
GRUPPI["monete"] = [(s, n) for s, n, _ in monete.voci()]
PAROLE.update({s: p for s, _, p in monete.voci()})
GRUPPI = {g: GRUPPI[g] for g in _ordine}


def catalogo():
    """Per la pagina: gruppi con i loro strumenti, senza quotazioni."""
    return [{"g": g, "titolo": TITOLI[g], "voci": [{"s": s, "nome": n, "parole": PAROLE[s]} for s, n in v]} for g, v in GRUPPI.items()]


LISTE = {"rialzi": "day_gainers", "ribassi": "day_losers", "scambi": "most_actives"}


def estrai(df, gruppo):
    """Da yf.download a [{s, nome, d, c}], saltando i simboli senza dati."""
    out = []
    for s, nome in (GRUPPI[gruppo] if isinstance(gruppo, str) else gruppo):
        try:
            c = df["Close"][s].dropna()
        except KeyError:
            continue
        if len(c) >= 2:
            out.append({"s": s, "nome": nome, "d": [str(x)[:10] for x in c.index], "c": [float(f"{x:.6g}") if x < 100 else round(float(x), 3) for x in c]})
    return out

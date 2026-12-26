# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Nomi italiani e sinonimi per settori e industrie di Yahoo Finance, piu' alcuni temi."""
import re
import unicodedata
from itertools import zip_longest

import temi

SETTORI = {
    "Basic Materials": ("Materiali di base", "materie prime chimica metalli miniere"),
    "Communication Services": ("Comunicazione e media", "telecomunicazioni media internet"),
    "Consumer Cyclical": ("Beni di consumo ciclici", "consumi auto moda viaggi lusso"),
    "Consumer Defensive": ("Beni di prima necessità", "consumi alimentari difensivi"),
    "Energy": ("Energia (petrolio, gas, uranio)", "energia petrolio gas energetico"),
    "Financial Services": ("Servizi finanziari", "finanza banche assicurazioni"),
    "Healthcare": ("Sanità e farmaceutica", "salute medicina farmaci sanitario"),
    "Industrials": ("Industria", "industriali manifattura ingegneria trasporti"),
    "Real Estate": ("Immobiliare", "case immobili reit"),
    "Technology": ("Tecnologia", "informatica tech hardware software"),
    "Utilities": ("Servizi pubblici (elettricità, gas, acqua)", "utility utilities energia elettrica acqua gas"),
}

INDUSTRIE = {
    "Other Industrial Metals & Mining": ("Metalli industriali e miniere", "litio nichel terre rare minerario"),
    "Agricultural Inputs": ("Prodotti per l'agricoltura", "fertilizzanti sementi agricoltura"),
    "Chemicals": ("Chimica di base", "prodotti chimici"),
    "Silver": ("Argento", "metalli preziosi miniere"),
    "Lumber & Wood Production": ("Legname", "legno"),
    "Gold": ("Oro", "metalli preziosi miniere"),
    "Building Materials": ("Materiali da costruzione", "cemento edilizia"),
    "Copper": ("Rame", "metalli miniere"),
    "Aluminum": ("Alluminio", "metalli"),
    "Steel": ("Acciaio", "siderurgia metalli"),
    "Specialty Chemicals": ("Chimica specializzata", "prodotti chimici vernici gas industriali"),
    "Paper & Paper Products": ("Carta", "cellulosa"),
    "Other Precious Metals & Mining": ("Altri metalli preziosi", "platino palladio miniere"),
    "Coking Coal": ("Carbone da coke", ""),
    "Entertainment": ("Intrattenimento", "cinema streaming musica film"),
    "Telecom Services": ("Telecomunicazioni", "telefonia operatori telefonici"),
    "Publishing": ("Editoria", "giornali libri"),
    "Internet Content & Information": ("Contenuti e servizi internet", "social network motori di ricerca web"),
    "Electronic Gaming & Multimedia": ("Videogiochi", "gaming"),
    "Advertising Agencies": ("Pubblicità", "marketing"),
    "Broadcasting": ("Radio e televisione", "tv"),
    "Apparel Manufacturing": ("Abbigliamento (produzione)", "moda vestiti"),
    "Apparel Retail": ("Abbigliamento (negozi)", "moda vestiti"),
    "Footwear & Accessories": ("Calzature e accessori", "scarpe moda"),
    "Packaging & Containers": ("Imballaggi", "packaging"),
    "Luxury Goods": ("Lusso", "moda gioielli orologi"),
    "Textile Manufacturing": ("Tessile", "tessuti"),
    "Auto & Truck Dealerships": ("Concessionari auto", "automobili"),
    "Travel Services": ("Viaggi e turismo", "crociere agenzie"),
    "Auto Manufacturers": ("Case automobilistiche", "auto automobili automotive veicoli"),
    "Internet Retail": ("Commercio elettronico", "ecommerce online"),
    "Residential Construction": ("Costruzione di abitazioni", "edilizia case"),
    "Auto Parts": ("Componenti auto", "automobili automotive pneumatici freni"),
    "Resorts & Casinos": ("Resort e casinò", "turismo"),
    "Restaurants": ("Ristorazione", "ristoranti fast food"),
    "Home Improvement Retail": ("Bricolage e casa", "fai da te"),
    "Furnishings, Fixtures & Appliances": ("Arredamento ed elettrodomestici", "mobili"),
    "Personal Services": ("Servizi alla persona", ""),
    "Recreational Vehicles": ("Veicoli ricreativi", "moto camper barche nautica yacht"),
    "Lodging": ("Alberghi", "hotel turismo"),
    "Gambling": ("Scommesse e giochi", "betting lotterie"),
    "Leisure": ("Tempo libero", "sport giocattoli"),
    "Department Stores": ("Grandi magazzini", ""),
    "Specialty Retail": ("Negozi specializzati", "commercio"),
    "Discount Stores": ("Discount e ipermercati", "supermercati commercio"),
    "Confectioners": ("Dolciumi", "cioccolato"),
    "Beverages—Non-Alcoholic": ("Bevande analcoliche", "bibite caffe acqua"),
    "Packaged Foods": ("Alimentari confezionati", "cibo alimentare"),
    "Food Distribution": ("Distribuzione alimentare", "cibo"),
    "Farm Products": ("Prodotti agricoli", "agricoltura carne"),
    "Tobacco": ("Tabacco", "sigarette"),
    "Beverages—Wineries & Distilleries": ("Vini e liquori", "alcolici bevande"),
    "Grocery Stores": ("Supermercati", "alimentari spesa"),
    "Beverages—Brewers": ("Birra", "alcolici bevande"),
    "Household & Personal Products": ("Prodotti per casa e persona", "cosmetica igiene bellezza"),
    "Education & Training Services": ("Istruzione e formazione", "scuole universita"),
    "Oil & Gas Midstream": ("Trasporto di petrolio e gas", "gasdotti oleodotti energia"),
    "Uranium": ("Uranio", "nucleare energia miniere"),
    "Oil & Gas Integrated": ("Petrolio e gas integrati", "energia petrolifere"),
    "Oil & Gas Equipment & Services": ("Servizi per petrolio e gas", "energia petrolifere"),
    "Oil & Gas Drilling": ("Trivellazione", "petrolio gas energia"),
    "Thermal Coal": ("Carbone", "energia"),
    "Oil & Gas Refining & Marketing": ("Raffinazione e carburanti", "petrolio energia"),
    "Oil & Gas E&P": ("Estrazione di petrolio e gas", "esplorazione energia"),
    "Capital Markets": ("Mercati dei capitali", "banche d'affari investimento finanza broker"),
    "Mortgage Finance": ("Mutui", "finanza"),
    "Credit Services": ("Credito e pagamenti", "carte finanza"),
    "Asset Management": ("Gestione del risparmio", "fondi finanza investimenti"),
    "Financial Data & Stock Exchanges": ("Borse e dati finanziari", "rating finanza"),
    "Banks—Regional": ("Banche regionali e nazionali", "banca credito finanza"),
    "Financial Conglomerates": ("Conglomerati finanziari", "finanza"),
    "Insurance—Reinsurance": ("Riassicurazione", "assicurazioni"),
    "Insurance—Diversified": ("Assicurazioni diversificate", "assicurazione"),
    "Insurance—Specialty": ("Assicurazioni specializzate", "assicurazione"),
    "Insurance—Property & Casualty": ("Assicurazioni danni", "assicurazione"),
    "Insurance—Life": ("Assicurazioni vita", "assicurazione"),
    "Banks—Diversified": ("Grandi banche internazionali", "banca credito finanza"),
    "Shell Companies": ("Società veicolo (SPAC)", ""),
    "Insurance Brokers": ("Broker assicurativi", "assicurazioni"),
    "Drug Manufacturers—General": ("Grandi case farmaceutiche", "farmaci medicine pharma"),
    "Medical Distribution": ("Distribuzione medicale", "farmaci"),
    "Biotechnology": ("Biotecnologie", "biotech farmaci"),
    "Medical Devices": ("Dispositivi medici", "medicale"),
    "Medical Care Facilities": ("Ospedali e cliniche", "sanita"),
    "Drug Manufacturers—Specialty & Generic": ("Farmaci specializzati e generici", "farmaceutica medicine pharma"),
    "Medical Instruments & Supplies": ("Strumenti e forniture mediche", "medicale"),
    "Pharmaceutical Retailers": ("Farmacie", "farmaci"),
    "Healthcare Plans": ("Assicurazioni sanitarie", "sanita"),
    "Health Information Services": ("Informatica sanitaria", "sanita"),
    "Diagnostics & Research": ("Diagnostica e ricerca", "laboratori analisi medicale"),
    "Engineering & Construction": ("Ingegneria e costruzioni", "edilizia infrastrutture"),
    "Business Equipment & Supplies": ("Forniture per ufficio", ""),
    "Waste Management": ("Gestione dei rifiuti", "ambiente riciclo"),
    "Farm & Heavy Construction Machinery": ("Macchine agricole e da cantiere", "camion trattori macchinari"),
    "Electrical Equipment & Parts": ("Apparecchiature elettriche", "cavi batterie elettrico"),
    "Metal Fabrication": ("Lavorazione dei metalli", "metallurgia"),
    "Rental & Leasing Services": ("Noleggio e leasing", ""),
    "Airlines": ("Compagnie aeree", "aerei voli viaggi"),
    "Staffing & Employment Services": ("Lavoro e personale", "risorse umane agenzie"),
    "Security & Protection Services": ("Sicurezza e protezione", "vigilanza"),
    "Integrated Freight & Logistics": ("Logistica e spedizioni", "corrieri trasporti"),
    "Trucking": ("Autotrasporto", "camion trasporti"),
    "Airports & Air Services": ("Aeroporti", "voli trasporti"),
    "Specialty Business Services": ("Servizi alle imprese", ""),
    "Conglomerates": ("Conglomerati", "holding"),
    "Industrial Distribution": ("Distribuzione industriale", ""),
    "Tools & Accessories": ("Utensili", "attrezzi"),
    "Railroads": ("Ferrovie", "treni trasporti"),
    "Infrastructure Operations": ("Gestione di infrastrutture", "autostrade"),
    "Pollution & Treatment Controls": ("Controllo dell'inquinamento", "ambiente depurazione filtri"),
    "Marine Shipping": ("Trasporto marittimo", "navi porti"),
    "Consulting Services": ("Consulenza", ""),
    "Specialty Industrial Machinery": ("Macchinari industriali", "automazione robotica turbine macchine"),
    "Building Products & Equipment": ("Prodotti per l'edilizia", "climatizzazione costruzioni"),
    "Aerospace & Defense": ("Aerospazio e difesa", "armi aerei militare spazio"),
    "REIT—Diversified": ("Fondi immobiliari diversificati", "reit immobili"),
    "Real Estate—Development": ("Sviluppo immobiliare", "costruzioni immobili"),
    "Real Estate—Diversified": ("Immobiliare diversificato", "immobili"),
    "REIT—Specialty": ("Fondi immobiliari specializzati", "reit torri data center immobili"),
    "REIT—Office": ("Fondi immobiliari: uffici", "reit immobili"),
    "REIT—Hotel & Motel": ("Fondi immobiliari: alberghi", "reit immobili hotel"),
    "Real Estate Services": ("Servizi immobiliari", "agenzie immobili"),
    "REIT—Mortgage": ("Fondi immobiliari: mutui", "reit"),
    "REIT—Industrial": ("Fondi immobiliari: logistica", "reit magazzini immobili"),
    "REIT—Healthcare Facilities": ("Fondi immobiliari: sanità", "reit immobili"),
    "REIT—Retail": ("Fondi immobiliari: centri commerciali", "reit immobili negozi"),
    "REIT—Residential": ("Fondi immobiliari: residenziale", "reit immobili case"),
    "Semiconductor Equipment & Materials": ("Macchinari per semiconduttori", "chip litografia microchip"),
    "Software—Application": ("Software applicativo", "programmi informatica"),
    "Consumer Electronics": ("Elettronica di consumo", "smartphone telefoni tv"),
    "Electronic Components": ("Componenti elettronici", "elettronica"),
    "Scientific & Technical Instruments": ("Strumenti scientifici e tecnici", "misura laser rivelatori sensori"),
    "Information Technology Services": ("Servizi informatici", "consulenza it"),
    "Computer Hardware": ("Hardware per computer", "server archiviazione pc"),
    "Software—Infrastructure": ("Software per infrastrutture", "cloud informatica sicurezza informatica"),
    "Solar": ("Fotovoltaico", "energia solare pannelli rinnovabili"),
    "Semiconductors": ("Semiconduttori", "chip microchip processori"),
    "Communication Equipment": ("Apparati di comunicazione", "reti telecomunicazioni"),
    "Electronics & Computer Distribution": ("Distribuzione di elettronica", ""),
    "Utilities—Regulated Gas": ("Distribuzione del gas", "utility energia"),
    "Utilities—Regulated Electric": ("Energia elettrica (reti e fornitura)", "utility elettricita elettriche nucleare"),
    "Utilities—Diversified": ("Multiutility", "utility energia elettrica gas acqua"),
    "Utilities—Renewable": ("Energie rinnovabili", "utility eolico solare idroelettrico energia verde"),
    "Utilities—Regulated Water": ("Acqua (servizi idrici)", "utility"),
    "Utilities—Independent Power Producers": ("Produttori di energia indipendenti", "utility elettricita nucleare"),
}

# Parole comuni -> inglese, per trovare aziende che le hanno nel nome.
GLOSSARIO = dict(x.split("=") for x in """fotonic=photonics photoni=photonics quantisti=quantum cuantic=quantum quantique=quantum quanten=quantum nuclear=nuclear nuclea=nuclear
robotic=robotics idrogen=hydrogen hidrogen=hydrogen hydrogen=hydrogen wasserstoff=hydrogen litio=lithium batteri=battery bateria=battery sola=solar eolic=wind vento=wind acqua=water agua=water
eau=water wasser=water acciaio=steel acero=steel acier=steel stahl=steel rame=copper cobre=copper cuivre=copper kupfer=copper argento=silver plata=silver uranio=uranium terre=rare+earth
farmac=pharma pharma=pharma biotec=biotech genetic=genetics medic=medical ospedal=hospital assicur=insurance segur=insurance versicher=insurance banc=bank banqu=bank bank=bank
semicondut=semiconductor semiconduct=semiconductor halbleiter=semiconductor chip=semiconductor sensor=sensor laser=laser ottic=optical optic=optical optisch=optical satellit=satellite
spazi=space espaci=space espace=space raumfahrt=space difes=defense defens=defense dron=drone aere=airlines aeroport=airport ferrov=railway treni=railway navi=shipping logistic=logistics auto=automotive
moda=fashion luss=luxury lujo=luxury luxe=luxury vino=wine vin=wine wein=wine birra=beer cerveza=beer caffe=coffee cafe=coffee cibo=food aliment=food giochi=games videogioc=gaming
turism=travel viagg=travel hotel=hotel casin=casino immobil=real+estate cement=cement carta=paper legno=timber chimic=chemical plastic=plastics vetro=glass gomm=rubber pneumatic=tire
tess=textile elettric=electric electric=electric elettronic=electronics energi=energy petroli=petroleum gas=gas carbon=coal ener=energy software=software cyber=cyber crittograf=cryptography
cloud=cloud telecom=telecom superconduttor=superconductor vuoto=vacuum criogen=cryogenic ciclotron=cyclotron radiaz=radiation isotop=isotope nano=nano grafen=graphene ceramic=ceramics titanio=titanium tungsten=tungsten wolfram=tungsten antimoni=antimony stagno=tin estano=tin piombo=lead plomo=lead nichel=nickel niquel=nickel cobalt=cobalt zinc=zinc platin=platinum palladi=palladium allumini=aluminum alumini=aluminum
hierro=iron trigo=wheat weizen=wheat zuccher=sugar azucar=sugar cotone=cotton algodon=cotton cacao=cocoa burro=butter benzin=gasoline metano=natural+gas mundo=world monde=world obbligazion=bond obligacion=bond anleihe=bond emergent=emerging dollar=dollar sterlin=pound""".split())


# Parole corte: solo se scritte per intero ("oro" non deve scattare con "orologi", ne' "riso" con "risonanza").
ESATTE = {"oro": "gold", "or": "gold", "grano": "wheat", "mais": "corn", "maiz": "corn", "soia": "soybean", "soja": "soybean", "riso": "rice",
          "ferro": "iron", "latte": "milk", "mondo": "world", "azioni": "equity", "acciones": "equity", "aktien": "equity"}


def in_inglese(q):
    """'laser medicali' -> 'laser medical'; None se nessuna parola e' nel glossario."""
    out, trovata = [], False
    for p in _norm(q).split():
        r = ESATTE.get(p) or next((GLOSSARIO[p[:n]] for n in range(len(p), 2, -1) if p[:n] in GLOSSARIO), None)
        trovata |= bool(r)
        if r or p not in _VUOTE:
            out.append((r or p).replace("+", " "))
    return " ".join(out) if trovata else None


def chiave(nome):
    return re.sub(r"\s*[—–-]\s*", "-", nome or "").strip().lower()


def tabella():
    """{chiave: [it, en, es, fr, de]} per la pagina."""
    import nomi
    out = {chiave(k): [v[0], k.replace("\u2014", ": "), *nomi.ALTRI[k]] for d in (SETTORI, INDUSTRIE) for k, v in d.items()}
    out.update({"t:" + k: v["nomi"] for k, v in temi.TEMI.items()})
    return out


def _norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


_VUOTE = {"di", "e", "del", "dei", "delle", "della", "per", "da", "il", "la", "le", "gli", "i", "settore", "azienda", "aziende",
          "energia"}


def cerca_aree(q):
    """Settori, industrie e temi che corrispondono al testo, i migliori per primi."""
    parole = _norm(q).split()
    utili = [p for p in parole if p not in _VUOTE] or [p for p in parole if p == "energia"]
    if not utili or max(map(len, utili)) < 2:
        return []
    trovate = _cerca(utili)
    if not trovate and len(utili) > 1:  # nessuna area con tutte le parole: si uniscono quelle di ciascuna
        liste = [_cerca([p])[:7] for p in utili if len(p) > 3]
        trovate = list({x["id"]: x for l in zip_longest(*liste) for x in l if x}.values())
    # Stesso nome come tema e come industria di Yahoo: nella ricerca resta l'industria, che e' un elenco completo.
    industrie = {INDUSTRIE[x["nome"]][0].lower() for x in trovate if x["tipo"] == "industria"}
    trovate = [x for x in trovate if x["tipo"] != "tema" or temi.TEMI[x["id"][2:]]["nomi"][0].lower() not in industrie]
    return trovate[:18]


def tutte():
    """Temi e settori da sfogliare quando la ricerca e' vuota."""
    ordine = list(temi.GRUPPI.values())
    t = sorted(temi.TEMI, key=lambda k: ordine.index(temi.TEMI[k]["gruppo"]))
    return [{"id": "t:" + k, "nome": "t:" + k, "tipo": "tema", "gruppo": temi.TEMI[k]["gruppo"]} for k in t] + \
           [{"id": "s:" + k, "nome": k, "tipo": "settore", "gruppo": "Settori"} for k in SETTORI]


def _cerca(utili):
    def voto(etichetta, sinonimi, altri):
        e, s, i = _norm(etichetta).split(), _norm(sinonimi).split(), _norm(" ".join(altri)).split()
        tot = 0
        for p in utili:
            if len(p) < 3 and p not in e + s + i:
                return 0
            # radice: "banche" trova "banca", "farmaci" trova "farmaceutica"
            rad = p[:-1] if len(p) >= 5 else p
            if any(w.startswith(rad) for w in e):
                tot += 3
            elif any(w.startswith(rad) for w in s):
                tot += 2
            elif len(p) >= 4 and any(w.startswith(rad) or (len(p) >= 6 and rad in w) for w in i):
                tot += 2
            else:
                return 0
        if any(_norm(n).split() == utili for n in (etichetta, *altri)):  # nome esatto: primo in elenco
            tot += 5
        return tot + (1 if _norm(etichetta).startswith(utili[0][:-1] or utili[0]) else 0)

    import nomi
    out = []
    for k, x in temi.TEMI.items():
        v = voto(x["nomi"][0], x["parole"], x["nomi"][1:])
        if v:
            out.append((v + 0.5, {"id": "t:" + k, "nome": "t:" + k, "tipo": "tema"}))
    for tipo, pref, diz in (("industria", "i:", INDUSTRIE), ("settore", "s:", SETTORI)):
        for k, (it, sin) in diz.items():
            v = voto(it, sin, [k, *nomi.ALTRI[k]])
            if v:
                out.append((v + (0.2 if tipo == "settore" else 0), {"id": pref + k, "nome": k, "tipo": tipo}))
    out.sort(key=lambda x: -x[0])
    return [x[1] for x in out]

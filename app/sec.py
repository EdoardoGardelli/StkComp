# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Esercizi piu' vecchi per le societa' americane, dai bilanci ufficiali depositati alla SEC (EDGAR).

Regola: una voce si accetta solo se, nell'esercizio in comune con Yahoo, il dato SEC coincide
(entro l'1%). Altrimenti resta n.d.: meglio un vuoto di un numero calcolato in un altro modo.
"""
import datetime as dt
from itertools import product

import requests

# La SEC chiede ai programmi di identificarsi.
TESTATE = {"User-Agent": "StkComp/3.0 (uso personale)", "Accept-Encoding": "gzip, deflate"}

DA = ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet", "DepreciationAndAmortization"]
INT = ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"]
UTILE = ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]
RICAVI = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
          "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "RevenuesNetOfInterestExpense"]
LEASE = [[], ["OperatingLeaseLiability"], ["FinanceLeaseLiability"], ["OperatingLeaseLiability", "FinanceLeaseLiability"],
         ["OperatingLeaseLiabilityCurrent", "OperatingLeaseLiabilityNoncurrent"]]
DEBITO = [["LongTermDebtNoncurrent", "LongTermDebtCurrent"], ["LongTermDebtNoncurrent", "DebtCurrent"], ["LongTermDebt"],
          ["LongTermDebtNoncurrent"], ["LongTermDebtNoncurrent", "LongTermDebtCurrent", "CommercialPaper"],
          ["LongTermDebtNoncurrent", "LongTermDebtCurrent", "ShortTermBorrowings"], ["LongTermDebt", "CommercialPaper"],
          ["LongTermDebt", "ShortTermBorrowings"], ["DebtLongtermAndShorttermCombinedAmount"],
          ["LongTermDebtAndCapitalLeaseObligations", "LongTermDebtAndCapitalLeaseObligationsCurrent"]]
CASSA = "CashAndCashEquivalentsAtCarryingValue"

# voce -> formule alternative; ogni formula e' una somma, "-" davanti = sottrai
FORMULE = {
    "ricavi": [[t] for t in RICAVI],
    "lordo": [["GrossProfit"]] + [[r, "-" + c] for r in RICAVI for c in ("CostOfRevenue", "CostOfGoodsAndServicesSold")],
    "ebitda": [[u, "IncomeTaxExpenseBenefit", i, d] for u, i, d in product(UTILE[:2], INT, DA)]
              + [["OperatingIncomeLoss", d] for d in DA],
    "operativo": [["OperatingIncomeLoss"]],
    "utile": [[t] for t in UTILE],
    "eps": [["EarningsPerShareDiluted"], ["EarningsPerShareBasicAndDiluted"]],
    "attivo": [["Assets"]],
    "passivo": [["Liabilities"], ["Assets", "-StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
                ["Assets", "-StockholdersEquity"]],
    "patrimonio": [["StockholdersEquity"]],
    "debito": [d + l for d, l in product(DEBITO, LEASE)],
    "cassa": [["CashCashEquivalentsAndShortTermInvestments"], [CASSA, "ShortTermInvestments"],
              [CASSA, "MarketableSecuritiesCurrent"], [CASSA, "AvailableForSaleSecuritiesDebtSecuritiesCurrent"], [CASSA]],
    "cfo": [["NetCashProvidedByUsedInOperatingActivities"], ["NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]],
    "capex": [["-PaymentsToAcquirePropertyPlantAndEquipment"], ["-PaymentsToAcquireProductiveAssets"]],
    "dividendi": [["-PaymentsOfDividendsCommonStock"], ["-PaymentsOfDividends"]],
}
USATI = {t.lstrip("-") for f in FORMULE.values() for x in f for t in x}


def _get(url):
    r = requests.get(url, headers=TESTATE, timeout=30)
    r.raise_for_status()
    return r.json()


def scarica_elenco():
    return {v["ticker"].upper(): int(v["cik_str"]) for v in _get("https://www.sec.gov/files/company_tickers.json").values()}


def scarica_fatti(cik):
    j = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    g = j.get("facts", {}).get("us-gaap", {})
    return {t: g[t]["units"] for t in USATI if t in g}


def _giorno(s):
    return dt.date.fromisoformat(s[:10])


def _annuali(fatti, tag, unita, fine):
    """{deposito: (data deposito, valore)} per l'esercizio che chiude intorno a `fine`."""
    out = {}
    for r in fatti.get(tag, {}).get(unita, []):
        if not r.get("form", "").startswith(("10-K", "20-F", "40-F")) or abs((_giorno(r["end"]) - fine).days) > 20:
            continue
        if "start" in r and not 340 <= (_giorno(r["end"]) - _giorno(r["start"])).days <= 385:
            continue
        out[r["accn"]] = (r.get("filed", ""), float(r["val"]), r["end"])
    return out


def _coppia(fatti, tag, unita, prima, dopo):
    """Valori dei due esercizi, se possibile dallo stesso deposito (stessi criteri contabili)."""
    a, b = _annuali(fatti, tag, unita, prima), _annuali(fatti, tag, unita, dopo)
    if not a or not b:
        return None
    comuni = [k for k in a if k in b]
    if comuni:
        k = max(comuni, key=lambda k: a[k][0])
        return a[k][1], b[k][1], a[k][2]
    x, y = max(a.values()), max(b.values())
    return x[1], y[1], x[2]


def _vicino(x, y, tol=0.01):
    return y != 0 and abs(x - y) <= tol * abs(y)


def anno_precedente(fatti, valuta, data, noti):
    """(data, {voce: valore}) dell'esercizio prima di `data`; `noti` sono i valori di Yahoo a `data`."""
    dopo = _giorno(data)
    prima = dopo - dt.timedelta(days=365)
    out, fine = {}, None
    for voce, formule in FORMULE.items():
        rif = noti.get(voce)
        if not rif:
            continue
        for f in formule:
            tot_a = tot_b = 0.0
            for t in f:
                c = _coppia(fatti, t.lstrip("-"), valuta + "/shares" if voce == "eps" else valuta, prima, dopo)
                if c is None:
                    break
                s = -1 if t[0] == "-" else 1
                tot_a, tot_b, fine_t = tot_a + s * c[0], tot_b + s * c[1], c[2]
            else:
                if voce == "eps" and tot_b and not _vicino(tot_b, rif, 0.02):
                    # Frazionamento azionario successivo al deposito: si riporta alle azioni di oggi.
                    k = tot_b / rif
                    n = next((n for n in (1.5, *range(2, 101)) if _vicino(k, n, 0.02) or _vicino(k, 1 / n, 0.02)), None)
                    if n is None:
                        continue
                    k = n if k > 1 else 1 / n
                    out[voce] = tot_a / k
                elif _vicino(tot_b, rif, 0.02 if voce == "eps" else 0.01):
                    out[voce] = tot_a
                else:
                    continue
                fine = fine or fine_t
                break
    if "cfo" in out and "capex" in out:
        out["fcf"] = out["cfo"] + out["capex"]
    return (fine, out) if len(out) >= 3 else None


def completa(bil, fatti, valuta, massimo=5):
    """Aggiunge a `bil` gli esercizi mancanti piu' vecchi. Restituisce una copia."""
    date, voci, agg = list(bil["date"]), {k: list(v) for k, v in bil["voci"].items()}, []
    while date and len(date) < massimo:
        r = anno_precedente(fatti, valuta, date[0], {k: v[0] for k, v in voci.items()})
        if not r:
            break
        date.insert(0, r[0])
        agg.append(r[0])
        for k in voci:
            voci[k].insert(0, r[1].get(k))
    return {**bil, "date": date, "voci": voci, "sec": agg}

# Prova dei fondi con dati veri, sull'app gia' aperta. Uso: python fondi_veri.py
import json
import urllib.request as r


def fondo(**d):
    q = r.Request("http://127.0.0.1:8766/api/fondo", json.dumps(d).encode(), {"X-StkComp": "1"})
    try:
        return json.load(r.urlopen(q, timeout=180))
    except r.HTTPError as e:
        return {"errore": e.read().decode()[:300]}


a = fondo(tipo="a", valuta="EUR", voci=[dict(s="NVDA", q=1, d="2024-06-03", p=None), dict(s="ENI.MI", q=10, d="2025-01-04", p=None),
                                        dict(s="RR.L", q=100, d="2025-03-03", p=None), dict(s="BTC-USD", q=0.01, d="2025-03-08", p=None)])
if "errore" in a:
    print("fondo acquisti:", a["errore"])  # Yahoo a volte limita le richieste: non e' un errore dell'app
else:
    x = a["acquisti"]
    print("fondo acquisti: valore", a["v"][-1], "speso", a["k"][-1], "indice", a["c"][-1], a["d"][0], a["d"][-1], [(t["s"], t["valuta"], t["q"], t["valore"], t["costo"]) for t in a["titoli"]])
    print("prezzi di quel giorno:", [(y["chiusura"], y["fattore"]) for y in x])
    # NVIDIA: 1 azione da circa 1.150 dollari il 3 giugno 2024, diventata 10 con il frazionamento del 10 giugno
    assert x[0]["fattore"] == 10 and 1100 < x[0]["chiusura"] < 1200, x[0]
    assert abs(sum(t["valore"] for t in a["titoli"]) - a["v"][-1]) < .02 and a["titoli"][2]["valuta"] == "GBp"
p = fondo(tipo="p", valuta="EUR", voci=[dict(s="ENI.MI", peso=40), dict(s="NVDA", peso=30), dict(s="JPYEUR=X", peso=10), dict(s="GC=F", peso=20)])
print("fondo percentuali:", p.get("errore") or (len(p["d"]), p["d"][0], p["d"][-1], p["c"][-1], [(t["s"], t["ora"]) for t in p["titoli"]]))

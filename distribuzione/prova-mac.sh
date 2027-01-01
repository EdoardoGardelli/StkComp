#!/bin/bash
# Prova su un Mac pulito: installa dal disco, avvia, legge dati veri e una foto, si aggiorna da sola.
set -euo pipefail
cd "$(dirname "$0")/.."
dati="$HOME/Library/Application Support/StkComp"; app=/Applications/StkComp.app; u=http://127.0.0.1:8766
aspetta() { for i in $(seq 90); do curl -fs -m 2 $u/api/ping >/tmp/ping && return 0; sleep 2; done; cat "$dati/registro.txt" || true; echo "StkComp non si avvia"; exit 1; }
chiudi() { pkill -f "$app/Contents/MacOS/StkComp" || true; sleep 3; }
trap 'c=$?; if [ $c != 0 ]; then echo "--- registro"; tail -60 "$dati/registro.txt"; fi; exit $c' EXIT
v=$(mktemp -d); hdiutil attach -nobrowse -readonly -mountpoint "$v" "fuori/$DMG" >/dev/null; ditto "$v/StkComp.app" "$app"; hdiutil detach "$v" >/dev/null
file "$app/Contents/MacOS/StkComp"; du -sh "$app"
open "$app"; aspetta
python - <<'P'
import io, json, os, sys, time, urllib.parse as q, urllib.request as r
sys.path.insert(0, "app")
import versione
U = "http://127.0.0.1:8766/api/"
def g(p, t=180):
    try:
        return json.load(r.urlopen(U + p, timeout=t))
    except r.HTTPError as e:
        return {"errore": e.read().decode()[:200]}
p = g("ping"); assert p["versione"] == versione.VERSIONE, p["versione"]
assert g("aggiornamento")["attivo"]
print("avvio ok", p["versione"])
m = g("monete?b=EUR"); print("monete:", len(m) if isinstance(m, list) else m)
for x in ("strumento?s=ENI.MI", "mercati?g=metalli"):
    d = g(x); print(x, d.get("errore", "ok") if isinstance(d, dict) else f"{len(d)} con dati")
for i in range(60):  # connessioni sicure con i certificati racchiusi nell'app
    o = g("obbligazioni?q=btp")
    if o.get("stato") != "scarico": break
    time.sleep(1)
print("obbligazioni:", o.get("stato"), o.get("n"))
from PIL import Image, ImageDraw, ImageFont
im = Image.new("RGB", (700, 300), "white"); d = ImageDraw.Draw(im); f = ImageFont.load_default(40)
d.text((40, 60), "ENI.MI", "black", f); d.text((40, 160), "NVDA", "black", f)
b = io.BytesIO(); im.save(b, "PNG")
try:
    print("foto:", json.dumps(json.load(r.urlopen(r.Request(U + "foto", b.getvalue(), {"X-StkComp": "1"}), timeout=180)))[:400])
except r.HTTPError as e:
    t = e.read().decode(); print("foto:", t[:300]); assert "non funziona" not in t
P
python distribuzione/fondi_veri.py
sleep 6; screencapture -x fuori/schermata.png || echo "niente schermata"
# Legge il testo della schermata: se la finestra fosse vuota o bloccata non ci sarebbe.
if [ -f fuori/schermata.png ]; then python - <<'P'
import logging
logging.disable(logging.CRITICAL)
from PIL import Image
from rapidocr import RapidOCR
im = Image.open("fuori/schermata.png").convert("RGB"); print("schermata:", im.size)
if max(im.size) > 2000: im = im.resize((im.width // 2, im.height // 2))
import numpy as np
r = RapidOCR()(np.array(im)); print("avviso sulla rete locale:", "SI" if "local network" in " ".join(r.txts or []) else "no"); print("si legge:", " | ".join(r.txts or [])[:1500])
P
fi
osascript -e 'tell application "System Events" to get {name, size} of windows of process "StkComp"' 2>&1 | head -2 || true
echo "--- registro"; tail -30 "$dati/registro.txt" || true
echo x > "$dati/segno.txt"
# Come fa il pulsante: sostituisce l'app con quella del disco, aspetta che si chiuda e la riapre.
pid=$(pgrep -f "$app/Contents/MacOS/StkComp" | head -1)
prima=$(stat -f %i "$app")
python -c "import sys; sys.path.insert(0, 'app'); import aggiorna; assert aggiorna.NOME_FILE == '$DMG', aggiorna.NOME_FILE; aggiorna.sostituisci_mac('fuori/$DMG', '$app', $pid)"
chiudi; aspetta
[ "$prima" != "$(stat -f %i "$app")" ] || { echo "app non sostituita"; exit 1; }
[ ! -e "$app.vecchia" ] && [ ! -e /Applications/.StkComp-nuova.app ] && [ -f "$dati/segno.txt" ]
codesign --verify --deep --strict "$app"
sleep 6; screencapture -x fuori/schermata2.png || true
find "$HOME/Library/WebKit" -maxdepth 2 | head; echo "Aggiornamento ok: riaperta da sola, impostazioni conservate"
chiudi

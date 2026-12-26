# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Avvio come app desktop: una finestra propria, senza browser e senza console."""
import os
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
from casa import CASA  # noqa: E402
REGISTRO = os.path.join(CASA, "registro.txt")
os.makedirs(CASA, exist_ok=True)
if sys.platform == "win32":
    # Python di Anaconda tiene qui SSL e SQLite: senza attivare l'ambiente non li troverebbe.
    for d in (sys.base_prefix, os.path.join(sys.base_prefix, "Library", "bin"), os.path.join(sys.base_prefix, "DLLs")):
        if os.path.isdir(d):
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            os.add_dll_directory(d)
if sys.stderr is None or sys.stdout is None or (sys.platform == "darwin" and getattr(sys, "frozen", False)):  # niente console, si scrive su file
    sys.stdout = sys.stderr = open(REGISTRO, "w", encoding="utf-8", buffering=1)
if sys.platform == "darwin":  # il Python racchiuso nell'app non trova da solo i certificati per le connessioni sicure
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    sys.OpenCV_REPLACE_SYS_PATH_0 = True  # senza, OpenCV racchiuso nell'app per Mac cerca se stesso nella cartella sbagliata

import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
from urllib.request import ProxyHandler, build_opener  # noqa: E402

NOME = "StkComp"
PORTA = 8766  # fissa, cosi' lista e pesi restano salvati tra un avvio e l'altro


def messaggio(testo):
    print(testo)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, testo, NOME, 0x10)
    elif sys.platform == "darwin":
        subprocess.run(["/usr/bin/osascript", "-e", "on run a", "-e", 'display alert (item 1 of a) message (item 2 of a) as critical', "-e", "end run",
                        NOME, testo], check=False)


def gia_aperta():
    try:
        with build_opener(ProxyHandler({})).open(f"http://127.0.0.1:{PORTA}/api/mostra", timeout=1) as r:
            return b"comparatore-titoli" in r.read()
    except Exception:
        return False


def avvia_servizio(app):
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORTA), app.Gestore)
    except OSError:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Gestore)  # porta occupata da altro
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/"


def prima_istanza():
    """Falso se il programma e' gia' stato lanciato (anche se sta ancora mostrando l'avvio)."""
    if sys.platform != "win32":
        return True
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    global _mutex  # va tenuto vivo quanto il programma
    _mutex = k.CreateMutexW(None, False, "StkComp.TitoliAConfronto")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def prepara():
    """Carica le librerie (la parte lenta) e avvia il servizio dati."""
    import app
    return app, avvia_servizio(app)


CARICO = {"it": "Carico i componenti…", "en": "Loading components…", "es": "Cargando componentes…", "fr": "Chargement des composants…",
          "de": "Komponenten werden geladen…"}


def lingua():
    try:
        with open(os.path.join(CASA, "lingua.txt")) as fh:
            return fh.read(2)
    except OSError:
        return "it"


def finestra():
    import webview
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Edo.StkComp")
    with open(os.path.join(QUI, "avvio.html"), encoding="utf-8") as fh:
        w = webview.create_window(NOME, html=fh.read().replace("Carico i componenti…", CARICO.get(lingua(), CARICO["it"])), width=1360, height=880, min_size=(720, 520), text_select=True,
                                  draggable=True, zoomable=True, background_color="#2A1A5E")

    def carica():
        t0 = time.monotonic()
        try:
            app, url = prepara()
        except Exception:
            traceback.print_exc()
            messaggio("Il programma non è partito. I dettagli sono in:\n" + REGISTRO)
            w.destroy()
            return

        def mostra():
            w.restore()
            w.show()
        app.mostra_finestra = mostra
        app.aggiorna.chiudi = w.destroy
        time.sleep(max(0, 2.3 - (time.monotonic() - t0)))  # il tempo di vedere il logo completo
        w.load_url(url + "?avvio")
    webview.start(carica, gui="edgechromium" if sys.platform == "win32" else None, private_mode=False,
                  storage_path=os.path.join(CASA, "finestra"), icon=os.path.join(QUI, "icona.ico") if sys.platform == "win32" else None)


def finestra_edge(url):
    """Riserva: Microsoft Edge in modalita' app (finestra senza barra degli indirizzi)."""
    for base in ("ProgramFiles(x86)", "ProgramFiles"):
        exe = os.path.join(os.environ.get(base, ""), "Microsoft", "Edge", "Application", "msedge.exe")
        if os.path.exists(exe):
            subprocess.run([exe, f"--app={url}", f"--user-data-dir={os.path.join(CASA, 'edge')}", "--no-first-run",
                            "--window-size=1360,880"], check=False)
            return True
    return False


def main():
    if not prima_istanza():
        for _ in range(20):
            if gia_aperta():
                return
            time.sleep(1)
        return
    if gia_aperta():
        return
    try:
        finestra()
    except Exception:
        traceback.print_exc()
        try:
            aperta = finestra_edge(prepara()[1])
        except Exception:
            traceback.print_exc()
            aperta = False
        if not aperta:
            messaggio("Non riesco ad aprire la finestra. I dettagli sono in:\n" + REGISTRO)
    if sys.stdout:
        sys.stdout.flush()
    os._exit(0)  # chiusa la finestra si spegne tutto


if __name__ == "__main__":
    main()

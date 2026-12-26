# StkComp. Copyright (C) 2026 Edoardo Gardelli. SPDX-License-Identifier: GPL-3.0-only
# Ricetta di PyInstaller per StkComp.app. La cartella "build-mac" la prepara mac.sh.
import os
import sys
from PyInstaller.utils.hooks import collect_all, collect_data_files

app = os.path.abspath(os.path.join(SPECPATH, "..", "build-mac"))
sys.path.insert(0, app)
import versione

datas = [(os.path.join(app, f), ".") for f in os.listdir(app) if f.endswith((".html", ".js", ".txt", ".ico")) and f != "requisiti.txt"]
datas += [(os.path.join(app, "trad"), "trad")] + collect_data_files("rapidocr") + collect_data_files("certifi")
binaries, hidden = [], ["webview.platforms.cocoa", "proxy_tools", "pillow_heif", "onnxruntime"]
for p in ("curl_cffi",):
    d, b, h = collect_all(p)
    datas += d
    binaries += b
    hidden += h

a = Analysis([os.path.join(app, "desktop.py")], pathex=[app], datas=datas, binaries=binaries, hiddenimports=hidden,
             excludes=["tkinter", "pytest", "IPython", "matplotlib"])
exe = EXE(PYZ(a.pure), a.scripts, [], exclude_binaries=True, name="StkComp", console=False, upx=False)
col = COLLECT(exe, a.binaries, a.datas, upx=False, name="StkComp")
BUNDLE(col, name="StkComp.app", icon=os.path.join(app, "icona.ico"), bundle_identifier="io.github.edoardogardelli.stkcomp",
       version=versione.VERSIONE, info_plist={
           "CFBundleDisplayName": "StkComp", "LSMinimumSystemVersion": "14.0", "NSHighResolutionCapable": True,
           "LSApplicationCategoryType": "public.app-category.finance", "CFBundleDevelopmentRegion": "it",
           "NSHumanReadableCopyright": "Copyright (C) 2026 Edoardo Gardelli. GNU GPL v3.",
           # La finestra legge le pagine solo da questo computer (127.0.0.1).
           "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True, "NSAllowsArbitraryLoadsInWebContent": True}})

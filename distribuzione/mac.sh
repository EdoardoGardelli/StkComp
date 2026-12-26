#!/bin/bash
# Costruisce StkComp.app e il disco .dmg. Uso: DMG=StkComp-Mac-AppleSilicon.dmg bash distribuzione/mac.sh
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf build-mac fuori/mac; mkdir -p fuori/mac
cp -R app build-mac
python - <<'P'
import os, re
p = "build-mac/versione.py"
t = open(p, encoding="utf-8").read()
t, n = re.subn(r'(?m)^REPO = ""', f'REPO = "{os.environ["GITHUB_REPOSITORY"]}"', t)
assert n == 1
open(p, "w", encoding="utf-8").write(t)
P
python -m PyInstaller --noconfirm --clean --log-level WARN --distpath fuori/mac/uscita --workpath fuori/mac/lavoro distribuzione/StkComp-mac.spec
codesign --verify --deep --strict fuori/mac/uscita/StkComp.app
mkdir fuori/mac/disco
ditto fuori/mac/uscita/StkComp.app fuori/mac/disco/StkComp.app
ln -s /Applications fuori/mac/disco/Applications
for i in 1 2 3; do hdiutil create -volname StkComp -srcfolder fuori/mac/disco -ov -format UDZO "fuori/$DMG" && break; [ $i = 3 ] && exit 1; sleep 5; done
ls -l "fuori/$DMG"; shasum -a 256 "fuori/$DMG"

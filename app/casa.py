# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""La cartella con le impostazioni e i file scaricati, diversa su Windows e su Mac."""
import os
import sys

CASA = os.path.join(os.environ.get("LOCALAPPDATA")
                    or os.path.expanduser("~/Library/Application Support" if sys.platform == "darwin" else "~"), "StkComp")

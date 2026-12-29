"""POST HOC (added after the first output of 2026-12-24_s6c_common_mode.py, labelled as such): the same study on the raw
lag-1 scale r instead of dB of m. Most nobody-home windows have a lag-1 value at or below zero, which the dB of m
transform clips to its floor (-40 dB), so the planned spread reading came out as zero. Everything else is unchanged.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_s6c_common_mode_rscale.py
"""
import importlib.util, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("s6c", HERE / "2026-12-24_s6c_common_mode.py"); S = importlib.util.module_from_spec(_s); sys.modules["s6c"] = S; _s.loader.exec_module(S)
S.mdb = lambda r: float(r)
print("POST HOC: raw lag-1 scale r (not dB of m); the words 'dB' in the lines below read as 'r units'\n")
S.main()

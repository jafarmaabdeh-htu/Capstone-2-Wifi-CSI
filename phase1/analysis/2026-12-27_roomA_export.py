"""ROOM A BLIND EXPORT, one board (27 December 2026; written before any recording of the Room A test).

The frozen export of 26 December (2026-12-26_blind_export.py, imported unchanged and never edited) with two things
replaced, because orange's and white's antennas were found cut before any recording and both boards are off the air:
  - the counting rule: a trial counts when its last take ran at least 119.0 s with YELLOW (TX3) at most 10 % loss
    (one redo; the last take counts, as registered); orange and white are not checked;
  - the exported lines: yellow's CSI packet lines only (no other board's line is written).
Trials BT_01..BT_28; given: main 2 and SW_A. Everything else is the frozen export: random serial numbers from os.urandom
(kept only in the key), times shifted by whole seconds, counters re-based, board clock 0, no label copied.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_roomA_export.py phase1/data/<stamp>_session.json [more sidecars]
"""
import contextlib, importlib.util, io, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
FROZEN = HERE / "2026-12-26_blind_export.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


bx = _load("bx", FROZEN)
TX = "3"                                                      # yellow, on Room A's door
CODES = [f"BT_{n:02d}" for n in range(1, 29)]
GIVEN = ("main 2", "SW_A")
EXPORT_DIR = ROOT / "phase1/export/blind_2026-12-27_roomA"


def counts1(g):
    """the counting rule of the Room A test: full length, yellow at most 10 % loss"""
    dur = g["t_stop"] - g["t_start"]; links = g.get("links") or {}; why = []
    if dur < bx.MIN_DUR: why.append(f"{dur:.1f} s long")
    if TX not in links: why.append("TX3 missing")
    elif float(links[TX].get("loss", 100.0)) > bx.MAX_LOSS: why.append(f"TX3 lost {links[TX]['loss']} %")
    return not why, why


_rebased = bx.rebased


def rebased1(rows, shift):
    """the frozen re-basing on yellow's packet lines only"""
    return _rebased([(t, body) for t, body in rows if body.split(b",", 2)[1:2] == [TX.encode()]], shift)


bx.counts, bx.rebased = counts1, rebased1                      # the two replaced pieces; the frozen file is not changed


def export(side_paths, out_dir=EXPORT_DIR, trial_codes=CODES, given_codes=GIVEN):
    return bx.export(side_paths, out_dir, trial_codes=trial_codes, given_codes=given_codes)


if __name__ == "__main__":
    if len(sys.argv) >= 2: export(sys.argv[1:])
    else: print(__doc__); sys.exit(2)

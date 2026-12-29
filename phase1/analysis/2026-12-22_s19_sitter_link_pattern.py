"""S19 (exploratory, a lead only; nothing registered changes): does the LINK PATTERN tell a sitter from the slow structure
of the 20 December 01:39 empty house? The no-baseline rule on the smooth projection (z > 5 against the window's own 500
block shuffles, S14) found 4-5 of 6 natural sittings but fired in 6 of 40 nobody-home windows of 20 December early (five
in the 01:39 baseline). Here every link's z is kept, not only the best: 70 s windows from 30 s after the start (the
sitting window 30-100 s; nobody-home recordings cut into consecutive 70 s windows from 30 s), four sessions.
Two readings, both written down before looking: (a) any link above 5 (S14); (b) exactly one link above 5 (a person sits
near one door; the 01:39 structure was on several links at once).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s19_sitter_link_pattern.py AMPCACHE_DIR
"""
import importlib.util, json, os, sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, corrections  # noqa: E402
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); sys.modules["mm"] = mm; spec.loader.exec_module(mm)
assert os.environ.get("CSI_PERFIELD") == "1"
CACHE = Path(sys.argv[1]); B3 = mm.cosine_basis(3); L = 70.0
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
OWN = {"Room C": 0, "Room B": 1, "Room A": 2}; NAMES = ("orange", "white", "yellow")


def zlinks(job):
    st, a, b, seed = job; c = ampcache.load(CACHE, st); rng = np.random.default_rng(seed); out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(c, k + 1, a, b)
        if len(t) < 300: out.append(np.nan); continue
        Y = mm.blocks(t, amp, a, b) @ B3
        if len(Y) < 40: out.append(np.nan); continue
        real = mm.lag1_mean(mm.highpass(Y)); sh = np.array([mm.lag1_mean(mm.highpass(Y[rng.permutation(len(Y))])) for _ in range(500)])
        m = np.median(sh); s = 1.4826 * np.median(np.abs(sh - m)); out.append((real - m) / max(s, 1e-9))
    return out


def main():
    jobs, keys = [], []
    st21 = "2026-12-21_223210"; sp = ROOT / f"phase1/data/{st21}_session.json"; side = json.loads(sp.read_text()); rep = corrections.replaced(corrections.load(sp))
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g["id"] in rep: continue
        if g["kind"] == "teach" and g.get("activity") in ("sitting", "lying") and g.get("place") in OWN and g["t_stop"] - g["t_start"] >= 100:
            jobs.append((st21, g["t_start"] + 30, g["t_start"] + 30 + L, len(jobs))); keys.append((g["activity"], g["place"], st21, g["id"]))
    for st in STAMPS:
        s2 = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text())
        for g in s2["segments"]:
            if g.get("deleted") or g.get("t_start") is None: continue
            if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
                for x in np.arange(30, g["t_stop"] - g["t_start"] - L + 1e-9, L):
                    jobs.append((st, g["t_start"] + x, g["t_start"] + x + L, len(jobs))); keys.append(("nobody home", None, st, g["id"]))
    with Pool(8) as pool:
        Z = np.array(pool.map(zlinks, jobs), float)
    print(f"per-link z of the smooth projection against 500 block shuffles, 70 s windows from 30 s ({len(jobs)} windows)\n")
    print("natural sitting and lying, 2026-12-21 (own board in capitals):")
    for (lab, place, st, sid), z in zip(keys, Z):
        if lab == "nobody home": continue
        o = OWN[place]; print(f"  {lab:8s} #{sid:<3d} {place}: " + ", ".join((NAMES[k].upper() if k == o else NAMES[k]) + f" {z[k]:+.1f}" for k in range(3)))
    print("\nnobody-home windows with any link above 5:")
    for (lab, _, st, sid), z, j in zip(keys, Z, jobs):
        if lab == "nobody home" and np.nanmax(z) > 5: print(f"  {st[5:16]} #{sid} {datetime.fromtimestamp(j[1]):%H:%M:%S}: " + ", ".join(f"{NAMES[k]} {z[k]:+.1f}" for k in range(3)))
    def rule(z, which):
        above = np.sum(z > 5)
        return above >= 1 if which == "a" else above == 1
    for which, name in (("a", "(a) any link above 5"), ("b", "(b) exactly one link above 5")):
        sit = [rule(z, which) for (lab, *_), z in zip(keys, Z) if lab == "sitting"]; lie = [rule(z, which) for (lab, *_), z in zip(keys, Z) if lab == "lying"]
        nob = {st: [rule(z, which) for (lab, _, s, _), z in zip(keys, Z) if lab == "nobody home" and s == st] for st in STAMPS}
        own = [int(np.nanargmax(z)) == OWN[place] for (lab, place, *_), z in zip(keys, Z) if lab == "sitting" and rule(z, which)]
        print(f"\n{name}: sitting found {sum(sit)} of {len(sit)} (the top link is the own board in {sum(own)} of {len(own)}); lying {sum(lie)} of {len(lie)}; "
              f"nobody-home windows that fire: " + ", ".join(f"{st[5:16]} {sum(v)} of {len(v)}" for st, v in nob.items()))


if __name__ == "__main__":
    main()

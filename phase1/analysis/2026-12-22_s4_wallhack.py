"""S4 (exploratory; plan committed before any outcome: 9585ec5, docs/results/2026-12-22_external_datasets_plan.md):
our frozen activity rule (J1b-z presence, walking above 0.05) unchanged on the public Wallhack1.8k dataset (Strohmayer
and Kampel, TU Wien; ESP32-S3, an 18 m link in a hallway (LOS) and across five rooms with 25 cm brick walls (NLOS), two
antenna systems; Zenodo 13950918).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s4_wallhack.py <cache folder>
"""
import importlib.util, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import extdata  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = sys.modules["sns"]
WH = ROOT / "data/external/wallhack1.8k/unzipped/wallhack1.8k"
LINKS = [(sc, sy) for sc in ("LOS", "NLOS") for sy in ("BQ", "PIFA")]
PERSON_WIN = {"primary": (10.0, 60.0), "secondary": (60.0, 110.0)}     # the activity rule's window of a 2-minute step, and the next 50 s
NOB_FROM, WIN = sns.DROP_S, 50.0
V1_BASE_END = 330.0                                                      # V1 (secondary): thresholds from 60-330 s of the nobody recording


def files():
    return [(sc, sy, f) for sc, sy in LINKS for f in ["b1"] + [f"w{i}" for i in range(1, 6)] + [f"ww{i}" for i in range(1, 6)]]


def one(args):
    sc, sy, f, cache = args; d = extdata.cached(WH / sc / sy / f"{f}.csv", cache); csi = d["csi"]
    ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0); t, seq, amp = d["t"][ok], d["seq"][ok], sns.perfield(csi[ok])
    wins = []
    if f == "b1":
        a = NOB_FROM
        while a + WIN <= t[-1] + 1e-9: wins.append(("nobody", a, a + WIN)); a += WIN
    else:
        for name, (a, b) in PERSON_WIN.items():
            if b <= t[-1] + 1e-9: wins.append((name, a, b))
    out = []
    for name, A, B in wins:
        i, j = np.searchsorted(t, [A, B]); tw, sw, aw = t[i:j], seq[i:j], amp[i:j]; X = sns.blocks(tw, aw, A, B)
        rng = np.random.default_rng(zlib.crc32(f"{sc}/{sy}/{f}|{A:.3f}|{B:.3f}".encode()))
        zf, zs = sns.zlink_arrays(tw, sw, aw, A, B, rng)
        out.append(dict(sc=sc, sy=sy, f=f, win=name, a=A, b=B, n=int(j - i), fast=sns.fast_stat(aw, sw), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                        zf=zf, zs=zs, loss=float(1 - len(sw) / max(sw[-1] - sw[0] + 1, 1))))
    v1 = []
    if f == "b1":
        a = NOB_FROM
        while a + sns.V1_WIN <= V1_BASE_END + 1e-9:
            i, j = np.searchsorted(t, [a, a + sns.V1_WIN]); X = sns.blocks(t[i:j], amp[i:j], a, a + sns.V1_WIN)
            v1.append((sns.fast_stat(amp[i:j], seq[i:j]), sns.lag1_mean(sns.highpass(X)))); a += sns.V1_STEP
    return dict(key=(sc, sy, f), windows=out, v1=v1, repaired=d["repaired"], damaged=int(d.get("damaged", 0)), packets=int(len(t)), dur=float(t[-1]))


def kn(k, n):
    if n == 0: return "0 of 0"
    lo, hi = hs.clopper_pearson(k, n); return f"{k} of {n} ({100 * k / n:.0f} %, {100 * lo:.0f}-{100 * hi:.0f} %)"


def main():
    cache = Path(sys.argv[1])
    with Pool(8) as pool: res = pool.map(one, [(sc, sy, f, str(cache)) for sc, sy, f in files()])
    W = [w for x in res for w in x["windows"]]
    print("S4, Wallhack1.8k with our frozen activity rule (exploratory; plan 9585ec5)\n")
    print(f"files {len(res)}; packets {sum(x['packets'] for x in res):,}; timestamps repaired {sum(x['repaired'] for x in res)}; damaged rows dropped {sum(x['damaged'] for x in res)} ({', '.join(f"{'/'.join(x['key'])} {x['damaged']}" for x in res if x['damaged'])}); nobody recordings "
          + ", ".join(f"{sc}/{sy} {x['dur']:.0f} s" for x in res for sc, sy, f in [x["key"]] if f == "b1")
          + f"; loss in scored windows median {100 * np.median([w['loss'] for w in W]):.1f} %, largest {100 * max(w['loss'] for w in W):.1f} %")

    def present(w): return (w["zf"] > sns.J1_Z) or (w["zs"] > sns.J1_Z)
    def call(w): return "not present" if not present(w) else ("walking" if w["fast"] > sns.WALK_FAST else "still")
    thr = {}
    for x in res:
        sc, sy, f = x["key"]
        if f == "b1": thr[(sc, sy)] = sns.v1_thresholds([v[0] for v in x["v1"]], [v[1] for v in x["v1"]])
    def v1call(w):
        tf, ts = thr[(w["sc"], w["sy"])]; pres = (w["fast"] > tf) or (w["slow"] > ts); return "not present" if not pres else ("walking" if w["fast"] > sns.WALK_FAST else "still")

    for which in ("primary", "secondary"):
        print(f"\n== Person windows {PERSON_WIN[which][0]:.0f}-{PERSON_WIN[which][1]:.0f} s ({which}); nobody windows: 50 s from 60 s")
        tot = dict(pw=0, pp=0, n=0, nob_ok=0, nob=0)
        for sc, sy in LINKS + [("all", "")]:
            sel = lambda w: (sc == "all" or (w["sc"] == sc and w["sy"] == sy))
            wk = [w for w in W if sel(w) and w["win"] == which and w["f"].startswith("w") and not w["f"].startswith("ww")]
            ww = [w for w in W if sel(w) and w["win"] == which and w["f"].startswith("ww")]; pe = wk + ww
            nb = [w for w in W if sel(w) and w["win"] == "nobody"]
            ok2 = sum(call(w) == "not present" for w in nb) + sum(call(w) == "walking" for w in pe); okp = sum(call(w) == "not present" for w in nb) + sum(call(w) != "not present" for w in pe)
            name = "pooled over the four" if sc == "all" else f"{sc}-{sy}"
            print(f"  {name}: walking called walking {kn(sum(call(w) == 'walking' for w in wk), len(wk))}, present {sum(call(w) != 'not present' for w in wk)}; "
                  f"arm-waving called walking {kn(sum(call(w) == 'walking' for w in ww), len(ww))}, present {sum(call(w) != 'not present' for w in ww)}; "
                  f"nobody called not present {kn(sum(call(w) == 'not present' for w in nb), len(nb))}; two-class accuracy {kn(ok2, len(nb) + len(pe))}; presence accuracy {kn(okp, len(nb) + len(pe))}")
            print(f"      fast statistic median: walking {np.median([w['fast'] for w in wk]):+.3f} (lowest {min(w['fast'] for w in wk):+.3f}), arm-waving {np.median([w['fast'] for w in ww]):+.3f} "
                  f"(lowest {min(w['fast'] for w in ww):+.3f}), nobody {np.median([w['fast'] for w in nb]):+.3f} (highest {max(w['fast'] for w in nb):+.3f}); "
                  f"V1 (secondary): person called walking {sum(v1call(w) == 'walking' for w in pe)} of {len(pe)}, nobody after 330 s present {sum(v1call(w) != 'not present' for w in nb if w['a'] >= V1_BASE_END)} of {sum(w['a'] >= V1_BASE_END for w in nb)}")
            if sc != "all":
                k = sum(call(w) == "walking" for w in pe)
                print(f"      PLAN: at least five sixths of the person windows called walking: {k} of {len(pe)} -> {'yes' if k >= 5 * len(pe) / 6 else 'NO'}")
        nb = [w for w in W if w["win"] == "nobody"]; k = sum(present(w) for w in nb)
        print(f"  PLAN: pooled false alarms at most 5 %: {k} of {len(nb)} -> {'yes' if k <= 0.05 * len(nb) else 'NO'}")
        fired = [w for w in nb if present(w)]
        print("  every alarm: " + ("; ".join(f"{w['sc']}-{w['sy']} {w['a']:.0f}-{w['b']:.0f} s (z fast {w['zf']:.1f}, slow {w['zs']:.1f}, fast {w['fast']:+.3f})" for w in fired) or "none"))
        print("  NLOS per room (1 nearest the receiver, 1.8 m; 5 at 16.6 m): " + "; ".join(
            f"room {i}: " + ", ".join(f"{sy} {'w' if pre == 'w' else 'ww'} {call(w)[:7]} ({w['fast']:+.2f})" for sy in ("BQ", "PIFA") for pre in ("w", "ww")
                                      for w in W if w["sc"] == "NLOS" and w["sy"] == sy and w["f"] == f"{pre}{i}" and w["win"] == which) for i in range(1, 6)))
    print("\n  their published numbers, for comparison only (3 classes, 4 s windows, trained): in-domain 86.8-92.0 %; cross-domain 30.0-69.6 % over all their tables, "
          "BQ trained on LOS and tested on NLOS 36.4 % without and 58.9 % with their combined augmentation; chance 33 %")


if __name__ == "__main__":
    main()

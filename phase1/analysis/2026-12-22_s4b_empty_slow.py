"""S4b (exploratory, POST HOC: written after S4's result that the cold-start rule fires in all 40 of Wallhack1.8k's
nobody windows, through the slow statistic (median +0.36 to +0.61 there, against -0.03 to -0.04 in 3DO's and ours)).
Is that slow structure the receivers' gain steps (S3: 8-28 % of Wallhack's packets sit 3 dB or more off the median
level ratio) or something that moves in the building? Per nobody recording, 50 s windows from 60 s, the slow statistic
and its J1b-z (500 block shuffles) three ways: as registered; using only the packets at the recording's main level
ratio (within 3 dB of its median); and with each field's first component of the packet-to-packet deviation (S3 (c),
estimated on the same recording) projected out of every packet.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s4b_empty_slow.py <3DO cache> <Wallhack cache>
"""
import importlib.util, json, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import extdata, rawwin  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
G = rawwin.GOOD; LF = rawwin.LTF[G]; FIELDS = {0: np.where(LF == 0)[0], 1: np.where(LF == 1)[0]}
D3 = ROOT / "data/external/3DO/unzipped/3DO"; WH = ROOT / "data/external/wallhack1.8k/unzipped/wallhack1.8k"


def variants(t, seq, csi):
    A = np.abs(csi[:, G]).astype(np.float64); rho = A[:, FIELDS[0]].mean(1) / np.maximum(A[:, FIELDS[1]].mean(1), 1e-9)
    main = np.abs(20 * np.log10(np.maximum(rho, 1e-9) / np.median(rho))) <= 3; amp = sns.perfield(csi); cl = amp.copy()
    for f, idx in FIELDS.items():
        X = amp[:, idx] - amp[:, idx].mean(0); v = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]; cl[:, idx] = amp[:, idx] - np.outer(X @ v, v)
    return {"as registered": (t, amp), "main level only": (t[main], amp[main]), "first component out": (t, cl)}, float(1 - main.mean())


def job(args):
    name, kind, path, cache = args
    if kind == "ours":
        stamp, sid, tx = path; side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); g = next(s for s in side["segments"] if s["id"] == sid)
        D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], [("p", g["t_start"], g["t_stop"])])["p"]; t, seq, csi = D[tx]
        o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]; t = t - t[0]
    else:
        d = extdata.cached(path, cache); t, seq, csi = d["t"], d["seq"], d["csi"]
    V, off = variants(t, seq, csi); out = {}
    for vn, (tt, amp) in V.items():
        rows = []; a = sns.DROP_S
        while a + 50.0 <= tt[-1] + 1e-9:
            i, j = np.searchsorted(tt, [a, a + 50.0]); X = sns.blocks(tt[i:j], amp[i:j], a, a + 50.0)
            if len(X) >= 20:
                rng = np.random.default_rng(zlib.crc32(f"{name}|{vn}|{a:.3f}".encode())); v = sns.lag1_mean(sns.highpass(X))
                m, sd = sns.rob([sns.lag1_mean(sns.highpass(X[rng.permutation(len(X))])) for _ in range(sns.J1_NS)]); rows.append((v, (v - m) / max(sd, 1e-9)))
            a += 50.0
        out[vn] = rows
    return name, off, out


def main():
    c3, cw = sys.argv[1], sys.argv[2]
    jobs = ([(f"Wallhack {sc}/{sy}", "wh", WH / sc / sy / "b1.csv", cw) for sc in ("LOS", "NLOS") for sy in ("BQ", "PIFA")]
            + [(f"3DO d{d}/b{b}", "3do", D3 / f"d{d}/b{b}" / "csiposreg.csv", c3) for d in (1, 3) for b in (1, 2)]
            + [(f"ours 2026-12-21 #33 {c}", "ours", ("2026-12-21_223210", 33, tx), None) for tx, c in ((1, "orange"), (3, "yellow"))])
    with Pool(8) as pool: res = pool.map(job, jobs)
    print("S4b (post hoc): the slow statistic in nobody recordings, 50 s windows from 60 s: median value, and windows with J1b-z slow above 5\n")
    for name, off, out in res:
        print(f"  {name:28s} (packets off the main level ratio {100 * off:4.1f} %): " + "; ".join(
            f"{vn} {np.median([v for v, _ in rows]):+.3f}, z>5 in {sum(z > sns.J1_Z for _, z in rows)}/{len(rows)}" for vn, rows in out.items()))


if __name__ == "__main__":
    main()

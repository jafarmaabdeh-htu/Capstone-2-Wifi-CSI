"""Figure (S18): the receiver's fixed packet-level pattern. For every nobody-home recording and link of four sessions
(27 in all), the first principal component of the packet-to-packet deviation from the recording's mean shape, per
training field, signs aligned; the median in bold; the pilot positions of a 20 MHz channel marked. The same pattern on
every link and every night: a property of the receiver, not of the rooms.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_fig_receiver_pattern.py
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import rawwin, svgplot  # noqa: E402
spec = importlib.util.spec_from_file_location("s18", HERE / "2026-12-22_s18_hardware_shapes.py"); s18 = importlib.util.module_from_spec(spec); sys.modules["s18"] = s18; spec.loader.exec_module(s18)


def main():
    L = {0: [], 1: []}; labels = []
    for st in s18.STAMPS:
        sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); segs = s18.nobody(side)
        D = rawwin.load(sp.with_name(side["raw_file"]), [(g["id"], g["t_start"] + 30, g["t_stop"] - 5) for g in segs])
        for g in segs:
            for tx, (t, seq, csi) in sorted(D.get(g["id"], {}).items()):
                csi = np.asarray(csi); ok = np.abs(csi[:, s18.G]).mean(1) > 0
                if ok.sum() < 500: continue
                db, _ = s18.perfield_db(csi[ok]); shp = db.mean(0); labels.append((st, g["id"], tx))
                for f, idx in s18.FIELDS.items():
                    X = db[:, idx] - shp[idx]; X = X - X.mean(1, keepdims=True); L[f].append(np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0])
    fig = svgplot.Fig(w=1000, h=560, title="The receiver's fixed pattern: the same subcarriers move together on every link and every night",
                      xlabel="subcarrier index k", ylabel="weight of the packet-level pattern (offset per field)", xlim=(-29, 29), ylim=(-1.05, 1.0))
    fig.yticks = False; fig.m["r"] = 215
    for f, off, name, col in ((0, 0.45, "legacy field (L-LTF)", "#0072B2"), (1, -0.5, "HT field (HT-LTF)", "#D55E00")):
        idx = s18.FIELDS[f]; kk = s18.K[idx]; o = np.argsort(kk); ref = L[f][0]; al = [v * np.sign(v @ ref) for v in L[f]]
        for v in al: fig.line(kk[o], off + v[o], color="#BBBBBB", width=0.8)
        med = np.median(al, 0); fig.line(kk[o], off + med[o], color=col, width=2.5, label=f"{name.split(" (")[0]}: median of {len(al)}")
        iu = np.triu_indices(len(al), 1); r = np.median(np.abs(np.corrcoef(np.array(al)))[iu])
        fig.text(-28.5, off + 0.33, f"{name}: |correlation| between recordings median {r:.2f}", size=11, color=col)
        fig.line([-28, 28], [off, off], color="#888888", width=0.6, dash="2,3")
    for k in (-21, -7, 7, 21): fig.line([k, k], [-0.95, 0.9], color="#666666", width=1, dash="5,4", label="pilots, k = -21, -7, +7, +21" if k == -21 else None)
    fig.text(-28.5, -0.99, "Nobody-home recordings of 2026-12-20 (01:39, 02:07, 22:23) and 2026-12-21; each field scaled by its own mean; grey: every recording x link; signs aligned", size=9)
    p = ROOT / "docs/results/img/2026-12-22_receiver_pattern.svg"; fig.save(p); print(svgplot.to_png(p))


if __name__ == "__main__":
    main()

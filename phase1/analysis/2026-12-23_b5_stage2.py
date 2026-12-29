"""B5 second stage (exploratory; plan docs/results/2026-12-23_b5_plan.md, committed before any outcome; started because the
plan's condition was met by the letter in one fold, see 2026-12-23_b5_results.md): a small network on a hardware-
independent picture of the signal, the time-frequency image of the slow movement series at 4 Hz, trained and scored as in
the first stage's tests (a) and (b), with the same windows (20 s), buildings and tasks.

Picture: per 20 s window, the slow series as in the first stage (4 Hz blocks of the per-packet scaled amplitude, high-
passed at 0.08 Hz, projected on cosine orders 1-3), its first 72 blocks (18 s); short-time spectra with an 8 s Hann
window moved by 0.5 s (21 frames), 0.125-2 Hz (16 bins), the power summed over the projected series; divided by its total (so
the size of the signal is gone) and taken as log10. For our house, the link is the one the first stage chose (the
largest projected slow power).

Network: two 3 x 3 convolutions (8 and 16 channels, ReLU, one 2 x 2 pooling), the average over the picture, dropout 0.2
and one linear layer; Adam (0.001, weight decay 0.001), 60 epochs, batches of 32, the loss weighted by class; inputs
standardised with the training set's mean and spread per pixel; five seeds, their probabilities averaged.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_b5_stage2.py extract BUILDING OUT_NPZ AMPCACHE EXTCACHE
    .venv-ml/bin/python -I phase1/analysis/2026-12-23_b5_stage2.py train HOUSE_NPZ 3DO_NPZ INTEL_NPZ
"""
import importlib.util, sys
from collections import Counter
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
NB, WL, HOP = 72, 32, 2          # 18 s of the 20 s window: a window often holds fewer than 80 whole 4 Hz blocks


def picture(Yp):
    if len(Yp) < NB: return None
    Y = Yp[:NB]; w = np.hanning(WL)[:, None]; frames = []
    for s in range(0, NB - WL + 1, HOP):
        S = np.abs(np.fft.rfft(Y[s:s + WL] * w, axis=0)) ** 2; frames.append(S.sum(1)[1:WL // 2 + 1])
    P = np.array(frames).T; P = P / max(P.sum(), 1e-30); return np.log10(P + 1e-6).astype(np.float32)


def extract():
    building, out, ampc, extc = sys.argv[2:6]
    sys.argv = [sys.argv[0], building, out, ampc, extc]          # the first stage's argument layout
    _m = importlib.util.spec_from_file_location("bf5", HERE / "2026-12-23_b5_features.py"); bf5 = importlib.util.module_from_spec(_m); sys.modules["bf5"] = bf5; _m.loader.exec_module(bf5)
    sns = bf5.sns

    def feats(t, seq, amp, A, B, B3):
        i, j = np.searchsorted(t, [A, B]); tw, aw = t[i:j], amp[i:j]
        if len(tw) < sns.FAST_PKTS: return None
        X = sns.blocks(tw, aw, A, B)
        if len(X) < 40: return None
        Yp = sns.highpass(X) @ B3; pic = picture(Yp)
        return None if pic is None else dict(_power=float((Yp ** 2).sum()), pic=pic, nb=len(Yp))
    bf5.feats = feats
    from multiprocessing import get_context
    jf, wf = bf5.B[building]; jobs = jf()
    with get_context("fork").Pool(8) as pool: R = pool.map(wf, jobs, chunksize=4)
    R = [r for r in R if r.get("ok")]
    np.savez(out, pic=np.stack([r["pic"] for r in R]), label=np.array([r["label"] for r in R]), building=np.array([r["building"] for r in R]),
             rec=np.array([r["rec"] for r in R]), A=np.array([r["A"] for r in R], float))
    print(f"{building}: {len(R)} pictures of {len(jobs)}, shape {R[0]['pic'].shape if R else None}, blocks per window {dict(sorted(Counter(r['nb'] for r in R).items()))}")


def train():
    import torch, torch.nn as nn
    _t = importlib.util.spec_from_file_location("b5t", HERE / "2026-12-23_b5_transfer.py"); b5t = importlib.util.module_from_spec(_t); _t.loader.exec_module(b5t)
    W = []
    for p in sys.argv[2:]:
        d = np.load(p, allow_pickle=False)
        for k in range(len(d["label"])):
            W.append(dict(pic=d["pic"][k], label=str(d["label"][k]), bld="3DO" if str(d["building"][k]).startswith("3DO") else str(d["building"][k]), rec=str(d["rec"][k]), A=float(d["A"][k])))
    # as the first stage: each building's first 40 % of its empty windows are the place's reference and are not scored
    for b in set(w["bld"] for w in W):
        emp = sorted([w for w in W if w["bld"] == b and w["label"] == "empty"], key=lambda w: (w["rec"], w["A"]))
        for w in emp[:max(1, int(round(0.4 * len(emp))))]: w["_base"] = True
    W = [w for w in W if not w.get("_base")]
    torch.set_num_threads(4)

    class Net(nn.Module):
        def __init__(s, k):
            super().__init__(); s.f = nn.Sequential(nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Conv2d(8, 16, 3, padding=1), nn.ReLU())
            s.h = nn.Sequential(nn.Dropout(0.2), nn.Linear(16, k))
        def forward(s, x): return s.h(s.f(x).mean((2, 3)))

    def fit_predict(tr, te, classes):
        Xtr = np.stack([w["pic"] for w in tr])[:, None]; Xte = np.stack([w["pic"] for w in te])[:, None]
        mu, sd = Xtr.mean(0, keepdims=True), Xtr.std(0, keepdims=True) + 1e-6; Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
        ci = {c: i for i, c in enumerate(classes)}; ytr = np.array([ci[w["label"]] for w in tr])
        cnt = np.bincount(ytr, minlength=len(classes)).astype(float); wts = torch.tensor(cnt.sum() / (len(classes) * np.maximum(cnt, 1)), dtype=torch.float32)
        Xtr_t, ytr_t, Xte_t = torch.tensor(Xtr, dtype=torch.float32), torch.tensor(ytr), torch.tensor(Xte, dtype=torch.float32); P = 0
        for seed in range(5):
            torch.manual_seed(seed); rng = np.random.default_rng(seed); net = Net(len(classes)); opt = torch.optim.Adam(net.parameters(), 1e-3, weight_decay=1e-3); lossf = nn.CrossEntropyLoss(weight=wts)
            for _ in range(60):
                net.train(); o = rng.permutation(len(ytr))
                for i in range(0, len(o), 32):
                    b = o[i:i + 32]; opt.zero_grad(); loss = lossf(net(Xtr_t[b]), ytr_t[b]); loss.backward(); opt.step()
            net.eval()
            with torch.no_grad(): P = P + torch.softmax(net(Xte_t), 1).numpy()
        return np.array(classes)[P.argmax(1)]

    def show(title, train_, test_, classes):
        tr = [w for w in train_ if w["label"] in classes]; te = [w for w in test_ if w["label"] in classes]
        if len(set(w["label"] for w in tr)) < len(classes) or len(set(w["label"] for w in te)) < 2: return
        p = fit_predict(tr, te, list(classes)); y = np.array([w["label"] for w in te]); ci = b5t.boot(y, p, [w["rec"] for w in te])
        conf = ", ".join(f"{a}->{b} {n}" for (a, b), n in sorted(Counter(zip(y, p)).items()))
        print(f"  {title:62s}: {b5t.bal(y, p):.2f} [{ci[0]:.2f}, {ci[1]:.2f}]  (n {len(te)}; {conf})")
    blds = sorted(set(w["bld"] for w in W), key=lambda b: (b != "Our house", b))
    print("=" * 120); print("B5 SECOND STAGE: a small network on the time-frequency picture of the slow series (size removed); balanced accuracy [95 % interval, resampling recordings]"); print("=" * 120)
    for b in blds: print(f"  {b}: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(w['label'] for w in W if w['bld'] == b).items())))
    house = [w for w in W if w["bld"] == "Our house"]; public = [w for w in W if w["bld"] != "Our house"]
    tasks = {"sitting vs empty": ("sitting", "empty"), "lying vs empty": ("lying", "empty"), "sitting vs standing": ("sitting", "standing"), "empty / walking / sitting / lying": ("empty", "walking", "sitting", "lying")}
    for tname, classes in tasks.items():
        print("\n" + "-" * 120); print(f"TASK: {tname} (chance {1 / len(classes):.2f})"); print("-" * 120)
        if all(any(w["label"] == c for w in public) for c in classes) and all(any(w["label"] == c for w in house) for c in classes):
            show("(a) the public buildings only -> our house", public, house, classes)
        for b in blds:
            tb = [w for w in W if w["bld"] == b]
            if all(any(w["label"] == c for w in tb) for c in classes[:2]):
                show(f"(b) leave {b} out", [w for w in W if w["bld"] != b], tb, classes)


if __name__ == "__main__":
    {"extract": extract, "train": train}[sys.argv[1]]()

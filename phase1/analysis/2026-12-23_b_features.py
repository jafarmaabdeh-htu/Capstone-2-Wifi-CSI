"""Part B (exploratory; plan docs/results/2026-12-22_b_plan.md and the group notes): one pipeline, our statistics on every
window of every public set, saved per window and link for the scoring (b_score) and for B5. Readers only parse the files
(csv module, images as images, numpy without pickle); nothing from an archive is run.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_b_features.py SET OUT_JSON [EXTCACHE] [WICACHE]
SET: 3do | wallhack | wicount | tuwien | intel | brescia (group 2; note 2026-12-23_b2_group2_adaptation.md) | wimans (group 3)
"""
import csv, importlib.util, json, os, sys, zlib
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = sys.modules["sns"]
EXT = ROOT / "data/external"
csv.field_size_limit(10 ** 8)


def basis(n):
    x = np.linspace(0, 1, n); Q, _ = np.linalg.qr(np.column_stack([np.cos(np.pi * o * x) for o in (1, 2, 3)])); return Q


def scale1(amp):
    return amp / np.maximum(amp.mean(1, keepdims=True), 1e-9)


def quiet_parts(t, A, a0, n, grid=None, band=None, floor=None):
    grid = grid or hs.E_GRID; band = band or hs.E_BAND; floor = floor or hs.E_FLOOR
    g = a0 + np.arange(n) * grid; X = np.empty((n, A.shape[1]))
    for k in range(A.shape[1]): X[:, k] = np.interp(g, t, A[:, k])
    X -= X.mean(0); f = np.fft.rfftfreq(n, grid); kb = (f >= band[0]) & (f <= band[1]); kf = (f >= floor[0]) & (f <= floor[1])
    S = np.fft.rfft(X, axis=0); x = np.fft.irfft(np.where(kb[:, None], S, 0), n=n, axis=0); y = np.fft.irfft(np.where(kf[:, None], S, 0), n=n, axis=0)
    P = (x ** 2).mean(1).reshape(-1, int(round(1 / grid))).mean(1); FL = (y ** 2).mean()
    return P, float(FL), float(np.mean(np.sum(np.abs(S[kb]) ** 2, 0)) / n ** 2), float(np.mean(np.sum(np.abs(S[kf]) ** 2, 0)) / n ** 2)


def window_values(t, seq, amp, A, B, B3, rng, rssi=None, slow_ok=True, fast_ok=True, qb=None, min_pkts=None):
    """our statistics on one link's window [A, B): fast, plain slow, projection, their J1b-z z, the quiet-second parts
    (fast_ok False: below about 50 packets a second, no fast statistic, as the plan says; qb: the quiet-second grid and bands for a low rate)"""
    i, j = np.searchsorted(t, [A, B]); tw, sw, aw = t[i:j], seq[i:j], amp[i:j]
    if len(tw) < (min_pkts or sns.FAST_PKTS): return None          # min_pkts: only for slow-only 5 s samples at 30 a second (CSI-Bench E07, E08; addendum 2)
    out = dict(n=int(len(tw)), rate=float((len(tw) - 1) / max(tw[-1] - tw[0], 1e-9)),
               pnoise=float(np.median(np.abs(np.diff(aw, axis=0)).mean(1))))          # Part C1: packet-to-packet change of the scaled profile
    if fast_ok:
        out["fast"] = float(sns.fast_stat(aw, sw))
        fsh = [sns.fast_stat(aw[rng.permutation(len(aw))], sw) for _ in range(sns.J1_NF)]; m, sd = sns.rob(fsh); out["zf"] = float((out["fast"] - m) / max(sd, 1e-9))
    else:
        out.update(fast=None, zf=None)
    X = sns.blocks(tw, aw, A, B) if slow_ok else np.zeros((0, aw.shape[1]))
    if len(X) >= 20:
        for key, M in (("slow", X), ("proj", X @ B3)):
            v = sns.lag1_mean(sns.highpass(M)); sh = [sns.lag1_mean(sns.highpass(M[rng.permutation(len(M))])) for _ in range(sns.J1_NS)]; m, sd = sns.rob(sh)
            out[key] = float(v); out["z" + key[0]] = float((v - m) / max(sd, 1e-9))
        q = qb or {}; grid = q.get("grid", hs.E_GRID); per = int(round(1 / grid)); nq = int(round((B - A) / grid)); nq -= nq % per
        P, FL, BP, FP = quiet_parts(tw, aw, A, nq, grid, q.get("band"), q.get("floor")); out.update(P=[float(x) for x in P], FL=FL, ratio=BP / FP if FP > 0 else None)
    else:
        out.update(slow=None, proj=None, zs=None, zp=None, P=None, FL=None, ratio=None)
    if rssi is not None: out["level"] = float(np.median(rssi[i:j]))
    return out


# ------------------------------------------------------------------------------------------------ readers
def rows_3do(cache):
    _m = importlib.util.spec_from_file_location("s2", HERE / "2026-12-22_s2_3do.py"); s2 = importlib.util.module_from_spec(_m); sys.modules["s2"] = s2; _m.loader.exec_module(s2)
    import extdata
    jobs = []
    for r in s2.recordings():
        d = extdata.cached(r["path"], cache); csi = d["csi"]; ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0)
        t, cls = d["t"][ok], d["cls"][ok]
        for lab, kind, A, B in s2.windows_of(r, t, cls):
            if kind == "short": jobs.append(dict(set="3DO", building=f"3DO {r['day']}", rec=f"{r['day']}/{r['rec']}", link="1", label=lab, room=None, count=0 if lab == "nobody" else 1, A=A, B=B, path=r["path"]))
    return jobs


def work_3do(j):
    import extdata
    d = extdata.cached(j["path"], sys.argv[3]); csi = d["csi"]; ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0)
    t, seq, amp, rssi = d["t"][ok], d["seq"][ok], sns.perfield(csi[ok]), d["rssi"][ok]
    v = window_values(t, seq, amp, j["A"], j["B"], sns.B3, np.random.default_rng(zlib.crc32(f"{j['rec']}{j['A']}".encode())), rssi=rssi)
    return dict(j, **(v or {}), ok=v is not None)


def rows_wallhack(cache):
    WH = EXT / "wallhack1.8k/unzipped/wallhack1.8k"; jobs = []
    for sc in ("LOS", "NLOS"):
        for sy in ("BQ", "PIFA"):
            for f in ["b1"] + [f"w{i}" for i in range(1, 6)] + [f"ww{i}" for i in range(1, 6)]:
                p = WH / sc / sy / f"{f}.csv"
                if not p.exists(): continue
                wins = [(60.0 + 50 * k, 110.0 + 50 * k) for k in range(12)] if f == "b1" else [(10.0, 60.0), (60.0, 110.0)]
                for A, B in wins:
                    jobs.append(dict(set="Wallhack1.8k", building=f"Wallhack {sc}", rec=f"{sc}/{sy}/{f}", link=sy, label="nobody" if f == "b1" else "walking", room=None, count=0 if f == "b1" else 1, A=A, B=B, path=str(p)))
    return jobs


def work_wallhack(j):
    import extdata
    d = extdata.cached(j["path"], sys.argv[3]); csi = d["csi"]; ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0)
    t, seq, amp, rssi = d["t"][ok], d["seq"][ok], sns.perfield(csi[ok]), d["rssi"][ok]
    if j["B"] > t[-1] + 1e-6: return dict(j, ok=False)
    v = window_values(t, seq, amp, j["A"], j["B"], sns.B3, np.random.default_rng(zlib.crc32(f"{j['rec']}{j['A']}".encode())), rssi=rssi)
    return dict(j, **(v or {}), ok=v is not None)


def rows_wicount(cache):
    import wicount
    return [dict(set="WiCount", building="WiCount", rec=r["name"], link="1", label="nobody" if r["people"] == 0 else "moving", room=None, count=r["people"], A=5.0, B=55.0, path=r["path"])
            for r in wicount.recordings(EXT / "wicount/unzipped")]


def work_wicount(j):
    import wicount
    d = wicount.cached(j["path"], sys.argv[4]); amp = scale1(np.abs(d["csi"].astype(np.complex128)))
    v = window_values(d["t"], d["seq"], amp, j["A"], j["B"], basis(52), np.random.default_rng(zlib.crc32(j["rec"].encode())), rssi=d["rssi"].astype(float))
    return dict(j, **(v or {}), ok=v is not None)


def rows_tuwien(_):
    import matplotlib.image as mpimg  # images as images
    root = EXT / "tuwien_esp32_8021099/unzipped"; jobs = []
    names = {"DP": {0: "nobody", 1: "room 1", 2: "room 2", 3: "room 3", 4: "room 4", 5: "room 5"}, "DA": {0: "no activity", 1: "walking", 2: "walking + waving"}}
    for ds in ("DP_LOS", "DP_NLOS", "DA_LOS", "DA_NLOS"):
        labs = {}
        for f in ("trainLabels.csv", "validationLabels.csv", "testLabels.csv"):
            for line in open(root / ds / f):
                i, c = line.strip().split(","); labs[int(i)] = int(c)
        for i, c in labs.items():
            lab = names[ds[:2]][c]
            jobs.append(dict(set="TU Wien 8021099", building=f"TU Wien {ds}", rec=f"{ds}/class {c}", link="1", label=lab, room=lab if lab.startswith("room") else None,
                             count=0 if lab in ("nobody", "no activity") else 1, A=0.0, B=4.0, path=str(root / ds / f"{i}.png"), img=i))
    return jobs


def work_tuwien(j):
    import matplotlib.image as mpimg
    a = mpimg.imread(j["path"]).astype(np.float64).T + 1e-3; amp = scale1(a); t = np.arange(len(amp)) * 0.01; seq = np.arange(len(amp))
    v = window_values(t, seq, amp, 0.0, 4.0 + 1e-6, basis(52), np.random.default_rng(zlib.crc32(j["path"].encode())), slow_ok=False)
    return dict(j, **(v or {}), ok=v is not None)


def rows_intel(_):
    root = EXT / "intel_resp_20122379"; jobs = []
    for p in sorted(root.glob("*20MHz*.csv")):
        nm = p.stem.split("20MHz_")[1]; lab = "nobody" if nm.startswith("Empty") else ("sitting + walking" if "Walking" in nm else "sitting")
        n = sum(1 for _ in open(p)) - 1; jobs.append(dict(set="Intel 20122379", building="Intel", rec=nm, link="1", label=lab, room=None, count={"nobody": 0, "sitting": 1, "sitting + walking": 2}[lab], path=str(p)))
    out = []
    for j in jobs:
        rows = list(csv.reader(open(j["path"])))[1:]; ts = np.array([float(r[0]) for r in rows if r and r[0]]); dur = ts[-1] - ts[0]; A = 5.0
        while A + 20.0 <= dur + 1e-6: out.append(dict(j, A=A, B=A + 20.0)); A += 20.0
    return out


def work_intel(j):
    rows = [r for r in csv.reader(open(j["path"]))][1:]; rows = [r for r in rows if r and r[0]]
    ts = np.array([float(r[0]) for r in rows]); M = np.array([[float(x) for x in r[2:]] for r in rows]); H = M[:, 0::2] + 1j * M[:, 1::2]
    t = ts - ts[0]; amp = scale1(np.abs(H)); seq = np.arange(len(t)); snr = np.array([float(r[1]) for r in rows])
    v = window_values(t, seq, amp, j["A"], j["B"], basis(amp.shape[1]), np.random.default_rng(zlib.crc32(f"{j['rec']}{j['A']}".encode())), rssi=snr)
    return dict(j, **(v or {}), ok=v is not None)


# ---- group 2: Brescia 0-5 people (one link, about 31 packets a second; note 2026-12-23_b2_group2_adaptation.md)
BRESCIA_QB = dict(grid=1 / 30, band=(0.08, 10.0), floor=(11.0, 15.0))


def rows_brescia(_):
    root = EXT / "brescia_count_14651521/unzipped/csiq_dataset"; jobs = []
    for p in sorted(root.rglob("capture*.csv")):
        cfg = json.load(open(p.parent / "config_info.json")); n = int(cfg["people"]["num"]); rel = str(p.relative_to(root))[:-4]; bw = rel.split("/")[0]
        lab = "nobody" if n == 0 else ("sitting" if n == 1 else f"{n} people")
        jobs.append(dict(set="Brescia 14651521", building=f"Brescia {bw[:-3]} MHz", rec=rel, link="1", label=lab, room=None, count=n, path=str(p), day=rel.split("/")[2]))
    return jobs


def _pcap_times(path, nrows):
    import struct
    b = open(path, "rb").read(); o = 24; T = []; L = []
    while o + 16 <= len(b):
        s, us, il, ol = struct.unpack("<IIII", b[o:o + 16]); T.append(s + us * 1e-6); L.append(il); o += 16 + il
    T, L = np.array(T), np.array(L)
    k = [v for v in np.unique(L) if (L == v).sum() == nrows]
    return T[L == k[0]] if k else None


def work_brescia(j):
    rows = []
    with open(j["path"]) as f:
        for line in f:
            line = line.strip().rstrip(",")
            if line: rows.append(np.array([complex(x.replace("i", "j")) for x in line.split(",")], dtype=np.complex64))
    H = np.array(rows); t = _pcap_times(j["path"][:-4] + ".pcap", len(H))
    if t is None: return [dict(j, ok=False, why="no packet kind matches the rows")]
    keep = np.abs(H).mean(0) > 0; amp = scale1(np.abs(H[:, keep])); t = t - t[0]; seq = np.arange(len(t)); B3 = basis(amp.shape[1])
    gap_end = t[1:][np.diff(t) > 1.0]; gap_start = t[:-1][np.diff(t) > 1.0]; out = []
    A = 60.0 if j["count"] == 0 else 10.0
    while A + 50.0 <= t[-1] + 1e-6:
        if not np.any((gap_start < A + 50.0) & (gap_end > A)):
            v = window_values(t, seq, amp, A, A + 50.0, B3, np.random.default_rng(zlib.crc32(f"{j['rec']}{A}".encode())), fast_ok=False, qb=BRESCIA_QB)
            if v: out.append(dict(j, A=A, B=A + 50.0, **v, ok=True))
        A += 50.0
    return out or [dict(j, ok=False, why="no whole window")]


# ---- group 3: WiMANS (Kaggle), the files on disk (note 2026-12-23_b3_group3_wimans_adaptation.md)
WIMANS_ONE = {"walk": "walking", "nothing": "still", "sit_down": "sitting down", "lie_down": "lying down", "stand_up": "standing up"}


def rows_wimans(_):
    import os
    amp = EXT / "wimans_kaggle/amp"; have = set(os.listdir(amp)); jobs = []
    for line in open(ROOT / "docs/results/2026-12-23_wimans_files_taken.tsv"):
        f, env, band, n, acts, why = line.rstrip("\n").split("\t")
        if Path(f).name not in have or (os.environ.get("WIMANS_ROOMS", "classroom") != "all" and env != "classroom"): continue
        n = int(n)
        lab = "nobody" if n == 0 else (WIMANS_ONE.get(acts, acts.replace("_", " ")) if n == 1 else f"{n} people, " + {"all still": "all still", "all walking": "all walking"}.get(why, "mixed"))
        jobs.append(dict(set="WiMANS", building=f"WiMANS {env.replace('_', ' ')} {band} GHz", rec=Path(f).stem, label=lab, room=None, count=n, path=str(amp / Path(f).name), why=why))
    return jobs


def work_wimans(j):
    a = np.load(j["path"], allow_pickle=False); k = max(1, int(round(a.shape[0] / 300)))
    if os.environ.get("WIMANS_AVG") == "1":           # POST HOC (labelled): the mean of each k packets instead of every k-th packet
        n = a.shape[0] // k; a = a[:n * k].astype(np.float64).reshape(n, k, *a.shape[1:]).mean(1)
    else:
        a = a[::k].astype(np.float64)
    t = np.arange(len(a)) * (3.0 / len(a)); seq = np.arange(len(a)); out = []
    for tx in range(3):
        for rx in range(3):
            amp = scale1(a[:, tx, rx, :] + 1e-6)
            v = window_values(t, seq, amp, 0.0, 3.0 + 1e-6, basis(30), np.random.default_rng(zlib.crc32(f"{j['rec']}{tx}{rx}".encode())), slow_ok=False)
            if v: out.append(dict(j, link=f"{tx}{rx}", A=0.0, B=3.0, **v, ok=True))
    return out or [dict(j, ok=False)]


# ---- group 3: CSI-Bench breathing files on disk (note 2026-12-23_b3_group3_csibench_breathing_adaptation.md)
def rows_csibreath(_):
    jobs = []
    for line in open(ROOT / "docs/results/2026-12-23_csibench_files_taken.tsv"):
        f, task, env, dev, lab, cell = line.rstrip("\n").split("\t")
        path = EXT / "csibench_kaggle" / f
        if task != "BreathingDetection" or env != "E09" or not path.exists(): continue
        dpl = cell.split("|")[1]
        jobs.append(dict(set="CSI-Bench", building=f"CSI-Bench E09 {dpl} {dev}", rec=Path(f).stem, link="1", label="nobody" if lab == "empty" else "asleep", room=None,
                         count=0 if lab == "empty" else 1, path=str(path), A=0.0, B=10.0))
    return jobs


def work_csibreath(j):
    import h5py
    with h5py.File(j["path"], "r") as h: a = np.asarray(h["CSI_amps"][()], dtype=np.float64)[:, :, 0].T
    keep = a.mean(0) > 0; amp = scale1(a[:, keep] + 1e-9); t = np.arange(len(amp)) / 30.0; seq = np.arange(len(amp))
    v = window_values(t, seq, amp, 0.0, 10.0 + 1e-6, basis(amp.shape[1]), np.random.default_rng(zlib.crc32(j["rec"].encode())), fast_ok=False)
    return dict(j, **(v or {}), ok=v is not None)


# ---- group 3: CSI-Bench, every drawn task on disk (sampling rule 0f9f859; notes 2026-12-23_b3_group3_csibench_*)
def _csib_meta():
    import csv as _csv
    docs = Path(os.environ.get("CSIB_DOCS", "")); meta = {}
    for task, fn, strip in (("BreathingDetection", "BreathingDetection_metadata_sample_metadata.csv.dl", "./"), ("Localization", "Localization_metadata_sample_metadata.csv.dl", "./"),
                            ("Multitask", "Multitask_ProximityRecognition_metadata_sample_metadata.csv.dl", "../../"), ("MotionSourceRecognition", "MotionSourceRecognition_metadata_sample_metadata.csv.dl", "./")):
        if (docs / fn).exists():
            for r in _csv.DictReader(open(docs / fn, encoding="utf-8-sig")): meta[task + "/" + r["file_path"][len(strip):]] = r
    return meta


def rows_csib(_):
    meta = _csib_meta(); jobs = []
    for line in open(ROOT / "docs/results/2026-12-23_csibench_files_taken.tsv"):
        f, task, env, dev, lab, cell = line.rstrip("\n").split("\t")
        path = EXT / "csibench_kaggle" / f
        if not path.exists(): continue
        m = meta.get(f, {}); rate = 30.0 if task == "BreathingDetection" else 100.0
        if task == "BreathingDetection":
            b = f"CSI-Bench breathing {env} {cell.split('|')[1]} {dev}"; label = "nobody" if lab == "empty" else "asleep"; count = 0 if lab == "empty" else 1
        elif task == "Localization":
            b = f"CSI-Bench rooms {env} {m.get('c_freq', '')}"; label = "nobody" if lab == "0" else ("two walking, rooms " if m.get("is_multi_subject") == "TRUE" else "walking, room ") + lab
            count = 0 if lab == "0" else (2 if m.get("is_multi_subject") == "TRUE" else 1)
        elif task == "Multitask":          # addendum 4: in the drawn list this row's label field is the distance; the activity is the cell's third part
            act = cell.split("|")[2]; m = dict(m, distance=lab, activity=act)
            b = f"CSI-Bench activity {env}"; label = {"walking": "walking", "seated-breathing": "sitting still", "wavinghand": "wave hands"}.get(act, act); count = 1
        else:
            b = f"CSI-Bench motion source {env}"; label = lab.lower(); count = None
        jobs.append(dict(set="CSI-Bench", building=b, rec=Path(f).stem + "|" + dev, link="1", label=label, room=lab if task == "Localization" else None, count=count, path=str(path),
                         A=0.0, B=10.0 if rate == 30.0 else 5.0, rate_nominal=rate, task=task, date=m.get("date", ""), distance=m.get("distance", ""), device=dev))
    return jobs


def work_csib(j):
    import h5py
    with h5py.File(j["path"], "r") as h: a = np.asarray(h["CSI_amps"][()], dtype=np.float64)
    if os.environ.get("CSIB_THIN30") and j["task"] == "Localization" and a.shape[1] == round(j["rate_nominal"] * j["B"]):          # addendum 3: 150 evenly spaced points of 500, as E07 and E08
        a = a[:, np.round(np.linspace(0, a.shape[1] - 1, int(round(30 * j["B"])))).astype(int), :]
    out = []; T = a.shape[1]; seq = np.arange(T)
    rate = j["rate_nominal"] if j["task"] == "BreathingDetection" or T == round(j["rate_nominal"] * j["B"]) else T / j["B"]          # addendum 2: the sample's length is the paper's (5 s); E07 and E08 hold 150 points, so 30 a second
    t = np.arange(T) / rate
    if j["task"] == "Localization" and a.shape[2] == 1 and a.shape[0] % 3 == 0:          # three devices side by side along the subcarriers (addendum to the note)
        k = a.shape[0] // 3; a = np.stack([a[i * k:(i + 1) * k, :, 0] for i in range(3)], axis=2)
    for c in range(a.shape[2]):
        x = a[:, :, c].T; keep = x.mean(0) > 0
        if keep.sum() < 4: continue
        amp = scale1(x[:, keep] + 1e-9)
        v = window_values(t, seq, amp, 0.0, T / rate + 1e-6, basis(amp.shape[1]), np.random.default_rng(zlib.crc32(f"{j['rec']}{c}".encode())), fast_ok=rate >= 50, min_pkts=20 if rate < 50 else None)
        if v: out.append(dict(j, link=str(c + 1), rate_used=rate, **v, ok=True))
    return out or [dict(j, ok=False)]


# ---- group 4: "Exposing the CSI" S6, the office (note 2026-12-23_b4_group4_office_adaptation.md)
S6_LAB = {"A": "walking", "B": "run", "C": "jump", "D": "sitting", "E": "nobody", "F": "standing", "G": "wave hands", "H": "clapping", "I": "lying", "J": "wiping", "K": "squat", "L": "stretching"}


def rows_s6(_):
    root = EXT / "brescia_exposing_S6_7751909/unzipped/S6"; jobs = []
    for p in sorted(root.glob("S6?_?.mat")):
        rx, act = p.stem[2], p.stem[-1]; lab = S6_LAB[act]
        jobs.append(dict(set="Exposing the CSI S6", building="Office (S6)", rec=f"S6_{act}", rx=rx, label=lab, room=None, count=0 if lab == "nobody" else 1, path=str(p)))
    return jobs


def work_s6(j):
    import scipy.io as sio
    a = sio.loadmat(j["path"], variable_names=["csi"])["csi"][::2, ::16, :]; amp_all = np.abs(a); del a
    t = np.arange(amp_all.shape[0]) / 75.0; seq = np.arange(amp_all.shape[0]); out = []
    for ant in range(amp_all.shape[2]):
        x = amp_all[:, :, ant]; keep = x.mean(0) > 0; amp = scale1(x[:, keep] + 1e-9); B3 = basis(amp.shape[1])
        A = 10.0
        while A + 10.0 <= t[-1] + 1e-6:
            v = window_values(t, seq, amp, A, A + 10.0, B3, np.random.default_rng(zlib.crc32(f"{j['path']}{ant}{A}".encode())))
            if v: out.append(dict(j, link=f"{j['rx']}{ant}", A=A, B=A + 10.0, **v, ok=True))
            A += 10.0
    return out or [dict(j, ok=False)]


READ = {"3do": (rows_3do, work_3do), "wallhack": (rows_wallhack, work_wallhack), "wicount": (rows_wicount, work_wicount), "tuwien": (rows_tuwien, work_tuwien), "intel": (rows_intel, work_intel), "brescia": (rows_brescia, work_brescia), "wimans": (rows_wimans, work_wimans), "csibreath": (rows_csibreath, work_csibreath), "csib": (rows_csib, work_csib), "s6": (rows_s6, work_s6)}


def main():
    rows_f, work_f = READ[sys.argv[1]]; jobs = rows_f(sys.argv[3] if len(sys.argv) > 3 else None)
    with get_context("fork").Pool(3 if sys.argv[1] == "s6" else 8) as pool: R = pool.map(work_f, jobs, chunksize=1 if sys.argv[1] in ("brescia", "wimans", "s6") else (16 if sys.argv[1] == "csib" else 4))
    R = [x for r in R for x in (r if isinstance(r, list) else [r])]; R = [r for r in R if r.get("ok")]
    json.dump(R, open(sys.argv[2], "w")); print(f"{sys.argv[1]}: {len(R)} windows of {len(jobs)}")


if __name__ == "__main__":
    main()

"""Onset / offset of MOTION per Response setting for a weak, smooth motion on one link (like walking in Room A:
amplitude spread x1.4, autocorrelation ~0.5), with the autocorrelation detector and with the rule only."""
import base64, binascii, sys, tempfile, types
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
def crc(body): return f"{body}*{binascii.crc_hqx(body.encode(), 0xFFFF):04X}"
def run(det, resp, m=0.08, f=0.8, seed=3):
    rng = np.random.default_rng(seed)
    base = {tx: 30 + 20 * np.abs(np.sin(np.arange(108) / (3.0 + tx))) for tx in (1, 2, 3)}
    phase = rng.uniform(0, 2 * np.pi, 108)
    sess = S.Session(types.SimpleNamespace(response=resp, detector=det, model_file=Path(tempfile.mkdtemp()) / "m.json",
                                           no_model=True, doors="closed", mute=True, replay=None), lambda x: None, None)
    T0, TB = 100.0, 60.0            # baseline 0..60 s
    cycles = [(80 + 40 * k, 100 + 40 * k) for k in range(4)]   # motion on TX3 from a to b
    t_end = cycles[-1][1] + 20
    tick = S.RESPONSE[resp]["tick"]; next_tick = T0; seq = {1: 0, 2: 0, 3: 0}; t = 0.0
    started = stopped = False
    while t < t_end:
        moving = any(a <= t < b for a, b in cycles)
        for tx in (1, 2, 3):
            amp = base[tx] * (1 + (m * np.sin(2 * np.pi * f * t + phase) if (moving and tx == 3) else 0)) + rng.normal(0, 2.0, 108)
            iq = np.zeros((108, 2), np.int8); iq[:, 1] = np.clip(np.round(amp), 1, 127).astype(np.int8)
            sess.add_line(T0 + t, crc(f"C,{tx},{seq[tx]},{int(t * 1e6)},-50,-96,003009," + base64.b64encode(iq.tobytes()).decode()))
            seq[tx] += 1
        while sess.data_time >= next_tick:
            if not started and sess.data_time >= T0 + 1: sess.start({"kind": "baseline", "delay": 0}); started = True
            if started and not stopped and sess.data_time >= T0 + TB: sess.stop(); stopped = True
            sess.tick(); next_tick += tick
        t += 0.01
    tr = [(tt - T0, v) for tt, w, v in sess.transitions if w == "motion" and tt - T0 > TB + 5]
    on, off, false_on = [], [], 0
    for a, b in cycles:
        ons = [tt for tt, v in tr if v is True and a <= tt < b + 10]
        on.append(ons[0] - a if ons else None)
        offs = [tt for tt, v in tr if v is False and tt >= b]
        off.append(offs[0] - b if offs else None)
    for tt, v in tr:
        if v is True and not any(a <= tt < b + 10 for a, b in cycles): false_on += 1
    share = [np.mean([1 if any(tt2 <= x for tt2, v in tr if v) else 0 for x in []])]
    return on, off, false_on, sess.base_info.get("acf_thresholds")
for det, resp in (("rule", "balanced"), ("acf", "fast"), ("acf", "balanced"), ("acf", "steady")):
    on, off, fa, thr = run(det, resp)
    fmt = lambda v: "missed" if v is None else f"{v:.1f}"
    print(f"{det:4s} {resp:8s}: MOTION after {', '.join(fmt(v) for v in on)} s; STILL after {', '.join(fmt(v) for v in off)} s; extra onsets in still parts: {fa}")

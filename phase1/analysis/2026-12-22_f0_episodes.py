"""F0 (exploratory): what are the motion-like episodes in the nobody-home recordings? Read-only.

For every nobody-home recording of the four sessions (baselines, the Empty tests): per link, the fast lag-1 statistic in 2 s
windows every 1 s (per-packet normalised amplitude, consecutive packets, mean and trend removed); a window stands out when
it is above the recording-and-link median + 5 robust spreads (1.4826 x MAD). Neighbouring windows (gap under 3 s, any link)
form an episode. For each episode: clock time, seconds after the recording's start and before its end, duration, links and
whether they fire together, peak, packet loss, and the static level 10 s before against 10 s after (profile RMS dB and RSSI):
a step if the change is over 3 times the recording's typical change between neighbouring 10 s windows, else a transient.
Hypotheses: h1 the user (first or last ~20 s), h2 a static step, h3 movement from elsewhere (sustained, any time), h4 radio
interference (loss). Also: the page's motion ticks in the Empty tests (replay traces) and the 22:23 Empty tests that the
frozen activity rule called walking.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_f0_episodes.py TRACE_DIR
"""
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import rawwin  # noqa: E402
import ampcache  # noqa: E402
import os  # noqa: E402
_spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
nt = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(nt)
SESSIONS = ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210")
hms = lambda t: datetime.fromtimestamp(t).strftime("%H:%M:%S")


def per_window(t, seq, csi, rssi_t, rssi, a, b):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64)
    if os.environ.get("CSI_PERFIELD") == "1":                        # the page's scaling: each training field by its own mean
        amp = ampcache.perfield(amp)
    else:
        amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    rows = []
    for s in np.arange(a, b - 2 + 1e-9, 1.0):
        sel = (t >= s) & (t < s + 2); x = amp[sel]; q = seq[sel]
        if len(q) < 100:
            rows.append((s, np.nan, np.nan)); continue
        x = x - x.mean(0); tt = (q - q.mean()).astype(float); x -= np.outer(tt, (tt @ x) / (tt @ tt)); var = (x ** 2).mean(0)
        i = np.where(np.diff(q) == 1)[0]
        rows.append((s, float(np.mean((x[i] * x[i + 1]).mean(0) / np.maximum(var, 1e-12))), 1 - len(q) / max(q[-1] - q[0] + 1, 1)))
    return np.array(rows)


def static_change(t, csi, rt, rs, a0, a1, b0, b1):
    pa = np.median(rawwin.norm_db(csi[(t >= a0) & (t < a1)]), 0); pb = np.median(rawwin.norm_db(csi[(t >= b0) & (t < b1)]), 0)
    ra = np.median(rs[(rt >= a0) & (rt < a1)]); rb = np.median(rs[(rt >= b0) & (rt < b1)])
    return float(np.sqrt(np.mean((pb - pa) ** 2))), float(rb - ra)


def rssi_of(raw, windows):
    out = {k: {tx: ([], []) for tx in (1, 2, 3)} for k, _, _ in windows}
    with open(raw, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,":
                continue
            try:
                tt = float(line[:sp])
            except ValueError:
                continue
            for k, a, b in windows:
                if a <= tt <= b:
                    p = line[sp + 1:].split(b",", 5)
                    try:
                        out[k][int(p[1])][0].append(tt); out[k][int(p[1])][1].append(int(p[4]))
                    except (ValueError, IndexError, KeyError):
                        pass
    return {k: {tx: (np.array(v[0]), np.array(v[1])) for tx, v in d.items()} for k, d in out.items()}


def main():
    tdir = Path(sys.argv[1]); allep = []
    for name in SESSIONS:
        sp = ROOT / f"phase1/data/{name}_session.json"; side = json.loads(sp.read_text())
        recs = [g for g in side["segments"] if g.get("duration") and not g["deleted"] and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"))]
        wins = [(g["id"], g["t_start"], g["t_stop"]) for g in recs]
        data = rawwin.load(sp.parent / side["raw_file"], wins); rss = rssi_of(sp.parent / side["raw_file"], wins)
        for g in recs:
            a, b = g["t_start"], g["t_stop"]
            W = {tx: per_window(*data[g["id"]][tx], *rss[g["id"]][tx], a, b) for tx in (1, 2, 3)}
            flags = {}
            for tx, w in W.items():
                v = w[:, 1]; med = np.nanmedian(v); sd = 1.4826 * np.nanmedian(np.abs(v - med))
                flags[tx] = (v > med + 5 * sd) & np.isfinite(v)
            times = W[1][:, 0]; anyf = flags[1] | flags[2] | flags[3]
            idx = np.where(anyf)[0]; eps = []
            for i in idx:
                if eps and times[i] - eps[-1][-1] <= 3:
                    eps[-1].append(times[i])
                else:
                    eps.append([times[i]])
            # typical static change between neighbouring 10 s windows (no episode)
            typ = {}
            for tx in (1, 2, 3):
                t_, _, cs = data[g["id"]][tx]; rt, rs = rss[g["id"]][tx]
                ch = [static_change(t_, cs, rt, rs, s, s + 10, s + 10, s + 20)[0] for s in np.arange(a, b - 20, 10.0)]
                typ[tx] = np.median(ch) if ch else np.nan
            for ep in eps:
                e0, e1 = ep[0], ep[-1] + 2
                links = [tx for tx in (1, 2, 3) if flags[tx][(times >= e0) & (times <= ep[-1])].any()]
                peak = {tx: float(np.nanmax(W[tx][(times >= e0) & (times <= ep[-1]), 1])) for tx in (1, 2, 3)}
                loss = {tx: float(np.nanmax(W[tx][(times >= e0) & (times <= ep[-1]), 2])) for tx in (1, 2, 3)}
                steps = {}
                for tx in links:
                    t_, _, cs = data[g["id"]][tx]; rt, rs = rss[g["id"]][tx]
                    if e0 - 10 >= a and e1 + 10 <= b:
                        c, dr = static_change(t_, cs, rt, rs, e0 - 10, e0 - 1, e1 + 1, e1 + 10)
                        steps[tx] = ("step" if c > 3 * typ[tx] else "transient", round(c, 2), round(dr, 1))
                    else:
                        steps[tx] = ("edge", None, None)
                allep.append({"session": name, "rec": g["id"], "kind": g["kind"], "start": hms(e0), "after_start": round(e0 - a), "before_end": round(b - e1),
                              "dur": round(e1 - e0), "links": links, "peak": {k: round(v, 3) for k, v in peak.items()}, "loss": {k: round(100 * v) for k, v in loss.items()},
                              "static": steps})
            print(f"{name} #{g['id']} {g['kind']} {g.get('start_wall')} ({b - a:.0f} s): {len(eps)} episodes; link medians "
                  + ", ".join(f"TX{tx} {np.nanmedian(W[tx][:, 1]):+.3f}" for tx in (1, 2, 3)))
    print("\nepisodes (median + 5 robust spreads on a link):")
    for e in allep:
        print(f"  {e['session'][:17]} #{e['rec']:2d} {e['start']} +{e['after_start']:4d} s / -{e['before_end']:4d} s, {e['dur']:3d} s, links {e['links']}, peak "
              + " ".join(f"{e['peak'][k]:+.2f}" for k in (1, 2, 3)) + f", max loss {max(e['loss'].values())} %, static {e['static']}")
    edge = sum(1 for e in allep if e["after_start"] <= 20 or e["before_end"] <= 20)
    multi = sum(1 for e in allep if len(e["links"]) >= 2); lossy = sum(1 for e in allep if max(e["loss"].values()) >= 10)
    stepc = sum(1 for e in allep if any(v[0] == "step" for v in e["static"].values()))
    print(f"\n{len(allep)} episodes: within 20 s of a recording's start or end {edge} (h1); with a static step {stepc} (h2); "
          f"on 2+ links together {multi}; with loss >= 10 % {lossy} (h4)")
    big = sorted(allep, key=lambda e: -max(e["peak"].values()))[:8]
    print("biggest episodes (for the user): " + "; ".join(f"{e['session'][:10]} {e['start']} ({e['dur']} s, peak {max(e['peak'].values()):.2f}, links {e['links']})" for e in big))
    # the page's motion ticks in the Empty tests (replay traces with the page's own detector)
    print("\nthe page's motion during the Empty tests (replay traces):")
    for name, tr in (("2026-12-21_223210", "trace_2026-12-21_223210.npz"), ("2026-12-20_222340", "trace_2026-12-20_222340.npz")):
        z = np.load(tdir / tr); meta = json.loads(str(z["meta"]))
        for g in meta["segments"]:
            if g["kind"] == "test" and g.get("truth") == "Empty":
                sel = (z["t"] >= g["t_start"]) & (z["t"] <= g["t_stop"]) & z["motion"]
                ts = z["t"][sel]
                runs = []
                for x in ts:
                    if runs and x - runs[-1][-1] <= 1.0:
                        runs[-1].append(x)
                    else:
                        runs.append([x])
                print(f"  {name[:17]} #{g['id']}: page motion {len(ts)} ticks in {len(runs)} runs: " + ", ".join(f"{hms(r[0])} ({r[-1] - r[0] + 0.2:.1f} s)" for r in runs[:8]))
    # the 22:23 Empty tests under the frozen rule (thresholds from that session's own baseline)
    d = nt.load(tdir / "rawtrace_2026-12-20_222340.npz")
    base = next(g for g in d["meta"]["segments"] if g["kind"] == "baseline")
    ws = [(x, x + 50) for x in np.arange(base["t_start"], base["t_stop"] - 50 + 1e-9, 5.0)]
    tf = np.nanpercentile([np.nanmax(nt.fast_med(d, a_, b_)) for a_, b_ in ws], 99)
    print(f"\n22:23 Empty tests under the frozen rule (fast threshold {tf:.3f} from its baseline):")
    for g in d["meta"]["segments"]:
        if g["kind"] == "test" and g.get("truth") == "Empty":
            f = nt.fast_med(d, g["t_start"] + 10, g["t_start"] + 60)
            print(f"  #{g['id']} {g.get('start_wall')}: fast per link " + " ".join(f"{x:+.3f}" for x in f) + f" -> {'walking' if np.nanmax(f) > tf else 'not walking'}")


if __name__ == "__main__":
    main()

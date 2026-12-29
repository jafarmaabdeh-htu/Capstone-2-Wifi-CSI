"""FROZEN ANALYSIS of the helper scenes (block E) and the second place (block F), written 2026-12-22 before any recording
of either, with the same strictness as score_next_session.py (whose frozen statistics it imports, and whose equality test
covers them; test_score_helper_and_second_place.py covers what is new here). Every choice is a named constant with the
commit of the text it comes from (docs/results/2026-12-22_next_session_preregistration.md, blocks E and F, 345f5fa,
and their clarifications of about 09:50, 8aee239).

Usage:
  ~/.venvs/csi-wifi/bin/python phase1/analysis/score_helper_and_second_place.py E STEP_MAP.json [--json OUT] [--dry-run-old-data]
  ~/.venvs/csi-wifi/bin/python phase1/analysis/score_helper_and_second_place.py F STEP_MAP.json [--json OUT] [--dry-run-old-data]

STEP_MAP.json as for score_next_session.py: "session" (the sidecar), "steps" (plan step -> segment id), "lost" (plan step
-> reason), "extra" (segment id -> reason; "loss_redo <step>" for an original recorded again for loss). Every segment of
the session is a step or extra, or the script stops. Templates: frozen/step_map_TEMPLATE_E.json and _F.json.
Block E: scenes E1-E7 required, E0 and E8 optional. Without E0, "p0_one": {"session": <sidecar>, "segment": <id>,
"same_night": true/false} names the natural sitting (step 3 of the main session) that gives P0(1) (clarification E4).
Block F: steps F1-F22 as on docs/test_day_second_place.md.
--dry-run-old-data: only to show that the code runs end to end on an old recording; stand-ins may be shorter than
registered (an E stand-in too short for a window from 60 s is read from 10 to 60 s), may be reused, may be blind-test
walks; F2 may be a list of stand-in walks (the first 30 s of each); the output is labelled DRY RUN, NOT A RESULT.
"""
import importlib.util, json, subprocess, sys, tempfile, types
from collections import Counter
from math import comb
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin, corrections  # noqa: E402
_spec = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_spec); sys.modules["sns"] = sns; _spec.loader.exec_module(sns)

# ------------------------------------------------------------------------------------------------ registered constants
PAGE_COMMIT = "423629a82df5f2ce3fad44d0b8b2f9078d7308cc"   # F7 (8aee239): rule H's feature from the page code at this commit (the code the H study's feature cache used)
H_RANK = 0.35                                              # rule H: Hallway when all three ranks are above 0.35 (fixed on 2026-12-20 02:07; 2026-12-22_h_labelfree_room.py)
H_CAL_DRY_S = 30.0                                         # dry run only: the first 30 s of each stand-in calibration walk (as the F6 design check)
E_FROM, E_WIN = 60.0, 50.0                                 # E1 (8aee239): 50 s windows from 60 s after each scene's start, as many as fit
E_GRID, E_N = 0.01, 5000                                   # i2 / i_two_people: 100 Hz grid, 50 s
E_BAND, E_FLOOR, E_QUIET_K = (0.08, 10.0), (20.0, 40.0), 2.0   # quiet second: summed 0.08-10 Hz power under 2 x the noise (2026-12-22_i2_time_features.py; 345f5fa)
_FREQ = np.fft.rfftfreq(E_N, E_GRID); _BAND = (_FREQ >= E_BAND[0]) & (_FREQ <= E_BAND[1]); _FLOOR = (_FREQ >= E_FLOOR[0]) & (_FREQ <= E_FLOOR[1])
_KEEP = _BAND | _FLOOR; _KB, _KF = _BAND[_KEEP], _FLOOR[_KEEP]
E_AUC = 0.70                                               # block E pass (345f5fa); E3 (8aee239): E2 against E1 on -quiet, no permutation test
E_CAVEAT = ("the windows come from one recording per condition, so the AUC compares two single recordings and is read as a "
            "description of them (E3)")
E_NOBODY = ("E4", "E7")                                    # E2 (8aee239): the empty house's band-to-floor ratio from these scenes
E_PLANE_TX, E_PLANE_SD = 3, 0.005                          # SECONDARY plane-share reading (amendment of 2026-12-22 about 22:35, before any block E recording): yellow, Room A's
                                                           # own board; 0.005 = one walker's between-recording spread of the plane share on yellow (2026-12-22_e_plane_power.py)
F_WALK_WIN, F_EMPTY_WIN = (10.0, 60.0), (60.0, 110.0)      # F2, F3 (8aee239): block C's windows
F_EMPTY_ALL_FROM, F_EMPTY_ALL_WIN = 60.0, 50.0             # F3: the rate to quote, every 50 s window from 60 s of both Empty tests
F_ROOM_MIN, F_H_MIN, F_H_PER_PLACE = 0.75, 0.75, 2           # block F pass marks (345f5fa); F5, F8 (8aee239)
F_WALKING_MIN = 14 / 16                                    # AMENDED 2026-12-22 about 10:10, before any recording: at least 14 of the 16 walks called walking
F_WALKING_REPLACED = 0.90                                  # the replaced mark (345f5fa: at least 90 %, 15 of 16), printed next to the amended one
ROOMS = ("Room A", "Room B", "Room C"); PLACES4 = ROOMS + ("Hallway",); OWN_ROOM = sns.BOARD_ROOM   # orange C, white B, yellow A
F_ORDER = ("Room A", "Hallway", "Room C", "Room B", "Hallway", "Room A", "Room B", "Room C",        # F3-F10 (docs/test_day_second_place.md)
           "Hallway", "Room C", "Room A", "Room B", "Room B", "Hallway", "Room C", "Room A")        # F13-F20
DETECT_T = sns.A_DETECT_T

E_PLAN = {"E0": dict(kind="teach", place="Room A", act="sitting", people="1", length=600, group="option E0"),
          "E1": dict(kind="teach", place="Room A", act="walking", people="1", length=360),     # 360 s: amendment of about 09:50 (six windows, 36 pairs)
          "E2": dict(kind="teach", place="Room A", act="walking", people="2", length=360),
          "E3": dict(kind="teach", place="Room A", act="walking", people="2", length=360),
          "E4": dict(kind="test", truth="Empty", length=300),
          "E5": dict(kind="teach", place="Room A", act="sitting", people="2", length=600),
          "E6": dict(kind="teach", place="Room A", act="sitting", people="2", length=600),
          "E7": dict(kind="test", truth="Empty", length=300),
          "E8": dict(kind="teach", place="Room A", act="sitting", people="3+", length=600, group="option E8")}
F_PLAN = {"F1": dict(kind="baseline", length=600), "F2": dict(kind="teach", place="Hallway", act="walking", length=120),
          "F11": dict(kind="test", truth="Empty", length=600), "F12": dict(kind="teach", place="Room A", act="sitting", length=600),
          "F21": dict(kind="teach", place="Room C", act="sitting", length=600), "F22": dict(kind="test", truth="Empty", length=600)}
WALK_STEPS = [f"F{i}" for i in range(3, 11)] + [f"F{i}" for i in range(13, 21)]
for _s, _p in zip(WALK_STEPS, F_ORDER): F_PLAN[_s] = dict(kind="teach", place=_p, act="walking", length=60)
F_EMPTIES, F_SITS = ("F11", "F22"), ("F12", "F21")


def stop(msg):
    print(f"\nSTOP: {msg}\nNothing is scored."); sys.exit(2)


# ------------------------------------------------------------------------------------------------ data
def prep(t, seq, csi, keep_complex=False):
    """the frozen loader's packet cleaning (score_next_session.Session.load): sorted by sequence number, repeats dropped,
    packets with an empty training field dropped, each field scaled by its own mean; with keep_complex, the cleaned
    complex CSI too (for the plane share)"""
    o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], csi[o]
    keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    ok = (np.abs(csi[:, sns.GOOD][:, sns.LF == 0]).mean(1) > 0) & (np.abs(csi[:, sns.GOOD][:, sns.LF == 1]).mean(1) > 0)
    return (t[ok], seq[ok], sns.perfield(csi[ok])) + ((csi[ok],) if keep_complex else ())


def links_at(data, A):
    """per link 1, 2, 3, in time order, the packets of [A - 0.05, A + 50.05) (data time), as i_two_people.spectrum takes
    them; None when a link has fewer than 2 packets there"""
    out = []
    for tx in (1, 2, 3):
        if tx not in data: return None
        t, _, amp = data[tx]; o = np.argsort(t, kind="stable"); t, amp = t[o], amp[o]
        i, j = np.searchsorted(t, [A - 0.05, A + E_WIN + 0.05])
        if j - i < 2: return None
        out.append((t[i:j], amp[i:j]))
    return out


def quiet_arrays(links, A):
    """the registered quiet-second parts of one 50 s window starting at A (data time), as 2026-12-22_i2_time_features.py
    (per_second) with 2026-12-22_i_two_people.py (spectrum, powers): per link, the amplitude on a 100 Hz grid, mean
    removed, its spectrum kept in 0.08-10 Hz and 20-40 Hz; returns per link the per-second band power (3 x 50), the
    floor power (3), and the band and floor powers of the spectrum (3 and 3; their ratio is the empty-house reference)"""
    P, FL, BP, FP = [], [], [], []
    g = A + np.arange(E_N) * E_GRID
    for t, amp in links:
        X = np.empty((E_N, amp.shape[1]))
        for k in range(amp.shape[1]): X[:, k] = np.interp(g, t, amp[:, k])
        X -= X.mean(0); S = np.fft.rfft(X, axis=0)[_KEEP]
        full = np.zeros((E_N // 2 + 1, S.shape[1]), complex); full[_KEEP] = np.where(_KB[:, None], S, 0); x = np.fft.irfft(full, n=E_N, axis=0)
        full2 = np.zeros_like(full); full2[_KEEP] = np.where(_KF[:, None], S, 0); y = np.fft.irfft(full2, n=E_N, axis=0)
        P.append((x ** 2).mean(1).reshape(int(E_N * E_GRID), int(round(1 / E_GRID))).mean(1)); FL.append((y ** 2).mean())
        BP.append(np.mean(np.sum(np.abs(S[_KB]) ** 2, 0)) / E_N ** 2); FP.append(np.mean(np.sum(np.abs(S[_KF]) ** 2, 0)) / E_N ** 2)
    return np.array(P), np.array(FL), np.array(BP), np.array(FP)


def quiet_share(P, FL, ratio):
    """share of the 50 seconds whose band power summed over the links is under 2 x the noise (the window's own floor times
    the empty house's band-to-floor ratio, summed over the links)"""
    return float(np.mean(P.sum(0) < E_QUIET_K * (ratio * FL).sum()))


def load_segment(side_path, seg_id):
    side = json.loads(Path(side_path).read_text()); g = next(x for x in side["segments"] if x["id"] == seg_id)
    raw_p = Path(side_path).with_name(side.get("raw_file") or Path(side_path).name.replace("_session.json", "_session.csi.txt"))
    D = rawwin.load(raw_p, [("p", g["t_start"], g["t_stop"])])
    return g, {tx: prep(*v) for tx, v in D.get("p", {}).items()}


class Run:
    def __init__(self, block, map_path, dry):
        self.block, self.dry = block, dry; self.plan = E_PLAN if block == "E" else F_PLAN
        M = json.loads(Path(map_path).read_text()); self.M = M
        if "_draft" in M or "_to_confirm" in M: stop("this step map is an unconfirmed draft (draft_step_map.py): settle every item it lists, then run confirm_step_map.py")
        self.side_p = ROOT / M["session"]; self.side = json.loads(self.side_p.read_text())
        self.raw_p = self.side_p.with_name(self.side.get("raw_file") or self.side_p.name.replace("_session.json", "_session.csi.txt"))
        corr = corrections.load(self.side_p); rep = corrections.replaced(corr); relab = {}
        for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
        self.all = {g["id"]: dict(g, **relab.get(g["id"], {})) for g in self.side["segments"] if not g.get("deleted") and g.get("t_start") is not None}
        self.segs = {k: v for k, v in self.all.items() if k not in rep}
        self.steps = {str(k): v for k, v in M["steps"].items()}; self.lost = {str(k): v for k, v in M.get("lost", {}).items()}
        self.extra = {int(k): v for k, v in M.get("extra", {}).items()}
        self.notes = []; self.validate()

    def truth(self, key):
        """the place of a walk step (a blind-test walk's truth stands in for its place in a dry run)"""
        g = self.seg(key); return g["place"] if g["kind"] == "teach" else g.get("truth")

    def validate(self):
        for s in self.steps:
            if s not in self.plan: stop(f"step '{s}' is not a step of block {self.block}")
        for s in [s for s, p in self.plan.items() if "group" not in p]:
            if s not in self.steps and s not in self.lost: stop(f"step {s} is neither mapped nor declared lost")
        self.keymap, used = {}, {}
        for s, sid in self.steps.items():
            if isinstance(sid, list) and not (self.dry and s == "F2"): stop(f"step {s}: one segment per step (a list is allowed only for F2 in a dry run)")
            ids = sid if isinstance(sid, list) else [sid]
            for k, i in enumerate(ids):
                if not isinstance(i, int) or isinstance(i, bool): stop(f"step {s}: segment id must be a number, got {i!r}")
                if i not in self.segs: stop(f"step {s}: segment #{i} does not exist (or was replaced, or deleted)")
                if i in used and not self.dry: stop(f"segment #{i} is mapped twice ({used[i]} and {s})")
                used.setdefault(i, s); self.keymap[f"{s}|{k}" if isinstance(sid, list) else s] = i
                g = self.segs[i]; p = self.plan[s]; kind, place = g["kind"], g.get("place")
                if self.dry and kind == "test" and g.get("truth") in PLACES4 and p["kind"] == "teach" and p["act"] == "walking": kind, place = "teach", g["truth"]
                if kind != p["kind"]: stop(f"step {s} expects a {p['kind']}, segment #{i} is a {g['kind']}")
                if p["kind"] == "teach" and not (self.dry and s == "F2"):
                    if place != p["place"] or (g["kind"] == "teach" and g.get("activity") != p["act"]):
                        stop(f"step {s} expects {p['place']} {p['act']}, segment #{i} is {place} {g.get('activity')}")
                if p.get("people") and not self.dry and g.get("people") != p["people"]: stop(f"step {s} expects People {p['people']}, segment #{i} has {g.get('people')}")
                if p["kind"] == "test" and g.get("truth") != p["truth"]: stop(f"step {s} expects a blind test with truth {p['truth']}, segment #{i} has {g.get('truth')}")
                if g["t_stop"] - g["t_start"] < p["length"] - 2:     # as score_next_session.py: noted, and what was recorded is used
                    self.notes.append(f"step {s} (#{i}) lasted {g['t_stop'] - g['t_start']:.0f} s, registered {p['length']} s"
                                      + (" (dry run)" if self.dry else "; cut short: the windows that fit are used (the registered handling)"))
        self.redos = {}
        for oid, why in self.extra.items():
            if str(why).startswith("loss_redo"):
                parts = str(why).split(); st_ = parts[1] if len(parts) == 2 else None
                if st_ not in self.steps or oid not in self.all: stop(f"segment #{oid}: a loss redo must name a mapped step, as \"loss_redo <step>\"")
                if st_ in self.redos: stop(f"step {st_}: at most one redo per step")
                o, pl, r = self.all[oid], self.plan[st_], self.seg_of_step(st_)
                same = o["kind"] == pl["kind"] and (pl["kind"] != "teach" or (o.get("place") == pl["place"] and o.get("activity") == pl["act"])) and (pl["kind"] != "test" or o.get("truth") == pl["truth"])
                if not same: stop(f"loss redo original #{oid} is not a recording of step {st_}")
                lo = {tx: v.get("loss") for tx, v in (o.get("links") or {}).items()}
                if not any(v is not None and v > sns.REDO_LOSS for v in lo.values()): stop(f"segment #{oid} is declared a loss redo, but no link lost more than {sns.REDO_LOSS:.0f} % (sidecar {lo})")
                if o["t_start"] >= r["t_start"]: stop(f"the redo of step {st_} was recorded before its original #{oid}")
                self.redos[st_] = oid; self.keymap[f"orig:{st_}"] = oid
        for i in self.segs:
            if i not in used and i not in self.extra: stop(f"segment #{i} is neither a step of block {self.block} nor declared extra")
        if self.block == "F":
            mapped = [s for s in WALK_STEPS if s in self.steps]
            if [s for s in sorted(mapped, key=lambda x: self.seg_of_step(x)["t_start"])] != mapped:
                self.notes.append("the walks were not recorded in the registered order (the map is taken as the statement)")

    def seg_of_step(self, s):
        sid = self.steps[s]; return self.segs[sid[0] if isinstance(sid, list) else sid]

    def seg(self, key): return self.all[self.keymap[key]]

    def load(self):
        D = rawwin.load(self.raw_p, [(key, self.all[i]["t_start"], self.all[i]["t_stop"]) for key, i in self.keymap.items()]); self.data = {}; self.cplx = {}
        for key in self.keymap:
            self.data[key] = {}; self.cplx[key] = {}
            for tx, v in D.get(key, {}).items():
                if self.block == "E": t, seq, amp, c = prep(*v, keep_complex=True); self.data[key][tx] = (t, seq, amp); self.cplx[key][tx] = c
                else: self.data[key][tx] = prep(*v)
        del D

    def window(self, key, tx, a, b):
        g = self.seg(key); t, seq, amp = self.data[key][tx]; i, j = np.searchsorted(t, [g["t_start"] + a, g["t_start"] + b])
        return t[i:j], seq[i:j], amp[i:j], g["t_start"] + a, g["t_start"] + b

    def span_loss(self, key, a, b):
        worst = 0.0
        for tx in (1, 2, 3):
            if tx not in self.data[key]: return 1.0
            _, seq, _, _, _ = self.window(key, tx, a, b)
            if len(seq) < 2: return 1.0
            worst = max(worst, 1 - len(seq) / max(seq[-1] - seq[0] + 1, 1))
        return float(worst)

    def keys_of(self, s): return [k for k in self.keymap if k == s or k.startswith(f"{s}|")]


def stats(R, key, tx, a, b):
    """fast, plain slow and projection statistics of one link's window (score_next_session.link_stats)"""
    t, seq, amp, A, B = R.window(key, tx, a, b)
    if len(t) < sns.FAST_PKTS: return dict(fast=np.nan, slow=np.nan, proj=np.nan)
    X = sns.blocks(t, amp, A, B)
    return dict(fast=sns.fast_stat(amp, seq), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                proj=sns.lag1_mean(sns.highpass(X @ sns.B3)) if len(X) >= 20 else np.nan)


def clopper_pearson(k, n, alpha=0.05):
    """exact two-sided 95 % interval for k of n (bisection on the binomial tails)"""
    def ge(p): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))
    def le(p): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))
    def solve(f, target, increasing):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if (f(mid) < target) == increasing: lo = mid
            else: hi = mid
        return (lo + hi) / 2
    return (0.0 if k == 0 else solve(ge, alpha / 2, True)), (1.0 if k == n else solve(le, alpha / 2, False))


# ------------------------------------------------------------------------------------------------ block E
def e_windows(R, key):
    g = R.seg(key); dur = g["t_stop"] - g["t_start"]; out = [(a, a + E_WIN) for a in np.arange(E_FROM, dur - E_WIN + 1e-6, E_WIN)]
    if not out and R.dry and dur >= 60.0 - 1e-6:
        note = f"{key} (#{g['id']}): too short for a window from {E_FROM:.0f} s; read from 10 to 60 s (dry run)"; out = [(10.0, 60.0)]
        if note not in R.notes: R.notes.append(note)
    return out


def scene_values(R, key, ratio):
    vals = []
    for a, b in e_windows(R, key):
        links = links_at(R.data[key], R.seg(key)["t_start"] + a)
        if links is None: R.notes.append(f"{key} {a:.0f}-{b:.0f} s: a link has no packets; window left out"); continue
        P, FL, _, _ = quiet_arrays(links, R.seg(key)["t_start"] + a); vals.append((quiet_share(P, FL, ratio), R.span_loss(key, a, b)))
    return vals


def score_E(R, out):
    print("\n=== BLOCK E, people count: the share of quiet seconds (per second, the 0.08-10 Hz motion power summed over the links, under twice the noise)")
    ratios = []
    for key in [k for k in E_NOBODY if k in R.keymap]:
        for a, b in e_windows(R, key):
            links = links_at(R.data[key], R.seg(key)["t_start"] + a)
            if links is not None: ratios.append(np.divide(*quiet_arrays(links, R.seg(key)["t_start"] + a)[2:]))
    if not ratios: stop("block E: no window of a nobody-home scene (E4, E7) for the noise reference (E2)")
    ratio = np.median(ratios, 0)
    print(f"  the empty house's band-to-floor ratio per link (orange / white / yellow), median of {len(ratios)} windows of E4 and E7: " + " / ".join(f"{v:.3f}" for v in ratio))
    q = {}
    for s in ("E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"):
        if s in R.keymap:
            q[s] = scene_values(R, s, ratio)
            g = R.seg(s); print(f"  {s} (#{g['id']}, {'Empty' if g['kind'] == 'test' else (g.get('place') or '') + ' ' + (g.get('activity') or '') + ', People ' + str(g.get('people'))}): "
                                f"quiet-second share per window " + ", ".join(f"{v:.2f}" for v, _ in q[s]))
    for s in ("E1", "E2", "E3", "E4", "E5", "E6", "E7"):
        if s in R.lost: print(f"  {s}: lost ({R.lost[s]})")
    if "E1" in q and "E2" in q and q["E1"] and q["E2"]:
        a_ = sns.auc([-v for v, _ in q["E2"]], [-v for v, _ in q["E1"]]); ok = a_ >= E_AUC
        print(f"  REGISTERED: two walkers in Room A (E2, {len(q['E2'])} windows) against one (E1, {len(q['E1'])} windows), fewer quiet seconds = two: "
              f"AUC {a_:.3f} (pass needs {E_AUC}): {'PASS' if ok else 'FAIL'}")
        print("     " + E_CAVEAT)
        k2 = [v for v, l in q["E2"] if l <= sns.SEC_LOSS]; k1 = [v for v, l in q["E1"] if l <= sns.SEC_LOSS]
        print(f"  secondary reading (windows with a link above {100 * sns.SEC_LOSS:.0f} % loss left out; descriptive, no verdict): kept {len(k2)} of {len(q['E2'])} "
              f"and {len(k1)} of {len(q['E1'])}; AUC {sns.auc([-v for v in k2], [-v for v in k1]):.3f}")
        out["E"] = dict(auc=a_, verdict="PASS" if ok else "FAIL", ratio=ratio.tolist(), quiet={s: [v for v, _ in q[s]] for s in q})
    else:
        print("  REGISTERED: NOT TESTABLE (E1 or E2 lost)"); out["E"] = dict(verdict="NOT TESTABLE")
    if "E3" in q and "E1" in q and q["E3"] and q["E1"]:
        print(f"  descriptive: one walker in Room A and one in Room B (E3) against one (E1): AUC {sns.auc([-v for v, _ in q['E3']], [-v for v, _ in q['E1']]):.3f} (no pass mark)")
    rows = links_table(R)
    plane_reading(rows, out)
    # natural sitting, descriptive: P0 and N = ln P0(N) / ln P0(1) (Korany and Mostofi, MobiSys 2021); P0 = mean quiet-second share of the scene's windows
    p01, src = None, None
    if "E0" in q and q["E0"]:
        p01, src = float(np.mean([v for v, _ in q["E0"]])), "option E0 (the same day)"
    elif R.M.get("p0_one"):
        o = R.M["p0_one"]; g1, d1 = load_segment(ROOT / o["session"], o["segment"]); vals = []
        for a in np.arange(E_FROM, g1["t_stop"] - g1["t_start"] - E_WIN + 1e-6, E_WIN):
            links = links_at(d1, g1["t_start"] + a)
            if links is not None: P, FL, _, _ = quiet_arrays(links, g1["t_start"] + a); vals.append(quiet_share(P, FL, ratio))
        p01 = float(np.mean(vals)) if vals else None
        src = (f"{Path(o['session']).name} #{o['segment']} ({len(vals)} windows; " + ("the same night)" if o.get("same_night") else
               "ANOTHER NIGHT: a number from another night did not transfer for sitting)"))
    if src is None: print("  descriptive, sitting: no P0(1) (neither E0 nor p0_one in the step map); N not computed")
    for s, n in (("E5", 2), ("E6", 2), ("E8", 3)):
        if s in q and q[s]:
            p0 = float(np.mean([v for v, _ in q[s]]))
            if p01 is not None and 0 < p01 < 1:
                Nt = f"N = ln P0 / ln P0(1) = {np.log(max(p0, 1e-6)) / np.log(p01):.2f}"
            else:
                Nt = "N undefined" + (f" (P0(1) = {p01:.2f}: ln P0(1) is {'zero' if p01 >= 1 else 'not finite'})" if p01 is not None else "")
            print(f"  descriptive: {s} ({n} people sitting) silent share P0 {p0:.2f}; {Nt}" + (f"; P0(1) {p01:.2f} from {src}" if p01 is not None else ""))
    return q, ratio


E_WHO = {"E0": "you sitting alone in Room A", "E1": "you walking alone in Room A", "E2": "both walking in Room A", "E3": "one walking in A, one in B",
         "E4": "both out (nobody home)", "E5": "both sitting in Room A", "E6": "one sitting in A, one in B", "E7": "both out (nobody home)",
         "E8": "three sitting, one per room"}
BOARD = {1: "orange", 2: "white", 3: "yellow"}


def links_table(R):
    """DESCRIPTIVE, NO RULE (decision of 2026-12-22 about 09:50, before any recording): per link, on every scene's windows,
    the registered statistics (fast, plain slow, projection, plane share) next to the nobody-home scenes E4 and E7, and
    which links are above the registered cuts (fast above 0.05; present by J1b-z, block C's; the projection's J1b-z, block
    A's cold start). No pass mark, no count claimed: a first look at "two people in two rooms: name each room"."""
    print("\n  DESCRIPTIVE, NO RULE: per link, the registered statistics on each scene's 50 s windows (median [lowest, highest]), next to the nobody-home scenes E4 and E7,")
    print("  and how many windows are above the registered cuts: fast above 0.05; J1b-z of block C (z above 5 on the fast or the plain slow statistic); the projection's J1b-z (block A).")
    print("  No pass mark and no count. The plane share is a share of the slow movement's lag-1 covariance: where a scene has no slow movement (nobody home) it is noise and can be negative.")
    rng = np.random.default_rng(11)
    rows = {}
    for s in ("E0", "E1", "E2", "E3", "E5", "E6", "E8", "E4", "E7"):
        if s not in R.keymap: continue
        g = R.seg(s); rows[s] = []
        for a, b in e_windows(R, s):
            A, B = g["t_start"] + a, g["t_start"] + b; w = {}
            for tx in (1, 2, 3):
                if tx not in R.data[s]: continue
                st = stats(R, s, tx, a, b); arr = R.window(s, tx, a, b)
                zf, zs = sns.zlink_arrays(*arr, rng); zp = sns.zlink_arrays(*arr, rng, use_proj=True)[1]
                t = R.data[s][tx][0]; c = R.cplx[s][tx]
                ps = sns.plane_share_window(t, c, A, B, tx) if len(arr[0]) >= sns.FAST_PKTS else np.nan
                w[tx] = dict(fast=st["fast"], slow=st["slow"], proj=st["proj"], plane=ps, fast_cut=bool(st["fast"] > sns.WALK_FAST),
                             j1=bool((zf > sns.J1_Z) or (zs > sns.J1_Z)), jp=bool(zp > sns.J1_Z))
            rows[s].append(((a, b), w))
    def cell(v):
        v = np.asarray([x for x in v if np.isfinite(x)], float)
        return f"{np.median(v):+.3f} [{v.min():+.3f}, {v.max():+.3f}]" if len(v) else "-"
    for tx in (1, 2, 3):
        print(f"    {BOARD[tx]} (TX{tx}, at {OWN_ROOM[tx]}'s door)")
        print(f"      {'scene':6s}{'who':32s}{'win':>4s}  {'fast':24s}{'plain slow':24s}{'projection':24s}{'plane share':24s}{'fast>0.05':>10s}{'J1b-z':>7s}{'proj z':>8s}")
        for s, rr in rows.items():
            ws = [w[tx] for _, w in rr if tx in w]; n = len(ws)
            if not n: continue
            print(f"      {s:6s}{E_WHO[s][:31]:32s}{n:>4d}  {cell([x['fast'] for x in ws]):24s}{cell([x['slow'] for x in ws]):24s}{cell([x['proj'] for x in ws]):24s}"
                  f"{cell([x['plane'] for x in ws]):24s}{sum(x['fast_cut'] for x in ws):>6d}/{n:<3d}{sum(x['j1'] for x in ws):>4d}/{n:<2d}{sum(x['jp'] for x in ws):>5d}/{n}")
    print("    per window, the boards above the fast cut | the boards present by J1b-z (block C):")
    for s, rr in rows.items():
        print(f"      {s} ({E_WHO[s]}): " + "; ".join(f"{a:.0f}-{b:.0f} s " + (", ".join(BOARD[tx] for tx in (1, 2, 3) if tx in w and w[tx]['fast_cut']) or "none") + " | "
                                                    + (", ".join(BOARD[tx] for tx in (1, 2, 3) if tx in w and w[tx]['j1']) or "none") for (a, b), w in rr))
    return rows


def plane_reading(rows, out):
    """SECONDARY (amendment of 2026-12-22 about 22:35, before any block E recording; analysis only, no registered measure or
    pass mark changed): the slow plane share that links_table prints, on yellow (Room A's own board): two walkers in Room A
    (E2) against one (E1), a lower share meaning two people; pass if the AUC of -plane(E2) against -plane(E1) is at least
    E_AUC, no permutation test (reason: S33, on WiCount the share fell from one mover to two). Printed with the drop's size
    against one walker's between-recording spread; orange and white, and E3 against E1, descriptive."""
    def vals(s, tx): return [w[tx]["plane"] for _, w in rows.get(s, []) if tx in w and np.isfinite(w[tx]["plane"])]
    print(f"\n  SECONDARY (amendment of about 22:35): the slow plane share, two walkers in Room A (E2) against one (E1), a lower share meaning two people; "
          f"on {BOARD[E_PLANE_TX]} (Room A's own board), pass needs AUC {E_AUC}; the other boards descriptive")
    v1, v2 = vals("E1", E_PLANE_TX), vals("E2", E_PLANE_TX)
    if not v1 or not v2:
        print("    NOT TESTABLE (E1 or E2 lost, or no window with a plane share)"); out["E_plane"] = dict(verdict="NOT TESTABLE"); return
    a_ = sns.auc([-v for v in v2], [-v for v in v1]); ok = a_ >= E_AUC; drop = float(np.median(v1) - np.median(v2))
    print(f"    {BOARD[E_PLANE_TX]}: E1 {len(v1)} windows, median {np.median(v1):.3f}; E2 {len(v2)} windows, median {np.median(v2):.3f}; AUC {a_:.3f} (pass needs {E_AUC}): {'PASS' if ok else 'FAIL'}")
    print(f"    size: E1's median minus E2's {drop:+.3f} = {drop / E_PLANE_SD:+.1f} x one walker's between-recording spread on {BOARD[E_PLANE_TX]} ({E_PLANE_SD}); "
          "under about 4 x, two single one-walker recordings differ as much (with no drop they pass about 41 % of the time)")
    print("    " + E_CAVEAT)
    out["E_plane"] = dict(auc=a_, verdict="PASS" if ok else "FAIL", drop=drop)
    for tx in (1, 2):
        w1, w2 = vals("E1", tx), vals("E2", tx)
        if w1 and w2: print(f"    descriptive, {BOARD[tx]}: E1 median {np.median(w1):.3f}, E2 median {np.median(w2):.3f}, AUC {sns.auc([-v for v in w2], [-v for v in w1]):.3f}")
    w3 = vals("E3", E_PLANE_TX)
    if w3: print(f"    descriptive, one walker in Room A and one in Room B (E3) against one (E1), {BOARD[E_PLANE_TX]}: E3 median {np.median(w3):.3f}, AUC {sns.auc([-v for v in w3], [-v for v in v1]):.3f}")


# ------------------------------------------------------------------------------------------------ block F
def h_features(side_path, page_dir=None):
    """rule H's feature (F7): the page's slow-variation place vector, 5 s means per 0.5 s window, from replaying the
    session in review mode through the page code of PAGE_COMMIT (or of page_dir), as 2026-12-22_feature_cache.py made it
    for the H study; returns {segment id: (window times, n x 3 vectors)}"""
    tmp = Path(tempfile.mkdtemp())
    if page_dir is None:
        page_dir = tmp / "page"; page_dir.mkdir()
        for f in ("session.py", "metrics.py"):
            (page_dir / f).write_text(subprocess.run(["git", "-C", str(ROOT), "show", f"{PAGE_COMMIT}:phase1/session/{f}"], capture_output=True, text=True, check=True).stdout)
    saved = sys.modules.pop("metrics", None); sys.path.insert(0, str(page_dir))
    try:
        name = f"page_{abs(hash(str(page_dir)))}"; sp = importlib.util.spec_from_file_location(name, Path(page_dir) / "session.py")
        S = importlib.util.module_from_spec(sp); sys.modules[name] = S; sp.loader.exec_module(S)
    finally:
        sys.path.remove(str(page_dir)); sys.modules.pop("metrics", None)
        if saved is not None: sys.modules["metrics"] = saved
    side_p, side, raw_path, _, edits = S.open_review(Path(side_path))
    sess = S.Session(types.SimpleNamespace(response="balanced", detector="acf", model_file=tmp / "m.json", no_model=True, doors="closed", mute=True,
                                           replay=None, site=None, person=None), lambda m: None, None)
    sess.review = {"file": side_p.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}; sess.rebuild(side, raw_path, edits)
    out = {}
    for g in sess.segments:
        if g["deleted"] or g["kind"] not in ("baseline", "test", "teach"): continue
        base = sess.base; pv, ts, recent = [], [], []
        for w in sess._windows(g):
            if any(tx not in w["raw"] for tx in sorted(base)): continue
            recent.append(S.place_vector(w["raw"], base)); recent = recent[-S.PLACE_SMOOTH:]
            if len(recent) >= S.PLACE_SMOOTH // 2 and all(r is not None for r in recent): pv.append(np.mean(recent, 0)); ts.append(w["t"])
        out[g["id"]] = (np.array(ts), np.array(pv).reshape(-1, 3))
    return out


def rule_h(ref, P):
    """rule H (2026-12-22_h_labelfree_room.py): each link's feature as its rank among the reference windows; the room of
    the link with the highest rank, or Hallway when all three ranks are above H_RANK"""
    F = np.column_stack([np.searchsorted(np.sort(ref[:, j]), P[:, j]) / len(ref) for j in range(3)])
    room = np.array([OWN_ROOM[int(k) + 1] for k in np.argmax(F, 1)], dtype=object); room[F.min(1) > H_RANK] = "Hallway"; return room


def f_call(R, key, a, b, thr, rng):
    """block C's rules on one window: presence by J1b-z (any link z > 5) and by V1 (best-of-3 fast or slow above the
    baseline's thresholds), walking if the best fast statistic is above 0.05, the room of the strongest board"""
    st = {tx: stats(R, key, tx, a, b) for tx in R.data[key]}; z = {tx: sns.zlink_arrays(*R.window(key, tx, a, b), rng) for tx in R.data[key]}
    bf, bs = sns.best(st, "fast"), sns.best(st, "slow")
    pres = {"J1b-z": any((zf > sns.J1_Z) or (zs > sns.J1_Z) for zf, zs in z.values()), "V1": thr is not None and ((bf > thr[0]) or (bs > thr[1]))}
    room = OWN_ROOM[max(st, key=lambda tx: st[tx]["fast"] if np.isfinite(st[tx]["fast"]) else -np.inf)]
    return {m: ("not present" if not p else ("walking" if bf > sns.WALK_FAST else "still")) for m, p in pres.items()}, room, st


def score_F(R, out):
    print("\n=== BLOCK F, the second place: the fixed rules only; nothing is fitted except what rule H's definition needs (its calibration walk)")
    rng = np.random.default_rng(7)
    walks = [s for s in WALK_STEPS if s in R.keymap]; empt = [s for s in F_EMPTIES if s in R.keymap]
    lost = [s for s in R.plan if s in R.lost]
    if lost: print("  lost (declared): " + ", ".join(f"{s} ({R.lost[s]})" for s in lost))
    thr = None
    if "F1" in R.keymap:
        g = R.seg("F1"); dur = g["t_stop"] - g["t_start"]; Fv, Sv = [], []
        for a in np.arange(sns.DROP_S, dur - sns.V1_WIN + 1e-6, sns.V1_STEP):
            st = {tx: stats(R, "F1", tx, a, a + sns.V1_WIN) for tx in R.data["F1"]}; Fv.append(sns.best(st, "fast")); Sv.append(sns.best(st, "slow"))
        thr = sns.v1_thresholds(Fv, Sv); print(f"  V1 thresholds from the place's baseline F1 ({len(Fv)} windows): fast {thr[0]:+.4f}, slow {thr[1]:+.4f}")
    else:
        print("  V1: no baseline (F1 lost): V1 NOT TESTABLE")
    wcall = {s: f_call(R, s, *F_WALK_WIN, thr, rng) for s in walks}; ecall = {s: f_call(R, s, *F_EMPTY_WIN, thr, rng) for s in empt}
    eall = {s: [] for s in empt}
    for s in empt:
        g = R.seg(s); dur = g["t_stop"] - g["t_start"]
        for a in np.arange(F_EMPTY_ALL_FROM, dur - F_EMPTY_ALL_WIN + 1e-6, F_EMPTY_ALL_WIN):
            eall[s].append((f_call(R, s, a, a + F_EMPTY_ALL_WIN, thr, rng)[0], R.span_loss(s, a, a + F_EMPTY_ALL_WIN)))
    wloss = {s: R.span_loss(s, *F_WALK_WIN) for s in walks}; eloss = {s: R.span_loss(s, *F_EMPTY_WIN) for s in empt}
    rw = [s for s in walks if R.truth(s) in ROOMS]
    def marks(meth, keep=lambda s: True):
        room_ok = [wcall[s][0][meth] == "walking" and wcall[s][1] == R.truth(s) for s in rw if keep(s)]
        walking = [wcall[s][0][meth] == "walking" for s in walks if keep(s)]; fa = [ecall[s][0][meth] != "not present" for s in empt if keep(s)]
        return room_ok, walking, fa
    for meth in ("J1b-z", "V1"):
        if meth == "V1" and thr is None: continue
        room_ok, walking, fa = marks(meth)
        nfa = sum(c[meth] != "not present" for s in empt for c, _ in eall[s]); nw = sum(len(eall[s]) for s in empt); lo, hi = clopper_pearson(nfa, nw) if nw else (np.nan, np.nan)
        need_room, need_walk = int(np.ceil(F_ROOM_MIN * len(rw) - 1e-9)), int(np.ceil(F_WALKING_MIN * len(walks) - 1e-9))
        need_old = int(np.ceil(F_WALKING_REPLACED * len(walks) - 1e-9))
        def v(k, n, need, all_=False): return ("PASS" if (k == n if all_ else k >= need) else "FAIL") if n else "NOT TESTABLE"
        print(f"  {meth} ({'the HEADLINE reading: no baseline' if meth == 'J1b-z' else 'with the place baseline F1'}):")
        print(f"    strongest-board room, room walks called walking and named right: {sum(room_ok)}/{len(rw)} (needs {need_room}): {v(sum(room_ok), len(rw), need_room)}")
        print(f"    walks called walking: {sum(walking)}/{len(walks)} (needs {need_walk}): {v(sum(walking), len(walks), need_walk)}")
        print(f"      walking mark (amendment of about 10:10): {sum(walking)} of {len(walks)} called walking; the amended mark ({need_walk} of {len(walks)}) "
              f"{'met' if sum(walking) >= need_walk else 'not met'}; the replaced mark ({need_old} of {len(walks)}, at least 90 %) "
              f"{'would have been met' if sum(walking) >= need_old else 'would not have been met'}")
        print(f"    Empty tests without a false alarm (60-110 s): {len(fa) - sum(fa)}/{len(fa)} (needs all): {v(len(fa) - sum(fa), len(fa), 0, True)} | false alarms over every 50 s "
              f"window from 60 s of the Empty tests: {nfa} of {nw} ({100 * nfa / max(nw, 1):.1f} %, exact 95 % interval {100 * lo:.1f}-{100 * hi:.1f} %): THE NUMBER TO QUOTE for false alarms at a new place")
        print("    per step: " + "; ".join(f"{s} {R.truth(s)} -> {wcall[s][0][meth]}" + (f" ({wcall[s][1]})" if wcall[s][0][meth] == "walking" else "") for s in walks)
              + "; " + "; ".join(f"{s} Empty -> {ecall[s][0][meth]}" for s in empt))
        kr, kw, kf = marks(meth, keep=lambda s: (wloss.get(s, eloss.get(s, 0.0))) <= sns.SEC_LOSS)
        ka = [(c[meth] != "not present") for s in empt for c, l in eall[s] if l <= sns.SEC_LOSS]
        print(f"    secondary reading (steps or windows with a link above {100 * sns.SEC_LOSS:.0f} % loss left out; descriptive, no verdict): room {sum(kr)} of {len(kr)}; walking {sum(kw)} of {len(kw)}; "
              f"Empty tests without a false alarm {len(kf) - sum(kf)} of {len(kf)}; window false alarms {sum(ka)} of {len(ka)}")
        out.setdefault("F", {})[meth] = dict(room=sum(room_ok), n_room=len(rw), walking=sum(walking), n_walks=len(walks), empty_tests_clean=len(fa) - sum(fa), n_empty_tests=len(fa),
                                             window_false_alarms=nfa, windows=nw, interval=[lo, hi])
    print("  strongest board of every walk, whatever the activity call (secondary): " + ", ".join(f"{s} {R.truth(s)}->{wcall[s][1]}" for s in walks))
    # rule H
    if any(k == "F2" or k.startswith("F2|") for k in R.keymap):
        feats = h_features(R.side_p); cal = []
        for key in R.keys_of("F2"):
            ts, pv = feats.get(R.keymap[key], (np.array([]), np.zeros((0, 3))))
            if R.dry and "|" in key and len(ts): pv = pv[ts <= ts.min() + H_CAL_DRY_S]
            cal.append(pv)
        cal = np.vstack(cal) if cal else np.zeros((0, 3))
        allw = np.vstack([cal] + [feats[R.keymap[s]][1] for s in walks if R.keymap[s] in feats])
        print(f"  rule H (h = {H_RANK}; the page's place vector replayed at {PAGE_COMMIT[:7]}; each walk named by the majority of its 0.5 s windows in {F_WALK_WIN[0]:.0f}-{F_WALK_WIN[1]:.0f} s):")
        for name, ref in (("PRIMARY, ranks among the calibration walk's windows alone", cal), ("secondary, ranks among all walking windows of the place (no labels)", allw)):
            if not len(ref): print(f"    {name}: no reference windows: NOT TESTABLE"); continue
            right, per, said = [], {}, []
            for s in walks:
                ts, pv = feats.get(R.keymap[s], (np.array([]), np.zeros((0, 3)))); g = R.seg(s)
                m = (ts >= g["t_start"] + F_WALK_WIN[0]) & (ts <= g["t_start"] + F_WALK_WIN[1]) if len(ts) else np.zeros(0, bool)
                pred = Counter(rule_h(ref, pv[m])).most_common(1)[0][0] if m.any() else "no windows"
                right.append(pred == R.truth(s)); per.setdefault(R.truth(s), []).append(pred == R.truth(s)); said.append(f"{s} {R.truth(s)}->{pred}")
            need = int(np.ceil(F_H_MIN * len(right) - 1e-9)); ok = sum(right) >= need and all(sum(v) >= min(F_H_PER_PLACE, len(v)) for v in per.values())
            print(f"    {name} ({len(ref)} windows): {sum(right)}/{len(right)} walks right (needs {need}); per place " + ", ".join(f"{p} {sum(v)}/{len(v)}" for p, v in sorted(per.items()))
                  + f" (each needs {F_H_PER_PLACE} of 4): " + (("PASS" if ok else "FAIL") if name.startswith("PRIMARY") else "(no verdict)"))
            print("      " + ", ".join(said))
            out.setdefault("F", {})["H " + name.split(",")[0]] = dict(right=sum(right), n=len(right), per={p: [sum(v), len(v)] for p, v in per.items()})
    else:
        print("  rule H: no calibration walk (F2 lost): NOT TESTABLE")
    # descriptive: natural sitting with block A's measures, against the Empty tests (F10)
    def chunks(key):
        g = R.seg(key); dur = g["t_stop"] - g["t_start"]; o = []; a = sns.DROP_S
        while a + sns.CHUNK_S <= dur + 1e-6: o.append((a, a + sns.CHUNK_S)); a += sns.CHUNK_S
        if not o and R.dry and dur > sns.DROP_S + 20: o = [(sns.DROP_S, dur)]
        return o
    sits = [s for s in F_SITS if s in R.keymap]
    if sits and empt:
        print(f"  descriptive (F10, no pass mark): natural sitting against the Empty tests, block A's measures on {sns.CHUNK_S:.0f} s chunks from {sns.DROP_S:.0f} s")
        val = {s: [{tx: stats(R, s, tx, a, b) for tx in R.data[s]} for a, b in chunks(s)] for s in sits + empt}
        for key, nm in (("proj", "projection"), ("slow", "plain slow")):
            pos = [sns.best(c, key) for s in sits for c in val[s]]; neg = [sns.best(c, key) for s in empt for c in val[s]]
            print(f"    {nm}: sitting " + "; ".join(f"{s} " + ", ".join(f"{sns.best(c, key):+.3f}" for c in val[s]) for s in sits) + " | Empty " + "; ".join(f"{s} " + ", ".join(f"{sns.best(c, key):+.3f}" for c in val[s]) for s in empt)
                  + f" | AUC {sns.auc(pos, neg):.3f}")
        zr = np.random.default_rng(1)
        zc = {s: [float(np.nanmax([sns.zlink_arrays(*R.window(s, tx, a, b), zr, use_proj=True)[1] for tx in R.data[s]])) for a, b in chunks(s)] for s in sits + empt}
        print(f"    cold start (J1b-z on the projection, chunks at z > 5): sitting {sum(z > sns.J1_Z for s in sits for z in zc[s])}/{sum(len(zc[s]) for s in sits)}, "
              f"Empty {sum(z > sns.J1_Z for s in empt for z in zc[s])}/{sum(len(zc[s]) for s in empt)}")
        print("    room of a sitter (own board highest of 3, median projection over the chunks): " + "; ".join(
            f"{s} {R.seg(s)['place']}: {OWN_ROOM[max(val[s][0], key=lambda tx: np.nanmedian([c[tx]['proj'] for c in val[s]]))]}" for s in sits if val[s]))
        line = []
        for T in DETECT_T:
            det, fa = [], []
            for s in sits + empt:
                g = R.seg(s)
                if sns.DROP_S + T > g["t_stop"] - g["t_start"] + 1e-6: continue
                z = float(np.nanmax([sns.zlink_arrays(*R.window(s, tx, sns.DROP_S, sns.DROP_S + T), zr, use_proj=True)[1] for tx in R.data[s]])); (det if s in sits else fa).append(z > sns.J1_Z)
            line.append(f"{T:.0f} s: sitting {sum(det)}/{len(det)}, Empty {sum(fa)}/{len(fa)}")
        print("    time to detect (J1b-z on the projection over the first T s after the first 60 s): " + "; ".join(line))
    if walks:
        hw = [s for s in walks if R.truth(s) == "Hallway"]; rm = [s for s in walks if s not in hw]
        print("  descriptive (F11, no rule): each board's fast statistic (10-60 s), median over the shared-space walks against the room walks: " + "; ".join(
            f"{('orange', 'white', 'yellow')[tx - 1]} {np.nanmedian([wcall[s][2][tx]['fast'] for s in hw]) if hw else float('nan'):.3f} against {np.nanmedian([wcall[s][2][tx]['fast'] for s in rm]) if rm else float('nan'):.3f}"
            for tx in (1, 2, 3)))
    return wcall, ecall, thr


def loss_redo_pairs(R, thr, ratio):
    print("\n=== LOSS REDOS (the rule of about 09:20): every original recorded again for loss, next to its redo; the redo is the one scored")
    if not R.redos: print("  none"); return
    rng = np.random.default_rng(4)
    for st_, oid in sorted(R.redos.items()):
        line = []
        for key in (f"orig:{st_}", st_):
            g = R.seg(key); lo = ", ".join(f"TX{tx} {v.get('loss'):.0f} %" for tx, v in sorted((g.get("links") or {}).items()))
            if R.block == "E": said = "quiet-second shares " + ", ".join(f"{v:.2f}" for v, _ in scene_values(R, key, ratio))
            elif st_ in WALK_STEPS or st_ in F_EMPTIES:
                c, room, _ = f_call(R, key, *(F_EMPTY_WIN if st_ in F_EMPTIES else F_WALK_WIN), thr, rng); said = "; ".join(f"{m} {v}" for m, v in c.items()) + f"; strongest board {room}"
            else:
                st = {tx: stats(R, key, tx, sns.DROP_S, min(sns.DROP_S + sns.CHUNK_S, g["t_stop"] - g["t_start"])) for tx in R.data[key]}
                said = f"projection {sns.best(st, 'proj'):+.3f}; plain {sns.best(st, 'slow'):+.3f} (first chunk)"
            line.append(f"{'original' if key.startswith('orig:') else 'redo'} #{g['id']} (loss {lo}): {said}")
        print(f"  step {st_}: " + " | ".join(line))


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("E", "F"): print(__doc__); sys.exit(1)
    block, dry = args[0], "--dry-run-old-data" in args; jout = args[args.index("--json") + 1] if "--json" in args else None
    R = Run(block, args[1], dry)
    print("=" * 110)
    if dry: print("DRY RUN ON OLD DATA. NOT A RESULT. It only shows that the frozen code runs end to end.")
    print(f"Frozen analysis of block {block}: {R.side_p.name}")
    print("=" * 110)
    R.load(); out = {}
    rt = sns.rates_or_stop(R.data)
    print("packets a second per step and link, orange / white / yellow (median of 10 s counts; a stop above 150): " + "; ".join(f"{k} " + "/".join(f"{rt[k].get(tx, 0):.0f}" for tx in (1, 2, 3)) for k in rt))
    print("packet loss per step, orange / white / yellow (reported; the primary reading excludes nothing): " + "; ".join(
        f"{k} " + "/".join(f"{100 * (1 - len(R.data[k][tx][1]) / max(R.data[k][tx][1][-1] - R.data[k][tx][1][0] + 1, 1)):.0f}%" if tx in R.data[k] and len(R.data[k][tx][1]) > 1 else "none" for tx in (1, 2, 3))
        for k in R.keymap if not k.startswith("orig:")))
    if block == "E": _, ratio = score_E(R, out); loss_redo_pairs(R, None, ratio)
    else: _, _, thr = score_F(R, out); loss_redo_pairs(R, thr, None)
    for n in R.notes: print(f"note: {n}")
    if jout: Path(jout).write_text(json.dumps(out, default=float, indent=1))
    if dry: print("\nDRY RUN ON OLD DATA. NOT A RESULT.")


if __name__ == "__main__":
    main()

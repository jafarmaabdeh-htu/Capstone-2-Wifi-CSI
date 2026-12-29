"""FROZEN ANALYSIS of the next session, written 2026-12-22 before any recording of it exists.

It scores the session exactly as pre-registered in docs/results/2026-12-22_next_session_preregistration.md. The primary
numbers of the next session are whatever this file prints. Any later change to this file is a deviation and is listed
as such. Every cut, window, offset and exclusion is a named constant below, with the commit of the text it comes from.
The functions that compute the statistics are frozen copies (not imports) so that later edits elsewhere cannot change
them; rawwin (raw-file reader) and corrections (label corrections) are the only imports from the analysis folder.

Usage:
  ~/.venvs/csi-wifi/bin/python phase1/analysis/score_next_session.py STEP_MAP.json [--json OUT.json] [--dry-run-old-data]

STEP_MAP.json (written after the session from the page's segment list, before running this file):
  {"session": "phase1/data/<stamp>_session.json",
   "steps": {"2": <segment id>, "3": <id>, ..., "24": <id>,                (required: 2-9, 10-24)
             "9a": <id>,                                                     (option of 6d66eab)
             "G1": <id>, ..., "G9": <id>, "G_empty": <id>,                   (optional block G, all or none)
             "D_probe1": <id>, "D_probe2": <id>, "D_baseline": <id>, "D_sit": <id>, "D_lie": <id>, "D_empty": <id>,
             "D_probe3": <id>, "D_probe4": <id>,                             (optional block D, all or none)
             "D2_high_lie": <id>, "D2_high_empty": <id>, "D2_low_lie": <id>, "D2_low_empty": <id>,   (optional D2)
             "H1": <id or "9">, "H2": <id>, "H3": <id>},                    (optional block H, all or none)
   "lost": {"<plan step>": "why"},     recordings lost or cut short: the registered handling applies
   "extra": {"<segment id>": "why"}}   recorded segments that are not plan steps, each with its reason; an original that was
                                       recorded again under the loss redo rule is listed as "loss_redo <plan step>"
Segments replaced by a redo in <stamp>_session.corrections.json are left out (as everywhere), and its relabels apply.
A plan step neither mapped nor declared lost, a segment neither mapped nor declared extra, a mapped segment whose kind,
place, activity, truth or floor mark differs from the plan, or a segment mapped twice: the script STOPS with a message.

--dry-run-old-data: only to show that the code runs end to end on an old recording (2026-12-21). It allows a segment to
stand in for several steps, recordings shorter than registered (block A then uses 50 s chunks, printed), and a block G
order other than the registered one (printed as a warning). Its output is labelled DRY RUN and is not a result.
"""
import itertools, json, sys
from math import comb
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin, corrections

# ------------------------------------------------------------------------------------------------ registered constants
GOOD = np.array([i for i in range(108) if i != 26])      # 107 subcarriers, legacy k = +1 left out          (345f5fa, section 0)
LF = rawwin.LTF[GOOD]; KC = rawwin.K108[GOOD]            # per training field scaling                         (345f5fa, section 0)
FAST_PKTS, FAST_STEP, FAST_MIN_PAIRS = 200, 50, 30       # 2 s of consecutive packets, mean and trend removed   (345f5fa; code of 2026-12-22_j1_cold_start.py)
BLOCK_S, HIGHPASS_HZ = 0.25, 0.08                        # slow statistic: 4 Hz blocks, high-pass 0.08 Hz       (345f5fa)
COSINE_ORDERS = 3                                        # smooth projection, orders 1-3 per field              (345f5fa)
V1_WIN, V1_STEP, V1_K = 50.0, 5.0, 5.0                   # V1: median + 5 robust spreads of the baseline's 50 s windows every 5 s (345f5fa)
ROBUST = 1.4826                                          # robust spread = 1.4826 x MAD                         (345f5fa)
J1_NF, J1_NS, J1_Z = 100, 500, 5.0                       # J1b-z: 100 fast, 500 slow shuffles, a link fires at z > 5 (345f5fa; the night's J1 study had used 1000 slow shuffles)
WALK_FAST = 0.05                                         # walking if the best fast statistic is above 0.05    (345f5fa)
BOARD_ROOM = {1: "Room C", 2: "Room B", 3: "Room A"}     # orange, white, yellow                                (345f5fa)
DROP_S = 60.0                                            # person recordings and Empty tests lose their first 60 s (345f5fa; 779898a for nobody-home recordings)
CHUNK_S = 120.0                                          # 2-minute chunks                                      (345f5fa; d75bd4f)
A_AUC, A_ALPHA = 0.80, 0.05                              # block A pass: AUC >= 0.80 and permutation p < 0.05  (345f5fa; d75bd4f: best of 35; 6d66eab: top 3 of 70 with step 9a)
A_SIT, A_NOB, A_SIT_OPTION = ("3", "5", "6"), ("2", "4", "7", "9"), "9a"   # d75bd4f; 6d66eab
A_DETECT_T = (30.0, 60.0, 120.0, 300.0)                 # block A, time to detect (reported with it)            (345f5fa)
B_LIE, B_AUC = "8", 0.80                                 # block B, AUC without a permutation test              (345f5fa; d75bd4f)
C_WALKS = ("10", "12", "14", "17", "19", "21"); C_STANDS = ("11", "13", "15", "18", "20", "22"); C_EMPTIES = ("16", "23", "24")
C_WIN, C_EMPTY_WIN = (10.0, 60.0), (60.0, 110.0)         # person steps from 10 s (50 s); Empty tests 60-110 s (345f5fa; 779898a)
C_WALK_MIN, C_STAND_PRESENT_MIN, C_STAND_STILL_MIN, C_EMPTY_MIN, C_ROOM_MIN = 5, 5, 4, 3, 5   # (345f5fa)
G_ORDER = ("B1", "C3", "A2", "B3", "C1", "A3", "B2", "C2", "A1"); G_WIN = (10.0, 60.0)       # (645d138/345f5fa, block G item 1)
MARK_DIST = {"1": 0.5, "2": 1.75, "3": 3.7}             # floor marks 0.5 / 1.75 / 3.7 m                       (345f5fa)
G_ROOMS_ORDERED_MIN, G_RHO_MAX = 2, -0.6                # pass: ordered in 2 of 3 rooms and rank correlation <= -0.6 (345f5fa)
D_SIT, D_LINKS = "D_sit", (1, 2)                         # D pass: both sitting chunks above every nobody-home chunk on white or orange (projection) (345f5fa)
D_PROBES_BEFORE, D_PROBES_AFTER, D_PROBE_WIN = ("D_probe1", "D_probe2"), ("D_probe3", "D_probe4"), (10.0, 60.0)   # (182e161; window as in its resolution numbers)
D2_WIN = (60.0, 300.0)                                   # white's excess over the 4 minutes after the first 60 s, one-shot, no pass mark (83e4767; 182e161)
H_STEPS, H_WIN, H_FROM, H_AUC, H_ALPHA, H_LINK = ("H1", "H2", "H3"), 70.0, 60.0, 0.80, 0.05, 3   # yellow's plain slow, 70 s windows from 60 s (d142add)
H_SEC_WIN, H_SEC_STEP, H_SEC_PCT, H_PLANE_WIN = 20.0, 10.0, 95.0, 50.0                          # secondary, descriptive (d142add)
H_CAVEAT = ("H's windows come from one recording per condition, so they are not independent draws: the test compares two single "
            "recordings and is read as a description; its chance to pass is under one half even if the effect seen in the old recordings is real.")   # pre-registration, block H (added 2026-12-22 about 09:00)
HW_FILE = Path(__file__).parent / "frozen/hw_response_2026-12-22.json"                         # hardware response for the plane share (s5c (b))
TAUS = np.arange(-30e-9, 100.5e-9, 1e-9)
HW_STEPS, HW_CUT, HW_ROOM_MAX = ("15a", "22a"), 0.30, 1    # option of 2026-12-22 about 09:15: a Hallway walk per round of block C; called Hallway if
                                                        # orange's fast statistic over 10-60 s is above 0.30; pass: both Hallway walks, at most 1 of 6 room walks
LOSS_LIMIT = None                                        # PRIMARY reading: no packet-loss limit; nothing is excluded for loss; loss is reported
SEC_LOSS = 0.10   # SECONDARY reading only, descriptive, no verdicts (amendment of 2026-12-22 about 09:05, before any recording): a scored window or chunk
                  # is left out if any link lost more than 10 % of its packets over it: the page guard's number (D-036, LOSS_ON) applied over the
                  # scored span instead of over 3 s (the 3 s trigger would remove 17 % of 2026-12-21's Wi-Fi-off windows; this removes 0 %)
SECONDARY = []
REDO_LOSS = 10.0  # loss redo rule (amendment of 2026-12-22 about 09:20, before any recording): a step whose line in the page's Notes and events says
                  # 'TXn lost N % of packets' with N above 10 for any link is recorded again at once, at most once; the original goes into the step
                  # map's "extra" as "loss_redo <plan step>" and must have a link above 10 % in the sidecar's per-step "links" (the page's own count)

PLAN = {"2": dict(block="1", kind="baseline", length=600)}
PLAN.update({s: dict(block="A", kind="teach", place=p, act="sitting", length=600) for s, p in (("3", "Room A"), ("5", "Room B"), ("6", "Room C"))})
PLAN.update({s: dict(block="A", kind="test", truth="Empty", length=600) for s in ("4", "7")})
PLAN["8"] = dict(block="B", kind="teach", place="Room B", act="lying", length=600); PLAN["9"] = dict(block="B", kind="test", truth="Empty", length=600)
PLAN["9a"] = dict(block="A", kind="teach", place="Room A", act="sitting", length=600, group="9a")
for s, p, a in (("10", "Room A", "walking"), ("11", "Room B", "standing"), ("12", "Room C", "walking"), ("13", "Room A", "standing"), ("14", "Room B", "walking"),
                ("15", "Room C", "standing"), ("17", "Room C", "walking"), ("18", "Room A", "standing"), ("19", "Room B", "walking"), ("20", "Room C", "standing"),
                ("21", "Room A", "walking"), ("22", "Room B", "standing")):
    PLAN[s] = dict(block="C", kind="teach", place=p, act=a, length=120)
for s in C_EMPTIES: PLAN[s] = dict(block="C", kind="test", truth="Empty", length=120)
for i, mk in enumerate(G_ORDER): PLAN[f"G{i + 1}"] = dict(block="G", kind="teach", place=f"Room {mk[0]}", act="walking", mark=mk, length=60, group="G")
PLAN["G_empty"] = dict(block="G", kind="test", truth="Empty", length=300, group="G")
for s in D_PROBES_BEFORE + D_PROBES_AFTER: PLAN[s] = dict(block="D", kind="teach", place="Room B", act="standing", length=120, group="D")
PLAN.update({"D_baseline": dict(block="D", kind="baseline", length=600, group="D"), "D_sit": dict(block="D", kind="teach", place="Room B", act="sitting", length=300, group="D"),
             "D_lie": dict(block="D", kind="teach", place="Room B", act="lying", length=300, group="D"), "D_empty": dict(block="D", kind="test", truth="Empty", length=300, group="D")})
PLAN.update({"D2_high_lie": dict(block="D2", kind="teach", place="Room B", act="lying", length=300, group="D2"), "D2_high_empty": dict(block="D2", kind="test", truth="Empty", length=300, group="D2"),
             "D2_low_lie": dict(block="D2", kind="teach", place="Room B", act="lying", length=300, group="D2"), "D2_low_empty": dict(block="D2", kind="test", truth="Empty", length=300, group="D2")})
for s in H_STEPS: PLAN[s] = dict(block="H", kind="test", truth="Empty", length=420, group="H")
for s in HW_STEPS: PLAN[s] = dict(block="C option", kind="teach", place="Hallway", act="walking", length=120, group="HW")
REQUIRED = [s for s, p in PLAN.items() if "group" not in p]


def stop(msg):
    print(f"\nSTOP: {msg}\nNothing is scored. Fix the step map (or declare the step lost / the segment extra, with a reason) and run again.")
    sys.exit(2)


# ------------------------------------------------------------------------------------------------ frozen statistics
def perfield(csi):
    A = np.abs(csi[:, GOOD]).astype(np.float64); out = A.copy()
    for f in (0, 1):
        m = LF == f; out[:, m] = A[:, m] / np.maximum(A[:, m].mean(1, keepdims=True), 1e-9)
    return out


def fast_stat(amp, seq, L=FAST_PKTS, step=FAST_STEP):
    n = len(seq)
    if n < L: return np.nan
    st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64)
    X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True); den = np.maximum((tt ** 2).sum(1), 1e-9)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / den[:, None])[:, None, :]
    var = (X ** 2).mean(1); pair = (np.diff(seq[idx], axis=1) == 1).astype(np.float64); npair = pair.sum(1)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-1] * X[:, 1:]) / np.maximum(npair, 1)[:, None]
    r = (prod / np.maximum(var, 1e-12)).mean(1); r[npair < FAST_MIN_PAIRS] = np.nan
    return float(np.nanmedian(r)) if np.isfinite(r).any() else np.nan


def blocks(t, amp, a, b):
    bi = np.floor(t / BLOCK_S).astype(np.int64); sel = (bi >= int(np.ceil(a / BLOCK_S))) & (bi < int(np.floor(b / BLOCK_S)))
    if sel.sum() < 20: return np.zeros((0, amp.shape[1]))
    idx = bi[sel]; _, start = np.unique(idx, return_index=True)
    return np.add.reduceat(amp[sel], start, axis=0) / np.diff(np.append(start, len(idx)))[:, None]


def highpass(X):
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), BLOCK_S); F = np.fft.rfft(X, axis=0); F[f < HIGHPASS_HZ] = 0
    return np.fft.irfft(F, n=len(X), axis=0)


def lag1_mean(X):
    if len(X) < 20: return np.nan
    return float(np.mean((X[:-1] * X[1:]).sum(0) / np.maximum((X ** 2).sum(0), 1e-12)))


def cosine_basis(d=COSINE_ORDERS):
    cols = []
    for blk in (0, 1):
        m = LF == blk; kk = KC[m]; x = (kk - kk.min()) / (kk.max() - kk.min())
        for o in range(1, d + 1):
            v = np.zeros(len(GOOD)); v[m] = np.cos(np.pi * o * x); cols.append(v)
    Q, _ = np.linalg.qr(np.column_stack(cols)); return Q


B3 = cosine_basis()


def rob(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]; m = np.median(v); return m, ROBUST * np.median(np.abs(v - m))


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    return float(np.mean([(x > y) + 0.5 * (x == y) for x in pos for y in neg])) if len(pos) and len(neg) else np.nan


def perm_test(values, groups, pos_groups):
    """AUC of the chunks of pos_groups against the rest, and its permutation p over all labellings of whole recordings
    with the same number of positive recordings (ties counted, the observed labelling included)."""
    ug = sorted(set(groups)); k = len(pos_groups); values = np.asarray(values, float); groups = np.asarray(groups)
    def a_of(pg): m = np.isin(groups, list(pg)); return auc(values[m], values[~m])
    obs = a_of(pos_groups); allc = [a_of(c) for c in itertools.combinations(ug, k)]
    return obs, float(np.mean(np.array(allc) >= obs - 1e-12)), len(allc), sum(np.array(allc) > obs + 1e-12) + 1


# ------------------------------------------------------------------------------------------------ data
class Session:
    def __init__(self, map_path, dry):
        M = json.loads(Path(map_path).read_text()); self.dry = dry
        if "_draft" in M or "_to_confirm" in M: stop("this step map is an unconfirmed draft (draft_step_map.py): settle every item it lists, then run confirm_step_map.py")
        self.side_p = ROOT / M["session"]; self.side = json.loads(self.side_p.read_text())
        self.raw_p = self.side_p.with_name(self.side["raw_file"]) if self.side.get("raw_file") else self.side_p.with_name(self.side_p.name.replace("_session.json", "_session.csi.txt"))
        corr = corrections.load(self.side_p); self.rep = corrections.replaced(corr); relab = {}
        for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
        self.all_segs = {g["id"]: dict(g, **relab.get(g["id"], {})) for g in self.side["segments"] if not g.get("deleted") and g.get("t_start") is not None}
        self.segs = {k: v for k, v in self.all_segs.items() if k not in self.rep}
        self.steps = {str(k): v for k, v in M["steps"].items()}; self.lost = {str(k): v for k, v in M.get("lost", {}).items()}; self.extra = {int(k): v for k, v in M.get("extra", {}).items()}
        self.validate()

    def validate(self):
        notes = []
        for s in self.steps:
            if s not in PLAN: stop(f"step '{s}' is not a step of the registered plan")
        for s in REQUIRED:
            if s not in self.steps and s not in self.lost: stop(f"registered step {s} ({PLAN[s]['block']}) is neither mapped nor declared lost")
        for grp in ("9a", "G", "D", "D2", "H", "HW"):
            members = [s for s, p in PLAN.items() if p.get("group") == grp]; have = [s for s in members if s in self.steps or s in self.lost]
            if have and len(have) < len(members): stop(f"optional block {grp} is partly mapped ({', '.join(have)}); map all of its steps or none: {', '.join(members)}")
        used = {}
        for s, sid in self.steps.items():
            if s == "H1" and str(sid) == "9":
                sid = self.steps.get("9")
                if sid is None: stop("H1 is declared as step 9, but step 9 is not mapped")
            if not isinstance(sid, int): stop(f"step {s}: segment id must be a number, got {sid!r}")
            if sid not in self.segs: stop(f"step {s}: segment #{sid} does not exist (or was replaced by a redo, or is deleted)")
            if sid in used and not (s == "H1" and str(self.steps[s]) == "9") and not self.dry: stop(f"segment #{sid} is mapped twice ({used[sid]} and {s})")
            used.setdefault(sid, s)
            g = self.segs[sid]; p = PLAN[s]
            if g["kind"] != p["kind"]: stop(f"step {s} expects a {p['kind']}, segment #{sid} is a {g['kind']}")
            if p["kind"] == "teach" and (g.get("place") != p["place"] or g.get("activity") != p["act"]):
                stop(f"step {s} expects {p['place']} {p['act']}, segment #{sid} is {g.get('place')} {g.get('activity')}")
            if p["kind"] == "test" and g.get("truth") != p["truth"]: stop(f"step {s} expects a blind test with truth {p['truth']}, segment #{sid} has truth {g.get('truth')}")
            if p.get("mark") and g.get("mark") != p["mark"]: stop(f"step {s} expects floor mark {p['mark']}, segment #{sid} has {g.get('mark')}")
            dur = g["t_stop"] - g["t_start"]
            if dur < p["length"] - 2:
                (notes.append(f"step {s} (#{sid}) lasted {dur:.0f} s, registered {p['length']} s") if self.dry else notes.append(f"step {s} (#{sid}) cut short: {dur:.0f} s of {p['length']} s; the registered handling applies"))
            if s in H_STEPS and s != "H1" and s.lower() not in (g.get("note") or "").lower():
                notes.append(f"step {s} (#{sid}): its note does not say '{s}' (the map is taken as the statement)")
        self.redos = {}
        for oid, why in self.extra.items():
            if not str(why).startswith("loss_redo"): continue
            parts = str(why).split()
            if len(parts) != 2 or parts[1] not in self.steps: stop(f"segment #{oid}: a loss redo must name the plan step it was redone for, as \"loss_redo <step>\" with that step mapped")
            st_ = parts[1]
            if st_ in self.redos: stop(f"step {st_} has more than one original declared as loss_redo; the rule allows one redo per step")
            if oid not in self.all_segs: stop(f"loss redo original #{oid} does not exist")
            o = self.all_segs[oid]; r = self.seg(st_); pl = PLAN[st_]
            same = o["kind"] == pl["kind"] and (pl["kind"] != "teach" or (o.get("place") == pl["place"] and o.get("activity") == pl["act"])) and (pl["kind"] != "test" or o.get("truth") == pl["truth"])
            if not same: stop(f"loss redo original #{oid} is not a recording of step {st_}")
            lo = {tx: v.get("loss") for tx, v in (o.get("links") or {}).items()}
            if not any(v is not None and v > REDO_LOSS for v in lo.values()): stop(f"segment #{oid} is declared a loss redo of step {st_}, but no link lost more than {REDO_LOSS:.0f} % over it (sidecar: {lo})")
            if o["t_start"] >= r["t_start"]: stop(f"the redo of step {st_} (#{self.steps[st_]}) was recorded before its original #{oid}")
            self.redos[st_] = oid
        for sid in self.segs:
            if sid not in used and sid not in self.extra: stop(f"segment #{sid} ({self.segs[sid]['kind']}, {self.segs[sid].get('place')}, {self.segs[sid].get('activity')}) is neither a plan step nor declared extra")
        if "G" in [PLAN[s].get("group") for s in self.steps]:
            order = [self.segs[self.steps[f"G{i + 1}"]]["t_start"] for i in range(9)]
            if any(order[i] >= order[i + 1] for i in range(8)):
                (notes.append("block G: the circles were not recorded in the registered order (dry run: continued)") if self.dry else stop("block G: the circles were not recorded in the registered order B1, C3, A2, B3, C1, A3, B2, C2, A1"))
        self.notes = notes

    def seg(self, s):
        if s.startswith("orig:"): return self.all_segs[self.redos[s[5:]]]
        sid = self.steps.get(s)
        if s == "H1" and str(sid) == "9": sid = self.steps["9"]
        return self.segs[sid] if sid is not None else None

    def load(self):
        wins = []
        for s in list(self.steps) + [f"orig:{x}" for x in self.redos]:
            g = self.seg(s); wins.append((s, g["t_start"], g["t_stop"]))
        D = rawwin.load(self.raw_p, wins); self.data = {}; self.cplx = {}
        for s, _, _ in wins:
            self.data[s] = {}
            for tx, (t, seq, csi) in D.get(s, {}).items():
                o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], csi[o]
                keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
                ok = (np.abs(csi[:, GOOD][:, LF == 0]).mean(1) > 0) & (np.abs(csi[:, GOOD][:, LF == 1]).mean(1) > 0)
                self.data[s][tx] = (t[ok], seq[ok], perfield(csi[ok]))
                if s in H_STEPS or (s == "9" and str(self.steps.get("H1")) == "9"): self.cplx.setdefault(s, {})[tx] = csi[ok]
        del D

    def window(self, s, tx, a, b):
        """packets of plan step s, link tx, between a and b seconds after the step's start"""
        g = self.seg(s); t, seq, amp = self.data[s][tx]; t0 = g["t_start"]; i, j = np.searchsorted(t, [t0 + a, t0 + b])
        return t[i:j], seq[i:j], amp[i:j], t0 + a, t0 + b

    def loss(self, s, tx):
        t, seq, _ = self.data[s].get(tx, (None, np.array([0]), None)); return float(1 - len(seq) / max(seq[-1] - seq[0] + 1, 1)) if len(seq) > 1 else np.nan


def link_stats(S, s, tx, a, b, proj=True):
    t, seq, amp, A, B = S.window(s, tx, a, b)
    if len(t) < FAST_PKTS: return dict(fast=np.nan, slow=np.nan, proj=np.nan)
    X = blocks(t, amp, A, B); out = dict(fast=fast_stat(amp, seq), slow=lag1_mean(highpass(X)) if len(X) >= 20 else np.nan)
    out["proj"] = lag1_mean(highpass(X @ B3)) if proj and len(X) >= 20 else np.nan
    return out


def zlink_arrays(t, seq, amp, A, B, rng, use_proj=False):
    """J1b-z of one link's window [A, B): (z fast, z slow); with use_proj the slow part is computed on the projection."""
    if len(t) < FAST_PKTS: return np.nan, np.nan
    zf = np.nan
    if not use_proj:
        f = fast_stat(amp, seq); fsh = [fast_stat(amp[rng.permutation(len(amp))], seq) for _ in range(J1_NF)]; m, sd = rob(fsh); zf = (f - m) / max(sd, 1e-9)
    X = blocks(t, amp, A, B)
    if use_proj: X = X @ B3
    if len(X) < 20: return zf, np.nan
    v = lag1_mean(highpass(X)); ssh = [lag1_mean(highpass(X[rng.permutation(len(X))])) for _ in range(J1_NS)]; m, sd = rob(ssh)
    return zf, (v - m) / max(sd, 1e-9)


def zlink(S, s, tx, a, b, rng, use_proj=False):
    t, seq, amp, A, B = S.window(s, tx, a, b); return zlink_arrays(t, seq, amp, A, B, rng, use_proj)


def v1_thresholds(fast_vals, slow_vals):
    """V1: median + 5 robust spreads of the baseline windows' best-of-3 fast and slow values"""
    (fm, fs), (sm, ss) = rob(fast_vals), rob(slow_vals); return fm + V1_K * fs, sm + V1_K * ss


def best(d, key): v = [x[key] for x in d.values() if np.isfinite(x[key])]; return max(v) if v else np.nan


RATE_STOP = 150.0  # seatbelt (amendment of 2026-12-22 about 10:55, before any recording): a link above 150 packets a second in a registered step stops the scorer


def rates_or_stop(data, durations=None):
    """each link's measured rate per step (the median of its packets per 10 s); STOP if any is above RATE_STOP. The remedy is
    registered (thin that link to every second packet, even sequence numbers, before any measure; list it as a deviation);
    the scorer does not thin by itself."""
    out = {}
    for s, links in data.items():
        out[s] = {}
        for tx, v in links.items():
            t = np.sort(np.asarray(v[0], float))
            if len(t) < 2: out[s][tx] = 0.0; continue
            edges = np.arange(t[0], t[-1] + 1e-9, 10.0)
            r = (len(t) / max(t[-1] - t[0], 1e-9)) if len(edges) < 3 else float(np.median(np.histogram(t, bins=edges)[0]) / 10.0)
            out[s][tx] = r
            if r > RATE_STOP: stop(f"link TX{tx} ran at {r:.0f} packets a second in step {s} (above {RATE_STOP:.0f}). The registered remedy: thin that link to every second "
                                   f"packet (even sequence numbers, S20's thinning) before any measure and list the step as a deviation; this scorer does not thin by itself")
    return out


def span_loss(S, s, a, b):
    """the largest share of packets lost by any link over [a, b) seconds after step s's start (from sequence numbers)"""
    worst = 0.0
    for tx in (1, 2, 3):
        if tx not in S.data[s]: return 1.0
        _, seq, _, _, _ = S.window(s, tx, a, b)
        if len(seq) < 2: return 1.0
        worst = max(worst, 1 - len(seq) / max(seq[-1] - seq[0] + 1, 1))
    return float(worst)


def sec(line): SECONDARY.append(line)


def chunks_of(S, s, chunk):
    g = S.seg(s); dur = g["t_stop"] - g["t_start"]; out = []; a = DROP_S
    while a + chunk <= dur + 1e-6: out.append((a, a + chunk)); a += chunk
    return out


# ------------------------------------------------------------------------------------------------ blocks
def block_A(S, R, chunk):
    print("\n=== BLOCK A, natural sitting (confirmatory; projection primary, plain secondary)")
    sit = [s for s in A_SIT + ((A_SIT_OPTION,) if A_SIT_OPTION in S.steps else ()) if s in S.steps]; nob = [s for s in A_NOB if s in S.steps]
    lost = [s for s in A_SIT + A_NOB + ((A_SIT_OPTION,) if A_SIT_OPTION in S.steps or A_SIT_OPTION in S.lost else ()) if s in S.lost]
    if lost: print(f"  lost or cut short (declared): {', '.join(f'step {s} ({S.lost[s]})' for s in lost)}")
    vals = {"proj": [], "slow": []}; grp = []; per = {}; spans = []
    for s in sit + nob:
        cs = chunks_of(S, s, chunk)
        if not cs: print(f"  step {s}: no {chunk:.0f} s chunk fits after the first {DROP_S:.0f} s; left out"); continue
        for a, b in cs:
            st = {tx: link_stats(S, s, tx, a, b) for tx in S.data[s]}; per.setdefault(s, []).append(st)
            vals["proj"].append(best(st, "proj")); vals["slow"].append(best(st, "slow")); grp.append(s); spans.append((s, a, b, span_loss(S, s, a, b)))
    sit_in = [s for s in sit if s in grp]; nob_in = [s for s in nob if s in grp]; nrec = len(sit_in) + len(nob_in)
    nlab = comb(nrec, len(sit_in)) if sit_in and nob_in else 0; pmin = 1 / nlab if nlab else np.nan
    print(f"  recordings: sitting {', '.join(sit_in)}; nobody home {', '.join(nob_in)}; chunks of {chunk:.0f} s from {DROP_S:.0f} s: sitting {sum(g in sit_in for g in grp)}, nobody home {sum(g in nob_in for g in grp)}")
    print(f"  labellings {nlab}; smallest possible p {pmin:.3f}")
    res = {}
    for key, name in (("proj", "PRIMARY, smooth projection"), ("slow", "secondary, plain slow statistic")):
        if not nlab: print(f"  {name}: not testable (no sitting or no nobody-home chunks)"); continue
        obs, p, n, rank = perm_test(vals[key], grp, sit_in)
        passed = (p < A_ALPHA) and (obs >= A_AUC); testable = pmin < A_ALPHA
        verdict = ("PASS" if passed else "FAIL") if testable else "NOT TESTABLE (the smallest possible p is not below 0.05)"
        print(f"  {name}: AUC {obs:.3f}; permutation p {p:.3f} (observed labelling ranks {rank} of {n}); pass needs p < {A_ALPHA} and AUC >= {A_AUC}: {verdict}")
        print("     chunk values: " + "; ".join(f"step {s} " + ", ".join(f"{v:+.3f}" for v, g in zip(vals[key], grp) if g == s) for s in sit_in + nob_in))
        res[key] = dict(auc=obs, p=p, n_labellings=n, rank=rank, verdict=verdict)
    # reported with it: cold-start counts on the projection, room of a sitter, time to detect
    rng = np.random.default_rng(1)
    zc = {}
    for s in sit_in + nob_in:
        zc[s] = [float(np.nanmax([zlink(S, s, tx, a, b, rng, use_proj=True)[1] for tx in S.data[s]])) for a, b in chunks_of(S, s, chunk)]
    print("  reported with it, cold start (J1b-z on the projection, chunks at z > 5): sitting " + f"{sum(z > J1_Z for s in sit_in for z in zc[s])}/{sum(len(zc[s]) for s in sit_in)}"
          + f", nobody home {sum(z > J1_Z for s in nob_in for z in zc[s])}/{sum(len(zc[s]) for s in nob_in)}")
    room = []
    for s in sit_in:
        med = {tx: np.nanmedian([c[tx]["proj"] for c in per[s]]) for tx in per[s][0]}; top = max(med, key=med.get); room.append((s, S.seg(s)["place"], BOARD_ROOM[top]))
    print("  reported with it, room of a sitter (own board highest of 3, median projection over the chunks): " + "; ".join(f"step {s} {p}: {r}" + (" right" if p == r else " wrong") for s, p, r in room))
    line = []
    for T in A_DETECT_T:
        det = []; fa = []
        for s in sit_in + nob_in:
            g = S.seg(s)
            if DROP_S + T > g["t_stop"] - g["t_start"] + 1e-6: continue
            z = float(np.nanmax([zlink(S, s, tx, DROP_S, DROP_S + T, rng, use_proj=True)[1] for tx in S.data[s]])); (det if s in sit_in else fa).append(z > J1_Z)
        line.append(f"{T:.0f} s: sitting {sum(det)}/{len(det)}, nobody home {sum(fa)}/{len(fa)}")
    print("  reported with it, time to detect (J1b-z on the projection over the first T s after the first 60 s): " + "; ".join(line))
    R["A"] = dict(res=res, recordings=dict(sitting=sit_in, nobody=nob_in), room=room)
    keep = [l <= SEC_LOSS for (_, _, _, l) in spans]; gone = [f"step {s_} {a_:.0f}-{b_:.0f} s ({100 * l:.0f} %)" for (s_, a_, b_, l), k in zip(spans, keep) if not k]
    line = f"block A: chunks kept {sum(keep)} of {len(keep)}" + (f"; removed: {', '.join(gone)}" if gone else "; none removed")
    for key in ("proj", "slow"):
        pos = [v for v, g, k in zip(vals[key], grp, keep) if k and g in sit_in]; neg = [v for v, g, k in zip(vals[key], grp, keep) if k and g in nob_in]
        line += f"; {'projection' if key == 'proj' else 'plain'} AUC {auc(pos, neg):.3f} (descriptive, no p value)"
    sec(line)
    return vals, grp, nob_in, spans


def block_B(S, R, chunk, vals, grp, nob_in, spans):
    print("\n=== BLOCK B, natural lying in Room B (prediction: no separation; AUC >= 0.80 would count as new)")
    if B_LIE in S.lost or B_LIE not in S.steps: print(f"  step {B_LIE} lost: not scored"); return
    lv = {"proj": [], "slow": []}; lk = []
    for a, b in chunks_of(S, B_LIE, chunk):
        st = {tx: link_stats(S, B_LIE, tx, a, b) for tx in S.data[B_LIE]}; lv["proj"].append(best(st, "proj")); lv["slow"].append(best(st, "slow")); lk.append(span_loss(S, B_LIE, a, b) <= SEC_LOSS)
    for key, name in (("proj", "smooth projection"), ("slow", "plain slow statistic")):
        nv = [v for v, g in zip(vals[key], grp) if g in nob_in]; a_ = auc(lv[key], nv)
        print(f"  {name}: lying chunks " + ", ".join(f"{v:+.3f}" for v in lv[key]) + f"; AUC against the {len(nv)} nobody-home chunks {a_:.3f}: {'NEW (AUC >= 0.80)' if a_ >= B_AUC else 'no separation, as predicted'}")
    R["B"] = {k: auc(lv[k], [v for v, g in zip(vals[k], grp) if g in nob_in]) for k in lv}
    nk = [l <= SEC_LOSS for (_, _, _, l) in spans]
    sec(f"block B: lying chunks kept {sum(lk)} of {len(lk)}, nobody-home chunks kept {sum(k for k, g in zip(nk, grp) if g in nob_in)} of {sum(g in nob_in for g in grp)}; " + "; ".join(
        f"{'projection' if k_ == 'proj' else 'plain'} AUC {auc([v for v, k in zip(lv[k_], lk) if k], [v for v, g, k in zip(vals[k_], grp, nk) if k and g in nob_in]):.3f}" for k_ in lv) + " (descriptive)")


def block_C(S, R):
    print("\n=== BLOCK C, the frozen activity rule and the room of a walker (judged twice: V1 with the baseline, J1b-z without)")
    rng = np.random.default_rng(2)
    # V1 thresholds from the baseline (step 2): 50 s windows every 5 s from the first 60 s on, best of 3 links
    g2 = S.seg("2"); dur = g2["t_stop"] - g2["t_start"]; F, Sl = [], []
    for a in np.arange(DROP_S, dur - V1_WIN + 1e-6, V1_STEP):
        st = {tx: link_stats(S, "2", tx, a, a + V1_WIN, proj=False) for tx in S.data["2"]}; F.append(best(st, "fast")); Sl.append(best(st, "slow"))
    thr_f, thr_s = v1_thresholds(F, Sl)
    print(f"  V1 thresholds from step 2 ({len(F)} windows): fast {thr_f:+.4f}, slow {thr_s:+.4f}")
    rows = {}
    for s in C_WALKS + C_STANDS + C_EMPTIES:
        if s in S.lost: rows[s] = None; continue
        a, b = C_EMPTY_WIN if s in C_EMPTIES else C_WIN
        st = {tx: link_stats(S, s, tx, a, b, proj=False) for tx in S.data[s]}; z = {tx: zlink(S, s, tx, a, b, rng) for tx in S.data[s]}
        bf, bs = best(st, "fast"), best(st, "slow")
        pres = {"V1": (bf > thr_f) or (bs > thr_s), "J1b-z": any((zf > J1_Z) or (zs > J1_Z) for zf, zs in z.values())}
        room = BOARD_ROOM[max(st, key=lambda tx: st[tx]["fast"] if np.isfinite(st[tx]["fast"]) else -np.inf)]
        rows[s] = dict(st=st, bf=bf, bs=bs, pres=pres, room=room, loss={tx: S.loss(s, tx) for tx in S.data[s]}, wloss=span_loss(S, s, a, b))
    for meth in ("V1", "J1b-z"):
        call = {s: (None if r is None else ("not present" if not r["pres"][meth] else ("walking" if r["bf"] > WALK_FAST else "still"))) for s, r in rows.items()}
        w = [call[s] == "walking" for s in C_WALKS if call[s] is not None]; sp = [call[s] in ("walking", "still") for s in C_STANDS if call[s] is not None]
        ss_ = [call[s] == "still" for s in C_STANDS if call[s] is not None]; em = [call[s] == "not present" for s in C_EMPTIES if call[s] is not None]
        rm = [call[s] == "walking" and rows[s]["room"] == S.seg(s)["place"] for s in C_WALKS if call[s] is not None]
        def mark(k, n, need): return f"{k}/{n} (needs {need}): " + ("PASS" if k >= need and n >= need else ("FAIL" if n >= need else "NOT TESTABLE (steps lost)"))
        print(f"  {meth}: walks called walking {mark(sum(w), len(w), C_WALK_MIN)}; standing present {mark(sum(sp), len(sp), C_STAND_PRESENT_MIN)}; standing called still {mark(sum(ss_), len(ss_), C_STAND_STILL_MIN)}; "
              f"Empty tests called resting or empty {mark(sum(em), len(em), C_EMPTY_MIN)}")
        k = sum(rm); pbin = sum(comb(6, i) * (1 / 3) ** i * (2 / 3) ** (6 - i) for i in range(k, 7))
        print(f"        room (strongest board, walks called walking): {mark(k, len(rm), C_ROOM_MIN)}; binomial p against 1/3 {pbin:.3f}")
        print("        per step: " + "; ".join(f"{s} {S.seg(s)['place'] if s not in C_EMPTIES else 'Empty'} {S.seg(s)['activity'] if s not in C_EMPTIES else ''}".strip() + f" -> {call[s]}" + (f" ({rows[s]['room']})" if call[s] == "walking" else "") for s in C_WALKS + C_STANDS + C_EMPTIES if call[s] is not None))
        R.setdefault("C", {})[meth] = dict(walks=sum(w), stand_present=sum(sp), stand_still=sum(ss_), empty=sum(em), room=sum(rm))
        kp = {s_: (r is not None and r["wloss"] <= SEC_LOSS) for s_, r in rows.items()}
        gone = [f"step {s_} ({100 * rows[s_]['wloss']:.0f} %)" for s_ in rows if rows[s_] is not None and not kp[s_]]
        sec(f"block C, {meth}: walks called walking {sum(call[s_] == 'walking' for s_ in C_WALKS if kp[s_])} of {sum(kp[s_] for s_ in C_WALKS)}; standing present "
            f"{sum(call[s_] in ('walking', 'still') for s_ in C_STANDS if kp[s_])} of {sum(kp[s_] for s_ in C_STANDS)}; standing called still {sum(call[s_] == 'still' for s_ in C_STANDS if kp[s_])} of {sum(kp[s_] for s_ in C_STANDS)}; "
            f"Empty tests not present {sum(call[s_] == 'not present' for s_ in C_EMPTIES if kp[s_])} of {sum(kp[s_] for s_ in C_EMPTIES)}; room {sum(call[s_] == 'walking' and rows[s_]['room'] == S.seg(s_)['place'] for s_ in C_WALKS if kp[s_])} of {sum(kp[s_] for s_ in C_WALKS)}"
            + (f"; removed: {', '.join(gone)}" if gone else "; none removed"))
    print("  room of every walk by the strongest board, whatever the activity call (secondary): " + ", ".join(f"{s} {S.seg(s)['place']}->{rows[s]['room']}" for s in C_WALKS if rows[s] is not None))
    print("  not computed here (reported next to block C by their own scripts): H (2026-12-22_h_labelfree_room.py) and the installed pooled model (D-040)")
    lossy = [(s, tx, v) for s, r in rows.items() if r for tx, v in r["loss"].items() if np.isfinite(v) and v > 0.05]
    print("  packet loss above 5 % in a scored step (reported; no loss limit is registered, nothing excluded): " + (", ".join(f"step {s} TX{tx} {100 * v:.0f} %" for s, tx, v in lossy) or "none"))
    return thr_f, thr_s


def loss_redos(S, R, chunk, thr):
    print("\n=== LOSS REDOS (the rule of about 09:20): every original recorded again for loss, next to its redo; the redo is the one scored")
    if not S.redos: print("  none"); return
    rng = np.random.default_rng(4)
    for st_, oid in sorted(S.redos.items()):
        line = []
        for key in (f"orig:{st_}", st_):
            g = S.seg(key); lo = ", ".join(f"TX{tx} {v.get('loss'):.0f} %" for tx, v in sorted((g.get('links') or {}).items()))
            if st_ in C_WALKS + C_STANDS + C_EMPTIES:
                a, b = C_EMPTY_WIN if st_ in C_EMPTIES else C_WIN; stt = {tx: link_stats(S, key, tx, a, b, proj=False) for tx in S.data[key]}; z = {tx: zlink(S, key, tx, a, b, rng) for tx in S.data[key]}
                bf, bs = best(stt, 'fast'), best(stt, 'slow'); calls = []
                for meth, pres in (("V1", (bf > thr[0]) or (bs > thr[1])), ("J1b-z", any((zf > J1_Z) or (zs > J1_Z) for zf, zs in z.values()))):
                    calls.append(f"{meth} {'not present' if not pres else ('walking' if bf > WALK_FAST else 'still')}")
                said = "; ".join(calls)
            else:
                cs = chunks_of(S, key, chunk) or [(DROP_S, g['t_stop'] - g['t_start'])]; stt = [{tx: link_stats(S, key, tx, a, b) for tx in S.data[key]} for a, b in cs]
                said = "projection " + ", ".join(f"{best(c, 'proj'):+.3f}" for c in stt) + "; plain " + ", ".join(f"{best(c, 'slow'):+.3f}" for c in stt)
            line.append(f"{'original' if key.startswith('orig:') else 'redo'} #{g['id']} (loss {lo}): {said}")
        print(f"  step {st_}: " + " | ".join(line))


def block_HW(S, R):
    if "15a" not in S.steps: print("\n=== HALLWAY OPTION (15a, 22a): not recorded"); return
    print(f"\n=== HALLWAY OPTION: a walk is called Hallway if orange's fast statistic over 10-60 s is above {HW_CUT}")
    called = {}
    for s_ in HW_STEPS + C_WALKS:
        if s_ not in S.steps: continue
        f = link_stats(S, s_, 1, *C_WIN, proj=False)["fast"]; called[s_] = (f > HW_CUT, f, span_loss(S, s_, *C_WIN))
    hw = [called[s_][0] for s_ in HW_STEPS if s_ in called]; rm = [called[s_][0] for s_ in C_WALKS if s_ in called]
    ok = len(hw) == 2 and all(hw) and sum(rm) <= HW_ROOM_MAX
    print("  " + "; ".join(f"{s_} {S.seg(s_)['place']}: orange fast {called[s_][1]:+.3f} -> {'Hallway' if called[s_][0] else 'not Hallway'}" for s_ in HW_STEPS + C_WALKS if s_ in called))
    print(f"  Hallway walks called Hallway {sum(hw)} of {len(hw)} (needs 2), room walks called Hallway {sum(rm)} of {len(rm)} (at most {HW_ROOM_MAX}): {'PASS' if ok else 'FAIL'}")
    print("  reported next to it, not computed here: the label-free rank rule H (2026-12-22_h_labelfree_room.py). The rule also fires near the receiver (the Entrance).")
    keep = {s_: v[2] <= SEC_LOSS for s_, v in called.items()}
    sec(f"Hallway option: Hallway walks called Hallway {sum(called[s_][0] for s_ in HW_STEPS if s_ in called and keep[s_])} of {sum(keep[s_] for s_ in HW_STEPS if s_ in called)}, "
        f"room walks called Hallway {sum(called[s_][0] for s_ in C_WALKS if s_ in called and keep[s_])} of {sum(keep[s_] for s_ in C_WALKS if s_ in called)} (descriptive)")
    R["HW"] = dict(hallway=sum(hw), rooms=sum(rm), passed=ok)


def nobody_vs_lying(S, R, chunk):
    print("\n=== Amendment 779898a (4), descriptive: each nobody-home recording's plain slow statistic per link against the lying recording (step 8)")
    if B_LIE not in S.steps: print("  step 8 lost: not computed"); return
    ly = {tx: [link_stats(S, B_LIE, tx, a, b, proj=False)["slow"] for a, b in chunks_of(S, B_LIE, chunk)] for tx in S.data[B_LIE]}
    for s in [x for x in ("2", "4", "7", "9", "16", "23", "24") if x in S.steps]:
        g = S.seg(s); cs = chunks_of(S, s, chunk) or [(DROP_S, g["t_stop"] - g["t_start"])]
        line = []
        for tx in sorted(S.data[s]):
            v = [link_stats(S, s, tx, a, b, proj=False)["slow"] for a, b in cs]; line.append(f"{('orange', 'white', 'yellow')[tx - 1]} {np.nanmedian(v):+.3f} (lying {np.nanmedian(ly[tx]):+.3f}, AUC {auc(v, ly[tx]):.2f})")
        print(f"  step {s} (note: {g.get('note') or '-'}): " + "; ".join(line))


def block_G(S, R):
    if "G1" not in S.steps: print("\n=== BLOCK G: not recorded (optional)"); return
    print("\n=== BLOCK G, small circles round 2 (own board's fast statistic)")
    phi = {}
    for i, mk in enumerate(G_ORDER):
        s = f"G{i + 1}"; g = S.seg(s); own = {v: k for k, v in BOARD_ROOM.items()}[f"Room {mk[0]}"]
        b = min(G_WIN[1], g["t_stop"] - g["t_start"]); phi[mk] = link_stats(S, s, own, G_WIN[0], b, proj=False)["fast"]; gl = span_loss(S, s, G_WIN[0], b)
        if gl > SEC_LOSS: phi.setdefault("_gone", []).append(f"{mk} ({100 * gl:.0f} %)")
    ordered = 0
    for r in "ABC":
        v = [phi[f"{r}{n}"] for n in "123"]; o = v[0] > v[1] > v[2]; ordered += o
        print(f"  Room {r}: " + " / ".join(f"{x:+.3f}" for x in v) + f" at 0.5 / 1.75 / 3.7 m: {'ordered' if o else 'not ordered'}")
    d = np.array([MARK_DIST[mk[1]] for mk in G_ORDER]); v = np.array([phi[mk] for mk in G_ORDER])
    rho = float(np.corrcoef(np.argsort(np.argsort(d)), np.argsort(np.argsort(v)))[0, 1])
    ok = ordered >= G_ROOMS_ORDERED_MIN and rho <= G_RHO_MAX
    print(f"  ordered in {ordered} of 3 rooms (needs {G_ROOMS_ORDERED_MIN}); rank correlation with distance over the 9 circles {rho:+.2f} (needs {G_RHO_MAX} or lower): {'PASS' if ok else 'FAIL'}")
    R["G"] = dict(ordered=ordered, rho=rho, passed=ok)
    gone = phi.get("_gone", []); kept = [mk for mk in G_ORDER if not any(x.startswith(mk) for x in gone)]
    if len(kept) >= 3:
        dk = np.array([MARK_DIST[mk[1]] for mk in kept]); vk = np.array([phi[mk] for mk in kept]); rk = float(np.corrcoef(np.argsort(np.argsort(dk)), np.argsort(np.argsort(vk)))[0, 1])
    else: rk = float('nan')
    sec(f"block G: circles kept {len(kept)} of 9; rank correlation over the kept circles {rk:+.2f}" + (f"; removed: {', '.join(gone)}" if gone else "; none removed") + " (descriptive)")


def block_D(S, R, chunk, vals_nob_pool):
    if "D_sit" not in S.steps: print("\n=== BLOCK D: not recorded (optional)"); return
    print("\n=== BLOCK D, Room B layout")
    sc = [{tx: link_stats(S, D_SIT, tx, a, b) for tx in S.data[D_SIT]} for a, b in chunks_of(S, D_SIT, chunk)]
    ok = any(len(sc) >= 2 and all(c[tx]["proj"] > max(vals_nob_pool[tx]) for c in sc) for tx in D_LINKS)
    print("  sitting chunks (projection, white / orange): " + "; ".join(f"{c[2]['proj']:+.3f} / {c[1]['proj']:+.3f}" for c in sc) + f"; highest nobody-home chunk white {max(vals_nob_pool[2]):+.3f}, orange {max(vals_nob_pool[1]):+.3f}")
    print(f"  pass (both sitting chunks above every nobody-home chunk on white or orange): {'PASS' if ok else 'FAIL'}")
    dl = [span_loss(S, D_SIT, a, b) for a, b in chunks_of(S, D_SIT, chunk)]
    sec(f"block D: sitting chunks kept {sum(l <= SEC_LOSS for l in dl)} of {len(dl)} (loss " + ", ".join(f'{100 * l:.0f} %' for l in dl) + "); the nobody-home pool is not filtered here (descriptive)")
    mdb = lambda r: 10 * np.log10(max(r, 1e-4) / max(1 - r, 1e-4))
    for tx in (2, 1):
        bef = [mdb(link_stats(S, s, tx, *D_PROBE_WIN, proj=False)["slow"]) for s in D_PROBES_BEFORE]; aft = [mdb(link_stats(S, s, tx, *D_PROBE_WIN, proj=False)["slow"]) for s in D_PROBES_AFTER]
        print(f"  standing probes, {('orange', 'white')[tx - 1]}: m before {', '.join(f'{x:+.1f}' for x in bef)} dB, after {', '.join(f'{x:+.1f}' for x in aft)} dB; gain {np.mean(aft) - np.mean(bef):+.1f} dB (SD about 4 dB)")


def block_D2(S, R):
    if "D2_high_lie" not in S.steps: print("\n=== BLOCK D2: not recorded (optional)"); return
    print("\n=== BLOCK D2, a high board for lying (one-shot, no pass mark)")
    mdb = lambda r: 10 * np.log10(max(r, 1e-4) / max(1 - r, 1e-4))
    for h in ("high", "low"):
        lie = link_stats(S, f"D2_{h}_lie", 2, *D2_WIN, proj=False)["slow"]; emp = link_stats(S, f"D2_{h}_empty", 2, *D2_WIN, proj=False)["slow"]
        print(f"  white {h}: lying {lie:+.3f}, Empty {emp:+.3f}; excess {mdb(lie) - mdb(emp):+.1f} dB")
        sec(f"block D2, white {h}: window loss lying {100 * span_loss(S, f'D2_{h}_lie', *D2_WIN):.0f} %, Empty {100 * span_loss(S, f'D2_{h}_empty', *D2_WIN):.0f} % (descriptive)")


def block_H(S, R):
    if "H2" not in S.steps: print("\n=== BLOCK H: not recorded (optional)"); return
    print("\n=== BLOCK H, a person one floor up (primary: yellow's plain slow statistic, 70 s windows from 60 s)")
    def wins(s):
        g = S.seg(s); dur = g["t_stop"] - g["t_start"]; a = H_FROM; out = []
        while a + H_WIN <= dur + 1e-6: out.append(link_stats(S, s, H_LINK, a, a + H_WIN, proj=False)["slow"]); a += H_WIN
        return out
    w = {s: wins(s) for s in H_STEPS}
    for s in H_STEPS: print(f"  {s}: " + ", ".join(f"{v:+.3f}" for v in w[s]))
    for s in ("H2", "H3"):
        vals = w[s] + w["H1"]; groups = [f"{s}{i}" for i in range(len(w[s]))] + [f"H1_{i}" for i in range(len(w["H1"]))]
        obs, p, n, rank = perm_test(vals, groups, [f"{s}{i}" for i in range(len(w[s]))]); pmin = 1 / n
        verdict = ("PASS" if (p < H_ALPHA and obs >= H_AUC) else "FAIL") if pmin < H_ALPHA else "NOT TESTABLE"
        print(f"  {s} against H1 (windows as units): AUC {obs:.3f}, exact p {p:.3f} ({n} labellings, smallest {pmin:.3f}): {verdict}")
        print("     " + H_CAVEAT)
        R.setdefault("H", {})[s] = dict(auc=obs, p=p, verdict=verdict)
        kk = {x: [span_loss(S, x, a, a + H_WIN) <= SEC_LOSS for a in np.arange(H_FROM, S.seg(x)['t_stop'] - S.seg(x)['t_start'] - H_WIN + 1e-6, H_WIN)] for x in (s, 'H1')}
        pv = [v for v, k in zip(w[s], kk[s]) if k]; nv = [v for v, k in zip(w['H1'], kk['H1']) if k]
        sec(f"block H, {s} against H1: windows kept {len(pv)} of {len(w[s])} and {len(nv)} of {len(w['H1'])}; AUC {auc(pv, nv):.3f} (descriptive, no p value)")
    # second descriptive measure (amendment of 2026-12-22 about 09:30): the projection's J1b-z per link on the same 70 s windows
    rng = np.random.default_rng(6); zp = {}
    for s_ in H_STEPS:
        g = S.seg(s_); dur = g["t_stop"] - g["t_start"]; zp[s_] = {tx: [] for tx in (1, 2, 3)}; a = H_FROM
        while a + H_WIN <= dur + 1e-6:
            for tx in S.data[s_]: zp[s_][tx].append(zlink(S, s_, tx, a, a + H_WIN, rng, use_proj=True)[1])
            a += H_WIN
    print("  second descriptive measure (no pass mark): the projection's J1b-z per link on the same 70 s windows")
    for s_ in H_STEPS: print(f"    {s_}: " + "; ".join(f"{('orange', 'white', 'yellow')[tx - 1]} " + ", ".join(f"{z:.1f}" for z in zp[s_][tx]) for tx in (1, 2, 3) if zp[s_][tx]))
    for s_ in ("H2", "H3"):
        by = [max(v) for v in zip(*[zp[s_][tx] for tx in (1, 2, 3) if zp[s_][tx]])]; b1 = [max(v) for v in zip(*[zp['H1'][tx] for tx in (1, 2, 3) if zp['H1'][tx]])]
        print(f"    {s_} against H1, AUC (descriptive, no p value): yellow {auc(zp[s_].get(3, []), zp['H1'].get(3, [])):.3f}, best of 3 links {auc(by, b1):.3f}")
    # secondary, descriptive
    if B_LIE in S.steps:
        print("  secondary (descriptive): share of 20 s windows (every 10 s, from 60 s) above the lying recording's 95th percentile, and S/N = 10 log10(excess over the lying median / (1 - value)), per link")
        for tx in (1, 2, 3):
            def w20(s):
                g = S.seg(s); dur = g["t_stop"] - g["t_start"]; return [link_stats(S, s, tx, a, a + H_SEC_WIN, proj=False)["slow"] for a in np.arange(H_FROM, dur - H_SEC_WIN + 1e-6, H_SEC_STEP)]
            lyv = w20(B_LIE); ref = np.nanpercentile(lyv, H_SEC_PCT); med = np.nanmedian(lyv)
            def snr(v): v = np.asarray(v, float); ex = np.nanmedian(v) - med; return 10 * np.log10(ex / max(1 - np.nanmedian(v), 1e-3)) if ex > 0 else float("-inf")
            print(f"    {('orange', 'white', 'yellow')[tx - 1]}: " + ", ".join(f"{s} {100 * np.mean(np.array(w20(s)) > ref):.0f} % (S/N {snr(w20(s)):+.1f} dB)" for s in H_STEPS))
    print("  secondary (descriptive): slow plane share (s5c (b)) on 50 s windows from 60 s, and real minus shuffled (median over windows)")
    for s in H_STEPS:
        pr = plane_share_h(S, s)
        if pr: print(f"    {s}: " + "; ".join(f"{('orange', 'white', 'yellow')[tx - 1]} real {np.nanmedian(pr[tx][0]):.2f}, real minus shuffled {np.nanmedian(np.array(pr[tx][0]) - np.array(pr[tx][1])):+.2f}" for tx in sorted(pr)))


HW = None
G2_, LT_, K_ = rawwin.GOOD, rawwin.LTF, rawwin.K108
FCOLS = {f: G2_[LT_[G2_] == f][np.argsort(K_[G2_[LT_[G2_] == f]])] for f in (0, 1)}


def _wline(kk, ph, w):
    sw = w.sum(-1, keepdims=True); kx = (w * kk).sum(-1, keepdims=True) / sw; px = (w * ph).sum(-1, keepdims=True) / sw
    sl = (w * (kk - kx) * (ph - px)).sum(-1, keepdims=True) / np.maximum((w * (kk - kx) ** 2).sum(-1, keepdims=True), 1e-12); return ph - px - sl * (kk - kx)


def plane_share_window(t, csi, a, b, tx, rng=None):
    """slow plane share of 2026-12-22_s5c_share.py (b) for one link's window [a, b): per field, the lag-1 covariance of the
    high-passed 4 Hz blocks of the relative amplitude change, the best one-path plane (delay scanned, static-phase sign
    +1, hardware response frozen in HW_FILE, leaving the link out), over the sum of its two largest eigenvalues; the two
    fields averaged. With rng, the blocks are shuffled first (the shuffled copy)."""
    global HW
    if HW is None: HW = json.loads(HW_FILE.read_text())
    i, j = np.searchsorted(t, [a, b]); fv = []
    for f in (0, 1):
        Hc = csi[i:j][:, FCOLS[f]].astype(np.complex128); amp = np.abs(Hc); A = amp / amp.mean(1, keepdims=True); sh = A.mean(0); sh = sh / sh.mean(); kk = K_[FCOLS[f]].astype(float)
        res = _wline(kk[None, :], np.unwrap(np.angle(Hc), axis=1), amp ** 2); m = (amp * np.exp(1j * res)).mean(0); th = _wline(kk, np.unwrap(np.angle(m)), np.abs(m) ** 2)
        Xb = blocks(t[i:j], A, a, b) / sh
        if rng is not None: Xb = Xb[rng.permutation(len(Xb))]
        Y = highpass(Xb); C = (Y[:-1].T @ Y[1:]) / max(len(Y) - 1, 1); C = (C + C.T) / 2; n = len(sh); P = np.eye(n) - np.ones((n, n)) / n; Cp = P @ C @ P; ev = np.linalg.eigvalsh(Cp); den = ev[-1] + ev[-2]
        hw = HW["hw"][f"{f}_{tx}"]; gg = np.array(hw["g"]); thw = np.array(hw["th_hw"]); w = gg / sh; ph = 2 * np.pi * (kk * 312.5e3)[:, None] * TAUS[None, :] + (th - thw)[:, None]
        U1 = P @ (w[:, None] * np.cos(ph)); U2 = P @ (w[:, None] * np.sin(ph)); q1 = U1 / np.linalg.norm(U1, axis=0); U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12)
        cap = (q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0); fv.append(float(cap.max() / den) if den > 0 else 0.0)
    return float(np.mean(fv))


def plane_share_h(S, s):
    """block H's secondary plane share: 50 s windows from 60 s, real and shuffled, per link"""
    src = s if s in S.cplx else ("9" if s == "H1" and "9" in S.cplx else None)
    if src is None: return {}
    g = S.seg(s); out = {}; rng = np.random.default_rng(3)
    for tx, csi in S.cplx[src].items():
        t = S.data[src][tx][0]; real, shuf = [], []
        for a in np.arange(g["t_start"] + H_FROM, g["t_stop"] - H_PLANE_WIN + 1e-6, H_PLANE_WIN):
            real.append(plane_share_window(t, csi, a, a + H_PLANE_WIN, tx)); shuf.append(plane_share_window(t, csi, a, a + H_PLANE_WIN, tx, rng))
        out[tx] = (real, shuf)
    return out


def main():
    args = sys.argv[1:]; dry = "--dry-run-old-data" in args; jout = args[args.index("--json") + 1] if "--json" in args else None
    S = Session(args[0], dry)
    print("=" * 110)
    if dry: print("DRY RUN ON OLD DATA. NOT A RESULT. It only shows that the frozen code runs end to end and prints every table.")
    print(f"Frozen analysis of {S.side_p.name}; raw {S.raw_p.name}")
    print("=" * 110)
    for n in S.notes: print(f"note: {n}")
    chunk = CHUNK_S
    if dry and any((S.seg(s)["t_stop"] - S.seg(s)["t_start"]) < DROP_S + CHUNK_S for s in A_SIT if s in S.steps):
        chunk = 50.0; print(f"DRY RUN: the stand-in sittings are too short for {CHUNK_S:.0f} s chunks after the first {DROP_S:.0f} s; block A uses {chunk:.0f} s chunks instead (registered: {CHUNK_S:.0f} s)")
    S.load()
    rt = rates_or_stop(S.data)
    print("packets a second per step and link, orange / white / yellow (median of 10 s counts; a stop above 150): " + "; ".join(f"{s} " + "/".join(f"{rt[s].get(tx, 0):.0f}" for tx in (1, 2, 3)) for s in rt))
    print("packet loss per step and link (reported; no limit is registered): " + "; ".join(f"{s} " + "/".join(f"{100 * S.loss(s, tx):.0f}%" for tx in sorted(S.data[s])) for s in S.steps))
    R = {}
    vals, grp, nob_in, spans = block_A(S, R, chunk); block_B(S, R, chunk, vals, grp, nob_in, spans); thr = block_C(S, R); loss_redos(S, R, chunk, thr); nobody_vs_lying(S, R, chunk)
    block_HW(S, R); block_G(S, R)
    pool = {tx: [] for tx in (1, 2, 3)}
    for s in [x for x in ("2", "4", "7", "9", "G_empty", "D_baseline", "D_empty", "D2_high_empty", "D2_low_empty") if x in S.steps]:
        for a, b in chunks_of(S, s, chunk):
            for tx in S.data[s]: pool[tx].append(link_stats(S, s, tx, a, b)["proj"])
    block_D(S, R, chunk, pool); block_D2(S, R); block_H(S, R)
    print("\n=== SECONDARY READING (descriptive, NO pass or fail): the same marks with every scored window or chunk left out in which any link lost more "
          f"than {100 * SEC_LOSS:.0f} % of its packets over it. Only the primary reading above carries the verdicts.")
    for line in SECONDARY: print("  " + line)
    R["secondary"] = SECONDARY
    if jout: Path(jout).write_text(json.dumps(R, default=str, indent=1)); print(f"\nnumbers written to {jout}")
    if dry: print("\nDRY RUN ON OLD DATA. NOT A RESULT.")


if __name__ == "__main__":
    main()

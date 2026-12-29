# Exported data format (Phase 1)

`tools/export_session.py` turns recorded sessions into files that Phase 2+ models and cross-site tests can
load with numpy alone. The recordings (`phase1/data/<time>_session.csi.txt` and `.json`) are only read.

```bash
~/.venvs/csi-wifi/bin/python tools/export_session.py phase1/data/*_session.json          # into phase1/export/
~/.venvs/csi-wifi/bin/python tools/export_session.py phase1/data/X_room_test.csi.txt --whole   # no segments
```

Output (git-ignored, rebuild any time): `phase1/export/<session>/seg<NNN>_<kind>.npz` per segment,
`phase1/export/<session>/index.csv` and `session.json`, and `phase1/export/index.csv` combining all sessions.
Kinds: `baseline`, `teach`, `test` (blind test), `whole` (`--whole`). Deleted segments are exported too,
with `deleted = True`. Saved edits (`<session>.edits.json`: trims, deletions, truths) are applied.

## index.csv: one row per segment

| Column | Meaning |
|---|---|
| `session`, `segment`, `kind`, `file` | which recording and segment; `file` is the NPZ, relative to `phase1/export/` |
| `site`, `person` | where and who (D-035); sessions before 2026-12-20 evening are `home-downstairs`, `P1` |
| `place`, `activity`, `n_people` | labels of a teach step (D-020); for a blind test `truth` (as clicked) and `predicted` (the page's answer) |
| `mark`, `mark_room`, `dist_m`, `nearest_board`, `proximity` | the floor mark, its distances in metres to TX1, TX2, TX3 and RX, the nearest board and far / close / very close (under 1 m, 1 to 2.5 m, over 2.5 m; Q12) |
| `note`, `doors`, `baseline_id` | free note; door state; which baseline was in use (models train only on segments of one baseline) |
| `t_start`, `t_stop`, `duration_s`, `start_wall` | span in host Unix time (s), length, local clock time at the start |
| `trim_start_s`, `trim_end_s`, `used_s` | seconds to ignore at each end (walking in / out) and what is left: use `used` in the NPZ |
| `record_for`, `stopped_by` | the auto-stop timer and how the segment ended (`auto` / `manual`) |
| `rx_fw`, `tx_rate_hz`, `git_commit`, `git_dirty` | firmware of the RX and the TX rate (100 Hz from 0.4.0); code version |
| `quality` | the page's checks for the segment (packet loss, walking at the edges, interference, ...) |
| `links` | per link (JSON): packets, grid slots, loss, interpolated and missing slots, share of packets flagged lossy |

## seg<NNN>_<kind>.npz

Common arrays:

| Key | Shape, type | Meaning |
|---|---|---|
| `k` | (108,) int16 | subcarrier index: LLTF k = -26..-1, +1..+26 (52), then HT-LTF k = -28..-1, +1..+28 (56) |
| `ltf` | (108,) int8 | 0 = LLTF, 1 = HT-LTF |
| `span` | (2,) float64 | segment start and stop (host Unix time, s) |
| `used` | (2,) float64 | the part to use after the trims |
| `export_version` | () | 1 |

Per link `txN` (N = 1, 2, 3; a link absent in the segment has no keys):

| Key | Shape, type | Meaning |
|---|---|---|
| `txN_t` | (n,) float64 | host receive time of each packet (s; serial batching adds a few ms of jitter) |
| `txN_seq` | (n,) uint32 | the TX's packet counter (one per 10 ms at 100 Hz; resets when the TX restarts) |
| `txN_rx_us` | (n,) int64 | the RX's own microsecond clock at reception |
| `txN_rssi`, `txN_nf` | (n,) int8 | RSSI and noise floor (dBm) |
| `txN_iq` | (n, 108, 2) int8 | CSI as **(real, imaginary)** per subcarrier, as measured (the ESP32 sends imaginary first; reordered here) |
| `txN_lossy` | (n,) bool | the link lost more than 10 % of its packets over the 3 s before this packet (D-036 rule) |
| `txN_grid_seq`, `txN_grid_t` | (m,) | uniform grid, one slot per sequence number (100 Hz), with slot times from a straight-line fit of time against sequence number |
| `txN_grid_iq` | (m, 108, 2) int8 | CSI on the grid |
| `txN_grid_rssi` | (m,) float32 | RSSI on the grid |
| `txN_grid_mask` | (m,) uint8 | 1 measured, 2 interpolated (gap of up to 5 packets, D-037), 0 missing (longer gap: values are 0) |
| `txN_grid_run` | (m,) int16 | run number: a TX restart (sequence going back) starts a new run |

Loading (numpy only):

```python
import numpy as np
z = np.load("phase1/export/2026-12-20_222340_session/seg012_test.npz")
csi = z["tx1_iq"][..., 0] + 1j * z["tx1_iq"][..., 1]        # (packets, 108) complex
amp = np.abs(csi)
g = z["tx1_grid_mask"] > 0                                   # grid slots with a value (measured or interpolated)
lo, hi = z["used"]; keep = (z["tx1_t"] >= lo) & (z["tx1_t"] <= hi)
```

Splits for models: by site, session and person, never by window or packet (D-035; windows of one segment
are strongly correlated).

Format 3 (firmware 0.3.x, `CSI,…` lines) and format 4 (0.4.0, `C,…` lines) give the same arrays: from format 3
the same 108 subcarriers are taken out of the 128-entry hardware layout.

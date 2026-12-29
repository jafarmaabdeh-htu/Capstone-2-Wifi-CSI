# Room model analysis (2026-12-20, D-034)

Scripts behind `docs/analysis/2026-12-20_room_model.md`, run on the 02:07 session (8 walks, 2 rounds).
Run with `~/.venvs/csi-wifi/bin/python` (numpy only).

- `features_page.py SESSION.json OUT.npz`: per 0.5 s step, the page's feature ingredients and earlier motion statistics.
- `features_motion.py SESSION.json OUT.npz`: autocorrelation at lags 1-25 and per band, motion spectrum bands
  (0.2-50 Hz), spread per band, for 5 s and 2 s windows.
- `diagnose.py`: room vs round consistency of the page's 63 features; leave-one-walk-out by feature set.
- `search.py`: 11 feature families x 3 smoothings x 4 classifiers, leave-one-walk-out, 30 s votes, round 1 <-> 2.
- `label_shuffle.py`: the chosen pipeline on all 105 ways to pair the 8 walks.
- `page_round_test.py`: the page's own code: Train on all walks, then a round-1 model replayed over round 2.

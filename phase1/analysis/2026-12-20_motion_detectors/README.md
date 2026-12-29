# Motion detectors compared (2026-12-20, D-032)

Scripts behind D-032 (autocorrelation motion detector). Run with `~/.venvs/csi-wifi/bin/python`.

- `features.py SESSION.json OUT.npz`: per 0.5 s step and link, the page's feature ingredients, the
  amplitude spread over 0.5 to 5 s, the lag-1..3 autocorrelation over 1 / 2 / 5 s, and the first
  principal component's share, for the baselines and teach steps (suggested trims applied).
- `compare_all.py FEATURES.npz OUT.json` (00:35 session): the current rule, spread windows, autocorrelation
  variants, slow variation and an OR of rule + autocorrelation, at the baseline's 99.7th percentile; false
  alarms counted on the other baseline.
- `compare_acf.py 00:35.npz 01:39.npz`: autocorrelation window / combination / smoothing grid on both
  sessions, with the robust threshold used by the page.
- `page_replay.py SESSION.json rule|acf fast|balanced|steady`: the page's own code (review rebuild),
  motion % per teach step after the suggested trims and false alarms on a later baseline;
  `page_replay_output.jsonl` holds the results quoted in D-032.
- `latency_synthetic.py`: MOTION / STILL delays per setting for a weak smooth motion on one link.

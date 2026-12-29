"""RC frozen files (27 December, written for the registration): every file the RC chain reads, with its sha256.
It runs the dry run and the end-to-end test under an audit hook, notes every file inside the repository that is opened
or imported, and writes 2026-12-27_rc_frozen_files.json: the chain's code, its models, the fixed data of earlier nights it
reads (24 December's empty recordings for the line, the recordings behind STAND_CUT and HOUSE_CUT), and, apart, the
27 December inputs that only the tests read. The registration names this file's sha256.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rc_frozen.py
"""
import contextlib, hashlib, io, json, platform, runpy, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = HERE / "2026-12-27_rc_frozen_files.json"
TESTS = {"2026-12-27_rc_dryrun.py", "2026-12-27_rc_e2e_test.py", "2026-12-27_rc_frozen.py"}
MODELS = {"2026-12-27_rc_M27.json", "2026-12-27_rc_M27z.json", "2026-12-27_rc_train27.json"}
SEEN = set()


def hook(event, args):
    if event != "open" or not args or not isinstance(args[0], (str, bytes)): return
    p = Path(args[0].decode() if isinstance(args[0], bytes) else args[0])
    SEEN.add(str(p if p.is_absolute() else Path.cwd() / p))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


if __name__ == "__main__":
    sys.addaudithook(hook)
    for script in ("2026-12-27_rc_dryrun.py", "2026-12-27_rc_e2e_test.py"):
        with contextlib.redirect_stdout(io.StringIO()):
            try: runpy.run_path(str(HERE / script), run_name="__main__")
            except SystemExit as e:
                if e.code not in (0, None): sys.exit(f"STOP: {script} failed ({e.code})")
    files = set()
    for s in list(SEEN) + [getattr(m, "__file__", None) or "" for m in list(sys.modules.values())]:
        if not s: continue
        p = Path(s).resolve()
        if p.is_file() and ROOT in p.parents and not any(x.startswith(".venv") or x == "__pycache__" for x in p.relative_to(ROOT).parts):
            files.add(p)
    rel = lambda p: str(p.relative_to(ROOT))
    test_input = lambda r: (r.startswith("phase1/data/2026-12-27_") or r.startswith("phase1/export/blind_2026-12-27_roomA")
                            or r.endswith("2026-12-27_roomA_list.json") or Path(r).name in TESTS)
    groups = {"code": {}, "models": {}, "fixed_data": {}, "test_inputs_only": {}}
    for p in sorted(files, key=rel):
        r = rel(p); g = ("test_inputs_only" if test_input(r) else "models" if p.name in MODELS else "code" if p.suffix == ".py" else "fixed_data")
        groups[g][r] = dict(sha256=sha(p), bytes=p.stat().st_size)
    import numpy, scipy, sklearn
    out = dict(description="Every file the RC chain read in the dry run and the end-to-end test, with its sha256 (registration, section 7). "
                           "test_inputs_only: 27 December's files that only the tests read; they are not part of the new session's chain.",
               generated_by="phase1/analysis/2026-12-27_rc_frozen.py",
               environment=dict(python=platform.python_version(), numpy=numpy.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__),
               **groups)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    for g, d in groups.items(): print(f"{g}: {len(d)} files"); [print(f"  {v['sha256'][:16]}  {k}") for k, v in d.items()]
    print(f"wrote {OUT}")

"""Download the drawn parts of WiMANS and CSI-Bench from Kaggle, run by the user in their own Terminal.

    cd /Users/camel/Documents/University/CSIWifi && python3 -I tools/kaggle_fetch.py --dry-run
    cd /Users/camel/Documents/University/CSIWifi && python3 -I tools/kaggle_fetch.py

- Which files: the lists drawn by the committed sampling rules (docs/results/2026-12-23_wimans_files_taken.tsv,
  docs/results/2026-12-23_csibench_files_taken.tsv; rules f6d646f and 0f9f859). Nothing else is fetched.
- The key: read from ~/.kaggle/access_token inside this script, only in download mode; never printed, logged or saved.
  It is sent only to https://www.kaggle.com: the header is marked "unredirected", so when Kaggle redirects a download
  to its storage host, the key is not passed on. Any first request to another host is refused.
- Resumable: a file already on disk with the listed size (or, where the listing gives no size, already whole) is kept.
- Caps: WiMANS 6 GB, CSI-Bench 9 GB on disk; it stops before going over.
- Stops with a plain message if Kaggle answers 401 or 403 (the key is refused). Waits and retries on 429.
- Kaggle sends some files zipped: a zip with one member of the same name is unpacked (the member's size checked).
- Writes SHA256SUMS (our own checksums; Kaggle gives none) and a README in each folder.
- The files are data only: nothing in them is run; numpy reads them later with allow_pickle off.
Standard library only.
"""
import hashlib, os, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; EXT = ROOT / "data/external"
SETS = {
    "WiMANS": dict(ds="shuokanghuang/wimans", lst=ROOT / "docs/results/2026-12-23_wimans_files_taken.tsv", listing=EXT / "wimans_kaggle/listing_2026-12-23.txt",
                   out=EXT / "wimans_kaggle/amp", keep_paths=False, cap=6.0e9, est=3.1e6,
                   readme="WiMANS (Kaggle shuokanghuang/wimans), CC BY-NC-SA 4.0. Cite: Huang et al., WiMANS: A Benchmark Dataset for WiFi-based Multi-user Activity Sensing, ECCV 2024. Amplitude files only, drawn by docs/results/2026-12-23_wimans_sampling_rule.md."),
    "CSI-Bench": dict(ds="guozhenjennzhu/csi-bench", lst=ROOT / "docs/results/2026-12-23_csibench_files_taken.tsv", listing=EXT / "csibench_kaggle/listing_2026-12-23_partial.txt",
                      out=EXT / "csibench_kaggle", keep_paths=True, cap=9.0e9, est=0.15e6,
                      readme="CSI-Bench (Kaggle guozhenjennzhu/csi-bench), CC BY-NC-ND 4.0. Cite: Zhu et al., CSI-Bench: A Large-Scale In-the-Wild Dataset for Multi-task WiFi Sensing, NeurIPS 2025 (arXiv 2505.21866). Drawn by docs/results/2026-12-23_csibench_sampling_rule.md."),
}
API = "https://www.kaggle.com/api/v1"
STOP = {"why": None}


def sizes(path):
    out = {}
    if path.exists():
        for line in open(path, encoding="utf-8", errors="replace"):
            p = line.split()
            if len(p) >= 2 and p[1].isdigit(): out[p[0]] = int(p[1])
    return out


def target(cfg, f):
    assert not f.startswith("/") and ".." not in f.split("/"), f
    return cfg["out"] / f if cfg["keep_paths"] else cfg["out"] / Path(f).name


def have(cfg, f, want):
    d = target(cfg, f)
    return d.exists() and (d.stat().st_size == want if want else d.stat().st_size > 0)


def fetch(cfg, f, want, key):
    if STOP["why"]: return "stopped"
    d = target(cfg, f); d.parent.mkdir(parents=True, exist_ok=True); part = d.with_name(d.name + ".part")
    url = f"{API}/datasets/download/{cfg['ds']}/{urllib.parse.quote(f, safe='')}"
    assert urllib.parse.urlparse(url).hostname == "www.kaggle.com"
    for attempt in range(8):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": "csi-analysis"})
            r.add_unredirected_header("Authorization", "Bearer " + key)          # never passed on to a redirect's host
            with urllib.request.urlopen(r, timeout=180) as resp, open(part, "wb") as fo:
                while True:
                    b = resp.read(1 << 20)
                    if not b: break
                    fo.write(b)
            with open(part, "rb") as fh: zipped = fh.read(4) == b"PK\x03\x04"
            if zipped:
                with zipfile.ZipFile(part) as z:
                    L = z.infolist()
                    if len(L) != 1 or Path(L[0].filename).name != Path(f).name or (want and L[0].file_size != want):
                        part.unlink(); return "failed"                                                   # not retried
                    tmp = d.with_name(d.name + ".tmp")
                    with z.open(L[0]) as src, open(tmp, "wb") as fo:
                        while True:
                            b = src.read(1 << 20)
                            if not b: break
                            fo.write(b)
                part.unlink(); os.replace(tmp, d)
            else:
                if want and part.stat().st_size != want: part.unlink(); return "failed"          # not retried
                os.replace(part, d)
            return "got"
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                STOP["why"] = f"Kaggle refused the key (HTTP {e.code}). Check ~/.kaggle/access_token (a new key from kaggle.com, Settings, API)."; return "stopped"
            if e.code == 404: return "missing"
            time.sleep(min(120, 10 * 2 ** attempt) if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    return "failed"


def sha_all(cfg, files):
    with open(cfg["out"] / "SHA256SUMS", "w") as fo:
        for f in files:
            d = target(cfg, f)
            if d.exists():
                h = hashlib.sha256()
                with open(d, "rb") as fh:
                    for b in iter(lambda: fh.read(1 << 22), b""): h.update(b)
                fo.write(f"{h.hexdigest()}  {f}\n")


def main():
    dry = "--dry-run" in sys.argv
    key = None
    if not dry:                                               # check first, on this Python, that the key cannot follow a redirect
        sys.path.insert(0, str(ROOT / "tests")); from test_kaggle_redirect import header_reaches_redirect_target
        first, second = header_reaches_redirect_target()
        if not first or second: sys.exit("Safety check failed: this Python would pass the key on to a redirect's host. Nothing downloaded.")
        print("Safety check passed: the key goes to www.kaggle.com only, never to a redirect's host (tested locally with a dummy key).", flush=True)
        kp = Path.home() / ".kaggle/access_token"
        if not kp.exists(): sys.exit("No key at ~/.kaggle/access_token: nothing downloaded.")
        key = kp.read_text().strip()
    for name, cfg in SETS.items():
        files = [line.split("\t")[0] for line in open(cfg["lst"], encoding="utf-8") if line.strip()]
        sz = sizes(cfg["listing"]); known = [sz[f] for f in files if f in sz]; unknown = sum(1 for f in files if f not in sz)
        done = [f for f in files if have(cfg, f, sz.get(f))]; todo = [f for f in files if f not in set(done)]
        on_disk = sum(target(cfg, f).stat().st_size for f in done)
        left = sum(sz.get(f, cfg["est"]) for f in todo)
        print(f"{name}: {len(files)} files drawn, {sum(known) / 1e9:.2f} GB listed" + (f" + {unknown} files of unlisted size (about {unknown * cfg['est'] / 1e9:.2f} GB)" if unknown else "")
              + f"; already on disk {len(done)} files ({on_disk / 1e9:.2f} GB); left {len(todo)} files (about {left / 1e9:.2f} GB; Kaggle sends many zipped, so less goes over the line); cap {cfg['cap'] / 1e9:.0f} GB", flush=True)
        if dry: continue
        cfg["out"].mkdir(parents=True, exist_ok=True)
        if not (cfg["out"] / "README.md").exists(): (cfg["out"] / "README.md").write_text(cfg["readme"] + "\n")
        total = on_disk; n = 0; got = miss = fail = 0
        def job(f):
            return f, fetch(cfg, f, sz.get(f), key)
        batch = []
        for f in todo:
            add = sz.get(f, cfg["est"])
            if total + add > cfg["cap"]: print(f"{name}: stopping at the cap of {cfg['cap'] / 1e9:.0f} GB.", flush=True); break
            total += add; batch.append(f)
        with ThreadPoolExecutor(4) as ex:
            for f, s in ex.map(job, batch):
                n += 1; got += s == "got"; miss += s == "missing"; fail += s == "failed"
                if s == "stopped" and STOP["why"]: break
                if n % 50 == 0 or n == len(batch):
                    gb = sum(target(cfg, x).stat().st_size for x in files if target(cfg, x).exists()) / 1e9
                    print(f"{time.strftime('%H:%M:%S')} {name}: {n} of {len(batch)} this run (got {got}, not on Kaggle {miss}, failed {fail}); {gb:.2f} GB on disk", flush=True)
        if STOP["why"]: sys.exit(STOP["why"])
        sha_all(cfg, files); print(f"{name}: done; checksums in {cfg['out'] / 'SHA256SUMS'}", flush=True)
    if not dry: print("All done. Nothing in the files was run.")


if __name__ == "__main__":
    main()

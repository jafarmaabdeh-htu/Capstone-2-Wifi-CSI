"""Gets the ready-to-load files (NumPy, one file per step) from the GitHub release and unpacks them into phase1/export.

    python model_data/download.py                         shows what there is
    python model_data/download.py 2026-12-27 2026-12-28   gets these two
    python model_data/download.py all
"""
import hashlib
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE = "https://github.com/jafarmaabdeh-htu/Capstone-2-Wifi-CSI/releases/download/recordings-2026-12-28/"
FILES = {                                                                  # name: (file, bytes, SHA-256, what it holds)
    "2026-12-20": ("phase1_export_npz.tar", 489961472, "fa2d283bb9716751a3bd1e68a4aa2ef019c4a335aba1b46b5faecd3d39453b57",
        "the four sessions of 20 December"),
    "2026-12-21": ("phase1_export_npz_2026-12-21.tar", 603668480, "5f160da3bd2646f4a8959b00d085179445355ef02fedd9ac8597e80f9d1a8c27",
        "session 3"),
    "2026-12-24": ("phase1_export_npz_2026-12-24.tar", 458915840, "512a613cf96d607d9b6b37f39750fce004d7dd236323b6cce621abbd79a53b7e",
        "session 4"),
    "2026-12-27": ("phase1_export_npz_2026-12-27.tar", 128143360, "caafc039a8209f82a8edbf8fb8f925472dd2e1c0c7c8a56e25cfd4bd038c33e3",
        "session 5, the first registered blind test"),
    "2026-12-28": ("phase1_export_npz_2026-12-28.tar", 76124160, "cdd380bcf8f7e5860ef7cd138dce281a10fb0c18622a6553e04b1a1d2854afb4",
        "session 6, the second registered blind test"),
    "unlabelled": ("phase1_export_npz_unlabelled.tar", 77721600, "ab68a26f2fff457d53b84459f2fbe8adf2933873df01b40a0c7ac076c8ff7365",
        "three recordings without labelled steps"),
}


def get(name):
    file, size, sha, _ = FILES[name]
    part = ROOT / (file + ".part")
    print(f"{name}: downloading {size / 1e6:.0f} MB ...", flush=True)
    h, n = hashlib.sha256(), 0
    try:
        with urllib.request.urlopen(RELEASE + file, timeout=60) as src, open(part, "wb") as out:
            while block := src.read(1 << 20):
                out.write(block)
                h.update(block)
                n += len(block)
        if n != size or h.hexdigest() != sha:
            sys.exit(f"{name}: the download is damaged or incomplete. Please run the command again.")
        with tarfile.open(part) as tar:
            tar.extractall(ROOT, filter="data")
    finally:
        part.unlink(missing_ok=True)
    print(f"{name}: checked and unpacked into phase1/export/")


def main(names):
    if names == ["all"]:
        names = list(FILES)
    unknown = [n for n in names if n not in FILES]
    if unknown or not names:
        for n in unknown:
            print(f"There is no {n!r}.")
        print("Available (give one or more names, or all):")
        for n, (_, size, _, what) in FILES.items():
            print(f"  {n:11s} {size / 1e6:4.0f} MB  {what}")
        return 1 if unknown else 0
    for n in names:
        get(n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

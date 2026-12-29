# WiMANS: the sampling rule, written before any file is drawn (2026-12-23, about 01:10)

**Exploratory.** WiMANS (Kaggle shuokanghuang/wimans). The files are downloaded with a Kaggle
account.

**What the listing and annotation.csv show (read as data only).**
- 11,286 samples of 3 s.
- Three rooms: classroom, meeting room, empty room.
- 2.4 and 5 GHz, as separate samples.
- 0 to 5 people: 594 / 3,564 / 1,782 / 1,782 / 1,782 / 1,782 samples.
- Each person does one of nine actions: nothing, walk, rotation, jump, wave, lie down, pick up, sit down, stand up.
  "Lie down", "sit down" and "stand up" are movements into or out of a posture, not held postures.
- Amplitude files: `wifi_csi/amp/<label>.npy`, about 3.1 MB each, 35.3 GB in all. Videos and raw .mat files are not
  taken.

## The rule (script `phase1/analysis/2026-12-23_wimans_sample.py`, fixed seed 20261223, reads only annotation.csv)

**2.4 GHz, per room:**
- every empty sample (99);
- one person: 85 samples (nothing 20, walk 15, lie down 10, sit down 10, stand up 10, and 5 each of rotation, jump,
  wave, pick up);
- 2, 3, 4 and 5 people: 50 samples each. First every sample in which all the people stand still ("nothing"), then
  every one in which all walk, then a random draw of the rest.

**5 GHz, per room, about half:**
- 50 empty samples;
- one person: half of each of the numbers above;
- 2-5 people: 25 each, in the same order.

The list of files taken is kept beside this note (`2026-12-23_wimans_files_taken.tsv`), with each sample's room, band,
count, actions and the reason it was taken.

**Checks.** The size of every file against the listing. Every file opened with numpy, allow_pickle off.

**Use.** As a new set in Part B:
- presence (0 against 1 or more);
- one still person ("nothing") against the empty room;
- walking;
- the count across 0-5 in three rooms (B3).

Three-second samples give only the fast statistics, as the B plan says for samples under 5 s.

# Part B adaptation note: the ESP32-S2 lab, three weeks (Zenodo 14212401), structure only (2026-12-23, about 02:28)

**Exploratory.** Written before any statistic is computed. What was looked at:
- the record's text;
- the archive's file list;
- the lab CSV's header, the time fields of a few rows, and the packet timing in its first 3,000 rows;
- the authors' notebook, read as text (never run), for how the columns are meant to be read.

## The set

- **Source:** Zenodo 14212401, CC BY-NC 4.0. Cite: Brunello et al., "Time matters: Empirical insights into the
  limits and challenges of temporal generalization in CSI-based Wi-Fi sensing", Internet of Things, 2025.
  - The file is `CSI_data_and_scripts.zip`, 711,431,472 bytes, md5 equal to Zenodo's, downloaded 2026-12-23 02:20.
  - Only `Lab/` is unpacked. The home part (indoor positioning) is not used.
- **The lab:** about 30 m², recorded continuously from 3 to 26 March 2023.
  - Occupancy varies with workdays, weekends and holidays. The authors' notebook marks the week of 13 March as a
    holiday and the weeks of 6 and 20 March as working weeks.
  - **There is no occupancy label.**
- **The data:** one ESP32-S2 sniffing one access point's packets (one transmitter address), channel 7, 20 MHz.
  - 5,769,240 rows.
  - Per row: the signal level (rssi), a millisecond time (last column), and 128 CSI values. Per the notebook these are
    64 subcarriers as (imaginary, real) pairs.
- **The rate is low and uneven:** about 0.8 packets a second in the first hour (gaps up to 107 s), about 2.9 on
  average. It depends on the access point's traffic.
- **Weather:** `weather.csv` has hourly outdoor temperature, humidity and rain (Open-Meteo style, GMT).

## Adaptation (fixed before computing)

- **Packets:** the amplitude of the 64 subcarriers, dropping subcarriers that are null throughout, each packet
  divided by its mean (our per-field scaling).
- **The rate is far too low and uneven for our fast and slow statistics** (they need about 100 and at least 4 packets
  a second). So two stand-ins:
  - **M, movement:** per 5-minute window, the median over consecutive packet pairs no more than 1 s apart of the mean
    absolute change of the scaled profile.
  - **S, the still channel:** the window's mean scaled profile.
- **Windows:** 5 minutes, non-overlapping, kept if they hold at least 150 packets.
- **Time labels by the calendar only (an assumption, said plainly):**
  - **"probably empty":** nights 01:00-05:00 local time (Spain: UTC+1 until 26 March 02:00);
  - **"probably occupied":** working-week days (the weeks of 6 and 20 March), 10:00-13:00 and 15:00-18:00.

## The questions

1. **How long does an empty recording stay valid?**
   - T1 is the first full night's windows; its line is V1's (median + 5 robust spreads of M).
   - For each later night: the share of windows above the line (false alarms if the night is empty), against days
     since T1.
   - The same with T1 renewed every night (the night before as the base).
   - For working daytime: the share above the line.
2. **How far does the still channel drift?**
   - 1 minus the correlation of each night's mean profile with T1's, against days and against the outdoor temperature.

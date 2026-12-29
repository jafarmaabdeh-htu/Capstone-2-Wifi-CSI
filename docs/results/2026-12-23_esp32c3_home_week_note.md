# The ESP32-C3 home week: structure note, and why it cannot be scored (2026-12-23, about 08:19)

**Exploratory.** Downloaded (19.2 GB, md5 equal).
- **What was looked at:** the archive's listing, and the first records of two hourly files. Nothing else was read.
- **What it holds:** 159 hourly files over 1-7 January 2026, one line per packet (transmitter, receiver, sequence, rssi,
  52 complex subcarriers, times), from a 9-node ESP32-C3 mesh.
- **What it does not hold: labels.** The record's description speaks of semi-automatic labels for presence, activity
  and occupancy, but they are not in week 1's archive. The record offers only the two weekly archives; week 2 was not
  taken (26.4 GB, over the 50 GB budget).

**So it cannot score any of the five questions:** there is no truth for empty, room, walking, posture or count.

**What it could still show, label-free, if wanted later:**
- how the still channel of a dedicated ESP32 mesh at a steady rate drifts over a week;
- whether its quiet hours fall into two groups, for Part D's unlabelled line on hours-long streams.

Neither is a test of accuracy, and neither is run now.

## Plan for one label-free proxy (dated 2026-12-23, about 08:28, before computing)

**Every result of this proxy is labelled as a proxy.** The residents are at home at night, so "empty" is not known.

**The rate:**
- In most hours from 2 January, each of the 72 links runs at about 6 packets a second (the large hourly files).
- In the other hours it is about 0.2, which is far too few for our statistics. Those hours are not used.
- On 1 January only 21:35-23:35 run at the high rate.

**The statistic:** our slow statistic with 0.5 s blocks instead of 0.25 s (about 3 packets per block at this rate),
high-passed at 0.08 Hz, lag-1, on 50 s windows from the first 10 minutes of each high-rate hour. Amplitudes are the 52
subcarriers, each packet divided by its mean.

**Per link:**
- the "quietest hour" of a day is its high-rate hour with the lowest median window value;
- **the line:** V1's five spreads (median + 5 robust spreads) of the windows of the quietest hour of the first day
  with at least 12 high-rate hours (2 January);
- **for each later day:** the share of its quietest hour's windows above that line;
- beside it, the still channel's drift: 1 minus the correlation of the day's quietest-hour mean profile with 2
  January's.

**Read only in these words:**
- If even later days' quietest hours sit above the old line, a line that old would give false alarms all day.
- If they stay under it all week, that is consistent with a week-long line but proves nothing about people.

**Script:** `phase1/analysis/2026-12-23_esp32c3_week_proxy.py`, written after this plan and before it is run. It reads
the archive as a stream, parses only the first 10 minutes of each hour, runs nothing from the archive, and writes no
unpacked data.

## Outcome of the proxy (2026-12-23, about 08:44): not computed, because it would be unsound for this set

The plan assumed the packets were evenly spaced at about 6 a second. They were checked before the full pass, on one
regular night hour each on 3 and 6 January and on one restart file on 2 January.

**They are not evenly spaced.** Each link's packets come in bursts:
- about 8 packets within a few milliseconds, by the boards' own clock as well as by the receiving computer's;
- a median of 0.5-0.8 s between bursts, with gaps up to 4.6-7.5 s;
- per link, only 29-49 % of half-second blocks hold any packet, against the 80 % our slow statistic needs. On the 2
  January files, no 50 s window met it.

Our slow statistic would mostly measure its own filling-in of the gaps. So the proxy is not computed, and the set is
left alone.

**About the script:**
- Its first run stopped on a time written without its fraction (Python's isoformat drops a zero microsecond).
- The fixed script also merges the pieces of one hour that sit in two files.
- It was run only on the 2 January restart files. The night-hour timings were measured with a separate few-line check.

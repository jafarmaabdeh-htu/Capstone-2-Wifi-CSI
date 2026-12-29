# CSI primer

RF and signal concepts, added as they come up in the project. Code is
explained in the code; this file explains the physics behind it.

## 1. What CSI is

802.11g/n Wi-Fi uses **OFDM**: the 20 MHz channel is split into 64
**subcarriers**, narrow sub-channels 312.5 kHz apart, each carrying part of
the data in parallel. Every packet starts with **training symbols** whose
content the receiver knows in advance. By comparing what arrived with what it
knows was sent, the receiver measures, for each subcarrier k, one complex
number

    H_k = A_k · e^(jφ_k)

The amplitude A_k says how much the channel attenuated that frequency; the phase
φ_k says how much it delayed it. The vector of all H_k is the **Channel State
Information**. The receiver needs it anyway, to undo the channel's distortion
before decoding. We simply export it.

RSSI is one number per packet (total received power). CSI is 52 to 56 numbers per
packet, one per frequency, so it is far more detailed.

## 2. Why a person changes the CSI

The signal reaches the receiver along many paths at once: the direct line plus
reflections from the walls, floor, ceiling, furniture, and people. Each path i has
a length d_i and arrives with phase 2π·d_i/λ. The receiver sees the **sum** of all
paths.

- **Across subcarriers**, λ differs slightly, so the paths add up differently for
  each frequency. That produces the uneven amplitude profile across subcarriers
  (frequency-selective fading). It is a fingerprint of the room and the board
  positions, which is why moving a board changes everything.
- **Over time**, a moving person changes the lengths of the paths that bounce off
  them. At 2.4 GHz, λ ≈ 12.5 cm, so moving about 6 cm changes the reflected path by
  about 12 cm (in and out), one full phase cycle. Small motions produce large CSI
  changes; that is what we detect.

## 3. Training fields and subcarriers on the ESP32

Our TX sends 802.11n (HT) frames, which contain two training fields:

| Field | Standard | Subcarriers used | Count |
|---|---|---|---|
| LLTF (legacy long training field) | 802.11a/g | -26..-1, 1..26 | 52 |
| HT-LTF (high-throughput long training field) | 802.11n | -28..-1, 1..28 | 56 |

Subcarrier 0 (the DC carrier at the channel centre) and the band edges are left
empty by the standard as guard bands. The ESP32 reports each field as 64 entries
in the order 0..31, -32..-1, each entry two signed bytes (imaginary, real), so one
frame gives 2 × 64 × 2 = 256 bytes.

**Only OFDM frames carry CSI.** 802.11b frames (DSSS modulation, used for many
beacons at 1 Mbps) have no OFDM training fields. That is why the TX uses an 11n
rate, and why the RX's count of "other frames" undercounts total channel traffic.

## 4. Amplitude vs. phase

The measured phase contains errors that have nothing to do with the room:

- **CFO (carrier frequency offset):** the TX and RX oscillators differ by a few
  parts per million, so the phase rotates by a random amount from packet to packet.
- **SFO (sampling frequency offset):** the sampling clocks differ, adding a phase
  error that grows linearly with subcarrier index.
- **Packet detection delay:** the RX starts its measurement window at a slightly
  different instant in each packet, adding a random linear phase slope across
  subcarriers.

Raw phase therefore looks random between packets. The usual fix
("sanitisation") removes the best-fit straight line across subcarriers from each
packet's phase (used in SignFi, see `papers.md`). With several antennas on one
receiver you can also use phase *differences*, which cancel these errors; our
boards have one antenna each, so that option is out. We start with amplitude and
revisit phase later.

## 5. AGC and scaling: why amplitudes need normalising

For every packet the receiver sets its amplifier gain (**AGC**, automatic gain
control) so the signal fits the converter's range, and the ESP32 additionally
scales CSI values to fit into signed bytes. Both change the **overall level** of a
packet's CSI, not its **shape** across subcarriers. So we normalise each packet,
for example dividing by its mean amplitude. `tools/check_stream.py` does this
before computing "temporal variation".

## 6. RSSI, noise floor, SNR

dBm is power relative to 1 milliwatt on a log scale: -40 dBm = 0.1 µW, and every
10 dB is a factor of 10. With an RSSI of -40 dBm and a noise floor of -95 dBm, the
signal-to-noise ratio (SNR) is 55 dB, far more than MCS0 needs. In a 2 m room, SNR
is not our problem; multipath dynamics are what we measure.

## 7. Packet rate and Doppler

A reflector moving at speed v changes its path length at up to 2v, which shifts
the reflected signal's frequency by the **Doppler shift** f_D = 2v / λ. Walking at
1 m/s gives about 16 Hz; arms and legs move faster. By the sampling theorem a
100 packets/s stream captures frequencies up to 50 Hz, enough for walking and most
body motion.

## 8. Channels and bandwidth

2.4 GHz channels are numbered 5 MHz apart but each is 20 MHz wide, so neighbours
overlap; only 1, 6 and 11 are fully separate. A 40 MHz (HT40) network occupies two
channels' worth of spectrum. Interference matters to us in two ways: lost packets
(gaps in the CSI stream) and irregular packet timing (the TX waits for a free
channel before sending).

## 9. What the first end-to-end test showed (Phase 0)

- **The fingerprint.** The mean amplitude across the 51 usable LLTF subcarriers
  rose steadily from k = -26 to k = +26 in every run. That shape is the room's
  multipath sum (section 2). It stays put while the room and boards stay put, and
  it is exactly what "environment-specific" means for Phase 5: a model can latch
  onto this shape instead of onto the person.
- **Motion shows up as variation over time.** After dividing each packet by its
  mean (removing AGC, section 5), the typical subcarrier varied by 0.029 to 0.111
  (relative standard deviation) with a person sitting, and 0.287 with a person
  walking between the boards.
- **CSI beats RSSI.** RSSI's standard deviation went from 0.8 to 2.4 dB, a
  visible change, but it is one number per packet; CSI gives 107 numbers per
  packet (51 + 56), each a different frequency that the person affects
  differently.
- **Hardware quirks are real.** One subcarrier (k = +1) is garbage on every packet
  (`first_word_invalid`), and the radio loses 2 to 4 % of packets in bursts. Real
  CSI pipelines have to handle both.

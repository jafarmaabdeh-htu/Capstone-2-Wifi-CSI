# Firmware

Two ESP-IDF projects plus shared headers, derived from Espressif's
[esp-csi](https://github.com/espressif/esp-csi) `examples/get-started`
(`csi_send`, `csi_recv`), reference clone at `~/esp/esp-csi`, commit `8633d67`
(2026-04-22).

| Path | What it is |
|---|---|
| `csi_tx/` | TX: broadcasts ESP-NOW frames at 100 Hz (set per build, `--rate R`), each carrying its TX ID and a sequence number. Built once per TX ID (`--id N`) |
| `csi_rx/` | RX: computes CSI from the frames of all TXs and streams it over USB serial, tagged with each frame's TX ID |
| `components/csi_common/include/csi_link.h` | Settings every board must share: channel, number of TXs, packet rate, PHY rate, TX power, TX MACs, payload format, firmware version |
| `components/csi_common/include/csi_serial.h` | Serial line output with a CRC-16 checksum on every line |

ESP-IDF version: **v5.5.6** (`docs/DECISIONS.md` D-002). Current firmware
version: **0.4.0** (`CSI_FW_VERSION` in `csi_link.h`).

| Version | Change |
|---|---|
| 0.1.0 | First version |
| 0.2.0 | CRC-16 checksum on every serial line (`serial_format=2`); console at 1.5 Mbaud |
| 0.3.0 | Three TXs and one RX (D-023, D-025): TX ID 1 to 3 set at build time, TX n sends as `1a:00:00:00:00:0n` at 50 Hz with payload `CSI2` (marker, `tx_id`, `seq`); `tx_id` is the first field of every CSI line and a `LINK` line per TX follows each STAT (`serial_format=3`) |
| 0.3.1 | Link on channel 6 instead of 11 at the new site (D-026); nothing else changed |
| 0.4.0 | 100 Hz per TX by default, set per TX build (`--rate R`); compact CSI lines `C,...` with only the 108 valid subcarriers (`serial_format=4`), about 330 bytes instead of 400; RX load-test build (`--loadtest`) (D-028). Over the air nothing changed: a 0.4.0 RX still takes 0.3.x TXs (at their 50 Hz) |

Over the air, 0.3.x and 0.4.0 are compatible (payload `CSI2`): a 0.4.0 RX hears
0.3.x TXs, which simply send at 50 Hz. A 0.3.x or 0.4.0 RX doesn't recognise the
payload of a 0.2.0 TX (its frames show up with `seq` = -1 and count as missing
seq), and a 0.2.0 RX hears only `1a:00:00:00:00:01`.

## Build, flash, monitor

Always through `tools/fw.sh` (it mirrors this folder to a path without spaces
first; D-010):

```bash
tools/fw.sh build rx
tools/fw.sh flash rx /dev/cu.usbserial-1240
tools/fw.sh build tx --id 2                         # TX builds need their ID, 1 to 3
tools/fw.sh flash tx /dev/cu.usbserial-1240 --id 2  # 100 Hz; --rate R for another rate (R divides 1000)
tools/fw.sh flash rx /dev/cu.usbserial-1240 --loadtest   # serial load test (then reflash the normal RX)
tools/fw.sh monitor rx /dev/cu.usbserial-1240      # exit with Ctrl+]
```

### TX IDs

Every TX board runs the same source built with a different ID (D-025). `fw.sh`
passes it to the build (`idf.py -D CSI_TX_ID=N`) and keeps a separate build
folder per ID (`build-tx1`, `build-tx2`, `build-tx3` in the mirror), so building
one ID never overwrites another. The ID sets the board's transmit MAC
(`1a:00:00:00:00:0N`) and goes into every frame, and the TX boot banner prints it
next to the board's factory MAC: plug a TX into the Mac and run
`tools/check_stream.py` on it to see which ID it carries.

Assignment (D-023, D-024): orange = TX1 (beside Room C's door), the two
unlabelled boards = TX2 (Room B's door) and TX3 (Room A's door). Label each board
physically with its ID once flashed, and record its factory MAC in
`docs/environment.md`.

## Changing settings

- **Link settings** (channel, rate, power, PHY, number of TXs): edit `csi_link.h`,
  then rebuild and reflash **every** board (each TX with its own `--id`). A
  mismatched set silently hears nothing. If you change `CSI_NUM_TX`, also change
  `NUM_TX` in `tools/fw.sh`.
- **ESP-IDF settings** (console baud, buffers): edit `csi_*/sdkconfig.defaults`.
  `fw.sh` regenerates `sdkconfig` when the defaults file is newer. Don't use
  `menuconfig`: its changes are overwritten. If you change the console baud, also
  change `BAUD` in `tools/check_stream.py`.
- **CSI capture options** (`ltf_merge`, channel filter): `CSI_LTF_MERGE` and
  `CSI_CHAN_FILTER` at the top of `csi_rx/main/main.c`.

Bump `CSI_FW_VERSION` on every change that affects recorded data. It is printed
in every boot banner, so each recording can be traced to the firmware that
produced it.

## Serial output format (`serial_format=4`, firmware 0.4.0)

All boards print text lines at **1,500,000 baud**, 8N1 (D-009). The first
comma-separated field is the line type. Anything else on the port (the ROM
bootloader's boot messages, ESP-IDF warnings) should be skipped by parsers.

Format history: `serial_format=2` (0.2.0) had full `CSI` lines without `tx_id`;
`3` (0.3.x) added `tx_id` as the first field (17 fields), `LINK` lines, and the
banner fields `tx_id` (TX) and `n_tx`, `tx_macs`, `tx_rate_hz` (RX); `4` (0.4.0)
sends each normal CSI record as a compact `C` line (below) and keeps the full
`CSI` line only for records that are not the usual 256 bytes. The tools
(`check_stream.py`, both demos) read formats 2, 3 and 4.

### Checksums

Every line ends with `*XXXX`: the CRC-16/CCITT-FALSE (polynomial 0x1021, initial
value 0xFFFF) of all text before the `*`, as 4 uppercase hex digits. Discard any
line whose checksum doesn't match: the USB-serial link occasionally drops a byte
(D-016), and a dropped digit inside a number would otherwise parse as a wrong
value.

```python
import binascii

def verify(line: str) -> str | None:
    """Return the line without its checksum, or None if it is damaged."""
    body, sep, crc = line.rstrip("\r\n").rpartition("*")
    if sep and len(crc) == 4 and int(crc, 16) == binascii.crc_hqx(body.encode(), 0xFFFF):
        return body
    return None
```

(`int(crc, 16)` raises `ValueError` on a damaged checksum field; catch it.)
The examples below omit the checksum suffix.

### `INFO`: key=value pairs, at boot

```
INFO,fw=csi_rx,ver=0.3.1,idf=v5.5.6,board_mac=88:13:bf:00:26:28,n_tx=3,tx_macs=1a:00:00:00:00:01/1a:00:00:00:00:02/1a:00:00:00:00:03,tx_rate_hz=50,channel=6,bw=HT20,lltf=1,htltf=1,ltf_merge=0,chan_filter=0,payload=CSI2,serial_format=3,country=01,country_channels=1-11
INFO,survey_aps_found=6
INFO,status=streaming
```

The TX prints `fw=csi_tx` with its `tx_id`, `rate_hz` (per TX), `phy` and
`tx_power_qdbm` (units of 0.25 dBm). `board_mac` is the factory MAC (what
`esptool.py read_mac` shows); a TX transmits with `tx_mac` instead. The RX lists
the `tx_macs` it listens to and the rate each TX sends at (`tx_rate_hz`).
`payload` is the over-the-air payload marker, unrelated to `serial_format`.

### `SCAN`: RX boot channel survey, one line per channel 1 to 13

`SCAN,<channel>,<n_aps>,<max_rssi_dbm>,<n_ht40>`. These are access points whose
beacons name this as their primary channel, from a passive scan at 200 ms per
channel. `max_rssi` is 0 when `n_aps` is 0. `n_ht40` counts APs using 40 MHz,
which also occupy a neighbouring channel. One survey is a snapshot: counts vary
from boot to boot.

### `C`: one compact line per received TX packet (RX, format 4)

`C,tx_id,seq,rx_us,rssi,noise_floor,flags,data`, e.g. `C,2,8812,90812345,-57,-96,003009,<288 base64 characters>`

| Field | Meaning |
|---|---|
| `tx_id`, `seq`, `rx_us`, `rssi`, `noise_floor` | as in the `CSI` line below |
| `flags` | 6 hex digits: bit 0 `sig_mode`, 1 `cwb`, 2 `stbc`, 3 `first_word_invalid`, 4 `rx_state != 0`, 5-6 `secondary_channel`, 7-10 `mcs`, 11-14 `channel`, 15-19 legacy `rate`. Expect `sig_mode` 1, `mcs` 0, `cwb` 0, `channel` 6 |
| `data` | base64 of 216 bytes: 108 subcarriers × (imaginary, real) int8, in ascending k: LLTF k = -26..-1, +1..+26 (52), then HT-LTF k = -28..-1, +1..+28 (56). Only subcarriers that carry signal; when `first_word_invalid` = 1, LLTF k = +1 (the 27th pair) is garbage (D-017) |

```python
import base64
import numpy as np

def decode_compact(data_b64: str):
    iq = np.frombuffer(base64.b64decode(data_b64), dtype=np.int8).astype(np.float32).reshape(108, 2)
    h = iq[:, 1] + 1j * iq[:, 0]
    k_lltf = np.r_[-26:0, 1:27]; k_ht = np.r_[-28:0, 1:29]
    return k_lltf, h[:52], k_ht, h[52:]
```

### `CSI`: full line per received TX packet (RX; format 4: only for unusual records)

`CSI,tx_id,seq,rx_us,rssi,noise_floor,rate,sig_mode,mcs,cwb,stbc,channel,secondary_channel,rx_state,first_word_invalid,len,data`

| Field | Meaning |
|---|---|
| `tx_id` | which TX sent the frame, 1 to 3, from its MAC address (`serial_format=3` only; format 2 has no such field) |
| `seq` | that TX's sequence number (from the payload); restarts at 0 when the TX reboots; -1 if missing or if the payload's ID disagrees with the MAC |
| `rx_us` | RX clock at arrival, µs, 32-bit (wraps every ~71.6 min: unwrap in software) |
| `rssi` | received signal strength, dBm |
| `noise_floor` | dBm |
| `rate` | legacy rate code; only meaningful when `sig_mode` = 0 |
| `sig_mode` | 0 = legacy 802.11b/g, 1 = HT (802.11n). Expect 1 |
| `mcs` | 802.11n modulation and coding scheme. Expect 0 |
| `cwb` | 0 = 20 MHz, 1 = 40 MHz. Expect 0 |
| `stbc` | space-time block coding. Expect 0 |
| `channel`, `secondary_channel` | primary channel; 0 = no secondary (20 MHz) |
| `rx_state` | 0 = received without error |
| `first_word_invalid` | 1 = the first 4 bytes of `data` are invalid (ESP32 hardware limitation). Set on 100 % of packets on the pink board |
| `len` | bytes of CSI in `data`. Expect 256 |
| `data` | base64 of `len` signed bytes, see below |

### `STAT`: RX counters, once per second

`STAT,uptime_ms,csi_frames,other_frames,lost,queue_drops,no_seq,queue_max`

`csi_frames`, `lost` and `no_seq` are totals over all TXs (per TX: `LINK`). All
counters are cumulative since boot except `queue_max` (the highest queue fill
in the last second, out of 64). `lost` counts sequence gaps, i.e. packets lost
**over the air**. `queue_drops` counts packets received but dropped because the
serial link fell behind. `other_frames` counts CSI from other devices on the
channel, a rough busyness measure (802.11b frames carry no CSI and are not
counted).

Packets missing at the host but not counted in `lost` were lost on the serial
link (lines that failed their checksum).

### `LINK`: RX counters per TX, right after each STAT line

`LINK,uptime_ms,tx_id,csi_frames,lost,no_seq`, one line for each TX ID from 1 to
`n_tx`, including TXs never heard (all zeros). Cumulative since boot: CSI records
from that TX, its frames lost over the air (sequence gaps), and its frames
without a usable payload.

### `TXSTAT`: TX counters, once per second

`TXSTAT,uptime_ms,seq,sent_ok,send_err`. `send_err` grows when the channel is too
busy for ESP-NOW to keep up.

## Decoding `data`

`base64 → len bytes → int8`. Each subcarrier is a pair `(imaginary, real)`. The
256 bytes of an HT20 frame are two blocks of 64 subcarriers:

| Bytes | Block | Valid subcarriers k |
|---|---|---|
| 0 to 127 | LLTF (legacy long training field) | -26 to -1 and 1 to 26 (52) |
| 128 to 255 | HT-LTF (802.11n long training field) | -28 to -1 and 1 to 28 (56) |

Inside each block the 64 entries are ordered `k = 0, 1, ..., 31, -32, -31, ..., -1`,
so entry `i` holds `k = i` for `i < 32` and `k = i - 64` otherwise. The DC
subcarrier (k = 0) and the band edges are empty. When `first_word_invalid` = 1,
LLTF entries 0 and 1 (k = 0 and k = +1) are garbage, which leaves 51 usable LLTF
subcarriers (D-017). The HT-LTF block is not affected.

```python
import base64
import numpy as np

def decode(data_b64: str, first_word_invalid: bool):
    b = np.frombuffer(base64.b64decode(data_b64), dtype=np.int8).astype(np.float32)
    h = b[1::2] + 1j * b[0::2]          # complex CSI, 128 entries for len = 256
    lltf, htltf = h[:64], h[64:128]
    k = np.r_[0:32, -32:0]              # subcarrier index of each entry
    lltf_ok = (np.abs(k) >= 1) & (np.abs(k) <= 26)
    if first_word_invalid:
        lltf_ok &= k != 1
    htltf_ok = (np.abs(k) >= 1) & (np.abs(k) <= 28)
    return k[lltf_ok], lltf[lltf_ok], k[htltf_ok], htltf[htltf_ok]
```

Results come out ordered by entry (k = 1..26, then -26..-1). Sort by `k` when
subcarrier order matters (plots, Doppler).

## Design notes

- The RX's Wi-Fi callback only copies each record into a 64-entry queue; a task
  on the other CPU core formats and prints it. A slow serial link therefore
  shows up as counted `queue_drops`, never as a stalled Wi-Fi task.
- The RX keeps CSI from the TX MAC addresses only (`1a:00:00:00:00:01` to
  `:03`) and takes the TX ID from the MAC, cross-checked against the ID in the
  payload; all other traffic on the channel is counted and discarded.
- One RX timestamps the frames of all three TXs on one clock (`rx_us`), so the
  three links share a time base without synchronised clocks. Each TX's sequence
  number measures that link's losses.
- Load: 3 TXs × 100 Hz × ~330-byte compact lines ≈ 99 KB/s on a serial link that
  carries ~150 KB/s at 1.5 Mbaud; measured headroom in D-028
  (`tools/serial_loadtest.py` with the `--loadtest` RX build). Over the air each
  frame lasts about 0.1 ms: 3 × 100 frames/s is about 3 % of the channel's time.

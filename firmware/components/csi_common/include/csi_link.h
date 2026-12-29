/*
 * Settings shared by the TX and RX firmware.
 *
 * Change a value here, then rebuild AND reflash EVERY board. A TX and an RX
 * built from different values will not hear each other (different channel)
 * or will report misleading statistics.
 */
#pragma once

#include <stdint.h>
#include "esp_wifi_types.h"

/* 0.1.0: first version. 0.2.0: CRC-16 checksum on every serial line (csi_serial.h).
 * 0.3.0: three TX boards and one RX (D-023, D-025): TX ID 1..3 set at build time,
 *        tx_id on every CSI line, per-TX LINK counters, 50 Hz per TX, payload "CSI2".
 * 0.3.1: link on channel 6 instead of 11 at the new site (D-026).
 * 0.4.0: 100 Hz per TX (rate set at build time), compact CSI lines with only the
 *        valid subcarriers ("C,...", serial_format 4), RX load-test build (D-028). */
#define CSI_FW_VERSION      "0.4.0"

/* 2.4 GHz channel used by the link (1-11 is legal everywhere). Pick the
 * quietest one from the RX boot survey (SCAN lines). 1, 6 and 11 are the
 * three channels that do not overlap each other. Channel 6 at the new site
 * (D-026): channel 11 carries the flat's own router. */
#define CSI_WIFI_CHANNEL    6

/* Number of TX boards. Each has an ID 1..CSI_NUM_TX, set when it is built:
 * tools/fw.sh build tx --id N (the build passes -D CSI_TX_ID=N). */
#define CSI_NUM_TX          3

/* Packets per second sent by EACH TX. Must divide 1000 (1 ms scheduler tick).
 * Set per TX build with tools/fw.sh ... --rate R (passes -D CSI_TX_RATE_HZ=R);
 * the RX only uses it as the rate it announces. 100 Hz x 3 TX with compact lines
 * (~330 B) is ~99 KB/s on the ~150 KB/s serial link (D-028). */
#ifndef CSI_TX_RATE_HZ
#define CSI_TX_RATE_HZ      100
#endif

/* Max TX power in units of 0.25 dBm: 80 = 20 dBm, the ESP32 maximum. */
#define CSI_TX_POWER_QDBM   80

/* PHY settings for every ESP-NOW frame: 802.11n, 20 MHz, MCS0 (BPSK, rate
 * 1/2, the most robust rate), long guard interval. A fixed PHY mode means
 * every frame carries the same training fields, so every CSI record has the
 * same layout: LLTF + HT-LTF = 2 x 64 subcarriers x 2 bytes = 256 bytes. */
#define CSI_PHY_MODE        WIFI_PHY_MODE_HT20
#define CSI_PHY_RATE        WIFI_PHY_RATE_MCS0_LGI

/* Locally administered MAC addresses the TX boards use: TX n sends as
 * 1a:00:00:00:00:0n, so the RX keeps CSI from our TXs only, tells them apart,
 * and ignores every other device on the channel. */
#define CSI_TX_MAC_PREFIX   0x1a, 0x00, 0x00, 0x00, 0x00
#define CSI_TX_MAC(id)      {CSI_TX_MAC_PREFIX, (uint8_t)(id)}

/* ESP-NOW payload sent by every TX. The marker versions the format ("CSI1"
 * in 0.1.0 and 0.2.0 had no tx_id); seq counts up from 0 every time the TX
 * boots. */
#define CSI_MAGIC           "CSI2"

typedef struct __attribute__((packed)) {
    char     magic[4];
    uint8_t  tx_id;  /* 1..CSI_NUM_TX, the same number as the last byte of the TX's MAC */
    uint32_t seq;
} csi_payload_t;

_Static_assert(1000 % CSI_TX_RATE_HZ == 0, "CSI_TX_RATE_HZ must divide 1000");
_Static_assert(CSI_TX_RATE_HZ >= 10 && CSI_TX_RATE_HZ <= 250, "CSI_TX_RATE_HZ must be 10-250");
_Static_assert(CSI_WIFI_CHANNEL >= 1 && CSI_WIFI_CHANNEL <= 13, "CSI_WIFI_CHANNEL must be 1-13");
_Static_assert(CSI_NUM_TX >= 1 && CSI_NUM_TX <= 9, "CSI_NUM_TX must be 1-9");

/*
 * CSI RX firmware.
 *
 * Listens on the link channel in promiscuous mode, keeps CSI only from our TX
 * boards (filtered by their MAC addresses, 1a:00:00:00:00:01 to :0N) and
 * streams one text line per packet over USB serial, tagged with the TX's ID.
 * The Wi-Fi driver calls csi_cb() from its own high-priority task, so the
 * callback only copies the record into a queue; a separate task on the other
 * CPU core formats and prints it. If printing falls behind, records are
 * dropped and counted (STAT line) instead of stalling the Wi-Fi task.
 *
 * Serial output; the full format is in firmware/README.md. Every line ends
 * with "*XXXX", a CRC-16 of the line (csi_serial.h):
 *   INFO,key=value,...                               boot banner
 *   SCAN,<channel>,<n_aps>,<max_rssi>,<n_ht40>       boot channel survey
 *   C,<tx_id>,<seq>,<rx_us>,<rssi>,<noise_floor>,<flags hex>,<base64 of 216 bytes>
 *       compact record: LLTF k=-26..-1,+1..+26 then HT-LTF k=-28..-1,+1..+28 (serial_format 4)
 *   CSI,<tx_id>,<seq>,<rx_us>,<rssi>,<noise_floor>,<rate>,<sig_mode>,<mcs>,<cwb>,<stbc>,
 *       <channel>,<secondary_channel>,<rx_state>,<first_word_invalid>,<len>,<base64>
 *       full record, only when a packet's CSI is not the usual 256 bytes
 *   STAT,<uptime_ms>,<csi_frames>,<other_frames>,<lost>,<queue_drops>,<no_seq>,<queue_max>
 *   LINK,<uptime_ms>,<tx_id>,<csi_frames>,<lost>,<no_seq>   one per TX, after each STAT
 *
 * Based on Espressif esp-csi examples/get-started/csi_recv.
 */
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#include "csi_link.h"
#include "csi_serial.h"

#define CSI_MAX_LEN       384  /* LLTF + HT-LTF + STBC-HT-LTF: 3 x 64 subcarriers x 2 bytes */
#define QUEUE_DEPTH       64   /* ~0.2 s of packets at 3 TX x 100 Hz; the serial link drains ~450 compact lines/s */
#define COMPACT_LEN       216  /* LLTF 52 + HT-LTF 56 subcarriers x (imag, real) */
#define SURVEY_MS_PER_CH  200  /* passive scan dwell per channel; APs beacon every ~102 ms */
#define SURVEY_MAX_APS    64

/* CSI config: raw data for research. Both training fields are kept separately
 * (no merge) and the on-chip smoothing across subcarriers is off, so every
 * subcarrier is an independent measurement. Smoothing can be done later in
 * software; it cannot be undone. */
#define CSI_LTF_MERGE     false
#define CSI_CHAN_FILTER   false

typedef struct {
    int64_t  seq;                /* TX sequence number, -1 if our payload marker was not found */
    uint32_t rx_us;              /* RX clock at arrival, microseconds (wraps every ~71.6 min) */
    uint8_t  tx_id;              /* which TX sent the frame, 1..CSI_NUM_TX (from its MAC address) */
    int8_t   rssi;               /* dBm */
    int8_t   noise_floor;        /* dBm */
    uint8_t  rate;               /* legacy rate code, only meaningful when sig_mode == 0 */
    uint8_t  sig_mode;           /* 0 = legacy 802.11b/g, 1 = HT (802.11n) */
    uint8_t  mcs;
    uint8_t  cwb;                /* 0 = 20 MHz, 1 = 40 MHz */
    uint8_t  stbc;
    uint8_t  channel;
    uint8_t  secondary_channel;  /* 0 = none, 1 = above, 2 = below */
    uint8_t  rx_state;           /* 0 = received without error */
    uint8_t  first_word_invalid; /* 1 = first 4 bytes (subcarriers 0 and +1 of the LLTF) are invalid */
    uint16_t len;                /* bytes of CSI data in buf */
    int8_t   buf[CSI_MAX_LEN];   /* (imaginary, real) int8 pairs per subcarrier */
} csi_record_t;

static const uint8_t TX_MAC_PREFIX[5] = {CSI_TX_MAC_PREFIX};
static QueueHandle_t s_queue;

/* Written only by the Wi-Fi task (csi_cb), read by the print task. Index = tx_id - 1. */
static volatile uint32_t s_link_frames[CSI_NUM_TX]; /* CSI records from each TX */
static volatile uint32_t s_link_lost[CSI_NUM_TX];   /* frames from each TX never received (sequence gaps) */
static volatile uint32_t s_link_no_seq[CSI_NUM_TX]; /* frames from a TX MAC without a matching payload marker */
static volatile uint32_t s_other_frames;            /* CSI from any other device on the channel (busyness hint) */
static volatile uint32_t s_queue_drops;             /* received, then dropped because printing fell behind */

static void nvs_init(void)
{
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
}

static void wifi_init(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW_HT20));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
}

/* Passive scan of every allowed channel: how many access points beacon on
 * each channel and how strong the loudest one is. Logged at every boot so
 * each recording session documents its RF neighbourhood. */
static __attribute__((unused)) void channel_survey(void)
{
    wifi_scan_config_t sc = {
        .show_hidden = true,
        .scan_type = WIFI_SCAN_TYPE_PASSIVE,
        .scan_time = {.passive = SURVEY_MS_PER_CH},
    };
    if (esp_wifi_scan_start(&sc, true) != ESP_OK) {
        csi_emitf("INFO,survey=failed");
        return;
    }
    uint16_t found = 0;
    esp_wifi_scan_get_ap_num(&found);
    wifi_ap_record_t *aps = calloc(SURVEY_MAX_APS, sizeof(wifi_ap_record_t));
    uint16_t n = SURVEY_MAX_APS;
    if (aps == NULL || esp_wifi_scan_get_ap_records(&n, aps) != ESP_OK) {
        n = 0;
    }
    esp_wifi_clear_ap_list(); /* frees any records beyond SURVEY_MAX_APS */

    int count[14] = {0}, ht40[14] = {0}, best[14];
    for (int c = 0; c < 14; c++) {
        best[c] = -127;
    }
    for (int i = 0; i < n; i++) {
        int c = aps[i].primary;
        if (c < 1 || c > 13) {
            continue;
        }
        count[c]++;
        if (aps[i].rssi > best[c]) {
            best[c] = aps[i].rssi;
        }
        if (aps[i].second != WIFI_SECOND_CHAN_NONE) {
            ht40[c]++;
        }
    }
    free(aps);
    csi_emitf("INFO,survey_aps_found=%u", found);
    for (int c = 1; c <= 13; c++) {
        csi_emitf("SCAN,%d,%d,%d,%d", c, count[c], count[c] ? best[c] : 0, ht40[c]);
    }
}

/* TX ID from a source MAC address: n for 1a:00:00:00:00:0n (1 <= n <= CSI_NUM_TX), else 0. */
static int tx_id_of(const uint8_t *mac)
{
    if (memcmp(mac, TX_MAC_PREFIX, sizeof(TX_MAC_PREFIX)) != 0) {
        return 0;
    }
    return (mac[5] >= 1 && mac[5] <= CSI_NUM_TX) ? mac[5] : 0;
}

/* Find our "CSI2" marker in the frame payload and read the TX ID and sequence
 * number after it. Searching (instead of a fixed offset) survives ESP-NOW header changes. */
static bool find_payload(const uint8_t *p, uint16_t n, uint8_t *tx_id, uint32_t *seq)
{
    if (p == NULL) {
        return false;
    }
    for (size_t i = 0; i + sizeof(csi_payload_t) <= n && i < 64; i++) {
        if (memcmp(p + i, CSI_MAGIC, 4) == 0) {
            csi_payload_t pl;
            memcpy(&pl, p + i, sizeof(pl)); /* memcpy: p + i may be unaligned */
            *tx_id = pl.tx_id;
            *seq = pl.seq;
            return true;
        }
    }
    return false;
}

/* Runs in the Wi-Fi task: keep it short. */
static void csi_cb(void *ctx, wifi_csi_info_t *info)
{
    if (info == NULL || info->buf == NULL) {
        return;
    }
    int id = tx_id_of(info->mac);
    if (id == 0) {
        s_other_frames++;
        return;
    }
    int i = id - 1;

    static csi_record_t rec; /* static keeps 400+ bytes off the Wi-Fi task stack */
    static bool have_last[CSI_NUM_TX];
    static uint32_t last_seq[CSI_NUM_TX];

    uint8_t payload_id = 0;
    uint32_t seq = 0;
    if (find_payload(info->payload, info->payload_len, &payload_id, &seq) && payload_id == id) {
        if (have_last[i] && seq > last_seq[i] + 1) {
            s_link_lost[i] += seq - last_seq[i] - 1;
        }
        last_seq[i] = seq; /* a smaller seq means this TX rebooted: just restart counting */
        have_last[i] = true;
        rec.seq = seq;
    } else {
        s_link_no_seq[i]++; /* no marker, an old payload format, or an ID that disagrees with the MAC */
        rec.seq = -1;
    }

    const wifi_pkt_rx_ctrl_t *rx = &info->rx_ctrl;
    rec.tx_id = (uint8_t)id;
    rec.rx_us = rx->timestamp;
    rec.rssi = rx->rssi;
    rec.noise_floor = rx->noise_floor;
    rec.rate = rx->rate;
    rec.sig_mode = rx->sig_mode;
    rec.mcs = rx->mcs;
    rec.cwb = rx->cwb;
    rec.stbc = rx->stbc;
    rec.channel = rx->channel;
    rec.secondary_channel = rx->secondary_channel;
    rec.rx_state = rx->rx_state;
    rec.first_word_invalid = info->first_word_invalid;
    rec.len = info->len < CSI_MAX_LEN ? info->len : CSI_MAX_LEN;
    memcpy(rec.buf, info->buf, rec.len);

    s_link_frames[i]++;
    if (xQueueSend(s_queue, &rec, 0) != pdTRUE) {
        s_queue_drops++;
    }
}

static size_t b64_encode(char *dst, const uint8_t *src, size_t n)
{
    static const char T[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    size_t o = 0, i = 0;
    for (; i + 2 < n; i += 3) {
        uint32_t v = ((uint32_t)src[i] << 16) | ((uint32_t)src[i + 1] << 8) | src[i + 2];
        dst[o++] = T[(v >> 18) & 63];
        dst[o++] = T[(v >> 12) & 63];
        dst[o++] = T[(v >> 6) & 63];
        dst[o++] = T[v & 63];
    }
    if (i < n) {
        uint32_t v = (uint32_t)src[i] << 16;
        if (i + 1 < n) {
            v |= (uint32_t)src[i + 1] << 8;
        }
        dst[o++] = T[(v >> 18) & 63];
        dst[o++] = T[(v >> 12) & 63];
        dst[o++] = (i + 1 < n) ? T[(v >> 6) & 63] : '=';
        dst[o++] = '=';
    }
    return o;
}

static char s_line[128 + ((CSI_MAX_LEN + 2) / 3) * 4 + 16]; /* header + base64 + "*XXXX\n" */

/* Only the subcarriers that carry signal, in ascending k. In the 256-byte record each
 * 64-entry block is stored as k = 0..31, -32..-1 and each entry is (imag, real). */
static size_t compact_csi(const int8_t *buf, int8_t *out)
{
    memcpy(out, buf + 2 * 38, 2 * 26);              /* LLTF   k = -26..-1  (entries 38..63) */
    memcpy(out + 52, buf + 2 * 1, 2 * 26);          /* LLTF   k =  +1..+26 (entries 1..26) */
    memcpy(out + 104, buf + 128 + 2 * 36, 2 * 28);  /* HT-LTF k = -28..-1  (entries 36..63) */
    memcpy(out + 160, buf + 128 + 2 * 1, 2 * 28);   /* HT-LTF k =  +1..+28 (entries 1..28) */
    return COMPACT_LEN;
}

/* The rx_ctrl fields of a record packed into 20 bits, printed as 6 hex digits. */
static uint32_t record_flags(const csi_record_t *r)
{
    return (uint32_t)(r->sig_mode & 1) | (uint32_t)(r->cwb & 1) << 1 | (uint32_t)(r->stbc & 1) << 2 |
           (uint32_t)(r->first_word_invalid & 1) << 3 | (uint32_t)(r->rx_state != 0) << 4 |
           (uint32_t)(r->secondary_channel & 3) << 5 | (uint32_t)(r->mcs & 0xF) << 7 |
           (uint32_t)(r->channel & 0xF) << 11 | (uint32_t)(r->rate & 0x1F) << 15;
}

static volatile bool s_force_full; /* load test: send full CSI lines (serial_format 3 style) */

static void print_stats(int64_t now_us, unsigned queue_max)
{
    uint32_t frames = 0, lost = 0, no_seq = 0;
    for (int i = 0; i < CSI_NUM_TX; i++) {
        frames += s_link_frames[i];
        lost += s_link_lost[i];
        no_seq += s_link_no_seq[i];
    }
    /* Totals over all TXs, same fields as firmware 0.2.0. */
    csi_emitf("STAT,%" PRId64 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%u",
              now_us / 1000, frames, s_other_frames, lost, s_queue_drops, no_seq, queue_max);
    /* Then one line per TX, including TXs never heard (all zeros). */
    for (int i = 0; i < CSI_NUM_TX; i++) {
        csi_emitf("LINK,%" PRId64 ",%d,%" PRIu32 ",%" PRIu32 ",%" PRIu32,
                  now_us / 1000, i + 1, s_link_frames[i], s_link_lost[i], s_link_no_seq[i]);
    }
}

static void print_task(void *arg)
{
    static csi_record_t rec;
    UBaseType_t queue_max = 0;
    int64_t next_stat_us = esp_timer_get_time() + 1000000;

    for (;;) {
        if (xQueueReceive(s_queue, &rec, pdMS_TO_TICKS(50)) == pdTRUE) {
            UBaseType_t waiting = uxQueueMessagesWaiting(s_queue);
            if (waiting > queue_max) {
                queue_max = waiting;
            }
            int n;
            if (rec.len == 256 && !s_force_full) { /* the usual HT20 record: LLTF + HT-LTF */
                static int8_t compact[COMPACT_LEN];
                n = snprintf(s_line, sizeof(s_line), "C,%u,%" PRId64 ",%" PRIu32 ",%d,%d,%06" PRIX32 ",",
                             rec.tx_id, rec.seq, rec.rx_us, rec.rssi, rec.noise_floor, record_flags(&rec));
                n += b64_encode(s_line + n, (const uint8_t *)compact, compact_csi(rec.buf, compact));
            } else { /* anything else goes out whole, so nothing is lost */
                n = snprintf(s_line, sizeof(s_line),
                             "CSI,%u,%" PRId64 ",%" PRIu32 ",%d,%d,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,",
                             rec.tx_id, rec.seq, rec.rx_us, rec.rssi, rec.noise_floor, rec.rate, rec.sig_mode,
                             rec.mcs, rec.cwb, rec.stbc, rec.channel, rec.secondary_channel,
                             rec.rx_state, rec.first_word_invalid, rec.len);
                n += b64_encode(s_line + n, (const uint8_t *)rec.buf, rec.len);
            }
            csi_emit(s_line, n, sizeof(s_line));
        }

        int64_t now_us = esp_timer_get_time();
        if (now_us >= next_stat_us) {
            print_stats(now_us, (unsigned)queue_max);
            queue_max = 0;
            while (next_stat_us <= now_us) {
                next_stat_us += 1000000;
            }
        }
    }
}

#ifdef CSI_LOADTEST
/* Load test (D-028): synthetic records through the normal queue and print task at stepped
 * rates, to measure how many compact lines per second the serial link carries cleanly.
 * Host side: tools/serial_loadtest.py. The last step repeats 300/s with full (format 3) lines. */
static const struct { int rate; bool full; } LOAD_STEPS[] = {
    {150, false}, {300, false}, {400, false}, {450, false}, {600, false}, {300, true},
};
#define LOAD_STEP_S 20

static void load_task(void *arg)
{
    static csi_record_t rec;
    uint32_t r = 12345;
    for (int i = 0; i < 256; i++) {
        r = r * 1103515245u + 12345u;
        rec.buf[i] = (int8_t)(r >> 24);
    }
    rec.len = 256;
    rec.sig_mode = 1;
    rec.channel = CSI_WIFI_CHANNEL;
    rec.first_word_invalid = 1;
    rec.rssi = -50;
    rec.noise_floor = -96;
    uint32_t seq[CSI_NUM_TX] = {0};
    vTaskDelay(pdMS_TO_TICKS(3000));
    for (size_t step = 0; step < sizeof(LOAD_STEPS) / sizeof(LOAD_STEPS[0]); step++) {
        int rate = LOAD_STEPS[step].rate;
        s_force_full = LOAD_STEPS[step].full;
        csi_emitf("INFO,loadtest_step=%u,rate=%d,lines=%s,seconds=%d", (unsigned)step, rate,
                  LOAD_STEPS[step].full ? "full" : "compact", LOAD_STEP_S);
        TickType_t last = xTaskGetTickCount();
        int64_t t_end = esp_timer_get_time() + (int64_t)LOAD_STEP_S * 1000000;
        uint64_t ms = 0, sent = 0;
        while (esp_timer_get_time() < t_end) {
            ms++;
            while (sent < ms * (uint64_t)rate / 1000) {
                int i = (int)(sent % CSI_NUM_TX);
                rec.tx_id = (uint8_t)(i + 1);
                rec.seq = seq[i]++;
                rec.rx_us = (uint32_t)esp_timer_get_time();
                rec.buf[4] = (int8_t)sent; /* vary the content a little */
                s_link_frames[i]++;
                if (xQueueSend(s_queue, &rec, 0) != pdTRUE) {
                    s_queue_drops++;
                }
                sent++;
            }
            xTaskDelayUntil(&last, 1);
        }
    }
    s_force_full = false;
    csi_emitf("INFO,loadtest=done");
    vTaskDelete(NULL);
}
#endif

static __attribute__((unused)) void csi_init(void)
{
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));
    wifi_csi_config_t cfg = {
        .lltf_en = true,
        .htltf_en = true,
        .stbc_htltf2_en = true,
        .ltf_merge_en = CSI_LTF_MERGE,
        .channel_filter_en = CSI_CHAN_FILTER,
        .manu_scale = false, /* automatic scaling per packet: amplitudes need normalising later */
        .shift = 0,
    };
    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(csi_cb, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));
}

void app_main(void)
{
    nvs_init();
    wifi_init();

    uint8_t board_mac[6];
    ESP_ERROR_CHECK(esp_read_mac(board_mac, ESP_MAC_WIFI_STA));
    wifi_country_t country = {0};
    ESP_ERROR_CHECK(esp_wifi_get_country(&country));

    /* "1a:00:00:00:00:01/1a:00:00:00:00:02/..." : the MAC of every TX this RX listens to. */
    char tx_macs[CSI_NUM_TX * 18 + 1] = "";
    size_t o = 0;
    for (int id = 1; id <= CSI_NUM_TX && o < sizeof(tx_macs); id++) {
        const uint8_t m[6] = CSI_TX_MAC(id);
        o += (size_t)snprintf(tx_macs + o, sizeof(tx_macs) - o, "%s" MACSTR, id > 1 ? "/" : "", MAC2STR(m));
    }

    csi_emitf("INFO,fw=csi_rx,ver=%s,idf=%s,board_mac=" MACSTR ",n_tx=%d,tx_macs=%s,tx_rate_hz=%d"
              ",channel=%d,bw=HT20,lltf=1,htltf=1,ltf_merge=%d,chan_filter=%d,payload=%s,serial_format=%d"
              ",country=%.2s,country_channels=%d-%d%s",
              CSI_FW_VERSION, esp_get_idf_version(), MAC2STR(board_mac), CSI_NUM_TX, tx_macs, CSI_TX_RATE_HZ,
              CSI_WIFI_CHANNEL, CSI_LTF_MERGE, CSI_CHAN_FILTER, CSI_MAGIC, CSI_SERIAL_FORMAT,
              country.cc, country.schan, country.schan + country.nchan - 1,
#ifdef CSI_LOADTEST
              ",loadtest=1"
#else
              ""
#endif
    );

#ifndef CSI_LOADTEST
    channel_survey();
#endif
    ESP_ERROR_CHECK(esp_wifi_set_channel(CSI_WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE));

    s_queue = xQueueCreate(QUEUE_DEPTH, sizeof(csi_record_t));
    if (s_queue == NULL) {
        csi_emitf("INFO,error=queue_alloc_failed");
        abort();
    }
    xTaskCreatePinnedToCore(print_task, "csi_print", 4096, NULL, 5, NULL, 1);

#ifdef CSI_LOADTEST
    xTaskCreatePinnedToCore(load_task, "csi_load", 4096, NULL, 5, NULL, 0);
    esp_log_level_set("*", ESP_LOG_WARN);
    csi_emitf("INFO,status=loadtest");
    return;
#endif
    csi_init();
    esp_log_level_set("*", ESP_LOG_WARN); /* keep the stream machine-readable */
    csi_emitf("INFO,status=streaming");
}

/*
 * CSI TX firmware.
 *
 * Broadcasts a small ESP-NOW frame CSI_TX_RATE_HZ times per second on a fixed
 * channel at a fixed PHY rate. The RX computes CSI from these frames. Up to
 * CSI_NUM_TX boards run this firmware at once (D-023); each is built with its
 * own ID (tools/fw.sh build tx --id N), sends from its own MAC address
 * 1a:00:00:00:00:0N, and puts the ID and a sequence number in every frame, so
 * the RX can tell the links apart and measure each one's packet loss.
 *
 * Serial output; every line ends with "*XXXX", a CRC-16 of the line (csi_serial.h):
 *   INFO,key=value,...                               once at boot (includes tx_id)
 *   TXSTAT,<uptime_ms>,<seq>,<sent_ok>,<send_err>    once per second
 *
 * Based on Espressif esp-csi examples/get-started/csi_send.
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_now.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#include "csi_link.h"
#include "csi_serial.h"

/* Set by the build: tools/fw.sh passes -D CSI_TX_ID=N, main/CMakeLists.txt turns it into a define. */
#ifndef CSI_TX_ID
#error "CSI_TX_ID is not set: build the TX with tools/fw.sh build tx --id N"
#endif
_Static_assert(CSI_TX_ID >= 1 && CSI_TX_ID <= CSI_NUM_TX, "CSI_TX_ID must be 1..CSI_NUM_TX");

static const uint8_t TX_MAC[6] = CSI_TX_MAC(CSI_TX_ID);
static const uint8_t BROADCAST[6] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};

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
    ESP_ERROR_CHECK(esp_wifi_set_channel(CSI_WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_mac(WIFI_IF_STA, TX_MAC));
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(CSI_TX_POWER_QDBM));
}

static void espnow_init(void)
{
    ESP_ERROR_CHECK(esp_now_init());
    esp_now_peer_info_t peer = {
        .channel = CSI_WIFI_CHANNEL,
        .ifidx = WIFI_IF_STA,
        .encrypt = false,
    };
    memcpy(peer.peer_addr, BROADCAST, sizeof(BROADCAST));
    ESP_ERROR_CHECK(esp_now_add_peer(&peer));

    /* Without this, ESP-NOW picks its own rate and the CSI layout can change. */
    esp_now_rate_config_t rate = {
        .phymode = CSI_PHY_MODE,
        .rate = CSI_PHY_RATE,
        .ersu = false,
        .dcm = false,
    };
    ESP_ERROR_CHECK(esp_now_set_peer_rate_config(BROADCAST, &rate));
}

static void tx_task(void *arg)
{
    csi_payload_t pkt = {0};
    memcpy(pkt.magic, CSI_MAGIC, sizeof(pkt.magic));
    pkt.tx_id = CSI_TX_ID;
    uint32_t sent_ok = 0, send_err = 0;
    const TickType_t period = pdMS_TO_TICKS(1000 / CSI_TX_RATE_HZ);
    TickType_t last_wake = xTaskGetTickCount();
    int64_t next_stat_us = esp_timer_get_time() + 1000000;

    for (uint32_t seq = 0;; seq++) {
        pkt.seq = seq;
        if (esp_now_send(BROADCAST, (const uint8_t *)&pkt, sizeof(pkt)) == ESP_OK) {
            sent_ok++;
        } else {
            send_err++; /* usually ESP_ERR_ESPNOW_NO_MEM: channel too busy to keep up */
        }

        int64_t now_us = esp_timer_get_time();
        if (now_us >= next_stat_us) {
            csi_emitf("TXSTAT,%" PRId64 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32, now_us / 1000, seq, sent_ok, send_err);
            while (next_stat_us <= now_us) {
                next_stat_us += 1000000;
            }
        }
        xTaskDelayUntil(&last_wake, period);
    }
}

void app_main(void)
{
    nvs_init();
    wifi_init();
    espnow_init();

    uint8_t board_mac[6];
    ESP_ERROR_CHECK(esp_read_mac(board_mac, ESP_MAC_WIFI_STA));
    int8_t power_qdbm = 0;
    ESP_ERROR_CHECK(esp_wifi_get_max_tx_power(&power_qdbm));
    wifi_country_t country = {0};
    ESP_ERROR_CHECK(esp_wifi_get_country(&country));

    csi_emitf("INFO,fw=csi_tx,ver=%s,idf=%s,tx_id=%d,board_mac=" MACSTR ",tx_mac=" MACSTR
              ",channel=%d,bw=HT20,phy=HT20_MCS0_LGI,rate_hz=%d,tx_power_qdbm=%d,payload=%s,serial_format=%d"
              ",country=%.2s,country_channels=%d-%d",
              CSI_FW_VERSION, esp_get_idf_version(), CSI_TX_ID, MAC2STR(board_mac), MAC2STR(TX_MAC),
              CSI_WIFI_CHANNEL, CSI_TX_RATE_HZ, power_qdbm, CSI_MAGIC, CSI_SERIAL_FORMAT,
              country.cc, country.schan, country.schan + country.nchan - 1);

    /* Keep the serial stream machine-readable: only warnings and errors from here on. */
    esp_log_level_set("*", ESP_LOG_WARN);
    xTaskCreatePinnedToCore(tx_task, "csi_tx", 4096, NULL, 5, NULL, 1);
}

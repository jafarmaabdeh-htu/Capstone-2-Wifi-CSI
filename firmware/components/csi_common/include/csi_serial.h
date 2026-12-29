/*
 * Serial line output shared by the TX and RX firmware.
 *
 * Every protocol line ends with "*XXXX": the CRC-16/CCITT-FALSE (polynomial
 * 0x1021, initial value 0xFFFF) of all text before the '*', as 4 uppercase hex
 * digits. The host discards lines whose checksum does not match, so a byte
 * lost on the USB-serial link can never turn into a silently wrong number.
 * Python equivalent: binascii.crc_hqx(text.encode(), 0xFFFF).
 */
#pragma once

#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* 1 = no checksums (fw 0.1.0); 2 = "*XXXX" checksum on every line (fw 0.2.0);
 * 3 = as 2, plus tx_id as the first field of every CSI line and per-TX LINK lines (fw 0.3.0);
 * 4 = as 3, but CSI records as compact "C,..." lines with only the valid subcarriers (fw 0.4.0). */
#define CSI_SERIAL_FORMAT 4

static inline uint16_t csi_crc16(const char *p, size_t n)
{
    uint16_t crc = 0xFFFF;
    while (n--) {
        crc ^= (uint16_t)((uint8_t)*p++) << 8;
        for (int b = 0; b < 8; b++) {
            crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
        }
    }
    return crc;
}

/* Append "*XXXX\n" to the first len characters of line (cap = buffer size) and write it. */
static inline void csi_emit(char *line, size_t len, size_t cap)
{
    int n = snprintf(line + len, cap - len, "*%04X\n", csi_crc16(line, len));
    fwrite(line, 1, len + (n > 0 ? (size_t)n : 0), stdout);
    fflush(stdout);
}

/* printf-style protocol line, without the trailing newline. For short lines. */
static inline void csi_emitf(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
static inline void csi_emitf(const char *fmt, ...)
{
    char buf[384];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf, sizeof(buf) - 8, fmt, ap);
    va_end(ap);
    if (n < 0) {
        return;
    }
    size_t len = (size_t)n < sizeof(buf) - 8 ? (size_t)n : sizeof(buf) - 9; /* truncated lines stay consistent */
    csi_emit(buf, len, sizeof(buf));
}

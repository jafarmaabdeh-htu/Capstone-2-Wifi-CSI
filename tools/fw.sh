#!/usr/bin/env bash
# Build, flash and monitor the CSI firmware.
#
#   tools/fw.sh build   rx | tx --id N [--rate R]       N = TX ID 1-3 (D-025), R = packets/s (default 100)
#   tools/fw.sh flash   rx <port> | tx <port> --id N [--rate R]   build if needed, then flash
#   tools/fw.sh monitor rx|tx <port>                      serial monitor, exit with Ctrl+]
#   tools/fw.sh ports                                     list USB serial ports
#   tools/fw.sh flash   rx <port> --loadtest              RX that sends synthetic records (D-028)
#
# Each TX ID and rate gets its own build folder (build-tx1-r100, ...), so building
# one never overwrites another.
#
# Why the mirror folder: ESP-IDF cannot build a project whose path contains
# spaces, and this folder used to be named "CSI Wifi " (D-010). It is now
# CSIWifi, but the mirror stays: it works and keeps build output out of the
# project. firmware/ here stays the only copy you edit; every run first syncs
# it to ~/esp/build/csi-wifi-fw/ and builds there.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MIRROR="$HOME/esp/build/csi-wifi-fw"
NUM_TX=3  # keep in step with CSI_NUM_TX in firmware/components/csi_common/include/csi_link.h

usage() {
    sed -n '4,8p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
}

cmd="${1:-}"

if [[ "$cmd" == "ports" ]]; then
    # nullglob: a pattern with no match expands to nothing. (`ls` with all three
    # patterns exits non-zero when any one of them matches nothing, so the
    # "no ports" message used to print under a port it had just listed.)
    shopt -s nullglob
    ports=(/dev/cu.usbserial* /dev/cu.usbmodem* /dev/cu.wchusbserial*)
    shopt -u nullglob
    if (( ${#ports[@]} > 0 )); then
        printf '%s\n' "${ports[@]}"
    else
        echo "No USB serial ports found. Is the board plugged in with a data cable?"
    fi
    exit 0
fi

case "$cmd" in
    build | flash | monitor) ;;
    *) usage ;;
esac
role="${2:-}"
shift 2 2>/dev/null || usage
port=""
tx_id=""
rate=""
loadtest=0
while (( $# > 0 )); do
    case "$1" in
        --id) [[ $# -ge 2 ]] || usage; tx_id="$2"; shift 2 ;;
        --id=*) tx_id="${1#--id=}"; shift ;;
        --rate) [[ $# -ge 2 ]] || usage; rate="$2"; shift 2 ;;
        --rate=*) rate="${1#--rate=}"; shift ;;
        --loadtest) loadtest=1; shift ;;
        -*) usage ;;
        *) [[ -z "$port" ]] || usage; port="$1"; shift ;;
    esac
done

case "$role" in
    rx)
        proj=csi_rx
        [[ -z "$tx_id" && -z "$rate" ]] || { echo "--id and --rate are for TX boards only"; exit 1; }
        if (( loadtest )); then
            build_dir=build-loadtest
            defines=(-D "CSI_LOADTEST=1")
        else
            build_dir=build
            defines=()
        fi
        ;;
    tx)
        proj=csi_tx
        if [[ -z "$tx_id" && "$cmd" == "monitor" ]]; then
            tx_id=1  # the monitor only uses the build for decoding crash backtraces
        fi
        if ! [[ "$tx_id" =~ ^[0-9]+$ ]] || (( tx_id < 1 || tx_id > NUM_TX )); then
            echo "TX boards need an ID: --id N with N from 1 to $NUM_TX (see firmware/README.md)"
            exit 1
        fi
        (( loadtest == 0 )) || { echo "--loadtest is for the RX only"; exit 1; }
        rate="${rate:-100}"
        if ! [[ "$rate" =~ ^[0-9]+$ ]] || (( rate < 10 || rate > 250 || 1000 % rate != 0 )); then
            echo "--rate must divide 1000 and lie between 10 and 250 (e.g. 50, 100, 125, 200, 250)"
            exit 1
        fi
        build_dir="build-tx$tx_id-r$rate"
        defines=(-D "CSI_TX_ID=$tx_id" -D "CSI_TX_RATE_HZ=$rate")
        ;;
    *) usage ;;
esac
[[ "$cmd" == "build" || -n "$port" ]] || usage

# ESP-IDF's export.sh is not written for `set -eu`.
set +eu
# shellcheck disable=SC1091
source "$ROOT/tools/idf_env.sh" >/dev/null
set -eu
command -v idf.py >/dev/null || { echo "ESP-IDF environment failed to load (see tools/idf_env.sh)"; exit 1; }

mkdir -p "$MIRROR"
rsync -a --delete --exclude 'build*/' --exclude 'sdkconfig' --exclude 'sdkconfig.old' \
    "$ROOT/firmware/" "$MIRROR/"

P="$MIRROR/$proj"
# sdkconfig is generated from sdkconfig.defaults: regenerate it when the defaults change.
if [[ -f "$P/sdkconfig" && "$P/sdkconfig.defaults" -nt "$P/sdkconfig" ]]; then
    rm -f "$P/sdkconfig"
fi

idf=(idf.py -C "$P" -B "$P/$build_dir" ${defines[@]+"${defines[@]}"})
case "$cmd" in
    build) "${idf[@]}" build ;;
    # 921600 fails on the CH340 boards (through a USB hub) right after esptool
    # switches speed; 460800 is reliable. Override with FLASH_BAUD=... if needed.
    flash) "${idf[@]}" -p "$port" -b "${FLASH_BAUD:-460800}" flash ;;
    monitor) "${idf[@]}" -p "$port" monitor ;;
    *) usage ;;
esac

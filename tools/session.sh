#!/usr/bin/env bash
# One command for a recording session at the new site (docs/test_day_session.md):
#
#   tools/session.sh              check the three TXs, then start the session page
#   tools/session.sh --lan        same, and let a phone on the same Wi-Fi open the page
#
#   1. checks that the RX (pink, on the Mac's cable) hears all three TXs, ~25 s,
#      and says in plain words which board to look at if one is missing;
#   2. starts the session page (phase1/session/session.py) and keeps the Mac awake;
#   3. opens http://localhost:8792 in the browser.
# Needs no internet. Extra arguments go to session.py. Stop with Ctrl+C.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$HOME/.venvs/csi-wifi/bin/python"
cd "$ROOT" || exit 1

[[ -x "$PY" ]] || { echo "Python environment missing: $PY (docs/phase0_setup.md, section 2)"; exit 1; }

shopt -s nullglob
ports=(/dev/cu.usbserial* /dev/cu.wchusbserial*)
shopt -u nullglob
if (( ${#ports[@]} == 0 )); then
    echo "No board on the Mac's USB. Plug the PINK board (the receiver) into the Mac, then run this again."
    exit 1
fi
if (( ${#ports[@]} > 1 )); then
    echo "More than one board on USB (${ports[*]}). Leave only the PINK board plugged in, then run this again."
    exit 1
fi
port="${ports[0]}"

stamp="$(date +%Y-%m-%d_%H%M%S)"
mkdir -p phase1/logs
check_txt="phase1/logs/${stamp}_session_check.txt"
check_json="phase1/logs/${stamp}_session_check.json"

echo "Step 1 of 2: checking that the receiver hears the three transmitters (about 25 seconds)..."
"$PY" tools/check_stream.py --port "$port" --expect-tx 1,2,3 --json "$check_json" > "$check_txt" 2>&1
status=$?
if (( status == 2 )) || [[ ! -s "$check_json" ]]; then
    echo "Could not read the board on $port. Is another program (the demo?) still running? Details: $check_txt"
    exit 1
fi

"$PY" - "$check_json" <<'EOF'
import json, sys
s = json.load(open(sys.argv[1]))
board = s.get("board", {})
BOARDS = {"1": ("orange", "Room C's door"), "2": ("white", "Room B's door"), "3": ("yellow", "Room A's door")}
if board.get("fw") != "csi_rx":
    if board.get("fw") == "csi_tx":
        print(f"The board on USB is a transmitter (TX{board.get('tx_id', '?')}), not the receiver.")
    else:
        print("The board on USB did not answer like the receiver.")
    print("Plug the PINK board into the Mac instead, then run this again.")
    sys.exit(3)
print(f"  receiver: pink board, firmware {board.get('ver')}, channel {board.get('channel')}")
bad = 0
for tx in ("1", "2", "3"):
    colour, door = BOARDS[tx]
    t = s.get("tx", {}).get(tx, {"heard": False})
    if not t.get("heard"):
        bad += 1
        print(f"  TX{tx} ({colour}, {door}): NOT HEARD. Check that its cell is in the holder, red lead on 5V/VIN,")
        print(f"      black on GND, and the power light is on. If it is, unplug and reconnect the cell.")
    elif t.get("ok"):
        print(f"  TX{tx} ({colour}, {door}): OK, {t['rate']:.0f} packets/s, {100 * t['loss']:.1f} % lost")
    else:
        bad += 1
        print(f"  TX{tx} ({colour}, {door}): heard but weak: " + "; ".join(t.get("fails", [])))
        print(f"      A low rate or reboots usually mean a flat cell: charge or swap it.")
sys.exit(1 if bad else 0)
EOF
verdict=$?
if (( verdict == 3 )); then
    exit 1
fi
if (( verdict != 0 )); then
    echo
    echo "Not every transmitter is OK (full report: $check_txt)."
    echo "Fix it and run this again, or press Enter to start the session anyway (Ctrl+C to stop)."
    read -r _
else
    echo "  All three transmitters OK."
fi

echo
echo "Step 2 of 2: starting the session page. The page opens in the browser in a few seconds."
echo "Keep the Mac's lid open; it is kept awake while the session runs. Stop with Ctrl+C."
(sleep 5; open "http://localhost:8792") &
exec caffeinate -dims "$PY" phase1/session/session.py --port "$port" "$@"

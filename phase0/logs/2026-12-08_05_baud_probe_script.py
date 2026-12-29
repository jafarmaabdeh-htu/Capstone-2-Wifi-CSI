import sys, time, serial
port = sys.argv[1]
for baud in (115200, 230400, 460800, 921600, 1000000, 1500000, 2000000):
    s = serial.Serial(); s.port, s.baudrate, s.timeout = port, baud, 0.2
    s.dtr = s.rts = False; s.open(); s.reset_input_buffer()
    s.rts = True; time.sleep(0.1); s.rts = False          # reboot the board
    data = b""; t = time.time()
    while time.time() - t < 6: data += s.read(4096)
    s.close()
    ok = sum(32 <= b < 127 or b in (10, 13) for b in data) / max(len(data), 1)
    lines = [l for l in data.decode("ascii", "replace").splitlines() if l.startswith(("INFO", "SCAN", "STAT"))]
    print(f"{baud:>8} baud: {len(data):6d} bytes, {100*ok:5.1f}% printable, protocol lines: {len(lines)}" + (f"  e.g. {lines[0][:90]}" if lines else ""))

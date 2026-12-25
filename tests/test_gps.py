#!/usr/bin/env python3
"""Standalone test for NEO-6M / NEO-7 GPS module.

Wiring (UART): VCC=5V (4), RX=GPIO 14 TXD (8), GND=9, TX=GPIO 15 RXD (10)
Alternative:   USB-TTL adapter on any Pi 4 USB-A port (/dev/ttyUSB0)
"""

import argparse
import os
import time
from typing import Optional
import serial

CANDIDATE_PORTS = ("/dev/ttyUSB0", "/dev/ttyUSB1", "/dev/serial0", "/dev/ttyAMA0")


def pick_port(requested: Optional[str]) -> Optional[str]:
    if requested:
        return requested
    for path in CANDIDATE_PORTS:
        if os.path.exists(path):
            return path
    return None


def checksum_ok(line: str) -> bool:
    if not line.startswith("$") or "*" not in line:
        return False
    body, csum = line[1:].split("*", 1)
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    try:
        return calc == int(csum.strip()[:2], 16)
    except ValueError:
        return False


def parse_coord(raw: str, hemi: str) -> Optional[float]:
    if not raw or hemi not in ("N", "S", "E", "W"):
        return None
    deg_len = 2 if hemi in ("N", "S") else 3
    if len(raw) <= deg_len:
        return None
    try:
        val = float(raw[:deg_len]) + float(raw[deg_len:]) / 60.0
    except ValueError:
        return None
    return -val if hemi in ("S", "W") else val


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone NEO-6M/7 GPS test")
    parser.add_argument("--port", default=None, help="Override serial port (e.g. /dev/serial0)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud rate (default: 9600)")
    parser.add_argument("--raw", action="store_true", help="Print raw NMEA sentences")
    parser.add_argument("--timeout", type=float, default=0.0, help="Stop after N seconds (0 = until Ctrl+C)")
    args = parser.parse_args()

    dev = pick_port(args.port)
    if not dev or not os.path.exists(dev):
        print(f"FAIL: GPS port not found ({dev or 'none of ' + ', '.join(CANDIDATE_PORTS)}).")
        return

    print(f"Listening on {dev} @ {args.baud} bps (Ctrl+C to stop)...")
    start = time.monotonic()
    last_print = 0.0
    warned_silent = False
    nmea_count = 0
    state = {"fix": False, "lat": None, "lon": None, "sats": 0, "alt_m": 0.0, "spd_kmh": 0.0}

    try:
        with serial.Serial(dev, baudrate=args.baud, timeout=1.0) as ser:
            while True:
                now = time.monotonic()
                if args.timeout > 0 and (now - start) >= args.timeout:
                    break

                raw_bytes = ser.readline()
                if not raw_bytes:
                    if not warned_silent and nmea_count == 0 and (now - start) >= 5.0:
                        warned_silent = True
                        print(
                            "WARN: No data received after 5 s. Check TX->RX crossover, power, "
                            "baud rate, and that serial login shell is disabled."
                        )
                    continue

                line = raw_bytes.decode("ascii", errors="ignore").strip()
                if not line.startswith("$"):
                    continue

                if args.raw:
                    print(line)

                if not checksum_ok(line):
                    continue

                nmea_count += 1
                parts = line.split("*")[0].split(",")
                kind = parts[0][3:6] if len(parts[0]) >= 6 else ""

                if kind == "GGA" and len(parts) >= 10:
                    state["fix"] = parts[6] not in ("", "0")
                    try:
                        state["sats"] = int(parts[7]) if parts[7] else 0
                    except ValueError:
                        state["sats"] = 0
                    try:
                        state["alt_m"] = float(parts[9]) if parts[9] else 0.0
                    except ValueError:
                        pass
                    if state["fix"]:
                        state["lat"] = parse_coord(parts[2], parts[3])
                        state["lon"] = parse_coord(parts[4], parts[5])

                elif kind == "RMC" and len(parts) >= 8:
                    if parts[2] == "A":
                        state["fix"] = True
                        state["lat"] = parse_coord(parts[3], parts[4])
                        state["lon"] = parse_coord(parts[5], parts[6])
                        try:
                            state["spd_kmh"] = float(parts[7]) * 1.852 if parts[7] else 0.0
                        except ValueError:
                            pass
                    elif parts[2] == "V":
                        state["fix"] = False

                if not args.raw and (now - last_print) >= 1.0:
                    last_print = now
                    if state["fix"] and state["lat"] is not None and state["lon"] is not None:
                        print(
                            f"FIX | sats={state['sats']:>2} | "
                            f"lat={state['lat']:.6f}, lon={state['lon']:.6f} | "
                            f"alt={state['alt_m']:.1f}m | spd={state['spd_kmh']:.1f} km/h"
                        )
                    else:
                        print(
                            f"NO FIX (NMEA OK, {nmea_count} msgs, sats={state['sats']}) "
                            "-- move antenna near a window/outdoors"
                        )
    except serial.SerialException as exc:
        print(f"FAIL: Serial error on {dev}: {exc}")
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

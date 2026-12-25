#!/usr/bin/env python3
"""Standalone test for MPU-6050 / GY-521 IMU on I2C-1 (0x68).

Wiring (BCM / Physical Pin):
  VCC=3.3V (1), SDA=GPIO 2 (3), SCL=GPIO 3 (5), GND=6
"""

import argparse
import math
import struct
import time
import smbus2

PWR_MGMT_1 = 0x6B
GYRO_CONFIG = 0x1B
ACCEL_CONFIG = 0x1C
ACCEL_XOUT_H = 0x3B
WHO_AM_I = 0x75


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone MPU-6050 IMU test")
    parser.add_argument("--bus", type=int, default=1, help="I2C bus number (default: 1)")
    parser.add_argument("--addr", type=lambda x: int(x, 0), default=0x68, help="I2C address (default: 0x68)")
    parser.add_argument("--hz", type=float, default=5.0, help="Print rate in Hz (default: 5)")
    parser.add_argument("--spike-g", type=float, default=1.8, help="Highlight |g| above this value")
    args = parser.parse_args()

    interval = 1.0 / max(0.5, args.hz)

    try:
        bus = smbus2.SMBus(args.bus)
    except FileNotFoundError:
        print(f"FAIL: /dev/i2c-{args.bus} not found. Enable I2C via `sudo raspi-config`.")
        return

    with bus:
        try:
            who = bus.read_byte_data(args.addr, WHO_AM_I)
            print(f"WHO_AM_I (0x75) = 0x{who:02X}" + ("" if who == 0x68 else " (expected 0x68; may be a clone)"))

            bus.write_byte_data(args.addr, PWR_MGMT_1, 0x00)    # Wake up
            bus.write_byte_data(args.addr, GYRO_CONFIG, 0x00)   # +/-250 dps (131 LSB/dps)
            bus.write_byte_data(args.addr, ACCEL_CONFIG, 0x00)  # +/-2g (16384 LSB/g)
            time.sleep(0.05)
        except OSError as exc:
            print(f"FAIL: Cannot talk to 0x{args.addr:02X} on I2C-{args.bus}: {exc}")
            print("Check VCC(1), SDA(3), SCL(5), GND(6) and run `i2cdetect -y 1`.")
            return

        print("Streaming live readings (Ctrl+C to stop). Flat at rest should show |g| ~ 1.00g.\n")
        try:
            while True:
                raw = bus.read_i2c_block_data(args.addr, ACCEL_XOUT_H, 14)
                ax_r, ay_r, az_r, temp_r, gx_r, gy_r, gz_r = struct.unpack(">hhhhhhh", bytes(raw))

                ax, ay, az = ax_r / 16384.0, ay_r / 16384.0, az_r / 16384.0
                gx, gy, gz = gx_r / 131.0, gy_r / 131.0, gz_r / 131.0
                temp_c = temp_r / 340.0 + 36.53
                g_total = math.sqrt(ax * ax + ay * ay + az * az)
                roll = math.degrees(math.atan2(ay, az))
                pitch = math.degrees(math.atan2(-ax, math.sqrt(ay * ay + az * az)))
                tag = " [SPIKE]" if g_total >= args.spike_g else ""

                print(
                    f"a=({ax:+.2f},{ay:+.2f},{az:+.2f})g |g|={g_total:.2f}  "
                    f"tilt=({roll:+.1f},{pitch:+.1f})deg  "
                    f"gyro=({gx:+.1f},{gy:+.1f},{gz:+.1f})dps  "
                    f"T={temp_c:.1f}C{tag}"
                )
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()

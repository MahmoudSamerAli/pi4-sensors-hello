#!/usr/bin/env python3
"""
hello_all.py — Hello World hardware check for Raspberry Pi 4 (no breadboard)

Pin mapping (BCM GPIO / Physical Pin):
  LCD1602A (4-bit): RS=5 (29), E=6 (31), D4=13 (33), D5=19 (35), D6=26 (37), D7=21 (40)
                    VSS=GND (14), VDD=5V (2), V0=GND (30), RW=GND (25)
  MPU-6050 IMU:     I2C-1 addr 0x68 — VCC=3.3V (1), SDA=2 (3), SCL=3 (5), GND=6
  HW-508 Buzzer:    S=18 (12), +=3.3V (17), -=GND (20)
  NEO-6M/7 GPS:     UART /dev/serial0 (Pins 4, 8, 9, 10) OR USB-TTL /dev/ttyUSB0
  Pi Camera v1.3:   CSI CAMERA ribbon port
"""

import argparse
import math
import os
import shutil
import subprocess
import time
from typing import Optional, Tuple

LCD_RS = 5       # Physical Pin 29
LCD_E = 6        # Physical Pin 31
LCD_DATA = [13, 19, 26, 21]  # D4=33, D5=35, D6=37, D7=40
BUZZER_PIN = 18  # Physical Pin 12
MPU_BUS = 1
MPU_ADDR = 0x68


def init_lcd():
    from RPLCD.gpio import CharLCD
    import RPi.GPIO as GPIO

    GPIO.setwarnings(False)
    lcd = CharLCD(
        numbering_mode=GPIO.BCM,
        cols=16,
        rows=2,
        pin_rs=LCD_RS,
        pin_rw=None,   # Tied to GND (Pin 25)
        pin_e=LCD_E,
        pins_data=LCD_DATA,
    )
    lcd.clear()
    lcd.write_string("Hello, Pi 4!\r\nTesting parts...")
    return lcd


def test_buzzer(passive: bool = False) -> Tuple[bool, str]:
    import RPi.GPIO as GPIO

    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(BUZZER_PIN, GPIO.OUT, initial=GPIO.LOW)
    pwm = None
    try:
        if passive:
            pwm = GPIO.PWM(BUZZER_PIN, 2000)
            for duration in (0.15, 0.15, 0.40):
                pwm.start(50)
                time.sleep(duration)
                pwm.stop()
                time.sleep(0.12)
            return True, "Beeped (PWM 2 kHz passive mode)"
        for duration in (0.15, 0.15, 0.40):
            GPIO.output(BUZZER_PIN, GPIO.HIGH)
            time.sleep(duration)
            GPIO.output(BUZZER_PIN, GPIO.LOW)
            time.sleep(0.12)
        return True, "Beeped (active mode)"
    finally:
        if pwm is not None:
            pwm.stop()
        GPIO.output(BUZZER_PIN, GPIO.LOW)
        GPIO.cleanup(BUZZER_PIN)


def _signed_word(high: int, low: int) -> int:
    val = (high << 8) | low
    return val - 65536 if val >= 32768 else val


def test_mpu6050(bus_num: int = MPU_BUS, addr: int = MPU_ADDR) -> Tuple[bool, str]:
    import smbus2

    with smbus2.SMBus(bus_num) as bus:
        bus.write_byte_data(addr, 0x6B, 0x00)  # Wake up MPU-6050
        time.sleep(0.05)
        data = bus.read_i2c_block_data(addr, 0x3B, 14)

    ax = _signed_word(data[0], data[1]) / 16384.0
    ay = _signed_word(data[2], data[3]) / 16384.0
    az = _signed_word(data[4], data[5]) / 16384.0
    temp_c = _signed_word(data[6], data[7]) / 340.0 + 36.53
    gx = _signed_word(data[8], data[9]) / 131.0
    gy = _signed_word(data[10], data[11]) / 131.0
    gz = _signed_word(data[12], data[13]) / 131.0
    g_total = math.sqrt(ax ** 2 + ay ** 2 + az ** 2)

    msg = (
        f"a=({ax:+.2f}, {ay:+.2f}, {az:+.2f})g |total|={g_total:.2f}g  "
        f"gyro=({gx:+.1f}, {gy:+.1f}, {gz:+.1f})dps  temp={temp_c:.1f}C"
    )
    return True, msg


def _parse_nmea_coord(raw: str, hemi: str) -> Optional[float]:
    if not raw or not hemi:
        return None
    deg_len = 2 if hemi in ("N", "S") else 3
    if len(raw) <= deg_len:
        return None
    try:
        degrees = float(raw[:deg_len])
        minutes = float(raw[deg_len:])
    except ValueError:
        return None
    decimal = degrees + minutes / 60.0
    return -decimal if hemi in ("S", "W") else decimal


def _pick_gps_port(requested: Optional[str]) -> Optional[str]:
    if requested:
        return requested
    for candidate in ("/dev/ttyUSB0", "/dev/serial0"):
        if os.path.exists(candidate):
            return candidate
    return None


def test_gps(
    port: Optional[str] = None,
    baud: int = 9600,
    timeout_s: float = 5.0,
) -> Tuple[str, str]:
    """Returns (tag, detail) where tag is 'OK' (fix), 'NF' (NMEA no fix), or '--'."""
    import serial

    dev = _pick_gps_port(port)
    if not dev:
        return "--", "No serial GPS port found (/dev/serial0 or /dev/ttyUSB0)"

    sample_nmea = None
    deadline = time.time() + timeout_s
    with serial.Serial(dev, baudrate=baud, timeout=1.0) as ser:
        while time.time() < deadline:
            raw = ser.readline()
            if not raw:
                continue
            line = raw.decode("ascii", errors="ignore").strip()
            if not line.startswith(("$GP", "$GN")):
                continue
            sample_nmea = line
            parts = line.split(",")
            if line[3:6] == "GGA" and len(parts) >= 8 and parts[6] not in ("", "0"):
                lat = _parse_nmea_coord(parts[2], parts[3])
                lon = _parse_nmea_coord(parts[4], parts[5])
                if lat is not None and lon is not None:
                    return "OK", f"{dev} FIX lat={lat:.6f}, lon={lon:.6f} (sats={parts[7]})"
            elif line[3:6] == "RMC" and len(parts) >= 7 and parts[2] == "A":
                lat = _parse_nmea_coord(parts[3], parts[4])
                lon = _parse_nmea_coord(parts[5], parts[6])
                if lat is not None and lon is not None:
                    return "OK", f"{dev} FIX lat={lat:.6f}, lon={lon:.6f}"

    if sample_nmea:
        return "NF", f"{dev} NMEA OK (no satellite fix yet): {sample_nmea[:48]}"
    return "--", f"{dev} opened, no NMEA data in {timeout_s:.0f}s (check TX/RX & serial login)"


def test_camera(out_path: str = "hello_camera.jpg") -> Tuple[bool, str]:
    for cmd in ("rpicam-still", "libcamera-still", "raspistill"):
        if shutil.which(cmd):
            result = subprocess.run(
                [cmd, "-o", out_path, "-t", "1000", "-n"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if result.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                size_kb = os.path.getsize(out_path) / 1024.0
                return True, f"Captured {out_path} ({size_kb:.1f} KB) via {cmd}"
            err = (result.stderr or result.stdout).strip().splitlines()
            return False, f"{cmd} failed: {err[-1] if err else 'exit ' + str(result.returncode)}"
    return False, "No camera CLI found (rpicam-still / libcamera-still / raspistill)"


def main() -> None:
    parser = argparse.ArgumentParser(description="Hello World test for all Pi 4 components")
    parser.add_argument("--gps-port", default=None, help="Override GPS device (e.g. /dev/serial0)")
    parser.add_argument("--gps-baud", type=int, default=9600, help="GPS baud rate (default: 9600)")
    parser.add_argument("--gps-timeout", type=float, default=5.0, help="GPS listen seconds (default: 5)")
    parser.add_argument("--passive-buzzer", action="store_true", help="Drive HW-508 with 2 kHz PWM")
    parser.add_argument("--no-camera", action="store_true", help="Skip camera capture")
    parser.add_argument("--out", default="hello_camera.jpg", help="Camera test image output path")
    args = parser.parse_args()

    print("=== Raspberry Pi 4 Components: Hello World ===\n")

    # 1. LCD1602A
    lcd = None
    lcd_tag = "--"
    try:
        lcd = init_lcd()
        lcd_tag = "OK"
        print("[LCD1602A] OK    — Displayed 'Hello, Pi 4!'")
    except Exception as exc:
        print(f"[LCD1602A] FAIL  — {exc}")

    # 2. HW-508 Buzzer
    try:
        buz_ok, buz_msg = test_buzzer(passive=args.passive_buzzer)
        buz_tag = "OK" if buz_ok else "--"
        print(f"[Buzzer]   OK    — {buz_msg}")
    except Exception as exc:
        buz_tag = "--"
        print(f"[Buzzer]   FAIL  — {exc}")

    # 3. MPU-6050 IMU
    try:
        imu_ok, imu_msg = test_mpu6050()
        imu_tag = "OK" if imu_ok else "--"
        print(f"[MPU-6050] OK    — {imu_msg}")
    except Exception as exc:
        imu_tag = "--"
        print(f"[MPU-6050] FAIL  — {exc}")

    # 4. NEO-6M / NEO-7 GPS
    try:
        gps_tag, gps_msg = test_gps(args.gps_port, args.gps_baud, args.gps_timeout)
        label = "OK" if gps_tag == "OK" else ("WARN" if gps_tag == "NF" else "FAIL")
        print(f"[GPS]      {label:<5} — {gps_msg}")
    except Exception as exc:
        gps_tag = "--"
        print(f"[GPS]      FAIL  — {exc}")

    # 5. Pi Camera Rev 1.3
    if args.no_camera:
        cam_tag = "SK"
        print("[Camera]   SKIP  — Skipped via --no-camera")
    else:
        try:
            cam_ok, cam_msg = test_camera(args.out)
            cam_tag = "OK" if cam_ok else "--"
            print(f"[Camera]   {'OK' if cam_ok else 'FAIL':<5} — {cam_msg}")
        except Exception as exc:
            cam_tag = "--"
            print(f"[Camera]   FAIL  — {exc}")

    # Update LCD with compact status summary (16 chars max per row)
    status_line = f"I:{imu_tag} G:{gps_tag} C:{cam_tag} B:{buz_tag}"
    print(f"\nSummary: LCD={lcd_tag} {status_line}")
    if lcd is not None:
        try:
            lcd.clear()
            lcd.write_string(f"Hello, Pi 4!\r\n{status_line[:16]}")
        finally:
            lcd.close(clear=False)


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Standalone test for LCD1602A (QC1602A V2.0) in 4-bit parallel mode.

Wiring (BCM / Physical Pin):
  RS=5 (29), E=6 (31), D4=13 (33), D5=19 (35), D6=26 (37), D7=21 (40)
  VSS=GND (14), VDD=5V (2), V0=GND (30), RW=GND (25)
"""

import argparse
import time
import RPi.GPIO as GPIO
from RPLCD.gpio import CharLCD

LCD_RS = 5
LCD_E = 6
LCD_DATA = [13, 19, 26, 21]


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone LCD1602A test")
    parser.add_argument("--clear", action="store_true", help="Clear screen on exit")
    args = parser.parse_args()

    GPIO.setwarnings(False)
    lcd = CharLCD(
        numbering_mode=GPIO.BCM,
        cols=16,
        rows=2,
        pin_rs=LCD_RS,
        pin_rw=None,  # Tied to GND (Pin 25)
        pin_e=LCD_E,
        pins_data=LCD_DATA,
    )

    try:
        # Phase 1: full-width character alignment check
        lcd.clear()
        lcd.write_string("0123456789ABCDEF\r\nFEDCBA9876543210")
        print("Phase 1: Showing 16x2 alignment pattern for 2 s...")
        time.sleep(2.0)

        # Phase 2: live counter
        lcd.clear()
        lcd.write_string("LCD1602A OK!")
        print("Phase 2: Updating row 2 every second (Ctrl+C to stop)...")
        start = time.monotonic()
        while True:
            elapsed = int(time.monotonic() - start)
            lcd.cursor_pos = (1, 0)
            lcd.write_string(f"Alive: {elapsed}s".ljust(16)[:16])
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        lcd.close(clear=args.clear)


if __name__ == "__main__":
    main()

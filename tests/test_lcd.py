#!/usr/bin/env python3
"""Write 'hello' to LCD1602A (QC1602A V2.0) using all wired pins.

Hardwired (power / contrast / write-only — no GPIO code needed):
  1: VSS -> Pi Pin 14 (GND)
  2: VDD -> Pi Pin 2  (5V)
  3: V0  -> Pi Pin 30 (GND, or via 1k ohm resistor if solid dark boxes appear)
  5: RW  -> Pi Pin 25 (GND, keeps 5V off the Pi's 3.3V GPIOs)

Default (4-bit mode — matches the exact table from above):
  4: RS  -> Pi Pin 29 (GPIO 5)
  6: E   -> Pi Pin 31 (GPIO 6)
  11: D4 -> Pi Pin 33 (GPIO 13)
  12: D5 -> Pi Pin 35 (GPIO 19)
  13: D6 -> Pi Pin 37 (GPIO 26)
  14: D7 -> Pi Pin 40 (GPIO 21)

Optional 8-bit mode (--8bit) — also wires D0-D3 to unused Pi pins:
  7: D0  -> Pi Pin 22 (GPIO 25)
  8: D1  -> Pi Pin 11 (GPIO 17)
  9: D2  -> Pi Pin 13 (GPIO 27)
  10: D3 -> Pi Pin 15 (GPIO 22)

Optional backlight (only if Pin 4 5V is freed by moving GPS to USB-TTL):
  15: A  -> Pi Pin 4  (5V)
  16: K  -> Pi Pin 34 (GND)
"""

import argparse
import RPi.GPIO as GPIO
from RPLCD.gpio import CharLCD

LCD_RS = 5   # Physical Pin 29
LCD_E = 6    # Physical Pin 31

DATA_4BIT = [13, 19, 26, 21]                  # D4-D7 -> Pins 33, 35, 37, 40
DATA_8BIT = [25, 17, 27, 22, 13, 19, 26, 21]  # D0-D7 -> Pins 22, 11, 13, 15, 33, 35, 37, 40


def main() -> None:
    parser = argparse.ArgumentParser(description="Write 'hello' to LCD1602A")
    parser.add_argument("--8bit", dest="use_8bit", action="store_true",
                        help="Use 8-bit mode (requires D0-D3 wired to Pins 22, 11, 13, 15)")
    parser.add_argument("--text", default="hello", help="Text to display (default: hello)")
    parser.add_argument("--clear", action="store_true", help="Clear screen on exit")
    args = parser.parse_args()

    pins_data = DATA_8BIT if args.use_8bit else DATA_4BIT
    mode_label = "8-bit (D0-D7)" if args.use_8bit else "4-bit (D4-D7)"

    GPIO.setwarnings(False)
    lcd = CharLCD(
        numbering_mode=GPIO.BCM,
        cols=16,
        rows=2,
        pin_rs=LCD_RS,
        pin_rw=None,  # Hardwired to GND (Pin 25)
        pin_e=LCD_E,
        pins_data=pins_data,
    )

    try:
        lcd.clear()
        lcd.write_string(args.text[:32])
        print(f"OK [{mode_label}]: Wrote {args.text!r} using RS=GPIO{LCD_RS}, E=GPIO{LCD_E}, data={pins_data}")
        print("Hardwired pins active: VSS(14), VDD(2), V0(30), RW(25)")
    finally:
        lcd.close(clear=args.clear)


if __name__ == "__main__":
    main()
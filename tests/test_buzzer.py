#!/usr/bin/env python3
"""Standalone test for HW-508 buzzer on GPIO 18 (Physical Pin 12).

Wiring (BCM / Physical Pin):
  S=GPIO 18 (12), +=3.3V (17), -=GND (20)
"""

import argparse
import time
import RPi.GPIO as GPIO


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone HW-508 buzzer test")
    parser.add_argument("--pin", type=int, default=18, help="BCM GPIO pin (default: 18)")
    parser.add_argument("--passive", action="store_true", help="Use PWM sweep (1/2/3 kHz) for passive piezo")
    args = parser.parse_args()

    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(args.pin, GPIO.OUT, initial=GPIO.LOW)
    pwm = None

    try:
        if args.passive:
            print(f"Testing passive buzzer on GPIO {args.pin} (1 kHz -> 2 kHz -> 3 kHz)...")
            pwm = GPIO.PWM(args.pin, 1000)
            pwm.start(50)
            for freq in (1000, 2000, 3000):
                print(f"  {freq} Hz")
                pwm.ChangeFrequency(freq)
                time.sleep(0.35)
            pwm.stop()
        else:
            print(f"Testing active buzzer on GPIO {args.pin} (3 short beeps + 1 long beep)...")
            for idx, dur in enumerate((0.15, 0.15, 0.15, 0.60), start=1):
                print(f"  Beep {idx} ({dur:.2f}s)")
                GPIO.output(args.pin, GPIO.HIGH)
                time.sleep(dur)
                GPIO.output(args.pin, GPIO.LOW)
                time.sleep(0.15)
        print("Done. (If it only clicked softly, rerun with --passive.)")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        if pwm is not None:
            pwm.stop()
        GPIO.output(args.pin, GPIO.LOW)
        GPIO.cleanup(args.pin)


if __name__ == "__main__":
    main()

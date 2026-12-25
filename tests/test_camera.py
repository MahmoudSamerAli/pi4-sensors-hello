#!/usr/bin/env python3
"""Standalone test for Raspberry Pi Camera Rev 1.3 on the CSI CAMERA slot."""

import argparse
import os
import shutil
import subprocess


def find_camera_cmd():
    for cmd in ("rpicam-still", "libcamera-still", "raspistill"):
        if shutil.which(cmd):
            return cmd
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone Pi Camera Rev 1.3 test")
    parser.add_argument("--out", default="test_camera.jpg", help="Output image path (default: test_camera.jpg)")
    parser.add_argument("--timeout-ms", type=int, default=1000, help="Warmup time in ms (default: 1000)")
    parser.add_argument("--width", type=int, default=0, help="Optional width override")
    parser.add_argument("--height", type=int, default=0, help="Optional height override")
    args = parser.parse_args()

    cmd = find_camera_cmd()
    if not cmd:
        print("FAIL: No camera CLI found (checked rpicam-still, libcamera-still, raspistill).")
        return

    print(f"Using: {cmd}")

    if cmd in ("rpicam-still", "libcamera-still"):
        print("Checking detected cameras...")
        try:
            probe = subprocess.run([cmd, "--list-cameras"], capture_output=True, text=True, timeout=10)
            output = (probe.stdout or probe.stderr).strip()
            print(output if output else "(no output)")
        except Exception as exc:
            print(f"WARN: --list-cameras check failed: {exc}")

    capture = [cmd, "-o", args.out, "-t", str(args.timeout_ms), "-n"]
    if args.width > 0 and args.height > 0:
        capture.extend(["--width", str(args.width), "--height", str(args.height)])

    print(f"\nCapturing -> {args.out} ...")
    try:
        res = subprocess.run(capture, capture_output=True, text=True, timeout=max(15, args.timeout_ms // 1000 + 10))
    except subprocess.TimeoutExpired:
        print("FAIL: Camera capture timed out.")
        return

    if res.returncode == 0 and os.path.exists(args.out) and os.path.getsize(args.out) > 0:
        size_kb = os.path.getsize(args.out) / 1024.0
        print(f"OK: Saved {args.out} ({size_kb:.1f} KB)")
    else:
        err = (res.stderr or res.stdout).strip()
        print(f"FAIL (exit {res.returncode}): {err or 'unknown error'}")
        print("Check: ribbon cable is in the CAMERA slot (not DISPLAY), blue backing facing USB/Ethernet ports.")


if __name__ == "__main__":
    main()

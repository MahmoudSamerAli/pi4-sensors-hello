
# pi4-sensors-hello

Single-script **Hello World** hardware check for all components wired directly to a **Raspberry Pi 4 Model B** (no breadboard, no repeated header pins):

- **LCD1602A (`QC1602A V2.0`)** in 4-bit parallel mode
- **MPU-6050 / GY-521 IMU** on `I2C-1` (`0x68`)
- **HW-508 Active Buzzer** on `GPIO 18`
- **NEO-6M / NEO-7 GPS** on UART (`/dev/serial0`) or USB-TTL (`/dev/ttyUSB0`)
- **Raspberry Pi Camera Rev 1.3** on the `CAMERA` CSI slot

## Wiring Table (No Repeated Pins)

| Component                    | Module Pin                                    | Pi 4 Physical Pin           | Function                              |
| :--------------------------- | :-------------------------------------------- | :-------------------------- | :------------------------------------ |
| **MPU-6050**           | `VCC` / `SDA` / `SCL` / `GND`         | **1 / 3 / 5 / 6**     | 3.3V, GPIO 2, GPIO 3, GND             |
| **NEO-6M / 7 GPS**     | `VCC` / `RX` / `GND` / `TX`           | **4 / 8 / 9 / 10**    | 5V, GPIO 14 (TXD), GND, GPIO 15 (RXD) |
| **HW-508 Buzzer**      | `S` / `+` / `-`                         | **12 / 17 / 20**      | GPIO 18, 3.3V, GND                    |
| **LCD1602A**           | `1:VSS` / `2:VDD` / `3:V0` / `5:RW`   | **14 / 2 / 30 / 25**  | GND, 5V, GND, GND                     |
| **LCD1602A**           | `4:RS` / `6:E`                            | **29 / 31**           | GPIO 5, GPIO 6                        |
| **LCD1602A**           | `11:D4` / `12:D5` / `13:D6` / `14:D7` | **33 / 35 / 37 / 40** | GPIO 13, 19, 26, 21                   |
| **LCD1602A Backlight** | `15:A` / `16:K`                           | Optional (Pin 4 / Pin 34)   | Only if GPS uses a USB-TTL adapter    |
| **Pi Camera v1.3**     | Ribbon cable                                  | `CAMERA` port             | Blue backing facing USB/Ethernet      |

## Setup & Run

```bash
pip3 install -r requirements.txt
# On Debian Bookworm+, add --break-system-packages

python3 hello_all.py
```

Useful flags:

- `--passive-buzzer` — drives the HW-508 with 2 kHz PWM if it only clicks softly.
- `--gps-port /dev/serial0` — force a specific GPS serial device.
- `--no-camera` — skip capturing `hello_camera.jpg`.

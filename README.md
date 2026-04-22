# ESP Webserver Template

This project generates a new Arduino project containing everything for a simple WebServer application.

Supported targets: ESP8266, ESP32, Raspberry Pi Pico W (RP2040), Raspberry Pi Pico W 2 (RP2350)

The file `example_app.json` contains example configuration for user-defined variables that can be configured via the web interface.

## Installation

### One-Step Install (Recommended)

```bash
bash install.sh all
```

This installs all Python dependencies, the `wifimcu-genproject` CLI tool, and `arduino-cli`.

### Manual Install

```bash
python3 -m pip install -r requirements.txt
python3 -m pip install -e .
```

### Windows (WSL)

```bash
wsl bash install.sh all
```

Or use the provided batch file from PowerShell/CMD:

```powershell
.\install.bat all
```

## Quick Start

To create a new Arduino project `myfirstwebserver`:

```bash
wifimcu-genproject --name "myfirstwebserver" --conf "example_app.json"
cd myfirstwebserver
```

## Building

```bash
make all
```

This builds firmware for all supported targets (ESP8266, ESP32, RP2040, RP2350) and outputs binaries to the `release/` directory.

## Configuration

Edit `appconfig.json` to customize:
- Project name and version
- WiFi credentials (STA and AP mode)
- Device hostname
- User-defined variables (String32/64/128, UInt8/16/32, Int8/16/32, Bool)

## Web Interface

The generated firmware provides a web interface at the device IP address:
- `/` — Main page with device status
- `/config/` — Variable configuration page
- `/firmware` — OTA firmware upload

## CI/CD

The project includes CI pipelines for GitHub Actions, GitLab CI, and Azure Pipelines. See the respective pipeline files for configuration.



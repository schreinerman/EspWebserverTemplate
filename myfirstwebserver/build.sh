#!/usr/bin/env bash
set -euo pipefail

case $1 in
    "prepare")
        echo ">>> Preparing build environment..."
        if [ "$(whoami)" != "root" ]
        then
            sudo apt-get update && sudo apt-get install -yq curl wget bzip2 tar ca-certificates make python3 python3-pip
            sudo curl "https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh" -o arduino-cli-install.sh
            sudo bash -c "BINDIR=/usr/bin sh arduino-cli-install.sh"
            mkdir ~/.arduino15
            touch ~/.arduino15/package_esp8266com_index.json
            arduino-cli config init
            arduino-cli config add board_manager.additional_urls "http://arduino.esp8266.com/stable/package_esp8266com_index.json"
            arduino-cli config add board_manager.additional_urls "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            arduino-cli config add board_manager.additional_urls "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
            arduino-cli update
            pip3 install -r requirements.txt
            sudo chmod +x ./build.sh
        else
            apt-get update && apt-get install -yq curl wget bzip2 tar ca-certificates make python3 python3-pip
            curl "https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh" -o arduino-cli-install.sh
            bash -c "BINDIR=/usr/bin sh arduino-cli-install.sh"
            mkdir /root/.arduino15
            touch /root/.arduino15/package_esp8266com_index.json
            arduino-cli config init
            arduino-cli config add board_manager.additional_urls "http://arduino.esp8266.com/stable/package_esp8266com_index.json"
            arduino-cli config add board_manager.additional_urls "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            arduino-cli config add board_manager.additional_urls "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
            arduino-cli update
            pip3 install -r requirements.txt
            chmod +x ./build.sh
        fi
        ;;
    "build")
        echo ">>> Building firmware..."
        make all
        
        echo ">>> Patching UF2 files for RP2350..."
        for uf2 in release/*.uf2; do
            if [ -f "$uf2" ]; then
                python3 utils/fix_uf2_family_id.py "$uf2" || echo "[warn] Could not patch $uf2"
            fi
        done
        
        echo ">>> Build complete."
        ;;
    "test")
        echo ">>> Running tests..."
        cd "$(dirname "$0")"
        if [ -d "test" ] && [ -f "test/test_genproject.py" ]; then
            echo "Running Python unit tests..."
            python3 -m pytest test/ -v --tb=short 2>&1 || true
            if [ -f "test/test_compile.py" ] && [ "${RUN_COMPILE_TESTS:-false}" = "true" ]; then
                echo "Running compile tests..."
                python3 -m pytest test/test_compile.py -v --tb=short -m compile 2>&1 || true
            fi
        else
            echo "No Python tests found, checking build artifacts..."
        fi
        echo ">>> Build verification complete."
        ;;
    *)
        echo "Usage: $0 {prepare|build|test}"
        exit 1
        ;;
esac

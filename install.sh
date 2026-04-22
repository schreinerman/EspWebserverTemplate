#!/usr/bin/env bash
# install.sh — Install wifimcu-genproject dependencies and CLI tools.
#
# Cross-platform: macOS, Linux, Windows (WSL).
# Usage:
#   bash install.sh          # Install everything
#   bash install.sh python   # Install Python dependencies only
#   bash install.sh cli      # Install Python deps + CLI tool
#   bash install.sh gui      # Install Python deps + CLI + GUI tools
#   bash install.sh arduino  # Install arduino-cli only
#   bash install.sh clean    # Uninstall all Python dependencies
#   bash install.sh reinstall # Full clean + reinstall

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="${SCRIPT_DIR}"
PYTHON_BIN=""

# ── Helpers ──────────────────────────────────────────────────────────

detect_python() {
    if command -v python3 >/dev/null 2>&1; then
        PYTHON_BIN="python3"
    elif command -v python >/dev/null 2>&1; then
        PYTHON_BIN="python"
    else
        echo "Error: No Python 3 found. Install Python 3.9+ first."
        exit 1
    fi
    echo "Found Python: $($PYTHON_BIN --version 2>&1)"
}

ensure_pip() {
    if ! $PYTHON_BIN -m pip --version >/dev/null 2>&1; then
        echo "Installing pip..."
        if [ ! -f "$SCRIPT_DIR/get-pip.py" ]; then
            curl -sS https://bootstrap.pypa.io/get-pip.py -o "$SCRIPT_DIR/get-pip.py"
        fi
        $PYTHON_BIN "$SCRIPT_DIR/get-pip.py" --quiet
    fi
    echo "pip is available."
}

install_python_deps() {
    echo ">>> Installing Python dependencies..."
    ensure_pip
    $PYTHON_BIN -m pip install --upgrade pip --quiet
    $PYTHON_BIN -m pip install --upgrade -r "$PROJECT_DIR/requirements.txt" --quiet
    echo "Python dependencies installed."
}

install_cli_tool() {
    echo ">>> Installing wifimcu-genproject CLI tool..."
    ensure_pip
    $PYTHON_BIN -m pip install --force-reinstall "$PROJECT_DIR" --quiet
    if command -v wifimcu-genproject >/dev/null 2>&1; then
        echo "wifimcu-genproject is now available as a CLI command."
        echo "  Usage: wifimcu-genproject --name <project> --conf <config.json>"
    else
        echo "Warning: wifimcu-genproject not found in PATH. Try:"
        echo "  $PYTHON_BIN -m wifimcu_genproject_pkg --name <project> --conf <config.json>"
    fi
}

install_gui_tool() {
    echo ">>> Installing wifimcu-genproject-gui CLI tool..."
    ensure_pip
    # Check if tkinter is available
    if ! $PYTHON_BIN -c "import tkinter" 2>/dev/null; then
        echo "Warning: tkinter not available. GUI tool will not work."
        echo "On macOS: brew install python-tk"
        echo "On Ubuntu: sudo apt-get install python3-tk"
        echo "On Windows: tkinter is included with standard Python install."
    fi
    echo "GUI tool installed alongside CLI tool."
}

install_arduino_cli() {
    echo ">>> Checking arduino-cli..."

    if command -v arduino-cli >/dev/null 2>&1; then
        echo "arduino-cli already installed: $(arduino-cli version 2>&1 | head -1)"
        return
    fi

    echo "arduino-cli not found. Installing..."

    local uname_s
    uname_s="$(uname -s)"

    case "$uname_s" in
        Linux)
            install_arduino_cli_linux
            ;;
        Darwin)
            install_arduino_cli_macos
            ;;
        *)
            echo "Unsupported OS: $uname_s"
            echo "Please install arduino-cli manually from:"
            echo "  https://arduino.github.io/arduino-cli/latest/installation/"
            ;;
    esac

    echo ">>> Initializing arduino-cli..."
    init_arduino_cli
}

install_arduino_cli_linux() {
    local sudo_cmd=""
    if [ "$(id -u)" -ne 0 ]; then
        sudo_cmd="sudo"
    fi

    echo "Installing system dependencies..."
    $sudo_cmd apt-get update
    $sudo_cmd apt-get install -yq curl wget bzip2 tar ca-certificates make

    echo "Downloading arduino-cli installer..."
    curl -sS "https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh" -o /tmp/arduino-cli-install.sh

    echo "Installing arduino-cli..."
    if [ "$sudo_cmd" = "sudo" ]; then
        $sudo_cmd bash -c "BINDIR=/usr/local/bin sh /tmp/arduino-cli-install.sh"
    else
        BINDIR=/usr/local/bin bash /tmp/arduino-cli-install.sh
    fi

    rm -f /tmp/arduino-cli-install.sh
}

install_arduino_cli_macos() {
    if command -v brew >/dev/null 2>&1; then
        echo "Installing via Homebrew..."
        brew install arduino-cli
    else
        echo "Homebrew not found. Installing via script..."
        curl -sS "https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh" -o /tmp/arduino-cli-install.sh
        local sudo_cmd=""
        if [ "$(id -u)" -ne 0 ]; then
            sudo_cmd="sudo"
        fi
        if [ "$sudo_cmd" = "sudo" ]; then
            $sudo_cmd bash -c "BINDIR=/usr/local/bin sh /tmp/arduino-cli-install.sh"
        else
            BINDIR=/usr/local/bin bash /tmp/arduino-cli-install.sh
        fi
        rm -f /tmp/arduino-cli-install.sh
    fi
}

init_arduino_cli() {
    local home_dir="${HOME}"
    mkdir -p "${home_dir}/.arduino15"
    touch "${home_dir}/.arduino15/package_esp8266com_index.json"

    if [ ! -f "${home_dir}/.arduino15/arduino-cli.yaml" ]; then
        arduino-cli config init
    fi

    arduino-cli config add board_manager.additional_urls \
        "http://arduino.esp8266.com/stable/package_esp8266com_index.json"
    arduino-cli config add board_manager.additional_urls \
        "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    arduino-cli config add board_manager.additional_urls \
        "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"

    arduino-cli update
    echo "arduino-cli initialized with all board manager URLs."
}

uninstall_cli_tool() {
    echo ">>> Uninstalling wifimcu-genproject CLI tool..."
    ensure_pip
    $PYTHON_BIN -m pip uninstall -y wifimcu-genproject --quiet 2>/dev/null || true
    echo "Uninstalled."
}

uninstall_all() {
    echo ">>> Uninstalling all wifimcu-genproject dependencies..."
    ensure_pip
    $PYTHON_BIN -m pip uninstall -y wifimcu-genproject --quiet 2>/dev/null || true
    if [ -f "$PROJECT_DIR/requirements.txt" ]; then
        while IFS= read -r pkg || [[ -n "$pkg" ]]; do
            pkg="$(echo "$pkg" | sed 's/#.*//' | xargs)"
            [[ -z "$pkg" ]] && continue
            $PYTHON_BIN -m pip uninstall -y "$pkg" --quiet 2>/dev/null || true
        done < "$PROJECT_DIR/requirements.txt"
    fi
    echo "All dependencies uninstalled."
}

# ── Main ─────────────────────────────────────────────────────────────

case "${1:-all}" in
    python)
        detect_python
        install_python_deps
        ;;
    cli)
        detect_python
        install_python_deps
        install_cli_tool
        ;;
    gui)
        detect_python
        install_python_deps
        install_cli_tool
        install_gui_tool
        ;;
    arduino)
        install_arduino_cli
        ;;
    clean)
        detect_python
        uninstall_all
        ;;
    reinstall)
        detect_python
        uninstall_all
        install_python_deps
        install_cli_tool
        install_gui_tool
        install_arduino_cli
        echo ""
        echo "========================================"
        echo " Reinstallation complete!"
        echo "========================================"
        ;;
    all)
        detect_python
        install_python_deps
        install_cli_tool
        install_gui_tool
        install_arduino_cli
        echo ""
        echo "========================================"
        echo " Installation complete!"
        echo "========================================"
        echo ""
        echo " CLI tool:  wifimcu-genproject --help"
        echo " GUI tool:  python3 wifimcu-genproject-gui.py"
        echo ""
        echo " Example:"
        echo "   wifimcu-genproject --name myproject --conf example_app.json"
        echo ""
        ;;
    *)
        echo "Usage: $0 {all|python|cli|gui|arduino|clean|reinstall}"
        exit 1
        ;;
esac

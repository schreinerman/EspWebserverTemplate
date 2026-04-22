build_path:=build
release_path:=release

cat := $(if $(filter $(OS),Windows_NT),type,cat)
version_info := $(shell $(cat) VERSION)

project_name := $(shell $(cat) PRJNAME)

all: clean install updateappconfig updatefavicon updatewebcontent esp8266 esp32 rp2040 rp2350

install:
	@echo ">>> Checking arduino-cli..."
	@if command -v arduino-cli >/dev/null 2>&1; then \
		echo "arduino-cli already installed."; \
	else \
		echo "arduino-cli not found. Installing..."; \
		UNAME_S=$$(uname -s); \
		if [ "$$UNAME_S" = "Linux" ]; then \
			if [ "$$(id -u)" -eq 0 ]; then \
				APT_SUDO=""; \
			else \
				APT_SUDO="sudo"; \
			fi; \
			$$APT_SUDO apt-get update && $$APT_SUDO apt-get install -yq curl wget bzip2 tar ca-certificates make python3 python3-pip; \
			curl "https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh" -o arduino-cli-install.sh; \
			$$APT_SUDO bash -c "BINDIR=/usr/bin sh arduino-cli-install.sh"; \
		elif [ "$$UNAME_S" = "Darwin" ]; then \
			if command -v brew >/dev/null 2>&1; then \
				brew install arduino-cli; \
			else \
				curl "https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh" -o arduino-cli-install.sh; \
				( [ "$$(id -u)" -eq 0 ] && SUDO="" || SUDO="sudo" ); \
				$$SUDO bash -c "BINDIR=/usr/local/bin sh arduino-cli-install.sh"; \
			fi; \
		else \
			curl "https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh" -o arduino-cli-install.sh; \
			if [ "$$(id -u)" -eq 0 ]; then \
				bash -c "BINDIR=/usr/bin sh arduino-cli-install.sh"; \
			else \
				sudo bash -c "BINDIR=/usr/bin sh arduino-cli-install.sh"; \
			fi; \
		fi; \
		echo "arduino-cli installed successfully."; \
	fi
	@echo ">>> Initializing arduino-cli..."
	@if [ ! -d "$$HOME/.arduino15" ]; then mkdir -p "$$HOME/.arduino15"; fi; \
	if [ ! -f "$$HOME/.arduino15/package_esp8266com_index.json" ]; then touch "$$HOME/.arduino15/package_esp8266com_index.json"; fi; \
	if [ ! -f "$$HOME/.arduino15/arduino-cli.yaml" ]; then arduino-cli config init; fi; \
	arduino-cli config add board_manager.additional_urls "http://arduino.esp8266.com/stable/package_esp8266com_index.json"; \
	arduino-cli config add board_manager.additional_urls "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"; \
	arduino-cli config add board_manager.additional_urls "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"; \
	arduino-cli update; \
	if [ -f "requirements.txt" ]; then pip3 install -r requirements.txt; fi; \
	echo ">>> Build environment ready."

updatefavicon:
	python3 utils/update-favicon.py

updatewebcontent:
	python3 utils/update-webstore.py

updateappconfig:
	python3 utils/update-appconfig.py

esp8266:
	arduino-cli core install esp8266:esp8266
	arduino-cli compile --build-path "$(build_path)" --profile esp8266

	mkdir -p "$(release_path)"
	$(eval BINFILE := $(wildcard ${build_path}/*.ino.bin))

	mv "./$(build_path)/"*.ino.bin "./$(release_path)/firmware-v$(version_info)_esp8266_$(project_name).bin"

esp32:
	arduino-cli core install esp32:esp32
	arduino-cli compile --build-path "$(build_path)" --profile esp32

	mkdir -p "$(release_path)"
	$(eval BINFILE := $(wildcard ${build_path}/*.ino.bin))

	mv "./$(build_path)/"*.ino.bin "./$(release_path)/firmware-v$(version_info)_esp32_$(project_name).bin"

rp2040 rp2350:
	arduino-cli core install rp2040:rp2040
	arduino-cli compile --build-path "$(build_path)" --profile $@

	mkdir -p "$(release_path)"
	$(eval BINFILE := $(wildcard ${build_path}/*.ino.uf2))

	mv "./$(build_path)/"*.ino.uf2 "./$(release_path)/firmware-v$(version_info)_$@_$(project_name).uf2"
	python3 utils/fix_uf2_family_id.py "./$(release_path)/firmware-v$(version_info)_$@_$(project_name).uf2"

rp2040_debug:
	arduino-cli core install rp2040:rp2040
	arduino-cli compile --build-path "$(build_path)" --profile $@

	mkdir -p "$(release_path)"
	$(eval BINFILE := $(wildcard ${build_path}/*.ino.elf))

	cp "./$(build_path)/"*.ino.elf "./$(build_path)/rp2040_debug.elf"

clean:
	mkdir -p build
	rm -fR build/*

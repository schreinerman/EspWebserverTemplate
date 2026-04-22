#!/usr/bin/env python3
"""Compile test for the wifimcu project generator.

Generates a minimal project and compiles the firmware for at least one
target to verify the generated code actually builds.

Run:
    python3 -m pytest test/test_compile.py -v
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent  # EspWebserverTemplate/
TEMPLATE_DIR = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template"
GENPROJECT = PROJECT_ROOT / "wifimcu-genproject.py"


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    """Clean up test project before/after session."""
    test_dir = PROJECT_ROOT / "ci-test-project"
    if test_dir.exists():
        shutil.rmtree(test_dir)
    yield
    if test_dir.exists():
        shutil.rmtree(test_dir)


@pytest.fixture(autouse=True)
def ensure_cleanup():
    """Ensure test project is cleaned up before each test."""
    test_dir = PROJECT_ROOT / "ci-test-project"
    if test_dir.exists():
        shutil.rmtree(test_dir)
    yield
    if test_dir.exists():
        shutil.rmtree(test_dir)


@pytest.fixture()
def minimal_config(tmp_path):
    """Create a minimal valid config for compile testing."""
    config = {
        "project": {"name": "ci-test", "version": "1.0.0"},
        "wifi": {
            "sta_ssid": "",
            "sta_password": "",
            "ap_ssid": "ci-test-ap",
            "ap_password": "ci-test-pass",
            "hostname": "ci-test-device",
        },
        "variables": [
            {"name": "TestVar", "description": "A test variable", "type": "UInt16", "initial": "100"},
        ],
    }
    config_path = tmp_path / "minimal_config.json"
    config_path.write_text(json.dumps(config, indent=4))
    yield config_path


@pytest.fixture()
def generated_project(minimal_config):
    """Generate a test project and yield its path. Cleans up after."""
    project_dir = PROJECT_ROOT / "ci-test-project"

    result = subprocess.run(
        [sys.executable, str(GENPROJECT), "--name", "ci-test-project", "--conf", str(minimal_config)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Generation failed: {result.stderr}"
    assert project_dir.exists(), f"Project not created at {project_dir}"

    yield project_dir


@pytest.fixture()
def example_project(tmp_path):
    """Generate the 'myfirstwebserver' example project from example_app.json.

    Cleans up after the test.
    """
    example_conf = PROJECT_ROOT / "example_app.json"
    project_dir = PROJECT_ROOT / "myfirstwebserver"

    if project_dir.exists():
        shutil.rmtree(project_dir)

    result = subprocess.run(
        [sys.executable, str(GENPROJECT), "--name", "myfirstwebserver", "--conf", str(example_conf)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Example project generation failed: {result.stderr}"
    assert project_dir.exists(), f"Example project not created at {project_dir}"

    yield project_dir

    if project_dir.exists():
        shutil.rmtree(project_dir)


class TestFirmwareCompile:
    """Tests that verify firmware actually compiles."""

    @pytest.mark.compile
    def test_esp8266_compiles(self, generated_project):
        """Test that ESP8266 firmware compiles without errors."""
        result = subprocess.run(
            ["make", "clean", "esp8266"],
            cwd=str(generated_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"ESP8266 compile failed:\n{result.stderr}\n{result.stdout}"

        # Verify binary was produced
        release_dir = generated_project / "release"
        bin_files = list(release_dir.glob("*.bin"))
        assert len(bin_files) >= 1, f"No .bin files in release directory: {release_dir}"

        # Verify naming convention: firmware-v{version}_{target}_{project}.bin
        bin_name = bin_files[0].name
        assert bin_name.startswith("firmware-v"), f"Unexpected binary name: {bin_name}"
        assert "esp8266" in bin_name, f"Binary name missing target: {bin_name}"

    @pytest.mark.compile
    def test_esp32_compiles(self, generated_project):
        """Test that ESP32 firmware compiles without errors."""
        result = subprocess.run(
            ["make", "clean", "esp32"],
            cwd=str(generated_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"ESP32 compile failed:\n{result.stderr}\n{result.stdout}"

        release_dir = generated_project / "release"
        bin_files = list(release_dir.glob("*.bin"))
        assert len(bin_files) >= 1, f"No .bin files in release directory: {release_dir}"

    @pytest.mark.compile
    def test_rp2040_compiles(self, generated_project):
        """Test that RP2040 firmware compiles without errors."""
        result = subprocess.run(
            ["make", "clean", "rp2040"],
            cwd=str(generated_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"RP2040 compile failed:\n{result.stderr}\n{result.stdout}"

        release_dir = generated_project / "release"
        uf2_files = list(release_dir.glob("*.uf2"))
        assert len(uf2_files) >= 1, f"No .uf2 files in release directory: {release_dir}"

    @pytest.mark.compile
    def test_rp2350_compiles(self, generated_project):
        """Test that RP2350 firmware compiles without errors."""
        result = subprocess.run(
            ["make", "clean", "rp2350"],
            cwd=str(generated_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"RP2350 compile failed:\n{result.stderr}\n{result.stdout}"

        release_dir = generated_project / "release"
        uf2_files = list(release_dir.glob("*.uf2"))
        assert len(uf2_files) >= 1, f"No .uf2 files in release directory: {release_dir}"

    @pytest.mark.compile
    def test_build_sh_build_works(self, minimal_config):
        """Test that build.sh build runs without errors."""
        project_dir = PROJECT_ROOT / "ci-test-project"

        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "ci-test-project", "--conf", str(minimal_config)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0

        result = subprocess.run(
            ["bash", "./build.sh", "build"],
            cwd=str(project_dir),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"build.sh build failed:\n{result.stderr}\n{result.stdout}"

    def test_generated_code_has_no_hardcoded_wifi(self, generated_project):
        """Test that generated .ino does not contain hardcoded WiFi credentials."""
        ino_file = generated_project / "ci-test-project.ino"
        content = ino_file.read_text()

        # Should use AppConfig getters, not hardcoded values
        assert "AppConfig_GetStaSsid" in content
        assert "AppConfig_GetStaPassword" in content
        assert "AppConfig_GetApSsid" in content
        assert "AppConfig_GetApPassword" in content
        assert "AppConfig_GetHostname" in content

        # Should NOT have hardcoded defaults
        assert 'MyWifiMcuConfigAP' not in content
        assert 'my-wifimcu' not in content or 'ci-test-device' in content

    def test_sketch_yaml_profiles(self, generated_project):
        """Test that sketch.yaml has all required profiles."""
        yaml_content = (generated_project / "sketch.yaml").read_text()
        assert "esp8266:" in yaml_content
        assert "esp32:" in yaml_content
        assert "rp2040:" in yaml_content
        assert "rp2350:" in yaml_content

    def test_makefile_targets(self, generated_project):
        """Test that Makefile has all required build targets."""
        makefile = (generated_project / "Makefile").read_text()
        assert "esp8266" in makefile
        assert "esp32" in makefile
        assert "rp2040" in makefile
        assert "rp2350" in makefile
        assert "updateappconfig" in makefile
        assert "updatewebcontent" in makefile
        assert "updatefavicon" in makefile


class TestExampleProject:
    """Tests that the 'myfirstwebserver' example from the README builds for all targets."""

    @pytest.mark.compile
    def test_example_esp8266(self, example_project):
        """Test that the example project compiles for ESP8266."""
        result = subprocess.run(
            ["make", "clean", "esp8266"],
            cwd=str(example_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Example ESP8266 compile failed:\n{result.stderr}\n{result.stdout}"
        release_dir = example_project / "release"
        bin_files = list(release_dir.glob("*.bin"))
        assert len(bin_files) >= 1, f"No .bin files in release: {release_dir}"
        bin_name = bin_files[0].name
        assert "esp8266" in bin_name

    @pytest.mark.compile
    def test_example_esp32(self, example_project):
        """Test that the example project compiles for ESP32."""
        result = subprocess.run(
            ["make", "clean", "esp32"],
            cwd=str(example_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Example ESP32 compile failed:\n{result.stderr}\n{result.stdout}"
        release_dir = example_project / "release"
        bin_files = list(release_dir.glob("*.bin"))
        assert len(bin_files) >= 1, f"No .bin files in release: {release_dir}"
        bin_name = bin_files[0].name
        assert "esp32" in bin_name

    @pytest.mark.compile
    def test_example_rp2040(self, example_project):
        """Test that the example project compiles for RP2040."""
        result = subprocess.run(
            ["make", "clean", "rp2040"],
            cwd=str(example_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Example RP2040 compile failed:\n{result.stderr}\n{result.stdout}"
        release_dir = example_project / "release"
        uf2_files = list(release_dir.glob("*.uf2"))
        assert len(uf2_files) >= 1, f"No .uf2 files in release: {release_dir}"
        uf2_name = uf2_files[0].name
        assert "rp2040" in uf2_name

    @pytest.mark.compile
    def test_example_rp2350(self, example_project):
        """Test that the example project compiles for RP2350."""
        result = subprocess.run(
            ["make", "clean", "rp2350"],
            cwd=str(example_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Example RP2350 compile failed:\n{result.stderr}\n{result.stdout}"
        release_dir = example_project / "release"
        uf2_files = list(release_dir.glob("*.uf2"))
        assert len(uf2_files) >= 1, f"No .uf2 files in release: {release_dir}"
        uf2_name = uf2_files[0].name
        assert "rp2350" in uf2_name

    @pytest.mark.compile
    def test_example_make_all(self, example_project):
        """Test that 'make all' builds all targets for the example project."""
        result = subprocess.run(
            ["make", "all"],
            cwd=str(example_project),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Example 'make all' failed:\n{result.stderr}\n{result.stdout}"

        release_dir = example_project / "release"
        binaries = list(release_dir.glob("*"))
        assert len(binaries) >= 4, f"Expected at least 4 binaries, found {len(binaries)}: {[f.name for f in binaries]}"

        bin_names = [f.name for f in binaries]
        assert any("esp8266" in n for n in bin_names), f"Missing esp8266 binary in {bin_names}"
        assert any("esp32" in n for n in bin_names), f"Missing esp32 binary in {bin_names}"
        assert any("rp2040" in n for n in bin_names), f"Missing rp2040 binary in {bin_names}"
        assert any("rp2350" in n for n in bin_names), f"Missing rp2350 binary in {bin_names}"

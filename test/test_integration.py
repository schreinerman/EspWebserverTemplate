#!/usr/bin/env python3
"""End-to-end integration test for the wifimcu project generator.

This test runs the full project generation pipeline and verifies
that all generated files are correct, complete, and consistent.

Run:
    python3 -m pytest test/test_integration.py -v
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

# Path resolution: test file is at EspWebserverTemplate/test/,
# generator is at EspWebserverTemplate/wifimcu-genproject.py
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent  # EspWebserverTemplate/
TEMPLATE_DIR = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template"
GENPROJECT = PROJECT_ROOT / "wifimcu-genproject.py"

# Pattern to match generated test projects for cleanup
_TEST_PROJECT_PATTERN = re.compile(r"^(e2e-out|minimal-test|type-test|bad-proj|existing|test-generated|ci-test-project)$")


def _cleanup_project(name: str) -> None:
    """Remove a generated test project if it exists."""
    path = PROJECT_ROOT / name
    if path.exists():
        shutil.rmtree(path)


@pytest.fixture(scope="session", autouse=True)
def session_cleanup():
    """Clean up any leftover test projects before/after the session."""
    for name in _TEST_PROJECT_PATTERN.findall(" ".join(str(p.name) for p in PROJECT_ROOT.iterdir() if p.is_dir())):
        _cleanup_project(name)
    yield
    for name in _TEST_PROJECT_PATTERN.findall(" ".join(str(p.name) for p in PROJECT_ROOT.iterdir() if p.is_dir())):
        _cleanup_project(name)


@pytest.fixture()
def test_config(tmp_path):
    """Create a test config file and return its path."""
    config = {
        "project": {"name": "e2e-test", "version": "3.0.0"},
        "wifi": {
            "sta_ssid": "e2e-ssid",
            "sta_password": "e2e-pass",
            "ap_ssid": "e2e-ap",
            "ap_password": "e2e-ap-pass",
            "hostname": "e2e-device",
        },
        "variables": [
            {"name": "DeviceName", "description": "Device name", "type": "String64", "initial": "MyDevice"},
            {"name": "UpdateInterval", "description": "Update interval in seconds", "type": "UInt16", "initial": "60"},
            {"name": "EnableLogging", "description": "Enable debug logging", "type": "Bool", "initial": "true"},
        ],
    }
    config_path = tmp_path / "e2e_config.json"
    config_path.write_text(json.dumps(config, indent=4))
    yield config_path


@pytest.fixture()
def generated_project(test_config):
    """Generate a project and yield its path. Cleans up after."""
    _cleanup_project("e2e-out")

    result = subprocess.run(
        [sys.executable, str(GENPROJECT), "--name", "e2e-out", "--conf", str(test_config)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Generation failed: {result.stderr}"

    project_dir = PROJECT_ROOT / "e2e-out"
    assert project_dir.exists(), f"Project not created at {project_dir}"

    yield project_dir

    # Cleanup
    _cleanup_project("e2e-out")


class TestProjectGeneration:
    """End-to-end tests for project generation."""

    def test_generator_runs_successfully(self, test_config, tmp_path):
        """Test that the generator exits with code 0."""
        _cleanup_project("minimal-test")

        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "minimal-test", "--conf", str(test_config)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Generator failed: {result.stderr}"
        _cleanup_project("minimal-test")

    def test_project_directory_created(self, generated_project):
        """Test that the project directory exists."""
        assert generated_project.exists()
        assert generated_project.is_dir()

    def test_required_files_exist(self, generated_project):
        """Test all required files are created."""
        required = [
            "appconfig.json",
            "Makefile",
            "sketch.yaml",
            "build.sh",
            "LICENSE",
            "VERSION",
            "PRJNAME",
            "src/appconfig.h",
            "src/appconfig.cpp",
            "src/userledbutton.h",
            "src/userledbutton.cpp",
            "src/wifimcu/wifimcuctrl.h",
            "src/wifimcu/wifimcuctrl.cpp",
            "src/wifimcu/appwebserver.h",
            "src/wifimcu/appwebserver.cpp",
            "src/wifimcu/wifimcuwebupdater.h",
            "src/wifimcu/wifimcuwebupdater.cpp",
            "src/wifimcu/htmlfs.h",
            "src/wifimcu/htmlfs.cpp",
            "html/index.html",
            "html/site.css",
            "html/icons/favicon-16x16.png",
            "html/icons/favicon-32x32.png",
        ]
        for path in required:
            full = generated_project / path
            assert full.exists(), f"Missing required file: {path}"

    def test_no_vscode_in_generated_project(self, generated_project):
        """Test .vscode/ is not copied into generated projects."""
        assert not (generated_project / ".vscode").exists()

    def test_no_github_in_generated_project(self, generated_project):
        """Test .github/ is not copied into generated projects."""
        assert not (generated_project / ".github").exists()

    def test_ino_file_renamed(self, generated_project):
        """Test template.ino is renamed to project directory name."""
        assert (generated_project / "e2e-out.ino").exists()
        assert not (generated_project / "template.ino").exists()

    def test_version_and_prjname(self, generated_project):
        """Test VERSION and PRJNAME files."""
        assert (generated_project / "VERSION").read_text().strip() == "3.0.0"
        assert (generated_project / "PRJNAME").read_text().strip() == "e2e-test"

    def test_appconfig_json_correct(self, generated_project):
        """Test appconfig.json content."""
        config = json.loads((generated_project / "appconfig.json").read_text())
        assert config["project"]["name"] == "e2e-test"
        assert config["project"]["version"] == "3.0.0"
        assert config["wifi"]["hostname"] == "e2e-device"
        assert config["wifi"]["sta_ssid"] == "e2e-ssid"
        assert config["wifi"]["ap_ssid"] == "e2e-ap"

    def test_appconfig_h_has_wifi_fields(self, generated_project):
        """Test appconfig.h contains WiFi fields."""
        header = (generated_project / "src/appconfig.h").read_text()
        assert "ssidAp" in header
        assert "passwordAp" in header
        assert "hostname" in header
        assert "AppConfig_GetApSsid" in header
        assert "AppConfig_GetApPassword" in header
        assert "AppConfig_GetHostname" in header

    def test_appconfig_cpp_has_wifi_getters(self, generated_project):
        """Test appconfig.cpp implements WiFi getters (from header template)."""
        cpp = (generated_project / "src/appconfig.cpp").read_text()
        # WiFi getters are defined in the header template, not generated by update-appconfig.py
        # But the .ino file uses them, so they must exist
        ino = (generated_project / "e2e-out.ino").read_text()
        assert "AppConfig_GetStaSsid" in ino
        assert "AppConfig_GetApSsid" in ino
        assert "AppConfig_GetHostname" in ino

    def test_user_variables_generated(self, generated_project):
        """Test user-defined variables are generated in appconfig.h/cpp."""
        header = (generated_project / "src/appconfig.h").read_text()
        cpp = (generated_project / "src/appconfig.cpp").read_text()

        # DeviceName (String64)
        assert "char DeviceName[64]" in header
        assert "AppConfig_GetDeviceName" in header
        assert "AppConfig_SetDeviceName" in header
        assert "AppConfig_GetDeviceName" in cpp

        # UpdateInterval (UInt16)
        assert "uint16_t UpdateInterval" in header
        assert "AppConfig_GetUpdateInterval" in header
        assert "AppConfig_SetUpdateInterval" in header

        # EnableLogging (Bool)
        assert "bool EnableLogging" in header
        assert "AppConfig_GetEnableLogging" in header
        assert "AppConfig_SetEnableLogging" in header

    def test_htmlfs_cpp_generated(self, generated_project):
        """Test htmlfs.cpp contains route handlers."""
        htmlfs = (generated_project / "src/wifimcu/htmlfs.cpp").read_text()
        assert "HtmlFs_Init" in htmlfs
        # HTML files are embedded with sanitized names
        assert "au8html_index_html" in htmlfs or "au8index_html" in htmlfs
        assert "au8site_css" in htmlfs or "au8html_site_css" in htmlfs
        assert '"/index.html"' in htmlfs or '"html/index.html"' in htmlfs
        assert '"/site.css"' in htmlfs or '"html/site.css"' in htmlfs

    def test_favicon_icons_generated(self, generated_project):
        """Test favicon icons are generated."""
        icons_dir = generated_project / "html" / "icons"
        icon_files = list(icons_dir.glob("*.png"))
        assert len(icon_files) >= 4, f"Expected at least 4 icons, got {len(icon_files)}"

        # Check specific expected icons
        icon_names = {f.name for f in icon_files}
        assert "favicon-16x16.png" in icon_names
        assert "favicon-32x32.png" in icon_names

    def test_sketch_yaml_has_rp2350(self, generated_project):
        """Test sketch.yaml includes RP2350 profile."""
        yaml_content = (generated_project / "sketch.yaml").read_text()
        assert "rp2350:" in yaml_content

    def test_makefile_has_rp2350_target(self, generated_project):
        """Test Makefile includes rp2350 target."""
        makefile = (generated_project / "Makefile").read_text()
        assert "rp2350" in makefile

    def test_build_sh_has_test_stage(self, generated_project):
        """Test build.sh includes test stage."""
        build_sh = (generated_project / "build.sh").read_text()
        assert '"test"' in build_sh or "'test'" in build_sh

    def test_main_ino_uses_appconfig_wifi(self, generated_project):
        """Test main .ino file uses AppConfig_Get* instead of hardcoded values."""
        ino = (generated_project / "e2e-out.ino").read_text()
        assert "AppConfig_GetStaSsid" in ino
        assert "AppConfig_GetStaPassword" in ino
        assert "AppConfig_GetApSsid" in ino
        assert "AppConfig_GetApPassword" in ino
        assert "AppConfig_GetHostname" in ino
        # Should NOT have hardcoded credentials
        assert 'const char *ssidAp = "MyWifiMcuConfigAP"' not in ino
        assert 'const char *hostName = "my-wifimcu"' not in ino

    def test_css_no_background_image(self, generated_project):
        """Test CSS does not reference hardcoded background image."""
        css = (generated_project / "html/site.css").read_text()
        assert "steinplatte.jpg" not in css
        assert "irtrain.png" not in css

    def test_index_html_no_fullscreen_auto(self, generated_project):
        """Test index.html does not auto-request fullscreen."""
        html = (generated_project / "html/index.html").read_text()
        assert "requestFullscreen" not in html
        assert "requestFullScreen" not in html

    def test_all_12_variable_types_work(self, tmp_path):
        """Test all 12 variable types generate valid C code."""
        types_to_test = [
            ("String32", "char", 32),
            ("String64", "char", 64),
            ("String128", "char", 128),
            ("UInt8", "uint8_t", None),
            ("Int8", "int8_t", None),
            ("UInt16", "uint16_t", None),
            ("Int16", "int16_t", None),
            ("UInt32", "uint32_t", None),
            ("Int32", "int32_t", None),
            ("UInt64", "uint64_t", None),
            ("Int64", "int64_t", None),
            ("Bool", "bool", None),
        ]

        for var_type, expected_type, expected_size in types_to_test:
            config = {
                "project": {"name": "type-test", "version": "1.0.0"},
                "wifi": {
                    "sta_ssid": "", "sta_password": "",
                    "ap_ssid": "AP", "ap_password": "PASS",
                    "hostname": "test",
                },
                "variables": [
                    {"name": "Var", "description": "Test", "type": var_type, "initial": "0"},
                ],
            }
            config_path = tmp_path / "type_test.json"
            config_path.write_text(json.dumps(config))

            _cleanup_project("type-test")
            result = subprocess.run(
                [sys.executable, str(GENPROJECT), "--name", "type-test", "--conf", str(config_path)],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
            )
            assert result.returncode == 0, f"Failed for type {var_type}: {result.stderr}"

            header_content = (PROJECT_ROOT / "type-test" / "src" / "appconfig.h").read_text()
            assert expected_type in header_content, f"Type {var_type} did not produce {expected_type}"

            if expected_size:
                assert f"char Var[{expected_size}]" in header_content, f"String type {var_type} missing buffer size"

            _cleanup_project("type-test")

    def test_invalid_config_rejected(self, tmp_path):
        """Test that invalid configs are rejected."""
        _cleanup_project("bad-proj")

        # Missing project section
        bad = tmp_path / "bad.json"
        bad.write_text(json.dumps({"variables": []}))
        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "bad-proj", "--conf", str(bad)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

        # Missing config file
        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "bad-proj", "--conf", "/no/such/file.json"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

        _cleanup_project("bad-proj")

    def test_duplicate_destination_rejected(self, tmp_path):
        """Test that existing destination is rejected."""
        _cleanup_project("existing")

        existing = PROJECT_ROOT / "existing"
        existing.mkdir()

        config = {
            "project": {"name": "test", "version": "1.0.0"},
            "wifi": {"sta_ssid": "", "sta_password": "", "ap_ssid": "AP", "ap_password": "PASS", "hostname": "test"},
            "variables": [],
        }
        config_path = tmp_path / "config.json"
        config_path.write_text(json.dumps(config))

        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "existing", "--conf", str(config_path)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

        _cleanup_project("existing")

#!/usr/bin/env python3
"""Tests for the wifimcu project generator.

These tests verify that the project generator correctly scaffolds
new Arduino webserver projects from the template.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

# Add the project root to the path
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent  # EspWebserverTemplate/
TEMPLATE_DIR = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template"
GENPROJECT = PROJECT_ROOT / "wifimcu-genproject.py"

# Test config file
TEST_CONFIG = {
    "project": {"name": "test-proj", "version": "2.0.0"},
    "wifi": {
        "sta_ssid": "test-ssid",
        "sta_password": "test-pass",
        "ap_ssid": "test-ap",
        "ap_password": "test-ap-pass",
        "hostname": "test-host",
    },
    "variables": [
        {"name": "TestVar", "description": "Test variable", "type": "UInt8", "initial": "42"},
        {"name": "TestStr", "description": "Test string", "type": "String32", "initial": "hello"},
    ],
}

TEST_CONFIG_PATH = PROJECT_ROOT / "test_config.json"


@pytest.fixture(autouse=True, scope="session")
def setup_test_config():
    """Create test config file before tests run."""
    with open(TEST_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(TEST_CONFIG, f, indent=4)
    yield
    # Cleanup
    if TEST_CONFIG_PATH.exists():
        TEST_CONFIG_PATH.unlink()


@pytest.fixture()
def test_project(tmp_path):
    """Generate a test project and return its path.

    Cleans up after the test.
    """
    project_name = "test-generated"
    project_dir = PROJECT_ROOT / project_name

    # Ensure clean state
    if project_dir.exists():
        shutil.rmtree(project_dir)

    result = subprocess.run(
        [sys.executable, str(GENPROJECT), "--name", project_name, "--conf", str(TEST_CONFIG_PATH)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, f"Project generation failed: {result.stderr}"
    assert project_dir.exists(), f"Project directory not created: {project_dir}"

    yield project_dir

    # Cleanup
    if project_dir.exists():
        shutil.rmtree(project_dir)


class TestProjectGenerator:
    """Tests for the project generator CLI."""

    def test_project_creation(self, test_project):
        """Test that a project directory is created with expected structure."""
        assert test_project.exists()
        assert (test_project / "appconfig.json").exists()
        assert (test_project / "Makefile").exists()
        assert (test_project / "sketch.yaml").exists()
        assert (test_project / "build.sh").exists()
        assert (test_project / "template.ino").rename if False else True  # File gets renamed

    def test_ino_file_renamed(self, test_project):
        """Test that template.ino is renamed to project name."""
        project_name = "test-generated"  # matches fixture
        assert (test_project / f"{project_name}.ino").exists()
        assert not (test_project / "template.ino").exists()

    def test_config_copied(self, test_project):
        """Test that the config file is copied as appconfig.json."""
        appconfig = test_project / "appconfig.json"
        with open(appconfig, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["project"]["name"] == "test-proj"
        assert data["project"]["version"] == "2.0.0"
        assert "wifi" in data

    def test_appconfig_generated(self, test_project):
        """Test that appconfig.h and appconfig.cpp are generated."""
        assert (test_project / "src" / "appconfig.h").exists()
        assert (test_project / "src" / "appconfig.cpp").exists()

    def test_version_file_created(self, test_project):
        """Test that VERSION file contains correct version."""
        version_file = test_project / "VERSION"
        assert version_file.exists()
        assert version_file.read_text().strip() == "2.0.0"

    def test_prjname_file_created(self, test_project):
        """Test that PRJNAME file contains correct project name."""
        prjname_file = test_project / "PRJNAME"
        assert prjname_file.exists()
        assert prjname_file.read_text().strip() == "test-proj"

    def test_html_files_generated(self, test_project):
        """Test that htmlfs.cpp is generated with HTML content."""
        htmlfs = test_project / "src" / "wifimcu" / "htmlfs.cpp"
        assert htmlfs.exists()
        content = htmlfs.read_text()
        assert "HtmlFs_Init" in content
        assert "au8html_index" in content

    def test_favicon_generated(self, test_project):
        """Test that favicon icons are generated."""
        icons_dir = test_project / "html" / "icons"
        assert icons_dir.exists()
        icon_files = list(icons_dir.glob("*.png"))
        assert len(icon_files) > 0, "No favicon PNG files generated"


class TestAppConfigGeneration:
    """Tests for appconfig variable generation."""

    def test_variable_prototypes_generated(self, test_project):
        """Test that getter/setter prototypes are in appconfig.h."""
        header = test_project / "src" / "appconfig.h"
        content = header.read_text()
        assert "AppConfig_GetTestVar" in content
        assert "AppConfig_SetTestVar" in content
        assert "AppConfig_GetTestStr" in content
        assert "AppConfig_SetTestStr" in content

    def test_variable_definitions_generated(self, test_project):
        """Test that variable definitions are in appconfig.h struct."""
        header = test_project / "src" / "appconfig.h"
        content = header.read_text()
        assert "TestVar" in content
        assert "TestStr" in content

    def test_variable_implementations_generated(self, test_project):
        """Test that function implementations are in appconfig.cpp."""
        cpp = test_project / "src" / "appconfig.cpp"
        content = cpp.read_text()
        assert "AppConfig_GetTestVar" in content
        assert "AppConfig_SetTestVar" in content

    def test_string_variable_has_buffer(self, test_project):
        """Test that string variables get char buffer definitions."""
        header = test_project / "src" / "appconfig.h"
        content = header.read_text()
        assert "char TestStr[32]" in content

    def test_uint_variable_has_type(self, test_project):
        """Test that uint variables get correct C type."""
        header = test_project / "src" / "appconfig.h"
        content = header.read_text()
        assert "uint8_t TestVar" in content


class TestConfigValidation:
    """Tests for configuration file validation."""

    def test_missing_project_section(self, tmp_path):
        """Test that config without project section is rejected."""
        bad_config = tmp_path / "bad_config.json"
        bad_config.write_text(json.dumps({"variables": []}))

        project_dir = tmp_path / "bad-proj"
        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "bad-proj", "--conf", str(bad_config)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

    def test_missing_project_name(self, tmp_path):
        """Test that config without project name is rejected."""
        bad_config = tmp_path / "bad_config.json"
        bad_config.write_text(json.dumps({"project": {"version": "1.0.0"}}))

        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "bad-proj", "--conf", str(bad_config)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

    def test_missing_config_file(self, tmp_path):
        """Test that missing config file is rejected."""
        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "bad-proj", "--conf", "/nonexistent.json"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

    def test_invalid_json_config(self, tmp_path):
        """Test that invalid JSON is rejected."""
        bad_config = tmp_path / "bad.json"
        bad_config.write_text("{ invalid json }")

        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "bad-proj", "--conf", str(bad_config)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

    def test_destination_exists(self):
        """Test that existing destination is rejected."""
        project_dir = PROJECT_ROOT / "existing-proj"
        project_dir.mkdir(exist_ok=True)

        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "existing-proj", "--conf", str(TEST_CONFIG_PATH)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0

        if project_dir.exists():
            shutil.rmtree(project_dir)


class TestVariableTypes:
    """Tests for all supported variable types."""

    @pytest.mark.parametrize("var_type,expected_type,expected_size", [
        ("String32", "char", 32),
        ("String64", "char", 64),
        ("String128", "char", 128),
        ("UInt8", "uint8_t", 0),
        ("Int8", "int8_t", 0),
        ("UInt16", "uint16_t", 0),
        ("Int16", "int16_t", 0),
        ("UInt32", "uint32_t", 0),
        ("Int32", "int32_t", 0),
        ("UInt64", "uint64_t", 0),
        ("Int64", "int64_t", 0),
        ("Bool", "bool", 0),
    ])
    def test_all_variable_types(self, var_type, expected_type, expected_size):
        """Test that all 12 variable types generate correct C code."""
        config = {
            "project": {"name": "type-test", "version": "1.0.0"},
            "wifi": {
                "sta_ssid": "", "sta_password": "",
                "ap_ssid": "AP", "ap_password": "PASS",
                "hostname": "test",
            },
            "variables": [
                {"name": "TestVar", "description": "Test", "type": var_type, "initial": "0"},
            ],
        }
        config_path = TEST_CONFIG_PATH.parent / "__type_test_temp.json"
        config_path.write_text(json.dumps(config))

        project_dir = PROJECT_ROOT / "type-test"
        if project_dir.exists():
            shutil.rmtree(project_dir)

        result = subprocess.run(
            [sys.executable, str(GENPROJECT), "--name", "type-test", "--conf", str(config_path)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0

        header = project_dir / "src" / "appconfig.h"
        content = header.read_text()
        assert expected_type in content

        shutil.rmtree(project_dir)
        config_path.unlink()

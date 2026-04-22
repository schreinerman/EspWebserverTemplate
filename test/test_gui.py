#!/usr/bin/env python3
"""Tests for wifimcu-genproject-gui.py config handling.

Tests the configuration building and validation logic without
requiring a display server (tkinter GUI).
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TEST_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TEST_DIR.parent  # EspWebserverTemplate/
TEMPLATE_DIR = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template"
GENPROJECT_GUI = PROJECT_ROOT / "wifimcu-genproject-gui.py"

# Add script dir to path for importing the shared module
sys.path.insert(0, str(PROJECT_ROOT))


class TestConfigBuilding:
    """Tests for configuration dictionary building."""

    def test_build_config_dict_minimal(self):
        """Test building a minimal valid config dict."""
        from wifimcu_genproject_gui import build_config_dict

        cfg = build_config_dict(
            project_name="test-proj",
            project_version="1.0.0",
            sta_ssid="my-ssid",
            sta_password="my-pass",
            ap_ssid="my-ap",
            ap_password="my-ap-pass",
            hostname="my-device",
            variables=[],
        )

        assert cfg["project"]["name"] == "test-proj"
        assert cfg["project"]["version"] == "1.0.0"
        assert cfg["wifi"]["sta_ssid"] == "my-ssid"
        assert cfg["wifi"]["ap_ssid"] == "my-ap"
        assert cfg["wifi"]["hostname"] == "my-device"
        assert cfg["variables"] == []

    def test_build_config_dict_with_variables(self):
        """Test building a config dict with user variables."""
        from wifimcu_genproject_gui import build_config_dict

        variables = [
            {"name": "Count", "type": "UInt16", "initial": "100", "description": "Counter"},
            {"name": "Enabled", "type": "Bool", "initial": "true", "description": "Enable flag"},
        ]
        cfg = build_config_dict(
            project_name="test-proj",
            project_version="2.0.0",
            sta_ssid="",
            sta_password="",
            ap_ssid="AP",
            ap_password="PASS",
            hostname="test",
            variables=variables,
        )

        assert len(cfg["variables"]) == 2
        assert cfg["variables"][0]["name"] == "Count"
        assert cfg["variables"][0]["type"] == "UInt16"
        assert cfg["variables"][1]["name"] == "Enabled"
        assert cfg["variables"][1]["type"] == "Bool"

    def test_config_roundtrip(self, tmp_path):
        """Test that config can be exported and re-imported."""
        from wifimcu_genproject_gui import build_config_dict

        original = build_config_dict(
            project_name="roundtrip",
            project_version="3.0.0",
            sta_ssid="ssid123",
            sta_password="pass456",
            ap_ssid="ap789",
            ap_password="ap000",
            hostname="rt-device",
            variables=[
                {"name": "Var1", "type": "String64", "initial": "hello", "description": "First var"},
            ],
        )

        # Export to file
        export_path = tmp_path / "exported.json"
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(original, f, indent=4)

        # Re-import
        with open(export_path, "r", encoding="utf-8") as f:
            imported = json.load(f)

        assert imported == original

    def test_all_variable_types_in_dropdown(self):
        """Test that ALL_VAR_TYPES contains all 12 types."""
        from wifimcu_genproject_gui import ALL_VAR_TYPES

        expected = [
            "String32", "String64", "String128",
            "UInt8", "Int8", "UInt16", "Int16",
            "UInt32", "Int32", "UInt64", "Int64",
            "Bool",
        ]
        assert ALL_VAR_TYPES == expected
        assert len(ALL_VAR_TYPES) == 12


class TestValidation:
    """Tests for form field validation logic."""

    def test_empty_project_name_rejected(self):
        """Test that empty project name fails validation."""
        from wifimcu_genproject_gui import validate_form

        err = validate_form(
            project_name="",
            project_version="1.0.0",
            hostname="device",
        )
        assert err is not None
        assert "Project name" in err

    def test_empty_version_rejected(self):
        """Test that empty version fails validation."""
        from wifimcu_genproject_gui import validate_form

        err = validate_form(
            project_name="proj",
            project_version="",
            hostname="device",
        )
        assert err is not None
        assert "Version" in err

    def test_empty_hostname_rejected(self):
        """Test that empty hostname fails validation."""
        from wifimcu_genproject_gui import validate_form

        err = validate_form(
            project_name="proj",
            project_version="1.0.0",
            hostname="",
        )
        assert err is not None
        assert "Hostname" in err

    def test_valid_form_passes(self):
        """Test that a complete form passes validation."""
        from wifimcu_genproject_gui import validate_form

        err = validate_form(
            project_name="my-proj",
            project_version="1.0.0",
            hostname="my-device",
        )
        assert err is None


class TestIntegration:
    """Integration tests using the actual generator."""

    def test_gui_config_generates_project(self, tmp_path):
        """Test that a config built by the GUI produces a valid project."""
        from wifimcu_genproject_gui import build_config_dict

        cfg = build_config_dict(
            project_name="gui-test-proj",
            project_version="1.0.0",
            sta_ssid="test-ssid",
            sta_password="test-pass",
            ap_ssid="test-ap",
            ap_password="test-ap-pass",
            hostname="gui-test",
            variables=[
                {"name": "GuiVar", "type": "UInt8", "initial": "42", "description": "GUI test var"},
            ],
        )

        config_path = tmp_path / "gui_config.json"
        config_path.write_text(json.dumps(cfg, indent=4))

        result = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "wifimcu-genproject.py"), "--name", "gui-test-proj", "--conf", str(config_path)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Generation failed: {result.stderr}"

        project_dir = PROJECT_ROOT / "gui-test-proj"
        assert project_dir.exists()

        # Verify appconfig.json
        appconfig = json.loads((project_dir / "appconfig.json").read_text())
        assert appconfig["project"]["name"] == "gui-test-proj"
        assert appconfig["project"]["version"] == "1.0.0"
        assert appconfig["wifi"]["hostname"] == "gui-test"

        # Verify variable was generated
        header = (project_dir / "src" / "appconfig.h").read_text()
        assert "GuiVar" in header
        assert "AppConfig_GetGuiVar" in header

        # Cleanup
        shutil.rmtree(project_dir)


class TestGuiImport:
    """Tests that the GUI module can be imported without errors.

    These tests load wifimcu-genproject-gui.py (the GUI script) via
    importlib to catch runtime errors like missing functions, wrong
    module imports (e.g. ttk.GridSpec), or indentation issues.
    """

    @pytest.fixture()
    def gui_module(self):
        """Load the GUI script as a module."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "wifimcu_genproject_gui_script",
            PROJECT_ROOT / "wifimcu-genproject-gui.py",
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_gui_module_importable(self, gui_module):
        """Test that wifimcu-genproject-gui.py can be imported."""
        assert gui_module is not None

    def test_gui_has_main_function(self, gui_module):
        """Test that the GUI script defines a main() function."""
        assert hasattr(gui_module, "main")
        assert callable(gui_module.main)

    def test_gui_has_genprojectapp_class(self, gui_module):
        """Test that the GUI script defines GenProjectApp class."""
        assert hasattr(gui_module, "GenProjectApp")

    def test_gui_has_variableeditor_class(self, gui_module):
        """Test that the GUI script defines VariableEditor class."""
        assert hasattr(gui_module, "VariableEditor")

    def test_gui_has_all_required_methods(self, gui_module):
        """Test that GenProjectApp has all expected methods."""
        app_cls = gui_module.GenProjectApp
        for method in ["_build_ui", "_load_config", "_import_config", "_export_config",
                       "_build_config_dict", "_validate", "_install", "_generate"]:
            assert hasattr(app_cls, method), f"GenProjectApp missing method: {method}"

    def test_gui_uses_tk_grid_not_ttk_gridspec(self, gui_module):
        """Test that GUI uses tkinter grid (not ttk.GridSpec which doesn't exist)."""
        import inspect
        source = inspect.getsource(gui_module)
        assert "ttk.GridSpec" not in source, "ttk.GridSpec does not exist — use tkinter.GridSpec or row/column"

    def test_gui_has_scrollable_canvas(self, gui_module):
        """Test that GUI uses a Canvas for scrollable content."""
        import inspect
        source = inspect.getsource(gui_module)
        assert "tk.Canvas" in source, "GUI should use tk.Canvas for scrollable content"
        assert "Scrollbar" in source, "GUI should use Scrollbar with Canvas"


class TestMakeInstall:
    """Tests for the make install target."""

    def test_makefile_has_install_target(self):
        """Test that Makefile contains install target."""
        makefile_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "Makefile"
        content = makefile_path.read_text()
        assert "install:" in content
        assert "arduino-cli" in content

    def test_install_target_in_all(self):
        """Test that 'all' depends on install."""
        makefile_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "Makefile"
        content = makefile_path.read_text()
        lines = content.split('\n')
        for line in lines:
            if line.startswith('all:'):
                assert 'install' in line, "install target should be in 'all' dependencies"
                break

    def test_install_checks_arduino_cli(self):
        """Test that install target checks for arduino-cli."""
        makefile_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "Makefile"
        content = makefile_path.read_text()
        assert "command -v arduino-cli" in content or "which arduino-cli" in content

    def test_install_handles_linux(self):
        """Test that install target handles Linux."""
        makefile_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "Makefile"
        content = makefile_path.read_text()
        assert "Linux" in content
        assert "apt-get" in content

    def test_install_handles_macos(self):
        """Test that install target handles macOS."""
        makefile_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "Makefile"
        content = makefile_path.read_text()
        assert "Darwin" in content
        assert "brew" in content


class TestAppconfigTemplate:
    """Tests that the appconfig template has all required WiFi implementations."""

    def test_template_has_ap_ssid_implementation(self):
        """Test that template cpp implements AppConfig_GetApSsid."""
        cpp_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "utils" / "template" / "appconfig.cpp"
        content = cpp_path.read_text()
        assert "AppConfig_GetApSsid(void)" in content
        assert "return stcAppConfig.ssidAp" in content

    def test_template_has_ap_password_implementation(self):
        """Test that template cpp implements AppConfig_GetApPassword."""
        cpp_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "utils" / "template" / "appconfig.cpp"
        content = cpp_path.read_text()
        assert "AppConfig_GetApPassword(void)" in content
        assert "return stcAppConfig.passwordAp" in content

    def test_template_has_hostname_implementation(self):
        """Test that template cpp implements AppConfig_GetHostname."""
        cpp_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "utils" / "template" / "appconfig.cpp"
        content = cpp_path.read_text()
        assert "AppConfig_GetHostname(void)" in content
        assert "return stcAppConfig.hostname" in content

    def test_template_has_ap_init_setup(self):
        """Test that template initializes AP and hostname in InitData."""
        cpp_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "template" / "utils" / "template" / "appconfig.cpp"
        content = cpp_path.read_text()
        assert "AppConfig_SetApSsid(INITIAL_SSID_AP_MODE)" in content
        assert "AppConfig_SetApPassword(INITIAL_PASSWORD_AP_MODE)" in content
        assert "AppConfig_SetHostname(INITIAL_HOSTNAME)" in content


class TestCLITool:
    """Tests for the wifimcu-genproject CLI tool installation."""

    def test_pyproject_toml_exists(self):
        """Test that pyproject.toml exists for pip install."""
        pyproject = PROJECT_ROOT / "pyproject.toml"
        assert pyproject.exists(), "pyproject.toml must exist for pip install"

    def test_pyproject_has_scripts(self):
        """Test that pyproject.toml defines wifimcu-genproject script."""
        content = (PROJECT_ROOT / "pyproject.toml").read_text()
        assert "wifimcu-genproject" in content

    def test_install_sh_exists(self):
        """Test that install.sh exists."""
        assert (PROJECT_ROOT / "install.sh").exists()

    def test_install_bat_exists(self):
        """Test that install.bat exists."""
        assert (PROJECT_ROOT / "install.bat").exists()

    def test_package_has_core_module(self):
        """Test that the package has a core module with main()."""
        core_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "core.py"
        assert core_path.exists()
        content = core_path.read_text()
        assert "def main()" in content

    def test_package_has_init_with_main(self):
        """Test that the package __init__.py exports main."""
        init_path = PROJECT_ROOT / "wifimcu_genproject_pkg" / "__init__.py"
        content = init_path.read_text()
        assert "main" in content

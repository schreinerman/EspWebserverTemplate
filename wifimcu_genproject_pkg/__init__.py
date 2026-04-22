#!/usr/bin/env python3
"""Shared configuration logic for wifimcu-genproject-gui.py.

This module contains the configuration building and validation functions
used by the GUI. It has no GUI dependencies and can be imported by tests.
"""

from __future__ import annotations

ALL_VAR_TYPES = [
    "String32", "String64", "String128",
    "UInt8", "Int8", "UInt16", "Int16",
    "UInt32", "Int32", "UInt64", "Int64",
    "Bool",
]


def build_config_dict(project_name, project_version, sta_ssid, sta_password, ap_ssid, ap_password, hostname, variables):
    """Build a configuration dictionary from form values.

    Args:
        project_name: Project name string.
        project_version: Version string.
        sta_ssid: WiFi station SSID.
        sta_password: WiFi station password.
        ap_ssid: WiFi access point SSID.
        ap_password: WiFi access point password.
        hostname: Device hostname.
        variables: List of variable dicts.

    Returns:
        Configuration dictionary.
    """
    return {
        "project": {
            "name": project_name.strip(),
            "version": project_version.strip(),
        },
        "wifi": {
            "sta_ssid": sta_ssid.strip(),
            "sta_password": sta_password.strip(),
            "ap_ssid": ap_ssid.strip(),
            "ap_password": ap_password.strip(),
            "hostname": hostname.strip(),
        },
        "variables": variables,
    }


def validate_form(project_name, project_version, hostname):
    """Validate required form fields.

    Args:
        project_name: Project name string.
        project_version: Version string.
        hostname: Hostname string.

    Returns:
        Error message string if invalid, None if valid.
    """
    name = project_name.strip()
    if not name:
        return "Project name is required."
    version = project_version.strip()
    if not version:
        return "Version is required."
    hn = hostname.strip()
    if not hn:
        return "Hostname is required."
    return None


# Re-export core.main for CLI entry point
from wifimcu_genproject_pkg.core import main  # noqa: E402, F401

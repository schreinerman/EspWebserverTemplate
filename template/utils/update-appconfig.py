#!/usr/bin/env python3
"""Generate appconfig.h and appconfig.cpp from appconfig.json.

This script copies template files and injects user-defined variable
definitions, getter/setter prototypes, and web configuration entries.

Usage:
    python3 update-appconfig.py  # Runs in current project directory
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path


# Type mappings: JSON type → C type
C_VAR_TYPES: dict[str, str] = {
    "String32": "char*",
    "String64": "char*",
    "String128": "char*",
    "UInt8": "uint8_t",
    "Int8": "int8_t",
    "UInt16": "uint16_t",
    "Int16": "int16_t",
    "UInt32": "uint32_t",
    "Int32": "int32_t",
    "UInt64": "uint64_t",
    "Int64": "int64_t",
    "Bool": "bool",
}

# String buffer sizes (0 for non-string types)
STRING_SIZES: dict[str, int] = {
    "String32": 32,
    "String64": 64,
    "String128": 128,
    "UInt8": 0,
    "Int8": 0,
    "UInt16": 0,
    "Int16": 0,
    "UInt32": 0,
    "Int32": 0,
    "UInt64": 0,
    "Int64": 0,
    "Bool": 0,
}

# C code for copying variable values into AppConfig struct
C_COPY_FUNCS: dict[str, str] = {
    "String32": "strncpy(stcAppConfig.%VAR_NAME%, %VAR_NAME__, 32);",
    "String64": "strncpy(stcAppConfig.%VAR_NAME%, %VAR_NAME__, 64);",
    "String128": "strncpy(stcAppConfig.%VAR_NAME%, %VAR_NAME__, 128);",
    "UInt8": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "Int8": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "UInt16": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "Int16": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "UInt32": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "Int32": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "UInt64": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "Int64": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
    "Bool": "stcAppConfig.%VAR_NAME% = %VAR_NAME%;",
}

# Web UI type enum mappings
WEB_VAR_TYPES: dict[str, str] = {
    "String32": "enWebConfigTypeStringLen32",
    "String64": "enWebConfigTypeStringLen64",
    "String128": "enWebConfigTypeStringLen128",
    "UInt8": "enWebConfigTypeUInt8",
    "Int8": "enWebConfigTypeInt8",
    "UInt16": "enWebConfigTypeUInt16",
    "Int16": "enWebConfigTypeInt16",
    "UInt32": "enWebConfigTypeUInt32",
    "Int32": "enWebConfigTypeInt32",
    "UInt64": "enWebConfigTypeUInt64",
    "Int64": "enWebConfigTypeInt64",
    "Bool": "enWebConfigTypeBool",
}


def get_data_init(var_name: str, var_type: str, var_init: str) -> str:
    """Get the initial data value for a variable.

    Args:
        var_name: Variable name.
        var_type: Variable type.
        var_init: Initial value string.

    Returns:
        Formatted initial value string.
    """
    if C_VAR_TYPES.get(var_type) == "char*":
        return f"\"{var_init}\""
    return var_init


def gen_data_init(var_name: str, var_type: str, var_init: str) -> str:
    """Generate a data initialization line.

    Args:
        var_name: Variable name.
        var_type: Variable type.
        var_init: Initial value.

    Returns:
        Formatted initialization line.
    """
    return f"  {get_data_init(var_name, var_type, var_init)}, // {var_name}\r\n"


def gen_web_definitions(var_name: str, var_type: str, var_description: str) -> str:
    """Generate web configuration definition for a variable.

    Args:
        var_name: Variable name.
        var_type: Variable type.
        var_description: Variable description.

    Returns:
        Formatted web definition line.
    """
    web_type = WEB_VAR_TYPES.get(var_type, var_type)
    return f"    {{{web_type}, \"{var_name}\", \"{var_description}\"}},\r\n"


def gen_func_implementation(var_name: str, var_type: str, var_description: str) -> str:
    """Generate getter and setter function implementations.

    Args:
        var_name: Variable name.
        var_type: Variable type.
        var_description: Variable description.

    Returns:
        Complete function implementation text.
    """
    c_type = C_VAR_TYPES.get(var_type, "void")
    copy_stmt = C_COPY_FUNCS.get(var_type, "")

    # Fix variable name in copy statement
    copy_stmt = copy_stmt.replace("%VAR_NAME__", var_name)
    copy_stmt = copy_stmt.replace("%VAR_NAME%", var_name)

    return (
        "/**********************************************\r\n"
        " * Get %VAR_NAME% - %VAR_DESCRIPTION%\r\n"
        " * \r\n"
        " * \\return %VAR_NAME%\r\n"
        " **********************************************\r\n"
        " */\r\n"
        "%VAR_TYPE% AppConfig_Get%VAR_NAME%(void)\r\n"
        "{\r\n"
        "  if (bInitDone == false)\r\n"
        "  {\r\n"
        "    AppConfig_Init(NULL);\r\n"
        "  }\r\n"
        "  return stcAppConfig.%VAR_NAME%;\r\n"
        "}\r\n"
        "\r\n"
        "/*********************************************\r\n"
        " * Set %VAR_NAME% - %VAR_DESCRIPTION%\r\n"
        " * \r\n"
        " * \\param %VAR_NAME% %VAR_DESCRIPTION%\r\n"
        " * \r\n"
        " ********************************************* \r\n"
        " */\r\n"
        "void AppConfig_Set%VAR_NAME%(%VAR_TYPE% %VAR_NAME%)\r\n"
        "{\r\n"
        "  if (bInitDone == false)\r\n"
        "  {\r\n"
        "    AppConfig_Init(NULL);\r\n"
        "  }\r\n"
        "  %VAR_COPY%\r\n"
        "  AppConfig_Write();\r\n"
        "}\r\n"
    ).replace("%VAR_COPY%", copy_stmt).replace("%VAR_NAME%", var_name).replace(
        "%VAR_DESCRIPTION%", var_description
    ).replace(
        "%VAR_TYPE%", "const " + c_type if "String" in var_type else c_type
    )


def gen_func_prototype(var_name: str, var_type: str, var_description: str) -> str:
    """Generate getter and setter function prototypes.

    Args:
        var_name: Variable name.
        var_type: Variable type.
        var_description: Variable description.

    Returns:
        Formatted prototype lines.
    """
    c_type = C_VAR_TYPES.get(var_type, "void")
    type_str = "const " + c_type if "String" in var_type else c_type
    return (
        f"{type_str} AppConfig_Get{var_name}(void);\r\n"
        f"void AppConfig_Set{var_name}({type_str} {var_name});\r\n"
    )


def gen_init_setup_impl(var_name: str, var_type: str, var_init: str) -> str:
    """Generate initialization setup code for a variable.

    Args:
        var_name: Variable name.
        var_type: Variable type.
        var_init: Initial value.

    Returns:
        Formatted setup line.
    """
    c_type = C_VAR_TYPES.get(var_type, "void")
    init_val = get_data_init(var_name, var_type, var_init)
    return f"      AppConfig_Set{var_name}({init_val});\r\n"


def gen_var_definition(var_name: str, var_type: str, var_description: str) -> str:
    """Generate a C variable definition.

    Args:
        var_name: Variable name.
        var_type: Variable type.
        var_description: Variable description (unused in output).

    Returns:
        Formatted variable definition line.
    """
    c_type = C_VAR_TYPES.get(var_type, "void")
    size = STRING_SIZES.get(var_type, 0)
    if size > 0:
        return f"  char {var_name}[{size}];\r\n"
    return f"  {c_type} {var_name};\r\n"


def main() -> None:
    """Main entry point."""
    # Determine project directory
    utils_dir = Path(__file__).resolve().parent
    project_dir = utils_dir.parent if utils_dir.name == "utils" else utils_dir

    # Paths
    app_config_file = project_dir / "appconfig.json"
    fname_appconfig_cpp = project_dir / "src" / "appconfig.cpp"
    fname_appconfig_h = project_dir / "src" / "appconfig.h"
    templates_path = utils_dir / "template"

    # Copy template files
    if templates_path.is_dir():
        shutil.copytree(templates_path, project_dir / "src", dirs_exist_ok=True)

    if not app_config_file.is_file():
        print(f"Error: Config file not found: {app_config_file}", file=sys.stderr)
        sys.exit(1)

    # Load config
    with open(app_config_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Generate variable code blocks
    data_func_proto = "\r\n"
    data_func_impl = "\r\n"
    data_web_def = "\r\n"
    data_var_init = "\r\n"
    data_var_setup = "\r\n"
    data_var_def = "\r\n"

    for var_data in data.get("variables", []):
        name = var_data["name"]
        vtype = var_data["type"]
        desc = var_data.get("description", "")
        init = var_data.get("initial", "")

        data_func_proto += gen_func_prototype(name, vtype, desc)
        data_func_impl += gen_func_implementation(name, vtype, desc)
        data_web_def += gen_web_definitions(name, vtype, desc)
        data_var_init += gen_data_init(name, vtype, init)
        data_var_setup += gen_init_setup_impl(name, vtype, init)
        data_var_def += gen_var_definition(name, vtype, desc)

    # Read template files
    with open(fname_appconfig_h, "r", encoding="utf-8") as f:
        fdata_appconfig_h = f.read()
    with open(fname_appconfig_cpp, "r", encoding="utf-8") as f:
        fdata_appconfig_cpp = f.read()

    # Replace placeholders
    prj_version = data["project"]["version"]
    prj_name = data["project"]["name"]

    # Write VERSION and PRJNAME files
    (project_dir / "VERSION").write_text(prj_version, encoding="utf-8")
    (project_dir / "PRJNAME").write_text(prj_name, encoding="utf-8")

    # Apply substitutions to header
    fdata_appconfig_h = fdata_appconfig_h.replace(
        '"V1.0.0"', f'"{prj_version}"'
    )
    fdata_appconfig_h = fdata_appconfig_h.replace("MYAPP", prj_name)
    fdata_appconfig_h = fdata_appconfig_h.replace("/*APPFUNC_PROTOTYPES*/", data_func_proto)
    fdata_appconfig_h = fdata_appconfig_h.replace("/*APPVARS_DEFINITION*/", data_var_def)

    # Apply substitutions to cpp
    fdata_appconfig_cpp = fdata_appconfig_cpp.replace(
        "/*APPFUNC_IMPLEMENT*/", data_func_impl
    )
    fdata_appconfig_cpp = fdata_appconfig_cpp.replace("/*APPVARS_INIT*/", data_var_init)
    fdata_appconfig_cpp = fdata_appconfig_cpp.replace(
        "/*APPVARS_INIT_SETUP*/", data_var_setup
    )
    fdata_appconfig_cpp = fdata_appconfig_cpp.replace(
        "/*APPVARS_WEB_DEFINITION*/", data_web_def
    )

    # Write output files
    with open(fname_appconfig_cpp, "w", encoding="utf-8") as f:
        f.write(fdata_appconfig_cpp)
    with open(fname_appconfig_h, "w", encoding="utf-8") as f:
        f.write(fdata_appconfig_h)

    print(f"Generated appconfig.h and appconfig.cpp for project '{prj_name}' v{prj_version}")


if __name__ == "__main__":
    main()

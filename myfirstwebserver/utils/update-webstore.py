#!/usr/bin/env python3
"""Generate htmlfs.cpp from HTML/CSS/assets in the html/ directory.

This script reads all files from the html/ directory, embeds them as
C byte arrays, and generates route handlers for the web server.
HTML files are minified before embedding.

Usage:
    python3 update-webstore.py  # Runs in current project directory
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

def html_minify(html_text, remove_comments=True, remove_empty_space=True, remove_all_empty_space=True):
    """Minify HTML text without external dependencies.

    Replacement for htmlmin.minify() — works on Python 3.14+.
    Uses only stdlib (re module).

    Args:
        html_text: HTML string to minify.
        remove_comments: Remove HTML comments.
        remove_empty_space: Collapse multiple spaces/tabs to single space.
        remove_all_empty_space: Remove all whitespace between tags.

    Returns:
        Minified HTML string.
    """
    if remove_comments:
        html_text = re.sub(r'<!--.*?-->', '', html_text, flags=re.DOTALL)

    if remove_all_empty_space:
        html_text = re.sub(r'\s+', ' ', html_text)

    if remove_empty_space:
        html_text = re.sub(r'\s*([<>])\s*', r'\1', html_text)

    return html_text.strip()


def get_content_type(filename: str) -> str:
    """Get the MIME content type for a file extension.

    Args:
        filename: The filename to check.

    Returns:
        MIME content type string.
    """
    if filename.endswith(".html"):
        return "text/html"
    if filename.endswith(".xml"):
        return "text/xml"
    if filename.endswith(".png"):
        return "image/png"
    if filename.endswith(".jpg") or filename.endswith(".jpeg"):
        return "image/jpeg"
    if filename.endswith(".svg"):
        return "image/svg"
    if filename.endswith(".ico"):
        return "image/ico"
    if filename.endswith(".css"):
        return "text/css"
    if filename.endswith(".js"):
        return "text/javascript"
    if filename.endswith(".json"):
        return "application/json"
    if filename.endswith(".webmanifest"):
        return "application/manifest+json"
    if filename.endswith(".woff2"):
        return "font/woff2"
    if filename.endswith(".ttf"):
        return "font/ttf"
    if filename.endswith(".gif"):
        return "image/gif"
    if filename.endswith(".webp"):
        return "image/webp"
    return "text/plain"


def sanitize_var_name(name: str) -> str:
    """Sanitize a filename into a valid C variable name.

    Args:
        name: Original filename.

    Returns:
        Sanitized name safe for C identifiers.
    """
    return name.replace("/", "_").replace(".", "_").replace("-", "_")


def main() -> None:
    """Main entry point."""
    script_dir = Path(__file__).resolve().parent
    project_dir = script_dir.parent if script_dir.name == "utils" else script_dir

    html_file = project_dir / "src" / "wifimcu" / "htmlfs.cpp"
    html_dir = project_dir / "html"

    if not html_dir.is_dir():
        print(f"Error: html/ directory not found: {html_dir}", file=sys.stderr)
        return

    # Collect all files in html/ directory
    html_files: list[tuple[str, str, str, str]] = []  # (filepath, var_name, route_path, content_type)

    for root, dirs, files in os.walk(str(html_dir)):
        for filename in files:
            if filename == ".DS_Store":
                continue

            filepath = os.path.join(root, filename)
            content_type = get_content_type(filename)
            rel_path = os.path.relpath(filepath, str(html_dir))
            var_name = sanitize_var_name(rel_path)
            route_path = "/" + rel_path.replace(os.sep, "/")

            file_type = "text" if content_type.startswith("text") else "binary"
            html_files.append((filepath, var_name, route_path, file_type, content_type))

    # Build init script
    init_script_lines = [
        "#if defined(ARDUINO_ARCH_ESP8266)\r\n",
        "  ESP8266WebServer* _pServer;\r\n",
        "#else\r\n",
        "  WebServer* _pServer;\r\n",
        "#endif\r\n",
        "#if defined(ARDUINO_ARCH_ESP8266)\r\n",
        "  void HtmlFs_Init(ESP8266WebServer* pServer)\r\n",
        "#else\r\n",
        "  void HtmlFs_Init(WebServer* pServer)\r\n",
        "#endif\r\n",
        "{\r\n",
        "    _pServer = pServer;\r\n",
    ]

    # Open output file
    with open(html_file, "w", encoding="utf-8") as f:
        # Write includes
        f.write('#include "htmlfs.h"\r\n')
        f.write('#include "wifimcuctrl.h"\r\n')
        f.write('#include <stdint.h>\r\n')
        f.write('#include <Arduino.h>\r\n')
        f.write('#if defined(ARDUINO_ARCH_ESP8266)\r\n')
        f.write("  #include <ESP8266WebServer.h>\r\n")
        f.write("#else\r\n")
        f.write("  #include <WebServer.h>\r\n")
        f.write("#endif\r\n")

        # Process each file
        for filepath, var_name, route_path, file_type, content_type in html_files:
            # Special case: index.html -> /
            if route_path == "/index.html":
                route_path = "/"

            init_script_lines.append(f'    _pServer->on("{route_path}", []() {{\r\n')
            init_script_lines.append("        WifiMcuCtrl_KeepAlive();\r\n")

            if file_type == "text":
                init_script_lines.append(
                    f'        _pServer->send(200, "{content_type}", (char*)au8{var_name});\r\n'
                )
            else:
                file_size = os.path.getsize(filepath)
                init_script_lines.append(
                    f'        _pServer->send_P(200, "{content_type}", (char*)au8{var_name}, {file_size});\r\n'
                )
            init_script_lines.append("    });\r\n")

            # Write embedded data
            if file_type == "text":
                f.write(f"const PLACE_IROM char au8{var_name}[] = ")

                try:
                    with open(filepath, "r", encoding="utf-8") as hf:
                        lines = hf.readlines()

                    for line in lines:
                        processed = line
                        if content_type == "text/html":
                            try:
                                processed = html_minify(
                                    processed,
                                    remove_comments=True,
                                    remove_empty_space=True,
                                    remove_all_empty_space=True,
                                )
                            except Exception:
                                pass  # Keep original line if minification fails

                        processed = processed.replace('"', '\\"')
                        processed = processed.replace("\r\n", "")
                        processed = processed.replace("\n", "")
                        f.write(f'"{processed}\\r\\n"\r\n')

                except (OSError, UnicodeDecodeError) as e:
                    print(f"Warning: Could not read {filepath}: {e}", file=sys.stderr)

                f.write(";\r\n")

            else:
                # Binary file
                file_size = os.path.getsize(filepath)
                f.write(f"const PLACE_IROM uint8_t au8{var_name}[{file_size}] = {{")

                try:
                    with open(filepath, "rb") as bf:
                        byte = bf.read(1)
                        while byte:
                            f.write(f"{hex(bytearray(byte)[0])}, ")
                            byte = bf.read(1)
                except OSError as e:
                    print(f"Warning: Could not read {filepath}: {e}", file=sys.stderr)

                f.write("};\r\n")

    # Write init script at end of file
    init_script_lines.append("}\r\n")
    with open(html_file, "a", encoding="utf-8") as f:
        f.write("\r\n" + "".join(init_script_lines))

    print(f"Generated {html_file}")


if __name__ == "__main__":
    main()

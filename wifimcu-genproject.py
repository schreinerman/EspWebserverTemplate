#!/usr/bin/env python3
"""Generate a new webserver project from the template.

This tool copies the Arduino webserver template and customizes it
based on a JSON configuration file containing project metadata
and user-defined variables.

Usage:
    python3 wifimcu-genproject.py --name <project_name> --conf <config.json>
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate a new Arduino webserver project from template",
    )
    parser.add_argument(
        "--name",
        required=False,
        help="Name of the new project directory (required unless --update)",
    )
    parser.add_argument(
        "--conf",
        required=False,
        help="Path to the application JSON configuration file (required unless --update)",
    )
    parser.add_argument(
        "--update",
        metavar="PROJECT_DIR",
        nargs="?",
        const="",
        default=None,
        help="Update an existing project with latest template sources (src/wifimcu/, utils/, Makefile, build.sh; optional: project dir)",
    )
    return parser.parse_args()


def validate_config(config_path: Path) -> dict:
    """Validate and load the JSON configuration file.

    Args:
        config_path: Path to the JSON config file.

    Returns:
        Parsed JSON data as a dictionary.

    Raises:
        SystemExit: If the file does not exist or contains invalid JSON.
    """
    if not config_path.is_file():
        print(f"Error: Configuration file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in {config_path}: {e}", file=sys.stderr)
        sys.exit(1)

    # Validate required fields
    if "project" not in data:
        print("Error: Config must contain 'project' section", file=sys.stderr)
        sys.exit(1)
    if "name" not in data["project"] or "version" not in data["project"]:
        print("Error: 'project' section must have 'name' and 'version'", file=sys.stderr)
        sys.exit(1)

    return data




def copy_template(src: Path, dst: Path) -> None:
    """Copy the template directory to the destination.

    Excludes .vscode/ and .github/ which are template-repo-only.

    Args:
        src: Source template directory.
        dst: Destination directory.

    Raises:
        SystemExit: If the copy fails or destination already exists.
    """
    if dst.exists():
        print(f"Error: Destination already exists: {dst}", file=sys.stderr)
        sys.exit(1)

    def _ignore_dirs(_, dirs):
        return [d for d in dirs if d in (".vscode", ".github")]

    try:
        shutil.copytree(src, dst, dirs_exist_ok=False, ignore=_ignore_dirs)
    except shutil.Error as e:
        print(f"Error: Failed to copy template: {e}", file=sys.stderr)
        sys.exit(1)


def rename_ino(project_dir: Path, project_name: str) -> None:
    """Rename template.ino to <project_name>.ino.

    Args:
        project_dir: The generated project directory.
        project_name: The project name.
    """
    ino_src = project_dir / "template.ino"
    ino_dst = project_dir / f"{project_name}.ino"

    if not ino_src.is_file():
        print(f"Error: template.ino not found in {project_dir}", file=sys.stderr)
        sys.exit(1)

    ino_src.rename(ino_dst)


def copy_config(config_src: Path, project_dir: Path) -> None:
    """Copy the user config file to the project directory.

    Args:
        config_src: Path to user's config file.
        project_dir: The generated project directory.
    """
    config_dst = project_dir / "appconfig.json"
    try:
        shutil.copy2(config_src, config_dst)
    except shutil.Error as e:
        print(f"Error: Failed to copy config: {e}", file=sys.stderr)
        sys.exit(1)


def run_script(project_dir: Path, script_name: str, script_args: list[str] | None = None) -> None:
    """Run a Python script within the project directory.

    Args:
        project_dir: The project directory to run the script in.
        script_name: Name of the script to run.
        script_args: Optional additional arguments to pass.

    Raises:
        SystemExit: If the script fails.
    """
    script_path = project_dir / "utils" / script_name
    if not script_path.is_file():
        print(f"Error: Script not found: {script_path}", file=sys.stderr)
        sys.exit(1)

    cmd = [sys.executable, str(script_path)]
    if script_args:
        cmd.extend(script_args)

    print(f"  Running: {script_name}...")
    result = subprocess.run(
        cmd,
        cwd=str(project_dir),
        capture_output=False,
        text=True,
    )

    if result.returncode != 0:
        print(f"Error: {script_name} failed with exit code {result.returncode}", file=sys.stderr)
        sys.exit(1)


def update_project(template_dir: Path, project_dir: Path) -> None:
    """Update an existing project with latest template sources.

    Copies: src/wifimcu/*.cpp, src/wifimcu/*.h, utils/*.py,
            Makefile, build.sh from template to project.
    For sketch.yaml, asks the user if it should be overwritten.

    Args:
        template_dir: Path to the template directory.
        project_dir: Path to the existing project directory.

    Raises:
        SystemExit: If project directory does not exist or is invalid.
    """
    project_dir = project_dir.resolve()
    # Files to update (from template root to project root)
    root_files = ["Makefile", "build.sh"]

    # Files to update in src/wifimcu/
    wifimcu_files = list(template_dir.glob("src/wifimcu/*.cpp")) + list(template_dir.glob("src/wifimcu/*.h"))

    # Files to update in utils/
    utils_files = list(template_dir.glob("utils/*.py"))

    if not project_dir.is_dir():
        print(f"Error: Project directory not found: {project_dir}", file=sys.stderr)
        sys.exit(1)

    print(f"Updating project: {project_dir}")
    print(f"  Template: {template_dir}")
    print()

    # Update root files
    for src_file in root_files:
        src = template_dir / src_file
        dst = project_dir / src_file
        if src.is_file():
            if dst.is_file():
                shutil.copy2(src, dst)
                print(f"  Updated: {src_file}")
            else:
                print(f"  New file: {src_file}")
                shutil.copy2(src, dst)
        else:
            print(f"  Skipped (not in template): {src_file}")

    # Update src/wifimcu/ files
    for src_file in wifimcu_files:
        dst = project_dir / src_file.relative_to(template_dir)
        if dst.is_file():
            shutil.copy2(src_file, dst)
            print(f"  Updated: {dst}")
        else:
            print(f"  New file: {dst}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dst)

    # Update utils/ files
    for src_file in utils_files:
        dst = project_dir / src_file.relative_to(template_dir)
        if dst.is_file():
            shutil.copy2(src_file, dst)
            print(f"  Updated: {dst}")
        else:
            print(f"  New file: {dst}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dst)

    # Handle sketch.yaml separately - ask user
    sketch_src = template_dir / "sketch.yaml"
    sketch_dst = project_dir / "sketch.yaml"
    if sketch_src.is_file():
        if sketch_dst.is_file():
            response = input("\n  sketch.yaml exists in project. Overwrite? [y/N]: ").strip().lower()
            if response in ("y", "yes"):
                shutil.copy2(sketch_src, sketch_dst)
                print("  Updated: sketch.yaml")
            else:
                print("  Skipped: sketch.yaml")
        else:
            shutil.copy2(sketch_src, sketch_dst)
            print("  New file: sketch.yaml")

    # Re-run build scripts
    print()
    print("  Re-running build scripts...")
    run_script(project_dir, "update-appconfig.py")
    run_script(project_dir, "update-favicon.py")
    run_script(project_dir, "update-webstore.py")

    print(f"\nProject '{project_dir.name}' updated successfully.")


def main() -> None:
    """Main entry point for the project generator."""
    args = parse_args()

    script_path = Path(__file__).resolve()
    script_dir = script_path.parent
    template_dir = script_dir / "wifimcu_genproject_pkg" / "template"

    if not template_dir.is_dir():
        print(f"Error: Template directory not found: {template_dir}", file=sys.stderr)
        sys.exit(1)

    # --update mode
    if args.update is not None:
        update_dir = Path(args.update) if args.update else Path.cwd()
        update_project(template_dir, update_dir)
        return

    # Normal generation mode
    if not args.name or not args.conf:
        print("Error: --name and --conf are required (or use --update)", file=sys.stderr)
        sys.exit(1)

    project_dir = Path.cwd() / args.name
    config_path = Path(args.conf)

    print(f"Generating project: {args.name}")
    print(f"  Template: {template_dir}")
    print(f"  Config: {config_path}")

    # Step 1: Copy template
    print("  Copying template...")
    copy_template(template_dir, project_dir)

    # Step 2: Rename template.ino
    print("  Renaming template.ino...")
    rename_ino(project_dir, args.name)

    # Step 3: Copy config
    print("  Copying config...")
    copy_config(config_path, project_dir)

    # Step 4: Run build scripts
    print("  Running build scripts...")
    run_script(project_dir, "update-appconfig.py")
    run_script(project_dir, "update-favicon.py")
    run_script(project_dir, "update-webstore.py")

    print(f"\nProject '{args.name}' generated successfully at {project_dir}")


if __name__ == "__main__":
    main()

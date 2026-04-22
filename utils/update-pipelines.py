#!/usr/bin/env python3
"""Generate pipeline configurations for a new project.

This script generates CI/CD pipeline configurations from templates
and injects project metadata (name, version) from appconfig.json.

Generated files:
  .github/workflows/ci.yml        - GitHub Actions
  .gitlab-ci.yml                  - GitLab CI
  azure-pipelines.yml             - Azure Pipelines

Usage:
    python3 update-pipelines.py  # Runs in current project directory
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


# GitHub Actions workflow template
GITHUB_ACTIONS_TEMPLATE = """name: C/C++ CI

on:
  push:
    branches: [ "main", "develop" ]
  pull_request:
    branches: [ "main" ]

jobs:
  build:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        target: [esp8266, esp32, rp2040, rp2350]

    steps:
    - uses: actions/checkout@v4

    - name: Install dependencies
      run: |
        sudo chmod +x ./build.sh
        ./build.sh prepare

    - name: Build firmware (${{{{matrix.target}}}})
      run: |
        arduino-cli compile --build-path build --profile ${{{{matrix.target}}}}}
      env:
        TARGET: ${{{{matrix.target}}}}}

    - name: Upload firmware artifacts
      uses: actions/upload-artifact@v4
      with:
        name: firmware-${{{{{matrix.target}}}}}-$PRJ_NAME_UPPER-$PRJ_VERSION
        path: release/*
        retention-days: 7
"""

# GitLab CI template
GITLAB_CI_TEMPLATE = """image: debian:latest

stages:
  - build
  - test

variables:
  DOCKER_HOST: tcp://docker:2375/
  DOCKER_DRIVER: overlay2
  DOCKER_TLS_CERTDIR: ""

before_script:
  - chmod +x ./build.sh
  - ./build.sh prepare

build:
  stage: build
  script:
    - ./build.sh build
  artifacts:
    paths:
      - release/
    expire_in: 1 week
  rules:
    - if: '$CI_COMMIT_BRANCH == "main"'

test:
  stage: test
  script:
    - ./build.sh test
  rules:
    - if: '$CI_COMMIT_BRANCH == "main"'
"""

# Azure Pipelines template
AZURE_PIPELINES_TEMPLATE = """trigger:
  branches:
    include:
      - main
      - develop

pr:
  branches:
    include:
      - main

pool:
  vmImage: 'ubuntu-latest'

steps:
  - task: UsePythonVersion@0
    inputs:
      versionSpec: '3.11'
      addToPath: true

  - script: |
      python3 -m pip install --upgrade pip
      python3 -m pip install -r requirements.txt
    displayName: 'Install dependencies'

  - script: |
      sudo chmod +x ./build.sh
      ./build.sh prepare
    displayName: 'Prepare build environment'

  - script: ./build.sh build
    displayName: 'Build firmware'

  - task: PublishPipelineArtifact@1
    inputs:
      targetPath: 'release'
      artifact: '$PRJ_NAME_UPPER-$PRJ_VERSION-firmware'
      publishLocation: 'pipeline'
"""

# Map of output filename -> template string
PIPELINE_TEMPLATES = {
    ".github/workflows/ci.yml": GITHUB_ACTIONS_TEMPLATE,
    ".gitlab-ci.yml": GITLAB_CI_TEMPLATE,
    "azure-pipelines.yml": AZURE_PIPELINES_TEMPLATE,
}


def load_config(project_dir: Path) -> dict:
    """Load appconfig.json from the project directory.

    Args:
        project_dir: The project directory.

    Returns:
        Parsed JSON data as a dictionary.

    Raises:
        SystemExit: If config file not found or invalid.
    """
    config_path = project_dir / "appconfig.json"
    if not config_path.is_file():
        print(f"Error: Config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in {config_path}: {e}", file=sys.stderr)
        sys.exit(1)

    if "project" not in data:
        print("Error: Config must contain 'project' section", file=sys.stderr)
        sys.exit(1)

    return data


def apply_placeholders(content: str, replacements: dict[str, str]) -> str:
    """Replace placeholders in content with actual values.

    Args:
        content: Template content string.
        replacements: Dict of placeholder -> value mappings.

    Returns:
        Content with placeholders replaced.
    """
    for placeholder, value in replacements.items():
        content = content.replace(placeholder, value or "")
    return content


def ensure_github_dir(project_dir: Path) -> None:
    """Ensure the .github/workflows/ directory structure exists.

    Args:
        project_dir: The project directory.
    """
    workflows_dir = project_dir / ".github" / "workflows"
    workflows_dir.mkdir(parents=True, exist_ok=True)


def main() -> None:
    """Generate pipeline configurations for the project."""
    # Determine project directory
    utils_dir = Path(__file__).resolve().parent
    project_dir = utils_dir.parent if utils_dir.name == "utils" else utils_dir

    # Load config
    data = load_config(project_dir)
    prj_name = data["project"]["name"]
    prj_version = data["project"]["version"]

    # Build replacements map
    replacements = {
        "{{PRJ_NAME}}": prj_name,
        "{{PRJ_VERSION}}": prj_version,
        "{{PRJ_NAME_UPPER}}": prj_name.upper().replace("-", "_"),
        "{{PRJ_VERSION_DOTTED}}": prj_version.replace(".", "_"),
    }

    print(f"Generating CI/CD pipelines for project '{prj_name}' v{prj_version}")

    # Generate GitHub Actions workflow
    print("  Generating GitHub Actions workflow...")
    ensure_github_dir(project_dir)
    gh_content = apply_placeholders(
        PIPELINE_TEMPLATES[".github/workflows/ci.yml"], replacements
    )
    (project_dir / ".github/workflows/ci.yml").write_text(gh_content, encoding="utf-8")
    print("    Created: .github/workflows/ci.yml")

    # Generate GitLab CI configuration
    print("  Generating GitLab CI configuration...")
    gl_content = apply_placeholders(
        PIPELINE_TEMPLATES[".gitlab-ci.yml"], replacements
    )
    (project_dir / ".gitlab-ci.yml").write_text(gl_content, encoding="utf-8")
    print("    Created: .gitlab-ci.yml")

    # Generate Azure Pipelines configuration
    print("  Generating Azure Pipelines configuration...")
    azure_content = apply_placeholders(
        PIPELINE_TEMPLATES["azure-pipelines.yml"], replacements
    )
    (project_dir / "azure-pipelines.yml").write_text(azure_content, encoding="utf-8")
    print("    Created: azure-pipelines.yml")

    print(f"  All pipeline files generated for '{prj_name}'")


if __name__ == "__main__":
    main()

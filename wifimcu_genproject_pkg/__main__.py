#!/usr/bin/env python3
"""Package entry point for wifimcu-genproject.

Usage:
    python -m wifimcu_genproject_pkg --name <project> --conf <config.json>
"""

from __future__ import annotations

from wifimcu_genproject_pkg.core import main

if __name__ == "__main__":
    main()

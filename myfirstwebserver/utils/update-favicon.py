#!/usr/bin/env python3
"""Generate favicon variants from a source logo image.

Reads a source PNG image and generates multiple favicon sizes
for web use (Android, iOS, browser icons).

Usage:
    python3 update-favicon.py  # Uses default paths in project directory
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PIL import Image
from pilkit.processors import ProcessorPipeline, ResizeToFit


# Output sizes: [filename, logo_size, box_size]
ICON_SIZES = [
    ["android-chrome-192x192", [192, 192], [192, 192]],
    ["android-chrome-256x256", [256, 256], [256, 256]],
    ["android-chrome-512x512", [512, 512], [512, 512]],
    ["apple-touch-icon", [180, 180], [180, 180]],
    ["favicon-16x16", [16, 16], [16, 16]],
    ["favicon-32x32", [32, 32], [32, 32]],
    ["msapplication-icon-144x144", [144, 144], [144, 144]],
    ["mstile-150x150", [150, 150], [150, 150]],
]

FAVICON_SIZE = 48


def update_favicon(original_image: Path, directory: Path) -> None:
    """Generate all favicon variants from the source image.

    Args:
        original_image: Path to the source logo PNG.
        directory: Output directory for generated icons.
    """
    if not original_image.is_file():
        print(f"Error: Source image not found: {original_image}", file=sys.stderr)
        sys.exit(1)

    # Generate sized icons
    for size_info in ICON_SIZES:
        filename = size_info[0]
        box_size = size_info[2]

        im = Image.open(original_image)
        processor = ProcessorPipeline([ResizeToFit(box_size[0], box_size[1])])
        result = processor.process(im)

        background = Image.new("RGBA", box_size, (255, 255, 255, 0))
        background.paste(
            result,
            (
                int((box_size[0] - result.size[0]) / 2),
                int((box_size[1] - result.size[1]) / 2),
            ),
        )
        background = background.convert("P", palette=Image.ADAPTIVE, colors=256)
        output_path = directory / f"{filename}.png"
        background.save(output_path, optimize=True)

    # Generate favicon.ico (48x48)
    im = Image.open(original_image)
    processor = ProcessorPipeline([ResizeToFit(FAVICON_SIZE, FAVICON_SIZE)])
    result = processor.process(im)

    img = Image.new("RGBA", [FAVICON_SIZE, FAVICON_SIZE], (255, 255, 255, 0))
    img.paste(
        result,
        (
            int((FAVICON_SIZE - result.size[0]) / 2),
            int((FAVICON_SIZE - result.size[1]) / 2),
        ),
    )

    # Write favicon.ico to parent of output directory
    parent_dir = directory.parent
    favicon_path = parent_dir / "favicon.ico"
    img.save(favicon_path)


def main() -> None:
    """Main entry point."""
    script_dir = Path(__file__).resolve().parent
    project_dir = script_dir.parent if script_dir.name == "utils" else script_dir

    default_output_path = project_dir / "html" / "icons"
    default_logo_image = project_dir / "logo" / "icon.png"

    # Create output directory
    default_output_path.mkdir(parents=True, exist_ok=True)

    # Run favicon generation
    update_favicon(default_logo_image, default_output_path)
    print(f"Generated favicon icons in {default_output_path}")


if __name__ == "__main__":
    main()

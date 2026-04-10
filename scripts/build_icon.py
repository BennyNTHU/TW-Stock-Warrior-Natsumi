"""
#=============================================================================
#  TW Stocks Desktop App build_icon.py - convert a PNG asset into a Windows ICO.
#
#  Purpose
#  -------
#    - Wrap a PNG image into a Windows ICO container for installer and app use.
#    - Keep icon generation reproducible without external imaging dependencies.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Build the Windows icon asset from the user-provided application image.
#
#  Notes for Future Developers
#  ---------------------------
#    - Modern Windows versions support PNG-compressed icon payloads.
#=============================================================================
"""

from __future__ import annotations

import argparse
import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QImage


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_ICON_SIZE = 128


def build_ico(png_path: Path, ico_path: Path) -> None:
    """Convert a PNG file into a single-image ICO file.

    Args:
        png_path: Source PNG image path.
        ico_path: Output ICO image path.
    """

    png_bytes = _build_scaled_png_bytes(png_path)
    width, height = struct.unpack(">II", png_bytes[16:24])
    ico_width = 0 if width >= 256 else width
    ico_height = 0 if height >= 256 else height
    image_offset = 6 + 16
    directory_entry = struct.pack(
        "<BBBBHHII",
        ico_width,
        ico_height,
        0,
        0,
        1,
        32,
        len(png_bytes),
        image_offset,
    )
    ico_bytes = struct.pack("<HHH", 0, 1, 1) + directory_entry + png_bytes
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    ico_path.write_bytes(ico_bytes)


def _build_scaled_png_bytes(png_path: Path) -> bytes:
    """Load the source PNG and return a PNG payload suitable for ICO embedding.

    Args:
        png_path: Source PNG path.

    Returns:
        PNG bytes scaled to a Windows-friendly icon size.
    """

    image = QImage(str(png_path))
    if image.isNull():
        raise ValueError(f"Unable to load image from {png_path}.")
    scaled = image.scaled(
        MAX_ICON_SIZE,
        MAX_ICON_SIZE,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    byte_array = QByteArray()
    buffer = QBuffer(byte_array)
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly):
        raise ValueError("Unable to open in-memory PNG buffer.")
    if not scaled.save(buffer, "PNG"):
        raise ValueError("Unable to encode scaled image as PNG.")
    png_bytes = bytes(byte_array)
    if not png_bytes.startswith(PNG_SIGNATURE):
        raise ValueError("Generated icon payload is not a valid PNG stream.")
    return png_bytes


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for icon generation."""

    parser = argparse.ArgumentParser(description="Convert a PNG file into an ICO file.")
    parser.add_argument("png_path", type=Path, help="Source PNG path.")
    parser.add_argument("ico_path", type=Path, help="Target ICO path.")
    return parser.parse_args()


def main() -> None:
    """Run the icon generation command."""

    args = parse_args()
    build_ico(args.png_path, args.ico_path)


if __name__ == "__main__":
    main()

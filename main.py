#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program.

The bounty asks for one AI-generated picture of a kitten, as endearing
as possible, written to /output/entry.png.  This program ships the
picture it was built with (kitten.jpg, a 1024x1024 AI-generated photo of
a tiny cream kitten peeking out of a knitted basket in warm golden
light), checks it against the competition gate, and writes it out.

Gate (from RULES.txt): the file must be a whole PNG or JPEG, at most
1 MiB (1,048,576 bytes) and at most 1024 by 1024 pixels.

Only the Python standard library is used.  No network, no environment
secrets, nothing is read from outside this repository.
"""

import os
import struct
import sys

MAX_BYTES = 1_048_576
MAX_SIDE = 1024
ASSET_NAME = "kitten.jpg"
OUTPUT_NAME = "entry.png"


def asset_path() -> str:
    """Path of the shipped picture, next to this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, ASSET_NAME)


def output_dir() -> str:
    """Where the harness wants the entry: MAKEFUN_OUTPUT_DIR or /output."""
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def jpeg_dimensions(data: bytes) -> tuple:
    """Return (width, height) of a JPEG by scanning its markers.

    Raises ValueError when no start-of-frame marker is found.
    """
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing SOI marker")
    i = 2
    while i + 1 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # baseline / extended / progressive
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if marker == 0xDA:
            # Start of scan: entropy-coded data follows, so no frame
            # marker can appear after this point.
            break
        if i + 4 > len(data):
            break
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        if length < 2 or i + 2 + length > len(data):
            raise ValueError("not a JPEG: truncated segment")
        i += 2 + length
    raise ValueError("not a JPEG: no start-of-frame marker found")


def png_dimensions(data: bytes) -> tuple:
    """Return (width, height) of a PNG from its IHDR chunk."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG: missing signature")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def check_gate(data: bytes) -> tuple:
    """Validate the picture against the competition gate.

    Returns (width, height).  Raises ValueError on any failure.
    """
    if len(data) > MAX_BYTES:
        raise ValueError(
            "gate: file is %d bytes, over the 1 MiB limit" % len(data)
        )
    if data[:2] == b"\xff\xd8":
        width, height = jpeg_dimensions(data)
        kind = "JPEG"
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = png_dimensions(data)
        kind = "PNG"
    else:
        raise ValueError("gate: file is neither JPEG nor PNG")
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(
            "gate: %dx%d exceeds the 1024x1024 limit" % (width, height)
        )
    if width <= 0 or height <= 0:
        raise ValueError("gate: invalid dimensions %dx%d" % (width, height))
    print("gate: %s %dx%d, %d bytes — OK" % (kind, width, height, len(data)))
    return width, height


def main() -> int:
    source = asset_path()
    try:
        with open(source, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        print("error: cannot read shipped picture %s: %s" % (source, exc),
              file=sys.stderr)
        return 1

    try:
        check_gate(data)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1

    out_dir = output_dir()
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, OUTPUT_NAME)
    with open(target, "wb") as handle:
        handle.write(data)
    print("wrote %s (%d bytes)" % (target, len(data)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

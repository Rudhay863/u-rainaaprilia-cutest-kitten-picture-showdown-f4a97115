#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown -- entry program.

Writes the bundled AI-generated kitten picture to /output/entry.png.

The picture lives in this repository at assets/kitten.png. This program
does no network access and uses no randomness: it reads the bundled
file, checks that it is a whole, well-formed PNG inside the
competition's limits, and then copies it byte-for-byte to
/output/entry.png.
"""

import os
import shutil
import struct
import sys

# The bundled picture, next to this script.
SOURCE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "assets", "kitten.png"
)
DEST = "/output/entry.png"

# Competition gate limits for /output/entry.png.
MAX_BYTES = 1_048_576  # 1 MiB
MAX_WIDTH = 1024
MAX_HEIGHT = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PNG_IEND = b"IEND"
PNG_IHDR = b"IHDR"


def read_png_info(data):
    """Return (width, height) of a PNG, or raise ValueError if malformed.

    Walks the chunk list from the start: the file must begin with the
    PNG magic, its first chunk must be IHDR (which carries the width
    and height), and the chunk list must end with a proper IEND chunk
    so the file is whole, not truncated.
    """
    if len(data) < 8 or data[:8] != PNG_MAGIC:
        raise ValueError("not a PNG file: bad magic bytes")

    offset = 8
    width = None
    height = None
    seen_iend = False

    while offset + 8 <= len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        chunk_type = data[offset + 4:offset + 8]
        chunk_end = offset + 8 + length + 4  # data + CRC
        if chunk_end > len(data):
            raise ValueError("truncated PNG chunk: %r" % chunk_type)
        if chunk_type == PNG_IHDR:
            if length != 13:
                raise ValueError("IHDR chunk has wrong length")
            width, height = struct.unpack(
                ">II", data[offset + 8:offset + 16]
            )
        elif chunk_type == PNG_IEND:
            if length != 0:
                raise ValueError("IEND chunk has wrong length")
            seen_iend = True
        offset = chunk_end

    if width is None or height is None:
        raise ValueError("PNG has no IHDR chunk")
    if not seen_iend:
        raise ValueError("PNG has no IEND chunk: file is truncated")
    if offset != len(data):
        raise ValueError("trailing bytes after IEND chunk")
    return width, height


def validate(data):
    """Check the bundled image against the competition gate.

    Returns (width, height). Raises ValueError with a plain message
    when any limit is broken, so the run fails loudly instead of
    writing an entry the gate would refuse.
    """
    if len(data) > MAX_BYTES:
        raise ValueError(
            "image is %d bytes, over the %d byte limit"
            % (len(data), MAX_BYTES)
        )
    width, height = read_png_info(data)
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        raise ValueError(
            "image is %dx%d, over the %dx%d limit"
            % (width, height, MAX_WIDTH, MAX_HEIGHT)
        )
    if width == 0 or height == 0:
        raise ValueError("image has a zero dimension")
    return width, height


def main():
    if not os.path.isfile(SOURCE):
        print("bundled image not found: %s" % SOURCE, file=sys.stderr)
        return 1

    with open(SOURCE, "rb") as handle:
        data = handle.read()

    try:
        width, height = validate(data)
    except ValueError as exc:
        print("invalid entry image: %s" % exc, file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    with open(DEST, "wb") as handle:
        handle.write(data)

    # Re-read the copy and confirm it is byte-for-byte the source.
    with open(DEST, "rb") as handle:
        written = handle.read()
    if written != data:
        print("output does not match the source image", file=sys.stderr)
        return 1

    print(
        "wrote %s (%dx%d, %d bytes)"
        % (DEST, width, height, len(data))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Write the Sunday 6 December 2026 front page to the output directory.

The page itself ships with this repository as entry.png (the news is in
the entry, as the program runs with no network). This program validates
that file as a whole PNG within the competition caps, copies it byte
for byte to the output path, and reads the copy back to prove the two
match. Standard library only, so it runs anywhere Python 3 does.
"""
import os
import struct
import sys
import zlib
from pathlib import Path

MAX_SIDE = 1024
MAX_BYTES = 1_048_576
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(data: bytes) -> tuple[int, int]:
    """Return (width, height) if data is a whole PNG within the caps."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the {MAX_BYTES} cap")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("missing PNG signature")
    pos = len(PNG_SIGNATURE)
    width = height = None
    seen_idat = False
    seen_iend = False
    first_chunk = True
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        end = pos + 8 + length
        if end + 4 > len(data):
            raise ValueError(f"truncated {kind!r} chunk")
        payload = data[pos + 8:end]
        (crc,) = struct.unpack(">I", data[end:end + 4])
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != crc:
            raise ValueError(f"bad CRC in {kind!r} chunk")
        if first_chunk and kind != b"IHDR":
            raise ValueError("first PNG chunk is not IHDR")
        first_chunk = False
        if kind == b"IHDR":
            if length != 13:
                raise ValueError(f"IHDR is {length} bytes, expected 13")
            width, height = struct.unpack(">II", payload[:8])
        elif kind == b"IDAT":
            seen_idat = True
        elif kind == b"IEND":
            seen_iend = True
            pos = end + 4
            break
        pos = end + 4
    if width is None or not seen_idat or not seen_iend:
        raise ValueError("PNG is missing IHDR, IDAT or IEND")
    if pos != len(data):
        raise ValueError("trailing bytes after IEND")
    if width < 1 or height < 1:
        raise ValueError(f"image has empty dimension {width}x{height}")
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"image is {width}x{height}, over the {MAX_SIDE} cap")
    return width, height


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    data = source.read_bytes()
    width, height = validate_png(data)

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.png"
    out_path.write_bytes(data)

    if out_path.read_bytes() != data:
        raise ValueError("read-back copy does not match the source image")
    print(f"wrote {out_path} ({width}x{height}, {len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

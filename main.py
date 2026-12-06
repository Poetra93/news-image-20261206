"""Copy entry.png to the output directory, byte-for-byte.

Stdlib only. Validates the PNG before copying: magic bytes and the
IHDR width/height, so a corrupt or wrong-sized image is rejected
instead of silently shipped.
"""
import os
import shutil
import struct
import sys
import zlib

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")


def validate(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("entry.png: bad PNG magic")
    # Walk every chunk: length, type, data, CRC; require IEND at the end.
    pos = 8
    seen_ihdr = False
    width = height = 0
    while True:
        if pos + 8 > len(data):
            raise SystemExit("entry.png: truncated chunk header")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 8 + length + 4
        if end > len(data):
            raise SystemExit("entry.png: truncated %s chunk" % ctype.decode("latin1"))
        stored_crc = struct.unpack(">I", data[end - 4:end])[0]
        calc_crc = zlib.crc32(ctype)
        calc_crc = zlib.crc32(data[pos + 8:pos + 8 + length], calc_crc)
        if stored_crc != calc_crc:
            raise SystemExit("entry.png: bad CRC in %s chunk" % ctype.decode("latin1"))
        if ctype == b"IHDR":
            if length != 13:
                raise SystemExit("entry.png: bad IHDR length")
            width, height = struct.unpack(">II", data[pos + 8:pos + 16])
            seen_ihdr = True
        if ctype == b"IEND":
            if end != len(data):
                raise SystemExit("entry.png: trailing bytes after IEND")
            break
        pos = end
    if not seen_ihdr:
        raise SystemExit("entry.png: missing IHDR")
    if width > 1024 or height > 1024:
        raise SystemExit("entry.png: %dx%d exceeds 1024x1024" % (width, height))
    return width, height


def main():
    width, height = validate(SRC)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(SRC, dst)
    print("wrote %s (%dx%d)" % (dst, width, height))


if __name__ == "__main__":
    main()

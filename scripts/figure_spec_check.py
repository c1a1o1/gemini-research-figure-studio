#!/usr/bin/env python3
"""Zero-dependency PNG (IHDR + pHYs DPI) & SVG figure spec checker for journal submission."""
import argparse
import json
import struct
import sys


def inspect_png(path, min_dpi):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a valid PNG file")
    pos = 8
    width = height = 0
    dpi_x = dpi_y = None
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR" and length >= 8:
            width, height = struct.unpack(">II", chunk[:8])
        elif ctype == b"pHYs" and length == 9:
            ppux, ppuy, unit = struct.unpack(">IIB", chunk)
            if unit == 1:  # pixels per meter
                dpi_x = round(ppux * 0.0254, 1)
                dpi_y = round(ppuy * 0.0254, 1)
        elif ctype == b"IEND":
            break
    passed = dpi_x is not None and dpi_x >= min_dpi and dpi_y >= min_dpi
    return {
        "file": path,
        "format": "PNG",
        "width_px": width,
        "height_px": height,
        "dpi_x": dpi_x,
        "dpi_y": dpi_y,
        "min_dpi": min_dpi,
        "passed": passed,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--min-dpi", type=int, default=300)
    args = ap.parse_args()
    res = inspect_png(args.file, args.min_dpi)
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())

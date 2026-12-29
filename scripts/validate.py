#!/usr/bin/env python3
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_png(path, w, h, dpi):
    def chunk(ctype, data):
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    ppm = int(round(dpi / 0.0254))
    phys = struct.pack(">IIB", ppm, ppm, 1)
    raw = b"".join(b"\x00" + b"\xff\xff\xff" * w for _ in range(h))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"pHYs", phys) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    json.load(open(os.path.join(ROOT, "gemini-extension.json"), encoding="utf-8"))
    pal = json.load(open(os.path.join(ROOT, "palettes/okabe-ito-journal.json"), encoding="utf-8"))
    assert pal["journal_specs"]["nature"]["min_dpi"] == 300

    for s in [
        ".gemini/skills/multimodal-figure-critique/SKILL.md",
        ".gemini/skills/table-to-latex-booktabs/SKILL.md",
        ".gemini/skills/paper-claims-vs-data/SKILL.md",
    ]:
        assert re.match(r"^---\n.*?name:.*?description:.*?\n---\n", open(os.path.join(ROOT, s), encoding="utf-8").read(), re.S)

    checker = os.path.join(ROOT, "scripts/figure_spec_check.py")
    with tempfile.TemporaryDirectory() as td:
        hi = os.path.join(td, "hi.png")
        lo = os.path.join(td, "lo.png")
        make_png(hi, 16, 16, 300)
        make_png(lo, 16, 16, 72)
        rh = subprocess.run([sys.executable, checker, hi, "--min-dpi", "300"], text=True, capture_output=True)
        rl = subprocess.run([sys.executable, checker, lo, "--min-dpi", "300"], text=True, capture_output=True)
        assert rh.returncode == 0 and json.loads(rh.stdout)["passed"] is True, rh.stdout
        assert rl.returncode == 2 and json.loads(rl.stdout)["passed"] is False, rl.stdout

    print("gemini-research-figure-studio: ALL CHECKS PASSED")


if __name__ == "__main__":
    main()

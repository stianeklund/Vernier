#!/usr/bin/env python3
"""Makes the frequency files in firmware/ from Vernier-Bold.otf, with the options of RemoteRadioDisplay.

    python tools/make_firmware.py

Needs Node.js: the converter lv_font_conv is fetched with npx.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIZES = {"800x480": (62, 114), "1280x720": (101, 187)}

if __name__ == "__main__":
    npx = shutil.which("npx") or sys.exit("npx not found: install Node.js")
    for board, sizes in SIZES.items():
        for size in sizes:
            subprocess.run([npx, "--yes", "lv_font_conv@1.5.3", "--size", str(size), "--bpp", "4", "--font", "Vernier-Bold.otf", "--autohint-off",
                            "--no-kerning", "-r", "0x2E,0x30-0x39", "--format", "lvgl", "--no-compress", "--lv-include", "lvgl.h",
                            "-o", f"firmware/{board}/ui_font_freq_{size}.c"], cwd=ROOT, check=True)

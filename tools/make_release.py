#!/usr/bin/env python3
"""Makes dist/Vernier-VERSION.zip from the finished files, after a check that they belong together.

    uv run --with fonttools tools/make_release.py
"""
import base64
import sys
import zipfile
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ("Vernier-Bold.otf", "VernierText-Bold.otf", "VernierWide-Bold.otf", "VernierKeys-Bold.otf")
OTHERS = ("OFL.txt", "README.md", "ORIGIN.md", "CHANGELOG.md", "specimen.png", "vernier-demo.html",
          "docs/firmware.md", "docs/design.md", "docs/design-tool.png")
DATE = (2026, 12, 26, 12, 0, 0)  # The same files always give the same zip


def checked_version():
    versions = {f"{TTFont(ROOT / name)['head'].fontRevision:.3f}" for name in FONTS}
    if len(versions) != 1:
        sys.exit(f"The fonts have different versions: {versions}")
    version = versions.pop()
    page = (ROOT / "vernier-demo.html").read_text(encoding="utf-8")
    old = [name for name in FONTS if base64.b64encode((ROOT / name).read_bytes()).decode() not in page]
    if old or f"Version {version}" not in page:
        sys.exit("The demo page has other fonts: run tools/make_demo.py")
    for name in ("README.md", "ORIGIN.md", "tools/specimen.html"):
        if version not in (ROOT / name).read_text(encoding="utf-8"):
            sys.exit(f"{name} doesn't name version {version}")
    return version


def make():
    name = f"Vernier-{checked_version()}"
    files = [*FONTS, *OTHERS, *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "firmware").rglob("*.c"))]
    (ROOT / "dist").mkdir(exist_ok=True)
    target = ROOT / "dist" / f"{name}.zip"
    with zipfile.ZipFile(target, "w") as package:
        for file in files:
            entry = zipfile.ZipInfo(f"{name}/{file}", DATE)
            entry.external_attr = 0o644 << 16
            package.writestr(entry, (ROOT / file).read_bytes(), zipfile.ZIP_DEFLATED)
    print(f"{target.relative_to(ROOT).as_posix()}: {len(files)} files, {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    make()

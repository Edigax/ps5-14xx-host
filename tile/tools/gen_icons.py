#!/usr/bin/env python3
"""Generate full-bleed PS5 icon0.png from tile/assets/icon.svg."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

TILE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MASTER = os.path.join(TILE_ROOT, "assets", "icon.svg")
ICON0 = os.path.join(TILE_ROOT, "assets", "icon0.png")
INSTALLER_LOGO = os.path.join(TILE_ROOT, "frontend", "installer", "logo.svg")


def full_bleed_svg(src):
    """Strip rounded-corner cutouts so PS5 icon0.png has opaque corners."""
    return re.sub(r'\s+(?:rx|ry)="[^"]+"', "", src, count=2)


def render_svg(svg_path, size):
    if shutil.which("rsvg-convert"):
        return subprocess.run(
            ["rsvg-convert", "-w", str(size), "-h", str(size), svg_path],
            check=True,
            stdout=subprocess.PIPE,
        ).stdout
    if sys.platform == "darwin" and shutil.which("qlmanage"):
        tmpdir = tempfile.mkdtemp(prefix="ps514tile-icon-")
        tmp_svg = os.path.join(tmpdir, "icon.svg")
        shutil.copyfile(svg_path, tmp_svg)
        subprocess.run(
            ["qlmanage", "-t", "-s", str(size), "-o", tmpdir, tmp_svg],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with open(tmp_svg + ".png", "rb") as f:
            data = f.read()
        shutil.rmtree(tmpdir, ignore_errors=True)
        return data
    sys.exit("Error: no SVG renderer found (need rsvg-convert or macOS qlmanage).")


def main():
    shutil.copyfile(MASTER, INSTALLER_LOGO)
    with open(MASTER, "r", encoding="utf-8") as f:
        src = f.read()
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as tf:
        tf.write(full_bleed_svg(src))
        square_svg = tf.name
    try:
        with open(ICON0, "wb") as f:
            f.write(render_svg(square_svg, 512))
    finally:
        os.remove(square_svg)
    print(f"Generated {ICON0} ({os.path.getsize(ICON0)} bytes)")


if __name__ == "__main__":
    main()

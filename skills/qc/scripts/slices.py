#!/usr/bin/env python3
"""Cut a tall render (a page, a long image) into screen-high slices to look at one by one.

Usage: python3 slices.py <image.png> [--height 1400] [--width 1300] [--out <dir>]
Writes <dir>/<name>_01.png, _02.png, ... top to bottom, each at most --height px tall,
scaled down to at most --width px wide. Prints the paths in order.
"""
import argparse
import os
import sys

from PIL import Image


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("image")
    p.add_argument("--height", type=int, default=1400, help="slice height in source pixels")
    p.add_argument("--width", type=int, default=1300, help="max output width")
    p.add_argument("--out", help="output folder (default: <image folder>/slices)")
    a = p.parse_args()

    im = Image.open(a.image)
    w, h = im.size
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.image)), "slices")
    os.makedirs(out, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.image))[0]
    n = (h + a.height - 1) // a.height
    for i in range(n):
        part = im.crop((0, i * a.height, w, min(h, (i + 1) * a.height)))
        if w > a.width:
            part = part.resize((a.width, round(part.height * a.width / w)))
        path = os.path.join(out, f"{stem}_{i + 1:02d}.png")
        part.save(path)
        print(path)
    print(f"{n} slices of {w}x{h}", file=sys.stderr)


if __name__ == "__main__":
    main()

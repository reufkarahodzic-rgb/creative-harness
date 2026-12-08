#!/usr/bin/env python3
"""Small pictures to look at: a frame of a video at given times, or a picture, scaled down to --width
(540 px by default) and saved as JPEG, so a look costs a few hundred tokens instead of about 1,600.

  python3 peek.py <video> 3.2 7 0:12.5        frames at those times (seconds, or m:ss.s)
  python3 peek.py <picture>                   the picture itself, scaled down
  python3 peek.py <video|picture> --width 360 --out <folder>

Every picture you open stays in your context for the rest of the run, and every later turn pays for it
again (decision 0031). Look at QC's contact sheet first; peek only where a moment needs a closer look.
Open a full-size frame only where text, a logo, hands or the product decide.

Files go to <job>/qc/peek/ when the input sits in a job folder (jobs/<slug>/...), else to a peek/ folder
next to the input. It prints each file's path and its rough token cost.
"""
import argparse
import os
import re
import subprocess
import sys

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def seconds(text):
    m = re.fullmatch(r"(?:(\d+):)?(\d+(?:\.\d+)?)", text.strip())
    if not m:
        raise ValueError("not a time: %r (use seconds, or m:ss.s)" % text)
    return int(m.group(1) or 0) * 60 + float(m.group(2))


def out_dir(path):
    parts = os.path.abspath(path).split(os.sep)
    if "jobs" in parts:
        i = len(parts) - 1 - parts[::-1].index("jobs")
        if i + 1 < len(parts) - 1:
            return os.sep.join(parts[:i + 2] + ["qc", "peek"])
    return os.path.join(os.path.dirname(os.path.abspath(path)), "peek")


def size_of(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    w, h = (int(x) for x in p.stdout.strip().split(",")[:2])
    return w, h


def tokens(w, h):
    return int(w * h / 750)   # Anthropic's rule of thumb for image input


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("path")
    ap.add_argument("times", nargs="*", help="for a video: the moments to grab")
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--out")
    a = ap.parse_args()
    if not os.path.isfile(a.path):
        sys.exit("no such file: %s" % a.path)
    out = a.out or out_dir(a.path)
    os.makedirs(out, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.path))[0]
    picture = os.path.splitext(a.path)[1].lower() in IMAGE_EXT
    if not picture and not a.times:
        sys.exit("give the moments to grab, e.g. 3.2 7 0:12.5 (for the whole video, use QC's contact sheet)")
    jobs = [(None, os.path.join(out, "%s_w%d.jpg" % (stem, a.width)))] if picture else \
           [(seconds(t), os.path.join(out, "%s_%s_w%d.jpg" % (stem, ("%.2f" % seconds(t)).replace(".", "s"), a.width)))
            for t in a.times]
    for at, dest in jobs:
        cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-y"] + (["-ss", "%.3f" % at] if at is not None else []) + \
              ["-i", a.path, "-frames:v", "1", "-vf", "scale='min(%d,iw)':-2" % a.width, "-q:v", "4", dest]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not os.path.isfile(dest):
            print("FAIL %s: %s" % (dest, (r.stderr or "no frame").strip()[:200]))
            continue
        w, h = size_of(dest)
        print("%s  (%dx%d, about %d tokens to look at)" % (dest, w, h, tokens(w, h)))


if __name__ == "__main__":
    main()

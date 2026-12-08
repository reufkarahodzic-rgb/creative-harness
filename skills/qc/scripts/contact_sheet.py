#!/usr/bin/env python3
"""Put images and video takes side by side on one labelled contact sheet.

  python3 ~/.claude/skills/qc/scripts/contact_sheet.py <file> [<file> ...] --out <sheet.jpg> [--frames 3]

Each video gives --frames frames spread over the clip (one row per take); each image gives one
tile. Every tile is labelled with its file name, and video frames with their time. The sheet
stays within 2,400 px on its long edge, so the lead looks at one picture instead of many.
qc.py also uses build() for the sheet of frames after each cut.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
MAX_EDGE = 2400
PAD = 8


def run(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace")


def duration(path):
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path])
    try:
        return float(json.loads(p.stdout)["format"]["duration"])
    except (ValueError, KeyError, TypeError):
        return 0.0


def clock(sec):
    return "%d:%04.1f" % (int(sec // 60), sec % 60)


def video_tiles(path, frames, tmp):
    dur = duration(path)
    tiles = []
    for i in range(frames):
        at = dur * (i + 0.5) / frames if dur > 0 else 0
        dst = os.path.join(tmp, "%s_%02d.jpg" % (os.path.basename(path), i))
        run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-ss", "%.3f" % at, "-i", path,
             "-frames:v", "1", "-vf", "scale=720:-2", dst])
        if os.path.exists(dst):
            tiles.append((dst, "%s  %s" % (os.path.basename(path), clock(at))))
    return tiles


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def build(items, out, cols):
    """items: [(image path, label)]. Writes one sheet, `cols` tiles per row; returns (width, height)."""
    images = [(Image.open(p).convert("RGB"), label) for p, label in items]
    if not images:
        raise ValueError("nothing to put on the sheet")
    cols = max(1, min(cols, len(images)))
    rows = (len(images) + cols - 1) // cols
    ratio = max(im.height / float(im.width) for im, _ in images)
    cell_w = min(640, max(im.width for im, _ in images), (MAX_EDGE - PAD * (cols + 1)) // cols)
    cell_h = int(cell_w * ratio)
    if rows * cell_h + PAD * (rows + 1) > MAX_EDGE:
        scale = (MAX_EDGE - PAD * (rows + 1)) / float(rows * cell_h)
        cell_w, cell_h = max(1, int(cell_w * scale)), max(1, int(cell_h * scale))
    board = Image.new("RGB", (cols * (cell_w + PAD) + PAD, rows * (cell_h + PAD) + PAD), (32, 32, 32))
    draw = ImageDraw.Draw(board)
    face = font(max(12, cell_w // 24))
    for i, (im, label) in enumerate(images):
        im.thumbnail((cell_w, cell_h))
        x = PAD + (i % cols) * (cell_w + PAD) + (cell_w - im.width) // 2
        y = PAD + (i // cols) * (cell_h + PAD) + (cell_h - im.height) // 2
        board.paste(im, (x, y))
        box = draw.textbbox((x + 6, y + 6), label, font=face)
        draw.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill=(0, 0, 0))
        draw.text((x + 6, y + 6), label, fill=(255, 255, 255), font=face)
    board.save(out, quality=88)
    return board.size


def main():
    ap = argparse.ArgumentParser(description="Images and video takes side by side on one labelled sheet.")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", type=int, default=3, help="frames per video (default 3)")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        items, videos = [], 0
        for path in args.files:
            if not os.path.exists(path):
                sys.stderr.write("skipped, not found: %s\n" % path)
            elif os.path.splitext(path)[1].lower() in VIDEO_EXT:
                videos += 1
                items += video_tiles(path, args.frames, tmp)
            else:
                items.append((path, os.path.basename(path)))
        if not items:
            sys.exit("Nothing to put on the sheet.")
        cols = args.frames if videos else min(4, len(items))
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        w, h = build(items, args.out, cols)
    print("sheet: %s (%d files, %d tiles, %dx%d)" % (args.out, len(args.files), len(items), w, h))


if __name__ == "__main__":
    main()

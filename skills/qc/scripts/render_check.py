#!/usr/bin/env python3
"""Render and check in one step: waits for any other render on this Mac, runs your render command, then QC
(the job's qc.json is found for you), and prints only what you need. Optionally, it compares the new version
with the previous one at given moments: one small sheet plus the numbers.

  python3 render_check.py <output> -- <render command>             render, then check
  python3 render_check.py <output>                                 check an output that's already there
  python3 render_check.py out/x_v4_9x16.mp4 --vs prev --at 2,5.5 -- npx hyperframes render ... -o out/x_v4_9x16.mp4

- <output> is the render's file (a video or an image) or the folder it fills (a set of statics).
- The command goes after `--`: as one quoted string it runs in zsh (`-- 'cd project && npx ...'`),
  as several words it runs as they are.
- A file that already exists is never rendered over: it stops and names the next free version (_vN).
  `--replace` allows it, for a render you're told to redo in place.
- QC runs with the first qc.json found from the output's folder up to the project (or --config / --preset);
  for a folder, `--expect` and `--delivery` go through to qc.py. The report lands where the QC gate looks.
- `--vs prev` (the previous _vN beside the output) or `--vs <file or folder>` compares, at `--at` moments for a
  video (default 10 %, 50 %, 90 %): one sheet, the previous row above the new, the changed area boxed in red,
  and for each moment how much of the frame changed and where (px of the full frame). For folders, files are
  paired by name. `--at` alone puts the new render's moments on one sheet.

It prints the render's time and the tail of its output (more when it fails), size, frame rate and length,
QC's count with every FAIL and WARN line, the sheets to look at with their token cost, and the comparison.
Exit 0 when QC passes, 1 on a QC FAIL, 2 when the render failed or wrote nothing, 3 when another render kept
the Mac busy past --wait.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
QC = os.path.join(HERE, "qc.py")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
# What counts as a render on this Mac (the editor's rule: one at a time across sessions). Tests override it.
BUSY = os.environ.get("RENDER_CHECK_BUSY", r"hyperframes render|remotion render|ffmpeg")
CHANGE = 24           # a pixel counts as changed past this difference (0-255), above compression noise
TILE = 540            # comparison tiles are measured at this width
SHEET_W = {"tall": 300, "square": 400, "wide": 480}   # tile widths on a comparison sheet


def say(line=""):
    """Print a line; when the reader stops reading (`| head`), keep working quietly so QC still writes its report."""
    try:
        print(line, flush=True)
    except BrokenPipeError:
        sys.stdout = open(os.devnull, "w")


def short(path):
    rel = os.path.relpath(path)
    return rel if not rel.startswith("..") else path


def tokens(w, h):
    """Rough image cost: the app scales the long edge to 1568 px, then about w*h/750 tokens."""
    s = min(1.0, 1568.0 / max(w, h, 1))
    return int(w * s * h * s / 750)


def sheet_line(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
        return "%s  (%dx%d, about %d tokens)" % (path, w, h, tokens(w, h))
    except Exception:
        return path


# ---------------------------------------------------------------- waiting for other renders

def ancestors():
    pids, pid = {os.getpid()}, os.getpid()
    for _ in range(30):
        p = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True)
        try:
            pid = int(p.stdout.strip())
        except ValueError:
            break
        if pid <= 1 or pid in pids:
            break
        pids.add(pid)
    return pids


def others_rendering(mine):
    p = subprocess.run(["pgrep", "-fl", BUSY], capture_output=True, text=True)
    out = []
    for line in p.stdout.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if pid.isdigit() and int(pid) not in mine and "render_check.py" not in cmd:
            words = cmd.split(" ", 1)
            out.append("%s %s" % (pid, (os.path.basename(words[0]) + " " + (words[1] if len(words) > 1 else ""))[:90]))
    return out


def wait_turn(limit):
    mine, start, shown = ancestors(), time.time(), False
    while True:
        busy = others_rendering(mine)
        if not busy:
            if shown:
                say("waited %.0f s for the other render" % (time.time() - start))
            return True
        if not shown:
            say("another render is running, waiting (up to %d s): %s" % (limit, "; ".join(busy[:2])))
            shown = True
        if time.time() - start > limit:
            return False
        time.sleep(2 if limit < 30 else 10)


# ---------------------------------------------------------------- versions and paths

VERSION = re.compile(r"_v(\d+)(?=[_.]|$)")


def next_version(path):
    folder, name = os.path.split(path)
    stem, ext = os.path.splitext(name)
    m = list(VERSION.finditer(stem))
    if not m:
        return None
    m = m[-1]
    n = int(m.group(1))
    while True:
        n += 1
        cand = os.path.join(folder, stem[:m.start(1)] + str(n) + stem[m.end(1):] + ext)
        if not os.path.exists(cand):
            return cand


def previous_version(path):
    """The highest _vN below this one, same name otherwise, in the same folder (a file or a folder)."""
    folder, name = os.path.split(os.path.abspath(path.rstrip(os.sep)))
    stem, ext = os.path.splitext(name) if os.path.splitext(name)[1].lower() in IMAGE_EXT | VIDEO_EXT else (name, "")
    m = list(VERSION.finditer(stem))
    if not m:
        return None
    m = m[-1]
    for n in range(int(m.group(1)) - 1, 0, -1):
        cand = os.path.join(folder, stem[:m.start(1)] + str(n) + stem[m.end(1):] + ext)
        if os.path.exists(cand):
            return cand
    return None


def find_config(path):
    """The first qc.json from the output's folder upward, stopping above the project (the folder holding jobs/)."""
    d = os.path.abspath(path if os.path.isdir(path) else os.path.dirname(path))
    home = os.path.expanduser("~")
    while True:
        f = os.path.join(d, "qc.json")
        if os.path.isfile(f):
            return f
        if os.path.basename(os.path.dirname(d)) == "jobs":     # d is the job folder: one more step, the project
            proj = os.path.dirname(os.path.dirname(d))
            f = os.path.join(proj, "qc.json")
            return f if os.path.isfile(f) else None
        parent = os.path.dirname(d)
        if parent == d or d == home:
            return None
        d = parent


def qc_out(path):
    """Where qc.py writes the report for a file (its default), so the QC gate finds it."""
    folder, name = os.path.split(os.path.abspath(path))
    stem = os.path.splitext(name)[0]
    if os.path.basename(folder) == "out":
        return os.path.join(os.path.dirname(folder), "qc", stem)
    return os.path.join(folder, "qc", stem)


# ---------------------------------------------------------------- render

def render(cmd):
    if len(cmd) == 1:
        shell = "/bin/zsh" if os.path.exists("/bin/zsh") else "/bin/sh"
        argv = [shell, "-c", cmd[0]]
    else:
        argv = cmd
    t0 = time.time()
    p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    lines = [l.rstrip() for l in re.split(r"[\r\n]+", p.stdout or "") if l.strip()]
    return p.returncode, time.time() - t0, lines


# ---------------------------------------------------------------- probe

def probe_line(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,codec_name,width,height,avg_frame_rate:format=duration",
                        "-of", "json", path], capture_output=True, text=True)
    try:
        d = json.loads(p.stdout)
    except ValueError:
        return "could not read %s" % path, 0.0
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float((d.get("format") or {}).get("duration") or 0)
    if os.path.splitext(path)[1].lower() in IMAGE_EXT:
        return "%sx%s %s" % (v.get("width"), v.get("height"), v.get("codec_name", "")), 0.0
    try:
        num, den = (v.get("avg_frame_rate") or "0/1").split("/")
        fps = float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        fps = 0
    return "%sx%s · %s fps · %.2f s · %s + %s" % (v.get("width"), v.get("height"), ("%.3f" % fps).rstrip("0").rstrip("."),
                                                   dur, v.get("codec_name", "?"), a.get("codec_name") if a else "no audio"), dur


# ---------------------------------------------------------------- QC

def run_qc(path, args):
    cmd = [sys.executable, QC, path]
    cfg = args.config or find_config(path)
    if cfg:
        cmd += ["--config", cfg]
    if args.preset:
        cmd += ["--preset", args.preset]
    if os.path.isdir(path):
        if args.expect:
            cmd += ["--expect", args.expect]
        if args.delivery:
            cmd.append("--delivery")
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = os.path.join(os.path.abspath(path), "qc") if os.path.isdir(path) else qc_out(path)
    rep = os.path.join(out, "report.json")
    if not os.path.isfile(rep) or os.path.getmtime(rep) < t0 - 1:
        say("QC did not run: %s" % (p.stderr or p.stdout).strip()[-400:])
        return 1
    with open(rep, encoding="utf-8") as f:
        r = json.load(f)
    say("QC (%s%s): %d FAIL · %d WARN · %s" % ("preset " + r["preset"] if r.get("preset") else "no preset",
                                               ", " + short(cfg) if cfg else "", r["fails"], r["warns"],
                                               short(os.path.join(out, "report.md"))))
    for row in r["rows"]:
        if row["level"] in ("FAIL", "WARN"):
            say("  %s %s: %s" % (row["level"], row["check"], row["detail"]))
    looks = [f.split(" ")[0] for f in r.get("files", [])]
    sheets = [os.path.join(out, f) for f in looks if f.endswith((".jpg", ".png")) and os.path.isfile(os.path.join(out, f))]
    if sheets:
        say("look at:")
        for s in sheets:
            say("  " + sheet_line(s))
    return 1 if r["fails"] else 0


# ---------------------------------------------------------------- comparing versions

def grab(path, at, dest):
    if at is None:
        return path
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-ss", "%.3f" % at, "-i", path,
                    "-frames:v", "1", dest], capture_output=True)
    return dest if os.path.isfile(dest) else None


def changed(old, new):
    """(share of the frame that changed, its box in the new picture's full-size px) or None for no change."""
    from PIL import Image, ImageChops, ImageFilter
    a, b = Image.open(old).convert("RGB"), Image.open(new).convert("RGB")
    if a.size != b.size:
        return "size %dx%d -> %dx%d" % (a.size + b.size)
    w = min(TILE, b.width)
    h = max(1, round(b.height * w / float(b.width)))
    d = ImageChops.difference(a.resize((w, h)), b.resize((w, h))).convert("L")
    mask = d.point(lambda v: 255 if v > CHANGE else 0).filter(ImageFilter.MedianFilter(3))
    box = mask.getbbox()
    if not box:
        return None
    share = mask.histogram()[255] / float(w * h)
    k = b.width / float(w)
    return share, tuple(int(round(v * k)) for v in box)


def describe(res):
    if res is None:
        return "no visible change"
    if isinstance(res, str):
        return res
    share, (x0, y0, x1, y1) = res
    return "%.1f %% of the frame changed, inside x %d-%d, y %d-%d (%dx%d px)" % (100 * share, x0, x1, y0, y1, x1 - x0, y1 - y0)


def small(path, dest, res=None):
    """A sheet tile: the change boxed in red, scaled to SHEET_W (by shape) so the sheet stays cheap to look at."""
    from PIL import Image, ImageDraw
    im = Image.open(path).convert("RGB")
    if res and not isinstance(res, str):
        ImageDraw.Draw(im).rectangle(res[1], outline=(255, 40, 40), width=max(3, im.width // 150))
    w = SHEET_W["tall" if im.height > im.width * 1.1 else "wide" if im.width > im.height * 1.1 else "square"]
    if im.width > w:
        im = im.resize((w, round(im.height * w / float(im.width))), Image.LANCZOS)
    im.save(dest, quality=88)
    return dest


def build_sheet(items, out, cols):
    sys.path.insert(0, HERE)
    from contact_sheet import build
    os.makedirs(os.path.dirname(out), exist_ok=True)
    build(items, out, cols)
    return out


def seconds(text):
    m = re.fullmatch(r"(?:(\d+):)?(\d+(?:\.\d+)?)", text.strip())
    if not m:
        raise ValueError("not a time: %r (use seconds, or m:ss.s)" % text)
    return int(m.group(1) or 0) * 60 + float(m.group(2))


def compare_files(old, new, times, out):
    """One row of the old at `times` above one row of the new, the change boxed; prints a line per moment."""
    moments = times if times else [None]
    items_old, items_new = [], []
    tmp = tempfile.mkdtemp(prefix="render-check-")
    try:
        for i, t in enumerate(moments):
            label = "" if t is None else " · %.2f s" % t
            a = grab(old, t, os.path.join(tmp, "a%d.png" % i)) if old else None
            b = grab(new, t, os.path.join(tmp, "b%d.png" % i))
            if not b:
                say("  %s: no frame in the new render" % label.strip(" ·"))
                continue
            res = changed(a, b) if a else None
            if old:
                at = (label.strip(" ·") + ": ") if t is not None else ""
                say("  " + at + (describe(res) if a else "no frame in the previous version"))
                if a:
                    items_old.append((small(a, os.path.join(tmp, "o%d.jpg" % i)), os.path.basename(old) + label))
            items_new.append((small(b, os.path.join(tmp, "n%d.jpg" % i), res), os.path.basename(new) + label))
        if items_new:
            build_sheet(items_old + items_new, out, len(items_new))
            say("  sheet: " + sheet_line(out))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def compare_folders(old, new, out, limit=12):
    def files(d):
        return {os.path.relpath(f, d): f for f in glob.glob(os.path.join(d, "**", "*"), recursive=True)
                if os.path.splitext(f)[1].lower() in IMAGE_EXT and os.sep + "qc" + os.sep not in f
                and not any(p.startswith("_") for p in os.path.relpath(f, d).split(os.sep)[:-1])}
    a, b = files(old), files(new)
    same = sorted(set(a) & set(b))
    pairs, quiet = [], 0
    for rel in same:
        res = changed(a[rel], b[rel])
        if res is None:
            quiet += 1
            continue
        say("  %s: %s" % (rel, describe(res)))
        pairs.append((rel, res))
    say("  %d unchanged%s%s" % (quiet, "; only in the new: " + ", ".join(sorted(set(b) - set(a))) if set(b) - set(a) else "",
                               "; only in the old: " + ", ".join(sorted(set(a) - set(b))) if set(a) - set(b) else ""))
    if pairs:
        tmp = tempfile.mkdtemp(prefix="render-check-")
        try:
            items = []
            for i, (rel, res) in enumerate(pairs[:limit]):
                items.append((small(a[rel], os.path.join(tmp, "o%d.jpg" % i)), "old " + rel))
                items.append((small(b[rel], os.path.join(tmp, "n%d.jpg" % i), res), "new " + rel))
            build_sheet(items, out, 2)
            say("  sheet: %s%s" % (sheet_line(out), " (the first %d changed)" % limit if len(pairs) > limit else ""))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[1:]
    cmd = []
    if "--" in argv:
        i = argv.index("--")
        argv, cmd = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(prog="render_check.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("output", help="the file the render writes, or the folder it fills")
    ap.add_argument("--vs", help="compare with: prev (the previous _vN beside it) or a file or folder")
    ap.add_argument("--at", help="moments to compare or show, in seconds or m:ss.s, comma-separated")
    ap.add_argument("--preset", help="QC preset (else qc.json's)")
    ap.add_argument("--config", help="the project's qc.json (else the first found from the output upward)")
    ap.add_argument("--expect", help="folder: files expected per size, as qc.py takes it")
    ap.add_argument("--delivery", action="store_true", help="folder: one size per subfolder, as qc.py takes it")
    ap.add_argument("--replace", action="store_true", help="render over an existing file (only when told to redo it)")
    ap.add_argument("--wait", type=int, default=300, help="seconds to wait for another render to finish (default 300)")
    args = ap.parse_args(argv)
    out = os.path.abspath(os.path.expanduser(args.output))
    try:
        times = [seconds(t) for t in args.at.split(",")] if args.at else []
    except ValueError as e:
        sys.exit(str(e))

    if cmd:
        if os.path.isfile(out) and not args.replace:
            nxt = next_version(out)
            say("%s already exists: a render never goes over an earlier version.%s" % (
                out, " Render to %s instead (or pass --replace when you were told to redo it)." % nxt if nxt else
                " Give the new version its own _vN name (or pass --replace when you were told to redo it)."))
            sys.exit(2)
        if not wait_turn(args.wait):
            say("still busy after %d s; try again when it's done, or raise --wait" % args.wait)
            sys.exit(3)
        start = time.time()
        code, took, lines = render(cmd)
        fresh = os.path.exists(out) and (os.path.isfile(out) and os.path.getmtime(out) >= start - 1 or
                                         os.path.isdir(out) and any(os.path.getmtime(f) >= start - 1 for f in
                                                                    glob.glob(os.path.join(out, "**", "*"), recursive=True)
                                                                    if os.path.isfile(f)))
        tail = lines[-40:] if code or not fresh else lines[-6:]
        say("render: %s in %.0f s%s" % ("exit %d" % code if code else "done", took, ", last lines:" if tail else ""))
        for l in tail:
            say("  | " + l[:200])
        if code or not fresh:
            say("the render %s; nothing checked" % ("failed" if code else "wrote nothing new to %s" % out))
            sys.exit(2)
    elif not os.path.exists(out):
        sys.exit("no such file or folder: %s (give the render command after --)" % out)

    folder = os.path.isdir(out)
    if not folder:
        line, dur = probe_line(out)
        say("%s: %s" % (os.path.basename(out), line))
    else:
        dur = 0.0
    result = run_qc(out, args)

    old = None
    if args.vs:
        old = previous_version(out) if args.vs == "prev" else os.path.abspath(os.path.expanduser(args.vs))
        if not old or not os.path.exists(old):
            say("compare: no %s to compare with" % ("earlier _vN beside it" if args.vs == "prev" else args.vs))
            old = None
    if old or times:
        qdir = os.path.join(out, "qc") if folder else qc_out(out)
        if folder and old:
            say("compare with %s:" % old)
            compare_folders(old, out, os.path.join(qdir, "vs_%s.jpg" % os.path.basename(old.rstrip(os.sep))))
        elif not folder:
            video = os.path.splitext(out)[1].lower() not in IMAGE_EXT
            if video and not times and dur:
                times = [round(dur * f, 2) for f in (0.1, 0.5, 0.9)]
            name = ("vs_%s" % os.path.splitext(os.path.basename(old))[0]) if old else "at"
            if video and times:
                name += "_" + "-".join(("%.2f" % t).rstrip("0").rstrip(".") for t in times)
            say("compare with %s:" % os.path.basename(old) if old else "moments:")
            compare_files(old, out, times if video else [], os.path.join(qdir, name + ".jpg"))
    sys.exit(result)


if __name__ == "__main__":
    main()

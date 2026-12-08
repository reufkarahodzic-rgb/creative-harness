#!/usr/bin/env python3
"""Mechanical QC for a finished video, image or piece of copy.

Measures what a script can: size, codecs, frame rate, length, loudness, black,
frozen and silent stretches, hard cuts, flash cuts, single-frame pops, sparse frames and edit lists; for images also blank or
half-flat pictures and content cut off at the frame edge. Given a folder, checks
every image in it, counts them per size and draws one contact sheet per size.
Given a text file (copy, captions, an ad export), checks it against the project's
copy_rules in qc.json and flags years already past. Given a PDF, checks its page count and
page size against the job's spec, flags blank pages and draws a sheet of its pages.
Draws a contact sheet and a safe-zone sheet to look at. Writes report.md and
report.json, exits 1 on any FAIL.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from math import gcd

FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
# An AI label burned into the picture; the disclosure belongs in the post (decision 0001).
AI_LABEL = re.compile(r"ustvarjeno\s*z\s*(ui|ai)\b|stvoreno\s*(s|uz)\s*(ui|ai)\b|made\s+with\s+ai\b"
                      r"|\bai[-\s]generated|generated\s+(with|by)\s+ai\b", re.I)
OCR_SRC = os.path.join(os.path.dirname(os.path.realpath(__file__)), "ocr.swift")
OCR_BIN = os.path.expanduser("~/.cache/qc-ocr/ocr")
PDF_SRC = os.path.join(os.path.dirname(os.path.realpath(__file__)), "pdf.swift")
PDF_BIN = os.path.expanduser("~/.cache/qc-ocr/pdf")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
TEXT_EXT = {".md", ".txt", ".csv", ".tsv", ".json", ".html", ".htm", ".srt", ".vtt"}
PDF_EXT = {".pdf"}

# Paper sizes in mm, portrait. A spec names one ("A4", or "A4 landscape" to pin the orientation) or gives
# [width, height] in mm; a page within PAGE_SLACK mm of it matches (Chrome prints A4 as 209.9 x 297.0 mm).
PAPER = {"A3": (297, 420), "A4": (210, 297), "A5": (148, 210), "A6": (105, 148),
         "Letter": (215.9, 279.4), "Legal": (215.9, 355.6), "Tabloid": (279.4, 431.8)}
PAGE_SLACK = 1.0
PT_MM = 25.4 / 72      # one PDF point in mm
PAGE_PX = 1240         # width of each page render: A4 at 150 dpi, enough to read body text
SHEET_PAGES = 12       # pages per sheet

# Unsafe margins as fractions of the frame, from the platforms' own specs (researched 2026-11-04).
META_SAFE = {"top": 0.14, "bottom": 0.35, "left": 0.06, "right": 0.06}
SHORTS_SAFE = {"top": 0.10, "bottom": 0.25, "left": 0.0, "right": 0.10}
VERTICAL_SAFE = {"top": 0.14, "bottom": 0.35, "left": 0.06, "right": 0.10}

PRESETS = {
    "meta-reels": {"size": [1080, 1920], "safe": META_SAFE, "duration": {"max": 900},
                   "fixed_fps": True, "no_edit_lists": True,
                   "note": "Meta recommends 1440x2560 and asks for a fixed frame rate and no edit lists."},
    "meta-stories": {"size": [1080, 1920], "safe": META_SAFE, "duration": {"min": 1, "max": 3600},
                     "fixed_fps": True, "no_edit_lists": True, "note": "Same safe zone as Reels."},
    "shorts": {"size": [1080, 1920], "safe": SHORTS_SAFE, "duration": {"max": 60},
               "note": "Shorts ads can run 3 minutes, but only the first 60 s play in the feed."},
    "tiktok": {"size": [1080, 1920], "safe": VERTICAL_SAFE, "duration": {"max": 600},
               "note": "TikTok publishes safe zones only as templates, so this uses the combined vertical box."},
    "vertical-all": {"size": [1080, 1920], "safe": VERTICAL_SAFE, "duration": {"max": 60},
                     "fixed_fps": True, "no_edit_lists": True,
                     "note": "Fits Meta Reels and Stories and YouTube Shorts at once."},
    "feed-4x5": {"size": [1080, 1350]},
    "square": {"size": [1080, 1080]},
    "landscape": {"size": [1920, 1080]},
}

# Global rule (user, 2026-11-10): 1.91:1 animations run at least this long.
MIN_191_S = 10

# House conventions. No platform publishes a loudness target.
HOUSE = {
    "codecs": {"video": ["h264"], "audio": ["aac"]},
    "pix_fmt": ["yuv420p"],
    "sample_rate": 48000,
    "channels": 2,
    "loudness": {"integrated": -14.0, "tolerance": 1.0, "true_peak_max": -1.0},
    "black_min": 0.1,
    "freeze_min": 1.0,
    "silence_min": 0.8,
    "allow_black": [],
    "allow_freeze": [],
    "allow_silence": [],
    "pop_ratio": 3.0,       # a frame changing this many times more than its neighbours is a pop
    "pop_min": 1.0,         # ...and by at least this mean luma step (0-255), so typed letters pass
    "allow_pops": [],
    "flash_frames": 10,     # two hard cuts this close together flash the scene between them
    "allow_flashes": [],
    "min_shot": 1.5,        # a shot between two cuts shorter than this goes by before it reads (0 turns the check off)
    "allow_short": [],
    "line_pause": 0.25,     # spoken words closer than this are one line: a cut between them cuts the line
    "sparse_rows": 30,      # content spanning under this % of the safe area's height is "one small thing on a flat ground"...
    "sparse_min": 0.4,      # ...for at least this long
    "allow_sparse": [],
    "edge_check": True,     # images: warn when content runs into the frame edge (off for full-bleed photos)
    "pdf": {},              # PDFs: the job's spec, {"page_size": "A4" or [w, h] in mm, "pages": 4 or {"min", "max"}}
}


class Report:
    def __init__(self):
        self.rows = []

    def add(self, level, check, detail):
        self.rows.append({"level": level, "check": check, "detail": detail})

    def n(self, level):
        return sum(1 for r in self.rows if r["level"] == level)


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       encoding="utf-8", errors="replace")
    return p.returncode, p.stdout, p.stderr


def gray(path, width=270):
    """The image scaled to `width`, as rows of 0-255 grey values (None if ffmpeg can't read it)."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-i", path, "-vf",
                        "scale=%d:-2,format=gray" % width, "-frames:v", "1", "-f", "rawvideo", "pipe:1"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    data = p.stdout
    if p.returncode or not data:
        return None
    h = len(data) // width
    return [data[r * width:(r + 1) * width] for r in range(h)]


def spread(values):
    values = list(values)
    m = sum(values) / float(len(values))
    return m, (sum((v - m) ** 2 for v in values) / len(values)) ** 0.5


def merge(base, extra):
    out = dict(base)
    for k, v in extra.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def rate(text):
    try:
        a, b = (text or "0/0").split("/")
        return float(a) / float(b) if float(b) else 0.0
    except ValueError:
        return 0.0


def t(sec):
    return "%d:%05.2f" % (int(sec // 60), sec % 60)


def ratio_label(w, h):
    g = gcd(w, h) or 1
    return "%d:%d" % (w // g, h // g)


def match(start, end, ranges):
    """The allow range that holds start..end (0.05 s slack), as (a, b, reason), or None. A range is [a, b] or
    [a, b, "reason"]: the project's qc.json gives each meant moment its reason, and the report prints it."""
    for r in ranges:
        a, b = float(r[0]), float(r[1])
        if start >= a - 0.05 and end <= b + 0.05:
            return a, b, (str(r[2]).strip() if len(r) > 2 and r[2] else "")
    return None


def spoken_lines(path, pause):
    """Spoken lines on the render's timeline as [start, end]: from transcribe.py's words.json ([{"w", "s", "e"}]) or a
    caption list ([{"start", "end"}], or under "captions", "segments" or "words"); items under `pause` apart are one line."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("captions") or data.get("segments") or data.get("words") or []
    lines = []
    for st, en in sorted((float(x.get("s", x.get("start"))), float(x.get("e", x.get("end")))) for x in data
                         if isinstance(x, dict) and x.get("s", x.get("start")) is not None
                         and x.get("e", x.get("end")) is not None):
        if lines and st - lines[-1][1] < pause:
            lines[-1][1] = max(lines[-1][1], en)
        else:
            lines.append([st, en])
    return lines


def why(m):
    """' allowed: <reason>' for a matched allow range, or a note that its range gives none"""
    return " allowed: " + m[2] if m[2] else " allowed (its range %s–%s gives no reason: add it as a third item)" % (t(m[0]), t(m[1]))


def probe(path):
    code, out, err = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if code != 0:
        sys.exit("ffprobe could not read %s: %s" % (path, err.strip()))
    return json.loads(out)


def display_size(v):
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = rot or int(float((v.get("tags") or {}).get("rotate", 0)))
    return (h, w) if abs(rot) % 180 == 90 else (w, h)


def check_size(rep, w, h, s):
    want = s.get("size")
    if not want:
        rep.add("INFO", "size", "%dx%d (no target size set)" % (w, h))
        return
    ww, wh = want
    if s.get("exact_size"):
        ok = (w, h) == (ww, wh)
        rep.add("PASS" if ok else "FAIL", "size", "%dx%d%s" % (w, h, "" if ok else ", expected exactly %dx%d" % (ww, wh)))
    elif abs(w / float(h) - ww / float(wh)) > 0.01:
        rep.add("FAIL", "size", "%dx%d is %s, expected %s" % (w, h, ratio_label(w, h), ratio_label(ww, wh)))
    elif w < ww or h < wh:
        rep.add("FAIL", "size", "%dx%d is below %dx%d" % (w, h, ww, wh))
    else:
        rep.add("PASS", "size", "%dx%d (%s)" % (w, h, ratio_label(ww, wh)))


def boxes(safe):
    shade = "color=red@0.35:t=fill"
    top, bottom = safe.get("top", 0), safe.get("bottom", 0)
    left, right = safe.get("left", 0), safe.get("right", 0)
    out = []
    if top:
        out.append("drawbox=x=0:y=0:w=iw:h=ih*%s:%s" % (top, shade))
    if bottom:
        out.append("drawbox=x=0:y=ih*%s:w=iw:h=ih*%s:%s" % (1 - bottom, bottom, shade))
    if left:
        out.append("drawbox=x=0:y=0:w=iw*%s:h=ih:%s" % (left, shade))
    if right:
        out.append("drawbox=x=iw*%s:y=0:w=iw*%s:h=ih:%s" % (1 - right, right, shade))
    out.append("drawbox=x=iw*%s:y=ih*%s:w=iw*%s:h=ih*%s:color=yellow@0.9:t=6"
               % (left, top, 1 - left - right, 1 - top - bottom))
    return out


def sheet(path, dur, out_file, safe=None):
    """16 frames at k * dur / 16, each read by seeking and labelled with its own time.
    (An fps filter labels its output time, about half a step before the frame it shows.)"""
    n, inputs, parts = 16, [], []
    for k in range(n):
        at = k * max(dur, 0.1) / n
        inputs += ["-ss", "%.3f" % at, "-i", path]
        chain = ["trim=end_frame=1", "setpts=PTS-STARTPTS"] + (boxes(safe) if safe else []) + ["scale=270:-2"]
        if os.path.exists(FONT):
            m, sec = divmod(at, 60)
            chain.append("drawtext=fontfile=%s:text='00\\:%02d\\:%06.3f':x=6:y=6:fontsize=16:"
                         "fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=3" % (FONT, m, sec))
        parts.append("[%d:v]%s[f%d]" % (k, ",".join(chain), k))
    graph = ";".join(parts) + ";" + "".join("[f%d]" % k for k in range(n)) \
        + "concat=n=%d:v=1:a=0,tile=4x4:padding=4:margin=4" % n
    code, _, err = run(["ffmpeg", "-hide_banner", "-v", "error", "-y"] + inputs
                       + ["-filter_complex", graph, "-frames:v", "1", out_file])
    return code == 0


def spans(err, start_key, end_key, dur):
    starts = [float(x) for x in re.findall(start_key + r":\s*(-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(end_key + r":\s*(-?[\d.]+)", err)]
    return [(max(st, 0.0), ends[i] if i < len(ends) else dur) for i, st in enumerate(starts)]


def edit_lists(path):
    """Entries (media time, rate) of each MP4 edit list, read from ffprobe's trace."""
    _, _, trace = run(["ffprobe", "-v", "trace", "-i", path])
    lists, current = [], None
    for line in trace.splitlines():
        if "type:'elst'" in line:
            current = []
            lists.append(current)
        elif current is not None:
            m = re.search(r"duration=\d+ time=(-?\d+) rate=([\d.]+)", line)
            if m:
                current.append((int(m.group(1)), float(m.group(2))))
            elif "type:'" in line:
                current = None
    return lists


def analyse(path, has_audio, s):
    graph = ("[0:v:0]blackdetect=d=%s:pix_th=0.10,freezedetect=n=-50dB:d=%s,scdet=threshold=10,vfrdet[v]"
             % (s["black_min"], s["freeze_min"]))
    maps = ["-map", "[v]"]
    if has_audio:
        graph += (";[0:a:0]silencedetect=n=-50dB:d=%s,ebur128=peak=true:framelog=quiet[a]" % s["silence_min"])
        maps += ["-map", "[a]"]
    _, _, err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", graph] + maps + ["-f", "null", "-"])
    return err


def pops(path, cuts, fps, s):
    """Times of single-frame pops: a frame whose change from the previous frame is at least
    pop_ratio times the mean change of the three frames either side, at least pop_min,
    and not on a detected cut."""
    _, out_, _ = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an", "-vf",
                      "scale=320:-2,format=gray,tblend=all_mode=difference,signalstats,"
                      "metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"])
    times = [float(x) for x in re.findall(r"pts_time:([\d.]+)", out_)]
    diffs = [float(x) for x in re.findall(r"lavfi\.signalstats\.YAVG=([\d.]+(?:e[-+]?\d+)?)", out_)]
    found, kept, near = [], [], 1.5 / (fps or 30)
    for i, (tm, d) in enumerate(zip(times, diffs)):
        around = diffs[max(0, i - 3):i] + diffs[i + 1:i + 4]
        if not around or d < s["pop_min"]:
            continue
        if d >= s["pop_ratio"] * max(sum(around) / len(around), 0.3) and not any(abs(tm - c) <= near for c in cuts):
            m = match(tm, tm, s["allow_pops"])
            (kept if m else found).append((tm, d / max(sum(around) / len(around), 0.3)) + ((m,) if m else ()))
    return found, kept


def sparse(path, s):
    """Stretches where the content in the safe area (or the frame minus 6 % margins) spans under sparse_rows % of
    its height for sparse_min s or more: one small thing on a flat ground (from brand-a-example-explainer, 2026-11-13,
    where such a gap at 24.0-24.8 s went through four versions judged only by eye). The ground is the area's most
    common colour; a row counts as content when over 2 % of it differs from the ground by more than 60 of 255."""
    W, H, FPS = 108, 192, 10
    box = s.get("safe") or {"top": 0.06, "bottom": 0.06, "left": 0.06, "right": 0.06}
    p = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-i", path, "-an", "-vf",
                        "fps=%d,scale=%d:%d:flags=area" % (FPS, W, H), "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    data, size = p.stdout, W * H * 3
    y0, y1 = int(H * box.get("top", 0)), int(H * (1 - box.get("bottom", 0)))
    x0, x1 = int(W * box.get("left", 0)), int(W * (1 - box.get("right", 0)))
    cols = x1 - x0
    flags = []
    for i in range(len(data) // size):
        f = data[i * size:(i + 1) * size]
        rows = [f[(y * W + x0) * 3:(y * W + x1) * 3] for y in range(y0, y1)]
        bins = Counter()
        for r in rows:
            bins.update(zip(*(iter(b >> 4 for b in r),) * 3))
        mode = bins.most_common(1)[0][0]
        sums, n = [0, 0, 0], 0
        for r in rows:
            for k in range(0, len(r), 3):
                if (r[k] >> 4, r[k + 1] >> 4, r[k + 2] >> 4) == mode:
                    sums[0] += r[k]; sums[1] += r[k + 1]; sums[2] += r[k + 2]; n += 1
        g = [v / n for v in sums]
        inked = sum(1 for r in rows if sum(1 for k in range(0, len(r), 3)
                                           if max(abs(r[k] - g[0]), abs(r[k + 1] - g[1]), abs(r[k + 2] - g[2])) > 60)
                    > 0.02 * cols)
        flags.append(100.0 * inked / max(len(rows), 1) < s["sparse_rows"])
    found, kept, start = [], [], None
    for i, flag in enumerate(flags + [False]):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            st, en = start / float(FPS), i / float(FPS)
            if en - st >= s["sparse_min"] - 1e-6:
                m = match(st, en, s["allow_sparse"])
                if m: kept.append((st, en, m))
                else: found.append((st, en))
            start = None
    return found, kept


def qc_video(path, info, s, rep, out, notes, files):
    streams = info.get("streams", [])
    v = next((x for x in streams if x.get("codec_type") == "video"), None)
    a = next((x for x in streams if x.get("codec_type") == "audio"), None)
    dur = float(info.get("format", {}).get("duration") or 0)
    if not v:
        rep.add("FAIL", "video", "no video stream")
        return
    w, h = display_size(v)
    check_size(rep, w, h, s)

    d = s.get("duration") or {}
    lo, hi = d.get("min"), d.get("max")
    if h and abs(w / h - 1.91) < 0.02 and dur < MIN_191_S - 0.05:
        # Global rule (user, 2026-11-10): every 1.91:1 animation runs at least 10 s, whatever the preset says.
        rep.add("FAIL", "length", "%.2f s: a 1.91:1 video must run at least %d s (global rule)" % (dur, MIN_191_S))
    elif lo is not None and dur < lo - 0.05:
        rep.add("FAIL", "length", "%.2f s is shorter than %s s" % (dur, lo))
    elif hi is not None and dur > hi + 0.05:
        rep.add("FAIL", "length", "%.2f s is longer than %s s" % (dur, hi))
    else:
        rep.add("PASS", "length", "%.2f s" % dur)

    codec, pix = v.get("codec_name"), v.get("pix_fmt")
    rep.add("PASS" if codec in s["codecs"]["video"] else "FAIL", "video codec",
            "%s (expected %s)" % (codec, "/".join(s["codecs"]["video"])))
    rep.add("PASS" if pix in s["pix_fmt"] else "FAIL", "pixel format", "%s (expected %s)" % (pix, "/".join(s["pix_fmt"])))
    fps = rate(v.get("r_frame_rate"))
    if s.get("fps"):
        ok = abs(fps - float(s["fps"])) < 0.01
        rep.add("PASS" if ok else "FAIL", "frame rate", "%.3f fps (expected %s)" % (fps, s["fps"]))
    else:
        rep.add("INFO", "frame rate", "%.3f fps" % fps)

    if not a:
        rep.add("WARN", "audio", "no audio track")
    else:
        rep.add("PASS" if a.get("codec_name") in s["codecs"]["audio"] else "FAIL", "audio codec",
                "%s (expected %s)" % (a.get("codec_name"), "/".join(s["codecs"]["audio"])))
        sr, ch = int(a.get("sample_rate") or 0), int(a.get("channels") or 0)
        rep.add("PASS" if sr == s["sample_rate"] else "WARN", "sample rate", "%d Hz (house %d)" % (sr, s["sample_rate"]))
        rep.add("PASS" if ch == s["channels"] else "WARN", "channels", "%d (house %d)" % (ch, s["channels"]))
        br = int(a.get("bit_rate") or 0)
        if br and br < 128000:
            rep.add("WARN", "audio bitrate", "%d kbps; Meta asks for 128 kbps or more" % (br // 1000))

    err = analyse(path, bool(a), s)

    vfr = re.search(r"VFR:([\d.]+) \((\d+)/(\d+)\)", err)
    if vfr and float(vfr.group(1)) > 0:
        rep.add("FAIL" if s.get("fixed_fps") else "WARN", "fixed frame rate",
                "variable frame rate in %s of %s frames" % (vfr.group(2), int(vfr.group(2)) + int(vfr.group(3))))
    elif vfr:
        rep.add("PASS", "fixed frame rate", "constant")

    for st, en in spans(err, "black_start", "black_end", dur):
        m = match(st, en, s["allow_black"])
        rep.add("INFO" if m else "WARN", "black", "%s–%s (%.1f s)%s" % (t(st), t(en), en - st, why(m) if m else ""))
    for st, en in spans(err, "freeze_start", "freeze_end", dur):
        m = match(st, en, s["allow_freeze"])
        rep.add("INFO" if m else "WARN", "frozen picture",
                "%s–%s (%.1f s)%s" % (t(st), t(en), en - st, why(m) if m else "; fine for an end card, then add it to allow_freeze with its reason"))

    if a:
        silences = spans(err, "silence_start", "silence_end", dur)
        for st, en in silences:
            m = match(st, en, s["allow_silence"])
            rep.add("INFO" if m else "WARN", "silence", "%s–%s (%.1f s)%s" % (t(st), t(en), en - st, why(m) if m else ""))
        if dur and sum(en - st for st, en in silences) > 0.95 * dur:
            rep.add("WARN", "silence", "almost no sound in the whole piece")
        tail = err[err.rfind("Summary:"):] if "Summary:" in err else ""
        i_m = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", tail)
        p_m = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
        loud = s["loudness"]
        if i_m:
            lufs = float(i_m.group(1))
            off = abs(lufs - loud["integrated"])
            level = "PASS" if off <= loud["tolerance"] else ("WARN" if off <= 2 * loud["tolerance"] else "FAIL")
            rep.add(level, "loudness", "%.1f LUFS (house target %.0f ±%.0f)" % (lufs, loud["integrated"], loud["tolerance"]))
            notes.append("The loudness target is a house convention; no platform publishes one.")
        else:
            rep.add("WARN", "loudness", "could not measure")
        if p_m:
            peak = float(p_m.group(1))
            level = "PASS" if peak <= loud["true_peak_max"] else ("WARN" if peak <= 0 else "FAIL")
            rep.add(level, "true peak", "%.1f dBTP (house max %.1f)" % (peak, loud["true_peak_max"]))

    cuts = [float(x) for _, x in re.findall(r"lavfi\.scd\.score:\s*([\d.]+),\s*lavfi\.scd\.time:\s*([\d.]+)", err)]
    rep.add("INFO", "hard cuts", "%d: %s" % (len(cuts), ", ".join(t(c) for c in cuts[:30]) or "none")
            + ("" if not cuts else " (dissolves aren't detected)"))
    joins = sorted(float(j) for j in s.get("joins") or [] if 0 < float(j) < dur)
    near = 1.5 / (fps or 30)
    missed = [j for j in joins if not any(abs(j - c) <= near for c in cuts)]
    if joins:
        rep.add("INFO", "joins", "%d from the cut list; scene detection caught %d%s. A frame either side of each join is on "
                "cuts/ and the cuts sheet" % (len(joins), len(joins) - len(missed),
                                              "; missed: " + ", ".join(t(j) for j in missed) if missed else ""))
    cuts = sorted(cuts + missed)
    close = [(c1, c2, match(c1, c2, s["allow_flashes"])) for c1, c2 in zip(cuts, cuts[1:]) if (c2 - c1) * (fps or 30) <= s["flash_frames"]]
    flashes = [(c1, c2) for c1, c2, m in close if not m]
    for c1, c2, m in close:
        if m: rep.add("INFO", "flash cuts", "%s–%s%s" % (t(c1), t(c2), why(m)))
    if flashes:
        rep.add("WARN", "flash cuts", "%d: %s; two hard cuts within %d frames show the scene between them for a flash. "
                "Step those frames: nothing from an old scene may flash back. Add a meant one (a flood, a push) to allow_flashes"
                % (len(flashes), ", ".join("%s–%s (%d frame%s)" % (t(c1), t(c2), n, "" if n == 1 else "s")
                                           for c1, c2, n in ((c1, c2, round((c2 - c1) * (fps or 30))) for c1, c2 in flashes[:12])), s["flash_frames"]))
    elif len(cuts) > 1:
        rep.add("PASS", "flash cuts", "no two hard cuts within %d frames" % s["flash_frames"])
    if s["min_shot"]:
        short = [(c1, c2, match(c1, c2, s["allow_short"])) for c1, c2 in zip(cuts, cuts[1:])
                 if (c2 - c1) * (fps or 30) > s["flash_frames"] and c2 - c1 < s["min_shot"]]
        for c1, c2, m in short:
            if m: rep.add("INFO", "short shots", "%s–%s (%.1f s)%s" % (t(c1), t(c2), c2 - c1, why(m)))
        short = [(c1, c2) for c1, c2, m in short if not m]
        if short:
            rep.add("WARN", "short shots", "%d: %s; a shot between two cuts under %.1f s goes by before it reads. Hold it "
                    "longer, or add a meant one (a hook montage) to allow_short with its reason" % (len(short), ", ".join(
                        "%s–%s (%.1f s)" % (t(c1), t(c2), c2 - c1) for c1, c2 in short[:12]), s["min_shot"]))
        elif len(cuts) > 1:
            rep.add("PASS", "short shots", "every shot between two cuts holds %.1f s or more" % s["min_shot"])
    if s.get("captions"):
        lines = spoken_lines(s["captions"], s["line_pause"])
        inside = [c for c in cuts if any(st + near < c < en - near for st, en in lines)]
        if not lines:
            rep.add("WARN", "cuts inside a spoken line", "no word or caption times read from %s: it takes transcribe.py's "
                    "words.json ([{\"w\", \"s\", \"e\"}]) or a caption list ([{\"start\", \"end\"}])"
                    % os.path.basename(s["captions"]))
        elif inside:
            rep.add("WARN", "cuts inside a spoken line", "%d: %s; each cuts the speaker off mid-line. Move the cut to a "
                    "pause between lines" % (len(inside), ", ".join(t(c) for c in inside[:12])))
        else:
            rep.add("PASS", "cuts inside a spoken line", "none of %d cuts falls inside one of %d spoken lines"
                    % (len(cuts), len(lines)))
    popped, kept = pops(path, cuts, fps, s)
    for tm, r, m in kept:
        rep.add("INFO", "single-frame pops", "%s (%.0f×)%s" % (t(tm), r, why(m)))
    if popped:
        rep.add("WARN", "single-frame pops", "%d: %s; snapshot each and give it a move or a fade of 0.3 s or more, "
                "or add it to allow_pops with its reason if it is meant" % (len(popped), ", ".join(
                    "%s (%.0f×)" % (t(tm), r) for tm, r in popped[:12])))
    else:
        rep.add("PASS", "single-frame pops", "none off the cuts")
    thin, kept = sparse(path, s)
    for st, en, m in kept:
        rep.add("INFO", "sparse frames", "%s–%s (%.1f s)%s" % (t(st), t(en), en - st, why(m)))
    if thin:
        rep.add("WARN", "sparse frames", "%d: %s; the safe area holds one small thing on a flat ground (content spans "
                "under %d %% of its height). Look at each: fill it with the hero, or add a meant one to allow_sparse with its reason"
                % (len(thin), ", ".join("%s–%s (%.1f s)" % (t(st), t(en), en - st) for st, en in thin[:12]), s["sparse_rows"]))
    else:
        rep.add("PASS", "sparse frames", "content spans %d %% or more of the safe area's height%s"
                % (s["sparse_rows"], " outside its allowed stretches" if kept else " throughout"))

    lists = edit_lists(path)
    remux = "ffmpeg -i in.mp4 -c copy -use_editlist 0 out.mp4"
    if any(len(e) > 1 or any(tm < 0 or rt != 1.0 for tm, rt in e) for e in lists):
        rep.add("FAIL" if s.get("no_edit_lists") else "WARN", "edit list",
                "edit list with cuts, gaps or speed changes inside the container; re-render, or remux with: " + remux)
    elif lists:
        rep.add("INFO", "edit list", "only the standard start offset ffmpeg writes. Meta's spec asks for no edit lists; "
                "if Meta rejects the file, remux with: " + remux)
    elif s.get("no_edit_lists"):
        rep.add("PASS", "edit list", "none")

    if sheet(path, dur, os.path.join(out, "sheet.jpg")):
        files.append("sheet.jpg")
    with tempfile.TemporaryDirectory() as tmp:
        ai_label(rep, video_frames(path, dur, tmp))
    if s.get("safe") and sheet(path, dur, os.path.join(out, "sheet_safe.jpg"), s["safe"]):
        files.append("sheet_safe.jpg (unsafe areas in red)")
    if cuts or joins:
        os.makedirs(os.path.join(out, "cuts"), exist_ok=True)
        made = []

        def grab(at, name, label):
            run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-ss", "%.3f" % min(max(at, 0), max(dur - 0.05, 0)),
                 "-i", path, "-frames:v", "1", "-vf", "scale=540:-2", os.path.join(out, "cuts", name)])
            if os.path.exists(os.path.join(out, "cuts", name)):
                made.append((os.path.join(out, "cuts", name), label))

        for i, j in enumerate(joins[:12], 1):   # pairs first, so each pair shares a row of the 4-wide sheet
            stem = "join_%02d_%s" % (i, ("%.2f" % j).replace(".", "s"))
            grab(j - near, stem + "_a_before.jpg", "join %d  %s  before" % (i, t(j)))
            grab(j + 0.5 / (fps or 30), stem + "_b_after.jpg", "join %d  %s  after" % (i, t(j)))
        shown = [c for c in cuts if not any(abs(c - j) <= near for j in joins)][:12]
        for i, c in enumerate(shown, 1):
            grab(c + 0.3, "cut_%02d_%s.jpg" % (i, ("%.2f" % c).replace(".", "s")), "cut %d  %s" % (i, t(c)))
        files.append("cuts/ (%s)" % "; ".join(x for x in (
            "a frame either side of each of the first %d joins" % min(len(joins), 12) if joins else "",
            "a frame just after each of the first %d other detected cuts" % len(shown) if shown else "") if x))
        try:
            sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
            from contact_sheet import build
            build(made, os.path.join(out, "cuts_sheet.jpg"), cols=4)
            files.append("cuts_sheet.jpg (the same frames on one sheet)")
        except Exception as e:  # Pillow missing or no frames: the single frames are still there
            rep.add("INFO", "cuts sheet", "not drawn: %s" % e)


def check_pixels(rep, path, s):
    """Blank pictures, a plain white or black outer third (a background that didn't load), content cut off at the frame edge."""
    rows = gray(path)
    if not rows:
        rep.add("WARN", "pixels", "could not decode the image to check its content")
        return
    h, w = len(rows), len(rows[0])
    _, sd = spread(v for r in rows for v in r)
    if sd < 3:
        rep.add("FAIL", "blank", "the whole image is one flat colour")
        return
    thirds = {"left": [v for r in rows for v in r[:w // 3]], "right": [v for r in rows for v in r[w - w // 3:]],
              "top": [v for r in rows[:h // 3] for v in r], "bottom": [v for r in rows[h - h // 3:] for v in r]}
    for name, vals in thirds.items():
        m, sd = spread(vals)
        if sd < 1.5 and (m > 250 or m < 5):
            rep.add("WARN", "flat area", "the %s third is plain %s; check that the background or photo loaded"
                    % (name, "white" if m > 250 else "black"))
    if not s.get("edge_check", True):
        return
    edges = {"top": rows[0], "bottom": rows[-1], "left": bytes(r[0] for r in rows), "right": bytes(r[-1] for r in rows)}
    for name, line in edges.items():
        # compare each edge pixel with the edge's own surroundings, so gradients and glows don't count
        half = max(8, len(line) // 8)
        local = [sorted(line[max(0, i - half):i + half + 1])[(min(len(line), i + half + 1) - max(0, i - half)) // 2]
                 for i in range(len(line))]
        run_len, best, at = 0, 0, 0
        for i, v in enumerate(line):
            run_len = run_len + 1 if abs(v - local[i]) > 40 else 0
            if run_len > best:
                best, at = run_len, i - run_len + 1
        if best > 0.04 * len(line):
            rep.add("WARN", "edge", "something runs into the %s edge at %d–%d %% of it; fine for a full-bleed photo "
                    "(then set edge_check false), otherwise it is cut off" % (name, 100 * at // len(line), 100 * (at + best) // len(line)))


def ocr_tool():
    """The compiled text reader, built once from ocr.swift; None without swiftc."""
    return swift_tool(OCR_SRC, OCR_BIN)


def swift_tool(src, binary):
    """A helper compiled once from its .swift source, again when the source is newer; None without swiftc."""
    if os.path.exists(binary) and os.path.getmtime(binary) >= os.path.getmtime(src):
        return binary
    if not shutil.which("swiftc"):
        return None
    os.makedirs(os.path.dirname(binary), exist_ok=True)
    code, _, _ = run(["swiftc", "-O", "-o", binary, src])
    return binary if code == 0 else None


def ai_label(rep, frames):
    """FAIL when text such as „Ustvarjeno z UI“ is read on the picture. frames: [(label, image path)]."""
    tool = ocr_tool()
    if not tool:
        rep.add("INFO", "AI label", "not checked: swiftc (Xcode command line tools) is missing")
        return
    hits = []
    for label, img in frames:
        _, text, _ = run([tool, img])
        m = AI_LABEL.search(" ".join(line.split("\t")[0] for line in text.splitlines()))
        if m:
            hits.append("%s: '%s'" % (label, m.group(0)))
    if hits:
        rep.add("FAIL", "AI label", "%s on the picture (decision 0001: disclose in the post, never on the picture)"
                % "; ".join(hits[:6]))
    else:
        rep.add("PASS", "AI label", "no AI label read on the picture")


def video_frames(path, dur, folder, n=16):
    """n full-size frames at k * dur / n, the sheet's times: the sheet's 270-pixel frames are too small to read."""
    frames = []
    for k in range(n):
        at = k * max(dur, 0.1) / n
        f = os.path.join(folder, "f%02d.png" % k)
        run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-ss", "%.3f" % at, "-i", path, "-frames:v", "1", f])
        if os.path.exists(f):
            frames.append((t(at), f))
    return frames


def qc_image(path, info, s, rep, out, files):
    v = next((x for x in info.get("streams", []) if x.get("codec_type") == "video"), None)
    if not v:
        rep.add("FAIL", "image", "could not read the image")
        return
    w, h = display_size(v)
    check_size(rep, w, h, s)
    rep.add("INFO", "file", "%s, %.0f KB" % (v.get("codec_name"), os.path.getsize(path) / 1024.0))
    check_pixels(rep, path, s)
    ai_label(rep, [("image", path)])
    if s.get("safe"):
        safe_file = os.path.join(out, "safe.jpg")
        code, _, _ = run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", path,
                          "-vf", ",".join(boxes(s["safe"])), "-frames:v", "1", safe_file])
        if code == 0:
            files.append("safe.jpg (unsafe areas in red)")


def qc_copy(path, s, rep):
    """Copy against the project's copy_rules (qc.json), plus years already past.

    A rule: {"id", "pattern" (regex), "level" (FAIL or WARN), "why", "fix", optional "applies_if" (regex the
    whole text must match, e.g. the brand name)}. "copy_allow" lists exact phrases to let through, such as a
    customer's verbatim quote."""
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if os.path.splitext(path)[1].lower() in (".html", ".htm"):
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", "\n", text)
    lines = text.splitlines()
    allow = s.get("copy_allow", [])
    rules = s.get("copy_rules", [])
    if not rules:
        rep.add("INFO", "copy", "no copy_rules in the project's qc.json, so only the year check ran")
    for r in rules:
        if r.get("applies_if") and not re.search(r["applies_if"], text):
            continue
        hits = []
        for n, line in enumerate(lines, 1):
            for m in re.finditer(r["pattern"], line):
                if any(a in line and a.find(m.group(0)) >= 0 for a in allow):
                    continue
                a, b = max(0, m.start() - 40), min(len(line), m.end() + 40)
                hits.append('line %d: "…%s…"' % (n, line[a:b].strip()))
        for h in hits[:12]:
            rep.add(r.get("level", "WARN"), "copy: " + r["id"], "%s · %s · write: %s" % (h, r["why"], r.get("fix", "–")))
        if len(hits) > 12:
            rep.add(r.get("level", "WARN"), "copy: " + r["id"], "and %d more like these" % (len(hits) - 12))
        if not hits:
            rep.add("PASS", "copy: " + r["id"], "not found")
    year = datetime.date.today().year
    for n, line in enumerate(lines, 1):
        for m in re.finditer(r"\b(20[2-9]\d)\b", line):
            if int(m.group(1)) < year and re.search(r"(?i)\b(smo v|leta|leto|letos|year|in)\s+" + m.group(1), line):
                rep.add("WARN", "copy: year", 'line %d: "%s" · %s has passed; out-of-date copy?' % (n, line.strip()[:100], m.group(1)))
    return len(text)


def page_spec(spec):
    """The spec's page size as (width mm, height mm, label, orientation pinned), or None when unset."""
    if not spec:
        return None
    if isinstance(spec, (list, tuple)) and len(spec) == 2:
        w, h = float(spec[0]), float(spec[1])
        return w, h, "%g×%g mm" % (w, h), True
    m = re.match(r"^\s*([A-Za-z]+\d*)\s*(portrait|landscape)?\s*$", str(spec), re.I)
    name = next((k for k in PAPER if m and k.lower() == m.group(1).lower()), None)
    if not name:
        raise ValueError("unknown page size %r: name one of %s, or give [width, height] in mm"
                         % (spec, ", ".join(PAPER)))
    w, h = PAPER[name]
    turn = (m.group(2) or "").lower()
    if turn == "landscape":
        w, h = h, w
    return w, h, "%s%s" % (name, " " + turn if turn else ""), bool(turn)


def paper_name(w, h):
    """'A4 portrait' for a page within PAGE_SLACK mm of a known paper size, else ''."""
    for name, (pw, ph) in PAPER.items():
        for a, b, turn in ((pw, ph, "portrait"), (ph, pw, "landscape")):
            if abs(w - a) <= PAGE_SLACK and abs(h - b) <= PAGE_SLACK:
                return "%s %s" % (name, turn)
    return ""


def pages_wanted(want):
    """The spec's page count as text: 4, 2–6, at least 2, at most 6."""
    if not isinstance(want, dict):
        return str(int(want))
    lo, hi = want.get("min"), want.get("max")
    if lo is not None and hi is not None:
        return str(lo) if lo == hi else "%s–%s" % (lo, hi)
    return "at least %s" % lo if lo is not None else "at most %s" % hi


def page_list(nums):
    """[1, 2, 3, 5] as 'pages 1–3, 5'."""
    runs, start = [], None
    for i, n in enumerate(nums):
        if start is None:
            start = n
        if i + 1 == len(nums) or nums[i + 1] != n + 1:
            runs.append("%d" % n if n == start else "%d–%d" % (start, n))
            start = None
    return ("page " if len(nums) == 1 else "pages ") + ", ".join(runs)


def qc_pdf(path, s, rep, out, files):
    """Page count and page size against the job's spec (qc.json "pdf": {"page_size", "pages"}, or --page-size and
    --pages), blank pages, and every page rendered into pages/ with labelled sheets to look at. Returns the page count."""
    tool = swift_tool(PDF_SRC, PDF_BIN)
    if not tool:
        rep.add("WARN", "PDF", "not checked: swiftc (Xcode command line tools) is missing, so the pages can't be read")
        return 0
    folder = os.path.join(out, "pages")
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):          # a shorter new version must not leave an old version's pages behind
        if re.match(r"page_\d+\.png$", old):
            os.remove(os.path.join(folder, old))
    for old in os.listdir(out):
        if re.match(r"pages_sheet.*\.jpg$", old):
            os.remove(os.path.join(out, old))
    code, text, _ = run([tool, path, folder, str(PAGE_PX)])
    try:
        data = json.loads(text) if code == 0 else None
    except ValueError:
        data = None
    if not data:
        rep.add("FAIL", "PDF", "could not open the file as a PDF")
        return 0
    if data.get("locked"):
        rep.add("FAIL", "PDF", "the PDF is password-protected, so its pages can't be read")
        return 0
    sizes = [(p["w"] * PT_MM, p["h"] * PT_MM) for p in data["pages"]]
    n = len(sizes)
    spec = s.get("pdf") or {}

    want = spec.get("pages")
    if want is not None:
        lo, hi = (want.get("min"), want.get("max")) if isinstance(want, dict) else (int(want), int(want))
        ok = (lo is None or n >= lo) and (hi is None or n <= hi)
        rep.add("PASS" if ok else "FAIL", "page count", "%d (expected %s)" % (n, pages_wanted(want)))
    else:
        rep.add("INFO" if n else "FAIL", "page count", "%d%s" % (n, "" if n else ": the PDF has no pages"))

    groups = {}
    for i, (w, h) in enumerate(sizes, 1):
        groups.setdefault((round(w), round(h)), []).append(i)
    target = page_spec(spec.get("page_size"))

    def describe(w, h):
        name = paper_name(w, h)
        return "%s%.0f×%.0f mm" % (name + ", " if name else "", w, h)

    if not target:
        detail = "; ".join("%s: %s" % (page_list(nums), describe(*sizes[nums[0] - 1])) for nums in groups.values())
        rep.add("WARN" if len(groups) > 1 else "INFO", "page size",
                detail + (" (no page size set)" if len(groups) == 1 else "; the pages differ in size"))
    else:
        tw, th, label, pinned = target
        fits = lambda w, h: (abs(w - tw) <= PAGE_SLACK and abs(h - th) <= PAGE_SLACK) or \
            (not pinned and abs(w - th) <= PAGE_SLACK and abs(h - tw) <= PAGE_SLACK)
        off = [nums for nums in groups.values() if not fits(*sizes[nums[0] - 1])]
        if off:
            rep.add("FAIL", "page size", "; ".join("%s: %s" % (page_list(nums), describe(*sizes[nums[0] - 1])) for nums in off)
                    + "; expected %s (%.0f×%.0f mm)" % (label, tw, th))
        else:
            rep.add("PASS", "page size", "%s: %s" % ("all %d pages" % n if n > 1 else "1 page", describe(*sizes[0])))

    renders = [(os.path.join(folder, "page_%02d.png" % i), "page %d" % i) for i in range(1, n + 1)]
    renders = [(p, label) for p, label in renders if os.path.exists(p)]
    blank = []
    for p, label in renders:
        rows = gray(p)
        if rows and spread(v for r in rows for v in r)[1] < 3:
            blank.append(int(label.split()[1]))
    if blank:
        rep.add("WARN", "blank pages", "%s: nothing printed on %s; often a print overflow (content a few pixels past "
                "the page before), otherwise drop %s" % (page_list(blank), "it" if len(blank) == 1 else "them",
                                                         "it" if len(blank) == 1 else "them"))
    elif renders:
        rep.add("PASS", "blank pages", "none")
    if len(renders) < n:
        rep.add("WARN", "page renders", "only %d of %d pages rendered" % (len(renders), n))
    if renders:
        files.append("pages/ (each page, %d px wide: open one where text, logos or prices decide)" % PAGE_PX)
    try:
        sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
        from contact_sheet import build
        for k in range(0, len(renders), SHEET_PAGES):
            part = renders[k:k + SHEET_PAGES]
            name = "pages_sheet.jpg" if len(renders) <= SHEET_PAGES else "pages_sheet_%d-%d.jpg" % (k + 1, k + len(part))
            wide = sizes[k][0] > sizes[k][1]
            build(part, os.path.join(out, name), cols=3 if wide else 4)
            files.append("%s (%s on one labelled sheet)" % (name, page_list(list(range(k + 1, k + len(part) + 1)))))
    except Exception as e:  # Pillow missing: the single pages are still there
        rep.add("INFO", "pages sheet", "not drawn: %s" % e)
    return n


def default_out(path):
    folder, name = os.path.split(os.path.abspath(path))
    stem = os.path.splitext(name)[0]
    if os.path.basename(folder) == "out":
        return os.path.join(os.path.dirname(folder), "qc", stem)
    return os.path.join(folder, "qc", stem)


def write(rep, out, meta):
    order = {"FAIL": 0, "WARN": 1, "PASS": 2, "INFO": 3}
    rows = sorted(rep.rows, key=lambda r: order[r["level"]])
    md = ["# QC: %s" % meta["file"], "", meta["line"], "",
          "**%d FAIL · %d WARN**" % (rep.n("FAIL"), rep.n("WARN")), "",
          "| Result | Check | Detail |", "|---|---|---|"]
    md += ["| %s | %s | %s |" % (r["level"], r["check"], r["detail"].replace("|", "/")) for r in rows]
    if meta["notes"]:
        md += ["", "Notes:"] + ["- " + n for n in meta["notes"]]
    if meta["files"]:
        md += ["", "Look at:"] + ["- " + f for f in meta["files"]]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(out, "report.json"), "w", encoding="utf-8") as f:
        json.dump(dict(meta, rows=rows, fails=rep.n("FAIL"), warns=rep.n("WARN")), f, ensure_ascii=False, indent=1)


def qc_folder(folder, s, expect, out, delivery=False):
    """Every image in `folder` (recursively): pixel checks, an AI-label read, counts per size, one contact sheet
    per size. With `delivery`, a folder that holds more than one size fails: a delivery has one subfolder per format."""
    # folders named qc, or starting with "_" (parked old versions such as _izloceno), are not part of the delivery
    skip = lambda d: any(part == "qc" or part.startswith("_") for part in os.path.relpath(d, folder).split(os.sep))
    files = sorted(os.path.join(d, f) for d, _, fs in os.walk(folder) for f in fs
                   if os.path.splitext(f)[1].lower() in IMAGE_EXT and not skip(d))
    rep, groups = Report(), {}
    for f in files:
        info = probe(f)
        v = next((x for x in info.get("streams", []) if x.get("codec_type") == "video"), None)
        if not v:
            rep.add("FAIL", "image", "%s: could not read" % os.path.relpath(f, folder))
            continue
        size = "%dx%d" % display_size(v)
        groups.setdefault(size, []).append(f)
        one = Report()
        check_pixels(one, f, s)
        for r in one.rows:
            rep.add(r["level"], r["check"], "%s: %s" % (os.path.relpath(f, folder), r["detail"]))
    ai_label(rep, [(os.path.relpath(f, folder), f) for fs in groups.values() for f in fs])
    for size, fs in sorted(groups.items()):
        rep.add("INFO", "count", "%s: %d files" % (size, len(fs)))
    if delivery:
        by_dir = {}
        for size, fs in groups.items():
            for f in fs:
                by_dir.setdefault(os.path.relpath(os.path.dirname(f), folder), set()).add(size)
        mixed = {d: sizes for d, sizes in by_dir.items() if len(sizes) > 1}
        for d, sizes in sorted(mixed.items()):
            rep.add("FAIL", "layout", "%s holds %d sizes (%s): a delivery has one subfolder per format (9x16/, 4x5/, "
                    "1x1/, 1.91x1/; banners WEB/ and MOBILE/)" % ("the top folder" if d == "." else d + "/", len(sizes),
                                                                  ", ".join(sorted(sizes))))
        if not mixed:
            rep.add("PASS", "layout", "one size per folder")
    for size, n in (expect or {}).items():
        got = len(groups.get(size, []))
        rep.add("PASS" if got == n else "FAIL", "count", "%s: %d files (expected %d)" % (size, got, n))
    sheets = []
    try:
        from PIL import Image
        for size, fs in sorted(groups.items()):
            w, h = map(int, size.split("x"))
            tw = 360 if w <= h else 480
            th = round(tw * h / float(w))
            cols = 5 if w <= h else 4
            rows = (len(fs) + cols - 1) // cols
            board = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + 8) + 8), "white")
            for i, f in enumerate(fs):
                board.paste(Image.open(f).convert("RGB").resize((tw, th)), (8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 8)))
            name = "sheet_%s.jpg" % size
            board.save(os.path.join(out, name), quality=85)
            sheets.append("%s (%d files, in name order)" % (name, len(fs)))
    except ImportError:
        rep.add("INFO", "sheets", "Pillow is not installed, so no contact sheets")
    return rep, sheets


def main():
    ap = argparse.ArgumentParser(description="Mechanical QC for a finished video, image, PDF or piece of copy.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--preset", choices=sorted(PRESETS))
    ap.add_argument("--config", help="the project's qc.json; its values override the preset")
    ap.add_argument("--page-size", help="PDF: the job's page size, a paper name (A4, Letter, \"A4 landscape\") "
                                        "or WIDTHxHEIGHT in mm; overrides qc.json's pdf.page_size")
    ap.add_argument("--pages", help="PDF: the job's page count, N or MIN-MAX; overrides qc.json's pdf.pages")
    ap.add_argument("--out", help="output folder (default: the job's qc/<file name>/)")
    ap.add_argument("--joins", help="video: our own cut points from the cut list, in seconds, e.g. 3.5,8.3,9.93; "
                                    "overrides qc.json's joins")
    ap.add_argument("--captions", help="video: the on-camera speaker's words.json (creative-review's transcribe.py) or "
                                       "caption list, on the render's timeline; a cut inside a spoken line is a WARN. "
                                       "Overrides qc.json's captions")
    ap.add_argument("--list-presets", action="store_true")
    ap.add_argument("--expect", help="folder mode: files expected per size, e.g. 1080x1920=10,1080x1350=10")
    ap.add_argument("--delivery", action="store_true", help="folder mode: fail a folder that holds more than one size")
    args = ap.parse_args()

    if args.list_presets:
        for name in sorted(PRESETS):
            p = PRESETS[name]
            print("%-13s %s%s%s" % (name, "x".join(map(str, p["size"])),
                                    "  safe %s" % p["safe"] if p.get("safe") else "",
                                    "  max %s s" % p["duration"]["max"] if p.get("duration", {}).get("max") else ""))
        return
    if not args.file:
        ap.error("give a video, image, PDF or text file, or a folder of images")
    if not os.path.exists(args.file):
        sys.exit("no such file or folder: %s" % args.file)

    cfg = {}
    if args.config:
        with open(args.config, encoding="utf-8") as f:
            cfg = json.load(f)
    preset = args.preset or cfg.get("preset")
    if preset and preset not in PRESETS:
        sys.exit("unknown preset %s; run --list-presets" % preset)
    s = merge(merge(HOUSE, PRESETS.get(preset, {})), {k: v for k, v in cfg.items() if k != "preset"})
    if s.get("captions") and args.config and not os.path.isabs(s["captions"]):
        s["captions"] = os.path.join(os.path.dirname(os.path.abspath(args.config)), s["captions"])
    if args.captions:
        s["captions"] = os.path.abspath(args.captions)
    if s.get("captions") and not os.path.isfile(s["captions"]):
        sys.exit("no such captions file: %s" % s["captions"])
    if args.joins:
        try:
            s["joins"] = [float(x) for x in args.joins.split(",") if x.strip()]
        except ValueError:
            sys.exit("--joins takes seconds separated by commas, e.g. 3.5,8.3,9.93")

    if os.path.isdir(args.file):
        out = args.out or os.path.join(os.path.abspath(args.file), "qc")
        os.makedirs(out, exist_ok=True)
        expect = dict((k, int(v)) for k, v in (x.split("=") for x in args.expect.split(","))) if args.expect else None
        rep, files = qc_folder(args.file, s, expect, out, delivery=args.delivery)
        meta = {"file": os.path.basename(os.path.abspath(args.file)) + "/", "path": os.path.abspath(args.file), "preset": preset,
                "line": "Folder of images · checked %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                "notes": [], "files": files}
        write(rep, out, meta)
        print("%d FAIL · %d WARN · report: %s" % (rep.n("FAIL"), rep.n("WARN"), os.path.join(out, "report.md")))
        sys.exit(1 if rep.n("FAIL") else 0)

    out = args.out or default_out(args.file)
    os.makedirs(out, exist_ok=True)
    if os.path.splitext(args.file)[1].lower() in TEXT_EXT:
        rep = Report()
        chars = qc_copy(args.file, s, rep)
        meta = {"file": os.path.basename(args.file), "path": os.path.abspath(args.file), "preset": None,
                "line": "Copy check, %d characters · checked %s" % (chars, datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
                "notes": [], "files": []}
        write(rep, out, meta)
        print("%d FAIL · %d WARN · report: %s" % (rep.n("FAIL"), rep.n("WARN"), os.path.join(out, "report.md")))
        sys.exit(1 if rep.n("FAIL") else 0)
    if os.path.splitext(args.file)[1].lower() in PDF_EXT:
        spec = dict(s.get("pdf") or {})
        if args.page_size:
            m = re.match(r"^\s*([\d.]+)\s*[x×]\s*([\d.]+)\s*(mm)?\s*$", args.page_size)
            spec["page_size"] = [float(m.group(1)), float(m.group(2))] if m else args.page_size
        if args.pages:
            m = re.match(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*$", args.pages)
            if not m:
                sys.exit("--pages takes N or MIN-MAX, e.g. 4 or 2-6")
            spec["pages"] = {"min": int(m.group(1)), "max": int(m.group(2))} if m.group(2) else int(m.group(1))
        try:
            target = page_spec(spec.get("page_size"))
        except ValueError as e:
            sys.exit(str(e))
        rep, files = Report(), []
        n = qc_pdf(args.file, dict(s, pdf=spec), rep, out, files)
        shown = ["page size " + target[2]] if target else []
        if spec.get("pages") is not None:
            shown.append("pages " + pages_wanted(spec["pages"]))
        meta = {"file": os.path.basename(args.file), "path": os.path.abspath(args.file), "preset": None,
                "line": "PDF, %d page%s · spec: %s · checked %s" % (n, "" if n == 1 else "s", ", ".join(shown) or "none",
                                                                    datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
                "notes": [], "files": files}
        write(rep, out, meta)
        print("%d FAIL · %d WARN · report: %s" % (rep.n("FAIL"), rep.n("WARN"), os.path.join(out, "report.md")))
        sys.exit(1 if rep.n("FAIL") else 0)
    info = probe(args.file)
    rep, notes, files = Report(), [], []
    if s.get("note"):
        notes.append(s["note"])
    is_image = os.path.splitext(args.file)[1].lower() in IMAGE_EXT
    if is_image:
        qc_image(args.file, info, s, rep, out, files)
    else:
        qc_video(args.file, info, s, rep, out, notes, files)

    meta = {"file": os.path.basename(args.file), "path": os.path.abspath(args.file), "preset": preset,
            "line": "Preset: %s · checked %s" % (preset or "none", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
            "notes": sorted(set(notes)), "files": files}
    write(rep, out, meta)
    print("%d FAIL · %d WARN · report: %s" % (rep.n("FAIL"), rep.n("WARN"), os.path.join(out, "report.md")))
    sys.exit(1 if rep.n("FAIL") else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Checks qc.py's two cut checks (garden G9, 2026-12-07) on a made-up clip, red 2 s, blue 1 s, green 3 s:
- short shots: the 1 s blue shot between two cuts is a WARN under min_shot (1.5 s), and an INFO with its reason when
  qc.json's allow_short holds it;
- cuts inside a spoken line: with --captions, a cut that lands between two words of one line is a WARN; a cut in a
  pause between lines passes, and qc.json's captions path is read from the qc.json's folder; a captions file with
  no times QC can read is a WARN.

  python3 tests/test_qc_cuts.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

QC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "qc", "scripts", "qc.py")
failures = []


def check(name, got, want):
    ok = got == want
    print("%s %s -> %r" % ("ok  " if ok else "FAIL", name, got))
    if not ok:
        failures.append(name)


def rows(clip, out, *extra):
    p = subprocess.run([sys.executable, QC, clip, "--out", out, *extra], capture_output=True, text=True)
    path = os.path.join(out, "report.json")
    if not os.path.isfile(path):
        print(p.stdout + p.stderr)
        return {}
    return {(r["check"], r["level"]): r["detail"] for r in json.load(open(path))["rows"]}


def main():
    if not shutil.which("ffmpeg"):
        print("SKIP: needs ffmpeg")
        return
    tmp = tempfile.mkdtemp(prefix="qc-cuts-")
    clip = os.path.join(tmp, "clip.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum((["-f", "lavfi", "-i", "color=c=%s:s=320x240:r=30:d=%s" % (c, d)]
                   for c, d in (("red", 2), ("blue", 1), ("green", 3))), [])
                   + ["-filter_complex", "concat=n=3:v=1:a=0", "-pix_fmt", "yuv420p", clip], check=True)

    def words(name, spans):
        path = os.path.join(tmp, name)
        json.dump([{"w": "w%d" % i, "s": s, "e": e, "p": 0.9} for i, (s, e) in enumerate(spans)], open(path, "w"))
        return path

    # a line runs 1.5–2.7 s, across the cut at 2 s
    r = rows(clip, os.path.join(tmp, "qc-a"), "--captions", words("mid.json", [(1.5, 1.9), (1.95, 2.3), (2.35, 2.7)]))
    check("the 1 s shot between two cuts is a short shot", r.get(("short shots", "WARN"), "")[:2], "1:")
    check("the cut at 2 s cuts the line", r.get(("cuts inside a spoken line", "WARN"), "")[:10], "1: 0:02.00")

    # the cuts fall in pauses; qc.json holds the blue shot as meant and names the words beside it
    words("pause.json", [(0.5, 1.6), (2.3, 2.8), (3.4, 4.0)])
    cfg = os.path.join(tmp, "qc.json")
    json.dump({"captions": "pause.json", "allow_short": [[1.9, 3.1, "the hook's blue flash"]]}, open(cfg, "w"))
    r = rows(clip, os.path.join(tmp, "qc-b"), "--config", cfg)
    check("a cut in a pause passes", ("cuts inside a spoken line", "PASS") in r, True)
    check("an allowed short shot is an INFO with its reason",
          r.get(("short shots", "INFO"), "").endswith("allowed: the hook's blue flash"), True)
    check("and no short-shot WARN", ("short shots", "WARN") in r, False)

    # a captions file in a shape QC can't read is a WARN, never a pass
    odd = os.path.join(tmp, "odd.json")
    json.dump([{"text": "hello", "start_time": 1.5, "end_time": 2.7}], open(odd, "w"))
    r = rows(clip, os.path.join(tmp, "qc-d"), "--captions", odd)
    check("an unreadable captions file warns", r.get(("cuts inside a spoken line", "WARN"), "")[:16], "no word or capti")
    check("and does not pass", ("cuts inside a spoken line", "PASS") in r, False)

    # without captions the line check stays out
    r = rows(clip, os.path.join(tmp, "qc-c"))
    check("no captions, no line check", any(k[0] == "cuts inside a spoken line" for k in r), False)

    shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed: %s" % (len(failures), "; ".join(failures)) if failures else "\nall passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

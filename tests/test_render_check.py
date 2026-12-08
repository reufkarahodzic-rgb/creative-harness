#!/usr/bin/env python3
"""Checks skills/qc/scripts/render_check.py (the editor's render and QC in one command) on a made-up job:
- a render command runs, then QC with the job's qc.json, and the report lands where the QC gate looks;
- an existing version is never rendered over: it stops and names the next _vN;
- --vs prev --at compares with the previous version: the changed box in px of the full frame, and one sheet;
- a statics folder is checked as a folder (--expect goes through) and compared file by file;
- a failed render exits 2 with its last lines, and nothing is checked;
- it waits while another render runs, but never for its own command, and gives up after --wait.

  python3 tests/test_render_check.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

RC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "qc", "scripts", "render_check.py")
MARK = "rc-test-busy-%d" % os.getpid()   # what counts as "another render" in this test; nothing else matches it


def run(job, *args, busy=None):
    env = dict(os.environ, RENDER_CHECK_BUSY=busy or MARK + "-never")
    p = subprocess.run([sys.executable, RC] + list(args), cwd=job, capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def ffmpeg_cmd(dest, box=None):
    vf = ["drawbox=x=100:y=200:w=300:h=400:color=white:t=fill"] if box else []
    return ("ffmpeg -v error -y -f lavfi -i color=c=0x203040:s=1080x1920:r=30:d=3 -f lavfi -i sine=f=440:d=3 "
            "-shortest %s-c:v libx264 -pix_fmt yuv420p -c:a aac %s" % ("-vf %s " % vf[0] if vf else "", dest))


def main():
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("SKIP: Pillow is not installed")
        return
    if not shutil.which("ffmpeg") or not shutil.which("pgrep"):
        print("SKIP: needs ffmpeg and pgrep")
        return
    tmp = tempfile.mkdtemp(prefix="render-check-")
    job = os.path.join(tmp, "project", "jobs", "demo")
    os.makedirs(os.path.join(job, "out"))
    with open(os.path.join(job, "qc.json"), "w") as f:
        json.dump({"preset": "meta-reels"}, f)
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    # 1. Render, then QC with the job's qc.json; the report is where qc.py (and the QC gate) put it.
    code, out = run(job, "out/demo_v1_9x16.mp4", "--", ffmpeg_cmd("out/demo_v1_9x16.mp4"))
    rep = os.path.join(job, "qc", "demo_v1_9x16", "report.json")
    data = json.load(open(rep)) if os.path.isfile(rep) else {}
    check("render then QC", code in (0, 1) and "1080x1920 · 30 fps · 3.00 s" in out and data.get("preset") == "meta-reels",
          out)
    check("QC's count and sheets printed", "FAIL · " in out and "sheet_safe.jpg" in out and "tokens" in out, out)
    check("exit code follows QC", code == (1 if data.get("fails") else 0), "exit %d, %s fails" % (code, data.get("fails")))

    # 2. Never over an existing version.
    before = os.path.getmtime(os.path.join(job, "out", "demo_v1_9x16.mp4"))
    code, out = run(job, "out/demo_v1_9x16.mp4", "--", ffmpeg_cmd("out/demo_v1_9x16.mp4"))
    check("an existing version is kept", code == 2 and "demo_v2_9x16.mp4" in out and
          os.path.getmtime(os.path.join(job, "out", "demo_v1_9x16.mp4")) == before, out)

    # 3. Compare with the previous version at two moments: the white box at x 100-400, y 200-600.
    code, out = run(job, "out/demo_v2_9x16.mp4", "--vs", "prev", "--at", "1,2.5", "--",
                    ffmpeg_cmd("out/demo_v2_9x16.mp4", box=True))
    sheet = os.path.join(job, "qc", "demo_v2_9x16", "vs_demo_v1_9x16_1-2.5.jpg")
    line = next((l for l in out.splitlines() if l.strip().startswith("1.00 s:")), "")
    nums = [int(x) for x in line.replace("-", " ").replace(",", " ").split() if x.isdigit()]
    near = lambda got, want: abs(got - want) <= 6
    check("compare names the changed box", len(nums) >= 4 and near(nums[0], 100) and near(nums[1], 400)
          and near(nums[2], 200) and near(nums[3], 600), out)
    check("compare draws one sheet", os.path.isfile(sheet) and "about" in out, out)

    # 4. A folder of statics: folder QC with --expect, then file-by-file against the previous folder.
    for d, mark in (("statics_v1", False), ("statics_v2", True)):
        for fmt, size in (("9x16", (1080, 1920)), ("1x1", (1080, 1080))):
            os.makedirs(os.path.join(job, "out", d, fmt), exist_ok=True)
            im = Image.new("RGB", size, (30, 60, 90))
            ImageDraw.Draw(im).ellipse((300, 300, 700, 700), fill=(240, 200, 40))   # not blank, for QC
            if mark and fmt == "1x1":
                ImageDraw.Draw(im).rectangle((100, 800, 500, 1000), fill=(255, 255, 255))
            im.save(os.path.join(job, "out", d, fmt, "ad.png"))
    code, out = run(job, "out/statics_v2", "--vs", "prev", "--expect", "1080x1920=1,1080x1080=1", "--delivery")
    check("folder QC with --expect", "0 FAIL" in out and os.path.isfile(os.path.join(job, "out", "statics_v2", "qc",
                                                                                     "report.json")), out)
    check("folder compare names only the changed file", "1x1/ad.png: " in out and "9x16/ad.png: " not in out
          and "1 unchanged" in out, out)

    # 5. A failed render: exit 2, its last lines, no QC.
    code, out = run(job, "out/demo_v3_9x16.mp4", "--", "echo the engine broke; exit 4")
    check("failed render stops", code == 2 and "the engine broke" in out and "QC (" not in out, out)

    # 6. Waiting: for another render, not for its own command, and not forever.
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(4)", MARK])
    time.sleep(0.5)
    t0 = time.time()
    code, out = run(job, "out/demo_v4_9x16.mp4", "--wait", "20", "--",
                    "echo %s is in my own command; cp out/demo_v1_9x16.mp4 out/demo_v4_9x16.mp4" % MARK, busy=MARK)
    other.wait()
    check("waits for another render", "waiting" in out and time.time() - t0 >= 3 and code in (0, 1), out)
    t0 = time.time()
    code, out = run(job, "out/demo_v5_9x16.mp4", "--wait", "20", "--",
                    "echo %s; cp out/demo_v1_9x16.mp4 out/demo_v5_9x16.mp4" % MARK, busy=MARK)
    check("never waits for itself", "waiting" not in out and code in (0, 1), out)
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", MARK])
    time.sleep(0.5)
    code, out = run(job, "out/demo_v6_9x16.mp4", "--wait", "2", "--", "cp out/demo_v1_9x16.mp4 out/demo_v6_9x16.mp4",
                    busy=MARK)
    other.kill()
    check("gives up after --wait", code == 3 and not os.path.exists(os.path.join(job, "out", "demo_v6_9x16.mp4")), out)

    shutil.rmtree(tmp, ignore_errors=True)
    failed = [c for c in checks if not c[1]]
    for name, _, detail in failed:
        print("FAIL %s\n%s" % (name, detail[-800:]))
    print("%d/%d render-check checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

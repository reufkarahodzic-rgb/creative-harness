#!/usr/bin/env python3
"""Checks the gardener's "did it work" step: skills/garden/scripts/applied.py and `garden.py applied` on made-up
records. The strict render classifiers on real-shaped commands (a render, a draft, frame grabs, a dry run, QC by hand,
its report, a probe of out/ or of a reference, waits), the render measure on an editor's record (a worker of another
kind left out), and each applied item's measure and verdict: a gate's false blocks, a friction note, a script's uses,
a module's failed imports, an item with no target (not measurable), a skipped item and one applied before the records
reach (both left out).

  python3 tests/test_garden_applied.py
"""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skills", "garden", "scripts")
home = tempfile.mkdtemp(prefix="garden-applied-")
repo = os.path.join(home, "creative-harness")
os.makedirs(os.path.join(repo, "skills", "grill-me"))
with open(os.path.join(repo, "skills", "grill-me", "SKILL.md"), "w") as f:
    f.write("---\nname: grill-me\ndescription: x\n---\n")
with open(os.path.join(repo, "check.py"), "w") as f:
    f.write('print("check: 0 fail, 0 warn · CLAUDE.md 2480 characters · 1 skills · listing ~900 chars")\n')
os.environ.update(HARNESS_HOME=home, HARNESS_REPO=repo)
sys.path.insert(0, SCRIPTS)
import applied as A  # noqa: E402  (reads HARNESS_HOME when imported)

NOW = time.time()
DAY = 86400.0


def iso(t):
    return datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def local(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t))


checks = []

# ---------------------------------------------------------------- the classifiers, command by command
QC = "python3 ~/.claude/skills/qc/scripts/qc.py out/a_v2.mp4 --preset meta-reels"
RC = "python3 ~/.claude/skills/editor/scripts/render_check.py"
CASES = [
    ("npx hyperframes render --fps 24 --output renders/a_v2.mp4 2>&1 | tail -5", ("render", "hyperframes render", False)),
    ("npx hyperframes render --output /private/tmp/x/a.mp4", ("draft", "hyperframes render", False)),
    ("cd job; npx hyperframes render --help 2>&1 | head -60", ("other", "hyperframes render", False)),
    ("cd job && npx remotion render src/index.ts Main out/v1.mp4", ("render", "remotion render", False)),
    ("npx remotion still src/index.ts Main out/s.png", ("frames", "remotion", False)),
    ("python3 tools/montage.py work/plan.json > /tmp/log.txt 2>&1; echo done", ("render", "montage.py", False)),
    ("python3 tools/montage.py work/plan.json && " + QC, ("render", "montage.py", True)),
    ("python3 tools/montage.py --check work/plan.json", ("other", "montage.py", False)),
    ("python3 tools/montage.py work/plan.json --frames 1,2,3", ("frames", "montage.py", False)),
    ("S=/private/tmp/scratch; python3 tools/render.py $S/mid", ("draft", "render.py", False)),
    ("ffmpeg -y -ss 3 -i out/a.mp4 -frames:v 1 /tmp/f.png", ("frames", "ffmpeg", False)),
    ("ffmpeg -y -i a.mov -c:v libx264 out/b.mp4 2>&1 | tail -3", ("render", "ffmpeg", False)),
    ('O=out/c.mp4; ffmpeg -i a.mov "$O"', ("render", "ffmpeg", False)),
    ("python3 - <<'EOF'\nimport subprocess\nsubprocess.run(['ffmpeg', '-i', 'a.mov', 'out/x.mp4'])\nEOF",
     ("other", "inline python3", False)),
    (RC + " out/a_v3.mp4 -- python3 tools/montage.py work/plan.json", ("render", "render_check.py", True)),
    (RC + " out/a_v3.mp4", ("qc", "render_check.py", False)),
    (QC, ("qc", "qc.py", False)),
    ("python3 ~/.claude/skills/qc/scripts/qc.py --list-presets", ("qc-source", "qc.py", False)),
    ("cat qc/a_v2/report.md", ("report", "cat", False)),
    ("grep -E '^\\| (WARN|FAIL)' qc/a_v2/report.md | head -20", ("report", "grep", False)),
    ("ffprobe -v error -show_entries format=duration out/a_v2.mp4", ("probe", "ffprobe", False)),
    ("ffprobe -v error refs/ref.mp4", ("other", "ffprobe", False)),
    ("sleep 60; ls -la renders/", ("wait", "sleep", False)),
    ("pgrep -f hyperframes; ls out/", ("listing", "ls", False)),
    ("ls out/ && python3 tools/fix_audio.py", ("other", "fix_audio.py", False)),
]
for cmd, want in CASES:
    got = A.classify_bash(cmd)
    checks.append(("%r is %s" % (cmd.split("\n")[0][:70], want[0]), got == want, got))
for name, inp, want in [("Read", {"file_path": "/x/skills/qc/scripts/qc.py"}, "qc-source"),
                        ("Read", {"file_path": "/x/job/qc/a/report.md"}, "report"),
                        ("Read", {"file_path": "/x/job/work/plan.json"}, "other"),
                        ("TaskOutput", {}, "wait"), ("Edit", {}, "edit")]:
    got = A.classify_call(name, inp)
    checks.append(("%s of %s is %s" % (name, inp.get("file_path", "-"), want), got[0] == want, got))

# ---------------------------------------------------------------- the render measure on an editor's record
proj = os.path.join(home, ".claude", "projects", "-Users-x-Desktop-Job")
sub = os.path.join(proj, "s1", "subagents")
os.makedirs(sub)
n = [0]


def turn(t, name, inp, mid=None):
    n[0] += 1
    return {"type": "assistant", "timestamp": iso(t), "message": {"id": mid or "m%d" % n[0], "role": "assistant",
            "content": [{"type": "tool_use", "id": "t%d" % n[0], "name": name, "input": inp}]}}


def bash(t, cmd, mid=None):
    return turn(t, "Bash", {"command": cmd}, mid)


CUT = NOW - 5 * DAY
B = NOW - 9 * DAY
MONTAGE = "python3 tools/montage.py work/plan.json"
editor = [
    bash(B, MONTAGE),                                         # before: a render, then four foldable turns
    bash(B + 60, QC, "same"), bash(B + 60, QC, "same"),       # one message written twice counts once
    turn(B + 120, "Read", {"file_path": "/x/job/qc/a_v2/report.md"}),
    bash(B + 180, "sleep 30"),
    turn(B + 240, "Edit", {"file_path": "/x/job/work/plan.json"}),
    bash(B + 300, MONTAGE),
    bash(B + 360, "ffprobe -v error out/a_v2.mp4"),
    bash(B + 420, "ls out/ && python3 tools/fix_audio.py"),   # other work: not foldable
    bash(CUT + 60, RC + " out/a_v3.mp4 -- " + MONTAGE),      # since: one through render_check, one not
    turn(CUT + 120, "Read", {"file_path": "/x/job/qc/a_v3/report.md"}),
    bash(CUT + 180, MONTAGE),
    turn(CUT + 240, "TaskOutput", {"task_id": "b1"}),
    bash(CUT + 300, "npx hyperframes render --output /private/tmp/x/d.mp4"),  # a draft ends the cycle
    bash(CUT + 360, QC),
]
helper = [bash(CUT + 60, MONTAGE), bash(CUT + 120, QC)]
for name, rows, kind in [("agent-e1", editor, "editor"), ("agent-h1", helper, "helper")]:
    with open(os.path.join(sub, name + ".jsonl"), "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n")
    with open(os.path.join(sub, name + ".meta.json"), "w") as f:
        json.dump({"agentType": kind}, f)

before = A.render_stats(iso(B - 60), iso(CUT))
since = A.render_stats(iso(CUT))
checks.append(("before: two renders by the editor only", (before["runs"], before["renders"], before["rc"]) == (1, 2, 0), before))
checks.append(("before: qc, report, wait and probe folded, each once", dict(before["folded_other"]) ==
               {"qc": 1, "report": 1, "wait": 1, "probe": 1}, before["folded_other"]))
checks.append(("since: one of two renders through render_check", (since["renders"], since["rc"], since["other"]) == (2, 1, 1), since))
checks.append(("since: the wait after the plain render, the report after render_check, nothing after a draft",
               dict(since["folded_other"]) == {"wait": 1} and dict(since["folded_rc"]) == {"report": 1}, since))
A.MIN_RENDERS = 2
item = {"date": iso(CUT), "baseline": {"from": "x", "per_render": 2.0, "foldable": 4, "renders": 2, "runs": 1}}
v, line = A.measure_renders(item, [], NOW)
checks.append(("the render line: moved, with its counts", v == "moved" and "2 editor renders in 1 runs, 1 (50%) through "
               "render_check.py" in line and "1.00 foldable turns per render (wait 1" in line, (v, line)))
item["baseline"]["per_render"] = 1.2
checks.append(("not far enough under its baseline: didn't move", A.measure_renders(item, [], NOW)[0] == "didn't move"))
A.MIN_RENDERS = 3
checks.append(("too few renders since: too early", A.measure_renders(item, [], NOW)[0].startswith("too early")))
shown = subprocess.run([sys.executable, os.path.join(SCRIPTS, "applied.py"), "--show",
                        os.path.join(sub, "agent-e1.jsonl"), "--limit", "6"], capture_output=True, text=True)
checks.append(("--show prints a record's classified turns", "renders 4 (render_check 1, chained 1)" in shown.stdout, shown.stdout + shown.stderr))

# ---------------------------------------------------------------- applied items through `garden.py applied`
git_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
subprocess.run(["git", "init", "-q", repo], check=True, env=git_env)
subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q",
                "--allow-empty", "-m", "applied"], check=True,
               env=dict(git_env, GIT_COMMITTER_DATE=iso(CUT)[:19] + "+00:00", GIT_AUTHOR_DATE=iso(CUT)[:19] + "+00:00"))
head = subprocess.run(["git", "-C", repo, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                      env=git_env).stdout.strip()
garden = os.path.join(home, ".claude", "garden")
os.makedirs(os.path.join(garden, "friction"))
batch = time.strftime("%Y-%m-%d", time.localtime(NOW - 6 * DAY))
with open(os.path.join(garden, "proposal-%s.md" % batch), "w") as f:
    f.write("""# Garden proposal, {b}

### G1 Let estimates through the money gate
- **Kind:** hook
- **Measure:** gate budget-gate.py estimate_\\w+
**Answer:** Apply (commit {h})

### G2 A line in the editor skill
- **Kind:** skill line
**Answer:** Apply (commit deadbee)

### G3 Check for a cut-off logo
- **Kind:** check
- **Evidence:** 2026-11-25 · Example Game · friction/qc-cut-off-logo
**Answer:** Edit, a narrower box (commit {h})

### G4 Something the user turned down
- **Kind:** check
- **Measure:** friction qc-cut-off-logo
**Answer:** Skip (not now)

### G5 One command to render and check
- **Kind:** check
- **Measure:** script render_check.py
**Answer:** Apply (commit {h})

### G6 OpenCV in the system python
- **Kind:** check
- **Measure:** module cv2 scipy
**Answer:** Apply (commit {h})
""".format(b=batch, h=head))
old = time.strftime("%Y-%m-%d", time.localtime(NOW - 40 * DAY))
with open(os.path.join(garden, "proposal-%s.md" % old), "w") as f:
    f.write("### G1 Applied long ago\n- **Measure:** friction qc-cut-off-logo\n**Answer:** Apply (commit abcdef0)\n")
with open(os.path.join(garden, "friction", "qc-cut-off-logo.md"), "w") as f:
    f.write("# QC passed a cut-off logo\n**Harness file:** skills/qc/SKILL.md\n\n## Occurrences\n"
            "- %s · Example Game · the logo's edge was off the frame\n- +1 %s · Example Game · again\n- +1 %s · Example Game · and again\n"
            % (local(NOW - 8 * DAY), local(NOW - 3 * DAY), local(NOW - 1 * DAY)))


def called(t, i, tool, text, inp=None):
    """A tool call and the error it got back."""
    return [{"type": "assistant", "timestamp": iso(t), "cwd": "/home/example/Projects/Job",
             "message": {"id": "c%d" % i, "role": "assistant", "content": [{"type": "tool_use", "id": "u%d" % i,
                                                                             "name": tool, "input": inp or {}}]}},
            {"type": "user", "timestamp": iso(t + 1), "cwd": "/home/example/Projects/Job",
             "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "u%d" % i, "is_error": True,
                                                      "content": [{"type": "text", "text": text}]}]}}]


lead = []
for i, (t, tool) in enumerate([(NOW - 9 * DAY, "mcp__vid__estimate_video_cost"),
                               (NOW - 8 * DAY, "mcp__vid__estimate_image_cost"),
                               (NOW - 7 * DAY, "mcp__vid__estimate_video_cost"),
                               (NOW - 2 * DAY, "mcp__vid__generate_video")]):   # a right block, not a false one
    lead += called(t, i, tool, "PreToolUse:%s hook error: [python3 ~/.claude/hooks/budget-gate.py]: no approved budget "
                   "for this job" % tool)
TRACE = "Traceback (most recent call last):\n  File \"<stdin>\", line 1\nModuleNotFoundError: No module named '%s'"
for i, (t, tool, text) in enumerate([
        (NOW - 8 * DAY, "Bash", TRACE % "cv2"), (NOW - 7 * DAY, "Bash", TRACE % "cv2.typing"),
        (NOW - 7 * DAY, "Bash", TRACE % "scipy" + "\n" + TRACE % "cv2"),   # one call, two modules: counted once
        (NOW - 7 * DAY, "Bash", TRACE % "skimage"),                        # a module the item doesn't name
        (NOW - 2 * DAY, "Read", TRACE % "cv2"),                            # a file that says it, not a run
        (NOW - 1 * DAY, "Bash", TRACE % "cv2")]):                          # a read of session records quoting it
    cmd = "grep -h 'No module' ~/.claude/projects/*/*.jsonl" if t == NOW - DAY else "python3 x.py"
    lead += called(t, 10 + i, tool, text, {"command": cmd} if tool == "Bash" else {"file_path": "x"})
lead += [bash(NOW - 2 * DAY, RC + " out/a_v4.mp4 -- " + MONTAGE), bash(NOW - DAY, RC + " out/a_v5.mp4 -- " + MONTAGE),
         bash(NOW - DAY + 60, "cat ~/.claude/skills/editor/scripts/render_check.py")]  # a read is not a use
with open(os.path.join(proj, "s1.jsonl"), "w") as f:
    f.write("\n".join(json.dumps(r) for r in lead) + "\n")

ENV = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo)
p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "garden.py"), "applied"], capture_output=True, text=True, env=ENV)
out = p.stdout


def line_of(name):
    return next((l for l in out.splitlines() if name in l), "")


g1, g2, g3, g5, g6 = (line_of(" %s " % g) for g in ("G1", "G2", "G3", "G5", "G6"))
checks += [
    ("garden.py applied runs", p.returncode == 0, p.stderr[-600:]),
    ("a gate's false blocks: 0 since, 3 before, moved", g1.startswith("- **moved**") and
     "budget-gate.py blocks of estimate_\\w+: 0 in the 5.0 days since, 3 in the 5.0 days before" in g1, g1),
    ("dated by its commit", iso(CUT)[:10] in g1 and head in g1, g1),
    ("no target: not measurable, dated by its batch's day", g2.startswith("- **not measurable**") and
     "its batch's day: no commit" in g2, g2),
    ("a friction note read from the item: 2 since, 1 before, didn't move", g3.startswith("- **didn't move**") and
     "friction qc-cut-off-logo (read from the item)" in g3 and "2 occurrences in the 5.0 days since, 1 in" in g3, g3),
    ("a script's uses: three runs since (the editor's too), the read left out", g5.startswith("- **moved**") and
     "render_check.py ran in 3 Bash calls" in g5, g5),
    ("failed imports: 3 Bash calls before (one with two modules once; another module, a Read and a read of session "
     "records left out), moved",
     g6.startswith("- **moved**") and "Bash calls with a failed import of cv2, scipy: 0 in the 5.0 days since, 3 in "
     "the 5.0 days before" in g6, g6),
    ("a skipped item is left out", "G4" not in out, out),
    ("an item applied before the records reach is left out", "Applied long ago" not in out, out),
]
p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "garden.py"), "evidence"], capture_output=True, text=True, env=ENV)
pack = open(p.stdout.strip()).read() if p.returncode == 0 and os.path.isfile(p.stdout.strip()) else p.stderr
checks.append(("the evidence pack holds the section", "Applied changes, re-measured" in pack and
               "budget-gate.py blocks of estimate" in pack, pack[-1500:]))

failed = [c for c in checks if not c[1]]
for c in failed:
    print("FAIL %s: %s" % (c[0], str(c[2] if len(c) > 2 else "")[:600]))
print("%d/%d applied checks passed" % (len(checks) - len(failed), len(checks)))
sys.exit(1 if failed else 0)

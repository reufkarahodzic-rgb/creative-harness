#!/usr/bin/env python3
"""Checks friction notes (decision 0014) in a made-up home: friction.py files a note with every field and
adds a dated "+1" for the same title, writes nothing outside ~/.claude/garden/friction/ and reaches no
network; notes close by hand or through an answered garden item, and a later "+1" opens them again; the
flow reminder adds the friction line only to a message that looks like a correction or asks for a note;
the garden evidence lists the open notes only.

  python3 tests/test_friction.py
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skills", "garden", "scripts")
FRICTION, GARDEN = os.path.join(SCRIPTS, "friction.py"), os.path.join(SCRIPTS, "garden.py")
HOOK = os.path.join(HERE, "..", "hooks", "flow-reminder.py")
home = tempfile.mkdtemp(prefix="friction-home-")
repo = os.path.join(home, "creative-harness")
os.makedirs(os.path.join(repo, "skills", "qc"))
with open(os.path.join(repo, "skills", "qc", "SKILL.md"), "w") as f:
    f.write("---\nname: qc\ndescription: x\n---\n")
with open(os.path.join(repo, "check.py"), "w") as f:
    f.write('print("check: 0 fail, 0 warn · CLAUDE.md 2480 characters · 1 skills · listing ~900 chars")\n')
work = os.path.join(home, "Desktop", "example project")
os.makedirs(work)
ENV = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo, CLAUDE_CODE_SESSION_ID="abcd1234-5678")
NOTES = os.path.join(home, ".claude", "garden", "friction")
LOGO = os.path.join(NOTES, "qc-passed-a-banner-with-the-logo-cut-off.md")
GRILL = os.path.join(NOTES, "grill-skipped-the-brand-question.md")
TODAY = datetime.date.today().isoformat()
failures = []


def check(name, ok, detail=""):
    print(("ok  " if ok else "FAIL"), name, "" if ok else detail)
    if not ok:
        failures.append(name)


def friction(*args):
    return subprocess.run([sys.executable, FRICTION, *args], capture_output=True, text=True, env=ENV, cwd=work)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def files_under(root):
    return {os.path.join(d, n) for d, _, names in os.walk(root) for n in names}


def fields(happened="The user: 'No, the logo is cut off again.'", harness_file="skills/qc/SKILL.md"):
    return ["--happened", happened, "--wanted", "QC fails a logo that touches the edge",
            "--repro", "Any Brand B example banner at 1080x1080", "--checked", "qc.py has no edge check for logos",
            "--file", harness_file]


# 1. add writes one note with every field, dated, and nothing anywhere else (the repo sits in this home too).
before = files_under(home)
r = friction("add", "--title", "QC passed a banner with the logo cut off", *fields())
check("add exits 0", r.returncode == 0, r.stderr)
note = read(LOGO) if os.path.isfile(LOGO) else ""
for part in ("# QC passed a banner with the logo cut off", "**Project:** example project", "**Session:** abcd1234",
             "**Harness file:** skills/qc/SKILL.md", "## What happened\n\nThe user: 'No, the logo is cut off again.'",
             "## What was wanted\n\nQC fails a logo", "## How to reproduce\n\nAny Brand B example banner",
             "## Already checked\n\nqc.py has no edge check", "## Occurrences"):
    check("the note holds " + part.split("\n")[0], part in note)
check("the note is dated", re.search(r"\*\*Filed:\*\* \d{4}-\d{2}-\d{2} \d{2}:\d{2}", note) is not None, note)
check("nothing written outside the friction folder", files_under(home) - before == {LOGO}, files_under(home) - before)

# 2. The same title again, case and punctuation aside, adds a dated +1 line to the same note.
r = friction("add", "--title", "QC passed a banner with the LOGO cut off!", *fields("Again on the 1.91 banner"))
check("+1: still one note", sorted(os.listdir(NOTES)) == [os.path.basename(LOGO)], os.listdir(NOTES))
check("+1: a dated line with project, session and what happened",
      re.search(r"^- \+1 \d{4}-\d{2}-\d{2} \d{2}:\d{2} · example project · session abcd1234 · Again on the 1\.91 banner$",
                read(LOGO), re.M) is not None, read(LOGO))
check("+1: says so", "+1 on friction/qc-passed-a-banner-with-the-logo-cut-off, now 2×" in r.stdout, r.stdout)

# 3. A harness file that isn't there is named, not refused; list shows the open notes.
r = friction("add", "--title", "Grill skipped the brand question", *fields(harness_file="skills/nope/SKILL.md"))
check("a missing harness file is named", r.returncode == 0 and "skills/nope/SKILL.md is neither" in r.stdout, r.stdout)
check("list: two open", "Friction notes: 2 open, 0 closed" in friction("list").stdout)

# 4. close by hand; a +1 after the close opens the note again.
friction("close", "Grill skipped the brand question", "--reason", "the user said no")
check("close: list shows it closed", "1 open, 1 closed" in friction("list").stdout)
backdated = re.sub(r"^- \d{4}-\d{2}-\d{2}", "- 2000-01-01", read(GRILL), flags=re.M)
backdated = re.sub(r"- Closed \d{4}-\d{2}-\d{2}", "- Closed 2000-01-02", backdated)
with open(GRILL, "w") as f:  # filed and closed long ago, so today's +1 comes after the close
    f.write(backdated)
r = friction("add", "--title", "Grill skipped the brand question", *fields("Skipped it again"))
check("a +1 after the close opens it again", "open again" in r.stdout and "2 open, 0 closed" in friction("list").stdout,
      r.stdout)

# 5. An answered garden item that cites a note closes it; a waiting one leaves its note open.
with open(os.path.join(home, ".claude", "garden", "proposal-%s.md" % TODAY), "w") as f:
    f.write("# Garden proposal, %s\n\n### G1 Add a logo edge check\n- **Evidence:** %s · example project · "
            "friction/qc-passed-a-banner-with-the-logo-cut-off\n**Answer:** Skip (not now)\n\n### G2 Grill asks the brand\n"
            "- **Evidence:** friction/grill-skipped-the-brand-question\n**Answer:** _waiting_\n" % (TODAY, TODAY))
listed = friction("list", "--all").stdout
check("an answered item closes the note it cites", "closed: garden G1 of %s: Skip" % TODAY in listed, listed)
check("a waiting item leaves its note open", "1 open, 1 closed" in listed, listed)

# 6. The garden evidence lists the open notes, not the closed ones.
p = subprocess.run([sys.executable, GARDEN, "evidence"], capture_output=True, text=True, env=ENV)
pack = read(p.stdout.strip()) if p.returncode == 0 and os.path.isfile(p.stdout.strip()) else p.stderr
check("pack counts the notes", "## Friction notes the lead filed (1 open, 1 closed)" in pack, pack[:1500])
check("pack lists the open note", "friction/grill-skipped-the-brand-question · Grill skipped the brand question · 2×" in pack)
check("pack leaves the closed note out", "friction/qc-passed-a-banner-with-the-logo-cut-off" not in pack)

# 7. Nothing leaves this Mac (decision 0008): friction.py opens no connection and starts no program.
src = read(FRICTION)
check("friction.py imports no network or process module",
      not re.search(r"^\s*(import|from)\s+(socket|ssl|urllib|http|requests|subprocess|smtplib|ftplib)\b", src, re.M))


# 8. The flow reminder adds the friction line only to a message that looks like a correction or asks for a note.
def hook(prompt, path=HOOK):
    return subprocess.run([sys.executable, path], input=json.dumps({"prompt": prompt, "cwd": work}),
                          capture_output=True, text=True, env=ENV)


LINE = "file a friction note, not a memory note"
for msg in ("No, the logo is cut off again.", "That's not the font I asked for", "Narobe, popravi barvo.",
            "Why did you skip the grill?", "Note this: the card's price was a month old."):
    r = hook(msg)
    check("friction line on %r" % msg, r.returncode == 0 and LINE in r.stdout and "grill" in r.stdout, r.stdout)
for msg in ("Make a banner for the weekend deal", "Looks great, ship the 9:16 version",
            "Here is the log <pasted_content>Wrong size. No logo.</pasted_content>",
            "Build ticket 01 for the rough cut. " + "Long brief text. " * 40 + "No, no paid calls."):
    r = hook(msg)
    check("no friction line on %r" % msg[:40], r.returncode == 0 and LINE not in r.stdout and "grill" in r.stdout, r.stdout)

# 9. Without friction.py the hook still gives the flow line and exits 0.
lone = tempfile.mkdtemp(prefix="friction-lone-")
os.makedirs(os.path.join(lone, "hooks"))
shutil.copy(HOOK, os.path.join(lone, "hooks"))
r = hook("No, wrong again.", os.path.join(lone, "hooks", "flow-reminder.py"))
check("without friction.py: flow line only, exit 0", r.returncode == 0 and "grill" in r.stdout and LINE not in r.stdout,
      r.stdout + r.stderr)

shutil.rmtree(home)
shutil.rmtree(lone)
print("%d friction checks failed" % len(failures) if failures else "friction checks passed")
sys.exit(1 if failures else 0)

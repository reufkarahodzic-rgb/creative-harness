#!/usr/bin/env python3
"""settings/apply.py on a made-up home (decisions 0026, 0033, 0035):
- main chats compact on "auto": the repo sets no top-level autoCompactWindow and sets modelSettings to "auto"
  (decision 0035);
- a key the repo no longer sets, still at a value the repo set before (autoCompactWindow 200000 or 300000), is
  removed and modelSettings is added; --dry-run only says so;
- a value of your own for that key stays;
- your other keys and rules stay, a backup is made, and a second run changes nothing.

  python3 tests/test_apply.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APPLY = os.path.join(HERE, "..", "settings", "apply.py")
with open(os.path.join(HERE, "..", "settings", "claude-settings.json"), encoding="utf-8") as f:
    REPO = json.load(f)
failures = []


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def home_with(settings):
    home = tempfile.mkdtemp(prefix="apply-test-")
    os.makedirs(os.path.join(home, ".claude"))
    with open(os.path.join(home, ".claude", "settings.json"), "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
    return home


def run(home, *args):
    p = subprocess.run([sys.executable, APPLY] + list(args), capture_output=True, text=True,
                       env=dict(os.environ, HOME=home))
    return p.returncode, p.stdout + p.stderr


def user(home):
    with open(os.path.join(home, ".claude", "settings.json"), encoding="utf-8") as f:
        return json.load(f)


check("the repo sets no top-level window (decision 0035)", "autoCompactWindow" in REPO, False)
check("the repo's models compact on auto", sorted({v["autoCompactWindow"] for v in REPO["modelSettings"].values()}),
      ["auto"])

# The repo's earlier values go; modelSettings comes in.
for before in (200000, 300000):
    home = home_with({"autoCompactWindow": before, "model": "opus", "permissions": {"allow": ["Bash(ls *)"]}})
    code, out = run(home, "--dry-run")
    check("dry run names the drop of %d" % before, "drop  autoCompactWindow (was %d, the repo's earlier value)" % before
          in out, True)
    check("dry run writes nothing (%d)" % before, user(home)["autoCompactWindow"], before)
    code, out = run(home)
    u = user(home)
    check("the repo's earlier value %d goes" % before, (code, "autoCompactWindow" in u), (0, False))
    check("modelSettings comes in on auto (%d)" % before, u.get("modelSettings") == REPO["modelSettings"], True)
    check("your other keys and rules stay (%d)" % before, (u["model"], "Bash(ls *)" in u["permissions"]["allow"]),
          ("opus", True))
    check("a backup is made (%d)" % before,
          any(f.startswith("settings.json.backup-") for f in os.listdir(os.path.join(home, ".claude"))), True)
    code, out = run(home)
    check("a second run changes nothing (%d)" % before, "Nothing to add" in out, True)
    shutil.rmtree(home, ignore_errors=True)

# A value of your own stays.
home = home_with({"autoCompactWindow": 250000})
code, out = run(home)
check("your own value stays", user(home)["autoCompactWindow"], 250000)
shutil.rmtree(home, ignore_errors=True)

print("\n%d failed: %s" % (len(failures), "; ".join(failures)) if failures else "\nall passed")
sys.exit(1 if failures else 0)

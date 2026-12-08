#!/usr/bin/env python3
"""Checks check.py's caps (caps.json, decision 0016) on made-up repos:
- a skill in skills/ over 15,000 characters fails; at the cap it passes; letters such as č count once;
- a pinned skill past its pin fails; one that shrank is named so its pin is lowered; one under 15,000 is
  named so its pin comes out; a pin on a skill that isn't there is named;
- against the last commit, a new pin name fails and a raised pin fails; a lowered pin passes;
- a skill in vendor/ over the cap only warns;
- a project memory index (MEMORY.md) over 1,500 characters warns; at 1,500 it doesn't;
- a cap without its date or reason fails, and so does a missing caps.json;
- the old 500-line SKILL.md limit is gone.

  python3 tests/test_caps.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "check.py")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV["GIT_CONFIG_GLOBAL"] = "/dev/null"


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def skill(name, size, fill="a", lines=None):
    """A SKILL.md of exactly `size` characters (or `lines` short lines)."""
    head = "---\nname: %s\ndescription: A test skill. Use for tests.\n---\n\n" % name
    if lines:
        return head + "line\n" * lines
    body = (fill * 99 + "\n") * (size // 100 + 1)
    return head + body[:size - len(head)]


def pin(n):
    return {"cap": n, "set": "2026-11-30", "reason": "its size when the cap came in"}


def caps(pins, **extra):
    c = {"skill": {"cap": 15000, "set": "2026-11-27", "reason": "about 5k tokens", "pins": pins},
         "memory_index": {"cap": 1500, "set": "2026-11-27", "reason": "facts about the user only"},
         "entry_file": {"cap": 2500, "set": "2026-11-27", "reason": "the lead and every worker load it"}}
    c.update(extra)
    return json.dumps(c, indent=2)


def new_repo(tmp, name):
    repo, home = os.path.join(tmp, name, "creative-harness"), os.path.join(tmp, name, "home")
    os.makedirs(home)
    os.makedirs(repo)
    shutil.copy(CHECK, os.path.join(repo, "check.py"))
    write(repo, "CLAUDE.md", "# Rules\n\n## Where to go\n\n| Request | Go to |\n|---|---|\n| nothing fits | a skill by its name |\n")
    subprocess.run(["git", "init", "-q", repo], check=True, env=ENV)
    return repo, home


def commit(repo, msg):
    subprocess.run(["git", "-C", repo, "add", "-A"], check=True, env=ENV)
    subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg],
                   check=True, env=ENV)


def run(repo, home):
    p = subprocess.run([sys.executable, os.path.join(repo, "check.py"), "--no-tests"], capture_output=True,
                       text=True, env=dict(ENV, HARNESS_HOME=home))
    return p.stdout + p.stderr, p.returncode


def has(out, kind, *words):
    return any(line.startswith(kind + " ") and all(w in line for w in words) for line in out.splitlines())


def main():
    tmp = tempfile.mkdtemp(prefix="caps-test-")
    checks = []

    # 1. Sizes against the cap and the pins (caps.json not committed yet: no ratchet comparison).
    repo, home = new_repo(tmp, "sizes")
    write(repo, "caps.json", caps({"grew": pin(16000), "same": pin(16500), "shrank": pin(17000),
                                   "under": pin(16000), "gone": pin(20000)}))
    write(repo, "skills/fits/SKILL.md", skill("fits", 15000))
    write(repo, "skills/too-big/SKILL.md", skill("too-big", 15001))
    write(repo, "skills/slovene/SKILL.md", skill("slovene", 15000, fill="č"))
    write(repo, "skills/long/SKILL.md", skill("long", 0, lines=600))
    write(repo, "skills/grew/SKILL.md", skill("grew", 16001))
    write(repo, "skills/same/SKILL.md", skill("same", 16500))
    write(repo, "skills/shrank/SKILL.md", skill("shrank", 16800))
    write(repo, "skills/under/SKILL.md", skill("under", 14000))
    write(repo, "vendor/outside/SKILL.md", skill("outside", 20000))
    write(home, ".claude/projects/big/memory/MEMORY.md", "x" * 1501)
    write(home, ".claude/projects/small/memory/MEMORY.md", "x" * 1500)
    out, code = run(repo, home)
    checks += [
        ("a skill over 15,000 characters fails", has(out, "FAIL", "skills/too-big/SKILL.md is 15001 characters")),
        ("a skill at 15,000 passes", "skills/fits/" not in out),
        ("č counts as one character, not two bytes", "skills/slovene/" not in out),
        ("the 500-line limit is gone", "skills/long/" not in out),
        ("a pinned skill past its pin fails", has(out, "FAIL", "skills/grew/SKILL.md is 16001", "past its pin of 16000")),
        ("a pinned skill at its pin passes", "skills/same/" not in out),
        ("a shrunk pinned skill is named to lower its pin",
         has(out, "WARN", "skills/shrank/SKILL.md shrank to 16800", "pin of 17000", "lower the pin")),
        ("a pinned skill under 15,000 is named to take its pin out",
         has(out, "WARN", "skills/under/SKILL.md is 14000", "take its pin (16000) out")),
        ("a pin on a missing skill is named", has(out, "WARN", "pins gone, which isn't in skills/")),
        ("a vendor skill over the cap only warns",
         has(out, "WARN", "vendor/outside/SKILL.md is 20000") and not has(out, "FAIL", "vendor/outside")),
        ("a MEMORY.md over 1,500 characters warns", has(out, "WARN", "projects/big/memory/MEMORY.md is 1501")),
        ("a MEMORY.md at 1,500 doesn't", "projects/small/" not in out),
        ("FAILs exit 1", code == 1),
    ]

    # 2. The ratchet, against the last commit: the list can't grow, a pin only goes down.
    repo, home = new_repo(tmp, "ratchet")
    write(repo, "caps.json", caps({"big": pin(18000), "other": pin(17000)}))
    write(repo, "skills/big/SKILL.md", skill("big", 17500))
    write(repo, "skills/other/SKILL.md", skill("other", 16500))
    write(repo, "skills/newbig/SKILL.md", skill("newbig", 15500))
    commit(repo, "baseline")
    write(repo, "caps.json", caps({"big": pin(17500), "other": pin(17200), "newbig": pin(15500)}))
    out, code = run(repo, home)
    checks += [
        ("a new pin fails", has(out, "FAIL", "pins newbig, which the last commit didn't", "can't grow")),
        ("a raised pin fails", has(out, "FAIL", "raises other's pin from 17000 to 17200")),
        ("a lowered pin passes", "big's pin" not in out and not has(out, "FAIL", "skills/big/")),
        ("ratchet FAILs exit 1", code == 1),
    ]
    write(repo, "caps.json", caps({"big": pin(17500), "other": pin(17000)}))
    write(repo, "skills/newbig/SKILL.md", skill("newbig", 14000))
    out, code = run(repo, home)
    checks.append(("lowering a pin and trimming a skill pass", code == 0 and "FAIL" not in out))

    # 3. Each cap carries its date and reason; caps.json must be there.
    repo, home = new_repo(tmp, "entries")
    bad = json.loads(caps({"x": {"cap": 16000, "reason": "no date"}}))
    bad["memory_index"]["reason"] = ""
    bad["start_cost"] = {"lead": {"cap": 61000, "set": "2026-12-01", "reason": "a later ticket's cap"}}
    write(repo, "caps.json", json.dumps(bad))
    out, code = run(repo, home)
    checks += [
        ("a pin without its date fails", has(out, "FAIL", "caps.json skill.pins.x: the cap lacks the date it was set")),
        ("a cap without its reason fails", has(out, "FAIL", "caps.json memory_index: the cap lacks why it was set")),
        ("a later cap with date and reason passes", "start_cost" not in out),
    ]
    os.remove(os.path.join(repo, "caps.json"))
    out, code = run(repo, home)
    checks.append(("a missing caps.json fails", has(out, "FAIL", "caps.json is missing") and code == 1))

    shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    if failed:
        print(out)
    print("%d/%d caps checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

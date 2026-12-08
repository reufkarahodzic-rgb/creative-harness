#!/usr/bin/env python3
"""Checks check.py's hold on the entry file (CLAUDE.md, decision 0025) on made-up repos:
- over its cap in caps.json (entry_file) fails; at the cap it passes; letters such as č count once;
- 10% or more under the cap warns (so the gardener proposes the lower cap); just above that it doesn't;
- a file with many lines and words passes when its characters fit: the old line and word limits are gone;
- the Where to go table: a name in backticks in its last column must be a skill in skills/ or vendor/, a skill
  synced from the claude.ai account on this Mac, or a worker in agents/; an unknown name fails, a path doesn't
  count as a name, and names in the request column aren't checked;
- no Where to go table fails; no entry_file cap fails;
- the summary line counts the entry file in characters.

  python3 tests/test_entry_file.py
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
CAP = 2500

TABLE = ("## Where to go\n\n| Request | Go to |\n|---|---|\n"
         "| a new ad | `grill-me`, then `produce` |\n"
         "| a watch link | `watch` |\n"
         "| copy | `brand-a-copywriting` |\n"
         "| \"research\" | `researcher` |\n"
         "| nothing fits | a skill by its name; `~/.claude/skills/garden/scripts/friction.py add` |\n")


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def entry(size, table=TABLE, fill="a"):
    """A CLAUDE.md of exactly `size` characters: a header, filler lines of `fill`, then the table."""
    head = "# How we work\n\n"
    body = size - len(head) - len(table)
    assert body > 0
    filler = ((fill * 59 + "\n") * (body // 60 + 1))[:body - 1] + "\n"
    return head + filler + table


def caps(**extra):
    c = {"skill": {"cap": 15000, "set": "2026-11-27", "reason": "about 5k tokens", "pins": {}},
         "memory_index": {"cap": 1500, "set": "2026-11-27", "reason": "facts about the user only"},
         "entry_file": {"cap": CAP, "set": "2026-11-27", "reason": "the lead and every worker load it"},
         "start_cost": {"researcher": {"cap": 9000, "set": "2026-12-01", "reason": "a test worker's cap",
                                       "readings": [{"date": "2026-12-01", "tokens": 8231}]}}}
    c.update(extra)
    return json.dumps(c, indent=2)


def new_repo(tmp, name, claude_md):
    repo, home = os.path.join(tmp, name, "creative-harness"), os.path.join(tmp, name, "home")
    os.makedirs(home)
    os.makedirs(repo)
    shutil.copy(CHECK, os.path.join(repo, "check.py"))
    write(repo, "CLAUDE.md", claude_md)
    write(repo, "caps.json", caps())
    for n in ("grill-me", "produce"):
        write(repo, "skills/%s/SKILL.md" % n, "---\nname: %s\ndescription: A test skill. Use for tests.\n---\n" % n)
    write(repo, "vendor/watch/SKILL.md", "---\nname: watch\ndescription: A test skill. Use for tests.\n---\n")
    write(repo, "agents/researcher.md", "---\nname: researcher\ndescription: A test worker.\ntools: Read\n---\n")
    write(home, ".claude/skills/synced/acct-1/brand-a-copywriting/SKILL.md", "---\nname: brand-a-copywriting\n---\n")
    write(home, ".claude/skills/garden/scripts/friction.py", "print('ok')\n")
    subprocess.run(["git", "init", "-q", repo], check=True, env=ENV)
    return repo, home


def run(repo, home):
    p = subprocess.run([sys.executable, os.path.join(repo, "check.py"), "--no-tests"], capture_output=True,
                       text=True, env=dict(ENV, HARNESS_HOME=home))
    return p.stdout + p.stderr, p.returncode


def has(out, kind, *words):
    return any(line.startswith(kind + " ") and all(w in line for w in words) for line in out.splitlines())


def main():
    tmp = tempfile.mkdtemp(prefix="entry-test-")
    checks = []

    # 1. The cap: over it fails, at it passes, č counts once; many lines and words pass when the characters fit.
    repo, home = new_repo(tmp, "over", entry(CAP + 1))
    out, code = run(repo, home)
    checks += [
        ("over the cap fails", has(out, "FAIL", "CLAUDE.md is 2501 characters", "cap 2500")),
        ("over the cap exits 1", code == 1),
    ]
    repo, home = new_repo(tmp, "at", entry(CAP, fill="č"))
    out, code = run(repo, home)
    checks += [
        ("at the cap passes, č counted once", "CLAUDE.md is" not in out and code == 0),
        ("the summary counts characters", "CLAUDE.md 2500 characters ·" in out),
    ]
    many = "# How we work\n\n" + "a b\n" * 400 + TABLE   # 400 lines, 800 words, ~2,000 characters
    repo, home = new_repo(tmp, "lines", many)
    write(repo, "caps.json", caps(entry_file={"cap": len(many), "set": "2026-11-27", "reason": "test"}))
    out, code = run(repo, home)
    checks.append(("the old line and word limits are gone", "CLAUDE.md" not in out.split("check:")[0] and code == 0))

    # 2. Room under the cap: 10% or more under warns with the lower cap to propose; just above that doesn't.
    repo, home = new_repo(tmp, "room", entry(2250))
    out, code = run(repo, home)
    checks += [
        ("10% under the cap warns", has(out, "WARN", "CLAUDE.md is 2250 characters", "10% or more under", "to 2300")),
        ("the warning alone passes", code == 0),
    ]
    repo, home = new_repo(tmp, "near", entry(2251))
    out, code = run(repo, home)
    checks.append(("just above 90% of the cap doesn't warn", "CLAUDE.md is" not in out and code == 0))

    # 3. The table's names: skills, vendor skills, synced account skills and workers exist; others fail.
    bad = TABLE.replace("| a watch link | `watch` |", "| a watch link | `watch`, `wach` |") + \
        "| `ghost-skill` in the request column | `helper` |\n"
    repo, home = new_repo(tmp, "names", entry(2400, table=bad))
    out, code = run(repo, home)
    checks += [
        ("a misspelt skill fails", has(out, "FAIL", "names `wach`")),
        ("a missing worker fails", has(out, "FAIL", "names `helper`")),
        ("our skills, vendor/, synced skills and workers pass",
         not any(has(out, "FAIL", "names `%s`" % n) for n in ("grill-me", "produce", "watch", "brand-a-copywriting", "researcher"))),
        ("a path isn't checked as a name", "friction.py" not in out),
        ("the request column isn't checked", "ghost-skill" not in out),
        ("a missing name exits 1", code == 1),
    ]
    os.remove(os.path.join(home, ".claude/skills/synced/acct-1/brand-a-copywriting/SKILL.md"))
    out, code = run(repo, home)
    checks.append(("a synced skill missing from this Mac fails", has(out, "FAIL", "names `brand-a-copywriting`")))

    # 4. The table and the cap must be there.
    repo, home = new_repo(tmp, "notable", entry(2400, table="## Replies\n\nPlain words.\n"))
    out, code = run(repo, home)
    checks.append(("no Where to go table fails", has(out, "FAIL", "no Where to go table") and code == 1))
    repo, home = new_repo(tmp, "nocap", entry(2400))
    c = json.loads(caps())
    del c["entry_file"]
    write(repo, "caps.json", json.dumps(c))
    out, code = run(repo, home)
    checks.append(("no entry_file cap fails", has(out, "FAIL", "no entry_file cap") and code == 1))

    shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    if failed:
        print(out)
    print("%d/%d entry file checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

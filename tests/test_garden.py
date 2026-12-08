#!/usr/bin/env python3
"""Checks skills/garden/scripts/garden.py on made-up session records: it finds the user's corrections,
blocks, rejected calls, QC FAILs, refunds, retro answers and skill use, and leaves out what the user
didn't write (a lead's brief to a worker, a compaction summary, a long pasted brief).

  python3 tests/test_garden.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "garden", "scripts", "garden.py")
home = tempfile.mkdtemp(prefix="garden-home-")
repo = os.path.join(home, "creative-harness")
os.makedirs(os.path.join(repo, "skills", "grill-me"))
os.makedirs(os.path.join(repo, "skills", "unused-skill"))
for n in ("grill-me", "unused-skill"):
    with open(os.path.join(repo, "skills", n, "SKILL.md"), "w") as f:
        f.write("---\nname: %s\ndescription: x\n---\n" % n)
with open(os.path.join(repo, "check.py"), "w") as f:
    f.write('print("WARN something small")\nprint("WARN ~/.claude/projects/-Users-x-Desktop-Big/memory/MEMORY.md is 1600 characters")\n'
            'print("check: 0 fail, 2 warn · CLAUDE.md 2480 characters · 2 skills · listing ~900 chars")\n')
proj = os.path.join(home, ".claude", "projects", "-Users-x-Desktop-example")
os.makedirs(os.path.join(proj, "s1", "subagents"))
os.makedirs(os.path.join(proj, "memory"))
with open(os.path.join(proj, "memory", "MEMORY.md"), "w") as f:
    f.write("- [One take per clip](one-take.md) — never 2 takes by default\n")
big = os.path.join(home, ".claude", "projects", "-Users-x-Desktop-Big", "memory")
os.makedirs(big)
with open(os.path.join(big, "MEMORY.md"), "w") as f:
    f.write("- [A rule](a.md) — " + "x" * 1580 + "\n")
NOW = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
CWD = "/home/example/Projects/example project"


def user(text, **kw):
    return dict({"type": "user", "timestamp": NOW, "cwd": CWD, "promptSource": "sdk",
                 "message": {"role": "user", "content": text}}, **kw)


def tool_use(i, name, inp):
    return {"type": "assistant", "timestamp": NOW, "cwd": CWD,
            "message": {"role": "assistant", "content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}


def result(i, text, error=False):
    item = {"type": "tool_result", "tool_use_id": i, "content": [{"type": "text", "text": text}]}
    if error:
        item["is_error"] = True
    return {"type": "user", "timestamp": NOW, "cwd": CWD, "message": {"role": "user", "content": [item]}}


main = [
    user("No, dont touch the original files and templates !"),
    user("Build ticket 01 for the rough cut. " + "Long brief text. " * 60 + "No paid calls of any kind."),
    user("This session is being continued from a previous conversation. Summary: 1. a 2. b no wrong"),
    user("hello", isMeta=True),
    tool_use("t1", "Skill", {"skill": "grill-me"}),
    tool_use("t2", "Read", {"file_path": "/home/example/creative-harness/skills/models/cards/kling-3.0.md"}),
    tool_use("t3", "Bash", {"command": "python3 ~/.claude/skills/qc/scripts/qc.py video out/a.mp4"}),
    result("t3", "FAIL size: 1080x1350, expected 1080x1920\nFAIL loudness -9 LUFS\nFAILS: none"),
    tool_use("t4", "mcp__x__generate_video", {"prompt": "p"}),
    result("t4", "PreToolUse:mcp__x__generate_video hook error: [/usr/bin/python3 \"$HOME/.claude/hooks/budget-gate.py\"]: BLOCKED: no approved budget", True),
    tool_use("t5", "Bash", {"command": "rm -rf build"}),
    result("t5", "The user doesn't want to proceed with this tool use.", True),
    tool_use("t6", "Bash", {"command": "python3 ~/.claude/hooks/budget.py refund job-a --error 'nsfw: flagged'"}),
    tool_use("t7", "Bash", {"command": "python3 ~/.claude/hooks/budget.py refund --help"}),
    {"type": "assistant", "timestamp": NOW, "cwd": CWD, "message": {"role": "assistant", "content": [
        {"type": "text", "text": "Done.\n\n**Next time**\n- **A.** Add a safe-zone check to QC."}]}},
    user("A yes, B no"),
]
helper = [user("You're a worker for the lead. No paid calls. 1. do this 2. do that")]
with open(os.path.join(proj, "s1.jsonl"), "w") as f:
    f.write("\n".join(json.dumps(e) for e in main) + "\n")
with open(os.path.join(proj, "s1", "subagents", "agent-1.jsonl"), "w") as f:
    f.write("\n".join(json.dumps(e) for e in helper) + "\n")
ENV = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo)


def main_test():
    p = subprocess.run([sys.executable, SCRIPT, "evidence"], capture_output=True, text=True, env=ENV)
    path = p.stdout.strip()
    if p.returncode != 0 or not os.path.isfile(path):
        print("FAIL evidence did not run: " + p.stderr[-400:])
        sys.exit(1)
    with open(path) as f:
        pack = f.read()
    checks = [
        ("a correction is found", "dont touch the original files" in pack),
        ("only one correction (no brief, summary or worker)", "Corrections in the user's messages (1)" in pack),
        ("a long brief is not a correction", "Build ticket 01" not in pack),
        ("a worker's brief is left out", "You're a worker" not in pack),
        ("the block is counted by gate", "**budget-gate.py**: 1" in pack),
        ("the rejected call is counted", "- Bash: 1" in pack),
        ("QC FAILs, not 'FAILS: none'", "QC FAILs (1)" in pack and "+1 more" in pack),
        ("a real refund, not its --help", "Budget refunds" in pack and "nsfw" in pack and "refund --help" not in pack),
        ("retro proposal paired with the answer", "Add a safe-zone check" in pack and "answer: A yes, B no" in pack),
        ("skill use counted", "| grill-me | 1 | 0 |" in pack),
        ("unused skill listed", "unused-skill" in pack),
        ("card read counted", "kling-3.0 1" in pack),
        ("check.py summary included", "CLAUDE.md 2480 characters" in pack),
        ("memory inbox shows the new note", "One take per clip" in pack),
        ("a correction gives its session and line", "templates ! [s1:1]" in pack),
        ("a retro answer gives its session and line", "answer: A yes, B no [s1:16]" in pack),
        ("a block, found by its hook, gives none", "no approved budget [s1:" not in pack),
        ("every memory index with its size", "Memory indexes (2; cap 1,500" in pack and "example 62" in pack),
        ("an index over the cap", "Over the cap (1):** Big 1,600" in pack),
        ("check.py's memory warning not repeated", "is 1600 characters" not in pack),
    ]
    # context prints that part of the session, so the gardener can confirm a word-matched excerpt.
    c = subprocess.run([sys.executable, SCRIPT, "context", "s1:16", "--before", "2"], capture_output=True, text=True, env=ENV)
    checks.append(("context marks the line", "> 16 · user: A yes, B no" in c.stdout))
    checks.append(("context shows what came before", "claude: Done. **Next time**" in c.stdout))
    checks.append(("context keeps to --before", " 12 · " not in c.stdout))
    bad = subprocess.run([sys.executable, SCRIPT, "context", "zz:3"], capture_output=True, text=True, env=ENV)
    checks.append(("context names an unknown session", bad.returncode != 0 and "zz" in bad.stderr))
    # A second run sees the memory note as already known and the index's growth, and waiting counts open items.
    with open(os.path.join(proj, "memory", "MEMORY.md"), "a") as f:
        f.write("- [Brand font](font.md) — GZ Marker\n")
    subprocess.run([sys.executable, SCRIPT, "evidence"], capture_output=True, text=True, env=ENV)
    with open(path) as f:
        again = f.read()
    checks.append(("memory note shown once", "One take per clip" not in again))
    checks.append(("an index that grew shows by how much", "example 98 (+36 since" in again))
    garden = os.path.join(home, ".claude", "garden")
    with open(os.path.join(garden, "proposal-2026-11-30.md"), "w") as f:
        f.write("### G1 x\n**Answer:** _waiting_\n### G2 y\n**Answer:** Skip (not now)\n")
    w = subprocess.run([sys.executable, SCRIPT, "waiting"], capture_output=True, text=True, env=ENV).stdout.strip()
    checks.append(("waiting counts open items", w == "1"))
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    if failed:
        print(pack[:3000])
    print("%d/%d garden checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main_test()

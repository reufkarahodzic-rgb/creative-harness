#!/usr/bin/env python3
"""The gardener's context-size section (run_size.py, decision 0031) on made-up session records: each turn counted
once though the app writes it on several lines, a lead told apart from a plain main session, a chat whose last turn
ran at 150k or more listed as a long chat (decision 0033), a worker that grew past its agent file's window listed, a run older than
the period left out, the last pack's numbers shown, and the section in garden.py's evidence pack.

  python3 tests/test_run_size.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skills", "garden", "scripts")
failures = []
home = tempfile.mkdtemp(prefix="run-size-")
repo = os.path.join(home, "creative-harness")
project = os.path.join(home, ".claude", "projects", "-Users-me-example")


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def iso(hours_ago):
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - hours_ago * 3600))


def record(path, turns, setting=None, hours_ago=2, twice=False):
    """A record: an optional agent-setting line, a user line, then one assistant turn per context size in turns;
    twice writes each turn on two lines with the same message id, as the app does for a turn with two blocks."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rows = [{"type": "agent-setting", "agentSetting": setting}] if setting else []
    rows.append({"type": "user", "cwd": "/home/example/example project", "timestamp": iso(hours_ago),
                 "message": {"role": "user", "content": "hi"}})
    for i, size in enumerate(turns):
        line = {"type": "assistant", "cwd": "/home/example/example project", "timestamp": iso(hours_ago - i * 0.01),
                "message": {"id": "msg_%d" % i, "role": "assistant", "content": [],
                            "usage": {"input_tokens": 10, "cache_read_input_tokens": size - 1010,
                                      "cache_creation_input_tokens": 1000, "output_tokens": 50}}}
        rows += [line, line] if twice else [line]
    with open(path, "w") as f:
        f.write("\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n")
    if hours_ago > 24:
        old = time.time() - hours_ago * 3600
        os.utime(path, (old, old))


os.makedirs(os.path.join(repo, "agents"))
os.makedirs(os.path.join(repo, "settings"))
with open(os.path.join(repo, "agents", "shot-maker.md"), "w") as f:
    f.write("---\nname: shot-maker\ntools: Read\nautoCompactWindow: 200000\neffort: high\n---\n\nYou make shots.\n")
with open(os.path.join(repo, "settings", "claude-settings.json"), "w") as f:
    json.dump({"autoCompactWindow": 200000}, f)

record(os.path.join(project, "aaaaaaaa-lead.jsonl"), [60000, 150000, 180000], setting="lead", twice=True)
record(os.path.join(project, "bbbbbbbb-plain.jsonl"), [40000, 50000])
record(os.path.join(project, "cccccccc-old.jsonl"), [500000], hours_ago=24 * 10)
sub = os.path.join(project, "aaaaaaaa-lead", "subagents")
record(os.path.join(sub, "agent-a1111111.jsonl"), [20000, 210000])
with open(os.path.join(sub, "agent-a1111111.meta.json"), "w") as f:
    json.dump({"agentType": "shot-maker"}, f)

os.environ.update(HARNESS_HOME=home, HARNESS_REPO=repo)
sys.path.insert(0, SCRIPTS)
import run_size  # noqa: E402

lines, keep = run_size.section(time.time() - 7 * 86400, {"date": "2026-11-24", "read": 3000000, "long_chats": 4})
text = "\n".join(lines)
row = {l.split(" | ")[0].strip("| "): l for l in lines if l.startswith("| ") and not l.startswith("| Agent")}
check("the lead's three turns count once each, though written twice", row.get("lead", "").split(" | ")[2], "3 / 3")
check("the lead's peak and read", (" 180k |" in row.get("lead", ""), "| 0.4 M |" in row.get("lead", "")), (True, True))
check("a main session without the agent setting is listed apart", "(main, no agent)" in row, True)
check("the worker's window comes from its agent file", row.get("shot-maker", "").rstrip(" |").endswith("200k"), True)
check("the long chat: 1 of 2 main sessions (the 10-day-old one left out)", "1 of 2 main sessions" in text, True)
check("the long chat (150k or more, under the 200k window) named with its last turn",
      "aaaaaaaa: last turn 180k" in text, True)
check("the shot-maker past its window is listed", "shot-maker" in text.split("Past their window")[1].split("\n")[1]
      and "peak 210k, window 200k" in text, True)
check("the lead under its 200k window is not", "lead 20" in text.split("Past their window")[1], False)
check("the last pack's numbers are shown", "Last pack** (2026-11-24): 3.0 M read, 4 long chats" in text, True)
check("what's kept for the next pack", (keep["long_chats"], keep["read"]), (1, 60000 + 150000 + 180000 + 90000 + 230000))

garden = os.path.join(SCRIPTS, "garden.py")
with open(os.path.join(repo, "check.py"), "w") as f:
    f.write('print("check: 0 fail, 0 warn · CLAUDE.md 2480 characters · 2 skills · listing ~900 chars")\n')
p = subprocess.run([sys.executable, garden, "evidence"], capture_output=True, text=True,
                   env=dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo))
pack = open(p.stdout.strip()).read() if p.returncode == 0 and os.path.isfile(p.stdout.strip()) else p.stderr[-300:]
check("the evidence pack has the section", "## Context size per run (decision 0031)" in pack, True)
history = json.load(open(os.path.join(home, ".claude", "garden", "history.json")))
check("the history keeps the context numbers", history[-1].get("context", {}).get("long_chats"), 1)

shutil.rmtree(home, ignore_errors=True)
print("\n%d failed: %s" % (len(failures), "; ".join(failures)) if failures else "\nall passed")
sys.exit(1 if failures else 0)

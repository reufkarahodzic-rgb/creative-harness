#!/usr/bin/env python3
"""The flow reminder's long-chat line (decisions 0031, 0036): a chat whose last turn ran with 150k tokens of
context or more gets one line suggesting a new chat from the job's log.md, well before the chat compacts on auto
(decisions 0033, 0035), then again at each further 50k, and from 150k again after it compacts; a chat under 150k,
a message the user didn't type, a missing record and a record with no usage get none, and the hook always exits 0.

  python3 tests/test_long_chat.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "flow-reminder.py")
failures = []
tmp = tempfile.mkdtemp(prefix="long-chat-")


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def line(entry):
    return json.dumps(entry, separators=(",", ":")) + "\n"  # one compact entry per line, as Claude Code writes it


def record(name, turns, pad=0):
    """A session record: a user line, then one assistant line per (input, cache read, cache write) in turns; a
    turn "shown 163k" is the hook's earlier long-chat line, "compacted" a compaction. pad adds that many bytes of
    tool output before the last turn, as a long chat has."""
    p = os.path.join(tmp, name + ".jsonl")
    with open(p, "w") as f:
        f.write(line({"type": "user", "message": {"role": "user", "content": "hi"}}))
        for i, turn in enumerate(turns):
            if turn == "compacted":
                f.write(line({"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "auto"}}))
                continue
            if isinstance(turn, str):
                f.write(line({"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "UserPromptSubmit",
                              "content": "Flow (…)\nThis chat already holds about %s tokens, and every turn re-reads all "
                                         "of it." % turn.split()[1]}}))
                continue
            inp, read, write = turn
            if pad and i == len(turns) - 1:
                f.write(line({"type": "user", "message": {"role": "user", "content": "x" * pad}}))
            f.write(line({"type": "assistant", "message": {"role": "assistant", "content": [], "usage": {
                "input_tokens": inp, "cache_read_input_tokens": read, "cache_creation_input_tokens": write,
                "output_tokens": 50}}}))
    return p


def run(path, prompt="make the next banner"):
    r = subprocess.run([sys.executable, HOOK], input=json.dumps({"prompt": prompt, "cwd": tmp,
                                                                 "transcript_path": path}),
                       capture_output=True, text=True)
    return r.returncode, r.stdout


code, out = run(record("long", [(10, 90000, 1000), (12, 160000, 3000)]))
check("a 163k chat: the hook exits 0", code, 0)
check("a 163k chat gets the long-chat line with its size", ("163k tokens" in out, "log.md" in out), (True, True))
check("the flow line still comes first", out.startswith("Flow"), True)
code, out = run(record("short", [(10, 40000, 500)]))
check("a 40k chat gets no long-chat line", "tokens, and every turn" in out, False)
code, out = run(record("under", [(10, 147000, 2000)]))
check("a 149k chat, just under the line, gets none", "tokens, and every turn" in out, False)
code, out = run(record("at", [(0, 150000, 0)]))
check("a chat at exactly 150k gets it", "150k tokens" in out, True)
code, out = run(record("earlier-long", [(10, 190000, 0), (10, 30000, 2000)]))
check("only the last turn counts (compacted back to 32k): no line", "tokens, and every turn" in out, False)
code, out = run(record("padded", [(10, 50000, 0), (10, 175000, 0)], pad=3000000))
check("a record bigger than the tail read still finds the last turn", "175k tokens" in out, True)
code, out = run(record("again", [(10, 160000, 3000), "shown 163k", (10, 188000, 2000)]))
check("after the line at 163k, a 190k chat gets none", "tokens, and every turn" in out, False)
code, out = run(record("step", [(10, 160000, 3000), "shown 163k", (10, 188000, 2000), (10, 199000, 2000)]))
check("at 201k, the next 50k step, it comes again", "201k tokens" in out, True)
code, out = run(record("dip", [(10, 160000, 3000), "shown 163k", (10, 140000, 0), (10, 170000, 0)]))
check("a dip under 150k without a compaction starts nothing over", "tokens, and every turn" in out, False)
code, out = run(record("compacted", [(10, 205000, 5000), "shown 210k", "compacted", (10, 40000, 0), (10, 155000, 0)]))
check("after a compaction it comes again at 150k", "155k tokens" in out, True)
code, out = run(record("notyped", [(10, 205000, 0)]), "<task-notification>\n<task-id>b1</task-id>")
check("a task notification in a 205k chat gets no line", (code, out), (0, ""))
code, out = run(os.path.join(tmp, "none.jsonl"))
check("no record: exit 0 and no line", (code, "tokens, and every turn" in out), (0, False))
p = os.path.join(tmp, "nousage.jsonl")
with open(p, "w") as f:
    f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "hi"}}) + "\n")
code, out = run(p)
check("no usage yet: exit 0 and no line", (code, "tokens, and every turn" in out), (0, False))

shutil.rmtree(tmp, ignore_errors=True)
print("\n%d failed: %s" % (len(failures), "; ".join(failures)) if failures else "\nall passed")
sys.exit(1 if failures else 0)

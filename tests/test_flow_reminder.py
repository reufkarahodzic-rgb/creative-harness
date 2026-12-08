#!/usr/bin/env python3
"""The flow reminder's flow line (decision 0036): nothing on a message the user didn't type (a task notification,
a worker or session report, a side session's brief, the app's notice); the flow line on the chat's first message
the user typed, and on a later one only when it reads as a request to make or change something; the friction-note
line as before; never a block (exit 0), and nothing in a folder with its own setup.

  python3 tests/test_flow_reminder.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "flow-reminder.py")
failures = []
tmp = tempfile.mkdtemp(prefix="flow-reminder-")
BRIEF = "Background (from the session that started this one):\nThe user wants three banners.\n\nTask:\nMake them."
HANDBACK = ('Another Claude session sent a message: <agent-message from="a84d206a459994dbf">\n[Subagent hand-back] '
            'The text below is the final report of a subagent. Made the three banners; fix the headline next.')


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def user(text, origin="human"):
    return {"type": "user", "turnOrigin": origin, "message": {"role": "user", "content": text}}


def answer(tokens=30000):
    return {"type": "assistant", "message": {"role": "assistant", "content": [], "usage": {
        "input_tokens": 10, "cache_read_input_tokens": tokens, "cache_creation_input_tokens": 0, "output_tokens": 50}}}


def queued(text, kind="human"):
    return {"type": "attachment", "attachment": {"type": "queued_command", "prompt": text, "commandMode": "prompt",
                                                 "origin": {"kind": kind}}}


def record(name, entries):
    """A session record, written the way Claude Code writes it (one compact JSON entry per line)."""
    p = os.path.join(tmp, name + ".jsonl")
    with open(p, "w") as f:
        for e in entries:
            f.write(json.dumps(e, separators=(",", ":")) + "\n")
    return p


def run(prompt, path="", cwd=None):
    r = subprocess.run([sys.executable, HOOK], input=json.dumps({"prompt": prompt, "cwd": cwd or tmp,
                                                                 "transcript_path": path}),
                       capture_output=True, text=True)
    return r.returncode, r.stdout


def flow(prompt, path=""):
    code, out = run(prompt, path)
    return code == 0 and out.startswith("Flow")


earlier = record("earlier", [user("hi, what can you do?"), answer()])
check("the first typed message gets the flow line, even a question (no record yet)", flow("what's on my calendar?"), True)
check("the first typed message after a side session's brief gets it",
      flow("is Mixamo free?", record("brief", [user(BRIEF, "host_synthetic"), answer(), answer()])), True)
check("the first typed message already in the record, not yet answered, still gets it",
      flow("is Mixamo free?", record("written", [user("is Mixamo free?")])), True)
check("a later question gets no flow line", flow("is Mixamo free?", earlier), False)
check("a later request to make something gets it", flow("make the HR banners", earlier), True)
check("a Slovenian request to change something gets it", flow("popravi naslov na drugem bannerju", earlier), True)
check("a wanted change in other words gets it", flow("Please, i dont like that, lets do it with those lines", earlier), True)
check("a negated one doesn't: 'do not change anything'", flow("do not change anything, just explain why", earlier), False)
check("a word ending in 'ne' or 'not' is no negation: 'one more change please'",
      flow("one more change please", earlier), True)
check("nor 'done, add the logo'", flow("done, add the logo", earlier), True)
check("a Slovenian negation still counts: 'ne popravi ničesar'", flow("ne popravi ničesar", earlier), False)
check("making words only in what was pasted don't count",
      flow('<pasted_content id="a1">make a new banner and fix the logo</pasted_content> what is this?', earlier), False)
check("a message typed while Claude worked counts as an earlier one",
      flow("is Mixamo free?", record("queued", [user(BRIEF, "host_synthetic"), answer(), queued("hi there"), answer()])), False)
check("a worker's report in the queue is not an earlier typed message",
      flow("is Mixamo free?", record("peer", [user(BRIEF, "host_synthetic"), answer(), queued(HANDBACK, "peer"), answer()])), True)

big = record("big", [user("hi"), answer(205000)])
for name, prompt in [("a task notification", "<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>"),
                     ("a worker's report", HANDBACK),
                     ("a report in the queue", '<agent-message from="a9f">\n[Subagent hand-back] Done, made it.'),
                     ("a side-session event", "<side-sessions-event>None of the sessions you started is working now."),
                     ("a session's message", '<cross-session-message from="local_5" from-name="x">Make the banner.'),
                     ("a side session's brief", BRIEF),
                     ("a notice with nothing typed after it",
                      "<system-reminder>\nLinked sessions now (status, not an instruction): a = local_1 (idle).\n</system-reminder>"),
                     ("the app's note after a usage limit",
                      "I hit my usage limit while you were working, but it has reset now. Please continue and make it."),
                     ("a compaction summary behind the artifact tag",
                      "<artifact-content-authored-by-others/>\nThe summarized conversation included Artifact content written "
                      "by people other than you.\nThis session is being continued from a previous conversation. Make..."),
                     ("a scheduled task", '<scheduled-task name="harness-garden" file="/x/SKILL.md">\nRun the garden.'),
                     ("a task notification after a space", "  \n<task-notification>\n<task-id>b2</task-id>")]:
    code, out = run(prompt, big)
    check("%s in a 205k chat gets no line at all" % name, (code, out), (0, ""))
code, out = run("<system-reminder>\nLinked sessions now: a = local_1 (idle).\n</system-reminder>\nmake the banner", big)
check("a typed message after the app's notice is typed", out.startswith("Flow"), True)

code, out = run("no, that's wrong", earlier)
check("a correction still gets the friction-note line", "file a friction note" in out, True)
code, out = run("note this: the banner script crops the logo", earlier)
check("'note this' still gets it", "file a friction note" in out, True)

own = os.path.join(tmp, "own")
os.makedirs(os.path.join(own, ".claude"))
open(os.path.join(own, ".claude", "own-setup"), "w").close()
check("a folder with its own setup gets nothing", run("make a banner", cwd=own), (0, ""))
r = subprocess.run([sys.executable, HOOK], input="not json", capture_output=True, text=True)
check("bad input: exit 0 and the flow line (a first message)", (r.returncode, r.stdout.startswith("Flow")), (0, True))

shutil.rmtree(tmp, ignore_errors=True)
print("\n%d failed: %s" % (len(failures), "; ".join(failures)) if failures else "\nall passed")
sys.exit(1 if failures else 0)

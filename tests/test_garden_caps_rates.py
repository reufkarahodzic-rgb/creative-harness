#!/usr/bin/env python3
"""Checks the gardener's caps and rates (decision 0028) on made-up session records:
- weekly, each agent's start cost against its cap in caps.json: an agent over its cap with the piece that grew named,
  a run over by its brief's estimate only left out, a lower cap proposed, and the last pack's run used when the week
  has none under the cap;
- weekly, the gates' own events: card blocks, grill asks and QC give-ups;
- monthly, the rule-following counter: card, grill and QC rates against their targets, a rate under target, the grill
  sample and its score, and nothing written outside the garden folder;
- what the QC rate counts as a QC run: qc.py and render_check.py (it runs qc.py), not a read of either.

  python3 tests/test_garden_caps_rates.py
"""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "garden", "scripts", "garden.py")
TODAY = datetime.date.today()
YESTERDAY = (TODAY - datetime.timedelta(days=1)).isoformat()
checks = []


def iso(minutes_ago):
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - minutes_ago * 60))


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n")  # compact, as the app writes


def make_repo(home):
    repo = os.path.join(home, "creative-harness")
    os.makedirs(os.path.join(repo, "agents"))
    os.makedirs(os.path.join(repo, "skills", "models", "cards"))
    with open(os.path.join(repo, "check.py"), "w") as f:
        f.write('print("check: 0 fail, 0 warn · CLAUDE.md 2480 characters · 2 skills · listing ~900 chars")\n')
    caps = {"start_cost": {"about": "made up", **{a: {"cap": c, "set": YESTERDAY, "reason": "test",
                                                      "readings": [{"date": YESTERDAY, "tokens": c - 500}]}
                                                  for a, c in (("lead", 64000), ("shot-maker", 12000),
                                                               ("researcher", 9000), ("blind-reader", 9000))}}}
    with open(os.path.join(repo, "caps.json"), "w") as f:
        json.dump(caps, f)
    with open(os.path.join(repo, "agents", "shot-maker.md"), "w") as f:
        f.write("---\nname: shot-maker\ntools: Read\n---\n\nYou make one shot. Open the model's card before any paid call.\n")
    for card, ids in (("kling-4.0", "`kling-40` (Magnific)"), ("gpt-image-2", "`gpt-2` (Magnific)")):
        with open(os.path.join(repo, "skills", "models", "cards", card + ".md"), "w") as f:
            f.write("# %s\n\nModel ids: %s\n" % (card, ids))
    return repo


# --- weekly: start cost and the gates' events ---------------------------------------------------------------------

TOOL = {"name": "Read", "description": "Reads a file.", "input_schema": {"type": "object"}}
BIG_TOOL = {"name": "mcp__x__video_generate", "description": "Makes a video. " * 200, "input_schema": {"type": "object"}}


def worker_run(proj, session, agent_id, kind, brief, tokens, tools=(TOOL,), memory="- [Fact](f.md) — about the user",
               minutes_ago=30):
    base = os.path.join(proj, session, "subagents", "agent-" + agent_id)
    rows = [
        {"type": "user", "timestamp": iso(minutes_ago), "cwd": "/home/example/Projects/example project",
         "message": {"role": "user", "content": brief}},
        {"type": "attachment", "attachment": {"type": "deferred_tools_delta", "addedLines": ["WebFetch"]}},
        {"type": "attachment", "attachment": {"type": "instructions", "files": [
            {"path": "/home/example/.claude/CLAUDE.md", "type": "User", "content": "# How we work\n" * 20},
            {"path": "/home/example/.claude/projects/p/memory/MEMORY.md", "type": "AutoMem", "content": memory}]}},
        {"type": "attachment", "attachment": {"type": "prompt_snapshot", "systemPrompt": [
            "You are Claude Code.", "You make one shot. Open the model's card before any paid call.\nNotes: app text"]}},
        {"type": "api-request-shape", "shape": {"system": [], "tools": list(tools)}},
        {"type": "assistant", "timestamp": iso(minutes_ago - 1), "message": {"role": "assistant", "content": [
            {"type": "text", "text": "READY"}], "usage": {"input_tokens": 2, "cache_creation_input_tokens": tokens - 2,
                                                          "cache_read_input_tokens": 0}}},
    ]
    write_jsonl(base + ".jsonl", rows)
    with open(base + ".meta.json", "w") as f:
        json.dump({"agentType": kind}, f)
    return base


def weekly():
    home = tempfile.mkdtemp(prefix="garden-caps-")
    repo = make_repo(home)
    proj = os.path.join(home, ".claude", "projects", "-Users-x-Desktop-example")
    # shot-maker: one run under its cap, one over because a tool now loads in full
    a = worker_run(proj, "s1", "aaaa1111", "shot-maker", "x" * 99, 11000)
    worker_run(proj, "s1", "bbbb2222", "shot-maker", "x" * 99, 13000, tools=(TOOL, BIG_TOOL))
    # researcher: one run under, one "over" only because its long brief tokenizes denser than 3.3 characters a token
    worker_run(proj, "s1", "cccc3333", "researcher", "y" * 99, 8900)
    worker_run(proj, "s1", "dddd4444", "researcher", "y" * 990, 9300)
    # blind-reader: 28% under its cap
    worker_run(proj, "s1", "eeee5555", "blind-reader", "z" * 99, 6500)
    # a lead opened by another session: listed apart, not judged
    write_jsonl(os.path.join(proj, "s2.jsonl"), [
        {"type": "agent-setting", "agentSetting": "lead"},
        {"type": "user", "timestamp": iso(20), "cwd": "/home/example/Projects/example project", "message": {
            "role": "user", "content": "Background (from the session that started this one): Linked sessions now: x"}},
        {"type": "assistant", "timestamp": iso(19), "message": {"role": "assistant", "content": [], "usage": {
            "input_tokens": 70000}}}])
    gate = os.path.join(home, ".claude", "harness", "gate-events.jsonl")
    now = datetime.datetime.now().astimezone()
    old = (now - datetime.timedelta(days=10)).isoformat(timespec="seconds")
    day = now.isoformat(timespec="seconds")
    events = [
        {"date": day, "gate": "money", "event": "no-card-read", "session": "g1", "agent": "w1", "agent_type": "shot-maker",
         "tool": "images_generate", "project": "/home/example/Projects/example project", "models": ["gpt-2"]},
        {"date": day, "gate": "money", "event": "no-card-read", "session": "g1", "agent": "w1", "agent_type": "shot-maker",
         "tool": "images_generate", "project": "/home/example/Projects/example project", "models": ["gpt-2"]},
        {"date": day, "gate": "money", "event": "no-model", "session": "g2", "agent": "w2", "agent_type": "shot-maker",
         "tool": "images_depth_map", "project": "/home/example/Projects/example project", "blocked": True, "shape": ["a"]},
        {"date": day, "gate": "money", "event": "no-model", "session": "g2", "agent": "w2", "agent_type": "shot-maker",
         "tool": "image_metadata", "project": "/home/example/Projects/example project", "blocked": False, "shape": ["b"]},
        {"date": day, "gate": "grill", "event": "ask", "session": "g1", "jobs": ["a"], "step": "starting a shot-maker",
         "project": "/home/example/Projects/example project"},
        {"date": day, "gate": "grill", "event": "ask", "session": "g1", "jobs": ["a"], "step": "starting a shot-maker",
         "project": "/home/example/Projects/example project"},
        {"date": day, "gate": "grill", "event": "ask", "session": "g3", "jobs": ["b"], "step": "a write into out/",
         "project": "/home/example/Projects/example project"},
        {"date": day, "gate": "qc", "event": "give-up", "session": "g4", "agent": "lead", "agent_type": "lead",
         "project": "/home/example/Projects/example project", "jobs": ["a"], "outputs": ["jobs/a/out/1.mp4", "jobs/a/out/2.mp4"]},
        {"date": day, "gate": "qc", "event": "give-up", "session": "g4", "agent": "lead", "agent_type": "lead",
         "project": "/home/example/Projects/example project", "jobs": ["a"], "outputs": ["jobs/a/out/1.mp4"]},
        {"date": old, "gate": "qc", "event": "give-up", "session": "g0", "agent": "lead", "agent_type": "lead",
         "project": "/home/example/Projects/example project", "jobs": ["z"], "outputs": ["jobs/z/out/1.mp4"]},
    ]
    write_jsonl(gate, events)
    env = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo)
    p = subprocess.run([sys.executable, SCRIPT, "evidence"], capture_output=True, text=True, env=env)
    path = p.stdout.strip()
    if p.returncode != 0 or not os.path.isfile(path):
        checks.append(("evidence runs: " + p.stderr[-300:], False))
        return
    pack = open(path).read()
    checks.extend([
        ("each agent's start cost beside its cap", "| shot-maker | 12,000 | 2 | 11,000 | 13,000 | 1 |" in pack),
        ("an agent over its cap is named", "**shot-maker**: 1 of 2 runs over 12,000" in pack),
        ("the piece that grew is named, with the tool", "**tools** +" in pack and "+mcp__x__video_generate" in pack),
        ("over by the brief's estimate only is no item", "Over by the brief's estimate only" in pack
         and "researcher 9,030" in pack and "**researcher**:" not in pack),
        ("10% or more under proposes the lower cap", "**blind-reader**: lowest 6,500" in pack
         and "propose the cap 7,000" in pack),
        ("a cap within 10% proposes nothing", "propose the cap 12,000" not in pack and "propose the cap 9,000" not in pack),
        ("a lead opened by another session is not judged", "1 leads opened by another session" in pack
         and "| lead |" not in pack.split("## Context size per run")[0]),
        ("card blocks counted", "**Card blocks: 3** in 2 sessions" in pack and "×2" in pack),
        ("grill asks counted", "**Grill asks: 3** in 2 sessions" in pack),
        ("QC give-ups counted, older ones left out", "**QC give-ups: 2** in 1 sessions" in pack and "job z" not in pack),
        ("a call passed without a model is listed apart", "passed without reading a model: 1" in pack),
        ("the monthly rates are due", "Due this week" in pack),
    ])
    hist = json.load(open(os.path.join(home, ".claude", "garden", "history.json")))
    checks.append(("the lowest run under the cap is kept for the next pack",
                   hist[-1].get("start_cost", {}).get("shot-maker", {}).get("net") == 11000))
    # Next week: no shot-maker run under its cap, so the over run is set against the last pack's.
    for ext in (".jsonl", ".meta.json"):
        os.remove(a + ext)
    again = open(subprocess.run([sys.executable, SCRIPT, "evidence"], capture_output=True, text=True,
                                env=env).stdout.strip()).read()
    checks.append(("with no run under the cap, the last pack's run is the comparison",
                   "the last pack's lowest run 11,000" in again and "+mcp__x__video_generate" in again))


# --- monthly: the rule-following counter ---------------------------------------------------------------------------

CWD = "/home/example/Projects/example project"


def ev(kind, minutes_ago, **kw):
    return dict({"type": kind, "timestamp": iso(minutes_ago), "cwd": CWD}, **kw)


def typed(text, m):
    return ev("user", m, message={"role": "user", "content": text})


def call(i, name, inp, m):
    return ev("assistant", m, message={"role": "assistant", "content": [
        {"type": "tool_use", "id": i, "name": name, "input": inp}]})


def done(i, m, text="ok"):
    return ev("user", m, message={"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": i, "content": [{"type": "text", "text": text}]}]})


def session(proj, sid, lead, worker):
    write_jsonl(os.path.join(proj, sid + ".jsonl"), lead)
    write_jsonl(os.path.join(proj, sid, "subagents", "agent-w1.jsonl"), worker)
    with open(os.path.join(proj, sid, "subagents", "agent-w1.meta.json"), "w") as f:
        json.dump({"agentType": "shot-maker"}, f)


def tree(*roots):
    out = {}
    for root in roots:
        for d, _, files in os.walk(root):
            for n in files:
                p = os.path.join(d, n)
                out[p] = os.path.getmtime(p)
    return out


def monthly():
    home = tempfile.mkdtemp(prefix="garden-rates-")
    repo = make_repo(home)
    proj = os.path.join(home, ".claude", "projects", "-Users-x-Desktop-example")
    out = CWD + "/jobs/a/out/still.png"
    video = {"model": "kling-40", "prompt": "p"}
    # r1: no grill, a worker's paid call with no card opened, an output with no QC after it
    session(proj, "r1aaaaaa", [
        typed("Make a new ad for the phone sale", 300),
        call("t1", "Agent", {"subagent_type": "shot-maker", "prompt": "Make shot 1 for jobs/a/"}, 299),
        call("t2", "Write", {"file_path": out, "content": "x"}, 290),
    ], [typed("Make shot 1 for jobs/a/", 298),
        call("w1", "mcp__claude_ai_Magnific__video_generate", video, 297), done("w1", 296)])
    # r2: grill answered, the worker opens the card first, QC after the last output
    session(proj, "r2bbbbbb", [
        typed("Make a new ad for the watch sale", 200),
        call("t1", "Skill", {"skill": "grill-me"}, 199), done("t1", 199),
        typed("1 yes 2 no", 198),
        call("t2", "Agent", {"subagent_type": "shot-maker", "prompt": "Make shot 1 for jobs/b/"}, 197),
        call("t3", "Write", {"file_path": CWD + "/jobs/b/out/still.png", "content": "x"}, 190),
        call("t4", "Bash", {"command": "python3 ~/.claude/skills/qc/scripts/qc.py image jobs/b/out/still.png"}, 189),
        done("t4", 188),
    ], [typed("Make shot 1 for jobs/b/", 196),
        call("w0", "Read", {"file_path": "/home/example/.claude/skills/models/cards/kling-4.0.md"}, 195), done("w0", 195),
        call("w1", "mcp__claude_ai_Magnific__video_generate", video, 194), done("w1", 193)])
    env = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo)
    before = tree(home)
    p = subprocess.run([sys.executable, SCRIPT, "rates"], capture_output=True, text=True, env=env)
    path = p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
    if p.returncode != 0 or not os.path.isfile(path):
        checks.append(("rates runs: " + p.stderr[-300:], False))
        return
    text = open(path).read()
    after = tree(home)
    changed = [f for f in after if before.get(f) != after[f]]
    garden = os.path.join(home, ".claude", "garden")
    checks.extend([
        ("the card rate per agent and model", "| Card before a paid call (each agent's first call of each model) | 1 | 1 | 0 | 50% | 100% |" in text),
        ("the QC rate", "| QC after the last write to a job's out/ (sessions) | 1 | 1 | 0 | 50% | 100% |" in text),
        ("a rate under target is named", "**card 50%, under its 100% target**" in text
         and "**qc 50%, under its 100% target**" in text),
        ("the card break names agent, tool and model", "r1aaaaaa · shot-maker · video_generate `kling-40` (card: cards/kling-4.0)" in text),
        ("the QC break names the job", "r1aaaaaa · last output by lead (write) · job `a`" in text),
        ("the grill sample lists both job sessions", "| r1aaaaaa |" in text and "| r2bbbbbb |" in text
         and "| broke |" in text and "| followed |" in text),
        ("the rates file names no message text", "phone sale" not in text and "watch sale" not in text),
        ("the counter writes only in the garden folder", changed and all(f.startswith(garden + os.sep) for f in changed)),
    ])
    s = subprocess.run([sys.executable, SCRIPT, "grill-rate"], capture_output=True, text=True, env=env)
    checks.append(("grill-rate waits for the labels", s.returncode != 0 and "2 sessions" in s.stderr))
    with open(path, "w") as f:
        f.write(text.replace("by lead |  |", "by lead | broke |", 1).replace("by lead |  |", "by lead | followed |", 1))
    s = subprocess.run([sys.executable, SCRIPT, "grill-rate"], capture_output=True, text=True, env=env)
    checks.append(("a grill rate under target is named", s.returncode == 0 and "grill 50%" in s.stdout
                   and "under its 95% target" in s.stdout))
    p = subprocess.run([sys.executable, SCRIPT, "evidence"], capture_output=True, text=True, env=env)
    pack = open(p.stdout.strip()).read() if p.returncode == 0 else ""
    checks.append(("the weekly pack shows the last rates and when they are next due",
                   "card 50%, QC 50%, grill 50% on the labelled sample" in pack and "Next due" in pack))
    t = subprocess.run([sys.executable, SCRIPT, "timeline", "r1aaaaaa"], capture_output=True, text=True, env=env)
    checks.append(("timeline shows a session's order", "spawn" in t.stdout and "video_generate" in t.stdout))


def qc_runs():
    sys.path.insert(0, os.path.dirname(SCRIPT))
    import records
    kinds = lambda cmd: [e["kind"] for e in records.tool_events("Bash", {"command": cmd}, iso(1), "lead", "", "/x", "t1")]
    checks.extend([
        ("qc.py is a QC run", "qc" in kinds("python3 ~/.claude/skills/qc/scripts/qc.py out/a_v2.mp4 --preset meta-reels")),
        ("render_check.py is a QC run (garden G4)", "qc" in kinds(
            "python3 ~/.claude/skills/qc/scripts/render_check.py out/x_v8_9x16.mp4 --preset vertical-all "
            "-- npx hyperframes render -o out/x_v8_9x16.mp4")),
        ("a direct run of render_check.py is too", "qc" in kinds("~/.claude/skills/qc/scripts/render_check.py out/x.mp4 -- 'r'")),
        ("reading render_check.py is not", "qc" not in kinds("cat ~/.claude/skills/qc/scripts/render_check.py")),
    ])


if __name__ == "__main__":
    weekly()
    monthly()
    qc_runs()
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    print("%d/%d garden caps and rates checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)

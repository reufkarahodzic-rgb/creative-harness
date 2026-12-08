"""Unit tests for grill-check.py (the flow's grill, checked before the lead's first making step for a job),
against a throwaway project with made-up job folders and made-up session records.

Run: python3 ~/creative-harness/tests/test_grill_check.py   (about 3 s)
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "grill-check.py")
home = tempfile.mkdtemp(prefix="grill-check-home-")
state = tempfile.mkdtemp(prefix="grill-check-state-")
project = tempfile.mkdtemp(prefix="grill-check-test-")
jobs = os.path.join(project, "jobs")
env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
env.update(HARNESS_HOME=home, TMPDIR=state)
GATES = os.path.join(home, ".claude", "harness", "gate-events.jsonl")
failures = []


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def write(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def job(slug, log=None):
    os.makedirs(os.path.join(jobs, slug, "out"), exist_ok=True)
    if log is not None:
        write(os.path.join(jobs, slug, "log.md"), log)


class Session:
    """A made-up session: its id and a record the hook reads the user's answers from."""

    def __init__(self, record=True):
        self.id = uuid.uuid4().hex
        self.record = os.path.join(project, "s-%s.jsonl" % self.id[:8]) if record else None
        if record:
            write(self.record, json.dumps({"type": "user", "message": {"role": "user", "content": "make it"}}) + "\n")

    def answer(self, call, decision):
        """The user's answer on an asked call, as the app records it with the call's result."""
        entry = {"type": "user", "permissionDecision": {"decision": decision, "source": "user_temporary"},
                 "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call,
                                                          "content": "done" if decision == "accept" else
                                                          "The user doesn't want to proceed with this tool use.",
                                                          "is_error": decision == "reject"}]}}
        with open(self.record, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def call(self, tool, inp, worker=None, cwd=None):
        """Run the hook on one tool call; returns (asked, output, call id)."""
        call = "toolu_" + uuid.uuid4().hex[:12]
        data = {"session_id": self.id, "transcript_path": self.record, "cwd": cwd or project,
                "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp, "tool_use_id": call,
                "permission_mode": "auto"}
        if worker:
            data.update(agent_id=uuid.uuid4().hex[:16], agent_type=worker)
        p = subprocess.run([sys.executable, HOOK], input=json.dumps(data), capture_output=True, text=True, env=env)
        out = json.loads(p.stdout) if p.stdout.strip() else {}
        hso = out.get("hookSpecificOutput", {})
        return (p.returncode, hso.get("permissionDecision")) == (0, "ask"), hso, call


def maker(kind, brief):
    return {"subagent_type": kind, "description": "make shots", "prompt": brief}


def bash(command):
    return {"command": command, "description": "test"}


def asks(n0):
    try:
        with open(GATES, encoding="utf-8") as f:
            return [json.loads(l) for l in f.read().splitlines()[n0:]]
    except OSError:
        return []


GRILL = "# Log\n\n## Handoff: 2026-11-30 09:40, grill\n- Approved: the round, by the user\n- Next: options\n"
job("new-job", "# Log\n\nStarted.\n")
job("grilled", GRILL)
job("small-fix", "## Handoff: 2026-11-30 10:05, grill (short flow)\n- Approved: one round\n- Next: the fix\n")
job("later-only", "## Handoff: 2026-11-28 16:00, green light\n- Approved: brief and budget\n")
job("no-log")
BRIEF = "Brand: Brand A. Objective: shot 3. Inputs: jobs/%s/brief.md. Output: jobs/%s/raw/s03/."

# --- The ticket's four tests ---
s = Session()
asked, out, first = s.call("Agent", maker("shot-maker", BRIEF % ("new-job", "new-job")))
check("1. shot-maker for a job with no grill handoff asks", asked, True)
reason = out.get("permissionDecisionReason", "")
check("   the question says what is missing", "jobs/new-job/log.md has no grill handoff" in reason, True)
check("   the question shows how the handoff is recorded",
      all(w in reason for w in ("## Handoff: <date> <time>, grill", "- Approved:", "- Next:", "job-folder.md")), True)
check("   the lead is told how to record it", "jobs/new-job/log.md" in out.get("additionalContext", ""), True)
check("2. shot-maker for a job with a grill handoff passes",
      s.call("Agent", maker("shot-maker", BRIEF % ("grilled", "grilled")))[0], False)
s.answer(first, "accept")
check("3. a second making step for the same job in the session passes",
      s.call("Agent", maker("shot-maker", BRIEF % ("new-job", "new-job")))[0], False)
check("   so does a write into its out/ after that",
      s.call("Write", {"file_path": os.path.join(jobs, "new-job", "out", "v1.png"), "content": "x"})[0], False)
w = Session()
check("4. a worker's own Write into out/ never asks",
      w.call("Write", {"file_path": os.path.join(jobs, "new-job", "out", "ed_v1.mp4")}, worker="editor")[0], False)
check("   nor its Bash render into out/",
      w.call("Bash", bash("npx hyperframes render . --output jobs/new-job/out/v1_9x16.mp4"), worker="editor")[0], False)
check("   nor a shot-maker's write into raw/ or out/",
      w.call("Edit", {"file_path": os.path.join(jobs, "no-log", "out", "x.md")}, worker="shot-maker")[0], False)

# --- Continuations and the flow's own exemptions pass ---
c = Session()
check("5. a continuation in a fresh session (grill handoff from an earlier one) passes",
      c.call("Write", {"file_path": os.path.join(jobs, "grilled", "out", "banner_v2_4x5.png")})[0], False)
check("   a round of notes on it (an editor started again) passes",
      c.call("Agent", maker("editor", "Notes 1-3 on jobs/grilled/out/film_v2.mp4; render v3 into jobs/grilled/out/"))[0],
      False)
check("6. a small job with the short flow's grill handoff passes",
      c.call("Bash", bash("cp /tmp/fixed.png jobs/small-fix/out/fix_v2.png"))[0], False)
check("7. the lead's own job files outside out/ never ask",
      [c.call("Write", {"file_path": os.path.join(jobs, "new-job", p)})[0]
       for p in ("log.md", "brief.md", "options/board.md", "raw/s01/take1.png", "selects/s01.png")],
      [False] * 5)
check("   looking at outputs never asks",
      [c.call("Bash", bash(cmd))[0] for cmd in (
          "ls -la jobs/new-job/out", "ffprobe jobs/new-job/out/render_v1.mp4",
          "python3 ~/.claude/skills/qc/scripts/qc.py jobs/new-job/out/v1.mp4",
          "ffmpeg -i jobs/new-job/out/v1.mp4 -vf fps=1 jobs/new-job/qc/frames/%03d.png",
          "mkdir -p jobs/new-job/out/v2")],
      [False] * 5)
check("   researchers, helpers and other non-making workers never ask",
      [c.call("Agent", maker(k, BRIEF % ("new-job", "new-job")))[0]
       for k in ("researcher", "helper", "general-purpose", "reviewer-brief", "blind-reader")],
      [False] * 5)

# --- What asks ---
check("8. only the grill's handoff counts: a job with a later handoff alone asks",
      Session().call("Agent", maker("concept-maker", "Option 2 for jobs/later-only/options/"))[0], True)
asked, out, _ = Session().call("Agent", maker("designer", "Lay out jobs/no-log/out/banner in Figma"))
check("9. a job with no log.md asks, and says so", (asked, "jobs/no-log has no log.md" in
                                                     out.get("permissionDecisionReason", "")), (True, True))
asked, out, _ = Session().call("Agent", maker("shot-maker", "Make a hero still of the phone on marble."))
check("10. a maker whose brief names no job folder asks",
      (asked, "names no job folder" in out.get("permissionDecisionReason", "")), (True, True))
writes = {
    "Write": ("Write", {"file_path": os.path.join(jobs, "new-job", "out", "a.png")}),
    "Edit (relative path)": ("Edit", {"file_path": "jobs/new-job/out/copy.md"}),
    "redirect": ("Bash", bash("echo 'Kupi zdaj' > jobs/new-job/out/copy_v1.txt")),
    "cp": ("Bash", bash("cp /tmp/render.mp4 jobs/new-job/out/film_v1_9x16.mp4")),
    "ffmpeg output": ("Bash", bash("ffmpeg -y -i jobs/new-job/selects/s01.mp4 -c:v libx264 jobs/new-job/out/v1.mp4")),
    "render --output": ("Bash", bash("npx hyperframes render jobs/new-job/hf --output jobs/new-job/out/v1.mp4")),
    "remotion render": ("Bash", bash("npx remotion render src/index.ts Main jobs/new-job/out/v1.mp4")),
    "a render script": ("Bash", bash('python3 render_all.py Owner "jobs/new-job/out/_fmt-draft" 2>&1 | tail -3')),
    "cd, then a relative out/": ("Bash", bash("cd jobs/new-job && cp ../../tmp.png out/a.png")),
    "a variable": ("Bash", bash("J=jobs/new-job; cp /tmp/a.png $J/out/a_v1.png")),
    "a heredoc that saves": ("Bash", bash("python3 - <<'EOF'\nfrom PIL import Image\nim = Image.new('RGB', (9, 9))\n"
                                          "im.save('jobs/new-job/out/b.png')\nEOF")),
}
check("11. each way of writing into out/ asks the lead", {k: Session().call(*v)[0] for k, v in writes.items()},
      dict.fromkeys(writes, True))
asked, out, _ = Session().call("Agent", maker("shot-maker", "Inputs: jobs/grilled/selects/. Output: jobs/new-job/raw/."))
check("12. a brief naming two jobs asks only about the one without a handoff",
      (asked, "new-job" in out.get("permissionDecisionReason", ""), "grilled" in out.get("permissionDecisionReason", "")),
      (True, True, False))
spellings = {  # as real logs on this Mac write them, 2026-11-09 to 11-30
    "## Handoff: 2026-11-11, grill": False, "## Handoff, 2026-11-11 (grill)": False,
    "## Handoff: 2026-11-12, grill (questions asked)": False, "### Handoff: 2026-11-30 9.40, Grill": False,
    "## Handoff: 2026-11-30, final review (grill skipped)": True, "## Handoff: 2026-11-30, option pick": True}
for i, heading in enumerate(spellings):
    job("spelling-%d" % i, "# Log\n\n%s\n- Next: make\n" % heading)
check("12b. the grill's handoff is found as real logs spell it; another stop's is not",
      {h: Session().call("Write", {"file_path": "jobs/spelling-%d/out/a.png" % i})[0] for i, h in enumerate(spellings)},
      spellings)

# --- Once per job per session, after the user's yes ---
r = Session()
_, _, t1 = r.call("Agent", maker("editor", BRIEF % ("new-job", "new-job")))
r.answer(t1, "reject")
check("13. after the user refuses, the next making step asks again",
      r.call("Agent", maker("editor", BRIEF % ("new-job", "new-job")))[0], True)
b = Session()
batch = [b.call("Agent", maker("shot-maker", BRIEF % ("new-job", "new-job"))) for _ in range(3)]
check("14. steps started together, before any has gone through, are each asked", [x[0] for x in batch], [True] * 3)
b.answer(batch[0][2], "accept")
check("    once one has gone through, the job is clear for the session",
      b.call("Bash", bash("cp /tmp/x.png jobs/new-job/out/x.png"))[0], False)
check("    another session is asked again", Session().call("Write", {"file_path": "jobs/new-job/out/x.png"})[0], True)
n = Session(record=False)
check("15. without a session record: asked once, then the job is clear",
      [n.call("Write", {"file_path": "jobs/new-job/out/x.png"})[0] for _ in range(2)], [True, False])
g = Session()
g.call("Agent", maker("shot-maker", BRIEF % ("no-log", "no-log")))
write(os.path.join(jobs, "no-log", "log.md"), GRILL)
check("16. once the grill's handoff is written, making passes without an answer",
      g.call("Agent", maker("shot-maker", BRIEF % ("no-log", "no-log")))[0], False)
os.remove(os.path.join(jobs, "no-log", "log.md"))

# --- Each ask leaves a trace the gardener counts ---
before = len(asks(0))
t = Session()
_, _, tc = t.call("Write", {"file_path": os.path.join(jobs, "later-only", "out", "v1.png")})
t.call("Agent", maker("concept-maker", "Option 1, no folder named"))
t.call("Write", {"file_path": os.path.join(jobs, "grilled", "out", "v9.png")})
t.call("Agent", maker("editor", "Cut jobs/new-job/ and jobs/no-log/ into one film"))
lines = asks(before)
check("17. one line in the gates' shared log per question, none per pass", len(lines), 3)
check("    each line names the gate, session, jobs and why",
      [(l["gate"], l["event"], l["session"], l["agent"], l["jobs"], len(l["why"])) for l in lines],
      [("grill", "ask", t.id, "lead", ["later-only"], 1), ("grill", "ask", t.id, "lead", [], 1),
       ("grill", "ask", t.id, "lead", ["new-job", "no-log"], 2)])
check("    with a dated line", all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$", l["date"]) for l in lines), True)
check("    and the asked call, so the user's answer can be found", lines[0]["tool_use_id"] if lines else None, tc)

# --- Where it runs ---
plain = tempfile.mkdtemp(prefix="grill-check-plain-")
check("18. a folder without jobs/ is never checked",
      Session().call("Write", {"file_path": os.path.join(plain, "out", "x.png")}, cwd=plain)[0], False)
own = tempfile.mkdtemp(prefix="grill-check-own-")
write(os.path.join(own, ".claude", "own-setup"))
write(os.path.join(own, "jobs", "j", "log.md"), "no handoff")
check("19. a folder with its own setup is left alone",
      Session().call("Write", {"file_path": os.path.join(own, "jobs", "j", "out", "x.png")}, cwd=own)[0], False)
check("20. the working folder inside a job still finds the project",
      Session().call("Bash", bash("cp /tmp/a.png out/a.png"), cwd=os.path.join(jobs, "later-only"))[0], True)
p = subprocess.run([sys.executable, HOOK], input="not json", capture_output=True, text=True, env=env)
check("21. garbage input: exit 0, no question", (p.returncode, p.stdout.strip()), (0, ""))

if failures:
    print("\n%d failed: %s" % (len(failures), ", ".join(failures)))
    sys.exit(1)
print("\nall passed")

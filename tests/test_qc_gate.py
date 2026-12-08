"""Unit tests for qc-gate.py (the Stop and SubagentStop hook behind look before done) against a throwaway project
folder, with made-up session records only. Give-up lines go to a throwaway HARNESS_HOME, never ~/.claude.

Run: python3 ~/creative-harness/tests/test_qc_gate.py   (about a minute: the gate waits for fresh files to settle)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid

GATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "qc-gate.py")
QC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "qc", "scripts", "qc.py")
project = tempfile.mkdtemp(prefix="qc-gate-test-")
jobs = os.path.join(project, "jobs")
harness_home = tempfile.mkdtemp(prefix="qc-gate-home-")
events = os.path.join(harness_home, ".claude", "harness", "gate-events.jsonl")
env = dict({k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}, HARNESS_HOME=harness_home)
failures = []


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def write(path, data=b"x", mtime=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    if mtime:
        os.utime(path, (mtime, mtime))
    return path


def written(path):
    """When the test wrote `path` (its ctime, which a set-back mtime leaves alone). A call meant to own an output
    is dated to this, so no case hangs on how fast the test or the gate runs between the write and the record:
    the gate gives a call 2 s of slack, and on a loaded Mac two gate runs took longer (2026-11-30)."""
    return os.stat(path).st_ctime


def report(job, name, checked, fails=0, at=None):
    p = os.path.join(jobs, job, "qc", name, "report.json")
    write(p, json.dumps({"path": checked, "fails": fails}).encode())
    t = at or time.time() + 5
    os.utime(p, (t, t))


def transcript(*mentions, start=None):
    """A session transcript that started at `start` and made one tool call naming each of `mentions`."""
    p = os.path.join(project, "t-%s.jsonl" % uuid.uuid4().hex[:8])
    ts = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(start or time.time() - 600))
    lines = [{"type": "user", "timestamp": ts, "message": {"role": "user", "content": "hi"}}]
    for m in mentions:
        lines.append({"type": "assistant", "timestamp": ts, "message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "ls %s/out" % m}}]}})
    with open(p, "w") as f:
        f.write("\n".join(json.dumps(x) for x in lines) + "\n")
    return p


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + ".%03dZ" % int((t % 1) * 1000)


def record(calls, start=None, main=None, agent=None, blob=False):
    """A worker's record: started at `start`, then one tool call per (tool, input[, when it ran]) in `calls`,
    by default run now, each with its result a second later. A call meant to own an output is dated when the
    test wrote that output (written()); calls that only read or list are left at now. It sits
    where the app keeps it, <main record minus .jsonl>/subagents/agent-<id>.jsonl. blob=True adds the undated
    api-request-blob entry the app also writes, repeating the calls."""
    main = main or transcript()
    agent = agent or "a" + uuid.uuid4().hex[:16]
    p = os.path.join(main[:-len(".jsonl")], "subagents", "agent-%s.jsonl" % agent)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    lines = [{"type": "user", "timestamp": iso(start or time.time() - 600), "isSidechain": True, "agentId": agent,
              "message": {"role": "user", "content": "the lead's brief"}}]
    uses = []
    for i, call in enumerate(calls):
        at = call[2] if len(call) > 2 else time.time()
        use = {"type": "tool_use", "id": "toolu_%02d" % i, "name": call[0], "input": call[1]}
        uses.append(use)
        lines.append({"type": "assistant", "timestamp": iso(at), "isSidechain": True, "agentId": agent,
                      "message": {"role": "assistant", "content": [use]}})
        lines.append({"type": "user", "timestamp": iso(at + 1), "isSidechain": True, "agentId": agent,
                      "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": use["id"],
                                                               "content": "done"}]}})
    if blob:
        lines.append({"type": "api-request-blob", "agentId": agent, "hash": "x",
                      "message": {"role": "assistant", "content": uses}})
    with open(p, "w") as f:
        f.write("\n".join(json.dumps(x) for x in lines) + "\n")
    return {"main": main, "agent": agent, "path": p}


def lead_record(calls, start=None):
    """A lead's session record: started at `start`, then one tool call per (tool, input, when it ran, when its
    result came) in `calls`; a result time of None leaves the call without a result. The app answers a call
    with run_in_background at once, so such a call gets its result a second after it ran, like the real ones."""
    p = os.path.join(project, "t-%s.jsonl" % uuid.uuid4().hex[:8])
    lines = [{"type": "user", "timestamp": iso(start or time.time() - 600), "message": {"role": "user", "content": "hi"}}]
    for i, (tool, args, ran, came) in enumerate(calls):
        use = {"type": "tool_use", "id": "toolu_l%02d" % i, "name": tool, "input": args}
        lines.append({"type": "assistant", "timestamp": iso(ran), "message": {"role": "assistant", "content": [use]}})
        if came is not None:
            lines.append({"type": "user", "timestamp": iso(came), "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": use["id"], "content": "done"}]}})
    with open(p, "w") as f:
        f.write("\n".join(json.dumps(x) for x in lines) + "\n")
    return p


def worker(rec, kind, session=None, cwd=None, path=True):
    """The SubagentStop input the app sends when that worker stops (path=False: an empty agent_transcript_path)."""
    data = {"session_id": session or uuid.uuid4().hex, "transcript_path": rec["main"], "cwd": cwd or project,
            "hook_event_name": "SubagentStop", "stop_hook_active": False, "agent_id": rec["agent"],
            "agent_type": kind, "agent_transcript_path": rec["path"] if path else "",
            "last_assistant_message": "done"}
    p = subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True, env=env)
    return json.loads(p.stdout) if p.stdout.strip() else {}


def lines_logged():
    try:
        with open(events) as f:
            return [json.loads(x) for x in f if x.strip()]
    except OSError:
        return []


def gate(tpath, session=None, cwd=None):
    data = {"session_id": session or uuid.uuid4().hex, "transcript_path": tpath, "cwd": cwd or project,
            "hook_event_name": "Stop", "stop_hook_active": False}
    p = subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True, env=env)
    out = json.loads(p.stdout) if p.stdout.strip() else {}
    return p.returncode, out


def blocked(out):
    return out.get("decision") == "block"


os.makedirs(jobs)

# 1. A touched job with no outputs lets the stop through.
os.makedirs(os.path.join(jobs, "empty-job", "out"))
code, out = gate(transcript("jobs/empty-job"))
check("no outputs: stop goes through", (code, blocked(out)), (0, False))

# 2. A new image with no report blocks, naming the file and the command.
img = write(os.path.join(jobs, "job-a", "out", "v1", "ad_4x5.png"))
t = transcript("jobs/job-a")
code, out = gate(t)
check("unchecked image blocks", (code, blocked(out)), (0, True))
check("block names the file", "jobs/job-a/out/v1/ad_4x5.png" in out.get("reason", ""), True)
check("block names the command", "qc.py" in out.get("reason", ""), True)
check("block carries the look: a note, not a pass, and what a person checks (decision 0021)",
      ("not a pass" in out.get("reason", ""), "sound, music, delivery, taste" in out.get("reason", "")), (True, True))

# 3. A folder run written after the image covers it.
report("job-a", "v1", os.path.join(jobs, "job-a", "out", "v1"))
check("folder report covers its images", blocked(gate(t)[1]), False)

# 4. Saving the image again after the report needs a new run.
os.utime(img, (time.time() + 60, time.time() + 60))
check("image changed after its report blocks", blocked(gate(t)[1]), True)
report("job-a", "v1", os.path.join(jobs, "job-a", "out", "v1"), at=time.time() + 120)

# 5. A folder run doesn't cover a video; a file run does.
vid = write(os.path.join(jobs, "job-a", "out", "v1", "film_9x16.mp4"))
check("folder report leaves videos unchecked", blocked(gate(t)[1]), True)
report("job-a", "film_9x16", vid, at=time.time() + 120)
check("file report covers the video", blocked(gate(t)[1]), False)

# 5b. Attributes stamped seconds after a save belong to that save; a move long after it is a new change.
now = time.time()
saved = write(os.path.join(jobs, "job-f", "out", "export_4x5.png"), mtime=now - 5)
report("job-f", "export", saved, at=now - 3)
tf = transcript("jobs/job-f", start=now - 600)
check("ctime seconds after the save: still checked", blocked(gate(tf)[1]), False)
os.utime(saved, (now - 3600, now - 3600))
check("ctime long after the save (a move): unchecked", blocked(gate(tf)[1]), True)
shutil.rmtree(os.path.join(jobs, "job-f"))

# 6. Parked versions and qc output are not deliverables.
write(os.path.join(jobs, "job-a", "out", "_old", "ad_v0.png"))
write(os.path.join(jobs, "job-a", "out", "qc", "sheet.jpg"))
check("_ folders and qc/ are skipped", blocked(gate(t)[1]), False)

# 7. A job this session never named is another session's work.
write(os.path.join(jobs, "job-b", "out", "x.png"))
check("untouched job is ignored", blocked(gate(t)[1]), False)

# 8. A slug inside a longer slug doesn't count as a mention.
write(os.path.join(jobs, "deal", "out", "x.png"))
write(os.path.join(jobs, "deal-v2", "out", "x.png"))
code, out = gate(transcript("jobs/deal-v2"))
check("longer slug blocks only itself", ("jobs/deal-v2/" in out.get("reason", ""), "jobs/deal/" in out.get("reason", "")), (True, False))

# 9. The working folder inside a job counts as touching it.
code, out = gate(transcript(), cwd=os.path.join(jobs, "job-b"))
check("cwd inside a job counts", blocked(out), True)

# 10. Outputs older than the session are left alone.
check("outputs from before the session are ignored", blocked(gate(transcript("jobs/job-b", start=time.time() + 600))[1]), False)

# 11. After LIMIT blocks on the same set, the stop goes through with a note for the user.
sid = uuid.uuid4().hex
tb = transcript("jobs/job-b")
results = [gate(tb, session=sid)[1] for _ in range(4)]
check("three reminders, then through", [blocked(r) for r in results], [True, True, True, False])
check("the fourth stop tells the user", "QC gate" in results[3].get("systemMessage", ""), True)

# 12. A FAIL in the newest report reminds once.
write(os.path.join(jobs, "job-c", "out", "banner.jpg"))
report("job-c", "banner", os.path.join(jobs, "job-c", "out", "banner.jpg"), fails=2)
sid, tc = uuid.uuid4().hex, transcript("jobs/job-c")
code, out = gate(tc, session=sid)
check("FAIL reminds once", (blocked(out), "FAIL" in out.get("reason", "")), (True, True))
check("then the stop goes through", blocked(gate(tc, session=sid)[1]), False)

# 13. Copy files in out/ need a file run too.
write(os.path.join(jobs, "job-d", "out", "meta-teksti.md"), b"Kupi zdaj")
check("copy file blocks", blocked(gate(transcript("jobs/job-d"))[1]), True)

# 14. A file still being written (a background render) is left out.
grow = write(os.path.join(jobs, "job-e", "out", "render_9x16.mp4"))
stop = threading.Event()


def keep_writing():
    while not stop.is_set():
        with open(grow, "ab") as f:
            f.write(b"0" * 1024)
        time.sleep(0.2)


th = threading.Thread(target=keep_writing)
th.start()
try:
    check("a file still growing is skipped", blocked(gate(transcript("jobs/job-e"))[1]), False)
finally:
    stop.set()
    th.join()

# 15. A folder with its own agent setup, no jobs folder, or garbage input: the stop goes through.
own = tempfile.mkdtemp(prefix="qc-gate-own-")
write(os.path.join(own, ".claude", "own-setup"))
write(os.path.join(own, "jobs", "j", "out", "x.png"))
check("own-setup folder is left alone", blocked(gate(transcript("jobs/j"), cwd=own)[1]), False)
plain = tempfile.mkdtemp(prefix="qc-gate-plain-")
check("no jobs folder: through", blocked(gate(transcript(), cwd=plain)[1]), False)
p = subprocess.run([sys.executable, GATE], input="not json", capture_output=True, text=True, env=env)
check("garbage input: exit 0, no output", (p.returncode, p.stdout.strip()), (0, ""))

# 16. The 2026-11-26 break: an editor renders and checks versions in turn, then renders a last version from
#     the job's build/ folder into ../out/ and returns without QC. Its stop is held, naming only that version.
cut = os.path.join(jobs, "cartoon-cut")
build = os.path.join(cut, "build")
os.makedirs(build)
then = time.time() - 600
v3 = write(os.path.join(cut, "out", "cartoon-cut_v3_9x16.mp4"))
report("cartoon-cut", "cartoon-cut_v3_9x16", v3)
v4 = write(os.path.join(cut, "out", "cartoon-cut_v4_9x16.mp4"))
ed = record([
    ("Read", {"file_path": os.path.join(cut, "brief.md")}),
    ("Bash", {"command": 'cd "%s" && tools/render_cut.sh ../out/cartoon-cut_v3_9x16.mp4 && cd .. && %s '
                         'out/cartoon-cut_v3_9x16.mp4' % (build, "python3 ~/.claude/skills/qc/scripts/qc.py")}),
    ("Bash", {"command": 'cd "%s" && tools/render_cut.sh ../out/cartoon-cut_v4_9x16.mp4 2>&1 | tail -1' % build},
     written(v4)),
], start=then)
sid = uuid.uuid4().hex
out = worker(ed, "editor", session=sid)
check("editor returning an unchecked last render is held", blocked(out), True)
check("the hold names the last version only", ("cartoon-cut_v4_9x16.mp4" in out.get("reason", ""),
                                                "cartoon-cut_v3_9x16.mp4" in out.get("reason", "")), (True, False))
check("the hold tells the worker to QC before it replies", ("qc.py" in out.get("reason", ""),
                                                            "Before you reply" in out.get("reason", "")), (True, True))
report("cartoon-cut", "cartoon-cut_v4_9x16", v4, at=time.time() + 120)
check("after QC on the last render the editor returns", blocked(worker(ed, "editor", session=sid)), False)

# 17. A shot-maker that writes only to raw/ is never held: not while it looks at the rough cut in out/ by name
#     through Bash (as real shot-makers do), lists out/, writes "in/out" in its notes, or while another agent
#     renders a new version into out/ during its run. The rough cut is unchecked here, and still not its work.
now = time.time()
rough = write(os.path.join(cut, "out", "cartoon-cut_rough_9x16.mp4"), mtime=now - 25)  # before the shot-maker
write(os.path.join(cut, "out", "cartoon-cut_v5_9x16.mp4"))                             # during its run
sm = record([
    ("Read", {"file_path": rough}),
    ("Glob", {"pattern": "jobs/cartoon-cut/out/*"}),
    ("Bash", {"command": "ls -la jobs/cartoon-cut/out/ && ffmpeg -v error -y -ss 2.5 -i "
                         "jobs/cartoon-cut/out/cartoon-cut_rough_9x16.mp4 -frames:v 1 jobs/cartoon-cut/raw/s03/ref.png"}),
    ("mcp__ph-id-12__images_generate", {"prompt": "a shot", "model": "gpt-image-2"}),
    ("Bash", {"command": "mkdir -p jobs/cartoon-cut/raw/s03 && curl -s -o jobs/cartoon-cut/raw/s03/take1.png https://x"}),
    ("Bash", {"command": "python3 ~/.claude/skills/qc/scripts/contact_sheet.py jobs/cartoon-cut/raw/s03/*.png "
                         "--out jobs/cartoon-cut/raw/s03/sheet.jpg"}),
    ("Write", {"file_path": os.path.join(cut, "raw", "s03", "shortlist.md"),
               "content": "Usable in/out frames: 12-40. Timing read from out/cartoon-cut_rough_9x16.mp4."}),
], start=now - 20, blob=True)
write(os.path.join(cut, "raw", "s03", "take1.png"))
sid = uuid.uuid4().hex
check("shot-maker writing only to raw/ is never held",
      [blocked(worker(sm, "shot-maker", session=sid)) for _ in range(4)], [False] * 4)
check("not even with the working folder in the job", blocked(worker(sm, "shot-maker", cwd=cut)), False)
check("the lead's stop still sees those outputs", blocked(gate(transcript("jobs/cartoon-cut"))[1]), True)

# 17b. A worker that read a page by name earlier is not held when the lead edits that page later in its run.
deck = write(os.path.join(jobs, "audit", "out", "blueprint.html"), b"<html>v2</html>")
reader = record([("Bash", {"command": 'cd "%s/out" && grep -n "budget" blueprint.html' % os.path.join(jobs, "audit")},
                  time.time() - 300)], start=time.time() - 600)
check("a page read earlier, edited later by the lead: not the worker's", blocked(worker(reader, "concept-maker")), False)
shutil.rmtree(os.path.join(jobs, "audit"))

# 18. An unchecked .html page in out/ holds the stop, the lead's and a worker's; a folder run doesn't cover a
#     page, a file run does.
page = write(os.path.join(jobs, "landing", "out", "email", "index.html"), b"<html><body>Kupi zdaj</body></html>")
pg = record([("Write", {"file_path": page, "content": "<html>...</html>"}, written(page))])
write(os.path.join(jobs, "landing", "out", "email", "img", "hero.png"))
report("landing", "email", os.path.join(jobs, "landing", "out", "email"))
tl = transcript("jobs/landing")
code, out = gate(tl)
check("unchecked page holds the lead", (blocked(out), "email/index.html" in out.get("reason", "")), (True, True))
check("unchecked page holds a worker", blocked(worker(pg, "helper")), True)
report("landing", "index", page, at=time.time() + 120)
check("file run covers the page", (blocked(gate(tl)[1]), blocked(worker(pg, "helper"))), (False, False))
write(os.path.join(jobs, "landing", "out", "email", "index.htm"))
check(".htm counts too", blocked(gate(tl)[1]), True)
os.remove(os.path.join(jobs, "landing", "out", "email", "index.htm"))

# 19. A give-up writes one dated line with the session, the job and the outputs, at the lead's stop and at a
#     worker's; later stops on the same set add no second line.
before = len(lines_logged())
sid = uuid.uuid4().hex
results = [gate(tb, session=sid)[1] for _ in range(5)]
logged = lines_logged()[before:]
check("lead give-up: one line", len(logged), 1)
first = logged[0] if logged else {}
check("the line names the session, job and outputs",
      (first.get("session"), first.get("jobs"), first.get("outputs"), first.get("gate"), first.get("event"), first.get("agent")),
      (sid, ["job-b"], ["jobs/job-b/out/x.png"], "qc", "give-up", "lead"))
check("the line is dated", bool(re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$", first.get("date", ""))), True)
w5 = write(os.path.join(jobs, "job-w", "out", "promo_1x1.mp4"), mtime=time.time() - 300)
wr = record([("Bash", {"command": "ffmpeg -i a.mp4 jobs/job-w/out/promo_1x1.mp4"}, written(w5))])
sid = uuid.uuid4().hex
results = [worker(wr, "editor", session=sid) for _ in range(5)]
check("worker: three reminders, then through", [blocked(r) for r in results], [True, True, True, False, False])
logged = lines_logged()[before + 1:]
check("worker give-up: one line with its agent and type",
      [(x.get("agent"), x.get("agent_type"), x.get("jobs"), x.get("outputs")) for x in logged],
      [(wr["agent"], "editor", ["job-w"], ["jobs/job-w/out/promo_1x1.mp4"])])

# 20. Each worker counts its own reminders; two workers of one session don't share a count.
sid = uuid.uuid4().hex
still = write(os.path.join(jobs, "job-w", "out", "still_4x5.png"), mtime=time.time() - 300)
w6 = record([("Bash", {"command": "cp take.png jobs/job-w/out/still_4x5.png"}, written(still))])
caption = write(os.path.join(jobs, "job-w", "out", "caption.md"), mtime=time.time() - 300)
w7 = record([("Write", {"file_path": caption, "content": "x"}, written(caption))])
check("two workers, own counts", [blocked(worker(w6, "editor", session=sid)) for _ in range(3)] +
      [blocked(worker(w7, "helper", session=sid))], [True, True, True, True])
shutil.rmtree(os.path.join(jobs, "job-w"))

# 21. Outputs that changed before the worker started are not its work.
write(os.path.join(jobs, "job-o", "out", "ad_9x16.mp4"))
wo = record([("Bash", {"command": "ls -la jobs/job-o/out/"})], start=time.time() + 600)
check("outputs from before the worker started are ignored", blocked(worker(wo, "editor")), False)

# 22. Relative and variable out/ paths count with the working folder in the job or the slug in the same call.
#     The second record is made after two gate runs; dated by written(), it no longer depends on how long they take
#     (this case failed on a loaded Mac, 2026-11-30).
spot = write(os.path.join(jobs, "job-r", "out", "spot_16x9.mp4"), mtime=time.time() - 300)
made = written(spot)
rel = record([("Bash", {"command": "npx hyperframes render --output out/spot_16x9.mp4"}, made)])
check("relative out/ with the working folder in the job", blocked(worker(rel, "editor", cwd=os.path.join(jobs, "job-r"))), True)
check("relative out/ with no job named or entered", blocked(worker(rel, "editor")), False)
var = record([("Bash", {"command": 'J=jobs/job-r && ffmpeg -y -i in.mov "$J/out"/spot_16x9.mp4'}, made)])
check("variable path to out/ in a call naming the job", blocked(worker(var, "editor")), True)
shutil.rmtree(os.path.join(jobs, "job-r"))

# 22b. A script that writes a folder in out/ (`out/v2`) owns every output under it; `out/` alone owns nothing.
first = write(os.path.join(jobs, "job-f2", "out", "v2", "ad_4x5.png"))
write(os.path.join(jobs, "job-f2", "out", "v2", "ad_9x16.png"))
fold = record([("Bash", {"command": "python3 tools/export.py --dest jobs/job-f2/out/v2 --sizes 4x5,9x16"}, written(first))])
code_out = worker(fold, "helper")
check("folder named: both images held", (blocked(code_out), "ad_4x5.png" in code_out.get("reason", ""),
                                         "ad_9x16.png" in code_out.get("reason", "")), (True, True, True))
bare = record([("Bash", {"command": "ls jobs/job-f2/out/ && du -sh jobs/job-f2/out"})])
check("out/ alone names no output", blocked(worker(bare, "helper")), False)
shutil.rmtree(os.path.join(jobs, "job-f2"))

# 23. An empty agent_transcript_path: the record is found beside the main record; no record: through.
v6 = write(os.path.join(jobs, "job-e2", "out", "caption.md"))
ed2 = record([("Write", {"file_path": v6, "content": "x"}, written(v6))])
check("empty record path: found under subagents/", blocked(worker(ed2, "editor", path=False)), True)
check("no worker record anywhere: through", blocked(worker({"main": os.path.join(project, "none.jsonl"), "agent": "a0",
                                                            "path": ""}, "editor")), False)

# 24. The 2026-11-10 break: the lead rendered a creator brief as PDFs v1 to v4 into out/ (`npx tsx render-brief.ts
#     ... "$J/out/intern-call_vN_brief.pdf"`) and called it done with no QC. An unchecked PDF holds the stop, the
#     lead's and a worker's; a folder run doesn't cover a PDF, a file run does, and qc.py's own run clears it.
A4 = (b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\n"
      b"endobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Contents 4 0 R >>\nendobj\n"
      b"4 0 obj\n<< /Length 18 >>\nstream\n50 50 300 400 re f\nendstream\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n")
call = os.path.join(jobs, "intern-call")
briefs = [write(os.path.join(call, "out", "intern-call_v%d_brief.pdf" % v), A4) for v in range(1, 5)]
ti = transcript("jobs/intern-call")
code, out = gate(ti)
check("unchecked brief PDFs hold the lead", (blocked(out), [("intern-call_v%d_brief.pdf" % v) in out.get("reason", "")
                                                           for v in range(1, 5)]), (True, [True] * 4))
check("the hold asks for qc.py on each PDF", "page and PDF" in out.get("reason", ""), True)
report("intern-call", "out", os.path.join(call, "out"))
check("a folder run doesn't cover a PDF", blocked(gate(ti)[1]), True)
for p in briefs[:3]:
    report("intern-call", os.path.basename(p)[:-4], p, at=time.time() + 120)
code, out = gate(ti)
check("one PDF left unchecked still holds, naming only it", (blocked(out), "v4_brief.pdf" in out.get("reason", ""),
                                                             "v3_brief.pdf" in out.get("reason", "")), (True, True, False))
p = subprocess.run([sys.executable, QC, briefs[3], "--page-size", "A4"], capture_output=True, text=True)
check("qc.py on the last PDF writes its report in the job's qc/",
      os.path.isfile(os.path.join(call, "qc", "intern-call_v4_brief", "report.json")), True)
check("then the lead's stop goes through", blocked(gate(ti)[1]), False)
wp = write(os.path.join(jobs, "brief-w", "out", "brief-w_v1_brief.pdf"), A4)
wpdf = record([("Bash", {"command": 'J=jobs/brief-w && npx tsx tools/render-brief.ts brief.json "$J/out/brief-w_v1_brief.pdf"'},
                 written(wp))])
check("an unchecked PDF holds a worker", blocked(worker(wpdf, "helper")), True)
report("brief-w", "brief-w_v1_brief", wp, at=time.time() + 120)
check("a file run on it lets the worker return", blocked(worker(wpdf, "helper")), False)

# 25. The 2026-12-01 break (example-project): four sessions worked in one project at once, and only ticket 05's session
#     rendered into jobs/painted-05-coded-shots/out/. The gate held the other three, three reminders each, 16
#     give-ups in all: one had ffprobed those clips, one had named the job in a friction note, one had only read
#     around. A lead is held for an output only when the session made it: its working folder is in the job, one of
#     its own writing calls (a worker it ran included) names the job and ran when the output changed, or one of
#     its workers' writing calls names the output. A render it started in the background counts until the stop.
pj = os.path.join(jobs, "painted-05-coded-shots")
now = time.time()
probe = lead_record([("Bash", {"command": "ffprobe -v error jobs/painted-05-coded-shots/out/*.mp4"}, now - 300, now - 299)],
                    start=now - 900)
noted = lead_record([("Bash", {"command": "friction.py add --title 'QC gate holds me for jobs/painted-05-coded-shots'"},
                      now - 400, now - 399),
                     ("Read", {"file_path": os.path.join(pj, "log.md")}, now - 2, None)], start=now - 900)
clip = write(os.path.join(pj, "out", "t2-wide-drift_v1_9x16.mp4"))
w = written(clip)
late = lead_record([("Bash", {"command": "ffprobe jobs/painted-05-coded-shots/out/t2-wide-drift_v1_9x16.mp4"}, w + 60, w + 61)],
                   start=now - 900)
maker = lead_record([("Bash", {"command": "cd jobs/painted-05-coded-shots && python3 code/render.py t2 "
                                          "--out out/t2-wide-drift_v1_9x16.mp4"}, w - 1, w + 1)], start=now - 900)
check("ffprobed the clips before they changed: not held", blocked(gate(probe)[1]), False)
check("named the job in a note, reading its log: not held", blocked(gate(noted)[1]), False)
check("ffprobed the clip after it was made: not held", blocked(gate(late)[1]), False)
check("the session that rendered it: held", blocked(gate(maker)[1]), True)
waited = lead_record([("Agent", {"subagent_type": "editor", "prompt": "Render shot t2 in jobs/painted-05-coded-shots"},
                       w - 30, w + 30)], start=now - 900)
check("a lead whose editor rendered it while it waited: held", blocked(gate(waited)[1]), True)
team = lead_record([("Agent", {"subagent_type": "editor", "prompt": "Render shot t2 from the brief"}, now - 600, now - 599)],
                   start=now - 900)
record([("Bash", {"command": "python3 code/render.py --out jobs/painted-05-coded-shots/out/t2-wide-drift_v1_9x16.mp4"}, w)],
       main=team)
check("a lead whose worker's own record names it: held", blocked(gate(team)[1]), True)
bg = lead_record([("Bash", {"command": "cd jobs/painted-05-coded-shots && npx hyperframes render --out out/t2.mp4",
                            "run_in_background": True}, w - 40, w - 39)], start=now - 900)
check("its own background render, done after the call returned: held", blocked(gate(bg)[1]), True)
report("painted-05-coded-shots", "t2-wide-drift_v1_9x16", clip, at=time.time() + 120)
check("after the clip's QC report, the renderer goes through", blocked(gate(maker)[1]), False)

for d in (project, own, plain, harness_home):
    shutil.rmtree(d, ignore_errors=True)
# Last line names each failed case, so check.py's short tail of the output shows which one.
print("\n%d failed: %s" % (len(failures), "; ".join(failures)) if failures else "\nall passed")
sys.exit(1 if failures else 0)

#!/usr/bin/env python3
"""Stop and SubagentStop hook: holds the end of a turn, the lead's or any worker's, while a job's output
has no QC report written after it (look before done: the qc skill; decision 0012).

Which outputs it looks at, always in a job's `out/` and outside `qc/` and `_`-prefixed folders:
- The lead (Stop): the outputs this session made since it started. An output is the session's when its
  working folder is in the job; or one of the lead's own writing calls (Bash, Write, Edit, connector, or a
  worker it ran) names the job and the output last changed while that call ran, a call started in the
  background running until the stop; or one of its workers' writing calls names the job and the output (the
  worker rule below, read from the records under <session>/subagents/). Another session's render in the
  same project is never this session's, even when this session looked at it (2026-12-01, example-project).
- A worker (SubagentStop, every agent type): only its own record (`agent_transcript_path`). An output is
  the worker's when one of the worker's own Bash, Write, Edit or connector calls names both the job (its
  slug, or the working folder is in the job) and the output (its file name, or a folder above it inside
  `out/`, such as `out/v2`), and the output last changed while that call ran. Reads by the Read, Grep and
  Glob tools never count, nor does `out/` alone, nor a file another agent changed at another time, so a
  shot-maker that writes only to `raw/` is never held, even while it looks at the rough cut.
Outputs are images, videos, copy files, HTML pages and PDFs. An output is
- checked when a `report.json` from qc.py, anywhere in the job, names it (a file run) or a folder
  above it (a folder run, which covers images only) and was written after the output's last change;
- unchecked otherwise. Unchecked outputs block the stop; the reason sent back names them and the
  command. After LIMIT blocks on the same unchecked set the stop goes through with a note, and the
  give-up goes once, as one line, to EVENTS for the gardener (the session, the agent, the jobs, the outputs).
- failed when its newest report has a FAIL: one reminder, then the stop goes through.

A file still being written (a background render) is left out until its size settles. The hook never
breaks a session: on any error it lets the stop through. A folder with its own agent setup marks
itself with .claude/own-setup, and this hook stays out of it.
"""
import calendar
import datetime
import glob
import hashlib
import json
import os
import re
import sys
import tempfile
import time

IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm"}
COPY = {".md", ".txt", ".csv", ".tsv", ".srt", ".vtt"}
PAGE = {".html", ".htm"}
PDF = {".pdf"}     # qc.py checks page count and size and draws the pages (#22); a folder run doesn't cover one
LIMIT = 3          # blocks on one unchanged unchecked set before the stop goes through
FRESH = 120        # seconds: outputs changed this recently get the "still being written" test
SETTLE = 1.5       # seconds between the two size readings of that test
SAME_SAVE = 30     # seconds: a ctime this close after the mtime belongs to the same save
SHOW = 8           # outputs named in the block message
QC = "python3 ~/.claude/skills/qc/scripts/qc.py"
HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
EVENTS = os.path.join(HOME, ".claude", "harness", "gate-events.jsonl")  # locked zone; the gardener counts it
WRITERS = {"Bash", "Write", "Edit", "MultiEdit", "NotebookEdit"}         # plus connector (mcp__) calls
RUNNERS = {"Agent", "Task"}                                              # a lead's call that runs a worker
EARLY, LATE = 2, 5  # seconds of slack around a call's run (its start to its result) for a file it wrote


def changed(st):
    """Last change: a save (mtime), or a move, rename or copy into place (ctime). macOS stamps attributes
    on a file seconds after an export saves it; a ctime within SAME_SAVE of the mtime is that save."""
    return st.st_ctime if st.st_ctime - st.st_mtime > SAME_SAVE else st.st_mtime


def project_root(data):
    d = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd())
    for _ in range(8):
        if os.path.isdir(os.path.join(d, "jobs")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return None


def leaves(value):
    """Every string inside a tool call's input."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from leaves(v)
    elif isinstance(value, list):
        for v in value:
            yield from leaves(v)


def stamp(text):
    """A record's timestamp ("2026-11-26T11:49:02.324Z") in seconds, or None."""
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?", text if isinstance(text, str) else "")
    return calendar.timegm(time.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")) + float(m.group(2) or 0) if m else None


def read_record(path):
    """A record's start time and its tool calls, as [tool name, the input's text, when it ran, when its result
    came]. Only the call entries themselves count: an api-request-blob entry repeats earlier calls, undated."""
    start, calls, index = None, [], {}
    if not path or not os.path.isfile(path):
        return start, calls
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if start is None and '"timestamp"' in line:
                m = re.search(r'"timestamp"\s*:\s*"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)', line)
                if m:
                    start = calendar.timegm(time.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S"))
            if '"tool_use"' not in line and '"tool_result"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("type") not in ("assistant", "user"):
                continue
            at = stamp(entry.get("timestamp"))
            content = (entry.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    args = block.get("input")
                    # A call started in the background gets its result at once; it keeps running until the stop.
                    if not (isinstance(args, dict) and args.get("run_in_background") is True):
                        index[block.get("id")] = len(calls)
                    calls.append([str(block.get("name")), "\n".join(leaves(args)), at, None])
                elif block.get("type") == "tool_result" and block.get("tool_use_id") in index:
                    calls[index[block["tool_use_id"]]][3] = at
    return start, calls


def worker_record(data):
    """The worker's own record: agent_transcript_path, or where the app keeps it when that comes empty."""
    path, agent = data.get("agent_transcript_path"), str(data.get("agent_id") or "")
    if path and os.path.isfile(path):
        return path
    main = data.get("transcript_path") or ""
    if agent and main.endswith(".jsonl"):
        pattern = os.path.join(glob.escape(main[:-len(".jsonl")]), "subagents", "**", "agent-%s.jsonl" % glob.escape(agent))
        found = glob.glob(pattern, recursive=True)
        if found:
            return found[0]
    return None


def slugs_of(root):
    jobs_dir = os.path.join(root, "jobs")
    return [s for s in os.listdir(jobs_dir) if os.path.isdir(os.path.join(jobs_dir, s))]


def job_of(root, cwd):
    """The job the working folder is in, if any."""
    if not cwd:
        return None
    rel = os.path.relpath(os.path.abspath(cwd), os.path.join(root, "jobs")).split(os.sep)
    return rel[0] if rel[0] not in ("..", ".") else None


def named(slug):
    return re.compile(r"(?<![\w-])%s(?![\w-])" % re.escape(slug))


def touched_jobs(root, cwd, text):
    """The lead: every job its tool calls name, and the one its working folder is in."""
    slugs = slugs_of(root)
    hit = {s for s in slugs if named(s).search(text)}
    here = job_of(root, cwd)
    if here in slugs:
        hit.add(here)
    return sorted(hit)


def worker_calls(root, cwd, calls):
    """A worker: for each job, its own writing calls that name the job (module docstring)."""
    slugs, here = slugs_of(root), job_of(root, cwd)
    mine = [c for c in calls if c[0] in WRITERS or c[0].startswith("mcp__")]
    picked = {s: [c for c in mine if s == here or named(s).search(c[1])] for s in slugs}
    return {s: cs for s, cs in picked.items() if cs}


def names_output(path, job, calls, when):
    """Did one of these calls name this output (its file name, or a folder above it inside out/) and run when
    the output last changed? A call with no date or no result yet counts as still running."""
    rel = os.path.relpath(path, os.path.join(job, "out")).split(os.sep)
    pats = [re.escape(rel[-1])] + ["out/" + "/".join(re.escape(x) for x in rel[:i]) for i in range(1, len(rel))]
    found = re.compile(r"(?<![\w.-])(?:%s)(?![\w.-])" % "|".join(pats))
    for _, text, ran, came in calls:
        if (ran is None or ran - EARLY <= when) and (came is None or when <= came + LATE) and found.search(text):
            return True
    return False


def team_calls(main):
    """The calls of every worker this session ran: their records sit under <main record>/subagents/."""
    if not main or not main.endswith(".jsonl"):
        return []
    found = []
    pattern = os.path.join(glob.escape(main[:-len(".jsonl")]), "subagents", "**", "agent-*.jsonl")
    for p in glob.glob(pattern, recursive=True):
        found += read_record(p)[1]
    return found


def lead_made(slug, here, path, job, when, calls, team):
    """Did the lead's session make this output (module docstring)? Its working folder is in the job; or one of
    its own writing calls, a worker it ran included, names the job and ran when the output changed; or one of
    its workers' writing calls names the job and the output."""
    if here == slug:
        return True
    hit = named(slug)
    for name, text, ran, came in calls:
        if (name in WRITERS or name in RUNNERS or name.startswith("mcp__")) and hit.search(text) \
                and (ran is None or ran - EARLY <= when) and (came is None or when <= came + LATE):
            return True
    theirs = [c for c in team if (c[0] in WRITERS or c[0].startswith("mcp__")) and hit.search(c[1])]
    return bool(theirs) and names_output(path, job, theirs, when)


def skipped(parts):
    return any(p == "qc" or p.startswith("_") for p in parts)


def outputs(job, since):
    out = os.path.join(job, "out")
    found = []
    for d, dirs, files in os.walk(out):
        dirs[:] = [x for x in dirs if not skipped([x])]
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in IMAGE | VIDEO | COPY | PAGE | PDF:
                p = os.path.join(d, f)
                st = os.stat(p)
                if changed(st) >= since:
                    found.append((p, ext, st))
    return found


def reports(job):
    reps = []
    for d, dirs, files in os.walk(job):
        dirs[:] = [x for x in dirs if x not in ("node_modules", ".git")]
        if "report.json" in files:
            p = os.path.join(d, "report.json")
            try:
                with open(p, encoding="utf-8") as f:
                    r = json.load(f)
            except (OSError, ValueError):
                continue
            if r.get("path"):
                reps.append((os.path.abspath(r["path"]), os.path.getmtime(p), int(r.get("fails") or 0)))
    return reps


def covers(report_path, f, ext):
    if report_path == f:
        return True
    return ext in IMAGE and f.startswith(report_path.rstrip(os.sep) + os.sep)


def still_written(files):
    """Outputs changed in the last FRESH seconds whose size or mtime moves while we watch."""
    now = time.time()
    fresh = [(p, st) for p, _, st in files if now - changed(st) < FRESH]
    if not fresh:
        return set()
    time.sleep(SETTLE)
    moving = set()
    for p, st in fresh:
        try:
            st2 = os.stat(p)
        except OSError:
            moving.add(p)
            continue
        if st2.st_size != st.st_size or st2.st_mtime != st.st_mtime:
            moving.add(p)
    return moving


def state(name):
    folder = os.path.join(tempfile.gettempdir(), "claude-qc-gate")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, re.sub(r"[^\w-]", "_", name or "none") + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            return path, json.load(f)
    except (OSError, ValueError):
        return path, {}


def save(path, st):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(st, f)


def key(paths):
    return hashlib.sha1("\n".join(sorted(paths)).encode("utf-8")).hexdigest()


def listing(paths, root):
    rel = [os.path.relpath(p, root) for p in sorted(paths)]
    more = len(rel) - SHOW
    return "\n".join("- " + r for r in rel[:SHOW]) + ("\n- and %d more" % more if more > 0 else "")


def log_give_up(data, worker, root, paths):
    """One dated line per give-up, for the gardener's weekly count. Never breaks the hook."""
    try:
        rel = [os.path.relpath(p, root) for p in sorted(paths)]
        line = {"date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                "gate": "qc", "event": "give-up", "session": data.get("session_id"),
                "agent": data.get("agent_id") if worker else "lead",
                "agent_type": (data.get("agent_type") or "") if worker else "lead",
                "project": root, "jobs": sorted({r.split(os.sep)[1] for r in rel if r.startswith("jobs" + os.sep)}),
                "outputs": rel}
        os.makedirs(os.path.dirname(EVENTS), exist_ok=True)
        with open(EVENTS, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except Exception:
        pass


def held(paths, root, worker, count):
    if worker:
        return ("QC gate (look before done): these outputs changed while you worked and have no QC report written after the "
                "change:\n%s\nBefore you reply, run `%s <file>` on each video, copy file, page and PDF, and `%s <folder>` on "
                "a folder of images, keeping the report in the job (the default --out); then read each report and "
                "name its FAIL and WARN lines and sheets in your reply, and what a person must still check by ear and "
                "eye. A file that isn't a deliverable (a preview, a "
                "parked version) goes into an `out/_…` folder. Reminder %d of %d."
                % (listing(paths, root), QC, QC, count, LIMIT))
    return ("QC gate (look before done): these outputs changed this session and have no QC report written after the change:\n%s\n"
            "Run `%s <file>` on each video, copy file, page and PDF, and `%s <folder>` on a folder of images, keeping the "
            "report in the job (the default --out); then read the reports and look at the sheets yourself before you "
            "call anything done, opening a full-size frame only where text, logos, hands or product decide. Your look "
            "is a note for the user, not a pass: name what you couldn't check (sound, music, delivery, taste) for a "
            "person. A file that isn't a deliverable (a preview, a parked version) goes into an `out/_…` "
            "folder. Reminder %d of %d." % (listing(paths, root), QC, QC, count, LIMIT))


def main():
    data = json.loads(sys.stdin.read() or "{}")
    root = project_root(data)
    if not root or os.path.isfile(os.path.join(root, ".claude", "own-setup")):
        return
    worker = data.get("hook_event_name") == "SubagentStop"
    if worker:
        start, calls = read_record(worker_record(data))
        jobs = worker_calls(root, data.get("cwd"), calls)
    else:
        start, calls = read_record(data.get("transcript_path"))
        team = team_calls(data.get("transcript_path"))
        here = job_of(root, data.get("cwd"))
        jobs = dict.fromkeys(touched_jobs(root, data.get("cwd"), "\n".join(c[1] for c in calls + team)))
    if start is None:
        return
    unchecked, failed = [], []
    for slug, texts in sorted(jobs.items()):
        job = os.path.join(root, "jobs", slug)
        files = outputs(job, start)
        if texts is not None:
            files = [f for f in files if names_output(f[0], job, texts, changed(f[2]))]
        else:
            files = [f for f in files if lead_made(slug, here, f[0], job, changed(f[2]), calls, team)]
        if not files:
            continue
        reps = reports(job)
        moving = still_written(files)
        for p, ext, st in files:
            if p in moving:
                continue
            mine = [r for r in reps if covers(r[0], p, ext)]
            newest = max(mine, key=lambda r: r[1]) if mine else None
            if not newest or newest[1] < changed(st):
                unchecked.append(p)
            elif newest[2]:
                failed.append(p)

    path, st = state("%s-%s" % (data.get("session_id"), data.get("agent_id")) if worker else data.get("session_id"))
    if unchecked:
        k = key(unchecked)
        count = st.get("count", 0) + 1 if st.get("unchecked") == k else 1
        if count > LIMIT:
            if st.get("gave_up") != k:
                log_give_up(data, worker, root, unchecked)
                save(path, dict(st, gave_up=k))
            print(json.dumps({"systemMessage": "QC gate: %d output(s) changed %s still have no QC report "
                              "after %d reminders, so this stop went through:\n%s"
                              % (len(unchecked), "by the %s worker" % (data.get("agent_type") or "a") if worker
                                 else "this session", LIMIT, listing(unchecked, root))}))
            return
        save(path, dict(st, unchecked=k, count=count))
        print(json.dumps({"decision": "block", "reason": held(unchecked, root, worker, count)}))
        return
    if failed and st.get("failed") != key(failed):
        save(path, dict(st, unchecked=None, count=0, failed=key(failed)))
        print(json.dumps({"decision": "block", "reason": (
            "QC gate (look before done): the newest QC report for these outputs has a FAIL:\n%s\n"
            "Fix each FAIL and run QC again, or tell %s in your reply which FAIL stays and why. "
            "This reminder comes once." % (listing(failed, root), "the lead" if worker else "the user"))}))
        return
    if st.get("unchecked"):
        save(path, dict(st, unchecked=None, count=0, gave_up=None))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)

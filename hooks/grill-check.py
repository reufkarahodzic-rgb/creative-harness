#!/usr/bin/env python3
"""PreToolUse grill check on the lead's first making step for a job (the flow; decision 0013).

Every job starts with the grill, and the grill ends with a handoff in the job's log.md
(job-folder.md, "Handoff"). Before the lead's first making step for a job, this hook asks the user
to confirm, unless jobs/<slug>/log.md holds a grill handoff (`## Handoff: <date> <time>, grill`).
A making step is:
- starting a concept-maker, shot-maker, editor or designer. The job comes from the jobs/<slug>/ paths
  in the worker brief; a brief that names no job folder is asked about too;
- a write into jobs/<slug>/out/: Write, Edit, MultiEdit, NotebookEdit, or a Bash command that writes
  there (a redirect, cp, mv, rsync, tee, touch, an ffmpeg or render output, an -o/--out/--output
  value, or inline code that saves a file there).

It asks rather than blocks, so a continuation or a round of notes goes ahead with the user's yes.
Once a making step for a job has gone through with the user's yes, the job is clear for the rest of
the session: the session record holds the user's answer on that call. A refused step is asked again.
Steps for the same job started together, before any has gone through, are each asked, so none starts
unconfirmed (2026-11-18: four workers started before the grill's questions).

Only the lead is checked: a call with an agent_id comes from a worker and always passes. It runs only
under a folder with jobs/ (the working folder or one above it) and stays out of a folder marked
.claude/own-setup. Each question adds a line to ~/.claude/harness/gate-events.jsonl, the gates' shared log
the gardener counts (`"gate": "grill", "event": "ask"`). Any failure lets the call through: a broken
check must not stop work.
"""
import datetime
import fcntl
import json
import os
import re
import shlex
import sys
import tempfile

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
GATE_EVENTS = os.path.join(HOME, ".claude", "harness", "gate-events.jsonl")
MAKERS = {"concept-maker", "shot-maker", "editor", "designer"}
FILE_TOOLS = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
JOB_REF = re.compile(r"(?<![\w.-])jobs/([A-Za-z0-9][\w.-]*)")
# The stop named right after the date (job-folder.md, "Handoff"); older logs wrote "## Handoff, <date> (grill)".
GRILL_HANDOFF = re.compile(r"^#{2,3}\s*Handoff\b[:,]?\s*\d{4}-\d\d-\d\d(?:[ T][\d:.]+)?\s*[,(]\s*grill\b", re.I | re.M)
REJECTED = re.compile(r"doesn'?t want to proceed|was rejected by the user|user rejected|permission (was )?denied", re.I)

# Bash: which words write where.
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", "\n"}
REDIRECTS = {">", ">>", ">|", "&>", "&>>"}
LAST_ARG = {"cp", "mv", "rsync", "install", "ln", "ditto", "scp", "convert", "magick"}
EVERY_ARG = {"tee", "touch"}
OUT_FLAGS = {"-o", "--out", "--output", "--out-dir", "--outdir", "--output-dir", "--dest", "--destination",
             "--save", "--export"}
WRAPPERS = {"sudo", "command", "builtin", "nohup", "time", "env", "xargs", "exec"}
READS_ONLY = re.compile(r"(^|/)qc\.py$")
SAVE_CALL = re.compile(r"(\.save|savefig|imwrite|write_text|write_bytes|writeFile|copyfile|copy2?|\.export"
                       r"|to_file)\(([^()]*)\)|open\(([^()]*)['\"][wa]b?\+?['\"]")

ASK = ("Grill check before %s: %s. Every job starts with the grill: one round of numbered questions, answered, "
       "then a handoff appended to the job's log.md (job-folder.md):\n"
       "## Handoff: <date> <time>, grill\n- Approved: ...\n- Open: ...\n- Next: ...\n- Paths: ...\n"
       "Say yes only if you already answered this job's grill questions, in this chat or an earlier one (a "
       "continuation, a round of notes, or a missing handoff). If you have not seen them yet, say no: Claude asks "
       "them first, then makes.")
CONTEXT = ("Grill check: the user was asked before this step because %s. If they refuse, run the grill "
           "(`grill-me`) before making anything. Whenever the grill has run, append its handoff to %s in the "
           "job-folder.md format (`## Handoff: <date> <time>, grill`, then Approved, Open, Next and Paths lines).")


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


def resolve(path, cwd, env=None):
    for name, value in (env or {}).items():
        path = path.replace("${%s}" % name, value).replace("$" + name, value)
    path = path.replace("${HOME}", HOME).replace("$HOME", HOME)
    if path == "~" or path.startswith("~/"):
        path = HOME + path[1:]
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    return os.path.normpath(path)


def out_job(path, jobs_dir):
    """The slug when `path` is jobs/<slug>/out or inside it, else None."""
    for base in {jobs_dir, os.path.realpath(jobs_dir)}:
        for p in {path, os.path.realpath(path)}:
            parts = os.path.relpath(p, base).split(os.sep)
            if len(parts) >= 2 and parts[0] not in (".", "..") and parts[1] == "out":
                return parts[0]
    return None


# ---- what this call makes, and for which jobs ----

def agent_step(inp):
    """(step, slugs) for a maker worker; None for any other worker."""
    kind = str(inp.get("subagent_type") or "")
    if kind not in MAKERS:
        return None
    brief = "%s\n%s" % (inp.get("description") or "", inp.get("prompt") or "")
    slugs = []
    for m in JOB_REF.finditer(brief):
        slug = m.group(1).rstrip(".-")
        if slug and slug not in slugs:
            slugs.append(slug)
    return "starting a %s" % kind, slugs


def tokens(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()<>")
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def segments(toks):
    seg = []
    for t in toks:
        if t in SEPARATORS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def bash_writes(command, cwd):
    """Paths a shell command writes to, as far as a hook can tell from its words."""
    try:
        toks = tokens(command)
    except ValueError:
        toks = command.split()
    env, found = {}, []
    for seg in segments(toks):
        words, targets = [], []
        i = 0
        while i < len(seg):
            if seg[i] in REDIRECTS and i + 1 < len(seg):
                targets.append(seg[i + 1])
                i += 2
                continue
            words.append(seg[i])
            i += 1
        while words and (words[0] in WRAPPERS or words[0] == "export" or re.match(r"^[A-Za-z_]\w*=", words[0])):
            m = re.match(r"^([A-Za-z_]\w*)=(.*)$", words[0])
            if m:
                env[m.group(1)] = m.group(2)
            words = words[1:]
        verb = os.path.basename(words[0]) if words else ""
        args = [w for w in words[1:] if not w.startswith("-")]
        if verb == "cd":
            cwd = resolve(args[0], cwd, env) if args else HOME
            continue
        if verb and not any(READS_ONLY.search(w) for w in words):  # qc.py reads outputs, writes into qc/
            if verb in LAST_ARG and args:
                targets.append(args[-1])
            elif verb in EVERY_ARG:
                targets += args
            elif verb == "ffmpeg" or any("render" in os.path.basename(w) or w == "still" for w in words if "/out" not in w):
                # ffmpeg's inputs follow -i; any other out/ path it or a renderer (hyperframes render, remotion
                # still, a render_all.py) names is an output.
                targets += [w for j, w in enumerate(words[1:], 1) if "/out" in w and words[j - 1] != "-i"]
            targets += [words[j + 1] for j, w in enumerate(words[:-1]) if w in OUT_FLAGS]
            targets += [w.split("=", 1)[1] for w in words if "=" in w and w.split("=", 1)[0] in OUT_FLAGS]
        found += [resolve(t, cwd, env) for t in targets]
    for m in SAVE_CALL.finditer(command):  # inline or heredoc code that saves into a literal path
        for lit in re.findall(r"['\"]([^'\"]+)['\"]", m.group(2) or m.group(3) or ""):
            found.append(resolve(lit, cwd, env))
    return found


def making_step(tool, inp, root, cwd):
    """(step, slugs) when this call is a making step, else None. Empty slugs: a maker with no job folder."""
    jobs_dir = os.path.join(root, "jobs")
    if tool in ("Agent", "Task"):
        return agent_step(inp)
    if tool in FILE_TOOLS:
        raw = str(inp.get(FILE_TOOLS[tool]) or "")
        path = resolve(raw, cwd) if raw else None
        slug = out_job(path, jobs_dir) if path else None
        return ("writing %s" % os.path.relpath(path, root), [slug]) if slug else None
    if tool == "Bash":
        slugs = []
        for path in bash_writes(str(inp.get("command") or ""), cwd):
            slug = out_job(path, jobs_dir)
            if slug and slug not in slugs:
                slugs.append(slug)
        return ("a shell command that writes into %s" % ", ".join("jobs/%s/out/" % s for s in slugs), slugs) \
            if slugs else None
    return None


# ---- the job's log, the session's state, the user's answers ----

def missing(root, slug):
    """Why this job needs the question, or None when its log holds a grill handoff."""
    log = os.path.join(root, "jobs", slug, "log.md")
    try:
        with open(log, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return "jobs/%s has no log.md, so no grill handoff" % slug
    return None if GRILL_HANDOFF.search(text) else "jobs/%s/log.md has no grill handoff" % slug


def state_path(session):
    folder = os.path.join(tempfile.gettempdir(), "claude-grill-check")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, re.sub(r"[^\w-]", "_", session or "none") + ".json")


def answers(transcript, ids):
    """The user's answer on each asked call (accept, reject, or None while it has no result yet), or None
    without a readable session record."""
    if not transcript or not os.path.isfile(transcript):
        return None
    got = dict.fromkeys(ids)
    with open(transcript, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"tool_result"' not in line or not any(i in line for i in ids):
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            content = (entry.get("message") or {}).get("content")
            for item in content if isinstance(content, list) else []:
                if not isinstance(item, dict) or item.get("tool_use_id") not in got:
                    continue
                decision = (entry.get("permissionDecision") or {}).get("decision")
                if decision not in ("accept", "reject"):
                    text = json.dumps(item.get("content"), ensure_ascii=False)[:600]
                    decision = "reject" if item.get("is_error") and REJECTED.search(text) else "accept"
                got[item["tool_use_id"]] = decision
    return got


def trace(data, root, ask, step):
    """One line per question. The user's answer is in the session record, on the call with this tool_use_id."""
    entry = {"date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "gate": "grill",
             "event": "ask", "session": data.get("session_id"), "agent": "lead",
             "agent_type": data.get("agent_type") or "lead", "tool": data.get("tool_name"),
             "tool_use_id": data.get("tool_use_id"), "project": root, "jobs": [k for k in ask if k],
             "step": step, "why": list(ask.values())}
    try:
        os.makedirs(os.path.dirname(GATE_EVENTS), exist_ok=True)
        with open(GATE_EVENTS, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass  # the question matters more than its trace


def main():
    data = json.loads(sys.stdin.read() or "{}")
    if data.get("agent_id"):
        return  # a worker: workers are never asked
    tool, inp = data.get("tool_name", ""), data.get("tool_input") or {}
    root = project_root(data)
    if not root:
        return
    project = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or root)
    if any(os.path.isfile(os.path.join(d, ".claude", "own-setup")) for d in (root, project)):
        return
    cwd = os.path.abspath(data.get("cwd") or root)
    found = making_step(tool, inp, root, cwd)
    if not found:
        return
    step, slugs = found
    needs = {}
    for slug in slugs or [None]:
        why = missing(root, slug) if slug else "the brief names no job folder (jobs/<slug>/)"
        if why:
            needs[slug or ""] = why
    if not needs:
        return

    call = data.get("tool_use_id")
    path = state_path(data.get("session_id"))
    with open(path + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with open(path, encoding="utf-8") as f:
                state = json.load(f)
        except (OSError, ValueError):
            state = {}
        asked = [i for key in needs for i in state.get(key, {}).get("asked", []) if i]
        said = answers(data.get("transcript_path"), asked) if asked else {}
        ask = {}
        for key, why in needs.items():
            job = state.setdefault(key, {"asked": [], "clear": False})
            if job["clear"]:
                continue
            if said and any(said.get(i) == "accept" for i in job["asked"]):
                job["clear"] = True
                continue
            if job["asked"] and (not call or None in job["asked"] or said is None):
                job["clear"] = True  # nothing to follow the answer by: once per job per session
                continue
            job["asked"].append(call)
            ask[key] = why
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(tmp, path)
    if not ask:
        return

    trace(data, root, ask, step)
    whys = list(ask.values())
    logs = ", ".join("jobs/%s/log.md" % k for k in ask if k) or "the job's log.md"
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": ASK % (step, "; ".join(whys)),
        "additionalContext": CONTEXT % ("; ".join(whys), logs),
    }}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a broken check lets the call through and says so
        sys.stderr.write("Grill check failed (%s: %s); the call went through unchecked.\n" % (type(e).__name__, e))
    sys.exit(0)

#!/usr/bin/env python3
"""Did it work: re-measures each change the user applied in earlier garden batches, and each measured change merged
outside a batch (MEASURED), against the target it names. garden.py's `applied` command and weekly evidence use it.

An applied item is a batch item answered `Apply (commit <hash>)` or `Edit, … (commit <hash>)`; it counts from that
commit's time (without a commit, from its batch's day). Its target is its `**Measure:**` line:
- `renders`: editor renders through render_check.py, and the foldable turns per render among those that don't;
- `script <name>`: Bash calls that run a harness script by that name, before and since;
- `gate <hook>.py [<tool regex>]`: that gate's blocks (of those tools only: its false blocks), before and since;
- `friction <slug>`: that note's occurrences, before and since;
- `module <name> ...`: Bash calls whose output says `No module named '<name>'` (each call once), before and since;
- `none`: listed as not measurable.
An item without the line gets one from what it cites: its friction notes, or a hook item's gate and the tool names its
change frees. Anything else is not measurable, never guessed at.

Before and since are equal windows (at most 14 days) either side of the applied time, never reaching past the oldest
record read (`reach`); an item applied before it is left out. `renders` is set against the baseline in its MEASURED
row, counted with these same classifiers. A verdict: moved, didn't move, not used, too early (too little traffic
since), too old to compare, or not measurable. The classifiers are strict (2026-12-02: loose labels overstated
render_check's saving five times, counting montage.py renders as frame grabs and ffmpeg reads of out/*.mp4 as renders):
- a turn is one assistant message, labelled by its first tool call;
- a render runs a render engine (hyperframes or remotion render, a render*.py/.sh/.mjs script, montage.py,
  core/render/video.mjs, finish_film.sh, render_check.py with `--`, or ffmpeg writing a video) into the project; one
  writing into the scratchpad or /tmp is a draft; frame grabs and stills (ffmpeg to an image, montage.py --frames,
  still.mjs, remotion still or --sequence) are neither, nor is an engine's --help, --check or --dry-run;
- foldable, counted from a render until the next edit, render or draft: a separate QC run, a read of QC's report,
  ffprobe of out/, a read of qc.py's source or --help, a listing of out/, and a wait (sleep, pgrep, a background
  task's output). A turn with any other step in it is not foldable, so the count is a floor, the same before and since.
A script's uses are Bash calls that run it (garden.py's `script` events), in every session, not only editors'.

  python3 applied.py [--show <record> [--limit N]]   the section, or one record's classified turns
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import shlex
import subprocess
import sys

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness"))))
PROJECTS = os.path.join(HOME, ".claude", "projects")
GARDEN = os.path.join(HOME, ".claude", "garden")
WINDOW_DAYS = 14
MOVED_AT = 0.75        # a rate this far under its before (or baseline) has moved
MIN_RENDERS = 10       # editor renders since, before the render measure gives a verdict
MIN_DAYS = 3           # days since, before a before/since count gives one

# Measured changes made outside a garden batch. A side session that makes one adds its row: its commit, or "" and the
# time for a change outside the repo; a `renders` row's `baseline` is counted with this file's classifiers.
MEASURED = [
    {"name": "render_check.py: the editor renders, checks and compares in one turn", "commit": "d954405",
     "date": "2026-12-02T09:41:55+01:00", "measure": "renders",
     "baseline": {"from": "2026-11-18", "runs": 16, "renders": 181, "foldable": 82, "per_render": 0.45,
                  "by": {"wait": 26, "qc": 24, "report": 19, "qc-source": 10, "probe": 3},
                  "note": "counted 2026-12-02 with this file over the editor turns from 2026-11-18 to the merge. The "
                          "brief's 0.34 (42 runs by file date, without waits) used other classifiers; these give 0.44 "
                          "on that file-date set (112 after 255 renders)."}},
    {"name": "scipy, opencv-python-headless and scikit-image in the system python3 (~/Library/Python/3.9)",
     "commit": "", "date": "2026-12-02T09:55:19+01:00", "measure": "module scipy cv2 skimage",
     "note": "installed on the user's yes, outside the repo (the time is the site-packages folders'). Counted "
             "2026-12-02 with garden.py's no-module events: 68 Bash calls over the 14 days before (a read of session "
             "records left out); the brief's 173 counted the error text, which a record holds about twice per call."},
]

ENGINE_SCRIPT = re.compile(r"^(render[\w.-]*\.(py|sh|mjs|js|cjs)|montage\.py|finish_film\.sh)$")
INTERP = {"python3", "python", "node", "bash", "sh", "zsh"}
RUNNERS = {"npx", "pnpm", "yarn", "bunx", "npm"}
PREFIX = {"time", "env", "nice", "caffeinate", "command", "exec", "nohup", "do", "then", "else", "!", "{"}
SKIP = {"cd", "export", "echo", "printf", "df", "true", "false", "set", "source", ".", "mkdir", "unset", "clear", ":",
        "test", "[", "[[", "done", "fi", "}", "pwd", "date", "which", "HEREDOC", "while", "until", "for", "if"}
READERS = {"cat", "head", "tail", "grep", "egrep", "rg", "sed", "less", "awk", "jq", "wc", "nl", "bat", "sort", "uniq",
           "cut", "tr", "column"}
VIDEO = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
IMAGE = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")
TEMP = re.compile(r"(^|/)(private/)?tmp/|/scratchpad(/|$)|/var/folders/")
OUT_DIR = re.compile(r"(^|/)(out|renders)(/|$)")
REPORT = re.compile(r"(^|/)report\.(md|json)$")
QC_DIR = re.compile(r"(^|/)qc(/|$)")
TASK_OUTPUT = re.compile(r"/tasks/\w+\.output$")
PATHLIKE = re.compile(r"/|\.\w{1,5}$|^\*")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
OPS = {"&&", "||", ";", "|", "&", "(", ")", ";;", "|&"}
REDIRECT = re.compile(r"^\d*[<>]+&?$")
FOLDABLE = ("qc", "report", "probe", "qc-source", "listing", "wait")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
WAIT_TOOLS = {"TaskOutput", "BashOutput", "Monitor"}


# ---------------------------------------------------------------- the strict classifiers

def tokens(cmd):
    """The command's words, heredoc bodies left out and each operator a word of its own."""
    cmd = HEREDOC.sub(" HEREDOC ", cmd).replace("\n", " ; ")
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        return list(lex)
    except ValueError:
        return re.findall(r"&&|\|\||[;|&()]|[^\s;|&()]+", cmd)


def segments(cmd):
    """Each simple command as (words, variables set so far); redirections and their targets dropped."""
    out, cur, env, skip = [], [], {}, False
    for t in tokens(cmd) + [";"]:
        if skip:
            skip = False
            continue
        if REDIRECT.match(t):
            if cur and cur[-1].isdigit():
                cur.pop()  # the 2 of 2>&1
            skip = True
            continue
        if t in OPS:
            if cur:
                if len(cur) == 1 and re.match(r"^[A-Za-z_]\w*=", cur[0]) or cur[0] == "export" and len(cur) > 1:
                    for a in cur[cur[0] == "export":]:
                        k, _, v = a.partition("=")
                        env[k] = expand(v, env)
                else:
                    out.append((cur, dict(env)))
            cur = []
        else:
            cur.append(t)
    return out


def expand(word, env):
    return re.sub(r"\$\{?([A-Za-z_]\w*)\}?", lambda m: env.get(m.group(1), m.group(0)), word)


def head(words):
    """The command word's position, past `time`, `env`, `nice` and VAR=value prefixes."""
    i = 0
    while i < len(words) and (words[i] in PREFIX or re.match(r"^[A-Za-z_]\w*=", words[i]) or
                              (i and words[i - 1] in PREFIX and words[i].startswith("-"))):
        i += 1
    return i


def to_temp(args, env):
    """Whether a render writes into the scratchpad or /tmp: its -o/--output/--out value, else any positional word."""
    for i, a in enumerate(args):
        if a in ("-o", "--output", "--out", "--out-dir", "--outdir") and i + 1 < len(args):
            return bool(TEMP.search(expand(args[i + 1], env)))
        m = re.match(r"^--(output|out|out-dir|outdir)=(.+)$", a)
        if m:
            return bool(TEMP.search(expand(m.group(2), env)))
    return any(TEMP.search(expand(a, env)) for a in args if not a.startswith("-"))


def segment_kind(words, env):
    """(kind, detail) of one simple command. Kinds: rc-render, render, draft, frames, the FOLDABLE ones, look (a read of
    something else), skip, and work (anything else: a script, inline code, a file change)."""
    i = head(words)
    if i >= len(words):
        return "skip", ""
    cmd, args = os.path.basename(words[i]), [expand(a, env) for a in words[i + 1:]]
    if cmd in RUNNERS:
        rest = [a for a in args if a not in ("exec", "dlx", "run") and not a.startswith("-")]
        pkg = rest[0] if rest else ""
        if re.match(r"^(@remotion/cli|remotion|hyperframes)(@|$)", pkg) and len(rest) > 1:
            cmd, args = pkg.split("@")[0] or "remotion", args[args.index(pkg) + 1:]
    if cmd in ("remotion", "hyperframes"):
        if not args or args[0] != "render":
            return ("frames" if args and args[0] == "still" else "work"), cmd
        if any(a in ("-h", "--help") for a in args):
            return "look", cmd + " render"  # its help
        if to_temp(args[1:], env):
            return "draft", cmd + " render"
        return ("frames" if "--sequence" in args else "render"), cmd + " render"
    script = ""
    if cmd in INTERP:
        rest = [a for a in args if not a.startswith("-")]
        if rest and re.search(r"\.(py|sh|mjs|js|cjs)$", rest[0]):
            script, args = rest[0], args[args.index(rest[0]) + 1:]
        else:
            return "work", "inline " + cmd
    elif re.search(r"\.(py|sh|mjs|js|cjs)$", cmd):
        script = words[i]
    if script:
        name = os.path.basename(script)
        helps = any(a in ("-h", "--help", "--list-presets") for a in args)
        if name == "render_check.py":
            return ("qc-source" if helps else "rc-render" if "--" in args else "qc"), name
        if name == "qc.py":
            return ("qc-source" if helps else "qc"), name
        if name == "still.mjs" or name == "montage.py" and any(a in ("--frames", "--png", "--still") for a in args):
            return "frames", name
        if ENGINE_SCRIPT.match(name) or name == "video.mjs" and "/render/" in script or args[:1] == ["render"]:
            if helps or any(a in ("--check", "--dry-run", "--dry", "--plan", "--list") for a in args):
                return "look", name  # its help or a dry run
            return ("draft" if to_temp(args, env) else "render"), name
        return "work", name
    if cmd == "ffmpeg":
        ins = {args[k + 1] for k, a in enumerate(args[:-1]) if a == "-i"}
        media = [a for a in args if a.lower().endswith(VIDEO + IMAGE) and a not in ins]
        out = media[-1] if media else ""
        if out.lower().endswith(VIDEO):
            return ("draft" if TEMP.search(out) else "render"), "ffmpeg"
        return ("frames" if out.lower().endswith(IMAGE) else "work"), "ffmpeg"
    paths = [a for a in args if not a.startswith("-") and PATHLIKE.search(a)]
    if cmd in ("ffprobe", "mediainfo", "exiftool"):
        return ("probe" if paths and all(OUT_DIR.search(a) for a in paths) else "look"), cmd
    if cmd in READERS:
        if "-i" in args and cmd == "sed":
            return "work", cmd
        if any(os.path.basename(a) == "qc.py" for a in paths):
            return "qc-source", cmd
        if paths and all(REPORT.search(a) for a in paths):
            return "report", cmd
        if paths and all(TASK_OUTPUT.search(a) for a in paths):
            return "wait", cmd  # a background render's output
        return ("look" if paths else "filter"), cmd
    if cmd == "ls" and paths and all(OUT_DIR.search(a) and "/_work" not in a for a in paths):
        return "listing", cmd
    if cmd == "ls" and paths and all(QC_DIR.search(a) for a in paths):
        return "report", cmd
    if cmd in ("ls", "find", "stat", "du", "tree"):
        return "look", cmd
    if cmd in ("sleep", "wait", "pgrep", "ps"):
        return "wait", cmd
    if cmd in SKIP:
        return "skip", cmd
    return "work", cmd


def classify_bash(cmd):
    """(label, detail, chained): one Bash command as a turn label. A render anywhere in it makes it a render (chained
    when QC runs in it too). Otherwise it is foldable only when nothing in it is other work: its first foldable step
    names it, and a pgrep ahead of another step is that step's check, not a wait."""
    kinds = [segment_kind(w, env) for w, env in segments(cmd)]
    qc = any(k == "qc" for k, _ in kinds)
    for want in ("rc-render", "render", "draft"):
        for k, d in kinds:
            if k == want:
                return ("render" if want == "rc-render" else want), d, want == "rc-render" or qc
    steps = [(k, d) for k, d in kinds if k not in ("skip", "filter")]
    if len(steps) > 1 and steps[0] == ("wait", "pgrep"):
        steps = steps[1:]
    if steps and all(k in FOLDABLE for k, _ in steps):
        return steps[0] + (False,)
    if any(k == "frames" for k, _ in steps):
        return "frames", next(d for k, d in steps if k == "frames"), False
    other = [d for k, d in steps if k not in FOLDABLE]
    return "other", other[0] if other else "", False


def classify_call(name, inp):
    """(label, detail, chained) of a turn from its first tool call."""
    inp = inp or {}
    if name == "Bash":
        return classify_bash(str(inp.get("command", "")))
    if name in EDIT_TOOLS:
        return "edit", name, False
    if name in WAIT_TOOLS:
        return "wait", name, False
    if name == "Read":
        p = str(inp.get("file_path", ""))
        if os.path.basename(p) == "qc.py":
            return "qc-source", "Read", False
        if REPORT.search(p):
            return "report", "Read", False
        return "other", "Read", False
    return "other", name, False


def turns(path):
    """[(ts, label, detail, chained, command)] for each assistant turn with a tool call, in order."""
    out, seen = [], set()
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            if '"tool_use"' not in raw:
                continue
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            msg = e.get("message") or {}
            if e.get("type") != "assistant" or not isinstance(msg.get("content"), list):
                continue
            key = msg.get("id") or e.get("uuid")
            if key in seen:
                continue
            for it in msg["content"]:
                if isinstance(it, dict) and it.get("type") == "tool_use":
                    seen.add(key)
                    label, detail, chained = classify_call(it.get("name", ""), it.get("input"))
                    shown = (it.get("input") or {}).get("command") or (it.get("input") or {}).get("file_path") or ""
                    out.append((e.get("timestamp") or "", label, detail, chained, " ".join(str(shown).split())))
                    break
    return out


def cycles(ts_turns, since="", until="9999"):
    """Each real render from `since` to `until` (ISO strings) with the foldable turns that followed it."""
    out, cur = [], None
    for ts, label, detail, chained, _ in ts_turns:
        if label in ("render", "draft", "edit"):
            cur = None
            if label == "render" and since <= ts < until:
                cur = {"ts": ts, "rc": detail == "render_check.py", "chained": chained, "how": detail,
                       "folded": collections.Counter()}
                out.append(cur)
        elif cur is not None and label in FOLDABLE:
            cur["folded"][label] += 1
    return out


def editor_records(since_ts):
    out = []
    for meta in glob.glob(os.path.join(PROJECTS, "*", "*", "subagents", "**", "agent-*.meta.json"), recursive=True):
        rec = meta[:-len(".meta.json")] + ".jsonl"
        try:
            if os.path.getmtime(rec) < since_ts:
                continue
            with open(meta, encoding="utf-8") as f:
                if json.load(f).get("agentType") != "editor":
                    continue
        except (OSError, ValueError):
            continue
        out.append(rec)
    return sorted(out)


def render_stats(since_iso, until_iso="9999"):
    """Editor renders between the two times, split by whether render_check.py ran them."""
    runs, allc = 0, []
    for rec in editor_records(stamp(since_iso) - 86400):
        cs = cycles(turns(rec), utc(since_iso), utc(until_iso) if until_iso != "9999" else until_iso)
        runs += bool(cs)
        allc += cs
    rc = [c for c in allc if c["rc"]]
    other = [c for c in allc if not c["rc"]]

    def folded(cs):
        t = collections.Counter()
        for c in cs:
            t.update(c["folded"])
        return t
    return {"runs": runs, "renders": len(allc), "rc": len(rc), "other": len(other),
            "chained": sum(c["chained"] for c in other), "folded_other": folded(other), "folded_rc": folded(rc)}


# ---------------------------------------------------------------- applied items and their measures

def stamp(iso):
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return 0.0


def utc(iso):
    """An ISO time as the records write it (UTC, Z), so strings compare."""
    t = stamp(iso)
    return datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%dT%H:%M:%S.000Z") if t else iso


def commit_time(ref):
    p = subprocess.run(["git", "-C", REPO, "show", "-s", "--format=%cI", ref], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 and p.stdout.strip() else ""


ITEM = re.compile(r"^### (G\d+) ([^\n]*)\n(.*?)(?=^### |\Z)", re.S | re.M)
ANSWER = re.compile(r"\*\*Answer:\*\*\s*(Apply|Edit)\b([^\n]*)")
MEASURE = re.compile(r"\*\*Measure:\*\*\s*([^\n]+)")
CITE = re.compile(r"friction/([a-z0-9]+(?:-[a-z0-9]+)*)")
HOOK = re.compile(r"hooks/([\w-]+\.py)")
TOOL = re.compile(r"`(?:mcp__[\w-]+?__)?([a-z][a-z0-9]*(?:_[a-z0-9*]+)+)`")


def inferred(kind, body):
    """A Measure line for an older item without one, from what it cites; None when nothing is measurable."""
    slugs = sorted(set(CITE.findall(body)))
    if slugs:
        return "friction " + " ".join(slugs)
    hooks = sorted(set(HOOK.findall(body)))
    if "hook" in kind and hooks:
        tools = sorted({t.replace("*", "\\w*") for t in TOOL.findall(body)})
        return "gate %s%s" % (hooks[0], " " + " ".join(tools) if tools else "")
    return None


def applied_items():
    """Every item answered Apply or Edit in the batches, and the MEASURED rows, oldest first."""
    out = []
    for p in sorted(glob.glob(os.path.join(GARDEN, "proposal-*.md"))):
        day = os.path.basename(p)[9:19]
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for m in ITEM.finditer(text):
            a = ANSWER.search(m.group(3))
            if not a:
                continue
            c = re.search(r"commit ([0-9a-f]{7,40})", a.group(2))
            when = commit_time(c.group(1)) if c else ""
            kind = re.search(r"\*\*Kind:\*\*\s*([^\n]*)", m.group(3))
            given = MEASURE.search(m.group(3))
            out.append({"name": "%s %s of %s" % (m.group(1), m.group(2).strip(), day), "commit": c.group(1) if c else "",
                        "date": when or day + "T23:59:59+00:00", "dated_by": "commit" if when else "batch day",
                        "measure": given.group(1).strip() if given else
                        inferred(kind.group(1) if kind else "", m.group(3)) or "none",
                        "said": bool(given)})
    for row in MEASURED:
        when = commit_time(row["commit"]) if row["commit"] else ""
        out.append(dict(row, date=when or row["date"], dated_by="commit" if row["commit"] else "date", said=True))
    return sorted(out, key=lambda r: stamp(r["date"]))


def windows(item, now, reach):
    """(before_start, applied, now, days since): equal windows either side of the applied time, at most WINDOW_DAYS
    and never before `reach`, the oldest time the records were read from."""
    at = stamp(item["date"])
    span = max(min(WINDOW_DAYS * 86400, now - at, at - reach), 0)
    return at - span, at, now, (now - at) / 86400.0


def verdict(before, since, days, span_days):
    """For counts of something the change should cut (false blocks, recurrences)."""
    if days < MIN_DAYS:
        return "too early (%.1f days since)" % days
    if span_days < MIN_DAYS:
        return "too old to compare (%.1f days before it in the records read)" % span_days
    if before == 0 and since == 0:
        return "too early (none before or since)"
    return "moved" if since <= before * MOVED_AT else "didn't move"


def measure_renders(item, events, now):
    s = render_stats(item["date"], datetime.datetime.utcfromtimestamp(now).strftime("%Y-%m-%dT%H:%M:%S+00:00"))
    base = item.get("baseline") or {}
    other_f, rc_f = sum(s["folded_other"].values()), sum(s["folded_rc"].values())
    per_all = (other_f + rc_f) / float(s["renders"]) if s["renders"] else 0.0
    parts = ", ".join("%s %d" % (k, s["folded_other"][k]) for k in FOLDABLE if s["folded_other"][k]) or "none"
    uses = sum(1 for e in events if e[1] == "script" and e[2] == "render_check.py" and e[0] and e[0] >= stamp(item["date"]))
    line = ("since the merge: %d editor renders in %d runs, %d (%d%%) through render_check.py; the %d without it had "
            "%.2f foldable turns per render (%s; %d chained with QC by hand); after render_check renders %.2f; all "
            "renders %.2f. render_check.py ran in %d Bash calls in all sessions. Baseline from %s to the merge, same "
            "classifiers: %.2f (%d foldable after %d renders in %d runs)." % (
                s["renders"], s["runs"], s["rc"], round(100.0 * s["rc"] / s["renders"]) if s["renders"] else 0,
                s["other"], other_f / float(s["other"]) if s["other"] else 0.0, parts, s["chained"],
                rc_f / float(s["rc"]) if s["rc"] else 0.0, per_all, uses, base.get("from", "?"),
                base.get("per_render", 0), base.get("foldable", 0), base.get("renders", 0), base.get("runs", 0)))
    if s["renders"] < MIN_RENDERS:
        return "too early (%d editor renders since, %d needed)" % (s["renders"], MIN_RENDERS), line
    if s["rc"] == 0:
        return "not used", line
    return ("moved" if per_all <= base.get("per_render", 0) * MOVED_AT else "didn't move"), line


def measure_script(item, name, events, now, reach):
    b0, at, end, days = windows(item, now, reach)
    runs = [e[0] for e in events if e[1] == "script" and e[2] == name and e[0]]
    before, since = sum(1 for t in runs if b0 <= t < at), sum(1 for t in runs if t >= at)
    v = "too early (%.1f days since)" % days if days < MIN_DAYS else "not used" if not since else \
        "moved" if since > before else "didn't move"
    return v, "%s ran in %d Bash calls in the %.1f days since, %d in the %.1f days before." % (
        name, since, days, before, (at - b0) / 86400.0)


def measure_modules(item, names, events, now, reach):
    b0, at, end, days = windows(item, now, reach)
    calls = {(e[0], e[-1]) for e in events if e[1] == "no-module" and e[2] in names and e[0]}  # one per call
    before, since = sum(1 for t, _ in calls if b0 <= t < at), sum(1 for t, _ in calls if t >= at)
    return verdict(before, since, days, (at - b0) / 86400.0), "Bash calls with a failed import of %s: %d in the %.1f " \
        "days since, %d in the %.1f days before." % (", ".join(names), since, days, before, (at - b0) / 86400.0)


def measure_gate(item, hook, tools, events, now, reach):
    b0, at, end, days = windows(item, now, reach)
    rx = re.compile(tools) if tools else None

    def hit(e):
        if e[1] != "block" or not e[0] or not e[2].startswith(hook + " · "):
            return False
        return not rx or bool(rx.search(e[2].split(" · ", 1)[1].split(":", 1)[0]))
    blocks = [e[0] for e in events if hit(e)]
    before, since = sum(1 for t in blocks if b0 <= t < at), sum(1 for t in blocks if t >= at)
    return verdict(before, since, days, (at - b0) / 86400.0), "%s blocks%s: %d in the %.1f days since, %d in the %.1f " \
        "days before." % (hook, " of " + tools if tools else "", since, days, before, (at - b0) / 86400.0)


def measure_friction(item, slugs, notes, now):
    b0, at, end, days = windows(item, now, 0)
    by = {n["slug"]: n for n in notes}
    times = [stamp(t.replace(" ", "T") + ":00") for s in slugs if s in by for t in by[s]["times"]]
    before, since = sum(1 for t in times if b0 <= t < at), sum(1 for t in times if t >= at)
    missing = [s for s in slugs if s not in by]
    return verdict(before, since, days, (at - b0) / 86400.0), "%s: %d occurrences in the %.1f days since, %d in the " \
        "%.1f days before%s." % (", ".join("friction/" + s for s in slugs), since, days, before, (at - b0) / 86400.0,
                                 " (no such note: %s)" % ", ".join(missing) if missing else "")


def measure(item, events, notes, now, reach):
    words = item["measure"].split()
    kind = words[0] if words else "none"
    if kind == "renders":
        return measure_renders(item, events, now)
    if kind == "script" and len(words) > 1:
        return measure_script(item, words[1], events, now, reach)
    if kind == "gate" and len(words) > 1:
        return measure_gate(item, words[1], "|".join(words[2:]), events, now, reach)
    if kind == "friction" and len(words) > 1:
        return measure_friction(item, words[1:], notes, now)
    if kind == "module" and len(words) > 1:
        return measure_modules(item, words[1:], events, now, reach)
    return "not measurable", "no measurable target named; not guessed at."


def section(events, notes, now, reach):
    """The pack's lines, one per change applied since `reach` (the oldest record read), newest first."""
    items = [it for it in applied_items() if stamp(it["date"]) >= reach]
    if not items:
        return ["- nothing applied in the last %d days" % round((now - reach) / 86400.0)]
    lines = []
    for it in reversed(items):
        v, line = measure(it, events, notes, now, reach)
        when = it["date"][:10] + {"commit": "", "date": " (outside the repo: no commit)"}.get(
            it["dated_by"], " (its batch's day: no commit)")
        how = it["measure"] if it["said"] else it["measure"] + " (read from the item)"
        lines.append("- **%s** · %s · %s%s · measure: %s · %s" % (
            v, it["name"], when, " · " + it["commit"] if it["commit"] else "", how, line))
    return lines


def show(path, limit):
    """One record's classified turns, to check the classifiers by eye before trusting a number."""
    rows = turns(path)
    print("%s: %d turns" % (path.replace(HOME, "~", 1), len(rows)))
    n = 0
    for ts, label, detail, chained, cmd in rows:
        if label in ("other", "edit") and n:
            continue
        print("%s %-9s %-16s%s %s" % (ts[11:19], label, detail[:16], " +QC" if chained else "", cmd[:110]))
        n += 1
        if n >= limit:
            break
    cs = cycles(rows)
    print("renders %d (render_check %d, chained %d); foldable after them: %s" % (
        len(cs), sum(c["rc"] for c in cs), sum(c["chained"] for c in cs),
        dict(sum((c["folded"] for c in cs), collections.Counter()))))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--show", help="a record (.jsonl): print its classified turns")
    ap.add_argument("--limit", type=int, default=40)
    a = ap.parse_args()
    if a.show:
        show(a.show, a.limit)
    else:
        sys.exit("Run it through garden.py applied.")

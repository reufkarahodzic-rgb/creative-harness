#!/usr/bin/env python3
"""Evidence for the weekly gardener, read from the session records Claude Code keeps on this Mac.

  python3 ~/.claude/skills/garden/scripts/garden.py evidence [--days 7]   write the evidence pack, print its path
  python3 ~/.claude/skills/garden/scripts/garden.py context <session:line> that part of a session record
  python3 ~/.claude/skills/garden/scripts/garden.py waiting               items still waiting in the newest batch
  python3 ~/.claude/skills/garden/scripts/garden.py rates [--days 30]     the monthly rule-following rates file
  python3 ~/.claude/skills/garden/scripts/garden.py grill-rate [<file>]   score the grill sample the gardener labelled
  python3 ~/.claude/skills/garden/scripts/garden.py timeline <session>    one session's tool order, to label it
  python3 ~/.claude/skills/garden/scripts/garden.py parts <record> ...    first-turn parts of runs, side by side
  python3 ~/.claude/skills/garden/scripts/garden.py applied               did each applied change move its target

The pack counts what happened, with short excerpts: the open friction notes the lead filed (friction.py),
the user's corrections and numbered notes, gate and guard blocks, rejected calls, QC FAILs, budget refunds,
the retro's "Next time" lists with the answer that followed, which skills, cards and workers were used
(30 days), memory notes and feedback files that changed, each memory index's size against its cap and the
last pack, each agent's start cost against its cap (start_cost.py), each run's peak context and the
long chats (run_size.py), the gates' own events (card blocks, grill
asks, QC give-ups), when the monthly rates are due, check.py's warnings, the harness commits, what earlier
batches had skipped, and whether each change applied in the last 30 days moved its target (applied.py).
An excerpt found by matching words ends in [session:line], and `context` prints that part of the session so
the gardener can confirm it. `rates` runs the rule-following counter (replay.py, decision 0028). Nothing here sends anything anywhere or changes anything outside ~/.claude/garden/.
"""
import argparse
import collections
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import friction  # noqa: E402  (next to this script; holds what looks like a correction)
import start_cost  # noqa: E402  (each agent's start cost against its cap)
import run_size  # noqa: E402  (how far each run's context grew, decision 0031)
import applied  # noqa: E402  (did each applied change move its target)
from friction import CORRECTION  # noqa: E402,F401  (research/context-audit-2026-11-27 imports it from here)

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness"))))
PROJECTS = os.path.join(HOME, ".claude", "projects")
GARDEN = os.path.join(HOME, ".claude", "garden")
CACHE = os.path.join(GARDEN, ".cache.json")
HISTORY = os.path.join(GARDEN, "history.json")
GATE_EVENTS = os.path.join(HOME, ".claude", "harness", "gate-events.jsonl")  # the hooks write it; read only here
USAGE_DAYS = 30
RATES_DAYS, RATES_DUE = 30, 28  # the rule-following counter reads 30 days, once 28 days have passed since its last run
SNIP = 200
PACK_MAX = 30000
PARSER = 9  # bump when parse() changes, so cached records are read again
WORD_MATCHED = ("correction", "notes", "retro")  # excerpts found by matching words: confirm before trusting
NUMBERED = re.compile(r"^\s*\d{1,2}[.)]\s+\S", re.M)
HOOK_BLOCK = re.compile(r"(PreToolUse|PostToolUse|Stop|UserPromptSubmit):?\S* hook error: \[[^\]]*?([\w-]+\.py)[^\]]*\]: (.*)", re.S)
REJECTED = re.compile(r"doesn'?t want to proceed|was rejected by the user|user rejected|permission (was )?denied", re.I)
MARKERS = ('"tool_use"', "hook error", "BLOCKED", "want to proceed", "rejected", "FAIL", "Next time", "No module named",
           '"role":"user","content":"', '"role":"user","content":[{"type":"text"',
           '"role": "user", "content": "', '"role": "user", "content": [{"type": "text"')
SYSTEM_TAG = re.compile(r"<(system-reminder|command-[a-z]+|local-command-[a-z]+|task-notification|pasted_content)\b[^>]*>.*?</\1>", re.S)
SYNTHETIC = re.compile(r"^(This session is being continued|<artifact-content|Background \(from the session|Caveat:|\[Request interrupted)")
QC_FAIL = re.compile(r"^\s*FAIL\b(?!S)")
REFUND = re.compile(r"budget\.py refund \S+ .*--error")
HARNESS_SCRIPT = re.compile(r"(?:python3?|node|bash|sh|zsh)\s+[\"']?\S*?(?:creative-harness|\.claude)/(?:skills|hooks)/"
                            r"\S*?([\w.-]+\.(?:py|sh|mjs|cjs|js))\b")  # a harness script run, not read
NO_MODULE = re.compile(r"No module named ['\"]?([A-Za-z_]\w*)")  # a failed import, by its top-level module


def snip(text, n=SNIP):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def ts_of(entry):
    try:
        return datetime.datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError, AttributeError):
        return None


def result_text(item):
    c = item.get("content")
    if isinstance(c, list):
        return "\n".join(str(x.get("text", "")) for x in c if isinstance(x, dict))
    return str(c or "")


def typed_text(entry):
    """The words the user typed in this entry, or None for tool results and system messages."""
    if entry.get("isMeta") or entry.get("promptSource") == "system":
        return None
    c = (entry.get("message") or {}).get("content")
    if isinstance(c, str):
        text = c
    elif isinstance(c, list) and c and all(isinstance(x, dict) and x.get("type") == "text" for x in c):
        text = "\n".join(x.get("text", "") for x in c)
    else:
        return None
    text = re.sub(r"<pasted_content\b[^>]*>.*", "", SYSTEM_TAG.sub("", text), flags=re.S).strip()
    if SYNTHETIC.match(text):
        return None  # a summary, handoff or notice the app wrote, not the user
    return text or None


def parse(path):
    """Events of one session record: (ts, kind, detail, cwd, "session:line"). In a helper's record the "user"
    is the lead's brief, so only the main sessions count for corrections, notes and retro answers."""
    events, tools, cwd, pending_retro = [], {}, "", None
    helper = "/subagents/" in path
    session = os.path.basename(path)[:-len(".jsonl")][:8]
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, line in enumerate(f, 1):
            if not any(m in line for m in MARKERS):
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            cwd = e.get("cwd") or cwd
            ts = ts_of(e)
            ref = "%s:%d" % (session, number)
            kind = e.get("type")
            content = (e.get("message") or {}).get("content")
            if kind == "assistant" and isinstance(content, list):
                for it in content:
                    if not isinstance(it, dict):
                        continue
                    if it.get("type") == "tool_use":
                        name, inp = it.get("name", ""), it.get("input") or {}
                        tools[it.get("id")] = (name, inp)
                        if name == "Skill":
                            events.append((ts, "skill", str(inp.get("skill", "")), cwd, ref))
                        elif name in ("Agent", "Task"):
                            events.append((ts, "agent", str(inp.get("subagent_type") or "general-purpose"), cwd, ref))
                        elif name == "Read":
                            p = str(inp.get("file_path", ""))
                            m = re.search(r"/models/cards/([^/]+)\.md$", p)
                            if m:
                                events.append((ts, "card", m.group(1), cwd, ref))
                            m = re.search(r"/(?:skills|vendor)/([^/]+)/", p)
                            if m and "/synced/" not in p:
                                events.append((ts, "skill-read", m.group(1), cwd, ref))
                        elif name == "Bash" and REFUND.search(str(inp.get("command", ""))):
                            events.append((ts, "refund", snip(inp.get("command"), 160), cwd, ref))
                        if name == "Bash":
                            for script in sorted(set(HARNESS_SCRIPT.findall(str(inp.get("command", ""))))):
                                events.append((ts, "script", script, cwd, ref))
                    elif it.get("type") == "text" and re.search(r"(^|\n)#*\s*\**Next time\**", it.get("text", "")):
                        txt = it["text"]
                        pending_retro = snip(txt[txt.find("Next time"):], 500)
            elif kind == "user":
                typed = None if helper else typed_text(e)
                if typed:
                    if pending_retro:
                        events.append((ts, "retro", pending_retro + "  ⟶ answer: " + snip(typed), cwd, ref))
                        pending_retro = None
                    if friction.looks_like_correction(typed):
                        events.append((ts, "correction", snip(typed), cwd, ref))
                    if len(NUMBERED.findall(typed)) >= 2:
                        events.append((ts, "notes", snip(typed), cwd, ref))
                    continue
                if not isinstance(content, list):
                    continue
                for it in content:
                    if not isinstance(it, dict) or it.get("type") != "tool_result":
                        continue
                    text = result_text(it)
                    name, inp = tools.get(it.get("tool_use_id"), ("?", {}))
                    m = HOOK_BLOCK.search(text)
                    if m:
                        events.append((ts, "block", "%s · %s: %s" % (m.group(2), name, snip(m.group(3), 160)), cwd, ref))
                    elif REJECTED.search(text[:300]):
                        events.append((ts, "rejected", name, cwd, ref))
                    command = str(inp.get("command", ""))
                    if name == "Bash" and ".jsonl" not in command and ".claude/projects" not in command:
                        for module in sorted(set(NO_MODULE.findall(text))):  # a run, not a read of session records
                            events.append((ts, "no-module", module, cwd, ref))
                    if name == "Bash" and "qc.py" in str(inp.get("command", "")):
                        fails = [l for l in text.splitlines() if QC_FAIL.match(l) and "none" not in l.lower()[:12]]
                        if fails:
                            events.append((ts, "qc-fail", snip(fails[0], 160) + (" (+%d more)" % (len(fails) - 1) if len(fails) > 1 else ""), cwd, ref))
    return events


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def collect(days):
    cache = load_json(CACHE, {"files": {}, "memory": {}})
    now = time.time()
    since_usage, since = now - USAGE_DAYS * 86400, now - days * 86400
    events, files, main_files, typed_seen = [], 0, 0, 0
    keep = {}
    for path in glob.glob(os.path.join(PROJECTS, "**", "*.jsonl"), recursive=True):
        try:
            st = os.stat(path)
        except OSError:
            continue
        if st.st_mtime < since_usage:
            continue
        key = "%d:%d" % (st.st_size, int(st.st_mtime))
        hit = cache["files"].get(path)
        if hit and hit.get("key") == key and cache.get("parser") == PARSER:
            evs = hit["events"]
        else:
            try:
                evs = parse(path)
            except OSError:
                continue
        keep[path] = {"key": key, "events": evs}
        files += 1
        main_files += "/subagents/" not in path
        events += [tuple(e) for e in evs]
    cache["files"] = keep
    cache["parser"] = PARSER
    return cache, events, files, main_files, since


def memory_inbox(cache, days):
    lines, since = [], time.time() - days * 86400
    snaps = cache.setdefault("memory", {})
    for path in sorted(glob.glob(os.path.join(PROJECTS, "*", "memory", "*.md"))):
        try:
            st = os.stat(path)
        except OSError:
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            body = f.read().splitlines()
        old = set(snaps.get(path, []))
        snaps[path] = [hashlib.sha1(l.encode()).hexdigest()[:12] for l in body]
        if st.st_mtime < since:
            continue
        new = [l for l in body if l.strip() and hashlib.sha1(l.encode()).hexdigest()[:12] not in old]
        if new:
            project = os.path.basename(os.path.dirname(os.path.dirname(path)))
            project = re.sub(r"^-Users-[^-]+-(Desktop-)?", "", project)[:40] or "home"
            lines.append("- `%s/%s`: %s" % (project, os.path.basename(path), " / ".join(snip(l, 140) for l in new[:2])))
    return lines[:14]


def short_project(name):
    name = re.sub(r"^-Users-[^-]+-(Desktop-)?", "", name) or "home"
    scratch = re.search(r"scratch-\d{4}-\d\d-\d\d-\w+$", name)
    if scratch:
        return scratch.group(0)
    return name if len(name) <= 50 else name[:24] + "…" + name[-24:]


def memory_sizes(last):
    """Every project memory index with its size in characters, against the cap in caps.json and the last pack,
    so the gardener sees an index that is over the cap or growing again (decision 0022)."""
    cap = (load_json(os.path.join(REPO, "caps.json"), {}).get("memory_index") or {}).get("cap") or 1500
    before = (last or {}).get("memory") or {}
    sizes, over, grew, under = {}, [], [], []
    for path in sorted(glob.glob(os.path.join(PROJECTS, "*", "memory", "MEMORY.md"))):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                size = len(f.read())
        except OSError:
            continue
        key = os.path.basename(os.path.dirname(os.path.dirname(path)))
        sizes[key] = size
        was = before.get(key)
        delta = "" if not before else " (new)" if was is None else "" if was == size else " (%+d since %s)" % (size - was, last["date"])
        row = "%s %s%s" % (short_project(key), format(size, ","), delta)
        (over if size > cap else grew if was is not None and size > was else under).append((size, row))
    lines = ["- **Over the cap (%d):** %s" % (len(over), ", ".join(r for _, r in sorted(over, reverse=True)) or "none")]
    if grew:
        lines.append("- **Under it but grown (%d):** %s" % (len(grew), ", ".join(r for _, r in sorted(grew, reverse=True))))
    lines.append("- **Under it (%d):** %s" % (len(under), ", ".join(r for _, r in sorted(under, reverse=True)) or "none"))
    title = "Memory indexes (%d; cap %s characters, caps.json)" % (len(sizes), format(cap, ","))
    return sizes, section(title, lines)


def feedback_files(cwds, days):
    out, since = [], time.time() - days * 86400
    for d in sorted(cwds):
        for name in ("feedback.md", "house-rules.md"):
            for p in glob.glob(os.path.join(d, name)) + glob.glob(os.path.join(d, "*", name)):
                try:
                    if os.path.getmtime(p) >= since:
                        with open(p, encoding="utf-8", errors="replace") as f:
                            tail = [l for l in f.read().splitlines() if l.strip()][-6:]
                        out.append("- `%s`:\n%s" % (p.replace(HOME, "~"), "\n".join("    " + snip(l, 160) for l in tail)))
                except OSError:
                    pass
    return out[:6]


def repo_state():
    p = subprocess.run([sys.executable, os.path.join(REPO, "check.py"), "--no-tests"], capture_output=True, text=True)
    out = p.stdout.strip().splitlines()
    summary = out[-1] if out else "check.py printed nothing"
    issues = [l for l in out[:-1] if l.startswith(("WARN", "FAIL"))]
    log = subprocess.run(["git", "-C", REPO, "log", "--since=8.days", "--format=%ad %s", "--date=short"],
                         capture_output=True, text=True).stdout.strip().splitlines()
    return summary, issues, log


def our_skills():
    names = set()
    for kind in ("skills", "vendor"):
        for d in glob.glob(os.path.join(REPO, kind, "*", "SKILL.md")):
            n = os.path.basename(os.path.dirname(d))
            if not n.startswith("_"):
                names.add(n)
    return names


def skipped_before():
    out = []
    for p in sorted(glob.glob(os.path.join(GARDEN, "proposal-*.md")))[-8:]:
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for m in re.finditer(r"^### (G\d+[^\n]*)\n(?:(?!^### ).)*?\*\*Answer:\*\*\s*(Skip[^\n]*)", text, re.S | re.M):
            out.append("- %s (%s): %s" % (os.path.basename(p)[9:19], m.group(2), snip(m.group(1), 120)))
    return out


def friction_notes():
    try:
        ns = friction.notes(GARDEN)
    except (OSError, ValueError) as e:
        return section("Friction notes the lead filed", ["- could not read them: %s" % e])
    open_ = [n for n in ns if n["open"]]
    lines = ["- " + friction.summary(n) for n in open_[:25]]
    if lines:
        lines.append("\nEach note in full: `~/.claude/garden/friction/<slug>.md`. Cite one as friction/<slug>.")
    return section("Friction notes the lead filed (%d open, %d closed)" % (len(open_), len(ns) - len(open_)),
                   lines, "none open")


def record_of(session):
    hits = sorted(glob.glob(os.path.join(PROJECTS, "*", glob.escape(session) + "*.jsonl")))
    if len(hits) != 1:
        sys.exit("No session record starts with %r." % session if not hits else
                 "%r matches %d records; give more of the name: %s" % (session, len(hits), ", ".join(
                     os.path.basename(h) for h in hits[:5])))
    return hits[0]


def readable(entry):
    """What a person would see of one record line: typed words, Claude's text, tool calls, short results."""
    kind, content = entry.get("type"), (entry.get("message") or {}).get("content")
    if kind == "user":
        typed = typed_text(entry)
        if typed:
            return ["user: " + snip(typed, 600)]
        return ["result: " + snip(result_text(it), 160) for it in (content if isinstance(content, list) else [])
                if isinstance(it, dict) and it.get("type") == "tool_result"]
    out = []
    if kind == "assistant" and isinstance(content, list):
        for it in content:
            if isinstance(it, dict) and it.get("type") == "text" and it.get("text", "").strip():
                out.append("claude: " + snip(it["text"], 600))
            elif isinstance(it, dict) and it.get("type") == "tool_use":
                out.append("tool: %s %s" % (it.get("name", ""), snip(json.dumps(it.get("input"), ensure_ascii=False), 120)))
    return out


def context(ref, before, after):
    session, _, line = ref.strip("[] ").rpartition(":")
    if not session or not line.isdigit():
        sys.exit("Give it as <session>:<line>, the way the pack writes it, e.g. 0d3f9a1c:142.")
    path, target = record_of(session), int(line)
    earlier, at, later = collections.deque(maxlen=max(before, 0)), [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, raw in enumerate(f, 1):
            try:
                rows = [(number, r) for r in readable(json.loads(raw))] if '"type"' in raw else []
            except ValueError:
                rows = []
            if number < target:
                earlier.extend(rows)
            elif number == target:
                at = rows or [(number, "(nothing a person would read on this line)")]
            elif len(later) < after:
                later.extend(rows)
            else:
                break
    print("%s, around line %d (> marks it)" % (path.replace(HOME, "~", 1), target))
    for mark, rows in ((" ", list(earlier)), (">", at), (" ", later[:after])):
        for number, row in rows:
            print("%s %d · %s" % (mark, number, row))


CARD_EVENT = {"no-card-read": "this agent hadn't opened its card", "no-card": "no card lists the model",
              "no-model": "no model the gate could read, and no card opened"}


def gate_events(since):
    """The gates' own log (gate-events.jsonl), counted as it stands: card blocks, grill asks, QC give-ups (decision 0028),
    plus the paid calls the money gate passed without reading a model, which a new reader in card_check.py could fix."""
    rows = []
    try:
        with open(GATE_EVENTS, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                t = ts_of({"timestamp": str(e.get("date", ""))})
                if t and t >= since:
                    rows.append(e)
    except OSError:
        return section("The gates' own events", ["- no gate log yet (`~/.claude/harness/gate-events.jsonl`)"])
    money = [e for e in rows if e.get("gate") == "money"]
    blocks = [e for e in money if e.get("event") in ("no-card", "no-card-read")
              or (e.get("event") == "no-model" and e.get("blocked"))]
    passed = [e for e in money if e.get("event") == "no-model" and not e.get("blocked")]
    asks = [e for e in rows if e.get("gate") == "grill" and e.get("event") == "ask"]
    gives = [e for e in rows if e.get("gate") == "qc" and e.get("event") == "give-up"]
    other = collections.Counter("%s %s" % (e.get("gate"), e.get("event")) for e in rows
                                if not any(e is x for x in blocks + passed + asks + gives))

    def day(e):
        return str(e.get("date", ""))[:10]

    def grouped(evs, key, show, limit=6):
        groups = collections.OrderedDict()
        for e in evs:
            groups.setdefault(key(e), []).append(e)
        out = ["    - %s%s" % (show(g[-1], g), " ×%d" % len(g) if len(g) > 1 else "") for g in groups.values()]
        return out[:limit] + (["    - and %d more" % (len(out) - limit)] if len(out) > limit else [])

    def sessions(evs):
        return len({e.get("session") for e in evs})

    lines = ["- **Card blocks: %d** in %d sessions" % (len(blocks), sessions(blocks))]
    lines += grouped(blocks, lambda e: (e.get("session"), e.get("agent"), e.get("tool"), str(e.get("models"))),
                     lambda e, g: "%s · %s · %s · %s `%s`: %s" % (
                         day(e), where(str(e.get("project") or "")), e.get("agent_type"), e.get("tool"),
                         "`, `".join(e.get("models") or []) or "?", CARD_EVENT.get(e.get("event"), e.get("event"))))
    lines.append("- **Grill asks: %d** in %d sessions" % (len(asks), sessions(asks)))
    lines += grouped(asks, lambda e: (e.get("session"), str(e.get("jobs"))),
                     lambda e, g: "%s · %s · job %s · %s" % (day(e), where(str(e.get("project") or "")),
                                                            ", ".join(e.get("jobs") or []) or "(none named)",
                                                            e.get("step") or e.get("tool")))
    lines.append("- **QC give-ups: %d** in %d sessions" % (len(gives), sessions(gives)))
    lines += grouped(gives, lambda e: (e.get("session"), e.get("agent")),
                     lambda e, g: "%s · %s · %s · job %s · up to %d outputs unchecked" % (
                         day(e), where(str(e.get("project") or "")), e.get("agent_type"),
                         ", ".join(e.get("jobs") or []) or "?", max(len(x.get("outputs") or []) for x in g)))
    if passed:
        shapes = collections.Counter("%s %s" % (e.get("tool"), e.get("shape")) for e in passed)
        lines.append("- Paid calls the money gate passed without reading a model: %d (%s)" % (
            len(passed), ", ".join("%s ×%d" % kv for kv in shapes.most_common(5))))
    if other:
        lines.append("- Other gate events: " + ", ".join("%s ×%d" % kv for kv in other.most_common()))
    return section("The gates' own events (%d)" % len(rows), lines)


def rates_files():
    return sorted(glob.glob(os.path.join(GARDEN, "rates-????-??-??.md")))


def rates_status():
    """Whether the monthly rule-following rates are due, and the last ones."""
    import replay
    files = rates_files()
    title = "Rule-following rates (monthly, decision 0028)"
    due = ["- **Due this week.** Run `garden.py rates` (about two minutes: give its Bash call a 10-minute timeout), "
           "label the grill sample it lists, then `garden.py grill-rate` (gardener.md, step 1)."]
    if not files:
        return section(title, ["- No rates file yet."] + due)
    newest = files[-1]
    when = os.path.basename(newest)[6:16]
    try:
        age = (datetime.date.today() - datetime.date.fromisoformat(when)).days
        with open(newest, encoding="utf-8") as f:
            text = f.read()
    except (OSError, ValueError):
        return section(title, ["- Can't read `%s`." % newest] + due)
    got = dict(re.findall(r"^\| (Card|QC|Grill)[^|]*\|[^|]*\|[^|]*\|[^|]*\| ([^|]+?) \|", text, re.M))
    g, followed, broke, not_job, unlabelled = replay.grill_rate(text)
    grill = ("%s on the labelled sample" % replay.pct(g)) if not unlabelled else "%d sessions still unlabelled" % unlabelled
    lines = ["- Last run %s (`%s`): card %s, QC %s, grill %s; targets 100%%, 100%%, 95%%." % (
        when, newest.replace(HOME, "~", 1), got.get("Card", "?"), got.get("QC", "?"), grill)]
    return section(title, lines + (due if age >= RATES_DUE else ["- Next due %s." % (
        datetime.date.fromisoformat(when) + datetime.timedelta(days=RATES_DUE)).isoformat()]))


def counts(events, kind):
    c = {}
    for e in events:
        if e[1] == kind:
            c[e[2]] = c.get(e[2], 0) + 1
    return sorted(c.items(), key=lambda kv: -kv[1])


def section(title, lines, empty="none"):
    return "## %s\n\n%s\n" % (title, "\n".join(lines) if lines else empty)


def where(cwd):
    return os.path.basename(cwd.rstrip("/")) or "~"


def evidence(days):
    cache, events, files, main_files, since = collect(days)
    week = [e for e in events if e[0] and e[0] >= since]
    typed = sum(1 for e in week if e[1] in ("correction", "notes", "retro"))
    summary, issues, log = repo_state()
    history = load_json(HISTORY, [])
    m = re.search(r"CLAUDE\.md (\d+) characters · (\d+) skills · listing ~(\d+) chars", summary)
    now_numbers = {"date": datetime.date.today().isoformat(), "claude_md_chars": int(m.group(1)) if m else None,
                   "skills": int(m.group(2)) if m else None, "listing_chars": int(m.group(3)) if m else None}
    last = history[-1] if history else None
    now_numbers["memory"], memory_section = memory_sizes(last)
    cost_lines, now_numbers["start_cost"] = start_cost.section(since, (last or {}).get("start_cost"))
    cost_section = section("Start cost against each agent's cap (caps.json, decision 0027)", [
        "Each run's first turn (input and cache tokens) less its brief beyond the cap's one-line brief, at 3.3 "
        "characters a token; judged from the commit that set the cap. `garden.py parts <record> <record>` compares "
        "two runs part by part.\n"] + cost_lines)
    size_lines, now_numbers["context"] = run_size.section(since, (last or {}).get("context"))
    size_section = section("Context size per run (decision 0031)", [
        "Every turn re-reads the run's whole context: a run's read is the sum over its turns, what keeping it going "
        "cost; peak is how far it grew. Window: where the agent compacts (its agent file; main sessions, the "
        "settings file).\n"] + size_lines)
    issues = [i for i in issues if "/memory/MEMORY.md" not in i]  # the memory section lists every index
    trend = ""
    if last and m:
        size = ("%s characters" % last["claude_md_chars"]) if last.get("claude_md_chars") else ("%s words" % last.get("claude_md_words"))
        trend = " (last pack %s: CLAUDE.md %s, %s skills, ~%s chars)" % (last["date"], size, last["skills"], last["listing_chars"])

    def dated(kind, limit):
        rows = [e for e in week if e[1] == kind][-limit:]
        return ["- %s · %s · %s%s" % (datetime.date.fromtimestamp(e[0]).isoformat(), where(e[3]), e[2],
                                      " [%s]" % e[4] if kind in WORD_MATCHED and len(e) > 4 else "") for e in rows]

    usage_skill = dict(counts(events, "skill"))
    usage_read = dict(counts(events, "skill-read"))
    unused = sorted(n for n in our_skills() if not usage_skill.get(n) and not usage_read.get(n))
    usage_rows = ["| %s | %d | %d |" % (n, usage_skill.get(n, 0), usage_read.get(n, 0))
                  for n in sorted(set(usage_skill) | set(usage_read), key=lambda n: -(usage_skill.get(n, 0) + usage_read.get(n, 0)))[:25]]
    blocks = {}
    for e in week:
        if e[1] == "block":
            blocks.setdefault(e[2].split(" · ")[0], []).append(e)
    block_lines = []
    for hook, rows in sorted(blocks.items(), key=lambda kv: -len(kv[1])):
        block_lines.append("- **%s**: %d" % (hook, len(rows)))
        block_lines += ["    - %s · %s" % (datetime.date.fromtimestamp(r[0]).isoformat(), r[2].split(" · ", 1)[1]) for r in rows[-3:]]

    sanity = ""
    if main_files and not typed and not week:
        sanity = "\n> **Check the reader:** %d session records changed this period but no messages were found in them. The record format may have changed; fix `garden.py` before trusting this pack.\n" % main_files
    parts = [
        "# Garden evidence, %s\n" % datetime.date.today().isoformat(),
        "Last %d days of session records on this Mac (%d records, %d of them helper sessions); usage tables cover %d days. "
        "Excerpts are cut to %d characters. An excerpt found by matching words ends in [session:line]: "
        "`garden.py context <session:line>` prints that part of the session.%s\n"
        % (days, files, files - main_files, USAGE_DAYS, SNIP, sanity),
        section("Context and checks", ["- " + summary + trend] + ["- " + snip(i, 220) for i in issues[:15]]),
        memory_section,
        cost_section,
        size_section,
        gate_events(since),
        rates_status(),
        section("Applied changes, re-measured (applied.py: equal windows before and since, at most %d days)"
                % applied.WINDOW_DAYS, applied_lines(events)),
        section("Skipped in earlier batches (don't propose again without new evidence)", skipped_before()),
        friction_notes(),
        section("Harness commits, 8 days", ["- " + l for l in log[:20]]),
        section("Corrections in the user's messages (%d)" % sum(1 for e in week if e[1] == "correction"), dated("correction", 15)),
        section("Numbered notes (%d)" % sum(1 for e in week if e[1] == "notes"), dated("notes", 8)),
        section("Gate and guard blocks (%d)" % sum(len(v) for v in blocks.values()), block_lines),
        section("Calls the user rejected", ["- %s: %d" % kv for kv in counts(week, "rejected")]),
        section("QC FAILs (%d)" % sum(1 for e in week if e[1] == "qc-fail"), dated("qc-fail", 10)),
        section("Budget refunds", dated("refund", 8)),
        section("Retro 'Next time' and the answer that followed", dated("retro", 6)),
        section("Skills used, %d days (Skill calls, reads by path)" % USAGE_DAYS,
                (["| Skill | Calls | Reads |", "|---|---|---|"] + usage_rows) if usage_rows else []),
        section("Our skills with no use in %d days" % USAGE_DAYS, [", ".join(unused)] if unused else []),
        section("Model cards read, %d days" % USAGE_DAYS, [", ".join("%s %d" % kv for kv in counts(events, "card"))] if counts(events, "card") else []),
        section("Workers used, %d days" % USAGE_DAYS, [", ".join("%s %d" % kv for kv in counts(events, "agent"))] if counts(events, "agent") else []),
        section("Memory notes added (each Mac's inbox)", memory_inbox(cache, days)),
        section("Feedback and house rules changed", feedback_files({e[3] for e in week if e[3]}, days)),
    ]
    text = "\n".join(parts)
    if len(text) > PACK_MAX:
        text = text[:PACK_MAX] + "\n\n…cut at %d characters.\n" % PACK_MAX
    os.makedirs(GARDEN, exist_ok=True)
    out = os.path.join(GARDEN, "evidence-%s.md" % datetime.date.today().isoformat())
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    save_json(CACHE, cache)
    if m:
        history = [h for h in history if h.get("date") != now_numbers["date"]] + [now_numbers]
        save_json(HISTORY, history[-52:])
    print(out)


def applied_lines(events):
    try:
        notes = friction.notes(GARDEN)
    except (OSError, ValueError):
        notes = []
    return applied.section(events, notes, time.time(), reach=time.time() - USAGE_DAYS * 86400)


def applied_now():
    """The applied section on its own, from the same cached records the pack reads."""
    cache, events, _, _, _ = collect(7)
    save_json(CACHE, cache)
    print("\n".join(applied_lines(events)))


def waiting():
    files = sorted(glob.glob(os.path.join(GARDEN, "proposal-*.md")))
    if not files:
        print(0)
        return
    with open(files[-1], encoding="utf-8", errors="replace") as f:
        print(f.read().count("**Answer:** _waiting_"))


def rates(days):
    """The monthly rule-following rates: the counter on the last `days` days, written into the garden folder only."""
    import replay
    text = replay.report(replay.run(days), days)
    os.makedirs(GARDEN, exist_ok=True)
    out = os.path.join(GARDEN, "rates-%s.md" % datetime.date.today().isoformat())
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(out)
    for line in text.splitlines():
        if line.startswith(("| Card", "| QC", "| Grill", "- **")) or line.startswith("Followed by the counter"):
            print(line)


def grill_rate(path):
    import replay
    files = [path] if path else rates_files()[-1:]
    if not files:
        sys.exit("No rates file yet: run `garden.py rates` first.")
    with open(files[0], encoding="utf-8") as f:
        r, followed, broke, not_job, unlabelled = replay.grill_rate(f.read())
    if unlabelled:
        sys.exit("%d sessions in %s have no label yet: write followed, broke or not a job in their Label cell."
                 % (unlabelled, files[0]))
    verdict = "under its %s target: a garden item" % replay.pct(replay.TARGETS["grill"]) \
        if r is not None and r < replay.TARGETS["grill"] else "meets its %s target" % replay.pct(replay.TARGETS["grill"])
    print("grill %s: %d followed, %d broke (%d not a job left out); %s" % (replay.pct(r), followed, broke, not_job,
                                                                         verdict))


TIMELINE = {"typed", "slash", "continued", "compacted", "grill", "skill", "spawn", "paid", "gate-paid", "card",
            "make", "out", "qc", "qc_gate_block"}


def timeline(session, show_all, chars):
    """One session's order of steps, lead and workers, for labelling the grill sample. The user's words are cut short
    and printed on screen only; copy none of them into a file."""
    import records
    s = records.load(session if session.endswith(".jsonl") else record_of(session))
    if not s:
        sys.exit("Nothing to show in %s." % session)
    print("%s %s %s %s workers: %s" % (s["project"], s["session"], s["start"], s["cwd"], [w["atype"] for w in s["workers"]]))
    makes, last = 0, None
    for e in s["events"]:
        if e["kind"] not in TIMELINE:
            continue
        if e["kind"] == "make":
            makes += 1
            if makes > 15 and not show_all:
                continue
        d = ""
        if e["kind"] == "typed":
            d = snip(e["text"], chars) + " (%d ch)" % e["n"]
        elif e["kind"] in ("paid", "gate-paid"):
            d = "%s %s %s%s" % (e["route"], e["short"], e["model"][:30], " BLOCKED" if e.get("blocked") else "")
        elif e["kind"] == "card":
            d = e["card"]
        elif e["kind"] in ("make", "out"):
            d = e.get("how", "") + " " + (e.get("path") or e.get("tool", ""))[-90:]
        elif e["kind"] == "qc":
            d = e["args"][:120]
        elif e["kind"] in ("skill", "slash"):
            d = e["skill"]
        elif e["kind"] == "spawn":
            d = e["sub"]
        elif e["kind"] == "grill":
            d = e["how"] + (" (recommended answers)" if e.get("rec") else "")
        line = "%s %-12s %-12s %s" % (e["ts"][5:19], "lead" if e["agent"] == "lead" else e["atype"][:12], e["kind"], d)
        if line != last:
            print(line)
        last = line
    if makes > 15 and not show_all:
        print("… %d making steps in all (--all shows every one)" % makes)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("evidence")
    e.add_argument("--days", type=int, default=7)
    c = sub.add_parser("context")
    c.add_argument("ref", help="<session>:<line>, as an excerpt in the pack ends")
    c.add_argument("--before", type=int, default=8, help="readable rows shown before the line")
    c.add_argument("--after", type=int, default=4, help="readable rows shown after it")
    sub.add_parser("waiting")
    r = sub.add_parser("rates")
    r.add_argument("--days", type=int, default=RATES_DAYS)
    g = sub.add_parser("grill-rate")
    g.add_argument("file", nargs="?", help="a rates file; the newest by default")
    t = sub.add_parser("timeline")
    t.add_argument("session", help="a main session's id (its first characters are enough) or a record's path")
    t.add_argument("--all", action="store_true", help="every making step, not only the first 15")
    t.add_argument("--chars", type=int, default=160, help="characters of each typed message to show")
    p = sub.add_parser("parts")
    p.add_argument("records", nargs="+", help="record paths: a main session's .jsonl or a worker's agent-<id>.jsonl")
    sub.add_parser("applied")
    args = ap.parse_args()
    if args.cmd == "evidence":
        evidence(args.days)
    elif args.cmd == "context":
        context(args.ref, args.before, args.after)
    elif args.cmd == "rates":
        rates(args.days)
    elif args.cmd == "grill-rate":
        grill_rate(args.file)
    elif args.cmd == "timeline":
        timeline(args.session, args.all, args.chars)
    elif args.cmd == "parts":
        print(start_cost.parts_table(args.records))
    elif args.cmd == "applied":
        applied_now()
    else:
        waiting()


if __name__ == "__main__":
    main()

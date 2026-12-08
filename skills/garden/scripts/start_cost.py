#!/usr/bin/env python3
"""Each agent's start cost against its cap in caps.json, from the first turn of this Mac's session records
(decisions 0027, 0028). garden.py's weekly evidence and its `parts` command use it.

- Start cost is the first assistant turn's input, cache-creation and cache-read tokens.
- The lead is a main session record that starts as the "lead" agent (an agent-setting line among its first). A
  worker is a subagents/agent-<id>.jsonl; its .meta.json names its type.
- The caps were measured with a one-line brief, so each reading is set against its cap less the rest of its brief,
  at 3.3 characters a token. Only runs after the commit that set the agent's current cap are judged.
- A lead opened by another session loads different blocks (fewer server instructions, the side-session section, the
  linked-sessions list), so it is listed apart and not judged; so is a run whose first message carries a file.
- Each first-turn part is kept as its size in characters and a short hash, never its text, so two runs can be
  compared part by part and the part that grew named: tools, the harness's files, project memory or the app.
"""
import collections
import datetime
import glob
import hashlib
import json
import math
import os
import re
import subprocess

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness"))))
PROJECTS = os.path.join(HOME, ".claude", "projects")
CHARS_PER_TOKEN = 3.3      # decision 0027
CAP_BRIEF = {"lead": 289}  # characters of the first message each cap stands for (decision 0027); a worker's: 99
WORKER_CAP_BRIEF = 99
LOWER_AT = 0.9             # the week's lowest reading this far under its cap proposes the lower cap (#17 §5)
OPENED_BY_SESSION = ("Linked sessions now", "(from the session that started this one)")
PIECE = {"tool schemas": "tools", "tool names": "tools", "server instructions": "tools",
         "entry file": "the harness's files", "agent file": "the harness's files", "worker list": "the harness's files",
         "skill list": "the harness's files", "hook lines": "the harness's files",
         "project memory": "project memory", "project CLAUDE.md": "project memory",
         "system prompt": "the app", "app blocks": "the app", "brief": "the brief"}


def joined(x):
    if isinstance(x, list):
        return "\n".join(i if isinstance(i, str) else json.dumps(i, ensure_ascii=False) for i in x)
    return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)


def first_turn(path, body=""):
    """(tokens, info, parts) of a record's first assistant turn. parts: name -> text; info: setting, cwd, ts, tools
    (the names sent in full), attachment (the first message carries a file)."""
    parts, info = collections.OrderedDict(), dict(setting=None, cwd="", ts="", tools=[], attachment=False)
    tokens = None

    def add(name, text):
        parts[name] = parts.get(name, "") + (text or "")

    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            kind = e.get("type")
            info["cwd"] = info["cwd"] or e.get("cwd") or ""
            if kind == "agent-setting":
                info["setting"] = e.get("agentSetting")
            elif kind == "user":
                c = (e.get("message") or {}).get("content")
                text = c if isinstance(c, str) else "\n".join(
                    b.get("text", "") for b in c or [] if isinstance(b, dict) and b.get("type") == "text")
                if e.get("isMeta"):
                    add("app blocks", text)
                    continue
                if "brief" not in parts and isinstance(c, list):
                    info["attachment"] = any(isinstance(b, dict) and b.get("type") in ("image", "document") for b in c)
                add("brief", text)
            elif kind == "attachment":
                a = e.get("attachment") or {}
                t = a.get("type")
                if t == "prompt_snapshot":
                    add("system prompt", joined(a.get("systemPrompt") or []))
                elif t == "deferred_tools_delta":
                    add("tool names", joined(a.get("addedLines") or a.get("addedNames") or []))
                elif t == "mcp_instructions_delta":
                    add("server instructions", joined(a.get("addedBlocks") or []))
                elif t == "agent_listing_delta":
                    add("worker list", joined(a.get("addedLines") or []))
                elif t == "skill_listing":
                    add("skill list", joined(a.get("content") or ""))
                elif t == "instructions":
                    for doc in a.get("files") or []:
                        kind_of = doc.get("type")
                        add("entry file" if kind_of == "User" else "project memory" if kind_of in ("AutoMem", "Memory")
                            else "project CLAUDE.md", doc.get("content") or "")
                elif t in ("hook_success", "hook_additional_context"):
                    add("hook lines", joined(a.get("content") or ""))
                else:
                    add("app blocks", json.dumps(a, ensure_ascii=False, sort_keys=True))
            elif kind == "api-request-shape" and "tool schemas" not in parts:
                tools = [t for t in (e.get("shape") or {}).get("tools") or []
                         if isinstance(t, dict) and not t.get("defer_loading")]
                parts["tool schemas"] = json.dumps(tools, ensure_ascii=False, sort_keys=True)
                info["tools"] = sorted(str(t.get("name")) for t in tools)
            elif kind == "assistant":
                u = (e.get("message") or {}).get("usage")
                if u:
                    tokens = sum((u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                           "cache_read_input_tokens"))
                    info["ts"] = e.get("timestamp") or ""
                    break
    if body and body in parts.get("system prompt", ""):
        parts["system prompt"] = parts["system prompt"].replace(body, "", 1)
        parts["agent file"] = body
    return tokens, info, parts


def summary(parts):
    """Each part as [characters, short hash]: enough to compare two runs, and no text."""
    return {k: [len(v), hashlib.md5(v.encode("utf-8", "replace")).hexdigest()[:8]] for k, v in parts.items()}


def agent_bodies():
    """Each agent's own text (after its frontmatter), to tell it apart from the app's system prompt."""
    out = {}
    for path in glob.glob(os.path.join(REPO, "agents", "*.md")):
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()
        if len(body) >= 40:
            out[os.path.basename(path)[:-3]] = body
    return out


def where(cwd):
    return os.path.basename((cwd or "").rstrip("/")) or "~"


def stamp(iso):
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return 0


def read_run(path, agent, body, session, agent_id=""):
    tokens, info, parts = first_turn(path, body)
    if not tokens:
        return None
    brief = len(parts.get("brief", ""))
    cap_brief = CAP_BRIEF.get(agent, WORKER_CAP_BRIEF)
    opened = "another session" if agent == "lead" and any(m in parts.get("brief", "") for m in OPENED_BY_SESSION) \
        else "the user"
    return dict(agent=agent, ts=info["ts"], t=stamp(info["ts"]), tokens=tokens, brief=brief,
                net=int(round(tokens - (brief - cap_brief) / CHARS_PER_TOKEN)), opened=opened,
                attachment=info["attachment"], session=session, agent_id=agent_id, cwd=info["cwd"],
                parts=summary(parts), tools=info["tools"], setting=info["setting"], path=path)


def runs(since):
    """Every lead, other main session and worker run whose first turn came at or after `since` (epoch)."""
    bodies, out = agent_bodies(), []
    for path in glob.glob(os.path.join(PROJECTS, "*", "*.jsonl")):
        try:
            if os.path.getmtime(path) < since:
                continue
            r = read_run(path, "lead", bodies.get("lead", ""), os.path.basename(path)[:8])
        except OSError:
            continue
        if r and r["t"] >= since:
            if r["setting"] != "lead":
                r["agent"] = "(main, no agent)"
            out.append(r)
    for meta in glob.glob(os.path.join(PROJECTS, "*", "*", "subagents", "**", "agent-*.meta.json"), recursive=True):
        rec = meta[:-len(".meta.json")] + ".jsonl"
        try:
            if os.path.getmtime(rec) < since:
                continue
            with open(meta, encoding="utf-8") as f:
                kind = json.load(f).get("agentType") or "?"
            session = os.path.basename(meta.split(os.sep + "subagents" + os.sep)[0])[:8]
            r = read_run(rec, kind, bodies.get(kind, ""), session, os.path.basename(rec)[6:-len(".jsonl")])
        except (OSError, ValueError):
            continue
        if r and r["t"] >= since:
            out.append(r)
    return sorted(out, key=lambda r: r["t"])


def caps_now():
    try:
        with open(os.path.join(REPO, "caps.json"), encoding="utf-8") as f:
            sc = json.load(f).get("start_cost") or {}
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in sc.items() if isinstance(v, dict) and isinstance(v.get("cap"), int)}


def cap_times(caps):
    """When each agent's current cap was committed (epoch): the oldest commit of caps.json, walking back from the newest,
    that still holds the same value. Without git history, the start of the cap's `set` date."""
    history = []
    log = subprocess.run(["git", "-C", REPO, "log", "--format=%H %ct", "--", "caps.json"], capture_output=True,
                         text=True)
    for line in log.stdout.split("\n") if log.returncode == 0 else []:
        if not line.strip():
            continue
        commit, ct = line.split()
        shown = subprocess.run(["git", "-C", REPO, "show", "%s:caps.json" % commit], capture_output=True, text=True)
        try:
            history.append((int(ct), json.loads(shown.stdout).get("start_cost") or {}))
        except ValueError:
            history.append((int(ct), {}))
    out = {}
    for agent, entry in caps.items():
        since = None
        for ct, sc in history:
            old = sc.get(agent)
            if not (isinstance(old, dict) and old.get("cap") == entry["cap"]):
                break
            since = ct
        if since is None:
            try:
                since = datetime.datetime.strptime(str(entry.get("set")), "%Y-%m-%d").timestamp()
            except ValueError:
                since = 0
        out[agent] = since
    return out


GREW_AT = 40  # characters (~12 tokens): a date, a folder name or a session id shifts parts by less


def growth(run, ref):
    """The parts, but the brief, that grew between two runs: [(piece, characters, [(part, characters), ...])], biggest
    first. A part that shrank or moved by less than GREW_AT characters didn't grow."""
    pieces = collections.defaultdict(list)
    for name in sorted(set(run) | set(ref)):
        if name == "brief":
            continue
        delta = run.get(name, [0, ""])[0] - ref.get(name, [0, ""])[0]
        if delta >= GREW_AT:
            pieces[PIECE.get(name, "the app")].append((name, delta))
    return sorted(((p, sum(d for _, d in rows), rows) for p, rows in pieces.items()), key=lambda x: -x[1])


def tools_note(run_tools, ref_tools):
    added = [t for t in run_tools if t not in ref_tools]
    gone = [t for t in ref_tools if t not in run_tools]
    bits = ["+" + t for t in added[:6]] + ["−" + t for t in gone[:6]]
    more = len(added) + len(gone) - len(bits)
    return (": " + ", ".join(bits) + (" and %d more" % more if more > 0 else "")) if bits else ""


def name_growth(run, ref, ref_label):
    rows = growth(run["parts"], ref["parts"])
    out = []
    for piece, chars, parts in rows[:3]:
        detail = ", ".join("%s %+d%s" % (n, d, tools_note(run.get("tools") or [], ref.get("tools") or [])
                                         if n == "tool schemas" else "") for n, d in parts)
        out.append("**%s** %+d characters (~%+d tokens; %s)" % (piece, chars, round(chars / CHARS_PER_TOKEN), detail))
    return "grew against %s: %s" % (ref_label, "; ".join(out))


def fmt(n):
    return format(n, ",")


def label(r):
    return "%s · %s · %s%s" % (r["ts"][:10], where(r["cwd"]), r["session"], " agent " + r["agent_id"][:8]
                               if r["agent_id"] else "")


def section(since, stored):
    """The evidence pack's start-cost lines and what to keep for the next pack: {agent: the lowest run under its cap,
    as parts, tools, net and date}."""
    caps = caps_now()
    if not caps:
        return ["- caps.json has no start-cost caps"], stored
    times, all_runs = cap_times(caps), runs(since)
    keep = dict(stored or {})
    table = ["| Agent | Cap | Runs judged | Lowest | Highest | Over |", "|---|---|---|---|---|---|"]
    over_lines, lower_lines, brief_only, idle = [], [], [], []
    before = files = 0
    for agent in sorted(caps, key=lambda a: (a != "lead", a)):
        cap, since_cap = caps[agent]["cap"], times.get(agent, 0)
        mine = [r for r in all_runs if r["agent"] == agent]
        judged = [r for r in mine if r["t"] >= since_cap and r["opened"] == "the user" and not r["attachment"]]
        before += sum(1 for r in mine if r["t"] < since_cap)
        files += sum(1 for r in mine if r["attachment"] and r["t"] >= since_cap)
        if not judged:
            idle.append(agent)
            continue
        lowest, highest = min(judged, key=lambda r: r["net"]), max(judged, key=lambda r: r["net"])
        under_cap = [r for r in judged if r["net"] <= cap]
        ref = min(under_cap, key=lambda r: r["net"]) if under_cap else None
        if ref:
            keep[agent] = dict(net=ref["net"], date=ref["ts"][:10], parts=ref["parts"], tools=ref["tools"],
                               session=ref["session"])
        base = ref or (stored or {}).get(agent)
        base_label = base and "%s %s (%s)" % ("the week's lowest run" if ref else "the last pack's lowest run",
                                              fmt(base["net"]), base.get("date") or base["ts"][:10])
        # A run over the cap whose parts all match a run under it differs only in its brief: the estimate of the
        # brief's tokens is off, and nothing grew.
        over = []
        for r in judged:
            if r["net"] <= cap:
                continue
            if base and not growth(r["parts"], base["parts"]):
                brief_only.append("%s %s (%+d)" % (agent, fmt(r["net"]), r["net"] - base["net"]))
            else:
                over.append(r)
        table.append("| %s | %s | %d | %s | %s | %d |" % (agent, fmt(cap), len(judged), fmt(lowest["net"]),
                                                          fmt(highest["net"]), len(over)))
        if over:
            worst = max(over, key=lambda r: r["net"])
            why = name_growth(worst, base, base_label) if base else (
                "no run under the cap to compare with; `garden.py parts <record> <record>` compares two runs")
            over_lines.append("- **%s**: %d of %d runs over %s; highest %s (%s): %s." % (
                agent, len(over), len(judged), fmt(cap), fmt(worst["net"]), label(worst), why))
        new = int(math.ceil(lowest["net"] / 1000.0) * 1000)
        if lowest["net"] <= LOWER_AT * cap and new < cap:
            lower_lines.append("- **%s**: lowest %s (%s) is %d%% under %s: propose the cap %s, set from three runs with "
                               "the one-line brief (decision 0027)." % (agent, fmt(lowest["net"]), label(lowest),
                                                                       round(100 - 100.0 * lowest["net"] / cap),
                                                                       fmt(cap), fmt(new)))
    lines = table + [""]
    if idle:
        lines.append("- **No run since its cap:** %s." % ", ".join(idle))
    lines.append("- **Over the cap (%d agents):**%s" % (len(over_lines), "" if over_lines else " none"))
    lines += ["    " + l for l in over_lines]
    if brief_only:
        lines.append("- **Over by the brief's estimate only** (every other part matches a run under the cap; not an "
                     "item): %s." % ", ".join(brief_only[:6]))
    lines.append("- **10%% or more under the cap, lower cap proposed (%d):**%s" % (
        len(lower_lines), "" if lower_lines else " none"))
    lines += ["    " + l for l in lower_lines]
    lead_apart = [r for r in all_runs if r["agent"] == "lead" and r["opened"] != "the user"]
    notes = []
    if lead_apart:
        notes.append("%d leads opened by another session (%s–%s; they load other blocks)" % (
            len(lead_apart), fmt(min(r["net"] for r in lead_apart)), fmt(max(r["net"] for r in lead_apart))))
    if files:
        notes.append("%d runs whose first message carries a file" % files)
    if before:
        notes.append("%d runs from before their agent's cap was committed" % before)
    lines.append("- **Not judged:** %s." % ("; ".join(notes) if notes else "none"))
    nocap = collections.defaultdict(list)
    for r in all_runs:
        if r["agent"] not in caps and r["agent"] != "(main, no agent)":
            nocap[r["agent"]].append(r["net"])
    if nocap:
        lines.append("- **Workers with no cap** (not in `agents/`): %s." % ", ".join(
            "%s %d (lowest %s)" % (a, len(v), fmt(min(v))) for a, v in sorted(nocap.items(), key=lambda kv: -len(kv[1]))[:4]))
    lead_since = times.get("lead", 0)
    plain = [r for r in all_runs if r["agent"] == "(main, no agent)" and r["t"] >= lead_since]
    if plain:
        lines.append("- **Main sessions not started as the lead since its cap:** %d: %s." % (
            len(plain), ", ".join("%s at %s" % (label(r), fmt(r["tokens"])) for r in plain[-3:])))
    return lines, keep


def parts_table(paths):
    """`garden.py parts`: each first-turn part's characters and hash, side by side, grouped by piece."""
    bodies, runs_ = agent_bodies(), []
    for path in paths:
        agent = "lead"
        meta = path[:-len(".jsonl")] + ".meta.json"
        if os.path.exists(meta):
            with open(meta, encoding="utf-8") as f:
                agent = json.load(f).get("agentType") or "?"
        tokens, info, parts = first_turn(path, bodies.get(agent, ""))
        runs_.append((os.path.basename(path)[:14], agent, tokens, summary(parts)))
    out = ["%-42s" % "piece / part" + "".join("%18s" % n for n, _, _, _ in runs_),
           "%-42s" % "agent" + "".join("%18s" % a for _, a, _, _ in runs_),
           "%-42s" % "first turn, tokens" + "".join("%18s" % t for _, _, t, _ in runs_)]
    names = sorted(set().union(*[set(p) for _, _, _, p in runs_]), key=lambda n: (PIECE.get(n, "the app"), n))
    for n in names:
        cells = ["%9d/%s" % tuple(p.get(n, [0, "--------"])) for _, _, _, p in runs_]
        out.append("%-42s" % ("%s / %s" % (PIECE.get(n, "the app"), n)) + "".join("%18s" % c for c in cells))
    return "\n".join(out)

#!/usr/bin/env python3
"""How far each run's context grew this week, and what keeping it going cost, from this Mac's session records
(decision 0031). garden.py's weekly evidence uses it.

- A turn's context is its input, cache-read and cache-write tokens. Every turn re-reads all of it, so a run's "read"
  (the sum over its turns) is what keeping it going cost, and its peak is how far it grew.
- A lead or other main session is projects/<project>/<id>.jsonl; a worker is a subagents/agent-<id>.jsonl whose
  .meta.json names its type. The app writes one turn's usage on several lines (one per block): each turn counts once.
- A worker compacts at the autoCompactWindow in its agents/<name>.md, a main session at the one in
  settings/claude-settings.json (decision 0029); on "auto" (decision 0035) a main session has no fixed window and
  isn't judged against one. A run that started after the commit that set its window and still
  peaked past it means the window didn't hold (without git history: from JUDGED_FROM). A main chat whose last turn ran at LONG_CHAT or more is a long chat: the flow reminder's line
  (hooks/flow-reminder.py) suggests a new chat there.
"""
import collections
import datetime
import glob
import json
import os
import re
import subprocess

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness"))))
PROJECTS = os.path.join(HOME, ".claude", "projects")
LONG_CHAT = 150000           # the same line as hooks/flow-reminder.py (decision 0033)
JUDGED_FROM = "2026-12-01"   # decision 0029 set the windows; used only without git history
MAIN = "(main, no agent)"


def stamp(iso):
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return 0


def read(path):
    """A record's turns: dict(turns, peak, last, read, first, ts, cwd, setting), or None with no usage."""
    seen, sizes, first, ts, cwd, setting = set(), [], "", "", "", None
    with open(path, "rb") as f:
        for raw in f:
            if b'"usage"' not in raw and b"agent-setting" not in raw and (cwd or b'"cwd"' not in raw):
                continue
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            cwd = cwd or e.get("cwd") or ""
            if e.get("type") == "agent-setting":
                setting = e.get("agentSetting")
                continue
            if e.get("type") != "assistant" or e.get("isSidechain") and "/subagents/" not in path:
                continue
            msg = e.get("message") or {}
            u = msg.get("usage")
            if not u:
                continue
            key = msg.get("id") or e.get("uuid") or len(sizes)
            if key in seen:
                continue
            seen.add(key)
            sizes.append(sum((u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                       "cache_creation_input_tokens")))
            first, ts = first or e.get("timestamp") or "", e.get("timestamp") or ts
    if not sizes:
        return None
    return dict(turns=len(sizes), peak=max(sizes), last=sizes[-1], read=sum(sizes), first=first, ts=ts, cwd=cwd,
                setting=setting)


def windows():
    """Each agent's compaction window: its agents/<name>.md frontmatter; main sessions: the settings file's."""
    out = {}
    for path in glob.glob(os.path.join(REPO, "agents", "*.md")):
        with open(path, encoding="utf-8", errors="replace") as f:
            m = re.search(r"\A---\n.*?^autoCompactWindow:\s*(\d+)", f.read(), re.S | re.M)
        if m:
            out[os.path.basename(path)[:-3]] = int(m.group(1))
    try:
        with open(os.path.join(REPO, "settings", "claude-settings.json"), encoding="utf-8") as f:
            main = json.load(f).get("autoCompactWindow")
        if isinstance(main, int):
            out["lead"] = out[MAIN] = main
    except (OSError, ValueError):
        pass
    return out


def window_times(win):
    """When each window was last set (epoch): the newest commit that changed its autoCompactWindow line."""
    fallback, out = stamp(JUDGED_FROM + "T00:00:00Z"), {}
    for agent in win:
        path = os.path.join("settings", "claude-settings.json") if agent in ("lead", MAIN) else \
            os.path.join("agents", agent + ".md")
        p = subprocess.run(["git", "-C", REPO, "log", "-1", "--format=%ct", "-G", "autoCompactWindow", "--", path],
                           capture_output=True, text=True)
        out[agent] = int(p.stdout.strip()) if p.returncode == 0 and p.stdout.strip().isdigit() else fallback
    return out


def runs(since):
    """Every main session and worker run with a turn at or after `since` (epoch)."""
    out = []
    for path in glob.glob(os.path.join(PROJECTS, "*", "*.jsonl")):
        try:
            if os.path.getmtime(path) < since:
                continue
            r = read(path)
        except OSError:
            continue
        if r and stamp(r["ts"]) >= since:
            r.update(agent="lead" if r["setting"] == "lead" else MAIN, path=path, session=os.path.basename(path)[:8],
                     agent_id="")
            out.append(r)
    for meta in glob.glob(os.path.join(PROJECTS, "*", "*", "subagents", "**", "agent-*.meta.json"), recursive=True):
        rec = meta[:-len(".meta.json")] + ".jsonl"
        try:
            if os.path.getmtime(rec) < since:
                continue
            with open(meta, encoding="utf-8") as f:
                kind = json.load(f).get("agentType") or "?"
            r = read(rec)
        except (OSError, ValueError):
            continue
        if r and stamp(r["ts"]) >= since:
            r.update(agent=kind, path=rec, session=os.path.basename(meta.split(os.sep + "subagents" + os.sep)[0])[:8],
                     agent_id=os.path.basename(rec)[6:-len(".jsonl")])
            out.append(r)
    return out


def k(n):
    return "%dk" % round(n / 1000.0)


def m(n):
    return "%.1f M" % (n / 1e6)


def label(r):
    return "%s · %s · %s%s" % (r["ts"][:10], os.path.basename(r["cwd"].rstrip("/")) or "~", r["session"],
                               " agent " + r["agent_id"][:8] if r["agent_id"] else "")


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else 0


def section(since, stored):
    """The evidence pack's context lines and what to keep for the next pack: total read and long chats."""
    all_runs, win = runs(since), windows()
    if not all_runs:
        return ["- no runs with usage this period"], stored
    total = sum(r["read"] for r in all_runs) or 1
    by = collections.defaultdict(list)
    for r in all_runs:
        by[r["agent"]].append(r)
    table = ["| Agent | Runs | Turns (median / most) | Peak context (median / highest) | Read | Share | Window |",
             "|---|---|---|---|---|---|---|"]
    for agent, rs in sorted(by.items(), key=lambda kv: -sum(r["read"] for r in kv[1])):
        read_ = sum(r["read"] for r in rs)
        table.append("| %s | %d | %d / %d | %s / %s | %s | %d%% | %s |" % (
            agent, len(rs), median(r["turns"] for r in rs), max(r["turns"] for r in rs),
            k(median(r["peak"] for r in rs)), k(max(r["peak"] for r in rs)), m(read_), round(100.0 * read_ / total),
            k(win[agent]) if agent in win else "none"))
    lines = table + [""]
    mains = [r for r in all_runs if r["agent"] in ("lead", MAIN)]
    long_ = sorted((r for r in mains if r["last"] >= LONG_CHAT), key=lambda r: -r["read"])
    long_read = sum(r["read"] for r in long_)
    lines.append("- **Long chats** (last turn at %s or more): %d of %d main sessions, %s read (%d%% of the period)%s" % (
        k(LONG_CHAT), len(long_), len(mains), m(long_read), round(100.0 * long_read / total), ":" if long_ else "."))
    lines += ["    - %s: last turn %s, peak %s, %d turns, %s read" % (label(r), k(r["last"]), k(r["peak"]), r["turns"],
                                                                     m(r["read"])) for r in long_[:5]]
    set_at = window_times(win)
    judged = [r for r in all_runs if r["agent"] in win and stamp(r["first"]) >= set_at[r["agent"]]]
    past = sorted((r for r in judged if r["peak"] > win[r["agent"]]), key=lambda r: -(r["peak"] - win[r["agent"]]))
    lines.append("- **Past their window** (of %d runs started after their window was committed, these grew beyond "
                 "the point they compact at): %d%s" % (len(judged), len(past), ":" if past else "."))
    lines += ["    - %s %s: peak %s, window %s" % (r["agent"], label(r), k(r["peak"]), k(win[r["agent"]]))
              for r in past[:5]]
    heavy = sorted((r for r in all_runs if r["agent"] not in ("lead", MAIN)), key=lambda r: -r["read"])[:3]
    if heavy:
        lines.append("- **Heaviest worker runs:** " + "; ".join("%s %s, %d turns, peak %s, %s read" % (
            r["agent"], label(r), r["turns"], k(r["peak"]), m(r["read"])) for r in heavy) + ".")
    if stored:
        lines.append("- **Last pack** (%s): %s read, %s long chats." % (stored.get("date", "?"), m(stored.get("read", 0)),
                                                                     stored.get("long_chats", "?")))
    keep = dict(date=datetime.date.today().isoformat(), read=sum(r["read"] for r in all_runs), long_chats=len(long_))
    return lines, keep

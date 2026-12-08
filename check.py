#!/usr/bin/env python3
"""The harness's one gate: limits, structure and tests. Runs before every commit (.githooks/pre-commit).

  python3 ~/creative-harness/check.py              everything, tests included
  python3 ~/creative-harness/check.py --no-tests   skip the test files
  python3 ~/creative-harness/check.py --staged     pre-commit mode: tests only when code changed, and on
                                                 main every staged locked file needs an approval

FAIL lines stop a commit; WARN lines are for the gardener and the user. Each line says how to fix it.
"""
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
APPROVALS = os.path.join(HOME, ".claude", "harness", "approvals.json")

CAPS = os.path.join(REPO, "caps.json")  # every cap, with the date and reason it was set; locked (decision 0016)
ENTRY_ROOM = 0.10                # the entry file 10% or more under its cap: the gardener proposes the lower cap
START_COST_MOST = {"lead": 65000, "worker": 30000}  # a start-cost cap never above these targets (decision 0027)
# A worker or skill named in the entry file's Where to go table: a bare name in backticks (`qc`, `helper`).
TABLE_NAME = re.compile(r"`([a-z0-9][a-z0-9-]*)`")
DESC_MAX = 1536                  # the listing cuts description + when_to_use here
DESC_WARN = 600                  # long descriptions eat the shared skill-listing budget
LISTING_WARN = 12000             # characters of our descriptions in the listing
CARD_MAX_AGE_DAYS = 31           # models skill: re-check a card older than a month
MODEL_IDS = re.compile(r"^Model ids:(.*)$", re.M)
LEARNED_WARN_LINES = 25          # "What we learned" sections: condense past this
BIG_FILE_FAIL, BIG_FILE_WARN = 50 * 2 ** 20, 20 * 2 ** 20
# Our skills that are also uploaded to claude.ai (none yet): claude.ai accepts only these frontmatter keys.
CLAUDE_AI_SKILLS = set()
CLAUDE_AI_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
LOCKED = ["CLAUDE.md", "check.py", "check.sh", "install.sh", "harness.py", "caps.json",
          "hooks/", "tests/", "settings/", "decisions/", ".githooks/"]
CODE_PATHS = ("hooks/", "tests/", "check.py", "harness.py", "skills/models/scripts/", "skills/qc/scripts/")
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|sk" r"_live_|AKIA[0-9A-Z]{16}|gh[po]_[A-Za-z0-9]{30,}|xox[bp]-[A-Za-z0-9-]{10,}"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
LINK = re.compile(r"\]\(([^)\s]+)\)")
# Paths written into skills, workers, hooks and docs; moving a folder breaks every one of them.
PATH_REF = re.compile(r"(~/creative-harness/[^\s`'\"()<>\[\]{}*|,;]+|~/\.claude/(?:skills|agents|hooks)/[^\s`'\"()<>\[\]{}*|,;]+)")
REF_SKIP = ("retired/", "backups/", "research/", "vendor/")
REF_EXT = (".md", ".py", ".sh", ".json", ".js", ".cjs", ".html", ".txt")
# Only the VidLab route script reads the VidLab key; the guard names the pattern to block it, and tests
# hold it as test data.
VIDLAB_KEY = re.compile(r"find-generic-password[^\n]*vidlab|vidlab-api")
VIDLAB_KEY_OK = {"skills/models/scripts/vidlab.py", "hooks/paid-api-guard.py"}
SCRIPT_EXT = (".py", ".sh", ".js", ".cjs", ".mjs", ".swift", ".rb", ".pl")

fails, warns = [], []


def fail(msg):
    fails.append(msg)


def warn(msg):
    warns.append(msg)


def rel(path):
    return os.path.relpath(path, REPO)


def frontmatter(path):
    """(dict of top-level keys -> raw text, body line count) or (None, n) without frontmatter."""
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    n = len(text.splitlines())
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, n
    keys, current = {}, None
    for line in m.group(1).splitlines():
        if line.lstrip().startswith("#"):
            continue
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if km:
            current = km.group(1)
            value = km.group(2)
            if not value.startswith(("'", '"')):
                value = re.sub(r"\s+#.*$", "", value)  # YAML comment
            keys[current] = value
        elif current:
            keys[current] += " " + line.strip()
    for k, v in keys.items():
        v = v.strip()
        if v in (">", "|", ">-", "|-"):
            v = ""
        keys[k] = " ".join(v.strip("'\"").split()) if not v.startswith((">", "|")) else " ".join(v[1:].split())
    return keys, n


def entry_size():
    """The entry file's size in characters, for the summary line."""
    with open(os.path.join(REPO, "CLAUDE.md"), encoding="utf-8") as f:
        return len(f.read())


def overrides():
    try:
        with open(os.path.join(REPO, "settings", "claude-settings.json"), encoding="utf-8") as f:
            return json.load(f).get("skillOverrides", {})
    except (OSError, ValueError):
        return {}


def check_skills():
    seen, listing, quiet = {}, 0, overrides()
    for kind in ("skills", "vendor"):
        for d in sorted(glob.glob(os.path.join(REPO, kind, "*", ""))):
            name = os.path.basename(d.rstrip("/"))
            if name.startswith(("_", ".")):
                continue
            skill = os.path.join(d, "SKILL.md")
            if not os.path.isfile(skill):
                fail("%s/%s has no SKILL.md." % (kind, name))
                continue
            if name in seen:
                fail("skill name %s is in both %s/ and %s/: keep one." % (name, seen[name], kind))
            seen[name] = kind
            keys, n = frontmatter(skill)
            own = kind == "skills"
            if keys is None:
                fail("%s has no frontmatter (--- name / description ---)." % rel(skill))
                continue
            if keys.get("name") != name:
                (fail if own else warn)("%s: name '%s' differs from its folder '%s'." % (rel(skill), keys.get("name"), name))
            desc = (keys.get("description", "") + " " + keys.get("when_to_use", "")).strip()
            if not desc:
                fail("%s has no description, so Claude can't pick it." % rel(skill))
            if len(desc) > DESC_MAX:
                fail("%s: description is %d characters; the listing cuts it at %d." % (rel(skill), len(desc), DESC_MAX))
            elif own and len(desc) > DESC_WARN:
                warn("%s: description is %d characters; under %d leaves room for other skills." % (rel(skill), len(desc), DESC_WARN))
            if name in CLAUDE_AI_SKILLS:
                extra = set(keys) - CLAUDE_AI_KEYS
                if extra:
                    fail("%s: claude.ai rejects frontmatter keys %s." % (rel(skill), ", ".join(sorted(extra))))
            if quiet.get(name) not in ("name-only", "off", "user-invocable-only") and keys.get("disable-model-invocation") != "true":
                listing += len(name) + min(len(desc), DESC_MAX) + 4
            if own:
                check_links(skill, soft=True)
    synced = {os.path.basename(p.rstrip("/")) for p in glob.glob(os.path.join(HOME, ".claude", "skills", "synced", "*", "*", ""))}
    for name in sorted(set(seen) & synced):
        fail("skill %s has the same name as a skill synced from the shared claude.ai account: ours would hide "
             "colleagues' version on this Mac (decision 0008). Give ours its own name." % name)
    if listing > LISTING_WARN:
        warn("our skill descriptions take %d characters of the skill listing (warning at %d); "
             "set rarely used skills to name-only in settings/claude-settings.json." % (listing, LISTING_WARN))
    return len(seen), listing


def check_caps():
    """The caps in caps.json (decision 0016): our skills' size with its pins, each project memory index and the
    entry file."""
    try:
        with open(CAPS, encoding="utf-8") as f:
            caps = json.load(f)
    except OSError:
        fail("caps.json is missing: it holds every cap check.py enforces (decision 0016). Restore it from git.")
        return
    except ValueError as e:
        fail("caps.json isn't valid JSON (%s): it's locked, so fix it with the user's yes." % e)
        return
    check_cap_entries(caps, [])
    check_skill_caps(caps)
    check_memory_caps(caps)
    check_entry_file(caps)
    check_start_cost_caps(caps)


def check_cap_entries(node, where):
    """Every cap carries its value, the date it was set and why."""
    if not isinstance(node, dict):
        return
    if "cap" in node:
        lacks = []
        if not (cap_of(node) or 0) > 0:
            lacks.append("a whole number ('cap')")
        try:
            datetime.date.fromisoformat(str(node.get("set", "")))
        except ValueError:
            lacks.append("the date it was set ('set': 'YYYY-MM-DD')")
        if not str(node.get("reason", "")).strip():
            lacks.append("why it was set ('reason')")
        if lacks:
            fail("caps.json %s: the cap lacks %s." % (".".join(where) or "(top)", " and ".join(lacks)))
    for key, child in node.items():
        check_cap_entries(child, where + [key])


def cap_of(entry):
    """The number in a cap entry ({'cap': N, ...}), or None."""
    value = entry.get("cap") if isinstance(entry, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def committed_pins():
    """The skill pins in caps.json as last committed, or None before its first commit."""
    p = subprocess.run(["git", "-C", REPO, "show", "HEAD:caps.json"], capture_output=True, text=True)
    if p.returncode != 0:
        return None
    try:
        pins = json.loads(p.stdout).get("skill", {}).get("pins", {})
    except (ValueError, AttributeError):
        return None
    return pins if isinstance(pins, dict) else None


def check_skill_caps(caps):
    """Our SKILL.md over the cap fails and vendor/'s warns. A pinned skill may not pass its pin; a pin only goes
    down and the pin list can't grow, measured against the last commit."""
    entry = caps.get("skill")
    cap = cap_of(entry)
    if cap is None:
        fail("caps.json has no skill cap ('skill': {'cap': ..., 'set': ..., 'reason': ...}).")
        return
    pins = entry.get("pins") or {}
    before = committed_pins()
    if before is not None:
        for name in sorted(pins):
            if name not in before:
                fail("caps.json pins %s, which the last commit didn't: the pin list can't grow. Bring the skill "
                     "under %d characters instead (move reference into references/)." % (name, cap))
            elif (cap_of(pins[name]) or 0) > (cap_of(before[name]) or 0):
                fail("caps.json raises %s's pin from %s to %s: a pin only goes down." % (
                    name, cap_of(before[name]), cap_of(pins[name])))
    ours = set()
    for kind in ("skills", "vendor"):
        for path in sorted(glob.glob(os.path.join(REPO, kind, "*", "SKILL.md"))):
            name = os.path.basename(os.path.dirname(path))
            if name.startswith(("_", ".")):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                size = len(f.read())
            if kind == "vendor":
                if size > cap:
                    warn("%s is %d characters, over the %d cap on our skills: it loads in full each time it's used."
                         % (rel(path), size, cap))
                continue
            ours.add(name)
            pin = cap_of(pins.get(name))
            if pin is None:
                if size > cap:
                    fail("%s is %d characters (cap %d, caps.json): move reference into references/ or a card. "
                         "The pin list can't grow." % (rel(path), size, cap))
            elif size > pin:
                fail("%s is %d characters, past its pin of %d (caps.json): cut it back; a pin only goes down."
                     % (rel(path), size, pin))
            elif size <= cap:
                warn("%s is %d characters, under the %d cap: take its pin (%d) out of caps.json, with the user's yes."
                     % (rel(path), size, cap, pin))
            elif size < pin:
                warn("%s shrank to %d characters, under its pin of %d: lower the pin in caps.json to %d, with the "
                     "user's yes." % (rel(path), size, pin, size))
    for name in sorted(set(pins) - ours):
        warn("caps.json pins %s, which isn't in skills/: take the pin out, with the user's yes." % name)


def check_memory_caps(caps):
    """Each project memory index loads into the lead and every worker in its project; over the cap warns."""
    cap = cap_of(caps.get("memory_index"))
    if cap is None:
        fail("caps.json has no memory_index cap ('memory_index': {'cap': ..., 'set': ..., 'reason': ...}).")
        return
    for path in sorted(glob.glob(os.path.join(HOME, ".claude", "projects", "*", "memory", "MEMORY.md"))):
        with open(path, encoding="utf-8", errors="replace") as f:
            size = len(f.read())
        if size > cap:
            warn("~/%s is %d characters (cap %d, caps.json): keep facts about the user; project rules go to the "
                 "brand skill or house rules, tool tips to the worker that uses the tool." % (os.path.relpath(path, HOME), size, cap))


def check_entry_file(caps):
    """The entry file (CLAUDE.md) loads into the lead and every worker (decision 0025): over its cap fails; 10% or
    more under it warns, so the gardener proposes the lower cap. Every skill and worker its Where to go table names
    must exist."""
    cap = cap_of(caps.get("entry_file"))
    if cap is None:
        fail("caps.json has no entry_file cap ('entry_file': {'cap': ..., 'set': ..., 'reason': ...}).")
        return
    with open(os.path.join(REPO, "CLAUDE.md"), encoding="utf-8") as f:
        text = f.read()
    size = len(text)
    if size > cap:
        fail("CLAUDE.md is %d characters (cap %d, caps.json): it loads into the lead and every worker. Move the "
             "detail to the skill or file that uses it, or cut a line as long as the one you add." % (size, cap))
    elif size <= cap * (1 - ENTRY_ROOM):
        warn("CLAUDE.md is %d characters, 10%% or more under its cap of %d: lower the cap in caps.json to %d, "
             "with the user's yes." % (size, cap, -(-size // 100) * 100))
    check_where_to_go(text)


def check_where_to_go(text):
    """Each bare name in backticks in the Where to go table's last column is a skill (skills/, vendor/, or synced
    from the claude.ai account on this Mac) or a worker (agents/)."""
    m = re.search(r"^## Where to go[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    rows = [l for l in (m.group(1) if m else "").splitlines() if l.startswith("|") and not re.match(r"^\|[\s|:-]*$", l)]
    if len(rows) < 2:
        fail("CLAUDE.md has no Where to go table ('## Where to go', then '| Request | Go to |' and a row per kind "
             "of request): it's how the lead finds the skill or worker for a request.")
        return
    synced = os.path.join(HOME, ".claude", "skills", "synced", "*", "%s", "SKILL.md")
    for row in rows[1:]:
        for name in TABLE_NAME.findall(row.rstrip(" |").rsplit("|", 1)[-1]):
            if not (os.path.isfile(os.path.join(REPO, "skills", name, "SKILL.md"))
                    or os.path.isfile(os.path.join(REPO, "vendor", name, "SKILL.md"))
                    or os.path.isfile(os.path.join(REPO, "agents", name + ".md"))
                    or glob.glob(synced % name)):
                fail("CLAUDE.md's Where to go table names `%s`, which is no skill in skills/, vendor/ or the synced "
                     "account skills, and no worker in agents/: fix the row, or bring the skill back." % name)


def lead_agent():
    """The agent the settings start every session as ('agent' in settings/claude-settings.json, decision 0026)."""
    try:
        with open(os.path.join(REPO, "settings", "claude-settings.json"), encoding="utf-8") as f:
            return json.load(f).get("agent")
    except (OSError, ValueError, AttributeError):
        return None


def agent_names():
    return sorted(os.path.splitext(os.path.basename(a))[0] for a in glob.glob(os.path.join(REPO, "agents", "*.md")))


def check_start_cost_caps(caps):
    """Every agent in agents/ has a start-cost cap with the dated readings it was set from, never above 65k for the
    lead or 30k for a worker (decision 0027). Start cost can't be measured at commit; the gardener reads it weekly."""
    table = caps.get("start_cost")
    table = table if isinstance(table, dict) else {}
    names, lead = agent_names(), lead_agent()
    for name in names:
        entry = table.get(name)
        cap = cap_of(entry)
        if cap is None:
            fail("agents/%s.md has no start-cost cap in caps.json ('start_cost': {'%s': {'cap': ..., 'set': ..., "
                 "'reason': ..., 'readings': [...]}}): measure three runs with a one-line brief (first-turn tokens "
                 "in its session record) and set the lowest, rounded up to the next 1,000 (decision 0027)."
                 % (name, name))
            continue
        kind = "lead" if name == lead else "worker"
        if cap > START_COST_MOST[kind]:
            fail("caps.json start_cost.%s is %d tokens, above the %d a %s's start cost may reach (decision 0027): "
                 "cut what it loads (its tool list, the files it reads at start) instead." % (
                     name, cap, START_COST_MOST[kind], kind))
        readings = entry.get("readings")
        if not isinstance(readings, list) or not readings or not all(dated_reading(r) for r in readings):
            fail("caps.json start_cost.%s: the cap lacks its readings ('readings': [{'date': 'YYYY-MM-DD', 'tokens': "
                 "N}, ...]), one per measured run it was set from." % name)
    for name in sorted(k for k, v in table.items() if isinstance(v, dict) and k not in names):
        warn("caps.json has a start-cost cap for %s, which isn't in agents/: take it out, with the user's yes." % name)


def dated_reading(r):
    if not isinstance(r, dict) or not (cap_of({"cap": r.get("tokens")}) or 0) > 0:
        return False
    try:
        datetime.date.fromisoformat(str(r.get("date", "")))
    except ValueError:
        return False
    return True


def check_cards():
    today = datetime.date.today()
    for card in sorted(glob.glob(os.path.join(REPO, "skills", "models", "elevenlabs-route", "cards", "*.md"))):
        with open(card, encoding="utf-8") as f:
            check_model_ids(card, f.read())
    for card in sorted(glob.glob(os.path.join(REPO, "skills", "models", "cards", "*.md"))):
        with open(card, encoding="utf-8") as f:
            text = f.read()
        check_model_ids(card, text)
        m = re.search(r"[Cc]hecked:?\s*(\d{4}-\d{2}-\d{2})", "\n".join(text.splitlines()[:6]))
        if not m:
            fail("%s has no 'Checked: YYYY-MM-DD' in its first lines." % rel(card))
        else:
            age = (today - datetime.date.fromisoformat(m.group(1))).days
            if age > CARD_MAX_AGE_DAYS:
                warn("%s was checked %d days ago: re-check limits and prices before trusting it." % (rel(card), age))
        learned = re.search(r"^## What we learned\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        if learned and len([l for l in learned.group(1).splitlines() if l.strip()]) > LEARNED_WARN_LINES:
            warn("%s: 'What we learned' has over %d lines; the gardener should condense it." % (rel(card), LEARNED_WARN_LINES))


CARD_TOOL = re.compile(r"`([a-z][a-z0-9_]*)(?:`|\()")  # a backticked name, or one called with arguments


def check_card_tools():
    """Every tool a model card names is on shot-maker's tool list (decision 0017; mechanics in scripts). A backticked name in a
    card counts as a tool when the desktop app lists a tool by that name on a connector shot-maker uses; the
    app's list comes from settings/connectors.py, which reads it from the newest session file."""
    agent = os.path.join(REPO, "agents", "shot-maker.md")
    script = os.path.join(REPO, "settings", "connectors.py")
    if not (os.path.isfile(agent) and os.path.isfile(script)):
        return
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("harness_connectors", script)
        con = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(con)
        t = con.table()
        _, snap = con.snapshot()
    except (Exception, SystemExit) as e:
        warn("model cards' tools not checked against shot-maker's list: settings/connectors.py failed (%s)." % e)
        return
    keys, _ = frontmatter(agent)
    mine, services, whole = set(), set(), set()
    for item in (keys or {}).get("tools", "").split(","):
        parts = item.strip().split("__")
        if parts[0] != "mcp" or len(parts) not in (2, 3) or parts[1] not in con.owners(t):
            continue
        services.add(con.owners(t)[parts[1]][0])
        if len(parts) == 2 or parts[2] == "*":
            whole.add(con.owners(t)[parts[1]][0])  # the whole server (decision 0033): every tool it lists is on the list
        else:
            mine.add(parts[2])
    catalog = {}
    for s in sorted(services):
        listed = [u for u in con.all_ids(t["connectors"][s]) if u in snap]
        if not listed:
            warn("model cards' tools not checked for %s: no desktop-app session on this Mac lists its tools." % s)
        for u in listed:
            if s in whole:
                mine.update(snap[u]["tools"])
            for x in snap[u]["tools"]:
                catalog.setdefault(x, s)
    cards = sorted(glob.glob(os.path.join(REPO, "skills", "models", "cards", "*.md")) +
                   glob.glob(os.path.join(REPO, "skills", "models", "elevenlabs-route", "cards", "*.md")))
    for card in cards:
        seen = set()
        with open(card, encoding="utf-8", errors="replace") as f:
            for n, line in enumerate(f, 1):
                for name in CARD_TOOL.findall(line):
                    if name in catalog and name not in mine and name not in seen:
                        seen.add(name)
                        fail("%s:%d names %s, a tool on %s that isn't on shot-maker's tool list: add it to shot-maker in "
                             "agents/connector-tools.json and run python3 ~/creative-harness/settings/connectors.py "
                             "write, or reword the card." % (rel(card), n, name, catalog[name]))


def check_model_ids(card, text):
    """The money gate finds a call's card by this line (hooks/card_check.py, decision 0011)."""
    m = MODEL_IDS.search("\n".join(text.splitlines()[:15]))
    if not m or not re.search(r"`[^`]+`", m.group(1)):
        fail("%s has no 'Model ids:' line in its first lines: list every id its routes call the model by, each in "
             "backticks, or the money gate blocks every call to it." % rel(card))


def check_links(path, soft=False):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)  # examples in inline code aren't links
    for target in LINK.findall(text):
        target = target.strip("<>").split("#")[0]
        if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith(("/", "~", "$")):
            continue
        if not os.path.exists(os.path.join(os.path.dirname(path), target)):
            (warn if soft else fail)("%s links to %s, which doesn't exist." % (rel(path), target))


def tracked_files():
    out = subprocess.run(["git", "-C", REPO, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, text=True).stdout
    return [f for f in out.split("\0") if f]


def check_files():
    for f in tracked_files():
        path = os.path.join(REPO, f)
        if not os.path.isfile(path):
            continue
        size = os.path.getsize(path)
        if size > BIG_FILE_FAIL:
            fail("%s is %d MB: GitHub refuses files over 100 MB and the repo syncs to every Mac." % (f, size >> 20))
        elif size > BIG_FILE_WARN:
            warn("%s is %d MB." % (f, size >> 20))
        if size < 2 * 2 ** 20 and not f.startswith(("retired/", "backups/")):
            try:
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
            except (UnicodeDecodeError, OSError):
                continue
            if SECRET.search(text):
                fail("%s contains something that looks like a key or token: keys live in the Keychain." % f)


def check_agents():
    for a in sorted(glob.glob(os.path.join(REPO, "agents", "*.md"))):
        keys, _ = frontmatter(a)
        name = os.path.splitext(os.path.basename(a))[0]
        if keys is None or not keys.get("description"):
            fail("%s needs frontmatter with a description." % rel(a))
        elif keys.get("name") != name:
            fail("%s: name '%s' differs from the file name." % (rel(a), keys.get("name")))


def tool_names(value):
    """The names on a tools: or disallowedTools: line, written as a comma list or a YAML list."""
    return [t for t in re.split(r"[\s,\[\]'\"]+", value or "") if t and t != "-"]


def check_agent_tools():
    """The structural causes of a jump in start cost (decision 0027): a worker without a tools: line loads every tool
    in the session; connector tools without ToolSearch load in full; the Skill tool loads the skill list. The lead
    (the agent the settings start every session as) keeps every tool but the ones it hides, so its disallowedTools
    line is its tool list."""
    lead = lead_agent()
    for a in sorted(glob.glob(os.path.join(REPO, "agents", "*.md"))):
        keys, _ = frontmatter(a)
        if keys is None:
            continue  # check_agents names it
        name = os.path.splitext(os.path.basename(a))[0]
        tools = tool_names(keys.get("tools"))
        if name == lead:
            if not tools and not tool_names(keys.get("disallowedTools")):
                fail("%s, the lead, has no tool list: give it a disallowedTools: line with what it hides (every "
                     "connector, written by settings/connectors.py write) or a tools: line (decision 0027)." % rel(a))
            continue
        if not tools:
            fail("%s has no tools: line%s: a worker without one loads every tool in the session (Artifact alone is "
                 "~12.5k tokens). Name each tool it uses (decision 0027)." % (
                     rel(a), " (disallowedTools isn't a tool list)" if keys.get("disallowedTools") else ""))
            continue
        mcp = [t for t in tools if t.startswith("mcp__")]
        if mcp and "ToolSearch" not in tools:
            fail("%s lists %d connector or server tools (%s) without ToolSearch: without it they load in full at "
                 "start instead of by name. Add ToolSearch to its tools: line (decision 0027)." % (
                     rel(a), len(mcp), mcp[0] + (", ..." if len(mcp) > 1 else "")))
        if any(t == "Skill" or t.startswith("Skill(") for t in tools):
            fail("%s lists the Skill tool: it loads the whole skill list into the worker. Take it out; "
                 "the lead's brief names each SKILL.md the worker reads (decisions 0020, 0027)." % rel(a))


def check_references():
    """Every ~/creative-harness/... and ~/.claude/skills|agents|hooks/... path written in our files exists."""
    for f in tracked_files():
        if f.startswith(REF_SKIP) or not f.endswith(REF_EXT) or f == "check.py" or f.startswith("tests/"):
            continue
        try:
            with open(os.path.join(REPO, f), encoding="utf-8") as fh:
                text = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        for m in PATH_REF.finditer(text):
            ref = m.group(1).rstrip(".:)'\"")
            if any(c in ref for c in "<>$…") or ref.endswith("-"):
                continue  # a placeholder such as <name> or $job
            if ref.startswith("~/creative-harness/"):
                target = os.path.join(REPO, ref[len("~/creative-harness/"):])
            else:
                target = os.path.join(HOME, ref[2:])
            if not os.path.exists(target):
                line = text.count("\n", 0, m.start()) + 1
                fail("%s:%d points at %s, which doesn't exist: fix the path, or move the file back." % (f, line, ref))


def check_key_access():
    """No script but the VidLab route reads the VidLab key (paid-api-guard can't see inside scripts)."""
    for f in tracked_files():
        if not f.endswith(SCRIPT_EXT) or f in VIDLAB_KEY_OK or f == "check.py" or f.startswith(("retired/", "backups/", "tests/")):
            continue
        try:
            with open(os.path.join(REPO, f), encoding="utf-8") as fh:
                text = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        m = VIDLAB_KEY.search(text)
        if m:
            fail("%s reads the VidLab key ('%s'): only skills/models/scripts/vidlab.py does, so every VidLab call "
                 "goes through the job's budget." % (f, m.group(0)[:60]))


def staged():
    out = subprocess.run(["git", "-C", REPO, "diff", "--cached", "--name-only"], capture_output=True, text=True).stdout
    return [f for f in out.splitlines() if f]


def check_approvals(files):
    branch = subprocess.run(["git", "-C", REPO, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    if branch != "main":
        return
    try:
        with open(APPROVALS, encoding="utf-8") as f:
            entries = json.load(f)
    except (OSError, ValueError):
        entries = []
    real_repo = os.path.realpath(REPO)
    recent = [os.path.realpath(e["path"]) for e in entries if e.get("at", 0) > time.time() - 86400]
    for f in files:
        if not any(f == p or f.startswith(p) for p in LOCKED):
            continue
        path = os.path.join(real_repo, f)
        if not any(path == r or path.startswith(r.rstrip("/") + "/") for r in recent):
            fail("%s is locked and has no approval from the last 24 hours: ask the user, then "
                 "python3 ~/creative-harness/harness.py approve %s --reason '...'." % (f, path))


def run_tests():
    # Tests run without git's hook variables: from a worktree, git gives the pre-commit hook GIT_DIR, and a
    # test's own git calls then act on this repo (2026-11-30: test_sync's `git init --bare` turned it bare).
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    for t in sorted(glob.glob(os.path.join(REPO, "tests", "test_*.py"))):
        p = subprocess.run([sys.executable, t], capture_output=True, text=True, cwd=REPO, env=env)
        if p.returncode != 0:
            fail("%s failed:\n%s" % (rel(t), (p.stdout + p.stderr).strip()[-600:]))


def main():
    args = sys.argv[1:]
    for doc in ["CLAUDE.md", "README.md", "skills/README.md"] + \
            sorted(rel(p) for p in glob.glob(os.path.join(REPO, "decisions", "*.md"))):
        if os.path.exists(os.path.join(REPO, doc)):
            check_links(os.path.join(REPO, doc))
    count, listing = check_skills()
    check_caps()
    check_cards()
    check_card_tools()
    check_agents()
    check_agent_tools()
    check_files()
    check_references()
    check_key_access()
    if "--staged" in args:
        files = staged()
        check_approvals(files)
        if any(f.startswith(CODE_PATHS) for f in files):
            run_tests()
    elif "--no-tests" not in args:
        run_tests()
    lines = ["WARN " + w for w in warns] + ["FAIL " + f for f in fails] + [
        "check: %d fail, %d warn · CLAUDE.md %d characters · %d skills · listing ~%d chars"
        % (len(fails), len(warns), entry_size(), count, listing)]
    print("\n".join(lines))
    keep_report(args, lines)
    sys.exit(1 if fails else 0)


def keep_report(args, lines):
    """The whole report of the last run, so a failed commit can be read afterwards even when its output was cut."""
    path = os.path.join(HOME, ".claude", "garden", "last-check.txt")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("%s · %s · check.py %s\n\n%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), REPO,
                                                      " ".join(args) or "(full)", "\n".join(lines)))
    except OSError:
        pass  # the report on screen is the one that counts; the copy is a convenience


if __name__ == "__main__":
    main()

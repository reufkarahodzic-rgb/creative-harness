#!/usr/bin/env python3
"""Connector ids live in one table, and this script writes every tool name from it (decision 0009).

  python3 ~/creative-harness/settings/connectors.py status            the table against the app, and every file with an old id
  python3 ~/creative-harness/settings/connectors.py refresh           take the app's current ids into the table
  python3 ~/creative-harness/settings/connectors.py write [--dry-run] write the workers' connector tool names and the allow rules
  python3 ~/creative-harness/settings/connectors.py check             the session-start check (hooks/sync.py runs it)

The table, settings/connectors.json, holds each claude.ai connector's current id. The desktop app names a
connector's tools mcp__<id>__<tool>, and a worker's tools: line resolves only that form there; the CLI names
them mcp__claude_ai_<Name>__<tool>. A tools: line gets the id form only, since the lead reads every worker's
line on every turn (decision 0032); disallowedTools: lines and allow rules get both forms. The id changes whenever someone adds the connector again, and it differs
between claude.ai accounts: a connector's "id" is its id on the table's "home" account (the company's), and
"accounts" maps each other account (organisation uuid) to its own id. Every worker line and allow rule carries
the ids of all accounts, so signing in with another account on this Mac breaks nothing. Nothing else holds an
id by hand: when it changes, `refresh` reads the new one from the desktop
app's own session files (field remoteMcpServersConfig, so no session has to load a connector), and `write`
puts it everywhere.

`write` takes each worker's connector tools by short name from agents/connector-tools.json and writes them
into the worker's tools: line (id form) or disallowedTools: line (both forms); '*' on a local server (Paper) is every tool its
server lists today, on a connector every tool the app lists for it, each written out by name. 'whole' is the
server itself as one entry (mcp__<id> for each account's id, mcp__Paper for a local server): the lead reads one
name instead of all of them, and a tool the server adds later comes in unseen, so it is only for a worker meant
to have every tool of that server (decision 0033). In a disallowedTools: line, '*' and 'whole' are both the
pattern mcp__<id>__*. Other entries in the line stay as written.
It also writes the allow rules ('allow' in the table) into settings/claude-settings.json and
~/.claude/settings.json, replacing rules that name an old id. Running it twice changes nothing.

Locked files (README, "Zones") are written only while the user's approval for them is open
(harness.py approve); otherwise the script says what it would change and how to approve. Agent files are
small edits of one line. `check` prints one line when something needs saying and nothing otherwise, and
always exits 0.
"""
import glob
import json
import os
import re
import select
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get(
    "HARNESS_REPO", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
CLAUDE = os.path.join(HOME, ".claude")
SESSIONS = os.path.expanduser(os.environ.get(
    "CLAUDE_APP_SESSIONS", os.path.join(HOME, "Library", "Application Support", "Claude", "claude-code-sessions")))
TABLE = os.path.join(REPO, "settings", "connectors.json")
CLAUDE_JSON = os.path.join(HOME, ".claude.json")
LISTS = os.path.join(REPO, "agents", "connector-tools.json")
APPROVALS = os.path.join(CLAUDE, "harness", "approvals.json")
USER_SETTINGS = os.path.join(CLAUDE, "settings.json")
LOCKED = [os.path.join(REPO, d) for d in ("settings", "hooks", "tests", "decisions")] + [
    USER_SETTINGS, os.path.join(CLAUDE, "settings.local.json")]
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
MCP_ID = re.compile(r"mcp__(" + UUID + r")")
BARE_ID = re.compile(UUID)
KEYS = ("tools", "disallowedTools")
WHOLE = "whole"   # a server's every tool, as one entry in a tools: line (decision 0033)


def short(path):
    return path.replace(HOME, "~", 1) if path.startswith(HOME + "/") else path


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def dump_json(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


# ---------- the table and the app ----------

def table():
    t = load_json(TABLE)
    if not t or "connectors" not in t:
        sys.exit("No table at %s." % short(TABLE))
    return t


def signed_in():
    """The signed-in claude.ai organisation's uuid (HARNESS_ORG for tests), or None."""
    return os.environ.get("HARNESS_ORG") or (
        (load_json(CLAUDE_JSON, {}) or {}).get("oauthAccount") or {}).get("organizationUuid")


def account(t):
    """The organisation whose ids count here: the signed-in one, else the table's home."""
    return signed_in() or t.get("home")


def at_home(t):
    return not t.get("home") or account(t) in (None, t.get("home"))


def here_id(t, c):
    """This connector's id on the account signed in now, or None when the table has none for it."""
    return c.get("id") if at_home(t) else c.get("accounts", {}).get(account(t))


def all_ids(c):
    """Its id on every account, home first."""
    out = [c["id"]] if c.get("id") else []
    return out + [u for u in c.get("accounts", {}).values() if u not in out]


def owners(t):
    """id or CLI name -> (connector, 'current' | 'former')."""
    out = {}
    for name, c in t["connectors"].items():
        for u in all_ids(c):
            out[u] = (name, "current")
        out[c["cli"]] = (name, "current")
        for old in c.get("former", []):
            out.setdefault(old, (name, "former"))
    return out


def snapshot():
    """(path, {uuid: {'name', 'tools'}}) from the newest desktop session file that lists connectors, among the
    signed-in organisation's sessions when it is known (the app keeps them under <account>/<organisation>/)."""
    files = glob.glob(os.path.join(SESSIONS, "*", signed_in() or "*", "local_*.json"))
    files.sort(key=lambda f: os.path.getmtime(f), reverse=True)
    for f in files[:40]:
        servers = (load_json(f, {}) or {}).get("remoteMcpServersConfig") or []
        if servers:
            return f, {s["uuid"]: {"name": s.get("name", ""), "tools": [x.get("name") for x in s.get("tools") or []]}
                       for s in servers if s.get("uuid")}
    return None, {}


def app_state(t, snap):
    """Per connector: (state, app ids). state is ok, changed, new (on this account, not in the table), missing
    or ambiguous."""
    out = {}
    for name, c in t["connectors"].items():
        ids = [u for u, s in snap.items() if s["name"] == c["app"]]
        mine = here_id(t, c)
        if mine and mine in ids:
            out[name] = ("ok", ids)
        elif not ids:
            out[name] = ("missing", ids)
        elif len(ids) == 1:
            out[name] = ("changed" if mine else "new", ids)
        else:
            out[name] = ("ambiguous", ids)
    return out


def local_tools(entry):
    """Tool names a local stdio MCP server lists (initialize, then tools/list)."""
    cmd = [os.path.expanduser(a) for a in entry["list"]]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def send(msg):
        p.stdin.write(json.dumps(msg) + "\n")
        p.stdin.flush()

    def answer(want, deadline):
        while time.time() < deadline:
            ready, _, _ = select.select([p.stdout], [], [], max(0, deadline - time.time()))
            if not ready:
                break
            line = p.stdout.readline()
            if not line:
                break
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if msg.get("id") == want:
                return msg
        raise RuntimeError("no answer from %s" % " ".join(entry["list"]))

    try:
        deadline = time.time() + 15
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "connectors.py", "version": "1"}}})
        answer(1, deadline)
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        names, cursor, n = [], None, 2
        while True:
            send({"jsonrpc": "2.0", "id": n, "method": "tools/list", "params": {"cursor": cursor} if cursor else {}})
            result = answer(n, deadline).get("result") or {}
            names += [x["name"] for x in result.get("tools", [])]
            cursor, n = result.get("nextCursor"), n + 1
            if not cursor:
                return names
    finally:
        p.kill()


# ---------- what to write ----------

def expand(t, snap, server, tools, key):
    """Full names for one connector or local server of a worker's list. A connector gets the id form of every
    account's id; a disallowedTools: line also gets the CLI form, so a tool kept from a worker stays kept in the
    CLI too (decision 0032). 'whole' in a tools: line is the server's own name, one entry per id (decision 0033)."""
    if isinstance(tools, str) and tools not in ("*", WHOLE):
        raise RuntimeError("%s: '%s' is neither '*', '%s' nor a list of tool names." % (server, tools, WHOLE))
    if server in t["connectors"]:
        c = t["connectors"][server]
        if tools in ("*", WHOLE) and key == "disallowedTools":
            tools = ["*"]
        elif tools == WHOLE:
            return ["mcp__%s" % u for u in all_ids(c)]
        elif tools == "*":
            listed = [u for u in all_ids(c) if u in snap]
            if not listed:
                raise RuntimeError("%s: '*' needs the app's list of its tools, and the newest session has none." % server)
            tools = snap[listed[0]]["tools"]
        ids = ["mcp__%s__%s" % (u, x) for u in all_ids(c) for x in tools]
        return ids + (["mcp__%s__%s" % (c["cli"], x) for x in tools] if key == "disallowedTools" else [])
    if server in t.get("local", {}):
        loc = t["local"][server]
        if tools in ("*", WHOLE) and key == "disallowedTools":
            tools = ["*"]
        elif tools == WHOLE:
            return ["mcp__%s" % loc["server"]]
        elif tools == "*":
            if "list" not in loc:
                raise RuntimeError("%s: '*' needs a list command in the table's 'local' entry." % server)
            tools = local_tools(loc)
        return ["mcp__%s__%s" % (loc["server"], x) for x in tools]
    raise RuntimeError("%s is neither a connector nor a local server in %s." % (server, short(TABLE)))


def missing_tools(t, snap, server, tools):
    """Short names the app doesn't list for this connector (empty when it can't tell)."""
    c = t["connectors"].get(server)
    mine = here_id(t, c) if c else None
    if not c or not isinstance(tools, list) or mine not in snap:
        return []
    have = set(snap[mine]["tools"])
    return [x for x in tools if x not in have]


def managed(entry, t, servers):
    """True when a list entry belongs to one of these connectors or local servers (any of their ids)."""
    parts = entry.split("__")
    if len(parts) < 2 or parts[0] != "mcp":
        return False
    own = owners(t).get(parts[1])
    if own and own[0] in servers:
        return True
    return any(parts[1] == t.get("local", {}).get(s, {}).get("server") for s in servers if s in t.get("local", {}))


def new_line(old_items, block, t, servers):
    kept, at = [], None
    for item in old_items:
        if managed(item, t, servers):
            if at is None:
                at = len(kept)
        else:
            kept.append(item)
    at = len(kept) if at is None else at
    return kept[:at] + block + kept[at:]


def frontmatter_line(text, key):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    lm = re.search(r"^%s:[ \t]*(.*)$" % re.escape(key), m.group(1), re.M)
    if not lm:
        return None
    return lm, m.start(1)


def plan_agents(t, snap, lists, notes):
    """{path: new text} for every agent file whose lines change."""
    changes = {}
    for worker, keys in lists.get("workers", {}).items():
        path = os.path.join(REPO, "agents", worker + ".md")
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except OSError:
            notes.append("agents/%s.md doesn't exist: its entry in %s is skipped." % (worker, os.path.basename(LISTS)))
            continue
        new = text
        for key in KEYS:
            if key not in keys:
                continue
            spec = keys[key]
            block = []
            for server, tools in spec.items():
                for x in missing_tools(t, snap, server, tools):
                    notes.append("%s: %s has no tool '%s' in the app's newest session." % (worker, server, x))
                block += expand(t, snap, server, tools, key)
            found = frontmatter_line(new, key)
            if found is None:
                head = re.match(r"^---\n(.*?)\n---\n", new, re.S)
                if not head:
                    notes.append("agents/%s.md has no frontmatter: skipped." % worker)
                    continue
                line = "%s: %s" % (key, ", ".join(block))
                new = new[:head.end(1)] + "\n" + line + new[head.end(1):]
                continue
            lm, offset = found
            if not lm.group(1).strip():
                notes.append("agents/%s.md: write %s: as one line, not a YAML list; skipped." % (worker, key))
                continue
            items = [x.strip() for x in lm.group(1).split(",") if x.strip()]
            for item in items:
                m = MCP_ID.match(item)
                if m and m.group(1) not in owners(t):
                    notes.append("%s: '%s' names an id that isn't in the table; it stays." % (worker, item[:60]))
            line = "%s: %s" % (key, ", ".join(new_line(items, block, t, set(spec))))
            new = new[:offset + lm.start()] + line + new[offset + lm.end():]
        if new != text:
            changes[path] = new
    for path in sorted(glob.glob(os.path.join(REPO, "agents", "*.md"))):
        text = changes.get(path)
        if text is None:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        new = text
        for key in KEYS:
            found = frontmatter_line(new, key)
            if found is None:
                continue
            lm, offset = found
            items = [x.strip() for x in lm.group(1).split(",") if x.strip()]
            fixed = []
            for item in items:
                item = current_name(item, t)
                if item not in fixed:
                    fixed.append(item)
            if fixed != items:
                line = "%s: %s" % (key, ", ".join(fixed))
                new = new[:offset + lm.start()] + line + new[offset + lm.end():]
        if new != text or path in changes:
            changes[path] = new
    return changes


def allow_rules(t):
    rules = []
    for c in t["connectors"].values():
        for pattern in c.get("allow", []):
            rules += ["mcp__%s__%s" % (u, pattern) for u in all_ids(c)] + ["mcp__%s__%s" % (c["cli"], pattern)]
    return rules


def current_name(name, t):
    """A tool name or rule with a connector's former id put back under its current id; anything else as it is."""
    parts = name.split("__")
    if len(parts) < 2 or parts[0] != "mcp":
        return name
    own = owners(t).get(parts[1])
    if own and own[1] == "former":
        c = t["connectors"][own[0]]
        parts[1] = here_id(t, c) or all_ids(c)[0]
        return "__".join(parts)
    return name


def plan_settings(path, t):
    """New text for a settings file when a permission rule names an old id or an allow rule from the table is
    missing; None when nothing changes. Rules of the user's own stay, only their id is brought up to date."""
    data = load_json(path)
    if data is None:
        return None
    before = dump_json(data)
    perms = data.setdefault("permissions", {})
    for kind in ("allow", "ask", "deny"):
        if kind in perms:
            out = []
            for rule in perms[kind]:
                rule = current_name(rule, t)
                if rule not in out:
                    out.append(rule)
            perms[kind] = out
    allow = perms.setdefault("allow", [])
    add = [r for r in allow_rules(t) if r not in allow]
    if add:
        own = owners(t)
        ours = [i for i, r in enumerate(allow) if r.startswith("mcp__") and r.split("__")[1] in own]
        at = ours[-1] + 1 if ours else len(allow)
        perms["allow"] = allow[:at] + add + allow[at:]
    after = dump_json(data)
    return after if after != before else None


# ---------- locked files ----------

def is_locked(path):
    real = os.path.realpath(path)
    return any(real == os.path.realpath(d) or real.startswith(os.path.realpath(d).rstrip("/") + "/") for d in LOCKED)


def approved(path):
    real = os.path.realpath(path)
    now = time.time()
    for e in load_json(APPROVALS, []) or []:
        target = os.path.realpath(os.path.expanduser(e.get("path", "")))
        if e.get("until", 0) >= now and (real == target or real.startswith(target.rstrip("/") + "/")):
            return True
    return False


def save(path, text, dry):
    """Writes a planned change; returns 'written', 'would write' or 'needs approval'."""
    if dry:
        return "would write"
    if is_locked(path) and not approved(path):
        return "needs approval"
    if path == USER_SETTINGS and os.path.exists(path):
        shutil.copy2(path, path + ".backup-" + time.strftime("%Y%m%d-%H%M%S"))
    path = os.path.realpath(path)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    return "written"


def diff_lines(old, new):
    """A short account of a change: long comma lists by what came in and went out, other lines as they are."""
    import difflib
    a, b = old.splitlines(), new.splitlines()
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        pairs = list(zip(a[i1:i2], b[j1:j2])) if op == "replace" else []
        for x, y in pairs:
            ax, by = [i.strip() for i in x.split(",")], [i.strip() for i in y.split(",")]
            if len(ax) > 3 or len(by) > 3:
                gone, came = [i for i in ax if i not in by], [i for i in by if i not in ax]
                out.append("    %s: %d out, %d in%s" % (y.split(":")[0].strip(), len(gone), len(came),
                                                       ", new order" if not gone and not came else ""))
                out += ["    - " + g for g in gone[:20]] + ["    + " + c for c in came[:20]]
                if len(gone) > 20 or len(came) > 20:
                    out.append("    …")
            else:
                out += ["    - " + x.strip(), "    + " + y.strip()]
        out += ["    - " + x.strip()[:160] for x in a[i1 + len(pairs):i2]]
        out += ["    + " + y.strip()[:160] for y in b[j1 + len(pairs):j2]]
    return out


# ---------- old ids in files ----------

def scanned_files(project):
    files = sorted(glob.glob(os.path.join(REPO, "agents", "*.md")))
    files += [os.path.join(REPO, "settings", "claude-settings.json")]
    files += sorted(glob.glob(os.path.join(CLAUDE, "agents", "*.md")))
    files += [USER_SETTINGS, os.path.join(CLAUDE, "settings.local.json")]
    if project:
        files += sorted(glob.glob(os.path.join(project, ".claude", "agents", "*.md")))
        files += [os.path.join(project, ".claude", "settings.json"), os.path.join(project, ".claude", "settings.local.json")]
    hooks = sorted(glob.glob(os.path.join(REPO, "hooks", "*.py")))
    seen, out = set(), []
    for f in files + hooks:
        real = os.path.realpath(f)
        if os.path.isfile(real) and real not in seen:
            seen.add(real)
            out.append((f, f in hooks))
    return out


def old_ids(t, project):
    """[(file, what)] for every agent or settings file that names an old or unknown id, and every hook that
    names a connector by id but not by its current one. Hooks may keep a former id beside the current one:
    a gate that knows more ids misses fewer calls."""
    own = owners(t)
    found = []
    for path, is_hook in scanned_files(project):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        if is_hook:
            ids = set(BARE_ID.findall(text))
            for name, c in t["connectors"].items():
                current = set(all_ids(c))
                theirs = ids & (current | set(c.get("former", [])))
                if theirs and not ids & current:
                    found.append((path, "%s only by its old id %s, not %s" % (name, sorted(theirs)[0][:8], all_ids(c)[0][:8])))
            continue
        olds = {}
        for u in MCP_ID.findall(text):
            name, state = own.get(u, (None, "unknown"))
            if state != "current":
                olds.setdefault((name, u), 0)
                olds[(name, u)] += 1
        for (name, u), n in sorted(olds.items(), key=lambda x: (x[0][0] or "", x[0][1])):
            what = ("old %s id %s, now %s" % (name, u[:8], all_ids(t["connectors"][name])[0][:8]) if name
                    else "id %s, which isn't in the table" % u[:8])
            found.append((path, what))
    return found


# ---------- commands ----------

def cmd_status(project):
    t = table()
    path, snap = snapshot()
    print("Table: %s (checked %s)" % (short(TABLE), t.get("checked", "?")))
    org = account(t)
    label = (t.get("accounts", {}).get(org) or {}).get("label") or ("home" if at_home(t) else "not in the table")
    print("Account: %s (%s)" % (org or "unknown", label))
    print("App: %s" % (short(path) if path else "no desktop session file found"))
    state = app_state(t, snap)
    for name, c in t["connectors"].items():
        s, ids = state[name]
        mine = here_id(t, c)
        n = len(snap[mine]["tools"]) if mine in snap else 0
        more = {"ok": "%d tools" % n, "missing": "not in the app's newest session",
                "changed": "the app has %s" % ", ".join(ids), "new": "on this account as %s" % ", ".join(ids),
                "ambiguous": "the app has several: %s" % ", ".join(ids)}[s]
        print("  %-15s %-36s  %-9s %s" % (name, mine or "-", s, more))
    known = {c["app"] for c in t["connectors"].values()}
    other = sorted({s["name"] for s in snap.values()} - known)
    if other:
        print("  Not in the table (no worker names them): " + ", ".join(other))
    for name, loc in t.get("local", {}).items():
        if "list" in loc:
            try:
                print("  %-15s mcp__%s__…  %d tools from its server" % (name, loc["server"], len(local_tools(loc))))
            except (OSError, RuntimeError) as e:
                print("  %-15s mcp__%s__…  its server didn't answer: %s" % (name, loc["server"], e))
        else:
            print("  %-15s mcp__%s__…  (names given one by one)" % (name, loc["server"]))
    found = old_ids(t, project)
    print("Files with an old id: " + ("none" if not found else ""))
    for f, what in found:
        print("  %s: %s" % (short(f), what))


def cmd_refresh(dry):
    t = table()
    path, snap = snapshot()
    if not snap:
        sys.exit("No desktop session file lists connectors; nothing to compare.")
    changed, org = [], account(t)
    for name, (s, ids) in app_state(t, snap).items():
        c = t["connectors"][name]
        if s in ("changed", "new"):
            old, new = here_id(t, c), ids[0]
            c["former"] = ([old] if old else []) + [x for x in c.get("former", []) if x not in (old, new)]
            changed.append("%s: %s -> %s" % (name, old or "none on this account", new))
            if at_home(t):
                c["id"] = new
            else:
                c.setdefault("accounts", {})[org] = new
                t.setdefault("accounts", {}).setdefault(org, {"label": "added by refresh"})
        elif s == "ambiguous":
            print("%s: the app has several connectors by that name (%s); pick one by hand." % (name, ", ".join(ids)))
        elif s == "missing":
            print("%s: not in the app's newest session; its id stays." % name)
    if not changed:
        print("The table matches the app (%s)." % short(path))
        return 0
    t["checked"] = time.strftime("%Y-%m-%d")
    print("\n".join(changed))
    result = save(TABLE, dump_json(t), dry)
    print("%s: %s" % (short(TABLE), result))
    if result == "needs approval":
        print("Ask the user, then: python3 ~/creative-harness/harness.py approve %s --reason '<connector> has a new id'"
              % short(os.path.dirname(TABLE)))
        return 1
    if result == "written":
        print("Now run: python3 ~/creative-harness/settings/connectors.py write")
    return 0


def cmd_write(dry):
    t = table()
    lists = load_json(LISTS, {}) or {}
    _, snap = snapshot()
    notes = []
    for name, (state, ids) in app_state(t, snap).items() if snap else []:
        if state in ("changed", "new"):
            notes.append("%s is %s in the app but %s in the table: run refresh first."
                         % (name, ids[0], here_id(t, t["connectors"][name]) or "not"))
    try:
        plans = plan_agents(t, snap, lists, notes)
    except (OSError, RuntimeError) as e:
        sys.exit("Nothing written: %s" % e)
    for path in (os.path.join(REPO, "settings", "claude-settings.json"), USER_SETTINGS):
        new = plan_settings(path, t)
        if new is not None:
            plans[path] = new
    for n in notes:
        print("note: " + n)
    if not plans:
        print("Nothing to change: every worker line and allow rule matches the table.")
        return 0
    waiting = []
    for path, new in plans.items():
        with open(path, encoding="utf-8") as f:
            old = f.read()
        result = save(path, new, dry)
        print("%s: %s" % (short(path), result))
        print("\n".join(diff_lines(old, new)))
        if result == "needs approval":
            waiting.append(path)
    if waiting:
        print("Locked, so not written. Ask the user, then for each: python3 ~/creative-harness/harness.py approve "
              "<path> --reason '<connector> has a new id' and run write again:")
        for w in waiting:
            print("  " + short(w))
        return 1
    return 0


def cmd_check(project):
    """The session-start check: one line, or nothing."""
    t = load_json(TABLE)
    if not t or "connectors" not in t:
        return
    parts, behind = [], False
    _, snap = snapshot()
    if snap:
        for name, (s, ids) in app_state(t, snap).items():
            if s == "changed":
                parts.append("%s is %s in the app but %s in the table" % (name, ids[0], here_id(t, t["connectors"][name])))
            elif s == "new":
                parts.append("%s is on this account as %s, not in the table" % (name, ids[0]))
            elif s == "ambiguous":
                parts.append("the app has %d %s connectors, none with the table's id" % (len(ids), name))
            behind = behind or s in ("changed", "new", "ambiguous")
    found = old_ids(t, project)
    if found:
        parts.append("old ids in " + "; ".join("%s (%s)" % (short(f), what) for f, what in found))
    if parts:
        steps = "refresh, then write" if behind else "write"
        written = [os.path.realpath(p) for p in [os.path.join(REPO, "settings", "claude-settings.json"), USER_SETTINGS]
                   + glob.glob(os.path.join(REPO, "agents", "*.md"))]
        by_hand = sorted({short(f) for f, _ in found if os.path.realpath(f) not in written})
        print("Connector ids: " + "; ".join(parts) + ". Fix: python3 ~/creative-harness/settings/connectors.py "
              + steps + ("; by hand: " + ", ".join(by_hand) if by_hand else "")
              + "; locked files take the user's yes first (harness.py approve). Tell the user.")


def main():
    args = sys.argv[1:]
    cmd = args[0] if args else "status"
    dry = "--dry-run" in args
    project = None
    if "--project" in args and args.index("--project") + 1 < len(args):
        project = args[args.index("--project") + 1]
    if cmd == "status":
        cmd_status(project)
    elif cmd == "refresh":
        sys.exit(cmd_refresh(dry))
    elif cmd == "write":
        sys.exit(cmd_write(dry))
    elif cmd == "check":
        try:
            cmd_check(project)
        except Exception as e:  # a broken check must not stop a session
            print("Connector ids: the check failed (%s)." % e)
        sys.exit(0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

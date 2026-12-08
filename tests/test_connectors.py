#!/usr/bin/env python3
"""Checks settings/connectors.py and the session-start check in hooks/sync.py on a made-up harness: a temp
repo, home and desktop-app session folder, so nothing real is read or written.

  python3 tests/test_connectors.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "settings", "connectors.py")
SYNC = os.path.join(HERE, "..", "hooks", "sync.py")

import uuid


def fake(hexpair):
    """A UUID-shaped id made at run time: its first eight characters are the pair repeated, so the output is readable."""
    return str(uuid.UUID(int=int(hexpair, 16) << 96))


MAG, MAG_OLD = fake("12"), fake("36")
ELV, ELV_OLD, ELV_NEW = (fake("28"), fake("27"),
                         fake("31"))
ELV_B = fake("34")
DBX = fake("14")
STRANGER = fake("39")

STUB_SERVER = r'''
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    if m.get("method") == "initialize":
        r = {"protocolVersion": "2025-06-18", "capabilities": {}, "serverInfo": {"name": "stub", "version": "1"}}
    elif m.get("method") == "tools/list":
        r = {"tools": [{"name": "get_guide"}, {"name": "write_html"}]}
    else:
        continue
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
'''


def setup():
    base = tempfile.mkdtemp(prefix="connectors-test-")
    repo, home, apps, project = (os.path.join(base, n) for n in ("repo", "home", "apps", "project"))
    for d in (os.path.join(repo, "settings"), os.path.join(repo, "agents"), os.path.join(repo, "hooks"),
              os.path.join(home, ".claude", "agents"), os.path.join(home, ".claude", "harness"),
              os.path.join(apps, "acct", "org"), os.path.join(project, ".claude", "agents")):
        os.makedirs(d)
    shutil.copy(SCRIPT, os.path.join(repo, "settings", "connectors.py"))
    stub = os.path.join(base, "stub_server.py")
    write(stub, STUB_SERVER)
    table = {"connectors": {
        "Magnific": {"app": "Magnific", "cli": "claude_ai_Magnific", "id": MAG, "former": [MAG_OLD], "allow": ["*"]},
        "ElevenLabs": {"app": "ElevenLabs", "cli": "claude_ai_ElevenLabs", "id": ELV, "former": [ELV_OLD],
                       "allow": ["creative_*"]},
        "cloud drive": {"app": "cloud drive MCP", "cli": "claude_ai_cloud drive_MCP", "id": DBX, "former": []}},
        "local": {"Paper": {"server": "Paper", "list": [sys.executable, stub]}}}
    write(os.path.join(repo, "settings", "connectors.json"), json.dumps(table, indent=2) + "\n")
    lists = {"workers": {
        "maker": {"tools": {"Magnific": ["images_generate", "simulate_cost"], "ElevenLabs": ["creative_list_voices"]}},
        "designer": {"tools": {"Paper": "*"}},
        "side": {"disallowedTools": {"Magnific": "*", "cloud drive": "*"}}}}
    write(os.path.join(repo, "agents", "connector-tools.json"), json.dumps(lists, indent=2) + "\n")
    agent(repo, "maker", "tools: Read, Bash, mcp__%s__images_generate, mcp__claude_ai_Magnific__images_generate, "
          "mcp__Claude_Browser__navigate" % MAG_OLD)
    agent(repo, "designer", "tools: Read, ToolSearch")
    agent(repo, "side", "disallowedTools: Agent, mcp__%s__*" % MAG)
    agent(repo, "plain", "tools: Read, mcp__%s__creative_list_voices" % ELV_OLD)  # not in the lists file
    write(os.path.join(repo, "settings", "claude-settings.json"), json.dumps({"permissions": {"allow": [
        "Bash(ffmpeg *)", "mcp__%s__*" % MAG, "mcp__claude_ai_Magnific__*", "mcp__%s__creative_*" % ELV_OLD]}}, indent=2) + "\n")
    write(os.path.join(home, ".claude", "settings.json"), json.dumps({"permissions": {
        "allow": ["mcp__%s__search" % DBX, "mcp__%s__creative_*" % ELV_OLD, "mcp__%s__creative_*" % ELV],
        "deny": ["Bash(git push -f*)"]}, "model": "opus"}, indent=2) + "\n")
    write(os.path.join(repo, "hooks", "gate.py"), 'IDS = {"%s", "%s"}\n' % (ELV_OLD, ELV))
    snap(apps, {MAG: ("Magnific", ["images_generate", "simulate_cost"]), ELV: ("ElevenLabs", ["creative_list_voices"]),
                DBX: ("cloud drive MCP", ["search"])})
    env = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo, CLAUDE_APP_SESSIONS=apps)
    env.pop("CLAUDE_PROJECT_DIR", None)
    return base, repo, home, apps, project, env


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def agent(repo, name, line):
    write(os.path.join(repo, "agents", name + ".md"), "---\nname: %s\ndescription: test\n%s\nmodel: opus\n---\n\nBody.\n"
          % (name, line))


def snap(apps, servers, name="local_a.json"):
    data = {"remoteMcpServersConfig": [{"uuid": u, "name": n, "url": "https://x", "tools": [{"name": t} for t in tools]}
                                       for u, (n, tools) in servers.items()]}
    path = os.path.join(apps, "acct", "org", name)
    write(path, json.dumps(data))
    t = time.time() + len(os.listdir(os.path.dirname(path)))
    os.utime(path, (t, t))


def approve(home, *paths):
    entries = [{"path": p, "reason": "test", "at": time.time(), "until": time.time() + 600} for p in paths]
    write(os.path.join(home, ".claude", "harness", "approvals.json"), json.dumps(entries))


def run(env, *args):
    p = subprocess.run([sys.executable, os.path.join(env["HARNESS_REPO"], "settings", "connectors.py")] + list(args),
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def line(repo, name, key="tools"):
    for l in read(os.path.join(repo, "agents", name + ".md")).splitlines():
        if l.startswith(key + ":"):
            return [x.strip() for x in l.split(":", 1)[1].split(",")]


def snapshot_files(*roots):
    out = {}
    for root in roots:
        for d, _, files in os.walk(root):
            for f in files:
                p = os.path.join(d, f)
                out[p] = read(p) if not f.endswith(".pyc") else ""
    return out


def main():
    base, repo, home, apps, project, env = setup()
    checks = []
    settings = os.path.join(repo, "settings", "claude-settings.json")
    user = os.path.join(home, ".claude", "settings.json")

    # The check names old ids in agent and settings files, and leaves a hook that knows the current id alone.
    write(os.path.join(project, ".claude", "agents", "local.md"), "---\nname: local\ndescription: t\ntools: mcp__%s__x\n---\n" % STRANGER)
    code, out = run(env, "check", "--project", project)
    checks.append(("check names an old id planted in an agent file", code == 0 and "agents/maker.md (old Magnific id 00000036" in out))
    checks.append(("check names old ids in both settings files",
                   "claude-settings.json (old ElevenLabs id 00000027" in out and "settings.json (old ElevenLabs" in out))
    checks.append(("check names an id the table doesn't know", "local.md (id 00000039, which isn't in the table)" in out))
    checks.append(("a hook with the current id beside an old one isn't named", "gate.py" not in out))
    checks.append(("table matching the app: the fix is write alone", "connectors.py write;" in out))

    # Without approvals, write changes the agents and leaves the locked settings files alone.
    before_settings, before_user = read(settings), read(user)
    code, out = run(env, "write")
    checks.append(("locked files wait for an approval", code == 1 and read(settings) == before_settings
                   and read(user) == before_user and "needs approval" in out))
    maker = line(repo, "maker")
    checks.append(("worker tools line: id form only under the current id, the CLI form it had removed, other tools "
                   "kept in place (decision 0032)", maker == [
        "Read", "Bash",
        "mcp__%s__images_generate" % MAG, "mcp__%s__simulate_cost" % MAG,
        "mcp__%s__creative_list_voices" % ELV,
        "mcp__Claude_Browser__navigate"]))
    checks.append(("'*' on a local server: every tool its server lists", line(repo, "designer") == [
        "Read", "ToolSearch", "mcp__Paper__get_guide", "mcp__Paper__write_html"]))
    checks.append(("disallowedTools: whole connectors in both forms", line(repo, "side", "disallowedTools") == [
        "Agent", "mcp__%s__*" % MAG, "mcp__claude_ai_Magnific__*", "mcp__%s__*" % DBX, "mcp__claude_ai_cloud drive_MCP__*"]))
    checks.append(("a worker missing from the lists file still gets the current id",
                   line(repo, "plain") == ["Read", "mcp__%s__creative_list_voices" % ELV]))

    # With approvals, the settings files get the table's allow rules; the user's own rules stay.
    approve(home, os.path.join(repo, "settings"), user)
    code, out = run(env, "write")
    allow = json.loads(read(settings))["permissions"]["allow"]
    checks.append(("repo settings: old rule moved to the current id, CLI forms added", code == 0 and allow == [
        "Bash(ffmpeg *)", "mcp__%s__*" % MAG, "mcp__claude_ai_Magnific__*", "mcp__%s__creative_*" % ELV,
        "mcp__claude_ai_ElevenLabs__creative_*"]))
    u = json.loads(read(user))
    checks.append(("user settings: own rules and other keys kept, old id gone, backup made",
                   u["permissions"]["allow"][:2] == ["mcp__%s__search" % DBX, "mcp__%s__creative_*" % ELV]
                   and ELV_OLD not in read(user) and u["model"] == "opus" and u["permissions"]["deny"] == ["Bash(git push -f*)"]
                   and any(f.startswith("settings.json.backup-") for f in os.listdir(os.path.join(home, ".claude")))))

    # Running it twice changes nothing.
    files = snapshot_files(os.path.join(repo, "agents"), os.path.join(repo, "settings"), user)
    code, out = run(env, "write")
    checks.append(("second write changes nothing", code == 0 and "Nothing to change" in out
                   and snapshot_files(os.path.join(repo, "agents"), os.path.join(repo, "settings"), user) == files))
    os.remove(os.path.join(project, ".claude", "agents", "local.md"))
    code, out = run(env, "check", "--project", project)
    checks.append(("check is silent once every file is current", code == 0 and out == ""))

    # A connector added again under a new id: one refresh fixes the table, one write every worker.
    snap(apps, {MAG: ("Magnific", ["images_generate", "simulate_cost"]), ELV_NEW: ("ElevenLabs", ["creative_list_voices"]),
                DBX: ("cloud drive MCP", ["search"])}, name="local_b.json")
    code, out = run(env, "check")
    checks.append(("check says when the app has a new id", "ElevenLabs is %s in the app but %s in the table" % (ELV_NEW, ELV) in out
                   and "refresh, then write" in out))
    code, out = run(env, "refresh")
    t = json.loads(read(os.path.join(repo, "settings", "connectors.json")))["connectors"]["ElevenLabs"]
    checks.append(("refresh: new id in the table, the old one first in former", code == 0 and t["id"] == ELV_NEW
                   and t["former"] == [ELV, ELV_OLD]))
    code, out = run(env, "check")
    checks.append(("check then names every file still on the old id", all(x in out for x in (
        "maker.md", "plain.md", "claude-settings.json", "gate.py (ElevenLabs only by its old id")) and "designer.md" not in out))
    code, out = run(env, "write")
    checks.append(("one write moves every worker and rule to the new id", code == 0
                   and "mcp__%s__creative_list_voices" % ELV_NEW in line(repo, "maker")
                   and line(repo, "plain") == ["Read", "mcp__%s__creative_list_voices" % ELV_NEW]
                   and "mcp__%s__creative_*" % ELV_NEW in json.loads(read(settings))["permissions"]["allow"]
                   and ELV not in read(user)))
    code, out = run(env, "check")
    checks.append(("only the hand-kept hook is left", out.count("(") >= 1 and "gate.py" in out and "maker.md" not in out))

    # A tool the app doesn't list is reported; the session-start hook prints the check's line.
    lists = json.loads(read(os.path.join(repo, "agents", "connector-tools.json")))
    lists["workers"]["maker"]["tools"]["Magnific"].append("images_teleport")
    write(os.path.join(repo, "agents", "connector-tools.json"), json.dumps(lists))
    code, out = run(env, "write", "--dry-run")
    checks.append(("a tool the app doesn't list is reported", "Magnific has no tool 'images_teleport'" in out))
    agent(repo, "planted", "tools: Read, mcp__%s__images_generate" % MAG_OLD)
    p = subprocess.run([sys.executable, SYNC], capture_output=True, text=True, env=env)
    checks.append(("session start (sync.py) names the planted file", p.returncode == 0
                   and "agents/planted.md (old Magnific id 00000036" in p.stdout))

    # Two accounts on one Mac: each keeps its own ids, and signing in with either changes nothing.
    tp = os.path.join(repo, "settings", "connectors.json")
    tab = json.loads(read(tp))
    tab["home"] = "org-a"
    write(tp, json.dumps(tab, indent=2) + "\n")
    os.makedirs(os.path.join(apps, "acct-b", "org-b"))
    data = {"remoteMcpServersConfig": [{"uuid": ELV_B, "name": "ElevenLabs", "tools": [{"name": "creative_list_voices"}]}]}
    write(os.path.join(apps, "acct-b", "org-b", "local_c.json"), json.dumps(data))
    env_b = dict(env, HARNESS_ORG="org-b")
    code, out = run(env_b, "check")
    checks.append(("other account: its new id is named, a connector it lacks is not",
                   "ElevenLabs is on this account as %s, not in the table" % ELV_B in out and "Magnific is" not in out
                   and "refresh, then write" in out))
    code, out = run(env_b, "refresh")
    tab = json.loads(read(tp))
    el = tab["connectors"]["ElevenLabs"]
    checks.append(("refresh on the other account: its id under accounts, the home id kept", code == 0
                   and el["accounts"] == {"org-b": ELV_B} and el["id"] == ELV_NEW and "org-b" in tab["accounts"]))
    approve(home, os.path.join(repo, "settings"), user)
    code, out = run(env_b, "write")
    maker = line(repo, "maker")
    checks.append(("worker lines and allow rules carry both accounts' ids", code == 0
                   and "mcp__%s__creative_list_voices" % ELV_NEW in maker and "mcp__%s__creative_list_voices" % ELV_B in maker
                   and "mcp__%s__creative_*" % ELV_B in json.loads(read(settings))["permissions"]["allow"]))
    files = snapshot_files(os.path.join(repo, "agents"), os.path.join(repo, "settings"), user)
    code_b, out_b = run(env_b, "check")
    code_a, out_a = run(dict(env, HARNESS_ORG="org-a"), "check")
    checks.append(("either account: check names no connector", "ElevenLabs is" not in out_b + out_a
                   and "in the app but" not in out_b + out_a))
    code, out = run(dict(env, HARNESS_ORG="org-a"), "write")
    checks.append(("write from the home account changes nothing", "Nothing to change" in out
                   and snapshot_files(os.path.join(repo, "agents"), os.path.join(repo, "settings"), user) == files))

    # 'whole': a connector as one entry per account's id, a local server by its own name, and in a disallowedTools:
    # line the same pattern as '*' (decision 0033).
    lp = os.path.join(repo, "agents", "connector-tools.json")
    lists = json.loads(read(lp))
    lists["workers"]["maker"]["tools"]["ElevenLabs"] = "whole"
    lists["workers"]["designer"]["tools"]["Paper"] = "whole"
    lists["workers"]["side"]["disallowedTools"]["Magnific"] = "whole"
    write(lp, json.dumps(lists))
    side_before = line(repo, "side", "disallowedTools")
    env_a = dict(env, HARNESS_ORG="org-a")
    code, out = run(env_a, "write")
    maker = line(repo, "maker")
    checks.append(("'whole' on a connector: one entry per account's id, its named tools gone", code == 0
                   and [x for x in maker if ELV_NEW in x or ELV_B in x] == ["mcp__%s" % ELV_NEW, "mcp__%s" % ELV_B]
                   and "mcp__%s__images_generate" % MAG in maker and maker[-1] == "mcp__Claude_Browser__navigate"))
    checks.append(("'whole' on a local server: the server's own name", line(repo, "designer") == [
        "Read", "ToolSearch", "mcp__Paper"]))
    checks.append(("'whole' in disallowedTools: the same pattern in both forms",
                   line(repo, "side", "disallowedTools") == side_before))
    checks.append(("a whole server gets no missing-tool note", "ElevenLabs has no tool" not in out))
    code, out = run(env_a, "write")
    checks.append(("a second write after 'whole' changes nothing", "Nothing to change" in out))
    lists["workers"]["designer"]["tools"]["Paper"] = "Whole"
    write(lp, json.dumps(lists))
    code, out = run(env_a, "write", "--dry-run")
    checks.append(("a value that is neither '*', 'whole' nor a list stops the write", code != 0
                   and "Paper: 'Whole' is neither" in out))

    shutil.rmtree(base, ignore_errors=True)
    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print("%s  %s" % ("ok  " if ok else "FAIL", n))
    print("%d/%d passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

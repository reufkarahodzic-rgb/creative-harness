#!/usr/bin/env python3
"""Checks check.py's start-cost rules (decision 0027) on made-up repos:
- a worker without a tools: line fails, also when it has disallowedTools; the lead (the agent the settings name)
  passes with a disallowedTools: line and fails with neither line;
- a worker listing connector or server tools (mcp__...) without ToolSearch fails; with ToolSearch it passes;
- a worker listing the Skill tool fails;
- an agent with no start-cost cap in caps.json fails;
- a cap above 30k for a worker or 65k for the lead fails, at the target it passes; a cap without dated readings
  fails; a cap for an agent that isn't in agents/ warns;
- tools written as a YAML list count.

  python3 tests/test_agent_caps.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "check.py")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV["GIT_CONFIG_GLOBAL"] = "/dev/null"
CONNECTOR = "mcp__ph-id-12__images_generate"


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def agent(name, line):
    return "---\nname: %s\ndescription: A test agent.\n%s\nmodel: opus\n---\n\nBody.\n" % (name, line)


def cap(n):
    return {"cap": n, "set": "2026-12-01", "reason": "the lowest of three runs, rounded up",
            "readings": [{"date": "2026-12-01", "tokens": n - 500}] * 3}


def caps(start_cost):
    return json.dumps({
        "skill": {"cap": 15000, "set": "2026-11-27", "reason": "about 5k tokens", "pins": {}},
        "memory_index": {"cap": 1500, "set": "2026-11-27", "reason": "facts about the user only"},
        "entry_file": {"cap": 2500, "set": "2026-11-27", "reason": "the lead and every worker load it"},
        "start_cost": start_cost}, indent=2)


GOOD = {
    "lead": "disallowedTools: SearchPlugins, mcp__ph-id-12__*",
    "maker": "tools: Read, Bash, ToolSearch, " + CONNECTOR,
    "critic": "tools: Read, Write, Edit, Bash",
}
GOOD_CAPS = {"lead": cap(64000), "maker": cap(12000), "critic": cap(8000)}


def new_repo(tmp, name, agents=None, start_cost=None):
    repo, home = os.path.join(tmp, name, "creative-harness"), os.path.join(tmp, name, "home")
    os.makedirs(home)
    os.makedirs(repo)
    shutil.copy(CHECK, os.path.join(repo, "check.py"))
    write(repo, "CLAUDE.md", "# Rules\n\n## Where to go\n\n| Request | Go to |\n|---|---|\n| nothing fits | a skill by its name |\n")
    write(repo, "settings/claude-settings.json", json.dumps({"agent": "lead"}))
    for n, line in (agents or GOOD).items():
        write(repo, "agents/%s.md" % n, agent(n, line))
    write(repo, "caps.json", caps(GOOD_CAPS if start_cost is None else start_cost))
    subprocess.run(["git", "init", "-q", repo], check=True, env=ENV)
    return repo, home


def run(repo, home):
    p = subprocess.run([sys.executable, os.path.join(repo, "check.py"), "--no-tests"], capture_output=True,
                       text=True, env=dict(ENV, HARNESS_HOME=home))
    return p.stdout + p.stderr, p.returncode


def has(out, kind, *words):
    return any(line.startswith(kind + " ") and all(w in line for w in words) for line in out.splitlines())


def main():
    tmp = tempfile.mkdtemp(prefix="agent-caps-test-")
    checks = []

    # 0. A lead with disallowedTools, a worker with connector tools and ToolSearch, one with built-ins: all pass.
    repo, home = new_repo(tmp, "good")
    out, code = run(repo, home)
    checks += [
        ("the lead's disallowedTools counts as its tool list", "agents/lead.md" not in out),
        ("connector tools with ToolSearch pass", "agents/maker.md" not in out),
        ("a good set of agents passes", code == 0 and "FAIL" not in out),
    ]

    # 1. No tool list.
    repo, home = new_repo(tmp, "notools", dict(GOOD, critic="disallowedTools: Artifact"))
    out, code = run(repo, home)
    checks += [
        ("a worker without a tools: line fails", has(out, "FAIL", "agents/critic.md has no tools: line",
                                                     "disallowedTools isn't a tool list")),
        ("no tool list exits 1", code == 1),
    ]
    repo, home = new_repo(tmp, "barelead", dict(GOOD, lead="color: blue"))
    out, code = run(repo, home)
    checks.append(("the lead with neither line fails", has(out, "FAIL", "agents/lead.md, the lead, has no tool list")))

    # 2. Connector tools without ToolSearch.
    repo, home = new_repo(tmp, "nosearch", dict(GOOD, maker="tools: Read, Bash, " + CONNECTOR))
    out, code = run(repo, home)
    checks += [
        ("connector tools without ToolSearch fail", has(out, "FAIL", "agents/maker.md lists 1 connector or server tools",
                                                        "without ToolSearch")),
        ("without ToolSearch exits 1", code == 1),
    ]

    # 3. The Skill tool.
    repo, home = new_repo(tmp, "skill", dict(GOOD, critic="tools: Read, Bash, Skill"))
    out, code = run(repo, home)
    checks += [
        ("a worker listing Skill fails", has(out, "FAIL", "agents/critic.md lists the Skill tool")),
        ("the Skill tool exits 1", code == 1),
    ]

    # 4. No cap.
    no_cap = dict(GOOD_CAPS)
    del no_cap["critic"]
    repo, home = new_repo(tmp, "nocap", start_cost=no_cap)
    out, code = run(repo, home)
    checks += [
        ("an agent without a start-cost cap fails", has(out, "FAIL", "agents/critic.md has no start-cost cap")),
        ("no cap exits 1", code == 1),
    ]

    # 5. The targets, the readings, a cap for no agent.
    over = dict(GOOD_CAPS, maker=cap(31000), lead=cap(66000))
    over["critic"] = {"cap": 8000, "set": "2026-12-01", "reason": "no readings"}
    over["ghost"] = cap(9000)
    repo, home = new_repo(tmp, "over", start_cost=over)
    out, code = run(repo, home)
    checks += [
        ("a worker's cap above 30k fails", has(out, "FAIL", "start_cost.maker is 31000 tokens", "above the 30000")),
        ("the lead's cap above 65k fails", has(out, "FAIL", "start_cost.lead is 66000 tokens", "above the 65000")),
        ("a cap without readings fails", has(out, "FAIL", "start_cost.critic: the cap lacks its readings")),
        ("a cap for an agent not in agents/ warns", has(out, "WARN", "start-cost cap for ghost")),
    ]
    at = dict(GOOD_CAPS, maker=cap(30000), lead=cap(65000))
    at["critic"] = dict(cap(8000), readings=[{"date": "2026-12-01", "tokens": 7020}, {"date": "1 Dec", "tokens": 7020}])
    repo, home = new_repo(tmp, "at", start_cost=at)
    out, code = run(repo, home)
    checks += [
        ("caps at the targets pass", "start_cost.maker" not in out and "start_cost.lead" not in out),
        ("a reading without an ISO date fails", has(out, "FAIL", "start_cost.critic: the cap lacks its readings")),
    ]

    # 6. Tools as a YAML list.
    repo, home = new_repo(tmp, "yaml", dict(GOOD, maker="tools:\n  - Read\n  - ToolSearch\n  - " + CONNECTOR,
                                            critic="tools:\n  - Read\n  - Skill"))
    out, code = run(repo, home)
    checks += [
        ("a YAML tools list counts", "agents/maker.md" not in out),
        ("Skill in a YAML list fails", has(out, "FAIL", "agents/critic.md lists the Skill tool")),
    ]

    shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    if failed:
        print(out)
    print("%d/%d agent start-cost checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

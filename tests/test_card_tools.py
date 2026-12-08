#!/usr/bin/env python3
"""Checks check.py's card-tools check (decision 0017) on a made-up repo and a made-up desktop-app session:
- a card naming a tool of one of shot-maker's connectors that isn't on its list fails, also when the card
  writes it with arguments, in either card folder;
- a tool on the list passes, and a backticked parameter that is no tool of the connector passes;
- with no app session that lists the connectors' tools, it warns and doesn't fail;
- a whole-server entry (mcp__<id> or mcp__<id>__*) puts every tool the app lists for that server on the list.

  python3 tests/test_card_tools.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "..", "check.py")
CONNECTORS = os.path.join(HERE, "..", "settings", "connectors.py")
ORG = "ph-id-01"
MAG = "ph-id-08"
ELL = "ph-id-11"


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run(repo, home):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_") and k not in ("HARNESS_REPO", "HARNESS_ORG", "CLAUDE_APP_SESSIONS")}
    env.update(HARNESS_HOME=home, GIT_CONFIG_GLOBAL="/dev/null")
    p = subprocess.run([sys.executable, os.path.join(repo, "check.py"), "--no-tests"], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout


def main():
    tmp = tempfile.mkdtemp(prefix="card-tools-test-")
    repo, home = os.path.join(tmp, "creative-harness"), os.path.join(tmp, "home")
    os.makedirs(home)
    os.makedirs(os.path.join(repo, "settings"))
    shutil.copy(CHECK, os.path.join(repo, "check.py"))
    shutil.copy(CONNECTORS, os.path.join(repo, "settings", "connectors.py"))
    write(repo, "CLAUDE.md", "# Rules\n\nShort.\n")
    write(repo, "settings/connectors.json", json.dumps({
        "home": ORG, "accounts": {ORG: {"label": "test"}},
        "connectors": {
            "Magnific": {"app": "Magnific", "cli": "claude_ai_Magnific", "id": MAG, "former": []},
            "ElevenLabs": {"app": "ElevenLabs", "cli": "claude_ai_ElevenLabs", "id": ELL, "former": []}}}))
    write(repo, "agents/shot-maker.md", "---\nname: shot-maker\ndescription: Makes one shot.\ntools: Read, Bash, "
          "ToolSearch, mcp__%s__images_generate, mcp__claude_ai_Magnific__images_generate, "
          "mcp__%s__creative_generate_speech, mcp__claude_ai_ElevenLabs__creative_generate_speech\n---\n\nBody.\n"
          % (MAG, ELL))
    write(repo, "skills/models/cards/model-a.md", "# Model A\n\nChecked: 2026-11-30\n\nModel ids: `model-a`\n\n"
          "Make it with `images_generate`, `aspect_ratio` 9:16.\n"
          "Fix a hand with `images_retouch`.\n"
          "Then `images_retouch` again.\n")
    write(repo, "skills/models/elevenlabs-route/cards/voice.md", "# Voice\n\nModel ids: `eleven_v4`\n\n"
          "Speak with `creative_generate_speech`; read the guide with `creative_get_model_guide(\"eleven_v4\")`.\n")
    session = os.path.join(home, "Library", "Application Support", "Claude", "claude-code-sessions", "acct", ORG,
                           "local_1.json")
    write(home, session, json.dumps({"remoteMcpServersConfig": [
        {"uuid": MAG, "name": "Magnific", "tools": [{"name": n} for n in ("images_generate", "images_retouch")]},
        {"uuid": ELL, "name": "ElevenLabs", "tools": [{"name": n} for n in (
            "creative_generate_speech", "creative_get_model_guide")]}]}))
    subprocess.run(["git", "init", "-q", repo], check=True, env=dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null"))

    code, out = run(repo, home)
    snapshot = open(session, encoding="utf-8").read()
    os.remove(session)
    code2, out2 = run(repo, home)
    write(home, session, snapshot)
    write(repo, "agents/shot-maker.md", "---\nname: shot-maker\ndescription: Makes one shot.\ntools: Read, Bash, "
          "ToolSearch, mcp__%s, mcp__%s__*\n---\n\nBody.\n" % (MAG, ELL))
    code3, out3 = run(repo, home)
    checks = [
        ("a card naming an off-list tool fails",
         "skills/models/cards/model-a.md:8 names images_retouch, a tool on Magnific" in out),
        ("each card names an off-list tool once", out.count("names images_retouch") == 1),
        ("a tool written with arguments fails, in the route's card folder",
         "skills/models/elevenlabs-route/cards/voice.md:5 names creative_get_model_guide, a tool on ElevenLabs" in out),
        ("a tool on the list passes", "names images_generate" not in out and "names creative_generate_speech" not in out),
        ("a parameter that is no tool passes", "aspect_ratio" not in out),
        ("the check exits 1 on a FAIL", code == 1),
        ("with no app session it warns", "not checked for Magnific" in out2 and "not checked for ElevenLabs" in out2),
        ("with no app session it doesn't fail", "names " not in out2),
        ("a whole server on the list (mcp__<id>, mcp__<id>__*) covers every tool it lists (decision 0033)",
         "names " not in out3 and "not checked for" not in out3),
    ]
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    if failed:
        print(out + "\n---\n" + out2)
    shutil.rmtree(tmp, ignore_errors=True)
    print("%d/%d card-tools checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

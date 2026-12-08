#!/usr/bin/env python3
"""Checks hooks/brand.py against a fixture brands.md: folder words first, then the signed-in account, and an
unknown brand when a path names two or nothing does; a worker gets the line only when a brand is known.
The fixture lives in a temporary repo, so the test does not depend on any real client's table.

  python3 tests/test_brand.py
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "..", "hooks", "brand.py")
CLIENT = "11111111-2222-3333-4444-555555555502"   # account that is the default for Brand Two
COMPANY = "11111111-2222-3333-4444-555555555504"  # account with no default brand

FIXTURE = """# Brands

| Brand | Folder words | Account default | Truth from | Use | Never use |
|---|---|---|---|---|---|
| Brand One | `tuning`, `video-editor-short-form` | | `brands/brand-one/claims.md` | Brand One skills | every other brand's skills |
| Brand Two | `brand-two`, `brand-x` | %s | `brands/brand-two/claims.md` | Brand Two skills | every other brand's skills |
| Brand Three | `brand-three` | | `brands/brand-three/claims.md` | Brand Three skills | every other brand's skills |
""" % CLIENT


def make_repo():
    repo = tempfile.mkdtemp(prefix="brand-repo-")
    with open(os.path.join(repo, "brands.md"), "w", encoding="utf-8") as f:
        f.write(FIXTURE)
    return repo


REPO = make_repo()


def run(folder, org=None, extra=None):
    home = tempfile.mkdtemp(prefix="brand-test-")
    if org:
        with open(os.path.join(home, ".claude.json"), "w") as f:
            json.dump({"oauthAccount": {"organizationUuid": org}}, f)
    env = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=REPO)
    env.pop("CLAUDE_PROJECT_DIR", None)
    data = {"cwd": folder}
    data.update(extra or {})
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(data), capture_output=True, text=True, env=env)
    return p.returncode, p.stdout


cases = [
    ("a brand-one folder, company account", "/home/example/Projects/Tuning", COMPANY, "Brand: Brand One (from the folder"),
    ("a second brand-one folder word", "/home/example/Projects/video-editor-short-form", COMPANY, "Brand: Brand One"),
    ("a Brand Two job folder, on either account", "/home/example/Projects/brand-two BF26 - video (3)", CLIENT, "Brand: Brand Two (from the folder"),
    ("a Brand Three job folder", "/home/example/Projects/brand-three BF - november", None, "Brand: Brand Three (from the folder"),
    ("no brand in the folder, Brand Two's account", "/home/example/project", CLIENT, "Brand: Brand Two (from the signed-in account"),
    ("no brand in the folder, company account", "/home/example/project", COMPANY, "Brand: not known (neither"),
    ("two brands in one path", "/home/example/Projects/brand-two and brand-three bundle", CLIENT, "Brand: not known (the folder names Brand Two and Brand Three"),
    ("no account file", "/home/example/project", None, "Brand: not known"),
]
failed = 0
for name, folder, org, want in cases:
    code, out = run(folder, org)
    ok = code == 0 and out.startswith(want) and out.count("\n") == 1
    failed += not ok
    print("%s  %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else " -> %r" % out[:160]))
code, out = run("/x", CLIENT)
ok = "Never use every other brand's skills" in out and "worker brief" in out
failed += not ok
print("%s  the line names what never to use and the worker brief" % ("ok  " if ok else "FAIL"))
code, out = run("/home/example/Projects/Tuning", None, {"hook_event_name": "SubagentStart", "agent_type": "shot-maker"})
try:
    hso = json.loads(out)["hookSpecificOutput"]
    ok = hso["hookEventName"] == "SubagentStart" and hso["additionalContext"].startswith("Brand: Brand One")
except (ValueError, KeyError):
    ok = False
failed += not ok
print("%s  a worker gets the same brand as additionalContext" % ("ok  " if ok else "FAIL"))
code, out = run("/home/example/project", None, {"hook_event_name": "SubagentStart", "agent_type": "helper"})
ok = code == 0 and out == ""
failed += not ok
print("%s  a worker with no brand known gets nothing%s" % ("ok  " if ok else "FAIL", "" if ok else " -> %r" % out[:120]))
code, out = run("/home/example/project")
ok = code == 0 and out.startswith("Brand: not known (neither") and "the grill's first question asks which" in out
failed += not ok
print("%s  the lead's line with no brand known is unchanged" % ("ok  " if ok else "FAIL"))
total = len(cases) + 4
print("%d/%d passed" % (total - failed, total))
sys.exit(1 if failed else 0)

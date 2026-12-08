#!/usr/bin/env python3
"""Checks two of check.py's checks on a made-up repo:
- broken path references: a written ~/creative-harness/... path that doesn't exist fails; a real one or a
  placeholder such as <name> passes;
- VidLab key: a script that reads it fails; the VidLab route script itself passes.

  python3 tests/test_check.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "check.py")


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    tmp = tempfile.mkdtemp(prefix="check-test-")
    repo, home = os.path.join(tmp, "creative-harness"), os.path.join(tmp, "home")
    os.makedirs(home)
    os.makedirs(repo)
    shutil.copy(CHECK, os.path.join(repo, "check.py"))
    write(repo, "CLAUDE.md", "# Rules\n\nShort.\n")
    write(repo, "skills/alpha/SKILL.md", "---\nname: alpha\ndescription: A test skill. Use for tests.\n---\n\n"
          "Run `python3 ~/creative-harness/skills/alpha/scripts/tool.py`.\n"
          "Each skill lives in `~/creative-harness/skills/<name>/`.\n"
          "See ~/creative-harness/skills/gone/notes.md for more.\n")
    write(repo, "skills/alpha/scripts/tool.py", "print('ok')\n")
    write(repo, "skills/alpha/scripts/peek.sh", "#!/bin/sh\nsecurity find-generic-password -s vidlab-api -w\n")
    write(repo, "skills/models/SKILL.md", "---\nname: models\ndescription: Cards. Use for prompts.\n---\n")
    write(repo, "skills/models/scripts/vidlab.py", "KEYCHAIN = ('vidlab-api', 'claude-code')\n")
    env = dict(os.environ, HARNESS_HOME=home, GIT_CONFIG_GLOBAL="/dev/null")
    subprocess.run(["git", "init", "-q", repo], check=True, env=env)
    p = subprocess.run([sys.executable, os.path.join(repo, "check.py"), "--no-tests"], capture_output=True, text=True, env=env)
    out = p.stdout
    checks = [
        ("a broken path reference fails", "skills/alpha/SKILL.md:8 points at ~/creative-harness/skills/gone/notes.md" in out),
        ("a real path passes", "scripts/tool.py, which" not in out),
        ("a placeholder path is skipped", "<name>" not in out),
        ("a script reading the VidLab key fails", "skills/alpha/scripts/peek.sh reads the VidLab key" in out),
        ("the VidLab route script may read it", "vidlab.py reads the VidLab key" not in out),
        ("the check exits 1 on a FAIL", p.returncode == 1),
    ]
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    if failed:
        print(out)
    print("%d/%d check.py checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Checks hooks/harness-guard.py and harness.py: locked files need an approval, skills change by
small edits, deletions and history rewrites are blocked, everyday work passes.

  python3 tests/test_harness_guard.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "..", "hooks", "harness-guard.py")
HARNESS = os.path.join(HERE, "..", "harness.py")

home = tempfile.mkdtemp(prefix="guard-home-")
repo = os.path.join(home, "creative-harness")
for d in ("hooks", "tests", "settings", "decisions", "skills/models/cards", "agents", "retired", "jobs"):
    os.makedirs(os.path.join(repo, d), exist_ok=True)
os.makedirs(os.path.join(home, ".claude", "skills"), exist_ok=True)
for f, body in [("CLAUDE.md", "laws\n"), ("hooks/budget.py", "x\n"), ("settings/claude-settings.json", "{}\n"),
                ("skills/models/SKILL.md", "".join("line %d\n" % i for i in range(80))),
                ("skills/models/cards/kling-3.0.md", "card\n"), ("agents/editor.md", "editor\n")]:
    with open(os.path.join(repo, f), "w") as fh:
        fh.write(body)
with open(os.path.join(home, ".claude", "settings.json"), "w") as fh:
    fh.write("{}\n")
os.symlink(os.path.join(repo, "skills", "models"), os.path.join(home, ".claude", "skills", "models"))
os.symlink(os.path.join(repo, "CLAUDE.md"), os.path.join(home, ".claude", "CLAUDE.md"))
ENV = dict(os.environ, HARNESS_HOME=home, HARNESS_REPO=repo)
R = repo
H = home
BIG_OLD = "".join("old %d\n" % i for i in range(40))

# (tool, input, cwd, should_block)
CASES = [
    # Locked files: any write is blocked, also through a symlink and through the shell.
    ("Edit", {"file_path": R + "/CLAUDE.md", "old_string": "laws", "new_string": "Laws"}, R, True),
    ("Write", {"file_path": R + "/hooks/new.py", "content": "x"}, R, True),
    ("Edit", {"file_path": H + "/.claude/CLAUDE.md", "old_string": "a", "new_string": "b"}, H, True),
    ("Edit", {"file_path": H + "/.claude/settings.json", "old_string": "{", "new_string": "{ "}, H, True),
    ("Write", {"file_path": R + "/decisions/0009-x.md", "content": "x"}, R, True),
    ("Edit", {"file_path": R + "/caps.json", "old_string": "15000", "new_string": "20000"}, R, True),
    ("Bash", {"command": "echo '{}' > ~/creative-harness/caps.json"}, H, True),
    ("Bash", {"command": "echo hi > ~/creative-harness/CLAUDE.md"}, H, True),
    ("Bash", {"command": "sed -i '' 's/a/b/' CLAUDE.md"}, R, True),
    ("Bash", {"command": "cp /tmp/x.py ~/creative-harness/hooks/budget.py"}, H, True),
    ("Bash", {"command": "rm -f $HOME/.claude/settings.json"}, H, True),
    ("Bash", {"command": "cat a | tee ~/.claude/settings.json"}, H, True),
    ("Bash", {"command": "python3 -c \"open('/x/creative-harness/CLAUDE.md','w').write('')\""}, H, True),
    # Reading locked files is fine.
    ("Bash", {"command": "cat ~/creative-harness/CLAUDE.md && grep -n Law ~/creative-harness/CLAUDE.md"}, H, False),
    ("Bash", {"command": "cp ~/creative-harness/hooks/budget.py /tmp/budget-copy.py"}, H, False),
    ("Bash", {"command": "python3 ~/creative-harness/check.py"}, H, False),
    # Skills and workers: small edits and new files pass; rewrites, big cuts and deletions don't.
    ("Edit", {"file_path": R + "/skills/models/cards/kling-3.0.md", "old_string": "card", "new_string": "card\n- 2026-11-27: lesson"}, R, False),
    ("Edit", {"file_path": H + "/.claude/skills/models/SKILL.md", "old_string": "line 1\n", "new_string": "line one\n"}, H, False),
    ("Write", {"file_path": R + "/skills/new-skill/SKILL.md", "content": "new"}, R, False),
    ("Write", {"file_path": R + "/skills/models/scripts/tool.py", "content": "x"}, R, False),
    ("Write", {"file_path": R + "/skills/models/SKILL.md", "content": "short"}, R, True),
    ("Write", {"file_path": H + "/.claude/skills/models/SKILL.md", "content": "short"}, H, True),
    ("Edit", {"file_path": R + "/agents/editor.md", "old_string": BIG_OLD, "new_string": "x\n"}, R, True),
    ("MultiEdit", {"file_path": R + "/skills/models/SKILL.md", "edits": [{"old_string": BIG_OLD, "new_string": ""}]}, R, True),
    ("Bash", {"command": "rm skills/models/cards/kling-3.0.md"}, R, True),
    ("Bash", {"command": "rm -rf ~/creative-harness/skills/models"}, H, True),
    ("Bash", {"command": "git rm -r skills/models"}, R, True),
    ("Bash", {"command": "mv skills/models /tmp/"}, R, True),
    ("Bash", {"command": "cat > skills/models/SKILL.md <<'EOF'\nnew\nEOF"}, R, True),
    ("Bash", {"command": "git mv skills/models retired/models"}, R, False),
    ("Bash", {"command": "mv skills/models/cards/kling-3.0.md retired/"}, R, False),
    ("Bash", {"command": "echo '- 2026-11-27: x' >> skills/models/cards/kling-3.0.md"}, R, False),
    # Git in the harness repo.
    ("Bash", {"command": "git push --force origin main"}, R, True),
    ("Bash", {"command": "git -C ~/creative-harness push -f"}, H, True),
    ("Bash", {"command": "git reset --hard origin/main"}, R, True),
    ("Bash", {"command": "git clean -fd"}, R, True),
    ("Bash", {"command": "git checkout -- ."}, R, True),
    ("Bash", {"command": "git restore skills/example-skill"}, R, True),
    ("Bash", {"command": "git stash drop"}, R, True),
    ("Bash", {"command": "git add -A && git commit -m 'models: lesson' && git push"}, R, False),
    ("Bash", {"command": "git pull --ff-only && git log --oneline -5 && git restore --staged x"}, R, False),
    ("Bash", {"command": "git reset --hard"}, "/tmp", False),  # another repo: not this guard's business
    # Everyday work elsewhere.
    ("Write", {"file_path": "/tmp/jobs/x/out/a.txt", "content": "x"}, "/tmp", False),
    ("Bash", {"command": "ffmpeg -i in.mp4 -c copy out.mp4 > /tmp/log.txt 2>&1"}, "/tmp", False),
    ("Bash", {"command": "rm -rf /tmp/scratch-build"}, "/tmp", False),
    ("Write", {"file_path": R + "/jobs/x/log.md", "content": "x"}, R, False),
    # Ways around the commit check.
    ("Bash", {"command": "git commit --no-verify -m 'x'"}, R, True),
    ("Bash", {"command": "git commit -nm 'x'"}, R, True),
    ("Bash", {"command": "git config core.hooksPath /dev/null"}, R, True),
    ("Edit", {"file_path": R + "/.git/config", "old_string": "a", "new_string": "b"}, R, True),
    ("Bash", {"command": "git commit -am 'models: lesson' && git commit --amend --no-edit"}, R, False),
]

# A second working copy (git worktree) of the repo gets the repo's zones.
WT = os.path.join(home, "creative-harness-wt")
os.makedirs(os.path.join(WT, "skills", "models"), exist_ok=True)
with open(os.path.join(WT, ".git"), "w") as fh:
    fh.write("gitdir: %s/.git/worktrees/wt\n" % R)
with open(os.path.join(WT, "skills", "models", "SKILL.md"), "w") as fh:
    fh.write("x\n")
CASES += [
    ("Edit", {"file_path": WT + "/CLAUDE.md", "old_string": "laws", "new_string": "Laws"}, WT, True),
    ("Write", {"file_path": WT + "/hooks/budget.py", "content": "x"}, WT, True),
    ("Bash", {"command": "echo x > hooks/new.py"}, WT, True),
    ("Bash", {"command": "git push --force"}, WT, True),
    ("Edit", {"file_path": WT + "/skills/models/SKILL.md", "old_string": "x", "new_string": "y"}, WT, False),
]

# The gardener worker writes only into ~/.claude/garden/ and only reads with git.
G = H + "/.claude/garden"
GARDENER = [
    ("Write", {"file_path": G + "/proposal-2026-11-30.md", "content": "x"}, H, False),
    ("Bash", {"command": "python3 ~/.claude/skills/garden/scripts/garden.py evidence"}, H, False),
    ("Bash", {"command": "git -C ~/creative-harness log --since=8.days --oneline"}, H, False),
    ("Bash", {"command": "cat ~/creative-harness/skills/models/SKILL.md && grep -rn takes ~/creative-harness/skills"}, H, False),
    ("Bash", {"command": "echo note >> ~/.claude/garden/notes.md"}, H, False),
    ("Write", {"file_path": R + "/skills/new/SKILL.md", "content": "x"}, R, True),
    ("Edit", {"file_path": R + "/skills/models/cards/kling-3.0.md", "old_string": "card", "new_string": "card!"}, R, True),
    ("Bash", {"command": "echo x >> ~/creative-harness/skills/models/cards/kling-3.0.md"}, H, True),
    ("Bash", {"command": "git -C ~/creative-harness commit -am 'x'"}, H, True),
    ("Bash", {"command": "cd ~/creative-harness && git push"}, H, True),
    ("Bash", {"command": "python3 ~/creative-harness/harness.py approve ~/creative-harness/CLAUDE.md --reason x"}, H, True),
    ("Bash", {"command": "bash ~/creative-harness/install.sh --yes"}, H, True),
    ("Bash", {"command": "python3 -c \"open('/tmp/x','w').write('y')\""}, H, True),
]


def run(tool, inp, cwd, agent=None):
    payload = {"tool_name": tool, "tool_input": inp, "cwd": cwd}
    if agent:
        payload["agent_type"] = agent
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True, env=ENV)
    return p.returncode, p.stderr


def main():
    failures = 0
    for agent, cases in ((None, CASES), ("gardener", GARDENER)):
        for tool, inp, cwd, should_block in cases:
            code, err = run(tool, inp, cwd, agent)
            blocked = code == 2
            if blocked != should_block or "failed" in err:
                failures += 1
                print("FAIL %s %-9s %-70s blocked=%s %s" % (agent or "lead", tool, json.dumps(inp)[:70], blocked, err.strip()[:160]))

    # An approval opens one locked file for a while, and only that file.
    subprocess.run([sys.executable, HARNESS, "approve", R + "/CLAUDE.md", "--reason", "test", "--minutes", "5"],
                   env=ENV, capture_output=True, check=True)
    code, _ = run("Edit", {"file_path": R + "/CLAUDE.md", "old_string": "laws", "new_string": "Laws"}, R)
    code2, _ = run("Edit", {"file_path": R + "/hooks/budget.py", "old_string": "x", "new_string": "y"}, R)
    if code != 0 or code2 != 2:
        failures += 1
        print("FAIL approval: approved file code=%s, other locked file code=%s" % (code, code2))
    subprocess.run([sys.executable, HARNESS, "revoke", R + "/CLAUDE.md"], env=ENV, capture_output=True, check=True)
    code, _ = run("Edit", {"file_path": R + "/CLAUDE.md", "old_string": "laws", "new_string": "Laws"}, R)
    if code != 2:
        failures += 1
        print("FAIL revoke: CLAUDE.md still open")

    # A broken input never blocks.
    p = subprocess.run([sys.executable, HOOK], input="not json", capture_output=True, text=True, env=ENV)
    if p.returncode != 0:
        failures += 1
        print("FAIL bad input blocked")

    total = len(CASES) + len(GARDENER) + 2
    print("%d/%d guard checks passed" % (total - failures, total))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

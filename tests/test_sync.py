#!/usr/bin/env python3
"""Checks hooks/sync.py against a throwaway GitHub stand-in (a bare repo): silent when nothing
changed, fast-forwards when behind, never merges or touches uncommitted work.

  python3 tests/test_sync.py
"""
import os
import subprocess
import sys
import tempfile
import time

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "sync.py")
base = tempfile.mkdtemp(prefix="sync-test-")
remote, mac, other = (os.path.join(base, n) for n in ("remote.git", "mac", "other"))
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL="/dev/null")


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd] + list(args), check=True, capture_output=True, env=GIT_ENV)


def commit(cwd, name, body):
    with open(os.path.join(cwd, name), "w") as f:
        f.write(body)
    git(cwd, "add", name)
    git(cwd, "commit", "-q", "-m", "change " + name)


def sync():
    env = dict(GIT_ENV, HARNESS_REPO=mac)
    p = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout.strip()


def main():
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True, env=GIT_ENV)
    for clone in (mac, other):
        subprocess.run(["git", "clone", "-q", remote, clone], check=True, capture_output=True, env=GIT_ENV)
        git(clone, "checkout", "-q", "-b", "main")
    commit(other, "CLAUDE.md", "v1\n")
    git(other, "push", "-q", "-u", "origin", "main")
    git(mac, "pull", "-q", "origin", "main")
    git(mac, "branch", "-q", "--set-upstream-to=origin/main", "main")

    checks = []
    checks.append(("in step: prints nothing", sync() == (0, "")))

    commit(other, "CLAUDE.md", "v2\n")
    git(other, "push", "-q")
    code, out = sync()
    with open(os.path.join(mac, "CLAUDE.md")) as f:
        pulled = f.read() == "v2\n"
    checks.append(("behind: pulls and says so", code == 0 and pulled and out.startswith("Harness updated")))

    commit(mac, "notes.md", "local\n")
    code, out = sync()
    checks.append(("ahead: reminds to push", code == 0 and "not on GitHub yet" in out))

    commit(other, "other.md", "remote\n")
    git(other, "push", "-q")
    code, out = sync()
    checks.append(("diverged: pulls nothing", code == 0 and "both have new commits" in out
                   and not os.path.exists(os.path.join(mac, "other.md"))))

    git(mac, "push", "-q", "origin", "HEAD:refs/heads/tmp")  # keep the local commit safe, then step back
    git(mac, "reset", "-q", "--hard", "origin/main~1")
    commit(other, "CLAUDE.md", "v3\n")
    git(other, "push", "-q")
    with open(os.path.join(mac, "CLAUDE.md"), "w") as f:
        f.write("my unsaved work\n")
    code, out = sync()
    with open(os.path.join(mac, "CLAUDE.md")) as f:
        kept = f.read() == "my unsaved work\n"
    checks.append(("uncommitted work in the way: kept, says so", code == 0 and kept and "stopped the update" in out))

    git(mac, "remote", "set-url", "origin", os.path.join(base, "missing.git"))
    checks.append(("offline: silent", sync() == (0, "")))

    # The garden notice: once a day while items wait, silent when all are answered.
    home = os.path.join(base, "home")
    garden = os.path.join(home, ".claude", "garden")
    os.makedirs(garden)
    with open(os.path.join(garden, "proposal-2026-11-30.md"), "w") as f:
        f.write("### G1 x\n**Answer:** _waiting_\n### G2 y\n**Answer:** _waiting_\n")
    env = dict(GIT_ENV, HARNESS_REPO=mac, HARNESS_HOME=home)
    first = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env).stdout
    second = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env).stdout
    checks.append(("garden notice once a day", "2 proposals waiting" in first and "Gardener" not in second))
    with open(os.path.join(garden, "proposal-2026-12-07.md"), "w") as f:
        f.write("### G1 x\n**Answer:** Skip (no)\n")
    third = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env).stdout
    checks.append(("no notice when nothing waits", "Gardener" not in third))

    # Uncommitted work: silent while fresh, one line once a day after 3 days.
    checks.append(("fresh uncommitted work: no notice", "uncommitted" not in third))
    old = time.time() - 5 * 86400
    os.utime(os.path.join(mac, "CLAUDE.md"), (old, old))
    fourth = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env).stdout
    fifth = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env).stdout
    checks.append(("old uncommitted work: one line", "1 changed file in ~/creative-harness has been uncommitted" in fourth
                   and "CLAUDE.md, 5 days" in fourth))
    checks.append(("old uncommitted work: once a day", "uncommitted" not in fifth))

    failed = [name for name, ok in checks if not ok]
    for name in failed:
        print("FAIL " + name)
    print("%d/%d sync checks passed" % (len(checks) - len(failed), len(checks)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

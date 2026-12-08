#!/usr/bin/env python3
"""SessionStart hook (startup, resume): brings ~/creative-harness up to date with GitHub, quietly.

It fetches, then fast-forwards only (git pull --ff-only), so it never merges, rewrites or touches
uncommitted work. It prints one line, which becomes context, only when something needs saying:
the harness was updated, this Mac has commits GitHub doesn't, the two have diverged, or local
changes stopped the update. Offline, no remote or no repo: it prints nothing. It also says, once a
day each, when the newest garden batch has proposals waiting for the user and when changed files have
sat uncommitted for 3 days or more. Every session it names the files that still carry an old connector id
(settings/connectors.py check, decision 0009). It always exits 0.
"""
import os
import subprocess
import sys

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness")))
TIMEOUT = 8


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True, timeout=TIMEOUT)


def main():
    if not os.path.isdir(os.path.join(REPO, ".git")) and not os.path.isfile(os.path.join(REPO, ".git")):
        return
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if branch != "main" or upstream.returncode != 0:
        return
    if git("fetch", "--quiet").returncode != 0:
        return  # offline or no access: stay quiet
    counts = git("rev-list", "--left-right", "--count", "HEAD...@{u}").stdout.split()
    if len(counts) != 2:
        return
    ahead, behind = int(counts[0]), int(counts[1])
    if behind and ahead:
        print("Harness: this Mac and GitHub both have new commits (%d here, %d there), so nothing was pulled. "
              "Tell the user; reconciling it is their call." % (ahead, behind))
        return
    if behind:
        subjects = git("log", "--format=%s", "HEAD..@{u}").stdout.strip().splitlines()
        pull = git("pull", "--ff-only", "--quiet")
        if pull.returncode == 0:
            shown = "; ".join(s[:70] for s in subjects[:3]) + (" …" if len(subjects) > 3 else "")
            print("Harness updated from GitHub (%d commit%s): %s" % (behind, "" if behind == 1 else "s", shown))
        else:
            print("Harness: %d new commit%s on GitHub, but local changes to the same files stopped the update. "
                  "Tell the user." % (behind, "" if behind == 1 else "s"))
        return
    if ahead:
        print("Harness: %d commit%s on this Mac %s not on GitHub yet (git -C ~/creative-harness push)."
              % (ahead, "" if ahead == 1 else "s", "is" if ahead == 1 else "are"))


def garden_notice():
    """One line, at most once a day, while the newest garden batch has items waiting for the user."""
    import datetime
    import glob
    garden = os.path.join(HOME, ".claude", "garden")
    batches = sorted(glob.glob(os.path.join(garden, "proposal-*.md")))
    if not batches:
        return
    with open(batches[-1], encoding="utf-8", errors="replace") as f:
        waiting = f.read().count("**Answer:** _waiting_")
    stamp = os.path.join(garden, ".notice")
    today = "%s %s" % (datetime.date.today().isoformat(), os.path.basename(batches[-1]))
    try:
        with open(stamp, encoding="utf-8") as f:
            if f.read().strip() == today:
                return
    except OSError:
        pass
    if waiting:
        print("Gardener: %d proposal%s waiting in %s. When the user has a moment: 'review the garden'."
              % (waiting, "" if waiting == 1 else "s", batches[-1].replace(HOME, "~")))
        with open(stamp, "w", encoding="utf-8") as f:
            f.write(today)


STALE_DAYS = 3


def stale_notice():
    """One line, at most once a day, when changed files in the repo have sat uncommitted for STALE_DAYS or more:
    they are on no other Mac and on GitHub nowhere, and a later pull can stop on them."""
    import datetime
    import time
    out = git("status", "--porcelain", "--untracked-files=all").stdout.splitlines()
    ages = []
    for line in out:
        path = line[3:].split(" -> ")[-1].strip('"')
        try:
            ages.append((os.path.getmtime(os.path.join(REPO, path)), path))
        except OSError:
            continue
    old = [(m, p) for m, p in ages if time.time() - m >= STALE_DAYS * 86400]
    if not old:
        return
    stamp = os.path.join(HOME, ".claude", "garden", ".stale-notice")
    today = datetime.date.today().isoformat()
    try:
        with open(stamp, encoding="utf-8") as f:
            if f.read().strip() == today:
                return
    except OSError:
        pass
    oldest = min(old)
    days = int((time.time() - oldest[0]) // 86400)
    print("Harness: %d changed file%s in ~/creative-harness %s been uncommitted for %d+ days (oldest: %s, %d days). "
          "Mention it to the user; committing them is their call." % (len(old), "" if len(old) == 1 else "s",
                                                                    "has" if len(old) == 1 else "have", STALE_DAYS, oldest[1], days))
    os.makedirs(os.path.dirname(stamp), exist_ok=True)
    with open(stamp, "w", encoding="utf-8") as f:
        f.write(today)


def connector_notice():
    """One line naming every file that still carries an old connector id, and a table behind the app."""
    script = os.path.join(REPO, "settings", "connectors.py")
    if not os.path.isfile(script):
        return
    args = [sys.executable, script, "check"]
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        args += ["--project", os.environ["CLAUDE_PROJECT_DIR"]]
    out = subprocess.run(args, capture_output=True, text=True, timeout=TIMEOUT).stdout.strip()
    if out:
        print(out)


if __name__ == "__main__":
    for step in (main, garden_notice, stale_notice, connector_notice):
        try:
            step()
        except Exception:
            pass
    sys.exit(0)

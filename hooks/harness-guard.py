#!/usr/bin/env python3
"""PreToolUse guard for the harness itself, run on Edit, Write, MultiEdit, NotebookEdit and Bash.

Three zones (README, "Zones"):
- Locked: CLAUDE.md, hooks/, tests/, settings/, decisions/, check.py, check.sh, install.sh,
  harness.py, caps.json, .githooks/ in the repo, plus ~/.claude/settings.json, settings.local.json,
  ~/.claude/CLAUDE.md, ~/.claude/hooks/, ~/.claude/harness/ and ~/.claude.json. Any write is
  blocked unless the user approved that path (harness.py approve, which asks the user first).
- Proposed: skills/, vendor/ and agents/. Small edits pass. Replacing an existing .md file with
  Write, an edit that removes more than MAX_NET_REMOVED lines from a .md file, and deleting a
  file there are blocked unless approved: change by small edits, retire by moving to retired/.
- Everything else: not this guard's business.

The gardener worker (agent_type "gardener") writes only into ~/.claude/garden/ and runs no git
command beyond reading. A second working copy of the repo (git worktree) counts as the repo.

In Bash it blocks redirects, tee, rm, mv, cp, sed -i and the like that name a locked path, and
in the repo: git push --force, reset --hard, clean -f, branch -D and deleting a remote branch.
A script that opens files itself can still get past this; check.py flags such changes at commit.

Blocks with exit 2 and a message saying what to do instead. Any other failure lets the call
through (a broken guard must not stop all work) and says so on stderr.
"""
import json
import os
import re
import shlex
import sys
import time

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness"))))
CLAUDE = os.path.join(HOME, ".claude")
APPROVALS = os.path.join(CLAUDE, "harness", "approvals.json")
MAX_NET_REMOVED = 30

LOCKED_FILES = [os.path.join(REPO, p) for p in ("CLAUDE.md", "check.py", "check.sh", "install.sh", "harness.py",
                                               "caps.json", os.path.join(".git", "config"))] + [
    os.path.join(CLAUDE, "settings.json"), os.path.join(CLAUDE, "settings.local.json"),
    os.path.join(CLAUDE, "CLAUDE.md"), os.path.join(HOME, ".claude.json")]
LOCKED_DIRS = [os.path.join(REPO, p) for p in ("hooks", "tests", "settings", "decisions", ".githooks",
                                              os.path.join(".git", "hooks"))] + [
    os.path.join(CLAUDE, "hooks"), os.path.join(CLAUDE, "harness")]
PROPOSED_DIRS = [os.path.join(REPO, p) for p in ("skills", "vendor", "agents")]
GARDEN = os.path.join(CLAUDE, "garden")  # the only place the gardener worker may write

APPROVE_HINT = ("Ask the user first. With their yes for this change, run: python3 ~/creative-harness/harness.py "
                "approve '%s' --reason '<what and why>' (it asks them to confirm), then try again.")


def resolve(path, cwd):
    path = path.replace("${HOME}", HOME).replace("$HOME", HOME)
    if path == "~" or path.startswith("~/"):
        path = HOME + path[1:]
    elif path.startswith("~"):
        return None
    if not os.path.isabs(path):
        path = os.path.join(cwd or os.getcwd(), path)
    return canonical(os.path.realpath(path))


def canonical(path):
    """A path in another working copy of the repo (git worktree) as the same path in the repo, so its
    zones and approvals are the repo's: a second checkout is no way around the locks."""
    if inside(path, REPO):
        return path
    d = path
    for _ in range(20):
        gitfile = os.path.join(d, ".git")
        if os.path.isdir(gitfile):
            return path
        if os.path.isfile(gitfile):
            try:
                with open(gitfile, encoding="utf-8") as f:
                    target = f.read().strip()
            except OSError:
                return path
            if target.startswith("gitdir:"):
                gitdir = os.path.realpath(target[7:].strip())
                if inside(gitdir, os.path.join(REPO, ".git", "worktrees")):
                    return REPO + path[len(d):]
            return path
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return path


def inside(path, folder):
    return path == folder or path.startswith(folder.rstrip("/") + "/")


def zone(path):
    if path is None:
        return None
    if path in [os.path.realpath(p) for p in LOCKED_FILES] or path in LOCKED_FILES:
        return "locked"
    for d in LOCKED_DIRS:
        if inside(path, d) or inside(path, os.path.realpath(d)):
            return "locked"
    for d in PROPOSED_DIRS:
        if inside(path, d) or inside(path, os.path.realpath(d)):
            return "proposed"
    return None


def approved(path):
    try:
        with open(APPROVALS, encoding="utf-8") as f:
            entries = json.load(f)
    except (OSError, ValueError):
        return False
    now = time.time()
    for e in entries:
        target = os.path.realpath(os.path.expanduser(e.get("path", "")))
        if e.get("until", 0) >= now and (path == target or inside(path, target)):
            return True
    return False


def block(message):
    sys.stderr.write("Harness guard: " + message + "\n")
    sys.exit(2)


def lines(text):
    return len(str(text or "").splitlines())


def check_file_tool(tool, inp, cwd):
    path = resolve(inp.get("file_path") or inp.get("notebook_path") or "", cwd)
    z = zone(path)
    if z is None or approved(path):
        return
    if z == "locked":
        block("%s is locked: it changes only after the user's yes for this change. %s" % (path, APPROVE_HINT % path))
    if not path.endswith(".md"):
        return
    if tool == "Write" and os.path.exists(path):
        block("%s already exists: change it with small edits (Edit), not a whole-file rewrite. "
              "For a rewrite the user wants, %s" % (path, APPROVE_HINT % path))
    if tool in ("Edit", "MultiEdit"):
        edits = inp.get("edits") or [inp]
        removed = sum(lines(e.get("old_string")) - lines(e.get("new_string")) for e in edits)
        if removed > MAX_NET_REMOVED:
            block("this edit removes %d lines from %s (more than %d). Retire whole parts by moving them to "
                  "retired/, or for a cut the user wants, %s" % (removed, path, MAX_NET_REMOVED, APPROVE_HINT % path))


DELETE_VERBS = {"rm", "rmdir", "unlink", "shred", "truncate"}
COPY_VERBS = {"cp", "rsync", "install", "ln", "ditto"}
MODIFY_ALL = {"touch"}
MODIFY_SKIP_FIRST = {"chmod", "chown", "chgrp", "chflags"}
IN_PLACE = {"sed", "perl", "ruby", "gsed"}
WRAPPERS = {"sudo", "command", "builtin", "nohup", "time", "env", "xargs"}
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", "\n"}
OVERWRITE_REDIRECTS = {">", ">|", "&>"}
APPEND_REDIRECTS = {">>", "&>>"}
DANGEROUS_GIT = [
    (re.compile(r"\bpush\b.*(\s--force\b|\s--force-with-lease\b|\s-f\b|\s\+\S)"), "force-push"),
    (re.compile(r"\breset\b.*\s--hard\b"), "reset --hard"),
    (re.compile(r"\bclean\b.*\s-[a-zA-Z]*f"), "clean -f"),
    (re.compile(r"\bbranch\b.*\s-D\b"), "branch -D"),
    (re.compile(r"\bpush\b.*(\s--delete\b|\s:\S)"), "deleting a remote branch"),
    (re.compile(r"\b(filter-branch|filter-repo)\b"), "rewriting history"),
    (re.compile(r"\s--no-verify\b"), "skipping the commit check (--no-verify)"),
    (re.compile(r"\bcommit\b.*\s-[a-zA-Z]*n[a-zA-Z]*(\s|$)"), "skipping the commit check (commit -n)"),
    (re.compile(r"\bconfig\b.*core\.hookspath", re.I), "turning off the commit check (core.hooksPath)"),
]
SCRIPT_RUNNERS = {"python", "python3", "node", "perl", "ruby", "bash", "sh", "zsh", "osascript"}
SCRIPT_WRITES = re.compile(r"(open\([^)]*['\"][wa+]|write_text|write_bytes|writeFile|appendFile|unlink|rmtree|"
                           r"os\.remove|os\.rename|os\.replace|shutil\.(move|copy))")


def tokens(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()<>")
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def segments(toks):
    seg = []
    for t in toks:
        if t in SEPARATORS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def write_targets(seg):
    """(verb, words, [(path, kind)]) for one simple command; kind is overwrite, append, delete,
    move (the source of a mv) or modify."""
    targets = []
    words = []
    i = 0
    while i < len(seg):
        if seg[i] in OVERWRITE_REDIRECTS or seg[i] in APPEND_REDIRECTS:
            if i + 1 < len(seg):
                targets.append((seg[i + 1], "overwrite" if seg[i] in OVERWRITE_REDIRECTS else "append"))
            i += 2
            continue
        words.append(seg[i])
        i += 1
    while words and (words[0] in WRAPPERS or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])):
        words = words[1:]
    if not words:
        return None, words, targets
    verb = os.path.basename(words[0])
    flags = [w for w in words[1:] if w.startswith("-")]
    args = [w for w in words[1:] if not w.startswith("-")]
    if verb in DELETE_VERBS:
        targets += [(a, "delete") for a in args]
    elif verb == "mv" and len(args) >= 2:
        targets += [(a, "move") for a in args[:-1]] + [(args[-1], "overwrite")]
    elif verb in COPY_VERBS and args:
        targets.append((args[-1], "overwrite"))
    elif verb == "tee":
        targets += [(a, "append" if any(f in ("-a", "--append") for f in flags) else "overwrite") for a in args]
    elif verb in MODIFY_ALL:
        targets += [(a, "modify") for a in args]
    elif verb in MODIFY_SKIP_FIRST:
        targets += [(a, "modify") for a in args[1:]]
    elif verb in IN_PLACE and any(f == "-i" or f.startswith("-i") or f.startswith("--in-place") for f in flags):
        targets += [(a, "modify") for a in args if "/" in a and not a.startswith("s/") or os.path.splitext(a)[1] in (".md", ".py", ".json", ".sh", ".txt")]
    elif verb == "dd":
        targets += [(w[3:], "overwrite") for w in words[1:] if w.startswith("of=")]
    return verb, words, targets


def check_bash(command, cwd):
    try:
        toks = tokens(command)
    except ValueError:
        toks = command.split()
    for seg in segments(toks):
        verb, words, targets = write_targets(seg)
        dest = None
        if verb == "mv":
            mv_args = [w for w in words[1:] if not w.startswith("-")]
            dest = resolve(mv_args[-1], cwd) if mv_args else None
        for token, kind in targets:
            path = resolve(token, cwd)
            z = zone(path)
            if z is None or approved(path):
                continue
            if z == "locked":
                block("this command writes to %s, which is locked. %s" % (path, APPROVE_HINT % path))
            if kind == "delete":
                block("this command deletes %s. Retire skills, workers and their files by moving them into "
                      "~/creative-harness/retired/ (git mv), or %s" % (path, APPROVE_HINT % path))
            if kind == "move" and not (dest and inside(dest, REPO)):
                block("this command moves %s out of the harness. Move it into ~/creative-harness/retired/ "
                      "instead, or %s" % (path, APPROVE_HINT % path))
            if kind == "overwrite" and path.endswith(".md") and os.path.exists(path):
                block("this command replaces %s as a whole. Change it with small edits (Edit), or for a rewrite "
                      "the user wants, %s" % (path, APPROVE_HINT % path))
        if verb == "git":
            check_git(words, cwd)
        if verb in SCRIPT_RUNNERS and ("-c" in words or "-e" in words):
            code = " ".join(words).replace("~/", HOME + "/")
            for marker in [REPO, "creative-harness", os.path.join(CLAUDE, "settings"), "/.claude/hooks", ".claude.json"]:
                if marker in code and SCRIPT_WRITES.search(code):
                    block("this inline script looks like it writes to the harness (%s). Change harness files "
                          "with the file tools, in small edits, or %s" % (marker, APPROVE_HINT % REPO))


def check_git(words, cwd):
    repo_dir = cwd
    words = words[1:]
    if "-C" in words:
        i = words.index("-C")
        if i + 1 < len(words):
            repo_dir = resolve(words[i + 1], cwd)
            words = words[:i] + words[i + 2:]
    repo_dir = canonical(os.path.realpath(repo_dir or os.getcwd()))
    if not inside(repo_dir, REPO):
        return
    rest = " " + " ".join(words)
    for pattern, what in DANGEROUS_GIT:
        if pattern.search(rest):
            block("%s in the harness repo can lose work on this Mac or on GitHub. Ask the user to run it "
                  "themselves if they really want it." % what)
    sub = next((w for w in words if not w.startswith("-")), "")
    if sub == "rm":
        for w in words[words.index("rm") + 1:]:
            path = resolve(w, repo_dir) if not w.startswith("-") else None
            if zone(path) and not approved(path):
                block("git rm deletes %s. Retire it with git mv into retired/, or %s" % (path, APPROVE_HINT % path))
    if sub == "restore" and "--staged" not in words or sub == "checkout" and "--" in words \
            or sub == "stash" and any(w in ("drop", "clear") for w in words):
        block("git %s here throws away changes nobody has committed yet, and they may be the user's work "
              "in progress. Ask the user first." % sub)


GARDENER_GIT_READS = {"log", "status", "diff", "show", "blame", "rev-parse", "ls-files", "shortlog"}


def check_gardener(tool, inp, cwd):
    """The gardener proposes and the user decides: it writes only into ~/.claude/garden/."""
    msg = ("the gardener writes only its proposal in ~/.claude/garden/; the lead applies what the user "
           "accepts. Put this in the proposal instead.")
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = resolve(inp.get("file_path") or inp.get("notebook_path") or "", cwd)
        if not (path and inside(path, os.path.realpath(GARDEN))):
            block("%s: %s" % (path, msg))
        return
    command = str(inp.get("command", ""))
    try:
        toks = tokens(command)
    except ValueError:
        toks = command.split()
    for seg in segments(toks):
        verb, words, targets = write_targets(seg)
        for token, _ in targets:
            path = resolve(token, cwd)
            if path and not inside(path, os.path.realpath(GARDEN)) and path != "/dev/null":
                block("this command writes to %s: %s" % (path, msg))
        if verb == "git":
            sub = next((w for w in words[1:] if not w.startswith("-") and w != "-C"), "")
            if "-C" in words:
                rest = words[words.index("-C") + 2:]
                sub = next((w for w in rest if not w.startswith("-")), "")
            if sub not in GARDENER_GIT_READS:
                block("git %s: %s" % (sub, msg))
        if any(w.endswith(("harness.py", "install.sh", "link-skills.sh", "apply.py")) for w in words):
            block("approvals, installs and settings are the lead's and the user's: %s" % msg)
        if verb in SCRIPT_RUNNERS and ("-c" in words or "-e" in words):
            code = " ".join(words)
            if SCRIPT_WRITES.search(code) and "garden" not in code:
                block("this inline script looks like it writes outside ~/.claude/garden/: %s" % msg)


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        sys.exit(0)
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    if data.get("agent_type") == "gardener":
        check_gardener(tool, inp, cwd)
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        check_file_tool(tool, inp, cwd)
    elif tool == "Bash":
        check_bash(str(inp.get("command", "")), cwd)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # a broken guard lets the call through and says so
        sys.stderr.write("Harness guard failed (%s: %s); the call went through unchecked.\n" % (type(e).__name__, e))
        sys.exit(0)

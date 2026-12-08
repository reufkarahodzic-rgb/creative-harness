#!/usr/bin/env python3
"""SessionStart and SubagentStart hook: names the brand this session works for, in one line, from the brand
map (brands.md). SessionStart's plain stdout and SubagentStart's additionalContext both go into the context
(code.claude.com/docs/en/hooks.md), so the main session and every worker it starts read the same line. A worker
gets the line only when a brand is known: "not known" gives it nothing to act on, and the lead's brief names the
brand (decision 0036).

The session's folder path is matched against each row's folder words first; a path with words of two brands
is unknown. With no match, the signed-in claude.ai organisation (read from ~/.claude.json, since no hook input
carries it) picks the row whose account default it is.
It runs at every start, resume and compaction, so the line survives a compaction. It never blocks: any
failure prints nothing and exits 0.
"""
import json
import os
import re
import sys

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get(
    "HARNESS_REPO", os.path.dirname(os.path.dirname(os.path.realpath(__file__))))))
MAP = os.path.join(REPO, "brands.md")


def rows():
    """[{brand, words, accounts, truth, use, never}] from the map's table."""
    out = []
    with open(MAP, encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.startswith("|") or len(cells) < 6 or cells[0] in ("Brand", "") or set(cells[0]) <= set("-: "):
                continue
            out.append({"brand": cells[0], "words": [w.lower() for w in re.findall(r"`([^`]+)`", cells[1])],
                        "accounts": re.findall(r"[0-9a-f]{8}-[0-9a-f-]{27}", cells[2]),
                        "truth": cells[3], "use": cells[4], "never": cells[5]})
    return out


def org():
    try:
        with open(os.path.join(HOME, ".claude.json"), encoding="utf-8") as f:
            return (json.load(f).get("oauthAccount") or {}).get("organizationUuid")
    except (OSError, ValueError):
        return None


def pick(table, folder, account):
    path = folder.lower()
    hits = [r for r in table if any(w in path for w in r["words"])]
    if len(hits) == 1:
        return hits[0], "the folder"
    if hits:
        return None, "the folder names %s" % " and ".join(r["brand"] for r in hits)
    for r in table:
        if account and account in r["accounts"]:
            return r, "the signed-in account"
    return None, "neither the folder nor the account names one"


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    folder = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    row, why = pick(rows(), folder, org())
    if data.get("hook_event_name") == "SubagentStart":
        if row:
            line = ("Brand: %s (from %s, ~/creative-harness/brands.md). Truth from %s. Never use %s."
                    % (row["brand"], why, row["truth"], row["never"]))
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": line}}))
    elif row:
        print("Brand: %s (from %s, ~/creative-harness/brands.md). Truth from %s. Use %s. Never use %s. Name the brand "
              "first in every worker brief; if the user's words name another brand, ask at the grill."
              % (row["brand"], why, row["truth"], row["use"], row["never"]))
    else:
        print("Brand: not known (%s; ~/creative-harness/brands.md). When this session makes or changes work for a brand, "
              "the grill's first question asks which." % why)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)

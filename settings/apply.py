#!/usr/bin/env python3
"""Merge claude-settings.json into ~/.claude/settings.json. install.sh runs it after the user's yes.

  python3 ~/creative-harness/settings/apply.py            add what's missing
  python3 ~/creative-harness/settings/apply.py --dry-run  only show what it would add

It keeps every setting you already have and adds only the rules, hooks and keys that
are missing, so running it twice changes nothing. A key you set to another value
(the agent, say) stays yours, and it says so. A key still at a value the repo itself
set before (FORMER) came from the repo, so it moves to the repo's value now and is
listed with the rest (decision 0033). A key the repo no longer sets (DROPPED) and that is
still at a value the repo set before is removed, so the app's default applies; any other
value stays yours (decision 0035). Before writing, it copies the
current file to settings.json.backup-<time>; to undo, copy that back. Start a new
session afterwards so the gate loads.
"""
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.expanduser("~/.claude/settings.json")
# Values claude-settings.json carried before for a key. A key still at one of them is the repo's, not yours, so it
# moves to today's value; any other value stays yours (decision 0026 kept your keys; decision 0033 added this).
FORMER = {}
# Keys the repo set before and sets no more, with the values it set. A key still at one of them goes; another value
# stays yours. autoCompactWindow: 300k from 2026-12-01, 200k from 2026-12-02; since 2026-12-07 main chats compact on
# "auto" through modelSettings (decisions 0029, 0033, 0035).
DROPPED = {"autoCompactWindow": [300000, 200000]}


def main():
    with open(os.path.join(HERE, "claude-settings.json"), encoding="utf-8") as f:
        wanted = json.load(f)
    current = {}
    if os.path.exists(TARGET):
        with open(TARGET, encoding="utf-8") as f:
            current = json.load(f)

    merged = json.loads(json.dumps(current))
    added = []
    for key, value in wanted.items():
        if key in ("permissions", "hooks", "skillOverrides", "enabledPlugins"):
            continue
        if key not in merged:
            merged[key] = value
            added.append("key   %s: %s" % (key, json.dumps(value)))
        elif merged[key] != value and merged[key] in FORMER.get(key, []):
            added.append("key   %s: %s (was %s, the repo's earlier value)" % (key, json.dumps(value), json.dumps(merged[key])))
            merged[key] = value
        elif merged[key] != value:
            print("Kept your own setting for %s (%s; the repo says %s)." % (key, json.dumps(merged[key]), json.dumps(value)))
    for key, values in DROPPED.items():
        if key not in wanted and key in merged and merged[key] in values:
            added.append("drop  %s (was %s, the repo's earlier value)" % (key, json.dumps(merged.pop(key))))
    perms = merged.setdefault("permissions", {})
    for kind, rules in wanted.get("permissions", {}).items():
        have = perms.setdefault(kind, [])
        for rule in rules:
            if rule not in have:
                have.append(rule)
                added.append("%-5s %s" % (kind, rule))
    for event, entries in wanted.get("hooks", {}).items():
        have = merged.setdefault("hooks", {}).setdefault(event, [])
        for entry in entries:
            if entry not in have:
                have.append(entry)
                added.append("hook  %s: %s" % (event, entry["hooks"][0]["command"]))
    for key, label in (("skillOverrides", "skill"), ("enabledPlugins", "plugin")):
        have = merged.setdefault(key, {})
        for name, state in wanted.get(key, {}).items():
            if name not in have:
                have[name] = state
                added.append("%-5s %s: %s" % (label, name, json.dumps(state)))
            elif have[name] != state:
                print("Kept your own setting for %s %s (%s; the repo says %s)." % (label, name, have[name], state))
        if not merged[key]:
            del merged[key]

    if not added:
        print("Nothing to add: %s already has all of it." % TARGET)
        return
    print("%s %d entries in %s:" % ("Would add or update" if "--dry-run" in sys.argv else "Adding or updating",
                                    len(added), TARGET))
    for line in added:
        print("  " + line)
    if "--dry-run" in sys.argv:
        return

    if os.path.exists(TARGET):
        backup = TARGET + ".backup-" + time.strftime("%Y%m%d-%H%M%S")
        shutil.copy2(TARGET, backup)
        print("Backup: " + backup)
    tmp = TARGET + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, TARGET)
    print("Done. Start a new session so the gate loads.")


if __name__ == "__main__":
    main()

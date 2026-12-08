#!/usr/bin/env python3
"""Approvals for changes to locked harness files (README, "Zones").

  python3 ~/creative-harness/harness.py approve <path> --reason "<what and why>" [--minutes 60]
  python3 ~/creative-harness/harness.py status
  python3 ~/creative-harness/harness.py revoke <path>

`approve` records the user's yes for one file or folder; the guard hook then lets writes to it
through until the time runs out, and check.py accepts the commit. A permission rule asks the user
before `approve` runs, so the agent records an approval only after the user's yes in chat and a
second confirmation in the prompt. Approvals live in ~/.claude/harness/approvals.json, on this Mac.
"""
import argparse
import json
import os
import sys
import time

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
APPROVALS = os.path.join(HOME, ".claude", "harness", "approvals.json")


def load():
    try:
        with open(APPROVALS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save(entries):
    os.makedirs(os.path.dirname(APPROVALS), exist_ok=True)
    tmp = APPROVALS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, APPROVALS)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("approve")
    a.add_argument("path")
    a.add_argument("--reason", required=True)
    a.add_argument("--minutes", type=int, default=60)
    sub.add_parser("status")
    r = sub.add_parser("revoke")
    r.add_argument("path")
    args = ap.parse_args()

    now = time.time()
    entries = [e for e in load() if e.get("until", 0) > now - 7 * 86400]  # keep a week of history
    if args.cmd == "approve":
        path = os.path.realpath(os.path.expanduser(args.path))
        if args.minutes < 1 or args.minutes > 24 * 60:
            sys.exit("--minutes must be between 1 and 1440")
        entries.append({"path": path, "reason": args.reason, "at": now, "until": now + args.minutes * 60})
        save(entries)
        print("Approved for %d minutes: %s (%s)" % (args.minutes, path, args.reason))
    elif args.cmd == "revoke":
        path = os.path.realpath(os.path.expanduser(args.path))
        for e in entries:
            if e["path"] == path and e["until"] > now:
                e["until"] = now
        save(entries)
        print("Revoked: " + path)
    else:
        live = [e for e in entries if e["until"] > now]
        if not live:
            print("No open approvals.")
        for e in live:
            print("%s  until %s  (%s)" % (e["path"], time.strftime("%H:%M", time.localtime(e["until"])), e["reason"]))


if __name__ == "__main__":
    main()

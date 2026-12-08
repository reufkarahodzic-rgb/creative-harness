#!/usr/bin/env python3
"""Keeps a job's state through compaction. Runs on two hook events:

- PreCompact: prints instructions for the summary (Claude Code uses this hook's stdout as
  instructions for what the compaction summary keeps).
- SessionStart with source "compact": prints the newest job's last handoff from jobs/*/log.md,
  so the lead carries on from what's written down, not from the summary alone.

It always exits 0: on PreCompact, exit 2 would block the compaction. Outside a project with jobs
it prints only the PreCompact instructions.
"""
import glob
import json
import os
import sys

KEEP = ("Keep in the summary, word for word where it matters: the job folder path and the stop the job is at; "
        "every approval with its date (green light, budget, picks); the user's numbered notes not yet applied; "
        "decisions with their reasons; questions waiting for the next stop; which workers are still out, and on what. "
        "Leave out tool output, file contents and descriptions of images: the job folder holds them. "
        "Don't call tools while summarizing.")


def newest_log(project):
    logs = glob.glob(os.path.join(project, "jobs", "*", "log.md"))
    return max(logs, key=os.path.getmtime) if logs else None


def last_handoff(path, limit=2000):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    i = text.rfind("## Handoff")
    return text[i:i + limit].strip() if i >= 0 else None


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        data = {}
    project = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    if os.path.isfile(os.path.join(project, ".claude", "own-setup")):
        return  # a folder with its own agent setup runs its own compaction hook
    event = data.get("hook_event_name", "")
    log = newest_log(project)
    if event == "PreCompact":
        print(KEEP)
        if log:
            print("The newest job's log: %s" % log)
    elif event == "SessionStart" and log:
        print("After compaction: carry on from the job's written state, not the summary alone. "
              "Newest job log: %s" % log)
        print(last_handoff(log) or "It has no handoff yet: read brief.md and the end of log.md.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)

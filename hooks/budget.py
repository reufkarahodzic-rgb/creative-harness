#!/usr/bin/env python3
"""Job budgets for paid generation (Law 2), read by budget-gate.py. The steps, in order:

  First open each model's card (the models skill) and quote every call. Show the user one table: what gets
  made, its calls and credits, and a reserve of one call in ten (at least one) for resubmitting calls that
  fail unbilled. Then:
  budget.py propose <job> --calls N --credits X [--note TEXT]   record that table, before asking the user
  budget.py approve <job> [--by NAME]                          only after the user's yes; never for them
  budget.py charge --tool NAME [--note TEXT]                    a paid script, before each paid call
  budget.py refund <job> --error TEXT                           give back one call the service refused unbilled
  budget.py add <job> --calls N --credits X                     more calls, after a new yes
  budget.py status [<job>]                                      calls used against approved
  budget.py close <job>                                         no more paid calls for this job

Within an approved budget nothing asks again: the gate counts every paid connector call, and the first call
past the budget is blocked. Never approve for the user, and never route around a block.

The project is $CLAUDE_PROJECT_DIR, else the folder holding jobs/ above the current one, else the current
folder. Budgets live in jobs/<job>/budget.json.
`charge` counts one call exactly as the gate counts a connector call, and exits 2 when no
approved budget has calls left, so a script that calls a paid API directly stays inside the budget.
`refund` is for a call the service refused before generating anything, so nothing was billed (a language
check, a validation error). --error quotes the tool's own error; it goes into budget.json and spend.jsonl
for the user to audit. A call that generated anything, even a take you throw away, stays counted.
"""
import argparse
import fcntl
import glob
import json
import os
import sys
import time


def project_dir():
    """$CLAUDE_PROJECT_DIR, else the folder that holds jobs/ above the current folder, else the current folder.
    Run from inside jobs/<slug>/ (the shell has no $CLAUDE_PROJECT_DIR), the budget still lands where the
    gate reads it (legende-v-Brand A, 2026-11-17: it landed in jobs/<slug>/jobs/<slug>/ and the gate blocked)."""
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return os.environ["CLAUDE_PROJECT_DIR"]
    cwd = os.getcwd()
    parts = cwd.split(os.sep)
    if "jobs" in parts:
        root = os.sep.join(parts[: len(parts) - 1 - parts[::-1].index("jobs")]) or os.sep
        if os.path.isdir(os.path.join(root, "jobs")):
            return root
    return cwd


# The Claude session running this command. approve and add give the budget to it, so the gate charges only
# this session's calls to it (the hook's session_id is the same id).
SESSION = os.environ.get("CLAUDE_CODE_SESSION_ID")


def budget_path(job):
    return os.path.join(project_dir(), "jobs", job, "budget.json")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def load_gate():
    """budget-gate.py's counting code, so a script's call is counted the same way as a connector call."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "budget-gate.py")
    spec = importlib.util.spec_from_file_location("budget_gate", path)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate


def update(job, change):
    path = budget_path(job)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(os.path.join(os.path.dirname(path), ".budget.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        b = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                b = json.load(f)
        b = change(b)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(b, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    return b


def spent(job):
    """Credits billed so far, from the records of each take under jobs/<job>/raw/ (a generation counted once).

    A paid take saved with a .json beside it carries its credits; a record with "takes" lists several
    generations billed together. a first client retro C, jobs/example-job-08 (2026-11-16): status showed only the
    quote, so the spend had to be rebuilt by hand.
    """
    seen, total = set(), 0.0
    for f in sorted(glob.glob(os.path.join(project_dir(), "jobs", job, "raw", "**", "*.json"), recursive=True)):
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        records = d.values() if d and all(isinstance(v, dict) for v in d.values()) else [d]
        for r in records:
            try:
                c = float(r.get("credits", 0) or 0)
            except (TypeError, ValueError):
                continue
            if not c:
                continue
            key = tuple(sorted(r["takes"].values())) if isinstance(r.get("takes"), dict) else (
                r.get("generation_id") or r.get("generation") or f)
            if key not in seen:
                seen.add(key)
                total += c
    return total


def show(b, job):
    quoted, used = b.get("credits_quoted", "?"), spent(job)
    more = " · %.0f spent · %.0f left" % (used, float(quoted) - used) if used and isinstance(quoted, (int, float)) else ""
    print("%s: %s · calls %s of %s used · %s credits quoted%s%s" % (
        job, b.get("status"), b.get("calls_used", 0), b.get("calls_approved", 0),
        quoted, more, " · " + b["note"] if b.get("note") else ""))


def next_steps(job):
    """What an approved budget allows from here, printed after approve and add."""
    print("Within this budget the gate counts each paid connector call; a script that pays per call runs "
          "`budget.py charge --tool NAME` before each one. A call the service refused before generating anything "
          "goes back with `budget.py refund %s --error '<its error>'`. More calls take a new yes, then "
          "`budget.py add %s --calls N --credits X`." % (job, job))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("propose"); p.add_argument("job"); p.add_argument("--calls", type=int, required=True)
    p.add_argument("--credits", type=float, required=True); p.add_argument("--note", default="")
    a = sub.add_parser("approve"); a.add_argument("job"); a.add_argument("--by", default="user")
    d = sub.add_parser("add"); d.add_argument("job"); d.add_argument("--calls", type=int, required=True)
    d.add_argument("--credits", type=float, required=True)
    s = sub.add_parser("status"); s.add_argument("job", nargs="?")
    c = sub.add_parser("close"); c.add_argument("job")
    g = sub.add_parser("charge"); g.add_argument("--tool", required=True); g.add_argument("--note", default="")
    r = sub.add_parser("refund"); r.add_argument("job"); r.add_argument("--error", required=True)
    args = ap.parse_args()

    if args.cmd == "propose":
        def change(b):
            if b.get("status") == "approved":
                sys.exit("%s already has an approved budget; use `add` after the user's yes." % args.job)
            return {"job": args.job, "status": "proposed", "proposed_at": now(), "calls_approved": args.calls,
                    "calls_used": 0, "credits_quoted": args.credits, "note": args.note}
        show(update(args.job, change), args.job)
        print("Next: show the user the table (what gets made, its calls and credits, the reserve). Only after "
              "their yes, run `budget.py approve %s`; never approve for them." % args.job)
    elif args.cmd == "approve":
        def change(b):
            if b.get("status") != "proposed":
                sys.exit("No proposed budget for %s; run `propose` first." % args.job)
            b.update(status="approved", approved_by=args.by, approved_at=now())
            if SESSION:
                b["session"] = SESSION
            return b
        show(update(args.job, change), args.job)
        next_steps(args.job)
    elif args.cmd == "add":
        def change(b):
            if b.get("status") != "approved":
                sys.exit("%s has no approved budget to add to." % args.job)
            b["calls_approved"] = int(b.get("calls_approved", 0)) + args.calls
            b["credits_quoted"] = float(b.get("credits_quoted", 0)) + args.credits
            b.setdefault("additions", []).append({"at": now(), "calls": args.calls, "credits": args.credits})
            if SESSION:
                b["session"] = SESSION  # the session that got the new yes runs the calls
            return b
        show(update(args.job, change), args.job)
        next_steps(args.job)
    elif args.cmd == "close":
        def change(b):
            b["status"] = "closed"
            b["closed_at"] = now()
            return b
        show(update(args.job, change), args.job)
    elif args.cmd == "refund":
        if not args.error.strip():
            sys.exit("refund needs --error with the tool's own error text.")
        def change(b):
            if b.get("status") != "approved":
                sys.exit("%s has no approved budget to refund." % args.job)
            if int(b.get("calls_used", 0)) <= 0:
                sys.exit("%s has no counted call to refund." % args.job)
            b["calls_used"] = int(b["calls_used"]) - 1
            b.setdefault("refunds", []).append({"at": now(), "error": args.error})
            return b
        b = update(args.job, change)
        with open(os.path.join(os.path.dirname(budget_path(args.job)), "spend.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": now(), "refund": 1, "error": args.error}, ensure_ascii=False) + "\n")
        show(b, args.job)
    elif args.cmd == "charge":
        gate = load_gate()
        data = {"tool_name": args.tool, "agent_type": "script", "tool_input": {"note": args.note},
                "session_id": SESSION}
        for path in gate.budgets_with_calls_left(project_dir(), SESSION):
            if gate.take_one_call(path, data):
                print("%s: 1 call taken from %s" % (args.tool, os.path.basename(os.path.dirname(path))))
                return
        sys.stderr.write(gate.card_check.no_budget("%s is a paid call" % args.tool, "run it again") + "\n")
        sys.exit(2)
    else:
        jobs = [args.job] if args.job else sorted(os.path.basename(os.path.dirname(p)) for p in
                                                 glob.glob(os.path.join(project_dir(), "jobs", "*", "budget.json")))
        if not jobs:
            print("no budgets in %s/jobs" % project_dir())
        for job in jobs:
            with open(budget_path(job), encoding="utf-8") as f:
                show(json.load(f), job)


if __name__ == "__main__":
    main()

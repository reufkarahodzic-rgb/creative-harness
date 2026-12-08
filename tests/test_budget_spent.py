#!/usr/bin/env python3
"""budget.py status shows what was spent, from the takes' records (a first client retro C, jobs/example-job-08, 2026-11-16).

  python3 tests/test_budget_spent.py
"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with tempfile.TemporaryDirectory() as tmp:
    job = os.path.join(tmp, "jobs", "t")
    os.makedirs(os.path.join(job, "raw", "02-keyframes"))
    json.dump({"job": "t", "status": "approved", "calls_approved": 5, "calls_used": 2, "credits_quoted": 5000},
              open(os.path.join(job, "budget.json"), "w"))
    kf = os.path.join(job, "raw", "02-keyframes")
    json.dump({"generation_id": "g1", "credits": 890}, open(os.path.join(kf, "S01.json"), "w"))
    json.dump({"generation_id": "g1", "credits": 890}, open(os.path.join(kf, "S01-take1.json"), "w"))  # same take, twice
    json.dump({"generation_id": "g2", "credits": 1125}, open(os.path.join(kf, "S02.json"), "w"))
    json.dump({"takes": {"a.png": "g3", "b.png": "g4"}, "credits": 1780}, open(os.path.join(kf, "S03.json"), "w"))
    out = subprocess.run([sys.executable, os.path.join(ROOT, "hooks", "budget.py"), "status", "t"],
                         capture_output=True, text=True, env=dict(os.environ, CLAUDE_PROJECT_DIR=tmp)).stdout
    ok = "3795 spent" in out and "1205 left" in out
    print(("ok  " if ok else "FAIL") + " budget status counts each take once: " + out.strip())
    sys.exit(0 if ok else 1)

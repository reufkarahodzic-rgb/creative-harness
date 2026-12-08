"""Tests for the VidLab route: paid-api-guard.py on Bash commands, and vidlab.py's paid call against a fake
VidLab on localhost with a throwaway project, so nothing is billed.

Run: python3 ~/creative-harness/tests/test_vidlab_route.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "..", "hooks", "paid-api-guard.py")
BUDGET = os.path.join(HERE, "..", "hooks", "budget.py")
VIDLAB = os.path.join(HERE, "..", "skills", "models", "scripts", "vidlab.py")
failures = []


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


# 1. The guard: direct VidLab calls, their CLI and the stored key are blocked; the route script, free
#    catalogue reads and plain mentions pass.
def guard(command):
    p = subprocess.run([sys.executable, GUARD], input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}),
                       capture_output=True, text=True)
    return p.returncode, p.stderr


S = "python3 ~/.claude/skills/models/scripts/vidlab.py"
cases = [
    (S + " run seedance-2.5 --input @in.json --max-usd 1.1 --out raw/s1 --name s1-t1", 0),
    ("python3 /home/example/creative-harness/skills/models/scripts/vidlab.py balance", 0),
    (S + " models --kind video | head", 0),
    ("curl -s https://vidlab.ai/v1/models", 0),
    ("curl -s -X POST https://vidlab.ai/v1/estimate -d '{}'", 0),
    ("curl -s https://vidlab.ai/v1/openapi.json -o spec.json", 0),
    ("grep -n vidlab.ai/v1/generations notes.md", 0),
    ("git commit -m 'Add the vidlab route and its guard'", 0),
    ("ls ~/VidLabAI && cat ~/VidLabAI/CLAUDE.md", 0),
    ("curl -s -X POST https://vidlab.ai/v1/generations -H 'Authorization: Bearer x' -d '{}'", 2),
    ("curl https://vidlab.ai/v1/balance -H \"Authorization: Bearer $VIDLAB_API_KEY\"", 2),
    ("curl -L https://vidlab.ai/v1/generations/gen_1/content -o out.mp4", 2),
    ("curl -s https://vidlab.ai/v1/image-router/generate -d @b.json", 2),
    ("python3 -c \"import urllib.request; urllib.request.urlopen('https://vidlab.ai/v1/generations')\"", 2),
    ("cd jobs/x && vidlab run seedance-2.5 --prompt fox --wait", 2),
    ("npx @vidlab/cli run seedance-2.5 --prompt fox", 2),
    ("npm install -g @vidlab/cli", 2),
    ("security find-generic-password -s vidlab-api -a claude-code -w", 2),
    ("echo $VIDLAB_API_KEY", 2),
    ("printenv VIDLAB_API_KEY", 2),
    (S + " balance; curl -X POST https://vidlab.ai/v1/generations -d '{}'", 2),
]
for cmd, want in cases:
    check("guard: " + cmd[:70], guard(cmd)[0], want)
check("guard message names the route script", "vidlab.py" in guard("vidlab run x")[1], True)
check("guard message carries every Law 2 step (decision 0021)",
      [s for s in ("propose", "approve", "charge", "refund", "add") if "budget.py " + s not in guard("vidlab run x")[1]],
      [])
p = subprocess.run([sys.executable, GUARD], input="not json", capture_output=True, text=True)
check("guard: unreadable input passes", p.returncode, 0)


# 2. vidlab.py run against a fake VidLab.
STATE = {"reserved": 0.29, "credit": True, "outcome": "succeeded", "submit": "ok", "posts": [], "uploads": 0}
PNG = b"\x89PNG\r\n\x1a\nfake"


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/v1/uploads":
            STATE["uploads"] += 1
            return self.send(200, {"data": {"url": "https://files.example/u%d.png" % STATE["uploads"], "mime": "image/png",
                                            "bytes": len(raw), "kind": "image", "expires_at": "2026-12-01T00:00:00Z"}})
        body = json.loads(raw)
        if self.path == "/v1/generations/quote":
            return self.send(200, {"data": {"object": "quote", "model": body["model"], "variant": "*", "unit": "per_second",
                                            "units": 10, "price_usd": 0.2, "quoted_usd": 0.2, "reserved_usd": STATE["reserved"],
                                            "estimated_seconds": 40, "available_usd": 9.5, "enough_credit": STATE["credit"]}})
        if self.path == "/v1/generations":
            STATE["posts"].append({"body": body, "auth": self.headers.get("Authorization"),
                                   "idem": self.headers.get("Idempotency-Key")})
            if STATE["submit"] == "refuse":
                return self.send(400, {"error": {"code": "invalid_input", "message": "text is too long", "type": "invalid_request_error"}})
            return self.send(202, {"data": {"id": "gen_1", "object": "generation", "status": "queued"}})
        self.send(404, {"error": {"code": "not_found", "message": self.path}})

    def do_GET(self):
        if self.path.startswith("/v1/generations/gen_1"):
            g = {"id": "gen_1", "object": "generation", "status": STATE["outcome"], "model": "vidlab-video-flash",
                 "variant": "*", "units": 10, "price_usd": 0.2, "created_at": "t", "finished_at": "t", "outputs": []}
            if STATE["outcome"] == "succeeded":
                g["outputs"] = [{"url": "http://127.0.0.1:%d/files/out.png" % PORT, "mime": "image/png"}]
            else:
                g["error"] = {"code": "content_policy", "message": "blocked", "retryable": False}
            return self.send(200, {"data": g})
        if self.path == "/files/out.png":
            self.send_response(200)
            self.send_header("Content-Length", str(len(PNG)))
            self.end_headers()
            return self.wfile.write(PNG)
        self.send(404, {"error": {"code": "not_found", "message": self.path}})


server = HTTPServer(("127.0.0.1", 0), Fake)
PORT = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()

project = tempfile.mkdtemp(prefix="vidlab-test-")
env = dict(os.environ, CLAUDE_PROJECT_DIR=project, CLAUDE_CODE_SESSION_ID="test-session",
           VIDLAB_BASE_URL="http://127.0.0.1:%d" % PORT, VIDLAB_API_KEY="test-key")
out = os.path.join(project, "jobs", "t1", "raw", "s1")


def run(name, max_usd="0.30", extra=None):
    inp = extra or {"text": "Hello there.", "aspect_ratio": "9:16"}
    return subprocess.run([sys.executable, VIDLAB, "run", "vidlab-video-flash", "--input", json.dumps(inp), "--max-usd",
                           max_usd, "--out", out, "--name", name], capture_output=True, text=True, env=env, cwd=project)


def used():
    with open(os.path.join(project, "jobs", "t1", "budget.json")) as f:
        return json.load(f)["calls_used"]


def budget(*args):
    return subprocess.run([sys.executable, BUDGET, *args], capture_output=True, text=True, env=env)


r = run("no-budget")
check("run: no approved budget exits 2", r.returncode, 2)
check("run: no budget, nothing submitted", len(STATE["posts"]), 0)

budget("propose", "t1", "--calls", "5", "--credits", "1.5")
budget("approve", "t1")

r = run("t1")
check("run: success exits 0", r.returncode, 0)
check("run: output downloaded", open(os.path.join(out, "t1.png"), "rb").read() if os.path.exists(os.path.join(out, "t1.png")) else None, PNG)
side = json.load(open(os.path.join(out, "t1.vidlab.json")))
check("run: sidecar records id, price and job", (side["id"], side["price_usd"], side["job"]), ("gen_1", 0.2, "t1"))
check("run: one budget call used", used(), 1)
post = STATE["posts"][-1]
check("run: max_cost_usd is the quoted hold", post["body"]["max_cost_usd"], 0.29)
check("run: key sent as Bearer", post["auth"], "Bearer test-key")
check("run: Idempotency-Key sent", bool(post["idem"]), True)

r = run("t1")
check("run: an existing take name is refused", (r.returncode, len(STATE["posts"])), (1, 1))

STATE["reserved"] = 0.50
r = run("t2")
check("run: hold above --max-usd stops before charging", (r.returncode, used(), len(STATE["posts"])), (1, 1, 1))
check("run: the stop says so", "STOP" in r.stderr, True)
STATE["reserved"] = 0.29

STATE["credit"] = False
r = run("t3")
check("run: short wallet stops before charging", (r.returncode, used(), len(STATE["posts"])), (1, 1, 1))
STATE["credit"] = True

STATE["outcome"] = "failed"
r = run("t4")
check("run: failed generation exits 1", r.returncode, 1)
check("run: failed generation gives the call back", used(), 1)
check("run: refund logged with VidLab's error", "content_policy" in open(os.path.join(project, "jobs", "t1", "spend.jsonl")).read(), True)
STATE["outcome"] = "succeeded"

STATE["submit"] = "refuse"
r = run("t5")
check("run: refused submit gives the call back", (r.returncode, used()), (1, 1))
STATE["submit"] = "ok"

img = os.path.join(project, "start.png")
with open(img, "wb") as f:
    f.write(PNG)
r = run("t6", extra={"prompt": "a slow push in", "images": [img]})
check("run: a local file is uploaded and sent as its link", STATE["posts"][-1]["body"]["input"]["images"], ["https://files.example/u1.png"])
check("run: second success counted", used(), 2)

server.shutdown()
shutil.rmtree(project)
print("\nALL PASSED" if not failures else "\n%d FAILED: %s" % (len(failures), failures))
sys.exit(1 if failures else 0)

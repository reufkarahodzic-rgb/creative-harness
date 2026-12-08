#!/usr/bin/env python3
"""VidLab (vidlab.ai) route: the one way our sessions call VidLab's API.

  vidlab.py models [--kind video|image|audio]        the catalogue with prices (free, no key)
  vidlab.py model <id>                               one model's input fields and prices (free, no key)
  vidlab.py estimate <model> --input JSON            list price for one call (free, no key)
  vidlab.py balance                                  what the key can spend now (free)
  vidlab.py quote <model> --input JSON               exact price, hold and credit check (free)
  vidlab.py upload <file>                            upload a local file, print its link (free, kept 7 days)
  vidlab.py run <model> --input JSON --max-usd X --out DIR --name BASE
                                                     one paid generation, inside the job's budget
  vidlab.py get <gen_id> [--out DIR --name BASE]     wait for / download an existing generation (free)
  vidlab.py list [--limit N]                         your recent generations (free)

--input is a JSON object or @path/to/input.json. In `run`, `quote` and `estimate`, a local file path in
images, end_image, video, videos, audio or audios is uploaded first (free) and replaced by its link.

`run` is the paid call. In order it: quotes the exact request; stops if the price that may be held is
above --max-usd (the per-call price from the job's approved budget table) or the wallet is short; takes
one call from the job's budget with `budget.py charge` (stops when no approved budget has calls left);
submits with max_cost_usd set to the quoted hold, so a backup route can never charge more; waits; and
downloads every output to DIR/BASE.<ext> with DIR/BASE.vidlab.json next to it (request, quote, final
price, generation id). A generation that failed is never billed by VidLab, so `run` gives the budget
call back with `budget.py refund`. It never submits again on its own: a retry is a new `run`.

The key is read from the macOS Keychain (service vidlab-api, account claude-code), else from
$VIDLAB_API_KEY. Store it once, yourself, in Terminal:
    security add-generic-password -s vidlab-api -a claude-code -w
(it asks for the key and never shows it). $VIDLAB_BASE_URL overrides https://vidlab.ai for tests.
"""
import argparse
import json
import mimetypes
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("VIDLAB_BASE_URL", "https://vidlab.ai").rstrip("/")
UA = "creative-harness-vidlab/1.0"
KEYCHAIN = ("vidlab-api", "claude-code")
BUDGET = os.path.expanduser("~/.claude/hooks/budget.py")
FILE_FIELDS = ("images", "end_image", "video", "videos", "audio", "audios")
EXT = {"video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm", "image/png": ".png",
       "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif", "audio/mpeg": ".mp3",
       "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/mp4": ".m4a", "audio/ogg": ".ogg"}


class ApiError(Exception):
    def __init__(self, status, body):
        self.status = status
        self.body = body
        err = body.get("error", {}) if isinstance(body, dict) else {}
        self.code = err.get("code", "http_%s" % status)
        super().__init__("%s %s: %s" % (status, self.code, err.get("message", body)))


def die(msg, code=1):
    sys.stderr.write(msg.rstrip() + "\n")
    sys.exit(code)


def api_key():
    if os.environ.get("VIDLAB_API_KEY"):
        return os.environ["VIDLAB_API_KEY"].strip()
    try:
        out = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN[0], "-a", KEYCHAIN[1], "-w"],
                             capture_output=True, text=True, timeout=20)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    die("No VidLab key. The user stores it once in Terminal (it asks for the key and never shows it):\n"
        "    security add-generic-password -s vidlab-api -a claude-code -w")


def request(method, path, body=None, key=None, headers=None, raw=None, timeout=90):
    url = path if path.startswith("http") else BASE + path
    h = {"User-Agent": UA, "Accept": "application/json"}
    if key:
        h["Authorization"] = "Bearer " + key
    data = None
    if raw is not None:
        data = raw
    elif body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            text = r.read().decode() or "{}"
            return json.loads(text), dict(r.headers)
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace")
        try:
            parsed = json.loads(text)
        except ValueError:
            parsed = {"error": {"code": "http_%s" % e.code, "message": text[:500]}}
        raise ApiError(e.code, parsed)


def load_input(arg):
    if arg is None:
        return {}
    text = open(arg[1:], encoding="utf-8").read() if arg.startswith("@") else arg
    try:
        value = json.loads(text)
    except ValueError as e:
        die("--input is not valid JSON: %s" % e)
    if not isinstance(value, dict):
        die("--input must be a JSON object, like {\"prompt\": \"...\"}")
    return value


def upload(path, key):
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        body, _ = request("POST", "/v1/uploads", key=key, raw=f.read(), headers={"Content-Type": mime}, timeout=600)
    return body["data"]


def upload_local_files(inp, key):
    """Replace local paths in file fields with upload links, so a request can name files on disk."""
    def fix(v):
        if isinstance(v, str) and not v.startswith(("https://", "http://", "data:")) and os.path.isfile(os.path.expanduser(v)):
            d = upload(os.path.expanduser(v), key)
            print("uploaded %s -> %s" % (v, d["url"]))
            return d["url"]
        return v
    for field in FILE_FIELDS:
        if field in inp:
            inp[field] = [fix(x) for x in inp[field]] if isinstance(inp[field], list) else fix(inp[field])
    return inp


def charge(model, note):
    """One call from the job's approved budget. Returns the job's slug, or exits when there is none."""
    out = subprocess.run([sys.executable, BUDGET, "charge", "--tool", "vidlab:" + model, "--note", note[:200]],
                         capture_output=True, text=True)
    if out.returncode != 0:
        die(out.stderr or out.stdout or "budget.py charge refused the call.", 2)
    print(out.stdout.strip())
    m = re.search(r"1 call taken from (\S+)", out.stdout)
    return m.group(1) if m else None


def refund(job, error):
    if not job:
        print("NOTE: could not tell which job paid for this call; refund it by hand: "
              "budget.py refund <job> --error '%s'" % error)
        return
    out = subprocess.run([sys.executable, BUDGET, "refund", job, "--error", error], capture_output=True, text=True)
    print((out.stdout or out.stderr).strip())


def wait(gen_id, key):
    started = time.time()
    while True:
        body, _ = request("GET", "/v1/generations/%s?wait=60" % gen_id, key=key, timeout=120)
        g = body["data"]
        if g["status"] in ("succeeded", "failed"):
            return g
        print("  %s %s, %ds" % (gen_id, g["status"], time.time() - started), flush=True)


def download(g, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for i, o in enumerate(g.get("outputs") or []):
        url = o["url"]
        ext = EXT.get(o.get("mime", "")) or os.path.splitext(url.split("?")[0])[1] or ".bin"
        path = os.path.join(out_dir, name + ("" if i == 0 else "-%d" % (i + 1)) + ext)
        if os.path.exists(path):
            die("%s already exists: every take gets a new name (new version, new file). Nothing was overwritten; the file is "
                "still on VidLab for 30 days: vidlab.py get %s --out DIR --name NEW" % (path, g["id"]))
        req = urllib.request.Request(url, headers={"User-Agent": UA})  # signed link: no key sent
        with urllib.request.urlopen(req, timeout=600) as r, open(path + ".part", "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        os.replace(path + ".part", path)
        paths.append(path)
    return paths


def write_sidecar(out_dir, name, record):
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name + ".vidlab.json"), "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=1)


def cmd_run(a):
    key = api_key()
    out_dir, name = os.path.abspath(a.out), a.name
    if os.path.exists(os.path.join(out_dir, name + ".vidlab.json")):
        die("%s/%s.vidlab.json exists: give this take a new --name." % (out_dir, name))
    inp = upload_local_files(load_input(a.input), key)
    req = {"model": a.model, "input": inp}

    q = request("POST", "/v1/generations/quote", body=req, key=key)[0]["data"]
    hold = float(q.get("reserved_usd") or q["quoted_usd"])
    print("quote: %s %s, %s %s, $%.3f if it succeeds, $%.3f held, ~%ss, $%.2f available"
          % (q["model"], q["variant"], q["units"], q["unit"], q["quoted_usd"], hold,
             q.get("estimated_seconds"), q["available_usd"]))
    for w in (q.get("price_note"), q.get("note")):
        if w:
            print("  note: " + w)
    if q.get("warnings"):
        print("  warnings: " + json.dumps(q["warnings"], ensure_ascii=False))
    if hold > a.max_usd + 1e-9:
        die("STOP: this call may cost $%.3f, above --max-usd $%.3f from the approved budget table. Nothing was "
            "charged. Re-quote the job and ask the user before raising it." % (hold, a.max_usd))
    if not q.get("enough_credit", True):
        die("STOP: the VidLab wallet has $%.2f, short of the $%.3f hold. Nothing was charged. The user tops "
            "up at https://vidlab.ai (credit is theirs to buy)." % (q["available_usd"], hold))

    job = charge(a.model, a.note or name)
    idem = str(uuid.uuid4())
    record = {"model": a.model, "input": inp, "quote": q, "max_cost_usd": hold, "idempotency_key": idem,
              "job": job, "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    body = dict(req, max_cost_usd=hold)
    g = None
    for attempt in range(3):  # same Idempotency-Key: a resend returns the job already made, never a second one
        try:
            g = request("POST", "/v1/generations", body=body, key=key, headers={"Idempotency-Key": idem})[0]["data"]
            break
        except ApiError as e:
            if e.status >= 500 and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            if e.status < 500:  # refused before anything was made or held
                refund(job, "vidlab %s: %s" % (e.code, e))
            else:
                print("The submit may or may not have gone through; the call stays counted. Check with "
                      "`vidlab.py list` (idempotency key %s)." % idem)
            die("SUBMIT FAILED: %s" % e)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            write_sidecar(out_dir, name, dict(record, status="unknown", error=str(e)))
            die("SUBMIT UNCLEAR (%s). The call stays counted. Check `vidlab.py list` for idempotency key %s."
                % (e, idem))
    record["id"] = g["id"]
    write_sidecar(out_dir, name, dict(record, status=g["status"]))
    print("submitted %s (%s); waiting" % (g["id"], g["status"]), flush=True)

    g = wait(g["id"], key)
    record.update(status=g["status"], price_usd=g.get("price_usd"), finished_at=g.get("finished_at"))
    if g["status"] == "failed":
        err = g.get("error") or {}
        record["error"] = err
        write_sidecar(out_dir, name, record)
        refund(job, "vidlab %s: %s" % (err.get("code"), err.get("message")))
        die("FAILED (not billed by VidLab): %s: %s%s" % (err.get("code"), err.get("message"),
            " (retryable: a new run is a new call)" if err.get("retryable") else ""))
    record["outputs"] = download(g, out_dir, name)
    write_sidecar(out_dir, name, record)
    print("succeeded: $%s charged" % g.get("price_usd"))
    for p in record["outputs"]:
        print("  " + p)


def cmd_get(a):
    key = api_key()
    g = wait(a.id, key) if not a.no_wait else request("GET", "/v1/generations/" + a.id, key=key)[0]["data"]
    print(json.dumps({k: g.get(k) for k in ("id", "status", "model", "variant", "price_usd", "error",
                                              "created_at", "finished_at")}, indent=1))
    if a.out and g["status"] == "succeeded":
        for p in download(g, os.path.abspath(a.out), a.name or g["id"]):
            print("  " + p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("models"); s.add_argument("--kind")
    s = sub.add_parser("model"); s.add_argument("id")
    for n in ("estimate", "quote"):
        s = sub.add_parser(n); s.add_argument("model"); s.add_argument("--input")
    sub.add_parser("balance")
    s = sub.add_parser("upload"); s.add_argument("file")
    s = sub.add_parser("run"); s.add_argument("model"); s.add_argument("--input", required=True)
    s.add_argument("--max-usd", type=float, required=True, help="the per-call price in the approved budget table")
    s.add_argument("--out", required=True); s.add_argument("--name", required=True); s.add_argument("--note", default="")
    s = sub.add_parser("get"); s.add_argument("id"); s.add_argument("--out"); s.add_argument("--name")
    s.add_argument("--no-wait", action="store_true")
    s = sub.add_parser("list"); s.add_argument("--limit", type=int, default=20)
    a = ap.parse_args()

    try:
        if a.cmd == "models":
            for m in request("GET", "/v1/models")[0]["data"]:
                if a.kind and m.get("kind") != a.kind:
                    continue
                prices = ", ".join("%s $%s" % (k, v) for k, v in (m.get("prices") or {}).items())
                print("%-28s %-6s %-11s %s  [%s]" % (m["id"], m.get("kind"), m.get("unit"), prices, m.get("status")))
        elif a.cmd == "model":
            print(json.dumps(request("GET", "/v1/models/" + a.id)[0]["data"], indent=1, ensure_ascii=False))
        elif a.cmd == "estimate":
            inp = load_input(a.input)
            values = [x for f in FILE_FIELDS for x in (inp.get(f) if isinstance(inp.get(f), list) else [inp.get(f)])]
            if any(isinstance(x, str) and os.path.isfile(os.path.expanduser(x)) for x in values):
                inp = upload_local_files(inp, api_key())  # a key only when a local file must be uploaded
            print(json.dumps(request("POST", "/v1/estimate", body={"model": a.model, "input": inp})[0]["data"], indent=1))
        elif a.cmd == "quote":
            key = api_key()
            inp = upload_local_files(load_input(a.input), key)
            print(json.dumps(request("POST", "/v1/generations/quote", body={"model": a.model, "input": inp},
                                     key=key)[0]["data"], indent=1))
        elif a.cmd == "balance":
            print(json.dumps(request("GET", "/v1/balance", key=api_key())[0]["data"], indent=1))
        elif a.cmd == "upload":
            print(json.dumps(upload(a.file, api_key()), indent=1))
        elif a.cmd == "run":
            cmd_run(a)
        elif a.cmd == "get":
            cmd_get(a)
        elif a.cmd == "list":
            for g in request("GET", "/v1/generations?limit=%d" % a.limit, key=api_key())[0]["data"]:
                print("%s  %-9s %-22s $%s  %s" % (g["id"], g["status"], g["model"], g.get("price_usd"), g.get("created_at")))
    except ApiError as e:
        die("VidLab: %s" % e)
    except urllib.error.URLError as e:
        die("Could not reach VidLab: %s" % e)


if __name__ == "__main__":
    main()

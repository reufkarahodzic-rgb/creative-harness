#!/usr/bin/env python3
"""Law 2 at the time of the call: a paid call waits until the agent making it opened that model's own card.

Not a hook itself: budget-gate.py (connector calls) and paid-api-guard.py (`vidlab.py run`) call it.
Decision 0011.

- Each card names its model on a `Model ids:` line near the top: every id a route calls it by, in
  backticks, matched exactly (so GPT Image 2 and 2.5, or Kling 3.0 and 4.0, are told apart).
- The call's model comes from `model`, `model_id`, `slug`, `params.model`, then `mode` (except on the
  tools in FIELD_NOT_MODEL). A Magnific `images_generate` with a brand kit runs Magnific One whatever its
  `mode` (KIT_MODEL); a `video_generate` with a kit and no `slug` is blocked (KIT_NEEDS_FIELD). A Higgsfield
  `quote:` ref takes the model of the quote that made it, an
  ElevenLabs flow run the models of its nodes (latest change wins), a batch the models of its requests.
  These lookups read every record of the session, since the lead may quote or build what a worker runs;
  what they found is kept per session, so each call reads only what was written since the last.
- The card must be opened in the calling agent's own record: the lead's session record, or the worker's
  subagents/agent-<id>.jsonl. A read by the lead doesn't count for a worker, nor the other way round.
  Opened means a Read or Grep of the card file, or a Bash command naming it outside a heredoc; the
  models skill alone is not a card.
- No card lists the model: blocked. No model can be read from the call: it passes only if this agent
  opened some card, and the call's shape goes to the gate log for the gardener.
- Blocks and fallbacks go to ~/.claude/harness/gate-events.jsonl ("gate": "money"). Cards an agent was
  seen to open are remembered per session, agent and card in ~/.claude/harness/card-reads/.
"""
import datetime
import glob
import json
import os
import re
import shlex

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
MODELS = os.path.join(REPO, "skills", "models")
CARD_DIRS = ("cards", os.path.join("elevenlabs-route", "cards"))
HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
SEEN = os.path.join(HOME, ".claude", "harness", "card-reads")
EVENTS = os.path.join(HOME, ".claude", "harness", "gate-events.jsonl")

MODEL_IDS = re.compile(r"^Model ids:(.*)$", re.M)
# On these tools the named field is not the media model (tool schemas, 2026-11-30): images_retouch's `mode`
# is the edit (replace, erase, edit), spaces_run's the run scope, video_illusion_generate's and
# images_animate_svg's a quality tier, and video_move_create's `model` the agent's own language model.
FIELD_NOT_MODEL = {"images_retouch": "mode", "spaces_run": "mode", "video_illusion_generate": "mode",
                   "images_animate_svg": "mode", "video_move_create": "model"}
# A Magnific images_generate with a brand kit runs Magnific One, whatever its `mode` says: the schema's `brandKitId`
# "Forces Magnific One", and images_models_list says "Brand Kit only works with Magnific One" (2026-11-30). A kit's
# validation round (`extraSettings.validationRunId`) overrides the call's other arguments with the kit's scenario.
KIT_MODEL = {"images_generate": "magnific-one"}
# On these tools a kit with the named field empty leaves the model to the service, and neither the call nor the docs
# say which runs (video_generate: "Only when model lists `brandKit`"; no catalog entry did on 2026-11-30). Such a
# call is blocked until it names its model (the user, 2026-11-30).
KIT_NEEDS_FIELD = {"video_generate": "slug"}
NO_MODEL = {"", "auto"}  # an optional model field left to the service's own pick
CARD_PATH = re.compile(r"(models/)?((?:elevenlabs-route/)?cards/)([\w.+-]+\.md)")
HEREDOC = re.compile(r"(?<!<)<<-?(?!<)\s*(['\"]?)([A-Za-z_]\w*)\1")
CARD_TOOLS = {"Read": "file_path", "Grep": "path", "Bash": "command"}

# Law 2's steps, in the blocks that send an agent to the job's budget (budget-gate.py, budget.py charge,
# paid-api-guard.py), so the detail shows up where it's needed instead of in the entry file (decision 0021).
MONEY_STEPS = (
    "Law 2, step by step: open the model's card (the models skill) and quote every call; show the user one "
    "table with what gets made, its calls and credits, and a reserve of one call in ten (at least one) for "
    "resubmitting calls that fail unbilled; record it with `python3 ~/.claude/hooks/budget.py propose <job> "
    "--calls N --credits X`; only after the user's yes, run `budget.py approve <job>`. Within the budget the gate "
    "counts each paid connector call, and a script that pays per call takes each one with `budget.py charge "
    "--tool NAME`. A call the service refused before generating anything goes back with `budget.py refund <job> "
    "--error '<its error>'`. More calls take a new yes and `budget.py add <job> --calls N --credits X`. Never "
    "approve for the user, and never route around a block.")


def no_budget(what, then):
    """The money gate's block when no approved budget has calls left: budget-gate.py and budget.py charge."""
    return ("BLOCKED: %s, and this project has no approved job budget with calls left (jobs/*/budget.json). "
            "A worker stops here and reports to the lead. %s Then %s." % (what, MONEY_STEPS, then))


# --- the cards ---------------------------------------------------------------------------------------

def card_files():
    """{card key: absolute path}, the key relative to skills/models (cards/kling-4.0.md)."""
    out = {}
    for d in CARD_DIRS:
        for path in glob.glob(os.path.join(MODELS, d, "*.md")):
            out[os.path.relpath(path, MODELS)] = path
    return out


def model_ids(text):
    """The ids on a card's `Model ids:` line, or None when it has no such line near the top."""
    m = MODEL_IDS.search("\n".join(text.splitlines()[:15]))
    return [i.strip() for i in re.findall(r"`([^`]+)`", m.group(1)) if i.strip()] if m else None


def card_index():
    """{model id, lowercased: {card keys that list it}}."""
    index = {}
    for key, path in card_files().items():
        try:
            with open(path, encoding="utf-8") as f:
                ids = model_ids(f.read(6000)) or []
        except OSError:
            continue
        for i in ids:
            index.setdefault(i.lower(), set()).add(key)
    return index


# --- the records -------------------------------------------------------------------------------------

def session_dir(data):
    """<session>, the folder beside <session>.jsonl that holds subagents/, from either record's path."""
    rec = data.get("transcript_path") or ""
    if os.path.basename(rec).startswith("agent-"):  # a worker's own record, in <session>/subagents/[<sub>/]
        d = os.path.dirname(rec)
        while d not in ("", "/") and os.path.basename(d) != "subagents":
            d = os.path.dirname(d)
        return os.path.dirname(d) if os.path.basename(d) == "subagents" else ""
    return rec[:-len(".jsonl")] if rec.endswith(".jsonl") else ""


def own_record(data):
    """The calling agent's own record: the lead's session record, or the worker's."""
    rec, agent = data.get("transcript_path") or "", data.get("agent_id")
    if not agent:
        return rec
    if data.get("agent_transcript_path"):
        return data["agent_transcript_path"]
    if os.path.basename(rec).startswith("agent-"):
        return rec
    base = session_dir(data)
    hits = glob.glob(os.path.join(base, "subagents", "agent-%s.jsonl" % agent)) + \
        glob.glob(os.path.join(base, "subagents", "*", "agent-%s.jsonl" % agent))
    return hits[0] if hits else ""


def session_records(data):
    """The lead's record and every worker's."""
    base = session_dir(data)
    found = [base + ".jsonl"] if base and os.path.isfile(base + ".jsonl") else []
    if base:
        found += glob.glob(os.path.join(base, "subagents", "*.jsonl"))
        found += glob.glob(os.path.join(base, "subagents", "*", "*.jsonl"))
    return found


def entries(path, *needles):
    """Parsed lines of a record that contain any of the needles."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if any(n in line for n in needles):
                    try:
                        yield json.loads(line)
                    except ValueError:
                        continue
    except OSError:
        return


def blocks(entry, kind):
    content = (entry.get("message") or {}).get("content")
    for b in content if isinstance(content, list) else []:
        if isinstance(b, dict) and b.get("type") == kind:
            yield b


def result_text(block):
    c = block.get("content")
    if isinstance(c, list):
        return "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c if isinstance(c, str) else ""


def strip_heredocs(command):
    """A command without its heredoc bodies: a card path written into a file isn't a read of it."""
    out, pending = [], []
    for line in command.split("\n"):
        if pending:
            if line.strip() == pending[0]:
                pending.pop(0)
            continue
        out.append(line)
        pending += [m.group(2) for m in HEREDOC.finditer(line)]
    return "\n".join(out)


def card_keys_in(text, cards):
    keys = set()
    for models_dir, sub, name in CARD_PATH.findall(text):
        if sub.startswith("elevenlabs-route"):
            key = os.path.join("elevenlabs-route", "cards", name)
        elif models_dir:
            key = os.path.join("cards", name)
        else:  # a bare cards/<name>.md, from inside the models or route folder
            key = next((k for k in (os.path.join("cards", name), os.path.join("elevenlabs-route", "cards", name))
                        if k in cards), "")
        if key in cards:
            keys.add(key)
    return keys


def cards_opened(path, cards):
    """Card keys this record opened with Read, Grep or Bash."""
    keys = set()
    for entry in entries(path, "cards/"):
        for b in blocks(entry, "tool_use"):
            field = CARD_TOOLS.get(b.get("name"))
            value = (b.get("input") or {}).get(field) if field else None
            if isinstance(value, str):
                keys |= card_keys_in(strip_heredocs(value) if field == "command" else value, cards)
    return keys


def marker_dir(data):
    session = data.get("session_id")
    if not session:
        return ""
    return os.path.join(SEEN, re.sub(r"[^\w-]", "_", session), re.sub(r"[^\w-]", "_", data.get("agent_id") or "lead"))


def cards_read(data, record, cards, enough=None):
    """The cards this agent was seen to open, remembered per session, agent and card. The record is read
    only when the remembered ones don't already hold a card from each set in `enough` (any card, when None)."""
    mdir = marker_dir(data)
    known = {f.replace("__", "/") for f in os.listdir(mdir) if not f.startswith(".")} if mdir and os.path.isdir(mdir) else set()
    if known and (enough is None or all(known & s for s in enough)):
        return known
    found = cards_opened(record, cards)
    if mdir:
        try:
            os.makedirs(mdir, exist_ok=True)
            for key in found - known:
                open(os.path.join(mdir, key.replace("/", "__")), "w").close()
        except OSError:
            pass
    return known | found


# --- the call's model --------------------------------------------------------------------------------

def field_model(short, inp):
    """(field, value) of the first model field the call fills, or (None, None)."""
    params = inp.get("params") if isinstance(inp.get("params"), dict) else {}
    skip = FIELD_NOT_MODEL.get(short)
    for name, value in (("model", inp.get("model")), ("model_id", inp.get("model_id")), ("slug", inp.get("slug")),
                        ("params.model", params.get("model")), ("mode", inp.get("mode"))):
        if name != skip and isinstance(value, str) and value.strip().lower() not in NO_MODEL:
            return name, value.strip()
    return None, None


def kit_models(short, inp):
    """(model ids, how) for a call that carries a brand kit, else ([], None). `brandKitId: "app"` is a Build app's
    kit, and none when no app links one: then the `mode` runs, so its model needs its card too."""
    model = KIT_MODEL.get(short)
    kit = inp.get("brandKitId")
    extra = inp.get("extraSettings") if isinstance(inp.get("extraSettings"), dict) else {}
    if not model:
        return [], None
    if isinstance(kit, str) and kit.strip():
        other = field_model(short, inp)[1] if kit.strip() == "app" else None
        if other and other.lower() != model:
            return [model, other], 'brandKitId "app" (Magnific One when a kit is linked) and mode'
        return [model], "brandKitId: a brand kit always runs Magnific One"
    if isinstance(extra.get("validationRunId"), str) and extra["validationRunId"].strip():
        return [model], "extraSettings.validationRunId: a brand kit's validation round runs Magnific One"
    return [], None


NODE = re.compile(r'"(?:id|node_id)":\s*"([^"]+)"(?:[^{}]|\{[^{}]*\})*?"model_id":\s*"([^"]+)"')
QUOTE = re.compile(r"quote:[\w-]+")
# Words a line must hold to be parsed; bare, since a tool result's quotes are escaped in the record.
FACT_LINE = (b"model_id", b"quote:", b"estimate_", b"get_cost")


def note_nodes(obj, nodes, when):
    """Every flow node in obj ({"id" or "node_id", "model_id"}), the latest line winning."""
    if isinstance(obj, dict):
        node = obj.get("id") or obj.get("node_id")
        if isinstance(node, str) and isinstance(obj.get("model_id"), str) and when >= nodes.get(node, ["", ""])[0]:
            nodes[node] = [when, obj["model_id"]]
        for v in obj.values():
            note_nodes(v, nodes, when)
    elif isinstance(obj, list):
        for v in obj:
            note_nodes(v, nodes, when)


def learn(entry, facts):
    when = entry.get("timestamp") or ""
    for b in blocks(entry, "tool_use"):
        inp = b.get("input") or {}
        model = field_model(b.get("name", "").split("__")[-1], inp)[1] if isinstance(inp, dict) else None
        if model and b.get("id"):
            facts["uses"][b["id"]] = model
        note_nodes(inp, facts["nodes"], when)
    for b in blocks(entry, "tool_result"):
        text, use = result_text(b), b.get("tool_use_id")
        if use in facts["uses"]:  # a quote's ref belongs to the call that made it, never one that echoes it
            for ref in QUOTE.findall(text):
                facts["quotes"].setdefault(ref, use)
        if '"model_id"' in text:
            try:
                note_nodes(json.loads(text), facts["nodes"], when)
            except ValueError:
                for node, model in NODE.findall(text):
                    if when >= facts["nodes"].get(node, ["", ""])[0]:
                        facts["nodes"][node] = [when, model]


def session_facts(data, records):
    """Flow nodes' models and Higgsfield quotes' models, from every record of the session. With a session id
    they are kept in card-reads/<session>/.facts.json, and each call reads on from where the last one stopped
    (a large session's records run to a gigabyte)."""
    session = data.get("session_id")
    path = os.path.join(SEEN, re.sub(r"[^\w-]", "_", session), ".facts.json") if session else ""
    facts = {"offsets": {}, "nodes": {}, "uses": {}, "quotes": {}}
    try:
        with open(path, encoding="utf-8") as f:
            facts.update(json.load(f))
    except (OSError, ValueError):
        pass
    for rec in records:
        start = facts["offsets"].get(rec, 0)
        try:
            if os.path.getsize(rec) < start:
                start = 0
            with open(rec, "rb") as f:
                f.seek(start)
                for raw in f:
                    if not raw.endswith(b"\n"):
                        break  # a line still being written: read it next time
                    start += len(raw)
                    if any(k in raw for k in FACT_LINE):
                        try:
                            learn(json.loads(raw), facts)
                        except ValueError:
                            continue
        except OSError:
            continue
        facts["offsets"][rec] = start
    if path:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = "%s.%d" % (path, os.getpid())
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(facts, f)
            os.replace(tmp, path)
        except OSError:
            pass
    return facts


def call_models(short, inp, facts):
    """(model ids, how they were read) for one connector call; ([], what was missing) when none can be read.
    facts() gives session_facts, read only when the call needs them."""
    if not isinstance(inp, dict):
        return [], "no input"
    kit, how = kit_models(short, inp)
    if kit:
        return kit, how
    field, value = field_model(short, inp)
    if value:
        return [value], field
    if isinstance(inp.get("requests"), list):  # a batch: every request's model
        out = []
        for r in inp["requests"]:
            got, how = call_models(short, r, facts)
            if not got:
                return [], "a request in the batch: " + how
            out += got
        return out, "requests"
    params = inp.get("params") if isinstance(inp.get("params"), dict) else {}
    ref = params.get("ref") or inp.get("ref")
    if isinstance(ref, str) and ref.startswith("quote:"):
        f = facts()
        model = f["uses"].get(f["quotes"].get(ref))
        return ([model], "quote %s" % ref) if model else ([], "no quote %s in this session's records" % ref)
    if isinstance(inp.get("node_ids"), list) and inp["node_ids"]:
        nodes = [n for n in inp["node_ids"] if isinstance(n, str)]
        known = facts()["nodes"]
        missing = [n for n in nodes if n not in known]
        if missing:
            return [], "flow nodes %s have no model in this session's records" % ", ".join(missing)
        return sorted({known[n][1] for n in nodes}), "flow nodes"
    return [], "no model field"


def vidlab_runs(command):
    """The model id of each `vidlab.py run` in a shell command; None where it isn't written out."""
    out = []
    for m in re.finditer(r"vidlab\.py['\"]?\s+run\b", command):
        lexer = shlex.shlex(command[m.end():], posix=True, punctuation_chars=";&|()")
        lexer.whitespace_split = True
        model, skip = None, False
        try:
            for tok in lexer:
                if skip:
                    skip = False
                elif tok and set(tok) <= set(";&|()"):
                    break
                elif tok.startswith("--"):
                    skip = "=" not in tok and tok != "--no-wait"
                else:
                    model = tok
                    break
        except ValueError:
            pass
        out.append(None if model is None or re.search(r"[$`*?]", model) else model)
    return out


# --- the check ---------------------------------------------------------------------------------------

def log(data, tool, event, **extra):
    if not data.get("transcript_path"):
        return  # no session to speak of (a unit test without one)
    line = {"date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "gate": "money",
            "event": event, "session": data.get("session_id"), "agent": data.get("agent_id") or "lead",
            "agent_type": data.get("agent_type") or "lead", "tool": tool,
            "project": os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd")}
    line.update(extra)
    try:
        os.makedirs(os.path.dirname(EVENTS), exist_ok=True)
        with open(EVENTS, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except OSError:
        pass


def shape(inp):
    """The input's field names, two levels deep, never its values: what the gardener needs to add a reader."""
    out = []
    for k, v in (inp.items() if isinstance(inp, dict) else []):
        out.append(k)
        if isinstance(v, dict):
            out += ["%s.%s" % (k, s) for s in v]
    return sorted(out)


def check_call(data, tool, models, how, inp=None):
    """Law 2 for one paid call. None lets it through; otherwise the message to block it with."""
    record = own_record(data)
    if not record or not os.path.isfile(record):
        if data.get("transcript_path"):
            log(data, tool, "no-record", models=models)
        return None  # it can't tell; the budget still counts the call
    cards, index = card_files(), card_index()
    if models:
        unlisted = [m for m in models if m.lower() not in index]
        if unlisted:
            log(data, tool, "no-card", models=unlisted, field=how)
            return ("BLOCKED, nothing counted: %s runs `%s` (read from %s), and no model card lists that id on its "
                    "`Model ids:` line (Law 2). Write its card first (the models skill), or add the id to the card "
                    "that covers it, then make the call again." % (tool, "`, `".join(unlisted), how))
        need = {m: sorted(index[m.lower()]) for m in models}
        read = cards_read(data, record, cards, [set(keys) for keys in need.values()])
        missing = {m: keys for m, keys in need.items() if not set(keys) & read}
        if missing:
            keys = sorted({k for ks in missing.values() for k in ks})
            log(data, tool, "no-card-read", models=sorted(missing), cards=keys)
            return ("BLOCKED, nothing counted: %s runs `%s` (read from %s), and this agent hasn't opened its card "
                    "(Law 2). A card another agent read doesn't count. Read %s, then make the call again."
                    % (tool, "`, `".join(sorted(missing)), how,
                       " or ".join("~/.claude/skills/models/" + k for k in keys)))
        return None
    read = cards_read(data, record, cards)
    mdir = marker_dir(data)
    first = not (mdir and os.path.exists(os.path.join(mdir, ".logged-" + re.sub(r"[^\w-]", "_", tool))))
    if first or not read:
        log(data, tool, "no-model", why=how, shape=shape(inp), blocked=not read)
        if mdir and read:
            open(os.path.join(mdir, ".logged-" + re.sub(r"[^\w-]", "_", tool)), "w").close()
    if not read:
        return ("BLOCKED, nothing counted: %s is a paid generation call, the gate can't read its model (%s), and "
                "this agent opened no model card in this session (Law 2). Read the card of the model it runs, "
                "~/.claude/skills/models/cards/<model>-<version>.md (the models skill lists them), then make the "
                "call again." % (tool, how))
    return None


def connector_call(data, short):
    inp = data.get("tool_input") or {}
    field = KIT_NEEDS_FIELD.get(short)
    kit = inp.get("brandKitId") if isinstance(inp, dict) else None
    if field and isinstance(kit, str) and kit.strip() and not field_model(short, inp)[1]:
        log(data, short, "no-model", why="brand kit, no %s" % field, shape=shape(inp), blocked=True)
        return ("BLOCKED, nothing counted: %s carries a brand kit but no `%s`, so the service picks the model and the "
                "gate can't tell whose card it needs (Law 2). Pick a model that takes a brand kit, put it in `%s`, "
                "open its card, then make the call again." % (short, field, field))
    cache = []

    def facts():
        if not cache:
            cache.append(session_facts(data, session_records(data)))
        return cache[0]
    models, how = call_models(short, inp, facts)
    return check_call(data, short, models, how, inp)


def vidlab_call(data, command):
    project = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    if os.path.isfile(os.path.join(project, ".claude", "own-setup")):
        return None  # a folder with its own agent setup keeps its own law, as in budget-gate.py
    for model in vidlab_runs(command):
        msg = check_call(data, "vidlab.py run", [model] if model else [],
                         "the VidLab model id" if model else "no model id after `vidlab.py run`",
                         {"command": "vidlab.py run"})
        if msg:
            return msg
    return None

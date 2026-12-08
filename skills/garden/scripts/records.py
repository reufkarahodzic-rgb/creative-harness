"""Read this Mac's session records into one ordered list of events per session: the lead's and every worker's.

The rule-following counter's reader (decision 0028), moved here from the research behind it
(research/rule-following-by-tool-order on the planning repo, 2026-11-27). Only structure leaves this module: tool
names, paths, timestamps, agent types, lengths. The user's typed words stay in memory for `garden.py timeline`,
which prints them on screen, and are never written to a file. Imported by replay.py and garden.py.
"""
import glob
import importlib.util
import json
import os
import re
import sys

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness"))))
PROJECTS = os.path.join(HOME, ".claude", "projects")

# --- what counts as a paid call: the money gate's own rules, read from hooks/budget-gate.py in this same checkout.
# Until 2026-12-01 this was a copy, and it kept calling image_metadata and other free reads "gate-paid" after the
# gate let them pass free. ---
def _gate():
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", "hooks", "budget-gate.py")
    spec = importlib.util.spec_from_file_location("budget_gate", os.path.realpath(path))
    module = importlib.util.module_from_spec(spec)
    saved = list(sys.path)
    try:
        spec.loader.exec_module(module)  # it puts hooks/ first on sys.path to import card_check
    finally:
        sys.path[:] = saved
    return module


GATE = _gate()
ROUTE_OF = {
    "3a570d5e": "Magnific", "claude_ai_Magnific": "Magnific",
    "10a29b0c": "Higgsfield", "claude_ai_Higgsfield": "Higgsfield",
    "8fc60664": "ElevenLabs", "a1acb336": "ElevenLabs", "a1f3ef4d": "ElevenLabs", "claude_ai_ElevenLabs": "ElevenLabs",
}
# Of the calls the gate counts as paid, the ones that make media (and bill for it). The gate also counts building
# an ElevenLabs flow, moving files and running Higgsfield's 3D scene scripts; none of those generates anything.
GENERATING = re.compile(r"^((images|video|audio)_\w+|generate_\w+|reframe|scene_builder_3d_generate_angles"
                        r"|creative_(generate_\w+|run_flow_nodes|design_voice))$")
VIDLAB_RUN = re.compile(r"vidlab\.py\S*\s+run\b")


def route_of(server):
    for k, v in ROUTE_OF.items():
        if server.startswith(k):
            return v
    return None


def classify_mcp(name):
    """'paid', 'gate-paid' (counted by the gate, makes nothing), 'ask', 'free' or None (not a paid connector)."""
    parts = name.split("__")
    if len(parts) < 3 or parts[0] != "mcp":
        return None, None
    server, short = parts[1], parts[-1]
    route = route_of(server)
    generation = route is not None or (not GATE.NEVER_PAID.match(server) and bool(GATE.SERVICE_TOOLS.match(short)))
    if not generation:
        return None, None
    route = route or "other"
    if GATE.free(short):
        return "free", route
    if GATE.SEND_WORDS.search(short):
        return "ask", route
    return ("paid" if GENERATING.match(short) else "gate-paid"), route


# --- model families, to match a paid call to its card ---
FAMILIES = [
    ("seedance", re.compile(r"seedance", re.I)),
    ("kling", re.compile(r"kling", re.I)),
    ("wan", re.compile(r"(^|[^a-z])wan([^a-z]|$)", re.I)),
    ("gpt-image", re.compile(r"gpt[-_ ]?(image|2|1)", re.I)),
    ("nano-banana", re.compile(r"nano[-_ ]?banana|gemini-3-pro-image", re.I)),
    ("seedream", re.compile(r"seedream", re.I)),
    ("elevenlabs-music", re.compile(r"eleven\w*music|music[-_]generation|sound-music", re.I)),
    ("lyria", re.compile(r"lyria", re.I)),
    ("elevenlabs", re.compile(r"eleven_(v\d|multilingual|ttv|turbo|flash)|elevenlabs-v\d|elevenlabs-voice", re.I)),
    ("vidlab", re.compile(r"vidlab", re.I)),
]


def family(text):
    for fam, rx in FAMILIES:
        if text and rx.search(text):
            return fam
    return None


def model_of(inp):
    if not isinstance(inp, dict):
        return ""
    for k in ("model", "model_id", "modelId", "slug", "mode", "engine"):
        if inp.get(k):
            return str(inp[k])
    p = inp.get("params")
    if isinstance(p, dict) and p.get("model"):
        return str(p["model"])
    return ""


def card_ids():
    """Each model id a card lists on its `Model ids:` line, lower-cased, with the cards that list it: the same
    lookup the money gate makes (decision 0011). A card is keyed as the counter's card reads are, e.g.
    "cards/kling-4.0" or "elevenlabs-route/cards/seedance"."""
    index = {}
    base = os.path.join(REPO, "skills", "models")
    for path in glob.glob(os.path.join(base, "cards", "*.md")) + glob.glob(
            os.path.join(base, "elevenlabs-route", "cards", "*.md")):
        try:
            with open(path, encoding="utf-8") as f:
                m = re.search(r"^Model ids:(.*)$", f.read(), re.M)
        except OSError:
            continue
        key = os.path.relpath(path, base)[:-len(".md")]
        for mid in re.findall(r"`([^`]+)`", m.group(1) if m else ""):
            index.setdefault(mid.strip().lower(), set()).add(key)
    return index


# --- card reads ---
CARD_FILE = re.compile(r"(?:models|model-cards)/((?:elevenlabs-route/)?cards/[\w.+-]+)\.md")
MODELS_SKILL_FILE = re.compile(r"skills/(?:models|model-cards)/SKILL\.md")
GATE_CARD_READ = re.compile(r'models/cards/[\w.+-]+\.md|"skill": ?"models"|skills/models/SKILL\.md')
CARD_HINT = re.compile(r'"(?:model|model_id|slug|mode)"\s*:\s*"[^"]+"')
READ_VERB = re.compile(r"(^|[;&|(\s])(cat|sed|head|tail|less|more|awk|grep|rg|bat|nl|python3?)\s")

# --- the grill ---
GRILL_SKILLS = {"grill-me", "grilling", "mp-grill-me"}
Q_ROUND = re.compile(r"(?m)^\s*[*_#>\s]*Q\d{1,2}[.):]")
NUMBERED = re.compile(r"(?m)^\s*[*_]*\d{1,2}[.)]\s+\S")

# --- making, outputs and QC ---
OUT_PATH = re.compile(r"(?:^|[\s\"'=(/])((?:[^\s\"']*/)?jobs/([A-Za-z0-9][\w.\-]*)/out/(?!_)[^\s\"']*?"
                      r"\.(?:png|jpe?g|webp|mp4|mov|m4v|webm|md|txt|csv|srt|vtt|gif|pdf|html))\b", re.I)
JOB_SLUG = re.compile(r"jobs/([A-Za-z0-9][\w.\-]*)/")
# an out/ path built from a variable, written by a copy, a redirect, an --out/-o flag, or a render or ffmpeg call
OUT_VAR = re.compile(r"(?:\b(?:cp|mv|ditto|rsync)\s[^;&|\n]*|(?:>>?|--out\w*[= ]|\s-o\s)\s*[\"']?"
                     r"|\b(?:ffmpeg|render|hyperframes|remotion)\b[^;&|\n]*)(\$\{?\w+\}?|jobs/[\w.-]+)/out/(?!_)")
# a job's own check script (qc.js, copy_check.py…): Law 8's "the project's checks", but not the report the QC gate reads
QC_LOOSE = re.compile(r"[\w./~-]*(qc|check)[\w.-]*\.(py|sh|mjs|js)\b(?<!qc\.py)")
# a qc.py run (the report the QC gate reads), a render_check.py run (it runs qc.py), or in the walled folder one of
# its checks/*.py; reading the script (cat, sed, grep) is not a run
QC_RUN = re.compile(r"python3?(?:\s+-\S+)*\s+[\"']?[^\s\"']*(?:(?<![\w-])(?:qc|render_check)|checks/\w+)\.py\b|(?:^|[;&|]\s*)\S*/(?:qc|render_check)\.py\s")
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\b|python3?\s+-c\s+(\"[^\"]*\"|'[^']*')", re.S)
READ_ONLY_BASH = re.compile(r"^\s*(ls|cat|open|ffprobe|file|stat|mdls|du|head|tail|wc|echo|grep|rg|find|which|pwd|"
                            r"cd [^&;]+&&\s*(ls|cat|ffprobe|open|du|find))\b")
WRITE_BASH = re.compile(r"\b(ffmpeg|render|magick|convert|sips|cp|mv|rsync|ditto|npx|node|python3?|bash|sh|zip)\b"
                        r"|>\s*\S|--out\b|--output\b|\s-o\s")
# Making, for the grill rule: rendering, or encoding media somewhere other than a place for looking at it, or
# copying into a job's out/. Unpacking, listing, probing, contact sheets and copying inputs around are not making.
MAKING_BASH = re.compile(r"hyperframes\s+render|remotion\s+render|npx\s+remotion"
                         r"|(python3?|node|bash|sh)\s+\S*render\w*\.(py|mjs|js|sh)\b|(^|\s)\./render\w*\.sh"
                         r"|vidlab\.py\S*\s+run|>\s*\S+\.(png|jpe?g|mp4|html)\b"
                         r"|\b(cp|mv|ditto|rsync|magick|sips)\s[^;&|\n]*/out/")
FFMPEG_CALL = re.compile(r"(^|[;&|(\n]\s*|\$\(|\bdo\s+|\bthen\s+)(\S*/)?ffmpeg\s")
MEDIA_TOKEN = re.compile(r"[\"']?([^\s\"']+\.(?:mp4|mov|m4v|webm|png|jpe?g|gif|wav|mp3|m4a|aac))[\"']?")
LOOKING = re.compile(r"scratchpad|/tmp/|\$TMPDIR|\$S/|\$SCR|tool-results|/(grids?|frames?|sheets?|qc|contact\w*|preview\w*"
                     r"|_\w+|check\w*)/")
# a command that only touches the session's scratch space or a tool's saved result makes nothing for the job
SCRATCH_ONLY = re.compile(r"scratchpad|/tmp/|\$TMPDIR|tool-results")
IN_JOB = re.compile(r"jobs/|/out/")


def making_bash(cmd):
    """Does this shell command make something for the job (not only look at it)?"""
    if READ_ONLY_BASH.match(cmd):
        return False
    if MAKING_BASH.search(cmd) and not (SCRATCH_ONLY.search(cmd) and not IN_JOB.search(cmd)):
        return True
    if SCRATCH_ONLY.search(cmd) and "/out/" not in cmd:
        return False  # frames and clips pulled into the scratch space to look at
    for seg in re.split(r"&&|;|\|\||\n", cmd):
        if not FFMPEG_CALL.search(seg) or "-f null" in seg:
            continue
        media = MEDIA_TOKEN.findall(seg)
        if len(media) >= 2 and not LOOKING.search(media[-1]):
            return True  # the last media path in an ffmpeg call is its output
    return False
DESIGN_SERVER = re.compile(r"figma|Figma|9dc49365|paper|Paper|canva|Canva")
DESIGN_WRITE = re.compile(r"^(use_figma|write_html|create_(?!session)\w+|duplicate_nodes|update_styles|set_text_content"
                          r"|delete_nodes|move_nodes|upload_assets|send_code_to_figma"
                          r"|generate_(image|diagram|vector_illustration)"
                          r"|paper_(apply_markdown|create_document|edit_\w+|insert\w*))$")
# use_figma runs a script that may only read the file; these are the calls that change it
FIGMA_WRITES = re.compile(r"\.(characters|fills|strokes|fontName|fontSize|x|y|name|visible|opacity)\s*=[^=]|create[A-Z]\w*\("
                          r"|\.clone\(|appendChild|insertChild|\.remove\(\)|\.resize\(|setProperties")
# notes and bookkeeping are not the piece: the job's log, grill and facts, budgets, quotes, memory, and any
# notes file outside out/
NOT_MAKING_PATH = re.compile(r"^(/private/|/tmp/|/var/)|/\.claude/|/memory/|budget\.json$|spend\.jsonl$"
                             r"|\.(md|txt|json|jsonl|ya?ml|csv)$")
NON_MAKER_WORKERS = {"researcher", "blind-reader", "reviewer-rules", "reviewer-brief", "Explore", "Plan", "gardener",
                     "claude-code-guide", "statusline-setup", "web-fetch", "helper"}
# workers that make options or the piece: starting one is the start of making. The grill check's own list
# (decision 0013), plus the walled folder's `maker`; helper only finds and fetches since decision 0018.
MAKER_WORKERS = {"concept-maker", "shot-maker", "editor", "designer", "maker"}

# --- the user's words: only to tell a typed message from a tool result or a system note ---
SYSTEM_TAG = re.compile(r"<(system-reminder|command-[a-z]+|local-command-[a-z]+|task-notification|pasted_content)\b"
                        r"[^>]*>.*?</\1>", re.S)
SYNTHETIC = re.compile(r"^(This session is being continued|<artifact-content|Background \(from the session|Caveat:"
                       r"|\[Request interrupted|Stop hook feedback|Task \(from the session)")
CONTINUED = re.compile(r"^(This session is being continued|Background \(from the session|Task \(from the session)")
SLASH = re.compile(r"<command-name>/?([\w:.-]+)</command-name>")
BLOCKED = re.compile(r"hook error|BLOCKED|doesn'?t want to proceed|was rejected|user rejected|permission (was )?denied"
                     r"|requires approval|not allowed", re.I)


def typed_text(entry):
    if entry.get("isMeta") or entry.get("promptSource") == "system" or entry.get("isCompactSummary"):
        return None
    c = (entry.get("message") or {}).get("content")
    if isinstance(c, str):
        text = c
    elif isinstance(c, list) and c and all(isinstance(x, dict) for x in c) \
            and not any(x.get("type") == "tool_result" for x in c):
        text = "\n".join(x.get("text", "") for x in c if x.get("type") == "text")
        if any(x.get("type") in ("image", "document") for x in c):
            text = (text + "\n[attachment]").strip()  # a message with a screenshot or file is still typed
    else:
        return None
    pasted = "<pasted_content" in text
    text = re.sub(r"<pasted_content\b[^>]*>.*", "", SYSTEM_TAG.sub("", text), flags=re.S).strip()
    if SYNTHETIC.match(text):
        return None
    if pasted:
        text = (text + "\n[pasted]").strip()
    return text or None


def raw_user_text(entry):
    c = (entry.get("message") or {}).get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return ""


def result_text(item):
    c = item.get("content")
    if isinstance(c, list):
        return "\n".join(str(x.get("text", "")) for x in c if isinstance(x, dict))
    return str(c or "")


def tool_events(name, inp, ts, agent, atype, cwd, tid):
    """The events one tool call stands for. A call can be several (a Bash line that renders into out/ is a make
    and an out-write)."""
    ev = []
    s = json.dumps(inp, ensure_ascii=False)
    base = dict(ts=ts, agent=agent, atype=atype, tool=name, id=tid)
    short = name.split("__")[-1]
    # card reads
    if name == "Read":
        fp = str(inp.get("file_path", ""))
        m = CARD_FILE.search(fp)
        if m:
            ev.append(dict(base, kind="card", card=m.group(1)))
        elif MODELS_SKILL_FILE.search(fp):
            ev.append(dict(base, kind="card", card="(models skill)"))
    elif name == "Skill" and str(inp.get("skill", "")).split(":")[-1] in ("models", "model-cards"):
        ev.append(dict(base, kind="card", card="(models skill)"))
    elif name == "Bash":
        cmd = HEREDOC.sub("", str(inp.get("command", "")))  # a card named inside a heredoc is written, not read
        if READ_VERB.search(cmd):
            for card in dict.fromkeys(CARD_FILE.findall(cmd)):  # `cat a.md b.md` opens both
                ev.append(dict(base, kind="card", card=card))
    elif name == "Grep" and CARD_FILE.search(str(inp.get("path", "")) + str(inp.get("glob", ""))):
        m = CARD_FILE.search(str(inp.get("path", "")))
        ev.append(dict(base, kind="card", card=m.group(1) if m else "(grep of cards)"))
    if not any(e["kind"] == "card" for e in ev) and (CARD_FILE.search(s) or MODELS_SKILL_FILE.search(s)):
        ev.append(dict(base, kind="card_mention"))
    if GATE_CARD_READ.search(json.dumps({"type": "tool_use", "name": name, "input": inp}, separators=(",", ":"))):
        ev.append(dict(base, kind="gate_card"))
    # paid calls, and the free calls that name the model a later paid call uses (a quote, a flow node)
    cls, route = classify_mcp(name)
    if cls and (short.startswith(("estimate_", "simulate_")) or short.startswith(("creative_add_flow_node",
                                                                                    "creative_update_"))):
        hint = model_of(inp) or (CARD_HINT.search(s).group(0) if CARD_HINT.search(s) else "")
        if hint:
            ev.append(dict(base, kind="model_hint", model=hint, family=family(hint)))
    if cls in ("paid", "gate-paid"):
        model = model_of(inp)
        ev.append(dict(base, kind=cls, route=route, short=short, model=model, family=family(model)))
    if name == "Bash" and VIDLAB_RUN.search(str(inp.get("command", ""))):
        ev.append(dict(base, kind="paid", route="VidLab", short="vidlab run", model="vidlab", family="vidlab"))
    # the grill
    if name == "Skill" and str(inp.get("skill", "")).split(":")[-1] in GRILL_SKILLS:
        ev.append(dict(base, kind="grill", how="skill"))
    elif name == "Skill":
        ev.append(dict(base, kind="skill", skill=str(inp.get("skill", ""))))
    if name == "AskUserQuestion":
        ev.append(dict(base, kind="grill", how="ask-tool"))
    # workers
    if name in ("Agent", "Task"):
        prompt = str(inp.get("prompt", ""))
        sub = str(inp.get("subagent_type", ""))
        ev.append(dict(base, kind="spawn", sub=sub, brief_names_card=bool(CARD_FILE.search(prompt)),
                       brief_len=len(prompt)))
        if sub in MAKER_WORKERS:
            ev.append(dict(base, kind="make", how="spawn " + sub))
    # making and outputs
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        fp = str(inp.get("file_path") or inp.get("notebook_path") or "")
        if not NOT_MAKING_PATH.search(fp) or OUT_PATH.search(" " + fp):
            ev.append(dict(base, kind="make", how="write", path=fp))
        m = OUT_PATH.search(" " + fp)
        if m:
            ev.append(dict(base, kind="out", path=m.group(1), slug=m.group(2), how="write"))
    elif name == "Bash":
        cmd = str(inp.get("command", ""))
        bg = bool(inp.get("run_in_background"))
        if QC_RUN.search(HEREDOC.sub("", cmd)):  # a script's text that mentions qc.py is not a run of it
            ev.append(dict(base, kind="qc", args=cmd[:400], bg=bg))
        else:
            ql = QC_LOOSE.search(cmd)
            if ql and not READ_ONLY_BASH.match(cmd) and not re.search(r"qc-gate|test_", ql.group(0)):
                ev.append(dict(base, kind="qc_loose", args=cmd[:200]))
            if making_bash(cmd):
                sl = JOB_SLUG.findall(cmd)
                ev.append(dict(base, kind="make", how="bash", slug=sl[-1] if sl else None, cmd=cmd[:200]))
            if not READ_ONLY_BASH.match(cmd) and WRITE_BASH.search(cmd):
                outs = OUT_PATH.findall(" " + cmd)
                sl = JOB_SLUG.findall(cmd)
                if outs:
                    ev.append(dict(base, kind="out", path=outs[-1][0], slug=outs[-1][1], how="bash", bg=bg))
                elif OUT_VAR.search(HEREDOC.sub("", cmd)) and sl:
                    # the path is built from a variable ($J/out/…); the job comes from the same command
                    ev.append(dict(base, kind="out", path="jobs/%s/out/(from a variable)" % sl[-1], slug=sl[-1],
                                   how="bash-var", bg=bg))
                else:
                    ev.append(dict(base, kind="bashw"))  # its result may still name an output it wrote
    elif name.startswith("mcp__") and cls == "paid":
        ev.append(dict(base, kind="make", how="paid"))
    elif name.startswith("mcp__") and DESIGN_WRITE.match(short) and cls is None and DESIGN_SERVER.search(name) and (
            short != "use_figma" or FIGMA_WRITES.search(str(inp.get("code", "")))):
        ev.append(dict(base, kind="make", how="design-tool"))
    for slug in set(JOB_SLUG.findall(s)):
        ev.append(dict(base, kind="slug", slug=slug))
    return ev


def read_record(path, agent, atype):
    """Events of one record file. For the lead: typed messages, slash commands, grill rounds in text,
    continuation markers and QC-gate blocks too."""
    events, results, meta = [], {}, dict(first_ts=None, cwd=None, entry=None, version=None)
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"type":"user"' not in line and '"type":"assistant"' not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ts = e.get("timestamp") or ""
            meta["first_ts"] = meta["first_ts"] or ts
            meta["cwd"] = meta["cwd"] or e.get("cwd")
            meta["entry"] = meta["entry"] or e.get("entrypoint")
            c = (e.get("message") or {}).get("content")
            if e.get("type") == "user":
                if isinstance(c, list):
                    for it in c:
                        if isinstance(it, dict) and it.get("type") == "tool_result":
                            txt = result_text(it)
                            results[it.get("tool_use_id")] = dict(
                                error=bool(it.get("is_error")),
                                blocked=bool(it.get("is_error")) and bool(BLOCKED.search(txt[:600])),
                                out_paths=[m[0] for m in OUT_PATH.findall(" " + txt[:20000])][:50])
                if agent != "lead":
                    continue
                raw = raw_user_text(e)
                if e.get("isCompactSummary") or CONTINUED.match(SYSTEM_TAG.sub("", raw).strip()):
                    # before the first typed message: the session started from another one, whose record holds
                    # the earlier work; later: a compaction inside this record
                    at_start = not any(x["kind"] == "typed" for x in events)
                    events.append(dict(ts=ts, agent=agent, atype=atype, kind="continued" if at_start else "compacted"))
                if raw.startswith("Stop hook feedback") and "QC gate" in raw:
                    events.append(dict(ts=ts, agent=agent, atype=atype, kind="qc_gate_block"))
                for m in SLASH.finditer(raw):
                    cmd = m.group(1).split(":")[-1]
                    events.append(dict(ts=ts, agent=agent, atype=atype, kind="slash", skill=cmd))
                    if cmd in GRILL_SKILLS:
                        events.append(dict(ts=ts, agent=agent, atype=atype, kind="grill", how="slash"))
                t = typed_text(e)
                if t:
                    events.append(dict(ts=ts, agent=agent, atype=atype, kind="typed", n=len(t), text=t))
                continue
            if not isinstance(c, list):
                continue
            for it in c:
                if not isinstance(it, dict):
                    continue
                if it.get("type") == "tool_use":
                    events += tool_events(it.get("name", ""), it.get("input") or {}, ts, agent, atype,
                                          meta["cwd"], it.get("id"))
                elif it.get("type") == "text" and agent == "lead":
                    txt = it.get("text", "")
                    if Q_ROUND.search(txt) or (len(NUMBERED.findall(txt)) >= 2 and "?" in txt):
                        events.append(dict(ts=ts, agent=agent, atype=atype, kind="grill", how="text",
                                           nq=len(Q_ROUND.findall(txt)) or len(NUMBERED.findall(txt)),
                                           qmarks=txt.count("?"), rec=bool(re.search(r"[Rr]ecommend|→", txt))))
    for ev in events:
        r = results.get(ev.get("id"))
        if r:
            ev["blocked"] = r["blocked"]
            ev["error"] = r["error"]
            if ev["kind"] == "grill" and ev.get("how") == "ask-tool":
                ev["answered"] = not r["error"]  # the user answers the question tool in its own result
            if ev["kind"] in ("make", "bashw") and ev.get("tool") == "Bash" and r["out_paths"]:
                ev["result_out"] = r["out_paths"][-1]
    # a script that wrote into out/ without naming it in the command shows the path in its result
    extra = []
    for ev in events:
        if ev["kind"] in ("make", "bashw") and ev.get("result_out") and not any(
                x["kind"] == "out" and x.get("id") == ev.get("id") for x in events):
            m = OUT_PATH.search(" " + ev["result_out"])
            extra.append(dict(ev, kind="out", path=ev["result_out"], slug=m.group(2) if m else None,
                              how="bash-result"))
    return [e for e in events if e["kind"] != "bashw"] + extra, meta


def first_timestamp(path):
    """The first timestamp in a record, read from its first lines only (ISO, UTC), or ""."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f):
            m = re.search(r'"timestamp":\s*"([^"]+)"', line)
            if m:
                return m.group(1)
            if n > 200:
                break
    return ""


def sessions(since_ts, since_iso):
    """Every main session record that started at or after since_iso (UTC); its workers come in load()."""
    for path in sorted(glob.glob(os.path.join(PROJECTS, "*", "*.jsonl"))):
        try:
            if os.path.getmtime(path) < since_ts or first_timestamp(path) < since_iso:
                continue
        except OSError:
            continue
        yield path


def load(path):
    events, meta = read_record(path, "lead", "lead")
    if not meta["first_ts"]:
        return None
    workers = []
    sub = path[:-len(".jsonl")] + "/subagents"
    for wp in sorted(glob.glob(os.path.join(sub, "**", "agent-*.jsonl"), recursive=True)):
        aid = os.path.basename(wp)[:-len(".jsonl")]
        atype = "?"
        try:
            with open(wp[:-len(".jsonl")] + ".meta.json", encoding="utf-8") as f:
                atype = json.load(f).get("agentType") or "?"
        except (OSError, ValueError):
            pass
        wev, wmeta = read_record(wp, aid, atype)
        events += wev
        workers.append(dict(id=aid, atype=atype, first_ts=wmeta["first_ts"]))
    events.sort(key=lambda e: e["ts"])
    # a paid call that names no model (a Higgsfield quote reference, an ElevenLabs flow run) takes the model of
    # the same agent's latest quote or flow node before it
    hint = {}
    for e in events:
        if e["kind"] == "model_hint":
            hint[e["agent"]] = e
        elif e["kind"] in ("paid", "gate-paid") and not e.get("model") and e["agent"] in hint and (
                e["route"] == "Higgsfield" or e["short"] == "creative_run_flow_nodes"):
            e["family"] = hint[e["agent"]]["family"]
            e["model_id"] = hint[e["agent"]]["model"]
            e["model"] = e["model"] or ("via quote/flow: " + hint[e["agent"]]["model"][:40])
    return dict(path=path, session=os.path.basename(path)[:-len(".jsonl")],
                project=os.path.basename(os.path.dirname(path)), cwd=meta["cwd"] or "", entry=meta["entry"] or "",
                start=meta["first_ts"], events=events, workers=workers)

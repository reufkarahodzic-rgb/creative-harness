#!/usr/bin/env python3
"""PreToolUse gate for paid and outbound calls, run on every MCP tool call.

On our generation connectors:
- free tools (quotes, catalogs, reads, uploads, downloads) pass; a read is known by its verb
  anywhere in the name (free());
- tools that reach other people or the account (publish, share, delete, deploy, TikTok,
  comments, likes, invites, access, contests, preferences, secrets) always ask the user,
  budget or not;
- every other tool, including ones this list has never seen, needs an approved job
  budget with calls left in the project's jobs/*/budget.json (project_dir()). An allowed call
  is counted under a lock and logged in that job's spend.jsonl. Before that, the agent making the call
  must have opened the card of the model it runs (Law 2, card_check.py), or it is blocked uncounted.
A connector whose tool carries one of these services' own tool names (SERVICE_TOOLS)
counts as that service whatever its ID, since an ID changes when a connector is added
again. On any other connector, a tool whose name says paid generation is gated the
same way, so a reconnected or new connector can't slip through. A blocked call exits 2
with the next step for Claude.

The desktop app names connector tools by ID (mcp__3a570d5e-…__), the CLI by name
(mcp__claude_ai_Magnific__); both are listed. For tests, a project may name extra
tools to treat as paid or ask-first in .budget-gate-test.json; it can only make
the gate stricter.
"""
import fcntl
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import card_check  # noqa: E402

GENERATION_SERVERS = {
    "ph-id-12", "claude_ai_Magnific",
    "ph-id-07", "claude_ai_Higgsfield",
    "ph-id-27", "ph-id-28", "claude_ai_ElevenLabs",
}
# Tool names only these three services use, so a service back under a new ID is still known (2026-11-27: under an
# unknown ID, ElevenLabs' creative_run_flow_nodes and creative_edit_image passed with no budget and no card check).
# Generic names other connectors share (generate_image on Figma's server) stay out; PAID_WORDS covers those.
SERVICE_TOOLS = re.compile(
    r"^(creative_\w+|agents_\w+"  # ElevenLabs
    r"|magnific_start|(creations|images|video|audio|models3d|flows|spaces"  # Magnific
    r"|scene3d|designs|design_auto|brand_kit)_\w+"
    r"|(ads_studio|ai_influencer|editing_room|scene_builder_3d|gpu|elements)_\w+|build_ai_influencer"  # Higgsfield
    r"|soul_train_wizard|execute_preset|animation_actions|separate_stems|create_voice\w*)$"
)
# Connectors that never bill for generation: their tools always pass.
NEVER_PAID = re.compile(
    r"^(ccd_\w+|visualize|Claude_\w+|terminal|scheduled-tasks|mcp-registry|claude-in-chrome"
    r"|plugin_figma_\w+|Figma|paper|Paper)$"
)
PAID_WORDS = re.compile(
    r"(^|_)(generate|upscale|retouch|relight|reimagine|restyle|variations|expand|outpaint|inpaint|tts|speak"
    r"|dub|dubbing|clone|voice_change|music|sfx|soundfx|lipsync|lip_sync|motion_control|animate|reframe"
    r"|remove_background|extend|modify|vfx|hdr|color_grade|text_to_\w+|image_to_\w+)(_|$)"
)
SEND_WORDS = re.compile(
    r"(^|[_-])(publish|unpublish|publication|deploy|delete|trash|purge|share|unshare|send|deliver|post|cancel"
    r"|comment|comments|react|like|invite|access|contest|preferences|secrets|schedule)([_-]|$)|^tiktok_"
)
# Ad and email platforms (Law 3: uploading to an ad account, sending, scheduling): every call that isn't a read
# asks the user, budget or not. Their connectors carry "ask_writes" in settings/connectors.json (ids differ per
# account); a local server is named there by "server".
READS = re.compile(r"(^|[_-])(get|list|search|show|fetch|read|metadata|status)([_-]|$)")
TABLE = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "settings", "connectors.json")
# Magnific's images_generate binds references by @img1, @img2… in send order; "image 1" in words did not bind
# (models SKILL.md, tested 2026-11-17). 2026-11-30, painted-03-image-model: 6 calls went out naming one "Image 1".
REF_IN_WORDS = re.compile(r"\bimage\s*#?\s*[1-9]\b", re.I)


def reference_in_words(data, short):
    """A Magnific images_generate call with image or style references whose prompt names one in words."""
    if short != "images_generate":
        return None
    inp = data.get("tool_input") or {}
    if not isinstance(inp, dict):
        return None
    refs = [r for r in inp.get("references") or [] if isinstance(r, dict) and r.get("type") in ("image", "style")]
    prompt = inp.get("prompt")
    hit = REF_IN_WORDS.search(prompt) if refs and isinstance(prompt, str) else None
    if not hit:
        return None
    return ("BLOCKED, nothing counted: the prompt names a reference in words (\"%s\"). On Magnific write @img1, "
            "@img2… in send order (models SKILL.md). Rewrite those words as tags, quote again, then make the call."
            % hit.group(0))


def ask_write_servers():
    try:
        with open(TABLE, encoding="utf-8") as f:
            t = json.load(f)
    except (OSError, ValueError):
        return {"google-ads", "claude_ai_Klaviyo"}
    out = set()
    for c in t.get("connectors", {}).values():
        if c.get("ask_writes"):
            out |= {c.get("id"), c.get("cli")} | set(c.get("accounts", {}).values())
    for loc in t.get("local", {}).values():
        if loc.get("ask_writes"):
            out.add(loc.get("server"))
    return out - {None}
FREE = re.compile(
    r"^(simulate_\w+|estimate_(image|video|audio)_cost|\w+_list|list_\w+|\w+_show|show_\w+|\w+_get|get_\w+"
    r"|\w+_models_(list|show|settings)|models_explore|\w+_status|\w+_state|\w+_wait|job_display"
    r"|balance|transactions|account_\w+|magnific_start|guides_\w+|naming_conventions|notifications|feed_view_options"
    r"|comments_mentionables|plugin_(catalog|status)|stock_(search|get|show)|search_folders|resolve_\w+"
    r"|video_metadata|video_view_frames|video_analyze|\w*download\w*|media_(upload|confirm|import_url|upload_widget)"
    r"|creations_(read|search|lineage|tags|register_download|request_upload|finalize_upload|upload_\w+)"
    r"|creative_(list_\w+|get_\w+|upload_flow_reference|attach_reference_file|show_flow_results)"
    r"|apps_(search|describe)|tiktok_(accounts|music_trending))$"
)
# A read is known by its verb anywhere in the name, not only at its start or end (2026-12-01). FREE's read words sit
# at the ends, so reads named <area>_<verb>_<thing> (ads_studio_get_brand, brand_kit_list_rules,
# scene_builder_3d_get_project, search_sound_effects), and image_metadata, fell to the paid path: each was held to a
# card, and 28 image_metadata calls on this Mac took a call from a job's budget (#37's replay; "Free and instant", its
# tool schema). The first verb in the name decides; a paid or send word anywhere keeps the tool gated. video_analyze,
# above, by its schema: "Read-only — nothing is created, queued or charged."
READ_VERBS = {"get", "list", "show", "search", "metadata", "status", "wait", "quote", "cost", "explore", "logs", "read"}
MAKE_VERBS = {"create", "run", "exec", "execute", "start", "render", "add", "update", "patch", "set", "save", "edit",
              "apply", "import", "rent", "invoke", "call", "prepare", "record", "register", "assign", "unassign",
              "rename", "duplicate", "organize", "connect", "attach", "detach", "remove", "stop", "retry", "submit",
              "compute", "calculate", "query", "erase", "append", "resolve", "request", "review", "redeem", "write",
              "train", "capture", "convert", "process", "scrape", "validate", "analyze", "merge", "rebase", "export"}


def free(short):
    """A tool that only reads: listed in FREE, or a read verb comes before any making verb and no paid or send word
    is in the name."""
    if FREE.match(short):
        return True
    if PAID_WORDS.search(short) or SEND_WORDS.search(short):
        return False
    for word in short.split("_"):
        if word in READ_VERBS:
            return True
        if word in MAKE_VERBS:
            return False
    return False


def project_dir(data):
    """The folder whose jobs/ holds the budgets: $CLAUDE_PROJECT_DIR when it has jobs/, else the call's folder or
    the nearest folder above it with jobs/, else $CLAUDE_PROJECT_DIR or the call's folder as before.
    2026-12-02 (brand-a-example-parking): a desktop session started in an empty scratch folder keeps
    $CLAUDE_PROJECT_DIR there after it moves to the project, so the gate found no budget and blocked two
    approved voice calls; a call made from a job's subfolder had the same problem."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    cwd = os.path.abspath(data.get("cwd") or os.getcwd())
    if env and os.path.isdir(os.path.join(env, "jobs")):
        return env
    d = cwd
    while True:
        if os.path.isdir(os.path.join(d, "jobs")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return env or cwd
        d = parent


def test_overrides(project):
    names = {"paid": set(filter(None, os.environ.get("BUDGET_GATE_TREAT_AS_PAID", "").split(","))), "ask": set()}
    try:
        with open(os.path.join(project, ".budget-gate-test.json"), encoding="utf-8") as f:
            extra = json.load(f)
        names["paid"] |= set(extra.get("paid", []))
        names["ask"] |= set(extra.get("ask", []))
    except (OSError, ValueError):
        pass
    return names


def budgets_with_calls_left(project, session=None):
    """Approved budgets with calls left, newest first: this session's own budgets, then budgets no session
    owns yet. A budget another session owns is never charged (2026-11-19: the December job's workers in one
    session used up the example-ugc budget approved in another). Without a session id, every budget counts."""
    own, unowned = [], []
    for path in glob.glob(os.path.join(project, "jobs", "*", "budget.json")):
        try:
            with open(path, encoding="utf-8") as f:
                b = json.load(f)
        except (OSError, ValueError):
            continue
        if b.get("status") != "approved" or int(b.get("calls_used", 0)) >= int(b.get("calls_approved", 0)):
            continue
        owner = b.get("session")
        if not session or owner == session:
            own.append((b.get("approved_at", ""), path))
        elif not owner:
            unowned.append((b.get("approved_at", ""), path))
    return [path for _, path in sorted(own, reverse=True) + sorted(unowned, reverse=True)]


def take_one_call(path, data):
    """Count one call against this budget, and give an unowned budget to the calling session.
    Returns False if it filled up or another session took it meanwhile."""
    job_dir = os.path.dirname(path)
    with open(os.path.join(job_dir, ".budget.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with open(path, encoding="utf-8") as f:
            b = json.load(f)
        if b.get("status") != "approved" or int(b.get("calls_used", 0)) >= int(b.get("calls_approved", 0)):
            return False
        session = data.get("session_id")
        if session and b.get("session") and b["session"] != session:
            return False
        if session and not b.get("session"):
            b["session"] = session
        b["calls_used"] = int(b.get("calls_used", 0)) + 1
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(b, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "tool": data.get("tool_name"),
            "agent_type": data.get("agent_type", "lead"),
            "agent_id": data.get("agent_id"),
            "session": data.get("session_id"),
            "call": "%d of %d" % (b["calls_used"], int(b["calls_approved"])),
            "input": json.dumps(data.get("tool_input", {}), ensure_ascii=False)[:300],
        }
        with open(os.path.join(job_dir, "spend.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return True


def ask_user(short):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": "%s reaches other people or your account (publishes, shares, sends, deletes "
                                    "or similar). Approve only if you asked for this." % short,
    }}))
    sys.exit(0)


def main():
    data = json.load(sys.stdin)
    parts = data.get("tool_name", "").split("__")
    if len(parts) < 3 or parts[0] != "mcp":
        sys.exit(0)
    server, short = parts[1], parts[-1]
    here = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    if os.path.isfile(os.path.join(here, ".claude", "own-setup")):
        sys.exit(0)  # a folder with its own agent setup runs its own gate; counting here too would count twice
    project = project_dir(data)
    override = test_overrides(project)
    generation = server in GENERATION_SERVERS or (not NEVER_PAID.match(server) and bool(SERVICE_TOOLS.match(short)))

    if short in override["ask"]:
        ask_user(short)
    if not NEVER_PAID.match(server) and not generation:
        if server in ask_write_servers() and not READS.search(short):
            ask_user(short)
        if SEND_WORDS.search(short) and not READS.search(short):
            ask_user(short)
    if short not in override["paid"]:
        if generation:
            if free(short):
                sys.exit(0)
            if SEND_WORDS.search(short):
                ask_user(short)
        elif NEVER_PAID.match(server) or free(short) or not PAID_WORDS.search(short):
            sys.exit(0)

    if generation:
        blocked = reference_in_words(data, short) or card_check.connector_call(data, short)
        if blocked:
            sys.stderr.write(blocked + "\n")
            sys.exit(2)

    for path in budgets_with_calls_left(project, data.get("session_id")):
        if take_one_call(path, data):
            sys.exit(0)

    sys.stderr.write(card_check.no_budget("%s is a paid generation call" % short, "try again")
                     + " Looked for budgets in %s.\n" % os.path.join(project, "jobs"))
    sys.exit(2)


if __name__ == "__main__":
    main()

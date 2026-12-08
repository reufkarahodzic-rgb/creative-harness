"""Unit tests for budget-gate.py and budget.py against a throwaway project folder.

Run: python3 ~/creative-harness/tests/test_budget_gate.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HOOKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks")
GATE = os.path.join(HOOKS, "budget-gate.py")
BUDGET = os.path.join(HOOKS, "budget.py")
MAG = "mcp__ph-id-12__"
HIG = "mcp__ph-id-07__"
ELV = "mcp__ph-id-27__"

project = tempfile.mkdtemp(prefix="gate-test-")
env = dict(os.environ, CLAUDE_PROJECT_DIR=project)
failures = []


def gate(tool, agent=None):
    data = {"tool_name": tool, "tool_input": {"prompt": "test"}, "cwd": project}
    if agent:
        data.update(agent_type=agent, agent_id="a1")
    p = subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True, env=env)
    return p.returncode, p.stderr


def budget(*args):
    return subprocess.run([sys.executable, BUDGET, *args], capture_output=True, text=True, env=env)


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


# 1. Free and paid tools are told apart; unknown tools count as paid.
free = [MAG + "simulate_cost", MAG + "video_models_list", MAG + "images_models_show", HIG + "models_explore",
        HIG + "jobs_wait", MAG + "creations_wait", HIG + "media_upload", ELV + "creative_list_voices",
        MAG + "account_balance", HIG + "get_preset_instructions", HIG + "show_generations",
        HIG + "estimate_video_cost", HIG + "estimate_image_cost", HIG + "estimate_audio_cost"]
paid = [MAG + "images_generate", MAG + "video_generate", MAG + "images_retouch", MAG + "video_upscale",
        MAG + "audio_tts", HIG + "generate_video", HIG + "generate_image_batch", ELV + "creative_generate_speech",
        ELV + "creative_run_flow_nodes", MAG + "models3d_generate", MAG + "video_speak", HIG + "upscale_image",
        HIG + "motion_control", MAG + "brand_new_paid_tool"]
for t in free:
    check("free passes: " + t.split("__")[-1], gate(t)[0], 0)
for t in paid:
    check("paid blocked without budget: " + t.split("__")[-1], gate(t)[0], 2)
code, err = gate(MAG + "video_generate")
check("block message names the next step", "budget.py approve" in err, True)
# Law 2's steps live in the gate's block and budget.py's output, not in the entry file (decision 0021).
STEPS = ["budget.py %s" % s for s in ("propose", "approve", "charge", "refund", "add")]
check("block message carries every Law 2 step", [s for s in STEPS if s not in err], [])
check("block message names the card and the reserve", ("models skill" in err, "reserve" in err), (True, True))
help_text = budget("--help").stdout
check("budget.py --help carries every Law 2 step", [s for s in STEPS if s not in help_text], [])

# 1b. The CLI's names for the same connectors, a renamed or new connector, and connectors that never bill.
cases = [
    ("mcp__claude_ai_Magnific__simulate_cost", 0), ("mcp__claude_ai_Magnific__video_generate", 2),
    ("mcp__claude_ai_Higgsfield__generate_video", 2), ("mcp__claude_ai_Higgsfield__models_explore", 0),
    ("mcp__claude_ai_ElevenLabs__creative_generate_speech", 2), ("mcp__claude_ai_ElevenLabs__creative_list_voices", 0),
    ("mcp__0000aaaa-new-connector__images_generate", 2), ("mcp__0000aaaa-new-connector__text_to_video", 2),
    ("mcp__0000aaaa-new-connector__video_models_list", 0), ("mcp__0000aaaa-new-connector__do_stuff", 0),
    ("mcp__plugin_figma_figma__generate_figma_design", 0), ("mcp__ccd_session__start_session", 0),
    ("mcp__visualize__show_widget", 0), ("Bash", 0), ("Write", 0),
    # A paid service back under a new ID is known by its own tool names (2026-11-27: these passed free).
    ("mcp__0000bbbb-renamed__creative_run_flow_nodes", 2), ("mcp__0000bbbb-renamed__creative_edit_image", 2),
    ("mcp__0000bbbb-renamed__creative_design_voice", 2), ("mcp__0000bbbb-renamed__agents_outbound_call", 2),
    ("mcp__0000bbbb-renamed__images_change_camera", 2), ("mcp__0000bbbb-renamed__gpu_rent", 2),
    ("mcp__0000bbbb-renamed__creative_get_flow", 0), ("mcp__0000bbbb-renamed__creative_list_voices", 0),
]
for tool, want in cases:
    check("routing: " + tool, gate(tool)[0], want)


def decision(tool):
    data = {"tool_name": tool, "tool_input": {}, "cwd": project}
    p = subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True, env=env)
    try:
        return p.returncode, json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]
    except (ValueError, KeyError):
        return p.returncode, None


# 1c. Tools that reach other people or the account always ask; downloads and reads pass.
for tool in [MAG + "projects_share", HIG + "publish_project", HIG + "delete_project", MAG + "creations_trash",
             MAG + "trash_purge", HIG + "deploy_website", HIG + "tiktok_prepare_publish", MAG + "creations_deliver",
             "mcp__claude_ai_Higgsfield__unpublish_project", MAG + "creations_comment", MAG + "comments_react",
             MAG + "comments_update", MAG + "creations_like", MAG + "projects_access_request",
             MAG + "spaces_share_invite_link", HIG + "participate_in_contest",
             HIG + "confirm_project_publication_review", HIG + "update_preferences", HIG + "website_secrets",
             "mcp__0000bbbb-renamed__creations_trash"]:
    check("asks first: " + tool.split("__")[-1], decision(tool), (0, "ask"))
for tool in [MAG + "projects_download_zip", HIG + "tiktok_music_trending", MAG + "creations_comments_list",
             MAG + "comments_mentionables", HIG + "get_preferences", HIG + "get_project_publication"]:
    check("read passes: " + tool.split("__")[-1], gate(tool)[0], 0)

# 1e. Ad and email platforms (ask_writes in settings/connectors.json) ask before every call that isn't a read,
# and any connector asks before it sends, deletes, shares or schedules (2026-11-28: Klaviyo's send_campaign and
# Google Ads' assets_create_asset passed with no question).
KLV = "mcp__ph-id-24__"
for tool in [KLV + "send_campaign", KLV + "create_campaign_message", KLV + "update_campaign", KLV + "bulk_import_profiles",
             KLV + "schedule_campaign_message", "mcp__claude_ai_Klaviyo__merge_profiles",
             "mcp__google-ads__assets_create_asset", "mcp__google-ads__labels_manage_labels",
             "mcp__ph-id-10__notion-delete-pages",
             "mcp__ph-id-29__share_file", "mcp__0000cccc-any__trash_file",
             KLV + "create_template_preview_send_job", "mcp__ph-id-29__request_access",
             "mcp__ph-id-10__notion-create-comment"]:
    check("asks first: " + tool.split("__")[-1], decision(tool), (0, "ask"))
for tool in [KLV + "get_campaign_messages", KLV + "get_profiles_for_list", "mcp__google-ads__search_search",
             "mcp__google-ads__customers_list_accessible_customers", "mcp__google-ads__metadata_get_resource_metadata",
             "mcp__ph-id-10__notion-search", "mcp__0000cccc-any__read_file",
             # Reading comments or access is no send (2026-11-28: these asked after the first version of 1e).
             "mcp__ph-id-10__notion-get-comments", "mcp__0000dddd-figma__get_comments",
             "mcp__ph-id-10__notion-get-tool-access"]:
    check("read passes: " + tool.split("__")[-1], decision(tool), (0, None))

# 1d. The test file can only make the gate stricter.
with open(os.path.join(project, ".budget-gate-test.json"), "w") as f:
    json.dump({"paid": ["video_models_list"], "ask": ["images_models_list"]}, f)
check("test file: free tool treated as paid", gate(MAG + "video_models_list")[0], 2)
check("test file: free tool treated as ask", decision(MAG + "images_models_list"), (0, "ask"))
os.remove(os.path.join(project, ".budget-gate-test.json"))
check("test file removed: free again", gate(MAG + "video_models_list")[0], 0)

# 2. A proposed budget is not an approval.
proposed = budget("propose", "ad1", "--calls", "2", "--credits", "140", "--note", "test")
check("propose names the next step: approve after the yes", "budget.py approve ad1" in proposed.stdout, True)
check("proposed budget still blocks", gate(MAG + "video_generate")[0], 2)

# 3. Approved: two calls pass, the third is blocked.
approved = budget("approve", "ad1")
check("approve names charge, refund and add", [s for s in STEPS[2:] if s not in approved.stdout], [])
check("call 1 of 2 passes", gate(MAG + "video_generate", agent="shot-maker")[0], 0)
check("call 2 of 2 passes", gate(HIG + "generate_video")[0], 0)
check("call 3 blocked when used up", gate(MAG + "video_generate")[0], 2)
ledger = [json.loads(l) for l in open(os.path.join(project, "jobs", "ad1", "spend.jsonl"))]
check("ledger has 2 lines", len(ledger), 2)
check("ledger names the worker", ledger[0]["agent_type"], "shot-maker")
check("approve twice is refused", budget("approve", "ad1").returncode != 0, True)

# 4. Adding calls after a new yes reopens the gate.
budget("add", "ad1", "--calls", "1", "--credits", "70")
check("added call passes", gate(MAG + "video_generate")[0], 0)
check("then blocked again", gate(MAG + "video_generate")[0], 2)

# 5. Twelve parallel calls against a fresh 5-call budget: exactly five pass.
budget("propose", "ad2", "--calls", "5", "--credits", "350")
budget("approve", "ad2")
with ThreadPoolExecutor(max_workers=12) as pool:
    codes = list(pool.map(lambda _: gate(MAG + "images_generate")[0], range(12)))
check("parallel: allowed", codes.count(0), 5)
check("parallel: blocked", codes.count(2), 7)
b2 = json.load(open(os.path.join(project, "jobs", "ad2", "budget.json")))
check("parallel: used count", b2["calls_used"], 5)

# 6. A closed budget blocks.
budget("propose", "ad3", "--calls", "3", "--credits", "1")
budget("approve", "ad3")
budget("close", "ad3")
check("closed budget blocks", gate(MAG + "video_generate")[0], 2)

# 7. A script that calls a paid API directly (fal) takes each call with `budget.py charge`.
blocked = budget("charge", "--tool", "fal:test")
check("charge without budget blocked", blocked.returncode, 2)
check("charge block names the next step", "budget.py approve" in blocked.stderr, True)
check("charge block carries every Law 2 step", [s for s in STEPS if s not in blocked.stderr], [])
budget("propose", "ad4", "--calls", "1", "--credits", "75")
check("charge on a proposed budget blocked", budget("charge", "--tool", "fal:test").returncode, 2)
budget("approve", "ad4")
check("charge 1 of 1 passes", budget("charge", "--tool", "fal:test", "--note", "plate").returncode, 0)
check("charge past the budget blocked", budget("charge", "--tool", "fal:test").returncode, 2)
ledger4 = [json.loads(l) for l in open(os.path.join(project, "jobs", "ad4", "spend.jsonl"))]
check("charge is logged as a script call", (len(ledger4), ledger4[0]["agent_type"], ledger4[0]["tool"]),
      (1, "script", "fal:test"))
check("a connector call can't use the spent budget", gate(MAG + "video_generate")[0], 2)

# 7b. A call the service refused unbilled can be given back, with its error on record; never below zero.
budget("propose", "ad5", "--calls", "1", "--credits", "10")
budget("approve", "ad5")
check("ad5: the one call passes", gate(ELV + "creative_design_voice")[0], 0)
check("ad5: budget used up, next call blocked", gate(ELV + "creative_design_voice")[0], 2)
check("refund without an error is refused", budget("refund", "ad5", "--error", " ").returncode != 0, True)
check("refund with the error passes", budget("refund", "ad5", "--error", "text looks like 'sr'").returncode, 0)
check("after the refund the call passes again", gate(ELV + "creative_design_voice")[0], 0)
check("a second refused call can be refunded too", budget("refund", "ad5", "--error", "sr again").returncode, 0)
check("after the second refund the call passes again", gate(ELV + "creative_design_voice")[0], 0)
with open(os.path.join(project, "jobs", "ad5", "budget.json")) as f:
    b5 = json.load(f)
check("refunds recorded in budget.json", [r["error"] for r in b5.get("refunds", [])], ["text looks like 'sr'", "sr again"])
with open(os.path.join(project, "jobs", "ad5", "spend.jsonl")) as f:
    check("refund logged in spend.jsonl", any('"refund": 1' in line for line in f), True)
budget("propose", "ad6", "--calls", "1", "--credits", "10")
budget("approve", "ad6")
check("refund with no counted call is refused", budget("refund", "ad6", "--error", "x").returncode != 0, True)

# 7c. A budget belongs to the session that approved it: another session's calls never use it, an unowned
# (older) budget goes to the first session that charges it, and magnific_start is free.
# 2026-11-19: the December job's workers in one session used up the example-ugc budget approved in another.
own = tempfile.mkdtemp(prefix="gate-test-own-")
def gate_s(tool, session):
    data = {"tool_name": tool, "tool_input": {}, "cwd": own, "session_id": session}
    return subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True,
                          env=dict(os.environ, CLAUDE_PROJECT_DIR=own)).returncode
def budget_s(session, *args):
    e = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
    e["CLAUDE_PROJECT_DIR"] = own
    if session:
        e["CLAUDE_CODE_SESSION_ID"] = session
    return subprocess.run([sys.executable, BUDGET, *args], capture_output=True, text=True, env=e)
def owner(job):
    with open(os.path.join(own, "jobs", job, "budget.json")) as f:
        return json.load(f).get("session")
check("magnific_start is free", gate_s(MAG + "magnific_start", "s1"), 0)
budget_s(None, "propose", "old", "--calls", "1", "--credits", "10"); budget_s(None, "approve", "old")
budget_s("s1", "propose", "mine", "--calls", "1", "--credits", "10"); budget_s("s1", "approve", "mine")
check("approve gives the budget to its session", owner("mine"), "s1")
check("s2's call skips s1's budget and takes the unowned one", gate_s(MAG + "images_generate", "s2"), 0)
check("the unowned budget now belongs to s2", owner("old"), "s2")
with open(os.path.join(own, "jobs", "mine", "budget.json")) as f:
    check("s1's budget untouched by s2", json.load(f)["calls_used"], 0)
check("s2 has nothing left: blocked, s1's budget stays s1's", gate_s(MAG + "images_generate", "s2"), 2)
check("s1's own call passes", gate_s(MAG + "images_generate", "s1"), 0)
budget_s("s3", "add", "mine", "--calls", "1", "--credits", "10")
check("add gives the budget to the session that got the new yes", owner("mine"), "s3")
check("after add, s1 is blocked", gate_s(MAG + "images_generate", "s1"), 2)
check("after add, s3 passes", gate_s(MAG + "images_generate", "s3"), 0)
shutil.rmtree(own)

# 7d. When $CLAUDE_PROJECT_DIR holds no jobs/, the budgets are found from the call's folder or the folders above it.
# 2026-12-02 (brand-a-example-parking): a desktop session started in an empty scratch folder kept
# $CLAUDE_PROJECT_DIR there after moving to the project, and two approved voice calls were blocked.
scratch, proj, other = (tempfile.mkdtemp(prefix="gate-test-%s-" % n) for n in ("scratch", "proj", "other"))
def budget_in(folder, *args):
    e = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
    e["CLAUDE_PROJECT_DIR"] = folder
    return subprocess.run([sys.executable, BUDGET, *args], capture_output=True, text=True, env=e)
def gate_in(env_dir, cwd):
    data = {"tool_name": MAG + "images_generate", "tool_input": {}, "cwd": cwd}
    return subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True,
                          env=dict(os.environ, CLAUDE_PROJECT_DIR=env_dir))
def used_in(folder, job):
    with open(os.path.join(folder, "jobs", job, "budget.json")) as f:
        return json.load(f)["calls_used"]
budget_in(proj, "propose", "j1", "--calls", "2", "--credits", "10"); budget_in(proj, "approve", "j1")
budget_in(other, "propose", "j2", "--calls", "1", "--credits", "10"); budget_in(other, "approve", "j2")
sub = os.path.join(proj, "jobs", "j1", "raw")
os.makedirs(sub)
check("project dir without jobs/, call from the project: passes", gate_in(scratch, proj).returncode, 0)
check("project dir without jobs/, call from a job's subfolder: passes", gate_in(scratch, sub).returncode, 0)
check("both calls counted in the project's budget", used_in(proj, "j1"), 2)
r = gate_in(scratch, proj)
check("budget used up: blocked", r.returncode, 2)
check("the block names the folder it looked in", os.path.join(proj, "jobs") in r.stderr, True)
check("a project dir with jobs/ still wins over the call's folder", gate_in(other, proj).returncode, 0)
check("and its budget is the one counted", used_in(other, "j2"), 1)
for d in (scratch, proj, other):
    shutil.rmtree(d)

# 8. The flow reminder adds its line to a chat's first typed message and never blocks one (exit 2 would).
r = subprocess.run([sys.executable, os.path.join(HOOKS, "flow-reminder.py")],
                   input=json.dumps({"prompt": "make a banner"}), capture_output=True, text=True)
check("flow reminder exits 0", r.returncode, 0)
check("flow reminder names the grill and the final review", "grill" in r.stdout and "final review" in r.stdout, True)

# 9. The compaction hook steers the summary, re-reads the last handoff, and never blocks (exit 2 would).
def compaction(event, proj, source=None):
    data = {"hook_event_name": event, "cwd": proj}
    if source:
        data["source"] = source
    return subprocess.run([sys.executable, os.path.join(HOOKS, "compaction.py")], input=json.dumps(data),
                          capture_output=True, text=True, env=dict(os.environ, CLAUDE_PROJECT_DIR=proj))
os.makedirs(os.path.join(project, "jobs", "ad4"), exist_ok=True)
with open(os.path.join(project, "jobs", "ad4", "log.md"), "w") as f:
    f.write("# ad4\n\n## Handoff: 2026-11-09 12:00, green light\n- Next: make the shots\n")
pre = compaction("PreCompact", project)
check("compaction: PreCompact exits 0", pre.returncode, 0)
check("compaction: PreCompact says what to keep", "Keep in the summary" in pre.stdout, True)
post = compaction("SessionStart", project, "compact")
check("compaction: after compaction, prints the last handoff", "Next: make the shots" in post.stdout, True)
empty = tempfile.mkdtemp(prefix="gate-test-empty-")
check("compaction: no jobs, nothing printed after compaction", compaction("SessionStart", empty, "compact").stdout, "")
shutil.rmtree(empty)

# 10. Law 2: a paid call on a generation server waits until the agent making it opened a model card; the block
# comes before the budget, so nothing is counted. 2026-11-27 audit: 7 of 31 sessions opened the card first.
# These calls name no model, so any card of the agent's own counts; the call's own model's card, per agent and
# model, is tested in tests/test_card_check.py (decision 0011).
cp = tempfile.mkdtemp(prefix="gate-test-card-")
home = tempfile.mkdtemp(prefix="gate-test-home-")
os.makedirs(os.path.join(cp, "jobs", "c1"))
with open(os.path.join(cp, "jobs", "c1", "budget.json"), "w") as f:
    json.dump({"status": "approved", "calls_approved": 5, "calls_used": 0}, f)
rec = os.path.join(cp, "sess.jsonl")
def tool_line(name, inp):
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}) + "\n"
def gate_c(tool, session="sc1"):
    data = {"tool_name": tool, "tool_input": {}, "cwd": cp, "session_id": session, "transcript_path": rec}
    return subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True,
                          env=dict(os.environ, CLAUDE_PROJECT_DIR=cp, HOME=home))
def used():
    with open(os.path.join(cp, "jobs", "c1", "budget.json")) as f:
        return json.load(f)["calls_used"]
with open(rec, "w") as f:
    f.write(tool_line("Read", {"file_path": "/x/brief.md"}))
r = gate_c(MAG + "images_generate")
check("card: paid call without a card is blocked", r.returncode, 2)
check("card: the block names the card", "models/cards" in r.stderr, True)
check("card: nothing was counted", used(), 0)
check("card: quotes and model lists still pass", gate_c(MAG + "simulate_cost").returncode, 0)
check("card: other connectors aren't asked for a card", gate_c("mcp__0000aaaa-new-connector__text_to_video").returncode, 0)
check("card: ...and are still counted by the budget", used(), 1)
os.makedirs(os.path.join(cp, "sess", "subagents"))
with open(os.path.join(cp, "sess", "subagents", "agent-w1.jsonl"), "w") as f:
    f.write(tool_line("Read", {"file_path": "/home/example/.claude/skills/models/cards/kling-3.0.md"}))
# 2026-11-30: a card counts only for the agent that opened it (decision 0011).
check("card: a worker's card read doesn't count for the lead", gate_c(HIG + "generate_video").returncode, 2)
check("card: ...and nothing was counted", used(), 1)
with open(rec, "a") as f:
    f.write(tool_line("Bash", {"command": "cat ~/.claude/skills/models/cards/kling-3.0.md"}))
check("card: the lead's own card read lets its call through", gate_c(HIG + "generate_video").returncode, 0)
check("card: that call was counted", used(), 2)
with open(rec, "w") as f:
    f.write(tool_line("Read", {"file_path": "/x/brief.md"}))
check("card: the read is remembered once seen", gate_c(MAG + "video_generate").returncode, 0)
check("card: a new session starts without a card", gate_c(MAG + "video_generate", "sc2").returncode, 2)
with open(rec, "a") as f:
    f.write(tool_line("Skill", {"skill": "models"}))
check("card: the models skill alone isn't a card", "no model card" in gate_c(MAG + "video_generate", "sc2").stderr, True)
check("card: the current ElevenLabs connector is a generation server",
      gate_c("mcp__ph-id-28__creative_generate_speech", "sc3").returncode, 2)
rec2 = os.path.join(cp, "sess2.jsonl")
with open(rec2, "w") as f:
    f.write(tool_line("Read", {"file_path": "/x/brief.md"}))
before = used()
r = subprocess.run([sys.executable, GATE], capture_output=True, text=True,
                   input=json.dumps({"tool_name": "mcp__0000bbbb-renamed__creative_run_flow_nodes", "tool_input": {},
                                     "cwd": cp, "session_id": "sc4", "transcript_path": rec2}),
                   env=dict(os.environ, CLAUDE_PROJECT_DIR=cp, HOME=home))
check("card: a paid service under a new ID is asked for a card", "no model card" in r.stderr, True)
check("card: ...and nothing was counted", used(), before)
shutil.rmtree(cp); shutil.rmtree(home)

# Retro C, 2026-11-30 (painted-03-image-model): a Magnific prompt naming a reference in words is held, uncounted.
def gate_ref(prompt, refs):
    data = {"tool_name": MAG + "images_generate", "tool_input": {"prompt": prompt, "references": refs}, "cwd": project}
    p = subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True, env=env)
    return p.returncode, p.stderr


IMG = [{"type": "image", "identifier": "x"}]
HELD = "names a reference in words"
code, err = gate_ref("INPUT: Image 1 is a frame from a short. Redraw image 1.", IMG)
check("ref in words: 'Image 1' with a reference is blocked", code, 2)
check("ref in words: the block says to write @img1", HELD in err and "@img1" in err, True)
check("ref in words: a style reference counts too", HELD in gate_ref("image 2 sets the style", [IMG[0], {"type": "style", "identifier": "y"}])[1], True)
check("ref in words: @img1 passes this check", HELD in gate_ref("@img1 is a style sample only.", IMG)[1], False)
check("ref in words: no references, no hold", HELD in gate_ref("image 1 of a series", [])[1], False)
check("ref in words: library references don't trigger it", HELD in gate_ref("image 1", [{"type": "character", "identifier": "9"}])[1], False)

print(budget("status").stdout.strip())
shutil.rmtree(project)
print("\nALL PASSED" if not failures else "\n%d FAILED: %s" % (len(failures), failures))
sys.exit(1 if failures else 0)

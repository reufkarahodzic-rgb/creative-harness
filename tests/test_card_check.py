"""Law 2 per model and per agent (decision 0011): the money gate and the VidLab guard against made-up session
records, using the repo's own cards and their Model ids lines. No call reaches any service.

Run: python3 ~/creative-harness/tests/test_card_check.py
"""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GATE = os.path.join(ROOT, "hooks", "budget-gate.py")
GUARD = os.path.join(ROOT, "hooks", "paid-api-guard.py")
MAG = "mcp__ph-id-12__"
HIG = "mcp__ph-id-07__"
ELV = "mcp__ph-id-28__"
CARDS = "/home/example/.claude/skills/models/cards/"

proj = tempfile.mkdtemp(prefix="card-test-")
home = tempfile.mkdtemp(prefix="card-test-home-")
env = dict(os.environ, CLAUDE_PROJECT_DIR=proj, HOME=home, HARNESS_HOME=home)
lead_rec = os.path.join(proj, "s1.jsonl")
sub = os.path.join(proj, "s1", "subagents")
os.makedirs(sub)
os.makedirs(os.path.join(proj, "jobs", "j1"))
failures = []
n = [0]


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def budget(calls=50):
    with open(os.path.join(proj, "jobs", "j1", "budget.json"), "w") as f:
        json.dump({"status": "approved", "calls_approved": calls, "calls_used": 0}, f)


def used():
    with open(os.path.join(proj, "jobs", "j1", "budget.json")) as f:
        return json.load(f)["calls_used"]


def record(agent=None):
    return lead_rec if not agent else os.path.join(sub, "agent-%s.jsonl" % agent)


def use(agent, name, inp, result=None, ts="2026-11-30T10:00:00Z"):
    """Append one tool call (and its result) to an agent's record."""
    n[0] += 1
    uid = "toolu_%d" % n[0]
    with open(record(agent), "a") as f:
        f.write(json.dumps({"type": "assistant", "timestamp": ts, "message": {"content": [
            {"type": "tool_use", "id": uid, "name": name, "input": inp}]}}) + "\n")
        if result is not None:
            f.write(json.dumps({"type": "user", "timestamp": ts, "message": {"content": [
                {"type": "tool_result", "tool_use_id": uid, "content": [{"type": "text", "text": result}]}]}}) + "\n")


def reset(session="s1"):
    for p in [lead_rec] + [os.path.join(sub, f) for f in os.listdir(sub)]:
        os.remove(p) if os.path.exists(p) else None
    open(lead_rec, "w").close()
    shutil.rmtree(os.path.join(home, ".claude"), ignore_errors=True)
    budget()


def gate(tool, inp, agent=None, session="s1"):
    data = {"tool_name": tool, "tool_input": inp, "cwd": proj, "session_id": session, "transcript_path": lead_rec}
    if agent:
        data.update(agent_id=agent, agent_type="shot-maker")
        if not os.path.exists(record(agent)):
            open(record(agent), "w").close()
    p = subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True, env=env)
    return p.returncode, p.stderr


def bash(command, agent=None):
    data = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": proj, "session_id": "s1",
            "transcript_path": lead_rec}
    if agent:
        data.update(agent_id=agent, agent_type="shot-maker")
        if not os.path.exists(record(agent)):
            open(record(agent), "w").close()
    p = subprocess.run([sys.executable, GUARD], input=json.dumps(data), capture_output=True, text=True, env=env)
    return p.returncode, p.stderr


def events():
    path = os.path.join(home, ".claude", "harness", "gate-events.jsonl")
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


# 1. The two worker breaks from the rule-following research (2026-11-27), replayed.
# 2026-11-11: a shot-maker made Kling 4 video-modify calls without opening a card; the lead had opened Seedance's.
reset()
use(None, "Bash", {"command": "cat ~/.claude/skills/models/cards/seedance-2.5.md"})
code, err = gate(MAG + "video_modify", {"slug": "video-modify-kling4", "creationIdentifier": "c1", "prompt": "x"}, "w1")
check("break 1: Kling 4 video-modify with only the lead's Seedance card is blocked", code, 2)
check("break 1: the block names the Kling 4.0 card", "cards/kling-4.0.md" in err, True)
check("break 1: nothing was counted", used(), 0)
# 2026-11-19: a shot-maker opened the GPT Image 2 card, then made Nano Banana Pro retouches.
use("w2", "Bash", {"command": "sed -n 1,120p %sgpt-image-2.md" % CARDS})
code, err = gate(MAG + "images_retouch", {"creationIdentifier": "c1", "maskCreationIdentifier": "m1", "mode": "replace",
                                          "editType": "precise", "model": "retouch-precise-nano-banana-pro"}, "w2")
check("break 2: Nano Banana Pro retouch with only the GPT Image 2 card is blocked", code, 2)
check("break 2: the block names the Nano Banana Pro card", "cards/nano-banana-pro.md" in err, True)
check("break 2: nothing was counted", used(), 0)

# 2. A worker that read its own card passes; the lead's read never lets a worker through.
use("w1", "Read", {"file_path": CARDS + "kling-4.0.md"})
check("own card: the worker that opened the Kling 4.0 card passes",
      gate(MAG + "video_modify", {"slug": "video-modify-kling4"}, "w1")[0], 0)
check("own card: that call was counted", used(), 1)
use(None, "Read", {"file_path": CARDS + "nano-banana-pro.md"})
check("lead's read: a worker is still blocked", gate(MAG + "images_retouch", {"model": "retouch-precise-nano-banana-pro"}, "w2")[0], 2)
check("lead's read: the lead's own call passes", gate(MAG + "images_retouch", {"model": "retouch-precise-nano-banana-pro"})[0], 0)
check("another worker's read doesn't count either", gate(MAG + "video_modify", {"slug": "video-modify-kling4"}, "w3")[0], 2)
check("a worker's read doesn't count for the lead", gate(MAG + "video_modify", {"slug": "video-modify-kling4"})[0], 2)

# 3. Remembered per agent and card: a later model switch is checked again.
check("w1 switching to GPT Image 2 is blocked", gate(MAG + "images_generate", {"mode": "gpt-2", "prompt": "x"}, "w1")[0], 2)
os.remove(record("w1"))
check("w1's Kling 4.0 read is remembered after its record is gone",
      gate(MAG + "video_generate", {"slug": "kling-40-omni"}, "w1")[0], 0)
check("...but only in its own session", gate(MAG + "video_generate", {"slug": "kling-40-omni"}, "w1", session="s2")[0], 2)

# 4. Matching is exact: versions are told apart; the models skill alone is no card.
reset()
use("w4", "Read", {"file_path": CARDS + "gpt-image-2.5.md"})
check("GPT Image 2.5 card: mode gpt-2-mini passes", gate(MAG + "images_generate", {"mode": "gpt-2-mini"}, "w4")[0], 0)
check("GPT Image 2.5 card: mode gpt-2 (GPT Image 2) is blocked", gate(MAG + "images_generate", {"mode": "gpt-2"}, "w4")[0], 2)
use("w5", "Read", {"file_path": CARDS + "kling-4.0.md"})
check("Kling 4.0 card: Kling 3.0 is blocked", gate(MAG + "video_generate", {"slug": "kling-30"}, "w5")[0], 2)
use("w6", "Skill", {"skill": "models"})
use("w6", "Read", {"file_path": "/home/example/.claude/skills/models/SKILL.md"})
check("the models skill alone isn't a card", gate(MAG + "video_generate", {"slug": "kling-30"}, "w6")[0], 2)

# 5. How a card counts as opened: Read, Grep, a Bash read (also from inside the folder); not a heredoc body.
use("w7", "Bash", {"command": "cat > /tmp/brief.md <<'EOF'\nRead ~/.claude/skills/models/cards/kling-3.0.md first\nEOF"})
check("a card path inside a heredoc isn't a read", gate(MAG + "video_generate", {"slug": "kling-30"}, "w7")[0], 2)
use("w7", "Bash", {"command": "cd ~/.claude/skills/models && head -80 cards/kling-3.0.md"})
check("a relative Bash read from the models folder counts", gate(MAG + "video_generate", {"slug": "kling-30"}, "w7")[0], 0)
use("w8", "Grep", {"pattern": "Prompt", "path": "/home/example/creative-harness/skills/models/elevenlabs-route/cards/kling.md"})
check("a Grep of a route card counts for its ids", gate(ELV + "creative_generate_video", {"model_id": "kling-4", "prompt": "x"}, "w8")[0], 0)
check("...and the ElevenLabs id kling-4 isn't Magnific's Kling 4.0", gate(MAG + "video_generate", {"slug": "kling-40"}, "w8")[0], 2)

# 6. No card lists the model: blocked with the next step, nothing counted, logged.
reset()
use("w1", "Read", {"file_path": CARDS + "kling-4.0.md"})
code, err = gate(MAG + "video_generate", {"slug": "brand-b-video-9"}, "w1")
check("no card lists the model: blocked", code, 2)
check("no card: the block says to write the card or add the id", ("write its card first" in err.lower(), "add the id" in err), (True, True))
check("no card: nothing counted", used(), 0)
check("no card: logged for the gardener", [(e["event"], e["models"]) for e in events()], [("no-card", ["brand-b-video-9"])])

# 7. Where the model comes from: model before mode, quote refs, flow nodes, batches.
reset()
use("w1", "Read", {"file_path": CARDS + "nano-banana-pro.md"})
check("images_retouch: mode 'replace' is the edit, not the model", gate(MAG + "images_retouch", {"mode": "replace", "model": "auto"}, "w1")[0], 0)
check("...and it was logged as a call without a model", events()[-1]["event"], "no-model")
check("Higgsfield params.model", gate(HIG + "generate_image", {"params": {"model": "nano_banana_pro", "prompt": "x"}}, "w1")[0], 0)
check("Higgsfield params.model, another model", gate(HIG + "generate_image", {"params": {"model": "gpt_image_2_5"}}, "w1")[0], 2)
use(None, "mcp__ph-id-07__estimate_image_cost", {"params": {"model": "gpt_image_2_5", "prompt": "x"}},
    '{"cost":{"credits":2},"quote_ref":"quote:AbC-123_x"}')
code, err = gate(HIG + "generate_image", {"params": {"ref": "quote:AbC-123_x"}}, "w1")
check("quote ref: takes the quoted model (GPT Image 2.5, quoted by the lead)", (code, "gpt-image-2.5.md" in err), (2, True))
use("w1", "Read", {"file_path": CARDS + "gpt-image-2.5.md"})
check("quote ref: passes once the worker opened that card", gate(HIG + "generate_image", {"params": {"ref": "quote:AbC-123_x"}}, "w1")[0], 0)
d = {"tool_name": HIG + "generate_image", "tool_input": {"params": {"ref": "quote:AbC-123_x"}}, "cwd": proj,
     "session_id": "s9", "transcript_path": record("w1"), "agent_id": "w1", "agent_type": "shot-maker"}
err = subprocess.run([sys.executable, GATE], input=json.dumps(d), capture_output=True, text=True, env=env).stderr
# (s9 owns no budget, so the budget blocks it after the card check; the card check must resolve the quote, not fall back)
check("quote ref: found from the lead's record when the hook gets the worker's own record",
      ("nothing counted" in err, [e["event"] for e in events() if e["session"] == "s9"]), (False, []))
check("quote ref: keys next to the ref override it", gate(HIG + "generate_video", {"params": {"ref": "quote:AbC-123_x", "model": "kling3_0"}}, "w1")[0], 2)
before = len(events())
check("quote ref missing from the records: falls back to 'some card'", gate(HIG + "generate_image", {"params": {"ref": "quote:gone"}}, "w1")[0], 0)
check("...and logs it", events()[before]["event"], "no-model")
check("batch: every request's model needs its card", gate(HIG + "generate_image_batch", {"requests": [
    {"params": {"model": "nano_banana_pro"}}, {"params": {"model": "kling3_0"}}]}, "w1")[0], 2)
check("batch: passes when each is covered", gate(HIG + "generate_image_batch", {"requests": [
    {"params": {"model": "nano_banana_pro"}}, {"params": {"ref": "quote:AbC-123_x"}}]}, "w1")[0], 0)
use("w10", "Read", {"file_path": CARDS + "kling-3.0.md"})
check("w10 passes Kling 3.0", gate(HIG + "generate_video", {"params": {"model": "kling3_0"}}, "w10")[0], 0)
use("w10", "Read", {"file_path": CARDS + "seedance-2.5.md"})
check("a remembered card plus a new read in the record cover a batch of both", gate(HIG + "generate_video_batch", {"requests": [
    {"params": {"model": "kling3_0"}}, {"params": {"model": "seedance_2_5"}}]}, "w10")[0], 0)
# ElevenLabs: the lead builds a flow, a worker runs its nodes; a later update changes one node's model.
use(None, ELV + "creative_add_flow_node", {"flow_id": "F1", "node_type": "image-generation", "model_id": "gemini-3-pro-image"},
    json.dumps({"flow_id": "F1", "node_ids": ["N1"], "created_nodes": [{"id": "N1", "position": {"x": 0}, "model_id": "gemini-3-pro-image"}]}),
    ts="2026-11-30T10:01:00Z")
use(None, ELV + "creative_add_flow_node", {"flow_id": "F1", "node_type": "video-generation", "model_id": "kling-3-pro"},
    json.dumps({"flow_id": "F1", "node_ids": ["N2"], "created_nodes": [{"id": "N2", "model_id": "kling-3-pro"}]}),
    ts="2026-11-30T10:02:00Z")
use("w9", "Read", {"file_path": "/home/example/.claude/skills/models/elevenlabs-route/cards/nano-banana.md"})
check("flow run: the image node's card is enough for it", gate(ELV + "creative_run_flow_nodes", {"flow_id": "F1", "node_ids": ["N1"]}, "w9")[0], 0)
check("flow run: a Kling node needs the Kling card too", gate(ELV + "creative_run_flow_nodes", {"flow_id": "F1", "node_ids": ["N1", "N2"]}, "w9")[0], 2)
use(None, ELV + "creative_update_flow_nodes", {"flow_id": "F1", "updates": [{"node_id": "N1", "model_id": "gpt-image-2"}]},
    '{"success": true}', ts="2026-11-30T10:03:00Z")
code, err = gate(ELV + "creative_run_flow_nodes", {"flow_id": "F1", "node_ids": ["N1"]}, "w9")
check("flow run: a node's later model change wins", (code, "gpt-image.md" in err), (2, True))

# 8. No model in the call: passes only on some card this agent opened, logged once per agent and tool.
reset()
before = len(events())
code, err = gate(MAG + "images_change_camera", {"creationIdentifier": "c1", "rotate": 30}, "w1")
check("no model, no card: blocked", code, 2)
check("no model, no card: the block names the card folder", "models/cards" in err, True)
check("no model, no card: logged as blocked", (events()[-1]["event"], events()[-1]["blocked"]), ("no-model", True))
use("w1", "Read", {"file_path": CARDS + "seedance-2.5.md"})
check("no model, some card: passes", gate(MAG + "images_change_camera", {"creationIdentifier": "c1"}, "w1")[0], 0)
gate(MAG + "images_change_camera", {"creationIdentifier": "c2"}, "w1")
fallbacks = [e for e in events() if e["event"] == "no-model" and not e["blocked"]]
check("no model, some card: logged once for the tool", len(fallbacks), 1)
check("the log line carries the call's shape, not its values", fallbacks[0]["shape"], ["creationIdentifier"])
check("the log line names agent and tool", (fallbacks[0]["agent"], fallbacks[0]["tool"]), ("w1", "images_change_camera"))
check("a quote is still free, card or not", gate(MAG + "simulate_cost", {"arguments": {"slug": "kling-30"}}, "w5")[0], 0)

# 9. VidLab: `vidlab.py run` waits for its model's card in the agent's own record.
reset()
RUN = "python3 ~/.claude/skills/models/scripts/vidlab.py run %s --input '{\"prompt\": \"a; b | c\"}' --max-usd 0.2 --out o --name n"
check("VidLab run without its card is blocked", bash(RUN % "vidlab-video-flash", "w1")[0], 2)
use(None, "Read", {"file_path": CARDS + "vidlab-1.5.md"})
check("VidLab: the lead's read doesn't count for a worker", bash(RUN % "vidlab-video-flash", "w1")[0], 2)
use("w1", "Bash", {"command": "cat ~/.claude/skills/models/cards/vidlab-1.5.md"})
check("VidLab run with its card passes the guard", bash(RUN % "vidlab-video-flash", "w1")[0], 0)
check("VidLab: another model is checked on its own", bash(RUN % "seedance-2.5", "w1")[0], 2)
code, err = bash(RUN % "brand-b-video-9", "w1")
check("VidLab: a model no card lists is blocked", (code, "Model ids" in err), (2, True))
check("VidLab: options before the model are skipped", bash("python3 ~/.claude/skills/models/scripts/vidlab.py run --max-usd 0.2 vidlab-video-flash --input '{}' --out o --name n", "w1")[0], 0)
check("VidLab: quoting needs no card", bash("python3 ~/.claude/skills/models/scripts/vidlab.py quote seedance-2.5 --input '{}'", "w2")[0], 0)
os.makedirs(os.path.join(proj, ".claude"))
open(os.path.join(proj, ".claude", "own-setup"), "w").close()
check("VidLab: a folder with its own setup keeps its own law", bash(RUN % "seedance-2.5", "w1")[0], 0)
os.remove(os.path.join(proj, ".claude", "own-setup"))
check("VidLab: a model in a variable falls back to 'some card'", bash("python3 ~/.claude/skills/models/scripts/vidlab.py run $M --input '{}' --max-usd 1 --out o --name n", "w2")[0], 2)

# 10. Every card in the repo names its model ids; check.py fails a card without the line.
spec = importlib.util.spec_from_file_location("card_check", os.path.join(ROOT, "hooks", "card_check.py"))
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)
missing = [k for k, p in cc.card_files().items() if not cc.model_ids(open(p, encoding="utf-8").read())]
check("every card has a Model ids line", missing, [])
for mid in ("video-modify-kling4", "retouch-precise-nano-banana-pro", "vidlab-video-flash", "eleven_v4", "gpt-2", "gpt-2-mini"):
    check("the card index knows " + mid, mid in cc.card_index(), True)
fake = tempfile.mkdtemp(prefix="card-test-repo-")
for d in ("skills/models/cards", "skills/models/elevenlabs-route/cards"):
    os.makedirs(os.path.join(fake, d))
with open(os.path.join(fake, "skills/models/cards/brand-b-1.md"), "w") as f:
    f.write("# Brand B 1\n\nChecked: 2026-11-30 · Routes: Magnific `brand-b-1`\n\n## Use it for\n")
with open(os.path.join(fake, "skills/models/elevenlabs-route/cards/brand-b.md"), "w") as f:
    f.write("# Brand B\n\nSource: x\n\nModel ids: `brand-b-2`\n")
spec = importlib.util.spec_from_file_location("check_mod", os.path.join(ROOT, "check.py"))
ck = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ck)
ck.REPO = fake
ck.check_cards()
check("check.py fails a card without Model ids", any("brand-b-1.md has no 'Model ids:'" in f for f in ck.fails), True)
check("check.py passes a route card with the line", any("brand-b.md" in f for f in ck.fails), False)
shutil.rmtree(fake)

# 11. A brand kit names no model but always runs Magnific One. Ticket #31's walk-through (2026-11-30) found the Brand A
# statics passing on "some card opened". Replayed: ad-creative-agent's Job 3 call, by a shot-maker holding GPT 2's card.
reset()
STATIC = {"prompt": 'Product hero of a refurbished iPhone 14, headline "Vonj po novem za ceno rabljenega"',
          "brandKitId": "O9JhynmeIa", "aspectRatio": "3:4", "count": 2,
          "folderReference": "ph-id-22"}
use("w1", "Read", {"file_path": CARDS + "gpt-image-2.md"})
code, err = gate(MAG + "images_generate", STATIC, "w1")
check("brand kit, no model, another card opened: blocked, no fallback", (code, "`magnific-one`" in err), (2, True))
check("brand kit: the block says where the model came from", "brandKitId" in err, True)
check("brand kit: nothing counted", used(), 0)
check("brand kit: logged with Magnific One, not as no-model",
      [(e["event"] in ("no-card", "no-card-read"), e.get("models")) for e in events()], [(True, ["magnific-one"])])
code, err = gate(MAG + "images_generate", dict(STATIC, mode="gpt-2"), "w1")
check("brand kit: a mode naming GPT 2 doesn't count, the kit forces Magnific One", (code, "`magnific-one`" in err), (2, True))
for name, inp, want in (
        ("a kit's validation round runs Magnific One", {"prompt": "x", "mode": "gpt-2", "extraSettings":
                                                         {"validationRunId": "r1", "validationScenarioKey": "k"}}, ["magnific-one"]),
        ('brandKitId "app" (maybe no kit) also needs the mode\'s card', {"brandKitId": "app", "mode": "gpt-2"},
         ["magnific-one", "gpt-2"]),
        ("no kit: the mode is read as before", {"prompt": "x", "mode": "gpt-2"}, ["gpt-2"]),
        ("an empty kit is no kit", {"brandKitId": "", "mode": "gpt-2"}, ["gpt-2"])):
    check(name, cc.call_models("images_generate", inp, dict)[0], want)
# With a card that lists `magnific-one` (a made-up models folder), the worker that opened it passes; GPT 2's doesn't do.
fake = tempfile.mkdtemp(prefix="card-test-models-")
os.makedirs(os.path.join(fake, "cards"))
with open(os.path.join(fake, "cards", "magnific-one.md"), "w") as f:
    f.write("# Magnific One\n\nModel ids: `magnific-one` (Magnific)\n")
cc.MODELS = fake
cc.SEEN, cc.EVENTS = os.path.join(home, ".claude", "harness", "card-reads"), os.path.join(home, "gate-events.jsonl")
use("w2", "Read", {"file_path": CARDS + "magnific-one.md"})
d = {"tool_name": MAG + "images_generate", "tool_input": STATIC, "cwd": proj, "session_id": "s1",
     "transcript_path": lead_rec, "agent_id": "w2", "agent_type": "shot-maker"}
check("brand kit: passes once this worker opened Magnific One's card", cc.connector_call(d, "images_generate"), None)
check("brand kit: the worker holding only GPT 2's card is still blocked",
      "magnific-one.md" in (cc.connector_call(dict(d, agent_id="w1"), "images_generate") or ""), True)
shutil.rmtree(fake)
# A brand-kit video with no slug: the service picks the model, so it's blocked until the call names one (the user, 2026-11-30).
reset()
use("w1", "Read", {"file_path": CARDS + "kling-3.0.md"})
code, err = gate(MAG + "video_generate", {"prompt": "x", "brandKitId": "O9JhynmeIa", "duration": 5}, "w1")
check("brand-kit video, no slug, a card opened: blocked", (code, "`slug`" in err), (2, True))
check("brand-kit video, no slug: nothing counted", used(), 0)
check("brand-kit video, no slug: logged as a blocked no-model",
      [(e["event"], e["blocked"], e["why"]) for e in events()], [("no-model", True, "brand kit, no slug")])
check("brand-kit video with its slug and card: passes",
      gate(MAG + "video_generate", {"prompt": "x", "brandKitId": "O9JhynmeIa", "slug": "kling-30", "duration": 5}, "w1")[0], 0)
check("a video with no kit and no slug keeps the fallback", gate(MAG + "video_generate", {"prompt": "x"}, "w1")[0], 0)

shutil.rmtree(proj)
shutil.rmtree(home)
print("\nALL PASSED" if not failures else "\n%d FAILED: %s" % (len(failures), failures))
sys.exit(1 if failures else 0)

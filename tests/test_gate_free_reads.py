"""The money gate lets free reads on the three paid services pass with no card and no budget, and keeps every
generating call gated (2026-12-01). Ticket #37's replay found image_metadata, a free read ("Free and instant", its
tool schema), held to a card and counted: 28 budget calls on this Mac, 23 in one Brand B job. Made-up project and
session records; no call reaches any service.

Run: python3 ~/creative-harness/tests/test_gate_free_reads.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GATE = os.path.join(ROOT, "hooks", "budget-gate.py")
MAG = "mcp__ph-id-12__"
HIG = "mcp__ph-id-07__"
ELV = "mcp__ph-id-28__"
CARDS = "/home/example/.claude/skills/models/cards/"

proj = tempfile.mkdtemp(prefix="free-reads-test-")
home = tempfile.mkdtemp(prefix="free-reads-test-home-")
env = dict(os.environ, CLAUDE_PROJECT_DIR=proj, HOME=home, HARNESS_HOME=home)
lead_rec = os.path.join(proj, "s1.jsonl")
sub = os.path.join(proj, "s1", "subagents")
job = os.path.join(proj, "jobs", "j1")
os.makedirs(sub)
os.makedirs(job)
open(lead_rec, "w").close()
failures = []


def check(name, got, want):
    ok = got == want
    print(("ok  " if ok else "FAIL"), name, "->", got if ok else "%r (wanted %r)" % (got, want))
    if not ok:
        failures.append(name)


def budget(calls=10):
    with open(os.path.join(job, "budget.json"), "w") as f:
        json.dump({"status": "approved", "calls_approved": calls, "calls_used": 0}, f)


def used():
    with open(os.path.join(job, "budget.json")) as f:
        return json.load(f)["calls_used"]


def spent():
    path = os.path.join(job, "spend.jsonl")
    return [json.loads(l)["tool"].split("__")[-1] for l in open(path)] if os.path.exists(path) else []


def events():
    path = os.path.join(home, ".claude", "harness", "gate-events.jsonl")
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def read_card(agent, card):
    with open(os.path.join(sub, "agent-%s.jsonl" % agent), "a") as f:
        f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-01T11:11:03Z", "message": {"content": [
            {"type": "tool_use", "id": "toolu_card", "name": "Read", "input": {"file_path": CARDS + card}}]}}) + "\n")


def gate(tool, inp, agent="w1"):
    """(exit code, stderr, the ask decision or None) for one call by a shot-maker."""
    rec = os.path.join(sub, "agent-%s.jsonl" % agent)
    if not os.path.exists(rec):
        open(rec, "w").close()
    data = {"tool_name": tool, "tool_input": inp, "cwd": proj, "session_id": "s1", "transcript_path": lead_rec,
            "agent_id": agent, "agent_type": "shot-maker"}
    p = subprocess.run([sys.executable, GATE], input=json.dumps(data), capture_output=True, text=True, env=env)
    try:
        ask = json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]
    except (ValueError, KeyError):
        ask = None
    return p.returncode, p.stderr, ask


# 1. Replay: the 2026-12-01 example project shot-maker (session 2fd1858b) checks its uploads' sizes, then makes the plates.
META = {"creationIdentifier": "SyCG5PDUb8"}
MAKE = {"mode": "gpt-2", "width": 1536, "height": 2048, "count": 2, "extraSettings": {"quality": "medium"},
        "references": [{"type": "image", "identifier": "SyCG5PDUb8"}, {"type": "image", "identifier": "1l8NCw4r4r"}],
        "prompt": "@img1 is the shop photo of the product; @img2 is the scene."}
budget()
check("image_metadata, no card opened: passes", gate(MAG + "image_metadata", META)[0], 0)
check("image_metadata: nothing counted", (used(), spent()), (0, []))
check("image_metadata: no money-gate event logged", events(), [])
code, err, _ = gate(MAG + "images_generate", MAKE)
check("images_generate, no card opened: blocked", code, 2)
check("images_generate: the block names the GPT Image 2 card", "cards/gpt-image-2.md" in err, True)
check("images_generate, blocked: nothing counted", used(), 0)
read_card("w1", "gpt-image-2.md")
check("images_generate after opening its card: passes", gate(MAG + "images_generate", MAKE)[0], 0)
check("images_generate: counted once", (used(), spent()), (1, ["images_generate"]))
for c in ("s7vZqIUl8e", "p8NFzySehw", "s7vZqqRl8e", "3zxd77wREY"):
    gate(MAG + "image_metadata", {"creationIdentifier": c})
check("four image_metadata calls after the make: still one call counted", used(), 1)
check("the CLI name passes too", gate("mcp__claude_ai_Magnific__image_metadata", META)[0], 0)
os.remove(os.path.join(job, "budget.json"))
check("no budget at all: image_metadata still passes", gate(MAG + "image_metadata", META)[0], 0)
code, err, _ = gate(MAG + "images_generate", MAKE)
check("no budget at all: images_generate blocked with Law 2's steps", (code, "budget.py approve" in err), (2, True))

# 2. Every free read the three services name (tool names seen in this Mac's records, 2026-12-01) passes with no
# budget and no card: a read verb anywhere in the name, before any making verb.
FREE_READS = [
    MAG + "image_metadata", MAG + "video_metadata", MAG + "video_analyze", MAG + "creations_cost",
    MAG + "brand_kit_list_creations", MAG + "brand_kit_list_design_templates", MAG + "brand_kit_list_rules",
    MAG + "brand_kit_list_user_presets", MAG + "projects_metadata_export", MAG + "scene3d_get_actor_motion",
    MAG + "scene3d_search_library_objects", MAG + "spaces_get_nodes", MAG + "spaces_node_types_search",
    MAG + "spaces_templates_search", MAG + "simulate_cost", MAG + "creations_wait", MAG + "video_models_show",
    HIG + "ads_studio_get_brand", HIG + "ads_studio_get_product", HIG + "ads_studio_get_run",
    HIG + "ads_studio_list_avatars", HIG + "ads_studio_list_runs", HIG + "ads_studio_quote",
    HIG + "ai_influencer_get_options", HIG + "ai_influencer_get_settings", HIG + "ai_influencer_list_presets",
    HIG + "editing_room_get_prices", HIG + "editing_room_get_results", HIG + "editing_room_get_timeline",
    HIG + "editing_room_list_projects", HIG + "elements_search", HIG + "gpu_explore", HIG + "gpu_job_quote",
    HIG + "gpu_list_models", HIG + "gpu_rental_logs", HIG + "gpu_show_computer", HIG + "meta_ads_read",
    HIG + "scene_builder_3d_get_generation", HIG + "scene_builder_3d_get_operation",
    HIG + "scene_builder_3d_get_project", HIG + "scene_builder_3d_list_projects", HIG + "scene_builder_3d_show_scene",
    HIG + "search_sound_effects", HIG + "shorts_studio_list_sessions", HIG + "jobs_wait", HIG + "estimate_video_cost",
    ELV + "agents_get_conversation", ELV + "agents_get_test_run", ELV + "agents_get_batch_call",
    ELV + "agents_list_llms", ELV + "agents_read_string_field",
    ELV + "agents_search_knowledge_base", ELV + "creative_get_flow", ELV + "creative_list_voices",
]
for t in FREE_READS:
    code, _, ask = gate(t, {"id": "x"})
    check("free read passes: " + t.split("__")[-1], (code, ask), (0, None))

# 3. Every generating call stays gated, and so do tools whose name has no read verb before a making one, or that
# can't be confirmed free from a schema (inspect, query, compare): blocked with no budget.
GATED = [
    MAG + "images_generate", MAG + "video_generate", MAG + "video_modify", MAG + "images_upscale",
    MAG + "images_depth_map", MAG + "images_segment", MAG + "images_retouch", MAG + "audio_tts", MAG + "flows_run",
    MAG + "spaces_run", MAG + "library_create", MAG + "models3d_generate", MAG + "scene3d_patch_settings",
    MAG + "brand_kit_analyze_social_profiles", MAG + "brand_kit_validation_analyze", MAG + "video_move_inspect",
    MAG + "video_move_render", MAG + "images_compare", MAG + "designs_export",
    HIG + "generate_image", HIG + "generate_video_batch", HIG + "generate_audio", HIG + "ads_studio_generate",
    HIG + "gpu_job_start", HIG + "gpu_rental_generate", HIG + "editing_room_render_timeline",
    HIG + "scene_builder_3d_generate_video", HIG + "scene_builder_3d_run_python", HIG + "scene_builder_3d_query_python",
    HIG + "video_analysis_create", HIG + "inspect_editing_room", HIG + "export_editing_room",
    HIG + "preview_sound_effect", HIG + "upscale_video", HIG + "motion_control",
    ELV + "creative_generate_speech", ELV + "creative_run_flow_nodes", ELV + "creative_generate_in_flow",
    ELV + "creative_transcribe_audio", ELV + "creative_design_voice", ELV + "creative_edit_image",
    ELV + "agents_generate", ELV + "agents_run_tests", ELV + "agents_outbound_call",
]
read_card("w2", "gpt-image-2.md")
for t in GATED:
    check("gated with no budget: " + t.split("__")[-1], gate(t, {"prompt": "x"}, "w2")[0], 2)

# 4. A read word never turns a tool that reaches other people into a free one: it still asks.
for t in (MAG + "projects_share_candidates", HIG + "ads_studio_cancel_run", MAG + "spaces_share_update"):
    check("still asks: " + t.split("__")[-1], gate(t, {})[2], "ask")

shutil.rmtree(proj)
shutil.rmtree(home)
print("\nALL PASSED" if not failures else "\n%d FAILED: %s" % (len(failures), failures))
sys.exit(1 if failures else 0)

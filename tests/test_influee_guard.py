#!/usr/bin/env python3
"""Checks hooks/influee-guard.py: Influee stays download-only, other connectors keep working.

  python3 tests/test_influee_guard.py
"""
import json
import os
import subprocess
import sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "influee-guard.py")
INF = "mcp__ph-id-38__"

# (tool_name, tool_input, should_block)
CASES = [
    # Influee connector: reads and downloads pass, everything else is blocked.
    ("mcp__claude_ai_Influee__list_submissions", {}, False),
    ("mcp__claude_ai_Influee__get_submission", {"id": "1"}, False),
    ("mcp__claude_ai_Influee__download_video", {"id": "1"}, False),
    ("mcp__claude_ai_Influee__search_creators", {"q": "x"}, False),
    ("mcp__claude_ai_Influee__video_download", {"id": "1"}, False),
    ("mcp__claude_ai_Influee__list_rejected_videos", {}, False),
    ("mcp__claude_ai_Influee__approve_submission", {"id": "1"}, True),
    ("mcp__claude_ai_Influee__decline_submission", {"id": "1"}, True),
    ("mcp__claude_ai_Influee__reject_video", {"id": "1"}, True),
    ("mcp__claude_ai_Influee__accept_application", {"id": "1"}, True),
    ("mcp__claude_ai_Influee__update_submission", {"id": "1"}, True),
    ("mcp__claude_ai_Influee__request_revision", {"id": "1"}, True),
    ("mcp__claude_ai_Influee__approveSubmission", {"id": "1"}, True),
    ("mcp__influee__send_message", {"text": "hi"}, True),
    # The real Influee connector in the desktop app, by its ID and its real tool names.
    (INF + "get_viewer", {}, False),
    (INF + "list_delivered_content", {}, False),
    (INF + "get_delivered_content", {"id": "1"}, False),
    (INF + "list_collaborations", {}, False),
    (INF + "get_collaboration", {"id": "1"}, False),
    (INF + "list_creative_assets", {}, False),
    (INF + "get_creative_asset", {"id": "1"}, False),
    (INF + "get_creator", {"id": "1"}, False),
    (INF + "list_campaigns", {}, False),
    (INF + "decline_collaboration", {"id": "1"}, True),
    (INF + "review_delivered_content", {"id": "1"}, True),
    (INF + "review_creative_asset", {"id": "1"}, True),
    (INF + "update_delivered_content", {"id": "1"}, True),
    (INF + "confirm_delivery", {"id": "1"}, True),
    (INF + "shortlist_collaboration", {"id": "1"}, True),
    (INF + "dismiss_collaboration", {"id": "1"}, True),
    (INF + "withdraw_collaboration", {"id": "1"}, True),
    (INF + "reactivate_collaboration", {"id": "1"}, True),
    (INF + "update_collaboration", {"id": "1"}, True),
    (INF + "send_collaboration", {"id": "1"}, True),
    (INF + "rate_creator", {"id": "1"}, True),
    (INF + "blacklist_creator", {"id": "1"}, True),
    (INF + "send_message", {"text": "hi"}, True),
    (INF + "create_list", {"name": "x"}, True),
    (INF + "edit_list", {"id": "1"}, True),
    (INF + "remove_list", {"id": "1"}, True),
    (INF + "get_upload_url", {}, True),
    (INF + "ask_docs", {"question": "x"}, True),
    (INF + "ask_conversations", {"question": "x"}, True),
    (INF + "list_delivered_content", {"status": "approved"}, True),
    # Any connector (the desktop app names Influee by ID): verdict names and inputs are blocked.
    ("mcp__0000-unknown-id__approve_content", {"id": "1"}, True),
    ("mcp__0000-unknown-id__declineApplication", {"id": "1"}, True),
    ("mcp__0000-unknown-id__set_status", {"id": "1", "status": "approved"}, True),
    ("mcp__0000-unknown-id__review", {"submission": {"decision": "DECLINE"}}, True),
    ("mcp__0000-unknown-id__update_item", {"items": [{"action": "reject_video"}]}, True),
    ("mcp__0000-unknown-id__update_item", {"id": "1", "approved": True}, True),
    ("mcp__0000-unknown-id__get_approval_status", {"id": "1"}, False),
    # Other connectors' everyday calls pass.
    ("mcp__ph-id-12__video_generate", {"prompt": "approve the plan"}, False),
    ("mcp__ph-id-12__creations_list", {}, False),
    ("mcp__ph-id-07__confirm_project_publication_review", {"id": "1"}, False),
    ("mcp__ccd_turn__update_plan", {"items": [{"content": "x", "status": "completed"}]}, False),
    ("mcp__0000-unknown-id__update_item", {"id": "1", "approved": False}, False),
    ("Bash", {"command": "echo approve"}, False),
]


def run(tool_name, tool_input):
    payload = json.dumps({"tool_name": tool_name, "tool_input": tool_input})
    p = subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True)
    return p.returncode, p.stderr


def main():
    failed = 0
    for tool_name, tool_input, should_block in CASES:
        code, err = run(tool_name, tool_input)
        blocked = code == 2
        ok = blocked == should_block and code in (0, 2)
        if not ok:
            failed += 1
        print("%s %-6s %s %s" % ("ok  " if ok else "FAIL", "block" if blocked else "pass", tool_name,
                                 json.dumps(tool_input)) + ("" if ok else "  (exit %d) %s" % (code, err.strip())))
    print("\n%d of %d passed" % (len(CASES) - failed, len(CASES)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

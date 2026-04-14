#!/usr/bin/env python3
"""
PreToolUse hook — blocks Meta Ads API write operations that would create
objects with status != PAUSED.

Returns exit code 2 to block the tool call, stderr is fed back to Claude.

Install by adding to .claude/settings.json:

    "PreToolUse": [{
      "matcher": "mcp__meta-ads__(create_campaign|create_ad_set|create_ad|create_ad_creative)",
      "hooks": [{
        "type": "command",
        "command": "python3 .claude/hooks/enforce-paused.py"
      }]
    }]
"""

import json
import sys


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        # If we can't parse, let it through rather than block legitimate work
        return 0

    tool_input = payload.get("tool_input", {}) or {}

    # Status may be at top level, or nested under various keys depending on MCP
    status = (
        tool_input.get("status")
        or tool_input.get("configured_status")
        or tool_input.get("effective_status")
    )

    # Some MCPs wrap the params in a `params` field
    if not status and isinstance(tool_input.get("params"), dict):
        status = tool_input["params"].get("status")

    if status and status.upper() != "PAUSED":
        print(
            f"❌ BLOCKED: Attempted to create Meta Ads object with status={status!r}. "
            "House rule: all API-created objects must be PAUSED. "
            "The user activates manually after reviewing in Ads Manager. "
            "Set status='PAUSED' and retry.",
            file=sys.stderr,
        )
        return 2

    # Status is PAUSED or not set (Meta defaults to PAUSED for most creates) — allow
    return 0


if __name__ == "__main__":
    sys.exit(main())

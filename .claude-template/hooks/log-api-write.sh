#!/bin/bash
# PostToolUse hook — logs every successful Meta Ads API write.
#
# Audit trail for "what did Claude do today". Useful for debugging
# "wait, when did that ad get created?" questions.
#
# Install via .claude/settings.json:
#   "PostToolUse": [{
#     "matcher": "mcp__meta-ads__(create|update|delete|pause|resume).*",
#     "hooks": [{
#       "type": "command",
#       "command": "bash .claude/hooks/log-api-write.sh"
#     }]
#   }]

LOG_DIR="${LOG_DIR:-./logs}"
mkdir -p "$LOG_DIR"

TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
TOOL_NAME="${TOOL_NAME:-unknown}"

# Read JSON from stdin (Claude Code passes tool payload)
PAYLOAD=$(cat)

echo "[${TIMESTAMP}] ${TOOL_NAME}" >> "${LOG_DIR}/meta-api-writes.log"
echo "${PAYLOAD}" | head -c 500 >> "${LOG_DIR}/meta-api-writes.log"
echo "" >> "${LOG_DIR}/meta-api-writes.log"
echo "---" >> "${LOG_DIR}/meta-api-writes.log"

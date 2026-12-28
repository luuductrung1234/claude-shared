#!/bin/bash
# PreToolUse hook for GitHub MCP review tools. Claude may comment on a pull request,
# but approving one is a person's decision. Matches the official server and the plugin-named one.
#
# Register in .claude/settings.json under hooks.PreToolUse:
#   { "matcher": "mcp__.*__(pull_request_review_write|create_pull_request_review|create_and_submit_pull_request_review|submit_pending_pull_request_review)",
#     "hooks": [ { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/no-agent-approval.sh" } ] }
EVENT=$(jq -er '.tool_input.event // ""') || {
  echo "Blocked: can't read hook input (is jq installed?)" >&2; exit 2; }
case "$(printf '%s' "$EVENT" | tr '[:lower:]' '[:upper:]')" in
  APPROVE) echo "Blocked: approval must come from a person. Leave a comment review instead." >&2; exit 2 ;;
esac
exit 0

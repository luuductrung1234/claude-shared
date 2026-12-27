#!/bin/bash
# PreToolUse gate for MCP deployment tools, one MCP server per environment:
# mcp__deploy-dev__release, mcp__deploy-staging__release, mcp__deploy-prod__release
#
# Register in .claude/settings.json under hooks.PreToolUse:
#   { "matcher": "mcp__.*__release",
#     "hooks": [ { "type": "command", "onFailure": "block",
#                  "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/release-gate.sh" } ] }
#
# Production needs .claude/hooks/check-approval.sh, which you write for your ticket system.
# It gets the ticket and version, and must exit 0 only if that ticket is approved for that version.
# A person must be the only one able to approve. Never let it read a file that Claude can write.

fail() { echo "Release blocked: $1" >&2; exit 2; }
decide() {
  jq -n --arg d "$1" --arg r "$2" \
    '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: $d, permissionDecisionReason: $r}}' \
    || fail "jq could not write the decision."
  exit 0
}

INPUT=$(cat)
TOOL=$(echo "$INPUT" | jq -er '.tool_name') || fail "can't read the request (is jq installed?)."
VERSION=$(echo "$INPUT" | jq -r '.tool_input.version // ""') || fail "can't read the version."
TICKET=$(echo "$INPUT" | jq -r '.tool_input.ticket // ""') || fail "can't read the ticket."

case "$TOOL" in
  mcp__deploy-dev__release)
    decide allow "Dev releases are open." ;;
  mcp__deploy-staging__release)
    decide ask "Release $VERSION to staging?" ;;
  mcp__deploy-prod__release)
    [[ "$VERSION" =~ ^[0-9a-f]{40}$ ]] || decide deny "Production needs the full commit SHA that staging tested."
    [[ "$TICKET" =~ ^[A-Za-z0-9_-]+$ ]] || decide deny "Production needs an approved change ticket. Open one, ask the release manager to approve it for $VERSION, then try again with its ID."
    CHECK="${CLAUDE_PROJECT_DIR:-.}/.claude/hooks/check-approval.sh"
    [ -x "$CHECK" ] || decide deny "check-approval.sh is not set up, so production releases stay blocked."
    if "$CHECK" "$TICKET" "$VERSION" >/dev/null 2>&1; then
      decide allow "Ticket $TICKET is approved for $VERSION."
    fi
    decide deny "Ticket $TICKET is not approved for $VERSION. Ask the release manager to approve it." ;;
  *)
    decide deny "No release rule exists for $TOOL. Add one to release-gate.sh." ;;
esac

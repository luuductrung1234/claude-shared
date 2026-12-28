#!/bin/bash
# PreToolUse hook for Edit|Write. Exit 2 blocks the edit and tells Claude why.
INPUT=$(cat)
FILE=$(echo "$INPUT" | jq -er '.tool_input.file_path // ""') || {
  echo "Blocked: can't read hook input (is jq installed?)" >&2
  exit 2
}
FILE="${FILE//\\//}"
ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
ROOT="${ROOT//\\//}"
REL="${FILE#"$ROOT"/}"

block() { echo "Blocked: $REL. $1" >&2; exit 2; }

# 1. Secrets files
case "${FILE##*/}" in
  .env.example) ;;
  .env|.env.*) block "Secrets files are edited by a person. Update .env.example instead." ;;
esac

# 2. Generated code and migrations that are already on main
case "/$REL" in
  */generated/*) block "Generated code. Change the source and regenerate it." ;;
  */migrations/*)
    for ref in origin/main main; do
      if git -C "$ROOT" cat-file -e "$ref:$REL" 2>/dev/null; then
        block "This migration is already on main. Add a new one."
      fi
    done ;;
esac

# 3. Obvious credentials. scan-secrets.sh in the git hook and CI is the backstop.
#    Keep PATTERN in step with scripts/guardrails/scan-secrets.sh.
PATTERN='AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50,}|sk-ant-[A-Za-z0-9_-]{20,}|sk_live_[0-9A-Za-z]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----'
CONTENT=$(echo "$INPUT" | jq -r '.tool_input | .content // .new_string // ""')
if echo "$CONTENT" | grep -E -e "$PATTERN" | grep -vq 'secret-scan:allow'; then
  block "This looks like a real credential. Use the secret manager and reference it by name."
fi

exit 0

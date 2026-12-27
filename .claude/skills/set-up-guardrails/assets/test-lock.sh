#!/bin/bash
# PreToolUse hook for Edit|Write. While .claude/test-lock exists, test files can't be edited.
# /fix-bug creates the lock after committing the failing test.
ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
[ -e "$ROOT/.claude/test-lock" ] || exit 0

FILE=$(jq -er '.tool_input.file_path // ""') || {
  echo "Blocked: can't read hook input (is jq installed?)" >&2
  exit 2
}
FILE="${FILE//\\//}"
REL="${FILE#"${ROOT//\\//}"/}"
NAME="${REL##*/}"

case "/$REL" in
  */tests/*|*/test/*|*/__tests__/*) LOCKED=1 ;;
esac
case "$NAME" in
  *.test.*|*.spec.*|*_test.*|test_*.py) LOCKED=1 ;;
esac

if [ -n "$LOCKED" ]; then
  echo "Blocked: $REL is a test, and tests are locked during this fix. Change the code, not the test. If the test itself is wrong, stop and explain why to the person." >&2
  exit 2
fi
exit 0

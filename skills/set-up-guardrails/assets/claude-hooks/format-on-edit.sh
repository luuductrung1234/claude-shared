#!/bin/bash
# PostToolUse hook for Edit|Write. Formats and lint-fixes only the file Claude just changed,
# through `make format FILES=...`, so people, Claude and CI use the same tools.
# Exit 2 shows the remaining problems to Claude. The edit has already happened.
FILE=$(jq -r '.tool_input.file_path // ""' 2>/dev/null)
[ -n "$FILE" ] && [ -f "$FILE" ] || exit 0
ROOT=$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$ROOT" || exit 0

# Skip until the feedback loop has a format target
make -n format FILES=x >/dev/null 2>&1 || exit 0
make -n format FILES=x 2>/dev/null | grep -q 'not set up yet' && exit 0

# The path reaches the recipe's shell through $(FILES), so allow only plain path characters
REL=${FILE#"$ROOT"/}
case "$REL" in
  /*|-*|*[!A-Za-z0-9_./@+-]*)
    echo "Not formatted: $REL is outside the repository or has characters the formatter call won't accept. Format it by hand." >&2
    exit 0 ;;
esac

if ! OUTPUT=$(make -s format FILES="$REL" 2>&1); then
  echo "The formatter or linter still reports problems in $REL. Fix them:" >&2
  echo "$OUTPUT" | tail -n 40 >&2
  exit 2
fi
exit 0

#!/bin/bash
# Stop hook. Sends Claude back to work when the fast check fails after a code change.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

# Skip when nothing outside docs has changed.
[ -z "$(git status --porcelain -- . ':(exclude)docs')" ] && exit 0

if ! OUTPUT=$(make check 2>&1); then
  echo "make check failed. Fix the cause, don't weaken the check:" >&2
  echo "$OUTPUT" | tail -n 60 >&2
  exit 2
fi
exit 0

#!/bin/bash
# Stop hook. Sends Claude back to work when the fast check fails after a code change.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

cat >/dev/null   # input not needed

# Skip when nothing outside docs has changed, or the feedback loop isn't set up yet.
[ -z "$(git status --porcelain -- . ':(exclude)docs')" ] && exit 0
make -n check >/dev/null 2>&1 || exit 0
make -n check 2>/dev/null | grep -q 'not set up yet' && exit 0

if ! OUTPUT=$(make check 2>&1); then
  echo "make check failed. Fix the cause, don't weaken the check:" >&2
  echo "$OUTPUT" | tail -n 60 >&2
  exit 2
fi
exit 0

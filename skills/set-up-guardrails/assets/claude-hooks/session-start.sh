#!/bin/bash
# SessionStart hook. Whatever it prints is added to Claude's context.
# Checks that this clone's guardrails are on, and says which plan and slice are in progress.
ROOT=$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$ROOT" || exit 0
cat >/dev/null   # input not needed

command -v jq >/dev/null || echo "WARNING: jq is missing, so the edit and command hooks block everything. Ask the person to install jq."
if [ -x .githooks/pre-commit ] && [ "$(git config core.hooksPath)" != ".githooks" ]; then
  echo "WARNING: the git hooks are off in this clone. Ask the person to run 'make setup' or 'git config core.hooksPath .githooks'."
fi
BRANCH=$(git branch --show-current)
case "$BRANCH" in main|master) echo "On $BRANCH. Create a branch before changing code." ;; esac

LEVEL=$(grep -m1 -E '^- Level:' docs/sdlc-profile.md 2>/dev/null | sed 's/^- //')
[ -n "$LEVEL" ] && echo "Project $LEVEL (docs/sdlc-profile.md)."

for p in $(git ls-files -- 'docs/specs' | grep '/plan\.md$'); do
  awk -v p="$p" '/^### /{s=substr($0,5)} /Status:[[:space:]]*In progress/{print "In progress: " s " in " p}' "$p"
done
exit 0

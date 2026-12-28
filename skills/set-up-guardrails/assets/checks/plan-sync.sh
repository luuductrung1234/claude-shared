#!/bin/bash
# Keeps plan.md and the code in step: playbook Stage 3, Build, step 7.
# "When implementation departs from the plan, update plan.md in the same commit."
#
# A plan is active while one of its slices says "Status: In progress".
# While a plan is active, every code file a commit changes must be named in that plan, either
#   - on a slice's "Files:" line of the plan as it stood before the commit (the accepted plan), or
#   - in its "Departures from the plan" section as the commit leaves it.
# Paths are repo-relative, in backticks. A path ending in / covers the whole folder.
# Docs, Markdown, tests and lockfiles are exempt: tests are tied to criteria, not paths.
#
#   plan-sync.sh                 check the commit being made (git pre-commit)
#   plan-sync.sh --range <base>  check each commit in <base>..HEAD (CI)
SPECS="${PLAN_SYNC_SPECS:-docs/specs}"
cd "$(git rev-parse --show-toplevel)" || exit 2

# show REV PATH: a file's content at REV. REV "INDEX" means the staged version.
show() { if [ "$1" = INDEX ]; then git show ":$2" 2>/dev/null; else git show "$1:$2" 2>/dev/null; fi; }
plans() {
  if [ "$1" = INDEX ]; then git ls-files -- "$SPECS"; else git ls-tree -r --name-only "$1" -- "$SPECS" 2>/dev/null; fi \
    | grep '/plan\.md$'
}
paths() { grep -o '`[^`]*`' | tr -d '`'; }
exempt() {
  case "$1" in
    docs/*|*.md) return 0 ;;
    package-lock.json|*/package-lock.json|*.lock|go.sum|*/go.sum|pnpm-lock.yaml|*/pnpm-lock.yaml) return 0 ;;
    tests/*|*/tests/*|test/*|*/test/*|*/__tests__/*|*.test.*|*.spec.*|*_test.*|test_*.py|*/test_*.py) return 0 ;;
  esac
  return 1
}

# check PARENT NEW FILES LABEL: prints problems, returns 1 if any
check() {
  local parent="$1" new="$2" files="$3" label="$4" active="" p allowed="" missing="" newplan="" f a ok
  for p in $( { plans "$parent"; plans "$new"; } | sort -u ); do
    if { show "$parent" "$p"; show "$new" "$p"; } | grep -Eq 'Status:[[:space:]]*In progress'; then
      active="$active $p"
    fi
  done
  [ -z "$active" ] && return 0

  for p in $active; do
    if ! show "$parent" "$p" >/dev/null; then newplan="$newplan $p"; continue; fi
    allowed="$allowed
$(show "$parent" "$p" | grep -E '^[[:space:]]*-[[:space:]]*Files:' | paths)
$(show "$new" "$p" | awk '/^## /{d=/^## Departures/} d' | paths)"
  done

  while IFS= read -r f; do
    [ -z "$f" ] && continue
    exempt "$f" && continue
    ok=""
    while IFS= read -r a; do
      [ -z "$a" ] && continue
      if [ "$f" = "$a" ]; then ok=1; break; fi
      case "$a" in */) case "$f" in "$a"*) ok=1; break ;; esac ;; esac
    done <<< "$allowed"
    [ -z "$ok" ] && missing="$missing  - $f
"
  done <<< "$files"

  [ -z "$missing" ] && return 0
  if [ -n "$newplan" ] && [ -z "$(echo "$allowed" | tr -d '[:space:]')" ]; then
    echo "Blocked$label: commit the accepted plan ($newplan ) on its own, before any code." >&2
    return 1
  fi
  cat >&2 <<MSG
Blocked$label: these files are not in the active plan ($active ):
$missing
If this is a departure from the plan, record it in the same commit: add a row to
"Departures from the plan" naming each file in backticks and saying why, stage plan.md, and commit again.
If the change doesn't belong to this slice, leave it out of this commit.
MSG
  return 1
}

if [ "$1" = --range ]; then
  git rev-parse -q --verify "$2^{commit}" >/dev/null || { echo "plan-sync: unknown base '$2'" >&2; exit 2; }
  status=0
  for c in $(git rev-list --reverse --no-merges "$2..HEAD"); do
    check "$c^" "$c" "$(git diff-tree --no-commit-id --name-only -r "$c")" " in $(git log -1 --format='%h %s' "$c")" || status=1
  done
  exit $status
fi

HEAD_REV=HEAD
git rev-parse -q --verify HEAD >/dev/null || HEAD_REV=NONE
check "$HEAD_REV" INDEX "$(git diff --cached --name-only)" "" || exit 1
exit 0

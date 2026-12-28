#!/bin/bash
# Files that must never change once they are on the main branch.
# The Claude Code hook protect-files.sh stops Claude early. This repeats the rule for every commit and PR.
#
#   protected-paths.sh --staged        the commit being made (git pre-commit)
#   protected-paths.sh --range <base>  a branch since <base> (CI)
MAIN="${PROTECTED_MAIN:-origin/main}"
cd "$(git rev-parse --show-toplevel)" || exit 2
git rev-parse -q --verify "$MAIN^{commit}" >/dev/null || MAIN=main
git rev-parse -q --verify "$MAIN^{commit}" >/dev/null || exit 0   # nothing is on main yet

case "$1" in
  --staged) CHANGES=$(git diff --cached --name-status --no-renames) ;;
  --range)  CHANGES=$(git diff --name-status --no-renames "$2"...HEAD) ;;
  *) echo "usage: protected-paths.sh --staged | --range <base>" >&2; exit 2 ;;
esac

BAD=""
while IFS=$'\t' read -r st f; do
  case "$st" in M*|D*) ;; *) continue ;; esac
  case "/$f" in
    */migrations/*)   # Add your own never-edit paths here
      git cat-file -e "$MAIN:$f" 2>/dev/null && BAD="$BAD  - $f (a migration already on main: add a new one)
" ;;
  esac
done <<< "$CHANGES"

[ -z "$BAD" ] && exit 0
printf 'Blocked: these files must not change once they are on main:\n%s' "$BAD" >&2
exit 1

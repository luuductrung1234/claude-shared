#!/bin/bash
# PreToolUse hook for Bash. Exit 2 blocks the command and tells Claude why.
# Command text can be written many ways, so this is a second layer behind credentials,
# git hooks, CI and branch rules. It catches the common forms early, with a clear reason.
CMD=$(jq -er '.tool_input.command // ""') || {
  echo "Blocked: can't read hook input (is jq installed?)" >&2; exit 2; }
ROOT=$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel 2>/dev/null)

block() { echo "Blocked: $1" >&2; exit 2; }
has() { printf '%s' "$CMD" | grep -Eq -- "$1"; }
W='(^|[^[:alnum:]_.-])'   # start of a word
E='([^[:alnum:]_-]|$)'    # end of a word

# Check each command on its own, with quoted text (such as a commit message) removed,
# so "git commit -m 'push to main'" or "... | tail -n 5" doesn't trip a rule.
SEGMENTS=$(printf '%s\n' "$CMD" \
  | sed -E "s/\"([^\"\\\\]|\\\\.)*\"/\"\"/g; s/'[^']*'/''/g" \
  | awk '{ gsub(/&&|\|\||;|\|/, "\n"); print }')
seg_has() { printf '%s' "$SEG" | grep -Eq -- "$1"; }
# The git subcommand of a segment, skipping options such as -C dir and -c key=value
git_sub() {
  printf '%s' "$SEG" | grep -oE "${W}git([[:space:]]+-[cC][[:space:]]*[^[:space:]]+)*[[:space:]]+[a-z-]+" \
    | head -n 1 | awk '{print $NF}'
}

# 1. Git: keep the git hooks on, and main protected
if has 'core\.hooksPath' && ! has 'core\.hooksPath[= ]+\.githooks([[:space:]]|$)'; then
  block "the git hooks path is part of the guardrails. Only 'git config core.hooksPath .githooks' is allowed."
fi
while IFS= read -r SEG; do
  SUB=$(git_sub)
  case "$SUB" in
    commit|push|merge|rebase|am|cherry-pick)
      seg_has '--no-verify' && block "--no-verify skips the git hooks that keep the plan, secrets and checks in step. Fix what the hook reports instead." ;;
  esac
  case "$SUB" in
    commit)
      seg_has '[[:space:]]-[[:alpha:]]*n[[:alpha:]]*([[:space:]]|$)' \
        && block "'git commit -n' skips the git hooks. Fix what the hook reports instead."
      if [ -n "$ROOT" ] && [ -x "$ROOT/.githooks/pre-commit" ] \
         && [ "$(git -C "$ROOT" config core.hooksPath)" != ".githooks" ]; then
        block "the git hooks are off in this clone. Run 'git config core.hooksPath .githooks' (or 'make setup'), then commit."
      fi ;;
    push)
      if seg_has '[[:space:]](--force|-[[:alpha:]]*f[[:alpha:]]*)([[:space:]]|$)' || seg_has '[[:space:]]\+[^[:space:]]'; then
        block "force push rewrites shared history. Use --force-with-lease on your own branch if you must, and never on main."
      fi
      seg_has '[[:space:]:](main|master)([[:space:]]|$)' \
        && block "main changes only through a pull request. Create a branch, push it, and open a PR."
      # "git push" or "git push origin" while on main pushes main
      BRANCH=$(git -C "${ROOT:-.}" branch --show-current 2>/dev/null)
      ARGS=$(printf '%s' "$SEG" | sed -E 's/.*[[:space:]]push([[:space:]]|$)//' | tr ' ' '\n' | grep -c '^[^-]')
      if { [ "$BRANCH" = main ] || [ "$BRANCH" = master ]; } && [ "$ARGS" -le 1 ]; then
        block "you are on $BRANCH, and main changes only through a pull request. Create a branch, push it, and open a PR."
      fi ;;
  esac

  # 2. GitHub CLI: Claude never merges or approves. A person does.
  seg_has "${W}gh[[:space:]]+pr[[:space:]]+merge${E}" && block "a person merges pull requests, after reading the diff."
  if seg_has "${W}gh[[:space:]]+pr[[:space:]]+review${E}" && seg_has '[[:space:]](--approve|-a)([[:space:]]|$)'; then
    block "approval must come from a person, not from Claude."
  fi
done <<< "$SEGMENTS"

# 3. Infrastructure and production change only through CI, started by a person.
#    For a disposable dev environment, add a narrow exception here (docs/AI-NATIVE-SDLC.md, 8.5).
if has "${W}(terraform|tofu|terragrunt)${E}" && has "${W}(apply|destroy|import|taint)${E}" \
  || has "${W}terraform${E}.*${W}state[[:space:]]+(rm|mv|push)${E}" \
  || has "${W}pulumi${E}.*${W}(up|destroy|import)${E}" \
  || has "${W}kubectl${E}.*${W}(apply|create|delete|replace|patch|scale|rollout|drain|edit)${E}" \
  || has "${W}helm${E}.*${W}(install|upgrade|uninstall|rollback)${E}" \
  || has "${W}gh[[:space:]]+workflow[[:space:]]+run${E}.*prod"; then
  block "infrastructure and production change only through CI, started by a person. Prepare the change as a PR, and give the person the command."
fi

# 4. Secrets files and personal credentials stay unread
READER="${W}(cat|less|more|head|tail|bat|grep|rg|awk|sed|cut|strings|xxd|base64|scp|curl)${E}"
NOEX=${CMD//.env.example/}
if printf '%s' "$NOEX" | grep -Eq -- "$READER" \
  && printf '%s' "$NOEX" | grep -Eq -- "(^|[[:space:]/'\"=@])\.env([.][[:alnum:]_-]+)?([[:space:]'\";|&)]|$)|\.aws/credentials|\.ssh/id_|\.netrc|\.npmrc"; then
  block "secrets files are read by people, not Claude. Use .env.example for names, and the secret manager for values."
fi
exit 0

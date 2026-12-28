#!/bin/bash
# Triggers every installed guardrail on purpose: one case that must be blocked, one that must
# pass, and broken input. Run it after setup, after any change to a guardrail, and in CI.
#   scripts/guardrails/test-guardrails.sh      (or: make guardrails)
ROOT=$(git rev-parse --show-toplevel) || exit 1
cd "$ROOT" || exit 1
H=.claude/hooks
FAILFILE=$(mktemp); trap 'rm -f "$FAILFILE"' EXIT   # cases run in pipes, so count failures in a file
# Fake credentials are built at run time, so this file never contains one
FAKE_AWS="AKIA""ABCDEFGHIJKLMNOP"
FAKE_GH="ghp_""abcdefghijklmnopqrstuvwxyz0123456789"

expect() { # expect <0|2|1> <label> <command...> ; stdin is the hook input
  local want=$1 label=$2; shift 2
  "$@" >/dev/null 2>&1; local got=$?
  if [ "$got" = "$want" ]; then echo "  ok    $label"; else echo "  FAIL  $label (exit $got, expected $want)"; echo x >> "$FAILFILE"; fi
}
json() { jq -n --arg k "$1" --arg v "$2" '{tool_input: {($k): $v}}'; }
edit() { jq -n --arg f "$ROOT/$1" --arg c "$2" '{tool_input: {file_path: $f, content: $c}}'; }

echo "Claude Code hooks"
if [ -x $H/protect-files.sh ]; then
  edit src/app.ts 'const x = 1'             | expect 0 "protect-files: normal edit passes" $H/protect-files.sh
  edit .env 'A=1'                          | expect 2 "protect-files: .env is blocked" $H/protect-files.sh
  edit src/k.ts "const k = \"$FAKE_AWS\""   | expect 2 "protect-files: a credential is blocked" $H/protect-files.sh
  echo 'not json'                          | expect 2 "protect-files: broken input fails closed" $H/protect-files.sh
fi
if [ -x $H/test-lock.sh ]; then
  LOCK=.claude/test-lock; HAD=""; [ -e $LOCK ] && HAD=1
  touch $LOCK
  edit tests/a.test.ts 'x'                 | expect 2 "test-lock: test edit blocked while locked" $H/test-lock.sh
  edit src/a.ts 'x'                        | expect 0 "test-lock: code edit passes while locked" $H/test-lock.sh
  [ -z "$HAD" ] && rm -f $LOCK
fi
if [ -x $H/guard-bash.sh ]; then
  # Run outside any repository, so the current branch and this clone's hook setting don't matter
  gb() { local want=$1 label=$2 cmd=$3; json command "$cmd" | (cd / && CLAUDE_PROJECT_DIR=/ expect "$want" "guard-bash: $label" "$ROOT/$H/guard-bash.sh"); }
  gb 0 "git status passes"                              'git status'
  gb 0 "push of a branch, then a PR to main, passes"    'git push -u origin feature/x && gh pr create --base main'
  gb 0 "commit with output piped to tail passes"        'git commit -m x 2>&1 | tail -n 5'
  gb 0 "commit message mentioning main passes"          'git commit -m "block push to main"'
  gb 2 "--no-verify is blocked"                         'git commit --no-verify -m x'
  gb 2 "commit -n is blocked"                           'git commit -nm x'
  gb 2 "turning hooks off is blocked"                   'git config core.hooksPath /dev/null'
  gb 2 "force push is blocked"                          'git push --force origin x'
  gb 2 "push to main is blocked"                        'git push origin main'
  gb 2 "gh pr merge is blocked"                         'gh pr merge 12 --squash'
  gb 2 "gh pr review --approve is blocked"              'gh pr review 12 --approve'
  gb 2 "terraform apply is blocked"                     'terraform -chdir=infra apply'
  gb 2 "kubectl delete is blocked"                      'kubectl --context prod delete pod x'
  gb 2 "reading .env is blocked"                        'cat .env'
  gb 0 "reading .env.example passes"                    'cat .env.example'
  echo 'not json' | (cd / && CLAUDE_PROJECT_DIR=/ expect 2 "guard-bash: broken input fails closed" "$ROOT/$H/guard-bash.sh")
fi
if [ -x $H/no-agent-approval.sh ]; then
  json event APPROVE         | expect 2 "no-agent-approval: approval is blocked" $H/no-agent-approval.sh
  json event COMMENT         | expect 0 "no-agent-approval: comment passes" $H/no-agent-approval.sh
  echo 'not json'            | expect 2 "no-agent-approval: broken input fails closed" $H/no-agent-approval.sh
fi

echo "Git hooks and shared checks (in a scratch repository)"
if [ -x scripts/guardrails/plan-sync.sh ] && [ -x .githooks/pre-commit ]; then
  T=$(mktemp -d); trap 'rm -rf "$T" "$FAILFILE"' EXIT
  (
    set -e
    cd "$T"; git init -q; git config user.email t@example.com; git config user.name test
    git config commit.gpgsign false
    mkdir -p scripts/guardrails .githooks docs/specs/001-x src/a src/b
    cp "$ROOT"/scripts/guardrails/*.sh scripts/guardrails/; cp "$ROOT"/.githooks/pre-commit .githooks/
    printf '# plan\n### S1 Thing\n- Files: `src/a/one.ts`, `src/b/`\n- Status: In progress\n\n## Departures from the plan\n| Date | Slice | What changed | Why |\n|---|---|---|---|\n' > docs/specs/001-x/plan.md
    git add -A; git commit -qm plan
    git config core.hooksPath .githooks
  ) >/dev/null 2>&1 || { echo "  FAIL  could not build the scratch repository"; echo x >> "$FAILFILE"; }
  G="git -C $T"
  c() { $G add -A >/dev/null 2>&1; $G commit -qm "$1" >/dev/null 2>&1; }
  echo x > "$T/src/a/one.ts"; echo y > "$T/src/b/two.ts"
  expect 0 "pre-commit: planned files pass" c planned
  echo z > "$T/src/cache.ts"
  expect 1 "pre-commit: unplanned file is blocked" c unplanned
  echo '| today | S1 | Added `src/cache.ts` | rate limit |' >> "$T/docs/specs/001-x/plan.md"
  expect 0 "pre-commit: unplanned file with a recorded departure passes" c departure
  echo "k = \"$FAKE_GH\"" > "$T/src/b/conf.ts"
  expect 1 "pre-commit: a credential is blocked" c secret
  $G reset -q --hard
  BASE=$($G rev-list --max-parents=0 HEAD)
  ( cd "$T" && scripts/guardrails/plan-sync.sh --range "$BASE" ) >/dev/null 2>&1; r=$?
  if [ $r = 0 ]; then echo "  ok    plan-sync --range: the branch passes in CI"; else echo "  FAIL  plan-sync --range on a clean branch"; echo x >> "$FAILFILE"; fi
  echo w > "$T/src/other.ts"; $G add -A; $G -c core.hooksPath=/dev/null commit -qm sneaky
  ( cd "$T" && scripts/guardrails/plan-sync.sh --range "$BASE" ) >/dev/null 2>&1; r=$?
  if [ $r = 1 ]; then echo "  ok    plan-sync --range: CI catches a commit made with hooks off"; else echo "  FAIL  plan-sync --range missed a bypassed commit"; echo x >> "$FAILFILE"; fi
else
  echo "  skip  scripts/guardrails or .githooks not installed"
fi

echo
FAILS=$(wc -l < "$FAILFILE" | tr -d ' ')
if [ "$FAILS" = 0 ]; then echo "All guardrails behaved as expected."; else echo "$FAILS guardrail checks failed."; exit 1; fi

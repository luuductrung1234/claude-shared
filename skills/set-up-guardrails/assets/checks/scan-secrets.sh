#!/bin/bash
# Finds obvious credentials in the lines a change adds. Prints file names, never the value.
# A full scanner (gitleaks, trufflehog) in `make security` goes deeper. This one needs only git and grep.
#
#   scan-secrets.sh --staged        the commit being made (git pre-commit)
#   scan-secrets.sh --range <base>  everything a branch adds since <base> (CI)
#   scan-secrets.sh --stdin         text on stdin (Claude Code edit hook)
#
# A line that must keep a fake credential, such as a test fixture, can end with: secret-scan:allow
# Keep PATTERN in step with protect-files.sh.
PATTERN='AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50,}|sk-ant-[A-Za-z0-9_-]{20,}|sk_live_[0-9A-Za-z]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----'

if [ "$1" = --stdin ]; then
  if grep -E -e "$PATTERN" | grep -vq 'secret-scan:allow'; then exit 1; fi
  exit 0
fi

cd "$(git rev-parse --show-toplevel)" || exit 2
case "$1" in
  --staged) DIFF=$(git diff --cached -U0 --no-color --no-ext-diff) ;;
  --range)
    git rev-parse -q --verify "$2^{commit}" >/dev/null || { echo "scan-secrets: unknown base '$2'" >&2; exit 2; }
    DIFF=$(git diff -U0 --no-color --no-ext-diff "$2"...HEAD) ;;
  *) echo "usage: scan-secrets.sh --staged | --range <base> | --stdin" >&2; exit 2 ;;
esac

# "file<TAB>added line" for each added line, then match with grep (portable across awk versions)
HITS=$(printf '%s\n' "$DIFF" \
  | awk '/^\+\+\+ /{f=substr($0,7); next} /^\+/{print f "\t" substr($0,2)}' \
  | grep -E -e "$PATTERN" | grep -v 'secret-scan:allow' | cut -f1 | sort -u)

[ -z "$HITS" ] && exit 0
echo "Blocked: these files add something that looks like a real credential:" >&2
printf '%s\n' "$HITS" | sed 's/^/  - /' >&2
echo "Move it to the secret manager and reference it by name. If it is a fake value for a test, end the line with: secret-scan:allow" >&2
exit 1

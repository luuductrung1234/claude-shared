---
name: fix-bug
description: Fix a bug by first reproducing it in a failing test, then changing the code without touching that test. Use for any defect report, regression or incident fix.
argument-hint: "[what goes wrong, or issue link]"
---

# Fix a bug

Bug: $ARGUMENTS

1. **Understand it.** Expected behaviour, actual behaviour, how to reproduce it, since when. Ask only for what you can't find. Check whether a spec defines the behaviour. If the spec itself is wrong, use `/change-requirement` instead.
2. **Find the root cause** before changing anything. Say what you believe and the evidence. "Adding a null check stops the crash" isn't a cause.
3. **Write a test that reproduces it.** Run it and show that it fails **for the expected reason**, not because of a typo or a missing import.
4. **Commit only that test**, on a branch, and note the commit SHA. If you may not commit, ask.
5. **Lock the tests:** create `.claude/test-lock`. With the `test-lock` hook installed, your edits to tests are now blocked. Without it, the rule still applies.
6. **Fix the cause** with the smallest change. Run the new test and `make check` until both pass. If the test turns out to be wrong, stop and explain. Don't work around the lock or remove it to change the test.
7. **Prove the test wasn't changed.** Run `git diff <test commit> -- tests` (and any other test locations). It must be empty. Show it.
8. **Unlock:** remove `.claude/test-lock`. Now add tests for the same mistake in similar places, if there are any.
9. **Report:** cause, fix, evidence, and why the existing checks missed it.

Then suggest one prevention, only if it fits:

| Why it was missed | Suggest |
|---|---|
| Claude repeated a known mistake | A line in `CLAUDE.md` |
| A rule was broken | A hook or CI check |
| It reached production | A postmortem with `/diagnose-incident`, and an eval with `/set-up-evals add` |
| The reviewer missed it | A line in `REVIEW.md` |

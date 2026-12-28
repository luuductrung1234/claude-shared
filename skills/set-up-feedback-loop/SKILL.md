---
name: set-up-feedback-loop
description: Give Claude one-command checks it can run on its own work - tests, build, screenshots - plus the CI that repeats them.
disable-model-invocation: true
---

# Set up the feedback loop

Goal: Claude can tell whether its own work is right before a person looks at it.

## Steps

1. **Wrap each check in one command** that exits non-zero on failure. Adapt [assets/Makefile](assets/Makefile). You, Claude, hooks and CI all use the same names. On Windows without WSL, use the same names in npm scripts or `just`.
   - `make setup` depends on `make hooks`, which turns on the git hooks in each clone
   - `make format FILES=...` formats and lint-fixes only the files given. The edit hook calls it after each change
2. **Make `make check` fast**, ideally under a minute: format, lint, types and unit tests. Slow tests go in `make test` and `make e2e`.
3. **List each command in `CLAUDE.md`** with an example of healthy output, so Claude recognises success.
4. **Make verification part of done.** Add to `CLAUDE.md`: "Before reporting done, run the checks and show the output."
5. **For UI work, let Claude see the result.** Connect a browser or screenshot tool. The loop is: build, screenshot, compare with the mockup, adjust. Two or three rounds is normal.
6. **Add traceability.** Copy [assets/check_trace.py](assets/check_trace.py) to `scripts/`. It fails when an implemented acceptance criterion has no test, or a test cites one that doesn't exist.
7. **Repeat it all in CI.** Adapt [assets/ci.yml](assets/ci.yml). Once it passes on main, add its checks to the required checks in `.github/rulesets/main.json` (from `/set-up-guardrails` part D).
8. **Protect the loop.** During a bug fix, Claude must not edit the tests that judge it. `/set-up-guardrails` installs that hook and `/fix-bug` uses it.

## Prove it works

Don't report success from reading the files. Do these and show the output:

- Run every command from a clean clone.
- Break one line of code on purpose. `make check` must fail, and you must be able to say why from its output. Restore it.
- Open a small PR and confirm CI blocks a failing one.

If the project has no tests, don't try to cover everything. Write tests for the one journey that must never break, then add tests with each change.

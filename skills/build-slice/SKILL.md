---
name: build-slice
description: Build one slice of an accepted plan, tests first, and prove it works.
argument-hint: "[feature folder] [slice]"
disable-model-invocation: true
---

# Build a slice

Build slice `$1` of `docs/specs/$0`. Current branch: !`git branch --show-current`

## 1. Check the start

Read `spec.md`, `plan.md`, any `design.md`, and the policy skills that apply. **Stop and say so if:**

- the folder or slice is missing from your request
- the spec isn't `Approved`, or the plan isn't accepted
- we are on the main branch (offer to create one)
- `make check` already fails before you start

## 2. Build

Set the slice's status to `In progress` in `plan.md` and commit that on its own. From then on, the git hook checks every commit against the plan.

If `.github/workflows/sync-issues.yml` exists, offer to push the branch and open a **draft** PR with `Spec:` and `Slice:` filled in. That is what shows the slice as In progress on the board.

1. Write the tests from the slice's acceptance criteria first. Cite the IDs. Run them, and show that each fails for the expected reason.
2. Implement the smallest change that makes them pass. Run the checks as you go and fix what they find.
3. For UI: build, screenshot, compare with the mockup, adjust. Cover every state in the spec.
4. Commit after each green step.

**Stay honest:**

- Stay inside the slice. Note other problems you find, but don't fix them here.
- Never delete, skip or loosen a test to get to green. If a test is wrong, stop and explain.
- If you depart from the plan, update "Departures from the plan" in `plan.md` in the same commit. The pre-commit hook blocks the commit until you do. Never skip it with `--no-verify`.
- If the **spec** is wrong, stop. That is the person's decision, through `/change-requirement`.
- After two failed attempts at the same problem, stop, and say what you tried and what you now believe.

## 3. Prove it

1. Run `make check`, `make test`, and the slice's own proof command.
2. Run `/verify`, or ask the `verifier` subagent if the project has one, to use the running app. Tests alone don't show that the feature works.
3. Ask the `spec-reviewer` subagent, or a fresh subagent, to compare the diff with the spec. Give it the changed files. High-risk: also `security-auditor`.
4. Fix what is right, then repeat step 1.

Set the slice's status to `Done` in `plan.md` in the last commit. If this was the last slice, set the spec to `Implemented` and run `make trace`.

Finish with a table of criterion, test and result, the real command output, and anything you are unsure about.
Don't push or open a PR unless asked. The person reads the diff, then runs `/code-review` and `/security-review`, or `/ship`. After the merge, `/release` takes it to production.

## How much freedom to give

Auto mode suits routine slices once four things exist: a trimmed `CLAUDE.md`, policy skills, blocking hooks, and tests that run with one command. Without them, or on high-risk work, the person should watch more closely.

Before the person leaves you running alone, go through "Before you leave Claude running" in `docs/AI-NATIVE-SDLC.md` with them, and say which answers are missing. `/goal` can hold a long run to a finish line, such as "make check passes and every criterion in S2 has a passing test".

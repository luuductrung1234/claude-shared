---
name: split-work
description: Split a plan into independent pieces that run in parallel sessions, each in its own worktree, and install the shared subagents.
argument-hint: "[feature folder]"
disable-model-invocation: true
---

# Split work into parallel sessions

Feature: $ARGUMENTS

**Before starting:** `CLAUDE.md` and a working `make check` must exist. Otherwise each session needs constant attention and nothing is saved.

## 1. Split

1. Read `plan.md`. List the files each remaining slice touches, including shared ones: routes, schema, dependency files, translations, generated types.
2. Group slices that share files into one session, in order. Only truly separate groups run in parallel.
3. Show a table: session, slices, files, depends on. If only one group results, say so and stop. Working in sequence is the right answer.
4. If a shared contract links two groups, such as an API schema, build and merge that first.

## 2. Start

Give the person one command per group, to run in separate terminals:

```bash
claude --worktree s2-send-invite
claude --worktree s3-accept-invite
```

Then in each session: `/build-slice <feature folder> <slice>`.

- Start with two or three. The limit is how much one person can review properly, not how many can run.
- A worktree is a fresh checkout. List needed ignored files, such as `.env`, in `.worktreeinclude`, and run `make setup` in each. Give each session its own port and database.
- Allow safe commands in `.claude/settings.json`, so sessions don't stop to ask.
- Merge one at a time. After each merge, the others update from main and rerun their checks.
- For one mechanical change across many files, `/batch` does the splitting for you.

## 3. Turn repeated jobs into subagents

Copy the ones the project needs from `assets/` to `.claude/agents/` and commit them:

| Subagent | Job | Changes files? |
|---|---|---|
| [verifier](assets/verifier.md) | Uses the running app and reports what happened | No |
| [spec-reviewer](assets/spec-reviewer.md) | Compares the change with its spec | No |
| [security-auditor](assets/security-auditor.md) | Audits high-risk changes | No |
| [researcher](assets/researcher.md) | Explores the code and returns a short answer | No |

`/simplify` already covers the clean-up role. Add another subagent only when the same job has come up three times. A subagent gives you fresh eyes or parallel work. It isn't smarter than the main session.

---
name: set-up-claude-md
description: Create, trim or correct CLAUDE.md so every session starts with the facts Claude can't get from the code.
disable-model-invocation: true
---

# Set up CLAUDE.md

Goal: under one page, holding what a new teammate needs on day one. Every line is read in every session, so each must earn its place.

## Create or trim

1. If there is no `CLAUDE.md`, ask the person to run `/init`, or draft one from the code yourself.
2. Interview the person who knows the code best: What trips up newcomers? What must never be done here? What was decided but isn't written down?
3. Keep a line only if Claude couldn't find it by reading the code, or would waste time finding it every session. Cut the rest.
4. Use this structure:

   ```markdown
   # Commands
   - Setup: make setup
   - Fast check, run before finishing: make check   (healthy: "42 passed, 0 failed")
   - One test file: <exact command>

   # Workflow
   - Profile: docs/sdlc-profile.md. Process: docs/AI-NATIVE-SDLC.md
   - Feature files: docs/specs/NNN-name/. If the spec and code conflict, stop and ask.
   - Cite acceptance criteria (AC-001-02-1) in tests.
   - Before reporting done, run the checks and show the output.

   # Conventions
   # Architecture
   # Things Claude gets wrong
   ```

5. Run every command you list and confirm it works.
6. Commit it at the repository root, so changes are reviewed like code. Personal preferences go in `CLAUDE.local.md`, ignored by Git.

## Correct it over time

When Claude makes the same mistake **twice**, or review flags the same thing twice, fix the cause in the right place:

| The rule is | Put it in |
|---|---|
| A fact every session needs | `CLAUDE.md` |
| Only relevant in one folder | `.claude/rules/<area>.md` with a `paths:` filter |
| A procedure or a policy | A skill (`/set-up-policy-skill`) |
| Never allowed to fail | A hook, permission or CI check (`/set-up-guardrails`) |

Remove a line for each one you add once the file nears a page. `/doctor prompt-audit` finds stale or conflicting lines.
If the project has evals, run them before merging a change to this file.

---
name: set-up-guardrails
description: Install hooks and permissions that enforce rules with no exceptions, both while building and before releases.
disable-model-invocation: true
---

# Set up guardrails

Skills and `CLAUDE.md` advise. Guardrails enforce. Keep the set small, because each one will sometimes fire wrongly and someone must maintain it.

Read `docs/sdlc-profile.md` for the level and the approvers.

## Part A: while building

These run on every edit, so keep them fast and limited to the changed file. They block or fix, and never ask. A question here would stop every parallel session.

1. **List the rules with zero exceptions.** Ask the person, and suggest: secrets files, generated code, migrations already on main, credentials in code.
2. **Copy the hooks you need** from `assets/` to `.claude/hooks/`, adapt them, and run `chmod +x .claude/hooks/*.sh`. They need `jq` and `git`.

   | File | Event | Does |
   |---|---|---|
   | [protect-files.sh](assets/protect-files.sh) | Before edit | Blocks protected paths and obvious credentials |
   | [test-lock.sh](assets/test-lock.sh) | Before edit | Blocks test edits while `/fix-bug` holds the lock |
   | [check-on-stop.sh](assets/check-on-stop.sh) | When Claude finishes | Sends Claude back if `make check` fails |

3. **Add a formatter hook** after edits, using the project's formatter on the changed file only.
4. **Merge [assets/settings.json](assets/settings.json)** into `.claude/settings.json`. Never overwrite existing settings. Add `.claude/test-lock` to `.gitignore`.
5. **Repeat hard rules in CI.** Edit hooks don't see files changed by shell commands.
6. **Turn on `/sandbox`** where the platform supports it.

## Part B: before a release or other hard-to-undo action

1. **List the human approvals that must survive:** production release, destructive migration, infrastructure apply, access changes. For each, name the approver from the profile.
2. **Choose the control for each:**

   | Situation | Control |
   |---|---|
   | Solo, deploys by pipeline | Claude has no production credentials. The person starts the production pipeline |
   | The person in the session approves | Hook that answers `ask` |
   | Someone else approves | Hook that blocks until their recorded approval is found |
   | Regulated, or engineers must not switch it off | The same hook in managed settings, set by an admin |

3. **If Claude deploys through MCP tools,** adapt [assets/release-gate.sh](assets/release-gate.sh). It allows dev, asks for staging, and refuses production unless your own approval check confirms that exact version. Register it with the snippet at the top of the file.
4. **Explain every block.** The message must say why, and how to get approval.
5. **Fail closed.** If the gate errors, the action must not run. Use `"onFailure": "block"` on Claude Code 2.1.295 or later.

The strongest control is a credential Claude doesn't have. Command rules match text, so `terraform -chdir=infra apply` slips past a rule for `terraform apply`.

## Prove it works

Trigger every guardrail on purpose and show the result: one case that must be blocked, one that must pass, and one with broken input. Check that the block message reached you.
Record the guardrails in the "Plays in use" table of the profile.

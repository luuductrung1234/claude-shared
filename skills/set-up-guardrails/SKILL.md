---
name: set-up-guardrails
description: Install the guardrail harness - Claude Code hooks and permissions, git hooks, CI checks, branch rules and, for Controlled projects, managed settings - so rules with no exceptions hold while building, at commit, at merge and before releases.
disable-model-invocation: true
---

# Set up guardrails

Skills and `CLAUDE.md` advise. Guardrails enforce. Keep the set small, because each one will sometimes fire wrongly and someone must maintain it.

Read `docs/sdlc-profile.md` for the level, the approvers and the code host.

## How the layers fit

Each rule sits at the earliest layer that can see it, with a backstop at a layer that can't be skipped.

| Layer | Runs | Sees | Can be skipped by | Assets |
|---|---|---|---|---|
| Claude Code hooks and permissions | On each action Claude takes | Claude's edits, commands and MCP calls | People, and a session started in a subfolder | `claude-hooks/`, `settings.json` |
| Git hooks | On each commit and push, by anyone | The final commit | `--no-verify`, or a clone without `make setup` | `git-hooks/`, `checks/` |
| CI | On each PR and merge | The whole branch | A PR that edits the workflow or the check scripts it runs. Code-owner review closes this gap | `ci/guardrails.yml` |
| Branch rules and code owners | On merge | Who approves what | Repository admins | `github/` |
| Managed settings | On each Claude session on the machine | Everything Claude does | Only the admin who sets them | `managed-settings.json` |
| Credentials | Always | Everything | Nothing | Section 8.5 of `docs/AI-NATIVE-SDLC.md` |

Claude Code's `guard-bash.sh` blocks `--no-verify` and hooks being turned off. CI repeats the git hooks for everyone else.

**Before starting**

- `jq` and `git` must be installed. Without `jq` the hooks fail closed and block every edit.
- Look for another hook manager: `.husky/`, `lefthook.yml`, `.pre-commit-config.yaml`, or an existing `core.hooksPath`. If there is one, keep it and call `scripts/guardrails/*.sh` from its pre-commit, instead of installing `.githooks/`.
- Copy files with `cp -L`, so the project gets real files. If `.claude/` itself is a link into a shared folder such as `claude-shared`, stop and say so. Hooks and settings must be committed files of this repository, or you would change every project that shares the folder.

## Part A: while building (Claude Code)

These run on every action, so keep them fast and limited to what changed. They block or fix, and never ask. A question here would stop every parallel session.

1. **List the rules with zero exceptions.** Ask the person, and suggest: secrets files, generated code, migrations already on main, credentials in code.
2. **Copy the hooks** from `assets/claude-hooks/` to `.claude/hooks/`, adapt them, and run `chmod +x .claude/hooks/*.sh`.

   | File | Event | Does |
   |---|---|---|
   | [session-start.sh](assets/claude-hooks/session-start.sh) | Session start | Warns if `jq` is missing, git hooks are off, or you're on main. Names the slice in progress |
   | [protect-files.sh](assets/claude-hooks/protect-files.sh) | Before edit | Blocks secrets files, generated code, migrations on main, and obvious credentials |
   | [test-lock.sh](assets/claude-hooks/test-lock.sh) | Before edit | Blocks test edits while `/fix-bug` holds the lock |
   | [guard-bash.sh](assets/claude-hooks/guard-bash.sh) | Before a shell command | Blocks skipping or turning off git hooks, force push, push to main, `gh pr merge`, approving a PR, infrastructure apply or destroy, and reading secrets files |
   | [no-agent-approval.sh](assets/claude-hooks/no-agent-approval.sh) | Before a GitHub MCP review | Blocks approving a pull request through MCP |
   | [format-on-edit.sh](assets/claude-hooks/format-on-edit.sh) | After edit | Runs `make format FILES=<the file>` and shows what is left |
   | [check-on-stop.sh](assets/claude-hooks/check-on-stop.sh) | When Claude finishes | Sends Claude back if `make check` fails |

   `format-on-edit` and `check-on-stop` wait quietly until `make format` and `make check` are set up.
3. **Merge [assets/settings.json](assets/settings.json)** into `.claude/settings.json`. Never overwrite existing settings. It registers the hooks and adds three kinds of permission rule:
   - **Allow:** the safe `make` commands
   - **Deny:** reading secrets files, merging PRs, deploying, applying infrastructure, and GitHub MCP tools that write straight to a branch, because those skip every local check
   - **Ask:** editing the harness itself, so Claude can't turn off its own guardrails without the person seeing it

   Add the ask rules last, after the files are in place. Add `.claude/test-lock` to `.gitignore`.
4. **Turn on `/sandbox`** where the platform supports it.

## Part B: before a release or other hard-to-undo action

1. **List the human approvals that must survive:** production release, destructive migration, infrastructure apply, access changes. For each, name the approver from the profile.
2. **Choose the control for each:**

   | Situation | Control |
   |---|---|
   | Solo, deploys by pipeline | Claude has no production credentials. The person starts the production pipeline |
   | The person in the session approves | Hook that answers `ask` |
   | Someone else approves | Hook that blocks until their recorded approval is found |
   | Regulated, or engineers must not switch it off | The same hook in managed settings, set by an admin (Part E) |

3. **If Claude deploys through MCP tools,** adapt [assets/claude-hooks/release-gate.sh](assets/claude-hooks/release-gate.sh). It allows dev, asks for staging, and refuses production unless your own approval check confirms that exact version. Register it with the snippet at the top of the file.
4. **Explain every block.** The message must say why, and how to get approval.
5. **Fail closed.** If the gate errors, the action must not run. Use `"onFailure": "block"` on Claude Code 2.1.295 or later.

The strongest control is a credential Claude doesn't have. Command rules match text, so `terraform -chdir=infra apply` slips past a rule for `terraform apply`. `guard-bash.sh` catches that form, but treat it as a second layer.

## Part C: at commit and push (git hooks)

These run for people and Claude alike, and see the final commit, including `git commit -a`.

1. **Copy the checks** from `assets/checks/` to `scripts/guardrails/`, and the hooks from `assets/git-hooks/` to `.githooks/`. Run `chmod +x` on both.

   | File | Called by | Does |
   |---|---|---|
   | [scan-secrets.sh](assets/checks/scan-secrets.sh) | pre-commit, CI | Blocks added lines that look like real credentials |
   | [protected-paths.sh](assets/checks/protected-paths.sh) | pre-commit, CI | Blocks changes to migrations already on main. Add your own never-edit paths |
   | [plan-sync.sh](assets/checks/plan-sync.sh) | pre-commit, CI | While a slice is `In progress`, blocks code files the plan doesn't name, unless the same commit records them under "Departures from the plan" |
   | [pre-commit](assets/git-hooks/pre-commit) | git | Runs the three checks above |
   | [pre-push](assets/git-hooks/pre-push) | git | Blocks pushing to main, and runs `make check` once it is set up |
   | [test-guardrails.sh](assets/checks/test-guardrails.sh) | You, `/get-started`, CI | Triggers every installed guardrail on purpose |

2. **Turn them on:** `git config core.hooksPath .githooks`. Every clone needs this once, so the `hooks` target in the Makefile does it and `make setup` depends on it. `session-start.sh` reminds anyone who forgot.
3. **`plan-sync` needs exact paths.** `plan.md` lists each slice's files as repo-relative paths in backticks, with `/` at the end for a whole folder. `/write-plan` writes them that way, and `/build-slice` sets the slice to `In progress` before the code and `Done` at the end.

## Part D: on the server (CI and branch rules)

This is the layer nobody can skip. The assets are for GitHub. For another code host, write the same checks in its CI and the same rules in its branch settings.

1. **Add [assets/ci/guardrails.yml](assets/ci/guardrails.yml)** to `.github/workflows/`. It runs the secret scan, the protected paths, the plan check for each commit of a PR, and `test-guardrails.sh`. It works before the project has tests, so you can require it at once.
2. **Add [assets/github/CODEOWNERS](assets/github/CODEOWNERS)** to `.github/`. Fill in the owner of the harness and of each sensitive area in the profile.
3. **Protect main with [assets/github/ruleset.json](assets/github/ruleset.json).** Save it as `.github/rulesets/main.json`, so the rules are reviewed like code. It blocks deletion and force push, requires a PR and requires the `guardrails` check. Adjust it to the level:

   | Level | Change |
   |---|---|
   | Light, solo | As it is. No approval is required, because nobody else could give it |
   | Standard, two or more people | `required_approving_review_count: 1`, `require_last_push_approval: true` |
   | Controlled | Also `require_code_owner_review: true` |

   Add `check`, `test` and `security` from the CI workflow to the required checks once they pass on main. Requiring them earlier blocks every PR.
4. **Apply it only after the person agrees.** It changes the repository for everyone. Show the file, then run:

   ```bash
   gh api -X POST "repos/{owner}/{repo}/rulesets" --input .github/rulesets/main.json
   ```

   To change it later, find its ID with `gh api repos/{owner}/{repo}/rulesets` and use `-X PUT .../rulesets/<id>`.

   On a private repository, GitHub offers rulesets and classic branch protection only with a paid plan. If GitHub refuses, say plainly that nothing on the server blocks a merge. The checks still run and report, but can't stop it. Record the gap in the profile.

## Part E: across the organisation (Controlled)

Project settings can be edited by anyone who can edit the repository. For rules engineers must not be able to switch off, an admin deploys managed settings to each machine, through MDM or the admin console.

1. **Draft from [assets/managed-settings.json](assets/managed-settings.json)** with the person and their admin. It turns off bypass mode, denies secrets and branch-writing tools, turns on the sandbox with a network allowlist, keeps credentials from sandboxed commands, allows only approved MCP servers, sets a minimum Claude Code version, and sends telemetry to the organisation's collector. Telemetry settings only take effect here or in user settings, never in project settings.
2. **Hooks in managed settings** point to scripts installed on the machine, not in the repository. The example uses the macOS folder. On Linux the folder is `/etc/claude-code/`, and on Windows `C:\Program Files\ClaudeCode\`.
3. **Don't add `allowManagedHooksOnly`** unless every project hook is also defined in the managed file. It turns off the project's own hooks.
4. Writing the file on a machine is the admin's job. Never do it from a session.

## Prove it works

1. Run `scripts/guardrails/test-guardrails.sh` (or `make guardrails`) and show the output. Every line must say `ok`.
2. Make one real commit with a file the active plan doesn't name, and show the block. Then show it passing once the departure is recorded.
3. After Part D, open a small test PR and confirm the `guardrails` check runs and is required. Close it afterwards.

Record each layer and the date in the "Harness" table of the profile.

## Limits to know

- **Project settings load from the folder Claude starts in.** Start Claude Code at the repository root. In a subfolder, the project hooks and permissions don't load, and only the git hooks, CI and branch rules hold.
- **Edit hooks don't see files changed by shell commands.** The git hooks and CI do.
- **Command rules and `guard-bash.sh` match text.** A command written differently can get past them. Credentials and branch rules can't be talked around.
- **`plan-sync` checks file names, not approach.** A different approach inside a planned file is for the compliance pass in `REVIEW.md`. So is an earlier commit that quietly widens a slice's `Files:` line, which lets later code pass.
- **Merge commits skip the plan check.** They bring in work already checked on its own branch. The secret scan still runs.
- **The first push of `main` to a new remote is allowed by the git hook.** After that, `main` changes only through PRs. Make that first push before installing the harness, because `guard-bash` stops Claude pushing to `main` at any time.

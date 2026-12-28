---
name: get-started
description: Set up the AI-native workflow for a project. Asks about team, project type and risk, writes a project profile, connects the code host and tracker (GitHub by default), guides the setup of a GitHub project board that CI keeps up to date, and installs the harness - CLAUDE.md, checks, Claude Code hooks, git hooks, CI guardrails, branch rules and PR review - after one approval. Run again when the team or project changes, or to finish an interrupted setup.
disable-model-invocation: true
---

# Get started

Find out what kind of project this is, then set up only as much process as it needs.
The full workflow is in `docs/AI-NATIVE-SDLC.md`.

## 1. Look before asking

If `docs/sdlc-profile.md` exists, this is a re-run: go to step 8.

Read the repository first: README, `CLAUDE.md`, manifests, CI files, infrastructure folders, Git remote,
contributors, tests. Note what you can already answer. Never ask for something you can see. Confirm it instead.

Also check the tools the harness needs, and note what is missing:

- `git`, `jq` and `make` are installed. The hooks need `jq`, and fail closed without it
- The code host, from `git remote -v`. For GitHub, `gh` is installed and `gh auth status` succeeds, and `claude mcp list` for an existing GitHub server
- An existing hook manager: `.husky/`, `lefthook.yml`, `.pre-commit-config.yaml`, or `git config core.hooksPath`
- Existing `.claude/settings.json`, `.mcp.json`, `.github/workflows/`, `CODEOWNERS` and branch rules. They are kept and merged, never overwritten

## 2. Ask the first round

Use the question tool if you have it (at most four questions at a time). Otherwise ask in plain text.

1. **Who works on this?** Just me / 2 to 5 people / 6 to 20 / more than 20 or several teams
2. **What kind of project is it?** Personal or learning / my own product or startup / client or company project / large or regulated organisation
3. **Where is it now?** Only an idea / new repository / existing code, not live / live with users
4. **What is the most sensitive thing it touches?** Nothing sensitive / accounts or personal data / payments, health or legal data / public API or infrastructure others depend on

## 3. Ask the second round

Ask only what is still unknown and matters for their answers:

- **Everyone:** What are you building, for whom, and is there a deadline? Which stack and cloud, or should I recommend one?
- **On GitHub:** Do you want to follow progress in GitHub Issues and a project board? CI keeps them up to date from the repository, so nobody moves cards by hand. Is the board owned by an organisation or a personal account?
- **Team of two or more:** Who accepts intents and specs? Who approves code? Who releases to production? Who owns the harness (`.claude/`, hooks, CI)?
- **Company, client or regulated:** Which rules apply (privacy law, audits, contracts)? Which tool already holds requirements or tickets, and must it stay the official record? Is there an admin who can deploy managed settings?
- **Live system:** How do you deploy and roll back today? What broke most recently?
- **Existing code:** Can one command run the tests? Which areas are risky to touch?

If they don't know, recommend a default and mark it as assumed.

## 4. Choose the level

| Level | Choose when | What it means |
|---|---|---|
| **Light** | Solo or personal, nothing sensitive | Quick lane by default. You approve everything. CI, a feedback loop and short intents |
| **Standard** | Own product, client or company project, or 2 to 20 people | Standard lane by default. Full intent, spec and plan. AI review on every PR. One human approval once there are two people |
| **Controlled** | Regulated or large organisation, or payments, health or critical systems | High-risk lane for sensitive areas. Named approvers, code owners, managed settings, audit trail, evals before config changes |

Sensitivity beats size: one person handling payments is Controlled for the payment parts.
Say which level you chose and why, and let the person change it.

## 5. Propose the setup, then wait

Show what you will set up **now**, in this session, and what comes **later**. List the exact files for each step, and remove what the project already has.

**Now, in this order.** Each step depends on the ones before it.

| Order | Step | Follow | Light | Standard | Controlled |
|---|---|---|---|---|---|
| 0 | New project: repository, remote and first push of `main` | Step 7.0 | If needed | If needed | If needed |
| 1 | Profile and vision | Step 7.1 | Yes | Yes | Yes |
| 2 | Connect the code host and tracker | `platforms/github.md` | Yes | Yes | Yes |
| 3 | `CLAUDE.md` | `set-up-claude-md` | Yes | Yes | Yes |
| 4 | Feedback loop: `Makefile`, CI, traceability | `set-up-feedback-loop` | Yes | Yes | Yes |
| 5 | Guardrails, building: Claude Code hooks and permissions | `set-up-guardrails` part A | Yes | Yes | Yes |
| 6 | Guardrails, commit: git hooks and checks | `set-up-guardrails` part C | Yes | Yes | Yes |
| 7 | Guardrails, server: CI guardrails, `CODEOWNERS`, branch rules | `set-up-guardrails` part D | Without required approval | One approval | Code owners |
| 8 | PR review: `REVIEW.md`, PR template | `set-up-pr-review` | Optional | Yes | Yes |
| 9 | Issues and project board, kept in step by CI | `platforms/github.md` step 5 | If wanted | If the tracker is GitHub Issues | If the tracker is GitHub Issues |
| 10 | Subagents | `split-work` step 3 | `verifier` | Plus `spec-reviewer` | Plus `security-auditor` |
| 11 | Managed settings, drafted for the admin | `set-up-guardrails` part E | No | No | Yes |

**Later, each when its moment comes:**

| Command | When |
|---|---|
| `/capture-intent`, or `/grill-me-to-capture-intent` if the idea is vague | Right after setup, on one real feature |
| `/set-up-policy-skill` | Light: when a rule is broken twice. Standard: confirm the security, API and UX drafts. Controlled: every written policy |
| `/set-up-delivery`, with `set-up-guardrails` part B | Before the first deploy |
| `/set-up-monitoring` | Before real users. Light: uptime and error alerts only |
| `/set-up-evals` | Light: skip until the setup changes often. Standard: after about 20 merged changes. Controlled: before others may change skills |

**Create nothing until the person agrees.** One approval covers the "now" list. Steps that change things outside the repository still need their own yes when you reach them: branch rules, labels, the project board, repository variables, and the first run of the issue sync.

Skip row 9 if the tracker is the official record, or isn't GitHub Issues. If row 9 is chosen but row 8 is not, still add the PR template from `set-up-pr-review`. The sync reads its `Spec:` and `Slice:` lines.

## 6. What needs the person

You can write every file. Only the person can do these, so ask for them at the right step and wait:

- Create and store the GitHub token as `GITHUB_PAT`, then restart Claude Code and approve the `github` server
- Choose the build, test and format commands if you can't tell them from the code
- Agree to apply the branch rules, and to create labels or a project board
- For the project board: give `gh` access to projects, set the Status options, views and access in the web page, and turn off its built-in workflows
- For the board's CI token: create a GitHub App (organisation) or a classic token (personal account), and store it as an Actions secret. This is not `GITHUB_PAT`
- Name the owners in `CODEOWNERS`
- Pass the managed settings draft to their admin

## 7. Set up, after approval

The setup skills can only be started by a person, so read each skill's `SKILL.md` in `.claude/skills/` and follow it here, within the scope above. At each step, show the files you wrote and the proof that the step works, then go on.

0. **Repository and remote, for a new project.** The guardrails protect `main`, so `main` must exist on the remote first.
   - No git repository: offer `git init -b main`.
   - No remote: offer `gh repo create <name> --source . --remote origin`, and ask whether it is private or public. For a private repository, tell them what a free plan can't enforce (step 6 of `platforms/github.md`).
   - `main` not on the remote yet: make a small first commit (README, `.gitignore`), and push `main` with the person's OK. Do this before step 4. Once the guardrails are on, `main` changes only through PRs.
1. **Profile.** Write `docs/sdlc-profile.md` from [assets/sdlc-profile.md](assets/sdlc-profile.md), and `docs/product/vision.md` (users, problem, success measure, what we won't build) if there is none. Every other skill reads the profile, so fill in every field or write "not decided".
2. **Connect the platform.** Follow steps 1 to 4 of [platforms/github.md](platforms/github.md) for GitHub. Its step 5 comes later, once the PR template exists. For another platform, say that no platform file exists yet. Connect what you can with its MCP server or CLI, record it in the "Tools" table, and carry on.
3. **`CLAUDE.md`, then the feedback loop.** If a command can't be decided yet, leave its Makefile target as it is. The hooks wait for it.
4. **Guardrails, parts A, C and D.** Then run `scripts/guardrails/test-guardrails.sh`. Every line must say `ok` before you go on. Apply the branch rules only after the person agrees.
5. **PR review and subagents**, as the level says.
6. **Issues and project board, if chosen.** Follow step 5 of [platforms/github.md](platforms/github.md). Guide the person through it one step at a time, and wait for each one:
   1. Agree who owns what (5.1), then create the `lane:` labels (5.2)
   2. Create the board, then the person sets its Status options, views, workflows and access (5.3)
   3. The person creates the CI token and stores it. Then set `PROJECT_URL` (5.4). Check with `gh variable list` and `gh secret list`, which show names and never a secret's value
   4. Install the two workflows and the script, and run its tests (5.5)
   5. Do the dry run (5.6). The first real run waits until the setup PR is merged, so mark it as waiting in the profile
7. **Controlled only:** draft the managed settings, and give them to the person for their admin.
8. **Prove the whole harness.** From a clean state:
   - `make setup` turns on the git hooks
   - `make check` runs, or says what is still not set up
   - `scripts/guardrails/test-guardrails.sh` passes
   - The `github` MCP server answers one read call
   - The issue sync, if chosen: its tests pass, and the dry run ends without an error
9. **Record it.** Fill in the "Harness", "Tools" and "Plays in use" tables of the profile. Mark anything skipped or waiting for the person.
10. **Commit on a branch, and open the first PR** if the person agrees. Fill in the PR template with `Spec: none`, since setup belongs to no feature. The `guardrails` check should run on it.
11. **After that PR is merged,** if the issue sync was chosen, do its first real run (5.6) and check the result. If the merge happens later, `/get-started` picks this up on the re-run.

If the session gets long, stop after a finished step, record progress in the profile, and tell the person to run `/get-started` again to continue.

Finish by telling the person the **one** command to type next, usually `/capture-intent`. Don't list the "later" commands again.

## 8. On a re-run

1. Show the current profile in a few lines.
2. **If the setup is unfinished,** offer to continue it from the first step not marked done in "Harness" and "Plays in use".
3. Otherwise ask what changed: people, sensitivity, live users, tools.
4. Update the profile, and add a line to its history.
5. Run `scripts/guardrails/test-guardrails.sh`, and report anything that no longer passes.
6. Propose only the differences. Usual changes:

| Change | Do |
|---|---|
| First teammate | Require one approval and the last push approved in the ruleset, fill in `CODEOWNERS`, name an approver for each decision, suggest `/team-onboarding` |
| Growing past five | Code owners per area, review `.claude/` changes like code, consider packaging the skills as a plugin |
| Start following progress in GitHub Issues | Step 5 of `platforms/github.md`, and update "System of record" |
| Now live | `/set-up-monitoring`, tested rollback, runbooks |
| Now sensitive or regulated | Move to Controlled, require code owners, draft managed settings, write policies as skills, review high-risk areas |
| New code host or tracker | Add or follow its file in `platforms/`, update "Tools", and repeat `set-up-guardrails` part D for its CI |

Keep the files, IDs and stages the same. Only approvals and controls change.

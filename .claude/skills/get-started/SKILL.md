---
name: get-started
description: Set up the AI-native workflow for a project. Asks about team, project type and risk, then writes a project profile and a tailored setup plan. Run again when the team or project changes.
disable-model-invocation: true
---

# Get started

Find out what kind of project this is, then set up only as much process as it needs.
The full workflow is in `docs/AI-NATIVE-SDLC.md`.

## 1. Look before asking

If `docs/sdlc-profile.md` exists, this is a re-run: go to step 6.

Read the repository first: README, `CLAUDE.md`, manifests, CI files, infrastructure folders, Git remote,
contributors, tests. Note what you can already answer. Never ask for something you can see. Confirm it instead.

## 2. Ask the first round

Use the question tool if you have it (at most four questions at a time). Otherwise ask in plain text.

1. **Who works on this?** Just me / 2 to 5 people / 6 to 20 / more than 20 or several teams
2. **What kind of project is it?** Personal or learning / my own product or startup / client or company project / large or regulated organisation
3. **Where is it now?** Only an idea / new repository / existing code, not live / live with users
4. **What is the most sensitive thing it touches?** Nothing sensitive / accounts or personal data / payments, health or legal data / public API or infrastructure others depend on

## 3. Ask the second round

Ask only what is still unknown and matters for their answers:

- **Everyone:** What are you building, for whom, and is there a deadline? Which stack and cloud, or should I recommend one?
- **Team of two or more:** Who accepts intents and specs? Who approves code? Who releases to production?
- **Company, client or regulated:** Which rules apply (privacy law, audits, contracts)? Which tool already holds requirements or tickets, and must it stay the official record?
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

List the exact files you would create and the setup skills to run, in this order. Each depends on those before it.

| Order | Command | Light | Standard | Controlled |
|---|---|---|---|---|
| 1 | `/set-up-claude-md` | Now | Now | Now |
| 2 | `/set-up-feedback-loop` | Now | Now | Now |
| 3 | `/set-up-guardrails` | Build guardrails only | Now | Now, with managed settings |
| 4 | `/capture-intent` on one real feature, or `/grill-me-to-capture-intent` if the idea is vague | Now | Now | Now |
| 5 | `/set-up-policy-skill` | When a rule is broken twice | Confirm the security, API and UX drafts | Every written policy |
| 6 | `/set-up-pr-review` | Optional | First week | First week |
| 7 | `/set-up-delivery` | Before the first deploy | Before the first deploy | Before the first deploy |
| 8 | `/set-up-evals` | Skip until setup changes often | After about 20 merged changes | Before others may change skills |
| 9 | `/set-up-monitoring` | Uptime and error alerts only | Before real users | Before real users |

Remove what they already have. **Create nothing until the person agrees.**

After approval, write `docs/sdlc-profile.md` from [assets/sdlc-profile.md](assets/sdlc-profile.md), and
`docs/product/vision.md` (users, problem, success measure, what we won't build) if there is none.
Every other skill reads the profile, so fill in every field or write "not decided".

The setup commands are started by the person, so finish by telling them the **one** command to type next.
Don't list all nine again.

## 6. On a re-run

1. Show the current profile in a few lines and ask what changed: people, sensitivity, live users, tools.
2. Update the profile, and add a line to its history.
3. Propose only the differences. Usual changes:

| Change | Do |
|---|---|
| First teammate | Require one approval, add `CODEOWNERS`, name an approver for each decision, suggest `/team-onboarding` |
| Growing past five | Code owners per area, review `.claude/` changes like code, consider packaging the skills as a plugin |
| Now live | `/set-up-monitoring`, tested rollback, runbooks |
| Now sensitive or regulated | Move to Controlled, write policies as skills, review high-risk areas |

Keep the files, IDs and stages the same. Only approvals and controls change.

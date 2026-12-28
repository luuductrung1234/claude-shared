# AI-Native Software Development Workflow

A standard workflow for building software with Claude Code, from first idea to production and maintenance. It follows the six stages of Anthropic's AI-native SDLC playbook, adapted so one person can run it and a team can adopt it later.

- **Works for:** web, mobile, API, data and internal tools, on AWS, Azure or Google Cloud
- **Needs:** Claude Code, Git and a CI service (examples use GitHub)
- **Comes with:** 24 skills in `.claude/skills/`, which hold the steps, templates and scripts. This file explains the process, and the skills carry it out.
- **Checked against the playbook and Claude Code docs:** 28 December 2026

**Start here:** copy the skills into your repository, open Claude Code and type `/get-started`. After one approval it connects GitHub and installs the whole guardrail harness.

**Contents**

1. [The workflow on one page](#1-the-workflow-on-one-page)
2. [Working rules](#2-working-rules)
3. [Choose a lane](#3-choose-a-lane)
4. [Repository layout](#4-repository-layout)
5. [Traceability and change management](#5-traceability-and-change-management)
6. [The stages in detail](#6-the-stages-in-detail)
7. [Testing strategy](#7-testing-strategy)
8. [Cloud and infrastructure guide](#8-cloud-and-infrastructure-guide)
9. [How each role is covered](#9-how-each-role-is-covered)
10. [Moving from solo to a team](#10-moving-from-solo-to-a-team)
11. [Metrics](#11-metrics)
12. [How to adopt this](#12-how-to-adopt-this)
- [Appendix A: Skill catalogue](#appendix-a-skill-catalogue)
- [Appendix B: Playbook coverage](#appendix-b-playbook-coverage)
- [Appendix C: References](#appendix-c-references)

---

## 1. The workflow on one page

```mermaid
flowchart LR
  S1[1 Plan] -->|G1 intent accepted| S2[2 Design]
  S2 -->|G2 spec approved| S3[3 Build]
  S3 --> S4[4 Test]
  S4 -->|evidence attached| S5[5 Deploy]
  S5 -->|G4 merge, G5 release| S6[6 Maintain]
  S6 -->|new intent| S1
```

| Stage | Question it answers | Skill | Output in the repo | A person decides |
|---|---|---|---|---|
| Setup, once | Can Claude build and check this repo by itself? | `/get-started` and the `/set-up-` skills | Profile, `CLAUDE.md`, checks, the guardrail harness, GitHub connection | Level, stack, guardrails |
| 1. Plan | Is this worth doing? | `/capture-intent` or `/grill-me-to-capture-intent` | `intent.md` | **G1:** accept the intent |
| 2. Design | What must it do, and how will it work? | `/write-spec` | `spec.md`, ADRs, mockups | **G2:** approve the spec |
| 3. Build | In what order, and does each part work? | `/write-plan`, `/build-slice` | `plan.md`, code, tests | **G3:** accept the plan |
| 4. Test | Is there evidence that it's right? | Built into `/build-slice` | Test results | |
| 5. Deploy | Is it safe to merge and ship? | `/code-review`, `/ship`, `/release` | PR, release record | **G4:** merge. **G5:** release |
| 6. Maintain | Is it working for users? | `/diagnose-incident`, `/scan-codebase` | Postmortem, new `intent.md` | Fix now, schedule or dismiss |

**Two things share the word "plan".** The Plan *stage* produces `intent.md`: what we want and why. The file `plan.md` comes later, in the Build stage: how we will build it.

Each stage ends by committing a file, and the next stage starts by reading it. The stages run **per feature**, and a standard feature should go round in days. If a spec would take weeks to build, split it.

---

## 2. Working rules

1. **Files hold the truth, not chats.** A decision that exists only in a conversation is lost when the session ends.
2. **Claude drafts, a person decides.** Claude can produce every artifact here. The gates belong to people, because they answer for the result.
3. **Every claim needs evidence.** "Tests pass" means the command and its output. "The page works" means a screenshot or an end-to-end run.
4. **Give Claude a pass/fail check.** With one it can correct itself. Without one, you are the test suite.
5. **Start a fresh session at each hand-off.** Write the spec, build and review in separate sessions. The next session works from the files, which also proves the files are complete.
6. **The author doesn't approve its own work.** Use a fresh session or subagent for review, and a person for approval.
7. **Put each rule in the right place:**

   | The rule is | Put it in | Strength |
   |---|---|---|
   | A fact every session needs | `CLAUDE.md` | Advice |
   | A procedure or policy | A skill | Advice |
   | Never to be broken | A hook, a permission, CI | Enforced |
   | Impossible without access | Cloud and repository credentials | Strongest |

8. **Work in thin vertical slices.** Each goes through UI, API and data, and leaves main releasable.
9. **Match the process to the risk.** Use the lanes below. Heavy process on a small change is waste, and people soon stop following it.
10. **One official copy of each artifact.** Everything else links to it or is published from it, one way.

---

## 3. Choose a lane

`/get-started` sets the project's default. Choose per change, and move up a lane if it turns out riskier than expected.

| | Quick | Standard | High-risk |
|---|---|---|---|
| **Use for** | Bug fix, copy change, small refactor, dependency patch | A normal feature | Login and permissions, payments, personal data, destructive migrations, production infrastructure, public API changes, anything hard to undo |
| **Plan** | An issue with the expected behaviour | Short `intent.md` | Full `intent.md` with feasibility |
| **Design** | None | `spec.md` | `spec.md` with measured quality targets, ADRs and a threat model. `design.md` if the design needs its own file |
| **Build** | `/fix-bug`, starting from a failing test | `plan.md`, then slices | `plan.md` with a rollout plan, accepted by a technical reviewer |
| **Test** | CI | CI, `verifier`, `spec-reviewer` | Plus `security-auditor` |
| **Deploy** | `/code-review`, normal release | Plus `/security-review`; a feature flag where useful | Plus a qualified human reviewer, and a gradual rollout with stop conditions |

**The test:** if this went wrong in production, could you undo it within minutes with no lost data, money or trust? If not, it is high-risk.

---

## 4. Repository layout

```text
.
├── CLAUDE.md                     # What Claude can't learn from the code. Under a page
├── REVIEW.md                     # Rules for AI review of PRs
├── Makefile                      # One set of commands for people, Claude, hooks and CI
├── .mcp.json                     # The GitHub MCP server, shared. Each person sets GITHUB_PAT
├── .claude/
│   ├── settings.json             # Permissions and hooks (committed)
│   ├── agents/                   # verifier, spec-reviewer, security-auditor, researcher
│   ├── hooks/                    # session-start, protect-files, test-lock, guard-bash,
│   │                             # no-agent-approval, format-on-edit, check-on-stop
│   ├── rules/                    # Rules for one folder, such as infra.md
│   └── skills/                   # This workflow
├── .githooks/                    # pre-commit, pre-push. Turned on by make setup
├── .github/
│   ├── workflows/                # ci.yml, guardrails.yml, evals.yml, deploy-*.yml
│   ├── rulesets/main.json        # Branch rules for main, applied with gh api
│   ├── CODEOWNERS                # Who approves the harness and sensitive areas
│   └── pull_request_template.md
├── docs/
│   ├── AI-NATIVE-SDLC.md         # This file
│   ├── sdlc-profile.md           # Team, level and approvers. The skills read it
│   ├── product/                  # vision.md, glossary.md
│   ├── specs/
│   │   └── 001-team-invites/     # intent.md, spec.md, plan.md
│   ├── architecture/             # overview.md (system diagrams), threat-model.md
│   ├── adr/                      # 0001-use-postgresql.md
│   └── operations/               # releases.md, runbooks/, postmortems/, security/
├── evals/                        # Tasks that test the Claude setup itself
├── infra/                        # modules/, environments/{dev,staging,production}
├── scripts/                      # check_trace.py, run_evals.py, monitoring/,
│                                 # guardrails/ (plan-sync, scan-secrets, protected-paths, test-guardrails)
├── src/                          # Or apps/ and packages/ in a monorepo
└── tests/                        # unit/, integration/, contract/, e2e/, performance/
```

The playbook keeps intents in an `intent/` folder. This workflow keeps the intent, spec and plan of one feature together, so the whole history is in one place.

**How this maps to the traditional documents**

| Traditional document | Here |
|---|---|
| Vision, business case, feasibility study | `docs/product/vision.md` and `intent.md` |
| Software Requirements Specification (SRS) | Requirements in `spec.md` |
| Software Design Specification (SDS) | Design in `spec.md`, `docs/architecture/`, ADRs |
| Test plan | Criteria in `spec.md`, tests in `plan.md` |
| Requirements traceability matrix | IDs, checked by `scripts/check_trace.py` |
| Change request | PR that edits `spec.md` |
| Operations manual | `docs/operations/` |

If a client needs a formal SRS or SDS, ask Claude to compile it from these files. Don't maintain a second copy.

**If another tool holds the official record,** such as Jira, choose one of these per artifact and note it in the profile:

| Setup | How it works |
|---|---|
| Repository is official (default) | Tickets link to the files at a commit. With GitHub Issues, `sync-issues.yml` also shows stage and slice status in issues and a project board, one way, from the `Status:` lines and PR state. Otherwise `/link-issue` does it by hand |
| Tracker is official | Claude reads the ticket first and writes the outcome back |
| Linked only | Each side holds the other's ID. A starting point, not a goal |

---

## 5. Traceability and change management

### 5.1 IDs

| Item | Format | Lives in |
|---|---|---|
| Feature | `001` | Folder name |
| Functional requirement | `REQ-001-02` | `spec.md` |
| Quality requirement | `NFR-001-01` | `spec.md` |
| Acceptance criterion | `AC-001-02-1` (criterion 1 of `REQ-001-02`) | `spec.md`, then cited in the test |
| Decision | `ADR-0007` | `docs/adr/` |
| Slice | `S3` | `plan.md` |

Never reuse or renumber an ID. Mark a dropped requirement as withdrawn.

### 5.2 One requirement, end to end

| Step | Example |
|---|---|
| Intent | New customers stall because only the account owner can log in |
| Requirement | `REQ-001-02` An admin can invite a person by email |
| Criterion | `AC-001-02-1` Given a pending invite, when the same email is invited again, then no second invite is created and the first is re-sent |
| Decision | `ADR-0007` Store a hash of the invite token, not the token |
| Slice | `S2` Send and re-send an invite |
| Test | `it("AC-001-02-1 re-sends instead of duplicating a pending invite")` |
| PR | "S2: send and re-send invites (REQ-001-02)" |
| Metric | Share of new accounts with two or more users after 7 days |

If the language makes IDs awkward in test names, put the ID in a comment beside the test.

### 5.3 The automatic check

`scripts/check_trace.py` (from the `set-up-feedback-loop` skill) runs in CI and fails when:

- a test cites a criterion that no spec defines
- a spec marked `Implemented` has a criterion with no test

It proves a test **exists** for each criterion, not that the test is good. The spec review in Stage 4 covers that. Mark a criterion `(manual)` if a person must check it, or `(withdrawn)` if it no longer applies.

### 5.4 Spec status

`Draft` → `Approved` (G2) → `Implemented` (set in the PR that finishes the last slice) → `Superseded by 014`

### 5.5 When a requirement changes

`/change-requirement` does this:

1. **Record** who asked and why.
2. **Find the impact** on specs, decisions, contracts, data, tests and what is live.
3. **Decide:** accept, defer or reject. This is a person's decision.
4. **Edit the spec first**, then the plan, tests and code, in the same PR where practical.
5. **Add a line** to the spec's change log.

If something learned while coding contradicts the spec, stop and follow the same steps. Never let the code drift away silently.

---

## 6. The stages in detail

Each skill holds the full steps. This section explains what matters at each stage and what a person must check at the gate.

### Setup, once per project

**Goal:** a new Claude session can set up, run, test and check the project without help.

1. `/get-started` asks about team, project type and risk, and proposes only the setup you need.
2. After one approval, it sets up in the same session:
   - writes `docs/sdlc-profile.md`
   - connects GitHub through its MCP server
   - writes `CLAUDE.md` and the feedback loop
   - installs the guardrail harness below and PR review
   - if you follow work in GitHub Issues, guides you through the project board and the CI job that keeps both in step
   - proves each step works

   It asks again before anything that changes the repository for others, such as branch rules or labels.
3. Build a walking skeleton: one page, one endpoint, one table, one test, deployed to a real staging environment. Deployment problems then surface while the system is tiny.

**Done when:**
- a fresh clone passes `make setup && make check`
- `make guardrails` triggers every guardrail on purpose and each behaves as expected
- the `guardrails` check is required on main

#### The guardrail harness

A rule that must never be broken needs more than advice. Each one sits at the earliest layer that can see it, with a backstop at a layer that can't be skipped. `/set-up-guardrails` holds the files.

| Layer | Runs | Can be skipped by |
|---|---|---|
| **Claude Code hooks and permissions** | On each edit, command and MCP call Claude makes | People, and a session started in a subfolder |
| **Git hooks** | On each commit and push, by people and Claude | `--no-verify`, which Claude is blocked from using, or a clone without `make setup` |
| **CI** | On each PR | A PR that edits the workflow or check scripts it runs. Code-owner review closes this |
| **Branch rules and code owners** | On merge | Repository admins |
| **Managed settings** (Controlled) | On each session on the machine | Only the admin who sets them |
| **Credentials** | Always | Nothing. See 8.5 |

**Where each rule lives**

| Rule | Claude Code | Git | CI and server |
|---|---|---|---|
| Secrets files are read and edited only by people | `protect-files`, `guard-bash`, deny rules | | Managed sandbox credentials (Controlled) |
| No credentials in the code | `protect-files` | `scan-secrets` | `guardrails` job, `make security` |
| Generated code changes only by regenerating | `protect-files` | | |
| Migrations already on main are never edited | `protect-files` | `protected-paths` | `guardrails` job |
| `plan.md` matches the code | | `plan-sync` on each commit | `guardrails` job, commit by commit |
| Tests aren't weakened during a fix | `test-lock` | | `REVIEW.md` |
| Changed files are formatted and linted | `format-on-edit` | | `ci.yml` |
| Claude doesn't stop with failing checks | `check-on-stop` | `pre-push` runs `make check` | `ci.yml` required |
| The git hooks stay on | `guard-bash` blocks `--no-verify` and hook changes; `session-start` warns | | `guardrails` job repeats them |
| Main changes only through a PR | `guard-bash` | `pre-push` | Ruleset |
| Claude never merges or approves | `guard-bash`, `no-agent-approval`, deny rules | | Ruleset approvals, `CODEOWNERS` |
| Infrastructure and production change only through CI, started by a person | `guard-bash`, deny rules, `release-gate` | | Environment approvals, credentials |
| Claude edits the harness only with the person's OK | Ask rules on `.claude/`, `.githooks/`, `.github/`, `.mcp.json` | | `CODEOWNERS`, `test-guardrails` in CI |
| Rules engineers can't switch off | | | Managed settings (Controlled) |

`make guardrails` runs `scripts/guardrails/test-guardrails.sh`. It triggers each guardrail with one case that must be blocked, one that must pass, and broken input. CI runs it too, so a hook broken by mistake fails the PR.

**On a private GitHub repository with a free plan,** GitHub enforces no rulesets or branch protection. CI still reports, but nothing blocks the merge. `/get-started` records that gap in the profile.

**Start Claude Code at the repository root.** Project settings load from the folder a session starts in. In a subfolder the Claude Code layer is missing, and only git hooks, CI and branch rules hold.

---

### Stage 1: Plan

**Covers:** elicitation, feasibility, stakeholder needs. **Skill:** `/capture-intent` or `/grill-me-to-capture-intent`. **Output:** `intent.md`

Both write the same file. Choose by how clear the idea is:

| Use | When | What it feels like |
|---|---|---|
| `/capture-intent` | You can already explain the problem, or it starts from a ticket or incident | A short interview |
| `/grill-me-to-capture-intent` | The idea is vague, costly, high-risk, or you suspect you're fooling yourself | A long one. Claude works through every decision and argues against the idea |

An intent can start from a person's idea, a ticket, an incident or a scan finding. Whatever the source, Claude interviews, writes it down in the originator's own terms, and a person corrects it. It says what and why, never how.

If one unknown could sink the idea, run a spike first: a time limit, one question, throwaway code.

**G1, accept the intent:**
- [ ] The problem is backed by evidence, not only by an opinion
- [ ] Success has a number and a date
- [ ] The riskiest assumption is named, with a way to test it
- [ ] Doing nothing, or buying a product, was considered

> Claude can play a user to help you prepare questions. That gives you hypotheses, not evidence. Talk to real people before a large investment.

---

### Stage 2: Design

**Covers:** requirements, prioritisation, UI/UX, architecture, security design. **Skill:** `/write-spec`. **Output:** `spec.md`, ADRs, mockups

Requirements and design are written in one pass and one file, so conflicts between them appear early. The policy skills (`security-standard`, `api-standard`, `ux-standard`) limit the spec as it is written, and Claude flags every concern it can't settle. Resolve those before the build starts.

`/write-spec` also keeps `docs/product/glossary.md`: one agreed word for each thing, used in the spec, the interface and the code. Without it, Claude and people slowly invent different names for the same thing.

Split the design into its own `design.md` only when high-risk work makes it too long to read comfortably.

**Sensible defaults:** one deployable modular monolith, one PostgreSQL database, managed cloud services, REST with an OpenAPI contract. Move away from a default only when a requirement forces it, and record that in an ADR.

**Which diagram to use.** Write them in Mermaid so they live in Git.

| To show | Use |
|---|---|
| The system, its users and external systems | C4 context diagram |
| Deployable parts and how they communicate | C4 container diagram |
| What each type of user can do | UML use case diagram |
| A request that crosses several parts | UML sequence diagram |
| The lifecycle of an order, invite or payment | UML state diagram |
| Data and relationships | Entity-relationship diagram |
| A complex domain model | UML class diagram |
| Where everything runs | UML deployment diagram |

Keep the context, container and data diagrams current. Draw others only when they answer a question.

**Two different checks.** *Verification* asks whether the spec is clear, consistent and testable. Claude is good at this. *Validation* asks whether it describes what users need. Only users can confirm that.

**G2, approve the spec:**
- [ ] It still solves the problem in `intent.md`
- [ ] Every criterion can be answered yes or no by a test, including errors, limits and permissions
- [ ] Every concern is resolved, and no open question would change the design
- [ ] Decisions that are hard to undo have an ADR with the rejected options
- [ ] Rollback is possible, including for data, and running cost is estimated
- [ ] High-risk: the threat model is complete, and a technical reviewer agrees

---

### Stage 3: Build

**Covers:** work breakdown, frontend, backend, data. **Skills:** `/write-plan`, `/build-slice`, `/fix-bug`, `/split-work`. **Output:** `plan.md`, code and tests

**Plan first.** `/write-plan` reads the code and lists the files to change, the order, the risks and the proof. Question it: what could this break, which step is riskiest, what was rejected?

**G3, accept the plan:**
- [ ] Someone who hasn't seen the chat could build from it
- [ ] Every Must maps to a slice, and every slice to a requirement
- [ ] Each slice names its proof
- [ ] High-risk: a technical reviewer has accepted it

**Then build one slice per session** with `/build-slice`. Commit `plan.md` before the code. If the build departs from it, update it in the same commit. While a slice is `In progress`, the `plan-sync` git hook blocks code files the plan doesn't name, until the same commit records them under "Departures from the plan". CI repeats the check for each commit of the PR.

- **Read the tests before the code.** If they are weak, a green result means nothing.
- **Watch the first minute.** Press `Esc` when Claude drifts. After two failed corrections, use `/clear` and write a better request.
- **Bugs start with a failing test.** `/fix-bug` commits it first, then locks the tests so Claude must change the code.
- **Go parallel only for work that shares no files,** with two or three sessions at most to begin with. Your review time is the limit.
- **Give more freedom as the guardrails mature.** Auto mode suits routine slices once `CLAUDE.md`, policy skills, blocking hooks and tests are in place.

**Before you leave Claude running** overnight, in CI or on a schedule, answer these for that specific task:

- [ ] **Finish line:** what tells it that it's done? A spec, a failing test or a `/goal` condition
- [ ] **Self-check:** what can it run to find its own mistakes? `make check`, the stop hook, a reviewer subagent
- [ ] **Reach:** what can it touch? Deny rules, `--permission-mode dontAsk` with a list of allowed tools, the sandbox, its own worktree and branch
- [ ] **Limit:** what ends a run that goes wrong? `--max-turns`, `--max-budget-usd` or a spend limit
- [ ] **Sign-off:** where does the result arrive, and who approves it? A PR, and a named person

If one has no answer, stay and watch, or make the task smaller. Protect the main branch first, and watch the first few runs of anything new.

| Area | Expect from every slice |
|---|---|
| Backend | Input validated, permission checked on the server, safe retries, structured logs without personal data |
| Frontend | Every state built, usable by keyboard, API types generated from the contract |
| Data | Expand, migrate, contract. Tested on realistic volume, with a way back |
| Integration | Timeouts, limited retries, and a plan for when the other side is down |

---

### Stage 4: Test

**Covers:** QA and evidence. **Setup:** `/set-up-feedback-loop`, `/set-up-evals`. **Output:** results attached to the PR

Testing isn't a phase after building. It is the loop Claude works in. There are three layers:

| Layer | Answers | Tool |
|---|---|---|
| **Feedback loop** | Does this change work? | `make check`, `make test`, screenshots, `/verify` |
| **Fresh eyes** | Does it do what the spec says? | `verifier` and `spec-reviewer` subagents |
| **Evals** | Did changing `CLAUDE.md`, a skill or a hook make Claude worse? | `scripts/run_evals.py` in CI |

**Evals test your Claude setup, not your app.** Collect 20 to 50 real past tasks with a known good result, starting with five. Run them when the setup changes and on a schedule. Each incident adds one.

**Protect the tests.** Claude must not be able to turn a failing check green by weakening it. A hook locks test files during fixes, and `REVIEW.md` flags any test that was removed or loosened.

---

### Stage 5: Deploy

**Covers:** code review, security review, CI/CD, infrastructure, release. **Setup:** `/set-up-pr-review`, `/set-up-guardrails`, `/set-up-delivery`. **Output:** a running, reversible release

**5a. Review.** `REVIEW.md` sets three passes: bugs, security, and compliance with `spec.md` and `plan.md`. It defines what counts as Important and limits small comments. Findings inform the decision. They never approve or block by themselves.

| Step | How |
|---|---|
| 1 | `/simplify` for needless complexity |
| 2 | `/code-review`, and `/security-review` when the lane asks for it |
| 3 | `/ship` to open the PR and work through review comments and failed checks |
| 4 | A person reads the diff |

**How to read a diff made by AI.** Look hardest at what tools miss. Is this the right behaviour? Was anything changed outside the slice? Is there a new dependency, and is it real and maintained? Is an error swallowed? Could you explain this code during an incident at 3 a.m.? If not, don't merge it.

**G4, approve the merge:**
- [ ] CI is green, including security, traceability and guardrails
- [ ] The PR shows evidence for each criterion
- [ ] Important findings are fixed or answered
- [ ] `plan.md`, diagrams and runbooks match what was built
- [ ] You understand the change and would defend it
- [ ] High-risk: a qualified person other than the author has reviewed it

If the same finding appears twice, put the correction in `CLAUDE.md`, or in a hook if it must never happen.

**5b. Release.** `/release` checks that the version is ready, agrees the stop conditions, and prepares the approval. A person starts the pipeline. It then watches production and records the result.

```mermaid
flowchart LR
  M[Merge] --> B[Build once]
  B --> S[Staging]
  S --> T[Smoke tests]
  T --> A{Release approved?}
  A -->|yes| C[Gradual rollout]
  C --> H{Healthy?}
  H -->|yes| D[Done]
  H -->|no| R[Roll back]
```

1. **Build once.** Production gets the exact artifact that staging tested.
2. **CI deploys, not laptops.** It signs in through OIDC, with a separate role per environment.
3. **All infrastructure is code.** Read every *destroy* and *replace* line yourself.
4. **Separate deploy from release.** Ship behind a flag, turn it on gradually, then delete the flag.
5. **Rehearse rollback** in staging, monthly. The next stage depends on it.

| Strategy | Use when |
|---|---|
| Rolling | Default for stateless services |
| Feature flag | You want to choose who gets it, or turn it off instantly |
| Canary | There is enough traffic to compare error rates |
| Blue-green | You need an instant switch back and can pay for two copies |

**G5, approve the release:**
- [ ] Staging is healthy on this exact version
- [ ] Rollback is tested and takes minutes
- [ ] Stop conditions are agreed as numbers before starting
- [ ] Someone is named to watch errors, latency and the business metric

**The release is finished** when the watch time ends with the numbers still normal, not when the pipeline turns green. If a stop condition is met, roll back first and investigate afterwards.

---

### Stage 6: Maintain

**Covers:** reliability, incidents, security upkeep, improvement. **Skills:** `/diagnose-incident`, `/scan-codebase`. **Setup:** `/set-up-monitoring`

**Watch.** Set two or three service objectives from the user's view, such as "99.5% of checkouts succeed over 30 days", and alert a person when users are hurt. Then add thresholds for quieter changes. A plain script measures the distance from normal, and only then is Claude involved:

| Distance from normal | Response |
|---|---|
| 1 sigma | Log it |
| 2 sigma, or slow drift | Claude diagnoses, read-only |
| 3 sigma | Claude proposes: a draft intent as a PR, or a rollback runbook approved in advance |

**Respond.** Restore service first, find the cause second. `/diagnose-incident` investigates read-only and writes the postmortem.

**Triage.** A person decides for each finding: fix now, schedule, or dismiss with a reason. Small fixes go through the PR gate. Larger ones become a new `intent.md`, and the loop starts again.

**Routine work.** `/schedule` can run these and open PRs for review. Go through [the unattended checklist](#stage-3-build) for each one first:

| How often | Task |
|---|---|
| Weekly | `/scan-codebase`, dependency updates, flaky tests, error log review |
| Monthly | Cloud cost, infrastructure drift, old flags, backup restore, rollback rehearsal, `REVIEW.md` tuning |
| Quarterly | Access review, ADR and `CLAUDE.md` clean-up, unused skills with `/skill-doctor` |

**Close the loop.** On the date set in `intent.md`, check whether the feature reached its number. Keep it, improve it or remove it.

**Improve the workflow too:**

| When Claude | Fix it with |
|---|---|
| Lacked a fact about the project | A line in `CLAUDE.md` |
| Followed the wrong steps | A change to the skill |
| Broke a rule with no exceptions | A hook, permission or CI check |
| Couldn't tell it was wrong | A new test |
| Built the wrong thing | A better question in `capture-intent` or `write-spec`, or a grilling next time |
| Caused an incident | An eval, so it can't quietly come back |

---

## 7. Testing strategy

| Level | Proves | When it runs |
|---|---|---|
| Static checks | Types, lint, format | On every stop hook and in CI |
| Unit | Logic and edge cases | On every stop hook and in CI |
| Integration | Code works with a real database, queue or cache in containers | Every PR |
| Contract | Services and API clients agree | Every PR |
| End-to-end | The few journeys that must never break | Every PR or merge, and staging |
| Accessibility | Automated WCAG checks, plus a manual keyboard pass | Every PR; manual before release |
| Performance | Quality targets hold under load | Before release and on risky changes |
| Security | Secrets, dependencies, code, containers, IaC | Every PR and nightly |
| Smoke | The deployment is alive | After every deploy |
| Recovery | Backups restore, rollback works | Monthly |

**Rules**

- Test behaviour through public interfaces. Tests tied to internals break on every refactor.
- Use many fast tests and few end-to-end tests.
- Mock only what you don't control, such as a payment provider. Use its test mode for at least one real check.
- Coverage shows what is **not** tested. It doesn't show that tests are good. For critical logic, use mutation testing, or ask Claude to break the code on purpose and see whether a test fails.
- Fix or quarantine a flaky test the same day. Claude can't learn from a signal that lies.
- If your product uses an AI model, add an evaluation set with real examples and a pass threshold, and run it when the prompt, model or data changes.

---

## 8. Cloud and infrastructure guide

### 8.1 Choose one cloud per product

Choose by existing skills, customer requirements, region and data residency, and the managed services you need. Running one product on several clouds multiplies your work and is rarely worth it when solo.

| Need | AWS | Azure | Google Cloud |
|---|---|---|---|
| Containers without managing servers | ECS on Fargate | Container Apps | Cloud Run |
| Functions | Lambda | Functions | Cloud Run functions |
| Kubernetes | EKS | AKS | GKE |
| PostgreSQL | RDS or Aurora | Database for PostgreSQL | Cloud SQL or AlloyDB |
| Object storage | S3 | Blob Storage | Cloud Storage |
| Queue and events | SQS, SNS, EventBridge | Service Bus, Event Grid | Pub/Sub, Cloud Tasks |
| Secrets | Secrets Manager | Key Vault | Secret Manager |
| Container registry | ECR | Container Registry | Artifact Registry |
| Workload identity | IAM roles | Managed identities | Service accounts |
| CI sign-in without keys | IAM OIDC provider | Entra workload identity federation | Workload Identity Federation |
| Monitoring | CloudWatch | Azure Monitor | Cloud Monitoring and Logging |
| Environment separation | Accounts | Subscriptions | Projects |

### 8.2 Choose one IaC tool

| Tool | Choose when | Watch for |
|---|---|---|
| **Terraform** (or OpenTofu) | Default. Works on all three clouds and beyond | State must be remote, locked, encrypted and private |
| **CloudFormation** (or CDK) | AWS only and you want AWS to manage state | AWS only |
| **Bicep** | Azure only | Azure only |
| **Pulumi** | You want TypeScript, Python, Go or C# with loops and tests | General-purpose code can become too clever |

Don't manage the same resource with two tools.

### 8.3 When to use Kubernetes

Start with a managed container service. Move to Kubernetes when you have several services and a specific need it meets, such as custom scheduling, operators, a customer requirement or true portability, **and** time to operate it. If you do, use a managed control plane, deploy through GitOps, and set resource requests, probes, network policies, non-root containers and disruption budgets.

### 8.4 Minimum production baseline

- [ ] Separate production account, subscription or project
- [ ] MFA for people, short-lived roles for machines, least privilege
- [ ] Nothing public except the entry point; databases on private networks
- [ ] Encryption in transit and at rest; secrets in a secret manager
- [ ] Automatic backups with a tested restore, and written targets for data loss and recovery time
- [ ] Logs, metrics, traces and audit logs, with retention set
- [ ] Budget alerts from the first day, and tags for owner, environment and service
- [ ] Deletion protection on databases and state
- [ ] Images scanned, base images and dependencies pinned, software bill of materials produced

### 8.5 What Claude may do in each environment

| Environment | Claude's access |
|---|---|
| Local | Full, inside the sandbox |
| Dev | May plan. May apply only if the environment holds no real data and is disposable |
| Staging | Read-only. Changes go through CI |
| Production | Read-only logs and metrics, without personal data. Changes go through CI, started by a person |

Enforce this with **cloud credentials**. Command rules in Claude Code are a second layer. They match text, so a differently written command can get past them.

---

## 9. How each role is covered

You don't need twelve persona agents. A subagent runs the same kind of model, so calling it "senior architect" adds little. Use a **skill** when a role is a procedure or policy, and a **subagent** when you need fresh eyes or parallel work.

| Role | Claude does | A person owns | How |
|---|---|---|---|
| Product / business analyst | Interviews, drafts, finds gaps | Value, priorities, real user contact | `capture-intent`, `grill-me-to-capture-intent`, `write-spec`, `change-requirement` |
| UI/UX designer | Flows, options, prototypes, accessibility checks | Taste, usability sessions | `write-spec`, `ux-standard`, `/design` |
| Software architect | Options, trade-offs, diagrams, ADR drafts | Decisions that are hard to undo | `write-spec`, `api-standard` |
| Project manager | Slices, dependencies, risks, status | Scope, dates, commitments | `write-plan`, `split-work`, `link-issue` |
| Frontend, backend, full-stack developer | Tests and code | Direction, final quality | `build-slice`, `fix-bug` |
| QA engineer | Test design, automation, spec review | Exploratory testing, release confidence | `verifier`, `spec-reviewer`, `/verify` |
| Code reviewer | Bugs, simplification | Intent, maintainability, merge | `/code-review`, `REVIEW.md` |
| Security engineer | Threat model, audit, scan triage | Accepting risk, external testing | `security-standard`, `security-auditor`, `scan-codebase` |
| DevOps / cloud engineer | IaC, pipelines, cost estimates | Credentials, approvals, spending | `set-up-delivery`, `set-up-guardrails`, `release` |
| Reliability engineer | Investigation, runbooks, postmortem drafts | Restoring service, telling customers | `set-up-monitoring`, `diagnose-incident` |

**What this can't cover.** Claude can't supply real user evidence, legal advice, accountability, or an independent human's judgment. Pay for expert help when the risk justifies it: a lawyer for contracts and privacy, a penetration tester before handling sensitive data, a specialist for a domain you don't know.

---

## 10. Moving from solo to a team

The files, IDs, stages and commands stay the same. Only approvals and controls change. Run `/get-started` again when someone joins, and it proposes the differences.

| Area | Solo | Team of 2 to 5 | Larger or regulated |
|---|---|---|---|
| G1, G2 | You, with user confirmation | Product owner | Product owner, with each policy owner settling their concerns |
| G3 | You | Author; a peer for high-risk | Author; tech lead for high-risk |
| G4 | You, with AI review and CI | One human approval required | `CODEOWNERS` approval |
| G5 | You start the pipeline | Author releases, team watches | Release manager, enforced by a gate |
| High-risk work | Outside reviewer | Second engineer | Security or platform owner |
| Policy skills | You own all of them | One named owner each | Policy owner signs off each change |
| Guardrails | Project hooks, git hooks, CI guardrails, ruleset without required approval | The same, plus one approval and `CODEOWNERS` for the harness | The same, plus code-owner approval and managed settings that engineers can't switch off |
| Sharing skills | In the repository | In the repository | A plugin, with evals before each release |
| CI credential for Claude | Your own token or API key | Shared key owned by the organisation | Workload identity federation |

**Do these now so the switch is easy**

- Always use PRs, even alone.
- Commit `.claude/`. Keep personal preferences in `CLAUDE.local.md`, ignored by Git.
- Write ADRs for the reader who wasn't there.
- Keep `make setup` working from a clean clone.

**Agree one rule on the day someone joins:** the person who opens the PR is responsible for the code, whoever or whatever wrote it.

---

## 11. Metrics

Track a few and look at trends monthly. Don't use them to judge individuals.

| Stage | Early signal | Later result |
|---|---|---|
| Plan | Time from first conversation to a committed intent | Share of intents accepted; changes to the intent after the spec exists |
| Design | Time from intent to spec | Spec changes after the plan exists |
| Build | Slices merged without rework | Merged diff still matches `plan.md` |
| Test | Claude's changes that pass CI first time; eval pass rate | Defects found after release |
| Deploy | Time to first review; time from commit to production | Change failure rate |
| Maintain | Time from incident to a new eval | Time to restore; features that reached their success number |

All of these can be read from Git, PR and incident history. Lines of code and number of AI commits measure activity, not value.

---

## 12. How to adopt this

Don't set up everything on the first day. `/get-started` installs the base and the guardrail harness. The rest waits until it is needed. Some plays depend on others:

```mermaid
flowchart LR
  A[CLAUDE.md] --> C[Subagents]
  B[Feedback loop] --> C
  A --> E[Evals]
  B --> E
  I[Capture intent] --> W[Write spec]
  K[Policy skills] --> W
  C --> R[PR review]
  E -.-> R
  R --> D[CI/CD]
  H[Guardrails] --> D
  D --> M[Monitoring]
  I --> M
```

The playbook lists evals as needed before PR review. Working solo, start reviewing PRs straight away and add evals once your setup changes often. The dotted line marks that difference.

| When | Do |
|---|---|
| Day 1 | `/get-started`: profile, GitHub connection, `CLAUDE.md`, feedback loop, guardrail harness, protected main branch |
| Day 2 | Walking skeleton in staging |
| Week 1 | One real feature through every stage |
| Week 2 | Confirm the decisions in the three policy skills. Tune `REVIEW.md` after the first few PRs |
| Before the first real release | `/set-up-delivery`, with a rehearsed rollback. Then `/release` every time |
| Before real users | `/set-up-monitoring`, production baseline, tested restore |
| After about 20 merged changes | `/set-up-evals` |
| After five features | Remove any step that never caught a problem or changed a decision |

---

## Appendix A: Skill catalogue

Copy the skill folders into `.claude/skills/`. Templates and scripts are in each skill's `assets/` folder, so there is one copy of each.

**Set up.** Only a person can start these. `/get-started` follows the ones its level needs in its own session.

| Skill | Creates |
|---|---|
| `/get-started` | Project profile, GitHub connection, and the setup below for the chosen level, after one approval |
| `/set-up-claude-md` | A short, accurate `CLAUDE.md`, and later corrections |
| `/set-up-feedback-loop` | `Makefile`, CI, traceability check |
| `/set-up-policy-skill` | A skill from one written policy |
| `/set-up-guardrails` | The harness: Claude Code hooks and permissions, git hooks, CI guardrails, branch rules, `CODEOWNERS`, release gate, managed settings |
| `/set-up-pr-review` | `REVIEW.md`, PR template, review rules, monthly tuning |
| `/set-up-evals` | Eval suite and runner; adds one eval after an incident |
| `/set-up-delivery` | Pipelines, environments, rollback rehearsal |
| `/set-up-monitoring` | Metric thresholds and the scheduled check |

**Per feature**

| Skill | Use it to | Starts by itself? |
|---|---|---|
| `/capture-intent` | Turn an idea, ticket or incident into `intent.md` | Yes |
| `/grill-me-to-capture-intent` | Do the same with a much tougher interview | No |
| `/write-spec` | Write requirements and design, and keep the glossary | Yes |
| `/write-plan` | Write `plan.md` | Yes |
| `/build-slice` | Build one slice, tests first | No |
| `/fix-bug` | Reproduce, lock the test, fix | Yes |
| `/split-work` | Run independent slices in parallel; install subagents | No |
| `/release` | Check, approve, watch and record a production release | No |
| `/change-requirement` | Change an approved spec safely | Yes |
| `/link-issue` | Point a GitHub issue or ticket at the files | No |

**Maintain**

| Skill | Use it to | Starts by itself? |
|---|---|---|
| `/diagnose-incident` | Investigate read-only and write it up | Yes |
| `/scan-codebase` | Scan everything, triage, route the findings | No |

**Policies.** Claude applies these when the work matches. They hold only project decisions, not general good practice, which Claude already knows. The decisions are proposed defaults until you confirm them.

`security-standard` · `api-standard` · `ux-standard`

**Built into Claude Code, so there is no skill here:** `/init`, `/plan`, `/verify`, `/simplify`, `/code-review`, `/security-review`, `/ship`, `/steward`, `/batch`, `/schedule`, `/loop`, `/goal`.

---

## Appendix B: Playbook coverage

How each "How to execute it" section of the playbook is carried out here.

| Stage | Play | Steps in the playbook, in short | Where |
|---|---|---|---|
| 1 | Capture intent | Describe, brainstorm, write from a template, correct, commit | `capture-intent` 1 to 4, or `grill-me-to-capture-intent` 1 to 5 |
| 2 | Requirements and design | Load skills and intent, flag concerns, review against the idea, resolve with policy owners, commit, decide | `write-spec` 1 to 5 |
| 3 | Plan mode | Ask for files, order and tests; question; iterate; commit; build; keep in sync | `write-plan` 1 to 7, `build-slice` 2. Step 7's "use a hook" is `plan-sync` in the git hook and CI |
| 3 | Auto mode | Fewer prompts once guardrails are mature | `build-slice`, "How much freedom" |
| 3 | `CLAUDE.md` | Init, trim, commit, correct after two mistakes, keep under a page | `set-up-claude-md` |
| 3 | Skills | Pick a policy, write, place, test triggering, get sign-off, roll out | `set-up-policy-skill` 1 to 7 |
| 3 | Build-time hooks | Protect paths, format, keep credentials out, repeat in CI | `set-up-guardrails` parts A, C and D |
| 3 | Parallel sessions | Split by files, worktrees, two or three, repeated jobs as subagents | `split-work` 1 to 3 |
| 4 | Feedback loop | One command, healthy output, clear target, failing test first, screenshots, part of done, protect tests | `set-up-feedback-loop`, `fix-bug`, `build-slice` 2 and 3 |
| 4 | Continuous evals | Collect tasks, write checks, run on schedule and on change, gate, add from incidents | `set-up-evals` |
| 5 | AI in PR review | Enable, write policy, human threshold, fix loop, feed back, tune monthly | `set-up-pr-review` |
| 5 | Approval gates | List approvals, write as hooks, place by owner, explain each block | `set-up-guardrails` part B |
| 5 | CI/CD | Read-only, then PRs, sandbox, tools per environment, tiers, rehearse rollback | `set-up-delivery` 1 to 4, `release` |
| 6 | Closing the loop | One metric, plain detector, tiers, trigger, write intent, triage, add eval | `set-up-monitoring`, `diagnose-incident` |
| 6 | Codebase scans | Group, baseline, schedule, triage, small fix or intent, add eval, export | `scan-codebase` 1 to 9 |
| 6 | Claude Tag on call | Investigate in the incident channel, keep lessons in Git | `diagnose-incident` does the work. The Slack setup itself isn't covered |

**Guardrails compared with the playbook**

Reviewed on 28 December 2026 against every hook, permission, gate and setting the playbook names.

| Playbook control | Stage | Here | Status |
|---|---|---|---|
| Plan mode: no edits until the plan is accepted | 3 | `write-plan`, `/plan` | Had |
| A hook keeps `plan.md` and the code in step | 3 | `plan-sync` in pre-commit and CI | Added |
| Block edits to protected paths | 3 | `protect-files`, `protected-paths` | Had; repeated in git and CI |
| Formatter and linter after edits | 3 | `format-on-edit`, `make format` | Added. The skill described it, but there was no file |
| Keep credentials out of the diff | 3 | `protect-files`, `scan-secrets` | Had; now also in git and CI, and finds fine-grained GitHub tokens |
| Safe commands run without prompts | 3 | Allow rules | Had |
| Verify before done, as a hook where it must hold | 4 | `check-on-stop`, `pre-push` | Had; `pre-push` added |
| Lock tests during a fix | 4 | `test-lock` | Had |
| Evals when `CLAUDE.md`, skills or hooks change, gating the merge | 4 | `evals.yml` | Had |
| Findings never approve; code-owner approval; agent can't approve its own code | 5 | Ruleset, `CODEOWNERS`, `guard-bash`, `no-agent-approval`, deny rules | Added. Was prose only |
| Production gate as a `PreToolUse` hook on Bash | 5 | `guard-bash` for commands, `release-gate` for MCP tools | Added for Bash; MCP had it |
| MCP deploy tools need their own gate | 5 | `release-gate` | Had |
| Project hooks don't run from a subfolder; always-on gates go in managed settings | 5 | Managed settings template, the warning above | Added |
| Managed settings: no bypass mode, denied secrets, sandbox with network allowlist, credential denies, approved MCP servers only, minimum version | 5 | `managed-settings.json` (Controlled) | Added |
| Hook decisions logged to telemetry | All | OpenTelemetry in the managed settings | Added as a template. Your collector is needed |
| Agent writes only through PRs; no route to push to main | 5 | Ruleset, `pre-push`, `guard-bash`, MCP write tools denied | Added |
| Agent jobs sandboxed, short-lived tokens, own identity | 5 | `set-up-delivery` 2 | Had |
| Diagnosis tiers read-only, then propose | 6 | `set-up-monitoring` | Had |
| Claude Security scheduled scans | 6 | `scan-codebase` does the work. The hosted product isn't set up | Not covered |
| Machine-readable review severity as a merge gate | 5 | | Not covered. Add when a platform engineer wants it |

**Our additions, beyond the playbook:**
- **Git hooks.** The playbook names none. They catch commits made outside Claude, and see the final commit.
- **`guard-bash`.** It stops Claude skipping or turning off the git hooks, force-pushing, or pushing to main.
- **`session-start`.** It warns when a clone's guardrails are off.
- **`test-guardrails`.** It proves every guardrail on purpose.

**What this workflow adds:** the project profile, three lanes, requirement IDs with an automatic check, change control, ADRs, the glossary, the grilling interview, issue linking, the release checklist, the guardrail harness across layers, and the cloud guide. **What it changes for small teams:** one person may hold several approver roles, and evals can come later.

---

## Appendix C: References

**The playbook**
- [The AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) (article)
- [The same playbook as a course](https://academy.claude.com/courses/ai-native-sdlc-playbook)

**Claude Code**
- [Best practices](https://code.claude.com/docs/en/best-practices) and [commands](https://code.claude.com/docs/en/commands)
- [Skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents) and [hooks](https://code.claude.com/docs/en/hooks-guide)
- [Local code review](https://code.claude.com/docs/en/code-review-local) and [GitHub Actions](https://code.claude.com/docs/en/github-actions)
- [Hooks reference](https://code.claude.com/docs/en/hooks), [settings and managed settings](https://code.claude.com/docs/en/settings), [permissions](https://code.claude.com/docs/en/permissions), [MCP](https://code.claude.com/docs/en/mcp) and [monitoring](https://code.claude.com/docs/en/monitoring-usage)

**GitHub**
- [GitHub MCP server](https://github.com/github/github-mcp-server), including its [remote server options](https://github.com/github/github-mcp-server/blob/main/docs/remote-server.md)
- [Repository rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and [code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)

**Credit**
- The interview method in `grill-me-to-capture-intent` is adapted from `grilling` in [Matt Pocock's skills](https://github.com/mattpocock/skills), MIT licence

**Standards and methods to look up**
- Requirements: ISO/IEC/IEEE 29148. Quality attributes: ISO/IEC 25010
- Architecture: C4 model, UML 2.5, Architecture Decision Records
- Security: OWASP ASVS, OWASP Top 10, STRIDE, NIST SSDF (SP 800-218), SLSA
- Accessibility: WCAG 2.2
- Delivery and operations: DORA metrics, the Google SRE books, and the AWS, Azure and Google Cloud well-architected frameworks

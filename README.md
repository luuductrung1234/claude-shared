# AI-Native Development Workflow

A step-by-step way to build software with Claude Code, from first idea to production. It comes as 24 skills that you run by typing commands such as `/capture-intent`.

**The main idea:** Claude writes the drafts and the code. People make the decisions. Files in Git carry the work from one step to the next.

```mermaid
flowchart LR
  A[1 Plan<br/>intent.md] --> B[2 Design<br/>spec.md]
  B --> C[3 Build<br/>plan.md and code]
  C --> D[4 Test<br/>evidence]
  D --> E[5 Deploy<br/>PR and release]
  E --> F[6 Maintain<br/>new intent.md]
  F --> A
```

- **New here?** Read this page, then do the [quick start](#quick-start).
- **Want the details?** See [docs/AI-NATIVE-SDLC.md](docs/AI-NATIVE-SDLC.md).

---

## Why we need a workflow

Claude can write code very quickly. That moves the hard part of the job: from typing code to deciding what to build, and knowing whether the result is right.

Without a workflow, the same problems keep coming back:

| Problem | What this workflow does |
|---|---|
| Claude builds the wrong thing, because the idea was never clear | Interviews you and writes down the problem before any code |
| Decisions disappear when the chat ends | Saves every decision as a file in Git |
| Claude says "done", but it isn't | Gives Claude checks to run, and asks for evidence |
| Claude reviews its own work and finds nothing wrong | Uses a fresh reviewer that didn't write the code |
| An important rule is followed most of the time, not always | Turns it into a hook or CI check that can't be forgotten |
| The same mistake returns | Turns each lesson into a test, a rule or a better question |
| A bug fix gets the same paperwork as a payment system | Offers three lanes: quick, standard and high-risk |

---

## Quick start

This repository, `claude-shared`, holds the shared setup: every skill in [skills/](skills/) and the full workflow in [docs/AI-NATIVE-SDLC.md](docs/AI-NATIVE-SDLC.md). You add them to your project repositories once, then set up each project with `/get-started`.

### Quick Start on macOS

**You need** Claude Code, VS Code, Git, Node.js 18 or later, `make` and `jq` (used by the safety hooks). The examples use GitHub. Set up the [GitHub CLI](https://cli.github.com) with `gh auth login`, and have a GitHub personal access token ready. `/get-started` tells you which access it needs.

1. **Clone `claude-shared` next to your project repositories:**

   ```text
   dev/
   ├── claude-shared/
   ├── repo-frontend/
   └── repo-backend/
   ```

2. **Add the default profile** if `configs/settings.subscription.json` doesn't exist. It isn't kept in Git, and step 4 stops without it. From `claude-shared`:

   ```bash
   mkdir -p configs
   [ -f configs/settings.subscription.json ] || echo '{}' > configs/settings.subscription.json
   ```

3. **Set up your multi-repository workspace.** Copy `workspaces/project-alpha.code-workspace` to a new `.code-workspace` file in `workspaces/`. List your repositories under `folders`, with paths relative to `workspaces/` (such as `../../repo-frontend`). Keep `"claude-shared": { "path": ".." }` and the `"tasks"` block. Then open the file in VS Code.
4. **Add the skills to every repository.** Press **Cmd+Shift+P -> Tasks: Run Task -> Claude Code: Link Shared Skills & StatusLine to Workspace Repos**. Pick one repository, or press Enter for all of them. In each one you pick, this:
   - copies the workflow skills into `.claude/skills/`
   - links the utility skills (`sync-openrouter-models` and `sync-openrouter-models-v2`) there
   - copies the workflow document to `docs/AI-NATIVE-SDLC.md`
   - links `.claude/scripts`
   - creates `.claude/settings.local.json` if there is none, and adds it to `.gitignore`

   Running it again **replaces** the copied workflow skills with the versions in `claude-shared`. Your other files are left as they are.
5. **Choose a profile.** Run the task **Claude Code: Switch Profile (Select Repo & Config)** and pick the repository and `[SUB]`, `[OR-FREE]` or `[OR-PAID]`.
6. **Go to one repository.** Run the task **VS Code: Switch working directory & Reload Claude Code**. It moves that folder to the top of the workspace and reloads the window.
7. **Set up the workflow there.** Start a new Claude Code session and type:

   ```text
   /get-started
   ```

   It looks at the project, asks about your team, project type and risk, then recommends a setup. It creates nothing until you agree. Once you agree, it sets up in the same session:
   - writes your profile to `docs/sdlc-profile.md`
   - connects GitHub
   - writes `CLAUDE.md` and the checks
   - installs the guardrail harness: Claude Code hooks, git hooks, CI guardrails and branch rules
   - proves each one works

   It asks again before changing anything outside the repository.
8. **Follow its next step.** It ends with the one command to type next.
9. **Build one small, real feature** with the steps below before you set up anything more.

Repeat steps 6 and 7 for each repository.

### Commit the copies

Commit `.claude/skills/` and `docs/AI-NATIVE-SDLC.md` in each repository, so teammates and CI get the same workflow. The two utility skills are links to your local `claude-shared`, so the tasks add them to `.gitignore`.

### Getting updates from `claude-shared`

Run the task **Claude Code: Sync shared skills**, then pick one repository or all of them.

- **Workflow skills** are replaced with the versions in `claude-shared`, and new ones are added.
- **The workflow document** is kept if it exists. To update it, delete `docs/AI-NATIVE-SDLC.md` and run the task again.
- **Utility skills** are links, so they are always up to date.

**Commit before you sync.** Any change made to a shared skill inside a repository is overwritten, including your decisions in the three [standards](#your-standards). Review the diff afterwards and restore what you want to keep. Skills with names that aren't in `claude-shared` are not touched.

---

## Build a feature, step by step

Example: *"Customers should be able to invite their teammates."*

| Step | You type | What happens | You decide |
|---|---|---|---|
| 1 | `/capture-intent` | Claude interviews you and writes the problem and goal in `intent.md` | Is this worth doing? |
| 2 | `/write-spec 001-team-invites` | It writes the requirements and design in `spec.md` | Is this the right solution? |
| 3 | `/write-plan 001-team-invites` | It reads the code and splits the work into small slices in `plan.md` | Is this a sensible order? |
| 4 | `/build-slice 001-team-invites S1` | It writes tests, then code, then shows proof. Repeat for each slice | Is it on track? |
| 5 | `/code-review`, then `/ship` | It reviews the change, opens a PR and fixes the comments | Should this be merged? |
| 6 | `/release` | It checks readiness, then watches production after you start the release | Should this go live? |

**Two habits make this work:**

- **Start a new session for each step.** The next session reads the files, so nothing depends on an old chat.
- **Read before you approve.** Your approval is the real safety check.

**Not every change needs all six steps:**

| Your change | Do this |
|---|---|
| A bug | `/fix-bug`, then `/code-review` |
| A small, safe change | Ask Claude directly, then `/code-review` |
| A normal feature | All six steps |
| Login, payments, personal data, or anything hard to undo | All six steps, plus a security audit and a second qualified person |
| A vague or expensive idea | Use `/grill-me-to-capture-intent` for step 1 |

---

## The skills

A skill is a saved set of instructions for Claude. You don't need to learn all 24. Most days you use five or six.

### Everyday work

| Skill | Use it to |
|---|---|
| `/capture-intent` | Turn an idea, ticket or incident into a clear problem and goal |
| `/grill-me-to-capture-intent` | Do the same through a much tougher interview |
| `/write-spec` | Write the requirements and design, and keep a shared glossary |
| `/write-plan` | Split the work into small, testable slices |
| `/build-slice` | Build one slice, tests first, with proof |
| `/fix-bug` | Reproduce a bug in a test, then fix it without changing that test |
| `/release` | Release safely, and confirm that production is healthy |

### When you need them

| Skill | Use it to |
|---|---|
| `/split-work` | Build independent slices at the same time |
| `/change-requirement` | Change a spec after it was approved |
| `/link-issue` | Connect a GitHub issue or ticket to the files |
| `/diagnose-incident` | Investigate a production problem without changing anything |
| `/scan-codebase` | Look for security problems and outdated parts, usually weekly |

### Set up once

`/get-started` tells you which of these you need, and when.

| Skill | Sets up |
|---|---|
| `/get-started` | Your project profile and setup plan |
| `/set-up-claude-md` | The short file of project facts Claude reads every session |
| `/set-up-feedback-loop` | Commands Claude runs to check its own work |
| `/set-up-guardrails` | Rules Claude can't break, at every layer: Claude Code, git, CI and branch rules |
| `/set-up-policy-skill` | Your own standards, as a skill |
| `/set-up-pr-review` | How AI reviews your PRs |
| `/set-up-delivery` | CI/CD, environments and rollback |
| `/set-up-monitoring` | Early warnings from production |
| `/set-up-evals` | Tests that show whether a change to your Claude setup made it worse |

### Your standards

`security-standard`, `api-standard` and `ux-standard` hold your project's decisions. Claude applies them when the work matches, so you don't type them. They start with **suggested defaults**. Confirm or change each one.

---

## What it is based on

This is our own workflow, built on two public Anthropic guides. It isn't an official Anthropic product.

### The AI-native SDLC playbook: *what* the process is

The [playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) describes how software development changes when AI does much of the work.

| The playbook says | Here |
|---|---|
| Work moves through six stages | The same six stages |
| Each stage ends with a file that the next one reads | `intent.md` → `spec.md` → `plan.md` → code and PR → incident record |
| People approve, and AI can't approve its own work | Five approval points, from the idea to the release |
| Written policies guide the design from the start | The three standards |
| Production problems return as new ideas | `/diagnose-incident` drafts a new `intent.md` |

### Claude Code best practices: *how* to work with Claude

The [best practices](https://code.claude.com/docs/en/best-practices) explain how to get reliable results from Claude Code.

| Best practice | Here |
|---|---|
| Let Claude interview you, then write the spec | `/capture-intent` and `/write-spec` |
| Build in a fresh session | A new session for each step |
| Give Claude a check it can run | `make check`, tests and screenshots |
| Have someone who didn't write the code review it | Reviewer subagents and `/code-review` |
| Write down only what Claude can't find itself | A short `CLAUDE.md`, and standards with only your decisions |
| Enforce rules that have no exceptions | Hooks, permissions and CI |

### Where we differ

We changed some things on purpose. One person may hold several approval roles, plan mode is optional, and small projects can add evals later. We also added the three lanes, requirement IDs, a glossary and a release checklist. The interview in `/grill-me-to-capture-intent` is adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills).

---

## Why it fits different teams and projects

**The steps stay the same. The amount of control changes.** `/get-started` picks a level with you:

| Level | For | What it feels like |
|---|---|---|
| **Light** | Solo or personal projects with nothing sensitive | Short files, quick approvals, basic checks |
| **Standard** | Products and client work, or 2 to 20 people | Full files, AI review on every PR, one human approval once there are two of you |
| **Controlled** | Large or regulated organisations, payments, health data | Named approvers, code owners, enforced rules, an audit trail |

**Working alone,** you get the reviewer, tester and planner you don't have, and you can return to a project months later and see why things were done.

**In a team,** a new person reads the files instead of asking you. When someone joins, run `/get-started` again. It changes who approves what, not how you work.

**For any kind of application,** the workflow doesn't depend on a language, framework or cloud. Web, mobile, API, data and internal tools all need a clear problem, a design, a plan, tests and a safe release. You supply the commands for your stack.

**When it isn't the right tool:**

- **Throwaway experiments.** Just ask Claude, and start the workflow if the idea survives.
- **Safety-critical or certified systems,** such as medical devices. Use it to support the process your regulator requires, not to replace it.

---

## What it can't do for you

- **Talk to real users.** Claude can help you prepare, but only users know what they need.
- **Take responsibility.** Whoever opens the PR answers for the code, whoever or whatever wrote it.
- **Replace experts.** Get a lawyer for legal questions, and an independent security test before you handle sensitive data.

**Current status:** this set is new. The scripts passed sample tests, but the skills haven't yet been used on a full project. Expect to adjust them during your first few features.

---

## Common questions

**Isn't this a lot of process?**
For a small fix, it's one or two commands. For a normal feature, you mostly answer questions and approve short files. If a step never catches a problem or changes a decision after about five features, remove it.

**Do I have to use every skill?**
No. Start with `/get-started`, then use the everyday skills.

**Can I change a skill?**
Yes. Each one is a text file. Where you edit it depends on who should get the change:

- **Every repository (preferred):** edit `skills/<name>/SKILL.md` in `claude-shared`, by PR, as you would code. Then [sync](#getting-updates-from-claude-shared).
- **One repository:** edit `.claude/skills/<name>/SKILL.md` there. The next sync overwrites it, so restore your change from Git afterwards, or save your version under a new skill name.

**What if I skip a step?**
Claude tells you when a file or approval is missing. For a small change, that step may not be needed at all.

**Where do I find a feature's history?**
In `docs/specs/`. Each feature has a folder with its intent, spec and plan.

---

## Learn more

- [The full workflow](docs/AI-NATIVE-SDLC.md): stages, checklists, testing, cloud guide, roles and metrics
- [Anthropic's AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook)
- [Claude Code best practices](https://code.claude.com/docs/en/best-practices)

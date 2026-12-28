# Project profile

Read by every workflow skill. Update it with `/get-started`.

## Project
- Name:
- What it does, for whom:
- Kind: personal / own product / client or company / large or regulated
- State: idea / new / existing, not live / live
- Deadline:

## People
- Team size:
- Level: Light / Standard / Controlled, because:
- Default lane: quick / standard / high-risk

| Decision | Who decides |
|---|---|
| Accept an intent | |
| Approve a spec | |
| Accept a plan | |
| Approve a merge | |
| Release to production | |
| Triage incidents and findings | |

## Sensitive areas
Always use the high-risk lane for:

## Technology
- Stack:
- Cloud and infrastructure tool:

## Tools
Platform file: `platforms/github.md`

| Role | Tool | How Claude reaches it | Proven on |
|---|---|---|---|
| Code host | GitHub | git, `gh`, GitHub MCP server `github` | |
| CI/CD | GitHub Actions | `gh`, GitHub MCP | |
| Tracker | GitHub Issues | GitHub MCP, `/link-issue` | |
| Board | GitHub Project: URL | GitHub MCP, read only | |
| Issue and board sync | `sync-issues.yml` / none | `gh workflow run`. Board token: GitHub App / classic token, expires on: | |
| Docs for readers outside the repository | Repository / GitHub wiki | | |

## System of record
One official copy of each item. Everything else shows a copy or a link, and is never edited by hand.

| Item | Official copy | Shown in |
|---|---|---|
| Intent, spec, plan | Repository, `docs/specs/NNN-name/` | |
| Feature stage, slice status | `Status:` lines on main, and the PR's state | |
| Ideas and bug reports, before an intent | | |
| Quick-lane fixes | | |
| Discussion, assignee, priority | | |
| Incidents | | |

## Rules that apply
Privacy, contract, audit or industry rules, with a link to each source:

## Harness
| Layer | What is installed | Proven on |
|---|---|---|
| Claude Code hooks and permissions | | |
| Git hooks | | |
| CI guardrails | | |
| Branch rules and code owners | | |
| Managed settings (Controlled) | | |

## Plays in use
| Play | Status | Date |
|---|---|---|

## Assumptions to confirm

## History
| Date | What changed |
|---|---|

---
name: set-up-delivery
description: Set up CI/CD, infrastructure as code, environments, release approval and a rehearsed rollback, with Claude's access limited per environment.
disable-model-invocation: true
---

# Set up delivery

Goal: any merged change can reach production safely and be undone within minutes.

Read `docs/sdlc-profile.md` for cloud, level and release approver. **Before starting:** CI, PR review and guardrails should exist. Gates come before speed. If they don't, say so and offer to do those first.

Never apply infrastructure or deploy yourself during setup. Write the code and pipelines. The person runs the first apply and enters all credentials.

## 1. Pipeline and environments

1. Build once. Staging tests the exact artifact that production gets.
2. Separate accounts, subscriptions or projects for staging and production.
3. CI signs in to the cloud through OIDC, with one role per environment. No stored cloud keys.
4. All infrastructure is code. Every PR shows its plan, and a person reads each *destroy* and *replace*.
5. Adapt [assets/deploy-staging.yml](assets/deploy-staging.yml) and [assets/deploy-production.yml](assets/deploy-production.yml). Then write `make image`, `deploy`, `smoke`, `verify-staged` and `rollback` for the platform.

Default to a managed container service, one PostgreSQL database and Terraform. Section 8 of `docs/AI-NATIVE-SDLC.md` has the options for AWS, Azure and Google Cloud, and the production baseline checklist.

## 2. Put Claude in the pipeline, in this order

1. **Read-only first.** Start with triage of failed builds: [assets/triage-build.yml](assets/triage-build.yml). Summaries of flaky tests and draft changelogs fit here too.
2. **Then writes, only as PRs.** Lint fixes, generated docs, review comments. Branch protection applies. Claude can't push to main.
3. **Sandbox agent jobs.** Container, limited network, short-lived tokens, no production credentials. Logs, issues and PR text may contain instructions from strangers, so a job that reads them must not hold secrets it could leak, beyond its own model key.
4. **Give Claude deployment tools, not deployment credentials** (teams, once needed). Offer `release`, `status` and `rollback` through one MCP server per environment, each with its own token. Working solo, starting the pipeline by hand is enough.

## 3. Set autonomy per environment

| Environment | Claude may | Release approved by |
|---|---|---|
| Dev | Release, check status, roll back | Nobody |
| Staging | The same | Merge to main, or the person in the session |
| Production | Check status. Roll back by an agreed runbook | The release approver in the profile |

`/set-up-guardrails` part B installs the gate. It must refuse when it can't check.

## 4. Rehearse rollback

1. Make it one command: `make rollback ENV=staging`.
2. Run it in staging with the person: deploy, break, roll back, confirm healthy. Record how long it took.
3. Include the database. Changes go expand, migrate, contract, so the previous version still works.
4. Write `docs/operations/runbooks/rollback.md` and repeat the rehearsal monthly.

## Done when

- A merge reaches staging by itself, and passes smoke tests
- Production needs a deliberate human action
- Rollback has been performed, not only written
- Backups have been restored once

From then on, use `/release` for every production release.

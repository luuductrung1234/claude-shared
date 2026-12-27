---
name: release
description: Take a merged version to production - check it is ready, get the release approved, watch the rollout, confirm it is healthy and record the result.
argument-hint: "[commit SHA, or empty for what staging runs]"
disable-model-invocation: true
---

# Release

Version: $ARGUMENTS

A person approves and starts every production release. You prepare, watch and advise. Read `docs/sdlc-profile.md` for the release approver. If there is no production pipeline or tested rollback yet, stop and suggest `/set-up-delivery`.

## 1. Say what is in it

Find the full commit SHA running in staging and the last version released, from `docs/operations/releases.md` or the pipeline history. List the changes between them in user terms, each with its spec or PR.

Call out anything that raises the risk: migrations, infrastructure changes, new permissions, changed contracts, high-risk lane work, or a large batch. If it is large, suggest releasing in smaller parts.

## 2. Check that it is ready

Show a table with evidence for each. **"I couldn't check" counts as no.**

| Check | Evidence |
|---|---|
| CI passed on this exact SHA | Link to the run |
| Staging runs this SHA, and smoke tests pass | Output or link |
| The previous version still works with the new database schema | The migration steps |
| Rollback was rehearsed, and still works for this change | Date and time taken |
| Someone will notice a failure | The alert or dashboard |
| High-risk work was reviewed by a qualified person | The approval |

If any answer is no, say what is missing and stop. The approver may accept a named risk. Record who did and why.

## 3. Agree when to stop, before starting

Write down with the person:

- **Normal:** current error rate, response time, and the business metric this release could hurt
- **Stop conditions:** a number for each, such as "errors above 1% for 5 minutes"
- **Watch time:** 30 minutes by default. Longer for high-risk work, covering a busy period
- **Rollout:** all at once, by flag, or in steps
- **Who** will roll back, and the exact command

## 4. Get approval and release

Give a summary of at most ten lines: what changes, the risks, the evidence, the stop conditions. The release approver decides.

Then give the person the command to run themselves, for example:

```bash
gh workflow run deploy-production.yml -f version=<full SHA>
```

Don't run it for them. The one exception is a deployment tool protected by the release gate from `/set-up-guardrails`, which checks the approval itself.

## 5. Watch

1. Confirm that production reports the new SHA and that its smoke tests pass.
2. Compare the metrics with "Normal" at each rollout step and until the watch time ends. Use read-only access. If you have none, tell the person what to look at. `/loop 5m` can repeat the check.
3. Try the main changed journey as a user would, without touching real customer data.

**If a stop condition is met, say so at once and recommend rolling back.** Don't look for the cause first. Once service is restored, use `/diagnose-incident`.

A quiet dashboard isn't proof. Check that new data is arriving, not only that nothing is red.

## 6. Close

1. Add a line to `docs/operations/releases.md`: date, SHA, changes, approver, result, and any risk accepted.
2. Draft release notes in the users' words. Publish, tag or announce only when asked.
3. List what is left over: flags to remove, the second half of a migration, follow-up bugs.
4. For each feature, remind the person of the success measure and check date in its `intent.md`. `/schedule` can set that up.

Report healthy only when the watch time has ended. Give the numbers, before and after.

---
name: link-issue
description: Connect a feature to its GitHub issue, or other tracker ticket. Creates or updates the issue by hand, or adds the summary and source link when CI already keeps issues and the project board in step.
argument-hint: "[feature folder]"
disable-model-invocation: true
---

# Link a feature to its issue

Feature: $ARGUMENTS

Each artifact has **one** official copy. By default that is the file in the repository. The issue is a signpost for people who follow the work there. Check "System of record" in `docs/sdlc-profile.md` first.

## When CI keeps the issues in step

If `.github/workflows/sync-issues.yml` exists, it creates the feature issue and one sub-issue per slice, and owns their title, managed block, `sdlc:` and `stage:` labels, open or closed state, and board Status. **Never change those by hand or through MCP.** Change the `Status:` line in the file instead. Do only this:

1. **Started from an issue?** Make sure the `Source:` line of `intent.md` links to it before the intent is merged. The sync then turns that issue into the feature issue, instead of creating a second one.
2. **Add a summary.** Find the feature issue (label `sdlc: feature`, title starting with `NNN`). Draft the problem in two sentences and the success measure, to go **above** the managed block. Show it and **ask before updating.** For a public repository, check that nothing confidential is included.
3. **Something looks wrong or missing?** Run `python3 scripts/issues/sync_issues.py --dry-run`, and look at the last run with `gh run list --workflow sync-issues.yml`. Fix the file, the PR's `Spec:` and `Slice:` lines or the workflow, not the issue.

To install it, follow step 5 of `platforms/github.md` in the `get-started` skill. It uses [assets/sync-issues.yml](assets/sync-issues.yml), [assets/pr-fields.yml](assets/pr-fields.yml), [assets/sync_issues.py](assets/sync_issues.py) and [assets/test_sync_issues.py](assets/test_sync_issues.py).

## When the repository is official, without the sync

1. Read the feature's files and their status. They must be merged, or the links won't work for others.
2. Look for an issue number in `intent.md`, then search open issues for the feature. Don't create a duplicate.
3. Prepare the issue:
   - **Title:** `NNN Feature title`
   - **Body:** the problem in two sentences, the success measure, the current stage, and links to each file **at its commit SHA**. Don't paste the documents
   - **Checklist:** one line per slice, with its PR
   - **Labels:** stage and lane, if the project uses them
4. Show it and **ask before creating or updating it.** Issues are visible to others and send notifications. For a public repository, check that nothing confidential is included.
5. Use the GitHub MCP server if connected, otherwise `gh issue create` or `gh issue edit`. For Jira, Linear or Azure DevOps, use that MCP server.
6. Write the issue link into the `Source:` line of `intent.md`, so each side points to the other.

## When the tracker is official

Some organisations must keep the record in their tracker. Then read the ticket at the start of the work, keep its ID in each file, and write the outcome and commit SHA back to it at each approval. Never let both sides be edited freely.

## Readers who want a wiki

Publish, don't sync. [assets/publish-wiki.yml](assets/publish-wiki.yml) copies merged documents to the GitHub wiki, one way, after each merge. It needs no AI. Wiki edits are overwritten, and every page says so. Before turning it on, create the wiki's first page by hand, and check that the wiki's readers may see these files.

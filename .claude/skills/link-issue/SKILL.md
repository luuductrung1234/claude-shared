---
name: link-issue
description: Create or update the GitHub issue, or other tracker ticket, that points to a feature's intent, spec and plan in the repository.
argument-hint: "[feature folder]"
disable-model-invocation: true
---

# Link a feature to its issue

Feature: $ARGUMENTS

Each artifact has **one** official copy. By default that is the file in the repository. The issue is a signpost for people who follow the work there. Check "System of record" in `docs/sdlc-profile.md` first.

## When the repository is official (default)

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

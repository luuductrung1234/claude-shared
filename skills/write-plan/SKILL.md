---
name: write-plan
description: Turn an approved spec into plan.md - files to change, order of work, risks and the tests that prove it - before any code is written.
argument-hint: "[feature folder]"
---

# Write the plan

Feature: $ARGUMENTS

**Don't change any code in this session.** If the person wants that enforced, they can switch to plan mode with `/plan` or `Shift+Tab` first. The plan file is then written once they accept.

1. **Read** `intent.md`, `spec.md` and any `design.md` in the feature's folder, plus `docs/sdlc-profile.md` and `CLAUDE.md`. Stop if the spec isn't `Approved`.
2. **Explore the code** the change touches, and what depends on it. Name real files, not guesses.
3. **Draft the plan** from [assets/plan.md](assets/plan.md):
   - Thin vertical slices, riskiest first. Each fits one reviewable PR and leaves main releasable
   - For each slice: criteria, files, tests to write first, and one command that proves it
   - Write files as exact repo-relative paths in backticks, with `/` at the end for a whole folder. The `plan-sync` check reads them
   - Migrations, feature flags, infrastructure and monitoring are slices too
   - Mark slices that share no files, so they can be built in parallel
4. **Question your own plan** and show the answers:
   - What could this break that isn't mentioned in the spec?
   - Which step is riskiest, and how do we find out early?
   - Which options did you reject, and why?
   - What did you assume without checking? Go and check it
5. **Iterate with the person** until someone who never saw this conversation could build it from the file alone. Test that: give only the plan and spec to a fresh subagent and ask what is unclear.
6. **Check coverage.** Every Must maps to a slice, and every slice to a requirement.
7. **Save** as `plan.md` beside the spec. The engineer accepts routine plans. High-risk plans also need the technical approver in the profile. Commit it once accepted, before any code.

PR review will later compare the diff with this file. If the build departs from the plan, `plan.md` is updated in the same commit. While a slice is `In progress`, the git hook and CI enforce that.

Next step for the person: in a fresh session, run `/build-slice <feature folder> S1`, or `/split-work <feature folder>` when several slices are independent.

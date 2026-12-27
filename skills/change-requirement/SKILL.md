---
name: change-requirement
description: Handle a change to an approved spec. Use when a requirement changes, a spec turns out to be wrong during the build, or someone asks for something different after approval.
argument-hint: "[what should change]"
---

# Change a requirement

Requested change: $ARGUMENTS

Specs change. The danger is code changing while the spec doesn't. Edit nothing until step 3 is decided.

1. **Record it.** Who asked, why, and what evidence there is. If it's really a new problem, use `/capture-intent` instead.
2. **Find the impact.** Search by ID and by meaning. List each affected spec, criterion, ADR, API contract, table, test, flag, document and deployed component. Say what is already live and who depends on it. Then give the options with effort, risk and what gets delayed, including "not now", and recommend one.
3. **Get the decision** from the approver in `docs/sdlc-profile.md`: accept, defer or reject. Record a rejection too, so the question isn't reopened without new facts. If the change moves the work into the high-risk lane, say so.
4. **Update in this order:** spec, then `plan.md`, then tests, then code. Keep them in one PR where practical.
   - Never renumber or reuse an ID. Mark a dropped requirement or criterion `(withdrawn)`, and add new ones at the end
   - Add a line to the spec's change log: date, change, reason, approver
   - If it reverses an ADR, write a new one that supersedes it
   - Set an `Implemented` spec back to `Approved` until the new criteria have tests
5. **Check** with `make trace` and `make check`, and show the output.

Look at the cause once. Many changes after approval usually mean the intent or spec interview missed a question. Suggest adding that question to `capture-intent` or `write-spec`.

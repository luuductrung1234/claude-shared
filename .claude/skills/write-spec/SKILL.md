---
name: write-spec
description: Turn an accepted intent.md into spec.md - requirements, acceptance criteria and design in one pass, checked against the project's security, API and UX standards.
argument-hint: "[feature folder]"
---

# Write the spec

Feature: $ARGUMENTS

Requirements and design are written together, so conflicts between them show up now and not during the build.

## 1. Load the context

Read, in the feature's folder under `docs/specs/`: `intent.md`. Then `docs/sdlc-profile.md`, `docs/product/glossary.md`, `docs/architecture/`, the ADRs, and the code this will touch.

**Stop if** the intent isn't accepted. Tell the person what is missing. Don't approve it yourself.

Load every policy skill that applies: `security-standard`, `api-standard`, `ux-standard` and any the project added. They limit the spec, so apply them while writing, not afterwards.

## 2. Requirements

1. Interview the person until you could write the whole spec without guessing. Cover anything that changes behaviour: permissions, edge cases, empty and error states, limits, data retention. Start with the intent's open questions. Use the question tool if you have it, with your recommendation first.
2. **Keep the glossary current while you talk.** If `docs/product/glossary.md` doesn't exist, create it from [assets/glossary.md](assets/glossary.md) when the first term needs settling.
   - Point out words that conflict with the glossary or the code, or that carry two meanings, and agree on one
   - Write each term down as soon as it is settled, in the person's language
   - Use exactly those words in the spec, interface, API and code
3. Write requirements as `REQ-NNN-01`, each with a priority (Must, Should, Could, Won't) and at least one criterion `AC-NNN-01-1` that a test can answer yes or no. Describe what, not how.
4. Give quality requirements (`NFR-NNN-01`) a number and a way to measure it. "Fast" can't be tested.
5. When needs conflict, show two or three options with what each side gains and loses. The person decides. Record why.

## 3. Design

1. Offer two or three approaches, including the simplest that could work. Compare complexity, cost, risk and how hard each is to undo. **Wait for a choice.**
2. For UI, draft the flow and screens with every state: loading, empty, error, success, no permission. Use `/design` if available, or a simple HTML prototype.
3. Write the design section: contracts, data changes, failure handling, rollout and rollback. Add a Mermaid diagram only where it answers a question.
4. Write an ADR from [assets/adr.md](assets/adr.md) for each decision that is expensive to reverse.
5. **High-risk lane:** threat-model the design with STRIDE at each trust boundary. Turn each accepted mitigation into a requirement with criteria, or it won't be built. If the design no longer fits on about two pages, move it to `design.md` in the same folder and link it.

## 4. Write and flag

Use [assets/spec.md](assets/spec.md). Fill in especially:

- **Standards applied:** which policy skills shaped this spec
- **How each constraint in the intent is met**
- **Concerns:** conflicts between standards, untested assumptions, anything you were unsure about. Never settle these silently
- **Open questions** from the intent: answered, or carried forward

Commit `glossary.md` changes together with the spec, so both are reviewed at once.

## 5. Review and hand over

1. In a fresh subagent, review the spec as a sceptical tester: ambiguity, contradictions, missing error cases, untestable criteria, hidden assumptions. Fix what is right.
2. Show the person a short summary: the decisions they must make, the concerns, and who must resolve each. In a team, each concern goes to the owner of that policy.
3. Ask them to compare the spec with the original problem. Does it still solve it? Have a real user confirm the important parts.

Leave the status as `Draft`. The approver named in the profile changes it to `Approved` and merges it. High-risk specs also need a technical reviewer.

Next step for the person: in a fresh session, run `/write-plan <feature folder>`.

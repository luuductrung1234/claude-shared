---
name: capture-intent
description: Use when someone has a feature idea, ticket, bug pattern or incident to turn into an intent.md before any spec or code is written.
argument-hint: "[idea, issue link or incident]"
---

# Capture intent

Turn a raw idea into a short, reviewed `intent.md`. It records the problem and the wanted outcome in the originator's own terms. It is the input for the spec, so it must not contain a solution.

## 1. Find the starting point

| Source | Start by |
|---|---|
| A person's idea | Asking them to describe the problem in their own words |
| A ticket or issue | Reading it, then asking only about what is missing |
| An incident, alert or scan finding | Reading the evidence, then stating the anomaly and its effect on users |

If a repository is available, read `docs/sdlc-profile.md`, `docs/product/` and the existing folders in `docs/specs/` first. Tell the person if a similar intent already exists.

If the idea is very vague, costly or high-risk, tell the person that `/grill-me-to-capture-intent` gives it a deeper interview, and let them choose.

## 2. Interview

Interview the person until you could write every section of `intent.md` without guessing. Ask a few questions at a time, most important first. Use the question tool if you have it for choices, and plain text for evidence. Look up what you can instead of asking. Cover:

- What can't people do today, and what does it cost them?
- Who is affected, how many, and how often? What is the evidence?
- What does better look like, as a number and a date?
- What are the limits: budget, deadline, law, existing systems?
- What is out of scope?
- What happens if we do nothing, or buy something instead?

Rules:

- Challenge vague answers once. If the person doesn't know, record an open question. Never invent an answer, a number or a user.
- If the person proposes a solution, ask what problem it solves. Keep the solution under "Ideas mentioned".
- Mark claims as evidence, assumption or opinion.
- If one unknown could sink the idea, suggest a spike: a time limit, one question, throwaway code.
- If nobody is available to answer, for example in an automated run, write what the evidence supports and list the rest as open questions.

## 3. Write the file

Write to `docs/specs/NNN-short-name/intent.md`, using the next free number, unless the profile says intents live elsewhere. Without a repository, give the person the file.

Keep it to about one page, in plain language, keeping the originator's words where they are clear.

```markdown
# NNN Title: intent
Author:
Date:
Status: draft
Source: idea / issue link / incident link
Lane: quick / standard / high-risk, with the reason

## Problem
Who has it, how often, what it costs them. Link the evidence.

## Proposed outcome
What is different for users afterwards. No implementation.

## Success measure
Metric, current value, target, date to check.

## Affected users and systems

## Constraints

## Out of scope

## Feasibility
Any technical, cost, operational, legal or schedule doubt, and how to settle it.

## Assumptions
| Assumption | Evidence so far | How to test it |
|---|---|---|

## Open questions
| Question | Who can answer | Blocks the spec? |
|---|---|---|

## Ideas mentioned
Solutions people suggested. Not decisions.
```

Choose high-risk if it touches login, permissions, payments, personal data, destructive migrations, production infrastructure or a public API, if the profile lists the area as sensitive, or if it would be hard to undo.

## 4. Check and hand over

Before showing it, confirm that:

- every number has a source or is marked as an assumption
- the outcome doesn't describe a design
- someone who missed the conversation could explain the problem

Then show the file and ask what you misunderstood. Correct it.

Leave the status as `draft`. Accepting an intent is a person's decision, recorded by merging it with the status `accepted`. Commit or open a pull request only when asked. Don't start the spec or code in the same session.

Next step for the person: once accepted, start a fresh session and run `/write-spec NNN-short-name`.

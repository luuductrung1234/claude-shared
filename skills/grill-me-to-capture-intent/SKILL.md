---
name: grill-me-to-capture-intent
description: A demanding interview that works through every open decision in a vague, costly or high-risk idea, then writes intent.md. The deeper alternative to capture-intent.
argument-hint: "[idea, or existing feature folder]"
disable-model-invocation: true
---

# Grill me, then capture the intent

Idea: $ARGUMENTS

The result is the same `intent.md` that `/capture-intent` writes. The difference is the interview: it doesn't stop until every decision is settled or knowingly left open. If a feature folder is given, grill its existing `intent.md` and update it.

## 1. Look things up first

Facts are your job. Decisions are the person's.

Read `docs/sdlc-profile.md`, `docs/product/`, similar folders in `docs/specs/`, the ADRs, and the code or tickets the idea touches. Use a subagent for wide searches. Never ask something you could find yourself. If you find a similar intent, say so before starting.

## 2. Map the decisions

List what must be decided and what depends on what. Cover at least: the problem, who has it, the evidence, the outcome, the success measure, limits, scope, the cost of doing nothing, alternatives to building, and what could sink the idea.

This stage settles **what and why**. When a question is about how to build it, note it under "Ideas mentioned" or "Open questions" and move on. `/write-spec` handles it.

## 3. Ask in rounds

Each round, ask only the questions you can ask now: those that don't depend on another answer still open. Keep a round to four questions, the most decisive first. Number them and wait for the answers.

| Kind of question | How to ask |
|---|---|
| **A decision:** scope, priority, trade-off, limit | Offer the real options with the question tool if you have it. Put your recommendation first, with the reason in one line |
| **Evidence:** who, how often, what it costs, what was tried | Ask openly, in plain text. **Don't suggest an answer.** People agree with a plausible guess, and it then looks like a fact |

After each round, say in a few lines what is now settled and which new questions that opened. Then ask the next round.

**Push back:**

- Answers that contradict each other, the code or an earlier decision: show both, and ask which is right.
- Vague words, such as "fast", "users" or "simple": ask for a number, a name or an example.
- One word with two meanings: agree on one term. Follow `docs/product/glossary.md`, and add the settled term if the file exists.
- Boundaries: invent a concrete situation and ask what should happen.
- Several quick yeses in a row: ask the person to explain one of them in their own words.
- A solution presented as the problem: ask what goes wrong without it.
- At least once, argue seriously for **not** building it, or for something much smaller.

If a question can't be settled by talking, stop asking. Suggest a prototype, a spike with a time limit, or a conversation with a real user, and record it as an open question.

## 4. Know when to stop

Stop when every decision is settled or listed as open, with who can answer it. The person can also say "enough" at any time. Then whatever is left becomes an open question. Don't fill the gaps yourself.

Summarise the shared understanding in at most ten lines, including what you argued against and lost. **Wait for the person to confirm it.**

## 5. Write and hand over

Follow sections 3 and 4 of the `capture-intent` skill (`.claude/skills/capture-intent/SKILL.md`) for the location, template, checks and approval. Add nothing the interview didn't establish.

---

The interview method is adapted from the `grilling` skill by Matt Pocock, MIT licence: [assets/LICENSE-mattpocock.txt](assets/LICENSE-mattpocock.txt).

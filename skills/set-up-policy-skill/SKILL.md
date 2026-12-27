---
name: set-up-policy-skill
description: Turn one written policy or standard, such as security, API design or brand, into a skill that Claude applies consistently.
argument-hint: "[policy name]"
disable-model-invocation: true
---

# Set up a policy skill

Policy to encode: $ARGUMENTS

A policy skill holds knowledge that must be applied the same way every time. It **advises**. If a rule must hold without exception, step 5 backs it with a check.

The project starts with three short drafts: `security-standard`, `api-standard` and `ux-standard`. Their decisions are proposed defaults. Tailor those before writing new ones: confirm, change or delete each decision, and answer the "Not decided yet" list.

## Steps

1. **Pick one policy** that is applied unevenly today. If none was named, look at recent review comments and suggest the most repeated one. If it is only a fact about this repository, put it in `CLAUDE.md` instead.
2. **Find its owner and source of truth.** Working solo, the owner is the person, and the source may be a public standard such as OWASP ASVS or WCAG. If nothing is written down, interview the person and write that first. Never invent a policy.
3. **Write `.claude/skills/<name>/SKILL.md`:**
   - `description`: the situations that should trigger it, in the words people really use
   - Owner, source and review date
   - Numbered rules. Each says what to do and can be checked. Include one good and one bad example where the rule is easy to misread
   - What to run or report at the end
   - **Only what Claude can't work out itself:** your decisions, limits, exceptions and names. Leave out general good practice, which Claude already knows. To test a rule, ask for the work in a session without the skill. If the result already follows the rule, cut it
   - Keep it short. Put long reference material in a second file beside it
4. **Test that it triggers.** In fresh sessions, ask for the relevant work in at least three different ways without naming the skill. Confirm it loads each time, and that it stays quiet for one unrelated task. If not, fix the description.
5. **Back the hard rules.** For each rule that must never be broken, add a hook with `/set-up-guardrails` and the same check in CI. A hook on file edits doesn't see changes made by shell commands, so CI is the backstop.
6. **Get the owner's sign-off** in the PR. Later policy changes follow the same path: change the source, then the skill, then sign-off.
7. **Share it.** Committed skills reach teammates when they pull. For several repositories, package them as a plugin.

## Know if it works

Count review findings that cite this policy. They should fall towards zero. If they don't, the skill isn't triggering or has drifted from its source.

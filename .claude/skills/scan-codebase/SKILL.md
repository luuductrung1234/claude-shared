---
name: scan-codebase
description: Scan the whole codebase for security weaknesses and drift, triage the findings, and route each to a fix, an intent or a recorded dismissal. Suited to a weekly schedule.
argument-hint: "[folder or service]"
disable-model-invocation: true
---

# Scan the codebase

Scope: $ARGUMENTS (the whole repository if empty)

PR review sees only changes. This looks at everything, including code that was considered clean before. It is read-only apart from its report.

1. **Set the scope and owner.** For a large repository, take one service or folder at a time, starting with the most sensitive in `docs/sdlc-profile.md`. Name who triages.
2. **First run: a full baseline.** Later runs cover what changed since the last scan, plus one area in rotation.
3. **Run the scanners:** `make security`. If the organisation has Claude Security, use its scan as the main source.
4. **Look for what scanners miss.** Apply `security-standard` and the `security-auditor` checks: missing ownership checks, unsafe flows between services, personal data in logs, over-broad infrastructure permissions. Also note drift: outdated docs or diagrams, unused flags, dependencies without maintenance.
5. **Validate each finding** before reporting it. Trace the path from input to harm. Give a confidence level, and drop anything without a real path.
6. **Compare with earlier results** in `docs/operations/security/findings.md`. Don't report a dismissed finding again unless something changed.
7. **Triage with the owner:**

   | Decision | Route |
   |---|---|
   | Small, contained | `/fix-bug`, then the PR gate. The agent that wrote the fix can't approve it |
   | A pattern, or a design weakness | `/capture-intent` |
   | Not a problem, or accepted risk | Dismiss with the reason, who decided and a review date |

8. **Record** each finding in that file: ID, date, place, severity, confidence, decision, owner. If a tracker or audit tool is the official record, add them there instead. In a public repository, never commit details of an unfixed weakness. Use a private advisory.
9. **After a fix ships,** add an eval for that class of weakness with `/set-up-evals add`.

If you find a live secret, tell the person first. It must be revoked and replaced, because deleting it from the code isn't enough.

To repeat this weekly, use `/schedule` with this skill as the prompt. It doesn't replace an independent penetration test.

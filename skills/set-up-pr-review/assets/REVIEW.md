# Review policy

Tag each finding with its pass. Give the file, line, how it fails, and the smallest fix.

## Passes
1. **Bugs:** logic errors, unhandled failures, race conditions, broken edge cases, data loss.
2. **Security:** missing permission or ownership checks, injection, secrets, personal data in logs, unsafe defaults. Apply `security-standard`.
3. **Compliance:** the change against `spec.md` and `plan.md` in its `docs/specs/` folder:
   - a requirement or criterion that is missing or only partly met
   - behaviour the spec doesn't ask for
   - a departure from the plan that `plan.md` doesn't record
   - a test that would still pass if the behaviour were broken
   - a test deleted, skipped or loosened without a reason

## Important means
It breaks behaviour, loses or leaks data, breaks a written policy, or can't be rolled back.
Everything else is a nit, including style and naming.

## Limits
- At most five nits. Give a count for the rest.
- If there is nothing Important, say so in the first line.

## Do not report
- Generated files and lockfiles
- Anything CI already enforces: formatting, lint, types
- Existing problems the change doesn't touch or worsen, unless they are security problems

## Also check
Say if the change makes `CLAUDE.md`, a diagram or a runbook out of date.

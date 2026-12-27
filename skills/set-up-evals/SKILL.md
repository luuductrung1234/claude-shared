---
name: set-up-evals
description: Build or extend a suite of real tasks that tests whether changes to CLAUDE.md, skills or hooks make Claude better or worse. Also adds one eval after an incident.
argument-hint: "[add: what went wrong]"
disable-model-invocation: true
---

# Set up evals

`CLAUDE.md`, skills and hooks steer Claude, so changing them can break things quietly. Evals are regression tests for that setup. They don't test your app. Normal tests do that.

Request: $ARGUMENTS

If it asks to add one eval, go to "Add one eval". Otherwise set up the suite.

**Before starting:** `CLAUDE.md` and one-command checks must exist, and each run costs API usage. Say so, and agree a budget first.

## Set up the suite

1. **Collect real tasks.** Pick 20 to 50 recent merged changes with a clear right answer. Mix features, bug fixes and refactors. Start with five to prove the setup, then grow.
2. **Turn each into a file** in `evals/`, following [assets/example.json](assets/example.json):

   | Field | Meaning |
   |---|---|
   | `source` | Where it came from, such as a PR or incident |
   | `from` | Full commit SHA **before** the change was made |
   | `prompt` | The task as a person would have asked it, without hints |
   | `may_change` | Path prefixes the run may touch |
   | `checks` | Named shell commands that must all succeed |

   Checks judge the result, not the method. Hidden test files can sit in `evals/files/` and be copied in by a check through `$EVALS_DIR`. The run never sees them.
3. **Add the runner.** Copy [assets/run_evals.py](assets/run_evals.py) to `scripts/`. It checks out each starting commit in a scratch folder, removes the evals, copies in the `CLAUDE.md` and `.claude/` being tested, runs Claude and then the checks.
4. **Prove each check can fail.** Run `python3 scripts/run_evals.py --no-agent`. With no work done, every eval must fail. One that passes tests nothing.
5. **Run it for real** and record the pass rate as the baseline.
6. **Add it to CI** with [assets/evals.yml](assets/evals.yml): when the setup changes, and on a schedule.
7. **Set the gate.** Every eval passes while the suite is small. With 20 or more, agree a threshold such as 90%. A change that lowers the rate is reviewed before merging.

Claude's output varies, so rerun a single failure before blaming the change. One that keeps flipping has a vague prompt or a brittle check.

## Add one eval

Do this after every incident, escaped bug or security finding, once the fix has shipped.

1. Set `from` to the commit just before the fix.
2. Write the prompt that would lead someone into the same mistake, without mentioning it.
3. Write a check that fails on the bad outcome.
4. Confirm it fails with `--no-agent`, and passes with the current setup.
5. If it doesn't pass, improve `CLAUDE.md`, a skill or a hook until it does. That is the lesson being learned.

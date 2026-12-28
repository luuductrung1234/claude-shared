---
name: set-up-pr-review
description: Set up AI review of pull requests - REVIEW.md, the review service, the human approval rule and the fix loop - or tune an existing setup.
disable-model-invocation: true
---

# Set up PR review

Goal: every PR gets a consistent AI review within minutes, and a person still decides.

## Set up

1. **Choose how reviews run:**

   | Situation | Use |
   |---|---|
   | Solo, or any plan | `/code-review` in your session before each merge |
   | Any plan, automatic on GitHub | `/install-github-app`, then select the review workflow |
   | Team or Enterprise plan | Managed Code Review, turned on by an admin |

2. **Write the policy.** Adapt [assets/REVIEW.md](assets/REVIEW.md) to the repository root. It sets the passes, what counts as Important, a limit on nits, and what to skip. Reviews read it from the **default branch**, so it only takes effect after merging.
3. **Set the human rule.** Findings never approve or block by themselves. Protect the main branch: PR required, CI required. With two or more people, also require one approval, and code owners for sensitive paths. The ruleset and `CODEOWNERS` from `/set-up-guardrails` part D do this. The agent that wrote the code can't approve it, and the guardrail hooks block Claude from approving or merging.
4. **Add the PR template** from [assets/pull_request_template.md](assets/pull_request_template.md) to `.github/`.
5. **Agree the fix loop:**
   - `/ship` commits, opens the PR, reviews it, then fixes review comments and failed checks
   - `/steward` does the same for a PR that is already open, without the first review
   - Commenting `@claude` on a finding asks for that fix, if the GitHub workflow is installed
   - It stops when only a person's approval is missing

**Prove it works:** open a test PR with a deliberate bug and a deviation from its `plan.md`. The review should find both. Close it afterwards.

## Tune, about monthly

1. Read the last month's findings. Which were useful, wrong or trivial?
2. Same mistake flagged twice? Add the correction to `CLAUDE.md`, or a hook if it must never happen.
3. Too many nits? Lower the limit. Exclude generated files and anything CI already checks.
4. A bug reached production? Add a line to `REVIEW.md` describing that class of bug, and an eval.
5. `/eval-builder`, where available, tests the reviewer on your repository's past bugs.

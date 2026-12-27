---
name: security-standard
description: Apply the project's security decisions when designing, writing or reviewing code that handles login, permissions, user input, personal data, secrets, dependencies or infrastructure.
---

# Security standard

- **Owner:** not set
- **Source:** proposed defaults, not yet confirmed. Tailor with `/set-up-policy-skill`
- **Reviewed:** not yet

General secure coding is assumed and isn't repeated here. This file holds only what **this project** has decided.

## Decisions

1. **Target:** OWASP ASVS level 1. Level 2 for payments, health data or admin functions.
2. **Objects the user may not see return 404,** not 403, so their existence isn't revealed.
3. **Every permission rule has a test for the forbidden case,** including another customer's object.
4. **Sensitive actions go to the audit log:** login, permission change, export, deletion, money. Record who, what, which object and when.
5. **New dependencies are named in the PR** with the reason and licence. No copyleft licence without the owner's approval.
6. **Exceptions** need the owner's approval, an end date and a line in the spec's Concerns table.

## Not decided yet

When the work depends on one of these, ask. Don't assume. Then record the answer above.

- Login: provider, session length, and who must use MFA
- Personal data: which fields we hold, where they may be stored, how long we keep them
- Secrets: which secret manager, and how often secrets are replaced
- Where security problems are reported, and to whom

At the end, say which decisions applied, how each is met, and what you couldn't confirm.

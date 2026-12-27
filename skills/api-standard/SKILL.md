---
name: api-standard
description: Apply the project's API decisions when designing, changing or reviewing an HTTP endpoint, webhook, event or OpenAPI contract.
---

# API standard

- **Owner:** not set
- **Source:** proposed defaults, not yet confirmed. Tailor with `/set-up-policy-skill`
- **Reviewed:** not yet

General REST practice is assumed and isn't repeated here. This file holds only choices where good teams differ.
If existing endpoints already do it another way, follow them and point out the difference.

## Decisions

1. **Contract first.** Change the OpenAPI file before the code. Client types are generated from it, never written by hand.
2. **Errors** use RFC 9457 problem details, plus a stable `code` and a `request_id`.
3. **Lists** use cursor pagination: `limit` (default 25, maximum 100) and `cursor`.
4. **Fields** are `snake_case`. Times are UTC in ISO 8601. Money is in minor units with a currency code.
5. **IDs** shown outside are UUIDv7.
6. **Creates that cost money or send a message** require an `Idempotency-Key`.
7. **Failed validation returns 422.** 400 is for requests that can't be read.
8. **Breaking changes** need a new version in the path, and the old one stays for at least 90 days.

## Not decided yet

When the work depends on one of these, ask. Don't assume. Then record the answer above.

- Who uses the API: only our own apps, or outside developers too
- Rate limits for each kind of client
- How webhooks are signed and retried

At the end, list the contract changes and say whether each could break an existing client.

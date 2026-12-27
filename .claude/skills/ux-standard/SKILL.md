---
name: ux-standard
description: Apply the project's interface decisions when designing, building or reviewing screens, forms, components, interface text or emails to users.
---

# UX standard

- **Owner:** not set
- **Source:** proposed defaults, not yet confirmed. Tailor with `/set-up-policy-skill`
- **Reviewed:** not yet

General usability and accessibility practice is assumed and isn't repeated here. This file holds only what **this project** has decided.

## Decisions

1. **Accessibility target:** WCAG 2.2 AA, on every screen.
2. **Smallest width:** 320 px.
3. **Reversible actions offer undo** and don't ask for confirmation. Actions that can't be undone ask, and name what will be affected.
4. **All interface text is in translation files,** even with one language.
5. **A screen is finished** when every state in the spec has a screenshot in the PR, and the flow was completed using only the keyboard.

## Not decided yet

When the work depends on one of these, ask. Don't assume. Then record the answer above.

- Component library and where the design tokens live
- Languages, and which one is written first
- Tone of voice, with two or three real examples
- Supported browsers and devices
- Dark mode: yes or no

At the end, show the screenshots and list anything not checked. Only real users can show whether it is easy to use.

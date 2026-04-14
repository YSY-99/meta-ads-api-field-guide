# Contributing

This guide improves when people share what broke in production. Here's how to contribute well.

## What makes a good contribution

- **A new failure mode**: you hit an error code/subcode not documented here, with a minimal reproduction.
- **A deprecation update**: Meta released a new version or marked something for removal.
- **A quota/limit number**: you tested an undocumented limit (e.g. concurrent async jobs).
- **A workaround**: you found a cleaner way to do something already in the guide.

## What doesn't fit

- Generic "best practices" without numbers or repro steps.
- Tutorials on Ads Manager UI (this is an API guide).
- Vendor-specific solutions (use MCP / Fivetran / Supermetrics / etc. — we stay platform-neutral).
- Marketing advice (CRO, copy, targeting strategy) — out of scope.

## Format

When reporting a new pitfall:

```markdown
## Pitfall N: [one-line title]

**Symptom**: [what you see — error message, subtle wrong behavior]
**Trigger**: [what causes it]
**Version**: [Marketing API vXX.0 when reproduced]
**Fix**: [what works]
**Source**: [link to GitHub issue, Meta docs, or thread]
```

## Sensitive data

- No ad account IDs, page IDs, pixel IDs, audience IDs from real accounts.
- No customer data, PII, or spend numbers that identify a business.
- Placeholder IDs: `act_YOUR_ACCOUNT_ID`, `YOUR_PAGE_ID`, etc.
- Example URLs: `https://example.com`, not real landing pages.

## Versioning

Each doc page carries a `last_verified` note (e.g. `v24.0, Oct 2025`). When you update a page for a newer version, update that note.

## Process

1. Fork → branch → edit.
2. Open PR with a clear title (`fix: correct budget change error subcode` not `update docs`).
3. One logical change per PR.
4. PR description includes: what changed, why, which Meta API version you verified on.

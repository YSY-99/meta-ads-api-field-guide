# Changelog

All notable changes to this guide. Format: `YYYY-MM-DD` + Meta API version verified.

---

## 2026-04-14 — Initial release (v24.0)

### Added
- Rate Limits (formula, scoring, headers, three parallel limits)
- Insights API (unique metrics, breakdowns, attribution windows, async workflow)
- Budgets & Learning Phase (4/hour rule, 20% scaling cap, reset triggers)
- Creatives & DCO (asset_feed_spec limits, cross-account hash trap, DLO)
- Deprecations Timeline 2026 (v24 removed, v25 breaking changes)
- Error Codes Cheatsheet (code + subcode → fix)
- Pitfalls (15 production failures with symptom/trigger/fix)
- Cross-account Operations (what's scoped, transfer patterns, Copy API limits)
- Ecosystem & Tools (SDK vs MCP vs ETL comparison, decision tree)
- Cookbook (10 end-to-end recipes: launch, audit, scale, migrate, cross-account)
- Breakdown Effect (why "bad" segments are your best spend)
- Related Resources (curated 50+ repos categorized: SDKs, MCP servers, CAPI, Ad Library, ETL, awesome lists)
- Conversions API (EMQ targets, deduplication, PII hashing, implementation paths)
- Code examples: rate-limit monitor, multi-ID fetch, async insights, batch with JSONPath
- Checklists: pre-campaign (v24-compliant), mass operations, cross-account copy

---

## How to version going forward

- **Quarterly**: review all docs against the latest Marketing API release. Bump `last_verified` header per doc.
- **On breaking changes**: add an entry here and update affected pages.
- **On new pitfalls**: add to `docs/07-pitfalls.md` and note the source (GitHub SDK issue, Meta thread).

# Deprecations Timeline 2026

> `last_verified: Marketing API v24.0 (October 2025)`

Meta ships quarterly releases and each one breaks something. This doc is the running list of what's changing and by when. Review before starting new campaign work; check again before quarterly releases.

---

## 🔴 Already broken (v24.0 — October 8, 2025)

### Legacy campaign types

- **ASC** (Advantage Shopping Campaigns) — cannot create new via API
- **AAC** (Advantage App Campaigns) — cannot create new via API
- Existing ASC/AAC continue running; migrate via the `migrate_to_advantage_plus` field

### Placements

- **Facebook video feeds** placement (`facebook_positions: ["video_feeds"]`) removed. Attempting to include it returns an error.

### Creative & targeting fields

| Old | New |
|---|---|
| `instagram_actor_id` | `instagram_user_id` |
| `effective_instagram_story_id` | `effective_instagram_media_id` |
| `exclusions.custom_audiences` (nested) | `excluded_custom_audiences` (top-level in targeting) |

### Other removals

- **Click-to-Messenger lead gen** via API — Ads Manager UI only
- **STANDARD_ENHANCEMENTS** creative bundle preview
- **`overlay_url`** on `GET /{live_video_id}`

### Behavior changes

- WhatsApp templates pagination now returns a specific error when cursors are stale — restart `GET` without `before`/`after`
- WhatsApp message-status webhooks omit the `conversation` object (except free-entry-point conversations)

→ [v24.0 Release Notes](https://developers.facebook.com/blog/post/2025/10/08/introducing-graph-api-v24-and-marketing-api-v24/)

---

## 🟡 Approaching

### January 6, 2026 — Detailed targeting interests consolidation

A set of interest IDs will stop being available for **new** campaigns, and eventually for existing ones. Affected interests typically include long-tail niche segments that will merge into broader categories.

**Action**:
- Audit active campaigns using `GET /{adset_id}?fields=targeting{interests}` — list IDs in use
- Check [Meta's interest deprecation announcement](https://developers.facebook.com/docs/marketing-api/marketing-api-changelog/versions/) before this date
- Prepare replacement interest IDs before existing campaigns are affected

### January 26, 2026 — Metric deprecations

- **10-second video metrics** deprecated: `video_10_sec_watched_actions`, `cost_per_10_sec_video_view`, and variants
- **Graph API v18.0** deprecated (we're on v24; non-issue if you've upgraded)

**Replacements**: `video_30_sec_watched_actions`, engagement metrics, ThruPlay.

### Q1 2026 — **Marketing API v25.0** (BREAKING)

The big one.

- **ASC/AAC fully removed** across all versions. Cannot be created under any v.
- Field `existing_customer_budget_percentage` removed alongside ASC.
- `smart_promotion_type` values unified as `GUIDED_CREATION`.

**Migration path for existing ASC campaigns**:

| Method | Preserves campaign_id? | Preserves social proof? |
|---|---|---|
| `migrate_to_advantage_plus` = `COPY_AND_MIGRATE` | ❌ (new ID) | ❌ |
| `migrate_to_advantage_plus` = `MIGRATE_ONLY` | ✅ | ✅ |
| Manual via Ads Manager | ✅ | ✅ |

**Prefer `MIGRATE_ONLY`** — keeps history, campaign_id, accumulated learning.

### May 21, 2026 — Graph API v19.0 deprecated

If you haven't moved to v24+ by now, you have a problem.

---

## 🟢 New capabilities worth adopting

### Advantage+ unified structure (v24+)

Advantage+ consolidates ASC, AAC, and standard campaigns into one structure. Three automation components:

1. **Advantage+ budget** (campaign-level CBO)
2. **Advantage+ audience** (targeting automation)
3. **Advantage+ placement** (all eligible placements)

Query `campaign{advantage_state}` to see status:
- `ADVANTAGE_PLUS_SALES`
- `ADVANTAGE_PLUS_APP`
- `ADVANTAGE_PLUS_LEADS`

Campaigns with all three enabled get preferential delivery optimization on most accounts.

### Copy API with creative edits (May 2025+)

`POST /{id}/copies` now supports modifying creative fields during copy. Useful for bulk localization — copy a proven ad set, swap the creative for a localized version, all in one request.

### Use Case objectives (ODAE)

Use the **Outcome-Driven Ad Experience** objective format:

```python
objective = "OUTCOME_SALES"         # not "CONVERSIONS"
objective = "OUTCOME_TRAFFIC"       # not "LINK_CLICKS"
objective = "OUTCOME_LEADS"         # not "LEAD_GENERATION"
objective = "OUTCOME_ENGAGEMENT"
objective = "OUTCOME_AWARENESS"
objective = "OUTCOME_APP_PROMOTION" # not "APP_INSTALLS"
```

Legacy objectives still work but new optimization features ship only for ODAE.

---

## Checklist: v24.0+ compliant campaign creation

- [ ] `objective` in ODAE format (`OUTCOME_*`)
- [ ] `excluded_custom_audiences` at top-level of `targeting`, not inside `exclusions`
- [ ] `instagram_user_id` (not `instagram_actor_id`)
- [ ] No `facebook_video_feeds` in placements
- [ ] `asset_feed_spec` respects 10/10/5/5/5 limits, single `ad_format`
- [ ] `regional_regulated_categories` set for applicable regions (Singapore/Taiwan)
- [ ] DSA beneficiary and payor set (EU / EEA compliance)
- [ ] Not creating ASC or AAC — use Advantage+ instead

---

## How to stay ahead

1. **Follow [Marketing API release notes](https://developers.facebook.com/docs/marketing-api/marketing-api-changelog/versions/)** — quarterly releases, Oct/Jan/Apr/Jul
2. **Subscribe to [Meta Developer blog](https://developers.facebook.com/blog/)** — major announcements get a blog post
3. **Review this doc each quarter**, bump `last_verified` header
4. **Test migration paths before deadlines** — v25 ASC/AAC removal will catch accounts off-guard

---

## Sources

- [Marketing API Changelog (all versions)](https://developers.facebook.com/docs/marketing-api/marketing-api-changelog/versions/)
- [Graph API Changelog](https://developers.facebook.com/docs/graph-api/changelog)
- [v24.0 Release Notes](https://developers.facebook.com/blog/post/2025/10/08/introducing-graph-api-v24-and-marketing-api-v24/)
- [ASC/AAC deprecation analysis (PPC.land)](https://ppc.land/meta-deprecates-legacy-campaign-apis-for-advantage-structure/)
- [Copy API with creative edits (May 2025)](https://developers.facebook.com/blog/post/2025/05/28/you-can-now-change-creative-fields-when-duplicating-ads-with-ad-copies-api/)

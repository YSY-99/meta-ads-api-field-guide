# Checklist: Cross-Account Copy

Before copying a campaign or creative from one ad account to another. This is where silent failures happen.

---

## Pre-flight: what's scoped per-account vs global

You'll need to substitute these when crossing accounts:

- [ ] `image_hash` — re-upload files to target account
- [ ] `video_id` — re-upload videos
- [ ] `pixel_id` in `promoted_object` — use target account's pixel
- [ ] Custom audience IDs (`custom_audiences`, `excluded_custom_audiences`)
- [ ] `page_id` — must be accessible to token in target context
- [ ] `instagram_user_id` — must be accessible to token

And the account itself:
- [ ] `attribution_spec` can change with destination's default — copy literally from donor
- [ ] `regional_regulated_categories` may differ if accounts are in different regions
- [ ] `dsa_beneficiary`, `dsa_payor` — target account's legal entity

## Fetching the donor

- [ ] Pull campaign with all relevant fields: `objective,bid_strategy,spend_cap,special_ad_categories,status`
- [ ] Pull ad sets with nested fields: `name,targeting,daily_budget,optimization_goal,billing_event,attribution_spec,promoted_object,regional_regulated_categories,dsa_beneficiary,dsa_payor`
- [ ] Pull ads with creative: `name,creative{object_story_spec,url_tags,image_hash,asset_feed_spec}`
- [ ] Download each image file to local storage (not just hash)
- [ ] Download each video file (if applicable)

## Uploading to target

- [ ] Upload images via `POST /{target_account}/adimages` — get target-scoped hashes
- [ ] Upload videos via `POST /{target_account}/advideos` with `title={filename}`
- [ ] Verify each upload returned a hash / video_id before creating ads
- [ ] Spot-check: fetch `GET /{new_hash}/adimages?fields=url` and confirm correct image

## Substitutions — don't forget any

- [ ] Replace every `image_hash` in creative specs with target-account value
- [ ] Replace `page_id` if donor's page isn't accessible in target
- [ ] Replace `instagram_user_id` if applicable
- [ ] Replace `pixel_id` in `promoted_object`
- [ ] Replace `custom_audiences` and `excluded_custom_audiences` IDs
- [ ] Replace `dsa_beneficiary` and `dsa_payor` if accounts belong to different entities

## Targeting gotchas

- [ ] Use `excluded_custom_audiences` (top-level), NOT `exclusions.custom_audiences` (deprecated)
- [ ] Remove explicit placements if using Advantage+ — or validate all placement names against current valid list
- [ ] Re-verify `locales` codes are correct for target audience language
- [ ] Keep `attribution_spec` identical to donor — don't silently upgrade windows

## Creation order

1. Campaign (PAUSED)
2. Ad sets (PAUSED), capturing new IDs
3. Ads (PAUSED) referencing new adset IDs and new creative specs

Parallel creation of ads within an adset is safe; parallel creation of adsets hits `total_cputime` limits faster.

## Post-copy verification

- [ ] Count check: donor had X ads, target has X ads
- [ ] Visual check: preview at least one ad per adset — watch for the "image hash silently wrong" trap
- [ ] Audit log: record source → target mapping (donor campaign ID → target campaign ID, and same for each ad set and ad)
- [ ] Verify ad set targeting in Ads Manager — estimated audience size should be non-zero
- [ ] Verify no DSA or compliance warnings in Ads Manager UI

## Known page permission failures

If you get `code 10, subcode 1341012` on ad creation:

- [ ] Confirm token has access to the `page_id` in Business Manager → System Users → Assigned Pages
- [ ] Try a known-working fallback page from your per-account notes
- [ ] Document the broken page for future sessions (keeps you from hitting it again)

## Decision: Copy API vs manual rebuild

Use `POST /{campaign_id}/copies` with `deep_copy: true` when:
- Source and target are the SAME ad account (within one account, Copy API is great)
- You want to preserve social proof on shared creative IDs

Use manual rebuild when:
- Crossing ad account boundaries (Copy API doesn't work cross-account)
- You need to swap multiple account-scoped IDs during the process
- You're localizing creatives during the copy

## Do NOT use Copy API when crossing accounts

The `POST /{id}/copies` endpoint only works within a single ad account. Don't waste time on it for cross-account workflows.

---

## Final step

After everything is created and verified:

- [ ] Update your per-account notes with anything new you learned (working page IDs, pixel IDs, audience IDs)
- [ ] If a new failure mode appeared, add it to your pitfalls doc with symptom + fix

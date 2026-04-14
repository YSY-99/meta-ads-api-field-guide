# Checklist: Pre-Campaign Creation (v24.0+ compliant)

Run through this before `POST`ing a new campaign. Designed for Marketing API v24.0; review when a new version ships.

---

## Objective & structure

- [ ] `objective` uses ODAE format: `OUTCOME_SALES`, `OUTCOME_TRAFFIC`, `OUTCOME_LEADS`, `OUTCOME_ENGAGEMENT`, `OUTCOME_AWARENESS`, `OUTCOME_APP_PROMOTION`
- [ ] **Not** creating ASC (Advantage Shopping) — removed in v24; use Advantage+ with sales objective
- [ ] **Not** creating AAC (Advantage App Campaign) — same fate
- [ ] Status set to `PAUSED` at every level (campaign, ad set, ad)

## Budget

- [ ] `daily_budget` meets account minimum for chosen `optimization_goal`
- [ ] `lifetime_budget` ≥ `daily_minimum × days` if using lifetime
- [ ] `bid_strategy` set explicitly (`LOWEST_COST_WITHOUT_CAP` is a safe default)
- [ ] `spend_cap` at campaign level if you want a hard ceiling
- [ ] Budget values in **currency minor units** (cents, groszy, etc.) — not dollars

## Targeting

- [ ] `excluded_custom_audiences` at top level of `targeting` — NOT inside `exclusions` (deprecated)
- [ ] Custom audience IDs verified accessible in this account
- [ ] `geo_locations` uses country codes you've validated (e.g. `["US", "GB"]`)
- [ ] `locales` use verified numeric codes (don't guess — query `/search?type=adlocale`)
- [ ] For worldwide targeting: `regional_regulated_categories` includes `"SINGAPORE_UNIVERSAL"` and `"TAIWAN_UNIVERSAL"`
- [ ] No explicit `facebook_video_feeds` placement (removed in v24)
- [ ] If targeting housing/employment/credit/social-issues: `special_ad_categories` set on campaign

## DSA compliance (EU / EEA / regulated regions)

- [ ] `dsa_beneficiary` set to legal entity name
- [ ] `dsa_payor` set to legal entity name
- [ ] Consistent with what's declared in Business Manager

## Creative

- [ ] `page_id` verified accessible to this token in this account
- [ ] `instagram_user_id` set (not the deprecated `instagram_actor_id`)
- [ ] `image_hash` belongs to THIS ad account (re-upload if transferring)
- [ ] Video ads have thumbnail via `image_hash` or `image_url` in `video_data`
- [ ] `asset_feed_spec` respects limits: ≤ 10 images, ≤ 10 videos, ≤ 5 bodies, ≤ 5 titles, ≤ 5 CTAs, 30 total
- [ ] `ad_format` is `SINGLE_IMAGE` or `SINGLE_VIDEO` (not both)
- [ ] `url_tags` UTM pattern uses placeholders: `{{campaign.id}}`, `{{adset.id}}`, `{{ad.id}}`, `{{placement}}`
- [ ] CTA type is valid: `LEARN_MORE`, `SHOP_NOW`, `SIGN_UP`, `DOWNLOAD`, `GET_OFFER`, etc.

## Tracking

- [ ] `promoted_object.pixel_id` is THIS account's pixel
- [ ] `promoted_object.custom_event_type` matches the events tracked by that pixel
- [ ] `attribution_spec` copied literally from donor (if duplicating) — don't "upgrade" `1d_click` to `7d_click`

## Post-creation verification

- [ ] Visual check: load at least one ad in preview or Ads Manager to confirm correct image rendered
- [ ] Confirm ad set shows non-zero estimated audience size
- [ ] Confirm no delivery warnings in Ads Manager UI
- [ ] Log campaign/adset/ad IDs to your tracking system

---

## Common first-time failures (check if errors appear)

| Error hint | Check |
|---|---|
| "Invalid parameter" | `error_user_title` — usually names the specific field |
| "Budget is too low" | Compare to `GET /{account}/min_daily_budget` |
| "No permission to access this profile" | Page or IG user not in token scope |
| "Invalid placement" | `facebook_video_feeds` or Instagram `search` position |
| "Special ad category required" | Housing/Employment/Credit/Social — set `special_ad_categories` |
| "Attribution window not available" | Specify `action_attribution_windows` explicitly |

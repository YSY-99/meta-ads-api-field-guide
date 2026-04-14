# Pitfalls — What Official Docs Don't Warn You About

> `last_verified: Marketing API v24.0 (October 2025)`

These are the production failures that cost hours to diagnose the first time. Each entry: symptom, trigger, fix.

---

## Pitfall 1: Attribution window silently changes when copying campaigns

**Symptom**: Cost per purchase spikes or drops ~30% after copying a campaign from another account.

**Trigger**: When duplicating a campaign manually or via API, `attribution_spec` defaults to the destination account's default, which may be `7d_click` even if the source was `1d_click`.

**Fix**: Always read `attribution_spec` from the donor ad set and set it explicitly on the copy:

```python
donor = requests.get(f".../{donor_adset_id}?fields=attribution_spec", ...)
target_params["attribution_spec"] = json.dumps(donor.json()["attribution_spec"])
```

Don't trust defaults.

---

## Pitfall 2: Image hash "works" cross-account but shows wrong image

**Symptom**: API creation succeeds, ad shows a placeholder or unrelated image.

**Trigger**: You used an `image_hash` from another ad account. The hash is valid format but not accessible in this account.

**Fix**: Re-upload the original file to the target account's `/adimages` endpoint. The deterministic hash means you'll get the same hash back — but now it's valid.

**How to detect**: Visually verify all ads after bulk creation, or fetch `creative{image_url}` and compare.

See [cross-account operations](08-cross-account-operations.md).

---

## Pitfall 3: Page permission: "No permission to access this profile"

**Symptom**: Ad creation returns `code 10, subcode 1341012` — "You don't have required permission to access this profile."

**Trigger**: The `page_id` (or `instagram_user_id`) referenced in `object_story_spec` isn't accessible to your access token, even if it's in the same Business Manager.

**Fix**:
- Confirm the token has access to the specific page in Business Manager → Users → System Users → Assigned Pages
- Use a different page you know the token can access
- Don't copy `page_id` from a donor campaign blindly — they may have used a page you don't have access to

---

## Pitfall 4: `exclusions.custom_audiences` in targeting fails

**Symptom**: Campaign creation fails with targeting validation error.

**Trigger**: Using the old nested `exclusions.custom_audiences` path in `targeting`.

**Fix**: Move to the top-level `excluded_custom_audiences`:

```python
# Wrong (pre-v22, deprecated)
"targeting": {
    "exclusions": {"custom_audiences": [{"id": "..."}]}
}

# Right (v22+)
"targeting": {
    "excluded_custom_audiences": [{"id": "..."}]
}
```

---

## Pitfall 5: Instagram position `"search"` is invalid

**Symptom**: `code 100, subcode 1815508` — "Invalid value for placement field `instagram_positions`"

**Trigger**: Including `"search"` in explicit Instagram placements. It's not a valid position.

**Fix**: Either remove explicit `publisher_platforms` / `instagram_positions` / `facebook_positions` entirely (let Advantage+ pick), or use only validated positions like `stream`, `story`, `explore`, `reels`, `profile_feed`.

General lesson: **donor targeting specs often include fields not compatible with new accounts**. Re-validate before copying.

---

## Pitfall 6: Budget change 5th time in an hour blocks the ad set

**Symptom**: Budget update returns `subcode 1487225`. Ad set frozen for 60 min.

**Trigger**: More than 4 changes to `daily_budget` or `lifetime_budget` within a rolling hour.

**Fix**: Rate-limit budget changes to 4/hour per ad set. For real-time scaling scripts, consolidate decisions into hourly batches.

---

## Pitfall 7: Budget change > 20% resets learning phase

**Symptom**: CPA spikes for 2–5 days after a seemingly innocent scaling move.

**Trigger**: Increasing (or decreasing) budget by more than 20% resets the Learning Phase. Algorithm discards accumulated signal.

**Fix**: Scale in ≤ 20% increments every 3–4 days. To scale from $100 to $200: `$100 → $120 → $144 → $173 → $200`. Wait between increments.

See [Budgets & Learning Phase](03-budgets-and-learning-phase.md).

---

## Pitfall 8: Swapping creative in an existing ad set kills performance

**Symptom**: Previously stable ad set goes into Learning Limited after adding new creative.

**Trigger**: Editing an existing ad or swapping the ad set's creative resets the Learning Phase.

**Fix**: **Duplicate the ad set** via `POST /{adset_id}/copies` with `deep_copy: true`, then add new creative to the duplicate. Original keeps its learning, new ads learn in the duplicate.

---

## Pitfall 9: `curl -F` silently fails on paths with parentheses

**Symptom**: Image upload via curl returns empty response, looks like a rate limit but isn't.

**Trigger**: Source file path contains parentheses or spaces: `/folder (v2)/image.jpg`.

**Fix**: Copy to a clean path first:

```python
subprocess.run(["cp", problematic_path, "/tmp/upload.jpg"])
# then upload /tmp/upload.jpg
```

---

## Pitfall 10: SDK cursor auto-pagination silently triggers rate limits

**Symptom**: Insights query with `while cursor.has_next()` or `load_next_page()` crashes at ~25 pages with "User request limit reached."

**Trigger**: The official Python SDK's automatic pagination makes N silent HTTP calls, each counting against rate limit.

**Fix**: Manual pagination with explicit sleeps:

```python
url = f".../act_{id}/insights?fields=...&limit=100"
while url:
    resp = requests.get(url, params={"access_token": TOKEN})
    process(resp.json()["data"])
    url = resp.json().get("paging", {}).get("next")
    time.sleep(0.5)
```

Or read `X-Business-Use-Case-Usage` and back off adaptively.

→ [SDK Issue #446](https://github.com/facebook/facebook-python-business-sdk/issues/446)

---

## Pitfall 11: Unique metrics + long date range = silent failures

**Symptom**: Insights query returns successfully but `reach` field is missing from every row.

**Trigger**: `x-Fb-Ads-Insights-Reach-Header` hit 100%. Meta silently omits reach-related fields.

**Fix**: Query unique metrics separately with ≤ 28 day window. Cache historical reach; don't re-fetch.

---

## Pitfall 12: `action_breakdowns` + `time_increment` explodes row count

**Symptom**: Query that works for one day fails for a week with "Please reduce the amount of data."

**Trigger**: Each `action_breakdown` multiplies rows. `time_increment=1` multiplies by days. Combined with multiple breakdowns at account level, row count can 100×.

**Fix**: Split by day, fetch per-ad-account, or raise granularity to ad set / campaign level.

---

## Pitfall 13: DSA compliance fields silently missing

**Symptom**: Ads created via API don't show compliance info in Ads Manager; some may auto-pause in regulated regions.

**Trigger**: Creating ad sets without `regional_regulated_categories`, `dsa_beneficiary`, `dsa_payor` in regions that require them (e.g. EU, Singapore, Taiwan).

**Fix**: Always include these on ad set creation if your ads serve in regulated regions:

```python
{
  "regional_regulated_categories": ["SINGAPORE_UNIVERSAL", "TAIWAN_UNIVERSAL"],
  "dsa_beneficiary": "Your Legal Entity Name Ltd",
  "dsa_payor": "Your Legal Entity Name Ltd"
}
```

---

## Pitfall 14: Rebuilding when you should be incrementing

**Symptom**: 100 API calls, 3 minutes of rate-limit cooldown, to accomplish what 29 calls could do.

**Trigger**: When 50 of 70 ads are already created correctly, but you discover 20 are missing, the instinct is to delete everything and rebuild "cleanly." Don't.

**Fix**: Incremental approach. Delete, recreate, and redistribute only the affected subset. Reserve full rebuilds for cases where the structure itself is wrong.

**Rule of thumb**: if > 50% of planned objects already exist correctly, add the missing ones. Under 50%, consider a rebuild.

---

## Pitfall 15: `effective_status` vs `status` — filtering by status is a lie

**Symptom**: You filter campaigns by `status=ACTIVE` and get results, but nothing is actually delivering. CPA reports show zero spend for "active" campaigns.

**Trigger**: The writable `status` field is independent of `effective_status`. A campaign can have `status=ACTIVE` while `effective_status=CAMPAIGN_PAUSED` (parent paused), `PENDING_REVIEW`, `DISAPPROVED`, `WITH_ISSUES`, `PENDING_BILLING_INFO`, or `IN_PROCESS`.

**Fix**: Filter on `effective_status` when you care about actual delivery. `status` only tells you what the user intended; `effective_status` tells you what's actually happening.

```python
params = {
    "filtering": json.dumps([
        {"field": "effective_status", "operator": "IN", "value": ["ACTIVE"]}
    ])
}
```

---

## Pitfall 16: `data_access_expires_at` invalidates tokens silently

**Symptom**: Token "works" (non-expired per `expires_at`), but API calls return empty data or permission errors.

**Trigger**: `data_access_expires_at` is a separate lifetime from `expires_at`. It expires ~90 days after the user's last interaction with the app, even if the token itself is still valid. Calls silently return empty.

**Fix**: Check both fields via `/debug_token`:

```python
resp = requests.get(
    "https://graph.facebook.com/v24.0/debug_token",
    params={"input_token": token, "access_token": f"{APP_ID}|{APP_SECRET}"}
)
data = resp.json()["data"]
# Both must be in the future
if data["data_access_expires_at"] < time.time() or data["expires_at"] < time.time():
    # Re-auth needed
    ...
```

System user tokens typically don't have this issue — they're tied to business assets, not user activity. If you're relying on a user token for long-running automation, switch to a system user token.

---

## Pitfall 17: CBO campaigns silently ignore adset-level budgets

**Symptom**: You set `daily_budget` on an ad set inside a CBO campaign. Meta accepts the request. The budget is never applied.

**Trigger**: Campaign Budget Optimization (CBO) moves the budget to campaign level. Ad-set-level `daily_budget` / `lifetime_budget` is silently ignored when the parent campaign has `budget_optimization: true` or any campaign-level budget set.

**Fix**: Detect CBO via campaign fields (`daily_budget` or `lifetime_budget` present on the campaign = CBO), and if CBO, use ad-set-level controls like:
- `daily_min_spend_target`
- `daily_spend_cap`
- `lifetime_min_spend_target`
- `lifetime_spend_cap`
- `bid_constraints` (for Min ROAS)

These are the only per-adset budget levers under CBO. Don't try to set a raw budget.

---

## Pitfall 18: Daily budget silently spends up to 1.25×

**Symptom**: Set `daily_budget: 10000` ($100 USD). Daily spend reports $115-$125.

**Trigger**: Meta allows up to **25% overspend** on high-opportunity days and balances it down on low-opportunity days. Weekly spend averages to your daily × 7, but any single day can be 125%.

**Fix**: For hard daily ceilings, use `daily_spend_cap` (different from `daily_budget` — hard cap, not target). For strict overall limits, set `spend_cap` at campaign level.

---

## Pitfall 19: The `retention_seconds` vs `retention_days` trap in Custom Audiences

**Symptom**: You set `retention_days=90` on a Website Custom Audience. Users age out earlier than expected — at ~30 days.

**Trigger**: CAs have TWO retention fields:
- `retention_days` — audience-level (the one most docs show)
- `retention_seconds` inside individual rules — rule-level, much more granular and OVERRIDES the audience-level value

If a rule specifies `retention_seconds: 2592000` (30 days), users matching that rule age out at 30 days regardless of the audience-level `retention_days: 90`.

**Fix**: Check both when debugging unexpected audience sizes. Set `retention_seconds` inside rules only when you need tighter retention than the audience-wide value.

---

## Pitfall 20: System User token generation silently fails without BM verification

**Symptom**: You try to generate a system user token via `/{system_user_id}/access_tokens` and get a cryptic error. Or worse, a token is returned but every call fails with code 2635.

**Trigger**: Advanced permissions like `ads_management`, `business_management`, `leads_retrieval` require:
1. App Review completed for each permission
2. Business Verification of the BM that owns the app

Missing either → token is either unissued or issued-but-useless.

**Fix**:
- Check BM verification status: `GET /{business_id}?fields=verification_status`
- Check app permissions: Developer Portal → App Review → Approved Permissions
- If in development, apps can use their own BM's assets without verification — test there first

---

## Pitfall 21: `reach` metric silently drops for queries > 13 months with breakdowns

**Symptom**: Insights query with `reach` field and breakdowns returns normally, but `reach` is missing or zero for date ranges extending past 13 months from today.

**Trigger**: June 10, 2025 cutoff — Meta no longer computes reach with breakdowns for historical data older than 13 months. Silent drop, not an error.

**Fix**: For historical reach analysis beyond 13 months:
- Remove breakdowns (plain reach still works)
- Use async jobs (the `x-Fb-Ads-Insights-Reach-Throttle` caps these at 10/day)
- Accept the 13-month horizon and plan analysis windows accordingly

---

## Pitfall 22: Attribution window aggregation makes metrics disappear

**Symptom**: Insights response has the field but value is `0` or null, even though you know conversions happened.

**Trigger**: Meta can't aggregate across multiple attribution settings when they conflict. If your account default is `7d_click` and the campaign uses `1d_click`, aggregated insights return empty.

**Fix**: Always specify attribution windows explicitly on insights calls:

```python
params = {
    "action_attribution_windows": json.dumps([
        "1d_click", "7d_click", "1d_view"
    ])
}
```

Without this, Meta falls back to defaults which may not match what your campaigns are actually running with.

---

## Pitfall 23: "Deleted" creatives still show in historical BQ / data warehouse

**Symptom**: You deleted ads in Ads Manager because of policy rejections. They no longer appear in API listings. But your warehouse still has spend data for them from before deletion.

**Trigger**: Your automation tries to "restore top spenders" by querying current Meta API — the deleted ones don't show.

**Fix**: For historical analysis of top performers, query your **warehouse** (spend, impressions), not the live Meta API. The warehouse has full history; the live API only shows current state.

---

## Contributing a new pitfall

Found one not on this list? PR welcome. Format: symptom → trigger → fix, with a link to source (GitHub issue, Meta forum thread, etc.) if possible.

---

## Sources

- [GitHub: facebook-python-business-sdk issues](https://github.com/facebook/facebook-python-business-sdk/issues)
- [Meta Developer Community forums](https://developers.facebook.com/community/)
- [Supermetrics query optimizations](https://docs.supermetrics.com/docs/facebook-ads-query-optimizations-to-reduce-errors)
- Collected from production incidents across multiple ad accounts

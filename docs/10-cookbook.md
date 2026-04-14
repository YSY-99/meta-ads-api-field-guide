# Cookbook: Complete Recipes

> `last_verified: Marketing API v24.0 (October 2025)`

Copy-paste starting points for the most common Meta Ads automation tasks. Each recipe shows the full workflow — what to fetch, what to create, what to verify — not just the API call.

---

## Recipe 1: Launch a campaign end-to-end

**Goal**: Create a campaign with 3 ad sets × 5 ads each, all PAUSED, ready to activate manually.

### Steps

1. **Verify token & account access** (one-time)
   ```python
   resp = requests.get(
       f"https://graph.facebook.com/v24.0/{account_id}",
       params={"fields": "name,account_status,currency,timezone_name,business",
               "access_token": TOKEN}
   )
   ```
   Expect `account_status: 1` (active). If `2` or `3`, account is restricted.

2. **Get campaign numbering** (across accounts if shared pool)
   See [`examples/multi_id_fetch.py`](../examples/multi_id_fetch.py) — one call across all accounts.

3. **Validate creative assets locally**
   - All images exist as files, paths don't have parentheses/spaces (copy to `/tmp/` if they do)
   - All videos have local source files (for thumbnails)

4. **Upload images to target account**
   ```python
   for local_path in images:
       resp = requests.post(
           f"https://graph.facebook.com/v24.0/{account_id}/adimages",
           files={"filename": (name, open(local_path, "rb"))},
           data={"access_token": TOKEN}
       )
       # save resp.json()["images"]["..."]["hash"]
   ```
   Hashes are account-scoped and deterministic (re-runs are safe).

5. **Create campaign (PAUSED)**
   ```python
   campaign_resp = requests.post(
       f"https://graph.facebook.com/v24.0/{account_id}/campaigns",
       data={
           "name": "brand_001_launch_EN",
           "objective": "OUTCOME_SALES",       # ODAE format (not "CONVERSIONS")
           "status": "PAUSED",
           "special_ad_categories": "[]",
           "bid_strategy": "LOWEST_COST_WITHOUT_CAP",
           "access_token": TOKEN,
       }
   )
   campaign_id = campaign_resp.json()["id"]
   ```

6. **Create ad sets in batch** (see [`examples/batch_jsonpath.py`](../examples/batch_jsonpath.py))

7. **Distribute creatives: round-robin by concept**
   When ads are split across ad sets, rotate by concept (extract from ad name) rather than sequentially. Prevents creative fatigue in single ad sets.

8. **Create ads**, 1 per creative, referencing the ad set ID from step 6.

9. **Verify**
   - Count: campaigns = 1, ad sets = 3, ads = 15
   - Preview one ad visually in Ads Manager (the silent image-hash bug)
   - Estimated audience size non-zero on each ad set

### Common failures during launch

- Creative shows placeholder image → you used a hash from a different account. Re-upload.
- "No permission to access profile" → `page_id` or `instagram_user_id` not in token scope. See [pitfall 3](07-pitfalls.md#pitfall-3-page-permission-no-permission-to-access-this-profile).
- "Invalid placement" → `facebook_video_feeds` removed in v24, or Instagram `search` not a valid position.

---

## Recipe 2: Audit an ad account (daily / weekly)

**Goal**: Generate a summary of campaign performance with minimum API calls.

```python
# ONE call gets campaign-level insights for the whole account
resp = requests.get(
    f"https://graph.facebook.com/v24.0/{account_id}/insights",
    params={
        "level": "campaign",
        "date_preset": "last_7d",           # cached by Meta, faster than custom range
        "fields": "campaign_id,campaign_name,spend,impressions,clicks,ctr,cpc,actions,action_values",
        "filtering": json.dumps([
            {"field": "spend", "operator": "GREATER_THAN", "value": 0}
        ]),
        "action_attribution_windows": '["1d_click","7d_click"]',
        "limit": 100,
        "access_token": TOKEN,
    }
)
```

That's the whole audit. Don't loop per-campaign.

### Drilling into a specific campaign

Only pull ad-level data for campaigns that need investigation:

```python
# Ad-level only for the campaigns you care about
resp = requests.get(
    f"https://graph.facebook.com/v24.0/{campaign_id}/insights",
    params={
        "level": "ad",
        "date_preset": "last_7d",
        "fields": "ad_id,ad_name,spend,ctr,actions",
        "limit": 200,
        "access_token": TOKEN,
    }
)
```

### Red flags to scan for

- CTR < 0.5% → creative fatigue
- Spend up 2× WoW with stable CPA → scale opportunity
- CPA up 50%+ WoW → learning reset? Check for recent edits
- No conversions but high impressions → attribution issue or wrong pixel

---

## Recipe 3: Bulk-add 25 ads to an existing campaign

**Goal**: Restore deleted creatives to their original ad sets. Classic incremental operation.

This is where most people mistakenly rebuild from scratch. Don't. [Pitfall 14.](07-pitfalls.md#pitfall-14-rebuilding-when-you-should-be-incrementing)

### Steps

1. Fetch current state: which ads exist in which ad sets
   ```python
   resp = requests.get(
       f"https://graph.facebook.com/v24.0/{campaign_id}/ads",
       params={"fields": "name,adset_id", "limit": 100, "access_token": TOKEN}
   )
   existing_by_adset = {}  # adset_id -> [names]
   ```

2. Compare against warehouse / source of truth list — find the delta.

3. For each missing ad:
   - Find its original ad set (by naming convention or historical data)
   - Upload its image if not already in target account
   - Create the ad in that ad set

4. Verify: count matches expectation, total ads in campaign = expected.

### Why not rebuild?

52 existing ads + delete + recreate 77 = ~140 write operations = 420 rate-limit points. The incremental version is ~30 operations, ~90 points.

---

## Recipe 4: Daily spend monitoring pipeline

**Goal**: Cron job that pulls yesterday's spend and alerts on anomalies.

```python
# 1. Pull yesterday
resp = requests.get(
    f"https://graph.facebook.com/v24.0/{account_id}/insights",
    params={
        "level": "campaign",
        "date_preset": "yesterday",
        "fields": "campaign_id,campaign_name,spend,actions",
        "access_token": TOKEN,
    }
)

# 2. Compare to moving average from your warehouse
# 3. Alert if:
#    - Spend > 2× 7-day average (possible runaway)
#    - CPA > 1.5× 7-day average (pause trigger)
#    - Campaign active but zero spend (delivery issue)
```

Run this as a scheduled job, post results to Slack/Telegram/email. This is your first safety net.

---

## Recipe 5: Scale a winning ad set (without resetting learning)

**Goal**: Double the budget on a high-performing ad set over 3 weeks.

### The trap

Setting `daily_budget` from $100 to $200 in one move resets learning phase → 2-5 days of volatile CPA.

### The correct pattern

Increase by ≤ 20% every 3-4 days:

| Day | Budget | % increase |
|---|---|---|
| 0 | $100 | — |
| 3 | $120 | 20% |
| 6 | $144 | 20% |
| 10 | $173 | 20% |
| 14 | $200 | 16% |

Script it as a scheduled job. Remember: **max 4 budget changes per hour per ad set** ([pitfall 6](07-pitfalls.md#pitfall-6-budget-change-5th-time-in-an-hour-blocks-the-ad-set)).

### Alternative: duplicate to scale

Instead of modifying the original, duplicate the ad set with 2× the budget:

```python
resp = requests.post(
    f"https://graph.facebook.com/v24.0/{adset_id}/copies",
    data={
        "deep_copy": "true",
        "rename_strategy": "DEEP_RENAME",
        "status_option": "PAUSED",
        "access_token": TOKEN,
    }
)
# Then update the duplicate's budget
```

The duplicate goes through its own learning phase, but the original keeps its optimization signal intact.

---

## Recipe 6: Migrate a legacy ASC campaign to Advantage+

**Goal**: Preserve campaign_id and history while moving off deprecated ASC (before v25 in Q1 2026).

```python
resp = requests.post(
    f"https://graph.facebook.com/v24.0/{asc_campaign_id}",
    data={
        "migrate_to_advantage_plus": "MIGRATE_ONLY",   # preserves ID
        "access_token": TOKEN,
    }
)
```

Options:
- `COPY_AND_MIGRATE` — creates new campaign_id, loses social proof
- `MIGRATE_ONLY` — preserves everything (recommended)

Verify `advantage_state` field afterwards:

```python
resp = requests.get(
    f"https://graph.facebook.com/v24.0/{asc_campaign_id}",
    params={"fields": "advantage_state,objective,status", "access_token": TOKEN}
)
# Expect advantage_state: ADVANTAGE_PLUS_SALES / APP / LEADS
```

---

## Recipe 7: Cross-account creative transfer

**Goal**: Copy a winning creative from Account A to Account B.

Full steps in [Cross-Account Operations](08-cross-account-operations.md). Summary:

1. Fetch creative spec from A: `object_story_spec`, `image_hash`, `url_tags`
2. Download the image from `adimages` (or from your local storage)
3. Upload to account B via `POST /{B_account_id}/adimages` → get B-scoped hash
4. Swap these fields before creating in B:
   - `image_hash` → B-scoped hash
   - `page_id` → a page accessible to B
   - `instagram_user_id` → an IG user accessible to B
   - `pixel_id` in `promoted_object` → B's pixel
   - `excluded_custom_audiences` → B's audience IDs
5. Create new creative and ads in B, PAUSED
6. Visually verify one ad (the cross-account hash silent-break bug)

---

## Recipe 8: Find top-performing creatives across all accounts

**Goal**: Build a "creative library" of your proven winners.

Query from your warehouse, not live API (deleted-from-UI creatives don't show in API):

```sql
-- Adjust to your warehouse schema
SELECT
    ad_name,
    SUM(spend)       AS total_spend,
    SUM(conversions) AS total_conversions,
    SAFE_DIVIDE(SUM(spend), NULLIF(SUM(conversions), 0)) AS cpa
FROM ads_spend_table
WHERE date >= CURRENT_DATE - 90
GROUP BY ad_name
HAVING SUM(spend) >= 100 AND SUM(conversions) >= 10
ORDER BY cpa ASC
LIMIT 50
```

Then match names to files on local storage (or re-export from a backup if the images are gone from ad accounts).

---

## Recipe 9: Safely pause an ad account's spend

**Goal**: Stop all spend across a compromised/misconfigured account immediately.

```python
# 1. List all active campaigns
resp = requests.get(
    f"https://graph.facebook.com/v24.0/{account_id}/campaigns",
    params={"fields": "id", "filtering": '[{"field":"status","operator":"IN","value":["ACTIVE"]}]',
            "limit": 100, "access_token": TOKEN}
)

# 2. Pause each in one batch call
from urllib.parse import urlencode

ops = []
for c in resp.json().get("data", []):
    ops.append({
        "method": "POST",
        "relative_url": c["id"],
        "body": urlencode({"status": "PAUSED"}),
    })

batch_resp = requests.post(
    "https://graph.facebook.com/v24.0/",
    data={"batch": json.dumps(ops), "access_token": TOKEN}
)
```

50 campaigns paused in one HTTP request.

---

## Recipe 10: Set up `notification_uri` for async insights

**Goal**: Skip polling entirely for long-running insights jobs.

```python
resp = requests.post(
    f"https://graph.facebook.com/v24.0/{account_id}/insights",
    data={
        "level": "ad",
        "date_preset": "last_90d",
        "breakdowns": "age,gender,placement",
        "notification_uri": "https://your-server.com/webhook/meta",
        "access_token": TOKEN,
    }
)
```

Meta POSTs to your webhook when the job is done. Your webhook handler:

```python
# Flask example
@app.route("/webhook/meta", methods=["POST"])
def meta_webhook():
    report_run_id = request.json["report_run_id"]
    # Fetch results
    fetch_and_store_report(report_run_id)
    return "ok", 200
```

Zero polling calls. Ideal for daily heavy reports run via cron.

---

## What's not in this cookbook yet

- CAPI (Conversions API) event sending
- Lead Ads webhook → CRM integration
- Catalog API for dynamic product ads
- Messenger broadcast automation

Raise an issue with a concrete use case and we'll add it.

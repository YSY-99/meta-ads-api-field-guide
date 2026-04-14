# Rate Limits

> `last_verified: Marketing API v24.0 (October 2025)`

Meta enforces four separate throttling systems. Knowing the one that will hit you first is the difference between code that works at 10 accounts and code that works at 100.

---

## The quota formula

All Marketing API requests using a system user or page access token are subject to **Business Use Case (BUC)** rate limits, scoped **per ad account**.

| Tier | Hourly calls allowed |
|---|---|
| **Development Access** | `60` max score · blocked 300s when hit |
| **Standard Access** | `300 + 40 × active_ads` · max score 9,000 in a rolling 5-min window · blocked 60s when hit |
| **Advanced Access** | `100,000 + 40 × active_ads` · App Review required |

Meaning at **50 active ads** on Standard: `300 + 40 × 50 = 2,300` calls/hour.

The quota is **shared** across all endpoints within the same BUC on the same ad account. A chatty endpoint can starve the rest.

→ [Official: Marketing API Rate Limiting](https://developers.facebook.com/docs/marketing-api/overview/rate-limiting/)

---

## The three parallel limits

You can be throttled by **any one** of these hitting 100%:

1. **`call_count`** — number of calls in the rolling 1h window
2. **`total_cputime`** — cumulative CPU processing time (heavy queries burn this faster)
3. **`total_time`** — cumulative wall-clock time

A query with many breakdowns, unique metrics, or a lifetime date range will push `total_cputime` to 100% long before you run out of `call_count`.

**Scoring** (for Standard tier's 9,000-point budget):
- Read call = **1 point**
- Write call = **3 points**

---

## The hard ceiling: 100 QPS

On top of the hourly quota, there's a hard ceiling of **100 requests per second** per app + ad account combination. You rarely hit this manually, but bulk creation scripts without rate control do.

---

## Token type = quota bucket

| Token type | Rate limit system |
|---|---|
| **User access token** / App access token | Platform Rate Limits (per user + app) |
| **System user token** / Page access token | Business Use Case Rate Limits (per ad account) |

**Consequence**: if a system user token hits throttle on account A, a different system user token (even for the same account) has its own separate bucket. ETL vendors exploit this to parallelize.

---

## Monitor headers, don't guess

Every response includes headers you should parse.

### `X-Business-Use-Case-Usage`

JSON-serialized, one entry per business ID:

```json
{
  "123456789": [
    {
      "type": "ads_management",
      "call_count": 45,
      "total_cputime": 80,
      "total_time": 30,
      "estimated_time_to_regain_access": 0,
      "ads_api_access_tier": "standard_access",
      "business-id": "123456789"
    }
  ]
}
```

Fields of interest:

| Field | Meaning |
|---|---|
| `call_count` | % of hourly call quota used |
| `total_cputime` | % of CPU budget used |
| `total_time` | % of wall-clock budget used |
| `estimated_time_to_regain_access` | minutes until you can resume (0 when not throttled) |
| `ads_api_access_tier` | your actual tier: `development_access` / `standard_access` / `advanced_access` |

### `x-fb-ads-insights-throttle`

Specific to `/insights` calls:

- `app_id_util_pct` — app-level insights usage %
- `acc_id_util_pct` — account-level insights usage %

### `x-Fb-Ads-Insights-Reach-Header`

Specific to reach metrics. When this hits 100%, subsequent queries return the same payload but **silently omit** reach-related fields. Easy to miss.

See [`examples/backoff_and_monitor.py`](../examples/backoff_and_monitor.py) for a drop-in header parser.

---

## The rules that actually matter

### Rule 1: Pausing ads lowers your quota

Because the formula is `300 + 40 × active_ads`, every paused or deleted ad drops your ceiling. Don't create dummy ads to inflate quota — a few hundred inactive ads don't help, but a few hundred live ones that you then pause will drop the hourly budget immediately.

### Rule 2: On throttle, stop — don't retry

When you hit 100%, retries add to `estimated_time_to_regain_access`. The correct response is:

1. Stop all API calls on that account
2. Read `estimated_time_to_regain_access`
3. Sleep for that duration
4. Resume

Most SDK retry loops make this worse.

### Rule 3: Three-strike rule for auth errors

If you get an auth error (code 190 or similar), **don't retry with the same token**. Investigate. A token that's expired, revoked, or lacks a permission doesn't become valid by being retried.

### Rule 4: Spread queries, don't burst

Sending 500 requests in 10 seconds and 0 in the next 50 minutes hits rate limits harder than 500 spread evenly across the hour. Use `time.sleep(0.2)` between calls or a token bucket.

---

## Pre-operation checklist (mass operations, 70+ calls)

- [ ] What's my `ads_api_access_tier`? (read from a test response)
- [ ] What's my hourly budget? (`300 + 40 × N_active_ads`)
- [ ] Does my planned operation fit? (count of reads + 3 × count of writes)
- [ ] Am I using `date_preset` (cached) instead of custom `time_range` where possible?
- [ ] Am I filtering with `spend > 0` if this is an audit query?
- [ ] Is my code reading `X-Business-Use-Case-Usage` every 10 calls?
- [ ] Do I have a stop condition at 75% usage? At 95%?

---

## Rule of thumb tiers for 100-ad automation

| Ads active | Standard hourly | How much you can do |
|---|---|---|
| 50 | 2,300 calls | Comfortable for daily ops + light reporting |
| 100 | 4,300 calls | Can bulk-create a new campaign per day |
| 500 | 20,300 calls | Mass creative uploads, hourly syncs |
| 1,000 | 40,300 calls | Still tight for continuous minute-level syncs; consider Advanced |

Apply for Advanced Access via App Review once you're regularly > 70% utilization on Standard.

---

## Sources

- [Marketing API Rate Limiting](https://developers.facebook.com/docs/marketing-api/overview/rate-limiting/)
- [Graph API Rate Limits](https://developers.facebook.com/docs/graph-api/overview/rate-limiting/)
- [Insights API Best Practices — limits section](https://developers.facebook.com/docs/marketing-api/insights/best-practices/)
- [Fivetran: How to reduce Facebook Ads API rate limit errors](https://fivetran.com/docs/connectors/applications/facebook-ads/troubleshooting/rate-limit)
- [GitHub: facebook-python-business-sdk Issue #463 — expose rate limit data](https://github.com/facebook/facebook-python-business-sdk/issues/463)

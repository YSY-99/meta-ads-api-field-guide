# Insights API

> `last_verified: Marketing API v24.0 (October 2025)`

The Insights API is the single biggest source of timeouts, empty responses, and "User request limit reached" errors in Meta automation. Rate limits aren't the only ceiling — there are payload limits, CPU limits, and incompatible field combinations that aren't loudly advertised.

---

## Sync vs async: when to switch

| Condition | Use |
|---|---|
| Single ad account, date range ≤ 30 days, no breakdowns | **Sync** (`GET /insights`) |
| Multiple accounts, lifetime ranges, heavy breakdowns, many dimensions | **Async** (`POST /insights` → `report_run_id`) |

Sync calls can return **out-of-memory** or **timeout** errors with no useful detail. Async calls can take up to an hour to complete including retries, but they won't silently drop data.

**Rule of thumb**: try sync first, switch to async on the first timeout for that query pattern.

See [`examples/async_insights.py`](../examples/async_insights.py) for the polling workflow.

---

## Data-per-call limits (the invisible ceiling)

Beyond rate limits, there's a **max rows per single response** limit, applied to both sync and async. Exceeding it returns a partial result or an error with no row count. Split by:

- `time_range` (shorter windows)
- `account_id` (per-account queries)
- Reducing breakdowns

→ [Insights API Best Practices](https://developers.facebook.com/docs/marketing-api/insights/best-practices/)

---

## Unique metrics are expensive

"Unique" means deduplicated by user — which forces Meta to keep a bitmap per user per query. These are the known heavy ones:

- `reach`, `frequency`
- `unique_actions`, `unique_ctr`, `unique_link_clicks_ctr`, `unique_clicks`
- `cpp` (cost per 1000 people reached)
- `video_avg_time_watched_actions`, `video_play_curve_actions`
- `canvas_avg_view_time`, `canvas_view_*`
- `estimated_ad_recall_lift_rate`

### Rules

1. **Query unique metrics separately**. Including them alongside non-unique metrics slows the whole query.
2. **Keep the date range ≤ 28 days** when unique metrics are in the field list. Longer ranges exponentially increase failure rate.
3. **Historical data is "Golden" after ~28 days** — it won't change. Don't re-fetch it on every sync; cache it and only query a rolling 28-day window.

→ [Supermetrics: query optimizations](https://docs.supermetrics.com/docs/facebook-ads-query-optimizations-to-reduce-errors)

---

## Conversion metrics: ad-level is heavy

`actions` and `action_values` are stored as nested arrays indexed by `action_type`. When you combine them with ad-level granularity and creative-specific breakdowns, the join explodes.

**Mitigation**: raise granularity. If ad-level fails:

1. Try ad set level
2. If that fails, campaign level
3. If that fails, account level

You'll lose some attribution precision but queries succeed.

---

## Breakdowns: what combines and what doesn't

### Unavailable when any breakdown is present

These fields are silently excluded if you request breakdowns:

- `app_store_clicks`
- `newsfeed_avg_position`
- `newsfeed_clicks`
- `newsfeed_impressions`
- `relevance_score`

### Combinations that fail

- **Hourly breakdowns** (`hourly_stats_aggregated_by_*`) cannot combine with `video_*` fields
- **`video_avg_time_watched_actions`** cannot combine with `region` breakdown
- **Dynamic Creative breakdowns** (asset-level) only support these metrics:
  - `impressions`, `clicks`, `spend`, `reach`, `actions`, `action_values`

### Cardinality warning

Each selected `action_breakdown` **multiplies rows**. Requesting `action_type` + `action_device` + `action_destination` on an account with diverse action mix can 10–100× your row count.

Avoid at **account-level**:
- `action_target_id` (millions of unique values for catalog ads)
- `product_id` (entire catalog)
- `lifetime` date range combined with any breakdown

→ [Insights Breakdowns reference](https://developers.facebook.com/docs/marketing-api/insights/breakdowns/)

---

## The attribution window trap

If you request metrics and Meta can't aggregate across your default attribution windows, the metric **returns empty**. Solution: explicitly specify the attribution windows you want:

```python
params = {
    "action_attribution_windows": [
        "1d_click",
        "7d_click",
        "1d_view",
        "incrementality"
    ],
    # without default window — otherwise metrics can be unavailable
}
```

When `action_attribution_windows` is unset, Meta falls back to defaults which may not match what your account is configured for.

---

## Useful parameters most people don't use

### `EXCLUDE_ZERO_IMPRESSIONS`

Drops ad sets / ads with zero impressions from the response. Cuts payload ~70% on audit queries.

```python
params = {"action_breakdowns": ["action_type"], "EXCLUDE_ZERO_IMPRESSIONS": True}
```

### `filtering` with `GREATER_THAN`

For audits, skip objects with zero spend at the server side:

```python
params = {
    "filtering": json.dumps([
        {"field": "spend", "operator": "GREATER_THAN", "value": 0}
    ])
}
```

### `date_preset` > `time_range`

Meta caches responses for common presets (`yesterday`, `last_7d`, `last_28d`, `this_month`). Custom `time_range` bypasses this cache. If you need last month, use `last_month`, not the exact dates.

Available presets: `today`, `yesterday`, `last_3d`, `last_7d`, `last_14d`, `last_28d`, `last_30d`, `last_90d`, `this_week`, `this_month`, `last_month`, `this_quarter`, `last_quarter`, `maximum`.

---

## Async job workflow

```
POST /{account_id}/insights           → { report_run_id: "..." }

Poll:   GET /{report_run_id}          → { async_status: "Job Running", async_percent_completion: 37 }
        GET /{report_run_id}          → { async_status: "Job Completed", async_percent_completion: 100 }

Fetch:  GET /{report_run_id}/insights → { data: [...], paging: {...} }
```

### `async_status` values

- `Job Not Started`
- `Job Started`
- `Job Running`
- `Job Completed`
- `Job Failed`
- `Job Skipped`

### Important gotchas

- `report_run_id` **expires after 30 days**. Don't store it long-term.
- Polling interval: 10s is fine for jobs you expect to finish < 5 min. For long jobs, exponential backoff to 60s.
- Prefer `notification_uri` (webhook callback) to eliminate polling entirely. See [`examples/async_insights.py`](../examples/async_insights.py).

---

## Common symptoms → causes

| Symptom | Likely cause |
|---|---|
| Empty `data: []` but call succeeded | Attribution windows mismatch, or EXCLUDE_ZERO_IMPRESSIONS + all zeros, or breakdown dropped the metric |
| `Please reduce the amount of data you're asking for` | Data-per-call limit; reduce breakdowns or narrow range |
| Timeout on sync | Too heavy; switch to async |
| Async job stuck at 99% for hours | Resubmit; partial failures don't auto-retry |
| Reach field missing from response | `x-Fb-Ads-Insights-Reach-Header` hit 100% — metric silently dropped |

---

## Sources

- [Insights API overview](https://developers.facebook.com/docs/marketing-api/insights/)
- [Insights Best Practices](https://developers.facebook.com/docs/marketing-api/insights/best-practices/)
- [Insights Breakdowns](https://developers.facebook.com/docs/marketing-api/insights/breakdowns/)
- [Async and Batch Requests](https://developers.facebook.com/docs/marketing-api/asyncrequests/)
- [Supermetrics: query optimizations](https://docs.supermetrics.com/docs/facebook-ads-query-optimizations-to-reduce-errors)

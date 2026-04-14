# Error Codes Cheatsheet

> `last_verified: Marketing API v24.0 (October 2025)`

Meta's error responses come as `{code, error_subcode, message, error_user_title, error_user_msg}`. The `code` is broad; the real diagnostic is usually in `error_subcode` or `error_user_msg`. This is the fast lookup table.

---

## Rate limiting & quota

| Code | Subcode | Meaning | What to do |
|---|---|---|---|
| `17` | — | "User request limit reached" | Stop. Read `X-Business-Use-Case-Usage.estimated_time_to_regain_access` and sleep |
| `4` | `1349210` | App-level rate limit | Spread calls across multiple system users if you have them |
| `613` | — | "Calls to this API have exceeded the rate limit" | Hard throttle — full stop for this ad account |
| `80004` | — | BUC-specific throttle | Same as 17, but scoped to business use case |
| `80000` series | various | Page / Insights / Instagram BUC limits | Sleep for the `estimated_time_to_regain_access` value in the header |

**Rule**: on any rate-limit error, **don't retry immediately**. Retries add to the backlog and increase the sleep window.

---

## Permissions

| Code | Subcode | Meaning | What to do |
|---|---|---|---|
| `10` | `1341012` | "You don't have required permission to access this profile" | Token lacks access to the `page_id` or `instagram_user_id` — check [cross-account operations](08-cross-account-operations.md) |
| `200` | — | "Requires `ads_management` permission" | Regenerate token with correct scopes |
| `190` | — | Access token invalid / expired | Regenerate system user token; token rotation needed |
| `190` | `463` | Access token expired | Renew token |
| `100` | `33` | "Unsupported post request — object does not exist" | Usually wrong ID format, not permissions |

---

## Parameters / request format

| Code | Subcode | Meaning | What to do |
|---|---|---|---|
| `100` | — | "Invalid parameter" (generic) | Check `error_user_title` / `error_user_msg` — they narrow it down |
| `100` | `1815508` | "Invalid value for placement field `instagram_positions`" | Remove explicit placements, let Advantage+ pick them |
| `100` | `1885050` | "Invalid value for `facebook_positions`" | Check placement name; `video_feeds` was removed in v24 |
| `100` | `1487687` | Invalid budget value | Check minimum / currency minor units |
| `100` | `1487888` | Targeting spec malformed | Validate `geo_locations`, check `excluded_custom_audiences` uses new syntax |
| `100` | `1487790` | Special ad categories required | Add `special_ad_categories` at campaign level |
| `100` | `2490408` | Creative field validation | Check `object_story_spec`, `asset_feed_spec` limits |

---

## Budgets

| Code | Subcode | Meaning | What to do |
|---|---|---|---|
| `100` | `1487225` | Budget change limit reached (4/hour per adset) | Wait 60 min before trying again |
| `100` | `1487194` | Budget below minimum | Check `min_daily_budget` for the account/objective |
| `100` | `1487548` | Lifetime budget too low for duration | `lifetime_budget ≥ daily_min × days` |
| `100` | `1487556` | Campaign spend_cap too low | Must accommodate sum of adset budgets |

---

## Creative / assets

| Code | Subcode | Meaning | What to do |
|---|---|---|---|
| `100` | `1487124` | Invalid `image_hash` | Hash doesn't exist in this ad account — re-upload image |
| `1487889` | — | Video requires thumbnail | Add `image_hash` or `image_url` to `video_data` |
| `100` | `1487648` | `asset_feed_spec` violates slot limits | Max 10 imgs / 10 vids / 5 bodies / 5 titles / 5 CTAs / 30 total |
| `100` | `2490408` | Invalid call_to_action type | Use valid CTA: `LEARN_MORE`, `SHOP_NOW`, `SIGN_UP`, etc. |

---

## Insights

| Code | Subcode | Meaning | What to do |
|---|---|---|---|
| `100` | `2732` | Too many objects in query | Narrow `time_range` or batch by account |
| `1` | — | "Please reduce the amount of data" | Split by time range or remove breakdowns |
| `100` | — | Attribution window metric unavailable | Specify `action_attribution_windows` explicitly |

---

## Async jobs

| Field | Value | Meaning |
|---|---|---|
| `async_status` | `Job Failed` | Job couldn't complete. Check error count via `GET /{report_run_id}/requests?filter=status=ERROR` |
| `async_status` | `Job Skipped` | Job was discarded (often auth issue) |
| `async_percent_completion` | Stuck < 100 for hours | Resubmit; partial failures don't auto-retry |

---

## HTTP-level

| HTTP | Meaning | What to do |
|---|---|---|
| `400` | Bad request — check JSON | Often missing required param |
| `403` | Permission denied | Check token scopes |
| `429` | Too many requests (rare; usually surfaced as code 17/613) | Exponential backoff |
| `500` | Meta internal error | Retry with backoff; may clear in seconds |
| `503` | Temporarily unavailable | Retry with longer backoff |

---

## Useful diagnostic fields in error payloads

- `error_user_title` — human-readable title
- `error_user_msg` — human-readable explanation (often more specific than `message`)
- `error_data` — sometimes contains the offending field
- `fbtrace_id` — opaque ID to paste into Developer forum posts when asking Meta

---

## Example: parsing a real error

```python
try:
    resp = requests.post(..., data=params)
    resp.raise_for_status()
except requests.HTTPError as e:
    err = resp.json().get("error", {})
    print(f"code={err.get('code')} subcode={err.get('error_subcode')}")
    print(f"msg: {err.get('error_user_msg') or err.get('message')}")
    print(f"trace: {err.get('fbtrace_id')}")
```

---

## Sources

- [Meta Marketing API error reference](https://developers.facebook.com/docs/marketing-api/error-reference/)
- [Graph API errors](https://developers.facebook.com/docs/graph-api/guides/error-handling/)
- Common subcodes collected from production workflows and GitHub SDK issues

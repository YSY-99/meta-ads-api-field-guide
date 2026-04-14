# Checklist: Mass Operation (70+ API calls)

For bulk create/update/delete operations that will make dozens or hundreds of API calls in a short window. This is the point where rate limits bite and retries make things worse.

---

## Before you start

- [ ] Know your tier: `ads_api_access_tier` in `X-Business-Use-Case-Usage` header — `standard_access`, `development_access`, or `advanced_access`
- [ ] Know your quota: `300 + 40 × N_active_ads` per hour on Standard
- [ ] Count your operations: reads × 1 + writes × 3 = total points
- [ ] Confirm your point budget fits within the 9,000-in-5-min Standard ceiling (or 60-in-5-min Dev ceiling)
- [ ] Decide: can this be done in batch? Use `/batch` (50 ops per HTTP call)
- [ ] Decide: is this really needed? Incremental > rebuild when > 50% of target objects already exist

## Reduce call count before writing code

- [ ] Use `?ids=id1,id2,id3` for multi-object reads instead of N separate GETs
- [ ] Use nested fields: `list_ads(fields=[creative{object_story_spec,image_hash}])` to fetch ads + creatives in one call
- [ ] Use `date_preset` (cached) instead of custom `time_range` where possible
- [ ] Filter server-side: `filtering=[{"field":"spend","operator":"GREATER_THAN","value":0}]` — don't fetch zeros
- [ ] Use account-level insights (`level=campaign`) instead of per-campaign queries
- [ ] Cache account-level metadata (page_id, pixel, audiences) — fetch once per session, not per call

## Before mass-creates

- [ ] Have a dry-run mode that only logs what it would do
- [ ] Pause between adset creations — 0.3–0.5s is usually enough
- [ ] Plan a fallback for partial failures: log IDs created so far, resume from where you stopped
- [ ] Never assume "all 50 batch ops succeeded" without parsing each response

## Monitoring while running

- [ ] Read `X-Business-Use-Case-Usage` on every response (or every 10 calls for high-throughput loops)
- [ ] Back off at 75% usage of any of `call_count`, `total_cputime`, `total_time`
- [ ] Hard stop at 95% — sleep for `estimated_time_to_regain_access` minutes
- [ ] Log rate-limit events so you learn your account's real limits

## On throttle — what NOT to do

- ❌ Retry immediately (adds to `estimated_time_to_regain_access`)
- ❌ Spin up parallel workers with the same token (same bucket)
- ❌ Ignore the error and continue

## On throttle — what to do

- ✅ Stop sending calls immediately
- ✅ Read the wait time from the header
- ✅ Sleep for that duration
- ✅ Optional: switch to a different system user token (separate bucket)
- ✅ Log the event; your quota is probably tighter than you thought

## After completion

- [ ] Verify counts: did all N operations succeed?
- [ ] Sample-check the results: visual preview, spend reports
- [ ] Log the operation duration + total calls used + peak usage %
- [ ] If rate limits hit: update this checklist or your local notes with the real numbers

---

## Example: 77 ads in one new campaign

Naive approach: 15 adset creates + 77 ad creates = 92 write operations × 3 pts = 276 points. Plus ~10 read operations for setup. Fits in Standard tier comfortably **if spread over time**.

Wrong way: fire all 92 writes in 30 seconds. You'll hit `total_cputime` or burst limits.

Right way:
1. Use `/batch` for adset creates (3 batches of ~5 operations)
2. Use `/batch` for ad creates (16 batches of ~5 operations)
3. `time.sleep(0.3)` between batches
4. Read headers after each batch; back off if > 75%

Expected duration: ~60 seconds for 77 ads. No throttle.

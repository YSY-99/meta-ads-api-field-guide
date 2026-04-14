# Budgets & Learning Phase

> `last_verified: Marketing API v24.0 (October 2025)`

Budget changes look innocuous. They aren't. There's a per-adset hourly ceiling on budget edits, a minimum budget formula, and the Meta delivery algorithm will reset its learning every time you breach a threshold. The rules are unforgiving and mostly undocumented.

---

## The 4/hour budget change limit

**Meta allows maximum 4 changes per hour** to `daily_budget` or `lifetime_budget` on a single ad set. The 5th change returns error **subcode `1487225`**, and the ad set is blocked from budget changes for the next hour.

```json
{
  "error": {
    "code": 100,
    "error_subcode": 1487225,
    "message": "Budget can't be updated — too many recent changes."
  }
}
```

### Implications

- Don't drive budget from anything reactive (alerts, real-time bidding scripts) without rate limiting
- Schedule budget changes for the same clock hour to batch them
- Set `spend_cap` at campaign level instead of adjusting adset budgets frequently

→ [Meta: Ad Set Budget Limits](https://developers.facebook.com/docs/marketing-api/adset/budget-limits/)

---

## Minimum budget rules

### Daily budget minimum

Meta enforces a per-currency minimum daily budget that depends on:
- Optimization goal (CONVERSIONS requires more than LINK_CLICKS)
- Account currency

For USD and most common currencies, minimums are typically `$1–5/day` for LINK_CLICKS and `$5–50/day` for CONVERSIONS. Exact numbers come from `GET /{account_id}/min_daily_budget`.

### Lifetime budget minimum

Lifetime budget must be **≥ daily minimum × days running**.

```
lifetime_budget ≥ daily_minimum × (end_time - start_time in days)
```

A 5-day lifetime budget ad set with $5 daily minimum requires ≥ $25 lifetime.

### Error: "Budget Is Too Low"

Triggered when:
- `daily_budget` < minimum for the optimization goal
- `lifetime_budget` / days < minimum daily

---

## Campaign spend limits (`spend_cap`)

Set `spend_cap` at the campaign level as a **hard ceiling** across all ad sets. Unlike ad set budgets which can be edited 4×/hour, `spend_cap` is an absolute cap — useful as a safety net.

```python
# Campaign-level
{
  "objective": "OUTCOME_SALES",
  "spend_cap": "100000"  // $1,000.00 in minor units
}
```

Once the campaign hits `spend_cap`, all ad sets pause automatically.

---

## The Learning Phase

After any major change, Meta's delivery algorithm enters **Learning Phase** — ~50 optimization events per ad set per week required to exit. Inside this phase, performance is volatile and shouldn't be evaluated.

### What resets the Learning Phase

A learning reset discards all accumulated optimization signal. Meta treats these as "significant edits":

| Edit | Resets learning? |
|---|---|
| Budget change > **20%** (up or down) | ✅ |
| Audience change (add/remove any targeting) | ✅ |
| Optimization goal change | ✅ |
| Bid strategy change | ✅ |
| Creative swap (editing an existing ad) | ✅ |
| Adding a new ad to the ad set | ❌ (usually) |
| Budget change ≤ 20% | ❌ |
| Placement change | ✅ |

**Consequence**: a daily script that adjusts budget by ±25% will keep every ad set in permanent Learning Phase. Cap scaling moves at 20%.

---

## The correct scaling cadence

To scale without resetting learning:

1. **Budget increase ≤ 20%** every 3–4 days
2. From $100 → $200: `$100 → $120 → $144 → $173 → $200`
3. Wait **at least 3 days** between increments to let the algorithm settle

Fast scaling (doubling) is possible but costs performance — expect a 2–5 day re-learning window where CPA inflates 30–50%.

---

## Introduce new creative without resetting

**Don't edit existing ads.** Duplicate the ad set:

```
Winning ad set A (do not touch — preserve learning)
    ↓ duplicate via Copy API
New ad set A' (Learning Phase)
    ↓ add new creative variations here
```

The original keeps its optimization signal. The duplicate learns on the new creative.

See [`docs/07-pitfalls.md`](07-pitfalls.md) for the `POST /{id}/copies` syntax with `deep_copy: true`.

---

## Bid strategies: cost cap vs bid cap vs lowest cost

| Strategy | When | Behavior |
|---|---|---|
| `LOWEST_COST_WITHOUT_CAP` | Launch / scaling | Meta spends full budget, CPA varies |
| `LOWEST_COST_WITH_BID_CAP` | Hard cost control | Never bids above your cap, may underspend |
| `COST_CAP` | Post-learning scaling | Averages your CPA target over time |

**Progression for new accounts**: start Lowest Cost (builds signal fast), switch to Cost Cap after ~50 conversions for tighter control. Don't start with Bid Cap — you'll underdeliver during learning.

Switching bid strategy **resets learning**. Plan the switch for after your first 50 events.

---

## The duplicate-to-scale pattern

When you need more volume from a winning ad set:

1. Duplicate the winning ad set (`POST /{adset_id}/copies`)
2. Set the duplicate's budget 50–100% higher than the original
3. Leave the original untouched
4. Let the duplicate finish its own Learning Phase (~1 week)
5. Kill the duplicate if it underperforms; scale it further if it matches

This pattern avoids resetting the original's learning, and isolates the scaling risk.

---

## Budget pacing types

### Standard pacing
Meta spreads spend evenly across the day, picking highest-value impressions.

### Accelerated pacing (`pacing_type: ["no_pacing"]`)
Spend as fast as possible. Almost always worse — you pay peak CPMs.

**Only use accelerated for**:
- Time-limited flash sales
- News/event-driven campaigns
- Never for performance goals

---

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Budget change silently ignored | Hit 4/hour limit, not surfaced in UI | Wait 60 min |
| Ad set stuck in Learning Limited | < 50 conversions/week | Increase budget, widen audience, or consolidate ad sets |
| CPA spiked after budget increase | Learning reset from > 20% change | Ride it out 5–7 days or revert |
| New creative underperforms in existing ad set | Swap reset learning | Put new creative in a duplicated ad set instead |
| Spend doubled unexpectedly | Multiple scripts hitting same adset budget | Add `spend_cap` at campaign level |

---

## Sources

- [Meta: Ad Set Budget Limits](https://developers.facebook.com/docs/marketing-api/adset/budget-limits/)
- [Meta: Campaign spend limits](https://www.facebook.com/business/marketing-partners/partner-news/campaign-spend-limits-available-via-api-today)
- [Meta Business Help: About Daily Budgets](https://www.facebook.com/business/help/190490051321426)
- [Meta: Bidding overview](https://developers.facebook.com/docs/marketing-api/bidding/overview/)

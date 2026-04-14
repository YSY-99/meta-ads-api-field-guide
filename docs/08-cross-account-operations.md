# Cross-Account Operations

> `last_verified: Marketing API v24.0 (October 2025)`

Moving campaigns, creatives, or audiences between ad accounts looks simple in the docs and is a minefield in practice. Nearly every object — image hashes, custom audiences, page references, pixel IDs — is account-scoped. This doc is the checklist.

---

## What's account-scoped vs global

| Object | Scope | Transferable? |
|---|---|---|
| Ad account ID (`act_…`) | Unique | — |
| Campaign / Ad Set / Ad IDs | Per account | Cannot move, only copy |
| Creative ID | Per account | Must recreate in target |
| Image hash | Per account | Re-upload to get target-scoped hash |
| Video ID | Per account | Re-upload |
| Custom audience ID | Per account (unless shared via Business Manager) | Can share, can't copy |
| Page ID | Global, but token-gated | Needs token access to the page |
| Instagram user ID | Global, but token-gated | Needs token access |
| Pixel ID | Per account | Use the target account's pixel |

---

## The transfer pattern (campaign duplication across accounts)

### Step 1: Read the donor

```python
# Campaign
donor_campaign = requests.get(
    f"https://graph.facebook.com/v24.0/{donor_campaign_id}",
    params={"fields": "objective,bid_strategy,spend_cap,special_ad_categories",
            "access_token": TOKEN}
).json()

# Ad sets
donor_adsets = requests.get(
    f".../{donor_campaign_id}/adsets",
    params={"fields": "name,targeting,daily_budget,optimization_goal,"
                      "billing_event,attribution_spec,promoted_object,"
                      "regional_regulated_categories,dsa_beneficiary,dsa_payor"}
).json()

# Ads with full creative specs (nested fields)
donor_ads = requests.get(
    f".../{donor_campaign_id}/ads",
    params={"fields": "name,creative{object_story_spec,url_tags,image_hash}"}
).json()
```

### Step 2: Download source images locally

You need the actual pixel data, not just the hash.

```python
# Get image URLs from donor account (hashes + URLs)
resp = requests.get(
    f".../{donor_account_id}/adimages",
    params={"hashes": json.dumps(hashes_list), "fields": "hash,url"}
)
# Download each URL to /tmp/
```

Warning: `adimages` returns a `url` for roughly 50–60% of hashes. For the rest, you need the originals from wherever you stored them locally. CDN preview URLs are low-resolution; avoid them.

### Step 3: Upload to target account

```python
resp = requests.post(
    f".../{target_account_id}/adimages",
    files={"filename": (name, open(local_path, "rb"))},
    data={"access_token": TOKEN}
)
target_hash = list(resp.json()["images"].values())[0]["hash"]
```

Image upload is deterministic: same file → same hash. You can safely re-run.

### Step 4: Replace account-scoped references

Before creating the target campaign, swap:

| Field | Replace |
|---|---|
| `image_hash` | Target-account hash from step 3 |
| `video_id` | Upload video to target account, use new `video_id` |
| `pixel_id` in `promoted_object` | Target account's pixel |
| `custom_audiences` / `excluded_custom_audiences` | Target account's audience IDs |
| `page_id` | A page the token has access to in target context |
| `instagram_user_id` | An IG user the token has access to |

### Step 5: Create in target

Use the modified specs. Always start as `PAUSED`.

---

## Account-specific parameters you need documented

For each ad account you work with, maintain a reference (don't commit this file — it's sensitive):

```yaml
account_A:
  id: act_YOUR_ACCOUNT_ID
  pages:
    - id: YOUR_PAGE_ID_1
      name: "Brand Page"
      works_with_token: true
    - id: YOUR_PAGE_ID_2
      works_with_token: false      # known broken — skip
  pixel:
    id: YOUR_PIXEL_ID
  instagram_user:
    id: YOUR_IG_USER_ID
  excluded_audiences:
    - id: YOUR_AUDIENCE_ID_1
      purpose: "Existing purchasers 180d"
    - id: YOUR_AUDIENCE_ID_2
      purpose: "Website visitors 180d"
  dsa:
    beneficiary: "Your Legal Entity Ltd"
    payor: "Your Legal Entity Ltd"
  regional_regulated_categories: ["SINGAPORE_UNIVERSAL"]
```

Why: cross-account operations almost always fail because you forgot one of these substitutions. Having per-account params documented turns a 30-minute debug into a 30-second lookup.

---

## Page ID: the most common trap

System user tokens have asymmetric page access. A page visible in one account's Business Manager may not be accessible via your token in another account, even if the Business Manager shows it as "assigned."

### Symptom

`code 10, subcode 1341012` — "You don't have required permission to access this profile"

### Debug workflow

1. Attempt a test ad creation with a known-working page (`page_id: WORKING_PAGE_ID`)
2. If that works, the token/account is fine
3. Try the problematic page — if it fails, the page isn't accessible via this token
4. Add the page to your system user via Business Manager → System Users → Assigned Pages, or use a different page

### Known-working fallback pattern

Maintain a list of "universal" pages known to work across all your accounts. Use them as fallback when the donor's original page isn't accessible.

---

## Copy API: when to use it

The official Copy endpoints work **within** the same ad account, not across:

```
POST /{campaign_id}/copies?deep_copy=true&rename_strategy=DEEP_RENAME
POST /{adset_id}/copies?deep_copy=true
```

Use Copy API when:
- Duplicating within one account (A/B testing, scaling variants)
- Preserving social proof on creatives
- Since May 2025: you can modify creative fields during copy

Don't use Copy API when:
- Moving between accounts (doesn't work)
- You need to swap account-scoped IDs in the middle of the process

Max 3 entities per copy operation.

`rename_strategy` options:
- `DEEP_RENAME` — renames all children
- `ONLY_TOP_LEVEL_RENAME` — only the parent
- `NO_RENAME`

---

## Custom audiences across accounts

Audiences can be **shared** across accounts within the same Business Manager:

```
POST /{audience_id}/shared_audiences
{
  "ad_account_id": "act_TARGET_ACCOUNT_ID",
  "relationship_type": "USAGE"
}
```

The audience remains owned by the origin account but becomes targetable in the target account. More reliable than creating a duplicate audience.

If accounts are in different Business Managers, you can't share — you'd need to rebuild the audience in the target account.

---

## Budget numbering across accounts

If you use a numbering scheme for campaigns (e.g. `brand_NNN`), and want the counter global across N accounts:

- **Query your warehouse** (if you have one) to get the max `campaign_name` pattern across all accounts
- Or query Meta via Multi-ID fetch: `GET /?ids=act_A,act_B,act_C,act_D&fields=campaigns{name}`

Don't iterate with separate `GET /act_X/campaigns` calls — waste of rate limit.

---

## Pre-copy checklist

- [ ] Donor campaign/adset/ad data fully fetched with nested fields
- [ ] All image hashes have corresponding local files
- [ ] All video IDs have corresponding local files
- [ ] Target account's pixel, page, IG user, audiences confirmed accessible
- [ ] `attribution_spec` copied literally from donor (don't "improve" it)
- [ ] DSA fields set (`dsa_beneficiary`, `dsa_payor`, `regional_regulated_categories`)
- [ ] Status set to `PAUSED` for all created objects
- [ ] After creation: visual verification on at least one ad (the `image_hash` silent-break bug)

---

## Sources

- [Meta: Custom audience sharing](https://developers.facebook.com/docs/marketing-api/audiences/guides/custom-audience-sharing/)
- [Copy API reference](https://developers.facebook.com/docs/marketing-api/reference/ad-campaign/copies/)
- [System User token handling](https://developers.facebook.com/docs/marketing-api/guides/smb/system-user-access-token-handling/)

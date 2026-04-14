# Creatives & Dynamic Creative Optimization

> `last_verified: Marketing API v24.0 (October 2025)`

The creative layer in Meta is where cross-account workflows get complicated. Creatives reference images/videos by hash, images don't transfer between accounts, and the Dynamic Creative system has hard-coded slot limits.

---

## The creative object model

```
Ad (120_…)
  └─ creative_id (120_…)        ← reusable across ads
       └─ object_story_spec
            ├─ page_id           ← must be accessible to token
            ├─ instagram_user_id ← must be accessible to token
            └─ link_data
                 ├─ image_hash   ← specific to the ad account
                 ├─ link
                 ├─ message
                 ├─ name         ← headline
                 └─ call_to_action
```

Key property: **creatives are immutable and shareable**. You can't edit a creative after creation. You can point N ads at the same `creative_id` across different ad sets and campaigns within the same ad account.

### Consequences

- **Don't duplicate creatives** for the same content — reference the existing `creative_id`.
- **Don't try to "update" a creative** — it will fail. Create a new one.
- **Social proof accumulates on the creative_id**, not the ad. Reusing a creative across ads preserves likes, comments, and shares.

---

## Image hashes: the cross-account trap

`image_hash` is a content-addressed identifier, but it's **scoped per ad account**. Uploading the same JPEG to Account A and Account B yields the same hash value, but the hash is only usable in the account where you uploaded it.

### Common failure: silent success, wrong image

The API will **accept** a hash from another account without error, but the resulting ad will render as a default placeholder or a completely unrelated image. There's no error response — you only notice when checking the creative visually.

**Workaround**: always re-upload the source file to the target ad account before referencing the hash. The content-addressed nature means you'll get the same hash back if you upload the same bytes.

```python
# WRONG — silently breaks
new_ad_creative = {
    "image_hash": hash_from_source_account,  # ← invalid in this account
    ...
}

# RIGHT — upload first, get the account-scoped hash
resp = requests.post(
    f"https://graph.facebook.com/v24.0/{TARGET_ACCOUNT}/adimages",
    files={"filename": (name, open(local_path, "rb"))},
    data={"access_token": TOKEN}
)
new_hash = list(resp.json()["images"].values())[0]["hash"]
```

### Gotcha: `adimages` API doesn't return every URL

`GET /{account_id}/adimages?hashes=[…]` returns a `url` field for approximately 50–60% of hashes. For the rest, you need the original file locally. CDN thumbnail URLs that sometimes appear elsewhere in the API return low-resolution compressed previews, not the originals.

---

## Dynamic Creative (`asset_feed_spec`)

Dynamic Creative mixes your assets and tests combinations automatically. It's configured via `asset_feed_spec` on the creative.

### Hard limits

| Asset type | Max per `asset_feed_spec` |
|---|---|
| Images | 10 |
| Videos | 10 |
| Bodies (primary text) | 5 |
| Titles (headlines) | 5 |
| Call-to-actions | 5 |
| Link URLs | 1 (5 if localized per locale) |
| **Total assets** | **30** |

### Single format only

`ad_format` in `asset_feed_spec` accepts **only one** of:
- `SINGLE_IMAGE`
- `SINGLE_VIDEO`

You cannot mix images and videos in the same Dynamic Creative feed. Create separate ads for each format.

### Dynamic Language Optimization (DLO)

For multi-language campaigns, add `asset_customization_rules` with locale arrays:

```python
"asset_feed_spec": {
    "images": [{"hash": "..."}],
    "titles": [{"text": "Hola"}, {"text": "Bonjour"}, {"text": "Hello"}],
    "asset_customization_rules": [
        {"customization_spec": {"locales": [23, 7]},   "title_label": {"name": "Spanish"}},
        {"customization_spec": {"locales": [44, 9]},   "title_label": {"name": "French"}},
        {"customization_spec": {"locales": [24, 6]},   "title_label": {"name": "English"}}
    ]
}
```

**Verified locale codes** (confirm via `GET /search?type=adlocale&q={language}`):

| Language | Locale codes |
|---|---|
| English (US/GB) | `[24, 6]` |
| Spanish | `[23, 7]` |
| French | `[44, 9]` |
| German | `[5]` |
| Italian | `[10]` |
| Turkish | `[19]` |
| Polish | `[15]` |

**Don't guess locale codes.** Meta's locale numbering doesn't match ISO 639 or BCP 47.

→ [asset_feed_spec docs](https://developers.facebook.com/docs/marketing-api/ad-creative/asset-feed-spec/)
→ [Dynamic Creative](https://developers.facebook.com/docs/marketing-api/ad-creative/asset-feed-spec/dynamic-creative/)

---

## Video ads specifically

### Videos require a thumbnail

`video_data` needs either `image_hash` or `image_url` for the thumbnail:

```json
{
  "video_data": {
    "video_id": "...",
    "image_hash": "..."  // ← required
  }
}
```

Omit this and you get an error like `Please specify image_hash or image_url in video_data`.

### Thumbnail deduplication issue (parallel uploads)

Parallel `curl` workers pulling CDN thumbnails for multiple videos often receive **the same file** due to CDN caching or race conditions. Download thumbnails **serially**, and verify uniqueness via MD5 before upload.

### Videos need titles

When uploading via `POST /{account_id}/advideos`, include `title={filename}`. Videos without titles don't appear properly in listings and can fail to attach to ads.

### CDN preview quality

The CDN thumbnail URL you see in the API is a **low-resolution preview**. For high-quality thumbnails, use the original video file (extract frame via ffmpeg) or upload a separately-designed thumbnail.

---

## File upload quirks

### Special characters in paths

`curl -F "file=@..."` with parentheses or spaces in the path may return **empty responses with no error**, which looks like a rate limit. Copy files to `/tmp/` with safe names before uploading:

```python
import subprocess
tmp_path = f"/tmp/upload_{safe_name}.jpg"
subprocess.run(["cp", source_path, tmp_path], check=True)
# ...upload from tmp_path
```

### Batch image upload

The `/adimages` endpoint supports up to 10 files per request:

```
POST /{account_id}/adimages
  -F "filename_0=@img1.jpg"
  -F "filename_1=@img2.jpg"
  ...
  -F "filename_9=@img10.jpg"
```

10× fewer HTTP calls. Batch writes count as individual rate-limit writes, though (3 points each).

### Image hashes are deterministic

Uploading the same file twice returns the same hash. This means:
- You can't accidentally create duplicates
- You can safely re-upload during retries
- Hash matches ≠ image is accessible (see cross-account trap above)

---

## Deprecated creative fields (v22+)

| Old field | Replace with |
|---|---|
| `instagram_actor_id` | `instagram_user_id` |
| `effective_instagram_story_id` | `effective_instagram_media_id` |
| `exclusions.custom_audiences` (inside targeting) | `excluded_custom_audiences` (top-level targeting field) |

The old fields may still work via backwards compatibility, but new code should use the new names to survive v25 and beyond.

---

## Creative best practices at scale

### 1. Maintain a creative library

Keep a mapping from `ad_name` → `creative_id` in your local store. Before creating an ad:
1. Check if a creative with this concept already exists in the target account
2. If yes, reference its `creative_id`
3. If no, upload assets and create a new creative

This can save dozens of API calls per campaign launch.

### 2. Share creatives across ad sets

For a single creative concept tested across 5 ad sets (different audiences), create **one creative** and reference it from 5 ads. Social proof aggregates on the shared creative ID.

### 3. Concept diversity across ad sets

When distributing creatives across ad sets, round-robin by **concept** (extracted from the creative name), not by position. `[nurses-1, flag-quiz-1, doctors-1, landmarks-1]` is better than `[nurses-1, nurses-2, nurses-3, flag-quiz-1]` in a single ad set.

Concept concentration in one ad set leads to creative fatigue and makes A/B analysis impossible.

### 4. Don't mix video and static in one ad set

Unless explicitly testing format effect, keep videos and statics in separate ad sets. Meta's algorithm allocates delivery differently, and mixed format sets often show one format dominating the other's impressions.

---

## Sources

- [Ad Creative reference](https://developers.facebook.com/docs/marketing-api/reference/ad-creative/)
- [asset_feed_spec](https://developers.facebook.com/docs/marketing-api/ad-creative/asset-feed-spec/)
- [Dynamic Creative](https://developers.facebook.com/docs/marketing-api/ad-creative/asset-feed-spec/dynamic-creative/)
- [v24 Release Notes — creative field deprecations](https://developers.facebook.com/blog/post/2025/10/08/introducing-graph-api-v24-and-marketing-api-v24/)

# Conversions API (CAPI)

> `last_verified: Marketing API v24.0 (October 2025)`

The Conversions API (formerly "Server-Side API") is Meta's answer to browser-based tracking loss. If your Pixel alone is your tracking strategy, you're losing 30–40% of conversions to iOS 14+, ad blockers, and third-party cookie deprecation. This doc covers what CAPI is, why it matters, and the non-obvious implementation details.

---

## Why CAPI matters

Before 2020, the Pixel captured most conversions via client-side JavaScript + third-party cookies. Three forces changed that:

1. **iOS 14+ App Tracking Transparency** (2021) — users opt out of tracking; Pixel events silently drop
2. **Third-party cookie deprecation** (ongoing across Safari, Firefox, Chrome) — cross-domain tracking breaks
3. **Ad blockers** (uBlock, AdGuard, Brave) — actively block Pixel requests

Meta's own estimate: **30–40% of conversions are unattributed** in Pixel-only setups in 2026. CAPI recovers them by sending events server-side, bypassing the browser.

---

## Pixel vs CAPI (they work together)

| | Pixel (client) | CAPI (server) |
|---|---|---|
| Where events originate | Browser JavaScript | Your server |
| Affected by ad blockers | Yes | No |
| Affected by iOS 14+ | Yes | Partially (IDFA still restricted) |
| Affected by cookie loss | Yes | No |
| Includes device/browser context | Yes (User-Agent, viewport) | Only what you pass explicitly |
| Includes first-party data | Limited | Full (email, phone, etc. hashed) |

**Recommended setup**: run both and deduplicate.

---

## The minimum viable CAPI event

```python
import hashlib
import time
import requests

PIXEL_ID = "YOUR_PIXEL_ID"
ACCESS_TOKEN = "YOUR_CAPI_ACCESS_TOKEN"  # not your regular Marketing API token

def hash_pii(value: str) -> str:
    """Hash PII with SHA256 after lowercase + strip whitespace."""
    return hashlib.sha256(value.lower().strip().encode()).hexdigest()

event = {
    "event_name": "Purchase",
    "event_time": int(time.time()),
    "event_id": "unique-event-id-for-deduplication",  # critical for dedup with Pixel
    "action_source": "website",
    "event_source_url": "https://example.com/order-complete",
    "user_data": {
        "em": [hash_pii("user@example.com")],
        "ph": [hash_pii("+12345678900")],
        "client_ip_address": "1.2.3.4",
        "client_user_agent": "Mozilla/5.0 ...",
        "fbp": "fb.1.1234567890.1234567890",  # from Facebook Pixel cookie
        "fbc": "fb.1.1234567890.AbCdEfGhIjK",  # from fbclid URL param
    },
    "custom_data": {
        "currency": "USD",
        "value": 99.95,
        "content_ids": ["PRODUCT_SKU_123"],
        "content_type": "product",
    }
}

resp = requests.post(
    f"https://graph.facebook.com/v24.0/{PIXEL_ID}/events",
    json={"data": [event], "access_token": ACCESS_TOKEN}
)
```

---

## Event Match Quality (EMQ)

Meta scores every CAPI event 0–10 based on how well the user_data helps match to a Facebook user. **This matters more than volume.**

### EMQ thresholds

| Score | Quality | Effect |
|---|---|---|
| < 5 | Poor | Event barely useful for attribution |
| 5–7 | OK | Usable but not optimal |
| 7+ | Good | Standard target |
| 8.8–9.3 | Optimal | Ideal for Purchase events |
| 9.5+ | Exceptional | Usually only with logged-in users + high-quality data |

### How to raise EMQ

1. **Hash all of these PII fields** and pass them in `user_data`:
   - `em` (email) — highest impact
   - `ph` (phone) — second highest
   - `fn` (first name)
   - `ln` (last name)
   - `ct` (city)
   - `st` (state)
   - `zp` (zip)
   - `country` (2-letter code)
   - `db` (date of birth, YYYYMMDD)
   - `ge` (gender, `m`/`f`)
   - `external_id` (your user ID, hashed)

2. **Always include browser context** when available:
   - `client_ip_address`
   - `client_user_agent`
   - `fbp` (Pixel cookie value, not hashed)
   - `fbc` (click ID from URL, not hashed)

3. **Normalize before hashing**:
   - Email: lowercase + strip whitespace
   - Phone: E.164 format (`+12345678900`), no hash formatting chars
   - Names: lowercase, strip whitespace, no diacritics
   - Country: lowercase 2-letter code

Hash with SHA-256. Don't hash `client_ip_address`, `client_user_agent`, `fbp`, `fbc`.

---

## Deduplication with Pixel

When both Pixel and CAPI fire for the same event, Meta deduplicates using `event_id`. **Use the same `event_id` in both.**

### Client-side (Pixel)

```javascript
fbq('track', 'Purchase', {
    value: 99.95,
    currency: 'USD'
}, {
    eventID: 'order-12345-unique-id'
});
```

### Server-side (CAPI)

```python
event = {
    "event_name": "Purchase",
    "event_id": "order-12345-unique-id",  # SAME as Pixel eventID
    # ...
}
```

Without matching `event_id`s, Meta counts both events separately → 2× inflated conversions → broken ROAS.

---

## Event timing

Meta accepts events up to **7 days old** for attribution purposes. But for algorithm optimization:

- **Real-time** (< 1 min): ideal — optimization algorithm uses fresh signal
- **Near real-time** (< 1 hour): fine
- **Delayed** (> 1 hour): gradually loses value for optimization; still works for reporting
- **Offline conversions** (hours/days later, e.g. CRM purchases): still valuable for reporting and audience building

### `event_time` format

Unix timestamp in seconds. Meta rejects events > 7 days old or > 1 hour in the future.

---

## Test events tool

Before shipping CAPI to production, use the test events tool:

1. Generate a test event code: `Events Manager → Data sources → Your pixel → Test events tab`
2. Add `test_event_code` to your event payload (dev/staging only!)
3. Events appear in the Test Events tab within 20 seconds
4. Verify EMQ score, matched user_data fields, deduplication with Pixel

```python
event["test_event_code"] = "TEST12345"  # remove for production!
```

---

## Standard events to implement

Minimum recommended CAPI coverage for e-commerce / lead gen:

| Event | Trigger | Key fields |
|---|---|---|
| `PageView` | Every page view | user_data |
| `ViewContent` | Product/content page | content_ids, content_type, value, currency |
| `AddToCart` | Cart action | content_ids, value, currency |
| `InitiateCheckout` | Checkout start | value, currency |
| `Purchase` | Order complete | content_ids, value, currency, num_items |
| `Lead` | Form submit / signup | value (optional), currency (optional) |
| `CompleteRegistration` | Account created | registration_method, value |

Custom events also supported: `event_name: "YourCustomEvent"`.

---

## Implementation paths ranked by time-to-ship

| Method | Time | Notes |
|---|---|---|
| **Shopify native CAPI** | 15–30 min | If you're on Shopify, use their built-in Facebook & Instagram app |
| **Partner platforms** (Stape, Stape.io, CustomerLabs) | 1–3 hours | Managed server-side GTM |
| **GTM Server-Side** | 2–5 hours | Full setup: server, tag config, testing |
| **Direct API integration** (Python/Node/PHP) | 10–20+ hours | Most control, longest implementation |

For most teams, **partner platforms or GTM Server-Side** hit the sweet spot of control + maintenance cost. Direct API is only worth it if you have unusual integration requirements or build custom infrastructure.

---

## Community CAPI implementations (see [related resources](12-related-resources.md#conversions-api-server-side-tracking))

- **Next.js**: [RivercodeAB/facebook-conversion-api-nextjs](https://github.com/RivercodeAB/facebook-conversion-api-nextjs)
- **Laravel**: [esign/laravel-conversions-api](https://github.com/esign/laravel-conversions-api)
- **PHP generic**: [Setono/meta-conversions-api-php-sdk](https://github.com/Setono/meta-conversions-api-php-sdk)
- **GTM Server-Side**: [facebookincubator/ConversionsAPI-Tag-for-GoogleTagManager](https://github.com/facebookincubator/ConversionsAPI-Tag-for-GoogleTagManager)
- **Magento**: [magefan/module-facebook-pixel](https://github.com/magefan/module-facebook-pixel)

---

## Common pitfalls

### 1. Different event_id between Pixel and CAPI
Result: conversions counted twice, fake ROAS lift, broken optimization.
Fix: generate `event_id` server-side, pass same value to both frontend (Pixel) and backend (CAPI).

### 2. Forgetting to hash PII
Result: events rejected with validation error, or accepted with terrible EMQ.
Fix: hash every PII field with SHA-256 after lowercase + strip.

### 3. Missing `fbp` / `fbc`
Result: EMQ drops significantly. Match rate may be < 5.
Fix: read `_fbp` cookie and `fbclid` URL parameter on page load, store in session, include in every CAPI event.

### 4. Sending `test_event_code` in production
Result: events don't count toward real attribution.
Fix: only include `test_event_code` when explicit `IS_TESTING` flag is set.

### 5. Rate limiting the CAPI endpoint
CAPI has its own rate limits separate from Marketing API. High-volume endpoints (10k+ events/hour) may hit them. Use event batching (up to 1000 events per request) and Meta's suggestions for sharding.

---

## Sources

- [Meta: Conversions API overview](https://developers.facebook.com/docs/marketing-api/conversions-api/)
- [Meta: CAPI parameters](https://developers.facebook.com/docs/marketing-api/conversions-api/parameters/)
- [Meta: Event Match Quality](https://www.facebook.com/business/help/765081237991954)
- [Triple Whale: Facebook CAPI in 2026](https://www.triplewhale.com/blog/facebook-capi)
- [Ingest Labs: Meta CAPI 2026 guide](https://ingestlabs.com/blogs/meta-capi-setup-complete-implementation-guide-for-facebook-conversion-api-2026/)

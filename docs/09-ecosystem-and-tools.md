# Ecosystem & Tools: What to Use When

> `last_verified: Marketing API v24.0 (October 2025)`

There are dozens of ways to talk to the Meta Marketing API — official SDKs, MCP servers, ETL vendors, no-code connectors, and writing raw HTTP yourself. Picking the wrong one costs weeks. This doc is the decision guide.

---

## The four layers

```
┌─────────────────────────────────────────────────┐
│  Layer 4: AI agents (Claude Code, Cursor)       │
│     via MCP servers                              │
├─────────────────────────────────────────────────┤
│  Layer 3: Managed ETL vendors                   │
│     Fivetran, Supermetrics, Funnel, Windsor     │
├─────────────────────────────────────────────────┤
│  Layer 2: Official SDKs                         │
│     Python, PHP, Node, Java, Ruby               │
├─────────────────────────────────────────────────┤
│  Layer 1: Raw HTTP                              │
│     requests / curl / your own wrapper          │
└─────────────────────────────────────────────────┘
```

Each layer trades control for convenience.

---

## Decision tree

### "I need to pull ads data into a data warehouse"
→ **Layer 3 (ETL vendor)**. Fivetran, Supermetrics, Funnel, Improvado, Windsor all solve this. Don't build your own pipeline unless you have a reason.

Exception: if you're pulling from 10+ accounts with custom transformations, consider Layer 1 (raw HTTP) — you'll hit ETL vendor row pricing pain.

### "I need to automate campaign creation / ad uploads"
→ **Layer 1 or Layer 2**. SDK if you like the ergonomics, raw HTTP if you want full control over error handling and rate limits. SDK cursor pagination has known issues ([see pitfall 10](07-pitfalls.md#pitfall-10-sdk-cursor-auto-pagination)).

### "I want an AI to manage ads via chat"
→ **Layer 4 (MCP server)**. Pipeboard, Konquest, Armavita, or build your own. See comparison below.

### "I want to analyze historical data"
→ Already in a warehouse: query the warehouse (layer below). Not in a warehouse: Layer 1 with async insights.

### "I'm building a product on top of Meta Ads"
→ **Layer 1**. You'll need direct control over rate limits, retries, error handling, and caching.

---

## Raw HTTP (Layer 1): when and why

**Use when**:
- You need to read `X-Business-Use-Case-Usage` headers ([example](../examples/backoff_and_monitor.py))
- You want fine-grained control over retries and backoff
- You're writing production automation at scale (100+ accounts)
- You need to work around SDK bugs

**Skip when**:
- You're prototyping (SDK is faster)
- Your team doesn't have time for error-handling code

**Tradeoffs**:
- ✅ Full visibility, full control
- ❌ You write everything (pagination, auth refresh, error classification)

---

## Official SDKs (Layer 2)

Meta maintains:

| SDK | Repo | Stars | Notes |
|---|---|---|---|
| Python | [facebook-python-business-sdk](https://github.com/facebook/facebook-python-business-sdk) | 1.5k | Most popular. Known pagination issues ([#446](https://github.com/facebook/facebook-python-business-sdk/issues/446)) |
| PHP | [facebook-php-business-sdk](https://github.com/facebook/facebook-php-business-sdk) | 900 | Mature |
| Node | [facebook-nodejs-business-sdk](https://github.com/facebook/facebook-nodejs-business-sdk) | 590 | — |
| Java | [facebook-java-business-sdk](https://github.com/facebook/facebook-java-business-sdk) | 455 | — |
| Ruby | [facebook-ruby-business-sdk](https://github.com/facebook/facebook-ruby-business-sdk) | 215 | — |

Third-party:
- [arsduo/koala](https://github.com/arsduo/koala) (3.6k stars) — Ruby, lightweight, Graph + Marketing + Atlas
- [fbRads](https://github.com/daroczig/fbRads) (157 stars) — R library

**Use when**:
- You're writing Python/PHP/Node/Java/Ruby and don't need exotic features
- You want typed request objects and auto-retry basics

**Skip when**:
- You need to inspect raw headers (SDKs abstract them away)
- You hit rate-limit issues (SDK's automatic pagination is the bug)

---

## Managed ETL (Layer 3)

| Vendor | Strengths | Pricing model |
|---|---|---|
| **Fivetran** | Enterprise scale, 660+ connectors | Per-row, expensive at scale |
| **Supermetrics** | Dashboards + warehouse support | Per-connector subscription |
| **Funnel.io** | Storage + modeling inside the platform | Starts $400/mo (Feb 2026) |
| **Improvado** | Marketing Cloud Data Model (MCDM) | Enterprise custom pricing |
| **Windsor.ai** | 325+ connectors, lower cost | Tiered |
| **Airbyte** (OSS) | Self-host, free OSS tier | Self-hosted = infra cost only |
| **Stitch** (now Talend) | Simple, reliable | Per-row |

**When it's worth the cost**:
- Spend > $50k/mo on ads (the ETL subscription is noise in your budget)
- Team doesn't have data engineering resources
- You need dashboards more than raw control

**When to DIY**:
- Heavy custom transformations
- Non-standard reporting requirements
- You're comfortable with the rate limit + async workflow (we teach it in [docs 01](01-rate-limits.md) and [02](02-insights-api.md))

---

## MCP Servers for AI agents (Layer 4)

MCP (Model Context Protocol) servers let Claude, Cursor, ChatGPT, and other LLMs call the Meta API directly. Pick one:

| Server | Stars | Tools | Hosted? | Notes |
|---|---|---|---|---|
| [pipeboard-co/meta-ads-mcp](https://github.com/pipeboard-co/meta-ads-mcp) | 770 | 28+ | Yes (remote MCP) | Most popular. Cloud-hosted option. Docs thin on rate limits |
| [irinabuht12-oss/google-meta-ads-ga4-mcp](https://github.com/irinabuht12-oss/google-meta-ads-ga4-mcp) | 237 | 250+ | No | Multi-platform (Google + Meta + GA4) |
| [EfrainTorres/armavita-meta-ads-mcp](https://github.com/EfrainTorres/armavita-meta-ads-mcp) | 29 | — | No | v25-ready, token redaction |
| [brandu-mos/konquest-meta-ads-mcp](https://github.com/brandu-mos/konquest-meta-ads-mcp) | 11 | 57 | No | "Supervised" with safety gates |

**Use when**:
- You want AI to execute ad ops without writing custom code
- You're comfortable giving an LLM write access to your ad account (start with PAUSED-only scopes)

**Skip when**:
- You need deterministic, auditable automation (write your own)
- You manage many accounts with different access tokens (most MCP servers assume one token)

**Selection heuristic**:
- Starting out → `pipeboard-co/meta-ads-mcp` (most mature, best docs)
- Multi-platform → `irinabuht12-oss/google-meta-ads-ga4-mcp`
- Safety-critical → `konquest-meta-ads-mcp` (explicit gates)
- Bleeding edge (v25) → `armavita-meta-ads-mcp`

---

## What this guide + MCP looks like together

If you're using an MCP server in Claude Code or Cursor, this guide fills the knowledge gap. MCP servers don't teach you:
- What rate limits actually are → [docs/01](01-rate-limits.md)
- Why your insights call timed out → [docs/02](02-insights-api.md)
- Why your budget update failed after the 5th try → [docs/03](03-budgets-and-learning-phase.md)
- Which creative fields are deprecated → [docs/05](05-deprecations-2026.md)

Drop this repo into your Claude Code project as `context/` or reference it in your system prompt so the LLM has the failure-mode knowledge when it uses the MCP.

---

## Also-relevant resources

- [Meta Developer Blog](https://developers.facebook.com/blog/) — quarterly release announcements
- [Marketing API Changelog](https://developers.facebook.com/docs/marketing-api/marketing-api-changelog/versions/) — all breaking changes
- [Facebook Ads Library](https://www.facebook.com/ads/library/) — competitor ad research
- [Ad Library API](https://www.facebook.com/ads/library/api) — programmatic access to running ads
- [awesome-agentic-advertising](https://github.com/jshorwitz/awesome-agentic-advertising) — broader AI+ads list

---

## What this guide does NOT cover (by design)

- **Ads Manager UI workflows** — use Meta's own docs or YouTube tutorials
- **CRO / copy / creative strategy** — different skill set, different repos
- **Pixel + CAPI implementation** — in our roadmap, not here yet (see [customer-facing alternatives](https://www.triplewhale.com/blog/facebook-capi))
- **Third-party attribution tools** (Triple Whale, Northbeam, Rockerbox) — vendor-neutral guide

If you want any of these, raise an issue and we can discuss scope.

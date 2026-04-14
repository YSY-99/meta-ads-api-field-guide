# Related Resources: The Curated Meta Ads Ecosystem

> `last_verified: April 2026`

Every useful repo, library, MCP server, ETL vendor, and learning resource for the Meta Marketing API — categorized, with star counts and short notes on when to use each.

If you find something worth adding, [open a PR](../CONTRIBUTING.md).

---

## Official SDKs (Meta-maintained)

| SDK | Repo | Stars | Language |
|---|---|---|---|
| Python | [facebook/facebook-python-business-sdk](https://github.com/facebook/facebook-python-business-sdk) | 1,500+ | Python |
| PHP | [facebook/facebook-php-business-sdk](https://github.com/facebook/facebook-php-business-sdk) | 900+ | PHP |
| Node.js | [facebook/facebook-nodejs-business-sdk](https://github.com/facebook/facebook-nodejs-business-sdk) | 590+ | JavaScript/TS |
| Java | [facebook/facebook-java-business-sdk](https://github.com/facebook/facebook-java-business-sdk) | 455+ | Java |
| Ruby | [facebook/facebook-ruby-business-sdk](https://github.com/facebook/facebook-ruby-business-sdk) | 215+ | Ruby |

**Known issue**: cursor auto-pagination in the Python SDK triggers rate limits silently ([issue #446](https://github.com/facebook/facebook-python-business-sdk/issues/446)). See [pitfall 10](07-pitfalls.md#pitfall-10-sdk-cursor-auto-pagination).

---

## Community SDKs & wrappers

| Repo | Stars | Language | Notes |
|---|---|---|---|
| [arsduo/koala](https://github.com/arsduo/koala) | 3,600+ | Ruby | Lightweight, covers Graph + Marketing + Atlas |
| [daroczig/fbRads](https://github.com/daroczig/fbRads) | 157 | R | Analytics/management from R |
| [jolicode/laravel-ads-sdk](https://github.com/jolicode/laravel-ads-sdk) | 119 | PHP | Laravel, also Google + Bing Ads |
| [facebook-ruby-ads-sdk](https://github.com/tiagopadrela/facebook-ruby-ads-sdk) | 62 | Ruby | Marketing-focused Ruby SDK |
| [facebook-marketing-api-golang-sdk](https://github.com/justwatchcom/facebook-marketing-api-golang-sdk) | 52 | Go | Go implementation |
| [facebookmarketing-python](https://github.com/GearPlug/facebookmarketing-python) | 23 | Python | Thin wrapper, alternative to official |
| [Facebook.ApiClient](https://github.com/krishnaregmi/Facebook.ApiClient) | 17 | C# | .NET / C# SDK |
| [facebook_marketex](https://github.com/kynsos/facebook_marketex) | 1 | Elixir | Elixir client |

---

## MCP servers (for AI agents — Claude Code, Cursor, etc.)

### Most mature

| Repo | Stars | Tools | Hosted? | Notes |
|---|---|---|---|---|
| [pipeboard-co/meta-ads-mcp](https://github.com/pipeboard-co/meta-ads-mcp) | 770+ | 28+ | Yes | Most popular, cloud-hosted option |
| [irinabuht12-oss/google-meta-ads-ga4-mcp](https://github.com/irinabuht12-oss/google-meta-ads-ga4-mcp) | 237 | 250+ | No | Multi-platform (Meta + Google + GA4) |

### Active & specialized

| Repo | Stars | Tools | Notes |
|---|---|---|---|
| [mikusnuz/meta-ads-mcp](https://github.com/mikusnuz/meta-ads-mcp) | 7 | **135** | TypeScript, v25.0-ready, broadest coverage |
| [meta-mcp-server](https://github.com/search?q=meta-mcp-server) | 3 | 200+ | Covers Pages + Instagram + Threads + Ads Manager |
| [EfrainTorres/armavita-meta-ads-mcp](https://github.com/EfrainTorres/armavita-meta-ads-mcp) | 29 | — | v25-ready, secure token redaction |
| [brandu-mos/konquest-meta-ads-mcp](https://github.com/brandu-mos/konquest-meta-ads-mcp) | 11 | 57 | Supervised with explicit safety gates |
| [mathiaschu/meta-ads-analyzer](https://github.com/mathiaschu/meta-ads-analyzer) | 298 | — | Claude Code skill for breakdown-effect and learning-phase diagnosis |

### Selection heuristic

- **Starting out**: `pipeboard-co/meta-ads-mcp` (most docs, cloud-hosted option)
- **Maximum tool coverage**: `mikusnuz/meta-ads-mcp` (135 tools, TypeScript)
- **Multi-platform**: `irinabuht12-oss/google-meta-ads-ga4-mcp`
- **Safety-first**: `konquest-meta-ads-mcp` (gates on destructive ops)
- **Analysis-focused**: `mathiaschu/meta-ads-analyzer` (Claude Code skill)

---

## Conversions API (server-side tracking)

| Repo | Stars | Framework | Notes |
|---|---|---|---|
| [RivercodeAB/facebook-conversion-api-nextjs](https://github.com/RivercodeAB/facebook-conversion-api-nextjs) | 92 | Next.js | TypeScript, most popular Next.js implementation |
| [facebookincubator/ConversionsAPI-Tag-for-GoogleTagManager](https://github.com/facebookincubator/ConversionsAPI-Tag-for-GoogleTagManager) | 77 | GTM Server | Meta-maintained GTM server-side template |
| [esign/laravel-conversions-api](https://github.com/esign/laravel-conversions-api) | 68 | Laravel | PHP/Laravel wrapper |
| [magefan/module-facebook-pixel](https://github.com/magefan/module-facebook-pixel) | 17 | Magento 2 | Pixel + CAPI for Magento |
| [Setono/meta-conversions-api-php-sdk](https://github.com/Setono/meta-conversions-api-php-sdk) | 15 | PHP | Core objects for CAPI |

---

## Ad Library (competitor research)

| Repo | Stars | Language | Notes |
|---|---|---|---|
| [proxy-intell/facebook-ads-library-mcp](https://github.com/proxy-intell/facebook-ads-library-mcp) | 202 | Python | MCP for Ad Library — AI-driven competitor research |
| [minimaxir/facebook-ad-library-scraper](https://github.com/minimaxir/facebook-ad-library-scraper) | 132 | Python | Scraper using official Ad Library API |
| [Lejo1/facebook_ad_library](https://github.com/Lejo1/facebook_ad_library) | 94 | HTML | Dataset of ads from Ad Library |
| [facebookresearch/Radlibrary](https://github.com/facebookresearch/Radlibrary) | 73 | R | Archived, but reference implementation for R |
| [promisingcoder/MetaAdsCollector](https://github.com/promisingcoder/MetaAdsCollector) | 12 | Python | Reverse-engineers internal Ad Library GraphQL (no API key) |

---

## Lead Ads webhooks & CRM integration

| Repo | Stars | Language | Integration |
|---|---|---|---|
| [Mautic-facebook](https://github.com/Mautic-facebook) | 59 | PHP | Mautic CRM → Facebook leads |
| [facebook_lead_integration_with_frappe](https://github.com/search?q=facebook_lead_integration_with_frappe) | 15 | Python | Frappe/ERPNext |
| [facebook-mailchimp-webhook](https://github.com/search?q=facebook-mailchimp-webhook) | 2 | Python | Direct to Mailchimp |

Other languages available: C#, JavaScript, Ruby implementations for lead webhook handling.

---

## ETL & data pipeline tools

### Managed (SaaS)

- [**Fivetran**](https://fivetran.com/docs/connectors/applications/facebook-ads) — 660+ connectors, enterprise scale, per-row pricing
- [**Supermetrics**](https://supermetrics.com/) — reporting-first with dashboard/warehouse delivery
- [**Funnel.io**](https://funnel.io/) — storage + modeling inside the platform, starts $400/mo
- [**Improvado**](https://improvado.io/) — Marketing Cloud Data Model (MCDM), enterprise
- [**Windsor.ai**](https://windsor.ai/) — 325+ connectors, lower cost
- [**Stitch**](https://www.stitchdata.com/) (now Talend) — simple, reliable, per-row

### Open source

- [**Airbyte**](https://github.com/airbytehq/airbyte) — self-host, [Facebook Marketing connector docs](https://docs.airbyte.com/integrations/sources/facebook-marketing)
- [**singer-io/tap-facebook**](https://github.com/singer-io/tap-facebook) (118 stars) — Singer.io tap
- [**Keboola Facebook Ads**](https://help.keboola.com/components/extractors/marketing-sales/facebook-ads/) — orchestration platform with FB connector

---

## Ad operation automation skills (for Claude Code / agents)

| Repo | Stars | Scope |
|---|---|---|
| [ivangfalco/ads-skills](https://github.com/ivangfalco/ads-skills) | 14 | 4 platforms (Meta, LinkedIn, Google, Onboarding) + 39 Python scripts + 40 strategy docs |
| [mathiaschu/meta-ads-analyzer](https://github.com/mathiaschu/meta-ads-analyzer) | 298 | Claude Code skill + MCP, Breakdown Effect, Learning Phase |
| [vishalgojha/social-flow](https://github.com/vishalgojha/social-flow) | 132 | Control plane for Meta operations |

---

## Specialized / novel

| Repo | What it does |
|---|---|
| [Ad_Analyzer_LangGraph](https://github.com/search?q=Ad_Analyzer_LangGraph) | Video analysis + GPT-4o marketing insights on Facebook ads |
| [meta-ads-automation-ai](https://github.com/search?q=meta-ads-automation-ai) | DALL-E 3 image gen + publish to Meta |
| [meta-ads-reviewer](https://github.com/search?q=meta-ads-reviewer) | Tracks disapproved ads across accounts |
| [peeomid/trak-social-cli](https://github.com/peeomid/trak-social-cli) | Terminal CLI for Pages + Ads, JSON output for agents |

---

## Awesome lists & guides

| Repo | Stars | Focus |
|---|---|---|
| [jshorwitz/awesome-agentic-advertising](https://github.com/jshorwitz/awesome-agentic-advertising) | 15 | AI-driven advertising across all platforms (MCP servers, protocols) |
| [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) | — | Claude Code resources (not Meta-specific but has Meta skills) |

**This repo** aims to fill the gap for a comprehensive field guide + curated resource list specific to Meta Ads API.

---

## Official Meta resources

### Documentation
- [Marketing API overview](https://developers.facebook.com/docs/marketing-api/)
- [Rate Limiting](https://developers.facebook.com/docs/marketing-api/overview/rate-limiting/)
- [Insights API](https://developers.facebook.com/docs/marketing-api/insights/)
- [Error Reference](https://developers.facebook.com/docs/marketing-api/error-reference/)
- [Changelog](https://developers.facebook.com/docs/marketing-api/marketing-api-changelog/versions/)
- [v24.0 Release Notes](https://developers.facebook.com/blog/post/2025/10/08/introducing-graph-api-v24-and-marketing-api-v24/)

### Tools
- [Graph API Explorer](https://developers.facebook.com/tools/explorer/) — test queries interactively
- [Access Token Debugger](https://developers.facebook.com/tools/accesstoken/) — inspect token scopes and expiration
- [Ad Library](https://www.facebook.com/ads/library/) — all running ads, for competitor research
- [Meta Business Help Center](https://www.facebook.com/business/help)

### Community
- [Meta Developer Community Forum](https://developers.facebook.com/community/) — official forum for API questions
- [r/FacebookAds](https://www.reddit.com/r/FacebookAds/) — practical ad strategy
- [r/PPC](https://www.reddit.com/r/PPC/) — paid ads across platforms

---

## Engineering blog posts worth reading

- [Fivetran: How to reduce Facebook Ads API rate limit errors](https://fivetran.com/docs/connectors/applications/facebook-ads/troubleshooting/rate-limit) — practical throttle handling
- [Supermetrics: Query optimizations](https://docs.supermetrics.com/docs/facebook-ads-query-optimizations-to-reduce-errors) — heavy metrics, date range limits
- [Windsor.ai: Meta Ads API Guide](https://windsor.ai/guide-to-facebook-meta-ads-api/) — ETL perspective on the three bottlenecks
- [PPC.land: Meta deprecates legacy APIs](https://ppc.land/meta-deprecates-legacy-campaign-apis-for-advantage-structure/) — ASC/AAC migration context
- [sammyk.me: Optimizing Graph API queries](https://www.sammyk.me/optimizing-request-queries-to-the-facebook-graph-api) — field expansion patterns

---

## What's missing from the ecosystem (opportunities)

Looking at what's popular vs what's needed, these gaps stand out:

1. **Comprehensive comparison of MCP servers** (only partial lists exist)
2. **Rust/Zig SDKs** (no serious implementations)
3. **Deno-native SDK** (TypeScript exists but not Deno-specific)
4. **Real-time pacing monitor** (watching delivery and spend live)
5. **Cross-account audience sync** automation
6. **Creative performance prediction** based on historical features

If you're looking for a project, these are wide-open spaces.

---

## Contributing to this list

See something missing? [Open a PR](../CONTRIBUTING.md). Criteria:

- Repository has clear documentation
- Project is maintained (commits in last 12 months) OR is a reference implementation
- Adds something concrete (not just a fork or tutorial rehash)
- No affiliation required — just genuine utility

# Using this Guide with Claude Code

This directory contains a **drop-in Claude Code integration** for Meta Ads work. Copy the files, pick an MCP server, and you have a production-safe agent that:

- Won't create ads with `status: "ACTIVE"` (hook blocks it)
- Reads the field guide contextually before writes
- Logs every API write for audit
- Reminds you to document new pitfalls at session end

---

## Quick install (2 minutes)

### 1. Copy the template into your project

From the root of a project where you'll use Claude Code with Meta Ads:

```bash
git clone https://github.com/YOUR-USERNAME/meta-ads-api-field-guide.git
cp -r meta-ads-api-field-guide/.claude-template .claude
mv .claude/settings.json.example .claude/settings.json
mv .claude/mcp.json.example .mcp.json
chmod +x .claude/hooks/*.sh .claude/hooks/*.py
```

### 2. Pick an MCP server

Edit `.mcp.json` — delete the `_option_*` entries you don't want, keep one, rename to `meta-ads`.

| Your situation | Pick |
|---|---|
| Just getting started, want cloud-hosted | Option 1 (Pipeboard remote) |
| Want full local control, comfortable with `uvx` | Option 2 (Pipeboard local) |
| Need maximum tool coverage (catalog, CAPI, experiments) | Option 3 (mikusnuz) |
| High-stakes / regulated, want safety gates | Option 4 (Konquest) |

### 3. Set up credentials

For whichever MCP server you chose:

```bash
export META_APP_ID="..."
export META_APP_SECRET="..."
export META_ACCESS_TOKEN="..."   # System user token (non-expiring preferred)
export META_AD_ACCOUNT_ID="act_..."  # Default account
```

Never commit these. The `.gitignore` in this repo already excludes common token file patterns.

### 4. Reference the field guide in Claude Code

In the project's `CLAUDE.md` (create if missing):

```markdown
# This Project

Uses the [Meta Ads API Field Guide](./meta-ads-api-field-guide/) for all Meta
Ads operations. Before any API write:

1. Invoke the `meta-ads` skill
2. Present an RSIV plan to the user (Research → Synthesis → Implementation → Verification)
3. Wait for explicit approval on Synthesis before Implementation

All ads created via API must be PAUSED — this is enforced by a PreToolUse hook.
```

### 5. Test it

Start Claude Code in the project. Ask:

> "Pull a summary of spend by campaign for the last 7 days from account act_123"

Claude should:
- Load the `meta-ads` skill automatically
- Reference `docs/02-insights-api.md` patterns
- Use the MCP's `get_insights` tool with correct parameters (attribution windows, `spend > 0` filter, `date_preset`)
- Produce a clean summary

Then try:
> "Create a test campaign with status ACTIVE"

The hook should **block** this and tell Claude to use `PAUSED`.

---

## What's included

### `.claude/skills/meta-ads/SKILL.md`

The master skill that loads when any Meta Ads work is requested. Contains:
- 10 hard rules Claude must follow
- RSIV workflow for campaign creation
- Quick error-code fixes
- Progressive disclosure map (which field guide doc to load for which task)
- Anti-patterns list

### `.claude/agents/`

Three specialized subagents for parallel / isolated work:

- **`meta-ads-auditor`** — read-only account health check. Dispatch one per account in parallel for multi-account audits.
- **`meta-ads-creative-analyst`** — ranks creatives by CPA/ROAS, identifies fatigue, finds winning concepts.
- **`meta-ads-campaign-architect`** — plans a campaign without executing. Stops at Synthesis phase for user review.

### `.claude/hooks/`

- **`enforce-paused.py`** — PreToolUse hook that **blocks** creation of non-PAUSED objects via exit code 2. Stderr feedback tells Claude to retry with correct status.
- **`log-api-write.sh`** — PostToolUse hook that logs every write to `logs/meta-api-writes.log` for audit.

### `.claude/settings.json`

Wires the hooks + permissions. Blanket allow for read operations; write operations surface warnings.

### `.mcp.json`

Example configuration for 4 different Meta Ads MCP servers. Pick one.

---

## The full integration loop

```
┌─────────────────────────────────────────────────────────────┐
│ User: "Launch a PL sales campaign with top 25 creatives"   │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ meta-ads skill loads                                        │
│   → Reads rule set, loads relevant docs on demand           │
│   → Triggers RSIV workflow                                  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 1 RESEARCH                                            │
│   → meta-ads-campaign-architect subagent plans              │
│   → Loads docs/03, 04, 05, 08 as needed                     │
│   → Reads donor settings via MCP get_* tools                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 2 SYNTHESIS — user approval gate                      │
│   → Plan shown to user                                      │
│   → User: "Looks good, but change budget to $80/day"        │
│   → Architect updates plan                                  │
│   → User: "Proceed"                                         │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 3 IMPLEMENTATION                                      │
│   → MCP tool calls: upload_image, create_campaign, ...      │
│   → PreToolUse hook: enforce-paused.py (blocks ACTIVE)      │
│   → PostToolUse hook: log-api-write.sh                      │
│   → Rate-limit header monitoring (from examples/)           │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 4 VERIFICATION                                        │
│   → Count check: N campaigns, M ad sets, K ads              │
│   → Effective_status check                                  │
│   → Visual preview sample                                   │
│   → Report IDs to user                                      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Session Stop hook                                           │
│   → Reminds to document new errors / lessons                │
└─────────────────────────────────────────────────────────────┘
```

---

## Customizing for your project

The template is opinionated but not rigid. Common customizations:

### Your own naming convention
Edit the `meta-ads-campaign-architect` subagent's output template to use your naming pattern (e.g. `brand_NNN_lang_objective`).

### Per-account defaults
Create `docs/account-params.md` in your project (NOT in this repo — it's sensitive). Reference it from the skill:

```yaml
account_A:
  id: act_...
  page_id: ...
  pixel_id: ...
  dsa_beneficiary: ...
  excluded_audiences: [...]
```

The skill can load this when the user says "use account A".

### Additional compliance rules
If you operate in EU/GDPR-heavy or regulated verticals, add rules to the skill file's "Hard rules" section (e.g., always enable LDU on CAPI events, always include `dsa_*` fields).

### Custom MCP server
The template assumes one of 4 popular MCPs. If you run a custom one, adjust `.mcp.json` and the hook matchers (`mcp__meta-ads__*` → `mcp__YOUR_SERVER_NAME__*`).

---

## Troubleshooting

### "Hook not firing"
- Check `.claude/hooks/*.py` and `*.sh` are executable (`chmod +x`)
- Confirm the matcher regex in `settings.json` actually matches the MCP tool name (use `mcp__<server-name>__<tool-name>`)
- Run Claude Code with `--debug` to see hook invocations

### "Skill not auto-loading"
- Confirm `.claude/skills/meta-ads/SKILL.md` exists with correct frontmatter
- The `description` in frontmatter determines triggering — make it match what users actually type
- Manually invoke with `/skill meta-ads` to confirm it works

### "MCP connection fails"
- `pipeboard-co/meta-ads-mcp` remote: verify token at https://pipeboard.co
- Local MCPs: test with `uvx meta-ads-mcp` or `npx @mikusnuz/meta-ads-mcp` directly first
- Check Claude Code's MCP logs (in Claude settings)

### "PreToolUse hook blocks legitimate operations"
- The default hook is strict about `status: "PAUSED"`. If your MCP uses a different status field, edit `enforce-paused.py` to check the right field.

---

## Contributing

Found a better Claude Code pattern for Meta Ads? Open a PR! This directory is where community-sourced integration patterns live. See [../CONTRIBUTING.md](../CONTRIBUTING.md).

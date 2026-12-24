---
name: sync-openrouter-models
description: Queries OpenRouter MCP for live models, pricing, rankings, and credits to generate timestamped free and paid JSON profiles in claude-shared/configs/ tuned for dev analysis, coding, and UI/UX design.
allowed-tools: mcp__openrouter__* Bash(date:*) Bash(ls:*) Bash(rm:*) Bash(readlink:*) Write Read
---

# Sync OpenRouter Models to Shared Workspace Configs

## Objective
Resolve the real path of this skill directory (following symlinks back to `claude-shared/skills/sync-openrouter-models/`), navigate two levels up to `claude-shared/configs/`, and generate two timestamped config files:
1. `claude-shared/configs/settings.openrouter-free-<YYYYMMDD-HHMM>.json`
2. `claude-shared/configs/settings.openrouter-paid-<YYYYMMDD-HHMM>.json`

## Workflow
1. **Timestamp & Target Path:**
   - Run `date +"%Y%m%d-%H%M"` to get `<TS>`.
   - Resolve the symlink target of `.claude/skills/sync-openrouter-models` so files are written into the central `claude-shared/configs/` folder regardless of where the active repo sits on disk.
2. **Fetch Live Data via `openrouter` MCP:**
   - Check account **credit balance** and free-tier daily quota (`>= $10` lifetime credits unlocks 1,000 req/day).
   - Fetch current **models, context lengths, tool-calling support, and vision support** (for UI/UX screenshots/wireframes).
   - Check latest **OpenRouter Programming/Coding rankings** and routing suffix docs (`:exacto`, `:nitro`, `:floor`).
3. **Map Concrete Model IDs (No Meta-Router Slugs):**
   - **`ANTHROPIC_MODEL` (Primary Coding & UI Loop):** Top tool-calling coding/frontend model (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_OPUS_MODEL` (Dev Analysis & Architecture):** Deepest reasoning model (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_SONNET_MODEL` (UI/UX Design & Components):** Strongest HTML/CSS/React + multimodal UI model (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_FABLE_MODEL` (Specs & Large Codebase Audits):** High-context model (`>= 200k` tokens).
   - **`ANTHROPIC_DEFAULT_HAIKU_MODEL` (Fast Summaries & Linting):** Lowest-latency model (`:nitro` in paid).
   - **`CLAUDE_CODE_SUBAGENT_MODEL` (Parallel Subagents & Tests):** Cost-efficient tool-calling model (`:floor` in paid).
4. **Write & Prune:**
   - Write both JSON files into `claude-shared/configs/` preserving `"ANTHROPIC_BASE_URL": "https://openrouter.ai"`, `"apiKeyHelper": "printf '%s' \"$OPENROUTER_API_KEY\""`, and `"statusLine": { "type": "command", "command": "node \"${CLAUDE_PROJECT_DIR}/.claude/scripts/statusline.mjs\"", "padding": 1 }`.
   - Keep the `*-default.json` files and the **3 newest** timestamped files per category (`free` and `paid`); delete older timestamped files.
5. **Summary Output:**
   - Display current credit balance, generated file paths, and a role-by-role comparison table (model ID, vision support, context window, and token prices).

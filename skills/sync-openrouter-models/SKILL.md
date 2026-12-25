---
name: sync-openrouter-models
description: Queries OpenRouter MCP for live models, pricing, rankings, and credits to generate timestamped free and paid JSON profiles in claude-shared/configs/ tuned for full-stack coding, UI/UX design, requirements analysis, and software architecture, and DevOps/IaC/multi-cloud.
allowed-tools: mcp__openrouter__* Bash(claude mcp list:*) Bash(claude mcp get:*) Bash(date:*) Bash(mkdir:*) Bash(code -r:*) Bash(ls:*) Bash(rm:*) Bash(readlink:*) Write Read
---

# Sync OpenRouter Models to Shared Workspace Configs

## Objective
Resolve the real path of this skill directory (following symlinks back to `claude-shared/skills/sync-openrouter-models/`), navigate two levels up to `claude-shared/configs/`, and generate two timestamped config files:
1. `claude-shared/configs/settings.openrouter-free-<YYYYMMDD-HHMM>.json`
2. `claude-shared/configs/settings.openrouter-paid-<YYYYMMDD-HHMM>.json`

and one log file with the **same `<TS>`**: `claude-shared/configs/logs/model-sync-log-<YYYYMMDD-HHMM>.md`.

## Workflow
1. **Timestamp & Target Path:**
   - Run `date +"%Y%m%d-%H%M"` to get `<TS>`.
   - Resolve the symlink target of `.claude/skills/sync-openrouter-models` so files are written into the central `claude-shared/configs/` folder regardless of where the active repo sits on disk.
2. **Ensure the `openrouter` MCP Connection, then Fetch Live Data:**
   - **Check the connection:** run `claude mcp list` (and/or check the project `.mcp.json`) for a server named `openrouter`. If it exists and is connected, skip to "Fetch".
   - **If missing, ask the user for permission before adding it.** Name the exact command and scope in the question. Prefer **project scope** (writes `.mcp.json` in the active repo) over user/global scope; only use `--scope user` if the user explicitly asks. Per https://openrouter.ai/docs/guides/overview/mcp-server:
     - `claude mcp add --scope project --transport http openrouter https://mcp.openrouter.ai/mcp`
     - Then authenticate (OAuth, no API key env var): `claude mcp login openrouter`, or `/mcp` -> `openrouter` -> Authenticate. Approval issues a dedicated key. On the approval screen, set it to **expire in 7 days** with a **$5 default spend cap** (lower the $10 default to $5), in the **default OpenRouter workspace**.
     - **Expired key:** if the server is connected but tool calls fail with auth errors (key expired), re-authenticate (`claude mcp login openrouter` or `/mcp` -> `openrouter` -> Authenticate) and issue a new key with the same settings: 7-day expiry, $5 default spend cap, default OpenRouter workspace.
     - Do not use the old URLs `https://openrouter.ai/mcp` or `https://openrouter.ai/mcp/mcp`.
     - If the user declines or auth cannot complete, stop and report; do not invent model data.
   - **Fetch** (read-only tools such as `list-models`, `get-model`, `list-daily-model-rankings`, `list-benchmarks`, `get-credits`, `search-docs`; never call inference tools that spend credits):
     - Account **credit balance** and free-tier daily quota (`>= $10` lifetime credits unlocks 1,000 req/day).
     - Current **models, context lengths, tool-calling support, and vision support**, restricted to models capable of all of: **full-stack coding**, **UI/UX design**, **requirements/business analysis**, **software architecture**, and **DevOps + IaC (Terraform, CloudFormation, Bicep, Pulumi, Kubernetes, CI/CD) with AWS, Azure, and Google Cloud expertise**. Drop models that are only good at one of these (e.g. image-only, tiny, or non-tool-calling models).
     - Latest **OpenRouter Programming/Coding rankings** and benchmarks, plus routing suffix docs (`:exacto`, `:nitro`, `:floor`).
3. **Map Concrete Model IDs (No Meta-Router Slugs):**
   - **`ANTHROPIC_MODEL` (Primary Coding & UI Loop):** Top tool-calling coding/frontend model (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_OPUS_MODEL` (Dev Analysis, Architecture & Cloud/IaC):** Deepest reasoning model, also strong at DevOps, IaC, and AWS/Azure/GCP design (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_SONNET_MODEL` (Full-Stack Coding):** Strongest full-stack coding model, framework-agnostic: pick by overall coding rankings/benchmarks across frontend and backend work, not by any single framework (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_FABLE_MODEL` (Specs & Large Codebase Audits):** High-context model (`>= 200k` tokens).
   - **`ANTHROPIC_DEFAULT_HAIKU_MODEL` (Fast Summaries & Linting):** Lowest-latency model (`:nitro` in paid).
   - **`CLAUDE_CODE_SUBAGENT_MODEL` (Parallel Subagents & Tests):** Cost-efficient tool-calling model (`:floor` in paid).
4. **Write & Prune:**
   - Write both JSON files into `claude-shared/configs/` preserving `"ANTHROPIC_BASE_URL": "https://openrouter.ai/api"` (no `/v1`; the bare `https://openrouter.ai` returns 404 and Claude Code reports a model-not-found error), `"apiKeyHelper": "zsh -c 'printf \"%s\" \"$OPENROUTER_API_KEY\"'"` (a fresh zsh reads `~/.zshenv`, so the key resolves even if VS Code was launched before it was exported), and `"statusLine": { "type": "command", "command": "node \"${CLAUDE_PROJECT_DIR}/.claude/scripts/statusline.mjs\"", "padding": 1 }`. Also include a top-level `"modelSettings"` object where every model ID used in the profile (`ANTHROPIC_MODEL`, each `ANTHROPIC_DEFAULT_*_MODEL`, `CLAUDE_CODE_SUBAGENT_MODEL`) has `{ "autoCompactWindow": 400000 }` (the value of `AUTO_COMPACT_WINDOW` in `scripts/workspace-utils.mjs`); the switch script also enforces this when copying a profile.
   - Keep the `*-default.json` files and the **3 newest** timestamped files per category (`free` and `paid`); delete older timestamped files.
5. **Write the Sync Log:**
   - Create `claude-shared/configs/logs/` if missing and write `model-sync-log-<TS>.md` using the exact same `<TS>` as the two JSON files.
   - Sections, in order:
     1. **Account and key status:** credits, free-model quota, key spend cap, key expiry, workspace.
     2. **Free profile table** and **Paid profile table:** role, env var, model ID, price in/out ($/M tokens; free is $0), context window, vision support.
     3. **What changed:** before/after table per slot against the `*-default.json` profiles (or the previous timestamped profile); state that other slots are unchanged.
     4. **Why these models:** evidence per model (rankings, benchmark scores, price, context), plus "considered but not chosen" with the reason.
     5. **Which model for which task:** table mapping tasks (daily coding loop, full-stack features, UI/UX, requirements and architecture, DevOps/IaC/cloud, large audits, quick summaries/linting, subagents/tests) to the slot and the free and paid model.
     6. **Notes:** quota limits, key expiry, and anything not verified.
   - Keep the 3 newest logs; delete older `model-sync-log-*.md` files.
   - **Open the log immediately** in the current VS Code window: run `code -r "<absolute path to model-sync-log-<TS>.md>"` (`-r` reuses the current window). The `code` CLI has no flag for Markdown preview, so tell the user to press `Cmd+Shift+V` (or `Cmd+K V` for side-by-side) to switch the opened file to preview. If `code` is not on `PATH`, skip this and only print the log path.
6. **Summary Output:**
   - Display current credit balance, generated file paths (JSON profiles and log), and a role-by-role comparison table (model ID, vision support, context window, and token prices).
   - **End with this reminder checklist for the user** (do not skip; print it verbatim as the last thing in the output):
     1. **Check the API key exists:** the profiles use `OPENROUTER_API_KEY`, which is *not* the short-lived MCP key. Confirm you have created a key at https://openrouter.ai/keys. The secret is shown only once at creation, so copy it then.
     2. **Check the env var:** run `[ -n "$OPENROUTER_API_KEY" ] && echo set || echo missing`. If missing, run `echo 'export OPENROUTER_API_KEY="sk-or-v1-..."' >> ~/.zshrc && source ~/.zshrc` (use your real key; never paste it into chat or commit it).
     3. **Run the switch profile task:** `Cmd+Shift+P` -> `Tasks: Run Task` -> `Claude Code: Switch Profile (Select Repo & Config)`, then pick the repo and the new `[OR-FREE]` or `[OR-PAID]` profile.
     4. **Reload the VS Code window** so Claude Code picks up the new settings and env: `Cmd+Shift+P` -> `Developer: Reload Window`. If the key was just added to `~/.zshrc`, fully quit and reopen VS Code from a new terminal (`code .`) so it inherits the variable.
     5. **Verify:** run `/status` in Claude Code and confirm the base URL is `https://openrouter.ai/api` and the model is the expected one.

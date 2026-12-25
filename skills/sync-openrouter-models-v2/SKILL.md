---
name: sync-openrouter-models-v2
description: Use ONLY when the user explicitly says "sync OpenRouter models V2" (or /sync-openrouter-models-v2). Compact version of sync-openrouter-models. Never use for a plain "sync OpenRouter models" request.
allowed-tools: AskUserQuestion mcp__openrouter__* Bash(claude mcp list:*) Bash(claude mcp get:*) Bash(date:*) Bash(mkdir:*) Bash(code -r:*) Bash(ls:*) Bash(rm:*) Bash(readlink:*) Write Read
---

# Sync OpenRouter Models V2

Output in `claude-shared/configs/` (resolve via `readlink` from `.claude/skills/sync-openrouter-models-v2`), `TS=$(date +"%Y%m%d-%H%M")`:
- `settings.openrouter-{free|paid}[-<tags>]-<TS>.json` (same tags both tiers)
- `logs/model-sync-log-<TS>.md`

## Steps
1. **TS and path:** get `TS`; resolve the real `claude-shared/configs/`.
2. **Connection:** `claude mcp list` / `.mcp.json` must show `openrouter` connected. If missing, ask permission, then `claude mcp add --scope project --transport http openrouter https://mcp.openrouter.ai/mcp` (user scope only if asked), then OAuth via `/mcp` -> openrouter -> Authenticate. On the approval screen: expire 7 days, **$5** cap (not $10), default workspace. Same re-auth if calls fail with auth errors (expired key). Not `openrouter.ai/mcp[/mcp]`. If declined or failed, stop; never invent data.
3. **Preferences (`AskUserQuestion`, loop):** build options from live data, not guesses; keep max 8 options per question (+ "Other"), recommended first. `AskUserQuestion` allows max 4 options per question, so for 5-8 options send one dialog with two multi-select questions (options 1-4, then 5-8; split evenly if fewer). Tell the user to tick any in either ("pick one" for single choice, other left empty); merge picks. 4 or fewer: one question.
   - A (multi-select): "To pick the right models for a task, please tell me more about the desired models that you want?" -> task and trade-off / modality / benchmark / provider. "Other" = skip (use default baseline).
   - B, per chosen category:
     - Task: defaults Requirement Engineering (elicitation, analysis, documentation, feasibility, prioritization, V&V, modeling, traceability, change mgmt), Software Architecture, Coding (full-stack/BE/FE), UI/UX Design, DevOps+IaC (Terraform, CloudFormation, Bicep, Pulumi, K8s, CI/CD; AWS/Azure/GCP), Code review/security, Agentic tool use; plus top code/agent items from `list-task-classifications` and `list-daily-model-rankings` (`category: programming`). Trade-off -> `list-models` sort: smartest `intelligence-high-to-low`, value `pricing-low-to-high` (+min intelligence), fastest `throughput-high-to-low`/`latency-low-to-high`, context `context-high-to-low`, popular `top-weekly`.
     - Modality: `list-models` `input_modalities` (image/file/audio/video) with live `total_count`. Slots need text-output tool-calling models; for output-only modalities (embeddings, rerank, speech, image/video gen, transcription) explain and re-ask.
     - Benchmark: from `list-benchmarks`: AA `task_type` (intelligence, engineering, cyber, strategy-and-ops; `coding`/`agentic` deprecated, skip), Design Arena (models: codecategories, uicomponent, website, gamedev, dataviz, svg; agents: fullstack, webapps, mobileapps), OpenRouter evals (e.g. gpqa_diamond).
     - Provider: `list-providers`, `model_authors`, plus `zdr`, region `eu`/`us`.
   - C: ask "Do you want to sync the models with more attributes?" Yes -> back to A (accumulate `PREFS`); No -> continue.
   - Tags: per answer one `[a-z0-9-]` token <=12 chars, max 3 in filename (rest only in log), e.g. `coding`, `arch`, `req-eng`, `uiux`, `devops`, `aai-idx`, `best-lp`, `smartest`, `value`, `fast`, `vision`, provider slug. Skipped = no tags.
4. **Fetch (read-only; never call spend-credit inference tools):** `get-credits`, `get-current-key`; `list-models` filtered/sorted by `PREFS`; `list-benchmarks`; `list-daily-model-rankings`; verify finalists with `get-model`/`list-model-endpoints`. Text-output, tool-calling models only. Free quota: 50 req/day; >= $10 lifetime credits -> 1,000/day. Empty `PREFS` baseline: models good at all of full-stack coding, UI/UX, requirements analysis, architecture, DevOps/IaC/multi-cloud; drop single-skill, tiny, image-only, non-tool-calling.
5. **Map slots (concrete IDs, no meta-router slugs; paid suffixes in parens):** `PREFS` drives matching slots by its criterion (e.g. UI/landing page -> Primary+Sonnet by Design Arena rank; smartest/engineering -> Opus); others use defaults:
   - `ANTHROPIC_MODEL`: top tool-calling coding/frontend (`:exacto`)
   - `ANTHROPIC_DEFAULT_OPUS_MODEL`: deepest reasoning, architecture, cloud/IaC (`:exacto`)
   - `ANTHROPIC_DEFAULT_SONNET_MODEL`: strongest framework-agnostic full-stack coding (`:exacto`)
   - `ANTHROPIC_DEFAULT_FABLE_MODEL`: context >= 200k, specs/audits
   - `ANTHROPIC_DEFAULT_HAIKU_MODEL`: lowest latency (`:nitro`)
   - `CLAUDE_CODE_SUBAGENT_MODEL`: cheap tool-calling (`:floor`)
6. **Write JSON:** keep `"ANTHROPIC_BASE_URL": "https://openrouter.ai/api"` (no `/v1`; bare host 404s), `"ANTHROPIC_API_KEY": ""`, `"apiKeyHelper": "zsh -c 'printf \"%s\" \"$OPENROUTER_API_KEY\"'"`, `"statusLine": {"type":"command","command":"node \"${CLAUDE_PROJECT_DIR}/.claude/scripts/statusline.mjs\"","padding":1}`, `CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY: "1"`, and `"modelSettings"`: every model ID used -> `{"autoCompactWindow": 400000}` (`AUTO_COMPACT_WINDOW` in `scripts/workspace-utils.mjs`). Base on the matching `*-default.json`.
7. **Prune:** delete only `settings.openrouter-*-<YYYYMMDD-HHMM>.json` beyond the 3 newest per tier (free/paid, any tags, by trailing TS). Never touch `*-default.json` or files not starting with `settings.openrouter-` (other providers, `settings.subscription.json`). Keep the 3 newest `model-sync-log-*.md`.
8. **Log** (`logs/model-sync-log-<TS>.md`, mkdir if needed): sections: answers (`PREFS` + tags) | account/key (credits, quota, cap, expiry, workspace) | free and paid tables (role, env var, model, $/M in/out, context, vision) | what changed vs defaults or previous profile | why chosen + considered-not-chosen | which model for which task (daily coding, full-stack, UI/UX, requirements/architecture, DevOps/IaC/cloud, audits, summaries/linting, subagents/tests) | notes (unverified items). Then `code -r "<abs log path>"` (skip if no `code`); tell user `Cmd+Shift+V` for preview.
9. **Summary:** credits, file paths (JSON + log), role table (model, vision, context, price). End with this checklist verbatim:
   1. Create a key at https://openrouter.ai/keys (shown once); `OPENROUTER_API_KEY` is not the 7-day MCP key.
   2. `[ -n "$OPENROUTER_API_KEY" ] && echo set || echo missing`; if missing: `echo 'export OPENROUTER_API_KEY="sk-or-v1-..."' >> ~/.zshrc && source ~/.zshrc` (never paste or commit it).
   3. Cmd+Shift+P -> Tasks: Run Task -> `Claude Code: Switch Profile (Select Repo & Config)`; pick the new `[OR-FREE]`/`[OR-PAID]` profile.
   4. Cmd+Shift+P -> `Developer: Reload Window` (fully quit/reopen VS Code via `code .` if the key was just added).
   5. `/status`: base URL `https://openrouter.ai/api`, expected model.

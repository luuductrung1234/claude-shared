---
name: sync-openrouter-models
description: (Do NOT use if the user says "V2"; use sync-openrouter-models-v2 instead.) Queries OpenRouter MCP for live models, pricing, rankings, and credits to generate timestamped free and paid JSON profiles in claude-shared/configs/ tuned for full-stack coding, UI/UX design, requirements analysis, and software architecture, and DevOps/IaC/multi-cloud.
allowed-tools: AskUserQuestion mcp__openrouter__* Bash(claude mcp list:*) Bash(claude mcp get:*) Bash(date:*) Bash(mkdir:*) Bash(code -r:*) Bash(ls:*) Bash(rm:*) Bash(readlink:*) Write Read
---

# Sync OpenRouter Models to Shared Workspace Configs

## Objective
Resolve the real path of this skill directory (following symlinks back to `claude-shared/skills/sync-openrouter-models/`), navigate two levels up to `claude-shared/configs/`, and generate two timestamped config files:
1. `claude-shared/configs/settings.openrouter-free[-<tags>]-<YYYYMMDD-HHMM>.json`
2. `claude-shared/configs/settings.openrouter-paid[-<tags>]-<YYYYMMDD-HHMM>.json`

`<tags>` are short tokens from the user's answers in step 2 (e.g. `coding-aai-idx`, `coding-best-lp`).

and one log file with the **same `<TS>`**: `claude-shared/configs/logs/model-sync-log-<YYYYMMDD-HHMM>.md`.

## Workflow
1. **Timestamp & Target Path:**
   - Run `date +"%Y%m%d-%H%M"` to get `<TS>`.
   - Resolve the symlink target of `.claude/skills/sync-openrouter-models` so files are written into the central `claude-shared/configs/` folder regardless of where the active repo sits on disk.
2. **Ask What the User Wants (Dialog Loop, `AskUserQuestion`):** Do this before fetching data, using the guide https://openrouter.ai/docs/guides/overview/mcp-server#pick-the-right-model-for-a-task (pick by task and trade-off, by modality, by benchmark and provider). The `openrouter` MCP connection is required to build good options, so if it is not connected yet, do the connection part of step 3 first, then return here. Keep a running list `PREFS` of answers, each with a short filename tag (see "Tags" below).
   - **Dialog A (category):** ask "To pick the right models for a task, please tell me more about the desired models that you want?" as a **multi-select** question with these options (the dialog allows 4 options plus automatic "Other"; use "Other" for "skip / use the default full-stack profile"):
     1. **Which task and trade-off?**
     2. **By which modality?**
     3. **By which benchmark?**
     4. **By which provider?**
   - **Dialog B (details):** for each category chosen in Dialog A, ask a follow-up question whose options come from live data, never blind guesses. If a list is longer than 8, keep the 8 most relevant and let the user type others via "Other". **`AskUserQuestion` allows at most 4 options per question**, so for 5-8 options send **one dialog with two multi-select questions**: question 1 = options 1-4, question 2 = options 5-8 (split evenly if fewer than 8; phrase the second as a continuation, e.g. "More options"). Tell the user to tick any in either question (for a single choice, "pick one"; leave the other empty), then merge the picks. With 4 or fewer options, use a single question. Always make the first option the recommended one. Use these sources:
     - **Task and trade-off:**
       - Tasks: start with the built-in defaults below, then add the top code/agent entries from `list-task-classifications` (e.g. Code Generation, Debugging, Code Review, Frontend & UI, DevOps & Config, Workflow Execution, Multi-step Planning) and the leading `programming` models from `list-daily-model-rankings` (`category: programming`). Defaults: **Requirement Engineering** (elicitation, analysis, documentation, feasibility studies, negotiation and prioritization, verification and validation, modeling, traceability, and change management across the product lifecycle), **Software Architecture**, **Coding (full-stack, BE, FE)**, **UI/UX Design**, **DevOps + IaC** (Terraform, CloudFormation, Bicep, Pulumi, Kubernetes, CI/CD) with AWS, Azure, and Google Cloud expertise, **Code review & security audit**, **Agentic / long-horizon tool use**.
       - Trade-offs (map to `list-models` sorts): **Smartest** (`intelligence-high-to-low`), **Best value** (`pricing-low-to-high` with a minimum intelligence score), **Fastest** (`throughput-high-to-low` or `latency-low-to-high`), **Largest context** (`context-high-to-low`), **Most used this week** (`top-weekly`).
     - **Modality:** use `list-models` with `input_modalities` (`image`, `file`, `audio`, `video`) and `output_modalities`, and show each option with its live `total_count`. **Claude Code slots need text-output chat models with tool calling**, so offer input modalities (vision/file/audio/video input) as real choices. If the user picks an output-only modality (embeddings, rerank, speech, image/video generation, transcription), explain it cannot fill a Claude Code model slot and ask again; you may still mention the best such model in the log.
     - **Benchmark:** call `list-benchmarks` and offer what exists now: Artificial Analysis indexes by `task_type` (e.g. `intelligence`, `engineering`, `cyber`, `strategy-and-ops`; the `coding` and `agentic` indexes are deprecated, so do not offer them), Design Arena categories (e.g. models: `codecategories`, `uicomponent`, `website`, `gamedev`, `dataviz`, `svg`; agents: `fullstack`, `webapps`, `mobileapps`), and OpenRouter's own evals (e.g. `gpqa_diamond`). Show the current leader of each when cheap to fetch.
     - **Provider:** call `list-providers` (and the `author` values in `list-models`, e.g. `model_authors`) and offer the most relevant providers/authors, plus routing preferences such as zero data retention (`zdr`) or region (`eu`/`us`).
   - **Dialog C (loop):** ask "Do you want to sync the models with more attributes?" (Yes / No). On **Yes**, go back to Dialog A and repeat A-B, adding to `PREFS`. On **No**, continue. Never loop without asking.
   - **Tags (for filenames):** one short, lowercase, `[a-z0-9-]` tag per answer, at most ~12 characters each, at most 3 tags in total (keep the most specific; drop the rest from the filename but keep them in the log). Examples: Coding -> `coding`; Software Architecture -> `arch`; Requirement Engineering -> `req-eng`; UI/UX Design -> `uiux`; DevOps + IaC -> `devops`; Artificial Analysis intelligence index -> `aai-idx`; Design Arena landing page/website -> `best-lp`; Smartest -> `smartest`; Best value -> `value`; Fastest -> `fast`; vision input -> `vision`; provider/author -> its slug (e.g. `anthropic`). If the user skipped everything, use no tags (the filename stays `settings.openrouter-<tier>-<TS>.json`).
3. **Ensure the `openrouter` MCP Connection, then Fetch Live Data:**
   - **Check the connection:** run `claude mcp list` (and/or check the project `.mcp.json`) for a server named `openrouter`. If it exists and is connected, skip to "Fetch".
   - **If missing, ask the user for permission before adding it.** Name the exact command and scope in the question. Prefer **project scope** (writes `.mcp.json` in the active repo) over user/global scope; only use `--scope user` if the user explicitly asks. Per https://openrouter.ai/docs/guides/overview/mcp-server:
     - `claude mcp add --scope project --transport http openrouter https://mcp.openrouter.ai/mcp`
     - Then authenticate (OAuth, no API key env var): `claude mcp login openrouter`, or `/mcp` -> `openrouter` -> Authenticate. Approval issues a dedicated key. On the approval screen, set it to **expire in 7 days** with a **$5 default spend cap** (lower the $10 default to $5), in the **default OpenRouter workspace**.
     - **Expired key:** if the server is connected but tool calls fail with auth errors (key expired), re-authenticate (`claude mcp login openrouter` or `/mcp` -> `openrouter` -> Authenticate) and issue a new key with the same settings: 7-day expiry, $5 default spend cap, default OpenRouter workspace.
     - Do not use the old URLs `https://openrouter.ai/mcp` or `https://openrouter.ai/mcp/mcp`.
     - If the user declines or auth cannot complete, stop and report; do not invent model data.
   - **Fetch using `PREFS` from step 2** (read-only tools such as `list-models`, `get-model`, `list-daily-model-rankings`, `list-benchmarks`, `get-credits`, `search-docs`; never call inference tools that spend credits):
     - Account **credit balance** and free-tier daily quota (`>= $10` lifetime credits unlocks 1,000 req/day).
     - Apply `PREFS` as filters and sorts on `list-models` (task/trade-off -> sort, category, price/context bounds; modality -> `input_modalities`; benchmark -> `list-benchmarks` ranking or `sort`; provider -> `providers`/`model_authors`/`zdr`/`region`), and use `get-model`/`list-model-endpoints` to verify the final candidates. Always keep text-output, tool-calling models only.
     - **When `PREFS` is empty (user skipped), use the default baseline:** current **models, context lengths, tool-calling support, and vision support**, restricted to models capable of all of: **full-stack coding**, **UI/UX design**, **requirements/business analysis**, **software architecture**, and **DevOps + IaC (Terraform, CloudFormation, Bicep, Pulumi, Kubernetes, CI/CD) with AWS, Azure, and Google Cloud expertise**. Drop models that are only good at one of these (e.g. image-only, tiny, or non-tool-calling models).
     - Latest **OpenRouter Programming/Coding rankings** and benchmarks, plus routing suffix docs (`:exacto`, `:nitro`, `:floor`).
4. **Map Concrete Model IDs (No Meta-Router Slugs):**
   - Slot roles below are the defaults. When `PREFS` names a task, benchmark, or trade-off, rank candidates for the slots it applies to by that criterion (e.g. a UI/UX or landing-page preference drives the Primary and Sonnet slots by Design Arena rank; a smartest/engineering preference drives Opus), and keep the other slots on their default role. State in the log which slots were driven by which answer.
   - **`ANTHROPIC_MODEL` (Primary Coding & UI Loop):** Top tool-calling coding/frontend model (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_OPUS_MODEL` (Dev Analysis, Architecture & Cloud/IaC):** Deepest reasoning model, also strong at DevOps, IaC, and AWS/Azure/GCP design (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_SONNET_MODEL` (Full-Stack Coding):** Strongest full-stack coding model, framework-agnostic: pick by overall coding rankings/benchmarks across frontend and backend work, not by any single framework (`:exacto` in paid).
   - **`ANTHROPIC_DEFAULT_FABLE_MODEL` (Specs & Large Codebase Audits):** High-context model (`>= 200k` tokens).
   - **`ANTHROPIC_DEFAULT_HAIKU_MODEL` (Fast Summaries & Linting):** Lowest-latency model (`:nitro` in paid).
   - **`CLAUDE_CODE_SUBAGENT_MODEL` (Parallel Subagents & Tests):** Cost-efficient tool-calling model (`:floor` in paid).
5. **Write & Prune:**
   - Write both JSON files into `claude-shared/configs/` named `settings.openrouter-<free|paid>[-<tag>...]-<TS>.json` (tags from step 2, e.g. `settings.openrouter-free-coding-aai-idx-20261225-1030.json` or `settings.openrouter-paid-coding-best-lp-20261225-1030.json`; both tiers get the same tags), preserving `"ANTHROPIC_BASE_URL": "https://openrouter.ai/api"` (no `/v1`; the bare `https://openrouter.ai` returns 404 and Claude Code reports a model-not-found error), `"apiKeyHelper": "zsh -c 'printf \"%s\" \"$OPENROUTER_API_KEY\"'"` (a fresh zsh reads `~/.zshenv`, so the key resolves even if VS Code was launched before it was exported), and `"statusLine": { "type": "command", "command": "node \"${CLAUDE_PROJECT_DIR}/.claude/scripts/statusline.mjs\"", "padding": 1 }`. Also include a top-level `"modelSettings"` object where every model ID used in the profile (`ANTHROPIC_MODEL`, each `ANTHROPIC_DEFAULT_*_MODEL`, `CLAUDE_CODE_SUBAGENT_MODEL`) has `{ "autoCompactWindow": 400000 }` (the value of `AUTO_COMPACT_WINDOW` in `scripts/workspace-utils.mjs`); the switch script also enforces this when copying a profile.
   - **Prune scope:** only files in `claude-shared/configs/` whose names start with `settings.openrouter-` and end with a `-<YYYYMMDD-HHMM>.json` timestamp are candidates for deletion. Never touch `*-default.json` files, nor any file whose name does not start with `settings.openrouter-` (e.g. `settings.subscription.json` or other AI providers' profiles).
   - Keep the `*-default.json` files and the **3 newest** timestamped files per tier (`free` and `paid`, regardless of tags; compare by the trailing `<TS>`); delete older timestamped files.
6. **Write the Sync Log:**
   - Create `claude-shared/configs/logs/` if missing and write `model-sync-log-<TS>.md` using the exact same `<TS>` as the two JSON files.
   - Sections, in order:
     0. **Your answers (`PREFS`):** each question asked, the option chosen, and the filename tags used.
     1. **Account and key status:** credits, free-model quota, key spend cap, key expiry, workspace.
     2. **Free profile table** and **Paid profile table:** role, env var, model ID, price in/out ($/M tokens; free is $0), context window, vision support.
     3. **What changed:** before/after table per slot against the `*-default.json` profiles (or the previous timestamped profile); state that other slots are unchanged.
     4. **Why these models:** evidence per model (rankings, benchmark scores, price, context), plus "considered but not chosen" with the reason.
     5. **Which model for which task:** table mapping tasks (daily coding loop, full-stack features, UI/UX, requirements and architecture, DevOps/IaC/cloud, large audits, quick summaries/linting, subagents/tests) to the slot and the free and paid model.
     6. **Notes:** quota limits, key expiry, and anything not verified.
   - Keep the 3 newest logs; delete older `model-sync-log-*.md` files.
   - **Open the log immediately** in the current VS Code window: run `code -r "<absolute path to model-sync-log-<TS>.md>"` (`-r` reuses the current window). The `code` CLI has no flag for Markdown preview, so tell the user to press `Cmd+Shift+V` (or `Cmd+K V` for side-by-side) to switch the opened file to preview. If `code` is not on `PATH`, skip this and only print the log path.
7. **Summary Output:**
   - Display current credit balance, generated file paths (JSON profiles and log), and a role-by-role comparison table (model ID, vision support, context window, and token prices).
   - **End with this reminder checklist for the user** (do not skip; print it verbatim as the last thing in the output):
     1. **Check the API key exists:** the profiles use `OPENROUTER_API_KEY`, which is *not* the short-lived MCP key. Confirm you have created a key at https://openrouter.ai/keys. The secret is shown only once at creation, so copy it then.
     2. **Check the env var:** run `[ -n "$OPENROUTER_API_KEY" ] && echo set || echo missing`. If missing, run `echo 'export OPENROUTER_API_KEY="sk-or-v1-..."' >> ~/.zshrc && source ~/.zshrc` (use your real key; never paste it into chat or commit it).
     3. **Run the switch profile task:** `Cmd+Shift+P` -> `Tasks: Run Task` -> `Claude Code: Switch Profile (Select Repo & Config)`, then pick the repo and the new `[OR-FREE]` or `[OR-PAID]` profile.
     4. **Reload the VS Code window** so Claude Code picks up the new settings and env: `Cmd+Shift+P` -> `Developer: Reload Window`. If the key was just added to `~/.zshrc`, fully quit and reopen VS Code from a new terminal (`code .`) so it inherits the variable.
     5. **Verify:** run `/status` in Claude Code and confirm the base URL is `https://openrouter.ai/api` and the model is the expected one.

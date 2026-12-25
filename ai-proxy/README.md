# Gemini proxy for Claude Code (LiteLLM)

Runs [LiteLLM](https://docs.litellm.ai/docs/tutorials/claude_non_anthropic_models) locally so Claude Code can use Google Gemini models.

```
Claude Code  ->  http://127.0.0.1:4000 (LiteLLM)  ->  Gemini API
```

Anthropic [does not support](https://code.claude.com/docs/en/llm-gateway) running Claude Code on non-Claude models, so some features may not work.

| File | Purpose |
|---|---|
| `docker-compose.yml` | Runs LiteLLM, reachable from this machine only |
| `litellm_config.yaml` | Model list, retries and fallbacks |
| `.gemini.env` | Secrets (gitignored, you create it) |

## 1. Prerequisites

- Docker Desktop, running
- Claude Code
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

## 2. Create `.gemini.env`

In this directory:

```bash
cat > .gemini.env <<EOF
GEMINI_API_KEY=paste-your-gemini-key-here
LITELLM_MASTER_KEY=sk-local-$(openssl rand -hex 16)
EOF
chmod 600 .gemini.env
```

Then edit the file and paste in your Gemini key. `LITELLM_MASTER_KEY` is the password Claude Code uses to reach the proxy.

`.gemini.env` is loaded through `env_file` in `docker-compose.yml`, so the container gets the same variables it would get from a file named `.env`. The one difference: Docker Compose reads only `.env` automatically for `${VAR}` substitution inside `docker-compose.yml`. The current file uses none. If you add some, run `docker compose --env-file .gemini.env up -d`.

## 3. Start the proxy

```bash
docker compose up -d
docker compose ps        # wait for "healthy"
```

Test it:

```bash
set -a; . ./.gemini.env; set +a
curl -s http://127.0.0.1:4000/v1/messages \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -H "content-type: application/json" \
  -d '{"model":"gemini-3.8-flash","max_tokens":256,"messages":[{"role":"user","content":"Say OK"}]}'
```

## 4. Create the Claude Code config

Save this as `../configs/settings.gemini-proxy.json`. The `configs/` folder is gitignored.

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:4000",
    "ANTHROPIC_AUTH_TOKEN": "paste-your-LITELLM_MASTER_KEY-here",
    "ANTHROPIC_API_KEY": "",
    "ANTHROPIC_MODEL": "gemini-4-hydrogen",
    "ANTHROPIC_DEFAULT_FABLE_MODEL": "gemini-4-hydrogen",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "gemini-4-hydrogen",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "gemini-3.8-flash",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "gemini-3.5-flash-lite",
    "CLAUDE_CODE_SUBAGENT_MODEL": "gemini-3.8-flash"
  }
}
```

- `ANTHROPIC_AUTH_TOKEN` must equal `LITELLM_MASTER_KEY`, otherwise the proxy returns 401.
- Keep `ANTHROPIC_API_KEY` empty.
- Every model name must match a `model_name` in `litellm_config.yaml`.

## 5. Use it

**With this workspace:** run the VS Code task **Claude Code: Switch Profile (Select Repo & Config)** and pick `settings.gemini-proxy.json`. It writes the profile to the repo's `.claude/settings.local.json`. Restart Claude Code afterwards. To go back, run the task again and pick another profile.

**From a terminal, for one session:**

```bash
claude --settings /path/to/claude-shared/configs/settings.gemini-proxy.json
```

Run `/status` inside Claude Code to confirm the base URL and model.

## Auto mode

Auto mode has a model check tool calls before they run. By default it used the Sonnet slot (`gemini-3.8-flash`) in testing, which the free tier limits to 20 requests a day. Each check is a separate, large request. To choose the checking model, add this to `env` in the config (a weaker model may judge risky commands less well):

```json
"CLAUDE_CODE_AUTO_MODE_MODEL": "gemini-3.5-flash-lite"
```

To turn auto mode off instead, add this at the top level of the config, next to `env`:

```json
"permissions": { "disableAutoMode": "disable" }
```

## Add or change models

List the models your key can use:

```bash
set -a; . ./.gemini.env; set +a
curl -s -H "x-goog-api-key: $GEMINI_API_KEY" \
  "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200" | grep '"name"'
```

Add an entry to `litellm_config.yaml`:

```yaml
  - model_name: gemini-2.5-pro          # name used in the Claude Code config
    litellm_params:
      model: gemini/gemini-2.5-pro      # gemini/<Google model id>
      api_key: os.environ/GEMINI_API_KEY
```

Then run `docker compose restart`.

## Everyday commands

| Task | Command |
|---|---|
| Logs | `docker compose logs -f` |
| Apply a `litellm_config.yaml` change | `docker compose restart` |
| Apply a `.gemini.env` change | `docker compose up -d --force-recreate` |
| Update LiteLLM | `docker compose pull && docker compose up -d` |
| Stop | `docker compose down` |

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| 401 from the proxy | The token does not match `LITELLM_MASTER_KEY`. |
| 503 "high demand" | Google is overloaded. Retry. The router also falls back as set in `router_settings.fallbacks`. |
| 429 `TotalCachedContentStorageTokens... limit=0` | Free-tier keys cannot create explicit context caches. Keep `disable_anthropic_gemini_context_caching_transform: true` in `litellm_config.yaml`. |
| Other 429 | Your Gemini quota or rate limit is used up. |
| Connection refused | The proxy is not running. Check `docker compose ps`. |
| `unrecognized_model` in output | Claude Code does not know Gemini names. This did not stop requests in testing. |

Cost figures shown by Claude Code are not Google's prices. Check usage in Google AI Studio.

# Client integrations and compatibility APIs

Official sources: [Integrations overview](https://concentrate.ai/docs/integrations/overview), [Claude Code](https://concentrate.ai/docs/integrations/claude-code), [Claude Desktop](https://concentrate.ai/docs/integrations/claude-desktop), [Codex](https://concentrate.ai/docs/integrations/codex), [Cursor](https://concentrate.ai/docs/integrations/cursor), [Chat Completions](https://concentrate.ai/docs/api-reference/endpoint/chat-completions), and [Messages](https://concentrate.ai/docs/api-reference/endpoint/create-message).

## Base URLs

| Client family | Base URL | Why |
|---|---|---|
| OpenAI-compatible clients and SDKs | `https://api.concentrate.ai/v1` | Client appends endpoint paths such as `/chat/completions` |
| Anthropic-native clients | `https://api.concentrate.ai` | These clients append `/v1`; including it produces `/v1/v1/...` |

Concentrate accepts `Authorization: Bearer ...` and `x-api-key: ...`; bearer auth takes precedence if both are sent.

## Concentrate CLI

The [Concentrate CLI](https://concentrate.ai/docs/integrations/cli) (`cn`, beta) supports macOS/Linux with Node.js 22.13 or newer:

```bash
curl -fsSL https://raw.githubusercontent.com/concentrateai-hq/cli/main/install.sh | bash
cn login
cn doctor
```

`cn setup` lets the user paste a key when needed; never ask them to paste it into a chat or source file. Launch supported installed tools with `cn claude`, `cn codex`, `cn opencode`, `cn pi`, or `cn copilot`. `cn models <tool>` lists eligible models, `cn model <tool>` selects a default, and `cn doctor <tool>` makes a live test request.

Launching a tool through `cn` preserves its normal subscription login and default configuration. `cn configure <tool>` deliberately saves Concentrate in the tool's own settings; restart the tool afterward and use `cn reset <tool>` to switch back. Configured model lists can be refreshed with `cn refresh`.

Follow each tool's current guide: [OpenCode](https://concentrate.ai/docs/integrations/opencode), [pi](https://concentrate.ai/docs/integrations/pi), [Copilot CLI](https://concentrate.ai/docs/integrations/copilot-cli), and [Zed](https://concentrate.ai/docs/integrations/zed). Cursor setup is work in progress and excludes Claude models. Do not extrapolate one client's support to another.

## Claude Code

For manual setup, use shell-profile variables:

```bash
export CONCENTRATE_API_KEY="your_api_key_here"
export ANTHROPIC_BASE_URL="https://api.concentrate.ai"
export ANTHROPIC_AUTH_TOKEN="$CONCENTRATE_API_KEY"
export ANTHROPIC_API_KEY=""
```

Claude Code does not read a project `.env` for this setup. A user previously logged into Anthropic may need `/logout`. After reloading the shell, verify with `/status`; it should show the Concentrate endpoint. Use `/model <model>` to switch, but query the live catalog's Claude Code compatibility data instead of assuming every model works equally well.

## Claude Desktop

Use the Cowork third-party platform gateway with base URL `https://api.concentrate.ai`, bearer auth, and exact `provider/model` slugs. The official guide contains a narrow allowlist for its 1M-context UI toggle; do not enable that toggle for other models without updated documentation.

## Cursor and generic OpenAI clients

Chat Completions compatibility is beta. Configure the OpenAI-compatible base URL and Concentrate key, then use a live model slug. Prefer the native Responses API for production application code.

## Codex

Use `cn codex`, selecting from `cn models codex`. The current guide limits this to GPT-5.6 and newer; eligibility comes from the live catalog's `integrations.codex.supported` flag. `cn model codex` selects a default, and `cn doctor codex` verifies its route.

For manual setup, export `CONCENTRATE_API_KEY` and edit `~/.codex/config.toml`:

```toml
model_provider = "concentrate"
model = "openai/gpt-6.1-terra"

[model_providers.concentrate]
name = "concentrate"
base_url = "https://api.concentrate.ai/v1"
env_key = "CONCENTRATE_API_KEY"
```

The model above is a configuration example; select an eligible live model. To make plain `codex` use Concentrate, use `cn configure codex`; `cn reset codex` restores the prior setup. Read the Codex guide before migrating or resuming subscription conversations because encrypted reasoning and compacted history need special handling.

## Compatibility boundary

`POST /v1/chat/completions` and `POST /v1/messages` are beta compatibility endpoints. Keep their schemas native to the client; do not paste Responses tool objects into Chat Completions or Messages payloads without converting the shape.

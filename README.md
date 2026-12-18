# Concentrate AI Skills

A collection of [Agent Skills](https://agentskills.io) for building with [Concentrate AI](https://concentrate.ai) — a unified API for [200+ AI models](https://concentrate.ai/models), automatic cost/latency routing, and Zero Data Retention (ZDR) privacy.

These skills work with any agent that supports the Agent Skills standard, including Claude Code, Codex, Cursor, OpenCode, Pi, and Gemini CLI.

## Install

### Any agent (recommended)

The open [`skills`](https://github.com/vercel-labs/skills) installer works with Claude Code, Codex, Cursor, OpenCode, Pi, Gemini CLI, GitHub Copilot and many other agents. It asks which skills and agents to install to:

```bash
npx skills add concentrateai-hq/skills-library
```

Install one skill for every project (`-g`), without prompts:

```bash
npx skills add concentrateai-hq/skills-library --skill concentrate-models -g -y
```

Add `-a <agent>` (for example `-a pi` or `-a claude-code`) to pick agents, and run `npx skills update` to get new versions. Requires Node.js 22.20 or later.

### Pi

```bash
pi install git:github.com/concentrateai-hq/skills-library
```

Run `pi update --extensions` to get new versions. Pi also loads skills from `~/.agents/skills/`, so the `npx skills` install above works too. To force the skill for one request, type `/skill:concentrate-models` followed by your question.

### Claude Code

```text
/plugin marketplace add concentrateai-hq/skills-library
/plugin install concentrate@concentrate
```

### GitHub CLI (`gh skill`)

```bash
gh skill install concentrateai-hq/skills-library
```

To install a specific skill:

```bash
gh skill install concentrateai-hq/skills-library concentrate-models
```

### Cursor

Add via **Settings → Rules → Add Rule → Remote Rule (GitHub)** with `concentrateai-hq/skills-library`.

### OpenCode

```bash
mkdir -p ~/.config/opencode/skills
git clone https://github.com/concentrateai-hq/skills-library.git /tmp/concentrate-skills
cp -r /tmp/concentrate-skills/skills/* ~/.config/opencode/skills/
rm -rf /tmp/concentrate-skills
```

### Manual

Copy the complete skill directory, including its references and scripts. To add only the models skill to any agent that reads `~/.agents/skills/` (for example Pi and Codex), clone into a fresh directory:

```bash
git clone --depth 1 https://github.com/concentrateai-hq/skills-library.git concentrate-skills
mkdir -p ~/.agents/skills
cp -R concentrate-skills/skills/concentrate-models ~/.agents/skills/
```

Manual copies do not auto-update. Copy the full directory again for updates, or use the `skills` installer above.

## Skills

Skills are contextual and auto-loaded based on your conversation. When a request matches a skill's triggers, your AI coding agent loads and applies the relevant skill to provide accurate, up-to-date guidance.

| Skill | Description |
|---|---|
| [`concentrate-responses`](skills/concentrate-responses/SKILL.md) | Standard Responses API (`/v1/responses`), stateful turns, function tools, structured JSON output, web search, SSE streaming, and caching |
| [`concentrate-models`](skills/concentrate-models/SKILL.md) | Live model catalog and pricing (latest models per maker, per-provider prices, context limits, ZDR/BAA), provider prefixes, and cost/latency routing |
| [`concentrate-multimodal`](skills/concentrate-multimodal/SKILL.md) | Vision input processing, base64 and URL image inputs, format support, and resolution detail controls |
| [`concentrate-data-controls`](skills/concentrate-data-controls/SKILL.md) | Zero Data Retention (ZDR), request logging, PII redaction guardrails (`redact-v1`), and Bring Your Own Key (BYOK) |
| [`concentrate-integrations`](skills/concentrate-integrations/SKILL.md) | Client setups (Claude Code, Cursor, OpenAI/Anthropic SDKs) and migrations from other gateways (OpenRouter, LiteLLM, Vercel, etc.) |
| [`concentrate-alerts`](skills/concentrate-alerts/SKILL.md) | Account alerts for spend anomalies, error spikes, key limits, dormant keys, and recurring usage reports |

## Environment

All authenticated inference requests require an API key from the [Concentrate dashboard](https://concentrate.ai):

```bash
export CONCENTRATE_API_KEY="your_api_key_here"
```

## Resources

- [Concentrate Website](https://concentrate.ai)
- [Concentrate Documentation](https://concentrate.ai/docs)
- [API Reference](https://concentrate.ai/docs/api-reference/introduction)
- [Models Catalog](https://concentrate.ai/models)

## License

MIT. See [LICENSE](LICENSE).

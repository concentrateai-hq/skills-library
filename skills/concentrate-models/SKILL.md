---
name: concentrate-models
description: Look up Concentrate AI models and prices from the live API with curl. Use when the user asks which models Concentrate offers, the latest or newest models from a maker (OpenAI, Google Gemini, Anthropic Claude, xAI, Meta, Mistral, DeepSeek, Qwen, etc.), what a model costs, which model is cheapest, a model's context window or max output, which providers serve a model, ZDR or BAA availability, provider/model routing and fallbacks, or which model to pick for a task and what it would cost.
---

# Concentrate models and pricing

Answer model and pricing questions from the live Concentrate API, never from memory or a static list. Models, providers and prices change often. Only `curl`, `grep`, `sed` and `sort` are needed. If `jq` or a scripting language is available you may use it instead, but nothing below depends on it.

## Setup

- Base URL: `https://api.concentrate.ai`. The catalog endpoints below are public and need no API key.
- Responses are large (the full catalog is about 1.5 MB, one maker is 100-300 KB, one model is about 5-10 KB). Save to a file with `-o` and filter it. Do not dump a whole catalog into the conversation.
- Do not add query strings. Unsupported parameters such as `?limit=` make the list endpoints return an empty list. Use the per-maker or per-model endpoints instead.
- No trailing slash on single-model URLs: `/v1/models/gpt-6.2-sol` works, `/v1/models/gpt-6.2-sol/` returns 404.

## Endpoints

| Question | Request |
|---|---|
| Every model | `GET /v1/models` |
| Models by a maker | `GET /v1/models/authors/{author}` |
| One model, all providers and prices | `GET /v1/models/{model}` |
| One model on one provider | `GET /v1/models/{model}/providers/{provider}` |
| List providers (hosts) | `GET /v1/models/providers` |
| Models a provider hosts | `GET /v1/models/providers/{provider}/models` |

**Author** is who made the model; **provider** is who hosts it. Gemini models have author `google` and are hosted by providers `ai-studio` and `vertex`. Author slugs are lowercase: `openai`, `google`, `anthropic`, `xai`, `meta`, `mistral`, `deepseek`, `alibaba` (Qwen), `moonshot`, `zai`, `minimax`, `nvidia`, `amazon`, `cohere`, and others. An unknown author returns HTTP 400 `Invalid option`. To see every author slug:

```sh
curl -s https://api.concentrate.ai/v1/models -o all.json
grep -oE '"author":\{"slug":"[^"]*"' all.json | sort | uniq -c
```

A model slug or any of its `aliases` (for example `claude-fable-latest`) works as `{model}`.

## Fields

Model level:
- `slug`: the ID to send as `model` in API requests. `name`: display name. `description`.
- `release_date`: Unix time in **milliseconds**. Use this for "latest". (`/v1/models` also has `created_at` as an ISO date.)
- `author.slug`, `author.display_name`: the maker.
- `providers`: object keyed by provider slug.

Per provider (`providers.<slug>`):
- `pricing`: array of price tiers (see below).
- `context_window`, `max_output_tokens`: in tokens.
- `deprecated_at` (optional): Unix ms when this provider stops serving the model. Avoid models with a date set.
- `supports.endpoint.chat`: `false` means the model is not a chat model (it serves the decisions endpoint only). Skip these for chat or coding tasks.
- `supports.input.image`, `supports.input.file.pdf`, `supports.tools.function_calling`, `supports.text.format.json_schema`, `supports.reasoning.effort`: capabilities. Check them per provider; do not infer them from the model name.
- `zdr`: an object (with a `policy_url`) when this provider offers zero data retention for the model, `false` otherwise. `baa`: `true` when a HIPAA BAA covers it.

Prices:
- Each price is `{"price":{"USD":X},"units":N}` and means **X US dollars per N tokens**. Token prices currently all use `units: 1000000`, so the number is **USD per 1M tokens**. Always divide by `units`, do not assume it.
- `tokens.input`, `tokens.output`, `tokens.cache.read` (cached input), `tokens.cache.write.<kind>` (writing to the cache; kinds include `cache_write_tokens`, `ephemeral_5m_input_tokens`, `ephemeral_1h_input_tokens`). A few models also have `tokens.reasoning`.
- `tool_calls.web_search` is priced per call (`units: 1000` means per 1,000 searches).
- **Tiers**: entries with a `condition` apply only in that case, for example `input_gte: 272000` (prompts of at least 272k input tokens), `service_tier: "priority"`/`"flex"`, `region: "us"`, or `schedule` (peak hours). The entry **without** `condition` is the standard price, and it is always the last entry. Quote the standard price unless the user asks about a tier.
- **Scheduled changes** (always check and report): a condition with only `date_gte` (Unix ms) and a `description` such as "Post-promotional list rate effective 2026-12-01" is a price that replaces the standard price from that date. If the date is in the future, tell the user the current price and the new price with its date.
- The same model can have different prices on different providers. Compare them when the user wants the cheapest option.

## Recipes

Set the filter once per shell. It prints, in order: each model slug, then for each provider its scheduled price changes (if any), its standard input/output/cache-read price, context window, max output, chat support and any deprecation date.

```sh
P='"slug":"[^"]*","aliases"|"provider_slug":"[^"]*"|"deprecated_at":[0-9]+|"description":"[^"]*","date_gte":[0-9]+\},"tokens":\{"input":\{"price":\{"USD":[0-9.e-]+\},"units":[0-9]+\},"output":\{"price":\{"USD":[0-9.e-]+\}|\{"tokens":\{"input":\{"price":\{"USD":[0-9.e-]+\},"units":[0-9]+\},"output":\{"price":\{"USD":[0-9.e-]+\},"units":[0-9]+\}(,"reasoning":\{"price":\{"USD":[0-9.e-]+\},"units":[0-9]+\})?(,"cache":\{"read":\{"price":\{"USD":[0-9.e-]+\},"units":[0-9]+\})?|"context_window":[0-9]+|"max_output_tokens":[0-9]+|"chat":(true|false)'
```

Lines starting with `{"tokens"` are the standard price. Lines starting with `"description"` are scheduled changes.

**Latest models from a maker** (newest first; first column is `release_date` in ms):

```sh
curl -s https://api.concentrate.ai/v1/models/authors/openai -o openai.json
grep -oE '"slug":"[^"]*","aliases":\[[^]]*\],"name":"[^"]*","description":"([^"\\]|\\.)*","release_date":[0-9]+' openai.json \
  | sed -E 's/^"slug":"([^"]*)",.*"name":"([^"]*)",.*"release_date":([0-9]+)$/\3  \1  (\2)/' \
  | sort -rn | head -10
```

Convert a date: drop the last three digits, then `date -u -r 1794873600 +%F` (macOS) or `date -u -d @1794873600 +%F` (Linux).

**Prices for one model:**

```sh
curl -s https://api.concentrate.ai/v1/models/gpt-6.2-sol | grep -oE "$P"
```

**Prices for every model of a maker** (reuse the saved file): `grep -oE "$P" openai.json`

**All models**: download `/v1/models` to `all.json` and run the same `grep -oE "$P" all.json`. It is long; narrow with `| grep -A8 '"slug":"gemini'` or use the per-maker endpoint.

**Providers**: `curl -s https://api.concentrate.ai/v1/models/providers` is small (about 5 KB) and can be read directly. It lists each provider's `slug`, `display_name` and `aliases` (for example `gemini` = `ai-studio`, `google` = `vertex`).

The grep shows only the standard tier, scheduled changes and cache-read price. For cache-write prices, other tiers or capabilities, read the single-model JSON directly (it is small) or `GET /v1/models/{model}/providers/{provider}`.

**Optional helper script.** If Python 3 is available, the bundled `scripts/concentrate_models.py` (no dependencies, relative to this skill's directory) does the same lookups and prints standard prices per 1M tokens:

```sh
python3 scripts/concentrate_models.py list --author openai --chat --sort release --limit 10
python3 scripts/concentrate_models.py list --capability input.image --sort price
python3 scripts/concentrate_models.py show gemini-4-carbon        # every provider, scheduled price changes, ZDR/BAA
python3 scripts/concentrate_models.py compare gpt-6.2-sol gemini-4-neon
python3 scripts/concentrate_models.py providers
```

## Estimating cost for a task

```
cost_usd = (input_tokens        * input.USD
          + output_tokens       * output.USD
          + cached_input_tokens * cache.read.USD) / units      # units = 1000000
```

- Count `cached_input_tokens` only if the prompt is reused and caching applies; subtract them from `input_tokens`.
- Reasoning ("thinking") tokens are billed as output unless the tier has its own `reasoning` price. Add a margin for them on reasoning models.
- If a prompt is above an `input_gte` threshold, use that tier's prices instead.
- Rough token sizes: 1 token is about 4 characters or 0.75 English words.

Example: 200,000 input + 20,000 output tokens on a model at $2 in / $10 out per 1M = (200000*2 + 20000*10) / 1000000 = **$0.60**.

## Worked example

"Show me the latest OpenAI and Gemini models with their pricing."

1. Fetch `/v1/models/authors/openai` and `/v1/models/authors/google`, list newest first (recipe above).
2. Run `grep -oE "$P"` on each saved file (or on `/v1/models/{slug}` for the top few).
3. Drop rows with `"chat":false` unless the user asked about them, and flag any `deprecated_at`.
4. For every model you list, check its `pricing` for a future `date_gte` condition and state the new price and date. Do this even if you parse the JSON with your own code.
5. Answer with a table and say when the data was fetched. Example output from 30 Nov 2026 (always re-query; prices change):

| Model (slug) | Maker | Released | Input $/1M | Output $/1M | Cached input $/1M | Context | Max output | Providers |
|---|---|---|---|---|---|---|---|---|
| gemini-4-neon | Google | 2026-11-18 | 3.00 | 15.00 | 0.15 | 1,048,576 | 65,536 | ai-studio, vertex |
| gpt-6.2-sol | OpenAI | 2026-11-17 | 2.00 | 10.00 | 0.10 | 1,050,000 | 128,000 | openai, azure |
| gpt-6.2-astra | OpenAI | 2026-11-17 | 8.00 | 40.00 | 0.40 | 1,050,000 | 128,000 | openai, azure |
| gemini-4-hydrogen | Google | 2026-11-12 | 1.50 | 7.50 | 0.075 | 1,048,576 | 65,536 | ai-studio, vertex |
| gemini-4-carbon | Google | 2026-11-10 | 2.00 | 10.00 | 0.10 | 1,048,576 | 65,536 | ai-studio, vertex |
| gpt-6.1-terra | OpenAI | 2026-10-26 | 1.00 | 5.00 | 0.05 | 1,050,000 | 128,000 | openai, azure, bedrock |

Notes for that answer: `gemini-4-carbon` had a scheduled change to $4 / $20 / $0.20 from 2026-12-01, and `gpt-6.2-sol` has higher prices for prompts of 272k+ tokens and for priority tiers.

## Choosing and routing a model

1. Turn the user's needs into constraints: input type, tools, structured output, reasoning, context, output limit, data policy, provider, price or latency.
2. Find candidates with the endpoints above, then check each candidate's provider entries.
3. If ZDR is required, accept only provider entries whose `zdr` is an object. A model name alone is not proof of ZDR. With a ZDR key, non-ZDR providers are never used.
4. Pick the identifier:
   - Bare slug (`gpt-6.2-sol`): Concentrate chooses the provider.
   - Provider prefix (`azure/gpt-6.2-sol`): starts on that provider, but may still fall back to another provider for the same model.
   - `auto`: Concentrate picks from a curated pool. Model-based optimization is currently simplified.
5. Configure `routing.provider.sort` and provider/model fallbacks explicitly when resilience or cost matters. `routing.provider.fallbacks` is a whitelist of eligible providers.

Read [references/catalog-routing.md](references/catalog-routing.md) for routing request examples, sort options and feature-degradation behavior.

## Boundaries

- Present the live data and the tradeoff, not a universal ranking.
- Do not copy model tables into generated code when a live query will work.
- Do not infer image, PDF, tool, structured-output, reasoning, caching, ZDR or BAA support from a model family name.
- Do not claim benchmark, generation-history or analytics APIs; Concentrate does not document those.

## Windows

In PowerShell, use `curl.exe` (not `curl`) with the same arguments, or parse natively:

```powershell
Invoke-RestMethod https://api.concentrate.ai/v1/models/authors/openai |
  Sort-Object release_date -Descending | Select-Object -First 10 slug, name, release_date
```

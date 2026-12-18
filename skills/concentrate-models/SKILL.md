---
name: concentrate-models
description: Look up Concentrate AI models and prices from the live API with curl. Use when the user asks which models Concentrate offers, the latest or newest models from a maker (OpenAI, Google Gemini, Anthropic Claude, xAI, Meta, Mistral, DeepSeek, Qwen, etc.), what a model costs, which model is cheapest, a model's context window or max output, which providers serve a model, ZDR or BAA availability, provider/model routing and fallbacks, or which model to pick for a task and what it would cost.
---

# Concentrate models and pricing

Answer model and pricing questions from the live Concentrate API, never from memory or a static list. Models, providers and prices change often. Use `curl` for focused API reads. For filtering, sorting, and price summaries, use the bundled dependency-free Python helper or another JSON parser. Plain-text searches can locate fields, but cannot reliably resolve pricing conditions.

## Setup

- Base URL: `https://api.concentrate.ai`. The catalog endpoints below are public and need no API key.
- Responses are large (the full catalog is about 1.5 MB, one maker is 100-300 KB, one model is about 5-10 KB). Save to a file with `-o` and filter it. Do not dump a whole catalog into the conversation.
- Prefer fetching without query strings and filtering locally. Documented dot-notation filters exist, but unsupported parameters such as `?limit=` produce an empty list. Use per-maker or per-model endpoints to narrow the response.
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
- `supports.endpoint.chat`: `false` means this provider route cannot serve chat. Skip it for chat or coding tasks; inspect the endpoint flags for the surfaces it serves.
- `supports.input.image` is a map of image-format/URL flags: an object with every flag false does not support images. `supports.input.file.pdf`, `supports.tools.function_calling`, and `supports.text.format.json_schema` are boolean capabilities; `supports.reasoning.effort` is a map of supported effort levels. Check each provider; do not infer support from a nonempty object or the model name.
- `zdr`: an object (with a `policy_url`) when this provider offers zero data retention for the model, `false` otherwise. `baa`: `true` when a HIPAA BAA covers it.

Prices:
- Each price is `{"price":{"USD":X},"units":N}` and means **X US dollars per N tokens**. Token prices currently all use `units: 1000000`, so the number is **USD per 1M tokens**. Always divide by `units`, do not assume it.
- `tokens.input`, `tokens.output`, `tokens.cache.read` (cached input), `tokens.cache.write.<kind>` (writing to the cache; kinds include `cache_write_tokens`, `ephemeral_5m_input_tokens`, `ephemeral_1h_input_tokens`). A few models also have `tokens.reasoning`.
- `tool_calls.web_search` is priced per call (`units: 1000` means per 1,000 searches).
- **Tiers**: entries with gating fields in `condition` apply only in that case, for example `input_gte: 272000` (prompts of at least 272k input tokens), `service_tier: "priority"`/`"flex"`, `region: "us"`, or `schedule` (peak hours). The entry without gating conditions is the current standard price; `description` alone is explanatory metadata. The public API resolves already-effective date conditions. Pricing is ordered, with the first matching tier used for billing. Quote the standard price unless the user asks about a tier.
- **Scheduled changes** (always check and report): a condition with only `date_gte` (Unix ms), optionally with a `description`, is a price that replaces the standard price from that instant. If it is in the future, tell the user the current price, new price, and effective time with its timezone. The description is optional; do not require it to detect a change.
- The same model can have different prices on different providers. Compare them when the user wants the cheapest option.

## Recipes

Fetch only the maker or model needed. `-f` makes HTTP failures visible:

```sh
curl -fsS https://api.concentrate.ai/v1/models/authors/openai -o openai.json
curl -fsS https://api.concentrate.ai/v1/models/gpt-6.2-sol -o model.json
curl -fsS https://api.concentrate.ai/v1/models/gpt-6.2-sol/providers/openai -o provider.json
```

Read the small model/provider JSON directly when no JSON parser is available. Inspect every pricing condition; regex matches cannot reliably distinguish current prices, scheduled replacements, and service/region/long-context tiers. Do not quote prices from a partial text extraction.

If Python 3 is available, use the bundled `scripts/concentrate_models.py` (relative to this skill's directory):

```sh
python3 scripts/concentrate_models.py list --author openai --chat --sort release --limit 10
python3 scripts/concentrate_models.py list --capability input.image --sort context
python3 scripts/concentrate_models.py show gemini-3.8-flash
python3 scripts/concentrate_models.py compare gpt-6.2-sol gemini-3.8-flash
python3 scripts/concentrate_models.py providers
```

`show` summarizes every provider, scheduled standard-price changes, ZDR, and BAA. `show <model> --json` returns raw detail, including all conditional tiers. `list` displays the cheapest input-price provider and the largest context across eligible providers; these may be different routes. Verify the chosen provider with `show` before making a recommendation. Its `--json` form includes per-provider summaries.

For service tiers and other conditions, read raw pricing and the [service-tier guide](https://concentrate.ai/docs/api-reference/endpoint/service-tiers); the helper does not estimate a particular request's tiered bill.

## Estimating cost for a task

```
cost_usd = uncached_input_tokens * input.price.USD / input.units
         + output_tokens * output.price.USD / output.units
         + cached_input_tokens * cache.read.price.USD / cache.read.units
```

- Count `cached_input_tokens` only if the prompt is reused and caching applies; subtract them from `input_tokens`.
- This estimate excludes cache writes and separately billed tools. Include their applicable rates when used, and inspect the actual response cost.
- Reasoning ("thinking") tokens are billed as output unless the tier has its own `reasoning` price. Add a margin for them on reasoning models.
- If a prompt is above an `input_gte` threshold, use that tier's prices instead.
- Rough token sizes: 1 token is about 4 characters or 0.75 English words.

Example: 200,000 input + 20,000 output tokens on a model at $2 in / $10 out per 1M = (200000*2 + 20000*10) / 1000000 = **$0.60**.

## Worked example

"Show me the latest OpenAI and Gemini models with their pricing."

1. Fetch `/v1/models/authors/openai` and `/v1/models/authors/google`, then sort by `release_date` descending with a JSON parser or the helper.
2. Inspect the top models with `/v1/models/{slug}` or the helper, preserving each provider's prices and limits.
3. Drop rows with `"chat":false` unless the user asked about them, and flag any `deprecated_at`.
4. For every model you list, check its `pricing` for a future `date_gte` condition and state the new price and date. Do this even if you parse the JSON with your own code.
5. Answer with a table, newest first, and say when the data was fetched. Always use live data; prices change. The shape:

| Model (slug) | Maker | Released | Input $/1M | Output $/1M | Cached input $/1M | Context | Max output | Providers |
|---|---|---|---|---|---|---|---|---|
| `<slug>` | `<author>` | `<YYYY-MM-DD>` | `<input>` | `<output>` | `<cache read>` | `<context_window>` | `<max_output_tokens>` | `<provider slugs>` |

Below the table, note any scheduled price change (new price and date), and any higher prices for long prompts (`input_gte`) or priority tiers.

## Choosing and routing a model

1. Turn the user's needs into constraints: input type, tools, structured output, reasoning, context, output limit, data policy, provider, price or latency.
2. Find candidates with the endpoints above, then check each candidate's provider entries.
3. If ZDR is required, accept only provider entries whose `zdr` is an object. A model name alone is not proof of ZDR. With a ZDR key, non-ZDR providers are never used.
4. Pick the identifier:
   - Bare slug (`gpt-6.2-sol`): Concentrate chooses the provider.
   - Provider prefix (`azure/gpt-6.2-sol`): stays on that provider unless `routing.provider.fallbacks` or `routing.provider.whitelist` enables fallback to other providers for the same model.
   - `auto`: Concentrate picks from a curated pool. Model-based optimization is currently simplified.
5. Use `routing.provider.whitelist` to restrict eligible providers and `blacklist` to exclude providers. `routing.provider.fallbacks` is an ordered preference list; providers outside that list remain eligible. Provider preferences precede BYOK preference and `routing.provider.sort`.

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

# Streaming, caching, and errors

Official sources: [Streaming](https://concentrate.ai/docs/api-reference/endpoint/streaming), [Prompt Caching](https://concentrate.ai/docs/api-reference/endpoint/prompt-caching), [Service Tiers](https://concentrate.ai/docs/api-reference/endpoint/service-tiers), and [Errors](https://concentrate.ai/docs/api-reference/endpoint/errors).

## Streaming

Set `stream: true` and parse Server-Sent Events. Buffer across network chunks; a chunk boundary is not an event boundary. Read both the `event:` and `data:` lines when present.

The primary text event is `response.output_text.delta`. Terminal events include `response.completed`, `response.failed`, `response.incomplete`, and `error`. Tool argument events are `response.function_call_arguments.delta` and `.done`.

Provider fallback for streaming can occur only before the stream begins. Once bytes are emitted, the request is committed to that provider.

## Prompt caching

Caching controls are provider-specific:

- Direct OpenAI GPT-5.6 and later routes use request-level `prompt_cache_options` and block-level `prompt_cache_breakpoint`; inspect model/provider support before sending them.
- Anthropic and AWS Bedrock Claude routes use `cache_control` with `ttl: "5m"` or `"1h"`.
- Concentrate documents cross-provider conversion between these marker styles, with provider-specific TTL rounding and marker limits.

Put stable prompt prefixes first. Confirm cache activity with `usage.input_tokens_details.cached_tokens` and `cache_write_tokens`; do not add these detail counters to `input_tokens`.

For GPT-6.2 and later, put reusable instructions in a leading `developer` message in `input`: OpenAI places top-level `instructions` after `input`, outside the reusable prefix. For other models, top-level instructions precede developer messages, so keep them stable or put request-specific guidance in the user message.

Read the official prompt-caching guide before implementing explicit markers because supported models, TTL conversion, and write limits are provider-dependent.

## Service tiers

Set top-level `service_tier` only after checking provider `supports.service_tier` and the applicable `pricing[].condition.service_tier` entries.

- `auto`/`default` request standard processing. `flex` requests cheaper queue-based processing and fails if no eligible provider supports it; it does not silently become standard.
- Higher tiers (`priority`, `fast`, `ultrafast`, `scale`) are preferences. Routing steps down through `scale` → `ultrafast` → `fast` → `priority` → `default` when needed, including retries on the same provider before moving on.
- Read the response's actual `service_tier` and cost rather than billing at the requested tier. Responses streaming events also report the tier.
- Allow for flex queueing in client timeouts: the documented non-streaming windows can reach 30 minutes on Google providers and 15 on OpenAI. Streams use keepalive events while queued.

## Error handling

Handle the documented statuses:

| Status | Meaning | Typical action |
|---|---|---|
| 400 | Invalid request | Fix schema or unsupported values; do not retry unchanged |
| 401 | Invalid authentication | Fix the key; do not retry unchanged |
| 402 | Insufficient credits | Add funds or use a valid BYOK route |
| 403 | Model/provider forbidden by settings | Check the effective settings and allowed routes |
| 404 | Model not found | Query the live catalog and correct the identifier |
| 422 | No route meets the request's settings | Inspect the error code/body; ZDR, BAA, or region restrictions may be the cause |
| 424 | Providers exhausted/failed | Retry with bounded backoff or broader fallbacks |
| 429 | Rate limited | Honor `Retry-After` when present |
| 500, 503 | Server/service failure | Retry with exponential backoff and jitter |
| 504 | Upstream timeout | Retry cautiously; the upstream may have partially processed it |

Set client timeouts. Bound retries. Do not blindly retry non-idempotent tool work. Preserve `X-Request-Id` and the response error body for support.

For 400 `setting_enforced`, remove the attempted policy loosening instead of retrying it. For `previous_response_not_found`, correct the response ID or send the conversation in `input`. Messages compatibility uses Anthropic's error envelope and puts the shared code in `error.details.error_code`; inspect that endpoint's shape rather than assuming every error body is identical.

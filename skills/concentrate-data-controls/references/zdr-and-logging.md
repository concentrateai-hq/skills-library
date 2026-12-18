# ZDR and request logging

Official source: [Zero Data Retention & Logging](https://concentrate.ai/docs/api-reference/endpoint/zero-data-retention).

## Separate controls

- ZDR restricts upstream routing to certified model/provider pairs so prompts and completions are not stored by the upstream provider.
- Request logging controls whether Concentrate stores encrypted request and response content for history and audit.

Both are configured per key in the dashboard and may be enforced from organization, team, or personal account scope. Each field is resolved independently. Logging is disabled by default; ZDR is disabled by default.

For a single request, send top-level `"zdr": { "enabled": true }` to require ZDR or `"logging": { "enabled": false }` to disable content logging. A request can tighten the key's effective settings, but cannot turn ZDR off on a ZDR key or turn logging on against a key that disables it. Attempts to loosen settings return 400 with code `setting_enforced`. An unset setting can take the request's value; omitted fields keep the key's effective values. See [Settings](https://concentrate.ai/docs/api-reference/endpoint/request-parameters#settings).

When logging is disabled, Concentrate still records operational and billing metadata such as key reference, URL/status, elapsed time, resolved model/provider, token usage, and cost. It does not store prompt or completion content under that setting.

## Verify ZDR live

Inspect the provider's `zdr` field in the live catalog. The combined list includes provider entries; a focused model-detail query avoids reading the full catalog:

```text
GET https://api.concentrate.ai/v1/models/{model}
```

For each provider, `zdr` is either `false` or an object with policy/certificate URLs. Only the object form qualifies. Model counts and certified provider lists change, so do not rely on copied tables.

With ZDR enabled on the calling key, routing excludes every non-ZDR provider. If no certified route supports the model and required features, Concentrate returns 422 and does not silently downgrade to non-ZDR.

Combine ZDR with `routing.provider.whitelist` to restrict the eligible certified provider subset further. `routing.provider.fallbacks` only orders preferred providers; it does not restrict the subset.

# Alert catalog

Official source: [Alerts overview](https://concentrate.ai/docs/alerts/overview).

| Need | Alert | Mode | Official guide |
|---|---|---|---|
| Balance is below a fixed dollar threshold | Low balance | Reactive | [Guide](https://concentrate.ai/docs/alerts/low-balance) |
| Balance is trending toward zero | Balance depletion | Scheduled | [Guide](https://concentrate.ai/docs/alerts/balance-depletion) |
| A key, member, team, or organization nears a lifetime or recurring spend limit | Spend limits | Reactive | [Guide](https://concentrate.ai/docs/alerts/entity-limit) |
| A key, member, team, or organization is forecast to exhaust its spend limit | Limit exhaustion | Scheduled | [Guide](https://concentrate.ai/docs/alerts/key-exhaustion) |
| Spend deviated suddenly from normal | Anomalous spend | Scheduled | [Guide](https://concentrate.ai/docs/alerts/anomalous-spend) |
| Error rate climbed above a threshold | Error rate spike | Scheduled | [Guide](https://concentrate.ai/docs/alerts/error-rate-spike) |
| A long-inactive key resumed activity | Dormant key | Scheduled | [Guide](https://concentrate.ai/docs/alerts/dormant-key) |
| Recurring model/provider cost breakdown | Model usage report | Scheduled | [Guide](https://concentrate.ai/docs/alerts/model-usage-report) |
| Recurring account summary | Dashboard snapshot | Scheduled | [Guide](https://concentrate.ai/docs/alerts/dashboard-snapshot) |

## Scope and recipients

Alerts are settings on organizations, teams, members, keys, or personal accounts; each guide lists the supported watched entities. Each kind can have multiple configurations with different thresholds and recipients. Management permissions determine who may edit them.

Each alert lists user and/or webhook recipients, and an enabled alert needs at least one. User recipients belong to the organization; leaving it stops delivery. A personal-account alert notifies its owner. Nobody outside the recipient list is automatically enrolled.

Email/SMS channels are selected by each recipient per organization, with optional team overrides, in notification settings. Channels are off until enabled; SMS also needs a verified phone number. Webhooks receive `alert.<type>` events with the watched entity, its ancestor IDs, and the alert's `config`; money in event data is in cents.

An organization or team may enforce its alert configurations on descendants. Descendants are watched individually and notify the configured recipients. They cannot change an enforced version of that alert kind, but may add kinds the ancestor has not set.

## API and scheduling

Use `settings.config.alerts`, with a list per kind such as `period_limit`, `total_limit`, or `limit_exhaustion`. `settings.policy.alerts.enforced` enforces the configured kinds. User recipient IDs on teams and API keys are signed IDs; use the IDs returned by the corresponding endpoint rather than converting them yourself.

Scheduled alerts require a supported `schedule.frequency`: `minutely`, `hourly`, `daily`, `weekly`, or `monthly`, depending on the alert. Hourly adds `minute`; daily uses `time` (`HH:MM`) and an IANA `timezone`; weekly adds `dayOfWeek`; monthly adds `dayOfMonth`. Check the individual guide for allowed frequencies. Reactive low-balance and spend-limit alerts have no schedule.

`cooldown_seconds` is an optional positive integer. While a condition persists, notifications may repeat after the cooldown; editing an alert restarts it. Do not assume an undocumented evaluation time or a universal schedule.

---
name: concentrate-alerts
description: Choose and configure Concentrate AI alerts for spend anomalies, error spikes, spend limits or exhaustion, dormant keys, balance, and recurring reports. Use for entity scope, recipients, webhooks, email/SMS channels, schedules, or alert enforcement.
---

# Concentrate Alerts

Map the user's operational question to the narrowest documented alert, then configure it on the entity it watches through the dashboard or documented entity settings API.

## Workflow

1. Identify whether the user needs an immediate threshold, a forecast/trend, an anomaly, a health signal, a security signal, or a recurring report.
2. Choose the alert from [references/alert-catalog.md](references/alert-catalog.md).
3. Identify the watched organization, team, member, key, or personal account. Check management permissions and inherited alert enforcement.
4. Set explicit user and/or webhook recipients. For email/SMS, each recipient must enable channels in **Settings → Notifications**; channels are off by default. SMS requires a verified phone number.
5. For scheduled alerts, use only frequencies supported by that alert's official page. For reactive alerts, do not invent a schedule.
6. Explain who receives the alert and what enforcement watches below its scope. Adding a recipient does not enroll the rest of the organization or enable that recipient's delivery channels.

## Boundaries

- Alerts live in entity `settings.config.alerts`, with enforcement in `settings.policy.alerts`. Use documented organization, team, key, or user settings endpoints; do not invent a standalone alerts endpoint.
- An enabled alert needs at least one user or webhook recipient. Use IDs returned by the relevant API; teams and API keys require signed user IDs.
- Do not promise exact evaluation timing beyond the official page. Cooldowns prevent repeated notifications for the same persistent condition.
- Do not treat a forecast alert and an immediate threshold alert as interchangeable.

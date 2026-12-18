#!/usr/bin/env python3
"""Query Concentrate AI's public live model catalog with no dependencies.

The catalog endpoints are fetched without query parameters and filtered
locally, because unsupported query parameters make the list endpoints
return an empty list.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

API = "https://api.concentrate.ai/v1/models"


def supports_image(supports: dict[str, Any]) -> bool:
    image = supports.get("input", {}).get("image", {})
    return any(value is True for value in image.values()) if isinstance(image, dict) else image is True


CAPABILITIES = {
    "input.image": supports_image,
    "input.file.pdf": lambda s: bool(s.get("input", {}).get("file", {}).get("pdf")),
    "text.format.json_schema": lambda s: bool(s.get("text", {}).get("format", {}).get("json_schema")),
    "tools.function_calling": lambda s: bool(s.get("tools", {}).get("function_calling")),
    "stream": lambda s: bool(s.get("stream")),
}


def fetch(path: str = "") -> Any:
    request = Request(f"{API}{path}", headers={"Accept": "application/json", "User-Agent": "concentrate-skills/1.1"})
    try:
        with urlopen(request, timeout=60) as response:
            return json.load(response)
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Concentrate API returned {error.code}: {body}") from error
    except URLError as error:
        raise RuntimeError(f"Could not reach Concentrate API: {error.reason}") from error


def as_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        return payload.get("data", [])
    return []


def author_of(model: dict[str, Any]) -> str:
    return (model.get("author") or {}).get("slug") or model.get("owned_by") or "-"


def release_ms(model: dict[str, Any]) -> int:
    value = model.get("release_date")
    if isinstance(value, (int, float)):
        return int(value)
    created = model.get("created")
    return int(created) * 1000 if isinstance(created, (int, float)) else 0


def release_day(model: dict[str, Any]) -> str:
    ms = release_ms(model)
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d") if ms else "-"


def providers_of(model: dict[str, Any], only: str | None = None) -> dict[str, dict[str, Any]]:
    providers = model.get("providers")
    if not isinstance(providers, dict):
        return {}
    if only:
        return {only: providers[only]} if only in providers else {}
    return providers


def standard_tier(provider: dict[str, Any]) -> dict[str, Any]:
    """Public pricing resolves effective dates; descriptions do not gate a tier."""
    pricing = provider.get("pricing")
    if isinstance(pricing, dict):
        return pricing
    for entry in pricing or []:
        if isinstance(entry, dict) and not set(entry.get("condition") or {}) - {"description"}:
            return entry
    return {}


def per_million(node: Any) -> float | None:
    if not isinstance(node, dict):
        return None
    usd = (node.get("price") or {}).get("USD")
    units = node.get("units")
    if usd is None or not units:
        return None
    return float(usd) * 1_000_000 / float(units)


def token_prices(provider: dict[str, Any]) -> dict[str, float | None]:
    tokens = standard_tier(provider).get("tokens", {})
    return {
        "input": per_million(tokens.get("input")),
        "output": per_million(tokens.get("output")),
        "cached_input": per_million(tokens.get("cache", {}).get("read")),
    }


def scheduled_changes(provider: dict[str, Any]) -> list[dict[str, Any]]:
    """Future standard prices: tiers whose only condition is a start date."""
    now_ms = datetime.now(tz=timezone.utc).timestamp() * 1000
    changes = []
    for entry in provider.get("pricing") or []:
        condition = entry.get("condition") if isinstance(entry, dict) else None
        if not isinstance(condition, dict) or set(condition) - {"date_gte", "description"}:
            continue
        start = condition.get("date_gte")
        if isinstance(start, (int, float)) and start > now_ms:
            tokens = entry.get("tokens", {})
            changes.append({
                "effective": datetime.fromtimestamp(start / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "input_per_1m_usd": per_million(tokens.get("input")),
                "output_per_1m_usd": per_million(tokens.get("output")),
                "cached_input_per_1m_usd": per_million(tokens.get("cache", {}).get("read")),
            })
    return changes


def money(value: float | None) -> str:
    return "-" if value is None else f"${value:g}"


def print_scheduled_changes(model: str, provider: str, data: dict[str, Any]) -> None:
    for change in scheduled_changes(data):
        print(
            f"  {model} [{provider}] from {change['effective']} (UTC): "
            f"input {money(change['input_per_1m_usd'])}, output {money(change['output_per_1m_usd'])}, "
            f"cached input {money(change['cached_input_per_1m_usd'])} per 1M tokens"
        )


def max_limit(model: dict[str, Any], key: str, only: str | None = None) -> int:
    values = [p.get(key) for p in providers_of(model, only).values()]
    return max((int(v) for v in values if isinstance(v, (int, float))), default=0)


def cheapest(model: dict[str, Any], only: str | None = None) -> dict[str, float | None]:
    rows = [token_prices(p) for p in providers_of(model, only).values()]
    rows = [r for r in rows if r["input"] is not None]
    return min(rows, key=lambda r: (r["input"], r["output"] or 0)) if rows else {"input": None, "output": None, "cached_input": None}


def list_models(args: argparse.Namespace) -> None:
    if args.author:
        models = as_list(fetch(f"/authors/{quote(args.author, safe='')}"))
    else:
        models = as_list(fetch())

    if args.search:
        term = args.search.casefold()
        models = [m for m in models if term in " ".join(str(m.get(k, "")) for k in ("slug", "name", "description")).casefold()]
    if args.provider or args.capability or args.chat:
        filtered = []
        for model in models:
            providers = {}
            for slug, data in providers_of(model, args.provider).items():
                supports = data.get("supports", {})
                if args.capability and not CAPABILITIES[args.capability](supports):
                    continue
                if args.chat and supports.get("endpoint", {}).get("chat") is not True:
                    continue
                providers[slug] = data
            if providers:
                filtered.append({**model, "providers": providers})
        models = filtered

    key = {
        "name": lambda m: str(m.get("name") or m.get("slug") or "").casefold(),
        "release": lambda m: -release_ms(m),
        "context": lambda m: -max_limit(m, "context_window", args.provider),
        "output": lambda m: -max_limit(m, "max_output_tokens", args.provider),
        "price": lambda m: (cheapest(m, args.provider)["input"] is None, cheapest(m, args.provider)["input"] or 0),
    }["release" if args.sort == "newest" else args.sort]
    models.sort(key=key)
    if args.limit:
        models = models[: args.limit]

    if args.json:
        print(json.dumps([summary(m, args.provider) for m in models], indent=2))
        return

    print(f"{'MODEL':34} {'AUTHOR':10} {'RELEASED':10} {'IN $/1M':>8} {'OUT $/1M':>8} {'CACHED':>8} {'CONTEXT':>9}  PROVIDERS")
    for m in models:
        price = cheapest(m, args.provider)
        print(
            f"{str(m.get('slug', '-')):34.34} {author_of(m):10.10} {release_day(m):10} "
            f"{money(price['input']):>8} {money(price['output']):>8} {money(price['cached_input']):>8} "
            f"{max_limit(m, 'context_window', args.provider) or '-':>9}  {','.join(providers_of(m, args.provider))}"
        )
    print("\nPrices are standard USD per 1M tokens, cheapest provider shown. Use `show <model>` for every provider and tier.")
    for model in models:
        for slug, data in providers_of(model, args.provider).items():
            print_scheduled_changes(str(model.get("slug", "-")), slug, data)


def summary(detail: dict[str, Any], only: str | None = None) -> dict[str, Any]:
    return {
        "model": detail.get("slug"),
        "name": detail.get("name"),
        "author": author_of(detail),
        "released": release_day(detail),
        "providers": [
            {
                "slug": slug,
                **{f"{k}_per_1m_usd": v for k, v in token_prices(data).items()},
                "scheduled_price_changes": scheduled_changes(data),
                "has_conditional_tiers": any("condition" in e for e in data.get("pricing") or [] if isinstance(e, dict)),
                "context_window": data.get("context_window"),
                "max_output_tokens": data.get("max_output_tokens"),
                "chat": data.get("supports", {}).get("endpoint", {}).get("chat"),
                "zdr": isinstance(data.get("zdr"), dict),
                "baa": data.get("baa") is True,
                **{name: check(data.get("supports", {})) for name, check in CAPABILITIES.items()},
                "deprecated_at": data.get("deprecated_at"),
            }
            for slug, data in providers_of(detail, only).items()
        ],
    }


def show_model(args: argparse.Namespace) -> None:
    detail = fetch(f"/{quote(args.model, safe='')}")
    print(json.dumps(detail if args.json else summary(detail), indent=2))


def compare_models(args: argparse.Namespace) -> None:
    details = [fetch(f"/{quote(model, safe='')}") for model in args.models]
    if args.json:
        print(json.dumps([summary(d) for d in details], indent=2))
        return
    print(f"{'MODEL':30} {'PROVIDER':12} {'IN $/1M':>8} {'OUT $/1M':>8} {'CACHED':>8} {'CONTEXT':>9} {'MAX OUT':>8}  ZDR")
    for d in details:
        for slug, data in providers_of(d).items():
            price = token_prices(data)
            print(
                f"{str(d.get('slug', '-')):30.30} {slug:12.12} {money(price['input']):>8} {money(price['output']):>8} "
                f"{money(price['cached_input']):>8} {data.get('context_window') or '-':>9} {data.get('max_output_tokens') or '-':>8}  "
                f"{'yes' if isinstance(data.get('zdr'), dict) else 'no'}"
            )
            print_scheduled_changes(str(d.get("slug", "-")), slug, data)


def list_providers(args: argparse.Namespace) -> None:
    providers = as_list(fetch("/providers"))
    if args.json:
        print(json.dumps(providers, indent=2))
        return
    for provider in providers:
        aliases = ", ".join(provider.get("aliases", []))
        print(f"{provider.get('slug', '-'):16} {provider.get('display_name', '-'):24} {aliases}")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = root.add_subparsers(dest="command", required=True)

    listing = commands.add_parser("list", help="List or search live models")
    listing.add_argument("--search", help="Substring match on slug, name, or description")
    listing.add_argument("--author", help="Model maker, e.g. openai, google, anthropic")
    listing.add_argument("--provider", help="Serving provider, e.g. openai, azure, vertex")
    listing.add_argument("--capability", choices=sorted(CAPABILITIES))
    listing.add_argument("--chat", action="store_true", help="Only models usable for chat")
    listing.add_argument("--sort", choices=["name", "release", "newest", "context", "output", "price"], default="name",
                         help="release (or newest): newest first by release_date; price: cheapest input first")
    listing.add_argument("--limit", type=int, default=None, help="Limit number of returned models (default: all)")
    listing.add_argument("--json", action="store_true")
    listing.set_defaults(run=list_models)

    show = commands.add_parser("show", help="Show per-provider prices and limits for one model")
    show.add_argument("model")
    show.add_argument("--json", action="store_true", help="Print the raw API response")
    show.set_defaults(run=show_model)

    compare = commands.add_parser("compare", help="Compare models per provider")
    compare.add_argument("models", nargs="+")
    compare.add_argument("--json", action="store_true")
    compare.set_defaults(run=compare_models)

    providers = commands.add_parser("providers", help="List provider slugs and aliases")
    providers.add_argument("--json", action="store_true")
    providers.set_defaults(run=list_providers)
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        args.run(args)
        return 0
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

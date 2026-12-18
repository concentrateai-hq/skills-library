import contextlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/concentrate-models/scripts/concentrate_models.py"
SPEC = importlib.util.spec_from_file_location("concentrate_models", SCRIPT)
models = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(models)


def price(value):
    return {"price": {"USD": value}, "units": 1_000_000}


def provider(value, image, context=128_000, chat=True):
    return {
        "pricing": [{"tokens": {"input": price(value), "output": price(value * 2)}}],
        "context_window": context,
        "supports": {"input": {"image": image}, "endpoint": {"chat": chat}},
    }


def run_cli(argv, response):
    output = io.StringIO()
    args = models.parser().parse_args(argv)
    with patch.object(models, "fetch", return_value=response), contextlib.redirect_stdout(output):
        args.run(args)
    return output.getvalue()


class CatalogTests(unittest.TestCase):
    def test_current_price_accepts_description_left_by_api_date_normalization(self):
        current = {"condition": {"description": "List rate after promotion"}, "tokens": {"input": price(10)}}
        upcoming = {"condition": {"date_gte": 4_102_444_800_000}, "tokens": {"input": price(20)}}
        self.assertEqual(models.token_prices({"pricing": [upcoming, current]})["input"], 10)
        self.assertEqual(models.scheduled_changes({"pricing": [upcoming, current]})[0]["input_per_1m_usd"], 20)

    def test_list_and_compare_report_date_only_upcoming_price(self):
        route = provider(1, {"png": True})
        route["pricing"].insert(0, {
            "tokens": {"input": price(5), "output": price(10)},
            "condition": {"date_gte": 4_102_444_800_000},
        })
        model = {"slug": "example", "providers": {"host": route}}
        listed = run_cli(["list"], {"data": [model]})
        compared = run_cli(["compare", "example"], model)
        self.assertIn("2100-01-01", listed)
        self.assertIn("input $5, output $10", listed)
        self.assertIn("2100-01-01", compared)
        self.assertIn("input $5, output $10", compared)

    def test_image_filter_keeps_only_routes_meeting_image_and_chat_requirements(self):
        response = {"data": [
            {"slug": "no-vision", "providers": {"text": provider(0.1, {"png": False, "url": False})}},
            {"slug": "split-support", "providers": {
                "vision-only": provider(1, {"png": True}, chat=False),
                "chat-only": provider(1, {"png": False}),
            }},
            {"slug": "vision", "providers": {
                "cheap-text": provider(0.1, {"png": False}, context=1_000_000),
                "vision-host": provider(2, {"png": True}),
            }},
        ]}
        output = json.loads(run_cli(["list", "--capability", "input.image", "--chat", "--json"], response))
        self.assertEqual(len(output), 1)
        self.assertEqual(output[0]["model"], "vision")
        self.assertEqual(len(output[0]["providers"]), 1)
        self.assertEqual(output[0]["providers"][0]["slug"], "vision-host")
        self.assertEqual(output[0]["providers"][0]["input_per_1m_usd"], 2)
        self.assertEqual(output[0]["providers"][0]["context_window"], 128_000)


if __name__ == "__main__":
    unittest.main()

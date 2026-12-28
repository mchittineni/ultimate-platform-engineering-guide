"""Checks the route normalisation statements on the metric cardinality page.

The statements are OTTL replace_pattern calls. They are applied in order to
each route, and the test checks that the result matches the expected label.
Python's re handles these patterns the same way as RE2 for this input.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGE = (
    REPO_ROOT
    / "platform-observability"
    / "how-do-you-control-metric-cardinality-and-observability-cost.md"
)

STATEMENT = re.compile(
    r"""'replace_pattern\(attributes\["http\.route"\], "([^"]*)", "([^"]*)"\)'"""
)

CASES = {
    "/orders/12345": "/orders/{id}",
    "/orders/550e8400-e29b-41d4-a716-446655440000": "/orders/{uuid}",
    "/orders/a50e8400-e29b-41d4-a716-446655440000": "/orders/{uuid}",
    "/orders/12345/items/6": "/orders/{id}/items/{id}",
    "/a/1/2/": "/a/{id}/{id}/",
    "/orders/123.json": "/orders/{id}.json",
}


class RouteNormalisationTest(unittest.TestCase):
    def test_route_statements_normalise_numeric_ids_and_uuids(self):
        rules = STATEMENT.findall(PAGE.read_text(encoding="utf-8"))
        self.assertTrue(rules, "no replace_pattern statements found on the page")
        for route, expected in CASES.items():
            value = route
            for pattern, replacement in rules:
                value = re.sub(pattern, replacement, value)
            self.assertEqual(value, expected, f"route {route} normalised to {value}")


if __name__ == "__main__":
    unittest.main()

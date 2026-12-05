"""Offline check of the committed demo output: the arithmetic in demo/*/bundles.json must hold."""
import json
import os
import unittest
from decimal import Decimal

DEMO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "demo")


class DemoOutputTest(unittest.TestCase):
    def test_demo_numbers_add_up(self):
        for name in ("default", "multipack"):
            data = json.load(open(os.path.join(DEMO, name, "bundles.json")))
            bundles = data["bundles"]
            self.assertEqual(data["summary"]["bundles produced"], len(bundles))
            self.assertEqual([b["priority"] for b in bundles], list(range(1, len(bundles) + 1)))
            scores = [b["priority_score"] for b in bundles]
            self.assertEqual(scores, sorted(scores, reverse=True))
            for b in bundles:
                total = sum(Decimal(i["price"]) for i in b["items"])
                self.assertEqual(Decimal(b["sum_of_item_prices"]), total)
                self.assertEqual(total - Decimal(b["bundle_price"]), Decimal(b["customer_saving"]))
                self.assertAlmostEqual(b["priority_score"], b["evidence_orders"] * float(b["bundle_price"]), places=1)
                self.assertEqual(len(b["item_reasons"]), len(b["items"]))


if __name__ == "__main__":
    unittest.main()

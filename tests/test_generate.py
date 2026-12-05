import unittest
from decimal import Decimal

from bundle_builder.cooccur import CoPurchase
from bundle_builder.generate import build_bundles
from tests.helpers import prod, rules

CAT = {p.product_id: p for p in [
    prod("lap", "laptops", "500", l=35, h=3, wd=25), prod("mouse", "mice", "40"), prod("cable", "cables", "20"),
    prod("soap", "soap", "10"), prod("mouse2", "mice", "45")]}
ORDERS = {}
for i in range(3):
    ORDERS[f"o{i}"] = {"lap": 1, "mouse": 1}
for i in range(3, 6):
    ORDERS[f"o{i}"] = {"mouse": 1, "cable": 1}
ORDERS["o6"] = {"soap": 1, "cable": 1}
ORDERS["o7"] = {"soap": 1, "cable": 1}
for i in range(9, 12):
    ORDERS[f"o{i}"] = {"lap": 1, "cable": 1}
ORDERS["o8"] = {"mouse2": 1}


class GenerateTest(unittest.TestCase):
    def setUp(self):
        self.cop = CoPurchase(ORDERS, CAT)
        self.bundles = build_bundles(CAT, self.cop, rules(pair_rules={"max_price_ratio": 30.0}))

    def test_rules_are_enforced(self):
        for b in self.bundles:
            ids = {i.product_id for i in b.items}
            self.assertFalse({"soap", "cable"} <= ids)  # forbidden pair, even though co-bought twice

    def test_three_item_bundle_and_price_maths(self):
        b = [b for b in self.bundles if {i.product_id for i in b.items} == {"lap", "mouse", "cable"}]
        self.assertEqual(len(b), 1)
        b = b[0]
        self.assertEqual(b.sum_price, Decimal("560.00"))
        self.assertEqual(b.bundle_price, Decimal("476.00"))  # 15% off
        self.assertEqual(b.saving, Decimal("84.00"))
        self.assertEqual(b.tier, "direct")  # every pair was bought together at least twice
        self.assertEqual(b.product_cobuy_orders, 9)

    def test_priorities_are_ordered(self):
        self.assertEqual([b.priority for b in self.bundles], list(range(1, len(self.bundles) + 1)))
        scores = [b.priority_score for b in self.bundles]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_every_item_has_reasons(self):
        for b in self.bundles:
            self.assertEqual(len(b.item_reasons), len(b.items))
            self.assertTrue(all(r["why"] for r in b.item_reasons))


if __name__ == "__main__":
    unittest.main()

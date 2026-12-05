"""Checks on the real processed Olist data. Skipped when data/processed is absent (run scripts/download_data.sh, then `bundle-builder prepare`)."""
import os
import unittest
from decimal import Decimal

from bundle_builder.cooccur import CoPurchase
from bundle_builder.data import load_baskets, load_catalog
from bundle_builder.generate import build_bundles
from bundle_builder.rules import Rules

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")


@unittest.skipUnless(os.path.exists(os.path.join(PROC, "baskets.csv")), "processed data not present")
class RealDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat, _ = load_catalog(os.path.join(PROC, "catalog.csv"))
        cls.orders, states = load_baskets(os.path.join(PROC, "baskets.csv"))
        cls.cop = CoPurchase(cls.orders, cls.cat, states)
        cls.rules = Rules.load(os.path.join(ROOT, "rules", "default_rules.json"))
        cls.bundles = build_bundles(cls.cat, cls.cop, cls.rules)

    def test_there_are_bundles(self):
        self.assertGreaterEqual(len(self.bundles), 5)

    def test_numbers_recomputed_from_raw_orders(self):
        for b in self.bundles:
            ids = [i.product_id for i in b.items]
            total = sum(self.cat[p].price for p in ids)
            self.assertEqual(b.sum_price, total)
            self.assertEqual(b.sum_price - b.bundle_price, b.saving)
            self.assertGreater(b.saving, 0)
            # independent recount of orders holding at least two of the bundle's products
            n = sum(1 for items in self.orders.values() if len(set(items) & set(ids)) >= 2)
            self.assertEqual(b.product_cobuy_orders, n)
            cats = {self.cat[p].category for p in ids}
            n = sum(1 for items in self.orders.values() if len({self.cat[p].category for p in items if p in self.cat} & cats) >= 2)
            self.assertEqual(b.category_cobuy_orders, n)

    def test_every_bundle_passes_rules(self):
        for b in self.bundles:
            self.assertEqual(self.rules.check_bundle(b.items), [])


if __name__ == "__main__":
    unittest.main()

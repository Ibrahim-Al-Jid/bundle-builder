import unittest

from bundle_builder.cooccur import CoPurchase
from tests.helpers import prod

CAT = {p.product_id: p for p in [prod("a", "x", "10"), prod("b", "y", "10"), prod("c", "z", "10"), prod("d", "x", "10")]}
ORDERS = {"o1": {"a": 1, "b": 1}, "o2": {"a": 1, "b": 2}, "o3": {"a": 1, "c": 1}, "o4": {"d": 1}, "o5": {"c": 1}, "o6": {"zzz": 1}}


class CoPurchaseTest(unittest.TestCase):
    def setUp(self):
        self.cop = CoPurchase(ORDERS, CAT, {"o1": "SP", "o2": "SP", "o3": "RJ", "o4": "SP", "o5": "SP"})

    def test_counts_ignore_unknown_products(self):
        self.assertEqual(self.cop.n_orders, 5)  # o6 only has a product outside the catalog
        self.assertEqual(self.cop.n_multi, 3)
        self.assertEqual(self.cop.product_pair("a", "b"), 2)
        self.assertEqual(self.cop.product_pair("b", "a"), 2)
        self.assertEqual(self.cop.category_pair("x", "y"), 2)

    def test_lift_over_multi_orders(self):
        # 3 multi-product orders. P(a&b)=2/3, P(a)=1, P(b)=2/3 -> lift 1.0 (b always rides with a)
        self.assertAlmostEqual(self.cop.product_lift("a", "b"), 1.0)
        # b and c never share an order
        self.assertEqual(self.cop.product_lift("b", "c"), 0.0)
        # category x and z: o3 only. P(xz)=1/3, P(x)=1, P(z)=1/3 -> 1.0
        self.assertAlmostEqual(self.cop.category_lift("x", "z"), 1.0)

    def test_single_category_needs_two_distinct_products(self):
        cop = CoPurchase({"o1": {"a": 1, "d": 1}, "o2": {"a": 3}}, CAT)
        self.assertEqual(cop.orders_with_two_categories_of(["x"]), {"o1"})  # a and d are both category x

    def test_orders_with_two_of_and_states(self):
        self.assertEqual(self.cop.orders_with_two_of(["a", "b", "c"]), {"o1", "o2", "o3"})
        prof = self.cop.state_profile({"o1", "o2", "o3"})
        self.assertEqual(prof[0]["state"], "SP")
        self.assertAlmostEqual(prof[0]["share"], 2 / 3)


if __name__ == "__main__":
    unittest.main()

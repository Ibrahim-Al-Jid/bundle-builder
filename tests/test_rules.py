import unittest

from tests.helpers import prod, rules


class RulesTest(unittest.TestCase):
    def test_compatible_pair(self):
        r = rules()
        self.assertEqual(r.check_pair(prod("a", "laptops", "500", l=35, h=3, wd=25), prod("b", "mice", "60")), [])

    def test_same_category_and_forbidden(self):
        r = rules()
        self.assertIn("same category", r.check_pair(prod("a", "mice", "20"), prod("b", "mice", "25")))
        bad = r.check_pair(prod("a", "soap", "5"), prod("b", "cables", "6"))
        self.assertTrue(any("forbidden category pair" in m for m in bad))
        bad = r.check_pair(prod("a", "soap", "5"), prod("b", "laptops", "6"))
        self.assertTrue(any("forbidden type pair" in m for m in bad))

    def test_size_gap_price_ratio_and_fit(self):
        r = rules()
        big = prod("a", "cables", "20", l=70)  # large
        small = prod("b", "mice", "20", l=10)  # small, gap 2
        self.assertTrue(any("size classes" in m for m in r.check_pair(big, small)))
        self.assertTrue(any("price ratio" in m for m in r.check_pair(prod("a", "cables", "5"), prod("b", "mice", "60"))))
        lap = prod("l", "laptops", "500", l=10, h=10, wd=10)
        bulky = prod("m", "mice", "20", l=20, h=10, wd=10)
        self.assertTrue(any("larger than the main" in m for m in r.check_pair(lap, bulky)))

    def test_bundle_limits(self):
        r = rules()
        a, b = prod("a", "cables", "20", w=3000), prod("b", "mice", "20", w=3000)
        self.assertIn("total weight over limit", r.check_bundle([a, b]))
        self.assertIn("item count out of range", r.check_bundle([a]))

    def test_bad_config(self):
        from bundle_builder.rules import Rules
        with self.assertRaises(ValueError):
            Rules({})
        with self.assertRaises(ValueError):
            rules(pricing={"discount_pct_by_items": {"2": 10}})  # no entry for 3 items


if __name__ == "__main__":
    unittest.main()

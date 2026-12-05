import unittest
from decimal import Decimal

from bundle_builder.pricing import price_bundle


class PricingTest(unittest.TestCase):
    def test_basic(self):
        total, bp, saving, pct = price_bundle([Decimal("100.00"), Decimal("50.00")], 10)
        self.assertEqual((total, bp, saving, pct), (Decimal("150.00"), Decimal("135.00"), Decimal("15.00"), Decimal("10.00")))

    def test_rounds_half_up_and_saving_adds_up(self):
        total, bp, saving, _ = price_bundle([Decimal("10.05"), Decimal("20.10")], 12)
        self.assertEqual(bp, Decimal("26.53"))  # 30.15 * 0.88 = 26.532
        self.assertEqual(total - bp, saving)

    def test_price_ending_never_raises_price(self):
        for prices in ([Decimal("99.99")], [Decimal("100.50"), Decimal("20")], [Decimal("10.20")]):
            _, bp, _, _ = price_bundle(prices, 8, 0.90)
            raw = (sum(prices) * Decimal("0.92")).quantize(Decimal("0.01"))
            self.assertLessEqual(bp, raw)
            self.assertEqual(bp % 1, Decimal("0.90"))


if __name__ == "__main__":
    unittest.main()

"""Bundle price maths. All money is Decimal, rounded to cents."""
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal

from .models import money


def price_bundle(prices, discount_pct, price_ending=None):
    """Return (sum_of_prices, bundle_price, saving, saving_pct).

    bundle_price = sum * (1 - discount), rounded half up to cents. If price_ending (e.g. 0.90) is set,
    the price is lowered to the nearest whole-unit + ending that is not above it, so it never rises.
    """
    total = money(sum(prices, Decimal("0")))
    bp = (total * (Decimal(1) - Decimal(str(discount_pct)) / 100)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    if price_ending is not None:
        end = Decimal(str(price_ending))
        base = bp.to_integral_value(ROUND_FLOOR)
        cand = base + end
        bp = cand if cand <= bp else base - 1 + end
    saving = total - bp
    pct = (saving / total * 100).quantize(Decimal("0.01"), ROUND_HALF_UP) if total else Decimal("0.00")
    return total, bp, saving, pct

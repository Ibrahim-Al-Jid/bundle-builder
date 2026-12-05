from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Product:
    product_id: str
    category: str
    price: Decimal
    weight_g: float
    length_cm: float
    height_cm: float
    width_cm: float
    units_sold: int = 0
    n_orders: int = 0

    @property
    def volume_cm3(self) -> float:
        return self.length_cm * self.height_cm * self.width_cm

    @property
    def longest_cm(self) -> float:
        return max(self.length_cm, self.height_cm, self.width_cm)

    @property
    def label(self) -> str:
        return f"{self.category}:{self.product_id[:8]}"


def money(x) -> Decimal:
    return Decimal(x).quantize(Decimal("0.01"))

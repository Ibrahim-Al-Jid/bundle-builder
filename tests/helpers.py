"""Tiny hand-made fixtures used only by unit tests. Real output never uses these."""
from decimal import Decimal

from bundle_builder.models import Product
from bundle_builder.rules import Rules

RULES = {
    "types": {"main": ["laptops"], "accessory": ["cables", "mice"], "consumable": ["soap"]},
    "size_classes": [["small", 20], ["medium", 40], ["large", None]],
    "pair_rules": {"allow_same_category": False, "forbidden_category_pairs": [["soap", "cables"]],
                   "forbidden_type_pairs": [["consumable", "main"]], "max_size_class_gap": 1,
                   "max_price_ratio": 10.0, "accessory_max_volume_ratio_to_main": 1.0},
    "bundle_rules": {"min_items": 2, "max_items": 3, "max_weight_g": 5000, "max_volume_cm3": 50000,
                     "max_longest_cm": 60, "max_main_items": 1},
    "pricing": {"discount_pct_by_items": {"2": 10, "3": 15}, "price_ending": None},
    "selection": {"min_item_orders": 1, "min_item_price": 1.0, "min_pair_orders": 2,
                  "min_category_pair_orders": 2, "min_lift": 1.0, "candidates_per_category": 3, "max_bundles": 10},
}


def rules(**over):
    import copy
    cfg = copy.deepcopy(RULES)
    for k, v in over.items():
        cfg[k].update(v)
    return Rules(cfg)


def prod(pid, cat, price, w=100, l=10, h=10, wd=10):
    return Product(pid, cat, Decimal(price), w, l, h, wd)

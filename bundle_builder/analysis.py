"""Facts about the data, computed the same way the generator sees it. Used for docs/findings.md."""
import json
from collections import Counter

from .rules import Rules


def findings(catalog, cop, orders, rules, raw_report=None):
    sizes = Counter(len(v) for v in cop.orders.values())
    qty_gt1 = sum(1 for o in orders.values() for q in o.values() if q > 1)
    one_cat_multi = sum(1 for oid, v in cop.orders.items() if len(v) > 1 and len({catalog[p].category for p in v}) == 1)
    s = rules.sel
    direct = [(a, b, n) for (a, b), n in cop.pair_n.items() if n >= s["min_pair_orders"]]
    rejected = Counter()
    passing = 0
    for a, b, n in direct:
        bad = rules.check_pair(catalog[a], catalog[b])
        if bad:
            for m in set(x.split(" 0")[0] if x.startswith("price ratio") else x for x in bad):
                rejected["price ratio too high" if m.startswith("price ratio") else m] += 1
        else:
            passing += 1
    cat_pairs = cop.top_category_pairs(s["min_category_pair_orders"], s["min_lift"])
    top_pairs = sorted(((a, b, n, cop.category_lift(a, b)) for (a, b), n in cop.cat_pair_n.items()), key=lambda t: -t[2])[:10]
    prices = sorted(float(p.price) for p in catalog.values())
    return {
        "orders": cop.n_orders, "multi_product_orders": cop.n_multi,
        "multi_share_pct": round(100 * cop.n_multi / cop.n_orders, 2),
        "basket_size_distribution": {str(k): v for k, v in sorted(sizes.items())},
        "order_lines_with_quantity_over_1": qty_gt1,
        "multi_orders_all_same_category": one_cat_multi,
        "products": len(catalog), "categories": len({p.category for p in catalog.values()}),
        "products_sold_in_one_order_only": sum(1 for p in catalog if len(cop.prod_orders[p]) == 1),
        "product_pairs_ever_together": len(cop.pair_n),
        "product_pairs_together_min_orders": len(direct),
        "product_pairs_passing_rules": passing,
        "product_pair_rule_rejections": dict(rejected.most_common()),
        "category_pairs_ever_together": len(cop.cat_pair_n),
        "category_pairs_passing_support_and_lift": len(cat_pairs),
        "top_category_pairs_by_orders": [{"a": a, "b": b, "orders": n, "lift": round(l, 2)} for a, b, n, l in top_pairs],
        "median_price": prices[len(prices) // 2], "p10_price": prices[len(prices) // 10], "p90_price": prices[9 * len(prices) // 10],
        "max_price": prices[-1],
    }


def dump(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

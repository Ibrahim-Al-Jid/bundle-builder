"""Bundle generation: evidence from orders + user rules + price maths."""
from dataclasses import dataclass, field
from decimal import Decimal
from itertools import combinations, product as iproduct

from .models import Product
from .pricing import price_bundle


@dataclass
class Bundle:
    priority: int
    items: list
    tier: str  # "direct": every pair of items bought together; "category": evidence is at category level
    sum_price: Decimal
    bundle_price: Decimal
    saving: Decimal
    saving_pct: Decimal
    discount_pct: int
    priority_score: float
    evidence_orders: int
    category_cobuy_orders: int
    product_cobuy_orders: int
    audience: dict
    item_reasons: list
    pair_evidence: list
    rules_applied: list = field(default_factory=list)

    @property
    def id(self):
        return f"B{self.priority:03d}"

    @property
    def categories(self):
        return [i.category for i in self.items]

    def to_dict(self):
        return {
            "id": self.id, "priority": self.priority, "evidence_tier": self.tier,
            "items": [{"product_id": i.product_id, "category": i.category, "price": str(i.price),
                       "weight_g": i.weight_g, "longest_cm": i.longest_cm} for i in self.items],
            "sum_of_item_prices": str(self.sum_price), "bundle_price": str(self.bundle_price),
            "customer_saving": str(self.saving), "saving_pct": str(self.saving_pct), "discount_pct": self.discount_pct,
            "priority_score": round(self.priority_score, 2), "evidence_orders": self.evidence_orders,
            "category_cobuy_orders": self.category_cobuy_orders, "product_cobuy_orders": self.product_cobuy_orders,
            "audience": self.audience, "item_reasons": self.item_reasons, "pair_evidence": self.pair_evidence,
            "rules_applied": self.rules_applied,
        }


def _evidence(cop, rules, a, b):
    """Evidence that a and b sell together: direct product pair, else category pair with lift. None if neither."""
    s = rules.sel
    n = cop.product_pair(a.product_id, b.product_id)
    if n >= s["min_pair_orders"]:
        return {"tier": "direct", "orders": n, "lift": cop.product_lift(a.product_id, b.product_id)}
    n = cop.category_pair(a.category, b.category)
    lift = cop.category_lift(a.category, b.category)
    if a.category != b.category and n >= s["min_category_pair_orders"] and lift >= s["min_lift"]:
        return {"tier": "category", "orders": n, "lift": lift}
    return None


def _describe_audience(cop, items):
    cats = sorted({i.category for i in items})
    segment = cop.orders_with_two_categories_of(cats)
    states = cop.state_profile(segment)
    if len(cats) == 1:
        txt = f"Shoppers who buy several products in {cats[0]}: {len(segment)} orders in the data hold two or more different products from it."
    else:
        txt = f"Shoppers who already buy across {', '.join(cats)}: {len(segment)} orders in the data combined at least two of these categories."
    if states:
        txt += " Most come from " + ", ".join(f"{s['state']} ({s['share']:.0%} of them vs {s['base_share']:.0%} of all orders)" for s in states) + "."
    return {"text": txt, "segment_orders": len(segment), "top_states": states}


def _reasons(cop, rules, items, pairs):
    out = []
    for it in items:
        t = rules.type_of(it.category)
        cls = rules.size_class(it)[1]
        parts = [f"{t} item in {it.category}", f"{cls} size (longest side {it.longest_cm:g} cm)",
                 f"sold in {len(cop.prod_orders[it.product_id])} orders ({it.units_sold} units) at a median price of {it.price}"]
        for (a, b), ev in pairs.items():
            if it in (a, b):
                o = b if it is a else a
                if ev["tier"] == "direct":
                    parts.append(f"bought together with {o.label} in {ev['orders']} orders (lift {ev['lift']:.1f})")
                else:
                    parts.append(f"{it.category} and {o.category} appear together in {ev['orders']} orders (category lift {ev['lift']:.1f}); the two products themselves were not bought together")
        out.append({"product_id": it.product_id, "category": it.category, "role": t, "why": parts})
    return out


def _make(cop, rules, items):
    pairs = {}
    for a, b in combinations(items, 2):
        ev = _evidence(cop, rules, a, b)
        if ev is None:
            return None
        pairs[(a, b)] = ev
    if rules.check_bundle(items):
        return None
    tier = "direct" if all(e["tier"] == "direct" for e in pairs.values()) else "category"
    d = rules.pricing["discount_pct_by_items"][str(len(items))]
    total, bp, saving, pct = price_bundle([i.price for i in items], d, rules.pricing.get("price_ending"))
    if bp <= 0 or saving <= 0:
        return None
    cats = [i.category for i in items]
    cat_orders = len(cop.orders_with_two_categories_of(cats))
    prod_orders = len(cop.orders_with_two_of([i.product_id for i in items]))
    evidence = prod_orders if tier == "direct" else cat_orders
    return Bundle(
        priority=0, items=list(items), tier=tier, sum_price=total, bundle_price=bp, saving=saving, saving_pct=pct,
        discount_pct=d, priority_score=evidence * float(bp), evidence_orders=evidence, category_cobuy_orders=cat_orders,
        product_cobuy_orders=prod_orders, audience=_describe_audience(cop, items),
        item_reasons=_reasons(cop, rules, items, pairs),
        pair_evidence=[{"a": a.product_id, "b": b.product_id, "tier": e["tier"], "orders": e["orders"], "lift": round(e["lift"], 2)} for (a, b), e in pairs.items()],
        rules_applied=_rules_summary(rules))


def _rules_summary(rules):
    b, p = rules.bundle, rules.pair
    return [f"{b['min_items']}-{b['max_items']} items, at most {b.get('max_main_items', 'any')} main item",
            f"size classes differ by at most {p.get('max_size_class_gap', 'any')}",
            f"price ratio at most {p.get('max_price_ratio', 'any')}",
            f"box limits: {b['max_weight_g']} g, {b['max_volume_cm3']} cm3, longest side {b['max_longest_cm']} cm",
            f"{len(p.get('forbidden_category_pairs', []))} forbidden category pairs, {len(p.get('forbidden_type_pairs', []))} forbidden type pairs"]


def build_bundles(catalog, cop, rules):
    s = rules.sel
    eligible = {pid: p for pid, p in catalog.items()
                if len(cop.prod_orders[pid]) >= s["min_item_orders"] and float(p.price) >= s["min_item_price"]}
    by_cat = {}
    for p in eligible.values():
        by_cat.setdefault(p.category, []).append(p)
    for c in by_cat:
        by_cat[c].sort(key=lambda p: (-len(cop.prod_orders[p.product_id]), p.product_id))
        del by_cat[c][s["candidates_per_category"]:]

    seeds = []
    for (a, b), n in sorted(cop.pair_n.items()):
        if n >= s["min_pair_orders"] and a in eligible and b in eligible and not rules.check_pair(eligible[a], eligible[b]):
            seeds.append([eligible[a], eligible[b]])
    for ca, cb, n, lift in cop.top_category_pairs(s["min_category_pair_orders"], s["min_lift"]):
        best = None
        for x, y in iproduct(by_cat.get(ca, []), by_cat.get(cb, [])):
            if not rules.check_pair(x, y):
                k = min(len(cop.prod_orders[x.product_id]), len(cop.prod_orders[y.product_id]))
                if best is None or k > best[0]:
                    best = (k, [x, y])
        if best:
            seeds.append(best[1])

    found = {}
    for seed in seeds:
        items = list(seed)
        while len(items) < rules.bundle["max_items"]:
            cands = [c for cat in by_cat for c in by_cat[cat]]
            best = None
            for c in cands:
                if c in items:
                    continue
                evs = [_evidence(cop, rules, c, it) for it in items]
                if None in evs or rules.check_bundle(items + [c]):
                    continue
                k = sum(e["orders"] for e in evs)
                if best is None or k > best[0] or (k == best[0] and c.product_id < best[1].product_id):
                    best = (k, c)
            if not best:
                break
            items.append(best[1])
        items.sort(key=lambda p: p.product_id)
        b = _make(cop, rules, items)
        if b is None and len(items) > len(seed):
            b = _make(cop, rules, sorted(seed, key=lambda p: p.product_id))
        if b is not None:
            found[frozenset(i.product_id for i in b.items)] = b

    direct_cats = {frozenset(b.categories) for b in found.values() if b.tier == "direct"}
    best_cat = {}
    out = []
    for b in found.values():
        key = frozenset(b.categories)
        if b.tier == "direct":
            out.append(b)
        elif key not in direct_cats and (key not in best_cat or b.priority_score > best_cat[key].priority_score):
            best_cat[key] = b
    out.extend(best_cat.values())
    out.sort(key=lambda b: (-b.priority_score, [i.product_id for i in b.items]))
    out = out[: s["max_bundles"]]
    for i, b in enumerate(out, 1):
        b.priority = i
    return out

"""Co-purchase analysis computed from order baskets."""
from collections import Counter, defaultdict
from itertools import combinations


class CoPurchase:
    """Counts of how often products and categories appear in the same order.

    lift(A,B) = P(A and B) / (P(A) * P(B)). Probabilities are taken over multi-product orders only
    (orders with at least two distinct products). About 97% of Olist orders hold one product, and
    against that crowd every pair looks "less than random"; the useful question is which pairs go
    together among customers who bought more than one thing.
    """

    def __init__(self, orders, catalog, states=None):
        self.catalog = catalog
        self.states = states or {}
        self.orders = {}
        for oid, items in orders.items():
            kept = frozenset(p for p in items if p in catalog)
            if kept:
                self.orders[oid] = kept
        self.n_orders = len(self.orders)
        self.n_multi = sum(1 for items in self.orders.values() if len(items) > 1)
        self.prod_multi = Counter()
        self.cat_multi = Counter()
        for items in self.orders.values():
            if len(items) > 1:
                for p in items:
                    self.prod_multi[p] += 1
                for c in {catalog[p].category for p in items}:
                    self.cat_multi[c] += 1
        self.prod_orders = defaultdict(set)
        self.cat_orders = defaultdict(set)
        self.pair_n = Counter()
        self.cat_pair_n = Counter()
        for oid, items in self.orders.items():
            cats = set()
            for p in items:
                self.prod_orders[p].add(oid)
                cats.add(catalog[p].category)
            for c in cats:
                self.cat_orders[c].add(oid)
            for a, b in combinations(sorted(items), 2):
                self.pair_n[(a, b)] += 1
            for a, b in combinations(sorted(cats), 2):
                self.cat_pair_n[(a, b)] += 1

    @staticmethod
    def _key(a, b):
        return (a, b) if a <= b else (b, a)

    def product_pair(self, a, b):
        return self.pair_n.get(self._key(a, b), 0)

    def category_pair(self, a, b):
        return self.cat_pair_n.get(self._key(a, b), 0)

    def _lift(self, n_ab, n_a, n_b):
        return (n_ab * self.n_multi) / (n_a * n_b) if n_a and n_b else 0.0

    def product_lift(self, a, b):
        return self._lift(self.product_pair(a, b), self.prod_multi[a], self.prod_multi[b])

    def category_lift(self, a, b):
        return self._lift(self.category_pair(a, b), self.cat_multi[a], self.cat_multi[b])

    def confidence(self, given_orders, both):
        return both / given_orders if given_orders else 0.0

    def top_category_pairs(self, min_orders, min_lift):
        out = []
        for (a, b), n in self.cat_pair_n.items():
            if n >= min_orders:
                lift = self.category_lift(a, b)
                if lift >= min_lift:
                    out.append((a, b, n, lift))
        return sorted(out, key=lambda t: (-t[2], t[0], t[1]))

    def orders_with_two_of(self, product_ids):
        """Orders that contain at least two of the given products."""
        cnt = Counter()
        for p in product_ids:
            for oid in self.prod_orders[p]:
                cnt[oid] += 1
        return {o for o, c in cnt.items() if c >= 2}

    def orders_with_two_categories_of(self, categories):
        """Orders that contain products from at least two of the given categories.
        For a single category: orders that contain at least two distinct products of it."""
        cats = set(categories)
        if len(cats) == 1:
            (c,) = cats
            return {o for o in self.cat_orders[c] if sum(1 for p in self.orders[o] if self.catalog[p].category == c) >= 2}
        cnt = Counter()
        for c in set(categories):
            for oid in self.cat_orders[c]:
                cnt[oid] += 1
        return {o for o, c in cnt.items() if c >= 2}

    def state_profile(self, order_ids, top=3):
        """Top customer states among these orders, with share and over-index vs all orders."""
        if not self.states or not order_ids:
            return []
        sub = Counter(self.states[o] for o in order_ids if o in self.states)
        base = Counter(self.states[o] for o in self.orders if o in self.states)
        tot_sub, tot_base = sum(sub.values()), sum(base.values())
        res = []
        for st, n in sub.most_common(top):
            share = n / tot_sub
            res.append({"state": st, "orders": n, "share": share, "base_share": base[st] / tot_base,
                        "index": share / (base[st] / tot_base)})
        return res

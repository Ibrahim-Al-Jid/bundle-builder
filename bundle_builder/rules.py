"""User-declared compatibility rules engine. Rules are plain JSON; see rules/default_rules.json."""
import json
from fnmatch import fnmatchcase

_REQUIRED = ["types", "size_classes", "pair_rules", "bundle_rules", "pricing", "selection"]


def _match(cat, patterns):
    return any(fnmatchcase(cat, p) for p in patterns)


class Rules:
    def __init__(self, cfg):
        for k in _REQUIRED:
            if k not in cfg:
                raise ValueError(f"rules: missing section '{k}'")
        self.cfg = cfg
        self.pair = cfg["pair_rules"]
        self.bundle = cfg["bundle_rules"]
        self.pricing = cfg["pricing"]
        self.sel = cfg["selection"]
        self.size_classes = [(n, m) for n, m in cfg["size_classes"]]
        if self.bundle["min_items"] < 2 or self.bundle["max_items"] < self.bundle["min_items"]:
            raise ValueError("rules: bundle_rules min_items must be >= 2 and <= max_items")
        for n in range(self.bundle["min_items"], self.bundle["max_items"] + 1):
            if str(n) not in self.pricing["discount_pct_by_items"]:
                raise ValueError(f"rules: pricing.discount_pct_by_items has no entry for {n} items")

    @classmethod
    def load(cls, path):
        with open(path) as f:
            return cls(json.load(f))

    def type_of(self, category):
        for t, pats in self.cfg["types"].items():
            if _match(category, pats):
                return t
        return "other"

    def size_class(self, product):
        for i, (name, mx) in enumerate(self.size_classes):
            if mx is None or product.longest_cm <= mx:
                return i, name
        return len(self.size_classes) - 1, self.size_classes[-1][0]

    def check_pair(self, a, b):
        """Return a list of violated rule messages (empty = compatible)."""
        r, bad = self.pair, []
        if a.category == b.category and not r.get("allow_same_category", False):
            bad.append("same category")
        for pa, pb in r.get("forbidden_category_pairs", []):
            if (_match(a.category, [pa]) and _match(b.category, [pb])) or (_match(a.category, [pb]) and _match(b.category, [pa])):
                bad.append(f"forbidden category pair {pa} + {pb}")
        ta, tb = self.type_of(a.category), self.type_of(b.category)
        for x, y in r.get("forbidden_type_pairs", []):
            if {ta, tb} == {x, y} or (x == y and ta == tb == x):
                bad.append(f"forbidden type pair {x} + {y}")
        gap = abs(self.size_class(a)[0] - self.size_class(b)[0])
        if gap > r.get("max_size_class_gap", 99):
            bad.append(f"size classes differ by {gap}")
        hi, lo = max(a.price, b.price), min(a.price, b.price)
        if lo > 0 and float(hi / lo) > r.get("max_price_ratio", 1e9):
            bad.append(f"price ratio {float(hi / lo):.1f} too high")
        ratio = r.get("accessory_max_volume_ratio_to_main")
        if ratio is not None and {ta, tb} == {"main", "accessory"}:
            main, acc = (a, b) if ta == "main" else (b, a)
            if acc.volume_cm3 > ratio * main.volume_cm3:
                bad.append("accessory is larger than the main item")
        return bad

    def check_bundle(self, items):
        r, bad = self.bundle, []
        if not r["min_items"] <= len(items) <= r["max_items"]:
            bad.append("item count out of range")
        if sum(i.weight_g for i in items) > r["max_weight_g"]:
            bad.append("total weight over limit")
        if sum(i.volume_cm3 for i in items) > r["max_volume_cm3"]:
            bad.append("total volume over limit")
        if max(i.longest_cm for i in items) > r["max_longest_cm"]:
            bad.append("an item is longer than the box limit")
        mains = sum(1 for i in items if self.type_of(i.category) == "main")
        if mains > r.get("max_main_items", 99):
            bad.append("too many main items")
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                bad.extend(self.check_pair(a, b))
        return bad

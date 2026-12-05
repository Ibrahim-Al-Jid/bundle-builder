"""Loading and cleaning. Olist raw CSVs -> clean catalog + baskets; generic CSV loaders."""
import csv
import json
import os
import statistics
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation

from .models import Product, money

CATALOG_COLS = ["product_id", "category", "price", "weight_g", "length_cm", "height_cm", "width_cm", "units_sold", "n_orders"]
BASKET_COLS = ["order_id", "product_id", "quantity", "customer_state"]
RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "translation": "product_category_name_translation.csv",
    "customers": "olist_customers_dataset.csv",
}


def _rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def _num(s):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def prepare_olist(raw_dir, out_dir, statuses=("delivered",)):
    """Clean the Olist CSVs. Writes catalog.csv, baskets.csv, cleaning_report.json. Returns the report."""
    for name in RAW_FILES.values():
        if not os.path.exists(os.path.join(raw_dir, name)):
            raise FileNotFoundError(f"{name} not found in {raw_dir}; run scripts/download_data.sh")
    p = lambda k: os.path.join(raw_dir, RAW_FILES[k])
    rep = {"statuses_kept": list(statuses)}

    cust_state = {r["customer_id"]: r["customer_state"] for r in _rows(p("customers"))}
    order_state, n_orders_all = {}, 0
    for r in _rows(p("orders")):
        n_orders_all += 1
        if r["order_status"] in statuses:
            order_state[r["order_id"]] = cust_state.get(r["customer_id"], "")
    rep["orders_total"] = n_orders_all
    rep["orders_kept_by_status"] = len(order_state)

    trans = {r["product_category_name"]: r["product_category_name_english"] for r in _rows(p("translation"))}
    products, drop = {}, Counter()
    for r in _rows(p("products")):
        cat = (r["product_category_name"] or "").strip()
        w, l, h, wd = (_num(r[k]) for k in ("product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"))
        if not cat:
            drop["no_category"] += 1
        elif None in (w, l, h, wd):
            drop["missing_weight_or_dimensions"] += 1
        elif min(w, l, h, wd) <= 0:
            drop["zero_weight_or_dimension"] += 1
        else:
            products[r["product_id"]] = dict(category=trans.get(cat, cat), weight_g=w, length_cm=l, height_cm=h, width_cm=wd)
    rep["products_dropped"] = dict(drop)
    rep["products_clean"] = len(products)
    rep["categories_untranslated"] = sorted({c for c in (r["product_category_name"] for r in _rows(p("products"))) if c and c not in trans})

    prices, qty = defaultdict(list), defaultdict(Counter)
    item_rows = item_drop = 0
    for r in _rows(p("items")):
        item_rows += 1
        oid, pid = r["order_id"], r["product_id"]
        price = _num(r["price"])
        if oid not in order_state:
            item_drop += 1
        elif pid not in products or price is None or price <= 0:
            item_drop += 1
        else:
            prices[pid].append(Decimal(r["price"]))
            qty[oid][pid] += 1
    rep["order_items_total"] = item_rows
    rep["order_items_dropped"] = item_drop

    n_orders, units = Counter(), Counter()
    for oid, c in qty.items():
        for pid, q in c.items():
            n_orders[pid] += 1
            units[pid] += q
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "catalog.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(CATALOG_COLS)
        for pid in sorted(prices):
            d = products[pid]
            w.writerow([pid, d["category"], money(statistics.median(prices[pid])), d["weight_g"], d["length_cm"], d["height_cm"], d["width_cm"], units[pid], n_orders[pid]])
    with open(os.path.join(out_dir, "baskets.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(BASKET_COLS)
        for oid in sorted(qty):
            for pid, q in sorted(qty[oid].items()):
                w.writerow([oid, pid, q, order_state[oid]])
    rep["catalog_products"] = len(prices)
    rep["baskets_orders"] = len(qty)
    rep["baskets_orders_with_2plus_distinct_products"] = sum(1 for c in qty.values() if len(c) > 1)
    rep["price_rule"] = "product price = median unit price over its order lines in kept orders"
    with open(os.path.join(out_dir, "cleaning_report.json"), "w") as f:
        json.dump(rep, f, indent=2)
    return rep


def _need(path, cols, header):
    miss = [c for c in cols if c not in header]
    if miss:
        raise ValueError(f"{path}: missing column(s) {', '.join(miss)}")


def load_catalog(path):
    """Generic catalog CSV. Required: product_id, category, price, weight_g, length_cm, height_cm, width_cm.
    Optional: units_sold, n_orders. Invalid rows are skipped and counted."""
    out, skipped = {}, 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        _need(path, CATALOG_COLS[:7], rd.fieldnames or [])
        for r in rd:
            try:
                price = Decimal(r["price"])
                nums = [float(r[k]) for k in ("weight_g", "length_cm", "height_cm", "width_cm")]
                if price <= 0 or min(nums) <= 0 or not r["category"].strip() or not r["product_id"].strip():
                    raise ValueError
                out[r["product_id"]] = Product(r["product_id"], r["category"].strip(), money(price), *nums,
                                               int(float(r.get("units_sold") or 0)), int(float(r.get("n_orders") or 0)))
            except (ValueError, InvalidOperation, KeyError):
                skipped += 1
    return out, skipped


def load_baskets(path):
    """Generic baskets CSV. Required: order_id, product_id. Optional: quantity, customer_state.
    Returns (orders: {order_id: {product_id: qty}}, states: {order_id: state})."""
    orders, states = defaultdict(dict), {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        _need(path, ["order_id", "product_id"], rd.fieldnames or [])
        for r in rd:
            q = int(float(r.get("quantity") or 1))
            orders[r["order_id"]][r["product_id"]] = orders[r["order_id"]].get(r["product_id"], 0) + q
            if r.get("customer_state"):
                states[r["order_id"]] = r["customer_state"]
    return dict(orders), states

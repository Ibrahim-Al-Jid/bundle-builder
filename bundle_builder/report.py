"""Outputs: CSV table, JSON, and a readable self-contained HTML page."""
import csv
import json
from html import escape

TABLE_COLS = ["priority", "id", "evidence_tier", "categories", "product_ids", "sum_of_item_prices", "bundle_price",
              "customer_saving", "saving_pct", "evidence_orders", "category_cobuy_orders", "product_cobuy_orders", "priority_score", "who_it_serves"]


def rows(bundles):
    for b in bundles:
        d = b.to_dict()
        yield {"priority": d["priority"], "id": d["id"], "evidence_tier": d["evidence_tier"],
               "categories": " + ".join(b.categories), "product_ids": " + ".join(i["product_id"] for i in d["items"]),
               "sum_of_item_prices": d["sum_of_item_prices"], "bundle_price": d["bundle_price"],
               "customer_saving": d["customer_saving"], "saving_pct": d["saving_pct"], "evidence_orders": d["evidence_orders"],
               "category_cobuy_orders": d["category_cobuy_orders"], "product_cobuy_orders": d["product_cobuy_orders"],
               "priority_score": d["priority_score"], "who_it_serves": d["audience"]["text"]}


def write_csv(bundles, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, TABLE_COLS)
        w.writeheader()
        w.writerows(rows(bundles))


def write_json(bundles, path, summary=None):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary or {}, "bundles": [b.to_dict() for b in bundles]}, f, indent=2)


def text_table(bundles):
    head = ["#", "tier", "items (category)", "sum", "bundle", "saving", "save%", "evidence orders"]
    data = [[str(b.priority), b.tier, " + ".join(b.categories), str(b.sum_price), str(b.bundle_price), str(b.saving),
             f"{b.saving_pct}%", str(b.evidence_orders)] for b in bundles]
    widths = [max(len(r[i]) for r in [head] + data) for i in range(len(head))]
    line = lambda r: "  ".join(c.ljust(widths[i]) for i, c in enumerate(r))
    return "\n".join([line(head), line(["-" * w for w in widths])] + [line(r) for r in data])


def explain_text(b):
    d = b.to_dict()
    out = [f"{d['id']}  priority {d['priority']}  evidence: {d['evidence_tier']}",
           f"  sum of item prices {d['sum_of_item_prices']}  bundle price {d['bundle_price']}  customer saving {d['customer_saving']} ({d['saving_pct']}%, {d['discount_pct']}% off)",
           f"  priority score {d['priority_score']} = {d['evidence_orders']} evidence orders x bundle price ({'orders holding two or more of these exact products' if d['evidence_tier']=='direct' else 'orders that mixed these categories'})",
           f"  who it serves: {d['audience']['text']}", "  items:"]
    for it, r in zip(d["items"], d["item_reasons"]):
        out.append(f"    - {it['product_id']} ({it['category']}, {it['price']})")
        out.extend(f"        * {w}" for w in r["why"])
    out.append("  rules applied: " + "; ".join(d["rules_applied"]))
    return "\n".join(out)


CSS = """body{font:15px/1.5 system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#1b1f23}
h1{margin-bottom:.2rem}table{border-collapse:collapse;width:100%;margin:1rem 0}th,td{border-bottom:1px solid #ddd;padding:.4rem .5rem;text-align:left;font-size:14px}
th{background:#f3f4f6}td.n,th.n{text-align:right}.card{border:1px solid #d0d7de;border-radius:8px;padding:1rem;margin:1rem 0}
.tag{display:inline-block;padding:0 .5rem;border-radius:10px;font-size:12px;background:#e7f0ff}.tag.category{background:#fff3d6}
.muted{color:#57606a}ul{margin:.2rem 0 .6rem}code{font-size:12px}"""


def render_bundles(bundles):
    h = ["<h2>Bundles, in priority order</h2><table><tr><th>#</th><th>Items</th><th>Evidence</th><th class=n>Sum of prices</th>"
         "<th class=n>Bundle price</th><th class=n>Saving</th><th class=n>Evidence orders</th></tr>"]
    for b in bundles:
        h.append(f"<tr><td><a href='#{b.id}'>{b.priority}</a></td><td>{escape(' + '.join(b.categories))}</td>"
                 f"<td><span class='tag {b.tier}'>{b.tier}</span></td><td class=n>{b.sum_price}</td><td class=n>{b.bundle_price}</td>"
                 f"<td class=n>{b.saving} ({b.saving_pct}%)</td><td class=n>{b.evidence_orders}</td></tr>")
    h.append("</table>")
    for b in bundles:
        d = b.to_dict()
        h.append(f"<div class=card id={b.id}><h3>#{b.priority} {escape(' + '.join(b.categories))} <span class='tag {b.tier}'>{b.tier}</span></h3>")
        h.append(f"<p><b>Sum of item prices</b> {d['sum_of_item_prices']} &middot; <b>bundle price</b> {d['bundle_price']} &middot; "
                 f"<b>customer saves</b> {d['customer_saving']} ({d['saving_pct']}%, {d['discount_pct']}% off)</p>")
        h.append(f"<p><b>Who it serves.</b> {escape(d['audience']['text'])}</p>")
        h.append("<p><b>Why each item is in it</b></p><ul>")
        for it, r in zip(d["items"], d["item_reasons"]):
            h.append(f"<li><code>{escape(it['product_id'])}</code> {escape(it['category'])}, price {it['price']}<ul>"
                     + "".join(f"<li>{escape(w)}</li>" for w in r["why"]) + "</ul></li>")
        h.append("</ul>")
        h.append(f"<p class=muted><b>Priority</b> {d['priority_score']} = {d['evidence_orders']} evidence orders x bundle price. "
                 f"Evidence orders are the orders that hold two or more of these exact products when the tier is direct, otherwise the orders that mixed the bundle's categories. "
                 f"Exact-product orders: {d['product_cobuy_orders']}; category orders: {d['category_cobuy_orders']}.<br>Rules: {escape('; '.join(d['rules_applied']))}</p></div>")
    return "".join(h)


def render_summary(summary):
    if not summary:
        return ""
    items = "".join(f"<li>{escape(str(k))}: <b>{escape(str(v))}</b></li>" for k, v in summary.items())
    return f"<ul>{items}</ul>"


def render_page(bundles, summary=None, title="Bundle Builder", extra=""):
    return (f"<!doctype html><html><head><meta charset=utf-8><title>{escape(title)}</title><style>{CSS}</style></head><body>"
            f"<h1>{escape(title)}</h1><p class=muted>Every number on this page is computed from the order data and the rules file.</p>"
            f"{extra}<div id=out>{render_summary(summary)}{render_bundles(bundles)}</div></body></html>")


def write_html(bundles, path, summary=None):
    with open(path, "w", encoding="utf-8") as f:
        f.write(render_page(bundles, summary))

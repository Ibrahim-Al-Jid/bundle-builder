"""Command line: prepare, build, inspect, serve."""
import argparse
import copy
import json
import os
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import report
from .cooccur import CoPurchase
from .data import load_baskets, load_catalog, prepare_olist
from .generate import build_bundles
from .rules import Rules

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RULES = os.path.join(ROOT, "rules", "default_rules.json")


def run(catalog_path, baskets_path, rules):
    catalog, skipped = load_catalog(catalog_path)
    orders, states = load_baskets(baskets_path)
    cop = CoPurchase(orders, catalog, states)
    bundles = build_bundles(catalog, cop, rules)
    summary = {
        "products in catalog": len(catalog), "catalog rows skipped as invalid": skipped,
        "orders analysed": cop.n_orders, "orders with 2+ distinct products": cop.n_multi,
        "product pairs bought together at least once": len(cop.pair_n),
        "bundles produced": len(bundles),
        "bundles backed by direct product co-purchase": sum(1 for b in bundles if b.tier == "direct"),
        "bundles backed by category co-purchase": sum(1 for b in bundles if b.tier == "category"),
    }
    return bundles, summary


def _paths(args):
    return os.path.join(args.data, "catalog.csv"), os.path.join(args.data, "baskets.csv")


def cmd_prepare(args):
    rep = prepare_olist(args.raw, args.out)
    print(json.dumps(rep, indent=2))


def cmd_build(args):
    cat, bas = (args.catalog, args.baskets) if args.catalog else _paths(args)
    rules = Rules.load(args.rules)
    bundles, summary = run(cat, bas, rules)
    os.makedirs(args.out, exist_ok=True)
    report.write_csv(bundles, os.path.join(args.out, "bundles.csv"))
    report.write_json(bundles, os.path.join(args.out, "bundles.json"), summary)
    report.write_html(bundles, os.path.join(args.out, "bundles.html"), summary)
    print(report.text_table(bundles))
    print(f"\nWrote bundles.csv, bundles.json, bundles.html to {args.out}")


def cmd_findings(args):
    from .analysis import dump, findings
    cat, bas = (args.catalog, args.baskets) if args.catalog else _paths(args)
    catalog, _ = load_catalog(cat)
    orders, states = load_baskets(bas)
    data = findings(catalog, CoPurchase(orders, catalog, states), orders, Rules.load(args.rules))
    if args.out:
        dump(args.out, data)
    print(json.dumps(data, indent=2))


def cmd_inspect(args):
    cat, bas = (args.catalog, args.baskets) if args.catalog else _paths(args)
    bundles, _ = run(cat, bas, Rules.load(args.rules))
    wanted = [b for b in bundles if args.bundle.upper() in (b.id, str(b.priority))]
    if not wanted:
        sys.exit(f"no bundle {args.bundle}; ids run B001..B{len(bundles):03d}")
    print(report.explain_text(wanted[0]))


FORM = """<div class=card><b>Load a catalog</b><p class=muted>Leave files empty to use the data the server started with.</p>
<p>Catalog CSV <input type=file id=cat> Baskets CSV <input type=file id=bas></p>
<p>Rules (JSON, edit and rebuild)<br><textarea id=rules rows=14 style="width:100%;font:12px monospace">__RULES__</textarea></p>
<button onclick="go()">Build bundles</button> <span id=msg class=muted></span></div>
<script>
async function txt(el){const f=document.getElementById(el).files[0];return f?await f.text():null}
async function go(){const m=document.getElementById('msg');m.textContent='working...';
 const body={rules:document.getElementById('rules').value,catalog_csv:await txt('cat'),baskets_csv:await txt('bas')};
 const r=await fetch('/api/build',{method:'POST',body:JSON.stringify(body)});const t=await r.text();
 if(r.ok){document.getElementById('out').innerHTML=t;m.textContent='done'}else{m.textContent='error: '+t}}
</script>"""


def make_handler(state):
    class H(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            b = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path not in ("/", "/index.html"):
                return self._send(404, "not found", "text/plain")
            bundles, summary = run(state["catalog"], state["baskets"], Rules(state["rules"]))
            from html import escape
            form = FORM.replace("__RULES__", escape(json.dumps(state["rules"], indent=2)))
            self._send(200, report.render_page(bundles, summary, extra=form))

        def do_POST(self):
            if self.path != "/api/build":
                return self._send(404, "not found", "text/plain")
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                rules = Rules(json.loads(req["rules"])) if req.get("rules") else Rules(state["rules"])
                cat, bas = state["catalog"], state["baskets"]
                with tempfile.TemporaryDirectory() as d:
                    if req.get("catalog_csv"):
                        cat = os.path.join(d, "c.csv")
                        open(cat, "w", encoding="utf-8").write(req["catalog_csv"])
                    if req.get("baskets_csv"):
                        bas = os.path.join(d, "b.csv")
                        open(bas, "w", encoding="utf-8").write(req["baskets_csv"])
                    bundles, summary = run(cat, bas, rules)
                self._send(200, report.render_summary(summary) + report.render_bundles(bundles))
            except (ValueError, KeyError, OSError) as e:
                self._send(400, f"{type(e).__name__}: {e}", "text/plain")

        def log_message(self, *a):
            pass
    return H


def cmd_serve(args):
    cat, bas = (args.catalog, args.baskets) if args.catalog else _paths(args)
    with open(args.rules) as f:
        rules = json.load(f)
    Rules(copy.deepcopy(rules))  # validate before serving
    srv = ThreadingHTTPServer((args.host, args.port), make_handler({"catalog": cat, "baskets": bas, "rules": rules}))
    print(f"Serving on http://{args.host}:{args.port}  (Ctrl-C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bundle-builder", description="Build ready-to-sell bundles from a catalog and order history.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--data", default="data/processed", help="folder with catalog.csv and baskets.csv")
        p.add_argument("--catalog", help="catalog CSV (overrides --data)")
        p.add_argument("--baskets", help="baskets CSV (overrides --data)")
        p.add_argument("--rules", default=DEFAULT_RULES, help="compatibility rules JSON")

    p = sub.add_parser("prepare", help="clean the raw Olist CSVs into catalog.csv and baskets.csv")
    p.add_argument("--raw", default="data/raw")
    p.add_argument("--out", default="data/processed")
    p.set_defaults(fn=cmd_prepare)
    p = sub.add_parser("build", help="build bundles and write CSV, JSON and HTML")
    common(p)
    p.add_argument("--out", default="output")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("findings", help="print facts about the data (basket sizes, rule rejections, top pairs)")
    common(p)
    p.add_argument("--out", help="also write the numbers to this JSON file")
    p.set_defaults(fn=cmd_findings)
    p = sub.add_parser("inspect", help="print the full reasoning for one bundle (B001 or its rank)")
    common(p)
    p.add_argument("bundle")
    p.set_defaults(fn=cmd_inspect)
    p = sub.add_parser("serve", help="local web page to load a catalog and inspect bundles")
    common(p)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(fn=cmd_serve)
    args = ap.parse_args(argv)
    try:
        args.fn(args)
    except (FileNotFoundError, ValueError) as e:
        sys.exit(f"error: {e}")

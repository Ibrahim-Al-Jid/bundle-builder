import csv
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.request
from contextlib import redirect_stdout
from http.server import ThreadingHTTPServer

from bundle_builder import cli
from tests.helpers import RULES
from tests.test_generate import CAT, ORDERS


def write_fixture(d):
    with open(f"{d}/catalog.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "category", "price", "weight_g", "length_cm", "height_cm", "width_cm"])
        for p in CAT.values():
            w.writerow([p.product_id, p.category, p.price, p.weight_g, p.length_cm, p.height_cm, p.width_cm])
    with open(f"{d}/baskets.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "product_id", "quantity"])
        for o, items in ORDERS.items():
            for p, q in items.items():
                w.writerow([o, p, q])
    rules = json.loads(json.dumps(RULES))
    rules["pair_rules"]["max_price_ratio"] = 30.0
    with open(f"{d}/rules.json", "w") as f:
        json.dump(rules, f)


class CliTest(unittest.TestCase):
    def test_build_writes_three_files(self):
        with tempfile.TemporaryDirectory() as d:
            write_fixture(d)
            with redirect_stdout(io.StringIO()) as out:
                cli.main(["build", "--data", d, "--rules", f"{d}/rules.json", "--out", f"{d}/out"])
            for name in ("bundles.csv", "bundles.json", "bundles.html"):
                self.assertTrue(os.path.getsize(f"{d}/out/{name}") > 0)
            data = json.load(open(f"{d}/out/bundles.json"))
            self.assertEqual(data["summary"]["bundles produced"], len(data["bundles"]))
            rows = list(csv.DictReader(open(f"{d}/out/bundles.csv")))
            self.assertEqual([r["priority"] for r in rows], [str(i) for i in range(1, len(rows) + 1)])
            self.assertIn("bundle", out.getvalue())

    def test_inspect_and_bad_bundle(self):
        with tempfile.TemporaryDirectory() as d:
            write_fixture(d)
            with redirect_stdout(io.StringIO()) as out:
                cli.main(["inspect", "1", "--data", d, "--rules", f"{d}/rules.json"])
            self.assertIn("who it serves", out.getvalue())
            with self.assertRaises(SystemExit):
                cli.main(["inspect", "B999", "--data", d, "--rules", f"{d}/rules.json"])

    def test_missing_data_is_a_clean_error(self):
        with self.assertRaises(SystemExit):
            cli.main(["build", "--data", "/nonexistent"])

    def test_web_page_and_api(self):
        with tempfile.TemporaryDirectory() as d:
            write_fixture(d)
            state = {"catalog": f"{d}/catalog.csv", "baskets": f"{d}/baskets.csv", "rules": json.load(open(f"{d}/rules.json"))}
            srv = ThreadingHTTPServer(("127.0.0.1", 0), cli.make_handler(state))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            try:
                page = urllib.request.urlopen(base + "/").read().decode()
                self.assertIn("Bundles, in priority order", page)
                req = urllib.request.Request(base + "/api/build", data=json.dumps({"catalog_csv": open(f"{d}/catalog.csv").read(), "baskets_csv": open(f"{d}/baskets.csv").read()}).encode())
                self.assertIn("Why each item is in it", urllib.request.urlopen(req).read().decode())
                bad = urllib.request.Request(base + "/api/build", data=b'{"rules": "{nope"}')
                with self.assertRaises(urllib.error.HTTPError) as e:
                    urllib.request.urlopen(bad)
                self.assertEqual(e.exception.code, 400)
            finally:
                srv.shutdown()


if __name__ == "__main__":
    unittest.main()

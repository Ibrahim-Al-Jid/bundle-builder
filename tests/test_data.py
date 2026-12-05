import csv
import os
import tempfile
import unittest

from bundle_builder.data import load_baskets, load_catalog, prepare_olist


def write(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


class PrepareTest(unittest.TestCase):
    def test_cleaning(self):
        with tempfile.TemporaryDirectory() as d:
            raw, out = os.path.join(d, "raw"), os.path.join(d, "out")
            os.makedirs(raw)
            write(f"{raw}/olist_orders_dataset.csv", ["order_id", "customer_id", "order_status"],
                  [["o1", "c1", "delivered"], ["o2", "c2", "canceled"], ["o3", "c1", "delivered"]])
            write(f"{raw}/olist_customers_dataset.csv", ["customer_id", "customer_state"], [["c1", "SP"], ["c2", "RJ"]])
            write(f"{raw}/product_category_name_translation.csv", ["product_category_name", "product_category_name_english"], [["brinquedos", "toys"]])
            hdr = ["product_id", "product_category_name", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
            write(f"{raw}/olist_products_dataset.csv", hdr, [["p1", "brinquedos", "100", "10", "10", "10"], ["p2", "", "100", "10", "10", "10"],
                                                           ["p3", "brinquedos", "0", "10", "10", "10"], ["p4", "brinquedos", "", "", "", ""]])
            write(f"{raw}/olist_order_items_dataset.csv", ["order_id", "order_item_id", "product_id", "price"],
                  [["o1", "1", "p1", "10.00"], ["o1", "2", "p1", "12.00"], ["o1", "3", "p2", "5"], ["o2", "1", "p1", "99"], ["o3", "1", "p1", "20.00"]])
            rep = prepare_olist(raw, out)
            self.assertEqual(rep["products_clean"], 1)
            self.assertEqual(rep["products_dropped"], {"no_category": 1, "zero_weight_or_dimension": 1, "missing_weight_or_dimensions": 1})
            cat, skipped = load_catalog(f"{out}/catalog.csv")
            self.assertEqual(skipped, 0)
            self.assertEqual(str(cat["p1"].price), "12.00")  # median of 10, 12, 20
            self.assertEqual(cat["p1"].category, "toys")
            self.assertEqual(cat["p1"].units_sold, 3)
            self.assertEqual(cat["p1"].n_orders, 2)
            orders, states = load_baskets(f"{out}/baskets.csv")
            self.assertEqual(orders, {"o1": {"p1": 2}, "o3": {"p1": 1}})  # canceled o2 and bad product p2 are out
            self.assertEqual(states["o1"], "SP")


class LoaderTest(unittest.TestCase):
    def test_missing_columns_and_bad_rows(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.csv")
            write(p, ["product_id", "category"], [["a", "x"]])
            with self.assertRaises(ValueError):
                load_catalog(p)
            write(p, ["product_id", "category", "price", "weight_g", "length_cm", "height_cm", "width_cm"],
                  [["a", "x", "5", "1", "1", "1", "1"], ["b", "x", "-5", "1", "1", "1", "1"], ["c", "x", "abc", "1", "1", "1", "1"]])
            cat, skipped = load_catalog(p)
            self.assertEqual((list(cat), skipped), (["a"], 2))


if __name__ == "__main__":
    unittest.main()

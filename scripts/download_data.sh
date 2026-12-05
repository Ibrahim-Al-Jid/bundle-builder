#!/usr/bin/env sh
# Download the five Olist CSVs this project uses into data/raw/ (about 45 MB, free, no key).
set -e
BASE=https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets
mkdir -p "$(dirname "$0")/../data/raw"
cd "$(dirname "$0")/../data/raw"
for f in olist_orders_dataset olist_order_items_dataset olist_products_dataset olist_customers_dataset product_category_name_translation; do
  [ -f "$f.csv" ] || curl -fsSL -O "$BASE/$f.csv"
done
echo "done: $(pwd)"

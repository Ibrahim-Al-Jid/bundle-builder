# Bundle Builder

Bundle Builder reads a product catalog and an order history and proposes ready-to-sell bundles.
You declare which products may go together (size, type, box capacity, what fits what). The tool only
proposes a bundle when real customers already bought those things in the same order.

Each bundle comes with:

- who it serves
- why each item is in it
- the sum of the individual prices
- the proposed bundle price
- the customer saving
- a priority order

You get a table (CSV), a JSON file, and a readable web page.

It uses real data only: the public Olist Brazilian e-commerce orders. No paid service, no API key, no
packages to install beyond Python 3.9+.

![Output page](docs/screenshot.png)

## Try it in five minutes

```sh
git clone https://github.com/Ibrahim-Al-Jid/bundle-builder
cd bundle-builder
scripts/download_data.sh                # about 45 MB of Olist CSVs into data/raw/
python3 -m bundle_builder prepare       # clean them into data/processed/
python3 -m bundle_builder build         # table on screen, files in output/
python3 -m bundle_builder inspect B001  # full reasoning for one bundle
python3 -m bundle_builder serve         # web page at http://127.0.0.1:8000
```

Open `output/bundles.html` for the readable page. Ready-made results are already in `demo/`.

Run the tests with `python3 -m unittest discover -s tests -t .` (the real-data tests are skipped
until you have run `prepare`).

## What the data looked like

Short version, details in [docs/findings.md](docs/findings.md):

- 97 of 100 orders hold a single product. Only 3,141 of 95,139 usable orders have two or more.
- Three out of four of those multi-product orders are two products of the same category (two towels, two cables).
- 59% of products were sold in exactly one order, so almost no product pair repeats.
- 610 products had no category and a few had zero or missing size, so they were dropped. The raw files have no quantity column and two categories have no English name.

## What it found

With the default rules the tool produces 10 bundles: 4 backed by products that were actually bought
together, 6 backed by category pairs that show up together more than chance (lift above 1.5).
Savings are 8% for pairs and 12% for triples. The strongest cross-category signals are baby + toys
+ cool_stuff (46 orders) and home_confort + bed_bath_table (29 orders for one exact product pair).

A second rules file, `rules/multipack_rules.json`, allows two products from the same category and
fills the 40-bundle cap. Most real demand in this data is of that kind.

## How it works

1. **prepare** keeps delivered orders, drops products with no category or no size, translates category names, sets each product's price to the median price it sold at, and writes `catalog.csv` and `baskets.csv`.
2. **co-purchase** counts, from the baskets, how often products and categories share an order, and computes lift over multi-product orders.
3. **rules** (your JSON file) decide which pairs and which bundles are allowed.
4. **generate** seeds bundles from pairs with order evidence, adds a third item if every pair still has evidence and passes the rules, prices the bundle, and ranks it.

Evidence tiers:

- `direct`: every pair of items was bought together in at least `min_pair_orders` orders.
- `category`: the categories show up together in at least `min_category_pair_orders` orders with lift of at least `min_lift`. The specific products are the best sellers of their category that pass the rules. They were not bought together themselves, and the page says so.

Price: `bundle price = sum of prices x (1 - discount)`, rounded to cents. The discount per item count is
set in the rules file. It is your decision, not something learned: Olist has no cost or margin data.

Priority score: `evidence orders x bundle price`, where evidence orders are the orders holding two or
more of the exact products (direct) or the orders that mixed the bundle's categories (category).

## Using your own catalog

Two CSVs, any shop:

| file | required columns | optional |
| --- | --- | --- |
| catalog | `product_id, category, price, weight_g, length_cm, height_cm, width_cm` | `units_sold, n_orders` |
| baskets | `order_id, product_id` | `quantity, customer_state` |

```sh
python3 -m bundle_builder build --catalog my_catalog.csv --baskets my_orders.csv --rules my_rules.json
```

The web page (`serve`) also takes these two files through its upload boxes and lets you edit the rules
and rebuild. Rules are explained in [docs/rules.md](docs/rules.md).

## Folder map

```
bundle_builder/   the package
  data.py           load and clean (Olist and generic CSVs)
  cooccur.py        co-purchase counts, lift, customer states
  rules.py          compatibility rules engine
  pricing.py        bundle price maths (Decimal)
  generate.py       bundle generation, reasoning, ranking
  report.py         CSV, JSON, HTML, text output
  analysis.py       facts about the data (used by `findings`)
  cli.py            prepare, build, inspect, findings, serve
rules/            default_rules.json, multipack_rules.json
scripts/          download_data.sh
tests/            unit tests, CLI/web tests, real-data checks
demo/             real output: default and multipack bundles, cleaning report, findings
docs/             findings.md (what the data showed), rules.md, screenshot
data/             raw/ and processed/ are created locally and not committed
```

## Limits

- About 3% of orders can serve as evidence. Many bundles rest on a handful of orders. The evidence order count is shown on every bundle so you can judge.
- Co-purchase is not proof that a discount will make people buy. Nothing here tests that.
- Prices are Brazilian reais from 2016 to 2018. The median over a product's order lines is used because prices vary by seller and date.
- Category names with typos in the source (for example `costruction_tools_garden`) are kept as they are.

Data: the public Olist sample at https://github.com/olist/work-at-olist-data. Code: MIT, see LICENSE.

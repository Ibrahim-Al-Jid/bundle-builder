# What the data actually showed

All numbers below are computed by `python3 -m bundle_builder findings` and `prepare` on the Olist
sample. The raw outputs are in `demo/findings.json` and `demo/cleaning_report.json`.

## What was messy

- Only delivered orders were kept: 96,478 of 99,441.
- 610 products had no category, 1 had missing weight or size, 4 had a zero. They were dropped (615 of 32,951). That removed 3,999 order lines from the 112,650 (this also counts lines of orders that were not delivered).
- There is no quantity column. A product repeated in an order appears as several lines. 6,852 lines are a repeat of the same product in an order, and they are counted as quantity.
- Two categories have no English name (`pc_gamer` and one kitchen category). Several category names have typos in the source (`costruction_tools_*`, `fashio_female_clothing`). They were kept as they are, and the rules use patterns that cover the typos.
- A product's price changes between sellers and dates, so each product gets the median price it sold at.
- Final clean data: 31,627 products in 73 categories and 95,139 orders.

## What the orders look like

- 91,998 orders (96.7%) hold one product. 3,141 (3.3%) hold two or more: 2,763 hold two, 289 hold three, 67 hold four, and 22 hold five to eight.
- 2,418 of those 3,141 (77%) are all one category: two products of the same kind.
- 18,714 products (59%) were sold in exactly one order. A pair of products can only repeat if both sell more than once.
- 3,942 product pairs were ever bought together. Only 201 were bought together in two or more orders. 192 of those 201 are same-category pairs.

## What this does to bundles

- With the default rules (no same-category pairs), 7 of the 201 repeat pairs survive the rules. Others are cut for size (1), price ratio (1) and an accessory bigger than its main item (1).
- Product-level evidence alone gives only a handful of bundles. So the tool adds a second tier: category pairs that appear together at least 5 times with lift of at least 1.5. 16 of 242 category pairs pass.
- Lift is computed over the 3,141 multi-product orders, not all orders. Over all orders every pair looks worse than random, because almost nobody buys more than one product.
- Raw counts mislead. The most common cross-category pair is bed_bath_table with furniture_decor (70 orders), but its lift is 0.64, which is below chance: both are just very big categories. The pairs that pass are smaller and tighter: baby + cool_stuff (20 orders, lift 5.4), baby + toys (19, lift 3.8), bed_bath_table + home_confort (43, lift 3.0), home_construction + furniture_decor (13, lift 2.8).
- Customers in these segments are mostly from SP, as is the whole base (42% of orders). MG over-indexes slightly for the baby, toys and cool_stuff bundle (15% vs 12% of all orders).

## Results

| rules | bundles | direct | category | notes |
| --- | --- | --- | --- | --- |
| `default_rules.json` | 10 | 4 | 6 | savings 8% (pairs) and 12% (triples) |
| `multipack_rules.json` | 40 (cap) | 30 | 10 | same-category pairs allowed |

Top bundle with the defaults: cool_stuff + toys + baby, sum of prices 326.89, bundle price 287.66,
saving 39.23 (12%), 46 orders in the data already mixed these categories. The best exact-product
evidence is a home_confort + bed_bath_table pair bought together in 29 orders (lift 48.7).

## What it does not show

- Most evidence is thin: many bundles rest on 2 to 6 orders. The page prints the order count so you can judge.
- Co-purchase is not demand for a discount. The 8% and 12% are set by the user, not learned: the data has no costs or margins.
- The dataset is a sample from 2016 to 2018, in Brazilian reais.

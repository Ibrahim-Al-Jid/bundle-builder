# Rules file

Rules are JSON. `rules/default_rules.json` is a complete example. Every value is your decision.
Category names accept `*` patterns (`food*`, `construction_*`).

| section | key | meaning |
| --- | --- | --- |
| `types` | type name -> category patterns | Groups categories into types such as main, accessory, consumable. Unlisted categories are `other`. |
| `size_classes` | `[name, max longest side in cm]` list | Size of a product is the class of its longest side. Last entry has `null`. |
| `pair_rules` | `allow_same_category` | Allow two products from one category (multipacks). Default false. |
| | `forbidden_category_pairs` | Pairs that never go together, such as food and car parts. |
| | `forbidden_type_pairs` | Same, by type. |
| | `max_size_class_gap` | Items may differ by at most this many size classes (what fits with what). |
| | `max_price_ratio` | Dearer item may cost at most this many times the cheaper one. |
| | `accessory_max_volume_ratio_to_main` | An accessory must be no bigger than this share of the main item's box volume. |
| `bundle_rules` | `min_items`, `max_items` | Bundle size. |
| | `max_weight_g`, `max_volume_cm3`, `max_longest_cm` | Capacity of the shipping box. |
| | `max_main_items` | At most this many items of type `main`. |
| `pricing` | `discount_pct_by_items` | Discount per item count. Needs an entry for every allowed size. |
| | `price_ending` | Optional, for example `0.90`: price drops to the nearest `x.90` at or below the computed price. |
| `selection` | `min_item_orders`, `min_item_price` | Ignore rarely sold and very cheap products. |
| | `min_pair_orders` | Orders needed for `direct` evidence. |
| | `min_category_pair_orders`, `min_lift` | Support and lift needed for `category` evidence. |
| | `candidates_per_category` | Best sellers considered per category. |
| | `max_bundles` | Cap on the output. |

A bad rules file stops the run with a message (for example a missing discount for a bundle size).

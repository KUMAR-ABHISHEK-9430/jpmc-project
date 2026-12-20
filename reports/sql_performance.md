# SQL performance check

Query: latest 12-month value proxy per customer, averaged by region.

| version | best of 3 (s) |
|---|---|
| naive (correlated max + full joins) | 0.191 |
| tuned (QUALIFY first, join small result) | 0.031 |

Results identical: True. Speed-up: 6.2x.

## EXPLAIN ANALYZE (tuned)

```
╭─ Summary ───────────╮
│ Total Time: 0.0380s │
╰─────────────────────╯
╭─ Projection ──────────────────────────────╮
│ Projections:                              │
│ __internal_decompress_string(#0), #1, #2  │
│ 8 rows                                0µs │
╰─────────────────────┬─────────────────────╯
╭─ Order By ──────────┴─────────────────────╮
│ Order By: region ASC                      │
│ 8 rows                                0µs │
╰─────────────────────┬─────────────────────╯
╭─ Projection ────────┴─────────────────────╮
│ Projections:                              │
│ __internal_compress_string_uinteger(#0),  │
│ #1, #2                                    │
│ 8 rows                                0µs │
╰─────────────────────┬─────────────────────╯
╭─ Projection ────────┴─────────────────────╮
│ Projections:                              │
│ __internal_decompress_string(#0), #1, #2  │
│ 8 rows                                0µs │
╰─────────────────────┬─────────────────────╯
╭─ Hash Group By ─────┴─────────────────────╮
│ Groups: #0                                │
│ Aggregates: avg(#1), count_star()         │
│ 8 rows                                0µs │
╰─────────────────────┬─────────────────────╯
╭─ Projection ────────┴─────────────────────╮
│ Projections: region, value_12m_proxy      │
│ 200,000 rows                          0µs │
╰─────────────────────┬─────────────────────╯
╭─ Projection ────────┴─────────────────────╮
│ Projections:                              │
│ #0,                                       │
│ __internal_compress_string_uinteger(#1)   │
│ 200,000 rows                       10.0ms │
╰─────────────────────┬─────────────────────╯
╭─ Hash Join ─────────┴─────────────────────╮
│ Join Type: INNER                          │
│ Conditions: customer_id = customer_id     │
│ 200,000 rows                          0µs │
╰─────────────────────┬─────────────────────╯
                      ├───────────────────────────────────────────╮
╭─ Hash Group By ─────┴─────────────────────╮  ╭─ Table Scan ─────┴──────────────────╮
│ Groups: #0                                │  │ Table: warehouse.main.stg_customers │
│ Aggregates: arg_max_nulls_last(#1, #2)    │  │ Type: Sequential Scan               │
│ 200,000 rows                       60.0ms │  │ Projections: customer_id, region    │
╰─────────────────────┒┎────────────────────╯  │ Row Groups Scanned: 2 / 2           │
╭─ Projection ────────┚┖────────────────────╮  │ 200,000 rows                    0µs │
│ Projections: customer_id, #[1.2], month   │  ╰─────────────────────────────────────╯
│ 3,186,587 rows                        0µs │
╰─────────────────────┒┎────────────────────╯
╭─ Table Scan ────────┚┖────────────────────╮
│ Table: warehouse.main.customer_value      │
│ Type: Sequential Scan                     │
│ Projections: customer_id, month,          │
│              value_12m_proxy              │
│ Dynamic Filters:                          │
│ optional: customer_id IN PRF(customer_id) │
│ Row Groups Scanned: 28 / 28               │
│ 3,186,587 rows                     20.0ms │
╰───────────────────────────────────────────╯
```

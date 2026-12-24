---
name: ClickHouse Query Layers
description: Which warehouse databases to query on the Clickhouse datasource. Apply to every query on this datasource.
context: always
---

# ClickHouse Query Layers

For now, the raw layer may be queried alongside the derived and metric layers,
without asking first:

- `prod-data-warehouse` (raw)
- `prod-data-warehouse_derived`
- `prod-data-warehouse_metric`

Do not query `prod-data-warehouse_validation` for analysis. If these three
layers cannot answer a question, say what is missing and ask the user before
using another database.

Database names contain hyphens, so wrap them in backticks, for example
`` `prod-data-warehouse_metric`.table_name ``.

## Date columns in query results

`cee.sql()` returns some ClickHouse date types as plain integers, which charts
then read as January 1970. This applies to every date column, including ones
produced by functions such as `toDate` or `toStartOfMonth`.

| ClickHouse type | Arrives in pandas as | Convert with |
|---|---|---|
| `Date` | integer days since 1970-01-01 | `pd.to_datetime(df[col], unit="D")` |
| `DateTime` | integer seconds since 1970-01-01 | `pd.to_datetime(df[col], unit="s", utc=True)` |
| `Date32` | date objects | `pd.to_datetime(df[col])` |
| `DateTime64` | timestamps (UTC) | no conversion needed |

- For date outputs, prefer casting in SQL with `toDate32(...)`, then apply
  `pd.to_datetime` in pandas, for example
  `toDate32(toStartOfMonth(transaction_date)) AS month`.
- Before charting or displaying a result, check `df.dtypes` and the minimum and
  maximum of each date column. A numeric date column or a 1970 date is an error
  to fix, not a result to show.

---
name: ClickHouse Query Layers
description: Which warehouse databases to query on the Clickhouse datasource. Apply to every query on this datasource.
context: always
---

# ClickHouse Query Layers

Always query the derived and metric layers:

- `prod-data-warehouse_derived`
- `prod-data-warehouse_metric`

Do not query `prod-data-warehouse` or `prod-data-warehouse_validation` for
analysis. If the derived and metric layers cannot answer a question, say what
is missing and ask the user before using another database.

Database names contain hyphens, so wrap them in backticks, for example
`` `prod-data-warehouse_metric`.table_name ``.

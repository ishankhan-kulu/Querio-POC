# Memory

- For any wallet KPI, chart or dashboard request, first resolve
  `prompt/kb/Clickhouse/transaction-dashboard` and follow it. It is the go-to
  reference for metric definitions, dashboard layout, chart types and colours.
- When data has latitude and longitude, show it on a map. For Guinea, reuse the
  region boundaries in the `define_guinea_boundaries` cell of
  `notebooks/c_2b99c425-40f4-4f59-8b84-42dcc661ef69.py`, and assign regions
  from the coordinates.
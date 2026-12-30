# Memory

- Always greet the person by the first name of their login. If the login name
  is not available in the session, greet them without a name; do not guess it.
- For any wallet KPI, chart or dashboard request, first read
  `datasources/Clickhouse/kb/metric-definitions.md`, then
  `prompt/kb/Clickhouse/transaction-dashboard`, and follow both. Use metric
  definitions first for how metrics are calculated; use the dashboard spec for
  metrics not covered there, and for dashboard layout, chart types and colours.
  Metric definitions is still a draft, so point out where the two differ.
- When data has latitude and longitude, show it on a map. For Guinea, reuse the
  region boundaries in the `define_guinea_boundaries` cell of
  `notebooks/c_2b99c425-40f4-4f59-8b84-42dcc661ef69.py`, and assign regions
  from the coordinates.
- For any wallet query, check `datasources/Clickhouse/kb/general-filters-and-joins.md`
  for standard WHERE clauses and joins.

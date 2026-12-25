---
name: user-activity
description: Analyse wallet user activity and locations (logins, transactions, top-ups, withdrawals, KYCs, onboardings) for individuals, agents, entrepreneurs and merchants. Use for /user-activity, activity by hour or activity maps.
---

# User Activity

1. Run `querio environment-context resolve --symbol prompt/kb/Clickhouse/user-activity`
   and use that query on the `Clickhouse` datasource. Do not rewrite it from
   memory. Follow the usage rules in its header comments.
2. Aggregate in an outer query around it, filtered to what the user asked for.
   It covers the current month and the previous two; say so if asked for more.
3. Show results in the notebook. Mask phone numbers unless the user needs them.
4. For maps, reuse the Guinea region boundaries described in workspace memory.
5. If no request follows the command, show daily activity by segment and type.

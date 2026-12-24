from code_execution_environment import App

app = App()


@app.cell(cell_id='sG3GSBWA', layout=(0, 0, 24, 4), hide_code=True)
def write_title():
    import code_execution_environment as cee
    import altair as alt
    from code_execution_environment._runtime._output.hypertext import Html as _Html
    _Html("""<style>.wallet-hero{padding:20px 24px;border-radius:14px;color:#fff;background:linear-gradient(120deg,#1e2a78,#5b2a9d 55%,#0f8b8d)}.wallet-hero .t{font-size:30px;font-weight:700}</style>
    <div class="wallet-hero"><div class="t">Transactions and wallets</div>
    <div>Mobile money activity, February 2025 to today. Amounts in GNF, dates by transaction date.</div>
    <div>Customer transactions exclude internal core movements and loyalty-point transfers. Fee revenue is commission in; commission paid is commission out.</div></div>""")

@app.cell(cell_id='QQfWBplY', hide=True)
def define_filters():
    customer_filter = """category_remark IN ('User Transaction', 'Agent to Non-Client')
        AND transaction_type NOT IN ('KL2P', 'P2KL')"""

@app.cell(cell_id='ZHsH0iYr', hide=True)
def load_year_comparison():
    year_comparison_df = cee.sql(f"""
    SELECT if(toYear(transaction_date) = toYear(today()), 'This year', 'Last year') AS period,
           count() AS transactions,
           sum(gross_amount) AS value_gnf,
           uniqExact(sender_serial) AS sending_wallets,
           sum(commission_in_amount) AS fee_revenue_gnf,
           sum(ifNull(commission_out_amount, 0)) AS commission_paid_gnf
    FROM `prod-data-warehouse_derived`.transaction_history
    WHERE {customer_filter}
      AND ((transaction_date >= toStartOfYear(today()) + INTERVAL 42 DAY AND transaction_date < today())
        OR (transaction_date >= toStartOfYear(today() - INTERVAL 1 YEAR) + INTERVAL 42 DAY
            AND transaction_date < today() - INTERVAL 1 YEAR))
    GROUP BY period ORDER BY period DESC
    """, datasource="Clickhouse", output=False)

@app.cell(cell_id='svM0Lz5O', layout=(0, 11, 24, 6), hide_code=True)
def show_headlines():
    from code_execution_environment._runtime._output.hypertext import Html
    _t = year_comparison_df.set_index("period")
    def _card(label, col, higher_is_good=True):
        cur, prev = float(_t.loc["This year", col]), float(_t.loc["Last year", col])
        val = f"{cur/1e12:,.2f}T" if cur >= 1e12 else f"{cur/1e9:,.1f}B" if cur >= 1e9 else f"{cur/1e6:,.2f}M" if cur >= 1e6 else f"{cur:,.0f}"
        tone = "good" if (cur >= prev) == higher_is_good else "bad"
        arrow = "&#9650;" if cur >= prev else "&#9660;"
        return f'<div class="c {tone}"><div>{label}</div><div class="v">{val}</div><div class="d">{arrow} {(cur/prev-1):+.0%} vs last year</div></div>'
    Html(f"""<style>.txn-kpi{{display:flex;flex-wrap:wrap;gap:12px}}.txn-kpi .c{{flex:1;min-width:160px;padding:16px;border:1px solid #8884;border-radius:12px}}.txn-kpi .good .d{{color:#12946a}}.txn-kpi .bad .d{{color:#d1443a}}.txn-kpi .v{{font-size:30px;font-weight:700}}.txn-kpi .d{{font-weight:600}}</style>
    <p><b>Year on year</b>: 12 February to yesterday, against the same dates last year. Green arrows are favourable, red need attention.</p>
    <div class="txn-kpi">{_card("Transactions","transactions")}{_card("Value (GNF)","value_gnf")}{_card("Sending wallets","sending_wallets")}{_card("Fee revenue (GNF)","fee_revenue_gnf")}{_card("Commission paid (GNF)","commission_paid_gnf", False)}</div>""")

@app.cell(cell_id='BVfvJwg_', layout=(0, 93, 24, 8))
def load_monthly_activity():
    monthly_activity_df = cee.sql(f"""
    SELECT toStartOfMonth(transaction_date) AS month,
           count() AS transactions,
           sum(gross_amount) AS value_gnf,
           uniqExact(sender_serial) AS sending_wallets,
           sum(commission_in_amount) AS fee_revenue_gnf,
           sum(ifNull(commission_out_amount, 0)) AS commission_paid_gnf
    FROM `prod-data-warehouse_derived`.transaction_history
    WHERE {customer_filter}
    GROUP BY month ORDER BY month
    """, datasource="Clickhouse", output=False)
    # The month arrives as days since 1970-01-01; convert it to a real date
    import pandas as _pd
    monthly_activity_df["month"] = _pd.to_datetime(monthly_activity_df["month"], unit="D")
    monthly_activity_df

@app.cell(cell_id='WscfTL2x', layout=(0, 23, 12, 8))
def plot_monthly_value():
    alt.Chart(monthly_activity_df).mark_bar().encode(
        x=alt.X("yearmonth(month):O", title=None), y=alt.Y("value_gnf:Q", title=None, axis=alt.Axis(format="~s")),
        color=alt.value("#2f6fed"), tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("value_gnf:Q", format=",.0f")],
    ).properties(title="Monthly transaction value (GNF); current month is partial")

@app.cell(cell_id='CLSzLpz-', hide=True)
def plot_monthly_count():
    alt.Chart(monthly_activity_df).mark_bar().encode(
        x=alt.X("yearmonth(month):O", title=None), y=alt.Y("transactions:Q", title=None, axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("transactions:Q", format=",.0f")],
    ).properties(title="Monthly customer transactions; current month is partial")

@app.cell(cell_id='WyO2GFEE', hide=True)
def plot_monthly_senders():
    alt.Chart(monthly_activity_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("sending_wallets:Q", title=None, axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("sending_wallets:Q", format=",.0f")],
    ).properties(title="Monthly sending wallets; current month is partial")

@app.cell(cell_id='nH3bltfX', hide=True)
def load_flow_mix():
    flow_mix_df = cee.sql(f"""
    WITH map('P','Individual','E','Entrepreneur','A','Agent','AFS','Foot soldier','SA','Super agent','KSA','Super agent (KSA)','B','Business','K','Platform','APU','Agent portal user') AS names
    SELECT concat(names[assumeNotNull(sender_user_type_abbr)], ' to ', names[assumeNotNull(receiver_user_type_abbr)]) AS flow,
           count() AS transactions,
           sum(gross_amount) AS value_gnf,
           quantile(0.5)(gross_amount) AS median_amount_gnf,
           sum(commission_in_amount) AS fee_revenue_gnf,
           sum(ifNull(commission_out_amount, 0)) AS commission_paid_gnf,
           fee_revenue_gnf - commission_paid_gnf AS net_fee_gnf
    FROM `prod-data-warehouse_derived`.transaction_history
    WHERE {customer_filter} AND toYear(transaction_date) = toYear(today())
    GROUP BY flow ORDER BY transactions DESC
    """, datasource="Clickhouse")

@app.cell(cell_id='8Oip3qnf', layout=(0, 31, 24, 11))
def plot_flow_shares():
    _m = flow_mix_df.copy()
    _m["Share of transactions"] = _m.transactions / _m.transactions.sum()
    _m["Share of value"] = _m.value_gnf / _m.value_gnf.sum()
    _top = set(_m.nlargest(7, "Share of transactions").flow) | set(_m.nlargest(7, "Share of value").flow)
    _l = _m[_m.flow.isin(_top)].melt("flow", ["Share of transactions", "Share of value"], "measure", "share")
    alt.Chart(_l).mark_bar().encode(
        y=alt.Y("flow:N", sort="-x", title=None), yOffset="measure:N",
        x=alt.X("share:Q", title=None, axis=alt.Axis(format="%")), color=alt.Color("measure:N", title=None, scale=alt.Scale(domain=['Share of transactions', 'Share of value'], range=['#2f6fed', '#e69500'])),
        tooltip=["flow", "measure", alt.Tooltip("share:Q", format=".1%")],
    ).properties(title="This year: what happens often is not what moves the money")

@app.cell(cell_id='fZ_dcBem', layout=(0, 42, 24, 11))
def plot_fee_economics():
    _m = flow_mix_df.assign(_size=flow_mix_df[["fee_revenue_gnf", "commission_paid_gnf"]].max(axis=1)).nlargest(10, "_size")
    _l = _m.melt("flow", ["fee_revenue_gnf", "commission_paid_gnf"], "measure", "gnf")
    _l["measure"] = _l.measure.map({"fee_revenue_gnf": "Fee revenue", "commission_paid_gnf": "Commission paid"})
    alt.Chart(_l).mark_bar().encode(
        y=alt.Y("flow:N", sort="-x", title=None), yOffset="measure:N",
        x=alt.X("gnf:Q", title="GNF", axis=alt.Axis(format="~s")), color=alt.Color("measure:N", title=None, scale=alt.Scale(domain=['Fee revenue', 'Commission paid'], range=['#12946a', '#d1443a'])),
        tooltip=["flow", "measure", alt.Tooltip("gnf:Q", format=",.0f")],
    ).properties(title="This year: which flows earn fees and which cost commission")

@app.cell(cell_id='XOyzoCAP', hide=True)
def load_decline_rates():
    decline_rates_df = cee.sql(f"""
    SELECT toStartOfMonth(d) AS month, transaction_type, sum(ok) AS completed, sum(bad) AS declined,
           declined / (completed + declined) AS decline_rate
    FROM (
        SELECT transaction_date AS d, transaction_type, 1 AS ok, 0 AS bad
        FROM `prod-data-warehouse_derived`.transaction_history WHERE {customer_filter}
        UNION ALL
        SELECT transaction_date AS d, transaction_type, 0 AS ok, 1 AS bad
        FROM `prod-data-warehouse_derived`.transaction_history_not_processed
        WHERE {customer_filter} AND tx_status = 'declined'
    )
    WHERE toYear(d) = toYear(today())
    GROUP BY month, transaction_type ORDER BY month, completed DESC
    """, datasource="Clickhouse", output=False)
    # The month arrives as days since 1970-01-01; convert it to a real date
    import pandas as _pd
    decline_rates_df["month"] = _pd.to_datetime(decline_rates_df["month"], unit="D")

@app.cell(cell_id='NpXyuwwf', layout=(12, 84, 12, 9))
def plot_decline_trend():
    _m = decline_rates_df.groupby("month", as_index=False)[["completed", "declined"]].sum()
    _m["decline_rate"] = _m.declined / (_m.completed + _m.declined)
    alt.Chart(_m).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("decline_rate:Q", title=None, axis=alt.Axis(format="%")),
        color=alt.value("#d1443a"), tooltip=[alt.Tooltip("yearmonth(month):T"), alt.Tooltip("decline_rate:Q", format=".2%"), alt.Tooltip("declined:Q", format=",")],
    ).properties(title="Share of customer transactions declined, this year (January has no declines recorded)")

@app.cell(cell_id='CEaMywMJ', layout=(0, 101, 24, 8))
def show_decline_by_type():
    decline_by_type_df = decline_rates_df.groupby("transaction_type", as_index=False)[["completed", "declined"]].sum()
    decline_by_type_df["decline_rate_pct"] = (100 * decline_by_type_df.declined / (decline_by_type_df.completed + decline_by_type_df.declined)).round(2)
    decline_by_type_df = decline_by_type_df[decline_by_type_df.completed + decline_by_type_df.declined >= 1000].sort_values("declined", ascending=False).head(10)
    decline_by_type_df

@app.cell(cell_id='zSeCXfgI', hide=True)
def load_hourly_pattern():
    hourly_pattern_df = cee.sql(f"""
    SELECT toDayOfWeek(transaction_date) AS weekday_num, toHour(transaction_date) AS hour, count() AS transactions
    FROM `prod-data-warehouse_derived`.transaction_history
    WHERE {customer_filter} AND toYear(transaction_date) = toYear(today())
    GROUP BY weekday_num, hour ORDER BY weekday_num, hour
    """, datasource="Clickhouse", output=False)

@app.cell(cell_id='eZQQWP8l', layout=(0, 109, 24, 8))
def plot_hourly_heatmap():
    _days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    _h = hourly_pattern_df.assign(day=hourly_pattern_df.weekday_num.map(lambda n: _days[int(n) - 1]))
    alt.Chart(_h).mark_rect().encode(
        x=alt.X("hour:O", title="Hour of day (UTC, Guinea local time)"), y=alt.Y("day:N", sort=_days, title=None),
        color=alt.Color("transactions:Q", title="Transactions"), tooltip=["day", "hour", alt.Tooltip("transactions:Q", format=",")],
    ).properties(title="When customers transact, this year")

@app.cell(cell_id='-O9xvKtj', hide=True)
def load_region_activity():
    region_activity_df = cee.sql(f"""
    SELECT ifNull(sender_region, 'Unknown') AS region, count() AS transactions, sum(gross_amount) AS value_gnf,
           uniqExact(sender_serial) AS sending_wallets
    FROM `prod-data-warehouse_derived`.transaction_history
    WHERE {customer_filter} AND toYear(transaction_date) = toYear(today())
    GROUP BY region ORDER BY transactions DESC
    """, datasource="Clickhouse")

@app.cell(cell_id='Ws_PaPuo', layout=(0, 133, 24, 10))
def plot_region_activity():
    alt.Chart(geo_region_df).mark_bar().encode(
        y=alt.Y("region:N", sort="-x", title=None), x=alt.X("transactions:Q", title=None, axis=alt.Axis(format="~s")),
        color=alt.Color("transactions:Q", legend=None, scale=alt.Scale(scheme="orangered")),
        tooltip=["region", alt.Tooltip("transactions:Q", format=","), alt.Tooltip("share_pct:Q", title="Share %", format=".1f"),
                 alt.Tooltip("value_gnf:Q", title="Value (GNF)", format=",.0f")],
    ).properties(title="Where transactions happen most: regions by transaction location, this year")

@app.cell(cell_id='PTgpSM3u', hide=True, hide_code=True)
def introduce_wallets():
    cee.md("""## Wallets
    GNF wallets of individuals, entrepreneurs and the agent network. Business, system and loyalty-point wallets are excluded. Balances are current and use the Formance ledger balance.""")

@app.cell(cell_id='ePCNNcY0', hide=True)
def define_wallet_source():
    wallet_source = """
    SELECT wallet_serial, wallet_type, formance_balance AS ledger_balance, toFloat64(balance) AS core_balance,
           multiIf(role = 'individual', 'Individual', role = 'entrepreneur', 'Entrepreneur',
                   role = 'agentFootSoldier', 'Foot soldier', role LIKE 'superAgentMy%', 'Super agent', 'Agent') AS holder
    FROM `prod-data-warehouse_derived`.v3_wallet_limits
    WHERE currency_code = 'GNF' AND wallet_serial != ''
      AND role IN ('individual','entrepreneur','agent','agentKYC1','superAgentControl','agentFootSoldier','superAgentMy','superAgentMyKYC1')
    ORDER BY wallet_serial, role = 'superAgentControl'
    LIMIT 1 BY wallet_serial
    """

@app.cell(cell_id='zajOZ2y1', hide=True)
def load_wallet_balances():
    wallet_balances_df = cee.sql(f"""
    SELECT holder, count() AS wallets, countIf(ledger_balance > 0) AS funded_wallets,
           round(100 * funded_wallets / wallets, 1) AS funded_pct,
           sum(ledger_balance) AS ledger_balance_gnf,
           quantileIf(0.5)(ledger_balance, ledger_balance > 0) AS median_funded_balance_gnf,
           arraySum(arraySlice(arrayReverseSort(groupArray(ledger_balance)), 1, toUInt32(greatest(1, ceil(funded_wallets * 0.01))))) / ledger_balance_gnf AS top_1pct_share,
           sum(core_balance) AS core_balance_gnf
    FROM ({wallet_source})
    GROUP BY holder ORDER BY ledger_balance_gnf DESC
    """, datasource="Clickhouse")

@app.cell(cell_id='ObeSP2Ul', hide=True)
def plot_balance_concentration():
    alt.Chart(wallet_balances_df).mark_bar().encode(
        y=alt.Y("holder:N", sort="-x", title=None), x=alt.X("top_1pct_share:Q", title=None, axis=alt.Axis(format="%")),
        tooltip=["holder", alt.Tooltip("top_1pct_share:Q", format=".1%"), alt.Tooltip("funded_wallets:Q", format=",")],
    ).properties(title="Share of each group's balance held by its top 1% of funded wallets")

@app.cell(cell_id='2jdDLcNB', hide=True)
def load_wallet_engagement():
    wallet_engagement_df = cee.sql(f"""
    SELECT multiIf(a.last_date IS NULL, '4. Never transacted',
                   a.last_date >= today() - 30, '1. Active in last 30 days',
                   a.last_date >= today() - 90, '2. Quiet 31-90 days', '3. Dormant over 90 days') AS status,
           count() AS wallets, countIf(w.ledger_balance > 0) AS funded_wallets, sum(w.ledger_balance) AS ledger_balance_gnf
    FROM (SELECT * FROM ({wallet_source})
          WHERE wallet_type IN ('individual-free_trial-gnf', 'individual-basic-gnf')) AS w
    LEFT JOIN (
        SELECT arrayJoin([sender_serial, receiver_serial]) AS serial, max(toDate(transaction_date)) AS last_date
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE {customer_filter}
        GROUP BY serial
    ) AS a ON a.serial = w.wallet_serial
    GROUP BY status ORDER BY status
    SETTINGS join_use_nulls = 1
    """, datasource="Clickhouse")

@app.cell(cell_id='1D3HHBNb', layout=(0, 84, 12, 9))
def plot_wallet_engagement():
    alt.Chart(wallet_engagement_df).mark_bar().encode(
        y=alt.Y("status:N", sort=None, title=None), x=alt.X("wallets:Q", title=None, axis=alt.Axis(format="~s")),
        color=alt.Color("status:N", legend=None, scale=alt.Scale(domain=["1. Active in last 30 days", "2. Quiet 31-90 days", "3. Dormant over 90 days", "4. Never transacted"], range=["#12946a", "#e69500", "#d1443a", "#8a8f98"])), tooltip=["status", alt.Tooltip("wallets:Q", format=","), alt.Tooltip("funded_wallets:Q", format=","), alt.Tooltip("ledger_balance_gnf:Q", format=",.0f")],
    ).properties(title="Individual main wallets by recent activity")

@app.cell(cell_id='tTKvTgVv', hide=True, hide_code=True)
def summarize_findings():
    cee.md("""## What stands out (as of 24 December 2026)

    **Growth and earnings** (12 February to 23 December, against the same dates in 2025)
    - Value rose 83% and fee revenue 97%, while transaction count rose only 7%. Sending wallets rose 45%.
    - **Fee revenue is highly concentrated.** Entrepreneur to Business payments produced about 88% of this year's fees, and 10 receiving business wallets account for almost all of that flow. Losing one of these relationships could materially affect revenue.
    - **Agent to Entrepreneur transfers took about 77% of commission paid** and earned no fee on the same transaction. The warehouse labels this flow *Unexpected*. Confirm that it is intended and that the commission rules are correct.

    **Operations**
    - Activity peaks between 11:00 and 15:00. Sunday volume is about a third of Thursday's. Plan agent cash and support cover around this.
    - Declines peaked in March at about 5% of customer transactions, after about 3% in February. The busiest days were 23 February, 21 February and 20 March. Trace these to incidents or rule changes. January shows no customer declines at all, which looks like a recording gap rather than a perfect month.
    - Conakry has about a third of transactions but about 62% of the value. Region is missing for about half of individual-initiated transactions, so treat geography as indicative.

    **Wallets**
    - Of individual main GNF wallets, only about 3% were active in the last 30 days, about 44% never made or received a customer transaction, and about 51% have been quiet for over 90 days.
    - Many dormant wallets still hold a balance, which makes them a natural first audience for a reactivation campaign.
    - Balances are concentrated: the top 1% of funded individual wallets hold about 74% of individual balances, and for entrepreneurs about 93%.

    **Fix before relying on balances**
    - The core and ledger balances disagree widely, especially for super agents and individuals (compare the last column of the balance table). This notebook uses the ledger figure, which agreed better with end-of-day records in spot checks, though individual and entrepreneur wallets still show many mismatches. Finance or data engineering should reconcile the two.

    **Recommended next steps:** review the Agent to Entrepreneur commission, set up monitoring for the largest business accounts, reconcile balances, and test a reactivation offer on funded dormant wallets.
    """)

@app.cell(cell_id='VjzcIaKi', hide=True, hide_code=True)
def introduce_kpis():
    cee.md("""## Wallet app KPIs
    The measures below are those commonly tracked by wallet-based payment and mobile money businesses. The list is based on general industry knowledge, not on a live review of specific companies.

    | Area | KPI | Here |
    |---|---|---|
    | Engagement | Monthly and daily active users, stickiness, transactions per user | Included |
    | Growth | KYC to first transaction (activation), cohort retention | Included |
    | Money | Payment volume, average ticket, take rate, net revenue per active user, cash-in to cash-out | Included |
    | Reliability | Success rate | Included (declines, above) |
    | Network | Active agents and business receivers | Included |
    | Unit economics | Acquisition cost, lifetime value | Needs marketing and cost data |
    | Experience and credit | NPS, app crash rate, loan default | No source found |
    | Float | E-money outstanding and velocity | Not included: the issued funds table stops at 11 October 2026 |\n| Risk | Fraud alert rate | Not included: decisions are recorded only from 10 December 2026 |

    An **active user** is an individual who initiated at least one customer transaction in the period. Receiving money does not count. December 2026 is partial.""")

@app.cell(cell_id='Mo-o4BVK', hide=True)
def load_user_kpis():
    user_kpis_df = cee.sql(f"""
    WITH daily AS (
        SELECT toDate(transaction_date) AS day, uniqExact(sender_org_id) AS dau
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE {customer_filter} AND sender_user_type_abbr = 'P'
        GROUP BY day
    ), monthly AS (
        SELECT toStartOfMonth(transaction_date) AS month,
               uniqExactIf(sender_org_id, sender_user_type_abbr = 'P') AS monthly_active_users,
               countIf(sender_user_type_abbr = 'P') AS user_transactions,
               sumIf(gross_amount, sender_user_type_abbr = 'P') AS user_value,
               sum(gross_amount) AS payment_volume_gnf,
               sum(commission_in_amount) AS fee_revenue,
               sum(ifNull(commission_out_amount, 0)) AS commission_paid,
               sumIf(gross_amount, transaction_type = 'A2P') AS cash_in_gnf,
               sumIf(gross_amount, transaction_type = 'P2A') AS cash_out_gnf,
               uniqExactIf(sender_org_id, sender_user_type_abbr IN ('A', 'AFS')) AS active_agents,
               uniqExactIf(receiver_org_id, receiver_user_type_abbr IN ('E', 'B') AND sender_user_type_abbr = 'P') AS paid_merchants
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE {customer_filter}
        GROUP BY month
    )
    SELECT toDate32(m.month) AS month, m.monthly_active_users, d.avg_daily_active_users,
           100 * d.avg_daily_active_users / m.monthly_active_users AS stickiness_pct,
           m.user_transactions / m.monthly_active_users AS transactions_per_user,
           m.user_value / m.user_transactions AS avg_user_ticket_gnf,
           m.payment_volume_gnf,
           100 * m.fee_revenue / m.payment_volume_gnf AS take_rate_pct,
           m.fee_revenue - m.commission_paid AS net_fee_revenue_gnf,
           (m.fee_revenue - m.commission_paid) / m.monthly_active_users AS net_revenue_per_active_user_gnf,
           m.cash_in_gnf, m.cash_out_gnf, m.cash_in_gnf / nullIf(m.cash_out_gnf, 0) AS cash_in_to_cash_out,
           m.active_agents, m.paid_merchants
    FROM monthly AS m
    INNER JOIN (
        SELECT toStartOfMonth(day) AS month,
               sum(dau) / (least(addMonths(toStartOfMonth(day), 1), today()) - greatest(toStartOfMonth(day), toDate('2025-02-12'))) AS avg_daily_active_users
        FROM daily WHERE day < today() GROUP BY month
    ) AS d ON d.month = m.month
    ORDER BY month
    """, datasource="Clickhouse", output=False)
    import pandas as _pd
    user_kpis_df["month"] = _pd.to_datetime(user_kpis_df["month"])
    user_kpis_df.round(2)

@app.cell(cell_id='e7AGVcBh', layout=(12, 23, 12, 8))
def plot_mau():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("monthly_active_users:Q", title=None, axis=alt.Axis(format="~s")),
        color=alt.value("#7c3aed"), tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("monthly_active_users:Q", format=",.2f")],
    ).properties(title="Monthly active users (current month partial)")

@app.cell(cell_id='2y8E3iCM', hide=True)
def plot_stickiness():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("stickiness_pct:Q", title=None, axis=alt.Axis(format=".1f")),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("stickiness_pct:Q", format=",.2f")],
    ).properties(title="Stickiness: average daily actives as % of monthly actives")

@app.cell(cell_id='H9Ay5Brz', hide=True)
def plot_frequency():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("transactions_per_user:Q", title=None, axis=alt.Axis(format=".1f")),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("transactions_per_user:Q", format=",.2f")],
    ).properties(title="Transactions per active user per month")

@app.cell(cell_id='QMQ6xHUM', layout=(12, 53, 12, 9))
def plot_take_rate():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("take_rate_pct:Q", title=None, axis=alt.Axis(format=".2f")),
        color=alt.value("#e69500"), tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("take_rate_pct:Q", format=",.2f")],
    ).properties(title="Take rate: fee revenue as % of payment volume")

@app.cell(cell_id='G51i9q9z', hide=True)
def plot_revenue_per_user():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("net_revenue_per_active_user_gnf:Q", title=None, axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("net_revenue_per_active_user_gnf:Q", format=",.2f")],
    ).properties(title="Net fee revenue per active user, GNF (all fees less commissions)")

@app.cell(cell_id='40isOFGT', layout=(12, 75, 12, 9))
def plot_cash_ratio():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("cash_in_to_cash_out:Q", title=None, axis=alt.Axis(format=".2f")),
        color=alt.value("#c2378a"), tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("cash_in_to_cash_out:Q", format=",.2f")],
    ).properties(title="Cash-in to cash-out value ratio (agent to individual / individual to agent)")

@app.cell(cell_id='vDTTKe1S', layout=(0, 75, 12, 9))
def plot_active_agents():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("active_agents:Q", title=None, axis=alt.Axis(format=",.0f")),
        color=alt.value("#d1443a"), tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("active_agents:Q", format=",.2f")],
    ).properties(title="Agents and foot soldiers initiating customer transactions")

@app.cell(cell_id='XuTkVbcb', hide=True)
def plot_paid_merchants():
    alt.Chart(user_kpis_df).mark_line(point=True).encode(
        x=alt.X("month:T", title=None), y=alt.Y("paid_merchants:Q", title=None, axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("paid_merchants:Q", format=",.2f")],
    ).properties(title="Entrepreneurs and businesses paid by individuals")

@app.cell(cell_id='FoESjUq-', hide=True)
def load_activation():
    activation_df = cee.sql(f"""
    SELECT toDate32(toStartOfMonth(k.kyc_approved_at)) AS kyc_month,
           count() AS kyc_approved,
           countIf(f.first_tx <= k.kyc_approved_at + INTERVAL 30 DAY) AS activated_30d,
           100 * activated_30d / kyc_approved AS activation_30d_pct
    FROM `prod-data-warehouse_derived`.individuals_first_kyc_data AS k
    LEFT JOIN (
        SELECT sender_org_id, min(transaction_date) AS first_tx
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE {customer_filter} AND sender_user_type_abbr = 'P'
        GROUP BY sender_org_id
    ) AS f ON f.sender_org_id = k.individual_organization
    WHERE k.kyc_approved_at >= '2025-03-01' AND k.kyc_approved_at < today() - INTERVAL 30 DAY
      AND toStartOfMonth(k.kyc_approved_at) < toStartOfMonth(today() - INTERVAL 30 DAY)
    GROUP BY kyc_month ORDER BY kyc_month
    SETTINGS join_use_nulls = 1
    """, datasource="Clickhouse", output=False)
    import pandas as _pd
    activation_df["kyc_month"] = _pd.to_datetime(activation_df["kyc_month"])

@app.cell(cell_id='isbYs2h3', layout=(0, 53, 12, 9))
def plot_activation():
    alt.Chart(activation_df).mark_line(point=True).encode(
        x=alt.X("kyc_month:T", title="KYC approval month"), y=alt.Y("activation_30d_pct:Q", title=None),
        color=alt.value("#0f9d8a"), tooltip=[alt.Tooltip("yearmonth(kyc_month):T"), alt.Tooltip("activation_30d_pct:Q", format=".1f"), alt.Tooltip("kyc_approved:Q", format=",")],
    ).properties(title="Activation: % of KYC-approved users transacting within 30 days")

@app.cell(cell_id='j3IoDbNY', hide=True)
def load_retention():
    retention_df = cee.sql(f"""
    WITH activity AS (
        SELECT DISTINCT sender_org_id AS user_id, toStartOfMonth(transaction_date) AS month
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE {customer_filter} AND sender_user_type_abbr = 'P'
    ), firsts AS (
        SELECT user_id, min(month) AS cohort FROM activity GROUP BY user_id
    )
    SELECT toDate32(f.cohort) AS cohort, dateDiff('month', f.cohort, a.month) AS months_since_first, count() AS users
    FROM activity AS a INNER JOIN firsts AS f ON f.user_id = a.user_id
    WHERE a.month < toStartOfMonth(today())
    GROUP BY cohort, months_since_first ORDER BY cohort, months_since_first
    """, datasource="Clickhouse", output=False)
    import pandas as _pd
    retention_df["cohort"] = _pd.to_datetime(retention_df["cohort"])
    _size = retention_df[retention_df.months_since_first == 0].set_index("cohort").users
    retention_df["retention_pct"] = 100 * retention_df.users / retention_df.cohort.map(_size)

@app.cell(cell_id='UVxBKP8D', layout=(0, 62, 24, 13))
def plot_retention():
    _r = retention_df[(retention_df.months_since_first.between(1, 12))].assign(cohort_label=lambda d: d.cohort.dt.strftime("%Y-%m"))
    alt.Chart(_r).mark_rect().encode(
        x=alt.X("months_since_first:O", title="Months after first transaction"), y=alt.Y("cohort_label:O", title="First transaction month"),
        color=alt.Color("retention_pct:Q", title="% active", scale=alt.Scale(scheme="viridis")),
        tooltip=["cohort_label", "months_since_first", alt.Tooltip("retention_pct:Q", format=".1f"), alt.Tooltip("users:Q", format=",")],
    ).properties(title="Retention: % of each cohort active again (complete months only)")

@app.cell(cell_id='0WxEMEfM', hide=True, hide_code=True)
def summarize_kpis():
    cee.md("""## KPI takeaways

    Comparisons use November 2026, the last complete month, against November 2025.

    - **Active users are down 12%**, from about 29,400 to 26,000, well below the January 2026 peak of about 57,500. Daily actives are only about 5% of monthly actives, so most users transact occasionally.
    - **Retention is the biggest gap.** Only about 11% to 14% of the July to October 2026 first-time cohorts came back the following month. Many 2025 and early 2026 cohorts were far lower.
    - **Activation fell when KYC approvals surged.** About 10% to 11% of users approved in July to September transacted within 30 days, against about 49% for June and 28% for October. Check the quality of that sign-up drive.
    - **The agent network is shrinking.** Active agents and foot soldiers fell from about 3,700 to 2,100.
    - **More money leaves through agents than comes in.** The cash-in to cash-out ratio was 0.76, against about 1.0 a year earlier.
    - **Monetisation improved.** Take rate rose from about 0.15% to 0.19%. Merchants paid by individuals rose from about 1,000 to 1,500.

    **Recommended focus:** track monthly actives, 30-day activation, month-1 retention, active agents and cash-in to cash-out as headline KPIs. Start with a second-transaction incentive for new users, and follow up with agents who have stopped transacting.
    """)

@app.cell(cell_id='4dN4_rn_', layout=(0, 17, 24, 6), hide_code=True)
def show_app_kpis():
    from pandas import Timestamp as _ts, DateOffset as _pd_offset
    _pd_today = _ts.today().normalize()
    _k = user_kpis_df[user_kpis_df.month < _pd_today.replace(day=1)].set_index("month")
    _cur_month = _k.index.max()
    _cur, _prev = _k.loc[_cur_month], _k.loc[_cur_month - _pd_offset(years=1)]
    def _kpi(label, col, fmt):
        a, b = float(_cur[col]), float(_prev[col])
        change = f"{a - b:+.2f} pts" if col == "take_rate_pct" else f"{a / b - 1:+.0%}"
        tone = "good" if a >= b else "bad"
        arrow = "&#9650;" if a >= b else "&#9660;"
        return f'<div class="c {tone}"><div>{label}</div><div class="v">{fmt.format(a)}</div><div class="d">{arrow} {change} (was {fmt.format(b)})</div></div>'
    Html(f"""<style>.app-kpi{{display:flex;flex-wrap:wrap;gap:12px}}.app-kpi .c{{flex:1;min-width:160px;padding:16px;border:1px solid #8884;border-radius:12px}}.app-kpi .good .d{{color:#12946a}}.app-kpi .bad .d{{color:#d1443a}}.app-kpi .v{{font-size:30px;font-weight:700}}.app-kpi .d{{font-weight:600}}</style>
    <p>{_cur_month:%B %Y}, the last complete month, against {_cur_month:%B} a year earlier</p>
    <div class="app-kpi">{_kpi("Monthly active users","monthly_active_users","{:,.0f}")}{_kpi("Take rate","take_rate_pct","{:.2f}%")}{_kpi("Active agents","active_agents","{:,.0f}")}{_kpi("Cash-in to cash-out","cash_in_to_cash_out","{:.2f}")}{_kpi("Merchants paid","paid_merchants","{:,.0f}")}</div>""")

@app.cell(cell_id='NwdICRnn', layout=(0, 4, 24, 7), hide_code=True)
def list_priorities():
    from code_execution_environment._runtime._output.hypertext import Html as _Html
    _items = [
        ("red", "Retention and activation", "Only 11% to 14% of July to October first-time users returned the next month, and 30-day activation was about 10% to 11% for July to September sign-ups."),
        ("red", "Agent network", "Active agents fell from about 3,700 to 2,100 (November against a year earlier), and cash-out now exceeds cash-in."),
        ("amber", "Revenue concentration", "10 business wallets drive almost all of the largest fee stream, which is about 88% of this year's fees."),
        ("amber", "Commission check", "Agent to Entrepreneur transfers take about 77% of commission paid and are labelled Unexpected in the warehouse."),
        ("blue", "Data fixes", "Reconcile core and ledger balances, and check the missing January 2026 customer declines."),
    ]
    _cards = "".join(f'<div class="p {t}"><b>{h}</b><div>{b}</div></div>' for t, h, b in _items)
    _Html(f"""<style>.wallet-pri{{display:flex;flex-wrap:wrap;gap:10px}}.wallet-pri .p{{flex:1;min-width:170px;padding:14px;border-radius:12px;border-top:6px solid}}.wallet-pri .red{{border-color:#d1443a;background:#d1443a22}}.wallet-pri .amber{{border-color:#e69500;background:#e6950022}}.wallet-pri .blue{{border-color:#2f6fed;background:#2f6fed22}}</style>
    <p><b>Priorities</b>: red is urgent, amber is a risk to watch, blue is data quality.</p><div class="wallet-pri">{_cards}</div>""")

@app.cell(cell_id='jDQpcD8j', hide=True)
def load_location_activity():
    location_activity_df = cee.sql(f"""
    SELECT round(lat / 0.05) * 0.05 AS latitude, round(lon / 0.05) * 0.05 AS longitude,
           count() AS transactions, sum(gross_amount) AS value_gnf, uniqExact(sender_serial) AS sending_wallets,
           sumIf(gross_amount, transaction_type = 'A2P') AS cash_in_gnf,
           sumIf(gross_amount, transaction_type = 'P2A') AS cash_out_gnf,
           countIf(was_swapped) AS swapped_rows
    FROM (
        SELECT gross_amount, sender_serial, transaction_type,
               toFloat64(sender_latitude) BETWEEN -15.5 AND -7.5 AND toFloat64(sender_longitude) BETWEEN 7 AND 13 AS was_swapped,
               if(was_swapped, toFloat64(sender_longitude), toFloat64(sender_latitude)) AS lat,
               if(was_swapped, toFloat64(sender_latitude), toFloat64(sender_longitude)) AS lon
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE {customer_filter} AND toYear(transaction_date) = toYear(today())
    )
    WHERE lat BETWEEN 7 AND 13 AND lon BETWEEN -15.5 AND -7.5
    GROUP BY latitude, longitude
    HAVING transactions >= 50
    ORDER BY transactions DESC
    """, datasource="Clickhouse", output=False)

@app.cell(cell_id='wKXtM0GR', hide=True, hide_code=True)
def define_guinea_boundaries():
    # Guinea ADM1 outlines, thinned from the geoBoundaries (GIN ADM1) GeoJSON supplied by the user; islands omitted.
    # Each border between two regions is stored once, so neighbours share exactly the same line.
    _segments = {
    "A": "-10.087,12.178 -10.131,12.178 -10.187,12.190 -10.246,12.202 -10.340,12.225 -10.332,12.194 -10.361,12.176 -10.414,12.145 -10.456,12.117 -10.519,12.106 -10.533,12.032 -10.579,12.014 -10.599,11.974 -10.633,11.940 -10.690,11.893 -10.731,11.917 -10.756,11.994 -10.795,12.038 -10.787,12.105 -10.845,12.132 -10.892,12.204 -10.967,12.221 -11.045,12.221 -11.072,12.135 -11.109,12.095 -11.167,12.033",
    "B": "-11.167,12.033 -11.153,11.992 -11.160,11.942 -11.101,11.920 -11.048,11.883 -11.077,11.856 -11.070,11.750 -11.101,11.692 -11.165,11.655 -11.144,11.628 -11.213,11.574 -11.196,11.537 -11.121,11.518 -11.143,11.462 -11.240,11.407 -11.337,11.308 -11.337,11.267",
    "C": "-11.337,11.267 -11.279,11.141 -11.137,11.075 -11.278,10.990 -11.389,10.970 -11.454,10.993 -11.526,10.906 -11.437,10.827 -11.461,10.733 -11.519,10.571 -11.528,10.492 -11.393,10.435 -11.376,10.285 -11.410,10.143 -11.478,10.000",
    "D": "-11.478,10.000 -11.207,10.000 -11.164,9.945 -11.154,9.879 -11.039,9.798 -10.968,9.674 -10.911,9.602 -10.859,9.553 -10.826,9.515 -10.849,9.455 -10.804,9.381 -10.708,9.330 -10.661,9.290 -10.664,9.227 -10.710,9.192 -10.733,9.084 -10.633,9.070 -10.600,9.058",
    "E": "-10.600,9.058 -10.499,9.070 -10.454,9.109 -10.431,8.986 -10.343,9.013 -10.299,9.060 -10.252,8.948 -10.188,8.915 -10.146,8.916 -10.108,8.882 -10.032,8.893 -9.995,8.942 -9.984,8.812 -9.926,8.820 -9.857,8.835 -9.762,8.893 -9.693,8.889 -9.613,8.875",
    "G": "-9.613,8.875 -9.655,8.936 -9.629,8.992 -9.716,9.055 -9.661,9.116 -9.746,9.198 -9.649,9.253 -9.598,9.356 -9.640,9.439 -9.842,9.537 -9.880,9.630 -9.975,9.668 -10.094,9.624 -10.161,9.699 -10.242,9.572 -10.369,9.547 -10.428,9.595 -10.414,9.734 -10.373,9.853 -10.328,9.895 -10.362,10.002 -10.323,10.101 -10.202,10.206 -10.226,10.320 -10.153,10.366 -10.153,10.452 -10.110,10.493 -10.146,10.537 -10.194,10.445 -10.233,10.511 -10.296,10.555 -10.410,10.515 -10.468,10.532 -10.455,10.615 -10.512,10.761 -10.619,10.745 -10.674,10.741 -10.729,10.790 -10.865,10.853 -10.908,10.877 -10.816,10.930 -10.795,10.992 -10.718,11.059 -10.721,11.144 -10.663,11.183 -10.512,11.197 -10.443,11.256 -10.476,11.295 -10.352,11.355 -10.329,11.401 -10.274,11.399 -10.183,11.382 -10.085,11.382 -10.030,11.408 -10.010,11.463 -10.139,11.509 -10.266,11.606 -10.254,11.688 -10.236,11.790 -10.160,11.932 -10.221,12.076 -10.087,12.178",
    "H": "-9.613,8.875 -9.482,8.878 -9.374,8.878 -9.255,8.785 -9.138,8.780 -8.949,8.773 -8.841,8.847 -8.719,8.942 -8.709,9.138 -8.645,9.246 -8.635,9.463 -8.577,9.441 -8.485,9.513 -8.392,9.567 -8.147,9.584",
    "I": "-8.147,9.584 -8.128,9.655 -8.109,9.798 -8.129,9.956 -7.988,10.156 -7.960,10.295 -8.120,10.422 -8.262,10.477 -8.306,10.716 -8.282,10.896 -8.371,11.074 -8.509,11.031 -8.660,10.949 -8.681,11.008 -8.572,11.130 -8.498,11.257 -8.365,11.321 -8.502,11.399 -8.596,11.457 -8.700,11.636 -8.854,11.628 -8.795,11.924 -8.842,12.036 -8.919,12.060 -8.915,12.185 -8.978,12.212 -8.960,12.332 -9.086,12.439 -9.234,12.496 -9.344,12.491 -9.365,12.409 -9.304,12.332 -9.437,12.251 -9.617,12.176 -9.700,12.035 -9.877,12.055 -10.087,12.178",
    "J": "-10.600,9.058 -10.587,9.012 -10.586,8.840 -10.527,8.741 -10.479,8.640 -10.630,8.494 -10.719,8.271 -10.571,8.305 -10.384,8.493 -10.212,8.480 -10.052,8.489 -9.945,8.483 -9.775,8.549 -9.702,8.474 -9.558,8.403 -9.490,8.264 -9.444,8.071 -9.421,8.000 -9.352,7.718 -9.479,7.362 -9.288,7.402 -9.104,7.194 -8.938,7.266 -8.834,7.288 -8.707,7.514 -8.660,7.696 -8.556,7.694 -8.487,7.571 -8.232,7.552 -8.141,7.693 -8.053,8.000 -7.964,8.062 -8.016,8.125 -8.230,8.226 -8.233,8.466 -8.067,8.507 -7.877,8.417 -7.641,8.377 -7.699,8.582 -7.812,8.766 -7.962,8.822 -7.865,9.040 -7.737,9.075 -7.853,9.178 -7.926,9.217 -7.848,9.429 -8.047,9.400 -8.147,9.584",
    "K": "-11.337,11.267 -11.393,11.233 -11.561,11.110 -11.652,11.081 -11.753,10.993 -11.895,11.085 -11.874,11.178 -11.982,11.256 -12.099,11.293 -12.209,11.163 -12.293,11.194 -12.425,11.131 -12.497,11.224 -12.523,11.293 -12.596,11.330 -12.679,11.263 -12.755,11.196 -12.789,11.111",
    "L": "-12.789,11.111 -12.827,11.018 -12.901,10.975 -12.960,10.865 -12.945,10.745 -12.964,10.606 -12.922,10.513 -12.798,10.517 -12.702,10.506 -12.583,10.580 -12.498,10.630 -12.480,10.547 -12.410,10.453 -12.423,10.302 -12.296,10.284 -12.226,10.236 -12.121,10.038 -12.168,9.953 -12.148,9.878",
    "M": "-12.148,9.878 -12.048,9.895 -11.891,9.986 -11.478,10.000",
    "N": "-12.789,11.111 -12.885,11.144 -12.960,11.113 -12.996,11.190",
    "O": "-12.996,11.190 -12.956,11.293 -12.946,11.374 -12.797,11.466 -12.694,11.564 -12.812,11.686 -12.779,11.775 -12.760,11.863 -12.792,11.961 -12.830,12.057 -12.827,12.144 -12.695,12.288 -12.563,12.367",
    "P": "-12.563,12.367 -12.715,12.432 -12.872,12.523 -12.948,12.477 -13.072,12.515 -13.066,12.625 -13.180,12.637 -13.350,12.654 -13.708,12.676 -13.701,12.572 -13.632,12.460 -13.698,12.293 -13.772,12.263 -13.850,12.262 -13.958,12.181 -13.866,12.101 -13.715,12.016 -13.720,11.845 -13.716,11.706 -13.800,11.694 -13.861,11.738 -13.899,11.664 -14.083,11.626 -14.280,11.655 -14.517,11.493 -14.701,11.462 -14.832,11.226 -14.926,11.053 -14.815,10.908 -14.754,10.836 -14.768,10.716 -14.656,10.800 -14.572,10.766 -14.620,10.606 -14.663,10.470 -14.546,10.506 -14.463,10.326 -14.349,10.219 -14.186,10.084 -14.028,10.101 -14.068,9.960 -13.878,9.906 -13.788,9.847 -13.707,9.899 -13.684,9.938",
    "Q": "-13.684,9.938 -13.722,9.971 -13.906,10.109 -13.809,10.223 -13.672,10.289 -13.551,10.337 -13.508,10.453 -13.385,10.555 -13.351,10.660 -13.444,10.684 -13.466,10.802 -13.600,10.711 -13.716,10.726 -13.878,10.716 -13.982,10.736 -13.920,10.862 -13.770,10.964 -13.798,11.080 -13.740,11.152 -13.842,11.297 -13.732,11.333 -13.527,11.382 -13.429,11.358 -13.447,11.291 -13.276,11.345 -13.233,11.099 -13.198,11.065 -13.214,11.135 -13.040,11.184 -12.996,11.190",
    "R": "-11.167,12.033 -11.247,11.992 -11.364,12.079 -11.494,12.178 -11.437,12.297 -11.380,12.383 -11.460,12.441 -11.664,12.423 -11.849,12.397 -12.012,12.397 -12.160,12.368 -12.354,12.307 -12.474,12.399 -12.563,12.367",
    "S": "-12.148,9.878 -12.287,9.911 -12.490,9.826 -12.533,9.720 -12.591,9.600 -12.658,9.540 -12.680,9.464 -12.753,9.342 -12.827,9.291 -12.920,9.286 -12.956,9.182 -13.050,9.083 -13.151,9.086 -13.307,9.038 -13.305,9.150 -13.249,9.160 -13.320,9.219 -13.355,9.281 -13.424,9.410 -13.481,9.411 -13.507,9.514",
    "T": "-13.507,9.514 -13.533,9.496 -13.570,9.520 -13.604,9.562 -13.625,9.561 -13.650,9.544 -13.723,9.501 -13.710,9.518 -13.660,9.599 -13.634,9.684 -13.606,9.735 -13.548,9.740",
    "U": "-13.548,9.740 -13.575,9.768 -13.619,9.777 -13.630,9.822 -13.640,9.791 -13.690,9.740 -13.760,9.780 -13.720,9.847 -13.685,9.932 -13.684,9.938",
    "V": "-13.548,9.740 -13.475,9.722 -13.495,9.678 -13.460,9.647 -13.503,9.575 -13.507,9.514",
    }
    # A leading "-" means the border is walked in reverse
    _outlines = {
        "Boké": "P Q O", "Conakry": "V T", "Faranah": "A B C D E G", "Kankan": "H I -G",
        "Kindia": "-Q -U -T -S -L N", "Labé": "R -O -N -K -B", "Mamou": "K L M -C", "Nzérékoré": "J -H -E",
    }
    guinea_outlines = {}
    for _name, _parts in _outlines.items():
        _ring = []
        for _part in _parts.split():
            _pts = [[float(v) for v in p.split(",")] for p in _segments[_part[-1]].split()]
            if _part.startswith("-"):
                _pts = _pts[::-1]
            _ring += _pts if not _ring else _pts[1:]
        # The chart library expects outer rings to run clockwise
        _area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(_ring, _ring[1:] + _ring[:1]))
        guinea_outlines[_name] = _ring[::-1] if _area > 0 else _ring

@app.cell(cell_id='7FHVrGd8', hide=True)
def load_geo_cells():
    geo_cells_df = cee.sql(f"""
    SELECT round(lat, 2) AS latitude, round(lon, 2) AS longitude, count() AS transactions, sum(amount) AS value_gnf
    FROM (
        SELECT gross_amount AS amount,
               toFloat64(sender_latitude) AS a, toFloat64(sender_longitude) AS o,
               a BETWEEN -15.5 AND -7.5 AND o BETWEEN 7 AND 13 AS swapped,
               if(swapped, o, a) AS lat, if(swapped, a, o) AS lon
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE {customer_filter} AND toYear(transaction_date) = toYear(today())
    )
    WHERE lat BETWEEN 7 AND 13 AND lon BETWEEN -15.5 AND -7.5
    GROUP BY latitude, longitude
    """, datasource="Clickhouse", output=False)

@app.cell(cell_id='uf5Uaw9H', hide=True)
def build_region_shapes():
    import numpy as _np
    from matplotlib.path import Path as _Path

    # Place each location (about 1 km) inside a region boundary
    _cells = geo_cells_df.copy()
    _points = _cells[["longitude", "latitude"]].to_numpy()
    _names = list(guinea_outlines)
    _region = _np.array([None] * len(_cells), dtype=object)
    for _name in _names:
        _region[_Path(guinea_outlines[_name]).contains_points(_points) & (_region == None)] = _name
    # Coastal and island points just outside the thinned outline go to the nearest region within about 10 km
    _gap = _np.stack([_np.min(_np.linalg.norm(_points[:, None, :] - _np.array(guinea_outlines[n])[None, :, :], axis=2), axis=1) for n in _names], axis=1)
    _near = (_region == None) & (_gap.min(axis=1) <= 0.1)
    _region[_near] = _np.array(_names, dtype=object)[_gap.argmin(axis=1)][_near]
    _cells["region"] = _region

    geo_coverage_pct = 100 * _cells[_cells.region.notna()].transactions.sum() / _cells.transactions.sum()
    geo_region_df = _cells.dropna(subset=["region"]).groupby("region", as_index=False)[["transactions", "value_gnf"]].sum()
    geo_region_df["share_pct"] = 100 * geo_region_df.transactions / geo_region_df.transactions.sum()

    _spots = {"Boké": (-13.9, 11.2), "Conakry": (-14.35, 9.25), "Faranah": (-10.65, 10.2), "Kankan": (-9.2, 10.5),
              "Kindia": (-13.05, 10.15), "Labé": (-12.0, 11.75), "Mamou": (-12.0, 10.65), "Nzérékoré": (-9.0, 8.35)}
    geo_labels_df = geo_region_df.assign(
        lon=geo_region_df.region.map(lambda r: _spots[r][0]), lat=geo_region_df.region.map(lambda r: _spots[r][1]),
        label=geo_region_df.region + " " + geo_region_df.share_pct.round(0).astype(int).astype(str) + "%")
    geo_shapes = [{"type": "Feature", "properties": {"region": r.region},
                   "geometry": {"type": "Polygon", "coordinates": [guinea_outlines[r.region] + guinea_outlines[r.region][:1]]},
                   "transactions": int(r.transactions), "share_pct": float(r.share_pct), "value_gnf": float(r.value_gnf)}
                  for r in geo_region_df.itertuples()]
    geo_region_df.sort_values("transactions", ascending=False)

@app.cell(cell_id='rEXDPEtC', layout=(0, 117, 24, 16))
def map_transaction_activity():
    _map = alt.Chart(alt.Data(values=geo_shapes)).mark_geoshape(stroke="#333", strokeWidth=1.2).encode(
        color=alt.Color("transactions:Q", title="Transactions", scale=alt.Scale(scheme="yelloworangered")),
        tooltip=[alt.Tooltip("properties.region:N", title="Region"), alt.Tooltip("transactions:Q", format=","),
                 alt.Tooltip("share_pct:Q", title="Share %", format=".1f"), alt.Tooltip("value_gnf:Q", title="Value (GNF)", format=",.0f")])
    _halo = alt.Chart(geo_labels_df).mark_text(fontWeight="bold", fontSize=13, stroke="#fff", strokeWidth=4).encode(longitude="lon:Q", latitude="lat:Q", text="label:N")
    _text = alt.Chart(geo_labels_df).mark_text(fontWeight="bold", fontSize=13, color="#111").encode(longitude="lon:Q", latitude="lat:Q", text="label:N")
    (_map + _halo + _text).project("mercator").properties(title="Guinea: share of transactions by region, this year", height=520).configure_view(strokeWidth=0)

@app.cell(cell_id='0-y6kBZf', hide=True)
def map_cash_flow():
    _url = "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json"  # loaded by the browser
    _outline = (alt.Chart(alt.topo_feature(_url, "countries"))
        .mark_geoshape(fill="#8a8f9822", stroke="#8a8f98")
        .transform_filter("datum.id == 324"))
    _c = location_activity_df.assign(cash_total=location_activity_df.cash_in_gnf + location_activity_df.cash_out_gnf)
    _c = _c[_c.cash_total > 0].assign(cash_out_pct=lambda d: 100 * d.cash_out_gnf / d.cash_total)
    _points = alt.Chart(_c).mark_circle(opacity=0.8).encode(
        longitude="longitude:Q", latitude="latitude:Q",
        size=alt.Size("cash_total:Q", title="Cash in + out (GNF)", scale=alt.Scale(range=[15, 900])),
        color=alt.Color("cash_out_pct:Q", title="Cash-out share %", scale=alt.Scale(scheme="redblue", domain=[0, 100], reverse=True)),
        tooltip=["latitude", "longitude", alt.Tooltip("cash_in_gnf:Q", format=",.0f"), alt.Tooltip("cash_out_gnf:Q", format=",.0f"), alt.Tooltip("cash_out_pct:Q", format=".0f")])
    (_outline + _points).project("mercator").properties(title="Cash flow by area: red is cash-out heavy, blue is cash-in heavy", height=480)


app.run()


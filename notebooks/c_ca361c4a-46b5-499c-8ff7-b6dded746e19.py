from code_execution_environment import App

app = App()


@app.cell(cell_id='_h_csWJb', layout=(0, 0, 24, 4), hide_code=True)
def intro():
    import code_execution_environment as cee

    cee.md("""
    # Revenue and Finance Dashboard
    Headline figures cover the **last complete month**, compared with the month before (MoM) and the same month a year earlier (YoY). Amounts are in GNF.

    **Net revenue** = transaction fees charged - commissions paid out - loyalty payouts. It is not profit: operating costs are not deducted.
    **Payment volume** = customer cash-in, cash-out and payments; internal e-money and bank treasury movements are excluded.
    """)

@app.cell(cell_id='3Zb0Fz4t')
def load_daily_finance():
    import pandas as pd

    daily_finance_df = cee.sql(
        """
        SELECT
            toDate32(transaction_value_date) AS day,
            multiIf(
                ifNull(category_remark, '') != 'User Transaction', 'Internal and other',
                sender_user_type_abbr IN ('A','SA','AFS','APU','KSA') AND receiver_user_type_abbr IN ('P','E','B'), 'Cash-in',
                sender_user_type_abbr IN ('P','E','B') AND receiver_user_type_abbr IN ('A','SA','AFS','APU','KSA'), 'Cash-out',
                sender_user_type_abbr = 'P' AND receiver_user_type_abbr = 'P', 'P2P',
                sender_user_type_abbr = 'P' AND receiver_user_type_abbr IN ('E','B'), 'Consumer to merchant',
                sender_user_type_abbr IN ('E','B') AND receiver_user_type_abbr IN ('P','E','B'), 'Business and entrepreneur',
                'Internal and other'
            ) AS product,
            count() AS transactions,
            sum(gross_amount) AS gross_value,
            sum(commission_in_amount) AS fee_revenue,
            sum(ifNull(commission_out_amount, 0)) AS commissions,
            sumIf(gross_amount, ifNull(transaction_type, '') = 'KL2P') AS loyalty_payouts
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE transaction_value_date >= addMonths(toStartOfMonth(today()), -13)
          AND transaction_value_date < today()
        GROUP BY day, product
        ORDER BY day, product
        """,
        datasource="Clickhouse",
        output=False,
    )

@app.cell(cell_id='8HGxoF2S')
def load_active_customers():
    active_customers_df = cee.sql(
        """
        SELECT toDate32(toStartOfMonth(transaction_value_date)) AS month, uniqExact(customer) AS active_customers
        FROM (
            SELECT transaction_value_date,
                arrayJoin([
                    if(sender_user_type_abbr IN ('P','E','B'), concat(sender_user_type_abbr, ':', coalesce(sender_org_id, sender_serial, '')), ''),
                    if(receiver_user_type_abbr IN ('P','E','B'), concat(receiver_user_type_abbr, ':', coalesce(receiver_org_id, receiver_serial, '')), '')
                ]) AS customer
            FROM `prod-data-warehouse_derived`.transaction_history
            WHERE category_remark = 'User Transaction'
              AND transaction_value_date >= addMonths(toStartOfMonth(today()), -13)
              AND transaction_value_date < toStartOfMonth(today())
        )
        WHERE customer != ''
        GROUP BY month
        ORDER BY month
        """,
        datasource="Clickhouse",
        output=False,
    )

@app.cell(cell_id='BSVQ_VJu')
def load_fee_concentration():
    fee_concentration_df = cee.sql(
        """
        WITH payers AS (
            SELECT coalesce(sender_org_id, sender_serial, 'unknown') AS payer, sum(commission_in_amount) AS fees
            FROM `prod-data-warehouse_derived`.transaction_history
            WHERE transaction_value_date >= addMonths(toStartOfMonth(today()), -1)
              AND transaction_value_date < toStartOfMonth(today())
              AND commission_in_amount > 0
            GROUP BY payer
        ),
        ranked AS (SELECT fees, row_number() OVER (ORDER BY fees DESC) AS position FROM payers)
        SELECT multiIf(position <= 5, '1. Top 5 payers', position <= 20, '2. Payers 6-20', position <= 100, '3. Payers 21-100', '4. All others') AS payer_group,
            count() AS payers, sum(fees) AS fee_revenue
        FROM ranked
        GROUP BY payer_group
        ORDER BY payer_group
        """,
        datasource="Clickhouse",
        output=False,
    )

@app.cell(cell_id='NyGIqHGl')
def load_revenue_report():
    revenue_report_df = cee.sql(
        """
        SELECT month_label, sum(transaction_revenue_gross) AS reported_fee_revenue
        FROM `prod-data-warehouse_metric`.transaction_revenue_gross_report
        WHERE plan_type = 'Overall'
        GROUP BY month_label
        """,
        datasource="Clickhouse",
        output=False,
    )

@app.cell(cell_id='1rars4D7')
def compute_monthly_finance():
    finance_days_df = daily_finance_df.assign(day=pd.to_datetime(daily_finance_df["day"]))
    finance_days_df["net_revenue"] = finance_days_df["fee_revenue"] - finance_days_df["commissions"] - finance_days_df["loyalty_payouts"]
    finance_days_df["payment_volume"] = finance_days_df["gross_value"].where(finance_days_df["product"] != "Internal and other", 0)
    finance_days_df["payment_count"] = finance_days_df["transactions"].where(finance_days_df["product"] != "Internal and other", 0)
    finance_days_df["month"] = finance_days_df["day"].dt.to_period("M").dt.to_timestamp()

    current_month_start = pd.Timestamp.today().normalize().replace(day=1)
    _complete = finance_days_df[finance_days_df["month"] < current_month_start]
    product_monthly_df = _complete.groupby(["month", "product"], as_index=False)[["payment_volume", "payment_count", "fee_revenue", "commissions", "loyalty_payouts", "net_revenue"]].sum()
    monthly_finance_df = product_monthly_df.drop(columns="product").groupby("month", as_index=False).sum()
    monthly_finance_df = monthly_finance_df.merge(active_customers_df.assign(month=pd.to_datetime(active_customers_df["month"])), on="month", how="left")
    monthly_finance_df["take_rate_pct"] = monthly_finance_df["net_revenue"] / monthly_finance_df["payment_volume"] * 100
    monthly_finance_df["commission_share_pct"] = monthly_finance_df["commissions"] / monthly_finance_df["fee_revenue"] * 100
    monthly_finance_df["arpu"] = monthly_finance_df["net_revenue"] / monthly_finance_df["active_customers"]
    monthly_finance_df["net_per_payment"] = monthly_finance_df["net_revenue"] / monthly_finance_df["payment_count"]

@app.cell(cell_id='JvMhT7yG', layout=(0, 4, 23, 7))
def show_headline_kpis():
    from code_execution_environment._runtime._output.hypertext import Html

    _by_month = monthly_finance_df.set_index("month")
    latest_month = _by_month.index.max()
    _now = _by_month.loc[latest_month]

    def _short(v):
        for _size, _suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
            if abs(v) >= _size:
                return f"{v / _size:,.2f}{_suffix}"
        return f"{v:,.0f}"

    def _change(col, offset, label, higher_is_good=True, points=False):
        _prior = latest_month - pd.DateOffset(months=offset)
        if _prior not in _by_month.index or not _by_month.loc[_prior, col]:
            return f"<div style='color:#626C71'>{label}: n/a</div>"
        _old = _by_month.loc[_prior, col]
        if not points and _old < 0:
            return f"<div style='color:#626C71'>{label}: was {_short(_old)}</div>"
        _delta = _now[col] - _old if points else (_now[col] / _old - 1) * 100
        _colour = "#1F8A70" if (_delta >= 0) == higher_is_good else "#C0152F"
        _arrow = "&#9650;" if _delta >= 0 else "&#9660;"
        return f"<div style='color:{_colour}'>{_arrow} {abs(_delta):,.{3 if col == 'take_rate_pct' else 1}f}{' pts' if points else '%'} {label}</div>"

    _cards = [
        ("Net revenue", _short(_now["net_revenue"]), "net_revenue", True, False),
        ("Fee revenue", _short(_now["fee_revenue"]), "fee_revenue", True, False),
        ("Commissions paid", _short(_now["commissions"]), "commissions", False, False),
        ("Payment volume", _short(_now["payment_volume"]), "payment_volume", True, False),
        ("Net take rate", f"{_now['take_rate_pct']:.3f}%", "take_rate_pct", True, True),
        ("Commissions / fees", f"{_now['commission_share_pct']:.1f}%", "commission_share_pct", False, True),
        ("Active customers", f"{_now['active_customers']:,.0f}", "active_customers", True, False),
        ("Net revenue per active customer", _short(_now["arpu"]), "arpu", True, False),
    ]
    _body = "".join(
        f"<div class='card'><div class='label'>{_t}</div><div class='value'>{_v}</div>"
        f"{_change(_c, 1, 'MoM', _g, _p)}{_change(_c, 12, 'YoY', _g, _p)}</div>"
        for _t, _v, _c, _g, _p in _cards
    )
    Html(f"""<style>
    .fin-kpi h3 {{margin: 0 0 8px 0;}}
    .fin-kpi .grid {{display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;}}
    .fin-kpi .card {{border: 1px solid #d5dadd; border-top: 3px solid #21808D; border-radius: 8px; padding: 10px 12px; font-size: 13px;}}
    .fin-kpi .label {{color: #626C71;}}
    .fin-kpi .value {{font-size: 26px; font-weight: 600;}}
    </style>
    <div class="fin-kpi"><h3>{latest_month:%B %Y} headline (GNF)</h3><div class="grid">{_body}</div></div>""")

@app.cell(cell_id='oPy-C3sP', layout=(0, 11, 12, 9))
def plot_revenue_trend():
    import altair as alt

    _long = monthly_finance_df.melt("month", ["fee_revenue", "commissions", "loyalty_payouts", "net_revenue"], "measure", "amount")
    _long["measure"] = _long["measure"].map({"fee_revenue": "Fee revenue", "commissions": "Commissions paid", "loyalty_payouts": "Loyalty payouts", "net_revenue": "Net revenue"})
    alt.Chart(_long).mark_line(point=True).encode(
        x=alt.X("yearmonth(month):T", title=None),
        y=alt.Y("amount:Q", title="GNF", axis=alt.Axis(format="~s")),
        color=alt.Color("measure:N", title=None, scale=alt.Scale(domain=["Fee revenue", "Commissions paid", "Loyalty payouts", "Net revenue"], range=["#32B8C6", "#E68161", "#A84B2F", "#21808D"])),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), "measure:N", alt.Tooltip("amount:Q", format=",.0f")],
    ).properties(title="Monthly revenue, commissions and net revenue")

@app.cell(cell_id='9K3hwONo', layout=(12, 11, 12, 9))
def plot_net_revenue_by_product():
    product_colours = alt.Scale(
        domain=["Cash-in", "Cash-out", "Consumer to merchant", "P2P", "Business and entrepreneur", "Internal and other"],
        range=["#21808D", "#32B8C6", "#3B6FB6", "#7B5EA7", "#E68161", "#626C71"],
    )
    alt.Chart(product_monthly_df).mark_bar().encode(
        x=alt.X("yearmonth(month):O", title=None),
        y=alt.Y("net_revenue:Q", title="GNF", axis=alt.Axis(format="~s")),
        color=alt.Color("product:N", title=None, scale=product_colours),
        tooltip=[alt.Tooltip("yearmonth(month):O", title="Month"), "product:N", alt.Tooltip("net_revenue:Q", format=",.0f")],
    ).properties(title="Net revenue by product (negative = commissions exceed fees)")

@app.cell(cell_id='2--XuW8C', layout=(16, 29, 8, 8))
def plot_volume_mix():
    alt.Chart(product_monthly_df[product_monthly_df["product"] != "Internal and other"]).mark_area().encode(
        x=alt.X("yearmonth(month):T", title=None),
        y=alt.Y("payment_volume:Q", stack="normalize", title="Share of volume", axis=alt.Axis(format="%")),
        color=alt.Color("product:N", title=None, scale=product_colours),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), "product:N", alt.Tooltip("payment_volume:Q", format=",.0f")],
    ).properties(title="Payment volume mix")

@app.cell(cell_id='PN_YwdGg', layout=(0, 29, 8, 8))
def plot_take_rate():
    alt.Chart(monthly_finance_df).mark_line(point=True, color="#21808D").encode(
        x=alt.X("yearmonth(month):T", title=None),
        y=alt.Y("take_rate_pct:Q", title="Net revenue / payment volume (%)"),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("take_rate_pct:Q", format=".3f")],
    ).properties(title="Net take rate")

@app.cell(cell_id='CIPu1rPR', layout=(8, 29, 8, 8))
def plot_arpu():
    alt.Chart(monthly_finance_df).mark_line(point=True, color="#21808D").encode(
        x=alt.X("yearmonth(month):T", title=None),
        y=alt.Y("arpu:Q", title="GNF", axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("yearmonth(month):T", title="Month"), alt.Tooltip("arpu:Q", format=",.0f"), alt.Tooltip("active_customers:Q", format=",")],
    ).properties(title="Net revenue per active customer")

@app.cell(cell_id='E0I77EfB', layout=(0, 20, 12, 9))
def plot_month_to_date():
    _last_day = pd.Timestamp.today().normalize() - pd.Timedelta(days=1)
    _previous_start = current_month_start - pd.DateOffset(months=1)
    _daily = finance_days_df[finance_days_df["day"] >= _previous_start].groupby(["month", "day"], as_index=False)["net_revenue"].sum()
    _daily["day_of_month"] = _daily["day"].dt.day
    _cutoff = _last_day.day if _last_day >= current_month_start else 0
    _daily = _daily[_daily["day_of_month"] <= _cutoff].sort_values("day")
    _daily["cumulative_net_revenue"] = _daily.groupby("month")["net_revenue"].cumsum()
    _daily["period"] = _daily["month"].dt.strftime("%b %Y")
    alt.Chart(_daily).mark_line(point=True).encode(
        x=alt.X("day_of_month:Q", title="Day of month"),
        y=alt.Y("cumulative_net_revenue:Q", title="GNF", axis=alt.Axis(format="~s")),
        color=alt.Color("period:N", title=None, sort=None, scale=alt.Scale(range=["#626C71", "#21808D"])),
        tooltip=["period:N", "day_of_month:Q", alt.Tooltip("cumulative_net_revenue:Q", format=",.0f")],
    ).properties(title=f"Month to date net revenue, days 1-{_cutoff}, vs previous month")

@app.cell(cell_id='7uMbLCgn', layout=(12, 20, 12, 9))
def plot_fee_concentration():
    _shares = fee_concentration_df.assign(share=fee_concentration_df["fee_revenue"] / fee_concentration_df["fee_revenue"].sum())
    alt.Chart(_shares).mark_bar(color="#21808D").encode(
        y=alt.Y("payer_group:N", title=None, sort=None),
        x=alt.X("share:Q", title="Share of fee revenue", axis=alt.Axis(format="%")),
        tooltip=["payer_group:N", "payers:Q", alt.Tooltip("share:Q", format=".1%"), alt.Tooltip("fee_revenue:Q", format=",.0f")],
    ).properties(title="Fee revenue concentration by payer, last complete month")

@app.cell(cell_id='YAxVBSeV', layout=(0, 49, 24, 11))
def check_against_report():
    _report = revenue_report_df.assign(month=pd.to_datetime(revenue_report_df["month_label"], format="%b-%y"))
    revenue_check_df = monthly_finance_df[["month", "fee_revenue"]].merge(_report[["month", "reported_fee_revenue"]], on="month", how="left").sort_values("month", ascending=False)
    revenue_check_df["difference_pct"] = ((revenue_check_df["fee_revenue"] / revenue_check_df["reported_fee_revenue"] - 1) * 100).round(1)
    _shown = revenue_check_df.assign(month=revenue_check_df["month"].dt.strftime("%b %Y"))
    cee.vstack([
        cee.md("**Check: fee revenue in this dashboard vs the warehouse revenue report.** The report stops part-way through October 2026, so October differs and November is blank."),
        cee.ui.table(_shown),
    ])

@app.cell(cell_id='zFpFzCyB', layout=(0, 37, 24, 12), hide_code=True)
def summarize_findings():
    _m = monthly_finance_df.set_index("month")
    _month = _m.index.max()
    _n = _m.loc[_month]
    _p = _m.loc[_month - pd.DateOffset(months=1)]
    _y = _m.loc[_month - pd.DateOffset(months=12)]
    _products = product_monthly_df[product_monthly_df["month"] == _month].set_index("product")
    _b2b_share = _products.loc["Business and entrepreneur", "fee_revenue"] / _n["fee_revenue"]
    _cashin_cost = _products.loc["Cash-in", "commissions"]
    _top = fee_concentration_df.set_index("payer_group")["fee_revenue"]
    _top20 = (_top.get("1. Top 5 payers", 0) + _top.get("2. Payers 6-20", 0)) / _top.sum()

    cee.md(f"""
    ## What this says ({_month:%B %Y})
    - **Net revenue was GNF {_n['net_revenue']/1e6:,.0f}M**, {(_n['net_revenue']/_p['net_revenue']-1)*100:+.1f}% on the previous month. A year earlier it was GNF {_y['net_revenue']/1e6:,.0f}M.
    - **Revenue depends on one segment.** Business and entrepreneur transfers supply {_b2b_share:.0%} of fee revenue, and the 20 largest payers supply {_top20:.0%}.
    - **Cash-in is the main cost.** It paid GNF {_cashin_cost/1e6:,.0f}M in commissions, equal to {_cashin_cost/_n['fee_revenue']:.0%} of all fee revenue.
    - **Active customers: {_n['active_customers']:,.0f}**, against {_y['active_customers']:,.0f} a year earlier.

    ## Recommendations
    1. Track the largest business payers individually; losing a few would move total revenue materially.
    2. Review cash-in commission rates against the fee income that cash-in customers generate later.
    3. Grow fee income from cash-out and consumer-to-merchant payments to reduce reliance on business transfers.
    4. Have Finance confirm the definition of net revenue and explain the March, April and June differences in the check table before using these figures externally.

    ## Not covered
    - **Profit, cost-to-income, acquisition cost and lifetime value:** no operating or marketing cost data was found among the tables reviewed.
    - **Float and safeguarding:** not included in this version. The warehouse balance summaries reviewed stop in October 2026.
    - **Source:** the transaction ledger in the derived layer. Rows flagged only for missing location details are included.
    """)


app.run()


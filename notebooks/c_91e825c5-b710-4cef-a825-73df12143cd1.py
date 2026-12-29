from code_execution_environment import App

app = App()


@app.cell(cell_id='eOILUZTg', hide=True, hide_code=True)
def intro():
    import code_execution_environment as cee
    cee.md("""# Kulu vs Guinea mobile money competitors
    The uploaded competitor file set against Kulu's own ClickHouse data. Amounts are in GNF. Quarterly regulator figures cover **Orange + MTN combined**, up to 2026-Q2.""")

@app.cell(cell_id='lfHvxIMm', hide=True, hide_code=True)
def load_competitor():
    competitor_df = cee.sql(
        'SELECT * FROM "competitor-data-for-llm" ORDER BY row_id', datasource="uploads", output=False
    )

@app.cell(cell_id='o9Ksfcmm', hide=True, hide_code=True)
def review_file():
    coverage_df = (
        competitor_df.groupby(["metric_name", "company"])
        .agg(rows=("row_id", "size"), first_period=("period", "min"), last_period=("period", "max"),
             low_confidence=("confidence", lambda c: int((c == "low").sum())),
             rows_asking_for_kulu=("kulu_fill", "sum"))
        .reset_index()
    )
    cee.vstack([cee.md(f"## 1. What is in the file\n{len(competitor_df)} rows. **{int(competitor_df.kulu_fill.sum())}** ask for a Kulu value, and **{int(competitor_df.kulu_value.notna().sum())}** of them are filled in the upload."), cee.ui.table(coverage_df)])

@app.cell(cell_id='1lNoWLaU', hide=True, hide_code=True)
def define_kulu_base():
    kulu_base_sql = r"""
    WITH processed AS (
        SELECT toString(kulu_transaction_id) AS transaction_id FROM `prod-data-warehouse`.transactions_service_formance_transactions FINAL
        WHERE _peerdb_is_deleted = 0 AND status = 'processed'
    ),
    reversed AS (
        -- originals that were reversed, and the reversal entries themselves
        SELECT toString(kulu_transaction_id) AS transaction_id FROM `prod-data-warehouse`.transactions_service_formance_transactions FINAL
        WHERE reversed_at > toDateTime64('2000-01-01', 6) OR reversal_transaction_id > 0
        UNION ALL
        SELECT toString(reversal_transaction_id) FROM `prod-data-warehouse`.transactions_service_formance_transactions FINAL WHERE reversal_transaction_id > 0
    ),
    tx AS (
        SELECT
            toStartOfQuarter(transaction_date) AS q,
            sender_org_id, receiver_org_id, gross_amount, commission_in_amount,
            ifNull(category_remark, '') AS remark,
            ifNull(sender_user_type_abbr, '') AS s,
            ifNull(receiver_user_type_abbr, '') AS r,
            ifNull(internal_transaction_type, '') AS itt,
            itt = 'self_wallet_transfer' AS own_move,
            multiIf(
                itt = 'agent_top_up_transfer', 'deposit',
                itt IN ('agent_withdrawal_transfer', 'agent_withdrawal_external_hold'), 'withdrawal',
                itt = 'client_transaction_transfer', 'transfer',
                'other') AS segment
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE category_remark = 'User Transaction'
          AND toDate(transaction_date) < today()
          AND ifNull(transaction_type, '') != 'KL2P'
          AND ifNull(internal_transaction_type, '') NOT IN (
              'mgm_loyalty_reward', 'exchange_transaction', 'lottery_rewards_hold',
              'commission_transfer_to_individual', 'regular_commission_top_up_transfer',
              'sub_commission_top_up_transfer', 'agent_revenue_self_transfer')
          AND transaction_id IN (SELECT transaction_id FROM processed)
          AND transaction_id NOT IN (SELECT transaction_id FROM reversed)
    )
    """

@app.cell(cell_id='W-I8CErF', hide=True, hide_code=True)
def load_kulu_segments():
    kulu_segment_df = cee.sql(
        kulu_base_sql + """
    SELECT concat(toString(toYear(q)), '-Q', toString(toQuarter(q))) AS period, segment AS segment,
        countIf(remark = 'User Transaction') AS tx_count,
        sumIf(gross_amount, remark = 'User Transaction') AS tx_value,
        sum(commission_in_amount) AS revenue,
        uniqExactIf(sender_org_id, remark = 'User Transaction') AS users
    FROM tx
    GROUP BY q, segment
    UNION ALL
    SELECT concat(toString(toYear(q)), '-Q', toString(toQuarter(q))) AS period, 'total' AS segment,
        countIf(remark = 'User Transaction') AS tx_count,
        sumIf(gross_amount, remark = 'User Transaction') AS tx_value,
        sum(commission_in_amount) AS revenue,
        uniqExactIf(sender_org_id, remark = 'User Transaction') AS users
    FROM tx
    GROUP BY q
    ORDER BY period, segment
    """,
        datasource="Clickhouse", output=False,
    )

@app.cell(cell_id='dfbJwMUh', hide=True, hide_code=True)
def load_kulu_sensitivity():
    kulu_sensitivity_df = cee.sql(
        kulu_base_sql + """
    , u AS (
        SELECT q, arrayJoin([sender_org_id, receiver_org_id]) AS org, arrayJoin([s, r]) AS kind
        FROM tx WHERE remark = 'User Transaction'
    ),
    parties AS (
        SELECT q, uniqExactIf(org, org != '') AS users_sender_or_receiver FROM (
            SELECT q, sender_org_id AS org FROM tx WHERE remark = 'User Transaction' AND s IN ('P','E','B','A','SA','AFS','APU','KSA')
            UNION ALL
            SELECT q, receiver_org_id AS org FROM tx WHERE remark = 'User Transaction' AND r IN ('P','E','B','A','SA','AFS','APU','KSA')
        ) GROUP BY q
    ),
    strict AS (
        SELECT q,
            countIf(remark = 'User Transaction') AS all_count,
            sumIf(gross_amount, remark = 'User Transaction') AS all_value,
            countIf(remark = 'User Transaction' AND NOT own_move AND s NOT IN ('K','Other','')) AS strict_count,
            sumIf(gross_amount, remark = 'User Transaction' AND NOT own_move AND s NOT IN ('K','Other','')) AS strict_value,
            sumIf(gross_amount, remark = 'User Transaction' AND s IN ('A','E') AND r IN ('E','B')) AS business_flow_value
        FROM tx GROUP BY q
    )
    SELECT concat(toString(toYear(q)), '-Q', toString(toQuarter(q))) AS period,
        all_count, strict_count, all_value, strict_value, business_flow_value, users_sender_or_receiver
    FROM strict LEFT JOIN parties USING (q)
    ORDER BY period
    """,
        datasource="Clickhouse", output=False,
    )

@app.cell(cell_id='g-UrXjGO', hide=True, hide_code=True)
def compare_totals():
    _metrics = {"mm_transaction_value": "tx_value", "mm_transaction_count": "tx_count", "mm_revenue": "revenue", "mm_users": "users"}
    _market = competitor_df[competitor_df.metric_code.isin(_metrics) & (competitor_df.segment == "total")]
    _kulu = kulu_segment_df[kulu_segment_df.segment == "total"].melt("period", list(_metrics.values()), "column", "kulu")
    comparison_df = _market.assign(column=_market.metric_code.map(_metrics))[["period", "column", "metric_name", "value"]].rename(columns={"value": "orange_mtn"}).merge(_kulu, on=["period", "column"])
    comparison_df["kulu_vs_orange_mtn_pct"] = comparison_df.kulu / comparison_df.orange_mtn * 100
    comparison_df = comparison_df[["period", "metric_name", "kulu", "orange_mtn", "kulu_vs_orange_mtn_pct"]].sort_values(["metric_name", "period"]).reset_index(drop=True)
    cee.vstack([cee.md("## 2. Kulu against Orange + MTN\nKulu as a percentage of the Orange + MTN figure. This is relative size, **not market share**: the denominator excludes Kulu, PayCard, Wave and Coris, and users overlap across wallets. 2025-Q1 is a partial quarter for Kulu."), cee.ui.table(comparison_df.round({"kulu_vs_orange_mtn_pct": 3}), page_size=25)])

@app.cell(cell_id='OgN9HN62', layout=(0, 9, 24, 19), hide_code=True)
def compare_kulu_orange():
    from code_execution_environment._runtime._output.hypertext import Html as _Html

    _d = competitor_df

    def _val(code, company, segment=None, period=None):
        m = (_d.metric_code == code) & (_d.company == company)
        if segment:
            m &= _d.segment == segment
        if period:
            m &= _d.period == period
        return _d[m].sort_values("period").iloc[-1]

    def _fee(code, company):
        r = _val(code, company)
        v = f"{r.value:g}%" if r.unit == "percent" else f"GNF {r.value:,.0f}"
        note = "undated" if r.period == "undated" else r.period
        return r.value, f"{v} <small>({note}, {r.confidence} confidence)</small>"

    _badge = {"behind": ("#C0152F", "Kulu behind"), "ahead": ("#21808D", "Kulu ahead"), "level": ("#626C71", "Level on listed rate")}

    def _row(name, kulu, other, verdict, gap):
        color, label = _badge[verdict]
        return f'<tr><td>{name}</td><td><b>{kulu}</b></td><td>{other}</td><td style="color:{color}"><b>{label}</b><br><small>{gap}</small></td></tr>'

    def _times(k, o):
        return ("ahead", f"{k / o:.1f}x Orange") if k >= o else ("behind", f"Orange is {o / k:.1f}x Kulu")

    _app = []
    for _name, _seg in [("Android installs, customer app", "customer app"), ("Android installs, business app", "business app")]:
        _k, _o = (_val("app_installs_android", c, _seg, "2026-12-29").value for c in ("Kulu", "Orange Money"))
        _app.append(_row(_name, f"{_k:,.0f}", f"{_o:,.0f}", *_times(_k, _o)))
    _r = rating_df.set_index(["company", "store"])
    for _store in ["Google Play", "Apple (5 storefronts)"]:
        _k, _o = _r.loc[("Kulu", _store)], _r.loc[("Orange Money", _store)]
        _app.append(_row(f"Rating, {_store}", f"{_k.rating:.2f} <small>({_k.n:,.0f} ratings)</small>", f"{_o.rating:.2f} <small>({_o.n:,.0f} ratings)</small>",
                         "ahead" if _k.rating > _o.rating else "behind", f"{_k.rating - _o.rating:+.2f} stars"))
    for _name, _code in [("Transfer fee, same wallet", "fee_transfer_same_wallet"), ("Withdrawal fee, headline rate", "fee_withdrawal")]:
        (_k, _ks), (_o, _os) = _fee(_code, "Kulu"), _fee(_code, "Orange Money")
        _app.append(_row(_name, _ks, _os, "level" if _k == _o else ("ahead" if _k < _o else "behind"), "Confirm current tariffs"))

    _q = comparison_df.set_index(["metric_name", "period"])
    _mkt = []
    for _name, _metric, _fmt in [
        ("Users", "Mobile money users", lambda v: f"{v:,.0f}"),
        ("Transactions", "Number of transactions", lambda v: f"{v / 1e6:,.2f}M"),
        ("Transaction value", "Transaction value", lambda v: f"GNF {v / 1e9:,.0f}B"),
        ("Fee revenue", "Mobile money revenue", lambda v: f"GNF {v / 1e9:,.2f}B"),
    ]:
        _n, _b = _q.loc[(_metric, "2026-Q2")], _q.loc[(_metric, "2025-Q2")]
        _mkt.append(_row(_name, _fmt(_n.kulu), _fmt(_n.orange_mtn), "behind",
                         f"Kulu is {_n.kulu_vs_orange_mtn_pct:.2f}% of their size (2025-Q2: {_b.kulu_vs_orange_mtn_pct:.2f}%)"))
    _u = unit_df[unit_df.period == "2026-Q2"].set_index("company")
    for _name, _col, _fmt in [("Transactions per user", "transactions_per_user", "{:,.1f}"), ("Revenue per user", "revenue_per_user_gnf", "GNF {:,.0f}")]:
        _k, _o = _u.loc["Kulu", _col], _u.loc["Orange + MTN", _col]
        _mkt.append(_row(_name, _fmt.format(_k), _fmt.format(_o), "ahead" if _k > _o else "behind", f"Orange + MTN is {_o / _k:.1f}x Kulu"))

    _share = _val("mm_user_share", "Orange Money", period="2026-Q2").value
    _head = lambda other: f"<tr><th>Metric</th><th>Kulu</th><th>{other}</th><th>Verdict</th></tr>"
    _Html(f"""<style>
    .kulu-h2h table {{width:100%; border-collapse:collapse; margin-bottom:14px;}}
    .kulu-h2h th, .kulu-h2h td {{text-align:left; padding:6px 10px; border-bottom:1px solid rgba(98,108,113,.3);}}
    .kulu-h2h small {{color:#626C71;}}
    </style>
    <div class="kulu-h2h">
    <h2>How is Kulu performing against Orange?</h2>
    <p>Orange has far more installs, and Orange + MTN are many times larger than Kulu on every quarterly measure. Compare ratings and fees row by row.</p>
    <h3>Kulu vs Orange Money (Orange only)</h3>
    <table>{_head("Orange Money")}{"".join(_app)}</table>
    <h3>Kulu vs Orange + MTN combined, 2026-Q2</h3>
    <table>{_head("Orange + MTN")}{"".join(_mkt)}</table>
    <small>The file has no Orange-only users, transactions, value or revenue. Orange holds {_share:g}% of Orange + MTN users. Orange's customer app is also its telecom account app, so its installs overstate wallet use. User definitions may differ between Kulu and the regulator. Most of Kulu's 2026-Q2 users made a single small payment, so its user share overstates active use.</small>
    </div>""")

@app.cell(cell_id='zxFFxR7L', hide=True, hide_code=True)
def compare_mix():
    import pandas as pd
    _k = kulu_segment_df[(kulu_segment_df.period == "2026-Q2") & (kulu_segment_df.segment != "total")]
    _m = competitor_df[(competitor_df.metric_code == "mm_transaction_value") & (competitor_df.period == "2026-Q2") & (competitor_df.segment != "total")]
    mix_df = pd.concat([
        pd.DataFrame({"company": "Kulu", "segment": _k.segment, "share_pct": _k.tx_value / _k.tx_value.sum() * 100}),
        pd.DataFrame({"company": "Orange + MTN", "segment": _m.segment, "share_pct": _m.value / _m.value.sum() * 100}),
    ])
    alt.Chart(mix_df).mark_bar().encode(
        x=alt.X("segment:N", title="Transaction type", axis=alt.Axis(labelAngle=0)),
        xOffset="company:N",
        y=alt.Y("share_pct:Q", title="Share of transaction value (%)"),
        color=alt.Color("company:N", scale=alt.Scale(domain=["Kulu", "Orange + MTN"], range=["#21808D", "#626C71"])),
        tooltip=["company", "segment", alt.Tooltip("share_pct:Q", format=".1f")],
    ).properties(title="Value mix by transaction type, 2026-Q2")

@app.cell(cell_id='c9M_06UQ', hide=True, hide_code=True)
def compare_unit_economics():
    _w = comparison_df.melt(["period", "metric_name"], ["kulu", "orange_mtn"], "company", "v").pivot_table(index=["period", "company"], columns="metric_name", values="v").reset_index()
    unit_df = pd.DataFrame({
        "period": _w.period,
        "company": _w.company.map({"kulu": "Kulu", "orange_mtn": "Orange + MTN"}),
        "avg_transaction_gnf": (_w["Transaction value"] / _w["Number of transactions"]).round(0),
        "revenue_pct_of_value": (_w["Mobile money revenue"] / _w["Transaction value"] * 100).round(3),
        "revenue_per_user_gnf": (_w["Mobile money revenue"] / _w["Mobile money users"]).round(0),
        "transactions_per_user": (_w["Number of transactions"] / _w["Mobile money users"]).round(1),
    })
    cee.vstack([cee.md("### Unit economics, same quarters"), cee.ui.table(unit_df, page_size=12)])

@app.cell(cell_id='WAZnpeqc', hide=True, hide_code=True)
def load_kulu_fees():
    kulu_fees_df = cee.sql(
        """
    SELECT transaction_type, count() AS transactions,
        round(countIf(commission_in_amount = 0) / count() * 100, 1) AS free_pct,
        if(countIf(commission_in_amount > 0) = 0, 0, quantileExactIf(0.5)(commission_in_amount, commission_in_amount > 0)) AS median_paid_fee_gnf,
        if(countIf(commission_in_amount > 0) = 0, 0, round(quantileExactIf(0.5)(commission_in_amount / gross_amount * 100, commission_in_amount > 0), 2)) AS median_paid_fee_pct
    FROM `prod-data-warehouse_derived`.transaction_history
    WHERE category_remark = 'User Transaction'
      AND toDate(transaction_date) >= today() - 90 AND toDate(transaction_date) < today()
      AND internal_transaction_type IN ('agent_top_up_transfer', 'agent_withdrawal_transfer', 'client_transaction_transfer', 'individual_merchant_transfer')
      AND transaction_id IN (SELECT toString(kulu_transaction_id) FROM `prod-data-warehouse`.transactions_service_formance_transactions FINAL WHERE _peerdb_is_deleted = 0 AND status = 'processed' AND reversed_at < toDateTime64('2000-01-01', 6) AND reversal_transaction_id = 0)
      AND transaction_type IN ('A2P', 'AFS2P', 'P2A', 'P2AFS', 'P2P', 'P2E', 'P2B')
    GROUP BY transaction_type
    ORDER BY transaction_type
    """,
        datasource="Clickhouse", output=False,
    )
    cee.vstack([cee.md("## 3. Fees\n**Charged by Kulu over the last 90 days** (from ClickHouse). A2P/AFS2P are deposits, P2A/P2AFS withdrawals, P2E entrepreneur payments, P2B business payments."), cee.ui.table(kulu_fees_df)])

@app.cell(cell_id='8LfjKkTb', hide=True, hide_code=True)
def list_published_fees():
    fee_df = competitor_df[competitor_df.metric_code.str.startswith("fee_")][["metric_name", "company", "segment", "period", "value", "unit", "confidence", "note"]].sort_values(["metric_name", "company"])
    cee.vstack([cee.md("**Published fees in the file**"), cee.ui.table(fee_df, page_size=30)])

@app.cell(cell_id='PzArKMJV', hide=True, hide_code=True)
def load_kulu_registrations():
    kulu_accounts_df = cee.sql(
        """
    SELECT * FROM (
    SELECT type AS account_type, countIf(NOT is_deleted) AS registered_accounts
    FROM `prod-data-warehouse`.core_org_organization FINAL
    WHERE _peerdb_is_deleted = 0 AND type IN ('individual', 'entrepreneur', 'agent', 'merchant')
    GROUP BY type
    UNION ALL
    SELECT 'organisations with approved KYC (any type)', uniqExact(organization_id)
    FROM `prod-data-warehouse`.core_kyc FINAL
    WHERE _peerdb_is_deleted = 0 AND status = 'Approved'
    )
    ORDER BY registered_accounts DESC
    """,
        datasource="Clickhouse", output=False,
    )
    cee.vstack([cee.md("## 4. Registrations and apps\n**Kulu accounts today** (the file carries an unverified claim of about 800,000 registered)."), cee.ui.table(kulu_accounts_df)])

@app.cell(cell_id='PTg290qT', hide=True, hide_code=True)
def list_app_metrics():
    _a = competitor_df[competitor_df.metric_code.isin(["app_installs_android", "app_rating"]) & (competitor_df.period == "2026-12-29") & ((competitor_df.metric_code == "app_installs_android") | competitor_df.segment.str.contains("google_play_gn"))]
    apps_df = _a[["metric_name", "company", "segment", "value", "confidence", "note"]].sort_values(["metric_name", "value"], ascending=[True, False])
    cee.vstack([cee.md("**App installs and Guinea Google Play ratings, from the file.** These cannot be checked in ClickHouse."), cee.ui.table(apps_df, page_size=15)])

@app.cell(cell_id='rbTNJNjg', hide=True, hide_code=True)
def fill_kulu_values():
    _cols = {"mm_transaction_value": "tx_value", "mm_transaction_count": "tx_count", "mm_revenue": "revenue", "mm_users": "users"}
    _lookup = kulu_segment_df.set_index(["period", "segment"])
    _extra = kulu_sensitivity_df.set_index("period")
    _seg = {
        "deposit": "internal_transaction_type = agent_top_up_transfer",
        "withdrawal": "internal_transaction_type IN (agent_withdrawal_transfer, agent_withdrawal_external_hold)",
        "transfer": "internal_transaction_type = client_transaction_transfer (person to person)",
        "other": "all remaining in-scope user transactions (merchant, business, salary, own-wallet, cashier adjustments)",
        "total": "all in-scope user transactions; do not add to the segment rows",
    }
    _base = ("Table: prod-data-warehouse_derived.transaction_history; status from prod-data-warehouse.transactions_service_formance_transactions. "
             "Filters: category_remark = 'User Transaction'; ledger status processed; reversals and reversed originals removed; "
             "loyalty, reward and commission transfers removed; calendar quarter of transaction_date; records flagged valid_row=False are kept")

    def _fill(row):
        if row.period < "2025-Q1":
            return None, "Blank: transaction_history starts 30 Jan 2025, so there is no Kulu data for this quarter. Not estimated."
        key = (row.period, row.segment)
        if key not in _lookup.index:
            return None, "Blank: no in-scope Kulu transactions for this quarter and segment. " + _base
        value = str(int(round(float(_lookup.loc[key, _cols[row.metric_code]]))))
        notes = [_base, f"Segment: {_seg[row.segment]}"]
        if row.metric_code == "mm_revenue":
            notes.append("Revenue = SUM(commission_in_amount), gross of agent commissions. Tax inclusion UNKNOWN: the table has no tax field")
        if row.metric_code == "mm_users":
            notes.append(f"User = distinct sender_org_id over the whole quarter. Sender or receiver would be {int(_extra.loc[row.period, 'users_sender_or_receiver'])}")
        if row.period == "2025-Q1":
            notes.append("Partial quarter: data from 30 Jan 2025")
        return value, ". ".join(notes)

    full_csv_df = competitor_df.copy()
    for _r in competitor_df[competitor_df.kulu_fill].itertuples():
        full_csv_df.loc[_r.Index, ["kulu_value", "kulu_comment"]] = _fill(_r)
    full_csv_df["kulu_fill"] = full_csv_df.kulu_fill.map({True: "yes", False: "no"})
    full_csv_df["period_start"] = full_csv_df.period_start.astype(str).str[:10]
    full_csv_df["value"] = full_csv_df.value.map(lambda v: str(int(v)) if v == v and float(v).is_integer() else ("" if v != v else str(v)))
    filled_df = full_csv_df[full_csv_df.kulu_fill == "yes"]
    cee.vstack([cee.md(f"""## Full CSV with Kulu values
    All {len(full_csv_df)} rows. **{int(filled_df.kulu_value.notna().sum())} of {len(filled_df)}** requested values are filled; the rest say why in `kulu_comment`. Only `kulu_value` and `kulu_comment` were changed. `kulu_fill` is written as yes/no because the upload stored it as true/false. Download from the top-right of the table."""), cee.ui.table(full_csv_df, page_size=10)])

@app.cell(cell_id='7SmPobE-', hide=True, hide_code=True)
def check_sensitivity():
    _s = kulu_sensitivity_df.copy()
    _s["strict_vs_all_count_pct"] = (_s.strict_count / _s.all_count * 100).round(1)
    _s["strict_vs_all_value_pct"] = (_s.strict_value / _s.all_value * 100).round(1)
    _s["agent_entrepreneur_to_business_value_pct"] = (_s.business_flow_value / _s.all_value * 100).round(1)
    cee.vstack([cee.md("## 6. How sensitive are the Kulu figures?\n*Strict* drops moves between a person's own wallets and system or cashier-originated credits. The last column is the share of value going from agents or entrepreneurs to entrepreneurs or businesses, which is large-ticket business money rather than retail use."), cee.ui.table(_s)])

@app.cell(cell_id='IyCNcfnO', hide=True, hide_code=True)
def summarize_findings():
    _c = comparison_df[comparison_df.period == "2026-Q2"].set_index("metric_name")
    _u = unit_df[unit_df.period == "2026-Q2"].set_index("company")
    _e = kulu_sensitivity_df.set_index("period").loc["2026-Q2"]
    _t = kulu_segment_df[kulu_segment_df.segment == "total"].set_index("period")
    _pct = lambda m: _c.loc[m, "kulu_vs_orange_mtn_pct"]
    cee.md(f"""## Summary
    **Size in 2026-Q2 (Kulu as % of Orange + MTN)**

    - Users: **{_pct('Mobile money users'):.1f}%**
    - Transaction value: **{_pct('Transaction value'):.2f}%**
    - Revenue: **{_pct('Mobile money revenue'):.2f}%**
    - Transaction count: **{_pct('Number of transactions'):.2f}%**

    **What stands out**

    - Kulu's average transaction is GNF {_u.loc['Kulu','avg_transaction_gnf']:,.0f} against {_u.loc['Orange + MTN','avg_transaction_gnf']:,.0f}. {_e.business_flow_value / _e.all_value:.0%} of Kulu's value is agent or entrepreneur money going to entrepreneurs and businesses, so headline value overstates retail use.
    - Revenue is {_u.loc['Kulu','revenue_pct_of_value']:.2f}% of value for Kulu and {_u.loc['Orange + MTN','revenue_pct_of_value']:.2f}% for Orange + MTN.
    - Total senders fell from {_t.loc['2026-Q2','users']:,.0f} in Q2 to {_t.loc['2026-Q3','users']:,.0f} in Q3, mainly one-time small payers not returning. Repeat individual senders rose over the same period (see the plan).\n- Person-to-person transfers are {mix_df.query("company == 'Kulu' and segment == 'transfer'").share_pct.iloc[0]:.1f}% of Kulu's value against {mix_df.query("company == 'Orange + MTN' and segment == 'transfer'").share_pct.iloc[0]:.0f}% for Orange + MTN.
    - Fees over the last 90 days: withdrawals about 1% and deposits free, as the LinkedIn grid says. Most peer-to-peer and entrepreneur payments were free, with paid ones typically GNF 300. **One mismatch:** the grid lists business merchant payments as free, but {100 - kulu_fees_df.set_index('transaction_type').loc['P2B','free_pct']:.0f}% of them carried a fee.

    **Before using these externally**

    1. Confirm whether revenue is with or without tax.
    2. Confirm the user definition and transaction type mapping. Deposit is agent top-up, withdrawal is agent withdrawal, transfer is person to person, and everything else is "other". The regulator does not publish its own mapping.
    3. Only processed user transactions are counted. Reversals, loyalty, reward and commission transfers are removed, as are internal float movements. Records flagged invalid are kept.
    4. In the file, Orange + MTN transaction totals differ from the sum of their parts by more than 1% in some quarters, penetration has a series break in 2026, and several fees are low confidence or undated.

    **Recommendation:** benchmark on repeat users and retail transactions first, and show value with the business-money share beside it.""")

@app.cell(cell_id='bH0FLlHr', layout=(0, 0, 24, 4), hide_code=True)
def dash_header():
    cee.md("""# App performance dashboard: Guinea mobile money
    **Kulu, Orange Money, PayCard, Coris Money and MTN on the metrics in the uploaded file.** App and fee metrics are as of 29 Dec 2026 or the date shown. Quarterly metrics run to 2026-Q2 and exist only for Orange + MTN combined and Kulu (internal, filled from ClickHouse). "—" means the file has no figure.""")

@app.cell(cell_id='2GE8IeQR', layout=(0, 4, 24, 5), hide_code=True)
def dash_kpis():
    from code_execution_environment._runtime._output.hypertext import Html

    _t = kulu_segment_df[kulu_segment_df.segment == "total"].set_index("period")
    _m = comparison_df.set_index(["metric_name", "period"])

    def _chg(now, before):
        p = (now / before - 1) * 100
        color = "#32B8C6" if p >= 0 else "#C0152F"
        return f'<span style="color:{color}">{"▲" if p >= 0 else "▼"} {abs(p):.0f}%</span>'

    def _card(title, column, metric, fmt):
        now, before = _t.loc["2026-Q2", column], _t.loc["2025-Q2", column]
        share = _m.loc[(metric, "2026-Q2")].kulu_vs_orange_mtn_pct
        return f"""<div class="card"><div class="label">{title}</div><div class="value">{fmt(now)}</div>
    <div>{_chg(now, before)} <span class="sub">vs a year earlier</span></div>
    <div class="sub">{share:.2f}% of Orange + MTN</div></div>"""

    Html(f"""<style>
    .kulu-kpis {{display:grid; grid-template-columns:repeat(4,1fr); gap:12px;}}
    .kulu-kpis .title {{grid-column:1/-1; font-weight:600;}}
    .kulu-kpis .card {{border:1px solid rgba(98,108,113,.3); border-top:4px solid #21808D; border-radius:10px; padding:14px;}}
    .kulu-kpis .label, .kulu-kpis .sub {{color:#626C71; font-size:13px;}}
    .kulu-kpis .value {{font-size:30px; font-weight:600; color:#21808D;}}
    </style>
    <div class="kulu-kpis">
    <div class="title">Kulu · 2026-Q2</div>
    {_card("Users", "users", "Mobile money users", lambda v: f"{v/1e3:,.0f}K")}
    {_card("Transaction value", "tx_value", "Transaction value", lambda v: f"GNF {v/1e9:,.0f}B")}
    {_card("Fee revenue", "revenue", "Mobile money revenue", lambda v: f"GNF {v/1e9:,.2f}B")}
    {_card("Transactions", "tx_count", "Number of transactions", lambda v: f"{v/1e3:,.0f}K")}
    </div>""")

@app.cell(cell_id='260ueSM1', layout=(0, 36, 12, 9), hide_code=True)
def dash_users_trend():
    _d = kulu_segment_df[(kulu_segment_df.segment == "total") & (kulu_segment_df.period >= "2025-Q2")].copy()
    _d["status"] = _d.period.map(lambda p: "Quarter to date" if p == "2026-Q4" else "Full quarter")
    alt.Chart(_d).mark_bar().encode(
        x=alt.X("period:O", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("users:Q", title="Unique senders", axis=alt.Axis(format="~s")),
        color=alt.Color("status:N", title=None, scale=alt.Scale(domain=["Full quarter", "Quarter to date"], range=["#21808D", "#626C71"])),
        tooltip=["period", alt.Tooltip("users:Q", format=","), "status"],
    ).properties(title="All Kulu senders by quarter, including one-time payers")

@app.cell(cell_id='OO6hqbU1', layout=(12, 36, 12, 9), hide_code=True)
def dash_value_revenue():
    alt.Chart(comparison_df.assign(share=comparison_df.kulu_vs_orange_mtn_pct / 100)).mark_line(point=True).encode(
        x=alt.X("period:O", title="Quarter"),
        y=alt.Y("share:Q", title="Kulu as % of Orange + MTN", axis=alt.Axis(format=".1%")),
        color=alt.Color("metric_name:N", title=None, legend=alt.Legend(orient="bottom", columns=2)),
        tooltip=[alt.Tooltip("period:O", title="Quarter"), alt.Tooltip("metric_name:N", title="Metric"), alt.Tooltip("share:Q", title="Kulu as % of Orange + MTN", format=".2%")],
    ).properties(title="Kulu's size relative to Orange + MTN, by quarter")

@app.cell(cell_id='th7se1Hh', layout=(0, 45, 24, 9), hide_code=True)
def dash_mix():
    alt.Chart(mix_df.assign(segment=mix_df.segment.str.capitalize(), share=mix_df.share_pct / 100)).mark_bar().encode(
        x=alt.X("segment:N", title=None, axis=alt.Axis(labelAngle=0)),
        xOffset="company:N",
        y=alt.Y("share:Q", title="Share of transaction value", axis=alt.Axis(format="%")),
        color=alt.Color("company:N", title=None, legend=alt.Legend(orient="bottom"), scale=alt.Scale(domain=["Kulu", "Orange + MTN"], range=["#21808D", "#626C71"])),
        tooltip=[alt.Tooltip("company:N", title="Company"), alt.Tooltip("segment:N", title="Transaction type"), alt.Tooltip("share:Q", title="Share", format=".1%")],
    ).properties(title="Transaction value by type, 2026-Q2")

@app.cell(cell_id='MRUgjcu2', layout=(0, 54, 12, 9), hide_code=True)
def dash_installs():
    _d = competitor_df[(competitor_df.metric_code == "app_installs_android") & (competitor_df.segment == "customer app")].copy()
    _d["date"] = pd.to_datetime(_d.period)
    alt.Chart(_d).mark_line(point=True).encode(
        x=alt.X("date:T", title=None),
        y=alt.Y("value:Q", title="Cumulative installs", axis=alt.Axis(format="~s")),
        color=alt.Color("company:N", title=None, legend=alt.Legend(orient="bottom")),
        tooltip=["company", "period", alt.Tooltip("value:Q", format=","), "confidence", "note"],
    ).properties(title="Cumulative Android installs of customer apps")

@app.cell(cell_id='Qn_Y3zbu', layout=(0, 28, 24, 8), hide_code=True)
def dash_takeaways():
    _t = kulu_segment_df[kulu_segment_df.segment == "total"].set_index("period")
    _c = comparison_df[comparison_df.period == "2026-Q2"].set_index("metric_name").kulu_vs_orange_mtn_pct
    _e = kulu_sensitivity_df.set_index("period").loc["2026-Q2"]
    _r = competitor_df[(competitor_df.metric_code == "app_rating") & competitor_df.segment.isin(["Kulu / google_play_gn", "Orange Max it - Guinee / google_play_gn", "PayCard / google_play_gn", "Coris Money V2 (all countries) / google_play_gn"])].sort_values("value", ascending=False)
    _ratings = ", ".join(f"{r.company} {r.value:.2f}" for r in _r.itertuples())
    cee.md(f"""## What leadership should know

    - **Small but visible:** {_c['Mobile money users']:.1f}% of Orange + MTN's user count, but only {_c['Transaction value']:.2f}% of value and {_c['Number of transactions']:.2f}% of transactions.
    - **User totals are inflated:** {repeat_df.set_index('period').loc['2026-Q2','one_small_payment_only'] / repeat_df.set_index('period').loc['2026-Q2','individual_senders']:.0%} of Q2 individual senders made one payment of GNF 5,000 or less. The later fall in total senders is mainly these; repeat senders rose from {repeat_df.set_index('period').loc['2026-Q2','repeat_senders']:,.0f} in Q2 to {repeat_df.set_index('period').loc['2026-Q3','repeat_senders']:,.0f} in Q3.\n- **Value is concentrated:** {_e.business_flow_value / _e.all_value:.0%} is agent or entrepreneur money going to entrepreneurs and businesses.
    - **App ratings (Google Play Guinea):** {_ratings}.

    *Orange + MTN data ends at 2026-Q2. Orange's installs include its telecom account app; Coris covers several countries.*""")

@app.cell(cell_id='hhbDBipd', hide=True, hide_code=True)
def load_bcrg():
    bcrg_df = cee.sql(
        """
    SELECT 'bcrg_report' AS version, toString(toDate32(month_start)) AS month, Metric AS metric, Value AS value FROM `prod-data-warehouse_metric`.bcrg_report
    UNION ALL
    SELECT 'bcrg_report_v1', toString(toDate32(month_start)), Metric, Value FROM `prod-data-warehouse_metric`.bcrg_report_v1
    UNION ALL
    SELECT 'bcrg_report_v2', toString(toDate32(month_start)), Metric, Value FROM `prod-data-warehouse_metric`.bcrg_report_v2
    """,
        datasource="Clickhouse", output=False,
    )

@app.cell(cell_id='Te5ETkww', hide=True, hide_code=True)
def review_bcrg():
    _v = bcrg_df.groupby("version").agg(first_month=("month", "min"), last_month=("month", "max"), months=("month", "nunique"), metrics=("metric", "nunique")).reset_index()
    _w = bcrg_df[bcrg_df.version == "bcrg_report"].pivot(index="month", columns="metric", values="value")
    _q = lambda s: s.groupby(s.index.str[:4] + "-Q" + ((s.index.str[5:7].astype(int) - 1) // 3 + 1).astype(str)).sum()
    _flows = {"Number of transactions": ("Number_of_Transactions", "tx_count", False),
              "Transaction value": ("Total_amount_of_transactions_in_GNF", "tx_value", False),
              "Revenue": ("Annual_revenue_excluding_tax_in_GNF", "revenue", True)}
    _k = kulu_segment_df[kulu_segment_df.segment == "total"].set_index("period")
    _rows = []
    for _name, (_m, _col, _cumulative) in _flows.items():
        _s = _w[_m].diff().fillna(_w[_m]) if _cumulative else _w[_m]
        for _p, _val in _q(_s).items():
            if "2025-Q1" <= _p <= "2026-Q2":
                _rows.append({"period": _p, "metric": _name, "bcrg_report": round(_val), "filled_value": round(_k.loc[_p, _col])})
    bcrg_check_df = pd.DataFrame(_rows)
    cee.vstack([cee.md("""## bcrg_report: which version is current
    **`bcrg_report` is the current one** (table last changed 11 Oct 2026). `_v1` and `_v2` are older 29 Jun 2026 snapshots that stop at June 2026 and differ from it in many values.

    **It is not complete for every month:**
    - January 2025 is zero for almost every metric.
    - October 2026 looks partial.
    - November and December 2026 are missing.

    **It was not used to fill the CSV.** It holds monthly totals without your segments, and monthly users cannot be added into quarterly distinct users. Its transaction counts are far higher than a count that applies your exclusions, so its scope appears wider. Its build logic is not stored with the table. Its revenue and commission series are running totals, so they are differenced below."""), cee.ui.table(_v), cee.md("**Reconciliation, quarterly**"), cee.ui.table(bcrg_check_df, page_size=18)])

@app.cell(cell_id='NGo0EB4S', hide=True, hide_code=True)
def show_sql():
    _segments_sql = """
    SELECT concat(toString(toYear(q)), '-Q', toString(toQuarter(q))) AS period, segment,   -- 'total' query groups by q only
        count() AS tx_count, sum(gross_amount) AS tx_value,
        sum(commission_in_amount) AS revenue, uniqExact(sender_org_id) AS users
    FROM tx
    GROUP BY q, segment
    ORDER BY period, segment"""
    cee.md("## SQL used (read-only, aggregates only)\n```sql\n" + kulu_base_sql.strip() + _segments_sql + "\n```\nThe SQL for fees, registrations and bcrg_report is in their cells.")

@app.cell(cell_id='WHWxGnvP', layout=(0, 63, 24, 18), hide_code=True)
def dash_scorecard():
    _apps = ["Kulu", "Orange Money", "PayCard", "Coris Money", "MTN", "Orange + MTN combined"]
    _d = competitor_df
    _rows = {}

    def _put(metric, app, text):
        _rows.setdefault(metric, {a: "—" for a in _apps})[app] = text

    for _r in _d[(_d.metric_code == "app_installs_android") & (_d.period == "2026-12-29")].itertuples():
        _put(f"Android installs, {_r.segment}", _r.company, f"{_r.value:,.0f}")
    _rt = _d[_d.metric_code == "app_rating"].copy()
    _rt["n"] = _rt.note.str.extract(r"based on (\d+) ratings")[0].astype(float)
    _rt["store"] = _rt.segment.str.contains("google_play").map({True: "Google Play", False: "Apple (5 storefronts)"})
    _rt = _rt[~_rt.segment.str.contains("Business|Money Pro")]
    rating_df = _rt.assign(w=_rt.value * _rt.n).groupby(["company", "store"])[["w", "n"]].sum().reset_index()
    rating_df["rating"] = rating_df.w / rating_df.n
    for _r in rating_df.itertuples():
        _put(f"Rating, {_r.store}", _r.company, f"{_r.rating:.2f} ({_r.n:,.0f} ratings)")
    for _r in _d[_d.metric_code.str.startswith("fee_")].itertuples():
        _v = f"{_r.value:g}%" if _r.unit == "percent" else f"GNF {_r.value:,.0f}"
        _band = "" if _r.segment in ("all", "cash point") else f"{_r.segment}: "
        _name = _r.metric_name.replace("Customer fee: ", "Published fee, ")
        _old = _rows.get(_name, {}).get(_r.company, "—")
        _put(_name, _r.company, ("" if _old == "—" else _old + "; ") + f"{_band}{_v} [{_r.period}]")
    _put("Registered users, public claim", "Kulu", "~800,000 (unverified)")
    _put("Registered individual accounts, ClickHouse", "Kulu", f"{kulu_accounts_df.set_index('account_type').loc['individual', 'registered_accounts']:,.0f}")
    _q = comparison_df[comparison_df.period == "2026-Q2"]
    for _r in _q.itertuples():
        _put(f"{_r.metric_name}, 2026-Q2", "Kulu", f"{_r.kulu:,.0f}")
        _put(f"{_r.metric_name}, 2026-Q2", "Orange + MTN combined", f"{_r.orange_mtn:,.0f}")
    for _r in _d[_d.metric_code.isin(["mm_user_share", "mm_penetration"]) & (_d.period == "2026-Q2")].itertuples():
        _put(f"{_r.metric_name}, 2026-Q2", _r.company, f"{_r.value:g}%")
    scorecard_df = pd.DataFrame([{"metric": k, **v} for k, v in _rows.items()])
    cee.vstack([cee.md("## App scorecard"), cee.ui.table(scorecard_df.rename(columns={"metric": "Metric"}), page_size=25)])

@app.cell(cell_id='3x6w0cRL', layout=(12, 54, 12, 9), hide_code=True)
def dash_ratings():
    alt.Chart(rating_df).mark_bar().encode(
        x=alt.X("company:N", title=None, axis=alt.Axis(labelAngle=0)),
        xOffset="store:N",
        y=alt.Y("rating:Q", title="Stars out of 5", scale=alt.Scale(domain=[0, 5])),
        color=alt.Color("store:N", title=None, legend=alt.Legend(orient="bottom")),
        tooltip=["company", "store", alt.Tooltip("rating:Q", format=".2f"), alt.Tooltip("n:Q", title="ratings")],
    ).properties(title="Customer app star ratings by store")

@app.cell(cell_id='acIqLuw9', hide=True, hide_code=True)
def dash_share():
    _d = competitor_df[competitor_df.metric_code == "mm_user_share"]
    alt.Chart(_d).mark_line(point=True).encode(
        x=alt.X("period:O", title=None),
        y=alt.Y("value:Q", title="% of Orange + MTN users"),
        color=alt.Color("company:N", title=None, legend=alt.Legend(orient="bottom")),
        tooltip=["period", "company", "value"],
    ).properties(title="Orange vs MTN user split (excludes Kulu, PayCard, Coris)")

@app.cell(cell_id='veXbNBxN', layout=(0, 81, 24, 13), hide_code=True)
def dash_quarterly():
    _names = {"Mobile money users": ("Users", lambda v: f"{v:,.0f}"),
              "Number of transactions": ("Transactions", lambda v: f"{v / 1e6:,.2f} M"),
              "Transaction value": ("Transaction value", lambda v: f"GNF {v / 1e9:,.0f} B"),
              "Mobile money revenue": ("Fee revenue", lambda v: f"GNF {v / 1e9:,.2f} B")}
    _pct = comparison_df.set_index(["period", "metric_name"]).kulu_vs_orange_mtn_pct
    _rows = []
    for _p in sorted(comparison_df.period.unique(), reverse=True):
        for _metric, (_label, _fmt) in _names.items():
            _r = comparison_df[(comparison_df.period == _p) & (comparison_df.metric_name == _metric)].iloc[0]
            _prior = (f"{int(_p[:4]) - 1}{_p[4:]}", _metric)
            _rows.append({"Quarter": _p + (" (partial for Kulu)" if _p == "2025-Q1" else ""), "Metric": _label,
                          "Kulu": _fmt(_r.kulu), "Orange + MTN": _fmt(_r.orange_mtn),
                          "Kulu as % of Orange + MTN": f"{_r.kulu_vs_orange_mtn_pct:.2f}%",
                          "Change vs a year earlier (percentage points)": f"{_r.kulu_vs_orange_mtn_pct - _pct[_prior]:+.2f}" if _prior in _pct.index else "—"})
    cee.vstack([cee.md("## Kulu's size relative to Orange + MTN, by quarter\nThe file has no Orange-only figures for these measures. This is relative size, not market share. M = million, B = billion."), cee.ui.table(pd.DataFrame(_rows), page_size=12)])

@app.cell(cell_id='uVlXT8V6', hide=True, hide_code=True)
def list_kulu_actuals():
    _a = kulu_accounts_df.rename(columns={"account_type": "item", "registered_accounts": "figure"}).astype(str)
    cee.vstack([cee.md("""## Kulu actuals, listed separately from the public rows
    The public `company = Kulu` rows are left unchanged.

    **Registered accounts today.** Tables: `prod-data-warehouse.core_org_organization` (not deleted) and `core_kyc` (status Approved). Accounts are not de-duplicated people."""), cee.ui.table(_a),
        cee.md("**Fees actually charged, last 90 days.** Table: `prod-data-warehouse_derived.transaction_history`, processed and not reversed. These are observed fees, not the configured tariff."), cee.ui.table(kulu_fees_df)])

@app.cell(cell_id='NCPo8E_n', hide=True, hide_code=True)
def import_charting():
    import altair as alt

@app.cell(cell_id='zt-wj1-3', hide=True, hide_code=True)
def load_retention_features():
    # One row per individual sender and base quarter. No identifiers are returned and nothing is displayed.
    retention_df = cee.sql(
        kulu_base_sql.replace("sender_org_id, receiver_org_id,", "sender_org_id, receiver_org_id, toDate(transaction_date) AS day,") + """
    , f AS (
        SELECT q, sender_org_id AS org,
            count() AS payments, sum(gross_amount) AS value, uniqExact(day) AS active_days,
            uniqExact(toStartOfMonth(day)) AS active_months, uniqExact(receiver_org_id) AS counterparties,
            dateDiff('day', max(day), addQuarters(q, 1)) AS days_since_last,
            countIf(itt = 'individual_merchant_transfer') / count() AS merchant_share,
            countIf(itt = 'agent_withdrawal_transfer') / count() AS withdrawal_share,
            countIf(itt = 'client_transaction_transfer') / count() AS p2p_share,
            countIf(commission_in_amount > 0) / count() AS paid_share
        FROM tx WHERE s = 'P' AND q IN ('2026-01-01', '2026-04-01') GROUP BY q, org
    )
    SELECT toString(f.q) AS base_quarter, payments, value, active_days, active_months, counterparties, days_since_last,
        merchant_share, withdrawal_share, p2p_share, paid_share,
        (addQuarters(f.q, 1), f.org) IN (SELECT q, sender_org_id FROM tx WHERE s = 'P') AS stayed
    FROM f
    """,
        datasource="Clickhouse", output=False,
    )

@app.cell(cell_id='D_ZrVNhP', hide=True, hide_code=True)
def train_retention_model():
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score

    # Repeat senders only: one-off payers almost never return and would inflate the score.
    _r = retention_df[retention_df.payments >= 2]
    _features = [c for c in _r.columns if c not in ("base_quarter", "stayed")]
    _train = _r[_r.base_quarter == "2026-01-01"]
    _test = _r[_r.base_quarter == "2026-04-01"]
    _model = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.03, max_iter=150, random_state=0).fit(_train[_features], _train.stayed)
    _score = _model.predict_proba(_test[_features])[:, 1]
    model_auc = roc_auc_score(_test.stayed, _score)
    baseline_auc = roc_auc_score(_test.stayed, _test.active_days)
    _rank = pd.Series(_score, index=_test.index).rank(method="first", pct=True)
    _band = pd.cut(_rank, [0, 1 / 3, 2 / 3, 1], labels=["High risk", "Medium risk", "Low risk"])
    retention_band_df = _test.assign(band=_band).groupby("band", observed=True).agg(users=("stayed", "size"), stayed=("stayed", "mean"), typical_payments=("payments", "median"), typical_active_days=("active_days", "median")).reset_index()

@app.cell(cell_id='Tsg3ohlD', hide=True, hide_code=True)
def load_churn_breakdown():
    drop_df = cee.sql(
        kulu_base_sql + """
    SELECT multiIf(itt = 'individual_merchant_transfer', 'Merchant payments', itt = 'agent_withdrawal_transfer', 'Agent withdrawals',
                   itt = 'client_transaction_transfer', 'Person-to-person transfers', 'Other') AS activity,
        uniqExactIf(sender_org_id, q = '2026-04-01') AS q2_users, uniqExactIf(sender_org_id, q = '2026-07-01') AS q3_users
    FROM tx WHERE s = 'P' GROUP BY activity ORDER BY q2_users DESC
    """,
        datasource="Clickhouse", output=False,
    )

@app.cell(cell_id='IN_8mCGF', hide=True, hide_code=True)
def load_repeat_users():
    repeat_df = cee.sql(
        kulu_base_sql + """
    , u AS (SELECT q, sender_org_id, count() AS payments, max(gross_amount) AS largest FROM tx WHERE s = 'P' GROUP BY q, sender_org_id)
    SELECT concat(toString(toYear(q)), '-Q', toString(toQuarter(q))) AS period,
        count() AS individual_senders,
        countIf(payments = 1 AND largest <= 5000) AS one_small_payment_only,
        countIf(payments >= 2) AS repeat_senders
    FROM u GROUP BY q ORDER BY period
    """,
        datasource="Clickhouse", output=False,
    )

@app.cell(cell_id='9fiAgq9b', layout=(0, 94, 24, 24), hide_code=True)
def suggest_actions():
    _p = repeat_df.set_index("period")
    _q2 = _p.loc["2026-Q2"]
    _q3 = _p.loc["2026-Q3"]
    _d = drop_df.set_index("activity")
    _b = retention_band_df.set_index("band")
    _t = pd.DataFrame({
        "Quarter": repeat_df.period,
        "Individual senders": repeat_df.individual_senders.map("{:,}".format),
        "One payment of GNF 5,000 or less": (repeat_df.one_small_payment_only / repeat_df.individual_senders).map("{:.0%}".format),
        "Repeat senders": repeat_df.repeat_senders.map("{:,}".format),
    })
    cee.vstack([cee.md(f"""## How Kulu can compete with Orange
    **What the data says first**

    - In 2026-Q2, **{_q2.one_small_payment_only / _q2.individual_senders:.0%}** of individual senders made a single payment of GNF 5,000 or less. This looks like bonus credit being spent once, but that is not confirmed.
    - Repeat senders went from **{_q2.repeat_senders:,.0f}** in Q2 to **{_q3.repeat_senders:,.0f}** in Q3. Read this, not total senders, as the active base.
    - Merchant payers fell from {_d.loc['Merchant payments','q2_users']:,.0f} to {_d.loc['Merchant payments','q3_users']:,.0f}, and withdrawers from {_d.loc['Agent withdrawals','q2_users']:,.0f} to {_d.loc['Agent withdrawals','q3_users']:,.0f}.

    **Suggested steps** (proposals to test, not proven effects)

    | When | Step | Measure of success |
    |---|---|---|
    | 0-30 days | Check what drove the one-off payments, and pay future rewards only after a 2nd and 3rd payment on separate days | Share of new senders paying twice |
    | 0-30 days | Report repeat senders as the headline user number | Repeat senders per month |
    | 30-90 days | Use the model below to contact repeat users most at risk, keeping a random holdout group | Retention vs holdout |
    | 30-90 days | Recruit merchants and agents where repeat users already are, one area at a time | Repeat payments per merchant |
    | 3-6 months | Test recurring uses (salary, bills, person-to-person) with employers and billers | Transactions per user |
    | 3-6 months | Confirm both tariffs, then test targeted price offers rather than a blanket cut | Revenue and repeat use vs holdout |

    Do not try to match Orange everywhere at once: it has 6.7x Kulu's customer-app installs.

    **Retention model (machine learning)**

    Gradient boosting on repeat senders' behaviour, trained on Q1 to Q2 and tested on Q2 to Q3. It scores **{model_auc:.2f}** (AUC; 0.5 is chance, 1 is perfect) against **{baseline_auc:.2f}** for simply counting active days. In the high-risk third, **{_b.loc['High risk','stayed']:.0%}** stayed; in the low-risk third, **{_b.loc['Low risk','stayed']:.0%}**. It is a first prototype: it predicts who leaves, not who will respond to an offer."""), cee.ui.table(_t)])


app.run()


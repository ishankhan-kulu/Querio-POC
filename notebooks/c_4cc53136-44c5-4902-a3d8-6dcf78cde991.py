from code_execution_environment import App

app = App()


@app.cell(cell_id='pieelJPs', layout=(0, 0, 24, 3))
def show_title():
    import code_execution_environment as cee
    import pandas as pd
    import altair as alt
    cee.md("""# Wallet activity and field locations
    Current month and previous two, from the saved query **user-activity**. Amounts are in GNF. Today is incomplete and left out. No transaction success filter is applied. A transaction can appear for both sender and receiver, so segments are not added together.""")

@app.cell(cell_id='P_CCQqB2')
def define_activity_query():
    activity_sql = r"""
    WITH apigsm AS (
        SELECT
            toDate(normal_time) AS activity_date,
            toHour(normal_time) + 1 AS hrs,
            user_id AS member_id,
            gps_coordinates,
            toFloat64OrNull(splitByChar(',', replaceAll(gps_coordinates, '*', ''))[1]) AS latitude,
            toFloat64OrNull(splitByChar(',', replaceAll(gps_coordinates, '*', ''))[2]) AS longitude,
            region,
            prefecture,
            commune,
            'logins' AS activity_type,
            total_records_per_hour AS total_logins
        FROM (
            SELECT
                user_id, gps_coordinates, region, prefecture, commune,
                fromUnixTimestamp64Milli(timestamp) AS normal_time,
                row_number() OVER (PARTITION BY user_id, toStartOfHour(fromUnixTimestamp64Milli(timestamp)) ORDER BY timestamp DESC) AS rn,
                count() OVER (PARTITION BY user_id, toStartOfHour(fromUnixTimestamp64Milli(timestamp))) AS total_records_per_hour
            FROM `prod-data-warehouse`.airbyte_public_apigsm FINAL
            WHERE gps_coordinates != ''
              AND toDate(fromUnixTimestamp64Milli(timestamp)) >= toStartOfMonth(subtractMonths(today(), 2))
              AND toDate(fromUnixTimestamp64Milli(timestamp)) <= today()
        )
        WHERE rn = 1
    ),
    org_members AS (
        SELECT id, organization_id FROM `prod-data-warehouse`.core_org_member FINAL
    ),
    org_location AS (
        SELECT
            om.organization_id AS organization_id,
            a.activity_date AS activity_date,
            a.hrs AS hrs,
            any(tuple(a.gps_coordinates, a.longitude, a.latitude, a.region, a.prefecture, a.commune)) AS loc,
            loc.1 AS gps_coordinates,
            loc.2 AS longitude,
            loc.3 AS latitude,
            loc.4 AS region,
            loc.5 AS prefecture,
            loc.6 AS commune
        FROM apigsm AS a
        JOIN org_members AS om ON a.member_id = om.id
        GROUP BY om.organization_id, a.activity_date, a.hrs
    ),
    all_inds AS (
        SELECT phone_number, individual_member_id AS member_id, 'ind' AS user_type, individual_cash_wallet_id AS wallet
        FROM `prod-data-warehouse_derived`.onboarding_type_for_individuals
        WHERE individual_cash_wallet_id IS NOT NULL
    ),
    all_agents AS (
        SELECT min(phone_number) AS phone_number, agent_organization_id AS org_id, 'agent' AS user_type, agent_cash_wallet_id AS wallet
        FROM `prod-data-warehouse_derived`.onboarding_type_for_individuals
        WHERE agent_cash_wallet_id IS NOT NULL
        GROUP BY org_id, wallet
    ),
    all_ents AS (
        SELECT phone_number, entrepreneur_member_id AS member_id, 'ent' AS user_type, entrepreneur_cash_wallet_id AS wallet
        FROM `prod-data-warehouse_derived`.onboarding_type_for_individuals
        WHERE entrepreneur_cash_wallet_id IS NOT NULL
    ),
    all_merch AS (
        SELECT DISTINCT
            organization_id AS id,
            business_name,
            if(business_wallet IN ('01067119522', '01279249369', '01810993399', '01145093779', '01143069784'), 'mer_group', 'mer_non_group') AS user_type,
            business_wallet AS wallet
        FROM `prod-data-warehouse_derived`.business_and_pos_master
    ),
    all_trx AS (
        SELECT
            toDate(transaction_date) AS activity_date,
            toHour(transaction_date) + 1 AS hrs,
            internal_transaction_type,
            sender_serial,
            receiver_serial,
            gross_amount
        FROM `prod-data-warehouse_derived`.transaction_history
        WHERE toDate(transaction_date) >= toStartOfMonth(subtractMonths(today(), 2))
          AND toDate(transaction_date) <= today()
          AND internal_transaction_type NOT IN (
            'commission_transfer', 'cash_investment', 'loyalty_reward', 'user_core_wallet_transfer',
            'core_wallet_user_transfer', 'system_user_transfer', 'burn_emoney_transfer',
            'regular_commission_top_up_transfer', 'sub_commission_top_up_transfer', 'self_wallet_transfer',
            'exchange_transaction', 'agent_revenue_transfer', 'agent_revenue_self_transfer',
            'agent_reward_for_kyc', 'checker_to_receiver_transfer', 'commission_transfer_to_company',
            'commission_transfer_to_individual', 'commission_wallet_top_up', 'lottery_rewards_hold',
            'loyalty_points_investment', 'mgm_loyalty_reward', 'pending_to_receiver_transfer', 'sharing_transfer'
          )
    ),
    all_kycs AS (
        SELECT toDate(t1.created_at) AS activity_date, toHour(t1.created_at) + 1 AS hrs, t2.organization_id AS org_id, count(*) AS total
        FROM (
            SELECT created_at, agent_kyc_id
            FROM `prod-data-warehouse`.core_kyc FINAL
            WHERE status = 'Approved'
              AND toDate(created_at) >= toStartOfMonth(subtractMonths(today(), 2))
              AND toDate(created_at) <= today()
        ) AS t1
        JOIN org_members AS t2 ON t1.agent_kyc_id = t2.id
        GROUP BY activity_date, hrs, org_id
    ),
    all_onboarded AS (
        SELECT toDate(individual_referred_date) AS activity_date, toHour(individual_referred_date) + 1 AS hrs, t2.organization_id AS org_id, count(*) AS total
        FROM `prod-data-warehouse_derived`.onboarding_type_for_individuals AS t1
        JOIN org_members AS t2 ON t1.individual_referred_agent_id = t2.id
        WHERE toDate(individual_referred_date) >= toStartOfMonth(subtractMonths(today(), 2))
          AND toDate(individual_referred_date) <= today()
        GROUP BY activity_date, hrs, org_id
    ),
    sent AS (
        SELECT activity_date, hrs, sender_serial AS serial, internal_transaction_type = 'agent_top_up_transfer' AS is_top_up,
               count(*) AS total, sum(gross_amount) AS total_trx_v
        FROM all_trx
        GROUP BY activity_date, hrs, serial, is_top_up
    ),
    agent_events AS (
        SELECT t.activity_date AS activity_date, t.hrs AS hrs, a.phone_number AS phone_number, a.org_id AS org_id,
               if(t.is_top_up, 'top_ups', 'other_trx') AS activity_type, t.total AS total_count, t.total_trx_v AS total_trx_v
        FROM all_agents AS a
        JOIN sent AS t ON a.wallet = t.serial
        UNION ALL
        SELECT t.activity_date, t.hrs, a.phone_number, a.org_id, 'withdrawals', t.total, t.total_trx_v
        FROM all_agents AS a
        JOIN (
            SELECT activity_date, hrs, receiver_serial, count(*) AS total, sum(gross_amount) AS total_trx_v
            FROM all_trx
            WHERE internal_transaction_type = 'agent_withdrawal_transfer'
            GROUP BY activity_date, hrs, receiver_serial
        ) AS t ON a.wallet = t.receiver_serial
        UNION ALL
        SELECT k.activity_date, k.hrs, a.phone_number, a.org_id, 'kycs', k.total, 0
        FROM all_agents AS a
        JOIN all_kycs AS k ON a.org_id = k.org_id
        UNION ALL
        SELECT o.activity_date, o.hrs, a.phone_number, a.org_id, 'onboarded', o.total, 0
        FROM all_agents AS a
        JOIN all_onboarded AS o ON a.org_id = o.org_id
    ),
    received AS (
        SELECT activity_date, hrs, receiver_serial, sender_serial, internal_transaction_type = 'agent_top_up_transfer' AS is_top_up,
               count(*) AS total, sum(gross_amount) AS total_trx_v
        FROM all_trx
        GROUP BY activity_date, hrs, receiver_serial, sender_serial, is_top_up
    ),
    received_events AS (
        SELECT t.activity_date AS activity_date, t.hrs AS hrs, e.user_type AS user_type, e.phone_number AS phone_or_name,
               t.sender_serial AS sender_serial, t.total AS total, t.total_trx_v AS total_trx_v
        FROM all_ents AS e
        JOIN received AS t ON e.wallet = t.receiver_serial
        WHERE NOT t.is_top_up
        UNION ALL
        SELECT t.activity_date, t.hrs, m.user_type, m.business_name, t.sender_serial, t.total, t.total_trx_v
        FROM all_merch AS m
        JOIN received AS t ON m.wallet = t.receiver_serial
    ),
    received_located AS (
        SELECT
            r.activity_date AS activity_date, r.hrs AS hrs, r.user_type AS user_type, r.phone_or_name AS phone_or_name,
            l.gps_coordinates AS gps_coordinates, l.longitude AS longitude, l.latitude AS latitude,
            l.region AS region, l.prefecture AS prefecture, l.commune AS commune,
            r.total AS total, r.total_trx_v AS total_trx_v
        FROM received_events AS r
        JOIN (SELECT organization_id, serial FROM `prod-data-warehouse`.core_emitent_coin FINAL) AS ec ON ec.serial = r.sender_serial
        LEFT JOIN org_location AS l ON l.organization_id = ec.organization_id AND r.activity_date = l.activity_date AND r.hrs = l.hrs
    )

    SELECT a.activity_date AS activity_date, a.hrs AS hrs, u.user_type AS user_type, u.phone_number AS phone_or_name,
           a.gps_coordinates AS gps_coordinates, a.longitude AS longitude, a.latitude AS latitude,
           a.region AS region, a.prefecture AS prefecture, a.commune AS commune,
           a.activity_type AS activity_type, toUInt64(a.total_logins) AS total_count, toFloat64(0) AS total_trx_v
    FROM apigsm AS a
    JOIN all_inds AS u ON a.member_id = u.member_id

    UNION ALL
    SELECT t.activity_date, t.hrs, u.user_type, u.phone_number,
           if(a.gps_coordinates = '', 'no coordinates', a.gps_coordinates), a.longitude, a.latitude,
           a.region, a.prefecture, a.commune,
           'trx', t.total, t.total_trx_v
    FROM all_inds AS u
    JOIN (SELECT activity_date, hrs, serial, sum(total) AS total, sum(total_trx_v) AS total_trx_v FROM sent GROUP BY activity_date, hrs, serial) AS t ON u.wallet = t.serial
    LEFT JOIN apigsm AS a ON a.member_id = u.member_id AND t.activity_date = a.activity_date AND t.hrs = a.hrs

    UNION ALL
    SELECT a.activity_date, a.hrs, u.user_type, u.phone_number,
           a.gps_coordinates, a.longitude, a.latitude, a.region, a.prefecture, a.commune,
           a.activity_type, a.total_logins, 0
    FROM apigsm AS a
    JOIN org_members AS om ON a.member_id = om.id
    JOIN all_agents AS u ON om.organization_id = u.org_id

    UNION ALL
    SELECT e.activity_date, e.hrs, 'agent', e.phone_number,
           if(l.gps_coordinates = '', 'no coordinates', l.gps_coordinates), l.longitude, l.latitude,
           l.region, l.prefecture, l.commune,
           e.activity_type, e.total_count, e.total_trx_v
    FROM agent_events AS e
    LEFT JOIN org_location AS l ON l.organization_id = e.org_id AND e.activity_date = l.activity_date AND e.hrs = l.hrs

    UNION ALL
    SELECT a.activity_date, a.hrs, u.user_type, u.phone_number,
           a.gps_coordinates, a.longitude, a.latitude, a.region, a.prefecture, a.commune,
           a.activity_type, a.total_logins, 0
    FROM apigsm AS a
    JOIN all_ents AS u ON a.member_id = u.member_id

    UNION ALL
    SELECT t.activity_date, t.hrs, u.user_type, u.phone_number,
           if(a.gps_coordinates = '', 'no coordinates', a.gps_coordinates), a.longitude, a.latitude,
           a.region, a.prefecture, a.commune,
           'sender_trx', t.total, t.total_trx_v
    FROM all_ents AS u
    JOIN (SELECT * FROM sent WHERE NOT is_top_up) AS t ON u.wallet = t.serial
    LEFT JOIN apigsm AS a ON a.member_id = u.member_id AND t.activity_date = a.activity_date AND t.hrs = a.hrs

    UNION ALL
    SELECT activity_date, hrs, user_type, phone_or_name,
           if(countIf(gps_coordinates != '') > 0, anyIf(gps_coordinates, gps_coordinates != ''), 'no coordinates'),
           anyIf(longitude, longitude != 0), anyIf(latitude, latitude != 0),
           anyIf(region, region != ''), anyIf(prefecture, prefecture != ''), anyIf(commune, commune != ''),
           'receiver_trx', sum(total), sum(total_trx_v)
    FROM received_located
    GROUP BY activity_date, hrs, user_type, phone_or_name
    """

@app.cell(cell_id='UTGuoGPp')
def load_daily_activity():
    daily_df = cee.sql(f"""
    SELECT toDate32(activity_date) AS day, hrs, user_type, activity_type,
           sum(total_count) AS events, sum(total_trx_v) AS value_gnf,
           count() AS row_count, countIf(latitude IS NOT NULL AND latitude != 0) AS located_rows
    FROM ({activity_sql}) WHERE activity_date < today()
    GROUP BY day, hrs, user_type, activity_type
    """, datasource="Clickhouse", output=False)
    daily_df["day"] = pd.to_datetime(daily_df["day"])
    _u = {"ind": "Individual", "agent": "Agent", "ent": "Entrepreneur", "mer_group": "Group merchant", "mer_non_group": "Other merchant"}
    _a = {"logins": "GPS pings", "trx": "Sent", "sender_trx": "Sent", "receiver_trx": "Received", "top_ups": "Top-ups", "withdrawals": "Withdrawals", "other_trx": "Other sent", "kycs": "KYCs approved", "onboarded": "Onboarded"}
    daily_df["segment"] = daily_df["user_type"].map(_u)
    daily_df["activity"] = daily_df["activity_type"].map(_a)
    daily_df["flow"] = daily_df["segment"] + " - " + daily_df["activity"]

@app.cell(cell_id='iToyiet3')
def compare_month_to_date():
    last_day = daily_df["day"].max()
    _start = last_day.replace(day=1)
    _prev_start = _start - pd.DateOffset(months=1)
    _prev_end = min(_prev_start + (last_day - _start), _start - pd.Timedelta(days=1))
    period_label = f"{_start:%d %b} to {last_day:%d %b %Y}"
    prior_label = f"{_prev_start:%d %b} to {_prev_end:%d %b}"
    _cur = daily_df[daily_df["day"].between(_start, last_day)].groupby("flow")[["events", "value_gnf"]].sum()
    _prev = daily_df[daily_df["day"].between(_prev_start, _prev_end)].groupby("flow")[["events", "value_gnf"]].sum()
    mtd_df = _cur.join(_prev, rsuffix="_prior", how="outer").fillna(0).reset_index()
    mtd_df["events_change_pct"] = (mtd_df["events"] / mtd_df["events_prior"] - 1) * 100
    mtd_df["value_change_pct"] = (mtd_df["value_gnf"] / mtd_df["value_gnf_prior"] - 1) * 100

@app.cell(cell_id='MRLcH27y', layout=(0, 3, 24, 5))
def show_kpis():
    from code_execution_environment._runtime._output.hypertext import Html

    def _card(title, flow, col):
        _r = mtd_df.set_index("flow").loc[flow]
        _v, _p = _r[col], _r[col + "_prior"]
        _text = (f"{_v/1e9:,.1f}bn" if _v >= 1e9 else f"{_v/1e6:,.1f}m") if col == "value_gnf" else f"{_v:,.0f}"
        _chg = (_v / _p - 1) * 100 if _p else 0
        _col = "#32B8C6" if _chg >= 0 else "#C0152F"
        return f'<div class="c"><div>{title}</div><div class="v">{_text}</div><div style="color:{_col}">{_chg:+.1f}% vs prior</div></div>'

    Html(f"""<style>.wa-kpi {{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
    .wa-kpi .c {{border:1px solid #626C7155;border-radius:8px;padding:10px 14px}}
    .wa-kpi .v {{font-size:28px;font-weight:600;color:#21808D}}</style>
    <div><b>{period_label}</b> compared with {prior_label}</div>
    <div class="wa-kpi">
    {_card("Agent top-up value (GNF)", "Agent - Top-ups", "value_gnf")}
    {_card("Agent withdrawal value (GNF)", "Agent - Withdrawals", "value_gnf")}
    {_card("Individual sent value (GNF)", "Individual - Sent", "value_gnf")}
    {_card("Other merchant received (GNF)", "Other merchant - Received", "value_gnf")}
    {_card("Customers onboarded by agents", "Agent - Onboarded", "events")}
    {_card("KYCs approved", "Agent - KYCs approved", "events")}
    </div>""")

@app.cell(cell_id='6KAo3vcK', layout=(0, 8, 12, 9))
def plot_agent_cash_trend():
    _d = daily_df[daily_df["flow"].isin(["Agent - Top-ups", "Agent - Withdrawals"])].groupby(["day", "activity"], as_index=False)["value_gnf"].sum()
    alt.Chart(_d).mark_line().encode(
        x=alt.X("day:T", title=None), y=alt.Y("value_gnf:Q", title="GNF", axis=alt.Axis(format="~s")),
        color=alt.Color("activity:N", title=None, scale=alt.Scale(range=["#21808D", "#5B6FD6"])),
        tooltip=["day:T", "activity", alt.Tooltip("value_gnf:Q", format=",.0f")]
    ).properties(title="Daily agent top-ups and withdrawals")

@app.cell(cell_id='9RIxM9Zm', layout=(12, 8, 12, 9))
def plot_payment_trend():
    _d = daily_df[daily_df["flow"].isin(["Individual - Sent", "Other merchant - Received"])].groupby(["day", "flow"], as_index=False)["value_gnf"].sum()
    alt.Chart(_d).mark_line().encode(
        x=alt.X("day:T", title=None), y=alt.Y("value_gnf:Q", title="GNF", axis=alt.Axis(format="~s")),
        color=alt.Color("flow:N", title=None, scale=alt.Scale(range=["#21808D", "#7B4FA3"])),
        tooltip=["day:T", "flow", alt.Tooltip("value_gnf:Q", format=",.0f")]
    ).properties(title="Daily individual sent and other merchant received")

@app.cell(cell_id='vJFqLuoQ', layout=(0, 17, 24, 10))
def show_flow_comparison():
    mtd_df.sort_values("events", ascending=False).rename(columns={"flow": "Segment and activity", "events": "Events", "value_gnf": "Value GNF", "events_prior": "Events prior", "value_gnf_prior": "Value prior GNF", "events_change_pct": "Events change %", "value_change_pct": "Value change %"}).round(1)

@app.cell(cell_id='gnrrLd0b', layout=(0, 27, 12, 2))
def choose_segment():
    segment_picker = cee.ui.dropdown(options=["Agent", "Individual", "Entrepreneur", "Group merchant", "Other merchant"], value="Agent", label="Segment for hourly pattern and map")
    segment_picker

@app.cell(cell_id='jYrw7J07', layout=(0, 45, 24, 9))
def plot_hourly_pattern():
    _d = daily_df[daily_df["segment"] == segment_picker.value].copy()
    _d["weekday"] = _d["day"].dt.strftime("%a")
    _d["hour"] = (_d["hrs"].astype(int) - 1).map(lambda h: f"{h:02d}")
    _d = _d.groupby(["weekday", "hour"], as_index=False)["events"].sum()
    alt.Chart(_d).mark_rect().encode(
        x=alt.X("hour:O", title="Hour of day (UTC)"), y=alt.Y("weekday:O", title=None, sort=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]),
        color=alt.Color("events:Q", scale=alt.Scale(range=["#E8F4F5", "#21808D"])), tooltip=["weekday", "hour", "events"]
    ).properties(title=f"{segment_picker.value}: activity by weekday and hour")

@app.cell(cell_id='sUSEn-yc')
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

@app.cell(cell_id='bT5R1--O')
def load_locations():
    location_df = cee.sql(f"""
    SELECT user_type, if(activity_type = 'logins', 'GPS pings', 'Transactions and field actions') AS measure,
           round(assumeNotNull(latitude), 2) AS lat, round(assumeNotNull(longitude), 2) AS lon, sum(total_count) AS events
    FROM ({activity_sql})
    WHERE activity_date < today() AND latitude BETWEEN 7 AND 13 AND longitude BETWEEN -15.5 AND -7.5
    GROUP BY user_type, measure, lat, lon
    """, datasource="Clickhouse", output=False)

@app.cell(cell_id='-TATz8Uz', layout=(12, 27, 12, 2))
def choose_map_measure():
    measure_picker = cee.ui.dropdown(options=["Transactions and field actions", "GPS pings"], value="Transactions and field actions", label="Map measure")
    measure_picker

@app.cell(cell_id='5kqTr-Pa')
def assign_location_regions():
    import numpy as np
    from matplotlib.path import Path

    _c = location_df.copy()
    _pts = _c[["lon", "lat"]].to_numpy()
    _names = np.array(list(guinea_outlines), dtype=object)
    _region = np.full(len(_c), None, dtype=object)
    for _n in _names:
        _region[Path(guinea_outlines[_n]).contains_points(_pts) & (_region == None)] = _n
    # Points just outside the simplified outline (coast, islands) go to the nearest region within about 10 km
    _gap = np.stack([np.min(np.linalg.norm(_pts[:, None, :] - np.array(guinea_outlines[_n])[None, :, :], axis=2), axis=1) for _n in _names], axis=1)
    _near = (_region == None) & (_gap.min(axis=1) <= 0.1)
    _region[_near] = _names[_gap.argmin(axis=1)][_near]
    _c["region"] = _region
    location_region_df = _c

@app.cell(cell_id='x2GYSVi8', layout=(0, 29, 24, 16))
def plot_location_map():
    _code = {"Agent": "agent", "Individual": "ind", "Entrepreneur": "ent", "Group merchant": "mer_group", "Other merchant": "mer_non_group"}[segment_picker.value]
    map_points_df = location_region_df[(location_region_df["user_type"] == _code) & (location_region_df["measure"] == measure_picker.value)].dropna(subset=["region"])
    region_map_df = map_points_df.groupby("region")["events"].sum().reindex(list(guinea_outlines), fill_value=0).reset_index()
    region_map_df["share_pct"] = 100 * region_map_df["events"] / max(region_map_df["events"].sum(), 1)
    _shapes = [{"type": "Feature", "properties": {"region": r.region},
                "geometry": {"type": "Polygon", "coordinates": [guinea_outlines[r.region] + guinea_outlines[r.region][:1]]},
                "events": int(r.events), "share_pct": float(r.share_pct)} for r in region_map_df.itertuples()]
    _spots = {"Boké": (-13.9, 11.2), "Conakry": (-14.35, 9.25), "Faranah": (-10.65, 10.2), "Kankan": (-9.2, 10.5),
              "Kindia": (-13.05, 10.15), "Labé": (-12.0, 11.75), "Mamou": (-12.0, 10.65), "Nzérékoré": (-9.0, 8.35)}
    _labels = region_map_df.assign(lon=[_spots[r][0] for r in region_map_df.region], lat=[_spots[r][1] for r in region_map_df.region],
                                   label=[f"{r.region} {r.share_pct:.0f}%" for r in region_map_df.itertuples()])
    _areas = alt.Chart(alt.Data(values=_shapes)).mark_geoshape(stroke="#626C71", strokeWidth=1).encode(
        color=alt.Color("events:Q", title="Events", scale=alt.Scale(range=["#E8F4F5", "#21808D"])),
        tooltip=[alt.Tooltip("properties.region:N", title="Region"), alt.Tooltip("events:Q", format=","), alt.Tooltip("share_pct:Q", title="Share %", format=".1f")])
    _points = alt.Chart(map_points_df).mark_circle(color="#E68161", opacity=0.6).encode(
        longitude="lon:Q", latitude="lat:Q", size=alt.Size("events:Q", title="Events at location", scale=alt.Scale(range=[8, 500])),
        tooltip=["region", "lat", "lon", alt.Tooltip("events:Q", format=",")])
    _halo = alt.Chart(_labels).mark_text(fontWeight="bold", fontSize=13, stroke="#fff", strokeWidth=4).encode(longitude="lon:Q", latitude="lat:Q", text="label:N")
    _text = alt.Chart(_labels).mark_text(fontWeight="bold", fontSize=13, color="#111").encode(longitude="lon:Q", latitude="lat:Q", text="label:N")
    (_areas + _points + _halo + _text).project("mercator").properties(title=f"{segment_picker.value}: {measure_picker.value.lower()} by region", height=560).configure_view(strokeWidth=0)

@app.cell(cell_id='CdHwfrmn', layout=(0, 54, 12, 9))
def plot_location_coverage():
    coverage_df = daily_df[daily_df["activity"] != "GPS pings"].groupby("flow", as_index=False)[["row_count", "located_rows"]].sum()
    coverage_df["located_pct"] = coverage_df["located_rows"] / coverage_df["row_count"] * 100
    alt.Chart(coverage_df).mark_bar(color="#21808D").encode(
        y=alt.Y("flow:N", sort="-x", title=None), x=alt.X("located_pct:Q", title="% of hourly rows with a location"),
        tooltip=["flow", alt.Tooltip("located_pct:Q", format=".1f"), "row_count"]
    ).properties(title="How much activity can be placed on the map")

@app.cell(cell_id='1lGjyYKo', layout=(12, 54, 12, 9))
def load_top_agents():
    top_agents_df = cee.sql(f"""
    SELECT concat(substring(phone_or_name, 1, 3), '****', right(phone_or_name, 3)) AS agent_masked,
           sumIf(total_trx_v, activity_type = 'top_ups') AS top_up_value_gnf,
           sumIf(total_trx_v, activity_type = 'withdrawals') AS withdrawal_value_gnf,
           sumIf(total_count, activity_type = 'onboarded') AS onboarded,
           sumIf(total_count, activity_type = 'kycs') AS kycs
    FROM ({activity_sql})
    WHERE user_type = 'agent' AND activity_date >= toStartOfMonth(today()) AND activity_date < today()
    GROUP BY phone_or_name ORDER BY top_up_value_gnf DESC LIMIT 15
    """, datasource="Clickhouse", output=False)
    top_agents_df

@app.cell(cell_id='4W_6pCZc', layout=(0, 63, 24, 11))
def summarize_findings():
    _m = mtd_df.set_index("flow")
    _t, _w = _m.loc["Agent - Top-ups"], _m.loc["Agent - Withdrawals"]
    _k, _o = _m.loc["Agent - KYCs approved"], _m.loc["Agent - Onboarded"]
    _c = coverage_df["located_pct"]
    _top = region_map_df.sort_values("events", ascending=False).iloc[0]
    cee.md(f"""## Findings ({period_label} vs {prior_label})
    - Agent top-up value was GNF {_t.value_gnf/1e9:,.1f}bn ({_t.value_change_pct:+.0f}%). Withdrawal value was GNF {_w.value_gnf/1e9:,.1f}bn ({_w.value_change_pct:+.0f}%), with {_w.events_change_pct:+.0f}% more withdrawals.
    - Customers onboarded by agents changed {_o.events_change_pct:+.0f}%, while KYCs approved changed {_k.events_change_pct:+.0f}%. The two measure different things, but the gap is worth checking with the KYC team.
    - Location is the weakest part of the data: only {_c.min():.0f}% to {_c.max():.0f}% of hourly transaction, KYC and onboarding rows can be placed on the map. Treat the map as a sample, not full coverage.
    - Source region names are empty, so the map assigns regions from latitude and longitude. {_top.region} holds {_top.share_pct:.0f}% of located events for the segment and measure selected on the map (all three months, excluding today).

    ## Recommendations
    1. Ask the app team why most app records arrive without GPS coordinates and without region names.
    2. Review the change in withdrawals with agent operations, including whether agents have enough cash.

    ## How to read this
    - "GPS pings" are app records that carry coordinates, not all logins.
    - "Onboarded" and "KYCs approved" include only organisations with an agent cash wallet.
    - Agent activity excludes commission, revenue and other internal transfers listed in the saved query.
    - Phone numbers are masked here. The saved query itself returns full phone numbers, so limit who can use it.""")


app.run()


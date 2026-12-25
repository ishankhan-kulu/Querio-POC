-- name: User Activity
-- description: Hourly wallet activity with GPS location for individuals, agents, entrepreneurs and merchants (logins, transactions, top-ups, withdrawals, KYCs, onboardings), for the current month and the previous two. Use for /user-activity, user activity, activity maps, field activity or agent activity by hour.
-- context: reference

-- Grain: one row per activity date, hour (1-24), user, activity type (login rows
-- are per member per hour). total_count = events; total_trx_v = value in GNF.
-- Rules for using it:
--   * Do NOT add value or count across all segments: one transaction can appear
--     for both its sender and its receiver.
--   * phone_or_name holds phone numbers (business name for merchants). Mask phone
--     numbers in anything shared, unless the user needs them for follow-up.
--   * Location is the latest GPS ping of the member (or of any member of the
--     organisation) in the same hour; otherwise 'no coordinates'.
--   * region, prefecture and commune were empty in Oct-Dec 2026 data.
--   * No transaction success filter is applied.
--   * Aggregate in an outer query: SELECT ... FROM ( <this query> ).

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
-- One location per organisation and hour. Safeguard so that counts and values
-- are not repeated if several members of an organisation ping in the same hour.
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
-- One row per agent wallet: some wallets are listed under two phone numbers,
-- which would otherwise count their activity twice.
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
-- Sender-side totals per wallet and hour
sent AS (
    SELECT activity_date, hrs, sender_serial AS serial, internal_transaction_type = 'agent_top_up_transfer' AS is_top_up,
           count(*) AS total, sum(gross_amount) AS total_trx_v
    FROM all_trx
    GROUP BY activity_date, hrs, serial, is_top_up
),
-- Agent events that need the organisation's location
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
-- Money received by entrepreneurs and merchants, located at the SENDER's organisation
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

-- Individuals: logins
SELECT a.activity_date AS activity_date, a.hrs AS hrs, u.user_type AS user_type, u.phone_number AS phone_or_name,
       a.gps_coordinates AS gps_coordinates, a.longitude AS longitude, a.latitude AS latitude,
       a.region AS region, a.prefecture AS prefecture, a.commune AS commune,
       a.activity_type AS activity_type, toUInt64(a.total_logins) AS total_count, toFloat64(0) AS total_trx_v
FROM apigsm AS a
JOIN all_inds AS u ON a.member_id = u.member_id

UNION ALL
-- Individuals: transactions sent
SELECT t.activity_date, t.hrs, u.user_type, u.phone_number,
       if(a.gps_coordinates = '', 'no coordinates', a.gps_coordinates), a.longitude, a.latitude,
       a.region, a.prefecture, a.commune,
       'trx', t.total, t.total_trx_v
FROM all_inds AS u
JOIN (SELECT activity_date, hrs, serial, sum(total) AS total, sum(total_trx_v) AS total_trx_v FROM sent GROUP BY activity_date, hrs, serial) AS t ON u.wallet = t.serial
LEFT JOIN apigsm AS a ON a.member_id = u.member_id AND t.activity_date = a.activity_date AND t.hrs = a.hrs

UNION ALL
-- Agents: logins
SELECT a.activity_date, a.hrs, u.user_type, u.phone_number,
       a.gps_coordinates, a.longitude, a.latitude, a.region, a.prefecture, a.commune,
       a.activity_type, a.total_logins, 0
FROM apigsm AS a
JOIN org_members AS om ON a.member_id = om.id
JOIN all_agents AS u ON om.organization_id = u.org_id

UNION ALL
-- Agents: top-ups, withdrawals, other transactions, KYCs, onboardings
SELECT e.activity_date, e.hrs, 'agent', e.phone_number,
       if(l.gps_coordinates = '', 'no coordinates', l.gps_coordinates), l.longitude, l.latitude,
       l.region, l.prefecture, l.commune,
       e.activity_type, e.total_count, e.total_trx_v
FROM agent_events AS e
LEFT JOIN org_location AS l ON l.organization_id = e.org_id AND e.activity_date = l.activity_date AND e.hrs = l.hrs

UNION ALL
-- Entrepreneurs: logins
SELECT a.activity_date, a.hrs, u.user_type, u.phone_number,
       a.gps_coordinates, a.longitude, a.latitude, a.region, a.prefecture, a.commune,
       a.activity_type, a.total_logins, 0
FROM apigsm AS a
JOIN all_ents AS u ON a.member_id = u.member_id

UNION ALL
-- Entrepreneurs: transactions sent (excluding agent top-ups)
SELECT t.activity_date, t.hrs, u.user_type, u.phone_number,
       if(a.gps_coordinates = '', 'no coordinates', a.gps_coordinates), a.longitude, a.latitude,
       a.region, a.prefecture, a.commune,
       'sender_trx', t.total, t.total_trx_v
FROM all_ents AS u
JOIN (SELECT * FROM sent WHERE NOT is_top_up) AS t ON u.wallet = t.serial
LEFT JOIN apigsm AS a ON a.member_id = u.member_id AND t.activity_date = a.activity_date AND t.hrs = a.hrs

UNION ALL
-- Entrepreneurs and merchants: transactions received
SELECT activity_date, hrs, user_type, phone_or_name,
       if(countIf(gps_coordinates != '') > 0, anyIf(gps_coordinates, gps_coordinates != ''), 'no coordinates'),
       anyIf(longitude, longitude != 0), anyIf(latitude, latitude != 0),
       anyIf(region, region != ''), anyIf(prefecture, prefecture != ''), anyIf(commune, commune != ''),
       'receiver_trx', sum(total), sum(total_trx_v)
FROM received_located
GROUP BY activity_date, hrs, user_type, phone_or_name

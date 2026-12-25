---
name: Metric Definitions
description: Business and technical definitions of metrics, organised by section. Currently covers revenue and finance (gross revenue, commission cost, net revenue, margin, payment volume, take rate, active users, loyalty payouts) and comparison periods. Use when building, checking or explaining these metrics.
---

# Metric Definitions

Each section covers one subject area. Add new areas as new top-level sections.

# Revenue and finance

**Status: draft, pending business sign-off.** These definitions record how the
Revenue and Finance Report calculates each metric today. Amounts are in GNF.

## Rules that apply to every metric

| Topic | Business definition | Technical definition |
| --- | --- | --- |
| Source | The wallet transaction history | `` `prod-data-warehouse_derived`.transaction_history `` |
| Date | A transaction belongs to the day of its transaction date | `transaction_date` |
| Today | Today is left out because the day is not complete | `toDate(transaction_date) < today()` |
| Data quality | Records flagged as invalid are counted | No filter on `valid_row` |
| Status | No check for successful, failed or reversed transactions | No status filter |

## Metrics

### Business definitions

| Metric | Business definition |
| --- | --- |
| Gross revenue | Fees and commissions the wallet earns on transactions |
| Commission cost | Commissions the wallet pays out to agents and partners |
| Net revenue | What is left of gross revenue after commissions paid |
| Net margin | Share of gross revenue kept after commissions |
| Loyalty payouts | Value paid out to users from loyalty points |
| Contribution after loyalty | Net revenue left after loyalty payouts. Other operating costs are not deducted |
| Payment volume | Total value of user transactions. Internal float movements are excluded |
| Transactions | Number of user transactions |
| Active users | Unique senders (individuals, businesses, agents and others) with at least one user transaction in the period |
| Take rate | Revenue earned for each unit of payment volume |
| Net revenue per active user | Average net revenue for each active user |
| Average transaction value | Average value of one user transaction |

### Technical definitions

| Metric | Columns | Calculation |
| --- | --- | --- |
| Gross revenue | `commission_in_amount` | `SUM(commission_in_amount)` over all transaction categories |
| Commission cost | `commission_out_amount` | `SUM(COALESCE(commission_out_amount, 0))` over all transaction categories |
| Net revenue | `commission_in_amount`, `commission_out_amount` | Gross revenue - Commission cost |
| Net margin | As above | Net revenue / Gross revenue |
| Loyalty payouts | `gross_amount`, `transaction_type` | `SUM(gross_amount)` where `transaction_type = 'KL2P'` |
| Contribution after loyalty | As above | Net revenue - Loyalty payouts |
| Payment volume | `gross_amount`, `category_remark` | `SUM(gross_amount)` where `category_remark = 'User Transaction'` |
| Transactions | `category_remark` | Count of rows where `category_remark = 'User Transaction'` |
| Active users | `sender_org_id`, `category_remark` | `uniqExact(sender_org_id)` where `category_remark = 'User Transaction'`, over the whole period (approach: do not add up daily counts) |
| Take rate | `commission_in_amount`, `gross_amount` | Gross revenue / Payment volume |
| Net revenue per active user | As above | Net revenue / Active users |
| Average transaction value | `gross_amount`, `category_remark` | Payment volume / Transactions |

## Breakdowns

| Breakdown | Business definition | Technical definition |
| --- | --- | --- |
| Transaction type | Results by kind of transaction, for example E2B (entrepreneur to business) | `transaction_type`; blank shown as `Unmapped` |
| Sender segment | Results by the kind of user sending | `sender_user_type_abbr`: `P` Individual, `E` Entrepreneur, `B` Business, `A` Agent, `SA` Super agent, `AFS` Agent foot soldier, `APU` Agent portal user, `K` Cashier, `KSA` KSA, anything else Other |
| Month | Results by calendar month, complete months only | Start of month of `transaction_date` |

## Comparison periods

"Latest day" is the most recent day of data before today.

### Business definitions

| Selection | What is compared |
| --- | --- |
| Last completed year | The previous calendar year against the current year so far |
| Last completed quarter | The previous quarter against the current quarter so far |
| Last completed month | The previous month against the current month so far |
| YTD | This year so far against the same dates last year |

The percentage change is like-for-like: it compares the same amount of elapsed
time, so a full period is not judged against a partial one.

### Technical definitions

| Selection | Comparison period | Current period | Window used for the change |
| --- | --- | --- | --- |
| Last completed year | Previous calendar year | 1 Jan to latest day | Previous year, 1 Jan to the same calendar date |
| Last completed quarter | Previous quarter | Quarter start to latest day | Previous quarter start plus the same number of days, capped at its end |
| Last completed month | Previous month | Month start to latest day | Previous month start plus the same number of days, capped at its end |
| YTD | Previous year, 1 Jan to the same date | 1 Jan to latest day | Same as the comparison period |

Change = (Current - Window) / ABS(Window). For net margin and take rate, change =
Current - Window, in percentage points.

## Open points for business sign-off

These differ from the Transaction Dashboard Specification or need confirmation.

1. The specification counts successful transactions only. No success filter is applied here.
2. The specification defines monthly active users over the last 30 days. Active users here covers the selected period.
3. The specification defines contribution margin as net revenue minus direct operating costs. Only loyalty payouts are deducted here.
4. Should records flagged invalid be counted?
5. Gross revenue covers all transaction categories, while payment volume covers user transactions only. Should take rate use the same scope for both?
6. Should loyalty points issued (`Loyalty Points Issue`) count as a loyalty cost?

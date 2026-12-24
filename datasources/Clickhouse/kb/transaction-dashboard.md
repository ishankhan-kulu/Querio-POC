---
name: Transaction Dashboard Specification
description: Digital wallet metric definitions and the daily, weekly and monthly dashboard specs with visualisation and colour guidance. Use when defining or calculating wallet metrics or building transaction, CICO, agent, merchant, treasury, reconciliation, CX or financial dashboards.
context: always
---

# Transaction Dashboard

This is the go-to reference for wallet KPIs and dashboards. Follow its metric
definitions, dashboard structure, visualisation guidance and colour palette in
every KPI, chart or dashboard analysis of wallet data.

Source: https://viditec.atlassian.net/wiki/spaces/PYMNTS/pages/982515732/Transaction+Dashboard

| Field | Value |
| --- | --- |
| **Product / Feature** | Transaction Monitoring |
| **Prepared By** |  |
| **Date** |  |
| **Status** |  |
| **Decider** |  |
| **Accountable** |  |
| **Responsible** |  |
| **Consulted** |  |
| **Informed** |  |
| **Development Cost** |  |
| **Due Date** |  |
| **Time for Impact** |  |

## Executive Summary

We are looking at tracking financial metrics to track day-to-day for financial operations when running a digital wallet:

1. Real-time operational health monitoring
2. Financial performance and unit economics tracking
3. Regulatory compliance and reporting
4. Agent network liquidity and performance
5. Reconciliation across multiple bridges (banks, processors, agents, billers)
6. Customer experience and support quality

**Note:** Fraud monitoring is out of scope right now, as we have yet to develop and define what constitutes a fraudulent transaction.

## Metric Framework

| Category | Metric | Definition |
| --- | --- | --- |
| Core Growth & Usage | Monthly Active Users (MAU) | Unique users with ≥1 successful transaction in last 30 days |
| Core Growth & Usage | Daily Active Users (DAU) | Unique users with ≥1 successful transaction today |
| Core Growth & Usage | Gross Payment Volume (GPV) | Total value of all successful transactions |
| Core Growth & Usage | Transactions per Active User | Average transactions per active user |
| Core Growth & Usage | Average Transaction Value (ATV) | Average value per successful transaction |
| Core Growth & Usage | User Acquisition | New KYC-approved, transacting users |
| Core Growth & Usage | Churn Rate | Share of previously active users becoming inactive |
| Core Growth & Usage | Accounts by KYC Tier | Count and share per tier |
| Core Growth & Usage | Tier Limit Utilisation | Usage vs. allowed volume per tier |
| Cash In / Cash Out (CICO) | Cash-in Volume (CIV) | Total value of cash → wallet transactions |
| Cash In / Cash Out (CICO) | Cash-out Volume (COV) | Total value of wallet → cash transactions |
| Cash In / Cash Out (CICO) | CICO Share of GPV | CICO as a proportion of total volume |
| Cash In / Cash Out (CICO) | Net CICO Position | Net direction of cash flow |
| Cash In / Cash Out (CICO) | CICO Failure Rate | Share of CICO attempts that fail |
| Cash In / Cash Out (CICO) | Cash-through Ratio | Funds exiting as cash within X days |
| Cash In / Cash Out (CICO) | OTC vs Account Usage | Over-the-counter vs. registered usage |
| Agent Network Liquidity | Total Agents | Number of registered agents |
| Agent Network Liquidity | Active Agents | Agents with ≥1 tx in last N days |
| Agent Network Liquidity | Active-Agent Ratio | Share of agents that are active |
| Agent Network Liquidity | CIV per Active Agent | Average cash-in volume per agent |
| Agent Network Liquidity | COV per Active Agent | Average cash-out volume per agent |
| Agent Network Liquidity | Agent Liquidity Adequacy | % of cash-outs succeeding at first agent |
| Agent Network Liquidity | Agent Commission Cost | Total commissions paid to agents |
| Agent Network Liquidity | Agent CICO Margin per $1 | Net CICO revenue after commissions |
| Merchants & Entrepreneurs | Registered Merchant GPV | Total payments to onboarded merchants |
| Merchants & Entrepreneurs | Merchant Take Rate | Net revenue per $1 of merchant GPV |
| Merchants & Entrepreneurs | Active Registered Merchants | Merchants with ≥1 tx in last N days |
| Merchants & Entrepreneurs | Merchant Dispute Rate | Disputes as % of merchant transactions |
| Financial Performance | ARPU (per active user) | Average net revenue per active user |
| Financial Performance | Revenue per Transaction | Average net revenue per tx |
| Financial Performance | Cost per Transaction | Average variable cost per tx |
| Financial Performance | Gross Margin per $1 of GPV | Net revenue as fraction of GPV |
| Financial Performance | Contribution Margin | Net revenue minus direct operating costs |
| Financial Performance | CAC (Customer Acquisition Cost) | Average cost to acquire customer |
| Financial Performance | LTV/CAC Ratio | Lifetime value to acquisition cost |
| Financial Performance | Cost-to-Income Ratio | Operating expenses vs. net revenue |
| Financial Performance | Regulatory Capital Ratio | Capital vs. required capital |
| Financial Performance | Intraday Liquidity Buffer | Min balance vs. required floor |
| Reconciliation | Wallet-Bank Float Break | Difference between customer balances and trust accounts |
| Reconciliation | Reconciliation Accuracy Ratio | Closeness of wallet and bank balances |
| Reconciliation | Unreconciled Amount by Bridge | Value of breaks per stream |
| Reconciliation | Unreconciled Items Count & Aging | Count and age of unmatched transactions |
| Reconciliation | Auto-Match Rate | % of records matched automatically |
| Reconciliation | On-Time Reconciliations | % completed within cutoff |
| Reconciliation | Daily Reconciliation Close Time | Time from EOD to reconciled state |
| Reconciliation | Age of Safeguarding Breaks | How long float breaks persist |
| Reconciliation | Manual Adjustment Rate | Volume of manual ledger adjustments |
| Customer Support | Contact Rate | Support contacts per 1,000 tx |
| Customer Support | CICO-Related Contact Share | % of contacts due to CICO issues |
| Customer Support | First-Contact Resolution Rate | Cases resolved in first interaction |
| Customer Support | Average Resolution Time | Time to resolve high-severity cases |
| Customer Support | Regulated Complaint Rate | Formal complaints per 1,000 customers |
| Customer Support | On-Time Complaint Resolution | % resolved within statutory timelines |
| Partner & Technology Reliability | Transaction Success Rate | % of attempts completing successfully |
| Partner & Technology Reliability | Partner Rail Success Rate | Success rate per external partner |
| Partner & Technology Reliability | Average Latency | Time from request to completion |
| Partner & Technology Reliability | Uptime | Availability of core services |
| Partner & Technology Reliability | Incident Count & MTTR | Number of incidents and mean recovery time |
| Partner & Technology Reliability | Reportable Incident Count | Incidents meeting regulatory thresholds |
| Partner & Technology Reliability | Time to Notify Regulator | Notification speed for incidents |
| Partner & Technology Reliability | Data-Breach Count | Breaches affecting personal data |

## Dashboards

### Daily dashboard

| Section | Metrics | Visualisation Type |
| --- | --- | --- |
| Core health & growth | 1. Number of users who used the wallet today. 2. Total amount of money moved through the wallet today. 3. Total number of transactions processed today. 4. Overall transaction success rate and key failure reasons. 5. Comparison of today’s usage and success rate versus yesterday, last week, and the recent 7‑day average. | KPI cards with sparklines; small line/area charts for last 7–30 days; colored trend arrows and % change badges. |
| CICO & agents | 1. Total cash‑in volume today. 2. Total cash‑out volume today. 3. Share of today’s total volume that is CICO. 4. Net cash position today (cash‑in minus cash‑out). 5. CICO failure rate and breakdown by main failure reasons. 6. Typical and high‑end cash volume per active agent (including 95th percentile). | KPI cards; dual area chart (cash‑in vs cash‑out over time); stacked bar for CICO outcomes by reason; percentile cards/box‑style summary for agent volumes. |
| Treasury & safeguarding | 1. Difference between customer wallet balances and safeguarded bank/trust balances at end of day. 2. End‑of‑day float coverage ratio vs target. 3. Intraday liquidity buffer versus required minimum (min, max, and current for the day). | Gauge or bullet charts for coverage vs target; line/band charts for float coverage and intraday buffer; KPI cards for float break. |
| CX & incidents | 1. Number of support contacts per 1,000 transactions today. 2. Proportion of today’s support contacts that are due to CICO issues. 3. Number of open high‑severity incidents. 4. Rolling 7‑day average time to resolve high‑severity incidents. | KPI cards; line charts for contact rate and CICO contact share; bar chart for open incidents by severity; line chart for rolling average resolution time. |
| Latency & percentiles | 1. 95th percentile transaction latency (how slow the slowest 5% of transactions are). 2. 95th percentile transaction amount by product (CICO, merchant, P2P). 3. 95th percentile daily cash‑in volume per agent. | KPI/percentile cards with arrows; mini line charts by day for p95 values; small multiples (one sparkline per product or segment). |

### Weekly dashboard

| Section | Metrics | Visualisation Type |
| --- | --- | --- |
| Growth & engagement | 1. Weekly total payment volume. 2. Weekly active users. 3. New users activated this week. 4. Users who were active before but became inactive (churn) this week. 5. Average number of transactions per active user in the week. 6. Weekly volume split across CICO, merchant, P2P, and bill pay. 7. Week‑over‑week % change for each of these metrics. | KPI cards with WoW % change; 4–12 week line charts; stacked bar for weekly product mix; small comparison table for WoW deltas. |
| Agents | 1. Number of agents with at least one transaction in the last 7 days. 2. Average weekly cash‑in volume per active agent by region. 3. Average weekly cash‑out volume per active agent by region. 4. Regional growth or decline in agent activity week over week. 5. 95th percentile weekly agent volume to show how concentrated activity is in top agents. | Grouped bar charts (this week vs last week vs 4‑week avg) by region; diverging bar chart for regional growth/decline; line or column for p95 agent volume. |
| Merchants | 1. Number of registered merchants active at least once in the last 30 days. 2. Weekly GPV to registered merchants. 3. Weekly GPV to informal/unregistered merchants. 4. Informal merchants’ share of total merchant GPV. 5. Week‑over‑week % change in these merchant metrics. | Stacked or side‑by‑side bar charts for registered vs informal GPV; line chart for informal share; KPI card plus slope chart for conversion rate. |
| Financial & unit economics | 1. Weekly net revenue. 2. Net revenue per unit of GPV (e.g., per currency unit). 3. Weekly gross margin per unit of GPV. 4. Weekly CICO margin per unit vs merchant take rate. 5. Weekly average customer acquisition cost. 6. Weekly view of LTV/CAC trajectory. 7. Week‑over‑week % change for revenue and margin metrics. | Dual‑axis line charts for volume vs rate metrics; waterfall chart for WoW revenue component changes; grouped/slope charts for CICO vs merchant margin; line for CAC & LTV/CAC. |
| Reconciliation & quality | 1. Aging of unreconciled items (how many are 1–7 days, 8–30 days, 30+ days). 2. Weekly duplicate transaction rate. 3. Weekly manual adjustment rate (manual corrections as share of volume). 4. Share of reconciliations completed on time. | Stacked bars for unreconciled amount by bridge; heatmap for aging by bridge; line charts for duplicate and adjustment rates; KPI plus line for on‑time reco. |
| CX & resolution performance | 1. Weekly support contacts per 1,000 transactions. 2. Weekly share of contacts driven by CICO problems. 3. Weekly first‑contact resolution rate. 4. Weekly average resolution time for support cases. 5. 95th percentile resolution time for the week. 6. Week‑over‑week % change in these CX metrics. | Line charts for contact rate and CICO contact share; KPI cards for FCR and average resolution time; percentile card/line for p95 resolution time. |

### Monthly dashboard

| Section | Metrics | Visualisation Type |
| --- | --- | --- |
| Financial performance | 1. Monthly total payment volume. 2. Monthly net revenue. 3. Monthly operating costs and cost‑to‑income ratio. 4. Monthly contribution margin by product (CICO, merchant, P2P, bill pay). 5. Monthly ARPU (average net revenue per active user). 6. Monthly customer acquisition cost. 7. Monthly view of LTV/CAC. 8. Month‑on‑month and year‑on‑year % change for key financial metrics. | Combo bar+line charts over 12 months; stacked bar for contribution margin by product; line charts for ARPU, CAC and LTV/CAC; KPI cards with MoM/YoY % change. |
| Prudential & safeguarding | 1. Average float coverage ratio over the month. 2. Minimum and maximum float coverage ratio in the month. 3. Number of days float coverage fell below internal or regulatory targets. | Line/band charts with tolerance zones; bar chart for days below target; stacked bars or treemap for composition; line chart for bank concentration over time. |
| Compliance / AML / KYC | 1. Number of accounts in each KYC tier. 2. Average and distribution of limit utilisation by KYC tier. 3. Number of AML alerts opened in the month. 4. Number of suspicious activity reports filed in the month. 5. Data completeness rate for required sender and recipient fields on higher‑risk transactions. | 100% stacked bars for KYC tier distribution; line/column charts for limit utilisation; line or bar charts for alerts and reports; gauge/bullet for data completeness. |
| Consumer protection & CX | 1. Regulated complaint rate per 1,000 customers or transactions. 2. Share of regulated complaints resolved within the statutory timeline. 3. Overall support contact rate for the month. 4. Average time to resolve complaints and high‑priority cases. 5. Month‑on‑month trend in complaint volumes and outcomes vs SLA targets. | Line charts for complaint and contact rates; KPI cards with status for on‑time resolution; bar/line for average resolution time; SLA band charts where relevant. |
| Strategic segments & mix | 1. Monthly GPV share per product (CICO, merchant, P2P, bill pay). 2. 12‑month trend of product mix shares. 3. Monthly GPV through registered merchants vs informal merchants. 4. Monthly informal share of merchant GPV. 5. Month‑on‑month changes for each of these segment metrics. | Stacked area chart for product mix over 12 months; side‑by‑side bars for registered vs informal; line for informal share; line/slope chart for conversion rate. |
| Volatility & high‑value use | 1. 95th percentile daily GPV within the month (busiest days). 2. 95th percentile agent monthly volume (top agents). 3. 95th percentile user monthly spend (top users). 4. Month‑on‑month % change in these percentile metrics to track concentration and volatility trends. | Line or column charts for monthly p95 metrics; small multiple charts (one per percentile metric); percentile KPI cards with MoM % change arrows. |

## Data Visualisation Best Practices

### Visualisation Selection Guide

| Analytical Goal | Recommended Chart Types | Use Case Example |
| --- | --- | --- |
| Compare values | Bar chart, column chart, bullet chart | Compare GPV across regions |
| Show trends over time | Line chart, area chart, sparkline | Track MAU growth over 12 months |
| Show composition | Stacked bar, stacked area, pie chart | Product mix as % of GPV |
| Show distribution | Histogram, box plot, violin plot | Distribution of transaction sizes |
| Show correlation | Scatter plot, bubble chart | Relationship between CAC and LTV |
| Show part-to-whole | Tree map, pie chart, donut chart | Revenue contribution by product |
| Show variance | Waterfall chart, variance bar | MoM revenue change drivers |
| Show performance vs goal | Bullet chart, gauge chart | Actual vs target metrics |
| Show flows | Sankey diagram, chord diagram | Customer migration between tiers |
| Show geographic patterns | Choropleth map, symbol map, heatmap | Agent density by region |
| Show relationships | Network diagram, tree diagram | Product cross-usage patterns |
| Show ranking | Horizontal bar chart, lollipop chart | Top 10 agents by volume |

### Design Principles

| Instruction | Description |
| --- | --- |
| Visual Hierarchy | Most important metrics are prominent at the top-left (F-pattern reading) |
| Consistent color coding | Green for positive, red for negative, grey for neutral; consistent across all dashboards |
| Contextual comparisons | Always show change indicators (vs yesterday, WoW, MoM, YoY), not just absolute values |
| Appropriate detail level | Daily dashboards focus on operational metrics, and quarterly on strategic KPIs |
| Actionable Insights | Include threshold bands, target lines, and alert states to guide decision-making |
| Progressive disclosure | Summary tiles with drill-down capability for detailed analysis |
| Mobile Responsiveness | Daily ops dashboard optimized for mobile/tablet viewing for on-the-go monitoring |
| Performance Optimisation | Pre-aggregate metrics, use materialized views, limit default date ranges |

### Color Palette for Financial Products

| Instruction | Description |
| --- | --- |
| **Primary metrics (volume, revenue)** | Teal (#21808D for values, gradients for area charts) |
| **Secondary metrics (costs, churn)** | Orange (#E68161 for costs, #A84B2F for alerts) |
| **Success indicators** | Green (#32B8C6 for positive trends, approval states) |
| **Risk/alert indicators** | Red (#C0152F for fraud, failures, breaches) |
| **Neutral/comparison** | Grey (#626C71 for baselines, previous periods) |
| **Background diverging scale** | Red → White → Green for heatmaps showing performance variance |
| **Categorical palette** | Use distinct colors for products (CICO: teal, Merchant: blue, P2P: purple, Bills: orange) |

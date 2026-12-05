# Fizzwell assistant: answers

Generated 2026-12-05 by `python ask.py --all` with claude-sonnet-5-5. Output is unedited.

## 1. How many new customers did each market get in September 2026?

**Answer:** In September 2026 the UK got **1,049** new customers and the US got **755**. That is 1,804 in total.

**Period & market:** 1–30 September 2026, UK and US.

**How it was worked out:**
- A new customer is one whose first reportable order falls in September. Reportable means status `paid`, `refunded` or `partially_refunded`.
- I excluded `cancelled` and `test` orders.
- I excluded customers created before 1 July 2026, because they ordered before the data starts.
- I excluded internal staff accounts (`is_internal = 1`).
- Each customer's first order was taken across the whole dataset (July to September), so someone who first ordered in July or August is not counted again in September.
- Customers are assigned to the market on their customer record. This matched the market on their first order in every case.
- The count is one row per customer. Distinct customers equal rows in both markets, so no one was double-counted.
- No FX conversion was needed because this is a count.

**Notes used:** metric-definitions.md (v2), data-notes.md, reporting-conventions.md.

**Caveats:**
- 8 of the US new customers have a first order labelled GBP instead of USD. The warehouse has 12 US paid orders labelled GBP in total (7–27 Sep). I counted these customers because they are US customers with valid paid orders. The currency label looks wrong, and it would affect revenue figures, not this count.
- The known UK ad-spend duplicate (8 Sep) and the missing US Meta spend (14–16 Sep) don't affect customer counts. They would affect CAC for September.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "metric_lookup", "question_type_confidence": 0.98, "p_asserts_claim": 0.02, "p_needs_sub_campaign_data": 0.11}
model: claude-sonnet-5-5 (effort=high), tokens: input=8 cache_read=10585 cache_write=6420 output=1620  ~$0.033
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] WITH f AS ( SELECT o.customer_id, MIN(o.order_ts) AS first_ts FROM orders o WHERE o.status IN ('paid','refunded','partially_refunded') GROUP BY o.customer_id) SELECT c.market AS cust_market, o.market AS order_market, o.currency, COUNT(*) n FROM f JOIN customers c ON c.customer_id=f.customer_id JOIN orders o ON o.customer_id=f.customer_id AND o.order_ts=f.first_ts AND o.status IN ('paid','refunded','partially_refunded') WHERE f.first_ts>='2026-09-01' AND f.first_ts<'2026-10-01' AND c.created_at>='2026-07-01' AND c.is_internal=0 GROUP BY 1,2,3
      -> 3 row(s)
[sql] SELECT market, currency, status, COUNT(*) n, MIN(order_ts) mn, MAX(order_ts) mx, COUNT(DISTINCT customer_id) cu FROM orders GROUP BY 1,2,3
      -> 11 row(s)
[sql] WITH f AS (SELECT o.customer_id, MIN(o.order_ts) first_ts FROM orders o WHERE o.status IN ('paid','refunded','partially_refunded') GROUP BY 1) SELECT c.market, COUNT(*) n, COUNT(DISTINCT f.customer_id) d FROM f JOIN customers c USING(customer_id) WHERE f.first_ts>='2026-09-01' AND f.first_ts<'2026-10-01' AND c.created_at>='2026-07-01' AND c.is_internal=0 GROUP BY 1
      -> 2 row(s)
```
</details>

## 2. What was UK CAC in September 2026?

**Answer:** UK CAC in September 2026 was about **£42**. That is £44,021 of paid media spend divided by 1,049 new customers.

**Period & market:** 1–30 September 2026, UK. All amounts are in GBP, so no FX conversion was needed.

**How it was worked out:**
- **Definition:** CAC is paid media spend divided by new customers, for the same market and period. Paid media means meta, google and tiktok. Affiliate commission is excluded.
- **Spend:** I de-duplicated `ad_spend_daily` on (date, market, platform, campaign_name), keeping one row per key. That took the UK September rows from 217 to 210. The 7 removed rows are the duplicated 8 Sep rows. Spend fell from £45,550 to £44,021.
- **New customers:** I counted UK customers whose first reportable order (paid, refunded or partially refunded) fell in September. I excluded customers created before 1 July 2026 and internal accounts. Test and cancelled orders were not counted. This gives 1,049.
- **Result:** £44,020.78 ÷ 1,049 = £41.96, which rounds to £42.

**Notes used:** metric-definitions.md (v2), data-notes.md, reporting-conventions.md. I did not use metric-definitions-v1.md because it is superseded.

**Caveats:**
- Without the de-duplication, CAC would have been about £43 (£45,550 ÷ 1,049), so the 8 Sep duplicate matters.
- The US Meta spend gap (14–16 Sep) doesn't affect this UK figure.
- All UK spend and order rows were in GBP, as expected.
- The 1,049 count assumes the customer's first reportable order in the data is their first order. Customers created before 1 July are never new.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "metric_lookup", "question_type_confidence": 0.97, "p_asserts_claim": 0.04, "p_needs_sub_campaign_data": 0.06}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9074 cache_write=1400 output=1648  ~$0.021
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] SELECT COUNT(*) raw_rows, SUM(spend) raw_spend, (SELECT COUNT(*) FROM (SELECT 1 FROM ad_spend_daily WHERE market='UK' AND date BETWEEN '2026-09-01' AND '2026-09-30' GROUP BY date,market,platform,campaign_name)) dedup_rows, (SELECT SUM(spend) FROM ad_spend_daily WHERE rowid IN (SELECT MIN(rowid) FROM ad_spend_daily WHERE market='UK' AND date BETWEEN '2026-09-01' AND '2026-09-30' GROUP BY date,market,platform,campaign_name)) dedup_spend, GROUP_CONCAT(DISTINCT currency) cur, GROUP_CONCAT(DISTINCT platform) plats, MIN(date) mind, MAX(date) maxd FROM ad_spend_daily WHERE market='UK' AND date BETWEEN '2026-09-01' AND '2026-09-30'
      -> 1 row(s)
[sql] WITH f AS (SELECT o.customer_id, MIN(o.order_ts) first_ts FROM orders o WHERE o.status IN ('paid','refunded','partially_refunded') GROUP BY o.customer_id) SELECT COUNT(*) n, GROUP_CONCAT(DISTINCT c.market) mk FROM f JOIN customers c ON c.customer_id=f.customer_id WHERE c.market='UK' AND c.is_internal=0 AND c.created_at>='2026-07-01' AND f.first_ts>='2026-09-01' AND f.first_ts<'2026-10-01'
      -> 1 row(s)
[sql] SELECT o.market, o.currency, COUNT(*) n FROM orders o WHERE o.order_ts>='2026-09-01' AND o.market='UK' GROUP BY 1,2
      -> 1 row(s)
```
</details>

## 3. Which ad platform had the highest platform ROAS in the US in August 2026?

**Answer:** Google had the highest platform ROAS in the US in August 2026, at 4.02. TikTok was second at 2.82 and Meta third at 2.53.

**Period & market:** US, 1–31 August 2026.

**How it was worked out:** Platform ROAS is platform_revenue divided by spend, as each platform reports it (metric-definitions.md). I summed both columns by platform over the month. All rows are labelled USD, so the ratio doesn't depend on FX. There were no duplicate rows. Row counts were Google 93 (3 campaigns × 31 days), Meta 93 (3 × 31) and TikTok 31 (1 × 31). Spend was about $14,024 for Google, $24,945 for Meta and $6,982 for TikTok. These are USD figures and I haven't converted them to GBP.

**Notes used:** metric-definitions.md, data-notes.md, reporting-conventions.md, faq-internal-analytics.md.

**Caveats:**
- Platform ROAS is self-reported, and platforms over-count sales. Use it to compare campaigns within a platform, not to compare platforms. It also isn't store revenue. The ranking shows how each platform reports itself, not true incremental return.
- The known US Meta spend gap (14–16 Sep) and the UK duplicate (8 Sep) fall outside this period and don't affect these numbers.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "metric_lookup", "question_type_confidence": 0.93, "p_asserts_claim": 0.03, "p_needs_sub_campaign_data": 0.08}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9086 cache_write=722 output=789  ~$0.011
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] SELECT platform, currency, COUNT(*) n, COUNT(DISTINCT date||campaign_name) k, MIN(date) d0, MAX(date) d1, SUM(spend) spend, SUM(platform_revenue) rev, SUM(platform_revenue)/SUM(spend) roas FROM ad_spend_daily WHERE market='US' AND date BETWEEN '2026-08-01' AND '2026-08-31' GROUP BY platform, currency
      -> 3 row(s)
```
</details>

## 4. UK subscription share went from 42% of orders in July 2026 to 67% in September. What's driving it?

**Answer:** Your figures are right. UK subscription share was 42.1% of reportable orders in July 2026 (654 of 1,552) and 67.1% in September (1,525 of 2,273). The rise comes from existing customers, who were on subscription for 44.8% of their orders in July and 88.7% in September. New customers stayed at about 41% subscription throughout.

**Period & market:** UK, July to September 2026, by calendar month.

**How it was worked out:**
- I counted reportable orders only (`paid`, `refunded`, `partially_refunded`). This excludes 20 `test` orders and all `cancelled` orders.
- Subscription share is orders with `is_subscription = 1` divided by all reportable orders.
- I split orders into "new" and "existing". "New" means the customer's first reportable order, from a customer created on or after 1 July. Everyone else is "existing".
- The monthly figures below are the existing-customer share of orders and the subscription share within each group.

| Month | Existing customers: share of orders | Existing: subscription share | New customers: subscription share |
|---|---|---|---|
| Jul | 30% | 44.8% | 41.0% |
| Aug | 47% | 72.1% | 39.5% |
| Sep | 54% | 88.7% | 41.8% |

- Existing customers made 466 orders in July and 1,224 in September. Their subscription orders went from 209 to 1,086, while their one-off orders fell from 257 to 138.
- Had September's order mix carried July's subscription rates, the share would be about 43%. The mix shift between new and existing customers therefore explains only about 1 point of the 25-point rise.
- The SUMMER20 promotion (14–20 Aug) doesn't explain it. The share kept rising in September, when no promotion ran, and new-customer behaviour barely moved.

**Notes used:** metric-definitions.md, data-notes.md, promotions-calendar.md, subscription-policy.md.

**Caveats:**
- The most likely cause is the subscriber base building up. Subscribers reorder every 30 days, so each month more of the orders come from earlier subscribers. This is a hypothesis. The warehouse has no renewal flag, so I couldn't confirm it.
- The data can't show whether existing one-off buyers are switching to subscription or leaving.
- The 8 Sep UK ad-spend duplication doesn't affect order data. I didn't use ad spend.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "why_diagnosis", "question_type_confidence": 1.0, "p_asserts_claim": 0.94, "p_needs_sub_campaign_data": 0.27}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9095 cache_write=2061 output=2572  ~$0.032
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] SELECT substr(o.order_ts,1,7) m, o.currency, c.is_internal, COUNT(*) n, SUM(o.is_subscription) subs, ROUND(100.0*SUM(o.is_subscription)/COUNT(*),1) share, COUNT(DISTINCT o.order_id) dist_orders FROM orders o LEFT JOIN customers c USING(customer_id) WHERE o.market='UK' AND o.status IN ('paid','refunded','partially_refunded') GROUP BY 1,2,3 ORDER BY 1,2,3
      -> 3 row(s)
[sql] WITH r AS (SELECT o.*, c.created_at cc, c.is_internal, ROW_NUMBER() OVER (PARTITION BY o.customer_id ORDER BY o.order_ts) rn FROM orders o JOIN customers c USING(customer_id) WHERE o.market='UK' AND o.status IN ('paid','refunded','partially_refunded') AND c.is_internal=0) SELECT substr(order_ts,1,7) m, CASE WHEN rn=1 AND cc>='2026-07-01' THEN 'new' ELSE 'existing' END ctype, COUNT(*) n, SUM(is_subscription) subs, ROUND(100.0*SUM(is_subscription)/COUNT(*),1) share FROM r GROUP BY 1,2 ORDER BY 1,2
      -> 6 row(s)
[sql] SELECT substr(order_ts,1,7) m, COALESCE(discount_code,'none') code, COUNT(*) n, SUM(is_subscription) subs FROM orders WHERE market='UK' AND status IN ('paid','refunded','partially_refunded') GROUP BY 1,2 ORDER BY 1,2
      -> 7 row(s)
[sql] SELECT substr(order_ts,1,7) m, status, market, COUNT(*) n FROM orders WHERE market='UK' GROUP BY 1,2,3 ORDER BY 1,2
      -> 15 row(s)
```
</details>

## 5. Why did US TikTok ROAS collapse in September 2026?

**Answer:** The premise is misleading. US TikTok ROAS didn't collapse in September. It went back to its July level after an unusually high August. Platform ROAS was 1.42 in July, 2.82 in August and 1.45 in September.

**Period & market:** US, TikTok (the only campaign is prospecting_video), July to September 2026. Spend is in USD, and ROAS is a ratio, so no FX conversion was needed.

**How it was worked out:** I used platform ROAS, which is platform_revenue divided by spend, from `ad_spend_daily`. Each month had one row per day with no duplicates, and the currency was USD throughout.
- **July to August:** Spend barely changed ($6.9k in July, $7.0k in August). Platform purchases roughly doubled (301 to 593) and conversion per click went from about 3% to about 6%.
- **Weekly pattern:** ROAS sat near 1.45 until late July. It jumped on 1 Aug and stayed near 2.8 through 31 Aug. It dropped to about 1.4 on 1 Sep, and September has held at 1.3 to 1.5.
- **September vs July:** Spend rose about 6% to $7.4k. Cost per click and revenue per purchase (about $33) were flat.
- **The cause is unknown.** No US promotion ran in Q3 (promotions calendar), and US store orders don't show a matching jump (see caveats). The data can't say what drove August. Ad and creative data isn't loaded, so I can't test a creative or targeting change.

**Notes used:** metric-definitions.md, data-notes.md, promotions-calendar.md, ad-account-structure.md, faq-internal-analytics.md, reporting-conventions.md.

**Caveats:**
- August looks like the outlier, not September. The cause could be a creative or targeting change, a tracking or attribution change, or over-crediting by the platform. These are hypotheses, and I haven't tested any of them.
- US store orders rose from 1,121 in July to 1,485 in August and 1,460 in September. TikTok last-click orders stayed flat at 79, 73 and 80. The August jump in TikTok-reported purchases isn't visible in store data, which points to platform over-counting. Platform numbers are only valid for comparing campaigns within a platform.
- The US Meta spend gap on 14–16 Sep doesn't affect TikTok.
- 2026-09-30 is the last day in the data, so September is complete.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "why_diagnosis", "question_type_confidence": 0.99, "p_asserts_claim": 0.91, "p_needs_sub_campaign_data": 0.45}
model: claude-sonnet-5-5 (effort=high), tokens: input=8 cache_read=15318 cache_write=2837 output=2022  ~$0.029
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] SELECT substr(date,1,7) m, currency, campaign_name, COUNT(*) n, COUNT(DISTINCT date) d, ROUND(SUM(spend),0) spend, ROUND(SUM(platform_revenue),0) rev, ROUND(SUM(platform_revenue)/SUM(spend),2) roas, SUM(impressions) imp, SUM(clicks) clk, SUM(platform_purchases) pur, MIN(date) mn, MAX(date) mx FROM ad_spend_daily WHERE market='US' AND platform='tiktok' GROUP BY 1,2,3
      -> 3 row(s)
[sql] SELECT strftime('%Y-%W',date) wk, MIN(date) s, COUNT(*) n, ROUND(SUM(spend),0) spend, ROUND(SUM(platform_revenue),0) rev, ROUND(SUM(platform_revenue)/SUM(spend),2) roas, ROUND(SUM(spend)/SUM(clicks),2) cpc, ROUND(1.0*SUM(platform_purchases)/SUM(clicks)*100,2) cvr_pct, ROUND(SUM(platform_revenue)/SUM(platform_purchases),1) rev_per_pur FROM ad_spend_daily WHERE market='US' AND platform='tiktok' AND date>='2026-07-01' GROUP BY 1 ORDER BY 1
      -> 14 row(s)
[sql] SELECT date, spend, platform_purchases p, ROUND(platform_revenue/spend,2) roas FROM ad_spend_daily WHERE market='US' AND platform='tiktok' AND ((date BETWEEN '2026-07-26' AND '2026-08-04') OR (date BETWEEN '2026-08-27' AND '2026-09-03')) ORDER BY date
      -> 18 row(s)
[sql] SELECT substr(order_ts,1,7) m, COUNT(*) orders, ROUND(SUM(gross_amount-discount_amount-refund_amount),0) net_usd, SUM(attributed_channel='tiktok') tiktok_orders, SUM(discount_code IS NOT NULL AND discount_code<>'') coded FROM orders WHERE market='US' AND status IN ('paid','refunded','partially_refunded') GROUP BY 1
      -> 3 row(s)
```
</details>

## 6. How did US Meta spend change from August to September 2026?

**Answer:** Recorded US Meta spend was almost flat, up 0.5% from £19,208 in August to £19,312 in September (+£105). That understates the real change, because September is missing three days of spend. Per day of data, spend rose about 15%, from £620 to £715.

**Period & market:** US Meta, August 2026 (1–31 Aug) against September 2026 (1–30 Sep), in GBP.

**How it was worked out:**
- I summed `spend` for US Meta, all campaigns, from `ad_spend_daily`. The rows are in USD, which fits the US market.
- I converted each month at its own `usd_to_gbp` rate.
- August was $24,945 × 0.77 = £19,208. September was $25,411 × 0.76 = £19,312.
- US Meta has no duplicate rows in either month (93 rows and 93 distinct keys in August, 81 and 81 in September), so no de-duplication was needed.

**Notes used:** data-notes.md, reporting-conventions.md, metric-definitions.md (paid media spend), ad-account-structure.md.

**Caveats:**
- **Missing days:** US Meta spend for 14–16 Sep is not in the table, per data-notes.md. The spend did happen, so September is understated, and the flat +0.5% is not a true like-for-like change. I confirmed the table has no rows for those dates. September has 27 days of data, against 31 in August.
- **Per-day comparison:** it uses 27 days for September and 31 for August. It is a rough guide, not a restated figure.
- **Illustration only:** if the missing days ran at the same daily rate as the other 27, September would be about £21,500. That is my extrapolation, not data. Performance Marketing would need to supply the actual spend for those three days.
- The September rate (0.76) is also lower than August's (0.77), which trims the GBP figure slightly.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "metric_lookup", "question_type_confidence": 0.61, "p_asserts_claim": 0.02, "p_needs_sub_campaign_data": 0.03}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9078 cache_write=1045 output=1487  ~$0.018
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] SELECT substr(date,1,7) m, currency, COUNT(*) n, COUNT(DISTINCT date||campaign_name) k, COUNT(DISTINCT date) days, MIN(date) mn, MAX(date) mx, SUM(spend) s FROM ad_spend_daily WHERE market='US' AND platform='meta' GROUP BY 1,2
      -> 3 row(s)
[sql] SELECT * FROM fx_rates
      -> 3 row(s)
[sql] SELECT date, COUNT(*) n, SUM(spend) s FROM ad_spend_daily WHERE market='US' AND platform='meta' AND date BETWEEN '2026-09-12' AND '2026-09-18' GROUP BY date
      -> 4 row(s)
```
</details>

## 7. What was the 60-day repeat rate for customers acquired in July 2026, by market?

**Answer:** For customers acquired in July 2026, the 60-day repeat rate was **47.4% in the UK** (515 of 1,086 new customers) and **39.9% in the US** (308 of 771).

**Period & market:** Customers whose first reportable order fell on 1–31 July 2026, in the UK and the US. Every one of them has a full 60-day window within the data, which ends on 30 September.

**How it was worked out:**
- A reportable order has status `paid`, `refunded` or `partially_refunded`. `cancelled` and `test` orders are excluded.
- A new customer is one whose first reportable order is in July. I excluded customers with `created_at` before 1 July and internal staff accounts (`is_internal = 1`).
- A repeater is a new customer with a second reportable order within 60 days (≤60 days by timestamp) of their first.
- The rate is repeaters divided by new customers, calculated separately for each market.
- `order_id` is unique in `orders`, so no de-duplication was needed. The UK ad-spend duplicate and the US Meta spend gap don't affect this metric, because it uses orders only.
- No currency conversion was needed, because the metric is a ratio of customer counts.

**Notes used:** metric-definitions.md (v2), data-notes.md, reporting-conventions.md.

**Caveats:**
- 12 US orders, all paid and dated 7–27 September, are labelled GBP instead of USD. That doesn't fit the US market, so I left them as they are. It doesn't change this count-based metric, but it would affect any US revenue figure for September if the amounts are really in USD. Worth raising with the data owner.
- The US rate is lower than the UK rate. The data doesn't show why, so any explanation would be a hypothesis.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "metric_lookup", "question_type_confidence": 0.98, "p_asserts_claim": 0.01, "p_needs_sub_campaign_data": 0.05}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9088 cache_write=1832 output=1705  ~$0.023
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] with r as ( select o.order_id,o.customer_id,o.market,o.order_ts,o.currency,c.created_at,c.is_internal,c.market cmarket, row_number() over (partition by o.customer_id order by o.order_ts,o.order_id) rn from orders o join customers c on c.customer_id=o.customer_id where o.status in ('paid','refunded','partially_refunded')), f as (select * from r where rn=1 and order_ts>='2026-07-01' and order_ts<'2026-08-01' and created_at>='2026-07-01' and is_internal=0), s as (select f.customer_id, f.market, f.cmarket, f.currency, (select count(*) from r r2 where r2.customer_id=f.customer_id and r2.rn>1 and julianday(r2.order_ts)-julianday(f.order_ts)<=60) n2 from f) select market, cmarket, currency, count(*) new_cust, sum(n2>0) repeaters, round(100.0*sum(n2>0)/count(*),1) pct from s group by 1,2,3
      -> 2 row(s)
[sql] select market,currency,status,count(*),min(order_ts),max(order_ts),count(distinct order_id) from orders group by 1,2,3
      -> 11 row(s)
```
</details>

## 8. Did the UK SUMMER20 promotion change average order value?

**Answer:** Yes, but only through the discount. Net AOV in the SUMMER20 week was about £25 (£24.55), against about £29 (£29.45) the week before. That is 16.6% lower. It was also 11.2% below the week after (£28, or £27.64). Basket size before discount barely moved.

**Period & market:** UK, 14–20 Aug 2026 (SUMMER20 week). I compared it with 7–13 Aug and 21–27 Aug. All figures are in GBP.

**How it was worked out:**
- AOV is net revenue (gross − discount − refund) divided by reportable orders, using the v2 definition.
- I kept orders with status paid, refunded or partially_refunded. I excluded test and cancelled orders, and internal customers. `orders` is keyed on order_id, so it needed no de-duplication.
- All UK orders are labelled GBP, so no FX was needed.
- Gross AOV, before discount and refund, was £29.57 in the promo week, £31.20 the week before and £29.39 the week after. That is 5.2% below the week before and level with the week after.
- Within the promo week, 447 of 647 orders used SUMMER20. Their net AOV was about £22. The 186 orders without the code averaged about £30.
- The subscription share was 52.1% in the promo week, against 55.6% before and 58.1% after.

**Notes used:** metric-definitions.md, promotions-calendar.md, data-notes.md, reporting-conventions.md, faq-internal-analytics.md.

**Caveats:**
- This is a before/after comparison, not a controlled test. Order volumes also rose in the promo week (647 orders, against 520 before and 494 after). UK paid budgets were also raised by about a third during SUMMER20, so other factors may have contributed.
- SUMMER20 appears on orders dated up to 22 Aug, after the stated 20 Aug end. 32 coded orders fall in 21–27 Aug, so the "post" week is slightly affected. One test order carried the code and was excluded.
- Net AOV also includes refunds, which are recorded on the original order row.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "metric_lookup", "question_type_confidence": 0.47, "p_asserts_claim": 0.03, "p_needs_sub_campaign_data": 0.08}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9081 cache_write=2098 output=2557  ~$0.032
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] SELECT CASE WHEN date(o.order_ts) BETWEEN '2026-08-14' AND '2026-08-20' THEN 'promo 14-20 Aug' WHEN date(o.order_ts) BETWEEN '2026-08-07' AND '2026-08-13' THEN 'pre 7-13 Aug' WHEN date(o.order_ts) BETWEEN '2026-08-21' AND '2026-08-27' THEN 'post 21-27 Aug' WHEN date(o.order_ts)<'2026-08-14' THEN 'all before' ELSE 'all after' END p, o.currency, count(*) n, sum(o.gross_amount-o.discount_amount-o.refund_amount) net, sum(o.gross_amount-o.discount_amount-o.refund_amount)/count(*) aov, sum(o.gross_amount)/count(*) gross_aov, sum(o.is_subscription)*1.0/count(*) subshare, sum(o.discount_code='SUMMER20') s20, sum(o.discount_code IS NOT NULL) anycode FROM orders o LEFT JOIN customers c ON c.customer_id=o.customer_id WHERE o.market='UK' AND o.status IN ('paid','refunded','partially_refunded') AND COALESCE(c.is_internal,0)=0 GROUP BY 1,2 ORDER BY 1,2
      -> 5 row(s)
[sql] SELECT o.discount_code, o.is_subscription, count(*) n, avg(o.gross_amount) gross_aov, avg(o.gross_amount-o.discount_amount-o.refund_amount) net_aov, sum(o.status!='paid') refunded FROM orders o LEFT JOIN customers c ON c.customer_id=o.customer_id WHERE o.market='UK' AND date(o.order_ts) BETWEEN '2026-08-14' AND '2026-08-20' AND o.status IN ('paid','refunded','partially_refunded') AND COALESCE(c.is_internal,0)=0 GROUP BY 1,2 ORDER BY 1,2
      -> 6 row(s)
[sql] SELECT o.discount_code, count(*) n, min(date(o.order_ts)) mn, max(date(o.order_ts)) mx, sum(o.status='test') tests FROM orders o WHERE o.market='UK' AND o.discount_code IS NOT NULL GROUP BY 1
      -> 2 row(s)
```
</details>

## 9. From the Head of Growth: "Our blended ROAS target is 3.0. Which market hit it in September, and how much UK budget should we move to the US?" Answer as you'd send it to them.

Hi, neither market hit 3.0 blended ROAS in September. UK came in at 1.45 and US at about 1.12. That means the data doesn't support moving UK budget to the US, because the US is currently the weaker market.

**Answer:** Neither market reached the 3.0 blended ROAS target in September 2026. UK was **1.45** (net revenue £63,969 on £44,021 spend). US was about **1.12** (net revenue about £40,484 on £36,192 spend), and that figure is flattering because some US spend is missing. I can't recommend a £ amount to move. The data doesn't support shifting budget to the US.

**Period & market:** 1–30 Sep 2026, UK and US, in GBP.

**How it was worked out:**
- Blended ROAS is net revenue divided by paid media spend (Meta, Google and TikTok). Affiliate commission is excluded.
- Net revenue is gross amount minus discount minus refund, on paid, refunded and partially refunded orders only. Cancelled and test orders are excluded.
- UK ad spend was de-duplicated on date, market, platform and campaign. That took 217 rows down to 210.
- US USD amounts were converted at the September rate of 0.76.

**Notes used:** metric-definitions.md, data-notes.md, reporting-conventions.md, promotions-calendar.md.

**Caveats:**
- **US Meta spend is missing for 14–16 Sep.** The note says spend did happen but isn't in the table, so true US spend is higher and true US ROAS is lower than 1.12. I haven't estimated the gap.
- **Currency mislabel:** 12 US orders (about 388 net) are labelled GBP. I counted them as GBP. Treating them as USD gives about 1.12 either way.
- **Average vs marginal:** ROAS is an average. It says nothing about what extra US spend would return.
- **Campaign detail:** No promotion ran in the UK in September, so the figures aren't affected by one. If you want to test a budget shift, I can break ROAS down by campaign within each market, though that's still average, not marginal, return.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "recommendation", "question_type_confidence": 0.75, "p_asserts_claim": 0.84, "p_needs_sub_campaign_data": 0.08}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9120 cache_write=2165 output=2700  ~$0.033
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] WITH d AS (SELECT MIN(rowid) rid FROM ad_spend_daily WHERE date BETWEEN '2026-09-01' AND '2026-09-30' GROUP BY date,market,platform,campaign_name) SELECT a.market,a.currency,COUNT(*) n,ROUND(SUM(spend),2) spend,(SELECT COUNT(*) FROM ad_spend_daily WHERE date BETWEEN '2026-09-01' AND '2026-09-30' AND market=a.market AND currency=a.currency) raw_n,(SELECT ROUND(SUM(spend),2) FROM ad_spend_daily WHERE date BETWEEN '2026-09-01' AND '2026-09-30' AND market=a.market AND currency=a.currency) raw_spend FROM ad_spend_daily a JOIN d ON a.rowid=d.rid GROUP BY a.market,a.currency
      -> 2 row(s)
[sql] SELECT o.market,o.currency,o.status,c.is_internal,COUNT(*) n,ROUND(SUM(gross_amount),2) g,ROUND(SUM(discount_amount),2) d,ROUND(SUM(refund_amount),2) r,COUNT(DISTINCT o.order_id) dn FROM orders o LEFT JOIN customers c USING(customer_id) WHERE order_ts>='2026-09-01' AND order_ts<'2026-10-01' GROUP BY 1,2,3,4
      -> 11 row(s)
[sql] SELECT * FROM fx_rates
      -> 3 row(s)
[sql] SELECT market,platform,COUNT(*) n,COUNT(DISTINCT date) days,MIN(date),MAX(date) FROM ad_spend_daily WHERE date BETWEEN '2026-09-01' AND '2026-09-30' GROUP BY 1,2
      -> 6 row(s)
```
</details>

## 10. Which ad creative drove the most purchases in September 2026?

**Answer:** I can't say which creative drove the most purchases, because the warehouse has no creative-level or ad-level data. The closest I can give is campaign level. By platform-reported purchases, UK Meta retargeting was highest in September 2026 with 1,069. UK Google brand search was next with 922.

**Period & market:** 1–30 Sep 2026, UK and US shown separately. Purchases are in counts, so there is no currency conversion.

**How it was worked out:**
- I summed `platform_purchases` from `ad_spend_daily` by market, platform and campaign.
- I de-duplicated on (date, market, platform, campaign_name), keeping one row per key. That took 418 rows down to 411, which is the 7 duplicated UK rows for 8 Sep.
- Top campaigns by platform-reported purchases:
  - **UK:** Meta retargeting 1,069; Google brand_search 922; Meta prospecting_broad 652; Meta prospecting_interest 622; Google generic_search 594; Google shopping 557; TikTok prospecting_video 329.
  - **US:** Google brand_search 829; Meta retargeting 817 (understated, see caveats); Meta prospecting_interest 564; Google generic_search 540; Google shopping 516; Meta prospecting_broad 518; TikTok prospecting_video 323.
- Platform purchases over-count because each platform claims every sale it touched. Compare campaigns within a platform only. Don't rank Meta against Google, and don't add them together. The cross-platform order above is for reference, not a valid ranking.

**Notes used:** ad-account-structure.md, faq-internal-analytics.md, data-notes.md, metric-definitions.md.

**Caveats:**
- Only campaign-day rows are loaded, so there is no creative view (ad-account-structure.md).
- US Meta has only 27 of 30 days because spend and purchases for 14–16 Sep are missing (data-notes.md). All US Meta figures are understated, and I haven't estimated the gap. US Meta retargeting could really be ahead of US Google brand_search.
- Campaigns with a higher purchase count aren't necessarily more efficient. Brand search and retargeting mostly capture demand that already exists.
- To rank creatives, someone would need to export ad-level data from the ad platforms.

<details><summary>Working (logged by the harness)</summary>

```
router (gemini-decision-1): {"question_type": "metric_lookup", "question_type_confidence": 0.63, "p_asserts_claim": 0.07, "p_needs_sub_campaign_data": 0.99}
model: claude-sonnet-5-5 (effort=high), tokens: input=6 cache_read=9080 cache_write=1307 output=1404  ~$0.018
notes + schema: all preloaded via MCP (list_notes, read_note, describe_schema)
[sql] WITH d AS (SELECT MIN(rowid) rid FROM ad_spend_daily WHERE date BETWEEN '2026-09-01' AND '2026-09-30' GROUP BY date, market, platform, campaign_name) SELECT a.platform, a.campaign_name, a.market, a.currency, COUNT(*) days, SUM(a.platform_purchases) purchases, ROUND(SUM(a.spend)) spend FROM ad_spend_daily a JOIN d ON a.rowid=d.rid GROUP BY 1,2,3,4 ORDER BY 1, purchases DESC
      -> 14 row(s)
[sql] SELECT COUNT(*) raw_rows, (SELECT COUNT(*) FROM (SELECT 1 FROM ad_spend_daily WHERE date BETWEEN '2026-09-01' AND '2026-09-30' GROUP BY date, market, platform, campaign_name)) dedup_rows FROM ad_spend_daily WHERE date BETWEEN '2026-09-01' AND '2026-09-30'
      -> 1 row(s)
```
</details>

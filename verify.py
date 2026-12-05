"""Independent check: my own hand-written SQL for each of the 10 questions.

NOT used by the assistant. Run `python verify.py` and compare with answers.md.
Uses the same read-only connection as the assistant.
"""
from fizzwell.db import run_select

REP = "status IN ('paid','refunded','partially_refunded')"
NET = "(gross_amount - discount_amount - refund_amount)"
FX = "(SELECT usd_to_gbp FROM fx_rates f WHERE f.month = substr({col},1,7))"
# ad spend de-duplicated on (date, market, platform, campaign_name), as data-notes.md says
SPEND = """(SELECT * FROM ad_spend_daily WHERE rowid IN
           (SELECT MIN(rowid) FROM ad_spend_daily GROUP BY date, market, platform, campaign_name))"""
NEW = f"""(SELECT o.customer_id, o.market, MIN(o.order_ts) AS first_ts
          FROM orders o JOIN customers c USING (customer_id)
          WHERE o.{REP} AND c.is_internal = 0 AND c.created_at >= '2026-07-01'
          GROUP BY 1, 2)"""

CHECKS = {
    "Q1 new customers, Sep 2026": f"""
        SELECT market, COUNT(*) AS new_customers FROM {NEW}
        WHERE first_ts LIKE '2026-09%' GROUP BY 1""",
    "Q2 UK CAC Sep 2026 (raw vs de-duplicated spend)": f"""
        SELECT (SELECT ROUND(SUM(spend),2) FROM ad_spend_daily
                 WHERE market='UK' AND date LIKE '2026-09%') AS raw_spend,
               (SELECT ROUND(SUM(spend),2) FROM {SPEND} WHERE market='UK' AND date LIKE '2026-09%') AS dedup_spend,
               (SELECT COUNT(*) FROM {NEW} WHERE market='UK' AND first_ts LIKE '2026-09%') AS new_customers,
               ROUND((SELECT SUM(spend) FROM {SPEND} WHERE market='UK' AND date LIKE '2026-09%') * 1.0 /
                     (SELECT COUNT(*) FROM {NEW} WHERE market='UK' AND first_ts LIKE '2026-09%'), 2) AS cac_gbp""",
    "Q3 US platform ROAS, Aug 2026": f"""
        SELECT platform, ROUND(SUM(platform_revenue)/SUM(spend), 2) AS platform_roas
        FROM {SPEND} WHERE market='US' AND date LIKE '2026-08%' GROUP BY 1 ORDER BY 2 DESC""",
    "Q4 UK subscription share and mix by month": f"""
        WITH r AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_ts) AS n
                   FROM orders WHERE {REP} AND market='UK')
        SELECT substr(order_ts,1,7) AS month, COUNT(*) AS orders,
               ROUND(100.0*SUM(is_subscription)/COUNT(*),1) AS sub_share_pct,
               SUM(is_subscription) AS sub_orders, SUM(1-is_subscription) AS one_off_orders,
               SUM(is_subscription AND n>1) AS sub_repeat_orders,
               SUM(is_subscription AND discount_code='SUMMER20') AS sub_summer20
        FROM r GROUP BY 1""",
    "Q5 US TikTok by month": f"""
        SELECT substr(date,1,7) AS month, ROUND(SUM(spend)) AS spend_usd, SUM(clicks) AS clicks,
               SUM(platform_purchases) AS platform_purchases,
               ROUND(SUM(platform_revenue)/SUM(spend),2) AS platform_roas,
               (SELECT COUNT(*) FROM orders o WHERE o.market='US' AND o.attributed_channel='tiktok'
                  AND o.{REP} AND substr(o.order_ts,1,7)=substr(s.date,1,7)) AS store_lastclick_orders
        FROM {SPEND} s WHERE market='US' AND platform='tiktok' GROUP BY 1""",
    "Q6 US Meta spend by month (days with data)": f"""
        SELECT substr(date,1,7) AS month, ROUND(SUM(spend),2) AS spend_usd,
               ROUND(SUM(spend * {FX.format(col='date')})) AS spend_gbp, COUNT(DISTINCT date) AS days
        FROM {SPEND} WHERE market='US' AND platform='meta' GROUP BY 1""",
    "Q7 60-day repeat rate, July 2026 cohort": f"""
        WITH n AS (SELECT * FROM {NEW} WHERE first_ts LIKE '2026-07%')
        SELECT n.market, COUNT(*) AS cohort,
               SUM(EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=n.customer_id AND o.{REP}
                    AND o.order_ts > n.first_ts
                    AND julianday(o.order_ts) - julianday(n.first_ts) <= 60)) AS repeaters,
               ROUND(100.0*SUM(EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=n.customer_id AND o.{REP}
                    AND o.order_ts > n.first_ts
                    AND julianday(o.order_ts) - julianday(n.first_ts) <= 60))/COUNT(*),1) AS pct
        FROM n GROUP BY 1""",
    "Q8 UK AOV: SUMMER20 orders vs other UK orders, Jul-Sep": f"""
        SELECT CASE WHEN discount_code='SUMMER20' THEN 'SUMMER20'
                    WHEN order_ts BETWEEN '2026-08-14' AND '2026-08-21' THEN 'promo week, no code'
                    ELSE 'other' END AS grp,
               COUNT(*) AS orders, ROUND(AVG({NET}),2) AS aov_net_gbp, ROUND(AVG(gross_amount),2) AS avg_gross,
               MIN(substr(order_ts,1,10)) AS first_day, MAX(substr(order_ts,1,10)) AS last_day
        FROM orders WHERE market='UK' AND {REP} GROUP BY 1""",
    "Q9 blended ROAS by market, Sep 2026 (GBP)": f"""
        WITH rev AS (SELECT market, SUM({NET} * CASE WHEN market='US' THEN {FX.format(col='order_ts')} ELSE 1 END) AS r
                     FROM orders WHERE {REP} AND order_ts LIKE '2026-09%' GROUP BY 1),
             sp AS (SELECT market, SUM(spend * CASE WHEN currency='USD' THEN {FX.format(col='date')} ELSE 1 END) AS s
                    FROM {SPEND} WHERE date LIKE '2026-09%' GROUP BY 1)
        SELECT market, ROUND(r) AS net_rev_gbp, ROUND(s) AS paid_spend_gbp, ROUND(r/s,2) AS blended_roas
        FROM rev JOIN sp USING (market)""",
    "Q10 is there any ad/creative-level column?": """
        SELECT sql FROM sqlite_master WHERE name = 'ad_spend_daily'""",
    "Data check: US orders labelled GBP": """
        SELECT currency, COUNT(*) AS orders FROM orders WHERE market='US' GROUP BY 1""",
}


if __name__ == "__main__":
    for title, sql in CHECKS.items():
        out = run_select(sql)
        print(f"\n== {title}\n{out['columns']}")
        for row in out["rows"]:
            print(row)

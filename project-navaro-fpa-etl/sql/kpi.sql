-- KPI layer for Navaro Casa (fictional, synthetic data). Runs on SQLite 3.28+ (CTEs + window functions).
-- Every KPI is defined in docs/kpi_dictionary.md with its formula, source and owner.
-- DSO and DIO use a rolling 3-month window and start in March 2025 (no 2024 opening balances: Jan-Feb 2025 are warm-up).

DROP VIEW IF EXISTS v_kpi_monthly;
CREATE VIEW v_kpi_monthly AS
WITH s  AS (SELECT month, SUM(revenue) AS revenue, SUM(std_cogs) AS std_cogs, SUM(qty) AS qty FROM fact_sales GROUP BY month),
     b  AS (SELECT month, SUM(revenue) AS bud_revenue, SUM(std_cogs) AS bud_std_cogs, SUM(qty) AS bud_qty FROM fact_budget GROUP BY month),
     pv AS (SELECT month, SUM(mat_price_var + mat_usage_var + lab_rate_var + lab_eff_var + oh_eff_var) AS prod_var FROM fact_production GROUP BY month),
     ox AS (SELECT month, SUM(actual) AS opex, SUM(budget) AS bud_opex FROM fact_opex GROUP BY month),
     iv AS (SELECT month, SUM(closing_value) AS inventory_value FROM fact_inventory GROUP BY month),
     ar AS (SELECT month, SUM(gross_amount) AS ar_open,
                   SUM(CASE WHEN bucket IN ('61-90', '90+') THEN gross_amount ELSE 0 END) AS ar_over60
            FROM fact_ar_ageing GROUP BY month),
     base AS (
       SELECT d.month, d.year, d.month_no, s.revenue, s.std_cogs, s.qty, b.bud_revenue, b.bud_qty,
              COALESCE(pv.prod_var, 0) AS prod_var, ox.opex, ox.bud_opex, iv.inventory_value, ar.ar_open, ar.ar_over60
       FROM dim_month d
       LEFT JOIN s USING (month) LEFT JOIN b USING (month) LEFT JOIN pv USING (month)
       LEFT JOIN ox USING (month) LEFT JOIN iv USING (month) LEFT JOIN ar USING (month)
       WHERE d.is_actual = 1)
SELECT month, year, month_no,
       ROUND(revenue, 2)                                                          AS revenue,                 -- KPI 1
       ROUND(bud_revenue, 2)                                                      AS bud_revenue,
       ROUND(100.0 * (revenue - bud_revenue) / bud_revenue, 2)                    AS revenue_vs_budget_pct,   -- KPI 2
       qty                                                                        AS volume_units,            -- KPI 3
       ROUND(revenue / qty, 4)                                                    AS avg_net_price,           -- KPI 4
       ROUND(100.0 * (revenue - std_cogs - prod_var) / revenue, 2)                AS gross_margin_pct,        -- KPI 5
       ROUND(prod_var, 2)                                                         AS production_cost_variance,-- KPI 7
       ROUND(opex, 2) AS opex, ROUND(bud_opex, 2) AS bud_opex,
       ROUND(100.0 * (opex - bud_opex) / bud_opex, 2)                             AS opex_vs_budget_pct,      -- KPI 8
       ROUND(100.0 * (revenue - std_cogs - prod_var - opex) / revenue, 2)         AS ebitda_margin_pct,       -- KPI 9
       CASE WHEN COUNT(*) OVER w3 = 3 THEN ROUND(ar_open / (SUM(revenue) OVER w3 * 1.22) * 91.0, 1) END AS dso_days,                -- KPI 10
       ROUND(100.0 * ar_over60 / ar_open, 2)                                      AS overdue_60_pct,          -- KPI 11
       CASE WHEN COUNT(*) OVER w3 = 3 THEN ROUND(inventory_value / SUM(std_cogs) OVER w3 * 91.0, 1) END AS dio_days,                -- KPI 12
       ROUND(inventory_value, 2)                                                  AS inventory_value,
       ROUND(100.0 * (revenue - LAG(revenue, 12) OVER (ORDER BY month)) / LAG(revenue, 12) OVER (ORDER BY month), 2) AS revenue_yoy_pct
FROM base
WINDOW w3 AS (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW);

-- KPI 6: contribution margin by channel and month (revenue minus standard cost of goods sold)
DROP VIEW IF EXISTS v_margin_channel;
CREATE VIEW v_margin_channel AS
SELECT month, channel, ROUND(SUM(revenue), 2) AS revenue, ROUND(SUM(std_cogs), 2) AS std_cogs,
       ROUND(SUM(revenue) - SUM(std_cogs), 2) AS contribution,
       ROUND(100.0 * (SUM(revenue) - SUM(std_cogs)) / SUM(revenue), 2) AS contribution_pct
FROM fact_sales GROUP BY month, channel;

-- Price-volume-mix bridge by product family, 2026 year to date (Jan-Sep), actual vs budget.
-- Volume_i = (Qa_tot - Qb_tot) x sb_i x Pb_i ; Mix_i = Qa_tot x (sa_i - sb_i) x Pb_i ; Price_i = Qa_i x (Pa_i - Pb_i)
-- The three effects add up exactly to actual revenue minus budget revenue.
DROP VIEW IF EXISTS v_pvm_family_ytd;
CREATE VIEW v_pvm_family_ytd AS
WITH a AS (SELECT p.family, SUM(f.qty) AS qa, SUM(f.revenue) AS ra FROM fact_sales f JOIN dim_product p USING (sku)
           WHERE f.month BETWEEN '2026-01' AND '2026-09' GROUP BY p.family),
     b AS (SELECT p.family, SUM(f.qty) AS qb, SUM(f.revenue) AS rb FROM fact_budget f JOIN dim_product p USING (sku)
           WHERE f.month BETWEEN '2026-01' AND '2026-09' GROUP BY p.family),
     j AS (SELECT a.family, qa, ra, qb, rb, ra / qa AS pa, rb / qb AS pb,
                  SUM(qa) OVER () AS qa_tot, SUM(qb) OVER () AS qb_tot FROM a JOIN b USING (family))
SELECT family, qb AS budget_qty, ROUND(rb, 2) AS budget_revenue, qa AS actual_qty, ROUND(ra, 2) AS actual_revenue,
       ROUND(pb, 4) AS budget_price, ROUND(pa, 4) AS actual_price,
       ROUND((qa_tot - qb_tot) * (qb * 1.0 / qb_tot) * pb, 2) AS volume_effect,
       ROUND(qa_tot * (qa * 1.0 / qa_tot - qb * 1.0 / qb_tot) * pb, 2) AS mix_effect,
       ROUND(qa * (pa - pb), 2) AS price_effect
FROM j;

-- Standard cost variances by SKU, 2026 year to date
DROP VIEW IF EXISTS v_cost_variance_ytd;
CREATE VIEW v_cost_variance_ytd AS
SELECT sku, SUM(qty_produced) AS qty_produced, ROUND(SUM(std_cost_total), 2) AS std_cost, ROUND(SUM(actual_cost_total), 2) AS actual_cost,
       ROUND(SUM(mat_price_var), 2) AS mat_price_var, ROUND(SUM(mat_usage_var), 2) AS mat_usage_var,
       ROUND(SUM(lab_rate_var), 2) AS lab_rate_var, ROUND(SUM(lab_eff_var), 2) AS lab_eff_var, ROUND(SUM(oh_eff_var), 2) AS oh_eff_var
FROM fact_production WHERE month BETWEEN '2026-01' AND '2026-09' GROUP BY sku;

-- Price and volume effect by product and channel, 2026 year to date, actual vs budget.
-- Price = Qa x (Pa - Pb); volume = (Qa - Qb) x Pb. The two add up to the revenue difference, line by line.
-- The family bridge above nets a lower price in one channel against the growth of a channel with higher prices;
-- at this level the two are separate, so the cost of the supermarket (GDO) discounts is visible.
DROP VIEW IF EXISTS v_price_volume_ytd;
CREATE VIEW v_price_volume_ytd AS
WITH a AS (SELECT sku, channel, SUM(qty) AS qa, SUM(revenue) AS ra, SUM(std_cogs) AS ca FROM fact_sales
           WHERE month BETWEEN '2026-01' AND '2026-09' GROUP BY sku, channel),
     b AS (SELECT sku, channel, SUM(qty) AS qb, SUM(revenue) AS rb, SUM(std_cogs) AS cb FROM fact_budget
           WHERE month BETWEEN '2026-01' AND '2026-09' GROUP BY sku, channel)
SELECT sku, channel, qb AS budget_qty, ROUND(rb, 2) AS budget_revenue, qa AS actual_qty, ROUND(ra, 2) AS actual_revenue,
       ROUND(qa * (ra / qa - rb / qb), 2)              AS price_effect,
       ROUND((qa - qb) * rb / qb, 2)                   AS volume_effect,
       ROUND((qa - qb) * rb / qb - (ca - cb), 2)       AS volume_effect_on_margin
FROM b JOIN a USING (sku, channel);

-- EBITDA by month, actual vs budget (approximate: production overhead is absorbed at standard)
DROP VIEW IF EXISTS v_ebitda_monthly;
CREATE VIEW v_ebitda_monthly AS
WITH s  AS (SELECT month, SUM(revenue - std_cogs) AS m FROM fact_sales GROUP BY month),
     b  AS (SELECT month, SUM(revenue - std_cogs) AS m FROM fact_budget GROUP BY month),
     pv AS (SELECT month, SUM(mat_price_var + mat_usage_var + lab_rate_var + lab_eff_var + oh_eff_var) AS v FROM fact_production GROUP BY month),
     ox AS (SELECT month, SUM(actual) AS a, SUM(budget) AS b FROM fact_opex GROUP BY month)
SELECT month, ROUND(s.m - pv.v - ox.a, 2) AS ebitda, ROUND(b.m - ox.b, 2) AS budget_ebitda,
       ROUND(s.m - pv.v - ox.a - (b.m - ox.b), 2) AS difference
FROM s JOIN pv USING (month) JOIN ox USING (month) LEFT JOIN b USING (month);

-- Jerarquía temporal: año -> trimestre -> mes.
SELECT year, quarter, month,
       grouping_id(year, quarter, month) AS grouping_level,
       count(*) AS orders, sum(revenue_cents) AS revenue_cents
FROM sales
GROUP BY ROLLUP (year, quarter, month)
ORDER BY year, quarter, month;

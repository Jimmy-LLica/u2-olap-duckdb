-- CUBE calcula todas las combinaciones de agregación de estas dimensiones.
-- grouping_id distingue un subtotal de una dimensión con valor NULL.
SELECT month, region, category,
       grouping_id(month, region, category) AS grouping_level,
       count(*) AS orders, sum(quantity) AS units,
       sum(revenue_cents) AS revenue_cents
FROM sales
GROUP BY CUBE (month, region, category)
ORDER BY grouping_level, month, region, category;

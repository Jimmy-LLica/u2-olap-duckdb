WITH category_totals AS (
    SELECT region, category, sum(revenue_cents) AS revenue_cents
    FROM sales GROUP BY region, category
)
SELECT *, dense_rank() OVER (
    PARTITION BY region ORDER BY revenue_cents DESC
) AS category_rank
FROM category_totals ORDER BY region, category_rank, category;

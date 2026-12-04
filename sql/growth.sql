-- Crecimiento mes a mes, incluyendo meses sin ventas del año analizado.
WITH calendar AS (
    SELECT strftime(month_start, '%Y-%m') AS month
    FROM generate_series(DATE '2025-01-01', DATE '2025-12-01', INTERVAL '1 month') t(month_start)
), monthly AS (
    SELECT month, sum(revenue_cents) AS revenue_cents FROM sales GROUP BY month
), complete AS (
    SELECT c.month, coalesce(m.revenue_cents, 0) AS revenue_cents
    FROM calendar c LEFT JOIN monthly m USING (month)
), previous AS (
    SELECT *, lag(revenue_cents) OVER (ORDER BY month) AS previous_revenue_cents
    FROM complete
)
SELECT *, round(100.0 * (revenue_cents - previous_revenue_cents)
                / nullif(previous_revenue_cents, 0), 2) AS growth_pct
FROM previous ORDER BY month;

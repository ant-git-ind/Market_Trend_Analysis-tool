USE olist_analytics;

SELECT *
FROM vw_product_behaviour
ORDER BY total_revenue DESC
LIMIT 10;

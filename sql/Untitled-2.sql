USE olist_analytics;

SELECT 'Customers' AS table_name,
COUNT(*) AS total_records FROM customers

UNION ALL

SELECT 'Orders', COUNT(*) FROM orders

UNION ALL

SELECT 'Products', COUNT(*) FROM products

UNION ALL

SELECT 'Order Items', COUNT(*) FROM order_items

UNION ALL

SELECT 'Payments', COUNT(*) FROM payments

UNION ALL

SELECT 'Reviews', COUNT(*) FROM reviews

UNION ALL

SELECT 'Sellers', COUNT(*) FROM sellers

UNION ALL

SELECT 'Geolocation', COUNT(*) FROM geolocation

UNION ALL

SELECT 'Categories', COUNT(*) FROM category_translation;
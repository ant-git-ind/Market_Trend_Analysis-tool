
USE olist_analytics;

-- 1. SALES OVERVIEW

CREATE OR REPLACE VIEW vw_sales_overview AS
SELECT
    o.order_id,
    o.order_purchase_timestamp AS purchase_date,
    o.order_status,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    i.price,
    i.freight_value,
    i.price + i.freight_value AS total_value,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    COALESCE(t.product_category_name_english,
             p.product_category_name,
             'Unknown') AS category
FROM order_items i
JOIN orders o
    ON i.order_id = o.order_id
JOIN customers c
    ON o.customer_id = c.customer_id
JOIN products p
    ON i.product_id = p.product_id
LEFT JOIN category_translation t
    ON p.product_category_name =
       t.product_category_name;


-- 2. CUSTOMER BEHAVIOUR

CREATE OR REPLACE VIEW vw_customer_behaviour AS
SELECT
    c.customer_unique_id,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(p.total_payment) AS total_spending,
    AVG(p.total_payment) AS avg_order_value,
    MIN(o.order_purchase_timestamp) AS first_purchase,
    MAX(o.order_purchase_timestamp) AS last_purchase
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN (
    SELECT order_id,
           SUM(payment_value) AS total_payment
    FROM payments
    GROUP BY order_id
) p ON o.order_id = p.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_unique_id;


-- 3. PRODUCT BEHAVIOUR

CREATE OR REPLACE VIEW vw_product_behaviour AS
SELECT
    category,
    COUNT(*) AS units_sold,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(price) AS total_revenue,
    AVG(price) AS average_price,
    MIN(price) AS minimum_price,
    MAX(price) AS maximum_price
FROM vw_sales_overview
WHERE order_status = 'delivered'
GROUP BY category;


-- 4. MONTHLY PRICE FLUCTUATIONS

CREATE OR REPLACE VIEW vw_price_fluctuations AS
SELECT
    category,
    CAST(DATE_FORMAT(purchase_date, '%Y-%m-01')
         AS DATE) AS purchase_month,
    AVG(price) AS average_price,
    MIN(price) AS minimum_price,
    MAX(price) AS maximum_price,
    STDDEV_POP(price) AS price_volatility,
    COUNT(*) AS units_sold
FROM vw_sales_overview
WHERE order_status = 'delivered'
GROUP BY category, purchase_month;


-- 5. DELIVERY PERFORMANCE

CREATE OR REPLACE VIEW vw_delivery_performance AS
SELECT
    o.order_id,
    c.customer_state,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,

    DATEDIFF(
        o.order_delivered_customer_date,
        o.order_purchase_timestamp
    ) AS delivery_days,

    DATEDIFF(
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date
    ) AS delay_days,

    CASE
        WHEN DATE(o.order_delivered_customer_date)
             <= DATE(o.order_estimated_delivery_date)
        THEN 'On Time'
        ELSE 'Delayed'
    END AS delivery_status,

    r.average_review_score

FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id
LEFT JOIN (
    SELECT order_id,
           AVG(review_score) AS average_review_score
    FROM reviews
    GROUP BY order_id
) r ON o.order_id = r.order_id

WHERE o.order_status = 'delivered'
AND o.order_delivered_customer_date IS NOT NULL
AND o.order_estimated_delivery_date IS NOT NULL;


-- 6. PAYMENT ANALYSIS

CREATE OR REPLACE VIEW vw_payment_analysis AS
SELECT
    p.payment_type,
    COUNT(*) AS payment_transactions,
    COUNT(DISTINCT p.order_id) AS total_orders,
    SUM(p.payment_value) AS total_payment,
    AVG(p.payment_value) AS average_payment,
    AVG(p.payment_installments) AS avg_installments
FROM payments p
JOIN orders o
    ON p.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY p.payment_type;


-- VERIFY ALL VIEWS

SHOW FULL TABLES
WHERE Table_type = 'VIEW';

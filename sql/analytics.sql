CREATE OR REPLACE VIEW analytics_monthly_sales AS
SELECT
    DATE_TRUNC('month', order_purchase_timestamp)::DATE AS sales_month,
    COUNT(*) AS delivered_orders,
    SUM(item_value) AS item_revenue,
    SUM(freight_total) AS freight_revenue,
    SUM(item_and_freight_total) AS total_revenue,
    AVG(item_and_freight_total) AS average_order_value
FROM order_summary
WHERE order_status = 'delivered'
GROUP BY 1;


CREATE OR REPLACE VIEW analytics_category_sales AS
SELECT
    COALESCE(
        p.product_category_name_english,
        p.product_category_name,
        'unknown'
    ) AS product_category,
    COUNT(DISTINCT oi.order_id) AS delivered_orders,
    COUNT(*) AS items_sold,
    SUM(oi.price) AS item_revenue,
    SUM(oi.freight_value) AS freight_revenue,
    SUM(oi.item_total_value) AS total_revenue
FROM order_items oi
JOIN orders o
    ON oi.order_id = o.order_id
JOIN products p
    ON oi.product_id = p.product_id
WHERE o.order_status = 'delivered'
GROUP BY 1;


CREATE OR REPLACE VIEW analytics_state_sales AS
SELECT
    customer_state,
    COUNT(*) AS delivered_orders,
    COUNT(DISTINCT customer_unique_id) AS unique_customers,
    SUM(item_value) AS item_revenue,
    SUM(freight_total) AS freight_revenue,
    SUM(item_and_freight_total) AS total_revenue
FROM order_summary
WHERE order_status = 'delivered'
GROUP BY customer_state;


CREATE OR REPLACE VIEW analytics_order_status AS
WITH status_counts AS (
    SELECT
        order_status,
        COUNT(*) AS order_count
    FROM orders
    GROUP BY order_status
)
SELECT
    order_status,
    order_count,
    ROUND(
        100.0 * order_count / SUM(order_count) OVER (),
        2
    ) AS percentage_of_orders
FROM status_counts;


CREATE OR REPLACE VIEW analytics_payment_mix AS
SELECT
    p.payment_type,
    COUNT(*) AS payment_records,
    COUNT(DISTINCT p.order_id) AS orders,
    SUM(p.payment_value) AS payment_value,
    AVG(p.payment_value) AS average_payment_value
FROM payments p
JOIN orders o
    ON p.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY p.payment_type;


CREATE OR REPLACE VIEW analytics_delivery_performance AS
SELECT
    COUNT(*) AS delivered_orders,
    COUNT(purchase_to_delivery_days) AS orders_with_delivery_duration,
    AVG(purchase_to_delivery_days) AS average_delivery_days,
    COUNT(*) FILTER (WHERE is_late_delivery = TRUE) AS late_deliveries,
    COUNT(*) FILTER (WHERE is_late_delivery = FALSE) AS on_time_deliveries,
    COUNT(*) FILTER (WHERE is_late_delivery IS NULL) AS unknown_delivery_status,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_late_delivery = TRUE)
        / NULLIF(COUNT(*) FILTER (WHERE is_late_delivery IS NOT NULL), 0),
        2
    ) AS late_delivery_percentage
FROM orders
WHERE order_status = 'delivered';


CREATE OR REPLACE VIEW analytics_review_scores AS
SELECT
    review_score,
    COUNT(*) AS review_count,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS percentage_of_reviews
FROM reviews
GROUP BY review_score;


CREATE OR REPLACE VIEW analytics_seller_performance AS
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT oi.order_id) AS delivered_orders,
    COUNT(*) AS items_sold,
    SUM(oi.price) AS item_revenue,
    SUM(oi.freight_value) AS freight_revenue,
    SUM(oi.item_total_value) AS total_revenue
FROM order_items oi
JOIN orders o
    ON oi.order_id = o.order_id
JOIN sellers s
    ON oi.seller_id = s.seller_id
WHERE o.order_status = 'delivered'
GROUP BY
    s.seller_id,
    s.seller_city,
    s.seller_state;

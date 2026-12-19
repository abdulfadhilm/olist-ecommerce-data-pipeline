import duckdb

TRANSFORMATIONS = {
    "stg_orders": """
        CREATE OR REPLACE TEMP VIEW stg_orders AS
        SELECT
            order_id,
            customer_id,
            order_status,
            order_purchase_timestamp,
            order_approved_at,
            order_delivered_carrier_date,
            order_delivered_customer_date,
            order_estimated_delivery_date,
            CASE
                WHEN order_purchase_timestamp IS NOT NULL
                 AND order_delivered_customer_date IS NOT NULL
                 AND order_delivered_customer_date >= order_purchase_timestamp
                THEN date_diff(
                    'second',
                    order_purchase_timestamp,
                    order_delivered_customer_date
                ) / 86400.0
            END AS purchase_to_delivery_days,
            CASE
                WHEN order_delivered_carrier_date IS NOT NULL
                 AND order_delivered_customer_date IS NOT NULL
                 AND order_delivered_customer_date >= order_delivered_carrier_date
                THEN date_diff(
                    'second',
                    order_delivered_carrier_date,
                    order_delivered_customer_date
                ) / 86400.0
            END AS carrier_to_delivery_days,
            CASE
                WHEN order_status = 'delivered'
                 AND order_delivered_customer_date IS NOT NULL
                 AND order_estimated_delivery_date IS NOT NULL
                THEN order_delivered_customer_date > order_estimated_delivery_date
            END AS is_late_delivery
        FROM raw_orders
    """,
    "stg_order_items": """
        CREATE OR REPLACE TEMP VIEW stg_order_items AS
        SELECT
            order_id,
            order_item_id,
            product_id,
            seller_id,
            shipping_limit_date,
            price,
            freight_value,
            price + freight_value AS item_total_value
        FROM raw_order_items
    """,
    "stg_customers": """
        CREATE OR REPLACE TEMP VIEW stg_customers AS
        SELECT
            customer_id,
            customer_unique_id,
            customer_zip_code_prefix,
            customer_city,
            customer_state
        FROM raw_customers
    """,
    "stg_products": """
        CREATE OR REPLACE TEMP VIEW stg_products AS
        SELECT
            p.*,
            COALESCE(
                t.product_category_name_english,
                p.product_category_name
            ) AS product_category_name_english
        FROM raw_products p
        LEFT JOIN raw_category_translation t
            ON p.product_category_name = t.product_category_name
    """,
    "stg_sellers": """
        CREATE OR REPLACE TEMP VIEW stg_sellers AS
        SELECT
            seller_id,
            seller_zip_code_prefix,
            seller_city,
            seller_state
        FROM raw_sellers
    """,
    "stg_payments": """
        CREATE OR REPLACE TEMP VIEW stg_payments AS
        SELECT
            order_id,
            payment_sequential,
            payment_type,
            payment_installments,
            payment_value
        FROM raw_payments
    """,
    "stg_reviews": """
        CREATE OR REPLACE TEMP VIEW stg_reviews AS
        SELECT
            CONCAT(
                md5(
                    to_json(
                        struct_pack(
                            review_id := review_id,
                            order_id := order_id,
                            review_score := review_score,
                            review_comment_title := review_comment_title,
                            review_comment_message := review_comment_message,
                            review_creation_date := review_creation_date,
                            review_answer_timestamp := review_answer_timestamp
                        )
                    )
                ),
                '-',
                CAST(
                    ROW_NUMBER() OVER (
                        PARTITION BY
                            review_id,
                            order_id,
                            review_score,
                            review_comment_title,
                            review_comment_message,
                            review_creation_date,
                            review_answer_timestamp
                        ORDER BY review_id
                    ) AS VARCHAR
                )
            ) AS review_row_id,
            review_id,
            order_id,
            review_score,
            review_comment_title,
            review_comment_message,
            review_creation_date,
            review_answer_timestamp
        FROM raw_reviews
    """,
    "stg_category_translation": """
        CREATE OR REPLACE TEMP VIEW stg_category_translation AS
        SELECT
            product_category_name,
            product_category_name_english
        FROM raw_category_translation
    """,
    "order_item_summary": """
        CREATE OR REPLACE TEMP VIEW order_item_summary AS
        SELECT
            order_id,
            COUNT(*) AS item_count,
            SUM(price) AS item_value,
            SUM(freight_value) AS freight_total,
            SUM(item_total_value) AS item_and_freight_total
        FROM stg_order_items
        GROUP BY order_id
    """,
    "payment_summary": """
        CREATE OR REPLACE TEMP VIEW payment_summary AS
        SELECT
            order_id,
            COUNT(*) AS payment_count,
            SUM(payment_value) AS payment_total
        FROM stg_payments
        GROUP BY order_id
    """,
    "review_summary": """
        CREATE OR REPLACE TEMP VIEW review_summary AS
        SELECT
            order_id,
            COUNT(*) AS review_count,
            AVG(review_score) AS average_review_score
        FROM stg_reviews
        GROUP BY order_id
    """,
    "order_summary": """
        CREATE OR REPLACE TEMP VIEW order_summary AS
        SELECT
            o.*,
            c.customer_unique_id,
            c.customer_city,
            c.customer_state,
            COALESCE(i.item_count, 0) AS item_count,
            COALESCE(i.item_value, 0) AS item_value,
            COALESCE(i.freight_total, 0) AS freight_total,
            COALESCE(i.item_and_freight_total, 0)
                AS item_and_freight_total,
            COALESCE(p.payment_count, 0) AS payment_count,
            COALESCE(p.payment_total, 0) AS payment_total,
            COALESCE(r.review_count, 0) AS review_count,
            r.average_review_score
        FROM stg_orders o
        LEFT JOIN stg_customers c
            ON o.customer_id = c.customer_id
        LEFT JOIN order_item_summary i
            ON o.order_id = i.order_id
        LEFT JOIN payment_summary p
            ON o.order_id = p.order_id
        LEFT JOIN review_summary r
            ON o.order_id = r.order_id
    """,
}


def transform_sources(
    connection: duckdb.DuckDBPyConnection,
) -> list[dict]:
    """Create staging and order-level analytical views."""
    metadata = []

    for view_name, sql in TRANSFORMATIONS.items():
        try:
            connection.execute(sql).fetchall()

            row_count = connection.execute(f"SELECT COUNT(*) FROM {view_name}").fetchall()[0][0]

            metadata.append(
                {
                    "view": view_name,
                    "rows": row_count,
                }
            )

        except Exception as exc:
            raise RuntimeError(f"Transformation '{view_name}' failed: {exc}") from exc

    return metadata

import duckdb

QUALITY_CHECKS = (
    {
        "name": "duplicate_order_ids",
        "severity": "error",
        "description": "Orders must have unique order IDs.",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT order_id
                FROM raw_orders
                GROUP BY order_id
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    {
        "name": "duplicate_order_item_keys",
        "severity": "error",
        "description": "Order item IDs must be unique within each order.",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT order_id, order_item_id
                FROM raw_order_items
                GROUP BY order_id, order_item_id
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    {
        "name": "duplicate_customer_ids",
        "severity": "error",
        "description": "Customer IDs must be unique.",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT customer_id
                FROM raw_customers
                GROUP BY customer_id
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    {
        "name": "duplicate_product_ids",
        "severity": "error",
        "description": "Product IDs must be unique.",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT product_id
                FROM raw_products
                GROUP BY product_id
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    {
        "name": "duplicate_seller_ids",
        "severity": "error",
        "description": "Seller IDs must be unique.",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT seller_id
                FROM raw_sellers
                GROUP BY seller_id
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    {
        "name": "duplicate_payment_keys",
        "severity": "error",
        "description": "Payment sequence IDs must be unique within each order.",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT order_id, payment_sequential
                FROM raw_payments
                GROUP BY order_id, payment_sequential
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    {
        "name": "invalid_review_scores",
        "severity": "error",
        "description": "Review scores must be between 1 and 5.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_reviews
            WHERE review_score IS NULL
               OR review_score NOT BETWEEN 1 AND 5
        """,
    },
    {
        "name": "null_item_prices",
        "severity": "error",
        "description": "Order item prices cannot be null.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_order_items
            WHERE price IS NULL
        """,
    },
    {
        "name": "null_freight_values",
        "severity": "error",
        "description": "Freight values cannot be null.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_order_items
            WHERE freight_value IS NULL
        """,
    },
    {
        "name": "null_payment_values",
        "severity": "error",
        "description": "Payment values cannot be null.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_payments
            WHERE payment_value IS NULL
        """,
    },
    {
        "name": "negative_item_prices",
        "severity": "error",
        "description": "Order item prices cannot be negative.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_order_items
            WHERE price < 0
        """,
    },
    {
        "name": "negative_freight_values",
        "severity": "error",
        "description": "Freight values cannot be negative.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_order_items
            WHERE freight_value < 0
        """,
    },
    {
        "name": "negative_payment_values",
        "severity": "error",
        "description": "Payment values cannot be negative.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_payments
            WHERE payment_value < 0
        """,
    },
    {
        "name": "invalid_payment_installments",
        "severity": "warning",
        "description": "Payment installment counts should be at least 1.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_payments
            WHERE payment_installments < 1
        """,
    },
    {
        "name": "orphan_order_customers",
        "severity": "error",
        "description": "Every order customer must exist in the customer table.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_orders o
            LEFT JOIN raw_customers c
                ON o.customer_id = c.customer_id
            WHERE c.customer_id IS NULL
        """,
    },
    {
        "name": "orphan_order_items",
        "severity": "error",
        "description": "Every order item must reference an existing order.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_order_items i
            LEFT JOIN raw_orders o
                ON i.order_id = o.order_id
            WHERE o.order_id IS NULL
        """,
    },
    {
        "name": "orphan_item_products",
        "severity": "error",
        "description": "Every order item must reference an existing product.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_order_items i
            LEFT JOIN raw_products p
                ON i.product_id = p.product_id
            WHERE p.product_id IS NULL
        """,
    },
    {
        "name": "orphan_item_sellers",
        "severity": "error",
        "description": "Every order item must reference an existing seller.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_order_items i
            LEFT JOIN raw_sellers s
                ON i.seller_id = s.seller_id
            WHERE s.seller_id IS NULL
        """,
    },
    {
        "name": "orphan_payments",
        "severity": "error",
        "description": "Every payment must reference an existing order.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_payments p
            LEFT JOIN raw_orders o
                ON p.order_id = o.order_id
            WHERE o.order_id IS NULL
        """,
    },
    {
        "name": "orphan_reviews",
        "severity": "error",
        "description": "Every review must reference an existing order.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_reviews r
            LEFT JOIN raw_orders o
                ON r.order_id = o.order_id
            WHERE o.order_id IS NULL
        """,
    },
    {
        "name": "repeated_review_ids",
        "severity": "warning",
        "description": "Repeated source review IDs are retained and reported.",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT review_id
                FROM raw_reviews
                GROUP BY review_id
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    {
        "name": "carrier_before_approval",
        "severity": "warning",
        "description": "Carrier timestamps before approval are retained.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_orders
            WHERE order_approved_at IS NOT NULL
              AND order_delivered_carrier_date IS NOT NULL
              AND order_delivered_carrier_date < order_approved_at
        """,
    },
    {
        "name": "delivery_before_carrier",
        "severity": "warning",
        "description": "Delivery timestamps before carrier timestamps are retained.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_orders
            WHERE order_delivered_carrier_date IS NOT NULL
              AND order_delivered_customer_date IS NOT NULL
              AND order_delivered_customer_date < order_delivered_carrier_date
        """,
    },
    {
        "name": "delivered_orders_missing_delivery_date",
        "severity": "warning",
        "description": "Delivered orders without delivery timestamps are retained.",
        "sql": """
            SELECT COUNT(*)
            FROM raw_orders
            WHERE order_status = 'delivered'
              AND order_delivered_customer_date IS NULL
        """,
    },
)


def run_quality_checks(
    connection: duckdb.DuckDBPyConnection,
) -> list[dict]:
    """Run configured data quality checks against registered source views."""
    results = []

    for check in QUALITY_CHECKS:
        try:
            count = connection.execute(check["sql"]).fetchall()[0][0]
        except Exception as exc:
            raise RuntimeError(f"Quality check '{check['name']}' failed to execute: {exc}") from exc

        if count == 0:
            status = "passed"
        elif check["severity"] == "error":
            status = "failed"
        else:
            status = "warning"

        results.append(
            {
                "name": check["name"],
                "severity": check["severity"],
                "status": status,
                "count": count,
                "description": check["description"],
            }
        )

    return results

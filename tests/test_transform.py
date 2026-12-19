import duckdb
import pytest

from app.transform import TRANSFORMATIONS, transform_sources


@pytest.fixture
def connection():
    conn = duckdb.connect(":memory:")

    conn.execute("""
        CREATE TABLE raw_orders (
            order_id VARCHAR,
            customer_id VARCHAR,
            order_status VARCHAR,
            order_purchase_timestamp TIMESTAMP,
            order_approved_at TIMESTAMP,
            order_delivered_carrier_date TIMESTAMP,
            order_delivered_customer_date TIMESTAMP,
            order_estimated_delivery_date TIMESTAMP
        );

        CREATE TABLE raw_order_items (
            order_id VARCHAR,
            order_item_id BIGINT,
            product_id VARCHAR,
            seller_id VARCHAR,
            shipping_limit_date TIMESTAMP,
            price DOUBLE,
            freight_value DOUBLE
        );

        CREATE TABLE raw_customers (
            customer_id VARCHAR,
            customer_unique_id VARCHAR,
            customer_zip_code_prefix VARCHAR,
            customer_city VARCHAR,
            customer_state VARCHAR
        );

        CREATE TABLE raw_products (
            product_id VARCHAR,
            product_category_name VARCHAR
        );

        CREATE TABLE raw_sellers (
            seller_id VARCHAR,
            seller_zip_code_prefix VARCHAR,
            seller_city VARCHAR,
            seller_state VARCHAR
        );

        CREATE TABLE raw_payments (
            order_id VARCHAR,
            payment_sequential BIGINT,
            payment_type VARCHAR,
            payment_installments BIGINT,
            payment_value DOUBLE
        );

        CREATE TABLE raw_reviews (
            review_id VARCHAR,
            order_id VARCHAR,
            review_score BIGINT,
            review_comment_title VARCHAR,
            review_comment_message VARCHAR,
            review_creation_date TIMESTAMP,
            review_answer_timestamp TIMESTAMP
        );

        CREATE TABLE raw_category_translation (
            product_category_name VARCHAR,
            product_category_name_english VARCHAR
        );
    """)

    conn.execute("""
        INSERT INTO raw_orders VALUES
        (
            'order-1',
            'customer-1',
            'delivered',
            TIMESTAMP '2026-01-01 10:00:00',
            TIMESTAMP '2026-01-01 11:00:00',
            TIMESTAMP '2026-01-02 10:00:00',
            TIMESTAMP '2026-01-04 10:00:00',
            TIMESTAMP '2026-01-03 10:00:00'
        ),
        (
            'order-2',
            'customer-2',
            'delivered',
            TIMESTAMP '2026-01-01 10:00:00',
            TIMESTAMP '2026-01-01 11:00:00',
            TIMESTAMP '2026-01-02 10:00:00',
            TIMESTAMP '2026-01-01 09:00:00',
            TIMESTAMP '2026-01-03 10:00:00'
        );

        INSERT INTO raw_order_items VALUES
        ('order-1', 1, 'product-1', 'seller-1', NULL, 10.00, 1.00),
        ('order-1', 2, 'product-2', 'seller-1', NULL, 20.00, 2.00),
        ('order-2', 1, 'product-1', 'seller-1', NULL, 5.00, 1.00);

        INSERT INTO raw_customers VALUES
        ('customer-1', 'unique-1', '12345', 'city-1', 'SP'),
        ('customer-2', 'unique-2', '54321', 'city-2', 'RJ');

        INSERT INTO raw_products VALUES
        ('product-1', 'category-1'),
        ('product-2', 'category-1');

        INSERT INTO raw_sellers VALUES
        ('seller-1', '12345', 'seller-city', 'SP');

        INSERT INTO raw_payments VALUES
        ('order-1', 1, 'credit_card', 1, 15.00),
        ('order-1', 2, 'voucher', 1, 20.00),
        ('order-2', 1, 'credit_card', 1, 6.00);

        INSERT INTO raw_reviews VALUES
        (
            'review-1', 'order-1', 5, NULL, NULL,
            TIMESTAMP '2026-01-05 10:00:00',
            TIMESTAMP '2026-01-06 10:00:00'
        ),
        (
            'review-1', 'order-1', 4, NULL, NULL,
            TIMESTAMP '2026-01-05 11:00:00',
            TIMESTAMP '2026-01-06 11:00:00'
        ),
        (
            'review-2', 'order-2', 3, NULL, NULL,
            TIMESTAMP '2026-01-05 12:00:00',
            TIMESTAMP '2026-01-06 12:00:00'
        );

        INSERT INTO raw_category_translation VALUES
        ('category-1', 'translated-category');
    """)

    yield conn
    conn.close()


def test_all_transformation_views_are_created(connection):
    results = transform_sources(connection)

    assert len(results) == len(TRANSFORMATIONS)

    for result in results:
        assert result["rows"] >= 0


def test_order_summary_has_one_row_per_order(connection):
    transform_sources(connection)

    total_orders = connection.execute("SELECT COUNT(*) FROM raw_orders").fetchone()[0]

    summary_rows = connection.execute("SELECT COUNT(*) FROM order_summary").fetchone()[0]

    distinct_orders = connection.execute(
        "SELECT COUNT(DISTINCT order_id) FROM order_summary"
    ).fetchone()[0]

    assert summary_rows == total_orders
    assert distinct_orders == total_orders


def test_items_and_payments_are_aggregated_independently(connection):
    transform_sources(connection)

    result = connection.execute("""
        SELECT
            item_count,
            item_value,
            freight_total,
            payment_count,
            payment_total
        FROM order_summary
        WHERE order_id = 'order-1'
    """).fetchone()

    assert result[0] == 2
    assert result[1] == pytest.approx(30.00)
    assert result[2] == pytest.approx(3.00)
    assert result[3] == 2
    assert result[4] == pytest.approx(35.00)


def test_aggregated_financial_totals_match_source(connection):
    transform_sources(connection)

    source_item_total = connection.execute("SELECT SUM(price) FROM raw_order_items").fetchone()[0]

    summary_item_total = connection.execute(
        "SELECT SUM(item_value) FROM order_item_summary"
    ).fetchone()[0]

    source_freight_total = connection.execute(
        "SELECT SUM(freight_value) FROM raw_order_items"
    ).fetchone()[0]

    summary_freight_total = connection.execute(
        "SELECT SUM(freight_total) FROM order_item_summary"
    ).fetchone()[0]

    source_payment_total = connection.execute(
        "SELECT SUM(payment_value) FROM raw_payments"
    ).fetchone()[0]

    summary_payment_total = connection.execute(
        "SELECT SUM(payment_total) FROM payment_summary"
    ).fetchone()[0]

    assert summary_item_total == pytest.approx(source_item_total)
    assert summary_freight_total == pytest.approx(source_freight_total)
    assert summary_payment_total == pytest.approx(source_payment_total)


def test_repeated_review_ids_are_preserved(connection):
    transform_sources(connection)

    source_rows = connection.execute("SELECT COUNT(*) FROM raw_reviews").fetchone()[0]

    staged_rows = connection.execute("SELECT COUNT(*) FROM stg_reviews").fetchone()[0]

    distinct_row_ids = connection.execute(
        "SELECT COUNT(DISTINCT review_row_id) FROM stg_reviews"
    ).fetchone()[0]

    repeated_source_ids = connection.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT review_id
            FROM stg_reviews
            GROUP BY review_id
            HAVING COUNT(*) > 1
        ) duplicates
    """).fetchone()[0]

    assert source_rows == 3
    assert staged_rows == source_rows
    assert distinct_row_ids == source_rows
    assert repeated_source_ids == 1


def test_negative_delivery_duration_is_null(connection):
    transform_sources(connection)

    result = connection.execute("""
        SELECT
            purchase_to_delivery_days,
            carrier_to_delivery_days,
            is_late_delivery
        FROM stg_orders
        WHERE order_id = 'order-2'
    """).fetchone()

    assert result[0] is None
    assert result[1] is None
    assert result[2] is False


def test_product_category_translation_is_applied(connection):
    transform_sources(connection)

    result = connection.execute("""
        SELECT product_category_name_english
        FROM stg_products
        WHERE product_id = 'product-1'
    """).fetchone()[0]

    assert result == "translated-category"


def test_review_row_ids_are_stable_across_repeated_transformations(connection):
    transform_sources(connection)

    first_ids = connection.execute("""
        SELECT review_row_id
        FROM stg_reviews
        ORDER BY review_row_id
    """).fetchall()

    transform_sources(connection)

    second_ids = connection.execute("""
        SELECT review_row_id
        FROM stg_reviews
        ORDER BY review_row_id
    """).fetchall()

    assert first_ids == second_ids

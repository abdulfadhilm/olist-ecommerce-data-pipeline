import duckdb
import pytest

from app.validation import run_quality_checks


@pytest.fixture
def connection():
    conn = duckdb.connect(":memory:")

    conn.execute("""
        CREATE TABLE raw_orders (
            order_id VARCHAR,
            customer_id VARCHAR,
            order_status VARCHAR,
            order_approved_at TIMESTAMP,
            order_delivered_carrier_date TIMESTAMP,
            order_delivered_customer_date TIMESTAMP
        );

        CREATE TABLE raw_order_items (
            order_id VARCHAR,
            order_item_id BIGINT,
            product_id VARCHAR,
            seller_id VARCHAR,
            price DOUBLE,
            freight_value DOUBLE
        );

        CREATE TABLE raw_customers (
            customer_id VARCHAR
        );

        CREATE TABLE raw_products (
            product_id VARCHAR
        );

        CREATE TABLE raw_sellers (
            seller_id VARCHAR
        );

        CREATE TABLE raw_payments (
            order_id VARCHAR,
            payment_sequential BIGINT,
            payment_installments BIGINT,
            payment_value DOUBLE
        );

        CREATE TABLE raw_reviews (
            review_id VARCHAR,
            order_id VARCHAR,
            review_score BIGINT
        );
    """)

    yield conn
    conn.close()


def test_empty_valid_sources_pass_all_checks(connection):
    results = run_quality_checks(connection)

    assert len(results) == 24
    assert all(result["status"] == "passed" for result in results)


def test_null_item_price_is_reported_as_error(connection):
    connection.execute("""
        INSERT INTO raw_order_items (price)
        VALUES (NULL)
    """)

    results = run_quality_checks(connection)
    check = next(result for result in results if result["name"] == "null_item_prices")

    assert check["severity"] == "error"
    assert check["status"] == "failed"
    assert check["count"] == 1


def test_null_freight_value_is_reported_as_error(connection):
    connection.execute("""
        INSERT INTO raw_order_items (freight_value)
        VALUES (NULL)
    """)

    results = run_quality_checks(connection)
    check = next(result for result in results if result["name"] == "null_freight_values")

    assert check["severity"] == "error"
    assert check["status"] == "failed"
    assert check["count"] == 1


def test_null_payment_value_is_reported_as_error(connection):
    connection.execute("""
        INSERT INTO raw_payments (payment_value)
        VALUES (NULL)
    """)

    results = run_quality_checks(connection)
    check = next(result for result in results if result["name"] == "null_payment_values")

    assert check["severity"] == "error"
    assert check["status"] == "failed"
    assert check["count"] == 1


def test_invalid_review_score_is_reported_as_error(connection):
    connection.execute("""
        INSERT INTO raw_reviews
        VALUES ('review-1', 'order-1', 6)
    """)

    results = run_quality_checks(connection)
    review_check = next(result for result in results if result["name"] == "invalid_review_scores")

    assert review_check["severity"] == "error"
    assert review_check["status"] == "failed"
    assert review_check["count"] == 1


def test_zero_installments_are_reported_as_warning(connection):
    connection.execute("""
        INSERT INTO raw_payments
        VALUES ('order-1', 1, 0, 58.69)
    """)

    results = run_quality_checks(connection)
    payment_check = next(
        result for result in results if result["name"] == "invalid_payment_installments"
    )

    assert payment_check["severity"] == "warning"
    assert payment_check["status"] == "warning"
    assert payment_check["count"] == 1


def test_repeated_review_ids_are_reported_without_deleting_rows(connection):
    connection.execute("""
        INSERT INTO raw_reviews VALUES
            ('review-1', 'order-1', 5),
            ('review-1', 'order-2', 5)
    """)

    results = run_quality_checks(connection)
    review_check = next(result for result in results if result["name"] == "repeated_review_ids")

    remaining_rows = connection.execute("SELECT COUNT(*) FROM raw_reviews").fetchall()[0][0]

    assert review_check["status"] == "warning"
    assert review_check["count"] == 1
    assert remaining_rows == 2


def test_orphan_order_customer_is_reported_as_error(connection):
    connection.execute("""
        INSERT INTO raw_orders (
            order_id,
            customer_id,
            order_status
        )
        VALUES ('order-1', 'missing-customer', 'delivered')
    """)

    results = run_quality_checks(connection)
    customer_check = next(
        result for result in results if result["name"] == "orphan_order_customers"
    )

    assert customer_check["status"] == "failed"
    assert customer_check["count"] == 1

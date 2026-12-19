import duckdb
import pytest

from app.analytics import EXPECTED_ANALYTICS_VIEWS, build_analytics
from app.config import SQL_DIR


def test_build_analytics_creates_all_expected_views(tmp_path):
    connection = duckdb.connect(":memory:")

    try:
        connection.execute("""
            CREATE TABLE orders (
                order_id VARCHAR,
                order_status VARCHAR,
                order_purchase_timestamp TIMESTAMP,
                purchase_to_delivery_days DOUBLE,
                is_late_delivery BOOLEAN
            )
        """)

        connection.execute("""
            CREATE TABLE order_summary (
                order_id VARCHAR,
                order_status VARCHAR,
                order_purchase_timestamp TIMESTAMP,
                item_value DOUBLE,
                freight_total DOUBLE,
                item_and_freight_total DOUBLE,
                customer_unique_id VARCHAR,
                customer_state VARCHAR
            )
        """)

        connection.execute("""
            CREATE TABLE order_items (
                order_id VARCHAR,
                product_id VARCHAR,
                seller_id VARCHAR,
                price DOUBLE,
                freight_value DOUBLE,
                item_total_value DOUBLE
            )
        """)

        connection.execute("""
            CREATE TABLE products (
                product_id VARCHAR,
                product_category_name VARCHAR,
                product_category_name_english VARCHAR
            )
        """)

        connection.execute("""
            CREATE TABLE sellers (
                seller_id VARCHAR,
                seller_city VARCHAR,
                seller_state VARCHAR
            )
        """)

        connection.execute("""
            CREATE TABLE payments (
                order_id VARCHAR,
                payment_type VARCHAR,
                payment_value DOUBLE
            )
        """)

        connection.execute("""
            CREATE TABLE reviews (
                review_id VARCHAR,
                review_score BIGINT
            )
        """)

        connection.execute("""
            INSERT INTO orders VALUES
            ('o1', 'delivered', TIMESTAMP '2018-01-10', 5, FALSE),
            ('o2', 'canceled', TIMESTAMP '2018-01-12', NULL, NULL)
        """)

        connection.execute("""
            INSERT INTO order_summary VALUES
            ('o1', 'delivered', TIMESTAMP '2018-01-10', 100, 10, 110, 'c1', 'SP'),
            ('o2', 'canceled', TIMESTAMP '2018-01-12', 0, 0, 0, 'c2', 'RJ')
        """)

        connection.execute("""
            INSERT INTO order_items VALUES
            ('o1', 'p1', 's1', 100, 10, 110)
        """)

        connection.execute("""
            INSERT INTO products VALUES
            ('p1', 'beleza', 'health_beauty')
        """)

        connection.execute("""
            INSERT INTO sellers VALUES
            ('s1', 'sao paulo', 'SP')
        """)

        connection.execute("""
            INSERT INTO payments VALUES
            ('o1', 'credit_card', 110)
        """)

        connection.execute("""
            INSERT INTO reviews VALUES
            ('r1', 5)
        """)

        results = build_analytics(connection, SQL_DIR / "analytics.sql")

        assert len(results) == 8
        assert {item["view"] for item in results} == set(EXPECTED_ANALYTICS_VIEWS)

        monthly = connection.execute(
            "SELECT delivered_orders, total_revenue FROM analytics_monthly_sales"
        ).fetchone()

        assert monthly == (1, 110.0)

        category = connection.execute(
            "SELECT product_category, total_revenue FROM analytics_category_sales"
        ).fetchone()

        assert category == ("health_beauty", 110.0)

        status = connection.execute(
            """
            SELECT order_status, order_count
            FROM analytics_order_status
            ORDER BY order_status
            """
        ).fetchall()

        assert status == [("canceled", 1), ("delivered", 1)]

    finally:
        connection.close()


def test_build_analytics_rejects_missing_sql_file(tmp_path):
    connection = duckdb.connect(":memory:")

    try:
        with pytest.raises(FileNotFoundError):
            build_analytics(connection, tmp_path / "missing.sql")
    finally:
        connection.close()


def test_build_analytics_rejects_empty_sql_file(tmp_path):
    connection = duckdb.connect(":memory:")
    sql_path = tmp_path / "analytics.sql"
    sql_path.write_text("", encoding="utf-8")

    try:
        with pytest.raises(ValueError, match="no statements"):
            build_analytics(connection, sql_path)
    finally:
        connection.close()

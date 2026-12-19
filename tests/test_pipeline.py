import csv

import duckdb
import pytest

from app.pipeline import run_pipeline


def _write_csv(raw_dir, filename, rows):
    path = raw_dir / filename

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def _create_source_files(raw_dir):
    raw_dir.mkdir(parents=True)

    sources = {
        "olist_orders_dataset.csv": [
            {
                "order_id": "order_001",
                "customer_id": "customer_001",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-01-10 10:00:00",
                "order_approved_at": "2018-01-10 11:00:00",
                "order_delivered_carrier_date": "2018-01-11 09:00:00",
                "order_delivered_customer_date": "2018-01-12 12:00:00",
                "order_estimated_delivery_date": "2018-01-15 00:00:00",
            }
        ],
        "olist_order_items_dataset.csv": [
            {
                "order_id": "order_001",
                "order_item_id": 1,
                "product_id": "product_001",
                "seller_id": "seller_001",
                "shipping_limit_date": "2018-01-15 00:00:00",
                "price": 100.0,
                "freight_value": 20.0,
            }
        ],
        "olist_customers_dataset.csv": [
            {
                "customer_id": "customer_001",
                "customer_unique_id": "unique_customer_001",
                "customer_zip_code_prefix": 12345,
                "customer_city": "Sao Paulo",
                "customer_state": "SP",
            }
        ],
        "olist_products_dataset.csv": [
            {
                "product_id": "product_001",
                "product_category_name": "books",
                "product_name_lenght": 20,
                "product_description_lenght": 100,
                "product_photos_qty": 2,
                "product_weight_g": 500,
                "product_length_cm": 20,
                "product_height_cm": 10,
                "product_width_cm": 15,
            }
        ],
        "olist_sellers_dataset.csv": [
            {
                "seller_id": "seller_001",
                "seller_zip_code_prefix": 54321,
                "seller_city": "Sao Paulo",
                "seller_state": "SP",
            }
        ],
        "olist_order_payments_dataset.csv": [
            {
                "order_id": "order_001",
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 1,
                "payment_value": 120.0,
            }
        ],
        "olist_order_reviews_dataset.csv": [
            {
                "review_id": "review_001",
                "order_id": "order_001",
                "review_score": 5,
                "review_comment_title": "Great",
                "review_comment_message": "Arrived on time",
                "review_creation_date": "2018-01-13 00:00:00",
                "review_answer_timestamp": "2018-01-14 00:00:00",
            }
        ],
        "product_category_name_translation.csv": [
            {
                "product_category_name": "books",
                "product_category_name_english": "books",
            }
        ],
    }

    for filename, rows in sources.items():
        _write_csv(raw_dir, filename, rows)


def test_missing_source_files_produce_failure_report(tmp_path):
    report_path = tmp_path / "reports" / "pipeline_report.json"
    log_path = tmp_path / "logs" / "pipeline.log"

    report = run_pipeline(
        raw_dir=tmp_path / "missing_raw",
        database_path=tmp_path / "test.duckdb",
        processed_dir=tmp_path / "processed",
        report_path=report_path,
        log_path=log_path,
    )

    assert report["status"] == "failed"
    assert len(report["errors"]) == 1
    assert report["errors"][0]["type"] == "FileNotFoundError"
    assert report_path.is_file()
    assert log_path.is_file()
    assert report["warehouse"] == []


def test_pipeline_completes_with_valid_source_files(tmp_path):
    raw_dir = tmp_path / "raw"
    database_path = tmp_path / "warehouse.duckdb"
    processed_dir = tmp_path / "processed"
    report_path = tmp_path / "reports" / "pipeline_report.json"
    log_path = tmp_path / "logs" / "pipeline.log"

    _create_source_files(raw_dir)

    report = run_pipeline(
        raw_dir=raw_dir,
        database_path=database_path,
        processed_dir=processed_dir,
        report_path=report_path,
        log_path=log_path,
    )

    assert report["status"] == "completed"
    assert report["errors"] == []

    assert report["summary"]["source_files"] == 8
    assert report["summary"]["quality_checks"] == 21
    assert report["summary"]["failed_checks"] == 0
    assert report["summary"]["warning_checks"] == 0
    assert report["summary"]["warning_records"] == 0
    assert report["summary"]["warehouse_tables"] == 9
    assert report["summary"]["analytics_views"] == 8

    assert len(report["transformations"]) == 12
    assert len(report["warehouse"]) == 9
    assert len(report["analytics"]) == 8

    assert report_path.is_file()
    assert log_path.is_file()
    assert database_path.is_file()

    for filename in (
        "orders.parquet",
        "order_items.parquet",
        "customers.parquet",
        "products.parquet",
        "sellers.parquet",
        "payments.parquet",
        "reviews.parquet",
        "category_translation.parquet",
        "order_summary.parquet",
    ):
        assert (processed_dir / filename).is_file()

    connection = duckdb.connect(str(database_path), read_only=True)

    try:
        order_count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

        assert order_count == 1

        summary = connection.execute(
            """
            SELECT
                item_value,
                freight_total,
                item_and_freight_total
            FROM order_summary
            """
        ).fetchone()

        assert summary == pytest.approx((100.0, 20.0, 120.0))

        monthly_revenue = connection.execute(
            """
            SELECT total_revenue
            FROM analytics_monthly_sales
            """
        ).fetchone()[0]

        assert monthly_revenue == pytest.approx(120.0)

        category = connection.execute(
            """
            SELECT product_category
            FROM analytics_category_sales
            """
        ).fetchone()[0]

        assert category == "books"

    finally:
        connection.close()

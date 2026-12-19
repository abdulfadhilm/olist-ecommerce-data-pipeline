import csv
from pathlib import Path

import duckdb

from app.config import RAW_DIR, REQUIRED_SOURCE_FILES

SOURCE_VIEWS = {
    "olist_orders_dataset.csv": "raw_orders",
    "olist_order_items_dataset.csv": "raw_order_items",
    "olist_customers_dataset.csv": "raw_customers",
    "olist_products_dataset.csv": "raw_products",
    "olist_sellers_dataset.csv": "raw_sellers",
    "olist_order_payments_dataset.csv": "raw_payments",
    "olist_order_reviews_dataset.csv": "raw_reviews",
    "product_category_name_translation.csv": "raw_category_translation",
}

REQUIRED_SOURCE_COLUMNS = {
    "olist_orders_dataset.csv": {
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    },
    "olist_order_items_dataset.csv": {
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "shipping_limit_date",
        "price",
        "freight_value",
    },
    "olist_customers_dataset.csv": {
        "customer_id",
        "customer_unique_id",
        "customer_zip_code_prefix",
        "customer_city",
        "customer_state",
    },
    "olist_products_dataset.csv": {
        "product_id",
        "product_category_name",
    },
    "olist_sellers_dataset.csv": {
        "seller_id",
        "seller_zip_code_prefix",
        "seller_city",
        "seller_state",
    },
    "olist_order_payments_dataset.csv": {
        "order_id",
        "payment_sequential",
        "payment_type",
        "payment_installments",
        "payment_value",
    },
    "olist_order_reviews_dataset.csv": {
        "review_id",
        "order_id",
        "review_score",
        "review_comment_title",
        "review_comment_message",
        "review_creation_date",
        "review_answer_timestamp",
    },
    "product_category_name_translation.csv": {
        "product_category_name",
        "product_category_name_english",
    },
}


def check_source_files(raw_dir: Path = RAW_DIR) -> None:
    missing = [filename for filename in REQUIRED_SOURCE_FILES if not (raw_dir / filename).is_file()]

    if missing:
        missing_list = "\n".join(f"- {filename}" for filename in missing)
        raise FileNotFoundError(
            f"Required source files are missing from {raw_dir}:\n{missing_list}"
        )


def check_source_schemas(raw_dir: Path = RAW_DIR) -> None:
    """Check that required source CSV columns are present."""
    errors = []

    for filename, required_columns in REQUIRED_SOURCE_COLUMNS.items():
        path = raw_dir / filename

        try:
            with path.open("r", encoding="utf-8-sig", newline="") as file:
                header = next(csv.reader(file), [])

        except (OSError, UnicodeError, csv.Error) as exc:
            errors.append(f"{filename}: could not read CSV header: {exc}")
            continue

        if not header:
            errors.append(f"{filename}: CSV header is missing or empty.")
            continue

        missing_columns = sorted(required_columns - set(header))

        if missing_columns:
            errors.append(f"{filename}: missing columns: {', '.join(missing_columns)}")

    if errors:
        details = "\n".join(f"- {error}" for error in errors)
        raise ValueError(f"Source schema validation failed:\n{details}")


def ingest_sources(
    connection: duckdb.DuckDBPyConnection,
    raw_dir: Path = RAW_DIR,
) -> list[dict]:
    check_source_files(raw_dir)
    check_source_schemas(raw_dir)

    source_metadata = []

    for filename in REQUIRED_SOURCE_FILES:
        path = (raw_dir / filename).resolve()
        view_name = SOURCE_VIEWS[filename]
        csv_path = path.as_posix().replace("'", "''")

        try:
            connection.execute(
                f"""
                CREATE OR REPLACE TEMP VIEW {view_name} AS
                SELECT *
                FROM read_csv('{csv_path}', header = true, auto_detect = true)
                """
            )

            row_count = connection.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0]

            schema = connection.execute(f"DESCRIBE {view_name}").fetchall()

            source_metadata.append(
                {
                    "file": filename,
                    "view": view_name,
                    "rows": row_count,
                    "columns": [row[0] for row in schema],
                    "types": [row[1] for row in schema],
                }
            )

        except Exception as exc:
            raise RuntimeError(f"Failed to ingest source file '{filename}': {exc}") from exc

    return source_metadata

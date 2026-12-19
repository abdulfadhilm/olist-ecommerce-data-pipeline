from pathlib import Path
from uuid import uuid4

import duckdb

from app.config import PROCESSED_DIR

WAREHOUSE_TABLES = (
    ("orders", "stg_orders", "orders.parquet"),
    ("order_items", "stg_order_items", "order_items.parquet"),
    ("customers", "stg_customers", "customers.parquet"),
    ("products", "stg_products", "products.parquet"),
    ("sellers", "stg_sellers", "sellers.parquet"),
    ("payments", "stg_payments", "payments.parquet"),
    ("reviews", "stg_reviews", "reviews.parquet"),
    (
        "category_translation",
        "stg_category_translation",
        "category_translation.parquet",
    ),
    ("order_summary", "order_summary", "order_summary.parquet"),
)


def build_warehouse(
    connection: duckdb.DuckDBPyConnection,
    processed_dir: Path = PROCESSED_DIR,
) -> list[dict]:
    """Build permanent DuckDB tables and corresponding Parquet files."""
    processed_dir = Path(processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)

    metadata = []
    temporary_files = []
    transaction_started = False

    try:
        for table_name, view_name, filename in WAREHOUSE_TABLES:
            row_count = connection.execute(f"SELECT COUNT(*) FROM {view_name}").fetchall()[0][0]

            final_path = processed_dir / filename
            temporary_path = processed_dir / (f".{table_name}.{uuid4().hex}.tmp.parquet")
            sql_path = temporary_path.resolve().as_posix().replace("'", "''")

            connection.execute(
                f"""
                COPY (SELECT * FROM {view_name})
                TO '{sql_path}'
                (FORMAT PARQUET, COMPRESSION ZSTD)
                """
            ).fetchall()

            temporary_files.append((temporary_path, final_path))

            metadata.append(
                {
                    "table": table_name,
                    "view": view_name,
                    "rows": row_count,
                    "parquet_file": filename,
                }
            )

        connection.execute("BEGIN TRANSACTION").fetchall()
        transaction_started = True

        for table_name, view_name, _ in WAREHOUSE_TABLES:
            connection.execute(
                f"""
                CREATE OR REPLACE TABLE {table_name} AS
                SELECT * FROM {view_name}
                """
            ).fetchall()

        connection.execute("COMMIT").fetchall()
        transaction_started = False

        for temporary_path, final_path in temporary_files:
            temporary_path.replace(final_path)

        return metadata

    except Exception as exc:
        if transaction_started:
            connection.execute("ROLLBACK").fetchall()

        raise RuntimeError(f"Warehouse build failed: {exc}") from exc

    finally:
        for temporary_path, _ in temporary_files:
            if temporary_path.exists():
                temporary_path.unlink()

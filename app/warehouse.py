import shutil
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
    """Build warehouse tables and publish Parquet files with rollback on failure."""
    processed_dir = Path(processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)

    metadata = []
    temporary_files = []
    backups = {}
    published_files = []
    transaction_started = False
    preserve_backups = False

    try:
        for table_name, view_name, filename in WAREHOUSE_TABLES:
            row_count = connection.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0]

            final_path = processed_dir / filename
            temporary_path = processed_dir / (f".{table_name}.{uuid4().hex}.tmp.parquet")
            sql_path = temporary_path.resolve().as_posix().replace("'", "''")

            connection.execute(
                f"""
                COPY (SELECT * FROM {view_name})
                TO '{sql_path}'
                (FORMAT PARQUET, COMPRESSION ZSTD)
                """
            )

            temporary_files.append((temporary_path, final_path))

            metadata.append(
                {
                    "table": table_name,
                    "view": view_name,
                    "rows": row_count,
                    "parquet_file": filename,
                }
            )

        for _, final_path in temporary_files:
            if final_path.exists():
                backup_path = processed_dir / (f".{final_path.stem}.{uuid4().hex}.backup.parquet")
                shutil.copy2(final_path, backup_path)
                backups[final_path] = backup_path

        connection.execute("BEGIN TRANSACTION")
        transaction_started = True

        for table_name, view_name, _ in WAREHOUSE_TABLES:
            connection.execute(
                f"""
                CREATE OR REPLACE TABLE {table_name} AS
                SELECT * FROM {view_name}
                """
            )

        for temporary_path, final_path in temporary_files:
            temporary_path.replace(final_path)
            published_files.append(final_path)

        connection.execute("COMMIT")
        transaction_started = False

        return metadata

    except Exception as exc:
        rollback_errors = []

        if transaction_started:
            try:
                connection.execute("ROLLBACK")
                transaction_started = False
            except Exception as rollback_exc:
                rollback_errors.append(f"Database rollback failed: {rollback_exc}")

        for final_path in reversed(published_files):
            try:
                backup_path = backups.get(final_path)

                if backup_path is not None and backup_path.exists():
                    backup_path.replace(final_path)
                else:
                    final_path.unlink(missing_ok=True)

            except Exception as restore_exc:
                rollback_errors.append(f"Could not restore {final_path.name}: {restore_exc}")

        message = f"Warehouse build failed: {exc}"

        if rollback_errors:
            preserve_backups = True
            message += " | " + " | ".join(rollback_errors)

        raise RuntimeError(message) from exc

    finally:
        for temporary_path, _ in temporary_files:
            temporary_path.unlink(missing_ok=True)

        if not preserve_backups:
            for backup_path in backups.values():
                backup_path.unlink(missing_ok=True)

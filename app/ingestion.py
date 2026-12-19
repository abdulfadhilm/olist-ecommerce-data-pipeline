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


def check_source_files(raw_dir: Path = RAW_DIR) -> None:
    missing = [filename for filename in REQUIRED_SOURCE_FILES if not (raw_dir / filename).is_file()]

    if missing:
        missing_list = "\n".join(f"- {filename}" for filename in missing)
        raise FileNotFoundError(
            f"Required source files are missing from {raw_dir}:\n{missing_list}"
        )


def ingest_sources(
    connection: duckdb.DuckDBPyConnection,
    raw_dir: Path = RAW_DIR,
) -> list[dict]:
    check_source_files(raw_dir)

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

            row_count = connection.execute(f"SELECT COUNT(*) FROM {view_name}").fetchall()[0][0]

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

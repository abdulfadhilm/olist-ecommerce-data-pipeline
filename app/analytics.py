from pathlib import Path

import duckdb

from app.config import SQL_DIR

EXPECTED_ANALYTICS_VIEWS = (
    "analytics_monthly_sales",
    "analytics_category_sales",
    "analytics_state_sales",
    "analytics_order_status",
    "analytics_payment_mix",
    "analytics_delivery_performance",
    "analytics_review_scores",
    "analytics_seller_performance",
)


def build_analytics(
    connection: duckdb.DuckDBPyConnection,
    sql_path: Path = SQL_DIR / "analytics.sql",
) -> list[dict]:
    """Create and verify the analytical views in DuckDB."""
    sql_path = Path(sql_path)

    if not sql_path.is_file():
        raise FileNotFoundError(f"Analytics SQL file not found: {sql_path}")

    sql_text = sql_path.read_text(encoding="utf-8")
    statements = [statement.strip() for statement in sql_text.split(";") if statement.strip()]

    if not statements:
        raise ValueError("Analytics SQL file contains no statements.")

    for statement in statements:
        connection.execute(statement)

    results = []

    for view in EXPECTED_ANALYTICS_VIEWS:
        exists = connection.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.views
            WHERE table_name = ?
            """,
            [view],
        ).fetchone()[0]

        if exists != 1:
            raise RuntimeError(f"Expected analytics view was not created: {view}")

        row_count = connection.execute(f'SELECT COUNT(*) FROM "{view}"').fetchone()[0]

        results.append({"view": view, "rows": row_count})

    return results

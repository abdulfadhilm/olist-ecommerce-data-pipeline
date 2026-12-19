import duckdb
import pytest

from app.warehouse import WAREHOUSE_TABLES, build_warehouse


@pytest.fixture
def connection():
    conn = duckdb.connect(":memory:")

    for _, view_name, _ in WAREHOUSE_TABLES:
        conn.execute(
            f"""
            CREATE TABLE {view_name} AS
            SELECT 1 AS record_id
            """
        )

    yield conn
    conn.close()


def test_build_warehouse_creates_all_tables_and_parquet_files(connection, tmp_path):
    results = build_warehouse(connection, tmp_path)

    assert len(results) == len(WAREHOUSE_TABLES)

    for result in results:
        table_name = result["table"]
        parquet_path = tmp_path / result["parquet_file"]

        table_count = connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchall()[0][0]

        parquet_count = connection.execute(
            "SELECT COUNT(*) FROM read_parquet(?)",
            [str(parquet_path)],
        ).fetchall()[0][0]

        assert result["rows"] == 1
        assert table_count == 1
        assert parquet_path.is_file()
        assert parquet_count == 1


def test_rebuilding_warehouse_replaces_existing_data(connection, tmp_path):
    build_warehouse(connection, tmp_path)

    connection.execute("INSERT INTO stg_orders VALUES (2)")

    results = build_warehouse(connection, tmp_path)

    order_count = connection.execute("SELECT COUNT(*) FROM orders").fetchall()[0][0]

    parquet_count = connection.execute(
        "SELECT COUNT(*) FROM read_parquet(?)",
        [str(tmp_path / "orders.parquet")],
    ).fetchall()[0][0]

    order_metadata = next(result for result in results if result["table"] == "orders")

    assert order_count == 2
    assert parquet_count == 2
    assert order_metadata["rows"] == 2


def test_failed_export_does_not_replace_warehouse_tables(tmp_path):
    connection = duckdb.connect(":memory:")

    try:
        for _, view_name, _ in WAREHOUSE_TABLES[:-1]:
            connection.execute(
                f"""
                CREATE TABLE {view_name} AS
                SELECT 1 AS record_id
                """
            )

        with pytest.raises(RuntimeError, match="Warehouse build failed"):
            build_warehouse(connection, tmp_path)

        table_count = connection.execute("""
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = 'main'
              AND table_type = 'BASE TABLE'
        """).fetchall()[0][0]

        parquet_files = list(tmp_path.glob("*.parquet"))
        temporary_files = list(tmp_path.glob(".*.tmp.parquet"))

        assert table_count == len(WAREHOUSE_TABLES) - 1
        assert parquet_files == []
        assert temporary_files == []

    finally:
        connection.close()


def test_failed_parquet_publish_preserves_existing_outputs(connection, tmp_path, monkeypatch):
    from pathlib import Path

    build_warehouse(connection, tmp_path)

    original_parquet = {
        filename: (tmp_path / filename).read_bytes() for _, _, filename in WAREHOUSE_TABLES
    }

    connection.execute("INSERT INTO stg_orders VALUES (2)")

    original_replace = Path.replace

    def fail_during_publish(self, target):
        target = Path(target)

        if target.name == "order_items.parquet" and ".tmp.parquet" in self.name:
            raise OSError("Simulated Parquet publishing failure.")

        return original_replace(self, target)

    monkeypatch.setattr(Path, "replace", fail_during_publish)

    with pytest.raises(RuntimeError, match="Warehouse build failed"):
        build_warehouse(connection, tmp_path)

    order_count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

    assert order_count == 1

    for filename, original_bytes in original_parquet.items():
        assert (tmp_path / filename).read_bytes() == original_bytes

    assert list(tmp_path.glob(".*.tmp.parquet")) == []


def test_failed_restore_preserves_backup_files(connection, tmp_path, monkeypatch):
    from pathlib import Path

    build_warehouse(connection, tmp_path)

    original_orders = (tmp_path / "orders.parquet").read_bytes()
    connection.execute("INSERT INTO stg_orders VALUES (2)")

    original_replace = Path.replace

    def fail_during_publish_and_restore(self, target):
        target = Path(target)

        if target.name == "order_items.parquet" and ".tmp.parquet" in self.name:
            raise OSError("Simulated Parquet publishing failure.")

        if target.name == "orders.parquet" and ".backup.parquet" in self.name:
            raise OSError("Simulated backup restoration failure.")

        return original_replace(self, target)

    monkeypatch.setattr(Path, "replace", fail_during_publish_and_restore)

    with pytest.raises(RuntimeError, match="Could not restore orders.parquet"):
        build_warehouse(connection, tmp_path)

    assert (tmp_path / "orders.parquet").read_bytes() != original_orders

    backup_files = list(tmp_path.glob(".orders.*.backup.parquet"))

    assert len(backup_files) == 1
    assert backup_files[0].read_bytes() == original_orders

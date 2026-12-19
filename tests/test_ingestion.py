import pytest

from app.config import REQUIRED_SOURCE_FILES
from app.ingestion import REQUIRED_SOURCE_COLUMNS, check_source_files, check_source_schemas


def test_check_source_files_accepts_all_required_files(tmp_path):
    for filename in REQUIRED_SOURCE_FILES:
        (tmp_path / filename).touch()

    check_source_files(tmp_path)


def test_check_source_files_reports_missing_files(tmp_path):
    with pytest.raises(FileNotFoundError) as error:
        check_source_files(tmp_path)

    for filename in REQUIRED_SOURCE_FILES:
        assert filename in str(error.value)


def test_check_source_schemas_accepts_required_columns_and_extra_columns(tmp_path):
    for filename, columns in REQUIRED_SOURCE_COLUMNS.items():
        header = sorted(columns) + ["extra_column"]
        (tmp_path / filename).write_text(
            ",".join(header) + "\n",
            encoding="utf-8",
        )

    check_source_schemas(tmp_path)


def test_check_source_schemas_reports_missing_columns(tmp_path):
    for filename, columns in REQUIRED_SOURCE_COLUMNS.items():
        header = sorted(columns)
        if filename == "olist_orders_dataset.csv":
            header.remove("order_id")

        (tmp_path / filename).write_text(
            ",".join(header) + "\n",
            encoding="utf-8",
        )

    with pytest.raises(ValueError, match="Source schema validation failed"):
        check_source_schemas(tmp_path)


def test_check_source_schemas_rejects_empty_headers(tmp_path):
    for filename, columns in REQUIRED_SOURCE_COLUMNS.items():
        header = ",".join(sorted(columns)) if filename != "olist_orders_dataset.csv" else ""

        (tmp_path / filename).write_text(
            header + "\n",
            encoding="utf-8",
        )

    with pytest.raises(ValueError, match="CSV header is missing or empty"):
        check_source_schemas(tmp_path)

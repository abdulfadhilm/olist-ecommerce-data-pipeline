import pytest

from app.config import REQUIRED_SOURCE_FILES
from app.ingestion import check_source_files


def test_check_source_files_accepts_all_required_files(tmp_path):
    for filename in REQUIRED_SOURCE_FILES:
        (tmp_path / filename).touch()

    check_source_files(tmp_path)


def test_check_source_files_reports_missing_files(tmp_path):
    with pytest.raises(FileNotFoundError) as error:
        check_source_files(tmp_path)

    for filename in REQUIRED_SOURCE_FILES:
        assert filename in str(error.value)

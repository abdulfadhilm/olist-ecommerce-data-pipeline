import json
import logging
import time
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from app.analytics import build_analytics
from app.config import (
    DATABASE_PATH,
    LOG_PATH,
    PROCESSED_DIR,
    RAW_DIR,
    REPORT_PATH,
)
from app.ingestion import ingest_sources
from app.transform import transform_sources
from app.validation import run_quality_checks
from app.warehouse import build_warehouse


def _timestamp() -> str:
    return datetime.now(UTC).isoformat()


def _write_report(report: dict, report_path: Path) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = report_path.with_name(f".{report_path.name}.tmp")

    try:
        temporary_path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8",
        )
        temporary_path.replace(report_path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _create_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(f"olist_pipeline_{id(log_path)}_{time.time_ns()}")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)

    return logger


def run_pipeline(
    raw_dir: Path = RAW_DIR,
    database_path: Path = DATABASE_PATH,
    processed_dir: Path = PROCESSED_DIR,
    report_path: Path = REPORT_PATH,
    log_path: Path = LOG_PATH,
) -> dict:
    raw_dir = Path(raw_dir)
    database_path = Path(database_path)
    processed_dir = Path(processed_dir)
    report_path = Path(report_path)
    log_path = Path(log_path)

    started_at = _timestamp()
    start_time = time.perf_counter()

    report = {
        "project": "Olist E-Commerce Data Pipeline",
        "status": "running",
        "started_at": started_at,
        "finished_at": None,
        "duration_seconds": None,
        "source_files": [],
        "quality_checks": [],
        "transformations": [],
        "warehouse": [],
        "analytics": [],
        "summary": {
            "source_files": 0,
            "quality_checks": 0,
            "failed_checks": 0,
            "warning_checks": 0,
            "warning_records": 0,
            "warehouse_tables": 0,
            "analytics_views": 0,
        },
        "errors": [],
    }

    logger = None
    connection = None

    try:
        logger = _create_logger(log_path)
        logger.info("Pipeline execution started.")

        database_path.parent.mkdir(parents=True, exist_ok=True)
        processed_dir.mkdir(parents=True, exist_ok=True)

        connection = duckdb.connect(str(database_path))

        logger.info("Starting source ingestion.")
        report["source_files"] = ingest_sources(connection, raw_dir)
        report["summary"]["source_files"] = len(report["source_files"])
        logger.info(
            "Registered %s source files.",
            len(report["source_files"]),
        )

        logger.info("Running data-quality checks.")
        report["quality_checks"] = run_quality_checks(connection)

        failed_checks = [check for check in report["quality_checks"] if check["status"] == "failed"]
        warning_checks = [
            check for check in report["quality_checks"] if check["status"] == "warning"
        ]

        report["summary"]["quality_checks"] = len(report["quality_checks"])
        report["summary"]["failed_checks"] = len(failed_checks)
        report["summary"]["warning_checks"] = len(warning_checks)
        report["summary"]["warning_records"] = sum(check["count"] for check in warning_checks)

        for check in report["quality_checks"]:
            level = {
                "failed": logging.ERROR,
                "warning": logging.WARNING,
            }.get(check["status"], logging.INFO)

            logger.log(
                level,
                "Quality check %s: %s (%s records).",
                check["name"],
                check["status"],
                check["count"],
            )

        if failed_checks:
            names = ", ".join(check["name"] for check in failed_checks)
            raise RuntimeError(f"Data-quality validation failed: {names}")

        logger.info("All error-severity checks passed.")

        logger.info("Starting transformations.")
        report["transformations"] = transform_sources(connection)
        logger.info(
            "Created %s transformation views.",
            len(report["transformations"]),
        )

        logger.info("Building warehouse tables and Parquet files.")
        report["warehouse"] = build_warehouse(connection, processed_dir)
        report["summary"]["warehouse_tables"] = len(report["warehouse"])

        logger.info("Building analytical views.")
        report["analytics"] = build_analytics(connection)
        report["summary"]["analytics_views"] = len(report["analytics"])

        logger.info(
            "Created %s analytical views.",
            len(report["analytics"]),
        )

        report["status"] = "completed_with_warnings" if warning_checks else "completed"
        logger.info("Pipeline completed with status: %s.", report["status"])

    except Exception as exc:
        report["status"] = "failed"
        report["errors"].append(
            {
                "type": type(exc).__name__,
                "message": str(exc),
            }
        )

        if logger is not None:
            logger.exception("Pipeline execution failed.")

    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception as exc:
                report["status"] = "failed"
                report["errors"].append(
                    {
                        "type": type(exc).__name__,
                        "message": f"Failed to close database connection: {exc}",
                    }
                )

                if logger is not None:
                    logger.exception("Failed to close database connection.")

        report["finished_at"] = _timestamp()
        report["duration_seconds"] = round(
            time.perf_counter() - start_time,
            3,
        )

        try:
            _write_report(report, report_path)
        except Exception as exc:
            report["status"] = "failed"
            report["errors"].append(
                {
                    "type": "ReportWriteError",
                    "message": str(exc),
                }
            )

            if logger is not None:
                logger.exception("Could not save the execution report.")

        if logger is not None:
            logger.info("Pipeline execution finished.")

            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)

    return report

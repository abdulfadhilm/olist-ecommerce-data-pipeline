import json

from app.pipeline import run_pipeline


def main() -> int:
    report = run_pipeline()

    print(json.dumps(report, indent=2, default=str))

    if report["status"] == "failed":
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

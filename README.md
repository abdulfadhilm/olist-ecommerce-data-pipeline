# Olist E-Commerce Data Pipeline

This project builds a data pipeline for the Brazilian E-Commerce Public Dataset by Olist. It takes raw CSV files through ingestion, validation and transformation to prepare datasets for analysis.

The pipeline uses Python, SQL and DuckDB to process the data locally. It stores the results in an analytical database, exports them as Parquet files and creates SQL views for exploring sales, orders, payments, delivery performance and seller activity.

## Pipeline

```text
Olist CSV files
      |
      v
Data ingestion
      |
      v
Schema checks and validation
      |
      v
Data transformation
      |
      v
DuckDB warehouse
      |
      +----> Parquet exports
      |
      v
SQL analytics views
```

The pipeline also generates an execution report and log.

Order items and payments are aggregated separately before joining the order summary. This prevents one-to-many joins from inflating totals.

## Dataset

**Source:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Download the dataset and place these eight CSV files in `data/raw/`:

- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`
- `product_category_name_translation.csv`

The geolocation file is not required. Dataset files are not included in this repository.

## What the Pipeline Produces

The pipeline creates a DuckDB warehouse with nine tables:

`orders`, `order_items`, `customers`, `products`, `sellers`, `payments`, `reviews`, `category_translation` and `order_summary`.

Each table is also exported as a ZSTD-compressed Parquet file.

Eight SQL analytics views are created:

| View | Purpose |
|---|---|
| `analytics_monthly_sales` | Monthly delivered sales |
| `analytics_category_sales` | Sales by product category |
| `analytics_state_sales` | Sales by customer state |
| `analytics_order_status` | Order status distribution |
| `analytics_payment_mix` | Payment methods |
| `analytics_delivery_performance` | Delivery times and late deliveries |
| `analytics_review_scores` | Review score distribution |
| `analytics_seller_performance` | Seller-level sales |

## Data Quality

The pipeline runs 24 data quality checks:

- **19 error checks:** Invalid values, duplicate identifiers and missing relationships.
- **5 warning checks:** Installment issues, repeated review IDs and timestamp inconsistencies.

Failed error checks stop the pipeline. Warning findings are reported without automatically removing the affected records.

Source files are also checked for required columns before ingestion.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Pipeline execution, ingestion and validation |
| SQL | Data transformations and analytics |
| DuckDB | Analytical database and data processing |
| Parquet | Storage for processed tables |

## Getting Started

### Requirements

- Python 3.11 or later
- Git

### Installation

Clone the repository:

```powershell
git clone https://github.com/abdulfadhilm/olist-ecommerce-data-pipeline.git
Set-Location olist-ecommerce-data-pipeline
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the project and development dependencies:

```powershell
python -m pip install -e ".[dev]"
```

### Prepare the Data

Create the raw data directory:

```powershell
New-Item -ItemType Directory -Force .\data\raw
```

Place the eight dataset files in `data/raw/`.

### Run the Pipeline

```powershell
python -m app
```

## Outputs

| Output | Description |
|---|---|
| `olist.duckdb` | Analytical database |
| `data/processed/` | Parquet exports |
| `pipeline_report.json` | Execution results and quality findings |
| `pipeline.log` | Execution log |

Generated outputs remain local and are excluded from Git.

## Tests

Run the test suite:

```powershell
python -m pytest -v
```

Run the code checks:

```powershell
python -m ruff check app tests
python -m ruff format --check app tests
```

Tests use synthetic data and temporary databases. They do not require the full Olist dataset.

## Project Structure

```text
.
|-- .github/
|   `-- workflows/
|       `-- ci.yml
|-- app/
|   |-- __init__.py
|   |-- __main__.py
|   |-- analytics.py
|   |-- config.py
|   |-- ingestion.py
|   |-- pipeline.py
|   |-- transform.py
|   |-- validation.py
|   `-- warehouse.py
|-- sql/
|   `-- analytics.sql
|-- tests/
|   |-- test_analytics.py
|   |-- test_ingestion.py
|   |-- test_pipeline.py
|   |-- test_transform.py
|   |-- test_validation.py
|   `-- test_warehouse.py
|-- .gitignore
|-- LICENSE
|-- README.md
`-- pyproject.toml
```

## Scope and Limitations

This is a local batch data pipeline. It does not include streaming, cloud infrastructure, workflow orchestration, machine learning, a web dashboard or row-level rejected-record quarantine.

Warning-level data quality findings are reported rather than automatically removed.

## License

The project code is licensed under the [MIT License](LICENSE).

The Olist dataset has a separate [CC BY-NC-SA 4.0 license](https://creativecommons.org/licenses/by-nc-sa/4.0/). Its terms apply to the dataset, not the project code.

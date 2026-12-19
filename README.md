# Olist E-Commerce Data Pipeline

A local batch pipeline that validates Olist e-commerce data and builds analytics-ready tables.

## Pipeline

```text
Olist CSV files
      |
      v
Data ingestion
      |
      v
Source views
      |
      v
Data quality checks
      |
      v
Data transformations
      |
      v
DuckDB warehouse
      |
      +----> Parquet exports
      |
      v
SQL analytics views
```

Each run also generates a pipeline report and an execution log.

Order items and payments are aggregated separately before joining the order summary to prevent one-to-many joins from inflating totals.

The pipeline creates 12 transformation views, 9 warehouse tables, 9 Parquet files and 8 analytics views.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Pipeline implementation and execution |
| SQL | Data transformations and analytics |
| DuckDB | Data processing and analytical storage |
| Parquet | Compressed storage for processed data |

## Dataset

**Source:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Download the dataset and place these eight files in `data/raw/`:

- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`
- `product_category_name_translation.csv`

The geolocation file is not required. Dataset files are not included in this repository.

## Getting Started

### Requirements

- Python 3.11 or later
- Git

### Installation

Clone the repository:

```powershell
git clone https://github.com/abdulfadhil/olist-ecommerce-data-pipeline.git
Set-Location olist-ecommerce-data-pipeline
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the project and development dependencies:

```powershell
python -m pip install --upgrade pip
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

## Data Quality

The pipeline runs 21 checks:

- **16 error-severity checks:** duplicate identifiers, invalid review scores, negative monetary values and missing dataset relationships.
- **5 warning-severity checks:** invalid installment counts, repeated review IDs, timestamp inconsistencies and missing delivery timestamps.

A failed error-severity check stops the pipeline. Warning-level findings are retained and reported.

## Warehouse and Analytics

The DuckDB warehouse contains nine tables:

`orders`, `order_items`, `customers`, `products`, `sellers`, `payments`, `reviews`, `category_translation` and `order_summary`.

Each table is also exported as a ZSTD-compressed Parquet file.

The eight analytics views are:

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

Item revenue, freight revenue and payment totals are maintained as separate measures.

## Outputs

| Output | Description |
|---|---|
| `olist.duckdb` | Analytical database |
| `data/processed/` | Parquet exports |
| `pipeline_report.json` | Execution results and data quality report |
| `pipeline.log` | Execution log |

All outputs are generated locally and excluded from Git.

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

## Tests

Run the test suite:

```powershell
python -m pytest -v
```

Run code quality checks:

```powershell
python -m ruff check app tests
python -m ruff format --check app tests
```

Tests use synthetic data and temporary databases. The full Olist dataset is not required to run them.

## Scope and Limitations

This project implements local batch data processing. It does not include:

- Real-time or streaming processing
- Distributed or cloud infrastructure
- Workflow orchestration
- Machine learning
- A web dashboard
- Row-level rejected-record quarantine

Data quality checks operate at dataset level. Warning-level findings are reported rather than automatically removed.

## Licence

The project code is licensed under the [MIT License](LICENSE).

The Olist dataset has a separate [CC BY-NC-SA 4.0 licence](https://creativecommons.org/licenses/by-nc-sa/4.0/). Its terms apply to the dataset, not the project code.

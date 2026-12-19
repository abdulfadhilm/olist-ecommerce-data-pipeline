# Olist E-Commerce Data Pipeline

A Python and SQL pipeline that processes Olist e-commerce data, checks data quality, and builds analytics-ready tables using DuckDB and Parquet.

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
Data transformation
      |
      v
DuckDB warehouse
      |
      v
Parquet exports
      |
      v
SQL analytics views
```

Each run also produces an execution report and a log.

Order items and payments are aggregated separately before being joined into the order summary. This prevents one-to-many joins from inflating totals.

The pipeline builds 12 transformation views, nine warehouse tables, nine Parquet files and eight analytics views.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Pipeline implementation and execution |
| SQL | Data queries, transformations and analytics |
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

Place the eight CSV files in `data/raw/`.

### Run the Pipeline

```powershell
python -m app
```

## Data Quality

The pipeline performs 21 checks: 16 error-level checks and 5 warning-level checks, covering:

- Duplicate identifiers and composite keys
- Invalid review scores
- Negative prices, freight and payment values
- Payment installment counts
- Relationships between datasets
- Repeated review IDs
- Order timestamp inconsistencies
- Missing delivery timestamps for delivered orders

Errors stop the pipeline. Warning-level anomalies are retained and reported rather than silently removed or changed.

## Warehouse and Analytics

The DuckDB warehouse contains nine tables:

`orders`, `order_items`, `customers`, `products`, `sellers`, `payments`, `reviews`, `category_translation` and `order_summary`.

Each table is also exported as a ZSTD-compressed Parquet file.

The eight SQL analytics views are:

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
| `pipeline_report.json` | Pipeline results and data quality report |
| `pipeline.log` | Execution log |

All outputs are generated locally and excluded from Git.

## Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── __init__.py
│   ├── __main__.py
│   ├── analytics.py
│   ├── config.py
│   ├── ingestion.py
│   ├── pipeline.py
│   ├── transform.py
│   ├── validation.py
│   └── warehouse.py
├── sql/
│   └── analytics.sql
├── tests/
│   ├── test_analytics.py
│   ├── test_ingestion.py
│   ├── test_pipeline.py
│   ├── test_transform.py
│   ├── test_validation.py
│   └── test_warehouse.py
├── .gitignore
├── LICENSE
├── README.md
└── pyproject.toml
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

This project implements local batch data processing.

It does not include:

- Real-time or streaming processing
- Distributed or cloud infrastructure
- Workflow orchestration
- Machine learning
- A web dashboard
- Row-level rejected-record quarantine

Data quality checks operate at dataset level. Warning-level records are reported, not automatically removed.

## Licence

The project code is licensed under the [MIT License](LICENSE).

The Olist dataset has a separate [CC BY-NC-SA 4.0 licence](https://creativecommons.org/licenses/by-nc-sa/4.0/). Its terms apply to the dataset, not the project code.

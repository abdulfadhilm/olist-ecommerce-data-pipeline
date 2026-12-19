# Olist E-Commerce Data Pipeline

A Python and SQL batch pipeline for processing the Brazilian E-Commerce Public Dataset by Olist. It validates and transforms source data, builds a DuckDB warehouse and produces Parquet exports and SQL analytics views.

## Pipeline

```text
Olist CSV files
      |
      v
Source ingestion
      |
      v
DuckDB source views
      |
      v
Data quality checks
      |
      v
Staging and transformations
      |
      v
Warehouse tables
      |
      v
Parquet exports
      |
      v
SQL analytics views

Execution report and log are generated for each run.
```

Order items and payments are aggregated independently before joining the order summary. This prevents one-to-many joins from multiplying totals.

The pipeline creates 12 transformation views, nine warehouse tables, nine Parquet files and eight analytics views.

## Tech Stack

- **Python** - Used to implement and execute the pipeline, including data ingestion, validation, transformations and orchestration.
- **SQL** - Used to query, transform and analyse the e-commerce data.
- **DuckDB** - Used as the local analytical database for data processing, warehouse tables and analytics views.
- **Parquet** - Used to store processed warehouse tables in a compressed, columnar format.

## Dataset

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Download the dataset and place these eight files in `data/raw/`:

- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`
- `product_category_name_translation.csv`

The geolocation file is not required. Raw dataset files are not included in this repository.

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

## Getting Started

### Requirements

- Python 3.11 or later
- Git

### Installation

Run these commands in PowerShell from the project directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

### Prepare the Dataset

Create the raw data directory:

```powershell
New-Item -ItemType Directory -Force .\data\raw
```

Place the eight required CSV files in `data/raw/`.

### Run the Pipeline

```powershell
python -m app
```

## Data Quality

The pipeline runs 21 checks covering:

- Duplicate identifiers and composite keys
- Invalid review scores
- Negative prices, freight and payment values
- Payment installment counts
- Relationships between source datasets
- Repeated review IDs
- Order timestamp inconsistencies
- Missing delivery timestamps for delivered orders

Error-level failures stop processing. Warning-level anomalies are retained and reported rather than silently removed or changed.

## Warehouse and Analytics

The nine DuckDB warehouse tables are:

`orders`, `order_items`, `customers`, `products`, `sellers`, `payments`, `reviews`, `category_translation` and `order_summary`.

Each table is exported as a ZSTD-compressed Parquet file.

Eight SQL views provide:

| View | Analysis |
|---|---|
| `analytics_monthly_sales` | Monthly delivered sales |
| `analytics_category_sales` | Sales by product category |
| `analytics_state_sales` | Sales by customer state |
| `analytics_order_status` | Order status distribution |
| `analytics_payment_mix` | Payment methods |
| `analytics_delivery_performance` | Delivery times and late deliveries |
| `analytics_review_scores` | Review score distribution |
| `analytics_seller_performance` | Seller-level sales |

Item revenue, freight revenue and payment totals are kept as separate measures.

## Outputs

| Output | Description |
|---|---|
| `olist.duckdb` | Analytical database |
| `data/processed/` | Parquet warehouse exports |
| `pipeline_report.json` | Execution results and data quality report |
| `pipeline.log` | Pipeline execution log |

These files are generated locally and excluded from Git.

## Tests

Run the automated tests:

```powershell
python -m pytest -v
```

Run code checks:

```powershell
python -m ruff check app tests
python -m ruff format --check app tests
```

Tests use synthetic data and temporary databases. They do not require the full Olist dataset.

## Scope

This project focuses on local batch data processing. It does not implement streaming, distributed processing, cloud infrastructure, workflow orchestration, machine learning or a web dashboard.

Data quality checks operate at dataset level. Row-level rejected-record quarantine is not implemented.

## Licence

The project code is licensed under the MIT License. See [LICENSE](LICENSE).

The Olist dataset has a separate CC BY-NC-SA 4.0 licence. Its terms apply to the dataset, not the project's original code.

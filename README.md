# Jaffle Shop analytics

A dbt Core project turns three e-commerce extracts into tested reporting tables for Metabase. The same SQL models run against a local DuckDB file or a configured BigQuery project. The dashboard answers four questions: how completed-order revenue changes by day, which customers contribute most, how customers pay, and how the purchasing customer base grows.

![Metabase shop performance dashboard](docs/screenshots/dashboard.png)

## Dataset and metric definitions

The repository includes the Apache-2.0 licensed CSVs from a pinned revision of [dbt Labs’ classic Jaffle Shop](https://github.com/dbt-labs/jaffle-shop-classic/tree/fd7bfacae4f497ff044a6a0275268676bf1b64c3/seeds). They describe **100 customers, 99 orders and 113 payment lines**. Some orders have multiple payment methods; some registered customers have never placed an order. The fixture has no email addresses, line-item quantities, invoice balances, or hourly timestamps.

| Metric | Definition | Fixture total |
| --- | --- | ---: |
| Gross tender | Sum of recorded payment amounts across all order statuses and methods, including coupons and gift cards | $1,672 |
| Completed-order revenue | Tender attached to orders whose current status is `completed`, attributed to the date placed | $1,103 |
| Customer lifetime value | Sum of completed-order revenue for a customer over the sample, in USD on the dashboard | $1,103 across all customers |
| Purchasing customers | Distinct customers who have placed at least one order of any status | 62 |

Revenue is a reporting convention for this fixture. It cannot establish cash settlement or net revenue after refunds. The growth chart counts a customer once, on their first order date. The daily mart includes dates with order activity. The new-customer flag uses the final 30 days ending on the latest order date in the extract, so replaying this historical sample produces the same customer classification.

## Architecture

```mermaid
flowchart LR
    CSV[Three CSV seeds] --> R[Timestamped raw tables]
    R --> S[Staging views]
    S --> P[fct_payments]
    S --> O[fct_orders]
    P --> O
    S --> C[dim_customers]
    O --> C
    C --> D[daily_shop_metrics]
    O --> D
    D --> M[Metabase]
    C --> M
    P --> M
```

Seed post-hooks materialize source tables with a persisted load timestamp. dbt checks source freshness before building marts: warnings after 24 hours and errors after 48. This measures when the fixture was imported; the orders themselves are historical. To monitor an existing load, run `dbt source freshness --profiles-dir .` **before** reseeding.

Staging models standardize column names, statuses, dates and numeric types. Payment amounts remain in integer cents through aggregation. The order fact sums payment lines before joining to orders, preserving one row per order. The customer dimension uses a left join to retain customers with zero orders. [Model and column documentation](models/schema.yml)

![Lineage in generated dbt docs](docs/screenshots/lineage.png)

## Local setup

Use Python 3.11 or 3.12 and Docker Compose. From the project root:

```sh
python -m venv .venv
# Activate with source .venv/bin/activate or .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/build.py
```

The build command seeds the data, checks source freshness, runs `dbt build` on models and tests, and generates documentation. It stops on the first failed command. Open the interactive docs with `dbt docs serve --profiles-dir . --port 8080`. The dashboard is registered as a dbt exposure so the graph shows which downstream questions a model change can affect.

Copy `.env.example` to `.env` and set a strong `MB_PASSWORD` for the local Metabase administrator. Then run:

```sh
docker compose up -d
python -m metabase.provision
```

Sign in at the dashboard URL printed by the script. Provisioning can be rerun to update the four saved questions. The warehouse is mounted read-only; a Docker volume retains accounts and dashboard metadata. Stop Metabase before rebuilding the local warehouse, then start it again to open the refreshed file. A running reader can hold a DuckDB file lock.

## BigQuery setup

1. In a billing-enabled project with the BigQuery API enabled, provide the dbt identity with BigQuery Job User and write access to the destination datasets. Precreate `analytics`, `analytics_raw`, and `analytics_staging` in one location, or give the identity permission to create datasets. Change the prefix with `BQ_DATASET`.
2. Install `requirements-bigquery.txt`. Set `GCP_PROJECT`, `BQ_DATASET` (default `analytics`) and `BQ_LOCATION` (default `US`). Authenticate locally with `gcloud auth application-default login`. The checked-in profile uses OAuth and caps a query job at one billion billed bytes.
3. Run `dbt debug --profiles-dir . --target bigquery`, then `python scripts/build.py --target bigquery`.
4. In Metabase, add a BigQuery connection with read access to the marts dataset and permission to run query jobs. Put its numeric database ID in `MB_DATABASE_ID`, set the same project and dataset for the provisioning process, and run `python -m metabase.provision`. The saved questions then reference the BigQuery marts. To use an existing Metabase deployment, also set `MB_URL`, `MB_EMAIL`, and `MB_PASSWORD`.

The recorded end-to-end run uses DuckDB. CI also parses the BigQuery project; live BigQuery authorization and execution require a configured GCP account.

## Quality checks and automation

The [verified build](https://github.com/SteamyCutie/jaffle-shop-analytics/actions/runs/46082027346) passed all three source freshness checks and all 54 data tests. Each of the four saved Metabase questions returned rows. The warehouse from that run reconciles to the fixture totals above.

Generic dbt tests check grain, required values, accepted statuses and payment methods, and foreign keys. Two independent SQL reconciliations compare each order's amounts to the raw source and each customer's lifetime value and order count to the order fact. Inspect failing rows with `dbt test --profiles-dir . --store-failures`.

[GitHub Actions](.github/workflows/analytics.yml) builds on code pushes, pull requests, manual runs, and Mondays at 05:25 UTC. It queries all four Metabase cards and captures both UIs. Successful runs publish a downloadable DuckDB warehouse, screenshots, and the dbt docs site and metadata for 30 days. The scheduled job rebuilds this versioned sample; replace the seed-loading step with a real ingestion job to track new business activity.

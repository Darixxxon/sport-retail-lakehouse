# sport-retail-lakehouse

End-to-end Sport Retail Data Lakehouse (Medallion Architecture, Star Schema) built with **PySpark**, **Delta Lake**, **dbt**, and **DuckDB** for sales, margin, and inventory analytics.

## Architecture

```
Raw CSV (ERP / POS / WMS)
   │
   ▼  PySpark + Delta Lake (explicit StructType + audit metadata)
Bronze Layer  [DONE]
   │
   ▼  PySpark + Delta Lake (cleaning, deduplication, quarantine)
Silver Layer  [DONE]
   │
   ▼  dbt + DuckDB (Star Schema, SCD2 joins, DQ tests)
Gold Layer    [DONE]
   │
   ▼
Power BI      [Planned]
```

## Project Structure

```text
sport-retail-lakehouse/
├── docs/
│   ├── data_dictionary.md        # Source CSV schemas & injected anomaly catalog
│   └── gold_data_model.md        # Gold Star Schema ERD, grain matrix & ADRs
├── src/
│   ├── generator/
│   │   ├── config.py             # Generator & anomaly injection configuration
│   │   ├── master_data.py        # Stores, products (SCD2), promotions
│   │   ├── transactions.py       # Sales headers, sales items, WMS inventory
│   │   └── anomalies.py          # Controlled DQ issues (duplicates, nulls, orphans, dirty strings)
│   ├── etl/
│   │   ├── spark_session.py      # Local SparkSession factory with Delta Lake extensions
│   │   ├── schemas.py            # Explicit StructType contracts for raw CSV files
│   │   ├── bronze_ingestion.py   # Raw CSV -> Bronze Delta Lake ingestion
│   │   └── silver_transformation.py # Cleaning, deduplication & quarantine pipeline
│   └── generate_data.py          # CLI entry point for synthetic data generation
├── dbt_project/
│   ├── dbt_project.yml           # dbt project configuration (views in staging, tables in marts)
│   ├── profiles.yml              # DuckDB connection profile with delta extension
│   └── models/
│       ├── staging/              # 6 views reading Silver Delta tables via delta_scan()
│       └── marts/                # 5 dimensions, 2 fact tables & schema.yml DQ tests
├── data/                         # Ignored by git (generated locally)
│   ├── raw/                      # 6 raw CSV files
│   └── lakehouse/
│       ├── bronze/               # 6 Delta Lake tables with _delta_log
│       ├── silver/               # 7 cleaned Delta Lake tables (incl. quarantine_sales_items)
│       └── gold/                 # sport_retail.duckdb (Star Schema)
└── requirements.txt
```

- **Source Schema & Anomalies:** [docs/data_dictionary.md](docs/data_dictionary.md)
- **Gold Star Schema & ADRs:** [docs/gold_data_model.md](docs/gold_data_model.md)

## Tech Stack

- **Data Generation:** Python, NumPy, Pandas
- **Lakehouse & ETL:** PySpark `3.5.3`, Delta Lake `3.2.1`
- **Warehouse & Modeling:** DuckDB, dbt (`dbt-duckdb`)
- **Environment:** Windows, OpenJDK 17 (Temurin), Hadoop `3.3.5` (`winutils.exe`)

## Prerequisites (Windows)

1. **Java 17** installed with `JAVA_HOME` configured (`java -version`).
2. **Hadoop Winutils (3.3.5)** placed in `C:\hadoop\bin` (`winutils.exe` and `hadoop.dll`) with `HADOOP_HOME=C:\hadoop` added to environment variables.
3. **Python virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

## How to Run

### 1. Generate synthetic raw data (with anomaly injection)
```powershell
python -m src.generate_data
```
Generates 6 CSV files in `data/raw/`:
- `raw_stores.csv`
- `raw_products.csv`
- `raw_promotions.csv`
- `raw_sales_headers.csv`
- `raw_sales_items.csv`
- `raw_inventory.csv`

### 2. Ingest into the Bronze layer (Delta Lake)
```powershell
python -m src.etl.bronze_ingestion
```
Reads all 6 raw CSV files with explicit `StructType` schemas (`mode="PERMISSIVE"`), appends audit columns (`_ingested_at`, `_source_file`), and persists them as ACID-compliant Delta tables in `data/lakehouse/bronze/`.

### 3. Transform into the Silver layer (Cleaning & Quarantine)
```powershell
python -m src.etl.silver_transformation
```
Deduplicates records, standardizes dirty strings (`trim`/`initcap`), imputes missing values, closes open-ended SCD Type 2 `effective_to` dates (`2099-12-31`), and routes invalid `sales_items` (`quantity <= 0` or orphan `product_id`) into `silver/quarantine_sales_items` with a `_quarantine_reason` column.

Outputs 7 Delta tables in `data/lakehouse/silver/`:
- `stores`, `products`, `promotions`, `sales_headers`, `sales_items`, `quarantine_sales_items`, `inventory`

### 4. Build & test the Gold layer (dbt + DuckDB)
```powershell
cd dbt_project
dbt build --profiles-dir .
```
Uses DuckDB's `delta` extension (`delta_scan`) to read directly from Silver Delta tables, materializes 6 staging views and 7 Star Schema tables (`dim_stores`, `dim_products`, `dim_promotions`, `dim_channels`, `dim_dates`, `fact_sales`, `fact_inventory_daily`) into `data/lakehouse/gold/sport_retail.duckdb`, and executes `unique`, `not_null`, and `relationships` data quality tests.

*(Optional)* Generate and explore the interactive dbt lineage graph:
```powershell
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

## Roadmap

- [x] Synthetic ERP, POS, and WMS data generator with anomaly injection
- [x] Bronze layer ingestion (`PySpark` + `Delta Lake`)
- [x] Silver layer transformation, deduplication, and quarantine table (`sales_items`)
- [x] Gold layer Star Schema & data quality tests (`dbt` + `DuckDB`)
- [ ] Analytics dashboard (`Power BI`)
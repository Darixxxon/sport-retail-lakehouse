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
Silver Layer  [In Progress]
   │
   ▼  dbt + DuckDB (Star Schema, SCD2 joins, DQ tests)
Gold Layer    [Planned]
   │
   ▼
Power BI      [Planned]
```

## Project Structure

```text
sport-retail-lakehouse/
├── src/
│   ├── generator/
│   │   ├── config.py          # Generator & anomaly injection configuration
│   │   ├── master_data.py     # Stores, products (SCD2), promotions
│   │   ├── transactions.py    # Sales headers, sales items, WMS inventory
│   │   └── anomalies.py       # Controlled DQ issues (duplicates, nulls, orphans, dirty strings)
│   ├── etl/
│   │   ├── spark_session.py   # Local SparkSession factory with Delta Lake extensions
│   │   ├── schemas.py         # Explicit StructType contracts for raw CSV files
│   │   └── bronze_ingestion.py# Raw CSV -> Bronze Delta Lake ingestion
│   └── generate_data.py       # CLI entry point for synthetic data generation
├── data/                      # Ignored by git (generated locally)
│   ├── raw/                   # 6 raw CSV files
│   └── lakehouse/bronze/      # 6 Delta Lake tables with _delta_log
└── requirements.txt
```
Full column-level schema and injected anomaly catalog: [docs/data_dictionary.md](docs/data_dictionary.md)

## Tech Stack

- **Data Generation:** Python, NumPy, Pandas
- **Lakehouse & ETL:** PySpark `3.5.3`, Delta Lake `3.2.1`
- **Warehouse & Modeling (Planned):** DuckDB, dbt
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

## Roadmap

- [x] Synthetic ERP, POS, and WMS data generator with anomaly injection
- [x] Bronze layer ingestion (`PySpark` + `Delta Lake`)
- [ ] Silver layer transformation, deduplication, and quarantine table (`sales_items`)
- [ ] Gold layer Star Schema & data quality tests (`dbt` + `DuckDB`)
- [ ] Analytics dashboard (`Power BI`)
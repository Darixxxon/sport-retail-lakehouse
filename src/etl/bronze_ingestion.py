from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StructType

from src.etl.schemas import (
    INVENTORY_SCHEMA,
    PRODUCTS_SCHEMA,
    PROMOTIONS_SCHEMA,
    SALES_HEADERS_SCHEMA,
    SALES_ITEMS_SCHEMA,
    STORES_SCHEMA,
)
from src.etl.spark_session import get_spark_session

RAW_DATA_DIR = Path("data/raw")
BRONZE_DATA_DIR = Path("data/lakehouse/bronze")

BRONZE_TABLES = {
    "stores": ("raw_stores.csv", STORES_SCHEMA),
    "products": ("raw_products.csv", PRODUCTS_SCHEMA),
    "promotions": ("raw_promotions.csv", PROMOTIONS_SCHEMA),
    "sales_headers": ("raw_sales_headers.csv", SALES_HEADERS_SCHEMA),
    "sales_items": ("raw_sales_items.csv", SALES_ITEMS_SCHEMA),
    "inventory": ("raw_wms_inventory.csv", INVENTORY_SCHEMA),
}


def ingest_table_to_bronze(
    spark: SparkSession,
    table_name: str,
    csv_path: Path,
    schema: StructType,
    bronze_dir: Path,
) -> int:
    """Read a raw CSV file with an explicit schema, add audit columns, and write as Delta."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing raw input file: {csv_path}")

    raw_df = (
        spark.read
        .option("header", "true")
        .option("mode", "PERMISSIVE")
        .schema(schema)
        .csv(str(csv_path))
    )

    bronze_df = raw_df.withColumn("_ingested_at", F.current_timestamp()).withColumn("_source_file", F.input_file_name())

    output_path = str(bronze_dir / table_name)
    (
        bronze_df.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(output_path)
    )

    # Weryfikacja: odczytaj zapisaną tabelę Delta i zwróć liczbę wierszy
    written_count = spark.read.format("delta").load(output_path).count()
    return written_count


def run_bronze_ingestion() -> None:
    """Run full ingestion from data/raw/ CSV files into Bronze Delta tables."""
    spark = get_spark_session("SportRetailBronzeIngestion")
    BRONZE_DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        print("Starting Bronze ingestion...")
        for table_name, (csv_filename, schema) in BRONZE_TABLES.items():
            csv_path = RAW_DATA_DIR / csv_filename
            row_count = ingest_table_to_bronze(
                spark=spark,
                table_name=table_name,
                csv_path=csv_path,
                schema=schema,
                bronze_dir=BRONZE_DATA_DIR,
            )
            print(f"[BRONZE] {table_name:<15} -> {row_count:>8} rows saved")
        print("Bronze ingestion completed successfully.")
    finally:
        spark.stop()


if __name__ == "__main__":
    run_bronze_ingestion()
from datetime import date
from pathlib import Path
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from src.etl.spark_session import get_spark_session

BRONZE_DATA_DIR = Path("data/lakehouse/bronze")
SILVER_DATA_DIR = Path("data/lakehouse/silver")


def clean_stores(stores_df: DataFrame) -> DataFrame:
    """Clean store dimension: deduplicate, standardize text, impute missing region."""

    stores_df = (
        stores_df
        .dropDuplicates(["store_id"])
        .withColumn("city", F.initcap(F.trim(F.col("city"))))
        .withColumn("region", F.initcap(F.trim(F.col("region"))))
        .withColumn("store_format", F.initcap(F.trim(F.col("store_format"))))
        .withColumn("region", F.coalesce(F.col("region"), F.lit("Unknown")))
        .withColumn("_processed_at", F.current_timestamp())
    )

    return stores_df


def clean_products(products_df: DataFrame) -> DataFrame:
    """Clean SCD Type 2 product dimension: standardize categories and close open-ended effective_to dates."""

    products_df = (
        products_df
        .dropDuplicates(["product_id", "effective_from"])
        .withColumn("sport", F.initcap(F.trim(F.col("sport"))))
        .withColumn("category", F.initcap(F.trim(F.col("category"))))
        .withColumn("effective_to", F.coalesce(F.col("effective_to"), F.lit(date(2099, 12, 31))))
        .withColumn("_processed_at", F.current_timestamp())
    )

    return products_df


def clean_promotions(promotions_df: DataFrame) -> DataFrame:
    """Clean promotions lookup table."""
    return (
        promotions_df
        .dropDuplicates(["promotion_id"])
        .filter(F.col("start_date") <= F.col("end_date"))
        .withColumn("_processed_at", F.current_timestamp())
    )


def clean_sales_headers(headers_df: DataFrame) -> DataFrame:
    """Clean POS/Online transaction headers."""

    headers_df = (
        headers_df
        .dropDuplicates(["transaction_id"])
        .withColumn("channel", F.initcap(F.trim(F.col("channel"))))
        .withColumn("payment_method", F.coalesce(F.col("payment_method"), F.lit("Unknown")))
        .withColumn("_processed_at", F.current_timestamp())
    )

    return headers_df

def clean_sales_items(
    items_df: DataFrame,
    valid_products_df: DataFrame,
) -> tuple[DataFrame, DataFrame]:
    """
    Deduplicate sales items and split into valid records vs. quarantine table.
    Quarantine captures:
      1) quantity <= 0 or NULL
      2) orphan product_id not present in valid_products_df
    """
    deduped = items_df.dropDuplicates(["sales_item_id"])
    valid_product_ids = (
        valid_products_df
        .select(F.col("product_id").alias("_valid_pid"))
        .distinct()
    )

    annotated = (
        deduped
        .join(
            F.broadcast(valid_product_ids),
            on=deduped["product_id"] == valid_product_ids["_valid_pid"],
            how="left",
        )
        .withColumn(
            "_quarantine_reason",
            F.when((F.col("quantity").isNull()) | (F.col("quantity") <= 0), F.lit("INVALID_QUANTITY"))
             .when(F.col("_valid_pid").isNull(), F.lit("ORPHAN_PRODUCT_ID"))
             .otherwise(F.lit(None))
        )
    )

    valid_items = (
        annotated
        .filter(F.col("_quarantine_reason").isNull())
        .drop("_quarantine_reason")
        .withColumn("_processed_at", F.current_timestamp())
    )

    quarantine_items = (
        annotated
        .filter(F.col("_quarantine_reason").isNotNull())
        .withColumn("_quarantined_at", F.current_timestamp())
    )

    return valid_items, quarantine_items


def clean_inventory(inventory_df: DataFrame) -> DataFrame:
    """Clean daily WMS inventory snapshots."""
    return (
        inventory_df
        .dropDuplicates(["snapshot_date", "store_id", "product_id"])
        .filter(F.col("stock_on_hand") >= 0)
        .withColumn("_processed_at", F.current_timestamp())
    )


def write_delta(df: DataFrame, path: Path) -> int:
    """Write DataFrame as Delta table and return persisted row count."""
    output_path = str(path)
    (
        df.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(output_path)
    )
    return df.sparkSession.read.format("delta").load(output_path).count()


def run_silver_transformation() -> None:
    """Execute Bronze -> Silver cleaning and quarantine pipeline."""
    spark = get_spark_session("SportRetailSilverTransformation")
    SILVER_DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        print("Reading Bronze Delta tables...")
        bronze_stores = spark.read.format("delta").load(str(BRONZE_DATA_DIR / "stores"))
        bronze_products = spark.read.format("delta").load(str(BRONZE_DATA_DIR / "products"))
        bronze_promotions = spark.read.format("delta").load(str(BRONZE_DATA_DIR / "promotions"))
        bronze_headers = spark.read.format("delta").load(str(BRONZE_DATA_DIR / "sales_headers"))
        bronze_items = spark.read.format("delta").load(str(BRONZE_DATA_DIR / "sales_items"))
        bronze_inventory = spark.read.format("delta").load(str(BRONZE_DATA_DIR / "inventory"))

        silver_stores = clean_stores(bronze_stores)
        silver_products = clean_products(bronze_products)
        silver_promotions = clean_promotions(bronze_promotions)
        silver_headers = clean_sales_headers(bronze_headers)
        silver_items, quarantine_items = clean_sales_items(bronze_items, silver_products)
        silver_inventory = clean_inventory(bronze_inventory)

        outputs = {
            "stores": silver_stores,
            "products": silver_products,
            "promotions": silver_promotions,
            "sales_headers": silver_headers,
            "sales_items": silver_items,
            "quarantine_sales_items": quarantine_items,
            "inventory": silver_inventory,
        }

        print("Writing Silver Delta tables...")
        for name, df in outputs.items():
            count = write_delta(df, SILVER_DATA_DIR / name)
            print(f"[SILVER] {name:<24} -> {count:>8} rows saved")

        print("Silver transformation completed successfully.")
    finally:
        spark.stop()


if __name__ == "__main__":
    run_silver_transformation()
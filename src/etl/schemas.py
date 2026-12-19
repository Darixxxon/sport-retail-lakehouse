from pyspark.sql.types import (
    BooleanType,
    DateType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

STORES_SCHEMA = StructType([
    StructField("store_id", StringType(), nullable=False),
    StructField("store_name", StringType(), nullable=True),
    StructField("city", StringType(), nullable=True),
    StructField("region", StringType(), nullable=True),
    StructField("postal_code", StringType(), nullable=True),
    StructField("store_format", StringType(), nullable=True),
    StructField("area_sqm", IntegerType(), nullable=True),
    StructField("opened_date", DateType(), nullable=True),
])

PRODUCTS_SCHEMA = StructType([
    StructField("product_id", StringType(), nullable=False),
    StructField("product_name", StringType(), nullable=True),
    StructField("sport", StringType(), nullable=True),
    StructField("category", StringType(), nullable=True),
    StructField("brand", StringType(), nullable=True),
    StructField("is_own_brand", BooleanType(), nullable=True),
    StructField("base_price", DoubleType(), nullable=True),
    StructField("unit_cost", DoubleType(), nullable=True),
    StructField("is_discountable", BooleanType(), nullable=True),
    StructField("effective_from", DateType(), nullable=True),
    StructField("effective_to", DateType(), nullable=True),
])

PROMOTIONS_SCHEMA = StructType([
    StructField("promotion_id", StringType(), nullable=False),
    StructField("promotion_name", StringType(), nullable=True),
    StructField("promo_scope", StringType(), nullable=True),
    StructField("discount_type", StringType(), nullable=True),
    StructField("discount_value", DoubleType(), nullable=True),
    StructField("min_basket_amount", DoubleType(), nullable=True),
    StructField("start_date", DateType(), nullable=True),
    StructField("end_date", DateType(), nullable=True),
])

SALES_HEADERS_SCHEMA = StructType([
    StructField("transaction_id", StringType(), nullable=False),
    StructField("transaction_timestamp", TimestampType(), nullable=True),
    StructField("store_id", StringType(), nullable=True),
    StructField("channel", StringType(), nullable=True),
    StructField("payment_method", StringType(), nullable=True),
    StructField("basket_promotion_id", StringType(), nullable=True),
])

SALES_ITEMS_SCHEMA = StructType([
    StructField("sales_item_id", StringType(), nullable=False),
    StructField("transaction_id", StringType(), nullable=True),
    StructField("product_id", StringType(), nullable=True),
    StructField("quantity", IntegerType(), nullable=True),
    StructField("unit_list_price", DoubleType(), nullable=True),
    StructField("item_promotion_id", StringType(), nullable=True),
    StructField("item_discount_amount", DoubleType(), nullable=True),
])

INVENTORY_SCHEMA = StructType([
    StructField("snapshot_date", DateType(), nullable=False),
    StructField("store_id", StringType(), nullable=False),
    StructField("product_id", StringType(), nullable=False),
    StructField("stock_on_hand", IntegerType(), nullable=True),
    StructField("reorder_threshold", IntegerType(), nullable=True),
])
# Gold Layer Data Model (Star Schema)

Data warehouse model (**Gold** layer) designed using a **Star Schema** architecture for an omnichannel sports retail chain. The model supports revenue, gross margin, promotion effectiveness, and inventory availability analytics.

## Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    FACT_SALES }o--|| DIM_PRODUCTS : "product_sk"
    FACT_SALES }o--|| DIM_STORES : "store_key"
    FACT_SALES }o--|| DIM_DATES : "date_key"
    FACT_SALES }o--|| DIM_PROMOTIONS : "promotion_key"
    FACT_SALES }o--|| DIM_CHANNELS : "channel_key"

    FACT_INVENTORY_DAILY }o--|| DIM_PRODUCTS : "product_sk"
    FACT_INVENTORY_DAILY }o--|| DIM_STORES : "store_key"
    FACT_INVENTORY_DAILY }o--|| DIM_DATES : "date_key"

    FACT_SALES {
        string sales_item_id PK
        string transaction_id "Degenerate Dim"
        int date_key FK
        int product_sk FK
        int store_key FK
        int promotion_key FK
        int channel_key FK
        int quantity
        decimal unit_list_price
        decimal unit_cost
        decimal discount_amount
        decimal net_sales_amount
        decimal gross_margin_amount
    }

    FACT_INVENTORY_DAILY {
        int date_key PK, FK
        int product_sk PK, FK
        int store_key PK, FK
        int stock_quantity
        int reorder_point
        boolean is_stockout
    }

    DIM_PRODUCTS {
        int product_sk PK
        string product_id "Natural Key"
        string product_name
        string sport
        string category
        string brand
        boolean is_own_brand
        decimal base_price
        decimal unit_cost
        boolean is_discountable
        date valid_from "SCD2"
        date valid_to "SCD2"
        boolean is_current "SCD2"
    }

    DIM_STORES {
        int store_key PK
        string store_id
        string store_name
        string city
        string region
        string postal_code
        string store_format
        int area_sqm
    }

    DIM_DATES {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
        string month_name
        int week_of_year
        int day_of_week
        boolean is_weekend
        string season
    }

    DIM_PROMOTIONS {
        int promotion_key PK
        string promotion_id
        string promotion_name
        string discount_type
        decimal discount_value
    }

    DIM_CHANNELS {
        int channel_key PK
        string channel_name
        string payment_method
    }
```

## Grain Matrix & Loading Strategy

| Table                  | Type | Grain (1 row = ...) | Loading Strategy / SCD |
|:-----------------------| :--- | :--- | :--- |
| `fact_sales`           | Fact (Transaction) | Single line item on a receipt / order | Incremental Append |
| `fact_inventory_daily` | Fact (Snapshot) | Stock level of 1 product in 1 store at end of day | Daily Snapshot Append |
| `dim_products`         | Dimension | Product version within a given validity period | **SCD Type 2** (tracks price and cost changes) |
| `dim_stores`           | Dimension | Single brick-and-mortar store or e-commerce warehouse | **SCD Type 1** (overwrites attributes) |
| `dim_dates`            | Dimension | Single calendar day | Static / Pre-populated |
| `dim_promotions`       | Dimension | Promotional campaign or discount coupon type | **SCD Type 1** |
| `dim_channels`         | Dimension | Combination of sales channel and payment method | Static / Lookup |

## Architecture Decision Records (ADR)

- **Why Star Schema over Snowflake?** Eliminating an intermediate `dim_transactions` table (storing `transaction_id` as a *Degenerate Dimension* directly in `fact_sales`) reduces the number of `JOIN` operations during analytical aggregations and in Power BI.
- **Basket Discount Allocation (Prorating):** Basket-level discount coupons (fixed amount or percentage) are prorated across receipt line items in the Silver/Gold layers, preventing double-counting (*fan-out*) issues when analyzing margin by category.
- **Point-in-Time Financial Measures:** Persisting `unit_list_price` and `unit_cost` directly in `fact_sales` guarantees accurate historical margin calculations regardless of subsequent price changes in `dim_products`.
- **Separate Inventory Fact:** Decoupling sales transactions from inventory snapshots reflects the different grain of both business processes and enables tracking lost sales opportunities (*stock-outs*).
# Gold Layer Data Model (Star Schema)

Model danych hurtowni (warstwa **Gold**) zaprojektowany w architekturze **Schematu Gwiazdy (Star Schema)** dla wielokanałowej sieci sprzedaży detalicznej sprzętu sportowego. Model wspiera analizę przychodów, marży brutto, skuteczności promocji oraz dostępności zapasów.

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

| Tabela                 | Typ | Ziarno (1 wiersz = ...) | Strategia ładowania / SCD |
|:-----------------------| :--- | :--- | :--- |
| `fact_sales`           | Fact (Transaction) | Pojedyncza pozycja na paragonie / zamówieniu | Incremental Append |
| `fact_inventory_daily` | Fact (Snapshot) | Stan magazynowy 1 produktu w 1 sklepie na koniec 1 dnia | Daily Snapshot Append |
| `dim_products`         | Dimension | Wersja produktu w danym przedziale czasu | **SCD Type 2** (śledzenie zmian cen i kosztów) |
| `dim_stores`           | Dimension | Pojedynczy sklep stacjonarny lub magazyn e-commerce | **SCD Type 1** (nadpisywanie atrybutów) |
| `dim_dates`            | Dimension | Pojedynczy dzień kalendarzowy | Static / Pre-populated |
| `dim_promotions`       | Dimension | Kampania promocyjna lub typ kuponu rabatowego | **SCD Type 1** |
| `dim_channels`         | Dimension | Kombinacja kanału sprzedaży i metody płatności | Static / Lookup |

## Architecture Decision Records (ADR)

* **Why Star Schema over Snowflake?** Wyeliminowanie pośredniej tabeli `dim_transactions` (przeniesienie `transaction_id` jako *Degenerate Dimension* do `fact_sales`) redukuje liczbę `JOIN`-ów przy agregacjach analitycznych i w Power BI.
* **Basket Discount Allocation (Prorating):** Kupony rabatowe na cały koszyk (kwotowe lub procentowe) są alokowane proporcjonalnie na pozycje paragonu w warstwie Silver/Gold, co zapobiega błędom wielokrotnego zliczania (*fan-out*) przy analizie marży po kategoriach.
* **Point-in-Time Financial Measures:** Przechowywanie `unit_list_price` i `unit_cost` bezpośrednio w `fact_sales` gwarantuje poprawność historycznej marży niezależnie od późniejszych zmian cen w `dim_products`.
* **Separate Inventory Fact:** Rozdzielenie transakcji od migawek magazynowych wynika z różnego ziarna obu procesów i pozwala wykrywać utracone okazje sprzedażowe (*stock-outs*).